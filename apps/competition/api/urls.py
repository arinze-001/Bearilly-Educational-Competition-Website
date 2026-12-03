from django.urls import path

from apps.competition.api.views import (
    CompetitionListView,
    CompetitionDetailView,
    CompetitionCategoryListView,
    CompetitionRegistrationListCreateView,
    CompetitionRegistrationDetailView,
)


urlpatterns = [
    path(
        "",
        CompetitionListView.as_view(),
        name="competition-list",
    ),
    path(
        "categories/",
        CompetitionCategoryListView.as_view(),
        name="competition-category-list",
    ),
    path(
        "registrations/",
        CompetitionRegistrationListCreateView.as_view(),
        name="competition-registration-list-create",
    ),
    path(
        "registrations/<int:pk>/",
        CompetitionRegistrationDetailView.as_view(),
        name="competition-registration-detail",
    ),
    path(
        "<slug:slug>/",
        CompetitionDetailView.as_view(),
        name="competition-detail",
    ),
]