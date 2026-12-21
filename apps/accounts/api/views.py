
import logging
import mimetypes
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.core import signing
from django.core.mail import send_mail
from django.http import FileResponse, Http404, HttpResponse
from django.urls import reverse
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.parsers import (
    FormParser,
    JSONParser,
    MultiPartParser,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from apps.accounts.models import EmailVerificationOTP
from apps.accounts.api.serializers import (
    BearillyTokenObtainPairSerializer,
    BearillyTokenRefreshSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
    StudentRegistrationSerializer,
    UserProfileSerializer,
)

logger = logging.getLogger(__name__)
User = get_user_model()

VERIFICATION_SALT = "bearilly.email.verification"
VERIFICATION_MAX_AGE = 60 * 60 * 24

OTP_EXPIRY_MINUTES = 10
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 60
OTP_MAX_EMAILS_PER_HOUR = 5


class OTPRateLimitError(Exception):
    pass


def send_verification_otp(user):
    now = timezone.now()

    recent_otps = EmailVerificationOTP.objects.filter(
        user=user,
        created_at__gte=now - timedelta(hours=1),
    )

    latest_otp = recent_otps.order_by("-created_at").first()

    if latest_otp:
        elapsed = (now - latest_otp.created_at).total_seconds()

        if elapsed < OTP_RESEND_COOLDOWN_SECONDS:
            raise OTPRateLimitError(
                "Please wait before requesting another code."
            )

    if recent_otps.count() >= OTP_MAX_EMAILS_PER_HOUR:
        raise OTPRateLimitError(
            "You have reached the email verification limit. "
            "Please try again later."
        )

    # Invalidate previously issued codes.
    EmailVerificationOTP.objects.filter(
        user=user,
        consumed_at__isnull=True,
    ).update(consumed_at=now)

    code = f"{secrets.randbelow(1000000):06d}"

    otp = EmailVerificationOTP.objects.create(
        user=user,
        code_hash=make_password(code),
        expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
    )

    try:
        send_mail(
            subject="Your BEARILLY verification code",
            message=(
                f"Hello {user.first_name or user.username},\n\n"
                "Welcome to BEARILLY Educational Competition.\n\n"
                f"Your six-digit email verification code is: {code}\n\n"
                f"This code expires in {OTP_EXPIRY_MINUTES} minutes.\n"
                f"You have a maximum of {OTP_MAX_ATTEMPTS} attempts.\n\n"
                "If you did not create this account, please ignore "
                "this email.\n\n"
                "BEARILLY Educational Competition"
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception:
        otp.consumed_at = timezone.now()
        otp.save(update_fields=["consumed_at"])
        raise

    return True


def send_verification_email(user, request):
    """
    Retained for compatibility with previously issued verification links.
    New registrations use six-digit OTP verification.
    """
    token = signing.dumps(
        {
            "user_id": user.pk,
            "email": user.email,
        },
        salt=VERIFICATION_SALT,
    )

    verification_url = (
        request.build_absolute_uri(reverse("verify-email"))
        + f"?token={token}"
    )

    return send_mail(
        subject="Verify your BEARILLY account",
        message=(
            f"Hello {user.first_name or user.username},\n\n"
            "Thank you for registering with BEARILLY Educational "
            "Competition.\n\n"
            "Please verify your email address using this link:\n\n"
            f"{verification_url}\n\n"
            "This link expires in 24 hours.\n\n"
            "If you did not create this account, please ignore "
            "this email.\n\n"
            "BEARILLY Educational Competition"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


class StudentRegistrationView(generics.CreateAPIView):
    serializer_class = StudentRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        try:
            send_verification_otp(user)
        except Exception:
            logger.exception(
                "BEARILLY verification OTP delivery failed."
            )

            return Response(
                {
                    "message": (
                        "Your account was created, but the verification "
                        "code could not be sent. Please request another "
                        "code."
                    ),
                    "email_sent": False,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "message": (
                    "Your account was created successfully. "
                    "A six-digit verification code has been sent "
                    "to your email address."
                ),
                "email_sent": True,
            },
            status=status.HTTP_201_CREATED,
        )


class StudentEmailVerificationView(APIView):
    """
    Legacy verification-link endpoint.
    Kept active for links sent before the OTP upgrade.
    """
    permission_classes = [AllowAny]

    def get(self, request):
        token = request.query_params.get("token")

        if not token:
            return HttpResponse(
                "Verification link is missing.",
                status=400,
            )

        try:
            payload = signing.loads(
                token,
                salt=VERIFICATION_SALT,
                max_age=VERIFICATION_MAX_AGE,
            )

            user = User.objects.get(
                pk=payload["user_id"],
                email=payload["email"],
                role=User.Role.STUDENT,
            )

        except signing.SignatureExpired:
            return HttpResponse(
                "This verification link has expired. "
                "Please request a new verification code.",
                status=400,
            )

        except (
            signing.BadSignature,
            KeyError,
            TypeError,
            ValueError,
            User.DoesNotExist,
        ):
            return HttpResponse(
                "This verification link is invalid.",
                status=400,
            )

        if not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified"])

        return HttpResponse(
            """
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <meta name="viewport"
                      content="width=device-width, initial-scale=1">
                <title>BEARILLY Email Verified</title>
            </head>
            <body style="
                font-family: Arial, sans-serif;
                background: #f4f6fa;
                padding: 40px 15px;
                text-align: center;
            ">
                <div style="
                    max-width: 500px;
                    margin: 40px auto;
                    padding: 35px;
                    background: white;
                    border-radius: 12px;
                ">
                    <h1 style="color: #0A1E3D;">BEARILLY</h1>
                    <h2 style="color: #16834a;">
                        Email Verified Successfully!
                    </h2>
                    <p>
                        Your student email address has been verified.
                        You can now return to BEARILLY and log in.
                    </p>
                </div>
            </body>
            </html>
            """,
            status=200,
        )


class VerifyStudentEmailOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "")
        code = request.data.get("code", "")

        if (
            not isinstance(email, str)
            or not email.strip()
            or not isinstance(code, str)
            or len(code) != 6
            or not code.isdigit()
        ):
            return Response(
                {
                    "message": (
                        "Enter your registered email and "
                        "the six-digit verification code."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(
            email__iexact=email.strip(),
            role=User.Role.STUDENT,
            is_active=True,
        ).first()

        if not user:
            return Response(
                {"message": "Invalid or expired verification code."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.is_email_verified:
            return Response(
                {"message": "Your email address is already verified."},
                status=status.HTTP_200_OK,
            )

        otp = EmailVerificationOTP.objects.filter(
            user=user,
            consumed_at__isnull=True,
        ).order_by("-created_at").first()

        if not otp:
            return Response(
                {
                    "message": (
                        "No active verification code was found. "
                        "Please request a new code."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()

        if otp.expires_at <= now:
            otp.consumed_at = now
            otp.save(update_fields=["consumed_at"])

            return Response(
                {
                    "message": (
                        "Your verification code has expired. "
                        "Please request a new code."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if otp.attempts >= OTP_MAX_ATTEMPTS:
            otp.consumed_at = now
            otp.save(update_fields=["consumed_at"])

            return Response(
                {
                    "message": (
                        "Maximum verification attempts reached. "
                        "Please request a new code."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not check_password(code, otp.code_hash):
            otp.attempts += 1

            if otp.attempts >= OTP_MAX_ATTEMPTS:
                otp.consumed_at = now

            otp.save(update_fields=["attempts", "consumed_at"])

            return Response(
                {
                    "message": (
                        "Incorrect verification code. "
                        "Please check your email and try again."
                        if otp.attempts < OTP_MAX_ATTEMPTS
                        else (
                            "Maximum verification attempts reached. "
                            "Please request a new code."
                        )
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        otp.consumed_at = now
        otp.save(update_fields=["consumed_at"])

        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])

        return Response(
            {
                "message": (
                    "Your email address has been verified successfully. "
                    "You can now log in to BEARILLY."
                ),
                "verified": True,
            },
            status=status.HTTP_200_OK,
        )


class ResendVerificationEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email", "")

        if not isinstance(email, str) or not email.strip():
            return Response(
                {"email": "A valid email address is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(
            email__iexact=email.strip(),
            role=User.Role.STUDENT,
            is_email_verified=False,
            is_active=True,
        ).first()

        if user:
            try:
                send_verification_otp(user)
            except OTPRateLimitError as exc:
                return Response(
                    {"message": str(exc)},
                    status=status.HTTP_429_TOO_MANY_REQUESTS,
                )
            except Exception:
                logger.exception(
                    "BEARILLY resend verification OTP failed."
                )

        return Response(
            {
                "message": (
                    "If an unverified student account exists for that "
                    "email address, a verification code will be sent."
                )
            },
            status=status.HTTP_200_OK,
        )


class BearillyTokenObtainPairView(TokenObtainPairView):
    serializer_class = BearillyTokenObtainPairSerializer


class BearillyTokenRefreshView(TokenRefreshView):
    serializer_class = BearillyTokenRefreshSerializer


class ProfilePictureView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        picture = request.user.profile_picture
        if not picture:
            raise Http404

        content_type = mimetypes.guess_type(picture.name)[0]
        response = FileResponse(
            picture.open("rb"),
            content_type=content_type or "application/octet-stream",
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self):
        return self.request.user


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
        ).first()

        if user:
            from django.contrib.auth.tokens import (
                default_token_generator,
            )
            from django.utils.encoding import force_bytes
            from django.utils.http import urlsafe_base64_encode

            uid = urlsafe_base64_encode(
                force_bytes(user.pk)
            )
            token = default_token_generator.make_token(user)

            reset_url = (
                f"{settings.FRONTEND_URL.rstrip('/')}"
                f"/reset-password?uid={uid}&token={token}"
            )

            try:
                send_mail(
                    subject="Reset your BEARILLY password",
                    message=(
                        f"Hello {user.first_name or user.username},\n\n"
                        "We received a request to reset your "
                        "BEARILLY account password.\n\n"
                        "Use the link below to choose a new password:\n\n"
                        f"{reset_url}\n\n"
                        "This link expires after one hour. "
                        "If you did not request this, ignore this email.\n\n"
                        "BEARILLY Educational Competition"
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception:
                logger.exception(
                    "BEARILLY password-reset email delivery failed."
                )

        return Response(
            {
                "message": (
                    "If an account exists with that email address, "
                    "password-reset instructions will be sent."
                )
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        new_password = serializer.validated_data["password"]

        user.set_password(new_password)
        user.save(update_fields=["password"])

        return Response(
            {
                "message": (
                    "Your BEARILLY password has been reset successfully. "
                    "You can now log in with your new password."
                )
            },
            status=status.HTTP_200_OK,
        )
