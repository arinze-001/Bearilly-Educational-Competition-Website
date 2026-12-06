import mimetypes
from binascii import Error as BinasciiError
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import F, Max
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import generics, permissions, serializers, status, viewsets
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.core.models import (
    Exam,
    ExamAttempt,
    Notification,
    Product,
    ProductOrderRequest,
    ProductSupport,
    Prize,
    Question,
    User,
    VideoSubmission,
)
from apps.core.services.ai_evaluation import evaluate_pitch
from .serializers import (
    AdminExamAttemptSerializer,
    AdminExamSerializer,
    AdminProductSerializer,
    AdminPrizeSerializer,
    AdminQuestionSerializer,
    AdminNotificationSerializer,
    AdminProductOrderRequestSerializer,
    AdminWinnerSerializer,
    AdminUserSerializer,
    AdminVideoSubmissionSerializer,
    ExamAttemptSerializer,
    ExamSerializer,
    ExamSubmissionSerializer,
    LoginTokenSerializer,
    NotificationSerializer,
    PrizeSerializer,
    ProductSerializer,
    ProductOrderRequestSerializer,
    PublicProductSerializer,
    SecureTokenRefreshSerializer,
    UserProfileSerializer,
    UserRegistrationSerializer,
    VideoSubmissionSerializer,
)


PASS_PERCENTAGE = Decimal("60")


class RoleIsAdminUser(IsAdminUser):
    def has_permission(self, request, view):
        return (
            super().has_permission(request, view)
            and request.user.role == User.Role.ADMIN
        )


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This operation conflicts with an existing record."
    default_code = "conflict"


class LoginView(TokenObtainPairView):
    serializer_class = LoginTokenSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class SecureTokenRefreshView(TokenRefreshView):
    serializer_class = SecureTokenRefreshSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "token_refresh"


class RegistrationView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"


class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        email = serializers.EmailField().run_validation(
            request.data.get("email")
        ).strip()

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
        ).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            frontend_url = getattr(
                settings,
                "FRONTEND_URL",
                "http://localhost:5173",
            ).rstrip("/")
            reset_url = (
                f"{frontend_url}/reset-password?uid={uid}&token={token}"
            )
            send_mail(
                "Reset your Bearilly account password",
                (
                    "Use the following one-time link to reset your password:\n\n"
                    f"{reset_url}\n\n"
                    "If you did not request this, you can ignore this email."
                ),
                settings.DEFAULT_FROM_EMAIL or None,
                [user.email],
                fail_silently=False,
            )

        return Response(
            {
                "detail": (
                    "If an active account uses that email, password reset "
                    "instructions have been sent."
                )
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset_confirm"

    def post(self, request):
        uid = request.data.get("uid")
        token = request.data.get("token")
        password = request.data.get("new_password")
        password_confirm = request.data.get("new_password_confirm")
        if not all(
            isinstance(value, str) and value
            for value in (uid, token, password, password_confirm)
        ):
            raise ValidationError(
                {"detail": "uid, token, and matching new passwords are required."}
            )
        if password != password_confirm:
            raise ValidationError(
                {"new_password_confirm": "Passwords do not match."}
            )

        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id, is_active=True)
        except (
            BinasciiError,
            TypeError,
            ValueError,
            OverflowError,
            User.DoesNotExist,
        ):
            user = None

        if user is None or not default_token_generator.check_token(user, token):
            raise ValidationError({"token": "This reset link is invalid or expired."})

        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError({"new_password": list(exc.messages)}) from exc

        user.set_password(password)
        user.save(update_fields=["password"])
        return Response(
            {"detail": "Your password has been reset."},
            status=status.HTTP_200_OK,
        )


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class ProfilePictureView(APIView):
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


class ExamListView(generics.ListAPIView):
    queryset = Exam.objects.prefetch_related("questions").all()
    serializer_class = ExamSerializer
    permission_classes = [permissions.AllowAny]


class ExamDetailView(generics.RetrieveAPIView):
    queryset = Exam.objects.prefetch_related("questions").all()
    serializer_class = ExamSerializer
    permission_classes = [permissions.AllowAny]


class ExamAttemptListView(generics.ListAPIView):
    serializer_class = ExamAttemptSerializer

    def get_queryset(self):
        queryset = ExamAttempt.objects.select_related("student", "exam")
        if (
            self.request.user.role == User.Role.ADMIN
            and self.request.user.is_staff
        ):
            return queryset.all()
        return queryset.filter(student=self.request.user)


class ExamSubmissionView(APIView):
    def post(self, request, pk):
        if request.user.role != User.Role.STUDENT:
            raise PermissionDenied("Only student accounts can submit exams.")

        exam = get_object_or_404(
            Exam.objects.prefetch_related("questions"),
            pk=pk,
        )
        serializer = ExamSubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        questions = list(exam.questions.all())
        if not questions:
            raise ValidationError("This exam has no questions.")

        answers = serializer.validated_data["answers"]
        answer_ids = [answer["question_id"] for answer in answers]
        if len(answer_ids) != len(set(answer_ids)):
            raise ValidationError({"answers": "Each question may be answered once."})

        questions_by_id = {question.pk: question for question in questions}
        if any(question_id not in questions_by_id for question_id in answer_ids):
            raise ValidationError(
                {"answers": "Answers must refer to questions in this exam."}
            )

        correct_count = sum(
            questions_by_id[answer["question_id"]].correct_option
            == answer["selected_option"]
            for answer in answers
        )
        score = (
            Decimal(correct_count * 100) / Decimal(len(questions))
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        passed = score >= PASS_PERCENTAGE

        try:
            with transaction.atomic():
                attempt = ExamAttempt.objects.create(
                    student=request.user,
                    exam=exam,
                    score=score,
                    passed=passed,
                )
                if passed and request.user.current_stage == 1:
                    advanced = User.objects.filter(
                        pk=request.user.pk,
                        current_stage=1,
                    ).update(current_stage=2)
                    if advanced:
                        Notification.objects.create(
                            recipient=request.user,
                            notification_type=Notification.Type.STAGE_PASSED,
                            title="Stage 1 passed",
                            message=(
                                "Congratulations! You passed Stage 1 and have "
                                "advanced to Stage 2."
                            ),
                        )
                        unlocked_prizes = Prize.objects.filter(
                            unlocked_at_stage=1
                        ).count()
                        if unlocked_prizes:
                            Notification.objects.create(
                                recipient=request.user,
                                notification_type=Notification.Type.PRIZE_UNLOCKED,
                                title="Stage 1 prizes unlocked",
                                message=(
                                    f"You can now claim {unlocked_prizes} "
                                    "Stage 1 prize(s)."
                                ),
                            )
        except IntegrityError as exc:
            raise Conflict("You have already submitted this exam.") from exc

        return Response(
            ExamAttemptSerializer(attempt).data,
            status=status.HTTP_201_CREATED,
        )


class PrizeListView(generics.ListAPIView):
    queryset = Prize.objects.all()
    serializer_class = PrizeSerializer
    permission_classes = [permissions.AllowAny]


class PrizeClaimView(APIView):
    def post(self, request, pk):
        if request.user.role != User.Role.STUDENT:
            raise PermissionDenied("Only student accounts can claim prizes.")

        prize = get_object_or_404(Prize, pk=pk)
        if request.user.current_stage <= prize.unlocked_at_stage:
            raise ValidationError(
                "Pass the listed stage before claiming this prize."
            )
        if prize.claimed_by.filter(pk=request.user.pk).exists():
            raise ValidationError("You have already claimed this prize.")

        prize.claimed_by.add(request.user)
        return Response(PrizeSerializer(prize, context={"request": request}).data)


class VideoSubmissionListCreateView(generics.ListCreateAPIView):
    serializer_class = VideoSubmissionSerializer

    def get_queryset(self):
        queryset = VideoSubmission.objects.select_related("student")
        if (
            self.request.user.role == User.Role.ADMIN
            and self.request.user.is_staff
        ):
            return queryset.all()
        return queryset.filter(student=self.request.user)

    def create(self, request, *args, **kwargs):
        if request.user.role != User.Role.STUDENT:
            raise PermissionDenied("Only student accounts can submit videos.")
        if request.user.current_stage != 2:
            raise PermissionDenied(
                "Video pitches can only be submitted during Stage 2."
            )
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        submission = serializer.save(student=self.request.user)
        evaluation = evaluate_pitch(submission.pitch_transcript)
        submission.ai_score = Decimal(evaluation.score)
        submission.ai_feedback = evaluation.explanation
        submission.review_status = VideoSubmission.ReviewStatus.PENDING
        submission.save(
            update_fields=("ai_score", "ai_feedback", "review_status")
        )


class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)


class NotificationDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)


class PrivateVideoFileView(APIView):
    def get(self, request, pk):
        submission = get_object_or_404(VideoSubmission, pk=pk)
        is_admin = (
            request.user.role == User.Role.ADMIN and request.user.is_staff
        )
        if not is_admin and submission.student_id != request.user.pk:
            raise Http404

        storage_path = submission.video_url_or_file
        if storage_path.lower().startswith("https://"):
            raise Http404
        if not storage_path.startswith("video_submissions/"):
            raise Http404
        if not default_storage.exists(storage_path):
            raise Http404

        content_type = mimetypes.guess_type(storage_path)[0]
        response = FileResponse(
            default_storage.open(storage_path, "rb"),
            content_type=content_type or "application/octet-stream",
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ProductListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductSerializer

    def get_queryset(self):
        queryset = Product.objects.select_related("student")
        if (
            self.request.user.role == User.Role.ADMIN
            and self.request.user.is_staff
        ):
            return queryset.all()
        return queryset.filter(student=self.request.user)

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.STUDENT:
            raise PermissionDenied("Only student accounts can create products.")
        if self.request.user.current_stage < 3:
            raise PermissionDenied(
                "Young Creators Studio is available from Stage 3."
            )
        serializer.save(student=self.request.user)


class PublicProductCatalogueView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = PublicProductSerializer
    queryset = Product.objects.filter(
        approval_status=Product.ApprovalStatus.APPROVED
    ).order_by("-support_count", "title")


class ProductSupportView(APIView):
    def post(self, request, pk):
        if request.user.role != User.Role.STUDENT:
            raise PermissionDenied("Only student accounts can support products.")

        try:
            with transaction.atomic():
                product = get_object_or_404(
                    Product.objects.select_for_update(),
                    pk=pk,
                    approval_status=Product.ApprovalStatus.APPROVED,
                )
                ProductSupport.objects.create(
                    product=product,
                    student=request.user,
                )
                Product.objects.filter(pk=product.pk).update(
                    support_count=F("support_count") + 1
                )
        except IntegrityError as exc:
            if not ProductSupport.objects.filter(
                product_id=pk,
                student=request.user,
            ).exists():
                raise
            raise Conflict("You can support each product only once.") from exc

        product.refresh_from_db(fields=("support_count",))
        return Response(
            PublicProductSerializer(
                product,
                context={"request": request},
            ).data
        )


class ProductOrderRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductOrderRequestSerializer

    def get_queryset(self):
        if self.request.user.role != User.Role.STUDENT:
            raise PermissionDenied(
                "Only students can view product order requests."
            )
        return ProductOrderRequest.objects.filter(
            student=self.request.user
        ).select_related("product")

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.STUDENT:
            raise PermissionDenied(
                "Only students can request products."
            )
        try:
            with transaction.atomic():
                serializer.save(student=self.request.user)
        except IntegrityError as exc:
            if ProductOrderRequest.objects.filter(
                product=serializer.validated_data["product"],
                student=self.request.user,
            ).exists():
                raise Conflict(
                    "You have already requested this product."
                ) from exc
            raise


class AdminModelViewSet(viewsets.ModelViewSet):
    permission_classes = [RoleIsAdminUser]


class AdminApiRootView(APIView):
    permission_classes = [RoleIsAdminUser]

    def get(self, request):
        return Response(
            {
                name: request.build_absolute_uri(f"/api/v1/admin/{name}/")
                for name in (
                    "users",
                    "exams",
                    "questions",
                    "attempts",
                    "prizes",
                    "videos",
                    "products",
                    "product-orders",
                    "notifications",
                    "winners",
                )
            }
        )


class AdminWinnersView(APIView):
    permission_classes = [RoleIsAdminUser]

    def get(self, request):
        winners = []
        for exam in Exam.objects.all():
            exam_attempts = ExamAttempt.objects.filter(
                exam=exam,
                passed=True,
            )
            highest_score = exam_attempts.aggregate(
                highest_score=Max("score")
            )["highest_score"]
            if highest_score is not None:
                winners.extend(
                    exam_attempts.filter(score=highest_score)
                    .select_related("student", "exam")
                    .order_by("submitted_at", "pk")
                )

        return Response(AdminWinnerSerializer(winners, many=True).data)


class AdminUserViewSet(AdminModelViewSet):
    queryset = User.objects.all()
    serializer_class = AdminUserSerializer


class AdminExamViewSet(AdminModelViewSet):
    queryset = Exam.objects.all()
    serializer_class = AdminExamSerializer


class AdminQuestionViewSet(AdminModelViewSet):
    queryset = Question.objects.select_related("exam").all()
    serializer_class = AdminQuestionSerializer


class AdminExamAttemptViewSet(AdminModelViewSet):
    queryset = ExamAttempt.objects.select_related("student", "exam").all()
    serializer_class = AdminExamAttemptSerializer


class AdminPrizeViewSet(AdminModelViewSet):
    queryset = Prize.objects.prefetch_related("claimed_by").all()
    serializer_class = AdminPrizeSerializer


class AdminVideoSubmissionViewSet(AdminModelViewSet):
    queryset = VideoSubmission.objects.select_related("student").all()
    serializer_class = AdminVideoSubmissionSerializer

class AdminProductViewSet(AdminModelViewSet):
    queryset = Product.objects.select_related("student").all()
    serializer_class = AdminProductSerializer


class AdminProductOrderRequestViewSet(AdminModelViewSet):
    queryset = ProductOrderRequest.objects.select_related(
        "student",
        "product",
    ).all()
    serializer_class = AdminProductOrderRequestSerializer


class AdminNotificationViewSet(AdminModelViewSet):
    queryset = Notification.objects.select_related("recipient").all()
    serializer_class = AdminNotificationSerializer
