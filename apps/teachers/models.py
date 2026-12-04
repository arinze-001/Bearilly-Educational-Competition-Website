
from django.conf import settings
from django.db import models


class TeacherProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_profile",
    )

    employee_number = models.CharField(
        max_length=30,
        unique=True,
    )

    date_of_birth = models.DateField(
        null=True,
        blank=True,
    )

    qualification = models.CharField(
        max_length=255,
        blank=True,
    )

    specialization = models.CharField(
        max_length=255,
        blank=True,
    )

    school_name = models.CharField(
        max_length=255,
        blank=True,
    )

    address = models.TextField(blank=True)

    bio = models.TextField(blank=True)

    date_employed = models.DateField(
        null=True,
        blank=True,
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.employee_number} - {self.user.username}"


class TeacherCompetitionAssignment(models.Model):
    teacher = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        related_name="competition_assignments",
    )

    category = models.ForeignKey(
        "competition.CompetitionCategory",
        on_delete=models.CASCADE,
        related_name="teacher_assignments",
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["teacher", "category"],
                name="unique_teacher_competition_category",
            )
        ]

    def __str__(self):
        return (
            f"{self.teacher.employee_number} - "
            f"{self.category}"
        )


class TeacherExaminationAssignment(models.Model):
    teacher = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        related_name="examination_assignments",
    )

    examination = models.ForeignKey(
        "examinations.Examination",
        on_delete=models.CASCADE,
        related_name="teacher_assignments",
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["teacher", "examination"],
                name="unique_teacher_examination",
            )
        ]

    def __str__(self):
        return (
            f"{self.teacher.employee_number} - "
            f"{self.examination.title}"
        )
