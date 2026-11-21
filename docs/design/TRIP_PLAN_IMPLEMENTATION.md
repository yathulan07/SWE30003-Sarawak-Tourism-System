# Trip Planning – A3 detailed design and evidence notes (Yathulan)

## Source baseline and implementation status

Assignment 2's `TripPlan` class holds one active plan per device as an ordered list of
selected listing identifiers, supports adding/removing/rearranging, enforces a **50-ID
maximum**, and retrieves current/withdrawn listing details through `ListingCatalogue`.
This A3 implementation retains those core responsibilities and does not require a
TripPlan SQL table. The provided app still uses `sample_data.get_listing()` for preview;
**Michael/Jiaqi must swap that adapter for actual MySQL-backed catalogue access**.

## Detailed-design decisions (explain and refine for the final report)

| Concern | A2 baseline | A3 implemented refinement |
|---|---|---|
| Storage | Local on device, no user account | One signed, persistent Flask session cookie contains only ordered listing IDs; no server-side trip-plan table |
| OOP responsibilities | `TripPlan` add/remove/rearrange, max 50 | Concrete methods: `add`, `remove`, `move`, `listing_ids`, validation and domain exceptions |
| Collaborators | `UserController`, `ListingCatalogue`, `TourismListing` | Public Flask controller requests `TripPlan`; sample catalogue adapter returns current listing data; replace adapter with MySQL catalogue service |
| Invalid inputs | Limit stipulated | Positive integer IDs only; duplicate, missing ID, unsupported operations and 51st item rejected |
| Listing lifecycle | Identify updated/withdrawn listings | Re-fetch each ID every view; visually distinguish withdrawn or missing records and allow removal |
| Tourist access | Anonymous | No tourist login required |

**Important limitation:** Browser-specific signed cookies can be cleared, expire, or differ
across browser profiles. For an assignment demonstration on one device/browser this fits
the A2 assumption. Do not claim cross-device synchronisation.

## Interaction scenario

1. Tourist opens a published tourism listing from the catalogue.
2. Controller retrieves listing details and presents an Add to trip plan form.
3. On POST, the controller verifies form token and current publication status.
4. Controller loads a `TripPlan` object from the session's ordered list of IDs.
5. `TripPlan.add(id)` validates a positive ID, distinctness, and limit (max 50).
6. Controller saves the resulting ID list back into the persistent browser cookie.
7. On `/trip-plan`, controller refreshes current listing details from the catalogue
   (rather than relying on stale details in the cookie), then renders the order.
8. On remove/up/down POST, `TripPlan` validates and changes the order/list; a
   flash message reports the result. Withdrawn listings remain visible for removal.

## Evidence screenshots for A3 report

Capture: empty plan; successful first add; duplicate blocked; two items reordered;
item removed; attempted 51st add rejected; withdrawn listing notice; automated test
output from `python -m unittest discover -s tests -v`. Demonstrate normal and
invalid requests in the narrated walkthrough. Include implementation environment
(Windows, Python, Flask, IDE) and how to start the app.

## Collaboration and integration dependencies

- Public controller in `app/routes/public.py` is shared with Michael. Review before merge.
- `app/__init__.py` makes the navigation count derive from browser plan, not sample data.
- The final MySQL `TourismListing` fields use `listing_id` and status `Published`, but
  Michael's UI adapter currently uses `id` and `published`. Keep a normalization
  layer at the catalogue boundary; do not change the six-table database schema
  just to suit the UI preview.
- The initial scaffold's `/starter/trip-plan` remains a placeholder and is **not**
  the visitor's functional `/trip-plan` page.
- This patch does not implement the other three required operational areas.

## Coding conventions

PEP 8 naming and small domain methods. Unit tests use Python `unittest` with Flask's
test client. CSRF form tokens protect TripPlan POST operations; backend checks
listing status and input validity. No tourist password or real booking/payment.
