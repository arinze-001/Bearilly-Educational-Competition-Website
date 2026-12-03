
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.products.models import (
    ProductCategory,
    StudentProduct,
    RevenueShareRule,
    ProductSale,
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

from apps.products.api.serializers import (
    ProductCategorySerializer,
    StudentProductSerializer,
    StudentProductCreateSerializer,
    StudentProductReviewSerializer,
    RevenueShareRuleSerializer,
    ProductSaleSerializer,
    ProductSaleCreateSerializer,
)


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
