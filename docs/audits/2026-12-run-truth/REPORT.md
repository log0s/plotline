# Runs report the truth: queue batches 7 and 9

2026-12-26. Branch `batch-7a-run-truth`, cut from `main` at `163a943`.
Fourteen commits: thirteen of code and the docs commit that adds this file.
**Not merged, not pushed, not deployed.** Production was read, not written.

*Later (2026-12-26): merged and deployed as `faf6851`. Steps 1 and 2 below
were run that evening under the owner's one-time authorization: 2 rows
changed, and 14 parcels requeued, 14 complete and 0 failed. Step 2 was run
one parcel at a time, not as the single command written below. Record:
`WRITES.md`. The owner's calls on RT-1 to RT-8 are in STATUS.md.*

*Later (2026-12-26, batch 8): RT-1 is fixed in `715a5d9` (the API's field,
`refresh_request_id`) and `6387005` (the page), and RT-5 in `6ed473f`,
on branch `batch-8-explore-states`: not merged, not pushed, not deployed
(STATUS.md RT-1, RT-5; `../2026-12-explore-states/REPORT.md`).*

*Later (2026-12-27): batch 8 is merged and deployed as `6a0e9b4`.*

Items: NV-08, NV-09, NV-10, NV-11, NV-12, NV-14's filter, TM-7, L12-sub,
NV-22, FV-6, NORM-40.

## Read this first

1. **Every item is built, each with a test that fails when its fix is
   removed.** 1,158 backend tests pass with the whole repository mounted and
   the Postgres tests on; 1 skips (`GIT_SHA=dev`). `ruff` and `mypy` are clean.
2. **Two steps are yours after the deploy:** one `UPDATE` of 2 rows, and an
   optional topo requeue of 14 parcels. Both are under "Steps for you".
3. **NV-12's 14 rows are not rewritten by the fix.** Each is replaced by that
   parcel's next topo run on the new worker. A visit starts one. The requeue
   starts all 14.
4. **Four deviations need your eye:** NV-08 goes further than the finding,
   NV-10's 503 is narrower than "no row could be signed", the `UPDATE` covers
   2 rows and not 1, and UR-S7, TA-1, TA-4 and TA-7 are not built.
5. **Between this deploy and batch 8 a visitor sees one new thing:** a red
   "Could not load imagery" line when the signer is down for a parcel that
   has only NAIP or Sentinel-2 rows. Details under NV-10.

## Commits

| Commit | Item |
|---|---|
| `b8b149d` | NV-08: a search follows the parcel's full run |
| `b09e8d0` | NV-08: and the finished run under any retry |
| `772ca60` | NV-09 |
| `df43265` | NV-10 |
| `e369056` | TM-7 |
| `a42c2ca` | NV-14's filter |
| `f293473` | NV-12: a success clears the failed whole-source row |
| `9f99126` | NV-12: the retry limit |
| `0eba405` | NV-11 |
| `92b13ba` | L12-sub |
| `299d5e5` | NV-22 |
| `eab2b5f` | NORM-40 |
| `0e53907` | FV-6 |

## Per item

"Removed" means the named line or lines were taken out, the tests were run,
and the fix was put back. Every result below was run, not reasoned.

### 1. NV-08: the page follows the parcel's finished full run

**What changed.** `imagery.start_backfill_if_due` starts a backfill when one
is due and returns the run the page should follow. `POST /geocode` and
`POST /parcels/{id}/timeline` both answer with that run's id.

- A parcel with a finished full run (`complete` or `partial`) is followed
  through that run, whatever was started on top of it: a scoped backfill, a
  full-scope backfill, or a requeue already in flight.
- Only a parcel with nothing finished is followed through a run in flight.

`b8b149d` covers the scoped backfill, which is the case the finding names.
`b09e8d0` covers the other two. They failed the same way: the page said
"Timeline failed" and asked for no records, on a parcel that still served
all of them.

**Tests.** `test_imagery.py`, "The run a page follows": the scoped case, the
full-scope case, a full run in flight over a finished one (as a backfill and
as a heal), a first run in flight, and the trigger route.
`test_geocode.py::test_geocode_answers_with_the_full_run_when_a_scoped_backfill_starts`.

| Removed | Result |
|---|---|
| Return the backfill when it was queued | 4 fail: scoped, full-scope, trigger route, geocode route |
| Follow `current` when it is in flight | 2 fail: in flight as backfill, in flight as heal |

### 2. NV-09: every attempted source failed is `failed`

**What changed.** `aggregate_request_status` leaves skipped tasks out of the
count. Five failed and one skipped is `failed`. Skipped is still not a
failure: one skipped beside five complete is `complete`.

**Test.** `test_a_request_whose_every_attempted_source_failed_is_failed`.
Removed: fails, `'partial' != 'failed'`.

**Production.** No `partial` request has this shape today (0 of 1,717
requests). Nothing to requeue.

### 3. NV-10: the list says when rows are withheld

**What changed.** `GET /parcels/{id}/imagery`:

- **503** with `Retry-After: 30` when the parcel has rows, at least one could
  not be signed, and none is left to list. The body's `detail` is "This
  location has imagery, but it could not be prepared for viewing right now.
  Please try again shortly."
- **200** otherwise, with a new field `withheld`: how many rows were left
  out. It is 0 when everything signed.

**What today's page does with each, until batch 8.**

| Answer | What a visitor sees today |
|---|---|
| 503 | The page asks three more times, about 7 seconds in all. Then a red line: "Could not load imagery: This location has imagery, but it could not be prepared for viewing right now. Please try again shortly." Under it the strip still says "No historical imagery found for this location", which is NV-31. Polling stops. On a link opened directly, the page also skips its trigger call, so no backfill starts on that visit. A reload asks again. |
| 200, `withheld` above 0 | Nothing new. The hook keeps `snapshots` and drops the rest of the body, so the withheld years are missing from the strip with no notice, as they are now. |
| 200, `withheld` 0 | No change. |

Before this batch the 503 case answered 200 with an empty list, and the page
said only "No historical imagery found".

**Tests.** `test_list_imagery_is_503_when_nothing_could_be_signed`,
`..._serves_what_needs_no_signature_and_counts_the_rest`,
`..._withholds_nothing_when_everything_signs`, and
`..._omits_snapshots_it_cannot_sign` now asserts the count.

| Removed | Result |
|---|---|
| The `raise` | The 503 test fails: 200 |
| The count | 3 fail |

### 4. TM-7: a mosaic's tiles keep their numbers

**What changed.** The list returns one entry for every stored tile of a
mosaic and puts `null` where one could not be signed. Position N in the list
is `?cog=N` at the proxy again. The row is listed and is not counted in
`withheld`. The proxy signs that tile itself when asked.

**Test.** `test_a_mosaic_tile_the_list_cannot_sign_keeps_its_number` asks the
list, then the proxy for each position. Removed: fails, the tile asked for
at position 1 is not the stored one (`b.tif` against `c.tif`).

### 5. NV-11: a failed imagery task is asked again

**What changed.** The page trigger reads task rows as well as the ledger. An
imagery source (NAIP, Landsat, Sentinel-2, topo) whose latest task for the
parcel ended `failed` gets a scoped backfill, after the cooldown and inside
NV-12's limit. It needs no clearing: the next task that completes is the
latest one. A task the janitor failed is covered the same way.

**What ends where, after this batch.**

| End state | What asks again |
|---|---|
| Imagery task `failed`, ledger rows kept | The ledger and the task row |
| Imagery task `failed`, ledger rows rolled back | The task row (new) |
| Imagery task complete, some years `failed` | The ledger |
| Census task `failed` | The census trigger |
| Property task `failed` or `partial` | The property trigger |
| Request `failed` | The next visit, with a fresh full run (STATUS RT-3) |
| Three failed runs in a row | Nothing by itself. This is the limit you asked for. The operator's requeue does. |

**Tests.** Four in `test_imagery.py`, "A failed imagery task is asked again",
one per source for the first. `test_year_ledger.py::test_a_source_whose_save_failed_is_asked_again`
runs the real fetch with the save raising, checks the ledger is empty and
the task is `failed`, then asks the trigger.

| Removed | Result |
|---|---|
| The trigger | 6 fail, the end-to-end test among them |
| Its limit | 2 fail |

**Production.** No parcel's latest imagery task is `failed` (175 of 175
complete for each of the four sources). Nothing to requeue.

### 6. NV-12: a success clears the failure, and a failure has a limit

**What changed, first half (`f293473`).** A topo search that answers with
sheets records the whole-source key `*` as `ok`, in the transaction that
writes the cards. It also replaces a stale `absent` or `indeterminate` row.

**What changed, second half (`9f99126`).** `ledger.FAILED_RETRY_LIMIT = 3`.

- A ledger group carries `failed_streak`: how many runs in a row, counted
  back from the latest, recorded `failed`. At 3 it is exhausted and
  `is_retryable` says no.
- `ledger.failed_task_streaks` counts the same on task rows. The census,
  property and missing-topo triggers stop at 3. `skipped` is not counted.
- A run that succeeds resets the count.
- `ledger_gaps.py` shows an exhausted group as `exhausted`, not `retry`.
  `requeue_parcels.py --from-ledger --include-exhausted` selects it. Naming a
  parcel without `--from-ledger` runs it whatever the ledger says.

Why 3: each run already retries its own requests, and runs are at least six
hours apart, so three is a dozen or so refusals over twelve hours or more.

**Tests.** `test_year_ledger.py::test_a_topo_search_that_answers_clears_the_one_that_failed`.
`test_ledger_selection.py`: three failed runs, the streak's direction, the
task streaks. `test_imagery.py`, "A failed source has a retry limit": the
property, census, missing-topo and ledger triggers.
`test_requeue_parcels.py` and `test_ledger_gaps.py`: one each.

| Removed | Result |
|---|---|
| `ledger.record(whole, "ok")` | The topo test fails: `'failed' == 'ok'` |
| The streak check in `is_retryable` | 3 fail |
| Count every failed row, not the latest run of them | 1 fails |
| Stop the task streak at a good run | 2 fail |
| `may_retry("property")` | 2 fail |
| `may_retry("census")` | 1 fails |
| `may_retry("usgs_topo")` | 1 fails |
| Pass `include_exhausted` through the requeue | 1 fails |
| `exhausted` in the gaps report | 1 fails |

The streak query was also checked on local Postgres against a count made in
Python: 0 differences over 4,107 groups.

**Production, read at 21:33Z.**

| Count | What |
|---|---|
| 14 | Parcels whose latest `*` topo row is `failed` / `stac_5xx` under a later completed topo task. All 14 serve 4 to 8 topo cards. |
| 12 | Of those, with one failed row in a row |
| 2 | With two: `189ff067`, `742fc436` |
| 8 | Of the 14, failed in the topo requeue of 18:33Z to 19:29Z. 5 more failed earlier on 2026-12-26 UTC, 1 on 2026-09-07. |
| 0 | Groups or tasks at the limit of 3, for any source |

**Does the fix clear those rows by itself?** On each parcel's next topo run,
yes. Not before, and not without the new worker.

- The fix rewrites no stored row.
- After the deploy, a visit to one of the 14 starts a topo-only backfill once
  six hours have passed since its last topo run (the last was 20:52Z). If TNM
  answers with sheets, `*` becomes `ok` and the loop is over for that parcel.
- A parcel nobody visits keeps its row. The row does nothing until a visit.
- Two parcels are one failed search from the limit although both have
  completed since, because the completions wrote no `*` row.

So a step from you is not required, and I recommend it: step 2 below clears
all 14 at once and removes the risk on the two.

### 7. NV-14: the filter

**What changed.** `latest_outcomes(parcel_id=...)` puts the parcel in the
query. Every window is partitioned by parcel, so the rows that win do not
change. The docstring that said otherwise is corrected.

**Test.** `test_one_parcel_is_asked_for_in_the_query_and_ranks_as_the_fleet_does`
compares the narrowed result with the fleet's rows for that parcel and reads
the SQL sent. Removed: fails, no statement names the parcel.

**Measured locally**, 19,046 ledger rows: 52 ms for the fleet's 4,107 groups,
2.6 ms for one parcel's 88. NV-12's streak column then took the fleet read to
97 ms. Only the report and the operator's requeue make that read.

### 8. The wording items

**L12-sub (`92b13ba`).** Both trend sentences say "held steady" when the
rounded change is zero: "Population held steady since 2010 (5,000 → 5,020)".
Tests: two parametrised tests in `test_census.py`, nine cases. Removed: the 5
zero cases fail.

**NV-22 (`299d5e5`).** Two snapshots share a geography when state and tract
code match, in states where the parent changed by recode alone. That is
Connecticut. `09009157100` to `09170157100` is one run and the sentence runs
to 2023. Each snapshot in the response also carries `geography`, the value
compared, so the charts can use the same rule. Tests: four in
`test_census.py`.

| Removed | Result |
|---|---|
| The recode rule | 2 fail: "before the 2023 tract boundary change" comes back |
| The rule's limit to Connecticut | 1 fails |
| Serve `tract_fips` as `geography` | 1 fails |

Production holds no parcel in Connecticut.

**FV-6 (`0e53907`).** Three sentences changed:

| Where | Was | Is |
|---|---|---|
| `seed_featured.py`, `key_stat` | Population grew thousands of percent since 2000 | Population more than doubled since 2010 |
| `seed_featured.py`, description | ...alongside Census data back to 2000 on the population growth. | ...alongside Census data from 2010 on the population growth. |
| `README.md:28` | the same sentence | the same change |

The new `key_stat` is what the page states itself. Production's parcel holds
census rows for 2010 to 2023: 6,962 people in 2010, 14,568 in 2023. Tests:
`test_featured.py::test_no_featured_copy_claims_census_data_from_2000` and
`::test_the_readme_blurb_makes_the_same_census_claim_as_the_seed`. Removed:
both fail. The second needs the README mounted, so it skips in the compose
container and runs in CI.

**NORM-40 (`eab2b5f`).** `scripts/featured_naip_copy_2026-08-13.sql` is
deleted. The guard `test_no_imagery_snapshots_references.py` now walks
`*.sql` as well as `*.py`. With the file restored the guard fails and names
it.

## What batch 8 must handle

1. **`POST /geocode` and `POST /parcels/{id}/timeline`: the id is the
   finished run's.** For a parcel with a finished full run the id is that
   run's, even while a backfill or a requeue runs above it. Its status is
   `complete` or `partial`, so the page loads once and does not poll. What
   the retry adds shows on the next load. If the page should show it sooner,
   it needs a second id in these two answers; that is not built (STATUS RT-1).
2. **`GET /parcels/{id}/imagery` can answer 503**, with `Retry-After: 30`
   and a `detail` sentence. It means "this place has imagery and it cannot be
   shown right now". The page must not show "No historical imagery found"
   beside it, and should not skip the trigger call because of it.
3. **`ImageryListResponse.withheld`**, an integer, 0 when nothing was left
   out. The hook returns `data.snapshots` and discards it. The type in
   `types/index.ts` and the captured fixtures do not have it.
4. **`additional_cog_urls` entries can be `null`.** The type is
   `(string | null)[] | null`. `applyImageryLayer.ts` numbers by position and
   does not read the values, which is still right. Nothing may filter the
   list before numbering.
5. **A request can be `failed` beside skipped tasks.** Every attempted source
   failed and the rest skipped is now `failed`, not `partial`. The task list
   then holds `failed` and `skipped` rows together.
6. **`CensusSnapshot.geography`**, a string on every snapshot. Two rows
   describe the same area exactly when it matches. `findTractBreakYears`
   (`chart-constants.ts:36`) compares `tract_fips` and still marks 2023 for a
   Connecticut parcel: compare `geography`. The type and the three
   demographics fixtures need the field (STATUS RT-5).
7. **Subtitles can say "held steady"** where they said "grew" or "declined"
   with a number. Nothing parses them today.

Not changed: every other field and status of these routes, and the tile
proxy's answers.

## Steps for you, after the merge and the deploy

Step 0 for both: `fly image show -a plotline-worker` shows the merge's SHA on
both machines.

### Step 1. The featured `UPDATE`

**Count: 2 rows of `featured_locations`**, `stapleton-central-park` and
`green-valley-ranch`. Counted in production at 21:33Z. The parcels' coverage
was read the same hour and matches the new text: NAIP 2011 to 2023 (7 years
each), Landsat from 1984, topo from 1890, census from 2010.

It is 2 and not 1 because the deleted script's own second step never ran in
production. Read today:

| Slug | Live now | After |
|---|---|---|
| `green-valley-ranch`, `key_stat` | Population grew thousands of percent since 2000 | Population more than doubled since 2010 |
| `green-valley-ranch`, description | The August text: "...NAIP imagery shows the rapid development of subdivisions, schools, and commercial centers that now house tens of thousands." | The seed's, below |
| `stapleton-central-park`, description | "...NAIP imagery from 2003 shows demolition; by 2023, it's a dense neighborhood." (T6) | The seed's, below |
| `stapleton-central-park`, `key_stat` | Former airport site, 4,700-acre master-planned community | The same |

The statement, with the text it writes:

```sql
UPDATE featured_locations AS f
SET key_stat = v.key_stat, description = v.description
FROM (VALUES
  ('stapleton-central-park',
   'Former airport site, 4,700-acre master-planned community',
   'Denver''s Stapleton International Airport closed in 1995 and was replaced by one of the most ambitious urban redevelopment projects in the country. Annual Landsat imagery starts in 1984, a decade before the airport closed; NAIP aerials cover 2011–2023 across the 4,700-acre site, and USGS topo sheets reach back to 1890.'),
  ('green-valley-ranch',
   'Population more than doubled since 2010',
   'The area east of Denver near E-470 was open prairie and farmland in the early 2000s. Annual Landsat imagery reaches back to 1984 and NAIP aerials cover 2011–2023, alongside Census data from 2010 on the population growth.')
) AS v(slug, key_stat, description)
WHERE f.slug = v.slug;
```

The command takes that text from `scripts/seed_featured.py` in the deployed
image, so it is not retyped. It refuses to run on an image that still has the
old seed. It writes only if it counts 2 and the `UPDATE` reports 2. The same
statement reported 2 on the local database and was rolled back.

Dry run first. It prints `rows to change 2` and writes nothing:

```sh
fly ssh console -a plotline-worker -C "python -c \"
DRY_RUN = True
import sys
sys.path.insert(0, 'scripts')
from seed_featured import FEATURED_LOCATIONS
from sqlalchemy import text
from app.db import SessionLocal
SLUGS = ('stapleton-central-park', 'green-valley-ranch')
new = {l['slug']: l for l in FEATURED_LOCATIONS if l['slug'] in SLUGS}
assert new['green-valley-ranch']['key_stat'] == 'Population more than doubled since 2010', 'this image has the old seed text'
params = {}
for n, slug in enumerate(SLUGS):
    params.update({f's{n}': slug, f'k{n}': new[slug]['key_stat'], f'd{n}': new[slug]['description']})
s = SessionLocal()
before = s.execute(text('SELECT count(*) FROM featured_locations WHERE slug IN (:s0, :s1)'), params).scalar()
print('rows to change', before)
if DRY_RUN or not before == 2:
    s.rollback(); print('NOTHING WRITTEN'); raise SystemExit(0 if DRY_RUN else 1)
r = s.execute(text('UPDATE featured_locations AS f SET key_stat = v.key_stat, description = v.description FROM (VALUES (:s0, :k0, :d0), (:s1, :k1, :d1)) AS v(slug, key_stat, description) WHERE f.slug = v.slug'), params)
print('rows', r.rowcount)
if r.rowcount == 2:
    s.commit(); print('COMMITTED')
else:
    s.rollback(); print('ROLLED BACK'); raise SystemExit(1)
\""
```

If it printed 2, the write. Expect `rows 2`, then `COMMITTED`:

```sh
fly ssh console -a plotline-worker -C "python -c \"
DRY_RUN = False
import sys
sys.path.insert(0, 'scripts')
from seed_featured import FEATURED_LOCATIONS
from sqlalchemy import text
from app.db import SessionLocal
SLUGS = ('stapleton-central-park', 'green-valley-ranch')
new = {l['slug']: l for l in FEATURED_LOCATIONS if l['slug'] in SLUGS}
assert new['green-valley-ranch']['key_stat'] == 'Population more than doubled since 2010', 'this image has the old seed text'
params = {}
for n, slug in enumerate(SLUGS):
    params.update({f's{n}': slug, f'k{n}': new[slug]['key_stat'], f'd{n}': new[slug]['description']})
s = SessionLocal()
before = s.execute(text('SELECT count(*) FROM featured_locations WHERE slug IN (:s0, :s1)'), params).scalar()
print('rows to change', before)
if DRY_RUN or not before == 2:
    s.rollback(); print('NOTHING WRITTEN'); raise SystemExit(0 if DRY_RUN else 1)
r = s.execute(text('UPDATE featured_locations AS f SET key_stat = v.key_stat, description = v.description FROM (VALUES (:s0, :k0, :d0), (:s1, :k1, :d1)) AS v(slug, key_stat, description) WHERE f.slug = v.slug'), params)
print('rows', r.rowcount)
if r.rowcount == 2:
    s.commit(); print('COMMITTED')
else:
    s.rollback(); print('ROLLED BACK'); raise SystemExit(1)
\""
```

To change Green Valley Ranch alone, the count is 1 and Stapleton keeps its
"2003" sentence. I do not recommend it.

Check after: `curl -s https://log0s-plotline-api.fly.dev/api/v1/featured`
shows neither "2000" in a `key_stat` nor "2003" in a description.

### Step 2. NV-12's rows: a topo requeue (optional, recommended)

**Count: 14 parcels, 14 groups**, every one the `*` key of `usgs_topo`.
Counted in production at 21:33Z by the ledger's own rule. It needs the new
worker: on today's worker a topo run writes no `*` row, which is why this
evening's requeue cleared none of them.

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --from-ledger --sources usgs_topo --require-sha <merge sha> --dry-run"
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --from-ledger --sources usgs_topo --require-sha <merge sha>"
```

The dry run must list 14 parcels, each scoped to `usgs_topo`. A different
number means a visit got there first, or a search failed since: read the
list before going on.

Check after, read-only: the count of parcels whose latest `*` row is `failed`
is 0. A parcel whose search failed again is still listed, with one more
failed row. Three in a row is exhausted, and `--include-exhausted` reaches
it.

### Step 3. Other requeues these fixes call for

**Count: 0.** NV-09: no request of that shape. NV-11: no failed imagery task.
NV-22: no Connecticut parcel. The retry limit: nothing at 3.

For later, the count no script shows (STATUS RT-4), read-only:

```sql
WITH t AS (
  SELECT r.parcel_id, t.source, t.status,
         row_number() OVER (PARTITION BY r.parcel_id, t.source
                            ORDER BY r.created_at DESC) AS rn
  FROM timeline_request_tasks t
  JOIN timeline_requests r ON r.id = t.timeline_request_id
), s AS (
  SELECT parcel_id, source,
         sum(CASE WHEN status IN ('failed', 'partial') THEN 0 ELSE 1 END)
           OVER (PARTITION BY parcel_id, source ORDER BY rn) AS settled
  FROM t
)
SELECT source, streak, count(*) FROM (
  SELECT parcel_id, source, count(*) FILTER (WHERE settled = 0) AS streak
  FROM s GROUP BY 1, 2
) q WHERE streak > 0 GROUP BY 1, 2 ORDER BY 1, 2;
```

Today it returns one line: `property | 1 | 2`.

## Grep results

| Shape | Searched | Found |
|---|---|---|
| NV-08: an answer carrying a run id that is not the finished run | Callers of `get_or_create_timeline_request` and `maybe_refetch_for_backfill` | Two routes, both fixed. `requeue_parcels.py` creates runs and returns no id to a page. |
| NV-09: a non-attempt counted in an "all failed" test | `== len(`, `all(` over statuses in `tasks/` and `services/` | `timeline.py`: chunked years all failed, census requests all failed, property `queries_failed == queries_attempted`. None counts a non-attempt. Migration 0012 has the old rule and is frozen. |
| NV-10 and TM-7: a signing failure dropped without a word | Callers of `sign_pc_url` | The list (fixed). The tile proxy answers 502. `preview_renderer.py` drops the tile and writes the card: STATUS RT-2, not fixed. |
| NV-11: a failure that leaves no ledger row | Every `_set_task_status(..., "failed")` | Four sites. Imagery and topo: the new trigger. Census and property: their own triggers. A request that could not be queued has no task rows, so the earlier task stays the latest and is still asked. |
| NV-12: a retry with no end | `RETRY_POLICY`, every trigger in `maybe_refetch_for_backfill` | `failed` (now limited), `indeterminate` (once, already), the two flagged classes (gated on the build). Census, property, missing topo (now limited). Property `skipped` re-runs only when an adapter now exists, which ends itself. A `failed` request has no limit: STATUS RT-3, not fixed. |
| NV-12: a whole-source failure a success does not clear | Writers of the `*` key | Topo only. |
| NV-14: fetch all, filter in Python | `ledger.py` | `sources` is still filtered in Python, on rows already cut to one per group. `last_attempt_by_source` and `failed_task_streaks` read one parcel's requests. |
| L12-sub: a verb chosen by `> 0` beside a rounded number | `pct > 0`, `% since` in backend, scripts and frontend | The two sites, fixed. `property_events.py:230` prints "0% since first recorded sale" for a rounded zero, which names no direction. Left. |
| NV-22: whole FIPS codes compared | `tract_fips ==`, `!==` | `demographics.py` (fixed). `chart-constants.ts:36`: STATUS RT-5, batch 8. |
| FV-6: census "2000" in copy | The seed, the README | Fixed in three places. `README.md:17` and `:81` say it of the product, and a test pins `:81` to `DECENNIAL_YEARS`: STATUS RT-6, DEC-2000's. Other unsupported featured sentences: RT-7. |
| NORM-40: the dropped table named outside `*.py` | Repo-wide, without `docs/` and migrations | None left. The guard now covers `*.sql`. |

## Deviations

1. **NV-08 goes further than the finding.** The finding and your first
   sentence name a small backfill. Your second sentence says a failed
   backfill can no longer show "Timeline failed" on a healthy parcel. A
   full-scope backfill and a requeue in flight broke that too, so `b09e8d0`
   covers them. The cost is deviation 2.
2. **A retry's result is not shown to the visit that started it** (RT-1).
   Before, the page followed the retry and showed progress. Now it shows the
   finished run and the new rows arrive on the next load. This also applies
   to a visitor who arrives during one of your requeues.
3. **NV-10's 503 is narrower than "no row could be signed".** It is sent when
   nothing is left to list. Landsat and topo rows need no signature at list
   time. Nearly every parcel has them, so a 503 for "every signable row
   failed" would hide rows the page can show, on nearly every parcel, each
   time the signer is down. Those parcels get 200 with the count.
4. **TM-7 uses a `null` entry**, not a withheld row. Withholding a whole
   mosaic for one tile would lose a picture the proxy can still mostly draw.
   The row is not counted in `withheld`.
5. **NV-11 reads the task row and writes no ledger row.** A second write
   after a failed save can fail as well. The task row is already there,
   clears itself, and covers the janitor's failures too. The cost is RT-4.
6. **The retry limit also covers the task-row triggers.** You asked for a
   limit on a failed source. The census and property triggers had the same
   endless shape without touching the ledger, so they stop at 3 too.
7. **The `UPDATE` is 2 rows.** Deleting the script deleted the only copy of
   T6's unrun statement, and Stapleton's "2003" sentence is live.
8. **NORM-40 widens the guard** as well as deleting the file. That is what
   gives the deletion a test.
9. **NV-22 adds a response field**, `geography`. Without it batch 8 would
   have to copy the recode rule into TypeScript.
10. **Not built: UR-S7, TA-1, TA-4, TA-7.** STATUS places the first three in
    batch 7 or 9. Your brief does not list UR-S7, which has a frontend half,
    and gives the other three to the next backend batch. STATUS says so now.

## Found and not fixed

All in STATUS.md, section "Runs report the truth": RT-1 to RT-8. The two not
named above are RT-3 (a `failed` request is re-run at every visit with no
limit) and RT-8 (one test fails when its file is run alone in the compose
container, on `main` too).

## Checks

| Check | Result |
|---|---|
| `ruff check app/ tests/`, `ruff format --check app/ tests/` | Clean |
| `mypy app/` | No issues in 48 files |
| Tests, compose container | 1,092 passed, 69 skipped |
| Tests, whole repository mounted, Postgres on | 1,158 passed, 1 skipped |
| Baseline on `main` | 1,046 passed, 68 skipped |
| Frontend | Not run: no frontend file changed |

`scripts/seed_featured.py` has lint findings of its own that this batch did
not make; `make lint` does not cover `scripts/`.

## Production reads

All through `fly ssh console -a plotline-worker -C`, each in a transaction
whose first statement was `SET TRANSACTION READ ONLY`, each rolled back.
`SELECT` only. Worker on `163a943` throughout, both machines. Five reads
between about 21:15Z and 21:38Z on 2026-12-26. Production then held 175
parcels, 1,717 requests and 63,703 ledger rows; none was in flight.
