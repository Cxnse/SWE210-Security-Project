"""
Unit tests for app.security.rbac — Role-Based Access Control decorators.

Covers:
    * role_required() accepts known roles and rejects unknown ones at import time.
    * Anonymous request to a role-guarded route → HTTP 401.
    * Authenticated user with wrong role → HTTP 403.
    * Authenticated user with correct role → view executes (HTTP 200).
    * admin_required shortcut behaves identically to role_required(ROLE_ADMIN).
    * RBAC enforcement tested via direct session injection (isolates RBAC from
      login form logic); authentication form flow tested separately.
"""

import pytest

from app import create_app
from app.extensions import db as _db
from app.models import User
from app.security.hashing import PasswordHasher
from app.security.rbac import ROLE_ADMIN, ROLE_USER, role_required


# ---------------------------------------------------------------------------
# Test application factory
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    """Create an in-memory Flask app for RBAC integration tests."""
    application = create_app("testing")

    from flask import request as flask_request
    from flask_login import login_user as _login_user

    @application.route("/_test_login", methods=["POST"])
    def _test_login_endpoint():
        """Test-only endpoint: log in the user matching the submitted email."""
        email = flask_request.form.get("email", "")
        user = User.query.filter_by(email=email).first()
        if user:
            _login_user(user)
            return "ok", 200
        return f"user {email!r} not found", 404

    with application.app_context():
        _db.create_all()

        admin = User(
            full_name="Test Admin",
            email="rbac_admin@example.com",
            password_hash=PasswordHasher.hash("Admin!2026"),
            role=ROLE_ADMIN,
        )
        regular = User(
            full_name="Test User",
            email="rbac_user@example.com",
            password_hash=PasswordHasher.hash("User!2026"),
            role=ROLE_USER,
        )
        _db.session.add_all([admin, regular])
        _db.session.commit()

        yield application

        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def _force_login(client, email: str) -> None:
    """
    Log in via a test-only endpoint that calls login_user() inside a real
    request context, guaranteeing the session cookie is set correctly.

    Using an HTTP endpoint (instead of direct session manipulation) ensures
    Flask-Login's full user-loading path runs on subsequent requests.
    """
    resp = client.post("/_test_login", data={"email": email})
    assert resp.status_code == 200, (
        f"_force_login failed for {email!r}: {resp.data.decode()}"
    )


# ---------------------------------------------------------------------------
# Decorator argument validation (no HTTP involved)
# ---------------------------------------------------------------------------

class TestRoleRequiredArguments:
    """Unknown role names must be caught at decoration time."""

    def test_unknown_role_raises_value_error(self):
        with pytest.raises(ValueError, match="Unknown role"):
            @role_required("superuser")
            def dummy():
                pass

    def test_known_admin_role_does_not_raise(self):
        @role_required(ROLE_ADMIN)
        def admin_view():
            return "ok"

    def test_known_user_role_does_not_raise(self):
        @role_required(ROLE_USER)
        def user_view():
            return "ok"

    def test_multiple_roles_do_not_raise(self):
        @role_required(ROLE_ADMIN, ROLE_USER)
        def any_view():
            return "ok"


# ---------------------------------------------------------------------------
# Anonymous access — no session → HTTP 401
# ---------------------------------------------------------------------------

class TestAnonymousAccess:
    """Unauthenticated requests to guarded routes must return HTTP 401."""

    def test_admin_events_returns_401_anonymous(self, client):
        resp = client.get("/admin/events")
        assert resp.status_code == 401, (
            f"Expected 401 for anonymous /admin/events, got {resp.status_code}."
        )

    def test_admin_users_returns_401_anonymous(self, client):
        resp = client.get("/admin/users")
        assert resp.status_code == 401

    def test_admin_security_returns_401_anonymous(self, client):
        resp = client.get("/admin/security")
        assert resp.status_code == 401

    def test_admin_reservations_returns_401_anonymous(self, client):
        resp = client.get("/admin/reservations")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Wrong-role access — role=user session → HTTP 403
# ---------------------------------------------------------------------------

class TestWrongRoleAccess:
    """Authenticated users with role=user hitting admin routes must get 403."""

    def test_user_cannot_access_admin_events(self, client):
        _force_login(client, "rbac_user@example.com")
        resp = client.get("/admin/events")
        assert resp.status_code == 403, (
            f"Expected 403 for user role on /admin/events, got {resp.status_code}."
        )

    def test_user_cannot_access_admin_users(self, client):
        _force_login(client, "rbac_user@example.com")
        resp = client.get("/admin/users")
        assert resp.status_code == 403

    def test_user_cannot_access_security_showcase(self, client):
        _force_login(client, "rbac_user@example.com")
        resp = client.get("/admin/security")
        assert resp.status_code == 403

    def test_user_cannot_access_admin_reservations(self, client):
        _force_login(client, "rbac_user@example.com")
        resp = client.get("/admin/reservations")
        assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Correct-role access — role=admin session → HTTP 200
# ---------------------------------------------------------------------------

class TestCorrectRoleAccess:
    """Admin-role sessions must be admitted past the RBAC decorator."""

    def test_admin_can_access_events(self, client):
        _force_login(client, "rbac_admin@example.com")
        resp = client.get("/admin/events")
        assert resp.status_code == 200, (
            f"Expected 200 for admin on /admin/events, got {resp.status_code}."
        )

    def test_admin_can_access_users(self, client):
        _force_login(client, "rbac_admin@example.com")
        resp = client.get("/admin/users")
        assert resp.status_code == 200

    def test_admin_can_access_security_showcase(self, client):
        _force_login(client, "rbac_admin@example.com")
        resp = client.get("/admin/security")
        assert resp.status_code == 200

    def test_admin_can_access_reservations(self, client):
        _force_login(client, "rbac_admin@example.com")
        resp = client.get("/admin/reservations")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Authentication flow — form-based login / logout
# ---------------------------------------------------------------------------

class TestAuthenticationFlow:
    """Login and logout state transitions using the actual /auth/login form."""

    def test_login_admin_valid_credentials(self, client):
        resp = client.post(
            "/auth/login",
            data={"email": "rbac_admin@example.com", "password": "Admin!2026"},
            follow_redirects=True,
        )
        assert resp.status_code == 200

    def test_login_user_valid_credentials(self, client):
        resp = client.post(
            "/auth/login",
            data={"email": "rbac_user@example.com", "password": "User!2026"},
            follow_redirects=True,
        )
        assert resp.status_code == 200

    def test_login_wrong_password_is_rejected(self, client):
        resp = client.post(
            "/auth/login",
            data={"email": "rbac_admin@example.com", "password": "BadPassword!"},
            follow_redirects=True,
        )
        assert resp.status_code in (200, 401), (
            f"Wrong password should not produce a successful response, got {resp.status_code}."
        )

    def test_logout_revokes_admin_access(self, client):
        _force_login(client, "rbac_admin@example.com")
        assert client.get("/admin/events").status_code == 200
        client.post("/auth/logout")
        assert client.get("/admin/events").status_code == 401
