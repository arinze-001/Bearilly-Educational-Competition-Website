
from django.contrib import admin

from .models import ExaminationResult, ResultAuditLog


@admin.register(ExaminationResult)
class ExaminationResultAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "competition",
        "category",
        "correct_answers",
        "incorrect_answers",
        "unanswered_questions",
        "percentage",
        "qualification_status",
        "graded_at",
    )

    list_filter = (
        "competition",
        "category",
        "qualification_status",
    )

    search_fields = (
        "student__registration_number",
        "student__user__username",
        "competition__name",
    )

    readonly_fields = (
        "graded_at",
        "created_at",
        "updated_at",
    )

    ordering = ("-graded_at",)


@admin.register(ResultAuditLog)
class ResultAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "result",
        "action",
        "performed_by",
        "created_at",
    )

    list_filter = ("action", "created_at")

    search_fields = (
        "result__student__registration_number",
        "performed_by__username",
        "notes",
    )

    readonly_fields = (
        "result",
        "action",
        "previous_value",
        "new_value",
        "performed_by",
        "notes",
        "created_at",
    )

    ordering = ("-created_at",)
