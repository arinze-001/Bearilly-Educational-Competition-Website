
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Competition(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        REGISTRATION_OPEN = "REGISTRATION_OPEN", "Registration Open"
        REGISTRATION_CLOSED = "REGISTRATION_CLOSED", "Registration Closed"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)

    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    registration_start = models.DateTimeField(null=True, blank=True)
    registration_end = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    is_published = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class CompetitionCategory(models.Model):
    class Level(models.TextChoices):
        PRIMARY_JUNIOR = "PRIMARY_JUNIOR", "Primary Junior"
        PRIMARY_SENIOR = "PRIMARY_SENIOR", "Primary Senior"
        JUNIOR_SECONDARY = "JUNIOR_SECONDARY", "Junior Secondary"
        SENIOR_SECONDARY = "SENIOR_SECONDARY", "Senior Secondary"

    level = models.CharField(max_length=30, choices=Level.choices)
    minimum_questions = models.PositiveIntegerField(default=40)
    examination_duration_minutes = models.PositiveIntegerField(default=60)
    pass_mark_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=50.0,
    )
    is_active = models.BooleanField(default=True)

    competition = models.ForeignKey(
        Competition,
        on_delete=models.CASCADE,
        related_name="categories",
    )

    class Meta:
        unique_together = ("competition", "level")

    def __str__(self):
        return f"{self.competition.name} - {self.get_level_display()}"


class Subject(models.Model):
    competition = models.ForeignKey(
        Competition,
        on_delete=models.CASCADE,
        related_name="subjects",
    )

    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=170)
    description = models.TextField(blank=True)

    available_categories = models.ManyToManyField(
        CompetitionCategory,
        blank=True,
        related_name="available_subjects",
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)
        constraints = [
            models.UniqueConstraint(
                fields=("competition", "name"),
                name="unique_subject_name_per_competition",
            ),
            models.UniqueConstraint(
                fields=("competition", "slug"),
                name="unique_subject_slug_per_competition",
            ),
        ]

    def clean(self):
        super().clean()

        if self.pk and self.competition_id:
            invalid_categories = self.available_categories.exclude(
                competition_id=self.competition_id
            )

            if invalid_categories.exists():
                raise ValidationError({
                    "available_categories": (
                        "All selected categories must belong "
                        "to this subject's competition."
                    )
                })

    def __str__(self):
        return f"{self.name} - {self.competition.name}"


class CompetitionRegistration(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    registered_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_competition_registrations",
    )

    category = models.ForeignKey(
        CompetitionCategory,
        on_delete=models.PROTECT,
        related_name="registrations",
    )

    competition = models.ForeignKey(
        Competition,
        on_delete=models.CASCADE,
        related_name="registrations",
    )

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.CASCADE,
        related_name="competition_registrations",
    )

    class Meta:
        unique_together = ("student", "competition")

    def save(self, *args, **kwargs):
        previous_status = None

        if self.pk:
            previous_status = (
                CompetitionRegistration.objects
                .filter(pk=self.pk)
                .values_list("status", flat=True)
                .first()
            )

        status_changed = previous_status != self.status

        if self.status == self.Status.PENDING:
            self.reviewed_at = None
            self.reviewed_by = None

        elif self.status in (
            self.Status.APPROVED,
            self.Status.REJECTED,
        ):
            if status_changed or not self.reviewed_at:
                self.reviewed_at = timezone.now()

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} - {self.competition.name}"
