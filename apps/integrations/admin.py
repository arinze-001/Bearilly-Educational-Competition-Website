
from django.contrib import admin

from .models import (
    IntegrationProvider,
    IntegrationConnection,
    AutomationWorkflow,
    WorkflowExecution,
)


@admin.register(IntegrationProvider)
class IntegrationProviderAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "category",
        "is_available",
        "updated_at",
    )
    list_filter = ("category", "is_available")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")


@admin.register(IntegrationConnection)
class IntegrationConnectionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "provider",
        "authentication_type",
        "status",
        "is_active",
        "last_tested_at",
    )
    list_filter = (
        "provider",
        "authentication_type",
        "status",
        "is_active",
    )
    search_fields = ("name", "provider__name")
    readonly_fields = (
        "created_at",
        "updated_at",
        "last_tested_at",
        "last_error",
    )

    # Never display encrypted credentials in Django Admin.
    exclude = ("encrypted_credentials",)


@admin.register(AutomationWorkflow)
class AutomationWorkflowAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "trigger_event",
        "status",
        "is_enabled",
        "created_by",
        "created_at",
    )
    list_filter = ("status", "is_enabled")
    search_fields = ("name", "description", "trigger_event")
    readonly_fields = ("created_at", "updated_at")


@admin.register(WorkflowExecution)
class WorkflowExecutionAdmin(admin.ModelAdmin):
    list_display = (
        "workflow",
        "status",
        "attempts",
        "started_at",
        "completed_at",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("workflow__name", "error_message")
    readonly_fields = (
        "workflow",
        "status",
        "trigger_data",
        "execution_result",
        "error_message",
        "attempts",
        "started_at",
        "completed_at",
        "created_at",
    )

    def has_add_permission(self, request):
        return False
