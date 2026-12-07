
from django.urls import path

from apps.results.api.views import (
    ExaminationResultListView,
    ExaminationResultDetailView,
    ResultAuditLogListView,
    AcademicChampionsLeaderboardView,
)


urlpatterns = [
    path(
        "leaderboard/",
        AcademicChampionsLeaderboardView.as_view(),
        name="academic-champions-leaderboard",
    ),
    path(
        "",
        ExaminationResultListView.as_view(),
        name="examination-result-list",
    ),
    path(
        "<int:pk>/",
        ExaminationResultDetailView.as_view(),
        name="examination-result-detail",
    ),
    path(
        "<int:result_id>/audit/",
        ResultAuditLogListView.as_view(),
        name="result-audit-history",
    ),
]
