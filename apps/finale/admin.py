
from django.contrib import admin, messages

from .models import (
    Certificate,
    Finalist,
    FinalRanking,
    JudgeAssignment,
    JudgingCriterion,
    JudgingScore,
    Winner,
)

from apps.certificates.services import (
    approve_completion_certificate,
    issue_approved_certificate_pdf,
)

from apps.finale.services import FinaleServiceError


@admin.register(Finalist)
class FinalistAdmin(admin.ModelAdmin):
    list_display = (
        "finalist_number",
        "student",
        "competition",
        "category",
        "status",
        "confirmed_at",
        "created_at",
    )
    list_filter = ("status", "competition", "category")
    search_fields = (
        "finalist_number",
        "student__registration_number",
        "student__user__username",
        "competition__name",
    )
    readonly_fields = ("created_at",)


@admin.register(JudgingCriterion)
class JudgingCriterionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "competition",
        "maximum_score",
        "weight_percentage",
        "is_active",
    )
    list_filter = ("competition", "is_active")
    search_fields = ("name", "description")


@admin.register(JudgeAssignment)
class JudgeAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        "judge",
        "finalist",
        "assigned_at",
        "is_active",
    )
    list_filter = ("is_active", "assigned_at")
    search_fields = (
        "judge__username",
        "finalist__finalist_number",
        "finalist__student__registration_number",
    )
    readonly_fields = ("assigned_at",)


@admin.register(JudgingScore)
class JudgingScoreAdmin(admin.ModelAdmin):
    list_display = (
        "assignment",
        "criterion",
        "score",
        "submitted_at",
    )
    list_filter = ("criterion", "submitted_at")
    search_fields = (
        "assignment__judge__username",
        "assignment__finalist__finalist_number",
        "criterion__name",
    )
    readonly_fields = ("submitted_at",)


@admin.register(FinalRanking)
class FinalRankingAdmin(admin.ModelAdmin):
    list_display = (
        "finalist",
        "rank",
        "total_score",
        "calculated_at",
    )
    list_filter = ("rank",)
    search_fields = (
        "finalist__finalist_number",
        "finalist__student__registration_number",
    )
    readonly_fields = ("calculated_at",)
    ordering = ("rank",)


@admin.register(Winner)
class WinnerAdmin(admin.ModelAdmin):
    list_display = (
        "finalist",
        "competition",
        "award_type",
        "award_title",
        "announced_at",
        "created_at",
    )
    list_filter = ("competition", "award_type")
    search_fields = (
        "finalist__finalist_number",
        "finalist__student__registration_number",
        "award_title",
    )
    readonly_fields = ("created_at",)


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = (
        "certificate_number",
        "certificate_type",
        "student",
        "winner",
        "approval_status",
        "issued_at",
        "is_valid",
    )

    list_filter = (
        "certificate_type",
        "approval_status",
        "is_valid",
        "issued_at",
    )

    search_fields = (
        "certificate_number",
        "student__registration_number",
        "student__user__username",
        "winner__award_title",
        "winner__finalist__finalist_number",
    )

    readonly_fields = (
        "reference",
        "approved_at",
        "issued_at",
        "file",
    )

    actions = (
        "approve_and_issue_certificates",
        "recover_approved_certificate_pdfs",
    )

    fieldsets = (
        ("Certificate Information", {
            "fields": (
                "reference",
                "certificate_number",
                "certificate_type",
                "student",
                "winner",
                "examination_result",
            )
        }),
        ("Approval", {
            "fields": (
                "approval_status",
                "approved_by",
                "approved_at",
                "rejection_reason",
            )
        }),
        ("Issuance", {
            "fields": (
                "file",
                "issued_at",
                "is_valid",
            )
        }),
    )

    @admin.action(
        description="Approve selected certificates and generate PDFs"
    )
    def approve_and_issue_certificates(self, request, queryset):
        success_count = 0
        error_count = 0

        for certificate in queryset:
            try:
                approve_completion_certificate(
                    certificate.pk,
                    request.user,
                )
                success_count += 1

            except FinaleServiceError as error:
                error_count += 1
                self.message_user(
                    request,
                    f"{certificate.certificate_number}: {error}",
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                f"{success_count} certificate(s) approved and issued.",
                level=messages.SUCCESS,
            )

        if error_count:
            self.message_user(
                request,
                f"{error_count} certificate(s) could not be issued.",
                level=messages.WARNING,
            )

    @admin.action(
        description="Recover PDFs for selected approved certificates"
    )
    def recover_approved_certificate_pdfs(self, request, queryset):
        success_count = 0
        error_count = 0

        for certificate in queryset:
            try:
                issue_approved_certificate_pdf(
                    certificate.pk,
                    request.user,
                )
                success_count += 1

            except FinaleServiceError as error:
                error_count += 1
                self.message_user(
                    request,
                    f"{certificate.certificate_number}: {error}",
                    level=messages.ERROR,
                )

        if success_count:
            self.message_user(
                request,
                (
                    f"{success_count} approved certificate PDF(s) "
                    "successfully recovered or verified."
                ),
                level=messages.SUCCESS,
            )

        if error_count:
            self.message_user(
                request,
                f"{error_count} certificate(s) could not be recovered.",
                level=messages.WARNING,
            )
