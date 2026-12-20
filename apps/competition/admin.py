from django import forms
from django.contrib import admin

from .models import (
    Competition,
    CompetitionCategory,
    CompetitionRegistration,
    Subject,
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


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "competition",
        "is_active",
        "created_at",
    )

    list_filter = (
        "competition",
        "is_active",
        "available_categories",
    )

    search_fields = (
        "name",
        "slug",
        "competition__name",
        "description",
    )

    filter_horizontal = ("available_categories",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("competition__name", "name")


class CompetitionRegistrationAdminForm(forms.ModelForm):
    class Meta:
        model = CompetitionRegistration
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        competition = cleaned_data.get("competition")
        category = cleaned_data.get("category")

        if competition and category:
            if category.competition_id != competition.id:
                self.add_error(
                    "category",
                    "This category does not belong to the selected competition.",
                )

        return cleaned_data


@admin.register(CompetitionRegistration)
class CompetitionRegistrationAdmin(admin.ModelAdmin):
    form = CompetitionRegistrationAdminForm

    list_display = (
        "student",
        "competition",
        "category",
        "status",
        "registered_at",
        "reviewed_at",
        "reviewed_by",
    )

    list_filter = ("status", "competition", "category")

    search_fields = (
        "student__registration_number",
        "student__user__username",
        "competition__name",
        "reviewed_by__username",
    )

    readonly_fields = (
        "registered_at",
        "reviewed_at",
        "reviewed_by",
    )

    ordering = ("-registered_at",)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))

        if obj:
            fields.extend(("student", "competition"))

        return tuple(fields)

    def save_model(self, request, obj, form, change):
        previous_status = None

        if change:
            previous_status = (
                CompetitionRegistration.objects
                .filter(pk=obj.pk)
                .values_list("status", flat=True)
                .first()
            )

        if obj.status == CompetitionRegistration.Status.PENDING:
            obj.reviewed_by = None

        elif obj.status in (
            CompetitionRegistration.Status.APPROVED,
            CompetitionRegistration.Status.REJECTED,
        ):
            if not change or previous_status != obj.status:
                obj.reviewed_by = request.user

        super().save_model(request, obj, form, change)