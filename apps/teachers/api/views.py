
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.teachers.models import (
    TeacherProfile,
    TeacherCompetitionAssignment,
    TeacherExaminationAssignment,
    TeacherQuestionSubmission,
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
    TeacherQuestionSubmissionSerializer,
)

from apps.examinations.models import Question, AnswerOption

User = get_user_model()


def is_administrator(user):
    return (
        user.is_authenticated
        and (
            user.role == "ADMIN"
            or user.is_staff
            or user.is_superuser
        )
    )


class TeacherListCreateView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherAdministrator]

    def get(self, request):
        teachers = TeacherProfile.objects.select_related(
            "user"
        ).order_by("-created_at")

        return Response(
            TeacherProfileSerializer(teachers, many=True).data
        )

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
    permission_classes = [IsAuthenticated, IsTeacherAdministrator]

    def get_object(self, pk):
        return get_object_or_404(
            TeacherProfile.objects.select_related("user"),
            pk=pk,
        )

    def get(self, request, pk):
        return Response(
            TeacherProfileSerializer(self.get_object(pk)).data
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

        return Response(TeacherProfileSerializer(teacher).data)


class TeacherOwnProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = TeacherProfileSerializer
    permission_classes = [IsAuthenticated, IsTeacherRole]

    def get_object(self):
        return get_object_or_404(
            TeacherProfile.objects.select_related("user"),
            user=self.request.user,
            is_active=True,
        )


class TeacherCompetitionAssignmentListView(APIView):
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

        elif is_administrator(request.user):
            assignments = TeacherCompetitionAssignment.objects.all().select_related(
                "teacher__user",
                "category__competition",
            )

        else:
            return Response(
                {"detail": "You do not have permission."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            TeacherCompetitionAssignmentSerializer(
                assignments,
                many=True,
            ).data
        )

    def post(self, request):
        if not is_administrator(request.user):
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
            raise ValidationError("Cannot assign an inactive teacher.")

        try:
            assignment = serializer.save()
        except IntegrityError:
            raise ValidationError(
                "This teacher is already assigned to this category."
            )

        return Response(
            TeacherCompetitionAssignmentSerializer(assignment).data,
            status=status.HTTP_201_CREATED,
        )


class TeacherExaminationAssignmentListView(APIView):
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
                "examination__subject",
            )

        elif is_administrator(request.user):
            assignments = TeacherExaminationAssignment.objects.all().select_related(
                "teacher__user",
                "examination",
                "examination__subject",
            )

        else:
            return Response(
                {"detail": "You do not have permission."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            TeacherExaminationAssignmentSerializer(
                assignments,
                many=True,
            ).data
        )

    def post(self, request):
        if not is_administrator(request.user):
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
            raise ValidationError("Cannot assign an inactive teacher.")

        try:
            assignment = serializer.save()
        except IntegrityError:
            raise ValidationError(
                "This teacher is already assigned to this examination."
            )

        return Response(
            TeacherExaminationAssignmentSerializer(assignment).data,
            status=status.HTTP_201_CREATED,
        )


class TeacherQuestionSubmissionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role == "TEACHER":
            teacher = get_object_or_404(
                TeacherProfile,
                user=request.user,
                is_active=True,
            )

            submissions = TeacherQuestionSubmission.objects.filter(
                teacher=teacher
            )

        elif is_administrator(request.user):
            submissions = TeacherQuestionSubmission.objects.all()

        else:
            return Response(
                {"detail": "You do not have permission."},
                status=status.HTTP_403_FORBIDDEN,
            )

        submissions = submissions.select_related(
            "teacher__user",
            "examination__competition_category",
            "examination__subject",
            "approved_question",
        ).prefetch_related("options")

        return Response(
            TeacherQuestionSubmissionSerializer(
                submissions,
                many=True,
            ).data
        )

    def post(self, request):
        if request.user.role != "TEACHER":
            return Response(
                {"detail": "Only teachers can submit questions."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = TeacherQuestionSubmissionSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        submission = serializer.save()

        return Response(
            TeacherQuestionSubmissionSerializer(submission).data,
            status=status.HTTP_201_CREATED,
        )


class TeacherQuestionSubmissionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_submission(self, request, pk):
        queryset = TeacherQuestionSubmission.objects.select_related(
            "teacher__user",
            "examination",
            "examination__subject",
            "approved_question",
        ).prefetch_related("options")

        if request.user.role == "TEACHER":
            return get_object_or_404(
                queryset,
                pk=pk,
                teacher__user=request.user,
            )

        if is_administrator(request.user):
            return get_object_or_404(queryset, pk=pk)

        return None

    def get(self, request, pk):
        submission = self.get_submission(request, pk)

        if submission is None:
            return Response(
                {"detail": "You do not have permission."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            TeacherQuestionSubmissionSerializer(submission).data
        )

    def patch(self, request, pk):
        if request.user.role != "TEACHER":
            return Response(
                {"detail": "Only teachers can edit their submissions."},
                status=status.HTTP_403_FORBIDDEN,
            )

        submission = self.get_submission(request, pk)

        if submission is None:
            return Response(
                {"detail": "You do not have permission."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = TeacherQuestionSubmissionSerializer(
            submission,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        submission = serializer.save()

        return Response(
            TeacherQuestionSubmissionSerializer(submission).data
        )


class TeacherQuestionSubmissionSubmitView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherRole]

    def post(self, request, pk):
        teacher = get_object_or_404(
            TeacherProfile,
            user=request.user,
            is_active=True,
            user__is_active=True,
        )

        submission = get_object_or_404(
            TeacherQuestionSubmission.objects.select_related(
                "examination__competition_category",
                "examination__subject",
            ).prefetch_related("options"),
            pk=pk,
            teacher=teacher,
        )

        if submission.status not in (
            TeacherQuestionSubmission.Status.DRAFT,
            TeacherQuestionSubmission.Status.REJECTED,
        ):
            raise ValidationError(
                "Only draft or rejected submissions can be submitted."
            )

        has_examination_assignment = (
            TeacherExaminationAssignment.objects.filter(
                teacher=teacher,
                examination=submission.examination,
            ).exists()
        )

        has_category_assignment = (
            TeacherCompetitionAssignment.objects.filter(
                teacher=teacher,
                category=submission.examination.competition_category,
            ).exists()
        )

        if not (
            has_examination_assignment or has_category_assignment
        ):
            raise ValidationError(
                "You are no longer assigned to this examination "
                "or its competition category."
            )

        options = list(submission.options.all())

        if not 2 <= len(options) <= 5:
            raise ValidationError(
                "A question must have between 2 and 5 answer options."
            )

        if sum(1 for option in options if option.is_correct) != 1:
            raise ValidationError(
                "Exactly one answer option must be marked correct."
            )

        submission.status = (
            TeacherQuestionSubmission.Status.PENDING_REVIEW
        )
        submission.review_feedback = ""
        submission.reviewed_by = None
        submission.reviewed_at = None
        submission.save()

        return Response(
            TeacherQuestionSubmissionSerializer(submission).data
        )


class AdminQuestionSubmissionReviewView(APIView):
    permission_classes = [IsAuthenticated, IsTeacherAdministrator]

    @transaction.atomic
    def post(self, request, pk):
        submission = get_object_or_404(
            TeacherQuestionSubmission.objects.select_for_update().select_related(
                "examination__competition_category",
                "examination__subject",
                "teacher",
            ).prefetch_related("options"),
            pk=pk,
        )

        if submission.status != (
            TeacherQuestionSubmission.Status.PENDING_REVIEW
        ):
            raise ValidationError(
                "Only pending question submissions can be reviewed."
            )

        decision = str(request.data.get("decision", "")).upper()
        feedback = str(request.data.get("feedback", "")).strip()

        if decision not in ("APPROVE", "REJECT"):
            raise ValidationError({
                "decision": "Choose APPROVE or REJECT."
            })

        if decision == "REJECT" and not feedback:
            raise ValidationError({
                "feedback": "Feedback is required when rejecting a question."
            })

        if decision == "APPROVE":
            examination = submission.examination

            options = list(submission.options.all())

            if not 2 <= len(options) <= 5:
                raise ValidationError(
                    "The submission must contain between 2 and 5 options."
                )

            if sum(1 for option in options if option.is_correct) != 1:
                raise ValidationError(
                    "The submission must have exactly one correct answer."
                )

            official_question = Question.objects.create(
                category=examination.competition_category,
                subject=examination.subject,
                question_text=submission.question_text,
                explanation=submission.explanation,
                difficulty=submission.difficulty,
                marks=submission.marks,
                is_active=True,
            )

            for option in options:
                AnswerOption.objects.create(
                    question=official_question,
                    option_label=option.option_label,
                    option_text=option.option_text,
                    is_correct=option.is_correct,
                )

            submission.approved_question = official_question
            submission.status = TeacherQuestionSubmission.Status.APPROVED
            submission.review_feedback = feedback

        else:
            submission.status = TeacherQuestionSubmission.Status.REJECTED
            submission.review_feedback = feedback

        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.save()

        return Response(
            TeacherQuestionSubmissionSerializer(submission).data
        )
