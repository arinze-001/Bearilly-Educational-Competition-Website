
from rest_framework import serializers

from apps.products.models import (
    ProductCategory,
    StudentProduct,
    RevenueShareRule,
    ProductSale,
    PaymentTransaction,
)


class ProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = ["id", "name", "description"]
        read_only_fields = fields


class StudentProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )
    student_name = serializers.CharField(
        source="student.user.get_full_name",
        read_only=True,
    )

    class Meta:
        model = StudentProduct
        fields = [
            "id", "category", "category_name", "student_name",
            "title", "description", "image_url", "product_file",
            "price", "currency", "status", "purchase_url",
            "parfuntish_support_url", "gift_url", "submitted_at",
            "approved_at", "published_at", "reviewer_feedback",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "student_name", "status", "submitted_at",
            "approved_at", "published_at", "reviewer_feedback",
            "created_at", "updated_at",
        ]


class StudentProductCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProduct
        fields = [
            "category", "title", "description", "image_url",
            "product_file", "price", "currency", "purchase_url",
            "parfuntish_support_url", "gift_url",
        ]

    def validate_category(self, value):
        if not value.is_active:
            raise serializers.ValidationError(
                "This product category is currently inactive."
            )
        return value

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Product price cannot be negative."
            )
        return value

    def validate_currency(self, value):
        value = value.upper()
        if len(value) != 3:
            raise serializers.ValidationError(
                "Currency must contain exactly three characters."
            )
        return value


class StudentProductReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[
            ("APPROVED", "Approved"),
            ("REJECTED", "Rejected"),
        ]
    )
    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )


class RevenueShareRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RevenueShareRule
        fields = [
            "id", "name", "student_percentage",
            "platform_percentage", "is_active",
            "effective_from", "effective_until", "created_at",
        ]
        read_only_fields = fields


class ProductSaleSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(
        source="product.title",
        read_only=True,
    )
    student_name = serializers.CharField(
        source="product.student.user.get_full_name",
        read_only=True,
    )

    class Meta:
        model = ProductSale
        fields = [
            "id", "product", "product_title", "student_name",
            "revenue_share_rule", "external_reference", "quantity",
            "unit_price", "total_amount", "student_amount",
            "platform_amount", "currency", "status",
            "sold_at", "created_at",
        ]
        read_only_fields = fields


class ProductSaleCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, default=1)
    external_reference = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=150,
    )


class PaymentCheckoutSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(
        min_value=1,
        max_value=20,
        default=1,
    )
    checkout_currency = serializers.CharField(
        max_length=3,
        default="NGN",
    )
    idempotency_key = serializers.UUIDField()

    def validate_checkout_currency(self, value):
        value = value.strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise serializers.ValidationError(
                "Enter a valid three-letter currency code."
            )
        return value


class PaymentTransactionSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(
        source="sale.product.title",
        read_only=True,
    )

    class Meta:
        model = PaymentTransaction
        fields = [
            "reference",
            "product_title",
            "status",
            "original_amount",
            "original_currency",
            "checkout_amount",
            "checkout_currency",
            "checkout_url",
            "created_at",
            "paid_at",
        ]
        read_only_fields = fields
