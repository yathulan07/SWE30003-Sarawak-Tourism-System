"""Opt-in listing-management tests against a fresh disposable MySQL schema.

Set RUN_MYSQL_TESTS=1 and MYSQL_TEST_HOST/PORT/USER/PASSWORD. The account must
be able to CREATE/DROP databases. This suite never selects or drops an
existing database.
"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import os
from pathlib import Path
import re
import unittest
import uuid

from argon2 import PasswordHasher
import mysql.connector

from app import create_app
from app.cli import initialize_database
from app.database import Database
from app.domain.tourism_listing import InvalidStatusChangeError


PASSWORD = "Listing test password 123!"


@unittest.skipUnless(
    os.getenv("RUN_MYSQL_TESTS") == "1",
    "Set RUN_MYSQL_TESTS=1 to run against a disposable MySQL database.",
)
class ListingManagementMySQLTests(unittest.TestCase):
    """Check listing creation, review, publication, and withdrawal in MySQL."""

    @classmethod
    def setUpClass(cls):
        cls.server_options = {
            "host": os.getenv("MYSQL_TEST_HOST", "127.0.0.1"),
            "port": int(os.getenv("MYSQL_TEST_PORT", "3306")),
            "user": os.getenv("MYSQL_TEST_USER", "root"),
            "password": os.getenv("MYSQL_TEST_PASSWORD", ""),
            "connection_timeout": 5,
        }
        cls.name = "sarawak_listing_test_" + uuid.uuid4().hex
        cls.server = mysql.connector.connect(**cls.server_options)
        with cls.server.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE `{cls.name}` CHARACTER SET utf8mb4")
        cls.addClassCleanup(cls.clean_database)
        cls.config = {
            "TESTING": True,
            "SECRET_KEY": "listing-management-mysql-test-key-" * 2,
            "DATA_BACKEND": "mysql",
            "UI_PREVIEW": False,
            "DB_HOST": cls.server_options["host"],
            "DB_PORT": cls.server_options["port"],
            "DB_USER": cls.server_options["user"],
            "DB_PASSWORD": cls.server_options["password"],
            "DB_NAME": cls.name,
        }
        cls.db = Database(cls.config)
        cls.schema = (
            Path(__file__).resolve().parents[1]
            / "sql"
            / "sarawak_tourism_schema_v0_1.sql"
        )
        initialize_database(cls.db, cls.schema)
        cls.password_hash = PasswordHasher().hash(PASSWORD)

    @classmethod
    def clean_database(cls):
        if not re.fullmatch(r"sarawak_listing_test_[0-9a-f]{32}", cls.name):
            raise RuntimeError("Refusing unexpected test database name")
        with cls.server.cursor() as cursor:
            cursor.execute(f"DROP DATABASE `{cls.name}`")
        cls.server.close()

    def setUp(self):
        with self.db.transaction() as connection:
            with connection.cursor() as cursor:
                for table in (
                    "staff_sessions",
                    "feedback",
                    "listing_images",
                    "tourism_listings",
                    "service_providers",
                    "staff_accounts",
                ):
                    cursor.execute("DELETE FROM " + table)
                for staff_id, username in (
                    (1, "creator"),
                    (2, "reviewer"),
                    (3, "reviewer2"),
                ):
                    cursor.execute(
                        "INSERT INTO staff_accounts "
                        "(staff_id, username, full_name, password_hash, role, is_active) "
                        "VALUES (%s, %s, %s, %s, %s, 1)",
                        (
                            staff_id,
                            username,
                            username.title(),
                            self.password_hash,
                            "ManagementUser",
                        ),
                    )

        self.app = create_app(self.config)
        self.client = self.app.test_client()
        self.catalogue = self.app.extensions["listing_catalogue"]

    def csrf(self, client, path="/staff/login"):
        response = client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def login(self, client=None, username="creator"):
        client = client or self.client
        response = client.post(
            "/staff/login",
            data={
                "username": username,
                "password": PASSWORD,
                "csrf_token": self.csrf(client),
            },
        )
        self.assertEqual(response.status_code, 302)
        return client

    def listing_form(self, title="New Sarawak Walk"):
        return {
            "title": title,
            "description": "A guided walk through a local heritage area.",
            "category": "activities",
            "location": "Kuching",
            "action": "save_draft",
        }

    def create_draft(self, client=None, title="New Sarawak Walk"):
        client = client or self.client
        response = client.post(
            "/staff/listings/new",
            data={
                **self.listing_form(title),
                "csrf_token": self.csrf(client, "/staff/listings/new"),
            },
        )
        self.assertEqual(response.status_code, 302)
        row = self.db.fetch_one(
            "SELECT listing_id, status FROM tourism_listings WHERE title = %s",
            (title,),
        )
        self.assertIsNotNone(row)
        return row["listing_id"]

    def post_listing_action(self, client, listing_id, action):
        token = self.csrf(client, "/staff/listings")
        return client.post(
            f"/staff/listings/{listing_id}/{action}",
            data={"csrf_token": token},
        )

    def test_draft_is_hidden_from_tourists(self):
        self.login()
        listing_id = self.create_draft()

        self.assertEqual(self.client.get(f"/listings/{listing_id}").status_code, 404)
        public_list = self.client.get("/listings")
        self.assertEqual(public_list.status_code, 200)
        self.assertNotIn(b"New Sarawak Walk", public_list.data)

    def test_create_form_shows_each_validation_message_beside_its_field(self):
        self.login()
        values = {
            "title": "",
            "description": "",
            "category": "invalid",
            "location": "Nowhere",
            "price": "p" * 256,
            "hours": "h" * 256,
            "facilities": "f" * 1001,
            "booking_url": "not-a-url",
            "provider_id": "not-a-provider",
            "action": "save_draft",
            "csrf_token": self.csrf(self.client, "/staff/listings/new"),
        }
        response = self.client.post("/staff/listings/new", data=values)

        self.assertEqual(response.status_code, 200)
        field_errors = {
            "title": b"Title is required.",
            "description": b"Description is required.",
            "category": b"Choose one of the six listing categories.",
            "location": b"Choose a valid Sarawak location.",
            "price": b"Price information must be 255 characters or fewer.",
            "hours": b"Opening hours must be 255 characters or fewer.",
            "facilities": b"Facilities must be 1000 characters or fewer.",
            "booking_url": b"Booking URL must be an absolute HTTP or HTTPS URL",
            "provider_id": b"Choose a service provider from the list.",
        }
        rendered = response.get_data(as_text=True)
        for field, message in field_errors.items():
            with self.subTest(field=field):
                field_id = f'f-{field}-error'.encode()
                self.assertIn(field_id, response.data)
                self.assertIn(b'aria-describedby="' + field_id + b'"', response.data)
                self.assertIsNotNone(re.search(
                    rf'<p class="field__error" id="f-{re.escape(field)}-error">'
                    rf'.*?{re.escape(message.decode())}</p>',
                    rendered,
                    re.DOTALL,
                ))

    def test_creator_cannot_publish_second_staff_can_and_edit_withdraw_persist(self):
        self.login()
        listing_id = self.create_draft()
        self.assertEqual(self.post_listing_action(
            self.client, listing_id, "submit").status_code, 302)
        self.assertEqual(
            self.db.fetch_one(
                "SELECT status FROM tourism_listings WHERE listing_id = %s",
                (listing_id,),
            )["status"],
            "Pending Review",
        )

        self.post_listing_action(self.client, listing_id, "publish")
        self.assertEqual(
            self.db.fetch_one(
                "SELECT status FROM tourism_listings WHERE listing_id = %s",
                (listing_id,),
            )["status"],
            "Pending Review",
        )

        reviewer = self.login(self.app.test_client(), "reviewer")
        self.assertEqual(
            self.post_listing_action(reviewer, listing_id, "publish").status_code,
            302,
        )
        published = self.db.fetch_one(
            "SELECT status, reviewed_by, reviewed_at, published_at "
            "FROM tourism_listings WHERE listing_id = %s",
            (listing_id,),
        )
        self.assertEqual(published["status"], "Published")
        self.assertEqual(published["reviewed_by"], 2)
        self.assertIsNotNone(published["reviewed_at"])
        self.assertIsNotNone(published["published_at"])
        self.assertEqual(self.client.get(f"/listings/{listing_id}").status_code, 200)
        self.assertIn(b"New Sarawak Walk", self.client.get("/listings").data)

        edit_values = {
            **self.listing_form("Edited Sarawak Walk"),
            "action": "save",
            "csrf_token": self.csrf(self.client, f"/staff/listings/{listing_id}/edit"),
        }
        self.assertEqual(
            self.client.post(
                f"/staff/listings/{listing_id}/edit", data=edit_values
            ).status_code,
            302,
        )
        edited = self.db.fetch_one(
            "SELECT status, last_edited_by, reviewed_by, reviewed_at, published_at "
            "FROM tourism_listings WHERE listing_id = %s",
            (listing_id,),
        )
        self.assertEqual(edited["status"], "Draft")
        self.assertEqual(edited["last_edited_by"], 1)
        self.assertIsNone(edited["reviewed_by"])
        self.assertIsNone(edited["reviewed_at"])
        self.assertIsNone(edited["published_at"])
        self.assertEqual(self.client.get(f"/listings/{listing_id}").status_code, 404)

        self.post_listing_action(self.client, listing_id, "submit")
        self.post_listing_action(reviewer, listing_id, "publish")
        self.post_listing_action(reviewer, listing_id, "withdraw")
        withdrawn = self.db.fetch_one(
            "SELECT status FROM tourism_listings WHERE listing_id = %s",
            (listing_id,),
        )
        self.assertEqual(withdrawn["status"], "Withdrawn")
        self.assertEqual(self.db.fetch_one(
            "SELECT COUNT(*) AS count FROM tourism_listings WHERE listing_id = %s",
            (listing_id,),
        )["count"], 1)
        self.assertEqual(self.client.get(f"/listings/{listing_id}").status_code, 404)

    def test_two_simultaneous_publishers_have_exactly_one_success(self):
        self.login()
        listing_id = self.create_draft("Concurrent Review Walk")
        self.post_listing_action(self.client, listing_id, "submit")

        barrier = Barrier(2)

        def publish(staff_id):
            barrier.wait(timeout=10)
            try:
                return self.catalogue.publish_listing(staff_id, listing_id)
            except InvalidStatusChangeError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(publish, (2, 3)))

        self.assertEqual(sum(result is not None for result in results), 1)
        published = self.db.fetch_one(
            "SELECT status, reviewed_by FROM tourism_listings "
            "WHERE listing_id = %s",
            (listing_id,),
        )
        self.assertEqual(published["status"], "Published")
        self.assertIn(published["reviewed_by"], (2, 3))


if __name__ == "__main__":
    unittest.main()
