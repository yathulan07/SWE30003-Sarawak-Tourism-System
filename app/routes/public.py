"""Tourist-facing pages. No sign-in needed.

These routes are thin on purpose: each one should end up calling UserController
(search -> Listing, trip plan -> TripPlan, feedback -> Feedback). The sample_data
calls below are placeholders for those collaborators.
"""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from .. import sample_data as data

bp = Blueprint("public", __name__)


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
        "public/listing_detail.html", listing=listing, provider=data.get_provider(listing["provider_id"])
    )


@bp.post("/listings/<int:listing_id>/trip-plan")
def trip_add(listing_id):
    # TODO(TripPlan): add the id, enforce the 50-listing limit, report duplicates.
    flash("Added to your trip plan.", "success")
    return redirect(url_for("public.listing_detail", listing_id=listing_id))


@bp.get("/trip-plan")
def trip_plan():
    return render_template("public/trip_plan.html", items=data.trip_plan_listings())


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
