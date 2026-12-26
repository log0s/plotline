# Batches 7 and 9: the production writes, 2026-12-26

The owner's steps 1 and 2 from `REPORT.md`, run by a session under the
owner's one-time written authorization of 2026-12-26: "your steps 1 and 2,
and nothing else in production". Nothing else was written to production. No
prediction was written.

**State at the end, 22:11:42Z:** worker and API on `faf6851`, 0 requests in
flight, every parcel's latest topo task complete.

| # | Write | When (UTC) | Expected | Dry run before | Actual | Check after |
|---|---|---|---|---|---|---|
| 1 | Featured `UPDATE` | 22:01:30Z | 2 rows | `rows to change 2`, `NOTHING WRITTEN`, at 22:00:54Z | `rows 2`, `COMMITTED`. Client exit 0. | Public featured list at 22:01:36Z: the new text on both rows |
| 2 | Topo requeue, `--from-ledger` | 22:05:06Z to 22:10:21Z | 14 parcels | 14 groups across 14 parcels, each `[usgs_topo]`, at 22:01:49Z | Queued 14, skipped 0. Exit code 0, from the file. 14 complete, 0 failed. | 0 parcels whose latest `*` topo row is `failed` |

No count differed from its expected one. No command exited non-zero. Nothing
was retried.

## Step 0: the deploy

| Read | Result |
|---|---|
| `git fetch`, then `origin/main` | `faf6851`, the branch's own docs commit: a fast-forward, so every hash in `REPORT.md` holds |
| `fly image show -a plotline-worker`, 22:00Z | `e7845415f57728` and `857274c1e0ee68`, both `GH_SHA=faf6851df46898d4db6bfd70d66aacb883f38784` |
| `GET /api/v1/health`, 22:00Z | `sha` `faf6851df46898d4db6bfd70d66aacb883f38784`, built 21:59:03Z |

Every command ran on worker machine `857274c1e0ee68`.

## Step 1: the featured UPDATE

Both commands are the ones in `REPORT.md`, taken from the file and not
retyped. They differ only in `DRY_RUN`. The text comes from
`scripts/seed_featured.py` in the deployed image, and the command refuses an
image with the old seed.

| | Result |
|---|---|
| Dry run, 22:00:54Z | `rows to change 2`, `NOTHING WRITTEN` |
| Write, 22:01:30Z | `rows to change 2`, `rows 2`, `COMMITTED`. Client exit 0 at 22:01:32Z. |

One transaction. It commits only if it counts 2 and the `UPDATE` reports 2.

After, from `GET /api/v1/featured` at 22:01:36Z:

| Slug | `key_stat` | Description ends |
|---|---|---|
| `green-valley-ranch` | Population more than doubled since 2010 | ...alongside Census data from 2010 on the population growth. |
| `stapleton-central-park` | Former airport site, 4,700-acre master-planned community (unchanged) | ...and USGS topo sheets reach back to 1890. |

No `key_stat` names 2000 and no description names 2003, on any of the six
rows. This closes FV-6 and the live half of T6.

## Step 2: the topo requeue

**Dry run, 22:01:49Z**, the report's command:

```sh
fly ssh console -a plotline-worker -C "python scripts/requeue_parcels.py --from-ledger --sources usgs_topo --require-sha faf6851 --dry-run"
```

`Deploy gate passed`, `Ledger selected 14 group(s) across 14 parcel(s)`, 14
lines of `would re-queue`, each `[usgs_topo]`, each for
`usgs_topo * failed/stac_5xx`. They are the 14 read at 21:33Z.

**One parcel at a time, detached,** by the owner's instruction, as the topo
run of batches 5 and 6 was. That run's loop was gone from the worker's
`/tmp` with the deploy, so it was written again with this SHA (below). Each
invocation is `--from-ledger --sources usgs_topo` with one id, so the ledger
still decides whether that parcel is selected.

| | Rehearsal, `--dry-run` | The run |
|---|---|---|
| Launched, detached | 22:03:08Z | 22:05:06Z |
| Listed or queued / skipped | 14 listed, one per invocation | 14 / 0 |
| Exit code, from the file | 0 | 0 |
| Finished | 22:03:51Z | 22:10:21Z, `ALL 14 DONE` |
| Requests | none created | 14 complete, 0 failed |

**Read at 22:11:42Z**, read-only:

| Count | What |
|---|---|
| 14 | Heal requests created since 22:05Z. All `complete`, each with a `complete` topo task, each recorded on `faf6851`. |
| 0 | Failed |
| 14 | Parcels whose latest `*` topo row is `ok`. Before: 0. |
| 0 | Parcels whose latest `*` topo row is `failed`. Before: 14. |
| 7 | Latest `*` row `absent` / `no_scenes`. Unchanged: TA-7. |
| 3 | Latest `*` row `indeterminate`, at the cap. Unchanged: TA-1. |
| 0 | Parcels whose latest topo task is not complete |
| 0 | Requests in flight |

Each of the 14 found 4 to 8 sheets and serves the number of topo cards it
served before:

| Parcel | Created | Sheets | Parcel | Created | Sheets |
|---|---|---|---|---|---|
| `0e0abf8c` | 22:05:08 | 6 | `8170fba4` | 22:08:46 | 6 |
| `1754635c` | 22:05:28 | 7 | `826709c8` | 22:08:55 | 4 |
| `189ff067` | 22:05:47 | 6 | `85d9610c` | 22:09:05 | 5 |
| `5e715766` | 22:06:27 | 5 | `9c128ab5` | 22:09:14 | 6 |
| `64a47cd8` | 22:06:37 | 6 | `e4146d5f` | 22:10:04 | 8 |
| `7096731a` | 22:06:46 | 6 | `ebe38b44` | 22:10:14 | 5 |
| `742fc436` | 22:06:55 | 7 | | | |
| `7f8bd819` | 22:07:35 | 8 | | | |

This is NV-12's first half seen working: a topo search that answers now
records `*` as `ok`. The two parcels that were one failed search from the
limit (`189ff067`, `742fc436`) are at zero.

## What differs from REPORT.md

1. **Step 2 ran as a loop of 14 invocations,** not the one command the
   report gives. The owner's authorization asked for that.
2. **Files left on the worker's `/tmp`:** `rt-ids.txt`, `rt-wait.py`,
   `rt-serial.sh`, `rt-launch.sh`, and the log and exit-code file of the
   rehearsal and of the run. A deploy clears them.

## The loop

`/tmp/rt-serial.sh` on the worker:

```sh
name="$1"; ids="$2"; shift 2
cd /app || exit 8
n=0
for id in $(cat "/tmp/$ids"); do
  n=$((n + 1))
  echo "--- $n $id $(date -u +%FT%TZ)" >> "/tmp/$name.log"
  python scripts/requeue_parcels.py --require-sha faf6851 "$@" "$id" >> "/tmp/$name.log" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "STOPPED at $id: requeue exit $rc" >> "/tmp/$name.log"
    echo "$rc" >> "/tmp/$name.rc"
    exit "$rc"
  fi
  python /tmp/rt-wait.py >> "/tmp/$name.log" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "STOPPED after $id: wait exit $rc" >> "/tmp/$name.log"
    echo "$rc" >> "/tmp/$name.rc"
    exit "$rc"
  fi
done
echo "ALL $n DONE $(date -u +%FT%TZ)" >> "/tmp/$name.log"
echo 0 >> "/tmp/$name.rc"
```

Started by `/tmp/rt-launch.sh`, which refuses if the run's log or exit-code
file exists:

```sh
name="$1"
if [ -e "/tmp/$name.log" ] || [ -e "/tmp/$name.rc" ]; then
  echo "refused: /tmp/$name.log or /tmp/$name.rc exists"
  exit 7
fi
setsid nohup sh /tmp/rt-serial.sh "$@" > /dev/null 2>&1 < /dev/null &
echo "launched $name $(date -u +%FT%TZ)"
```

`/tmp/rt-wait.py` opens a transaction with `SET TRANSACTION READ ONLY`,
counts heal requests that are not `complete`, `partial` or `failed`, and
exits 0 at zero or 9 after 15 minutes.

The launch, with `--dry-run` appended for the rehearsal:

```sh
fly ssh console -a plotline-worker -C "sh /tmp/rt-launch.sh rt-topo rt-ids.txt --from-ledger --sources usgs_topo"
```

## Reads

All through `fly ssh console -a plotline-worker -C`. The one read of the
database after the run opened with `SET TRANSACTION READ ONLY` and was rolled
back. The log and the exit code were read from their files on the machine.
