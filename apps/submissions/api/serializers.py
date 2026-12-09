
from rest_framework import serializers

from apps.submissions.models import (
    VideoSubmission,
    AIVideoAssessment,
    VideoReviewLog,
)
from apps.submissions.validators import validate_video_upload


def validate_uploaded_video(video_file):
    """Apply the shared video upload security checks."""

    if not video_file:
        return

    try:
        validate_video_upload(video_file)
    except ValueError as exc:
        raise serializers.ValidationError(str(exc))


class VideoSubmissionSerializer(serializers.ModelSerializer):
    student_registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )

    competition_name = serializers.CharField(
        source="competition.name",
        read_only=True,
    )

    reviewed_by_username = serializers.CharField(
        source="reviewed_by.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = VideoSubmission
        fields = [
            "id",
            "student_registration_number",
            "competition",
            "competition_name",
            "title",
            "description",
            "video_file",
            "external_video_url",
            "duration_seconds",
            "file_size_bytes",
            "status",
            "submitted_at",
            "reviewed_at",
            "reviewed_by",
            "reviewed_by_username",
            "reviewer_feedback",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "student_registration_number",
            "competition_name",
            "file_size_bytes",
            "status",
            "submitted_at",
            "reviewed_at",
            "reviewed_by",
            "reviewed_by_username",
            "reviewer_feedback",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        video_file = attrs.get("video_file")
        external_video_url = attrs.get("external_video_url", "")

        if video_file and external_video_url:
            raise serializers.ValidationError(
                "Provide either a video file or an external video URL, not both."
            )

        if video_file:
            validate_uploaded_video(video_file)

        duration = attrs.get("duration_seconds")

        if duration is not None and duration < 0:
            raise serializers.ValidationError(
                "Video duration cannot be negative."
            )

        return attrs


class AIVideoAssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIVideoAssessment
        fields = [
            "id",
            "submission",
            "provider",
            "model_version",
            "assessment_reference",
            "score",
            "decision",
            "assessment_details",
            "error_message",
            "assessed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class VideoReviewLogSerializer(serializers.ModelSerializer):
    reviewer_username = serializers.CharField(
        source="reviewer.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = VideoReviewLog
        fields = [
            "id",
            "submission",
            "reviewer",
            "reviewer_username",
            "previous_status",
            "new_status",
            "feedback",
            "created_at",
        ]
        read_only_fields = fields

class AdminVideoSubmissionSerializer(VideoSubmissionSerializer):
    ai_assessment = AIVideoAssessmentSerializer(read_only=True)

    class Meta(VideoSubmissionSerializer.Meta):
        fields = VideoSubmissionSerializer.Meta.fields + [
            "ai_assessment",
        ]
        read_only_fields = (
            VideoSubmissionSerializer.Meta.read_only_fields
            + ["ai_assessment"]
        )

class VideoSubmissionCreateSerializer(serializers.Serializer):
    competition_id = serializers.IntegerField(min_value=1)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(
        required=False,
        allow_blank=True,
    )
    video_file = serializers.FileField(
        required=False,
        allow_null=True,
    )
    external_video_url = serializers.URLField(
        required=False,
        allow_blank=True,
    )
    duration_seconds = serializers.IntegerField(
        required=False,
        min_value=0,
        default=0,
    )

    def validate(self, attrs):
        has_file = bool(attrs.get("video_file"))
        has_url = bool(attrs.get("external_video_url"))

        if has_file == has_url:
            raise serializers.ValidationError(
                "Provide exactly one video file or external video URL."
            )

        video_file = attrs.get("video_file")

        if video_file:
            validate_uploaded_video(video_file)

        return attrs


class VideoSubmissionReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[
            VideoSubmission.Status.APPROVED,
            VideoSubmission.Status.REJECTED,
            VideoSubmission.Status.RESUBMISSION_REQUIRED,
        ]
    )

    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class AIVideoAssessmentResultSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[
            AIVideoAssessment.Decision.QUALIFIED,
            AIVideoAssessment.Decision.NOT_QUALIFIED,
            AIVideoAssessment.Decision.NEEDS_HUMAN_REVIEW,
            AIVideoAssessment.Decision.ERROR,
        ]
    )

    provider = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
    )

    model_version = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
    )

    assessment_reference = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
    )

    score = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=0,
        max_value=100,
        required=False,
        allow_null=True,
    )

    assessment_details = serializers.JSONField(
        required=False,
    )

    error_message = serializers.CharField(
        required=False,
        allow_blank=True,
    )
