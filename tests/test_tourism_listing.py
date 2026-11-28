"""Unit tests for the tourism listing domain model."""

import unittest
from datetime import timezone

from app.domain.tourism_listing import (
    InvalidStatusChangeError,
    ListingValidationError,
    SelfApprovalError,
    TourismListing,
)


class TourismListingTests(unittest.TestCase):
    """Test immutable listing content and lifecycle transitions."""

    def listing(self, status="Draft"):
        """Create a representative listing for each test."""
        return TourismListing.from_row({
            "listing_id": 1,
            "title": "Riverside Heritage",
            "description": "A heritage attraction.",
            "category": "Attraction",
            "location": "Kuching",
            "status": status,
            "provider_id": 3,
            "created_by": 10,
            "last_edited_by": 11,
        })

    def test_clean_content_normalizes_category_alias_and_optional_values(self):
        """Clean canonical and UI category inputs consistently."""
        content = TourismListing.clean_content({
            "title": "  Riverside  ",
            "description": "  Heritage walk  ",
            "category": "attractions",
            "location": "Kuching",
            "booking_url": "https://example.com/visit",
        })
        self.assertEqual(content["title"], "Riverside")
        self.assertEqual(content["category"], "Attraction")
        self.assertIsNone(content["price_info"])

    def test_clean_content_reports_field_errors(self):
        """Return all invalid fields in ListingValidationError.errors."""
        with self.assertRaises(ListingValidationError) as caught:
            TourismListing.clean_content({
                "title": "",
                "description": "",
                "category": "Unknown",
                "location": "Unknown",
                "booking_url": "not-a-url",
            })
        self.assertEqual(
            set(caught.exception.errors),
            {"title", "description", "category", "location", "booking_url"},
        )

    def test_edit_and_submit_changes(self):
        """Edit resets review state and submit moves a complete draft."""
        listing = self.listing()
        changes = listing.changes_for_edit(12, {
            "title": "Riverside",
            "description": "Updated",
            "category": "Attraction",
            "location": "Kuching",
        })
        self.assertEqual(changes["status"], "Draft")
        self.assertEqual(changes["last_edited_by"], 12)
        self.assertIsNone(changes["reviewed_by"])
        self.assertIsNone(changes["reviewed_at"])
        self.assertIsNone(changes["published_at"])
        self.assertEqual(listing.changes_for_submit(), {"status": "Pending Review"})

    def test_publish_rejects_self_approval_and_records_utc(self):
        """Publication rejects creator/editor reviewers and uses UTC."""
        listing = self.listing("Pending Review")
        with self.assertRaises(SelfApprovalError):
            listing.changes_for_publish(10)
        with self.assertRaises(SelfApprovalError):
            listing.changes_for_publish(11)

        changes = listing.changes_for_publish(12)
        self.assertEqual(changes["status"], "Published")
        self.assertEqual(changes["reviewed_by"], 12)
        self.assertEqual(changes["reviewed_at"], changes["published_at"])
        self.assertEqual(changes["reviewed_at"].tzinfo, timezone.utc)

    def test_withdraw_and_public_details(self):
        """Only published listings can be withdrawn; public details omit staff IDs."""
        listing = self.listing("Published")
        self.assertEqual(listing.changes_for_withdraw(), {"status": "Withdrawn"})
        details = listing.public_details()
        self.assertNotIn("created_by", details)
        self.assertNotIn("last_edited_by", details)
        self.assertNotIn("reviewed_by", details)
        with self.assertRaises(InvalidStatusChangeError):
            self.listing("Draft").changes_for_withdraw()

    def test_object_is_frozen_and_search_text_is_lowercase(self):
        """Freeze listing state and provide lowercase search text."""
        listing = self.listing()
        with self.assertRaises(Exception):
            listing.title = "Changed"
        self.assertIn("riverside heritage", listing.search_text())


if __name__ == "__main__":
    unittest.main()
