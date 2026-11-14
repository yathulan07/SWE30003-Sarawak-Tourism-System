"""Feedback and statistics routes — Shania's area."""
from flask import Blueprint, render_template

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.get("/feedback")
def feedback():
    return render_template("placeholder.html", heading="Feedback and reports", owner="Shania")
