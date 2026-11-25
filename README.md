# SWE30003 — Sarawak Tourism Online System

**Swinburne University of Technology, Sarawak Campus**  
**Unit:** SWE30003 Software Architectures and Design  
**Assessment:** Assignment 3 — Object-Oriented Design (Part II)  
**Submission deadline:** **Friday, 27 November 2026, 11:59 PM**  
**Weight:** 15% of the unit grade · **Rubric:** 110 raw points  
**Report limit:** 40 A4 pages, with the treatment of the Assignment 2 appendix still to be clarified

> **Project status (22 November 2026):** The initial GitHub Flask scaffold is committed and has previously run locally. **Jiaqi shared** an initial database package (`Sarawak_Tourism_ERD.png`, `Sarawak_Tourism_Initial_Database.docx`, `sarawak_tourism_schema.sql`), and **Michael shared** a separate Flask UI ZIP (`sarawak-tourism (1).zip`). Both are **drafts delivered for review, not confirmed final designs or verified integrated code**. The team still needs to confirm the database engine and agree on data-field/status mappings before merging modules.

## Current database/authentication setup — 24 November 2026

Jiaqi's MySQL connection, shared listing retrieval, staff authentication and permissions are implemented in this branch. **81 tests passed, including 34 using real MySQL 8.4.13.** Follow [DATABASE_AUTH_SETUP.md](docs/integration/DATABASE_AUTH_SETUP.md) before running the website. The default requires MySQL settings and a secret in .env; sample mode is explicit and cannot authenticate staff.

See [implementation notes](docs/design/DATABASE_AUTH_IMPLEMENTATION.md) and the latest [staff login test evidence](docs/testing/STAFF_LOGIN_FIX_RESULTS.md). The normal `start.bat` launcher uses MySQL; `start-preview.bat` is for public pages only. `auth-check --username demo.admin` verifies effective configuration and credentials through SessionManager. The duplicate `sarawak-tourism (1)/sarawak-tourism` app is archived and refuses startup. Listing/feedback writes and reports in this snapshot remain their owners' UI placeholders. The dated coordination notes below describe earlier planning checkpoints; their statements about an undecided engine or unimplemented database/authentication are superseded by this update.

## 1. Project overview

The **Sarawak Tourism Online System** is a tourism information and management website. Tourists will discover and view published attractions and services, organise a personal trip plan, follow external provider booking links, and submit feedback. Authorised staff will manage and approve listings, handle feedback, and view basic summaries.

**Source of truth:** Our group's **already-submitted Assignment 1 SRS and Assignment 2 Object Design**. Neither submitted document is to be rewritten. All refinements, extensions, changes **and non-changes** will be recorded and justified in Assignment 3.

## 2. Confirmed group decisions

| Item | Confirmed plan |
| --- | --- |
| Application type | Build a **working website** (not a report-only submission). |
| Backend | **Python + Flask**, using object-oriented classes for business logic. |
| Frontend | **HTML, CSS, and JavaScript**. |
| Required functional areas | Fully implement **(1) tourist search and view, (2) trip planning, (3) listing management, and (4) feedback management**, including their dependencies. |
| Original OO design | **Use all 11 candidate classes from the submitted Assignment 2 as the baseline.** Additional classes can be introduced as needed; document and justify any changes in Assignment 3. |
| Database design | **Draw a database design/ER diagram for Assignment 3**, developing and improving the relevant concepts from Assignment 2 instead of copying the original class diagram as a database schema. |
| Repository | Private GitHub repository: [yathulan07/SWE30003-Sarawak-Tourism-System](https://github.com/yathulan07/SWE30003-Sarawak-Tourism-System). |
| Collaboration | Each member works on a separate `feature/...` branch from `main`, then submits a **pull request** for review and merging. |
| Starting project | Shared Flask starter scaffold has been committed and pushed to `main`. The starter app has been launched locally at `http://127.0.0.1:5000/`. |

**Not yet confirmed:** Earlier discussions proposed **SQLite**; Jiaqi's delivered database **draft proposes MySQL 8.4**. No group confirmation of the database engine has been shown. An initial six-table ER diagram and MySQL schema exist, but final approval and execution/testing are pending. A local-device trip plan remains part of Assignment 2's design baseline.

## 3. Team allocation and branches

| Member | Assigned work package | Branch |
| --- | --- | --- |
| **Jiaqi Hu** | System architecture, database design, staff login/authentication, permissions, startup and environment documentation | `feature/database-auth` |
| **Michael** | Tourist search, tourism listings/details, public website UI, external booking links, class-level detailed design | `feature/tourist-search` |
| **Yathulan** | Trip plan (add/remove/reorder, 50-listing rule, local persistence), validation and testing coordination, responsibility/collaborator documentation | `feature/trip-planning` |
| **Adnan** | Staff listing creation/editing, review/approval/publication/withdrawal, staff management workflows, updated interaction scenarios | `feature/listing-management` |
| **Shania** | Tourist feedback, feedback review/statuses, management statistics/reports, lessons learnt and report assembly | `feature/feedback-reports` |

**Branch status:** Yathulan's `feature/trip-planning` branch is created. The branch names above are the agreed naming plan; creation of the other members' branches and invitation acceptance is **not yet verified**.

Each person owns their code, associated diagrams/report inputs, validation and execution screenshots. **All five** must participate in integration review, contribute their real hours and work descriptions, and provide evidence of teamwork.

### Report responsibility coordination

- **Jiaqi:** Architecture, database ER diagram/schema, bootstrap, platform/build instructions, and what was missing from the original A2 design.
- **Michael:** Final detailed class diagram, class-level changes/non-changes, UI, and good aspects of A2.
- **Yathulan:** Detailed responsibilities and collaborators, design flaws in A2, validation and test coordination.
- **Adnan:** Updated sequence/interaction diagrams and dynamic changes, ambiguous areas and interpretation required from A2.
- **Shania:** Lessons learnt (with input from all), report consistency, results/evidence index and assembly.

For each module, document **what was retained, what changed or was added, why, and how the implementation demonstrates it**. The named report owner consolidates sections; they do not do everyone else's work.

## 4. Assignment 2 class baseline (11 classes)

The team's original classes must be accounted for in the final detailed OO design:

| Class | Initial responsibility |
| --- | --- |
| `TourismListing` | Tourism listing information and publication status |
| `ServiceProvider` | Tourism provider and contact details |
| `Listing` | Search and filter published listings |
| `UserController` | Coordinate tourist and authorised staff requests |
| `ListingCatalogue` | Manage and retrieve the listing collection |
| `TripPlan` | Maintain selected listings and enforce the 50-item limit |
| `Feedback` | Store feedback and manage its status |
| `Statistics` | Produce management summaries |
| `StaffAccount` | Store staff identity and assigned role |
| `SessionManager` | Handle staff authentication, sessions and permissions |
| `TourismSystem` | Bootstrap and connect main system objects |

**Existing Assignment 2 behavioural assumptions to implement or explicitly justify refining:** anonymous tourists; one device-local trip plan containing up to 50 listing IDs; only published listings shown to tourists; booking handover to external provider sites (no payment processing); staff roles Management User and Administrator; a different reviewer must approve a listing rather than its editor; feedback statuses New, Reviewed and Addressed; listing states Draft, Pending Review, Published and Withdrawn; reports generated on demand.

## 5. Current starter project structure

```text
SWE30003-Sarawak-Tourism-System/
├── run.py                     # Flask application launcher
├── requirements.txt           # Python dependencies
├── README.md
├── .gitignore
├── .env.example               # Example settings only; never commit secrets
├── app/
│   ├── __init__.py
│   ├── domain/                 # Domain models: TourismListing, TripPlan, Feedback, etc.
│   ├── services/               # Listing search, catalogue, statistics, sessions
│   ├── controllers/            # UserController
│   ├── bootstrap/              # TourismSystem
│   ├── routes/                 # Public, trip_plan, management, feedback, auth
│   ├── templates/              # HTML pages by feature
│   └── static/                 # Shared CSS and JavaScript
├── instance/                   # Local data (database files ignored by Git)
├── tests/                      # Automated tests
└── docs/
    ├── architecture-decisions.md
    ├── design/                 # UML, ERD, design documentation
    ├── evidence/               # Build/run and feature screenshots
    └── meeting-notes/
```

The current folder structure is a starting point; do not assume placeholder functions are implemented. Coordinate changes to shared files (`app/__init__.py`, `app/controllers/user_controller.py`, shared templates/styles, database schema) before editing them in parallel.

## 6. Run the starter website locally

**Windows (PowerShell, from the repository root):**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

**macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Then open **http://127.0.0.1:5000/**. The Flask development server is for local development and demonstration, not production deployment.

**Run the starter checks:**

```bash
python -m unittest discover -s tests -v
```

Everyone must test their own feature and provide evidence of both successful and invalid inputs, updates/removals, and expected outputs. Test the integrated application again after merging.

## 7. GitHub team workflow

1. **Clone** the private repository and install the Python dependencies.
2. **Create your assigned branch from `main`** (if not already created).
3. Edit only your feature files where practical; agree first on shared class methods, IDs and database fields.
4. **Commit** regularly with clear messages, and **push** your branch to GitHub.
5. Open a **pull request** from the feature branch into `main` when your module is ready for review.
6. Another team member reviews it, checks tests and resolves conflicts; **merge only after approval**.
7. Pull the latest `main` before further integrated work. Do **not** implement features directly on `main`.

**Repository owner:** Yathulan. Only the repository owner has been verified from screenshots; invitation acceptance and individual feature progress are tracked separately.

## 8. Still to confirm as a group

These are **open decisions, not agreed facts**:

- **Database engine:** Decide whether to adopt **Jiaqi's MySQL 8.4 proposal** or adapt the draft for **SQLite**. MySQL-specific SQL cannot be used unchanged in SQLite. Review the six-table draft and agree on initialization, seed data, migrations and DB connector/dependencies.
- **Shared interfaces:** Agree on listing IDs, field mappings, canonical category/status/role values, controller/service methods, route URLs, API response formats, and how TripPlan can request current listing details (including withdrawn status). See Section 9A for actual mismatches between the delivered drafts.
- **UI conventions:** Review Michael's newly delivered UI, `docs/UI_GUIDE.md`, shared `base.html`, components and CSS. Decide whether to adopt its design conventions. His ZIP is **a separate Flask app**, not a ready-to-merge patch for the existing project.
- **Validation conventions:** Agree on required fields, error messages, input limits, permissions and duplicate handling for all four implemented areas.
- **Sample data:** Choose the set of Sarawak attractions, accommodations, restaurants and transportation listings for demonstrations.
- **Coding and testing standards:** Agree on a Python code standard (for example PEP 8) and review/testing expectations; cite the selected standard in the report.
- **Integration dates and submission owner:** Set internal deadlines for working features, merged code, evidence capture and final report packaging.
- **Administrative clarifications:** Official documents inconsistently refer to 3–4-person groups or an individual cover sheet although this project has five members. Confirm the approved five-person group setup and whether the 40-page limit includes the A2 appendix with the lecturer/tutor via Canvas.

## 9. Latest group coordination — 14 November 2026

The following **requests and targets have been communicated in the group chat**. A message being sent is **not** proof that the work has been completed or that every team member has agreed.

| Communication | Current status | Next action |
| --- | --- | --- |
| Asked **Jiaqi** to begin the initial database schema and draft ER diagram, including tables, fields, keys and relationships. | **Draft delivered:** version 0.1 ERD image, 6-page data dictionary, and MySQL DDL. **Not final or verified imported.** | Team reviews schema, chooses MySQL vs SQLite, agrees keys/status names and checks import on the selected database. |
| Asked **Michael** to begin the shared navigation bar, `base.html`, CSS and common page layout. | **UI ZIP delivered:** layouts, templates, components, CSS, static assets, `UI_GUIDE.md`, sample data and demo routes. **Not confirmed merged.** | Review style, agree to adopt common templates and merge through a feature branch/PR without overwriting existing app files. |
| Asked the remaining members to plan and code their assigned modules on feature branches without independently changing the shared database or common UI foundations. | **Instruction shared** | Start independent module logic and tests; agree on interfaces before integration. |
| Shared the repository, Flask setup commands and local homepage example with the group. | **Shared** | Each member should independently clone, install and run the starter website. |
| Proposed completing individual work by **“next Sunday or earlier”** to allow troubleshooting, integration, feedback and demonstration before the official deadline. | **Original proposed target was Sunday, 22 November 2026; confirmation/completion not verified** | Prioritise a current progress check and agree on immediate integration, testing, evidence and report milestones ahead of 27 November. |

**Important:** The official submission deadline remains **Friday, 27 November 2026, 11:59 PM**. The internal target is a planning goal, not an extension or an official deadline.

## 9A. Integration review of delivered drafts — 22 November 2026

### Jiaqi's database draft v0.1 (proposed, **not formally confirmed**)

- Provided: `Sarawak_Tourism_ERD.png`, `Sarawak_Tourism_Initial_Database.docx` (six pages), and `sarawak_tourism_schema.sql` (MySQL 8.4 SQL).
- Six relational tables: `staff_accounts`, `staff_sessions`, `service_providers`, `tourism_listings`, `listing_images`, `feedback`.
- Draft maintains anonymous tourists, device-local `TripPlan` of up to 50 distinct listing IDs, external booking, on-demand statistics and draft/review/publication rules; therefore **no `trip_plans` or `statistics` database table** is currently planned.
- The SQL has foreign keys, uniqueness constraints, role/category/status checks and MySQL-specific syntax. It has **not been verified by running an import** in this review. Test it in an empty MySQL database before relying on it.
- Database choice still needs a group decision: **MySQL 8.4 (Jiaqi's proposal) vs SQLite (earlier suggestion).** Use one engine throughout; do not mix the two schemas.

### Michael's UI draft (delivered, **not merged or verified as backend functionality**)

- Received as `sarawak-tourism (1).zip`. Its root `sarawak-tourism/` contains a **standalone Flask application** with `app/__init__.py`, `run.py`, `app/routes/public.py`, `app/routes/staff.py`, `app/templates/base.html`, reusable `components/`, `app/static/css/style.css`, `app/static/js/app.js`, visual assets and `docs/UI_GUIDE.md`.
- The package provides layouts for public search, listing details, trip plan, feedback, staff login, management dashboard/listings, provider management, feedback review, reports and account screens. Eight Python files passed a **static syntax check**, but this is **not** evidence of runtime integration or successful execution.
- Its `sample_data.py` and `auth_stub.py` are explicitly **demo placeholders**. Flash messages currently simulate some actions without persisting database changes. The preview login bypasses real authentication and must be removed/replaced. The example dev secret key, stub CSRF helper and UI preview mode must not remain in the final submitted implementation.
- **Do not upload or extract Michael's entire ZIP over the existing repository**: files such as `app/__init__.py`, `run.py`, route modules and `README.md` conflict with the team's starter. Merge the UI assets/templates and the necessary route changes **selectively through Michael's feature branch and a reviewed pull request**.

### Field/value mismatches to resolve before connecting UI to database

| Draft UI vocabulary | Draft database vocabulary | Action |
| --- | --- | --- |
| Listing `id` | `tourism_listings.listing_id` | Standardise on one canonical ID; map before rendering |
| `price` | `price_info` | Map fields in a controller/view model |
| `hours` | `opening_hours` | Map fields in a controller/view model |
| `summary` | No standalone summary column | Derive a preview from description or agree on adding the field |
| Category slugs `attractions`, `accommodation`, `restaurants`, `transport`, `activities`, `events` | `Attraction`, `Accommodation`, `Restaurant`, `Transport`, `Activity`, `Event` | Define conversion or adopt one consistent set |
| Listing statuses `draft`, `pending_review`, `published`, `withdrawn` | `Draft`, `Pending Review`, `Published`, `Withdrawn` | Define conversion or adopt one consistent set |
| Feedback statuses `new`, `reviewed`, `addressed` | `New`, `Reviewed`, `Addressed` | Define conversion or adopt one consistent set |
| Role values `management_user`, `administrator` | `ManagementUser`, `Administrator` | Define conversion or adopt one consistent set |
| `last_editor` display text | `last_edited_by` integer FK | Resolve staff member from ID, not their displayed name |
| Sample trip-plan IDs in `sample_data.py` | No `trip_plans` table (deliberate) | Implement device-local persistence and fetch current listing details by ID |

**Trip planning implementation note:** The UI's POST “Add to trip plan” currently only displays a success flash; it does not change the saved plan. The template also displays sample IDs rather than this device's actual list. The TripPlan owner must implement add/remove/reorder/duplicate/50-limit logic and local persistence, then fetch current listing statuses from a shared listing service or agreed read-only API. A browser-side storage plan cannot be updated directly by a server-only Flask POST without an agreed mechanism.

### Immediate agreement needed from the group

1. **Choose the final database engine** and approve/correct Jiaqi's schema; record the decision in Section 2 only after confirmation.
2. **Approve the shared UI and integration method** for Michael's assets; do not replace the application's OO domain/service/controller structure with a second standalone app by accident.
3. Agree on a **canonical field/status contract**, database access layer and public listing retrieval API before the TripPlan, Search, Management and Feedback branches start depending on the same data.
4. Ask each member to submit their changes through their branch/PR and provide a working demonstration, tests and screenshots. Record the actual progress separately from the existence of draft ZIP/documents.

## 10. Assignment 3 marking and submission checklist

| Assessment area | Raw marks |
| --- | ---: |
| Detailed OO design and justified changes/non-changes: classes (10), responsibilities/collaborators (10), bootstrap/scenarios (10) | 30 |
| Reflection on A2 design: good (5), missing (5), flawed (5), interpretation (5) | 20 |
| Lessons learnt | 10 |
| Quality of implementation and coding standard | 20 |
| Build/compilation (5), homepage (1), valid input (9), validation (5), outputs (5), exit/test screens (5) | 30 |
| **Total** | **110** |

**Deliverables:**

- [ ] A working, object-oriented web application with **at least four fully functional operational areas**, including dependencies.
- [ ] Final detailed OO class diagram with attributes/methods, responsibilities/collaborators, updated bootstrap and interaction diagrams.
- [ ] **Database ER diagram/schema**, agreed as a group deliverable.
- [ ] Explicit explanation of **changes and non-changes** against the complete original A2 design.
- [ ] Quality discussion of A2 (good, missing, flawed and ambiguous aspects) and lessons learnt from implementation.
- [ ] Professional coding standard, with a reference, and readable source code.
- [ ] Development/test environment and exact deployment/run instructions.
- [ ] Evidence of build and execution: initial/empty screens, correct input, incorrect-input validation, change/removal of data, successful processing, outputs, and exit/test screens. Screenshots **or a structured narrated video** may be used.
- [ ] **ZIP/RAR package** with source code and the runnable/executable application.
- [ ] **One PDF report** including the **entire originally submitted Assignment 2 as an appendix**; verify the page limit.
- [ ] Completed marking sheet, signed cover sheet, and signed contribution worksheet listing each member's actual hours, work done, and teamwork/review evidence.
- [ ] Final submission to Canvas **before 27 November 2026 at 11:59 PM**.

> **Critical rubric warning:** Missing or seriously incomplete implementation, omitting the full A2 appendix, or not justifying changes can cause the detailed-design, discussion and reflection sections to receive zero. Prioritise working software, real test evidence and accurate design documentation.

---

**README maintenance rule:** When a new group decision is actually confirmed, update the *Confirmed group decisions* table, relevant work plans, and this README's date. Do not move a proposed decision into the confirmed section until the group has agreed to it.
