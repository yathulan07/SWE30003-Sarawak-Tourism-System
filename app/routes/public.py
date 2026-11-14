"""Public discovery routes — Michael's area."""
from flask import Blueprint, render_template

public_bp = Blueprint("public", __name__)


@public_bp.get("/")
def home():
    return render_template("index.html")


@public_bp.get("/listings")
def listings():
    return render_template("placeholder.html", heading="Search and view listings", owner="Michael")
