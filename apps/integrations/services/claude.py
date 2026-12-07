
from apps.integrations.services.base import (
    BaseIntegrationConnector,
    IntegrationConnectionError,
)


class ClaudeConnector(BaseIntegrationConnector):
    """Connector for the Anthropic Claude API."""

    base_url = "https://api.anthropic.com/v1"

    def get_headers(self):
        api_key = self.credentials.get("api_key")

        if not api_key:
            raise IntegrationConnectionError(
                "Anthropic API key is missing."
            )

        return {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def test_connection(self):
        response = self.request(
            "GET",
            f"{self.base_url}/models",
            headers=self.get_headers(),
            params={"limit": 1},
        )

        try:
            result = response.json()
        except ValueError as exc:
            raise IntegrationConnectionError(
                "Anthropic returned an invalid response."
            ) from exc

        if not isinstance(result, dict) or "data" not in result:
            raise IntegrationConnectionError(
                "Anthropic returned an unexpected response."
            )

        return {
            "success": True,
            "message": "Anthropic Claude connection successful.",
            "provider": "Anthropic Claude",
            "models_available": len(result["data"]),
        }
