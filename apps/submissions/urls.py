from django.urls import path

from apps.submissions.views import (
    VideoSubmissionListCreateView,
    VideoSubmissionDetailView,
    VideoSubmissionSubmitView,
    AdminVideoSubmissionListView,
    AdminVideoSubmissionReviewView,
)

urlpatterns = [
    path(
        "",
        VideoSubmissionListCreateView.as_view(),
        name="submission-list-create",
    ),
    path(
        "<int:pk>/",
        VideoSubmissionDetailView.as_view(),
        name="submission-detail",
    ),
    path(
        "<int:submission_id>/submit/",
        VideoSubmissionSubmitView.as_view(),
        name="submission-submit",
    ),
    path(
        "admin/",
        AdminVideoSubmissionListView.as_view(),
        name="admin-submission-list",
    ),
    path(
        "admin/<int:submission_id>/review/",
        AdminVideoSubmissionReviewView.as_view(),
        name="admin-submission-review",
    ),
]