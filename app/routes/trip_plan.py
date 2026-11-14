"""Trip planning routes — Yathulan's area."""
from flask import Blueprint, render_template

trip_plan_bp = Blueprint("trip_plan", __name__)


@trip_plan_bp.get("/trip-plan")
def trip_plan():
    return render_template("placeholder.html", heading="Trip plan", owner="Yathulan")
