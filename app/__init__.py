"""
Flask application factory.

Builds and configures a fully wired ``Flask`` instance:

    * Loads the requested configuration class (development / production / testing)
    * Initialises every extension (SQLAlchemy, Login, CSRF, Babel, Bcrypt)
    * Registers the AES EncryptionService on the app for blueprint access
    * Wires up i18n locale selection (English default, Turkish optional)
    * Registers blueprints (auth / main / admin) once they are added

Using a factory keeps the import graph clean and makes the application
trivially testable - each test can spin up a fresh app with TestingConfig.
"""

import os

from flask import Flask, request, session
from sqlalchemy import inspect

from app.extensions import csrf, db, login_manager
from app.i18n import translate
from app.security.encryption import EncryptionService
from app.security.hashing import bcrypt
from config import config_by_name


def create_app(config_name: str | None = None) -> Flask:
    """Application factory.

    Parameters
    ----------
    config_name : str, optional
        Key into ``config.config_by_name``. Falls back to the ``FLASK_ENV``
        environment variable, then to ``"development"``.
    """
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static",
    )

    # ------------------------------------------------------------------ #
    # Configuration                                                      #
    # ------------------------------------------------------------------ #
    config_name = config_name or os.getenv("FLASK_ENV", "development")
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))

    # Make sure the instance directory exists.
    # On some serverless platforms the default instance path can be read-only;
    # fall back to /tmp so SQLite-backed demos can still run.
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        tmp_instance = os.path.join("/tmp", "instance")
        os.makedirs(tmp_instance, exist_ok=True)
        app.instance_path = tmp_instance

    # ------------------------------------------------------------------ #
    # Extensions                                                         #
    # ------------------------------------------------------------------ #
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # AES encryption service is attached to the app instance so blueprints
    # can access it via ``current_app.encryption`` without re-deriving keys.
    app.encryption = EncryptionService(secret_key=app.config["AES_SECRET_KEY"])

    # ------------------------------------------------------------------ #
    # Flask-Login user loader                                            #
    # ------------------------------------------------------------------ #
    from app.models import User  # imported here to avoid circular import

    @login_manager.user_loader
    def load_user(user_id: str):
        # ``user_id`` arrives as a string from the session cookie.
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    # ------------------------------------------------------------------ #
    # Database bootstrap (serverless-friendly)                            #
    # ------------------------------------------------------------------ #
    # Create schema automatically if missing (useful on first boot).
    if not app.config.get("TESTING"):
        with app.app_context():
            existing = set(inspect(db.engine).get_table_names())
            if "users" not in existing:
                db.create_all()

    # ------------------------------------------------------------------ #
    # Template globals + i18n helper                                     #
    # ------------------------------------------------------------------ #
    @app.context_processor
    def inject_i18n_helpers():
        """Expose the active locale + supported languages + ``t()`` to templates."""
        locale = _select_locale()
        return {
            "current_locale": locale,
            "supported_languages": app.config["LANGUAGES"],
            "t": lambda key: translate(key, locale),
        }

    # ------------------------------------------------------------------ #
    # Blueprints                                                         #
    # ------------------------------------------------------------------ #
    from app.blueprints.admin import admin_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.main import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # ------------------------------------------------------------------ #
    # Error handlers (custom pages required by the SWE210 RBAC section)  #
    # ------------------------------------------------------------------ #
    from flask import render_template

    @app.errorhandler(401)
    def _unauthorized(_e):
        return render_template("errors/401.html"), 401

    @app.errorhandler(403)
    def _forbidden(_e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def _not_found(_e):
        return render_template("errors/404.html"), 404

    return app


# ---------------------------------------------------------------------------
# i18n locale selection
# ---------------------------------------------------------------------------
def _select_locale() -> str:
    """
    Resolve the active UI locale on every request.

    Priority order:
        1. ``?lang=`` query parameter (used by the language toggle)
        2. ``session['lang']`` set by a previous toggle click
        3. ``Accept-Language`` header from the browser
        4. The configured default ("en")
    """
    from flask import current_app

    supported = current_app.config["LANGUAGES"]

    requested = request.args.get("lang")
    if requested in supported:
        session["lang"] = requested
        return requested

    if session.get("lang") in supported:
        return session["lang"]

    best = request.accept_languages.best_match(supported)
    return best or current_app.config["BABEL_DEFAULT_LOCALE"]
