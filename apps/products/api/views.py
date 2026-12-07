
import hmac
import logging
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.students.models import StudentProfile

from apps.products.models import (
    ProductCategory,
    StudentProduct,
    ProductSale,
    PaymentTransaction,
)

from apps.products.services import (
    ProductServiceError,
    is_product_administrator,
    create_student_product,
    submit_student_product,
    review_student_product,
    publish_student_product,
    archive_student_product,
    get_published_products,
    get_student_products,
    get_administrator_products,
    get_active_revenue_share_rule,
    create_product_sale,
    confirm_product_sale,
    cancel_product_sale,
    refund_product_sale,
    get_product_sales,
)

from apps.products.payment_services import (
    PaymentServiceError,
    initialize_product_checkout,
    get_buyer_payment,
    complete_verified_payment,
)

from apps.products.api.serializers import (
    ProductCategorySerializer,
    StudentProductSerializer,
    StudentProductCreateSerializer,
    StudentProductReviewSerializer,
    RevenueShareRuleSerializer,
    ProductSaleSerializer,
    ProductSaleCreateSerializer,
    PaymentCheckoutSerializer,
    PaymentTransactionSerializer,
)


logger = logging.getLogger(__name__)


def service_error_response(error):
    return Response(
        {"detail": str(error)},
        status=status.HTTP_400_BAD_REQUEST,
    )


class IsProductAdministrator(permissions.BasePermission):

    def has_permission(self, request, view):
        return is_product_administrator(request.user)


class ProductCategoryListView(generics.ListAPIView):

    serializer_class = ProductCategorySerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return ProductCategory.objects.filter(
            is_active=True
        ).order_by("name")


class PublishedProductListView(generics.ListAPIView):

    serializer_class = StudentProductSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        category_id = self.request.query_params.get("category")

        return get_published_products(
            category_id=category_id
        )


class YoungCreatorsLeaderboardView(APIView):

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        creators = (
            StudentProfile.objects
            .filter(
                products__sales__status=ProductSale.Status.CONFIRMED
            )
            .select_related("user")
            .annotate(
                confirmed_sales=Count(
                    "products__sales",
                    distinct=True,
                )
            )
            .order_by("-confirmed_sales", "id")
        )

        results = []
        previous_sales = None
        current_rank = 0

        medals = {
            1: ("Gold", "??"),
            2: ("Silver", "??"),
            3: ("Bronze", "??"),
        }

        for position, creator in enumerate(creators, start=1):
            if creator.confirmed_sales != previous_sales:
                current_rank = position
                previous_sales = creator.confirmed_sales

            medal_name, medal_emoji = medals.get(
                current_rank,
                (None, None),
            )

            full_name = (
                f"{creator.user.first_name} {creator.user.last_name}"
            ).strip()

            results.append({
                "rank": current_rank,
                "creator_name": full_name or creator.user.username,
                "confirmed_sales": creator.confirmed_sales,
                "medal": medal_name,
                "medal_emoji": medal_emoji,
            })

        return Response(results)


class PublishedProductDetailView(generics.RetrieveAPIView):

    serializer_class = StudentProductSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return get_published_products()


class StudentProductListCreateView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        products = get_student_products(request.user)

        serializer = StudentProductSerializer(
            products,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):
        serializer = StudentProductCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            product_data = serializer.validated_data.copy()
            category = product_data.pop("category")

            product = create_student_product(
                student_user=request.user,
                category_id=category.id,
                **product_data,
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            StudentProductSerializer(product).data,
            status=status.HTTP_201_CREATED,
        )


class StudentProductDetailView(generics.RetrieveAPIView):

    serializer_class = StudentProductSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return get_student_products(self.request.user)


class SubmitStudentProductView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, product_id):
        try:
            product = submit_student_product(
                product_id=product_id,
                student_user=request.user,
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            StudentProductSerializer(product).data
        )


class AdminProductListView(generics.ListAPIView):

    serializer_class = StudentProductSerializer
    permission_classes = [IsProductAdministrator]

    def get_queryset(self):
        product_status = self.request.query_params.get("status")

        return get_administrator_products(
            administrator=self.request.user,
            product_status=product_status,
        )


class AdminReviewStudentProductView(APIView):

    permission_classes = [IsProductAdministrator]

    def post(self, request, product_id):
        serializer = StudentProductReviewSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            product = review_student_product(
                product_id=product_id,
                reviewer=request.user,
                decision=serializer.validated_data["decision"],
                feedback=serializer.validated_data.get(
                    "feedback",
                    "",
                ),
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            StudentProductSerializer(product).data
        )


class AdminPublishStudentProductView(APIView):

    permission_classes = [IsProductAdministrator]

    def post(self, request, product_id):
        try:
            product = publish_student_product(
                product_id=product_id,
                administrator=request.user,
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            StudentProductSerializer(product).data
        )


class AdminArchiveStudentProductView(APIView):

    permission_classes = [IsProductAdministrator]

    def post(self, request, product_id):
        try:
            product = archive_student_product(
                product_id=product_id,
                administrator=request.user,
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            StudentProductSerializer(product).data
        )


class ActiveRevenueShareRuleView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        try:
            rule = get_active_revenue_share_rule()

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            RevenueShareRuleSerializer(rule).data
        )


class StudentProductSaleCreateView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ProductSaleCreateSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            sale = create_product_sale(
                product_id=serializer.validated_data["product_id"],
                quantity=serializer.validated_data["quantity"],
                external_reference=serializer.validated_data.get(
                    "external_reference",
                    "",
                ),
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            ProductSaleSerializer(sale).data,
            status=status.HTTP_201_CREATED,
        )


class AdminProductSaleListView(generics.ListAPIView):

    serializer_class = ProductSaleSerializer
    permission_classes = [IsProductAdministrator]

    def get_queryset(self):
        sale_status = self.request.query_params.get("status")

        return get_product_sales(
            administrator=self.request.user,
            sale_status=sale_status,
        )


class AdminConfirmProductSaleView(APIView):

    permission_classes = [IsProductAdministrator]

    def post(self, request, sale_id):
        try:
            sale = confirm_product_sale(
                sale_id=sale_id,
                administrator=request.user,
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            ProductSaleSerializer(sale).data
        )


class AdminCancelProductSaleView(APIView):

    permission_classes = [IsProductAdministrator]

    def post(self, request, sale_id):
        try:
            sale = cancel_product_sale(
                sale_id=sale_id,
                administrator=request.user,
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            ProductSaleSerializer(sale).data
        )


class AdminRefundProductSaleView(APIView):

    permission_classes = [IsProductAdministrator]

    def post(self, request, sale_id):
        try:
            sale = refund_product_sale(
                sale_id=sale_id,
                administrator=request.user,
            )

        except ProductServiceError as error:
            return service_error_response(error)

        return Response(
            ProductSaleSerializer(sale).data
        )


# ============================================================
# YOUNG CREATORS STUDIO - PAYMENT API
# ============================================================

class PaymentCheckoutView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PaymentCheckoutSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            payment = initialize_product_checkout(
                buyer=request.user,
                product_id=serializer.validated_data["product_id"],
                quantity=serializer.validated_data["quantity"],
                checkout_currency=serializer.validated_data[
                    "checkout_currency"
                ],
                idempotency_key=serializer.validated_data[
                    "idempotency_key"
                ],
            )

        except PaymentServiceError as error:
            return service_error_response(error)

        return Response(
            PaymentTransactionSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class PaymentStatusView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, reference):
        try:
            payment = get_buyer_payment(
                reference=reference,
                buyer=request.user,
            )

        except PaymentServiceError as error:
            return service_error_response(error)

        return Response(
            PaymentTransactionSerializer(payment).data
        )


class PaymentVerificationSerializer(serializers.Serializer):

    reference = serializers.UUIDField()

    provider_transaction_id = serializers.CharField(
        max_length=100,
        trim_whitespace=True,
    )

    def validate_provider_transaction_id(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                "A valid provider transaction ID is required."
            )
        return value


class PaymentVerifyView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PaymentVerificationSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            payment = get_buyer_payment(
                reference=serializer.validated_data["reference"],
                buyer=request.user,
            )

            payment = complete_verified_payment(
                payment_reference=payment.reference,
                provider_transaction_id=serializer.validated_data[
                    "provider_transaction_id"
                ],
            )

        except PaymentServiceError as error:
            return service_error_response(error)

        return Response(
            PaymentTransactionSerializer(payment).data
        )


class FlutterwaveWebhookView(APIView):

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):

        configured_hash = settings.FLUTTERWAVE_SECRET_HASH

        if not configured_hash:
            logger.error(
                "Flutterwave webhook rejected: secret hash is not configured."
            )
            return Response(
                {"detail": "Webhook is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        received_hash = request.headers.get("verif-hash", "")

        if not received_hash or not hmac.compare_digest(
            str(received_hash),
            str(configured_hash),
        ):
            return Response(
                {"detail": "Invalid webhook signature."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not isinstance(request.data, dict):
            return Response(
                {"detail": "Invalid webhook payload."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event_data = request.data.get("data")

        if not isinstance(event_data, dict):
            return Response(
                {"detail": "Invalid webhook event data."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event_type = request.data.get("event")

        if event_type != "charge.completed":
            return Response(
                {"detail": "Event received and ignored."},
                status=status.HTTP_200_OK,
            )

        payment_reference = event_data.get("tx_ref")
        provider_transaction_id = event_data.get("id")

        try:
            payment_reference = UUID(str(payment_reference))
        except (TypeError, ValueError, AttributeError):
            return Response(
                {"detail": "Invalid payment reference."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if (
            provider_transaction_id is None
            or not str(provider_transaction_id).isdigit()
        ):
            return Response(
                {"detail": "Invalid provider transaction ID."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment_exists = PaymentTransaction.objects.filter(
            reference=payment_reference,
            provider="FLUTTERWAVE",
        ).exists()

        if not payment_exists:
            # A valid provider notification for an unknown reference
            # is acknowledged to prevent endless webhook retries.
            logger.warning(
                "Flutterwave webhook received for an unknown payment reference."
            )
            return Response(
                {"detail": "Unknown payment reference."},
                status=status.HTTP_200_OK,
            )

        with transaction.atomic():
            PaymentTransaction.objects.filter(
                reference=payment_reference
            ).update(
                webhook_received_at=timezone.now()
            )

        # A webhook is only a notification. The payment service
        # independently verifies the transaction with Flutterwave.
        if event_data.get("status") != "successful":
            return Response(
                {"detail": "Payment is not marked successful by the event."},
                status=status.HTTP_200_OK,
            )

        try:
            payment = complete_verified_payment(
                payment_reference=payment_reference,
                provider_transaction_id=str(
                    provider_transaction_id
                ),
            )

        except PaymentServiceError:
            logger.exception(
                "Flutterwave webhook payment verification failed."
            )

            # A server error allows the provider to retry the webhook.
            return Response(
                {"detail": "Payment verification failed. Retry later."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "detail": "Payment notification processed.",
                "payment_reference": str(payment.reference),
                "payment_status": payment.status,
            },
            status=status.HTTP_200_OK,
        )
