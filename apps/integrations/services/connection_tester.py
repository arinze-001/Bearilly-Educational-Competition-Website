
from django.utils import timezone

from apps.integrations.models import IntegrationConnection
from apps.integrations.services.base import IntegrationConnectionError
from apps.integrations.services.registry import test_ai_connection


AI_PROVIDER_SLUGS = {
    "openai",
    "google-gemini",
    "anthropic-claude",
}


def test_connection(connection: IntegrationConnection):
    """
    Test a supported integration and persist its connection status.
    """

    connection.last_tested_at = timezone.now()
    connection.last_error = ""

    try:
        provider_slug = connection.provider.slug

        if provider_slug not in AI_PROVIDER_SLUGS:
            raise IntegrationConnectionError(
                "Connection testing is not yet supported for this provider."
            )

        result = test_ai_connection(connection)

        connection.status = IntegrationConnection.Status.CONNECTED
        connection.save(
            update_fields=[
                "status",
                "last_tested_at",
                "last_error",
                "updated_at",
            ]
        )

        return result

    except IntegrationConnectionError as exc:
        connection.status = IntegrationConnection.Status.ERROR
        connection.last_error = str(exc)

        connection.save(
            update_fields=[
                "status",
                "last_tested_at",
                "last_error",
                "updated_at",
            ]
        )

        return {
            "success": False,
            "message": str(exc),
        }

    except Exception:
        connection.status = IntegrationConnection.Status.ERROR
        connection.last_error = (
            "An unexpected error occurred while testing this connection."
        )

        connection.save(
            update_fields=[
                "status",
                "last_tested_at",
                "last_error",
                "updated_at",
            ]
        )

        return {
            "success": False,
            "message": connection.last_error,
        }
