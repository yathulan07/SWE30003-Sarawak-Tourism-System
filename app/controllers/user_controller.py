"""Coordinate tourist and staff requests through listing services."""

from ..services.listing_data import (
    PublicListingData,
    FEEDBACK_STATUS_TO_DATABASE,
    FEEDBACK_STATUS_TO_UI,
    feedback_view,
    listing_content,
    listing_form_values,
    listing_validation_errors,
    provider_choice_view,
    provider_view,
    staff_account_view,
    staff_listing_view,
    status_counts_view,
    STATUS_TO_DATABASE,
)
from ..services.statistics import Statistics


class UserController:
    """Return plain listing data while delegating rules to services."""

    def __init__(self, catalogue, listing, listing_data=None,
                 extension_registry=None, feedback_register=None,
                 statistics=None):
        """Create a controller from catalogue, listing, and presentation services."""
        self.catalogue = catalogue
        self.listing = listing
        self.listing_data = listing_data or PublicListingData(catalogue)
        self.extension_registry = extension_registry
        self.feedback_register = feedback_register
        self.statistics = statistics or Statistics(catalogue, feedback_register)

    def search_listings(self, keyword="", category="", location=""):
        """Return presented public listings matching the supplied search."""
        rows = self.listing.search(keyword, category, location)
        return [self.listing_data.present_listing(row) for row in rows]

    def latest_listings(self, n=3):
        """Return up to n recently published listing dictionaries."""
        rows = self.listing.latest_published(n)
        return [self.listing_data.present_listing(row) for row in rows]

    def get_listing_details(self, listing_id):
        """Return public details only for a published listing."""
        row = self.catalogue.get_published_listing(listing_id)
        return self.listing_data.present_listing(row) if row is not None else None

    def get_booking_handover(self, listing_id):
        """Return booking URL and provider details for a published listing."""
        row = self.catalogue.get_published_listing(listing_id)
        if row is None:
            return None
        provider_row = (
            self.catalogue.get_provider(row.get("provider_id"))
            if row.get("provider_id") is not None else None
        )
        public_row = self.listing_data.present_listing(row)
        return {
            "booking_url": public_row.get("booking_url"),
            "provider": provider_view(provider_row, public_row),
        }

    def lookup_listing_for_plan(self, listing_id):
        """Return safe current listing data for a saved trip-plan ID."""
        lookup = (
            self.extension_registry.get("trip_plan_listing_lookup")
            if self.extension_registry is not None else None
        )
        row = (
            lookup(listing_id) if lookup is not None
            else self.catalogue.get_plan_listing(listing_id)
        )
        return self.listing_data.present_listing(row) if row is not None else None

    def listing_rows(self, status=None):
        """Return staff-facing listing rows, optionally filtered by status."""
        database_status = STATUS_TO_DATABASE.get(status, status) if status else None
        rows = self.catalogue.staff_listings(database_status)
        return [staff_listing_view(row) for row in rows]

    def waiting_for_review(self):
        """Return staff-facing listings waiting for review."""
        return self.listing_rows("pending_review")

    def status_counts(self):
        """Return listing counts keyed by UI status slug."""
        return status_counts_view(self.catalogue.status_counts())

    def providers(self):
        """Return provider choices in the staff form contract."""
        return [provider_choice_view(row) for row in self.catalogue.provider_choices()]

    def listing_for_edit(self, listing_id):
        """Return editable form values for one listing."""
        return listing_form_values(self.catalogue.staff_listing(listing_id))

    def create_listing(self, staff_id, content):
        """Create a listing from plain form data and return its identifier."""
        return self.catalogue.create_listing(staff_id, listing_content(content))

    def update_listing(self, staff_id, listing_id, content):
        """Save listing content as a draft."""
        return self.catalogue.save_listing_changes(
            staff_id, listing_id, listing_content(content))

    def submit_listing(self, listing_id):
        """Submit a listing for review."""
        return self.catalogue.submit_listing(listing_id)

    def publish_listing(self, reviewer_id, listing_id):
        """Publish a listing using the signed-in reviewer's identifier."""
        return self.catalogue.publish_listing(reviewer_id, listing_id)

    def withdraw_listing(self, listing_id):
        """Withdraw a published listing."""
        return self.catalogue.withdraw_listing(listing_id)

    def listing_title(self, listing_id):
        """Return a listing title for route messages and related display."""
        row = self.catalogue.staff_listing(listing_id)
        return row["title"]

    def submit_feedback(self, listing_id, message, email):
        """Store feedback only while its associated listing is published."""
        if self.catalogue.get_published_listing(listing_id) is None:
            return None
        return self.feedback_register.submit(listing_id, message, email)

    def list_feedback(self, status=None):
        """Return plain staff feedback rows, optionally filtered by UI status."""
        database_status = FEEDBACK_STATUS_TO_DATABASE.get(status, status)
        return [
            self._feedback_view(item)
            for item in self.feedback_register.list(database_status)
        ]

    def find_feedback(self, feedback_id):
        """Return one plain staff feedback row or None when not found."""
        feedback = self.feedback_register.find(feedback_id)
        return self._feedback_view(feedback) if feedback is not None else None

    def feedback_status_counts(self):
        """Return feedback counts keyed by the staff UI status slugs."""
        counts = dict.fromkeys(FEEDBACK_STATUS_TO_UI.values(), 0)
        for feedback in self.feedback_register.list():
            status = FEEDBACK_STATUS_TO_UI.get(feedback.status)
            if status is not None:
                counts[status] += 1
        return counts

    def reports(self):
        """Return current listing and feedback summaries for staff reports."""
        listing = self.statistics.listing_summary()
        feedback = self.statistics.feedback_summary()
        return {
            **listing,
            "feedback_by_status": feedback["by_status"],
            "feedback_by_listing_title": feedback["by_listing_title"],
        }

    def save_feedback_status(self, feedback_id, staff_id, new_status):
        """Save the next allowed feedback status for a staff member."""
        database_status = FEEDBACK_STATUS_TO_DATABASE.get(
            new_status, new_status)
        return self.feedback_register.save_status(
            feedback_id, staff_id, database_status)

    def _feedback_view(self, feedback):
        """Present feedback without returning domain objects to callers."""
        row = self.catalogue.get_listing(feedback.listing_id)
        title = row["title"] if row is not None else (
            f"Unavailable listing #{feedback.listing_id}"
        )
        return feedback_view(feedback, title)

    def staff_accounts(self):
        """Return account dictionaries without password or session fields."""
        return [staff_account_view(row) for row in self.catalogue.staff_accounts()]

    @staticmethod
    def validation_errors(errors):
        """Map domain validation fields to staff form field names."""
        return listing_validation_errors(errors)
