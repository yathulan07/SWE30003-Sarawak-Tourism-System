"""Staff authentication routes — Jiaqi's area."""
from flask import Blueprint, redirect, request, url_for

from ..auth import require_csrf, safe_next
from .staff import login as staff_login

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    # Keep old bookmarks/forms on the same authentication implementation.
    if request.method == "POST":
        # Calling the shared view does not run the staff blueprint's hook.
        require_csrf()
        return staff_login()
    return redirect(url_for("staff.login", next=safe_next(request.args.get("next"))))
