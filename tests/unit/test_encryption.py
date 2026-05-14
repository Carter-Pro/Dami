"""Unit tests for AES-256 encryption module."""
import pytest
from voice_core.src.storage.encryption import encrypt, decrypt


class TestEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        plaintext = "Hello, \u4f60\u597d\u4e16\u754c!"
        ciphertext = encrypt(plaintext)
        assert ciphertext != plaintext
        result = decrypt(ciphertext)
        assert result == plaintext

    def test_encrypt_produces_different_output(self):
        plaintext = "test"
        c1 = encrypt(plaintext)
        c2 = encrypt(plaintext)
        # Same plaintext should produce different ciphertext (Fernet includes timestamp)
        assert c1 != c2

    def test_decrypt_tampered_data_returns_original(self):
        # decrypt returns original on failure
        result = decrypt("not-valid-base64!!!")
        assert result == "not-valid-base64!!!"

    def test_encrypt_empty_string(self):
        result = encrypt("")
        assert result != ""
        assert decrypt(result) == ""

    def test_encrypt_unicode_text(self):
        text = "\u4e2d\u6587\u6d4b\u8bd5 \U0001f60a mixed content"
        ciphertext = encrypt(text)
        assert decrypt(ciphertext) == text
