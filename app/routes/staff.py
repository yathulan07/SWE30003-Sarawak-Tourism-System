"""Staff console. Every route except login needs a signed-in staff member.

Login/logout, sessions, permission checks and the accounts list are connected.
Listing/feedback writes and reports below remain the other owners' UI stubs.
"""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from .. import sample_data as data
from ..auth import (admin_required, authenticate, end_session, get_current_staff,
                    require_csrf, safe_next, staff_required)

bp = Blueprint("staff", __name__)


@bp.before_request
def protect_staff_forms():
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        require_csrf()


# --- Sign in and out -------------------------------------------------------
@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_app.config["DATA_BACKEND"] != "mysql":
        # No credentials can be checked without SessionManager. Do not pretend
        # this is a bad password, and never offer a role-selection bypass.
        return render_template("staff/login.html", authentication_available=False), 503
    if get_current_staff():
        return redirect(url_for("staff.dashboard"))
    error = None
    username = request.form.get("username", "")
    next_path = safe_next(request.form.get("next") or request.args.get("next"))
    if request.method == "POST":
        if authenticate(username, request.form.get("password", "")):
            return redirect(next_path)
        error = "Username or password is incorrect, or the account is inactive."
    return render_template("staff/login.html", error=error, username=username,
                           next_path=next_path, authentication_available=True)


@bp.post("/logout")
def logout():
    end_session()
    flash("You are signed out.", "info")
    return redirect(url_for("public.home"))


# --- Dashboard -------------------------------------------------------------
@bp.get("/")
@staff_required
def dashboard():
    counts = data.summary_counts()
    waiting = [l for l in data.LISTINGS if l["status"] == "pending_review"]
    return render_template("staff/dashboard.html", counts=counts, waiting=waiting)


# --- Listings --------------------------------------------------------------
@bp.get("/listings")
@staff_required
def listings():
    status = request.args.get("status", "")
    rows = [l for l in data.LISTINGS if not status or l["status"] == status]
    counts = data.summary_counts()["by_status"]
    return render_template("staff/listings.html", rows=rows, status=status, counts=counts, total=len(data.LISTINGS))


def _validate_listing(form):
    errors = {}
    if not form.get("title", "").strip():
        errors["title"] = "Enter a title for this listing."
    if not form.get("description", "").strip():
        errors["description"] = "Add a description tourists can read."
    if not form.get("category"):
        errors["category"] = "Choose a category."
    if not form.get("location"):
        errors["location"] = "Choose a location."
    return errors


@bp.route("/listings/new", methods=["GET", "POST"])
@staff_required
def listing_new():
    errors, values = {}, {}
    if request.method == "POST":
        values, errors = request.form, _validate_listing(request.form)
        if not errors:
            flash("Draft saved." if request.form.get("action") == "save_draft" else "Submitted for review.", "success")
            return redirect(url_for("staff.listings"))
    return render_template("staff/listing_form.html", listing=None, values=values, errors=errors, providers=data.PROVIDERS)


@bp.route("/listings/<int:listing_id>/edit", methods=["GET", "POST"])
@staff_required
def listing_edit(listing_id):
    listing = data.get_listing(listing_id) or abort(404)
    errors, values = {}, listing
    if request.method == "POST":
        values, errors = request.form, _validate_listing(request.form)
        if not errors:
            flash("Changes saved.", "success")
            return redirect(url_for("staff.listings"))
    return render_template("staff/listing_form.html", listing=listing, values=values, errors=errors, providers=data.PROVIDERS)


@bp.post("/listings/<int:listing_id>/publish")
@staff_required
def listing_publish(listing_id):
    listing = data.get_listing(listing_id) or abort(404)
    # Rule A4: the editor cannot approve their own listing. TourismListing owns this check.
    if listing["last_editor"] == get_current_staff().name:
        flash("You edited this listing, so another staff member needs to publish it.", "error")
    else:
        flash(f"Published: {listing['title']}.", "success")
    return redirect(url_for("staff.listings"))


@bp.post("/listings/<int:listing_id>/withdraw")
@staff_required
def listing_withdraw(listing_id):
    listing = data.get_listing(listing_id) or abort(404)
    flash(f"Withdrawn: {listing['title']}. Trip plans will show it as unavailable.", "success")
    return redirect(url_for("staff.listings"))


# --- Providers, feedback, reports, accounts -------------------------------
@bp.get("/providers")
@staff_required
def providers():
    return render_template("staff/providers.html", providers=data.PROVIDERS)


@bp.get("/feedback")
@staff_required
def feedback():
    status = request.args.get("status", "")
    rows = [f for f in data.FEEDBACK if not status or f["status"] == status]
    counts = data.summary_counts()["feedback_by_status"]
    return render_template("staff/feedback.html", rows=rows, status=status, counts=counts, total=len(data.FEEDBACK), get_listing=data.get_listing)


@bp.post("/feedback/<int:feedback_id>/status")
@staff_required
def feedback_status(feedback_id):
    new_status = request.form.get("status", "")
    if new_status not in ("reviewed", "addressed"):
        abort(400)
    flash(f"Marked as {new_status}.", "success")
    return redirect(url_for("staff.feedback"))


@bp.get("/reports")
@staff_required
def reports():
    return render_template("staff/reports.html", counts=data.summary_counts(), total=len(data.LISTINGS))


@bp.get("/accounts")
@admin_required
def accounts():
    if current_app.config["DATA_BACKEND"] == "mysql":
        rows = current_app.extensions["database"].fetch_all(
            "SELECT staff_id, username, full_name, role, is_active "
            "FROM staff_accounts ORDER BY username")
        accounts = [{"name": row["full_name"], "username": row["username"],
                     "role": "administrator" if row["role"] == "Administrator" else "management_user",
                     "active": bool(row["is_active"])} for row in rows]
    else:
        accounts = data.STAFF_ACCOUNTS
    return render_template("staff/accounts.html", accounts=accounts)
