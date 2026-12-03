
from django.contrib import admin

from .models import GuardianProfile, StudentProfile


class GuardianProfileInline(admin.TabularInline):
    model = GuardianProfile
    extra = 0


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "registration_number",
        "user",
        "school_name",
        "class_level",
        "competition_category",
        "is_approved",
        "created_at",
    )

    list_filter = (
        "competition_category",
        "class_level",
        "is_approved",
        "country",
        "state",
    )

    search_fields = (
        "registration_number",
        "user__username",
        "user__email",
        "school_name",
    )

    readonly_fields = ("created_at", "updated_at")

    inlines = [GuardianProfileInline]

    ordering = ("-created_at",)


@admin.register(GuardianProfile)
class GuardianProfileAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "student",
        "relationship",
        "phone_number",
        "email",
        "is_primary_contact",
    )

    list_filter = ("relationship", "is_primary_contact")

    search_fields = (
        "full_name",
        "student__registration_number",
        "phone_number",
        "email",
    )
