
from django.urls import path

from apps.prizes.api.views import (
    PrizeCategoryListView,
    AvailablePrizeListView,
    EligiblePrizeListView,
    PrizeRedemptionListCreateView,
    PrizeRedemptionCancelView,
    AdminPrizeRedemptionListView,
    AdminPrizeRedemptionReviewView,
    AdminPrizeRedemptionFulfillmentView,
)


urlpatterns = [
    # Student Prize Centre
    path(
        "categories/",
        PrizeCategoryListView.as_view(),
        name="prize-category-list",
    ),
    path(
        "",
        AvailablePrizeListView.as_view(),
        name="available-prize-list",
    ),
    path(
        "eligible/",
        EligiblePrizeListView.as_view(),
        name="eligible-prize-list",
    ),

    # Student Redemptions
    path(
        "redemptions/",
        PrizeRedemptionListCreateView.as_view(),
        name="prize-redemption-list-create",
    ),
    path(
        "redemptions/<int:redemption_id>/cancel/",
        PrizeRedemptionCancelView.as_view(),
        name="prize-redemption-cancel",
    ),

    # Administrator Redemptions
    path(
        "admin/redemptions/",
        AdminPrizeRedemptionListView.as_view(),
        name="admin-prize-redemption-list",
    ),
    path(
        "admin/redemptions/<int:redemption_id>/review/",
        AdminPrizeRedemptionReviewView.as_view(),
        name="admin-prize-redemption-review",
    ),
    path(
        "admin/redemptions/<int:redemption_id>/fulfill/",
        AdminPrizeRedemptionFulfillmentView.as_view(),
        name="admin-prize-redemption-fulfill",
    ),
]
