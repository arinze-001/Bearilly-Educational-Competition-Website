
from django.urls import path

from apps.examinations.api.views import (
    AvailableExaminationListView,
    StartExaminationView,
    ExaminationAttemptDetailView,
    SaveExaminationAnswerView,
    SubmitExaminationView,
)

from apps.examinations.api.admin_views import (
    AdminExaminationListCreateView,
    AdminExaminationDetailView,
    AdminQuestionListCreateView,
    AdminQuestionDetailView,
    AdminAnswerOptionListCreateView,
    AdminAnswerOptionDetailView,
    AdminExaminationAttemptListView,
)


urlpatterns = [
    # Student examination endpoints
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

    # Administrator examination management
    path(
        "admin/examinations/",
        AdminExaminationListCreateView.as_view(),
        name="admin-examination-list-create",
    ),
    path(
        "admin/examinations/<int:pk>/",
        AdminExaminationDetailView.as_view(),
        name="admin-examination-detail",
    ),

    # Administrator question bank
    path(
        "admin/questions/",
        AdminQuestionListCreateView.as_view(),
        name="admin-question-list-create",
    ),
    path(
        "admin/questions/<int:pk>/",
        AdminQuestionDetailView.as_view(),
        name="admin-question-detail",
    ),

    # Administrator answer options
    path(
        "admin/options/",
        AdminAnswerOptionListCreateView.as_view(),
        name="admin-answer-option-list-create",
    ),
    path(
        "admin/options/<int:pk>/",
        AdminAnswerOptionDetailView.as_view(),
        name="admin-answer-option-detail",
    ),

    # Administrator examination monitoring
    path(
        "admin/attempts/",
        AdminExaminationAttemptListView.as_view(),
        name="admin-examination-attempt-list",
    ),
]
