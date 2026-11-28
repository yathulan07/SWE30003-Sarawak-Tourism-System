"""Domain model for visitor feedback and its staff-review lifecycle."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Mapping, Optional


FEEDBACK_STATUSES = ("New", "Reviewed", "Addressed")
_STATUS_TRANSITIONS = {"New": "Reviewed", "Reviewed": "Addressed"}


class FeedbackDataError(ValueError):
    """Raised when feedback data cannot be represented by the domain model."""


class FeedbackValidationError(FeedbackDataError):
    """Raised when visitor feedback content fails validation."""

    def __init__(self, errors):
        """Initialize the error with field-specific validation messages."""
        self.errors = dict(errors)
        super().__init__("Feedback content is invalid.")


class InvalidFeedbackStatusChangeError(FeedbackDataError):
    """Raised when feedback cannot move to the requested review status."""


@dataclass(frozen=True)
class Feedback:
    """Represent one immutable row from the feedback table."""

    feedback_id: int
    listing_id: int
    message: str
    status: str
    contact_email: Optional[str] = None
    handled_by: Optional[int] = None
    handled_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row):
        """Build a feedback value from a feedback table row."""
        if not isinstance(row, Mapping):
            raise FeedbackDataError("A feedback row must be a mapping.")

        required = ("feedback_id", "listing_id", "message", "status")
        missing = [field for field in required if field not in row]
        if missing:
            raise FeedbackDataError(
                "Missing feedback fields: " + ", ".join(missing))
        if row["status"] not in FEEDBACK_STATUSES:
            raise FeedbackDataError("The feedback row has an unknown status.")

        return cls(
            feedback_id=row["feedback_id"],
            listing_id=row["listing_id"],
            message=row["message"],
            status=row["status"],
            contact_email=row.get("contact_email"),
            handled_by=row.get("handled_by"),
            handled_at=row.get("handled_at"),
            review_notes=row.get("review_notes"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )

    @staticmethod
    def clean_content(form):
        """Clean and validate visitor feedback form fields."""
        form = form if isinstance(form, Mapping) else {}
        raw_message = form.get("message", "")
        raw_email = form.get("email", form.get("contact_email", ""))
        message = raw_message.strip() if isinstance(raw_message, str) else ""
        email = raw_email.strip() if isinstance(raw_email, str) else ""
        errors = {}

        if not message:
            errors["message"] = "Tell us what is wrong or out of date."
        elif len(message) > 2000:
            errors["message"] = "Message must be 2000 characters or fewer."

        if email:
            if "@" not in email:
                errors["email"] = (
                    "Enter an email address like name@example.com, "
                    "or leave this blank."
                )
            if len(email) > 254:
                errors["email"] = "Email must be 254 characters or fewer."

        if errors:
            raise FeedbackValidationError(errors)
        return {"message": message, "contact_email": email or None}

    def changes_for_status(self, new_status, staff_id):
        """Return review columns for the only permitted next status."""
        if _STATUS_TRANSITIONS.get(self.status) != new_status:
            raise InvalidFeedbackStatusChangeError(
                "Feedback can only move from New to Reviewed, then to Addressed."
            )
        return {
            "status": new_status,
            "handled_by": staff_id,
            "handled_at": datetime.now(timezone.utc),
        }
