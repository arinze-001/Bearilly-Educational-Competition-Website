
from apps.integrations.services.base import (
    BaseIntegrationConnector,
    IntegrationConnectionError,
)


class GeminiConnector(BaseIntegrationConnector):
    """Connector for the Google Gemini API."""

    base_url = "https://generativelanguage.googleapis.com/v1beta"

    def get_headers(self):
        api_key = self.credentials.get("api_key")

        if not api_key:
            raise IntegrationConnectionError(
                "Google Gemini API key is missing."
            )

        return {
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
        }

    def test_connection(self):
        response = self.request(
            "GET",
            f"{self.base_url}/models",
            headers=self.get_headers(),
        )

        try:
            result = response.json()
        except ValueError as exc:
            raise IntegrationConnectionError(
                "Google Gemini returned an invalid response."
            ) from exc

        if not isinstance(result, dict) or "models" not in result:
            raise IntegrationConnectionError(
                "Google Gemini returned an unexpected response."
            )

        return {
            "success": True,
            "message": "Google Gemini connection successful.",
            "provider": "Google Gemini",
            "models_available": len(result["models"]),
        }
