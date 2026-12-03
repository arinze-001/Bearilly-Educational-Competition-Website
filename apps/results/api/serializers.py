
from rest_framework import serializers

from apps.results.models import (
    ExaminationResult,
    ResultAuditLog,
)


class ExaminationResultSerializer(serializers.ModelSerializer):
    examination_title = serializers.CharField(
        source="attempt.examination.title",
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

    registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )

    class Meta:
        model = ExaminationResult
        fields = (
            "id",
            "registration_number",
            "examination_title",
            "competition_name",
            "category_name",
            "total_questions",
            "correct_answers",
            "incorrect_answers",
            "unanswered_questions",
            "total_marks",
            "marks_obtained",
            "percentage",
            "qualification_status",
            "graded_at",
            "created_at",
        )
        read_only_fields = fields


class ResultAuditLogSerializer(serializers.ModelSerializer):
    performed_by_username = serializers.CharField(
        source="performed_by.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ResultAuditLog
        fields = (
            "id",
            "action",
            "previous_value",
            "new_value",
            "performed_by",
            "performed_by_username",
            "notes",
            "created_at",
        )
        read_only_fields = fields
