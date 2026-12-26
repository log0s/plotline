# UI restyle investigation: timeline strip and right-hand panel

2026-12-25. Investigation only. No source, test, style, config, migration or
dependency was changed. Line numbers are valid at commit `bfaaed2`; frontend
files did not change during the session, four backend files did (see section 2).

Anything not read from code or measured is marked **UNVERIFIED**.

## 1. Summary

1. Sentinel-2 is one card per year, not per quarter (since 2026-08-25). Landsat is the bulk of every strip: 43 of a median 69 imagery cards.
2. Local strips hold 64–73 imagery cards. Property-event cards share the strip and push the longest to 168 items (12,788 px, 8.9 viewports at 1440 px).
3. Every card is mounted, but thumbnails use native `loading="lazy"`. They are served by Planetary Computer directly, unsigned, 21–52 KB each.
4. The demographics response can feed all three stat cards without a new endpoint. It cannot give owner-occupied before 2009, and 22 of 49 local parcels have a 2020 tract seam that breaks any long baseline.
5. Availability states come from two places (`/events.supported` and the timeline task), and the task is only known on some page loads. One banner needs one source.
6. No county parcel number exists as data. The panel has the internal UUID only; stored event rows carry 0–38 different county numbers per parcel.
7. The timeline has no tests at all. The panel tests assert on copy that a restyle would change.

## 2. Environment

**Already running:** nothing. All six compose containers existed and were
stopped (api, postgres, redis, titiler: "Exited about an hour ago"; worker: 24
hours; frontend: 2 weeks).

**Checked before starting:** `docker-compose.yml:39-44` overrides `DATABASE_URL`,
`REDIS_URL`, `TITILER_URL` and `API_INTERNAL_URL` to the compose services.
`.env` holds only `localhost` hosts. The existing api container's own
environment pointed at `postgres:5432` and `redis:6379`. No remote host.

**Started by this session (17:12 local):** postgres, redis, titiler, api, with
`docker compose start` (no recreate, no build). The api boot ran
`alembic upgrade head` (already at `0019`, no change) and minted three Planetary
Computer SAS container tokens into local Redis, which is its normal startup
(`backend/app/services/stac.py:627-644`). Worker and frontend were never started.

**Built:** nothing.

**Interference from another session.** A second Claude session was working in
this repo at the same time:

- It moved HEAD four commits during this investigation (`fc5b8b5` → `bfaaed2`).
  The last one, `bfaaed2`, changed `county_adapters.py`, `events.py`,
  `services/imagery.py` and `tasks/timeline.py`. Every backend line number
  below was re-checked against `bfaaed2`.
- It ran `docker compose run api …` containers (17:14–17:16) and at 17:16:32
  stopped all four containers this session had started (`docker events`).
- The containers were started again at 17:17:05, not by this session.

Because the containers now running were not started by this session, they were
**left running**. The overview counts were re-run after the restart and at the
end: unchanged (51 parcels, 3,496 cards, 673 events, 379 census rows).

**Requests made:** one `GET /api/v1/parcels/{id}/imagery` against the local API
(parcel `24b0d516`), and three thumbnail `GET`s to Planetary Computer to read
response headers. No `POST` of any kind. The local Celery queue length was 0 at
the end.

**Database:** every number in this report comes from the local compose
Postgres (`plotline-postgres-1`, volume `plotline_postgres_data`, database
`plotline`, Alembic `0019`). Nothing was read from production. Queries ran with
`docker compose exec -T postgres psql`, each inside `BEGIN READ ONLY`. One
`CREATE TEMP VIEW` was refused by that transaction and rewritten as a CTE. SQL
is in `queries/`.

**Frontend tests:** `npx vitest run` on the host (node v20.20.2, existing
`node_modules`): 7 files, 19 passed, 1 expected failure.

**Not available: a browser.** The host has a cached Playwright Chromium but it
cannot launch (`libnspr4.so` missing) and no Playwright package is installed.
Nothing was installed. So nothing here was measured in a rendered page. Pixel
figures are computed from the classes in the code. Request counts that depend
on browser behaviour are given as bounds, not estimates.

## 3. Premises

| | Verdict | Evidence |
|---|---|---|
| **P1** Quarterly Sentinel-2 cards are the largest contributor after 2015 | **Falsified** | Sentinel-2 selects one scene per calendar year (`backend/app/services/stac.py:1098-1124`, `backend/app/tasks/timeline.py:95`). Local data: 0 quarter-shaped group keys, at most 1 card per parcel, source and year (`queries/01_overview.sql`). From 2015 on, Landsat is 612 cards (41.6%), Sentinel-2 611 (41.5%), NAIP 249 (16.9%) (`queries/03_cards_per_year.sql`). A parcel shows 2 or 3 cards per year after 2015. |
| **P2** Every item carries a source and a date precise enough for a time axis | **Confirmed with deviation** | `source` and `capture_date` are on every item (`backend/app/schemas/imagery.py:51-66`). NAIP, Landsat and Sentinel-2 dates are exact acquisition days. USGS topo dates are a publication year stored as 1 January (`backend/app/services/usgs_topo.py:175-185`); all 324 local topo cards fall on 1 January. It is a publication date, not a survey date (`frontend/src/constants.ts:21-26`). 11 local parcel-dates hold two cards on the same day. |
| **P3** The strip renders every card and requests every thumbnail on first load | **Confirmed with deviation** | Every item is mounted: `items.map` with no windowing (`frontend/src/components/Timeline.tsx:557-591`). But each thumbnail is `<img loading="lazy" decoding="async">` (`Timeline.tsx:655-662`), so "no lazy loading" is wrong. How many requests actually fire could not be measured (no browser). |
| **P4** Demographics data is enough for all three stat cards with no new endpoint | **Confirmed with deviation** | The response carries per-year `total_population`, `median_home_value`, `owner_occupied_units`, `occupied_housing_units` and `tract_fips` (`frontend/src/types/index.ts:115-130`). Headline, change and sparkline are all computable in the frontend. Deviations: owner-occupied has no 2000 value (P5); change text exists today only as prose strings (`backend/app/services/demographics.py:249-322`); 22 of 49 local parcels change tract in 2020; 4 local parcels have no home value at all. |
| **P5** Owner/renter split is only available from about 2009 | **Confirmed with deviation** | Tenure is fetched only from ACS 5-year (`backend/app/services/census.py:137-149`). The decennial configs request two variables each, population and housing units (`census.py:88-120`). Locally the first owner-share year is 2009 on 22 parcels, 2012 on 24, 2015 on 2, none on 2 (`queries/06_census_stat_cards.sql`). The limit is which variables the code requests. Whether the decennial API serves tenure at tract level was not checked: UNVERIFIED. |
| **P6** The panel shows things the mockup's Overview has no place for | **Confirmed** | See B4. Fourteen items have no place, including per-source task status, the sale price chart, the income line, the neighbourhood snapshot and the event detail. |

## 4. Part A: Timeline

### A1. Component map

| Piece | File:line | Renders | Owns | Receives |
|---|---|---|---|---|
| `ExplorePage` | `frontend/src/pages/ExplorePage.tsx:36-323` | Page shell: map or compare view, panel or bottom sheet, error banners, `Timeline` | `triggeredRequestId`, `triggerError` (`:52-55`); three one-shot refs (`:73`, `:105`, `:121`) | Route param `parcelId` (`:37`), `?snap=` (`:39`), `location.state.timelineRequestId` (`:49-51`) |
| `Timeline` | `frontend/src/components/Timeline.tsx:113-595` | Header (status, filters, Compare button) and the scrolling strip | `activeFilters` (`:139-141`), `activeEventFilters` (`:143-145`), `scrollContainerRef` (`:146`) | `parcelId`, `snapshots`, `timelineRequestId`, `timelineStatus`, `imageryLoading`, `onSnapshotSelect` (`:104-111`) |
| `SnapshotCard` | `Timeline.tsx:607-706` | 64 px thumbnail, source badge, date label | `imgError` (`:614`) | `snapshot`, `isSelected`, `onSelect`, `compareSlot`, `compareAwaiting` |
| `EventCard` | `Timeline.tsx:716-766` | 64 px icon tile, type badge, date label | none | `event`, `isSelected`, `onSelect` |
| `useAppStore` | `frontend/src/store.ts:12-54` | n/a | `selectedSnapshot`, `selectedEvent`, `selectedYear`, `compareMode`, `compareSnapshots` | n/a |
| `useImageryQuery` | `frontend/src/hooks/queries.ts:70-85` | n/a | Cache key `["imagery", parcelId]`; refetch every 3 s while a run is active | `GET /parcels/{id}/imagery` (`frontend/src/api/imagery.ts:47-65`) |
| `useTimelineRequestQuery` | `queries.ts:87-107` | n/a | Key `["timelineRequest", id]`; polls every 2 s | `GET /timeline-requests/{id}` |
| `useTriggerTimelineMutation` | `queries.ts:157-161` | n/a | n/a | `POST /parcels/{id}/timeline` |
| `usePropertyEventsQuery` | `queries.ts:120-129` | n/a | Key `["propertyEvents", parcelId]`, shared with the panel | `GET /parcels/{id}/events` |
| `MapView` | `frontend/src/components/MapView.tsx:40-261` | MapLibre map, marker, recenter button, info chip | `infoChip`, `topoTooltip`, `mapError` | `parcel`, `sheetY` |
| `CompareView` | `frontend/src/components/CompareView.tsx:29-292` | Two stacked maps with a draggable divider | `dividerPos`, `mapError` | `parcel` |
| `applyImageryLayer` | `frontend/src/utils/applyImageryLayer.ts:45-132` | n/a | n/a | map, snapshot |
| `scheduleWarmup` | `frontend/src/utils/warmup.ts:21-33` | n/a | Module-level `warmed` set | snapshot id |

**How a selection reaches the map**

1. Card click → `handleSnapshotClick` (`Timeline.tsx:349-377`). In normal mode a click on the selected card deselects it (`:353`).
2. → `onSnapshotSelect`, which is `ExplorePage.handleSnapshotSelect` (`ExplorePage.tsx:136-150`). It writes the store and sets or deletes `?snap=` with `replace`.
3. → `setSelectedSnapshot` also derives `selectedYear` from the date (`store.ts:19-25`). `selectedYear` drives the reference line in the panel charts.
4. `MapView` reads `selectedSnapshot` (`MapView.tsx:46`). Its effect (`:148-183`) schedules a warmup `POST /imagery/{id}/warmup` after 250 ms (`warmup.ts:5`), calls `applyImageryLayer`, updates the info chip, and eases to zoom 13 for Landsat and Sentinel-2 (`:173-177`).
5. `applyImageryLayer` removes source `plotline-imagery` and layer `plotline-imagery-layer` plus any `-cog-N` siblings (`applyImageryLayer.ts:55-61`), then adds a raster source whose tile URL is
   `${VITE_API_BASE_URL}/api/v1/imagery/${snapshot.id}/tiles/{z}/{x}/{y}` (`:80`), plus one source per mosaic component with `?cog=N` (`:85-94`). Opacity fades 0 → 0.85 over 600 ms (`:52`, `:119-131`).

**How compare mode hooks in**

- The Compare button toggles `compareMode` (`Timeline.tsx:468-486`); it shows only with 2 or more snapshots.
- Entering compare clears `selectedSnapshot` and `selectedEvent`; leaving clears both compare slots (`store.ts:29-35`).
- In compare mode a click fills slot A, then B, then replaces B; a click on a filled slot empties it (`Timeline.tsx:356-368`). Cards show an A or B badge (`:682-688`).
- Event cards and event filters are hidden in compare mode (`Timeline.tsx:167`, `:432`).
- `ExplorePage` swaps `MapView` for `CompareView` and hides the panel and the bottom sheet (`ExplorePage.tsx:232-236`, `:265`, `:278`).
- `CompareView` applies slot A to the left map and slot B to the right through the same `applyImageryLayer` (`CompareView.tsx:145-148`, `:327-365`). Escape exits (`:47-53`).

### A2. Data shape

**Endpoint:** `GET /api/v1/parcels/{parcel_id}/imagery`
(`backend/app/api/v1/imagery.py:165-296`). Response `ImageryListResponse`
`{parcel_id, snapshots[]}`, `Cache-Control: no-cache` (`:294`). Sorted by
`capture_date`, then `source` (`backend/app/services/imagery.py:1861`).

**Per item:** schema `backend/app/schemas/imagery.py:51-66`, TS type
`frontend/src/types/index.ts:50-62`. Confirmed against a live local response
(69 items, 59.7 KB).

| Field | Type | Read by the frontend? |
|---|---|---|
| `id` | UUID (`parcel_scenes.id`) | Yes: selection, `?snap=`, tile URL |
| `source` | `naip` \| `landsat` \| `sentinel2` \| `usgs_topo` | Yes |
| `capture_date` | `YYYY-MM-DD` | Yes |
| `cog_url` | string, signed for NAIP and Sentinel-2 | **No** |
| `additional_cog_urls` | string[] \| null, signed | Only its length (`applyImageryLayer.ts:85-94`) |
| `bbox` | `[w,s,e,n]` \| null | Yes, as tile bounds (`applyImageryLayer.ts:81-82`) |
| `thumbnail_url` | string \| null | Yes |
| `resolution_m` | number \| null | Yes, info chip (`MapView.tsx:298-302`) |
| `cloud_cover_pct` | number \| null | Yes, card tooltip (`Timeline.tsx:634-636`); null for NAIP and topo |
| `stac_item_id`, `stac_collection` | string | **No** |

**What the capture date is, per source**

| Source | What the date is | One card per | Decided at |
|---|---|---|---|
| NAIP | Exact acquisition day of the primary tile (STAC `properties.datetime`, `backend/app/services/stac.py:893-896`) | Calendar year; up to 3 tiles mosaicked (`stac.py:928-1065`, `:932`) | `backend/app/tasks/timeline.py:67` |
| Landsat | Exact acquisition day | Calendar year, lowest cloud, Landsat 7 last (`stac.py:1068-1095`) | `timeline.py:79` |
| Sentinel-2 | Exact acquisition day | Calendar year, lowest cloud (`stac.py:1098-1124`) | `timeline.py:95` |
| USGS topo | **Publication year, stored as 1 January** (`backend/app/services/usgs_topo.py:175-185`) | Decade (`usgs_topo.py:136-163`) | `usgs_topo.py:150` |

Local check (`queries/03_cards_per_year.sql`): 0 of 3,172 NAIP, Landsat and
Sentinel-2 cards fall on 1 January; 324 of 324 topo cards do.

**What a per-capture tick on a linear axis would need that is not in the response**

1. Nothing for position. `capture_date` is enough.
2. A date-kind flag. The frontend infers "publication year" from `source === "usgs_topo"` (`Timeline.tsx:616`, `:700-702`).
3. The period a card stands for (year or decade). `group_key` exists in `parcel_scenes` but is not served (`backend/app/services/imagery.py:1787-1794`).
4. Why a year is empty. The per-year outcome ledger (`timeline_task_years`) is not exposed, so a gap on the axis cannot say "failed", "cloud-filtered" or "none exists".
5. A hex colour per source. Only Tailwind class pairs exist (C2).

### A3. Clutter, measured

Database: local compose Postgres, 51 parcels, all with cards. A "card" is one
`parcel_scenes` row, which is what the list endpoint returns.

**Imagery cards per parcel** (`queries/02_cards_per_parcel.sql`)

| | Min | Median | Max |
|---|---|---|---|
| Total | 64 | 69 | 73 |
| USGS topo | 3 | 6 | 9 |
| NAIP | 5 | 7 | 10 |
| Landsat | 43 | 43 | 43 |
| Sentinel-2 | 11 | 12 | 12 |

36 parcels hold 60–69 cards, 15 hold 70–73. Landsat is 43 on every parcel
(1984–2026).

**Cards per year, 2015 onward** (`queries/03_cards_per_year.sql`; totals across 51 parcels)

| Year | NAIP | Landsat | Sentinel-2 | Per parcel: min / median / max |
|---|---|---|---|---|
| 2015 | 40 | 51 | 50 | 2 / 3 / 3 |
| 2016 | 17 | 51 | 51 | 2 / 2 / 3 |
| 2017 | 40 | 51 | 51 | 2 / 3 / 3 |
| 2018 | 18 | 51 | 51 | 2 / 2 / 3 |
| 2019 | 33 | 51 | 51 | 2 / 3 / 3 |
| 2020 | 9 | 51 | 51 | 2 / 2 / 3 |
| 2021 | 40 | 51 | 51 | 2 / 3 / 3 |
| 2022 | 16 | 51 | 51 | 2 / 2 / 3 |
| 2023 | 36 | 51 | 51 | 2 / 3 / 3 |
| 2024 | 0 | 51 | 51 | 2 / 2 / 2 |
| 2025 | 0 | 51 | 51 | 2 / 2 / 2 |
| 2026 | 0 | 51 | 51 | 2 / 2 / 2 |

A parcel has 27–30 cards from 2015 on (median 29) and 36–43 before (median 40).
Nothing after 2015 is "several per year" beyond 3.

**Featured parcels** (`queries/04_featured.sql`)

| Slug | Total | Topo | NAIP | Landsat | Sentinel-2 | Earliest | Latest | From 2015 | Default-visible event cards |
|---|---|---|---|---|---|---|---|---|---|
| stapleton-central-park | 69 | 7 | 7 | 43 | 12 | 1890 | 2026-08-20 | 29 | 12 |
| rino-art-district | 69 | 7 | 7 | 43 | 12 | 1890 | 2026-09-04 | 29 | 14 |
| green-valley-ranch | 69 | 7 | 7 | 43 | 12 | 1890 | 2026-08-20 | 29 | 10 |
| navy-yard-capitol-riverfront | 72 | 7 | 10 | 43 | 12 | 1890 | 2026-06-04 | 30 | 35 |
| rodanthe-outer-banks | 64 | 3 | 6 | 43 | 12 | 1955 | 2026-07-15 | 28 | 0 |
| hudson-yards | 73 | 9 | 9 | 43 | 12 | 1889 | 2026-08-12 | 30 | 40 |

**Property-event cards share the strip.** The premise counted imagery only.
Events are interleaved by date (`Timeline.tsx:166-178`). With the default
filters (sales and building permits, `Timeline.tsx:143-145`, dated events only,
`:170`):

| Strip contents | Min | Median | Max |
|---|---|---|---|
| Imagery only | 64 | 69 | 73 |
| Imagery + default-visible events | 64 | 70 | 168 |
| Imagery + all event filters on | 64 | 70 | 200 |

21 of 51 parcels have events. The longest strip is Denver `31318d57`: 69
imagery cards and 99 event cards (`queries/09_strip_items.sql`,
`queries/05_event_cards.sql`).

**Card geometry, from the code**

- Strip container: `flex items-end gap-3 px-4 py-3 overflow-x-auto` (`Timeline.tsx:493`). Gap 12 px, side padding 16 px.
- Card: a column, `gap-1` (`Timeline.tsx:627`). Thumbnail `w-16 h-16`, 64 × 64 px (`:642`). Source badge below, 9 px text on desktop and 10 px on mobile, `px-1.5 py-0.5` (`:692-696`). Date label below that, monospace, same sizes (`:699-703`).
- Labels: `Sep 2023` for imagery (`:47-50`); `Published 1965` for topo (`:54-56`).
- The strip spans the full viewport width; the panel overlays the map, not the timeline (C1).

Scroll length = 32 + 64·n + 12·(n−1) = **76·n + 20 px**, taking every card as 64 px wide.

| Strip | Items | Scroll length | × 1440 px | × 390 px |
|---|---|---|---|---|
| Median parcel, imagery only | 69 | 5,264 px | 3.7 | 13.5 |
| Median strip incl. default events | 70 | 5,340 px | 3.7 | 13.7 |
| Max imagery only (Hudson Yards) | 73 | 5,568 px | 3.9 | 14.3 |
| Max on first render (`31318d57`) | 168 | 12,788 px | 8.9 | 32.8 |
| Max with all event filters on | 200 | 15,220 px | 10.6 | 39.0 |

About 18.7 cards fit across 1440 px and 4.9 across 390 px.

**UNVERIFIED, and it makes these figures a floor:** the topo label
`Published 1965` is 14 monospace characters. At the 0.6 em advance of JetBrains
Mono (the configured font, `frontend/tailwind.config.js:28`) that is about 76 px
at 9 px and 84 px at 10 px, wider than the 64 px thumbnail, so each topo card
would add roughly 12 px (desktop) or 20 px (mobile). Not rendered, so not
measured. Card height was not derived either.

### A4. Thumbnail cost

- **Where the URL comes from.** At ingest, the first of the STAC assets `rendered_preview`, `thumbnail`, `overview` (`backend/app/services/stac.py:1188-1198`). Locally every stored thumbnail is a Planetary Computer `rendered_preview` (`queries/08_thumbnails.sql`): 3,169 of 3,169.
- **URL shape.** `https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png?collection=…&item=…&assets=…` and the list endpoint appends `max_size=128` (`backend/app/api/v1/imagery.py:143`, `:150-162`).
- **Who serves it.** Planetary Computer's data API, straight to the browser. Not the Plotline API, not Titiler.
- **Signing.** None. `rendered_preview` URLs are skipped by the signer (`imagery.py:224-228`, `:271-272`). The URL carries no token, so it is stable between list calls.
- **Caching.** Measured on one request per source: `Cache-Control: public, max-age=3600`, `x-cache: CONFIG_NOCACHE`. Sizes 21 KB (Landsat), 39 KB (NAIP), 52 KB (Sentinel-2). 0.9–1.9 s each from this machine, cold.
- **No thumbnail.** All topo cards (324 of 324) and 3 NAIP cards have none and render a placeholder with the year (`Timeline.tsx:663-674`). A failed image falls back to the same placeholder (`:661`).
- **Lazy loading.** Native `loading="lazy"` and `decoding="async"` on every image (`Timeline.tsx:659-660`).
- **Virtualization.** None. Every card is a mounted Framer Motion `layout` element (`Timeline.tsx:619-625`, `:722-727`).
- **Throttling.** None on thumbnails. The only request control near the strip is the 250 ms warmup debounce (`frontend/src/utils/warmup.ts:5`).

**Requests on first render**

| Parcel | Cards with a thumbnail (upper bound) | Lower bound |
|---|---|---|
| Median (69 cards, 7 topo) | 62 | The cards in view: up to 19 at 1440 px, 5 at 390 px |
| Max (73 cards) | 65 | same |

The real number sits between the bounds and depends on the browser's lazy-load
distance. It was not measured and is not estimated. One thing to check in a
browser: on load the strip smooth-scrolls from the oldest card to the
auto-selected latest NAIP card (`ExplorePage.tsx:105-118`,
`Timeline.tsx:229-242`), passing every card on the way. That may trigger every
lazy image. UNVERIFIED.

### A5. Behaviour a redesign must preserve

**Loading and in-progress**

- "Processing" is: imagery loading, or status `queued` / `processing`, or a request id with no status yet and no cards (`Timeline.tsx:331-337`).
- Header shows a pulsing dot and per-source progress text such as `Landsat (43) · Loading NAIP...` (`Timeline.tsx:58-71`, `:385-394`). That block is `hidden md:flex` (`:384`): **mobile shows no header progress**.
- Five skeleton cards while processing with zero cards (`Timeline.tsx:516-538`).
- Cards appear as sources finish, animated in (`Timeline.tsx:557`, `:622-625`).

**Failed, complete-with-zero, no data**

| State | Rendering | File:line |
|---|---|---|
| Run failed, no cards | Red message with the run's `error_message` and "Refresh the page to try again." | `Timeline.tsx:504-514` |
| Run failed, some cards | Nothing in the timeline. The panel says "Timeline failed". | `ParcelInfo.tsx:248-257` |
| Run complete or partial, zero cards | "No historical imagery found for this location." | `Timeline.tsx:340`, `:496-502` |
| Imagery list request failed | Red banner above the timeline | `ExplorePage.tsx:297-305` |
| Trigger `POST` failed | Red banner "Could not start timeline" | `ExplorePage.tsx:306-310` |
| `partial` run | Treated as delivered, never as failed | `frontend/src/utils/timelineStatus.ts:14-21` |

**Per source, the strip does not distinguish failed from zero from no data.**
A source with no cards simply has no filter toggle (`Timeline.tsx:412-413`).
The per-source truth is only in the panel: task rows while running
(`ParcelInfo.tsx:18-61`, `:259-265`) and issue rows afterwards for `failed` or
`skipped` tasks (`ParcelInfo.tsx:65-78`, `:140-142`, `:278-284`).

**Late-arriving imagery**

- Status poll every 2 s, 10 s while erroring, stops at a terminal status or after 45 minutes (`queries.ts:30-37`, `:92-103`).
- Imagery list refetch every 3 s while the run is active (`queries.ts:81-82`, `ExplorePage.tsx:61-65`), plus one refetch 500 ms after delivery (`ExplorePage.tsx:92-97`).
- A deep link with no request id fires `POST /parcels/{id}/timeline` once imagery has loaded (`ExplorePage.tsx:73-90`). The backend returns the existing request or starts a backfill run (`backend/app/api/v1/imagery.py:83-108`).
- List responses are `no-cache` (`imagery.py:294`). React Query default `staleTime` is 5 minutes (`frontend/src/main.tsx:11`).
- Auto-select runs once per parcel, the first time any cards arrive: latest NAIP, else latest card (`ExplorePage.tsx:105-118`). `?snap=` wins over it (`:112`).
- The selected card is scrolled to the centre 250 ms after a selection or an item-count change (`Timeline.tsx:229-242`).

**Keyboard and pointer**

- ArrowLeft / ArrowRight on `document` step through visible imagery cards only, clamp at the ends, respect the source filters, and go through `onSnapshotSelect` so the URL updates (`Timeline.tsx:188-223`).
- Escape exits compare mode (`CompareView.tsx:47-53`).
- Vertical wheel scrolls the strip horizontally on fine pointers (`Timeline.tsx:278-290`). Middle-button drag scrolls it (`:253-275`).
- No keyboard path to event cards. No focus ring: both card types set `focus:outline-none` (`Timeline.tsx:627`, `:729`).

**Held in the URL**

- `/explore/:parcelId` (`frontend/src/router.tsx:15`).
- `?snap=<snapshot id>`, written only on a user selection, applied once on load (`ExplorePage.tsx:121-131`, `:136-150`).
- `location.state.timelineRequestId` after a geocode, not a URL part (`ExplorePage.tsx:49-51`, `queries.ts:150-152`).
- Not in the URL: compare mode and its slots, source filters, event filters, the selected event.

**Source filtering**

- Imagery toggles, in the fixed order topo, NAIP, Landsat, Sentinel-2, only for sources present (`Timeline.tsx:403-429`). The last active one cannot be turned off (`:311`).
- Event toggles Sales, Permits, Other; Sales and Permits on by default (`Timeline.tsx:81-100`, `:143-145`, `:432-455`).
- All filter state is local to `Timeline` and resets on reload.

**Featured locations:** no special-casing in the timeline, panel or explore
page. `/featured/:slug` resolves the slug and redirects to `/explore/:parcelId`
with no state (`frontend/src/pages/FeaturedRedirectPage.tsx:20-22`), so it takes
the deep-link path above. `earliest_snapshot_id` and `latest_snapshot_id` are
served (`backend/app/api/v1/featured.py:40-41`) and not used by the explore page.

## 5. Part B: Panel

### B1. Component map

Top to bottom, desktop. All in `frontend/src/components/ParcelInfo.tsx` unless
another file is named. There are **no tabs, no accordions and no collapse** on
desktop. On mobile the whole panel sits in a three-stop bottom sheet (C1).

| # | Section | File:line | Shows | Fed by |
|---|---|---|---|---|
| 1 | Header | `:168-195` | "Location found", close button that resets the store and goes to `/` (`:126-129`) | n/a |
| 2 | Event detail (mobile position) | `:198-209` | See 9 | store `selectedEvent` |
| 3 | Address | `:216-226` | `normalized_address ?? address`; "New entry" badge when `is_new` | `GET /parcels/{id}` via `useParcelQuery` (`queries.ts:59-68`) or the geocode response |
| 4 | Metadata rows | `:229-241` | Coordinates (6 decimals), Census Tract, Parcel ID. A row with no value is not rendered (`:94-96`) | same |
| 5 | Timeline status | `:244-287` | Failed message, or per-source task rows, or "N items" plus issue rows | `GET /timeline-requests/{id}` |
| 6 | `DemographicsPanel` | `:290-303`, `DemographicsPanel.tsx:36-245` | See below | `GET /parcels/{id}/demographics`, `GET /parcels/{id}/events` |
| 7 | Event detail (desktop position) | `:307-318`, `EventDetail.tsx:11-118` | Type, description, date, sale price, permit type, valuation, details, source | store `selectedEvent`, set by an event card in the strip |
| 8 | Search again | `:321-328` | `SearchInput` | `POST /geocode` via `useGeocodeMutation` |

`ParcelInfo` owns no local state. `DemographicsPanel` owns none either; it
reads `selectedYear` from the store (`DemographicsPanel.tsx:45`). Both
demographics queries are disabled until the run is delivered, or there is no
request id and cards exist (`ParcelInfo.tsx:293-296`).

Inside `DemographicsPanel`, in order (`DemographicsPanel.tsx:142-243`):

| # | Block | File:line | Shows |
|---|---|---|---|
| 6a | Request error rows | `:144-160` | "Could not load demographics / property data: …" |
| 6b | Census failed note | `:163-170` | "Census data unavailable — we'll retry on your next visit." |
| 6c | Not-covered banner | `:171-173`, `demographics/NotCoveredBanner.tsx:17-30` | The task's message naming county and city |
| 6d | Property failed note | `:174-181` | "Property records unavailable — we'll retry…" |
| 6e | Subtitle chips | `:182-197` | First three backend subtitle strings |
| 6f | Sale price history | `:199-204`, `demographics/PriceHistoryChart.tsx:23-113` | Line or single-point chart; subtitle is the backend `appreciation` string |
| 6g | Unsupported-county banner | `:206-211`, `demographics/UnsupportedCountyBanner.tsx:13-36` | "Property records not yet available for X County. Currently supported: …" |
| 6h | Population chart | `:215-219`, `demographics/PopulationChart.tsx:28-91` | Line, all years with a population |
| 6i | Housing chart | `:221-225`, `demographics/HousingChart.tsx:28-110` | Stacked owner / renter / vacant bars, ACS years only (`:33-37`) |
| 6j | Income and home value | `:227-232`, `demographics/IncomeValueChart.tsx:23-114` | Two lines, ACS only, "Nominal dollars" caption (`:50-52`) |
| 6k | Neighbourhood snapshot | `:234`, `demographics/NeighborhoodSnapshot.tsx:9-90` | Latest ACS: median age, rent, year built, income, owner/renter bar |
| 6l | Notes | `:238-242` | Backend `notes` string (tract boundaries, nominal dollars) |

### B2. Stat-card data

All three are **tract-level**: each row carries the `tract_fips` it describes
(`backend/app/schemas/demographics.py:18`).

| Card | Fields | Source years in code | Local first / last year (parcels) |
|---|---|---|---|
| Median home value | `median_home_value`, ACS rows only | ACS 2009, 2012, 2015, 2018, 2021, 2023 (`backend/app/services/census.py:140`, `:153`) | 2012–2023 (23); 2009–2023 (20); 2012–2018 (2); 2009–2018 (1); 2009–2021 (1); none (4) |
| Population | `total_population` | Decennial 2000, 2010, 2020 and all ACS years (`census.py:152-153`) | 2010–2023 (27); 2000–2023 (14); 2009–2023 (8); none (2) |
| Owner-occupied share | `owner_occupied_units` ÷ `occupied_housing_units` | ACS only (`census.py:144-146`) | 2012–2023 (24); 2009–2023 (22); 2015–2023 (2); 2012–2018 (1); none (2) |

Source: `queries/06_census_stat_cards.sql`. Only 14 of 51 local parcels have a
2000 population row, so the mockup's "since 2000" works for population on a
minority and for owner-occupied on none.

**Tract vintages.** Each year is fetched against the tract that contained the
parcel at that year's geography (`census.py:186-200`). The seam is not
reconciled: rows either side describe different areas.

- 22 of 49 local parcels change tract id, always at 2020.
- Stapleton reads 11,430 people in 2018 and 6,848 in 2020. That is a smaller polygon, not a decline.
- The backend handles it by computing every change inside the longest single-tract run and appending ", within current tract boundaries" or ", before the 2020 tract boundary change" (`backend/app/services/demographics.py:205-246`).
- The frontend marks seams with a dashed line and a note (`demographics/chart-constants.ts:34-38`, `demographics/chart-utils.tsx:3-12`).
- For the 22 split parcels, a baseline that stays inside the current tract starts in 2020 or 2021.

**Dollars are nominal.** Stated in the backend notes
(`backend/app/schemas/demographics.py:41-45`), in the home-value subtitle
(`demographics.py:289`) and on the chart (`IncomeValueChart.tsx:50-52`).

**Where change text is computed today: the backend, as prose.**

- `compute_subtitles` (`backend/app/services/demographics.py:249-322`) returns strings such as `Population grew 11% since 2010 (5,142 → 5,705), within current tract boundaries`.
- The frontend does no arithmetic. It picks strings by substring: "population", "home value", "owner" (`DemographicsPanel.tsx:132-140`).
- The owner subtitle only appears when the shift is 3 points or more (`demographics.py:303`).
- Sale appreciation is also backend prose: `"{pct}% since first recorded sale"` (`backend/app/services/property_events.py:204-210`).
- No structured numbers (first year, last year, values, scope) are served for any of them.

**"declined 0%" (L12) is still open.** `direction = "grew" if pct > 0 else "declined"` (`demographics.py:271`) and `"rose" if pct > 0 else "fell"` (`:286`): a change that rounds to 0 reads "declined 0%" or "fell 0%". STATUS.md tracks it at line 169 (queue batch 9). A stat card that copies the rule copies the defect.

**Two data points a headline has to survive**

- Population mixes decennial counts with ACS 5-year estimates in one series (`PopulationChart.tsx:33-37`). Green Valley Ranch: 9,517 (ACS 2018), 14,773 (2020 decennial), 12,383 (ACS 2021).
- Hudson Yards has no home value for 2021 or 2023, and owner-occupied units of 0 out of 487 in 2021. 19 local ACS rows have a null home value.

### B3. Panel states

| Section | Loading | In progress | Failed | Complete with zero | No adapter | Partial data |
|---|---|---|---|---|---|---|
| Page shell | Spinner "Loading parcel..." (`ExplorePage.tsx:181-208`) | n/a | "Parcel not found" + message (`ExplorePage.tsx:166-179`) | n/a | n/a | n/a |
| Address, metadata | Not shown until the parcel loads | n/a | n/a | n/a | n/a | A null tract hides its row (`ParcelInfo.tsx:94-96`) |
| Timeline status | "Searching for historical imagery…" (`ParcelInfo.tsx:266-272`) | One row per source: dot + "loading…", "N items", "failed", "queued", "skipped" or "not covered" (`:18-61`, `:259-265`) | Run failed: red "Timeline failed — …" (`:248-257`). Source failed: issue row "… data unavailable — we'll retry on your next visit." (`:65-71`) | "0 items" (`:275-277`); a source that completed with zero gets no row | Issue row with the task's message "Property data not yet available for X County" (`:70`, `backend/app/tasks/timeline.py:1306`) | A `partial` source task gets no row (`:140-142`). Tracked: STATUS.md:151, NV-33 |
| Demographics body | Pulse skeleton (`DemographicsPanel.tsx:58-66`) | "No census or property data available yet. Data will appear once the timeline finishes processing." (`:97-102`) | Both requests failed: red line (`:72-79`). One failed: red line with the message (`:144-160`). Census task failed: grey note (`:163-170`), or "Couldn't load census records." when nothing else shows (`:103-114`) | "No census or property records found for this address." (`:119-121`) | See next row | Charts plot the years present. No message about missing years |
| Property block | Inside the same skeleton | Same in-progress text | Task failed: grey note (`:174-181`). Request failed: red line (`:152-160`) | **Nothing is rendered.** Silence is the complete-with-zero state | `UnsupportedCountyBanner` from `/events.supported === false` (`:70`, `:206-211`). Address outside the adapter's area: `NotCoveredBanner` from the task's `coverage` (`:171-173`) | Not surfaced |
| Sale price chart | n/a | n/a | n/a | Returns null with no sale prices (`PriceHistoryChart.tsx:28`) | n/a | One sale: a single dot (`:39`, `:52-73`) |
| Population / housing / income charts | n/a | n/a | n/a | Each returns null with no points (`PopulationChart.tsx:40`, `HousingChart.tsx:48`, `IncomeValueChart.tsx:41`) | n/a | Tract seam: dashed line + note. Income/value joins across nulls (`IncomeValueChart.tsx:98`, `:108`) |
| Neighbourhood snapshot | n/a | n/a | n/a | Null with no ACS row (`NeighborhoodSnapshot.tsx:10-12`) | n/a | Items missing from the latest ACS row are skipped (`:23-42`) |

**The availability states have two sources.** "No adapter" is computed by the
events endpoint from the parcel's county and state
(`backend/app/api/v1/events.py:62-63`). "Failed", "not covered" and
"complete with zero" come from the property task on the timeline request
(`backend/app/tasks/timeline.py:1305-1310`, `:1331-1340`, `:1420-1426`,
`:1477-1494`). The panel only has that task when the page knows a request id
(`ParcelInfo.tsx:297-300`). The events response carries no coverage or task
status (`backend/app/schemas/property_events.py:44-52`).

### B4. What the mockup drops

| Current item | Mockup Overview |
|---|---|
| Header "Location found" + close | Present |
| Address | Restyled: large street line, city line below |
| Coordinates, Census Tract, Parcel ID rows | Present, as a collapsible Details block at the bottom |
| "New entry" badge | No place |
| Timeline status: per-source task rows while running | No place |
| Timeline status: "N items" | Restyled: "96 captures · 1937–2026" in the timeline header |
| Per-source issue rows (failed, skipped) | No place |
| "Timeline failed — …" | No place |
| Subtitle chips | Restyled: each stat card's change line |
| Population chart | Restyled: population card with sparkline |
| Housing chart: owner bars | Restyled: owner-occupied card |
| Housing chart: renter and vacant bars | No place |
| Income and home value: home value line | Restyled: home value card |
| Income and home value: income line | No place |
| Neighbourhood snapshot (age, rent, year built, income, owner/renter bar) | No place |
| Sale price history chart and appreciation line | No place |
| Unsupported-county banner | Restyled: the availability banner |
| Not-covered banner | Restyled into the banner, if it gains that state |
| Census-failed and property-failed notes | Restyled into the banner for property; no place for census |
| Tract-seam dashed line and note | No place, except the "· census tract" suffix |
| Selected-year reference line on charts | No place |
| Notes paragraph | No place, except "· nominal" on the home value card |
| Event detail | No place |
| Search-again input in the panel | Moved: the mockup has search in a top bar over the map |
| Loading skeleton, in-progress and empty messages | Not drawn |

Also not drawn in the mockup's timeline: event cards, the three event filter
toggles, and the source badge under each card.

### B5. Identifiers

- **Coordinates:** `latitude`, `longitude`, shown to 6 decimals (`ParcelInfo.tsx:230-234`).
- **Census tract:** the 11-digit FIPS string, shown raw (`ParcelInfo.tsx:235-239`). 49 of 51 local parcels have one; 2 are null.
- **County and state:** `GET /parcels/{id}` returns `county` and `state_fips` (`backend/app/schemas/parcels.py:20-21`), but the hook drops both when it reshapes the response (`queries.ts:39-57`), and the geocode response never had them (`backend/app/schemas/geocode.py:52-73`). The panel sees the county only through the events response (`types/index.ts:180`).
- **Parcel ID:** the internal UUID, `parcels.id` (`ParcelInfo.tsx:240`). That is also what the mockup shows.

**A Plotline "parcel" is a geocoded point, not a county parcel**
(`backend/app/models/parcels.py:31-32`). No adapter looks up a county parcel
number. All five match by street number and name, then by fuzzy address
(`backend/app/services/county_adapters.py:254-258`,
`backend/app/tasks/timeline.py:1437`). A county's number survives only inside
`property_events.raw_data`, which no endpoint serves.

| Adapter | Registry | County's own number, where it appears | Local rows carrying it |
|---|---|---|---|
| Denver, CO | `county_adapters.py:976` | `SCHEDNUM` in permit `raw_data`; permits only, sales return empty (`:245`) | 241 of 241 keyed; 20 blank |
| Adams, CO | `:977` | Not known: no local Adams events. UNVERIFIED | 0 rows |
| District of Columbia | `:978` | `SSL` in sales and permits; it is the sales record id (`:502`, `:536`) | 182 of 182 keyed; 21 blank |
| Santa Clara, CA | `:979` | `ASSESSORS_PARCEL_NUMBER` in San José permit `raw_data` | 1 row, blank |
| New York, NY | `:980` | `block` and `lot` in permit `raw_data` (`:815-816` for sales) | 249 of 249 |

Deriving one number per parcel from those rows does not work
(`queries/10_county_parcel_numbers.sql`). Of the 21 local parcels with events,
5 resolve to exactly one number, 15 to between 2 and 38, and 1 to none. The 30
parcels without events, including 7 in adapter counties, have nothing to derive
from.

## 6. Part C: Shared

### C1. Layout

- Root: `relative w-full h-dvh flex flex-col` (`ExplorePage.tsx:211-218`).
- Map area: `relative flex-1 min-h-0` (`ExplorePage.tsx:219`). It takes whatever the timeline leaves.
- Timeline: in normal flow at the bottom, full width, natural height (`ExplorePage.tsx:296-320`). Strip `minHeight: 96px` (`Timeline.tsx:494`).
- Panel, desktop: `absolute top-0 right-0 h-full w-80`, 320 px, over the map area only (`ParcelInfo.tsx:164`). Content scrolls inside it (`:212-214`).
- The panel width is hard-coded in two map controls: recenter button `md:right-[21rem]` (`MapView.tsx:226`) and info chip `md:left-[calc(50%-10rem)]` (`MapView.tsx:235`, `:245`).
- Breakpoint: one, 768 px. `useIsMobile` is `!(min-width: 768px)` (`frontend/src/hooks/useMediaQuery.ts:18-20`) and Tailwind `md:`.
- Open and close, desktop: there is no toggle. The panel slides in on mount (`ParcelInfo.tsx:153-160`). Its X leaves the page.
- Mobile: the panel renders inside `MobileBottomSheet` (`ExplorePage.tsx:278-293`). Stops: closed (44 px handle), half, full; height `min(85%, 100% − 60px)` (`MobileBottomSheet.tsx:10-12`, `:47-60`, `:162`). It starts closed, resets on a new parcel (`:98-105`), opens fully when an event is selected and returns when it is cleared (`:78-96`). It sits inside the map area, so the timeline stays visible below it.
- Mobile timeline: no status text (`Timeline.tsx:384`), filter row scrolls sideways under a fade (`:400-401`, `:457-464`), Compare is icon-only (`:483`), labels are 10 px.
- Compare mode: the panel and the sheet are not rendered at all (`ExplorePage.tsx:265`, `:278`).

### C2. Styling

- **Approach:** Tailwind 3 utility classes inline in JSX. No CSS modules, no component library.
- **Tokens:** `frontend/tailwind.config.js:7-22` (navy 950–600, amber 400–600), fonts `:26-29` (Inter, JetBrains Mono, loaded from Google Fonts in `frontend/index.html:29-35`).
- **Global CSS:** `frontend/src/index.css`: MapLibre overrides (`:23-48`), `.data-label`, `.data-value`, `.scrollbar-none` (`:50-67`).
- **Colours outside the tokens:** chart hex values in `demographics/chart-constants.ts:3-14`; event type classes in `frontend/src/constants.ts:34-80`; marker `#f59e0b` in `MapView.tsx:125` and `CompareView.tsx:118`; a fade gradient `rgba(8,13,26,0.95)` in `Timeline.tsx:462`.
- **Per-source colour mapping: exists, in one place.** `SOURCE_COLORS` in `Timeline.tsx:32-37`: NAIP emerald-600, Landsat blue-700, Sentinel-2 violet-700, USGS topo amber-700, each as a background and text class pair. It is private to `Timeline.tsx` and has no hex form, so an SVG or canvas axis cannot use it as is. Labels are in `constants.ts:12-19`. The mockup's hues match; its label "Historic" does not ("USGS Topo" today).

**Files a restyle would touch**

| Surface | Files |
|---|---|
| Timeline | `components/Timeline.tsx`, `constants.ts`, `pages/ExplorePage.tsx` (`:296-320`), `components/MapView.tsx` (info chip, if its text moves to the timeline header), `tailwind.config.js`, `index.css` |
| Panel | `components/ParcelInfo.tsx`, `components/DemographicsPanel.tsx`, all eight files in `components/demographics/`, `components/EventDetail.tsx`, `components/MobileBottomSheet.tsx`, `components/SearchInput.tsx` (if search moves), `components/MapView.tsx` (`:226`, `:235`, `:245`, if the width changes) |
| Tests that assert on current copy | `components/ParcelInfo.test.tsx`, `components/DemographicsPanel.test.tsx`, `components/demographics/HousingChart.test.tsx` |

### C3. Test coverage

Run result: 7 files, 19 passed, 1 expected failure, none changed.

| Test file | Asserts |
|---|---|
| `components/DemographicsPanel.test.tsx:43-64` | Property complete-with-zero shows no "unavailable" or "retry" text; uses the notes paragraph as the "populated" marker |
| `:70-88` | Property task failed shows "Property records unavailable" and the retry line |
| `:98-124` | `not_covered` shows the task's message and none of: unavailable, retry, "no … records found", "could not load" |
| `:136-155` | Queued tasks show "Data will appear once the timeline finishes" and not the empty or failed text |
| `components/ParcelInfo.test.tsx:44-50` | A failed property source shows an issue row after the run completes |
| `:52-61` | Complete-with-zero shows no issue row |
| `:74-81` | A `partial` run is not rendered as "Timeline failed" |
| `:83-87` | A `partial` run enables the demographics request |
| `components/demographics/HousingChart.test.tsx:38-50` | The housing chart plots exactly the ACS years |
| `:63-73` | Expected failure: decennial years should appear (H1) |
| `test/types.contract.test.ts` | TS types match captured API payloads, enforced by `tsc` |
| `SearchBar`, `SearchInput`, `useAddressAutocomplete` tests | Geocode race and autocomplete debounce; not timeline or panel behaviour |

**No tests exist for:** `Timeline`, `SnapshotCard`, `EventCard`, `MapView`,
`CompareView`, `MobileBottomSheet`, `EventDetail`, `ExplorePage`, the store,
`hooks/queries.ts`, `applyImageryLayer`, `warmup`, and every chart except the
housing chart.

**A5 behaviours with no test:** all of them. Loading and skeleton, failed and
empty strip messages, the imagery and trigger error banners, polling and
refetch, auto-select, `?snap=`, arrow keys, wheel and drag scrolling, source and
event filters, compare slots.

**B3 behaviours with no test:** the unsupported-county banner, both request
failure branches, census-failed rendering, the loading skeleton, the plain
"no records found" empty state, tract-seam rendering, per-source task rows
while running, and the "Timeline failed" message.

## 7. Part D: Candidate fit

Assessment only. Size: S is under a day, M a few days, L a week or more.

| | Candidate | Files | Needs that do not exist yet | Puts at risk | Size | Assessment |
|---|---|---|---|---|---|---|
| **a** | One lane per source | `Timeline.tsx` (or a new axis component beside it), `constants.ts`, `tailwind.config.js` | Hex colour per source (C2). A date-to-pixel scale. A decision on where event cards go: a fifth lane, or nowhere | Filter semantics (hide a lane or dim it; the "last one stays on" rule, `Timeline.tsx:311`). Arrow-key order, which is by date across sources today (`:177`, `:188-196`). Height on mobile above the bottom sheet | M | **Better than a single line.** It removes the 11 same-day overlaps and thins the densest stretch from 3 ticks a year to 1 per lane. At 1440 px a full 1885–2026 axis gives 9.9 px per year; at 390 px, 2.5 px. Lanes do not fix 390 px |
| **b** | Draggable bracket for the visible stretch | `Timeline.tsx`, new axis component | A scroll-position-to-date mapping. The strip is evenly spaced by card; the axis is linear in time. Needs card offsets and a scroll listener; scroll position is a bare ref today (`:146`) | The auto-centre effect, which smooth-scrolls 250 ms after any selection or count change (`:229-242`) and would fight a drag. Wheel and middle-drag handlers (`:245-305`). Framer `layout` shifts while filters animate. Lazy thumbnails loading in bulk during a drag | M–L | **Weakest of the axis ideas.** The bracket's width swings wildly: 19 visible cards are about 100 years in the topo era and 6 years after 2015 (about 60 px at 1440, 15 px at 390). Suggest a display-only bracket first, and let (c) do the navigating |
| **c** | Pointer snaps to nearest capture | `Timeline.tsx`, new axis component | A sorted (date, id) list and a nearest lookup: small. A hover-versus-commit distinction, which is new state; today selection is the only state (`store.ts:13`) | Every selection re-adds the raster layer and requests tiles through a proxy with no server-side tile cache (`applyImageryLayer.ts:55-122`, `backend/app/api/v1/imagery.py:600-605`; the browser keeps a tile for a day, `:458`), rewrites `?snap=`, and re-centres the strip. Scrubbing must not select per hop. Compare-mode slot rules (`Timeline.tsx:356-368`). Filters must limit what it snaps to | S for the snap, M with hover/commit | **Right shape, and necessary:** ticks are 1–7 px apart after 2015, too small for hit targets. Commit on click or release; hover shows a label only |
| **d** | Stack Sentinel-2 quarters into one card per year | n/a | n/a | n/a | n/a | **Wrong as written: the premise is gone.** Sentinel-2 is already one card per year. What fills the strip is Landsat (43 of 69) and, where they exist, event cards (up to 99). A better shape is one card per year across sources, expandable: about 69 → 50 on a median parcel. That is M and puts `?snap=` to a hidden card, compare slots, arrow keys and selection highlight at risk. Deciding where event cards live removes more length than any stacking |
| **e** | Stat cards at the top of the panel | `ParcelInfo.tsx`, `DemographicsPanel.tsx`, a new card component, the three charts they replace, `chart-constants.ts`, both panel test files | Structured change numbers (first year, last year, values, scope); today only prose strings exist (B2). An owner-occupied value before 2009. A rule for baselines that cross a tract seam. No new chart dependency: Recharts is already there | Every `DemographicsPanel` state in B3. The complete-with-zero versus failed distinction the tests pin. The selected-year link between timeline and charts. The "nominal" label. The "declined 0%" rule if it is copied into the frontend. `DemographicsPanel.test.tsx:53-59` uses the notes paragraph as its "populated" marker | M; L if the endpoint gains structured fields | **Feasible from today's response.** Recommend the endpoint return the numbers, so the seam logic stays in one place (`demographics.py:222-246`). Each card needs a no-data state: 4 local parcels have no home value, 2 have nothing |
| **f** | One availability banner for no-adapter, failed, zero-records | `DemographicsPanel.tsx`, `NotCoveredBanner.tsx`, `UnsupportedCountyBanner.tsx`, `ParcelInfo.tsx` (issue rows repeat the same messages), both panel test files | One source of truth. Today it is split between `/events.supported` and the timeline task, and the task is not always on the page (B3). A target for the mockup's "See coverage" link: no such page or route exists (`router.tsx:9-20`) | The rule that complete-with-zero is not failed. Today zero records is deliberate silence and tests assert the absence of text (`DemographicsPanel.test.tsx:43-64`); a banner for zero changes those tests | S for the component, M with a status field on `/events` | **Good idea, but it is five states, not three:** add not-covered (the city keeps its own records) and partial (some county queries failed, not surfaced today), plus in-progress. The mockup's own example is wrong for this codebase: Denver has an adapter |
| **g** | Details block: coordinates, tract, county parcel identifier | `ParcelInfo.tsx:94-104`, `:229-241` | The county parcel identifier. It is not a column, not served, and not derivable from stored rows (B5). Getting one means a parcel-polygon or assessor lookup per county: a new data source | Rows with no value are hidden today (`ParcelInfo.tsx:94-96`); 2 local parcels have no tract. Mobile sheet height | S for coordinates, tract and UUID with a collapse. **L and a new feature** for a county number | **Split it.** Restyle the three existing rows now. The county number is not a restyle. A readable tract ("Tract 41.07, Denver County") is cheap: the county is already in `GET /parcels/{id}` and only dropped by the hook (`queries.ts:39-57`) |

## 8. Surprises

Flagged, not investigated.

1. **Two fixture-looking parcels in the local database.** `11111111-2222-3333-4444-555555555555` (1600 Pennsylvania Ave NW) and `22222222-3333-4444-5555-666666666666` (Great Bend, KS), created 2026-08-28, null county and tract, with 71 and 66 imagery cards. They are in every local count above.
2. **Arrow keys are captured for the whole page.** The listener is on `document` and calls `preventDefault` with no check of the event target (`Timeline.tsx:199-223`). Read from code: left and right arrows inside the panel's search box would move the timeline, not the caret. Not reproduced.
3. **Leaving compare mode leaves nothing selected.** Entering clears `selectedSnapshot` (`store.ts:32`); nothing restores it; auto-select is one-shot (`ExplorePage.tsx:107-110`). `?snap=` stays in the URL. Not reproduced.
4. **Arrow keys still select in compare mode** (`Timeline.tsx:199-218` has no compare check), setting a selection and `?snap=` that no visible map shows.
5. **Classes that match nothing.** `scrollbar-thin scrollbar-thumb-navy-700 scrollbar-track-transparent` (`Timeline.tsx:493`, `DemographicsPanel.tsx:143`): no scrollbar plugin is installed (`tailwind.config.js:46`). `bg-navy-850` (`Timeline.tsx:737`): no such token (`tailwind.config.js:9-15`); an inline style covers it (`:739`).
6. **The imagery list sends signed blob URLs the frontend never reads.** `cog_url` and `additional_cog_urls` carry SAS tokens to the browser; the frontend uses only the array's length (A2). Each list call signs them (`backend/app/api/v1/imagery.py:218-237`).
7. **A real 0% owner-occupied is treated as missing.** `if s.owner_occupied_units and …` (`backend/app/services/demographics.py:296`) and the truthiness test at `NeighborhoodSnapshot.tsx:15`. Hudson Yards 2021 is 0 of 487.
8. **Complete-with-zero wording for "not asked".** "No census or property records found for this address." (`DemographicsPanel.tsx:119-121`) is also what renders when both requests are still disabled and no task status is known. Read from code, not reproduced.
9. **Unsupported banner with no county** reads "…not yet available for this County." (`UnsupportedCountyBanner.tsx:28-32`).
10. **Auto-select can settle on the wrong card during a live run.** It fires on the first non-empty batch (`ExplorePage.tsx:105-118`); if Landsat lands before NAIP, the latest Landsat stays selected.
11. **Stale comments from the quarterly era.** `backend/app/api/v1/imagery.py:214` ("a parcel can have 80+ URLs (e.g. Rodanthe with full Sentinel-2 stack)") and `:664` ("one session warms ~80 snapshots"). Rodanthe has 64 cards locally. Code wins.
12. **H1 disagrees with itself.** `HousingChart.test.tsx:52-63` says H1's decennial half is open and expects failure. STATUS.md:129 lists H1 in the resolved table with two commits.
13. **Navy Yard's events span 38 different DC lots** (`queries/10_county_parcel_numbers.sql`). Possibly correct for a district-sized address; possibly the address match is loose.
14. **The mockup's data does not match what this code produces.** It shows 96 captures and cards three months apart (Nov 2022, Feb 2023, May 2023 …). Current code yields at most 3 cards a year, and local parcels top out at 73.

## 9. Open questions

1. **Where did the mockup's data come from?** If production still serves quarterly Sentinel-2 rows, P1 and candidate (d) need re-measuring there. STATUS.md:216 records the fleet at 12 or fewer Sentinel-2 cards per parcel after 2026-08-25; this session could not check production.
2. **Where do property events go?** The mockup shows no event cards, no event filters and no event detail. They are the longest part of the longest strips. Keep them in the strip, move them to an axis lane, or move them to the panel?
3. **Owner-occupied baseline.** Accept "since 2009" or "since 2012" per parcel, or add tenure to the decennial fetch? The second is a backend and backfill change, not a restyle.
4. **Baselines across the 2020 tract seam.** For the 22 split parcels, show a short in-tract change ("since 2021"), show the long one with a caveat, or show no change line?
5. **Who computes the stat-card numbers?** The frontend from snapshots, or the existing endpoint with new structured fields?
6. **The "See coverage" link.** What should it open? Nothing exists to link to.
7. **Zero records.** Today it is deliberate silence. Should the banner say something for it?
8. **What happens to everything in B4 marked "no place"?** A second tab, a "more" section, or removal? This decides whether the selected-year link survives.
9. **Mobile.** The mockup is desktop only. Does the bottom sheet stay, and where does search go?
10. **Topo on a linear axis.** Tick at 1 January of the publication year as stored, or a decade-wide band? And is the label "Historic" or "USGS Topo"?
