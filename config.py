"""
Application configuration module.

Loads environment variables from a local ``.env`` file (if present) and
exposes configuration classes used by the Flask application factory.

Keeping configuration isolated in this module makes it easy to:
  * swap between development (SQLite) and production (PostgreSQL) databases,
  * inject secrets via environment variables (12-factor app style),
  * unit-test the application with a dedicated TestingConfig.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve the project root so that relative paths (e.g. SQLite file) work
# regardless of the directory from which the application is launched.
BASE_DIR = Path(__file__).resolve().parent

# Load variables from the .env file at project root, if it exists.
load_dotenv(BASE_DIR / ".env")


class BaseConfig:
    """Common configuration shared by every environment."""

    # ----- Flask core -------------------------------------------------------
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")

    # ----- SQLAlchemy -------------------------------------------------------
    _raw_db_url = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'app.db'}")
    # Vercel/Neon commonly provide "postgres://..." or "postgresql://...".
    # Force the psycopg (v3) driver so SQLAlchemy doesn't look for psycopg2.
    if _raw_db_url.startswith("postgres://"):
        _raw_db_url = "postgresql+psycopg://" + _raw_db_url[len("postgres://") :]
    elif _raw_db_url.startswith("postgresql://") and "postgresql+" not in _raw_db_url.split("://", 1)[0]:
        _raw_db_url = "postgresql+psycopg://" + _raw_db_url[len("postgresql://") :]
    SQLALCHEMY_DATABASE_URI = _raw_db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ----- Security ---------------------------------------------------------
    # Bcrypt cost factor (log rounds). 12 is a sane modern default that
    # balances security and login latency on commodity hardware.
    BCRYPT_LOG_ROUNDS = 12

    # AES-GCM key for the EncryptionService. MUST be set in production.
    AES_SECRET_KEY = os.getenv("AES_SECRET_KEY", "")

    # ----- Internationalization (i18n) --------------------------------------
    LANGUAGES = ["en", "tr"]
    BABEL_DEFAULT_LOCALE = os.getenv("DEFAULT_LANGUAGE", "en")
    BABEL_DEFAULT_TIMEZONE = "UTC"
    BABEL_TRANSLATION_DIRECTORIES = str(BASE_DIR / "app" / "translations")

    # ----- Session / cookie hardening --------------------------------------
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SESSION_COOKIE_SECURE = False  # Allow HTTP in local dev


class ProductionConfig(BaseConfig):
    DEBUG = False
    # Force HTTPS-only cookies in production deployments.
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    BCRYPT_LOG_ROUNDS = 4  # Faster hashing for unit tests.
    AES_SECRET_KEY = os.getenv("AES_SECRET_KEY", "test-aes-key-for-unit-tests-only")


# Lookup table consumed by the application factory.
config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
