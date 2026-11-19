from flask import Flask, render_template

from . import constants as c
from . import sample_data
from .auth_stub import get_current_staff


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="dev-only-change-me",
        UI_PREVIEW=True,  # shows /styleguide and the staff preview buttons
    )
    if config:
        app.config.update(config)

    from .routes import public, staff
    app.register_blueprint(public.bp)
    app.register_blueprint(staff.bp, url_prefix="/staff")

    # Lookup tables so templates never repeat a label ----------------------
    category_map = {s: {"label": label, "icon": icon} for s, label, icon in c.CATEGORIES}
    listing_status_map = {s: {"label": label, "badge": badge} for s, label, badge in c.LISTING_STATUSES}
    feedback_status_map = {s: {"label": label, "badge": badge} for s, label, badge in c.FEEDBACK_STATUSES}

    @app.context_processor
    def inject_globals():
        return {
            "site_name": c.SITE_NAME,
            "categories": c.CATEGORIES,
            "locations": c.LOCATIONS,
            "category_map": category_map,
            "listing_status_map": listing_status_map,
            "feedback_status_map": feedback_status_map,
            "listing_statuses": c.LISTING_STATUSES,
            "feedback_statuses": c.FEEDBACK_STATUSES,
            "max_trip_listings": c.MAX_TRIP_LISTINGS,
            "role_labels": c.ROLES,
            "current_staff": get_current_staff(),
            # TODO(TripPlan owner): read the real plan size for this device.
            # If you keep the plan in the browser, call STO.setTripCount(n) from app.js.
            "trip_count": len(sample_data.TRIP_PLAN_IDS),
            # TODO(Feedback owner): count of feedback with status New.
            "new_feedback_count": sample_data.new_feedback_count(),
            "get_provider": sample_data.get_provider,
        }

    # Error pages --------------------------------------------------------
    errors = {
        403: ("You don't have access to this page", "Only administrators can manage staff accounts. Ask an administrator if you need a change."),
        404: ("We can't find that page", "The link may be out of date, or the listing may have been withdrawn."),
        500: ("Something went wrong on our side", "Try again in a moment. If it keeps happening, tell the tourism association."),
    }

    def make_handler(code):
        title, message = errors[code]

        def handler(_error):
            return render_template("errors/error.html", code=code, title=title, message=message), code
        return handler

    for code in errors:
        app.register_error_handler(code, make_handler(code))

    return app
