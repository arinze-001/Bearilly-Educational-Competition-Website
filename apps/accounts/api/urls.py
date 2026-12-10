
from django.urls import path

from apps.accounts.api.views import (
    BearillyTokenObtainPairView,
    BearillyTokenRefreshView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ProfilePictureView,
    ResendVerificationEmailView,
    StudentEmailVerificationView,
    StudentRegistrationView,
    UserProfileView,
)


urlpatterns = [
    path(
        "register/",
        StudentRegistrationView.as_view(),
        name="student-register",
    ),
    path(
        "login/",
        BearillyTokenObtainPairView.as_view(),
        name="token-obtain-pair",
    ),
    path(
        "token/refresh/",
        BearillyTokenRefreshView.as_view(),
        name="token-refresh",
    ),
    path(
        "verify-email/",
        StudentEmailVerificationView.as_view(),
        name="verify-email",
    ),
    path(
        "resend-verification/",
        ResendVerificationEmailView.as_view(),
        name="resend-verification",
    ),
    path(
        "password-reset/",
        PasswordResetRequestView.as_view(),
        name="password-reset",
    ),
    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path(
        "profile/",
        UserProfileView.as_view(),
        name="user-profile",
    ),
    path(
        "profile/picture/",
        ProfilePictureView.as_view(),
        name="account-profile-picture",
    ),
]
