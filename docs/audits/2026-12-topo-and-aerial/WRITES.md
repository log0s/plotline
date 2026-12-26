# Batches 5 and 6: the production requeue, 2026-12-26

The owner's steps from `REPORT.md`, run by a session under the owner's
one-time written authorization of 2026-12-26 and its three amendments. Every
write was `scripts/requeue_parcels.py` on the running worker machine
(`857274c1e0ee68`), each after its dry run. Nothing else was written to
production. No prediction was written.

**State at the end, 20:58Z:** 175 parcels, 0 requests in flight, worker and
API on `28ef764`.

| | Before, 17:51Z | After, 20:58Z |
|---|---|---|
| Topo cards | 1,090 | 1,057 |
| Topo cards whose sheet does not contain the parcel | **203**, on 67 parcels | **5**, on 3 parcels |
| NAIP cards | 1,219 | 1,342 |
| NAIP cards with more than 5% of the 1,250 m view uncovered | **143**, on 29 parcels | **30**, on 8 parcels |
| NAIP cards of four tiles | 0 | 66 |
| Worst NAIP card, share of the view covered | 55.3% | 55.3% |
| Landsat and Sentinel-2 cards whose footprint misses the parcel (TA-2) | 0 of 7,525 and 0 of 2,093 | not requeued |

## What the owner changed along the way

1. **The first authorization:** one requeue for `naip,usgs_topo`, pilot on the
   six featured parcels, then the rest, gated on the TNM probe.
2. **17:08Z:** probe every 20 minutes for an hour, then start anyway.
3. **After the 17:30Z probe:** split by source. NAIP at once with no TNM
   gate. Topo afterwards, alone, with as few searches open at once as the
   script allows.
4. **After the pictures were pushed:** wait for that deploy, then start topo
   without a good probe. Failed parcels get up to two retries, at least 30
   minutes apart.
5. **After the first retry:** the two parcels of TA-7 go in the second
   retry, because their search failed in fact. Then: run it at once, since
   those two were last tried hours before and the spacing protects nothing.

## Gates

| Check | Reading |
|---|---|
| `main` and `origin/main` | `0718df2` at 09:29Z, holding all eight fixes |
| Worker and API after the first deploy | `GH_SHA=0718df2` on both worker machines at 09:31Z; API built 09:30:30Z |
| Worker and API after the pictures' deploy | `GH_SHA=28ef764` on both worker machines at 18:26Z; API built 18:25:06Z |
| The worker app | one started machine and its stopped standby. Every command ran on the started one |

`28ef764` differs from `0718df2` by three JPEG files, so NAIP (run on
`0718df2`) and topo (run on `28ef764`) ran the same code.

**The TNM probe**, six random places asked one at a time:

| Time | Answered of 6 |
|---|---|
| 09:31Z | 4 |
| 09:33Z | 2 |
| 17:08Z | 4 |
| 17:30Z | 1 |
| 17:50Z | 3 |
| 18:00Z | 3 |
| 18:20Z | 3 |

- Every failure was `504`, `{"message": "Endpoint request timed out"}`, at
  29.1 s to 29.2 s, with `x-amzn-errortype: InternalServerErrorException`.
  No answer was a 429 or carried a rate-limit header.
- The 17:30Z round had a second client open for about a minute: three
  requests this session sent to read the headers. It is the worst round.
- No probe was sent while a topo run was in flight.

## NAIP

`--sources naip`, on `0718df2`. All ids in one invocation.

| | Pilot: the six featured parcels | The other 169 |
|---|---|---|
| Dry run | 6 listed, each `[naip]` | 169 listed, each `[naip]`; 175 minus 6 |
| Launched, detached | 17:52:22Z | 17:55:06Z, `--max-wait-minutes 240` |
| Queued / skipped | 6 / 0 | 169 / 0, after 27 waits at `cap=25` |
| Exit code, from the file | 0 | 0 |
| Queue empty | 17:52:38Z | by 18:00:36Z |
| Tasks | 6 complete | 169 complete |
| Ledger | 50 `ok`, 52 `absent/no_scenes` | 1,292 `ok`, 1,567 `absent/no_scenes`, 14 `suppressed/naip_no_point_coverage` on 6 parcels |

- **No NAIP card was removed.** Each of the 14 suppressed years was
  suppressed or had no scenes in the parcel's earlier ledger too, and none
  holds a card.
- No search reached the cap of 200: the run wrote no `indeterminate` row.
- 123 cards are new. The 2024 flight now has 76 cards and the 2025 flight 68.
- Tiles per card: 780 of one, 442 of two, 54 of three, 66 of four.

**The 30 cards still short**, as year, tiles and share covered:

| Parcel | Cards |
|---|---|
| `dc493cc5` (Navy Yard) | 2012, 2014, 2016: 2 tiles, 67.5%. 2025: 2 tiles, 55.3% |
| `9c35ceb0` (Hudson Yards) | 2010: 3 tiles, 92.8%. 2023: 3 tiles, 85.4%. 2025: 3 tiles, 84.9% |
| `dba7f0bd` | 7 years, 1 tile, 82.6% to 84.8% |
| `1445b762` | 5 years, 2 tiles, 58.2% to 62.4% |
| `39286f1d` | 5 years, 1 tile, 68.8% to 73.4% |
| `590f63b0` | 3 years, 1 tile, 84.8% to 85.3% |
| `1074e64b` | 2023 and 2025, 1 tile, 94.7% and 94.1% |
| `e513188c` | 2010, 2 tiles, 60.1% |

The local replay found that every local card still short already held every
tile that adds anything. That was not checked against the collection for the
production parcels with no local twin. By the owner's call these cards stay
(TA-5).

## Topo

`--sources usgs_topo`, on `28ef764`.

**One search open at a time.** The worker runs two tasks at once
(`--concurrency=2`), so one invocation with every id opens two topo searches
together. The script has no flag for that. What it allows is one id per
invocation, so the run was a loop on the machine: run the script for one
parcel, wait until no heal request is in flight, then the next, and stop at
the first non-zero exit. The loop and its read-only wait are at the end of
this file. It was rehearsed with `--dry-run` before each use.

| | Pilot: the six featured parcels | The other 169 | Retry 1: the failed | Retry 2: TA-7's two |
|---|---|---|---|---|
| Dry run | 6 listed, each `[usgs_topo]` | 169 listed, each `[usgs_topo]` | 8 listed, each `[usgs_topo]` | 2 listed, each `[usgs_topo]` |
| Launched, detached | 18:28:23Z | 18:31:51Z, `--max-wait-minutes 240` | 20:49Z | 20:56:57Z |
| Queued / skipped | 6 / 0 | 169 / 0 | 8 / 0 | 2 / 0 |
| Exit code, from the file | 0 | 0 | 0 | 0 |
| Finished | 18:30:18Z | 20:17:18Z | 20:52Z | 20:57Z |
| Tasks | 6 complete | 161 complete, **8 failed** | 8 complete | 2 complete |

In all, 185 topo requests: 177 complete and 8 failed. Every parcel's latest
topo task is complete.

- **The eight failures** (`0e0abf8c`, `1754635c`, `189ff067`, `742fc436`,
  `7f8bd819`, `8170fba4`, `826709c8`, `85d9610c`) were all the TNM 504 after
  four attempts, at 124 s to 125 s each. A failed task changed nothing. All
  eight completed at the first retry, half an hour after the run ended.
- **What asking again was worth.** Of the 175 first tasks, 82 took longer
  than 29 s, which means at least one timeout. 74 of those completed on a
  later attempt. Median 24.9 s, slowest 125 s.
- No visitor request ran during the topo run.

**What the ledger says, latest row per parcel and decade:**

| Decades | Count |
|---|---|
| `ok`, and a card before today | 1,040 |
| `ok`, and no card before today | 12 |
| `suppressed/topo_no_point_coverage`, and a card before today: **removed** | **45** |
| `suppressed/topo_no_point_coverage`, and no card before | 1 |

So 45 cards were removed and 12 are new: 1,090 minus 45 plus 12 is 1,057.
The 46 suppressed decades are on 31 parcels, and none holds a card. Of the
203 wrong cards, 45 were removed, 5 remain, and 153 were replaced by a sheet
that contains the parcel.

**The 5 topo cards still wrong**, all on the three parcels whose answer is
cut at TNM's 100 products. A cut answer removes nothing (TA-1), and paging
is batch 7 by the owner's call:

| Parcel | Decades | Distance from the stored sheet |
|---|---|---|
| `9c35ceb0` (Hudson Yards) | 1880s, 1930s | 433 m, 22 m |
| `1dc74627` | 1980s, 1990s | 1,308 m, 1,654 m |
| `e513188c` | 1930s | 1,283 m |

**TA-7, new: TNM answered 200 with no sheets.** In the main run two parcels
(`177681ef`, `7fb423de`) got a 200 holding no products, and their tasks
completed as `absent/no_scenes`. Asked again at 20:19Z, the same two boxes
returned 20 and 49 products. So an upstream fault arrived as an empty
success.

- Nothing was deleted, because an empty answer names no sheet. Their six
  wrong cards stayed as they were.
- The body was not kept. A TNM answer carries `errors` and `messages`, and
  the client reads neither.
- The first retry left them out: the authorization said failed parcels, and
  their tasks said complete. The owner then put them in the second retry.
  Both completed with a real answer: `177681ef` six decades `ok`;
  `7fb423de` seven `ok` and three removed (1890s, 1900s, 1990s).
- Only these two could be found, because they held cards. A parcel whose
  answer came back short but not empty would not show.

## The pilot's checks

**NAIP, 17:53Z.**

- The six: 22 of 49 cards short before, 7 of 50 after. No card lost.
  Rodanthe gained 2025.
- Navy Yard's newest four-tile year is 2023 (snapshot `d3d1dcf8`). One tile
  for each mosaic index through the public API, with the scene key:

  | Index | Tile | Answer |
  |---|---|---|
  | 0 | `17/37500/50152` | 200, `image/jpeg`, 16,546 bytes, `public, max-age=86400, immutable` |
  | 1 | `17/37502/50150` | 200, `image/jpeg`, 23,976 bytes, the same header |
  | 2 | `17/37500/50150` | 200, `image/jpeg`, 22,601 bytes, the same header |
  | 3 | `17/37502/50152` | 200, `image/jpeg`, 18,521 bytes, the same header |

  The images were not decoded. Their size says they are pictures.
- 16 cards changed scene key under an unchanged row id: 9 on Hudson Yards, 7
  on Navy Yard. For each, the same tile address with the new key answered
  200 and `immutable`, and with the old key 200 and `no-cache`.

**Topo, 18:31Z.**

- The six: 12 of 40 cards wrong before, 2 of 37 after.
- Cards lost: Navy Yard 1930s, Stapleton 1970s, RiNo 1990s. Those are the
  three the local replay lost. None other.
- Hudson Yards: five sheets replaced; 1880s and 1930s kept, at the cap.
  RiNo: two replaced.
- 7 cards changed scene key. For each, the new key answered `immutable` and
  the old key `no-cache`.

This is the first time batch 4's caches turned over in production under a
stable row id: 23 cards, all as designed.

## The featured cards (TM-5)

Local, on the merged code: the local worker was started, NAIP was requeued
for the six featured parcels (dry run 6, run 6 queued, 6 complete), and
`make featured` rendered the six pictures. Commit `28ef764`, pushed by the
owner and deployed at 18:25Z.

| Card | Drawn from | File |
|---|---|---|
| `navy-yard-capitol-riverfront` | 2023-11-04, four tiles, all of the card | changed. The black corner is gone. The joins between flight dates show as a change of tone |
| `hudson-yards` | 2025-07-04, three tiles, all of the card | changed |
| `rodanthe-outer-banks` | 2025-05-24, one tile | changed |
| the three Denver cards | 2023-09-25, one tile | unchanged |

Navy Yard's 2025 covers 59.3% of the card and was passed over, as `b146851`
intends.

## The owner's calls, 2026-12-26

| Row | Call |
|---|---|
| TA-1 | Paging the TNM search goes to batch 7 |
| TA-2 | Accepted as latent: production reads 0 |
| TA-3 | Accepted as latent |
| TA-4 | Goes to batch 7, for CKAN and Socrata together |
| TA-5 | Stands. The short years keep their cards |
| TA-6 | Accepted as latent |

Each accepted row's assumption is now a comment at its site, as CLAUDE.md
asks. They are in this commit, which is otherwise documents.

## Deviations

1. **Topo ran as a loop of single-parcel invocations.** See above. It is the
   same script and the same flags, 185 times.
2. **The second retry was for two parcels whose tasks had not failed,** and
   ran 4 minutes after the first, not 30. Both are the owner's words of
   that evening (item 5 above).
3. **`REPORT.md` says "four worker slots".** The worker's concurrency is 2.
4. **Three TNM requests outside the probe**, at 17:30Z, to read the headers
   of a failure for the owner's question about rate limiting, and two at
   20:19Z to ask again for TA-7's two boxes.
5. **Files left on the worker's `/tmp`:** the id lists, the logs and exit
   codes, the loop and its wait. A deploy clears them. The NAIP run's own
   files went with the 18:25Z deploy; its numbers above were read before
   that.

## The loop

`/tmp/b56-serial.sh` on the worker, started detached by a launcher that
refuses if the run's log or exit-code file exists:

```sh
name="$1"; ids="$2"; shift 2
cd /app || exit 8
n=0
for id in $(cat "/tmp/$ids"); do
  n=$((n + 1))
  echo "--- $n $id $(date -u +%FT%TZ)" >> "/tmp/$name.log"
  python scripts/requeue_parcels.py --require-sha 28ef764 "$@" "$id" >> "/tmp/$name.log" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "STOPPED at $id: requeue exit $rc" >> "/tmp/$name.log"
    echo "$rc" >> "/tmp/$name.rc"
    exit "$rc"
  fi
  python /tmp/b56-wait.py >> "/tmp/$name.log" 2>&1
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

`/tmp/b56-wait.py` opens a transaction with `SET TRANSACTION READ ONLY`,
counts heal requests that are not `complete`, `partial` or `failed`, and
exits 0 at zero or 9 after 15 minutes.
