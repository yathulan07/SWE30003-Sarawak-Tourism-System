"""Insert the sample tourism data into an empty listings database."""

import getpass
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from app import sample_data
from app.database import Database
from app.services.session_manager import SessionManager


ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = (
    {
        "name": "Mulu Adventures",
        "contact_phone": "+60 85 000 0002",
        "contact_email": "hello@example.com",
        "website_url": "https://example.com/mulu-adventures",
        "address": "Mulu",
    },
    {
        "name": "Riverside Hospitality Sdn Bhd",
        "contact_phone": "+60 82 000 0001",
        "contact_email": "bookings@example.com",
        "website_url": None,
        "address": "Jalan Tepi Sungai, Kuching",
    },
    {
        "name": "Borneo Trail Guides",
        "contact_phone": "+60 85 000 0002",
        "contact_email": "hello@example.com",
        "website_url": None,
        "address": "Lot 12, Miri Waterfront",
    },
)
PROVIDER_NAME_BY_SAMPLE_ID = {
    1: "Riverside Hospitality Sdn Bhd",
    2: "Borneo Trail Guides",
    3: "Borneo Trail Guides",
}
CATEGORY_MAP = {
    "attractions": "Attraction",
    "accommodation": "Accommodation",
    "restaurants": "Restaurant",
    "transport": "Transport",
    "activities": "Activity",
    "events": "Event",
}
STATUS_MAP = {
    "published": "Published",
    "pending_review": "Pending Review",
    "draft": "Draft",
    "withdrawn": "Withdrawn",
}
LISTING_COLUMNS = (
    "provider_id", "title", "description", "category", "location",
    "price_info", "opening_hours", "facilities", "booking_url", "status",
    "created_by", "last_edited_by", "reviewed_by", "reviewed_at",
    "published_at",
)


def _ensure_staff_account(database, session_manager, username, full_name,
                          password_prompt, output):
    row = database.fetch_one(
        "SELECT staff_id FROM staff_accounts WHERE username = %s",
        (username,),
    )
    if row is not None:
        return row["staff_id"], False

    password = password_prompt(f"Password for {username}: ")
    confirmation = password_prompt(f"Confirm password for {username}: ")
    if password != confirmation:
        raise ValueError(f"Passwords did not match for {username}.")
    staff_id = session_manager.create_account(
        username, full_name, password, "ManagementUser")
    output(f"Inserted staff account: {username} (ManagementUser).")
    return staff_id, True


def _listing_values(listing, provider_ids, adnan_id, reviewer_id, published_at):
    status = STATUS_MAP[listing["status"]]
    provider_name = (
        "Mulu Adventures"
        if listing["title"] == "Mulu Caves Guided Tour"
        else PROVIDER_NAME_BY_SAMPLE_ID[listing["provider_id"]]
    )
    return (
        provider_ids[provider_name],
        listing["title"],
        listing["description"],
        CATEGORY_MAP[listing["category"]],
        listing["location"],
        listing["price"] or None,
        listing["hours"] or None,
        ", ".join(listing["facilities"]) or None,
        listing["booking_url"] or None,
        status,
        adnan_id,
        adnan_id,
        reviewer_id if status == "Published" else None,
        published_at if status == "Published" else None,
        published_at if status == "Published" else None,
    )


def seed_demo_data(database, session_manager, password_prompt=None, output=print):
    """Seed staff, providers, and sample listings only when listings are empty."""
    if database.fetch_one(
            "SELECT listing_id FROM tourism_listings LIMIT 1") is not None:
        output("Skipped demo seed: tourism_listings already has rows.")
        return {"skipped": True, "accounts": [], "providers": [], "listings": 0}

    if password_prompt is None:
        password_prompt = getpass.getpass

    adnan_id, adnan_inserted = _ensure_staff_account(
        database, session_manager, "adnan", "Adnan",
        password_prompt, output)
    reviewer_id, reviewer_inserted = _ensure_staff_account(
        database, session_manager, "demo.reviewer", "Demo Reviewer",
        password_prompt, output)

    provider_ids = {}
    inserted_providers = []
    with database.transaction() as connection:
        with connection.cursor(dictionary=True, buffered=True) as cursor:
            for provider in PROVIDERS:
                cursor.execute(
                    "SELECT provider_id FROM service_providers WHERE name = %s",
                    (provider["name"],),
                )
                row = cursor.fetchone()
                if row is None:
                    cursor.execute(
                        "INSERT INTO service_providers "
                        "(name, contact_phone, contact_email, website_url, address) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        (
                            provider["name"], provider["contact_phone"],
                            provider["contact_email"], provider["website_url"],
                            provider["address"],
                        ),
                    )
                    provider_id = cursor.lastrowid
                    inserted_providers.append(provider["name"])
                else:
                    provider_id = row["provider_id"]
                provider_ids[provider["name"]] = provider_id

            columns = ", ".join(LISTING_COLUMNS)
            placeholders = ", ".join(["%s"] * len(LISTING_COLUMNS))
            insert_listing = (
                f"INSERT INTO tourism_listings ({columns}) "
                f"VALUES ({placeholders})"
            )
            published_at = datetime.now(timezone.utc).replace(
                tzinfo=None, microsecond=0)
            for listing in sample_data.LISTINGS:
                cursor.execute(
                    insert_listing,
                    _listing_values(
                        listing, provider_ids, adnan_id, reviewer_id, published_at),
                )

    inserted_accounts = []
    if adnan_inserted:
        inserted_accounts.append("adnan")
    if reviewer_inserted:
        inserted_accounts.append("demo.reviewer")
    output(f"Inserted {len(sample_data.LISTINGS)} tourism listings.")
    if inserted_providers:
        output("Inserted service providers: " + ", ".join(inserted_providers) + ".")
    else:
        output("Inserted no service providers; all three already existed.")
    return {
        "skipped": False,
        "accounts": inserted_accounts,
        "providers": inserted_providers,
        "listings": len(sample_data.LISTINGS),
    }


def main():
    """Load project database settings and run the seed operation."""
    load_dotenv(ROOT / ".env")
    config = {
        "DB_HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "DB_PORT": int(os.getenv("DB_PORT", "3306")),
        "DB_USER": os.getenv("DB_USER", ""),
        "DB_PASSWORD": os.getenv("DB_PASSWORD", ""),
        "DB_NAME": os.getenv("DB_NAME", "sarawak_tourism"),
        "DB_SSL_CA": os.getenv("DB_SSL_CA"),
    }
    database = Database(config)
    sessions = SessionManager(
        database, int(os.getenv("STAFF_SESSION_MINUTES", "30")))
    seed_demo_data(database, sessions)


if __name__ == "__main__":
    main()
