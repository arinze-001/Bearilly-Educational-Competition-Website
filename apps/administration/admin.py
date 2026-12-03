
from django.contrib import admin

from .models import AdminAuditLog, StaffProfile, SystemConfiguration


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = (
        "employee_id",
        "user",
        "department",
        "job_title",
        "is_active",
        "created_at",
    )

    list_filter = ("department", "is_active")

    search_fields = (
        "employee_id",
        "user__username",
        "user__email",
        "job_title",
    )

    readonly_fields = ("created_at", "updated_at")


@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "action",
        "module",
        "object_type",
        "object_id",
        "created_at",
    )

    list_filter = ("action", "module", "created_at")

    search_fields = (
        "user__username",
        "module",
        "object_type",
        "object_id",
        "description",
        "ip_address",
    )

    readonly_fields = (
        "user",
        "action",
        "module",
        "object_type",
        "object_id",
        "description",
        "previous_data",
        "new_data",
        "ip_address",
        "created_at",
    )

    ordering = ("-created_at",)


@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    list_display = (
        "key",
        "is_public",
        "updated_by",
        "updated_at",
    )

    list_filter = ("is_public",)

    search_fields = ("key", "description")

    readonly_fields = ("updated_at",)
