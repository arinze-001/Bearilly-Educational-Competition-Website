
import secrets

from django.contrib.auth import get_user_model, password_validation
from django.db import transaction
from rest_framework import serializers

from apps.teachers.models import (
    TeacherProfile,
    TeacherCompetitionAssignment,
    TeacherExaminationAssignment,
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


class TeacherCompetitionAssignmentSerializer(serializers.ModelSerializer):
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


class TeacherExaminationAssignmentSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(
        source="teacher.user.get_full_name",
        read_only=True,
    )
    examination_title = serializers.CharField(
        source="examination.title",
        read_only=True,
    )

    class Meta:
        model = TeacherExaminationAssignment
        fields = (
            "id",
            "teacher",
            "teacher_name",
            "examination",
            "examination_title",
            "assigned_at",
        )
        read_only_fields = ("id", "assigned_at")
