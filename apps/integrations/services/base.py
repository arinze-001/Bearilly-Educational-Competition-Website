
import requests

from apps.integrations.models import IntegrationConnection
from apps.integrations.services.encryption import (
    IntegrationEncryptionError,
)


class IntegrationConnectionError(Exception):
    """Raised when an external integration request fails."""


class BaseIntegrationConnector:
    """
    Shared foundation for BEARILLY external service connectors.
    """

    timeout = (10, 30)

    def __init__(self, connection: IntegrationConnection):
        self.connection = connection

        if not connection.is_active:
            raise IntegrationConnectionError(
                "This integration connection is inactive."
            )

        try:
            self.credentials = connection.get_credentials()
        except IntegrationEncryptionError as exc:
            raise IntegrationConnectionError(
                "Unable to securely retrieve integration credentials."
            ) from exc

        if not isinstance(self.credentials, dict):
            raise IntegrationConnectionError(
                "Integration credentials must be a dictionary."
            )

        self.configuration = connection.configuration or {}

    def request(
        self,
        method,
        url,
        *,
        headers=None,
        params=None,
        json=None,
        data=None,
    ):
        """
        Send an authenticated HTTP request.

        Never include credentials or raw provider responses in
        raised exception messages.
        """

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers or {},
                params=params,
                json=json,
                data=data,
                timeout=self.timeout,
            )

            response.raise_for_status()
            return response

        except requests.Timeout as exc:
            raise IntegrationConnectionError(
                "The external integration request timed out."
            ) from exc

        except requests.HTTPError as exc:
            status_code = (
                exc.response.status_code
                if exc.response is not None
                else "unknown"
            )

            raise IntegrationConnectionError(
                f"The external provider returned HTTP status {status_code}."
            ) from exc

        except requests.RequestException as exc:
            raise IntegrationConnectionError(
                "Unable to communicate with the external provider."
            ) from exc
