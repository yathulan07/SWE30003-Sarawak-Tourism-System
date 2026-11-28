"""Generate on-demand summaries from the current catalogue and feedback."""

from collections import Counter

from .listing_data import (
    CATEGORY_TO_UI,
    FEEDBACK_STATUS_TO_UI,
    STATUS_TO_UI,
)


class Statistics:
    """Build report counts from the application's current service data."""

    def __init__(self, catalogue, feedback_register):
        self.catalogue = catalogue
        self.feedback_register = feedback_register

    def listing_summary(self):
        """Return listing counts keyed by UI category, location, and status."""
        by_category = Counter()
        by_location = Counter()
        by_status = Counter()
        for listing in self.catalogue.staff_listings():
            category = listing.get("category")
            status = listing.get("status")
            by_category[CATEGORY_TO_UI.get(category, category)] += 1
            by_location[listing.get("location")] += 1
            by_status[STATUS_TO_UI.get(status, status)] += 1
        return {
            "by_category": dict(by_category),
            "by_location": dict(by_location),
            "by_status": dict(by_status),
        }

    def feedback_summary(self):
        """Return feedback counts by UI status and associated listing title."""
        listing_titles = {}
        for listing in self.catalogue.staff_listings():
            listing_id = listing.get("listing_id", listing.get("id"))
            if listing_id is not None:
                listing_titles[listing_id] = listing["title"]

        by_status = Counter()
        by_listing_title = Counter()
        for feedback in self.feedback_register.list():
            status = FEEDBACK_STATUS_TO_UI.get(
                feedback.status, feedback.status)
            title = listing_titles.get(
                feedback.listing_id,
                f"Unavailable listing #{feedback.listing_id}",
            )
            by_status[status] += 1
            by_listing_title[title] += 1
        return {
            "by_status": dict(by_status),
            "by_listing_title": dict(by_listing_title),
        }
