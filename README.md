# Premium Municipal Reservation System

A secure web application that lets citizens book Theater, Cinema and Sports
sessions offered by the municipality. Built for the **SWE210 Software
Security** course; every authentication, RBAC and encryption decision is
isolated and documented so it can be cited verbatim in the project report.

---

## Tech Stack

| Layer        | Technology                                     |
| ------------ | ---------------------------------------------- |
| Backend      | Python 3.11 + Flask 3 + SQLAlchemy 2           |
| Auth         | Flask-Login + Flask-Bcrypt (Bcrypt hashing)    |
| Encryption   | `cryptography` (AES-256-GCM)                   |
| CSRF / Forms | Flask-WTF                                      |
| i18n         | Flask-Babel (English default + Turkish)        |
| Frontend     | HTML5 + Tailwind CSS (dark / emerald / gold)   |
| Database     | SQLite (dev) / PostgreSQL (prod)               |

## Project Layout

```
.
├── app/
│   ├── __init__.py          # Application factory
│   ├── extensions.py        # Shared Flask extensions
│   ├── models.py            # SQLAlchemy ORM models
│   ├── security/
│   │   ├── hashing.py       # Bcrypt password hashing
│   │   ├── encryption.py    # AES-256-GCM encryption service
│   │   └── rbac.py          # Role-Based Access Control decorators
│   ├── templates/           # Jinja2 templates (next milestone)
│   └── static/              # Tailwind output + assets (next milestone)
├── config.py                # Environment-driven configuration
├── run.py                   # Dev server entry point
├── seed.py                  # DB init + admin/category seeding
├── requirements.txt
└── .env.example
```

## Getting Started

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

copy .env.example .env          # then edit secrets
python seed.py                  # create DB, admin, sample data
python run.py                   # http://127.0.0.1:5000
```

Default credentials (created by `seed.py`):

| Role  | Email                           | Password       |
| ----- | ------------------------------- | -------------- |
| Admin | `administrator@example.com`     | `admin1234`    |
| User  | `citizen@example.com`           | `Citizen!2026` |

> Change both passwords immediately on a real deployment.

## Security Highlights (SWE210 Mapping)

* **Authentication** - `app/security/hashing.py`. Passwords are salted +
  Bcrypt-hashed (cost 12). Plaintext passwords never reach the database.
* **RBAC** - `app/security/rbac.py`. `@role_required` / `@admin_required`
  decorators return HTTP 403 when an unprivileged user hits an admin route
  (e.g. typing `/admin/add_event` directly into the URL bar).
* **Encryption** - `app/security/encryption.py`. Sensitive PII (phone /
  national ID) is encrypted with AES-256-GCM (authenticated encryption,
  random 96-bit nonce per record) before it is persisted; it is decrypted
  only at render time for the authorised viewer.
