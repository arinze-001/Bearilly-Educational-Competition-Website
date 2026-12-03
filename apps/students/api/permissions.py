from rest_framework.permissions import BasePermission


class IsStudentRole(BasePermission):
    """Allow only authenticated student accounts."""

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role == "STUDENT"
        )


class IsStudentOrAdmin(BasePermission):
    """Allow authenticated students and administrators."""

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role in ("STUDENT", "ADMIN")
        )


class IsAdminUserRole(BasePermission):
    """Allow only administrators."""

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and user.role == "ADMIN"
        )


class IsStudentOwnerOrAdmin(BasePermission):
    """Restrict access to the record owner or an administrator."""

    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if user.role == "ADMIN":
            return True

        if user.role != "STUDENT":
            return False

        student = getattr(obj, "student", obj)

        return getattr(student, "user_id", None) == user.id