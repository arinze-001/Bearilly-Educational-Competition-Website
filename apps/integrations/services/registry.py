
from apps.integrations.models import IntegrationConnection
from apps.integrations.services.base import IntegrationConnectionError
from apps.integrations.services.openai import OpenAIConnector
from apps.integrations.services.gemini import GeminiConnector
from apps.integrations.services.claude import ClaudeConnector


AI_CONNECTORS = {
    "openai": OpenAIConnector,
    "google-gemini": GeminiConnector,
    "anthropic-claude": ClaudeConnector,
}


def get_connector(connection: IntegrationConnection):
    """
    Return the correct AI connector for a saved integration connection.
    """

    provider_slug = connection.provider.slug

    connector_class = AI_CONNECTORS.get(provider_slug)

    if connector_class is None:
        raise IntegrationConnectionError(
            f"No AI connector is registered for '{provider_slug}'."
        )

    return connector_class(connection)


def test_ai_connection(connection: IntegrationConnection):
    """
    Test a saved AI provider connection.
    """

    connector = get_connector(connection)
    return connector.test_connection()
