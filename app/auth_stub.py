"""Compatibility imports for teammates; authentication now lives in app.auth."""
from .auth import (
    admin_required, authenticate, end_session, get_current_staff,
    staff_required, start_preview,
)

__all__ = [
    "admin_required", "authenticate", "end_session", "get_current_staff",
    "staff_required", "start_preview",
]
