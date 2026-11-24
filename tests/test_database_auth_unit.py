"""Database/authentication boundaries that do not require a running MySQL server."""
import os
import unittest
from unittest.mock import MagicMock, patch

import mysql.connector

from app import create_app
from app.database import Database, DatabaseError
from app.domain.staff_account import StaffAccount
from app.services.listing_catalogue import ListingCatalogue
from app.services.listing_data import listing_view


class DatabaseUnitTests(unittest.TestCase):
    def setUp(self):
        self.db = Database({"DB_USER": "test-user", "DB_NAME": "test-db", "DB_PASSWORD": "secret"})

    def test_transaction_commits_and_closes(self):
        with patch("app.database.mysql.connector.connect") as connect:
            connection = connect.return_value
            with self.db.transaction() as received:
                self.assertIs(received, connection)
            connection.commit.assert_called_once()
            connection.close.assert_called_once()

    def test_transaction_rolls_back_and_closes_on_application_error(self):
        with patch("app.database.mysql.connector.connect") as connect:
            with self.assertRaises(ValueError):
                with self.db.transaction():
                    raise ValueError("bad input")
            connect.return_value.rollback.assert_called_once()
            connect.return_value.close.assert_called_once()
            connect.return_value.commit.assert_not_called()

    def test_connection_failure_has_safe_error(self):
        with patch("app.database.mysql.connector.connect",
                   side_effect=mysql.connector.Error("secret credentials", errno=1045)):
            with self.assertRaises(DatabaseError) as raised:
                self.db.fetch_one("SELECT 1")
        self.assertNotIn("secret", str(raised.exception))
        self.assertEqual(raised.exception.errno, 1045)

    def test_connections_use_utc_utf8_and_strict_mode(self):
        with patch("app.database.mysql.connector.connect") as connect:
            with self.db.transaction():
                pass
        options = connect.call_args.kwargs
        self.assertEqual(options["time_zone"], "+00:00")
        self.assertEqual(options["charset"], "utf8mb4")
        self.assertIn("STRICT_TRANS_TABLES", options["sql_mode"])
        self.assertFalse(options["autocommit"])

    def test_remote_ca_enables_certificate_and_hostname_checks(self):
        db = Database({"DB_USER": "u", "DB_NAME": "d", "DB_SSL_CA": "/ca.pem"})
        self.assertTrue(db.options["ssl_verify_cert"])
        self.assertTrue(db.options["ssl_verify_identity"])


class CatalogueUnitTests(unittest.TestCase):
    def test_invalid_identifiers_do_not_query_database(self):
        db = MagicMock()
        catalogue = ListingCatalogue(db)
        for value in (True, 0, -1, "1 OR 1=1", None, 2**32):
            with self.subTest(value=value):
                self.assertIsNone(catalogue.get_listing(value))
                self.assertIsNone(catalogue.get_published_listing(value))
        db.fetch_one.assert_not_called()

    def test_filter_values_are_parameters_and_wildcards_are_literal(self):
        db = MagicMock()
        ListingCatalogue(db).published_listings(
            q="50%_' OR 1=1 --", category="activities", location="Miri")
        sql, params = db.fetch_all.call_args.args
        self.assertNotIn("OR 1=1", sql)
        self.assertEqual(params[:3], ("Published", "Activity", "Miri"))
        self.assertIn("50!%!_", params[3])

    def test_draft_content_is_not_sent_to_trip_plan(self):
        db = MagicMock()
        db.fetch_one.return_value = {
            "listing_id": 4, "title": "Private draft", "description": "Secret",
            "category": "Activity", "location": "Miri", "status": "Draft",
            "booking_url": "https://example.com/private", "file_path": "private.png"}
        row = ListingCatalogue(db).get_plan_listing(4)
        self.assertNotIn("Private", str(row))
        self.assertNotIn("description", row)
        self.assertNotIn("file_path", row)
        self.assertEqual(row["status"], "Draft")

    def test_ui_mapping_handles_text_facilities_and_missing_values(self):
        row = listing_view({"listing_id": 1, "category": "Activity", "status": "Published",
                            "facilities": "Parking, toilets", "price_info": None,
                            "opening_hours": "9 am - 5 pm"})
        self.assertEqual(row["facilities"], ["Parking, toilets"])
        self.assertEqual(row["price"], "Not provided")
        self.assertEqual(row["hours"], "9 am - 5 pm")
        self.assertEqual(row["category"], "activities")

    def test_unsafe_booking_urls_are_not_rendered_as_links(self):
        for url in ("javascript:alert(1)", "//evil.test", "data:text/html,x", "https://[broken"):
            with self.subTest(url=url):
                row = listing_view({"listing_id": 1, "status": "Published", "booking_url": url})
                self.assertIsNone(row["booking_url"])


class ConfigurationTests(unittest.TestCase):
    def test_normal_startup_requires_secret(self):
        with patch.dict(os.environ, {}, clear=True), patch("app.load_dotenv"):
            with self.assertRaisesRegex(ValueError, "FLASK_SECRET_KEY"):
                create_app()

    def test_sample_mode_requires_explicit_preview(self):
        with self.assertRaisesRegex(ValueError, "explicit UI_PREVIEW"):
            create_app({"TESTING": True, "DATA_BACKEND": "sample", "UI_PREVIEW": False})

    def test_mysql_bootstrap_registers_shared_catalogue_without_connecting(self):
        with patch("app.database.mysql.connector.connect") as connect:
            app = create_app({"TESTING": True, "SECRET_KEY": "test-key",
                              "DATA_BACKEND": "mysql", "DB_USER": "test", "DB_NAME": "test"})
            connect.assert_not_called()
        self.assertIs(app.extensions["trip_plan_listing_lookup"].__self__,
                      app.extensions["listing_catalogue"])
        self.assertIs(app.extensions["listing_data"].catalogue, app.extensions["listing_catalogue"])

    def test_db_outage_returns_503_without_sample_fallback(self):
        app = create_app({"TESTING": True, "SECRET_KEY": "test-key",
                          "DATA_BACKEND": "mysql", "DB_USER": "test", "DB_NAME": "test"})
        with patch("app.database.mysql.connector.connect",
                   side_effect=mysql.connector.Error("private host/password")):
            response = app.test_client().get("/listings")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"Riverside Heritage", response.data)
        self.assertNotIn(b"private host", response.data)

    def test_domain_permissions_use_canonical_roles(self):
        admin = StaffAccount(1, "admin", "Admin", "Administrator")
        manager = StaffAccount(2, "manager", "Manager", "ManagementUser")
        self.assertTrue(admin.is_admin)
        self.assertFalse(manager.is_admin)
        self.assertEqual(manager.role_label, "Management user")


if __name__ == "__main__":
    unittest.main()
