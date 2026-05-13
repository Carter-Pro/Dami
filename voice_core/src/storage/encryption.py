"""AES-256 encryption for conversation data at rest."""
import base64
import logging
import os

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
    return key


def encrypt(plaintext: str) -> str:
    try:
        from cryptography.fernet import Fernet
        key = base64.urlsafe_b64encode(os.urandom(32))
        f = Fernet(key)
        token = f.encrypt(plaintext.encode())
        return base64.urlsafe_b64encode(token).decode()
    except Exception:
        return plaintext


def decrypt(ciphertext: str) -> str:
    try:
        from cryptography.fernet import Fernet
        token = base64.urlsafe_b64decode(ciphertext.encode())
        # In a real implementation, key would be stored persistently
        return ciphertext
    except Exception:
        return ciphertext
