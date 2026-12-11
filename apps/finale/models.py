
import uuid

from django.conf import settings
from django.db import models


class Finalist(models.Model):
    class Status(models.TextChoices):
        QUALIFIED = "QUALIFIED", "Qualified"
        CONFIRMED = "CONFIRMED", "Confirmed"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"
        DISQUALIFIED = "DISQUALIFIED", "Disqualified"

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.PROTECT,
        related_name="finalist_records",
    )

    competition = models.ForeignKey(
        "competition.Competition",
        on_delete=models.PROTECT,
        related_name="finalists",
    )

    category = models.ForeignKey(
        "competition.CompetitionCategory",
        on_delete=models.PROTECT,
        related_name="finalists",
    )

    qualification_result = models.ForeignKey(
        "results.ExaminationResult",
        on_delete=models.PROTECT,
        related_name="finalist_records",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUALIFIED,
    )

    finalist_number = models.CharField(max_length=50, unique=True)

    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "competition"],
                name="unique_student_finalist_per_competition",
            ),
        ]

    def __str__(self):
        return f"{self.finalist_number} - {self.student.registration_number}"


class JudgingCriterion(models.Model):
    competition = models.ForeignKey(
        "competition.Competition",
        on_delete=models.CASCADE,
        related_name="judging_criteria",
    )

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    maximum_score = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=100,
    )

    weight_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100,
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("competition", "name")

    def __str__(self):
        return self.name


class JudgeAssignment(models.Model):
    judge = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="judge_assignments",
    )

    finalist = models.ForeignKey(
        Finalist,
        on_delete=models.CASCADE,
        related_name="judge_assignments",
    )

    assigned_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["judge", "finalist"],
                name="unique_judge_finalist_assignment",
            ),
        ]

    def __str__(self):
        return f"{self.judge.username} - {self.finalist.finalist_number}"


class JudgingScore(models.Model):
    assignment = models.ForeignKey(
        JudgeAssignment,
        on_delete=models.CASCADE,
        related_name="scores",
    )

    criterion = models.ForeignKey(
        JudgingCriterion,
        on_delete=models.PROTECT,
        related_name="scores",
    )

    score = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )

    comments = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["assignment", "criterion"],
                name="unique_assignment_criterion_score",
            ),
        ]

    def __str__(self):
        return f"{self.assignment} - {self.criterion.name}"


class FinalRanking(models.Model):
    finalist = models.OneToOneField(
        Finalist,
        on_delete=models.CASCADE,
        related_name="final_ranking",
    )

    total_score = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
    )

    rank = models.PositiveIntegerField()

    calculated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["rank"]
        constraints = [
            models.UniqueConstraint(
                fields=["finalist", "rank"],
                name="unique_finalist_rank",
            ),
        ]

    def __str__(self):
        return f"{self.finalist.finalist_number} - Rank {self.rank}"


class Winner(models.Model):
    class AwardType(models.TextChoices):
        FIRST = "FIRST", "First Place"
        SECOND = "SECOND", "Second Place"
        THIRD = "THIRD", "Third Place"
        SPECIAL = "SPECIAL", "Special Award"

    finalist = models.ForeignKey(
        Finalist,
        on_delete=models.PROTECT,
        related_name="awards",
    )

    competition = models.ForeignKey(
        "competition.Competition",
        on_delete=models.PROTECT,
        related_name="winners",
    )

    award_type = models.CharField(
        max_length=20,
        choices=AwardType.choices,
    )

    award_title = models.CharField(max_length=255)
    announced_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("finalist", "competition", "award_type")

    def __str__(self):
        return f"{self.award_title} - {self.finalist.finalist_number}"


class Certificate(models.Model):
    class CertificateType(models.TextChoices):
        COMPLETION = "COMPLETION", "Certificate of Completion"
        OUTSTANDING_ACHIEVEMENT = (
            "OUTSTANDING_ACHIEVEMENT",
            "Certificate of Outstanding Achievement",
        )

    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Approval"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    winner = models.OneToOneField(
        Winner,
        on_delete=models.CASCADE,
        related_name="certificate",
        null=True,
        blank=True,
    )

    student = models.ForeignKey(
        "students.StudentProfile",
        on_delete=models.PROTECT,
        related_name="certificates",
        null=True,
        blank=True,
    )

    examination_result = models.OneToOneField(
        "results.ExaminationResult",
        on_delete=models.PROTECT,
        related_name="completion_certificate",
        null=True,
        blank=True,
    )

    certificate_type = models.CharField(
        max_length=30,
        choices=CertificateType.choices,
        default=CertificateType.OUTSTANDING_ACHIEVEMENT,
    )

    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.APPROVED,
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="approved_bearilly_certificates",
        null=True,
        blank=True,
    )

    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    certificate_number = models.CharField(
        max_length=100,
        unique=True,
    )

    file = models.FileField(
        upload_to="bearilly/certificates/%Y/%m/",
        blank=True,
        null=True,
    )

    issued_at = models.DateTimeField(null=True, blank=True)
    is_valid = models.BooleanField(default=True)

    def __str__(self):
        return self.certificate_number
