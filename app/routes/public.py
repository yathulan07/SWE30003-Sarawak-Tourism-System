"""Tourist-facing pages. No sign-in needed.

These routes are thin on purpose: each one should end up calling UserController
(search -> Listing, trip plan -> TripPlan, feedback -> Feedback). The sample_data
calls below are placeholders for those collaborators.
"""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
import hmac
import secrets

from .. import sample_data as data
from ..domain.trip_plan import (
    TripPlan, TripPlanError, DuplicateListingError, PlanFullError, MissingListingError
)

bp = Blueprint("public", __name__)

# Trip plan is a client-side signed session cookie: it holds IDs only, never
# private staff data or copied listing records. The shared catalogue is queried
# again on every GET, so withdrawn/updated listings remain visible as changes.
_TRIP_SESSION_KEY = "trip_plan_ids"
_TRIP_CSRF_KEY = "trip_plan_csrf"


def _load_plan():
    """Construct a TripPlan from the browser's session; reject corrupt data."""
    ids = session.get(_TRIP_SESSION_KEY, [])
    try:
        return TripPlan(ids)
    except (TripPlanError, TypeError):
        # Flask signs cookies; this is still defensive against an old schema.
        session.pop(_TRIP_SESSION_KEY, None)
        return TripPlan()


def _save_plan(plan):
    # Keep the cookie after browser restart. The visitor may still clear it.
    session.permanent = True
    session[_TRIP_SESSION_KEY] = plan.listing_ids


def trip_csrf_token():
    if _TRIP_CSRF_KEY not in session:
        session[_TRIP_CSRF_KEY] = secrets.token_urlsafe(32)
    return session[_TRIP_CSRF_KEY]


def _require_trip_csrf():
    expected = session.get(_TRIP_CSRF_KEY, "")
    supplied = request.form.get("csrf_token", "")
    if not expected or not hmac.compare_digest(expected, supplied):
        abort(400, description="Invalid or missing form token. Reload the page and retry.")


def _plan_listing(listing_id):
    """Refresh a saved ID from the catalogue, including withdrawn listings."""
    listing = data.get_listing(listing_id)  # Adapter: replace when MySQL is ready.
    if listing is None:
        return {"id": listing_id, "title": f"Unavailable listing #{listing_id}",
                "category": "attractions", "location": "Not available", "image": None,
                "summary": "This listing can no longer be found.", "status": "withdrawn"}
    # The UI currently uses lower-case slugs; the MySQL database stores
    # title-case states. Normalise for the shared templates only.
    result = dict(listing)
    result["status"] = str(result.get("status", "")).lower().replace(" ", "_")
    return result



@bp.get("/")
def home():
    return render_template("public/home.html", recent=data.published_listings()[:3])


@bp.get("/listings")
def listings():
    filters = {
        "q": request.args.get("q", "").strip(),
        "category": request.args.get("category", ""),
        "location": request.args.get("location", ""),
    }
    results = data.published_listings(**filters)
    return render_template("public/listings.html", filters=filters, results=results)


@bp.get("/listings/<int:listing_id>")
def listing_detail(listing_id):
    listing = data.get_listing(listing_id)
    if listing is None or listing["status"] != "published":
        abort(404)
    return render_template(
        "public/listing_detail.html", listing=listing, provider=data.get_provider(listing["provider_id"]),
        csrf_token=trip_csrf_token
    )


@bp.post("/listings/<int:listing_id>/trip-plan")
def trip_add(listing_id):
    """Validate and add a currently published listing to the visitor's plan."""
    _require_trip_csrf()
    listing = data.get_listing(listing_id)  # Future: ListingCatalogue.get_listing()
    if listing is None:
        abort(404)
    if str(listing.get("status", "")).lower() != "published":
        flash("Only published listings can be added to a trip plan.", "warning")
        return redirect(url_for("public.listings"))
    plan = _load_plan()
    try:
        plan.add(listing_id)
    except (DuplicateListingError, PlanFullError) as exc:
        flash(str(exc), "warning")
    else:
        _save_plan(plan)
        flash("Listing added to your trip plan.", "success")
    return redirect(url_for("public.trip_plan"))


@bp.get("/trip-plan")
def trip_plan():
    plan = _load_plan()
    # The plan retains withdrawn IDs so visitors see the warning and can remove
    # outdated entries. No listing details are stored in the session cookie.
    items = [_plan_listing(listing_id) for listing_id in plan.listing_ids]
    return render_template("public/trip_plan.html", items=items,
                           csrf_token=trip_csrf_token)


@bp.post("/trip-plan/<int:listing_id>/<action>")
def trip_edit(listing_id, action):
    _require_trip_csrf()
    if action not in {"remove", "up", "down"}:
        abort(404)
    plan = _load_plan()
    try:
        if action == "remove":
            plan.remove(listing_id)
            flash("Listing removed from your trip plan.", "success")
        else:
            if plan.move(listing_id, action):
                flash("Trip plan order updated.", "success")
            else:
                flash("That listing is already at the edge of your plan.", "info")
    except MissingListingError as exc:
        flash(str(exc), "warning")
    else:
        _save_plan(plan)
    return redirect(url_for("public.trip_plan"))


@bp.route("/listings/<int:listing_id>/feedback", methods=["GET", "POST"])
def feedback_form(listing_id):
    listing = data.get_listing(listing_id)
    if listing is None or listing["status"] != "published":
        abort(404)
    errors, values = {}, {"message": "", "email": ""}
    if request.method == "POST":
        values = {"message": request.form.get("message", "").strip(), "email": request.form.get("email", "").strip()}
        if not values["message"]:
            errors["message"] = "Tell us what is wrong or out of date."
        if values["email"] and "@" not in values["email"]:
            errors["email"] = "Enter an email address like name@example.com, or leave this blank."
        if not errors:
            # TODO(Feedback): validate and store through UserController.
            flash("Feedback sent. The tourism team will review it.", "success")
            return redirect(url_for("public.listing_detail", listing_id=listing_id))
    return render_template("public/feedback.html", listing=listing, errors=errors, values=values)


@bp.get("/styleguide")
def styleguide():
    if not current_app.config.get("UI_PREVIEW"):
        abort(404)
    return render_template("styleguide.html", sample=data.published_listings()[0])
