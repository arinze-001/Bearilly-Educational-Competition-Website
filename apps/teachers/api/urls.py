
from django.urls import path

from apps.teachers.api.views import (
    TeacherListCreateView,
    TeacherDetailView,
    TeacherOwnProfileView,
    TeacherCompetitionAssignmentListView,
    TeacherExaminationAssignmentListView,
    TeacherQuestionSubmissionListCreateView,
    TeacherQuestionSubmissionDetailView,
    TeacherQuestionSubmissionSubmitView,
    AdminQuestionSubmissionReviewView,
)

urlpatterns = [
    path(
        "",
        TeacherListCreateView.as_view(),
        name="teacher-list-create",
    ),
    path(
        "my-profile/",
        TeacherOwnProfileView.as_view(),
        name="teacher-own-profile",
    ),
    path(
        "<int:pk>/",
        TeacherDetailView.as_view(),
        name="teacher-detail",
    ),
    path(
        "competition-assignments/",
        TeacherCompetitionAssignmentListView.as_view(),
        name="teacher-competition-assignments",
    ),
    path(
        "examination-assignments/",
        TeacherExaminationAssignmentListView.as_view(),
        name="teacher-examination-assignments",
    ),
    path(
        "question-submissions/",
        TeacherQuestionSubmissionListCreateView.as_view(),
        name="teacher-question-submissions",
    ),
    path(
        "question-submissions/<int:pk>/",
        TeacherQuestionSubmissionDetailView.as_view(),
        name="teacher-question-submission-detail",
    ),
    path(
        "question-submissions/<int:pk>/submit/",
        TeacherQuestionSubmissionSubmitView.as_view(),
        name="teacher-question-submission-submit",
    ),
    path(
        "admin/question-submissions/<int:pk>/review/",
        AdminQuestionSubmissionReviewView.as_view(),
        name="admin-review-question-submission",
    ),
]
