"""Focused tests for tourism listing validation and lifecycle rules."""

import unittest
from datetime import datetime, timezone

from app.domain.tourism_listing import (
    InvalidStatusChangeError,
    ListingValidationError,
    SelfApprovalError,
    TourismListing,
)


class ListingDomainTests(unittest.TestCase):
    """Exercise all listing status transitions and content boundaries."""

    def listing(self, status="Draft", **changes):
        values = {
            "listing_id": 7,
            "title": "River Walk",
            "description": "A guided walk beside the river.",
            "category": "Activity",
            "location": "Kuching",
            "status": status,
            "created_by": 21,
            "last_edited_by": 22,
        }
        values.update(changes)
        return TourismListing.from_row(values)

    @staticmethod
    def content(**changes):
        values = {
            "title": "River Walk",
            "description": "A guided walk beside the river.",
            "category": "Activity",
            "location": "Kuching",
        }
        values.update(changes)
        return values

    def test_each_valid_status_change(self):
        self.assertEqual(
            self.listing("Draft").changes_for_submit(),
            {"status": "Pending Review"},
        )

        published = self.listing("Pending Review").changes_for_publish(23)
        self.assertEqual(published["status"], "Published")
        self.assertEqual(published["reviewed_by"], 23)
        self.assertEqual(published["reviewed_at"], published["published_at"])
        self.assertEqual(published["reviewed_at"].tzinfo, timezone.utc)

        self.assertEqual(
            self.listing("Published").changes_for_withdraw(),
            {"status": "Withdrawn"},
        )

    def test_all_status_changes_reject_wrong_source_status(self):
        for status in ("Pending Review", "Published", "Withdrawn"):
            with self.subTest(operation="submit", status=status):
                with self.assertRaises(InvalidStatusChangeError):
                    self.listing(status).changes_for_submit()

        for status in ("Draft", "Published", "Withdrawn"):
            with self.subTest(operation="publish", status=status):
                with self.assertRaises(InvalidStatusChangeError):
                    self.listing(status).changes_for_publish(23)

        for status in ("Draft", "Pending Review", "Withdrawn"):
            with self.subTest(operation="withdraw", status=status):
                with self.assertRaises(InvalidStatusChangeError):
                    self.listing(status).changes_for_withdraw()

    def test_self_approval_is_rejected_for_creator_and_last_editor(self):
        pending = self.listing("Pending Review")
        for staff_id in (pending.created_by, pending.last_edited_by):
            with self.subTest(staff_id=staff_id):
                with self.assertRaises(SelfApprovalError):
                    pending.changes_for_publish(staff_id)

    def test_submission_requires_every_required_field(self):
        for field in ("title", "description", "category", "location"):
            with self.subTest(field=field):
                with self.assertRaises(ListingValidationError) as caught:
                    TourismListing.clean_content(self.content(**{field: "  "}))
                self.assertIn(field, caught.exception.errors)

                with self.assertRaises(InvalidStatusChangeError):
                    self.listing("Draft", **{field: "  "}).changes_for_submit()

    def test_editing_published_listing_clears_review_fields_and_returns_to_draft(self):
        reviewed_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
        listing = self.listing(
            "Published",
            reviewed_by=23,
            reviewed_at=reviewed_at,
            published_at=reviewed_at,
        )
        changes = listing.changes_for_edit(24, self.content(title="Updated walk"))

        self.assertEqual(changes["title"], "Updated walk")
        self.assertEqual(changes["status"], "Draft")
        self.assertEqual(changes["last_edited_by"], 24)
        self.assertIsNone(changes["reviewed_by"])
        self.assertIsNone(changes["reviewed_at"])
        self.assertIsNone(changes["published_at"])

    def test_clean_content_accepts_exact_field_limits(self):
        content = TourismListing.clean_content({
            "title": "t" * 150,
            "description": "d" * 5000,
            "category": "Activity",
            "location": "Kuching",
            "price_info": "p" * 255,
            "opening_hours": "h" * 255,
            "facilities": "f" * 1000,
            "booking_url": "https://" + "a" * 2040,
            "provider_id": "4294967295",
        })

        self.assertEqual(len(content["title"]), 150)
        self.assertEqual(len(content["description"]), 5000)
        self.assertEqual(len(content["price_info"]), 255)
        self.assertEqual(len(content["opening_hours"]), 255)
        self.assertEqual(len(content["facilities"]), 1000)
        self.assertEqual(len(content["booking_url"]), 2048)
        self.assertEqual(content["provider_id"], 4294967295)

    def test_clean_content_reports_each_over_limit_field(self):
        with self.assertRaises(ListingValidationError) as caught:
            TourismListing.clean_content({
                "title": "t" * 151,
                "description": "d" * 5001,
                "category": "Activity",
                "location": "Kuching",
                "price_info": "p" * 256,
                "opening_hours": "h" * 256,
                "facilities": "f" * 1001,
                "booking_url": "https://" + "a" * 2041,
                "provider_id": "4294967296",
            })

        self.assertEqual(
            set(caught.exception.errors),
            {
                "title",
                "description",
                "price_info",
                "opening_hours",
                "facilities",
                "booking_url",
                "provider_id",
            },
        )


if __name__ == "__main__":
    unittest.main()
