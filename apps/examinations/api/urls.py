
from django.urls import path

from apps.examinations.api.views import (
    AvailableExaminationListView,
    StartExaminationView,
    ExaminationAttemptDetailView,
    SaveExaminationAnswerView,
    SubmitExaminationView,
)


urlpatterns = [
    path(
        "",
        AvailableExaminationListView.as_view(),
        name="available-examinations",
    ),
    path(
        "<int:examination_id>/start/",
        StartExaminationView.as_view(),
        name="start-examination",
    ),
    path(
        "attempts/<int:pk>/",
        ExaminationAttemptDetailView.as_view(),
        name="examination-attempt-detail",
    ),
    path(
        "answers/save/",
        SaveExaminationAnswerView.as_view(),
        name="save-examination-answer",
    ),
    path(
        "attempts/<int:attempt_id>/submit/",
        SubmitExaminationView.as_view(),
        name="submit-examination",
    ),
]
