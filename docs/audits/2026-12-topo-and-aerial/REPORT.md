# Topo sheets and aerial mosaics: queue batches 5 and 6

2026-12-26. Investigate first, then build. NV-05 with NV-62, R1 with NAVY,
SA-13, and the hand-overs TM-5 and TM-6. Eight code commits on branch
`batch-5-6-imagery`, plus the docs commit that adds this file. **Committed,
not merged, not pushed, not deployed.** Production was read, read-only, and
nothing was written to it. No prediction was written.

*Later (2026-12-26, evening): merged, pushed and deployed that day as `0718df2`. The steps below were run that evening by a session under the owner's one-time authorization, split by source and with topo one parcel at a time. What was run and what it counted is in `WRITES.md`, beside this file. Two things here are wrong or overtaken: step 3 says "four worker slots", and the worker's concurrency is 2; and the owner's calls on TA-1 to TA-6 are in STATUS.md.*

| # | Commit | Fix | Finding |
|---|---|---|---|
| 1 | `190fb6e` | A topo sheet is selected only if it contains the parcel | NV-05 |
| 2 | `4bca9d1` | A run removes the stored card of a sheet it turned away | NV-05 |
| 3 | `3800376` | A null `sourceId` is no id | NV-62 |
| 4 | `ade7431` | The NAIP selector tracks the real uncovered area; four tiles | R1, NAVY |
| 5 | `6936caf` | The NAIP search pool is 200 items, not 50 | T4 (deviation 1) |
| 6 | `b146851` | A featured card is drawn from a year whose mosaic covers it | NAVY (deviation 2) |
| 7 | `3060886` | The topo search asks again after a gateway timeout | SA-13, CA-12 (item 1) |
| 8 | `1af8622` | A topo answer cut at the row cap removes no stored card | found by item 2 (deviation 3) |

## The short version

1. **The 504s are theirs, and our client made them failures.** TNM's gateway
   cuts a slow query off at 29 s. The same query asked again usually answers.
   Our client asked once. It now asks up to four times.
2. **Ten local decades have no sheet over the address. The fix removes 7
   of those cards.** The other 3 are on parcels whose TNM answer is cut at
   100 products, and a cut answer now removes nothing (commit 8).
3. **A fourth tile exists for 7 of Navy Yard's 10 short years.** The other 3
   have only two tiles in the collection.
4. **Local result.** Topo cards that miss their parcel: 79 of 324 before, 4
   of 317 after, all 4 on the three parcels at the TNM cap. NAIP
   cards short of their view: 56 of 368 before, 14 of 398 after, and none of
   the 14 has another tile that would help.
5. **Three things the brief did not ask for were needed** for the requeue
   and the re-render to do what they are for: the NAIP pool (commit 5), the
   featured card's choice of year (commit 6) and the guard on a cut topo
   answer (commit 8). All three are under Deviations.

## 1. The topo 504s

**Upstream, intermittent, and not an outage. Our part was asking once.**

What production saw on 2026-12-26, read from `timeline_request_tasks` at
08:10Z:

| Topo searches started on 2026-12-26 | Count | Time taken |
|---|---|---|
| Complete | 35 | median 4.3 s; 9 over 10 s; slowest 31.1 s |
| Failed, `504 Gateway Timeout` | 7 | 29.8 s to 34.0 s, every one |

So it was 7 of 42, not every search. The seven are `e4146d5f`, `9c128ab5`,
`189ff067` (03:56Z to 03:57Z) and `ebe38b44`, `742fc436`, `7096731a`,
`64a47cd8` (06:59Z to 07:13Z). STATUS.md names an eighth, `09f35468`; that
parcel has no topo task dated 2026-12-26 now. Why was not chased.

What the 504 is:

- The body is `{"message": "Endpoint request timed out"}` and it arrives at
  29.1 s to 29.4 s, every time. That is the gateway in front of TNM giving
  up on its own backend. Our client's timeout is 30 s, so the gateway always
  answers first.
- A 200 from TNM carries a `sciencebaseQuery` field: TNM forwards the search
  to ScienceBase. The slow part is behind TNM.
- The same query asked again usually answers in seconds.

It is not our request:

| Probe, 08:01Z to 08:04Z, one place | Result |
|---|---|
| Our exact query (`bbox`, `max=100`) | 504 at 29.2 s; again: 200 in 10.5 s; again: 504; again: 200 in 5.5 s |
| Same, `max=10` | 200 in 25.4 s |
| Same box, another dataset (`US Topo`) | 504 at 29.1 s |
| A point instead of a box | 200 in 4.8 s |
| TNM's `/datasets` list | 200 in 0.2 s |

The replay, 08:05Z to 09:04Z: the app's box query and a point query for
each of the 51 local parcels, each asked up to six times, 2 s apart. 244
requests in all. Every failure was the same 504, at 27.2 s to 30.4 s. The
median answer took 2.4 s.

| First pass over each parcel | Box query (the app's) | Point query |
|---|---|---|
| Answered at the first attempt | 25 of 51 | 29 of 51 |
| Answered within four attempts | 50 of 51 | 45 of 51 |
| Answered at the fifth or sixth | 1 | 3 |
| Not answered in six | 0 | 3 |

- In that hour TNM was worse than production had seen it: half of first
  attempts failed, against 7 of 42 earlier in the day. The replay ran two
  clients at once for part of the hour, which may have added to it.
- Asking again is what works. With four attempts the app's query completes
  for 50 of 51 parcels; asked once, for 25.
- A query that had just been answered was not safe either: repeated within
  the hour, 12 of 32 failed at the first attempt.

What was ours: `search_usgs_topo_products` made one request and raised on
the 504. Commit 7 makes up to four attempts and starts none after 95 s.

**How to tell when it is back.** It was never fully away, so the test is a
rate. The probe asks about six places it picks at random, as a requeue asks
about places TNM has not just answered for:

```sh
for i in 1 2 3 4 5 6; do
  b=$(python3 -c "import random; x=random.uniform(-120,-75); y=random.uniform(31,47); print(f'{x:.4f},{y:.4f},{x+0.035:.4f},{y+0.027:.4f}')")
  curl -s -o /dev/null -m 40 -w "%{http_code} %{time_total}s\n" -G \
    https://tnmaccess.nationalmap.gov/api/v1/products \
    --data-urlencode "datasets=Historical Topographic Maps" \
    --data-urlencode "bbox=$b" --data-urlencode max=100 --data-urlencode outputFormat=JSON
done
```

- 5 or 6 answers of `200`: as good as it was when production got 35 of 42
  with no retry. Run the requeue.
- Half or more `504`: it is as it was during this session's replay. With
  the retry, 50 of 51 box queries completed in that state. Wait if the
  requeue can wait.
- After the requeue, the count that matters is failed topo tasks (step
  3.4).

## 2. Decades with no containing sheet

**Ten decades, on ten parcels. The fix as built removes seven of those
cards.**

The local database holds 324 topo cards on 51 parcels. 79 of them, on 22
parcels, are a sheet that does not contain the address. Replaying today's
TNM answers through the new selection:

| What happens to the 79 | Cards |
|---|---|
| Replaced by a sheet of the same decade that contains the address | 68 |
| Removed: the decade has no containing sheet | 7 |
| Kept, still wrong: the answer was cut at TNM's 100-product cap | 4 |

The other 245 cards keep the sheet they have. No decade gains a card.

The seven removed, with how far the address is from the stored sheet:

| Parcel | Decade | Distance | Featured card |
|---|---|---|---|
| `800643ba` | 1930s | 44 m | Navy Yard |
| `32406afb` | 1930s | 315 m | |
| `f4c63907` | 1880s | 587 m | |
| `e7fabe0d` | 1880s | 1,184 m | |
| `70a496c7` | 1970s | 1,404 m | Stapleton |
| `c78a1019` | 1990s | 1,419 m | RiNo |
| `1aecb2fe` | 1970s | 1,610 m | |

Of all 79 wrong cards, 10 are within 200 m of their sheet and 42 within
1 km. The median is 888 m.

**The four kept, and why the count is 10 and not 7 or 11.** Three parcels in
Manhattan (`5c27245c` Hudson Yards, `81b2d663`, `d2a82e6b`) have a box that
holds 131 products. TNM returns 100, sorted by title. A point query for the
same address is not cut (at most 77 products for any local parcel), so it
shows what the cut answer hides:

| Parcel | Decade | In the cut answer | In the point answer |
|---|---|---|---|
| `5c27245c` | 1880s | neighbours only | **a sheet over the address** |
| `5c27245c`, `81b2d663`, `d2a82e6b` | 1930s | neighbours only | none over the address |

- The three 1930s decades have no containing sheet. With the seven above
  that makes ten.
- Hudson Yards' 1880s has one, past the cut. As first built, the fix would
  have removed that card: an eleventh removal, and a wrong one. Commit 8
  stops it. A cut answer now removes nothing, so these four cards stay as
  they are until the answer is whole.
- For every other parcel the box answer is whole (`total` equals the number
  returned), and the point answer agrees with it: no containing sheet
  appears in one and not the other. One parcel's point query never answered
  (`4c907c91`); its box answer is whole.

Whether to page the query or ask by point is the owner's open decision (T3,
L6). The evidence for it is new: STATUS.md TA-1.

## 3. A fourth NAIP tile for Navy Yard

Navy Yard is parcel `800643ba`. Its search returns 44 items, under the cap.
Coverage is the share of the pipeline's 1,250 m view inside the union of the
tiles' footprints.

| Year | Tiles in the collection | Stored now | Best three | Best four |
|---|---|---|---|---|
| 2011 | 6 | 3 tiles, 87.8% | 87.8% | **100%** |
| 2012 | 2 | 2 tiles, 67.5% | 67.5% | 67.5% |
| 2013 | 4 | 3 tiles, 87.7% | 87.7% | **100%** |
| 2014 | 2 | 2 tiles, 67.5% | 67.5% | 67.5% |
| 2015 | 4 | 3 tiles, 87.7% | 87.7% | **100%** |
| 2016 | 2 | 2 tiles, 67.5% | 67.5% | 67.5% |
| 2017 | 4 | 2 tiles, 68.0% | 88.0% | **100%** |
| 2018 | 6 | 3 tiles, 87.7% | 87.7% | **100%** |
| 2021 | 6 | 3 tiles, 86.2% | 86.2% | **100%** |
| 2023 | 6 | 3 tiles, 82.1% | 82.1% | **100%** |
| 2025 | 2 | not stored locally | 55.3% | 55.3% |

- **Yes for seven years:** 2011, 2013, 2015, 2017, 2018, 2021, 2023. The
  address is near where four quads meet (`3807601_sw`, `3807609_nw`,
  `3807708_se`, `3807716_ne`), and four tiles cover the whole view.
- **No for three:** 2012, 2014 and 2016 are Virginia flights. Only the two
  quads on the Virginia side were published, so no third or fourth tile
  exists. These cards stay at 67.5%.
- **2025 is new and short.** Two Virginia tiles, 55.3%. Production already
  serves it: its worst NAIP card reads 0.553. It matters for the featured
  card; see commit 6.

## The fixes

Tests ran in the compose container at `1af8622`: **1046 passed, 68
skipped**; `ruff check`, `ruff format --check` and `mypy` clean. With the
whole repository mounted: **1113 passed, 1 skipped**. Before the batch:
1002 and 1069.

"Fix removed" below means the named line was put back to what it was, the
named tests were run, and the file was restored. Fixes 1 to 7 were done in
one pass at `3060886`, fix 8 when it was written.

### 1. NV-05: only a sheet that contains the parcel (`190fb6e`)

`select_topo_items` takes the parcel's point. A sheet is a candidate only if
its TNM `boundingBox` contains the point, edges included
(`sheet_contains_point`). A sheet with no readable extent is not a
candidate. Ranking among candidates is unchanged. `_fetch_usgs_topo` now
receives the point.

| Test | Result with the containment test removed |
|---|---|
| `test_the_sheet_over_the_parcel_beats_a_finer_sheet_next_door` | failed: `['next-door'] == ['over']` |
| `test_a_decade_with_no_sheet_over_the_parcel_selects_nothing` | failed: `['next-door-1955', 'over-1963'] == ['over-1963']` |
| `test_a_sheet_with_no_readable_extent_is_not_selected` (3 cases) | failed: `['no-extent'] == []` |
| `test_topo_serves_the_sheet_over_the_parcel_not_the_better_ranked_neighbour` (through the pipeline) | failed |
| `test_a_parcel_on_the_sheet_edge_is_on_the_sheet` | passes either way; it guards against a strict comparison |

### 2. NV-05, the other half: stored wrong cards (`4bca9d1`)

`sheets_not_containing_point` returns, by decade, the ids of the sheets the
selector turned away. `_search_and_persist_topo` passes them to
`reconcile_source_snapshots` as `suppressed`, as the NAIP gate does.

- A decade with a containing sheet keeps its row and gets that sheet. That
  was already true once commit 1 selects it.
- A decade with none: the stored card is deleted if its sheet is one the
  response named. The decade's ledger row is `suppressed`,
  `topo_no_point_coverage` (a new reason), naming the sheets.
- A stored sheet the response did not return is left alone. It was not
  looked at. This is the reconcile's existing rule: the delete is about an
  item, not a period.

| Test | Result with `suppressed=rejected` removed |
|---|---|
| `test_topo_removes_the_stored_card_of_a_sheet_it_turned_away` | failed: the 1950s card is still served |
| `test_the_sheets_turned_away_are_named_by_decade` | unit test of the mapping; not affected by this removal |
| `test_topo_replaces_a_stored_neighbour_when_the_decade_has_a_sheet_over_the_parcel` | passes; it fails with fix 1 removed |
| `test_topo_keeps_a_stored_card_the_response_does_not_name` | passes either way; it pins the limit above |

### 3. NV-62: a null `sourceId` (`3800376`)

`extract_source_id` returns `""` for a key that is present and null. The
product then takes L6's path: skipped, `suppressed` / `topo_no_source_id`.

| Test | Result with `str(item.get("sourceId", ""))` back |
|---|---|
| `test_a_product_with_no_source_id_has_an_empty_one[{"sourceId": None}]` | failed: `'None' == ''` |
| `test_topo_product_with_a_null_source_id_is_not_stored_as_none` | failed: `{'1950s': 'None'} == {}` |

Production holds no topo scene with the id `None` (read 08:25Z: 0). So NV-62
never happened there. Its verdict was UNVERIFIABLE-LOCALLY until that read.

### 4. R1 and NAVY: the NAIP selector (`ade7431`)

`select_naip_items` keeps the uncovered part of the view as a polygon and
subtracts each picked tile's footprint from it. Each pick is the tile that
covers most of what is left. It stops at 95% covered, at a tile that adds
nothing, or at four tiles.

- Overlap is no longer counted twice, and an L-shaped remainder keeps both
  arms. Those were R1's two causes.
- A tile is measured by its `geometry`, falling back to its `bbox`. A bbox
  is the envelope of a slightly rotated footprint and overstates it.
- Unchanged: the single-tile path without a viewport, the mid-summer
  tie-break, and "a tile with no bbox is taken and ends the group".
- One latent crash is gone: a bbox with a non-numeric value raised
  `ValueError` in the old selector.

The nine cases of R1, in `tests/test_stac.py`:

| Case | Test | Old selector (`stac.py` as on `main`) |
|---|---|---|
| 1 | `test_naip_one_tile_over_the_whole_view_is_a_group_of_one` | passes |
| 2 | `test_naip_two_tiles_straddling_the_view_are_both_taken_larger_first` | passes |
| 3 | `test_naip_equal_overlap_goes_to_the_tile_nearer_mid_summer` | passes |
| 4 | `test_naip_a_group_holds_at_most_four_tiles` | **failed**: `3 == 4` |
| 4 | `test_naip_max_tiles_per_year_is_respected` | passes |
| 5 | `test_naip_stops_at_the_coverage_target` | passes |
| 6 | `test_naip_a_tile_that_adds_nothing_is_not_taken` | passes |
| 7 | `test_naip_a_viewport_with_no_area_gets_the_single_mid_summer_tile` | passes |
| 8 | `test_naip_a_tile_with_no_usable_bbox_scores_zero_and_ends_the_group` | passes for a missing or short bbox; **failed** for a non-numeric one (the crash) |
| 9 | `test_naip_an_l_shaped_remainder_is_covered_on_both_arms` | **failed**: `['corner', 'east']`, 79% of the view |
| NAVY | `test_naip_four_quads_meeting_inside_the_view_are_all_taken` | **failed**: `['ne', 'nw', 'sw']` |
| R1, cause 1 | `test_naip_overlap_between_neighbours_is_not_counted_twice` | **failed**: stopped at `['west', 'south-east']`, 92% |
| footprint | `test_naip_coverage_is_measured_on_the_footprint_not_its_envelope` | **failed**: `['half']` |

Case 4 used to read "four candidates return exactly three". It now asserts
four of five. Case 9 used to ask for the observed result. It now asserts
that all three tiles are taken and the view is covered.

With only the cap put back to three, cases 4 and NAVY fail and the rest
pass. With the footprint replaced by its envelope, the footprint test fails.

### 5. The NAIP search pool (`6936caf`), deviation 1

`max_items` for NAIP goes from 50 to 200. `search_stac` already pages at
100.

| Test | Result with the cap back at 50 |
|---|---|
| `test_naip_search_pool_reaches_the_oldest_year_of_a_dense_parcel` | failed: `'2010'` is not among the served years |

### 6. The featured card's year (`b146851`), deviation 2

`render_preview` takes the newest NAIP year whose tiles together cover the
card's extent, by footprint (`newest_covering`, with
`imagery.scene_footprints`). If none covers, the latest year, as before.

| Test | Result with the primary tile alone |
|---|---|
| `test_the_card_takes_the_newest_year_whose_mosaic_covers_it` | failed: took 2025, expected 2023 |
| `test_the_card_takes_the_newest_year_when_it_covers` | passes either way |
| `test_the_card_falls_back_to_the_latest_year_when_none_covers` | passes either way |

`scene_footprints` reads geometry and returns nothing on SQLite, so it has
no unit test. It was run against the local PostgreSQL copy (table below).

### 7. The topo retry (`3060886`)

`_get_with_retry`: up to four attempts on 500, 502, 503, 504, a read timeout
or a connect error, with 1 s, 2 s and 4 s between them, and no new attempt
after 95 s. A 4xx is returned at once. When the attempts run out the last
response is returned and `raise_for_status` fails the search, as before.

| Test | Result with one plain `client.get` |
|---|---|
| `test_a_gateway_timeout_is_asked_again` | failed: `HTTPStatusError` 504 |
| `test_a_read_timeout_is_asked_again` | failed: `ReadTimeout` |
| `test_a_search_that_never_answers_fails_and_is_not_empty` | failed: no waits were made |
| `test_no_attempt_starts_once_the_time_budget_is_spent` | failed: no waits were made |
| `test_a_refusal_is_not_asked_again` | passes either way |

Worst case, one topo search takes about 125 s where it took 30 s. The task's
soft limit is 1,800 s and topo runs beside the other sources.

### 8. A cut answer removes nothing (`1af8622`), deviation 3

`_search_and_persist_topo` names no sheet as turned away when the answer
came back at the row cap. A containing sheet in a cut answer still replaces
a stored neighbour. The decade gets no `suppressed` row; the whole-source
row is `indeterminate`, as it already was for a cut answer.

| Test | Result with the guard removed |
|---|---|
| `test_topo_keeps_a_stored_card_when_the_answer_was_cut_at_the_cap` | failed: the 1950s card is gone |

The other 44 topo tests pass either way.

## Local before and after

Both counts are the report's two queries (step 2), run on the local
database and on a copy of it after the new code ran (deviation 5).

| | Before | After |
|---|---|---|
| **Topo cards** | 324 | 317 |
| Topo cards whose sheet does not contain the parcel | **79** | **4** |
| Parcels with such a card | 22 of 51 | 3 |
| **NAIP cards** | 368 | 398 |
| NAIP cards with more than 5% of the view uncovered | **56** | **14** |
| Parcels with such a card | 12 of 51 | 6 |
| Worst NAIP card, share of the view covered | 60.1% | 55.3% |
| NAIP cards of four tiles | 0 | 37 |

**Topo.** 68 replaced, 7 removed, 4 kept wrong on the three parcels at the
cap (section 2). The run's ledger: 313 `ok`, 7 `suppressed` /
`topo_no_point_coverage`, 3 whole-source `indeterminate`. No stored wrong
card is a sheet the answer failed to name.

**NAIP.**

- Of the 56 short cards, 46 now cover 95% of their view. The other 10 are
  still short, and one of them improved.
- 30 cards are new: the 2024 flight on 16 parcels and the 2025 flight on 14,
  which the local database had not fetched. 4 of the 30 are short. That is
  why the worst card is lower than before: it is a new 2025 card.
- No card covers less than it did. 47 cards gained tiles, on 8 parcels.
- All 14 short cards already hold every tile of their year that adds
  anything. No choice of that year's tiles reaches 95%.

| Parcel | Years still short |
|---|---|
| `800643ba` (Navy Yard) | 2012, 2014, 2016, 2025 |
| `5c27245c` (Hudson Yards) | 2010, 2023, 2025 |
| `f4c63907` | 2010, 2023, 2025 |
| `ab4104b7` | 2023, 2025 |
| `81b2d663`, `d2a82e6b` | 2010 |

No NAIP card's parcel is outside all of its tiles, before or after.

## Steps after the merge and deploy

None of these was run by this session except the reads in step 2, which are
production's "before". `<sha>` is the deployed commit, which must contain
`1af8622`. The requeue runs on a `plotline-worker` machine, because
`--require-sha` vouches for the machine it runs on.

### Step 1. Gates

1. `fly image show -a plotline-worker`: `GH_SHA` is `<sha>` on both machines.
2. The TNM probe from section 1.

### Step 2. The two counts, before

One read-only command. It prints three lines.

```sh
fly ssh console -a plotline-worker -C "python -c \"
from sqlalchemy import text
from app.db import SessionLocal
s = SessionLocal()
s.execute(text('SET TRANSACTION READ ONLY'))
print('parcels', s.execute(text('''SELECT count(*) FROM parcels ''')).fetchall())
print('topo: cards, not containing, parcels', s.execute(text('''SELECT count(*), count(*) FILTER (WHERE NOT ST_Covers(s.bbox, p.point)), count(DISTINCT ps.parcel_id) FILTER (WHERE NOT ST_Covers(s.bbox, p.point)) FROM parcel_scenes ps JOIN scenes s ON s.id=ps.scene_id JOIN parcels p ON p.id=ps.parcel_id WHERE ps.source='usgs_topo' ''')).fetchall())
print('naip: cards, short, parcels, worst', s.execute(text('''WITH g AS (SELECT ps.parcel_id, ps.group_key, ST_Envelope(ST_Buffer(p.point::geography, 1250)::geometry) AS v, array_prepend(ps.scene_id, coalesce(ps.mosaic_scene_ids, '{}')) AS ids FROM parcel_scenes ps JOIN parcels p ON p.id = ps.parcel_id WHERE ps.source = 'naip'), c AS (SELECT g.parcel_id, g.group_key, ST_Area(ST_Intersection(ST_Union(coalesce(s.footprint, s.bbox)), g.v)) / ST_Area(g.v) AS covered FROM g JOIN scenes s ON s.id = ANY(g.ids) GROUP BY g.parcel_id, g.group_key, g.v) SELECT count(*), count(*) FILTER (WHERE covered < .95), count(DISTINCT parcel_id) FILTER (WHERE covered < .95), round(min(covered)::numeric, 3) FROM c ''')).fetchall())
s.rollback()\""
```

Production at 2026-12-26T08:25Z, on `3a2ba2c`, before any of this batch:

| | Cards | Wrong or short | Parcels |
|---|---|---|---|
| Parcels | 175 | | |
| Topo cards whose sheet does not contain the parcel | 1,090 | **203** | 67 |
| NAIP cards with more than 5% of the view uncovered | 1,219 | **143** | 29 |

The worst NAIP card covers 55.3% of its view. No NAIP tile in a served card
lacks a footprint, and no topo sheet lacks a bbox, so both counts are
complete.

### Step 3. One requeue, every parcel, topo and NAIP together

1. **The ids, to a file on the machine.** `'x'` refuses to overwrite.

   ```sh
   fly ssh console -a plotline-worker -C "python -c \"
   from sqlalchemy import text
   from app.db import SessionLocal
   s = SessionLocal()
   s.execute(text('SET TRANSACTION READ ONLY'))
   ids = [str(r[0]) for r in s.execute(text('SELECT id FROM parcels ORDER BY id'))]
   open('/tmp/b56-ids.txt', 'x').write(' '.join(ids))
   print(len(ids), 'ids written')\""
   ```

2. **Dry run.** On the machine, with the ids from the file:

   ```sh
   python scripts/requeue_parcels.py --require-sha <sha> \
     --sources naip,usgs_topo --dry-run $(cat /tmp/b56-ids.txt)
   ```

   It must pass the SHA gate and list as many parcels as step 3.1 printed,
   each with the scope `naip, usgs_topo` and nothing else. If the number
   differs, stop.

3. **The run.** The same command without `--dry-run`, with
   `--max-wait-minutes 240`, detached, with its log and exit code in files,
   as the batch 2 requeue was launched (`../2026-12-county-answers/WRITES.md`,
   step 2). The default wait is 60 minutes for the whole run. 175 parcels
   through four worker slots can pass that when TNM is slow, because a topo
   search can now take 125 s. A killed client does not stop the run
   (NORM-8), so do not start it twice.

4. **Outcomes, when the queue is empty.** `<launch>` is the launch time.

   ```sql
   SELECT t.source, t.status, count(*)
   FROM timeline_request_tasks t
   JOIN timeline_requests r ON r.id = t.timeline_request_id
   WHERE r.origin = 'heal' AND r.created_at >= '<launch>'
   GROUP BY 1, 2 ORDER BY 1, 2
   ```

   Any `usgs_topo` task that is `failed` kept its cards as they were. Requeue
   those parcels alone with `--sources usgs_topo`, dry run first, after the
   probe reads well. This is also what clears SA-13's four parcels and
   CA-12's topo tasks.

### Step 4. The two counts, after

The command of step 2 again. How to read it:

- **Topo.** A card still not containing its parcel is one of three things:
  a parcel whose topo task failed in step 3.4; a parcel whose answer was
  cut at the cap (its whole-source ledger row is `indeterminate`; TA-1); or
  a stored sheet the answer did not name, of which there were none
  locally. This lists them:

  ```sql
  SELECT left(ps.parcel_id::text, 8), ps.group_key, s.item_id
  FROM parcel_scenes ps JOIN scenes s ON s.id = ps.scene_id
  JOIN parcels p ON p.id = ps.parcel_id
  WHERE ps.source = 'usgs_topo' AND NOT ST_Covers(s.bbox, p.point)
  ORDER BY 1, 2
  ```

- **Topo, the parcels at the cap.** Their wrong cards stay (TA-1). Three
  production parcels had such a row before this batch:

  ```sql
  SELECT count(DISTINCT r.parcel_id)
  FROM timeline_task_years y
  JOIN timeline_request_tasks t ON t.id = y.task_id
  JOIN timeline_requests r ON r.id = t.timeline_request_id
  WHERE y.source = 'usgs_topo' AND y.group_key = '*'
    AND y.outcome = 'indeterminate' AND r.created_at >= '<launch>'
  ```

- **Topo, the cards removed.** The ledger names every decade that lost or
  was refused a card:

  ```sql
  SELECT count(*), count(DISTINCT r.parcel_id)
  FROM timeline_task_years y
  JOIN timeline_request_tasks t ON t.id = y.task_id
  JOIN timeline_requests r ON r.id = t.timeline_request_id
  WHERE y.source = 'usgs_topo' AND y.reason = 'topo_no_point_coverage'
    AND r.created_at >= '<launch>'
  ```

- **NAIP.** A card still short is a year whose tiles do not reach 95%
  between them. Locally all 14 that remain are that. The card count rises
  where a parcel had not yet fetched the 2024 or 2025 flights.

### Step 5. The featured cards (TM-5)

The six JPEGs are files in the repository (`backend/static_data/featured/`),
rendered by `make featured` from the **local** database. So the local
database has to hold the new selection first.

1. Local stack up, worker included, on the merged code.
2. Requeue NAIP for the six featured parcels locally, dry run first:

   ```sh
   docker compose exec api python scripts/requeue_parcels.py \
     --skip-deploy-check --sources naip --dry-run <six ids>
   ```

   The ids: `SELECT fl.slug, fl.parcel_id FROM featured_locations fl ORDER BY 1`.

3. **Count first.** What each card will be drawn from. The card is the
   newest year at `1.000`:

   ```sql
   WITH f AS (
     SELECT fl.slug, p.id,
       ST_MakeEnvelope(p.longitude - 700/(111320.0*cos(radians(p.latitude))), p.latitude - 300/111320.0,
                       p.longitude + 700/(111320.0*cos(radians(p.latitude))), p.latitude + 300/111320.0, 4326) AS ext
     FROM featured_locations fl JOIN parcels p ON p.id = fl.parcel_id)
   SELECT f.slug, ps.group_key, 1 + coalesce(cardinality(ps.mosaic_scene_ids), 0) AS tiles,
     round((SELECT ST_Area(ST_Intersection(ST_Union(s.footprint), f.ext)) / ST_Area(f.ext)
            FROM scenes s
            WHERE s.id = ANY(array_prepend(ps.scene_id, coalesce(ps.mosaic_scene_ids, '{}'))))::numeric, 3) AS covered
   FROM f JOIN parcel_scenes ps ON ps.parcel_id = f.id AND ps.source = 'naip'
   ORDER BY 1, 2
   ```

   On this session's copy of the local database, after the replayed run:

   | Card | Drawn from | Before this batch's code |
   |---|---|---|
   | `navy-yard-capitol-riverfront` | 2023, 4 tiles, all of the card | 2025, 2 tiles, 59.3% of the card |
   | `hudson-yards` | 2025, 3 tiles, all of the card | the same |
   | `rodanthe-outer-banks` | 2025, 1 tile | the same |
   | the three Denver cards | 2023, 1 tile | the same |

4. `make featured`, look at the six pictures, commit the ones that changed,
   push.

No picture was rendered by this session. Rendering reads the imagery itself
from Planetary Computer, which the brief did not allow.

## Grep for the shape

Each row below is in STATUS.md, section "Topo sheets and aerial mosaics".

| Shape | Where else | State |
|---|---|---|
| A stored card of the wrong place survives because the run only filters (NV-05) | NAIP has the gate and passes `suppressed`. **Landsat and Sentinel-2:** the point filter runs before selection and its rejects are not passed on, so a year whose every scene misses the parcel is `absent` / `no_covering_item` and a card stored earlier stays | TA-2. Not fixed. Local: 0 of 2,193 Landsat and 0 of 611 Sentinel-2 cards miss their parcel |
| `str()` of an id that may be null (NV-62) | `imagery.py`, `SelectedScene.from_stac_item`: `str(item.get("id"))`. A STAC item with no id would be stored as `None` | TA-3. Not fixed. STAC requires an id; no local scene has that id |
| An area judged on a tile's envelope, or on one tile of several (R1) | `preview_renderer.py`: fixed, commit 6. `filter_items_intersecting_bbox` still uses the envelope, as a loose pre-filter in front of the selector, which now measures the footprint | Fixed where it decided something |
| A capped pool that loses the far end (T4) | Topo: `max=100`, sorted by title (T3, L6) | TA-1. The deletion is guarded (commit 8); the cap is the owner's open decision |
| A delete decided on a cut answer (commit 8) | NAIP: on a pool at its cap, a year whose only tiles in the pool miss the parcel is `suppressed`, and a stored card made of those tiles is removed | TA-6. Not fixed. No local pool reaches the new cap of 200; the largest is 56 |
| A client that asks once (SA-13) | `ckan.py` and `socrata.py` make one request. ArcGIS, the Census, the geocoder, the STAC search and the SAS signer retry | TA-4. CA-12 already records CKAN. Not fixed |

## Deviations

1. **The NAIP pool, commit 5.** Not in the brief. On 2026-12-26 three of
   the 51 local parcels (Hudson Yards and both 350 5th Ave parcels) return
   exactly 50 of 56 items, newest first: all of 2010 and three of 2011's four
   tiles are past the cap. On that pool the requeue never sees 2010, and sees
   one 2011 tile that does not contain the parcel, so both cards stay as they
   are and the new selector cannot repair them. T4 had this as an unmeasured
   risk; the 2024 and 2025 flights made it real. The cap is 200.
2. **The featured card's year, commit 6.** Not in the brief. Without it the
   TM-5 re-render replaces Navy Yard's black corner with a larger one,
   because the renderer falls back to the latest year and that is 2025.
3. **The guard on a cut topo answer, commit 8.** Not in the brief. Item 2
   found that the fix as first built removes Hudson Yards' 1880s card
   although a sheet over the address exists past TNM's cut. The owner's
   rule is that a decade with no containing sheet loses its card, and a
   cut answer does not show that. The cost: four local wrong cards stay.
   Removing the one line restores the removal.
4. **More upstream reads than items 1 to 3 name.** All are searches, none is
   imagery.
   - Planetary Computer: the pipeline's NAIP search for each of the 51 local
     parcels, and an uncapped one for the three at the cap. 54 requests.
     Item 3 needs one. The "after" count for NAIP needs the rest.
   - TNM: for each local parcel, the pipeline's box query and a point query.
     244 requests over an hour, and about a dozen probes before it. Item 2
     needs the box query. The point query is what showed the cut answers
     were hiding a sheet.
5. **Local "after" was measured on a copy.** The local database was not
   changed. It was copied to `plotline_b56`; the pipeline's own persist
   functions (`_search_and_persist_source` for NAIP,
   `_search_and_persist_topo`) ran against the copy with the upstream
   searches replaced by the captured answers; the copy was counted and then
   dropped. No local worker ran. The topo capture kept each product's id,
   date, extent and bounding box but not its download address, so the copy's
   topo rows carried a placeholder address. Nothing counted here reads it.
6. **A sheet with no readable extent is treated as not containing the
   parcel,** and a stored card of one is removed like any other. The rule is
   containment. TNM sent a `boundingBox` on every product seen.
7. **Containment includes the sheet's edge,** as `ST_Covers` does in the
   count.
8. **R1's case 8 keeps the old behaviour** (a tile with no bbox is taken and
   ends the group). Only cases 4 and 9 changed what they assert.
9. **TM-6 is not touched.** No step above uses
   `remove_uncovered_snapshots.py`. The requeue removes the wrong cards
   itself, and that script condemns NAIP rows by year from Planetary
   Computer; it has no topo path. TM-6 stays recorded and unfixed.
10. **The detached launch is not written out.** The requeue command is
   given; the launcher is the owner's from batch 2. This session ran no
   requeue script, dry or not, because CLAUDE.md reserves them.

## Session notes

- Production reads, all through `fly ssh … -C` in a read-only transaction:
  topo task outcomes for 2026-12-26 (08:07Z, 08:10Z) and the counts of step
  2 (08:25Z). `fly image show` at 08:06Z: both worker machines on `3a2ba2c`.
- `main` was at `2988da1` throughout, one commit ahead of `origin/main`. No
  other session committed.
- No frontend file was changed.
- `6936caf`'s message was amended once, before anything referred to it: its
  first version said the capped pool would replace the 2011 cards, and the
  check showed they would be left as they are.
- Not done: no four-tile mosaic was rendered through the tile proxy. The
  page and the preview renderer both loop over any number of tiles, and the
  tile proxy's `cog` index has no upper bound.
