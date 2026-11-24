"""Additional tests for assignment 3: MySQL integration contract and robustness."""
import unittest
from app import create_app
from app.domain.trip_plan import TripPlan, TripPlanError, PlanFullError
from app.services.trip_plan_listing_adapter import normalize_listing


class DetailedTripPlanTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"DATA_BACKEND": "sample", "UI_PREVIEW": True, "TESTING": True, "SECRET_KEY": "testing-only"})
        self.client = self.app.test_client()

    def test_listing_ids_cannot_be_mutated_by_callers(self):
        plan = TripPlan([1, 2])
        received = plan.listing_ids
        received.append(3)
        self.assertEqual(plan.listing_ids, [1, 2])

    def test_rejects_zero_negative_bool_and_string_ids(self):
        for invalid in (0, -3, True, "1", None):
            with self.subTest(invalid=invalid):
                with self.assertRaises(TripPlanError):
                    TripPlan().add(invalid)

    def test_51st_add_does_not_modify_50_existing_ids(self):
        plan = TripPlan(list(range(1, 51)))
        with self.assertRaises(PlanFullError):
            plan.add(51)
        self.assertEqual(plan.listing_ids, list(range(1, 51)))

    def test_mysql_category_status_and_key_conversion(self):
        row = {"listing_id": 12, "title": "Example", "category": "Activity",
               "location": "Kuching", "status": "Pending Review"}
        result = normalize_listing(row)
        self.assertEqual((result["id"], result["category"], result["status"]),
                         (12, "activities", "pending_review"))
        self.assertNotIn("id", row)  # source data unchanged

    def test_mysql_published_item_can_be_added_via_catalogue_hook(self):
        row = {"listing_id": 1, "title": "MySQL Test Tour", "category": "Activity",
               "location": "Miri", "status": "Published"}
        self.app.extensions["trip_plan_listing_lookup"] = lambda _id: row
        with self.client.session_transaction() as sess:
            sess["trip_plan_csrf"] = "test-token"
        result = self.client.post("/listings/1/trip-plan", data={"csrf_token": "test-token"},
                                  follow_redirects=True)
        self.assertEqual(result.status_code, 200)
        self.assertIn(b"MySQL Test Tour", result.data)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("trip_plan_ids"), [1])

    def test_mysql_non_published_item_is_rejected(self):
        row = {"listing_id": 1, "title": "Hidden Listing", "category": "Attraction",
               "location": "Kuching", "status": "Pending Review"}
        self.app.extensions["trip_plan_listing_lookup"] = lambda _id: row
        with self.client.session_transaction() as sess:
            sess["trip_plan_csrf"] = "test-token"
        result = self.client.post("/listings/1/trip-plan", data={"csrf_token": "test-token"},
                                  follow_redirects=True)
        self.assertIn(b"Only published listings", result.data)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("trip_plan_ids", []), [])

    def test_mysql_withdrawn_item_remains_visible_for_removal(self):
        row = {"listing_id": 1, "title": "Old Tour", "category": "Activity",
               "location": "Kuching", "status": "Withdrawn"}
        self.app.extensions["trip_plan_listing_lookup"] = lambda _id: row
        with self.client.session_transaction() as sess:
            sess["trip_plan_ids"] = [1]
        result = self.client.get("/trip-plan")
        self.assertEqual(result.status_code, 200)
        self.assertIn(b"No longer available", result.data)
        self.assertIn(b"Old Tour", result.data)

    def test_deleted_record_remains_identifiable(self):
        self.app.extensions["trip_plan_listing_lookup"] = lambda _id: None
        with self.client.session_transaction() as sess:
            sess["trip_plan_ids"] = [8]
        result = self.client.get("/trip-plan")
        self.assertIn(b"Unavailable listing #8", result.data)
        self.assertIn(b"No longer available", result.data)

    def test_bad_session_data_cannot_crash_trip_plan(self):
        with self.client.session_transaction() as sess:
            sess["trip_plan_ids"] = ["not-an-int"]
        result = self.client.get("/trip-plan")
        self.assertEqual(result.status_code, 200)
        self.assertIn(b"Your trip plan is empty", result.data)

    def test_invalid_action_returns_404(self):
        with self.client.session_transaction() as sess:
            sess["trip_plan_csrf"] = "test-token"
        result = self.client.post("/trip-plan/1/sideways", data={"csrf_token": "test-token"})
        self.assertEqual(result.status_code, 404)

    def test_cookie_marked_permanent_after_add(self):
        with self.client.session_transaction() as sess:
            sess["trip_plan_csrf"] = "test-token"
        response = self.client.post("/listings/1/trip-plan", data={"csrf_token": "test-token"})
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertTrue(sess.permanent)
            self.assertEqual(sess["trip_plan_ids"], [1])

if __name__ == '__main__':
    unittest.main()
