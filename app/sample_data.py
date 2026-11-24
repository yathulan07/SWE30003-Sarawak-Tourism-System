"""PLACEHOLDER CONTENT so the pages have something to show.

None of this is real: the businesses, prices, hours and people are invented.
Each module owner replaces the helpers below with calls to the real classes
(ListingCatalogue, Listing, TripPlan, Feedback, Statistics, SessionManager).
Templates only rely on the field names used here, so keep those stable.
"""
from collections import Counter

PROVIDERS = [
    {"id": 1, "name": "Riverside Hospitality Sdn Bhd", "phone": "+60 82 000 0001",
     "email": "bookings@example.com", "address": "Jalan Tepi Sungai, Kuching", "listings": 2},
    {"id": 2, "name": "Borneo Trail Guides", "phone": "+60 85 000 0002",
     "email": "hello@example.com", "address": "Lot 12, Miri Waterfront", "listings": 3},
    {"id": 3, "name": "Kapit Longhouse Cooperative", "phone": "+60 84 000 0003",
     "email": "stay@example.com", "address": "Kapit Wharf", "listings": 1},
]

LISTINGS = [
    {"id": 1, "title": "Riverside Heritage Hotel", "category": "accommodation", "location": "Kuching",
     "summary": "Rooms in a restored shophouse a short walk from the Kuching waterfront.",
     "description": "Forty rooms in a restored shophouse row, each with a river or courtyard view. Breakfast with local dishes is served on the first floor. The front desk can arrange airport transfers and boat trips.",
     "price": "From RM 180 per night", "hours": "Front desk open 24 hours",
     "facilities": ["Wi-Fi", "Breakfast included", "Airport transfer", "Air conditioning"],
     "image": None, "provider_id": 1, "booking_url": "https://example.com/book/riverside",
     "status": "published", "last_editor": "Daniel Lau", "updated": "12 Nov 2026"},
    {"id": 2, "title": "Waterfront Heritage Walk", "category": "activities", "location": "Kuching",
     "summary": "A guided two-hour walk through the old bazaar, temples and riverside.",
     "description": "A local guide leads small groups past the old bazaar, clan temples and the riverfront. The route is flat and suits most visitors. Groups meet at the main pier.",
     "price": "RM 25 per person", "hours": "Daily at 8:00 and 16:30",
     "facilities": ["Local guide", "Water provided"],
     "image": None, "provider_id": 2, "booking_url": "https://example.com/book/heritage-walk",
     "status": "published", "last_editor": "Aisha Rahman", "updated": "10 Nov 2026"},
    {"id": 3, "title": "Longhouse Homestay Experience", "category": "accommodation", "location": "Kapit",
     "summary": "Stay a night in a riverside longhouse and share a meal with the host family.",
     "description": "Guests sleep in a guest room within a working longhouse and join the evening meal. Boat transfers from Kapit wharf take about 90 minutes. Hosts take bookings by phone or email.",
     "price": "RM 120 per person, meals included", "hours": "Check-in 14:00 to 18:00",
     "facilities": ["Meals included", "Boat transfer", "Shared bathroom"],
     "image": None, "provider_id": 3, "booking_url": "",
     "status": "published", "last_editor": "Daniel Lau", "updated": "08 Nov 2026"},
    {"id": 4, "title": "Mulu Caves Guided Tour", "category": "attractions", "location": "Mulu",
     "summary": "A half-day guided visit to two show caves with boardwalk access.",
     "description": "A park guide takes small groups through two show caves on lit boardwalks. Wear sturdy shoes. Tours run in the morning and may close after heavy rain.",
     "price": "RM 60 per adult", "hours": "Tours at 9:00 and 14:00",
     "facilities": ["Park guide", "Boardwalk access", "Wheelchair access to the first cave"],
     "image": None, "provider_id": 2, "booking_url": "https://example.com/book/mulu-caves",
     "status": "published", "last_editor": "Aisha Rahman", "updated": "05 Nov 2026"},
    {"id": 5, "title": "Kopitiam Lane Kitchen", "category": "restaurants", "location": "Miri",
     "summary": "Home-style Sarawak breakfast and lunch dishes in a busy coffee shop.",
     "description": "A family-run coffee shop serving laksa, kolo mee and kopi through the morning and early afternoon. Seating is shared at long tables.",
     "price": "RM 8 to RM 20 per dish", "hours": "Daily 6:30 to 14:30",
     "facilities": ["Halal", "Vegetarian options", "Takeaway"],
     "image": None, "provider_id": 2, "booking_url": "",
     "status": "published", "last_editor": "Daniel Lau", "updated": "02 Nov 2026"},
    {"id": 6, "title": "Coastal Boat Transfer", "category": "transport", "location": "Kuching",
     "summary": "Shared boat from the village jetty to the national park coastline.",
     "description": "Shared longboat transfers run to the park coastline depending on the tide. Allow 30 minutes each way. Life jackets are provided.",
     "price": "RM 40 return per person", "hours": "Daily 7:30 to 16:00, tide permitting",
     "facilities": ["Life jackets", "Covered seating"],
     "image": None, "provider_id": 2, "booking_url": "https://example.com/book/boat-transfer",
     "status": "published", "last_editor": "Aisha Rahman", "updated": "30 Oct 2026"},
    {"id": 7, "title": "Rainforest Music Weekend", "category": "events", "location": "Kuching",
     "summary": "Two days of live music, crafts and food stalls at the cultural grounds.",
     "description": "Local and visiting musicians perform on two stages. Craft stalls and food vendors open from midday. Workshops run in the afternoons.",
     "price": "RM 45 per day", "hours": "Sat and Sun, 12:00 to 22:00",
     "facilities": ["Food stalls", "Craft workshops", "Family area"],
     "image": None, "provider_id": 1, "booking_url": "https://example.com/book/music-weekend",
     "status": "published", "last_editor": "Daniel Lau", "updated": "28 Oct 2026"},
    {"id": 8, "title": "Old Town Food Trail", "category": "activities", "location": "Miri",
     "summary": "Walking tasting tour of six local food stops.",
     "description": "A guide leads a small group to six local stalls. Each stop includes one tasting portion.",
     "price": "RM 55 per person", "hours": "Thu to Sun, 17:30",
     "facilities": ["Local guide", "Tastings included"],
     "image": None, "provider_id": 2, "booking_url": "",
     "status": "pending_review", "last_editor": "Aisha Rahman", "updated": "16 Nov 2026"},
    {"id": 9, "title": "Riverside Night Market", "category": "events", "location": "Sibu",
     "summary": "Weekly evening market with street food and handicrafts.",
     "description": "Draft text still being written.",
     "price": "", "hours": "",
     "facilities": [],
     "image": None, "provider_id": 1, "booking_url": "",
     "status": "draft", "last_editor": "Daniel Lau", "updated": "15 Nov 2026"},
    {"id": 10, "title": "Sunset River Cruise", "category": "activities", "location": "Kuching",
     "summary": "A one-hour evening cruise on the river.",
     "description": "The operator stopped running this cruise, so the listing was withdrawn.",
     "price": "RM 35 per person", "hours": "Closed",
     "facilities": [],
     "image": None, "provider_id": 1, "booking_url": "",
     "status": "withdrawn", "last_editor": "Aisha Rahman", "updated": "01 Nov 2026"},
]

FEEDBACK = [
    {"id": 1, "listing_id": 2, "message": "The tour now starts at the second pier, not the main one.", "email": "", "submitted": "17 Nov 2026", "status": "new"},
    {"id": 2, "listing_id": 5, "message": "Closing time is earlier than listed on weekdays.", "email": "visitor@example.com", "submitted": "16 Nov 2026", "status": "new"},
    {"id": 3, "listing_id": 1, "message": "The phone number on the page does not connect.", "email": "", "submitted": "12 Nov 2026", "status": "reviewed"},
    {"id": 4, "listing_id": 4, "message": "Price has gone up this month.", "email": "", "submitted": "03 Nov 2026", "status": "addressed"},
]

STAFF_ACCOUNTS = [
    {"id": 1, "name": "Aisha Rahman", "email": "aisha@example.com", "role": "administrator", "active": True},
    {"id": 2, "name": "Daniel Lau", "email": "daniel@example.com", "role": "management_user", "active": True},
    {"id": 3, "name": "Mei Ling Wong", "email": "meiling@example.com", "role": "management_user", "active": False},
]

# Listing ids sitting in the demo trip plan (10 is withdrawn, to show the notice)
TRIP_PLAN_IDS = [1, 2, 4, 10]


def get_listing(listing_id):
    return next((l for l in LISTINGS if l["id"] == listing_id), None)


def get_provider(provider_id):
    return next((p for p in PROVIDERS if p["id"] == provider_id), None)


def published_listings(q="", category="", location=""):
    """Stand-in for Listing.search(): published only, filtered by the three criteria."""
    q = q.strip().lower()
    results = []
    for l in LISTINGS:
        if l["status"] != "published":
            continue
        if category and l["category"] != category:
            continue
        if location and l["location"] != location:
            continue
        if q and q not in (l["title"] + " " + l["summary"] + " " + l["description"]).lower():
            continue
        results.append(l)
    return results


def trip_plan_listings():
    return [get_listing(i) for i in TRIP_PLAN_IDS if get_listing(i)]


def new_feedback_count():
    return sum(1 for f in FEEDBACK if f["status"] == "new")


def summary_counts():
    """Stand-in for Statistics: listing and feedback summaries."""
    return {
        "by_category": Counter(l["category"] for l in LISTINGS),
        "by_location": Counter(l["location"] for l in LISTINGS),
        "by_status": Counter(l["status"] for l in LISTINGS),
        "feedback_by_status": Counter(f["status"] for f in FEEDBACK),
    }
