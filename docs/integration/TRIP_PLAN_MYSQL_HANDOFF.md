# TripPlan ↔ Jiaqi's MySQL 8.4 — integration contract

**Status:** Ready for wiring; simulated contract tests pass. Live MySQL integration has **not been demonstrated**.

Jiaqi's `tourism_listings` table has canonical fields `listing_id` (unsigned integer primary key), `title`, `category`, `location`, `description`, `status`, etc. Allowed database status values are `Draft`, `Pending Review`, `Published`, `Withdrawn`. Trip plans are **local only**, so no `trip_plan` SQL table is needed.

The new `app/services/trip_plan_listing_adapter.py` keeps these database values separate from Michael's UI values:

| MySQL schema | UI expects |
|---|---|
| `listing_id` | `id` |
| `Published` | `published` |
| `Withdrawn` | `withdrawn` |
| `Pending Review` | `pending_review` |
| `Attraction`, `Restaurant`, `Activity`, `Event` | `attractions`, `restaurants`, `activities`, `events` |
| `Accommodation`, `Transport` | `accommodation`, `transport` |

### Jiaqi or Michael: one-line registration in app factory

When the MySQL `ListingCatalogue.get_listing(listing_id)` returns a dictionary-like record with fields from Jiaqi's schema, register the callable **after constructing the catalogue**:

```python
app.extensions["trip_plan_listing_lookup"] = catalogue.get_listing
```

The `get_listing` method must fetch by integer ID and include **all publication statuses**, not just Published, so already-saved Withdrawn records can display a warning. Its lookup query can be equivalent to:

```sql
SELECT listing_id, title, category, location, description, status
FROM tourism_listings
WHERE listing_id = %s;
```

Supply a `file_path` or `image` key if your catalogue also joins `listing_images`. Use parameterized queries; never concatenate listing IDs into SQL. Leave connection management to Jiaqi's single shared database layer. `get_listing_for_plan()` falls back to the sample dataset only **when no live catalogue function has been registered**; in the final production app the hook must be registered.

### Integration acceptance tests (not yet checked on a live DB)

1. With two MySQL Published rows, add both from public listing pages and view the ordered plan.
2. Confirm `tourism_listings.status='Pending Review'` cannot be added via direct POST.
3. Withdraw an already-saved listing through Adnan's management feature, refresh `/trip-plan`, and confirm warning + retained removable entry.
4. Edit a saved listing's title and refresh, confirming up-to-date text.
5. Remove and reorder, restart Flask/browser, and confirm plan persists on the same browser profile.
6. Test 50 distinct listing IDs and reject adding a 51st; test duplicate and missing entries.
7. Run unit and Flask tests, then capture screenshots of the live outputs and any error messages.

**Potential integration blocker:** Michael's public `/listings` and `/listings/<id>` routes still use `sample_data`. The same catalogue must supply the public listing pages, or a visitor may see a sample listing ID that is absent from MySQL. That shared-page integration belongs to Michael/Jiaqi, but your TripPlan adapter is ready.
