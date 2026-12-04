
from rest_framework.permissions import BasePermission


class IsTeacherRole(BasePermission):
    """
    Allows access only to authenticated teacher accounts.
    """

    message = "Only teacher accounts can access this resource."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == "TEACHER"
        )


class IsTeacherOrAdministrator(BasePermission):
    """
    Allows teachers and administrators.
    """

    message = "Teacher or administrator access is required."

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        return (
            user.role == "TEACHER"
            or user.role == "ADMIN"
            or user.is_staff
            or user.is_superuser
        )


class IsTeacherAdministrator(BasePermission):
    """
    Allows administrators to manage teacher accounts and assignments.
    """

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
