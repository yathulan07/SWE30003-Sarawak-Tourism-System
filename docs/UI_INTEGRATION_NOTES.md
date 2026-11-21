# UI preview integration — 22 Nov 2026

This patch makes Michael's Flask UI render at `http://127.0.0.1:5000/`.

## How to use
1. On `feature/ui` (never `main`), extract/copy the **contents** of this patch over matching project folders. Allow overwrite of the files listed below.
2. Do NOT copy `.git`, `.venv`, `.env`, local databases, or any font files from another package.
3. Install dependencies and launch using `python run.py` (or `./.venv/Scripts/python.exe run.py` on Windows).
4. Open `http://127.0.0.1:5000/` in your browser, not port 5500/5501 or an HTML file directly.
5. Run `python -m unittest discover -s tests -v` and commit after verifying.

## Files overwritten by design
- `app/__init__.py`: merges Michael's UI route/context registration with old feature placeholders under `/starter`.
- `app/routes/public.py`: Michael's visitor UI routes replace the old placeholder `/listings` implementation.
- `app/templates/base.html`: Michael's shared layout, replacing the starter design.
- `app/static/css/style.css`: Michael's shared styling, replacing starter CSS.
- `tests/test_starter.py`: updates old placeholder tests to UI smoke tests.

All other changes are additional UI assets, templates, and preview helpers.
The original 11 OO class files, feature route modules (`trip_plan.py`, `feedback.py`, `management.py`, `auth.py`), root `run.py`, dependencies, README, and `.gitignore` are untouched.

## Preview vs final functionality
- Public search uses in-memory demo data, not Jiaqi's MySQL database.
- Trip planning does not yet persist selections or enforce the 50-listing rule.
- Staff preview login is fake and MUST be replaced by `SessionManager` before submission.
- Staff management POST buttons show example messages but do not save to MySQL.
- Database field names and values differ from demo slugs; map them intentionally before connecting MySQL.
- Store any real secrets outside Git and disable `UI_PREVIEW` after real authentication is implemented.

## Workflow ownership
Michael reviews UI; Jiaqi owns MySQL/auth; Adnan listing review; Shania feedback; Yathulan TripPlan.
Do not merge this patch to `main` until the group reviews working UI routes.
