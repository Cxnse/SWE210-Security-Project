from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SQLITE_PATH = ROOT / "instance" / "app.db"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _read_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


@contextmanager
def _sqlite_session(sqlite_path: Path):
    engine = create_engine(f"sqlite:///{sqlite_path}", future=True)
    Session = sessionmaker(bind=engine, future=True)
    s = Session()
    try:
        yield s
    finally:
        s.close()


def _bootstrap_env() -> None:
    """
    Ensure DATABASE_URL is set to Neon Postgres BEFORE importing the app.
    """
    env_path = ROOT / ".env.vercel.production"
    env = _read_env(env_path)

    # Override is intentional: local .env may point to SQLite.
    if env.get("DATABASE_URL"):
        os.environ["DATABASE_URL"] = env["DATABASE_URL"]
    if env.get("AES_SECRET_KEY"):
        os.environ.setdefault("AES_SECRET_KEY", env["AES_SECRET_KEY"])
    if env.get("SECRET_KEY"):
        os.environ.setdefault("SECRET_KEY", env["SECRET_KEY"])

    os.environ.setdefault("FLASK_ENV", "production")


_bootstrap_env()

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Category, Event, Reservation, SubCategory, User  # noqa: E402


def _ensure_postgres_schema() -> None:
    existing = set(inspect(db.engine).get_table_names())
    if "users" not in existing:
        db.create_all()


def _wipe_postgres_data() -> None:
    # Deterministic re-run: wipe application tables in FK-safe order.
    if db.engine.dialect.name != "postgresql":
        raise RuntimeError(f"Expected PostgreSQL, got {db.engine.dialect.name}")
    with db.engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE reservations RESTART IDENTITY CASCADE"))
        conn.execute(text("TRUNCATE TABLE events RESTART IDENTITY CASCADE"))
        conn.execute(text("TRUNCATE TABLE sub_categories RESTART IDENTITY CASCADE"))
        conn.execute(text("TRUNCATE TABLE categories RESTART IDENTITY CASCADE"))
        conn.execute(text("TRUNCATE TABLE users RESTART IDENTITY CASCADE"))


def migrate(sqlite_path: Path) -> None:
    if not sqlite_path.exists():
        raise SystemExit(f"SQLite DB not found: {sqlite_path}")

    app = create_app("production")
    with app.app_context():
        _ensure_postgres_schema()

        # Safety: If Postgres already has data, replace it so results match SQLite.
        if User.query.count() or Event.query.count() or Category.query.count():
            _wipe_postgres_data()

        with _sqlite_session(sqlite_path) as src:
            # Load rows as dictionaries from SQLite.
            users_rows = src.execute(text("SELECT * FROM users")).mappings().all()
            categories_rows = src.execute(text("SELECT * FROM categories")).mappings().all()
            subcats_rows = src.execute(text("SELECT * FROM sub_categories")).mappings().all()
            events_rows = src.execute(text("SELECT * FROM events")).mappings().all()
            res_rows = src.execute(text("SELECT * FROM reservations")).mappings().all()

        # Insert while preserving IDs so foreign keys remain valid.
        for r in users_rows:
            db.session.add(
                User(
                    id=r["id"],
                    full_name=r["full_name"],
                    email=r["email"],
                    password_hash=r["password_hash"],
                    role=r["role"],
                    encrypted_personal_data=r.get("encrypted_personal_data"),
                    created_at=r.get("created_at"),
                )
            )
        for r in categories_rows:
            db.session.add(Category(id=r["id"], name=r["name"]))
        for r in subcats_rows:
            db.session.add(
                SubCategory(
                    id=r["id"],
                    category_id=r["category_id"],
                    name=r["name"],
                )
            )
        for r in events_rows:
            db.session.add(
                Event(
                    id=r["id"],
                    sub_category_id=r["sub_category_id"],
                    title=r["title"],
                    description=r.get("description"),
                    date_time=r["date_time"],
                    capacity=r["capacity"],
                    current_bookings=r["current_bookings"],
                )
            )
        for r in res_rows:
            db.session.add(
                Reservation(
                    id=r["id"],
                    user_id=r["user_id"],
                    event_id=r["event_id"],
                    status=r["status"],
                    created_at=r.get("created_at"),
                )
            )

        db.session.commit()

        # Align sequences to max(id) so future inserts work.
        with db.engine.begin() as conn:
            conn.execute(
                text(
                    "SELECT setval(pg_get_serial_sequence('users','id'), COALESCE((SELECT MAX(id) FROM users), 1), true)"
                )
            )
            conn.execute(
                text(
                    "SELECT setval(pg_get_serial_sequence('categories','id'), COALESCE((SELECT MAX(id) FROM categories), 1), true)"
                )
            )
            conn.execute(
                text(
                    "SELECT setval(pg_get_serial_sequence('sub_categories','id'), COALESCE((SELECT MAX(id) FROM sub_categories), 1), true)"
                )
            )
            conn.execute(
                text(
                    "SELECT setval(pg_get_serial_sequence('events','id'), COALESCE((SELECT MAX(id) FROM events), 1), true)"
                )
            )
            conn.execute(
                text(
                    "SELECT setval(pg_get_serial_sequence('reservations','id'), COALESCE((SELECT MAX(id) FROM reservations), 1), true)"
                )
            )

        print(
            f"[migrate] Done. users={User.query.count()} categories={Category.query.count()} "
            f"sub_categories={SubCategory.query.count()} events={Event.query.count()} reservations={Reservation.query.count()}"
        )


if __name__ == "__main__":
    migrate(Path(os.environ.get("SQLITE_PATH", str(DEFAULT_SQLITE_PATH))))

