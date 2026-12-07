
from rest_framework.permissions import BasePermission


class IsBearillyAdmin(BasePermission):
    """
    Allow access only to BEARILLY administrators
    and Django superusers.
    """

    message = "Only authorized BEARILLY administrators can access this resource."

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        return (
            user.is_superuser
            or user.role == "ADMIN"
        )
