"""
Administrative blueprint.

Every route in this blueprint is wrapped with ``@admin_required``, which
returns HTTP 403 for unauthenticated visitors and authenticated users that
do not hold the ``admin`` role. This is the canonical RBAC enforcement
point cited in the SWE210 report.
"""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    session,
    url_for,
)

from app.extensions import db
from app.forms import EmptyForm, EventForm
from app.i18n import translate
from app.models import Category, Event, Reservation, SubCategory, User
from app.security.encryption import EncryptionService
from app.security.hashing import PasswordHasher
from app.security.rbac import admin_required

admin_bp = Blueprint("admin", __name__)


def _t(key: str) -> str:
    locale = session.get("lang", current_app.config["BABEL_DEFAULT_LOCALE"])
    return translate(key, locale)


def _populate_subcategory_choices(form: EventForm) -> None:
    """Populate the SelectField at request time so newly added rows appear."""
    form.sub_category_id.choices = [
        (sc.id, f"{sc.category.name} / {sc.name}")
        for sc in SubCategory.query.join(SubCategory.category)
        .order_by(SubCategory.category_id, SubCategory.name)
        .all()
    ]


# ---------------------------------------------------------------------------
# Index — redirect /admin → main dashboard
# ---------------------------------------------------------------------------
@admin_bp.route("/", strict_slashes=False)
@admin_required
def index():
    return redirect(url_for("main.dashboard"))


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------
@admin_bp.route("/events")
@admin_required
def list_events():
    events = Event.query.order_by(Event.date_time.desc()).all()
    return render_template(
        "admin/events.html", events=events, form=EmptyForm()
    )


@admin_bp.route("/events/new", methods=["GET", "POST"])
@admin_required
def create_event():
    form = EventForm()
    _populate_subcategory_choices(form)

    if form.validate_on_submit():
        event = Event(
            title=form.title.data.strip(),
            description=form.description.data,
            sub_category_id=form.sub_category_id.data,
            date_time=form.date_time.data,
            capacity=form.capacity.data,
            current_bookings=0,
        )
        db.session.add(event)
        db.session.commit()
        flash(_t("admin.flash.event_created"), "success")
        return redirect(url_for("admin.list_events"))

    return render_template("admin/event_form.html", form=form, mode="create")


@admin_bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_event(event_id: int):
    event = db.session.get(Event, event_id) or abort(404)
    form = EventForm(obj=event)
    _populate_subcategory_choices(form)

    if form.validate_on_submit():
        event.title = form.title.data.strip()
        event.description = form.description.data
        event.sub_category_id = form.sub_category_id.data
        event.date_time = form.date_time.data
        event.capacity = form.capacity.data
        db.session.commit()
        flash(_t("admin.flash.event_updated"), "success")
        return redirect(url_for("admin.list_events"))

    return render_template("admin/event_form.html", form=form, mode="edit", event=event)


@admin_bp.route("/events/<int:event_id>/delete", methods=["POST"])
@admin_required
def delete_event(event_id: int):
    form = EmptyForm()
    if not form.validate_on_submit():
        abort(400)

    event = db.session.get(Event, event_id) or abort(404)
    db.session.delete(event)
    db.session.commit()
    flash(_t("admin.flash.event_deleted"), "info")
    return redirect(url_for("admin.list_events"))


# ---------------------------------------------------------------------------
# Reservations (system-wide view)
# ---------------------------------------------------------------------------
@admin_bp.route("/reservations")
@admin_required
def list_reservations():
    reservations = (
        Reservation.query.order_by(Reservation.created_at.desc()).all()
    )
    stats = {
        "total": Reservation.query.count(),
        "active": Reservation.query.filter_by(status="Active").count(),
        "cancelled": Reservation.query.filter_by(status="Cancelled").count(),
    }
    return render_template(
        "admin/reservations.html",
        reservations=reservations,
        users_count=User.query.count(),
        stats=stats,
    )


# ---------------------------------------------------------------------------
# Users (with AES-decrypted PII for report demonstration)
# ---------------------------------------------------------------------------
@admin_bp.route("/users")
@admin_required
def list_users():
    """
    Display all registered users. For each user the admin can see both
    the raw AES ciphertext stored in the database AND the plaintext PII
    decrypted at runtime. This is the canonical demonstration of the
    Encryption section of the SWE210 report.
    """
    users = User.query.order_by(User.created_at.desc()).all()
    enc: EncryptionService = current_app.encryption

    user_data = []
    for u in users:
        try:
            decrypted = enc.decrypt(u.encrypted_personal_data) if u.encrypted_personal_data else ""
        except Exception:
            decrypted = "[decryption error]"
        user_data.append({
            "user": u,
            "decrypted_pii": decrypted,
        })

    return render_template("admin/users.html", user_data=user_data)


# ---------------------------------------------------------------------------
# Security Showcase (SWE210 report evidence page)
# ---------------------------------------------------------------------------
@admin_bp.route("/security")
@admin_required
def security_showcase():
    """
    Interactive security demonstration page.

    Generates live examples of:
      * Bcrypt hash output for a sample password — proves salting (run twice
        and get different hashes) and format (cost factor visible in hash).
      * AES-256-GCM encrypt / decrypt round-trip — shows the base64 blob
        stored in the DB versus the recovered plaintext.
      * RBAC role check — proves the current session holds the 'admin' role
        and that the decorator enforces access.
    """
    sample_password = "SecurePass@2026"
    hash_a = PasswordHasher.hash(sample_password)
    hash_b = PasswordHasher.hash(sample_password)  # different salt → different hash

    sample_plaintext = "Ahmet Yilmaz | +90-555-123-4567 | TC: 12345678901"
    enc: EncryptionService = current_app.encryption
    ciphertext = enc.encrypt(sample_plaintext)
    decrypted_back = enc.decrypt(ciphertext)

    stats = {
        "users":        User.query.count(),
        "events":       Event.query.count(),
        "reservations": Reservation.query.count(),
        "categories":   Category.query.count(),
    }

    return render_template(
        "admin/security_showcase.html",
        sample_password=sample_password,
        hash_a=hash_a,
        hash_b=hash_b,
        verify_correct=PasswordHasher.verify(hash_a, sample_password),
        verify_wrong=PasswordHasher.verify(hash_a, "WrongPassword"),
        sample_plaintext=sample_plaintext,
        ciphertext=ciphertext,
        decrypted_back=decrypted_back,
        stats=stats,
    )
