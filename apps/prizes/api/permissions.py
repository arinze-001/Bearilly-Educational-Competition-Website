
from rest_framework.permissions import BasePermission


class IsPrizeStudent(BasePermission):
    """Allow only authenticated student accounts."""

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and getattr(user, "role", None) == "STUDENT"
        )


class IsPrizeAdministrator(BasePermission):
    """Allow authorized administrators to manage prize redemptions."""

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and (
                user.is_staff
                or user.is_superuser
                or getattr(user, "role", None) == "ADMIN"
            )
        )
