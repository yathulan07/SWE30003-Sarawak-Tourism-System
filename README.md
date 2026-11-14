# SWE30003 Assignment 3 — Sarawak Tourism Online System

Group repository for the **SWE30003 Object-Oriented Design (Part II)** implementation.

> **Status:** starter scaffold only. Only the homepage and *placeholder* routes are running. Search, login, trip planning, approval, feedback, database, and reports are **not implemented yet**.

## Proposed stack (team must confirm)
- Backend: Python 3 and Flask (object-oriented domain/services)
- Frontend: HTML, CSS, JavaScript
- Persistence: SQLite database (draft ER diagram required for this team's report); trip plan kept locally on tourist's device per Assignment 2
- Development: VS Code, Git and GitHub

## Run locally

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

If activation is blocked, run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\python.exe run.py` instead.

macOS/Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Open http://127.0.0.1:5000/ . The Flask development server is local only.

## Starter smoke tests

```sh
python -m unittest discover -s tests -v
```

## Responsibilities and module ownership
| Member | Feature | Main areas |
| --- | --- | --- |
| Jiaqi | Architecture, DB, staff authentication | `app/domain/staff_account.py`, `app/services/session_manager.py`, `app/routes/auth.py`, database migrations/schema |
| Michael | Public search, listings, UI | `app/routes/public.py`, `app/services/listing.py`, public templates and shared styling |
| Yathulan | Trip planning, validation and test coordination | `app/domain/trip_plan.py`, `app/routes/trip_plan.py`, `app/static/js/trip_plan.js`, tests |
| Adnan | Listing management and approval | `app/routes/management.py`, listing lifecycle and management templates |
| Shania | Feedback, reports, report assembly | `app/routes/feedback.py`, `app/domain/feedback.py`, `app/services/statistics.py`, `docs/` |

Shared classes and files should be agreed and reviewed before multiple people modify them. The Assignment 2 baseline classes are: `TourismListing`, `ServiceProvider`, `Listing`, `UserController`, `ListingCatalogue`, `TripPlan`, `Feedback`, `Statistics`, `StaffAccount`, `SessionManager`, and `TourismSystem`.

## How to collaborate
1. Clone the repository locally.
2. Create your own branch from `main` such as `feature/trip-plan` or `feature/feedback`.
3. Commit code and tests to your branch; push it to GitHub.
4. Open a pull request and get at least one teammate to review.
5. Merge into `main` after tests pass. Avoid directly editing `main` for feature work.

## Assignment 3 checklist
- Four **fully functional** operational areas, including dependencies.
- Final detailed OO class diagram, responsibility/collaboration refinements, bootstrap and interaction diagrams.
- Explain justified changes and non-changes to the **submitted** Assignment 2 (do not silently rewrite that submission).
- Database ER diagram/schema (team-agreed deliverable).
- Evaluate A2's good, missing, flawed and ambiguous aspects; describe lessons learnt.
- Code quality with cited coding standard.
- Compile/run evidence, successful and unsuccessful input, edits/deletions, outputs, exit/test screens (screenshots or narrated video).
- Source code and runnable implementation in a ZIP.
- PDF report with complete original Assignment 2 appended, plus cover sheet, marking sheet and signed contribution worksheet.

Due: Friday 27 November 2026, 23:59 (per Canvas).
