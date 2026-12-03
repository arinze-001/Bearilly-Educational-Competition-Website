
from rest_framework import serializers

from apps.finale.models import (
    Finalist,
    JudgingCriterion,
    JudgeAssignment,
    JudgingScore,
    FinalRanking,
    Winner,
    Certificate,
)


class FinalistSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(
        source="student.user.get_full_name",
        read_only=True,
    )
    registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )
    competition_name = serializers.CharField(
        source="competition.name",
        read_only=True,
    )
    category_name = serializers.CharField(
        source="category.get_level_display",
        read_only=True,
    )

    class Meta:
        model = Finalist
        fields = [
            "id", "student", "student_name", "registration_number",
            "competition", "competition_name", "category", "category_name",
            "qualification_result", "status", "finalist_number",
            "confirmed_at", "created_at",
        ]
        read_only_fields = fields


class JudgingCriterionSerializer(serializers.ModelSerializer):
    class Meta:
        model = JudgingCriterion
        fields = [
            "id", "competition", "name", "description",
            "maximum_score", "weight_percentage", "is_active",
        ]
        read_only_fields = fields


class JudgeAssignmentSerializer(serializers.ModelSerializer):
    judge_name = serializers.CharField(
        source="judge.get_full_name",
        read_only=True,
    )
    finalist_name = serializers.CharField(
        source="finalist.student.user.get_full_name",
        read_only=True,
    )

    class Meta:
        model = JudgeAssignment
        fields = [
            "id", "judge", "judge_name", "finalist",
            "finalist_name", "assigned_at", "is_active",
        ]
        read_only_fields = fields


class JudgingScoreSerializer(serializers.ModelSerializer):
    criterion_name = serializers.CharField(
        source="criterion.name",
        read_only=True,
    )
    judge_name = serializers.CharField(
        source="assignment.judge.get_full_name",
        read_only=True,
    )

    class Meta:
        model = JudgingScore
        fields = [
            "id", "assignment", "judge_name", "criterion",
            "criterion_name", "score", "comments", "submitted_at",
        ]
        read_only_fields = fields


class JudgingScoreCreateSerializer(serializers.Serializer):
    assignment_id = serializers.IntegerField(min_value=1)
    criterion_id = serializers.IntegerField(min_value=1)
    score = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0,
    )
    comments = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class JudgeAssignmentCreateSerializer(serializers.Serializer):
    finalist_id = serializers.IntegerField(min_value=1)
    judge_id = serializers.IntegerField(min_value=1)


class FinalRankingSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(
        source="finalist.student.user.get_full_name",
        read_only=True,
    )
    finalist_id = serializers.IntegerField(
        source="finalist.id",
        read_only=True,
    )
    finalist_number = serializers.CharField(
        source="finalist.finalist_number",
        read_only=True,
    )

    class Meta:
        model = FinalRanking
        fields = [
            "id", "finalist", "finalist_id", "student_name",
            "finalist_number", "total_score", "rank", "calculated_at",
        ]
        read_only_fields = fields


class WinnerSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(
        source="finalist.student.user.get_full_name",
        read_only=True,
    )
    competition_name = serializers.CharField(
        source="competition.name",
        read_only=True,
    )

    class Meta:
        model = Winner
        fields = [
            "id", "finalist", "student_name", "competition",
            "competition_name", "award_type", "award_title",
            "announced_at", "created_at",
        ]
        read_only_fields = fields


class WinnerCreateSerializer(serializers.Serializer):
    finalist_id = serializers.IntegerField(min_value=1)
    award_type = serializers.ChoiceField(
        choices=Winner.AwardType.choices,
    )
    award_title = serializers.CharField(max_length=255)


class CertificateSerializer(serializers.ModelSerializer):
    winner_name = serializers.CharField(
        source="winner.finalist.student.user.get_full_name",
        read_only=True,
    )
    award_title = serializers.CharField(
        source="winner.award_title",
        read_only=True,
    )

    class Meta:
        model = Certificate
        fields = [
            "id", "reference", "winner", "winner_name",
            "award_title", "certificate_number", "file",
            "issued_at", "is_valid",
        ]
        read_only_fields = fields
