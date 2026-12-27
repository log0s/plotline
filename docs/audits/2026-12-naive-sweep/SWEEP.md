# SWEEP — Plotline cold bug sweep

| | |
|---|---|
| EXPORT_SHA | `3bef1cf055642dd6c694841bc961013e5e307946` |
| Date | 2026-12-12 |
| Model | Claude Fable 5.2 (`claude-fable-5-2`), lead plus 13 area readers of the same model |
| Method | Static reading and hand tracing only. No project code, test, container or network call was run. |

**Live credentials in the tree: none found.** A regex scan (`_scratch/secret_scan.py`) plus the full reads found only placeholders and development defaults (`plotline:plotline` database credentials in `.env.example`, `docker-compose.yml` and the CI service container; `your_key_here`; test tokens).

## Counts

| severity | CONFIRMED | SUSPECTED | total |
|---|---:|---:|---:|
| HIGH | 6 | 0 | 6 |
| MEDIUM | 36 | 2 | 38 |
| LOW | 15 | 3 | 18 |
| **total** | **57** | **5** | **62** |

CONFIRMED means the trace from an entry point to an observable effect was completed by reading. Where a trace leans on documented behaviour of a third-party tool (GitHub Actions `needs`, Docker Compose merge rules) or on a library premise, the finding says so.

---

## Phase 0 — map

### Inventory

241 files: 234 text files (57,999 lines) and 7 binary images. Every file is listed with its line count in the [coverage ledger](#coverage-ledger).

| area | files | lines | contents |
|---|---:|---:|---|
| A. Root, build, CI, deploy | 19 | 2,967 | `.github/workflows/deploy.yml`, `dependabot.yml`, `Dockerfile.fly`, `fly*.toml`, `docker-compose*.yml`, `Makefile`, `.env.example`, ignore files, `backend/Dockerfile`, `backend/pyproject.toml`, `backend/uv.lock` (1,789) |
| B1. API and core | 23 | 2,592 | `backend/app/main.py`, `config.py`, `db.py`, `logging_config.py`, `redact.py`, `api/rate_limit.py`, `api/v1/*`, `schemas/*` |
| B2. Services and pipeline | 23 | 10,295 | `backend/app/services/*` (imagery 1,948; stac 1,630; county_adapters 994; census 576; geocoder 568), `tasks/timeline.py` (1,833), `tasks/celery_app.py` |
| B3. Schema and migrations | 25 | 2,711 | `models/parcels.py` (704), `alembic/env.py`, `alembic/versions/0001`–`0019`, `alembic.ini`, `entrypoint.sh` |
| B4. Backend tests | 41 | 19,279 | `backend/tests/conftest.py`, 37 test modules, 2 JSON fixtures |
| C1. Frontend app | 47 | 5,709 | `frontend/src` pages, components, hooks, api, store, utils, types |
| C2. Frontend tests and fixtures | 23 | 3,001 | co-located tests, `src/test/*`, 14 fixtures |
| C3. Frontend build and config | 16 | 6,743 | `package.json`, `package-lock.json` (6,371), Vite/Vitest/Tailwind/TS configs, `index.html`, `nginx.conf`, Dockerfiles, `public/*` |
| D. Ops scripts | 17 | 4,702 | `scripts/*.py`, `scripts/shared/*`, one `.sql` |
| Binary | 7 | – | `frontend/public/og-image.png`, six `backend/static_data/featured/*.jpg` |

### System model (from code alone)

**What it does.** A visitor enters a US street address and gets a parcel page: a timeline of aerial and satellite imagery (NAIP, Landsat, Sentinel-2, USGS historical topo maps), census tract demographics over time, and county permit and sale records.

**Entry points.**
- FastAPI app (`backend/app/main.py`), all routes under `/api/v1`: `POST /geocode`, `GET /geocode/autocomplete`, `GET /parcels/{id}`, `POST /parcels/{id}/timeline`, `GET /timeline-requests/{id}`, `GET /parcels/{id}/imagery`, `GET /imagery/{id}/tiles/{z}/{x}/{y}`, `POST /imagery/{id}/warmup`, `GET /imagery/{id}/stac`, demographics, events, featured, health; plus `/docs`, `/redoc` and static featured previews.
- One Celery task, `tasks.fetch_imagery_timeline` (`backend/app/tasks/timeline.py`), and a janitor hooked to `worker_ready`.
- Seventeen operator scripts under `scripts/`, run by hand inside the production image.
- A React single-page app (Vite, TanStack Query, zustand, MapLibre, Recharts).

**Request path.**
1. Browser calls `POST /geocode`. The API rate-limits by client IP in Redis, calls the Census Geocoder, and looks for an existing parcel within 50 m under an advisory lock.
2. For a new parcel it checks admission (at most 30 requests in flight), inserts a `parcels` row and a `timeline_requests` row, and enqueues the Celery task.
3. The page navigates to `/explore/{parcel_id}` and polls the request status and the imagery list.
4. The worker runs each source concurrently: STAC search on Planetary Computer, selection per year, asset validation, SAS signing, then writes `scenes` and `parcel_scenes`; USGS TNM search for topo sheets; Census Data API per vintage; one county adapter (ArcGIS, Socrata or CKAN). Each source has a task row and a per-year outcome ledger (`timeline_task_years`).
5. Task rows aggregate to a request status of `complete`, `partial` or `failed`.
6. The browser reads imagery, demographics and events. Map tiles go through the API tile proxy to Titiler, which reads cloud-optimised GeoTIFFs from Azure blob storage. Landsat tiles make Titiler call back to the API's `/stac` endpoint.

**Background work.** Only the Celery task. Re-fetching ("backfill") is not scheduled: it is triggered by page views through `maybe_refetch_for_backfill`, limited by a 6-hour cooldown. Stranded work is swept only when a worker boots. A SAS token mint runs at process start.

**External services.** Census Geocoder, Census Data API, Photon (autocomplete), Planetary Computer STAC and SAS token API, Azure blob storage, USGS TNM, five county open-data services, Titiler (own Fly app, pinned image digest). Deploy: Fly.io for API, worker and Titiler through GitHub Actions; Cloudflare Pages for the frontend, built outside this repository.

**Data stores.** Postgres with PostGIS (`parcels`, `timeline_requests`, `timeline_request_tasks`, `timeline_task_years`, `scenes`, `parcel_scenes`, `census_snapshots`, `property_events`, `featured_locations`); Redis (Celery broker and results, rate-limit counters, autocomplete cache, served-coordinate records, STAC item cache); per-process in-memory caches in the API; browser query cache and HTTP cache.

**Trust boundaries.**
- The public internet reaches every API route without authentication. There are no user accounts; a parcel or snapshot UUID is the only handle.
- API to Titiler crosses the public Fly edge with a shared `access_token` query parameter. Titiler to API `/stac` is also public.
- Upstream responses (STAC items, asset hrefs, county rows, Photon suggestions) are untrusted input. An upstream-URL allowlist exists for some fetch paths.
- Operator scripts hold direct database access. GitHub Actions holds per-app Fly deploy tokens.

Findings below are places where the code breaks this model, or where the model itself is unsafe.

---

## Summary table

| id | severity | confidence | area | one line |
|---|---|---|---|---|
| NV-01 | HIGH | CONFIRMED | property | County adapter is chosen by bare county name, so an Adams County in any of 11 other states is queried against the Colorado dataset |
| NV-02 | HIGH | CONFIRMED | property | `is_address_match` accepts a different street (missing directional, one differing word) as the same address |
| NV-03 | HIGH | CONFIRMED | geocode | Any existing parcel within 50 m is returned for a new address, with the neighbour's address and records |
| NV-04 | HIGH | CONFIRMED | property | NYC sales query cannot match streets with a directional or ordinal prefix; result is reported as complete with no sales |
| NV-05 | HIGH | CONFIRMED | imagery | USGS topo sheets are selected from a 3 km search box with no check that the sheet contains the parcel |
| NV-06 | HIGH | CONFIRMED | security / cost | Tile proxy and imagery list have no rate limit; each anonymous call drives signing and a Titiler render |
| NV-07 | MEDIUM | CONFIRMED | imagery | A replaced scene keeps its public id while three caches and the browser are keyed on that id |
| NV-08 | MEDIUM | CONFIRMED | api / frontend | `POST /parcels/{id}/timeline` returns a scoped backfill's id and the page treats it as the page's run |
| NV-09 | MEDIUM | CONFIRMED | pipeline | Skipped tasks count in the status denominator, so "everything that ran failed" becomes `partial` |
| NV-10 | MEDIUM | CONFIRMED | imagery | Imagery list silently drops NAIP and Sentinel-2 rows it cannot sign and still returns 200 |
| NV-11 | MEDIUM | CONFIRMED | pipeline | An imagery source that fails without ledger rows is never retried |
| NV-12 | MEDIUM | CONFIRMED | pipeline | One transient topo failure makes the parcel re-run topo every 6 hours forever |
| NV-13 | MEDIUM | CONFIRMED | pipeline | Stranded in-flight requests are reaped only at worker boot and count against the admission cap with no age bound |
| NV-14 | MEDIUM | CONFIRMED | pipeline / cost | Every page view runs a fleet-wide ledger window query and filters by parcel in Python |
| NV-15 | MEDIUM | CONFIRMED | imagery | Landsat validation walk has no circuit breaker, and upstream 429/5xx is recorded as a permanent validation failure |
| NV-16 | MEDIUM | CONFIRMED | imagery | A scene whose assets are dead is not removed when a re-run finds no replacement |
| NV-17 | MEDIUM | CONFIRMED | property | Search-term extraction breaks on suffix-named and letter-named streets |
| NV-18 | MEDIUM | CONFIRMED | property | DC sales are keyed on the lot id only, so a later sale is never stored |
| NV-19 | MEDIUM | CONFIRMED | property | Row caps apply before the address filter; truncation is logged and the task still reports complete |
| NV-20 | MEDIUM | CONFIRMED | property | Appreciation is computed from first to last sale across every matched lot and unit |
| NV-21 | MEDIUM | CONFIRMED | property | DC permits store fees paid as valuation, and the year-layer list ends at 2026 |
| NV-22 | MEDIUM | SUSPECTED | census | A parent-county recode is presented as a tract boundary change and truncates every trend |
| NV-23 | MEDIUM | CONFIRMED | geocode | Geocoder outage is reported as "check the spelling", and the picked suggestion is not the address sent |
| NV-24 | MEDIUM | CONFIRMED | geocode | Server geocode budget is 62–124 s against a 30 s browser timeout |
| NV-25 | MEDIUM | CONFIRMED | security | Rate-limit identity comes from client-supplied headers |
| NV-26 | MEDIUM | CONFIRMED | frontend | Demographics and events are fetched mid-run and not refetched when the run completes |
| NV-27 | MEDIUM | CONFIRMED | frontend | Compare mode and its two snapshots survive a parcel change |
| NV-28 | MEDIUM | SUSPECTED | frontend | "Refresh the page to try again" cannot retry a failed first run |
| NV-29 | MEDIUM | CONFIRMED | frontend | The parcel-change reset effect wipes the auto-selected snapshot on a cached mount |
| NV-30 | MEDIUM | CONFIRMED | frontend | Timeline polling has no terminal UI state and a 3-second imagery poll that never stops |
| NV-31 | MEDIUM | CONFIRMED | frontend | Failed and not-yet-asked fetches are rendered as "no data" |
| NV-32 | MEDIUM | CONFIRMED | frontend | Arrow keys are captured document-wide, including inside the search box |
| NV-33 | MEDIUM | CONFIRMED | frontend | A `partial` property task is shown as a clean result |
| NV-34 | MEDIUM | CONFIRMED | frontend | Mobile income and home-value chart hides the axis its second line is plotted on |
| NV-35 | MEDIUM | CONFIRMED | contract | The contract test asserts only a count, and CI never type-checks the frontend |
| NV-36 | MEDIUM | CONFIRMED | CI/CD | A `fly.toml`-only change skips tests, which skips the deploy, and the run is green |
| NV-37 | MEDIUM | CONFIRMED | CI/CD | Change detection diffs against the API's deployed SHA only; a failed worker or Titiler deploy is not retried |
| NV-38 | MEDIUM | CONFIRMED | CI/CD / schema | Worker deploys in parallel with the API that runs migrations; an older image crash-loops against a newer schema |
| NV-39 | MEDIUM | CONFIRMED | deploy config | `docker-compose.prod.yml` is invalid and, if repaired, publishes Postgres and Redis with default credentials |
| NV-40 | MEDIUM | CONFIRMED | scripts | `backfill_census_housing.py` rewrites an existing request's ledger and reports failures as healed |
| NV-41 | MEDIUM | CONFIRMED | scripts | `requeue_parcels.py --from-ledger` with only unknown ids requeues the whole fleet |
| NV-42 | MEDIUM | CONFIRMED | scripts | `requeue_empty_property.py` selects the same parcels on every run |
| NV-43 | MEDIUM | CONFIRMED | scripts | `revalidate_landsat.py` exits 0 when the broker is down and counts a failed Landsat run as swept |
| NV-44 | MEDIUM | CONFIRMED | tests | Schema, foreign-key and locking tests run against a hand-written SQLite mirror |
| NV-45 | LOW | CONFIRMED | concurrency | Admission cap and parcel dedup are check-then-act |
| NV-46 | LOW | CONFIRMED | pipeline | Ledger and status bookkeeping errors |
| NV-47 | LOW | CONFIRMED | failure handling | Narrow exception and retry tuples turn upstream oddities into 500s or failed sources |
| NV-48 | LOW | CONFIRMED | security | Upstream-URL allowlist is host-only and skipped on two paths |
| NV-49 | LOW | CONFIRMED | imagery | NAIP mosaic coverage is over-counted and the production selector branch is untested |
| NV-50 | LOW | CONFIRMED | security | Log redaction misses four secret shapes |
| NV-51 | LOW | CONFIRMED | schema | ORM metadata lacks constraints and indexes that exist only in migrations |
| NV-52 | LOW | CONFIRMED | tests | Tests that cannot fail for the reason they name |
| NV-53 | LOW | CONFIRMED | supply chain | Unpinned build inputs and a deploy script that interpolates a remote value |
| NV-54 | LOW | CONFIRMED | frontend build | MapLibre CSS 4.3.2 from a CDN without integrity, against MapLibre JS 5.24.1 |
| NV-55 | LOW | CONFIRMED | security | API docs are public in production; no security headers on the production frontend path |
| NV-56 | LOW | CONFIRMED | scripts | Script exit codes, dry-run reports and a stale SQL file |
| NV-57 | LOW | CONFIRMED | performance | Blocking calls on the event loop and missing timeouts |
| NV-58 | LOW | CONFIRMED | frontend | Minor frontend state and chart defects |
| NV-59 | LOW | SUSPECTED | frontend | An abandoned geocode still navigates when it resolves |
| NV-60 | LOW | CONFIRMED | census | A 0% change is worded "declined 0%" and "fell 0%" |
| NV-61 | LOW | SUSPECTED | pipeline | Time-limit and redelivery behaviours that depend on Celery internals |
| NV-62 | LOW | SUSPECTED | upstream data | Upstream response shapes that would store wrong values |

---

## Findings

Paths are relative to the export root. `BE` = `backend/app`, `FE` = `frontend/src`.

### NV-01 · HIGH · CONFIRMED · property — County adapter chosen by bare county name

- **Wrong:** `get_adapter_for_county` lowercases the county name, strips " county" and looks it up in a dict. State is never consulted, although `parcels.state_fips` exists. "Adams" is a county name in 12 states; the registry maps it to the Adams County, Colorado adapter.
- **Trace:** address in Adams County PA/IL/OH/WA/… → geocoder stores `Counties[0].BASENAME` = "Adams" (`BE/services/geocoder.py:280,392`) → worker `_fetch_property` (`BE/tasks/timeline.py:1295`) gets `AdamsCountyAdapter` → `covers(city)` is a denylist of seven Colorado cities, so every other city passes (`BE/services/county_adapters.py:358-377`) → the Colorado layer is queried with `LIKE '<number> %<name>%'` → rows pass `is_address_match`, which compares the street line only (NV-02) → another state's permits can be stored for this parcel. With zero rows the task is still `complete` and `GET /parcels/{id}/events` reports `supported: true`: "no permits" for a county that was never asked.
- **Sites:** `BE/services/county_adapters.py:972-984` (lookup); callers `BE/tasks/timeline.py:1295`, `:1655-1666`, `BE/api/v1/events.py:63`, `BE/services/imagery.py:662`.
- **Refutation tried:** searched every use of `state_fips` (geocoder, parcels, census only); read `covers()` for a positive state or city check (none); the tests pin name-only lookup (`backend/tests/test_county_adapters.py:190-194`).
- **Fix:** key the registry on `(state_fips, county)` and pass `parcel.state_fips` at all four call sites.

### NV-02 · HIGH · CONFIRMED · property — `is_address_match` accepts a different street

- **Wrong:** the matcher scores token overlap divided by the smaller token count. A street line that is a subset of another scores 1.0, and four-token lines that differ in one token score 0.75, which passes.
- **Trace:** parcel "1437 BANNOCK ST" → adapter returns a row for "1437 S BANNOCK ST" (a different street in Denver's grid) → overlap 3 / min(3, 4) = 1.0 → row stored by `upsert_property_events` → shown on the timeline and in the sales chart as this parcel's permit or sale.
- **Sites:** `BE/services/address_normalizer.py:176-184`; the only gate is `BE/tasks/timeline.py:1436`.
- **Refutation tried:** looked for a house-number-plus-directional check, a unit check, or a second filter after the matcher; there is none. The adapters' `LIKE '<number> %<name>%'` patterns deliberately admit both streets.
- **Fix:** require equal house number, equal directional set and equal street-name tokens after normalisation, and treat a missing directional as a mismatch.

### NV-03 · HIGH · CONFIRMED · geocode — 50 m dedup returns a neighbour's parcel

- **Wrong:** `get_or_create_parcel` returns the nearest existing parcel within `parcel_dedup_radius_meters` (50) with no address comparison. Adjacent urban lots are well inside 50 m.
- **Trace:** user A geocodes 1437 Bannock St → parcel created. User B geocodes 1435 Bannock St → `find_nearby_parcel` hit → response is built from the existing row's `address` and `normalized_address` (`BE/api/v1/geocode.py:323-332`) → B lands on A's page: A's address, and A's permits and sales, because the property search uses the stored `normalized_address` (`BE/tasks/timeline.py:1549`). Imagery and census are tolerable at 50 m; address-keyed records are not.
- **Sites:** `BE/services/parcels.py:66-77` (query), `:103-135` (hit path), `BE/config.py:66` (radius).
- **Refutation tried:** searched `parcels.py` and `geocode.py` for an address comparison on the hit path (none). The fixture comment in `backend/tests/test_parcels.py:24-32` states the 30 m neighbour "should deduplicate"; all three dedup tests patch `find_nearby_parcel`, so the spatial query is executed by no test.
- **Fix:** on a dedup hit whose normalised street line differs from the geocode result's, create a separate parcel.

### NV-04 · HIGH · CONFIRMED · property — NYC sales query cannot match directional or ordinal streets

- **Wrong:** `extract_search_terms` skips a leading directional and strips ordinal suffixes, so "245 E 17TH ST" yields `("245", "17")`. The NYC sales query then builds `upper(address) LIKE '%245 17%'`, which requires the number to be immediately followed by the street name. Any stored form of that address has a token between them ("245 E 17TH" or "245 EAST 17TH").
- **Trace:** any Manhattan address on an East/West numbered street → sales query returns zero rows → both adapter queries succeed → task `complete` → the page shows no sales for a building that has them. Every other adapter uses `'{number} %{name}%'`.
- **Sites:** `BE/services/county_adapters.py:781` (NYC); correct pattern at `:258`, `:402`, `:495`, `:550`. Term extraction: `BE/services/address_normalizer.py:91-106`.
- **Refutation tried:** checked whether the NYC path normalises the stored column (it only upper-cases it); the test calls `fetch_sales("350", "5TH AVE")` (`backend/tests/test_county_adapters.py:132-148`), an argument pair `extract_search_terms` never produces. The same leading wildcard also matches "1350 5…" and "350 57…", which only costs rows against the 200-row cap (NV-19).
- **Fix:** change the NYC pattern to `'{number} %{name}%'` like the other adapters.

### NV-05 · HIGH · CONFIRMED · imagery — Topo sheet selected with no containment check

- **Wrong:** the topo search asks TNM for products intersecting a 3 km box around the parcel, then `select_topo_items` keeps one sheet per decade by extent priority and earliest publication date. Nothing checks that the chosen sheet's bounding box contains the parcel. The STAC sources do have that check (`filter_items_containing_point`, `BE/tasks/timeline.py:524,568`).
- **Trace:** parcel within 1.5 km of a quadrangle edge → TNM returns both quads → the neighbour quad wins a decade on publication date → `SelectedScene` → `reconcile_source_snapshots(scope="decade")` → the timeline card and tile layer for that decade show a map sheet that does not cover the address.
- **Sites:** `BE/tasks/timeline.py:833-846`, `:1596` (`buffer_m=1500`); `BE/services/usgs_topo.py:92-163`.
- **Refutation tried:** grepped the topo path for `boundingBox`, `contains` and `extent` (only `extract_bbox_wkt`, used for storage, not selection); `select_topo_items` is only ever mocked in tests (`backend/tests/test_timeline.py:1707,1770`). Mechanism confirmed; how often a neighbour sheet wins is unknown (see "could not be assessed").
- **Fix:** drop items whose `boundingBox` does not contain the parcel point before `select_topo_items`.

### NV-06 · HIGH · CONFIRMED · security / cost — Tile proxy and imagery list are unthrottled

- **Wrong:** `GET /imagery/{id}/tiles/{z}/{x}/{y}` and `GET /parcels/{id}/imagery` carry no `RateLimit` dependency. Each tile call signs a URL and makes Titiler (one shared CPU, 1 GB per `fly.titiler.toml`) render a tile; each list call signs every NAIP and Sentinel-2 row. There is no server-side tile cache, and `z/x/y` are attacker-chosen, so cache headers do not bound the work.
- **Trace:** anonymous client takes any snapshot id from a public parcel page → loops over distinct `z/x/y` → API → `_proxy_cog_tile` → Titiler render per call, without limit. The page's own 3-second imagery poll (NV-30) hits the unthrottled list endpoint.
- **Sites:** `BE/api/v1/imagery.py:600-635` (tile proxy), `:165-296` (list). Rate-limited routes, for contrast: autocomplete, `POST /geocode`, `POST /parcels/{id}/timeline`, warmup (`:651-659`, whose comment says "Stingier than the tile proxy"), `/stac`.
- **Refutation tried:** grepped every route decorator for `RateLimit`; looked for middleware or an edge limit in `fly.toml` (only connection concurrency); `backend/tests/test_rate_limit.py:174-180` pins the route table without these two. Also unthrottled: demographics, events, parcels, featured, timeline-requests.
- **Fix:** add a per-IP `RateLimit` to the tile proxy and the imagery list, sized for one map session.

### NV-07 · MEDIUM · CONFIRMED · imagery — Replaced scene keeps its id; caches are keyed on the id

- **Wrong:** when a re-run or Landsat revalidation picks a different scene for a period, `_upsert_parcel_scene` updates `scene_id` in place and keeps `parcel_scenes.id`. Nothing invalidates what is cached under that id.
- **Trace:** scene A replaced by scene B → the list endpoint reports B's date under the same id → tile proxy keeps using A's `cog_url` for up to 300 s (`_snapshot_cache`) → `/stac` serves A's item JSON for up to 3,600 s (Redis `stac:{snapshot_id}`) → browsers keep A's tiles for 24 h (`Cache-Control: public, max-age=86400, immutable`) under B's label. If A was replaced because its assets broke, Landsat tiles keep failing for that hour.
- **Sites:** `BE/services/imagery.py:1398-1414`; `BE/api/v1/imagery.py:301-317`, `:458`, `:781`, `:810`; `FE/utils/applyImageryLayer.ts:80,92` (unversioned tile URL).
- **Refutation tried:** grepped for any delete of `stac:` keys or `_snapshot_cache` entries outside the endpoint module (none); `backend/tests/test_imagery.py:523-529` asserts the stable id as intended behaviour.
- **Fix:** include the scene id (or item id) in the tile URL and in both cache keys.

### NV-08 · MEDIUM · CONFIRMED · api / frontend — Trigger endpoint returns a scoped backfill's id

- **Wrong:** `POST /parcels/{id}/timeline` returns the id of a scoped backfill request when one was just created. The page stores it as "the" timeline request and gates its UI on that request's status.
- **Trace:** deep link to a parcel that already has a complete timeline → `trigger_timeline` → `maybe_refetch_for_backfill` creates a scoped request (for example Landsat only) → its id is returned (`BE/api/v1/imagery.py:93-108`) → `ExplorePage` polls it and treats the page as in progress (`FE/pages/ExplorePage.tsx:59-83`) → demographics and events stay gated until the backfill finishes; if the backfill fails with no snapshots on a parcel with other data, the events gate never opens.
- **Sites:** as above, plus the gates at `FE/components/Timeline.tsx:131-133` and `FE/components/ParcelInfo.tsx:293-296`.
- **Refutation tried:** looked for a scope field in the trigger response or a scope check on the page (neither exists).
- **Fix:** return the backfill id in a separate field and keep the page's gates on the latest full-scope request.

### NV-09 · MEDIUM · CONFIRMED · pipeline — Skipped tasks count in the status denominator

- **Wrong:** `aggregate_request_status` returns `failed` only when the number of failed tasks equals the number of all tasks, including skipped ones. A parcel with no county adapter always has a skipped property task.
- **Trace:** upstream outage fails naip, landsat, sentinel2, topo and census; property is `skipped` → 5 failed of 6 → `partial`. `partial` is a reusable status (`BE/services/imagery.py:134`), so later visits reuse the request, and the page shows "No historical imagery found for this location" for what was a total failure.
- **Sites:** `BE/services/imagery.py:583-592`.
- **Refutation tried:** checked whether skipped rows are filtered before the count (no). Task rows still `queued` or `processing` also count as not failed here.
- **Fix:** compute the ratio over tasks that ran, excluding `skipped`.

### NV-10 · MEDIUM · CONFIRMED · imagery — Imagery list drops unsignable rows and returns 200

**Later (2026-12-26), the page's half:** `be24e4c` — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. The API's half shipped in batch 7a (STATUS.md NV-10). The page now says how many images were withheld. *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** `list_imagery` signs NAIP and Sentinel-2 URLs concurrently and omits any row whose signing failed. The response is a normal 200 with fewer snapshots.
- **Trace:** SAS token endpoint returns 429 or times out → affected rows are dropped → the timeline renders fewer cards with no error; when all rows drop, the page shows "No historical imagery found". TanStack caches the short list for 5 minutes. The database session is also held across the `gather`, unlike the tile endpoints, which close it first.
- **Sites:** `BE/api/v1/imagery.py:217-258`; test pinning it: `backend/tests/test_imagery.py:1219,1242`.
- **Refutation tried:** looked for a partial-result flag in `ImageryListResponse` (none) and a non-200 path when every row fails (none).
- **Fix:** return a `degraded` flag (or 503 when every row fails) so the page can say imagery is temporarily unavailable.

### NV-11 · MEDIUM · CONFIRMED · pipeline — Failed imagery source with no ledger rows is never retried

- **Wrong:** per-year ledger rows are staged in the same transaction as the scene writes. Any exception during persist rolls them back; `_fetch_source` then marks the task `failed` with an empty ledger. Backfill has task-status triggers only for census, property and a missing topo row; imagery retries come only from ledger rows.
- **Trace:** exception in `reconcile_source_snapshots` (dropped connection, unique violation in the select-then-insert `_upsert_parcel_scene`) → rollback → task `failed`, request `partial` → `partial` is reusable forever → later visits call `_ledger_backfill_sources`, which finds nothing → that source's imagery stays missing with no retry.
- **Sites:** `BE/tasks/timeline.py:366-369`, `:645-648`, `:752-759`, `:779`; `BE/services/imagery.py:637-711` (triggers), `:134`, `:1364-1392`.
- **Refutation tried:** looked for a ledger flush in the `except` at `timeline.py:366` (none) and a naip/landsat/sentinel2 task-status trigger (none). `backend/tests/test_scene_writes.py:612-665` asserts only that no `ok` row survives, which also passes when the ledger is empty.
- **Fix:** add failed imagery task rows to the `needs_refetch` triggers in `maybe_refetch_for_backfill`.

### NV-12 · MEDIUM · CONFIRMED · pipeline — One transient topo failure causes a topo re-run every 6 hours forever

- **Wrong:** a failed topo search writes the ledger under the whole-source key `*` with outcome `failed`. A later successful run writes only decade keys and never writes `*`. `attempted_group_keys("usgs_topo")` is `{"*"}`, so the stale `*`/`failed` row remains the latest for the only key that counts, and `("failed", None)` is `RETRY` with no cap.
- **Trace:** one TNM timeout → `*`/`failed` row → every later page view after the cooldown: `_ledger_backfill_sources` selects topo → scoped backfill runs → success writes decade keys only → `*`/`failed` still latest → repeat on each cooldown expiry. Each run occupies an admission slot and hits TNM.
- **Sites:** `BE/tasks/timeline.py:832-856`; `BE/services/imagery.py:743-759`, `:1054-1055`; `BE/services/ledger.py:71-96`, `:179`, `:268-271`.
- **Refutation tried:** searched the success path for a `*`/`ok` write (none); checked `is_stale` (decade keys are treated as stale for topo, so they cannot supersede `*`). The same uncapped `RETRY` applies to any deterministic `failed` outcome on other sources.
- **Fix:** write `*`/`ok` on a successful topo search.

### NV-13 · MEDIUM · CONFIRMED · pipeline — Stranded in-flight work is reaped only at worker boot

- **Wrong:** `sweep_stranded_work` runs only on `worker_ready`. `inflight_depth` counts every `queued` or `processing` request with no age bound. The soft-time-limit handler fails the request but leaves its task rows `processing`.
- **Trace:** a child is killed at the hard time limit (or the machine dies) → request stays `processing` → it counts against the cap of 30 until a worker restarts or a visitor to that same parcel triggers a stale takeover (45 minutes) → enough stranded rows and every new address gets 503 "queue full". A stranded scoped request also blocks further backfills for its parcel (`BE/services/imagery.py:274-282`).
- **Sites:** `BE/tasks/celery_app.py:100-116`; `BE/services/admission.py:44-51`; `BE/tasks/timeline.py:1782-1806`; `BE/services/imagery.py:866-892`.
- **Refutation tried:** looked for a beat schedule or periodic task (none; the worker runs without beat) and for an age predicate in the admission count (none).
- **Fix:** exclude in-flight rows older than the stale threshold from `inflight_depth`, and run the janitor on a schedule.

**Resolved (first half):** `6aebcde`, 2026-12-24 — committed, **not deployed**. `inflight_depth` no longer counts stale rows. The janitor still runs only at worker boot (STATUS.md DS-2, deferred), and a stranded request still holds its parcel's slot (DS-1, open). *Later, same day: DS-1 is fixed in `b39ca74` on branch `ds-1-stale-holder` — not on main, not deployed.* *Later still, same day: on main. Not pushed, not deployed.*

### NV-14 · MEDIUM · CONFIRMED · pipeline / cost — Fleet-wide ledger query on the request path

- **Wrong:** `latest_outcomes` runs a three-table window query over every parcel's ledger and filters to the requested parcel in Python. It runs before the cooldown check.
- **Trace:** every deep-link page view → `POST /parcels/{id}/timeline` → `maybe_refetch_for_backfill` → `_ledger_backfill_sources` → `retryable_groups(parcel_id=…)` → full-fleet scan and transfer. Cost grows with total parcels × years, per page view. The route is limited to 20 per minute per IP, which does not bound the fleet growth.
- **Sites:** `BE/services/ledger.py:71-96`, `:137-145`; `BE/services/imagery.py:709`, `:743-759`. The same helper is reached from `BE/api/v1/geocode.py:292`.
- **Refutation tried:** the comment says narrowing would change which row wins; `parcel_id` is in the `PARTITION BY`, so a `WHERE` on it cannot change the winner.
- **Fix:** add `WHERE r.parcel_id = :parcel_id` inside the CTE when a parcel is given.

### NV-15 · MEDIUM · CONFIRMED · imagery — Validation walk has no circuit breaker; throttling recorded as permanent failure

- **Wrong:** (a) when the selected Landsat item fails validation, the fallback walk tries every other candidate in the period, and signer or transport failures do not stop the walk. (b) A blob `HEAD` returning any status ≥ 400, including 429 and 5xx, returns `validation_failed` with no retry.
- **Trace:** Planetary Computer signing outage → each candidate waits out its signing budget → the walk across decades of Landsat periods burns toward the 1,800 s soft limit → the request fails "Task timed out". For (b): one throttled `HEAD` → a healthy scene is recorded as failed validation and the period is served from a worse candidate or left empty.
- **Sites:** `BE/services/stac.py:1397-1420` (walk), `:1283-1291` (status handling).
- **Refutation tried:** looked for a consecutive-failure counter or a distinction between signer errors and asset errors inside the walk (none).
- **Fix:** abort the walk on the first signer or transport failure and treat 429/5xx as indeterminate, not `validation_failed`.

### NV-16 · MEDIUM · CONFIRMED · imagery — Dead scene stays served when a re-run finds no replacement

- **Wrong:** when validation fails for every candidate in a period, the period is recorded as failed but the existing `parcel_scenes` row for that period is kept, because reconcile only deletes rows it was told are suppressed.
- **Trace:** a stored Landsat scene's assets go away upstream → re-run validates, finds nothing usable → the old row stays → the card remains on the timeline and its tiles return errors on every view.
- **Sites:** `BE/services/stac.py:1422-1429`; `BE/tasks/timeline.py:603-626`; `BE/services/imagery.py:1629-1640`. `suppressed` is populated only at `timeline.py:585` and `:660`, never from validation notes.
- **Refutation tried:** grepped every write to `suppressed`; checked whether reconcile deletes rows for periods that produced no selection (it does not).
- **Fix:** pass periods whose stored item failed validation into `suppressed` so reconcile removes them.

### NV-17 · MEDIUM · CONFIRMED · property — Search-term extraction breaks on suffix-named and letter-named streets

- **Wrong:** (a) `normalize_address` abbreviates every token found in the suffix map, so a street named "Court Pl" or "Park Ave" has its name token abbreviated before it is used as the search word (COURT → CT), and `LIKE '<n> %CT%'` no longer matches the county's "COURT". (b) `extract_search_terms` treats `parts[1]` as a prefix directional whenever it is in `DIRECTIONALS`, so "500 E ST SW" yields `("500", "ST")`.
- **Trace:** (b) Washington DC address on a lettered street E, N, S or W → `LIKE '500 %ST%'` matches every 500-numbered street → the 20-row sales cap and 50-row permit cap (NV-19) fill with other streets → the parcel's own rows are crowded out → task `complete` with no records.
- **Sites:** `BE/services/address_normalizer.py:19-28`, `:80-88`, `:91-106`.
- **Refutation tried:** read the `extract_search_terms` tests; neither shape is in the table.
- **Fix:** take the search word from the un-abbreviated street name, and skip a directional only when the next token is not a street suffix.

### NV-18 · MEDIUM · CONFIRMED · property — DC sales keyed on the lot id only

- **Wrong:** the DC adapter sets `source_record_id` to the SSL (the lot identifier). The layer carries only the last sale. The upsert is `ON CONFLICT … DO NOTHING`.
- **Trace:** property sells again → the next fetch returns the new price and date under the same SSL → conflict → the old sale stays stored forever. NYC keys on block-lot-date and does not have this problem.
- **Sites:** `BE/services/county_adapters.py:536`; `BE/services/property_events.py:74`.
- **Refutation tried:** checked the unique key (`parcel_id, source, source_record_id`) and looked for an update path (none).
- **Fix:** include the sale date in the DC `source_record_id`.

### NV-19 · MEDIUM · CONFIRMED · property — Row caps apply before the address filter

- **Wrong:** every adapter caps the upstream result (20 to 200 rows) on a deliberately loose `LIKE`, then filters by address in Python. When the cap is hit the code logs it and continues; the task ends `complete`.
- **Trace:** common number-and-name pair (or the over-broad patterns in NV-04 and NV-17) → cap reached with other addresses' rows → the parcel's own rows are not in the page → shown as "no records" with a clean status.
- **Sites:** `BE/services/county_adapters.py:266` (100), `:409` (100), `:506` (20), `:559` (50), `:673` (100), `:790` (200), `:851` (100).
- **Refutation tried:** looked for pagination past the cap (none). Most queries order newest-first (`:265`, `:408`, `:558`, `:789`, `:850`), so a hit cap drops the oldest rows; looked for a `partial` status on truncation (none).
- **Fix:** mark the task `partial` when any query returns exactly its cap.

### NV-20 · MEDIUM · CONFIRMED · property — Appreciation computed across all matched lots and units

- **Wrong:** the summary takes the first and last sale by date among all stored sales for the parcel and reports the change as the property's appreciation. A condominium building or a multi-lot match stores sales of different units.
- **Trace:** building address → sales of unit 2A in 2005 and the penthouse in 2021 are both stored → "appreciated N%" compares two different properties.
- **Sites:** `BE/services/property_events.py:195-210`.
- **Refutation tried:** looked for grouping by `source_record_id` or lot before the comparison (none).
- **Fix:** compute appreciation only within one lot or unit identifier.

### NV-21 · MEDIUM · CONFIRMED · property — DC permits: fees stored as valuation; year layers end at 2026

- **Wrong:** (a) the DC adapter writes `FEES_PAID` into `permit_valuation`, and the UI labels that field "Valuation". (b) `PERMIT_LAYERS` is a literal list of seven layers for 2020–2026.
- **Trace:** (a) a $200 permit fee is displayed as the project's valuation (`FE/components/EventDetail.tsx:86-92`). (b) From 2027-01-01, three weeks after this sweep, new DC permits are in a layer the adapter never queries; the task still reports `complete`.
- **Sites:** `BE/services/county_adapters.py:584-594`, `:466-474`; `backend/tests/test_county_adapters.py:92` asserts `len(PERMIT_LAYERS) == 7`.
- **Refutation tried:** looked for a separate fee field in the schema (none) and for dynamic layer discovery (none).
- **Fix:** leave `permit_valuation` empty for DC and read the year layers from the service's layer list.

### NV-22 · MEDIUM · SUSPECTED · census — Parent-county recode shown as a tract boundary change

- **Wrong:** `find_tract_runs` splits the series wherever the full 11-character tract FIPS changes. A change of the parent county code alone (Connecticut's county-equivalents were recoded between the ACS 2021 and ACS 2023 vintages, which the code maps to different geocoder vintages) is indistinguishable from a redrawn tract.
- **Trace (to be settled):** Connecticut parcel → ACS 2021 stored under `09009…`, ACS 2023 under `09170…` → two runs → `_comparable_span` picks 2009–2021 → subtitle "…before the 2023 tract boundary change", and 2023 is excluded from every delta, though no boundary changed.
- **Sites:** `BE/services/demographics.py:213-219`, `:241-246`; `BE/services/census.py:186-195`; stored at `BE/tasks/timeline.py:1149`, `:1227`.
- **Refutation tried:** looked for a mapping between old and new parent codes (none). The split logic is confirmed by reading; the upstream codes are not checkable here.
- **Settling check:** call the Census geocoder for one Connecticut point at `ACS2021_Current` and `ACS2023_Current` and compare the tract GEOIDs.
- **Fix:** compare runs on state plus tract code when the parent change is a documented recode.

### NV-23 · MEDIUM · CONFIRMED · geocode — Outage reported as a spelling error; picked suggestion is not the address sent

- **Wrong:** (a) when the request carries coordinates that autocomplete did not serve, the reverse-geocode fallback converts `GeocoderUnavailableError` into `AddressNotFoundError`. (b) Picking a suggestion sends the typed fragment, not the suggestion, whenever the typed text starts with digits.
- **Trace:** (a) Census outage → user clicks an example chip (hard-coded coordinates, never "served") → 422 "Could not match this address. Please check the spelling" in place of the 502 outage message. (b) type "123 Main St, Springfield", pick "123 Main Street, Springfield, Missouri 65806" → the API geocodes the fragment first and stores it as the parcel `address`; the chosen city and state are discarded unless the fragment fails.
- **Sites:** `BE/api/v1/geocode.py:214-226`, `:248-253`; `FE/components/SearchBar.tsx:21-38`, `:69-76`; `BE/services/geocoder.py:84-85`; `BE/schemas/geocode.py:13-16` (`min_length=5` is checked before the strip at `:35-38`).
- **Refutation tried:** checked whether chip coordinates are ever recorded as served (only autocomplete responses are). Whether Census resolves a state-less fragment to a different city is not checkable statically.
- **Fix:** re-raise `GeocoderUnavailableError` unchanged in the fallback and send the suggestion's display name when it has a house number.

### NV-24 · MEDIUM · CONFIRMED · geocode — Server geocode budget exceeds the browser timeout

- **Wrong:** the Census call allows 3 attempts × 20 s plus sleeps (about 62 s), and the reverse fallback can add the same again. The browser aborts every API call at 30 s.
- **Trace:** slow Census day, success on attempt 2 at 25–41 s → browser shows "Request timed out" → the handler has no disconnect handling, so it still creates the parcel and dispatches the pipeline → the user retries and waits again.
- **Sites:** `BE/services/geocoder.py:33`, `:215-232`; `BE/config.py:60`; `FE/api/client.ts:3`.
- **Refutation tried:** looked for a per-call timeout override on the geocode request in `FE/api/geocode.ts` (none). That the abandoned request completes server-side follows from the handler code but was not run.
- **Fix:** cap the total server geocode budget below the client timeout.

### NV-25 · MEDIUM · CONFIRMED · security — Rate-limit identity comes from client headers

- **Wrong:** the limiter takes `Fly-Client-IP`, then the first `X-Forwarded-For` hop, then the socket peer. Outside Fly nothing strips or overwrites those headers.
- **Trace (confirmed for the compose production path):** `frontend/nginx.conf:19-25` forwards client headers and appends to `X-Forwarded-For`; the API port is also published directly → a client sending a random `Fly-Client-IP` per request gets a fresh bucket every time on `POST /geocode` and `POST /parcels/{id}/timeline` → only the global cap of 30 remains, which one client can hold full, so new searches return 503 for everyone.
- **On Fly: SUSPECTED.** It depends on whether Fly's proxy overwrites a client-sent `Fly-Client-IP`.
- **Sites:** `BE/api/rate_limit.py:35-41`, `:83-86`. Related: Titiler reaches `/imagery/{id}/stac` through the public edge, so all users' Landsat callbacks share one 600-per-minute bucket; and `EXPIRE … NX` needs Redis 7.0 or later, otherwise every fail-closed route returns 503.
- **Refutation tried:** looked for a trusted-proxy setting (none); `backend/tests/test_rate_limit.py:41-56` asserts the first forwarded hop as correct; rate limiting is disabled for the whole test suite (`backend/tests/conftest.py:48`).
- **Fix:** trust forwarded headers only when a setting declares the proxy; otherwise use the socket peer.

### NV-26 · MEDIUM · CONFIRMED · frontend — Demographics and events fetched mid-run and not refetched on completion

**Resolved:** `c0bd418`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. Reproduced first, both traces. The records wait for the run the page follows, the card click keeps history state, and records held from before a run are asked for again when it is delivered (STATUS.md NV-26). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** the demographics and events queries are enabled when the run is delivered **or** when `timelineRequestId == null && snapshots.length > 0`. The second branch is meant for "no run to wait on" but is also true whenever the id is simply not known yet. On completion the page refetches imagery only.
- **Trace (confirmed, deep link):** open `/explore/{id}` in a new tab while a run is in flight → imagery already has snapshots → the trigger response has not arrived, so the id is null → the gate is open → events and demographics are fetched while those tasks are still running → cached with `staleTime` 5 minutes → the run completes → `ExplorePage` refetches imagery only → the mid-run answer (often "No census or property records found") stays until the cache goes stale.
- **Trace (depends on a router premise):** `handleSnapshotSelect` calls `setSearchParams(…, { replace: true })` without `state`. If react-router then drops `location.state`, clicking any thumbnail during a run nulls the request id and opens the same gate.
- **Sites:** `FE/components/Timeline.tsx:131-133`; `FE/components/ParcelInfo.tsx:293-296`; `FE/pages/ExplorePage.tsx:49-56`, `:92-97`, `:136-147`; `FE/hooks/queries.ts:109-129`.
- **Refutation tried:** looked for `invalidateQueries` on the `demographics` and `propertyEvents` keys (none anywhere); looked for another holder of the request id (only `location.state` and local state).
- **Fix:** gate on the trigger response having arrived, and invalidate both query keys when the status becomes delivered.

### NV-27 · MEDIUM · CONFIRMED · frontend — Compare state survives a parcel change

**Resolved:** `c53bf91`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. Reproduced first. A parcel change resets the whole store, compare state included, before anything selects (STATUS.md NV-27). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** the parcel-change effect clears only `selectedSnapshot` and `selectedEvent`. `compareMode` and `compareSnapshots` live in the global store and are cleared only by `reset()`, which is called from the in-app back button and from `ParcelInfo` (not rendered in compare mode).
- **Trace:** on parcel A enter Compare and pick two snapshots → browser Back → search parcel B → `ExplorePage` renders `<CompareView parcel={B}>` with A's two snapshots → B's map shows A's tile layers and A's date labels.
- **Sites:** `FE/pages/ExplorePage.tsx:153-161`; `FE/store.ts:29-53`; `FE/components/CompareView.tsx:30-31`.
- **Refutation tried:** checked `LandingPage`, `FeaturedRedirectPage` and `useGeocodeMutation` for a `reset()` call (none).
- **Fix:** call `reset()` in the parcel-change effect.

### NV-28 · MEDIUM · SUSPECTED · frontend — "Refresh the page to try again" cannot retry

**Resolved:** `e61d3e7`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. The suspicion was right: it reproduced. A run that is already failed when the page first sees it is dropped and a new one asked for (STATUS.md NV-28). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** the failed-run message tells the user to refresh. The failed request id lives in history state; if history state survives a reload (the normal browser behaviour react-router relies on), the reloaded page still has the failed id, and the trigger effect returns early when an id is present.
- **Trace:** first run fails with no snapshots → message shown → reload → same id → `if (timelineRequestId) return;` → status poll returns `failed` again → same message, indefinitely. A new tab does work.
- **Sites:** `FE/components/Timeline.tsx:504-513`; `FE/pages/ExplorePage.tsx:49-56`, `:77`.
- **Settling check:** fail a run locally, reload, and watch whether a `POST /parcels/{id}/timeline` is sent.
- **Fix:** when the navigation-state request is `failed`, fall through to the trigger.

### NV-29 · MEDIUM · CONFIRMED · frontend — Reset effect wipes the auto-selected snapshot on a cached mount

**Resolved:** `c53bf91`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. Reproduced first. The reset effect is declared above the effects it used to undo (STATUS.md NV-29). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** effects run in declaration order. The auto-select and `?snap=` effects (lines 105–131) run before the "reset on parcel change" effect (153–161), which sets the selection back to null and clears the guards. The outlet is keyed by pathname, so this effect only ever runs at mount.
- **Trace:** mount `ExplorePage` with imagery already in the query cache (A → B → browser Back within 5 minutes, or the same featured card twice) → snapshots exist on first render → auto-select picks one → reset nulls it → auto-select's dependencies do not change, so nothing is re-selected → bare basemap, `?snap=` ignored. The reset also clears `triggeredForRef`, so a second `POST /parcels/{id}/timeline` is sent.
- **Sites:** `FE/pages/ExplorePage.tsx:74-90`, `:105-131`, `:153-161`.
- **Refutation tried:** cold loads are unaffected because snapshots arrive after mount; StrictMode double invocation ends in the same state.
- **Fix:** move the reset effect above the selection effects.

### NV-30 · MEDIUM · CONFIRMED · frontend — Polling has no terminal state

- **Wrong:** (a) after 45 minutes the status poll stops silently; the last status stays `processing`, so `timelineActive` stays true and the imagery list is refetched every 3 seconds for as long as the tab is open. (b) A status endpoint error is never rendered; with no snapshots the skeleton and "Searching for historical imagery…" show forever. (c) The imagery poll stops on its first failed refetch for the rest of the run.
- **Trace:** (a) request stranded server-side (NV-13) → client gives up at 45 minutes measured from `created_at` → 3-second polling of the unthrottled list endpoint (NV-06) continues, spinners never end.
- **Sites:** `FE/hooks/queries.ts:81-82`, `:92-105`; `FE/pages/ExplorePage.tsx:61-65`.
- **Refutation tried:** looked for any render path using `timelineRequestQuery.isError` or the give-up condition (only inside `timelineActive`).
- **Fix:** derive a "gave up or status unavailable" state, render it, and make it end `timelineActive`.

### NV-31 · MEDIUM · CONFIRMED · frontend — Failed and not-yet-asked fetches rendered as "no data"

**Resolved:** `fa44e86` and `279eeb2`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. All four sites reproduced first, and two more of the same shape were found (a count of a list that never answered). The retries the fix adds are bounded; the page cannot read `Retry-After` in production (STATUS.md NV-31, ES-1). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** `isEmpty` is `!isProcessing && !isFailed && snapshots.length === 0`, with `snapshots` defaulting to `[]` on error. Similar defaults exist in three other places.
- **Sites and effects:**
  1. `FE/components/Timeline.tsx:340`, `:496-502` — imagery GET fails → "No historical imagery found for this location. This can happen for very rural areas…".
  2. `FE/pages/ExplorePage.tsx:78`, `:99` — trigger POST refused (429 or 503) → same text, and `triggeredForRef` blocks any retry for the life of the page.
  3. `FE/pages/ExplorePage.tsx:166-170` — every parcel-query error, including network failures and 5xx, is titled "Parcel not found".
  4. `FE/components/DemographicsPanel.tsx:58-126` — "No census or property records found" shows while the queries are still disabled (not yet asked) and when the events query failed; only the demographics `isLoading` gates the skeleton.
- **Refutation tried:** looked for `isError` checks feeding these branches (none).
- **Fix:** make each empty state require a successful, enabled query.

### NV-32 · MEDIUM · CONFIRMED · frontend — Arrow keys captured document-wide

**Resolved:** `2bf4826`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. Reproduced first. Inputs, textareas and editable text keep their arrow keys; the map-focused case in the trace below is not changed (STATUS.md NV-32, ES-6). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** the timeline registers `keydown` on `document` and calls `preventDefault()` for ArrowLeft and ArrowRight without checking `e.target`.
- **Trace:** on the Explore page, type in "Search another address…" and press ← → the caret does not move; the selected snapshot, the map layer and `?snap=` change. With the map focused, MapLibre's keyboard pan and the snapshot change both run.
- **Sites:** `FE/components/Timeline.tsx:199-223`.
- **Refutation tried:** no `stopPropagation` in `SearchInput`, no target filter in the handler.
- **Fix:** return early when the event target is an input, textarea or contenteditable element.

### NV-33 · MEDIUM · CONFIRMED · frontend — `partial` property task shown as a clean result

**Resolved:** `fd1de6f`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. Reproduced first. A partial task is listed with the worker's message (STATUS.md M11). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** the worker marks the property task `partial` with a message when some county queries failed. `ParcelInfo` surfaces only `failed` and `skipped` tasks.
- **Trace:** permits query fails, sales query succeeds → task `partial` → the page lists sales and no permits with no notice that the permit lookup failed.
- **Sites:** `FE/components/ParcelInfo.tsx:20`, `:140-142`; backend message at `BE/tasks/timeline.py:1476-1487`.
- **Refutation tried:** looked for `partial` handling in `Timeline.tsx` and `DemographicsPanel.tsx` (none).
- **Fix:** include `partial` tasks in the notice list with their `error_message`.

### NV-34 · MEDIUM · CONFIRMED · frontend — Mobile chart hides the axis its second line uses

**Resolved:** `8113022`, 2026-12-26 — committed on branch `batch-8-explore-states`, **not merged, not pushed, not deployed**. Reproduced first. The right-hand axis is drawn at every width; the indexed single axis was not taken (STATUS.md NV-34). *Later (2026-12-27): merged and deployed as `6a0e9b4`.*

- **Wrong:** the income and home-value chart plots home value on a right-hand axis and sets `hide={compact}` on that axis.
- **Trace:** phone viewport → two lines, one visible axis in income dollars → the home-value line is read against the wrong scale.
- **Sites:** `FE/components/demographics/IncomeValueChart.tsx:70-79`.
- **Refutation tried:** looked for a compact-mode legend or tooltip that states the scale (tooltip only, on tap).
- **Fix:** keep the right axis in compact mode or switch to an indexed single axis.

### NV-35 · MEDIUM · CONFIRMED · contract — Contract test asserts a count; CI never type-checks

- **Wrong:** `types.contract.test.ts` asserts only that the fixture list has 24 entries. The type conformance it is named for is a compile-time property, and CI runs `npm ci && npm test` only; no `tsc` step runs anywhere in the workflow.
- **Trace:** backend renames or re-types a response field → fixtures and `types/index.ts` go stale → Vitest strips types and passes → the drift reaches users. The fixtures also contain no `coverage`, `partial` or sales shapes.
- **Sites:** `FE/test/types.contract.test.ts:110-141`; `.github/workflows/deploy.yml:219-223`.
- **Refutation tried:** field-by-field comparison of `FE/types/index.ts` against the Pydantic schemas found no drift at this SHA; the Cloudflare Pages build may run `tsc`, which is outside the tree.
- **Fix:** add `tsc --noEmit` to the frontend CI job.

### NV-36 · MEDIUM · CONFIRMED · CI/CD — Config-only change is silently not deployed

**Resolved:** `d6657b0`, 2026-12-25 — committed, **not pushed**. `test` runs on the `api` and `worker` filters and the `backend` filter is gone; neither fix sketched below was used. Not yet seen in a real run (STATUS.md NV-36).

*Later (2026-12-25):* pushed and deployed. Run #162 (`51866804756`) changed only `fly.toml` and `fly.worker.toml`, ran `test`, and deployed the API and the worker.

- **Wrong:** `deploy-api` and `deploy-worker` declare `needs: [changes, test]` with a plain `if:`. The `test` job runs only when the `backend` filter matches. The `api` and `worker` filters include `fly.toml` and `fly.worker.toml`; `backend` does not. Under GitHub's documented rule, a job that needs a skipped job is itself skipped unless its condition uses a status function.
- **Trace:** push that changes only `fly.toml` (memory, concurrency, env) → `api=true`, `backend=false` → `test` skipped → `deploy-api` skipped → the run is green and production keeps the old configuration.
- **Sites:** `.github/workflows/deploy.yml:115-128` (filters), `:225-227`, `:271-273`.
- **Refutation tried:** looked for `always()` or `!cancelled()` in the deploy conditions (absent). Confirmed from documented `needs` semantics; no run could be observed here.
- **Fix:** add `fly.toml` and `fly.worker.toml` to the `backend` filter, or use `if: !cancelled() && needs.test.result != 'failure' && …`.

### NV-37 · MEDIUM · CONFIRMED · CI/CD — Diff base is the API's deployed SHA only

**Resolved:** `de8dab8` (the diff base) and `1de7041` (`--require-sha`), 2026-12-25 — committed, **not pushed, not deployed**. The base is the head of the previous run if it was a green push, and everything deploys otherwise. `--require-sha` reads the worker image the script runs in. What neither covers: STATUS.md DG-1 and DG-6.

*Later (2026-12-25):* pushed and deployed, runs #161 (`51866354998`) and #162 (`51866804756`). Both took their base from the previous run. The failed-deploy path has run only in tests.

- **Wrong:** change detection diffs against the SHA reported by the API's `/health`. Worker and Titiler have no equivalent.
- **Trace:** push touches `backend/**` → API deploy succeeds, worker deploy fails → next push diffs against the API's new SHA → no backend paths changed → worker is not redeployed and runs old code indefinitely. The operator scripts' `--require-sha` gate reads the same API endpoint, so it also passes while the worker is stale.
- **Sites:** `.github/workflows/deploy.yml:52-85`; `scripts/requeue_parcels.py:154-162`, `:213-220`; `BE/services/deploy.py:48-67`.
- **Refutation tried:** looked for a worker SHA check after `deploy-worker` (none; only the API job confirms its SHA at `:257-266`).
- **Fix:** fail the run when any deploy job fails and re-run all deploy jobs when the previous run for the branch was not fully green.

### NV-38 · MEDIUM · CONFIRMED · CI/CD / schema — Migration ordering and rollback

- **Wrong:** (a) migrations run only when the API container boots (`alembic upgrade head` in `entrypoint.sh`, skipped for Celery). `deploy-api` and `deploy-worker` run in parallel, and the workflow has no `concurrency:` group. (b) An image older than the database head fails at boot.
- **Trace:** (a) a push with a new column → the worker image can start first → worker code writes or reads a column that does not exist yet → task failures until the API boots. Two quick pushes can also deploy out of order. (b) Rolling the API back one image after a migration → `alembic upgrade head` cannot locate the newer revision → `set -e` exits → crash loop. Downgrades are not a way out: 0008, 0014, 0016 and 0017 re-create narrower CHECK constraints, which fail while rows with the newer values exist (`usgs_topo`, `partial`, `enriched`, `selection`), and 0019's downgrade recreates the dropped table empty.
- **Sites:** `backend/entrypoint.sh:2-9`; `.github/workflows/deploy.yml` (no `concurrency`; job graph at `:225-314`); `backend/alembic/versions/0008`, `0014`, `0016`, `0017`, `0019`.
- **Refutation tried:** concurrent API boots are safe (advisory lock in `backend/alembic/env.py:179-188`); the revision chain is linear.
- **Fix:** make `deploy-worker` depend on `deploy-api` and add a workflow `concurrency` group.

**Resolved (overlapping runs only):** `6b99e55`, 2026-12-25 — committed, **not pushed**. The overlap happened that day and stopped the production worker for 32 minutes (STATUS.md OD-1). The rest of this finding stays accepted under M10. *Later, same day: pushed at `d80822c`, in effect.*

### NV-39 · MEDIUM · CONFIRMED · deploy config — `docker-compose.prod.yml` is invalid and over-exposed

- **Wrong:** the override mounts a named volume `featured_previews` that no file declares (the base declares only `postgres_data`), so Compose rejects the merged file and `make prod` fails. The override's `volumes: []` and missing `ports` do not remove the base file's bind mounts and published ports, because Compose merges lists.
- **Trace:** if the volume is declared to repair it → Postgres 5432 (default `plotline:plotline`), Redis 6379 (no auth), API 8000 and Titiler 8001 are published on the host → Redis is the Celery broker with a JSON serializer and the rate-limit store, so anyone who reaches the port can enqueue tasks and reset limits.
- **Sites:** `docker-compose.prod.yml:13-14`; `docker-compose.yml` service `ports` and `volumes`; `Makefile` `prod` target.
- **SUSPECTED, same file:** the Titiler service uses the same pinned image as Fly but binds and health-checks port 80 with no `PORT`, while `fly.titiler.toml:26-29` says that image runs as uid 65532 and cannot bind port 80; it also omits `TITILER_API_DISABLE_MOSAIC` (`fly.titiler.toml:22`). `backend/tests/test_titiler_config.py:97-102` checks only image, `GDAL_SKIP` and the Zarr flag.
- **Refutation tried:** confirmed from documented Compose merge rules; `docker compose config` could not be run.
- **Fix:** declare the volume and use `!reset` (or a standalone production file) for `ports` and `volumes`.

### NV-40 · MEDIUM · CONFIRMED · scripts — `backfill_census_housing.py` rewrites history and miscounts

- **Wrong:** (a) it calls `_fetch_census` without coordinates, so the per-vintage tract lookup is skipped and the stored tract is reused for every year. (b) It reuses the parcel's existing request, so the run rewrites that request's task row and ledger in place. (c) When no request exists it inserts a `queued` request that is never dispatched. (d) `_fetch_census` swallows its errors, so the script counts the parcel as healed and exits 0.
- **Trace:** operator runs the backfill → for tracts that changed between vintages, values are fetched for the wrong tract and overwrite correct rows → the undispatched `queued` rows count against the admission cap (NV-13) until a worker boot → the summary reports success.
- **Sites:** `scripts/backfill_census_housing.py:57-68`, `:74-82`, `:145-152`; `BE/tasks/timeline.py:993-1001`, `:1009-1031`.
- **Refutation tried:** read `_fetch_census` for a raise path on total failure (it sets the task `failed` and returns 0).
- **Fix:** pass the parcel's coordinates, create a dedicated request with terminal status, and read the task status to decide the count.

### NV-41 · MEDIUM · CONFIRMED · scripts — `requeue_parcels.py --from-ledger` can select the whole fleet

- **Wrong:** the filter is built as `wanted = set(ids) or None`, and `None` means "no filter".
- **Trace:** operator passes a ledger file whose ids are all unknown or filtered out → empty set → `None` → every parcel is requeued.
- **Sites:** `scripts/requeue_parcels.py:269`, `:417-432`.
- **Refutation tried:** looked for an "empty selection" abort before the loop (none); the admission cap slows the run but does not stop it.
- **Fix:** exit non-zero when `--from-ledger` yields an empty set.

### NV-42 · MEDIUM · CONFIRMED · scripts — `requeue_empty_property.py` never converges

- **Wrong:** it selects parcels whose property task found nothing, with no filter on whether the new query path already ran (`queries_run IS NULL`). A parcel that truly has no records is selected again on every run.
- **Trace:** each run requeues the same set → each requeue is a pipeline run and county API calls → the "remaining" number never reaches zero.
- **Sites:** `scripts/requeue_empty_property.py:86-98`, `:166-168`. No test covers this script.
- **Refutation tried:** looked for a since-timestamp or SHA filter like the one in `revalidate_landsat.py` (none).
- **Fix:** select only tasks with `queries_run IS NULL`.

### NV-43 · MEDIUM · CONFIRMED · scripts — `revalidate_landsat.py` reports an incomplete sweep as complete

- **Wrong:** (a) only an admission refusal sets a non-zero exit. A broker outage marks each request `failed`, prints "skipped … broker unavailable", continues through the fleet and exits 0. (b) The resume filter counts a `partial` request as swept, including one whose Landsat task is the part that failed. (c) A kill-switch refusal is reported as "the wait budget ran out".
- **Trace:** sweep during a Redis outage → exit 0 and "Done — queued 0" → the operator records the sweep as done. Sweep during a Planetary Computer outage → `partial` → resume skips those parcels → Landsat is never revalidated for them.
- **Sites:** `scripts/revalidate_landsat.py:107-114`, `:246-283`. The script also executes by default; `--dry-run` is opt-in (`:166-172`), the opposite of its sibling scripts.
- **Refutation tried:** `backend/tests/test_revalidate_landsat.py:183` stubs dispatch to always succeed; no test covers `partial`.
- **Fix:** exit non-zero when any parcel was skipped for a dispatch failure, and require the Landsat task to be `complete` in the resume filter.

### NV-44 · MEDIUM · CONFIRMED · tests — Schema and locking behaviour tested on a hand-written SQLite mirror

- **Wrong:** the test database is SQLite built from DDL written by hand in `conftest.py`, not from the migrations or the ORM metadata. It never enables `PRAGMA foreign_keys`, has looser nullability and cascades than production, and lacks `featured_locations`. `with_for_update` and `skip_locked` compile to nothing there.
- **Effect:** the schema tests assert the mirror, so a migration that drops a constraint passes. Foreign-key and cascade behaviour (for example the `DELETE FROM scenes` in `scripts/enrich_synthesized_scenes.py:460`, or the parcel delete cascade in `remove_unverified_reverse_parcels.py`), row locking in the janitor and status updates (`BE/services/imagery.py:531`, `:877`; `BE/tasks/timeline.py:1528`), the admission race (NV-45) and the PostGIS dedup query (NV-03) are executed by no test.
- **Sites:** `backend/tests/conftest.py:54-70`, `:89-302`; `backend/tests/test_scenes_schema.py:74-119`. There is no test comparing ORM metadata with the migrated schema.
- **Refutation tried:** `test_migrations_postgres.py` does run real migrations in CI (`deploy.yml:185` sets `TEST_POSTGRES_URL`), but it covers migration mechanics, not these behaviours.
- **Fix:** run the schema, cascade and locking tests against the migrated Postgres database CI already provides.

### NV-45 · LOW · CONFIRMED · concurrency — Admission cap and parcel dedup are check-then-act

- **Wrong:** `ensure_admission` counts in-flight rows and the caller inserts in a later statement with no lock, so N concurrent creators at depth cap−1 all pass. The parcel dedup advisory lock is keyed on the exact point to six decimals, so two different points within the 50 m radius do not contend and can both insert.
- **Trace:** concurrent `POST /geocode` calls for distinct new addresses → each reads depth 29 → each inserts → the cap is exceeded by up to the number of concurrent handlers. Bounded overshoot, not unbounded.
- **Sites:** `BE/services/admission.py:44-51`, `:85-99`; `BE/services/imagery.py:263-273`; `BE/services/parcels.py:41-42`, `:139`.
- **Refutation tried:** the only constraint is the per-parcel in-flight unique index, which does not bound the global count; all admission tests use one SQLite connection.
- **Fix:** take one constant `pg_advisory_xact_lock` at the top of `ensure_admission`.

### NV-46 · LOW · CONFIRMED · pipeline — Ledger and status bookkeeping errors

- **Sites and effects:**
  1. `BE/tasks/timeline.py:655-672` vs `:765-778` — a `suppressed`/`no_cog_url` row is written directly, then the end-of-loop sweep (which checks only the staged ledger and `persisted`) overwrites it with `indeterminate`. Policy changes from `NEVER` to `RETRY_ONCE`: one pointless backfill per affected group and a wrong stored reason.
  2. `BE/tasks/timeline.py:1262-1278` — the census task is `failed` only when all nine requests fail; with one to eight failed it is `complete`, and the page shows gaps with a clean status. Recovery relies on the per-year `failed` ledger rows.
  3. `BE/services/imagery.py:445-450` — re-queuing a task row resets status, counts and timestamps but not the query-accounting and `coverage` columns, so a re-run starts with the previous run's values.
- **Refutation tried:** `YearOutcomeLog.__contains__` checks staged entries only; no test drives the `no_cog_url` path.
- **Fix:** stage the suppressed outcome through the ledger object so the sweep skips it; mark the census task `partial` when any year failed; clear the remaining columns in the reset.

### NV-47 · LOW · CONFIRMED · failure handling — Narrow exception and retry tuples

- **Wrong:** several `except` tuples name specific httpx classes, so nearby failures escape as unhandled exceptions or skip the retry.
- **Sites:**
  1. `BE/services/stac.py:275-279` — signing retries `ConnectError`, `ReadTimeout`, `RemoteProtocolError`; not `ConnectTimeout` or `ReadError`.
  2. `BE/services/census.py:33` and `BE/services/geocoder.py:40` — retry `ReadTimeout` and `ConnectError` only.
  3. `BE/services/stac.py:555` — `resp.json()["token"]` raises `ValueError` or `KeyError` on a 200 with an unexpected body; callers at `BE/api/v1/imagery.py:492`, `:555` catch httpx, Redis and `OSError` only, so a Landsat tile returns 500 where the function documents a fallback.
  4. `BE/api/v1/imagery.py:801-803` — `resp.json()` on the STAC item is inside an `except` for httpx errors only.
  5. `BE/api/v1/geocode.py:59`, `:87-94` — an unexpected Photon payload or a corrupt cache entry returns 500 from autocomplete.
  6. `BE/services/geocoder.py:233-236` — every Census HTTP status, including 4xx, becomes "geocoder unavailable" (502).
- **Refutation tried:** `backend/tests/test_imagery.py:1079-1116` parametrises only `RequestError`, `RedisError` and `OSError`.
- **Fix:** catch `httpx.TransportError` for retries and add `ValueError`/`KeyError` to the parse sites.

### NV-48 · LOW · CONFIRMED · security — Upstream-URL allowlist is host-only and skipped on two paths

- **Wrong:** `is_allowed_upstream_url` compares the host only (not scheme or port). The `/stac` endpoint signs and returns the item's band `href`s to Titiler without an allowlist check. `list_imagery` signs whatever `cog_url` is stored. The asset `HEAD` follows redirects.
- **Trace:** exploitation needs a hostile or compromised upstream item (or a poisoned `stac:{id}` Redis entry, reachable in the compose setup of NV-39) → Titiler is handed an arbitrary URL to fetch. No path from an anonymous request to this was found.
- **Sites:** `BE/services/stac.py:314-316`, `:1283`; `BE/api/v1/imagery.py:792-797` (guard on the item URL only), `:823-829` (bands). `backend/tests/test_imagery.py:831-842` tests the predicate, not the endpoint; `:1219,1242` pins the list signing a non-allowlisted host.
- **Fix:** apply the allowlist to band hrefs and stored URLs, and require `https`.

### NV-49 · LOW · CONFIRMED · imagery — NAIP mosaic coverage over-counted; production selector untested

- **Wrong:** the greedy mosaic loop sums each selected tile's intersection with the viewport, so overlap between tiles is counted twice and the loop can stop below the real coverage target. The Landsat fallback sort orders by cloud cover only and ignores the Landsat 7 demotion the primary selector applies.
- **Trace:** two NAIP tiles overlapping inside the viewport → summed coverage ≥ target → loop stops → a strip of the viewport has no imagery for that year.
- **Sites:** `BE/services/stac.py:1018-1037`, `:1071-1090`, `:1358-1364`. Production calls the selector with a viewport (`BE/tasks/timeline.py:560-562`); both tests call it without one (`backend/tests/test_stac.py:74-101`).
- **Fix:** track covered area as a union, and add viewport-mode tests.

### NV-50 · LOW · CONFIRMED · security — Log redaction misses four secret shapes

- **Wrong:** the two regexes in `redact` do not match (a) `redis://:password@host` (the pattern requires a non-empty username), (b) a password containing `/` or `@`, (c) a percent-encoded nested signature such as `url=…%3Fsig%3D…`, which is the shape of a Titiler request URL in an `httpx.HTTPStatusError`, (d) dict reprs such as `{'key': '…'}`. `redact_value` passes non-string objects through.
- **Trace:** a Titiler error is logged with its request URL → the nested SAS token is written to logs. The Titiler `access_token` parameter itself is masked. Stored `error_message` values pass through the same function (`BE/services/imagery.py:514`, `:548`) and are served by `GET /timeline-requests/{id}`.
- **Sites:** `BE/redact.py:43-48`, `:59-67`; `backend/tests/test_redact.py:22-38` covers only the shapes the patterns were written for.
- **Refutation tried:** the SAS tokens are short-lived read tokens for public data, which is why this is LOW. Whether uvicorn's own loggers go through the redaction processor was not settled.
- **Fix:** URL-decode before matching and allow an empty username.

### NV-51 · LOW · CONFIRMED · schema — ORM metadata lacks constraints that exist only in migrations

- **Wrong:** these objects are created with raw SQL in migrations and are absent from `models/parcels.py`: `uq_timeline_requests_parcel_inflight` (0010:66-70), `uq_property_events_null_source_record` (0009:48-52), `idx_timeline_requests_parcel_full_scope` (0012:130-134), `idx_parcels_point_geog` (0010:82-84), `ck_scenes_footprint_valid` (0018).
- **Effect:** an `alembic revision --autogenerate` would propose dropping them, including the index that enforces one in-flight request per parcel. Latent until someone autogenerates.
- **SUSPECTED, same area:** `idx_parcels_point_geog` is on `(point::geography)` while the dedup query casts to `geography(POINT,4326)` (`BE/services/parcels.py:58-75`); if the planner does not treat the expressions as equal, dedup is a sequential scan. Settle with `EXPLAIN` on the dedup query.
- **Refutation tried:** grep for each name across `backend/app` (only a comment mention of the first).
- **Fix:** declare the indexes and the check constraint in `__table_args__`.

### NV-52 · LOW · CONFIRMED · tests — Tests that cannot fail for the reason they name

- **Sites:**
  1. `backend/tests/test_scene_writes.py:575-608` — passes the same item as both the selection and the suppressed id, so no delete happens before the injected failure; the rollback it names is never exercised.
  2. `backend/tests/test_timeline.py:1940-1968` — docstring says a parcel with no county runs no property task; the test asserts the property fetch **is** awaited. Its mock harness (`:1878-1890`) hands the request mock back as the parcel, so the guard at `BE/tasks/timeline.py:1567-1574` is untested.
  3. `backend/tests/test_timeline.py:120-147` — the soft-time-limit test patches `asyncio.run` to raise, bypassing the path in NV-61.
  4. `backend/tests/test_no_imagery_snapshots_references.py:69` — scans `*.py` only and misses `scripts/featured_naip_copy_2026-08-13.sql:31` (NV-56). `backend/tests/test_pooler_safe_reads.py:88` uses a non-recursive glob, so `scripts/shared/*` is never scanned.
  5. `backend/tests/test_imagery.py:1557-1576` — the scoped request it creates is inert; the result is the same without it.
  6. `backend/tests/test_stac.py:1700`, `:1769`, `:1797`, `:1819`, `:1846` — token expiry literals of `2026-08-12` are now in the past, so the cache-write branch is silently skipped.
  7. `backend/tests/test_geocode.py:75`, `:200`, `:243` — `mock_task.delay` is created and never asserted, so "a new parcel dispatches the pipeline" is unchecked.
  8. `backend/tests/test_census.py:535-537` skips when `README.md` is absent; every test in `test_workflow_pins.py` and `test_titiler_config.py` is `skipif` the file is missing, which is always the case in the compose test container.
  9. `FE/components/demographics/HousingChart.test.tsx:63-73` — `it.fails` pins a known defect (decennial years missing from the housing chart) as expected.
- **Refutation tried:** an AST scan of all 669 backend tests (`_scratch/lead/test_scan.py`) found no duplicate test names and no constant-true asserts; the nine tests with no `assert` statement were inspected (three by the lead, six by readers) and are "does not raise" or `pytest.fail` guard tests.
- **Fix:** correct each assertion to match its docstring and fail, not skip, under `CI`.

### NV-53 · LOW · CONFIRMED · supply chain — Unpinned build inputs; remote value interpolated into a deploy script

- **Unpinned inputs:** `backend/Dockerfile:1` (`python:3.12-slim` tag), `:11` (`COPY --from=ghcr.io/astral-sh/uv:0.11`); `frontend/Dockerfile:1`, `:6-7` (optional lockfile, `npm install`); `frontend/Dockerfile.prod:2`, `:10` (`nginx:alpine`, no version); `docker-compose.yml:3`, `:19`; `.github/workflows/deploy.yml:162` (CI service image by tag), `:179` (`uv` `0.11.x`), `:216` (Node `20`); `Dockerfile.fly:16-21` (unpinned `apt-get install`). `backend/pyproject.toml` declares `>=` ranges only; the lockfile is what pins them.
- **Update coverage:** `.github/dependabot.yml` tracks only `docker` at `/`. The SHA-pinned actions, both lockfiles and the Titiler digest in `fly.titiler.toml` get no update PRs.
- **Interpolation:** the diff base comes from the production `/health` response and is expanded with `${{ steps.base.outputs.sha }}` inside later `run:` scripts (`deploy.yml:92-97`, `:111`, `:137`). It is validated only by `git cat-file -e "${deployed}^{commit}"`, which accepts any revision expression, not just a 40-hex SHA. Exploitation requires control of the production API's response, so this is latent.
- **Other hygiene:** `Dockerfile.fly` runs as root; tests and dev extras ship in the image; no `frontend/.dockerignore`; `filterwarnings = ignore::DeprecationWarning` in `pyproject.toml`.
- **Refutation tried:** `uv.lock` (75 packages, all PyPI, 1,022 hashed artifacts) and `package-lock.json` (468 packages, all `registry.npmjs.org` with integrity; install scripts only `esbuild` and `fsevents`) were scanned and are clean. Actions are SHA-pinned and `flyctl` is checksum-verified. `backend/tests/test_workflow_pins.py` covers only those and `Dockerfile.fly` `FROM` lines.
- **Fix:** pin the remaining images by digest, add `github-actions`, `uv` and `npm` to Dependabot, and pass the base SHA through `env:` after matching `^[0-9a-f]{40}$`.

### NV-54 · LOW · CONFIRMED · frontend build — MapLibre CSS version mismatch from a CDN

- **Wrong:** `index.html` loads `maplibre-gl@4.3.2` CSS from unpkg with no `integrity` attribute; the lockfile resolves MapLibre JS 5.24.1 and no source file imports the package's CSS.
- **Trace:** every page load fetches a third-party stylesheet that can change the page's appearance; controls and attribution are styled by rules written for a different major version.
- **Sites:** `frontend/index.html:38-41`; `frontend/package-lock.json` (`maplibre-gl` 5.24.1).
- **Fix:** `import "maplibre-gl/dist/maplibre-gl.css"` in `main.tsx` and delete the `<link>`.

### NV-55 · LOW · CONFIRMED · security — Public API docs; no security headers on the production frontend path

- **Wrong:** `/docs` and `/redoc` are enabled unconditionally (`BE/main.py:47-48`). Security headers exist only in `frontend/nginx.conf`, which production (Cloudflare Pages) does not use; there is no `_headers` file under `frontend/public`. Within `nginx.conf`, location-level `add_header` directives replace the server-level ones for those locations.
- **Not assessable:** `CORS_ORIGINS` is not set in `fly.toml`; the default is localhost, so production must set it as a Fly secret.
- **Fix:** disable the docs routes when `environment == "production"` and add a `_headers` file.

### NV-56 · LOW · CONFIRMED · scripts — Exit codes, dry-run behaviour and a stale SQL file

- **Sites and effects:**
  1. `scripts/enrich_synthesized_scenes.py:682-683` — `run()`'s result is discarded and the script always exits 0, even with error rows.
  2. `scripts/featured_naip_copy_2026-08-13.sql:31` — the verification step joins `imagery_snapshots`, which migration 0019 dropped; the step that is supposed to gate the update can no longer run.
  3. `scripts/seed_featured.py:134-137`, `:146-156` — a failed geocode is skipped and the script still exits 0; `partial` is not treated as terminal, so a partial run waits out the full four-minute poll.
  4. `scripts/remove_uncovered_snapshots.py:270-277` — deletes by `parcel_scenes.id` after network verification; a pipeline run in between can repoint that id to a covering scene (NV-07), which is then deleted on stale evidence.
  5. `scripts/enrich_snapshot_scenes.py:686-692` — a dry run never commits or rolls back, holding one transaction open across the whole paced fetch (SUSPECTED effect: the session is reaped and the final invariant check fails).
  6. `scripts/shared/stac_fetch.py:133` — retries `ConnectError`, `ReadTimeout`, `RemoteProtocolError` only.
  7. `scripts/requeue_parcels.py:498-501` — a kill-switch refusal prints the queue-full message; a broker outage produces one failed row per parcel and exit 0.
  8. `scripts/remove_unverified_reverse_parcels.py:72-77` — candidates are selected by `normalized_address = address`, a signature that rows created after the fix can also carry (SUSPECTED); the delete cascades to `parcel_scenes` and `featured_locations`.
- **Fix:** make each script exit non-zero on any error row and re-check state immediately before a delete.

### NV-57 · LOW · CONFIRMED · performance — Blocking calls on the event loop; missing timeouts

- **Wrong:** the async autocomplete handler calls a synchronous Redis client (`BE/api/v1/geocode.py:57`, `:149-156`), and async tile handlers call `db.close()` on the loop (`BE/api/v1/imagery.py:629`, `:673`, `:775`). The Postgres engine sets `pool_pre_ping` but no `connect_timeout` or `pool_timeout` (`BE/db.py`), while the Redis clients have 2-second timeouts.
- **Trace:** slow Redis → every request on that worker stalls for up to the socket timeout per call. Unreachable Postgres → `/health` and every handler block for the driver default.
- **Fix:** use the async Redis client in async handlers and set `connect_timeout` in the engine's `connect_args`.

### NV-58 · LOW · CONFIRMED · frontend — Minor state and display defects

- **Sites and effects:**
  1. `FE/components/CompareView.tsx:102-104` — `setMapError(true)` is never cleared, so one transient tile error leaves the error banner up for the whole compare session.
  2. `FE/api/geocode.ts:33-40` — any non-OK autocomplete response, including 429, returns `[]`; suggestions vanish with no message.
  3. `FE/components/demographics/UnsupportedCountyBanner.tsx:30` — appends "County" to the stored base name, producing "District of Columbia County".
  4. `FE/pages/ExplorePage.tsx:110-112` — a stale or unknown `?snap=` latches the auto-select guard and nothing is selected.
- **Fix:** clear the map error on `idle`, surface 429, and render the county name without a fixed suffix.

### NV-59 · LOW · SUSPECTED · frontend — Abandoned geocode still navigates

- **Wrong:** navigation happens in the hook-level `onSuccess` of `useGeocodeMutation`, and no `AbortSignal` is passed. If TanStack runs hook-level callbacks after the calling component unmounts, a slow geocode the user walked away from pulls them to `/explore/<searched>` seconds later.
- **Sites:** `FE/hooks/queries.ts:138-153`; `FE/pages/LandingPage.tsx:17-22`; `FE/components/FeaturedCards.tsx:154-156`.
- **Settling check:** throttle the network, submit a search, click a featured card, and watch the route.
- **Fix:** navigate from a per-call `mutate(…, { onSuccess })`.

### NV-60 · LOW · CONFIRMED · census — Zero change worded as a decline

- **Wrong:** `direction = "grew" if pct > 0 else "declined"` and `"rose" if pct > 0 else "fell"`.
- **Trace:** a tract whose rounded change is 0 → "Population declined 0% since 2009" and "Median home value fell 0%".
- **Sites:** `BE/services/demographics.py:271`, `:286`.
- **Fix:** add a third branch for `pct == 0`.

### NV-61 · LOW · SUSPECTED · pipeline — Time-limit and redelivery behaviours that depend on Celery internals

- **Candidates:**
  1. `BE/tasks/timeline.py:366`, `:808`, `:1028`, `:1373`, `:1669-1672` — `SoftTimeLimitExceeded` is an `Exception`. If Celery raises it while a source coroutine is running, the per-source `except Exception` (or `gather(return_exceptions=True)`) turns it into "source failed", the run continues, and the hard limit kills the child, leaving the request `processing` (NV-13).
  2. `BE/services/imagery.py:531-550`; `BE/models/parcels.py:167-172` — a redelivered task sets `processing` on a row already `processing`, which emits no `UPDATE`, so `updated_at` is not bumped and a live re-run can be taken over as stale at 45 minutes.
  3. `BE/tasks/celery_app.py:57-58` — `task_acks_late` with `task_reject_on_worker_lost` and no delivery cap: a message that reliably kills the worker is redelivered indefinitely.
- **Settling checks:** send the soft-limit signal to a worker inside a source fetch and read the final request status; kill a worker mid-task and watch `updated_at` and the redelivery count.
- **Fix:** re-raise `SoftTimeLimitExceeded` in each source handler and after `gather`.

### NV-62 · LOW · SUSPECTED · upstream data — Response shapes that would store wrong values

- **Candidates:**
  1. `BE/services/usgs_topo.py:190` — `str(item.get("sourceId", ""))` stores the string `"None"` when the key is present with a null value; items then share one `item_id`.
  2. `BE/services/usgs_topo.py:109` — `data.get("items", [])` treats a 200 response without an `items` key (an error body) as "no topo maps exist", which is recorded as absent, not failed.
- **Settling check:** capture TNM responses for a throttled or malformed request and for a product with no `sourceId`.
- **Fix:** treat a missing `items` key as a failure and a null `sourceId` as invalid.

---

## Coverage ledger

Every file in the inventory, marked READ-FULL or NOT-READ. "lead" is the reviewing session; `rNN` names are area readers, each instructed to read its assigned files in full and to report coverage per file. Where two names appear, both read the file.

| file | lines | state | reader / reason |
|---|---:|---|---|
| `.claude/settings.json` | 5 | READ-FULL | lead, r10-scripts-ops |
| `.dockerignore` | 87 | READ-FULL | lead, r10-scripts-ops |
| `.env.example` | 45 | READ-FULL | lead, r04-geocode-core |
| `.github/dependabot.yml` | 16 | READ-FULL | lead |
| `.github/workflows/deploy.yml` | 314 | READ-FULL | lead |
| `.gitignore` | 79 | READ-FULL | lead, r10-scripts-ops |
| `Dockerfile.fly` | 55 | READ-FULL | lead, r04-geocode-core |
| `EXPORT_SHA` | 1 | READ-FULL | lead |
| `LICENSE` | 21 | READ-FULL | r10-scripts-ops |
| `Makefile` | 92 | READ-FULL | lead, r10-scripts-ops |
| `backend/.dockerignore` | 9 | READ-FULL | lead, r10-scripts-ops |
| `backend/Dockerfile` | 42 | READ-FULL | lead |
| `backend/alembic.ini` | 78 | READ-FULL | r06-schema |
| `backend/alembic/env.py` | 197 | READ-FULL | r06-schema |
| `backend/alembic/script.py.mako` | 29 | READ-FULL | r06-schema |
| `backend/alembic/versions/0001_initial.py` | 123 | READ-FULL | r06-schema |
| `backend/alembic/versions/0002_imagery_timeline.py` | 141 | READ-FULL | r06-schema |
| `backend/alembic/versions/0003_census_snapshots.py` | 84 | READ-FULL | r06-schema |
| `backend/alembic/versions/0004_property_events.py` | 90 | READ-FULL | r06-schema |
| `backend/alembic/versions/0005_featured_locations.py` | 37 | READ-FULL | r06-schema |
| `backend/alembic/versions/0006_featured_preview_image.py` | 26 | READ-FULL | r06-schema |
| `backend/alembic/versions/0007_imagery_additional_cog_urls.py` | 27 | READ-FULL | r06-schema |
| `backend/alembic/versions/0008_usgs_topo.py` | 59 | READ-FULL | r06-schema |
| `backend/alembic/versions/0009_schema_hardening.py` | 62 | READ-FULL | r06-schema |
| `backend/alembic/versions/0010_review_hardening.py` | 93 | READ-FULL | r06-schema |
| `backend/alembic/versions/0011_timeline_task_years.py` | 80 | READ-FULL | r06-schema |
| `backend/alembic/versions/0012_request_scope_and_origin.py` | 149 | READ-FULL | r06-schema |
| `backend/alembic/versions/0013_deployed_sha_and_snapshot_updated_at.py` | 68 | READ-FULL | r06-schema |
| `backend/alembic/versions/0014_property_task_outcomes.py` | 120 | READ-FULL | r06-schema |
| `backend/alembic/versions/0015_scenes_and_parcel_scenes.py` | 166 | READ-FULL | r06-schema |
| `backend/alembic/versions/0016_scenes_provenance_enriched.py` | 71 | READ-FULL | r06-schema |
| `backend/alembic/versions/0017_scenes_provenance_selection.py` | 75 | READ-FULL | r06-schema |
| `backend/alembic/versions/0018_scenes_footprint_validity.py` | 85 | READ-FULL | r06-schema |
| `backend/alembic/versions/0019_drop_imagery_snapshots.py` | 134 | READ-FULL | r06-schema |
| `backend/app/__init__.py` | 0 | READ-FULL | lead |
| `backend/app/api/__init__.py` | 0 | READ-FULL | lead |
| `backend/app/api/rate_limit.py` | 105 | READ-FULL | lead, r04-geocode-core |
| `backend/app/api/v1/__init__.py` | 0 | READ-FULL | lead |
| `backend/app/api/v1/demographics.py` | 79 | READ-FULL | lead, r05-census-property |
| `backend/app/api/v1/events.py` | 120 | READ-FULL | lead, r05-census-property |
| `backend/app/api/v1/featured.py` | 124 | READ-FULL | r04-geocode-core |
| `backend/app/api/v1/geocode.py` | 332 | READ-FULL | lead, r04-geocode-core |
| `backend/app/api/v1/health.py` | 40 | READ-FULL | lead, r04-geocode-core |
| `backend/app/api/v1/imagery.py` | 855 | READ-FULL | lead, r02-imagery |
| `backend/app/api/v1/parcels.py` | 38 | READ-FULL | lead, r04-geocode-core |
| `backend/app/config.py` | 147 | READ-FULL | lead, r04-geocode-core |
| `backend/app/db.py` | 158 | READ-FULL | lead, r03-pipeline |
| `backend/app/logging_config.py` | 118 | READ-FULL | r04-geocode-core |
| `backend/app/main.py` | 80 | READ-FULL | lead, r04-geocode-core |
| `backend/app/models/__init__.py` | 0 | READ-FULL | lead |
| `backend/app/models/parcels.py` | 704 | READ-FULL | r06-schema |
| `backend/app/redact.py` | 78 | READ-FULL | r04-geocode-core |
| `backend/app/schemas/__init__.py` | 0 | READ-FULL | lead |
| `backend/app/schemas/demographics.py` | 45 | READ-FULL | r05-census-property |
| `backend/app/schemas/featured.py` | 30 | READ-FULL | r04-geocode-core |
| `backend/app/schemas/geocode.py` | 73 | READ-FULL | r04-geocode-core |
| `backend/app/schemas/imagery.py` | 73 | READ-FULL | r02-imagery |
| `backend/app/schemas/parcels.py` | 45 | READ-FULL | r04-geocode-core |
| `backend/app/schemas/property_events.py` | 52 | READ-FULL | r05-census-property |
| `backend/app/services/__init__.py` | 0 | READ-FULL | lead |
| `backend/app/services/address_normalizer.py` | 184 | READ-FULL | r04-geocode-core |
| `backend/app/services/admission.py` | 193 | READ-FULL | lead, r03-pipeline |
| `backend/app/services/arcgis.py` | 185 | READ-FULL | r05-census-property |
| `backend/app/services/census.py` | 576 | READ-FULL | r05-census-property |
| `backend/app/services/ckan.py` | 117 | READ-FULL | r05-census-property |
| `backend/app/services/county_adapters.py` | 994 | READ-FULL | r05-census-property |
| `backend/app/services/demographics.py` | 322 | READ-FULL | r05-census-property |
| `backend/app/services/deploy.py` | 77 | READ-FULL | r03-pipeline |
| `backend/app/services/geocoder.py` | 568 | READ-FULL | r04-geocode-core |
| `backend/app/services/imagery.py` | 1948 | READ-FULL | r02-imagery |
| `backend/app/services/ledger.py` | 338 | READ-FULL | r03-pipeline |
| `backend/app/services/parcels.py` | 164 | READ-FULL | r04-geocode-core |
| `backend/app/services/preview_renderer.py` | 174 | READ-FULL | r01-stac |
| `backend/app/services/property_events.py` | 221 | READ-FULL | r05-census-property |
| `backend/app/services/socrata.py` | 118 | READ-FULL | r05-census-property |
| `backend/app/services/stac.py` | 1630 | READ-FULL | r01-stac |
| `backend/app/services/titiler.py` | 18 | READ-FULL | lead, r01-stac |
| `backend/app/services/usgs_topo.py` | 213 | READ-FULL | r01-stac |
| `backend/app/services/year_ledger.py` | 306 | READ-FULL | r03-pipeline |
| `backend/app/tasks/__init__.py` | 0 | READ-FULL | lead |
| `backend/app/tasks/celery_app.py` | 116 | READ-FULL | lead, r03-pipeline |
| `backend/app/tasks/timeline.py` | 1833 | READ-FULL | r03-pipeline |
| `backend/entrypoint.sh` | 13 | READ-FULL | lead, r06-schema |
| `backend/pyproject.toml` | 91 | READ-FULL | lead, r10-scripts-ops |
| `backend/tests/__init__.py` | 0 | READ-FULL | lead |
| `backend/tests/conftest.py` | 508 | READ-FULL | r06-schema, r11-tests-imagery, r12-tests-pipeline |
| `backend/tests/fixtures/norm31_invalid_footprint.json` | 131 | READ-FULL | r09-scripts-scenes |
| `backend/tests/fixtures/step3_served_shape.json` | 65 | READ-FULL | r09-scripts-scenes |
| `backend/tests/test_address_normalizer.py` | 286 | READ-FULL | r13-tests-api |
| `backend/tests/test_admission.py` | 443 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_backfill_census_housing.py` | 144 | READ-FULL | r10-scripts-ops |
| `backend/tests/test_census.py` | 1208 | READ-FULL | r13-tests-api |
| `backend/tests/test_county_adapters.py` | 541 | READ-FULL | r13-tests-api |
| `backend/tests/test_db_resume.py` | 48 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_enrich_snapshot_scenes.py` | 745 | READ-FULL | r09-scripts-scenes |
| `backend/tests/test_enrich_synthesized_scenes.py` | 576 | READ-FULL | r09-scripts-scenes |
| `backend/tests/test_featured.py` | 184 | READ-FULL | r13-tests-api |
| `backend/tests/test_footprint_validity.py` | 474 | READ-FULL | r11-tests-imagery |
| `backend/tests/test_geocode.py` | 1033 | READ-FULL | r13-tests-api |
| `backend/tests/test_health.py` | 127 | READ-FULL | r13-tests-api |
| `backend/tests/test_imagery.py` | 1970 | READ-FULL | r11-tests-imagery |
| `backend/tests/test_ledger_gaps.py` | 83 | READ-FULL | r10-scripts-ops |
| `backend/tests/test_ledger_selection.py` | 514 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_migrations_postgres.py` | 613 | READ-FULL | r06-schema |
| `backend/tests/test_no_imagery_snapshots_references.py` | 110 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_parcels.py` | 190 | READ-FULL | r13-tests-api |
| `backend/tests/test_pooler_safe_reads.py` | 154 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_preview_renderer.py` | 95 | READ-FULL | r11-tests-imagery |
| `backend/tests/test_property_events.py` | 629 | READ-FULL | r13-tests-api |
| `backend/tests/test_rate_limit.py` | 181 | READ-FULL | r13-tests-api |
| `backend/tests/test_read_cutover.py` | 340 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_redact.py` | 133 | READ-FULL | r13-tests-api |
| `backend/tests/test_remove_uncovered_snapshots.py` | 436 | READ-FULL | r09-scripts-scenes |
| `backend/tests/test_remove_unverified_reverse_parcels.py` | 118 | READ-FULL | r10-scripts-ops |
| `backend/tests/test_requeue_parcels.py` | 303 | READ-FULL | r10-scripts-ops |
| `backend/tests/test_revalidate_landsat.py` | 241 | READ-FULL | r09-scripts-scenes |
| `backend/tests/test_scene_writes.py` | 704 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_scenes_schema.py` | 134 | READ-FULL | r06-schema |
| `backend/tests/test_script_logging.py` | 149 | READ-FULL | r10-scripts-ops |
| `backend/tests/test_stac.py` | 2294 | READ-FULL | r11-tests-imagery |
| `backend/tests/test_timeline.py` | 2020 | READ-FULL | r12-tests-pipeline |
| `backend/tests/test_titiler_config.py` | 102 | READ-FULL | r11-tests-imagery |
| `backend/tests/test_usgs_topo.py` | 91 | READ-FULL | r11-tests-imagery |
| `backend/tests/test_workflow_pins.py` | 135 | READ-FULL | r13-tests-api |
| `backend/tests/test_year_ledger.py` | 1027 | READ-FULL | r12-tests-pipeline |
| `backend/uv.lock` | 1789 | NOT-READ | generated lockfile; scanned by script for registries, hashes and install scripts instead of read line by line |
| `docker-compose.prod.yml` | 27 | READ-FULL | lead |
| `docker-compose.yml` | 138 | READ-FULL | lead |
| `fly.titiler.toml` | 95 | READ-FULL | lead |
| `fly.toml` | 33 | READ-FULL | lead, r04-geocode-core |
| `fly.worker.toml` | 28 | READ-FULL | lead |
| `frontend/.nvmrc` | 1 | READ-FULL | r08-frontend-contract |
| `frontend/Dockerfile` | 15 | READ-FULL | lead, r08-frontend-contract |
| `frontend/Dockerfile.prod` | 14 | READ-FULL | lead, r08-frontend-contract |
| `frontend/eslint.config.js` | 42 | READ-FULL | r08-frontend-contract |
| `frontend/index.html` | 47 | READ-FULL | lead, r08-frontend-contract |
| `frontend/nginx.conf` | 48 | READ-FULL | lead, r08-frontend-contract |
| `frontend/package-lock.json` | 6371 | NOT-READ | generated lockfile; scanned by script for registries, hashes and install scripts instead of read line by line |
| `frontend/package.json` | 54 | READ-FULL | lead, r08-frontend-contract |
| `frontend/postcss.config.js` | 6 | READ-FULL | r08-frontend-contract |
| `frontend/public/_redirects` | 0 | READ-FULL | r08-frontend-contract |
| `frontend/public/favicon.svg` | 4 | READ-FULL | r08-frontend-contract |
| `frontend/src/api/client.ts` | 98 | READ-FULL | r07-frontend-app |
| `frontend/src/api/demographics.ts` | 9 | READ-FULL | r07-frontend-app |
| `frontend/src/api/events.ts` | 9 | READ-FULL | r07-frontend-app |
| `frontend/src/api/featured.ts` | 19 | READ-FULL | r07-frontend-app |
| `frontend/src/api/geocode.ts` | 42 | READ-FULL | r07-frontend-app |
| `frontend/src/api/imagery.ts` | 65 | READ-FULL | r07-frontend-app |
| `frontend/src/components/AppShell.tsx` | 18 | READ-FULL | r07-frontend-app |
| `frontend/src/components/CompareView.tsx` | 365 | READ-FULL | r07-frontend-app |
| `frontend/src/components/DemographicsPanel.test.tsx` | 156 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/DemographicsPanel.tsx` | 245 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/ErrorBoundary.tsx` | 51 | READ-FULL | r07-frontend-app |
| `frontend/src/components/EventDetail.tsx` | 118 | READ-FULL | r07-frontend-app |
| `frontend/src/components/FeaturedCards.tsx` | 190 | READ-FULL | r07-frontend-app |
| `frontend/src/components/HowItWorks.tsx` | 55 | READ-FULL | r07-frontend-app |
| `frontend/src/components/MapView.tsx` | 315 | READ-FULL | r07-frontend-app |
| `frontend/src/components/MobileBottomSheet.tsx` | 179 | READ-FULL | r07-frontend-app |
| `frontend/src/components/ParcelInfo.test.tsx` | 88 | READ-FULL | r07-frontend-app |
| `frontend/src/components/ParcelInfo.tsx` | 331 | READ-FULL | r07-frontend-app |
| `frontend/src/components/RootErrorFallback.tsx` | 23 | READ-FULL | r07-frontend-app |
| `frontend/src/components/SearchBar.test.tsx` | 118 | READ-FULL | r07-frontend-app |
| `frontend/src/components/SearchBar.tsx` | 379 | READ-FULL | r07-frontend-app |
| `frontend/src/components/SearchInput.test.tsx` | 258 | READ-FULL | r07-frontend-app |
| `frontend/src/components/SearchInput.tsx` | 236 | READ-FULL | r07-frontend-app |
| `frontend/src/components/TechFooter.tsx` | 77 | READ-FULL | r07-frontend-app |
| `frontend/src/components/Timeline.tsx` | 766 | READ-FULL | r07-frontend-app |
| `frontend/src/components/demographics/HousingChart.test.tsx` | 74 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/HousingChart.tsx` | 110 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/IncomeValueChart.tsx` | 114 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/NeighborhoodSnapshot.tsx` | 90 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/NotCoveredBanner.tsx` | 30 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/PopulationChart.tsx` | 91 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/PriceHistoryChart.tsx` | 113 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/UnsupportedCountyBanner.tsx` | 36 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/chart-constants.ts` | 50 | READ-FULL | r08-frontend-contract |
| `frontend/src/components/demographics/chart-utils.tsx` | 64 | READ-FULL | r08-frontend-contract |
| `frontend/src/constants.ts` | 80 | READ-FULL | r07-frontend-app |
| `frontend/src/hooks/queries.ts` | 161 | READ-FULL | r07-frontend-app |
| `frontend/src/hooks/useAddressAutocomplete.test.ts` | 56 | READ-FULL | r07-frontend-app |
| `frontend/src/hooks/useAddressAutocomplete.ts` | 63 | READ-FULL | r07-frontend-app |
| `frontend/src/hooks/useMediaQuery.ts` | 20 | READ-FULL | r07-frontend-app |
| `frontend/src/index.css` | 67 | READ-FULL | r07-frontend-app |
| `frontend/src/main.tsx` | 26 | READ-FULL | lead, r07-frontend-app |
| `frontend/src/pages/ExplorePage.tsx` | 323 | READ-FULL | r07-frontend-app |
| `frontend/src/pages/FeaturedRedirectPage.tsx` | 89 | READ-FULL | r07-frontend-app |
| `frontend/src/pages/LandingPage.tsx` | 74 | READ-FULL | r07-frontend-app |
| `frontend/src/pages/NotFoundPage.tsx` | 31 | READ-FULL | r07-frontend-app |
| `frontend/src/router.tsx` | 20 | READ-FULL | r07-frontend-app |
| `frontend/src/store.ts` | 54 | READ-FULL | r07-frontend-app |
| `frontend/src/test/fixtures/demographics-adams.ts` | 171 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/demographics-inflight.ts` | 19 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/demographics-stapleton.ts` | 139 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/events-adams-zero.ts` | 32 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/events-inflight.ts` | 31 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/events-stapleton.ts` | 174 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/featured-list.ts` | 116 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/geocode-error-422.ts` | 23 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/geocode-error-502.ts` | 27 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/geocode-stapleton.ts` | 20 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/imagery-stapleton.ts` | 1097 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/timeline-inflight.ts` | 70 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/timeline-property-complete-zero.ts` | 61 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/fixtures/timeline-property-failed.ts` | 62 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/setup.ts` | 49 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/types.contract.test.ts` | 142 | READ-FULL | r08-frontend-contract |
| `frontend/src/test/utils.tsx` | 18 | READ-FULL | r08-frontend-contract |
| `frontend/src/types/index.ts` | 218 | READ-FULL | r08-frontend-contract |
| `frontend/src/utils/applyImageryLayer.ts` | 132 | READ-FULL | r07-frontend-app |
| `frontend/src/utils/timelineStatus.ts` | 21 | READ-FULL | lead, r07-frontend-app |
| `frontend/src/utils/warmup.ts` | 33 | READ-FULL | r07-frontend-app |
| `frontend/src/vite-env.d.ts` | 9 | READ-FULL | r07-frontend-app |
| `frontend/tailwind.config.js` | 47 | READ-FULL | r08-frontend-contract |
| `frontend/tsconfig.json` | 31 | READ-FULL | r08-frontend-contract |
| `frontend/tsconfig.node.json` | 11 | READ-FULL | r08-frontend-contract |
| `frontend/vite.config.ts` | 30 | READ-FULL | lead, r08-frontend-contract |
| `frontend/vitest.config.ts` | 22 | READ-FULL | r08-frontend-contract |
| `scripts/backfill_census_housing.py` | 168 | READ-FULL | r10-scripts-ops |
| `scripts/enrich_snapshot_scenes.py` | 815 | READ-FULL | r09-scripts-scenes |
| `scripts/enrich_synthesized_scenes.py` | 687 | READ-FULL | r09-scripts-scenes |
| `scripts/featured_naip_copy_2026-08-13.sql` | 55 | READ-FULL | r09-scripts-scenes |
| `scripts/heal_county_fallback.py` | 71 | READ-FULL | r10-scripts-ops |
| `scripts/ledger_gaps.py` | 240 | READ-FULL | r10-scripts-ops |
| `scripts/normalization_invariants.py` | 253 | READ-FULL | r09-scripts-scenes |
| `scripts/remove_uncovered_snapshots.py` | 378 | READ-FULL | r09-scripts-scenes |
| `scripts/remove_unverified_reverse_parcels.py` | 202 | READ-FULL | r10-scripts-ops |
| `scripts/requeue_empty_property.py` | 205 | READ-FULL | r10-scripts-ops |
| `scripts/requeue_parcels.py` | 510 | READ-FULL | r10-scripts-ops |
| `scripts/revalidate_landsat.py` | 287 | READ-FULL | r09-scripts-scenes |
| `scripts/seed.py` | 95 | READ-FULL | r10-scripts-ops |
| `scripts/seed_featured.py` | 275 | READ-FULL | r10-scripts-ops |
| `scripts/shared/probe.py` | 81 | READ-FULL | r09-scripts-scenes |
| `scripts/shared/stac_fetch.py` | 188 | READ-FULL | r09-scripts-scenes |
| `scripts/snapshot_reads.py` | 192 | READ-FULL | r09-scripts-scenes |
| `frontend/public/og-image.png` | – | NOT-READ | binary image; not text-reviewable |
| `backend/static_data/featured/green-valley-ranch.jpg` | – | NOT-READ | binary image; not text-reviewable |
| `backend/static_data/featured/hudson-yards.jpg` | – | NOT-READ | binary image; not text-reviewable |
| `backend/static_data/featured/navy-yard-capitol-riverfront.jpg` | – | NOT-READ | binary image; not text-reviewable |
| `backend/static_data/featured/rino-art-district.jpg` | – | NOT-READ | binary image; not text-reviewable |
| `backend/static_data/featured/rodanthe-outer-banks.jpg` | – | NOT-READ | binary image; not text-reviewable |
| `backend/static_data/featured/stapleton-central-park.jpg` | – | NOT-READ | binary image; not text-reviewable |

Totals: 232 READ-FULL, 9 NOT-READ (2 generated lockfiles scanned by script, 7 binary images). The eight `__init__.py` files are empty (0 bytes).

---

## What could not be assessed statically

| question | why it matters | check that would settle it |
|---|---|---|
| Does Fly's proxy overwrite a client-sent `Fly-Client-IP`? | Decides whether NV-25 applies in production | Send the header to the live app and read the limiter key in Redis |
| Production Redis version | `EXPIRE … NX` (`BE/api/rate_limit.py:85`) needs 7.0+; below that every `POST /geocode` returns 503 | `INFO server` on the production Redis |
| Fly secrets: `CORS_ORIGINS`, `REDIS_URL`, `TITILER_ACCESS_TOKEN`, `API_INTERNAL_URL` for the worker | Config defaults are localhost; `fly.worker.toml` does not set `API_INTERNAL_URL` | `fly secrets list` per app |
| Cloudflare Pages build settings | Whether `tsc` runs, which `VITE_API_BASE_URL` is used, and whether headers are set at the edge (NV-35, NV-55) | Read the Pages project build command and environment |
| GitHub Actions skipped-`needs` behaviour on this workflow (NV-36) | Confirmed from documentation only | Push a `fly.toml`-only change to a fork and read the run graph |
| `docker compose -f docker-compose.yml -f docker-compose.prod.yml config` (NV-39) | Confirmed from documented merge rules only | Run the command |
| Titiler image default port and user | Whether the local stack's Titiler starts at all (NV-39) | `docker compose up titiler` and inspect health |
| How often TNM returns more than one quad for the 3 km box (NV-05) | Sizes the number of wrong topo sheets already stored | Count `usgs_topo` scenes whose `bbox` does not contain the parcel point |
| How many parcels were reused for a different address (NV-03) | Sizes existing wrong pages | Compare submitted addresses in request logs with the returned parcel's `normalized_address` |
| Whether the Adams County, CO layer holds street lines that exist in other Adams counties (NV-01) | Sizes stored cross-state records | Query the layer for common lines such as "100 MAIN ST"; list parcels with county "Adams" and `state_fips` ≠ 08 |
| Live address format of the NYC sales dataset (NV-04) | Confirms the zero-match claim on real data | One SoQL query for a known East/West-street sale |
| Census geocoder GEOIDs for a Connecticut point at the 2021 and 2023 vintages (NV-22) | Settles the finding | Two geocoder calls |
| react-router and TanStack Query premises (NV-26 click path, NV-28, NV-59) | No `node_modules` in the export | Click a thumbnail mid-run and log `location.state`; reload after a failed run; abandon a slow geocode |
| Celery behaviour at the soft and hard time limits and on redelivery (NV-61) | Decides how often requests strand | Signal a prefork worker mid-fetch; kill a worker mid-task |
| Planner use of `idx_parcels_point_geog` (NV-51) | Dedup query cost | `EXPLAIN` the dedup query on production data |
| Database or pooler idle-in-transaction timeout (NV-56 item 5) | Whether long dry runs are reaped | `SHOW idle_in_transaction_session_timeout` and the pooler mode |
| Whether uvicorn's own loggers pass through the redaction processor (NV-50) | Access-log lines could carry query strings | Start the API and inspect one access-log line with a token parameter |
| Recharts rendering details | Reader-reported chart defects (reference line on a category axis, tooltip rounding) were not confirmed and are not listed as findings | Render the charts with the fixtures |
| Dependency CVEs | Out of scope by instruction (no network) | `pip-audit` and `npm audit` |

---

## Deviations from the spec

1. **Full reads were split.** The tree is about 58,000 lines, more than one context holds. Thirteen area readers each read their assigned files in full and reported per-file coverage; the lead read 39 files in full (all root, CI and deploy configuration, the API routers, config, db, rate limiting, admission, Celery setup) and targeted ranges elsewhere. The ledger names the reader for every file.
2. **Verification of reader output.** Every finding listed above was re-read by the lead at the cited lines before it was written down. Reader candidates the lead did not re-read were dropped or moved to "could not be assessed" (for example the Recharts items, ACS sentinel values in charts, and two county-adapter query details).
3. **Lockfiles were scanned, not read.** `backend/uv.lock` and `frontend/package-lock.json` are generated; a script checked registries, hashes, integrity fields and install scripts. They are marked NOT-READ.
4. **Binary images were not read.** Seven files, marked NOT-READ.
5. **Nothing was executed.** No project code, test, container or network call. Two throwaway scripts ran over the tree as text (`_scratch/secret_scan.py`, `_scratch/lead/test_scan.py`), plus the readers' own AST and import scans under `_scratch/`. One reader executed a copy of the two redaction regexes in isolation.
6. **Third-party semantics.** NV-36 and NV-39 are marked CONFIRMED on the documented behaviour of GitHub Actions and Docker Compose, without a run. NV-26's second trace, NV-28 and NV-59 rest on library premises and are marked accordingly.
7. **Grouping.** LOW findings group related sites under one id to keep the table usable; each site is listed inside the finding.
8. **Interruptions.** The session hit usage limits three times; readers were resumed with their context intact, and no file's coverage depends on a reader that did not finish.
9. **Files created.** `SWEEP.md` and files under `_scratch/` only. No git repository was initialised and nothing in the export was modified.
