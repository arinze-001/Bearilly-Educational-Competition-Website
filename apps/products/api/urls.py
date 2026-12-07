
from django.urls import path

from apps.products.api.views import (
    ProductCategoryListView,
    PublishedProductListView,
    YoungCreatorsLeaderboardView,
    PublishedProductDetailView,
    StudentProductListCreateView,
    StudentProductDetailView,
    SubmitStudentProductView,
    AdminProductListView,
    AdminReviewStudentProductView,
    AdminPublishStudentProductView,
    AdminArchiveStudentProductView,
    ActiveRevenueShareRuleView,
    StudentProductSaleCreateView,
    AdminProductSaleListView,
    AdminConfirmProductSaleView,
    AdminCancelProductSaleView,
    AdminRefundProductSaleView,
    PaymentCheckoutView,
    PaymentStatusView,
    PaymentVerifyView,
    FlutterwaveWebhookView,
)


urlpatterns = [
    # Public marketplace
    path(
        "categories/",
        ProductCategoryListView.as_view(),
        name="product-category-list",
    ),
    path(
        "leaderboard/",
        YoungCreatorsLeaderboardView.as_view(),
        name="young-creators-leaderboard",
    ),
    path(
        "marketplace/",
        PublishedProductListView.as_view(),
        name="published-product-list",
    ),
    path(
        "marketplace/<int:pk>/",
        PublishedProductDetailView.as_view(),
        name="published-product-detail",
    ),

    # Student product management
    path(
        "",
        StudentProductListCreateView.as_view(),
        name="student-product-list-create",
    ),
    path(
        "<int:pk>/",
        StudentProductDetailView.as_view(),
        name="student-product-detail",
    ),
    path(
        "<int:product_id>/submit/",
        SubmitStudentProductView.as_view(),
        name="student-product-submit",
    ),

    # Administrator product moderation
    path(
        "admin/products/",
        AdminProductListView.as_view(),
        name="admin-product-list",
    ),
    path(
        "admin/products/<int:product_id>/review/",
        AdminReviewStudentProductView.as_view(),
        name="admin-product-review",
    ),
    path(
        "admin/products/<int:product_id>/publish/",
        AdminPublishStudentProductView.as_view(),
        name="admin-product-publish",
    ),
    path(
        "admin/products/<int:product_id>/archive/",
        AdminArchiveStudentProductView.as_view(),
        name="admin-product-archive",
    ),

    # Revenue sharing
    path(
        "revenue-share/active/",
        ActiveRevenueShareRuleView.as_view(),
        name="active-revenue-share-rule",
    ),

    # Product sales
    path(
        "sales/",
        StudentProductSaleCreateView.as_view(),
        name="product-sale-create",
    ),
    path(
        "admin/sales/",
        AdminProductSaleListView.as_view(),
        name="admin-product-sale-list",
    ),
    path(
        "admin/sales/<int:sale_id>/confirm/",
        AdminConfirmProductSaleView.as_view(),
        name="admin-product-sale-confirm",
    ),
    path(
        "admin/sales/<int:sale_id>/cancel/",
        AdminCancelProductSaleView.as_view(),
        name="admin-product-sale-cancel",
    ),
    path(
        "admin/sales/<int:sale_id>/refund/",
        AdminRefundProductSaleView.as_view(),
        name="admin-product-sale-refund",
    ),

    # Flutterwave payment gateway
    path(
        "payments/checkout/",
        PaymentCheckoutView.as_view(),
        name="payment-checkout",
    ),
    path(
        "payments/verify/",
        PaymentVerifyView.as_view(),
        name="payment-verify",
    ),
    path(
        "payments/webhook/flutterwave/",
        FlutterwaveWebhookView.as_view(),
        name="flutterwave-webhook",
    ),
    path(
        "payments/<uuid:reference>/",
        PaymentStatusView.as_view(),
        name="payment-status",
    ),
]
