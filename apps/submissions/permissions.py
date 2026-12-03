from rest_framework.permissions import BasePermission


class IsSubmissionStudent(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "role", None) == "STUDENT"
        )


class IsSubmissionAdministrator(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (
                user.is_staff
                or user.is_superuser
                or getattr(user, "role", None) in (
                    "ADMIN", "JUDGE", "STAFF"
                )
            )
        )


class IsSubmissionOwnerOrAdministrator(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) in ("ADMIN", "JUDGE", "STAFF")
        ):
            return True

        return (
            getattr(user, "role", None) == "STUDENT"
            and getattr(obj.student, "user_id", None) == user.id
        )