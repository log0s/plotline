# Stored addresses: the four production writes

2026-12-26 UTC. Run by the session under the owner's one-time authorization
for steps 1 to 4 of `REPORT.md`, "Steps for you after the merge and the
deploy". The authorization named the merged SHA; step 0 read it as `c78a5d6`.
Everything else in production stayed read-only. No push, no deploy, no
`fly machine` command.

## The four writes

| # | Write | When (UTC) | Expected | Dry run before | Actual | Check after |
|---|---|---|---|---|---|---|
| 1 | Repair, `normalized_address` | 06:58:25Z | 35 parcels | `TOTAL: 35 parcel(s) would change, 0 left alone, 0 the Census could not be asked about.` | `Wrote 35 address(es).` Exit-code file: `0`. | 45 of 206 parcels hold no Census address at 06:58:46Z; 80 before |
| 2 | Recheck | none | none | `TOTAL: 30 of 542 stored row(s) fail the matcher.` | **Nothing deleted, as instructed.** | n/a |
| 3 | Full-scope requeue | launched 06:59:19Z | 8 parcels | Gate passed on `c78a5d6`; 8 listed, all full scope | `queued 8 timeline request(s), skipped 0.` Exit-code file: `0`. | 8 requests finished by 07:01:46Z: 5 complete, 3 partial, 0 failed |
| 4 | Delete, parcels with no house number | 07:03:08Z | 14,345 rows on 31 parcels | `TOTAL: 14345 row(s) on 31 parcel(s); 0 parcel(s) refused.` Its 31 ids are the report's 31. | `Deleted 14345 row(s) on 31 parcel(s).` Exit-code file: `0`. | 175 parcels at 07:03:29Z, 0 with no house number |

No count differed from its dry run. No `NOT ASKED` line. No write errored. No
command exited non-zero.

**One change of plan, decided by the owner in the session.** The first dry
run printed 36 changes. One of them, `8d9ee137`, looked wrong (below), so the
write was not started. The owner chose to write the other 35 and leave that
parcel alone. A second dry run, limited to those 35 ids with `--parcel`,
printed 35, and the write ran with `--expect 35`.

## Step 0: the deploy

Read 2026-12-26T06:40Z.

| Read | Result |
|---|---|
| `git fetch`, then `origin/main` | `c78a5d6`; `a8e96bb`, `851adaa`, `5241e7d` are its ancestors |
| `fly image show -a plotline-worker` | `e7845415f57728` and `857274c1e0ee68`, both `GH_SHA=c78a5d6…` |
| `fly image show -a log0s-plotline-api` | `825d69b7e46618`, `GH_SHA=c78a5d6…` |

Every command ran on worker machine `857274c1e0ee68`. Each script printed the
same image SHA on its first line.

## Step 1: the repair

```sh
python scripts/repair_stored_addresses.py --photon-named
python scripts/repair_stored_addresses.py --photon-named --parcel <35 ids>
python scripts/repair_stored_addresses.py --photon-named --parcel <35 ids> --write --expect 35
```

The first two were dry runs with their output kept in a file on the machine.
The third ran detached (`setsid nohup`), with its log and exit code in
`/tmp/stored-repair.log` and `/tmp/stored-repair.rc`.

| Run | When | Asked | Would change | Left alone | Not asked | Exit |
|---|---|---|---|---|---|---|
| Dry run, all | 06:40:41Z to 06:41:47Z | 49 | 36 | 13 | 0 | 0 |
| Dry run, 35 ids | 06:56:35Z to 06:57:24Z | 35 | 35 | 0 | 0 | 0 |
| Write, 35 ids | 06:57:38Z to 06:58:25Z | 35 | 35 written | 0 | 0 | 0 |

The 35 old and new pairs of the second dry run are the first dry run's,
compared pair by pair before the write. 29 of the 35 were typed text and 6
were Photon names: all six Photon-named parcels changed.

### Why `8d9ee137` was left out

The Census answered its typed text with the same house number on the street
one block west, 98 m from the stored point. The stored point is 57 m from the
same number on the neighbouring Place, and SP-3 records that the same visitor
typed that Place 15 seconds earlier (`dba7f0bd`). Inside 100 m, with the same
house number: the script's rule takes it. A Street and a Place of the same
name, side by side, is a case SA-3 did not name (SA-11). The parcel is in
DC, so a requeue would have fetched the other house's records. It still
stores its typed text.

One Census lookup was made to check this, from this machine, at 06:42:43Z:
the Place's address, which this repository already holds (CA-1). One match,
57 m from the stored point.

### The list the owner asked for

Of the 35 changes, by id.

Distance over 50 m, 4:

| Parcel | Distance | Kind |
|---|---|---|
| `d1fb31d5-2b70-43cb-9d0e-069d158d4bfd` | 72 m | Photon name |
| `7096731a-183b-4b17-b6ab-a6336acdc30e` | 62 m | typed (SP-4) |
| `85d9610c-ec39-4b1f-bb3f-dce449c14a05` | 60 m | typed |
| `5b868158-4d9f-4f60-b77a-d41e0b659c37` | 51 m | typed |

House number under 100, 4:

| Parcel | Distance | Kind |
|---|---|---|
| `d6cf2ac8-b93b-4c78-add8-bd7ddecc4663` | 7 m | typed |
| `b494f235-ba1d-4658-b57f-e5ef18d7a628` | 34 m | typed |
| `f207e9a4-5ddc-4c5c-a8f1-20cc737fbe99` | 34 m | typed |
| `5f87f80c-ba7b-4a5e-96e1-cca4f1053c9e` | 47 m | typed |

No change is in both lists. `7096731a` gained the quadrant its one stored row
has. `85d9610c`'s answer drops a quadrant the visitor typed; `5f87f80c`'s
drops a trailing letter. Neither is in a county with an adapter.

### The 13 left alone, and the one left out

Still typed text, 14 parcels:

| Why | Parcels |
|---|---|
| A chip, more than 100 m from the Census's point (SA-2) | `71d85fbd` (233 m), `c829ed3c` (159 m) |
| A chip whose twin holds the address (SA-2) | `189ff067` |
| The Census's point is too far | `fd5ffa34` (368 m), `75c90cec` (110 m) |
| The Census answered for another house number | `dc5c75c8` |
| The Census has no match | `1f0c42aa`, `02d958d9`, `a66fd724`, `39402008`, `1074e64b`, `d67f87d8`, `d68ef5f5` |
| Left out on the owner's call | `8d9ee137` |

`dc5c75c8` is a Queens house number typed without its hyphen: the Census
answered with the hyphen, and the script reads that as another number.
`75c90cec` is a near miss at 110 m and can be taken alone with `--parcel`
and `--max-distance-m`. Neither was written.

### The log

**The old values are in the write's log and nowhere else.** The log holds
addresses visitors typed, so it is not in this repository. Copies of every
log of this run are on the owner's machine, outside the checkout:

```
/home/logos/plotline-prod-logs/2026-12-26-stored-addresses/
```

`03-repair-write.log` is the write. `01-repair-dry.log` is the first dry run,
with the 36th pair and the 13 refusals. The copies on the worker are in
`/tmp` and do not survive a deploy.

## Step 2: the recheck dry run

```sh
python scripts/recheck_property_events.py
```

06:58:52Z, after the repair's write. Exit 0. Nothing deleted. What it printed:

```
Re-checked 542 stored property row(s) on 21 parcel(s) with the matcher in image c78a5d60cb0e221b1b490e6f94b635b0de764e0d.

By county (failing / stored):
  Denver, 08: 0 / 164
  District of Columbia, 11: 0 / 203
  New York, 36: 30 / 173
  Santa Clara, 06: 0 / 2

By source (failing):
  nyc_permits: 30

By parcel (failing / stored), with the addresses that failed:
  64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1  2 BROADWAY  [New York, 36]: 30 / 64
        29 x nyc_permits  2 EAST BROADWAY
         1 x nyc_permits  2 E BROADWAY

TOTAL: 30 of 542 stored row(s) fail the matcher.

Dry run: nothing deleted. To delete exactly these rows: --delete --expect 30
```

- **None of the 30 comes from the repair.** `64a47cd8` holds a Census address
  and was not touched. The rows are permits for another street, and they fail
  CA-2's rule, deployed since 04:55Z: New York keeps no direction the parcel
  lacks. They are SA-12.
- **SP-4's row no longer fails.** `7096731a` now has its quadrant, and DC
  shows 0 of 203.

## Step 3: the requeue

```sh
python scripts/requeue_parcels.py --require-sha c78a5d6 --dry-run <8 ids>
python scripts/requeue_parcels.py --require-sha c78a5d6 <8 ids>
```

The ids are the eight the repair's write printed under "requeue after the
write", the same eight its dry run printed. Dry run 06:59:04Z. The real run
was detached at 06:59:19Z and queued all eight with exit 0. Polled read-only
about every 24 seconds; none was queued or processing at 07:01:46Z.

| Requests | Count |
|---|---|
| complete | 5 |
| partial | 3 |
| failed | 0 |

**The three partial requests each have one failed task, `usgs_topo`**, with
the upstream's `504 Gateway Timeout` from `tnmaccess.nationalmap.gov`. Every
other task of all eight completed, except the one property task that was
skipped (SA-13). The three parcels still serve the topo maps they had: 5, 7
and 6 rows, read 07:05:05Z.

### Property tasks: rows returned against rows matched

Read 07:01:54Z.

| Parcel | County | Request | Property task | Queries run / failed | Returned | Matched | Stored now |
|---|---|---|---|---|---|---|---|
| `ebe38b44` | Adams | partial | skipped: the county's records do not cover the city | 0 / 0 | n/a | n/a | 0 |
| `7397388e` | Denver | complete | complete | 2 / 0 | 0 | 0 | 0 |
| `742fc436` | Denver | partial | complete | 2 / 0 | 7 | 5 | 5 |
| `2e34406d` | Denver | complete | complete | 2 / 0 | 1 | 1 | 1 |
| `7096731a` | District of Columbia | partial | complete | 8 / 0 | 1 | 1 | 1 |
| `af8dcdf3` | Denver | complete | complete | 2 / 0 | 12 | 11 | 11 |
| `2758a216` | Denver | complete | complete | 2 / 0 | 0 | 0 | 0 |
| `7376e923` | Denver | complete | complete | 2 / 0 | 0 | 0 | 0 |

- **`742fc436` holds property rows for the first time: 5.** It returned 7 and
  matched 0 on 2026-12-26T03:48Z (CA-11). This is also the requeue batch 3
  left with the owner.
- No property task failed and no query failed.
- The three with 0 returned had 0 before (SP-2's note of 04:58Z).

## Step 4: the delete

```sh
python scripts/delete_non_property_parcels.py
python scripts/delete_non_property_parcels.py --delete --expect 14345 <31 ids>
```

Run after step 3 had finished: 0 requests queued or processing at 07:01:46Z.

| Run | When | Result | Exit |
|---|---|---|---|
| Dry run, no ids | 07:02:09Z | 31 parcels listed, 0 refused, 14,345 rows | 0 |
| Delete, 31 ids, detached | 07:02:54Z, committed 07:03:08Z | `Deleted 14345 row(s) on 31 parcel(s).` | 0 |

The dry run's 31 ids were compared as a set with the 31 in `REPORT.md`:
identical, none extra, none missing. No parcel was refused, so none had a
request in flight; the delete checks again inside its transaction.

Rows by table, the dry run's count, which is what the delete removed:

| Table | Rows |
|---|---|
| `timeline_task_years` | 10,621 |
| `timeline_request_tasks` | 1,080 |
| `timeline_requests` | 235 |
| `parcel_scenes` | 2,120 |
| `census_snapshots` | 258 |
| `property_events` | 0 |
| `parcels` | 31 |
| **Total** | **14,345** |

The same numbers as the read of 05:29Z.

## Production after the four writes

Read 2026-12-26T07:03:29Z, read-only.

| Count | Before | After |
|---|---|---|
| Parcels | 206 | 175 |
| Parcels that hold no Census address | 80 | 14 |
| Parcels with no house number | 31 | 0 |
| Featured locations | 6 | 6 |
| Scenes | 7,161 | 7,161 |
| Requests queued or processing | 0 | 0 |
| Addresses held by more than one parcel | not read | 0 |

A dry run of the delete script at 07:03:29Z counted 0 parcels.

## What is left, and whose it is

All of it is the owner's. None of it was in the authorization.

1. **`8d9ee137`.** It needs the Place's address, which the script will not
   give it. An `UPDATE` by hand, then a requeue.
2. **The 30 rows on `64a47cd8`.** `--delete --expect 30` on the recheck, then
   a requeue of that parcel, in that order (CA-8).
3. **The topo task of `ebe38b44`, `742fc436` and `7096731a`.** A requeue with
   `--sources usgs_topo` once the upstream answers.
4. **The four over 50 m and the four low house numbers** above: a read of
   their pairs in the log.
5. **The 13 left alone.** `75c90cec` is the one near miss.

## Later, 2026-12-26: a fifth write, and three owner's calls

Under a second one-time authorization, for the 30 failing rows on `64a47cd8`
and nothing else. Read first, 07:11:46Z: the API and both worker machines are
still on `c78a5d6`. `origin/main` had moved to `66a9bff`, the docs commit
that adds this file; its CI run finished without a deploy, and the two differ
in `docs/` only. Same worker machine, `857274c1e0ee68`.

| # | Write | When (UTC) | Expected | Dry run before | Actual | Check after |
|---|---|---|---|---|---|---|
| 5 | Recheck delete, `--parcel 64a47cd8…` | 07:12:18Z | 30 rows, all `nyc_permits` | 07:12:03Z: `TOTAL: 30 of 64 stored row(s) fail the matcher.` By source: `nyc_permits: 30` | `Deleted 30 row(s).` Exit-code file: `0`. | 07:12:22Z: `TOTAL: 0 of 34 stored row(s) fail the matcher.` |
| 6 | Full-scope requeue of that parcel | launched 07:12:45Z | 1 parcel | 07:12:30Z: gate passed on `c78a5d6`, 1 listed, full scope | `queued 1 timeline request(s), skipped 0.` Exit-code file: `0`. | Finished by 07:13:26Z: partial |

No count differed. No command exited non-zero. The 30 were the 29 and the 1
of step 2 above. The delete came before the requeue (CA-8).

```sh
python scripts/recheck_property_events.py --parcel 64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1
python scripts/recheck_property_events.py --parcel 64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1 --delete --expect 30
python scripts/requeue_parcels.py --require-sha c78a5d6 --dry-run 64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1
python scripts/requeue_parcels.py --require-sha c78a5d6 64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1
```

The requeue ran detached. Its request, read 07:13:33Z:

| Task | Status | Queries run / failed | Returned | Matched | Stored now |
|---|---|---|---|---|---|
| property | complete | 3 / 0 | 100 | 55 | 34 |
| census, landsat, naip, sentinel2 | complete | n/a | n/a | n/a | n/a |
| usgs_topo | failed: `504 Gateway Timeout` from the upstream | n/a | n/a | n/a | 8 topo rows, as before |

- **The request is partial for the topo task alone**, the same upstream
  timeout as the three in step 3. That makes four parcels for SA-13.
- 100 returned is the NYC permits cap, and the parcel stores fewer rows than
  it matched. Both were already on record for this parcel in
  `../2026-12-county-answers/WRITES.md`; neither was looked into here.
- A recheck dry run after the requeue: 0 of 34 fail.

The owner's calls of the same message, recorded in STATUS.md:

- **SA-11 is accepted as it stands**, because `8d9ee137` shows no wrong data.
  Item 1 of "What is left" above is therefore not planned.
- **SA-12 is this write.** Item 2 above is done.
- **SA-13 goes to batch 5**, which requeues topo for every parcel. Item 3
  above is done there, for four parcels and not three.
