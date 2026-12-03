
from django.contrib import admin

from .models import Notification, NotificationLog


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "recipient",
        "notification_type",
        "is_read",
        "created_at",
    )

    list_filter = ("notification_type", "is_read", "created_at")

    search_fields = (
        "title",
        "message",
        "recipient__username",
        "recipient__email",
    )

    readonly_fields = ("created_at", "read_at")

    ordering = ("-created_at",)


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = (
        "notification",
        "channel",
        "status",
        "attempted_at",
        "delivered_at",
    )

    list_filter = ("channel", "status", "attempted_at")

    search_fields = (
        "notification__title",
        "notification__recipient__username",
        "provider_reference",
    )

    readonly_fields = (
        "notification",
        "channel",
        "status",
        "provider_reference",
        "error_message",
        "attempted_at",
        "delivered_at",
    )

    ordering = ("-attempted_at",)
