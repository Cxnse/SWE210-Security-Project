"""
Public + authenticated user blueprint.

Routes:
    GET  /                       Marketing-style landing page
    GET  /events                 Browse upcoming events (public)
    GET  /dashboard              User dashboard (auth required)
    GET  /profile                Decrypted PII viewer (auth required)
    POST /events/<id>/book       Create reservation (auth required)
    POST /reservations/<id>/cancel  Cancel own reservation
    GET  /lang/<code>            Switch UI locale (en / tr)
"""

from datetime import UTC, datetime

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import EmptyForm
from app.i18n import translate
from app.models import Category, Event, Reservation, User

main_bp = Blueprint("main", __name__)


def _t(key: str) -> str:
    locale = session.get("lang", current_app.config["BABEL_DEFAULT_LOCALE"])
    return translate(key, locale)


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------
@main_bp.route("/")
def home():
    return render_template("main/home.html")


@main_bp.route("/events")
def events():
    """Public listing of upcoming events, ordered by date."""
    upcoming = (
        Event.query.filter(Event.date_time >= datetime.now(UTC).replace(tzinfo=None))
        .order_by(Event.date_time.asc())
        .all()
    )
    return render_template(
        "main/events.html",
        events=upcoming,
        categories=Category.query.order_by(Category.name).all(),
        form=EmptyForm(),
    )


# ---------------------------------------------------------------------------
# Authenticated pages
# ---------------------------------------------------------------------------
@main_bp.route("/dashboard")
@login_required
def dashboard():
    """
    Role-aware dashboard.

    * Admins see system-wide statistics.
    * Regular users see their own active reservations.
    """
    if current_user.is_admin:
        from app.models import Category
        stats = {
            "users":        User.query.count(),
            "events":       Event.query.count(),
            "reservations": Reservation.query.count(),
            "categories":   Category.query.count(),
        }
        recent_reservations = (
            Reservation.query.order_by(Reservation.created_at.desc()).limit(5).all()
        )
        upcoming_events = (
            Event.query.filter(Event.date_time >= datetime.now(UTC).replace(tzinfo=None))
            .order_by(Event.date_time.asc()).limit(5).all()
        )
        return render_template(
            "admin/dashboard.html",
            stats=stats,
            recent_reservations=recent_reservations,
            upcoming_events=upcoming_events,
        )

    reservations = (
        Reservation.query.filter_by(user_id=current_user.id)
        .order_by(Reservation.created_at.desc())
        .all()
    )
    return render_template(
        "main/dashboard_user.html",
        reservations=reservations,
        form=EmptyForm(),
    )


@main_bp.route("/profile")
@login_required
def profile():
    """
    Show the user's profile, decrypting their PII on the fly.

    The decrypted value never touches the database again - it lives only
    in the response body returned to the authenticated owner.
    """
    decrypted_pii = ""
    if current_user.encrypted_personal_data:
        try:
            decrypted_pii = current_app.encryption.decrypt(
                current_user.encrypted_personal_data
            )
        except Exception:  # pragma: no cover - guard against bad ciphertext
            decrypted_pii = "[decryption failed]"

    return render_template("main/profile.html", decrypted_pii=decrypted_pii)


# ---------------------------------------------------------------------------
# Reservation actions
# ---------------------------------------------------------------------------
@main_bp.route("/events/<int:event_id>/book", methods=["POST"])
@login_required
def book_event(event_id: int):
    """Create a reservation for the current user."""
    form = EmptyForm()
    if not form.validate_on_submit():
        abort(400)

    event = db.session.get(Event, event_id) or abort(404)

    # Defensive checks - the UI also enforces these but the server is the
    # single source of truth.
    if event.is_full:
        flash(_t("reservation.flash.full"), "error")
        return redirect(url_for("main.events"))

    existing = Reservation.query.filter_by(
        user_id=current_user.id, event_id=event.id
    ).first()
    if existing and existing.status == Reservation.STATUS_ACTIVE:
        flash(_t("reservation.flash.duplicate"), "warning")
        return redirect(url_for("main.dashboard"))

    if existing and existing.status != Reservation.STATUS_ACTIVE:
        existing.status = Reservation.STATUS_ACTIVE
    else:
        db.session.add(
            Reservation(user_id=current_user.id, event_id=event.id)
        )

    event.current_bookings = event.current_bookings + 1
    db.session.commit()

    flash(_t("reservation.flash.created"), "success")
    return redirect(url_for("main.dashboard"))


@main_bp.route("/reservations/<int:reservation_id>/cancel", methods=["POST"])
@login_required
def cancel_reservation(reservation_id: int):
    """Cancel a reservation owned by the current user."""
    form = EmptyForm()
    if not form.validate_on_submit():
        abort(400)

    reservation = db.session.get(Reservation, reservation_id) or abort(404)

    # RBAC at the row level: a user may only cancel their OWN reservations.
    if reservation.user_id != current_user.id and not current_user.is_admin:
        abort(403)

    if reservation.status == Reservation.STATUS_ACTIVE:
        reservation.status = Reservation.STATUS_CANCELLED
        if reservation.event.current_bookings > 0:
            reservation.event.current_bookings -= 1
        db.session.commit()

    flash(_t("reservation.flash.cancelled"), "info")
    return redirect(url_for("main.dashboard"))


# ---------------------------------------------------------------------------
# Language toggle
# ---------------------------------------------------------------------------
@main_bp.route("/lang/<code>")
def set_language(code: str):
    """Persist the chosen locale in the session and bounce back."""
    if code in current_app.config["LANGUAGES"]:
        session["lang"] = code
    return redirect(request.referrer or url_for("main.home"))
