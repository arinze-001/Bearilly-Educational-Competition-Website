
from rest_framework.permissions import BasePermission


def is_results_administrator(user):
    """Require both the ADMIN role and Django staff status."""
    return (
        user
        and user.is_authenticated
        and user.is_staff
        and getattr(user, "role", None) == "ADMIN"
    )


class IsResultsAdministrator(BasePermission):
    """Allow only authorized results administrators."""

    def has_permission(self, request, view):
        return is_results_administrator(request.user)


class IsResultOwnerOrAdministrator(BasePermission):
    """Allow students to access their own results and administrators all results."""

    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if is_results_administrator(user):
            return True

        if getattr(user, "role", None) != "STUDENT":
            return False

        student = getattr(obj, "student", None)

        return getattr(student, "user_id", None) == user.id
