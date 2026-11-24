# SWE30003 Assignment 3 — Trip Planning contribution (report draft)

**Prepared for the group report.** Recheck these statements against the final integrated code and attach real screenshots. Do not paste into the final submission as a claim of features that have not been tested.

## 1. Assignment 2 design baseline and non-changes

The submitted Assignment 2 design defines `TripPlan` as a domain class. It maintains a single trip plan locally on the anonymous tourist's device, containing an ordered set of at most 50 listing identifiers. Assignment 2 assumptions **A7–A9 (page 6)** say: no tourist account, no cross-device synchronisation, store listing IDs rather than copies of listing details, and retrieve up-to-date information when the plan is displayed. The submitted **TripPlan CRC (page 14)** assigns selecting, removing, rearranging and validating the maximum to `TripPlan`, and identifies `ListingCatalogue` and `UserController` as collaborators. These decisions remain appropriate and were retained.

The **successful add scenario (Assignment 2, page 24)** began with 49 listings, selected a different Published listing, and expected a plan containing 50 listings. This remains a required success case. The A3 implementation extends verification to the failure case of attempting a **51st** listing, duplicate additions, invalid identifiers, request validation and stale listings.

## 2. Detailed design: refinements, changes and reasons

| Area | A2 design | A3 current implementation / explanation |
|---|---|---|
| Class | `TripPlan` domain class named in A2 | **Retained.** `TripPlan` still owns the list/limit invariants; interface refined into `add()`, `remove()`, `move()`, `listing_ids`, and `__len__()` |
| Storage | Device-local, technology unspecified | **Clarified.** Uses a signed, permanent Flask session cookie holding ordered integer IDs only; it is not a MySQL trip-plan table. Clearing the cookie or expiring the session loses the plan; no cross-device sync |
| Responsibility: validation | Maximum of 50 | **Expanded.** Positive integer IDs, duplicates, nonexistent plan members, unsupported move directions, and limit errors are rejected using domain-specific exceptions |
| Current details | Resolve current listing information through `ListingCatalogue` | **Refined separation.** The Flask controller asks a listing-lookup adapter for current listing state; the `TripPlan` model holds IDs and does not execute database queries |
| Publication state | Only Published can be newly added; withdrawn entries should remain detectable | **Implemented in preview mode.** Add checks publication state; on viewing the plan the controller refreshes item details and labels withdrawn or missing entries without silently discarding them |
| UI & actions | No Flask route/UI details specified | **Added.** `GET /trip-plan`; `POST /listings/<id>/trip-plan`; `POST /trip-plan/<id>/(remove|up|down)`; CSRF form token; status messages |
| MySQL | Undecided in A2 | **Now chosen at team level: MySQL 8.4.** Jiaqi's six-table schema contains no trip-plan table, consistent with local plan storage. The optional read adapter accepts `listing_id`, title-case status and singular categories. The actual database connector and live SQL test remain pending. |

The key object-oriented distinction is that **`TripPlan` enforces plan invariants**, while the controller deals with HTTP requests, CSRF protection and persistence; the catalogue supplies current listing information. The domain class does not depend on Flask or MySQL.

## 3. Updated CRC — TripPlan

| Responsibility | Collaborator |
|---|---|
| Knows the ordered listing IDs belonging to the device's current trip plan | None |
| Adds one valid, distinct listing ID; rejects the 51st item | Public tourist controller (for calls; `TripPlan` validates internally) |
| Removes an existing ID from the plan | Public tourist controller |
| Rearranges IDs up/down, preserving list membership | Public tourist controller |
| Exposes a defensive copy of IDs for saving/viewing | Public tourist controller |
| Obtains up-to-date details and withdrawn-state warnings | **Responsibility refined:** Public controller + listing lookup (`ListingCatalogue` once integrated), rather than issuing queries inside `TripPlan` |

`TripPlan` remains the A2 class rather than creating new tourist accounts or trip-plan database tables. Domain exceptions (`TripPlanError`, `DuplicateListingError`, `PlanFullError`, `MissingListingError`) are small error types, not new persistent entities.

## 4. Dynamic design and interaction sequence — Add a published listing

1. Tourist visits published tourism listing and submits the Add form.
2. `public.trip_add` checks the CSRF token, requests the latest listing state from the lookup adapter and rejects unpublished or missing listings.
3. Controller reconstructs `TripPlan` from the signed browser session's ID array.
4. `TripPlan.add(listing_id)` checks positive integer, duplicate and count ≤50; on success it appends the ID.
5. Controller saves the ID array back to the signed permanent browser cookie and shows confirmation.
6. On viewing `/trip-plan`, controller retrieves each record again and renders the current status. Withdrawn items stay listed, with a removal option.

See `TRIP_PLAN_SEQUENCES.md` for diagram source. Compared with the Assignment 2 scenario, this makes form validation, local persistence and error branches explicit while retaining the original domain rule.

## 5. Flawed aspects of the original design — contribution for the group discussion

The following are **evidence-grounded candidate observations** to include in the group's A2 critique, subject to review against the final integration:

**F1 — Bootstrap class inconsistency (confirmed in original submission).** A2's candidate class list uses **`TourismSystem`** as the bootstrap class (page 9), but its bootstrap walkthrough (page 22) begins with **`MainController`** creating other objects. `MainController` is not in that candidate list. A3 should consistently show the real Flask application factory / `TourismSystem` coordination and per-request object reconstruction. The original A2 file should not be edited; document the refinement in A3.

**F2 — Large controller responsibility (design risk, not a verified runtime bug).** In the A2 CRC (page 13), `UserController` coordinates public search, trip planning, feedback, staff authentication, publication, reports and staff administration. As a single implementation class this would risk high coupling. The Flask application separates HTTP handling by feature; the final UML should make explicit how the originally named controller responsibility is realised without inventing an unimplemented class.

**F3 — Persistence boundary for TripPlan (implementation ambiguity, not an A2 error).** A2 correctly states local storage and current detail lookups, but does not specify the storage format, cookie lifespan, or how to recover corrupted data. The A3 refinement separates ID-list domain rules from controller/session and listing-data adapters. Classify this point under **missing details / interpretation**, not necessarily "flawed", in the group report.

These observations distinguish actual inconsistencies from areas where more detailed implementation decisions were simply required.

## 6. Test evidence and implementation status

The previous combined UI/Trip Plan implementation was locally demonstrated adding, moving, removing and counting sample listings. Its original automated suite passed 14 tests. A further 11 tests were added for adapter contracts, edge cases and malformed session data, and **25 tests passed in a controlled test copy**. The added MySQL-shaped records are **mocks**, not a live MySQL validation. The group must still verify browser-restart persistence and real database publication transitions on the integrated team code.

Development environment so far: Windows 11, Python (user's installed Python 3.14), Flask, GitHub Desktop and VS Code; run command `./.venv/Scripts/python.exe -m unittest discover -s tests -v` in Windows PowerShell as `\.venv\Scripts\python.exe -m unittest discover -s tests -v`.

Coding standards: use PEP 8 for Python naming, method size and clarity, plus standard HTML semantics and clear form labels. Official PEP 8 reference: https://peps.python.org/pep-0008/

## 7. Lessons from this module (send to Shania for her shared section)

- A high-level CRC rule such as "maximum 50" needs both successful and rejected-case tests; drawing only the successful sequence cannot verify the boundary.
- Storing listing IDs rather than copied listing details makes it possible to warn tourists about withdrawals, but requires a well-defined catalogue lookup contract.
- Agreeing on database column names (`listing_id`, `Published`) and template keys (`id`, `published`) before integration avoids avoidable merge/runtime errors.
- Feature branches and shared Flask routes can introduce conflicts; keeping business logic in `TripPlan` allowed it to remain stable while HTTP and UI layers changed.

**Remaining team dependencies:** Jiaqi's working MySQL connection and seed data; Michael's live public listing retrieval; group verification of the consolidated UML, run evidence and final 4-feature system. Do not claim those are complete in the final report until shown working.
