# Sarawak Tourism Online System: website

Shared web UI for SWE30003 Assignment 3. Flask and Jinja2, no build step.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                    # http://127.0.0.1:5000
```

Open `/styleguide` to see every shared component. Open `/staff/login` and use a
preview button to look at the staff console as a management user or administrator.

## What is here

```
app/
  __init__.py          app factory, shared template variables, error pages
  constants.py         categories, locations, statuses, roles (one place for every label)
  sample_data.py       PLACEHOLDER content, replace with the real classes
  auth_stub.py         PLACEHOLDER staff sign-in, replace with SessionManager
  routes/public.py     tourist pages
  routes/staff.py      staff console pages
  templates/
    base.html          the layout every page extends
    components/        navbar, footer, flash messages, icons, macros
    public/            home, listings, listing_detail, trip_plan, feedback
    staff/             login, dashboard, listings, listing_form, providers, feedback, reports, accounts
    errors/error.html  403, 404 and 500
    styleguide.html    every component on one page
  static/css/style.css the one stylesheet
  static/js/app.js     mobile menu, dismissible messages, confirm prompts
  static/fonts, img    self-hosted fonts and the woven pattern files
docs/UI_GUIDE.md       how to build a page that matches
```

Read `docs/UI_GUIDE.md` before adding a page.
