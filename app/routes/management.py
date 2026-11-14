"""Staff listing management routes — Adnan's area."""
from flask import Blueprint, render_template

management_bp = Blueprint("management", __name__)


@management_bp.get("/management")
def management():
    return render_template("placeholder.html", heading="Listing management", owner="Adnan")
