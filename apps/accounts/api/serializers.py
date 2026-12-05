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
    def validate(self, attrs):
        data = super().validate(attrs)

        if (
            self.user.role == User.Role.STUDENT
            and not self.user.is_email_verified
        ):
            raise AuthenticationFailed(
                "Please verify your email before logging in. "
                "Check your inbox for the BEARILLY verification link."
            )

        return data


class BearillyTokenRefreshSerializer(TokenRefreshSerializer):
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

        allowed_types = ("image/jpeg", "image/png", "image/webp")

        if image.content_type not in allowed_types:
            raise serializers.ValidationError(
                "Only JPEG, PNG and WEBP images are allowed."
            )

        if image.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Profile pictures must not exceed 5 MB."
            )

        return image