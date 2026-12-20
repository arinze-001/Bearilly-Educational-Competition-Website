
from django.db.models import Prefetch

from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.competition.models import (
    Competition,
    CompetitionCategory,
    CompetitionRegistration,
    Subject,
)

from apps.competition.api.serializers import (
    CompetitionSerializer,
    CompetitionCategorySerializer,
    CompetitionRegistrationSerializer,
)


ACTIVE_SUBJECTS = Prefetch(
    "available_subjects",
    queryset=Subject.objects.filter(
        is_active=True
    ).order_by("name"),
)


COMPETITION_CATEGORIES = Prefetch(
    "categories",
    queryset=CompetitionCategory.objects.filter(
        is_active=True
    ).prefetch_related(ACTIVE_SUBJECTS),
)


class CompetitionListView(generics.ListAPIView):
    serializer_class = CompetitionSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return (
            Competition.objects.filter(
                is_published=True,
            )
            .exclude(
                status__in=[
                    Competition.Status.DRAFT,
                    Competition.Status.CANCELLED,
                ]
            )
            .prefetch_related(COMPETITION_CATEGORIES)
            .order_by("-created_at")
        )


class CompetitionDetailView(generics.RetrieveAPIView):
    serializer_class = CompetitionSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"

    def get_queryset(self):
        return Competition.objects.filter(
            is_published=True,
        ).prefetch_related(
            COMPETITION_CATEGORIES
        )


class CompetitionCategoryListView(generics.ListAPIView):
    serializer_class = CompetitionCategorySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return CompetitionCategory.objects.filter(
            competition__is_published=True,
            is_active=True,
        ).select_related(
            "competition"
        ).prefetch_related(
            ACTIVE_SUBJECTS
        )


class CompetitionRegistrationListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = CompetitionRegistrationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CompetitionRegistration.objects.filter(
            student__user=self.request.user
        ).select_related(
            "competition",
            "category",
            "student",
        ).order_by("-registered_at")


class CompetitionRegistrationDetailView(
    generics.RetrieveAPIView
):
    serializer_class = CompetitionRegistrationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CompetitionRegistration.objects.filter(
            student__user=self.request.user
        ).select_related(
            "competition",
            "category",
            "student",
        )
