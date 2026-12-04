
from rest_framework.permissions import BasePermission


class IsGuardianRole(BasePermission):
    """Allow authenticated guardian accounts only."""

    message = "Only guardian accounts can access this resource."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role == "GUARDIAN"
            and user.is_active
        )


class IsGuardianAdministrator(BasePermission):
    """Allow administrators to manage guardian account relationships."""

    message = "Administrator access is required."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and (
                user.role == "ADMIN"
                or user.is_staff
                or user.is_superuser
            )
        )
