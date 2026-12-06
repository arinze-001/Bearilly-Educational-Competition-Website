from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminApiRootView,
    AdminExamAttemptViewSet,
    AdminExamViewSet,
    AdminNotificationViewSet,
    AdminProductViewSet,
    AdminProductOrderRequestViewSet,
    AdminPrizeViewSet,
    AdminQuestionViewSet,
    AdminUserViewSet,
    AdminVideoSubmissionViewSet,
    AdminWinnersView,
    ExamAttemptListView,
    ExamDetailView,
    ExamListView,
    ExamSubmissionView,
    LoginView,
    NotificationDetailView,
    NotificationListView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ProfilePictureView,
    PrizeClaimView,
    PrizeListView,
    PrivateVideoFileView,
    ProductListCreateView,
    ProductOrderRequestListCreateView,
    ProductSupportView,
    PublicProductCatalogueView,
    RegistrationView,
    SecureTokenRefreshView,
    UserProfileView,
    VideoSubmissionListCreateView,
)


admin_router = DefaultRouter()
admin_router.register("users", AdminUserViewSet, basename="admin-users")
admin_router.register("exams", AdminExamViewSet, basename="admin-exams")
admin_router.register("questions", AdminQuestionViewSet, basename="admin-questions")
admin_router.register(
    "attempts",
    AdminExamAttemptViewSet,
    basename="admin-attempts",
)
admin_router.register("prizes", AdminPrizeViewSet, basename="admin-prizes")
admin_router.register(
    "videos",
    AdminVideoSubmissionViewSet,
    basename="admin-videos",
)
admin_router.register(
    "products",
    AdminProductViewSet,
    basename="admin-products",
)
admin_router.register(
    "product-orders",
    AdminProductOrderRequestViewSet,
    basename="admin-product-orders",
)
admin_router.register(
    "notifications",
    AdminNotificationViewSet,
    basename="admin-notifications",
)


urlpatterns = [
    path("accounts/register/", RegistrationView.as_view(), name="register"),
    path("accounts/login/", LoginView.as_view(), name="login"),
    path(
        "accounts/token/refresh/",
        SecureTokenRefreshView.as_view(),
        name="token-refresh",
    ),
    path(
        "accounts/password-reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset",
    ),
    path(
        "accounts/password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path("accounts/profile/", UserProfileView.as_view(), name="profile"),
    path(
        "accounts/profile/picture/",
        ProfilePictureView.as_view(),
        name="profile-picture",
    ),
    path("students/profile/", UserProfileView.as_view(), name="student-profile"),
    path(
        "students/profile/create/",
        UserProfileView.as_view(),
        name="student-profile-update",
    ),
    path("examinations/", ExamListView.as_view(), name="exam-list"),
    path(
        "examinations/attempts/",
        ExamAttemptListView.as_view(),
        name="exam-attempts",
    ),
    path(
        "examinations/<int:pk>/submit/",
        ExamSubmissionView.as_view(),
        name="exam-submit",
    ),
    path("examinations/<int:pk>/", ExamDetailView.as_view(), name="exam-detail"),
    path("prizes/", PrizeListView.as_view(), name="prize-list"),
    path("prizes/<int:pk>/claim/", PrizeClaimView.as_view(), name="prize-claim"),
    path(
        "submissions/",
        VideoSubmissionListCreateView.as_view(),
        name="video-submissions",
    ),
    path(
        "submissions/<int:pk>/video/",
        PrivateVideoFileView.as_view(),
        name="video-file",
    ),
    path("products/", ProductListCreateView.as_view(), name="products"),
    path(
        "products/catalogue/",
        PublicProductCatalogueView.as_view(),
        name="product-catalogue",
    ),
    path(
        "products/catalogue/<int:pk>/support/",
        ProductSupportView.as_view(),
        name="product-support",
    ),
    path(
        "products/orders/",
        ProductOrderRequestListCreateView.as_view(),
        name="product-order-requests",
    ),
    path(
        "notifications/",
        NotificationListView.as_view(),
        name="notification-list",
    ),
    path(
        "notifications/<int:pk>/",
        NotificationDetailView.as_view(),
        name="notification-detail",
    ),
    path("admin/", AdminApiRootView.as_view(), name="admin-api-root"),
    path("admin/winners/", AdminWinnersView.as_view(), name="admin-winners"),
    path("admin/", include(admin_router.urls)),
]
