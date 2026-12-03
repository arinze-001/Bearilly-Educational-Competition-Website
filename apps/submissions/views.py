from django.db import transaction
from django.utils import timezone

from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.submissions.models import (
    VideoSubmission,
    VideoReviewLog,
)
from apps.submissions.serializers import VideoSubmissionSerializer


class IsSubmissionAdministrator(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (
                user.is_staff
                or user.is_superuser
                or getattr(user, "role", None) in ("ADMIN", "JUDGE", "STAFF")
            )
        )


class VideoSubmissionListCreateView(generics.ListCreateAPIView):
    serializer_class = VideoSubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        user = self.request.user

        queryset = VideoSubmission.objects.select_related(
            "student",
            "student__user",
            "competition",
            "reviewed_by",
        ).prefetch_related(
            "review_logs",
        )

        if user.is_staff or user.is_superuser or getattr(user, "role", None) in (
            "ADMIN", "JUDGE", "STAFF"
        ):
            return queryset.order_by("-created_at")

        if getattr(user, "role", None) != "STUDENT":
            return queryset.none()

        return queryset.filter(
            student__user=user
        ).order_by("-created_at")

    def perform_create(self, serializer):
        user = self.request.user

        if getattr(user, "role", None) != "STUDENT":
            raise ValidationError(
                "Only student accounts can create video submissions."
            )

        try:
            student = user.student_profile
        except Exception:
            raise ValidationError(
                "A student profile is required before submitting a video."
            )

        competition = serializer.validated_data.get("competition")

        if not competition or not competition.is_active:
            raise ValidationError(
                "The selected competition is unavailable."
            )

        video_file = serializer.validated_data.get("video_file")

        file_size = video_file.size if video_file else 0

        serializer.save(
            student=student,
            status=VideoSubmission.Status.DRAFT,
            file_size_bytes=file_size,
        )


class VideoSubmissionDetailView(generics.RetrieveAPIView):
    serializer_class = VideoSubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        queryset = VideoSubmission.objects.select_related(
            "student",
            "student__user",
            "competition",
            "reviewed_by",
        ).prefetch_related(
            "review_logs",
        )

        if user.is_staff or user.is_superuser or getattr(user, "role", None) in (
            "ADMIN", "JUDGE", "STAFF"
        ):
            return queryset

        if getattr(user, "role", None) == "STUDENT":
            return queryset.filter(student__user=user)

        return queryset.none()


class VideoSubmissionSubmitView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, submission_id):
        user = request.user

        if getattr(user, "role", None) != "STUDENT":
            return Response(
                {"detail": "Only students can submit videos."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            submission = VideoSubmission.objects.select_for_update().get(
                pk=submission_id,
                student__user=user,
            )
        except VideoSubmission.DoesNotExist:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if submission.status not in (
            VideoSubmission.Status.DRAFT,
            VideoSubmission.Status.RESUBMISSION_REQUIRED,
        ):
            return Response(
                {"detail": "This submission cannot be submitted in its current status."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not submission.video_file and not submission.external_video_url:
            return Response(
                {"detail": "A video file or external video URL is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        previous_status = submission.status

        submission.status = VideoSubmission.Status.SUBMITTED
        submission.submitted_at = timezone.now()
        submission.save(
            update_fields=["status", "submitted_at", "updated_at"]
        )

        VideoReviewLog.objects.create(
            submission=submission,
            reviewer=None,
            previous_status=previous_status,
            new_status=submission.status,
            feedback="Submission sent for assessment.",
        )

        return Response(
            VideoSubmissionSerializer(submission).data,
            status=status.HTTP_200_OK,
        )


class AdminVideoSubmissionListView(generics.ListAPIView):
    serializer_class = VideoSubmissionSerializer
    permission_classes = [IsSubmissionAdministrator]

    def get_queryset(self):
        queryset = VideoSubmission.objects.select_related(
            "student",
            "student__user",
            "competition",
            "reviewed_by",
        ).prefetch_related(
            "review_logs",
        )

        submission_status = self.request.query_params.get("status")

        if submission_status:
            valid_statuses = VideoSubmission.Status.values

            if submission_status not in valid_statuses:
                raise ValidationError(
                    {"status": "Invalid submission status."}
                )

            queryset = queryset.filter(status=submission_status)

        return queryset.order_by("-created_at")


class AdminVideoSubmissionReviewView(APIView):
    permission_classes = [IsSubmissionAdministrator]

    @transaction.atomic
    def post(self, request, submission_id):
        try:
            submission = VideoSubmission.objects.select_for_update().get(
                pk=submission_id
            )
        except VideoSubmission.DoesNotExist:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        decision = str(request.data.get("decision", "")).upper()
        feedback = request.data.get("feedback", "")

        allowed_decisions = (
            VideoSubmission.Status.APPROVED,
            VideoSubmission.Status.REJECTED,
            VideoSubmission.Status.RESUBMISSION_REQUIRED,
            VideoSubmission.Status.UNDER_REVIEW,
        )

        if decision not in allowed_decisions:
            return Response(
                {"detail": "Invalid review decision."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        previous_status = submission.status

        submission.status = decision
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.reviewer_feedback = feedback

        submission.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "reviewer_feedback",
                "updated_at",
            ]
        )

        VideoReviewLog.objects.create(
            submission=submission,
            reviewer=request.user,
            previous_status=previous_status,
            new_status=decision,
            feedback=feedback,
        )

        return Response(
            VideoSubmissionSerializer(submission).data,
            status=status.HTTP_200_OK,
        )