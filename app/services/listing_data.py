"""Translate canonical database fields into the existing public UI contract."""
from urllib.parse import urlsplit

from flask import current_app
from werkzeug.local import LocalProxy

from ..constants import CATEGORY_TO_UI, FEEDBACK_STATUSES
from .trip_plan_listing_adapter import normalize_listing


STATUS_TO_UI = {
    "Draft": "draft",
    "Pending Review": "pending_review",
    "Published": "published",
    "Withdrawn": "withdrawn",
}
STATUS_TO_DATABASE = {value: key for key, value in STATUS_TO_UI.items()}
ROLE_TO_UI = {
    "ManagementUser": "management_user",
    "Administrator": "administrator",
}
FEEDBACK_STATUS_TO_DATABASE = {
    slug: label for slug, label, _badge in FEEDBACK_STATUSES
}
FEEDBACK_STATUS_TO_UI = {
    label: slug for slug, label, _badge in FEEDBACK_STATUSES
}


def feedback_view(feedback, listing_title):
    """Translate a feedback domain value to the staff template contract."""
    submitted = (
        feedback.created_at.strftime("%d %b %Y")
        if feedback.created_at is not None else ""
    )
    return {
        "id": feedback.feedback_id,
        "listing_id": feedback.listing_id,
        "listing_title": listing_title,
        "message": feedback.message,
        "email": feedback.contact_email or "",
        "submitted": submitted,
        "status": FEEDBACK_STATUS_TO_UI.get(feedback.status, feedback.status),
    }


def listing_view(row):
    item = normalize_listing(row)
    if item is None:
        return None
    item["price"] = item.get("price_info") or "Not provided"
    item["hours"] = item.get("opening_hours") or "Not provided"
    facilities = item.get("facilities")
    item["facilities"] = [facilities] if facilities else []
    item["summary"] = (item.get("description") or "")[:200]
    booking_url = item.get("booking_url") or ""
    try:
        parsed = urlsplit(booking_url)
        safe_url = parsed.scheme.lower() in {"https", "http"} and bool(parsed.netloc)
    except ValueError:
        safe_url = False
    item["booking_url"] = booking_url if safe_url else None
    return item


def staff_listing_view(row):
    """Translate a staff listing row to the staff template contract."""
    item = normalize_listing(row)
    if item is None:
        return None
    item["price"] = item.get("price_info") or ""
    item["hours"] = item.get("opening_hours") or ""
    item["summary"] = item.get("summary") or (item.get("description") or "")[:200]
    facilities = item.get("facilities")
    item["facilities"] = facilities if isinstance(facilities, list) else (
        facilities or "")
    item["image"] = item.get("image") or ""
    item["last_editor"] = (
        row.get("last_editor_name")
        or (f"Staff #{row['last_edited_by']}" if row.get("last_edited_by") else "")
    )
    item["updated"] = row.get("updated") or row.get("updated_at") or ""
    item["created_by"] = row.get("created_by")
    item["last_edited_by"] = row.get("last_edited_by")
    return item


def listing_form_values(row):
    """Translate a staff listing row to editable form values."""
    item = staff_listing_view(row)
    if item is None:
        return {}
    return {
        **item,
        "category": item["category"],
        "facilities": item["facilities"],
        "provider_id": item.get("provider_id") or "",
    }


def listing_content(form):
    """Map form names and UI category values to the domain content shape."""
    content = {
        "title": form.get("title", ""),
        "description": form.get("description", ""),
        "category": form.get("category", ""),
        "location": form.get("location", ""),
        "price_info": form.get("price_info", form.get("price", "")),
        "opening_hours": form.get("opening_hours", form.get("hours", "")),
        "facilities": form.get("facilities", ""),
        "booking_url": form.get("booking_url", ""),
        "provider_id": form.get("provider_id", ""),
    }
    category = content["category"]
    content["category"] = next(
        (canonical for canonical, slug in CATEGORY_TO_UI.items() if slug == category),
        category,
    )
    return content


def listing_validation_errors(errors):
    """Map domain validation fields to the corresponding staff form fields."""
    names = {
        "price_info": "price",
        "opening_hours": "hours",
    }
    return {names.get(field, field): message for field, message in errors.items()}


def status_counts_view(counts):
    """Translate canonical listing status keys for staff templates."""
    return {
        STATUS_TO_UI.get(status, status): count
        for status, count in counts.items()
    }


def provider_choice_view(row):
    """Translate a provider database row to a select-option mapping."""
    return {"id": row.get("provider_id", row.get("id")), "name": row["name"]}


def provider_view(row, listing=None):
    """Translate a provider row to the public contact-panel contract."""
    if row is None and listing is None:
        return None
    if row is None and not any(
            listing.get(field)
            for field in ("contact_phone", "contact_email", "address")):
        return None
    provider = {
        "id": row.get("provider_id", row.get("id")) if row else None,
        "name": row.get("name") if row else (
            listing.get("provider_name") or "Provider"
        ),
        "phone": (row.get("contact_phone", row.get("phone", "")) or "")
        if row else "",
        "email": (row.get("contact_email", row.get("email", "")) or "")
        if row else "",
        "address": row.get("address") or "Not provided" if row else "",
    }
    if listing is not None:
        provider["phone"] = listing.get("contact_phone") or provider["phone"]
        provider["email"] = listing.get("contact_email") or provider["email"]
        provider["address"] = listing.get("address") or provider["address"]
        provider["address"] = provider["address"] or "Not provided"
    return provider


def staff_account_view(row):
    """Translate a staff account row to the account template contract."""
    return {
        "name": row.get("full_name", row.get("name", "")),
        "username": row.get("username", ""),
        "role": ROLE_TO_UI.get(row.get("role"), row.get("role", "")),
        "active": bool(row.get("is_active", row.get("active", False))),
    }


class PublicListingData:
    def __init__(self, catalogue):
        self.catalogue = catalogue

    def published_listings(self, **filters):
        return [self.present_listing(row)
                for row in self.catalogue.published_listings(**filters)]

    def present_listing(self, row):
        """Normalize one public row without exposing staff-only fields."""
        if row is None:
            return None
        public_row = {
            key: value for key, value in row.items()
            if key not in {
                "created_by",
                "last_edited_by",
                "reviewed_by",
                "last_editor_name",
            }
        }
        return listing_view(public_row)

    def get_listing(self, listing_id):
        return self.present_listing(self.catalogue.get_published_listing(listing_id))

    def get_provider(self, provider_id):
        row = self.catalogue.get_provider(provider_id)
        return provider_view(row)


class PreviewListingCatalogue:
    """Adapt sample data to the catalogue read interface used in UI preview."""

    def __init__(self, data):
        """Create a read-only catalogue over the preview records."""
        self.data = data

    def published_listings(self, *args, **kwargs):
        """Return preview rows that are published."""
        return self.data.published_listings(*args, **kwargs)

    def get_listing(self, listing_id):
        """Return a preview row by identifier."""
        return self.data.get_listing(listing_id)

    def get_published_listing(self, listing_id):
        """Return a preview row only when it is published."""
        row = self.get_listing(listing_id)
        return row if row and row["status"] == "published" else None

    def get_plan_listing(self, listing_id):
        """Hide private preview content while keeping plan items identifiable."""
        row = self.get_listing(listing_id)
        if row is None or row["status"] == "published":
            return row
        if row["status"] == "withdrawn":
            return row
        return {
            "id": row["id"],
            "title": f"Unavailable listing #{row['id']}",
            "category": "attractions",
            "location": "Not available",
            "status": row["status"],
        }

    def get_provider(self, provider_id):
        """Return a preview provider by identifier."""
        return self.data.get_provider(provider_id)

    def staff_listings(self, status=None):
        """Return preview staff listings, optionally filtered by UI status."""
        rows = self.data.LISTINGS
        return [
            row for row in rows
            if status is None or row["status"] == STATUS_TO_UI.get(status, status)
        ]

    def staff_listing(self, listing_id):
        """Return a preview staff listing or raise ListingNotFoundError."""
        row = self.get_listing(listing_id)
        if row is None:
            from .listing_catalogue import ListingNotFoundError

            raise ListingNotFoundError("Listing not found.")
        return row

    def status_counts(self):
        """Return preview counts keyed by canonical status."""
        preview_counts = self.data.summary_counts()["by_status"]
        return {
            STATUS_TO_DATABASE.get(status, status): count
            for status, count in preview_counts.items()
        }

    def provider_choices(self):
        """Return preview providers as provider-choice rows."""
        return [
            {"provider_id": provider["id"], "name": provider["name"]}
            for provider in self.data.PROVIDERS
        ]

    def staff_accounts(self):
        """Return preview staff account rows."""
        return [
            {
                "full_name": account["name"],
                "username": account.get("username", account.get("email", "")),
                "role": account["role"],
                "is_active": account["active"],
            }
            for account in self.data.STAFF_ACCOUNTS
        ]


listing_data = LocalProxy(lambda: current_app.extensions["listing_data"])
