"""
Flask extension singletons.

Every extension is instantiated once here and bound to the Flask app
inside the application factory (see ``app/__init__.py``). Keeping the
instances at module level avoids circular imports between blueprints,
models and security helpers.
"""

from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# ORM - shared across models and blueprints.
db = SQLAlchemy()

# Authentication session manager - drives ``current_user``.
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"

# CSRF protection for every state-changing form submission.
csrf = CSRFProtect()
