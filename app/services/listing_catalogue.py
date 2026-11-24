"""Read-only MySQL catalogue shared by public pages and Trip Planning.

Write workflows remain with their assigned owners. get_listing is an internal
all-status lookup; public callers use published_listings/get_published_listing.
"""
from .trip_plan_listing_adapter import CATEGORY_TO_UI


UI_TO_CATEGORY = {value: key for key, value in CATEGORY_TO_UI.items()}
_SELECT = """
    SELECT l.listing_id, l.provider_id, l.title, l.description, l.category,
           l.location, l.address, l.price_info, l.opening_hours, l.facilities,
           l.booking_url, l.status, l.published_at,
           COALESCE(NULLIF(l.contact_phone, ''), p.contact_phone) AS contact_phone,
           COALESCE(NULLIF(l.contact_email, ''), p.contact_email) AS contact_email,
           (SELECT i.file_path FROM listing_images AS i
            WHERE i.listing_id = l.listing_id
            ORDER BY i.sort_order, i.image_id LIMIT 1) AS file_path
    FROM tourism_listings AS l
    LEFT JOIN service_providers AS p ON p.provider_id = l.provider_id
"""


def valid_id(value):
    return type(value) is int and 0 < value <= 4294967295


class ListingCatalogue:
    def __init__(self, database):
        self.database = database

    def get_listing(self, listing_id):
        if not valid_id(listing_id):
            return None
        return self.database.fetch_one(_SELECT + " WHERE l.listing_id = %s", (listing_id,))

    def get_published_listing(self, listing_id):
        if not valid_id(listing_id):
            return None
        return self.database.fetch_one(
            _SELECT + " WHERE l.listing_id = %s AND l.status = %s",
            (listing_id, "Published"))

    def get_plan_listing(self, listing_id):
        """Keep an unavailable ID removable without disclosing draft content."""
        row = self.get_listing(listing_id)
        if row is None or row["status"] == "Published":
            return row
        return {
            "listing_id": row["listing_id"], "status": row["status"],
            "title": (row["title"] if row["status"] == "Withdrawn"
                      else f"Unavailable listing #{row['listing_id']}"),
            "category": row["category"] if row["status"] == "Withdrawn" else "Attraction",
            "location": row["location"] if row["status"] == "Withdrawn" else "Not available",
        }

    def published_listings(self, q="", category="", location=""):
        clauses, params = ["l.status = %s"], ["Published"]
        if category:
            canonical = UI_TO_CATEGORY.get(category, category)
            if canonical not in CATEGORY_TO_UI:
                return []
            clauses.append("l.category = %s")
            params.append(canonical)
        if location:
            clauses.append("l.location = %s")
            params.append(location.strip())
        if q.strip():
            # Search user text literally, including SQL wildcard characters.
            term = q.strip().replace("!", "!!").replace("%", "!%").replace("_", "!_")
            clauses.append("(l.title LIKE %s ESCAPE '!' OR l.description LIKE %s ESCAPE '!')")
            params.extend([f"%{term}%", f"%{term}%"])
        return self.database.fetch_all(
            _SELECT + " WHERE " + " AND ".join(clauses)
            + " ORDER BY l.published_at DESC, l.listing_id DESC", tuple(params))

    def get_provider(self, provider_id):
        if not valid_id(provider_id):
            return None
        return self.database.fetch_one(
            "SELECT provider_id, name, contact_phone, contact_email, website_url, address "
            "FROM service_providers WHERE provider_id = %s", (provider_id,))

    def get_listing_images(self, listing_id):
        if not valid_id(listing_id):
            return []
        return self.database.fetch_all(
            "SELECT image_id, file_path, alt_text, sort_order FROM listing_images "
            "WHERE listing_id = %s ORDER BY sort_order, image_id", (listing_id,))
