
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.submissions.models import (
    VideoSubmission,
    AIVideoAssessment,
    VideoReviewLog,
)

from apps.submissions.services import (
    VideoSubmissionServiceError,
    create_video_submission,
    submit_video_submission,
    prepare_ai_video_assessment,
    record_ai_video_assessment,
    review_video_submission,
    get_student_video_submissions,
    get_administrator_video_submissions,
    is_submission_administrator,
)

from apps.submissions.video_ai import (
    VideoAIAssessmentError,
    run_video_ai_assessment,
)

from apps.submissions.api.serializers import (
    VideoSubmissionSerializer,
    AdminVideoSubmissionSerializer,
    AIVideoAssessmentSerializer,
    VideoReviewLogSerializer,
    VideoSubmissionCreateSerializer,
    VideoSubmissionReviewSerializer,
    AIVideoAssessmentResultSerializer,
)


class StudentVideoSubmissionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            submissions = get_student_video_submissions(request.user)
            serializer = VideoSubmissionSerializer(
                submissions,
                many=True,
                context={"request": request},
            )
            return Response(serializer.data)

        except VideoSubmissionServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    def post(self, request):
        serializer = VideoSubmissionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        try:
            submission = create_video_submission(
                student_user=request.user,
                competition_id=data["competition_id"],
                title=data["title"],
                description=data.get("description", ""),
                video_file=data.get("video_file"),
                external_video_url=data.get("external_video_url", ""),
                duration_seconds=data.get("duration_seconds", 0),
            )

            output = VideoSubmissionSerializer(
                submission,
                context={"request": request},
            )

            return Response(
                output.data,
                status=status.HTTP_201_CREATED,
            )

        except VideoSubmissionServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class StudentVideoSubmissionDetailView(generics.RetrieveAPIView):
    serializer_class = VideoSubmissionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return VideoSubmission.objects.filter(
            student__user=self.request.user
        ).select_related(
            "student",
            "competition",
            "reviewed_by",
        )


class StudentVideoSubmissionSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, submission_id):
        try:
            submission = submit_video_submission(
                submission_id=submission_id,
                student_user=request.user,
            )

            return Response(
                VideoSubmissionSerializer(submission).data,
                status=status.HTTP_200_OK,
            )

        except VideoSubmissionServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class StudentVideoAssessmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, submission_id):
        try:
            submission = VideoSubmission.objects.get(
                pk=submission_id,
                student__user=request.user,
            )
        except VideoSubmission.DoesNotExist:
            return Response(
                {"detail": "Video submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            assessment = submission.ai_assessment
        except AIVideoAssessment.DoesNotExist:
            return Response(
                {"detail": "AI assessment is not available yet."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            AIVideoAssessmentSerializer(assessment).data
        )


class AdminVideoSubmissionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not is_submission_administrator(request.user):
            return Response(
                {"detail": "Administrator permission required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        submission_status = request.query_params.get("status")

        try:
            submissions = get_administrator_video_submissions(
                user=request.user,
                submission_status=submission_status,
            )

            serializer = AdminVideoSubmissionSerializer(
                submissions,
                many=True,
                context={"request": request},
            )

            return Response(serializer.data)

        except VideoSubmissionServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminPrepareAIVideoAssessmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, submission_id):
        if not is_submission_administrator(request.user):
            return Response(
                {"detail": "Administrator permission required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            assessment = prepare_ai_video_assessment(
                submission_id=submission_id,
            )

            return Response(
                AIVideoAssessmentSerializer(assessment).data,
                status=status.HTTP_200_OK,
            )

        except VideoSubmissionServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminRunAIVideoAssessmentView(APIView):
    """
    Execute the real OpenAI video assessment.

    Only administrators may trigger automated assessment.
    Successful assessments always require human review.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, submission_id):
        if not is_submission_administrator(request.user):
            return Response(
                {"detail": "Administrator permission required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            result = run_video_ai_assessment(
                submission_id=submission_id,
            )

            return Response(
                result,
                status=status.HTTP_200_OK,
            )

        except VideoAIAssessmentError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminRecordAIVideoAssessmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, submission_id):
        if not is_submission_administrator(request.user):
            return Response(
                {"detail": "Administrator permission required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AIVideoAssessmentResultSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            assessment = record_ai_video_assessment(
                submission_id=submission_id,
                **serializer.validated_data,
            )

            return Response(
                AIVideoAssessmentSerializer(assessment).data,
                status=status.HTTP_200_OK,
            )

        except VideoSubmissionServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminReviewVideoSubmissionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, submission_id):
        if not is_submission_administrator(request.user):
            return Response(
                {"detail": "Administrator permission required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = VideoSubmissionReviewSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            submission = review_video_submission(
                submission_id=submission_id,
                reviewer=request.user,
                decision=serializer.validated_data["decision"],
                feedback=serializer.validated_data.get("feedback", ""),
            )

            return Response(
                VideoSubmissionSerializer(submission).data,
                status=status.HTTP_200_OK,
            )

        except VideoSubmissionServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminVideoReviewLogListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, submission_id):
        if not is_submission_administrator(request.user):
            return Response(
                {"detail": "Administrator permission required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not VideoSubmission.objects.filter(
            pk=submission_id
        ).exists():
            return Response(
                {"detail": "Video submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        logs = VideoReviewLog.objects.filter(
            submission_id=submission_id
        ).select_related("reviewer")

        serializer = VideoReviewLogSerializer(
            logs,
            many=True,
        )

        return Response(serializer.data)
