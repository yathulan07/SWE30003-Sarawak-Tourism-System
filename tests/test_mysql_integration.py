"""Opt-in tests against a REAL MySQL server, in a fresh disposable schema.

Set RUN_MYSQL_TESTS=1 and MYSQL_TEST_HOST/PORT/USER/PASSWORD. The account must
be able to CREATE/DROP databases. This suite creates its own random
sarawak_test_<uuid> database and never selects or drops an existing database.
"""
from datetime import timedelta
import os
from pathlib import Path
import re
import unittest
import uuid

from argon2 import PasswordHasher
import mysql.connector

from app import create_app
from app.auth import COOKIE_NAME
from app.cli import initialize_database
from app.database import Database, DatabaseError
from app.services.session_manager import token_hash, utc_now

PASSWORD = "Test-only password 123!"


@unittest.skipUnless(os.getenv("RUN_MYSQL_TESTS") == "1",
                     "Set RUN_MYSQL_TESTS=1 to run against a disposable MySQL database.")
class MySQLIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server_options = {
            "host": os.getenv("MYSQL_TEST_HOST", "127.0.0.1"),
            "port": int(os.getenv("MYSQL_TEST_PORT", "3306")),
            "user": os.getenv("MYSQL_TEST_USER", "root"),
            "password": os.getenv("MYSQL_TEST_PASSWORD", ""),
            "connection_timeout": 5,
        }
        cls.name = "sarawak_test_" + uuid.uuid4().hex
        cls.server = mysql.connector.connect(**cls.server_options)
        with cls.server.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE `{cls.name}` CHARACTER SET utf8mb4")
        cls.addClassCleanup(cls.clean_database)
        cls.config = {
            "TESTING": True, "SECRET_KEY": "integration-test-key-only-" * 3,
            "DATA_BACKEND": "mysql", "UI_PREVIEW": False,
            "DB_HOST": cls.server_options["host"], "DB_PORT": cls.server_options["port"],
            "DB_USER": cls.server_options["user"], "DB_PASSWORD": cls.server_options["password"],
            "DB_NAME": cls.name,
        }
        cls.db = Database(cls.config)
        cls.schema = Path(__file__).resolve().parents[1] / "sql/sarawak_tourism_schema_v0_1.sql"
        initialize_database(cls.db, cls.schema)
        cls.password_hash = PasswordHasher().hash(PASSWORD)

    @classmethod
    def clean_database(cls):
        # Only a generated name, after CREATE succeeded. No user-supplied identifiers.
        if not re.fullmatch(r"sarawak_test_[0-9a-f]{32}", cls.name):
            raise RuntimeError("Refusing unexpected test database name")
        with cls.server.cursor() as cursor:
            cursor.execute(f"DROP DATABASE `{cls.name}`")
        cls.server.close()

    def setUp(self):
        with self.db.transaction() as connection:
            with connection.cursor() as cursor:
                for table in ("staff_sessions", "feedback", "listing_images", "tourism_listings",
                              "service_providers", "staff_accounts"):
                    cursor.execute("DELETE FROM " + table)
                for identifier, username, role, active in (
                    (1, "admin", "Administrator", 1),
                    (2, "manager", "ManagementUser", 1),
                    (3, "disabled", "ManagementUser", 0),
                ):
                    cursor.execute(
                        "INSERT INTO staff_accounts "
                        "(staff_id, username, full_name, password_hash, role, is_active) "
                        "VALUES (%s, %s, %s, %s, %s, %s)",
                        (identifier, username, username.title(), self.password_hash, role, active))
                cursor.execute(
                    "INSERT INTO service_providers "
                    "(provider_id, name, contact_phone, contact_email, address) "
                    "VALUES (1, 'Test Provider', '012345', 'provider@example.test', 'Kuching')")
                for identifier, status in ((101, "Published"), (102, "Published"),
                                           (103, "Pending Review"), (104, "Draft"), (105, "Withdrawn")):
                    cursor.execute(
                        "INSERT INTO tourism_listings "
                        "(listing_id, provider_id, title, description, category, location, "
                        "price_info, opening_hours, facilities, status, created_by, last_edited_by) "
                        "VALUES (%s, 1, %s, %s, 'Activity', 'Kuching', 'MYR 25', '9 am - 5 pm', "
                        "'Parking, toilets', %s, 2, 2)",
                        (identifier, f"MySQL Tour {identifier}", f"Description {identifier}", status))
                cursor.execute(
                    "INSERT INTO listing_images (listing_id, file_path, sort_order) "
                    "VALUES (101, 'img/later.svg', 5), (101, 'img/first.svg', 1)")
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        self.manager = self.app.extensions["session_manager"]
        self.catalogue = self.app.extensions["listing_catalogue"]

    def csrf(self, path="/staff/login"):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def login(self, username="manager", password=PASSWORD, next_path=""):
        token = self.csrf()
        return self.client.post("/staff/login" + next_path,
                                data={"username": username, "password": password,
                                      "csrf_token": token})

    def add(self, identifier):
        token = self.csrf("/listings/101")
        return self.client.post(f"/listings/{identifier}/trip-plan", data={"csrf_token": token})

    def test_schema_tables_constraints_and_session_settings(self):
        info = self.db.fetch_one("SELECT @@session.time_zone AS tz, @@session.sql_mode AS mode")
        self.assertEqual(info["tz"], "+00:00")
        self.assertIn("STRICT_TRANS_TABLES", info["mode"])
        statements = [
            ("INSERT INTO staff_accounts (username, full_name, password_hash) VALUES ('admin', 'X', 'x')", ()),
            ("INSERT INTO listing_images (listing_id, file_path) VALUES (9999, 'x')", ()),
            ("UPDATE tourism_listings SET status = 'published' WHERE listing_id = 101", ()),
            ("UPDATE staff_accounts SET role = 'Visitor' WHERE staff_id = 2", ()),
            ("INSERT INTO listing_images (listing_id, file_path, sort_order) VALUES (101, 'x', 1)", ()),
        ]
        for sql, params in statements:
            with self.subTest(sql=sql), self.assertRaises(DatabaseError):
                self.db.execute(sql, params)

    def test_init_refuses_existing_database_without_changing_rows(self):
        with self.assertRaisesRegex(ValueError, "not empty"):
            initialize_database(self.db, self.schema)
        self.assertEqual(len(self.catalogue.published_listings()), 2)

    def test_public_listings_use_mysql_and_hide_all_other_states(self):
        page = self.client.get("/listings")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"MySQL Tour 101", page.data)
        self.assertNotIn(b"Riverside Heritage", page.data)
        for identifier in (103, 104, 105, 999):
            self.assertEqual(self.client.get(f"/listings/{identifier}").status_code, 404)
            self.assertNotIn(f"MySQL Tour {identifier}".encode(), page.data)

    def test_search_filters_and_sql_injection(self):
        self.assertEqual(len(self.catalogue.published_listings(
            q="101", category="activities", location="Kuching")), 1)
        self.assertEqual(self.catalogue.published_listings(category="unknown"), [])
        self.assertEqual(self.catalogue.published_listings(location="Miri"), [])
        self.assertEqual(self.catalogue.published_listings(q="' OR 1=1 --"), [])
        self.assertEqual(self.catalogue.published_listings(q="%"), [])

    def test_contacts_images_and_ui_field_mapping(self):
        row = self.catalogue.get_listing(101)
        self.assertEqual(row["contact_phone"], "012345")
        self.assertEqual(row["file_path"], "img/first.svg")
        self.assertEqual([x["sort_order"] for x in self.catalogue.get_listing_images(101)], [1, 5])
        self.db.execute("UPDATE tourism_listings SET contact_phone = '0999' WHERE listing_id = 101")
        self.assertEqual(self.catalogue.get_listing(101)["contact_phone"], "0999")
        page = self.client.get("/listings/101")
        self.assertIn(b"MYR 25", page.data)
        self.assertIn(b"9 am - 5 pm", page.data)
        self.assertIn(b"Parking, toilets", page.data)

    def test_optional_provider_and_null_fields_render(self):
        self.db.execute("UPDATE tourism_listings SET provider_id = NULL, price_info = NULL, "
                        "opening_hours = NULL, facilities = NULL WHERE listing_id = 101")
        page = self.client.get("/listings/101")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Not provided", page.data)

    def test_empty_real_database_has_empty_state_not_sample_data(self):
        self.db.execute("UPDATE tourism_listings SET status = 'Withdrawn'")
        self.assertEqual(self.catalogue.published_listings(), [])
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn(b"Riverside Heritage", page.data)

    def test_add_remove_reorder_and_duplicate_prevention_with_mysql_ids(self):
        self.add(101)
        self.add(102)
        duplicate = self.add(101)
        self.assertEqual(duplicate.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [101, 102])
            token = sess["trip_plan_csrf"]
        self.client.post("/trip-plan/102/up", data={"csrf_token": token})
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [102, 101])
        self.client.post("/trip-plan/101/remove", data={"csrf_token": token})
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [102])

    def test_unpublished_and_missing_ids_cannot_be_added(self):
        for identifier in (103, 104, 105, 999):
            self.add(identifier)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("trip_plan_ids", []), [])

    def test_saved_plan_refreshes_after_update_and_withdrawal(self):
        self.add(101)
        self.db.execute("UPDATE tourism_listings SET title = 'Updated MySQL tour' WHERE listing_id = 101")
        self.assertIn(b"Updated MySQL tour", self.client.get("/trip-plan").data)
        self.db.execute("UPDATE tourism_listings SET status = 'Withdrawn' WHERE listing_id = 101")
        page = self.client.get("/trip-plan")
        self.assertIn(b"No longer available", page.data)
        self.assertIn(b"Updated MySQL tour", page.data)
        self.assertEqual(self.client.get("/listings/101").status_code, 404)

    def test_private_draft_edit_is_not_disclosed_to_saved_plan(self):
        self.add(101)
        self.db.execute("UPDATE tourism_listings SET status = 'Draft', title = 'PRIVATE EDIT', "
                        "description = 'SECRET CONTENT' WHERE listing_id = 101")
        page = self.client.get("/trip-plan")
        self.assertIn(b"No longer available", page.data)
        self.assertNotIn(b"PRIVATE EDIT", page.data)
        self.assertNotIn(b"SECRET CONTENT", page.data)

    def test_trip_plan_persists_across_app_restart_and_is_browser_local(self):
        self.add(101)
        cookie = self.client.get_cookie(self.app.config["SESSION_COOKIE_NAME"])
        restarted_app = create_app(self.config)
        same_browser = restarted_app.test_client()
        same_browser.set_cookie(self.app.config["SESSION_COOKIE_NAME"], cookie.value)
        self.assertIn(b"MySQL Tour 101", same_browser.get("/trip-plan").data)
        self.assertIn(b"Your trip plan is empty", restarted_app.test_client().get("/trip-plan").data)

    def test_login_stores_only_hash_and_uses_separate_httponly_cookie(self):
        response = self.login()
        self.assertEqual(response.status_code, 302)
        raw = self.client.get_cookie(COOKIE_NAME).value
        row = self.db.fetch_one("SELECT token_hash FROM staff_sessions")
        self.assertNotEqual(row["token_hash"], raw)
        self.assertEqual(row["token_hash"], token_hash(raw))
        self.assertIn("HttpOnly", response.headers.getlist("Set-Cookie")[0])
        with self.client.session_transaction() as sess:
            self.assertNotIn(raw, str(dict(sess)))
            self.assertNotIn("staff_id", sess)

    def test_invalid_unknown_and_disabled_logins_fail(self):
        for username, password in (("manager", "wrong"), ("unknown", PASSWORD), ("disabled", PASSWORD)):
            page = self.login(username, password)
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"Username or password is incorrect", page.data)
            self.assertIsNone(self.client.get_cookie(COOKIE_NAME))
        self.assertEqual(self.db.fetch_one("SELECT COUNT(*) AS n FROM staff_sessions")["n"], 0)

    def test_staff_and_admin_permissions(self):
        for path in ("/staff/", "/staff/listings", "/staff/providers", "/staff/feedback", "/staff/reports", "/staff/accounts"):
            self.assertEqual(self.client.get(path).status_code, 302)
        self.login()
        self.assertEqual(self.client.get("/staff/").status_code, 200)
        self.assertEqual(self.client.get("/staff/accounts").status_code, 403)
        self.db.execute("UPDATE staff_accounts SET role = 'Administrator' WHERE staff_id = 2")
        page = self.client.get("/staff/accounts")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"manager", page.data)
        self.assertNotIn(self.password_hash.encode(), page.data)

    def test_live_role_downgrade_applies_to_existing_session(self):
        self.login("admin")
        self.assertEqual(self.client.get("/staff/accounts").status_code, 200)
        self.db.execute("UPDATE staff_accounts SET role = 'ManagementUser' WHERE staff_id = 1")
        self.assertEqual(self.client.get("/staff/accounts").status_code, 403)

    def test_expired_session_rejected_and_cookie_removed(self):
        self.login()
        self.manager.clock = lambda: utc_now() + timedelta(minutes=31)
        self.assertEqual(self.client.get("/staff/").status_code, 302)
        self.assertIsNone(self.client.get_cookie(COOKIE_NAME))
        self.assertEqual(self.db.fetch_one("SELECT COUNT(*) AS n FROM staff_sessions")["n"], 0)

    def test_active_session_slides_idle_expiry(self):
        self.login()
        before = self.db.fetch_one("SELECT expires_at FROM staff_sessions")["expires_at"]
        self.manager.clock = lambda: utc_now() + timedelta(minutes=1)
        self.client.get("/staff/")
        after = self.db.fetch_one("SELECT expires_at FROM staff_sessions")["expires_at"]
        self.assertGreater(after, before)

    def test_disabled_account_revokes_existing_session(self):
        self.login()
        self.manager.update_credentials("manager", is_active=False)
        self.assertEqual(self.client.get("/staff/").status_code, 302)
        self.assertIsNone(self.client.get_cookie(COOKIE_NAME))

    def test_password_change_revokes_sessions_and_rejects_old_password(self):
        self.login()
        self.manager.update_credentials("manager", password="New test password 456!")
        self.assertEqual(self.client.get("/staff/").status_code, 302)
        self.assertIsNone(self.manager.authenticate("manager", PASSWORD))
        self.assertIsNotNone(self.manager.authenticate("manager", "New test password 456!"))

    def test_logout_revokes_server_session_and_keeps_trip_plan(self):
        self.add(101)
        self.login()
        with self.client.session_transaction() as sess:
            token = sess["auth_csrf"]
        response = self.client.post("/staff/logout", data={"csrf_token": token})
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.client.get_cookie(COOKIE_NAME))
        self.assertEqual(self.db.fetch_one("SELECT COUNT(*) AS n FROM staff_sessions")["n"], 0)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["trip_plan_ids"], [101])

    def test_csrf_rejection_and_preview_bypass_disabled(self):
        self.assertEqual(self.client.post("/staff/login", data={
            "username": "manager", "password": PASSWORD}).status_code, 400)
        token = self.csrf()
        self.assertEqual(self.client.post("/staff/preview-login", data={
            "role": "administrator", "csrf_token": token}).status_code, 404)
        self.login()
        self.assertEqual(self.client.post("/staff/logout").status_code, 400)
        self.assertEqual(self.client.get("/staff/").status_code, 200)

    def test_login_redirect_cannot_leave_website(self):
        response = self.login(next_path="?next=https://evil.example")
        self.assertEqual(response.location, "/staff/")

    def test_tampered_token_and_forged_preview_role_cannot_authenticate(self):
        self.client.set_cookie(COOKIE_NAME, "x" * 43)
        with self.client.session_transaction() as sess:
            sess["preview_role"] = "administrator"
        self.assertEqual(self.client.get("/staff/accounts").status_code, 302)

    def test_cli_account_creation_duplicate_and_db_check(self):
        runner = self.app.test_cli_runner()
        args = ["create-staff", "--username", "new.staff", "--name", "New Staff"]
        result = runner.invoke(args=args, input=PASSWORD + "\n" + PASSWORD + "\n")
        self.assertEqual(result.exit_code, 0, result.output)
        row = self.db.fetch_one("SELECT password_hash FROM staff_accounts WHERE username = %s", ("new.staff",))
        self.assertTrue(PasswordHasher().verify(row["password_hash"], PASSWORD))
        result = runner.invoke(args=args, input=PASSWORD + "\n" + PASSWORD + "\n")
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("already exists", result.output)
        self.assertEqual(runner.invoke(args=["db-check"]).exit_code, 0)

    def test_weak_password_or_invalid_account_fields_are_rejected(self):
        invalid = [("okname", "Name", "short", "ManagementUser"),
                   ("x", "Name", PASSWORD, "ManagementUser"),
                   ("okname", "", PASSWORD, "ManagementUser"),
                   ("okname", "Name", PASSWORD, "SuperAdmin")]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.manager.create_account(*args)


if __name__ == "__main__":
    unittest.main()
