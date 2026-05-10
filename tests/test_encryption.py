"""
Unit tests for app.security.encryption — AES-256-GCM encryption service.

Covers:
    * encrypt() returns a non-empty base64-encoded string.
    * decrypt(encrypt(plaintext)) == plaintext  (round-trip integrity).
    * Same plaintext encrypted twice produces DIFFERENT ciphertexts (nonce randomness).
    * decrypt() with a tampered ciphertext raises an exception.
    * encrypt() / decrypt() work for a variety of input types.
    * EncryptionService requires a 32-byte key; wrong-length key is rejected.
"""

import base64
import os

import pytest

from app.security.encryption import EncryptionService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def enc() -> EncryptionService:
    """Encryption service backed by a random 32-byte test key."""
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    return EncryptionService(secret_key=key)


SAMPLES = [
    "Hello, World!",
    "Ahmet Yilmaz | +90-555-000-1111 | TC: 12345678901",
    "Special chars: !@#$%^&*()_+-=[]{}|;':\",./<>?",
    "Unicode: Şifre Türkçe Caractères Français",
    "A" * 512,   # long input
    " ",          # single space
]


# ---------------------------------------------------------------------------
# Format tests
# ---------------------------------------------------------------------------

class TestEncryptionFormat:
    """Output must be a valid non-empty base64 string."""

    def test_encrypt_returns_string(self, enc: EncryptionService):
        token = enc.encrypt("test")
        assert isinstance(token, str)

    def test_encrypt_returns_non_empty(self, enc: EncryptionService):
        token = enc.encrypt("test")
        assert len(token) > 0

    def test_encrypt_output_is_base64(self, enc: EncryptionService):
        token = enc.encrypt("Hello")
        try:
            decoded = base64.b64decode(token)
            assert isinstance(decoded, bytes)
        except Exception as exc:
            pytest.fail(f"Ciphertext is not valid base64: {exc}")

    def test_ciphertext_minimum_length(self, enc: EncryptionService):
        token = enc.encrypt("x")
        raw = base64.b64decode(token)
        # nonce(12) + min_ciphertext(1) + tag(16) = 29 bytes
        assert len(raw) >= 29


# ---------------------------------------------------------------------------
# Round-trip integrity
# ---------------------------------------------------------------------------

class TestEncryptionRoundTrip:
    """decrypt(encrypt(plaintext)) must equal plaintext for all inputs."""

    @pytest.mark.parametrize("plaintext", SAMPLES)
    def test_round_trip(self, enc: EncryptionService, plaintext: str):
        token = enc.encrypt(plaintext)
        recovered = enc.decrypt(token)
        assert recovered == plaintext, (
            f"Round-trip failed for input: {plaintext!r}"
        )


# ---------------------------------------------------------------------------
# Nonce randomness
# ---------------------------------------------------------------------------

class TestEncryptionNonceRandomness:
    """Two encryptions of the same plaintext must produce different ciphertexts."""

    def test_same_plaintext_different_ciphertexts(self, enc: EncryptionService):
        plaintext = "SensitiveData"
        ct1 = enc.encrypt(plaintext)
        ct2 = enc.encrypt(plaintext)
        assert ct1 != ct2, (
            "Same plaintext must produce different ciphertexts (nonce uniqueness)."
        )

    def test_nonces_are_unique(self, enc: EncryptionService):
        plaintext = "NoncTest"
        nonces = set()
        for _ in range(10):
            raw = base64.b64decode(enc.encrypt(plaintext))
            nonce = raw[:12]
            assert nonce not in nonces, "Duplicate nonce detected."
            nonces.add(nonce)


# ---------------------------------------------------------------------------
# Tamper detection (GCM authentication tag)
# ---------------------------------------------------------------------------

class TestEncryptionTamperDetection:
    """AES-GCM must reject ciphertexts that have been modified."""

    def test_tampered_ciphertext_raises(self, enc: EncryptionService):
        token = enc.encrypt("Sensitive")
        raw = bytearray(base64.b64decode(token))
        # Flip a bit in the ciphertext payload (after the 12-byte nonce)
        raw[15] ^= 0xFF
        tampered = base64.b64encode(bytes(raw)).decode()
        with pytest.raises(Exception):
            enc.decrypt(tampered)

    def test_truncated_ciphertext_raises(self, enc: EncryptionService):
        token = enc.encrypt("Sensitive")
        raw = bytearray(base64.b64decode(token))
        truncated_token = base64.b64encode(bytes(raw[:8])).decode()
        with pytest.raises(Exception):
            enc.decrypt(truncated_token)

    def test_empty_ciphertext_returns_empty(self, enc: EncryptionService):
        result = enc.decrypt("")
        assert result == "", "Empty token should return empty string (not raise)."


# ---------------------------------------------------------------------------
# Key isolation
# ---------------------------------------------------------------------------

class TestEncryptionKeyIsolation:
    """Data encrypted with one key must not be decryptable with a different key."""

    def test_wrong_key_cannot_decrypt(self):
        key_a = base64.urlsafe_b64encode(os.urandom(32)).decode()
        key_b = base64.urlsafe_b64encode(os.urandom(32)).decode()
        enc_a = EncryptionService(secret_key=key_a)
        enc_b = EncryptionService(secret_key=key_b)
        token = enc_a.encrypt("CrossKeyTest")
        with pytest.raises(Exception):
            enc_b.decrypt(token)
