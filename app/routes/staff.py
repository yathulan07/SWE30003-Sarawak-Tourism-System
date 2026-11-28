"""Staff console. Every route except login needs a signed-in staff member."""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from ..auth import (admin_required, authenticate, end_session, get_current_staff,
                    require_csrf, safe_next, staff_required)
from ..domain.tourism_listing import (
    InvalidStatusChangeError,
    ListingValidationError,
    SelfApprovalError,
)
from ..domain.feedback import InvalidFeedbackStatusChangeError
from ..services.feedback_register import FeedbackNotFoundError
from ..services.listing_catalogue import ListingNotFoundError

bp = Blueprint("staff", __name__)


@bp.before_request
def protect_staff_forms():
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        require_csrf()


def _preview_mode():
    """Return whether this application is serving its sample-data preview."""
    return (
        current_app.config.get("DATA_BACKEND") == "sample"
        and current_app.config.get("UI_PREVIEW", False)
    )


def _controller():
    """Return the shared request-independent user controller."""
    return current_app.extensions["user_controller"]


def _preview_data():
    """Load sample records only when the explicit preview backend is active."""
    from .. import sample_data

    return sample_data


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
    report_counts = _controller().reports()
    counts = {
        "by_status": report_counts["by_status"],
        "feedback_by_status": report_counts["feedback_by_status"],
    }
    if _preview_mode():
        waiting = [
            row for row in _preview_data().LISTINGS
            if row["status"] == "pending_review"
        ]
    else:
        waiting = _controller().waiting_for_review()
    return render_template("staff/dashboard.html", counts=counts, waiting=waiting)


# --- Listings --------------------------------------------------------------
@bp.get("/listings")
@staff_required
def listings():
    status = request.args.get("status", "")
    if _preview_mode():
        data = _preview_data()
        rows = [
            row for row in data.LISTINGS
            if not status or row["status"] == status
        ]
        counts = data.summary_counts()["by_status"]
        total = len(data.LISTINGS)
    else:
        controller = _controller()
        rows = controller.listing_rows(status or None)
        counts = controller.status_counts()
        total = sum(counts.values())
    return render_template(
        "staff/listings.html", rows=rows, status=status, counts=counts, total=total)


@bp.route("/listings/new", methods=["GET", "POST"])
@staff_required
def listing_new():
    errors, values = {}, {}
    controller = _controller()
    if request.method == "POST":
        values = request.form.to_dict()
        if _preview_mode():
            flash(
                "Draft saved." if values.get("action") == "save_draft"
                else "Submitted for review.",
                "success",
            )
            return redirect(url_for("staff.listings"))
        try:
            listing_id = controller.create_listing(
                get_current_staff().staff_id, values)
            if values.get("action") == "submit_review":
                controller.submit_listing(listing_id)
                flash("Listing submitted for review.", "success")
            else:
                flash("Draft saved.", "success")
            return redirect(url_for("staff.listings"))
        except ListingValidationError as exc:
            errors = controller.validation_errors(exc.errors)
        except InvalidStatusChangeError as exc:
            flash(str(exc), "error")
            return redirect(url_for("staff.listings"))
    providers = (
        _preview_data().PROVIDERS if _preview_mode() else controller.providers()
    )
    return render_template(
        "staff/listing_form.html", listing=None, values=values, errors=errors,
        providers=providers)


@bp.route("/listings/<int:listing_id>/edit", methods=["GET", "POST"])
@staff_required
def listing_edit(listing_id):
    controller = _controller()
    try:
        listing = controller.listing_for_edit(listing_id)
    except ListingNotFoundError:
        abort(404)
    errors, values = {}, listing
    if request.method == "POST":
        values = request.form.to_dict()
        if _preview_mode():
            flash("Changes saved.", "success")
            return redirect(url_for("staff.listings"))
        try:
            controller.update_listing(
                get_current_staff().staff_id, listing_id, values)
            if values.get("action") == "submit_review":
                controller.submit_listing(listing_id)
                flash("Changes saved and submitted for review.", "success")
            else:
                flash("Changes saved.", "success")
            return redirect(url_for("staff.listings"))
        except ListingValidationError as exc:
            errors = controller.validation_errors(exc.errors)
        except InvalidStatusChangeError as exc:
            flash(str(exc), "error")
            return redirect(url_for("staff.listings"))
        except ListingNotFoundError:
            abort(404)
    providers = (
        _preview_data().PROVIDERS if _preview_mode() else controller.providers()
    )
    return render_template(
        "staff/listing_form.html", listing=listing, values=values, errors=errors,
        providers=providers)


@bp.post("/listings/<int:listing_id>/submit")
@staff_required
def listing_submit(listing_id):
    controller = _controller()
    try:
        controller.submit_listing(listing_id)
        flash("Listing submitted for review.", "success")
    except ListingNotFoundError:
        abort(404)
    except InvalidStatusChangeError as exc:
        flash(str(exc), "error")
    return redirect(url_for("staff.listings"))


@bp.post("/listings/<int:listing_id>/publish")
@staff_required
def listing_publish(listing_id):
    controller = _controller()
    try:
        title = controller.listing_title(listing_id)
        controller.publish_listing(get_current_staff().staff_id, listing_id)
        flash(f"Published: {title}.", "success")
    except ListingNotFoundError:
        abort(404)
    except SelfApprovalError as exc:
        flash(str(exc), "error")
    except InvalidStatusChangeError as exc:
        flash(str(exc), "error")
    return redirect(url_for("staff.listings"))


@bp.post("/listings/<int:listing_id>/withdraw")
@staff_required
def listing_withdraw(listing_id):
    controller = _controller()
    try:
        title = controller.listing_title(listing_id)
        controller.withdraw_listing(listing_id)
        flash(
            f"Withdrawn: {title}. Trip plans will show it as unavailable.",
            "success",
        )
    except ListingNotFoundError:
        abort(404)
    except InvalidStatusChangeError as exc:
        flash(str(exc), "error")
    return redirect(url_for("staff.listings"))


# --- Providers, feedback, reports, accounts -------------------------------
@bp.get("/providers")
@staff_required
def providers():
    providers = (
        _preview_data().PROVIDERS if _preview_mode() else _controller().providers()
    )
    return render_template("staff/providers.html", providers=providers)


@bp.get("/feedback")
@staff_required
def feedback():
    status = request.args.get("status", "")
    controller = _controller()
    rows = controller.list_feedback(status or None)
    counts = controller.feedback_status_counts()
    total = sum(counts.values())
    return render_template(
        "staff/feedback.html", rows=rows, status=status, counts=counts,
        total=total)


@bp.post("/feedback/<int:feedback_id>/status")
@staff_required
def feedback_status(feedback_id):
    new_status = request.form.get("status", "")
    if new_status not in ("reviewed", "addressed"):
        abort(400)
    try:
        _controller().save_feedback_status(
            feedback_id, get_current_staff().staff_id, new_status)
    except FeedbackNotFoundError:
        abort(404)
    except InvalidFeedbackStatusChangeError as exc:
        flash(str(exc), "error")
    else:
        flash(f"Marked as {new_status}.", "success")
    return redirect(url_for("staff.feedback"))


@bp.get("/reports")
@staff_required
def reports():
    counts = _controller().reports()
    total = sum(counts["by_status"].values())
    return render_template("staff/reports.html", counts=counts, total=total)


@bp.get("/accounts")
@admin_required
def accounts():
    accounts = (
        _preview_data().STAFF_ACCOUNTS if _preview_mode()
        else _controller().staff_accounts()
    )
    return render_template("staff/accounts.html", accounts=accounts)
