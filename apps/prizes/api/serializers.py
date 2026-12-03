
from rest_framework import serializers

from apps.prizes.models import (
    PrizeCategory,
    Prize,
    PrizeRedemption,
)


class PrizeCategorySerializer(serializers.ModelSerializer):
    prize_count = serializers.SerializerMethodField()

    class Meta:
        model = PrizeCategory
        fields = [
            "id",
            "name",
            "description",
            "is_active",
            "prize_count",
        ]
        read_only_fields = fields

    def get_prize_count(self, obj):
        return obj.prizes.filter(
            is_published=True,
            availability=Prize.Availability.AVAILABLE,
            quantity_available__gt=0,
        ).count()


class PrizeSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    class Meta:
        model = Prize
        fields = [
            "id",
            "category",
            "category_name",
            "name",
            "description",
            "image_url",
            "quantity_available",
            "availability",
            "minimum_percentage",
            "is_published",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class PrizeRedemptionSerializer(serializers.ModelSerializer):
    prize_name = serializers.CharField(
        source="prize.name",
        read_only=True,
    )
    student_registration_number = serializers.CharField(
        source="student.registration_number",
        read_only=True,
    )
    examination_percentage = serializers.DecimalField(
        source="examination_result.percentage",
        max_digits=5,
        decimal_places=2,
        read_only=True,
    )
    reviewed_by_username = serializers.CharField(
        source="reviewed_by.username",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = PrizeRedemption
        fields = [
            "id",
            "reference",
            "student",
            "student_registration_number",
            "prize",
            "prize_name",
            "examination_result",
            "examination_percentage",
            "status",
            "requested_at",
            "reviewed_at",
            "fulfilled_at",
            "reviewed_by",
            "reviewed_by_username",
            "admin_notes",
        ]
        read_only_fields = fields


class PrizeRedemptionRequestSerializer(serializers.Serializer):
    prize_id = serializers.IntegerField(min_value=1)
    examination_result_id = serializers.IntegerField(min_value=1)


class PrizeRedemptionReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[
            PrizeRedemption.Status.APPROVED,
            PrizeRedemption.Status.REJECTED,
        ]
    )
    admin_notes = serializers.CharField(
        required=False,
        allow_blank=True,
    )
