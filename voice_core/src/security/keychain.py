from __future__ import annotations
"""API key encryption via macOS keychain."""
import logging

logger = logging.getLogger(__name__)

SERVICE_NAME = "voice-assistant"


def store_secret(key: str, value: str) -> bool:
    try:
        import keyring
        keyring.set_password(SERVICE_NAME, key, value)
        logger.info("secret_stored", extra={"key": key})
        return True
    except Exception as e:
        logger.warning("keychain_store_failed", extra={"error": str(e)})
        return False


def get_secret(key: str) -> str | None:
    try:
        import keyring
        return keyring.get_password(SERVICE_NAME, key)
    except Exception as e:
        logger.warning("keychain_get_failed", extra={"error": str(e)})
        return None


def delete_secret(key: str) -> bool:
    try:
        import keyring
        keyring.delete_password(SERVICE_NAME, key)
        return True
    except Exception as e:
        logger.warning("keychain_delete_failed", extra={"error": str(e)})
        return False
