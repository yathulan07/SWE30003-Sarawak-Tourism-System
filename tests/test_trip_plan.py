"""Trip-plan unit and Flask integration tests; run with unittest discover."""
import re
import unittest
from unittest.mock import patch

from app import create_app
from app import sample_data
from app.domain.trip_plan import (
    TripPlan, TripPlanError, DuplicateListingError, PlanFullError,
    MissingListingError,
)


class TripPlanUnitTests(unittest.TestCase):
    def test_add_prevents_duplicates_and_invalid_ids(self):
        plan = TripPlan()
        plan.add(1)
        with self.assertRaises(DuplicateListingError):
            plan.add(1)
        with self.assertRaises(TripPlanError):
            plan.add("1")
        with self.assertRaises(TripPlanError):
            plan.add(0)
        with self.assertRaises(TripPlanError):
            plan.add(True)
        self.assertEqual(plan.listing_ids, [1])

    def test_limit_50(self):
        plan = TripPlan(range(1, 51))
        self.assertEqual(len(plan), 50)
        with self.assertRaises(PlanFullError):
            plan.add(51)

    def test_reorder_and_remove(self):
        plan = TripPlan([1, 2, 3])
        self.assertTrue(plan.move(2, "up"))
        self.assertEqual(plan.listing_ids, [2, 1, 3])
        self.assertFalse(plan.move(2, "up"))
        plan.remove(1)
        self.assertEqual(plan.listing_ids, [2, 3])
        with self.assertRaises(MissingListingError):
            plan.remove(1)
        with self.assertRaises(TripPlanError):
            plan.move(3, "sideways")


class TripPlanFlaskTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"DATA_BACKEND": "sample", "UI_PREVIEW": True, "TESTING": True, "SECRET_KEY": "trip-test-secret"})
        self.client = self.app.test_client()

    def _token(self, path):
        page = self.client.get(path)
        self.assertEqual(page.status_code, 200)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
        self.assertIsNotNone(match, "Missing CSRF token in form")
        return match.group(1).decode()

    def test_empty_plan_then_add_and_refresh(self):
        self.assertIn(b"Your trip plan is empty", self.client.get("/trip-plan").data)
        token = self._token("/listings/1")
        response = self.client.post("/listings/1/trip-plan", data={"csrf_token": token}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Riverside Heritage Hotel", response.data)
        self.assertRegex(response.data, rb"<strong>1</strong> of 50 listings")
        self.assertIn(b"Riverside Heritage Hotel", self.client.get("/trip-plan").data)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [1])
            self.assertTrue(sess.permanent)

    def test_duplicate_and_unpublished_rejected(self):
        token = self._token("/listings/1")
        self.client.post("/listings/1/trip-plan", data={"csrf_token": token})
        response = self.client.post("/listings/1/trip-plan", data={"csrf_token": token}, follow_redirects=True)
        self.assertIn(b"already in your trip plan", response.data)
        response = self.client.post("/listings/10/trip-plan", data={"csrf_token": token}, follow_redirects=True)
        self.assertIn(b"Only published listings", response.data)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [1])

    def test_move_down_remove(self):
        token = self._token("/listings/1")
        self.client.post("/listings/1/trip-plan", data={"csrf_token": token})
        self.client.post("/listings/2/trip-plan", data={"csrf_token": token})
        self.client.post("/trip-plan/1/down", data={"csrf_token": token})
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [2, 1])
        self.client.post("/trip-plan/1/remove", data={"csrf_token": token})
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [2])

    def test_rejects_missing_csrf(self):
        response = self.client.post("/listings/1/trip-plan", data={})
        self.assertEqual(response.status_code, 400)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("trip_plan_ids", []), [])

    def test_limit_prevents_51st_item(self):
        token = self._token("/listings/1")
        with self.client.session_transaction() as sess:
            sess["trip_plan_ids"] = list(range(2, 52))
        response = self.client.post("/listings/1/trip-plan", data={"csrf_token": token}, follow_redirects=True)
        self.assertIn(b"no more than 50 listings", response.data)
        with self.client.session_transaction() as sess:
            self.assertEqual(len(sess["trip_plan_ids"]), 50)

    def test_withdrawn_listing_shows_notice(self):
        token = self._token("/listings/1")
        self.client.post("/listings/1/trip-plan", data={"csrf_token": token})
        original = sample_data.get_listing

        def get_changed_listing(listing_id):
            item = original(listing_id)
            if listing_id == 1:
                return {**item, "status": "withdrawn"}
            return item

        with patch.object(sample_data, "get_listing", side_effect=get_changed_listing):
            response = self.client.get("/trip-plan")
            self.assertIn(b"No longer available", response.data)
            self.assertIn(b"Riverside Heritage Hotel", response.data)


if __name__ == "__main__":
    unittest.main()
