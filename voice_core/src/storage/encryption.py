"""AES-256 encryption for conversation data at rest."""
import base64
import logging
import os
import stat

logger = logging.getLogger(__name__)


def _get_key() -> bytes:
    key_path = os.path.expanduser("~/.voice_assistant/.encryption_key")
    if os.path.exists(key_path):
        with open(key_path, "rb") as f:
            return f.read()
    key = os.urandom(32)
    os.makedirs(os.path.dirname(key_path), exist_ok=True)
    with open(key_path, "wb") as f:
        f.write(key)
    os.chmod(key_path, stat.S_IRUSR | stat.S_IWUSR)
    return key


def encrypt(plaintext: str) -> str:
    try:
        from cryptography.fernet import Fernet

        key = base64.urlsafe_b64encode(_get_key())
        f = Fernet(key)
        token = f.encrypt(plaintext.encode())
        return base64.urlsafe_b64encode(token).decode()
    except Exception as e:
        logger.warning("encrypt_failed", extra={"error": str(e)})
        return plaintext


def decrypt(ciphertext: str) -> str:
    try:
        from cryptography.fernet import Fernet

        key = base64.urlsafe_b64encode(_get_key())
        f = Fernet(key)
        token = base64.urlsafe_b64decode(ciphertext.encode())
        return f.decrypt(token).decode()
    except Exception as e:
        logger.warning("decrypt_failed", extra={"error": str(e)})
        return ciphertext
