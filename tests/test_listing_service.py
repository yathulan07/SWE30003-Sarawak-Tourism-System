"""Tests for catalogue-backed listing search and writes."""

from contextlib import contextmanager
import unittest
from unittest.mock import Mock

from app import create_app
from app.services.listing import InvalidSearchError, Listing
from app.services.listing_catalogue import (
    ListingCatalogue,
    ListingNotFoundError,
)
from app.domain.tourism_listing import SelfApprovalError


class ListingSearchTests(unittest.TestCase):
    """Verify search validation, matching, and public route behavior."""

    def setUp(self):
        self.rows = [
            {
                "listing_id": 1,
                "title": "Borneo Riverside Inn",
                "description": "Stay near the old Kuching town.",
                "category": "Accommodation",
                "location": "Kuching",
                "status": "Published",
                "provider_id": 4,
                "facilities": "River views",
            },
            {
                "listing_id": 2,
                "title": "Mulu Caves",
                "description": "Guided rainforest cave tours.",
                "category": "Attraction",
                "location": "Mulu",
                "status": "Published",
                "provider_id": 5,
                "facilities": "Boardwalk",
            },
        ]
        self.catalogue = Mock()
        self.catalogue.published_listings.return_value = self.rows
        self.catalogue.get_provider.side_effect = lambda provider_id: {
            "provider_id": provider_id,
            "name": {4: "Sarawak Stay Co", 5: "Borneo Adventure"}[provider_id],
        }
        self.listing = Listing(self.catalogue)

    def test_search_requires_all_words_and_includes_provider_name(self):
        """Match every keyword word across listing text and provider name."""
        self.assertEqual(
            [row["listing_id"] for row in self.listing.search("sarawak stay")],
            [1],
        )
        self.assertEqual(
            [row["listing_id"] for row in self.listing.search("kuching river")],
            [1],
        )
        self.assertEqual(self.listing.search("sarawak caves"), [])
        self.assertEqual(
            self.listing.search("50%_' OR 1=1 --"),
            [],
        )

    def test_search_filters_category_and_location_exactly(self):
        """Apply validated UI category slugs and exact location matching."""
        result = self.listing.search(category="attractions", location="Mulu")
        self.assertEqual([row["listing_id"] for row in result], [2])
        with self.assertRaises(InvalidSearchError):
            self.listing.search(location="mulu")

    def test_invalid_search_fields_have_exact_messages(self):
        """Reject invalid filters with field-specific required messages."""
        with self.assertRaises(InvalidSearchError) as caught:
            self.listing.search("x" * 101, "unknown", "Unknown")
        self.assertEqual(caught.exception.errors, {
            "keyword": "Use 100 characters or fewer in the keyword.",
            "category": "Choose a category from the list.",
            "location": "Choose a location from the list.",
        })

    def test_public_search_renders_field_errors_and_returns_400(self):
        """Show invalid-filter messages beside the search form controls."""
        app = create_app({
            "DATA_BACKEND": "sample",
            "UI_PREVIEW": True,
            "TESTING": True,
            "SECRET_KEY": "listing-search-test-secret",
        })
        response = app.test_client().get("/listings?category=bad")
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Choose a category from the list.", response.data)
        self.assertIn(b'aria-invalid="true"', response.data)


class _FakeCursor:
    """Small cursor fake recording parameterized statements and row locking."""

    def __init__(self, connection, dictionary):
        self.connection = connection
        self.dictionary = dictionary
        self.row = None
        self.lastrowid = 123

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        self.connection.statements.append((sql, params))
        if sql.lstrip().startswith("SELECT") and "FOR UPDATE" in sql:
            self.row = self.connection.row

    def fetchone(self):
        return self.row


class _FakeConnection:
    """Track transaction effects for catalogue write tests."""

    def __init__(self, row):
        self.row = row
        self.statements = []
        self.committed = False
        self.rolled_back = False

    def cursor(self, dictionary=False, buffered=False):
        return _FakeCursor(self, dictionary)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


class _FakeDatabase:
    """Provide the transaction context expected from Database."""

    def __init__(self, row):
        self.connection = _FakeConnection(row)

    @contextmanager
    def transaction(self):
        try:
            yield self.connection
        except Exception:
            self.connection.rollback()
            raise
        else:
            self.connection.commit()


class ListingCatalogueWriteTests(unittest.TestCase):
    """Verify transactional listing changes and rollback behavior."""

    def setUp(self):
        self.row = {
            "listing_id": 9,
            "provider_id": None,
            "title": "Kuching Heritage",
            "description": "A heritage tour.",
            "category": "Activity",
            "location": "Kuching",
            "price_info": None,
            "opening_hours": None,
            "facilities": None,
            "booking_url": None,
            "status": "Draft",
            "created_by": 2,
            "last_edited_by": 2,
            "reviewed_by": None,
            "reviewed_at": None,
            "published_at": None,
        }
        self.database = _FakeDatabase(self.row)
        self.catalogue = ListingCatalogue(self.database)

    def test_submit_locks_then_updates_only_status(self):
        """Submit in one transaction using a locked row and only status."""
        self.catalogue.submit_listing(9)
        connection = self.database.connection
        self.assertTrue(connection.committed)
        self.assertFalse(connection.rolled_back)
        select_sql, select_params = connection.statements[0]
        self.assertIn("FOR UPDATE", select_sql)
        self.assertEqual(select_params, (9,))
        update_sql, update_params = connection.statements[1]
        self.assertIn("SET status = %s", update_sql)
        self.assertNotIn("DELETE", update_sql)
        self.assertEqual(update_params, ("Pending Review", 9))

    def test_self_approval_rolls_back_without_update(self):
        """A domain rejection rolls back the transaction and issues no update."""
        self.row["status"] = "Pending Review"
        with self.assertRaises(SelfApprovalError):
            self.catalogue.publish_listing(2, 9)
        connection = self.database.connection
        self.assertFalse(connection.committed)
        self.assertTrue(connection.rolled_back)
        self.assertEqual(len(connection.statements), 1)

    def test_missing_listing_raises_not_found_and_rolls_back(self):
        """Missing locked rows raise ListingNotFoundError."""
        self.database.connection.row = None
        with self.assertRaises(ListingNotFoundError):
            self.catalogue.submit_listing(99)
        self.assertTrue(self.database.connection.rolled_back)

    def test_create_inserts_validated_draft_with_staff_ownership(self):
        """Create a draft and assign creator and editor to the same staff ID."""
        identifier = self.catalogue.create_listing(5, {
            "title": "New Listing",
            "description": "A new activity.",
            "category": "Activity",
            "location": "Kuching",
        })
        self.assertEqual(identifier, 123)
        sql, params = self.database.connection.statements[0]
        self.assertIn("status, created_by, last_edited_by", sql)
        self.assertEqual(params[-3:], ("Draft", 5, 5))


if __name__ == "__main__":
    unittest.main()
