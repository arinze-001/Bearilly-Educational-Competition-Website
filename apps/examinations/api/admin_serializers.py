from rest_framework import serializers

from apps.competition.models import CompetitionCategory, Subject
from apps.examinations.models import (
    Examination,
    Question,
    AnswerOption,
    ExaminationAttempt,
)


class AdminExaminationSerializer(serializers.ModelSerializer):
    competition_name = serializers.CharField(
        source="competition_category.competition.name",
        read_only=True,
    )

    category_name = serializers.CharField(
        source="competition_category.get_level_display",
        read_only=True,
    )

    subject = serializers.PrimaryKeyRelatedField(
        queryset=Subject.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )

    subject_name = serializers.CharField(
        source="subject.name",
        read_only=True,
        allow_null=True,
    )

    pass_mark_percentage = serializers.DecimalField(
        source="competition_category.pass_mark_percentage",
        max_digits=5,
        decimal_places=2,
        read_only=True,
    )

    competition_category = serializers.PrimaryKeyRelatedField(
        queryset=CompetitionCategory.objects.filter(is_active=True)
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
            "randomize_questions",
            "randomize_options",
            "is_published",
            "answer_release_delay_hours",
            "pass_mark_percentage",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "competition_name",
            "category_name",
            "subject_name",
            "pass_mark_percentage",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        category = attrs.get(
            "competition_category",
            getattr(self.instance, "competition_category", None),
        )

        subject = attrs.get(
            "subject",
            getattr(self.instance, "subject", None),
        )

        if self.instance is None and subject is None:
            raise serializers.ValidationError({
                "subject": "Select a subject for this examination."
            })

        if (
            self.instance
            and self.instance.subject_id
            and subject is None
        ):
            raise serializers.ValidationError({
                "subject": "An assigned examination subject cannot be removed."
            })

        if subject and category:
            if subject.competition_id != category.competition_id:
                raise serializers.ValidationError({
                    "subject": (
                        "The selected subject does not belong "
                        "to this competition."
                    )
                })

            if not subject.available_categories.filter(
                pk=category.pk
            ).exists():
                raise serializers.ValidationError({
                    "subject": (
                        "This subject is not available for the "
                        "selected school division."
                    )
                })

        return attrs

    def validate_total_questions(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "An examination must contain at least one question."
            )
        return value

    def validate_duration_minutes(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Examination duration must be at least one minute."
            )
        return value

    def validate_answer_release_delay_hours(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Answer release delay cannot be negative."
            )
        return value


class AdminQuestionSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source="category.get_level_display",
        read_only=True,
    )

    subject = serializers.PrimaryKeyRelatedField(
        queryset=Subject.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )

    subject_name = serializers.CharField(
        source="subject.name",
        read_only=True,
        allow_null=True,
    )

    options_count = serializers.IntegerField(
        source="options.count",
        read_only=True,
    )

    class Meta:
        model = Question
        fields = (
            "id",
            "category",
            "category_name",
            "subject",
            "subject_name",
            "question_text",
            "explanation",
            "difficulty",
            "marks",
            "is_active",
            "options_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "category_name",
            "subject_name",
            "options_count",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        category = attrs.get(
            "category",
            getattr(self.instance, "category", None),
        )

        subject = attrs.get(
            "subject",
            getattr(self.instance, "subject", None),
        )

        if self.instance is None and subject is None:
            raise serializers.ValidationError({
                "subject": "Select a subject for this question."
            })

        if (
            self.instance
            and self.instance.subject_id
            and subject is None
        ):
            raise serializers.ValidationError({
                "subject": "An assigned question subject cannot be removed."
            })

        if subject and category:
            if subject.competition_id != category.competition_id:
                raise serializers.ValidationError({
                    "subject": (
                        "The selected subject does not belong "
                        "to this competition."
                    )
                })

            if not subject.available_categories.filter(
                pk=category.pk
            ).exists():
                raise serializers.ValidationError({
                    "subject": (
                        "This subject is not available for the "
                        "selected school division."
                    )
                })

        return attrs

    def validate_category(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                "Questions cannot be assigned to an inactive category."
            )
        return value

    def validate_marks(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Question marks must be at least one."
            )
        return value


class AdminAnswerOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerOption
        fields = (
            "id",
            "question",
            "option_label",
            "option_text",
            "is_correct",
        )
        read_only_fields = ("id",)

    def validate(self, attrs):
        question = attrs.get(
            "question",
            getattr(self.instance, "question", None),
        )

        is_correct = attrs.get(
            "is_correct",
            getattr(self.instance, "is_correct", False),
        )

        if question and is_correct:
            existing_correct = AnswerOption.objects.filter(
                question=question,
                is_correct=True,
            )

            if self.instance:
                existing_correct = existing_correct.exclude(
                    pk=self.instance.pk
                )

            if existing_correct.exists():
                raise serializers.ValidationError({
                    "is_correct": (
                        "This question already has a correct answer. "
                        "Unmark the existing correct option first."
                    )
                })

        return attrs


class AdminExaminationAttemptSerializer(
    serializers.ModelSerializer
):
    examination_title = serializers.CharField(
        source="examination.title",
        read_only=True,
    )

    student_name = serializers.CharField(
        source="student.user.get_full_name",
        read_only=True,
    )

    registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    class Meta:
        model = ExaminationAttempt
        fields = (
            "id",
            "examination",
            "examination_title",
            "student",
            "student_name",
            "registration_number",
            "attempt_number",
            "status",
            "status_display",
            "started_at",
            "deadline_at",
            "submitted_at",
            "answers_released_at",
            "total_marks",
            "marks_obtained",
            "percentage",
            "is_passed",
        )
        read_only_fields = fields