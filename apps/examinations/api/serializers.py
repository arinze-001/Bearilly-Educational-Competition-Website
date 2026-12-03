
from rest_framework import serializers

from apps.examinations.models import (
    Examination,
    ExaminationAttempt,
    Question,
    AttemptQuestion,
    AnswerOption,
    StudentAnswer,
)


class AnswerOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerOption
        fields = [
            "id",
            "option_text",
            "option_label",
        ]
        read_only_fields = ["id"]


class ExaminationSerializer(serializers.ModelSerializer):
    competition_name = serializers.CharField(
        source="competition_category.competition.name",
        read_only=True,
    )
    category_name = serializers.CharField(
        source="competition_category.get_level_display",
        read_only=True,
    )

    class Meta:
        model = Examination
        fields = [
            "id",
            "competition_category",
            "competition_name",
            "category_name",
            "title",
            "description",
            "total_questions",
            "duration_minutes",
            "randomize_questions",
            "randomize_options",
            "is_published",
            "answer_release_delay_hours",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]


class AttemptQuestionSerializer(serializers.ModelSerializer):
    question_text = serializers.CharField(
        source="question.question_text",
        read_only=True,
    )
    marks = serializers.DecimalField(
        source="question.marks",
        max_digits=6,
        decimal_places=2,
        read_only=True,
    )
    options = serializers.SerializerMethodField()

    class Meta:
        model = AttemptQuestion
        fields = [
            "id",
            "question",
            "question_text",
            "marks",
            "display_order",
            "options",
        ]
        read_only_fields = fields

    def get_options(self, obj):
        options = obj.question.options.all()

        if obj.option_order:
            option_map = {
                option.id: option
                for option in options
            }
            ordered_options = [
                option_map[option_id]
                for option_id in obj.option_order
                if option_id in option_map
            ]
            options = ordered_options

        return AnswerOptionSerializer(
            options,
            many=True,
            context=self.context,
        ).data


class ExaminationAttemptSerializer(serializers.ModelSerializer):
    examination_title = serializers.CharField(
        source="examination.title",
        read_only=True,
    )
    questions = AttemptQuestionSerializer(
        source="attempt_questions",
        many=True,
        read_only=True,
    )

    class Meta:
        model = ExaminationAttempt
        fields = [
            "id",
            "examination",
            "examination_title",
            "attempt_number",
            "status",
            "started_at",
            "deadline_at",
            "submitted_at",
            "answers_released_at",
            "total_marks",
            "marks_obtained",
            "percentage",
            "is_passed",
            "questions",
        ]
        read_only_fields = fields


class StudentAnswerSerializer(serializers.ModelSerializer):
    selected_option_text = serializers.CharField(
        source="selected_option.option_text",
        read_only=True,
    )
    selected_option_label = serializers.CharField(
        source="selected_option.option_label",
        read_only=True,
    )

    class Meta:
        model = StudentAnswer
        fields = [
            "id",
            "attempt_question",
            "selected_option",
            "selected_option_text",
            "selected_option_label",
            "answered_at",
        ]
        read_only_fields = [
            "id",
            "answered_at",
        ]
