"""Domain model for tourism listing content and publication lifecycle."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Mapping, Optional
from urllib.parse import urlparse

from ..constants import LOCATIONS


CATEGORIES = (
    "Attraction",
    "Accommodation",
    "Restaurant",
    "Transport",
    "Activity",
    "Event",
)

CATEGORY_ALIASES = {
    "attractions": "Attraction",
    "accommodation": "Accommodation",
    "restaurants": "Restaurant",
    "transport": "Transport",
    "activities": "Activity",
    "events": "Event",
}


class ListingDataError(ValueError):
    """Raised when a listing row or listing data cannot be represented."""


class ListingValidationError(ListingDataError):
    """Raised when submitted listing content fails validation."""

    def __init__(self, errors):
        """Initialize the error with field-specific validation messages."""
        self.errors = dict(errors)
        super().__init__("Listing content is invalid.")


class InvalidStatusChangeError(ListingDataError):
    """Raised when a listing lifecycle transition is not permitted."""


class SelfApprovalError(InvalidStatusChangeError):
    """Raised when a reviewer is also the creator or last editor."""


def _utc_now():
    """Return the current UTC timestamp used for publication fields."""
    return datetime.now(timezone.utc)


def _text(form, field):
    """Read and trim a text field from a form mapping."""
    value = form.get(field, "") if isinstance(form, Mapping) else ""
    return value.strip() if isinstance(value, str) else ""


@dataclass(frozen=True)
class TourismListing:
    """Represent one immutable row from the tourism_listings table."""

    listing_id: int
    title: str
    description: Optional[str]
    category: str
    location: str
    status: str
    price_info: Optional[str] = None
    opening_hours: Optional[str] = None
    facilities: Optional[str] = None
    booking_url: Optional[str] = None
    provider_id: Optional[int] = None
    created_by: Optional[int] = None
    last_edited_by: Optional[int] = None
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    published_at: Optional[datetime] = None

    @classmethod
    def from_row(cls, row):
        """Build a listing from a tourism_listings database row."""
        if not isinstance(row, Mapping):
            raise ListingDataError("A tourism listing row must be a mapping.")

        required = (
            "listing_id",
            "title",
            "category",
            "location",
            "status",
        )
        missing = [field for field in required if field not in row]
        if missing:
            raise ListingDataError(
                "Missing tourism listing fields: " + ", ".join(missing)
            )

        return cls(
            listing_id=row["listing_id"],
            title=row["title"],
            description=row.get("description"),
            category=row["category"],
            location=row["location"],
            status=row["status"],
            price_info=row.get("price_info"),
            opening_hours=row.get("opening_hours"),
            facilities=row.get("facilities"),
            booking_url=row.get("booking_url"),
            provider_id=row.get("provider_id"),
            created_by=row.get("created_by"),
            last_edited_by=row.get("last_edited_by"),
            reviewed_by=row.get("reviewed_by"),
            reviewed_at=row.get("reviewed_at"),
            published_at=row.get("published_at"),
        )

    @staticmethod
    def clean_content(form):
        """Clean and validate listing form content without mutating the form."""
        form = form if isinstance(form, Mapping) else {}
        errors = {}

        title = _text(form, "title")
        description = _text(form, "description")
        raw_category = _text(form, "category")
        category = CATEGORY_ALIASES.get(raw_category, raw_category)
        location = _text(form, "location")
        price_info = _text(form, "price_info")
        opening_hours = _text(form, "opening_hours")
        facilities = _text(form, "facilities")
        booking_url = _text(form, "booking_url")
        raw_provider_id = form.get("provider_id")
        provider_id = None
        if raw_provider_id not in (None, ""):
            if type(raw_provider_id) is int:
                provider_id = raw_provider_id
            elif isinstance(raw_provider_id, str) and raw_provider_id.isdigit():
                provider_id = int(raw_provider_id)
            else:
                errors["provider_id"] = "Choose a service provider from the list."
            if provider_id is not None and not 0 < provider_id <= 4294967295:
                errors["provider_id"] = "Choose a service provider from the list."

        if not title:
            errors["title"] = "Title is required."
        elif len(title) > 150:
            errors["title"] = "Title must be 150 characters or fewer."

        if not description:
            errors["description"] = "Description is required."
        elif len(description) > 5000:
            errors["description"] = "Description must be 5000 characters or fewer."

        if category not in CATEGORIES:
            errors["category"] = "Choose one of the six listing categories."

        if location not in LOCATIONS:
            errors["location"] = "Choose a valid Sarawak location."

        if len(price_info) > 255:
            errors["price_info"] = "Price information must be 255 characters or fewer."
        if len(opening_hours) > 255:
            errors["opening_hours"] = "Opening hours must be 255 characters or fewer."
        if len(facilities) > 1000:
            errors["facilities"] = "Facilities must be 1000 characters or fewer."

        if booking_url:
            parsed = urlparse(booking_url)
            valid_url = (
                parsed.scheme in ("http", "https")
                and bool(parsed.netloc)
                and not any(character.isspace() for character in booking_url)
                and len(booking_url) <= 2048
            )
            if not valid_url:
                errors["booking_url"] = (
                    "Booking URL must be an absolute HTTP or HTTPS URL "
                    "with no spaces and no more than 2048 characters."
                )

        if errors:
            raise ListingValidationError(errors)

        return {
            "title": title,
            "description": description,
            "category": category,
            "location": location,
            "price_info": price_info or None,
            "opening_hours": opening_hours or None,
            "facilities": facilities or None,
            "booking_url": booking_url or None,
            "provider_id": provider_id,
        }

    def changes_for_edit(self, editor_id, content):
        """Return columns for an edit and reset publication metadata."""
        cleaned = self.clean_content(content)
        return {
            **cleaned,
            "status": "Draft",
            "last_edited_by": editor_id,
            "reviewed_by": None,
            "reviewed_at": None,
            "published_at": None,
        }

    def changes_for_submit(self):
        """Return the pending-review status change for a complete draft."""
        if self.status != "Draft":
            raise InvalidStatusChangeError("Only Draft listings can be submitted.")

        required = (self.title, self.description, self.category, self.location)
        if any(not value or not str(value).strip() for value in required):
            raise InvalidStatusChangeError(
                "A listing needs title, description, category and location before submission."
            )
        return {"status": "Pending Review"}

    def changes_for_publish(self, reviewer_id):
        """Return publication columns after approval checks."""
        if self.status != "Pending Review":
            raise InvalidStatusChangeError(
                "Only Pending Review listings can be published."
            )
        if reviewer_id == self.created_by or reviewer_id == self.last_edited_by:
            raise SelfApprovalError(
                "The reviewer cannot be the creator or last editor."
            )

        now = _utc_now()
        return {
            "status": "Published",
            "reviewed_by": reviewer_id,
            "reviewed_at": now,
            "published_at": now,
        }

    def changes_for_withdraw(self):
        """Return the withdrawn status change for a published listing."""
        if self.status != "Published":
            raise InvalidStatusChangeError(
                "Only Published listings can be withdrawn."
            )
        return {"status": "Withdrawn"}

    def public_details(self):
        """Return public listing fields, excluding staff-only identities."""
        return {
            "listing_id": self.listing_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "location": self.location,
            "status": self.status,
            "price_info": self.price_info,
            "opening_hours": self.opening_hours,
            "facilities": self.facilities,
            "booking_url": self.booking_url,
            "provider_id": self.provider_id,
            "reviewed_at": self.reviewed_at,
            "published_at": self.published_at,
        }

    def search_text(self):
        """Return a lowercase searchable representation of public listing text."""
        values = (
            self.title,
            self.description,
            self.location,
            self.category,
            self.facilities,
        )
        return " ".join(str(value) for value in values if value).lower()
