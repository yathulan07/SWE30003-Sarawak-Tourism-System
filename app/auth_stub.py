"""PLACEHOLDER staff sign-in so the staff pages can be previewed.

Replace the bodies of these functions with calls to SessionManager. Templates
only use `current_staff.name`, `.role`, `.role_label` and `.is_admin`, and
routes only use `staff_required` / `admin_required`, so nothing else needs to
change when the real implementation lands.

Preview mode is controlled by the UI_PREVIEW config flag (on by default).
Turn it off before the final submission.
"""
from dataclasses import dataclass
from functools import wraps

from flask import abort, current_app, flash, redirect, request, session, url_for

from .constants import ROLES


@dataclass(frozen=True)
class StaffView:
    name: str
    role: str  # "management_user" or "administrator"

    @property
    def role_label(self):
        return ROLES[self.role]

    @property
    def is_admin(self):
        return self.role == "administrator"


_PREVIEW_PEOPLE = {
    "management_user": StaffView("Daniel Lau", "management_user"),
    "administrator": StaffView("Aisha Rahman", "administrator"),
}


def get_current_staff():
    """Return the signed-in StaffView, or None for a tourist."""
    return _PREVIEW_PEOPLE.get(session.get("preview_role"))


def authenticate(email, password):
    """TODO(SessionManager): validate credentials and start a session.
    Return a StaffView on success, None on failure."""
    return None


def start_preview(role):
    if current_app.config.get("UI_PREVIEW") and role in _PREVIEW_PEOPLE:
        session["preview_role"] = role
        return True
    return False


def end_session():
    session.pop("preview_role", None)


def staff_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if get_current_staff() is None:
            flash("Sign in to open the staff console.", "warning")
            return redirect(url_for("staff.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @staff_required
    def wrapped(*args, **kwargs):
        if not get_current_staff().is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped
