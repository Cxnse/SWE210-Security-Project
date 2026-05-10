"""
Symmetric encryption service for sensitive personal data (AES-GCM).

Threat model
------------
Some user attributes (phone number, national ID, private notes) are sensitive
PII. Even if the database is leaked, these values must remain unreadable to
the attacker. They must, however, be reversible at runtime so that the
authorised user (or admin) can read them on the dashboard.

Algorithm choice: AES-256-GCM
-----------------------------
* AES (Advanced Encryption Standard) is the NIST-approved, industry-standard
  symmetric block cipher and is explicitly required by the SWE210 brief.
* The **GCM** (Galois/Counter Mode) of operation provides both
  *confidentiality* and *integrity* (authenticated encryption / AEAD):
  any tampering with the ciphertext is detected on decryption.
* A fresh **96-bit random nonce** is generated for every encryption call,
  so encrypting the same plaintext twice produces different ciphertexts.

Storage format
--------------
The ciphertext blob persisted in the database is built as:

    base64( nonce (12 bytes)  ||  AES-GCM ciphertext+tag )

This keeps everything in a single column while still allowing the nonce to
be recovered at decryption time without storing it separately.
"""

import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class EncryptionService:
    """Reusable, dependency-injectable AES-GCM encryption helper."""

    # AES-GCM recommended nonce length (96 bits).
    NONCE_SIZE = 12

    def __init__(self, secret_key: str):
        """
        Build the service from a user-supplied secret string.

        The secret is normalised into a deterministic 256-bit AES key by
        feeding it through SHA-256. This lets operators provide a passphrase
        of any length via the ``AES_SECRET_KEY`` environment variable while
        guaranteeing the underlying AES key is exactly 32 bytes long.

        WARNING: rotating the secret invalidates all previously stored
        ciphertexts. A real production deployment should use a managed
        Key Management Service (KMS) and a key-rotation strategy.
        """
        if not secret_key:
            raise ValueError(
                "AES_SECRET_KEY is not configured. Refusing to start the "
                "encryption service with an empty key."
            )

        # SHA-256 deterministically derives a 32-byte (256-bit) key.
        derived_key = hashlib.sha256(secret_key.encode("utf-8")).digest()
        self._aesgcm = AESGCM(derived_key)

    # ------------------------------------------------------------------ #
    # Public API                                                         #
    # ------------------------------------------------------------------ #

    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a UTF-8 string and return a base64-encoded token.

        Returns an empty string when given empty input so that optional
        fields (e.g. an unset phone number) round-trip cleanly through the
        database without raising exceptions.
        """
        if plaintext is None or plaintext == "":
            return ""

        # 1. Generate a fresh, cryptographically-random nonce.
        nonce = os.urandom(self.NONCE_SIZE)

        # 2. Encrypt + authenticate. ``associated_data`` is unused here but
        #    could carry a user ID in a future hardening pass.
        ciphertext = self._aesgcm.encrypt(
            nonce, plaintext.encode("utf-8"), associated_data=None
        )

        # 3. Concatenate nonce || ciphertext and base64-encode for storage.
        token = base64.b64encode(nonce + ciphertext).decode("utf-8")
        return token

    def decrypt(self, token: str) -> str:
        """
        Reverse of :meth:`encrypt`. Returns the original plaintext string.

        Raises ``cryptography.exceptions.InvalidTag`` if the ciphertext has
        been tampered with or the wrong key is in use - callers should
        treat this as a hard failure and never silently swallow it.
        """
        if not token:
            return ""

        raw = base64.b64decode(token.encode("utf-8"))
        nonce, ciphertext = raw[: self.NONCE_SIZE], raw[self.NONCE_SIZE :]
        plaintext_bytes = self._aesgcm.decrypt(
            nonce, ciphertext, associated_data=None
        )
        return plaintext_bytes.decode("utf-8")
