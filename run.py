"""
Development entry point.

Usage:
    python run.py

For production deployments use a real WSGI server (gunicorn, waitress, ...)
pointing at ``app:create_app()``.
"""

from app import create_app

app = create_app()


if __name__ == "__main__":
    # Debug is driven by the active configuration (DevelopmentConfig.DEBUG).
    app.run(host="127.0.0.1", port=5000)
