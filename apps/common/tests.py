
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from apps.common.models import Notification, NotificationLog

User = get_user_model()


class NotificationTestDataMixin:

    def create_user(self, username):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="TestPassword123!",
        )

    def create_notification(self, recipient, **kwargs):
        defaults = {
            "notification_type": Notification.NotificationType.GENERAL,
            "title": "Test Notification",
            "message": "This is a test notification.",
            "action_url": "/dashboard/",
        }
        defaults.update(kwargs)

        return Notification.objects.create(
            recipient=recipient,
            **defaults,
        )


class NotificationModelTests(NotificationTestDataMixin, TestCase):

    def setUp(self):
        self.user = self.create_user("notification_user")

    def test_notification_can_be_created(self):
        notification = self.create_notification(self.user)

        self.assertEqual(notification.recipient, self.user)
        self.assertEqual(notification.title, "Test Notification")
        self.assertFalse(notification.is_read)

    def test_notification_defaults_to_unread(self):
        notification = self.create_notification(self.user)

        self.assertFalse(notification.is_read)
        self.assertIsNone(notification.read_at)

    def test_notification_has_expected_default_type(self):
        notification = self.create_notification(self.user)

        self.assertEqual(
            notification.notification_type,
            Notification.NotificationType.GENERAL,
        )

    def test_notification_log_can_be_created(self):
        notification = self.create_notification(self.user)

        log = NotificationLog.objects.create(
            notification=notification,
        )

        self.assertEqual(log.notification, notification)
        self.assertEqual(log.channel, "IN_APP")
        self.assertEqual(
            log.status,
            NotificationLog.DeliveryStatus.PENDING,
        )

    def test_notification_log_can_record_successful_delivery(self):
        notification = self.create_notification(self.user)

        delivered_at = timezone.now()

        log = NotificationLog.objects.create(
            notification=notification,
            channel="EMAIL",
            status=NotificationLog.DeliveryStatus.SENT,
            provider_reference="EMAIL-001",
            delivered_at=delivered_at,
        )

        self.assertEqual(
            log.status,
            NotificationLog.DeliveryStatus.SENT,
        )
        self.assertEqual(log.provider_reference, "EMAIL-001")
        self.assertIsNotNone(log.delivered_at)

    def test_notification_log_can_record_delivery_failure(self):
        notification = self.create_notification(self.user)

        log = NotificationLog.objects.create(
            notification=notification,
            channel="EMAIL",
            status=NotificationLog.DeliveryStatus.FAILED,
            error_message="Email provider unavailable.",
        )

        self.assertEqual(
            log.status,
            NotificationLog.DeliveryStatus.FAILED,
        )
        self.assertEqual(
            log.error_message,
            "Email provider unavailable.",
        )

    def test_notification_can_have_multiple_delivery_logs(self):
        notification = self.create_notification(self.user)

        NotificationLog.objects.create(
            notification=notification,
            channel="IN_APP",
        )

        NotificationLog.objects.create(
            notification=notification,
            channel="EMAIL",
        )

        self.assertEqual(notification.delivery_logs.count(), 2)

    def test_deleting_notification_deletes_its_delivery_logs(self):
        notification = self.create_notification(self.user)

        log = NotificationLog.objects.create(
            notification=notification,
        )

        notification_id = notification.id
        log_id = log.id

        notification.delete()

        self.assertFalse(
            Notification.objects.filter(id=notification_id).exists()
        )
        self.assertFalse(
            NotificationLog.objects.filter(id=log_id).exists()
        )


class NotificationAPITests(NotificationTestDataMixin, APITestCase):

    def setUp(self):
        self.user = self.create_user("notification_api_user")
        self.other_user = self.create_user("other_notification_user")

        self.notifications_url = "/api/v1/notifications/"

    def test_authenticated_user_can_list_notifications(self):
        self.create_notification(self.user)

        self.client.force_authenticate(user=self.user)

        response = self.client.get(self.notifications_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        results = (
            response.data["results"]
            if isinstance(response.data, dict)
            else response.data
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Test Notification")

    def test_user_only_sees_own_notifications(self):
        self.create_notification(
            self.user,
            title="My Notification",
        )

        self.create_notification(
            self.other_user,
            title="Other User Notification",
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(self.notifications_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        results = (
            response.data["results"]
            if isinstance(response.data, dict)
            else response.data
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "My Notification")

    def test_unauthenticated_user_cannot_list_notifications(self):
        response = self.client.get(self.notifications_url)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_user_can_mark_own_notification_as_read(self):
        notification = self.create_notification(self.user)

        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f"{self.notifications_url}{notification.id}/read/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        notification.refresh_from_db()

        self.assertTrue(notification.is_read)
        self.assertIsNotNone(notification.read_at)

    def test_marking_notification_as_read_is_idempotent(self):
        notification = self.create_notification(self.user)

        self.client.force_authenticate(user=self.user)

        first_response = self.client.patch(
            f"{self.notifications_url}{notification.id}/read/"
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        notification.refresh_from_db()
        original_read_at = notification.read_at

        second_response = self.client.patch(
            f"{self.notifications_url}{notification.id}/read/"
        )

        self.assertEqual(
            second_response.status_code,
            status.HTTP_200_OK,
        )

        notification.refresh_from_db()

        self.assertEqual(notification.read_at, original_read_at)

    def test_user_cannot_mark_another_users_notification_as_read(self):
        notification = self.create_notification(self.other_user)

        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f"{self.notifications_url}{notification.id}/read/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        notification.refresh_from_db()

        self.assertFalse(notification.is_read)
        self.assertIsNone(notification.read_at)

    def test_unknown_notification_returns_404(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f"{self.notifications_url}999999/read/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_unauthenticated_user_cannot_mark_notification_as_read(self):
        notification = self.create_notification(self.user)

        response = self.client.patch(
            f"{self.notifications_url}{notification.id}/read/"
        )

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_notification_read_status_is_not_client_editable(self):
        notification = self.create_notification(self.user)

        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.notifications_url,
            {"is_read": True},
            format="json",
        )

        notification.refresh_from_db()

        self.assertFalse(notification.is_read)
