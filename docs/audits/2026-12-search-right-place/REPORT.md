# Search finds the right place: queue batch 3

2026-12-25. Build mode for items 1 to 8, investigate mode for 9 to 11. Seven
code commits, `e260b7f` to `dfd3073`, plus the docs commit that adds this file.
Nothing was written to production. Production was read, read-only, on
2026-12-26 between 04:35Z and 04:50Z.

**Deploy state, 2026-12-26T04:50Z.** The first three commits are live: NV-03
(`e260b7f`), AA4 (`db5a6ed`) and NV-23 (`1c65be3`). `origin/main` moved to
`1c65be3` at 04:27:29Z, by a push from this checkout that this session did not
run. CI passed and deployed the API and both worker machines by 04:30Z; `fly
image show` gives `GH_SHA=1c65be3` on all three. The other four code commits
and the docs commit are **committed, not pushed, not deployed**: N4 with L8
(`a2f1609`), CA-11 (`72f3509`), CA-2 (`257f908`), CA-7 (`dfd3073`).

*Later (2026-12-25, after the owner read this report). Everything marked
"Later" below was added then; the rest is as first committed.*

- *CA-5 got one more read, by the owner's leave, and is fixed: `b29055a`,
  committed, not pushed. See "Item 8".*
- *The owner's calls: the 524 Whittier sale is not deleted and `7096731a` is
  not requeued. SP-1 goes to batch 8. SP-2 and SP-3 become a new batch,
  "stored addresses", straight after this one. They are recorded in STATUS.md.*
- *The counts that batch starts with are under "Stored addresses" below.*
- *The deploy of `1c65be3` is set down as it happened under "The deploy of
  `1c65be3`" below, and in STATUS.md as SP-8, with the second push.*
- ***Deploy state, 2026-12-26T05:03Z: all seven fixes above are live.** A
  second push, at 04:52:03Z, carried `a2f1609`, `72f3509`, `257f908`,
  `dfd3073` and `e9efd6d`. The API and both worker machines show
  `GH_SHA=e9efd6d`. This replaces the deploy state above.*
- *Two commits wait for the push: `b29055a` (CA-5) and the docs commit that
  adds these notes.*
- *Backend at `b29055a`: 939 passed, 34 skipped in the compose container; 972
  passed, 1 skipped with the whole repository mounted. `ruff` and `mypy`
  clean. The frontend was not run again: no frontend file changed.*
- *The steps, as they stand now. Push the two commits and confirm the deploy
  (step 0); `<sha>` is the new HEAD. Run the recheck dry run and delete
  nothing (step 1). Requeue `742fc436` alone (step 2). Steps 1 and 2 need
  only `e9efd6d`, which is live, so they can also run before the push, with
  `<sha>` as `e9efd6d`; CA-5 touches no production parcel. Step 3 has run and
  the decision on its list belongs to "stored addresses".*

Ids are the reconcile's (`../2026-12-reconcile/RECONCILE.md`), the backlog
review's (`../2026-12-backlog-review/BACKLOG-REVIEW.md`) and batch 2's CA rows.
New rows from this batch are SP-1 to SP-7 in
`../2026-08-second-audit/STATUS.md`, section "Search finds the right place:
queue batch 3".

## What is true now

- **Three fixes are already in production, four wait for your push.** See the
  deploy state above.
- **Seven of the eight build items are built.** Each fix has a test that fails
  when the fix is removed, except item 7, which changed no behaviour.
- **Item 8 (CA-5) is not built.** The one San Jose read settled nothing. That
  was this session's mistake in choosing the read; see "Item 8" below. It
  needs one more read, and your say for it.
- Backend: 925 passed, 34 skipped. None of the 34 is a PostgreSQL test; they
  are tests of files the compose container does not mount. With the whole
  repository mounted, as CI has it: 958 passed, 1 skipped. Frontend: 34
  passed, 1 expected failure. `ruff`, `mypy`, `tsc`,
  `eslint` and `prettier` are clean.
- **The explore page's search box is not fixed** for NV-23 (b) or for N4's
  message. `SearchInput.tsx` was outside the frontend scope (SP-1).
- **Production holds 31 parcels with no house number and 43 whose normalized
  address is typed text**, of 206 (SP-2). The list of the 31 is at the end.
- **One production row fails the new New York and DC rule**: the single sale on
  `7096731a`, stored as `524 Whittier` (SP-4). Your call.

## Steps for you after the push

Five commits are left to push: `a2f1609`, `72f3509`, `257f908`, `dfd3073` and
the docs commit. The API and the worker deploy from the push; the frontend
deploys through Cloudflare Pages. Either can land first: the old browser code treats the new
502 as an empty list, and the new browser code handles the old API's empty
list.

### 0. Confirm the deploy

```sh
curl -s https://<api-host>/api/v1/health
fly image show -a plotline-worker
fly image show -a log0s-plotline-api
```

Both worker machines and the API must show `GH_SHA` equal to the pushed HEAD.
Below, `<sha>` is that value.

### 1. Recheck dry run, then decide SP-4 (5 minutes)

```sh
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py"
```

The first line must name `<sha>`. What this session read on 2026-12-26: among
the parcels that do not hold a Census address, exactly one stored row fails the
new matcher, `524 WHITTIER ST NW WASHINGTON DC 20012-2746` on
`7096731a-183b-4b17-b6ab-a6336acdc30e`. Parcels that hold a Census address
were not read. The dry run is what counts: it lists every failing row.

Then decide. The row is probably the right house; it fails because the parcel's
stored address has no quadrant.

- Delete what the dry run listed, with the total it printed as `N`:

  ```sh
  fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py --delete --expect N"
  ```

- Or leave it. Nothing removes a stored row, so the page keeps showing it.

*Later (2026-12-25): the owner's call is to leave it. Run the dry run, pass no
`--delete`. The row is probably right and the parcel's stored address is what
is wrong (SP-4). The dry run lists this row from now on; a second row would be
news.*

The delete comes before the requeue, as in batch 2: a task's item count is
every stored row (CA-8).

### 2. Requeue the two affected parcels (10 minutes)

| Parcel | Stored as | Why |
|---|---|---|
| `742fc436-6dc5-4820-a9b3-b67758f01f33` | `1535 fillmore str` | CA-11: its Denver rows can match now |
| `7096731a-183b-4b17-b6ab-a6336acdc30e` | `524 Whittier` | CA-2: its task row should show the new verdict |

Items 7 and 8 affect no parcel: item 7 changed no behaviour and item 8 is not
built. Full scope, not `--sources property`, because a property-only run leaves
the page reading the old task row (AA6).

*Later (2026-12-25), by the owner: only `742fc436` is requeued; the second
row of the table above no longer applies. Detached on the machine as batch
2's was, so a dropped client cannot hide the result (NORM-8). Dry run, which
must pass the gate on `<sha>` and list one parcel, no unknown id:*

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --require-sha <sha> --dry-run 742fc436-6dc5-4820-a9b3-b67758f01f33"
```

*Then the real run, detached:*

```sh
setsid nohup sh -c 'python scripts/requeue_parcels.py --require-sha <sha> \
  742fc436-6dc5-4820-a9b3-b67758f01f33 \
  > /tmp/batch3-requeue.log 2>&1; echo $? > /tmp/batch3-requeue.rc' \
  < /dev/null > /dev/null 2>&1 &
```

*The task-row read further down still works; it prints both parcels, and only
`742fc436` will have a new request. CA-5 adds no parcel: no production parcel
in San Jose is on a numbered street.*

*As first committed, for two parcels. **Superseded by the owner's call: do not
run these two.***

Dry run:

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --require-sha <sha> --dry-run 742fc436-6dc5-4820-a9b3-b67758f01f33 7096731a-183b-4b17-b6ab-a6336acdc30e"
```

It must pass the gate on `<sha>` and list two parcels, no unknown id. Then the
real run, detached on the machine as batch 2's was, so a dropped client cannot
hide the result (NORM-8):

```sh
setsid nohup sh -c 'python scripts/requeue_parcels.py --require-sha <sha> \
  742fc436-6dc5-4820-a9b3-b67758f01f33 7096731a-183b-4b17-b6ab-a6336acdc30e \
  > /tmp/batch3-requeue.log 2>&1; echo $? > /tmp/batch3-requeue.rc' \
  < /dev/null > /dev/null 2>&1 &
```

Read `/tmp/batch3-requeue.rc` and the log. Do not infer the result from the
client. After the queue drains, read the two property task rows:

```sh
fly ssh console -a plotline-worker -C "python -c 'from sqlalchemy import text; from app.db import SessionLocal; s = SessionLocal(); s.execute(text(\"SET TRANSACTION READ ONLY\")); [print(*r, sep=\" | \") for r in s.execute(text(\"SELECT DISTINCT ON (p.id) left(p.id::text, 8), r.created_at, t.status, t.queries_run, t.queries_failed, t.rows_returned, t.rows_matched, t.items_found FROM parcels p JOIN timeline_requests r ON r.parcel_id = p.id JOIN timeline_request_tasks t ON t.timeline_request_id = r.id WHERE left(p.id::text, 8) IN (:a, :b) AND t.source = :src ORDER BY p.id, r.created_at DESC\"), {\"a\": \"742fc436\", \"b\": \"7096731a\", \"src\": \"property\"})]; s.rollback()'"
```

The columns are parcel, request time, status, queries run, queries failed,
rows returned, rows matched, items. On 2026-12-26 `742fc436` returned 7 and
matched 0.

### 3. Dry-run list of the parcels that are not properties (2 minutes)

**Already run once, by this session, on 2026-12-26 at about 04:48Z: 31
parcels, the same 31 ids as the list at the end of this file. None is a
featured location. Each has 1 to 15 timeline requests.** It could run before
your push because `house_number` shipped in `e260b7f`, which is deployed.
Read-only, one transaction, no write of any kind. Run it again before you
decide:

```sh
fly ssh console -a plotline-worker -C "python -c 'from sqlalchemy import text; from app.db import SessionLocal; from app.services.address_normalizer import house_number; s = SessionLocal(); s.execute(text(\"SET TRANSACTION READ ONLY\")); rows = [r for r in s.execute(text(\"SELECT p.id, p.created_at::date, coalesce(p.normalized_address, p.address), p.county, (SELECT count(*) FROM property_events e WHERE e.parcel_id = p.id), (SELECT count(*) FROM timeline_requests r WHERE r.parcel_id = p.id), (SELECT count(*) FROM featured_locations f WHERE f.parcel_id = p.id) FROM parcels p ORDER BY p.created_at\")) if house_number(r[2]) is None]; [print(*r, sep=\" | \") for r in rows]; print(\"TOTAL:\", len(rows), \"parcel(s) with no house number\"); s.rollback()'"
```

The columns are id, created, address, county, property rows, timeline
requests, featured locations. The same line ran against the local database and
printed 9 parcels. The production list, 31 parcels, is at the end of this
file; compare your run with it before deciding. **No delete is written.** A delete would cascade to each parcel's requests, snapshots and
scene links, and the last three columns are there for that decision.

What the list cannot see: a street whose whole name is a number and a
direction, such as Utah's `11770 South`, reads as a house number. Two local
rows have that shape. No production row does.

### 4. Not steps, but waiting on you

- **CA-5**: one more read of San Jose's feed. The read to make is under
  "Item 8".
- **SP-1**: the explore page's search box, once the restyle is out of that
  file.
- **SP-2**: what to do with the 43 typed-text parcels. Eleven are in adapter
  counties.
- **SP-3**: whether a typed address with no city should be geocoded at all.

*Later (2026-12-25): all four are answered. CA-5 is read and fixed. SP-1 is
batch 8. SP-2 and SP-3 are the "stored addresses" batch.*

*Later (2026-12-26, batch 8): SP-1 is fixed in `b71df79`, on branch `batch-8-explore-states`: not merged, not pushed, not deployed
(STATUS.md SP-1).*

*Later (2026-12-27): batch 8 is merged and deployed as `6a0e9b4`.*

## Per item

"Fix removed" means the named change was reverted in place, the tests were
run, and the file was restored.

| # | Item | Commit | What changed | Test | Fix removed |
|---|---|---|---|---|---|
| 1 | NV-03 | `e260b7f` | `find_nearby_parcel` reads every parcel within the radius and returns the nearest one that is the same address. `is_same_address`: the house numbers match; where either side has none, the two addresses are equal after case and spacing are folded. `house_number` is new in `address_normalizer.py`. | `test_parcels_postgres.py`, 5 cases on a migrated PostgreSQL database with PostGIS, required in CI. Unit: `test_same_address_is_decided_by_the_house_number`, `test_without_a_house_number_only_an_equal_address_is_the_same`, `test_house_number` (10 cases). | First nearby row returned, as before: 2 of the 5 fail (the house next door; the row with no house number). |
| 1 | variant | | Compare only the nearest row, then give up. | `test_a_nearer_neighbour_does_not_hide_the_same_address` | 2 of the 5 fail. |
| 2 | AA4 | `db5a6ed` | A Photon result with no house number and street is skipped, so it is neither offered nor recorded as served. Hidden on the server, which covers both search boxes. | `test_autocomplete_offers_only_results_with_a_house_number`, `test_autocomplete_records_only_house_coordinates_as_served` | Both fail. |
| 2 | old keys | `db5a6ed` | Both Redis keys renamed (`autocomplete:house:`, `served-house:`), so a list cached or a pair recorded before the deploy is not honoured after it. | `test_served_coordinates_from_before_the_house_rule_are_not_read`; the cache key is asserted in the first test above. | Fails. |
| 3 | NV-23 (a) | `1c65be3` | With coordinates autocomplete did not serve, the forward call's own error stands: 502 for an outage, 422 for no match. The chips take this path. | `test_geocode_outage_with_unserved_coordinates_is_an_outage` | Fails with 422. |
| 3 | NV-23 (b) | `1c65be3` | `SearchBar.handleSelect` sends the suggestion's address. | `SearchBar.test.tsx`, "sends the suggestion's address, not the typed text" | Fails: `1600 Penn` was sent. |
| 4 | N4, NEW-1 | `a2f1609` | API: a Photon network error, a bad status, a non-JSON body, and a body or feature of the wrong shape are each a 502 with a message. A failure is not cached. | `test_autocomplete_photon_failure_is_a_502_not_an_empty_list` (7 cases), `test_autocomplete_no_match_is_still_an_empty_list` | 7 fail. |
| 4 | M5 half | `a2f1609` | The cache read and the cache write run in the threadpool. | `test_autocomplete_keeps_redis_off_the_event_loop` | Fails. |
| 4 | 429, client | `a2f1609` | `fetchAutocompleteSuggestions` rejects on any non-200 and keeps the status. The API's own 429 was already a 429 and is unchanged. | `api/geocode.test.ts`, 4 cases | 3 fail. |
| 4 | hook, message, L8 | `a2f1609` | The hook reports the failure and drops the stale list. `SearchBar` shows "Suggestions are unavailable. You can still type the full address." The debounce is 300 ms. | `useAddressAutocomplete.test.ts` (burst at 299 ms and 300 ms; failure and recovery), `SearchBar.test.tsx` (message shown; nothing shown for no matches) | 3 fail: the burst, the failure, the message. |
| 5 | CA-11 | `72f3509` | `STR` is `ST` in `SUFFIX_MAP`. | `test_str_is_a_street` | Fails. |
| 6 | CA-2 | `257f908` | `implied_directions` has three states: `None` is not known, a set is a statement, and the empty set states that the Census leaves no direction off. New York County and DC state it. | `test_new_york_does_not_keep_a_direction_the_parcel_lacks`, `test_dc_does_not_keep_a_quadrant_the_parcel_lacks`, `test_no_extra_direction_is_kept_where_the_census_drops_none`, `test_which_counties_say_what_the_census_drops` | Statement removed from both adapters: 3 fail. Empty set read as unknown again: 3 fail. |
| 7 | CA-7 | `dfd3073` | No behaviour change. The Census keeps W, so Denver's statement was right. The adapter's comment records the read. | `test_denver_keeps_a_west_parcel_on_its_own_street` pins the case. | Nothing to remove: the test passes before and after. |
| 8 | CA-5 | none | Not built. | | |
| 8 | CA-5, *later (2026-12-25)* | `b29055a` | The San Jose search puts the ordinal ending back on a numeric street name: `444 5` is sent as `444 5TH`. `with_ordinal` is new in `address_normalizer.py`. | `test_san_jose_searches_a_numbered_street_as_the_feed_spells_it`, against a stand-in feed that matches whole words; `test_with_ordinal` (13 cases) | Bare name restored: the first fails, 0 events. |

`245 PARK AVE` now rejects `245 PARK AVENUE SOUTH`: the first CA-2 test above.

### The upstream reads

Four requests, all on 2026-12-26 UTC. No other upstream call was made; every
test answers Photon, the Census and the county feeds from a mock.

| Item | Asked | Answer |
|---|---|---|
| 6, New York | Census one-line geocoder, `245 Park Ave S, New York, NY`, 04:30:40Z | `245 PARK AVE S, NEW YORK, NY, 10003`, 1 match |
| 6, DC | same, `4321 12th Pl NE, Washington, DC`, 04:30:40Z | `4321 12TH PL NE, WASHINGTON, DC, 20017`, 1 match |
| 7, Denver | same, `1900 W 32nd Ave, Denver, CO`, 04:30:41Z | `1900 W 32ND AVE, DENVER, CO, 80211`, 1 match |
| 8, San Jose | `datastore_search`, active permits, `q=5th & !5`, `plain=false`, `limit=20`, `fields=gx_location`, 04:30:47Z | `success: true`, `total: 0` |
| 8, San Jose, *later* | same resource, `q=5TH`, `limit=5`, `fields=gx_location`, 04:56:29Z | `success: true`, `total: 71`; five rows, all `5TH ST` |

One read backs each county's statement, as Denver's first statement was backed.
It is a sample, not a proof, and each adapter says so in a comment marked
ASSUMPTION. Stored Census answers add to it: `500 W 33RD ST` and `300 N END
AVE` in New York; NW, SE and SW addresses in DC; and `1600 Pennsylvania Ave`
typed with no quadrant, which the Census answered with SE and not with a bare
street.

### Item 8: why the San Jose read settled nothing

The question is whether the search `200 5` finds `200 S 5TH ST`. This session
asked for rows that hold the word `5th` and not the word `5`, which would have
shown both that such rows exist and that the word `5` cannot reach them. That
needs the portal to honour `plain=false`. The response does not echo `plain`,
and its `_links` drop it, so it cannot be told how the query ran:

- as written: no row holds `5th` without `5`;
- as plain text: no row holds both `5th` and `5`.

Neither says whether the numbered-street search is broken. A plain read would
have been enough and this session did not make it. The read to make next:

```
datastore_search  resource_id=761b7ae8-3be1-4ad6-923d-c7af6404a904
                  q=5TH  limit=5  fields=gx_location
```

Rows back with `5TH ST` in `gx_location` show how the feed spells the street.
If it spells it `5TH`, the fix is for the San Jose adapter to put the ordinal
ending back on a numeric street name before searching. That fix is not built,
because the spelling is not known.

*Later (2026-12-26T04:56:29Z): that read was made, once, by the owner's leave.
`total: 71`. The five rows:*

```
444 S 5TH ST  , SAN JOSE CA 95112-5644
1058 S 5TH ST A , SAN JOSE CA 95112-3936
106 N 5TH ST  , SAN JOSE CA 95112-5419
1060 N 5TH ST  , SAN JOSE CA 95112-4413
1063 N 5TH ST  , SAN JOSE CA 95112-4414
```

*These are permit sites from the city's public feed. The feed keeps the
ordinal ending.*

*What the read shows and what it does not. It shows the spelling. It does not
show a search for `444 5` coming back empty; that would be a second read. The
miss rests on how full text works: CKAN's `q` is PostgreSQL full text, which
matches whole words. On the local PostgreSQL, `444 S 5TH ST` is found by
`444 5TH` and not by `444 5`, under both the `english` and the `simple`
configuration. So the old search found a numbered street only when the word
`5` stood somewhere else in the row. The first read fits either way: no row
held `5th` and `5` together, or every row did.*

*I judged that broken and built the fix (`b29055a`). If San Jose's portal does
match `5` to `5TH`, the fix changes nothing: `444 5TH` finds the same rows.
The assumption is in a comment at the search.*

*Same shape elsewhere: none. The other five searches are substring `LIKE`
patterns (`'444 %5%'`), where the bare number is enough.*

*Affected parcels: none in production. Its eight Santa Clara parcels are on
named streets or outside San Jose.*

### Same shape elsewhere

| Fix | Searched for | Found |
|---|---|---|
| NV-03 | `ST_DWithin`, `ST_Distance`, `<->`, "nearest" in `backend/app` and `scripts` | Only `find_nearby_parcel`. `Parcel(` is constructed in one place. |
| AA4 | Every path that creates a parcel | One: `get_or_create_parcel`, reached only from `POST /geocode`. The forward path cannot store a place with no house number, because the Census matches address ranges. `seed_featured.py` posts six full addresses. |
| NV-23 (a) | An upstream failure caught in a route and re-raised as not-found | Only the site fixed, and the autocomplete route (item 4). |
| NV-23 (b) | `test(typed) ? typed` | **`SearchInput.tsx:55`. Not fixed: out of scope (SP-1).** |
| N4 | A failure answered with `[]`, `null` or `{}` in `frontend/src/api` and `frontend/src/hooks`; `except` followed by `return []` in `backend/app/api` | None left. The two `return None` in `geocode.py` are the Redis cache read and the served-coordinate check, which fail closed on purpose. |
| M5 half | `get_redis()` in an async route | All four calls in `geocode.py` now run in the threadpool. The limiter uses the async client. |
| CA-11 | Local parcels whose street line ends in a word the map does not know | None with a house number. |
| CA-2 | Every caller that passes the empty set to mean "not known" | The recheck script and five test adapters. All now pass `None`. |

## The answers

### Item 9, CA-4: New York sales that share block, lot and date

**At most 1 of 6 parcels. The database cannot say more.** Read 2026-12-26T04:37Z.

- No two stored sales share block, lot and date, and none can: that triple is
  the record id, and the second one is dropped on conflict. A dropped sale
  leaves no row to count.
- Production holds 6 New York County parcels. Five hold no sale at all. A
  matched sale stores at least one row, so no sale matched on those five and
  none was dropped.
- Only `d9b1aab9` (`300 N END AVE`) holds sales: 2 rows, block 16, lots 4201
  and 4203, both dated 2026-09-10, $10 each. Its last run matched 27 rows and
  holds 17 (15 permits, 2 sales). The 10 not stored are shared permit jobs,
  shared sale ids, or both. Splitting them needs a read of NYC's two sales
  datasets for that address, which this batch did not have.
- Its two stored sales are condo lots (`44 CONDO PARKING`, `11 SPECIAL CONDO
  BILLING LOTS`). A condo unit has its own lot, so a collision there needs one
  unit sold twice in a day. A co-op is where CA-4 bites, and no production
  parcel holds a co-op sale today.

| Parcel | Address | Sales stored | Permits stored | Last run: matched | Stored |
|---|---|---|---|---|---|
| `9c35ceb0` | 500 W 33RD ST | 0 | 37 | 100 | 37 |
| `e513188c` | 350 5TH AVE | 0 | 48 | 65 | 48 |
| `d9b1aab9` | 300 N END AVE | 2 | 15 | 27 | 17 |
| `64a47cd8` | 2 BROADWAY | 0 | 64 | 100 | 64 |
| `1074e64b` | 1 world trade center, ny ny | 0 | 7 | 11 | 7 |
| `09f35468` | New York, New York | 0 | 0 | 0 | 0 |

### Item 10, CA-12: the three partial San Jose tasks

**One of the four failed queries was an HTTP 503 from `data.sanjoseca.gov`. The
other three cannot be read, and were not timeouts.** Read 2026-12-26T04:37Z.

The task rows hold counts and one sentence. They do not hold a cause:

| Parcel | Started | Finished | Queries run | Failed | Returned | Matched | Message |
|---|---|---|---|---|---|---|---|
| `9c128ab5` | 03:57:08.8Z | 03:57:11.2Z | 3 | 2 | 0 | 0 | 2 of 3 Santa Clara County property queries failed; this history may be incomplete |
| `189ff067` | 03:57:16.7Z | 03:57:22.2Z | 3 | 1 | 1 | 1 | 1 of 3 … failed |
| `2e30825d` | 03:58:09.9Z | 03:58:15.7Z | 3 | 1 | 0 | 0 | 1 of 3 … failed |

- Each task finished in under 6 seconds. The CKAN timeout is 30 seconds, so
  no failed query timed out. Each failed fast.
- The worker's log buffer holds 100 lines and began at 03:58:10Z. It still
  held the last task's failure: `CKANError: CKAN returned 503 for
  data.sanjoseca.gov/761b7ae8-3be1-4ad6-923d-c7af6404a904`, the active-permits
  resource, 0.4 seconds into the Cupertino task. The other two resources
  answered that task 3 and 5 seconds later.
- The three failures at 03:57 were already out of the buffer. Same portal,
  same minute, same speed; that is all that can be said of them.
- The same resource answered this session's read at 04:30Z.
- **Mechanism:** `query_ckan_datastore` does not retry. One 503 is one failed
  query and a `partial` task (`ckan.py:73-83`). The Census client retries a 5xx
  three times.
- On the same parcels the 2026-08-27 runs took 0.6 to 1.5 seconds with no
  failure.

No stored row was lost. The three pages show a partial task until the next
run.

### Item 11: typed-text addresses

**Which path stored them.** The reverse fallback, as it was from 2026-06-16 to
2026-08-22:

1. `62fd34d` (2026-06-16) made the browser send the typed text, not the
   suggestion, when a suggestion was picked and the text began with a number.
2. The API tried the Census with that text. A fragment such as `4321 12` has
   no match.
3. It fell back to the suggestion's coordinates and stored the request's own
   text as both `address` and `normalized_address`.

`b606d18` (2026-08-22) made step 3 store the served suggestion's name as
`normalized_address`. No production row of this kind has been created since:
the newest is from 2026-08-21.

`8d9ee137` (`4321 12`) was created at 09:58:38Z on 2026-08-12, 15 seconds
after `dba7f0bd`, a search for `4321 12th Pl ne` that the Census sent to
Omaha, reading `ne` as Nebraska. `742fc436` (`1535 fillmore str`) was
created the same day with no such pair.

Three older rows are chip text: before `62fd34d`, a request with coordinates
skipped the Census altogether, so a chip's address was stored as typed.

**Whether items 2 and 3 close it.** The path that stored `4321 12` and `1535
fillmore str` was already closed, by `b606d18`. Items 2 and 3 close what was
left around it, in part:

| What | Closed by | Still open |
|---|---|---|
| Typed text stored as `normalized_address` | `b606d18`, 2026-08-22 | Nothing |
| A place with no house number stored as a parcel | Item 2 | Nothing for new rows |
| Typed text sent when a suggestion is picked | Item 3 (b), landing page | The explore page's box (SP-1) |
| Typed text stored in the `address` column | Item 3 (b), for a pick on the landing page | A plain submit, the explore page, any API caller. Nine rows since 2026-08-22. Nothing is matched on that column (SP-5). |
| A fragment geocoded by the Census to another place | Item 3 (b), for a pick on the landing page | A plain submit and the "Search for" row send the typed text by design (SP-3) |

**How many.** Of production's 206 parcels, read 2026-12-26T04:36Z and sorted
by the shape of `normalized_address`:

| Kind | Parcels |
|---|---|
| A Census matched address | 126 |
| **No house number** | **31** |
| **Typed or chip text, with a house number** | **43** |
| A Photon display name with a house number | 6 |

So **74 parcels have no house number or an unnormalized address**, and no
parcel is in both groups. The sorting is by pattern: a Census address is upper
case in four comma parts, and a Photon name ends in a spelled-out state. Six
more parcels look as if the Census sent a fragment to another place (SP-3):

| Parcel | Created | The Census stored it in |
|---|---|---|
| `97e763be` | 2026-08-11 | Hurricane, UT |
| `8170fba4` | 2026-08-11 | Moline, IL |
| `af35715a` | 2026-08-12 | Cedar Rapids, IA |
| `dba7f0bd` | 2026-08-12 | Omaha, NE |
| `4146ec5f` | 2026-08-12 | Tryon, NC |
| `7def5141` | 2026-09-11 | Westfield, MA |

Each was typed as a number and a street with no city. Four were followed 11 to
17 seconds later by a second search that made a second parcel. These six are judged by eye. The search that was meant is not recorded.

## Deviations

1. **Frontend files beyond the three named.** Tests: `SearchBar.test.tsx`,
   `useAddressAutocomplete.test.ts`, and a new `api/geocode.test.ts`. One
   number in `SearchInput.test.tsx`, which mirrors the debounce and fails at
   150. `SearchInput.tsx` itself is untouched. None of the three named files
   had changes that were not this session's.
2. **AA4 hides on the server, not in the dropdown.** One place covers both
   search boxes, and it makes "not recorded" follow from "not offered". Not
   asked for, added with it: both Redis keys are renamed so nothing from before
   the deploy is honoured after it.
3. **N4 covers a fourth path.** A JSON body, or a feature, that is not shaped
   as Photon documents is a 502. Before, that was another raw 500. A body with
   no `features` key is a failure now, not an empty list.
4. **CA-2 changes what the empty set means.** It was "not known" and is now a
   statement. The alternative was a second flag beside `implied_directions`;
   one field with three states cannot contradict itself. Every caller was
   found and changed, and a registry test pins which county says what.
5. **Item 8 is not built**, and the one read it was allowed is spent. See
   "Item 8".
6. **Item 7 has nothing to remove.** The statement was right, so the commit is
   a comment and a pinning test.
7. **Item 9 is a bound, not a count.** The dropped sale is not in the
   database, and the feed was outside this batch's upstream reads.
8. **Two production reads beyond the letter of items 9 to 11.** For item 6's
   affected parcels: the stored record addresses of the parcels that do not
   hold a Census address, 65 rows on 7 parcels. For item 10: `fly logs -a
   plotline-worker` once. Both read-only. Every database read ran inside one
   transaction opened with `SET TRANSACTION READ ONLY`.
9. **"Equal normalized address" is read narrowly**: equal after case and
   spacing are folded. `Street` against `St` is not equal. After AA4 a new
   address always has a house number, so this branch only stops an old row
   with no house number from answering for a house.
10. **One commit was rewritten before any hash was recorded.** The full suite
    showed the autocomplete commit broke
    `test_autocomplete_fails_open_when_redis_is_down`, which had used a Photon
    error to get an empty 200. This session had run only the geocode tests
    before committing. The test's fix was folded into that commit; the hashes
    here are final.
11. **STATUS.md's summary table is re-tallied for two rows**: M5 to Partially
    resolved, L8 to Resolved, each marked committed and not deployed.
12. **Three commits were pushed mid-batch, and not by this session.** See the
    deploy state at the top. This session found out at the end, when it
    counted its unpushed commits. Until then it took production to be on
    `e6ebe59`. Its reads did not depend on the image. It then ran step 3's
    listing once on the deployed worker, as a read for item 11.
13. **No prediction is written.** Step 1 says what this session read and leaves
    the count to the dry run.

*Later (2026-12-25):*

14. **CA-5 is built on a mechanism, not on a read of the failure.** The
    owner's condition was "if it shows the search is broken". The read shows
    the spelling. That the bare number misses it was shown on the local
    PostgreSQL. See "Item 8".
15. **The stored-address counts cover two groups that were not asked for**:
    the six Photon-named parcels and the 31 with no house number. Same read,
    no extra cost, and it settles which six was meant.
16. **This file was edited after its first commit**, by dated additions only.
    Step 2's two-parcel commands stay in place, marked superseded.
17. **The deploy state was written wrong twice.** Both times this session
    wrote "not pushed" from memory, then found a push had happened, and
    corrected the docs commit before it left the machine. See "The deploy of
    `1c65be3`".

## Stored addresses: what the next batch starts with

*Later (2026-12-25), asked for by the owner.* Read-only, one transaction, all
206 parcels with their stored property rows and their latest property task,
2026-12-26T04:58Z. "Supported" means the county has an adapter. "Matches no
property record" means the parcel holds no stored row and its last property
run matched none.

| Group | Parcels | In a supported county | Of those, match no property record |
|---|---|---|---|
| Typed or chip text as the normalized address | 43 | **11** | **4** |
| Fragments the Census sent to another place (SP-3) | 6 | **0** | — |

I took "the 6 fragments" to be SP-3's six. If the six Photon-named parcels
were meant, their line is the first one below. Both lines below are extra,
from the same read:

| Group | Parcels | In a supported county | Of those, match no property record |
|---|---|---|---|
| A Photon display name with a house number | 6 | 2 | 2 |
| No house number | 31 | 3 | 3 |

**The 11 typed-text parcels in a supported county.** Every one last ran at
2026-12-26T03:48Z or 03:50Z, in batch 2's requeue. Their addresses are already
in `../2026-12-county-answers/WRITES.md`.

| Parcel | County | Stored rows | Last run: returned | Matched | |
|---|---|---|---|---|---|
| `71d85fbd` | Denver | 34 | 34 | 34 | |
| `c829ed3c` | DC | 10 | 15 | 10 | |
| `189ff067` | Santa Clara | 1 | 1 | 1 | partial: 1 of 3 queries failed (CA-12) |
| `7397388e` | Denver | 0 | 0 | 0 | **matches nothing** |
| `742fc436` | Denver | 0 | 7 | 0 | **matches nothing**; CA-11, fixed, waits on the push and the requeue |
| `2e34406d` | Denver | 1 | 1 | 1 | |
| `8d9ee137` | DC | 0 | 5 | 0 | **matches nothing**; the five rows CA-1 deleted |
| `7096731a` | DC | 1 | 1 | 1 | will match 0 once CA-2 is deployed (SP-4) |
| `af8dcdf3` | Denver | 11 | 12 | 11 | |
| `1074e64b` | New York | 7 | 82 | 11 | |
| `2758a216` | Denver | 0 | 0 | 0 | **matches nothing** |

- By county: Denver 6, DC 3, Santa Clara 1, New York 1.
- The other 32 typed-text parcels are in 29 counties with no adapter. No
  property record is asked for them.
- The six SP-3 parcels are stored in Washington UT, Rock Island IL, Linn IA,
  Douglas NE, Polk NC and Hampden MA. None has an adapter. Two have a twin
  among the 11: `dba7f0bd` (Omaha) was followed by `8d9ee137` in DC, and
  `af35715a` (Cedar Rapids) by `2e34406d` in Denver.
- The two Photon-named ones: `7376e923` in Denver (0 returned) and `ebe38b44`
  in Adams, whose task is skipped because Thornton is outside the adapter's
  cover.
- The three with no house number: `a3628fd4`, `2e30825d`, `09f35468`. Each is
  asked of its county's feeds on every run and returns 0.

Two things this does not say. A typed-text parcel that matches rows today may
be matching on less than a full address: `7096731a` matched a row with no
quadrant to check, and `1074e64b` matched 11 of 82. And "matches nothing" does
not mean the feeds hold nothing for the place: `742fc436` returned 7 rows.

## The deploy of `1c65be3`, as it happened, and the push after it

*Later (2026-12-25), asked for by the owner.* Times are UTC, 2026-12-26.

| Time | What happened | Source |
|---|---|---|
| 04:18:14 | Another session commits `c981160` (docs) in this checkout. | `git log` |
| 04:22:03 | This session commits `e260b7f` (NV-03). | reflog |
| 04:23:40 | This session commits `db5a6ed` (AA4). | reflog |
| 04:24:57 | This session commits `1c65be3` (NV-23). | reflog |
| 04:27:29 | `origin/main` moves from `1326710` to `1c65be3`, "update by push". Four commits: `c981160` and the three above. | this checkout's reflog for `origin/main` |
| 04:27:32 | CI run 51896680486 starts. Actor: the owner's account, which every session here uses. | `gh` |
| 04:28:12 | This session commits the autocomplete fix as `8a8d4d9`. Not carried: 43 seconds late. | reflog |
| 04:28:59 | Tests pass. | `gh` |
| 04:30:00 | `deploy-worker` and `deploy-api` finish. `deploy-titiler` is skipped. | `gh` |
| 04:30:40 | The four upstream reads begin. | saved responses |
| 04:34:31 | This session rewrites `8a8d4d9` and the two commits after it (deviation 10). | reflog |
| 04:35 to 04:38 | This session reads production, taking the worker to be on `e6ebe59`. It was on `1c65be3`. | this session |
| about 04:49 | This session counts its unpushed commits, finds 5 where it expected 8, and reads the reflog, the CI run and `fly image show`. | this session |
| about 04:50 | The docs commit, which said "not pushed" for all seven, is corrected before it leaves the machine. | this session |
| 04:51:28 | This session commits the corrected docs as `e9efd6d` and reports, asking the owner to push five commits. | reflog |
| 04:52:03 | `origin/main` moves from `1c65be3` to `e9efd6d`, "update by push": those five commits. | this checkout's reflog for `origin/main` |
| 04:53:36 | Tests pass, CI run 51899230126. | `gh` |
| 04:54:38 | `deploy-api` (04:54:26) and `deploy-worker` have finished. | `gh` |
| 04:56:29 | The second San Jose read. | saved response |
| 04:58 | The production read for the stored-address counts, on `e9efd6d`. | this session |
| 04:58 to 05:02 | This session commits CA-5 and a docs commit that says seven commits wait for the push. | reflog |
| 05:03 | This session fetches, finds two waiting, and corrects that docs commit before it leaves the machine. `fly image show`: `GH_SHA=e9efd6d` on all three machines. | this session |

- **Who pushed is not known to this session, either time.** Both pushes came
  from this checkout. This session's record holds no `git push`, and the
  command is denied to it. The first came in the middle of the batch; whether
  the other session or the owner ran it, I cannot tell. The second came 35
  seconds after the docs commit, about when the report asking for it was
  sent, and the owner's next message says "I push when you report".
- **What went live at 04:30:** NV-03, AA4 and the API half of NV-23, with CI green on
  that exact commit. AA4 renamed both Redis keys, so lists cached and
  coordinates served before 04:30 stopped being honoured then, as designed.
  The browser half of NV-23 ships through Cloudflare Pages; not checked.
- **What did not, until 04:55:** N4 with L8, CA-11, CA-2, CA-7, the first docs
  commit. Still not live: CA-5.
- **Nothing pushed was rewritten, by 43 seconds and not by design.**
  `8a8d4d9` broke `test_autocomplete_fails_open_when_redis_is_down`. Had the
  push carried it, CI would have gone red on `main`, and the rewrite at
  04:34:31 would have left `main` diverged from `origin`. `origin/main` is an
  ancestor of HEAD today.
- **No production write and no failed deploy came of it.** The fixes ran in
  production for about 20 minutes before any record said so.
- **My part:** I did not look at `origin/main` between my first commit and
  the end of the batch, and I read production without first reading which
  image it ran. `fly image show` before the first read would have caught it
  at 04:35. Then I did it again: I wrote "seven commits wait" at 05:02
  without fetching. From here I fetch and read `fly image show` before I
  write any deploy state and before any production read.

## Lists

### The 31 parcels with no house number

**Later (2026-12-26):** these 31 parcels were deleted on 2026-12-26T07:03Z,
with 14,345 rows, by the owner's decision:
`../2026-12-stored-addresses/WRITES.md`. The ids below name rows that no
longer exist.

Read 2026-12-26T04:36Z. None holds a property row. "Adapter" marks a county whose feeds are asked on every run.

| Parcel | Created | Stored address | County | Adapter |
|---|---|---|---|---|
| `466de26b-8434-4b83-8350-06369b8c558d` | 2026-06-16 | South Lemay Avenue, Fort Collins, Colorado 80525 | Larimer |  |
| `52f926b5-623f-48c9-aff5-5d6cfbf6d007` | 2026-06-16 | South Lemay Avenue, Fort Collins, Colorado 80522 | Larimer |  |
| `a3628fd4-cc4d-4450-8863-44abf7e08ce5` | 2026-06-24 | Reflecting Pool, Washington, District of Columbia | District of Columbia | yes |
| `90b3acd5-04b6-4ece-b9b1-84863f46c7b2` | 2026-08-03 | Talladega National Forest, Alabama | Bibb |  |
| `ed24e7a8-9d4d-48b9-abdf-75c073993f21` | 2026-08-03 | Monument Valley Highway, Colorado Springs, Colorado 80905 | El Paso |  |
| `1dbd9583-c7cd-4804-a1ea-2050914d53d4` | 2026-08-11 | Nederland, Colorado 80466 | Boulder |  |
| `d1b721c2-7f24-4e9f-8f73-a973d2828cc1` | 2026-08-11 | Elko, Nevada | Elko |  |
| `2f1b332e-2b96-401c-bba6-ce89e134dbf3` | 2026-08-12 | Racebrook Road, Orange, Connecticut 06477 | South Central Connecticut |  |
| `d33bc6ab-d6ae-425b-9b01-e8d5d55623a8` | 2026-08-12 | Chicago, Illinois | Cook |  |
| `11b0f0c1-458d-44bf-87c4-72b5e132677c` | 2026-08-12 | Seattle, Washington | King |  |
| `67624825-d985-4e1f-af83-fa6b8d5d4a7c` | 2026-08-12 | Islamorada, Florida 33036 | Monroe |  |
| `13f20e3b-477f-4b85-9a4d-1c3ff3044a78` | 2026-08-12 | Albany, California | Alameda |  |
| `94215366-4d88-4802-8509-747d854efedf` | 2026-08-12 | Fort Lee, New Jersey 07024 | Bergen |  |
| `fed5a042-523b-496a-bb4b-d21b8d4f2887` | 2026-08-12 | Kirkpatrick Street, New Brunswick, New Jersey 08901 | Middlesex |  |
| `64949192-2e28-4950-886c-6952636e300b` | 2026-08-13 | Forest Hills, New York, New York | Queens |  |
| `b0ca9bbc-b7dc-46fb-8e7b-6aa1a356bb62` | 2026-08-14 | Niagara Falls, Niagara Falls, New York | Niagara |  |
| `e3a6c640-f2a6-49a7-9d01-6847d749a74c` | 2026-08-14 | Georgia, Indiana | Lawrence |  |
| `079e4f79-782f-4ef3-be61-8be2361b4daa` | 2026-08-14 | Austin, Texas | Travis |  |
| `2e30825d-d4af-4451-a8d5-b1eaca2138be` | 2026-08-14 | Cupertino, California 95014 | Santa Clara | yes |
| `bd70afa6-adeb-4e9a-aa60-3dae272eb8a6` | 2026-08-14 | Indianola, Washington 98342 | Kitsap |  |
| `e6426bde-81a4-4f88-a0ac-da22bd8b7c02` | 2026-08-14 | Puffin Lane, Manzanita, Oregon 97130 | Tillamook |  |
| `eab6adf5-afec-45f8-bc98-d8f03a6e3079` | 2026-08-17 | Southwest Cambridge Lane, Durham, Oregon 97062 | Washington |  |
| `34efa7ae-ea51-4c03-940f-98308439d4cc` | 2026-08-17 | The Dalles, Oregon 97058 | Wasco |  |
| `76020cab-5983-4bda-a50f-63bdcdcbb59b` | 2026-08-18 | Daventry Lane, Kennesaw, Georgia 30144 | Cobb |  |
| `95fb3e2c-d28f-4579-aaf4-17b312e03c54` | 2026-08-18 | Yorkville, Illinois | Kendall |  |
| `2863d3aa-6442-4502-96bb-07d4aad6ef14` | 2026-08-18 | O'Hare International Terminal, Jefferson Township, Illinois 60666 | Cook |  |
| `fccb0598-b998-4f48-89d8-9d9659f7a2bb` | 2026-08-24 | XYZ, Georgia | Whitfield |  |
| `09f35468-2695-49a1-b0ef-70823749b938` | 2026-08-26 | New York, New York | New York | yes |
| `6563dedf-23b1-4719-89db-ab135ed24fb3` | 2026-08-26 | Camp Grayling, Grayling Charter Township, Michigan | Crawford |  |
| `4e45be48-5558-4671-8b1d-716950861240` | 2026-09-11 | Stoughton, Wisconsin 53589 | Dane |  |
| `99e96e08-055d-4fa5-a642-b98b473affbf` | 2026-10-06 | Pinto Place, Springfield, Virginia 22150 | Fairfax |  |

### The other 49 are not listed here

This repository is public. The 43 typed-text parcels and the 6 Photon-named
ones are mostly addresses visitors typed, many of them probably homes, so
their text is not written into this file. Eleven of the 43 are in adapter
counties and already appear in `../2026-12-county-answers/WRITES.md`:
`71d85fbd`, `c829ed3c`, `189ff067`, `7397388e`, `742fc436`, `2e34406d`,
`8d9ee137`, `7096731a`, `af8dcdf3`, `1074e64b`, `2758a216`.

To read all 80 parcels that do not hold a Census address, read-only:

```sh
fly ssh console -a plotline-worker -C "python -c 'from sqlalchemy import text; from app.db import SessionLocal; s = SessionLocal(); s.execute(text(\"SET TRANSACTION READ ONLY\")); [print(*r, sep=\" | \") for r in s.execute(text(\"SELECT id, created_at::date, address, normalized_address, county FROM parcels WHERE NOT (normalized_address ~ :census) ORDER BY created_at\"), {\"census\": \"^[0-9A-Z][0-9A-Z .&/-]*, [A-Z][A-Z .-]*, [A-Z][A-Z], [0-9]{5}$\"})]; s.rollback()'"
```

On 2026-12-26 that pattern selected 80 of 206.
