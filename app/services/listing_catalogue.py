"""MySQL catalogue for public reads and transactional listing workflows."""

from ..constants import CATEGORY_TO_UI
from ..domain.tourism_listing import TourismListing


STATUSES = ("Draft", "Pending Review", "Published", "Withdrawn")
_CHANGE_COLUMNS = frozenset({
    "provider_id",
    "title",
    "description",
    "category",
    "location",
    "price_info",
    "opening_hours",
    "facilities",
    "booking_url",
    "status",
    "last_edited_by",
    "reviewed_by",
    "reviewed_at",
    "published_at",
})
_ROW_SELECT = """
    SELECT listing_id, provider_id, title, description, category, location,
           price_info, opening_hours, facilities, booking_url, status,
           created_by, last_edited_by, reviewed_by, reviewed_at, published_at
    FROM tourism_listings
"""
_SELECT = """
    SELECT l.listing_id, l.provider_id, l.title, l.description, l.category,
           l.location, l.address, l.price_info, l.opening_hours, l.facilities,
           l.booking_url, l.status, l.created_by, l.last_edited_by,
           l.reviewed_by, l.reviewed_at, l.published_at, l.updated_at,
           p.name AS provider_name, editor.full_name AS last_editor_name,
           COALESCE(NULLIF(l.contact_phone, ''), p.contact_phone) AS contact_phone,
           COALESCE(NULLIF(l.contact_email, ''), p.contact_email) AS contact_email,
           (SELECT i.file_path FROM listing_images AS i
            WHERE i.listing_id = l.listing_id
            ORDER BY i.sort_order, i.image_id LIMIT 1) AS file_path
    FROM tourism_listings AS l
    LEFT JOIN service_providers AS p ON p.provider_id = l.provider_id
    LEFT JOIN staff_accounts AS editor ON editor.staff_id = l.last_edited_by
"""


class ListingNotFoundError(LookupError):
    """Raised when an operation targets a listing that does not exist."""


def valid_id(value):
    """Return whether value is an unsigned MySQL listing identifier."""
    return type(value) is int and 0 < value <= 4294967295


class ListingCatalogue:
    """Read listing data and coordinate all listing writes through transactions."""

    def __init__(self, database):
        """Create a catalogue backed by the shared Database boundary."""
        self.database = database

    def get_listing(self, listing_id):
        """Return a listing row by ID, regardless of status."""
        if not valid_id(listing_id):
            return None
        return self.database.fetch_one(
            _SELECT + " WHERE l.listing_id = %s", (listing_id,))

    def get_published_listing(self, listing_id):
        """Return a listing only when it is published."""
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
        """Return all published rows, or apply legacy filters through Listing."""
        if q or category or location:
            from .listing import InvalidSearchError, Listing

            try:
                return Listing(self).search(q, category, location)
            except InvalidSearchError:
                return []
        return self.database.fetch_all(
            _SELECT + " WHERE l.status = %s "
            "ORDER BY l.published_at DESC, l.listing_id DESC", ("Published",))

    def staff_listings(self, status=None):
        """Return all staff listing rows, optionally limited to a status."""
        query = _SELECT
        params = ()
        if status is not None:
            query += " WHERE l.status = %s"
            params = (status,)
        query += " ORDER BY l.updated_at DESC, l.listing_id DESC"
        return self.database.fetch_all(query, params)

    def staff_listing(self, listing_id):
        """Return one staff listing row or raise ListingNotFoundError."""
        if not valid_id(listing_id):
            raise ListingNotFoundError("Listing not found.")
        row = self.database.fetch_one(
            _SELECT + " WHERE l.listing_id = %s", (listing_id,))
        if row is None:
            raise ListingNotFoundError("Listing not found.")
        return row

    def status_counts(self):
        """Return a count for each canonical listing status."""
        counts = dict.fromkeys(STATUSES, 0)
        rows = self.database.fetch_all(
            "SELECT status, COUNT(*) AS count FROM tourism_listings GROUP BY status")
        for row in rows:
            if row["status"] in counts:
                counts[row["status"]] = row["count"]
        return counts

    def provider_choices(self):
        """Return provider identifiers and names for staff selection controls."""
        return self.database.fetch_all(
            "SELECT provider_id, name FROM service_providers ORDER BY name, provider_id")

    def staff_accounts(self):
        """Return safe staff account fields for the administrator account page."""
        return self.database.fetch_all(
            "SELECT staff_id, username, full_name, role, is_active "
            "FROM staff_accounts ORDER BY username")

    def create_listing(self, staff_id, content):
        """Create a validated draft owned and last edited by the creating staff."""
        cleaned = TourismListing.clean_content(content)
        columns = (
            "provider_id", "title", "description", "category", "location", "price_info",
            "opening_hours", "facilities", "booking_url",
        )
        values = [cleaned[column] for column in columns]
        names = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))
        with self.database.transaction() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO tourism_listings "
                    f"({names}, status, created_by, last_edited_by) "
                    f"VALUES ({placeholders}, %s, %s, %s)",
                    tuple(values + ["Draft", staff_id, staff_id]))
                return cursor.lastrowid

    def save_listing_changes(self, staff_id, listing_id, content):
        """Save listing content as a draft and reset its review metadata."""
        return self._change_listing(
            listing_id, "changes_for_edit", staff_id, content)

    def submit_listing(self, listing_id):
        """Submit a complete draft for review."""
        return self._change_listing(listing_id, "changes_for_submit")

    def publish_listing(self, reviewer_id, listing_id):
        """Publish a pending listing after the domain approval checks."""
        return self._change_listing(
            listing_id, "changes_for_publish", reviewer_id)

    def withdraw_listing(self, listing_id):
        """Withdraw a published listing without deleting it."""
        return self._change_listing(listing_id, "changes_for_withdraw")

    def _change_listing(self, listing_id, method_name, *args):
        """Lock, validate, and update one listing within a transaction."""
        if not valid_id(listing_id):
            raise ListingNotFoundError("Listing not found.")

        with self.database.transaction() as connection:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute(
                    _ROW_SELECT + " WHERE listing_id = %s FOR UPDATE",
                    (listing_id,))
                row = cursor.fetchone()
                if row is None:
                    raise ListingNotFoundError("Listing not found.")

                listing = TourismListing.from_row(row)
                methods = {
                    "changes_for_edit": listing.changes_for_edit,
                    "changes_for_submit": listing.changes_for_submit,
                    "changes_for_publish": listing.changes_for_publish,
                    "changes_for_withdraw": listing.changes_for_withdraw,
                }
                changes = methods[method_name](*args)
                if not changes or not set(changes).issubset(_CHANGE_COLUMNS):
                    raise ValueError("The listing change contains unsupported columns.")

                columns = tuple(changes)
                assignments = ", ".join(f"{column} = %s" for column in columns)
                values = tuple(changes[column] for column in columns) + (listing_id,)
                cursor.execute(
                    f"UPDATE tourism_listings SET {assignments} "
                    "WHERE listing_id = %s", values)
                return listing_id

    def get_provider(self, provider_id):
        """Return provider details by ID."""
        if not valid_id(provider_id):
            return None
        return self.database.fetch_one(
            "SELECT provider_id, name, contact_phone, contact_email, website_url, address "
            "FROM service_providers WHERE provider_id = %s", (provider_id,))

    def get_listing_images(self, listing_id):
        """Return images for a listing in display order."""
        if not valid_id(listing_id):
            return []
        return self.database.fetch_all(
            "SELECT image_id, file_path, alt_text, sort_order FROM listing_images "
            "WHERE listing_id = %s ORDER BY sort_order, image_id", (listing_id,))
