"""
SQLAlchemy ORM models.

Every table and column is named in English as required by the project
specification. The schema mirrors ``03_DATABASE_SCHEMA.md`` one-to-one:

    * User            - account credentials + AES-encrypted PII
    * Category        - top-level facility category (Theater / Cinema / Sports)
    * SubCategory     - optional second level (Swimming, Fitness, ...)
    * Event           - a bookable session belonging to a sub-category
    * Reservation     - a user's booking against an event

Security-related responsibilities are deliberately delegated to the helpers
in ``app.security`` so that the model layer stays focused on persistence.
"""

from datetime import UTC, datetime

from flask_login import UserMixin
from sqlalchemy.orm import validates

from app.extensions import db
from app.security.hashing import PasswordHasher
from app.security.rbac import ROLE_USER, VALID_ROLES


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    """Represents an authenticated account (citizen or administrator)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)

    # Bcrypt hash, never plaintext. See app/security/hashing.py for rationale.
    password_hash = db.Column(db.String(255), nullable=False)

    # 'admin' or 'user' - enforced via the validator below.
    role = db.Column(db.String(20), nullable=False, default=ROLE_USER)

    # AES-GCM encrypted blob holding sensitive PII (phone, national ID, ...).
    # Encrypted/decrypted exclusively through app/security/encryption.py.
    encrypted_personal_data = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)

    # ORM relationship: one user -> many reservations.
    reservations = db.relationship(
        "Reservation",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    # ----- Validation ------------------------------------------------------
    @validates("role")
    def _validate_role(self, _key, value):
        """Refuse any value outside the canonical role set (defence in depth)."""
        if value not in VALID_ROLES:
            raise ValueError(f"Invalid role: {value!r}")
        return value

    @validates("email")
    def _normalise_email(self, _key, value):
        """Store emails lowercase to enforce case-insensitive uniqueness."""
        return value.strip().lower() if value else value

    # ----- Password helpers ------------------------------------------------
    def set_password(self, plaintext_password: str) -> None:
        """Hash the given password with Bcrypt and store the digest."""
        self.password_hash = PasswordHasher.hash(plaintext_password)

    def check_password(self, candidate_password: str) -> bool:
        """Verify a candidate password against the stored Bcrypt hash."""
        return PasswordHasher.verify(self.password_hash, candidate_password)

    # ----- Convenience -----------------------------------------------------
    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def __repr__(self) -> str:  # pragma: no cover - debug aid only
        return f"<User id={self.id} email={self.email!r} role={self.role!r}>"


# ---------------------------------------------------------------------------
# Category / SubCategory
# ---------------------------------------------------------------------------
class Category(db.Model):
    """Top-level facility group: Theater, Cinema, Sports."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)

    sub_categories = db.relationship(
        "SubCategory",
        back_populates="category",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Category {self.name!r}>"


class SubCategory(db.Model):
    """Second-level grouping (e.g. Swimming, Fitness under Sports)."""

    __tablename__ = "sub_categories"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="CASCADE"), nullable=False
    )
    name = db.Column(db.String(80), nullable=False)

    category = db.relationship("Category", back_populates="sub_categories")
    events = db.relationship(
        "Event",
        back_populates="sub_category",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        db.UniqueConstraint("category_id", "name", name="uq_subcategory_per_category"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<SubCategory {self.name!r}>"


# ---------------------------------------------------------------------------
# Event / Session
# ---------------------------------------------------------------------------
class Event(db.Model):
    """A bookable session: a play, a movie show, a swimming slot, ..."""

    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    sub_category_id = db.Column(
        db.Integer,
        db.ForeignKey("sub_categories.id", ondelete="CASCADE"),
        nullable=False,
    )
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=True)
    date_time = db.Column(db.DateTime, nullable=False, index=True)
    capacity = db.Column(db.Integer, nullable=False, default=0)
    current_bookings = db.Column(db.Integer, nullable=False, default=0)

    sub_category = db.relationship("SubCategory", back_populates="events")
    reservations = db.relationship(
        "Reservation",
        back_populates="event",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    # ----- Domain helpers --------------------------------------------------
    @property
    def remaining_seats(self) -> int:
        return max(self.capacity - self.current_bookings, 0)

    @property
    def is_full(self) -> bool:
        return self.remaining_seats <= 0

    @validates("capacity", "current_bookings")
    def _validate_non_negative(self, key, value):
        if value is None or value < 0:
            raise ValueError(f"{key} must be a non-negative integer.")
        return value

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Event id={self.id} title={self.title!r}>"


# ---------------------------------------------------------------------------
# Reservation
# ---------------------------------------------------------------------------
class Reservation(db.Model):
    """Links a User to an Event with a lifecycle status."""

    __tablename__ = "reservations"

    STATUS_ACTIVE = "Active"
    STATUS_CANCELLED = "Cancelled"
    STATUS_COMPLETED = "Completed"
    VALID_STATUSES = frozenset({STATUS_ACTIVE, STATUS_CANCELLED, STATUS_COMPLETED})

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    status = db.Column(db.String(20), nullable=False, default=STATUS_ACTIVE)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)

    user = db.relationship("User", back_populates="reservations")
    event = db.relationship("Event", back_populates="reservations")

    # Prevent the same user from holding two active reservations on one event.
    __table_args__ = (
        db.UniqueConstraint("user_id", "event_id", name="uq_user_event_reservation"),
    )

    @validates("status")
    def _validate_status(self, _key, value):
        if value not in self.VALID_STATUSES:
            raise ValueError(f"Invalid reservation status: {value!r}")
        return value

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Reservation id={self.id} user={self.user_id} event={self.event_id} status={self.status!r}>"
