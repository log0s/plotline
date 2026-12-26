# Stored addresses: SP-2, SP-3, SP-4 and the parcels that are not properties

2026-12-25. Build mode for items 1 to 3, investigate mode for item 4. Three
code commits on branch `stored-addresses`, `a8e96bb`, `851adaa` and `5241e7d`,
plus the docs commit that adds this file. `main` is untouched at `8ffdac3`.

**Later (2026-12-26):** merged, pushed and deployed as `c78a5d6`, read
06:40Z. The four writes of "Steps for you" ran that day under the owner's
authorization: `WRITES.md`. Every count below is as read before them; the 31
parcels listed under item 4 no longer exist.

**Deploy state, 2026-12-26T06:00Z. Nothing here is merged, pushed or
deployed.** `origin/main` is `8ffdac3`, and `fly image show` gives
`GH_SHA=8ffdac3` on both worker machines. Production still geocodes a bare
street, and neither script exists on the worker yet.

Nothing was written to production. Production was read, read-only, on
2026-12-26 between 05:29Z and 05:49Z. Every read ran in one transaction
opened with `SET TRANSACTION READ ONLY`.

Rows: SP-1 to SP-4, AA4 and NORM-6 are updated in
`../2026-08-second-audit/STATUS.md`, and the new rows SA-1 to SA-10 are in its
section "Stored addresses (2026-12-25)".

## What is true now

- **A typed street with no city, state or ZIP is refused** with a 422 that
  says what it needs (`a8e96bb`). Both search boxes post to the one route, so
  both are covered. A picked suggestion is never refused.
- **The repair script exists and has not run against production**
  (`851adaa`). It asks the Census for the stored text with the ZIP at the
  stored point, and takes the answer only within 100 m.
- **The delete script exists and has not run against production**
  (`5241e7d`).
- Backend at `5241e7d`: 1062 passed, 1 skipped with the whole repository
  mounted, as CI has it; 995 passed, 68 skipped in the compose container,
  where the PostgreSQL tests and the repository-root tests skip. `ruff` and
  `mypy` are clean on `app/`, `tests/` and both new scripts.
- No frontend file changed. The frontend tests were not run.
- **Visits are not recorded, so "visited more than once" has no answer**
  (SA-1). What the database does hold is under item 4.
- **Production's three landing-page chip parcels each have a Census-address
  twin** 84 m, 159 m and 233 m away (SA-2). The repair leaves them alone.

## Steps for you after the merge and the deploy

The branch is three code commits and one docs commit on top of `8ffdac3`.
Each step below has its dry run first. No count is predicted here; where a
number appears it is what this session read, with its time.

### 0. Confirm the deploy

```sh
fly image show -a plotline-worker
fly image show -a log0s-plotline-api
```

Both worker machines and the API must show `GH_SHA` equal to the merged
HEAD. Below, `<sha>` is that value. Both scripts print it on their first
line.

### 1. The repair (dry run about 3 minutes)

Dry run. It asks the Census about each of the 43 typed-text parcels, up to
three lookups each with half a second between, and writes nothing:

```sh
fly ssh console -a plotline-worker -C "python scripts/repair_stored_addresses.py"
```

If the client drops, nothing is lost: run it again. For each parcel id it
prints the stored address, then either the Census address with what was asked
and the distance, or each reason it was left alone. Read before writing:

- **Every `old` and `new` pair.** The check is yours: the list is 43 long.
  Look hardest at a house number under 100, where the distance cannot tell
  one half of a split street from the other (SA-3).
- **`left alone: ... m from the stored point`.** A near miss is visible with
  its distance and can be taken alone in a second run:
  `--parcel <id> --max-distance-m 250`.
- **`left alone: parcel ... holds ... already (NORM-6)`.** A twin. Not
  written, by design (SA-2).
- **`NOT ASKED, the Census failed`.** An outage, not a verdict. The dry run
  exits 1 and the write refuses. Run it again later.
- The last block lists the changing parcels that are in a county with an
  adapter. That is step 3's list.

Then the write, with `N` as the number of changes the dry run printed.
Detached on the machine, as batch 3's requeue was, so a dropped client cannot
hide the result (NORM-8):

```sh
setsid nohup sh -c 'python scripts/repair_stored_addresses.py --write --expect N \
  > /tmp/stored-repair.log 2>&1; echo $? > /tmp/stored-repair.rc' \
  < /dev/null > /dev/null 2>&1 &
```

Read `/tmp/stored-repair.rc` and the log. The write asks the Census again and
refuses, writing nothing, if the number of changes is not `N`, if any parcel
could not be asked, or if a row changed since it was read. Only
`normalized_address` is written.

SP-4's `7096731a` is one of the 43. If its answer is taken, the parcel gains
its quadrant and is on step 3's list. If not, the dry run says why, and
batch 3's instruction stands: no `--delete` for its row.

The six Photon-named parcels are a separate decision. Adding `--photon-named`
to both commands asks about them as well; without it they are only listed.

### 2. Recheck dry run (2 minutes)

A repaired address is a fuller address, so a stored row that matched the
typed text can fail it: `1074e64b` matched 11 of 82 rows on five words.

```sh
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py"
```

Decide on what it lists as in batch 3. Any delete comes before the requeue:
a task's item count is every stored row (CA-8).

### 3. Requeue the changed parcels in adapter counties (10 minutes)

The ids are the ones the repair printed under "requeue after the write". Full
scope, not `--sources property` (AA6). Dry run, which must pass the gate on
`<sha>` and list those parcels with no unknown id:

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --require-sha <sha> --dry-run <ids>"
```

Then the real run, detached:

```sh
setsid nohup sh -c 'python scripts/requeue_parcels.py --require-sha <sha> <ids> \
  > /tmp/stored-requeue.log 2>&1; echo $? > /tmp/stored-requeue.rc' \
  < /dev/null > /dev/null 2>&1 &
```

At most 11 parcels can be on that list: the typed-text parcels in a supported
county, listed under item 4. `742fc436` is among them; if batch 3's requeue
of it has not run, this one covers it.

### 4. The delete (dry run 1 minute)

**The list I recommend is the 31 parcels with no house number, and nothing
else.** Their ids are under item 4. Why these: none is featured, none is
seeded, none holds a property row, none has a request on any day but its
creation day and the fleet sweeps, and three of them are asked of county feeds
on every run for nothing. Why not the others: see "What I do not recommend
deleting" under item 4.

Dry run. With no ids it lists every parcel with no house number and the row
counts by table for each:

```sh
fly ssh console -a plotline-worker -C "python scripts/delete_non_property_parcels.py"
```

Compare its ids with the 31 below. On 2026-12-26T05:29Z those 31 held 14,345
rows, the parcel rows included; the dry run's total is the one to use. It ends
with the ids on one line, ready to paste. Then, with `N` as the total it
printed:

```sh
setsid nohup sh -c 'python scripts/delete_non_property_parcels.py --delete --expect N <ids> \
  > /tmp/stored-delete.log 2>&1; echo $? > /tmp/stored-delete.rc' \
  < /dev/null > /dev/null 2>&1 &
```

One transaction. It locks the parcels, counts again, and refuses, deleting
nothing, on another total, on any refused parcel, or if the DELETEs report
another number. A bookmarked `/explore/<id>` for a deleted parcel then answers
"Parcel not found".

### 5. The record

After each write, STATUS.md wants a dated note on SP-2, SP-4 and AA4 with
what ran and what it printed. This session cannot write those ahead of the
runs.

## Per item

"Fix removed" means the named line was changed in place, the tests were run,
and the file was restored.

### Item 1, SP-3 going forward: `a8e96bb`

**What changed.** `POST /geocode` asks `has_city_state_or_zip`, new in
`address_normalizer.py`, before it calls the Census. An address that names no
place gets a 422: "This address needs a city and state, or a ZIP code, before
it can be placed. For example: 1437 Bannock St, Denver, CO 80202." Any one of
these is enough to be sent:

- a ZIP after the first word;
- a word after a comma, unless it is a unit;
- a state at the end. A state's name counts only with another word before it,
  so `1600 Pennsylvania` names no state. NE, CT and WY are street words too
  and never count by themselves: the Census read a trailing `ne` as
  Nebraska (SP-3, `dba7f0bd`);
- a city after the street's type: `Decatur St Denver`.

**A picked suggestion.** The landing page sends the suggestion's own address,
which names its place, so nothing changes there. The explore page still sends
the typed text with the pick's coordinates (SP-1). Where that text names no
place, the Census is now asked for the address this backend served with those
coordinates, and the reverse fallback is as before. Coordinates this backend
did not serve, or served more than six hours ago, are refused with the same
422 (SA-7).

**The explore page.** `SearchInput` and `SearchBar` both call
`geocodeAddress`, which posts to `/api/v1/geocode`. One route, so both are
covered. `SearchInput.tsx` is untouched. The message reaches both boxes as the
response's `detail`; that was read in the code, not run in a browser (SA-9).

| Test | Fix removed | Result |
|---|---|---|
| `test_a_typed_address_with_no_place_is_not_sent_to_the_census`, `test_a_picked_suggestion_is_asked_for_by_its_own_address`, `test_a_typed_address_with_no_place_and_unserved_coordinates_is_refused` | The gate off | All 3 fail |
| `test_a_street_alone_does_not_say_where_it_is` (20 cases) | NE, CT and WY read as states | 3 cases fail, and the first route test |
| same | A state's name always counts | 4 cases fail |
| same | A type that opens the name counts (`St Charles Ave`) | 3 cases fail |
| same | A unit or a direction after the type counts | 2 cases fail, and the first route test |
| `test_an_address_that_says_where_it_is` (16 cases) | The city-after-street rule off | 5 cases fail |

Four existing tests posted an address the gate now answers first: two with
`zzzz not an address` and two with a bare `1600 Pennsylvania Ave NW`. Each got
a city and state so that it still reaches the path it tests.

### Item 2, the repair: `851adaa`

**What changed.** `scripts/repair_stored_addresses.py`, and
`geocoder.zip_at_point`, which asks the Census which ZIP code area a point
lies in.

**Which parcels.** Those whose `normalized_address` is not a Census matched
address, by the pattern batch 3 counted with, and begins with a house number.
One that ends in a spelled-out state is a Photon name and is only listed
unless `--photon-named` is passed. One with no house number is only listed.
Run against the 86 rows read from production, the script's own rule gives 43
typed, 6 Photon-named and 31 with no house number: batch 3's counts.

**What is asked.** Text that names a place is asked for as it stands. Text
that names none is not, for item 1's reason: the script asks for the ZIP at
the stored point and sends the street line with it. Text that names a place
and gets no usable answer is asked for once more with the ZIP, because some of
it stops in the middle of a word. Of the 43, 13 name a place by the rule and
30 do not.

**What is taken.** An answer is written only if all three hold:

1. It keeps the house number the stored text begins with.
2. Its point is within 100 m of the stored point.
3. No other parcel holds that address, or is about to (NORM-6).

**The distance, and why.** 100 m. The two points are two measurements of one
house: Photon's sits on the building, and the Census's is interpolated along
the block's address range and set off from the street's centre line. Half a
short block of slide and a setback come to some tens of metres. A wrong answer
is the same number on the same street name elsewhere: another town is
kilometres off, and the near miss is the other half of a split street, about a
block away. 100 m is one short city block and twice the 50 m inside which a
new search is taken to be the stored parcel. Two known exceptions are in a
comment at the constant and in SA-3: a landing-page chip's point was typed by
hand, and a house number under 100 on a split street can be 50 m from its
opposite.

**Only `normalized_address` is written.** The point, the county and the tract
were read from the stored point, and the imagery was fetched for it.

| Test | Fix removed | Result |
|---|---|---|
| `test_a_fragment_is_asked_for_with_the_zip_at_its_point` | Asked as typed, never with the ZIP | Fails, with 13 others |
| same, `test_a_trailing_comma_is_not_sent`, `test_parcel_narrows_the_run`, `test_no_match_and_no_zip_are_left_alone` | Place-less text sent as typed first | 4 fail |
| `test_an_answer_far_from_the_stored_point_is_left_alone`, `test_the_distance_is_a_block` | Distance test off | Both fail |
| `test_an_answer_for_another_house_number_is_left_alone` | House number test off | Fails |
| `test_an_address_another_parcel_holds_is_not_written`, `test_two_parcels_that_would_become_one_address_are_both_left_alone` | Twin rule off | Both fail |
| `test_write_refuses_when_the_count_is_not_the_dry_runs` (2 cases) | `--expect` refusal off | Both fail |
| `test_a_census_outage_is_not_a_verdict` | Outage refusal off; outage read as "left alone" | Fails each way |
| `test_write_refuses_when_a_parcel_changed_since_it_was_read` | The `AND normalized_address = :old` guard off | Fails |
| `test_only_typed_text_is_asked_about` | Photon names asked by default | Fails |
| `test_a_half_typed_city_is_asked_for_again_with_the_zip`, `test_a_trailing_comma_is_not_sent` | The street line not cut at the comma | Both fail |
| `test_zip_at_point_without_its_layer_is_an_outage_not_no_zip` | A missing layer read as "no ZIP" | Fails |

**Run once on the local database**, 2026-12-26T05:28Z, dry run, real Census,
7 typed-text parcels that are this checkout's own test data. Two would have
changed. The four chip parcels were 75 m, 84 m, 159 m and 233 m from the
Census's point for the same address, which is where the chip exception and
the twin rule come from.

### Item 3, the delete: `5241e7d`

**What changed.** `scripts/delete_non_property_parcels.py`. The reference map
below came first.

| Test | Fix removed | Result |
|---|---|---|
| `test_the_table_list_is_every_table_that_reaches_a_parcel`, `test_delete_removes_the_parcel_and_every_row_under_it` | `census_snapshots` left out of the list | Both fail, with 8 others |
| `test_a_featured_parcel_is_refused_and_stops_the_run` | Featured refusal off | Fails |
| `test_a_seeded_address_is_refused` | Seeded refusal off | Fails |
| `test_a_parcel_with_a_request_in_flight_is_refused` (2 cases) | In-flight refusal off | Both fail |
| `test_a_property_is_refused_unless_allowed` | House-number refusal off | Fails |
| `test_an_id_that_is_not_a_parcel_is_refused` | Unknown id not refused | Fails |
| `test_delete_refuses_when_the_count_is_not_the_dry_runs` (3 cases) | `--expect` refusal off | All 3 fail |
| `test_delete_refuses_when_the_deletes_touch_another_number` | DELETE count check off | Fails |
| `test_a_table_the_script_does_not_know_is_refused` | Unknown-table check off | Fails |

All 20 tests run on a throwaway PostgreSQL database migrated to head, where
the foreign keys are the real ones. They are required in CI and skip in the
compose container.

## The reference map

### In the database

Read from production's `pg_constraint`, 2026-12-26T05:29Z. Eight foreign keys.
`c` is `ON DELETE CASCADE`, `a` is no action.

| Table | References | On delete | Constraint |
|---|---|---|---|
| `timeline_requests` | `parcels` | c | `timeline_requests_parcel_id_fkey` |
| `timeline_request_tasks` | `timeline_requests` | c | `timeline_request_tasks_timeline_request_id_fkey` |
| `timeline_task_years` | `timeline_request_tasks` | c | `fk_tty_task_id` |
| `parcel_scenes` | `parcels` | c | `fk_parcel_scenes_parcel_id` |
| `census_snapshots` | `parcels` | c | `census_snapshots_parcel_id_fkey` |
| `property_events` | `parcels` | c | `property_events_parcel_id_fkey` |
| `featured_locations` | `parcels` | c | `featured_locations_parcel_id_fkey` |
| `parcel_scenes` | `scenes` | a | `fk_parcel_scenes_scene_id` |

Every key that leads to `parcels` cascades, so `DELETE FROM parcels` alone
would remove the same rows. `parcel_scenes.mosaic_scene_ids` is an array of
scene ids with no constraint.

**What a delete must remove, in this order**, children first:

1. `timeline_task_years`, through its task
2. `timeline_request_tasks`, through its request
3. `timeline_requests`
4. `parcel_scenes`
5. `census_snapshots`
6. `property_events`
7. `parcels`

The script deletes each by name, so that each is counted and the sum is what
`--expect` checks. The order is the one that would hold with no cascade at
all.

**What it must not remove.**

- `featured_locations`. It cascades, which is the danger: a featured parcel is
  refused, never deleted.
- `scenes`. A scene is stored once however many parcels serve it. The 31
  parcels serve 1,681 distinct scenes as their primary scene, and 656 of those
  are the primary scene of no other parcel (read 05:41Z; mosaic members not
  counted). Those rows stay, as in `remove_uncovered_snapshots.py` (SA-4).

**A table the script does not know.** On PostgreSQL it walks `pg_constraint`
from `parcels` down and refuses if any table found is not in its list. A test
pins the list against the migrated schema in both directions.

### Outside the database

| Where | Holds a parcel id? | What a delete leaves |
|---|---|---|
| Redis: autocomplete cache | No. Keyed by the query text. | Nothing |
| Redis: served coordinates | No. Keyed by the pair. | Nothing |
| Redis: SAS token cache, rate limits | No. Keyed by URL and by client. | Nothing |
| Celery queue | No. A job carries a request id. Results are not stored (`task_ignore_result`). | A late job for a deleted request fails with "TimelineRequest not found". The script refuses a parcel with a request in flight. Production had 0 in flight at 05:29Z. |
| Advisory lock at creation | No. Keyed by coordinates, released at commit. | Nothing |
| Static files | No. `/static/featured/<slug>.jpg` is keyed by slug, and only a featured parcel has one. | Nothing |
| Titiler cache | No. Keyed by the image's URL. | Nothing |
| API memory: served rows, 5 minutes, 500 entries | Keyed by the `parcel_scenes` row id | Tiles for a deleted row are still answered for up to 5 minutes |
| Thumbnails, cached publicly for a day | Keyed by the `parcel_scenes` row id | A cached image outlives the row by up to a day |
| Browser | `/explore/<parcel_id>` in a bookmark, a shared link or history. The query cache is in memory only; nothing is in `localStorage`. | "Parcel not found", with a button to the landing page |
| Seed scripts | No. They post addresses. | Running one again makes the parcel again; none of the 31 is one of theirs |
| This repository's docs | Yes: the 31 are listed in `../2026-12-search-right-place/REPORT.md`, and `a3628fd4`, `2e30825d`, `09f35468` in STATUS.md | Frozen files that name rows that no longer exist. STATUS.md gets the dated note. |
| Logs | Yes, in `fly logs`, which keeps 100 lines | Nothing |

## Item 4: the three groups

Read 2026-12-26T05:29Z: 86 parcels, the 80 that do not hold a Census address
and SP-3's six. Classified with the repair script's own rule.

"Featured" is a row in `featured_locations`; production has 6, none on these
parcels. "Seeded" is a street line that is a seed address in `seed.py` or
`seed_featured.py`. "Supported" is a county with an adapter.

**Visited more than once: the database cannot say, for any parcel** (SA-1). A
repeat visit to a finished parcel reuses the finished request and writes
nothing. What is stored is request rows, and until `origin` was recorded every
fleet sweep was stored as `user`: on 2026-04-23, 08-03, 08-12, 08-25 and 08-26
every parcel that existed got one. Since 2026-08-13 no parcel of the 206 has a
`user` request on any day after its creation. So the column below is the only
evidence there is: a request on a day that is neither the creation day nor one
of those five. It can show a return; its absence shows nothing.

| Group | Parcels | Featured | Seeded | A request on another day | Supported |
|---|---|---|---|---|---|
| No house number | 31 | 0 | 0 | 0 | 3 |
| The Census sent to another place (SP-3) | 6 | 0 | 0 | 0 | 0 |
| Named by Photon | 6 | 0 | 0 | 1 | 2 |
| Typed text (item 2's own) | 43 | 0 | 1 | 2 | 11 |

### The 31 with no house number

Would the repair rescue any: **no.** The Census matches address ranges, so
there is nothing to ask for. The script lists them and asks about none. Each
names a town, a street or a landmark; batch 3's report lists what.

None holds a property row. Supported: `a3628fd4`, `2e30825d`, `09f35468`.
Two have a second request on their creation day, `90b3acd5` (one failed, one
complete) and `2f1b332e` (created on a sweep day). They held 14,345 rows in
all: 10,621 ledger rows, 1,080 tasks, 235 requests, 2,120 served scenes, 258
census rows, 0 property rows and the 31 parcels.

```
466de26b-8434-4b83-8350-06369b8c558d  52f926b5-623f-48c9-aff5-5d6cfbf6d007
a3628fd4-cc4d-4450-8863-44abf7e08ce5  90b3acd5-04b6-4ece-b9b1-84863f46c7b2
ed24e7a8-9d4d-48b9-abdf-75c073993f21  1dbd9583-c7cd-4804-a1ea-2050914d53d4
d1b721c2-7f24-4e9f-8f73-a973d2828cc1  2f1b332e-2b96-401c-bba6-ce89e134dbf3
d33bc6ab-d6ae-425b-9b01-e8d5d55623a8  11b0f0c1-458d-44bf-87c4-72b5e132677c
67624825-d985-4e1f-af83-fa6b8d5d4a7c  13f20e3b-477f-4b85-9a4d-1c3ff3044a78
94215366-4d88-4802-8509-747d854efedf  fed5a042-523b-496a-bb4b-d21b8d4f2887
64949192-2e28-4950-886c-6952636e300b  b0ca9bbc-b7dc-46fb-8e7b-6aa1a356bb62
e3a6c640-f2a6-49a7-9d01-6847d749a74c  079e4f79-782f-4ef3-be61-8be2361b4daa
2e30825d-d4af-4451-a8d5-b1eaca2138be  bd70afa6-adeb-4e9a-aa60-3dae272eb8a6
e6426bde-81a4-4f88-a0ac-da22bd8b7c02  eab6adf5-afec-45f8-bc98-d8f03a6e3079
34efa7ae-ea51-4c03-940f-98308439d4cc  76020cab-5983-4bda-a50f-63bdcdcbb59b
95fb3e2c-d28f-4579-aaf4-17b312e03c54  2863d3aa-6442-4502-96bb-07d4aad6ef14
fccb0598-b998-4f48-89d8-9d9659f7a2bb  09f35468-2695-49a1-b0ef-70823749b938
6563dedf-23b1-4719-89db-ab135ed24fb3  4e45be48-5558-4671-8b1d-716950861240
99e96e08-055d-4fa5-a642-b98b473affbf
```

### The 6 the Census sent to another place

Would the repair rescue any: **no, and nothing stored can.** Each holds a
Census address, so the script does not select it. Asking again would not help:
the stored point is the wrong place itself, and the typed text in the
`address` column names no place. Nothing in the row says where the visitor
meant. Each is a real address, stored correctly for what the Census
understood (SA-5).

None is supported, none holds a property row. `af35715a` has a second request
on its creation day, a sweep day.

```
97e763be-1019-43b9-9c73-e0f707c85e57  8170fba4-23e6-4e8e-a070-66a287c32435
af35715a-e946-42d8-a0f7-97567097c244  dba7f0bd-dcf3-497d-ac90-eb39e5cb545d
4146ec5f-8860-4b91-9842-42225096e9c9  7def5141-df15-47e9-b2a9-61b6d0425dfe
```

### The 6 named by Photon

Would the repair rescue any: **it can ask about all six, with
`--photon-named`. What the Census answers is the dry run's to say.** Each
stores a full address with a city and a state, so each is asked for as it
stands, and its point is the one Photon served for that address. No Census
lookup was made for any of them here.

Supported: `ebe38b44` (Adams, outside the adapter's cover) and `7376e923`
(Denver). None holds a property row. `ebe38b44` has a request on 2026-06-13,
a day when 4 of the 16 parcels that existed got one.

```
ebe38b44-6263-4777-a4ee-47132467a9d5  89488631-468f-4922-a83c-d6931e273624
f247f374-3b8b-47e4-843f-56b3f50c0b4a  d1fb31d5-2b70-43cb-9d0e-069d158d4bfd
5c4c7566-7e4d-4b93-b256-8a167cffb568  7376e923-596c-4b59-90b9-da3f178d9ed9
```

### The 43 typed-text parcels, for reference

Supported, 11: `71d85fbd`, `c829ed3c`, `189ff067`, `7397388e`, `742fc436`,
`2e34406d`, `8d9ee137`, `7096731a`, `af8dcdf3`, `1074e64b`, `2758a216`.

**Three are the landing page's chips, and each has a twin** (SA-2). They were
stored before 2026-06-16 with the chip's hand-typed coordinates. A chip click
today goes to the Census, lands more than 50 m from the old parcel, and so
found or made another one:

| Chip parcel | Twin, a Census address | Apart | Property rows, each |
|---|---|---|---|
| `71d85fbd` | `39fc3efc` | 233 m | 34 |
| `c829ed3c` | `0e0abf8c` | 159 m | 10 |
| `189ff067` | `9c128ab5` | 84 m | 1 |

`71d85fbd` is the one seeded parcel: `seed.py` posts its address. `71d85fbd`
and `c829ed3c` are the two with a request on another day, 2026-04-20 and
2026-05-23, days when 5 of 9 and 7 of 11 existing parcels got one. Eleven
have a second request on their creation day, 2026-08-12, a sweep day.

### What I do not recommend deleting

- **SP-3's six.** Each is a real house with a right address. Nobody asked for
  it, and it costs six rows that no feed is asked about. Deleting them needs
  `--allow-house-number`. Your call (SA-5).
- **The three chip parcels.** They are duplicates, and which of a pair to keep
  is NORM-6's question, not this batch's. The script refuses all three, as
  addresses with a house number, and `71d85fbd` as seeded too.

### To read the addresses

This repository is public, so the typed text is not in this file. Read-only,
86 rows on 2026-12-26T05:49Z:

```sh
fly ssh console -a plotline-worker -C "python -c 'from sqlalchemy import text; from app.db import SessionLocal; s = SessionLocal(); s.execute(text(\"SET TRANSACTION READ ONLY\")); [print(*r, sep=\" | \") for r in s.execute(text(\"SELECT id, created_at::date, address, normalized_address, county FROM parcels WHERE NOT (normalized_address ~ :census) OR left(id::text, 8) IN (:a, :b, :c, :d, :e, :f) ORDER BY created_at\"), {\"census\": \"^[0-9A-Z][0-9A-Z .&/-]*, [A-Z][A-Z .-]*, [A-Z][A-Z], [0-9]{5}$\", \"a\": \"97e763be\", \"b\": \"8170fba4\", \"c\": \"af35715a\", \"d\": \"dba7f0bd\", \"e\": \"4146ec5f\", \"f\": \"7def5141\"})]; s.rollback()'"
```

The repair's dry run prints the same text for the parcels it covers.

## The upstream reads

All on 2026-12-26 UTC. **No Census lookup was made with a production
address.**

| When | Asked | Answer |
|---|---|---|
| 05:18:52Z | Census, geographies at a point on the Census Bureau's own campus, `layers=all` | 19 layers; the ZIP one is `2020 Census ZIP Code Tabulation Areas`, field `ZCTA5`, `20746` |
| 05:19:00Z | Census one-line, `4600 silver hill, 20746` | 1 match, `4600 SILVER HILL RD, SUITLAND, MD, 20746` |
| 05:19:00Z | Census one-line, `4600 silver hill` | 0 matches |
| 05:19:00Z | Census, the same point, the ZIP layer alone | `20746` |
| 05:23:02Z | Census, the same point, `layers=No Such Layer` | The default layers, no error |
| 05:23:14Z | Census, a point in the Nevada desert, the ZIP layer | `geographies: {}` |
| 05:23:14Z | Census, the campus point, the ZIP layer | `20746` |
| 05:28:11Z to 05:28:18Z | The local dry run: 7 one-line lookups and 1 ZIP lookup, for 7 parcels in the local database | 5 matches, 2 with no match |

Four more requests of mine never reached a lookup: a shell quoting mistake
sent a malformed coordinate, and the Census answered 400.

## Deviations

1. **The repair does not ask for the typed text alone.** The prompt's design
   was to ask for the typed text and test the distance. Thirty of the 43
   name no place, and such text gets no match or a match somewhere else,
   which the distance test would then throw out: the Census's own
   `4600 silver hill` returned nothing alone and its address with the ZIP.
   Asked as written, the repair would have covered at most thirteen parcels,
   and not SP-4's `7096731a`. So the script asks the Census for the ZIP at
   the stored point first. The distance test is kept as the check.
2. **A second question for text that names a place.** Asked as it stands
   first, then with the ZIP if that answer is not taken. Six of the thirteen
   stop in the middle of a word.
3. **A third condition, not asked for: no other parcel holds the answer.**
   Found on the local run and confirmed in production for the three chips.
   Writing would have made two rows read the same.
4. **Service changes for the script.** `geocoder.zip_at_point` is new. The
   retrying GET it shares with the vintage lookup takes a label, so its
   errors name the right lookup. The coordinates URL, written twice, is one
   constant.
5. **Two flags not asked for on the repair.** `--photon-named`, so that the
   six are a decision and not a default. `--max-distance-m`, so that a near
   miss the dry run shows can be taken one parcel at a time.
6. **A picked suggestion is changed, not only left unrefused.** Where the
   typed text names no place, the Census is asked for the served address.
   Without that, the explore page's pick would have been refused, or sent as
   typed. It is the server half of SP-1's first fault, for place-less text
   only.
7. **The refusal's wording.** It says what the address needs, a city and
   state or a ZIP, and not that it "has no city". `100 Broadway Denver` reads
   as a street alone, and telling that visitor there is no city would be
   false (SA-6).
8. **The delete refuses more than featured and seeded.** Also: an unknown id,
   a request in flight, an address with a house number unless
   `--allow-house-number`, and a table it does not know. "Seeded" is read by
   street line, so it refuses any parcel at a seed address however it is
   spelled.
9. **`--expect` on the delete is rows, not parcels.** The ids are written
   out, so a parcel count would only repeat them.
10. **The delete's dry run works with no ids.** It then lists the parcels
    with no house number. `--delete` always needs the ids.
11. **The delete's tests are PostgreSQL only.** The SQLite schema has no
    `featured_locations` and no real foreign keys.
12. **"Visited more than once" is not answered.** The evidence that exists is
    given in its place.
13. **A fourth group is reported**, the 43, because the chips and their twins
    are in it.
14. **Both scripts were run once against the local database**, dry run. The
    repair's run made 8 real Census lookups for local test rows.
15. **Production reads beyond the three groups.** The foreign keys; the count
    of requests by day and origin, which is what shows the sweeps; the scenes
    only the 31 serve; and the parcels within 300 m of a non-Census parcel
    that begin with the same house number, which found the twins. One read
    failed on a grouping error in my SQL and returned nothing.
16. **The branch was rewritten three times before any hash was recorded.**
    The half-typed city, the twin rule and the city-after-street rule each
    came after their commit and were folded into it, so that each commit is
    still one concern. The hashes here are final, and each is an ancestor of
    the branch head.
17. **No prediction is written.** Where a step shows a number, it is a read
    with its time.
18. **The code and its tests quote five typed addresses, and no others.**
    Each was already in this public repository at `8ffdac3`: four as the
    examples in the SP-2, SP-3 and SP-4 rows and in `address_normalizer.py`,
    `county_adapters.py` and their tests, the fifth in
    `../2026-08-normalization/prod-step2-pilot-set.txt`. The tests are named
    for those rows, so they use those rows' examples. No address read in
    this batch is in any committed file. If the rule is meant to reach
    these five as well, say so and I replace them with invented ones.

## Not done

- The frontend tests were not run. No frontend file changed.
- The new 422 was not seen in a browser.
- `ruff check scripts/` reports 5 errors in `scripts/seed_featured.py`, all
  older than this batch (SA-8). `make lint` does not cover `scripts/`.
