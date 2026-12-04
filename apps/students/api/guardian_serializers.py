
from django.contrib.auth import get_user_model

from rest_framework import serializers

from apps.students.models import (
    GuardianProfile,
    GuardianStudentLink,
    StudentProfile,
)

User = get_user_model()


class GuardianLinkedStudentSerializer(serializers.ModelSerializer):
    student_id = serializers.IntegerField(
        source="student.id",
        read_only=True,
    )

    registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )

    student_name = serializers.SerializerMethodField()

    date_of_birth = serializers.DateField(
        source="student.date_of_birth",
        read_only=True,
        allow_null=True,
    )

    school_name = serializers.CharField(
        source="student.school_name",
        read_only=True,
    )

    class_level = serializers.CharField(
        source="student.class_level",
        read_only=True,
    )

    competition_category = serializers.CharField(
        source="student.competition_category",
        read_only=True,
    )

    competition_category_label = serializers.SerializerMethodField()

    state = serializers.CharField(
        source="student.state",
        read_only=True,
    )

    country = serializers.CharField(
        source="student.country",
        read_only=True,
    )

    is_approved = serializers.BooleanField(
        source="student.is_approved",
        read_only=True,
    )

    relationship = serializers.CharField(
        source="guardian_contact.relationship",
        read_only=True,
    )

    relationship_label = serializers.CharField(
        source="guardian_contact.get_relationship_display",
        read_only=True,
    )

    guardian_contact_name = serializers.CharField(
        source="guardian_contact.full_name",
        read_only=True,
    )

    is_primary_contact = serializers.BooleanField(
        source="guardian_contact.is_primary_contact",
        read_only=True,
    )

    linked_at = serializers.DateTimeField(
        source="created_at",
        read_only=True,
    )

    class Meta:
        model = GuardianStudentLink
        fields = (
            "id",
            "student_id",
            "registration_number",
            "student_name",
            "date_of_birth",
            "school_name",
            "class_level",
            "competition_category",
            "competition_category_label",
            "state",
            "country",
            "is_approved",
            "relationship",
            "relationship_label",
            "guardian_contact_name",
            "is_primary_contact",
            "linked_at",
        )
        read_only_fields = fields

    def get_student_name(self, obj):
        name = obj.student.user.get_full_name().strip()
        return name or obj.student.user.username

    def get_competition_category_label(self, obj):
        return obj.student.get_competition_category_display()


class GuardianStudentLinkAdminSerializer(serializers.ModelSerializer):
    guardian_username = serializers.CharField(
        source="guardian.username",
        read_only=True,
    )

    guardian_email = serializers.EmailField(
        source="guardian.email",
        read_only=True,
    )

    student_registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )

    student_name = serializers.SerializerMethodField()

    guardian_contact_name = serializers.CharField(
        source="guardian_contact.full_name",
        read_only=True,
    )

    linked_by_username = serializers.CharField(
        source="linked_by.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = GuardianStudentLink
        fields = (
            "id",
            "guardian",
            "guardian_username",
            "guardian_email",
            "student",
            "student_registration_number",
            "student_name",
            "guardian_contact",
            "guardian_contact_name",
            "linked_by",
            "linked_by_username",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "linked_by",
            "created_at",
            "updated_at",
        )

    def get_student_name(self, obj):
        name = obj.student.user.get_full_name().strip()
        return name or obj.student.user.username

    def validate(self, attrs):
        guardian = attrs.get(
            "guardian",
            getattr(self.instance, "guardian", None),
        )

        student = attrs.get(
            "student",
            getattr(self.instance, "student", None),
        )

        guardian_contact = attrs.get(
            "guardian_contact",
            getattr(self.instance, "guardian_contact", None),
        )

        if guardian and guardian.role != "GUARDIAN":
            raise serializers.ValidationError({
                "guardian": "The selected account must have the GUARDIAN role."
            })

        if (
            guardian_contact
            and student
            and guardian_contact.student_id != student.id
        ):
            raise serializers.ValidationError({
                "guardian_contact": (
                    "The selected guardian contact belongs to a different student."
                )
            })

        if guardian and student:
            existing = GuardianStudentLink.objects.filter(
                guardian=guardian,
                student=student,
            )

            if self.instance:
                existing = existing.exclude(pk=self.instance.pk)

            if existing.exists():
                raise serializers.ValidationError({
                    "student": (
                        "This guardian account is already linked to this student."
                    )
                })

        if guardian_contact:
            existing_contact = GuardianStudentLink.objects.filter(
                guardian_contact=guardian_contact,
            )

            if self.instance:
                existing_contact = existing_contact.exclude(
                    pk=self.instance.pk
                )

            if existing_contact.exists():
                raise serializers.ValidationError({
                    "guardian_contact": (
                        "This guardian contact is already linked to an account."
                    )
                })

        return attrs

    def create(self, validated_data):
        request = self.context.get("request")

        validated_data["linked_by"] = (
            request.user if request and request.user.is_authenticated else None
        )

        return super().create(validated_data)
