
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.integrations.models import (
    IntegrationProvider,
    IntegrationConnection,
    AutomationWorkflow,
    WorkflowExecution,
)
from apps.integrations.services.base import IntegrationConnectionError
from apps.integrations.services.encryption import (
    encrypt_credential,
    decrypt_credential,
)


User = get_user_model()


class IntegrationEncryptionTests(APITestCase):

    def test_credentials_are_encrypted_and_decrypted(self):
        original = "test-api-secret-123"

        encrypted = encrypt_credential(original)

        self.assertNotEqual(encrypted, original)
        self.assertEqual(decrypt_credential(encrypted), original)


class IntegrationAPITests(APITestCase):

    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="integration_admin",
            email="integration-admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
        )

        self.student_user = User.objects.create_user(
            username="integration_student",
            email="integration-student@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        self.provider = IntegrationProvider.objects.create(
            name="Test AI Provider",
            slug="test-ai-provider",
            category="AI",
        )

    def test_admin_can_list_providers(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.get(
            reverse("integration-provider-list")
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_student_cannot_access_integrations(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(
            reverse("integration-provider-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_create_provider(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.post(
            reverse("integration-provider-list"),
            {
                "name": "Test Email Provider",
                "slug": "test-email-provider",
                "category": "EMAIL",
                "description": "Provider used for API testing.",
                "is_available": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            IntegrationProvider.objects.filter(
                slug="test-email-provider"
            ).exists()
        )

    def test_connection_credentials_are_never_returned(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.post(
            reverse("integration-connection-list"),
            {
                "provider": self.provider.id,
                "name": "Test AI Connection",
                "authentication_type": "API_KEY",
                "credentials": {
                    "api_key": "test-secret-key"
                },
                "configuration": {},
                "is_active": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertNotIn("credentials", response.data)
        self.assertNotIn("encrypted_credentials", response.data)

        connection = IntegrationConnection.objects.get(
            name="Test AI Connection"
        )

        self.assertNotIn(
            "test-secret-key",
            connection.encrypted_credentials,
        )

        self.assertEqual(
            connection.get_credentials()["api_key"],
            "test-secret-key",
        )

    def test_execution_history_is_read_only(self):
        self.client.force_authenticate(user=self.admin_user)

        workflow = AutomationWorkflow.objects.create(
            name="Test Workflow",
            trigger_event="student.registered",
            status="DRAFT",
            created_by=self.admin_user,
        )

        WorkflowExecution.objects.create(
            workflow=workflow,
            trigger_data={"student_id": 1},
        )

        response = self.client.post(
            reverse("workflow-execution-list"),
            {
                "workflow": workflow.id,
                "trigger_data": {},
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )


class IntegrationConnectionTestingTests(APITestCase):

    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="connection_admin",
            email="connection-admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
        )

        self.student_user = User.objects.create_user(
            username="connection_student",
            email="connection-student@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        self.provider = IntegrationProvider.objects.create(
            name="OpenAI",
            slug="openai",
            category="AI",
        )

        self.connection = IntegrationConnection.objects.create(
            provider=self.provider,
            name="OpenAI Test Connection",
            authentication_type="API_KEY",
            is_active=True,
            created_by=self.admin_user,
        )

        self.connection.set_credentials({
            "api_key": "mock-openai-api-key",
        })

        self.connection.save()

        self.endpoint = reverse(
            "integration-connection-test-connection",
            args=[self.connection.id],
        )

    @patch(
        "apps.integrations.services.connection_tester.test_ai_connection"
    )
    def test_admin_can_test_successful_ai_connection(
        self,
        mock_test_ai_connection,
    ):
        self.client.force_authenticate(user=self.admin_user)

        mock_test_ai_connection.return_value = {
            "success": True,
            "message": "OpenAI connection successful.",
            "provider": "OpenAI",
            "models_available": 10,
        }

        response = self.client.post(self.endpoint, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.connection.refresh_from_db()

        self.assertEqual(
            self.connection.status,
            IntegrationConnection.Status.CONNECTED,
        )

        self.assertIsNotNone(self.connection.last_tested_at)
        self.assertEqual(self.connection.last_error, "")

    @patch(
        "apps.integrations.services.connection_tester.test_ai_connection"
    )
    def test_failed_ai_connection_updates_error_status(
        self,
        mock_test_ai_connection,
    ):
        self.client.force_authenticate(user=self.admin_user)

        mock_test_ai_connection.side_effect = IntegrationConnectionError(
            "OpenAI API key is invalid."
        )

        response = self.client.post(self.endpoint, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_502_BAD_GATEWAY,
        )

        self.connection.refresh_from_db()

        self.assertEqual(
            self.connection.status,
            IntegrationConnection.Status.ERROR,
        )

        self.assertIsNotNone(self.connection.last_tested_at)

        self.assertEqual(
            self.connection.last_error,
            "OpenAI API key is invalid.",
        )

    def test_student_cannot_test_ai_connection(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.post(self.endpoint, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_unsupported_provider_cannot_be_marked_connected(self):
        self.client.force_authenticate(user=self.admin_user)

        self.connection.provider.slug = "unsupported-provider"
        self.connection.provider.save(update_fields=["slug"])

        response = self.client.post(self.endpoint, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_502_BAD_GATEWAY,
        )

        self.connection.refresh_from_db()

        self.assertEqual(
            self.connection.status,
            IntegrationConnection.Status.ERROR,
        )
