
from django.conf import settings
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

    registration_number = models.CharField(
        max_length=30,
        unique=True,
    )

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
