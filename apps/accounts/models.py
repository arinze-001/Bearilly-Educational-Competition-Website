
import secrets
import string

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


def new_competition_id():
    suffix = "".join(
        secrets.choice(string.ascii_uppercase + string.digits)
        for _ in range(4)
    )
    return f"BEC-{timezone.localdate().year}-{suffix}"


class User(AbstractUser):
    groups = models.ManyToManyField(
        "auth.Group",
        blank=True,
        related_name="legacy_accounts_user_set",
        related_query_name="legacy_accounts_user",
        help_text="The groups this legacy account belongs to.",
        verbose_name="groups",
    )

    user_permissions = models.ManyToManyField(
        "auth.Permission",
        blank=True,
        related_name="legacy_accounts_user_set",
        related_query_name="legacy_accounts_user",
        help_text="Specific permissions this legacy account has.",
        verbose_name="user permissions",
    )

    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        TEACHER = "TEACHER", "Teacher"
        ADMIN = "ADMIN", "Administrator"
        JUDGE = "JUDGE", "Judge"
        STAFF = "STAFF", "Staff"
        GUARDIAN = "GUARDIAN", "Guardian"

    class CompetitionStage(models.IntegerChoices):
        STAGE_1 = 1, "Stage 1"
        STAGE_2 = 2, "Stage 2"
        STAGE_3 = 3, "Stage 3"
        STAGE_4 = 4, "Stage 4"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )

    phone_number = models.CharField(max_length=20, blank=True)
    email = models.EmailField(unique=True)

    profile_picture = models.ImageField(
        upload_to="profile_pictures/%Y/%m/",
        blank=True,
        null=True,
    )

    is_email_verified = models.BooleanField(default=False)

    competition_id = models.CharField(
        max_length=13,
        unique=True,
        editable=False,
        null=True,
        blank=True,
    )

    current_stage = models.PositiveSmallIntegerField(
        choices=CompetitionStage.choices,
        default=CompetitionStage.STAGE_1,
    )

    qualified_for_finale = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.competition_id:
            for _ in range(20):
                candidate = new_competition_id()

                if not type(self).objects.filter(
                    competition_id=candidate
                ).exists():
                    self.competition_id = candidate
                    break
            else:
                raise RuntimeError(
                    "Unable to generate a unique competition ID."
                )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.role})"


class EmailVerificationOTP(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="email_verification_otps",
    )

    code_hash = models.CharField(max_length=256)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["user", "created_at"],
                name="email_otp_user_created_idx",
            ),
        ]

    def __str__(self):
        return f"Email OTP for user {self.user_id}"
