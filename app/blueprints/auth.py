"""
Authentication blueprint.

Implements the custom Login / Register / Logout flow required by the
SWE210 brief. All security-critical work is delegated to the helpers in
``app.security`` so this module stays small and easy to review:

    * Passwords are hashed with Bcrypt (see ``security/hashing.py``)
    * Sensitive PII is encrypted with AES-GCM (see ``security/encryption.py``)
    * Session state is managed by Flask-Login

The ``next`` query parameter is sanitised on login to prevent open-redirect
attacks - we accept only relative URLs that share our host.
"""

from urllib.parse import urlparse

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.forms import LoginForm, RegisterForm
from app.i18n import translate
from app.models import User
from app.security.rbac import ROLE_USER

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _is_safe_url(target: str) -> bool:
    """Allow only same-host, relative redirect targets (no scheme switch)."""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(target)
    return test_url.scheme in ("", "http", "https") and ref_url.netloc == (
        test_url.netloc or ref_url.netloc
    )


def _t(key: str) -> str:
    """Locale-aware shortcut for flash messages outside template scope."""
    from flask import session

    locale = session.get("lang", current_app.config["BABEL_DEFAULT_LOCALE"])
    return translate(key, locale)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render the login form and authenticate the submitted credentials."""
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()

        # ``check_password`` is timing-safe (Bcrypt verify). We deliberately
        # use the same flash message for "no such user" and "wrong password"
        # so the API does not leak which emails are registered.
        if user is None or not user.check_password(form.password.data):
            flash(_t("auth.flash.invalid"), "error")
            return render_template("auth/login.html", form=form), 401

        login_user(user)
        flash(_t("auth.flash.logged_in"), "success")

        next_url = request.args.get("next")
        if next_url and _is_safe_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Self-service citizen registration. Always assigns the 'user' role."""
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()

        if User.query.filter_by(email=email).first() is not None:
            flash(_t("auth.flash.email_taken"), "error")
            return render_template("auth/register.html", form=form), 400

        # Encrypt the optional PII (phone / national ID) BEFORE persistence.
        encrypted_pii = ""
        if form.personal_data.data:
            encrypted_pii = current_app.encryption.encrypt(form.personal_data.data)

        user = User(
            full_name=form.full_name.data.strip(),
            email=email,
            role=ROLE_USER,  # Self-registration cannot create admins.
            encrypted_personal_data=encrypted_pii,
        )
        user.set_password(form.password.data)  # Bcrypt hash, never plaintext.

        db.session.add(user)
        db.session.commit()

        flash(_t("auth.flash.registered"), "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Terminate the current session."""
    logout_user()
    flash(_t("auth.flash.logged_out"), "info")
    return redirect(url_for("main.home"))
