
from rest_framework import serializers

from apps.examinations.models import (
    Examination,
    Question,
    AnswerOption,
    ExaminationAttempt,
    AttemptQuestion,
    StudentAnswer,
)


class AnswerOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerOption
        fields = (
            "id",
            "option_label",
            "option_text",
        )
        read_only_fields = fields


class QuestionSerializer(serializers.ModelSerializer):
    options = AnswerOptionSerializer(
        many=True,
        read_only=True,
    )

    subject = serializers.IntegerField(
        source="subject_id",
        read_only=True,
        allow_null=True,
    )

    subject_name = serializers.CharField(
        source="subject.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Question
        fields = (
            "id",
            "subject",
            "subject_name",
            "question_text",
            "explanation",
            "difficulty",
            "marks",
            "options",
        )
        read_only_fields = fields


class ExaminationSerializer(serializers.ModelSerializer):
    competition_name = serializers.CharField(
        source="competition_category.competition.name",
        read_only=True,
    )

    category_name = serializers.CharField(
        source="competition_category.get_level_display",
        read_only=True,
    )

    subject = serializers.IntegerField(
        source="subject_id",
        read_only=True,
        allow_null=True,
    )

    subject_name = serializers.CharField(
        source="subject.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Examination
        fields = (
            "id",
            "title",
            "description",
            "competition_category",
            "competition_name",
            "category_name",
            "subject",
            "subject_name",
            "total_questions",
            "duration_minutes",
            "is_published",
        )
        read_only_fields = fields


class AttemptQuestionSerializer(serializers.ModelSerializer):
    question_text = serializers.CharField(
        source="question.question_text",
        read_only=True,
    )

    marks = serializers.DecimalField(
        source="question.marks",
        max_digits=8,
        decimal_places=2,
        read_only=True,
    )

    subject_name = serializers.CharField(
        source="question.subject.name",
        read_only=True,
        allow_null=True,
    )

    options = serializers.SerializerMethodField()
    selected_option = serializers.SerializerMethodField()

    class Meta:
        model = AttemptQuestion
        fields = (
            "id",
            "question",
            "question_text",
            "subject_name",
            "marks",
            "display_order",
            "options",
            "selected_option",
        )
        read_only_fields = fields

    def get_options(self, obj):
        options = {
            option.id: option
            for option in obj.question.options.all()
        }

        ordered_options = [
            options[option_id]
            for option_id in obj.option_order
            if option_id in options
        ]

        return AnswerOptionSerializer(
            ordered_options,
            many=True,
        ).data

    def get_selected_option(self, obj):
        try:
            answer = obj.student_answer
        except StudentAnswer.DoesNotExist:
            return None

        return answer.selected_option_id


class ExaminationAttemptSerializer(serializers.ModelSerializer):
    examination_title = serializers.CharField(
        source="examination.title",
        read_only=True,
    )

    subject = serializers.IntegerField(
        source="examination.subject_id",
        read_only=True,
        allow_null=True,
    )

    subject_name = serializers.CharField(
        source="examination.subject.name",
        read_only=True,
        allow_null=True,
    )

    questions = AttemptQuestionSerializer(
        source="attempt_questions",
        many=True,
        read_only=True,
    )

    class Meta:
        model = ExaminationAttempt
        fields = (
            "id",
            "examination",
            "examination_title",
            "subject",
            "subject_name",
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
        )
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
        fields = (
            "id",
            "attempt_question",
            "selected_option",
            "selected_option_text",
            "selected_option_label",
            "answered_at",
        )
        read_only_fields = (
            "id",
            "answered_at",
        )
