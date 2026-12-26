# County property answers: queue batch 2

2026-12-25. Build mode. Twelve code commits, `e67e6fd` to `67dfba9`, plus the
docs commit that adds this file. **Committed, not pushed, not deployed.**
Nothing was written to production.

*Later (2026-12-26): deployed as `e6ebe59`. The three writes under "Steps for you after the push" were run by the session, under the owner's one-time authorization, in the order given there. CA-1 was decided: delete all six. What ran and what it left is in `WRITES.md`. This file is otherwise as committed.*

Ids are the reconcile's (`../2026-12-reconcile/RECONCILE.md`) and the backlog
review's (`../2026-12-backlog-review/BACKLOG-REVIEW.md`). New rows from this
batch are CA-1 to CA-10 in `../2026-08-second-audit/STATUS.md`, section "County
property answers: queue batch 2".

## What is true now

- All eleven items are built, each with a test that fails when its fix is
  removed.
- Backend: 874 passed, 48 skipped. Frontend: 26 passed, 1 expected failure.
  `ruff`, `mypy`, `tsc`, `eslint` and `prettier` are clean.
- The direction rule could decide on every local parcel. It cannot decide on
  **one production parcel** (CA-1). That needs your call before the delete.
- REC-1, final matcher: **118 of 673** local rows fail. **6 of 429** in
  production.
- Three production writes are prepared and not run: the REC-1 delete, the
  requeue of 35 parcels, the DC `UPDATE`.

## Per item

"Fix removed" means the named change was reverted in place, the tests were
run, and the file was restored.

| # | Item | Commit | What changed | Test | Fix removed |
|---|---|---|---|---|---|
| 1 | NV-41 | `e67e6fd` | `requeue_parcels.py --from-ledger`: ids that match no parcel select nothing, and the script prints that it selected nothing, not the fleet. `None` means the fleet; an empty list means nothing. | `test_from_ledger_with_only_unknown_ids_selects_nothing`, `test_an_empty_id_list_is_not_the_fleet` | Both fail. |
| 1 | same shape | `e67e6fd` | `--sources ""` or `--sources ,` used to mean every source. It now refuses. | `test_sources_that_names_nothing_refuses` (3 cases) | 3 fail. |
| 2 | NV-01 | `bfaaed2` | The registry is keyed by county and state. `get_adapter_for_county(county, state_fips)`; no state, no adapter. All four callers pass the state. | Registry: `test_a_county_name_in_another_state_has_no_adapter`, `test_an_unknown_state_has_no_adapter`, `test_every_adapter_is_found_in_its_own_state` | Registry keyed by name again: 12 fail. |
| 2 | caller: task | `bfaaed2` | `_fetch_property` takes the parcel's `state_fips`. | `test_fetch_property_same_county_name_in_another_state_is_not_asked` | State replaced by `"08"`: fails. |
| 2 | caller: backfill gate | `bfaaed2` | `services/imagery.py` | `test_backfill_ignores_a_county_name_from_another_state` | Same: fails. |
| 2 | caller: API | `bfaaed2` | `api/v1/events.py`, the `supported` flag | `test_supported_needs_the_state_as_well_as_the_name` | Same: 2 cases fail. |
| 2 | caller: script | `bfaaed2` | `scripts/requeue_empty_property.py` | `test_candidates_need_the_state_as_well_as_the_county_name` | Same: fails. |
| 3 | NV-02, words | `e477f25` | The 0.7 overlap score is gone. The record is read against the parcel's street name, and every word must be equal. | `test_a_different_street_name_word_is_rejected`, `test_real_record_shapes_still_match` | Score restored: 7 fail. |
| 4 | NV-02, direction | `9cf0b0a` | A parcel's records are judged together by `match_records`. See "The direction rule". | `test_denver_keeps_north_broadway_and_drops_south`, `test_denver_drops_a_south_record_that_arrives_alone`, `test_two_extra_directions_keep_neither_where_the_county_is_not_known`, `test_fetch_property_never_saves_both_directions_of_one_street`, and 6 more | Pick removed: 4 fail. Denver's rule removed: 2 fail. |
| 5 | NV-17 | `84e6eef` | The search word is the first word of the street's name, found by peeling directions and the type from the outside in. | `test_search_terms_keep_the_real_street_name`, `test_search_terms_for_ordinary_streets_are_unchanged` | Old extraction restored: 4 fail. |
| 6 | FV-1 | `db3410c` | NYC sales pattern is `'{number} %{street}%'`. Cap 200 → 1000. | `test_nyc_sales_finds_a_street_with_a_direction_and_an_ordinal`, on `350 W 42ND ST` | Pattern restored: 2 fail. Cap 200: 1 fails. |
| 7 | FV-2 | `908f3e4` | `SUFFIX_MAP` knows `PY`, `WY`, `BL`, and `CL`, `LP`, `EX`, `TR`, `HY`, `SQUARE`, `LOOP`. | `test_san_jose_street_types_match_the_census_spelling`, `test_an_unknown_street_type_is_not_another_types_match` | `PY`/`WY`/`BL` removed: 4 fail. The other five removed: 5 fail. |
| 8 | FV-3, G6 | `06d337c` | DC sales: `LAST_SALE_PRICE > 0` in the query, `LAST_SALE_DATE DESC`, cap 20 → 1000. | `test_dc_sales_asks_for_priced_rows_newest_first_under_a_cap_that_fits` | Price filter removed: 2 fail. Order removed: 1. Cap 100: 1. |
| 9 | NV-20, summary | `f5df0ee` | Each sale carries its unit. A change is stated only between two sales of one unit. | Five tests in `TestPriceSummary`, e.g. `test_sales_of_different_lots_state_no_price_change` | First-against-last restored: 5 fail. |
| 9 | NV-20, chart | `f5df0ee`, `67dfba9` | A line is drawn only when every point is one unit. Otherwise separate points. | `PriceHistoryChart.test.tsx`, 5 tests | Line for any two points: 2 fail. Absent unit treated as a unit: 1 fails. |
| 10 | NV-21 (a), adapter | `60fdbcd` | A DC permit has no valuation. The fee stays in the description, named as a fee, and in `raw_data`. | `test_dc_permit_fee_is_not_a_valuation` | Fee stored again: fails. |
| 10 | NV-21 (a), page | `60fdbcd` | `EventDetail.tsx` shows no "Valuation" for a `dc_permits` row. | `EventDetail.test.tsx`, 2 tests | Guard removed: 1 fails. |
| 11 | REC-1 | `764e349` | `scripts/recheck_property_events.py`. See "REC-1". | `test_recheck_property_events.py`, 8 tests | Count refusal removed: 4 fail. Row-count check removed: 1. County's directions not passed: 7. |

### Results on real data

| Item | Read | Result |
|---|---|---|
| NV-17 | Local, the reconcile's examples | `500 E ST SW` → `500, E`. `10 WEST ST` → `10, WEST`. `1200 COURT PL` → `1200, COURT`. `100 AVENUE OF THE AMERICAS` → `100, AVENUE`. `245 PARK AVE` → `245, PARK`. |
| FV-1 | NYC's public feed | `350 W 42ND ST`: old pattern 0 priced rows in both datasets. New pattern 243 and 31. With unpriced rows, 313 and 47. |
| FV-2 | San Jose's active permits, one read, 17,120 rows | `WY` 1398, `CL` 360, `BL` 263, `PY` 66, `LP` 62, `EX` 53, `TR` 36, `SQ` 20, `HY` 4, `CI` 0. |
| FV-3 | DC's layer | Allows 2000 rows per request, and ordering. `1300 %4%`: 324 rows, 245 priced, none priced and undated. |
| NV-01 | Production, read-only | Adams 08: 1. Denver 08: 13. DC 11: 7. New York 36: 6. Santa Clara 06: 8. No parcel in a supported county has another state or none. |
| NV-21 | Production, read-only | 77 DC permits, 77 with a fee, largest $12,830. Local: 162 of 162, largest $78,338. |

## The direction rule

**Decision carried out: never keep both directions of one street.**

A record's "extra" directions are the ones it has and the parcel address lacks.
A record that contradicts the parcel (`SE` against `NE`) was already rejected
and still is. The new rule covers a parcel with **no** direction.

1. A record with no extra direction is kept.
2. If the county says which directions the Census leaves off
   (`CountyAdapter.implied_directions`), a record is kept only when its extra
   direction is one of those. **Denver: N and E.**
3. If the county says nothing and the records carry one extra direction
   between them, they are kept.
4. If the county says nothing and the records carry two or more, **none of the
   directed records is kept**. The task logs `Property records withheld:
   direction undecided` with the directions.

Denver's rule comes from the Census geocoder, read 2026-12-25:

| Asked | Census answered |
|---|---|
| 1600 N Broadway | `1600 BROADWAY`, 80202 |
| 1600 S Broadway | `1600 S BROADWAY`, 80210 |
| 1500 N Pearl St | `1500 PEARL ST` |
| 1500 S Pearl St | `1500 S PEARL ST` |
| 1437 N Bannock St | `1437 BANNOCK ST` |
| 8340 E Northfield Blvd | `8340 NORTHFIELD BLVD` |

So a Denver parcel with no direction is the north or east one. W was not
sampled.

### What it does locally

| Parcel | Before | After |
|---|---|---|
| `1600 BROADWAY` | 100 rows kept, 1 of them `1600 S Broadway` | 99 kept. The S row is dropped. |
| `1437 BANNOCK ST` (two parcels) | 33 of 33 each | 33 of 33 each |
| `1500 PEARL ST` | 1 row kept, `1500 S PEARL ST 100` | 0 kept. The parcel is at latitude 39.740, which is N Pearl at Colfax. The reconcile did not count this row. |

### Rejected

| Option | Why not |
|---|---|
| Majority vote among the records | It counts permits, not places. One wrong row with no rival, as at `1500 PEARL ST`, wins its own vote. |
| The record's coordinates | Stored Denver rows carry none, so REC-1 could not judge stored rows the same way the task judges new ones. |
| Ask the Census geocoder about each record | A network call inside the matcher and inside the delete script. The geocoder also answers loosely: `1400 W Colfax` came back as `1400 E COLFAX AVE`. |
| Keep the records with no direction when there are any | `1600 BROADWAY` has 97 correct rows written `N BROADWAY`. It would drop them all. |

### When it cannot decide

It keeps none of the directed records (step 4), logs it, and the task still
says `complete`. The count shows on the task row as rows returned against rows
matched.

| Where | Parcels it touches |
|---|---|
| Local | **0** of 21 parcels with rows |
| Production | **1** of 21 parcels with rows |

The production parcel is `8d9ee137-642e-412a-9a20-419a7c4f7433`. Its stored
address is `4321 12`, in DC, with no street type and no quadrant. It holds 3
rows for `4321 12TH PL NE` and 2 for `4321 12TH ST SE`. Nothing in the address
says which street it is. This is CA-1.

Zero local parcels is under "a handful", so the rule was built. The one
production parcel was found afterwards, by the REC-1 read.

### What the rule still lets through

Outside Denver, one extra direction passes (step 3). `245 PARK AVE` keeps
`245 PARK AVENUE SOUTH`, which is another street. No local or production row
has this shape. This is CA-2, open.

## REC-1

`scripts/recheck_property_events.py`:

- Reads each stored row's address out of `raw_data` with its own adapter's
  parser (`stored_record_address`).
- Judges each parcel's rows together with `match_records` and the county's
  directions. This is the call the property task makes.
- A row with no address, or from a source no adapter writes, is counted as
  "not judged" and never deleted.
- **Dry run is the default.** It prints the image's SHA and the failing rows
  by county, by source and by parcel, with the addresses.
- **`--delete --expect N`** finds the rows again in the deleting transaction.
  It refuses if the count is not N. It rolls back if the `DELETE` reports
  another number. `--parcel <id>` narrows both modes to one parcel.
- No session-level `SET`. Safe behind the pooler.

### Local dry run, before and after the matcher changes

The script's call did not exist before the changes. "Before" is the old
`is_address_match` run over the same 673 rows, row by row.

| Matcher | Failing | dc_permits | nyc_permits | dc_sales | denver_permits |
|---|---|---|---|---|---|
| Before the batch (`bfaaed2`) | 116 of 673 | 77 | 36 | 2 | 1 |
| After the word half (`e477f25`) | 116 of 673 | 78 | 36 | 2 | 0 |
| Final (`764e349`), the script's dry run | **118 of 673** | 78 | 36 | 2 | 2 |

**The difference from the reconcile's 116 is four rows: three joined, one
left.**

| Row | Parcel | Change | Why |
|---|---|---|---|
| `1300 U ST SE 4` | `1300 4TH ST SE` | joined | The old score matched "4" to "4TH". The street is U. |
| `1600 S Broadway` | `1600 BROADWAY` | joined | The direction rule. |
| `1500 S PEARL ST 100` | `1500 PEARL ST` | joined | The direction rule. |
| `2901 Blake 160` | `2901 BLAKE ST` | left | The old matcher rejected it wrongly. "160" is a unit. |

By parcel, final: Navy Yard `1300 4TH ST SE` 60 of 128. `350 5TH AVE` 18 of
101, on each of two parcels. `1600 PENNSYLVANIA AVE SE` 10 of 15.
`1600 PENNSYLVANIA AVE NW` 5 of 15, on each of two parcels. `1500 PEARL ST`
1 of 1. `1600 BROADWAY` 1 of 100.

The `DELETE` was proved on local Postgres inside a transaction that was rolled
back: `--expect 117` refused, `--expect 118` reported 118 rows, and the table
held 673 rows before and after. **No local row was deleted.**

### Production count

Read-only, 2026-12-25, worker on `91058ad`. The 429 stored rows were read
through the worker machine and judged locally with the final matcher.

| Parcel | Failing | Rows |
|---|---|---|
| `dc493cc5` `1300 4TH ST SE` | 1 of 69 | `1300 U ST SE 4` |
| `8d9ee137` `4321 12` | 5 of 5, direction undecided | 2 permits and 1 sale at `4321 12TH PL NE`; 2 permits at `4321 12TH ST SE` |

**Total: 6 of 429.** By source: 5 `dc_permits`, 1 `dc_sales`. Denver 0 of 161,
New York 0 of 171, Santa Clara 0 of 2. Production's Navy Yard parcel does not
hold the 44th Street rows the local one does.

## Grep results

| Shape | Where else | Result |
|---|---|---|
| Empty filter means everything (NV-41) | Every script in `scripts/` | Only `requeue_parcels.py`: the id list, and `--sources`. Both fixed. |
| Adapter chosen by name (NV-01) | All uses of `get_adapter_for_county` and `COUNTY_ADAPTERS` | Four callers, all fixed. `requeue_empty_property.py --county` still filters by name, but the adapter check after it uses the state. |
| Fuzzy or substring address match (NV-02) | All adapters | San Jose pre-filters with `street_name in location`, a substring test. The matcher runs after it, so it only narrows. No other scorer. |
| Pattern with no `%` between number and street (FV-1) | The seven county queries | NYC sales was the only one. NYC permits compare `house__` exactly, which is right for that table. |
| Query with no order, or a low cap (FV-3) | The seven county queries | San Jose: 100 per resource, no order; CKAN's search has no useful one. Denver 100 per layer, Adams 100, DC permits 50 per layer, NYC permits 100: all ordered by date. A capped answer is still only logged. That is NEW-3, deferred, not widened here. |
| Street type missing from the map (FV-2) | San Jose's read | All types San Jose uses are now known. Other counties were not read for this. |
| First against last, whatever the unit (NV-20) | Backend and frontend | Only `compute_price_summary` and `PriceHistoryChart`. Both fixed. |
| A fee or other number stored as a valuation (NV-21) | All `permit_valuation=` sites | Denver stores `VALUATION` and San Jose `PERMITVALUATION`, both real valuations. The other five store none. DC was the only one. |
| Stored rows nothing re-checks (REC-1) | `upsert_property_event` | It is the only writer, and it never updates. So the DC fee also needs a data step. |

## Steps for you after the push

Order: **delete, requeue, UPDATE.** The delete comes first because the
property task's item count is every stored row for the parcel (CA-8). A requeue
before the delete would write the old count again.

Time: about 30 minutes in all. The requeue is about 15 of them.

### 0. Confirm the deploy (2 minutes)

```sh
git rev-parse HEAD
fly image show -a plotline-worker
```

Both worker machines must show `GH_SHA` equal to HEAD. Below, `<sha>` is that
value. The frontend deploys through Cloudflare Pages.

### 1. REC-1 delete (5 minutes)

Dry run:

```sh
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py"
```

Expected, from the 2026-12-25 read: `TOTAL: 6 of 429`, on the two parcels
above, and the first line names `<sha>`. If it prints anything else, stop and
read it.

**Decide CA-1 first.** Five of the six rows are on `4321 12`, where the rule
could not decide. One of its two streets may be the right one.

- Delete all six. This is what "never both directions" says, and the requeue
  will not save those five again either way:

  ```sh
  fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py --delete --expect 6"
  ```

- Or delete only the Navy Yard row and leave `4321 12` as it is:

  ```sh
  fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py --parcel dc493cc5-1b6e-4cad-b311-11b4418947c9"
  fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py --parcel dc493cc5-1b6e-4cad-b311-11b4418947c9 --delete --expect 1"
  ```

The run prints `Deleted N row(s).` A refusal prints `REFUSING` and deletes
nothing.

### 2. Full-scope requeue of the affected parcels (15 minutes)

**Selection rule: every parcel whose county and state have an adapter.** Every
one of them is affected, because the matcher judges every answer. Full scope,
not `--sources property`, because a property-only run leaves the page reading
the old task row (AA6).

Re-read the rule first. Expected: 35 rows.

```sql
SELECT id, county, state_fips, coalesce(normalized_address, address)
FROM parcels
WHERE (lower(county), state_fips) IN (('denver','08'), ('adams','08'),
  ('district of columbia','11'), ('santa clara','06'), ('new york','36'))
ORDER BY county, 4;
```

The 35 ids as read on 2026-12-25 (Adams 1, Denver 13, DC 7, New York 6,
Santa Clara 8):

```
ebe38b44-6263-4777-a4ee-47132467a9d5 39fc3efc-957f-4cd0-b177-57d7b2c510c0
71d85fbd-3ef1-45f4-b3e1-dfd551700ca4 742fc436-6dc5-4820-a9b3-b67758f01f33
0c223ec6-a1bd-4e1c-be64-89bd927ccd3d af8dcdf3-2c97-4057-8733-9612049ff2b7
bdf4bdcc-3e7f-4cb6-b918-2337c3a0a808 7376e923-596c-4b59-90b9-da3f178d9ed9
2758a216-8973-45b8-8a35-3f3fe1383b6e 7397388e-9b2f-40af-8c4b-cd92aa2184c5
2a4ca7b9-0db7-455b-acdb-49783036c767 1a67b7ae-e97e-45c6-8929-24933ffdc1cd
7ef10b5c-24ae-4279-bc49-2234431e38c8 2e34406d-73cc-42f8-abaa-f737ac441843
dc493cc5-1b6e-4cad-b311-11b4418947c9 0e0abf8c-bc5f-4681-a00d-5cb6e2134d0b
c829ed3c-146c-4440-91be-749c6ae1f960 ec9e29e1-1e0c-4742-a08d-20e876bd3ce3
8d9ee137-642e-412a-9a20-419a7c4f7433 7096731a-183b-4b17-b6ab-a6336acdc30e
a3628fd4-cc4d-4450-8863-44abf7e08ce5 1074e64b-d8db-4e67-8bef-01bce0fbf61a
64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1 d9b1aab9-1081-4fa8-afc0-288c8497416f
e513188c-7de4-435e-994e-98621d88a81b 9c35ceb0-e922-4971-87a4-1ae9aab7c8d9
09f35468-2695-49a1-b0ef-70823749b938 f247edea-d9e8-4840-ab81-aef4e7581a4c
e4146d5f-b95b-40d8-96f9-07532518545f 099336a2-1680-4500-843b-06c2b208ec30
9c128ab5-53e6-4a90-b504-2d64de509e35 189ff067-bcf9-48cb-a289-eb840d71cf13
7f8bd819-91ea-4a57-92fb-9b1d351ab5c3 b7c0f9aa-0418-4faf-895f-efc29c149cfd
2e30825d-d4af-4451-a8d5-b1eaca2138be
```

Dry run. Expected: the gate passes on `<sha>`, 35 parcels listed, 0 unknown
ids.

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --require-sha <sha> --dry-run <35 ids>"
```

The real run waits for admission slots, so it can outlive the ssh client. Run
it detached on the machine, as the step 4 pilot did (NORM-8):

```sh
setsid nohup sh -c 'python scripts/requeue_parcels.py --require-sha <sha> \
  <35 ids> > /tmp/batch2-requeue.log 2>&1; echo $? > /tmp/batch2-requeue.rc' \
  < /dev/null > /dev/null 2>&1 &
```

Then read `/tmp/batch2-requeue.rc` (expected `0`) and the log. Do not infer the
result from the client.

After the queue drains, three reads:

1. The REC-1 dry run again. Expected: `TOTAL: 0`, or 5 if `4321 12` was left
   in step 1. A fresh answer cannot save a row the same matcher rejects.
2. `fly logs -a plotline-worker` for `query hit its row cap`. A hit is NEW-3's
   trigger.
3. The same log for `direction undecided`. Expected: one parcel, `8d9ee137`.

### 3. The DC UPDATE (3 minutes)

Dry run:

```sql
SELECT count(*) FROM property_events
WHERE source = 'dc_permits' AND permit_valuation IS NOT NULL;
```

Expected: **72** after deleting all six rows in step 1. **76** if only the Navy
Yard row was deleted. It was 77 on 2026-12-25, before any delete. The requeue
does not change it: new DC permits are stored with no valuation.

The UPDATE, one line:

```sql
UPDATE property_events SET permit_valuation = NULL WHERE source = 'dc_permits' AND permit_valuation IS NOT NULL;
```

It must report the dry run's number. This form commits only on that number and
rolls back otherwise. Replace `72` in both places with the dry run's count. It
was run locally through `docker compose exec` with a wrong number: it printed
`rows 162`, rolled back, and the 162 rows kept their value. The `fly ssh`
quoting is the form this session's production reads used; the statement
inside it was not run in production.

```sh
fly ssh console -a plotline-worker -C "python -c \"from sqlalchemy import text; from app.db import SessionLocal; s = SessionLocal(); n = s.execute(text('UPDATE property_events SET permit_valuation = NULL WHERE source = :src AND permit_valuation IS NOT NULL'), {'src': 'dc_permits'}).rowcount; print('rows', n); s.commit() if n == 72 else s.rollback(); print('COMMITTED' if n == 72 else 'ROLLED BACK, expected 72')\""
```

The page is already right before this runs: `EventDetail.tsx` shows no
valuation for a `dc_permits` row. That guard can be deleted afterwards.

## Deviations

1. **The suffix is not left wholly out of the comparison (item 3).** Two known
   street types that differ still reject. `100 MAIN ST` against `100 MAIN AVE`
   were already tested as different, and Denver has both 16th St and E 16th
   Ave. A missing type passes. An unknown word after the name rejects. CA-3.
2. **FV-2 added more than PY, WY and BL.** The same read showed `CL`, `LP`,
   `EX`, `TR`, `SQ` and `HY` in use, each unknown to the map. `CI` is not used
   and was not added. `HY` was not checked against the Census.
3. **The cannot-decide count was taken locally, as asked, and was 0.** The
   production parcel was found later. The rule was already built by then.
4. **Order of your steps: delete before requeue.** The prompt lists the requeue
   first. CA-8 is the reason for the change.
5. **`--sources` with no source now refuses.** Same shape as NV-41, same
   script, same commit.
6. **One commit beyond one-per-concern: `67dfba9`.** An API on the older build
   sends no unit, and the chart treated that as a unit. Found while writing the
   deploy steps.
7. **`SUPPORTED_COUNTIES.md` was updated** for the matcher, the caps and the
   patterns. It described the old ones.
8. **Upstream reads.** Census geocoder: 8 addresses, for item 4. NYC feed:
   counts for item 6. San Jose: one read. DC layer: its limits and three
   counts. Production: two read-only reads through the worker, each in a
   read-only transaction.
9. **Another session committed during the batch** (`eb41759`, `910ed8e`). No
   file overlapped. CA-10.
10. **The local Docker stack was started by this session** (postgres, redis,
    api, titiler) and is still running.

## Not done

- CA-2: one extra direction outside Denver. Open.
- CA-4: two NYC sales in one building on one day are stored as one. Open, no
  count.
- CA-5: San Jose and numbered streets. Not checked; the one San Jose read was
  spent on FV-2.
- NEW-3: capped answers are only logged. Deferred, as instructed.
- NV-21 (b). Not in this batch.
