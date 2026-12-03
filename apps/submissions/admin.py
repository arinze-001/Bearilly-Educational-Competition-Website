
from django.contrib import admin

from .models import AIVideoAssessment, VideoReviewLog, VideoSubmission


@admin.register(VideoSubmission)
class VideoSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "student",
        "competition",
        "status",
        "duration_seconds",
        "submitted_at",
        "reviewed_at",
        "reviewed_by",
    )

    list_filter = ("status", "competition", "submitted_at")

    search_fields = (
        "title",
        "student__registration_number",
        "student__user__username",
        "competition__name",
    )

    readonly_fields = (
        "submitted_at",
        "reviewed_at",
        "created_at",
        "updated_at",
    )

    ordering = ("-submitted_at",)


@admin.register(AIVideoAssessment)
class AIVideoAssessmentAdmin(admin.ModelAdmin):
    list_display = (
        "submission",
        "provider",
        "model_version",
        "score",
        "decision",
        "assessed_at",
    )

    list_filter = ("provider", "decision", "assessed_at")

    search_fields = (
        "submission__title",
        "submission__student__registration_number",
        "assessment_reference",
    )

    readonly_fields = (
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
    )


@admin.register(VideoReviewLog)
class VideoReviewLogAdmin(admin.ModelAdmin):
    list_display = (
        "submission",
        "reviewer",
        "previous_status",
        "new_status",
        "created_at",
    )

    list_filter = ("previous_status", "new_status", "created_at")

    search_fields = (
        "submission__title",
        "reviewer__username",
        "feedback",
    )

    readonly_fields = (
        "submission",
        "reviewer",
        "previous_status",
        "new_status",
        "feedback",
        "created_at",
    )

    ordering = ("-created_at",)
