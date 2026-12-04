
from django.urls import path

from apps.teachers.api.views import (
    TeacherListCreateView,
    TeacherDetailView,
    TeacherOwnProfileView,
    TeacherCompetitionAssignmentListView,
    TeacherExaminationAssignmentListView,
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
]
