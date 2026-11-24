"""Staff authentication routes — Jiaqi's area."""
from flask import Blueprint, current_app, redirect, render_template, url_for

auth_bp = Blueprint("auth", __name__)


@auth_bp.get("/login")
def login():
    if current_app.config["DATA_BACKEND"] == "mysql":
        return redirect(url_for("staff.login"))
    return render_template("placeholder.html", heading="Staff login", owner="Jiaqi")
