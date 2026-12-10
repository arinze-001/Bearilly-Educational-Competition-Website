
from django.contrib.auth.models import AbstractUser
from django.db import models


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
        help_text="Specific permissions for this legacy account.",
        verbose_name="user permissions",
    )

    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        TEACHER = "TEACHER", "Teacher"
        ADMIN = "ADMIN", "Administrator"
        JUDGE = "JUDGE", "Judge"
        STAFF = "STAFF", "Staff"
        GUARDIAN = "GUARDIAN", "Guardian"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True,
    )

    email = models.EmailField(unique=True)

    profile_picture = models.ImageField(
        upload_to="profile_pictures/%Y/%m/",
        blank=True,
        null=True,
    )

    is_email_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} ({self.role})"
