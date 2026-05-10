"""
Role-Based Access Control (RBAC).

The application defines exactly two roles:

    * ``admin`` - manages facilities, events and views all reservations.
    * ``user``  - can create and cancel only their own reservations.

This module provides decorators that guard Flask view functions. Centralising
the checks here ensures a single, audit-friendly enforcement point - no
endpoint can accidentally skip the role check.

Defence-in-depth note
---------------------
Hiding admin links in the UI is **not** a security control: an attacker can
type ``/admin/...`` directly into the address bar. These decorators run on
the server for every request and return HTTP 403 Forbidden when the caller
lacks the required role.
"""

from functools import wraps

from flask import abort
from flask_login import current_user


# Canonical role identifiers - referenced from models, forms and templates.
ROLE_ADMIN = "admin"
ROLE_USER = "user"
VALID_ROLES = frozenset({ROLE_ADMIN, ROLE_USER})


def role_required(*allowed_roles: str):
    """
    Decorator factory that restricts a view to the given roles.

    Behaviour:
        * Anonymous visitor          -> HTTP 401 Unauthorized
        * Authenticated, wrong role  -> HTTP 403 Forbidden
        * Authenticated, right role  -> view executes normally

    Usage::

        @bp.route("/admin/events/new")
        @role_required(ROLE_ADMIN)
        def create_event():
            ...
    """

    # Validate decorator arguments at import time so typos surface early.
    for role in allowed_roles:
        if role not in VALID_ROLES:
            raise ValueError(f"Unknown role passed to role_required: {role!r}")

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in allowed_roles:
                abort(403)
            return view_func(*args, **kwargs)

        return wrapper

    return decorator


def admin_required(view_func):
    """Convenience shortcut equivalent to ``role_required(ROLE_ADMIN)``."""
    return role_required(ROLE_ADMIN)(view_func)
