
from django.contrib import admin

from .models import (
    ProductCategory,
    ProductSale,
    PaymentTransaction,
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
        "buyer",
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
        "buyer__username",
        "buyer__email",
    )

    readonly_fields = ("created_at",)

    ordering = ("-sold_at",)


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "buyer",
        "sale",
        "provider",
        "checkout_amount",
        "checkout_currency",
        "status",
        "verified_at",
        "paid_at",
        "created_at",
    )

    list_filter = (
        "provider",
        "status",
        "original_currency",
        "checkout_currency",
        "created_at",
    )

    search_fields = (
        "reference",
        "provider_reference",
        "provider_transaction_id",
        "buyer__username",
        "buyer__email",
        "sale__product__title",
    )

    readonly_fields = (
        "reference",
        "idempotency_key",
        "provider",
        "sale",
        "buyer",
        "original_amount",
        "original_currency",
        "checkout_amount",
        "checkout_currency",
        "exchange_rate",
        "exchange_rate_provider",
        "exchange_rate_quoted_at",
        "checkout_url",
        "provider_transaction_id",
        "provider_reference",
        "status",
        "provider_fee",
        "settlement_amount",
        "settlement_currency",
        "failure_reason",
        "webhook_received_at",
        "verified_at",
        "paid_at",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
