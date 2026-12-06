from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Exam,
    ExamAttempt,
    Notification,
    Product,
    ProductOrderRequest,
    ProductSupport,
    Prize,
    Question,
    User,
    VideoSubmission,
)


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1


@admin.register(User)
class CoreUserAdmin(UserAdmin):
    list_display = (
        "username",
        "competition_id",
        "email",
        "role",
        "current_stage",
        "is_staff",
    )
    list_filter = ("role", "academic_category", "current_stage", "is_staff")
    search_fields = ("username", "email", "competition_id")
    fieldsets = UserAdmin.fieldsets + (
        (
            "Competition Profile",
            {
                "fields": (
                    "role",
                    "competition_id",
                    "date_of_birth",
                    "school_name",
                    "student_class",
                    "academic_category",
                    "favorite_subject",
                    "parent_name",
                    "parent_phone",
                    "parent_email",
                    "parent_consent",
                    "current_stage",
                )
            },
        ),
    )
    readonly_fields = ("competition_id",)


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("subject", "academic_category", "duration_minutes")
    list_filter = ("academic_category",)
    inlines = [QuestionInline]


@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ("student", "exam", "score", "passed", "submitted_at")
    list_filter = ("passed", "exam__academic_category")
    search_fields = ("student__username", "student__competition_id")


@admin.register(Prize)
class PrizeAdmin(admin.ModelAdmin):
    list_display = ("title", "unlocked_at_stage")
    list_filter = ("unlocked_at_stage",)
    filter_horizontal = ("claimed_by",)


@admin.register(VideoSubmission)
class VideoSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "review_status",
        "ai_score",
        "admin_score",
        "qualified_stage_3",
    )
    list_filter = ("review_status", "qualified_stage_3")
    search_fields = ("student__username", "student__competition_id")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "approval_status", "support_count")
    list_filter = ("approval_status", "template_type")
    search_fields = ("title", "student__username", "student__competition_id")


@admin.register(ProductSupport)
class ProductSupportAdmin(admin.ModelAdmin):
    list_display = ("product", "student", "created_at")
    search_fields = ("product__title", "student__username")


@admin.register(ProductOrderRequest)
class ProductOrderRequestAdmin(admin.ModelAdmin):
    list_display = ("product", "student", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("product__title", "student__username")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "recipient",
        "notification_type",
        "is_read",
        "created_at",
    )
    list_filter = ("notification_type", "is_read")
    search_fields = ("title", "recipient__username", "recipient__competition_id")
