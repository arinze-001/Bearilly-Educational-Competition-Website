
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
)


admin_router = DefaultRouter()

admin_router.register("users", AdminUserViewSet, basename="admin-users")
admin_router.register("exams", AdminExamViewSet, basename="admin-exams")
admin_router.register("questions", AdminQuestionViewSet, basename="admin-questions")
admin_router.register("attempts", AdminExamAttemptViewSet, basename="admin-attempts")
admin_router.register("prizes", AdminPrizeViewSet, basename="admin-prizes")
admin_router.register("videos", AdminVideoSubmissionViewSet, basename="admin-videos")
admin_router.register("products", AdminProductViewSet, basename="admin-products")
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
    path("", AdminApiRootView.as_view(), name="admin-api-root"),
    path("winners/", AdminWinnersView.as_view(), name="admin-winners"),
    path("", include(admin_router.urls)),
]
