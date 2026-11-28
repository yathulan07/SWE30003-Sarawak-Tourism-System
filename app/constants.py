"""Shared vocabulary used by every module and every template.

Keep names here in step with the Object Design Document:
  - six listing categories (SRS: attractions, accommodation, restaurants,
    transport, activities, events)
  - listing statuses (A2) and feedback statuses (A13)
  - two staff roles (A14)
  - trip plan limit of 50 listings (A8)

Templates receive these through the context processor in app/__init__.py,
so a label is only ever written in one place.
"""

SITE_NAME = "Sarawak Tourism"

# (slug, label, icon name from templates/components/_icons.html)
CATEGORIES = [
    ("attractions",   "Attractions",   "mountain"),
    ("accommodation", "Accommodation", "bed"),
    ("restaurants",   "Restaurants",   "utensils"),
    ("transport",     "Transport",     "bus"),
    ("activities",    "Activities",    "compass"),
    ("events",        "Events",        "calendar"),
]

# MySQL category values mapped to the existing public UI slugs.
CATEGORY_TO_UI = {
    "Attraction": "attractions",
    "Accommodation": "accommodation",
    "Restaurant": "restaurants",
    "Transport": "transport",
    "Activity": "activities",
    "Event": "events",
}

# Named areas only. The design excludes GPS and distance search (Simplification 6).
LOCATIONS = ["Kuching", "Miri", "Sibu", "Bintulu", "Limbang", "Kapit", "Mulu", "Lundu"]

# (slug, label, badge CSS modifier)
LISTING_STATUSES = [
    ("draft",          "Draft",          "draft"),
    ("pending_review", "Pending review", "pending"),
    ("published",      "Published",      "published"),
    ("withdrawn",      "Withdrawn",      "withdrawn"),
]

FEEDBACK_STATUSES = [
    ("new",       "New",       "new"),
    ("reviewed",  "Reviewed",  "reviewed"),
    ("addressed", "Addressed", "addressed"),
]

ROLES = {
    "management_user": "Management user",
    "administrator":   "Administrator",
}

MAX_TRIP_LISTINGS = 50
