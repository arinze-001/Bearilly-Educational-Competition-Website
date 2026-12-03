from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.prizes.models import (
    Prize,
    PrizeCategory,
    PrizeRedemption,
)

from apps.prizes.services import (
    PrizeServiceError,
    get_eligible_prizes,
    request_prize,
    cancel_prize_redemption,
    review_prize_redemption,
    fulfill_prize_redemption,
)

from apps.prizes.api.permissions import (
    IsPrizeStudent,
    IsPrizeAdministrator,
)

from apps.prizes.api.serializers import (
    PrizeCategorySerializer,
    PrizeSerializer,
    PrizeRedemptionSerializer,
    PrizeRedemptionRequestSerializer,
    PrizeRedemptionReviewSerializer,
)


class PrizeCategoryListView(generics.ListAPIView):
    """List active prize categories."""

    serializer_class = PrizeCategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PrizeCategory.objects.filter(
            is_active=True
        ).order_by("name")


class AvailablePrizeListView(generics.ListAPIView):
    """List published prizes currently available in inventory."""

    serializer_class = PrizeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Prize.objects.filter(
                is_published=True,
                category__is_active=True,
                availability=Prize.Availability.AVAILABLE,
                quantity_available__gt=0,
            )
            .select_related("category")
            .order_by("name")
        )


class EligiblePrizeListView(APIView):
    """List prizes for which the student qualifies."""

    permission_classes = [IsPrizeStudent]

    def get(self, request):
        examination_result_id = request.query_params.get(
            "examination_result_id"
        )

        if not examination_result_id:
            return Response(
                {"detail": "examination_result_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            prizes = get_eligible_prizes(
                student_user=request.user,
                examination_result_id=examination_result_id,
            )

            serializer = PrizeSerializer(
                prizes,
                many=True,
                context={"request": request},
            )

            return Response(serializer.data)

        except PrizeServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except (TypeError, ValueError):
            return Response(
                {"detail": "Invalid examination result ID."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class PrizeRedemptionListCreateView(APIView):
    """List a student's redemptions and create new requests."""

    permission_classes = [IsPrizeStudent]

    def get(self, request):
        redemptions = (
            PrizeRedemption.objects.filter(
                student__user=request.user
            )
            .select_related(
                "student",
                "prize",
                "examination_result",
                "reviewed_by",
            )
            .order_by("-requested_at")
        )

        serializer = PrizeRedemptionSerializer(
            redemptions,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):
        serializer = PrizeRedemptionRequestSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            redemption = request_prize(
                student_user=request.user,
                prize_id=serializer.validated_data["prize_id"],
                examination_result_id=serializer.validated_data[
                    "examination_result_id"
                ],
            )

            response_serializer = PrizeRedemptionSerializer(
                redemption
            )

            return Response(
                {
                    "message": "Prize redemption request submitted.",
                    "redemption": response_serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        except PrizeServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Prize.DoesNotExist:
            return Response(
                {"detail": "Prize does not exist."},
                status=status.HTTP_404_NOT_FOUND,
            )


class PrizeRedemptionCancelView(APIView):
    """Allow students to cancel their own pending requests."""

    permission_classes = [IsPrizeStudent]

    def post(self, request, redemption_id):
        try:
            redemption = cancel_prize_redemption(
                redemption_id=redemption_id,
                student_user=request.user,
            )

            return Response(
                {
                    "message": "Prize redemption cancelled successfully.",
                    "redemption": PrizeRedemptionSerializer(
                        redemption
                    ).data,
                },
                status=status.HTTP_200_OK,
            )

        except PrizeServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminPrizeRedemptionListView(APIView):
    """Allow administrators to view all redemption requests."""

    permission_classes = [IsPrizeAdministrator]

    def get(self, request):
        redemptions = (
            PrizeRedemption.objects.all()
            .select_related(
                "student",
                "prize",
                "examination_result",
                "reviewed_by",
            )
            .order_by("-requested_at")
        )

        redemption_status = request.query_params.get("status")

        if redemption_status:
            if redemption_status not in PrizeRedemption.Status.values:
                return Response(
                    {"detail": "Invalid redemption status."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            redemptions = redemptions.filter(
                status=redemption_status
            )

        serializer = PrizeRedemptionSerializer(
            redemptions,
            many=True,
        )

        return Response(serializer.data)


class AdminPrizeRedemptionReviewView(APIView):
    """Approve or reject a pending prize redemption."""

    permission_classes = [IsPrizeAdministrator]

    def post(self, request, redemption_id):
        serializer = PrizeRedemptionReviewSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            redemption = review_prize_redemption(
                redemption_id=redemption_id,
                reviewer=request.user,
                decision=serializer.validated_data["decision"],
                admin_notes=serializer.validated_data.get(
                    "admin_notes",
                    "",
                ),
            )

            return Response(
                {
                    "message": "Redemption reviewed successfully.",
                    "redemption": PrizeRedemptionSerializer(
                        redemption
                    ).data,
                },
                status=status.HTTP_200_OK,
            )

        except PrizeServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class AdminPrizeRedemptionFulfillmentView(APIView):
    """Mark an approved prize redemption as fulfilled."""

    permission_classes = [IsPrizeAdministrator]

    def post(self, request, redemption_id):
        try:
            redemption = fulfill_prize_redemption(
                redemption_id=redemption_id,
                reviewer=request.user,
            )

            return Response(
                {
                    "message": "Prize marked as fulfilled.",
                    "redemption": PrizeRedemptionSerializer(
                        redemption
                    ).data,
                },
                status=status.HTTP_200_OK,
            )

        except PrizeServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )