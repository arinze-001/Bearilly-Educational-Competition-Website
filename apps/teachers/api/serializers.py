
import secrets

from django.contrib.auth import get_user_model, password_validation
from django.db import transaction

from rest_framework import serializers

from apps.teachers.models import (
    TeacherProfile,
    TeacherCompetitionAssignment,
    TeacherExaminationAssignment,
    TeacherQuestionSubmission,
    TeacherQuestionOption,
)

User = get_user_model()


class TeacherUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "role",
            "is_active",
        )
        read_only_fields = ("id", "role", "is_active")


class TeacherProfileSerializer(serializers.ModelSerializer):
    user = TeacherUserSerializer(read_only=True)

    class Meta:
        model = TeacherProfile
        fields = (
            "id",
            "user",
            "employee_number",
            "date_of_birth",
            "qualification",
            "specialization",
            "school_name",
            "address",
            "bio",
            "date_employed",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "employee_number",
            "created_at",
            "updated_at",
        )


class TeacherCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()

    phone_number = serializers.CharField(
        max_length=20,
        required=False,
        allow_blank=True,
    )

    date_of_birth = serializers.DateField(
        required=False,
        allow_null=True,
    )
    qualification = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
    )
    specialization = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
    )
    school_name = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
    )
    address = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    bio = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    date_employed = serializers.DateField(
        required=False,
        allow_null=True,
    )

    id = serializers.IntegerField(read_only=True)
    employee_number = serializers.CharField(read_only=True)

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "This username is already registered."
            )
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This email address is already registered."
            )
        return value

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    @transaction.atomic
    def create(self, validated_data):
        profile_fields = {
            "date_of_birth",
            "qualification",
            "specialization",
            "school_name",
            "address",
            "bio",
            "date_employed",
        }

        profile_data = {
            field: validated_data.pop(field)
            for field in profile_fields
            if field in validated_data
        }

        password = validated_data.pop("password")

        user = User.objects.create_user(
            username=validated_data.pop("username"),
            password=password,
            first_name=validated_data.pop("first_name"),
            last_name=validated_data.pop("last_name"),
            email=validated_data.pop("email"),
            phone_number=validated_data.pop("phone_number", ""),
            role=User.Role.TEACHER,
            is_active=True,
        )

        employee_number = None

        for _ in range(10):
            candidate = f"TCH-{secrets.token_hex(5).upper()}"

            if not TeacherProfile.objects.filter(
                employee_number=candidate
            ).exists():
                employee_number = candidate
                break

        if employee_number is None:
            raise serializers.ValidationError(
                "Could not generate a unique employee number."
            )

        return TeacherProfile.objects.create(
            user=user,
            employee_number=employee_number,
            **profile_data,
        )


class TeacherCompetitionAssignmentSerializer(
    serializers.ModelSerializer
):
    teacher_name = serializers.CharField(
        source="teacher.user.get_full_name",
        read_only=True,
    )

    competition_name = serializers.CharField(
        source="category.competition.name",
        read_only=True,
    )

    category_name = serializers.StringRelatedField(
        source="category",
        read_only=True,
    )

    class Meta:
        model = TeacherCompetitionAssignment
        fields = (
            "id",
            "teacher",
            "teacher_name",
            "category",
            "category_name",
            "competition_name",
            "assigned_at",
        )
        read_only_fields = ("id", "assigned_at")


class TeacherExaminationAssignmentSerializer(
    serializers.ModelSerializer
):
    teacher_name = serializers.CharField(
        source="teacher.user.get_full_name",
        read_only=True,
    )

    examination_title = serializers.CharField(
        source="examination.title",
        read_only=True,
    )

    subject_id = serializers.IntegerField(
        source="examination.subject_id",
        read_only=True,
        allow_null=True,
    )

    subject_name = serializers.CharField(
        source="examination.subject.name",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = TeacherExaminationAssignment
        fields = (
            "id",
            "teacher",
            "teacher_name",
            "examination",
            "examination_title",
            "subject_id",
            "subject_name",
            "assigned_at",
        )
        read_only_fields = ("id", "assigned_at")


class TeacherQuestionOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherQuestionOption
        fields = (
            "id",
            "option_label",
            "option_text",
            "is_correct",
        )
        read_only_fields = ("id",)


class TeacherQuestionSubmissionSerializer(serializers.ModelSerializer):
    options = TeacherQuestionOptionSerializer(many=True)

    examination_title = serializers.CharField(
        source="examination.title",
        read_only=True,
    )

    category_name = serializers.CharField(
        source="examination.competition_category",
        read_only=True,
    )

    subject_id = serializers.IntegerField(
        source="examination.subject_id",
        read_only=True,
        allow_null=True,
    )

    subject_name = serializers.CharField(
        source="examination.subject.name",
        read_only=True,
        allow_null=True,
    )

    approved_question_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    teacher_name = serializers.CharField(
        source="teacher.user.get_full_name",
        read_only=True,
    )

    class Meta:
        model = TeacherQuestionSubmission
        fields = (
            "id",
            "teacher_name",
            "examination",
            "examination_title",
            "category_name",
            "subject_id",
            "subject_name",
            "question_text",
            "explanation",
            "difficulty",
            "marks",
            "options",
            "status",
            "review_feedback",
            "reviewed_at",
            "approved_question_id",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "teacher_name",
            "status",
            "review_feedback",
            "reviewed_at",
            "approved_question_id",
            "created_at",
            "updated_at",
        )

    def validate_options(self, value):
        if not 2 <= len(value) <= 5:
            raise serializers.ValidationError(
                "A question must have between 2 and 5 answer options."
            )

        labels = [
            item["option_label"].strip().upper()
            for item in value
        ]

        if any(not label for label in labels):
            raise serializers.ValidationError(
                "Every answer option must have a label."
            )

        if len(labels) != len(set(labels)):
            raise serializers.ValidationError(
                "Answer option labels must be unique."
            )

        correct_count = sum(
            1 for item in value if item.get("is_correct", False)
        )

        if correct_count != 1:
            raise serializers.ValidationError(
                "Exactly one answer option must be marked correct."
            )

        return value

    def validate(self, attrs):
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError(
                "Authentication is required."
            )

        teacher = TeacherProfile.objects.filter(
            user=request.user,
            is_active=True,
            user__is_active=True,
        ).first()

        if not teacher:
            raise serializers.ValidationError(
                "An active teacher profile is required."
            )

        examination = attrs.get(
            "examination",
            getattr(self.instance, "examination", None),
        )

        if examination is None:
            raise serializers.ValidationError({
                "examination": "An examination is required."
            })

        has_examination_assignment = (
            TeacherExaminationAssignment.objects.filter(
                teacher=teacher,
                examination=examination,
            ).exists()
        )

        has_category_assignment = (
            TeacherCompetitionAssignment.objects.filter(
                teacher=teacher,
                category=examination.competition_category,
            ).exists()
        )

        if not (
            has_examination_assignment or has_category_assignment
        ):
            raise serializers.ValidationError({
                "examination": (
                    "You must be assigned to this examination "
                    "or its competition category before submitting questions."
                )
            })

        if self.instance:
            if self.instance.status not in (
                TeacherQuestionSubmission.Status.DRAFT,
                TeacherQuestionSubmission.Status.REJECTED,
            ):
                raise serializers.ValidationError(
                    "Only draft or rejected submissions can be edited."
                )

            if examination != self.instance.examination:
                raise serializers.ValidationError({
                    "examination": (
                        "The examination cannot be changed after creation."
                    )
                })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        options_data = validated_data.pop("options")

        teacher = TeacherProfile.objects.get(
            user=self.context["request"].user,
            is_active=True,
            user__is_active=True,
        )

        submission = TeacherQuestionSubmission.objects.create(
            teacher=teacher,
            **validated_data,
        )

        for option in options_data:
            option["option_label"] = (
                option["option_label"].strip().upper()
            )

            TeacherQuestionOption.objects.create(
                submission=submission,
                **option,
            )

        return submission

    @transaction.atomic
    def update(self, instance, validated_data):
        options_data = validated_data.pop("options", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        instance.status = TeacherQuestionSubmission.Status.DRAFT
        instance.review_feedback = ""
        instance.reviewed_by = None
        instance.reviewed_at = None
        instance.save()

        if options_data is not None:
            instance.options.all().delete()

            for option in options_data:
                option["option_label"] = (
                    option["option_label"].strip().upper()
                )

                TeacherQuestionOption.objects.create(
                    submission=instance,
                    **option,
                )

        return instance
