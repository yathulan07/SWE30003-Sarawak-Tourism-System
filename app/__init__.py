"""Flask UI-preview integration for SWE30003.

This connects Michael's templates with the EXISTING group's 11 class files.
It does not implement database access or final staff authentication.
The team's original placeholder blueprints are still accessible at /starter/...
"""
from flask import Flask, render_template, session
from . import constants as c
from . import sample_data
from .auth_stub import get_current_staff


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="development-only-replace-before-deployment",
        UI_PREVIEW=True,
    )
    if test_config:
        app.config.update(test_config)

    # Michael's visitor pages & visual-preview staff console.
    from .routes import public, staff
    app.register_blueprint(public.bp)
    app.register_blueprint(staff.bp, url_prefix="/staff")

    # Preserve teammates' original scaffold blueprints. They remain available
    # for development under /starter until real feature routes are integrated.
    # In particular, do NOT expose a competing /trip-plan handler.
    from .routes.trip_plan import trip_plan_bp
    from .routes.management import management_bp
    from .routes.feedback import feedback_bp
    from .routes.auth import auth_bp
    for blueprint in (trip_plan_bp, management_bp, feedback_bp, auth_bp):
        app.register_blueprint(blueprint, url_prefix="/starter")

    category_map = {slug: {"label": label, "icon": icon} for slug, label, icon in c.CATEGORIES}
    listing_status_map = {slug: {"label": label, "badge": badge} for slug, label, badge in c.LISTING_STATUSES}
    feedback_status_map = {slug: {"label": label, "badge": badge} for slug, label, badge in c.FEEDBACK_STATUSES}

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
            "trip_count": len(session.get("trip_plan_ids", [])),
            "new_feedback_count": sample_data.new_feedback_count(),
            "get_provider": sample_data.get_provider,
        }

    errors = {
        403: ("You don't have access to this page", "Only administrators can manage staff accounts."),
        404: ("We can't find that page", "The link may be out of date, or the listing may have been withdrawn."),
        500: ("Something went wrong on our side", "Try again in a moment."),
    }
    def make_handler(code):
        title, message = errors[code]
        def handler(_error):
            return render_template("errors/error.html", code=code, title=title, message=message), code
        return handler
    for code in errors:
        app.register_error_handler(code, make_handler(code))
    return app
