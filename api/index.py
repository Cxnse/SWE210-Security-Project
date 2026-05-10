from __future__ import annotations

import os

from app import create_app

# Ensure we run with production config on Vercel unless overridden.
os.environ.setdefault("FLASK_ENV", "production")

app = create_app(os.environ.get("FLASK_ENV"))

