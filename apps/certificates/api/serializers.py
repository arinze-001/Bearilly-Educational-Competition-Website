from rest_framework import serializers

from apps.finale.models import Certificate


class CertificateApplicationSerializer(serializers.ModelSerializer):
    student_registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )
    student_username = serializers.CharField(
        source="student.user.username",
        read_only=True,
    )
    certificate_type_display = serializers.CharField(
        source="get_certificate_type_display",
        read_only=True,
    )
    approval_status_display = serializers.CharField(
        source="get_approval_status_display",
        read_only=True,
    )

    class Meta:
        model = Certificate
        fields = [
            "id",
            "reference",
            "certificate_number",
            "certificate_type",
            "certificate_type_display",
            "approval_status",
            "approval_status_display",
            "student_registration_number",
            "student_username",
            "approved_at",
            "rejection_reason",
            "issued_at",
            "is_valid",
            "file",
        ]
        read_only_fields = fields


class StudentCertificateSerializer(serializers.ModelSerializer):
    certificate_type_display = serializers.CharField(
        source="get_certificate_type_display",
        read_only=True,
    )
    approval_status_display = serializers.CharField(
        source="get_approval_status_display",
        read_only=True,
    )

    class Meta:
        model = Certificate
        fields = [
            "id",
            "reference",
            "certificate_number",
            "certificate_type",
            "certificate_type_display",
            "approval_status",
            "approval_status_display",
            "rejection_reason",
            "issued_at",
            "is_valid",
        ]
        read_only_fields = fields


class CertificateRejectionSerializer(serializers.Serializer):
    reason = serializers.CharField(
        max_length=2000,
        allow_blank=False,
        trim_whitespace=True,
    )


class PublicCertificateVerificationSerializer(serializers.ModelSerializer):
    certificate_type_display = serializers.CharField(
        source="get_certificate_type_display",
        read_only=True,
    )

    class Meta:
        model = Certificate
        fields = [
            "certificate_number",
            "certificate_type_display",
            "approval_status",
            "issued_at",
            "is_valid",
        ]
        read_only_fields = fields

class EligibleExamResultSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    student_registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )
    student_name = serializers.SerializerMethodField()
    competition = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()
    percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True,
    )
    graded_at = serializers.DateTimeField(read_only=True)

    def get_student_name(self, obj):
        user = obj.student.user
        return user.get_full_name().strip() or user.username

    def get_competition(self, obj):
        return str(obj.competition)

    def get_category(self, obj):
        return str(obj.category)


class CreateCompletionCertificateSerializer(serializers.Serializer):
    examination_result_id = serializers.IntegerField(min_value=1)
