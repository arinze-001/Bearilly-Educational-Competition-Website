
from django.urls import path

from apps.submissions.api.views import (
    StudentVideoSubmissionListCreateView,
    StudentVideoSubmissionDetailView,
    StudentVideoSubmissionSubmitView,
    StudentVideoAssessmentDetailView,
    AdminVideoSubmissionListView,
    AdminPrepareAIVideoAssessmentView,
    AdminRunAIVideoAssessmentView,
    AdminRecordAIVideoAssessmentView,
    AdminReviewVideoSubmissionView,
    AdminVideoReviewLogListView,
)


urlpatterns = [
    # Student video submissions
    path(
        "",
        StudentVideoSubmissionListCreateView.as_view(),
        name="video-submission-list-create",
    ),
    path(
        "<int:pk>/",
        StudentVideoSubmissionDetailView.as_view(),
        name="video-submission-detail",
    ),
    path(
        "<int:submission_id>/submit/",
        StudentVideoSubmissionSubmitView.as_view(),
        name="video-submission-submit",
    ),

    # Student AI assessment results
    path(
        "<int:submission_id>/assessment/",
        StudentVideoAssessmentDetailView.as_view(),
        name="student-video-assessment",
    ),

    # Administrator submission management
    path(
        "admin/submissions/",
        AdminVideoSubmissionListView.as_view(),
        name="admin-video-submission-list",
    ),
    path(
        "admin/submissions/<int:submission_id>/prepare-ai/",
        AdminPrepareAIVideoAssessmentView.as_view(),
        name="admin-prepare-ai-video-assessment",
    ),
    path(
        "admin/submissions/<int:submission_id>/run-ai/",
        AdminRunAIVideoAssessmentView.as_view(),
        name="admin-run-ai-video-assessment",
    ),
    path(
        "admin/submissions/<int:submission_id>/ai-result/",
        AdminRecordAIVideoAssessmentView.as_view(),
        name="admin-record-ai-video-assessment",
    ),
    path(
        "admin/submissions/<int:submission_id>/review/",
        AdminReviewVideoSubmissionView.as_view(),
        name="admin-review-video-submission",
    ),
    path(
        "admin/submissions/<int:submission_id>/review-logs/",
        AdminVideoReviewLogListView.as_view(),
        name="admin-video-review-logs",
    ),
]
