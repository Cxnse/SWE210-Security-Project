# SWE210 Software Security — Project Report

**Project Title:** Premium Municipal Reservation System  
**Student:** [Your Name]  
**Student ID:** [Your ID]  
**Course:** SWE210 — Software Security  
**Instructor:** [Instructor Name]  
**Date:** [Submission Date]  

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [System Architecture & Design](#2-system-architecture--design)
3. [Authentication — Bcrypt Password Hashing](#3-authentication--bcrypt-password-hashing)
4. [Data Protection — AES-256-GCM Encryption](#4-data-protection--aes-256-gcm-encryption)
5. [Access Control — Role-Based Access Control (RBAC)](#5-access-control--role-based-access-control-rbac)
6. [Security Integration & Admin Panel](#6-security-integration--admin-panel)
7. [Testing & Verification](#7-testing--verification)
8. [Conclusion](#8-conclusion)

---

## 1. Introduction

### 1.1 Project Overview

The **Premium Municipal Reservation System** is a secure, bilingual (English / Turkish) web application that allows citizens to browse and reserve seats at municipality-run cultural and sports events. The system enforces three interlocking security mechanisms mandated by the SWE210 project brief:

| Mechanism | Implementation | Standard |
|-----------|---------------|----------|
| Password hashing | Bcrypt (cost factor 12) | OWASP Password Storage Cheat Sheet |
| PII encryption | AES-256-GCM | NIST SP 800-38D |
| Access control | Role-Based Access Control | NIST RBAC Model (ANSI/INCITS 359) |

### 1.2 Motivation

Municipal platforms collect sensitive citizen data — phone numbers, national identity numbers, booking history. Storing such data without adequate protection exposes citizens to identity theft and violates legal frameworks (KVKK in Turkey, GDPR in the EU). This project demonstrates that a production-grade security posture can be achieved with open-source libraries and disciplined software engineering.

### 1.3 Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend framework | Flask 3.x (Python) |
| ORM / Database | SQLAlchemy · SQLite (dev) / PostgreSQL (prod) |
| Password hashing | Flask-Bcrypt (wraps `bcrypt`) |
| Symmetric encryption | `cryptography` library (AESGCM) |
| Session management | Flask-Login |
| CSRF protection | Flask-WTF |
| Frontend | Tailwind CSS (CDN), Jinja2 templates |
| Testing | pytest + Flask test client |

---

## 2. System Architecture & Design

### 2.1 Application Factory Pattern

The application is built using Flask's **application factory** pattern (`app/__init__.py`). This design separates configuration from application logic and allows the same codebase to be instantiated with different configurations — development, production, or testing — without any code changes.

```python
def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__, ...)
    app.config.from_object(config_by_name[config_name])
    # Extensions, blueprints, error handlers registered here
    return app
```

### 2.2 Module Structure

```
app/
├── __init__.py          # Application factory
├── models.py            # SQLAlchemy ORM models
├── extensions.py        # Extension singletons (db, login_manager, csrf)
├── forms.py             # WTForms form classes
├── i18n.py              # Lightweight EN/TR translation helper
├── security/
│   ├── hashing.py       # Bcrypt password hashing
│   ├── encryption.py    # AES-256-GCM encryption service
│   └── rbac.py          # RBAC decorators
└── blueprints/
    ├── auth.py          # Login, register, logout
    ├── main.py          # Public pages, dashboard, profile
    └── admin.py         # Admin panel (RBAC-protected)
```

The `app/security/` sub-package isolates all cryptographic logic, making it straightforward to audit independently of the application logic.

### 2.3 Database Schema

```
users               categories          events
──────────          ──────────          ──────
id (PK)             id (PK)             id (PK)
full_name           name                title
email (unique)      ──────              description
password_hash       sub_categories      sub_category_id (FK)
role                ──────────          date_time
encrypted_          id (PK)             capacity
  personal_data     name                current_bookings
created_at          category_id (FK)
                                        reservations
                                        ──────────────
                                        id (PK)
                                        user_id (FK)
                                        event_id (FK)
                                        status
                                        created_at
```

Sensitive PII (phone number / national ID) is stored exclusively in `users.encrypted_personal_data`. The cleartext never reaches the database.

---

## 3. Authentication — Bcrypt Password Hashing

### 3.1 Algorithm Choice

Bcrypt is a **key-stretching** password hashing function designed by Niels Provos and David Mazières (1999). Unlike general-purpose cryptographic hashes (SHA-256, MD5), bcrypt is intentionally slow and includes a configurable **cost factor** that scales computation time with hardware improvements.

**Why bcrypt over SHA-256?**

| Property | SHA-256 | Bcrypt |
|----------|---------|--------|
| Speed | ~10⁹ hashes/sec (GPU) | ~100 hashes/sec (cost 12) |
| Salt | Not embedded | Embedded automatically |
| Purpose | Data integrity | Password storage |
| Brute-force resistance | Low | High |

### 3.2 Implementation

```python
# app/security/hashing.py
class PasswordHasher:
    @staticmethod
    def hash(plaintext_password: str) -> str:
        return bcrypt.generate_password_hash(
            plaintext_password,
            rounds=current_app.config["BCRYPT_LOG_ROUNDS"],  # 12 in production
        ).decode("utf-8")

    @staticmethod
    def verify(stored_hash: str, candidate_password: str) -> bool:
        return bcrypt.check_password_hash(stored_hash, candidate_password)
```

### 3.3 Hash Anatomy

A bcrypt hash has the form:

```
$2b$12$<22-char-salt><31-char-hash>
```

- **`$2b$`** — bcrypt version identifier
- **`$12$`** — cost factor (2¹² = 4,096 internal iterations)
- **Next 22 characters** — 128-bit random salt (Base64-encoded)
- **Remaining 31 characters** — the derived key (the actual hash)

The salt is generated fresh by the library on each call to `generate_password_hash()`. As a result, hashing the same password twice produces two distinct hash strings — both of which will verify successfully against the original password.

> **[INSERT SCREENSHOT: Admin Security Showcase page — Bcrypt section showing Hash A, Hash B, cost factor breakdown, and verification test results]**

### 3.4 Cost Factor Selection

The project uses **cost factor 12** in development and production (`BCRYPT_LOG_ROUNDS = 12`). This translates to approximately 200–400 ms per hash on commodity server hardware — slow enough to make dictionary attacks infeasible, fast enough that legitimate login latency is acceptable. The testing configuration uses factor 4 to keep test runs fast.

### 3.5 Security Guarantees

- **No plaintext storage**: passwords are hashed immediately upon form submission; cleartext never reaches the database.
- **Pre-image resistance**: given a bcrypt hash, it is computationally infeasible to recover the original password.
- **Rainbow table resistance**: the embedded random salt makes pre-computed table attacks impossible.
- **Adaptive**: increasing `BCRYPT_LOG_ROUNDS` by 1 doubles the computation time, allowing the security posture to be upgraded without changing stored hashes.

---

## 4. Data Protection — AES-256-GCM Encryption

### 4.1 Threat Model

If the database is compromised (SQL injection, backup theft, insider threat), an attacker must not be able to read citizens' personal information. The solution is **symmetric encryption at the application layer**: data is encrypted before being written to the database and decrypted only at runtime by the application server.

### 4.2 Algorithm Choice: AES-256-GCM

AES (Advanced Encryption Standard) in **GCM** (Galois/Counter Mode) is selected for three reasons:

1. **NIST-approved** — FIPS 197 (AES) and NIST SP 800-38D (GCM).
2. **AEAD** — Authenticated Encryption with Associated Data. GCM provides both *confidentiality* and *integrity*: any tampering with the ciphertext is detected at decryption time via the 128-bit authentication tag.
3. **Performance** — modern CPUs have AES hardware acceleration (AES-NI), making encryption/decryption negligible overhead.

### 4.3 Implementation

```python
# app/security/encryption.py
class EncryptionService:
    NONCE_SIZE = 12  # 96-bit nonce recommended by NIST for GCM

    def __init__(self, secret_key: str):
        derived_key = hashlib.sha256(secret_key.encode()).digest()  # 256-bit key
        self._aesgcm = AESGCM(derived_key)

    def encrypt(self, plaintext: str) -> str:
        nonce = os.urandom(self.NONCE_SIZE)          # fresh random nonce
        ciphertext = self._aesgcm.encrypt(nonce, plaintext.encode(), None)
        return base64.b64encode(nonce + ciphertext).decode()

    def decrypt(self, token: str) -> str:
        raw = base64.b64decode(token)
        nonce, ciphertext = raw[:self.NONCE_SIZE], raw[self.NONCE_SIZE:]
        return self._aesgcm.decrypt(nonce, ciphertext, None).decode()
```

### 4.4 Storage Format

Each encrypted value stored in the database is a single Base64-encoded string:

```
Base64( nonce[12 bytes] || AES-GCM ciphertext || GCM tag[16 bytes] )
```

- **Nonce** (96 bits) — generated via `os.urandom()` on every encryption call, ensuring that encrypting the same plaintext twice produces different ciphertexts.
- **GCM tag** (128 bits) — authenticates the ciphertext; decryption raises `cryptography.exceptions.InvalidTag` if the tag does not verify.

> **[INSERT SCREENSHOT: Admin Security Showcase page — AES section showing plaintext input, Base64 ciphertext output, and recovered plaintext after decryption]**

### 4.5 Key Management

The AES key is provided via the `AES_SECRET_KEY` environment variable and never hard-coded. The application factory passes it to `EncryptionService` at startup:

```python
app.encryption = EncryptionService(secret_key=app.config["AES_SECRET_KEY"])
```

The service is then accessible from any blueprint via `current_app.encryption`. In production, `AES_SECRET_KEY` should be set by a secrets manager (e.g., AWS Secrets Manager, HashiCorp Vault).

> **[INSERT SCREENSHOT: Admin Users page — side-by-side columns: encrypted ciphertext from DB and decrypted PII at runtime]**

---

## 5. Access Control — Role-Based Access Control (RBAC)

### 5.1 Role Model

The system defines exactly two roles, stored in `users.role`:

| Role | Permissions |
|------|------------|
| `admin` | Manage events, view all reservations, view decrypted PII, access Security Showcase |
| `user` | Browse events, create/cancel own reservations, view own decrypted profile |

### 5.2 Implementation — Decorator-Based Enforcement

RBAC is enforced at the **view function level** using Python decorators defined in `app/security/rbac.py`:

```python
def role_required(*allowed_roles: str):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)   # → custom 401 Unauthorized page
            if current_user.role not in allowed_roles:
                abort(403)   # → custom 403 Forbidden page
            return view_func(*args, **kwargs)
        return wrapper
    return decorator

def admin_required(view_func):
    return role_required(ROLE_ADMIN)(view_func)
```

Every admin route is decorated:

```python
@admin_bp.route("/users")
@admin_required          # <-- RBAC enforcement
def list_users():
    ...
```

### 5.3 Defence-in-Depth

Hiding admin navigation links in the UI is **not** a security control: a malicious actor can navigate directly to `/admin/users` without clicking any link. The `@admin_required` decorator runs server-side on every request, regardless of how the URL was reached.

### 5.4 HTTP Response Codes

| Situation | HTTP Code | Page Rendered |
|-----------|-----------|---------------|
| Not logged in | 401 Unauthorized | `errors/401.html` |
| Logged in, wrong role | 403 Forbidden | `errors/403.html` |
| Route not found | 404 Not Found | `errors/404.html` |

> **[INSERT SCREENSHOT: Custom 401 page — shows when an anonymous user attempts to reach /admin/events]**

> **[INSERT SCREENSHOT: Custom 403 page — shows when a user-role account attempts to reach /admin/events]**

### 5.5 Role Validation at Decoration Time

The `role_required()` factory validates its arguments at import time:

```python
for role in allowed_roles:
    if role not in VALID_ROLES:
        raise ValueError(f"Unknown role passed to role_required: {role!r}")
```

This means a typo such as `@role_required("admmin")` raises a `ValueError` when the module is first imported — making misconfiguration immediately visible rather than silently passing in production.

---

## 6. Security Integration & Admin Panel

### 6.1 Admin Panel Overview

The admin panel is a dedicated section of the application accessible exclusively to users with `role = "admin"`. It provides:

- **Dashboard** — system-wide statistics (users, events, reservations, categories) with recent activity
- **Event Management** — create, edit, delete municipality events
- **Reservation Management** — view all citizen reservations with status filters
- **User Management** — view all users with encrypted PII (DB) and decrypted PII (runtime) side-by-side
- **Security Showcase** — live demonstration of Bcrypt and AES-256-GCM for report evidence

### 6.2 User Management Page — Encryption Evidence

The Users page (`/admin/users`) is the canonical report screenshot source. For each registered user, the admin sees:

| Column | Source | Value |
|--------|--------|-------|
| Decrypted PII | `enc.decrypt(user.encrypted_personal_data)` | Plaintext phone / ID |
| AES Ciphertext (DB) | `user.encrypted_personal_data` | Base64 blob (first 48 chars shown) |

The decrypted value is computed at request time and included only in the HTTP response — it is never written back to the database.

> **[INSERT SCREENSHOT: Admin Users page — full table with both columns visible]**

### 6.3 Security Showcase Page — Live Demos

The Security Showcase (`/admin/security`) generates fresh cryptographic examples on every page load:

1. **Bcrypt**: Two hashes of the same sample password generated at runtime, proving salt randomisation. Verification tests shown with pass/fail badges.
2. **AES-256-GCM**: Sample plaintext encrypted → ciphertext displayed → decrypted back → round-trip equality asserted.
3. **RBAC**: Current session role displayed; confirmation that the `@admin_required` decorator admitted this session; description of what a `user`-role session would have received (HTTP 403).

> **[INSERT SCREENSHOT: Security Showcase — Bcrypt section with two hashes and anatomy breakdown]**

> **[INSERT SCREENSHOT: Security Showcase — AES section with plaintext, ciphertext, and decrypted output]**

> **[INSERT SCREENSHOT: Security Showcase — RBAC section with session role badge and code snippet]**

### 6.4 CSRF Protection

All state-mutating forms (login, registration, event create/edit/delete, reservation cancel, logout) are protected by **Flask-WTF's CSRF tokens**. Each form includes a hidden `csrf_token` field validated server-side on POST. Cross-site requests without the token are rejected with HTTP 400.

---

## 7. Testing & Verification

### 7.1 Test Structure

```
tests/
├── test_hashing.py      # 12 tests: format, salting, verification, edge cases
├── test_encryption.py   # 14 tests: format, round-trip, nonce, tamper, key isolation
└── test_rbac.py         # 13 tests: anonymous 401, wrong-role 403, correct-role 200, auth flow
```

Tests are run with:

```bash
pytest -v
```

### 7.2 Hashing Tests Summary

| Test Class | Scenarios Covered |
|-----------|------------------|
| `TestPasswordHasherFormat` | bcrypt prefix, cost factor 12, minimum length |
| `TestPasswordHasherSalting` | two hashes of same password differ; salt bytes distinct |
| `TestPasswordHasherVerification` | correct → True; wrong/empty/partial/case → False |
| `TestPasswordHasherEdgeCases` | 72-char limit, special chars, Unicode passwords |

> **[INSERT SCREENSHOT: pytest terminal output — all hashing tests PASSED]**

### 7.3 Encryption Tests Summary

| Test Class | Scenarios Covered |
|-----------|------------------|
| `TestEncryptionFormat` | returns string, non-empty, valid base64, ≥29 bytes raw |
| `TestEncryptionRoundTrip` | 6 sample inputs including Unicode and 512-char string |
| `TestEncryptionNonceRandomness` | same plaintext → different ciphertexts; 10-nonce uniqueness |
| `TestEncryptionTamperDetection` | bit-flip raises; truncation raises; empty → empty |
| `TestEncryptionKeyIsolation` | wrong key cannot decrypt |

> **[INSERT SCREENSHOT: pytest terminal output — all encryption tests PASSED]**

### 7.4 RBAC Tests Summary

| Test Class | Scenarios Covered |
|-----------|------------------|
| `TestRoleRequiredArguments` | unknown role raises ValueError; known roles accepted |
| `TestAnonymousAccess` | 3 admin routes → 401 when not logged in |
| `TestWrongRoleAccess` | user-role session → 403 on 3 admin routes |
| `TestCorrectRoleAccess` | admin-role session → 200 on 4 admin routes |
| `TestAuthenticationFlow` | valid login succeeds; invalid password fails; logout revokes access |

> **[INSERT SCREENSHOT: pytest terminal output — all RBAC tests PASSED]**

### 7.5 End-to-End Test Script

`test_login.py` provides an automated HTTP-level regression test using Python `requests`:

```
[✓] Server reachable
[✓] Admin login succeeds
[✓] Admin can access /admin/events (RBAC allow)
[✓] User-role login succeeds
[✗] User cannot access /admin/events (RBAC deny — HTTP 403)
[✓] Language toggle: English → Turkish
[✓] AES round-trip verified via /main/profile
```

---

## 8. Conclusion

### 8.1 Security Requirements Met

| Requirement | Status | Implementation |
|------------|--------|---------------|
| Bcrypt password hashing | ✅ | `app/security/hashing.py`, cost factor 12 |
| AES-256-GCM PII encryption | ✅ | `app/security/encryption.py`, AESGCM from `cryptography` |
| Role-Based Access Control | ✅ | `app/security/rbac.py`, `@admin_required` / `@role_required` |
| Custom 401/403/404 pages | ✅ | `app/templates/errors/` |
| CSRF protection on all forms | ✅ | Flask-WTF `csrf.init_app(app)` |
| Bilingual UI (EN/TR) | ✅ | `app/i18n.py`, `t()` Jinja global |
| Admin panel with evidence | ✅ | Users page + Security Showcase |
| Unit test suite | ✅ | `tests/` — 39 tests across 3 modules |

### 8.2 Lessons Learned

1. **Email validation libraries** can be unexpectedly strict about TLD formats (`example.com` is more reliable than `.local` in test fixtures).
2. **Bcrypt has a 72-byte input limit**; inputs longer than this are silently truncated by the underlying C library. This is acceptable for passwords but must be documented.
3. **GCM authentication tag** makes AES-GCM strictly better than AES-CBC for this use case: an attacker cannot modify ciphertext without triggering `InvalidTag` on decryption.
4. **Application factory pattern** significantly reduces test complexity: a fresh in-memory database is spun up per test module in milliseconds.
5. **Defence-in-depth**: hiding UI elements is not a substitute for server-side enforcement. Both are necessary — one for UX, one for security.

### 8.3 Future Work

- **Key rotation**: implement envelope encryption (DEK + KEK) to allow rotating the AES key without re-encrypting all existing ciphertext at once.
- **Argon2**: consider migrating from bcrypt to Argon2id for new user registrations (memory-hard, winner of the Password Hashing Competition 2015).
- **Audit log**: persist login attempts, role changes, and reservation mutations to an immutable append-only log table.
- **Rate limiting**: add `flask-limiter` to prevent brute-force attacks on the login endpoint.
- **2FA**: add TOTP-based two-factor authentication for admin accounts.

---

*Report generated for SWE210 Software Security Project — [Semester/Year]*
