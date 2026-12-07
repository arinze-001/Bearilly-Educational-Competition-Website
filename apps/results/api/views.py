
from rest_framework import generics, permissions
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView
from rest_framework.response import Response

from apps.results.models import (
    ExaminationResult,
    ResultAuditLog,
)

from apps.results.api.serializers import (
    ExaminationResultSerializer,
    ResultAuditLogSerializer,
)

from apps.results.api.permissions import (
    IsResultsAdministrator,
    is_results_administrator,
)


class ExaminationResultListView(generics.ListAPIView):
    serializer_class = ExaminationResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = ExaminationResult.objects.select_related(
            "attempt",
            "attempt__examination",
            "student",
            "student__user",
            "competition",
            "category",
        )

        if is_results_administrator(self.request.user):
            return queryset

        if getattr(self.request.user, "role", None) != "STUDENT":
            raise PermissionDenied(
                "You are not authorized to view examination results."
            )

        return queryset.filter(student__user=self.request.user)


class ExaminationResultDetailView(generics.RetrieveAPIView):
    serializer_class = ExaminationResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = ExaminationResult.objects.select_related(
            "attempt",
            "attempt__examination",
            "student",
            "student__user",
            "competition",
            "category",
        )

        if is_results_administrator(self.request.user):
            return queryset

        if getattr(self.request.user, "role", None) != "STUDENT":
            raise PermissionDenied(
                "You are not authorized to view examination results."
            )

        return queryset.filter(student__user=self.request.user)


class ResultAuditLogListView(generics.ListAPIView):
    serializer_class = ResultAuditLogSerializer
    permission_classes = [IsResultsAdministrator]

    def get_queryset(self):
        return ResultAuditLog.objects.filter(
            result_id=self.kwargs["result_id"]
        ).select_related(
            "result",
            "performed_by",
        )


class AcademicChampionsLeaderboardView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        results = (
            ExaminationResult.objects.filter(
                student__is_approved=True,
                qualification_status=ExaminationResult.QualificationStatus.PASSED,
                graded_at__isnull=False,
            )
            .select_related(
                "student",
                "student__user",
                "competition",
            )
            .order_by(
                "student_id",
                "-percentage",
                "-marks_obtained",
                "-graded_at",
            )
        )

        best_results = {}
        for result in results:
            if result.student_id not in best_results:
                best_results[result.student_id] = result

        ranked_results = sorted(
            best_results.values(),
            key=lambda result: (
                -result.percentage,
                -result.marks_obtained,
                result.graded_at,
            ),
        )

        leaderboard = []
        previous_score = None
        previous_rank = None

        for index, result in enumerate(ranked_results):
            score = (
                result.percentage,
                result.marks_obtained,
            )

            if score == previous_score:
                rank = previous_rank
            else:
                rank = index + 1

            if rank > 3:
                break

            medal_details = {
                1: ("GOLD", "🥇"),
                2: ("SILVER", "🥈"),
                3: ("BRONZE", "🥉"),
            }

            medal, medal_emoji = medal_details[rank]

            full_name = result.student.user.get_full_name().strip()
            if not full_name:
                full_name = result.student.user.username

            leaderboard.append({
                "rank": rank,
                "student_name": full_name,
                "percentage": result.percentage,
                "marks_obtained": result.marks_obtained,
                "total_marks": result.total_marks,
                "competition_name": result.competition.name,
                "medal": medal,
                "medal_emoji": medal_emoji,
            })

            previous_score = score
            previous_rank = rank

        return Response(leaderboard)
