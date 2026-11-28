"""Public booking handover route tests."""

import unittest

from app import create_app


class BookingHandoverTests(unittest.TestCase):
    """Verify booking guidance for published listings."""

    def setUp(self):
        """Create a sample-backed public application."""
        self.app = create_app({
            "DATA_BACKEND": "sample",
            "UI_PREVIEW": True,
            "TESTING": True,
            "SECRET_KEY": "booking-handover-test-secret",
        })
        self.client = self.app.test_client()

    def test_online_booking_page_has_external_handover_link(self):
        """Offer a safe external link after explaining the handover."""
        response = self.client.get("/listings/1/book")
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"Booking and payment happen on the provider's own website, not on this site",
            response.data,
        )
        self.assertIn(b"Continue to provider's website", response.data)
        self.assertIn(b"rel=\"noopener noreferrer\"", response.data)
        self.assertIn(b"Back to listing", response.data)

    def test_no_online_booking_shows_provider_contact_details(self):
        """Show provider phone, email, and address when booking URL is absent."""
        response = self.client.get("/listings/3/book")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"This provider has no online booking page", response.data)
        self.assertIn(b"+60 84 000 0003", response.data)
        self.assertIn(b"stay@example.com", response.data)
        self.assertIn(b"Kapit Wharf", response.data)

    def test_unpublished_listing_returns_not_found(self):
        """Do not show booking handover information for non-published listings."""
        self.assertEqual(self.client.get("/listings/8/book").status_code, 404)

    def test_listing_detail_book_button_links_to_handover_page(self):
        """Keep the booking action on-site until the handover page."""
        response = self.client.get("/listings/1")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/listings/1/book"', response.data)
        self.assertNotIn(b'href="https://example.com/book/riverside"', response.data)


if __name__ == "__main__":
    unittest.main()
