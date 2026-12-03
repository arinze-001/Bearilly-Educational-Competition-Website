from django.db import transaction
from django.utils.crypto import get_random_string

from rest_framework import serializers

from apps.students.models import StudentProfile, GuardianProfile


class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "registration_number",
            "date_of_birth",
            "school_name",
            "school_address",
            "class_level",
            "competition_category",
            "state",
            "country",
            "is_approved",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "registration_number",
            "is_approved",
            "created_at",
            "updated_at",
        )

    def create(self, validated_data):
        user = self.context["request"].user

        if StudentProfile.objects.filter(user=user).exists():
            raise serializers.ValidationError(
                "A student profile already exists for this account."
            )

        with transaction.atomic():
            while True:
                registration_number = (
                    "BRL-" + get_random_string(10).upper()
                )

                if not StudentProfile.objects.filter(
                    registration_number=registration_number
                ).exists():
                    break

            return StudentProfile.objects.create(
                user=user,
                registration_number=registration_number,
                **validated_data,
            )


class GuardianProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = GuardianProfile
        fields = (
            "id",
            "full_name",
            "relationship",
            "phone_number",
            "email",
            "address",
            "is_primary_contact",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        request = self.context["request"]

        if not StudentProfile.objects.filter(
            user=request.user
        ).exists():
            raise serializers.ValidationError(
                "A student profile is required."
            )

        return attrs

    def create(self, validated_data):
        student = StudentProfile.objects.get(
            user=self.context["request"].user
        )

        return GuardianProfile.objects.create(
            student=student,
            **validated_data,
        )