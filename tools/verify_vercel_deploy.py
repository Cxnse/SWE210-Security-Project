from __future__ import annotations

import re
import sys

import requests


BASE_URL = "https://softwaresecurity-eta.vercel.app"


def _csrf_from_html(html: str) -> str | None:
    m = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    return m.group(1) if m else None


def check(name: str, ok: bool, detail: str = "") -> int:
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}{(' — ' + detail) if detail else ''}")
    return 0 if ok else 1


def main() -> int:
    failures = 0
    s = requests.Session()

    # 1) Public events page (should include migrated data)
    r = s.get(f"{BASE_URL}/events", timeout=20)
    failures += check("GET /events", r.status_code == 200, f"status={r.status_code}")
    if r.status_code == 200:
        failures += check("events contain Hamlet", "Hamlet" in r.text)
        failures += check("events contain Swimming", "Swimming" in r.text)

    # 2) Login page provides CSRF token
    r = s.get(f"{BASE_URL}/auth/login", timeout=20)
    failures += check("GET /auth/login", r.status_code == 200, f"status={r.status_code}")
    csrf = _csrf_from_html(r.text) if r.status_code == 200 else None
    failures += check("login CSRF token present", bool(csrf))

    # 3) Admin login
    if not csrf:
        print("[ABORT] Cannot continue without CSRF token.")
        return 1

    payload = {
        "csrf_token": csrf,
        "email": "administrator@example.com",
        "password": "admin1234",
    }
    r = s.post(
        f"{BASE_URL}/auth/login",
        data=payload,
        headers={"Referer": f"{BASE_URL}/auth/login"},
        timeout=20,
        allow_redirects=False,
    )
    failures += check("POST /auth/login", r.status_code in (302, 303), f"status={r.status_code}")

    # Follow redirect if present
    if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
        s.get(requests.compat.urljoin(BASE_URL, r.headers["location"]), timeout=20)

    # 4) Admin RBAC pages
    r = s.get(f"{BASE_URL}/admin/events", timeout=20)
    failures += check("GET /admin/events (admin)", r.status_code == 200, f"status={r.status_code}")

    r = s.get(f"{BASE_URL}/admin/users", timeout=20)
    failures += check("GET /admin/users (admin)", r.status_code == 200, f"status={r.status_code}")

    r = s.get(f"{BASE_URL}/dashboard", timeout=20, allow_redirects=False)
    failures += check("GET /dashboard (logged in)", r.status_code == 200, f"status={r.status_code}")

    # Summary
    if failures:
        print(f"\nResult: {failures} check(s) failed.")
        return 1
    print("\nResult: All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

