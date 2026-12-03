from django.urls import path

from apps.students.api.views import (
    StudentProfileCreateView,
    StudentProfileView,
    GuardianListCreateView,
    GuardianDetailView,
)


urlpatterns = [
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
]