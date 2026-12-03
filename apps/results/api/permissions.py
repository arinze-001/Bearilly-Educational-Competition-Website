
from rest_framework.permissions import BasePermission


class IsResultsAdministrator(BasePermission):
    """Allow only authorized administrators to access result administration."""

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


class IsResultOwnerOrAdministrator(BasePermission):
    """Allow students to access their own results and administrators all results."""

    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) == "ADMIN"
        ):
            return True

        if getattr(user, "role", None) != "STUDENT":
            return False

        student = getattr(obj, "student", None)

        return getattr(student, "user_id", None) == user.id
