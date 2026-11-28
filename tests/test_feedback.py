"""Tests for feedback validation, persistence, and route integration."""

from contextlib import contextmanager
from datetime import timezone
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import create_app
from app.domain.feedback import (
    Feedback,
    FeedbackValidationError,
    InvalidFeedbackStatusChangeError,
)
from app.services.feedback_register import (
    FeedbackNotFoundError,
    FeedbackRegister,
)


class FeedbackDomainTests(unittest.TestCase):
    """Verify feedback value validation and status transitions."""

    def test_clean_content_trims_fields_and_accepts_optional_email(self):
        content = Feedback.clean_content({
            "message": "  Updated opening hours  ",
            "email": " visitor@example.com ",
        })
        self.assertEqual(content, {
            "message": "Updated opening hours",
            "contact_email": "visitor@example.com",
        })
        self.assertEqual(
            Feedback.clean_content({"message": "Message", "email": ""})[
                "contact_email"
            ],
            None,
        )

    def test_clean_content_reports_required_and_length_errors(self):
        with self.assertRaises(FeedbackValidationError) as caught:
            Feedback.clean_content({"message": " ", "email": "bad"})
        self.assertIn("message", caught.exception.errors)
        self.assertIn("email", caught.exception.errors)

        with self.assertRaises(FeedbackValidationError) as caught:
            Feedback.clean_content({
                "message": "x" * 2001,
                "email": "a" * 255 + "@example.com",
            })
        self.assertEqual(set(caught.exception.errors), {"message", "email"})

    def test_status_changes_are_sequential_and_record_staff_utc_time(self):
        feedback = Feedback(1, 2, "Message", "New")
        reviewed = feedback.changes_for_status("Reviewed", 7)
        self.assertEqual(reviewed["status"], "Reviewed")
        self.assertEqual(reviewed["handled_by"], 7)
        self.assertEqual(reviewed["handled_at"].tzinfo, timezone.utc)

        addressed = Feedback(
            1, 2, "Message", "Reviewed").changes_for_status("Addressed", 8)
        self.assertEqual(addressed["status"], "Addressed")
        with self.assertRaises(InvalidFeedbackStatusChangeError):
            feedback.changes_for_status("Addressed", 7)


class _FeedbackCursor:
    """Capture register SQL and return a configured feedback row."""

    def __init__(self, connection):
        self.connection = connection
        self.row = None
        self.lastrowid = 41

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


class _FeedbackConnection:
    """Record commit and rollback behavior for register transactions."""

    def __init__(self, row):
        self.row = row
        self.statements = []
        self.committed = False
        self.rolled_back = False

    def cursor(self, dictionary=False, buffered=False):
        return _FeedbackCursor(self)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


class _FeedbackDatabase:
    """Provide transaction behavior for feedback register tests."""

    def __init__(self, row):
        self.connection = _FeedbackConnection(row)

    @contextmanager
    def transaction(self):
        try:
            yield self.connection
        except Exception:
            self.connection.rollback()
            raise
        else:
            self.connection.commit()


class FeedbackRegisterTests(unittest.TestCase):
    """Verify parameterized inserts and locked feedback status updates."""

    def setUp(self):
        self.row = {
            "feedback_id": 12,
            "listing_id": 3,
            "message": "Message",
            "contact_email": None,
            "status": "New",
            "handled_by": None,
            "handled_at": None,
            "review_notes": None,
            "created_at": None,
            "updated_at": None,
        }
        self.database = _FeedbackDatabase(self.row)
        self.register = FeedbackRegister(self.database)

    def test_submit_uses_parameterized_insert(self):
        feedback_id = self.register.submit(3, "  Message  ", "user@example.com")
        self.assertEqual(feedback_id, 41)
        sql, params = self.database.connection.statements[0]
        self.assertIn("VALUES (%s, %s, %s)", sql)
        self.assertEqual(params, (3, "Message", "user@example.com"))
        self.assertTrue(self.database.connection.committed)

    def test_save_status_locks_row_then_updates_review_fields(self):
        self.register.save_status(12, 9, "Reviewed")
        connection = self.database.connection
        self.assertIn("FOR UPDATE", connection.statements[0][0])
        self.assertEqual(connection.statements[0][1], (12,))
        self.assertIn("SET status = %s, handled_by = %s, handled_at = %s",
                      connection.statements[1][0])
        self.assertEqual(connection.statements[1][1][0:2], ("Reviewed", 9))
        self.assertTrue(connection.committed)

    def test_rejected_transition_rolls_back_without_update(self):
        self.row["status"] = "New"
        with self.assertRaises(InvalidFeedbackStatusChangeError):
            self.register.save_status(12, 9, "Addressed")
        connection = self.database.connection
        self.assertTrue(connection.rolled_back)
        self.assertEqual(len(connection.statements), 1)

    def test_missing_feedback_raises_and_rolls_back(self):
        self.database.connection.row = None
        with self.assertRaises(FeedbackNotFoundError):
            self.register.save_status(12, 9, "Reviewed")
        self.assertTrue(self.database.connection.rolled_back)


class FeedbackRouteTests(unittest.TestCase):
    """Verify public submission and staff review through the controller."""

    def setUp(self):
        self.app = create_app({
            "DATA_BACKEND": "sample",
            "UI_PREVIEW": True,
            "TESTING": True,
            "SECRET_KEY": "feedback-route-test-secret",
        })
        self.client = self.app.test_client()
        self.controller = self.app.extensions["user_controller"]

    def test_public_post_saves_feedback_for_a_published_listing(self):
        response = self.client.post("/listings/1/feedback", data={
            "message": "  The phone number changed.  ",
            "email": " visitor@example.com ",
        })
        self.assertEqual(response.status_code, 302)
        rows = self.controller.list_feedback("new")
        self.assertEqual(rows[0]["listing_id"], 1)
        self.assertEqual(rows[0]["message"], "The phone number changed.")
        self.assertEqual(rows[0]["email"], "visitor@example.com")

    def test_public_post_shows_validation_errors_and_preserves_input(self):
        response = self.client.post("/listings/1/feedback", data={
            "message": " ",
            "email": "not-an-email",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Tell us what is wrong or out of date.", response.data)
        self.assertIn(b'value="not-an-email"', response.data)

    def test_unpublished_listing_cannot_receive_feedback(self):
        response = self.client.post("/listings/8/feedback", data={
            "message": "Outdated information",
        })
        self.assertEqual(response.status_code, 404)

    def test_staff_status_route_uses_controller_and_signed_in_staff_id(self):
        with self.client.session_transaction() as session:
            session["auth_csrf"] = "valid-csrf"
        staff = SimpleNamespace(staff_id=17)
        with patch("app.auth.get_current_staff", return_value=staff), patch(
                "app.routes.staff.get_current_staff", return_value=staff):
            page = self.client.get("/staff/feedback?status=new")
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"The tour now starts at the second pier", page.data)
            response = self.client.post("/staff/feedback/1/status", data={
                "status": "reviewed",
                "csrf_token": "valid-csrf",
            })
        self.assertEqual(response.status_code, 302)
        feedback = self.controller.find_feedback(1)
        self.assertEqual(feedback["status"], "reviewed")
        self.assertEqual(self.app.extensions["feedback_register"].find(
            1).handled_by, 17)


if __name__ == "__main__":
    unittest.main()
