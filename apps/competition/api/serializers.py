
from rest_framework import serializers

from apps.competition.models import (
    Competition,
    CompetitionCategory,
    CompetitionRegistration,
    Subject,
)
from apps.students.models import StudentProfile


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "is_active",
        ]
        read_only_fields = ["id"]


class CompetitionCategorySerializer(serializers.ModelSerializer):
    level_display = serializers.CharField(
        source="get_level_display",
        read_only=True,
    )

    subjects = SubjectSerializer(
        source="available_subjects",
        many=True,
        read_only=True,
    )

    class Meta:
        model = CompetitionCategory
        fields = [
            "id",
            "competition",
            "level",
            "level_display",
            "minimum_questions",
            "examination_duration_minutes",
            "pass_mark_percentage",
            "is_active",
            "subjects",
        ]
        read_only_fields = ["id"]


class CompetitionSerializer(serializers.ModelSerializer):
    categories = CompetitionCategorySerializer(
        many=True,
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    class Meta:
        model = Competition
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "start_date",
            "end_date",
            "registration_start",
            "registration_end",
            "status",
            "status_display",
            "is_published",
            "categories",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]


class CompetitionRegistrationSerializer(serializers.ModelSerializer):
    student = serializers.PrimaryKeyRelatedField(read_only=True)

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

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    class Meta:
        model = CompetitionRegistration
        fields = [
            "id",
            "student",
            "student_name",
            "registration_number",
            "competition",
            "competition_name",
            "category",
            "category_name",
            "status",
            "status_display",
            "registered_at",
            "reviewed_at",
        ]

        read_only_fields = [
            "id",
            "student",
            "status",
            "registered_at",
            "reviewed_at",
        ]

    def validate(self, attrs):
        competition = attrs.get("competition")
        category = attrs.get("category")

        if competition.status != Competition.Status.REGISTRATION_OPEN:
            raise serializers.ValidationError(
                "Registration is not currently open for this competition."
            )

        if not competition.is_published:
            raise serializers.ValidationError(
                "This competition is not published."
            )

        if not category.is_active:
            raise serializers.ValidationError(
                "This competition category is not active."
            )

        if category.competition_id != competition.id:
            raise serializers.ValidationError(
                "The selected category does not belong to this competition."
            )

        request = self.context.get("request")

        if request and request.user.is_authenticated:
            if CompetitionRegistration.objects.filter(
                student__user=request.user,
                competition=competition,
            ).exists():
                raise serializers.ValidationError(
                    "You are already registered for this competition."
                )

            if not StudentProfile.objects.filter(
                user=request.user
            ).exists():
                raise serializers.ValidationError(
                    "A student profile is required to register."
                )

        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        student = StudentProfile.objects.get(user=request.user)

        return CompetitionRegistration.objects.create(
            student=student,
            **validated_data,
        )
