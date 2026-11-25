# Database, bootstrap and staff authentication implementation

Owner: Jiaqi Hu. Intended branch: feature/database-auth. Built against the uploaded project ZIP; remote GitHub integration is still pending.

## Architecture and responsibilities

~~~mermaid
flowchart TD
    Factory["Flask factory"] --> Bootstrap["TourismSystem"]
    Bootstrap --> Sessions["SessionManager"]
    Bootstrap --> Catalogue["ListingCatalogue"]
    Staff["Staff routes"] --> Sessions
    Public["Public pages"] --> Views["PublicListingData"]
    Views --> Catalogue
    Trip["Existing Trip Planning"] --> Catalogue
    Sessions --> DB["Database"]
    Catalogue --> DB
    DB --> MySQL["MySQL 8.4"]
~~~

| Class/module | Responsibility |
| --- | --- |
| TourismSystem | Construct and register one shared database boundary, catalogue and session manager. No schema creation at startup. |
| Database | Open/close a connection per transaction; commit successful work and roll back failed work; parameterized queries; UTC, utf8mb4 and strict SQL mode. |
| ListingCatalogue | Retrieve published listings, individual listings, provider contacts and ordered image references. Internal all-status lookup supports status changes. |
| PublicListingData | Adapt canonical MySQL names to existing UI keys; public details require Published status. |
| StaffAccount | Staff ID, username, display name and canonical role; no password hash/token in the view object. |
| SessionManager | Argon2id verification, hashed session tokens, idle expiry, fresh account/role checks, logout and account-session revocation. |
| app.auth | Staff/admin route decorators, CSRF, local redirect validation and HttpOnly staff cookie. |
| app.cli | Explicit schema initialization, connection checking and local account maintenance. |

The existing Assignment 2 classes are retained. Database and PublicListingData are additional infrastructure/view collaborators. The existing TripPlan domain class, its ordering/duplicate/50-item rules, and its persistence mechanism are unchanged. Listing-management and feedback/statistics classes remain assigned to their original owners.

## Database agreement

The imported file sql/sarawak_tourism_schema_v0_1.sql is byte-for-byte the supplied six-table v0.1 schema. No additional table or altered column is required.

Staff and provider information remain separate. Anonymous tourists have no account table. Trip plans remain device-local and statistics remain calculated results. Database changes after this baseline should be separate migrations.

## Integration interfaces

All services are registered in Flask's app.extensions:

~~~python
database = current_app.extensions["database"]
catalogue = current_app.extensions["listing_catalogue"]
sessions = current_app.extensions["session_manager"]

rows = catalogue.published_listings(q="museum", category="attractions", location="Kuching")
public_row = catalogue.get_published_listing(123)  # dictionary or None
internal_row = catalogue.get_listing(123)         # any status; INTERNAL callers only
provider = catalogue.get_provider(1)
images = catalogue.get_listing_images(123)
~~~

TourismSystem automatically registers trip_plan_listing_lookup = catalogue.get_plan_listing. Yathulan does not need to change TripPlan's implementation. The method returns the current row for Published items and safe unavailable metadata for other statuses, keeping the saved ID removable. Draft/review content is not revealed to anonymous visitors.

| Canonical database value | Existing UI value |
| --- | --- |
| listing_id | id |
| price_info | price |
| opening_hours | hours |
| facilities text | one text item in the template's facilities list |
| first listing_images.file_path by sort_order | image |
| Attraction / Activity / Restaurant / Event | attractions / activities / restaurants / events |
| Accommodation / Transport | accommodation / transport |
| Published / Pending Review / Draft / Withdrawn | published / pending_review / draft / withdrawn |

Image references are relative to app/static, matching the existing image macro. Files/upload handling belong to the listing-management module. Listing-specific contact values override provider values; absent optional display fields show Not provided. Booking URLs are limited to HTTP(S).

## Authentication decisions

Passwords use Argon2id. A successful login creates a random 32-byte token; only its SHA-256 hash is stored in staff_sessions. The raw token is in a separate HttpOnly, SameSite=Lax cookie. It is not placed in the trip-plan cookie. Secure cookies are configurable for HTTPS.

The default inactivity timeout is 30 minutes. Staff lookup checks current role, active status and expiry against the database. Logout deletes the session. Password and active-status changes revoke all sessions for that account. Staff routes require authentication; the Accounts page also requires Administrator.

Staff forms, including login/logout, require CSRF tokens. Successful authentication rotates the staff form token and replaces a previous staff session while retaining the anonymous trip plan. Untrusted next parameters cannot redirect sign-in to another website. The original auth_stub import path remains as a compatibility re-export; its retired start_preview function always returns false. No runtime mode trusts a preview_role cookie, and the preview-login endpoint is removed.

The rendered username/password form posts explicitly to staff.login and includes CSRF and a validated return path. The legacy /starter/login POST invokes the same handler after CSRF validation. In public sample mode, staff sign-in returns an unavailable page without collecting credentials. The normal Windows launcher selects MySQL even if an old shell contains sample-preview flags. The archived standalone UI app refuses startup, preventing it from presenting its unconnected authentication stub. The auth-check CLI uses SessionManager to verify credentials, immediately revokes its diagnostic session, and reports the selected application/database without printing passwords, hashes or session tokens.

This is an assignment implementation. Login throttling, account-recovery UI, deployment operations and comprehensive auditing are not added by this change.

## Scope boundary

Public catalogue wiring is the shared integration necessary for real Trip Planning. Existing layout/styles and TripPlan behavior are retained. Staff listing creation/approval/withdrawal, feedback persistence and reports remain the other members' work; their current UI stubs must be replaced before claiming the entire system is complete.

## Technical references

- [MySQL Connector/Python connection arguments](https://dev.mysql.com/doc/connector-python/en/connector-python-connectargs.html)
- [argon2-cffi password hashing](https://argon2-cffi.readthedocs.io/en/stable/howto.html)
- [Flask security considerations](https://flask.palletsprojects.com/en/stable/web-security/)
