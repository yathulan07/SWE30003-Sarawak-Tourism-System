import re
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app import create_app
from app.services.statistics import Statistics


class _Catalogue:
    def __init__(self, listings):
        self.listings = listings

    def staff_listings(self):
        return self.listings


class _FeedbackRegister:
    def __init__(self, feedback):
        self.feedback = feedback

    def list(self):
        return self.feedback


class StatisticsTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = _Catalogue([
            {
                "listing_id": 1,
                "title": "River Walk",
                "category": "Attraction",
                "location": "Kuching",
                "status": "Published",
            },
            {
                "id": 2,
                "title": "Night Market",
                "category": "events",
                "location": "Sibu",
                "status": "pending_review",
            },
        ])
        self.feedback_register = _FeedbackRegister([
            SimpleNamespace(listing_id=1, status="New"),
            SimpleNamespace(listing_id=1, status="Reviewed"),
            SimpleNamespace(listing_id=2, status="Addressed"),
            SimpleNamespace(listing_id=99, status="New"),
        ])
        self.statistics = Statistics(self.catalogue, self.feedback_register)

    def test_listing_summary_normalizes_database_and_preview_values(self):
        self.assertEqual(self.statistics.listing_summary(), {
            "by_category": {"attractions": 1, "events": 1},
            "by_location": {"Kuching": 1, "Sibu": 1},
            "by_status": {"published": 1, "pending_review": 1},
        })

    def test_feedback_summary_counts_statuses_titles_and_missing_listings(self):
        self.assertEqual(self.statistics.feedback_summary(), {
            "by_status": {"new": 2, "reviewed": 1, "addressed": 1},
            "by_listing_title": {
                "River Walk": 2,
                "Night Market": 1,
                "Unavailable listing #99": 1,
            },
        })

    def test_summaries_are_recomputed_from_current_service_data(self):
        self.feedback_register.feedback.append(
            SimpleNamespace(listing_id=2, status="New"))
        self.catalogue.listings.append({
            "listing_id": 3,
            "title": "New Listing",
            "category": "Restaurant",
            "location": "Miri",
            "status": "Draft",
        })

        self.assertEqual(self.statistics.listing_summary()["by_status"]["draft"], 1)
        self.assertEqual(self.statistics.feedback_summary()["by_status"]["new"], 3)
        self.assertEqual(
            self.statistics.feedback_summary()["by_listing_title"]["Night Market"],
            2,
        )

    def test_preview_reports_and_dashboard_use_live_summaries(self):
        app = create_app({
            "DATA_BACKEND": "sample",
            "UI_PREVIEW": True,
            "TESTING": True,
            "SECRET_KEY": "statistics-test-secret",
        })
        client = app.test_client()
        controller = app.extensions["user_controller"]
        controller.submit_feedback(2, "A new visitor note.", "")

        staff = SimpleNamespace(name="Test staff")
        with patch("app.auth.get_current_staff", return_value=staff):
            reports = client.get("/staff/reports")
            dashboard = client.get("/staff/")

        self.assertEqual(reports.status_code, 200)
        self.assertIn(b"Waterfront Heritage Walk", reports.data)
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b"Aisha Rahman", dashboard.data)
        self.assertRegex(
            dashboard.get_data(as_text=True),
            re.compile(
                r'<p class="stat__value">3</p>\s*'
                r'<p class="stat__label">New feedback</p>'
            ),
        )
