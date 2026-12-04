
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.students.models import GuardianStudentLink
from apps.students.api.guardian_serializers import (
    GuardianLinkedStudentSerializer,
    GuardianStudentLinkAdminSerializer,
)
from apps.students.api.guardian_permissions import (
    IsGuardianRole,
    IsGuardianAdministrator,
)


class GuardianLinkedStudentsView(generics.ListAPIView):
    """
    Return only active student relationships belonging
    to the authenticated guardian.
    """

    serializer_class = GuardianLinkedStudentSerializer
    permission_classes = [IsAuthenticated, IsGuardianRole]

    def get_queryset(self):
        return (
            GuardianStudentLink.objects
            .filter(
                guardian=self.request.user,
                is_active=True,
            )
            .select_related(
                "guardian",
                "student",
                "student__user",
                "guardian_contact",
            )
            .order_by("-created_at")
        )


class GuardianLinkedStudentDetailView(generics.RetrieveAPIView):
    """
    Allow a guardian to view one linked student's information.
    The student must have an active link to the guardian.
    """

    serializer_class = GuardianLinkedStudentSerializer
    permission_classes = [IsAuthenticated, IsGuardianRole]
    lookup_field = "student_id"

    def get_queryset(self):
        return (
            GuardianStudentLink.objects
            .filter(
                guardian=self.request.user,
                is_active=True,
            )
            .select_related(
                "guardian",
                "student",
                "student__user",
                "guardian_contact",
            )
        )


class GuardianStudentLinkAdminListCreateView(
    generics.ListCreateAPIView
):
    """
    Allow administrators to list existing guardian links
    and create new authorized relationships.
    """

    serializer_class = GuardianStudentLinkAdminSerializer
    permission_classes = [
        IsAuthenticated,
        IsGuardianAdministrator,
    ]

    def get_queryset(self):
        return (
            GuardianStudentLink.objects
            .select_related(
                "guardian",
                "student",
                "student__user",
                "guardian_contact",
                "linked_by",
            )
            .order_by("-created_at")
        )


class GuardianStudentLinkAdminDetailView(
    generics.RetrieveUpdateAPIView
):
    """
    Allow administrators to inspect and update guardian links.
    Administrators can deactivate or reactivate a relationship.
    """

    serializer_class = GuardianStudentLinkAdminSerializer
    permission_classes = [
        IsAuthenticated,
        IsGuardianAdministrator,
    ]

    def get_queryset(self):
        return (
            GuardianStudentLink.objects
            .select_related(
                "guardian",
                "student",
                "student__user",
                "guardian_contact",
                "linked_by",
            )
        )
