
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.teachers.models import (
    TeacherProfile,
    TeacherCompetitionAssignment,
    TeacherExaminationAssignment,
)

from apps.teachers.api.permissions import (
    IsTeacherRole,
    IsTeacherAdministrator,
)

from apps.teachers.api.serializers import (
    TeacherProfileSerializer,
    TeacherCreateSerializer,
    TeacherCompetitionAssignmentSerializer,
    TeacherExaminationAssignmentSerializer,
)

User = get_user_model()


class TeacherListCreateView(APIView):
    """
    Administrators can list and create teacher accounts.
    """

    permission_classes = [IsAuthenticated, IsTeacherAdministrator]

    def get(self, request):
        teachers = TeacherProfile.objects.select_related(
            "user"
        ).order_by("-created_at")

        serializer = TeacherProfileSerializer(
            teachers,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):
        serializer = TeacherCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            teacher = serializer.save()
        except IntegrityError:
            raise ValidationError(
                "The teacher account could not be created because "
                "a username, email, or employee number already exists."
            )

        return Response(
            TeacherProfileSerializer(teacher).data,
            status=status.HTTP_201_CREATED,
        )


class TeacherDetailView(APIView):
    """
    Administrators can retrieve, update, or deactivate a teacher.
    """

    permission_classes = [IsAuthenticated, IsTeacherAdministrator]

    def get_object(self, pk):
        return get_object_or_404(
            TeacherProfile.objects.select_related("user"),
            pk=pk,
        )

    def get(self, request, pk):
        teacher = self.get_object(pk)

        return Response(
            TeacherProfileSerializer(teacher).data
        )

    @transaction.atomic
    def patch(self, request, pk):
        teacher = self.get_object(pk)

        profile_fields = {
            "date_of_birth",
            "qualification",
            "specialization",
            "school_name",
            "address",
            "bio",
            "date_employed",
            "is_active",
        }

        profile_data = {
            key: value
            for key, value in request.data.items()
            if key in profile_fields
        }

        user_fields = {
            "first_name",
            "last_name",
            "email",
            "phone_number",
        }

        user_data = {
            key: value
            for key, value in request.data.items()
            if key in user_fields
        }

        if "email" in user_data:
            if User.objects.filter(
                email__iexact=user_data["email"]
            ).exclude(pk=teacher.user_id).exists():
                raise ValidationError({
                    "email": "This email address is already registered."
                })

        if user_data:
            for field, value in user_data.items():
                setattr(teacher.user, field, value)

            teacher.user.save()

        if profile_data:
            serializer = TeacherProfileSerializer(
                teacher,
                data=profile_data,
                partial=True,
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()

        if "is_active" in profile_data:
            teacher.user.is_active = profile_data["is_active"]
            teacher.user.save(update_fields=["is_active"])

        teacher.refresh_from_db()

        return Response(
            TeacherProfileSerializer(teacher).data
        )


class TeacherOwnProfileView(generics.RetrieveUpdateAPIView):
    """
    Teachers can view and update their own profile.
    """

    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAuthenticated, IsTeacherRole]

    def get_object(self):
        return get_object_or_404(
            TeacherProfile.objects.select_related("user"),
            user=self.request.user,
            is_active=True,
        )


class TeacherCompetitionAssignmentListView(APIView):
    """
    Administrators manage assignments.
    Teachers can only view their own assignments.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == "TEACHER":
            teacher = get_object_or_404(
                TeacherProfile,
                user=request.user,
                is_active=True,
            )

            assignments = TeacherCompetitionAssignment.objects.filter(
                teacher=teacher
            ).select_related(
                "teacher__user",
                "category__competition",
            )

        elif (
            request.user.role == "ADMIN"
            or request.user.is_staff
            or request.user.is_superuser
        ):
            assignments = TeacherCompetitionAssignment.objects.all().select_related(
                "teacher__user",
                "category__competition",
            )

        else:
            return Response(
                {"detail": "You do not have permission."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = TeacherCompetitionAssignmentSerializer(
            assignments,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):
        if not (
            request.user.role == "ADMIN"
            or request.user.is_staff
            or request.user.is_superuser
        ):
            return Response(
                {"detail": "Administrator access is required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = TeacherCompetitionAssignmentSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        teacher = serializer.validated_data["teacher"]

        if not teacher.is_active or not teacher.user.is_active:
            raise ValidationError(
                "Cannot assign an inactive teacher."
            )

        try:
            assignment = serializer.save()
        except IntegrityError:
            raise ValidationError(
                "This teacher is already assigned to this category."
            )

        return Response(
            TeacherCompetitionAssignmentSerializer(
                assignment
            ).data,
            status=status.HTTP_201_CREATED,
        )


class TeacherExaminationAssignmentListView(APIView):
    """
    Administrators manage examination assignments.
    Teachers can only view their own assignments.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == "TEACHER":
            teacher = get_object_or_404(
                TeacherProfile,
                user=request.user,
                is_active=True,
            )

            assignments = TeacherExaminationAssignment.objects.filter(
                teacher=teacher
            ).select_related(
                "teacher__user",
                "examination",
            )

        elif (
            request.user.role == "ADMIN"
            or request.user.is_staff
            or request.user.is_superuser
        ):
            assignments = TeacherExaminationAssignment.objects.all().select_related(
                "teacher__user",
                "examination",
            )

        else:
            return Response(
                {"detail": "You do not have permission."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = TeacherExaminationAssignmentSerializer(
            assignments,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):
        if not (
            request.user.role == "ADMIN"
            or request.user.is_staff
            or request.user.is_superuser
        ):
            return Response(
                {"detail": "Administrator access is required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = TeacherExaminationAssignmentSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        teacher = serializer.validated_data["teacher"]

        if not teacher.is_active or not teacher.user.is_active:
            raise ValidationError(
                "Cannot assign an inactive teacher."
            )

        try:
            assignment = serializer.save()
        except IntegrityError:
            raise ValidationError(
                "This teacher is already assigned to this examination."
            )

        return Response(
            TeacherExaminationAssignmentSerializer(
                assignment
            ).data,
            status=status.HTTP_201_CREATED,
        )
