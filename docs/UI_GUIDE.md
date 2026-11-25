# UI guide

> Authentication update, 24 November 2026: use the integrated app at the repository root. Staff preview buttons and preview-role authentication have been removed. The nested standalone UI prototype refuses startup. `app/auth_stub.py` is a compatibility adapter to real authentication, and its retired `start_preview` helper always denies. The older integration checklist below is historical; follow `docs/integration/DATABASE_AUTH_SETUP.md` for current startup and login instructions.

How to add a page so it looks and behaves like the rest of the site.

## The rules

1. Every page extends `base.html`. Never write your own `<html>`, nav or footer.
2. Use the macros in `components/_macros.html` and the classes in `style.css`. If you need
   something new, add it to the shared files and show it on `/styleguide`, so the next person
   can reuse it.
3. Use the colour, spacing and type variables at the top of `style.css`. Do not add new
   hex colours, font sizes or radii in a page.
4. Put module-only CSS at the bottom of `style.css` under "Module additions", with a prefix
   (`.trip-...`, `.feedback-...`).
5. Labels, categories and statuses come from `constants.py`. Do not retype them.

## Add a page in three steps

**1. Add a route** in `routes/public.py` (tourists) or `routes/staff.py` (staff).

```python
@bp.get("/about")
def about():
    return render_template("public/about.html")
```

**2. Add a template.**

```jinja
{% extends "base.html" %}
{% set page_title = "About" %}
{% from "components/_macros.html" import page_header with context %}

{% block content %}
<div class="container">
  {{ page_header("About", lead="One sentence that says what this page is for.") }}
  <section class="section"> ... </section>
</div>
{% endblock %}
```

Staff pages also set `{% set nav_area = "staff" %}`, and table-heavy ones set
`{% set container_class = "container--wide" %}` and use `<div class="container container--wide">`.

**3. Add it to the nav bar**, if it needs a link: one `<li>` in `components/_navbar.html`.

## Page structure

- Full-width backgrounds go outside `.container`. Content goes inside it.
- `.container` sets width and side padding only. `.section` sets top and bottom padding only.
  Keep them on separate elements.
- One `<h1>` per page. The `page_header` macro writes it for you. Headings go in order
  (h1, h2, h3) with no skipped levels.

## Components

| Need | Use |
|------|-----|
| Page title, breadcrumbs, action buttons | `page_header(title, lead, crumbs)` (use `{% call %}` for buttons) |
| A listing in a grid | `listing_card(l)` inside `<div class="grid-cards">` |
| Listing or feedback status | `status_badge(status)` or `status_badge(status, "feedback")` |
| Form field with label, hint, error | `field(name, label, type=..., error=...)` |
| Message | `alert("success" or "info" or "warning" or "error", text)` |
| Nothing to show | `{% call empty_state(title, text) %}<a class="btn">Next step</a>{% endcall %}` |
| Dashboard number | `stat(value, label, hint)` |
| Report bar | `meter(label, value, total)` |
| Icon | `icon("route")` from `components/_icons.html` |
| Table | `.table-wrap > table.table` (scrolls sideways on phones) |
| Tabs that filter a list | `nav.tabs > a.tabs__link` with `aria-current="page"` |
| Buttons | `.btn`, `.btn--primary`, `.btn--gold` (book), `.btn--danger`, `.btn--ghost`, `.btn--sm` |

Import macros with `with context`, as in the skeleton above.

### Flash messages

Call `flash("Added to your trip plan.", "success")` in a route, then redirect. Categories are
`success`, `info`, `warning` and `error`. `base.html` shows them for you.

### Forms

- POST forms include `{{ csrf_field() }}`. It prints nothing today and becomes a real token
  when Flask-WTF `CSRFProtect` is switched on.
- Show validation errors with the `error=` argument of `field`, and one `alert("error", ...)`
  at the top of the form.
- Destructive actions: add `data-confirm="Question?"` to the `<form>`.

## Writing

- Sentence case everywhere. No ALL CAPS labels.
- Buttons start with a verb and say what happens: "Save draft", "Submit for review", "Publish".
- Use the same word for an action and its result: the **Publish** button leads to
  "Published: Old Town Food Trail."
- Errors say what is wrong and how to fix it. They do not apologise.
- Empty states say what to do next and offer the button for it.
- Use plain words for tourists. "Trip plan", not "saved items collection".

## Accessibility checks before you commit

- Tab through the page. Every control must show a visible focus ring.
- Every input has a visible `<label>` (the `field` macro does this).
- Icon-only buttons have an `aria-label`.
- Do not use colour alone to show state. Badges and alerts always carry text.

## Hooking up the real classes

Search the code for `TODO(` to find every place a placeholder stands in for a class from the
Object Design Document.

| Marker | Class | Where |
|--------|-------|-------|
| `TODO(SessionManager)` | SessionManager, StaffAccount | `auth_stub.py`, `staff/accounts.html` |
| `TODO(TripPlan)` | TripPlan | `routes/public.py`, `public/trip_plan.html`, `trip_count` in `__init__.py` |
| `TODO(Feedback)` | Feedback | `routes/public.py`, `new_feedback_count` in `__init__.py` |
| `sample_data.published_listings` | Listing, ListingCatalogue | replace with a call through UserController |
| `sample_data.summary_counts` | Statistics | `routes/staff.py` reports and dashboard |

Templates read only the field names used in `sample_data.py` (`title`, `category`, `location`,
`summary`, `description`, `price`, `hours`, `facilities`, `image`, `provider_id`,
`booking_url`, `status`, `last_editor`, `updated`). Keep those names and the templates keep working.

If the trip plan lives in the browser, call `STO.setTripCount(n)` from your script to update the
count beside "Trip plan" in the nav bar.

## Before the final submission

- Set `UI_PREVIEW` to `False` in `create_app`. This removes `/styleguide` and the staff
  preview buttons.
- Delete `auth_stub.py` and `sample_data.py` once nothing imports them.
- Set a real `SECRET_KEY` and enable CSRF protection.
- Add `<meta>` descriptions where useful with `{% set page_description = "..." %}`.

## Design notes

- The woven band under the nav bar and above the footer is the site's one decorative device.
  It comes from Sarawak textile patterns. Do not add more patterns elsewhere.
- Public pages use the indigo nav bar. Staff pages use the green one, so staff always know
  where they are.
- The body font (Atkinson Hyperlegible) draws zeros with a slash on purpose, so phone numbers
  and prices are hard to misread.
- Fonts are self-hosted in `static/fonts`, so the site works without an internet connection.
