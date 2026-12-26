# County property answers: the three production writes

2026-12-26 UTC. Run by the session under the owner's one-time authorization for
this task, which named the SHA `e6ebe59` and decided CA-1: delete all six.
Everything else in production stayed read-only. The plan is in `REPORT.md`,
"Steps for you after the push". No push, no deploy, no `fly machine` command.

## The three writes

| # | Write | When (UTC) | Expected | Dry run before | Actual | Check after |
|---|---|---|---|---|---|---|
| 1 | REC-1 delete | 03:46:54Z | 6 of 429 | `TOTAL: 6 of 429`, on `8d9ee137` (5) and `dc493cc5` (1) | `Deleted 6 row(s).` Client exit 0. | `TOTAL: 0 of 423` at 03:46:59Z |
| 2 | Full-scope requeue | launched 03:47:58Z | 35 parcels | Selection rule: 35 rows, the report's 35 ids. Dry run: gate passed on `e6ebe59`, 35 listed, all full scope. | `queued 35 timeline request(s), skipped 0.` Exit-code file: `0`. | 35 requests, all `origin=heal`, all on `e6ebe59` |
| 3 | DC `UPDATE` | 04:01:00Z | 72 rows | Count at 04:00:37Z: 72 of 72 DC permits with a fee | `rows 72`, `COMMITTED`. Client exit 0. | 0 of 72 with a valuation. Denver's 164 and San Jose's 2 untouched. |

No count differed from its expected one. No write errored.

## Step 0: the deploy

| Read | Result |
|---|---|
| `GET /api/v1/health`, 03:46:13Z | `sha` `e6ebe59828dca118618630b47b379a87ae3e552c`, built 03:34:48Z |
| `fly image show -a plotline-worker` | `e7845415f57728` and `857274c1e0ee68`, both `GH_SHA=e6ebe59…` |
| `fly image show -a log0s-plotline-api` | `825d69b7e46618`, `GH_SHA=e6ebe59…` |

Every command ran on worker machine `857274c1e0ee68`.

## Step 1: REC-1

```sh
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py"
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py --delete --expect 6"
fly ssh console -a plotline-worker -C "python scripts/recheck_property_events.py"
```

Deleted, all in DC:

| Parcel | Rows |
|---|---|
| `8d9ee137` `4321 12` | 2 permits and 1 sale at `4321 12TH PL NE`; 2 permits at `4321 12TH ST SE` |
| `dc493cc5` `1300 4TH ST SE` | 1 permit at `1300 U ST SE 4` |

By source: 5 `dc_permits`, 1 `dc_sales`. DC went from 95 stored rows to 89.

## Step 2: the requeue

The selection rule was read again at 03:47:29Z: 35 rows (Denver 13, Santa
Clara 8, DC 7, New York 6, Adams 1), 0 requests in flight.

The run was launched detached on the machine, with its log in
`/tmp/batch2-requeue.log` and its exit code in `/tmp/batch2-requeue.rc`. The
launcher refuses if either file exists, so it cannot start twice.

```sh
python scripts/requeue_parcels.py --require-sha e6ebe59 <35 ids>
```

| | |
|---|---|
| Requests created | 03:48:02Z to 03:50:57Z |
| Admission | 25 queued at once, then 8 refusals and 32 waits at `cap=25 depth=25` |
| Exit code, read from the file | `0` |
| Queue empty | 03:58:39Z, about 11 minutes after launch |
| Scope | every request declares all six sources |

### Outcomes of the 35 requests

| Outcome | Requests |
|---|---|
| complete | 30 |
| partial | 5 |
| failed | 0 |

The five partial ones:

| Parcel | Address | Why |
|---|---|---|
| `09f35468` | New York, New York | `usgs_topo` failed: 504 from `tnmaccess.nationalmap.gov` |
| `e4146d5f` | 1079 Mercy St, Mountain View | `usgs_topo` failed: 504 |
| `9c128ab5` | 200 E Santa Clara St, San Jose | `usgs_topo` failed: 504. Property partial: 2 of 3 San Jose queries failed |
| `189ff067` | 200 E Santa Clara St, San Jose | `usgs_topo` failed: 504. Property partial: 1 of 3 queries failed |
| `2e30825d` | Cupertino | Property partial: 1 of 3 queries failed |

### Property tasks: rows returned against rows matched

Property tasks: 26 complete, 3 partial, 6 skipped. "Stored" is the parcel's
`property_events` rows before and after. Items equals stored after, on every
row.

| Parcel | County | Address | Task | Queries run/failed | Returned | Matched | Stored |
|---|---|---|---|---|---|---|---|
| `ebe38b44` | Adams | 12804 Emerson Street | skipped: Thornton is not covered | 0 | | | 0 → 0 |
| `39fc3efc` | Denver | 1437 BANNOCK ST | complete | 2/0 | 34 | 34 | 33 → 34 |
| `71d85fbd` | Denver | 1437 Bannock St | complete | 2/0 | 34 | 34 | 33 → 34 |
| `742fc436` | Denver | 1535 fillmore str | complete | 2/0 | **7** | **0** | 0 → 0 |
| `0c223ec6` | Denver | 1701 WYNKOOP ST | complete | 2/0 | 46 | 46 | 46 → 46 |
| `af8dcdf3` | Denver | 1900 w 32nd avenue | complete | 2/0 | 12 | 11 | 11 → 11 |
| `bdf4bdcc` | Denver | 2901 BLAKE ST | complete | 2/0 | 14 | 14 | 13 → 14 |
| `7376e923` | Denver | 3246 Clay Street | complete | 2/0 | 0 | 0 | 0 → 0 |
| `2758a216` | Denver | 3602 decatur | complete | 2/0 | 0 | 0 | 0 → 0 |
| `7397388e` | Denver | 3890 W 44th | complete | 2/0 | 0 | 0 | 0 → 0 |
| `2a4ca7b9` | Denver | 4800 N TELLURIDE ST | complete | 2/0 | 10 | 10 | 10 → 10 |
| `1a67b7ae` | Denver | 8340 NORTHFIELD BLVD | complete | 2/0 | 12 | 12 | 12 → 12 |
| `7ef10b5c` | Denver | 867 S GRAPE ST | complete | 2/0 | 2 | 2 | 2 → 2 |
| `2e34406d` | Denver | 869 30th st | complete | 2/0 | 1 | 1 | 1 → 1 |
| `dc493cc5` | DC | 1300 4TH ST SE | complete | 8/0 | 429 | 181 | 68 → 181 |
| `0e0abf8c` | DC | 1600 PENNSYLVANIA AVE NW | complete | 8/0 | 15 | 10 | 10 → 10 |
| `c829ed3c` | DC | 1600 Pennsylvania Ave NW | complete | 8/0 | 15 | 10 | 10 → 10 |
| `ec9e29e1` | DC | 2827 27TH ST NW | complete | 8/0 | 2 | 1 | 0 → 1 |
| `8d9ee137` | DC | 4321 12 | complete | 8/0 | **5** | **0** | 0 → 0 |
| `7096731a` | DC | 524 Whittier | complete | 8/0 | 1 | 1 | 1 → 1 |
| `a3628fd4` | DC | Reflecting Pool | complete | 8/0 | 0 | 0 | 0 → 0 |
| `1074e64b` | New York | 1 world trade center | complete | 3/0 | 82 | 11 | 7 → 7 |
| `64a47cd8` | New York | 2 BROADWAY | complete | 3/0 | **100** | 100 | 64 → 64 |
| `d9b1aab9` | New York | 300 N END AVE | complete | 3/0 | 109 | 27 | 15 → 17 |
| `e513188c` | New York | 350 5TH AVE | complete | 3/0 | 551 | 65 | 48 → 48 |
| `9c35ceb0` | New York | 500 W 33RD ST | complete | 3/0 | 106 | 100 | 37 → 37 |
| `09f35468` | New York | New York, New York | complete | 3/0 | 0 | 0 | 0 → 0 |
| `f247edea` | Santa Clara | 100 FOREST AVE | skipped: Palo Alto is not covered | 0 | | | 0 → 0 |
| `e4146d5f` | Santa Clara | 1079 MERCY ST | skipped: Mountain View is not covered | 0 | | | 0 → 0 |
| `099336a2` | Santa Clara | 1600 AMPHITHEATRE PKWY | skipped: Mountain View is not covered | 0 | | | 0 → 0 |
| `9c128ab5` | Santa Clara | 200 E SANTA CLARA ST | **partial** | 3/2 | 0 | 0 | 1 → 1 |
| `189ff067` | Santa Clara | 200 E Santa Clara St | **partial** | 3/1 | 1 | 1 | 1 → 1 |
| `7f8bd819` | Santa Clara | 352 FULTON ST | skipped: Palo Alto is not covered | 0 | | | 0 → 0 |
| `b7c0f9aa` | Santa Clara | 555 UNIVERSITY AVE | skipped: Palo Alto is not covered | 0 | | | 0 → 0 |
| `2e30825d` | Santa Clara | Cupertino | **partial** | 3/1 | 0 | 0 | 0 → 0 |

Stored rows on the 35 parcels: 423 → 542.

| Source | Before | After |
|---|---|---|
| `dc_sales` | 17 | 131 |
| `dc_permits` | 72 | 72 |
| `denver_permits` | 161 | 164 |
| `nyc_permits` | 171 | 171 |
| `nyc_sales` | 0 | 2 |
| `san_jose_permits` | 2 | 2 |

What the fixes did, as seen here:

- **FV-3.** Navy Yard `dc493cc5` went from 16 sales to 129, the number the
  layer holds for the address. `2827 27TH ST NW` gained its 1.
- **FV-1.** `300 N END AVE` gained its first 2 sales.
- **NV-02.** `1600 PENNSYLVANIA AVE NW` returned 15 and kept 10, on both
  parcels. The 5 dropped were not read here; on the local copy of this address
  they are the `1600 PENNSYLVANIA AVE SE` rows.
- **NV-20, NV-21.** The public API for Navy Yard, at 04:01Z: 129 sales of 129
  units, no price change stated, no valuation on any event.
- **REC-1 again, at 04:01:06Z:** `TOTAL: 0 of 542`.

## Step 3: the DC UPDATE

One transaction. It rolls back unless the `UPDATE` reports exactly 72.

```sql
UPDATE property_events SET permit_valuation = NULL
WHERE source = 'dc_permits' AND permit_valuation IS NOT NULL;
```

It reported 72 and committed. The count afterwards is 0. The count was 72 and
not 77 because step 1 deleted 5 DC permits. The requeue added none.

## What looks wrong on the 35 parcels

1. **`1535 fillmore str` returned 7 rows and matched 0** (`742fc436`, Denver).
   `STR` is not a street type the map knows, and an unknown word after the name
   rejects (CA-3). Locally the same records match `1535 fillmore st`. The
   parcel held no row before, so nothing was lost. Open, CA-11.
2. **Four topo tasks failed on a 504 from USGS**, so those four pages now show
   a failed topo task: `09f35468`, `e4146d5f`, `9c128ab5`, `189ff067`. Not
   retried: a retry is a fourth write. Open, CA-12.
3. **Three San Jose property tasks are partial**, with 1 or 2 of 3 queries
   failed: `9c128ab5`, `189ff067`, `2e30825d`. The cause was not read. No
   stored row was lost. Open, CA-12.
4. **A capped answer is likely and was not confirmed.** `2 BROADWAY` returned
   exactly 100 rows, which is the NYC permits cap. `500 W 33RD ST` returned 106
   and matched 100. `fly logs` returned only its last 100 lines, from
   03:57:47Z, so the `query hit its row cap` warning could not be read. This is
   NEW-3's trigger, unconfirmed.
5. **NYC stores fewer rows than it matches.** `2 BROADWAY` matched 100 and
   holds 64. Several permits share one `job__`, which is the record id. Not
   new with this batch; noted on NEW-3's row.
6. **`4321 12` returned 5 and matched 0.** This is CA-1 as decided, not a
   fault. The parcel now holds no property row.

Not wrong, but worth knowing: the Cupertino parcel has no street number and is
still asked of San Jose's data (AA4, already open).

## Left on the machine

`/tmp/batch2-requeue.log` and `/tmp/batch2-requeue.rc` on `857274c1e0ee68`.
They go with the next deploy or restart.

## Not done

- No retry of the four topo tasks or the three partial property tasks.
- The `dc_permits` guard in `EventDetail.tsx` is no longer needed for
  production. Not removed: no code change was asked for.
- HEAD moved to `403608c` during this work, a docs commit by another session.
  Production is on `e6ebe59`.
