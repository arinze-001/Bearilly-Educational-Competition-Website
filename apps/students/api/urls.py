
from django.urls import path

from apps.students.api.views import (
    StudentProfileCreateView,
    StudentProfileView,
    GuardianListCreateView,
    GuardianDetailView,
)

from apps.students.api.guardian_views import (
    GuardianLinkedStudentsView,
    GuardianLinkedStudentDetailView,
    GuardianStudentLinkAdminListCreateView,
    GuardianStudentLinkAdminDetailView,
)


urlpatterns = [
    # Existing student profile endpoints
    path(
        "profile/create/",
        StudentProfileCreateView.as_view(),
        name="student-profile-create",
    ),
    path(
        "profile/",
        StudentProfileView.as_view(),
        name="student-profile",
    ),

    # Existing student-managed guardian contact endpoints
    path(
        "guardians/",
        GuardianListCreateView.as_view(),
        name="guardian-list-create",
    ),
    path(
        "guardians/<int:pk>/",
        GuardianDetailView.as_view(),
        name="guardian-detail",
    ),

    # Guardian portal endpoints
    path(
        "guardian-portal/students/",
        GuardianLinkedStudentsView.as_view(),
        name="guardian-linked-students",
    ),
    path(
        "guardian-portal/students/<int:student_id>/",
        GuardianLinkedStudentDetailView.as_view(),
        name="guardian-linked-student-detail",
    ),

    # Administrator guardian-link management endpoints
    path(
        "admin/guardian-links/",
        GuardianStudentLinkAdminListCreateView.as_view(),
        name="admin-guardian-link-list-create",
    ),
    path(
        "admin/guardian-links/<int:pk>/",
        GuardianStudentLinkAdminDetailView.as_view(),
        name="admin-guardian-link-detail",
    ),
]
