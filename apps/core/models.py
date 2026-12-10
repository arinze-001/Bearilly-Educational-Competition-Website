
import secrets
import string
from decimal import Decimal

from django.contrib.auth.models import AbstractUser, UserManager
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class AcademicCategory(models.TextChoices):
    PRIMARY = "Primary", "Primary"
    JUNIOR_SECONDARY = "Junior Secondary", "Junior Secondary"
    SENIOR_SECONDARY = "Senior Secondary", "Senior Secondary"


class StudentClass(models.TextChoices):
    PRIMARY_3 = "Primary 3", "Primary 3"
    PRIMARY_4 = "Primary 4", "Primary 4"
    PRIMARY_5 = "Primary 5", "Primary 5"
    PRIMARY_6 = "Primary 6", "Primary 6"
    JSS_1 = "JSS 1", "JSS 1"
    JSS_2 = "JSS 2", "JSS 2"
    JSS_3 = "JSS 3", "JSS 3"
    SS_1 = "SS1", "SS1"
    SS_2 = "SS2", "SS2"
    SS_3 = "SS3", "SS3"


class CompetitionStage(models.IntegerChoices):
    STAGE_1 = 1, "Stage 1"
    STAGE_2 = 2, "Stage 2"
    STAGE_3 = 3, "Stage 3"
    STAGE_4 = 4, "Stage 4"


def new_competition_id():
    suffix = "".join(
        secrets.choice(string.ascii_uppercase + string.digits)
        for _ in range(4)
    )
    return f"BEC-{timezone.localdate().year}-{suffix}"


class CoreUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", "admin")
        return super().create_superuser(
            username,
            email=email,
            password=password,
            **extra_fields,
        )


class User(AbstractUser):
    groups = models.ManyToManyField(
        "auth.Group",
        blank=True,
        related_name="legacy_core_user_set",
        related_query_name="legacy_core_user",
    )

    user_permissions = models.ManyToManyField(
        "auth.Permission",
        blank=True,
        related_name="legacy_core_user_set",
        related_query_name="legacy_core_user",
    )

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        ADMIN = "admin", "Admin"

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.STUDENT,
    )
    competition_id = models.CharField(
        max_length=13,
        unique=True,
        editable=False,
    )
    date_of_birth = models.DateField(null=True, blank=True)
    school_name = models.CharField(max_length=255, blank=True)
    student_class = models.CharField(
        max_length=10,
        choices=StudentClass.choices,
        blank=True,
    )
    academic_category = models.CharField(
        max_length=30,
        choices=AcademicCategory.choices,
        blank=True,
    )
    favorite_subject = models.CharField(max_length=100, blank=True)
    parent_name = models.CharField(max_length=255, blank=True)
    parent_phone = models.CharField(max_length=30, blank=True)
    parent_email = models.EmailField(blank=True)
    parent_consent = models.BooleanField(default=False)
    profile_picture = models.ImageField(
        upload_to="profile_pictures/%Y/%m/",
        blank=True,
        null=True,
    )
    current_stage = models.PositiveSmallIntegerField(
        choices=CompetitionStage.choices,
        default=CompetitionStage.STAGE_1,
    )
    qualified_for_finale = models.BooleanField(default=False)
    email = models.EmailField(unique=True)

    objects = CoreUserManager()

    def save(self, *args, **kwargs):
        if not self.competition_id:
            for _ in range(10):
                candidate = new_competition_id()
                if not type(self).objects.filter(
                    competition_id=candidate
                ).exists():
                    self.competition_id = candidate
                    break
            else:
                raise RuntimeError("Unable to generate a unique competition ID.")

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.role})"


class Exam(models.Model):
    subject = models.CharField(max_length=100)
    academic_category = models.CharField(
        max_length=30,
        choices=AcademicCategory.choices,
    )
    duration_minutes = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )

    def __str__(self):
        return f"{self.subject} - {self.academic_category}"


class Question(models.Model):
    class CorrectOption(models.TextChoices):
        A = "A", "A"
        B = "B", "B"
        C = "C", "C"
        D = "D", "D"

    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    question_text = models.TextField()
    option_a = models.CharField(max_length=500)
    option_b = models.CharField(max_length=500)
    option_c = models.CharField(max_length=500)
    option_d = models.CharField(max_length=500)
    correct_option = models.CharField(
        max_length=1,
        choices=CorrectOption.choices,
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.question_text[:100]


class ExamAttempt(models.Model):
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="exam_attempts",
        limit_choices_to={"role": User.Role.STUDENT},
    )
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name="attempts",
    )
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    passed = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "exam"],
                name="one_exam_attempt_per_student",
            ),
            models.CheckConstraint(
                condition=models.Q(score__gte=0, score__lte=100),
                name="exam_attempt_score_between_0_and_100",
            ),
        ]
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.student.competition_id} - {self.exam}"


class Prize(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    unlocked_at_stage = models.PositiveSmallIntegerField(
        choices=CompetitionStage.choices,
    )
    claimed_by = models.ManyToManyField(
        User,
        blank=True,
        related_name="claimed_prizes",
        limit_choices_to={"role": User.Role.STUDENT},
    )

    def __str__(self):
        return self.title


class VideoSubmission(models.Model):
    class ReviewStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        OVERRIDDEN = "overridden", "Overridden"

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="video_submissions",
        limit_choices_to={"role": User.Role.STUDENT},
    )
    video_url_or_file = models.CharField(
        max_length=2048,
        help_text="An external video URL or a path to a locally stored file.",
    )
    pitch_transcript = models.TextField(blank=True)
    ai_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    ai_feedback = models.TextField(blank=True)
    admin_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    review_status = models.CharField(
        max_length=10,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    qualified_stage_3 = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(ai_score__isnull=True)
                    | models.Q(ai_score__gte=0, ai_score__lte=100)
                ),
                name="video_ai_score_between_0_and_100",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(admin_score__isnull=True)
                    | models.Q(admin_score__gte=0, admin_score__lte=100)
                ),
                name="video_admin_score_between_0_and_100",
            ),
        ]

    def __str__(self):
        return f"Video submission by {self.student.competition_id}"


class Product(models.Model):
    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="products",
        limit_choices_to={"role": User.Role.STUDENT},
    )
    title = models.CharField(max_length=255)
    template_type = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price_display = models.CharField(max_length=100, blank=True)
    approval_status = models.CharField(
        max_length=10,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
    )
    support_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.title


class ProductSupport(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="supports",
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="product_supports",
        limit_choices_to={"role": User.Role.STUDENT},
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("product", "student"),
                name="one_product_support_per_student",
            ),
        ]


class ProductOrderRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONTACTED = "contacted", "Contacted"
        DECLINED = "declined", "Declined"

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="order_requests",
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="product_order_requests",
        limit_choices_to={"role": User.Role.STUDENT},
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("product", "student"),
                name="one_product_order_request_per_student",
            ),
        ]
        ordering = ["-created_at", "-pk"]


class Notification(models.Model):
    class Type(models.TextChoices):
        STAGE_PASSED = "stage_passed", "Stage passed"
        PRIZE_UNLOCKED = "prize_unlocked", "Prize unlocked"
        AI_VIDEO_RESULT = "ai_video_result", "AI video result"
        ADMIN_VIDEO_RESULT = "admin_video_result", "Admin video result"
        PRODUCT_APPROVED = "product_approved", "Product approved"
        FINALE_QUALIFIED = "finale_qualified", "Grand finale qualification"

    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="core_notifications",
        related_query_name="core_notification",
    )
    notification_type = models.CharField(max_length=32, choices=Type.choices)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"{self.title} ({self.recipient.username})"
