"""Flask factory: MySQL by default, with an explicit isolated UI preview."""
from datetime import timedelta
import os
from pathlib import Path
import secrets

from dotenv import load_dotenv
from flask import Flask, g, render_template, session

from . import constants as c
from . import sample_data
from .auth import csrf_token, get_current_staff, write_staff_cookie
from .database import DatabaseError


def env_bool(name, default=False):
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes"}


def create_app(test_config=None):
    # Tests select their data source explicitly and never load a developer's .env.
    if not test_config or not test_config.get("TESTING"):
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY"),
        DATA_BACKEND=os.getenv("DATA_BACKEND", "mysql"),
        UI_PREVIEW=env_bool("UI_PREVIEW"),
        DB_HOST=os.getenv("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.getenv("DB_PORT", "3306")),
        DB_USER=os.getenv("DB_USER", ""),
        DB_PASSWORD=os.getenv("DB_PASSWORD", ""),
        DB_NAME=os.getenv("DB_NAME", "sarawak_tourism"),
        DB_SSL_CA=os.getenv("DB_SSL_CA"),
        STAFF_SESSION_MINUTES=int(os.getenv("STAFF_SESSION_MINUTES", "30")),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=env_bool("SESSION_COOKIE_SECURE"),
        PERMANENT_SESSION_LIFETIME=timedelta(days=31),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    if app.config["DATA_BACKEND"] not in {"mysql", "sample"}:
        raise ValueError("DATA_BACKEND must be mysql or sample.")
    if app.config["DATA_BACKEND"] == "sample" and not app.config["UI_PREVIEW"]:
        raise ValueError("Sample data requires explicit UI_PREVIEW=true.")
    if not app.config["SECRET_KEY"]:
        if app.config["DATA_BACKEND"] == "sample":
            app.config["SECRET_KEY"] = secrets.token_hex(32)
        else:
            raise ValueError("Set FLASK_SECRET_KEY in .env. See docs/integration/DATABASE_AUTH_SETUP.md.")
    if (app.config["DATA_BACKEND"] == "mysql" and not app.testing
            and len(app.config["SECRET_KEY"]) < 32):
        raise ValueError("FLASK_SECRET_KEY must contain at least 32 random characters.")

    from .bootstrap.tourism_system import TourismSystem
    TourismSystem(app)
    from .cli import register_commands
    register_commands(app)
    app.after_request(write_staff_cookie)

    from .routes import public, staff
    app.register_blueprint(public.bp)
    app.register_blueprint(staff.bp, url_prefix="/staff")

    # Preserve the original scaffold routes for teammates.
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
            "csrf_token": csrf_token,
            "trip_count": len(session.get("trip_plan_ids", [])),
            "new_feedback_count": (sample_data.new_feedback_count()
                                   if app.config["DATA_BACKEND"] == "sample" else None),
            "get_provider": app.extensions["listing_data"].get_provider,
        }

    errors = {
        400: ("The request could not be accepted", "Reload the page and try again."),
        403: ("You don't have access to this page", "Only administrators can manage staff accounts."),
        404: ("We can't find that page", "The link may be out of date, or the listing may have been withdrawn."),
        500: ("Something went wrong on our side", "Try again in a moment."),
        503: ("The service is temporarily unavailable", "Please try again in a moment."),
    }

    def make_handler(code):
        title, message = errors[code]
        def handler(_error):
            return render_template("errors/error.html", code=code, title=title, message=message), code
        return handler
    for code in errors:
        app.register_error_handler(code, make_handler(code))

    @app.errorhandler(DatabaseError)
    def database_failure(_error):
        # Rendering the error must not retry the same failing session lookup.
        g.current_staff = None
        return make_handler(503)(_error)

    return app
