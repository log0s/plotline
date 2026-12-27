# Upstream answers: queue batch 7b

2026-12-27 (UTC). Branch `batch-7b-upstream-answers`, cut from `main` at
`ba3b784`. Eight commits: seven of code and the docs commit that adds this
file. *After the review: ten, see "Later" below.* **Not merged, not pushed,
not deployed.** Production runs `6a0e9b4` on
both worker machines and the API (`fly image show`, 04:04Z), and
`origin/main` is `ba3b784`, an ancestor of this branch.

Production was read, never written: `SELECT`s through
`fly ssh console -a plotline-worker -C`, each in a transaction opened with
`SET TRANSACTION READ ONLY` and rolled back, and public GETs to the upstream
services. No requeue, no `UPDATE`, no script with a write flag.

Items: RT-3, TA-1, TA-7, TA-4, NEW-3, the New York record ids (UA-1, CA-4),
UR-S7, RT-8, RT-6.

**Later (2026-12-27, after the owner's review at `5b972f5`).** The owner
answered the five defaults, dated 2026-12-26: four stand and one, RT-3's
stranded run, is overturned in part. That change is commit `f102416`. Step 2
now takes five parcels. What changed is marked "After the review" where it
sits: in item 1, the delete-the-fix table, step 2, "Decided by default" and
"Checks run". Everything else is as it was written at `5b972f5`. Production
still runs `6a0e9b4` (05:20Z).

**Later (2026-12-27, after the deploy).** Deployed as `566fba8`. Under the
owner's one-time authorization the session ran all four steps. It stopped
once, after 3 of step 2's 5 parcels: `64a47cd8` holds 90 permits, not the
"about 86" this report gives, because 4 belong to another building (UA-2 in
STATUS.md). The owner said to go on. Step 3 ended with 9 of 10 complete and
1 failed on a faulty TNM 200, and removed 3 of the 5 wrong cards without
replacing any, where this report expected a sheet to be gained. The record
is `WRITES.md` beside this file. Nothing else in this report was changed.

## Read this first

1. **Seven items are built, one is accepted with evidence, one is a report.**
   Each fix has a test that fails with the fix removed. 1,275 backend tests
   pass with the whole repository mounted and the Postgres tests on; 1 skips
   (`GIT_SHA=dev`). `ruff`, `mypy`, `vitest`, `tsc`, `eslint`, `prettier` and
   the build are clean.
2. **Four steps are yours after the deploy,** in this order: the New York
   re-key (141 rows), the property requeue (5 parcels; 4 before the review),
   the topo requeue (10 parcels), and one read. They are under "Steps for
   you".
3. **The re-key must run before any New York property run.** Otherwise that
   run stores every permit a second time beside its old-keyed copy. The
   script then deletes the old copy and says so, but the page shows doubles
   in between.
4. **Five decisions were made by default and are yours to overturn.** They
   are listed under "Decided by default", each with what the other choice
   would cost. *After the review: four stand, and the second is overturned
   in part and rebuilt.*
5. **RT-6's premise is false for the fleet and true for the featured
   parcels.** 105 of 175 parcels hold a census row for 2000. None of the six
   featured parcels does. Nothing was built.

## Commits

| Commit | Item |
|---|---|
| `7eb4ccc` | RT-8: the year-ledger test finds `scripts/` when run alone |
| `2c8e7a1` | UR-S7: a real 0% owner-occupied is shown as 0% |
| `b9d9a82` | TA-4: the county clients ask again after a transient failure |
| `b228158` | NEW-3: a county answer is read to its end, or says it was cut |
| `6c0868b` | UA-1: a New York permit is keyed by the permit; CA-4 accepted |
| `29fd2e0` | TA-1, TA-7: the TNM search is paged; an empty answer is not absence |
| `c5f47c0` | RT-3: a failed full run is limited as a failed source is |
| `5b972f5` | this report, and the ledger rows' commits |
| `f102416` | After the review. RT-3: a stranded run counts but waits out no cooldown |

## Per item

All times are 2026-12-27 UTC. "Removed" means the named line was taken out,
the tests were run, and the line was put back. The full table is under
"Delete-the-fix".

### 1. RT-3: a failed full run is limited

**Finding (03:29Z, 04:04Z).** Every parcel's newest full run is `complete`
(167) or `partial` (8). 0 of 175 parcels have no finished full run, and 0
runs are in flight. So no production parcel is in the loop today. The owner
had already decided the fix.

**What changed.** `imagery.failed_run_retry` counts a parcel's failed full
runs in a row.

- Below `FAILED_RETRY_LIMIT` (3), a visit starts the next run only
  `backfill_cooldown_hours` (6) after the failed run was created. That is the
  anchor a source's cooldown uses.
- At 3, no visit starts one.
- Any run that did not fail ends the count.

Inside the cooldown or at the limit, `get_or_create_timeline_request` returns
the failed run with `is_new` false. The search and the trigger then answer
with it, dispatch nothing, and start no backfill on top of it.

The three things that follow:

- **The sentence.** `GET /timeline-requests/{id}` gains two additive fields
  for a failed full run, `retry_at` and `retries_exhausted`. The timeline's
  failed-run alert says one of three things:
  - "Refresh the page to try again." when a refresh will.
  - "Refreshing will not try again yet. A refresh after Sun, 9:42 PM will."
    inside the cooldown, in the visitor's own time zone.
  - "This has failed several times in a row, so refreshing will not try
    again." at the limit.
- **The listing.** `python scripts/ledger_gaps.py --stopped-runs` prints the
  parcels at the limit and the parcels inside a cooldown. It is read-only.
- **The requeue.** `requeue_parcels.py` creates its run with
  `create_queued_request_waiting`, which does not pass through the limit. A
  test pins that. A parcel at the limit stays there until an operator's run
  finishes; one that fails too leaves it stopped.

**The two versions.** A new page on the old API sees neither field and says
the old sentence, which is true of that API. An old page on the new API says
the old sentence while a parcel is held, which is untrue until the page
deploys. It asks the trigger once, gets the failed run back, and does not
loop.

**What a visitor sees.** Today, nothing: no parcel is held. After a run
fails, a refresh inside six hours shows the same failure and when a refresh
will try again, where it used to start a new run.

**After the review (`f102416`): a stranded run counts and waits out
nothing.** The owner's call: a run failed as stranded, by a visit's takeover
or by the janitor, still counts toward the three, but the next visit starts
a run at once, as DS-1 built, unless the three are used. A dead worker is
our failure and not an upstream's, and the parcels it can hold are new
addresses with nothing to show.

- **How a stranded run is known.** By its `error_message`: one of two fixed
  strings that only `_fail_stranded_request` (the takeover) and
  `sweep_stranded_work` (the janitor) write. `imagery._was_stranded` reads
  it, and the assumption is a comment there. No column was added.
- **The rule.** Both kinds count together. The newest failure decides the
  wait: stranded waits out nothing, any other failure waits six hours from
  when its run was created. At three in a row of either kind, no visit
  starts a run.
- **The page is told what the search does.** `retry_outlook` and the search
  read the same function. For a stranded run below the limit the status
  answer is `retries_exhausted: false` with no `retry_at`, and the page says
  "Refresh the page to try again."
- **This session's reading, not the owner's words.** A run the worker ended
  itself, "Task timed out" or every source failing, is not stranded: the
  worker was alive to say so. It waits out the cooldown.
- **Production (05:21Z).** No stored failed run carries either stranded
  message. 2 carry "Task timed out", both from July, under later finished
  runs.

**What a visitor sees after the review.** A visitor whose address was being
built when a worker died gets a new run on their next visit, as they do
today. Only the third such death in a row stops the parcel.

### 2. TA-1: the TNM search is paged

**Finding (03:33Z to 03:36Z, 7 public GETs, one box of 131 products).**
Paging can be trusted if each answer is checked.

- `total` is 131 on every page, whatever `max` and `offset` are.
- `max=100` returns 100. `max=100&offset=100` returns the other 31, none of
  them on the first page.
- `max=1000` returns all 131 in one answer, and the two pages in order are
  that answer.
- The order is `sort=title&order=asc`. TNM passes it to ScienceBase and shows
  it in `sciencebaseQuery`, so it is stated and not only observed.
- Titles repeat, so the order is not total.

**What changed.** `search_usgs_topo_products` reads pages of 100 by `offset`,
at most 5. That is 500 products; the widest box read holds 131. The first
page is the request the client always made. An answer is whole only when as
many products were read as `total` says, not counting one a later page sent
again. A box past the bound, or pages that shifted between requests, is
`truncated`, and a cut answer keeps the guard of `0718df2` unchanged. With no
`total` the old rule applies: a full last page may not be the last.

The point query was not needed and is not built.

Read live through the new code at 03:55Z: 131 products, 131 distinct ids, not
cut.

**What a visitor sees.** Nothing until the topo requeue. Then the 3 parcels
at the old cap lose the wrong cards a cut answer could not remove, and gain
the sheet over the parcel that was past the cut.

### 3. TA-7: an empty or faulty 200 is not "nothing there"

**Finding (03:33Z to 03:36Z).** A real answer carries `total`, `items`,
`errors: []` and `messages`. A true empty, read for a box of open ocean, is
`total: 0`, `items: []`, `errors: []` and one message. A faulty empty could
look exactly the same, and the two of 2026-12-26 were not kept. So the body
alone cannot tell them apart. A gateway timeout is a 504 with a `message`
and was already a failure.

**What changed.**

1. An answer that carries a non-empty `errors`, has no item list, or says its
   box holds products and sends none, raises `TopoSearchError`. The
   whole-source key is `failed`, the task fails, and the next visit asks
   again, up to the limit of three.
2. An answer with no products for a parcel that holds topo cards is the same
   failure. Nothing is removed. Sheets do not leave the collection, so the
   cards are the better witness.
3. For a parcel with no cards, the task completes with zero and the
   whole-source key is `indeterminate`, never `absent` / `no_scenes`. See
   "Decided by default".
4. Every answer with no products, and every faulty one, is logged with
   `total`, `messages`, `errors` and the first 1,000 characters of the body.

`absent` / `no_scenes` now means only "products, none with a GeoTIFF".

**Production (03:30Z, 04:04Z).** All 175 parcels hold topo cards. 7 hold a
latest whole-source row of `absent` / `no_scenes` under a completed task,
with 4 to 7 cards each. Nothing asks for them again by itself.

**Not covered.** A short answer, some products and fewer than exist, with a
`total` to match it. Nothing here can see that.

**What a visitor sees.** Nothing changes on the page. A parcel whose topo
search fails this way is asked again on a later visit, where it used to be
closed as empty.

### 4. TA-4: Socrata and CKAN retry transient failures

**What changed.** One rule in the new `services/open_data.py`, used by all
three clients: up to 3 attempts, on 429, 500, 502, 503, 504 and transport
errors, inside the caller's time budget, honouring `Retry-After` up to 20
seconds. A 4xx is an answer and is not retried. An answer that never clears
is a failed query, not zero rows.

**Deviation.** The brief said "the way the ArcGIS client does". ArcGIS
retried only 429, and the failure that motivated the item was a 503. One
wider rule was built and ArcGIS was moved onto it.

One live transient was retried and answered during the smoke test (03:46Z).

**What a visitor sees.** A county portal's single 503 no longer leaves a
property history marked partial.

### 5. NEW-3: a capped county answer is not complete

**The count (03:30Z to 03:32Z).** Candidates are the latest covered property
tasks with at least 50 rows: 6 parcels.

| Adapter | Cap | Answers at the cap | Detail |
|---|---|---|---|
| New York permits | 100 | **4** | `64a47cd8` holds 197 upstream, `d9b1aab9` 240, `9c35ceb0` 1,202, `e513188c` 1,924 |
| New York sales | 1,000 | 0 | largest 406 |
| DC sales, DC permits (7 layers) | 1,000, 50 | 0 | sales 245; layers 10 to 49 |
| Denver, Adams, San Jose | 100, 50, 100 | 0 | largest 46 |

**What changed.** Each client pages: ArcGIS by `resultOffset` ordered by the
object id, Socrata by `$offset` ordered by `:id`, CKAN by `offset` with
`sort=_id asc`. Pages are 1,000 rows, at most 5. An answer with rows left at
the bound makes the property task `partial` with the message "K of M County
property answers held more than the 5,000 rows we read; this history is
incomplete". The backfill does not ask again for an answer that was only cut:
the same request gets the same cut.

**San Jose has an order now:** `_id asc`, which CKAN accepted with `q`.

New York permits were ordered by `issuance_date DESC`. That column is text in
two spellings, so the order was nulls, then ISO dates, then by month. It is
gone; the id order replaces it.

Smoke test through the new clients at 03:46Z: 7 adapters, 0 failed, 0 cut.

**What a visitor sees.** After the property requeue, the 4 New York parcels
show every permit and not the first 100 rows.

### 6a. New York permit ids (UA-1)

**Finding (03:31Z, `64a47cd8`'s query).** 197 rows, 106 on the parcel's
street. Those 106 are:

- 58 jobs.
- 86 work permits: job, document, permit type, subtype.
- 20 rows that are a permit issued again: 15 renewals, and 5 rows the
  dataset holds twice under two `permit_si_no` values and two date spellings.

So both of the brief's cases are present.

**Decision.** A visitor would count the 86 as separate permits: plumbing,
mechanical and general work under one application are each issued their own.
The id is now `job-doc-type[-subtype]`, the form DOB writes a permit number
in. A permit issued again is one filing repeated, and one row is kept by
rule: the lowest `permit_sequence__`, then the earliest issuance date, then
the lowest `permit_si_no`. Arrival order no longer decides.

`permit_si_no` alone was not used as the id: it would show the 5 twice.

**Stored rows (03:50Z, 04:04Z).** Production holds 141 `nyc_permits` rows on
5 parcels, all keyed by the job, all with `raw_data`, and 141 distinct new
ids. `scripts/rekey_nyc_permits.py` re-keys each from its own `raw_data`.

**What a visitor sees.** After the re-key and the requeue, `64a47cd8` shows
about 86 permits where it shows 34. The 86 is this session's count of the
rows on its street; the task's own matcher decides the exact number, and it
was not run against the whole answer here.

### 6b. CA-4: accepted as latent

**The read (03:32Z).** Both New York sales datasets were asked `d9b1aab9`'s
own query: 9 rows. 7 are for the other street the search word also matches,
one lot, seven different dates, all rejected by the matcher. 2 are on the
parcel's street, two lots, the same day, both stored. No two of the 9 share
block, lot and date. **No sale was dropped.**

The 10 rows between "27 matched" and "17 stored" were all permits sharing a
job, which is UA-1.

CA-4 is accepted as latent. The assumption is a comment at the id in
`NewYorkCountyAdapter._parse_sale`.

### 7. UR-S7: a real 0% is shown as 0%

**What changed.** `compute_subtitles` and `NeighborhoodSnapshot.tsx` test the
owner count for null, not for truthiness. The denominator is still tested for
truthiness: no occupied home is no share.

**The same shape elsewhere.** Population had it: a tract that fell to 0 lost
its trend. Fixed in the same commit. Home value, median age and year built
keep the truthiness test, because the Census API sends 0 for "no median".
That is a comment at the site. `Timeline.tsx` tests `event.sale_price` the
same way and was left: see "Found and not fixed".

**What a visitor sees.** A tract with no owner-occupied homes reads "0%
owner-occupied" and not a missing line.

### 8. RT-8: the test finds `scripts/`

The lookup walks up from the test file to the first directory that holds
`scripts/seed.py`. The file run alone: 1 failed and 44 passed before, 45
passed after.

### 9. RT-6: census rows before 2009. Report only

**Counts (03:29Z to 03:36Z), of 175 parcels.**

| Year | Parcels holding a row | Note |
|---|---|---|
| 2000 (decennial) | **105** | the other 70 are `absent` / `api_no_data` |
| 2001 to 2008 | 0 each | never asked: no dataset the code reads has them |
| 2009 (ACS 5-year) | 129 | absent for 46 |

All six featured parcels are among the 70 without 2000.

**Why, from the code.** `census.py` asks 2000 with the parcel's stored tract
code, which is the current vintage. `_GEOGRAPHY_VINTAGES` has no entry for
2000 because the geocoder serves no 2000 geography. The Census API answers
that code only where the tract kept it since 2000. Where tracts were split
or renumbered it answers nothing. Featured places are featured because they
were redeveloped, and redevelopment is what splits a tract.

**So:** "Census data back to 2000" is true for 105 of 175 stored parcels and
false for every place the site puts forward as an example. `README.md:17`
and `:81` are unchanged. The claim is yours.

## Delete-the-fix

| Item | Removed | Tests | Result |
|---|---|---|---|
| RT-8 | the lookup in `test_year_ledger.py` | the file run alone | 1 failed, 44 passed |
| UR-S7 | `is not None` on the owner count | `test_a_real_zero_owner_share_is_shown_as_zero` | fails |
| UR-S7 | `is not None` on population | `test_a_population_that_fell_to_zero_ends_at_zero` | fails |
| UR-S7 | `!= null` in `NeighborhoodSnapshot.tsx` | "shows a real 0% as 0%" | fails |
| TA-4 | `get_with_retry` in the three clients | 5xx asked again (12 cases), refused connection (3), 5xx that never clears (3), one 503 from San Jose | 19 failed |
| NEW-3 | the loop in `read_all_pages` | read whole (3), cut at the bound (3), a page that fails (3), two client-specific | 11 failed |
| NEW-3 | `or queries_truncated` in the task status | cut is partial and says so | fails |
| NEW-3 | `truncated += chunk.truncated` | cut reaches the rollup | fails |
| NEW-3 | `not cut_only` in the backfill | does not ask again for a cut | fails |
| NEW-3 | `order="issuance_date DESC"` put back | not ordered by the text date | fails |
| UA-1 | document, type and subtype in the id | 4 adapter tests, 5 script tests | 9 failed |
| UA-1 | the order comparison in `first_issuances` | kept by rule (as read), each permit once | 2 failed |
| UA-1 script | the `--expect` refusal | refuses on another total | fails |
| UA-1 script | the row-count rollback | refuses on another number | fails |
| TA-1 | paging, back to one page | 7 paging tests | 7 failed |
| TA-1 | the distinct-product check | pages that shifted are cut | fails |
| TA-7 | the `errors` and item-list check | 5 faulty bodies | 5 failed |
| TA-7 | "holds N products and sent none" | its test | fails |
| TA-7 | the failure for a parcel with cards | empty answer, parcel with cards | fails: recorded `indeterminate`, task complete |
| TA-7 | the record for a parcel with no cards | empty answer, no cards | fails: recorded `absent` |
| TA-7 | the empty-answer log | true empty is logged whole | fails |
| RT-3 | the hold in `get_or_create_timeline_request` | cooldown, limit, trigger (2), takeover | 5 failed. *After the review: 11, see below* |
| RT-3 | the limit | limit, status answer, trigger, held list, listing | 5 failed |
| RT-3 | the cooldown | cooldown, status answer, trigger, takeover, held list, listing | 6 failed. *After the review: 8, see below* |
| RT-3 | "never reached a worker" | its test, and two older ones | 3 failed |
| RT-3 | a finished run ends the count | 2 tests | 2 failed |
| RT-3 | the two fields in the status answer | 3 cases | 3 failed |
| RT-3 page | `retrySentence`, back to the fixed sentence | cooldown, limit | 2 failed |

**After the review (`f102416`, run 05:19Z to 05:22Z).** The takeover test is
back as it is on `main`, so it no longer fails in the two rows that name it.
Those two rows were run again against the new tests.

| Item | Removed | Tests | Result |
|---|---|---|---|
| RT-3, owner's call | the `_was_stranded` branch in `failed_run_retry` | the takeover test as on `main`; the janitor's run then a visit; a stranded run a minute old (2); sources then stranded; the held list | 6 failed |
| RT-3, owner's call | stranded runs left out of the count (a line added, not removed) | three stranded in a row; the janitor's run then a visit; all six mixes; the held list | 9 failed |
| RT-3, run again | the hold in `get_or_create_timeline_request` | the 4 from before, three stranded in a row, a run its sources failed (2), four mixes | 11 failed |
| RT-3, run again | the cooldown | the 5 from before, a run its sources failed (2), stranded then sources | 8 failed |

The four things the owner asked tests for, and the test that holds each:

- A stranded run, then a visit starts a run:
  `test_a_page_visit_takeover_fails_the_task_rows_too` (the takeover's own
  write), `test_a_run_the_janitor_failed_is_replaced_by_the_next_visit` (the
  janitor's own write) and
  `test_a_stranded_run_a_minute_old_waits_out_no_cooldown`.
- Three stranded in a row stop the parcel:
  `test_three_stranded_runs_in_a_row_stop_the_parcel`. The visit takes over
  the third and is answered with it.
- A run its sources failed still waits out the cooldown:
  `test_a_run_its_sources_failed_still_waits_out_the_cooldown`, for "sources"
  and "timed out".
- The two kinds mixed:
  `test_the_two_kinds_mixed_count_together_and_the_newest_decides_the_wait`,
  six mixes. Each reads the status answer first and runs the search second,
  and the two must agree.

Tests that pass either way hold a limit and not a fix: the 4xx and
whole-budget retry tests, "an answer with no rows is whole", and the two
"says to refresh" page tests.

**The three states.** Complete with zero, cut and failed are each tested for
the county clients (`test_an_answer_with_no_rows_is_whole`, cut at the bound,
a page that fails), the property task (zero rows is complete, cut is partial,
all failed is failed), the TNM client (true empty, past the bound, faulty
body) and the topo task (no usable product, cut, empty with cards, empty
without cards, error).

## Steps for you, after the merge and the deploy

**Listed, not run.** Step 0 for all: `git fetch`, then
`fly image show -a plotline-worker` shows the merge's SHA as `GH_SHA` on both
machines. `<sha>` below is that SHA. The ids were read at 04:04Z, with 0 runs
in flight.

Run them in this order. Step 1 must finish before step 2 starts.

### Step 1. Re-key the stored New York permits

Dry run. It writes nothing:

```sh
fly ssh console -a plotline-worker -C "python scripts/rekey_nyc_permits.py"
```

**It should print** `to re-key: 141`, `to delete (second copy): 0`,
`already on the new id: 0`, `no raw_data, left alone: 0`, five parcels with
7, 34, 37, 15 and 48 rows, `50 stored row(s) are a later issuance`, and
`TOTAL: 141 row(s) to change.`

| Parcel | Rows |
|---|---|
| `1074e64b-d8db-4e67-8bef-01bce0fbf61a` | 7 |
| `64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1` | 34 |
| `9c35ceb0-e922-4971-87a4-1ae9aab7c8d9` | 37 |
| `d9b1aab9-1081-4fa8-afc0-288c8497416f` | 15 |
| `e513188c-7de4-435e-994e-98621d88a81b` | 48 |

Only if it prints exactly that:

```sh
fly ssh console -a plotline-worker -C "python scripts/rekey_nyc_permits.py --write --expect 141"
```

It plans the rows again inside the writing transaction and refuses, writing
nothing, if the total is not 141 or if the statements report another number.
A second dry run afterwards prints `TOTAL: 0`.

A `to delete` above 0 means a New York property run got in first. The number
is then the count of second copies, and the total to pass is the one printed.

### Step 2. Property requeue for the 5 New York parcels that hold permits

*After the review: five parcels, not four. `1074e64b` is added by the
owner's call, so the permits its job-only ids collapsed are opened too.*

Dry run. It prints `Re-queuing 5 parcel(s).` and five `would re-queue` lines,
each `[property]`:

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --sources property --require-sha <sha> --dry-run 1074e64b-d8db-4e67-8bef-01bce0fbf61a 64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1 d9b1aab9-1081-4fa8-afc0-288c8497416f 9c35ceb0-e922-4971-87a4-1ae9aab7c8d9 e513188c-7de4-435e-994e-98621d88a81b"
```

Then the same command without `--dry-run`, or one parcel at a time as the
last two requeues were run.

Each parcel's latest property task, read at 05:20Z with 0 runs in flight on
any of the five:

| Parcel | Why | Rows returned | Rows matched | Permits stored |
|---|---|---|---|---|
| `1074e64b` | jobs collapsed | 82 | 11 | 7 |
| `64a47cd8` | cut at 100, jobs collapsed | 100 | 55 | 34 |
| `d9b1aab9` | cut at 100, jobs collapsed | 109 | 27 | 15 (and 2 sales) |
| `9c35ceb0` | cut at 100, jobs collapsed | 106 | 100 | 37 |
| `e513188c` | cut at 100, jobs collapsed | 551 | 65 | 48 |

"Rows returned" is the sum of three queries, and only the permit query was
cut.

**To check afterwards:** each property task is `complete`, not `partial`,
because the largest answer is 1,924 rows and the bound is 5,000.
`64a47cd8` holds about 86 `nyc_permits` rows where it holds 34 (see 6a for
what "about" rests on). `d9b1aab9`, `9c35ceb0` and `e513188c` hold more than
they did (15, 37, 48). `1074e64b` holds between 7 and 11: its answer was
whole, 4 matched rows were not stored, and each of the 4 is either a
separate permit, which is now stored, or a permit issued again, which is
not. No parcel holds two rows for one permit.

### Step 3. Topo requeue for 10 parcels

Named, not `--from-ledger`: `absent` / `no_scenes` is never selected by the
ledger, and the three at the cap have used their one retry.

Dry run. It prints `Re-queuing 10 parcel(s).` and ten `would re-queue` lines,
each `[usgs_topo]`:

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --sources usgs_topo --require-sha <sha> --dry-run 1dc74627-6967-4656-a016-50647a5f6e14 9c35ceb0-e922-4971-87a4-1ae9aab7c8d9 e513188c-7de4-435e-994e-98621d88a81b 0846ce11-0505-47b3-a693-1e1f57d32f60 10e84e1d-59b3-459f-8da5-f8510cd5600c 177681ef-aa0f-46b8-9453-15a9cc89ef34 1c5a3af3-3e29-4684-978b-36bee6e0283a 267aa62b-cfab-4ca2-b757-e2a739e48eff 639541ac-1c2e-4587-ae06-92f9a1cee729 7fb423de-9f70-4b3c-9beb-dd0b6ac4ffe5"
```

| Why | Parcels | Cards held now |
|---|---|---|
| Latest whole-source row `indeterminate`: at the old cap | `1dc74627`, `9c35ceb0`, `e513188c` | 10, 9, 9 |
| Latest whole-source row `absent` / `no_scenes` under a completed task | `0846ce11`, `10e84e1d`, `177681ef`, `1c5a3af3`, `267aa62b`, `639541ac`, `7fb423de` | 4, 6, 6, 7, 6, 7, 7 |

Then the same command without `--dry-run`.

**To check afterwards:** all 10 hold a latest whole-source row of `ok`. For
the first three, the 5 wrong cards counted on 2026-12-26 are gone or
replaced. An answer that comes back empty for any of the 10 now fails its
task and leaves its cards; it does not write `absent` again.

`9c35ceb0` and `e513188c` are in steps 2 and 3. A parcel runs one request at
a time, so let step 2 finish first.

### Step 4. One read

```sh
fly ssh console -a plotline-worker -C "python scripts/ledger_gaps.py --stopped-runs"
```

It should print `0 parcel(s)` twice. It is read-only and can be run at any
time.

## Decided by default

Each is recorded in its STATUS.md row. Each is yours to overturn.

**After the review, the owner's calls (dated 2026-12-26):** 1 stands. 2 is
overturned in part; the call and what was built follow it below. 3 stands.
4 stands, and nothing is deleted. 5 stands.

1. **RT-3: a failed run that never reached a worker counts for nothing.** No
   task rows: a job the broker refused, or one no worker picked up. Reason:
   it asked nothing of any upstream, and counting it turns one dispatch
   failure into a six-hour wait and undoes DS-1 for a visitor after a worker
   outage. The other choice costs that wait.
2. **RT-3: a run stranded after it reached a worker does count,** as a source
   failed by the janitor does. Cost: the visitor whose visit takes over such
   a run gets "failed, a refresh after <time> will" where they used to get a
   new run at once. One existing test was changed to say so.

   **Overturned in part by the owner.** A stranded run still counts toward
   the three, but it carries no cooldown: the next visit starts a run at
   once, unless the three are used. Built in `f102416`; see item 1. The
   changed test is back as it is on `main`.
3. **TA-7: an empty answer for a parcel with no cards is `indeterminate`,**
   not `absent`. Reason: the collection covers the country, all 175 parcels
   hold cards, and the only empty answers ever read were faults. Cost: a
   place that truly has no sheet gets one more search, once.
4. **UA-1: the 50 stored rows that are a later issuance stay as they are.**
   Saving skips an id that exists, so the requeue does not replace them. Each
   is a true record of a renewal, dated by the renewal. The other choice is
   to delete those 50 before step 2, so the run stores the first issuance;
   it costs 50 missing cards until the run finishes.
5. **NEW-3: the backfill does not ask again for an answer that was only
   cut.** The same request gets the same cut. A cut answer stays `partial`
   and says so until the bound is raised.

## Deviations from the brief

1. **TA-4** retries more than ArcGIS did, and ArcGIS was moved onto the wider
   rule. Above, under item 4.
2. **RT-3** does not count every failed full run. Above, decision 1.
3. **One frontend edit beyond the sentence and the line:** a comment in
   `ExplorePage.tsx` said the trigger never answers with a failed run. That
   is no longer true, so the comment was corrected. No code there changed.
   The type file gained the two optional fields the sentence reads.
4. **UR-S7** also fixes population, the same shape, found by the grep the
   brief asked for.
5. **The New York id has its own row, UA-1,** and CA-4's acceptance rides in
   UA-1's commit.

## Found and not fixed

| What | Where | Why not here |
|---|---|---|
| The comment above `_GEOGRAPHY_VINTAGES` says the fallback costs 2000 only in Connecticut; it costs it for 70 parcels | `census.py:177` | RT-6 is report only. In the RT-6 row |
| An ArcGIS 200 that carries an `error` body is a failed query but is not retried | `arcgis.py` | Not seen in production; TA-4 was about status codes |
| `event.sale_price ?` treats a $0 sale as no price | `Timeline.tsx` | Frontend scope is two edits; a $0 deed is arguably not a price |
| A TNM answer that is short but agrees with its own `total` | `usgs_topo.py` | Nothing in the answer shows it. In the TA-7 row |
| The old page says "Refresh the page to try again" for a held parcel until it deploys | `Timeline.tsx` at `6a0e9b4` | The two deploy at different times. In the RT-3 row |
| `ruff check scripts/` reports B007 in `seed_featured.py` | `scripts/seed_featured.py:145` | Not touched by this batch; `make lint` does not cover `scripts/` |

## Checks run

| Check | Result |
|---|---|
| `pytest`, whole repository mounted, Postgres tests on | 1,275 passed, 1 skipped (`GIT_SHA=dev`) |
| `pytest`, compose `api` container | 1,207 passed, 69 skipped (the repo-root and Postgres tests) |
| `ruff check app tests` and the two scripts touched | clean |
| `ruff format --check` | clean, 97 files |
| `mypy app`, and the two scripts touched | clean, 49 files and 2 |
| `vitest run` | 123 passed, 1 expected fail (it was there before), 16 files |
| `tsc --noEmit` | clean |
| `eslint src --max-warnings 0` | clean |
| `prettier --check` | clean |
| `tsc && vite build` | built; the chunk-size warning was there before |
| `rekey_nyc_permits.py` dry run, local database | 249 to re-key, 0 to delete, nothing written |
| Paged TNM search, live, one box | 131 products, not cut (03:55Z) |
| Paged county adapters, live, 7 adapters | 0 failed, 0 cut (03:46Z) |

The local `backend/pyproject.toml` and `uv.lock` are unchanged: no new
dependency. No migration was added.

### After the review: checks at `f102416`

The table above was run before `5b972f5`, which changed one docstring and
the docs after the last whole-suite run. These were run at `f102416`. The
commit that adds this section changes two markdown files and no code.

| Check | Result |
|---|---|
| `pytest`, whole repository mounted, Postgres tests on | 1,287 passed, 1 skipped (`GIT_SHA=dev`). That is 1,275, less the one test removed, plus 13 new |
| `pytest`, compose `api` container | 1,219 passed, 69 skipped (the repo-root and Postgres tests) |
| `ruff check app tests` and the two scripts touched | clean |
| `ruff format --check app tests` | clean, 95 files |
| `mypy app`, and the two scripts touched | clean, 49 files and 2 |
| `vitest run` | 123 passed, 1 expected fail (it was there before), 16 files |
| `tsc --noEmit` | clean |
| `eslint src --max-warnings 0` | clean |
| `prettier --check src` | clean |
| `tsc && vite build` | built; the chunk-size warning was there before |

The whole suite was run twice at `f102416`. The first run overlapped the
delete-the-fix edits in the same working tree, so it is not counted; the
figures above are from the second, with nothing else touching the tree.
No frontend file changed after `5b972f5`.

The whole suite is run once more at the commit that adds this section, and
that result is in the hand-over message, since a file cannot name its own
commit.
