
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finale.models import (
    Finalist,
    JudgingCriterion,
    JudgeAssignment,
    JudgingScore,
    FinalRanking,
    Winner,
    Certificate,
)

from apps.finale.services import (
    FinaleServiceError,
    is_finale_administrator,
    qualify_finalist,
    confirm_finalist,
    assign_judge,
    submit_judging_score,
    calculate_competition_rankings,
    declare_winner,
    issue_certificate,
)

from apps.finale.api.serializers import (
    FinalistSerializer,
    JudgingCriterionSerializer,
    JudgeAssignmentSerializer,
    JudgingScoreSerializer,
    JudgingScoreCreateSerializer,
    JudgeAssignmentCreateSerializer,
    FinalRankingSerializer,
    WinnerSerializer,
    WinnerCreateSerializer,
    CertificateSerializer,
)


class IsFinaleAdministrator(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_finale_administrator(request.user)


def finale_error_response(error):
    return Response(
        {"detail": str(error)},
        status=status.HTTP_400_BAD_REQUEST,
    )


# --------------------------------------------------
# FINALIST MANAGEMENT
# --------------------------------------------------

class FinalistListView(generics.ListAPIView):
    serializer_class = FinalistSerializer
    permission_classes = [IsFinaleAdministrator]

    def get_queryset(self):
        queryset = Finalist.objects.select_related(
            "student__user",
            "competition",
            "category",
            "qualification_result",
        ).all()

        competition_id = self.request.query_params.get(
            "competition"
        )
        finalist_status = self.request.query_params.get(
            "status"
        )

        if competition_id:
            queryset = queryset.filter(
                competition_id=competition_id
            )

        if finalist_status:
            queryset = queryset.filter(
                status=finalist_status
            )

        return queryset.order_by("created_at")


class QualifyFinalistView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request, result_id):
        try:
            finalist = qualify_finalist(
                result_id=result_id,
                administrator=request.user,
            )
        except FinaleServiceError as error:
            return finale_error_response(error)

        return Response(
            FinalistSerializer(finalist).data,
            status=status.HTTP_201_CREATED,
        )


class ConfirmFinalistView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request, finalist_id):
        try:
            finalist = confirm_finalist(
                finalist_id=finalist_id,
                administrator=request.user,
            )
        except FinaleServiceError as error:
            return finale_error_response(error)

        return Response(
            FinalistSerializer(finalist).data,
            status=status.HTTP_200_OK,
        )


# --------------------------------------------------
# JUDGING CRITERIA
# --------------------------------------------------

class JudgingCriterionListView(generics.ListAPIView):
    serializer_class = JudgingCriterionSerializer
    permission_classes = [IsFinaleAdministrator]

    def get_queryset(self):
        queryset = JudgingCriterion.objects.all()

        competition_id = self.request.query_params.get(
            "competition"
        )

        if competition_id:
            queryset = queryset.filter(
                competition_id=competition_id
            )

        return queryset.order_by("name")


# --------------------------------------------------
# JUDGE ASSIGNMENTS
# --------------------------------------------------

class JudgeAssignmentListView(generics.ListAPIView):
    serializer_class = JudgeAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = JudgeAssignment.objects.select_related(
            "judge",
            "finalist__student__user",
            "finalist__competition",
        )

        if is_finale_administrator(self.request.user):
            return queryset.order_by("-assigned_at")

        return queryset.filter(
            judge=self.request.user,
            is_active=True,
        ).order_by("-assigned_at")


class AssignJudgeView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request):
        serializer = JudgeAssignmentCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            assignment = assign_judge(
                finalist_id=serializer.validated_data[
                    "finalist_id"
                ],
                judge_id=serializer.validated_data[
                    "judge_id"
                ],
                administrator=request.user,
            )
        except FinaleServiceError as error:
            return finale_error_response(error)

        return Response(
            JudgeAssignmentSerializer(assignment).data,
            status=status.HTTP_201_CREATED,
        )


# --------------------------------------------------
# JUDGING SCORES
# --------------------------------------------------

class JudgingScoreListView(generics.ListAPIView):
    serializer_class = JudgingScoreSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = JudgingScore.objects.select_related(
            "assignment__judge",
            "assignment__finalist",
            "criterion",
        )

        if is_finale_administrator(self.request.user):
            return queryset.order_by("-submitted_at")

        return queryset.filter(
            assignment__judge=self.request.user,
            assignment__is_active=True,
        ).order_by("-submitted_at")


class SubmitJudgingScoreView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = JudgingScoreCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            score = submit_judging_score(
                assignment_id=serializer.validated_data[
                    "assignment_id"
                ],
                criterion_id=serializer.validated_data[
                    "criterion_id"
                ],
                score=serializer.validated_data["score"],
                judge=request.user,
                comments=serializer.validated_data.get(
                    "comments", ""
                ),
            )
        except FinaleServiceError as error:
            return finale_error_response(error)

        return Response(
            JudgingScoreSerializer(score).data,
            status=status.HTTP_201_CREATED,
        )


# --------------------------------------------------
# FINAL RANKINGS
# --------------------------------------------------

class CalculateRankingsView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request, competition_id):
        try:
            rankings = calculate_competition_rankings(
                competition_id=competition_id,
                administrator=request.user,
            )
        except FinaleServiceError as error:
            return finale_error_response(error)

        return Response(
            FinalRankingSerializer(
                rankings,
                many=True,
            ).data,
            status=status.HTTP_200_OK,
        )


class FinalRankingListView(generics.ListAPIView):
    serializer_class = FinalRankingSerializer
    permission_classes = [IsFinaleAdministrator]

    def get_queryset(self):
        queryset = FinalRanking.objects.select_related(
            "finalist__student__user",
            "finalist__competition",
        )

        competition_id = self.request.query_params.get(
            "competition"
        )

        if competition_id:
            queryset = queryset.filter(
                finalist__competition_id=competition_id
            )

        return queryset.order_by("rank")


# --------------------------------------------------
# WINNER MANAGEMENT
# --------------------------------------------------

class WinnerListView(generics.ListAPIView):
    serializer_class = WinnerSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = Winner.objects.select_related(
            "finalist__student__user",
            "competition",
        )

        competition_id = self.request.query_params.get(
            "competition"
        )

        if competition_id:
            queryset = queryset.filter(
                competition_id=competition_id
            )

        return queryset.order_by("announced_at")


class DeclareWinnerView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request):
        serializer = WinnerCreateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        try:
            winner = declare_winner(
                finalist_id=serializer.validated_data[
                    "finalist_id"
                ],
                award_type=serializer.validated_data[
                    "award_type"
                ],
                award_title=serializer.validated_data[
                    "award_title"
                ],
                administrator=request.user,
            )
        except FinaleServiceError as error:
            return finale_error_response(error)

        return Response(
            WinnerSerializer(winner).data,
            status=status.HTTP_201_CREATED,
        )


# --------------------------------------------------
# CERTIFICATES
# --------------------------------------------------

class CertificateListView(generics.ListAPIView):
    serializer_class = CertificateSerializer
    permission_classes = [IsFinaleAdministrator]

    def get_queryset(self):
        return Certificate.objects.select_related(
            "winner__finalist__student__user",
            "winner__competition",
        ).order_by("-issued_at")


class IssueCertificateView(APIView):
    permission_classes = [IsFinaleAdministrator]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, winner_id):
        winner = get_object_or_404(
            Winner,
            pk=winner_id,
        )

        certificate_file = request.FILES.get("file")

        try:
            certificate = issue_certificate(
                winner_id=winner.id,
                administrator=request.user,
                certificate_file=certificate_file,
            )
        except FinaleServiceError as error:
            return finale_error_response(error)

        return Response(
            CertificateSerializer(certificate).data,
            status=status.HTTP_201_CREATED,
        )
