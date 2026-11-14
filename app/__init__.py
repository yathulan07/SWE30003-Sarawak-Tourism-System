"""Application factory for the Sarawak Tourism Online System."""
from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(SECRET_KEY="development-only-replace-before-deployment")
    if test_config:
        app.config.update(test_config)

    from .routes.public import public_bp
    from .routes.trip_plan import trip_plan_bp
    from .routes.management import management_bp
    from .routes.feedback import feedback_bp
    from .routes.auth import auth_bp

    for blueprint in (public_bp, trip_plan_bp, management_bp, feedback_bp, auth_bp):
        app.register_blueprint(blueprint)
    return app
