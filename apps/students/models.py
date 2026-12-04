
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class StudentProfile(models.Model):
    class CompetitionCategory(models.TextChoices):
        PRIMARY_JUNIOR = "PRIMARY_JUNIOR", "Primary Junior (Primary 3–4)"
        PRIMARY_SENIOR = "PRIMARY_SENIOR", "Primary Senior (Primary 5–6)"
        JUNIOR_SECONDARY = "JUNIOR_SECONDARY", "Junior Secondary (JSS 1–3)"
        SENIOR_SECONDARY = "SENIOR_SECONDARY", "Senior Secondary (SS1–SS3)"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )

    registration_number = models.CharField(max_length=30, unique=True)
    date_of_birth = models.DateField(null=True, blank=True)
    school_name = models.CharField(max_length=255)
    school_address = models.TextField(blank=True)
    class_level = models.CharField(max_length=30)

    competition_category = models.CharField(
        max_length=30,
        choices=CompetitionCategory.choices,
    )

    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="Nigeria")
    is_approved = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.registration_number} - {self.user.username}"


class GuardianProfile(models.Model):
    class Relationship(models.TextChoices):
        FATHER = "FATHER", "Father"
        MOTHER = "MOTHER", "Mother"
        GUARDIAN = "GUARDIAN", "Legal Guardian"
        OTHER = "OTHER", "Other"

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="guardians",
    )

    full_name = models.CharField(max_length=255)
    relationship = models.CharField(
        max_length=20,
        choices=Relationship.choices,
    )
    phone_number = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    is_primary_contact = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.full_name} - {self.student.registration_number}"


class GuardianStudentLink(models.Model):
    guardian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="guardian_student_links",
    )

    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="guardian_account_links",
    )

    guardian_contact = models.OneToOneField(
        GuardianProfile,
        on_delete=models.CASCADE,
        related_name="account_link",
    )

    linked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_guardian_student_links",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("guardian", "student"),
                name="unique_guardian_student_account_link",
            )
        ]

    def clean(self):
        if self.guardian_id and self.guardian.role != "GUARDIAN":
            raise ValidationError({
                "guardian": "The linked account must have the GUARDIAN role."
            })

        if (
            self.guardian_contact_id
            and self.student_id
            and self.guardian_contact.student_id != self.student_id
        ):
            raise ValidationError({
                "guardian_contact": (
                    "The guardian contact record must belong to the selected student."
                )
            })

    def __str__(self):
        return (
            f"{self.guardian.username} - "
            f"{self.student.registration_number}"
        )
