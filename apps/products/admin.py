
from django.contrib import admin

from .models import (
    ProductCategory,
    ProductSale,
    RevenueShareRule,
    StudentProduct,
)


@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")


@admin.register(StudentProduct)
class StudentProductAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "student",
        "category",
        "price",
        "currency",
        "status",
        "submitted_at",
        "approved_at",
        "published_at",
    )

    list_filter = ("status", "category", "currency")

    search_fields = (
        "title",
        "student__registration_number",
        "student__user__username",
    )

    readonly_fields = (
        "submitted_at",
        "approved_at",
        "published_at",
        "created_at",
        "updated_at",
    )

    ordering = ("-submitted_at",)


@admin.register(RevenueShareRule)
class RevenueShareRuleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "student_percentage",
        "platform_percentage",
        "is_active",
        "effective_from",
        "effective_until",
    )

    list_filter = ("is_active",)

    search_fields = ("name",)

    readonly_fields = ("created_at",)


@admin.register(ProductSale)
class ProductSaleAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "external_reference",
        "quantity",
        "total_amount",
        "student_amount",
        "platform_amount",
        "currency",
        "status",
        "sold_at",
    )

    list_filter = ("status", "currency", "sold_at")

    search_fields = (
        "product__title",
        "product__student__registration_number",
        "external_reference",
    )

    readonly_fields = ("created_at",)

    ordering = ("-sold_at",)
