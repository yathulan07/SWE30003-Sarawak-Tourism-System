"""Basic Flask smoke tests after UI integration."""
import unittest
from app import create_app

class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app({"DATA_BACKEND": "sample", "UI_PREVIEW": True, "TESTING": True}).test_client()

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Sarawak", response.data)

    def test_public_navigation(self):
        for path in ("/listings", "/trip-plan"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get("/staff/login").status_code, 503)

if __name__ == "__main__":
    unittest.main()
