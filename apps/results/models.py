
from django.db import models


class ExaminationResult(models.Model):
    class QualificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PASSED = "PASSED", "Passed"
        FAILED = "FAILED", "Failed"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"

    attempt = models.OneToOneField(
        "examinations.ExaminationAttempt",
        on_delete=models.PROTECT,
        related_name="result",
    )

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.PROTECT,
        related_name="examination_results",
    )

    competition = models.ForeignKey(
        "competition.Competition",
        on_delete=models.PROTECT,
        related_name="examination_results",
    )

    category = models.ForeignKey(
        "competition.CompetitionCategory",
        on_delete=models.PROTECT,
        related_name="examination_results",
    )

    total_questions = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    incorrect_answers = models.PositiveIntegerField(default=0)
    unanswered_questions = models.PositiveIntegerField(default=0)

    total_marks = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
    )

    marks_obtained = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
    )

    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
    )

    qualification_status = models.CharField(
        max_length=20,
        choices=QualificationStatus.choices,
        default=QualificationStatus.PENDING,
    )

    graded_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-percentage", "-graded_at"]

    def __str__(self):
        return f"{self.student.registration_number} - {self.percentage}%"


class ResultAuditLog(models.Model):
    result = models.ForeignKey(
        ExaminationResult,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )

    action = models.CharField(max_length=100)
    previous_value = models.JSONField(default=dict, blank=True)
    new_value = models.JSONField(default=dict, blank=True)

    performed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - Result {self.result_id}"
