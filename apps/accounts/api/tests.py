
from datetime import datetime, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from rest_framework.test import APIClient


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
)
class PasswordResetAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="passwordresetstudent",
            email="student@example.com",
            password="OldPassword123!",
            role=User.Role.STUDENT,
            is_email_verified=True,
        )

        self.request_url = "/api/v1/accounts/password-reset/"
        self.confirm_url = (
            "/api/v1/accounts/password-reset/confirm/"
        )

        self.new_password = "Zebra!River92Mountain"
        self.second_password = "Tiger!Cloud84Forest"

    def create_reset_payload(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)

        return {
            "uid": uid,
            "token": token,
        }

    def test_reset_request_sends_email(self):
        response = self.client.post(
            self.request_url,
            {"email": self.user.email},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])
        self.assertIn(
            "/reset-password?uid=",
            mail.outbox[0].body,
        )

    def test_unknown_email_returns_same_generic_response(self):
        existing = self.client.post(
            self.request_url,
            {"email": self.user.email},
            format="json",
        )

        unknown = self.client.post(
            self.request_url,
            {"email": "unknown@example.com"},
            format="json",
        )

        self.assertEqual(existing.status_code, 200)
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(existing.data, unknown.data)
        self.assertEqual(len(mail.outbox), 1)

    def test_successful_password_reset(self):
        payload = self.create_reset_payload()

        response = self.client.post(
            self.confirm_url,
            {
                **payload,
                "password": self.new_password,
                "password_confirm": self.new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password(self.new_password)
        )
        self.assertFalse(
            self.user.check_password("OldPassword123!")
        )

    def test_reset_token_cannot_be_reused(self):
        payload = self.create_reset_payload()

        first = self.client.post(
            self.confirm_url,
            {
                **payload,
                "password": self.new_password,
                "password_confirm": self.new_password,
            },
            format="json",
        )

        second = self.client.post(
            self.confirm_url,
            {
                **payload,
                "password": self.second_password,
                "password_confirm": self.second_password,
            },
            format="json",
        )

        self.assertEqual(first.status_code, 200, first.data)
        self.assertEqual(second.status_code, 400)

    def test_invalid_token_is_rejected(self):
        payload = self.create_reset_payload()
        payload["token"] = "invalid-token"

        response = self.client.post(
            self.confirm_url,
            {
                **payload,
                "password": self.new_password,
                "password_confirm": self.new_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_expired_token_is_rejected(self):
        payload = self.create_reset_payload()

        future_time = datetime.now() + timedelta(hours=2)

        with patch.object(
            default_token_generator,
            "_now",
            return_value=future_time,
        ):
            response = self.client.post(
                self.confirm_url,
                {
                    **payload,
                    "password": self.new_password,
                    "password_confirm": self.new_password,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 400)

    def test_password_confirmation_mismatch_is_rejected(self):
        payload = self.create_reset_payload()

        response = self.client.post(
            self.confirm_url,
            {
                **payload,
                "password": self.new_password,
                "password_confirm": self.second_password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_weak_password_is_rejected(self):
        payload = self.create_reset_payload()

        response = self.client.post(
            self.confirm_url,
            {
                **payload,
                "password": "123",
                "password_confirm": "123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_inactive_account_cannot_reset_password(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.client.post(
            self.request_url,
            {"email": self.user.email},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
