"""
Unit tests for app.security.hashing — Bcrypt password hashing module.

Covers:
    * hash() produces a string in the expected bcrypt format.
    * Two calls with the same password produce DIFFERENT hashes (salt uniqueness).
    * verify() returns True for the correct password.
    * verify() returns False for any wrong password.
    * verify() is safe against empty string inputs.
    * Cost factor 12 is embedded in the hash string.
"""

import pytest

from app.security.hashing import PasswordHasher


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def sample_password() -> str:
    return "SecurePass@2026"


@pytest.fixture()
def sample_hash(sample_password: str) -> str:
    return PasswordHasher.hash(sample_password)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestPasswordHasherFormat:
    """The hash string must conform to the bcrypt $2b$ format."""

    def test_hash_returns_string(self, sample_hash: str):
        assert isinstance(sample_hash, str)

    def test_hash_starts_with_bcrypt_identifier(self, sample_hash: str):
        assert sample_hash.startswith("$2b$"), (
            "Expected bcrypt v2b identifier at start of hash."
        )

    def test_hash_contains_cost_factor_12(self, sample_hash: str):
        assert "$12$" in sample_hash, (
            "Expected cost factor 12 to appear in hash string."
        )

    def test_hash_minimum_length(self, sample_hash: str):
        assert len(sample_hash) >= 60, (
            "Bcrypt hash must be at least 60 characters long."
        )


class TestPasswordHasherSalting:
    """Every call to hash() must embed a unique random salt."""

    def test_same_password_different_hashes(self, sample_password: str):
        hash_a = PasswordHasher.hash(sample_password)
        hash_b = PasswordHasher.hash(sample_password)
        assert hash_a != hash_b, (
            "Two hashes of the same password must differ due to random salt."
        )

    def test_salt_is_embedded_in_hash(self, sample_password: str):
        hash_a = PasswordHasher.hash(sample_password)
        hash_b = PasswordHasher.hash(sample_password)
        # Salt occupies the first 22 chars after the bcrypt header (7 chars).
        # So chars 7..29 are the salt portion.
        salt_a = hash_a[7:29]
        salt_b = hash_b[7:29]
        assert salt_a != salt_b, "Salt portions of two hashes must not match."


class TestPasswordHasherVerification:
    """verify() must correctly accept matching and reject non-matching passwords."""

    def test_verify_correct_password_returns_true(
        self, sample_hash: str, sample_password: str
    ):
        assert PasswordHasher.verify(sample_hash, sample_password) is True

    def test_verify_wrong_password_returns_false(self, sample_hash: str):
        assert PasswordHasher.verify(sample_hash, "WrongPassword!") is False

    def test_verify_empty_candidate_returns_false(self, sample_hash: str):
        assert PasswordHasher.verify(sample_hash, "") is False

    def test_verify_partial_match_returns_false(
        self, sample_hash: str, sample_password: str
    ):
        truncated = sample_password[:-1]
        assert PasswordHasher.verify(sample_hash, truncated) is False

    def test_verify_case_sensitive(
        self, sample_hash: str, sample_password: str
    ):
        upper = sample_password.upper()
        assert PasswordHasher.verify(sample_hash, upper) is False

    def test_verify_is_cross_hash_consistent(self, sample_password: str):
        h1 = PasswordHasher.hash(sample_password)
        h2 = PasswordHasher.hash(sample_password)
        assert PasswordHasher.verify(h1, sample_password) is True
        assert PasswordHasher.verify(h2, sample_password) is True
        assert PasswordHasher.verify(h1, "Other") is False
        assert PasswordHasher.verify(h2, "Other") is False


class TestPasswordHasherEdgeCases:
    """Edge-case inputs must not raise exceptions."""

    def test_hash_long_password(self):
        long_pw = "A" * 72
        h = PasswordHasher.hash(long_pw)
        assert PasswordHasher.verify(h, long_pw) is True

    def test_hash_special_characters(self):
        pw = "!@#$%^&*()_+-=[]{}|;':\",./<>?"
        h = PasswordHasher.hash(pw)
        assert PasswordHasher.verify(h, pw) is True

    def test_hash_unicode_password(self):
        pw = "Şifre@2026Türkçe"
        h = PasswordHasher.hash(pw)
        assert PasswordHasher.verify(h, pw) is True
