
from django.db.models.deletion import ProtectedError

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsAccountAdministrator
from apps.examinations.models import (
    Examination,
    Question,
    AnswerOption,
    ExaminationAttempt,
)
from apps.examinations.api.admin_serializers import (
    AdminExaminationSerializer,
    AdminQuestionSerializer,
    AdminAnswerOptionSerializer,
    AdminExaminationAttemptSerializer,
)


class AdminExaminationListCreateView(generics.ListCreateAPIView):
    serializer_class = AdminExaminationSerializer
    permission_classes = [IsAuthenticated, IsAccountAdministrator]

    def get_queryset(self):
        queryset = Examination.objects.select_related(
            "competition_category",
            "competition_category__competition",
        ).order_by("-created_at")

        category_id = self.request.query_params.get(
            "competition_category"
        )
        published = self.request.query_params.get("is_published")
        competition_id = self.request.query_params.get("competition")

        if category_id:
            queryset = queryset.filter(
                competition_category_id=category_id
            )

        if published in ("true", "false"):
            queryset = queryset.filter(
                is_published=(published == "true")
            )

        if competition_id:
            queryset = queryset.filter(
                competition_category__competition_id=competition_id
            )

        return queryset


class AdminExaminationDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = AdminExaminationSerializer
    permission_classes = [IsAuthenticated, IsAccountAdministrator]

    def get_queryset(self):
        return Examination.objects.select_related(
            "competition_category",
            "competition_category__competition",
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "This examination has student attempts and "
                        "cannot be deleted. Unpublish it instead."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminQuestionListCreateView(generics.ListCreateAPIView):
    serializer_class = AdminQuestionSerializer
    permission_classes = [IsAuthenticated, IsAccountAdministrator]

    def get_queryset(self):
        queryset = Question.objects.select_related(
            "category"
        ).prefetch_related("options").order_by("-created_at")

        category_id = self.request.query_params.get("category")
        active = self.request.query_params.get("is_active")
        difficulty = self.request.query_params.get("difficulty")

        if category_id:
            queryset = queryset.filter(category_id=category_id)

        if active in ("true", "false"):
            queryset = queryset.filter(
                is_active=(active == "true")
            )

        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)

        return queryset


class AdminQuestionDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = AdminQuestionSerializer
    permission_classes = [IsAuthenticated, IsAccountAdministrator]

    def get_queryset(self):
        return Question.objects.select_related(
            "category"
        ).prefetch_related("options")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()

        if instance.attempt_questions.exists():
            protected_fields = {
                "category",
                "question_text",
                "explanation",
                "difficulty",
                "marks",
            }

            changed_fields = protected_fields.intersection(
                request.data.keys()
            )

            if changed_fields:
                return Response(
                    {
                        "detail": (
                            "This question has already been used in "
                            "an examination attempt. Its content, "
                            "category, difficulty and marks cannot "
                            "be changed."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "This question has already been used in an "
                        "examination and cannot be deleted. You can "
                        "deactivate it instead."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminAnswerOptionListCreateView(
    generics.ListCreateAPIView
):
    serializer_class = AdminAnswerOptionSerializer
    permission_classes = [IsAuthenticated, IsAccountAdministrator]

    def get_queryset(self):
        queryset = AnswerOption.objects.select_related(
            "question"
        ).order_by("question_id", "option_label")

        question_id = self.request.query_params.get("question")

        if question_id:
            queryset = queryset.filter(question_id=question_id)

        return queryset


class AdminAnswerOptionDetailView(
    generics.RetrieveUpdateDestroyAPIView
):
    serializer_class = AdminAnswerOptionSerializer
    permission_classes = [IsAuthenticated, IsAccountAdministrator]
    queryset = AnswerOption.objects.select_related("question").all()

    def update(self, request, *args, **kwargs):
        instance = self.get_object()

        if instance.question.attempt_questions.exists():
            return Response(
                {
                    "detail": (
                        "Answer options cannot be edited after their "
                        "question has been used in an examination."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        if instance.question.attempt_questions.exists():
            return Response(
                {
                    "detail": (
                        "Answer options cannot be deleted after their "
                        "question has been used in an examination."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {
                    "detail": (
                        "This answer option is already used by a "
                        "student answer and cannot be deleted."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminExaminationAttemptListView(generics.ListAPIView):
    serializer_class = AdminExaminationAttemptSerializer
    permission_classes = [IsAuthenticated, IsAccountAdministrator]

    def get_queryset(self):
        queryset = ExaminationAttempt.objects.select_related(
            "examination",
            "student",
            "student__user",
            "examination__competition_category",
        ).order_by("-started_at")

        examination_id = self.request.query_params.get("examination")
        category_id = self.request.query_params.get("category")
        attempt_status = self.request.query_params.get("status")
        registration_number = self.request.query_params.get(
            "registration_number"
        )

        if examination_id:
            queryset = queryset.filter(
                examination_id=examination_id
            )

        if category_id:
            queryset = queryset.filter(
                examination__competition_category_id=category_id
            )

        if attempt_status:
            queryset = queryset.filter(status=attempt_status)

        if registration_number:
            queryset = queryset.filter(
                student__registration_number__icontains=registration_number
            )

        return queryset
