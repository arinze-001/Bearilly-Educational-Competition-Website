
from django.conf import settings
from django.db import models

from apps.submissions.storage import CloudinaryVideoStorage


class VideoSubmission(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        AI_PROCESSING = "AI_PROCESSING", "AI Processing"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        RESUBMISSION_REQUIRED = "RESUBMISSION_REQUIRED", "Resubmission Required"

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.PROTECT,
        related_name="video_submissions",
    )

    competition = models.ForeignKey(
        "competition.Competition",
        on_delete=models.PROTECT,
        related_name="video_submissions",
    )

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    video_file = models.FileField(
        upload_to="bearilly/videos/%Y/%m/",
        storage=CloudinaryVideoStorage(),
        blank=True,
        null=True,
    )

    external_video_url = models.URLField(blank=True)

    duration_seconds = models.PositiveIntegerField(default=0)
    file_size_bytes = models.PositiveBigIntegerField(default=0)

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_video_submissions",
    )

    reviewer_feedback = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.student.registration_number}"


class AIVideoAssessment(models.Model):
    class Decision(models.TextChoices):
        PENDING = "PENDING", "Pending"
        QUALIFIED = "QUALIFIED", "Qualified"
        NOT_QUALIFIED = "NOT_QUALIFIED", "Not Qualified"
        NEEDS_HUMAN_REVIEW = "NEEDS_HUMAN_REVIEW", "Needs Human Review"
        ERROR = "ERROR", "Assessment Error"

    submission = models.OneToOneField(
        VideoSubmission,
        on_delete=models.CASCADE,
        related_name="ai_assessment",
    )

    provider = models.CharField(max_length=100, blank=True)
    model_version = models.CharField(max_length=100, blank=True)

    assessment_reference = models.CharField(max_length=255, blank=True)

    score = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
    )

    decision = models.CharField(
        max_length=30,
        choices=Decision.choices,
        default=Decision.PENDING,
    )

    assessment_details = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)

    assessed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AI assessment - Submission {self.submission_id}"


class VideoReviewLog(models.Model):
    submission = models.ForeignKey(
        VideoSubmission,
        on_delete=models.CASCADE,
        related_name="review_logs",
    )

    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    previous_status = models.CharField(max_length=30, blank=True)
    new_status = models.CharField(max_length=30)

    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Review - Submission {self.submission_id}"
