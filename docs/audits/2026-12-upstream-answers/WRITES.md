# Upstream answers: the production writes

2026-12-27 UTC. Run by the session under the owner's one-time authorization
for steps 1 to 4 of `REPORT.md`, "Steps for you, after the merge and the
deploy", as written at `566fba8`, and nothing else in production. No push,
no deploy, no `fly machine` command.

**All four steps are run.** The session stopped once, after 3 of step 2's 5
parcels, because a count differed from the report; the owner read the stop,
called it right, and said to go on. One topo task ended failed and was not
retried.

| # | Step | When (UTC) | Dry run before | Actual | State |
|---|---|---|---|---|---|
| 0 | Deploy read | 05:51:20Z, again 06:16:36Z | n/a | both worker machines and the API on `566fba8` | passed |
| 1 | Re-key New York permits | 05:52:00Z | `to re-key: 141`, `to delete (second copy): 0`, five parcels 7, 34, 37, 15, 48, `TOTAL: 141 row(s) to change.` | `Changed 141 row(s).` Exit-code file: `0` | **done** |
| 2 | Property requeue, 5 parcels | 05:53:26Z to 05:54:30Z, then 06:17:34Z to 06:21:17Z | `Re-queuing 5 parcel(s).`, five `would re-queue` lines, each `[property]`; before the last two, `Re-queuing 2 parcel(s).` | 5 queued, 5 tasks `complete` | **done**, with one stop between parcels 3 and 4 |
| 3 | Topo requeue, 10 parcels | 06:23:02Z to 06:38:58Z | `Re-queuing 10 parcel(s).`, ten `would re-queue` lines, each `[usgs_topo]` | 10 queued; **9 complete, 1 failed** (`1dc74627`), not retried | **done** |
| 4 | `ledger_gaps.py --stopped-runs` | 06:25:19Z | n/a | `0 parcel(s)` twice | **done** |

No command exited non-zero. No count differed from a dry run. One count
differed from the report (`64a47cd8`: 90 permits, not "about 86") and that
was the stop. One task ended failed.

**Three things the steps found**, each a row in STATUS.md:

- **UA-2, open.** A parcel on a street with no street type keeps the permits
  of a street that adds one. Reach, counted: 4 rows on 1 parcel.
- **UA-3, new, open.** Distinct permits render as the same card. 632 of the
  1,713 stored New York permit rows are a card a visitor cannot tell from
  another.
- **TA-7's open question is answered.** A faulty TNM 200 was caught and its
  body logged. It is under step 3.

## The deploy

The owner's record: deploy #180 (run `52064459648`) green in 2m 38s. API
health reads `566fba8`, built 2026-12-27T05:46:07Z.

The owner's reviewer's production pass, 05:47Z to 05:49Z, as given to the
session:

- The new page build is live.
- The Stapleton page drew NAIP 2023-09-25 with one trigger POST and no
  console errors.
- The status answer carried `retry_at` and `retries_exhausted`, both null.
- The list had 68 rows, withheld 0. Every tile carried `scene` and none was
  asked for twice.
- `GET /parcels/64a47cd8/events` returned 34 `nyc_permits` rows before the
  re-key.

The session's own read, 05:51:20Z:

| Read | Result |
|---|---|
| `git fetch`, then `origin/main` | `566fba8`, and local `main` is on it |
| `fly image show -a plotline-worker` | `857274c1e0ee68` and `e7845415f57728`, both `GH_SHA=566fba8…` |
| `fly image show -a log0s-plotline-api` | `GH_SHA=566fba8…` |

Every command ran on worker machine `857274c1e0ee68`. Each script printed
the same image SHA on its first line.

## Step 1: the re-key

Dry run, 05:51:33Z, exactly what the report says:

```
  to re-key:               141
  to delete (second copy): 0
  already on the new id:   0
  no raw_data, left alone: 0
  1074e64b-d8db-4e67-8bef-01bce0fbf61a: 7
  64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1: 34
  9c35ceb0-e922-4971-87a4-1ae9aab7c8d9: 37
  d9b1aab9-1081-4fa8-afc0-288c8497416f: 15
  e513188c-7de4-435e-994e-98621d88a81b: 48
Not changed by this script: 50 stored row(s) are a later issuance of their permit (a renewal). They stay as they are.
TOTAL: 141 row(s) to change.
```

Write, 05:52:00Z, `--write --expect 141`, its log and exit code kept on the
machine: the same plan, then `Changed 141 row(s).` Exit code `0`.

Second dry run, 05:52:13Z: `to re-key: 0`, `already on the new id: 141`,
`TOTAL: 0 row(s) to change.`

Read after, 05:52:19Z: the five parcels hold 7, 34, 37, 15 and 48 permit
rows, as many distinct ids, and 0 still keyed by the job.

## Step 2: the property requeue, stopped at 3 of 5

Dry run, 05:52:26Z: `Deploy gate passed`, `Re-queuing 5 parcel(s).`, five
`would re-queue` lines, each `[property]`.

Each parcel was started by itself, detached (`setsid nohup`), with its log
and exit code written on the machine. Each printed `queued 1 timeline
request(s), skipped 0.` and exit code `0`.

| Parcel | Run | Task | Queries | Rows returned | Rows matched | Permits before | Permits after | Held twice |
|---|---|---|---|---|---|---|---|---|
| `1074e64b` | 05:53:29Z to 05:53:33Z | `complete` | 3, 0 failed | 60 | 7 | 7 | 7 | 0 |
| `64a47cd8` | 05:54:01Z to 05:54:14Z | `complete` | 3, 0 failed | 161 | 90 | 34 | **90** | 0 |
| `d9b1aab9` | 05:54:22Z to 05:54:30Z | `complete` | 3, 0 failed | 150 | 31 | 15 | 29 (and its 2 sales) | 0 |
| `9c35ceb0` | **not run then**; see "The last two parcels" | | | | | 37 | 37 | |
| `e513188c` | **not run then**; see "The last two parcels" | | | | | 48 | 48 | |

"Held twice" is the number of permits (job, document, type, subtype, read
from each row's own `raw_data`) with more than one row. "Rows returned" is
now counted after a permit's later issuances are dropped, so it is lower
than the same answer counted before: `1074e64b` read 82 and now reads 60.

**`1074e64b`: 7, inside the report's "between 7 and 11".** The 4 matched
rows that were never stored were all later issuances of permits it holds.

**`d9b1aab9`: 29, "more than 15" as the report said.**

**`64a47cd8`: 90, and the report said "about 86". This is the stop.** Read
at 05:55:07Z:

| Building | Permit rows | Jobs | Stored before today |
|---|---|---|---|
| The parcel's own (one block, lot and building number) | 86 | 58 | 32 |
| Another: a different block, lot, building number and ZIP | 4 | 2 | 2 |

The 86 and the 58 are the report's own count for the parcel's street. The
other 4 are permits for the same house number on a street whose name is the
parcel's street name with a street type added. The matcher keeps them. Two
of the four were already stored, since the requeue of 2026-12-26 (SA-12);
the whole answer brought the other two. **This is UA-2 in STATUS.md: open,
not fixed, and it predates this batch.**

**How the stop was reached.** Parcels 2 and 3 were started by one command,
which stopped only on a non-zero exit or a run still in flight. So
`d9b1aab9` was requeued before the session had read `64a47cd8`'s count. The
session then judged 90 to be inside "about 86" and sent parcels 4 and 5;
that call was held before it ran, and on a second reading of the stop rule
it was not sent again. Nothing was queued for `9c35ceb0` or `e513188c`
then.

Read after, 05:56:25Z: 0 runs in flight on any of the five. Of the five,
only `64a47cd8` holds permits of more than one building.

**The owner's call on the stop:** right to stop, a count differed. Go on.
UA-2 stays open and gets its own fix after these steps.

### Before going on: the look-alike cards on `64a47cd8` (a read)

The owner's reviewer saw 18 groups of `nyc_permits` rows on `64a47cd8` that
look the same on the page: same date, type, description, permit type and
valuation. The question was whether any group is one permit stored twice.

Read at 06:16:50Z: 18 groups, 43 rows, so 25 cards more than a visitor can
tell apart. **In every group each row has its own permit number.** No group
differs in nothing a permit number carries, so nothing is stored twice.

| What tells the rows of a group apart | Groups |
|---|---|
| The document and the subtype; same job and permit type | 11 |
| The subtype only; same job, document and permit type | 3 |
| The job, the document and the subtype | 2 |
| The job only; same document and permit type, no subtype | 1 |
| The permit type and the subtype; same job and document | 1 |

Each line names what varies across a group. In the groups of three and five
rows not every pair differs in each of those, but every pair differs in at
least one, since each row's permit number is its own.

The subtypes are DOB's work codes: `MH` against `OT` in 15 groups, `FS`
against `OT` in one, `FB`, `FS` and none in one, and none at all in the
group told apart by its job. The card is built from
the job type's label, the owner's business name and the filing status. It
carries neither the permit type nor the subtype, so two permits for
different work under one filing on one day read as one card twice. **This is
UA-3 in STATUS.md.**

All five parcels, read at 06:30:14Z, after step 2 had finished:

| Parcel | Permit rows | Look-alike groups | Rows in them | Cards a visitor cannot tell apart | Groups holding one permit twice |
|---|---|---|---|---|---|
| `1074e64b` | 7 | 1 | 2 | 1 | 0 |
| `64a47cd8` | 90 | 18 | 43 | 25 | 0 |
| `9c35ceb0` | 698 | 144 | 475 | 331 | 0 |
| `d9b1aab9` | 29 | 4 | 10 | 6 | 0 |
| `e513188c` | 889 | 203 | 472 | 269 | 0 |
| All five | 1,713 | 370 | 1,002 | 632 | 0 |

Before any requeue `9c35ceb0` showed 15 such cards and `e513188c` 4 (the
owner's reviewer). The whole answers raised them to 331 and 269.

### The last two parcels

Dry run, 06:17:14Z: `Deploy gate passed`, `Re-queuing 2 parcel(s).`, two
`would re-queue` lines, each `[property]`. One parcel per command, and each
result was read before the next was sent.

| Parcel | Run | Task | Queries | Rows returned | Rows matched | Permits before | Permits after | Held twice | Rows of UA-2's shape |
|---|---|---|---|---|---|---|---|---|---|
| `9c35ceb0` | 06:17:37Z to 06:19:02Z | `complete` | 3, 0 failed | 704 | 698 | 37 | 698 | 0 | 0 |
| `e513188c` | 06:19:29Z to 06:21:17Z | `complete` | 3, 0 failed | 1,924 | 889 | 48 | 889 | 0 | 0 |

For the first three, rows of UA-2's shape: `1074e64b` 0, `64a47cd8` 4,
`d9b1aab9` 0.

Both parcels' permits are one building each. Their rows carry 4 and 5
spellings of the one street (the ordinal written or not, the type spelled
out or not), which is the same street and not UA-2.

The report's checks for step 2: every task is `complete`, not `partial`;
`9c35ceb0` and `e513188c` hold more than they did; no parcel holds two rows
for one permit. All hold. `64a47cd8` at 90 is the one that did not.

## Step 3: the topo requeue

Dry run, 06:22:36Z: `Deploy gate passed`, `Re-queuing 10 parcel(s).`, ten
`would re-queue` lines, each `[usgs_topo]`. Step 2 had finished for
`9c35ceb0` and `e513188c` at 06:19:02Z and 06:21:17Z.

One parcel at a time, detached, each with its log and exit code on the
machine. Every launch printed `queued 1 timeline request(s), skipped 0.` and
exit code `0`.

**9 complete, 1 failed.** Read before at 06:22:27Z and after at 06:39:13Z,
with 0 runs in flight:

| Parcel | Launched | Task | Latest whole-source row | Cards before | Cards after | Wrong cards before | Wrong cards after |
|---|---|---|---|---|---|---|---|
| `1dc74627` | 06:23:02Z | **`failed`** | `failed` / `other` | 10 | 10 | 2 | 2 |
| `9c35ceb0` | 06:34:12Z | `complete` | `ok` | 9 | 7 | 2 | 0 |
| `e513188c` | 06:34:34Z | `complete` | `ok` | 9 | 8 | 1 | 0 |
| `0846ce11` | 06:35:14Z | `complete` | `ok` | 4 | 4 | 0 | 0 |
| `10e84e1d` | 06:35:52Z | `complete` | `ok` | 6 | 6 | 0 | 0 |
| `177681ef` | 06:36:31Z | `complete` | `ok` | 6 | 6 | 0 | 0 |
| `1c5a3af3` | 06:36:43Z | `complete` | `ok` | 7 | 7 | 0 | 0 |
| `267aa62b` | 06:37:17Z | `complete` | `ok` | 6 | 6 | 0 | 0 |
| `639541ac` | 06:37:28Z | `complete` | `ok` | 7 | 7 | 0 | 0 |
| `7fb423de` | 06:38:46Z | `complete` | `ok` | 7 | 7 | 0 | 0 |

A wrong card is one whose stored sheet does not cover the parcel
(`NOT ST_Covers(s.bbox, p.point)`), as it was counted on 2026-12-26. Before
the three at the old cap read `indeterminate` and the other seven
`absent` / `no_scenes`, as the report says.

**What became of the 5 wrong cards:**

| Parcel | Decade | Before | After |
|---|---|---|---|
| `9c35ceb0` | 1880s | wrong, 433 m off | **removed**: `suppressed` / `topo_no_point_coverage` |
| `9c35ceb0` | 1930s | wrong, 22 m off | **removed**: `suppressed` / `topo_no_point_coverage` |
| `e513188c` | 1930s | wrong, 1,283 m off | **removed**: `suppressed` / `topo_no_point_coverage` |
| `1dc74627` | 1980s | wrong, 1,308 m off | **still served**: its task failed |
| `1dc74627` | 1990s | wrong, 1,654 m off | **still served**: its task failed |

3 are removed and 2 remain. None was replaced: the whole answers hold no
sheet of those decades that covers those two parcels. The report expected the cut
to have hidden a sheet over the parcel; for these three decades it had not.
No other card on the ten changed its sheet, and none was added.

### The task that failed, and what a faulty TNM 200 looks like

`1dc74627`'s search got a 200 from TNM whose body was not a search result.
The worker logged it at 06:23:22Z, which is what TA-7 asked the next one to
be logged for:

```json
{"error": "Expecting value: line 1 column 1 (char 0)", "showToast": true, "toastMessage": "Expecting value: line 1 column 1 (char 0)", "toastType": "warning"}
```

- It has no `total`, no `items` and no `errors`. The key is `error`,
  singular. The text is a JSON decoder's complaint about an empty document,
  so TNM is reporting that its own upstream sent it nothing.
- The new code read it as a failure because it has no item list: the task
  is `failed` with "TNM answered 200 with no item list", the whole-source
  row is `failed` / `other`, and **the parcel's 10 cards were kept.** Before
  this batch a 200 with no products was read as "nothing there" (TA-7).
- It was not retried here, as the authorization says. By the ledger's
  policy a `failed` row is `RETRY`: the backfill asks again on a later
  visit, after the cooldown and up to three times. So the parcel is not
  closed.
- The client does not ask again inside the run for this body: its retry
  covers status codes and transport errors. That is recorded in the TA-7
  row and not changed.

**TNM was degraded when it failed.** Seven small public GETs, one box,
`max=5`:

| Time | Answer |
|---|---|
| 06:23:48Z | 504 after 29 s |
| 06:24:23Z | 200, whole, after 29 s |
| 06:24:57Z | 200 with the faulty body above |
| 06:28:34Z | 504 after 29 s |
| 06:29:12Z | 504 after 29 s |
| 06:33:45Z | 200, whole, in 0.4 s |
| 06:33:54Z | 200, whole, in 1.0 s |

Each parcel had one attempt under the authorization, so the other nine were
held until TNM answered well, and sent from 06:34:12Z. That wait was the
session's choice.

## Step 4: the read

06:25:19Z, `python scripts/ledger_gaps.py --stopped-runs`, exit 0:

```
Stopped at the limit (3 failed full runs in a row): 0 parcel(s).
  none

Waiting out the cooldown before a visit tries again: 0 parcel(s).
  none
```

The listing was read after `1dc74627`'s run failed at 06:23Z. That run is
topo-only and not a full one, so it is not counted.

## UA-2's reach (a read)

Asked by the owner: across every parcel and county, how many stored property
rows sit on a street that is the parcel's street name plus a street type.

Read at 06:25:47Z on the worker, in a read-only transaction, with the
matcher's own parser (`_parse_street`, `_match_record`) and each adapter's
own reading of a stored row's address (`stored_record_address`):

| | Count |
|---|---|
| Stored property rows, all counties | 2,089, on 22 parcels |
| Rows whose address and parcel address could both be read | 2,089 |
| Parcels whose own street has no street type | 2, both New York: `1074e64b` (7 rows) and `64a47cd8` (90 rows) |
| **Rows on the parcel's street name plus a street type** | **4, on 1 parcel: `64a47cd8`, all `nyc_permits`, all the same street type** |

So UA-2 reaches the 4 rows already found and no others. Only a parcel whose
own street has no type can hold such a row, and 2 of the 22 parcels with
stored rows are such parcels. Parcels with no stored property rows were not
counted: they have nothing to be wrong.

## What is left, for the owner

1. **`1dc74627`'s topo.** Its two wrong cards stay until a topo run for it
   completes. A visit after the cooldown asks again by itself; a requeue is
   yours.
2. **UA-2:** the matcher fix, then a delete of the 4 rows.
3. **UA-3:** what the card should say so that two permits read as two.

*Later (2026-12-27): points 1 and 2 are done, under "Batch 7c" below. UA-3
is still open.*

## Batch 7c: the delete and the last topo requeue

Later the same day, under a second one-time authorization from the owner,
for the two steps of `STREET-TYPE.md` as written at `c8a5143`, and nothing
else in production. The authorization was the owner's OK for the delete.

| # | Step | When (UTC) | Dry run before | Actual | State |
|---|---|---|---|---|---|
| 0 | Deploy read | 07:21:55Z | n/a | the API and both worker machines on `c8a5143` | passed |
| A | Delete UA-2's rows | 07:22:38Z | `TOTAL: 4 of 2089 stored row(s) fail the matcher.`, all `nyc_permits`, all on `64a47cd8` | `Deleted 4 row(s).` Exit-code file: `0` | **done** |
| B | Topo requeue, `1dc74627` | 07:33:52Z | `Re-queuing 1 parcel(s).`, one `would re-queue` line, `[usgs_topo]` | 1 queued; task `complete` | **done** |

No count differed from its dry run or from the report. No command exited
non-zero. No task ended failed.

### The deploy

The owner's record: deploy #182 (run `52073750834`) green in 2m 46s. test,
deploy-api and deploy-worker passed; test-frontend and deploy-titiler were
skipped. API health reads `c8a5143`, built 2026-12-27T07:16:42Z.

Read by the owner's reviewer at 07:18Z, before the steps: 90 `nyc_permits`
rows on `64a47cd8`, and 10 `usgs_topo` cards on `1dc74627`.

The session's own read, 07:21:55Z: `origin/main` is `c8a5143`;
`fly image show` gives `GH_SHA=c8a5143…` on worker machines
`857274c1e0ee68` and `e7845415f57728` and on the API. Every command ran on
`857274c1e0ee68`.

### Step A: the delete

Dry run, 07:22:01Z, with the matcher in image `c8a5143`:

```
By county (failing / stored):
  Denver, 08: 0 / 169
  District of Columbia, 11: 0 / 203
  New York, 36: 4 / 1715
  Santa Clara, 06: 0 / 2

By source (failing):
  nyc_permits: 4

By parcel (failing / stored), with the addresses that failed:
  64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1  …  [New York, 36]: 4 / 90
         4 x nyc_permits  …

TOTAL: 4 of 2089 stored row(s) fail the matcher.
```

The two addresses the script prints are left out here. Every count is the
one `STREET-TYPE.md` said to expect.

Delete, 07:22:38Z, `--delete --expect 4`, its log and exit code kept on the
machine: the same report, then `Deleted 4 row(s).` Exit code `0`.

Second dry run, 07:22:45Z: `New York, 36: 0 / 1711`, nothing under "By
source" or "By parcel", `TOTAL: 0 of 2085 stored row(s) fail the matcher.`

Read after, 07:22:51Z: `64a47cd8` holds 86 `nyc_permits` rows, of one
building and one street name.

**Not corrected, and not authorized:** the item count on `64a47cd8`'s
finished property task row still reads 90. A property requeue of the parcel
corrects it.

### Step B: the topo requeue for `1dc74627`

**TNM was probed first, and was degraded.** Six small public GETs, one made
box over central Denver, `max=5`:

| Time | Answer |
|---|---|
| 07:22:59Z | 504 after 29 s |
| 07:23:33Z | 200, whole, in 1.0 s |
| 07:27:20Z | 200, whole, after 11 s |
| 07:27:38Z | 504 after 29 s |
| 07:33:22Z | 200, whole, in 0.5 s |
| 07:33:28Z | 200, whole, in 1.0 s |

The requeue was held until two probes in a row answered in about a second.

Before, 07:23:42Z: the latest topo task `failed` ("TNM answered 200 with no
item list", the run of 06:23Z), latest whole-source row `failed` / `other`,
10 cards, 2 of them wrong (1980s at 1,308 m, 1990s at 1,654 m), 0 runs in
flight.

Dry run, 07:33:40Z: `Deploy gate passed`, `Re-queuing 1 parcel(s).`, one
`would re-queue` line, `[usgs_topo]`.

Run, launched 07:33:52Z, detached, exit code `0`,
`queued 1 timeline request(s), skipped 0.` The run went from 07:33:56Z to
07:34:01Z.

| | Before | After (07:34:16Z) |
|---|---|---|
| Task | `failed` | **`complete`** |
| Latest whole-source row | `failed` / `other` | **`ok`** |
| Cards | 10 | **8** |
| Wrong cards | 2 | 0 |

The 1980s and 1990s are `suppressed` / `topo_no_point_coverage` and their
cards are removed. The 8 cards from the 1890s to the 1970s are the sheets
the parcel held before. This is what the read of its whole answer at 06:59Z
said it would be.

**The fleet, 07:34:16Z:** 1,052 topo cards, 0 whose sheet does not cover its
parcel, 0 runs in flight. All 5 wrong cards counted on 2026-12-26 are gone;
none was replaced.

## Checks

- No `--write`, requeue or `UPDATE` ran except steps 1, 2 and 3 above.
- Upstream: 7 public GETs to TNM, listed under step 3. No other.
- Batch 7c: one delete and one requeue, both above. Upstream: 6 public GETs
  to TNM, listed under step B.
- Every read was a `SELECT` in a transaction opened with
  `SET TRANSACTION READ ONLY` and rolled back.
- No address is in this file: ids, counts and times only.
