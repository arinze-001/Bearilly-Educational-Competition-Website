
from django.contrib import admin

from .models import (
    AnswerOption,
    AttemptQuestion,
    Examination,
    ExaminationAttempt,
    Question,
    StudentAnswer,
)


class AnswerOptionInline(admin.TabularInline):
    model = AnswerOption
    extra = 0


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "category",
        "difficulty",
        "marks",
        "is_active",
        "created_at",
    )

    list_filter = ("category", "difficulty", "is_active")
    search_fields = ("question_text", "explanation")
    inlines = [AnswerOptionInline]
    readonly_fields = ("created_at", "updated_at")


@admin.register(AnswerOption)
class AnswerOptionAdmin(admin.ModelAdmin):
    list_display = (
        "question",
        "option_label",
        "option_text",
        "is_correct",
    )

    list_filter = ("is_correct", "option_label")
    search_fields = ("question__question_text", "option_text")


@admin.register(Examination)
class ExaminationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "competition_category",
        "total_questions",
        "duration_minutes",
        "is_published",
        "created_at",
    )

    list_filter = ("competition_category", "is_published")
    search_fields = ("title", "description")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ExaminationAttempt)
class ExaminationAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "examination",
        "attempt_number",
        "status",
        "started_at",
        "deadline_at",
        "submitted_at",
        "percentage",
        "is_passed",
    )

    list_filter = ("status", "is_passed", "examination")

    search_fields = (
        "student__registration_number",
        "student__user__username",
        "examination__title",
    )

    readonly_fields = (
        "started_at",
        "deadline_at",
        "submitted_at",
        "answers_released_at",
        "total_marks",
        "marks_obtained",
        "percentage",
        "is_passed",
    )

    ordering = ("-started_at",)


@admin.register(AttemptQuestion)
class AttemptQuestionAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "display_order")
    list_filter = ("attempt__examination",)

    search_fields = (
        "attempt__student__registration_number",
        "question__question_text",
    )


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = (
        "attempt_question",
        "selected_option",
        "answered_at",
    )

    search_fields = (
        "attempt_question__attempt__student__registration_number",
        "attempt_question__question__question_text",
    )

    readonly_fields = ("answered_at",)
