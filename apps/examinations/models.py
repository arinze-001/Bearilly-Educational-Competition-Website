
from django.db import models


class Examination(models.Model):
    competition_category = models.ForeignKey(
        "competition.CompetitionCategory",
        on_delete=models.PROTECT,
        related_name="examinations",
    )

    subject = models.ForeignKey(
        "competition.Subject",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="examinations",
    )

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    total_questions = models.PositiveIntegerField(default=40)
    duration_minutes = models.PositiveIntegerField(default=60)

    randomize_questions = models.BooleanField(default=True)
    randomize_options = models.BooleanField(default=True)

    is_published = models.BooleanField(default=False)

    answer_release_delay_hours = models.PositiveIntegerField(
        default=24,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class ExaminationAttempt(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        SUBMITTED = "SUBMITTED", "Submitted"
        AUTO_SUBMITTED = "AUTO_SUBMITTED", "Automatically Submitted"
        GRADED = "GRADED", "Graded"

    examination = models.ForeignKey(
        Examination,
        on_delete=models.PROTECT,
        related_name="attempts",
    )

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.PROTECT,
        related_name="examination_attempts",
    )

    attempt_number = models.PositiveIntegerField(default=1)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.IN_PROGRESS,
    )

    started_at = models.DateTimeField(auto_now_add=True)
    deadline_at = models.DateTimeField()

    submitted_at = models.DateTimeField(null=True, blank=True)
    answers_released_at = models.DateTimeField(null=True, blank=True)

    total_marks = models.PositiveIntegerField(default=0)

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

    is_passed = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["examination", "student"],
                name="one_attempt_per_student_exam",
            ),
        ]

    def __str__(self):
        return f"{self.examination.title} - {self.student.registration_number}"


class Question(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "EASY", "Easy"
        MEDIUM = "MEDIUM", "Medium"
        HARD = "HARD", "Hard"

    category = models.ForeignKey(
        "competition.CompetitionCategory",
        on_delete=models.CASCADE,
        related_name="questions",
    )

    subject = models.ForeignKey(
        "competition.Subject",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="questions",
    )

    question_text = models.TextField()
    explanation = models.TextField(blank=True)

    difficulty = models.CharField(
        max_length=10,
        choices=Difficulty.choices,
        default=Difficulty.MEDIUM,
    )

    marks = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.question_text[:100]


class AttemptQuestion(models.Model):
    attempt = models.ForeignKey(
        ExaminationAttempt,
        on_delete=models.CASCADE,
        related_name="attempt_questions",
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.PROTECT,
    )

    display_order = models.PositiveIntegerField()

    option_order = models.JSONField(default=list)

    class Meta:
        ordering = ["display_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["attempt", "question"],
                name="unique_question_per_attempt",
            ),
            models.UniqueConstraint(
                fields=["attempt", "display_order"],
                name="unique_attempt_question_order",
            ),
        ]

    def __str__(self):
        return f"{self.attempt_id} - Question {self.display_order}"


class AnswerOption(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="options",
    )

    option_text = models.TextField()
    option_label = models.CharField(max_length=5)

    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["option_label"]
        constraints = [
            models.UniqueConstraint(
                fields=["question", "option_label"],
                name="unique_question_option_label",
            ),
        ]

    def __str__(self):
        return f"{self.option_label} - {self.question_id}"


class StudentAnswer(models.Model):
    attempt_question = models.OneToOneField(
        AttemptQuestion,
        on_delete=models.CASCADE,
        related_name="student_answer",
    )

    selected_option = models.ForeignKey(
        AnswerOption,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    answered_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Answer for attempt question {self.attempt_question_id}"
