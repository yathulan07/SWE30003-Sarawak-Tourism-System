"""Flask adapters for SessionManager and existing staff templates."""
from functools import wraps
import hmac
import secrets

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from .domain.staff_account import StaffAccount

COOKIE_NAME = "staff_session"


def _preview_enabled():
    return current_app.config["DATA_BACKEND"] == "sample" and current_app.config["UI_PREVIEW"]


def csrf_token():
    if "auth_csrf" not in session:
        session["auth_csrf"] = secrets.token_urlsafe(32)
    return session["auth_csrf"]


def require_csrf():
    expected = session.get("auth_csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()):
        abort(400, description="Invalid or missing form token. Reload the page and retry.")


def get_current_staff():
    if hasattr(g, "current_staff"):
        return g.current_staff
    if _preview_enabled():
        role = session.get("preview_role")
        people = {
            "management_user": StaffAccount(0, "preview-manager", "Daniel Lau", "ManagementUser"),
            "administrator": StaffAccount(0, "preview-admin", "Aisha Rahman", "Administrator"),
        }
        g.current_staff = people.get(role)
    else:
        token = request.cookies.get(COOKIE_NAME)
        manager = current_app.extensions["session_manager"]
        g.current_staff = manager.current_staff(token) if token else None
        if token:
            g.staff_cookie = token if g.current_staff else None
    return g.current_staff


def authenticate(username, password):
    if current_app.config["DATA_BACKEND"] != "mysql":
        return None
    result = current_app.extensions["session_manager"].authenticate(
        username, password, request.cookies.get(COOKIE_NAME))
    if result is None:
        return None
    g.current_staff, g.staff_cookie = result
    session.pop("preview_role", None)
    session["auth_csrf"] = secrets.token_urlsafe(32)
    return g.current_staff


def start_preview(role):
    if _preview_enabled() and role in ("management_user", "administrator"):
        session["preview_role"] = role
        return True
    return False


def end_session():
    if current_app.config["DATA_BACKEND"] == "mysql":
        current_app.extensions["session_manager"].logout(request.cookies.get(COOKIE_NAME))
    g.current_staff = None
    g.staff_cookie = None
    session.pop("preview_role", None)
    session.pop("auth_csrf", None)
    # Keep the independent anonymous trip plan intact.


def write_staff_cookie(response):
    if hasattr(g, "staff_cookie"):
        if g.staff_cookie:
            response.set_cookie(
                COOKIE_NAME, g.staff_cookie,
                max_age=int(current_app.config["STAFF_SESSION_MINUTES"]) * 60,
                secure=current_app.config["SESSION_COOKIE_SECURE"],
                httponly=True, samesite="Lax", path="/")
        else:
            response.delete_cookie(
                COOKIE_NAME, path="/", secure=current_app.config["SESSION_COOKIE_SECURE"],
                httponly=True, samesite="Lax")
    if request.path.startswith("/staff"):
        response.headers["Cache-Control"] = "no-store"
    return response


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


def safe_next(value):
    """Accept local absolute paths only, never protocol-relative redirects."""
    if (value and value.startswith("/") and not value.startswith("//")
            and "\\" not in value and not any(ord(c) < 32 for c in value)):
        return value
    return url_for("staff.dashboard")
