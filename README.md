# SWE30003 — Sarawak Tourism Online System

**Swinburne University of Technology, Sarawak Campus**  
**Unit:** SWE30003 Software Architectures and Design  
**Assessment:** Assignment 3 — Object-Oriented Design (Part II)  
**Submission deadline:** **Friday, 27 November 2026, 11:59 PM**  
**Weight:** 15% of the unit grade · **Rubric:** 110 raw points  
**Report limit:** 40 A4 pages, with the treatment of the Assignment 2 appendix still to be clarified

> **Project status (14 November 2026):** Repository and starter Flask website are set up, the updated README and run instructions have been shared with the group, and the homepage runs locally. The feature routes and object-oriented domain classes are still a **scaffold**, not a completed implementation. Jiaqi and Michael have been asked to prepare the shared database and UI foundations; their delivery has not yet been verified.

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

**Not yet confirmed:** SQLite was proposed, **not yet approved by the entire group**. The final database technology and complete ER diagram/schema are pending. A local-device trip plan is part of Assignment 2's design baseline, not a new database decision.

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

- **Database engine:** Confirm SQLite (recommended for this coursework) or an alternative; Jiaqi to draw the ER diagram, define table/column names, PKs/FKs, relationships, and database initialization/seed strategy.
- **Shared interfaces:** Agree on listing ID type, listing fields/status values, Python class methods, route URLs, API/data responses, and how TripPlan obtains current published listings.
- **UI conventions:** Agree on final page wireframes, navigation, layout and shared CSS components. The existing green homepage is only a starter example.
- **Validation conventions:** Agree on required fields, error messages, input limits, permissions and duplicate handling for all four implemented areas.
- **Sample data:** Choose the set of Sarawak attractions, accommodations, restaurants and transportation listings for demonstrations.
- **Coding and testing standards:** Agree on a Python code standard (for example PEP 8) and review/testing expectations; cite the selected standard in the report.
- **Integration dates and submission owner:** Set internal deadlines for working features, merged code, evidence capture and final report packaging.
- **Administrative clarifications:** Official documents inconsistently refer to 3–4-person groups or an individual cover sheet although this project has five members. Confirm the approved five-person group setup and whether the 40-page limit includes the A2 appendix with the lecturer/tutor via Canvas.

## 9. Latest group coordination — 14 November 2026

The following **requests and targets have been communicated in the group chat**. A message being sent is **not** proof that the work has been completed or that every team member has agreed.

| Communication | Current status | Next action |
| --- | --- | --- |
| Asked **Jiaqi** to begin the initial database schema and draft ER diagram, including tables, fields, keys and relationships. | **Requested; draft pending** | Share an initial schema for team review before other modules rely on database field names. |
| Asked **Michael** to begin the shared navigation bar, `base.html`, CSS and common page layout. | **Requested; common layout pending** | Share the initial UI structure so individual templates remain consistent. |
| Asked the remaining members to plan and code their assigned modules on feature branches without independently changing the shared database or common UI foundations. | **Instruction shared** | Start independent module logic and tests; agree on interfaces before integration. |
| Shared the repository, Flask setup commands and local homepage example with the group. | **Shared** | Each member should independently clone, install and run the starter website. |
| Proposed completing individual work by **“next Sunday or earlier”** to allow troubleshooting, integration, feedback and demonstration before the official deadline. | **Proposed internal target, not confirmed** | Specify the exact calendar date in the group chat. If “next Sunday” means **22 November 2026**, use that as the feature-completion target, leaving 23–26 November for integration, testing, evidence and the PDF. |

**Important:** The official submission deadline remains **Friday, 27 November 2026, 11:59 PM**. The internal target is a planning goal, not an extension or an official deadline.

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
