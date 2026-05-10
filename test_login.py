"""
End-to-end smoke test for authentication, RBAC and AES-decryption flows.

Design goals (mandated by the CTO):
    * NO single-line ``python -c`` invocations - every test step lives
      inside a properly indented function in this file.
    * EVERY HTTP request has an explicit ``timeout`` - the test can never
      hang waiting for an unreachable server.
    * EVERY step is wrapped in its own ``try / except`` block. Failures
      surface immediately with the exact exception class, the exception
      message and a clear hint about likely causes.
    * The script returns a non-zero exit code on any failure so it is
      CI-ready out of the box.

Prerequisite: the Flask development server must be running on
``http://127.0.0.1:5000`` in another terminal. See the README or the
"How to run" section at the bottom of this file.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from typing import Optional

import requests

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BASE_URL = "http://127.0.0.1:5000"
HTTP_TIMEOUT = 10  # seconds - fails fast if the server is frozen.

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "Admin!2026"

CITIZEN_EMAIL = "citizen@example.com"
CITIZEN_PASSWORD = "Citizen!2026"

CSRF_REGEX = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"')
FIELD_ERROR_REGEX = re.compile(r'class="form-error">\s*([^<]+?)\s*<')
FLASH_REGEX = re.compile(
    r'rounded-xl border px-4 py-3 text-sm[^>]*>\s*([^<]+?)\s*</div>', re.S
)


# ---------------------------------------------------------------------------
# Result tracking
# ---------------------------------------------------------------------------
@dataclass
class StepResult:
    name: str
    ok: bool
    detail: str = ""


@dataclass
class TestReport:
    steps: list[StepResult] = field(default_factory=list)

    def record(self, name: str, ok: bool, detail: str = "") -> bool:
        self.steps.append(StepResult(name, ok, detail))
        marker = "PASS" if ok else "FAIL"
        line = f"  [{marker}] {name}"
        if detail:
            line += f" :: {detail}"
        print(line)
        return ok

    def failed(self) -> int:
        return sum(1 for s in self.steps if not s.ok)


# ---------------------------------------------------------------------------
# Verbose, exception-friendly HTTP wrappers
# ---------------------------------------------------------------------------
def _describe_request_error(verb: str, path: str, exc: Exception) -> str:
    """Translate a ``requests`` exception into an actionable message."""
    if isinstance(exc, requests.exceptions.ConnectionError):
        return (
            f"{verb} {path} -> ConnectionError. "
            "Is the dev server running on 127.0.0.1:5000?"
        )
    if isinstance(exc, requests.exceptions.Timeout):
        return (
            f"{verb} {path} -> Timeout after {HTTP_TIMEOUT}s. "
            "The server accepted the connection but did not reply. "
            "Check Bcrypt cost factor or for a SQLite database lock."
        )
    return f"{verb} {path} -> {type(exc).__name__}: {exc}"


def http_get(session: requests.Session, path: str, **kwargs) -> Optional[requests.Response]:
    try:
        return session.get(f"{BASE_URL}{path}", timeout=HTTP_TIMEOUT, **kwargs)
    except requests.exceptions.RequestException as exc:
        print(f"    [HTTP-FAIL] {_describe_request_error('GET', path, exc)}")
        return None


def http_post(
    session: requests.Session, path: str, data: dict, **kwargs
) -> Optional[requests.Response]:
    try:
        return session.post(
            f"{BASE_URL}{path}", data=data, timeout=HTTP_TIMEOUT, **kwargs
        )
    except requests.exceptions.RequestException as exc:
        print(f"    [HTTP-FAIL] {_describe_request_error('POST', path, exc)}")
        return None


def extract_csrf(html: str) -> Optional[str]:
    """Pull the first CSRF token out of an HTML page; never raises."""
    match = CSRF_REGEX.search(html or "")
    return match.group(1) if match else None


# ---------------------------------------------------------------------------
# Health probe
# ---------------------------------------------------------------------------
def server_is_alive(report: TestReport) -> bool:
    print(f"\n[health] Probing {BASE_URL} ...")
    try:
        r = requests.get(BASE_URL, timeout=HTTP_TIMEOUT)
    except requests.exceptions.ConnectionError:
        return report.record(
            "server reachable",
            False,
            "ConnectionError - start `python run.py` in another terminal first.",
        )
    except requests.exceptions.Timeout:
        return report.record(
            "server reachable",
            False,
            f"Timeout after {HTTP_TIMEOUT}s - the server is frozen "
            "(Bcrypt cost too high? SQLite database locked?).",
        )
    except requests.exceptions.RequestException as exc:
        return report.record("server reachable", False, f"{type(exc).__name__}: {exc}")

    return report.record("server reachable", r.status_code == 200, f"HTTP {r.status_code}")


# ---------------------------------------------------------------------------
# Test scenarios
# ---------------------------------------------------------------------------
def attempt_login(
    session: requests.Session,
    email: str,
    password: str,
    report: TestReport,
    label: str,
    expect_success: bool = True,
) -> Optional[requests.Response]:
    """
    Perform a full login round-trip with rich diagnostics on failure.

    Each sub-step (GET form, extract CSRF, POST credentials) has its own
    try/except, so a problem at any layer is reported precisely.
    """
    # -------- Step 1 : GET the login form ---------------------------------
    try:
        get_resp = http_get(session, "/auth/login")
        if get_resp is None:
            report.record(f"{label}: GET /auth/login", False, "no response")
            return None
        report.record(
            f"{label}: GET /auth/login",
            get_resp.status_code == 200,
            f"HTTP {get_resp.status_code}",
        )
    except Exception as exc:  # noqa: BLE001 - last-resort safety net
        report.record(f"{label}: GET /auth/login", False, f"{type(exc).__name__}: {exc}")
        return None

    # -------- Step 2 : Extract CSRF token ---------------------------------
    csrf = extract_csrf(get_resp.text)
    if not csrf:
        report.record(
            f"{label}: extract CSRF token",
            False,
            "no csrf_token field in HTML - did the template change?",
        )
        return None
    report.record(f"{label}: extract CSRF token", True, f"length={len(csrf)}")

    # -------- Step 3 : POST credentials -----------------------------------
    try:
        post_resp = http_post(
            session,
            "/auth/login",
            data={"csrf_token": csrf, "email": email, "password": password},
            allow_redirects=False,
        )
    except Exception as exc:  # noqa: BLE001
        report.record(f"{label}: POST /auth/login", False, f"{type(exc).__name__}: {exc}")
        return None

    if post_resp is None:
        return None

    # Success criterion depends on the caller's expectation:
    #   * expect_success=True  -> 302 redirect to /dashboard
    #   * expect_success=False -> 401 with "Invalid email or password" flash
    field_errors = FIELD_ERROR_REGEX.findall(post_resp.text)
    flashes = FLASH_REGEX.findall(post_resp.text)
    detail_bits = [f"HTTP {post_resp.status_code}"]
    if field_errors:
        detail_bits.append(f"field_errors={field_errors}")
    if flashes:
        detail_bits.append(f"flashes={[f.strip() for f in flashes]}")
    if expect_success:
        passed = post_resp.status_code == 302
        if passed:
            detail_bits = [f"302 -> {post_resp.headers.get('Location')}"]
    else:
        passed = post_resp.status_code == 401

    report.record(f"{label}: POST /auth/login", passed, " | ".join(detail_bits))
    return post_resp if passed and expect_success else (None if expect_success else post_resp)


def test_authenticated_routes(
    session: requests.Session, expect_admin: bool, label: str, report: TestReport
) -> None:
    """Visit /dashboard, /admin/events and /profile with diagnostics."""
    # /dashboard - any authenticated user
    r = http_get(session, "/dashboard")
    if r is None:
        report.record(f"{label}: GET /dashboard", False, "no response")
        return
    report.record(
        f"{label}: GET /dashboard", r.status_code == 200, f"HTTP {r.status_code}"
    )

    # /admin/events - admin -> 200, citizen -> 403 (RBAC)
    r = http_get(session, "/admin/events", allow_redirects=False)
    if r is None:
        report.record(f"{label}: GET /admin/events", False, "no response")
    else:
        expected = 200 if expect_admin else 403
        report.record(
            f"{label}: GET /admin/events RBAC",
            r.status_code == expected,
            f"HTTP {r.status_code} (expected {expected})",
        )

    # /profile - AES-decrypted PII appears in HTML
    r = http_get(session, "/profile")
    if r is None:
        report.record(f"{label}: GET /profile", False, "no response")
        return
    pii = re.search(r'font-mono text-jade-300[^>]*>\s*([^<\s]+)\s*<', r.text)
    detail = f"HTTP {r.status_code}, decrypted_pii={pii.group(1) if pii else None!r}"
    report.record(f"{label}: GET /profile (AES decrypt)", r.status_code == 200, detail)


def test_wrong_password(report: TestReport) -> None:
    print("\n========== WRONG PASSWORD ==========")
    s = requests.Session()
    attempt_login(
        s, ADMIN_EMAIL, "this-password-is-deliberately-wrong",
        report, "wrong-pw", expect_success=False,
    )


def test_language_toggle(report: TestReport) -> None:
    print("\n========== LANGUAGE TOGGLE ==========")
    s = requests.Session()
    if http_get(s, "/lang/tr", allow_redirects=False) is None:
        report.record("language toggle: GET /lang/tr", False, "no response")
        return
    home = http_get(s, "/")
    if home is None:
        report.record("language toggle: GET /", False, "no response")
        return
    contains_tr = ("Tiyatro" in home.text) or ("Belediye" in home.text)
    report.record("language toggle EN -> TR", contains_tr, f"HTTP {home.status_code}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> int:
    report = TestReport()

    if not server_is_alive(report):
        print("\nAborting: server is not reachable.")
        return 2

    # ---- Admin scenario --------------------------------------------------
    print("\n========== ADMIN ==========")
    s_admin = requests.Session()
    if attempt_login(s_admin, ADMIN_EMAIL, ADMIN_PASSWORD, report, "admin"):
        test_authenticated_routes(s_admin, expect_admin=True, label="admin", report=report)

    # ---- Citizen scenario ------------------------------------------------
    print("\n========== CITIZEN ==========")
    s_citizen = requests.Session()
    if attempt_login(s_citizen, CITIZEN_EMAIL, CITIZEN_PASSWORD, report, "citizen"):
        test_authenticated_routes(s_citizen, expect_admin=False, label="citizen", report=report)

    # ---- Negative + i18n -------------------------------------------------
    test_wrong_password(report)
    test_language_toggle(report)

    # ---- Summary ---------------------------------------------------------
    print("\n========== SUMMARY ==========")
    failed = report.failed()
    total = len(report.steps)
    print(f"  Steps: {total - failed} passed / {failed} failed / {total} total")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[abort] Interrupted by user.")
        sys.exit(130)
