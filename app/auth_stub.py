"""Compatibility imports for real authentication; start_preview always denies."""
from .auth import (
    admin_required, authenticate, end_session, get_current_staff,
    staff_required, start_preview,
)

__all__ = [
    "admin_required", "authenticate", "end_session", "get_current_staff",
    "staff_required", "start_preview",
]
