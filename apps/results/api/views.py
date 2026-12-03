
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from apps.results.models import (
    ExaminationResult,
    ResultAuditLog,
)

from apps.results.api.serializers import (
    ExaminationResultSerializer,
    ResultAuditLogSerializer,
)

from apps.results.api.permissions import IsResultsAdministrator


def is_results_administrator(user):
    return (
        user.is_staff
        or user.is_superuser
        or getattr(user, "role", None) == "ADMIN"
    )


class ExaminationResultListView(generics.ListAPIView):
    serializer_class = ExaminationResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = ExaminationResult.objects.select_related(
            "attempt",
            "attempt__examination",
            "student",
            "competition",
            "category",
        )

        if is_results_administrator(self.request.user):
            return queryset

        if getattr(self.request.user, "role", None) != "STUDENT":
            raise PermissionDenied(
                "You are not authorized to view examination results."
            )

        return queryset.filter(
            student__user=self.request.user
        )


class ExaminationResultDetailView(generics.RetrieveAPIView):
    serializer_class = ExaminationResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = ExaminationResult.objects.select_related(
            "attempt",
            "attempt__examination",
            "student",
            "competition",
            "category",
        )

        if is_results_administrator(self.request.user):
            return queryset

        if getattr(self.request.user, "role", None) != "STUDENT":
            raise PermissionDenied(
                "You are not authorized to view examination results."
            )

        return queryset.filter(
            student__user=self.request.user
        )


class ResultAuditLogListView(generics.ListAPIView):
    serializer_class = ResultAuditLogSerializer
    permission_classes = [IsResultsAdministrator]

    def get_queryset(self):
        result_id = self.kwargs["result_id"]

        return ResultAuditLog.objects.filter(
            result_id=result_id
        ).select_related(
            "result",
            "performed_by",
        )
