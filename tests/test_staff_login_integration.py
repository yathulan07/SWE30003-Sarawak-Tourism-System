"""Regression coverage for the rendered login and removed preview bypass."""
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import parse_qs, urlsplit

from app import create_app
from app.auth_stub import start_preview


class StaffLoginIntegrationTests(unittest.TestCase):
    def app_for(self, backend="sample", preview=True):
        return create_app({
            "TESTING": True, "SECRET_KEY": "login-regression-tests-only",
            "DATA_BACKEND": backend, "UI_PREVIEW": preview,
            "DB_USER": "test", "DB_NAME": "unused_without_a_staff_cookie",
        })

    def test_preview_controls_are_absent_in_every_supported_mode(self):
        for backend, preview in (("sample", True), ("mysql", False), ("mysql", True)):
            with self.subTest(backend=backend, preview=preview):
                page = self.app_for(backend, preview).test_client().get("/staff/login")
                self.assertNotIn(b"Preview the staff console", page.data)
                self.assertNotIn(b"preview-login", page.data)
                self.assertNotIn(b"not connected to SessionManager", page.data)

    def test_preview_endpoint_cannot_create_a_session(self):
        client = self.app_for().test_client()
        with client.session_transaction() as sess:
            sess["auth_csrf"] = "valid-old-page-token"
        response = client.post("/staff/preview-login", data={
            "role": "administrator", "csrf_token": "valid-old-page-token"})
        self.assertEqual(response.status_code, 404)
        with client.session_transaction() as sess:
            self.assertNotIn("preview_role", sess)

    def test_old_preview_cookie_cannot_authorize_staff_routes(self):
        client = self.app_for().test_client()
        with client.session_transaction() as sess:
            sess["preview_role"] = "administrator"
            sess["trip_plan_ids"] = [1, 2]
        for route in ("/staff/", "/staff/accounts", "/staff/listings"):
            with self.subTest(route=route):
                response = client.get(route)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(urlsplit(response.location).path, "/staff/login")
        with client.session_transaction() as sess:
            self.assertNotIn("preview_role", sess)
            self.assertEqual(sess["trip_plan_ids"], [1, 2])

    def test_sample_mode_does_not_offer_a_password_form_or_bad_password_error(self):
        client = self.app_for().test_client()
        page = client.get("/staff/login")
        self.assertEqual(page.status_code, 503)
        self.assertIn(b"Staff sign-in is unavailable in this preview", page.data)
        self.assertNotIn(b'name="password"', page.data)
        with client.session_transaction() as sess:
            sess["auth_csrf"] = "valid-old-page-token"
        page = client.post("/staff/login", data={
            "username": "demo.admin", "password": "valid-looking-password",
            "csrf_token": "valid-old-page-token"})
        self.assertEqual(page.status_code, 503)
        self.assertNotIn(b"Username or password is incorrect", page.data)

    def test_compatibility_preview_helper_cannot_grant_a_role(self):
        app = self.app_for()
        with app.test_request_context():
            self.assertFalse(start_preview("administrator"))

    def test_legacy_login_uses_the_canonical_handler(self):
        client = self.app_for().test_client()
        response = client.get("/starter/login?next=/staff/accounts")
        self.assertEqual(response.status_code, 302)
        target = urlsplit(response.location)
        self.assertEqual(target.path, "/staff/login")
        self.assertEqual(parse_qs(target.query)["next"], ["/staff/accounts"])
        with client.session_transaction() as sess:
            sess["auth_csrf"] = "valid-old-page-token"
        response = client.post("/starter/login", data={"csrf_token": "valid-old-page-token"})
        self.assertEqual(response.status_code, 503)
        self.assertIn(b"Staff sign-in is unavailable in this preview", response.data)
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_archived_app_cannot_run_its_independent_preview_server(self):
        archived = Path(__file__).resolve().parents[1] / "sarawak-tourism (1)" / "sarawak-tourism"
        result = subprocess.run(
            [sys.executable, "-c", "from app import create_app; create_app()"],
            cwd=archived, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("archived UI prototype", result.stderr)


if __name__ == "__main__":
    unittest.main()
