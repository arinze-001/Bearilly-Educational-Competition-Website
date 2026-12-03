
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from apps.students.models import StudentProfile
from apps.submissions.models import (
    VideoSubmission,
    AIVideoAssessment,
    VideoReviewLog,
)


class VideoSubmissionServiceError(Exception):
    """Raised when a video submission operation fails."""


def is_submission_administrator(user):
    """Check whether a user can administer video submissions."""

    return bool(
        user
        and user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) in ["ADMIN", "STAFF"]
        )
    )


def require_submission_administrator(user):
    if not is_submission_administrator(user):
        raise VideoSubmissionServiceError(
            "You do not have permission to perform this action."
        )


def get_student_profile(user):
    """Retrieve the student's own profile."""

    try:
        return StudentProfile.objects.get(user=user)
    except StudentProfile.DoesNotExist:
        raise VideoSubmissionServiceError(
            "Student profile does not exist."
        )


def validate_video_source(video_file=None, external_video_url=""):
    """Require exactly one video source."""

    has_file = bool(video_file)
    has_url = bool(external_video_url)

    if has_file == has_url:
        raise VideoSubmissionServiceError(
            "Provide either a video file or an external video URL, "
            "but not both."
        )


@transaction.atomic
def create_video_submission(
    student_user,
    competition_id,
    title,
    description="",
    video_file=None,
    external_video_url="",
    duration_seconds=0,
):
    """Create a student's video submission in draft status."""

    student = get_student_profile(student_user)

    validate_video_source(
        video_file=video_file,
        external_video_url=external_video_url,
    )

    from apps.competition.models import Competition

    try:
        competition = Competition.objects.get(pk=competition_id)
    except Competition.DoesNotExist:
        raise VideoSubmissionServiceError(
            "Competition does not exist."
        )

    if not competition.is_published:
        raise VideoSubmissionServiceError(
            "This competition is not published."
        )

    if not title or not title.strip():
        raise VideoSubmissionServiceError(
            "Video submission title is required."
        )

    if duration_seconds < 0:
        raise VideoSubmissionServiceError(
            "Video duration cannot be negative."
        )

    file_size = (
        video_file.size
        if video_file is not None
        else 0
    )

    submission = VideoSubmission.objects.create(
        student=student,
        competition=competition,
        title=title.strip(),
        description=description,
        video_file=video_file,
        external_video_url=external_video_url,
        duration_seconds=duration_seconds,
        file_size_bytes=file_size,
        status=VideoSubmission.Status.DRAFT,
    )

    return submission


@transaction.atomic
def submit_video_submission(submission_id, student_user):
    """Submit a student's draft video for assessment."""

    student = get_student_profile(student_user)

    try:
        submission = VideoSubmission.objects.select_for_update().get(
            pk=submission_id,
            student=student,
        )
    except VideoSubmission.DoesNotExist:
        raise VideoSubmissionServiceError(
            "Video submission does not exist or does not belong to you."
        )

    if submission.status not in [
        VideoSubmission.Status.DRAFT,
        VideoSubmission.Status.RESUBMISSION_REQUIRED,
    ]:
        raise VideoSubmissionServiceError(
            "This video submission cannot be submitted in its current state."
        )

    validate_video_source(
        video_file=submission.video_file,
        external_video_url=submission.external_video_url,
    )

    submission.status = VideoSubmission.Status.SUBMITTED
    submission.submitted_at = timezone.now()

    submission.save(
        update_fields=[
            "status",
            "submitted_at",
            "updated_at",
        ]
    )

    return submission


@transaction.atomic
def prepare_ai_video_assessment(submission_id):
    """
    Prepare a submission for external AI assessment.

    This creates a pending assessment record and returns the information
    required by an AI provider adapter. It does not call an AI provider.
    """

    try:
        submission = VideoSubmission.objects.select_for_update().get(
            pk=submission_id
        )
    except VideoSubmission.DoesNotExist:
        raise VideoSubmissionServiceError(
            "Video submission does not exist."
        )

    if submission.status not in [
        VideoSubmission.Status.SUBMITTED,
        VideoSubmission.Status.AI_PROCESSING,
    ]:
        raise VideoSubmissionServiceError(
            "Only submitted videos can enter AI assessment."
        )

    assessment, created = AIVideoAssessment.objects.get_or_create(
        submission=submission,
        defaults={
            "decision": AIVideoAssessment.Decision.PENDING,
        },
    )

    if not created and assessment.decision not in [
        AIVideoAssessment.Decision.PENDING,
        AIVideoAssessment.Decision.ERROR,
    ]:
        raise VideoSubmissionServiceError(
            "This video already has a completed AI assessment."
        )

    assessment.decision = AIVideoAssessment.Decision.PENDING
    assessment.error_message = ""
    assessment.assessed_at = None

    assessment.save(
        update_fields=[
            "decision",
            "error_message",
            "assessed_at",
            "updated_at",
        ]
    )

    submission.status = VideoSubmission.Status.AI_PROCESSING

    submission.save(
        update_fields=["status", "updated_at"]
    )

    return {
        "submission_id": submission.id,
        "title": submission.title,
        "description": submission.description,
        "video_file": (
            submission.video_file.name
            if submission.video_file
            else None
        ),
        "external_video_url": submission.external_video_url,
        "assessment_id": assessment.id,
        "assessment_status": assessment.decision,
    }


@transaction.atomic
def record_ai_video_assessment(
    submission_id,
    decision,
    provider="",
    model_version="",
    assessment_reference="",
    score=None,
    assessment_details=None,
    error_message="",
):
    """
    Save the result returned by an external AI assessment provider.

    AI decisions are recorded for human review. They do not automatically
    approve or reject a student's submission.
    """

    valid_decisions = [
        AIVideoAssessment.Decision.QUALIFIED,
        AIVideoAssessment.Decision.NOT_QUALIFIED,
        AIVideoAssessment.Decision.NEEDS_HUMAN_REVIEW,
        AIVideoAssessment.Decision.ERROR,
    ]

    decision = str(decision).upper()

    if decision not in valid_decisions:
        raise VideoSubmissionServiceError(
            "Invalid AI assessment decision."
        )

    try:
        submission = VideoSubmission.objects.select_for_update().get(
            pk=submission_id
        )
    except VideoSubmission.DoesNotExist:
        raise VideoSubmissionServiceError(
            "Video submission does not exist."
        )

    if submission.status != VideoSubmission.Status.AI_PROCESSING:
        raise VideoSubmissionServiceError(
            "This submission is not awaiting AI assessment."
        )

    if score is not None:
        try:
            score = Decimal(str(score))
        except (InvalidOperation, TypeError, ValueError):
            raise VideoSubmissionServiceError(
                "AI assessment score must be a valid number."
            )

        if not score.is_finite() or score < 0 or score > 100:
            raise VideoSubmissionServiceError(
                "AI assessment score must be between 0 and 100."
            )

    assessment, created = AIVideoAssessment.objects.get_or_create(
        submission=submission,
        defaults={
            "decision": AIVideoAssessment.Decision.PENDING,
        },
    )

    assessment.provider = provider
    assessment.model_version = model_version
    assessment.assessment_reference = assessment_reference
    assessment.score = score
    assessment.decision = decision
    assessment.assessment_details = assessment_details or {}
    assessment.error_message = error_message
    assessment.assessed_at = timezone.now()

    assessment.save()

    previous_status = submission.status

    submission.status = VideoSubmission.Status.UNDER_REVIEW

    submission.save(
        update_fields=["status", "updated_at"]
    )

    VideoReviewLog.objects.create(
        submission=submission,
        previous_status=previous_status,
        new_status=submission.status,
        feedback=(
            f"AI assessment recorded: {decision}. "
            "Human review is required."
        ),
    )

    return assessment


@transaction.atomic
def review_video_submission(
    submission_id,
    reviewer,
    decision,
    feedback="",
):
    """Allow an authorized administrator to review a video submission."""

    require_submission_administrator(reviewer)

    allowed_decisions = [
        VideoSubmission.Status.APPROVED,
        VideoSubmission.Status.REJECTED,
        VideoSubmission.Status.RESUBMISSION_REQUIRED,
    ]

    decision = str(decision).upper()

    if decision not in allowed_decisions:
        raise VideoSubmissionServiceError(
            "Invalid human review decision."
        )

    try:
        submission = VideoSubmission.objects.select_for_update().get(
            pk=submission_id
        )
    except VideoSubmission.DoesNotExist:
        raise VideoSubmissionServiceError(
            "Video submission does not exist."
        )

    if submission.status != VideoSubmission.Status.UNDER_REVIEW:
        raise VideoSubmissionServiceError(
            "Only submissions under review can be reviewed."
        )

    previous_status = submission.status

    submission.status = decision
    submission.reviewed_by = reviewer
    submission.reviewed_at = timezone.now()
    submission.reviewer_feedback = feedback

    submission.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "reviewer_feedback",
            "updated_at",
        ]
    )

    VideoReviewLog.objects.create(
        submission=submission,
        reviewer=reviewer,
        previous_status=previous_status,
        new_status=decision,
        feedback=feedback,
    )

    return submission


def get_student_video_submissions(student_user):
    """Return only the authenticated student's video submissions."""

    student = get_student_profile(student_user)

    return (
        VideoSubmission.objects.filter(student=student)
        .select_related("competition", "reviewed_by")
        .order_by("-created_at")
    )


def get_administrator_video_submissions(user, submission_status=None):
    """Return video submissions to authorized administrators."""

    require_submission_administrator(user)

    submissions = VideoSubmission.objects.all().select_related(
        "student",
        "competition",
        "reviewed_by",
    )

    if submission_status:
        if submission_status not in VideoSubmission.Status.values:
            raise VideoSubmissionServiceError(
                "Invalid video submission status."
            )

        submissions = submissions.filter(status=submission_status)

    return submissions.order_by("-created_at")
