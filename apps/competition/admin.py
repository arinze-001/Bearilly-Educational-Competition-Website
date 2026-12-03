
from django.contrib import admin

from .models import (
    Competition,
    CompetitionCategory,
    CompetitionRegistration,
)


class CompetitionCategoryInline(admin.TabularInline):
    model = CompetitionCategory
    extra = 0


@admin.register(Competition)
class CompetitionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "status",
        "start_date",
        "end_date",
        "registration_start",
        "registration_end",
        "is_published",
    )

    list_filter = ("status", "is_published")

    search_fields = ("name", "slug", "description")

    prepopulated_fields = {"slug": ("name",)}

    readonly_fields = ("created_at", "updated_at")

    inlines = [CompetitionCategoryInline]

    ordering = ("-created_at",)


@admin.register(CompetitionCategory)
class CompetitionCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "competition",
        "level",
        "minimum_questions",
        "examination_duration_minutes",
        "pass_mark_percentage",
        "is_active",
    )

    list_filter = ("level", "is_active", "competition")

    search_fields = ("competition__name", "level")


@admin.register(CompetitionRegistration)
class CompetitionRegistrationAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "competition",
        "category",
        "status",
        "registered_at",
        "reviewed_at",
    )

    list_filter = ("status", "competition", "category")

    search_fields = (
        "student__registration_number",
        "student__user__username",
        "competition__name",
    )

    readonly_fields = ("registered_at",)
    ordering = ("-registered_at",)
