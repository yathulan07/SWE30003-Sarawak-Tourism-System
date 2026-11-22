"""Read-only adapter between TripPlan and the shared listing catalogue.

Until Jiaqi's MySQL-backed ListingCatalogue is registered, public demo data is
used. A catalogue that returns the canonical MySQL v0.1 field names may be
registered as: app.extensions["trip_plan_listing_lookup"] = catalogue.get_listing
This does not create a new database connector or modify the schema.
"""
from flask import current_app
from .. import sample_data

# MySQL (singular labels) -> Michael's current UI (plural slugs).
CATEGORY_TO_UI = {
    "Attraction": "attractions",
    "Accommodation": "accommodation",
    "Restaurant": "restaurants",
    "Transport": "transport",
    "Activity": "activities",
    "Event": "events",
}


def normalize_listing(raw):
    """Normalize public listing keys and statuses without mutating source data."""
    if raw is None:
        return None
    item = dict(raw)
    if "id" not in item:
        item["id"] = item["listing_id"]
    item["id"] = int(item["id"])
    item["status"] = str(item.get("status", "")).strip().lower().replace(" ", "_")
    original_category = str(item.get("category", ""))
    item["category"] = CATEGORY_TO_UI.get(original_category, original_category.lower())
    # UI may display an image if supplied by the shared catalogue. The schema
    # stores file references in listing_images, so the DB owner supplies a joined
    # image path if one is available.
    item.setdefault("image", item.get("file_path") or None)
    item.setdefault("summary", item.get("description") or "")
    item.setdefault("location", "Not provided")
    return item


def get_listing_for_plan(listing_id):
    """Fetch current listing by ID from the registered catalogue or demo data.

    This integration seam is intentionally small and isolated from other public
    routes; Michael/Jiaqi can register the real catalogue without rewriting
    TripPlan.add/remove/move or changing the database table names.
    """
    lookup = current_app.extensions.get("trip_plan_listing_lookup")
    raw = lookup(listing_id) if lookup is not None else sample_data.get_listing(listing_id)
    return normalize_listing(raw)
