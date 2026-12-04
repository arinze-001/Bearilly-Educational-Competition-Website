
from django.db import transaction
from django.utils import timezone

from apps.students.models import StudentProfile
from apps.results.models import ExaminationResult
from apps.prizes.models import Prize, PrizeRedemption


ACTIVE_REDEMPTION_STATUSES = [
    PrizeRedemption.Status.PENDING,
    PrizeRedemption.Status.APPROVED,
    PrizeRedemption.Status.FULFILLED,
]


class PrizeServiceError(Exception):
    """Raised when a prize operation cannot be completed."""


def require_prize_student(user):
    """Ensure that the account is an authenticated student."""

    if (
        not user
        or not user.is_authenticated
        or getattr(user, "role", None) != "STUDENT"
    ):
        raise PrizeServiceError(
            "Only authenticated student accounts can perform this action."
        )


def is_prize_administrator(user):
    """Check whether a user has administrative prize permissions."""

    return bool(
        user
        and user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) == "ADMIN"
        )
    )


def require_prize_administrator(user):
    """Reject users who cannot administer prize redemptions."""

    if not is_prize_administrator(user):
        raise PrizeServiceError(
            "You do not have permission to perform this action."
        )


def get_student_profile(user):
    """Retrieve the authenticated student's profile."""

    require_prize_student(user)

    try:
        return StudentProfile.objects.get(user=user)
    except StudentProfile.DoesNotExist:
        raise PrizeServiceError(
            "Student profile does not exist."
        )


def update_prize_availability(prize):
    """Persist inventory and synchronize prize availability."""

    if not prize.is_published or not prize.category.is_active:
        prize.availability = Prize.Availability.INACTIVE

    elif prize.quantity_available <= 0:
        prize.availability = Prize.Availability.OUT_OF_STOCK

    else:
        prize.availability = Prize.Availability.AVAILABLE

    prize.save(
        update_fields=[
            "quantity_available",
            "availability",
            "updated_at",
        ]
    )

    return prize


def get_eligible_prizes(student_user, examination_result_id):
    """Return published prizes the student qualifies for."""

    student = get_student_profile(student_user)

    try:
        result = ExaminationResult.objects.get(
            pk=examination_result_id,
            student=student,
        )
    except ExaminationResult.DoesNotExist:
        raise PrizeServiceError(
            "Examination result does not exist or does not belong to you."
        )

    if (
        result.qualification_status
        != ExaminationResult.QualificationStatus.PASSED
    ):
        return Prize.objects.none()

    return (
        Prize.objects.filter(
            is_published=True,
            category__is_active=True,
            availability=Prize.Availability.AVAILABLE,
            quantity_available__gt=0,
            minimum_percentage__lte=result.percentage,
        )
        .select_related("category")
        .order_by("name")
    )


@transaction.atomic
def request_prize(student_user, prize_id, examination_result_id):
    """
    Create an eligible student's redemption request.

    One unit of inventory is reserved when the request is created.
    """

    require_prize_student(student_user)

    try:
        student = StudentProfile.objects.select_for_update().get(
            user=student_user
        )
    except StudentProfile.DoesNotExist:
        raise PrizeServiceError(
            "Student profile does not exist."
        )

    try:
        result = ExaminationResult.objects.select_for_update().get(
            pk=examination_result_id,
            student=student,
        )
    except ExaminationResult.DoesNotExist:
        raise PrizeServiceError(
            "Examination result does not exist or does not belong to you."
        )

    if (
        result.qualification_status
        != ExaminationResult.QualificationStatus.PASSED
    ):
        raise PrizeServiceError(
            "You must pass the examination before requesting a prize."
        )

    try:
        prize = (
            Prize.objects.select_for_update()
            .select_related("category")
            .get(pk=prize_id)
        )
    except Prize.DoesNotExist:
        raise PrizeServiceError(
            "Prize does not exist."
        )

    if not prize.is_published:
        raise PrizeServiceError(
            "This prize is not currently published."
        )

    if not prize.category.is_active:
        raise PrizeServiceError(
            "This prize category is inactive."
        )

    if result.percentage < prize.minimum_percentage:
        raise PrizeServiceError(
            f"You need at least {prize.minimum_percentage}% "
            "to qualify for this prize."
        )

    if prize.quantity_available <= 0:
        update_prize_availability(prize)

        raise PrizeServiceError(
            "This prize is out of stock."
        )

    if prize.availability != Prize.Availability.AVAILABLE:
        raise PrizeServiceError(
            "This prize is currently unavailable."
        )

    existing_redemption = PrizeRedemption.objects.filter(
        student=student,
        prize=prize,
        examination_result=result,
        status__in=ACTIVE_REDEMPTION_STATUSES,
    ).exists()

    if existing_redemption:
        raise PrizeServiceError(
            "You already have an active redemption for this prize "
            "using this examination result."
        )

    redemption = PrizeRedemption.objects.create(
        student=student,
        prize=prize,
        examination_result=result,
        status=PrizeRedemption.Status.PENDING,
    )

    prize.quantity_available -= 1

    update_prize_availability(prize)

    return redemption


@transaction.atomic
def review_prize_redemption(
    redemption_id,
    reviewer,
    decision,
    admin_notes="",
):
    """
    Allow an authorized administrator to approve or reject a request.

    Rejected requests return their reserved stock to inventory.
    """

    require_prize_administrator(reviewer)

    decision = str(decision).upper()

    if decision not in (
        PrizeRedemption.Status.APPROVED,
        PrizeRedemption.Status.REJECTED,
    ):
        raise PrizeServiceError(
            "Invalid redemption review decision."
        )

    try:
        redemption = PrizeRedemption.objects.select_for_update().get(
            pk=redemption_id
        )
    except PrizeRedemption.DoesNotExist:
        raise PrizeServiceError(
            "Prize redemption does not exist."
        )

    if redemption.status != PrizeRedemption.Status.PENDING:
        raise PrizeServiceError(
            "Only pending redemptions can be reviewed."
        )

    redemption.status = decision
    redemption.reviewed_by = reviewer
    redemption.reviewed_at = timezone.now()
    redemption.admin_notes = admin_notes

    redemption.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "admin_notes",
        ]
    )

    if decision == PrizeRedemption.Status.REJECTED:
        prize = (
            Prize.objects.select_for_update()
            .select_related("category")
            .get(pk=redemption.prize_id)
        )

        prize.quantity_available += 1

        update_prize_availability(prize)

    return redemption


@transaction.atomic
def fulfill_prize_redemption(redemption_id, reviewer):
    """Mark an approved redemption as fulfilled."""

    require_prize_administrator(reviewer)

    try:
        redemption = PrizeRedemption.objects.select_for_update().get(
            pk=redemption_id
        )
    except PrizeRedemption.DoesNotExist:
        raise PrizeServiceError(
            "Prize redemption does not exist."
        )

    if redemption.status != PrizeRedemption.Status.APPROVED:
        raise PrizeServiceError(
            "Only approved prize redemptions can be fulfilled."
        )

    redemption.status = PrizeRedemption.Status.FULFILLED
    redemption.fulfilled_at = timezone.now()

    redemption.save(
        update_fields=[
            "status",
            "fulfilled_at",
        ]
    )

    return redemption


@transaction.atomic
def cancel_prize_redemption(redemption_id, student_user):
    """
    Allow a student to cancel their own pending redemption.

    Reserved stock is returned to inventory.
    """

    student = get_student_profile(student_user)

    try:
        redemption = PrizeRedemption.objects.select_for_update().get(
            pk=redemption_id,
            student=student,
        )
    except PrizeRedemption.DoesNotExist:
        raise PrizeServiceError(
            "Prize redemption does not exist or does not belong to you."
        )

    if redemption.status != PrizeRedemption.Status.PENDING:
        raise PrizeServiceError(
            "Only pending prize redemptions can be cancelled."
        )

    prize = (
        Prize.objects.select_for_update()
        .select_related("category")
        .get(pk=redemption.prize_id)
    )

    redemption.status = PrizeRedemption.Status.CANCELLED

    redemption.save(
        update_fields=["status"]
    )

    prize.quantity_available += 1

    update_prize_availability(prize)

    return redemption
