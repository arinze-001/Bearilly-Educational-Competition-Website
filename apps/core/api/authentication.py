import hashlib
import hmac

from django.conf import settings
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication


def password_token_fingerprint(user):
    return hmac.new(
        settings.SECRET_KEY.encode(),
        user.password.encode(),
        hashlib.sha256,
    ).hexdigest()


def matches_password_token_fingerprint(user, fingerprint):
    return isinstance(fingerprint, str) and hmac.compare_digest(
        fingerprint,
        password_token_fingerprint(user),
    )


class PasswordBoundJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        fingerprint = validated_token.get("password_fingerprint")

        if not matches_password_token_fingerprint(user, fingerprint):
            raise AuthenticationFailed(
                "The token is no longer valid. Please log in again."
            )

        return user