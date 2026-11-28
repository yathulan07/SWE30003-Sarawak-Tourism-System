"""Public listing search and result ordering."""

from .. import constants
from ..domain.tourism_listing import TourismListing


_SLUG_TO_CATEGORY = {
    slug: canonical
    for canonical, slug in constants.CATEGORY_TO_UI.items()
}
_STATUS_TO_DATABASE = {
    "draft": "Draft",
    "pending_review": "Pending Review",
    "published": "Published",
    "withdrawn": "Withdrawn",
}


class InvalidSearchError(ValueError):
    """Raised when listing search filters are outside the allowed values."""

    def __init__(self, errors):
        """Initialize the error with field-specific search messages."""
        self.errors = dict(errors)
        super().__init__("Search filters are invalid.")


class Listing:
    """Search published listings from a catalogue using exact filters."""

    def __init__(self, catalogue):
        """Create a listing service for the supplied catalogue."""
        self.catalogue = catalogue

    def search(self, keyword="", category="", location=""):
        """Return published listings matching every validated search term."""
        errors = {}
        if not isinstance(keyword, str) or len(keyword) > 100:
            errors["keyword"] = "Use 100 characters or fewer in the keyword."
        if category and category not in _SLUG_TO_CATEGORY:
            errors["category"] = "Choose a category from the list."
        if location and location not in constants.LOCATIONS:
            errors["location"] = "Choose a location from the list."
        if errors:
            raise InvalidSearchError(errors)

        words = keyword.casefold().split()
        provider_names = {}
        matches = []
        for row in self.catalogue.published_listings():
            domain_listing = self._domain_listing(row)
            provider_id = domain_listing.provider_id
            if provider_id not in provider_names:
                provider = (
                    self.catalogue.get_provider(provider_id)
                    if provider_id is not None else None
                )
                provider_names[provider_id] = (
                    provider.get("name", "") if provider else ""
                )

            if (category
                    and _SLUG_TO_CATEGORY[category] != domain_listing.category):
                continue
            if location and domain_listing.location != location:
                continue

            searchable = (
                domain_listing.search_text() + " "
                + provider_names[provider_id].casefold()
            )
            if all(word in searchable for word in words):
                matches.append(row)

        return sorted(matches, key=lambda row: self._title(row).casefold())

    def latest_published(self, n=3):
        """Return up to n rows in the catalogue's published ordering."""
        if type(n) is not int or n < 0:
            raise ValueError("The number of published listings must be non-negative.")
        return self.catalogue.published_listings()[:n]

    @staticmethod
    def _domain_listing(row):
        """Create a domain model from canonical MySQL or preview row fields."""
        if "listing_id" in row:
            return TourismListing.from_row(row)

        category = row.get("category", "")
        category = _SLUG_TO_CATEGORY.get(category, category)
        status = row.get("status", "")
        status = _STATUS_TO_DATABASE.get(status, status)
        facilities = row.get("facilities")
        if isinstance(facilities, (list, tuple)):
            facilities = " ".join(str(item) for item in facilities)
        adapted = {
            "listing_id": row.get("id"),
            "title": row.get("title"),
            "description": row.get("description") or row.get("summary"),
            "category": category,
            "location": row.get("location"),
            "status": status,
            "facilities": facilities,
            "provider_id": row.get("provider_id"),
        }
        return TourismListing.from_row(adapted)

    @staticmethod
    def _title(row):
        """Read a title from canonical or preview catalogue rows."""
        return row.get("title", "")
