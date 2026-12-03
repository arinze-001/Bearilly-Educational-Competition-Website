from rest_framework.permissions import BasePermission


class IsAccountOwner(BasePermission):
    """
    Allows authenticated users to access only their own account.
    """

    def has_object_permission(self, request, view, obj):
        return (
            request.user
            and request.user.is_authenticated
            and obj.pk == request.user.pk
        )


class IsAccountAdministrator(BasePermission):
    """
    Allows staff, superusers, and ADMIN-role users.
    """

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and (
                user.is_staff
                or user.is_superuser
                or getattr(user, "role", None) == "ADMIN"
            )
        )