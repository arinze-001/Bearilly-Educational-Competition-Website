
from django.urls import path

from apps.results.api.views import (
    ExaminationResultListView,
    ExaminationResultDetailView,
    ResultAuditLogListView,
)


urlpatterns = [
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
