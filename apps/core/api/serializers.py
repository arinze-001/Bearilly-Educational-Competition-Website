import uuid
from pathlib import Path

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.storage import default_storage
from django.core.validators import URLValidator
from django.urls import reverse
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken

from .authentication import (
    matches_password_token_fingerprint,
    password_token_fingerprint,
)
from apps.core.models import (
    AcademicCategory,
    Exam,
    ExamAttempt,
    Notification,
    Product,
    ProductOrderRequest,
    ProductSupport,
    Prize,
    Question,
    StudentClass,
    User,
    VideoSubmission,
)


MAX_VIDEO_UPLOAD_BYTES = 100 * 1024 * 1024
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".m4v"}
MAX_PROFILE_PICTURE_BYTES = 5 * 1024 * 1024
ALLOWED_PROFILE_PICTURE_FORMATS = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
}


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    parent_consent = serializers.BooleanField(required=True)
    date_of_birth = serializers.DateField(required=True)
    first_name = serializers.CharField(required=True, allow_blank=False)
    last_name = serializers.CharField(required=True, allow_blank=False)
    school_name = serializers.CharField(required=True, allow_blank=False)
    favorite_subject = serializers.CharField(
        required=True,
        allow_blank=False,
    )
    student_class = serializers.ChoiceField(
        choices=StudentClass.choices,
        required=True,
    )
    academic_category = serializers.ChoiceField(
        choices=AcademicCategory.choices,
        required=True,
    )
    parent_name = serializers.CharField(required=True, allow_blank=False)
    parent_phone = serializers.CharField(required=True, allow_blank=False)

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "password",
            "password_confirm",
            "first_name",
            "last_name",
            "date_of_birth",
            "school_name",
            "student_class",
            "academic_category",
            "favorite_subject",
            "parent_name",
            "parent_phone",
            "parent_email",
            "parent_consent",
        )

    def validate(self, attrs):
        if not attrs["parent_consent"]:
            raise serializers.ValidationError(
                {"parent_consent": "Parent or guardian consent is required."}
            )
        class_category = {
            StudentClass.PRIMARY_3: "Primary",
            StudentClass.PRIMARY_4: "Primary",
            StudentClass.PRIMARY_5: "Primary",
            StudentClass.PRIMARY_6: "Primary",
            StudentClass.JSS_1: "Junior Secondary",
            StudentClass.JSS_2: "Junior Secondary",
            StudentClass.JSS_3: "Junior Secondary",
            StudentClass.SS_1: "Senior Secondary",
            StudentClass.SS_2: "Senior Secondary",
            StudentClass.SS_3: "Senior Secondary",
        }
        if class_category[attrs["student_class"]] != attrs["academic_category"]:
            raise serializers.ValidationError(
                {
                    "academic_category": (
                        "Choose the academic category that matches your class."
                    )
                }
            )
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )

        validation_user = User(
            username=attrs.get("username"),
            email=attrs.get("email"),
        )
        try:
            validate_password(attrs["password"], user=validation_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                {"password": list(exc.messages)}
            ) from exc
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        return User.objects.create_user(
            role=User.Role.STUDENT,
            **validated_data,
        )


class UserProfileSerializer(serializers.ModelSerializer):
    profile_picture = serializers.ImageField(
        required=False,
        write_only=True,
    )
    profile_picture_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        exclude = ("password", "groups", "user_permissions")
        read_only_fields = (
            "id",
            "username",
            "role",
            "competition_id",
            "current_stage",
            "qualified_for_finale",
            "parent_consent",
            "is_staff",
            "is_superuser",
            "is_active",
            "last_login",
            "date_joined",
            "profile_picture_url",
        )

    def get_profile_picture_url(self, instance):
        if not instance.profile_picture:
            return None

        picture_url = reverse("profile-picture")
        request = self.context.get("request")
        return request.build_absolute_uri(picture_url) if request else picture_url

    def validate_profile_picture(self, image):
        if image.size > MAX_PROFILE_PICTURE_BYTES:
            raise serializers.ValidationError(
                "Profile pictures must not exceed 5 MB."
            )

        image_format = getattr(getattr(image, "image", None), "format", None)
        if not isinstance(image_format, str):
            raise serializers.ValidationError(
                "Upload a valid JPEG, PNG, or WEBP image."
            )

        allowed_extensions = ALLOWED_PROFILE_PICTURE_FORMATS.get(image_format)
        if (
            not allowed_extensions
            or Path(image.name or "").suffix.lower() not in allowed_extensions
        ):
            raise serializers.ValidationError(
                "Upload a valid JPEG, PNG, or WEBP image."
            )
        return image

    def update(self, instance, validated_data):
        previous_picture = instance.profile_picture
        updated_instance = super().update(instance, validated_data)

        if (
            previous_picture
            and "profile_picture" in validated_data
            and previous_picture.name != updated_instance.profile_picture.name
        ):
            previous_picture.delete(save=False)

        return updated_instance


class LoginTokenSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["password_fingerprint"] = password_token_fingerprint(user)
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserProfileSerializer(self.user).data
        return data


class SecureTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        try:
            refresh = RefreshToken(attrs["refresh"])
            user = User.objects.get(
                pk=refresh["user_id"],
                is_active=True,
            )
        except (TokenError, KeyError, TypeError, ValueError, User.DoesNotExist) as exc:
            raise InvalidToken("The refresh token is invalid or expired.") from exc

        fingerprint = refresh.get("password_fingerprint")
        if not matches_password_token_fingerprint(user, fingerprint):
            raise InvalidToken("The refresh token is no longer valid.")
        return super().validate(attrs)


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        exclude = ("correct_option",)


class ExamSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Exam
        fields = (
            "id",
            "subject",
            "academic_category",
            "duration_minutes",
            "questions",
        )


class ExamAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamAttempt
        fields = ("id", "student", "exam", "score", "passed", "submitted_at")
        read_only_fields = ("student", "score", "passed", "submitted_at")


class ExamAnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField(min_value=1)
    selected_option = serializers.ChoiceField(
        choices=Question.CorrectOption.choices
    )


class ExamSubmissionSerializer(serializers.Serializer):
    answers = ExamAnswerSerializer(many=True)


class PrizeSerializer(serializers.ModelSerializer):
    claimed = serializers.SerializerMethodField()

    class Meta:
        model = Prize
        fields = ("id", "title", "description", "unlocked_at_stage", "claimed")

    def get_claimed(self, instance):
        request = self.context.get("request")
        return bool(
            request
            and request.user.is_authenticated
            and instance.claimed_by.filter(pk=request.user.pk).exists()
        )


class VideoUrlOrFileField(serializers.Field):
    def to_internal_value(self, value):
        if hasattr(value, "read") and hasattr(value, "name"):
            if value.size > MAX_VIDEO_UPLOAD_BYTES:
                raise serializers.ValidationError(
                    "Video uploads must be 100 MB or smaller."
                )

            extension = Path(value.name).suffix.lower()
            if extension not in ALLOWED_VIDEO_EXTENSIONS:
                raise serializers.ValidationError(
                    "Upload an MP4, MOV, WebM, or M4V video."
                )

            storage_name = f"video_submissions/{uuid.uuid4().hex}{extension}"
            return default_storage.save(storage_name, value)

        if not isinstance(value, str) or not value.strip():
            raise serializers.ValidationError(
                "Provide an HTTPS video URL or upload a video file."
            )

        value = value.strip()
        if not value.lower().startswith("https://"):
            raise serializers.ValidationError(
                "Provide a valid HTTPS video URL or upload a video file."
            )
        try:
            URLValidator(schemes=("https",))(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                "Provide a valid HTTPS video URL or upload a video file."
            ) from exc
        return value

    def to_representation(self, value):
        if value.lower().startswith("https://"):
            return value
        return value


class VideoSubmissionSerializer(serializers.ModelSerializer):
    pitch_transcript = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )
    video_url_or_file = VideoUrlOrFileField()

    class Meta:
        model = VideoSubmission
        fields = (
            "id",
            "student",
            "video_url_or_file",
            "pitch_transcript",
            "ai_score",
            "ai_feedback",
            "admin_score",
            "review_status",
            "qualified_stage_3",
        )
        read_only_fields = (
            "student",
            "ai_score",
            "ai_feedback",
            "admin_score",
            "review_status",
            "qualified_stage_3",
        )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not instance.video_url_or_file.lower().startswith("https://"):
            file_path = reverse("video-file", kwargs={"pk": instance.pk})
            request = self.context.get("request")
            data["video_url_or_file"] = (
                request.build_absolute_uri(file_path) if request else file_path
            )
        return data


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = (
            "id",
            "student",
            "title",
            "template_type",
            "description",
            "price_display",
            "approval_status",
            "support_count",
        )
        read_only_fields = ("student", "approval_status", "support_count")


class PublicProductSerializer(serializers.ModelSerializer):
    supported_by_me = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "title",
            "template_type",
            "description",
            "price_display",
            "support_count",
            "supported_by_me",
            "is_owner",
        )
        read_only_fields = fields

    def get_supported_by_me(self, instance):
        request = self.context.get("request")
        return bool(
            request
            and request.user.is_authenticated
            and ProductSupport.objects.filter(
                product=instance,
                student=request.user,
            ).exists()
        )

    def get_is_owner(self, instance):
        request = self.context.get("request")
        return bool(
            request
            and request.user.is_authenticated
            and instance.student_id == request.user.pk
        )


class ProductOrderRequestSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(
        source="product.title",
        read_only=True,
    )

    class Meta:
        model = ProductOrderRequest
        fields = (
            "id",
            "product",
            "product_title",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "product_title",
            "status",
            "created_at",
            "updated_at",
        )

    def validate_product(self, product):
        request = self.context["request"]
        if product.approval_status != Product.ApprovalStatus.APPROVED:
            raise serializers.ValidationError(
                "Only approved products can receive order requests."
            )
        if product.student_id == request.user.pk:
            raise serializers.ValidationError(
                "You cannot request to purchase your own product."
            )
        if ProductOrderRequest.objects.filter(
            product=product,
            student=request.user,
        ).exists():
            raise serializers.ValidationError(
                "You have already requested this product."
            )
        return product


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        exclude = (
            "password",
            "groups",
            "user_permissions",
            "profile_picture",
        )
        read_only_fields = (
            "id",
            "competition_id",
            "password",
            "last_login",
            "is_superuser",
            "qualified_for_finale",
        )

    def validate(self, attrs):
        if "profile_picture" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "profile_picture": (
                        "Users can update only their own profile picture."
                    )
                }
            )
        return attrs

    def validate_current_stage(self, value):
        if (
            value == 4
            and not getattr(self.instance, "qualified_for_finale", False)
        ):
            raise serializers.ValidationError(
                "Students qualify for Stage 4 automatically after meeting "
                "the finale requirements."
            )
        return value


class AdminExamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exam
        fields = "__all__"


class AdminQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = "__all__"


class AdminExamAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamAttempt
        fields = "__all__"


class AdminPrizeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prize
        fields = "__all__"


class AdminVideoSubmissionSerializer(VideoSubmissionSerializer):
    class Meta(VideoSubmissionSerializer.Meta):
        read_only_fields = (
            "id",
            "student",
            "video_url_or_file",
            "pitch_transcript",
            "ai_score",
            "ai_feedback",
        )


class AdminProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"


class AdminProductOrderRequestSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(
        source="product.title",
        read_only=True,
    )

    class Meta:
        model = ProductOrderRequest
        fields = (
            "id",
            "student",
            "product",
            "product_title",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "student",
            "product",
            "product_title",
            "created_at",
            "updated_at",
        )


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = (
            "id",
            "notification_type",
            "title",
            "message",
            "is_read",
            "created_at",
        )
        read_only_fields = (
            "id",
            "notification_type",
            "title",
            "message",
            "created_at",
        )


class AdminNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = "__all__"
        read_only_fields = ("created_at",)


class AdminWinnerSerializer(serializers.ModelSerializer):
    attempt_id = serializers.IntegerField(source="pk")
    student_name = serializers.SerializerMethodField()
    competition_id = serializers.CharField(source="student.competition_id")
    subject = serializers.CharField(source="exam.subject")
    academic_category = serializers.CharField(source="exam.academic_category")

    class Meta:
        model = ExamAttempt
        fields = (
            "attempt_id",
            "exam_id",
            "subject",
            "academic_category",
            "competition_id",
            "student_name",
            "score",
            "submitted_at",
        )

    @staticmethod
    def get_student_name(instance):
        name = f"{instance.student.first_name} {instance.student.last_name}".strip()
        return name or instance.student.username
