"""
Database initialisation + seed script.

Run once to:
    1. Create every table defined in app/models.py
    2. Insert the canonical Categories / SubCategories
    3. Create a default admin account (only if none exists yet)
    4. Create a sample regular user (idempotent)

Usage:
    python seed.py
"""

from datetime import datetime, timedelta

from app import create_app
from app.extensions import db
from app.models import Category, Event, SubCategory, User
from app.security.rbac import ROLE_ADMIN, ROLE_USER


# ---------------------------------------------------------------------------
# Reference data (kept English-only as required by the project spec)
# ---------------------------------------------------------------------------
CATEGORY_TREE = {
    "Theater": ["Drama", "Comedy", "Musical"],
    "Cinema": ["Premiere", "Classic", "Family"],
    "Sports": ["Swimming", "Fitness", "Volleyball", "Football"],
}

DEFAULT_ADMIN = {
    "full_name": "Administrator",
    "email": "administrator@example.com",
    "password": "admin1234",
}

DEFAULT_USER = {
    "full_name": "Demo Citizen",
    "email": "citizen@example.com",
    "password": "Citizen!2026",
}


def seed_categories() -> None:
    """Insert categories + sub-categories if they are missing."""
    for category_name, sub_names in CATEGORY_TREE.items():
        category = Category.query.filter_by(name=category_name).first()
        if category is None:
            category = Category(name=category_name)
            db.session.add(category)
            db.session.flush()  # assign primary key for FK below

        existing_subs = {s.name for s in category.sub_categories}
        for sub_name in sub_names:
            if sub_name not in existing_subs:
                db.session.add(SubCategory(category_id=category.id, name=sub_name))

    db.session.commit()


def seed_users(app) -> None:
    """Create or update the default admin + demo user (idempotent)."""
    # Accept any existing admin (old email or role) so re-seeding migrates creds.
    admin = (
        User.query.filter_by(email=DEFAULT_ADMIN["email"]).first()
        or User.query.filter_by(email="admin@example.com").first()
        or User.query.filter_by(role=ROLE_ADMIN).first()
    )
    if admin is None:
        admin = User(role=ROLE_ADMIN)
        db.session.add(admin)
    admin.full_name = DEFAULT_ADMIN["full_name"]
    admin.email = DEFAULT_ADMIN["email"]
    admin.role = ROLE_ADMIN
    admin.encrypted_personal_data = app.encryption.encrypt("+90-555-000-0001")
    admin.set_password(DEFAULT_ADMIN["password"])

    if User.query.filter_by(email=DEFAULT_USER["email"]).first() is None:
        citizen = User(
            full_name=DEFAULT_USER["full_name"],
            email=DEFAULT_USER["email"],
            role=ROLE_USER,
            encrypted_personal_data=app.encryption.encrypt("+90-555-000-0002"),
        )
        citizen.set_password(DEFAULT_USER["password"])
        db.session.add(citizen)

    db.session.commit()


def seed_sample_events() -> None:
    """Add a couple of demo events so the dashboard is not empty on first run."""
    if Event.query.count() > 0:
        return

    swimming = (
        SubCategory.query.join(Category)
        .filter(Category.name == "Sports", SubCategory.name == "Swimming")
        .first()
    )
    drama = (
        SubCategory.query.join(Category)
        .filter(Category.name == "Theater", SubCategory.name == "Drama")
        .first()
    )

    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    samples = []
    if swimming:
        samples.append(
            Event(
                sub_category_id=swimming.id,
                title="Evening Swimming Session",
                description="Open lane swim at the Olympic pool.",
                date_time=now + timedelta(days=1, hours=18),
                capacity=20,
            )
        )
    if drama:
        samples.append(
            Event(
                sub_category_id=drama.id,
                title="Hamlet - Opening Night",
                description="Shakespeare's classic, performed by the city ensemble.",
                date_time=now + timedelta(days=3, hours=20),
                capacity=120,
            )
        )

    db.session.add_all(samples)
    db.session.commit()


def main() -> None:
    app = create_app()
    with app.app_context():
        db.create_all()
        seed_categories()
        seed_users(app)
        seed_sample_events()
        print("[seed] Database initialised successfully.")
        print(f"[seed] Admin login : {DEFAULT_ADMIN['email']} / {DEFAULT_ADMIN['password']}")
        print(f"[seed] User  login : {DEFAULT_USER['email']} / {DEFAULT_USER['password']}")


if __name__ == "__main__":
    main()
