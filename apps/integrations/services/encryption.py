
import os

from cryptography.fernet import Fernet, InvalidToken


class IntegrationEncryptionError(Exception):
    """Raised when integration credential encryption or decryption fails."""


def get_fernet():
    """
    Load the persistent encryption key from the environment.
    The key must remain unchanged while encrypted credentials exist.
    """
    key = os.environ.get("BEARILLY_INTEGRATION_ENCRYPTION_KEY")

    if not key:
        raise IntegrationEncryptionError(
            "BEARILLY_INTEGRATION_ENCRYPTION_KEY is missing from the environment."
        )

    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise IntegrationEncryptionError(
            "The BEARILLY integration encryption key is invalid."
        ) from exc


def encrypt_credential(value: str) -> str:
    """Encrypt a credential before storing it."""
    if not isinstance(value, str) or not value:
        raise IntegrationEncryptionError(
            "A non-empty string credential is required."
        )

    try:
        return get_fernet().encrypt(value.encode("utf-8")).decode("utf-8")
    except IntegrationEncryptionError:
        raise
    except Exception as exc:
        raise IntegrationEncryptionError(
            "Could not encrypt the integration credential."
        ) from exc


def decrypt_credential(encrypted_value: str) -> str:
    """Decrypt a stored credential for server-side connector use."""
    if not isinstance(encrypted_value, str) or not encrypted_value:
        raise IntegrationEncryptionError(
            "A valid encrypted credential is required."
        )

    try:
        return get_fernet().decrypt(
            encrypted_value.encode("utf-8")
        ).decode("utf-8")
    except InvalidToken as exc:
        raise IntegrationEncryptionError(
            "Credential decryption failed. Check the encryption key."
        ) from exc
    except IntegrationEncryptionError:
        raise
    except Exception as exc:
        raise IntegrationEncryptionError(
            "Could not decrypt the integration credential."
        ) from exc
