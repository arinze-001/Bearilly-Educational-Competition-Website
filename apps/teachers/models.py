
from django.conf import settings
from django.db import models


class TeacherProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_profile",
    )

    employee_number = models.CharField(max_length=30, unique=True)
    date_of_birth = models.DateField(null=True, blank=True)
    qualification = models.CharField(max_length=255, blank=True)
    specialization = models.CharField(max_length=255, blank=True)
    school_name = models.CharField(max_length=255, blank=True)
    address = models.TextField(blank=True)
    bio = models.TextField(blank=True)
    date_employed = models.DateField(null=True, blank=True)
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
        return f"{self.teacher.employee_number} - {self.category}"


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
        return f"{self.teacher.employee_number} - {self.examination.title}"


class TeacherQuestionSubmission(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending Review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    class Difficulty(models.TextChoices):
        EASY = "EASY", "Easy"
        MEDIUM = "MEDIUM", "Medium"
        HARD = "HARD", "Hard"

    teacher = models.ForeignKey(
        TeacherProfile,
        on_delete=models.PROTECT,
        related_name="question_submissions",
    )

    examination = models.ForeignKey(
        "examinations.Examination",
        on_delete=models.PROTECT,
        related_name="teacher_question_submissions",
    )

    question_text = models.TextField()
    explanation = models.TextField(blank=True)

    difficulty = models.CharField(
        max_length=10,
        choices=Difficulty.choices,
        default=Difficulty.MEDIUM,
    )

    marks = models.PositiveIntegerField(default=1)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    review_feedback = models.TextField(blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_teacher_questions",
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)

    approved_question = models.OneToOneField(
        "examinations.Question",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="teacher_submission",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"Question submission #{self.pk} "
            f"- {self.teacher.employee_number} "
            f"- {self.get_status_display()}"
        )


class TeacherQuestionOption(models.Model):
    submission = models.ForeignKey(
        TeacherQuestionSubmission,
        on_delete=models.CASCADE,
        related_name="options",
    )

    option_label = models.CharField(max_length=5)
    option_text = models.TextField()
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["option_label"]
        constraints = [
            models.UniqueConstraint(
                fields=["submission", "option_label"],
                name="unique_teacher_submission_option_label",
            )
        ]

    def __str__(self):
        return f"{self.option_label} - Submission {self.submission_id}"
