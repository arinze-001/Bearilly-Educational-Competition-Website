
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken


User = get_user_model()


class StudentRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    password_confirm = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "password",
            "password_confirm",
        )
        read_only_fields = ("id",)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({
                "password_confirm": "Passwords do not match."
            })

        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        validated_data["role"] = User.Role.STUDENT

        user = User(**validated_data)
        user.set_password(password)
        user.save()

        return user


class BearillyTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    BEARILLY JWT login serializer.

    Uses one generic response for invalid credentials and
    unverified student accounts.
    """

    def validate(self, attrs):
        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            raise AuthenticationFailed("Invalid credentials")

        if (
            self.user.role == User.Role.STUDENT
            and not self.user.is_email_verified
        ):
            raise AuthenticationFailed("Invalid credentials")

        return data


class BearillyTokenRefreshSerializer(TokenRefreshSerializer):
    """
    Prevents unverified student accounts from refreshing JWT sessions.
    """

    def validate(self, attrs):
        refresh = RefreshToken(attrs["refresh"])
        user_id = refresh.get("user_id")

        user = User.objects.filter(pk=user_id).first()

        if (
            user
            and user.role == User.Role.STUDENT
            and not user.is_email_verified
        ):
            raise AuthenticationFailed(
                "Your student email address must be verified "
                "before your session can be refreshed."
            )

        return super().validate(attrs)


class UserProfileSerializer(serializers.ModelSerializer):
    profile_picture = serializers.ImageField(
        required=False,
        allow_null=True,
    )

    profile_picture_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "profile_picture",
            "profile_picture_url",
            "is_email_verified",
        )
        read_only_fields = (
            "id",
            "username",
            "email",
            "role",
            "profile_picture_url",
            "is_email_verified",
        )

    def get_profile_picture_url(self, obj):
        if not obj.profile_picture:
            return None

        request = self.context.get("request")
        picture_url = obj.profile_picture.url

        if request:
            return request.build_absolute_uri(picture_url)

        return picture_url

    def validate_profile_picture(self, image):
        if image is None:
            return image

        allowed_types = (
            "image/jpeg",
            "image/png",
            "image/webp",
        )

        if image.content_type not in allowed_types:
            raise serializers.ValidationError(
                "Only JPEG, PNG and WEBP images are allowed."
            )

        if image.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Profile pictures must not exceed 5 MB."
            )

        return image


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
    )
    password_confirm = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
    )

    def validate(self, attrs):
        from django.contrib.auth.password_validation import (
            validate_password,
        )
        from django.utils.encoding import force_str
        from django.utils.http import urlsafe_base64_decode

        try:
            user_id = force_str(
                urlsafe_base64_decode(attrs["uid"])
            )
            user = User.objects.get(
                pk=user_id,
                is_active=True,
            )
        except (
            TypeError,
            ValueError,
            OverflowError,
            User.DoesNotExist,
        ):
            raise serializers.ValidationError({
                "token": "This password-reset link is invalid or expired."
            })

        from django.contrib.auth.tokens import default_token_generator

        if not default_token_generator.check_token(
            user,
            attrs["token"],
        ):
            raise serializers.ValidationError({
                "token": "This password-reset link is invalid or expired."
            })

        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({
                "password_confirm": "Passwords do not match."
            })

        validate_password(attrs["password"], user=user)

        attrs["user"] = user
        return attrs

