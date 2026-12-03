from rest_framework import serializers

from apps.submissions.models import (
    VideoSubmission,
    AIVideoAssessment,
    VideoReviewLog,
)


class AIVideoAssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIVideoAssessment
        fields = [
            "id",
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
            "reviewer",
            "reviewer_username",
            "previous_status",
            "new_status",
            "feedback",
            "created_at",
        ]
        read_only_fields = fields


class VideoSubmissionSerializer(serializers.ModelSerializer):
    student_registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )

    ai_assessment = AIVideoAssessmentSerializer(read_only=True)
    review_logs = VideoReviewLogSerializer(many=True, read_only=True)

    video_file = serializers.FileField(
        required=False,
        allow_null=True,
        use_url=False,
    )

    class Meta:
        model = VideoSubmission
        fields = [
            "id",
            "student",
            "student_registration_number",
            "competition",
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
            "reviewer_feedback",
            "ai_assessment",
            "review_logs",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "student",
            "student_registration_number",
            "duration_seconds",
            "file_size_bytes",
            "status",
            "submitted_at",
            "reviewed_at",
            "reviewed_by",
            "reviewer_feedback",
            "ai_assessment",
            "review_logs",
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

        return attrs