"""These test only the starter pages, NOT the assignment's completed features."""
import unittest
from app import create_app


class StarterSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app({"TESTING": True}).test_client()

    def test_home_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Explore Sarawak", response.data)

    def test_all_placeholder_routes_load(self):
        for path in ("/listings", "/trip-plan", "/management", "/feedback", "/login"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"not implemented yet", response.data)


if __name__ == "__main__":
    unittest.main()
