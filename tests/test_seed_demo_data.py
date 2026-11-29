import unittest
from contextlib import contextmanager

from scripts.seed_demo_data import seed_demo_data


class _Cursor:
    def __init__(self, database):
        self.database = database
        self.lastrowid = None
        self._row = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=()):
        if sql.startswith("SELECT provider_id"):
            provider_id = self.database.providers.get(params[0])
            self._row = (
                {"provider_id": provider_id} if provider_id is not None else None)
        elif sql.startswith("INSERT INTO service_providers"):
            provider_id = len(self.database.providers) + 1
            self.database.providers[params[0]] = provider_id
            self.lastrowid = provider_id
        elif sql.startswith("INSERT INTO tourism_listings"):
            self.database.listings.append(params)

    def fetchone(self):
        return self._row


class _Connection:
    def __init__(self, database):
        self.database = database

    def cursor(self, **_kwargs):
        return _Cursor(self.database)


class _Database:
    def __init__(self):
        self.accounts = {}
        self.providers = {}
        self.listings = []

    def fetch_one(self, sql, params=()):
        if "FROM tourism_listings" in sql:
            return {"listing_id": 1} if self.listings else None
        username = params[0]
        staff_id = self.accounts.get(username)
        return {"staff_id": staff_id} if staff_id is not None else None

    @contextmanager
    def transaction(self):
        yield _Connection(self)


class _SessionManager:
    def __init__(self, database):
        self.database = database
        self.created = []

    def create_account(self, username, full_name, password, role):
        self.created.append((username, full_name, password, role))
        staff_id = len(self.database.accounts) + 10
        self.database.accounts[username] = staff_id
        return staff_id


class SeedDemoDataTests(unittest.TestCase):
    def setUp(self):
        self.database = _Database()
        self.sessions = _SessionManager(self.database)
        self.prompts = iter(("adnan-password", "adnan-password",
                             "reviewer-password", "reviewer-password"))
        self.messages = []

    def test_seed_uses_database_values_and_creates_expected_records(self):
        result = seed_demo_data(
            self.database,
            self.sessions,
            password_prompt=lambda _prompt: next(self.prompts),
            output=self.messages.append,
        )

        self.assertFalse(result["skipped"])
        self.assertEqual(len(self.database.listings), 10)
        self.assertEqual(len(self.database.providers), 3)
        self.assertEqual(
            [row[0] for row in self.sessions.created],
            ["adnan", "demo.reviewer"],
        )
        self.assertTrue(all(row[3] == "ManagementUser" for row in self.sessions.created))

        statuses = [row[9] for row in self.database.listings]
        self.assertEqual(statuses.count("Published"), 7)
        self.assertEqual(statuses.count("Pending Review"), 1)
        self.assertEqual(statuses.count("Draft"), 1)
        self.assertEqual(statuses.count("Withdrawn"), 1)

        published = [row for row in self.database.listings if row[9] == "Published"]
        self.assertTrue(all(row[10] == row[11] for row in published))
        self.assertTrue(all(row[12] == self.database.accounts["demo.reviewer"]
                            for row in published))
        self.assertTrue(all(row[13] is not None and row[14] is not None
                            for row in published))

        mulu_listing = next(
            row for row in self.database.listings if row[1] == "Mulu Caves Guided Tour")
        self.assertEqual(mulu_listing[0], self.database.providers["Mulu Adventures"])
        self.assertTrue(any("Inserted 10 tourism listings." in message
                            for message in self.messages))

    def test_existing_listing_skips_all_prompts_and_writes(self):
        self.database.listings.append(("existing",))
        result = seed_demo_data(
            self.database,
            self.sessions,
            password_prompt=lambda _prompt: self.fail("unexpected password prompt"),
            output=self.messages.append,
        )

        self.assertTrue(result["skipped"])
        self.assertEqual(self.database.listings, [("existing",)])
        self.assertEqual(self.database.providers, {})
        self.assertEqual(self.sessions.created, [])
        self.assertEqual(
            self.messages,
            ["Skipped demo seed: tourism_listings already has rows."],
        )
