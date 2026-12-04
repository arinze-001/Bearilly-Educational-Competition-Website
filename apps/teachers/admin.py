
from django.contrib import admin

from apps.teachers.models import (
    TeacherProfile,
    TeacherCompetitionAssignment,
    TeacherExaminationAssignment,
)


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = (
        "employee_number",
        "user",
        "qualification",
        "specialization",
        "school_name",
        "is_active",
    )

    list_filter = (
        "is_active",
        "school_name",
    )

    search_fields = (
        "employee_number",
        "user__username",
        "user__first_name",
        "user__last_name",
        "user__email",
    )


@admin.register(TeacherCompetitionAssignment)
class TeacherCompetitionAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "teacher",
        "category",
        "assigned_at",
    )

    search_fields = (
        "teacher__employee_number",
        "teacher__user__username",
        "category__competition__name",
    )


@admin.register(TeacherExaminationAssignment)
class TeacherExaminationAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "teacher",
        "examination",
        "assigned_at",
    )

    search_fields = (
        "teacher__employee_number",
        "teacher__user__username",
        "examination__title",
    )
