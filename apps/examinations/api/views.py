
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError

from apps.examinations.models import (
    Examination,
    ExaminationAttempt,
    AttemptQuestion,
)

from apps.examinations.api.serializers import (
    ExaminationSerializer,
    ExaminationAttemptSerializer,
    StudentAnswerSerializer,
)

from apps.examinations.services import (
    create_examination_attempt,
    save_student_answer,
    submit_examination_attempt,
)


class AvailableExaminationListView(generics.ListAPIView):
    serializer_class = ExaminationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Examination.objects.filter(
            is_published=True,
            competition_category__is_active=True,
            competition_category__competition__is_published=True,
        ).select_related(
            "competition_category",
            "competition_category__competition",
        )


class StartExaminationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, examination_id):
        try:
            attempt = create_examination_attempt(
                examination_id=examination_id,
                user=request.user,
            )
        except ValueError as error:
            raise ValidationError(str(error))

        serializer = ExaminationAttemptSerializer(
            attempt,
            context={"request": request},
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )

class ExaminationAttemptListView(generics.ListAPIView):
    serializer_class = ExaminationAttemptSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ExaminationAttempt.objects.filter(
            student__user=self.request.user
        ).select_related(
            "examination",
            "student",
            "examination__competition_category",
        ).prefetch_related(
            "attempt_questions__question__options",
            "attempt_questions__student_answer",
        ).order_by("-started_at")

class ExaminationAttemptDetailView(generics.RetrieveAPIView):
    serializer_class = ExaminationAttemptSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ExaminationAttempt.objects.filter(
            student__user=self.request.user
        ).select_related(
            "examination",
            "student",
            "examination__competition_category",
        ).prefetch_related(
            "attempt_questions__question__options",
            "attempt_questions__student_answer",
        )


class SaveExaminationAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = StudentAnswerSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        attempt_question = serializer.validated_data[
            "attempt_question"
        ]

        selected_option = serializer.validated_data.get(
            "selected_option"
        )

        try:
            answer = save_student_answer(
                attempt_question_id=attempt_question.id,
                selected_option_id=(
                    selected_option.id
                    if selected_option else None
                ),
                user=request.user,
            )
        except ValueError as error:
            raise ValidationError(str(error))

        return Response(
            StudentAnswerSerializer(answer).data,
            status=status.HTTP_200_OK,
        )


class SubmitExaminationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, attempt_id):
        attempt = ExaminationAttempt.objects.filter(
            id=attempt_id,
            student__user=request.user,
        ).first()

        if attempt is None:
            raise ValidationError(
                "Examination attempt not found."
            )

        try:
            attempt = submit_examination_attempt(
                attempt_id=attempt.id,
                auto=False,
            )
        except ValueError as error:
            raise ValidationError(str(error))

        return Response(
            ExaminationAttemptSerializer(
                attempt,
                context={"request": request},
            ).data,
            status=status.HTTP_200_OK,
        )
