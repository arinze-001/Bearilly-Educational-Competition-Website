from django.urls import path

from apps.accounts.views import (
    AccountRegistrationView,
    CurrentUserView,
    AccountProfileView,
)

urlpatterns = [
    path("register/", AccountRegistrationView.as_view(), name="account-register"),
    path("me/", CurrentUserView.as_view(), name="account-current-user"),
    path("profile/", AccountProfileView.as_view(), name="account-profile"),
]