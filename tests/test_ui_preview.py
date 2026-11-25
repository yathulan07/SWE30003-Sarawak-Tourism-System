"""UI preview smoke tests: visual routes only, NOT MySQL or completed backend features."""
import unittest
from app import create_app


class PreviewSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app({"DATA_BACKEND": "sample", "UI_PREVIEW": True, "TESTING": True}).test_client()

    def test_visitor_pages(self):
        for path in ("/", "/listings", "/listings/1", "/trip-plan", "/styleguide"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"<html", response.data.lower())

    def test_login_and_static_css(self):
        self.assertEqual(self.client.get("/staff/login").status_code, 503)
        with self.client.get("/static/css/style.css") as response:
            self.assertEqual(response.status_code, 200)

    def test_legacy_starter_paths_are_preserved(self):
        self.assertEqual(self.client.get("/starter/login").status_code, 302)
        for path in ("/starter/management", "/starter/feedback", "/starter/trip-plan"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)


if __name__ == "__main__":
    unittest.main()
