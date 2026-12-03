
from django.contrib import admin

from .models import Prize, PrizeCategory, PrizeRedemption


@admin.register(PrizeCategory)
class PrizeCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "description")


@admin.register(Prize)
class PrizeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "quantity_available",
        "availability",
        "minimum_percentage",
        "is_published",
        "created_at",
    )

    list_filter = (
        "category",
        "availability",
        "is_published",
    )

    search_fields = ("name", "description")

    readonly_fields = ("created_at", "updated_at")


@admin.register(PrizeRedemption)
class PrizeRedemptionAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "student",
        "prize",
        "status",
        "requested_at",
        "reviewed_at",
        "fulfilled_at",
    )

    list_filter = ("status", "prize__category")

    search_fields = (
        "reference",
        "student__registration_number",
        "student__user__username",
        "prize__name",
    )

    readonly_fields = (
        "reference",
        "requested_at",
        "reviewed_at",
        "fulfilled_at",
    )

    ordering = ("-requested_at",)
