"""Translate canonical database fields into the existing public UI contract."""
from urllib.parse import urlsplit

from flask import current_app
from werkzeug.local import LocalProxy

from .trip_plan_listing_adapter import normalize_listing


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


class PublicListingData:
    def __init__(self, catalogue):
        self.catalogue = catalogue

    def published_listings(self, **filters):
        return [listing_view(row) for row in self.catalogue.published_listings(**filters)]

    def get_listing(self, listing_id):
        return listing_view(self.catalogue.get_published_listing(listing_id))

    def get_provider(self, provider_id):
        row = self.catalogue.get_provider(provider_id)
        if row is None:
            return None
        return {**row, "id": row["provider_id"], "phone": row["contact_phone"] or "",
                "email": row["contact_email"] or "", "address": row["address"] or "Not provided"}


listing_data = LocalProxy(lambda: current_app.extensions["listing_data"])
