"""
WTForms definitions.

All forms inherit from ``FlaskForm`` so they automatically receive a CSRF
token (verified by ``flask_wtf.CSRFProtect`` registered in the factory).
Validation messages are kept English-only on purpose: they must be
verbatim quotable in the SWE210 report.
"""

from flask_wtf import FlaskForm
from wtforms import (
    DateTimeLocalField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    NumberRange,
    Optional,
)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        # ``check_deliverability=False`` keeps the syntactic email check but
        # skips DNS / TLD deliverability lookups so reserved TLDs such as
        # ``.local`` (used by our seed accounts in development) are accepted.
        validators=[DataRequired(), Email(check_deliverability=False), Length(max=120)],
        render_kw={"autocomplete": "email"},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=8, max=128)],
        render_kw={"autocomplete": "current-password"},
    )
    submit = SubmitField("Sign in")


class RegisterForm(FlaskForm):
    full_name = StringField(
        "Full name", validators=[DataRequired(), Length(min=2, max=120)]
    )
    email = StringField(
        "Email",
        validators=[DataRequired(), Email(check_deliverability=False), Length(max=120)],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=8, max=128, message="Password must be at least 8 characters."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    password_confirm = PasswordField(
        "Confirm password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    personal_data = StringField(
        "Phone or National ID",
        validators=[Optional(), Length(max=255)],
        description="Encrypted with AES-256-GCM before storage.",
    )
    submit = SubmitField("Create account")


# ---------------------------------------------------------------------------
# Admin: Event management
# ---------------------------------------------------------------------------
class EventForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=160)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=2000)])
    sub_category_id = SelectField(
        "Sub-category", coerce=int, validators=[DataRequired()]
    )
    date_time = DateTimeLocalField(
        "Date & time",
        format="%Y-%m-%dT%H:%M",
        validators=[DataRequired()],
    )
    capacity = IntegerField(
        "Capacity",
        validators=[DataRequired(), NumberRange(min=1, max=100000)],
    )
    submit = SubmitField("Save")


# ---------------------------------------------------------------------------
# Reservation
# ---------------------------------------------------------------------------
class EmptyForm(FlaskForm):
    """Bare form used to CSRF-protect POST-only actions (book / cancel)."""

    submit = SubmitField("Submit")
