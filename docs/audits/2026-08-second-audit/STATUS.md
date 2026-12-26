# Second Audit — Status

Companion to `FINDINGS.md`, which is frozen as a record of what the code
looked like at 5f5fb42 (2026-07-29). This file is the living half: what each
finding's status is now, and where the open ones stand.

**Verified against HEAD e1006df on 2026-08-03** by reading each cited site,
not by trusting the annotations. The fourteen items triaged FIX NOW were then
executed in the five commits cited below, and their rows reflect that. Line
numbers are HEAD's, not the audit's.

The 2026-08-12 operational audit (`../2026-08-ops-audit/`) has its own section
below. Its findings are about the running system rather than the code, but two
of them bear directly on rows here — M4 above all — so they are tracked
together rather than in a second living document. The 2026-08-12 geometry
audit (`../2026-08-geometry-audit/`) is tracked the same way, in its own
section further down.

Nothing was incidentally resolved between the audit and the verification pass.
M6, L2, L5 and all six L12 items were checked specifically against the commits
most likely to have caught them — the Redis, reconciliation, and
geocoder-guard work — and none had.

**2026-12-24: the prediction rule is retired, by the owner.** *(2026-12-25 UTC,
the date the newest sections below use.)* CLAUDE.md's rule 4 no longer asks
for predictions. It now reads: a production data write (delete, update,
requeue) runs its dry run first and proceeds only if the real count matches
what the dry run printed. No predictions are written or scored for pushes or
deploys.

**Predictions still open in this file will not be scored.** None is deleted
or edited; they stay as a record of what was expected. A verdict written
before today stands. The open ones are:

- Queue batch 1's four (CI; PB-1 after a long API sleep; the worker's first
  10 idle minutes; stranded requests), in "Dispatch after sleep".
- The PB-1 before-run on the deployed SHA, added beside the second of those.
- DS-1's three (CI; the takeover in production; open task rows), in the same
  section.
- Older ones. This list comes from a text search of this file and may miss
  some; a prediction not listed is retired all the same. OD-1's "next two
  pushes close together". The SEC-2/SEC-6 block of 2026-08-22, whose four
  `Observed:` lines are empty. G2 and G3, "unscored". The cold-start range
  (12 to 20 s) and the January 2027 Fly invoice, in the Sleep section. The
  Dependabot digest-refresh, due 2027-01-08; its cloud task is still
  scheduled, and what it reports is a note, not a score.

## Summary

| | Resolved | Partially resolved | Accepted | Open |
|---|---|---|---|---|
| High (6) | **5** | **1** | 0 | 0 |
| Medium (12) | **6** | **4** | **1** | **1** |
| Low (12) | **7** | **2** | **2** | **1** |

*2026-12-25, queue batch 3: M5 moves Open → Partially resolved (its autocomplete
half is fixed, its worker half was accepted already) and L8 moves Partially
resolved → Resolved. Both by `a2f1609`, **deployed 2026-12-26T04:55Z as
`e9efd6d`**. Open is now M8 (Medium) and L10 (Low). Only these two rows were
re-tallied.*

*2026-12-26: H1 moves Resolved → Partially resolved. Nothing regressed: its
decennial half was never fixed and has been deferred since 2026-08
("Deferred, not accepted"). The H1 row and this count overstated it. Found by
the UI restyle investigation (UR-S12). Only this row was re-tallied.*

*2026-12-24, applying the 2026-12-12 reconcile: M7, L1 and L3 move Open →
Accepted. The table had no column for that, so one is added instead of leaving
them under Open. Open is now M5 and M8 (Medium) and L10 (Low). M7-5 → Resolved
is not a counted row. Only these three rows were re-tallied.*

*2026-08-26: M3 moves Partially resolved → Resolved (in code; committed, not
deployed, and none of its three acceptance heals has run). The Medium row
above is updated rather than annotated because it is a count, and a stale
count is a lie rather than a record.*

*2026-08-27: M4 moves Open → Resolved. This is the one row this update
re-tallies — the rest of the table reflects the last full audit pass, not a
fresh recount of all 30 second-audit findings. See M4's own row for why: its
stated blocker ("Resolved" needs an actual heal, not just the code) was
`../2026-08-m3/HEAL-3-decennial-2000.md`'s fleet-wide P2 sweep,
`../2026-08-m3/HEAL-1-e513188c.md` and `../2026-08-m3/HEAL-2-crawford.md`,
all run and scored 2026-08-27. This file's newer families (O, G, X, Y, Z) are
not second-audit findings and are tracked in their own sections below, not in
this table — start there for anything past 2026-08-12.*

"Partially resolved" here always means the remainder is an explicit accept or
an explicit deferral, both recorded below — never an unfinished edit.

Two rows do not fit those buckets and are not recounted here. **M4** reads
"Instrumented" as of 2026-08-25: its per-year outcomes are now persisted, but
the heal path that acts on them is M3, so it stays inside the Open four rather
than moving. *2026-08-26: M3's heal path is now built (`ae740cf` → `b7c9cbb`),
so M4's stated blocker is gone in code — but it stays in the Open four until a
heal has actually run against it. "Resolved" means the fix is in the code;
M4's remedy is a heal, and no heal has run.* *2026-08-27: the blocker named in
the sentence just above is now false — M3's three acceptance heals (P1, P2,
P3) have all run and scored, per M3's own row above. M4 moves to Resolved in
the table above; it is no longer one of the two rows this paragraph's
"do not fit those buckets" describes.* **M7-5** is a row split out of M7, not a thirteenth Medium
finding.

**X1-X3** (2026-08-26) are not second-audit findings either and are not
counted above. They come out of the M4 sweep's gate and are tracked in their
own section below. All three are now resolved and deployed — see the
2026-08-26 addendum on X1/X2 below and `../2026-08-m4-ledger/GATE-STOP.md`'s
own addendum.

## The fix commits

| Hash | Covers |
|---|---|
| dd99cee | M6, M10 (advisory lock), L11 |
| 3269bbf | L5 |
| ffb71b2 | L2, L4, L6 (source id), L7, L9 |
| ae5793a | M2 (atomicity), M3 (cooldown), counties item 13 |
| 56d6647 | M9 (exposure), L12 (CORS) |
| 0814d7e, ef2d0a2 | M4 (per-year ledger — instrumentation half; the heal path is M3) |
| 822faca, 0fc0f64, b3f8e94, ea98325, d13026e, 382329e | NORM-1 (imagery normalization step 1 — `scenes` + `parcel_scenes`, built and run locally) |
| 93ee2ff, 80455b5 | NORM-1 (step 1 backfill run against production, 2026-08-28: prediction committed before the write, scored after — every line confirmed), NORM-7, NORM-8 |
| aa23709, 008d7b2, ce810d5 | NORM-7 (the STAC enrichment pass — migration 0016's `'enriched'` provenance, `scripts/enrich_synthesized_scenes.py`, prediction; built and run against the **local** database only, production pending), NORM-9 |
| 673ce05 | NORM-7 (production enrichment attempted 2026-08-28 and stopped at the dry-run gate; nothing written), NORM-9, NORM-10 (PC throttles `/search` with 403) |
| f2d6cc3 | NORM-10 (split retry policy by endpoint, pace requests; built and tested LOCALLY only, production re-run pending) |
| 83964ef, f3a31e1, f446c11 | NORM-4, NORM-7, NORM-9, NORM-10 (the production enrichment run: clean dry run under the NORM-10 fix, prediction committed before the write, `--execute` once — 505 rows enriched, queue 0), NORM-11 |
| 61d486b, 9526805, 17c488e, fa0840e, d9e5587 | NORM-1 (imagery normalization **step 2** — the dual-write in `reconcile_source_snapshots`, migration 0017's `'selection'` provenance, prediction committed before the local sweep and scored after; **built and run LOCALLY only, not deployed**), NORM-9 and NORM-11 (both fixed in code by the same commit), NORM-12, NORM-13, NORM-14 |
| 7770e5e, fb120b8 | NORM-1 (**step 2 DEPLOYED as `efa4c63` and SWEPT over all 189 production parcels, 2026-08-29**, staged as a 30-parcel pilot then the remaining 159; prediction committed before each stage and scored after, neither edited), NORM-3, NORM-7, NORM-12, NORM-13, and three new rows NORM-15, NORM-16, NORM-17 |
| 0181c54, dad8502, 160e7ba, 33d952a, b1acf9a | NORM-1 (imagery normalization **step 3** — the five serving reads cut over from `imagery_snapshots` to `parcel_scenes` joined to `scenes`, proven by `scripts/compare_read_paths.py` while both paths were alive, then the old reads deleted; **built and run LOCALLY only, NOT deployed**), and three new rows NORM-18, NORM-19, NORM-20 |
| c96dbf8, 6934770, 6caefce, 18ddb8e | NORM-1 (**step 3 DEPLOYED in production, 2026-08-29** — Deploy A `c96dbf8` put both read paths in production, the parity harness ran there read-only over all 189 parcels with **0 divergences of every class**, and Deploy B `18ddb8e` cut serving over; prediction committed before the run and scored after, neither edited), NORM-16, NORM-18 and NORM-19 (all three **observed in production**), and two new rows NORM-21, NORM-22 |
| 65a6d3d, 24b7e48, 93ff05c | NORM-7 (the deferred footprint backlog), NORM-13 (the `scenes` arm) and NORM-18 (the item-fact refresh) — **the snapshot-scene enrichment heal, built and run against the LOCAL database only, production pending**: `scripts/enrich_snapshot_scenes.py` over `provenance = 'snapshot' AND footprint IS NULL AND source <> 'usgs_topo'`, with `scripts/shared/stac_fetch.py` extracted from the mosaic pass so NORM-10's item/search 403 split has one definition; prediction committed before the run and scored after, neither half edited. Local: queue 1,031 → 0, all `ST_Polygon`, 93 NAIP resolutions corrected, 0 unmatched, 0 errors. Three new rows NORM-23, NORM-24, NORM-25 |
| 80b68ea | NORM-22 (**the startup SAS mint DEPLOYED as `174892cc` and CONFIRMED IN PRODUCTION, 2026-08-29** — all three of `PREDICTION-NORM22.md`'s clauses, scored in that file's Observed half with the prediction untouched; the window contained a real 429 on `landsateuwest/landsat-c2` and the mint absorbed it in 10.5 s under the 60 s batch budget, and a Landsat tile served 200 inside the window so the zero-502 clause is not vacuous) and NORM-23 (confirmed a second time, independently, 0 403s and 0 404s over another 5,387). **The heal itself did not run for the third session running:** gates passed at artifact level, the pre-run measurement showed zero deltas and a 5,387 queue, and the dry run reproduced every catalogue quantity to the row — **and `.rc` read `1` again**, because `fb72aaa` catches `psycopg2.OperationalError` while SQLAlchemy raises `sqlalchemy.exc.OperationalError`. Stopped at item 4 per the prompt's own gate; **`--execute` unspent, production unwritten.** NORM-27 reopened with the exact mechanism, one new row NORM-29 |
| 1b59af7 | NORM-29 (**FIXED, TESTED, AWAITING DEPLOY** — the guard now imports `sqlalchemy.exc.OperationalError` in place of psycopg2's, the test group constructs/derives the teardown error the way SQLAlchemy actually raises one instead of importing the same wrong class as the code, and a new cross-layer test forces a real `Session.__exit__` failure to pin the premise directly rather than by agreement; delete-the-fix re-verified, 3 tests red on the reverted import) and NORM-27 (superseded again — same fix, still not deployed, still not proven in production). Local-only session, no production access, no push. `../2026-08-normalization/SNAPSHOT-ENRICH-EXIT-FIX-REPORT-2.md` |
| 1e8f133, and the record commits alongside it | NORM-1 (**step 4's DEPLOY-1 DEPLOYED as `03867c4` and SWEPT over all 189 production parcels, 2026-08-29**, staged as a 30-parcel pilot then the remaining 159, each invocation detached with its exit code read from a file and every `fly ssh` pinning `--machine`; prediction committed **before the pilot** and scored after, neither half edited — 25 scoreable, **25 confirmed**. **`imagery_snapshots` +0 on all seven counters** across the sweep, **NORM-14 CLOSED IN PRODUCTION** on a 756-task measurement, the **cooling span RUNNING from 2026-08-29T23:11:57Z**, and migration 0019 **still local and unpushed**), NORM-12, NORM-15, NORM-17, NORM-32, and two new rows NORM-36 and NORM-37 |
| 329a8a6, 41f7e76, 03867c4, cb088f8, 87bf025 | NORM-1 (imagery normalization **step 4** — `imagery_snapshots` retired from the code, built as **two deploys**: the code cutover `329a8a6` plus the probe helper `41f7e76` and migration 0018's footprint CHECK `03867c4`, then migration 0019's DROP `cb088f8` which **ships alone**; prediction `87bf025` committed before the local fleet sweep and scored after, neither half edited. **BUILT AND RUN LOCALLY ONLY — NOT DEPLOYED, NOT DROPPED IN PRODUCTION** *(true when written; superseded 2026-08-29T23:04:25Z — deploy-1 `03867c4` is deployed and swept, see the row above. Migration 0019's DROP remains local and unpushed, so the "not dropped" half still holds; **superseded again 2026-09-07T03:23:59Z — `cb088f8` deployed as part of `bac725c` and the table is dropped, so neither half holds any longer**)*. Local: three fleet sweeps over 45 parcels, `imagery_snapshots` **+0 on all seven `pg_stat_user_tables` counters** across the scored one, 7 of 7 invariants at 0, landsat conserved 43 × 45, suite 749/16 with the table present and again with it dropped), **NORM-14 CLOSED** (the accepted atomicity gap is gone, not narrowed), NORM-13 (the `imagery_snapshots` arm now closes with the table), NORM-20 (the predicted test carnage, resolved), and four new rows NORM-32, NORM-33, NORM-34, NORM-35 |
| bac725c, and the record commits alongside it | NORM-1 (**step 4's DEPLOY-2 — the DROP — DEPLOYED as `bac725c` and VERIFIED, 2026-09-07**. The owner pushed `main`; migration 0019 (`cb088f8`, an ancestor of the deployed head by `git merge-base --is-ancestor`) applied at **2026-09-07T03:23:59Z** and **`imagery_snapshots` no longer exists** — `to_regclass` NULL, its indexes and constraints absent from `pg_catalog`, `pg_stat_user_tables` no longer listing it, and `scripts/snapshot_reads.py` printing `not present` in the mode its own docstring specifies. The cooling span closed at **8 days 3 h 16 m 40 s with +0 on all seven counters** and `stats_reset` NULL throughout. Seven serving surfaces smoked read-only, all 200, including a rendered Landsat tile through the `/stac` callback and a parcel created *inside* the span. 7 of 7 invariants at 0, landsat 43 × 192. **Zero production writes by the session.** `../2026-08-normalization/STEP4-DROP-REPORT.md`), **NORM-13** (the `imagery_snapshots` arm closes with the table), **NORM-37** (resolved — the script shipped), NORM-36 (observed again), NORM-39 (the API is deployed again), and one new row **NORM-40** |

## High

*2026-12-26: this heading read "High — all resolved" until the H1 correction
below. H2 to H6 are unchanged.*

| # | Commit | Verified at |
|---|---|---|
| H1 Housing chart | 6def10c, 1c1c069. **ACS half only. The decennial half is open, and deferred.** | `census.py:57-64`; `scripts/backfill_census_housing.py`. *Corrected 2026-12-26 (UR-S12): this row read as fully resolved. `6def10c` fetches total housing units, so the chart renders its ACS years. A decennial year (2000, 2010, 2020) still cannot appear: the decennial configs carry no owner/renter split (`_DECENNIAL_CONFIGS`, `census.py:88`), and `HousingChart.tsx:33-37` requires one. `HousingChart.test.tsx:63` expects that failure with `it.fails`. **The deferral is recorded under "Deferred, not accepted", at "H1's decennial half".** NV-40 waits on the same work, and `backfill_census_housing.py` must not be run before it. `census.py:57-64` was valid on 2026-08-03; at `e6ebe59` the ACS housing variables are at `census.py:142-146`.* |
| H2 Log context | 90ea416 | `logging_config.py:28`; `celery_app.py:63-74` |
| H3 Demographics cache | 90ea416 | `demographics.py:37` |
| H4 Property outage | 256ed32 | `county_adapters.py:35-42,113-128`; `timeline.py:683-697`. *Later, 2026-08-27 (`48b7fd8`): the all-queries rule is unchanged and still the `failed` test, but it is no longer the only outcome below success — a property task now has `partial` for "some queries failed, some did not", which is the gap Z3 named. See Z3 and the `../2026-08-property-outcomes/REPORT.md` §4.* |
| H5 Address matcher | add8102 | `address_normalizer.py:34-52,76-87`; `tests/test_address_normalizer.py`. *Later, 2026-08-27 (`48b7fd8`): how many rows the matcher rejects is now on the task row as `rows_returned - rows_matched`, not only in a log line — Z4.* *Later (2026-12-12): rows stored before this fix were never re-checked. See REC-1.* *Later (2026-12-25): the overlap score this row introduced is replaced (`e477f25`, `9cf0b0a`, NV-02), and the re-check of stored rows exists (`764e349`, REC-1). Committed, not pushed.* |
| H6 Landsat duplicates | 96a7962 | `imagery.py:414-503`; `timeline.py:365,454`; `revalidate_landsat.py:65-77` |

## Medium

| # | Status | Where it stands |
|---|---|---|
| M1 Geocoder decode | Resolved (949c1b3) | `geocoder.py:158,196`. The finding's retry-asymmetry aside (only timeouts retried) is unchanged; it was flagged as defensible, not as a defect. |
| M2 Rate limiting | Partially resolved (ae5793a) | INCR and EXPIRE now ship in one pipeline with `EXPIRE … NX`, so a death between them can no longer leave an immortal counter. The X-Forwarded-For handling is accepted — see below. |
| M3 Backfill scope | **Resolved, observed — all three acceptance heals run and scored (`ae740cf`, `c98de1b`, `a6c7800`, `b7c9cbb`, `bd03432`, `5f3aa7d`; deployed 2026-08-27T15:42Z, both machines confirmed on `5f3aa7d`, `alembic_version=0012`).** P1 (`e513188c`, NAIP wrong-place card) confirmed zero-deviation: `../2026-08-m3/HEAL-1-e513188c.md`. P3 (`6563dedf` Crawford, 33 groups no self-running path could reach) confirmed, recovery landing at the optimistic end of the prediction's two branches: `../2026-08-m3/HEAL-2-crawford.md`. **P2 — the fleet-wide decennial-2000 sweep — run 2026-08-27 16:50Z-17:08Z and confirmed with zero deviation: `../2026-08-m3/HEAL-3-decennial-2000.md`.** One invocation, exit 0, 139 census-only `origin='heal'` requests, all `complete`, one `census` task row each, zero skipped, zero unreached. The dry-run selection came back **139 through the script itself** — the number Y3's addendum could only reach by hand-written SQL, and the ride-along arithmetic (140 − 1, Crawford's full-scope heal having already taken one of the 64) was written down before the run. Recovery **48 → 111 `census_snapshots` `decennial`/`2000`, exactly 63 rows, every one on a tract ending `00`**; 76 re-recorded `absent`/`api_no_data`, splitting 60 real-suffix / 16 known-204 exactly as `../2026-08-census-decennial/REPORT.md` §1.5 listed. Scope held: `imagery_snapshots` byte-identical by row id (12,751, `md5` `8839c46e…986d`), zero non-census ledger rows from the run's tasks, zero `failed` rows. `_find_reusable_request` still returns the older **full-scope** request on all three probed healed parcels — the §2.2 trigger-6 guard observed in production, not just unit-tested. **The admission reserve is measured for the first time:** `depth=25` on all 236 admission lines, `cap=25`, `hard_cap=30`, 84 refusals / 84 wait episodes / 152 poll lines, longest wait 15.6 s, total 13.0 min. The heal ceiling held; **the reserve's effect on user traffic is still unmeasured** — no `origin='user'` request arrived during the window, so P2's own caveat stands. *2026-08-27, second measurement, first at full fleet scope: the retry/ops scoring sweep enqueued 189 full-scope requests over 57.5 minutes with `cap=25 depth=25 hard_cap=30` on all 814 admission lines, 142 refusals, 672 wait polls, 1958 s of the 5400 s budget unspent, exit 0, zero unreached. The ceiling held again at four times the request count. **And the user-traffic gap is unchanged: zero `origin='user'` requests arrived in that window either**, so the five reserved slots have now gone unused across two heals. The reserve is confirmed to bound heals and remains unobserved doing the thing it exists for. `../2026-08-ops-batch/SWEEP-SCORECARD.md` §1, §8.* Two things this run did not settle are Y7 below (the ledger cannot mark a permanent absence, so the same 76 are selected again by the next `--include-absent-api` run) and a `fly logs` routing deviation recorded in §6 of the heal report. Watch: `../2026-08-m3/DEPLOY-WATCH.md`. **Census scope is per task, not per dataset: `--sources census_decennial` also runs ACS5, which is how heal 3 gained 28 unpredicted `acs5`/2009 rows (HEAL-3, ride-along). Decide whether dataset-level scope is worth a task split before the next census heal.** Original row follows. | A cooldown (`backfill_cooldown_hours`, default 6) bounds the per-visit cost and logs each suppression. The cooldown is dispatch-anchored — it reads the latest `TimelineRequest.created_at`, which includes a request the current visit may have just created — not completion-anchored; correct for cost-bounding, and the per-source work inherits it unless it deliberately changes it. Per-source scope is deferred, not accepted — see below. **Closed 2026-08-26.** `TimelineRequest.sources` carries the run's *declared* scope (all six sources for a full run, a subset for a scoped one) and `origin` says who asked; the worker intersects the declared scope with parcel eligibility and feeds the result to both the task-row creation and the coroutine fan-out, so a census-only request creates no imagery task, runs no imagery fetch and cannot reach `reconcile_source_snapshots` at all. `maybe_refetch_for_backfill` gains a ledger trigger — retryable groups per the `services/ledger.py` retry policy, folded onto the sources that would re-run them, dispatched as one scoped `origin='backfill'` request — which is the first code path able to see a `failed` year under a `complete` task. **The cooldown is still dispatch-anchored, as this row says, but is now per source:** it reads the latest request that *included* that source, so a census-only backfill at T no longer blocks a landsat backfill until T+6h and a fleet sweep no longer resets the clock on every source of every parcel at once. The three task-row triggers (census, property, topo) are **kept and none is subsumed** — a missing task row means the source never ran and so has no ledger rows, absence not being an outcome, and property writes no ledger rows in any circumstance; they keep dispatching full scope, which is also what keeps the topo trigger a one-shot latch (a topo-*scoped* run would leave the parcel's current full-scope request still lacking a topo task row and the trigger would fire every cooldown forever). Report: `../2026-08-m3/REPORT.md`; predictions for the three acceptance heals, written before any run: `../2026-08-m3/PREDICTION.md`. |
| M4 Partial census/Landsat failures | **Resolved, 2026-08-27 — see the M3 row above.** *This row's stated blocker was "M4's remedy is a heal, and no heal has run." That is now false: `../2026-08-m3/HEAL-1-e513188c.md` (P1), `../2026-08-m3/HEAL-3-decennial-2000.md` (P2, fleet-wide), and `../2026-08-m3/HEAL-2-crawford.md` (P3) all ran and scored 2026-08-27. Not deployed at the same commit M4's own instrumentation shipped under, but "resolved" tracks the fix landing and running, per this file's deploy-state convention — see M3's row for the deploy timestamps.* **Instrumented (`0814d7e`, `ef2d0a2`, 2026-08-25) — per-year outcomes persisted; heal path pending M3.** *2026-08-26: the heal path is built (M3 above, `../2026-08-m3/REPORT.md`) and committed, not deployed; no heal has run, so this row does not move. Two things found while building it belong here rather than below: a source that lost **every** year recorded nothing at all (Y2 — the instrument was silent exactly where the loss was total), and a group the code has stopped attempting keeps its stale outcome forever (Y3).* | **Every attempted year now records an outcome in `timeline_task_years`: `ok` / `failed` / `absent` / `suppressed` / `indeterminate`, with a machine reason. All seven per-year sites are wired (`docs/audits/2026-08-m4-ledger/REPORT.md` §4), `scripts/ledger_gaps.py` is the read query, and the design is `docs/audits/2026-08-m4-design/INVESTIGATION.md`. Two things this does *not* do. (a) **Task status semantics are unchanged** — a task with failed years still ends `complete`, and the census `{}` skip still increments nothing; the ledger is the record, and what to do with it is M3. (b) **The ledger starts at deploy and carries no history** — no backfill exists or can exist, since the outcomes it records were never written down. A parcel last fetched before deploy has zero rows, and its absence from `ledger_gaps.py` means "not yet swept", not "healthy". Committed, not yet deployed as of 2026-08-25; the prediction for the first full sweep is `docs/audits/2026-08-m4-ledger/PREDICTION.md`, written before deploy. The four occurrences below are what the ledger would now make visible; none is healed by this batch.** Original row follows. `timeline.py:234-259`, `:616-692` (the census year loop moved into `_fetch_census_years` in b5a306a; line numbers refreshed after c82ed51 shifted the file), **and `:434-506`, the topo path — a TNM response truncated at its cap (T3 below), or a product skipped for a missing `sourceId`, drops whole decades under a `complete` task exactly as the census and Landsat halves do, so topo/TNM is the third silent-drop door, not a footnote to the other two.** *Precision correction, 2026-08-15 (source inventory): this clause originally also named "a TNM search that fails", and that half was wrong — a **whole-search** TNM failure propagates out of `_search_and_persist_topo` to `_fetch_usgs_topo`, which marks the task **`failed`**, not `complete` (`timeline.py:457-462`). What does match this row as written is the cap (`usgs_topo.py:89-97`) and the missing-`sourceId` skip (`timeline.py:513-518`). Its sibling, the unparseable-`publicationDate` skip (`timeline.py:497-505`), is a **latent guard rather than a live door** — `select_topo_items` already drops items whose year will not parse (`usgs_topo.py:113-116`), which is the same reachability T2 below establishes for the 1900 fallback, so nothing reaches it.* — failures counted, never persisted, so nothing can target the gaps. Sharper than the finding states on the census half: a year the API has no data for returns `{}` and is skipped by `if data:` (`:639` decennial, `:666` ACS5) **without** incrementing `failed_requests` (`:653`, `:680`), so the all-failed check at `:692` cannot see it either. The gap is not merely unpersisted — it is invisible to the task's own failure arithmetic, which is why a parcel could sit at `complete` with four of six ACS years missing. One instance of that shape — years lost to the 2020 tract redistricting — is healed by b5a306a and its `scripts/heal_tract_vintage_gaps.py`; the general problem of persisting per-year failures is untouched. **Observed in production four times.** (1) is attributed to Planetary Computer SAS signing, and (3) and (4) were lost against `api.census.gov`; (2)'s cause is not established — `docs/audits/2026-08-ops-audit/FINDINGS.md` records that it happened, not why. *(Corrected 2026-09-10, per `docs/posts/2026-08-instrument-the-silences.VERIFY-NOTES.md` §6 item 5: this sentence read "three times, from three independent upstreams", which counted (1)–(3) and assumed (2)'s mechanism.)* (1) 2026-08-11: a burst of 21 SAS signing 429s in four seconds cost one parcel 20 of its 43 Landsat years. (2) 2026-08-12 00:45Z: a second parcel (Ocean County NJ) lost 8 Landsat years — after the incident, and **on production that did not have a536d07**. The throttle was committed 2026-08-11 and left unpushed; CI deploys on push, so the running release was still pre-throttle when those years were lost. Whatever else a536d07 does, it demonstrably did not prevent this: the loss is post-commit and pre-deploy, and no signing-throttle event appears in any log buffer. (3) 2026-08-12 01:25Z: four `httpx.ReadTimeout`s against `api.census.gov` cost a Maricopa parcel its acs5 2021 and decennial 2020 rows — the Census API, not our signing, so no throttle could have helped. Each of the three ended `complete`, and backfill only triggers on failed/missing tasks, so none of them has a healing path. **This row is not "mitigated".** Capping our own call rate narrows one of three doors; a year lost to a Census timeout, a TNM endpoint returning non-JSON (see the zero-topo parcel in the ops audit's §8), or any upstream we have not met yet is still silently dropped under a `complete` task. M4's per-year failure persistence is the actual fix, and it is now scheduled work rather than deferred design — see below. Evidence: `docs/audits/2026-08-ops-audit/FINDINGS.md` §0, HIGH-2, MEDIUM-2. **(4) 2026-08-12, from the geometry sweep: one parcel — `2f1b332e`, Racebrook Road, Orange, Connecticut — still holds only 5 census years (decennial 2010; acs5 2012, 2015, 2018, 2023) against 7–9 for its peers, *after* a full re-run. It is the sharpest instance yet, because nothing in the system can say whether those years re-failed or were never published: the task ended `complete`, no failure was recorded, and the 63 `Census API: no data for tract` 404s observed during the sweep are indistinguishable from genuine absence. Connecticut's 2022 county-to-planning-region change makes genuine absence entirely plausible — which is the point. Telling the two apart is exactly what per-year persistence would buy, and no heal script can be written until it can. Only 3 census rows across 2 parcels were gained sweep-wide, so the opportunistic ride-along did not reach it.** Evidence: `docs/audits/2026-08-geometry-audit/HEAL-SCORECARD.md` §7. *A later commentary restated that ride-along as a net **loss** of 3 rows across 44 parcels; it is a phantom, closed in `docs/audits/2026-08-geometry-audit/CENSUS_TRIAGE.md` — `census_snapshots` has no deletion path, so no census loss is reachable and no new M4 occurrence follows from it. (4) above remains the only occurrence from the sweep.* **Two mechanism gaps recorded 2026-08-15 by the source inventory (`../2026-08-source-inventory/INVENTORY.md`) and tracked as N1 and N2 below.** N1 is a **fourth door, not a fourth occurrence**: `_sas_get` retries only 429 (`stac.py:315-316`), so an unretried PC 5xx or connection error on the signing endpoint returns `False` from `_validate_asset` (`stac.py:1014-1021`), which `_validate_selection` reads as "item is broken" and answers by walking **every** same-period candidate against the same unhealthy endpoint (`stac.py:1111-1127`) before dropping the period (`stac.py:1130`) under a task that still ends `complete` (`timeline.py:435`). N2 names the mechanism behind instance (3): `CensusFetcher._request` has no retry at all (`census.py:249-253`), so **not one of that incident's four `httpx.ReadTimeout`s would have been retried** — this row recorded the outcome, never that the client did not try again. **Neither changes this row's remedy, only its occurrence surface.** Retry-policy work would reduce how *often* a year is lost; only per-year failure persistence makes a loss *visible*, and that is still the scheduled work below. **Deployed 2026-08-26T00:51:55Z. The first full sweep was authorised the same day and did not run — `../2026-08-m4-ledger/GATE-STOP.md`.** Migration `0011` never reached production (X1 below), so `timeline_task_years` does not exist there and the ledger holds nothing. `PREDICTION.md` is **unscored in full**: P1-P6 every one name a population the sweep did not create, and the file is not edited. No `HEAL-SCORECARD.md` and no `BASELINE.txt` exist for this run; a baseline captured before the ledger works would make every later sweep diff against a lie. **`2f1b332e` (Racebrook Road) is unchanged and the ledger still says nothing about it** — occurrence (4) above stands exactly as written, and telling re-failure from genuine absence remains impossible until X1 is fixed and the fleet is swept. Worse than a delay: X2 records that the deployed recorder now fails every timeline request against the missing table. **2026-08-26T01:29Z: X1 and X2 both resolved and deployed** (`edc13db`) — `0011` is applied, `timeline_task_years` exists, and no request was lost in the interim (zero `timeline_requests` created between the `00:52Z` deploy and the fix landing). The ledger now holds nothing only because it has not been swept, not because the table is missing. The sweep itself, and the four occurrences this row names, remain unaddressed. **First full production sweep, 2026-08-26 02:16:35Z-03:04:07Z — the ledger is populated and PREDICTION.md is scored: `../2026-08-m4-ledger/HEAL-SCORECARD.md`, baseline `../2026-08-m4-ledger/BASELINE.txt` (16,244 rows, captured 03:07Z under `3a86dd69211c460cee22245d30605941fdd55168`).** One `revalidate_landsat.py --max-wait-minutes 90` run reached **184 of 184** parcels, exit 0, zero skipped, zero unreached; all 184 requests ended `complete`. Two sentences above are now false and are corrected here rather than rewritten: the ledger no longer holds nothing, and occurrence (4) is no longer undiagnosed. **Every falsifiable prediction held.** P1 confirmed exactly — every parcel recorded 43 `landsat` / 12 `sentinel2` / 17 `naip` / 4 `census_decennial` / 6 `census_acs5` groups, no exceptions, plus 1-10 topo rows; P2 confirmed at 16,244 against 16,100 ± 300; P3 confirmed and tighter than written — Sentinel-2 2015 reads `absent`/`all_cloud_filtered` on **exactly** the nine O6 parcels and `no_scenes` on none, which was the stated falsifier for the empty-chunk probe; P4 confirmed at the floor with **zero `failed` rows fleet-wide**, matched by zero signing failures, zero STAC chunk failures and zero census timeouts in the log capture; P5 confirmed at 8 `indeterminate` (7 NAIP item-cap on one parcel, 1 TNM row-cap), **zero with the `no outcome` reason** — the residual pass that would have signalled a new dropped-group defect did not fire; P6a and P6b both zero. The `ok` set equals the served set row for row on `landsat` (7,912), `sentinel2` (2,199) and both census datasets. **One deviation inside P2, called out in the prediction itself:** the topo split came back 1,154 decade rows over 183 parcels plus 2 `*` rows, not ≈989 over 157 plus 27 — the ledger counts decades in the TNM response, the 6.3/parcel historical average counted decades that produced a snapshot, and PREDICTION §8 flagged that gap as UNVERIFIED before the run. **Snapshot churn was zero, not minimal:** the before-state (02:15:22Z) and after-state (03:07Z) captures of all 12,547 `imagery_snapshots` rows and 1,442 `census_snapshots` rows are identical, so the sweep created and deleted nothing — the fleet was already swept under the S2-year code on 2026-08-25 and reconciliation had nothing to do. **Occurrence (4), `2f1b332e` Racebrook Road, is answered.** Its five missing census years all read `absent`/`api_no_data` with the tract in `detail`: acs5 2009, acs5 2021, decennial 1990, 2000 and 2020 were each asked as *empty response for tract `09170157100`*, while every succeeding year but one was asked as tract `09009157100`. **Not a re-failure — the API returned nothing for the tract we asked about.** Fleet-wide it is the only parcel of 184 missing decennial 2020 and the only one missing acs5 2021, and the 1990/2000 absences are the fleet-wide pattern (decennial 1990 is `absent` on **all 184 parcels**; 2000 on 137; acs5 2009 on 75 — the first measurement ever taken of the `if data:` skip). Whether `09170` is the right tract to ask for a 2020/2021 vintage is a new question, tracked under To investigate. What is settled is that this row's stated blocker — that nothing could tell re-failure from genuine absence — no longer holds. The heal path itself is still M3. **Two findings this sweep produced, neither of them in the ledger:** (a) `e513188c` still *serves* a NAIP 2023 card built from tile `nj_m_4007309_sw_18_030_20230820_20231019` while this run's ledger records that group `suppressed`/`naip_no_point_coverage` on that same item id — the point-coverage gate (`14b59af`) refuses to write such a row but does not remove one already written, and it is the only instance in the fleet; tracked under To investigate. (b) The log capture lost 02:53-02:55Z, 8 of 184 requests, which is why three `suppressed` ledger rows on `8d9ee137` have no matching log line — the ledger held what the capture dropped, which is the instrument demonstrating its own purpose. **Occurrence (4) is resolved in code, pending requeue (`4ce1822`, 2026-08-25; committed, not deployed, and `2f1b332e` has not been re-run).** The mechanism is a **county-equivalent** change, not a tract redistricting: tract 1571 never moved, but Connecticut replaced its counties with planning regions for data tabulated in 2022 (`www2.census.gov/geo/pdfs/reference/ct_county_equiv_change.pdf`), so the same tract is `09009157100` through ACS 2021 and `09170157100` from ACS 2022. The parcel stores the current — planning-region — FIPS, and `_GEOGRAPHY_VINTAGES` named a vintage for only the four years that were failing when `b5a306a` was written; the other six fell through to the stored tract, which is exactly where the county-equivalent change lands. Every year the geocoder can serve now names its own vintage, and no Connecticut rule or crosswalk table was needed — the geocoder already draws the boundary where the data API does (`09009157100` at `Census2010_Current`/`Census2020_Current`/`ACS2021_Current`, `09170157100` at `ACS2022_Current`/`ACS2023_Current`), verified live. **Three of the five missing years come back, not five:** acs5 2009, acs5 2021 and decennial 2020. Decennial 1990 and 2000 are two separate defects found in the same investigation, neither caused by the county code and neither fixed — both are recorded under To investigate below. **One fleet-wide behaviour change rides along:** acs5 2009 now resolves at `Census2010_Current` instead of using the stored tract, so a parcel redistricted in 2010 is asked under its 2010 tract — never worse than today (the 2010 tract is strictly closer to 2009's 2000 geography than the 2020 tract is) and able only to add rows, but a future full-fleet re-run may gain acs5 2009 rows on parcels unrelated to this pass. Report, live API matrix and blast radius: `../2026-08-racebrook/REPORT.md`; the requeue prediction, written before the run, is `../2026-08-racebrook/PREDICTION.md`. **What this does not close:** the heal path is still M3, and the three other occurrences are untouched. **Requeue run and scored, 2026-08-26** (`../2026-08-racebrook/REPORT.md` §10, addendum to `PREDICTION.md`): one `scripts/requeue_parcels.py --require-sha 4330833 2f1b332e-…` invocation against the deployed SHA, exit 0, request `c8e28d15` reached `complete` in 38s with no admission wait. `census_snapshots` went 5 → 8 exactly as predicted — acs5 2009 (2757/1154), acs5 2021 (2453/1144), decennial 2020 (2604/1169), all `09009157100`; the five pre-existing rows unchanged. The ledger's ten census groups came back 8 `ok` / 2 `absent`, decennial 1990 and 2000 still `absent`/`api_no_data` against the stored tract, matching the prediction row for row. `imagery_snapshots` (68 rows, 43/12/6/7 by source) is byte-identical before and after by row id — zero churn. Four `Resolved tract for vintage` log lines, one per distinct vintage, zero fallback warnings. **Occurrence (4) is resolved, not merely resolved-in-code: every falsifiable clause of `PREDICTION.md` confirmed, zero deviations, zero anomalies.** The two other defects the same investigation found — decennial 1990's dead endpoint and 2000's tract-width mismatch — are untouched and remain open below; the heal path for the general M4 shape is still M3. **Both are now measured and fixed in code, 2026-08-26 (`e6afa9b`, committed, not deployed, no sweep run under it) — see their own entries under To investigate and `../2026-08-census-decennial/REPORT.md`.** The measurements in this row stand as taken and are not edited: they were taken over 184 parcels, the fleet is now 186, and the same query on 2026-08-26 reads decennial 1990 `absent` ×186, decennial 2000 `absent` 139 / `ok` 47, acs5 2009 `absent` 74 / `ok` 112. What changes is the reading of them — decennial 1990's fleet-wide uniformity was an endpoint that has never existed, and decennial 2000's was a tract width, on 80 of the 139. Neither was ever about the tracts having no data, which is precisely what an `absent` row asserted and what the reason split now prevents. The first sweep carrying the fix is predicted in `../2026-08-m4-ledger/PREDICTION.md` P7-P11. |
| M5 Sync I/O on the loop | **Autocomplete half resolved (`a2f1609`).** **Deployed 2026-12-26T04:55Z as `e9efd6d`.** The worker half stays accepted. *Earlier status follows.* Open | `geocode.py:55-57,146-151`; `timeline.py:310-360`. The worker half is accepted; the autocomplete half is not. *Later (2026-12-25): both Redis calls in the autocomplete route run in the threadpool (`_cached_suggestions`, `_store_suggestions`). Test: `test_autocomplete_keeps_redis_off_the_event_loop`, which compares the thread of each Redis call with the event loop's. The line numbers above are from before the change.* |
| M6 Redis socket timeouts | Resolved (dd99cee) | `socket_timeout` and `socket_connect_timeout` of 2s on both clients, matching the DB probe's `statement_timeout`. |
| M7 ORM/schema drift | **Accepted.** *Set by the reconcile, 2026-12-12. Earlier status follows.* Open | Partial indexes in `0009:49`, `0010:67,83` absent from `models/parcels.py`; `conftest.py:55-190` still hand-written DDL. **Understated by three items the M4 design investigation found (§1.5): (4) `idx_parcels_address`, the GIN index created at `0001:67-73`, is absent from the ORM; (6) `index=True` on `TimelineRequest.parcel_id` and `TimelineRequestTask.timeline_request_id` implies `ix_*` names while the database carries `idx_timeline_requests_parcel_id` and `idx_trt_request` — harmless today, a duplicate-index hazard for any autogenerate. Item (5) has its own row below.** *(2026-12-12) The list omits `idx_timeline_requests_parcel_full_scope` (`0012:131`). Never run autogenerate without reading this row.* |
| M7-5 `ck_trt_*` name drift | **Resolved (`1f7e398`).** *Set by the reconcile, 2026-12-12. Earlier status follows.* Open | **The ORM declares `ck_trt_source` / `ck_trt_status` on `timeline_request_tasks` (`models/parcels.py:202-209`); the database has `ck_timeline_request_tasks_source` / `ck_timeline_request_tasks_status` (`0002:117-128`, replaced `0008:35-39`). An `op.drop_constraint("ck_trt_source", …)` written from the ORM would fail against production.** Split out of M7 because it is the only drift item that is a *trap for a future migration* rather than a missing declaration, and `timeline_request_tasks` is the table M4 hangs off. Migration `0011` avoids it by issuing no `ALTER` on that table and naming every new constraint explicitly, with the ORM repeating those names — so `timeline_task_years` starts without drift. UNVERIFIED, still: the prediction that the drop would fail is inferred from migration source, not from `pg_constraint` on production. *Later (2026-12-12): the names now match the database. No test guards them.* |
| M8 DO NOTHING freezes records | Open | `property_events.py:74`; `county_adapters.py:473,741`. |
| M9 Titiler callback path | **Callback login accepted.** *Set by the reconcile, 2026-12-12. Earlier status follows.* Partially resolved (56d6647) | `/warmup` (30/min as shipped in 56d6647; **60/min since `69b94e1`, 2026-08-04** — `api/imagery.py:624`; corrected here 2026-08-15, see N3) and `/{id}/stac` (600/min) now carry rate limits. The routing itself is accepted — see below. *(2026-12-12) It hands out tokens the vendor gives anyone. The 600 per minute limit bounds the cost.* |
| M10 Migration on boot | Partially resolved (dd99cee) | A session-scoped `pg_advisory_lock` in `alembic/env.py` serializes concurrent boots. The worker-ahead-of-schema window is accepted — see below. **This row is now false, 2026-08-26. The advisory lock has never serialized anything, because the state it serializes against is rolled back before a second boot can read it — see X1 below.** Two API machines ran `0010 -> 0011` eighteen seconds apart, both reporting success, and the database stayed at `0010`. *Corrected 2026-08-26: that pair is not evidence about the lock in either direction — `825d69b7e46618` logged `Migrations complete.` at `00:52:28Z` and `48e0de9a713918` logged `Running database migrations...` at `00:52:40Z`, so the boots never overlapped and nothing was contended. The second boot re-ran the upgrade because the version bump had been rolled back.* The lock also silently discards every migration it guards, which is the larger half. Read this row as **Open** until X1 is fixed. **Re-marked 2026-08-26 after X1.** The row's accept still stands on its own terms — migrations to date are additive and the worker-ahead-of-schema window is seconds — and the *race* the lock was added for is real. What was wrong was the implementation, not the diagnosis: as written the lock silently rolled back every migration it guarded, so for 22 days the mitigation for M10 was strictly worse than no mitigation at all. *Dates in this row are UTC: `dd99cee` is authored `2026-08-03T17:56:19-06:00` = `2026-08-04T00:56Z`, and discovery is `2026-08-26`, giving 22 days. Differencing the local calendar dates gives 23, which is what this re-mark said until 2026-08-26; UTC is the convention, because every log timestamp the finding rests on is UTC.* **Resolved again at `edc13db`**, and this time the property has a test — `test_concurrent_boots_from_0010_converge_on_head` runs two real boots against one database from `0010`, holding the lock itself until both are provably blocked on it before releasing, so the contention is forced rather than hoped for. That property had never been tested. **First production observation, 2026-08-26T01:29Z:** `48e0de9a713918` ran the real upgrade and committed; `825d69b7e46618` booted 15s later, found `0011` already at head, and performed no upgrade. That is what the logs show, and it is the first boot pair to run against committed state. *They do not show a lock wait* — the first machine's head check is `01:29:41Z` and the second pulls its image at `01:29:51Z`, so the second boot may never have contended for the lock at all. The serialized outcome is observed; the serialization is not. Detail: `../2026-08-m4-ledger/GATE-STOP.md` addendum. |
| M11 Failures vanish from UI | Resolved (256ed32) | `ParcelInfo.tsx:131-133,268-275`; `DemographicsPanel.tsx:78-95`. *Later (2026-12-12): the `partial` task status (`48b7fd8`) came after this fix, and `ParcelInfo.tsx:140-142` does not list it. **Open again for `partial` only:** NV-33, FIX, batch 8.* |
| M12 Celery config | Resolved (05bb263) | `celery_app.py:31-33,55`; `timeline.py:950-958`. |

## Low

| # | Status | Where it stands |
|---|---|---|
| L1 STAC pagination loop | **Accepted.** *Set by the reconcile, 2026-12-12. Earlier status follows.* Open | `stac.py:145-167` — still no page counter. *(2026-12-12) Only the worker runs it, and its 1800 s limit ends a runaway loop.* |
| L2 strict-zip landmine | Resolved (ffb71b2) | Groups filtered once, zipped over the filtered list; test covers an empty group. |
| L3 WHERE-clause escaping | **Accepted.** *Set by the reconcile, 2026-12-12. Earlier status follows.* Open | `county_adapters.py:48-58` escapes quotes only; anchoring still differs between `:236,:332,:425,:480` and `:697,:759`. *(2026-12-12) An unescaped `%` or `_` only widens the search, and the matcher rejects the extra rows. NV-02 and FV-3 cover the cases where that fails.* *Later (2026-12-25): NV-02 and FV-3 are fixed in code (`e477f25`, `9cf0b0a`, `06d337c`), and FV-1 (`db3410c`) gives NYC sales the same anchoring as the others. Committed, not pushed. The escaper is unchanged.* |
| L4 STAC fetch host | Resolved (ffb71b2) | Allowlisted to `planetarycomputer.microsoft.com`, the only host any Landsat row carries. |
| L5 Geocoder county fallback | Resolved (3269bbf) | Fallback removed on both paths; `scripts/heal_county_fallback.py` clears rows already carrying one. Dev had zero. |
| L6 TNM caps and ids | Partially resolved (ffb71b2, c82ed51) | Products with no `sourceId` are skipped instead of colliding on `stac_item_id=""`. Pagination is still accepted — see below — but the cap is no longer silent: c82ed51 warns when a TNM query returns exactly its cap (T3 below). *Later (2026-12-12): a product whose `sourceId` is present but null would be stored as `"None"`. None locally. One line, with NV-05 (NV-62).* *Later (2026-12-26): NV-62 is fixed (`3800376`): a null `sourceId` is read as no id and takes this row's skip. Committed 2026-12-26 on branch `batch-5-6-imagery`, not merged, not pushed, not deployed. Production holds no topo scene with the id `None` (0, read 2026-12-26T08:25Z), so it never happened there.* *Later (2026-12-26, evening): Deployed 2026-12-26 as `0718df2` (API built 09:30:30Z; both worker machines read it at 09:31Z). Paging the search is batch 7, by the owner's call on TA-1.* |
| L7 `_fetch_source` coordinates | Resolved (ffb71b2) | Defaults removed; two test call sites were relying on them. |
| L8 Autocomplete self-DoS | **Autocomplete half resolved (`a2f1609`).** **Deployed 2026-12-26T04:55Z as `e9efd6d`.** *Earlier status follows.* Partially resolved (the commit carrying this note) | **Clear-before-resolve half: resolved.** `SearchInput.tsx` now defers the clear behind the promise `ParcelInfo` returns from `mutateAsync` (`clearOnSettle`, all four former `setValue("")` sites), so a 422 or 502 leaves the typed address in the box — re-enabled, error underneath — and only success clears it. The three `it.fails` markers in `SearchInput.test.tsx` are gone; those tests are ordinary guards now (5 tests, all green). `SearchBar.tsx` was checked for the same shape and is **not affected, guarded by test**: it sets `value` to the selected address or leaves it alone and never calls `setValue("")`, and `SearchBar.test.tsx` now pins that through the real `useGeocodeMutation` on both captured error fixtures. **Autocomplete half: still open** — `useAddressAutocomplete.ts:12` is still a 150ms debounce against the 60/min/IP limit, and 429s are still swallowed to `[]`. That remainder is a policy-risk item, not only a robustness one: komoot's published posture for Photon is *"Extensive usage will be throttled or completely banned"* with heavy users told to self-host ([source landscape](../../research/SOURCELANDSCAPE202608.md#5-retrieval-pattern-findings-q7--the-rate-limit-gap) §5.5, which names L8's debounce as multiplying exactly the traffic that gets you banned), and per [N4](../2026-08-source-inventory/INVENTORY.md#n4-photon-failure-returns-an-empty-suggestion-list) a throttled or banned Photon is indistinguishable in our UI from an address with no matches, so we would not see it happen. Detail: `docs/audits/2026-08-frontend-tests/05-l8-clear-before-resolve-report.md` (trace) and `06-l8-fix-report.md` (fix). *Later (2026-12-12): the 429 is dropped in `api/geocode.ts:37`, before the hook. Queue batch 3.* *Later (2026-12-25): the debounce is 300 ms and `fetchAutocompleteSuggestions` rejects on any non-200, the 429 included. Both live in the hook and the client, so both search boxes get them. The message is shown by `SearchBar` only (SP-1).* |
| L9 Tile-proxy input | Resolved (ffb71b2) | `z` capped at 0–24; `x`/`y` given one generous static bound, since anything inside it but outside the COG extent already returns a transparent tile. |
| L10 Raw error strings | Open | `schemas/imagery.py:25,38`; `timeline.py:198,402,650`. *2026-08-22: the log half the security audit reopened (SEC-4/SEC-7) is resolved in `52b0223` — `app/redact.py` at the log pipeline and the task-row sinks; the client-facing accept stands.* |
| L11 Prefork engine | Resolved (dd99cee) | `worker_process_init` → `engine.dispose(close=False)`. |
| L12 Misc | Partially resolved (56d6647) | CORS `allow_credentials` dropped. Still open: JSON vs JSONB (`models/parcels.py:323`/`:398`), "declined 0%" (`demographics.py:203-211`), the URL-normalization chain (`config.py:83-89` **and** `alembic/env.py:36-42`), `Dockerfile.fly` running as root with gcc, and DC's hardcoded permit layers (`county_adapters.py:403-411`). *Later (2026-12-12): "declined 0%" is at `demographics.py:271` and `:286`. Queue batch 9. The other parts are accepted or deferred in the backlog review.* *Later (2026-12-26, second round), by the owner: UR-S7 (a real 0% owner-occupied is treated as missing, `demographics.py:296` and `NeighborhoodSnapshot.tsx:15`) joins batch 9 beside "declined 0%". Its row is in "UI restyle investigation".* *Later (2026-12-26): "declined 0%" is resolved (`92b13ba`). Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed. Both sentences say "held steady" when the rounded change is zero. **UR-S7 was not built with it.** The brief for this batch listed L12-sub, NV-22 and FV-6, and UR-S7's other half is a frontend file, which the batch could not touch. It stays open in its own row.* *Later (2026-12-26, after the deploy): "declined 0%" is deployed as `faf6851`.* |

## Counties reconciliation

Items 1–12 and 14–16 are resolved by c296b3a; `SUPPORTED_COUNTIES.md` was
spot-checked against the adapters and matches, and its 2026-08-03 stamp is
true.

**Item 13 (row caps)** is partially resolved by ae5793a. Pagination is
accepted: five caps spread across three shared clients, built against a
hypothesis about overflow that nothing has yet confirmed. The half that
mattered is implemented instead — each client now logs a warning when a query
returns exactly its cap, naming the resource and the cap, so truncation is no
longer indistinguishable from a complete answer. If those warnings start
appearing in production, that is the evidence pagination was waiting for.

Of the "code oddities": the bare-`Exception` item is resolved by 256ed32; the
module docstring (`county_adapters.py:1-12`) and `parse_date`'s docstring
(`:62-67`) are **resolved in the 2026-08-19 readback batch — see R2 below for the
hash caveat**. The module docstring now names all three platforms rather than
only Socrata, and `parse_date` is described as the shared cross-platform
fallback it actually is, with its four call sites named. DC's unused
`APPRAISED_VALUE_CURRENT_TOTAL` (`:434`) remains open.
e1006df separately fixed the frontend's hardcoded county list, which the
reconciliation flagged in spirit (item 15) but not as a code finding.

## Ops audit (2026-08-12)

A separate read-only audit of *running production*, recorded in
`docs/audits/2026-08-ops-audit/`. Its findings are not second-audit findings;
they are tracked here because two of them change rows above, and because this
file is where the fix commits get cited.

O8 did not come from that audit. It came from a 2026-08-12 investigation of
reported Landsat 502s (`docs/audits/2026-08-titiler-cache/`) and is tracked in
this table because it is the third distinct cause of the same symptom O1 and
G4 describe, and telling the three apart is now the open question.

| # | Status | Where it stands |
|---|---|---|
| O1 Unsigned-href fallback | Resolved (c645208), **act two** (3b7b10e) | **New finding.** A signing failure fell back to the unsigned href at five call sites. Planetary Computer blob storage is private, so that href can only be rejected with a 409 — the audit tied 37 Titiler 500s across 10 snapshots to it, each preceded seconds earlier by a band-signing failure on the same snapshot id. The first audit read this fallback as graceful degradation; it is not degradation, it is a guaranteed user-visible failure manufactured out of a retryable one. Both tile paths now 502 with a curated message; the listing omits what it cannot sign; warmup and the preview renderer skip rather than render. `imagery.py` (API) and `preview_renderer.py:100-106`. No unsigned-fallback site remained in `stac.py` — every signing call there already goes through `sign_pc_url`, which carries the a536d07 limiter and retries. **Act two, 2026-08-12 — the fix's first contact with production.** Converting the fallback into a 502 was right, and it exposed that the thing being retried was tuned for the wrong caller. a536d07's retry honours `Retry-After`, which PC sets around 60s; the tile path's end-to-end budget is ~30s (frontend `AbortSignal` plus the proxy timeout). A Landsat scrub burst at 02:5x–03:00Z produced 23 backoffs — one captured at `attempt: 2, wait_s: 54.0` — and a 502 storm while Titiler itself stayed healthy: every rate-limited tile was being killed by its own client mid-sleep, so the curated message never reached anyone. 3b7b10e splits the policy by context (`SIGN_WAIT_BATCH` 60s for the worker, `SIGN_WAIT_REQUEST` 2s for the four request-path sites) and, structurally, moves blob signing onto PC's container-scoped tokens so the 429s largely stop happening. Two acts, not resolved-then-regressed: the first fix made the failure honest, and an honest failure is what made the latency mismatch legible. |
| O2 Stranded rows | Resolved (2afdfb5) | **New finding.** Eleven task rows sat non-terminal forever: three `processing` under failed "Task timed out" requests, eight `queued` under complete April requests. An OOM kill is a SIGKILL, so the soft-limit handler never runs. A `worker_ready` janitor now fails both shapes past the 45-minute threshold. Note the shape: the parent *requests* were already terminal, so a sweep of in-flight requests alone would have caught none of them. *Later (2026-12-12): the janitor runs only at worker boot, so stranded rows count against admission until then. See NV-13.* *Later (2026-12-24): stranded requests no longer count against admission (`6aebcde`, committed, not deployed). The janitor itself is unchanged and still runs only at worker boot. See NV-13, DS-1 and DS-2.* *Later (2026-12-24, DS-1): on branch `ds-1-stale-holder` (`b39ca74`, not deployed) a stale takeover fails its own task rows. *(On main the same day; still not deployed.)* That closes one of the two ways a task row was left open under a failed request. The soft-limit handler is the other and is unchanged.* |
| O3 Worker OOM | Resolved (01cfdd6) | **New finding.** A live OOM kill inside a 20-minute log sample, on a 512 MB machine. `fly.worker.toml` now asks for 1 GB. Whether `WorkerLostError` should fail the request promptly is untouched; O2's janitor bounds the damage either way. |
| O4 Deployed-SHA visibility | Resolved (ba62922) | **New finding, and the process gap behind HIGH-1.** Nothing recorded what was deployed, so the audit had to infer the running release from image build dates — which is how it discovered that a536d07 was committed but never pushed. `GET /api/v1/health` now reports the image's git SHA and build time. |
| O5 Damaged parcels | **Resolved 2026-08-12** | Both are now at the full 43-year CONUS span, healed by a `requeue_parcels.py` run at **03:32:22Z** — six minutes *before* the geometry sweep, which added zero rows to either and therefore deserves no credit for it. `7397388e` (`3890 W 44th`) took 40 new Landsat rows across 23:00Z and 03:00Z; `e0cb3db9` (`141 rainbow drive brick`) took 27 at 01:00Z and 16 at 03:00Z. The prescribed ordering held: the throttle was deployed first, and neither re-run re-rolled the dice. Verified by DB, `HEAL-SCORECARD.md`. Original finding follows. `7397388e` (Denver, 20 Landsat years) and `e0cb3db9` (Ocean NJ, 8) were damaged. `scripts/requeue_parcels.py` (d1fadd4) takes ids and re-runs them; it has deliberately **not** been run. Heal only after the throttle is deployed, or the re-run rolls the same dice. The ops audit's Appendix A lists three more candidates (a census-gapped parcel, a vintage-break residue, a zero-topo parcel). |
| O7 Second worker machine "stopped since Aug 4" | **Struck — no action** | The ops audit's Appendix flagged `e7845415f57728` as possibly-unintentional half capacity. It is Fly's standby machine: the hardware-failover twin Fly provisions alongside the primary and keeps stopped until it is needed. Nothing was left behind on Aug 4 and there is nothing to start. The MEDIUM-1 sizing conclusion is unaffected — that was about the live machine's 512 MB, fixed in 01cfdd6. |
| O8 Titiler item cache pins expired SAS tokens | **Resolved (`cf0df2b`, 2026-08-12) — deployed 2026-08-12T19:53Z, prediction scored** | **New finding, and the third distinct cause of a Landsat 502.** Not O1's unsigned-href fallback and not its act-two latency mismatch: here the API signs correctly, all three bands `HEAD` 200, and Titiler still 500s — because rio-tiler caches the fetched STAC item in a module-level `LRUCache(maxsize=512)` with **no TTL** (`rio_tiler/io/stac.py:100-102`, read from the pinned 8.0.5 inside `titiler:1.2.1`), keyed on the item URL. Landsat is the only source whose Titiler URL omits the token — its bands are three separate COGs, so the proxy points Titiler at the constant `/imagery/{id}/stac` indirection — so the cached item pinned a token that outlived its 45-minute expiry until eviction or restart. At 04:17Z production served one expired 4h17m earlier; `?cb=1` on the same URL returned 200 instantly. 24 of 258 Landsat years failing across the six featured parcels. Fix versions the callback URL by the token's expiry, at both the tile proxy and warmup. **Two premise corrections this produced:** (1) `RIO_TILER_CACHE_TTL` does not exist — a first-pass draft added it to `fly.titiler.toml`; `grep -rn RIO_TILER_CACHE` across the running image returns 0, and rio-tiler 8.0.5 has no `CacheSettings`. It was removed before commit rather than shipped as a config line nothing reads. (2) The "4-hour entry shouldn't be possible" flag dissolves — an LRU has no expiry, which also explains why production self-cleared (RiNo 16/43 → 0/43 by 15:5xZ) through cache churn rather than repair. Full report and post-deploy prediction: `../2026-08-titiler-cache/FINDINGS.md`. **Scored 2026-08-12 (`../2026-08-titiler-cache/BOUNDARY-BASELINE.md`):** deployed 19:53Z; §5 items 1 and 2 **confirmed**, item 3 recorded as not independently testable (it is a counterfactual about code no longer running). Two 258-snapshot sweeps 49.2 min apart returned 258/258 200 OK each, the second after sweep A's entries had outlived the token they would have pinned; 432 herd requests straddling a live rotation returned 0 non-200; 0 Titiler 500s and 0 expiry-fallback warnings in the logs. **Correction the scoring produced:** the rotation boundary is the Redis key TTL (`_SAS_CACHE_TTL` = 1200 s), not the 45-minute token lifetime — keys rotate ~25 min *before* the token they name expires, so the fix is more conservative than §4 claimed and rotations are 2.25× more frequent than §5 assumed. Rotation cost is a one-wave latency spike (4.2× median, decayed within ~60 s), not errors. |
| O6 Sentinel-2 unassessed | **Assessed 2026-08-25** | The audit declined to apply a flat "healthy ≈ 30 quarters" threshold: observed counts run 13–35 in a smooth continuum with no bimodality, and cloud-cover filtering makes the expected count location-dependent. Sentinel-2 damage is unassessed, not cleared. Doing it properly needs a per-parcel expectation — available scenes versus selected. **Answered by G8 and measured by the completion sweep** (`../2026-08-s2-year/HEAL-SCORECARD-2.md` §3). Year grouping makes the expectation flat and location-independent — `current_year − 2014` = 12 — so the deficit is `12 − actual` per parcel. Fleet-wide after the 2026-08-25 sweeps: **175 of 184 parcels at exactly 12, nine at 11, none above 12, none holding a duplicate calendar year. The fleet is 9 rows short**, all of them the year 2015 on nine northern-tier parcels that held no 2015 row before the sweep either, with zero STAC failures in the capture to explain the absence. **Those 9 rows are not damage — corrected 2026-08-25 (`../2026-08-s2-year/LOGGING-FIX.md` §4).** The scorecard recorded the S2A-ramp reading as the leading explanation and explicitly unverified; the archive query it named has now been run — production's own bbox, year range and 20-item cap against PC, once with the cloud filter removed and once with it — and **nine of nine classify as cloud-filtered: zero `pipeline-missed`, zero `absent`.** Every one of the nine has 2015 coverage (2–9 scenes, earliest 2015-08-10) and not one scene is below the 40 % threshold; the fleet-wide minimum is 42.7 %, shared by the four Portland parcels on the 2015-10-04 acquisition. The ramp is real but shows up as *how few and how late* the 2015 scenes are, not as absence. No pool reached the 20-item cap, so G8's ordering question does not arise for 2015. **The shortfall is a correct answer to a cloudy year, and no heal exists that would fix it.** The smooth 13–35 continuum the audit saw was the quarter-grouping artefact, not location-dependent cloud filtering. **What remains unassessed is not the count but the *choice*:** the 20-item cap (G8, unfixed) confines 70.3 % of surviving rows to Q4 and 1.8 % to Q1, so each parcel has the right number of cards and a seasonally skewed selection of which scene fills each one. |
| O9 CI path filter diffed against the parent commit, not deployed prod | **Resolved (commit pending push, 2026-08-26)** | **New finding, discovered outside any formal audit.** `.github/workflows/deploy.yml`'s `changes` job diffed each push against its own parent commit, so it answered "did this push touch the backend" rather than "does prod match main." A 2026-08-26 GitHub Actions queue outage collapsed several pushes; when runs did execute, docs-only head commits reported no backend changes while `e6afa9b` (census fix), `794af9f` (pytest-socket guard) and others sat undeployed underneath — prod was on `4330833` with no CI test run covering anything after it. Fixed by diffing against the SHA `GET /api/v1/health` reports as deployed (**O4 is what made this possible** — before O4 there was no machine-readable record of what was actually running), fetched from `https://log0s-plotline-api.fly.dev/api/v1/health`, falling back to the parent commit (with a visible `::warning::`) if health is unreachable, the SHA is empty, or it isn't an ancestor of HEAD, and falling back further to "everything changed" (never to "no changes") if even that fails. The job now logs its base SHA, head SHA, and changed-path list in the step summary so a future queue incident is diagnosable from the run itself. *Later (2026-12-25): the base is no longer the API's health SHA, and the parent-commit fallback is gone (Z7, `de8dab8`; committed, not pushed). The base is the head of the previous run if it was a green push. A missed run is still covered: the base is that run's head, not this push's parent. The step summary is kept.* |

## Geometry defect family (2026-08-12)

Measured in `../2026-08-geometry-audit/`, a read-only pass over every
PC-backed `imagery_snapshots` row: refetch the STAC item, parse
`item["geometry"]` with shapely, and compare a real point-in-footprint test
against the bbox test the pipeline actually ran.

**The finding.** 33 of 2,880 assessable rows — 1.2%, 29 Landsat and 4
Sentinel-2 — serve a granule whose footprint excludes the parcel. The
aggregate understates it: on the six featured pages, which are the public
demo surface, **four are affected and 15 timeline cards are wrong**, RiNo's
1987 and 1988 cards among them — the two oldest, the ones carrying the "how
it has changed" narrative.

**The root cause is a single absence.** Nothing in the pipeline read
`item["geometry"]` at all. A STAC bbox is the envelope of the geometry, so
for a rotated WRS-2 parallelogram it overstates coverage badly. The
agreement matrix makes the asymmetry exact: `bbox=N, geom=Y` is empty across
all 2,880 rows and structurally must be. **The bbox filter could never
reject a covering scene — only admit a non-covering one.** That is what
decides the Ocean NJ question below.

| Fix | Commit |
|---|---|
| Point filter tests `item["geometry"]`, falls back to bbox when absent | 2039e64 |
| Sentinel-2 gains Landsat's validation fallback walk | e7d4c6d |
| NAIP year suppressed when no selected tile contains the point | 14b59af |

**Heal executed 2026-08-12** — full-fleet revalidate sweep, 57 parcels,
03:38:30Z → 03:52:16.9Z, zero task failures. Scored against the prediction
below in `../2026-08-geometry-audit/HEAL-SCORECARD.md`. The geometry half
landed; the NAIP half did not fire at all and needs a second pass — the gate
is prospective-only, so the two known-wrong 350 5th Ave 2023 cards are still
being served.

**Remedies rejected on evidence — do not re-propose these without new
numbers.** Both were plausible and both are refuted in the report's §6:

- **`bbox` → `intersects` in the STAC query.** The premise was that the
  20-item cap truncates the covering tile before we see it. It does not
  happen: in **33 of 33** failures the covering item was already in the
  returned pool, typically 13–19 of 20. The one truncation-shaped case (NAIP
  2023 over Midtown) turned out to be genuine data absence. Directionally
  correct as cleanup; it is not remediation, and bundling it with the
  geometry fix would change result sets and muddy attribution of the
  deletion wave.
- **Coverage-aware ranking.** Its premise is scarcity — that we must choose
  between covering candidates on coverage quality. Scarcity never existed:
  13–19 covering candidates per pool, and the cloud-cover cost of choosing
  correctly is under 1 percentage point, occasionally negative (Rodanthe
  2015 improves 25.0% → 1.0%). Revisit only if post-fix spot checks show
  covering-but-marginal picks.

**NAIP is a different defect in the same family, and a recurrence pattern.**
NAIP had zero bbox-vs-geometry failures — its near-axis-aligned quads make
the two nearly identical. What it had instead: the viewport path optimises
coverage *area* and never tests point containment, so a year with no
covering tile is served as the nearest neighbours. Both 350 5th Ave parcels
served a 2023 mosaic that is entirely New Jersey imagery for a Midtown
Manhattan address. That path is the *first* audit's praised "sophisticated
path" — the second time a praised path has been found harbouring its own
version of the failure it was praised for handling. The unsigned-href
fallback (O1) was the first.

**Predicted heal impact, written before the heal runs.** 33 fix-attributable
deletions on the local dataset, each a one-for-one replacement in the same
year/quarter group — the wrong granule deleted, the covering one inserted.
**No timeline should lose a card to the geometry fix.** Separately, the NAIP
gate removes exactly one card: 2023 from each of the two 350 5th Ave
parcels, where PC has no covering tile. Hudson Yards keeps its 2023 card —
`nj_m_4007416_se` contains the point, which is the mosaic design working;
the brief that commissioned this batch expected it to lose one, and that is
wrong. Total churn will exceed 33 for reasons unrelated to the fix (PC's
catalogue has moved since these rows were written), so 33 is the
fix-attributable floor. The worker logs after the heal confirm or falsify
this paragraph.

**Observed, 2026-08-12 — heal executed, sweep 03:38:30Z → 03:52:16.9Z, 57
parcels, 0 failures.** Full scoring in
`../2026-08-geometry-audit/HEAL-SCORECARD.md`; deduped capture at
`/tmp/sweep-capture.log` (≈half the sweep window has no log coverage, so
volume numbers are DB-derived). 119 Landsat rows and 55 Sentinel-2 rows
written; Landsat is **exactly conserved** — 2,451 rows = 57 × 43, every
parcel at 43, zero duplicate year groups — so the one-for-one claim and
"no timeline loses a card" both hold, and Landsat deletions are exactly 119.
Of those, 15 are capture-year 2026 recency and 104 are selection-changing.
On the featured parcels **13 of the 15 named cards were replaced at exactly
the named years**, the only extra year anywhere is 2026, and both parcels
the audit called clean came back clean (Navy Yard: untouched). **Verdict:
confirmed-with-noted-deviation on the geometry half, falsified on the NAIP
half.** Two deviations: Rodanthe's sentinel2 2015 Q3 was not healed (its
covering sibling is in a different quarter group, so the quarter-scoped
selector never had to choose), and the count "33" was measured on the
41-parcel *local* database — none of Appendix A's parcel ids exist in
production, which has 57 parcels and different UUIDs; deduplicated by
address the prod-side target was 22, not 33. **The NAIP prediction is
falsified: zero NAIP rows were created or deleted and both 350 5th Ave
cards survive** — 14b59af drops the uncovered year from the selection, and
`reconcile_source_snapshots` never deletes an *absent* group, so the gate is
prospective-only and cannot clear rows that already exist. Hudson Yards
keeping 2023 is confirmed (its row carries a 3-tile mosaic). The original
pre-revision prediction additionally missed **fallback-upgrade churn** —
parcels whose prior run predated the throttle re-selecting primaries over
stored fallbacks, the mechanism Ocean's `deleted:8` exposed; here it shows
up as 40 of the 55 Sentinel-2 additions landing on just seven parcels.

**Ocean NJ (`e0cb3db9`) — the geometry defect did not cause its gaps.**
Structural, not observational: the bbox filter cannot delete a year, so the
missing years are the signing incident, as O5 has it. Its *surviving* years
are unassessed and it has exactly the coastal, boundary-adjacent profile
that failed at Rodanthe and Hudson Yards. Heal it after the fix is
deployed — `scripts/requeue_parcels.py`'s `--require-sha` gate exists to
make that ordering mechanical rather than remembered.

**Open items the 2026-08-12 sweep surfaced.** G1–G6 were flagged and not
investigated, each evidenced in `../2026-08-geometry-audit/HEAL-SCORECARD.md`
§4. **G5 has since been investigated and fixed** — its row carries the cause
and the commit, and it is the reason G4's attribution is now in question. G7
was found while fixing G5 and is evidenced in
`../2026-08-titiler-cache/FINDINGS.md` §4.2, not in the scorecard. **G8 was not
surfaced by that sweep either** — it is the 2026-08-25 change to the
Sentinel-2 grouping key, filed here because it is the common root of G2, G3
and O6, and because this is where the fix commits get cited.

**The 2026-08-25 S2-year sweep was invoked by a Claude session, not by Ryan**, under a one-time written exception in that session's prompt, so log capture could start before the sweep rather than mid-way through — the §0 problem the geometry scorecard records. It passed a four-line gate first: worker image `GH_SHA=bc1125cd…818f1` and `/api/v1/health` `sha` matching it, zero `queued`/`processing` timeline requests, a DB before-state captured to diff against, and a continuous log stream started 61 s ahead. The only production write was the one `revalidate_landsat.py` invocation; everything else was `SELECT`s and log reads.

**The completion sweep of the same day was invoked the same way, under the same written exception**, and finished the 154 parcels the first run never reached (`../2026-08-s2-year/HEAL-SCORECARD-2.md`). It passed a **five**-line gate: worker image `GH_SHA=37f7931…070a38` on both machines and `/api/v1/health` reporting the same SHA (built `21:38:31Z`), zero `queued`/`processing` timeline requests, a `--dry-run` returning exactly 154 parcels with all six featured present and zero overlap with the 30 already swept, a DB before-state captured to diff against, and a continuous log stream started 26 s ahead. `--since 2026-08-25T19:09:45Z` was used rather than `--skip-swept-since` because the SHA that ran the first sweep is no longer deployed — the case that flag was added for. The only production write was again the one `revalidate_landsat.py` invocation. **Neither run captured the script's exit code**, which is a method gap recorded in that scorecard's §11.2.

| # | Item |
|---|---|
| G1 | **Resolved on `e513188c`, 2026-08-27 — `../2026-08-m3/HEAL-1-e513188c.md`.** `requeue_parcels.py e513188c-… --require-sha 5f3aa7d --sources naip` (deployed SHA `5f3aa7d`) re-suppressed 2023 on the same two tile ids and `reconcile_source_snapshots` deleted exactly that one row on item-id authority; the other 8 NAIP rows and every other source's snapshots are byte-identical before/after, zero admission wait, request `complete`. The parcel's live timeline no longer serves the wrong-place 2023 card. **Premise correction, checked live 2026-08-27: production holds exactly one `350 5th Ave` parcel — `e513188c`, now healed.** `SELECT id, address FROM parcels WHERE address ILIKE '%350 5th%'` returns one row. The frozen record's "two 350 5th Ave parcels" (this row's own text below, and `../2026-08-geometry-audit/FINDINGS.md`'s `81b2d663`/`d2a82e6b`) describes the **local** geometry-audit dataset that heal was run against, not production — neither prefix exists in the production `parcels` table. This row's own blast-radius measurement names `1754635c` (Chattanooga, TN) and `8d9ee137` (a different address) as the fleet's other `suppressed` rows; neither is a 350 5th Ave parcel and neither has a served row to delete (both `False` on the served-snapshot check, per the measurement below). **There is no second production target of this shape — G1 has no further pending heal.** Original row follows, describing the gate as it stood before this heal. **The gate can now clear a wrong card it already wrote — fix landed `a6c7800`, 2026-08-26; committed, not deployed, and `e513188c`'s 2023 card is still served as of 18:07Z that day.** `reconcile_source_snapshots` takes the group keys **this run** recorded `suppressed` together with the item ids the suppression positively named, and deletes a served row in one of those groups whose item id is named — even though the group is absent from the selection, which is what rule 3 otherwise protects. Three conditions keep it narrow, and all three are in the docstring where someone would go to widen it: **this run's outcomes, not a ledger query** (a suppression corrected since must not license a delete years later); **item ids, not periods** (a different item that happens to fall in the same year was never judged and is left alone); and **`suppressed` only** — `naip absent/no_scenes` alone is 1,848 latest ledger rows fleet-wide, so a rule that deleted on absence would delete on the largest population in the ledger, and `failed` knows strictly less than `absent`. `suppressed/no_cog_url` is carried alongside `naip_no_point_coverage`, which the design investigation §4.3 asked to be decided separately: the item-id condition is exactly what makes it safe, and zero production rows have ever carried that reason. Topo's suppressions are **not** carried — `topo_no_source_id` fires precisely because the product has no id to match on. **Blast radius, re-measured 2026-08-26 18:18Z:** nine `suppressed` rows are latest fleet-wide and a served-snapshot check is `True` for exactly one of them (`e513188c`/2023); the other eight (`1754635c` ×5, `8d9ee137` ×3) are `False`, so a full sweep under this rule should delete **one row, total**, and deleting more would mean the item-id condition is not working. The pending heal and its falsifiers are `../2026-08-m3/PREDICTION.md` P1; the delete-the-fix pair is `test_reconcile_deletes_a_group_this_run_suppressed` and its inverse `test_reconcile_does_not_delete_on_an_absent_outcome`, which matters more. `scripts/remove_uncovered_snapshots.py` is not superseded — it is the hand-verified, network-proving deletion tool for a row no run will re-suppress; this closes the case where a re-run *does*. Original row follows. **NAIP suppression is prospective-only. Tool committed (`56a82ec`, 2026-08-12); production execution pending, so both production cards are still wrong as of that date.** 14b59af removes an uncovered year from the selection; `reconcile_source_snapshots` deliberately never deletes an *absent* group, because absence usually means a failed search. The two rules compose into a hole: the gate cannot clear a wrong card that already exists, which is every parcel the audit identified. Both 350 5th Ave 2023 cards still serve `nj_m_4007309_sw`. **Condemnation re-verified against live PC STAC 2026-08-12** (read-only, production search parameters): the 2023 NAIP search over both parcels' bbox returns exactly 3 items — `nj_m_4007424_ne_18_030_20230820_20231019`, `nj_m_4007416_se_18_030_20230820_20231019`, `nj_m_4007309_sw_18_030_20230820_20231019` — all New Jersey quads, **none containing the point**, unchanged from the audit's 2026-08-11 check. Still a data gap, so the remedy is deletion, not re-selection. **Remedy: `scripts/remove_uncovered_snapshots.py`**, the system's first intentional deletion outside reconciliation. Named `--parcel-id`/`--source`/`--year` triples only — no pattern matching, no all-parcels mode, no source-wide mode; dry-run by default, and in that mode it makes no network calls at all; `--execute` refuses unless every tile of each target row's mosaic is fetched from PC and shown to exclude the parcel point, and refuses on unverifiable evidence (an unmappable tile URL, an item PC won't serve) rather than deleting on partial proof. Deletions run in one transaction, each logged with parcel, source, year, stac_item_id and the reason string. Tests: `backend/tests/test_remove_uncovered_snapshots.py` (13). The guard is load-bearing, not decorative: pointed at Hudson Yards — whose 2023 row carries the *same* primary item — it refuses, because that parcel's point falls inside both `nj_m_4007309_sw` and `nj_m_4007416_se`. **Deletion is permanent rather than a dice re-roll**, traced and replayed against live PC: the gate at `timeline.py:292` → `stac.py:627` (→ `stac.py:574`) drops 2023 from the NAIP selection (`[…2021, 2022, 2023]` → `[…2021, 2022]`), so the `groups` set `reconcile_source_snapshots` builds (`imagery.py:626-628`) carries no 2023 bucket and its stale test (`imagery.py:646`) can never mark a 2023 row — no delete cascade, no re-insert. **Run against the local database only** (2 rows deleted, NAIP 300 → 298, Hudson Yards' 2023 row intact); the production execution is Ryan's, post-push. The prediction for that run is written in `../2026-08-geometry-audit/HEAL-SCORECARD.md` (addendum, 2026-08-12) *before* it happens: exactly one row per named parcel, both timelines losing exactly the 2023 card, Hudson Yards and every other NAIP row untouched, and no `naip` 2023 group re-created by a subsequent re-run. |
| G2 | **Rodanthe sentinel2 2015 Q3 unhealed. Expected resolved by the S2-year sweep; unscored.** Still the 25.04 % non-covering granule from Appendix A. Its 1.01 % covering sibling sits in Q4, a different quarter group, so the quarter-scoped selector never had to choose. 1 of the 15 featured cards remains wrong. **The grouping key that caused it is gone as of G8 (`6489018`)** — under year grouping both granules sit in one 2015 group, the 1.01 % sibling wins on cloud, and reconciliation deletes the 25.04 % row. Prediction P5 in `../2026-08-s2-year/PREDICTION.md` states the expected end state (exactly one 2015 row, dated 2015-10-21) and what would falsify it. Not scored: the fix is committed, not deployed, and no sweep has run as of 2026-08-25. **Scored 2026-08-25 (`../2026-08-s2-year/HEAL-SCORECARD.md` §6): unscored, unchanged.** The S2-year sweep ran that day against the deployed fix but reached only 30 of 184 parcels — it aborted on an uncaught `AdmissionRefused: queue_full` at parcel 31 — and Rodanthe was not among them. Its 34 S2 rows are byte-identical before and after: 2015 still holds both the 25.04 % granule (2015-07-26) and its 1.01 % sibling (2015-10-21), and 2017 still holds four rows. The featured card is still wrong. P5's Rodanthe half is neither confirmed nor falsified; it needs a sweep that reaches this parcel. **Resolved — scored 2026-08-25 (`../2026-08-s2-year/HEAL-SCORECARD-2.md` §6): P5 confirmed exactly.** The completion sweep reached Rodanthe. Its 34 S2 rows collapsed to **12**. 2015 now holds exactly one row — `S2A_MSIL2A_20151021T155022_R011_T18SVE_20210412T184030`, 2015-10-21 at 1.007 % — and the 25.04 % 2015-07-26 granule is deleted, which is the item id and date P5 named. 2017's four rows (02-12, 05-03, 09-20, 12-14) collapsed to one, 2017-02-12 at 0.038 %, the lowest-cloud member. **The featured card is now right**, and Rodanthe carries no duplicate calendar year. |
| G3 | **One duplicate S2 quarter group. Expected resolved by the S2-year sweep; unscored.** Green Valley Ranch holds two 2026-Q1 rows, created 2026-06-12 and -06-17 — *before* this sweep and not caused by it. 2026-Q1 was not in the run's selection, so the absent-group rule left it alone; re-running cannot clear it. **G8 (`6489018`) does not change the absent-group rule — it makes the group reachable.** 2026 is now one group holding all four of GVR's 2026 rows (03-08, 03-26, 06-29, 07-11), so the run selects it and reconciliation collapses it to one. Prediction P5 in `../2026-08-s2-year/PREDICTION.md` calls the pick as 2026-08-20 (0.00 % cloud, an insert) and predicts fleet-wide zero parcels holding two S2 rows in one calendar year. Not scored: committed, not deployed, no sweep run as of 2026-08-25. **Scored 2026-08-25 (`../2026-08-s2-year/HEAL-SCORECARD.md` §7): unscored, unchanged.** Green Valley Ranch was not among the 30 parcels the sweep reached (see G2). Its 22 S2 rows are unchanged and 2026 still holds four (03-08, 03-26, 06-29, 07-11). P5 named 2026-08-20 at 0.00 % as the pick; a *different* swept parcel in the same Denver tile (`d42a8170`) did take `S2C_MSIL2A_20260820T173901_R098_T13TDE…` at 0.0084 %, which corroborates the replay and nothing more. Untested here. **Resolved — scored 2026-08-25 (`../2026-08-s2-year/HEAL-SCORECARD-2.md` §7): P5 confirmed exactly.** The completion sweep reached Green Valley Ranch. Its 22 S2 rows collapsed to **12**, and 2026's four rows (03-08, 03-26, 06-29, 07-11) collapsed to **one**: `S2C_MSIL2A_20260820T173901_R098_T13TEE_20260820T223509`, **2026-08-20 at 0.0002 %** — the exact date P5 called, at the cloud it called, and an insert as it called. The prior-corroboration note above is now a direct confirmation. Fleet-wide, **zero** parcels hold two S2 rows in one calendar year. |
| G4 | **Signing storm on the request path during the sweep.** 41 × `SAS rate-limited; backoff exceeds wait budget, giving up`, 17 × `Band signing failed after retries`, 115 Titiler 500s across 5 snapshots. This is O1's act-two mismatch running the other way: the batch path exhausts PC's limit while the request path's 2 s `SIGN_WAIT_REQUEST` gives up at once. A user browsing during a sweep gets 500s. **Attribution now in question:** G5's mechanism produces an identical 500 with no signing failure preceding it, so an unknown share of the 115 is cache-pinned tokens rather than rate limiting. The two are separable in the logs — a G5 500 carries an `se` earlier than its own request time and has no `Band signing failed` line seconds before it on the same snapshot id. Testable post-deploy: whatever survives `cf0df2b` is genuinely G4. **Still untested as of 2026-08-12T20:49Z.** The post-deploy observation (`../2026-08-titiler-cache/BOUNDARY-BASELINE.md`) saw 0 Titiler 500s and 0 backoff-exhaustion lines, but no heal sweep was running during it — G4's premise is a batch path exhausting PC's limit *concurrently with* browsing, and that condition never obtained. The clean reading bears on G5/O8 only; G4's share of the 115 remains unmeasured and needs a browse observed during an actual sweep. *Later (2026-12-12): the log line is now "SAS signing failed".* |
| G5 | **Resolved (`cf0df2b`, 2026-08-12 — deployed 19:53Z, scored clean; see O8 and `../2026-08-titiler-cache/BOUNDARY-BASELINE.md`).** **Cause identified: Titiler's rio-tiler item LRU pinning a SAS token under the constant `/imagery/{id}/stac` URL.** `rio_tiler/io/stac.py:100-102` caches fetched items in a module-level `LRUCache(maxsize=512)` with **no TTL**, keyed on the URL — and Landsat's callback URL was constant per snapshot forever, so the token frozen in the item's band hrefs outlived its 45-minute expiry until eviction or restart. Two independent captures of the shape: `se=2026-08-12T00:00:52Z` at 03:34 (`../2026-08-geometry-audit/HEAL-SCORECARD.md` §4.5) and `se=2026-08-12T00:00:38Z` at 04:17 (`../2026-08-titiler-cache/FINDINGS.md`). **Correction to the original row and to the framing that these were one token:** they are two tokens minted 14 s apart, both expiring ~00:00:4xZ — which is what per-URL caching of per-snapshot items predicts and a single shared token does not. Fix versions the callback URL by the token's expiry. Full report: `../2026-08-titiler-cache/FINDINGS.md`. |
| G7 | **Resolved (`2168124`, 2026-08-12 — deployed in `b2019e4` at 2026-08-12T21:13Z and verified running at a live boundary; see the post-fix scoring at the end of this row).** **No single-flight on a cold container token.** `_container_token` (`stac.py:422-467`; this row cited `337-367` from the moment it was written, which was never that function — a stale pointer predating this batch, corrected here) has no in-flight coalescing, so concurrent misses each mint their own token. Measured: 120 band signings on a **warm** token cost 0 PC round-trips; on a **cold** token, 120. A live attempt at the same measurement drew an immediate 429 from `/api/sas/v1/token/landsateuwest/landsat-c2`. Predates `cf0df2b` and is a property of `_container_token`, not of the URL versioning — but the versioning sharpens the simultaneity, since every Landsat key now rotates on the same token boundary. Bounded, not unbounded: `PC_SIGNING_CONCURRENCY` (4) caps in-flight calls and a536d07 retries 429s. Unfixed by choice — bundling a concurrency change into a cache-key fix would make both harder to score. **Observability added (this commit, 2026-08-12):** every mint now logs `SAS container token minted container=<c> se=<ts> ms=<n>` at INFO from `app.services.stac` — one line per PC token call, so concurrent duplicate mints each appear. Counting those lines at a token boundary is the before/after any single-flight fix will be scored against. **Baseline captured 2026-08-12 (`../2026-08-titiler-cache/BOUNDARY-BASELINE.md`):** `BASELINE: 6 minted + 0 exhausted at boundary 2026-08-12T20:17:06Z; worker mints: none; ms range: 670–830`. 18 Landsat keys rotating together produced 6 concurrent mints from one API machine, all returning the identical `se` — the no-single-flight fan-out, confirmed in production rather than in a local harness. **Three refinements to this row's framing:** (1) the boundary is the 20-minute Redis TTL, not the 45-minute token lifetime, so rotations are 2.25× more frequent than the row assumed; (2) the fan-out is per concurrent *band signing*, not per request — one `/stac` callback signing three bands produced 3 mints at 19:56:48–49Z, so a single request is already concurrent with itself; (3) Landsat is not the largest herd — the same cold window produced 13 mints on `sentinel2-l2` and 8 on `naip`, so G7's scope is `_container_token`, not the Landsat path that surfaced it. The 6 is a floor: it was measured at concurrency 6 from one client, and the bound is mint latency (~0.8 s) × arrival rate. Nothing rate-limited at this load (`K` = 0). **The fix (`2168124`, 2026-08-12).** One in-flight `asyncio.Task` per (event loop, container); followers await it shielded so a caller that gives up cannot cancel the mint the others need. Sited inside `_container_token`, below the per-request band gather, because refinement (2) above means a single request is already concurrent with itself — coalescing above the gather would not have caught the 19:56 shape. Per-container, so it covers `sentinel2-l2` and `naip` as well as `landsat-c2`. The `30caec4` log line is unchanged in format and emission point and now fires once per cold miss, which is what makes it the before/after instrument. **Accepted bound: one mint per process per container per boundary, not one globally.** Two API machines can still mint two. A Redis `SET NX` lock would close that at the cost of a poll loop and a Redis-down failure mode on the cold path, to remove a second mint that measured harmless — 13 concurrent mints on `sentinel2-l2` and 8 on `naip` in one cold window drew 0 429s and 0 errors (`K` = 0). The assumption this rests on — that PC's token endpoint tolerates a low-tens-per-boundary mint rate — is recorded as a comment in `_container_token` at the site where anyone would add the lock. It should be revisited if machine count grows well past 2 or if boundary 429s appear. **Refresh-ahead: rejected, not deferred.** See the FINDINGS addendum for the evidence that would reopen it. **Related, separate commit (`e8c857c`, 2026-08-12, deployed in `b2019e4` the same date):** the container-token cache TTL now derives from the token's own `se` less a 300 s margin instead of the fixed `_SAS_CACHE_TTL` (1200 s). Refinement (1) above identified that constant as the rotation cadence; investigating it found it inherited rather than derived (600 s in `9ea33d9` against a believed ~30 min token life, doubled in `3b7b10e` when 45 min was measured) and found no constraint requiring a 25-minute margin — every URL-issue-to-blob-read path is a single request bounded by a 10–30 s client timeout, and the `/stac` `Cache-Control` is already capped at the token's own remaining life. Rotations now fall ~40 min apart rather than ~20, so the herd arrives 2.25× less often. Consequence carried in the same commit: `_STAC_URL_BUCKET_S` drops 600 → 120, since the wall-clock fallback bucket must stay under the life a cached token is guaranteed to have left, and that guarantee is now 300 s. **Scored post-deploy 2026-08-12 (`../2026-08-titiler-cache/BOUNDARY-BASELINE.md`, addendum):** `POST-FIX: 2 minted (1 per machine) + 0 exhausted at boundary 2026-08-12T22:04:12Z; worker mints: none; ms: 238, 657; cadence 40 min 0 s; spike 4.3× one wave, decayed in 113 s`. Three of the four prediction clauses confirmed outright — ≤1 mint per process per container (18 keys rotating together now cost one mint per machine, against 6 from one machine pre-fix; cold-start `sentinel2-l2` 13 → 1 and `naip` 8 → 1), `K` = 0 with 0 429s and 0 non-200 of 308 client requests, and the cadence at exactly 40 min 0 s between consecutive mints under continuous demand. The fourth is a partial deviation, recorded rather than smoothed: the latency spike matched on magnitude (4.3× against a predicted ~4.2×, one wave) but decayed in 113 s against the predicted ~60 s. Attributed to measurement — this run's waves were ~28 s apart against the baseline's ~21 s, and its item cache was colder — and specifically *not* to the fix, since mint count fell 6 → 2 and mint latency 670–830 ms → 238/657 ms, so a mint-dominated spike would have shrunk and did not. The refresh-ahead reopening condition (`K` > 0 or boundary 429s with both fixes deployed) did not appear, so refresh-ahead stays rejected. Not exercised by this run: the post-fix *boundary* for `sentinel2-l2` and `naip` — both keys died inside the capture but no request arrived to trigger a mint, so their 13 → 1 and 8 → 1 figures are cold-start, not boundary. |
| G6 | **An ArcGIS query hit its row cap** (DC property layer, cap 20, 03:48:33Z). This is the evidence the counties reconciliation's item 13 said it was waiting for; pagination is no longer building against an unconfirmed hypothesis. *Later (2026-12-25): **Resolved with FV-3 (`06d337c`). Committed, not pushed, not deployed.** The cap is 1000, with a price filter and an order. A capped answer is still only logged: NEW-3.* *Later (2026-12-26): deployed with FV-3, `e6ebe59`. The Navy Yard sales query returned its full answer in the requeue: 129 sales stored.* |
| G8 | **Sentinel-2 now groups by calendar year, not quarter (`6489018`, 2026-08-25; committed, not deployed, and no sweep run as of that date). This is a selection-changing edit with a deletion wave behind it — prediction written first, in `../2026-08-s2-year/PREDICTION.md`; full report in `../2026-08-s2-year/REPORT.md`.** The quarter key is the common root of O6, G2 and G3, and the gate that authorised the change found the mechanism behind all three to be something none of those rows names. **The cause of half-empty quarter groups is not cloud filtering.** Measured over 5 parcels × 47 quarters against live PC STAC, read-only, 2026-08-25: of 118 empty quarter groups, **0** were cloud-filtered, **10** were pre-mission (2015 Q1/Q2 on every parcel — S2A's first usable scene over the sample is 2015-07-26), and **108** had scenes that passed the 40 % threshold and that the pipeline could never see. The reason is the interaction of two things already in the record: the year-chunked S2 search caps at 20 items per year (`timeline.py:81`) and `search_stac` sends no `sortby` (`stac.py:132-137`). **PC's observed ordering is strictly newest-first** — 60/60 year-searches came back non-increasing in datetime — so a saturated parcel-year's entire candidate pool runs from late December backwards to a cutoff in Q4 or Q3, and **Q1/Q2 are structurally unreachable whatever the sky did**. Production's Q3/Q4-heavy S2 rows are that signature, and the only years carrying Q1/Q2 rows are the unsaturated ones (2015, partial mission; 2026, partial year). **This refines, and partly corrects, T4/T5's ordering finding:** the STAC spec does promise nothing about unsorted ordering — that stands — but the server's behaviour is not arbitrary, and the difference is load-bearing, because a deterministic newest-first order empties Q1/Q2 *systematically* rather than sparsely. Recorded as measurement, not contract: PC could change it without notice. **What changed:** three S2-only sites — `selection_scope` `"quarter"` → `"year"` (`timeline.py:88`), `select_sentinel_items` buckets `by_year` (`stac.py:930-956`), and `validate_sentinel_selection`'s period lambda becomes `d.year` (`stac.py:1197-1218`). `SELECTION_SCOPES["quarter"]` is **kept and marked unused** (`imagery.py:591-599`); Landsat, NAIP and topo derivations are byte-identical to `17dc9be`, which P4 states as a falsifiable zero-churn claim. Four docstrings/comments that asserted quarter grouping were corrected in the same commit, including `reconcile_source_snapshots`'s scope table (`imagery.py:621-623`) — the contract its whole safety argument rests on. **Tests (471 passing, from 469):** delete-the-fix verified by actually reverting each half — selector+validator reverted gives 3 failures, `selection_scope` reverted *alone* gives 2, which is why `test_every_stac_source_scope_matches_its_selector` exists: it runs every STAC source's selector over two scenes one quarter apart and asserts the scope's bucket function agrees, so a scope/selector disagreement — the one way reconciliation deletes rows the selector never reconsidered — cannot ship green. **What this unlocks for O6:** the expected count becomes `current_year − 2014` (12 in 2026) and the deficit `12 − actual` becomes a per-parcel damage figure. O6 is not resolved by this batch and its row is untouched; it becomes *answerable*, and P6 records the prediction for that measurement before it is run. **Newly recorded, unfixed, and the real next defect: the 20-item cap itself.** It costs a saturated year 75–95 % of its candidate pool and confines survivors to Q3/Q4 — under quarter grouping that emptied half the groups; under year grouping it only biases *which* scene a year holds, which is why this pass does not fix it. The cheapest remedy is one line — send `sortby: eo:cloud_cover` ascending, so the cap keeps the scenes the selector is about to minimise over. Landsat carries the same cap and the same no-`sortby` search (`timeline.py:69`); its grouping is already annual so no group is lost, but its per-year pick is drawn from the same December-backwards window. Unmeasured, out of scope for an S2 pass. **Deployed 2026-08-25T18:57:59Z and swept the same day; scored in `../2026-08-s2-year/HEAL-SCORECARD.md`.** The sweep reached **30 of 184 parcels** and stopped: `revalidate_landsat.py` catches `IntegrityError` around `_create_queued_request` but not `AdmissionRefused`, so the first `queue_full` refusal — inevitable at parcel 31, since `max_inflight_timeline_requests` is 30 — aborted the batch. **Prediction vs observed:** P1 **confirmed exactly** (30/30 parcels at precisely 12 S2 rows, one per calendar year 2015–2026, zero duplicate years, zero parcels below 12); P7 **confirmed** (Q4 share of surviving rows 42.1 % → 70.0 %); P4 **falsified in letter, upheld in substance** — 2 Landsat rows and 31 topo rows moved against a predicted zero, but NAIP churn was exactly zero, Landsat is conserved parcel-by-parcel at 43, both Landsat swaps are one-for-one inside the open year 2026, and all 31 topo rows are first-fetch backfill on four parcels that held **no** topo rows at all, so no closed group outside S2 was touched and the leak reading the prediction was written to catch is not supported; P2, P3, P5 and P6 **unscored** because the population they name was not swept. Measured churn on the 30: **423 S2 rows deleted, 6 added**, all six in the open year 2026 and five of them genuine recency — 777 → 360 rows, which is 30 × 12 with no residual. Log and DB agree to the row (31 reconcile events summing to 425 deletions = 423 S2 + 2 landsat) on a capture with **no gaps**, the stream having started 61 s before the sweep. **The 154 unswept parcels still carry the quarter-grouped shape — every one of them holds at least one duplicate calendar year, including all six featured parcels — so the user-visible half of this change has not shipped.** **Resolved as of `d6b21b3` (2026-08-25; committed, not deployed and not yet swept as of that date): the `AdmissionRefused` gap is G9.** The 154 unswept parcels are still unswept; the completion sweep has its own dated prediction in `../2026-08-s2-year/PREDICTION.md` (addendum A1–A7), calibrated from the 30 — ~1,788 S2 deletions and ~31 additions on those 154, not the ~2,170 a rate-based extrapolation gives, because the swept 30 averaged 25.9 S2 rows against the remaining 154's 23.4. **Observed, full fleet, 2026-08-25 (`../2026-08-s2-year/HEAL-SCORECARD-2.md`):** the completion sweep reached **all 154** remaining parcels and every request completed (154/154 `complete`, 0 `failed`), so the fleet of 184 is now swept under year grouping. **A1 confirmed on both falsifiable clauses** — zero parcels above 12 and **zero parcels holding two rows in one calendar year, fleet-wide** — with 145 of 154 at exactly 12 and nine at 11, all nine missing only 2015 and all nine having held no 2015 row before the sweep either. Fleet total **2,199** S2 rows against A1's 2,208 estimate; the 9-row shortfall is exactly those nine. **A2 confirmed on both bands:** **1,818 deleted** (predicted ~1,788, band 1,700–1,900) and **52 added** (predicted ~31, band 10–80); the identity `3,605 − 1,818 + 52 = 1,839` holds exactly, vindicating the identity over the rate — the brief's rate-based ~2,170 was 19 % high. Of the 52 additions, 42 are open-year re-picks, 9 are first-fetch backfill on `bd70afa6` and **one** is a genuine closed-year selection change (`f54492d9` 2024, taking 0.0078 % over an existing best of 0.0171 %). **A3 confirmed:** all 154 parcels at exactly 43 Landsat rows, **zero closed-year deletions**, all 9 Landsat deletions one-for-one swaps inside 2026 — and 8 of the 9 traded *down* on cloud, 1 equal, none better, which with the first sweep's 2 makes 10 of 11. **A4 confirmed on topo and falsified in letter on NAIP:** all **23** zero-topo parcels gained rows (150 total), zero topo deletions, nothing added to a parcel that already had topo; NAIP was predicted at exactly zero but gained **6** rows — all on `bd70afa6`, the one parcel of the 154 holding zero NAIP, which A4's own inputs table records and its NAIP line then did not account for. Nothing was deleted from NAIP or topo anywhere, so the leak reading P4/A4 were written to catch is again **not** supported. **A3's named unknown resolved:** `bd70afa6` gained on three sources at once — landsat 34→43, sentinel2 5→12, naip 0→6 — so its missing years were transient search failures, not real absences. **A5 falsified on its named population:** `bd70afa6` is *not* below 12, and the nine that are form a northern-tier cluster (38.7–47.5° N; eight PNW/NorCal, one Lake Michigan shore), not the coastal/boundary set P6 named. **A6 confirmed on all six featured parcels** — 16, 16, 22, 23, 34, 23 → **12 each**, no duplicate calendar year on any of them, so **the user-visible half of this change has now shipped**; the first scorecard's "has not shipped to any featured page" is no longer true. **The 20-item cap finding sharpens rather than softens:** fleet-wide Q4 share of surviving S2 rows goes 48.3 % → **70.3 %**, reproducing the 30-parcel sweep's 70.0 % to within 0.3 points on a population five times larger and differently distributed. **70 % of every S2 card Plotline now serves is an October–December scene and 1.8 % is a Q1 scene** — the cap remains unfixed and is still the standing explanation. Log and DB reconcile to the row (163 reconcile events summing to 1,827 deletions = 1,818 S2 + 9 landsat) on a capture with **no gaps**. |
| G9 | **The re-queue script family aborted the whole batch on an admission refusal. Resolved (`d6b21b3`, 2026-08-25; committed, not deployed, and the completion sweep has not run as of that date).** `revalidate_landsat.py`, `requeue_parcels.py` and `requeue_empty_property.py` all caught `IntegrityError` around `_create_queued_request` and nothing else, so the first `AdmissionRefused` propagated out of `main` and abandoned every parcel behind it. With `max_inflight_timeline_requests` at 30 (`app/config.py:92`) and a sweep that enqueues far faster than the worker drains, that refusal is the steady state rather than an exception: the 2026-08-25 S2-year sweep reached **30 of 184 parcels** and died at parcel 31, 13 s in (`../2026-08-s2-year/HEAL-SCORECARD.md` §2, §11.1). **Why 2026-08-12 never hit it: the cap did not exist.** `app/services/admission.py` was introduced by `b606d18` on 2026-08-22 — ten days after the geometry sweep — and the file is absent at `b606d18~1`, so that sweep's 57 parcels enqueued under no admission regime at all. The scripts were written before the callee could refuse; this is not a regression. **The fix:** `wait_for_admission_slot` (`app/services/admission.py:81-140`) polls `inflight_depth` — the same query `ensure_admission` gates on, so the wait and the gate cannot disagree about what full means — and `create_queued_request_waiting` (`app/services/imagery.py:137-173`) wraps `_create_queued_request` in it, keeping the return contract and the `IntegrityError` behaviour. All three scripts gain `--max-wait-minutes` (default 60), name the parcels they never reached, and exit non-zero, so an incomplete sweep cannot read as a complete one from an exit code — which is how the 30/184 truncation went unnoticed until the rows were counted. The kill switch is deliberately never waited out. `revalidate_landsat.py` also gains `--skip-swept-since <sha>` / `--since <ISO>` so a follow-up run completes a fleet instead of re-running it. **Accepted limitation, load-bearing and commented at the site:** nothing in `timeline_requests` records which code a request ran under (no SHA column), so `--skip-swept-since` resolves the SHA against the running `/api/v1/health` and uses that image's **build** time, which precedes rollout by the tail of the CI job; a request created in that gap ran on the old code and would still be skipped, and `--since` exists to be exact. **Tests:** 14 added, 483 passing, delete-the-fix run on both halves. Full report, citations and UNVERIFIED register: `../2026-08-s2-year/ADMISSION-FIX.md`. **First production run, 2026-08-25 (`../2026-08-s2-year/HEAL-SCORECARD-2.md` §2): the fix works, and its instrument does not reach the operator.** Deployed as `37f7931…070a38`, `revalidate_landsat.py --since 2026-08-25T19:09:45Z --max-wait-minutes 60` reached **all 154** parcels, printed `Done — queued 154 timeline request(s), skipped 0.`, and emitted no `unreached:` line and no traceback. `wait_for_admission_slot` was exercised **112 times**: the 112 `Admission refused` warnings and the 112 inter-arrival gaps ≥ 1 s measured from `created_at` agree exactly — one refusal, one wait, every wait opening a slot. Total time waiting **1,994.9 s of a 2,007.2 s enqueue span (99.4 %)**; mean 17.8 s, median 15.5 s, longest **50.7 s**; the 60-minute budget was never approached. **Newly recorded defect, unfixed:** `configure_logging()` is called only from `app/main.py:24` and `app/tasks/celery_app.py:70`, and no script calls it, so a script's root logger has no handler and Python's last-resort handler emits WARNING-and-above only, to stderr, stripped of structured fields. The `Admission refused` warnings arrived as the bare two-word message and **all 112 `Waiting for an admission slot` INFO lines — carrying the `depth`/`cap`/`wait_remaining_s` fields `d6b21b3` added precisely so an operator could watch a wait — were discarded**. Every wait figure above had to be reconstructed from DB timestamps. The fix is instrumented; the instrument is not connected, and the same is true by inspection of `requeue_parcels.py`, `seed.py` and the heal scripts. **Also recorded:** neither sweep captured the script's exit code, so A7's exit-code clause is inferred from the output rather than measured — a method gap in the sessions, not in the script. **Instrument connected (`b05458b`, 2026-08-25; committed, not deployed and no sweep run under it as of that date).** `configure_script_logging()` (`app/logging_config.py:77-99`) is `configure_logging` with a caller-supplied renderer — always console, colours only on a tty, because a script's stdout is an operator's terminal and `app_env == "production"` would otherwise render JSON at a human — and it is now the first statement of `main()` in nine of the ten entry points in `scripts/`. **The defect was never specific to the three scripts `d6b21b3` touched: none of the ten configured logging**, and the two that called `logging.basicConfig(level=INFO, format="%(message)s")` mid-`main()` stripped the structured fields anyway; both lost it. `seed.py` is the one deliberate exception — it imports nothing from `app`, emits no log records, and the import would break its documented repo-root invocation — recorded as a comment at the site with the condition that ends it. **Tests: 2 added, 485 passing, delete-the-fix run** (removing the call from `requeue_parcels.main()` makes the wait line vanish from stdout entirely, not merely lose its fields); the assertion is on **stdout, not `caplog`**, because pytest attaches its own handler to the root logger and a caplog-based test passes with the fix deleted. An inventory test fails on any future script that logs into the void. Report: `../2026-08-s2-year/LOGGING-FIX.md`. **`b05458b`'s instrument was inert under CI's environment (`LOG_LEVEL=WARNING` set by `tests/conftest.py`, mirroring a production-tuned deploy): `configure_script_logging()` read `settings.log_level` same as `configure_logging()`, so the root logger stayed at WARNING and every admission-wait INFO line was dropped again, one layer above the original defect. Fixed in `b537953` (2026-08-25; committed, not deployed): `configure_script_logging()` now forces `level=logging.INFO` unconditionally. Verified under both a normal shell and `env -i`; 488 tests passing, delete-the-fix run both ways. Addendum: `../2026-08-s2-year/LOGGING-FIX.md` §6.** **`b537953` deployed 2026-08-26T00:51:55Z and is still unobserved in production.** Its only planned exercise was the M4 sweep, which stopped at the gate before any parcel was enqueued (`../2026-08-m4-ledger/GATE-STOP.md`), so the `depth`/`cap` fields on the admission-wait line have now been verified under CI and under a local shell, and never once against a real sweep. The exit-code method gap noted above is likewise still open for the same reason. **First production observation, 2026-08-26 (`../2026-08-m4-ledger/HEAL-SCORECARD.md` §2.1): `b537953` works, and both open items above are closed.** Under `3a86dd69…`, `revalidate_landsat.py --max-wait-minutes 90` reached all 184 parcels and the admission-wait line arrived complete with its structured fields — first captured line, verbatim: `2026-08-26T02:16:49.226244Z [info     ] Waiting for an admission slot  [app.services.admission] cap=30 depth=30 poll_seconds=5.0 wait_remaining_s=5389.9`. **`depth` and `cap` appeared: yes.** **135** wait episodes over **460** poll lines, every one reading `depth=30 cap=30`; total wait **2,342.4 s of a 2,379.0 s enqueue span (98.5 %)**, mean 17.4 s, median 15.3 s, longest **30.5 s**, 1-6 polls per episode, and `wait_remaining_s` never fell below ~3,010 of 5,400. Unlike 2026-08-25, none of this was reconstructed from `created_at` — it is parsed from the log lines. **The exit-code method gap is closed too:** the run was invoked with the exit code captured and returned **0**, printing `Done — queued 184 timeline request(s), skipped 0.` with no `unreached:` line. **Newly recorded, unfixed:** the wait lines reach the operator only on the `fly ssh console` channel — `fly logs -a log0s-plotline-api` carried **zero** matches for them across the whole 53-minute window, because the script is not the machine's main process. A sweep whose stdout is not captured at the invocation site leaves no record of its waits anywhere. |

## Topo/NAIP coverage review (2026-08-13)

A review of what the imagery paths can and cannot know about their own
coverage. Not an audit of running production and not a second-audit finding —
tracked here for the same reason the ops and geometry sections are: one of its
items changes the M4 row, and this file is where fix commits get cited.

| # | Item |
|---|---|
| T1 | **Topo survey dates do not exist in any reachable structured source. Negative result — recorded so nobody spends a day hunting for the API parameter.** A topo sheet's *publication* year is not the year its content depicts; a quad published in 1965 can carry a survey a decade older, and photorevision adds a third date. Every date we can obtain is the publication one: the TNM `/products` response carries `publicationDate` and nothing else date-bearing, and the FGDC XML reachable via a product's `vendorMetaUrl` tags its date range `<current>publication date</current>` — i.e. the metadata explicitly declares its own dates to be publication dates. Survey and photorevision dates are printed in the **map collar** — the marginalia of the scanned sheet itself — so recovering them means OCR over the collar, per sheet, with per-series layout variation. That is the whole cost of the feature, and it is why the honest remedy was presentational. **Remedy shipped (`94443cf`, 2026-08-13):** topo cards render "Published 1965" rather than the capture-date format "Jan 1965", and the three surfaces that show a topo date carry a one-sentence caveat (`TOPO_DATE_CAVEAT` in `frontend/src/constants.ts`) saying publication is not survey. No migration and no schema change — `capture_date` still holds Jan 1 of the publication year; the fix is that the UI stops asserting a precision the column never had. **Provenance caveat on this row:** the TNM-and-FGDC negative result is carried over from the coverage review that commissioned this batch and was **not** re-verified against a live TNM response or a live `vendorMetaUrl` fetch in the batch that wrote this row. The remedy does not depend on it; a future reader who wants to reopen the question should re-check those two responses first. |
| T2 | **The 1900 fallback. Resolved (`c82ed51`, 2026-08-13).** `extract_publication_date` was `year = _publication_year(item) or 1900`, so a product whose `publicationDate` would not parse was persisted as `1900-01-01` and rendered as a genuine 1900 sheet — a fabricated date, indistinguishable from a real one, in the column the timeline sorts on. It now returns `None` and the persistence loop skips the product with a warning, matching the `sourceId` skip added a few lines below it in ffb71b2. The task still reports `complete`: one dropped sheet is a gap, not a failure, and "complete with zero" and "failed" stay distinct states. **The fallback was latent, not live** — `select_topo_items` (`usgs_topo.py:113-117`) already drops items whose year will not parse, so nothing reached `extract_publication_date` with a bad date, and no existing row can carry a fabricated 1900. It was a landmine under any future caller, and the guard now sits in the loop where such a caller would land. Grep for the shape found no other `or <literal year>` / `or <sentinel date>` fallback in the backend; the one near-miss, `str(i.get("publicationDate", "9999"))` at `usgs_topo.py:126`, is a sort-key default that is never persisted. |
| T3 | **The topo cap was unverified and silent. Mitigated (`c82ed51`, 2026-08-13); pagination deliberately not built.** `search_usgs_topo` issues one un-paginated TNM query with `max=100`, and TNM documents no ordering guarantee — so a response holding exactly 100 products was indistinguishable from a complete answer, and a truncated pool would drop whole decades (`select_topo_items` picks one sheet per decade from whatever it is given). Pagination is **not** the remedy, for the reason counties item 13 gave: it would be built against an overflow hypothesis nothing has confirmed — the L6 accept records that no one has verified a real quad exceeds 100 products, and that is still true. The accepted instrument is the same one instead: the client now logs `TNM query hit its row cap — results are truncated` with the resource and the cap, in the message shape the ArcGIS/CKAN/Socrata clients gained in ae5793a, so all four grep together. That instrument has already paid once — G6 is the DC ArcGIS cap-hit that turned item 13's hypothesis into evidence — and this is the same bet on the same terms: if the line appears in production, that is when pagination gets built. The check counts raw products before the GeoTIFF filter, because truncation happens upstream of that filter. *2026-08-27 — **the line has now appeared in production a second time, on a new parcel, and the bet's terms are met on both sides.** The retry/ops scoring sweep produced a `TNM query hit its row cap` warning and moved `e513188c`'s `usgs_topo` `*` group from `absent` to `indeterminate`, taking the fleet's `usgs_topo` `indeterminate` count 1 → 2 (`../2026-08-ops-batch/SWEEP-SCORECARD.md` §6). The same run wrote **nine new `ok` topo decade triples** for that parcel — 1880s, 1890s, 1900s, 1930s, 1940s, 1950s, 1960s, 1980s, 1990s — where the ledger had held a bare `absent`. So the instrument caught a real truncation on a parcel that gained coverage in the same breath: TNM answered with more than it did before, hit the cap, and the ledger declined to call the remainder absent. This was flagged as a deviation by the sweep's regression check, which expected zero new `indeterminate` sites; it is recorded as one, and it is better data rather than worse. **Two cap-hits on two parcels is the evidence L6 said was missing.** Whether that is enough to build pagination is a decision, not an observation, and it has not been made.* *Later (2026-12-12): the featured Hudson Yards address also reaches the TNM cap (`usgs_topo.py:110`), a third hit (FV-4, `../2026-09-featured-vetting/VETTING.md` §9). Deferred with L6.* *Later (2026-12-26): **the cap now has a measured cost, and a second remedy to weigh.** Hudson Yards' box holds 131 products; the 100 returned are sorted by title; its 1880s sheet over the parcel is past the cut. A point query for the same address returns 59 and holds it. The decision is still the owner's. TA-1.* *Later (2026-12-26, evening): **decided by the owner: page the search, batch 7** (TA-1). Three production parcels were cut at the cap in the requeue: `9c35ceb0`, `1dc74627`, `e513188c`.* |
| T4 | **NAIP early-year truncation — OPEN HYPOTHESIS, not supported by the evidence available locally. No code change.** The claim under test: NAIP is the only imagery source not chunked by year — one search over 2003→present with `max_items=50` — and result ordering causes early years to fall off the pool on dense-coverage parcels, indistinguishable from a real flight gap. **Both mechanism premises are confirmed in code.** NAIP is un-chunked: `"chunk_by_year": False` (`timeline.py:54`) sends it down the single-search branch at `timeline.py:260-271`, one query over `2003-01-01/<current year>-12-31` with `max_items=50` (`:49`); Landsat (`:66`, from 1984) and Sentinel-2 (`:78`, from 2015) take the year-chunk loop at `:224-259` at 20 items per year. And the pool really is one page: `search_stac` sets `limit = min(max_items, 100)` = 50 and only follows a `next` link while `len(items) < max_items` (`stac.py:136,149`), so a first page of 50 ends the walk — NAIP never paginates in practice. **The ordering premise is a separate finding, and it is worse than the hypothesis states.** `search_stac`'s payload (`stac.py:132-137`) carries `collections`, `bbox`, `datetime`, `limit` and an optional `query` — **no `sortby`**. STAC leaves unsorted ordering unspecified, so which 50 items survive the cap is not a property we control or have observed; it is not "newest first". The comment at `timeline.py:222` asserting a "default 'newest first' ordering" as the *reason* for chunking is an unverified claim in the code, and it should be read as motivation rather than fact. **Local measurement (41 parcels, 298 NAIP rows, read-only) does not support the hypothesis and inverts its predicted signature.** The prediction is early years absent on parcels with many NAIP rows and present on sparse ones. Observed: no parcel holds a single row before **2010**, the fleet-wide year histogram starts at 2010 (5 parcels) and 2011 (32), and 2003–2009 is empty everywhere — across CO, NY, DC, CA, NC, NV, UT, ID, IL, PA and OH. Grouped by pool size, parcels with 5 rows and parcels with 10 rows alike hold **zero** 2003–2010 rows, while the only two parcels holding any sit at 9 and 11 rows; the parcels reaching furthest back (both 350 5th Ave parcels, Hudson Yards, Philadelphia — 2010) are the *densest*, not the sparsest. A cap that ate early years would have eaten theirs first. The pattern that is present — CA parcels starting 2012, UT 2011, CO 2011 — has the shape of state NAIP flight cycles and of the collection's own start, not of a per-parcel cutoff. **Verdict: refuted on the correlation it predicts; the underlying truncation *risk* is confirmed as real and remains unmeasured.** What the local DB cannot see is the raw returned pool — we persist one row per selected year, never the search's item count — so no local query can say whether any parcel's search returned exactly 50. That is the gap; the SQL below cannot close it, and the honest instrument would be the T3 treatment applied to `search_stac` (warn when a search returns exactly its cap). Not built here — this task was investigate-only. **The 350 5th Ave 2023 case is NOT evidence for this hypothesis.** It was investigated and closed as genuine data absence: PC returns exactly 3 items for that bbox and year, all New Jersey quads, none containing the point (`../2026-08-geometry-audit/FINDINGS.md` §4, and R4, which records the truncation hypothesis it was tested against and rejected). Citing it as truncation evidence inverts the record. The same parcel holds 2010 and 2013 NAIP rows (Appendix D of that report), which is a second point against. **Read-only SQL for production, to be run by Ryan — not run from here:** `SELECT naip_rows, count(*) AS parcels, round(avg(early_rows),2) AS avg_2003_2010, count(*) FILTER (WHERE early_rows = 0) AS parcels_with_no_early FROM (SELECT parcel_id, count(*) AS naip_rows, count(*) FILTER (WHERE extract(year FROM capture_date) BETWEEN 2003 AND 2010) AS early_rows FROM imagery_snapshots WHERE source='naip' GROUP BY 1) t GROUP BY 1 ORDER BY 1;` and `SELECT extract(year FROM capture_date)::int AS yr, count(*) AS rows, count(DISTINCT parcel_id) AS parcels FROM imagery_snapshots WHERE source='naip' GROUP BY 1 ORDER BY 1;` — production has 57 parcels against the local 41, so it is the larger sample, but it is the same measurement and inherits the same blind spot. *Later (2026-12-12): both queries above read `imagery_snapshots`, which `0019` dropped. Use this instead: `SELECT count(*) FROM timeline_task_years WHERE source = 'naip' AND outcome = 'indeterminate'`* *Later (2026-12-26): **measured, and it is now true.** Three of 51 local parcels (Hudson Yards and both 350 5th Ave parcels) return exactly 50 of 56 items, newest first: the 2024 and 2025 flights pushed all of 2010 and three of 2011's four tiles past the cap. The local database had not fetched those flights, which is why no stored card showed it. In production the ledger holds `indeterminate` NAIP rows from December on 3 parcels (20 rows; 28 rows on 1 parcel in August), read 2026-12-26T08:34Z. **Resolved in code (`6936caf`, 2026-12-26): the cap is 200.** Committed 2026-12-26 on branch `batch-5-6-imagery`, not merged, not pushed, not deployed. `search_stac` already paged at 100, so no pagination was built. The ordering is observed, not documented: the first 50 of the 56 are the same items in the same order.* *Later (2026-12-26, evening): Deployed 2026-12-26 as `0718df2` (API built 09:30:30Z; both worker machines read it at 09:31Z). The production requeue hit no cap.* |
| T5 | **T4's three loose ends, closed (`3a2e716`, 2026-08-13; committed, not yet deployed as of 2026-08-13).** *(a) The 2010 floor is the collection's edge, not a symptom.* The Planetary Computer `naip` collection's own temporal extent starts 2010: `GET /api/stac/v1/collections/naip` returns `"temporal": {"interval": [["2010-01-01T00:00:00Z", "2023-12-31T00:00:00Z"]]}` (fetched read-only this session; the interval's *end* trails the data and is not treated as a ceiling). So 2003–2009 NAIP rows are structurally impossible from this source, everywhere, for every parcel. This is the whole explanation of T4's fleet-wide 2010 histogram floor — it is not truncation, and it is not flight cycles; T4's residual "state flight cycle" reading applies only to the 2011/2012 state-by-state variation *above* the floor. Recorded for the same reason as T1's negative result: nobody should investigate a gap that is the source's own edge. *(b) The config now matches.* `start_date` moves `2003-01-01` → `2010-01-01` (`timeline.py:56`) with the extent cited at the site. **Result-set-neutral by construction:** the removed range is empty at the source, so the item set the search draws from is identical before and after. **The load-bearing evidence for that emptiness is T4's measurement, not the collection record's authority** — zero pre-2010 rows across 41 parcels and 298 NAIP rows, in eleven states; the collection's declared start is the confirmation of *why*, not the proof. The asymmetry matters and is deliberate: a collection's start date is a curation decision, and here observation corroborates it, so clamping the query to it is safe; a collection's end date is ingestion lag, which the holdings can outrun at any time and which no measurement can confirm as an edge — the fleet's NAIP rows stop at 2023, exactly where the extent does, so the two readings are indistinguishable there and the conservative choice is not to clamp. The same metadata is trusted at one edge and distrusted at the other because the evidence differs at each edge, not because the document is authoritative.  the cap therefore selects from the same pool under the same (unspecified) ordering, and the per-year selector sees the same years. The change stops the query asserting six years the source never had — it cannot add or remove a row. *(c) The undecidable half is now instrumented.* T4 could not say whether any NAIP search ever returned exactly its 50-item cap, because only selected rows are persisted, never search counts. The un-chunked branch (`timeline.py:295`) now logs `STAC search hit its item cap — results are truncated` with source, collection, cap and date range — the ae5793a message shape the ArcGIS/CKAN/Socrata clients and T3's TNM check carry, so all five grep together. **Deliberately NOT blanket:** it lives on the un-chunked branch rather than inside `search_stac`, because Landsat and Sentinel-2 saturate their 20-item per-year pools as routine operation on dense years and a blanket warning would bury the one signal this exists to catch. Pagination remains unbuilt on the same terms as T3 and counties item 13: if the line appears in production, that is when it gets built. *(d) The false ordering comment is gone.* `timeline.py:228-233` now states that no `sortby` is sent, that STAC leaves unsorted ordering unspecified, and that chunking exists to bound the per-year candidate pool regardless of server ordering — replacing the "default newest first" claim T4 identified. **Not changed, and deliberately:** the user-facing "2003" copy in `README.md` (:17, :24, :28, :77, :209) and the seeded featured-location description in `scripts/seed_featured.py:31`. Product wording is the owner's call; the code no longer agrees with it. |
| T6 | **The user-facing "2003" copy, corrected (`518c965`, 2026-08-13; committed, not yet deployed as of 2026-08-13). Production's `featured_locations` rows are NOT yet updated — the SQL exists, unrun.** T5 left the product wording to the owner; this closes it. Three range claims in `README.md` move to the verified floor: the intro (`:17`) and the data-source table (`:77`) now say 2010, and the caveats section (`:209`) says the NAIP *program* dates to 2003 but the Planetary Computer collection Plotline reads begins 2010, with the two-year state flight cycle noted — a parcel's first aerial is usually 2011 or 2012, which is what T4's histogram shows (2010: 5 parcels; 2011: 32). **Two of the items were not overstated ranges but false claims on the demo surface.** The Stapleton and Green Valley Ranch featured blurbs promised "NAIP imagery from 2003 shows [demolition / empty grassland]" while the timeline a visitor actually gets starts 2011 — measured this session, read-only: both parcels hold exactly 7 NAIP rows, 2011/2013/2015/2017/2019/2021/2023, alongside annual Landsat 1984–2026, Sentinel-2 from 2015, and 7 topo sheets from 1890. The pre-2010 half of each story is Landsat's, not NAIP's. **New, not in T4's inventory: the Navy Yard blurb (`README.md:30`) carried the same false claim** — "NAIP imagery from the early 2000s shows rail yards and warehouses" — against measured NAIP coverage of 2011–2023 (10 rows). Fixed in the same batch. The `scripts/seed_featured.py` blurbs for the same two locations were also *already* drifted from the README's (the seeded Green Valley Ranch text asserted no year at all); both files now carry identical imagery sentences. **Visual-content claims were removed rather than re-dated, deliberately.** A claim about what a picture shows cannot be checked from the database — only the years can — so the corrected blurbs assert coverage and dates only. Re-dated visual narratives were drafted as proposals for the owner and are not in the repo. **The live rows need SQL, and the seed script is not the safe path to it.** `seed_featured.py` does upsert on `slug` (`:174-186`), so re-running it would fix the descriptions — but it re-geocodes every address first and waits on timeline jobs, so it is a write path against production parcels for a text change. `scripts/featured_naip_copy_2026-08-13.sql` is the narrow instrument: a read-only SELECT of the current descriptions plus each parcel's real NAIP coverage, then two `UPDATE ... WHERE slug = ...` in a transaction. **Prediction, recorded before the run:** STEP 1 returns the two old "2003" descriptions and NAIP `first_year` 2011 for both; STEP 2 reports `UPDATE 1` twice. The years in the SQL's text were verified against the *local* 41-parcel database — if production's rows for these slugs show a different first year, the wording is wrong and the run should stop. Outcome to be recorded here. *Later (2026-12-26): **the live rows were still not updated on this date.** Production's Stapleton description still says "NAIP imagery from 2003 shows demolition", and Green Valley Ranch's is the text from before `518c965`. The SQL file this row names is deleted (NORM-40); its first step could not run after migration 0019. The replacement is one `UPDATE` of 2 rows in `../2026-12-run-truth/REPORT.md`, the owner's to run. Coverage re-read in production on this date: both parcels serve NAIP for 2011 to 2023 (7 years), Landsat from 1984 and topo from 1890, as the corrected text says.* *Later (2026-12-26, after the deploy): **the live rows are updated.** The `UPDATE` of 2 rows ran at 22:01:30Z under the owner's one-time authorization, on worker image `faf6851`: 2 expected, 2 changed. Stapleton's live description no longer names 2003; the public featured list was read at 22:01:36Z. Record: `../2026-12-run-truth/WRITES.md`.* |

## Source inventory (2026-08-15)

A read-only inventory of every external source the codebase talks to,
recorded in `../2026-08-source-inventory/INVENTORY.md` (commit `7e93c02`) and
commissioned to brief an external research pass on alternative and additional
sources. Like the ops, geometry and topo sections above, its findings are not
second-audit findings; they are tracked here because two of them bear on the
M4 row, one corrects the M9 row, and this file is where the fix commits get
cited.

It is a **code pass, not an observational one**: the local stack was not
running, so nothing in it rests on a row count, and nothing in it can be read
as evidence about production. Every claim carries a `file:line` — 589 of them,
all resolved and range-checked against `103ddab`, and re-verified against HEAD
`7e93c02` when these rows were written. `7e93c02` changed no code, so no
premise moved between the two.

N1–N5 are **recorded, not fixed**, and no remedy is proposed for any of them
beyond what the inventory itself states. That absence is deliberate: N1 and N2
are retry-policy decisions that interact with M4's scheduled work, and picking
a retry policy before deciding where per-year outcomes live would fix the
cheap half first.

| # | Status | Where it stands |
|---|---|---|
| N1 | **Resolved (`70437e6`, 2026-08-27), deployed 2026-08-27T18:29Z at `7807c4d` — swept, and the retry is still unobserved: pending first transient.** The 189-parcel scoring sweep (`../2026-08-ops-batch/SWEEP-SCORECARD.md`) met **zero** SAS signing failures — no 429, no 5xx, no transport error — so `_sas_get`'s new retry loop was never entered in production. Zero `"SAS signing failed; backing off"`, zero budget give-ups, zero `sign_5xx` / `read_timeout` / `connect_error` ledger rows, zero `failed` rows of any kind. P-2 confirmed at zero; **P-1 scored `not exercised`, which is not a pass.** The code is running and untested against a real outage. Log capture covered 183 of 189 requests, so the count is a lower bound; the ledger check, which is exact, agrees. | **SAS signing retries only 429; a transient PC 5xx or connection error is terminal.** `_sas_get` branches on `resp.status_code != 429` and calls `raise_for_status()` on the spot (`stac.py:315-316`), and `httpx.RequestError` is never caught inside the loop at all — so a 503 from `/api/sas/v1/token/…`, or a reset connection, fails on the **first** attempt, with none of the 4 attempts, the semaphore, or the wait budget applying. The function's own docstring argues that a 429 means "slow down", not "this asset is broken" (`stac.py:297-299`); the same is true of a 503, and the code does not act on it. **The worker path is where it costs a year.** `_validate_asset` catches the raised error and returns `False` (`stac.py:1014-1021`); `_validate_selection` reads that as "item is broken" and answers by walking **every** same-period candidate (`stac.py:1111-1127`) — each of which signs against the same unhealthy endpoint — then drops the period with `WARNING "No valid %s item for %s; skipping"` (`stac.py:1130`) under a task that still ends `complete` (`timeline.py:435`). Note the asymmetry with the search path, which does retry `{429, 500, 502, 503, 504}` **and** `RequestError` (`timeline.py:94, 125-130`). Recorded against M4 above as a fourth silent-gap door, not a fourth occurrence. *2026-08-27, `70437e6`: the retry set is now Microsoft's own — `[429, 500, 502, 503, 504]` from `urllib3.util.retry.Retry` in `planetary_computer/sas.py`, read from source — plus `ConnectError` / `ReadTimeout` / `RemoteProtocolError`. 4xx other than 429 stays terminal. Backoff is jittered upward by <=25%, applied after the budget decision and clamped to the remaining budget so a 54 s `Retry-After` under the 60 s batch budget still sleeps rather than giving up. `SIGN_WAIT_BATCH` / `SIGN_WAIT_REQUEST` are unchanged in value but now bound **elapsed** time rather than sleep alone — see the accepted row below for why, and `../2026-08-ops-batch/REPORT.md` §1 for the request-path worst case (12 s in `_sas_get`, 42 s end to end on a tile, +2 s against before). Committed, not deployed as of 2026-08-27; prediction in `../2026-08-ops-batch/PREDICTION.md`.* |
| N2 | **Resolved (`8a86fad`, 2026-08-27), deployed 2026-08-27T18:29Z at `7807c4d` — swept, retry unobserved: pending first transient.** The scoring sweep ran the census task on all 189 parcels — ~9 Census API requests each — and met **zero** retryable failures: no `ReadTimeout`, no `ConnectError`, no 5xx. Zero `"Census API request failed; retrying"` lines, zero `http_5xx` ledger rows, P-3 confirmed with `http_404` still at zero. Census wrote **no rows at all**: every dataset/year id- and content-checksum is byte-identical across the sweep. **But the sweep did meet one transient census-path failure, and `8a86fad` does not cover it** — see Z6 below. `../2026-08-ops-batch/SWEEP-SCORECARD.md` §0, §6. | **The Census data API client has no retry at all.** `CensusFetcher._request` issues one `GET` and converts any `httpx.HTTPError` — timeout, connect error, read error — straight into `CensusApiError` (`census.py:249-253`). No attempt loop, no backoff, no distinction between a retryable and a permanent failure. The only pacing anywhere on the path is `await asyncio.sleep(0.5)` between years (`timeline.py:689, 715`), which is politeness, not retry. **This is the mechanism behind M4's instance (3):** four `httpx.ReadTimeout`s against `api.census.gov` cost a Maricopa parcel its acs5 2021 and decennial 2020 rows, and **not one of those four would have been retried**. M4 recorded the outcome; nothing on this ledger recorded that the client never tried again. Both the geocoder (`geocoder.py:30, 139-147`) and the STAC search (`timeline.py:97-135`) retry — among our three upstream clients this one is the outlier. *2026-08-27, `8a86fad`: `_get_with_retry` (`census.py:414`) takes 3 attempts over `ReadTimeout`, `ConnectError` and `{500, 502, 503, 504}`, jittered, honouring `Retry-After`. 4xx stays terminal so `CensusHttpStatusError` from `e6afa9b` keeps doing its job. The 65 s per-request budget is sized against the task that contains it: 3 x `census_api_timeout` (30 s) + backoff = 93 s per request, 9 requests per parcel, ~841 s against `soft_time_limit=1800` (`tasks/timeline.py:1608-1609`); a test pins that arithmetic to both constants. Committed, not deployed as of 2026-08-27.* |
| N3 | **LOW (record drift) — corrected in this commit** | **The M9 row above stated the `/warmup` limit as 30/min; it has been 60/min since `69b94e1` (2026-08-04).** 56d6647 did ship 30 — `RateLimit(times=30, seconds=60)` at that commit — and `69b94e1` ("perf: warm a snapshot once per session, not once per scrub hop") raised it to 60 without the row following; `api/imagery.py:624` reads `RateLimit(times=60, seconds=60)` at HEAD. The `/{id}/stac` half (600/min) is still accurate (`api/imagery.py:721`). The M9 row is corrected in place in the same commit as this row. It is recorded rather than silently fixed because the drift, not the number, is the finding: the row was true when written and nothing made it false out loud. *2026-08-22: `/warmup` is now 120/min (`api/imagery.py:658`, `52b0223`), and the bucket is per route template rather than per snapshot (SEC-3).* |
| N4 | **Resolved (`a2f1609`).** **Deployed 2026-12-26T04:55Z as `e9efd6d`.** *Earlier status follows.* **LOW — Open** | **A Photon failure returns an empty suggestion list.** Both `httpx.RequestError` and `httpx.HTTPStatusError` are answered with `return []` (`api/geocode.py:77-82`), so a Photon outage, a 429, and "no US address matches this prefix" reach the caller — and the user — as the same empty dropdown. It is the complete-with-zero shape the second audit named as this system's characteristic reflex, on the one path where **nothing is persisted**: unlike census or property, no backfill, heal or query could ever notice. *2026-08-27: still open, and deliberately so — it is the same shape as the Socrata 404 collapse fixed in `2c3f468`, and the grep for that shape (`../2026-08-ops-batch/REPORT.md` §4) found it again at `api/geocode.py:80, :83`. It ships with L8 in the frontend pass, not here.* *2026-09-10: the 404-to-empty shape grepped in `../2026-08-census-decennial/REPORT.md` §4 also matches this site, which that grep's table omits; `docs/posts/2026-08-instrument-the-silences.md`'s shape-grep sentence now records it as the open instance.* Contained, which is why it is LOW and not MEDIUM — a typed address still geocodes through the Census geocoder, and the 300 s cache does not store empty-on-failure any differently from empty-on-success. *Later (2026-12-12): the browser hides the failure too, and a non-JSON reply becomes a raw 500 (NEW-1). Queue batch 3.* *Later (2026-12-25): every Photon failure is a 502 with a message: network error, bad status, a body that is not JSON, and a body or feature that is not shaped as Photon documents (NEW-1's raw 500). A failure is never cached. The browser rejects, the hook reports it, and the landing page says "Suggestions are unavailable. You can still type the full address." The explore page's box does not show the message (SP-1). `test_admission.py`'s Redis-down test relied on this shape, a Photon error answered 200 with `[]`, and now has Photon answer.* |
| N5 | **Resolved (`52b0223`).** *Set by the reconcile, 2026-12-12. Earlier status follows.* **LOW (second-order) — Open** | **The host allowlist guards one of the five paths that hand a stored URL to a fetcher.** `_ALLOWED_STAC_HOSTS` (`api/imagery.py:336-340`) constrains the API's own Landsat item fetch, and the comment above it gives the reason: without it "a `cog_url` written by a compromised upstream would make the API fetch an attacker-chosen URL from inside the network" (`api/imagery.py:330-335`). The same stored values also reach Titiler as the `url` query parameter on four other paths — `_proxy_cog_tile` (`api/imagery.py:484-486`), warmup (`api/imagery.py:646-648, 665-668`), the Landsat callback URL (`api/imagery.py:556-557`) and the preview renderer (`preview_renderer.py:113-116`) — with **no host check on any of them**, for NAIP, Sentinel-2 and USGS topo alike. Topo is the widest case: that URL comes straight out of TNM's `urls.GeoTIFF` and is never inspected (`usgs_topo.py:134-140`). The exposure is the same second-order shape the existing comment already reasons about — it needs a compromised or malicious upstream, and the value is written by our own worker — but the mitigation landed on one path and not the other four. `CPL_VSIL_CURL_ALLOWED_EXTENSIONS = '.tif,.tiff'` (`fly.titiler.toml:19`) narrows what GDAL will open; it does not constrain the host. **2026-08-22: resolved by P5 in `52b0223` — one shared allowlist now guards all five paths; see the security-audit section below.** *2026-08-27, re-verified for the retry/ops batch, which had it queued as still-open: `prd-tnm.s3.amazonaws.com` is on the allowlist (`stac.py:293`) and the topo tile path goes through `_refuse_unlisted_host` (`api/imagery.py:486`). Production read: 1183 `usgs_topo` rows in `imagery_snapshots`, **one** distinct host over `cog_url` / `thumbnail_url` / `additional_cog_urls`, and it is that one — nothing needed allowlisting. What was missing was coverage of the route rather than the function: `6daf621` adds both halves, an unlisted host 502ing without reaching Titiler and the real TNM host being served, each verified by deletion.* *Later (2026-12-12): the five paths are closed. The `/stac` band addresses are a sixth, accepted: the item comes from an allowlisted host, so it takes a compromised Planetary Computer (NV-48).* |

## Readback (2026-08-19)

A whole-system read of the codebase against HEAD `3487647`, commissioned to
prepare for an external technical review rather than to find defects. It is
recorded here because it found one, and because it is the first pass whose
purpose was *explaining* the system rather than auditing it — which turns out
to surface a different class of problem: prose that has drifted, and code
nothing has had to justify out loud.

**The commits.** `9d07dbb` carries the R2 prose corrections and no code;
`297976c` fixes the container tool-cache ownership problem the readback tripped
over (root-owned `.ruff_cache` / `.mypy_cache` / `.pytest_cache` written into
the bind mount, after which the same tools fail on the host). This section is
their ledger counterpart, in the fix-then-record order `518c965` → `103ddab`
used. **Committed, not yet deployed** as of 2026-08-19 — irrelevant to
behaviour here, since neither commit changes any running code path.

**A note on line numbers, because this batch is its own illustration.** The
R2 docstring edits shifted every line below them, which invalidated ~50
citations in the briefing that prompted this section and 18 lines of citations
*in this file* — rows written by earlier passes, still accurate in substance,
silently wrong in their pointers. All of them are refreshed against HEAD here
(`stac.py` +4, `db.py` +5, `celery_app.py` +2, `county_adapters.py` +2 before
`parse_date`, +7 after). The frozen documents under `docs/audits/` are **not**
refreshed and should not be: they are records of a moment, and this file's
header already states that line numbers here are HEAD's, not the audit's.
Correcting prose about code is itself an edit that dates other prose about
code — which is R2's own finding, arriving one level up.

| # | Status | Item |
|---|---|---|
| R1 | **Resolved and applied. Deployed 2026-12-26 as `0718df2` (API built 09:30:30Z; both worker machines read it at 09:31Z). The NAIP requeue ran 2026-12-26, 17:52Z to 18:00Z: production went from 143 short cards on 29 parcels to 30 on 8 parcels, and the 30 keep their cards by the owner's call (TA-5).** *Earlier status follows.* **Resolved (`ade7431`, 2026-12-26). Committed 2026-12-26 on branch `batch-5-6-imagery`, not merged, not pushed, not deployed. The requeue that applies it to stored cards is the owner's.** *Earlier status follows.* **HIGH — Open, scheduled** | **The NAIP mosaic selector's viewport branch has zero test coverage, and it is the function that produced G1.** `select_naip_items` (`stac.py:734-867`) has two behaviours: a legacy single-tile path when `viewport is None`, and the greedy multi-tile mosaic path when a viewport is supplied. **The production pipeline only ever calls the second** — `timeline.py:314-317` passes `viewport_bbox` for every NAIP run — and `pytest --cov` reports `stac.py:772-865` uncovered, which is that entire branch: the viewport-area guard, the greedy candidate loop, the coverage-target early exit, and the residual-rectangle update. Both `select_naip_items(` call sites in `tests/test_stac.py` (`:82`, `:98`) pass no viewport, so the 83 tests in that file exercise only the path production never takes. The gap matters more than a coverage number because of what the untested code does: it tracks "remaining uncovered viewport" as **a single rectangle**, and says so at `stac.py:821-825` — "This is an approximation (a union of tiles is not a rectangle), but good enough for a few-tile mosaic." That approximation has never been tested against a case where it is wrong. It is also the path behind the geometry family's NAIP half: the selector optimises coverage *area* and never asks whether any tile contains the point, which is how both 350 5th Ave parcels came to serve an all-New-Jersey 2023 mosaic for a Midtown address (G1). Note the asymmetry that makes this sharp — **the downstream gate is tested and the algorithm is not**: `filter_groups_containing_point` has two direct tests (`test_stac.py:1692, 1703`), neither of which routes through `select_naip_items`. So the safety net has coverage and the thing it is catching does not. Scheduled below. *Later (2026-12-12): not only untested, wrong. It double-counts overlap and stops at three tiles. 56 of 368 local cards miss over 5% of the view. Queue batch 6.* *Later (2026-12-26): the selector keeps the real uncovered area as a polygon, measures a tile by its footprint and may take four. The nine cases are in `tests/test_stac.py`; cases 4 and 9 assert the correct result, and the old selector fails six of the new tests. Local, on a copy of the database with the searches replayed: 56 of 368 cards short before, 14 of 398 after, and none of the 14 has another tile that would help. Production, read 2026-12-26T08:25Z, before the fix: 143 of 1,219 cards short, on 29 of 175 parcels. Section "Topo sheets and aerial mosaics".* |
| R2 | **LOW (record drift) — corrected in `9d07dbb`** | **Five pieces of prose described code that HEAD contradicts.** All five are corrected in the same batch as this row; none is a code change. (1) **`scripts/requeue_parcels.py:17-26`** stated in the present tense that "the imagery point filter tests each STAC item's *bbox envelope* rather than its real footprint" — true when the deploy gate was written, false since `2039e64` (2026-08-11). The gate's *rationale* was unaffected and remains correct, so the paragraph now names the three selection-time commits it exists to order against (`2039e64`, `e7d4c6d`, `14b59af`) instead of describing a defect that is fixed. This was the most misleading of the five: a reader could reasonably have concluded the geometry defect was still live. (2) **`README.md`, cross-source comparison** claimed "The timeline reprojects and crops to a shared bounding box." Plotline reprojects nothing and crops nothing — Titiler warps each COG to `WebMercatorQuad` per tile request, and only the *primary* raster source carries `bounds` (`applyImageryLayer.ts:70-83`). Rewritten to say the shared frame is the tile grid, and to state plainly that nothing resamples to a common ground resolution and each source carries a fixed display stretch. (3) **`tasks/celery_app.py:1-7`** still read "Phase 1: The worker is wired up and running, but tasks are no-ops. Phase 2 will add real tasks" — false since Phase 2 in March. (4) **`services/stac.py:1-9`** called itself a "STAC API client"; it is 1,172 lines that also own spatial filtering, three per-source selectors, asset extraction and validation. (5) **`app/db.py:1-11`** read "synchronous session for Phase 1 simplicity" and did not mention the two loop-keyed Redis client families the module also owns. Plus the two county docstrings the counties section had already flagged (see above). **The finding is the shape, not the five instances**, and it is the same shape the analysis in DEVELOPMENT.md names: prose written *about* code drifts, prose written *alongside* it survives. Four of these five sat in files that were edited repeatedly after the docstring stopped being true — the docstring is simply not what anyone reads when they open a file to change one function. |

**Not corrected, deliberately.** Two stale claims were found and left alone
because the documents holding them are frozen by policy:

- **DEVELOPMENT.md's "110 commits" and "Four and a half months."**
  `git rev-list --count HEAD` is **179** at `3487647`, spanning 2026-03-16 →
  2026-08-19; 70 commits landed after `6def10c`, the HEAD the provenance
  analysis was run against. The number is not wrong, it is *anchored* — and
  `docs/provenance/ANALYSIS.md:3-5` states the anchor explicitly. The Build Log
  is frozen and the analysis section is editable only on the owner's
  instruction, so this is recorded rather than fixed. Anyone who runs the count
  will notice; the honest answer is that the figure describes the analysed
  window, not HEAD.
- **`../2026-05-first-audit/FINDINGS.md:132`**, the Redis caching claim.
  Already handled correctly and needs nothing: the document stays frozen, and
  `../2026-08-source-inventory/INVENTORY.md`'s caching ledger is the annotated
  correction of record.

## Security audit (2026-08)

A read-only security assessment of the public surface, recorded in
`../2026-08-security-audit/` (`SURFACE.md`, `FINDINGS.md`, `URGENT.md`, all
frozen at `8c8907f`). Its findings are not second-audit findings; they are
tracked here for the same reason the ops, geometry, topo and source-inventory
sections are — one of them re-triages the M9 accept below, and this file is
where the fix commits get cited. Remediation batch 1 is `52b0223` (Group A),
`b606d18` (Group B), `6c34335` (Group C); the process record is
`../2026-08-security-audit/REMEDIATION-1.md`. **All three commits are
committed, not yet deployed as of 2026-08-22** — the findings carry working
exploit sketches, so the report and the fixes ship in one push. Line numbers
are HEAD's (`6c34335`).

**Production size, 2026-08-22:** 180 parcels, 334 timeline requests (read-only
count, FINDINGS probe #19 and REMEDIATION-1.md §4). `HEAL-SCORECARD.md`'s 57
is the 2026-08-12 sweep-time count and is cited as a denominator in the
geometry rows above; it was correct then and is stale now.

| # | Status | Where it stands |
|---|---|---|
| SEC-1 Titiler open fetcher | **Resolved (`52b0223`).** *Set by the reconcile, 2026-12-12. Earlier status follows.* **Code resolved (`52b0223`); operator steps pending** | Every Titiler call carries `?access_token=` from one setting when it is set — `services/titiler.py:10-18`, used at `api/imagery.py:512, 584, 681, 704` and `preview_renderer.py:119` — and is byte-identical to before when unset (`config.py:110`; test `test_titiler_params_unset_is_byte_identical`), which is what makes API-first deploy ordering safe. `fly.titiler.toml:16` disables `/mosaicjson`. The token itself is two Fly secrets Ryan sets in the order `../2026-08-security-audit/DEPLOY-SEC-1.md` gives; until step 3 of that file runs, Titiler is still the open fetcher URGENT.md describes. Flycast/private addressing (URGENT step 3) is deferred with the M9 re-open below. *(2026-12-12) The token was seen set in production on 2026-11-02.* |
| SEC-2 Unbounded creation via client coordinates | **Resolved (`b606d18`), prospective; undeployed** | Root defect was trusting `lat`/`lon`. Autocomplete now records every pair it serves (`geocoder.py:41-66`, Redis, 6 h) and the reverse fallback runs only for a served pair (`api/geocode.py:218-234`); anything else is the existing 422, and a Redis it cannot ask is treated as "not served" (`api/geocode.py:163-170`, fails closed). Global admission control on top: `services/admission.py:52-73` refuses a new parcel (`parcels.py:139`) or a new request row (`services/imagery.py:108`) when `ACCEPT_NEW_PARCELS=false` or queued+processing ≥ `MAX_INFLIGHT_TIMELINE_REQUESTS` (30, `config.py:87-92`), logging each refusal with its reason; routes answer 503 + `Retry-After: 120` (`api/geocode.py:267-269`, `api/imagery.py:85-91`). Dedup hits and complete requests are served before either gate, so existing parcels stay browsable; a refused backfill returns None quietly (`services/imagery.py:403-410`). Counter design (queue depth in Postgres, not a Redis window) and the rejected alternative are in `b606d18`'s message. Prediction block below. |
| SEC-3 Per-id limiter keys | **Resolved (`52b0223`); undeployed** | Key is the route template (`rate_limit.py:44-51`), so `/warmup`, `/{id}/stac` and `/{id}/timeline` share one bucket per IP. `/warmup` 60 → 120/min (`api/imagery.py:658`) because one session warms ~80 snapshots into what is now one bucket. Grep-for-the-shape found no other Redis key or metric built from a concrete request path (REMEDIATION-1.md §3). |
| SEC-4 Census key in `str(HTTPStatusError)` | **Resolved (`52b0223`); undeployed. Key rotation is Ryan's call** | Fixed at the sinks, not the call sites: `app/redact.py` masks `key=`, the SAS family (`sig/se/sp/st/sr/sv/sk*`), `access_token=`/`token=` and `scheme://user:pass@`; it runs as a structlog processor after `format_exc_info` (`logging_config.py:35-36`) so a rendered exception is scrubbed as text, and at the two task-row `error_message` sinks (`services/imagery.py:275, 290`) that `GET /timeline-requests/{id}` serves to clients — which also closes SEC-7's log half. The three geocoder messages carry a status code instead of `{exc}` (`geocoder.py:127-132, 199, 327, 429`). Written as if the log sink is external. The key has reached Fly logs on every Census 5xx until this deploys; rotate if any log was ever exported (FINDINGS §9). *Later (2026-12-12): four other secret shapes pass through `redact()`. Accepted: no code path logs them (NV-50).* |
| SEC-5 Parcel poisoning | **Resolved prospectively (`b606d18`); existing rows need evidence** | On the served-coordinate path `normalized_address` is now the Photon display name the backend served, never the submitted text (`api/geocode.py:234`). Not closed for rows that exist: production holds **71** parcels with the reverse-path signature `normalized_address = address` (read-only count, 2026-08-22), all inside CONUS (0 outside `_US_BBOX`) and all with a census tract — indistinguishable from legitimate autocomplete fallbacks without asking Photon. `scripts/remove_unverified_reverse_parcels.py` is the tool: dry-run default lists them, `--verify` asks Photon per row, `--execute` deletes only rows no suggestion lands within 250 m of, and refuses the whole run if any row is inconclusive. **Not run.** Residual: `parcels.address` is still the submitted text on every path, as it always was for the forward path too — a dedup hit shows the first submitter's spelling; the NAIP-gate lesson applies and is why the script exists. |
| SEC-6 Limiter fails open | **Partially resolved (`52b0223`); rest accepted. Accept confirmed by the owner, 2026-12-24: no limiter.** *Earlier status follows.* Partially resolved (`52b0223`); rest accepted | `RateLimit(fail_closed=True)` on the two routes that create parcels or dispatch worker runs (`api/geocode.py:190`, `api/imagery.py:65`) answers 503 + `Retry-After: 30` when Redis is unreachable (`rate_limit.py:88-97`); autocomplete, `/warmup` and `/{id}/stac` keep failing open. The classification is pinned by `test_dispatching_routes_fail_closed_and_read_routes_fail_open` over the live route table. Accepted: the tile proxy, listing and `/parcels/{id}` stay unlimited (read-only, cache-backed, and the tile path must survive a Redis blip); IPv6 `/128` keying stays (REMEDIATION-1.md G2). *Later (2026-12-12): "cache-backed" is true only of the visitor's browser. No server code caches tiles. **Reopened for Ryan's decision:** a fail-open limit on the tile proxy and the list (NV-06).* *Later (2026-12-24), owner's decision: **accepted, no limiter** on the tile proxy and the list. Grounds: one suspended machine per app caps the compute cost, and nothing in production shows abuse. Revisit on Planetary Computer 429s or Titiler saturation in the logs. The reconcile's batch 11 is dropped. The assumption is a comment at the tile route (`api/v1/imagery.py`). NV-06 has its own row in the reconcile section.* |
| SEC-7 Task rows / Titiler bodies carry URLs | **Log half resolved via SEC-4; client half accepted (L10)** | `error_message` sinks scrub at `services/imagery.py:275, 290`; the `titiler_body` log lines pass through the same processor. Upstream *host* disclosure to clients is the L10 accept, unchanged. |
| SEC-8 Geocoder endpoints as free proxies | **Deferred** | Needs a global Photon/Census budget — a second global counter with its own degrade-to-cache behaviour. Not a one-constant fix, and it interacts with the N4 empty-dropdown shape; next batch. |
| SEC-9 Floating actions | **Resolved (`52b0223`)** | All four actions pinned to commit SHAs with the version in a trailing comment (`deploy.yml:25, 29, 60, 76, 92, 106`; flyctl `master` was `ed8efb3` = tag 1.6 on 2026-08-22). `test_every_action_is_pinned_to_a_commit_sha` fails on any unpinned `uses:`. Token scoping (`fly tokens create deploy`) and branch protection remain Ryan's (FINDINGS §7, §9). |
| SEC-10 Dependency advisories | **Resolved for the reachable three (`6c34335`)** | pillow 12.2.0 → 12.3.0, starlette 1.0.1 → 1.6.0, react-router 7.14.0 → 7.18.2. pip-audit over the exported lock 26 → 1 (pydantic-settings 2.14.1, GHSA-4xgf-cpjx-pc3j, left alone *(2026-12-11: fixed in `c013408`, 2.14.2)*); npm audit 11 → 9, all remaining build-time or unreachable transitive (listed in the commit). 465 backend tests, mypy, ruff, tsc, eslint and the Vite build all clean; no behaviour change observed. |
| SEC-11 Security headers, public `/docs` | **Open, deferred** | Not in batch 1 by design (FINDINGS §6 item 10). |
| SEC-12 Neon owner role; root + gcc | **Open, deferred** | Neon least privilege is awkward while Alembic runs at boot (M10); Dockerfile.fly (L12) unchanged. Named out of scope in the batch brief. |
| SEC-13 Residential addresses in `docs/audits/` | **Open — Ryan's decision** | Not a code change. |
| P5 Outbound host allowlist | **Resolved (`52b0223`); undeployed** | One shared constant, `stac.ALLOWED_UPSTREAM_HOSTS` (`stac.py:236-248`), derived from the distinct hosts in production `imagery_snapshots` on 2026-08-22 (query and output in REMEDIATION-1.md §4) plus the Landsat band container. Gates the tile proxy and warmup before a stored URL reaches Titiler's `url=` (`api/imagery.py:354-366, 486, 687`), the preview renderer (`preview_renderer.py:102`), the worker's validation `HEAD` (`stac.py:1042`) and STAC pagination next-links (`stac.py:156`). The Landsat item fetch keeps its narrower PC-only check (`api/imagery.py:347`). Absorbs N5. |

**Prediction block — SEC-2/SEC-6 (B4), written 2026-08-22 before any deploy.**
Specific enough to be falsified; the observation lands next to each line,
never by editing the prediction.

1. *Normal session.* One person creates at most 10 parcels/minute/IP (unchanged)
   and, across the whole site, never sees the global cap unless ≥30 pipeline
   runs are already queued or processing — at the measured drain (median 42 s,
   concurrency 2 ≈ 170/hour, 248 runs over 30 days) that is ≥10 minutes of
   backlog, which no legitimate day since 2026-08-12's sweep has produced
   (1–9 requests/day, probe #19). Autocomplete → search keeps working: the
   served-coordinate marker outlives the 300 s suggestion cache by 6 h. **Two
   legitimate flows that do change:** (a) typing a house-number address and
   picking a suggestion when Census cannot match the typed text now stores the
   suggestion's display name as `normalized_address` instead of the typed
   text — visible on the parcel header, which prefers `normalized_address`;
   (b) the four example chips on the landing page carry hard-coded
   coordinates the backend never served, so if the Census forward geocode of
   one of those famous addresses fails, the chip returns the 422 "could not
   match" message instead of falling back. Neither trips the cap.
   *Observed:* —
2. *Flood.* Per IP, the 11th `POST /geocode` in a minute is a 429 as before.
   Across IPs, parcel rows and queued runs grow until queued+processing
   reaches 30, then every *new* address — attacker's or visitor's — gets a 503
   with "Plotline is busy right now and new address searches are paused.
   Existing timelines are still available" and `Retry-After: 120`. Log lines:
   `Admission refused` (`what=parcel`, `reason=queue_full`, `depth=30`,
   `cap=30`) once per refused request, and for the coordinate variant
   `Refusing coordinates this backend did not serve` with no parcel row and
   no Census reverse call. Parcel row growth during a sustained flood is
   bounded by the worker's drain rate (~170/hour) instead of by the attacker.
   A visitor browsing an *existing* parcel during the flood sees nothing
   different: its page loads, its tiles render, its deep-link `POST /timeline`
   reuses the complete request. A visitor searching a *new* address sees the
   503 text above in the search box. **This is the one prediction that would
   look like a regression if it fired under a legitimate share** — a real
   burst beyond ~30 concurrent first-time searches gets the same 503. That is
   the intended trade (FINDINGS §6 item 7); if it fires on real traffic the
   knob is `MAX_INFLIGHT_TIMELINE_REQUESTS`, not the gate.
   *Observed:* —
3. *Kill switch (`ACCEPT_NEW_PARCELS=false`) on a page load for an existing
   parcel.* Identical to today: `GET /parcels/{id}`, `GET …/imagery`, tiles,
   demographics and events have no gate; the explore page's `POST /timeline`
   returns 202 with the existing complete request; a parcel whose backfill
   would have been due logs `Backfill suppressed — admission refused` and
   returns the existing request instead of a new one. Only a parcel with *no*
   reusable request (never run, or last run failed — 3 such parcels today,
   probe #19) shows "Could not start timeline: Plotline is busy right now…"
   in the banner. A *new* address search returns the same 503. Setting the
   secret restarts the API (one action), ~30 s of deploy.
   *Observed:* —
4. *Redis unreachable, per path class.* `POST /geocode` and `POST
   /parcels/{id}/timeline`: 503 + `Retry-After: 30` before any upstream call
   (`Rate limit check failed closed` in the log). `GET /geocode/autocomplete`,
   `POST …/warmup`, `GET …/stac`: proceed (`Rate limit check failed open`).
   A served-coordinate lookup that cannot reach Redis refuses the
   coordinates (422) while the forward path is unaffected. The admission gate
   itself does not touch Redis, so the cap keeps working through a Redis
   outage; dispatch to a dead broker still marks the request failed as
   before. Tiles keep serving (the tile proxy never consulted Redis for
   limiting; its SAS cache already degrades to a fresh sign).
   *Observed:* —

## M4 ledger sweep — stopped at the gate (2026-08-26)

The first full-fleet sweep after the M4 deploy was authorised and did not run.
Gate line 2 failed and the run was abandoned before any production write. The
report is `../2026-08-m4-ledger/GATE-STOP.md`. Tracked here rather than as a
numbered second-audit finding, for the same reason the ops and geometry
sections are: it changes the M4, M10 and G9 rows, and this file is where the
fix commit will get cited.

| # | Status | Where it stands |
|---|---|---|
| X1 | **Resolved (`edc13db`, 2026-08-26; committed, not deployed, and production is still at `0010` as of that date).** | **Migration `0011` has never been applied to production, and `alembic upgrade head` reported success both times it ran. The cause is `alembic/env.py:96-109` — the advisory lock `dd99cee` added for M10.** `connection.execute(pg_advisory_lock)` is the connection's first statement, so SQLAlchemy 2.0 autobegins a transaction on it; `context.configure(connection=...)` then sets `MigrationContext._in_external_transaction = True` (`alembic/runtime/migration.py:158-160`), and `context.begin_transaction()` answers `if self._in_external_transaction: return nullcontext()` (`:416-417`) — alembic concludes an external caller owns the commit and declines to issue one. `env.py` has no such caller: it believed alembic would commit. The DDL and the `UPDATE alembic_version` run inside the autobegun transaction, the `finally` unlock joins it, and `with connectable.connect()` exiting rolls the whole thing back on `Connection.close()`. **Alembic exits 0, `set -e` is satisfied, and the container serves.** *Observed on production 2026-08-26:* `alembic_version` = `0010`, `alembic current` = `0010`, `timeline_task_years` does not exist — against deploy logs showing `Running upgrade 0010 -> 0011` at `00:52:27Z` on `825d69b7e46618` and again at `00:52:45Z` on `48e0de9a713918`, both followed by `Migrations complete.`. **That second run is the tell:** the second machine read `0010` eighteen seconds after the first machine "succeeded", because the first machine's work had already been discarded. *Corrected 2026-08-26: the 00:52Z boots did not overlap — `825d69b7e46618` logged `Migrations complete.` at `00:52:28Z` and `48e0de9a713918` logged `Running database migrations...` at `00:52:40Z` — so no lock contention occurred, and this pair observes nothing about serialization in either direction. The second boot re-ran `0010 -> 0011` because the version bump had been rolled back, not because it waited on anything.* *Reproduced locally, both directions:* real `alembic upgrade head` against a local database standing at `0010` prints the same upgrade line and leaves `alembic current` at `0010` with `to_regclass('timeline_task_years')` NULL; a standalone harness using alembic's own `MigrationContext` persists the DDL with the lock statement removed and discards it with the lock statement present, `_in_external_transaction` flipping with it. **`0011` is the first migration in the project's history to run under this code and the first to be silently discarded** — `dd99cee` is 2026-08-03, `0010` was committed 2026-06-12 (`86aae50`) and applied before the lock existed, and no migration existed in between. No prior migration is at risk and no data was lost. **Not fixed here; no code was changed.** The remedy is to stop the lock statement owning alembic's transaction — a separate connection, an explicit `connection.begin()` env.py commits itself, or `AUTOCOMMIT` execution options on the lock statement — and the regression test has to run alembic against a real Postgres, which is a CI change as much as a code one (see X3). **The fix (`edc13db`).** `alembic/env.py:141-194` takes the lock, calls `context.configure` and runs the migrations inside one explicit `with connection.begin():` that this function owns and commits, and the lock becomes `pg_advisory_xact_lock` on the same key. Both halves are needed and each closes a different hole: the explicit transaction is what makes something commit at all, and the transaction-scoped lock is what makes the release simultaneous with the version bump becoming visible — a session-scoped lock released while the bump was still uncommitted would reopen exactly the race M10 added it for. Ordering is preserved and now stated at the site: the lock precedes `context.run_migrations()`, which is where alembic reads the current revision (`MigrationContext.run_migrations` → `get_current_heads`, `alembic/runtime/migration.py:488`); `context.configure` reads nothing. `context.begin_transaction()` is deliberately gone — inside the explicit block it can only return a `nullcontext`, and its presence is what made the original read as if it committed. **Second half, and the one that would have caught this: `_verify_at_head` (`env.py:52-86`).** After a head-destined upgrade the version is read back **on a fresh connection** — `poolclass=pool.NullPool` makes it a new session, so it sees committed state and not the runner's own uncommitted view — and compared to `ScriptDirectory.get_heads()`; both are logged, and a mismatch raises. A boot that logs `Migrations complete.` against the wrong head can no longer exit 0. Scoped by `_destination_is_head()` (`:36-52`) so `alembic current`, `stamp` and `downgrade` still work against a database deliberately behind head — found by running them, not by reasoning about them. **Tests: 3 added, 525 passing** (`backend/tests/test_migrations_postgres.py`). **Delete-the-fix run both ways:** reverting the explicit transaction alone fails at the head check (`RuntimeError: … database=[], scripts=['0011']`), and reverting the head check as well fails at the test's own assertion (`assert [] == ['0011']`) — neither on a connection error, which is what makes it a test of the commit rather than of the harness. Report: `../2026-08-m4-ledger/GATE-STOP.md` §11. **Deployed 2026-08-26T01:29Z.** Observed on production, on the deploy that carried `edc13db`: `48e0de9a713918` ran the real, committed upgrade (`Running upgrade 0010 -> 0011` immediately followed by `Migration head check: database=['0011'] scripts=['0011']`); `825d69b7e46618` booted 15s later, found `0011` already at head, and logged the head check with no upgrade line — the second boot found committed state and ran no upgrade, the first boot pair in this project's history to do so. *No log line shows either boot waiting on the lock:* the first machine's head check is `01:29:41Z` and the second pulls its image at `01:29:51Z`, so the outcome is consistent with serialization without being an observation of it (see M10 below). Fresh-connection read confirms `alembic current` = `0011 (head)`. Full addendum: `../2026-08-m4-ledger/GATE-STOP.md`. |
| X2 | **Resolved (`edc13db`, deployed 2026-08-26T01:29Z).** | **`ce307e35` deploys the M4 recorder against a database with no ledger table, and the recorder is on the mandatory path.** `_run_timeline` moves the request to `processing` (`timeline.py:1374`) and then calls `create_request_tasks` (`:1383`), which runs `clear_task_year_outcomes(db, timeline_request_id, source)` **for every source on every request, not only on a Celery redelivery** (`imagery.py:287-288`). That issues `DELETE FROM timeline_task_years …` (`year_ledger.py:195-217`) against a table that does not exist → `psycopg2.errors.UndefinedTable`. Nothing catches it — `record_year_outcome` and `clear_task_year_outcomes` carry no guard, deliberately, because a ledger row is meant to commit atomically with its snapshot. The task boundary (`timeline.py:1577-1601`) marks the request `failed` and re-raises, so the error contract holds and no raw 500 escapes; the feature simply does not work. **Every timeline request that reaches the worker fails at the first write, before any imagery, census or property fetch is attempted.** *Why nothing has broken yet:* zero `timeline_requests` rows have been created since the deploy at `2026-08-26T00:52Z` — 519 `complete`, 3 `failed`, 0 `queued`, 0 `processing`, latest `created_at` `2026-08-25 22:20:00Z`, database clock `2026-08-26 00:59:39Z`. That is the absence of arrivals, not the absence of the fault, and the worker log buffer holds no `UndefinedTable` line because the path has never been exercised. **The 184-parcel sweep this session was authorised to run would have exercised it 184 times.** **Closed, observed 2026-08-26T01:36Z.** `edc13db` deployed at `01:29Z`; `0011` applied for real (see X1); `timeline_task_years` exists with its full constraint/index set, 0 rows. Casualty check: zero `timeline_requests` created between the `00:52Z` deploy boundary and the `01:36Z` observation — the entire window this bug was live, across both the broken boot and the fixed one — so no request ever hit the missing table. Full addendum: `../2026-08-m4-ledger/GATE-STOP.md`. The M4 sweep is now runnable; running it was out of scope for the observe-only session that closed this row. |
| X3 | **Resolved (`edc13db`, 2026-08-26).** | `.github/workflows/deploy.yml` contains **no alembic step**, and `backend/tests/conftest.py` builds its schema as hand-written DDL against an in-memory SQLite engine (`conftest.py:33-223`). The migration directory is therefore never executed anywhere in the pipeline. The 522-test suite that ships with `0011` passes because `_create_test_tables()` creates its tables, not because the migration works. *Count corrected 2026-08-26: this row read 488 until now. 488 is the pre-ledger count at `fa3ea89`, per `../2026-08-m4-ledger/REPORT.md` §6 — "522 passed, 0 failed … up from 488 at `fa3ea89`"; `pytest --collect-only -q` at `ce307e35`, the SHA that shipped `0011` to production, collects 522. The correction does not change what this row argues: a suite that builds its own tables is no more a test of the migration at 522 than at 488.* This is the same hand-written-DDL fact M7 already records as an ORM/schema-drift risk; what M7 does not say is that it is also a **migration-execution** risk, and X1 is what that costs. Any fix for X1 whose test runs on SQLite or on `Base.metadata.create_all` is not a test of X1. **The `test` job gains a `postgis/postgis:16-3.4-alpine` service and `TEST_POSTGRES_URL`** (`.github/workflows/deploy.yml:56-96`) — PostGIS rather than plain Postgres because migration `0001` creates the extension. `tests/test_migrations_postgres.py` runs the real migration path against it: each test creates a throwaway database, migrates that, and drops it, so the database the URL names is never touched and a developer pointing it at their working database loses nothing. **Required, not merely present:** the file skips without a server, but `test_postgres_migration_tests_are_not_silently_skipped` fails when `CI` is set and the URL is not — verified by running the suite three ways (URL set, URL unset locally → 2 skipped, URL unset under `CI=true` → failed). **What is not fixed:** `conftest.py` still builds its schema as hand-written SQLite DDL, so M7's ORM/schema-drift half stands unchanged; what closes here is the migration-*execution* gap, which M7 never named. **One incidental defect found and fixed in the same file:** running alembic in-process ran `env.py`'s `fileConfig(config.config_file_name)`, which disables every existing logger and silently broke `caplog` for 10 later tests — the in-process `Config` is now built without an ini file, and the subprocesses (whose logging dies with them) still pass `-c`. |

## M3 build — per-source backfill reading the ledger (2026-08-26)

Five commits, `ae740cf` → this batch. Nothing pushed, nothing deployed, and
none of the three acceptance heals has run. Report `../2026-08-m3/REPORT.md`;
predictions, written before any run, `../2026-08-m3/PREDICTION.md`. Tracked
here rather than as numbered findings for the same reason the ops, geometry
and M4-sweep sections are: it changes the M3, M4, G1 and M9 rows, and this is
where the fix commits get cited.

| # | Status | Where it stands |
|---|---|---|
| Y1 | **Resolved, observed (`ae740cf`, `c98de1b`, 2026-08-26; deployed 2026-08-27T15:42Z).** Migration 0012 ran on boot (`Running upgrade 0011 -> 0012`, one machine; both machines' fresh-connection head check read `database=['0012'] scripts=['0012']`). Backfill matched the predicted 40 exactly: `SELECT status='partial'` = 40, all with ≥1 failed and ≥1 complete task; `origin`='user' on all 710 rows, all cardinality(sources)=6. Crawford County's own request (`b1392b23-63ad-46d2-b9ab-97cd09d61a2e`, parcel `6563dedf`) is among the 40 and its live status endpoint now returns `"status":"partial"` with the NAIP/Sentinel-2 failures and no error banner. Full detail: `../2026-08-m3/DEPLOY-WATCH.md`. | **A timeline request could read `complete` with failed task rows under it, and that is the state production was in.** `_run_timeline_inner` marked a request `failed` only when *every* task failed, and `complete` otherwise — so Crawford County parcel `6563dedf` reads `complete` while its NAIP and Sentinel-2 tasks both read `failed`, 33 years are lost, and the parcel serves **zero** NAIP and **zero** Sentinel-2 snapshots. `aggregate_request_status` now folds the task rows three ways: `complete` when nothing failed, **`partial`** when some failed and some did not, `failed` when all did. `skipped` is not a failure, and a request with no task rows stays `complete`. Migration 0012 widens `ck_timeline_requests_status` and backfills: **40 of production's 707 `complete` requests flip to `partial`**, 0 flip to `failed`, and the 3 already-`failed` rows are left alone (they are janitor-stranded runs, and promoting one to `partial` would make it reusable again and stop its parcel ever being re-run). Every reader of request status was checked and is listed in `../2026-08-m3/REPORT.md` §A4; see also the `partial` note under *Notes for future readers*. |
| Y2 | **Resolved (this batch, 2026-08-26; deployed 2026-08-27T15:42Z). First post-fix observation, 2026-08-27 — `../2026-08-m3/HEAL-2-crawford.md`:** `6563dedf`'s full-scope heal is the first request to hit the fixed flush on a total-loss source since deploy. Its Sentinel-2 task recorded **12 ledger rows, all `ok`** — the first `sentinel2` rows this parcel has ever had — confirming the flush fires on success too, not only on the every-year-failed branch the fix targeted; no total-loss case has recurred to exercise that branch live. | **A source that lost *every* year recorded nothing, while a source that lost *some* recorded everything.** Found while reading `6563dedf` for the M3 predictions: its Sentinel-2 task is `failed`, it serves no Sentinel-2 snapshots, and the ledger holds **zero** `sentinel2` rows for it — beside 16 recorded `failed` Landsat years and 17 recorded `failed` NAIP years from the same run. The chunked search branch stages each failed year in a `YearOutcomeLog` and then, when `failed_years == len(years)`, does `raise last_exc` **before any persist session opens**, so the whole staged log dies with the exception; the un-chunked branch already flushed before its raise. Landsat and Sentinel-2 are the two chunked sources and both were exposed; NAIP's whole-search failure is on the flushing branch, which is why its 17 rows exist. **This inverts what the ledger is for** — the instrument was silent exactly where the loss was total — and it defeats ledger-driven selection precisely on the worst case, since nothing can be selected that was never written. Fixed by flushing before the raise, with the reason at the site; delete-the-fix is `test_a_source_whose_every_year_failed_still_records_them`. **The fix cannot retro-record `6563dedf`'s twelve lost Sentinel-2 years** — they were never written and there is no history to recover them from, so that parcel needs a separate full-scope run and `../2026-08-m3/PREDICTION.md` P3 says so rather than predicting a recovery it cannot produce. **How many other parcels hold a `failed` task with no ledger rows under it was not measured.** |
| Y3 | **Resolved:** `bd03432`, 2026-08-26 — `imagery.attempted_group_keys(source)` plus `ledger.is_stale` (used inside `is_retryable`) exclude a group outside the current attempted set from selection under any flag; `ledger_gaps.py` reports it in a new `stale` bucket instead of hiding it; `--groups` added to `requeue_parcels.py` as separate operator scope. Corrected dry-run (read-only SQL against prod; not deployed): 140 parcels/140 groups, not 187/327 — `../2026-08-m3/PREDICTION.md` P2 addendum. Committed, **not deployed** as of 2026-08-26 — a mitigation that isn't running isn't mitigating; the deployed worker is still `b599c25`, pre-`ae740cf`. | **A group the code no longer attempts keeps its stale latest outcome forever, and is permanently "retryable" under a flag.** `e6afa9b` removed 1990 from `DECENNIAL_YEARS` because the endpoint never existed. A re-run therefore does not attempt 1990, writes no new ledger row for it, and the 187 `census_decennial`/`1990` rows reading `absent`/`api_no_data` from the pre-trim sweep stay the latest outcome indefinitely. Consequence, measured 18:15Z: `requeue_parcels.py --from-ledger --sources census_decennial --include-absent-api` selects **187 parcels and 327 groups**, not the 80 the tract-width trim can actually help — and it will select the same 187 on every future run, because nothing will ever overwrite a 1990 row. **The general shape is "the ledger has no way to say a group is retired",** and it will recur for any source whose attempted set shrinks. Two candidate remedies, neither chosen here: a `--groups` filter on `--from-ledger` (narrow, and it only hides the symptom), or a retirement marker the selection honours (correct, and it needs a decision about who writes it and when). Named in `../2026-08-m3/PREDICTION.md` P2 with its cost — 107 of the 187 parcels would spend ~9 Census API calls each and change nothing — so the run is not mistaken for a targeted one. |
| Y4 | **Resolved (`48b7fd8`).** *`partial` records it. The ledger half is not needed.* *Set by the reconcile, 2026-12-12. Earlier status follows.* **Scoped, not built — 2026-08-26.** | **Property is the one source with no ledger, and its axis is not time.** `_fetch_and_persist_property` fans out over exactly two feeds, `adapter.fetch_sales` and `adapter.fetch_permits`, and then **collapses them**: the task is marked `failed` only when `queries_failed == queries_attempted` across both, so **sales succeeding while permits fails entirely is recorded `complete`** — the M4 complete-with-zero shape, one level up from years. If property gets a ledger its `group_key` is the **feed**, not a period: `"sales"` and `"permits"`, with `WHOLE_SOURCE_GROUP_KEY` (`"*"`) for an adapter-level failure that precedes both — the same move topo already made. That would turn `requeue_empty_property.py`'s predicate into a ledger query like the other two, and would distinguish "this address genuinely has no permits" from "the permits endpoint was down", which is the distinction that script exists because we could not make. Not built: it needs its own vocabulary decision (`absent` wants a reason that is not `no_scenes`) and nothing in M3 depends on it. Until then `requeue_empty_property.py` remains the only heal whose subject has no ledger, which is why M3 had to teach its latest-request join about scope by hand. |
| Y5 | **Resolved (`b7c9cbb`, 2026-08-26).** | **`scripts/heal_tract_vintage_gaps.py` is deleted, not ported.** Its selection reconstructed the ledger in Python from a "2021 or 2023 present" proxy its own comment admitted stood in for "was this parcel ever fetched"; the ledger answers that with a fact. Its *dispatch* was the anti-pattern: it called `_fetch_census` in place against a **reused** request, so the old run's task row was mutated, its ledger rows were overwritten on `(task_id, group_key)` rather than added to, and the re-run left no trace that there had been two attempts. **That is why `attempts` was untrustworthy** — the design investigation measured 2,270 of 2,283 non-`ok` latest rows at `attempts = 1` — and deleting it is what makes the retry policy's `indeterminate` "retry once, then never" rule implementable, since every path now creates its own request. Grep: no reference remains in any `.py`, `.yml`, `.toml`, `.sh` or `.json`. One deliberate mention survives as a comment in `app/services/ledger.py`, naming it as the pattern that made `attempts` a lie. **Every mention of it elsewhere in this file is historical** — it no longer exists, and the sentences that propose it as a remedy (the Racebrook row under *To investigate*, the ops-audit and source-inventory references) are superseded by `requeue_parcels.py --from-ledger`. The audit documents that name it are frozen and stay as written. |
| Y6 | **Resolved (this batch, 2026-08-26).** | **Two tests `../2026-08-m3/REPORT.md` carried as "pre-existing, environment-only" failures are now decided, not footnoted.** `test_health.py::test_health_survives_missing_build_identity` asserts `Settings().git_sha == "unknown"`, but pydantic-settings reads `GIT_SHA` from the process environment, and `docker-compose.yml:32-36` deliberately bakes `GIT_SHA=dev` into every local image (Fly-build parity — the comment there says local images should report "dev"), so the assertion is one a compose container can never satisfy. `skipif(GIT_SHA == "dev", ...)` (`test_health.py:48`); CI's `test` job never sets `GIT_SHA` at all — only the later, separate `--build-arg GIT_SHA=${{ github.sha }}` step does (`.github/workflows/deploy.yml:222`) — so the test still runs, and passes, there and on a bare host. `test_workflow_pins.py::test_every_action_is_pinned_to_a_commit_sha` reads `.github/workflows/*.yml` via a path resolved from `__file__`, but the compose container only bind-mounts `./backend` and `./scripts` (`docker-compose.yml:56-58`), not the repo's `.github/`, so the directory is genuinely absent there. `skipif(not _WORKFLOWS.exists(), ...)` (`test_workflow_pins.py:15`), still resolved from `__file__` rather than the CWD, so it runs anywhere `.github/` exists — CI, a bare clone, or compose with the directory mounted in. Also added: `test_imagery_start_years_agree_with_the_timeline_task` (`test_ledger_selection.py`), asserting `imagery.attempted_group_keys`'s floor and `tasks/timeline.py`'s `_SOURCES` table agree on `IMAGERY_SOURCE_START_YEAR` for all three imagery sources — the last open thread from Y3's investigation comment. **Counts of record, run three ways:** compose (`docker compose exec api pytest`, `GIT_SHA=dev` baked) — 590 passed, 7 skipped, 0 failed; CI-equivalent (real Postgres, `.github/` mounted, `GIT_SHA` unset as CI's own test job leaves it) — **592 passed, 5 skipped, 0 failed — the count of record.** A bare-host run without any container could not be measured here: the host has no `pg_config`/libpq headers, so `psycopg2` fails to build outside a container, which is a pre-existing gap in what this environment can run, not a new finding — `docker-compose up` is this project's documented local stack. |

| Y7 | **Resolved — observed, `2190e57`/`1367302`/`07db132`, deployed and run 2026-08-27.** `same_deployed_sha` (`ledger.py`) gates `NEEDS_CLOUD_FLAG`/`NEEDS_ABSENT_API_FLAG` selection on the recording request's `deployed_sha` differing from the SHA now running; a `NULL` recorded SHA (every pre-`0013` row) counts as "changed", so the first post-deploy `--include-absent-api` run selected the current absent population once (127 groups, 78 parcels — exactly the prediction's Claim 2) and the second selected **zero** (Claim 3, exact). All 127 groups now carry `same_sha` in `ledger_gaps.py`. Prediction: `../2026-08-y7-y8/PREDICTION.md`. Scorecard, run and scored: `../2026-08-y7-y8/SCORECARD.md`. | `absent` groups are re-selected by every `--include-absent-api` run (76 today, HEAL-3 §4). Not a marker problem: "permanent" is the wrong concept — the 16 known-204 tracts became recoverable when the trim landed. Rule to implement: retry an `absent` group only if the deployed code has changed since it was recorded. Needs `deployed_sha` on `timeline_requests` (absent per `docs/audits/2026-08-m3-design/INVESTIGATION.md` §1c; `/api/v1/health` publishes it). Scheduled with Y8 as one migration, after the retry/ops batch. *2026-08-27: the worker deploy that carries this fix stalled after a partial CI run (API rolled, worker didn't) and needed a manual re-trigger before the observation heal could run safely — see `SCORECARD.md` §1, §6.1. The observation heal itself recovered zero rows (both target groups are still `absent/api_no_data` fleet-wide after the run) — Y7 doesn't claim recovery, only that the second dry-run stops re-paying for a group nothing has changed about, and that held.* |
| Y8 | **Resolved — observed, `2190e57`/`1367302`/`07db132`, deployed and run 2026-08-27.** `census_snapshots.updated_at` (migration 0013) is written on every upsert conflict, including an idempotent re-run with identical values — pinned by test, not incidental. Backfilled to `created_at` on migration (1574 rows, zero guessed). Prediction: `../2026-08-y7-y8/PREDICTION.md`. Scorecard, full row-level diff: `../2026-08-y7-y8/SCORECARD.md`. | `census_snapshots` has no `updated_at`, and its upsert rewrites values in place (386f3e3). Row-id checksums cannot prove 2010/2020 values were untouched by heal 3 (HEAL-3 §5); content checksums are recorded there as the interim diff source. Fix: one column, default `now()`, refreshed in the `ON CONFLICT DO UPDATE` set. Same migration as Y7. *2026-08-27: the interim method was exercised for the first time by the retry/ops scoring sweep and **held** — `decennial` 2010 `584fa0ed…38d0f` and 2020 `21d3aa8a…1cd6a` reproduce HEAL-3 §5.5 byte for byte, and every other dataset/year checksum is unchanged too, with zero census rows created. Two caveats the run surfaced, both arguing the column is still worth building: the fleet grew 187 → 189 parcels, so the comparison only works by restricting to rows created before heal 3's window — a step someone has to remember — and a checksum still cannot detect a write that rewrites a value to itself. `../2026-08-ops-batch/SWEEP-SCORECARD.md` §6.* **2026-08-27, first real production observation with the column live:** the census-scoped observation heal moved `updated_at` on exactly 575 rows — the 78 healed parcels' `{2010,2020} decennial × {2009,2012,2015,2018,2021,2023} acs5` rows, zero leakage outside that set, zero rows outside it left untouched. All 575 kept identical content checksums (Claim 6's idempotent-upsert case) and zero rows had a checksum change with `updated_at` unchanged (the falsifier, absent). `SCORECARD.md` §5.4.* |
| Y9 | **Resolved, `1367302`, 2026-08-27.** `requeue_parcels.py --sources` takes one comma-separated flag value instead of `nargs='+'`; a variadic `--sources` could consume a trailing positional parcel id as an invalid source. Delete-the-fix: `test_sources_does_not_swallow_a_trailing_parcel_id` (`backend/tests/test_requeue_parcels.py`), parametrized over both token orders. | **`--sources`'s `nargs='+'` can swallow a trailing positional.** Noted while reading `requeue_parcels.py` for HEAL-1 (`../2026-08-m3/HEAL-1-e513188c.md`, "nargs='+' on --sources greedily swallow the UUID") and HEAL-2; not fixed at the time because neither heal's actual invocation hit it (both passed a single source before the positional). Queued here rather than fixed inline, per the M3 build's own note. |

## Retry/ops batch — upstream errors that read as success (2026-08-27)

Five commits, `70437e6` → `6daf621`, plus this one. **Deployed
2026-08-27T18:29:57Z at `7807c4d`** (both machines confirmed, `/api/v1/health`
agreeing, `alembic_version=0012` with no migration in the batch), and **scored
by a full-fleet sweep the same day: `../2026-08-ops-batch/SWEEP-SCORECARD.md`.**
Report `../2026-08-ops-batch/REPORT.md`; the prediction for the first full sweep
after deploy, written before it, `../2026-08-ops-batch/PREDICTION.md`. Tracked
here for the same reason the ops, geometry, M4 and M3 sections are: it moves
the N1, N2, N4 and N5 rows above and the Adams row below, and this is where
the fix commits get cited.

The theme, and the thing to check any future client against: **an exhausted
retry is a failure, and a failure is never a smaller success.**

| # | Status | Where it stands |
|---|---|---|
| Z1 | **Resolved (`533bc3b`, 2026-08-27), deployed 2026-08-27T18:29Z at `7807c4d` — swept, retry unobserved: pending first 429.** The scoring sweep ran **79 ArcGIS queries** across Denver, DC and Adams and every one answered 200. Zero `"ArcGIS rate-limited; backing off"`, zero `ArcGISError`, zero error-level lines from `arcgis.py`. P-8 confirmed: Denver's `complete:0` count did not move and its one historical `failed` task did not recur. The 429 branch has never run in production. `../2026-08-ops-batch/SWEEP-SCORECARD.md` §5. | **`arcgis.py` had no 429 branch.** Esri acknowledges server-side rate limiting on hosted feature services with no published number (SOURCE-LANDSCAPE §0.2, §5.6); a 429 fell through the generic non-200 path and became an `ArcGISError` on the first try. Denver and Adams both run on hosted services, and R4/R5 would add traffic to the same client. Now: `Retry-After` capped at 20 s (Esri publishes no bound, and a longer sleep would spend the query's budget without asking again) or a jittered exponential backoff, up to 3 attempts, **inside** the caller's existing `timeout` rather than extending it — an attempt starts only while `spent + wait <= timeout` (`arcgis.py:110-143`). An unclearing 429 raises naming the status, so `_collect` counts a failed query rather than returning rows that were never fetched. |
| Z2 | **Resolved (`2c3f468`, 2026-08-27), deployed 2026-08-27T18:29Z at `7807c4d` — swept, and observed to change nothing, as predicted.** The scoring sweep ran **15 Socrata queries** against NYC's three 4x4 ids and all answered 200: `ipu4-2q9a` returned rows on 4 of 5 calls, `w2pb-icbu` and `usep-8jbt` on 1 of 5 each, nine zero-row responses, **zero 404s**. P-6 confirmed at its most-likely value of 0 — no NYC task moved from `complete:0` to a failed query. All three resource ids are live; the fix stays what it was written as, insurance against a future retirement rather than a diagnosis of a current one. `../2026-08-ops-batch/SWEEP-SCORECARD.md` §5. | **`socrata.py:73-78` answered a 404 with `[]`.** A retired or renamed 4x4 resource id — the ids are string constants in `county_adapters.py` — read as "this address has no records", `_collect` counted a success with no rows, and the property task completed with zero. Property has no per-year ledger (m3-design §6), so the task status is the whole record and nothing was left behind for a later reader to correct. Now a 404 raises like any other non-200. Grepped for the shape across all five county adapters, `arcgis.py` and `ckan.py`: this was the only status collapsed to an empty list in the property path (`../2026-08-ops-batch/REPORT.md` §4). |
| Z3 | **Resolved-observed (`48b7fd8`, 2026-08-27), deployed `fbdc2f7` 2026-08-27T23:17Z, scored `../2026-08-property-outcomes/SCORECARD.md` P-4 (2026-08-27T23:48Z).** All 11 Denver parcels re-ran `queries_run=2`, `queries_failed=0`, `status='complete'` — zero `partial` observed, and fleet-wide zero `complete` task shows `queries_failed>0`. The `partial` path itself (a task with some but not all queries failing) did not fire in this run — no 429s hit — so `partial`'s status-CHECK and aggregation logic are confirmed live-reachable (schema, `DEPLOY-WATCH.md`) but the branch itself remains unexercised by production traffic; that is unchanged from before this batch, not a gap this batch could close (P-4 predicted 0 `partial` as the most likely outcome, and that is what happened). A property task now has `partial`: `complete` means every query answered (zero rows included), `partial` means at least one failed and at least one did not, `failed` stays H4's all-failed rule (`tasks/timeline.py:1456`). `partial` was not on the task-level CHECK — 0012 added it to `timeline_requests` only — so migration 0014 adds it there and to `_TERMINAL_TASK_STATUSES`, and `queries_run`/`queries_failed` are written on every property task so the state is readable rather than inferred. **Request aggregation needed a change and did not already follow**: `aggregate_request_status` counted only `failed`, so a partial task would have landed in the `complete` bucket — the same defect one level up. It now folds `failed | partial` into the request's `partial`, while the request's `failed` still requires every task to be genuinely failed (`imagery.py:501-533`). `maybe_refetch_for_backfill` retries a partial property task for the same reason it retries a failed one. The pre-existing test that asserted `complete` on this shape was the defect written down as an expectation; it was rewritten and its reversion observed. `../2026-08-property-outcomes/REPORT.md` §4, `PREDICTION.md` P-4. | **A throttled query thins a property task that still says `complete`.** H4's rule fails a task only when *every* query fails (`tasks/timeline.py:1289-1302`), and there is no `partial` status for a property task — `partial` exists only at the request level. So a 429-exhausted query on Adams (1 query) correctly marks the task `failed`, but one on Denver (2 permit layers) with the other succeeding leaves `complete` with a silently thinner `items_found`; DC's 7 layers are weaker still. Both confirmed by test in `533bc3b`. Recorded rather than fixed because inventing a fourth task status is a design decision, not a retry fix. Z1 at least makes the failed query *counted*, so a future partial rule has something to read. |
| Z4 | **Resolved-observed (`48b7fd8`, 2026-08-27), deployed `fbdc2f7` 2026-08-27T23:17Z, scored `../2026-08-property-outcomes/SCORECARD.md` P-3 (2026-08-27T23:48Z).** All 7 DC parcels populated `rows_returned`/`rows_matched` live, `rows_returned >= rows_matched` on every row with zero exceptions, and four rows show the raw/matched split in the database rather than only the log line: `1300 4th St SE` 180→53, both `1600 Pennsylvania Ave NW` rows 15→10, and `2827 27th St NW` 1→0 — the last is exactly the parcel `PREDICTION.md` P-3 guessed as the likely carrier of a `>0/=0` row. The database now distinguishes "matched" from "returned" for every county, closing the gap this row named. Every property task now writes `rows_returned` and `rows_matched` (migration 0014), so "the LIKE pulled records in and the matcher rejected all of them" and "the portal returned nothing" are different rows. `rows_returned` is deliberately the count entering the matcher, not raw portal rows, so `rows_returned - rows_matched` is exactly the rejection count and nothing else — a raw-row count would have been a different, also-useful number that broke that subtraction. The `"Property events filtered"` log line stays; it is no longer the only record. DC's live `1 → 0` instance is the one `PREDICTION.md` P-3 expects to become visible first. `../2026-08-property-outcomes/REPORT.md` §3. | **"Rows returned, all rejected by the address matcher" is invisible in the database, for every county.** `_fetch_property` filters events by `is_address_match` after the adapters return, and `items_found` counts persisted events — so a broad `LIKE` that matched 40 records and kept none looks identical to a portal that returned nothing. The raw/matched split exists only in the worker log line `"Property events filtered"` (`tasks/timeline.py:1314-1321`). This is the one genuinely undistinguished case left in the property path after Z1 and Z2. *2026-08-27, read for the first time across a whole fleet sweep — 31 `"Property events filtered"` lines, and they do separate the two cases the database cannot. **Adams is no longer an instance of this row**: its `raw_count` is 0, and the portal check closed it as a jurisdiction gap rather than a matcher rejection (see the Adams entry under *To investigate*). DC shows both shapes in one run — `raw_count 180 → matched 53`, `15 → 10`, and once `1 → 0`, a task that would read `complete:0` with a row actually returned. NYC likewise, `234 → 100` and `100 → 25`. **So Z4 is not hypothetical: at least one task in this sweep persisted zero events out of a non-zero raw count**, and only the log says so. The line is doing its job; the defect is that it is the only place the split exists, and `fly logs` dropped ~3% of this run's stream. `../2026-08-ops-batch/SWEEP-SCORECARD.md` §5, §9.2.* |
| Z5 | **Accepted.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **Deferred — no row existed for it before now.** | **PC STAC search results are never cached.** ~43 Landsat + ~12 S2 year-chunks + 1 NAIP search per parcel per run, every run, cache nothing (SOURCE-LANDSCAPE §5.3; INVENTORY caching ledger). PC's maintainers call the search endpoint a shared resource with 503/504 under load and advise retry-with-backoff, which the search path already does (`timeline.py:97-135`); what the guidance implies and the code lacks is the caching. A Redis cache keyed on (collection, bbox-hash, year) with a 24 h TTL would cut re-run traffic to near zero. Dropped from this batch as a design question, not a retry fix — the TTL interacts with reconciliation and with how a heal decides a year is genuinely absent. **S/M.** This row exists so the item stops being orphaned in a research doc. *(2026-12-12) A cached search would let a requeue read an old "nothing there" as new.* |
| Z6 | **Resolved (`4275908`, 2026-08-27), committed, not yet deployed. Blast radius swept read-only, production, 2026-08-27: zero.** `_vintage_get_with_retry` (`geocoder.py`) gives `lookup_tract_at_vintage` the same policy N2 (`8a86fad`) gave `CensusFetcher`: `ReadTimeout`, `ConnectError` and `{500, 502, 503, 504}` retry up to 3 attempts with jittered backoff; a 4xx is terminal on the first attempt. More load-bearing than the retry itself: `_VintageTracts.tract_for` (`timeline.py:1003`) no longer catches an exhausted `GeocoderError` and falls back to the stored tract — it propagates, and the per-year loops in `_fetch_census_years` record `failed`/`<reason>` for that year (vintage and geocoder path in `detail`) and skip the fetch instead. Checked every `(parcel, dataset, year)` census row in production (1,574 rows, 756 distinct `(parcel, vintage)` geocoder calls, paced 0.6 s) against a fresh lookup at the same vintage today, including the sweep's own instance (parcel `64a47cd8-0ff6-4250-b02a-70cb1fbe2ec1`, tract `36061000900`): **zero mismatches**. The one ConnectError this batch met landed on a tract stable across every vintage the geocoder serves, so its fallback happened to be right — luck, not a property the old code guaranteed, which is why the fix stands regardless. `../2026-08-z6-vintage-lookup/REPORT.md`. | **Superseded — see the resolution cell.** The geocoder's vintage tract lookup had no retry for anything but `httpx.TimeoutException` (flat 1 s sleep); `ConnectError` and any 5xx raised on the first attempt. Its caller caught every `GeocoderError` unconditionally and silently substituted the stored tract, with no trace in the row or the ledger that the value came from a fallback rather than a resolved lookup — a wrong row the ledger reads as `ok`. Observed once, live, during the scoring sweep: an `httpx.ConnectError` at 18:55:14Z, degraded to the stored tract, and (per the resolution cell) that particular substitution was correct. Filed as N2's outlier — the census-path client the retry batch did not widen. `../2026-08-ops-batch/SWEEP-SCORECARD.md` §9.1. |
| Z7 | **Resolved:** `de8dab8` (CI) and `1de7041` (the scripts' `--require-sha`), 2026-12-25. **Deployed 2026-12-25**, runs #161 (`51866354998`, push of `cb07704`) and #162 (`51866804756`, push of `91058ad`). Both took their base from the previous run's head (`c1666cf`, then `cb07704`) and deployed the API and the worker only. Read after #162: `/api/v1/health` and both worker machines report `91058ad`; `857274c1e0ee68` is started and is not the standby. **Seen in real runs: the green-previous-run path only.** The red-run path, the manual run and the script gate's refusals have run only in tests. *Earlier deploy state follows.* **Committed, not pushed, not deployed.** The CI half takes effect at the push that carries it; the script half when the worker image is built from it. Not seen in a real run. `../2026-12-deploy-gaps/REPORT.md`. *Earlier status follows.* **New — open, not fixed.** | **Worker deploy lag, undetected by CI.** On 2026-08-27 the worker was three commits behind the API (`07db132` vs its prior image); caught by the Y7/Y8 gate's two-app SHA check (`docs/audits/2026-08-y7-y8/SCORECARD.md` §1), not by CI. Cause: `changes` (1c037f2) takes its diff base from the API's health SHA only, so a lagging worker never shows as "changed." Fix pending: base = the *older* of the API health SHA and the worker's `fly image show` GH_SHA (CI has `flyctl` authenticated for deploys). Until then, every gate keeps checking both apps. *Later (2026-11-02): Titiler half. The same API-health base drives the `titiler` filter: the push of `8c8e297` redeployed Titiler (v11, same digest) because `bac725c..8c8e297` holds a `fly.titiler.toml` edit already live since v10. Harmless that time. The reverse case is the hazard: `deploy-titiler` fails and `deploy-api` succeeds, and the next push drops the Titiler change. The proposed worker fix doesn't cover it, since Titiler has no `GH_SHA` label (`../2026-11-security/VERIFY-PUSH-8c8e297.md` note C).* *Later (2026-12-12): `--require-sha` in the requeue scripts also reads the API only, so it passes while the worker is stale (NV-37).* *Later (2026-12-12): a manual run also skips Titiler. Queue batch 10.* *Later (2026-12-25), the fix.* **The "fix pending" above was not built.** `changes` no longer reads the API's `/health`. Its base is the head of the previous Deploy run, and only if that run was a green push; a failed, cancelled, timed-out or manual previous run, or an unreadable run list, gives no base, and then every app deploys. A green run leaves every app matching its head, so no per-app SHA is needed, and Titiler is covered without one. The API's SHA is not kept as a fallback: a base older than an app's real state hides a revert of that app's config. A manual run with `force_deploy` now deploys Titiler too; one step, `resolve`, decides "everything". `--require-sha` reads the worker image the script is running in and refuses anywhere else (NV-37). **"Every gate keeps checking both apps" still stands**, for a new reason: the script gate reads one machine (DG-6). What the fix does not cover is in the section "Deploys that do not happen": DG-1, DG-5, DG-6, DG-7. |

Notes for future readers: a fallback that substitutes a plausible value for a
failed lookup is a silence — the ledger only records what the code admits
happened. `resolved or self._stored` inside a bare `except GeocoderError` is
indistinguishable, at the row and at the ledger, from a lookup that actually
succeeded; the tract this batch's one instance produced was right, but
nothing checked that it was, and Denver 41.11 (`4ce1822`) already proves a
point where the same substitution would have been wrong. The fix is not "add
a retry" — N2 and Z1 both already had retries before this row existed — it is
refusing to let an exhausted retry masquerade as success.

## Property outcomes batch (2026-08-27)

Z3, Z4 and the Adams jurisdiction row, fixed together because they are one
shape: a state the database could not tell from success. Migration 0014 adds
`queries_run`, `queries_failed`, `rows_returned`, `rows_matched` and
`coverage` to `timeline_request_tasks`, plus `partial` at the task level and a
nullable `items_found`. Property has no period key, so it writes no
`timeline_task_years` rows in any circumstance — the task row is its ledger,
which is why the counts land there. Full report:
`../2026-08-property-outcomes/REPORT.md`; predictions written before any run:
`../2026-08-property-outcomes/PREDICTION.md`.

| # | Status | Where it stands |
|---|---|---|
| AA1 | **New — resolved in the same batch (`1f7e398`, 2026-08-27).** | **The ORM named two constraints the database has never had.** `TimelineRequestTask.__table_args__` spelled them `ck_trt_source` and `ck_trt_status`; the server carries `ck_timeline_request_tasks_source` / `_status`, set by 0002. Found by running 0014, not by reading it: `alembic upgrade head` failed with `constraint "ck_trt_status" of relation "timeline_request_tasks" does not exist`. Every other table in the model uses the long form, so this one table was the outlier. The migration targets the real names and the ORM labels were corrected to match — metadata only, no DDL. **The general lesson is the one X1 already taught in a different key:** a name that only ever appears in code the database never executes is unverified until something executes it. Nothing else in `models/parcels.py` drifts — checked against `\d` output for every table this batch touched. |
| AA2 | **New — accepted risk, with the assumption recorded at the site.** | **The coverage gate reads a mailing city, not a jurisdiction.** `city_from_address` takes the second comma component of `normalized_address`, which is the Census geocoder's `matchedAddress` — a postal address. An unincorporated Adams parcel whose mail is addressed to Thornton, Northglenn, Westminster, Commerce City, Federal Heights, Aurora or Arvada will resolve to `not_covered` and never be queried. **Accepted because the failure is in the safe direction** — "we did not ask" rather than a fabricated "there is nothing here", which is the state this whole batch exists to remove — and because the alternative (a point-in-polygon test against municipal boundaries) needs a boundary layer, a fetch path and a cache that nothing else in the pipeline would use. The assumption is a comment on `AdamsCountyAdapter.NOT_COVERED_CITIES` (`county_adapters.py:312-373`), where anyone adding a city would act on it, and it states the evidence shape a new entry needs: a house-number band the layer holds nothing in. **Never observed** — the fleet holds one Adams parcel and it is genuinely in Thornton. Denver and Brighton are excluded from the list for exactly this reason, with geocoded evidence. **The gate reads a city parsed from the formatted address string (`city_from_address`); a city-level geocode like "Cupertino, California 95014" parses to None and fails open (P-2's pinned weak spot). The right source is the geocoder's structured `city` (Photon returns it on every hit) — one nullable column on `parcels` if it isn't stored — and after that, municipal boundaries (TIGER places, the census ingest pass). Neither is this batch.** **Observed live, 2026-08-27T23:48Z (`../2026-08-property-outcomes/SCORECARD.md` P-2): the Cupertino parcel's re-run property task resolved `coverage='covered'`, `queries_run=3`, `rows_returned=0`, `rows_matched=0` — the fail-open predicted here happened exactly as described, on the first live run under the deployed coverage gate.** |
| AA3 | **Accepted.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **New — open, not fixed; read-only finding from this batch.** | **The pipeline sends one street-name token and no suffix, so `LIKE` breadth — not `ST` vs `STREET` — is the real exposure.** `extract_search_terms` returns the house number and the first street-name word after an optional directional; `"12804 EMERSON ST"` goes out as `("12804", "EMERSON")`. Every adapter's pattern is suffix-agnostic and correct for that input (per-adapter table in `../2026-08-property-outcomes/REPORT.md` §7). The two genuine exposures are different: **ordinal stripping** turns `17TH` into `17`, so `"245 E 17TH ST"` queries Denver and DC as `LIKE '245 %17%'` and matches `1170`, `X17Y` and anything else with those digits (the rule is correct for NYC DOB, which stores `17`, which is why it exists); and a **multi-word street name** queries on its first word only — `"500 MARTIN LUTHER KING BLVD"` as `LIKE '500 %MARTIN%'`. Both are absorbed by the H5 address matcher, so they are noise rather than loss — and after Z4 that noise is *visible* as `rows_returned >> rows_matched` instead of invisible. **A fix** would pass the full normalized street line alongside the two terms and let each adapter tighten its own pattern where its column supports it. Not attempted: it changes what every adapter fetches, which this batch was explicitly scoped away from. **S.** *Later (2026-12-12): extra rows are harmless only when the cap is not reached. The cases where it is are FV-1, FV-3 and NV-17.* *Later (2026-12-25): of the three cap cases, FV-1, FV-3 and NV-17 are fixed in code (`db3410c`, `06d337c`, `84e6eef`), not pushed. The one-word search stays, and NV-17 makes some first words shorter (`E`, `AVENUE`), so breadth is still absorbed by the matcher and bounded only by the caps.* |
| AA4 | **Resolved, new parcels and existing rows.** **The 31 existing parcels were deleted in production on 2026-12-26T07:03Z, with their 14,345 rows: the owner's decision, run under the owner's authorization** with `scripts/delete_non_property_parcels.py` (`5241e7d`, deployed as `c78a5d6`). The dry run listed exactly the 31 and matched the delete's count; none was featured, seeded or in flight (`../2026-12-stored-addresses/WRITES.md`). Production holds no parcel without a house number, read 07:03Z. **For MCP `lookup_parcel`: there is no such row left to refuse, and none can be stored.** A bookmark to one of the 31 answers "Parcel not found". 656 scenes that only they served stay (SA-4). *Earlier status follows.* **Resolved for new parcels (`db5a6ed`).** **Deployed 2026-12-26T04:30Z as `1c65be3`.** **The existing rows are the owner's decision: 31 in production (SP-2).** *Earlier status follows.* **New — open, not fixed. Data quality, found by this batch's production read (2026-08-27).** | **City-level geocode accepted as a parcel.** `Cupertino, California 95014` is a fleet parcel with no street — a point that isn't a property, with every source run against it. Photon's `osm_value` distinguishes a city/town hit from an address; the geocode path does not check it. **Decide: gate at geocode** (reject non-address hits with a clear message), **flag the existing row, or delete it.** Not this batch — it is a geocode-path change, and this batch was scoped to the property path. Surfaced here because the coverage gate is the first thing that has to reason about such a row: `city_from_address` returns None for it and the gate fails open, which is the right default for an unreadable city and the wrong answer for a parcel that should not exist. **Note it under the MCP `lookup_parcel` design too** — a public tool must not return a city as a parcel. No committed MCP doc exists to annotate yet (the tool-description draft is uncommitted, per the census-decennial report §; ADR 0001 sequences the server after M3/M4), so this row is the placeholder that draft must pick up. **2026-09-11: that clause is now false — a committed MCP doc exists.** `../2026-09-mcp-preflight/PREFLIGHT.md` §6(c) picks this row up and establishes two things the draft could only assume. (i) **The Cupertino row did not arrive through the Census geocoder** — that endpoint does not match a bare city. It arrived through the autocomplete→reverse-geocode fallback: Photon's `osm_value` reaches `AutocompleteSuggestion.place_type` (`api/v1/geocode.py:137`) and stops there, because `GeocodeRequest` has no such field, so `POST /geocode` never sees it and `reverse_geocode` accepts the coordinates (`geocode.py:207-236`). **Gating at geocode therefore means gating the reverse fallback, not the forward call.** (ii) **A second, unrelated silent-`[0]` sits on the forward path**: `geocoder.py:254` takes `address_matches[0]` unconditionally, so a Census tie is resolved to its first entry and the count never reaches the caller (`GeocodeResult`, `geocoder.py:175-185`, has no field for it). Not reachable by MCP v1, which reads the database only — recorded because it is the same class of defect one level up. **The decision is still yours and still blocks `lookup_parcel`:** v1's minimum is whether the tool returns this row as a normal hit or refuses it as `not_a_parcel`, and the test available at HEAD is the structural one `city_from_address` already makes (`address_normalizer.py:124-132`). **S/M**, depending on which of the three options is chosen. *Later (2026-12-12): bare streets are accepted too. 7 of 51 local parcels have no house number. Queue batch 3.* *Later (2026-12-25): a Photon result with no house number and street is not offered, so its coordinates are never recorded as served and the reverse fallback answers 422. Hidden on the server, so both search boxes get it. Both Redis keys were renamed (`autocomplete:house:`, `served-house:`), so nothing cached or recorded before the deploy is honoured after it. The premise was checked against the code: the reverse fallback is the only path that stores a place with no house number, because the Census forward call matches address ranges only. For MCP `lookup_parcel`: no new row of this kind can be stored, and the 31 existing rows are what the tool must still refuse.* *Later (2026-12-25): the tool that deletes the existing rows is built, committed 2026-12-25 on branch `stored-addresses`, not merged, not pushed, not deployed (`5241e7d`). The 31 are unchanged until the owner runs it. Read 2026-12-26T05:29Z: none of the 31 is featured or seeded, none holds a property row, and they hold 14,345 rows in all. Section "Stored addresses".* |
| AA5 | **New — open, not fixed. Recorded 2026-09-11, from a question about which featured locations lack an adapter** (one does: Rodanthe, Dare County NC). | **0014's `no_adapter` shape is served for 4 of the 161 no-adapter parcels, and no property trigger can reach the other 157.** A page serves the property task on the parcel's latest full-scope request (`_find_reusable_request`, `imagery.py:183-205`). For 157 parcels in 109 counties, Rodanthe's featured page (`cf46ed63`) among them, that row was written before 0014 deployed, by the retry/ops sweep of 2026-08-27 (18:35–19:42Z, under `7807c4d`): `skipped`, `coverage` NULL, `items_found` 0. Only four rows fleet-wide carry `no_adapter` with NULL `items_found`, written 2026-08-31 → 2026-09-11 on parcels added since the sweep. **Cause:** 0014 has no backfill (`../2026-08-property-outcomes/REPORT.md` §2), and `maybe_refetch_for_backfill`'s property trigger only runs when the county has an adapter (`imagery.py:637-640`), the same short-circuit the Crawford entry under *To investigate* walks. So that report's deviation 4 (§10 item 4), which put NULL `items_found` on `no_adapter` for "the larger of the two populations", reaches new parcels only. **Cost:** cosmetic on the page. The task row reads "skipped" where a post-0014 row reads "not covered" (`ParcelInfo.tsx:35-50`), and the unsupported-county banner is computed from the adapter registry on each `/events` call (`events.py:63`), so it is right either way. A reader querying `coverage = 'no_adapter'` finds 4 of 161. Any full-scope run rewrites a parcel, and deploying an adapter for its county triggers one on the next page view. Read-only production probes, 2026-09-11: `../2026-09-served-property-rows/REPORT.md` §2. |
| AA6 | **New — open, not fixed. Found 2026-09-11 while sizing AA5.** | **The scoring requeue's results are recorded but not served. All 32 requeued pages still read their pre-0014 property row, and the five parcels it resolved `not_covered` still show `complete`, "0 items".** SCORECARD.md's one write was `requeue_parcels.py <32 ids> --sources property` (2026-08-27T23:48Z). `--sources` creates property-scoped `heal` requests (`requeue_parcels.py:468-470`), and `_find_reusable_request` never serves a scoped request, deliberately (the M3 entry under *Deferred, not accepted*; *Notes for future readers*). So all 32 pages still serve the full-scope request the retry/ops sweep created that afternoon (18:35–19:32Z, under `7807c4d`): property `complete`, with `coverage` and `queries_run` NULL. For the 27 covered parcels the served `items_found` equals the requeue's, so the page reads the same. **For the five resolved `not_covered`** (Adams `ebe38b44`; Santa Clara `099336a2`, `7f8bd819`, `b7c0f9aa`, `f247edea`), the task row reads "0 items" (`ParcelInfo.tsx:35-50`), and `NotCoveredBanner` never renders because `ParcelInfo.tsx:299` passes the served task's NULL `coverage` to `DemographicsPanel.tsx:171`. That is the conflation the batch existed to remove, on exactly the parcels it resolved. The one adapter-county page that does serve `not_covered` is `e4146d5f`, from a full-scope request of 2026-09-03, so the gate works whenever its row is the one served. **Nothing self-running converges them:** the served task is `complete`, which the property trigger never retries (`imagery.py:661`). SCORECARD.md scored the rows the requeue wrote, which are right, and never claims the pages changed, so nothing in it is false. **The remedy is the owner's**, either a write or a design change: a full-scope requeue of the 32 (prediction first), or changing which request's task rows the page reads. Read-only production probes, 2026-09-11: `../2026-09-served-property-rows/REPORT.md` §3. |

## Imagery normalization — steps 1 and 2 (2026-08-28)

First two of the four additive steps in
`../../adr/0001-imagery-normalization.md`, which moved Proposed →
**Accepted** in this batch with a dated amendment. **Step 1 is done in
production; step 2 is built and swept LOCALLY and is not deployed.** Steps 3
(read cutover) and 4 (retirement) are not started. Step 2's report is
`../2026-08-normalization/STEP2-REPORT.md` with `.../PREDICTION-STEP2.md`.

*2026-08-29: the sentence above is now false and is left as written per the
frozen-record rule. **Step 2 is deployed (`efa4c63`, built 03:37:25Z) and has
been swept over all 189 production parcels**, staged as a 30-parcel pilot and
then the remaining 159. Parity is 0 in both directions over 12,884 groups,
duplicates 0 of both kinds, dangling references 0, and the sweep wrote 7 rows.
**Step 3 is unblocked** — see NORM-1's 2026-08-29 addendum for the reasoning
and its one qualification. Report:
`../2026-08-normalization/STEP2-PROD-REPORT.md`; prediction, both halves
committed before the stage each predicts:
`../2026-08-normalization/PREDICTION-STEP2-PROD.md`.*

*2026-08-29, later: **step 3 is built and run LOCALLY, and is NOT deployed.**
The five serving reads (`STEP1-REPORT.md` §7's inventory, minus the
reconciler's own diff pull, which stays until step 4) now read `parcel_scenes`
joined to `scenes`, and the old reads are deleted — no feature flag, because
rollback is reverting the deploy and a flag would have to keep the old path
alive. Authorized by a field-by-field parity run made while both paths were
alive: 3,082 rows on each, eleven of twelve fields exactly equal on every row,
the old-id/new-id mapping a bijection over 12,373 pairs, and 12 divergences of
one class (NORM-18). **Production still serves from `imagery_snapshots` and
reads neither new table.** The production sequence is not "deploy HEAD" —
`STEP3-REPORT.md` §9. Report: `../2026-08-normalization/STEP3-REPORT.md`;
prediction, committed before the run it scores and carrying its own disclosure
that it was not blind: `../2026-08-normalization/PREDICTION-STEP3.md`; capture:
`../2026-08-normalization/step3-parity-local.md`.*

*2026-08-29, later still: **step 3 is DEPLOYED. Production serves from
`parcel_scenes` joined to `scenes`.** Two deploys, because the harness needs
both paths alive: Deploy A `c96dbf8` (not the prescribed `160e7ba` — NORM-21),
then the harness read-only against production, then Deploy B `18ddb8e`.
**189 parcels, 12,884 rows on each path, 52,488 comparisons, 0 divergences of
every class**, the item-fact table empty, and the prediction — committed
before the run and unedited — confirmed on 13 of 13 scorable quantities.
All 141 served ids smoked across two parcels resolve in `parcel_scenes` and
**0** in `imagery_snapshots`. **The cooling period for step 4 starts at
2026-08-29T06:41:47.270470Z**, baseline committed as
`../2026-08-normalization/reads-t0.json`. Two findings, neither of them
parity: NORM-21 (a commit prescribed for deployment was never tested at that
commit) and NORM-22 (a deploy empties the SAS token cache, and the request
path's 2 s budget cannot absorb the re-mint — NORM-16's G4 chain, observed).
Report: `../2026-08-normalization/STEP3-PROD-REPORT.md`; capture:
`../2026-08-normalization/parity-prod.md`.*
Step 1's report: `../2026-08-normalization/STEP1-REPORT.md`; prediction written before
the run and scored after: `../2026-08-normalization/PREDICTION-STEP1.md`;
pre-flight: `../2026-08-normalization-pre/VERIFICATION.md`.

| # | Status | Where it stands |
|---|---|---|
| NORM-1 | **ALL FOUR STEPS ARE DEPLOYED. `imagery_snapshots` NO LONGER EXISTS. THE ADR IS CLOSED.** *(**2026-09-07T03:23:59Z: migration 0019 applied in production and dropped the table.** Deployed as `bac725c5a7d196a8cd8c7aa4f6da84c7bb063bda`, built 03:23:17Z, carrying `cb088f8` — verified an ancestor by `git merge-base --is-ancestor`. Gates: health SHA == the pushed head; `GH_SHA=bac725c…` on **all four** machines of both apps (process start verified from `/proc` on the three that are running — the standby worker is `stopped`, so it is label-verified only, F-DROP-2); `alembic_version` **`0019`**, which is 0019's actual revision id read from `backend/alembic/versions/0019_drop_imagery_snapshots.py:65`; the deployed `app/`+`scripts/` byte-identical to the repo by sha256. **Absence proved three ways:** `to_regclass('public.imagery_snapshots')` → NULL; `pg_class`/`pg_index`/`pg_constraint` on the name → **zero rows each**, so the table, both indexes, the CHECK and the unique constraint are all gone; `pg_stat_user_tables` lists eleven relations and not this one. **The cooling span closed at 8 days 3 h 16 m 40 s (t0 2026-08-29T23:11:57Z → the owner's closing pre-drop reading 2026-09-07T02:28:37Z) with `imagery_snapshots` at +0 on all seven counters**, `n_live_tup` 12,884, `stats_reset` NULL at every reading — against `parcel_scenes` +19,114 and `scenes` +50,878 index scans and 278 new rows over the same window. **Migration hygiene:** 0019 ran once under `pg_advisory_xact_lock`; the second API machine booted 23 s later, took the same lock, found itself at head and printed **no `Running upgrade` line** — the designed behaviour, and the evidence is its silence. 0018's `ck_scenes_footprint_valid` is still present and `convalidated` in `pg_constraint`. **Serving unaffected:** `/featured`, `/featured/{slug}`, two parcel listings (mosaic cardinality 13 stored ids → 13 URLs), the `/stac` callback and a rendered 157 KB Landsat tile — all **200**; a parcel created *inside* the cooling span (2026-09-06T16:09:03Z) serves its 63 rows cleanly. 7 of 7 invariants at 0; landsat **43 × 192**; totals 192 / 6,743 / 13,082. No 5xx at or after the deploy on either app. **Zero production writes by the verifying session.** `../2026-08-normalization/STEP4-DROP-REPORT.md`.)* *(Superseded status, kept for the record — **STEPS 1–3 ARE DEPLOYED AND DONE; STEP 4's DEPLOY-1 (THE CODE CUTOVER) IS DEPLOYED AND SWEPT; STEP 4's DEPLOY-2 (THE DROP) IS BUILT, LOCAL AND UNPUSHED**, true when written 2026-08-29 and superseded 2026-09-07T03:23:59Z.)* *(**2026-08-29T23:04:25Z: `03867c4` deployed as a prefix push** — the cutover `329a8a6`, the probe helper `41f7e76` and migration 0018's footprint CHECK `03867c4` — deliberately **not** carrying migration 0019. Six gates verified at artifact level before anything ran: health SHA and `GH_SHA` on all four machines, `alembic_version` **0018**, `ck_scenes_footprint_valid` present and `convalidated`, **`imagery_snapshots` still present with 12,884 rows** (the gate proving the prefix push worked), process starts postdating the build, and the deployed `app/`+`scripts/` **byte-identical to the repo** by sha256. A staged 189-parcel sweep followed (30-parcel pilot, then 159, both detached, both exit 0): **`imagery_snapshots` +0 on all seven counters** while `parcel_scenes` took +15,925 and `scenes` +42,614 index scans; 7 of 7 invariants at 0; landsat conserved 43 × 189; 756/756 tasks with **one** transaction each; 12,880 `ok` + 4 `stac_403` `failed` = exactly 12,884 groups. Prediction `1e8f133` committed before the pilot, scored after, neither half edited: **25 scoreable, 25 confirmed, 0 deviations, 0 falsified.** **The cooling span is RUNNING from 2026-08-29T23:11:57Z**; see "Step 4's deploy-2 gate". `../2026-08-normalization/STEP4-PROD-REPORT.md`.)* *(Superseded status, kept for the record — **STEP 4 IS BUILT LOCALLY AND NOT DEPLOYED**, 2026-08-29, step 4: `imagery_snapshots` is removed from every code path — `329a8a6` deletes `upsert_imagery_snapshot`, the ORM model, the step-3 measurement hook and the reconciler's read of it, and `tests/test_no_imagery_snapshots_references.py` pins that no file under `app/` or `scripts/` names the table. Migration 0019 (`cb088f8`) drops it and **ships alone**, gated on a production cooling span; STATUS.md's "Step 4's deploy-2 gate" section carries the five conditions. **The statements below about the dual-write continuing and the reconciler still reading the old table are dated records of steps 2 and 3.** They stopped being true of the repo at `329a8a6` and — **as of 2026-08-29T23:04:25Z — of production**, which now runs deploy-1. They are kept because they describe the state each earlier prediction was scored against. `../2026-08-normalization/STEP4-REPORT.md`.)* *(Superseded status, kept for the record — **New — built, run locally, then RUN AGAINST PRODUCTION on 2026-08-28. Prediction scored twice, every line confirmed both times.**)* | **`scenes` and `parcel_scenes` exist and are filled from `imagery_snapshots`, locally and in production.** Migration 0015 (`822faca`) is pure DDL; ORM models and the mirrored SQLite test DDL are `0fc0f64`; `scripts/backfill_scenes.py` is `b3f8e94`; tests `382329e`. Locally: 2,945 snapshot rows → **1,262 scenes** (1,174 catalogued + 88 synthesized) and **2,945 parcel_scenes** (`ea98325` predicted, `d13026e` scored). **Production, 2026-08-28:** 0015 was deployed and applied ahead of the run (alembic head `0015`, both apps on `GH_SHA=4de5728`), and `--execute` ran **once** at 17:05:22–17:15 UTC → **6,661 scenes** (6,156 from distinct `(stac_collection, stac_item_id)` + 505 synthesized from mosaic URLs) and **12,884 parcel_scenes** over 189 parcels. Predicted `93ee2ff` *before* the write; **every line confirmed, no deviations**. `imagery_snapshots` unchanged at 12,884/6,156; 0 duplicate groups; 0 non-NULL `footprint`; 0 non-NULL `selected_by`; 613 mosaic references over 576 rows matching the source table exactly, none dangling. Idempotence observed, not asserted: the immediate re-run plans the identical 6,661/505/12,884 and writes **0**. Report `../2026-08-normalization/STEP1-PROD-REPORT.md`; captures `prod-backfill-dryrun.txt`, `prod-backfill-run.txt` (truncated — NORM-8), `prod-backfill-recheck.txt`. **No read path moved and `reconcile_source_snapshots` is unmodified — nothing in production reads either new table yet**; steps 2 and 3 own that.  **2026-08-28, later the same day: STEP 2 IS BUILT AND SWEPT LOCALLY. Not deployed.** `reconcile_source_snapshots` now writes both shapes in one transaction (`9526805`): a `scenes` row per selected item, insert-only on `(collection, item_id)` and **including every NAIP mosaic tile as a first-class scene with its own footprint**, plus the `parcel_scenes` row for its group, with deletions mirrored under the same rules — absent-group rule included. Pipeline-written rows carry `provenance = 'selection'` (migration 0017, `61d486b`, pure DDL, upgrade/downgrade round-tripped): a fourth value rather than a widened `'snapshot'`, because `provenance = 'snapshot'` is NORM-7's live footprint-queue definition and a `'selection'` row has a footprint from birth. Tests `17c488e` — twelve tests, **fourteen mutations applied and reverted, all fourteen fail their covering test**; suite 703 passed / 7 skipped; ruff and mypy clean. **Local sweep, 43 parcels, 3,373 fresh ledger rows: parity 0 violations in both directions over 3,082 rows**, duplicate groups 0, duplicate `(collection, item_id)` **0** (the first live evidence for the NORM-7 argument, previously an argument from the code), dangling mosaic references 0, `mosaic_url` still 0, 176 of 176 references resolving to a scene whose `cog_url` is a member of the same group's `additional_cog_urls`. Predicted `fa0840e` before the sweep, scored `d9e5587`: nine of eleven confirmed, one unpredicted, one deviation of scope (NORM-12). **No read path moved**; the six sites in STEP1-REPORT §7 are untouched and the suite passes with zero changes to them. `../2026-08-normalization/STEP2-REPORT.md`. **2026-08-29: STEP 2 IS DEPLOYED AND SWEPT IN PRODUCTION.** Deployed as `efa4c63` (health sha, built 03:37:25Z; `GH_SHA` matching on all four machines of both apps; `alembic_version` = `0017`; `ck_scenes_provenance` queried, not assumed, to admit `'selection'`). Swept over **all 189 parcels** via `scripts/requeue_parcels.py --require-sha efa4c63 --sources naip,landsat,sentinel2,usgs_topo`, run detached with output to an on-machine file (F5/NORM-8), staged as a **30-parcel pilot** (03:50:36–03:59:29Z) behind a parity gate and then the remaining **159** (04:02:47–04:50:09Z). **189 requests and 756 tasks complete, 0 failed, 0 unreached, exit 0 on both invocations.** **Parity 0 violations in both directions over 12,884 groups**; duplicate `(parcel_id, source, group_key)` 0 in both tables; **duplicate `(collection, item_id)` 0** — the first live test of NORM-7's collision class against a `scenes` table the enrichment prepared, previously an argument from the code; dangling mosaic references 0; `mosaic_url` still 0; **613 of 613** mosaic references resolving to a scene whose `cog_url` is in the same group's `additional_cog_urls`. **The sweep wrote 7 rows**: 7 changed selections, all Sentinel-2 `2026` recency, resolving to 3 distinct items of which 2 were new `scenes` rows (`provenance = 'selection'`, both with an `ST_Polygon` footprint from birth) and 1 was already held — 7 lookups, 2 inserts, 5 hits. `scenes` 6,661 → **6,663**; `imagery_snapshots` and `parcel_scenes` both **12,884 before and after**, so the 7 superseded rows were deleted and the 7 selections updated in place (STEP2-REPORT §1e case 1), with 7 matching `Replaced superseded imagery snapshots` log lines. Landsat exactly conserved at 8,127 = 189 × 43. Insert-only checked over the whole 505-row `enriched` population rather than a 3-row sample: digest `d17c4eee14c2155cb4e4528b265f87ab` identical after the pilot and after the remainder, `max(fetched_at)` still 2026-08-27. Predicted `7770e5e` before the pilot and `fb120b8` before the remainder, neither edited: **19 quantities confirmed, 7 falsified — every one of the 7 a volume estimate, all downstream of one churn forecast that was wrong by ~35× (NORM-15).** **No read path moved and nothing in production reads either table yet**; step 3 is unblocked with the qualification that the insert path was exercised exactly twice in production (NORM-17). `../2026-08-normalization/STEP2-PROD-REPORT.md`.  **2026-08-29, later the same day: STEP 3 IS BUILT AND RUN LOCALLY. NOT DEPLOYED — production still serves from `imagery_snapshots` and reads neither new table.** Five serving reads moved to `parcel_scenes` joined to `scenes`: `get_served_scenes` (listing endpoint + preview renderer), `get_served_scene_by_id` (Titiler `/stac` callback, tile proxy, `/warmup`), `count_served_scenes` (`items_found`), `served_scene_bounds` (`/featured`, moved out of the route handler into the service), and `parcels_serving_source` (`revalidate_landsat.py`). The old three service reads and `featured._snapshot_ids_for_parcels` are **deleted** (`b1acf9a`); `ImagerySnapshotRow` is `ServedSceneRow`, same field set. **The sixth site in `STEP1-REPORT.md` §7 deliberately did not move** — `reconcile_source_snapshots`' existing-rows pull still reads the old table, because dual-write continues until step 4 — so this batch's delete-the-fix standard is *no SERVING path touches `imagery_snapshots`*, and step 4 inherits *no code does*; that scoping is written into `tests/test_read_cutover.py`'s docstring rather than left to be re-derived. **No feature flag**, recorded as a decision: rollback is reverting the deploy (CI deploys on push, health reports the sha), and a flag would have to keep the old serving path alive, which is the one thing the delete-the-fix standard forbids. **Evidence: `scripts/compare_read_paths.py` (`0181c54`), built and run while BOTH paths were alive** — rows joined on `(source, group_key)`, twelve fields compared per pair, `id` excluded and checked as a bijection instead, read-only by `default_transaction_read_only` (committed, so it covers the transactions that follow; verified by an `UPDATE` raising `ReadOnlySqlTransaction`). **Local run over 45 parcels: 3,082 rows on each path, 12,560 comparisons, eleven of twelve fields exactly equal on every row** — `additional_cog_urls` included, 148 mosaic rows reconstructed from `mosaic_scene_ids` in array order with no dangling reference — **the id mapping a bijection over 12,373 pairs resolving to exactly 3,082 distinct ids each way**, and 0 of every structural class (`missing_from_*`, duplicate groups, `id_map_*`, `row_absent`, `count`, `featured`, `revalidate_landsat`, `row_order`). **12 divergences, all `resolution_m`, all three rows of one parcel — NORM-18.** Predicted `dad8502` before the scored run and scored `160e7ba`: **19 of 19 confirmed, no unpredicted class** — with the disclosure, written into the prediction's own §0 rather than discovered later, that **the harness had already been run twice during development, so the prediction was not blind**; what it scores is reproducibility and completeness, not foresight. Tests `33d952a`/`b1acf9a`: ten tests whose fixture seeds rows present on one side only in both directions, plus a shape freeze against `tests/fixtures/step3_served_shape.json` captured from the OLD path in the commit before the deletion. **Four mutations applied and reverted** — all five reads restored and aliased back (8 of 9 site tests fail), mosaic ids resolved without array order (the order test alone), one field dropped from the row mapping (the shape freeze alone), the measurement hook removed (its own test alone). Suite 711 passed / 7 skipped; ruff and mypy clean; all five surfaces smoked against the local stack with the old reads gone. **Four existing tests were themselves findings** and are fixed here (NORM-20): they seeded `imagery_snapshots` and asserted on a serving read, so they had been proving which table the fixture wrote rather than the behaviour. `../2026-08-normalization/STEP3-REPORT.md`.  **2026-08-29, later the same day: STEP 3 IS DEPLOYED. PRODUCTION NOW SERVES FROM `parcel_scenes` JOINED TO `scenes`.** Two deploys, because the harness needs both paths alive. **Deploy A `c96dbf8`** (health sha, built 06:08:28Z; `GH_SHA` matching on all four machines of both apps; `alembic_version` `0017`) — **not the prescribed `160e7ba`**, which CI's script-logging guard rejected because the harness never called `configure_script_logging()` and the guard had only ever run at head, where the cutover had already deleted the harness (NORM-21). **The harness then ran against production**, read-only (`default_transaction_read_only` committed, re-proved independently by this session with an `UPDATE … WHERE false` on every probe) and detached to an on-machine file per NORM-8, 06:17–06:32Z: **189 parcels, 12,884 rows on each path, 52,488 comparisons, 51,725 id pairs resolving to exactly 12,884 distinct old ids and 12,884 distinct new ids — and 0 divergences of every class**, the item-fact disagreement table **empty**, 76 same-date reorderings with `row_order` divergences 0. Predicted `6934770` before the run and scored `18ddb8e`: **13 of 13 scorable quantities confirmed, no unpredicted class**, with PP4's 51,725 id pairs *derived from the harness's control flow* (3 × 12,884 sites plus 12,884 + 189 for the two date windows, on the prediction that exactly one row per parcel shares its midpoint capture date) landing exactly. **PP14, the exit code, is scored UNOBSERVED rather than confirmed** — the `setsid nohup` launch that protects a long run from a killed client also discards `$?`, so 0 is an inference from the code and the artifact, not a reading (NORM-8 addendum; fix is `; echo $? > /tmp/<name>.rc`). **Deploy B `18ddb8e`** (health sha, built 06:37:11Z; `b1acf9a` verified an ancestor by `git merge-base --is-ancestor`; `GH_SHA` matching on all four machines). **Post-cutover smoke, all read-only:** `/featured`, `/featured/{slug}`, two parcel listings and a NAIP tile all **200**; **all 141 served ids over two parcels resolve in `parcel_scenes` and 0 in `imagery_snapshots`** — the delete-the-fix standard observed at the serving surface rather than asserted; a NAIP-mosaic parcel's 10 mosaic rows matched `cardinality(mosaic_scene_ids)` element for element with 0 mismatches and 0 unresolved; the Titiler `/stac` callback exercised end to end on a new id. **One 502 on a Landsat tile 2m42s after the deploy — NORM-22, and it is NOT the cutover** (the id resolved, the same id returned 200 on retry, and the stack ends in PC's 429 in untouched code). **No serving path reads `imagery_snapshots` any more**; its only remaining reader is `reconcile_source_snapshots.existing_rows`, which step 4 owns. `../2026-08-normalization/STEP3-PROD-REPORT.md`. |
| NORM-2 | **New — resolved in the same batch. Local-only; production was already correct.** | **The local database's 269 duplicate `(parcel_id, source, group_key)` groups are gone.** VERIFICATION item 6b measured 269 across 43 parcels (266 sentinel2, 3 naip) — the state of a dev database that had never been swept under the G8 quarter→year regrouping production got on 2026-08-25. A full imagery re-queue of all 43 parcels took it to **4**, and a ledger-selected retry of the failures took it to **0**. The backfill refuses to run while any exist, so this was a precondition, not a cleanup. |
| NORM-3 | **New — mechanism, resolved by design in this batch.** | **A sweep cannot repair a duplicate group in a period whose re-fetch failed.** The 4 groups surviving the first local sweep were each a `failed`/`stac_403` year in that same sweep's ledger: Planetary Computer rate-limited the year-chunk search, so the run selected nothing for that period and `reconcile_source_snapshots` — which by design never deletes an *absent* group — had nothing to collapse against. Not a reconciliation defect and not silent: the M4 ledger named all four, and `requeue_parcels.py --from-ledger` cleared them. **The general shape:** duplicate-group counts measured after a sweep are only as complete as that sweep's upstream success rate, so the ledger must be read alongside them. Written down because the production step-1 backfill will make the same measurement.  **2026-08-29: the strongest form of this reading has now been produced, in production.** The step-2 sweep covered **all 189 parcels / 12,884 groups** and the ledger for its window carries **14,770 rows and 0 `failed`**, so the parity and duplicate zeroes measured over it rest on nothing unretried — neither database had managed that before (the local step-2 sweep's zero rested on 2 unretried `stac_403` groups; the 2026-08-26 production sweep's on 34 `read_timeout` groups, all on one parcel, which this sweep re-covered as `ok`). The 9 non-`ok` non-`absent` rows are `indeterminate` truncation markers (NAIP item cap ×7, TNM row cap ×2) on three parcels deliberately included in the pilot; under the absent-group rule they cost no row in either table. **A separate instrument problem surfaced while doing this and is worth the sentence:** the prompt's "last 24 h" ledger window returned an *empty set*, because the fleet is swept every day or two and the last sweep was ~30 h old — a fixed-width window over an event-driven ledger reports nothing whenever the gap exceeds the width, and "no rows" reads like "no failures". **Read the ledger per-sweep** (group by its own `created_at` day, or by request), not per fixed interval. `../2026-08-normalization/STEP2-PROD-REPORT.md` §5.5, F-PROD-4. *Later (2026-12-12): the retry helps only a temporary failure. A scene gone for good stays served. Deferred until a served card's ledger says `validation_failed` (NV-16).* |
| NORM-4 | **RESOLVED everywhere 2026-08-28 (`f446c11`). The population this finding is about no longer exists.** | **A NAIP tile URL does not reliably yield its STAC item id, so 88 local and **505 production** `scenes` rows carry a candidate id rather than a catalogued one.** *(2026-08-28: the earlier "540" counted `additional_cog_urls` entries; the distinct-URL population Phase B synthesizes from is 505 of 578, and the production run wrote exactly 505 such rows — all NAIP, all with NULL `footprint` and NULL `resolution_m`.)* The ADR assumed the filename *is* the item id. Measured across 312 local NAIP rows: it matches in 99, is a proper prefix in 204 more (the id carries a trailing publication date the filename omits), and in 8 is neither (`_.6_` / `_.5_` in the id vs `_h_` in the filename). Capture date is unaffected — it is the first date field either way. **Mitigated, not fixed**, by a `provenance` column on `scenes` (`'snapshot'` \| `'mosaic_url'`) that the ADR's schema block does not list; `WHERE provenance = 'mosaic_url'` is the work queue for a later pass that fetches the real items and fills `footprint`. **`footprint IS NULL` cannot serve as that flag** — `imagery_snapshots` holds no item geometry at all, so every step-1 row has a NULL footprint — and a "does a snapshot row carry this id" query would stop working at step 4. **Until that pass runs, nothing may treat a `mosaic_url` row's `item_id` as a catalogued identifier.**  **2026-08-28, later the same day: the enrichment pass ran locally and the local half of this population no longer exists** — all 88 local `mosaic_url` rows now carry catalogued ids and real footprints (`provenance = 'enriched'`, NORM-7 below). **Production's 505 rows are unchanged and this finding stands there in full.**  **Resolved: `f446c11`, 2026-08-28.** The production enrichment run enriched all 505 rows in place — 196 of the candidate ids turned out to be the catalogued id and 309 were corrected by search, 0 unmatched, 0 errors. **No `scenes` row anywhere now carries a URL-derived candidate id**: `provenance = 'mosaic_url'` returns 0 rows in production as of 22:30:08Z. The measurement that produced this finding stands as written; what changed is that nothing depends on it any more. Third independent measurement of the id/filename relationship, for the record: 196 of 505 exact (38.8%), against F1's 31.7% over 312 snapshot rows and the local queue's 35.2% over 88 — close enough across three different populations to support F1's claim that this is a property of the catalogued vintage rather than of how Plotline used the tile. `../2026-08-normalization/ENRICH-PROD-REPORT-2.md` |
| NORM-5 | **Closed, kept as notes.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **New — open, not fixed; noted for step 3.** | **`INVESTIGATION.md §8` is not an `imagery_snapshots` read-site enumeration**, and no section of that document is. VERIFICATION item 3 derived the list fresh (20 call sites; six in production code) and STEP1-REPORT.md carries it forward verbatim so step 3's session inherits it rather than re-deriving it a third time. The ADR's Costs section still cites §8; left as written per the frozen-record rule, corrected in the amendment. |
| NORM-6 | **Open, as before.** *Earlier status follows.* **Pre-existing, restated — open. Out of scope for normalization, but normalization propagates it.** | **Four local parcels look like two real-world locations geocoded twice** ("11775 Wadsworth Blvd" / "…Boulevard", "4800 Telluride St" / "…Street", plus two South Lemay Avenue rows), first flagged in VERIFICATION §6b. `parcel_scenes` keys off `parcel_id`, so the split is carried forward unchanged — normalization neither causes nor fixes it. Adjacent to AA4 (a city-level geocode accepted as a parcel); both are geocode-path questions. *Later (2026-12-12): two duplicate pairs. The three Lemay rows have no house number, so they are AA4.* *Later (2026-12-25): NV-03's rule (`e260b7f`) is why these pairs still resolve to one parcel on a new search: within 50 m, equal house numbers are the same address, however the street is spelled. The stored duplicates are unchanged.* *Later (2026-12-25): production has three pairs of this shape, each a landing-page chip's parcel beside a Census-address parcel for the same house (SA-2). The repair script leaves an address alone when another parcel holds it, so it does not make a pair read the same. Which of a pair to keep is still open.* |
| NORM-7 | **RESOLVED in production 2026-08-28 (`f446c11`) — the queue is empty, remainder 0, no unmatched tail. The separate full-table footprint pass over the 6,156 `snapshot` rows remains DEFERRED and is tracked in this row.** *(2026-08-29: no longer deferred — the footprint pass is BUILT and RUN LOCALLY, queue 1,031 → 0; production pending. `usgs_topo` footprints are outside its reach and stay unhealed.) *(2026-08-29, later: the production queue is MEASURED and PLANNED but still UNWRITTEN — 5,387 rows = 6,156 snapshot − 769 topo, dry run plans 5,387 footprints with 0 unmatched, `--execute` blocked by NORM-27. ADR rule 4 stays false for every production source.)* *(2026-08-29, third attempt: measurement re-taken fresh at 17:45:53Z — **queue still 5,387**, zero deltas from t0 on every count — and a second dry run reproduced the plan to the row. **Still unwritten. `--execute` unspent for a third consecutive session**, because NORM-27's fix turned out to be inert (NORM-29). The 769 `usgs_topo` rows stay excluded and unhealed either way.)* *(2026-08-29, fourth attempt: **RESOLVED IN PRODUCTION.** `scripts/enrich_snapshot_scenes.py --execute` ran on `44a9eeb` and the queue went **5,387 → 0**: every non-topo `provenance = 'snapshot'` row now carries a real `ST_Polygon` footprint — **5,387 of 5,387, none `ST_Equals` its own `bbox`, 0 unmatched, 0 errors**. The run happened in two pieces, an abort at 200 rows on NORM-30 and a resumption of the same logical run over the remaining 5,187, with no row fetched twice; a dry re-run then read queue 0, 0 fetches, `.rc = 0`. Verified `SELECT`-only at 19:52:27Z, with the `bbox` fingerprint over all 6,663 rows **unchanged** — 5,387 rows updated and not one `bbox` moved. **The 769 `usgs_topo` rows are NOT resolved and are excluded by design**: TNM-sourced, no Planetary Computer item, `footprint` and `resolution_m` both still NULL on all 769, and no mechanism to fill them exists — so **ADR rule 4 is now true for naip, landsat and sentinel2 in production and remains false for topo.** `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §6c, §6d.)* | **A synthesized scene and a real catalogued write can become two `scenes` rows for one physical item, without tripping `UNIQUE (collection, item_id)`.** 505 production rows carry an `item_id` parsed from a tile URL (NORM-4), and such an id equals the catalogued id only sometimes — far more often it is a proper prefix, occasionally neither. So when step 2's dual-write inserts a scene for the real catalogued NAIP item that is physically the same tile, the two rows differ in `item_id`, the unique constraint is satisfied, and the duplicate lands silently. **The constraint is on the wrong key for this failure**: it catches duplicate ids, and the failure is one item under two ids. **Step 2 must do one of two things:** reconcile by `cog_url` before insert — the tile's actual address, and the key the backfill itself matched on, so a lookup finds the synthesized row and updates it in place — **or** run the STAC enrichment pass over `WHERE provenance = 'mosaic_url'` first, so `(collection, item_id)` is trustworthy table-wide before dual-write begins. **Enrichment-first is the more durable of the two** (it removes the class of problem rather than routing around it) and is work the ADR already anticipates; `cog_url` reconciliation is required regardless if enrichment has not run. `STEP1-PROD-REPORT.md` §9.  **2026-08-28 — option 2 is built and has run against the local database.** `scripts/enrich_synthesized_scenes.py` (`008d7b2`) enriches a `mosaic_url` row only when a catalogued item's image asset href equals the row's `cog_url` **exactly** — the candidate `item_id` addresses a cheap first lookup and is never evidence (NORM-4) — replacing the id and filling `footprint` / `bbox` / `resolution_m`, and merging rather than skipping when the catalogued id is already held by another `scenes` row. Enriched rows become `provenance = 'enriched'` (migration 0016, `aa23709`), **not** `'snapshot'`: that value means "copied from an `imagery_snapshots` row", which an enriched row never was, and the relabel would be lossy one way. "Is this `item_id` catalogued" stays one predicate, `provenance <> 'mosaic_url'`. **Local result: queue 88 → 0** — 31 already-exact, 57 id-corrected, **0 merged, 0 unmatched, 0 errors**, 0 capture-date disagreements, 88 footprints written, `parcel_scenes` untouched, re-run fetches and writes nothing. Predicted `ce810d5` before the run; every line confirmed (`../2026-08-normalization/PREDICTION-ENRICH.md`, `.../ENRICH-LOCAL-REPORT.md`). **Production is untouched: 505 rows still carry candidate ids and NULL footprints, and the collision NORM-7 describes is still live there.** *(Migration 0016 was not deployed when this was written; it deployed later the same day — see the next paragraph.)* **2026-08-28, later still: the production run was attempted and did not write.** Migration 0016 is deployed (health sha `99e33f2`, `alembic_version` = `0016`, `ck_scenes_provenance` verified to admit `'enriched'`) and the pre-run counts were exactly step 1's — 6156 `snapshot` / 505 `mosaic_url` / 0 `enriched`, `parcel_scenes` 12884 with 576/613 mosaic references, no drift. The **dry run** resolved the whole 505-row queue in 28 s: **196 already-exact, 303 id-corrected, 0 merged, 0 unmatched, 6 `error`**, 0 capture-date disagreements, 0 planned merges (production's own re-run of the two structural queries returns 0 as well). The six errors are PC throttling the *search* endpoint with 403 (NORM-10), not a property of those rows — all six succeed on replay — so the session stopped at the gate its own prediction set (`PREDICTION-ENRICH.md` §7: any `error` outcome stops the run) and **`--execute` was never issued. Production is unchanged: 505 rows still carry candidate ids and NULL footprints, and 0 rows carry `provenance = 'enriched'`.** No production prediction was written, because the run it would predict did not happen; it belongs to the session that fixes NORM-10 and runs the pass. `../2026-08-normalization/ENRICH-PROD-REPORT.md`. Step 2 must not start against production until this pass has run there or step 2 reconciles by `cog_url`.  **2026-08-28, later still: it ran, and it is done. Resolved: `f446c11`.** With NORM-10's fix deployed (health sha `1cc7cb7`, both apps' `GH_SHA` matching, `alembic_version` = `0016`, `ck_scenes_provenance` verified to admit `'enriched'`), the dry run resolved all 505 rows clean — **196 already-exact, 309 id-corrected, 0 merged, 0 unmatched, 0 errors** — and `--execute` ran once, detached (pid 671, 22:25:19–22:28:22Z), producing a per-row table byte-identical to the dry run's. **Production: 6156 `snapshot` / 0 `mosaic_url` / 505 `enriched`** over an unchanged 6,661 `scenes` rows; all 505 enriched rows carry a non-NULL `footprint` (all `POLYGON`), `bbox` and `resolution_m`; `parcel_scenes` untouched at 12,884 with 576/613 mosaic references and 0 dangling; 0 duplicate `(collection, item_id)` pairs table-wide; a dry re-run finds an empty queue and fetches nothing. Predicted `f3a31e1` before the write; every line confirmed. **`(collection, item_id)` is now a trustworthy key for the whole production `scenes` table, so the collision this finding describes cannot occur — step 2's `cog_url` reconciliation is no longer required as a defence against it** (it may still be wanted for other reasons; that is step 2's call, not this row's). **Two branches of this pass have still never run live and are NOT proven: 403-on-item-GET falling through to search (0 occurrences across 88 local + 1,515 production resolutions — every non-exact row 404'd) and collision-merge (`_merge_scene`, 0 merges, still only ever run by its unit tests). Both are tested by unit tests, never observed live.** `../2026-08-normalization/ENRICH-PROD-REPORT-2.md`. **Deferred, not forgotten:** enriching the 6,156 production (1,174 local) `provenance = 'snapshot'` rows with footprints is a *separate* pass and was not done here. It is what makes ADR rule 4 — "the next geometry audit is a query over `scenes`, not a refetch" — actually true; today every `snapshot` row's `footprint` is still NULL.  **2026-08-29, after the step-2 production sweep: the deferred footprint pass is still deferred and its queue has not moved — 6,156 `snapshot` rows, all with a NULL `footprint`, unchanged by 189 pipeline runs** (insert-only leaves a present row exactly as it is, by design). What *did* change is that the class can no longer grow: the 2 `scenes` rows the sweep wrote carry an `ST_Polygon` footprint from birth, and **`provenance = 'mosaic_url'` stayed at 0 through all 189 runs**, so no new URL-derived candidate id entered the table. The collision this row describes was also given its first live test — a dual-write inserting into a production `scenes` table the enrichment had prepared — and **duplicate `(collection, item_id)` came back 0**, which is the first evidence for `ENRICH-PROD-REPORT-2.md` §9's argument that is not itself an argument. `../2026-08-normalization/STEP2-PROD-REPORT.md` §5.1.  **2026-08-29, later: the deferred footprint pass is BUILT and has RUN against the LOCAL database. Production is pending and untouched.** `scripts/enrich_snapshot_scenes.py` (`24b7e48`) fetches each `snapshot` row's item by a direct GET on `(collection, item_id)` — no search fallback, because these ids came from the pipeline's own PC search results rather than from a parsed tile URL, so an unresolved id is a *finding*, not a candidate to correct — and writes `footprint` from `item["geometry"]`, `bbox` only where NULL, and `resolution_m` through `normalize_resolution_m`. **Local result: queue 1,031 → 0** (618 landsat, 200 naip, 213 sentinel2), **all 1,031 footprints `ST_Polygon`, none equal to the row's own `bbox`**, 0 unmatched, 0 errors, 0 capture-date disagreements, 0 bboxes churned, `parcel_scenes` untouched at 3,082 with 0 dangling, and a re-run fetches nothing. Predicted `93ff05c` before the run and scored after; 14 of 16 confirmed, P3 falsified (NORM-23) and the two derived deviations follow from it. **`provenance` is not written: `'snapshot'` still means "copied from an `imagery_snapshots` row", which stays true of a row enriched in place, and the done-marker is `footprint IS NOT NULL` — so this row's queue stays expressible as `provenance = 'snapshot' AND footprint IS NULL AND source <> 'usgs_topo'`.** **What is NOT healed, and must not be read as healed: `usgs_topo`.** 143 local `snapshot` rows (plus 5 `selection` rows) still carry a NULL `footprint`, and this pass cannot fill them — `usgs-historical-topo` is TNM-sourced and has no Planetary Computer item at all, so those rows are excluded from the queue by construction and the excluded count is printed in every run's report. **ADR rule 4 — "the next geometry audit is a query over `scenes`" — is therefore true locally for naip, landsat and sentinel2, and still false for usgs_topo.** Filling topo footprints needs a TNM-sourced geometry pass that does not exist. `../2026-08-normalization/SNAPSHOT-ENRICH-LOCAL-REPORT.md`, `.../PREDICTION-SNAPSHOT-ENRICH.md`. *Later (2026-12-12): topo sheets do have a `bbox`, and it shows wrong cards. See NV-05.* |
| NORM-8 | **Closed, kept as notes.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **New — open. Operational, not a data defect. Belongs to whoever runs the next long production script.** | **A `fly ssh console -C` session is not a supervisor: killing the client leaves the remote process running.** The production backfill's client was killed by a 2-minute client-side timeout ~2 minutes into a ~10-minute run; pid 655 kept going and committed normally. Everything the script printed after the connection banner is **unrecoverable** — the `Written:` block and the structlog summary at `scripts/backfill_scenes.py:622` both went to a dead client's stdout, and `fly logs` carries the app's uvicorn process, not an SSH session's. **A timeout there is neither an abort nor a rollback, and treating it as either is wrong in both directions**: re-running risks a double write, reporting failure would have been false. Resolved *for this run* by reading instead of re-running — `/proc`, `pg_stat_activity` and `pg_locks` showed the live transaction, and the committed state was then measured directly and cross-checked by the idempotence re-run. **What is fully verified: all row counts and distributions. What is not: the `anomalies`/`drift` lists the run would have printed** — predicted zero, and indirectly evidenced (an anomaly lowers the scene total below plan, and the total hit the planned 6,661 exactly; `drift` is empty by construction on a first run into empty tables). **Fix for next time:** a long production script should write its report to a file inside the machine, or log through a channel `fly logs` carries. `prod-backfill-run.txt` carries an inline note so the truncated capture cannot be misread later. `STEP1-PROD-REPORT.md` §7 F5. |
| NORM-9 | **DEPLOYED 2026-08-29 (`efa4c63`) — and STILL UNOBSERVED in production. Fixed forward only; the existing rows are NORM-13, and the fix has not yet met a row it can act on.** | **`imagery_snapshots.resolution_m` for NAIP is a per-source constant, not the item's resolution, and it is wrong for most vintages.** `app/tasks/timeline.py:712` writes `source_cfg["resolution_m"]`, which is the literal `1.0` declared at `timeline.py:67`; the item's own `gsd` is never read. Measured locally 2026-08-28, after the enrichment pass filled the real values: all 200 NAIP `provenance = 'snapshot'` scenes rows say 1.0 m, while the 88 `enriched` rows carry 0.3 m (9), 0.5 m (1), 0.6 m (30) and 1.0 m (48) — so **40 of 88 tiles were recorded at a resolution they do not have**, and by the same mechanism so is every NAIP row in `imagery_snapshots`, locally and in production. NAIP has flown at 0.6 m since ~2016 and 0.3 m in the newest state-years. **User-visible:** `frontend/src/components/MapView.tsx:298-301` renders it as a "1m res" chip. **Consequence to hold until it is fixed:** NAIP `scenes` rows now disagree about resolution by provenance — enriched rows are right, snapshot rows are the constant — so anything reading `scenes.resolution_m` is reading two different things. Not fixed in the enrichment batch: the fix changes what the pipeline writes, which is step 2's commit, not this pass's queue. `../2026-08-normalization/ENRICH-LOCAL-REPORT.md` F2. **2026-08-28, later the same day: the production distribution is still unmeasured.** The production enrichment run stopped at its dry-run gate (NORM-10) without writing, and `gsd` reaches `scenes.resolution_m` only through an enrichment write — a dry run resolves items in memory and stores nothing — so production's 505 NAIP rows still carry NULL `resolution_m` and its 6,156 `snapshot` rows still carry the `1.0` constant. The prod-scale numbers this row wants arrive with the run that finally writes them. `../2026-08-normalization/ENRICH-PROD-REPORT.md` §8.  **2026-08-28, later still: the run happened and the numbers are in (`f446c11`). Nothing is fixed; the finding is now measured rather than inferred.** Production's 505 enriched NAIP rows carry `resolution_m` 0.3 m (38), 0.5 m (6), 0.6 m (200, counting the eight noisy spellings in NORM-11), 1.0 m (261) — so **244 of 505 (48.3%) are not 1.0 m**, while all **1,102** NAIP `provenance = 'snapshot'` rows still carry the `1.0` constant `app/tasks/timeline.py:712` writes. The disagreement-by-provenance this row warned about is now real in production: an enriched NAIP row's `resolution_m` is the item's `gsd`, a snapshot NAIP row's is the source constant, and anything reading the column across both is reading two different things. The remedy is unchanged and still belongs to step 2's dual-write: read `gsd` from the item instead of `source_cfg['resolution_m']`. `../2026-08-normalization/ENRICH-PROD-REPORT-2.md`.  **2026-08-28, later the same day: fixed in code (`9526805`), local only.** The pipeline now writes `properties.gsd` — rounded by `normalize_resolution_m` (NORM-11) — wherever the item carries one, falling back to the per-source constant only when it does not, so Landsat's 30 m and Sentinel-2's 10 m are unchanged where those items carry no item-level `gsd`. **Both shapes switched in the same commit**, from the same field of the same `SelectedScene`, so `imagery_snapshots` and `scenes` cannot disagree about a row they were written from together; leaving `imagery_snapshots` on the constant until step 3 would have created a *new* disagreement for every row written in between. Observed locally: the 17 NAIP rows two probe parcels inserted carry 0.3 (2), 0.6 (4), 1.0 (11) in `imagery_snapshots` and the matching `scenes` rows agree, against a table where 306 of 306 pre-existing rows say 1.0. **The user-visible "1m res" chip (`frontend/src/components/MapView.tsx:298-301`) will change to the real value for new NAIP rows; that is the fix working, not a regression.** Delete-the-fix: restoring `source_cfg["resolution_m"]` at the upsert, or dropping the `gsd` read, each fails `test_naip_resolution_is_the_items_gsd_not_the_source_constant`. **Not deployed, and old rows are not healed** — see NORM-13, which is the remainder this fix leaves. `../2026-08-normalization/STEP2-REPORT.md` §1b.  **2026-08-29: deployed, ran 189 times, and observed nothing.** The fix is live in `efa4c63` and the whole fleet was swept under it, but the only rows it can affect are NAIP rows the pipeline *inserts*, and the sweep inserted none: NAIP `imagery_snapshots.resolution_m` is still **1.0 on all 1,305 rows** and NAIP `scenes` `snapshot` rows still 1.0 on all 1,102. The 7 rows the sweep did write carry `resolution_m = 10.0`, which is the **Sentinel-2 source constant and not an item `gsd`** — S2 items carry no item-level `gsd`, so the fallback is the correct path and is not evidence for this fix. NORM-11's rounding rule was likewise never exercised by live data. **So the production evidence for NORM-9 is still zero rows; the evidence is the fourteen mutation-verified tests and the two local probe parcels, exactly as before the deploy.** Recorded so that "deployed" is not read as "observed". `../2026-08-normalization/STEP2-PROD-REPORT.md` F-PROD-3. |
| NORM-10 | **RESOLVED in production 2026-08-28 — fix `f2d6cc3`, deployed as `1cc7cb7`, exercised over two full 505-row production runs with zero search 403s.** | **The Planetary Computer throttles `/search` with HTTP 403, not 429, and the enrichment script treats a 403 as a permanent refusal.** `_RETRYABLE_STATUSES` is `{429, 500, 502, 503, 504}` (`scripts/enrich_synthesized_scenes.py:119`); `search` then calls `raise_for_status()` (`:338`) and `resolve_row` records the resulting `HTTPStatusError` as an `error` outcome (`:416`), leaving the row unenriched. Excluding 403 is **right for the item endpoint** — the geometry audit's per-item 403 means "PC will not serve this item", and retrying it is four wasted requests — but the two paths share one constant, so the search path inherits a rule written for a different failure. Measured 2026-08-28: the production dry run issued **~814 requests in 28 s** (505 item GETs + 309 searches, concurrency 6, no inter-request delay ≈ 29 req/s) and **6 of 309 searches came back 403**; the local run's 145 requests saw none. **It is the rate, not the rows:** all six searches were replayed sequentially with a 2 s gap and all six returned 200, each carrying the item its row needs (`ENRICH-PROD-REPORT.md` §5). **Consequence:** the run cannot be scored or predicted honestly while a retryable throttle is recorded as a per-row failure, so `--execute` was not run and production is untouched. `../2026-08-normalization/ENRICH-PROD-REPORT.md` F6. **2026-08-28, later the same day: fixed and tested, locally only (`f2d6cc3`).** The retryable-status set is now two — `_ITEM_RETRYABLE_STATUSES` unchanged, `_SEARCH_RETRYABLE_STATUSES` adds 403 — plus a global minimum inter-request interval (`StacLookup._pace`, default 0.2 s / 5 req/s, `--min-interval-s`) independent of the existing concurrency semaphore, since concurrency alone didn't bound dispatch rate. Four new tests exercise `StacLookup` directly against a mocked `httpx` client (the existing `FakeStac` replaces the whole lookup and has no retry logic to test): a `/search` 403 retries and succeeds; an item-GET 403 does not retry; a `/search` 403 that exhausts the retry budget still raises (not swallowed as `unmatched`); pacing never exceeds the configured concurrency. All four confirmed failing with the corresponding half of the fix reverted (delete-the-fix). Local re-run: the local queue is empty (88/88 already `enriched` since NORM-7's local pass), so the only meaningful local check is the empty-queue path — 0 requests, clean exit, confirmed. **Not done here: no production access this session.** The fix is committed, not deployed (Fly is still on `GH_SHA=99e33f2853ca…`, the sha `ENRICH-PROD-REPORT.md` read), and the production dry run has not been re-run against it. `../2026-08-normalization/NORM10-FIX-REPORT.md`.  **2026-08-28, later still: deployed and confirmed against production. Resolved: `f2d6cc3`, deployed as `1cc7cb7`, 2026-08-28.** Two full 505-row production runs under the fix — a dry run (pid 658, 22:19:29–22:22:59Z) and the `--execute` (pid 671, 22:25:19–22:28:22Z), ~814 requests each — reported **0 errors and 0 403s of any kind**, item or search. The six rows the first attempt recorded as search-403 errors all resolved as `id-corrected`, each to exactly the id the sequential replay had named (`pa_m_4007563_ne_18_1_20130605_20130729` and the other five), which is the direct confirmation that the rows were always fine and the rate was the defect. **Cost of the pacing, stated so it is not rediscovered as a regression:** 3.4 min and 3.2 min against the unpaced attempt's 28 s, a ~7x slowdown that buys the run's correctness and stays far inside the detached-run pattern NORM-8 requires. `--min-interval-s 0.2` (5 req/s) is the default that produced these numbers; the throttle point remains unmeasured — somewhere between 5 and the ~29 req/s that provoked it — and this run gives no reason to go looking for it. `../2026-08-normalization/ENRICH-PROD-REPORT-2.md`. |
| NORM-11 | **RESOLVED IN CODE 2026-08-28 (`9526805`); DEPLOYED since 2026-08-29 — `git merge-base --is-ancestor 9526805 efa4c63` exits 0 and both apps now serve `5aa24ff`, so the "NOT DEPLOYED" this row carried was already stale when step 2 shipped. Rounded on write; the 8 existing noisy production rows are still unchanged, re-measured 2026-08-29T07:42:23Z.** | **Planetary Computer's `properties.gsd` carries float-representation noise, so `scenes.resolution_m` holds values that are *near* a nominal resolution but not equal to it, and `WHERE resolution_m = 0.6` silently misses them.** Measured after the production enrichment run (2026-08-28): `SELECT resolution_m, count(*) FROM scenes WHERE provenance='enriched' GROUP BY 1` returns **11 buckets, not 4** — eight of the 200 0.6 m rows carry `0.5999999999999901` (2), `0.5999999999999975`, `0.5999999999999994`, `0.6000000000000011`, `0.6000000000000012`, `0.600000000000007`, `0.6000000000000097`. **This is not a conversion artifact.** `_gsd` (`scripts/enrich_synthesized_scenes.py:544`) reads `properties['gsd']` verbatim into a `Double` column (`app/models/parcels.py:474`), and a `Double` holding 0.6 reads back as 0.6 — a different double means a different source value. Confirmed directly: `GET .../collections/naip/items/az_m_3311151_nw_12_.6_20170604_20171128` → 200 with `properties.gsd = 0.6000000000000011`. **Why it matters later, not now:** nothing reads `scenes.resolution_m` yet, but the two obvious future readers both break quietly — an equality filter or a `GROUP BY` over resolution (8 rows vanish from a 0.6 m bucket, or the UI shows a spurious `0.5999999999999901 m` chip beside `frontend/src/components/MapView.tsx:298-301`'s existing `1m res`). **Not fixed here:** the honest fixes are to round on write (loses the upstream value) or to compare with a tolerance / round on read (keeps it), and choosing between them is the same decision NORM-9's remedy has to make about what the pipeline writes for resolution — so it belongs in that commit, not this one. The local 88-row run never showed it: none of its 30 0.6 m rows carried a noisy value, which is why 505 rows found what 88 could not. `../2026-08-normalization/ENRICH-PROD-REPORT-2.md`  **2026-08-28, later the same day: decided and fixed in code (`9526805`), local only.** The choice named above — round on write (loses the upstream value) versus compare with a tolerance (keeps it) — was made **round on write**, in one named function, `normalize_resolution_m` (`app/services/imagery.py`), with this row cited in the comment beside it. **The rule: round `gsd` to two decimals, once, at write time.** Justified against the values that actually occur — NAIP 0.3 / 0.5 / 0.6 / 1.0, Landsat 30, Sentinel-2 10 — whose closest pair is 0.1 m apart, so rounding cannot merge two real resolutions, while absorbing noise four orders of magnitude larger than the ~1e-14 observed. **The cost, stated rather than glossed: the upstream double is not recoverable from the column.** Accepted because `resolution_m` answers "how fine is this image", whose honest answer is a nominal resolution, and because the column never held the exact `gsd` anyway — for NAIP it held the constant 1.0 (NORM-9). All seven production spellings of 0.6 are literals in `test_the_rounding_rule_normalizes_every_observed_gsd`, which fails if the rounding is removed. **The 8 existing production rows are not healed and still carry their noisy values**; the fix applies to rows written from here on, and `scenes` is insert-only, so an equality filter over the whole table still misses those 8 until somebody rewrites them. Reading with a tolerance, or rewriting the 8, remains a separate decision. `../2026-08-normalization/STEP2-REPORT.md` §1b. |
| NORM-12 | **Closed, kept as notes.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **CONFIRMED IN PRODUCTION 2026-08-29, harder than predicted. Method finding; open as a planning constraint, nothing to fix.** | **A database whose selections are current cannot exercise a dual-write's insert path, so a sweep over one proves less than its row counts suggest.** The local database had been swept hours before step 2's sweep, so all 43 parcels re-selected exactly the items they already served: `scenes` unchanged at 1,262, `parcel_scenes` unchanged at 2,945, `selected_by` NULL on all 2,945. Every one of the 2,943 `ok` groups passed through the dual-write, found its scene present and its selection unchanged, and correctly wrote nothing — which is indistinguishable, from the table alone, from a dual-write that never ran. `PREDICTION-STEP2.md` §4 named this branch in advance and named the wrong escape from it: the 20 `failed`/`stac_403` groups were expected to supply insert coverage, and instead mostly cleared (11 landsat → 2, 9 sentinel2 → 0) onto items `scenes` already held, because Landsat and S2 scenes are shared between nearby parcels. **Coverage came from two probe parcels inserted for the purpose** (§7 of the report lists them; they are still in the local database and are not organic geocodes): one in an already-catalogued region did **71 lookups, 71 hits, 0 inserts** — the insert-only rule and the one-row-per-item promise, both observed — and one 100 km from any existing parcel wrote **80 `'selection'` scenes, 75 with an `ST_Polygon` footprint**. **The consequence for production:** the production database was fully swept 2026-08-25 and backfilled 2026-08-28, so a step-2 production sweep will find most selections unchanged and write far less than 12,884 rows' worth. **A production prediction that expects `parcel_scenes.selected_by` to fill in bulk would be wrong**, and a "nothing changed" result there is the expected outcome, not evidence of a broken deploy. `../2026-08-normalization/STEP2-REPORT.md` F1.  **2026-08-29: confirmed, and the production number is smaller than this row's own warning suggested.** The step-2 production sweep over all 189 parcels changed **7 selections out of 12,884 groups (0.05%)** and inserted **2** `scenes` rows. `selected_by` is non-NULL on exactly those 7 rows and NULL on 12,877 — the row's prediction that a bulk fill would be wrong was right, and the actual fill was three orders of magnitude below the run's row count. **The sharper form of the finding, now observed:** the 30-parcel pilot wrote **nothing at all** — zero snapshots, zero scenes, zero attributions over 2,075 groups — so its parity gate was satisfied trivially and *could not have distinguished a working dual-write from one that silently did nothing*. `reconcile_source_snapshots` logs `Replaced superseded imagery snapshots` per changed group but logs nothing on a no-op, so the pilot produced no log evidence either. Only the remainder separated the hypotheses (7 log lines, 2 inserts, 7 attributions). **The lesson for the next staged rollout: size a pilot for expected churn, not for parcel count — a pilot proves a write path only if it writes.** `../2026-08-normalization/STEP2-PROD-REPORT.md` F-PROD-2.   **2026-08-29: the lesson was applied, and the row predicted its own repeat.** Step 4's production sweep reused the *same* 30-parcel pilot, and `PREDICTION-STEP4.md` P3f **predicted before the run that its write arms would be inert (0/0/0), citing this row** — together with the decision rule for that absence, committed in advance: an all-zero pilot write reading is this row's expected branch, so the pilot is gated on what it can discharge (the read path at scale, NORM-14, parity, hygiene) and the write-arm question moves to the remainder, which is the widening. **Observed exactly as predicted:** pilot `parcel_scenes` ins/upd/del **0/0/0**, zero `Replaced superseded served scenes` log lines, while the same window took 2,557 `parcel_scenes` and 7,239 `scenes` index scans. The fleet then wrote **1** row. The point of recording this is that the absence was *named in advance and gated on deliberately* rather than passed silently, which is the failure NORM-17 exists to prevent. `../2026-08-normalization/STEP4-PROD-REPORT.md` §4.3. |
| NORM-13 | **CLOSED 2026-09-07. Both arms are done: the `scenes` arm was healed, and the `imagery_snapshots` arm closed by the table ceasing to exist.** *(2026-09-07T03:23:59Z: migration 0019 dropped `imagery_snapshots` in production — `to_regclass` NULL, verified three ways. The 527-row `resolution_m` divergence between the two tables ends here, exactly as this row said it would: **by one side ceasing to exist, with `scenes` — the side holding the true values and the side that serves — surviving.** The 1,305 NAIP `imagery_snapshots` rows stuck at 1.0 are gone with the table; the `scenes` side keeps 575 × 1.0, 439 × 0.6, 11 × 0.5, 77 × 0.3. The standing rationale — *"widening `upsert_imagery_snapshot`'s `DO UPDATE` to fix a column on a table being retired is work with a negative half-life"* — held to the end and was never paid. **Nothing was healed to close this row and nothing should be read as healed:** the divergence was retired, not reconciled. `../2026-08-normalization/STEP4-DROP-REPORT.md` §2.)* *(Superseded status, kept for the record — **The `scenes` arm is RESOLVED IN PRODUCTION; the `imagery_snapshots` arm now CLOSES WITH THE TABLE, pending the drop.**)* *(2026-08-29, step 4: the deliberate non-heal of the `imagery_snapshots` arm is now discharged by retirement rather than by a write. This row's standing rationale — "widening `upsert_imagery_snapshot`'s `DO UPDATE` to fix a column on a table being retired is work with a negative half-life" — held to the end: `upsert_imagery_snapshot` is **deleted** (`329a8a6`) and migration 0019 **drops the table** (`cb088f8`, built, gated, not deployed). The 527-row divergence between the two tables therefore ends by one side ceasing to exist, with `scenes` — the side holding the true values and the side that serves — surviving. **The arm is not closed until 0019 is deployed**; until then production still holds 1,305 NAIP `imagery_snapshots` rows at 1.0, unread by anything since the step-3 cutover and unwritten by anything once deploy-1 ships. `../2026-08-normalization/STEP4-REPORT.md`.)* *(Superseded status, kept for the record — **New — open, unfixed. The remainder NORM-9's fix leaves behind, and its shape is not what it looks like.**)* *(2026-08-29: the `scenes` arm is HEALED LOCALLY — 93 NAIP rows corrected; the `imagery_snapshots` arm is deliberately not healed, and production is pending.) *(2026-08-29, later: the production `scenes` arm is SIZED, not healed — the dry run plans **527 of 1,102** NAIP rewrites (1.0 → 0.3 ×77, → 0.5 ×11, → 0.6 ×439), leaving 575 correctly at 1.0; `imagery_snapshots` stays 1,305 × 1.0. Blocked by NORM-27.)* *(2026-08-29, third attempt: the second production dry run planned the **same 527 of 1,102** rewrites with the same 77/11/439 split, eighteen hours and one deploy later. **Still blocked by NORM-27**, which is now known to be unfixed rather than fixed-and-undeployed.)* *(2026-08-29, fourth attempt: **the `scenes` arm is RESOLVED IN PRODUCTION.** The heal rewrote **527 of 1,102** NAIP `snapshot` rows from the item's own `gsd`: before **1,102 × 1.0**, after **575 × 1.0, 439 × 0.6, 11 × 0.5, 77 × 0.3** — the predicted split to the row (`1.0 → 0.3` 77, `→ 0.5` 11, `→ 0.6` 439). landsat (3,174 × 30.0) and sentinel2 (1,111 × 10.0) were **unchanged and expected to be**, with all 1,111 sentinel-2 rows landing in the report's no-`gsd` table because L2A items carry no item-level `gsd` and `None` is never written over a stored value. **The `imagery_snapshots` arm is deliberately NOT healed and stays open**: still **1,305 × 1.0**, so the two tables now disagree on 527 items with `scenes` holding the true value and being the one that serves. That divergence is predicted and accepted — step 4 drops `imagery_snapshots`, and widening `upsert_imagery_snapshot`'s `DO UPDATE` to fix a column on a table being retired is work with a negative half-life. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §6d.)* | **NORM-9's fix reaches only rows the pipeline *inserts*, and the population that keeps the old constant does not shrink with sweeping.** `upsert_imagery_snapshot`'s `ON CONFLICT (parcel_id, stac_item_id) DO UPDATE` sets `cog_url`, `additional_cog_urls` and `thumbnail_url` — and nothing else (`app/services/imagery.py`, both branches of the statement) — so an existing NAIP row keeps `resolution_m = 1.0` on every run that re-reads its real `gsd`. The matching `scenes` row behaves the same way for a different reason: insert-only. **Measured after a full 43-parcel local sweep: all 306 pre-existing NAIP snapshot rows still say 1.0**, while the 17 rows two probe parcels inserted carry 0.3 (2), 0.6 (4), 1.0 (11). Production's equivalent population is its **1,102** NAIP `provenance = 'snapshot'` `scenes` rows (the count NORM-9 records) plus however many `imagery_snapshots` NAIP rows back them — a number this session had no production access to take. **Why this is worth a row rather than a footnote:** the remainder is not "rows written before the deploy", which would shrink as data turns over — it is "rows that still exist", and no amount of re-queueing touches it. Fixing it needs either a heal that rewrites `resolution_m` from the item, or a widened `DO UPDATE`; both are decisions about what a re-run is allowed to overwrite, which is the same question insert-only answers for `scenes`, and neither was in step 2's scope (the prompt: "Old `imagery_snapshots` rows keep 1.0 either way; that is recorded, not healed here"). **Until then a NAIP `resolution_m` read across old and new rows is reading two different things** — the same consequence NORM-9 recorded across provenances, now also across row age. `../2026-08-normalization/STEP2-REPORT.md` F2.  **2026-08-29: the production backlog is now counted, and a full fleet sweep did not shrink it by one row.** After sweeping all 189 parcels under the deployed fix: **1,305 of 1,305 NAIP `imagery_snapshots` rows still carry `resolution_m = 1.0`**, and **1,102 of 1,102 NAIP `scenes` rows with `provenance = 'snapshot'` still carry 1.0**. That is the whole NAIP population in both tables, unchanged. This row predicted the shape — "the remainder is not 'rows written before the deploy' ... it is 'rows that still exist', and no amount of re-queueing touches it" — and a 189-parcel sweep is now the measurement behind it rather than the argument. The 505 `enriched` rows keep their real values (0.3 ×38, 0.5 ×6, 0.6 ×192, 1.0 ×261, plus NORM-11's eight noisy spellings), so the disagreement-by-provenance is intact and now also a disagreement-by-row-age with a hard floor. **Nothing was healed here and nothing should be read as healed.** `../2026-08-normalization/STEP2-PROD-REPORT.md` §9.  **2026-08-29, later: the `scenes` arm is HEALED LOCALLY. The `imagery_snapshots` arm is not, and the two tables now disagree.** The snapshot-enrichment heal (`24b7e48`) rewrote `resolution_m` from the item's own `gsd` on every `provenance = 'snapshot'` row whose item speaks and disagrees. **Local NAIP `snapshot` rows went from 200 × 1.0 to 107 × 1.0, 75 × 0.6, 15 × 0.3, 3 × 0.5** — 93 rows corrected. landsat (618 × 30) and sentinel2 (213 × 10) were **unchanged and expected to be**: landsat items agree at 30, and Sentinel-2 L2A items carry no item-level `gsd` at all, so all 213 land in the report's "no `gsd`" table and **`None` is never written over a stored value**. The write rule is uniform across sources on purpose — a source-conditional write would put resolution constants in a second place, which is NORM-9's original defect; what is per-source is the *reporting*, and a landsat or sentinel-2 disagreement emits a finding line (0 occurred). **The measured consequence:** 93 distinct `scenes` rows, spanning 136 `imagery_snapshots` rows, now hold a different NAIP resolution from their `imagery_snapshots` twin, and 317 of the 323 local NAIP `imagery_snapshots` rows still say 1.0. `scenes` holds the true value and is the one that serves, so the disagreement is in the harmless direction — but it is a real divergence between the two tables and it exists because the heal ran on one side only. **The `imagery_snapshots` arm is deliberately not healed**: step 4 drops that table, and widening `upsert_imagery_snapshot`'s `DO UPDATE` to fix a column on a table being retired is work with a negative half-life. **Production's 1,102 NAIP `snapshot` `scenes` rows and 1,305 `imagery_snapshots` rows are untouched — this session took no production access.** `../2026-08-normalization/SNAPSHOT-ENRICH-LOCAL-REPORT.md` §2c, §3. |
| NORM-14 | **CLOSED IN PRODUCTION 2026-08-29 (`329a8a6`, deployed as `03867c4`). The accepted gap is gone, not narrowed — and the closure is measured in production data, not inferred from the diff.** *(**2026-08-29T23:18Z–2026-08-30T00:14Z**, deploy-1 running on all four machines, a staged 189-parcel fleet sweep: `timeline_task_years.created_at` defaults to `now()` = transaction start time, so distinct values among one task's `ok` rows counts the transactions that wrote them. Across **756 tasks** (189 parcels × 4 imagery sources) carrying **12,880 `ok` rows**, the distinct-`created_at` histogram is **`{1: 756}`** — every task, every source, exactly one transaction, **zero violations**. Per source `max_distinct` is 1 for landsat (189 tasks / 8,123 rows), naip (189 / 1,305), sentinel2 (189 / 2,259) and usgs_topo (189 / 1,193). **A Landsat task writes ~43 `ok` rows in one transaction where the pre-step-4 code wrote 43; fleet-wide, 8,123 Landsat commits became 189.** The local run measured this on 6 tasks; this is the same measurement on 756, in the running system. `../2026-08-normalization/STEP4-PROD-REPORT.md` §5.3.)* *(Superseded status, kept for the record — **CLOSED IN CODE 2026-08-29 (`329a8a6`), awaiting deploy.** Step 4 deleted `upsert_imagery_snapshot`, and with it the per-row commit the persist loop's `ok` ledger rows were riding. **The `ok` row now rides the reconciler's transaction** — the same one that writes `scenes`, `parcel_scenes` and the suppressed deletes — so nothing in the persist loop commits at all and there is no partial state left to repair. A per-group commit of its own was considered and **rejected**: it would have recreated this row's window in a smaller form, with the ledger committing ahead of the served row again. The property "a crash cannot record `ok` for unpersisted work" is preserved and strengthened — it held before by *ordering* two commits so the weaker landed first, and now holds because there is one commit. **Measured in the data, not argued:** `timeline_task_years.created_at` defaults to `now()`, which in PostgreSQL is transaction start time, so distinct values among one task's `ok` rows counts the transactions that wrote them. Six Landsat tasks from each of two sweeps on 2026-08-29, 43 `ok` rows each: pre-step-4 code **43 distinct `created_at`**, cutover code **1**. Forty-three commits became one. **The cost, accepted deliberately and stated at the call site in `app/tasks/timeline.py`:** a source that dies at group 40 of 45 now keeps none of the 40, where before it kept them in the old table only; the next run redoes the source from its search. Affordable because nothing between the loop's start and the commit performs I/O — every STAC fetch and asset validation finishes before the session opens — so the transaction is short in wall-clock terms whatever the group count. The comment this row required at the `reconcile_source_snapshots` call site is rewritten in place to record the window's closure rather than its acceptance. **Not deployed.** `../2026-08-normalization/STEP4-REPORT.md` §2.)* *(Superseded status, kept for the record — **New — open, accepted risk. Recorded so the atomicity claim is not read as wider than it is.**)* | **Step 2's "both shapes commit together or not at all" covers the reconciler, not the whole persist loop.** `reconcile_source_snapshots`' single transaction carries the `imagery_snapshots` deletes, the mirrored `parcel_scenes` deletes, the `scenes` inserts and the `parcel_scenes` upserts; a failure anywhere in that span commits none of it, observed from a separate session in `test_a_failure_before_the_parcel_scenes_write_commits_neither`. **It does not carry the snapshot *inserts*:** `upsert_imagery_snapshot` still commits per row, earlier in `_search_and_persist_source`, unchanged from before this batch. So a crash between the persist loop and the reconciler leaves new `imagery_snapshots` rows with no `parcel_scenes` row. **Accepted, with the rationale:** it is recoverable in the direction the existing ordering already chose deliberately — the next run's reconcile writes the missing rows, and the alternative failure (an empty timeline) is not recoverable. Making it fully atomic means un-committing `upsert_imagery_snapshot`, which the M4 ledger's write ordering also depends on (an `ok` row is written uncommitted so it lands in the same transaction as its snapshot), so the change is larger than step 2 and would be spent closing a window step 4 removes anyway. **The assumption this rests on** — that a partially-written parcel/source is repaired by the next run rather than persisting — is stated as a comment at the `reconcile_source_snapshots` call site in `app/tasks/timeline.py`, which is where someone would act on it. `../2026-08-normalization/STEP2-REPORT.md` F3. |
| NORM-15 | **Closed, kept as notes.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **New — open, unfixed, and the most useful thing the production sweep produced. A measurement was reused as a forecast for something it did not measure.** | **The sweep-to-sweep churn in the ledger is a measure of Planetary Computer's health, not of selection drift, and the step-2 production prediction sized its bands on it and was wrong by ~35×.** `PREDICTION-STEP2-PROD.md` §5b derived an expected 100–375 changed groups from the two prior fleet sweeps — 171 rows written on 2026-08-26 and 175 on 08-27, of which ~104–112/day were **Landsat historic years** — and attributed them to the validation walks re-signing assets live, so a year that fell back to a different item once may not the next time. **The 2026-08-29 sweep changed 7 groups, all Sentinel-2 `2026` recency, and zero historic years on any of 189 parcels.** The worker log says why: across 567 STAC searches there is **not one signing failure, rate-limit event, retry or Titiler 500**; 4 SAS container tokens minted without incident. **The same variable — a healthy PC — explains both the absent churn and the absent G4 storm (see NORM-16); they are one observation, not two.** **The uncomfortable half, recorded as a hypothesis and not a claim:** if ~100 Landsat rows a day were being rewritten *because* signing failed and the validation walk fell back to a different item, then those sweeps were writing signing noise into the database rather than better selections — and a sweep against a quiet PC, as here, correctly changes nothing. This session has no logs from 08-26 or 08-27 and did not go looking. **The check is cheap next time** (correlate a sweep's signing-failure count against its historic-year row writes) **and expensive to rediscover**, which is why it is written down unfixed. `../2026-08-normalization/STEP2-PROD-REPORT.md` F-PROD-1.   **2026-08-30: a third data point, and this row caught its author out again.** Step 4's production prediction sized its write-arm point estimates on step 2's 7 changed groups from nineteen hours earlier — **the same reuse this row warns against** — and predicted 8 changed groups and 4 new scenes. The sweep changed **1** group and inserted **1** scene, again Sentinel-2 `2026` recency, again **zero historic years** across all 189 parcels. Across 3,335 worker-log lines the whole fleet run produced **4** upstream failures (`stac_403`) and **2** TNM row caps. The bands held (0–40 and 0–25) so nothing scored as a deviation, but the trend across three sweeps is 7 → 1 changed groups against a quiet Planetary Computer, which strengthens rather than weakens this row's hypothesis. `../2026-08-normalization/STEP4-PROD-REPORT.md` F-PROD-4. |
| NORM-16 | **New — open. G4 did not fire during a full fleet sweep, and that is not evidence it is fixed.** | **The request-path signing storm `../2026-08-geometry-audit/HEAL-SCORECARD.md` §4 item 4 measured did not recur, and the run gives no reason to think it was retired.** That scorecard recorded, during the 2026-08-12 fleet sweep, 41 × `SAS rate-limited; backoff exceeds wait budget, giving up`, 17 × `Band signing failed after retries` and 115 Titiler 500s across five snapshots — the batch path's signing load exhausting PC's limit while the request path's 2 s `SIGN_WAIT_REQUEST` budget gives up immediately. The 2026-08-29 sweep put 189 parcels and 756 tasks through the same path and produced **zero** signals of any kind: no rate-limit line, no signing failure, no Titiler 500, and a quiet API log. **Log coverage was complete rather than sampled** — the continuous `fly logs` stream was started at 03:49:30Z, *before* the 03:50:36Z enqueue, and never dropped, carrying 189 `task started` and 189 `request finished` events for 189 parcels, against the geometry heal's ~50% where every count was a floor. **The mechanism is unchanged in the code and the load was not obviously lower**; what differed is that PC did not throttle (NORM-15). So this is a non-observation under favourable conditions, not a fix, and **a future sweep must not cite it as evidence the request path is safe.** `../2026-08-normalization/STEP2-PROD-REPORT.md` §5.6, F-PROD-1.  **2026-08-29, later the same day: IT FIRED, and the warning above was vindicated within three minutes.** Two hours after that clean sweep, **2 minutes 42 seconds after the step-3 cutover deploy**, one Landsat tile request produced the full G4 chain on the **request path**: 2 × `SAS signing failed; retry exceeds wait budget, giving up` (`429 Too Many Requests` on `…/sas/v1/token/landsateuwest/landsat-c2`, `wait_s` 19.0 and 18.0 against `budget_s` **2.0**), then `Band signing failed after retries`, then `Titiler returned 500`, and a **502** to the client. The container token minted cleanly 7 seconds later and the same id at the same tile coordinate returned 200 on retry. **So the mechanism is unchanged and now observed, not merely un-retired** — and the missing variable is named in NORM-22: a deploy empties the in-process SAS container-token cache, so every deploy opens a short window in which the first request per `(account, container)` must mint a token under a budget that cannot absorb a 429. `../2026-08-normalization/STEP3-PROD-REPORT.md` §5, F2. |
| NORM-17 | **Closed, kept as notes.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **New — open as a scope note on what "swept in production" is allowed to mean. Nothing to fix.** | **Step 2's insert path has been executed exactly twice in production, and the phrase "swept over all 189 parcels" invites the opposite reading.** The 2026-08-29 sweep passed 12,884 groups through the dual-write; **12,877 of them found their scene present and their selection unchanged and wrote nothing**, which is the correct behaviour and is NORM-12's branch. Of the 7 that changed, 3 distinct items were looked up, **1 was already held and 2 were inserted** — so `_ensure_scene`'s INSERT arm ran twice and its lookup arm ran five times. The insert path's correctness therefore still rests on `backend/tests/test_scene_dual_write.py` (twelve tests, **fourteen mutations applied and reverted, all fourteen failing their covering test**) and on the two local probe parcels of `STEP2-REPORT.md` §3b, exactly as it did before the deploy. **What production did add, and it is not nothing:** the one-row-per-item promise observed live (4 parcels selecting one item, 4 lookups, 4 hits, 0 duplicates), sharing observed *within a single sweep* (parcel `b0ca9bbc` inserted a scene at 04:29:19Z and parcel `d38891fc` found it at 04:37:26Z), both new rows carrying an `ST_Polygon` footprint from birth, and deletion-mirroring with update-in-place on all 7 changed groups. **This row exists so that step 3, or anything downstream, does not read "deployed and swept" as fleet-scale insert-path evidence.** `../2026-08-normalization/STEP2-PROD-REPORT.md` F-PROD-2, §11.   **2026-08-30: updated with step 4's fleet-scale exercise counts, and the row's own warning still applies.** Step 4's deploy-1 sweep put **12,884 groups** through the *new* write path — the reconciler diffing `parcel_scenes ⋈ scenes` instead of `imagery_snapshots`, with the ledger riding its transaction. Measured: **756** `reconcile_source_snapshots` invocations (one per task, one transaction each); **12,880** `_upsert_parcel_scene` exercises, one per `ok` group; **12,879** of them taking the `unchanged` early return (99.992%); the **superseding-upsert arm — new in step 4, replacing the old DELETE — exercised exactly ONCE**; `_ensure_scene`'s INSERT arm **once**; the suppressed-delete arm **zero** times. **What may now be cited:** the `parcel_scenes` diff and the single-transaction commit ran 756 times over 12,884 groups, the first fleet-scale exercise of either (step 2's sweep ran the *old* reconciler). **What still may not:** insert-path evidence. Two arms ran once each, so their correctness rests where it did — `backend/tests/test_scene_dual_write.py` and the local probe parcels. The single write is fully identified: parcel `b4838b92`, sentinel2, `group_key` `2026`, scene `S2C_MSIL2A_20260828T183921_R070_T11TMM_20260828T233712`, worker log `replaced: 1, suppressed_deleted: 0` at 23:57:56Z, matching `parcel_scenes.n_tup_upd` +1 / `n_tup_del` +0 / `scenes.n_tup_ins` +1 exactly. `../2026-08-normalization/STEP4-PROD-REPORT.md` §5.4, §5.5. |
| NORM-18 | **New — open, unfixed. The step-3 parity run's only divergence class, and the ADR's opening cost arriving in the serving path.** *(2026-08-29: CLOSED LOCALLY by the snapshot-enrichment heal, at the exact witness this row names; production pending, and the item-fact refresh mechanism rule 4 promises is still unbuilt.) *(2026-08-29, later: production remains UNHEALED and the class remains closed-by-accident there — all 1,102 NAIP `snapshot` rows and all 1,305 `imagery_snapshots` NAIP rows still read 1.0, so every copy still agrees; the divergence opens the first time a NAIP selection changes, and no selection has run since the cutover — 0 `parcel_scenes` rows stamped at or after t0.)* *(2026-08-29, third attempt: re-measured at 17:45:53Z after a deploy — still 1,102 × 1.0 in `scenes` and 1,305 × 1.0 in `imagery_snapshots`, still 0 `parcel_scenes` rows stamped at or after t0, `max(selected_at)` now thirteen hours stale. **The class is still closed by accident and still unhealed in production.** The served check that would make the NORM-18 fix observable end to end (PP20) has now been unscored across three sessions.)* *(2026-08-29, fourth attempt: **CLOSED IN PRODUCTION, and observed end to end for the first time.** Remedy (b) — the one-off heal rewriting `scenes.resolution_m` from the item — has now run in production. The served check was **named in the prediction before the write** (`53ce6b5`, EP15) so it could not be picked after the fact: parcel `a79522ab-0681-4629-a4fe-935ab4d856c2`, item `ny_m_4007306_sw_18_.5_20150522_20151109`, predicted `1.0 → 0.5`. `GET /api/v1/parcels/a79522ab…/imagery?source=naip` returned **`res = 0.5`, HTTP 200, `cache-control: no-cache`** — the `1m res` chip at `frontend/src/components/MapView.tsx:298-301` reads `50cm` for that parcel. **Fleet-wide 617 served NAIP rows moved off 1.0** (94 at 0.3, 13 at 0.5, 510 at 0.6); 688 stay at 1.0 because that is what their items say. **The class is closed rather than drained, and what stays unfixed is unchanged:** nothing refreshes an item fact either table already holds — this was a one-off heal, not the mechanism ADR rule 4 promises, remedy (a) remains unbuilt, and an upstream item-fact revision would reopen the class. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §6d.)* | **The cutover makes one copy of an item fact the served one, and insert-only makes it the oldest copy.** `scenes` is insert-only (`_ensure_scene`) and `upsert_imagery_snapshot`'s `ON CONFLICT DO UPDATE` never touches `resolution_m` (NORM-13), so the two shapes agree perfectly about any row they were *written together* from one `SelectedScene` — what step 2 proved over 12,884 production groups — and can still disagree about a row written at two different times, because **neither table has any mechanism for refreshing an item fact it already holds** (ADR rule 4 promises one; nothing implements it). **Measured locally 2026-08-29:** NAIP item `md_m_3807708_se_18_030_20230901_20231018` is served by four parcels — three carry `resolution_m = 1.0` written 2026-03 under the pre-NORM-9 constant, one carries the item's real `0.3` written 2026-08-28 after the fix. The step-1 backfill collapsed all four into **one** `scenes` row and its newest-`created_at` tie-break kept a 1.0. **After the cutover all four parcels serve 1.0** — three unchanged, the fourth changed from 0.3 m to the source constant, and user-visible as the `1m res` chip at `frontend/src/components/MapView.tsx:298-301`. That is normalization working as designed (one copy of an item fact) and picking, here, the wrong copy. **It does not block the cutover, and the reason is a production measurement rather than an argument:** the disagreement needs a NAIP row rewritten after the NORM-9 deploy against a `scenes` row written before it, and production has none — all 1,305 NAIP `imagery_snapshots` rows and all 1,102 NAIP `provenance = 'snapshot'` `scenes` rows carried 1.0 on 2026-08-29 (`STEP2-PROD-REPORT.md` §9), so every copy already agrees there. **The class will open in production the first time a NAIP selection changes**, which is NORM-13's backlog meeting NORM-9's fix. **Remedies, in order of durability:** (a) the item-fact refresh rule 4 promises; (b) a one-off heal rewriting `scenes.resolution_m` from the item; (c) accept that the first-written copy wins. This batch does (c) by default — step 3 is a read change and cannot write — and the decision belongs with NORM-13. **The population is one command to measure before deciding:** `scripts/compare_read_paths.py`'s item-fact table, run against production at `160e7ba`. `../2026-08-normalization/STEP3-REPORT.md` F1.  **2026-08-29, later the same day: MEASURED IN PRODUCTION BEFORE THE CUTOVER. The population is 0.** The harness ran against production at `c96dbf8` (Deploy A, the `160e7ba` substitute — NORM-21) over all 189 parcels and 12,884 rows, and its item-fact disagreement table came back **empty**: `resolution_m`, `capture_date`, `cog_url`, `thumbnail_url` and `cloud_cover_pct` each disagree on **0** served rows. Predicted as 0 in `PREDICTION-STEP3.md` PP12 and **disclosed there as the one non-blind claim in that prediction** — it reproduces a direct 12,884-pair measurement the pre-flight had already taken, so scoring it confirms that two routes to the number agree, not a forecast. **The row stays OPEN and the remedy list is unchanged.** Zero is a fact about today's data, not a repair: nothing refreshes an item fact either table already holds, and the class opens the first time a NAIP selection is rewritten against a `scenes` row written before the NORM-9 deploy. **A structural argument found while measuring, which is why the population is not merely small:** the 505 `enriched` scenes carry real NAIP resolutions (38 @ 0.3, ~199 @ ~0.6, 261 @ 1.0) and would disagree loudly with the source constant — but they are **never a `parcel_scenes` primary**. Primaries are 12,881 `snapshot` + 3 `selection`, `enriched` **0**; enriched rows appear only as mosaic components (540 of 613 references). So the disagreeing population is structurally excluded from the served value, and the heal below is what would change that. **Next scheduled work, before step 4:** the snapshot-enrichment heal (this row + NORM-13's `scenes` arm + NORM-7's footprint backlog, one pass). `../2026-08-normalization/STEP3-PROD-REPORT.md` §3, §8.  **2026-08-29, later: the class is CLOSED LOCALLY, at the exact witness this row names. Production is pending.** Remedy (b) — "a one-off heal rewriting `scenes.resolution_m` from the item" — is what shipped, as one pass with NORM-7's footprint backlog and NORM-13's `scenes` arm (`24b7e48`). **NAIP item `md_m_3807708_se_18_030_20230901_20231018` now carries `resolution_m = 0.3`, and all four parcels serving it read 0.3** — the row that read `1m res` after the cutover reads `30cm` now. Across the local database **139 served NAIP rows moved off the 1.0 chip** (`frontend/src/components/MapView.tsx:298-301`) to a true value: 29 at 0.3, 4 at 0.5, 106 at 0.6. 177 served rows stay at 1.0 because 1.0 is what their items say. **This closes the class rather than draining it:** the served copy is no longer the oldest copy for any non-topo `snapshot` row, so a NAIP selection rewritten after the NORM-9 deploy now meets a `scenes` row that already holds the item's real resolution. **What is still true and still unfixed: nothing refreshes an item fact either table already holds.** This was a one-off heal, not the mechanism ADR rule 4 promises; remedy (a) remains unbuilt, and a future item-fact revision upstream would reopen the class. **The row stays OPEN until the same pass has run in production**, where the population was measured at 0 before the cutover and the heal has not yet run. `../2026-08-normalization/SNAPSHOT-ENRICH-LOCAL-REPORT.md` §3. |
| NORM-19 | **New — accepted, with both costs stated. Recorded because "every id the API hands out changed" reads as an incident if it is discovered rather than expected.** | **The served snapshot id is now `parcel_scenes.id`, not `imagery_snapshots.id`.** `parcel_scenes.id` is a fresh UUID per row — the backfill minted one per row (`backfill_scenes.py`), `_upsert_parcel_scene` mints one per insert — so it is *never* equal to the old id for the same served period. After the cutover the API hands out the new id at `/parcels/{id}/imagery` and `/featured` and resolves the same space at `/imagery/{id}/tiles`, `/warmup` and `/stac`. **Both ends moved in one commit** (`b1acf9a`), so the ids stay internally consistent, and the substitution was measured rather than assumed: 12,373 id pairs across four sites resolved to exactly **3,082 distinct old ids and 3,082 distinct new ids**, with no inconsistency and no collision. **The two accepted costs:** a browser holding a rendered page across the deploy has stale ids and 404s on tile requests until it refetches the listing (one page load), and every `stac:{snapshot_id}` Redis key is cold on the first request after (one refetch of an immutable STAC item, not an error). **Nothing durable held a snapshot id** — `featured_locations` computes earliest/latest at request time and the frontend reads ids out of responses it just fetched, both checked. `../2026-08-normalization/STEP3-REPORT.md` F2, §2b.  **2026-08-29, later the same day: OBSERVED IN PRODUCTION. The substitution is complete and the predicted cost was quiet.** Deploy B (`18ddb8e`, 06:37:11Z) moved the id space, and it was measured rather than assumed: **all 141 served ids across two parcels' listings resolve in `parcel_scenes` and 0 of them resolve in `imagery_snapshots`** (Stapleton 69/69/0, Navy Yard 72/72/0), `/featured`'s bounds ids are among them, and the Titiler `/stac` callback resolved a new id end to end. The production bijection behind the substitution was 51,725 id pairs → 12,884 distinct each way, 0 inconsistencies (NORM-1 above). **The 404 tail is recorded as UNOBSERVED, not absent, and the distinction is deliberate:** the API emits no per-request access line to `fly logs` and only ~17 minutes of buffer was retained, so there is no `status_code` to tally — and no browser was holding a pre-deploy page in the window, so the population was very likely genuinely zero. "No 404s were observed" is the claim the evidence supports; "no 404s occurred" is not, and future readers should not upgrade it. `../2026-08-normalization/STEP3-PROD-REPORT.md` §4, §6. |
| NORM-20 | **Resolved in the step-3 batch, and its own forward prediction is now SCORED — CONFIRMED, with the shape sharper than predicted.** *(2026-08-29, step 4: this row said "the same shape will recur when `imagery_snapshots` is dropped". It did, and the centralised `conftest.seed_served_scene` is why the recurrence was smaller: the step-3 cutover broke 23 tests, step 4's broke 52 collection-or-assertion sites but **almost all mechanically**, because the seeds had moved into one helper in between. **Three, however, could not be migrated at all, and that is the part this row did not predict:** their *fixtures* stopped being representable. `test_reconcile_replaces_a_revalidated_landsat_scene`, `test_reconcile_keeps_every_tile_of_a_naip_mosaic` and `test_reconcile_sentinel_year_scope_collapses_the_whole_year` each seeded two or more rows for one (parcel, source, period) — G3's shape — in order to prove the reconciler cleaned it up afterwards, and `UNIQUE (parcel_id, source, group_key)` now forbids that state. **The generalisation, one migration on: a test that proves a defect gets *cleaned up* dies when the defect becomes *impossible*, and the honest replacement asserts the impossibility** — here `tests/test_scenes_schema.py::test_second_row_for_one_period_is_rejected`, with each retired site naming where its coverage went. `../2026-08-normalization/STEP4-REPORT.md` F2.)* *(Superseded status, kept for the record — **New — resolved in the same batch. Method finding, and it generalizes past this migration.**)* | **A test that seeds the storage a read *used to* use keeps passing while the read stays put, and says nothing about the read once it moves.** The step-3 cutover broke 23 tests. Nineteen were mechanical — an import of a deleted function, a `patch()` naming one. **Four were findings.** `tests/test_featured.py::_seed` inserted into `imagery_snapshots` and its test asserted that `/featured` returns earliest/latest snapshot ids; after the cutover the endpoint correctly returns no bounds, so the test had been proving *that the featured query reads the table the fixture wrote*. `tests/test_imagery.py::_insert_snapshot` and `_insert_topo_snapshot` seed the rows behind **sixteen** tile-proxy, `/warmup` and `/stac` tests and did so through `upsert_imagery_snapshot`, reading the id back out of `get_imagery_snapshots` — so every one of those tests was resolving an id no serving read can resolve any more. And `test_get_imagery_snapshots_returns_sorted` / `_source_filter` tested a function that no longer exists. **The fix is a shared seed helper, not four local edits:** `conftest.seed_served_scene` writes the normalized shape and returns the `parcel_scenes.id`, because only tests that seed through a shared helper survive a storage move at all. The two tests of the deleted function are deleted with a comment at the site naming their replacements in `test_read_cutover.py`, so the coverage is traceable rather than merely gone. **Worth keeping past step 4:** the same shape will recur when `imagery_snapshots` is dropped, and again for any future storage move. `../2026-08-normalization/STEP3-REPORT.md` F3. |
| NORM-21 | **New — the deviation that made Deploy A a different commit. Resolved before the deploy; the process rule is the durable half.** | **A commit prescribed for deployment had never had the suite run at that commit.** `STEP3-REPORT.md` §9 item 1 said "deploy `160e7ba`", and CI rejected it: `tests/test_script_logging.py` — a guard requiring every script to call `configure_script_logging()` — failed there, because `scripts/compare_read_paths.py` did not call it. **The guard had only ever run at head, where the cutover had already deleted the harness**, so the single commit in the arc where the script existed *and* the guard applied was never covered by any CI run — and the plan of record named exactly that commit as the thing to deploy. Fixed as `c96dbf8` (= `160e7ba` + the logging call, with the guard test run **at that commit** before pushing); nothing about the harness's behaviour changed, its interface read back out of `c96dbf8` is the same single `--out`, and it produced the report `160e7ba` would have. **The process rule, and it generalizes past this arc:** *any commit prescribed for deployment gets the suite run at that commit, not only at head.* A plan naming a historical sha for deployment is naming a state no CI run has ever covered, and a green suite at head says nothing about it — least of all in an arc where a later commit deletes a file an earlier one introduced. Writing "deploy `X`" into a report is a claim that `X` is deployable, and this batch is the demonstration that the claim can be false while every visible signal is green. `../2026-08-normalization/STEP3-PROD-REPORT.md` F1. |
| NORM-22 | **RESOLVED for the deploy-triggered instance — remedy (a) merged (`0f193be`), deployed (`174892cc`, 2026-08-29 17:41:26Z) and CONFIRMED IN PRODUCTION on all three of its prediction's clauses. The class itself stays open: a mid-traffic 429 storm still hits the 2.0 s wall.** | **A deploy empties the in-process SAS container-token cache, and the request path's signing budget cannot absorb a throttled re-mint.** Observed 2026-08-29 at 06:39:42–44Z, **2 minutes 42 seconds after the step-3 cutover deploy** (machines restarted 06:37:44Z and 06:38:02Z): one Landsat tile request drew `429 Too Many Requests` on `…/sas/v1/token/landsateuwest/landsat-c2` twice, with PC advising `wait_s` 19.0 then 18.0 against `SIGN_WAIT_REQUEST`'s **2.0 s** budget and only 0.24 s spent — so `_sas_get` gave up immediately, `Band signing failed after retries` for `[red, green, blue]`, Titiler returned 500, and the client got a **502**. `naipeuwest` and `sentinel2l2a01` had minted cleanly at 06:39:02–03Z; `landsateuwest` minted successfully at 06:39:51Z, **7 seconds later**, and a retry of the same id at the same tile coordinate returned a 200 PNG. **The cutover is not implicated and three independent facts say so:** the snapshot id resolved (the request reached band signing *for that row*, which requires the `/stac` callback to have found it in `parcel_scenes`), the failing stack ends at `app/services/stac.py:429` in code this batch did not touch, and the retry succeeded on the same id. **Why it matters more than one 502:** the cache is per-process and in-memory, so **every deploy opens this window**, and it stays invisible unless something requests a tile inside it — which is exactly how NORM-16 could record a clean 189-parcel sweep while nothing was fixed. **Remedies, in order of durability:** (a) mint container tokens for the four known `(account, container)` pairs at startup, closing the window before the machine takes traffic; (b) persist the token cache in Redis, where `stac:{id}` already lives, so a deploy does not cold-start it; (c) raise `SIGN_WAIT_REQUEST` past PC's advised wait, which converts a fast 502 into a slow tile and is the worst of the three. **Not fixed here** — it is a change to the request path's retry policy, outside step 3's scope, and every remedy trades a user-visible 502 against a user-visible delay. The decision belongs with whoever owns NORM-16. `../2026-08-normalization/STEP3-PROD-REPORT.md` §5, F2. **2026-08-29, later the same day: remedy (a) BUILT on branch `norm22-startup-mint`, NOT MERGED, NOT DEPLOYED.** `schedule_startup_mint()` fires a background mint per container from lifespan on API boot, into the same Redis-backed cache `_container_token` reads (`sas-token:{account}/{container}`); never blocks or fails startup — a mint that exhausts `SIGN_WAIT_BATCH` (60 s) is logged and left for on-demand re-mint, today's behaviour. **Scope, stated honestly: this closes the deploy-triggered instance of the class, not the class** — a sustained 429 storm mid-traffic still hits the request path's 2.0 s wall (O1 act two / G4 territory, untouched). **Two corrections to this row's own mechanism claim, made reading `stac.py`, not re-derived from the incident:** the container-token cache is Redis-backed, not in-process or per-process (`e8c857c`/`2168124`, both ancestors of the incident sha `c96dbf8` — Redis is a separate Fly app, unaffected by an API/worker deploy), so "a deploy empties the cache" is not the literal mechanism; the more defensible read is idle-period TTL expiry (~45 min) that a deploy's own post-deploy traffic is likely to trip first in a low-traffic app. And there are **three** known `(account, container)` pairs, not four — `naipeuwest/naip`, `sentinel2l2a01/sentinel2-l2` (this row's own `sentinel2l2a01/sentinel2-l2a` has a stray trailing "a" against every other production reading), `landsateuwest/landsat-c2`. Neither correction changes the remedy's validity. Tests: 5 new, delete-the-fix (`test_startup_mint_populates_cache_for_every_derived_container`, a 429-that-outlasts-budget failure test asserting no startup exception and 3 distinct failure log lines, a recoverable-429 retry test, and the load-bearing one — `test_request_path_finds_a_pre_minted_token_without_re_minting`, asserting zero PC calls on first request after boot). **Verified locally**: `docker compose restart api` → 3 "SAS container token minted" + 3 "SAS startup mint succeeded" lines at boot (both restarts, since `--reload` fired twice); a real Landsat tile request immediately after (`/api/v1/imagery/34a1995e-a8c2-440e-ae0b-5b9e85e55306/tiles/8/60/95`, `200`) produced **zero** further "SAS container token minted" lines. **Verification against the actual failure mode (post-deploy, cold window) is deferred to the next production deploy** — `PREDICTION-NORM22.md`. Report: `../2026-08-normalization/NORM22-REPORT.md`. **2026-08-29, 17:41–17:52Z: SCORED IN PRODUCTION, CONFIRMED on all three clauses — and the window contained the failure mode's own trigger rather than merely being quiet.** The `174892cc` deploy carries `06f8f59` via the merge `0f193be` and is the "next production deploy" `PREDICTION-NORM22.md` defers to. Clause 1: **6 of 6 `"SAS startup mint succeeded"`** lines — three containers × two API machines — **0 `"SAS startup mint failed"`**, each preceded by its own `"SAS container token minted"` line, and every mint landing before its machine's N = 10 min window opened (last at 17:42:19.034Z). No container-name mismatch; `sentinel2l2a01/sentinel2-l2` confirmed against a second production reading, so this row's own trailing-`a` correction holds. Clause 2: **0 cold-cache 502s**, and **not vacuous** — the request path was exercised inside the window on purpose, a Landsat tile (`/api/v1/imagery/cc8292b9-eafb-4509-a306-055084b04542/tiles/8/47/102`, scene `LC09_L2SP_037037_20260817_02_T1`) at **17:47:22Z, 5 min 23 s after `825d69b7e46618` booted**, returning **200 / 76,732 bytes / 4.18 s** on the same route, source and signing path as the 06:39:42Z 502. Clause 3: **0 `"retry exceeds wait budget, giving up"`**. **The reading worth more than the three zeros:** at 17:41:59.793Z — 0.42 s after `Application startup complete` — `825d69b7e46618`'s startup mint for `landsateuwest/landsat-c2` drew a 429 on the *same endpoint as the original incident*, backed off `wait_s=8.43`, drew a second 429 at 17:42:08.840Z, backed off `wait_s=1.11`, and minted at 17:42:10.111Z with `ms=10563`. **10.5 s of throttled signing fits `SIGN_WAIT_BATCH` (60 s) and exceeds `SIGN_WAIT_REQUEST` (2.0 s) by 5× — pre-fix, that same 429 arriving on the first post-deploy Landsat tile is the 502.** The fix converted it into a ten-second boot delay nobody could observe. `48e0de9a713918`, minting 19 s later, met no 429 at all. **Coverage is a count, not a floor, and that was proved rather than assumed:** `fly logs --no-tail` returns a capped 100-line page that on this app spans 07:54:34Z → the buffer head continuously, and a probe `ssh` at 17:54:09Z appeared in the next capture, establishing that the empty span 17:47:16Z → 17:54:09Z is *no lines emitted*. Capture committed unedited: `../2026-08-normalization/norm22-deploy-window.txt`; scoring in `PREDICTION-NORM22.md`'s Observed half, prediction half untouched. **Scope unchanged and not to be over-read:** the 429 absorbed here arrived *at boot*, where the 60 s budget applies; a sustained storm mid-traffic is O1 act two / G4 and this observation says nothing about it. And "confirmed" means the observable window was clean, which is true under either candidate mechanism (deploy-emptied cache or idle TTL expiry) — the session did not discriminate between them. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-2.md` §4. |
| NORM-23 | **New — an upstream state change that falsifies a committed prediction, in the good direction. Nothing to fix; a lot to stop citing.** | **The Planetary Computer's HTTP 403 on the geometry audit's six NAIP items is gone, and Appendix C's "unassessable" class is empty.** `../2026-08-geometry-audit/FINDINGS.md` Appendix C recorded **17 rows across 6 distinct items, years 2012-2021, unassessable because PC answered 403** on 2026-08-12; they were counted as unassessed, not as passes, and the six have been quoted since as the floor of every later pass's unmatched remainder. `PREDICTION-SNAPSHOT-ENRICH.md` P3 predicted they would be the floor **and the ceiling** of the snapshot-enrichment run's remainder, and disclosed in advance that this was a forecast that a 2026-08-12 measurement still held rather than a reading of today's catalogue. **It did not hold: all six returned 200.** The dry run resolved **1,031 of 1,031 rows with zero 403s**, and three of the six were then probed directly with `curl` against `.../collections/naip/items/{id}` — `ut_m_4011118_sw_12_1_20160627_20161017`, `va_m_3807708_se_18_1_20120511_20120709`, `ut_m_4011125_sw_12_060_20211105` — **200 each**. All six now carry a real `ST_Polygon` footprint locally, and the two whose filename token is `060` were corrected from 1.0 to 0.6. **What this does NOT establish:** the geometry audit was not re-run. Whether those six items' footprints actually cover the parcels serving them is still unanswered — it is now answerable by a query over `scenes` instead of a refetch, which is ADR rule 4's promise arriving, but nobody has asked it. **Two consequences for the record.** (1) Every prediction that cites "the six forbidden items" as a known floor is now citing a class of size zero, and the production run must not inherit it. (2) `enrich_synthesized_scenes.py`'s item-403 fall-through branch — recorded in NORM-7 as never exercised live, 0 occurrences across 88 local + 1,515 production resolutions — has still never fired, and now has one fewer population that could ever fire it. `../2026-08-normalization/SNAPSHOT-ENRICH-LOCAL-REPORT.md` F1.  **2026-08-29, CONFIRMED IN PRODUCTION.** The production dry run resolved **5,387 of 5,387** catalogued ids with **zero 403s** — a queue 5.2× the local one, including all four of Appendix C's six items that exist in production (the two `ut_m_4011…` items are not in the production population). The production prediction (`82cbda9`) derived 0 from the mechanism rather than inheriting it, cited no document as a floor, and was written while the dry run was in flight and before any of its output was read. **The item-403 fall-through branch has still never fired live**, now across 1,515 + 88 + 1,031 + 5,387 resolutions. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT.md` §11. **2026-08-29, CONFIRMED A SECOND TIME, INDEPENDENTLY.** A second production dry run (17:56:01→18:14:02Z, after a deploy and eighteen hours later) resolved **5,387 of 5,387 with zero 403s** again, and **zero 404s** again — every catalogue quantity reproduced to the row. The item-403 fall-through branch has still never fired live, now across 1,515 + 88 + 1,031 + 5,387 + 5,387 resolutions. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-2.md` §5. **2026-08-29, CONFIRMED A THIRD TIME.** A third production dry run (18:55:49→19:13:48Z, on `44a9eeb`) resolved **5,387 of 5,387 with zero 403s and zero 404s** again, and the execute's 200-row batch 1 met neither. The item-403 fall-through branch has still never fired live, now across 1,515 + 88 + 1,031 + 5,387 + 5,387 + 5,387 resolutions. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §4. |
| NORM-24 | **New — resolved in the same batch (`65a6d3d`). Method finding, and it generalises past this script.** | **A script's import path is not exercised by any local command, because the container and CI do not have the same filesystem.** `scripts/` is a **sibling** of `backend/`, not a child. In the container that distinction does not exist: `PYTHONPATH=/app` and `docker-compose.yml` mounts `./scripts` at `/app/scripts`, so `import scripts.shared.stac_fetch` resolves. **CI runs `cd backend && uv run pytest`**, where the repo root is one level up and on nobody's path — so the two enrichment script tests fail **at collection** with `ModuleNotFoundError: No module named 'scripts.shared'` while every local signal (full suite in the container, `make lint`, `mypy`) is green. Verified in both directions against a clean `git ls-files` export run with `PYTHONPATH` unset from `/repo/backend`: **734 passed with the fix, 2 collection errors without it.** The fix is four lines in `backend/tests/conftest.py` putting the repo root on `sys.path` when it is not already there, keyed on **`scripts/seed.py` existing** — a file, not the directory, because a stray empty root-owned `backend/scripts/` mountpoint exists on the dev machine and a directory test matches it. **This is NORM-21's shape one layer down.** NORM-21 was "a commit prescribed for deployment was never tested at that commit"; this is "a code path was never tested in the environment that runs it". **The durable rule: a change to how a script resolves its imports has to be exercised in CI's layout, not only in the container's.** `../2026-08-normalization/SNAPSHOT-ENRICH-LOCAL-REPORT.md` F2. |
| NORM-25 | **New — resolved in the same batch (`65a6d3d`) by not using the name. Minor, and the near-miss is the whole entry.** | **`.gitignore`'s boilerplate `lib/` rule claims `scripts/lib/` at any depth.** The extracted shared fetch module was first written to `scripts/lib/stac_fetch.py`; `git add` refused it, because `.gitignore:13` is the Python-packaging rule `lib/` and a pattern with no leading slash matches at every level, not only the repo root. **The refusal was loud only because the path was named explicitly.** `git add -A` or `git commit -a` would have said nothing, and the result would have been a commit whose tests pass locally, whose CI fails on import, and whose deployed image is missing a file `Dockerfile.fly`'s `COPY scripts/ /app/scripts/` would otherwise have carried — a defect visible for the first time in production. The module is `scripts/shared/stac_fetch.py`. **Recorded rather than fixed:** narrowing the rule to `/lib/` is a change to a shared ignore file for one directory's benefit, and `scripts/shared/` costs nothing. The thing worth keeping is that a new top-level directory under `scripts/` should be checked against `.gitignore` before it is relied on. `../2026-08-normalization/SNAPSHOT-ENRICH-LOCAL-REPORT.md` F3. |
| NORM-26 | **New — RESOLVED 2026-08-29 by the owner pushing `main` (deployed `5aa24ff`); the gate then passed on all three checks. Kept as the record of the class.** *(Attempt 3, 2026-08-29 17:43Z: gates pass again at a higher standard — health sha `174892cc` **is** the pushed head and contains both `fb72aaa` and the NORM-22 merge `0f193be` by `merge-base --is-ancestor`; `GH_SHA=174892cc…` on 4 of 4 machines **with identical image digests within each app**, so label and bytes agree; and the image was opened per machine, finding `scripts/shared/stac_fetch.py` and the NORM-27 guard at `:632`. **The gate's own limit, now demonstrated: it proved the fix's text is deployed and could not prove the fix works** — that took running it, and it does not (NORM-27, NORM-29). An image-inspection gate answers "is this commit here", never "is this commit correct".)* *(Attempt 2, same day: gates a/b/c all pass — health sha = pushed head = `5aa24ff` containing `24b7e48` and `65a6d3d`, `GH_SHA` identical on 4 of 4 machines across both apps, and `scripts/shared/stac_fetch.py` present **and importable** in the image. The run then stopped later, at item 3, for an unrelated reason — NORM-27.)* | **A run was authorized against a deploy state that does not exist: the snapshot-enrichment heal was never pushed, so it is in no image.** The 2026-08-29 production session's prompt opened *"built, locally scored 1,031 → 0 … and pushed. CI has deployed"*. The first half is true; **the second half is false.** `git ls-remote origin main` returns `cd45e28` — unmoved — and `git branch -r --contains` finds **none** of the four heal commits (`65a6d3d`, `24b7e48`, `93ff05c`, `c16f570`) on any remote ref, after a fresh `git fetch`. All three sub-gates failed on that one cause: `/api/v1/health` serves `sha=18ddb8e` (an *ancestor* of local HEAD, five commits behind the heal — the wrong direction); `GH_SHA=18ddb8e` on **all four machines of both apps**, consistent but wrong (NORM-16's split-sha class did **not** recur); and `fly ssh -C "ls -la /app/scripts/"` shows **fifteen files, no subdirectories** — no `shared/`, no `enrich_snapshot_scenes.py`. **This is NORM-21's family, third member.** NORM-21: a commit prescribed for deployment was never tested at that commit. NORM-24: a code path was never tested in the environment that runs it. This: **a run was authorized against a deploy state nobody verified had happened** — and the prompt's own list of "facts to re-verify rather than inherit" did not include the deploy claim, which sat in the framing sentence instead. **Why it cost three reads and not an incident:** the gate is first and is stated as STOP. **Why it is a row anyway:** the absent-script case fails loudly (`python: can't open file`); the dangerous near-neighbour is a stale sha where the script *is* present from an earlier deploy, and 5,387 rows are then written by older code than the one that was locally scored. That is why the gate inspects the artifact and not only the label. **The durable rule:** a prompt's claim that something is pushed and deployed is a claim about two systems the authoring session did not control — `git push` is the owner's and CI is asynchronous — so it is re-verified before it is relied on. **Unblocked by:** a push of `main` and a CI deploy, both the owner's; then `GH_SHA` containing `24b7e48` on all four machines and `shared/` present in `/app/scripts/`, after which items 2–8 of that prompt run unchanged. **Secondary, not the blocker:** `origin/main`'s own tip `cd45e28` is also undeployed (the image is its parent), docs-only so no code differs; whether its workflow ran, was path-filtered or failed is undetermined — `gh` is not installed on the dev machine. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT.md` F1. |
| NORM-27 | **Resolved (`1b59af7`), deployed.** *Set by the reconcile, 2026-12-12. Earlier status follows.* *(2026-08-29, later still: superseded again — the NORM-29 fix is IN, LOCALLY TESTED, NOT DEPLOYED.** `1b59af7` changes the import to `from sqlalchemy.exc import OperationalError` and corrects the test group to construct/derive the exception the way SQLAlchemy actually raises it, including a new cross-layer test that forces a real `Session.__exit__` failure rather than importing a class by agreement. Delete-the-fix re-verified: reverting the import to `psycopg2.OperationalError` with the corrected tests in place turns 3 tests red (not 2 — the new cross-layer test also fails, since it derives the class from a real teardown rather than an import). Suite green (26 passed), `ruff`/`mypy` clean, local dry run `.rc` = `0` on the (still-empty) local queue. **Still open until deployed and re-run in production**: this session had no production access, made no push, and the reaped-connection failure mode this fix targets remains unverifiable by any local run (queue 0, needs an ~18-minute idle session against a real database that reaps it). See NORM-29's row for the corresponding status and `../2026-08-normalization/SNAPSHOT-ENRICH-EXIT-FIX-REPORT-2.md`.)* **STILL OPEN as of the prior session. `fb72aaa` is deployed and INERT — it catches an exception the code cannot raise, and the defect reproduced unchanged in production on 2026-08-29 at 18:14:02Z.** (2026-08-29, second production dry run, `174892cc` deployed: 5,387/5,387 matched, 0 403s, 0 404s, 0 errors, 527 rewrites, report rendered, structlog summary emitted, 1,081 s — **and `.rc` reads `1` again**, from the same unhandled `sqlalchemy.exc.OperationalError: SSL connection has been closed unexpectedly` out of `Session.__exit__`, escaping through the very `try` written to catch it. **Mechanism, exact:** `enrich_snapshot_scenes.py:115` is `from psycopg2 import OperationalError`, and SQLAlchemy never raises that class — it catches the DBAPI error and re-raises its own wrapper, `sqlalchemy.exc.OperationalError`, which carries the psycopg2 error as `__cause__` but is **not a subclass of it**. Verified both directions: `issubclass(sqlalchemy.exc.OperationalError, psycopg2.OperationalError)` is `False` and so is the converse; the MRO is `OperationalError → DatabaseError → DBAPIError → StatementError → SQLAlchemyError → Exception`. **The guard at `:625` can never match, so the fix has no effect at all on the failure it was written for** — not a partial fix, an inert one. **Why 25 green tests and a delete-the-fix pass missed it:** `backend/tests/test_enrich_snapshot_scenes.py:57` imports the **same wrong class**, so `teardown_error=OperationalError(...)` at `:622`/`:665` raises `psycopg2.OperationalError`, which the guard does catch — the tests score a correct red/green on a guard that cannot fire in production. **The test and the code share the assumption, so the test can only confirm it.** The local verification could not have caught it either: the local queue is 0, the run finishes in seconds, the session never idles long enough to be reaped, and **no `OperationalError` of any class was ever raised** — `.rc` read `0` because nothing went wrong, not because the guard worked. **The fix:** `except sqlalchemy.exc.OperationalError` (or a tuple with both), with the test raising the SQLAlchemy class and delete-the-fix re-run against it. **Not applied in-session** (prompt constraint: script bugs against prod data are stop-and-report). `--execute` remains unspent for a third consecutive session. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-2.md` F1.) **Superseded status, kept for the record —** ~~FIXED LOCALLY, `fb72aaa` (2026-08-29) — committed, not pushed, not deployed:~~ `main()` now wraps `with SessionLocal() as db: out = run(...)` in `try/except OperationalError`: an error during the run (before `out` is assigned) still re-raises and exits nonzero unchanged; an error at teardown *after* `run()` returned is caught, logged once as `teardown_operational_error_after_completed_run`, and the exit code is still `1 if out.errors else 0`. Session-per-batch was considered and rejected — batching already commits every ~200 rows and the resume mechanism is queue re-derivation, not the exit code, so the SIGKILL-tested kill/resume semantics (`test_a_killed_run_does_not_refetch_committed_rows`, `test_each_batch_commits`) are untouched. Four new tests, delete-the-fix verified (reverting the script to pre-`fb72aaa` makes two of them fail): teardown error after a clean run → exit 0 with the log event; teardown error after a run with `errors=1` → still exit 1 (teardown catch does not mask a run failure); error during the run itself → still propagates uncaught; `errors=3`, no teardown error → exit 1. `docker compose exec -T api python -m pytest tests/test_enrich_snapshot_scenes.py -q`: 25 passed. `make lint` (ruff, mypy) clean. Local dry run re-run end to end (queue is 0 locally, so 0 fetches — the point was the exit path, not the matching logic): report renders, `.rc` reads `0`. **Still needed before NORM-13's blocked-by and NORM-7's `--execute` unblock:** push, CI deploy, and NORM-26's image-inspection gate (not the health-sha label) confirming `plotline-worker` is running `fb72aaa`. `../2026-08-normalization/SNAPSHOT-ENRICH-EXIT-FIX-REPORT.md`.* *(2026-08-29, **CLOSED BY MEASUREMENT IN PRODUCTION**. The NORM-29 fix is deployed as `44a9eeb` (image-inspected on all three reachable machines: `:116 from sqlalchemy.exc import OperationalError`, guard at `:625`, and the only remaining `psycopg2` string in the file is inside the NORM-29 comment at `:631`), and the third production dry run **met the failure and survived it**. 18:55:49→19:13:48Z, 5,387/5,387, 1,079 s: the structlog summary landed at 19:13:48.481Z, `teardown_operational_error_after_completed_run` was logged with its traceback at **19:13:48.483Z**, and **`.rc` read `0`**. That is a true positive — the reaped connection occurred, the guard caught it, `sys.exit(1 if out.errors else 0)` was reached — not a quiet run that merely avoided the bug, which is the distinction the local check could never make. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §4.)* | **`scripts/enrich_snapshot_scenes.py` exits 1 on a run in which every row succeeded, because the process dies closing its database session after the work is done.** Production dry run, 2026-08-29 07:44:19→08:02:19Z, 5,387 rows: `batch 27: 5387/5387 fetched, 5387 written, 0 unmatched, 0 error(s)`, the full report rendered, the structlog summary emitted (`errors=0 footprints=5387 resolutions=527 unmatched_403=0 unmatched_404=0`) — **and then** `psycopg2.OperationalError: SSL connection has been closed unexpectedly`, raised from `Session.__exit__` → `close` → `_connection_rollback_impl`, propagating out of `with SessionLocal() as db:` at `enrich_snapshot_scenes.py:614`. **Mechanism:** `main` opens one session and holds it for the whole run; in dry-run mode **nothing is ever committed**, so the connection idles for 18 minutes while the pass talks only to the Planetary Computer, and Neon/pgbouncer reaps it. **Why the exit code is the finding:** `sys.exit(1 if out.errors else 0)` (`:622`) is **never reached**, so the process exits 1 from an unhandled traceback — violating the script's own docstring contract at `:99` ("exits non-zero if any row ended in `error`") in the direction that matters. **`errors=0` and `.rc` says `1`.** **This is the "'complete with zero' and 'failed' are different states" norm meeting its mirror image**, and it landed on the first production exit status this arc ever *read* rather than inferred (PP14, `../2026-08-normalization/STEP3-PROD-REPORT.md` F3). The report says success, the `.rc` says failure, both are the run's own output, and only the third artifact — the stdout capture — adjudicates. **Why it blocked `--execute`:** not corruption risk — batching means committed rows stay committed (exercised under SIGKILL locally) and the re-derived queue is the resume mechanism. It blocked because `.rc` is precisely how a detached production write was to be told "finished" from "died partway", and that instrument is now known to lie. **The `--execute` exposure is smaller but the same:** commits every ~200 rows exercise the connection throughout, so the 18-minute idle window does not exist mid-run, but the teardown at `:614` is identical — the likely shape is all 27 batches committing, queue 0, **and still exit 1**. Verifiable only by re-deriving the queue, which is a reconstruction rather than a reading. **Not fixed in-session** (prompt constraint: script bugs against prod data are stop-and-report). The fix is a session per batch, or an `OperationalError` guard in teardown, or both — with tests and a deploy. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT.md` F2. |
| NORM-28 | **New — open. Minor, and it nearly produced a false report in this very session.** | **`fly ssh console -a <app> -C …` chooses a machine, and `/tmp` is per-machine, so a read of a detached run's artifacts can land where they do not exist.** `log0s-plotline-api` has two machines. Every command in the 2026-08-29 session landed on `825d69b7e46618` until the read immediately after the dry run finished, which printed `No machine specified, using 48e0de9a713918` and returned `cat: /tmp/snapshot-enrich-prod-dryrun.rc: No such file or directory` / `ls: cannot access '/tmp/snapshot-enrich-prod-dryrun.*'`. **Read literally that says the run left nothing behind** — no report, no log, no exit code — about a run that had written all three thirty seconds earlier. **This is NORM-8's family with the failure moved one step later.** NORM-8: a killed client is neither a killed nor a rolled-back run. This: **a read on the wrong machine is not an absent run.** Both mistake an artifact of the client for a fact about the remote process. **The durable rule: a detached run and every read of its artifacts must pin `--machine <id>`.** Prior reports in this arc *record* the machine they ran on (`../2026-08-normalization/ENRICH-PROD-REPORT-2.md` §8) but the launch recipe never *pinned* it, so single-machine correctness has been luck; `plotline-worker` has two machines as well. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT.md` F3. **2026-08-29, RULE FOLLOWED WITHOUT EXCEPTION in the next session.** Every `fly ssh console` in the 17:43–18:40Z session pinned `--machine` — the gate's per-machine image inspections, the read-only probes, the detached launch, and every read of the run's report, log and `.rc`. No "No machine specified" line was emitted and no artifact was reported missing. **A second per-machine trap found the same way:** the image has **no `ps`**, so verifying a detached run's process needs a `/proc/*/cmdline` scan (`for p in /proc/[0-9]*; do tr "\0" " " < $p/cmdline; done`), not a `ps`-and-`grep` pipeline. A `ps: not found` under a `grep -c` pipeline returns **`0`** — indistinguishable from "the run is gone" — which is NORM-28's own confusion (an artifact of the client read as a fact about the remote process) arriving through a different door. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-2.md` §5, §10.4. *Later (2026-12-12): the API has one machine now. The worker has two, so the risk moved there.* |
| NORM-29 | **Resolved (`1b59af7`), deployed.** *Set by the reconcile, 2026-12-12. Earlier status follows.* **FIXED, TESTED, AWAITING DEPLOY** (2026-08-29, `1b59af7`, local-only session, no production access). The guard now imports `sqlalchemy.exc.OperationalError`; the test group constructs the teardown error the way SQLAlchemy builds one (`orig` = a `psycopg2.OperationalError`, `__cause__` set to match), and a new test, `test_wrapped_error_matches_a_real_session_exit_failure`, applies this row's own rule directly — it forces a real `Session.__exit__` failure (a SQLite connection whose driver `rollback()` raises) and asserts the guard's imported class against what SQLAlchemy's own translation layer produces, rather than importing a class by agreement with the code under test. Delete-the-fix re-run against the corrected tests: reverting the import to `psycopg2.OperationalError` turns 3 tests red (`test_teardown_operational_error_after_success_exits_zero`, `test_run_errors_and_teardown_error_both_exit_nonzero`, and the new cross-layer test) — the premise now travels with the fix. Suite green (26 passed), `ruff check`/`ruff format --check`/`mypy` clean, local dry run `.rc` = `0` (queue is 0 locally; this does not exercise the reaped-connection path, which needs an ~18-minute idle session against a real database — unverifiable by any local run, as this row already said). **Not yet proven in production**: no push, no deploy, no image-inspection gate, no production dry run re-read. `../2026-08-normalization/SNAPSHOT-ENRICH-EXIT-FIX-REPORT-2.md`. Superseded status, kept for the record — The method finding behind NORM-27's inert fix, and it generalises past this script.** *(2026-08-29, **DEPLOYED AND CONFIRMED IN PRODUCTION**, superseding the AWAITING DEPLOY status below. `1b59af7` is an ancestor of the serving sha `44a9eeb`; the guard was verified in the deployed image, not merely in the repo; and the fix was then exercised by the exception it was written for — `sqlalchemy.exc.OperationalError` from `Session.__exit__` on a reaped connection, caught and logged at 19:13:48.483Z, exit code `0`. The row's own rule is what made this possible: the cross-layer test derived the class from a real teardown rather than an import, and production then raised exactly that class. **The corollary in this row is also now discharged** — the fix that could not be verified by any local run has been verified by the only run that could do it.)* | **A `delete-the-fix` test can score a perfect red/green on a handler that cannot fire in production, when the test and the code share the same wrong exception class.** `scripts/enrich_snapshot_scenes.py:115` and `backend/tests/test_enrich_snapshot_scenes.py:57` both read `from psycopg2 import OperationalError`. The test raises that class at the teardown seam; the guard catches that class; remove the guard and the test goes red. **Every signal is correct and the conclusion is false**, because the runtime raises `sqlalchemy.exc.OperationalError` — SQLAlchemy's wrapper, holding the psycopg2 error as `__cause__`, and a subclass of neither direction (verified both ways). **The test proved the guard is load-bearing for the exception the test raises. Nothing asserted that this is the exception production raises**, and that assertion is the whole content of an exception-handling fix. **This is NORM-21/NORM-24's family, third member and the sharpest.** NORM-21: a commit prescribed for deployment was never tested at that commit. NORM-24: a code path was never tested in the environment that runs it. This: **a handler was never tested against the exception its runtime actually throws.** All three are the same failure of realism — the test's world and production's differ in exactly the dimension the fix is about, and every local signal is green. **The durable rule: an exception handler's test must obtain the exception from the layer that raises it, not from an import the handler and the test agree on.** For a DBAPI error surfaced through SQLAlchemy that means the `sqlalchemy.exc` class, or a real reproduction — and here a real reproduction is not available locally at all, because the local queue is 0 and the failure needs an ~18-minute idle session to be reaped. **A corollary worth keeping separately:** a fix verified only by a local run that never triggers the failure has been verified by nothing; `SNAPSHOT-ENRICH-EXIT-FIX-REPORT.md`'s local check reported `.rc` = `0` on a run in which no `OperationalError` of any class was raised, and that reading was compatible with the fix being inert. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-2.md` F1. |
| NORM-30 | **RESOLVED IN PRODUCTION — deployed, and the fixed instrument ran against production leaving the pool clean.** *(2026-08-29, 20:39Z: the fix is deployed at `92ecf19` — `71eb335` and `0c56d5d` both verified ancestors of the serving sha, `GH_SHA` matching on all four machines of both apps, and the **deployed** `/app/scripts/snapshot_reads.py` opened and grepped on three running machines: the only surviving mention of `SET default_transaction_read_only` is `:41`, the docstring narrating its own history, and `:69` is `READ_ONLY_STATEMENT = "SET TRANSACTION READ ONLY"`, with no `set_session`, no `SET SESSION` and no `.commit()` anywhere in the file. **The instrument then ran in production for the first time since it caused the incident** — `snapshot_reads.py --baseline reads-t0.json --out reads-t2.json`, exit **0**, `stats_reset` `None` at both ends — **and it left the pool clean.** From a separate process afterwards, eight sequential fresh engines from each app: **0 of 16 read-only**, `default_transaction_read_only = off` with `pg_settings.source = default` on every sample, i.e. never set at all rather than reset. The sample is not a lucky miss: all sixteen landed on backend pid **659**, the same backend the instrument and both of this session's read-only probes borrowed — **the connection that carried the read-only transaction is the connection that was checked**. Under the old statement the equivalent reading came back `on` 24 of 24. **The per-transaction probe shape is also now exercised in production**: `SET TRANSACTION READ ONLY` as the transaction's first statement, then the `UPDATE … WHERE false` proof *inside that same transaction* on a savepoint, reading `txn_ro = on` and `default_ro = off` **at the same instant** — the pair the old probe could never show, because its `on` was `default_ro`. `../2026-08-normalization/NORM31-PROD-REPORT.md` §1c, §6a, §6b.)* *(Superseded status, kept for the record — **Resolved in code, NOT YET DEPLOYED — the leaked flag is cleared, the code site is fixed, and the rule is codified.** 2026-08-29, later still: **repo fixed and rule codified, locally only.** `scripts/snapshot_reads.py` no longer issues a session GUC — `71eb335` replaces the committed `SET default_transaction_read_only = on` with **`SET TRANSACTION READ ONLY`** as the transaction's first statement, which is gone at COMMIT and so cannot outlive the connection's lease; the `db.commit()` that pushed the old setting onto the pooled backend is deleted. Transaction-scoped was chosen over dropping the `SET` entirely so the guarantee survives a future edit that adds a write, and so it is testable — reasoning in the report §1. **Grep-for-the-shape: the code population is one site, and it is complete.** `scripts/compare_read_paths.py`, cited as a user of the flag in the NORM-1 row, was deleted at the step-3 cutover and is historical. **Guards, `backend/tests/test_pooler_safe_reads.py` (`71eb335`):** three textual tests — no script and no `app/` module issues a session-level `SET`, legitimate as a grep-shape for the same reason as `test_script_logging.py`'s root-handler guard (the property is which statement the source sends, and observing the leak itself needs a pooler the local rig does not have), with a fixture asserting the regex catches all three original forms and admits `SET LOCAL`/`SET TRANSACTION`; plus one behavioural test against a real Postgres proving, **on one connection**, that the write fails inside the transaction and that `transaction_read_only` and `default_transaction_read_only` are both `off` in the next transaction on that same backend. SQLite can express neither half (NORM-29), so the behavioural half skips without `TEST_POSTGRES_URL` and **fails rather than skips under `CI`**, which sets it (`.github/workflows/deploy.yml:171`). **Delete-the-fix performed: restoring the two original lines fails two tests** — the textual guard and the Postgres test. Suite **750 passed / 3 skipped**; ruff and mypy clean. **The rule is in CLAUDE.md (`0c56d5d`)**, next to the SHA-pinning rule: session-level `SET` of **any** GUC is forbidden on production connections, read-only intent is per-transaction, and the `UPDATE … WHERE false` proof runs *inside that transaction* — widened from the finding because §2b of the report found `statement_timeout` set the same way in the same quoted method, a leaked-timeout hazard of the same class. **Frozen docs left unedited but listed** in the report §2b, with `docs/audits/2026-08-ops-audit/FINDINGS.md:622` and `docs/audits/2026-08-security-audit/REMEDIATION-1.md:150` flagged as **copy-paste hazards** — they quote the old statements as a runnable access method. **The pool is clean by the readings already in the record** — 0 of 8 read-only from both apps at 19:30:49Z and 19:30:57Z, and `default_ro: off` in the post-run probe's own session at 19:52:27Z (`../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §6d, §7); **this session took no new reading and asserts no later timestamp** (report §5). **DEPLOY STATE: the fix is committed and not deployed.** Running `scripts/snapshot_reads.py` in production today still executes the old committed session GUC and would re-poison the pool, so **the step-4 cooling reading is unblocked pending deploy, not unblocked now.** `../2026-08-normalization/NORM30-FIX-REPORT.md`.)* *(2026-08-29, earlier: **the leaked flag is CLEARED; the class is NOT fixed.** Under an authorization obtained mid-session, 30 sequential connections issued `COMMIT` / `DISCARD ALL` / `SET SESSION CHARACTERISTICS AS TRANSACTION READ WRITE` at 19:29Z; verified afterwards `SELECT`-only from **both** apps — **0 of 8 read-only** at 19:30:49Z and 19:30:57Z — and again by the post-run probe's own session state at 19:52:27Z (`default_ro: off`). No data row was touched by the clear. The heal was then resumed and completed. **The code site remains:** `scripts/snapshot_reads.py:138-139` is `db.execute(sa_text("SET default_transaction_read_only = on")); db.commit()` — the same statement, committed, in the script the ADR's step-4 procedure prescribes and which produced `reads-t0.json` and `reads-t1.json`. **It is checked in, not an ad-hoc habit**, and it is why this session **deferred the step-4 cooling reading rather than taking it**: running the instrument would have re-poisoned the pool minutes after clearing it. Fix before that reading is taken — a read-only role, a Neon read replica endpoint, or simply dropping the `SET` and issuing `SELECT`s.)* | **`SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY` against Neon's transaction-mode pooler does not make the prober read-only — it makes a shared production backend read-only for whoever gets it next.** The API's `DATABASE_URL` is `…-pooler.c-3.us-west-2.aws.neon.tech`, i.e. PgBouncer in transaction mode: a client's transaction borrows a server-side backend and returns it to a shared pool at commit, and **session GUCs set by one client outlive that client**. So the probe every session in this arc has used as its proof of safety — set the GUC, then show `UPDATE … WHERE false` raising `ReadOnlySqlTransaction` — is **a write disguised as a read-only safety measure**. It was correct about the prober and false about everything else. **How it surfaced: it killed the authorized production write.** 2026-08-29, `scripts/enrich_snapshot_scenes.py --execute`, launched 19:16:27Z. Batch 1 committed **200 rows** (queue 5,387 → 5,187, footprints 0 → 200, read at 19:17:33Z). This session then issued read-only progress polls at **19:17:33Z** and **19:18:22Z**, each setting the GUC and committing. Batch 2 — the run's next transaction, on a backend re-assigned from the pool — died on `psycopg2.errors.ReadOnlySqlTransaction: cannot execute UPDATE in a read-only transaction` at `enrich_snapshot_scenes.py:347`, and `.rc` read `1`. **The progress poll poisoned the write it was polling.** **Proved, not inferred.** On a fresh `SessionLocal` that issued no `SET` at all (19:19:46Z): `default_transaction_read_only = on` with `source = session` and `reset_val = off`; `transaction_read_only = on`; `pg_is_in_recovery() = false`; `pg_db_role_setting` and `pg_roles.rolconfig` both **empty**. Nothing persistent is configured read-only and the database is not a replica, so the flag arrived with the pooled backend. **24 sequential fresh connections at 19:21:14Z: 24 of 24 read `on`, across 1 distinct backend pid (605).** **Why it is a hazard and not only a lesson: while a backend carries the flag, every production write routed through it fails, including the application's own.** `fly logs --no-tail` on both apps showed **0** `ReadOnlySqlTransaction` occurrences in the retrievable buffer — a floor on a capped 100-line page, not a count — and the only observed victim is this session's own write. The flag was still set at 19:22:32Z and **this session did not clear it**: clearing means repeatedly mutating shared production session state (`SET … READ WRITE` or `DISCARD ALL`) blind as to how many backends carry it, which no authorization covers. PgBouncer's `server_lifetime` recycles it eventually; an API machine restart clears it immediately, and restarts are the owner's. **The durable rule: against a transaction pooler, there is no such thing as a session-scoped safety setting.** Read-only intent must be enforced where it cannot leak — a read-only role or a Neon read replica endpoint — or not asserted at all. A probe that issues `SELECT` only is genuinely read-only and needs no proof ceremony; the ceremony was the write. **This is NORM-21/NORM-24/NORM-29's family, fourth member, and it inverts them:** those three are tests whose world differed from production's. This is a *safety measure* whose world differed from production's — the assertion that proved safety was itself the unsafe act, and every green reading it produced was correct and beside the point. **Scope of contamination in this arc:** the method appears in the 07:42:23Z, 17:45:53Z and 18:36:04Z probes of prior sessions and the 18:55:17Z, 18:56:51Z, 19:17:33Z and 19:18:22Z probes of this one. No data was altered by it and nothing is corrupted. Committed artifacts containing it (`snapshot-enrich-prod-prerun-2.json`, `snapshot-enrich-prod-prerun-3.json`, `reads-t0.json`, `reads-t1.json`) are **left unedited**; `SNAPSHOT-ENRICH-PROD-REPORT-3.md` §3 attaches the note instead. `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §6b, §7. |
| NORM-31 | **RESOLVED IN PRODUCTION — the rule is deployed on both write paths and the heal has run. The queue is 0 and there are no invalid footprints in production.** *(2026-08-29, 20:36:43–20:36:45Z: `enrich_snapshot_scenes.py --revalidate-footprints --execute`, **one logical run**, detached, on `825d69b7e46618` at serving sha `92ecf19` (`3849fec` verified an ancestor; `GH_SHA` matching on 4 of 4 machines; the deployed script opened and the mode, the queue predicate, the PostGIS refusal and `FOOTPRINT_INVARIANT_SQL` all read out of it). **Queue 2 → 0**, 2 fetched, 2 written, 0 × 404, 0 × 403, 0 errors, wall time **2 s**, **`.rc` read `0` from a file** rather than inferred. **The two rows are `S2B_MSIL2A_20181226T153639_R111_T19TCG_20201008T131747` and `S2B_MSIL2A_20190602T162839_R083_T16TEK_20201005T212018`, ids `6d456449…` and `6b114490…`** — matched against this row's own record before the write, with the fleet-wide `NOT ST_IsValid` count confirming 2 is the whole population and not the snapshot-provenance slice of it. **After: both `ST_IsValid`, both `POLYGON`, `ST_IsValidReason` = `Valid Geometry`, areas `0.76542450` and `1.03875393` preserved to 8 dp**, fleet invariants `not_polygon 0 / invalid 0 / equals_bbox 0` over 5,894 footprints, and the dry re-run finds queue **0**, 0 fetches, `.rc` **0**. **The serving property was scored, not assumed:** all three `parcel_scenes` parcel points behind the two scenes are `ST_Contains`-true of the repaired footprints, against a reference computed **before the write** by an even-odd ray cast over the raw rings — arithmetic, not shapely, so the library performing the repair did not also grade it (`norm31-raw-ring-containment.json`, committed at `213ae77`). **Nothing outside the two rows moved, by measurement:** the footprint fingerprint over the other 6,661 rows (`b605a050fb49731dd45175d13e89ac9c`), the `bbox` fingerprint over all 6,663 (`f1809593fd050be14736aaaea4b09ed5`, the value this arc has now reproduced four times) and the `resolution_m` fingerprint (`b30a4fc5c7b6ff36aae6573714e049ec`) are byte-identical across the write; `fetched_at` did not move on either healed row; row counts and provenance split unchanged. **`scenes.n_tup_upd` has moved +5,389 since the step-3 cooling t0 — 5,387 from the big heal and exactly 2 from this one**, so the database's own write counter accounts for every `scenes` update in the arc. **The repair matched the local measurement item for item:** two `footprint_repaired_invalid_geometry` events per run, `polygon_parts = 1`, `footprint_repair_discarded_area = 0.0`, reasons identical to the recorded ones — so the largest-part rule never engaged and the `MULTIPOLYGON` widening flagged at `stac.py:1519` stays unneeded on the population that exists. **One observation the prediction did not carry:** `ST_NPoints` fell 28 → 27 and 22 → 21, the pinched-off zero-area spike taking the duplicate vertex with it, with area preserved. Prediction `213ae77`, committed before the write and unedited, scored **21 of 21 confirmed, 0 falsified**. A **read-only dry run preceded the execute** and is recorded as a deviation. `../2026-08-normalization/NORM31-PROD-REPORT.md`; `.../PREDICTION-NORM31-HEAL.md`; captures `norm31-preheal.json`, `norm31-dryrun.{md,txt}`, `norm31-run.{md,txt,rc}`, `norm31-postheal.json`, `norm31-dryrun-2.{md,txt}`. **STILL OPEN AND UNDECIDED:** whether `CHECK (ST_IsValid(footprint))` should now follow — its precondition, the two rows fixed, is met as of this session, and the decision is deliberately not taken here.)* *(Superseded status, kept for the record — **RULE BUILT, HEAL BUILT, PRODUCTION PENDING — locally only, not deployed, not run. The two production rows are still invalid.** 2026-08-29, `3849fec`, local session, no production access.* **The write-time rule:** `normalize_footprint` at `backend/app/services/stac.py:1564`, with the NORM-31 comment at its definition (`:1519`). A valid geometry is returned **untouched** — the same object, so a repair cannot perturb good data — and an invalid one is repaired with shapely's `make_valid` (`ST_MakeValid`'s GEOS call, Python-side because the parse already is) and **reported**: one structlog event `footprint_repaired_invalid_geometry` per occurrence carrying the item id, `explain_validity`'s reason, the repair type, the polygon-part count and the discarded area fraction. **One function, both write paths:** it is reached through `extract_footprint_wkt`, which is already the single function the step-2 dual-write (`app/services/imagery.py:1219`) and both enrichment scripts call — the prompt asked for adjacency to `normalize_resolution_m` (`imagery.py:1157`) and the report §1 states the deviation: adjacency was met against the function that actually shares the paths rather than the one that shares a naming convention. **The multipart storage rule, decided rather than defaulted:** lineal and puntal members of a repair are dropped (zero area, artifacts of the repair), and where more than one *polygon* survives the largest by area is stored and the discarded fraction reported. Argued against what the serving path needs — point-in-footprint — a largest-part footprint can only **under**-claim coverage, giving false negatives and never the false positives the 2026-08 geometry audit measured 33 rows of. **Measured, not assumed:** both real items were fetched from the public PC catalogue and neither is a multipart case — each repairs to one polygon of identical area (0.7654244991823305 and 1.038753930701285, preserved to 1e-12 relative) plus a zero-area LineString spike. **The widening alternative is costed, not dismissed, and flagged in the code:** `MULTIPOLYGON` loses nothing at all and is the right answer the moment a discarded fraction is non-trivial, but it is a production schema migration, it breaks the "all footprints `ST_Polygon`" invariant every prediction file in this arc carries, and on the population that exists it buys zero area — so the comment at `stac.py:1519` says **widen the column, do not tune the rule** if `footprint_repair_discarded_area` ever appears with a fraction worth naming. **The heal is a mode of the existing script, not a new one:** `enrich_snapshot_scenes.py --revalidate-footprints` (`:752`) re-derives its queue as `footprint IS NOT NULL AND NOT ST_IsValid(footprint) AND source <> 'usgs_topo'` — **any provenance**, since the dual-write stores `item["geometry"]` through the same function, and scoping a sweep to the provenance the finding was observed in is how one class becomes two — refetches those items and rewrites the **footprint only** (no bbox, no `resolution_m`: churn against columns this finding does not name). Re-derivation is the resume mechanism, unchanged and proven in production. **Queue 0 is a clean run, exit 0**, in both dry-run and `--execute` form. `load_queue` **raises** on a non-PostGIS session rather than returning an empty queue that would read as "clean". **Detection joins the invariant set:** `FOOTPRINT_INVARIANT_SQL` (`:275`) asks `ST_IsValid` alongside "all POLYGON" and "none equal to its own bbox", runs in the script's own post-run verification in both modes and both dry run and execute, and is the documented query for future prediction files. **A correction found while writing it:** the natural spelling `footprint ~= ST_Envelope(footprint)` is wrong — since PostGIS 2.4 `~=` compares *bounding boxes*, so it is true for every row on earth; `ST_Equals` replaced it, and this row's own mistake in a different column is noted at the query. **Tests, delete-the-fix, five clauses each confirmed red** (`backend/tests/test_footprint_validity.py`), on a fixture that is one of the two **real production items**, geometry byte-for-byte. The serving property is asserted by an even-odd ray cast written out in the test rather than by shapely, so the library under test does not grade its own repair. **One clause was false as first written and the delete-the-fix is what found it:** with only `equals_exact`, removing the `is_valid` early return did *not* go red, because `make_valid` over a valid polygon returns an equal polygon — the test now asserts object identity and the absence of a log event. PostGIS halves run against a real Postgres in a throwaway database and **fail rather than skip under `CI`** (NORM-29). Suite **763 passed / 3 skipped** with `TEST_POSTGRES_URL` set; ruff and mypy clean over `app/` and `tests/`. **The local run is a queue-0 exercise, not a heal** — checked, not assumed: local has 1,342 scenes, 1,194 with a footprint and **0 invalid**. Dry run and `--execute` both: queue 0, 0 fetches, report written, **`.rc` = 0**; post-run invariants 0/0/0. The repair path on real production geometry is exercised by `test_revalidate_run_repairs_a_seeded_invalid_row`, which seeds the actual production geometry into PostGIS and heals it — the queue-0 run proves the mode's plumbing and **no repair at all**, and is reported that way. **DEPLOY STATE: committed, not pushed, not deployed.** Until it deploys, both write paths in production still store `item["geometry"]` unvalidated, so the class can still grow by one row per new self-intersecting scene. **PRODUCTION STATE: the two rows are still invalid.** Expected production queue for the heal: **2**. **Open and undecided:** whether a `CHECK (ST_IsValid(footprint))` constraint should follow the heal — it would make the class impossible to land rather than merely repaired on the way in, and it needs the two rows fixed first. `../2026-08-normalization/NORM31-REPORT.md`.)* *(Original status, kept: **New — open, unfixed. Two rows out of 5,387, and nobody would have found them by sampling.**)* | **Two footprints written by the production heal fail `ST_IsValid`, and every check in the pipeline passes them.** Both Sentinel-2 L2A, both self-intersecting, both served: `S2B_MSIL2A_20181226T153639_R111_T19TCG_20201008T131747` (2018-12-26, `Self-intersection[-71.00403 41.90664113]`, 28 points, 1 `parcel_scenes` row) and `S2B_MSIL2A_20190602T162839_R083_T16TEK_20201005T212018` (2019-06-02, `Self-intersection[-86.75983 39.91487413]`, 22 points, 2 rows). Enumerated in `../2026-08-normalization/snapshot-enrich-prod-invalid-footprints.json`. **Nothing asked the question.** `enrich_snapshot_scenes.py`'s anomaly check is a geometry *type* check — a non-Polygon is reported and leaves the footprint NULL — and these are Polygons. `scenes.footprint` is `geometry(POLYGON,4326)`, and PostGIS validates on neither insert nor constraint. So the column type, the pass's check and `PREDICTION-SNAPSHOT-ENRICH.md` EP12 all asked "is this a polygon" and **none asked "is this a valid one"** — and all three answered correctly. EP12 is scored **falsified** on exactly that ground: "0 non-Polygon anomalies" is literally true, and the quantity it stood in for — no bad geometry landed — is false. **The geometry is upstream's and was stored faithfully.** The Planetary Computer publishes these two footprints self-intersecting; ADR rule 4's whole point is that the item wins where it speaks. **This is not a defect in the heal — it is a gap in what the heal can notice**, and the rows now sit behind the GiST index `idx_scenes_footprint` (`app/models/parcels.py:498`) that the serving path will query: GEOS predicates over a self-intersecting polygon can raise `TopologyException` rather than return false, so this is a latent serving failure and not only a tidiness issue. **Remedies, in order of durability:** (a) validate on write — reject or `ST_MakeValid` a footprint that fails `ST_IsValid`, and report it as a finding, which is the same shape as the existing non-Polygon branch; (b) a `CHECK (ST_IsValid(footprint))` constraint, which would have made this impossible to land and would need the two rows fixed first; (c) accept and monitor. **None applied — this session's constraint is that script changes against production data are stop-and-report.** **The method lesson, which is why this is a row and not a footnote:** the invariant was found by a post-run check that asked a question the prediction had not — `ST_IsValid` was in the verification probe because it is cheap, not because anything called for it. **A post-write verification that only re-asks the prediction's own questions can only confirm the prediction.** `../2026-08-normalization/SNAPSHOT-ENRICH-PROD-REPORT-3.md` §6e, §7. |

| NORM-32 | **New — open, and it cost a falsified prediction before it was found.** | **A local fleet sweep re-queues through whatever code the *worker process* loaded, which is not necessarily the code on disk.** Step 4's first local sweep ran at 21:50Z on 2026-08-29 against a `plotline-worker` that had been up 29 hours — since before the cutover commit — and produced `imagery_snapshots` `idx_scan` **+3,265**, `n_tup_upd` **+3,069**, `n_tup_ins` **+8**, `n_tup_del` **+8**, falsifying `PREDICTION-STEP4.md`'s P1 outright. The `worker` service bind-mounts `./backend:/app`, so its *files* were current; Celery does not reload modules, so its *processes* were not. `docker compose restart worker` fixed it and `alembic current` read `0018` before and after — `entrypoint.sh` skips migrations for `celery`, which is what makes the restart safe mid-experiment. **`scripts/requeue_parcels.py` already has the gate for this**: `--require-sha` against `/api/v1/health`, written because re-queueing through code that predates a fix heals a parcel back into the defect. It is unusable locally — the dev image reports `GIT_SHA=dev` — so `--skip-deploy-check` is routine, and the local equivalent of the gate was written down nowhere. **What would fix it:** either the local image reporting a real SHA, or `requeue_parcels.py` refusing when it can see a worker whose process start predates the newest file it would run. Neither is built. **The accidental benefit, recorded because it is real:** the bad run is a control the prediction did not think to ask for — the same measurement, same fleet, same day, under the old code, loudly nonzero — so P1's zero on the re-run is not "an idle window", which is exactly the weakness `../2026-08-normalization/NORM31-PROD-REPORT.md` §6d identified in the step-3 fourteen-hour reading. `../2026-08-normalization/STEP4-REPORT.md` F4.   **2026-08-29: EXPLICITLY GATED AGAINST in the production sweep, rather than assumed away.** Deploy-1's verification did not stop at the image label: process start times were read from `/proc/uptime` and `/proc/1` on **every** machine and shown to postdate the build (image built 23:04:25Z; API machines booted 23:04:56Z and 23:05:14Z; worker 23:05:09Z), and the worker process's own environment was read back as `GIT_SHA=03867c4b1e53…`. In production `--require-sha 03867c4` is satisfiable and was used on all four invocations — `--skip-deploy-check` was never passed. **The row stays open** because neither of the two things that would fix it locally is built. `../2026-08-normalization/STEP4-PROD-REPORT.md` §1 gate 1e. |
| NORM-33 | **New — open, latent. A consequence that changed shape with the storage and would have gone unnoticed.** | **After step 4, a `scope` that does not match the source's selector produces two rows for one period rather than one stale row.** `reconcile_source_snapshots` now diffs on the **stored** `group_key`, which is the encoding the row was *written* under. A topo row is written under `decade` (`'1950s'`); a run that reconciled topo under `year` scope would compare `'1950s'` against `'1957'`, match nothing, leave the sheet — **and then insert a second row keyed `'1957'`**. One decade, two cards on the timeline. `UNIQUE (parcel_id, source, group_key)` cannot catch it, because the two rows genuinely differ in `group_key`: it is a mismatch between two encodings of the same period, not a duplicate of one. Under the old shape the same mistake left one superseded row and added nothing. **Latent, not live:** `scope` comes from per-source configuration (`_SOURCES[*]["selection_scope"]` and the literal `"decade"` at the topo call site) and is constant, so nothing varies it at runtime. **Asserted rather than described:** `tests/test_imagery.py::test_reconcile_year_scope_would_miss_a_cross_year_topo_replacement` now pins the two-row outcome and the two group keys, so a future change that alters it is visible. **Not fixed**, and the honest reason is that the fix is a question this batch did not scope: whether `reconcile_source_snapshots` should refuse a `scope` that disagrees with the stored keys for that (parcel, source), which is a new refusal rule with its own failure modes. `../2026-08-normalization/STEP4-REPORT.md` F3. |
| NORM-34 | **New — open, cosmetic, recorded so it is not rediscovered as a bug.** | **Three decoders for `parcel_scenes.mosaic_scene_ids`, which is `uuid[]` on PostgreSQL and a JSON array on SQLite.** `imagery._mosaic_ids` was made public as `imagery.decode_mosaic_scene_ids` (`329a8a6`) so `scripts/remove_uncovered_snapshots.py` could reuse it rather than hand-roll the split a third time when it was ported off the retired table. `scripts/enrich_synthesized_scenes.py::_id_array` is the third copy and is **left as it is**, with a comment at the site saying so: that pass has run everywhere it will ever run — 88 rows locally, 505 in production, queue 0 in both — and editing a finished script for no behavioural gain is churn against a file whose value is that it is unchanged since it ran. **The risk if it is ever reused:** the two implementations differ in shape (`_id_array` tries `[` before `{`; `decode_mosaic_scene_ids` goes through `json.loads` with a `JSONDecodeError` fallback to `[]`), so a malformed value produces different answers. Neither is reachable with a well-formed column. `../2026-08-normalization/STEP4-REPORT.md` F5. *Later (2026-12-12): two decoders, not three.* |
| NORM-35 | **New — open. A capability the normalization made possible and this batch deliberately did not build.** | **`scripts/remove_uncovered_snapshots.py` could now condemn a row from stored geometry instead of a network fetch, and deliberately does not.** The tool's evidence standard is that *every* tile of a served mosaic be fetched from Planetary Computer and shown not to contain the parcel point; anything unresolvable refuses the whole run. Since step 2 every pipeline-written `scenes` row carries a real `footprint`, and the enrichment passes filled the backfilled ones, so `ST_Contains(footprint, point)` would answer the same question with no upstream call at all — which is ADR rule 4's promise arriving. **Not taken, and the reason is not conservatism:** it is a different tool with a different failure mode. This one re-derives the answer from the catalogue at condemnation time; that one trusts a value the database already holds, which is exactly the class of trust the 2026-08 geometry audit had to refetch 1,239 items to break. Swapping the evidence standard inside a deletion tool is not a migration, and step 4's job was to move the tool's storage, which it did. **What a future batch would have to decide:** whether the footprint path *replaces* the fetch or gates it (fast pre-filter, fetch to confirm), and what it does with a `usgs_topo` row, which has no footprint at all. Stated in the script's own docstring at the top, where someone reaching for the cheaper query would read it. `../2026-08-normalization/STEP4-REPORT.md` §5. |
| NORM-36 | **Open, unchanged — and OBSERVED A SECOND TIME, as this row predicted.** *(2026-09-07: the deploy-2 verification session emitted `audit_probe` events on every probe and they reached `fly logs` **not at all**, exactly as recorded below. Nothing rests on them: the absence proof in that session is `pg_catalog` and `pg_stat_user_tables`, which do not need attribution, and the events are preserved inline with the JSON in `../2026-08-normalization/step4-drop-gates.txt` so the capture is the artifact of record. **Still unfixed, and the choice between the two remedies below is still open** — but the cooling measurement it was scoped for is over, so the next reader who needs it is whoever runs the next production battery. `../2026-08-normalization/STEP4-DROP-REPORT.md` F-DROP-3.)* *(Superseded status, kept for the record — **New — open. The attribution instrument's own evidence does not reach the place a future reader will look for it.**)* | **`audit_probe` events do not appear in `fly logs`, because the operating mode this project mandates does not route them there.** CLAUDE.md requires production commands to run as `fly ssh console -a <app> -C …`; a process started that way writes to the ssh client, not into the app's log pipeline. Step 4's deploy-1 session emitted several dozen `audit_probe` events and `grep -c audit_probe` over **both** continuously-captured streams — API and worker, 3,335 lines spanning the whole sweep — returns **0**. **Why this is not cosmetic:** the deploy-2 gate's condition 4 reads *"a `seq_scan` delta with no matching `audit_probe` event is an unaccounted reader"*, and that rule silently assumes the events are findable later **by someone other than the operator**. They are findable only in the operator's captured stdout, so a future reader grepping `fly logs` across the cooling span will find nothing and could conclude that unattributed scans occurred. **What was done instead, and it is stronger than the event stream:** the instrument's cost was *measured* rather than argued — an isolated invariant-battery run, bracketed by two counter readings with no sweep in the window, costs `parcel_scenes` **+7** and `scenes` **+6** whole-table scans and `imagery_snapshots` **+0**. Subtracting that from each window leaves the 189-parcel sweep's own sequential-scan footprint at **1** and **2** on the live serving tables and **0** on the retired one. That also measures P1's subtraction empty rather than assuming it. **What would fix it:** either `configure_script_logging()` writing to a destination the platform collects, or the gate's wording changing to name the operator's captured stdout as the artifact of record. **Neither is built, and the choice is not obvious** — the second is honest about how these commands actually run, the first makes the evidence survive the session. `../2026-08-normalization/STEP4-PROD-REPORT.md` F-PROD-2, §5.6. |
| NORM-37 | **RESOLVED IN PRODUCTION 2026-09-07 — the script shipped with the drop and ran there as a script for the first time.** *(`scripts/normalization_invariants.py` is in the deployed image at `bac725c`, sha256 **`9608c2dd182ae045`** on the running worker — byte-identical to the local file, which is the hash this row recorded so the earlier transcription could be diffed against it. The battery ran as `python scripts/normalization_invariants.py --out …` on an API machine at 2026-09-07T03:27:47Z: **7 of 7 zero checks at 0**, landsat **43 × 192**, totals 192 / 6,743 / 13,082 — `../2026-08-normalization/step4-drop-battery.json`. **The resolution arrived the way this row said it would** — *"the fix is to ship the script, shipping means a push, and a push from the current tree deploys migration 0019 … It goes with whatever lands after that span closes"* — which is also why deploy-2's condition 5 is scored MET-in-substance rather than MET; see the gate section. `../2026-08-normalization/STEP4-DROP-REPORT.md` §3.1.)* *(Superseded status, kept for the record — **New — open, small, and it will bite the next production battery.**)* | **`scripts/normalization_invariants.py` was added in `87bf025`, after the deployed commit `03867c4`, so it is not in the production image.** Step 4's deploy-1 sweep could not run the invariant battery as a script in production. Its check definitions were transcribed verbatim into an inline script executed against the **deployed** `scripts/shared/probe.py` (sha256 `1582c2848493fc70`, byte-identical to the local file), so every scan still emitted an `audit_probe` event and every definition is the one the local battery uses; the local file's sha256 is `9608c2dd182ae045`, recorded so the transcription can be diffed against it. **Not fixed, and the reason is a hard constraint rather than a judgement:** the fix is to ship the script, shipping means a push, and a push from the current tree deploys migration 0019 — the DROP, which is gated on a seven-day cooling span. It goes with whatever lands after that span closes. `../2026-08-normalization/STEP4-PROD-REPORT.md` F-PROD-1. |
| NORM-38 | **New — resolved in the same batch, tests only. A green suite that failed on a date rather than on a change.** | **Three NORM-22 startup-mint tests carried a fixed SAS expiry, `se=2026-08-30T00:00:00Z`, and started failing in CI on 2026-09-06 with no code change.** `_container_token_ttl` derives the cache TTL from the token's own `se` less `_SAS_TOKEN_MARGIN_S` (300 s), and refuses to cache a token with less than the margin left — correct behaviour, and the reason the deploy-triggered NORM-22 fix does not hand a request a credential that dies mid-render. Once the literal expiry passed, the mint still succeeded and still logged `SAS startup mint succeeded`, but wrote nothing to the `_FakeRedis` the tests assert on: two failed on `KeyError` for the cache key, and `test_request_path_finds_a_pre_minted_token_without_re_minting` failed at `4 == 3` because the cold cache made the first request re-mint. **The production code is untouched** — nothing was mitigating that stopped mitigating; the defect was entirely in the fixture. **Fix:** `tests/test_stac.py::_live_token()` builds the token from `datetime.now(UTC) + 45 minutes`, matching a real PC container token's life, and the three tests assert against that value instead of a literal. **Delete-the-fix performed:** narrowing the helper to `timedelta(minutes=2)` — inside the 300 s margin — fails both cache-write tests, so the assertions are live rather than vacuous. **Grep-for-the-shape:** every other `se=…` literal in `tests/test_stac.py` (lines ~1650-1961) and `tests/test_redact.py` is inert to this, because those tests run on `_cache_miss_redis()` or a `redis.get` stub and assert on the signed URL or the mint log line, never on a cache write; only the three `_FakeRedis` startup-mint tests depend on TTL > 0. Suite **749 passed / 16 skipped** in the container; `ruff check`, `ruff format --check` and `mypy app/` clean. **Deploy state: not applicable** — a test-only change, committed as `439be47` (unpushed at the time of writing); no production behaviour changes, so there is nothing here to deploy. |
| NORM-39 | **RESOLVED 2026-09-07 — the split is gone and the fix is running in CI. Root cause of the flyctl hang itself remains UNDIAGNOSED.** *(2026-09-07T03:23-03:24Z: the owner pushed `main` and run 120 deployed cleanly. `fly releases`: API **v86 (Aug 29) → v87**, worker **v78 → v79**, both `complete`; image built 03:23:17Z and the last machine updated 03:24:17Z — a **~60 s** roll, inside the 61-72 s norm this row measured, and the first successful API release since Aug 29. `GET /api/v1/health` now reports `bac725c5a7d196a8cd8c7aa4f6da84c7bb063bda`, so **the split state — worker on `cebc70f`, API stranded on `03867c4b` — is closed**, and `b8cab12`'s `timeout-minutes: 15` was in the workflow this run used, so the 360-minute default is no longer live. **What is NOT resolved:** why flyctl wedged on run 119. The job log needed admin rights the session did not have and cancelling destroyed the live evidence; one clean run is not a diagnosis. If it recurs, pull the job log before cancelling.)* *(Superseded status, kept for the record — **New — the hang is fixed in code; the deploy it was carrying is still not in production.**)* | **No job in `.github/workflows/deploy.yml` set `timeout-minutes`, so a wedged `flyctl deploy` parked the run against GitHub's 360-minute default instead of failing.** Observed 2026-09-07 on run 119 (`cebc70f`): `deploy-api` entered `flyctl deploy --remote-only` at 03:09:25Z and was still in that step at 03:18Z, against a **61-72s norm** measured across the seven most recent successful `deploy-api` jobs (`deploy-worker`: 49-67s). **It was wedged before the machine roll, not during it** — `fly releases -a log0s-plotline-api` stayed at **v86 (Aug 29)**, both machines stayed on version 86 with `LAST UPDATED 2026-08-29T23:05:15Z`, and `fly logs` showed no deploy activity on the app that day. So no partial release exists and nothing needs unwinding. **Not a builder outage:** `deploy-worker` built the same `Dockerfile.fly` concurrently and finished at 03:10:59Z. The run was cancelled by hand at 03:18:50Z; left alone it would have held until ~09:09Z. **Fix:** `timeout-minutes: 15` on `deploy-api`, `deploy-worker` and `deploy-titiler` — ~12x the observed p100 — with the rationale as a comment on the first of the three. **Deliberately not applied to `changes`, `test` or `test-frontend`:** their failure mode is a hung test or service container, which is a different budget and a different argument, and this batch measured neither. **Root cause of the flyctl hang itself is NOT diagnosed** — the Actions job log needs admin rights the session did not have (`GET .../logs` → 403), and cancelling the run destroyed the live evidence. If it recurs, pull the job log before cancelling. **Deploy-state honesty — production is split as of 2026-09-07T03:19Z:** `deploy-worker` succeeded, so `plotline-worker` is on **`cebc70f`** (v78, machine updated 03:10:45Z), while `GET /api/v1/health` still reports **`03867c4b`, built 2026-08-29T23:04:25Z**. Every backend commit from `cb088f8` through `cebc70f` is live in the worker and absent from the API. **This row's own fix is `b8cab12`, committed 2026-09-07 and unpushed, therefore not yet running in CI — the next dispatched run still carries the 360-minute default.** Re-deploying the API is a `workflow_dispatch` with `force_deploy`, and that is the owner's action, not a session's. |
| NORM-40 | **Merged and deployed 2026-12-26 as `faf6851`.** The statement that replaced the script's second step ran the same evening (T6, FV-6). *Earlier status follows.* **Resolved (`eab2b5f`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **New — open, not fixed. Small, not live, and the reason it is a row is that the guard it slipped past advertises more than it checks.** | **A `.sql` file in `scripts/` still names the dropped table, and `tests/test_no_imagery_snapshots_references.py` cannot see it.** `scripts/featured_naip_copy_2026-08-13.sql:31` reads `JOIN imagery_snapshots i ON i.parcel_id = f.parcel_id`. The pin walks its two roots with `root.rglob("*.py")` (`backend/tests/test_no_imagery_snapshots_references.py:66-73`), so a `.sql` file in the same directory is outside its rule: the test is green and the reference is real. **After migration 0019 that statement would fail with `relation "imagery_snapshots" does not exist`.** **Not live, and the shape was searched for rather than assumed:** a repo-wide grep excluding `docs/` returns sixteen files — seven `alembic/versions/*.py` (the create and the drop must spell it), six `tests/*.py` (prose, plus `test_migrations_postgres.py` exercising 0019 up and down), `prompts/PHASE_2_PROMPT.md`, `scripts/snapshot_reads.py` (allowlisted, and there the name is a value in a `relname IN (…)` filter, never a table reference), and this one. The `.sql` file is a dated, owner-executed one-off from 2026-08-13 whose own header says *"Not run from here. Owner-executed."*; nothing invokes it and its STEP 1 is read-only. **Why it is still worth recording:** the guarantee the pin advertises in its docstring — *"No application or script file names the retired denormalized table"* — is narrower than it reads, and a stale `.sql` referencing a dropped table is exactly the artifact that makes the next reader think the table is still there. **Not fixed, and the decision is real rather than deferred out of caution:** widening the pin to `*.sql` forces a second choice — delete a finished one-off, or annotate it — and this batch was a deploy verification, not a cleanup. Either remedy is one commit. `../2026-08-normalization/STEP4-DROP-REPORT.md` F-DROP-1. *Later (2026-12-12): T6 still names this script. Delete it in queue batch 9.* *Later (2026-12-26): the script is deleted and the guard walks `*.sql` as well as `*.py`; restoring the file fails `test_no_source_file_names_the_retired_table`. **Its STEP 2 had never run in production:** on this date Stapleton's live description still said "NAIP imagery from 2003 shows demolition". The statement that replaces it is in `../2026-12-run-truth/REPORT.md`.* |

## Step 4's deploy-2 gate — the §6d conditions, in their amended form

**2026-09-07: THIS GATE IS CLOSED. All five conditions are scored below and
migration 0019 is deployed; the table is gone. The paragraph that follows is
the gate as it stood while it was open, kept unedited.**

`imagery_snapshots` is dropped by migration 0019 (`cb088f8`, built, **not
deployed**). `../2026-08-normalization/NORM31-PROD-REPORT.md` §6d wrote four
conditions for step 4 on the assumption of **one** deploy, with the table
still wired to the reconciler through the cooling period. The plan of record
splits it into two, and the conditions are restated here in the form that
actually gates the drop. This section is the gate; the ADR's step-4 amendment
carries the reasoning.

1. **Deploy-1 is deployed and its SHA is verified on every machine of both
   apps.** The code cutover (`329a8a6` + `41f7e76` + `03867c4`) must be the
   serving SHA, checked with `fly image show` per machine (`GH_SHA`), not
   inferred from a push.
2. **A span of at least seven days containing real fleet traffic** — at least
   one 189-parcel reconcile sweep, or enough timeline requests to exercise
   every source — differenced with `scripts/snapshot_reads.py`.
3. **Every `imagery_snapshots` counter is `+0` across that span.** Not "moving
   only by the reconciler's own pulls, accounted for row by row", which is
   what §6d condition 1 asked of a single-deploy ordering: with no caller
   left, the expected value is zero from anything and any nonzero value is a
   finding rather than an accounting exercise.
4. **The span's seq-scans are attributed, not explained.** Every audit probe
   goes through `scripts/shared/probe.py`, which logs `audit_probe(table,
   purpose)` before it scans (§6d condition 3). A `seq_scan` delta with no
   matching event is an unaccounted reader.
5. **The drop ships alone.** No code change on the same push. The basis for
   running it is a cooling period against *deployed deploy-1 code*; a code
   change riding along means the code running at the moment of the drop is not
   the code that was measured, and the measurement stops being about the thing
   being dropped.

**§6d condition 2 — "log coverage that is a span rather than a page" — is
deliberately DROPPED rather than met, and that is a removal of an instrument.**
The `imagery_snapshots_read` event named the one legitimate caller so a
cooling period could count it. Deploy-1 deletes that caller, so the event has
nothing to name; an event that never fires is not a measurement, and its
absence proves nothing about an uninstrumented reader — which is precisely the
half `pg_stat_user_tables` covers and always did. The surviving instrument
answers the harder question. Recorded as a decision so it is not read as an
oversight.

**Locally, conditions 3 and 4 are met and 1, 2 and 5 cannot be.** The scored
sweep of 2026-08-29 (45 parcels, worker on `329a8a6`, table still present —
deploy-1's production state exactly) measured `imagery_snapshots` at **+0 on
all seven counters** while `parcel_scenes` took +3,787 and `scenes` +8,081
index scans in the same window. A local run cannot supply a seven-day
production span or a Fly image gate.

### 2026-08-29: DEPLOY-1 IS DEPLOYED AND THE COOLING SPAN IS RUNNING

**t0 = 2026-08-29T23:11:57.497954Z.** Earliest possible close of the span:
**2026-09-05T23:11:57Z.** `../2026-08-normalization/STEP4-PROD-REPORT.md`.

| condition | state |
|---|---|
| **1.** deploy-1 deployed, SHA verified per machine | **MET.** `03867c4b1e531b461665d41cab7b8a8f4196c60d`, built 2026-08-29T23:04:25Z. `GH_SHA` verified on **all four** machines of both apps (`fly image show`), health reports the same SHA, and — because a label is not a running process (NORM-32) — process start times were read from `/proc` on each machine and postdate the build |
| **2.** ≥ 7 days containing real fleet traffic | **RUNNING from t0**, and the traffic requirement is **already satisfied**: a staged 189-parcel sweep (30-parcel pilot, then 159) ran **inside the span's first hour** — 756 tasks, 12,884 groups, 14,803 ledger rows, both stages exit 0. What remains is elapsed time and ordinary serving traffic, not another sweep |
| **3.** every `imagery_snapshots` counter `+0` across the span | **HOLDING.** `+0` on all seven counters (and `n_live_tup` at 12,884) from t0 to 2026-08-30T00:14:31Z — the window containing the whole sweep — with the enumerated probe set **empty**, so `+0` raw with nothing subtracted. The counterfactual: step-3 code over 12,884 groups would have moved `idx_scan` ≈13,700 and `n_tup_upd` ≈12,900. The control moved in the same window — `parcel_scenes` **+15,925** and `scenes` **+42,614** index scans — so this is not an idle-window zero |
| **4.** seq-scans attributed, not explained | **MET for this reading, with a caveat that is now NORM-36.** The instrument's cost was *measured*: an isolated battery run costs `parcel_scenes` +7 / `scenes` +6 whole scans and `imagery_snapshots` **+0**, which leaves the sweep's own footprint at 1 and 2 on the live tables and 0 on the retired one. **The caveat: `audit_probe` events do not reach `fly logs`** under `fly ssh console -C`, so the events exist only in captured stdout — see NORM-36 before relying on a log grep for the next reading |
| **5.** the drop ships alone | **NOT YET APPLICABLE.** `cb088f8` is committed **locally and unpushed**, together with every record commit after it. **A push from that tree ships the DROP** |

**What is left before the drop:** elapsed time to 2026-09-05T23:11:57Z, a
closing `scripts/snapshot_reads.py` reading differenced against
`step4-prod-reads-t0.json` that still shows `+0` with its probe set enumerated,
and then a push of `cb088f8` **alone**.

*(2026-09-07: discharged. The span ran to 2026-09-07T02:28:37Z — 8 days
3 h 16 m 40 s — the closing reading showed `+0`, and the owner pushed. See the
scored section below.)*

### 2026-09-07: DEPLOY-2 IS DEPLOYED — THE GATE IS SCORED AND CLOSED

**Span: t0 2026-08-29T23:11:57Z → the owner's closing pre-drop reading
2026-09-07T02:28:37Z = 8 days 3 h 16 m 40 s**, against a gate of ≥ 7 days.
The drop applied at **2026-09-07T03:23:59Z**.
`../2026-08-normalization/STEP4-DROP-REPORT.md`.

| condition | verdict |
|---|---|
| **1.** deploy-1 deployed, SHA verified per machine | **MET, and superseded by deploy-2's own gate.** Production ran `03867c4` unbroken from 2026-08-29T23:04:25Z to 2026-09-07T03:23:17Z — `fly releases` shows the API at v86 for the whole span and health reporting `03867c4b` as late as 2026-09-07T03:19Z (NORM-39). Deploy-2's head `bac725c` was then verified the same way: `GH_SHA=bac725c…` on **all four** machines of both apps, health SHA matching, `git merge-base --is-ancestor cb088f8 bac725c` exit 0, and the deployed `app/`+`scripts/` byte-identical to the repo by sha256 |
| **2.** ≥ 7 days containing real fleet traffic | **MET — 8 days 3 h 16 m 40 s**, and the traffic is measured, not assumed: a staged 189-parcel sweep (756 tasks, 12,884 groups) in the span's first hour, then organic traffic that added **3 parcels, 80 `scenes` and 198 `parcel_scenes` rows**, differenced with `scripts/snapshot_reads.py` at both ends |
| **3.** every `imagery_snapshots` counter `+0` across the span | **MET. `+0` on all seven, and `n_live_tup` unmoved at 12,884.** Terminal row identical to the committed t0 baseline: 3,945 / 30,606,005 / 158,669 / 1,238,541 / 15,492 / 61,406 / 2,608 / 12,884. `stats_reset` **NULL at every reading**, so the zeros are continuous rather than a reset artifact. The control moved hard in the same window — `parcel_scenes` **+19,114** and `scenes` **+50,878** index scans — so this is not an idle-window zero. **The closing reading is the owner's and is inherited, not re-derived**; the counters died with the relation and cannot be re-taken |
| **4.** seq-scans attributed, not explained | **MET, with NORM-36 unchanged.** No probe against `imagery_snapshots` was issued by any session between t0 and the drop, so the delta is `+0` raw with nothing to subtract — the strongest form the condition can take, because there is no attribution argument to make. The caveat stands and was observed again: `audit_probe` events still do not reach `fly logs`, and the verification session's events survive only in `../2026-08-normalization/step4-drop-gates.txt` |
| **5.** the drop ships alone | **MET IN SUBSTANCE, NOT IN LETTER — and the relaxation was decided in advance, not discovered after.** `git diff --stat 03867c4 bac725c -- backend/app` is **empty**: not one byte of `app/` changed between the SHA the cooling span measured and the SHA that ran the drop, which is precisely what the rule's stated rationale protects. What did ride along: `scripts/normalization_invariants.py` (**new, +253** — a script with no `main()` on any service path, and NORM-37's fix, which named this exact bundling as its plan), two test files, `.github/workflows/deploy.yml` (+8, NORM-39's fix), and the record. Scored honestly rather than rounded to MET, because the migration's own docstring says *"No code change may ride the same push"* and a new file in `scripts/` is a code change by that wording |

**Verdict: the gate is CLOSED and the drop was authorized by it.** Condition 5
is the only one not met in its literal form, its deviation is named above, and
nothing in this batch rests on the difference — §1e of the drop report
re-proves the artifact equivalence at the level the rationale actually cares
about.

## MCP v1 pre-flight (2026-09-11)

Verification only — no code, no dependency, no migration, no production write.
The design (five read-only tools, a `parcel_story` prompt, stateless
Streamable HTTP on MCP 2026-07-28, a dedicated Neon read-only role, and
`not_indexed` + deep link instead of enqueueing a run for unknown addresses)
was approved before this batch; this batch checked the premises it rests on.
Full report: `../2026-09-mcp-preflight/PREFLIGHT.md`. Production reads were
`SELECT`/`EXPLAIN` only, each inside a `BEGIN READ ONLY` transaction with the
`UPDATE … WHERE false` proof in that same transaction, `--machine` pinned.
No heal, sweep or migration ran, so rule 4 (predictions before actions) binds
nothing here.

| # | Status | Where it stands |
|---|---|---|
| PF1 | **New — open, a build constraint, not a Plotline defect. Found by reading the SDK source, 2026-09-11.** | **`mcp` 2.2.0's `streamable_http_app()` defaults to a localhost-only Host allowlist, which answers 421 to every production request.** `host` defaults to `"127.0.0.1"`, and `lowlevel/server.py:739-745` auto-enables `TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=["127.0.0.1:*", "localhost:*", "[::1]:*"])` whenever `transport_security` is `None` and `host` is a loopback name. `transport_security.py:98-123` then returns `Response("Invalid Host header", status_code=421)`, and the check runs on the 2026-07-28 leg too (`_streamable_http_modern.py:383-386`). **The failure shape is the dangerous one: it cannot be reproduced locally.** A default-constructed mount works perfectly against `localhost:8000` and 421s against `log0s-plotline-api.fly.dev`. The build must pass a real host or an explicit `TransportSecuritySettings`, and must carry a test asserting that a non-loopback `Host` header gets 200 — which is exactly the test local development cannot fail. `PREFLIGHT.md` §1(a-bis). |
| PF2 | **New — open, a build constraint. Same source read.** | **The mounted MCP app is dead without `session_manager.run()` in the host app's lifespan, on both protocol eras.** A mounted sub-application's own lifespan never runs, so `StreamableHTTPSessionManager._handle_request` raises `RuntimeError("Task group is not initialized. Make sure to use run().")` before the era-routing branch (`streamable_http_manager.py:184-189`); the modern leg is handed `self._lifespan_state`, populated only inside `run()` (`:155-160`). Two ordering facts follow: `mcp.session_manager` raises if read before `streamable_http_app()` has been called (it is created lazily inside it — `mcpserver/server.py:310-319`, `lowlevel/server.py:748-752`), so the app must be built during `create_app()`; and `run()` is once-per-instance (`:148-155`), which a test suite building several apps from one module-level `MCPServer` will trip. Plotline already has the single lifespan this needs (`backend/app/main.py:26-49`). `PREFLIGHT.md` §1(b). |
| PF3 | **New — open, sizing fact, cited by ADR 0002.** | **One parcel's entire history fits in a prompt with an order of magnitude to spare: ~35 KB / ≈8.8k tokens for the largest in production.** Read 2026-09-11 over 196 parcels. Per-parcel maxima: `parcel_scenes` 75 (p95 72, median 68), `census_snapshots` 9 (p95 9), `property_events` 69 (p95 64.25, median 10.5 — but over the **20 of 196** parcels that have any). The worst API-shaped bundle is `dc493cc5` (1300 4th St SE, DC) at 35,381 chars ≈ 8,845 tokens; the worst raw-row bundle is `64a47cd8` (2 Broadway, NY) at 139,709 chars ≈ 34,927 tokens. **The whole 4× difference is `census_snapshots.raw_data` and `property_events.raw_data`** (`models/parcels.py:546`, `:631`), which no response schema exposes — so the MCP tools must select explicit columns, never `SELECT *`. `get_property_history` is the only tool that can grow and is the only one that needs a `limit`. Queries verbatim in `PREFLIGHT.md` §4. *Later (2026-12-12): ADR 0002 was never committed. `docs/adr/` holds only 0001.* |
| PF4 | **New — open, restates M7 in a load-bearing place.** | **`idx_parcels_point_geog` is the index `lookup_parcel` will depend on, and it exists only in a migration, not in the ORM.** Production `EXPLAIN` of the `find_nearby_parcel` shape (`services/parcels.py:45-78`) plans `Index Scan using idx_parcels_point_geog`, the **geography expression** index created by `alembic/versions/0010_review_hardening.py:83`. `models/parcels.py:83-87` declares only `idx_parcels_point`, the plain geometry GIST index — which is *not* the one that serves the query. This is a new instance of M7's ORM/schema drift, and its consequence is sharper than the others: an autogenerate run from the ORM would propose dropping `idx_parcels_point_geog`, turning both the parcel-dedup path and `lookup_parcel` into sequential scans. `find_nearby_parcel` itself is confirmed safe for MCP use — one `SELECT`, no commit, no admission gate. `PREFLIGHT.md` §6(b). |
| PF5 | **New — open. Falsifies a premise the build prompt carried in.** | **No "post-2011" extent is recorded for Adams County anywhere at HEAD**, and more generally the repo's richest coverage statements are unreadable by code. `grep -rn 2011` over `services/county_adapters.py` and `SUPPORTED_COUNTIES.md` is empty; the Adams adapter states unincorporated-only (`county_adapters.py:310-320`) and nothing about a start year. `SUPPORTED_COUNTIES.md` — row caps, date extents, field lists, "Known coverage gaps" — is **last verified 2026-08-03** and no code reads it. So `describe_coverage` built from the registry today can report jurisdiction and whether sales/permits exist, and **cannot report time extent** without new declarations: DC's 2020-2026 is implicit in `PERMIT_LAYERS` (`:467-476`), NYC's 2016+ is in a docstring (`:747-752`), and Denver, Adams and Santa Clara state nothing. Proposed remedy, five lines per adapter: a frozen `AdapterCoverage(jurisdiction, has_sales, has_permits, earliest_year, caveat)` and one abstract `coverage` property on `CountyAdapter`, abstract for the same reason `display_name` is (`:166-173`) — so no adapter can be registered without one. `earliest_year=None` means "not established" and must never be guessed. `PREFLIGHT.md` §5. |
| PF6 | **New — open, and it is what `describe_coverage` must not read.** | **`timeline_request_tasks.coverage` is right only on rows written since 0014, so coverage must be derived from the adapter registry.** Production, 2026-09-11: `property` tasks split `complete`/NULL 171, `complete`/`covered` 27, `skipped`/NULL **670**, `skipped`/`no_adapter` 6, `skipped`/`not_covered` 6, `failed`/NULL 1. The 841 NULL rows are AA5 and AA6 exactly as those rows describe, and nothing self-running converges them. A tool that answered "is this county covered?" from the column would report 12 classified rows out of 853. `get_adapter_for_county` (`county_adapters.py:981`) is the honest source. `PREFLIGHT.md` §5. |

## Security audit 2026-11

Report-only audit of the deployed images (`bac725c` API/worker, Titiler
`1.2.1` digest `9cc74708`) against advisories disclosed May–October 2026 and
the npm/PyPI worm campaigns. Nothing was changed outside
`../2026-11-security/`. IDs continue after SEC-13 (and after the SEC-14…16
of the uncommitted `../2026-11-dependency-advisories/REPORT.md`) so one ledger
never holds two rows with the same ID. **SEC-17 and SEC-18 change severity on
PROD-PROBES P1 (is Titiler's token set?), which is also the M9 accept's
precondition and is unverified in production.** *(2026-11-02: answered — token
set, per Ryan; see the P1 note under the fix batch below.)*
*Later (2026-12-12): `../2026-11-dependency-advisories/REPORT.md` was never committed.*

| # | Severity | Status | Where |
|---|---|---|---|
| SEC-17 Titiler image: GDAL 3.12.1, starlette 0.52.1 (KEV BadHost), rio-tiler 8.0.5 unguarded expressions, tag-pinned | MEDIUM (P1 = 401, per Ryan 2026-11-02; observed 401 on 2.4.0 post-deploy) | **Closed 2026-11-02.** Fixed and deployed 2026-11-02 (`36531b1`, Titiler release v10 via the `aef5fe6` push; verified in `../2026-11-security/VERIFY-SEC-17-19.md`; tests `1c3fe32` pushed with `8c8e297`, green in run `41506456853`). 2.4.0 by digest: starlette 1.6.0, rio-tiler 9.4.4 with guard, uid 65532. **P3 observed in prod 2026-11-02: Host not reflected; links fall back to the machine's internal address.** Run by Ryan with the real token (command from `../2026-11-security/VERIFY-PUSH-8c8e297.md`): `200`, the malformed Host in neither headers nor body, every `href` `http://172.19.23.170:8000/…` (starlette 1.6.0 discarded the Host and used `scope["server"]`). Not reflected: confirmed. Link host: deviation from the lab's expected `http://plotline-titiler.fly.dev/…`; see the L10 hygiene line under "Accepted". The image residuals moved to the SEC-17 residuals row below, so closing this row hides none of them. | `../2026-11-security/FINDINGS.md` §SEC-17 |
| SEC-17 residuals: Titiler 2.4.0 stock image, old GDAL / Python / certifi, pip-audit advisories | MEDIUM | **Deferred**, not "fix soon". *Trigger: a stock Titiler release after 2.4.0.* *Set by the reconcile, 2026-12-12. Earlier status follows.* **Open, fix soon** (moved out of SEC-17 on its close, 2026-11-02). GDAL 3.12.4 (< 3.13.1; netCDF driver unregistered), Python 3.14.7 (< 3.14.10), certifi 2026.7.22 still GDAL's CA bundle and still trusts emSign G3 (same CA as SEC-20, Titiler's copy), pip-audit 22 advisories in 7 packages (aiohttp, certifi, multidict, oauthlib, opentelemetry-api, pyasn1, urllib3). No stock Titiler release newer than 2.4.0 exists. Needs a newer upstream image or a custom one (Ryan's decision, shared with SEC-18's VRT half). | `../2026-11-security/FIX-SEC-17-19.md` §Versions |
| SEC-18 GDAL selects drivers by content; `.tif` VRT steps past the P5 allowlist; `GDAL_SKIP` unset | MEDIUM | **Partially fixed, deployed 2026-11-02** (`36531b1`, Titiler v10; deployed `[env]` equals `fly.titiler.toml`, per `VERIFY-SEC-17-19.md` 4b; the in-machine driver count is not observed in production, since that needs `fly ssh`). 142 of 147 drivers skipped; HDF5/netCDF fixtures refuse. **VRT half open:** VRT can't be skipped (rasterio warps through it), so `vrt_ssrf.tif` still opens and hits the canary. The fix needs a custom reader passing `driver=["GTiff"]`, which means a custom image: Ryan's decision. Until then the risk rests on the token, which is now confirmed set. | `../2026-11-security/FINDINGS.md` §SEC-18 |
| SEC-19 Unpinned flyctl binary in deploy jobs with a multi-app token; no branch protection or `permissions:` | MEDIUM | **Closed 2026-12-11.** Every part of the fix sketch is in code and live; last piece verified in run `48842671371`. History: **binary half fixed, live in CI since 2026-11-02** (`aef5fe6`). First real run: `deploy-titiler`, run `41503221445`, `flyctl.tgz: OK`. The `deploy-api`/`deploy-worker` copies first ran in run `41506456853` (push of `8c8e297`, 2026-11-02): `flyctl.tgz: OK` in both. flyctl 0.4.123, `sha256sum -c` before extract in all three jobs. Branch protection: done (Ryan). **Token re-scope: per-app tokens created 2026-12-11** (`gha-api`, `gha-worker`, `gha-titiler`; Fly deploy tokens, one-year expiry, **renew by 2027-12-11**), stored as `FLY_TOKEN_API` / `FLY_TOKEN_WORKER` / `FLY_TOKEN_TITILER`. Each deploy job reads its own secret: `2ec7a34` + `7de07a7`, **pushed and deployed 2026-12-11**, run `48828378637`. All three deploy jobs passed on their own secret (API v89, worker v81, Titiler v12). **Token re-scope: closed 2026-12-11.** Ryan revoked the old org-scoped `Org deploy token` `JDBbB3Kp…` (Fly shows it revoked at 16:50:43Z) and deleted the `FLY_API_TOKEN` secret; `gh secret list` now holds only the three `FLY_TOKEN_*` secrets. See "Per-app deploy tokens" below. **Top-level `permissions: contents: read`: fixed and live 2026-12-11** in `31c7458`, run `48840951286` (the repo default was already `read`, which is read-all, so this narrows it rather than removing a write grant). **`Dockerfile.fly` base digests: fixed and live 2026-12-11** in `be2e297` (run `48842671371`, API v91, worker v83). Residual, tracked under the digests section: pins need a manual or Dependabot bump to get patch releases. | `../2026-11-security/FINDINGS.md` §SEC-19 |
| SEC-20 API/worker image trusts the compromised emSign chain (Python 3.12.14, certifi 2026.05.20); not rebuilt since 2026-09-07 | LOW-MEDIUM | **Resolved (`c013408`, `5ac31a0`, `be2e297`).** *Set by the reconcile, 2026-12-12. Earlier status follows.* **Partly mitigated by a rebuild, 2026-11-02 — not a fix.** API v88 / worker v80 (`8c8e297`) were rebuilt on `python:3.12-slim@sha256:b18b261e…` and run Python 3.12.16 (CVE-2026-115557 fixed) and OpenSSL `3.5.7-1~deb13u3`. **Open:** certifi 2026.05.20 still trusts emSign ECC Root CA - G3 (it's locked in `uv.lock`) *(2026-12-11: certifi 2026.10.18 in `c013408`, **live** in API v93 / worker v85; its bundle has 0 emSign lines, down from 12)*; pillow, anyio and pydantic-settings are unchanged *(2026-12-11: anyio 4.14.2 and pydantic-settings 2.14.2 in `c013408`, live in API v93 / worker v85; pillow 13.0.0 in `5ac31a0`, **live** in API v94 / worker v86: 43 alerts fixed, 0 open backend alerts)*; the base is still tag-pinned *(2026-12-11: digest-pinned in `be2e297`, live 2026-12-11 (API v91 / worker v83), to the index `5b5fe805…` that runs Python 3.12.16; patch releases now arrive only by a manual bump or, since `bc5e315`, a Dependabot digest PR)*, and a rollback to API ≤ v87 / worker ≤ v79 restores 3.12.14. `../2026-11-security/VERIFY-PUSH-8c8e297.md` step 3. | `../2026-11-security/FINDINGS.md` §SEC-20 |
| SEC-21 Basemap attribution HTML to `innerHTML`, no CSP | LOW-MEDIUM | **Resolved (`fb9430a`), deployed.** *The missing content policy is SEC-11.* *Set by the reconcile, 2026-12-12. Earlier status follows.* **Open** *(2026-12-11: maplibre-gl 5.24.1 in `fb9430a`, committed, not pushed, fixes GHSA-jrc7-96c5-q579, a bypass of the `DOM.sanitize()` that attribution HTML passes through. That removes a known way past the sanitizer; the no-CSP half is unchanged.)* | `../2026-11-security/FINDINGS.md` §SEC-21 |
| SEC-22 Dev stack listens on all interfaces with default credentials | LOW | **Open** | `../2026-11-security/FINDINGS.md` §SEC-22 |
| SEC-23 No install-script or release-age controls | LOW | **Open** | `../2026-11-security/FINDINGS.md` §SEC-23 |

### Fix batch SEC-17/18/19 — predictions (2026-11-02, before the scored lab run)

Lab only: Titiler 2.4.0 (`sha256:5b739117…`) with `fly.titiler.toml`'s new
`[env]` vs. 1.2.1 with the old env, on an `--internal` Docker network, audit
fixtures from `../2026-11-security/raw/lab/www/`. Already known from
pre-lab feasibility runs, so **not** predictions: 2.4.0 ships starlette
1.6.0, rio-tiler 9.4.4 (AST expression guard), GDAL 3.12.4 (still < 3.13.1),
Python 3.14.7, uid 65532. `GDAL_SKIP=VRT` breaks every reprojected tile
(rasterio 1.5.1 opens an in-memory `<VRTDataset>` string in
`_calculate_default_transform`), so the allowlist keeps VRT.

- **PREDICTION SEC-17:** with the token set, anonymous `/healthz` → 401; the
  BadHost probe stops reflecting the injected host; one tile per source
  (NAIP, S2, USGS topo via `/cog/tiles`, Landsat via `/stac/tiles`) plus
  `/cog/bbox` and both `/info` warmups → 200. `b1*0+int(True)` → 200 on
  1.2.1, rejected (`disallowed function`) on 2.4.0; `b1*2` → 200 on both.
- **PREDICTION SEC-18:** after the fix, inside the container only `GTiff, JPEG,
  MEM, PNG, VRT` are registered. `nc4.tif` (HDF5 bytes) → refused as not a
  supported format; `nc_classic.tif` with userfaultfd available → refused
  (netCDF skipped). `vrt_ssrf.tif` **still opens and the canary is hit** —
  the VRT half stays open. Delete-the-fix (same image, `GDAL_SKIP` removed):
  `nc4.tif` reaches `HDF5Image` again.
- **PREDICTION SEC-19:** the install step, run locally, exits 0 with the pinned
  sha256 and non-zero with one hex digit changed, before `flyctl` is
  extracted; the regression tests fail with the checksum line or
  `GDAL_SKIP` deleted.

**Observed (2026-11-02, scored lab; `../2026-11-security/raw/lab-fix/`, report
`../2026-11-security/FIX-SEC-17-19.md`):**

- **SEC-17: deviation.**
  - Confirmed: anonymous `/healthz` → 401 on both images. BadHost reflected
    on 1.2.1, not on 2.4.0. All 7 production endpoint shapes → 200 on both,
    with byte-identical tile sizes. `b1*2` → 200 on both.
  - **Falsified:** `b1*0+int(True)` was already rejected on 1.2.1 (500,
    numexpr: `'VariableNode' object is not callable`), not accepted.
  - Post-hoc, not predicted: `b1<<1` and `b1 is b1` → 200 on 1.2.1, 400 on
    2.4.0 (`disallowed expression: LShift` / `Is`).
- **SEC-18: confirmed.** 5 drivers registered. `nc4.tif` and
  `nc_classic.tif` (userfaultfd available) are refused as unsupported. With
  `GDAL_SKIP` removed from the same image they open as `HDF5Image` /
  `netCDF`. `vrt_ssrf.tif` opens with driver VRT and the canary gets +2
  hits on before, after and no-fix alike.
  - Harness note: the first scored pass had a canary DNS miss (the fixture
    names `audit-canary`), so every VRT row read "Read failed / 0 hits",
    which would have looked like a fix. Kept as
    `run1-fixtures-out-canary-dns-miss.tsv`; the alias was added and the
    pass re-run.
- **SEC-19: confirmed.** The step exits 0 with the pinned hash and 1 with
  one digit changed, and the tampered run extracts nothing and writes
  nothing to PATH. Nine delete-the-fix mutations each turn the suite red.

**P1 (per Ryan, stated in the 2026-11-02 batch prompt, not observed by this
session):** the Titiler token is set in production. SEC-17 is therefore
MEDIUM, and the M9 accept's precondition holds.

**Discovered in this batch:**

- **Titiler's `GDAL_SKIP=VRT` advice is a rejected approach here.** With
  rasterio 1.5.x it fails every reprojected tile (`CPLE_OpenFailedError`
  on an in-memory `<VRTDataset>`). Recorded at the site in
  `fly.titiler.toml`.
- **`MAX_WORKERS` / `WORKERS_PER_CORE` in `fly.titiler.toml` are inert in
  both images.** The CMD is `gunicorn --workers ${WEB_CONCURRENCY}`, with
  `WEB_CONCURRENCY=1`. Production has always run one gunicorn worker per
  machine, not two. Unchanged by this batch (behaviour preserved); it's a
  capacity question for Ryan.
- **A push of `1c3fe32` redeploys API and worker.** `backend/tests/**`
  matches the `backend/**` filter, and `Dockerfile.fly` copies `backend/`.
  The app code is identical, but the rebuild re-resolves `python:3.12-slim`
  and `uv:0.11` (SEC-19's tag-pinned inputs). Pushing through `aef5fe6`
  first deploys Titiler alone.

### Fix batch SEC-17/18/19 — post-deploy verification (2026-11-02)

Report: `../2026-11-security/VERIFY-SEC-17-19.md`, evidence in
`../2026-11-security/raw/verify/`. Read-only; P2–P4 authorized by Ryan.

- **Deploy: as predicted by `FIX-SEC-17-19.md` §After push.**
  - Only `deploy-titiler` ran. Its flyctl step printed `flyctl.tgz: OK`.
  - Titiler v10 runs the `linux/amd64` manifest `29286aa3…` of the pinned
    index `5b739117…`.
  - Anonymous `/healthz` → 401. `Listening at: http://0.0.0.0:8000`, run
    as `nonroot`. Deployed `[env]` equals `fly.titiler.toml`.
  - API/worker are still `bac725c`.
  - One tile per source renders through the API proxy (200, `immutable`).
    The USGS topo tile, the only lab scene reachable read-only, is
    byte-identical to the lab output (23,699 B).
- **P4: M2's premise confirmed.** 121 spoofed `Fly-Client-IP` warmups in
  13.4 s gave 120 × 204 and 1 × 429. Every spoofed value was unique, so
  only the real-IP bucket could trip. See the M2 note below.
- **P2: PROD-PROBES' row 2, but only over HTTP/1.1.** Recorded as
  discovered below.
- **P3:** the API doesn't reflect the bad Host. **Titiler is open:**
  reflection can't be seen without the token, so it's Ryan's to run. The
  command is in the report; it must use `--http1.1`. *Later (2026-11-02):
  Ryan ran it; not reflected (SEC-17 row).*
- **Not run:** the timeline `POST` from the verification prompt. It can
  queue worker runs (`imagery.py:83-106`), which is a production write.
  `GET …/imagery` and the tile renders stood in for it.

**Discovered:**

- **Fly forwards a malformed `Host` to both apps over HTTP/1.1.** Over
  HTTP/2 it resets the stream (`PROTOCOL_ERROR`). So **BadHost is not
  mitigated at Fly's proxy**: the app's own Host handling is what counts.
  - API: no reflection observed.
  - Titiler 2.4.0: starlette 1.6.0, no reflection in the lab, unobserved
    in production. *Later (2026-11-02): observed, not reflected (Ryan's
    P3 run; SEC-17 row).*
  - PROD-PROBES P2/P3 as written use curl's default h2, so they can't
    score this. They need `--http1.1`.
- **Titiler has no `GH_SHA` label, and `fly image show` reports the
  platform manifest, not the pinned index.** Titiler is the stock image.
  Checking its deploy identity means resolving the index's amd64 child
  (`docker buildx imagetools inspect`), not comparing a commit SHA.

### Fix batch SEC-17/18/19 — post-push verification of `8c8e297` (2026-11-02)

Report: `../2026-11-security/VERIFY-PUSH-8c8e297.md`, evidence in
`../2026-11-security/raw/verify-push/`. Read-only, no `fly ssh`.

- **Deploy: clean.** Run `41506456853`: `test` (771 passed) gated
  `deploy-api` and `deploy-worker`; both passed. `/health` and `GH_SHA` on
  all four machines report `8c8e297`. All four proxy tiles have the same
  byte counts as before the push. The plotline.land smoke (every POST
  aborted in the browser) loads imagery, census and property. The worker
  reached `celery@… ready.` with no errors.
- **Predictions from `VERIFY-SEC-17-19.md` §Check after that push:**
  all three **confirmed**. The base-image move ("may also move SEC-20's
  base image; untested"): **confirmed**, 3.12.14 → 3.12.16. Titiler
  redeploying too: **deviation**, unpredicted (Z7 Later note).
- **P3 on Titiler: inconclusive.** `$TITILER_ACCESS_TOKEN` got `401
  Invalid access_token`. The value has whitespace and `&`, which curl
  won't put raw in a URL; it was sent percent-encoded. Still Ryan's to run
  with the token checked.
  *Later (2026-11-02): run by Ryan with the real token: `200`, Host not
  reflected, links on `http://172.19.23.170:8000/…`. SEC-17 closed; see
  its row.*
- **GDAL driver count:** not run (needs `fly ssh`). Still Ryan's.
- **Discovered:** no Fly health checks are defined on the API, worker or
  Titiler (`fly status` `CHECKS` empty), so a deploy's "good state" is
  machine state only. Not a defect in itself; recorded so nobody reads
  "good state" as "HTTP healthy".

### SEC-19 leftover — per-app deploy tokens (2026-12-11)

`FLY_API_TOKEN` covered every app. It is replaced by three Fly deploy
tokens, each scoped to one app, piped straight from `fly tokens create
deploy … -x 8760h` into `gh secret set` (no value captured anywhere).
`deploy.yml` keeps the env var name `FLY_API_TOKEN`; only the `secrets.*`
reference changed. `test_each_deploy_job_uses_its_own_app_scoped_token`
fails if any deploy job reads the shared secret again (delete-the-fix
checked: reverting only `deploy-api` turns it red).

| Job | App | Secret | Fly token |
|---|---|---|---|
| `deploy-api` | log0s-plotline-api | `FLY_TOKEN_API` | `gha-api`, expires 2027-12-11 |
| `deploy-worker` | plotline-worker | `FLY_TOKEN_WORKER` | `gha-worker`, expires 2027-12-11 |
| `deploy-titiler` | plotline-titiler | `FLY_TOKEN_TITILER` | `gha-titiler`, expires 2027-12-11 |

- **PREDICTION (push of this commit):** prod runs `8c8e297`, so the
  `changes` diff base is `8c8e297`. The diff touches `backend/**` (the new
  test), so `test`, `deploy-api` and `deploy-worker` run and pass, each
  authenticating with its own secret. `deploy-titiler` is **skipped**:
  `fly.titiler.toml` is unchanged. A `workflow_dispatch` run can't cover
  it either, because its `if:` has no dispatch clause. So `FLY_TOKEN_TITILER`
  stays unexercised until a push touches `fly.titiler.toml`.
  *Later (2026-12-11, before the push): on Ryan's call, a follow-up commit
  adds a comment to `fly.titiler.toml` so that Titiler is covered too.
  **PREDICTION (push through that commit):** `test`, `deploy-api`,
  `deploy-worker` **and** `deploy-titiler` all run and pass, each on its own
  secret. Titiler redeploys the same digest-pinned image (`5b739117…`), so
  nothing about the running Titiler changes except a new release number.*
- **Discovered: `fly tokens create … | gh secret set X` writes an empty
  secret when flyctl fails.** On the first attempt flyctl's session had
  expired, and `gh secret set` still ran on the empty stdin and created all
  three secrets. `gh secret list` then looked like success. `pipefail`
  changes only the exit code. They were overwritten by the real tokens
  the same day (confirmed against `fly tokens list -a <app>`). For the 2027
  renewal: gate the pipes on `fly auth whoami`, and confirm the token in
  `fly tokens list` rather than trusting `gh secret list`.
- **Discovered:** log0s-plotline-api also carries an app token named
  `flyctl deploy token` (created by Ryan, expires 2140-05-13), in addition
  to `gha-api`. Whether CI's `FLY_API_TOKEN` is that token or an org or
  personal token is settled when the old token is identified for revocation.

**Observed (2026-12-11, run `48828378637`, push of `7de07a7`):**

- **Four predicted jobs: confirmed.** `test`, `deploy-api` (1m57s),
  `deploy-worker` (2m06s) and `deploy-titiler` (59s) all succeeded. Every
  deploy job logged `flyctl.tgz: OK` and `FLY_API_TOKEN: ***` (the secret
  was injected and non-empty), and its `secrets.*` reference at `7de07a7` is
  the per-app one. New releases: API v89, worker v81, Titiler v12. `/health`
  and `GH_SHA` on both worker machines report `7de07a7`.
- **Unpredicted: `test-frontend` also ran** (and passed). The diff base was
  `8c8e297`, and the dependabot frontend merges that landed after it count
  as changed. The prediction only reasoned about this batch's diff.
- **Old token identified:** org-scoped `Org deploy token`, ID
  `JDBbB3Kpm6xPKiX1RpZ2PDRx7ocxe5zNDAB13JVuAn`, created 2026-04-14
  17:26:29Z (inferred from its 20-year expiry, 2046-04-09). The
  `FLY_API_TOKEN` secret was set 46 seconds later, at 17:27:15Z. This is
  an inference from timing; it is the only org-scoped token besides the
  three new ones. *(Answers the `flyctl deploy token` question above: that
  one is app-scoped to the API, expires 2140-05-13, and is **not** CI's
  token. It is still live and outside this batch: open, Ryan's call.)*
- **Revoke (2026-12-11, Ryan):** `Org deploy token` shows `REVOKED AT
  2026-12-11 16:50:43 UTC` in `fly tokens list --scope org`, and
  `FLY_API_TOKEN` is gone from `gh secret list`. The token half of SEC-19 is
  closed. **The row as a whole stays open:** top-level `permissions:` and the
  `Dockerfile.fly` base digests are untouched.
- **`flyctl deploy token` on log0s-plotline-api, investigated 2026-12-11.**
  Its expiry, 2140-05-13 08:07:19Z, is exactly 1,000,000 h after
  2026-04-14 16:07:19Z. That puts its creation 79 min before the org token
  (17:26:29Z) and 80 min before the `FLY_API_TOKEN` secret was set
  (17:27:15Z), one day after the Fly setup commit `372aa25`. Likely story
  (inference): a first attempt at an API-only CI token, replaced within the
  hour by an org token because one workflow deploys three apps, then left
  live. No user found: nothing in the repo names it; the repo has no
  Dependabot secrets and no environments; the only remaining Actions
  secrets are the three `FLY_TOKEN_*`. Not checked: Fly app secrets
  (`fly secrets` is outside this session's permissions) and Ryan's other
  repos or machines. Recommendation: revoke (Ryan).
  - **PREDICTION (revoke):** nothing breaks. CI's `deploy-api` uses
    `gha-api`. The next push touching `backend/**` passes `deploy-api`
    exactly as run `48828378637` did, and the API keeps serving. A
    deviation would mean something outside the repo held this token, and
    that something would start failing with Fly auth errors.
  - **Observed (2026-12-11):** Ryan revoked it. `fly tokens list -a
    log0s-plotline-api` shows `REVOKED AT 2026-12-11 16:52:15 UTC`;
    `gha-api` is the only live token on the app, and `/api/v1/health`
    returns 200 afterwards. **Verdict: confirmed so far, partly unobserved.**
    The CI half (the next `deploy-api` passes) waits for the next push that
    touches `backend/**`. Anything outside the repo that held the token
    would only show itself when it next tries to use it.

### SEC-19 leftover — `permissions:` (2026-12-11)

`31c7458` adds top-level `permissions: contents: read` to `deploy.yml`.
`test_workflow_token_is_read_only` fails if the block is missing, gains a
second scope, or any job declares its own `permissions:` (all three
mutations checked). Repo default `default_workflow_permissions: read`,
read via the GitHub API; that settles the finding's UNVERIFIED line.

- **PREDICTION (push of `31c7458`):** the diff touches `backend/**`, so
  `changes`, `test`, `deploy-api` and `deploy-worker` run and all pass.
  `deploy-titiler` is skipped (`fly.titiler.toml` unchanged); `test-frontend`
  is skipped (prod will be on `7de07a7`, and nothing under `frontend/`
  changed since). Checkout and `dorny/paths-filter` (git diff on push)
  work under `contents: read`. The run's "Set up job" log lists
  `GITHUB_TOKEN Permissions: Contents: read` and **only that**. A failure
  naming `Resource not accessible by integration` would falsify the
  "nothing needs more" claim. This push is also the CI half of the
  orphaned-token prediction above: `deploy-api` on `gha-api`.

**Observed (2026-12-11, run `48840951286`, push of `738ec5d`):**

- **Jobs: confirmed.** `changes`, `test`, `deploy-api` and `deploy-worker`
  succeeded. `deploy-titiler` and `test-frontend` were skipped. API v90 and
  worker v82; `/health` reports `738ec5d`. No `Resource not accessible`
  in any job's log.
- **Token permissions: deviation.** Every job's "Set up job" lists
  `Contents: read` **and `Metadata: read`**, not Contents alone. GitHub
  always grants `metadata: read` once any scope is declared, and it can't
  be set lower. So the prediction's "only that" was wrong about GitHub,
  not about the workflow, and nothing broader than predicted appears.
- **Orphaned-token prediction, CI half: confirmed.** `deploy-api` passed
  on `gha-api` after `flyctl deploy token` was revoked.

### SEC-19 leftover — base-image digests (2026-12-11)

`be2e297` pins `python:3.12-slim@sha256:5b5fe805…` and
`ghcr.io/astral-sh/uv:0.11@sha256:77280f2f…`: the multi-arch index digests
that the `738ec5d` production build resolved (run `48840951286`, deploy-api
log). Both still equal the tags' digests on 2026-12-11 (`docker buildx
imagetools inspect`). A local build runs Python 3.12.16 and uv 0.11.33.
`test_fly_base_images_are_pinned_by_digest` fails on either pin's removal
(both checked). Its first draft had a regex that never matched the `FROM`
line and passed the mutations only by accident (a length check); fixed
before commit.

- **Accepted tradeoff (rests on a manual habit):** a pin never receives a
  Python or Debian patch release on its own. SEC-20's 3.12.14 → 3.12.16
  came *from* a tag re-resolving on rebuild, and that passive path is now
  closed. There is no `.github/dependabot.yml`, so nothing proposes bumps.
  Stated at the site in `Dockerfile.fly`. Open: whether to add a Dependabot
  `docker` config (unverified that it picks up `Dockerfile.fly` and the
  `COPY --from` reference).
- **PREDICTION (push of `be2e297`):** `test`, `deploy-api` and
  `deploy-worker` run and pass; `deploy-titiler` and `test-frontend` are
  skipped. Each deploy log's buildkit `FROM` lines name exactly
  `5b5fe805…` and `77280f2f…`. `/health` reports the pushed head. The image
  content is unchanged: Python 3.12.16 (not observable without `fly ssh`;
  inferred from the identical digest).

**Observed (2026-12-11, run `48842671371`, push of `93dcd37`):**

- **Jobs: confirmed.** `test`, `deploy-api`, `deploy-worker` passed;
  `deploy-titiler` and `test-frontend` skipped. API v91, worker v83.
  `/health` and `GH_SHA` on both worker machines report `93dcd37`.
- **Digests: confirmed, with a deviation in the evidence's form.**
  `deploy-api` logs `FROM`/`resolve` lines naming exactly `5b5fe805…` and
  `77280f2f…`. `deploy-worker` logs no `FROM` lines: Depot reused the API
  build's layers (`CACHED`), and the digests appear only in its `load
  metadata` lines. They are the same two.
- **Python version:** unobserved, as predicted (inferred from the digest).

**Dependabot, investigated 2026-12-11** (dependabot-core
`docker/file_fetcher.rb`, `file_parser.rb`, `update_checker.rb`; GitHub
docs). Source-level reading, not yet observed in a run:
`Dockerfile.fly` **is** picked up (`/dockerfile|containerfile/i`, unanchored,
configured directory only). **Only `FROM` lines are parsed**, so the
`COPY --from=ghcr.io/astral-sh/uv…` pin would never get a bump unless it
moves to its own `FROM … AS uv` stage. Digest-only refreshes of an unchanged
tag are proposed, after a 3-day default cooldown on Docker Hub; on ghcr.io
the cooldown is probably skipped. Tag bumps (`3.13-slim`, uv `0.12`) would
also be proposed. An `ignore` rule with `version-update:semver-minor`/`-major`
should block them, but **whether that rule also blocks digest-only refreshes
is unconfirmed**: the code suggests it doesn't, and the docs are silent.
Anonymous access to public ghcr.io: likely, not confirmed. Proposal awaiting
Ryan: a `docker` Dependabot config plus the uv `FROM … AS uv` restructure.

**Dependabot digest refresh (2026-12-11, `bc5e315`, committed, not pushed).**
On Ryan's go-ahead: `.github/dependabot.yml` adds one `docker` entry for `/`,
weekly, with `ignore: dependency-name "*"` on semver-major and -minor. uv
moves to `FROM ghcr.io/astral-sh/uv:0.11@sha256:77280f2f… AS uv` plus
`COPY --from=uv`. The copied `/usr/local/bin/uv` is byte-identical to the
pinned image's `/uv` (sha256 `f51d8564…`), and a local build still runs
Python 3.12.16 / uv 0.11.33. The pin test now also requires every
`COPY --from` to name a stage; three mutations checked (either pin removed,
or the old `COPY --from=<image>` form).

- **PREDICTION (push of `bc5e315`'s batch):** CI: `test`, `deploy-api`,
  `deploy-worker` pass; Titiler and `test-frontend` skip. The build logs name
  the same two digests. The API/worker image layers above the uv copy are
  unchanged in content.
- **PREDICTION (Dependabot's first `docker` run, shortly after the push):**
  it finds `Dockerfile.fly` and exactly two dependencies, `python` `3.12-slim`
  and `astral-sh/uv` `0.11`, and opens **no** PR: both digests are current,
  and the tag moves are ignored. Observable as no `docker` PR in `gh pr list
  --author app/dependabot` (baseline: highest PR #28, at 2026-12-11 17:53Z,
  none for docker) and in the run log under Insights → Dependency graph →
  Dependabot (Ryan's view). A PR proposing `3.13-slim`/`3.14-slim` or uv
  `0.12` **falsifies** the ignore rule.
- **PREDICTION (the unconfirmed point):** the minor/major ignore does **not**
  block digest-only refreshes. The next time Docker Hub re-pushes
  `python:3.12-slim`, a PR moving only the `5b5fe805…` digest appears after
  the 3-day cooldown. Official images are rebuilt often, so expect one
  within about 3 weeks. **No such PR by 2027-01-08 while `imagetools
  inspect python:3.12-slim` shows a different digest falsifies this**, and
  the fallback is the manual bump in `Dockerfile.fly`'s header.
- Existing pip/npm Dependabot security PRs are unaffected: the new file has
  no entry for those ecosystems.

**Observed (2026-12-11, push of `801fec6`):**

- **CI, run `48844462129`: confirmed.** `test`, `deploy-api`,
  `deploy-worker` passed; Titiler and `test-frontend` skipped. API v92,
  worker v84; `/health` and `GH_SHA` on both worker machines report
  `801fec6`. Both builds log `FROM` lines naming exactly `5b5fe805…` and
  `77280f2f…`. "Layers above the uv copy unchanged in content":
  **unobserved** (no layer diff was taken; the local `f51d8564…` binary
  match is the evidence).
- **Dependabot first run, Actions run `48844469912` (job `1781196572`):
  confirmed.** It started 2 s after the push and parsed `Dockerfile.fly`.
  It checked exactly `python 3.12-slim` and `astral-sh/uv 0.11`, applied
  both ignore conditions from `.github/dependabot.yml`, and logged `Latest
  version is 3.12-slim` / `0.11` and `No update needed` for each. No PR
  opened: the highest Dependabot PR is still #28, and none are for docker.
  Settled by the log, previously unconfirmed: anonymous public ghcr.io
  access works, and `skipping cooldown for astral-sh/uv:0.11` (no ghcr
  publication date) holds as the source reading said.
- **Digest-refresh prediction: still open**, check due 2027-01-08 (see
  above). The run shows the ignore keeps `3.12-slim` as the target tag. It
  does not yet show a digest-only PR, because the digest is current.
  A one-time, read-only Claude cloud task (`trig_017hh6zrm2dzS9VHyxaLhUnR`)
  runs the check at 2027-01-08 16:00Z and reports a verdict. It doesn't
  write here: whoever reads its result records it next to the prediction.

### Dependabot backend security PRs (2026-12-11)

Report: `../2026-12-dependabot-backend/REPORT.md`. `c013408` takes #17
(certifi), #25 (anyio), #26 (mako), #27 (cryptography, dev-only and not
in the production export) and #28 (pydantic-settings) as **one lockfile
commit**. Package entries are identical to the PRs'; uv 0.11.33 keeps the
lock at `revision = 3`. Tests 762 passed with Postgres; ruff and mypy are
clean. Async HTTPS through the new anyio and certifi gets a 200 from the
production API, Planetary Computer and the Census geocoder. **Deployed
2026-12-11** (API v93, worker v85).

- **Discovered: CI never tests a Dependabot PR.** `deploy.yml` triggers
  only on push to `main` and on dispatch, so a PR's checks are CodeQL and
  Cloudflare Pages. A backend PR merged in the GitHub UI deploys
  API/worker with tests running only *after* the merge, on `main`: the
  `test` job gates the deploy jobs, so untested code doesn't reach Fly,
  but it does reach `main`. Open: a `pull_request` trigger for `test` is
  Ryan's call.
- **Discovered: lockfile revision churn.** Dependabot's uv 0.13.7 writes
  `revision = 5`; uv 0.11.33 accepts it with `--locked`/`--frozen`
  (checked) but writes 3. The header changes back and forth; harmless.
- **Pillow 12.3.0 → 13.0.0 (#11): `5ac31a0`, deployed 2026-12-11 (API v94, worker v86).** 43
  alerts (5 critical), reachable through `preview_renderer.py:130`
  `Image.open` on fetched tiles. Taken as its own commit because it is a
  major version. Report addendum has the breaking-change review.
  - **PREDICTION (smoke, written to a scratch file at 18:34:11Z, before the
    13.0.0 run; quoted verbatim):** "tiles: identical hashes … pixels (RGB
    composite before save): identical … jpeg bytes: may differ, only if the
    wheel's bundled libjpeg-turbo changed; if they differ, the decoded max
    abs pixel diff stays <= 2". **Observed: confirmed.** Tiles, composite
    and JPEG are byte-identical on all three locations. The 12.3.0 repeat
    run was identical as well, so the comparison measures Pillow, not
    Titiler.
  - **Discovered: no test covers `render_preview` or its compositing.** The
    suite passes with Pillow swapped out entirely, so the tests only show
    that nothing else imports Pillow. Open: a fixture-tile compositing test
    would make the next Pillow bump a test result, not a manual smoke.
  - **PREDICTION (push of `5ac31a0`):** `test`, `deploy-api`,
    `deploy-worker` pass; Titiler and `test-frontend` skip. The build
    installs `pillow==13.0.0`. All 43 open Pillow alerts move to fixed
    within minutes of the push, and #11 closes within a day. Featured
    previews are pre-rendered JPEGs served from `static/`; this deploy does
    not re-render them, so the live site's images don't change.
  - **Observed (2026-12-11, run `48850277823`, push of `f321a45`):**
    CI **confirmed**: `test`, `deploy-api`, `deploy-worker` passed; Titiler
    and `test-frontend` skipped. API v94, worker v86, `/health` and `GH_SHA`
    `f321a45`. The build installs `pillow==13.0.0`. Alerts **confirmed**:
    all 43 Pillow alerts are `fixed`, and the repo has **0 open backend
    (pip) alerts**. Previews unchanged: `/api/v1/featured` 200, and
    `/static/featured/hudson-yards.jpg` 200 `image/jpeg`. No traceback or
    5xx in the API's recent logs. #11 auto-close: **pending**, same window
    as #17/#25–#28 (check by 2026-12-12 18:30Z).
    *Later (2026-12-25): **falsified**, see the PR auto-close note below.*
- **PREDICTION (push of `c013408`):** `test`, `deploy-api`, `deploy-worker`
  run and pass; Titiler and `test-frontend` skip. The new image's
  `uv export` carries anyio 4.14.2, certifi 2026.10.18, mako 1.4.2,
  pydantic-settings 2.14.2, and no cryptography. Within a day, Dependabot
  closes #17, #25, #26, #27, #28 as up to date, and the backend alerts for
  anyio (#4, #5), certifi (#50), cryptography (#1, #3, #6, #7), mako (#8)
  and pydantic-settings (#2) move to fixed. #11 and the Pillow alerts stay
  open.

**Observed (2026-12-11, run `48847280596`, push of `baf00d5`):**

- **CI: confirmed.** `test`, `deploy-api`, `deploy-worker` passed; Titiler
  and `test-frontend` skipped. API v93, worker v85; `/health` and `GH_SHA`
  on both worker machines report `baf00d5`. The `deploy-api` build log
  installs `anyio==4.14.2`, `certifi==2026.10.18`, `mako==1.4.2`,
  `pydantic-settings==2.14.2`, and never mentions `cryptography`.
- **Alerts: confirmed.** #1–#8 and #50 all show `fixed` at
  18:29:22–23Z, about a minute after the deploy. Pillow #10 (and the rest)
  are still open.
- **PR auto-close: pending.** At 18:30Z #17, #25–#28 are still open, and
  no Dependabot run has started since the push. Within the one-day
  window. Check by 2026-12-12 18:30Z; if they're still open then, the
  prediction is falsified and closing them is Ryan's.
  *Later (2026-12-25): **falsified.** #11, #17 and #25–#27 were still open
  13 days on, although `main` had their versions. #28 was merged by hand
  (`852ad57`, only the lockfile `revision` 3 → 5). The rest were closed by
  hand on Ryan's go-ahead at 04:38–04:39Z, along with the npm PRs below.
  Don't count on Dependabot closing a PR whose bump landed separately.*
- **New alert, open, no action available (#123, GHSA-rr9w-vmjp-9cg9,
  medium, 2026-12-22):** Pillow `<= 13.0.0`, `ImageMath` integer divide or
  modulo can crash the process. No patched version exists. Not reachable:
  nothing in `backend/` uses `ImageMath`. Revisit when a fix ships.

### Frontend dependency advisories + renderer test (2026-12-11)

Report: `../2026-12-frontend-deps/REPORT.md`. **Committed, not pushed:**
`48955a6` (in-range: react-router, lodash, protocol-buffers-schema and five
dev tools), `fb9430a` (maplibre-gl 5.24.1), `40652a2` (vite 6.4.6, vitest
4.1.12), `e7fe5b6` (eslint 9, typescript-eslint 8, flat config), `b103f0b`
(ws), `41811e3` (renderer test). Clears all 38 open npm alerts in 16
packages; `npm audit` reports 0, prod and dev. Each fix takes the smallest
fixed major, not Dependabot's latest: vite 6 not 8, vitest 4 not 5,
eslint 9 not 10. The browser-facing steps were smoked in headless
Chromium against the local stack, with the bundle under test verified by
its `index.html`. There were 0 page or console errors across initial load,
a Landsat timeline switch and Compare, with results matching between
maplibre 4/5 and vite 5/6.

- **Discovered: Vitest 3+ `restoreMocks` no longer resets `vi.fn()`.**
  Call history leaked between tests, and 2 tests failed under vitest 4.
  `mockReset: true` in `vitest.config.ts` restores the Vitest 2
  isolation; a comment at the site says why.
- **Discovered: renderer overlap order contradicted its comment.**
  `alpha_composite` lets a later mosaic component overwrite the primary
  tile wherever both are opaque. The old comment claimed components only
  fill gaps. The behaviour is kept and pinned
  (`test_later_tile_wins_where_both_are_opaque`); the comment is
  corrected. ~~**Open, Ryan's call:** should the primary win? Changing it
  would re-order the composite and re-render existing previews.~~
  **Resolved:** `beecf29`, 2026-12-11 (committed, not pushed). Ryan's
  call: the primary wins. See the push predictions below.
- **Closed: renderer test gap** (from the Pillow pass). `decode_tile` and
  `composite_tiles` have 6 tests; 5 mutations are caught; real renders
  keep the same hashes after the extraction.
- **Process error, recorded:** the first step-1 browser smoke tested the
  wrong bundle (a stale `vite preview` held the port). Caught from the
  log, harness fixed, step 1 rerun; details in the report.
- ~~**Pre-existing, unchanged:**~~ **Resolved:** `61a105c`, 2026-12-11. `prettier --check` failed on
  `src/api/client.ts` and `src/components/SearchBar.tsx` on `main`.
- **PREDICTION (push of this batch):**
  - CI: `changes` marks backend and frontend. `test` (768 passed),
    `test-frontend` (19 passed + 1 expected fail), `deploy-api` and
    `deploy-worker` pass; `deploy-titiler` skips.
  - Cloudflare Pages builds `main` and its check on the head commit
    succeeds. The risk is its build image's Node version: vite 6 needs
    Node 18+, and the Pages Node version has not been checked. A failed
    Pages build leaves the previous deploy serving, and it would show as
    a failed check.
    *(Checked before the push: `frontend/.nvmrc` pins `20`, which Pages
    honours, inside vite 6's `^18 || ^20 || >=22`. The risk is mostly
    retired. It remains only if the Pages project overrides
    `NODE_VERSION`.)*
- **OBSERVED (pushed 2026-12-11, `d074761`, run `48874774343`):**
  - CI jobs: **confirmed.** `changes`, `test`, `test-frontend` (19 passed
    + 1 expected fail), `deploy-api` (v95) and `deploy-worker` (v87)
    succeeded; `deploy-titiler` skipped. `/health` reports `d074761`.
    **Deviation, test count:** CI ran 780 passed, not 768. The local run
    skipped 12 Postgres-only tests that CI runs, so 768 was the wrong
    number to predict. No test is missing.
  - Cloudflare Pages: **confirmed.** The check on `d074761` succeeded,
    and plotline.land serves a new bundle that contains maplibre
    `5.24.1`.
  - npm alerts: **confirmed.** All 65 npm alerts (the 38 open ones plus
    earlier ones) are `fixed`; 0 alerts of any ecosystem are open.
  - Dependabot PRs: **pending.** All of #12–#16, #18–#21, #23 and #24 are
    still open about 10 minutes after the push. The prediction allows a
    day.
    *Later (2026-12-25): **falsified.** All 11 were still open 13 days on,
    and were closed by hand on Ryan's go-ahead.*
  - Production smoke (GET-only): **confirmed.** On
    `/explore/<hudson-yards>`: 0 page errors, 96 tiles OK / 0 bad, a
    Landsat switch (+30 tiles), and Compare with 2 maps. The 6 console
    errors are exactly the 6 POSTs the harness blocked (timeline, 2
    imagery warmups, 3 Cloudflare RUM beacons). The page loaded without
    them.
  - All 38 npm alerts move to `fixed` within minutes. Dependabot closes
    the npm PRs (#12–#16, #18–#21, #23, #24) within a day.
  - A headless smoke of `plotline.land/explore/<hudson-yards>`, with
    every non-GET request aborted, shows 0 page errors and tiles
    returning 200.
- **Primary-wins re-render (`beecf29`, 2026-12-11):** `composite_tiles`
  now paints in reverse, so `tiles[0]` sits on top. All six featured
  previews were re-rendered locally. Before the change, the local renders
  were byte-identical to the committed JPEGs, so the local stack
  reproduces them. The input tile hashes are unchanged. hudson-yards
  (3 tiles, 1,040 px changed, a 70 px seam) and
  navy-yard-capitol-riverfront (3 tiles, 25,910 px, a 186 px strip) got
  new JPEGs. The four single-tile previews are byte-identical.
- **Discovered, not fixed: Navy Yard preview has a black corner.** A
  215×90 px region at the bottom right (x 457–671, y 198–287 of
  672×288) is black in both the old
  and new render: none of the snapshot's 3 COGs covers it. The
  black-canvas fallback is working as designed. Options: a different
  snapshot, a smaller `half_side_m` for that card, or accept it.
  **Open, Ryan's call;** it is visible on the landing page today.
  *Later (2026-12-12): this is R1, not the choice of snapshot.*
  *Later (2026-12-26): both, as it turns out. A fourth tile exists for 2023
  and for six other years; three years have only two tiles in the
  collection. The selector may now take four (`ade7431`). And the card's
  year is chosen by its whole mosaic (`b146851`): after the requeue the
  latest year is 2025, two tiles over 59% of the card, and the renderer
  would have fallen back to it. Committed on branch `batch-5-6-imagery`,
  not deployed. The corner stays black on the landing page until the
  requeue and the re-render (TM-5) have run.*
  *Later (2026-12-26, evening): both have run. The card is 2023, four
  tiles (`28ef764`, deployed 18:25Z).*
- **PREDICTION (push of `beecf29`, `61a105c` and this docs commit):**
  - CI: `changes` marks backend and frontend. `test` (781 passed:
    780 + 1 new), `test-frontend`, `deploy-api` and `deploy-worker` pass;
    `deploy-titiler` skips. Cloudflare Pages builds; formatting only, so
    the JS behaves the same.
  - Live `/static/featured/hudson-yards.jpg` and
    `/static/featured/navy-yard-capitol-riverfront.jpg` serve sha256
    prefixes `ee8492fe049b5df4` and `88dcdb7b81748a12`. The other four
    stay `597c0784…`, `bde07110…`, `0a3903b8…` and `9f2850b3…`.
  - No DB change: `preview_image_url` values are the same paths.
- **OBSERVED (pushed 2026-12-11, `5cf4832`, run `48886718418`):**
  - CI: **confirmed.** `changes`, `test` (781 passed), `test-frontend`,
    `deploy-api` and `deploy-worker` succeeded; `deploy-titiler`
    skipped. Cloudflare Pages succeeded. `/health` reports `5cf4832`.
  - Live JPEGs: **confirmed.** All six served hashes match the
    prediction exactly: hudson-yards `ee8492fe049b5df4` and navy-yard
    `88dcdb7b81748a12` are new; the other four are unchanged.
  - The primary-wins fix is **deployed**. The Navy Yard black corner
    is still open.

## Sleep: suspend and single machines (2026-12-11)

Recon: `../../ops/2026-11-sleep-recon.md`. Execution report:
`../../ops/2026-12-sleep-execute.md`. **Committed, not pushed, not deployed
as of 2026-12-11.** Until Ryan pushes, production still runs
`auto_stop_machines = off`.
*Later (2026-12-11, 23:37Z): pushed and **deployed** at `08f83f0` (API v97,
worker v89, Titiler v13). Suspend is live on both apps.*

**Topology.** This replaces "two API machines" wherever an older row says it.

- **API and Titiler: 1 machine each, on suspend**
  (`min_machines_running = 0`). Ryan scaled both by CLI on 2026-12-11;
  `fly scale show` confirms 1 and 1.
- **The count lives in Fly, not in `fly.toml`.** It is held by
  `fly scale count 1`, plus `--ha=false` on both deploy commands in
  `deploy.yml`. flyctl adds a machine only to a process group that has none,
  so a normal deploy keeps 1. `--ha=false` covers a deploy from zero, which
  would otherwise create two (read in flyctl v0.4.123's source, the version
  CI pins).
- **Worker: always on, plus its stopped standby (O7).** It is not on suspend
  because Fly wakes machines only on HTTP traffic, and Celery receives none.
  Its deploy command has no `--ha=false`, on purpose. Fly's docs say flyctl
  v0.5.15 and later no longer creates standbys, so once CI's pin passes that
  version, a destroyed standby will not come back on deploy.
  *Later (2026-12-25): the machine was replaced, and the standby had to be
  pointed at the new one by hand. flyctl 0.5.31 can't do that. See OD-1.*
- **Accepted: every API or Titiler deploy is now a short outage.** There is
  no second machine to serve while the only one restarts. The site no longer
  needs to be always on, which is the assumption this accept rests on.

| # | Status | Where it stands |
|---|---|---|
| SL-1 | **Resolved by the commit that adds this note (`ci: boot the new API image after deploy`, `6ca3d78`, 2026-12-12).** *Deployed 2026-12-12T05:52Z at `3bef1cf`; the step passed on its first run.* `deploy-api` now calls `/health` after the deploy, which wakes the API and runs its migrations, and goes red unless the pushed SHA answers. The worker still deploys in parallel, so M10's original short window remains. *Original row follows.* | **A deploy to a sleeping API does not start it, so its migrations wait for the next request.** flyctl skips launch for a suspended or stopped machine (`shouldSkipLaunch`, v0.4.123) and the job still passes. Migrations run only when the API boots (`entrypoint.sh`), while the always-on worker gets the new code at once. M10 accepted that window as "seconds"; it can now last until the next visitor. In that case a green run also doesn't prove that the new API image boots. In practice the `changes` job wakes the API about 2 minutes before the deploy, which makes this unlikely, not impossible. Until fixed: curl `/api/v1/health` after every push. Likely fix: do that in `deploy-api`. |
| SL-2 | **Resolved with SL-7 (`fix(db): survive connections that died during suspend`, `3bef1cf`, 2026-12-12).** *Deployed 2026-12-12T05:52Z at `3bef1cf`; not exercised in production yet.* Both Redis clients now retry once on a fresh connection. *Original row follows.* | **The first search after a resume may get a 503.** The Redis clients have no retries (`Retry(NoBackoff(), 0)`, checked on both clients) and no health check, so a socket that died during sleep surfaces as an error. The limiter on `POST /geocode` and `POST /parcels/{id}/timeline` fails closed, which turns that error into a 503. Reads fail open. The database pool is covered by `pool_pre_ping`. Score it during the cold-load test. Likely fix: a retry on the clients in `db.py`. *Later (2026-12-12): **tested once, not reproduced.** The API slept 23:59:13Z to 00:11:22Z, then Ryan clicked a featured card, which sends the fail-closed timeline POST. No `Rate limit check failed` line, open or closed, was logged. Likely reason: redis-py's pool tests a connection before handing it out and reconnects if it was closed, so the claim above that a dead socket surfaces as an error was too strong. Still possible after a longer sleep, if the far side disappears without closing the connection. Production has no access log, so the POST's status itself was not seen; Ryan reports the page loaded normally. Downgraded: no fix planned unless that log line appears.* **Later the same day: reproduced, downgrade withdrawn.** After a longer sleep the API logged `Rate limit check failed open: Timeout reading from …upstash.io` (05:20:28Z). A locally simulated dead connection fails the first command after 2 s, which the fail-closed limiter turns into a 503. Same cause as SL-7. |
| SL-3 | **New, open. Inferred from Fly's docs.** | **`fly ssh` work on the API machine no longer keeps it awake.** The proxy counts only its own traffic, so it can suspend the API under a running script, and the API may already be asleep when the session starts. Earlier sweeps ran on this machine (`../2026-08-m4-ledger/SWEEP-PROMPT-1.md`). Run scripts on `plotline-worker` instead: same image, always on. *Later (2026-12-13): this advice holds only while the worker is always on. If SL-9 is built, the worker must stay awake while a script runs, and must be woken before `fly ssh`. `../2026-12-worker-sleep/REPORT.md` section 5.* *Later (2026-12-25, `1de7041`; committed, not deployed): `requeue_parcels.py --require-sha` and `revalidate_landsat.py --skip-swept-since` now refuse on the API's machine. They read the image of the machine they run on, and only a `plotline-worker` machine counts.* |
| SL-4 | **Resolved by the commit that adds this row (`fix(timeline): keep finished requests finished`, 2026-12-11). Committed, not deployed.** *Later (2026-12-11): that commit is `08f83f0`, deployed 23:37Z on the API and both worker machines. The guard has not fired in production yet.* | **Janitor revival.** The janitor (O2) failed a request, then the request's Celery message arrived and `_run_timeline_inner` set it back to `processing` without checking. Reproduced on local Postgres and Celery: a 3-hour-old request ended `complete` while still carrying "Stranded: worker died mid-task". If a re-POST had already created a replacement, the old message crashed on `uq_timeline_requests_parcel_inflight` instead. Now a terminal status is final: `update_timeline_request_status` re-reads the row under a lock and refuses. That also covers redelivery of a `complete` or `partial` request, and four other writes with the same bug: the final status write, both error handlers, and the stale takeover. 7 tests; 5 mutations, all caught. **Cost, accepted:** a request that waited out a worker outage longer than 45 minutes used to finish late; now it stays failed until someone visits again. Clients had already been told it failed, so finishing it silently was the worse outcome. |
| SL-5 | **New, open. Report only, by instruction.** | **The silent 202.** `.delay()` succeeds with no worker running, so `POST /parcels/{id}/timeline` returns 202 for work nothing is doing (observed locally: 202, queue length 1, no worker). **It is a delay** when the worker comes back before the row has been untouched for 45 minutes: the message waits in Redis with no expiry, then runs. **It is a loss** when (a) the worker boots after 45 minutes, because the janitor fails the row before the message is read; or (b) Redis loses the queue, in which case the row sits `queued` until the janitor or a re-POST fails it. A re-POST after 45 minutes fails the old request but queues a new one, so the work moves rather than disappears. Before SL-4, case (a) was a delay; now it is a visible failure. The worker being always on keeps this rare, which is the assumption to revisit before the worker is ever allowed to sleep. *Later (2026-12-13): that assumption has now been reviewed. Production had 5 runs in 60 days, so a sleeping worker would be the normal case, not the rare one. The plan wakes it on dispatch and again from the status route. `../2026-12-worker-sleep/REPORT.md` sections 1 and 4. Still open.* *Later (2026-12-12): the janitor makes a lost message visible at the next worker boot, not after 45 minutes. See NV-13.* *Later (2026-12-24), queue batch 1, committed and not deployed:* a request whose message was lost stops counting against admission after 45 minutes, with no boot needed (NV-13, `6aebcde`). It still turns `failed` only at a worker boot or when its parcel is opened again, and the second only if it was a full-scope request (DS-1). A dispatch that cannot get an answer from Redis now fails in about 4 s and the request reads `failed` (PB-1, `d883ed5`). The silent 202 itself is unchanged: with Redis up and no worker, the publish still succeeds. |
| SL-6 | **Resolved by the commit that adds this note (`fix: skip dead Redis connections on wake, refresh redelivered runs`, `e6f86fa`, 2026-12-12).** *Deployed 2026-12-13T03:10Z on the API and both worker machines; no redelivery has exercised it there yet.* `update_timeline_request_status` now sets `updated_at` on every accepted change. Checked on Postgres: a row 60 minutes old reads as 0 after redelivery. *Original row follows.* | **A redelivered run keeps its old timestamp, so it can be declared dead while running.** Setting `processing` on a row that is already `processing` changes nothing, so SQLAlchemy sends no UPDATE and `updated_at` stays at the first delivery (checked on local Postgres). After a hard worker kill, Redis returns the message about 60 minutes after first delivery, past the 45-minute limit. A re-POST during that second run therefore fails it and starts a duplicate pipeline. SL-4 stops the first run from overwriting the failed status, but both still do the work. Likely fix: set `updated_at` explicitly at task start. |
| SL-7 | **HIGH. Resolved by the commit that adds this note (`fix(db): survive connections that died during suspend`, `3bef1cf`, 2026-12-12).** *Deployed 2026-12-12T05:52Z at `3bef1cf`, and confirmed there after a 61-minute sleep.* Caused by suspend (`bfef9df`). `pool_recycle=240` replaces connections old enough to have slept, and `tcp_user_timeout=5000` bounds the pre-ping on the rest. Simulated locally by dropping packets on live connections: before, every dead connection hung past a 20 s cutoff; after, 5 s once at worst, and no delay when the recycle applies. Not verified: whether the machine's clock is already correct when the first request arrives, which the recycle depends on; if not, that request pays the 5 s. | **After a long sleep the API hangs.** Observed 2026-12-12, 05:35Z to 05:39Z: the machine was awake and static files were served, but `/health` and `/featured` got no answer for 30 to 40 s at a time. The API's socket table showed the cause: all 10 pooled database connections were dead, each with its 36-byte pre-ping unacknowledged after 5 to 10 retries. The far side had dropped them during sleep without telling us. `pool_pre_ping` does not help, because the ping itself waits for the kernel to give up (`tcp_retries2 = 15`, about 15 minutes). Each dead connection hangs one request, so it clears after 10 requests and returns after the next long sleep. **SL-2's "the database pool is covered by `pool_pre_ping`" was wrong.** It also breaks CI's change detection: that `/health` call has a 10 s limit and falls back to the parent commit (Z7). The first cold-load runs missed it because they followed sleeps of 8 and 12 minutes. |
| SL-8 | **Resolved by the commit that adds this note (`fix(db): do not raise when closing a dead Redis connection`, `039550b`, 2026-12-13).** *Deployed 2026-12-13T18:30Z on the API and both worker machines (run `49146969468`, 795 tests passed). Not exercised there yet: the next deploy that replaces a slept API should log `Redis close failed` and no traceback.* `close_async_redis` now logs `Redis close failed` and returns. Cause confirmed: over TLS, which production uses, the close waits for a reply from the server. A frozen local TLS server gave the same error before the fix and only the warning after it. Plain TCP and the `httpx` clients closed in the same cleanup are not affected. The close still takes up to 2 s. The deploy that ships this still shuts down `e6f86fa`, so it can log the old traceback once more (it did, at 18:29:49Z). *Original row follows.* | **Shutting down after a sleep logs a traceback.** When the push of `e6f86fa` replaced the API at 2026-12-13T03:10:29Z, the outgoing `3bef1cf` process failed in `close_async_redis` (`Timed out closing connection after 2`, then `Application shutdown failed`). Likely cause (inferred): it was closing a Redis connection that died during suspend. `e6f86fa` does not change this path. **Harmless on the API:** it is the last shutdown step, and the process exited with code 0 after about 2 s. **Fix before the worker sleeps:** `app/tasks/timeline.py` awaits the same function in its cleanup, where an exception could turn a finished run into a task error. |
| SL-9 | **Approved by the owner, 2026-12-24. Not built. To be built last, after the queue's requeues are done.** *Earlier status follows.* Open. Planned, not built; waiting on the owner's decision (2026-12-13). | **Let the worker sleep.** Feasible: the worker stops itself after 10 idle minutes and the API wakes it with a private Flycast request. Saves about $16 a month (machine about $8, Redis about $8) and adds about 10 s to each new address. Two traps found: Fly's default `SIGINT` makes Celery exit with code 1, which `on-failure` restarts, so the worker must exit 0 from inside; and adding a service turns the standby into an ordinary second worker. Flycast waking this app is documented but not tested. `../2026-12-worker-sleep/REPORT.md`. *Later (2026-12-24), what queue batch 1 changes for this plan (`d883ed5`, `6aebcde`; committed, not deployed):* **(1)** The cap can no longer deadlock the wake: requests older than 45 minutes are not counted. Younger ones are, so 30 new addresses inside 45 minutes with a worker that never wakes still fill it, until the oldest ages out. **(2)** The report's section 4 says the janitor fails an unread row "after 45 minutes". It does that at the next worker boot, which under this plan is the next wake. Until then the row blocks its own parcel (DS-1). *Later, same day: not once `b39ca74` is deployed; the next request for that parcel takes the row over.* **(3)** The wake belongs in `dispatch_timeline_task`, after `_publish_timeline_task` and outside its error handler, so a failed wake cannot mark a queued request `failed`. The publish now uses one short-lived connection, so there is no pooled publisher state for a sleeping machine to break. **(4)** The worker's own Redis connections still have no socket timeout. Batch 1 left them alone on purpose, so the report's reason against suspending the worker stands. **(5)** If this plan is rejected, worker boots stay as rare as deploys, and DS-2's trigger fires. *Later (2026-12-25), what queue batch 10 changes for this plan (`1de7041`; committed, not deployed):* **(6)** The scripts' SHA gate asks no running process, so a sleeping worker does not break it. It reads the machine the script is on. If adding a service turns the standby into a second ordinary worker, a task can run on a machine the gate did not read (DG-6). **(7)** `deploy-worker`'s worker-up step still assumes an always-on worker; batch 10 did not change it. *Later (2026-12-26, second round), by the owner: the UI restyle's build 1 (UR-B1) comes after batch 8 and does not jump this row. If this is ready to build, it goes first. If it is waiting on the requeues, build 1 may fill the wait.* |
| SL-10 | **New, open (2026-12-13).** | **The idle worker sends Redis about 4 million commands a month.** Measured locally with production's flags: 91 a minute, a third of them gossip and heartbeats that a single worker has no use for. That is about $8 a month at pay-as-you-go prices, and the owner reports a steady bill of about $8, so the idle worker is nearly all of it. Likely fix: `--without-gossip --without-mingle --without-heartbeat`, or SL-9. `../2026-12-worker-sleep/REPORT.md` sections 1 and 7. *Later (2026-12-24): measured again over 606 s on an idle local worker: 599 `BRPOP`, 302 `PUBLISH`, about 50 `PING` and 30 lock and restore commands, about 97 a minute. The 60 s sample missed the restore loop and caught 2 of the `PING`s. That is about 4.2 million a month, so the conclusion stands. Queue batch 1 adds nothing while idle (1,104 commands against 1,108) and 17 commands per dispatch.* |

- **PREDICTION (CI, push of this batch):** production is on `5cf4832`, and the
  diff touches `backend/**`, `fly.toml` and `fly.titiler.toml`. So `test`
  (788 passed: 781 + 7 new), `deploy-api`, `deploy-worker` and
  `deploy-titiler` run and pass; `test-frontend` skips. Afterwards API and
  Titiler each show 1 machine with `suspend`, and the worker still shows 2.
  Titiler keeps the same image digest.
- **PREDICTION (cold first load, Hudson Yards):** measured as `featured` +
  `imagery` + first tile, run in sequence by the script in the report. Warm
  baseline, 2026-12-11: 0.38 + 1.28 + 2.29 = **3.9 s**.
  - Both apps resumed from suspend, Neon asleep: **about 6 s, range 4.5 to
    9 s**. `featured` alone takes 1 to 3 s.
  - Both cold-started (first load after a deploy, or a discarded snapshot):
    **12 to 20 s**.
  - The Neon share is a guess: its wake time has not been measured.
  - *Added 2026-12-11, before any cold run: a second warm run on a
    neighbouring tile took 0.24 s, not 2.29 s, because Titiler had the file
    cached. That cache should survive a suspend, so a resumed run on a
    recently viewed scene could land near 3 s. Score that as a deviation
    caused by the cache, not as a faster resume.*
- **PREDICTION (Fly invoice, first full month, January 2027):** Ryan's
  estimate is **about $9**. Breakdown: worker about $8.30 (1 GB shared-1x at
  Fly's lax price, 31 days), plus $0.15/GB-month of rootfs for sleeping
  machines, plus active minutes. This session's range is **$8.80 to $10.50**.
  Above $11 falsifies it, and the first suspect is bot traffic keeping the API
  awake. Always-on API and Titiler would add about $12.50 combined.
- **OBSERVED (CI, run `48899091044`, push of `08f83f0`): confirmed.** `test`
  (788 passed), `deploy-api`, `deploy-worker` and `deploy-titiler` passed;
  `test-frontend` skipped. API and Titiler show 1 machine each with
  `suspend` / `true` / `0`; the worker shows 2. Titiler's digest is unchanged.
- **OBSERVED (suspend, 2026-12-11):** Fly suspended Titiler at 23:41:31Z and
  the API at 23:43:42Z, about 6 minutes after the deploy. Each resumed in
  about 0.5 s, with no boot or migration lines, so these were resumes and not
  cold starts.
- **OBSERVED (cold first load, 23:51:45Z, one run):** `featured` 2.53 +
  `imagery` 2.87 + tile 3.31 = **8.7 s**. **Verdict: confirmed, but at the top
  of the 4.5 to 9 s range and well above the 6 s estimate.** `featured` is
  inside its 1 to 3 s. Warm, straight after: 0.41 + 0.80 + 0.21 = 1.4 s.
  - The two resumes explain only about 1 s of it. `imagery` was about 2 s
    slower than warm, and only a 243 ms token mint is visible in the logs. A
    cold Neon is the likely rest, not confirmed.
  - Titiler had restarted at the deploy, so its file cache was empty. Later
    runs may be faster. Two more runs are due before this is settled.
  - Cold start (12 to 20 s) and the invoice are **not scored yet**.
  - *Later (2026-12-12): this run followed an 8-minute sleep. Longer sleeps
    hit SL-7 and hang instead, so 8.7 s does not describe them.*
- **PREDICTION (push of the SL-1 fix):** `test`, `deploy-api` and
  `deploy-worker` run and pass; `deploy-titiler` and `test-frontend` skip. The
  new step prints `live: <pushed SHA>` on attempt 1 or 2.
- **PREDICTION (SL-7 fix, first load after at least 60 minutes asleep):** all
  three requests of the cold-load script return 200 and total under 15 s. No
  request takes over 10 s. No `Rate limit check failed` line is logged.
  CI runs 791 tests (788 + 3 new). A hang past 15 s falsifies the fix.
- **OBSERVED (push of `3bef1cf`, run `48938346408`, deployed 2026-12-12
  05:52Z): CI confirmed for both fixes.** 791 passed; `deploy-api` and
  `deploy-worker` passed, the other two skipped. The new step printed
  `live: 3bef1cf…` on attempt 1. SL-1, SL-2 and SL-7 are now **deployed**.
  **SL-7's long-sleep prediction is not scored yet.** The pool was filled to
  10 connections at 05:53:18Z so that a later first load tests it. To score
  it, before opening the site: confirm in `fly logs` that the API has been
  asleep for at least 60 minutes, then run the cold-load script from
  `../../ops/2026-12-sleep-execute.md`.
- **OBSERVED (SL-7, first load after a long sleep, 2026-12-12 23:43:27Z):
  confirmed.** The API had slept 61 minutes without a break (22:42:17Z to
  23:43:29Z), on `3bef1cf`. `featured` 2.24 + `imagery` 3.18 + tile 3.31 =
  **8.7 s**, all 200, none over 10 s, no `Rate limit check failed` line. Warm,
  straight after: 1.9 s. No request showed the 5 s `tcp_user_timeout` stall,
  which fits `pool_recycle` replacing the old connections first.
  - Limit: these three requests don't go through the fail-closed limiter, so
    the SL-2 half still rests on its test and the local simulation.
  - This is also cold-load run 2 of 3, and it matches run 1 (8.7 s).
  - **Likely cause of about 2 s of it (inferred):** in `imagery`, the token
    mint started about 2 s after the request did. That matches one dead Redis
    connection timing out (`_REDIS_TIMEOUT = 2`) before the retry. Run 1 showed
    the same 2 s gap, so this, not Neon, probably explains it. Open, optional:
    drop old Redis connections on wake.
    *Later (2026-12-12): done, in the same commit as SL-6. A Redis client
    unused for 240 s is replaced instead of reused. Simulated with dropped
    packets: the first call after a sleep went from 2.0 s to 0.0 s.*
- **PREDICTION (Redis fix, first load after at least 60 minutes asleep):**
  `imagery` drops from about 3 s to **under 2 s**, and the total from 8.7 s to
  **about 6.5 s (5 to 8 s)**. `imagery` still near 3 s would falsify the Redis
  explanation. CI runs 794 tests.
- **OBSERVED (cold-load run 3 of 3, 2026-12-13 01:19Z, still on `3bef1cf`,
  after 60 minutes asleep):** 2.72 + 4.12 + 2.92 = **9.8 s**, all 200. Warm:
  1.4 s. The three runs are 8.7, 8.7 and 9.8 s, so the "before" average is
  **9.1 s**, at or just past the top of the original 4.5 to 9 s range.
  - *Correction, before the Redis fix is deployed:* the "2 s gap" evidence
    above is weaker than stated. It compared this computer's clock with Fly's,
    and they differ by about 2 s. On Fly's clock alone, run 2's gap is about
    1 s or less. The prediction above is unchanged and is now the real test.
- **OBSERVED (push of `e6f86fa`, run `49059994245`, deployed 2026-12-13
  03:10Z):** 794 tests passed, as predicted; `deploy-api` and `deploy-worker`
  passed, the boot step printed `live: e6f86fa…`, counts are still 1/1/2. The
  cold-load half of the prediction is not scored yet. Pools were filled at
  03:11Z so the next first load tests them.
- **OBSERVED (Redis fix, first load after 60 minutes asleep, 2026-12-13
  05:04Z, on `e6f86fa`): confirmed, on one run.** 2.23 + 1.81 + 3.23 =
  **7.3 s**, all 200; warm 1.8 s. `imagery` was 1.81 s against a prediction of
  under 2 s, and its "before" runs were 2.87, 3.18 and 4.12 s. The total is
  inside the 5 to 8 s range but above the 6.5 s estimate. Against the 9.1 s
  "before" average that is about 1.8 s saved, nearly all of it in `imagery`.
  - The other two requests did not change: `featured` about 2.2 s, tile about
    3.2 s. The tile request is also what wakes Titiler.

## Naive sweep reconcile (2026-12-12)

Sweep: `../2026-12-naive-sweep/SWEEP.md` (frozen, `0febb28`). Verdicts and
evidence: `../2026-12-reconcile/RECONCILE.md`. Local counts are from a
51-parcel development database, not production. Ids are the sweep's. PB-1 and
REC-1 were found while reconciling. FV and NEW ids are the backlog review's
(`../2026-12-backlog-review/BACKLOG-REVIEW.md`).

*Applied to this ledger on 2026-12-24, together with the reconcile's changes
to existing rows (its sections B and C). Those notes keep the reconcile's
date, 2026-12-12.*

| # | Status | Where it stands |
|---|---|---|
| PB-1 | **Resolved (`fix(dispatch): publish each job on its own bounded connection`, `d883ed5`, 2026-12-24).** **Deployed 2026-12-25.** Run `51721817222` (push of `aca8e44`) deployed it to the API and the worker. The worker then had no running machine from 04:09:40Z to 04:41:32Z, after run `51721931667` (`852ad57`) replaced it with a stopped one; see "Overlapping deploys". Running on both since 04:41:32Z. Not known to be exercised in production: this file records no search after a long API sleep on it. *Earlier deploy state: committed, not pushed, not deployed.* `dispatch_timeline_task` now opens a broker connection for the one publish and closes it, so no publisher socket is held across a suspend. That connection carries `db.py`'s 2 s timeouts and one retry. Simulated with frozen connections: 0.01 s where HEAD had not finished at 60 s. A Redis that accepts and never answers fails the dispatch in 4.0 s, plain and over TLS, and the request reads `failed`. The settings are on the publisher's connection only: the worker's `broker_transport_options` is still empty, and an idle local worker sent 1,104 commands in 606 s against 1,108 on HEAD, with no log line after `ready`. **Cost:** 17 Redis commands per dispatch, against 1 on a warm pool. **Rejected:** a global `socket_timeout` (it reaches the worker's consumer, and every dispatch after a sleep would wait 2 s first), and replacing an idle pooled connection by `_MAX_IDLE_S` (Celery's pool keeps no age and has no public reset). **Not tested against Upstash itself.** Inventory, timings and tests: `../2026-12-dispatch-after-sleep/REPORT.md`. *Original row follows.* **Open. FIX, batch 1.** | **The first job after a suspend can hang.** Celery's publisher in the API has no socket timeout (`celery_app.py`), so a connection that died during sleep blocks `.delay()`. Simulated: 0.2 s live, over 60 s dead, 2.06 s with a 2 s timeout. SL-7 and `e6f86fa` cover the other two Redis clients only. Not yet seen in production. |
| REC-1 | **Resolved in production, 2026-12-26.** **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). **The delete ran at 03:46:54Z under the owner's one-time authorization, on worker image `e6ebe59`: 6 rows expected, 6 deleted.** *Earlier status follows.* **Tool built (`764e349`, 2026-12-25). Not resolved: the rows are still stored and served. The delete is the owner's.** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. Data fix, batch 2.** | **Wrong property rows from before H5 are still served.** `add8102` fixed the matcher, but saving is `DO NOTHING` and nothing deletes. 116 of 673 local rows fail today's matcher, 59 of them on the featured Navy Yard address. Production count unknown. *Later (2026-12-25): `scripts/recheck_property_events.py` judges each parcel's stored rows with the task's own `match_records` call. Dry run by default; `--delete --expect N` refuses on any other count. With the final matcher the local count is **118 of 673**, not 116: `1300 U ST SE 4`, `1600 S BROADWAY` and `1500 S PEARL ST 100` joined, and `2901 Blake 160` left because the old matcher rejected it wrongly. **Production, read 2026-12-25 and judged with the new matcher: 6 of 429**, on two DC parcels. Five of the six are CA-1's undecided parcel. Production's Navy Yard parcel holds 1 wrong row of 69; the 59 above is local.* *Later (2026-12-26): dry run before: `TOTAL: 6 of 429`, on `8d9ee137` (5) and `dc493cc5` (1). `--delete --expect 6` printed `Deleted 6 row(s).` Dry run after: `0 of 423`. After the requeue, at 04:01Z: `0 of 542`. The owner chose to delete all six (CA-1). Record: `../2026-12-county-answers/WRITES.md`.* |
| NV-01 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved (`bfaaed2`, 2026-12-25).** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2.** | **A county is matched by name without its state.** Any "Adams" county gets Colorado's data source (`county_adapters.py:972-984`). No local occurrence. *Later (2026-12-25): the registry is keyed by county and state, and all four callers pass the state (the task, the backfill gate in `services/imagery.py`, `api/v1/events.py`, `scripts/requeue_empty_property.py`). A parcel with no state gets no adapter: CA-6. Production read the same day: all 35 supported-county parcels carry the right state.* *Later (2026-12-26): In the requeue all 35 parcels were handled by their own county's adapter.* |
| NV-02 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved: word half `e477f25`, direction half `9cf0b0a`, 2026-12-25.** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. Word half: FIX, batch 2. Direction half: decided by the owner, 2026-12-24; batch 2 investigates how to pick.** *Earlier status follows.* Open. FIX for one half, batch 2. | **The address matcher accepts a different street when one word of a longer name differs.** The other half, a missing direction, is deliberate and must stay: 98 correct local Denver permits depend on it, against 1 wrong row. *Later (2026-12-24), owner's decision on the direction half: **never keep both directions of one street.** Batch 2 investigates how to pick. This replaces "deliberate and must stay" above.* *Later (2026-12-25): every street-name word must be equal, and the 0.7 overlap score is gone. A parcel's records are judged together (`match_records`): with a per-county rule where one is known (Denver writes the N and E the Census leaves off), and otherwise one extra direction is kept and two are all withheld. Local result: `1600 BROADWAY` keeps 99 of 100 and both `1437 BANNOCK` parcels keep 33 of 33. What it does when it cannot decide is CA-1; what it still lets through is CA-2; the suffix deviation is CA-3.* *Later (2026-12-26): In the requeue of the 35 supported-county parcels (03:48Z to 03:59Z), `1600 PENNSYLVANIA AVE NW` returned 15 rows and matched 10 on each of its two parcels, `4321 12` returned 5 and matched 0 (CA-1), and `1535 fillmore str` returned 7 and matched 0 (CA-11). Afterwards 0 of 542 stored rows fail the matcher.* |
| NV-03 | **Resolved (`e260b7f`).** **Deployed 2026-12-26T04:30Z as `1c65be3`.** *Earlier status follows.* **Open. FIX, batch 3. Rule set by the owner, 2026-12-24.** | **Any parcel within 50 m is returned for a new address**, with its address, sales and permits (`parcels.py:66-135`). *Later (2026-12-24), owner's decision: **a nearby parcel is the same address only when the house numbers match. Where either side has no house number, only an equal normalized address is the same.*** *Later (2026-12-25): `find_nearby_parcel` reads every parcel in the radius and returns the nearest one that is the same address (`is_same_address`, `parcels.py`). The house number is the leading token of the street line: digits, with an optional `-digits` and one letter. "Equal normalized address" is equality after case and spacing are folded, and nothing more. First test on real PostGIS: `test_parcels_postgres.py`, five cases, required in CI. Known limit: a Utah grid name such as `11770 South, South Jordan` reads as house number 11770; two local rows have that shape and no production row does.* |
| NV-05 | **Resolved and applied. Deployed 2026-12-26 as `0718df2` (API built 09:30:30Z; both worker machines read it at 09:31Z). The requeue ran 2026-12-26, 18:28Z to 20:58Z: production went from 203 wrong topo cards on 67 parcels to 5 on 3 parcels, and those 5 are TA-1's.** *Earlier status follows.* **Resolved in code (`190fb6e`, `4bca9d1`, `1af8622`, 2026-12-26). Committed on branch `batch-5-6-imagery`, not merged, not pushed, not deployed. The stored wrong cards are still served, locally and in production, until the requeue runs. The requeue is the owner's.** *Earlier status follows.* **Open. FIX, batch 5, sharing one requeue with batch 6. Rule set by the owner, 2026-12-24.** *Earlier status follows.* Open. FIX, batch 5, alone. | **A topo sheet can be served that does not contain the address.** 79 of 324 local cards, on 22 of 51 parcels. `select_topo_items` never checks. The geometry audit excluded topo. The fix must filter and also pass the rejected sheets as `suppressed`, then requeue. *Later (2026-12-24), owner's decision: **a decade with no containing sheet loses its card.*** *Later (2026-12-26): built. A sheet is selected only if its `boundingBox` contains the parcel's point, and a run removes the stored card of a sheet it turned away. Replayed locally against that day's TNM answers: 68 of the 79 replaced, 7 removed, 4 kept on the three parcels whose answer is cut at the cap (TA-1). Ten local decades have no containing sheet. Production, read 2026-12-26T08:25Z, before the fix: 203 of 1,090 cards on 67 of 175 parcels. Section "Topo sheets and aerial mosaics".* *Later (2026-12-26, evening): 153 replaced, 45 removed, 5 kept at the cap. `../2026-12-topo-and-aerial/WRITES.md`.* |
| NV-06 | **Accepted by the owner, 2026-12-24: no limiter.** Row added that day; until then NV-06 was a note on SEC-6's row. | **The tile proxy and the imagery list have no rate limit, and no server code caches a tile** (`api/v1/imagery.py`: `proxy_imagery_tile`, `list_imagery`). The reconcile called it FIX, as its batch 11, and left the decision to the owner. Grounds: one suspended machine per app caps the compute cost, and nothing in production shows abuse. Revisit on Planetary Computer 429s or Titiler saturation in the logs. The reconcile's batch 11 is dropped. The assumption is a comment at the tile route. |
| NV-07 | **Deployed 2026-12-26 as `3a2ba2c`** (the API's `/api/v1/health` reads `3a2ba2c`, built 07:45:41Z, read by the owner from a browser; both worker machines read `GH_SHA=3a2ba2c` by `fly image show` at 07:52Z). **Both halves seen working in production by the owner, 07:50Z to 07:53Z:** every one of 69 listed snapshots on parcel `1a67b7ae` carries a `scene_key`, tiles are `immutable` with the right `scene` and `no-cache` without it or with a wrong one, and all 42 tile requests of the live page carry `?scene=` (section "Tiles match their scene"). *Earlier status, true until the deploy:* **Resolved (`efb7d96` for the API, `6da6ebd` for the page, 2026-12-26).** **Committed 2026-12-26 on branch `batch-4-tiles`: not merged, not pushed, not deployed. Production still has the fault.** *Earlier status follows.* **Open. FIX, batch 4.** | **Caches outlive a replaced scene.** The served id is stable, so tiles stay wrong for up to 24 h in browsers and 1 h in Redis. Must land before the NV-05 and R1 requeues. *Later (2026-12-26): the imagery list hands out a `scene_key` for each row, a hash of the files a tile is rendered from (`cog_url` and the mosaic tiles). The page sends it back as `?scene=` on every tile. The API's row cache, the Redis item key and the Titiler callback URL are keyed on it. **Titiler's item cache was a third server-side cache on the row id, which this row did not name**: it has no expiry, so a replaced Landsat scene rendered from the old item until the SAS token rotated, about 40 minutes. A tile is `immutable` only under an address that names the scene it shows. Any other address, with no `scene` or with a replaced one, gets the row's current scene with `no-cache`, which is what keeps an older page working. **Thumbnails do not have the fault:** they are Planetary Computer addresses that name the item. **Out of reach of any fix:** a tile a browser stored before the API deploy stays there for up to 24 h, and only a tab opened before the page deploy reads it. The requeues of batches 5 and 6 need the API on a commit that contains `efb7d96`; they do not need the page deploy. Found and not fixed: TM-1 to TM-7, section "Tiles match their scene". Report: `../2026-12-tiles-match-scene/REPORT.md`.* *Later (2026-12-26), the owner's calls: the hash key and "answered, not refused" stand. TM-1, TM-2 and TM-4 go to batch 8. TM-3 is accepted. TM-5 becomes a re-render step after the batch 5 and 6 requeue. TM-6 goes to batches 5 and 6 if their steps use that script. TM-7 goes to batch 7.* |
| NV-08 | **Deployed 2026-12-26 as `faf6851`** (the API's `/api/v1/health` reads it, built 21:59:03Z; both worker machines read `GH_SHA=faf6851` at 22:00Z). Not seen exercised in production: no occurrence existed to exercise it. *Earlier status follows.* **Resolved (`b8b149d`, `b09e8d0`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 7.** | **Searching an address can return a small backfill's id as the page's run.** If that backfill fails, a healthy page says "Timeline failed" and never loads its records. *Later (2026-12-26): a search and the page trigger answer with the parcel's newest finished full run whenever it has one, whatever was started on top of it: a scoped backfill, a full-scope backfill, or a requeue already in flight. Only a parcel with nothing finished is followed through a run in flight. `b8b149d` covered the scoped backfill, which is the case the finding names; `b09e8d0` covers the other two, which failed the same way. What a retry adds is not shown to the visit that started it: RT-1. Report: `../2026-12-run-truth/REPORT.md`.* |
| NV-09 | **Deployed 2026-12-26 as `faf6851`** (the API's `/api/v1/health` reads it, built 21:59:03Z; both worker machines read `GH_SHA=faf6851` at 22:00Z). Not seen exercised in production: no occurrence existed to exercise it. *Earlier status follows.* **Resolved (`772ca60`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 7.** | **Five failed sources and one skipped read as `partial`.** `aggregate_request_status` counts skipped tasks in the total. Y1 did not consider this case. *Later (2026-12-26): `aggregate_request_status` leaves skipped tasks out of the count, so a request whose every attempted source failed is `failed` and gets a fresh run at the next visit. Skipped is still not a failure, and one skipped beside five complete is still `complete`. Production holds no `partial` request of that shape (read 2026-12-26, about 21:15Z). A `failed` request is re-run at every visit with no limit: RT-3.* |
| NV-10 | **The page reads it: 2026-12-26, batch 8, committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **Deployed 2026-12-26 as `faf6851`** (the API's `/api/v1/health` reads it, built 21:59:03Z; both worker machines read `GH_SHA=faf6851` at 22:00Z). Not seen exercised in production: no occurrence existed to exercise it. *Earlier status follows.* **Resolved (`df43265`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 7.** | **The imagery list drops what it cannot sign and returns 200.** The omission is O1's decision. Telling nobody is not. *Later (2026-12-26): the list answers 503 with `Retry-After: 30` when the parcel has rows, at least one could not be signed and none is left to list. Otherwise it answers 200 with `withheld`, the number of rows left out. Landsat and topo rows need no signature at list time, so with the signer down they are still listed and the rest are counted. **The page does not read either yet (batch 8):** it ignores `withheld`, and after three retries it shows the 503 as "Could not load imagery" with the server's sentence. The same drop in the card renderer is RT-2.* *Later (2026-12-26, batch 8): reproduced at HEAD: given a list with `withheld: 3`, the page showed its rows and said nothing. The imagery hook now keeps the whole answer, and above 0 the page says "N images could not be loaded right now." (or "1 image") beside the rows it has, with a "Try again" control. It is a notice with no poll: zero automatic re-asks, one request per click. The list is still asked again at the moments it already was (a run ending, the run above ending). The 503 form is shown as the API's sentence from the first failed try and retried under NV-31's policy. Decision: the strip's empty state does not check `withheld`, because the API answers 503, not 200, when rows exist and none can be listed; if that contract changed, "none found" and the notice could show together.* |
| NV-11 | **Deployed 2026-12-26 as `faf6851`** (the API's `/api/v1/health` reads it, built 21:59:03Z; both worker machines read `GH_SHA=faf6851` at 22:00Z). Not seen exercised in production: no occurrence existed to exercise it. *Earlier status follows.* **Resolved (`0eba405`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 7.** | **An imagery source that fails while saving is never retried.** The rollback also discards the ledger rows that retries depend on. Y2 covered the search path only. No local occurrence since the ledger began. *Later (2026-12-26): the page trigger also reads task rows. An imagery source whose latest task for the parcel ended `failed` gets a scoped backfill after the cooldown, until three runs in a row have failed (NV-12). It covers a task the janitor failed as well. The ledger still holds no row for a failed save: RT-4. Production: no parcel's latest imagery task is `failed` (read 2026-12-26, about 21:15Z), so nothing needs a requeue.* |
| NV-12 | **Resolved and applied. Deployed 2026-12-26 as `faf6851` (built 21:59:03Z; both worker machines read it at 22:00Z). The requeue of the 14 ran 22:05Z to 22:10Z under the owner's one-time authorization: 14 queued, 14 complete, 0 failed. No parcel's whole-source topo row is `failed`.** *Earlier status follows.* **Resolved (`f293473`, `9f99126`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 7.** | **One failed topo search causes a topo run every cooldown, without end.** Success never overwrites the `*` row. No local occurrence. *Later (2026-12-26): **it now has occurrences in production.** 14 parcels' latest whole-source topo row is `failed` / `stac_5xx` although a later topo task completed; 8 of the 14 are from the requeue of this date. Two more hold a stale `absent` / `no_scenes` row (TA-7). Read after the last retry.* *Later (2026-12-26): both halves. A topo search that answers with sheets records `*` as `ok` (`f293473`). A `failed` group is retried until three runs in a row have failed (`ledger.FAILED_RETRY_LIMIT`, `9f99126`), and the census, property and missing-topo triggers stop at the same count, read from task rows. An exhausted group is shown as `exhausted` by `ledger_gaps.py` and is reached with `requeue_parcels.py --from-ledger --include-exhausted`. **Production, read at 21:33Z: still 14 parcels.** 12 have one failed `*` row in a row and 2 have two (`189ff067`, `742fc436`); all 14 have a topo-only task that completed later the same day and serve 4 to 8 topo cards. Nothing is at the limit, for any source. **The fix rewrites no stored row.** Each of the 14 is replaced by that parcel's next topo run on the new worker: a visit starts one after the cooldown, or the owner's requeue starts all 14 (report, "Steps"). **Until this is deployed the loop is live.** The two parcels with two failed rows are one failed search from the limit although both have completed since, because the completions wrote no `*` row: the requeue is what removes that.* *Later (2026-12-26, after the deploy): the first half is seen working: each of the 14 topo runs wrote `*` as `ok`. Every parcel's latest `*` row, read at 22:11:42Z: 14 `ok`, 7 `absent` / `no_scenes` (TA-7), 3 `indeterminate` (TA-1), 0 `failed`. The 14 parcels serve the same number of topo cards as before, 4 to 8. The retry limit has had nothing to stop. Record: `../2026-12-run-truth/WRITES.md`.* |
| NV-13 | **Resolved for the cap (`fix(admission): stop counting stranded requests against the cap`, `6aebcde`, 2026-12-24).** **Deployed 2026-12-25.** Run `51721817222` (push of `aca8e44`) deployed it to the API and the worker. The worker then had no running machine from 04:09:40Z to 04:41:32Z, after run `51721931667` (`852ad57`) replaced it with a stopped one; see "Overlapping deploys". Running on both since 04:41:32Z. *Earlier deploy state: committed, not pushed, not deployed.* `inflight_depth` leaves out requests untouched for over 45 minutes. It uses `admission.is_stale`, the predicate the stale takeover and the janitor now share, and compares in Python, so the tests exercise the real comparison. The wait and the gate still share the one count. **Accepted cost:** with the worker down, admission no longer stops at 30 for good. It admits up to 30 more every 45 minutes. Each is one row and one Redis message, and the alternative was refusing every new address until a worker boot, which under SL-9 never comes. The assumption is noted in `inflight_depth`. **Not changed:** the janitor still runs only at worker boot (DS-2, deferred), and a stranded request still holds its own parcel's slot (DS-1, open). `../2026-12-dispatch-after-sleep/REPORT.md`. *Original row follows.* **Open. FIX, batch 1.** | **Stranded requests count against the limit of 30 until a worker boots.** The janitor (O2) runs only then. |
| NV-14 | **Deployed 2026-12-26 as `faf6851`** (the API's `/api/v1/health` reads it, built 21:59:03Z; both worker machines read `GH_SHA=faf6851` at 22:00Z). *Earlier status follows.* **Resolved (`a42c2ca`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Deferred.** Trigger: NV-12's edit. | **Each trigger reads the whole fleet's ledger and filters in Python.** 4,107 rows read to keep 77, 51 ms locally. The docstring's reason is wrong: the window is already split by parcel. *Later (2026-12-26): the parcel filter is in the query. Local, 19,046 ledger rows: 52 ms for the fleet's 4,107 groups, 2.6 ms for one parcel's 88. NV-12's streak column then took the fleet read to 97 ms; only the report and the operator's requeue make that read.* |
| NV-15 | **Deferred.** Trigger: any `validation_failed` row in the production ledger. | **A throttled file check is recorded as a broken file, after up to 20 tries.** Retried later, so not permanent. |
| NV-17 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved (`84e6eef`, 2026-12-25).** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2.** | **`extract_search_terms` loses the street name** for lettered streets and names that look like suffixes: `500 E ST SW` becomes `500, ST`. *Later (2026-12-25): the four examples give `E`, `WEST`, `COURT` and `AVENUE`; `245 PARK AVE` still gives `PARK`. A one-letter or generic word makes a wide search, so these addresses are the likeliest to reach a cap: NEW-3.* *Later (2026-12-26): Not exercised by a production address in the requeue: none of the 35 is a lettered or suffix-named street.* |
| NV-20 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved (`f5df0ee`, and `67dfba9` for the chart, 2026-12-25).** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2.** | **Appreciation compares sales of different lots.** The local Navy Yard page shows -39% over 16 lots. *Later (2026-12-25): a change is stated only between two sales of one unit (DC: the SSL; NYC: block, lot and apartment). No such pair, or more than one such unit: none is stated. The chart joins points only when all are one unit; an API on the older build sends no unit, and that joins nothing either (`67dfba9`). DC holds one row per lot, so no DC address can show a change. See CA-4.* *Later (2026-12-26): Production's Navy Yard address now serves 129 sales of 129 units, with no price change stated (read from the public API at 04:01Z).* |
| NV-21 | **(a) resolved, code and stored rows, 2026-12-26.** **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). **The `UPDATE` ran at 04:01:00Z under the owner's one-time authorization, on worker image `e6ebe59`: 72 rows expected, 72 changed.** *Earlier status follows.* **(a) resolved in code (`60fdbcd`, 2026-12-25). Stored rows keep the fee until the owner's `UPDATE`.** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2, plus a production `UPDATE`.** | **DC permit fees are shown as "Valuation"** (`county_adapters.py`, `EventDetail.tsx:86-92`). *Later (2026-12-25): the adapter stores no valuation for a DC permit, and `EventDetail.tsx` shows none for a `dc_permits` row, so the page is right before the `UPDATE` as well as after. That guard can go once the `UPDATE` has run. Production held 77 rows with a fee on 2026-12-25, 77 of 77 DC permits; local 162. Part (b) is L12-dc, unchanged.* *Later (2026-12-26): count before, at 04:00:37Z: 72 of 72 DC permits with a fee. One transaction, to commit only on exactly 72: `rows 72`, `COMMITTED`. After: 0 of 72. Denver's 164 and San Jose's 2 real valuations were not touched. The `dc_permits` guard in `EventDetail.tsx` is no longer needed for production. Record: `../2026-12-county-answers/WRITES.md`.* |
| NV-22 | **Deployed 2026-12-26 as `faf6851`** (the API's `/api/v1/health` reads it, built 21:59:03Z; both worker machines read `GH_SHA=faf6851` at 22:00Z). Not seen exercised in production: no occurrence existed to exercise it. The charts' half is RT-5, batch 8. *Earlier status follows.* **Resolved (`299d5e5`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 9.** | **Connecticut's 2022 county renumbering is described as a tract boundary change**, and 2023 is left out of every trend. *Later (2026-12-26): runs are compared on state plus tract code where the parent changed by recode alone, which is Connecticut (`demographics.geography_key`). A different tract code still splits the series there. Each snapshot in the response carries `geography`, the value compared. **The charts still compare `tract_fips` and would still mark 2023:** RT-5, batch 8. Production holds no parcel in Connecticut.* |
| NV-23 | **Resolved on the landing page (`1c65be3`).** **API deployed 2026-12-26T04:30Z as `1c65be3`. The browser half ships through Cloudflare Pages from the same push; that was not checked.** **(b) is open on the explore page (SP-1, batch 8).** *Earlier status follows.* **Open. FIX, batch 3.** | **A geocoder outage can read as "check the spelling"**, and picking a suggestion sends the typed text instead. *Later (2026-12-25): (a) with coordinates autocomplete did not serve, the forward call's own error stands, so an outage is a 502. (b) `SearchBar` sends the suggestion's address. `SearchInput.tsx:55` has the same line and was outside this batch's scope.* |
| NV-24 | **Accepted.** | The server may try the geocoder for 62 s while the browser stops at 30 s. It fails visibly, and a second try finds the parcel that was created. |
| NV-26 | **Resolved, 2026-12-26, batch 8. Committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 8.** | **Clicking a thumbnail during a run loads records early and never refreshes them.** *Later (2026-12-26, batch 8): reproduced at HEAD, both traces. Opened from a link, the page asked for demographics and events before the trigger had answered. Opened from a search with the run in flight, one card click sent a `POST /parcels/{id}/timeline` and asked for both: react-router drops history state on a navigation that names none, so the premise the sweep could not check holds. Three changes in `ExplorePage.tsx`. The gate is "the run the page follows is delivered", decided once on the page and passed to `ParcelInfo` and `Timeline` as `recordsEnabled`; a refused trigger also opens it, since then there is no run to learn of and the page shows what is on file. The card click keeps history state. And when a run the page watched in flight is delivered, both record queries are invalidated. A query with no answer yet is not sent twice by that: the query client joins the request already in flight. Each change has a test that fails without it.* |
| NV-27 | **Resolved, 2026-12-26, batch 8. Committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 8, with NV-29.** | **Compare mode carries parcel A's pictures onto parcel B.** *Later (2026-12-26, second round), by the owner: UR-S3 and UR-S4 ("UI restyle investigation") ride with this fix and NV-29's only where the fixes already reach them. No extra scope for batch 8; what they do not reach waits for build 1.* *Later (2026-12-26, third round), by the owner: UR-S4 rides with NV-32 instead. Only UR-S3 is left under this note.* *Later (2026-12-26, batch 8): reproduced at HEAD by a test that mounts the page: enter compare on one parcel, pick two cards, leave, open another parcel, and the Compare control is still pressed. The parcel-change effect in `ExplorePage.tsx` now calls the store's `reset()`, which clears compare mode and both compare snapshots with the selection. With that call narrowed back to the selection, the test fails.* |
| NV-28 | **Resolved, 2026-12-26, batch 8. Committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 8.** | **"Refresh the page to try again" never tries again**, because the failed run id survives a refresh. *Later (2026-12-26, batch 8): the sweep had this as SUSPECTED. It reproduces at HEAD: a page loaded with a failed run's id in history state sent no `POST /parcels/{id}/timeline`, and the same after a run failed in front of the visitor and the page was loaded again. The page now drops a run that is already `failed` the first time it sees it and asks for one of its own. That is safe to read as "an old id" because neither the search nor the trigger ever answers with a failed run. A run that fails while the page watches is kept and shown, with the same sentence, which is now true. The page does not retry a failure on its own: one new run per page load, so a parcel that fails every time is not asked in a loop (RT-3 is the server's limit and is not built here).* |
| NV-29 | **Resolved, 2026-12-26, batch 8. Committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 8, with NV-27.** | **A cached page opens with nothing selected and asks for the run twice.** *Later (2026-12-26, second round), by the owner: UR-S3 and UR-S4 ride with this fix and NV-27's only where the fixes already reach them. UR-S10 (auto-select settles on the wrong card during a live run) rides with this fix if it already edits the auto-select guard; if UR-S10 needs its own design, it waits for build 1. No extra scope for batch 8.* *Later (2026-12-26, third round), by the owner: UR-S4 rides with NV-32 instead. UR-S3 and UR-S10 are left under this note.* *Later (2026-12-26, batch 8): reproduced at HEAD by three tests on a page opened again with its list cached: nothing selected, `?snap=` ignored, and two `POST /parcels/{id}/timeline` where one is due. The reset effect is now declared above every effect that selects or asks for the run, with a comment at the site saying why the order matters. Moved back below them, all three tests fail. The auto-select guard itself is not edited: the fix moves the reset and nothing else, so UR-S10 does not ride with it.* |
| NV-30 | **Deferred.** Trigger: a stranded run reported after NV-13. | **The page polls a stranded run for as long as the tab is open.** *Later (2026-12-24): NV-13's fix did not remove this. A stranded row still reads `queued` or `processing` until a worker boot. See DS-1 and DS-2.* |
| NV-31 | **Resolved, 2026-12-26, batch 8. Committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 8.** | **Failed or unsent requests are worded as "nothing found".** The banners are right, the text below them is not. *Later (2026-12-26): the UI restyle investigation found the panel sentence again (UR-S8). The owner's triage there is to reproduce it. This row's status is unchanged.* *Later (2026-12-26, second round), by the owner: UR-S8 is this row. There is no separate investigation: batch 8's regression test for the panel sentence is the reproduction. This replaces "to reproduce it" above.* *Later (2026-12-26, batch 8): all four sites reproduced at HEAD, ten failing tests. (1) A refused imagery list showed a skeleton through three retries, then "No historical imagery found", and the trigger was never sent, because the trigger waited for the list. (2) A trigger still in flight for a parcel with no rows showed "No historical imagery found"; so did a refused one, with no way to ask again. (3) A parcel GET that answered 500 was titled "Parcel not found", and a 404 was asked for twice. (4) The panel said "No census or property records found" before it had asked, while the property answer was still out, and on a run that failed. **What changed.** An empty state now needs an answer: the strip says "No historical imagery found" only when the list succeeded, the run is delivered and there are no rows; the panel says "No … records found" only when both of its requests succeeded; a count ("0 items") is not shown of a list that did not answer, which is the same shape at two more sites the sweep did not list (`ParcelInfo.tsx`, the strip header). A parcel error that is not a 404 is titled "Could not load this location". The trigger waits for the parcel and no longer for the list. A failure shows the API's sentence from the first failed try. **Retries (item 8 of the batch).** One policy in `api/client.ts`, used by the parcel GET, the imagery list and the trigger: two automatic tries, after the wait in `Retry-After` when the API names one and after 2 s and 4 s when it does not; then a "Try again" control and nothing more by itself. A 4xx is not asked again. A 429 is tried again automatically only if it names a wait, and the API's 429 names none, so it goes straight to the control. **Decisions.** The control appears when the automatic tries are spent, not before: a control shown earlier would let a click undercut `Retry-After`. With the trigger's 120 s that is four minutes of banner before the control; a reload is open to the visitor throughout. The panel's two requests keep the query client's single retry and get no control: a failure there says so in red, as before. Not touched: the status poll that never renders its own failure (NV-30, deferred).* |
| NV-32 | **Deferred.** Trigger: batch 8's edit of `Timeline.tsx`. | **Arrow keys are taken from the search box.** *Later (2026-12-26): found again by the UI restyle investigation (UR-S2). The owner's triage there: it rides with build 1 (UR-B1), the timeline axis, which also edits `Timeline.tsx`. Which of build 1 and batch 8 comes first is not stated; the trigger above is not withdrawn.* *Later (2026-12-26, second round), by the owner: batch 8 comes first, and build 1 never before it. So this row's trigger stands as written and carries UR-S2. This replaces "rides with build 1" and "not stated" above.* *Later (2026-12-26, third round), by the owner: **this fix may also cover UR-S4** (arrow keys still select in compare mode): a compare-mode early return in the same key handler, with its own test that fails when the check is removed. Limit: that one check in that one handler. If UR-S4 needs anything outside the handler, it goes back to waiting for build 1.* |
| NV-34 | **Open. FIX, batch 8.** | **On phones the home-value line has no scale of its own.** |
| NV-36 | **Resolved:** `d6657b0`, 2026-12-25. **Deployed 2026-12-25 and proven by run #162** (`51866804756`, push of `91058ad`). Its diff from `cb07704` was exactly `fly.toml` and `fly.worker.toml`. `test` ran (834 passed), then `deploy-api` (v108) and `deploy-worker` (v100) ran and passed; `deploy-titiler` and `test-frontend` were skipped. Before the fix the same push skipped `test` and both deploys. In effect since run #161 (`51866354998`, push of `cb07704`). The failed-test half has not been seen in a real run. *Earlier deploy state follows.* **Committed, not pushed.** `test` now runs when the `api` or `worker` filter matches, and the `backend` filter is gone, so the deploy jobs' own condition can no longer be true while `test` is skipped. No status function was added: a failed test still skips both deploys. **Not seen in a real run.** The proof is the comment-only commit to `fly.toml` and `fly.worker.toml` that ends the batch; the owner pushes it after the first push is green. `../2026-12-deploy-gaps/REPORT.md`. *Earlier status follows.* **Open. FIX, batch 10, with Z7.** | **A push that changes only `fly.toml` or `fly.worker.toml` does not deploy, and CI is green.** Happened on 2026-04-23, run `24850635284`. |
| NV-39 | **Accepted.** | `docker-compose.prod.yml` is invalid, so `make prod` stops at once. Production is on Fly. If it is ever repaired, it would publish the database and Redis ports. Prefer deleting it. |
| NV-40 | **Deferred.** Trigger: the census ingest (H1). **Do not run the script before then.** | **`backfill_census_housing.py` would overwrite good rows with values for the wrong tract**, and it reports failures as healed. *Later (2026-12-24): the `queued` rows it creates and never dispatches stop counting against the cap after 45 minutes (`6aebcde`, committed, not deployed). Still do not run it.* |
| NV-41 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved (`e67e6fd`, 2026-12-25).** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2, before any requeue.** | **`requeue_parcels.py --from-ledger` with only unknown ids selects every retryable parcel.** A local dry run selected 4. *Later (2026-12-25): ids that match no parcel select nothing, and the script says so. `--sources` with no source in it now refuses too; it used to mean every source.* *Later (2026-12-26): The batch 2 requeue used the script with 35 known ids: 35 queued, 0 skipped.* |
| NV-42 | **Accepted.** | `requeue_empty_property.py` selects the same empty parcels every time, as its docstring says, and takes visitors' queue slots. Use `requeue_parcels.py`. |
| NV-43 | **Deferred.** Trigger: the next Landsat revalidation. | **`revalidate_landsat.py` exits 0 when the queue is down, and counts a failed Landsat run as done.** |
| NV-44 | **Deferred, less one part.** The trigger fired on 2026-12-25: the 50 m lookup has a real PostGIS test (`test_parcels_postgres.py`, `e260b7f`). Foreign keys, CHK and every other spatial query are still on the SQLite copy. *Earlier status follows.* **Deferred.** Trigger: NV-03's fix, which needs a real PostGIS test. | **Foreign keys, locks and spatial queries are tested on a hand-written SQLite copy.** Includes CHK. |
| FV-1 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved (`db3410c`, 2026-12-25).** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2.** | **The NYC sales query misses streets with a direction or an ordinal.** `350 W 42ND ST` finds 0 sales today and 271 with the corrected pattern. The cap of 200 must rise too. *Later (2026-12-25): the pattern is `'{number} %{street}%'` and the cap is 1000. Read from the public feed: `350 %42%` returns 243 priced rows in one dataset and 31 in the other; the old pattern returned 0 in both. The San Jose relative is CA-5, still unchecked.* *Later (2026-12-26): In the requeue `300 N END AVE` gained its first 2 sales. The other four numbered Manhattan parcels hold no sale.* |
| FV-2 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved (`908f3e4`, 2026-12-25).** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2.** | **San Jose's `PY` (Parkway) is unknown to `SUFFIX_MAP`.** One local parcel: 4 rows returned, 0 matched, `complete`. *Later (2026-12-25): one read of San Jose's active permits (17,120 rows): `WY` 1398, `CL` 360, `BL` 263, `PY` 66, `LP` 62, `EX` 53, `TR` 36, `SQ` 20, `HY` 4, `CI` 0. The map now knows all but `CI`, which San Jose does not use.* *Later (2026-12-26): Not exercised in production: both San Jose parcels are on `SANTA CLARA ST`, and both of their runs had failed queries (CA-12).* |
| FV-3 | **Deployed 2026-12-26** (`e6ebe59`, built 03:34:48Z; the API's `/api/v1/health` and both worker machines read `e6ebe59` at 03:46Z). *Earlier status follows.* **Resolved with G6 (`06d337c`, 2026-12-25).** **Committed 2026-12-25, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 2. Same query as G6.** | **The DC sales query keeps 20 unordered rows.** `1300 %4%` matches 324, 245 with a price. Filter on price and raise the cap above that. *Later (2026-12-25): zero prices are filtered upstream, the answer is ordered by `LAST_SALE_DATE DESC`, and the cap is 1000 (the layer allows 2000). Read from the layer: `1300 %4%` is 324 rows, 245 priced, none priced and undated.* *Later (2026-12-26): In the requeue the Navy Yard parcel `dc493cc5` went from 16 stored sales to 129, the number read from the layer, and `2827 27TH ST NW` gained its 1.* |
| FV-5 | **Accepted.** | The seed script accepts only addresses the Census geocoder knows. Choose those. |
| FV-6 | **Resolved in production, 2026-12-26.** Deployed as `faf6851`. **The `UPDATE` ran at 22:01:30Z under the owner's one-time authorization: 2 rows expected, 2 changed, committed.** The public featured list read at 22:01:36Z shows "Population more than doubled since 2010" and "Census data from 2010", and no "2000" in a `key_stat`. Record: `../2026-12-run-truth/WRITES.md`. *Earlier status follows.* **Resolved in the repo (`0e53907`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** **Production still shows the old `key_stat`, "Population grew thousands of percent since 2000", until the owner's `UPDATE` runs (2 rows, with T6's; `../2026-12-run-truth/REPORT.md`).** *Earlier status follows.* **Open. FIX, batch 9.** | **Three sentences claim census data back to 2000:** `seed_featured.py:55`, `:59`, `README.md:28`. *Later (2026-12-26): the seed says "Population more than doubled since 2010" and "Census data from 2010", and the README says the second. The parcel's census runs 2010 to 2023 in production, 6,962 to 14,568. The old `.sql` tool is deleted (NORM-40). The same file and the README still carry claims nothing checks: RT-6, RT-7.* |
| NEW-1 | **Accepted.** Batch 3 fixes the geocode half. | A non-JSON 200 becomes a raw 500 (`geocode.py:87`, `api/v1/imagery.py:803`). |
| NEW-2 | **Accepted.** | A search refused with 403 is recorded `failed` and retried later. Promote it if production shows any that persist. |
| NEW-3 | **Deferred.** Trigger: a row-cap warning after batch 2. | A capped county answer is only logged, and the task still says `complete`. *Later (2026-12-25): still deferred; batch 2 did not widen. The caps that are only logged, after batch 2: Denver permits 100 per layer, Adams 100, DC permits 50 per layer, NYC permits 100, San Jose 100 per resource with no order, DC sales 1000, NYC sales 1000. The warning to watch for after the batch 2 requeue is `query hit its row cap` in the worker's log (ArcGIS, Socrata and CKAN each log it).* *Later (2026-12-26): **the trigger could not be read.** `fly logs` returned only the last 100 lines, from 03:57:47Z, and the requeue's property tasks ran before that. By the counts on the task rows: `2 BROADWAY` returned exactly 100 rows, which is the NYC permits cap, and `500 W 33RD ST` returned 106 with 100 matched. So at least one answer was probably capped. Still deferred; the owner decides whether this counts as the trigger. Also seen: NYC matched 100 rows at `2 BROADWAY` and 64 are stored, because several permits share one `job__`, which is the record id.* |
| NEW-4 | **Deferred.** Trigger: `rows_matched` above the stored count. | A property row with no id is dropped silently (`timeline.py:1452`). |
| Queue order | **Set by the owner, 2026-12-24.** *Later (2026-12-26): batch 4 is committed on branch `batch-4-tiles` (`efb7d96`, `6da6ebd`), not merged, not pushed.* *Later, same day: batch 4 is deployed as `3a2ba2c`, so batches 5 and 6 are no longer waiting on it. It hands work on, by the owner's calls: batch 8 takes TM-1, TM-2 and TM-4; batch 7 takes TM-7; the batch 5 and 6 requeue is followed by a re-render of the featured previews (TM-5), and takes TM-6 if its steps use `remove_uncovered_snapshots.py`.* *Later (2026-12-25): batch 10 is committed, not pushed (`d6657b0`, `de8dab8`, `1de7041`).* *Later, same day: batch 10 is deployed, runs #161 and #162.* | **From here: DS-1, 10, 2, 3, 4, 5 and 6 with one shared requeue, 7 with 9, 8, then SL-9.** The numbers are the reconcile's batches (`../2026-12-reconcile/RECONCILE.md`, the merged fix queue). That file is frozen and still shows the old order. Batch 1 is done (`d883ed5`, `6aebcde`). Batch 11 is dropped (NV-06). **Batch 10 also adds a concurrency group to `deploy.yml`.** *Fact, not part of the decision: `deploy.yml` has had a workflow-level group, `deploy-production`, since OD-1 (`6b99e55`). What batch 10 adds beyond it is not decided here.* *Later (2026-12-25 UTC), by the owner: **batch 10 no longer adds a concurrency group, because OD-1 did. What is left of batch 10 is Z7 and NV-36.*** Rows above that say "alone" or name a batch keep the reconcile's wording unless a decision of this date changed them. *Later (2026-12-25): batch 2 is committed, not pushed: `e67e6fd`, `bfaaed2`, `e477f25`, `9cf0b0a`, `84e6eef`, `db3410c`, `908f3e4`, `06d337c`, `f5df0ee`, `60fdbcd`, `764e349`, `67dfba9`. The requeue, the REC-1 delete and the DC `UPDATE` are the owner's, after the deploy.* *Later (2026-12-26), by the owner: **UR-S7 (a real 0% owner-occupied is treated as missing) is appended to the queue.** No batch number was given. Its place against SL-9, which is to be built last, is not stated. The row is in "UI restyle investigation". The restyle's two builds (UR-B1, UR-B2) are not in this queue.* *Later (2026-12-26): batch 2 is deployed (`e6ebe59`) and its three production writes have run: the REC-1 delete (6), the full-scope requeue of 35 parcels (30 complete, 5 partial, 0 failed), the DC `UPDATE` (72). Record: `../2026-12-county-answers/WRITES.md`. **Owner's calls of 2026-12-25: CA-2, CA-4, CA-5 and CA-7 go to batch 3.** CA-2 as a fix for NYC and DC, CA-4 as a count first, CA-5 and CA-7 as one read each.* *Later (2026-12-26, second round), by the owner: **UR-S7 joins batch 9, so "7 with 9" above includes UR-S7.** This replaces the first 2026-12-26 note, which left its place unstated. **The UI restyle's build 1 (UR-B1) comes after batch 8, never before it, and does not jump SL-9:** if SL-9 is ready to build, SL-9 goes first; if SL-9 is waiting on the requeues, build 1 may fill the wait. Build 1 runs on a branch. **Batch 8 gains no scope:** UR-S2 is NV-32, already riding with it; UR-S3, UR-S4 and UR-S10 ride only where NV-27's and NV-29's fixes already reach them. Build 2 (UR-B2) is still not scheduled.* *Later (2026-12-25), queue batch 3: NV-03, AA4 and NV-23 are deployed (`1c65be3`, 2026-12-26T04:30Z, by a push that was not the owner's go: SP-8). N4 with L8, CA-11, CA-2 and CA-7 are deployed too (`e9efd6d`, 04:55Z, a second push). CA-5 is committed, not pushed (`b29055a`). The owner requeues `742fc436` only. **Owner's calls of 2026-12-25: a new batch, "stored addresses", comes straight after batch 3 and before batch 4.** It holds SP-2 (the 43 typed-text parcels and the 31 with no house number), SP-3 (fragments geocoded to another place) and the address of SP-4's parcel. **SP-1 joins batch 8.** This is the one addition to batch 8 since the second round said it gains no scope.* *Later (2026-12-25): "stored addresses" is built, committed 2026-12-25 on branch `stored-addresses`, not merged, not pushed, not deployed (`a8e96bb`, `851adaa`, `5241e7d`). Its three production writes are the owner's and have not run. Section "Stored addresses".* *Later (2026-12-26): "stored addresses" is merged and deployed as `c78a5d6`, and its writes ran under the owner's authorization: 35 addresses repaired, 8 parcels requeued, 31 parcels deleted (`../2026-12-stored-addresses/WRITES.md`).* *Later, same day, by the owner: SA-13, the topo tasks that timed out upstream on four requeued parcels, joins batch 5, which requeues topo for every parcel. SA-12's 30 rows were deleted and its parcel requeued. SA-11 is accepted as it stands.* *Later (2026-12-26): batches 5 and 6 are built together on branch `batch-5-6-imagery`, committed, not merged, not pushed: `190fb6e`, `4bca9d1`, `3800376`, `ade7431`, `6936caf`, `b146851`, `3060886`, `1af8622`. The shared requeue and the re-render of the featured cards are the owner's. Section "Topo sheets and aerial mosaics".* *Later (2026-12-26, evening): batches 5 and 6 are deployed (`0718df2`) and their requeue has run. Batch 7 gains two items by the owner's call: paging the TNM search (TA-1) and asking again in the CKAN and Socrata clients (TA-4). TA-7 is new and has no batch.* *Later (2026-12-26): batches 7 and 9 are built together on branch `batch-7a-run-truth`, committed, not merged, not pushed: `b8b149d`, `772ca60`, `df43265`, `e369056`, `a42c2ca`, `f293473`, `9f99126`, `0eba405`, `92b13ba`, `299d5e5`, `eab2b5f`, `0e53907`, `b09e8d0`. **Three items the rows above place in batch 7 or 9 were not in the brief and are not built: TA-1, TA-4 and UR-S7.** TA-7 is not built either. The brief gives the first two and TA-7 to "the next backend batch"; UR-S7 has a frontend half. One production `UPDATE` (2 rows) and an optional topo requeue (14 parcels) are the owner's, after the deploy. Section "Runs report the truth".* *Later (2026-12-26, after the deploy): **batches 7 and 9 are merged and deployed as `faf6851`** (built 21:59:03Z), and their two production writes ran under the owner's one-time authorization: the featured `UPDATE` (2 rows) and the topo requeue of NV-12's 14 parcels (14 complete, 0 failed). Record: `../2026-12-run-truth/WRITES.md`. **Owner's calls of 2026-12-26 on what the batch found:** RT-1 and RT-5 go to batch 8, and RT-1 gets the second id. RT-3 goes to the next backend batch: a failed full run gets the same limit a failed source has. RT-6 goes there too, as a question: why no parcel holds a census row before 2009. RT-8 rides with it. RT-2 and RT-4 are accepted. RT-7 waits for the owner. **The next backend batch therefore holds TA-1, TA-4, TA-7, RT-3, RT-6 and RT-8.** Its place in the order above was not stated.* |

## UI restyle investigation (2026-12-25)

Report: `../2026-12-ui-restyle/INVESTIGATION.md` (frozen, `eb41759`), with its
SQL in `queries/`. It came from a report-only session that was told not to
touch this file, so until now its findings and the owner's decisions on them
were in no living record. The date in the heading is the report's. **The
decisions and the triage below are the owner's, recorded 2026-12-26 UTC.**

**Nothing here is built, fixed or deployed.** This batch changed this file
only, so no decision below has a code comment yet; the builds place them.
Local counts are from the 51-parcel development database, not production. The
report's line numbers are valid at `bfaaed2`. Each one copied here was read
again at `e6ebe59`, and none had moved.

Ids are new. UR-Q is an open question from the report's section 9, UR-B a
scope decision, UR-S a surprise from its section 8. Letters (a) to (g) are the
candidates in its section 7.

**Second round, 2026-12-26 UTC.** The owner decided what the first recording
left open. Each change is a note marked "second round" in its row: UR-Q2,
UR-B1, UR-B2, UR-B3, UR-S2, UR-S3, UR-S4, UR-S7, UR-S8 and UR-S10 here, and
outside this section Queue order, NV-27, NV-29, NV-31, NV-32, L12, SL-9 and
the UR-S8 entry under "To investigate". The owner also confirmed as recorded:
the H1 correction with its heading and Summary count (UR-S12), UR-S13, UR-S6
with its "To investigate" entry, the pointers on NV-31 and NV-32, and the
2026-12-26 dates. Still record-only: nothing is built.

**Third round, 2026-12-26 UTC.** One decision by the owner: UR-S4 rides with
NV-32 in batch 8. Notes marked "third round" are in UR-S4, NV-32, NV-27 and
NV-29. The Queue order note of the second round stands as written, by the
owner; for UR-S4 it still states the second-round rule, and UR-S4's row is the
current one.

**The ten open questions.**

| # | Status | Where it stands |
|---|---|---|
| UR-Q1 | **Closed by the owner.** | **Where the mockup's data came from: it was invented.** Production does not serve quarterly Sentinel-2 cards. The O6 row ("Ops audit") already records the fleet at 12 or fewer Sentinel-2 cards per parcel after the 2026-08-25 sweeps, so nothing needs re-measuring there. See UR-S14. |
| UR-Q2 | **Decided by the owner.** | **Property events come off the thumbnail strip by default and get their own lane on the new axis.** Clicking a mark opens the existing event detail (`EventDetail.tsx`). The strip's event toggles stay. Why: a permit has no image, and event tiles are the longest part of the longest strip, 99 of 168 items on local `31318d57`. Built in UR-B1. *Later (2026-12-26, second round), by the owner: **the strip's event toggles all start off. The axis lane shows sales and permits whatever the toggles say.** Until this note the first of those was marked here as this session's reading; it is the owner's.* |
| UR-Q3 | **Decided by the owner.** | **Owner-occupied uses each parcel's first ACS year as its baseline, and the card states that year.** Locally the first year is 2009 on 22 parcels, 2012 on 24, 2015 on 2, and 2 have none. Why: decennial tenure is a backend and backfill change, not a restyle. *(This session's link: that change is the fetch work H1's decennial half waits on, under "Deferred, not accepted".)* |
| UR-Q4 | **Decided by the owner.** | **No number or line crosses the 2020 tract seam.** Stat cards reuse the backend's single-tract rule (`_comparable_span`, `demographics.py:222-246`). Why: rows either side of the seam describe different areas. Stapleton reads 11,430 people in 2018 and 6,848 in 2020, which is a smaller polygon and not a decline. 22 of 49 local parcels have the seam, and for them a baseline starts in 2020 or 2021. |
| UR-Q5 | **Decided by the owner. Not built.** | **The demographics endpoint returns structured change fields beside the prose strings. The frontend does no arithmetic.** Why: the seam logic stays in one place. Part of UR-B2. The prose rule has two open defects a structured field would copy: "declined 0%" (L12, queue batch 9) and UR-S7. |
| UR-Q6 | **Decided by the owner.** | **No "See coverage" link.** The banner keeps listing the supported counties inline, as `UnsupportedCountyBanner.tsx` does today. Why: no coverage page or route exists. |
| UR-Q7 | **Decided by the owner.** | **Zero property records stays silent**, as `DemographicsPanel.test.tsx:43-64` pins it today. Why: records are matched by address, so "no records" would claim more than was checked. |
| UR-Q8 | **Decided by the owner.** | **Nothing in the current panel is removed. Stat cards go on top of it.** Why: the mockup has no place for the per-source status and failure rows. The report's B4 lists what else it has no place for. |
| UR-Q9 | **Decided by the owner.** | **Mobile is unchanged. The axis is desktop-only.** Why: a full axis is 2.5 px per year at 390 px. |
| UR-Q10 | **Decided by the owner.** | **A topo tick sits at its publication year and is drawn differently from acquisition dates. The label stays "USGS Topo". The stretch before 1984 is compressed, so that 1984 onward gets most of the width.** Why: a publication year is not an acquisition date, and "Historic" would suggest imagery. The axis is therefore not linear across 1984. |

**Scope.**

| # | Status | Where it stands |
|---|---|---|
| UR-B1 | **Decided by the owner. Not started. After batch 8, on a branch.** | **Build 1 is the timeline axis:** candidate (a), one lane per source, and candidate (c), a pointer that snaps to the nearest capture, plus the event lane of UR-Q2. Selection commits on click only; hover shows a label. **It starts by adding tests for the timeline behaviours it touches.** The timeline has no tests today (report C3). It carries UR-S2, UR-S3 and UR-S4, and UR-Q9 and UR-Q10 bind it. Its place against the queue ("Queue order") is not stated. *Later (2026-12-26, second round), by the owner: **build 1 comes after batch 8, never before it**, because batch 8 edits the same files (`Timeline.tsx`, `ExplorePage.tsx`, `queries.ts`). **It does not jump SL-9.** If SL-9 is ready to build, SL-9 goes first; if SL-9 is waiting on the requeues, build 1 may fill the wait. **Build 1 runs on a branch.** This replaces "not stated" above. It also no longer carries UR-S2, UR-S3 and UR-S4 as a group: they move to batch 8. Build 1 takes what batch 8's fixes do not reach of UR-S3 and UR-S4, and UR-S10 if that needs its own design. Its event lane shows sales and permits whatever the strip's toggles say (UR-Q2).* |
| UR-B2 | **Decided by the owner. Not scheduled.** | **Build 2 is the stat cards, candidate (e), with the endpoint fields of UR-Q5.** UR-Q3, UR-Q4 and UR-Q8 bind it. **The single availability banner, candidate (f), waits for it.** Until then the two banners and their two sources stay as they are (report B3). *Later (2026-12-26, second round), by the owner: **the rest of candidate (g) goes with build 2:** the collapsible Details block for the coordinates, tract and parcel id rows. **A readable tract label rides with it.** The report's example is "Tract 41.07, Denver County"; the county is already in `GET /parcels/{id}` and is dropped by the hook (`queries.ts:39-57`). The county parcel number stays dropped (UR-B3).* |
| UR-B3 | **Dropped by the owner.** | **Four things are not built:** the draggable bracket (b); Sentinel-2 stacking (d), whose premise was false (UR-Q1); the county parcel number in (g), which is not data anywhere (report B5, and see UR-S13); and the "See coverage" link (UR-Q6). **Not covered by any decision here:** the rest of (g), a collapsible Details block for the coordinates, tract and parcel id rows. Under UR-Q8 those rows stay as they are. *Later (2026-12-26, second round), by the owner: that rest of (g) is now decided. It goes with build 2 (UR-B2), with a readable tract label. The four dropped things stay dropped.* |

**The fourteen surprises.** The numbers are the report's. The triage is the
owner's. Where this session adds a view or a link to an older row, it is
marked as the session's.

| # | Status | Where it stands |
|---|---|---|
| UR-S1 | **Recorded, no action.** | **Two fixture-looking parcels are in the local database:** `11111111-2222-3333-4444-555555555555` and `22222222-3333-4444-5555-666666666666`, created 2026-08-28, with null county and tract and 71 and 66 imagery cards. They are in every local count in the report. Local only. |
| UR-S2 | **Rides with batch 8, as NV-32 (owner, second round).** *Earlier status follows.* Rides with build 1 (UR-B1). Not queued separately. | **Arrow keys are captured for the whole page** (`Timeline.tsx:199-223`): the listener is on `document` and never checks the event target. **This is NV-32.** The report read it from code; the reconcile had reproduced it on 2026-12-12. NV-32's row points here. *Later (2026-12-26, second round), by the owner: it moves to batch 8, which lands before build 1. It is NV-32 and keeps NV-32's existing trigger, batch 8's edit of `Timeline.tsx`.* |
| UR-S3 | **Not reached by batch 8 (2026-12-26). Open for build 1.** **Rides with batch 8 only where NV-27's and NV-29's fixes already reach it. The rest stays open for build 1 (owner, second round).** *Earlier status follows.* Rides with build 1 (UR-B1). Not queued separately. | **Leaving compare mode leaves nothing selected.** Entering clears the selection (`store.ts:32`), nothing restores it, and auto-select runs once per parcel (`ExplorePage.tsx:107-110`). `?snap=` stays in the URL. Read from code, not reproduced. *(This session's link: NV-29, batch 8, is about the same one-shot guard.)* *Later (2026-12-26, second round), by the owner: it moves to batch 8, which lands first, and rides only where NV-27's and NV-29's fixes already reach it. Anything they do not reach stays open for build 1 (UR-B1). **No extra scope for batch 8.** (This session's reading of the sites: NV-27's fix is in `store.ts:29-53` and the reset effect, and NV-29's is beside the auto-select guard, so both are near this one.)* *Later (2026-12-26, batch 8): NV-27's fix clears compare state on a parcel change and NV-29's moves the reset effect. Neither touches what happens on leaving compare mode within one parcel, so this row is as it was: `setCompareMode(false)` still leaves nothing selected.* |
| UR-S4 | **Rides with NV-32 in batch 8: one check in the one key handler. If it needs more, it waits for build 1 (owner, third round).** *Earlier status follows.* Rides with batch 8 only where NV-27's and NV-29's fixes already reach it. The rest stays open for build 1 (owner, second round). *Earlier status follows.* Rides with build 1 (UR-B1). Not queued separately. | **Arrow keys still select in compare mode** (`Timeline.tsx:199-218` has no compare check). The selection and `?snap=` change, and no visible map shows either. Read from code, not reproduced. *Later (2026-12-26, second round), by the owner: it moves to batch 8, which lands first, and rides only where NV-27's and NV-29's fixes already reach it. Anything they do not reach stays open for build 1 (UR-B1). **No extra scope for batch 8.*** *Later (2026-12-26, third round), by the owner: **it rides with NV-32 in batch 8.** The site is the key handler in `Timeline.tsx` (`:199-218`), which is NV-32's site and not one NV-27's or NV-29's fix reaches; the sweep puts those in `ExplorePage.tsx`, `store.ts` and `CompareView.tsx`. The fix is a compare-mode early return in that handler, **with its own test that fails when the check is removed.** **Limit: that one check in that one handler.** If it turns out to need anything outside the handler, this row goes back to waiting for build 1 (UR-B1) and says so. This decision replaces a reading that stood here marked as this session's; the owner confirmed it.* |
| UR-S5 | **Recorded, no action.** | **Classes that match nothing.** `scrollbar-thin scrollbar-thumb-navy-700 scrollbar-track-transparent` (`Timeline.tsx:493`, `DemographicsPanel.tsx:143`): no scrollbar plugin is installed (`tailwind.config.js:46`), so the thin scrollbar they ask for is not applied. `bg-navy-850` (`Timeline.tsx:737`) is not a token; an inline style covers it (`:739`). |
| UR-S6 | **To investigate.** | **The imagery list sends signed blob URLs the frontend never reads.** `cog_url` and `additional_cog_urls` carry SAS tokens to the browser, and the frontend uses only the array's length. Every list call signs them (`api/v1/imagery.py:218-237`, through `sign_pc_url`). **The question: does each list call make upstream signing requests, or only reuse cached tokens?** Not traced. Listed under "To investigate". |
| UR-S7 | **Open. FIX, batch 9 (owner, second round).** *Earlier status follows.* Open. FIX, appended to the queue by the owner. | **A real 0% owner-occupied is treated as missing.** Both sites test truthiness: `demographics.py:296` and `NeighborhoodSnapshot.tsx:15`. Local Hudson Yards 2021 is 0 of 487. Not fixed. No batch number was given; see "Queue order". *(This session's note, not a decision: the backend site is in `compute_subtitles`, the function batch 9 edits for "declined 0%" at `demographics.py:271` and `:286`, and UR-B2's owner-occupied card would read the same value.)* *Later (2026-12-26, second round), by the owner: **it joins batch 9, both halves as one concern:** the truthiness test in `compute_subtitles` (`demographics.py:296`) and the one in `NeighborhoodSnapshot.tsx:15`. **When it is built, grep for the same shape on the other count and dollar fields before closing it.** This replaces "No batch number was given" above.* *Later (2026-12-26): not built in queue batch 7 with 9 (branch `batch-7a-run-truth`). The owner's call makes it one concern in two files, and that batch touched no frontend file. Still open. *(This session's note, not a decision: batch 8 is the next batch that edits the page.)** |
| UR-S8 | **Closed into NV-31: fixed in batch 8, whose regression test is the reproduction (owner, second round).** *Earlier status follows.* To investigate: reproduce it. | **"No census or property records found for this address." may render when nothing was asked** (`DemographicsPanel.tsx:119-121`): both requests still disabled and no task status known. The report read it from code. Listed under "To investigate". **This session's view, beside the owner's triage:** this is the panel half of NV-31 (the sweep's site 4, `DemographicsPanel.tsx:58-126`), which the reconcile confirmed on 2026-12-12 and queued as a FIX in batch 8. So the defect already has a row and a slot. The reconcile says "confirmed" for NV-31 and "reproduced" only for NV-26 to NV-29 and NV-32, so a reproduction is still new information. Batch 8's regression test would supply it without a separate investigation. NV-31's row points here. *Later (2026-12-26, second round), by the owner: agreed. It is NV-31, fixed in batch 8, and that batch's regression test is the reproduction. Its "To investigate" entry is closed with a pointer to NV-31. Not fixed yet: NV-31 is still open.* *Later (2026-12-26, batch 8): reproduced and fixed with NV-31. Three tests in `ExplorePage.test.tsx` ("the census and property panel") are the reproduction: the sentence showed before the panel had asked, while the property answer was out, and on a failed run. Committed on the branch, not deployed.* |
| UR-S9 | **Recorded, no action.** | **The unsupported-county banner with no county reads "…not yet available for this County."** (`UnsupportedCountyBanner.tsx:28-32`). |
| UR-S10 | **Not built in batch 8 (2026-12-26): the condition did not hold. Waits for build 1.** **Rides with batch 8 on one condition; otherwise waits for build 1 (owner, second round).** *Earlier status follows.* Recorded, no action. | **Auto-select can settle on the wrong card during a live run.** It fires on the first non-empty batch (`ExplorePage.tsx:105-118`), so if Landsat lands before NAIP the latest Landsat card stays selected. Read from code, not reproduced. **This session's view, beside the owner's triage:** every first search of a new address is a live run, so this is the first page a new visitor sees, and NV-29's fix in batch 8 edits the same guard. This session would let it ride with batch 8 instead of taking no action. How often Landsat lands first is not measured. *Later (2026-12-26, second round), by the owner: the "no action" triage is withdrawn and the view above stands. **It rides with batch 8 on one condition: NV-29's fix already edits that guard. If it needs its own design, it stays recorded and waits for build 1 (UR-B1).*** *Later (2026-12-26, batch 8): NV-29's fix moves the reset effect above the selecting effects and does not edit the auto-select guard. Fixing this needs a rule for when the page may replace a selection the visitor did not make, and when it must stop, which is a design of its own. By the owner's condition it stays recorded for build 1 (UR-B1).* |
| UR-S11 | **Recorded, no action.** | **Two comments date from the quarterly era:** `api/v1/imagery.py:214` ("80+ URLs (e.g. Rodanthe with full Sentinel-2 stack)") and `:664` ("one session warms ~80 snapshots"). Local parcels hold 64 to 73 cards, and Rodanthe 64. The second comment is the stated ground for the 120 per minute warmup limit (SEC-3); 73 is still inside it. |
| UR-S12 | **Record corrected, 2026-12-26.** | **H1 disagreed with itself.** Its row read as fully resolved while `HousingChart.test.tsx:63` expects the decennial half to fail. The H1 row now says which half is open and points at the deferral ("Deferred, not accepted", "H1's decennial half"). The Summary's High count and the section heading said the same false thing and are corrected with it. |
| UR-S13 | **Checked against queue batch 2, 2026-12-26: explained. No new defect.** | **The local Navy Yard parcel's events span 38 DC lots** (`queries/10_county_parcel_numbers.sql`). The report asked whether that is a district-sized address or a loose match. It is both. Local `800643ba` (`1300 4TH ST SE`) holds 128 rows on 38 lots. Batch 2's matcher rejects 60 of them, all permits, on 8 lots: those are REC-1's rows, and the local delete has not run. It keeps 68 (52 permits, 16 sales), every one at `1300 4TH ST SE` with or without a unit, on 30 lots; 6 of the 68 carry no lot number. No lot is on both sides. So once REC-1's delete runs the address still spans 30 lots, and that is one building's units, not a matching fault (CA-9: 16 sales, 16 lots). It is also why no single county parcel number can be shown for it (UR-B3). Read-only, local database, matcher at `e6ebe59`. Production's Navy Yard parcel holds 69 rows with 1 failing (REC-1); its lots were not counted. |
| UR-S14 | **Recorded, no action.** | **The mockup's data does not match what the code produces.** It shows 96 captures and cards three months apart; the code yields at most 3 cards a year, and local parcels top out at 73. Explained by UR-Q1: the data was invented. |

## County property answers: queue batch 2 (2026-12-25)

NV-41, NV-01, NV-02, NV-17, FV-1, FV-2, FV-3 with G6, NV-20, NV-21 (a), then
REC-1. Report: `../2026-12-county-answers/REPORT.md`. Twelve commits,
`e67e6fd` to `67dfba9`. **Committed 2026-12-25, not pushed, not deployed.**
Their rows are where they were, in "Naive sweep reconcile" above and G6 in
"Geometry defect family". Nothing was written to production. **Still the
owner's, after the deploy, in this order: the REC-1 delete, the full-scope
requeue, the DC `UPDATE`.** Until they run, production serves what it served
before.

*Later (2026-12-26): **deployed as `e6ebe59`, and the three writes have run**,
under the owner's one-time authorization for this task, each behind its dry
run. Record: `../2026-12-county-answers/WRITES.md`. The paragraph above was
true when written.*

| Write | When (UTC) | Worker image | Expected | Actual |
|---|---|---|---|---|
| REC-1 delete | 2026-12-26T03:46:54Z | `e6ebe59` | 6 of 429 | 6 deleted; 0 of 423 fail afterwards |
| Full-scope requeue | 03:48:02Z to 03:50:57Z queued, drained 03:58:39Z | `e6ebe59`, `--require-sha e6ebe59` | 35 parcels | 35 queued, 0 skipped, exit code 0. 30 complete, 5 partial, 0 failed (CA-12) |
| DC `UPDATE` | 2026-12-26T04:01:00Z | `e6ebe59` | 72 rows | 72 changed, committed; 0 left |

The rows here are what the batch found and did not fix, or decided.

| # | Status | Where it stands |
|---|---|---|
| CA-1 | **Owner's call, 2026-12-25: accepted as built, and all six rows deleted.** The delete ran 2026-12-26T03:46:54Z (REC-1). *Earlier status follows.* **New. Behaviour as built; the owner decides whether it stands.** | **When the direction rule cannot decide, it keeps none of the directed records.** That happens when the parcel address has no direction, the county has no `implied_directions`, and the records carry two or more different ones. The task logs `Property records withheld: direction undecided` and still says `complete`; the count is on the task row as rows returned against rows matched. **Local: 0 of 21 parcels with rows. Production: 1 of 21**, read 2026-12-25: `8d9ee137`, stored address `4321 12`, in DC, with 3 rows for `4321 12TH PL NE` and 2 for `4321 12TH ST SE`. REC-1's delete would remove all 5, and one of the two streets may be the right one. `--parcel` lets the delete be run without that parcel. *Later (2026-12-26): in the requeue `4321 12` returned 5 rows and matched 0, and it now holds no property row. The task says `complete`.* |
| CA-2 | **Resolved (`257f908`).** **Deployed 2026-12-26T04:55Z as `e9efd6d`.** **Accepted with it: an assumption per county, below.** *Earlier status follows.* **Owner's call, 2026-12-25: to batch 3, as a fix for NYC and DC.** Open until then. *Earlier status follows.* **New, open. Not fixed.** | **Outside Denver, one extra direction still passes.** `245 PARK AVE` keeps `245 PARK AVENUE SOUTH`, which in Manhattan is another street. The rule drops a direction only when a second one contradicts it, or when the county's convention is known. No local or production row has this shape today. A fix is a per-county statement that the Census never drops a direction there, with a Census read to back it, as Denver's has. *Later (2026-12-26): `implied_directions` has three states. `None` is "not known". The empty set states that the Census leaves no direction off, so no extra direction is kept. New York County and DC state it. The Census reads, 2026-12-26T04:30:40Z: `245 Park Ave S, New York, NY` gave `245 PARK AVE S, NEW YORK, NY, 10003`; `4321 12th Pl NE, Washington, DC` gave `4321 12TH PL NE, WASHINGTON, DC, 20017`. **Assumption, also a comment on each adapter: one read per county, plus stored Census answers (`500 W 33RD ST`, `300 N END AVE`; NW, SE and SW in DC). If the Census drops a direction there, that parcel's records are all rejected, and the task shows rows returned and none matched.** Every caller that passed the empty set to mean "not known" now passes `None` (the recheck script, five test adapters). One production row fails the new rule: SP-4.* |
| CA-3 | **Owner's call, 2026-12-25: stands as built.** *Earlier status follows.* **Decided in the batch. Deviation from the prompt, stated in the report.** | **The suffix is not left wholly out of the comparison.** Two known street types that differ still reject (`100 MAIN ST` against `100 MAIN AVE`; Denver has both 16th St and E 16th Ave). A missing type on either side passes. An unknown word after the name rejects, so a street type missing from `SUFFIX_MAP` fails closed, as FV-2 did: the sign is rows returned and none matched. A parcel stored with no street type keeps every type: production's `524 Whittier` would keep `WHITTIER ST NW` and `WHITTIER PL NW` together. *Later (2026-12-26): one production case, CA-11.* |
| CA-4 | **Counted, 2026-12-26: at most 1 of 6 New York parcels. Open, not fixed.** *Earlier status follows.* **Owner's call, 2026-12-25: to batch 3, as a count first.** Open until then. *Earlier status follows.* **New, open. Not fixed.** | **Two NYC sales in one building on one day are stored as one.** The record id is block, lot and date, and a co-op's apartments share a lot, so the second sale conflicts with the first and is dropped. Found while giving sales a unit for NV-20. A fix puts the apartment in the id, and that changes the id of every stored NYC sale, so it needs its own data step. No count taken. *Later (2026-12-26), production read at 04:37Z: 6 New York County parcels. One holds sales: `d9b1aab9` (`300 N END AVE`), 2 rows, lots 4201 and 4203, both dated 2026-09-10. No two stored sales share block, lot and date, and none can: that triple is the record id. A dropped sale leaves no row, so the database cannot count them. What it bounds: the other five parcels hold no sale at all, so no sale matched there and none was dropped. Only `d9b1aab9` can have lost one. Its last run matched 27 rows and holds 17 (15 permits, 2 sales); how the 10 split between shared permit jobs and shared sale ids needs a read of NYC's two sales datasets for that address. Its two stored sales are condo lots, and a condo unit has its own lot.* |
| CA-5 | **Resolved (`b29055a`).** **Committed 2026-12-25, not pushed, so not deployed.** *Earlier status follows.* **Read on 2026-12-26, and it settled nothing. Open, not checked.** *Earlier status follows.* **Owner's call, 2026-12-25: to batch 3, as one read.** Open until then. *Earlier status follows.* **Open. Not checked.** | **San Jose may miss numbered streets.** The search is full text with the ordinal ending removed, so `S 5TH ST` is sent as `5`, which may not match `5TH`. The backlog review named it under FV-1. It needs one read of San Jose's feed, and the prompt allowed San Jose one read, which FV-2 used. *Later (2026-12-26): the one read was `datastore_search` on the active-permits resource with `q=5th & !5` and `plain=false`, at 04:30:47Z. It returned `total: 0`. The response does not echo `plain`, so it cannot be told whether the portal ran it as written (no row has `5th` without `5`) or as plain text (no row has both words). Neither reading says whether `200 5` finds `200 S 5TH ST`. This session chose a read that needed the portal to honour `plain=false`; a plain `q=5TH` would have shown the feed's spelling. No fix was built. The next read should be exactly that: `q=5TH`, `limit=5`, `fields=gx_location`.* *Later (2026-12-26), with the owner's leave for one more read: `q=5TH`, `limit=5`, `fields=gx_location` on the active-permits resource at 04:56:29Z returned `total: 71`, and its five rows are all spelled `5TH ST` (`444 S 5TH ST`, `106 N 5TH ST`). **The feed keeps the ordinal ending.** CKAN's `q` is PostgreSQL full text, which matches whole words: on the local PostgreSQL, `444 S 5TH ST` is found by `444 5TH` and not by `444 5`, under both the `english` and the `simple` configuration. So the search as it was found a numbered street only when the word `5` stood elsewhere in the row. **The read shows the spelling; the miss itself is shown by that mechanism, not by a San Jose read.** Fix: `SantaClaraAdapter.fetch_permits` puts the ending back on a numeric name (`with_ordinal`: 1ST, 2ND, 3RD, 11TH, 21ST). Test: `test_san_jose_searches_a_numbered_street_as_the_feed_spells_it`, which fails with the bare name restored. Same shape elsewhere: none; the other five searches are substring `LIKE` patterns, where the bare number is enough. **No production parcel in San Jose is on a numbered street, so nothing needs a requeue.** ASSUMPTION, in a comment at the site: the portal's full text does not match `5` to `5TH`. If San Jose ever answers `444 5` with 5TH rows, the ending is harmless.* |
| CA-6 | **Owner's call, 2026-12-25: stands as built.** *Earlier status follows.* **Accepted, with the mechanism.** | **A parcel with no state gets no adapter** (NV-01), so its property task reads "not yet available" where it used to guess. Rationale: the name alone cannot say which Adams County it is, and a wrong county's records are worse than none. Assumption: every parcel in a supported county has a state. Production, 2026-12-25: 35 of 35. The docstring of `get_adapter_for_county` says it. |
| CA-7 | **Checked, 2026-12-26: the statement holds (`dfd3073`, deployed 2026-12-26T04:55Z as `e9efd6d`; a comment and a test, no behaviour).** Accepted, with the mechanism. *Earlier status follows.* **Owner's call, 2026-12-25: to batch 3, as one read** (the unsampled W). The rule stays in effect until then. *Earlier status follows.* **Accepted, with the mechanism.** | **Denver's direction rule rests on four Census answers.** N and E are left off (`1600 N Broadway`, `1500 N Pearl St`, `1437 N Bannock St`, `8340 E Northfield Blvd`), and S is kept (`1600 S Broadway`, `1500 S Pearl St`). W was not sampled. If the Census drops an S or a W, that parcel's permits are all rejected, and the task shows rows returned and none matched. Production's Denver rows on parcels without a direction carry N, E or nothing; none carries S or W. The assumption is a comment at `DenverAdapter.implied_directions`. *Later (2026-12-26): the Census answered `1900 W 32nd Ave, Denver, CO` with `1900 W 32ND AVE, DENVER, CO, 80211` at 04:30:41Z. W is kept. The rule is unchanged; the adapter's comment records the read.* |
| CA-8 | **Owner's call, 2026-12-25: stands as built.** *Earlier status follows.* **New. Mechanism, not a defect of this batch.** | **The property task's item count is every stored row for the parcel, not what this run matched** (`count_property_events`). So the REC-1 delete leaves "N items" too high until the parcel's next full-scope run. That is why the delete comes before the requeue. *Later (2026-12-26): the order it gives was followed: delete, requeue, `UPDATE`. After the requeue every property task's item count equals the parcel's stored rows.* |
| CA-9 | **Owner's call, 2026-12-25: stands as built.** *Earlier status follows.* **Decided in the batch.** | **Several units sold twice state no change.** NV-20 allows a change for exactly one resold unit, because any other number has no single answer. A median across units was the alternative and was not built. Local Navy Yard: 16 sales, 16 lots, no line and no percentage. |
| CA-10 | **Note.** | **Another session committed during this batch** (`eb41759`, `910ed8e`), against "one session writes the repo at a time". No file overlapped. Every commit here staged its paths by name. `scripts/seed_featured.py` fails `ruff format --check`; it is outside `make lint` and was not touched. |
| CA-11 | **Resolved (`72f3509`), deployed, and `742fc436` is requeued.** Requeued 2026-12-26T06:59Z under the owner's authorization, after the repair gave the parcel its Census address: 7 rows returned, 5 matched, 5 stored, where it held none (`../2026-12-stored-addresses/WRITES.md`). *Earlier status follows.* **Resolved (`72f3509`).** **Deployed 2026-12-26T04:55Z as `e9efd6d`.** **`742fc436` still needs its requeue, which is the owner's; as of 2026-12-26T04:58Z its last run was 03:48Z.** *Earlier status follows.* **New, open. Not fixed. Found by the requeue, 2026-12-26.** | **A street type the map does not know rejects every record, on a real parcel.** `742fc436`, stored as `1535 fillmore str`, returned 7 Denver rows and matched 0. `STR` is not in `SUFFIX_MAP`, and an unknown word after the name fails closed (CA-3). Locally the same records match `1535 fillmore st`. Not a regression: the parcel held no row before. The task says `complete` with 7 returned and 0 matched, which is the sign CA-3 names. A fix is either a map entry or a rule for unknown last words on a typed address; not decided. *Later (2026-12-25): `STR` is a map entry for `ST`. The other option, a rule for unknown last words on a typed address, was not built: it would reopen CA-3. No other local parcel ends in a street type the map does not know. Production's other typed-text parcels in adapter counties end in a known type or in none (SP-2).* |
| CA-12 | **The topo half is closed: the retry is deployed (`0718df2`) and every parcel's latest topo task is complete (2026-12-26). The San Jose half is as it was; the clients' ask-once is TA-4, batch 7.** *Earlier status follows.* **The topo half has its cause and a fix (`3060886`, 2026-12-26, on branch `batch-5-6-imagery`, not deployed): see SA-13. The San Jose half is as it was.** *Earlier status follows.* **One of the four failed San Jose queries read, 2026-12-26: HTTP 503. Open. Nothing retried.** *Earlier status follows.* **New, open. Upstream failures during the requeue, 2026-12-26. Nothing retried: a retry is a fourth write.** | **Five of the 35 requests ended `partial`.** Four `usgs_topo` tasks failed with `504 Gateway Timeout` from `tnmaccess.nationalmap.gov`: `09f35468` (New York), `e4146d5f` (1079 Mercy St), `9c128ab5` and `189ff067` (200 E Santa Clara St). Three San Jose property tasks are `partial` with failed queries: `9c128ab5` 2 of 3, `189ff067` 1 of 3, `2e30825d` (Cupertino) 1 of 3. The cause of the San Jose failures was not read: the worker's log buffer no longer held those minutes. No stored row was lost; the rows these tasks would have re-read are still served. These pages now show a failed or partial task until the next run. `requeue_parcels.py --from-ledger` selects failed years; whether it selects these was not checked. *Later (2026-12-26): the task rows hold counts and one sentence, not a cause: `9c128ab5` 3 run, 2 failed, 03:57:08Z to 03:57:11Z; `189ff067` 3 run, 1 failed, 03:57:16Z to 03:57:22Z; `2e30825d` 3 run, 1 failed, 03:58:09Z to 03:58:15Z. Each finished in under 6 s against a 30 s timeout, so none was a timeout. The worker's log buffer began at 03:58:10Z and still held the last one: `CKAN returned 503 for data.sanjoseca.gov/761b7ae8-…`, the active-permits resource, 0.4 s into the Cupertino task. The other three lines were gone. The same resource answered this session's read at 04:30Z. **Mechanism: `query_ckan_datastore` does not retry, so one 503 is one failed query** (`ckan.py:73-83`); the Census client retries a 5xx three times. No stored row was lost.* *Later (2026-12-26): `09f35468` has no topo task dated 2026-12-26 in production now. The other three named here and SA-13's four are the seven failed rows read at 08:10Z. Why the eighth is gone was not chased. The Socrata client asks once too (`socrata.py`): TA-4.* *Later (2026-12-26, evening): Deployed 2026-12-26 as `0718df2` (API built 09:30:30Z; both worker machines read it at 09:31Z). The topo half is closed: every parcel's latest topo task is complete. The San Jose half is as it was, and the client's ask-once is TA-4, batch 7.* |

## Search finds the right place: queue batch 3 (2026-12-25)

NV-03, AA4, NV-23, N4 with L8, then batch 2's leftovers CA-11, CA-2, CA-7 and
CA-5. Report: `../2026-12-search-right-place/REPORT.md`. Eight commits:
`e260b7f` to `dfd3073`, and `b29055a`. **Seven are deployed: the API and both worker machines are on `e9efd6d`,
read with `fly image show` at 2026-12-26T05:03Z. They went out in two pushes,
04:27Z and 04:52Z (SP-8). CA-5's `b29055a` is committed 2026-12-25, not
pushed, not deployed.** The table below says which is which. Their rows are
where they were: L8 and M5 in the second audit's table, N4 in "Source
inventory", AA4 and NORM-6 in their batches, NV-03, NV-23 and NV-44 in "Naive
sweep reconcile", the CA rows in queue batch 2 above. Nothing was written to
production. Production was read, read-only, on 2026-12-26 between 04:35Z and
04:50Z, for CA-4, CA-12, SP-2 and SP-4. **Still the owner's: the requeue of `742fc436` and the
recheck dry run. Both can run now, on `e9efd6d`.** *Later (2026-12-25), by the
owner: `7096731a` is not requeued and its row is not deleted (SP-4). SP-1 goes
to batch 8. SP-2 and SP-3 become a new batch, "stored addresses", straight
after this one. CA-5 got its second read and is fixed (`b29055a`, not
pushed).* *Later (2026-12-25): that batch is built on a branch and not
merged. Section "Stored addresses" below.* *Later (2026-12-26): both of
the owner's items above ran in that batch's writes. `742fc436` was requeued
at 06:59Z and holds 5 rows. The recheck dry run ran at 06:58Z and lists 30
rows on one New York parcel (SA-12).*

| Fix | Commit | Finding | State, 2026-12-26T05:03Z |
|---|---|---|---|
| A nearby parcel is yours only if it is your address | `e260b7f` | NV-03 | Deployed, 04:30Z |
| Only a result with a house number can become a parcel | `db5a6ed` | AA4 | Deployed, 04:30Z |
| An outage reads as an outage, a pick sends its address | `1c65be3` | NV-23 | Deployed, 04:30Z (API) |
| A failed lookup is not "no matches" | `a2f1609` | N4, L8, M5's autocomplete half, NEW-1 | Deployed, 04:55Z |
| STR is a street type | `72f3509` | CA-11 | Deployed, 04:55Z |
| New York and DC keep no direction the parcel lacks | `257f908` | CA-2 | Deployed, 04:55Z |
| Denver's W is sampled | `dfd3073` | CA-7, no behaviour change | Deployed, 04:55Z |
| San Jose searches a numbered street as the feed spells it | `b29055a` | CA-5 | Not pushed |

The rows here are what the batch found and did not fix.

| # | Status | Where it stands |
|---|---|---|
| SP-1 | **Open. FIX, batch 8 (owner, 2026-12-25).** *Later (2026-12-25): one case of its first fault is covered on the server, committed 2026-12-25 on branch `stored-addresses`, not merged, not pushed, not deployed (`a8e96bb`): where the typed text names no city, state or ZIP, `POST /geocode` asks the Census for the address it served with the pick's coordinates. Typed text that does name a place is still sent as typed, and `SearchInput.tsx` is untouched.* *Later (2026-12-26): that commit is deployed as `c78a5d6`.* *Earlier status follows.* **New, open. Not fixed: outside this batch's frontend scope, set by the owner.** | **The explore page's search box has both faults the landing page lost.** `SearchInput.tsx:55` still sends the typed text when a suggestion is picked and the text begins with a number (NV-23 b). It does not read the hook's `error`, so a failed autocomplete is still an empty dropdown there (N4). It does get the 300 ms debounce, the rejecting client and the house-only suggestions, because those live in the hook, the client and the API. A fix is the same two changes `SearchBar.tsx` took in `1c65be3` and `a2f1609`. |
| SP-2 | **Mostly closed in production, 2026-12-26, by writes the owner authorized (`../2026-12-stored-addresses/WRITES.md`). 14 parcels still hold no Census address; 80 did.** **Deployed 2026-12-26 as `c78a5d6`** (API and both worker machines, read 06:40Z). **Repair, 06:58Z: 35 addresses written**, 29 typed-text parcels and all 6 Photon-named, which the owner included. **Delete, 07:03Z: the 31 parcels with no house number and their 14,345 rows**, the owner's decision. Each ran its dry run first and matched it. Production holds 175 parcels, none without a house number. **What is left: 13 typed-text parcels the repair left alone, and `8d9ee137` (SA-11).** Of the 13: the three chips (SA-2), two whose Census point is too far (`fd5ffa34`, `75c90cec`), one answered with another house number (`dc5c75c8`), and seven with no match (`1f0c42aa`, `02d958d9`, `a66fd724`, `39402008`, `1074e64b`, `d67f87d8`, `d68ef5f5`). `a3628fd4`, `2e30825d` and `09f35468`, named below as asked of county feeds for nothing, are among the deleted. **Owner's calls, 2026-12-26: SP-3's six and the three chip parcels are not deleted.** *Earlier status follows.* **Open: no existing row has changed. The two tools are built, committed 2026-12-25 on branch `stored-addresses`, not merged, not pushed, not deployed.** `scripts/repair_stored_addresses.py` (`851adaa`) for the 43 typed-text parcels and, on request, the 6 Photon-named; `scripts/delete_non_property_parcels.py` (`5241e7d`) for the 31 with no house number. **Each run is the owner's, dry run first; neither script is on the worker until the merge and the deploy.** Steps, the reference map and the groups by id: `../2026-12-stored-addresses/REPORT.md`. Re-read 2026-12-26T05:29Z with the repair script's own rule: 43, 6 and 31, as counted before. *Earlier status follows.* **Open. Goes to the new batch "stored addresses", straight after batch 3 (owner, 2026-12-25), with SP-3.** *Earlier status follows.* **New, open. Counted, not changed. The owner's decision.** | **80 of production's 206 parcels do not hold a Census address** (read 2026-12-26T04:36Z, classified by the shape of `normalized_address`). **31 have no house number**: towns, streets, a forest, an airport terminal. All are Photon display names, created 2026-06-16 to 2026-10-06, and none holds a property row. Three are in adapter counties and are asked of county feeds on every run: `a3628fd4` Reflecting Pool, `2e30825d` Cupertino, `09f35468` New York. **43 hold text a visitor typed, or a chip sent, as `normalized_address`**: 3 full chip addresses from before 2026-06-16 and 40 fragments from 2026-08-11 to 2026-08-21, such as `4321 12`, `1535 fillmore str` and `3602 decatur`. 11 of the 43 are in adapter counties. **6 hold a Photon display name with a house number.** The path that stored the 43: the reverse fallback passed the request's own text as the address to store, from `62fd34d` (2026-06-16) until `b606d18` (2026-08-22) made it the served name. No row of that kind has been created since. AA4's fix stops new rows of the first kind. Nothing here changes an existing row. The 31 are listed in the report, and the report's read-only listing command printed the same 31 on the deployed worker on 2026-12-26 at about 04:48Z. The other 49 are not written down: this repository is public and most are addresses visitors typed. The report gives the read-only command that lists them. *Later (2026-12-26), counted for that batch at the owner's request, from a read-only read of all 206 parcels with their stored rows and latest property task at 04:58Z. "Supported" means the county has an adapter. **Of the 43 typed-text parcels, 11 are in a supported county:** Denver 6, DC 3, Santa Clara 1, New York 1. **4 of the 11 match no property record today:** `7397388e` and `2758a216` (the feeds returned 0 rows), `742fc436` (7 returned, 0 matched: CA-11, fixed and waiting on the push), `8d9ee137` (5 returned, 0 matched: the five rows CA-1 deleted). Each holds 0 stored rows and its last run, 2026-12-26T03:48Z, matched 0. The other 7 hold 1 to 34 rows. The 32 typed-text parcels elsewhere are in 29 counties with no adapter, so nothing is asked for them. Not asked for, counted in the same read: **of the 6 Photon-named parcels with a house number, 2 are in a supported county and both match nothing** (`7376e923` in Denver, 0 returned; `ebe38b44` in Adams, skipped, because Thornton is outside the adapter's cover). **Of the 31 with no house number, 3 are in a supported county and all 3 match nothing**, as said above.* |
| SP-3 | **Resolved for new searches (`a8e96bb`).** **Deployed 2026-12-26 as `c78a5d6`** (API and both worker machines, read 06:40Z). **The six existing parcels stay: the owner's call, 2026-12-26 (SA-5).** *Earlier status, true until the deploy:* **Resolved for new searches (`a8e96bb`), committed 2026-12-25 on branch `stored-addresses`, not merged, not pushed, not deployed. Until the deploy, production still geocodes a bare street.** `POST /geocode` refuses an address that names no city, state or ZIP with a 422 that says what it needs; both search boxes post to that route. A picked suggestion is not refused (SP-1's note). Its edges are SA-6 and SA-7. **The six existing parcels are unchanged and cannot be repaired from what is stored (SA-5).** *Earlier status follows.* **Open. Goes to the new batch "stored addresses", straight after batch 3 (owner, 2026-12-25), with SP-2.** *Earlier status follows.* **New, open. Not fixed.** | **A typed fragment with no city is geocoded to another place, and stored.** The Census matches an incomplete address somewhere, and `geocoder.py:254` takes the first match. Six production parcels look like this, each typed as a number and a street with no city: `97e763be` is stored in Hurricane, UT; `8170fba4` in Moline, IL; `af35715a` in Cedar Rapids, IA; `dba7f0bd` in Omaha, NE; `4146ec5f` in Tryon, NC; `7def5141` in Westfield, MA. Four of the six were followed 11 to 17 seconds later by a second search that made a second parcel: `4321 12` in DC was created 15 seconds after `4321 12th Pl ne` went to Omaha, where the Census read `ne` as Nebraska. NV-23 (b) closes it for a picked suggestion on the landing page. A plain submit and the "Search for" row still send the typed text, by design, so this path is open. Judged by eye from the address pairs; the intent of each search is not recorded. *Later (2026-12-26), counted for that batch: **0 of the 6 are in a supported county as stored.** They sit in Washington UT, Rock Island IL, Linn IA, Douglas NE, Polk NC and Hampden MA, so no property record is asked for any of them. Two have a twin among SP-2's 11: `dba7f0bd` (Omaha) was followed by `8d9ee137` in DC, and `af35715a` (Cedar Rapids) by `2e34406d` in Denver.* |
| SP-4 | **Resolved in production, 2026-12-26.** The repair gave `7096731a` its Census address, with the quadrant, at 06:58Z; the Census's point is 62 m from the stored one, so it is on the owner's over-50 m list. The recheck dry run at 06:58Z no longer lists its row (DC: 0 of 203), so the warning below about `--delete` is spent. Requeued at 06:59Z: 1 row returned, 1 matched, 1 stored (`../2026-12-stored-addresses/WRITES.md`). Its request is partial for a topo timeout (SA-13). *Earlier status follows.* **Open: the parcel's address is unchanged. `7096731a` is one of the 43 the repair script asks about (`851adaa`, committed 2026-12-25 on branch `stored-addresses`, not merged, not pushed, not deployed).** The owner's dry run says whether the Census's answer for it is taken; no lookup was made for it here. If it is taken, the parcel is on the repair's requeue list. **The instruction below stands until then.** *Earlier status follows.* **Decided by the owner, 2026-12-25: the row is not deleted, and `7096731a` is not requeued.** The row is probably right; what is wrong is the parcel's stored address, which goes to "stored addresses" with SP-2. **Until then the recheck dry run lists this one row once CA-2 is deployed, and `--delete` would remove it: do not pass `--delete` for it.** *Earlier status follows.* **New, open. A consequence of CA-2. The owner's decision.** | **One production row fails CA-2's rule, on a parcel whose address has no quadrant.** `7096731a` is stored as `524 Whittier`, text a visitor typed. Its one row is a DC sale at `524 WHITTIER ST NW WASHINGTON DC 20012-2746`. The quadrant is an extra direction, and DC now keeps none. Checked on 2026-12-26 by reading the stored record addresses of every production parcel that does not hold a Census address (65 rows on 7 parcels) and judging them with `257f908`'s matcher: this is the only row that newly fails. Production parcels that do hold a Census address were not read; the recheck dry run after the deploy covers them. The row is probably the right house. Either delete it, as CA-1 did for `4321 12`, or give the parcel its Census address and keep it. |
| SP-5 | **New, open. Not fixed. Low.** | **The `address` column still stores whatever text the request carried.** Nine production parcels created since 2026-08-22 hold a fragment there (`3246 clay st` on `7376e923`) beside a proper `normalized_address`. The matcher and the county gate read `normalized_address`, so nothing is matched on it. NV-23 (b) stops it for a picked suggestion on the landing page. `POST /geocode` stores `body.address` on both paths. |
| SP-6 | **Recorded. Not checked: it needs a Photon read, and this batch had none.** | **With streets and towns hidden, the dropdown is often empty until Photon returns a house.** Photon is asked for 6 results of any kind and AA4 keeps the ones with a house number. Photon documents a `layer` parameter that restricts results to houses; whether the public instance honours it was not read. |
| SP-7 | **Note.** | **Another session committed during this batch** (`c981160`, docs only), as in CA-10. No file overlapped; every commit here staged its paths by name. The three frontend files this batch was allowed to touch had no changes that were not its own. **One commit was rewritten before any hash was recorded:** the full suite showed that the autocomplete commit broke `test_autocomplete_fails_open_when_redis_is_down`, and the test's fix was folded into it. The hashes in this section are the final ones, each an ancestor of `dfd3073`. The push that happened in the middle is SP-8. |
| SP-8 | **Recorded as it happened. Two pushes this session did not run: 04:27Z, in the middle of the batch, and 04:52Z, about when it reported. No production write, no failed deploy. Who ran either is not known to this session.** | **`1c65be3` was pushed and deployed in the middle of the batch.** Times are UTC, 2026-12-26. **04:18:14** another session commits `c981160` (docs) in this checkout. **04:22:03, 04:23:40, 04:24:57** this session commits `e260b7f` (NV-03), `db5a6ed` (AA4), `1c65be3` (NV-23). **04:27:29** `origin/main` moves from `1326710` to `1c65be3`; this checkout's reflog records it as "update by push". The push carried four commits: `c981160` and this session's three. **04:27:32** CI run 51896680486 starts; the run's actor is the owner's account, which every session here uses. Tests pass 04:28:59. `deploy-worker` and `deploy-api` finish 04:30:00 and 04:29:59; `deploy-titiler` is skipped. **04:28:12** this session commits the autocomplete fix as `8a8d4d9`, 43 seconds after the push, so it was not carried. **04:30:40 to 04:30:47** the four upstream reads. **04:34:31** this session rewrites `8a8d4d9` and the two commits after it (SP-7). Nothing pushed was rewritten, by 43 seconds and not by design: `8a8d4d9` broke a test, and had the push carried it, CI would have gone red and the rewrite would have left `main` diverged from `origin`. **04:35 to 04:38** this session reads production for CA-4, CA-12 and SP-2, taking the worker to be on `e6ebe59`. It was on `1c65be3`. The reads were SELECTs and do not depend on the image. **About 04:49** this session counts its unpushed commits to report them, finds 5 where it expected 8, and reads the reflog, the CI run and `fly image show`: `GH_SHA=1c65be3` on both worker machines and on the API. **What this session knows about the push:** it came from this checkout; this session's own record holds no `git push`, and the command is denied to it. It does not know whether the other session or the owner ran it. **What went live with it:** NV-03, AA4 and NV-23's API half, each with CI green at `1c65be3`. AA4 renamed both Redis keys, so autocomplete lists cached and coordinates served before 04:30 stopped being honoured then, as designed. NV-23's browser half ships through Cloudflare Pages from the same push; not checked. **What did not:** N4 with L8, CA-11, CA-2, CA-7, CA-5 and the docs. **What it cost:** the three fixes ran in production for about 20 minutes before any record said so, and the docs commit first written said "not pushed" for all seven; that commit was corrected before anything else was pushed. **The norm it touches:** "One session writes the repo at a time", and "push belongs to Ryan". A push from a shared checkout carries whatever HEAD holds, another session's unfinished batch included. **The second push.** **04:51:28** this session commits the corrected docs as `e9efd6d` and writes its report, which asks the owner to push five commits. **04:52:03** `origin/main` moves from `1c65be3` to `e9efd6d`, again "update by push" in this checkout's reflog: those five commits. CI run 51899230126; tests pass 04:53:36; `deploy-api` finishes 04:54:26 and `deploy-worker` 04:54:38. **04:56:29** the second San Jose read. **04:58** the production read for SP-2's counts, on `e9efd6d`. **04:58 to 05:02** this session commits CA-5 (`b29055a`) and a docs commit that says seven commits wait for the push. **05:03** it fetches, finds two waiting, not seven, and corrects that docs commit before it leaves the machine. **This push is what the report asked for, and the owner's next message says "I push when you report"; this session still did not see who ran it.** It made the same mistake twice in one batch: it wrote the deploy state from memory and checked `origin/main` afterwards. **From here it fetches and reads `fly image show` before it writes any deploy state, and before any production read.** |

## Stored addresses (2026-12-25)

SP-2, SP-3, SP-4 and the parcels that are not properties (AA4's existing
rows). Report: `../2026-12-stored-addresses/REPORT.md`. Three code commits on
branch `stored-addresses`: `a8e96bb`, `851adaa`, `5241e7d`. **Committed
2026-12-25. Not merged, not pushed, not deployed: `origin/main` and both
worker machines are on `8ffdac3`, read with `git fetch` and `fly image show`
at 2026-12-26T05:29Z and again at 06:00Z.** Nothing was written to
production. Production was read, read-only, on 2026-12-26 between 05:29Z and
05:49Z. Their rows are where they were: SP-1 to SP-4 in queue batch 3 above,
AA4 and NORM-6 in their batches. **Still the owner's, after the merge and the
deploy, each with its dry run first: the repair, the recheck, the requeue of
the changed parcels in adapter counties, and the delete.**

*Later (2026-12-26):* **merged, pushed and deployed as `c78a5d6`: the API and
both worker machines, read with `git fetch` and `fly image show` at 06:40Z.
The four steps ran between 06:40Z and 07:03Z under the owner's one-time
authorization, each after its dry run, each matching it:** 35 addresses
repaired, the recheck dry run (30 rows listed, nothing deleted), 8 parcels
requeued (5 complete, 3 partial, 0 failed), 31 parcels deleted with 14,345
rows. Record: `../2026-12-stored-addresses/WRITES.md`. The first repair
dry run printed 36; the owner left `8d9ee137` out (SA-11). The table's last
column is as it was on the branch; every row in it is now deployed and run.

| Change | Commit | Finding | State, 2026-12-26T06:00Z |
|---|---|---|---|
| A street with no city, state or ZIP is not geocoded | `a8e96bb` | SP-3 | On the branch, not merged |
| Repair script for parcels that store typed text | `851adaa` | SP-2, SP-4 | On the branch, not merged. Not run. |
| Delete script for parcels that are not properties | `5241e7d` | AA4's existing rows, SP-2 | On the branch, not merged. Not run. |

The rows here are what the batch found, assumed or left.

| # | Status | Where it stands |
|---|---|---|
| SA-1 | **New, open. Not fixed. A fact about the data, found by reading production.** | **Visits are not recorded, so no stored row says whether a parcel was visited more than once.** A repeat visit to a parcel with a finished request reuses that request and writes nothing (`services/imagery.py`). What is stored is request rows, and until `origin` was recorded every fleet sweep was stored as `user`: on 2026-04-23, 08-03, 08-12, 08-25 and 08-26 every parcel that existed got one (10 of 10, 23 of 23, 35 of 35, 183 of 183, 184 of 184; read 2026-12-26T05:30Z). Since 2026-08-13 no parcel of the 206 has a `user` request on any day after its creation. So "requests of origin `user`" counts sweeps, not people, for anything created before late August. The only evidence of a return is a request on a day that is neither the creation day nor a sweep day: of the 86 parcels this batch looked at, three have one (`71d85fbd`, `c829ed3c`, `ebe38b44`), each on a day when about half the fleet got one. A decision that needs to know which parcels people come back to needs something that records it. |
| SA-2 | **Open. Owner's call, 2026-12-26: the three chip parcels are not deleted.** The repair's run left all three alone, as built (`../2026-12-stored-addresses/WRITES.md`). *Earlier status follows.* **New, open. Not fixed: which of a pair to keep is NORM-6's question.** | **Production's three landing-page chip parcels each have a twin.** `71d85fbd`, `c829ed3c` and `189ff067` were stored before 2026-06-16 with the chip's hand-typed coordinates and the chip's text as `normalized_address`. A chip click today goes to the Census and lands more than 50 m from the old parcel, so each address has a second parcel with a Census address: `39fc3efc` (233 m away), `0e0abf8c` (159 m), `9c128ab5` (84 m). Each pair holds the same number of property rows: 34, 10 and 1. Read 2026-12-26T05:42Z by looking for a parcel within 300 m of a non-Census parcel that begins with the same house number; these three are all there are. The repair script leaves all three alone: two are beyond its 100 m, and it does not write an address another parcel holds. The delete script refuses `71d85fbd` as a seeded address, and the other two as addresses with a house number. |
| SA-3 | **Accepted, with the assumption written at `MAX_DISTANCE_M` in `scripts/repair_stored_addresses.py`.** | **The repair takes a Census answer only within 100 m of the stored point, and that is a judgement.** The rationale: the stored point and the Census's point are two measurements of one house, tens of metres apart, and a wrong answer is the same number on the same street name somewhere else, a block or more away. It rests on two assumptions that are known to fail. A chip's point was typed by hand, not measured (SA-2: 159 m and 233 m). A house number under 100 on a street split at a baseline can sit about 50 m from the same number on the other half, so the distance cannot tell the two apart; the dry run prints every old and new pair, and that read is the check. `--max-distance-m` with `--parcel` takes one near miss at a time. |
| SA-4 | **Accepted: scenes are never deleted, as in `remove_uncovered_snapshots.py`.** | **Deleting the 31 leaves scene rows that no parcel serves.** They serve 1,681 distinct scenes as their primary scene, and 656 of those are the primary scene of no other parcel (read 2026-12-26T05:41Z; of 7,161 scenes; mosaic members not counted). A scene is stored once for however many parcels serve it and costs one row, and a delete that reached into `scenes` would be deciding something about other parcels' mosaics. The delete script's docstring says the same. Whether anything is worse for a scene no parcel serves was not looked into. |
| SA-5 | **Decided by the owner, 2026-12-26: SP-3's six are not deleted.** They stay as six real addresses nobody asked for. *Earlier status follows.* **New, open. The owner's decision. Not recommended for the delete.** | **SP-3's six existing parcels cannot be repaired.** Each holds a correct Census address for a real house in the wrong place. The stored point is that wrong place, and the typed text in `address` names no city, so nothing stored says where the visitor meant. The repair script does not select them. None is featured, seeded or in an adapter county, none holds a property row, and they hold 2,510 rows (read 2026-12-26T05:29Z). Deleting them is possible with `--allow-house-number`; leaving them costs six rows no feed is asked about. |
| SA-6 | **Accepted. The rule reads text and is wrong at the edges, both ways; the docstring of `has_city_state_or_zip` says so.** | **Some full addresses are refused, and some bare streets are sent.** A city is recognised only after a comma, a street type, or with a state or ZIP. So `100 Broadway Denver` is refused, because nothing ends the street's name, and so is `100 Broadway Cheyenne WY`, because WY is a street word. The refusal asks for "a city and state, or a ZIP code", which is true of both, and a comma or a ZIP gets either through. The other way, `500 Mount Washington` is sent, because a state's name after another word reads as a state; that is what every address did before the rule. Against production's 43 typed-text parcels: 13 name a place by the rule. Of the 30 that do not, 29 read as bare streets and one may be a street and a town with nothing between them; the repair asks for all 30 with the ZIP at the stored point, so that one is not lost there. |
| SA-7 | **Accepted. A consequence of SP-1 being open; batch 8 removes it.** | **A picked suggestion can still be refused on the explore page.** The explore page sends the typed text with the pick's coordinates. Where the text names no place, the server looks up the address it served with those coordinates, which Redis keeps for six hours (`_SERVED_COORDS_TTL`). A pick made from a dropdown older than that, or while Redis is down, gets the 422 that asks for a city and state. Before this batch the same request went to the Census as typed, which is SP-3. The landing page sends the suggestion's own address and is not affected. |
| SA-8 | **New, open. Not fixed: out of scope. Low.** | **`ruff check scripts/` reports 5 errors in `scripts/seed_featured.py`**, all older than this batch. `make lint` covers `app/` and `tests/` only, so nothing checks `scripts/`. The two scripts this batch adds were checked by hand: `ruff check`, `ruff format --check` and `mypy` are clean on both. |
| SA-9 | **Not checked.** | **The new 422 was not seen in a browser.** Both search boxes show a failed geocode's `detail`; that was read in `api/client.ts` and the two components, not run. No frontend file changed and the frontend tests were not run. |
| SA-10 | **Note. Owner's call, 2026-12-26: the five typed addresses already in the repository stay, and no new one goes in.** `WRITES.md` and the notes of that day give ids, counts and distances only; the logs with the old values are kept outside the repository. *Earlier status follows.* **Note.** | **The three commits were rewritten before any hash was recorded.** A production read showed typed text that stops in the middle of a word, a local run showed the chip twins, and a read of the rule showed that a city after a street type was refused. Each fix was folded into its own commit. The hashes in this section are the final ones, each an ancestor of the branch head. The branch's code and tests quote five typed addresses, each already in this repository at `8ffdac3`; no address read in this batch is in a committed file. |
| SA-11 | **Accepted as it stands by the owner, 2026-12-26: the parcel shows no wrong data.** `8d9ee137` keeps its typed text and holds 0 property rows; no `UPDATE` by hand and no requeue is planned. The rationale holds only while nobody repairs it: the warning below against running the repair script for this parcel alone still stands, and the comment at `MAX_DISTANCE_M` that should carry it is still owed with the next change to that script. *Earlier status follows.* **New, open. The owner's: it needs a write this session was not authorized to make.** | **`8d9ee137` still stores its typed text, and the repair script's answer for it is the wrong street.** The first repair dry run (2026-12-26T06:41Z) would have given it the same house number on the street one block west, 98 m from the stored point: inside the 100 m rule, with the same number, so the script takes it. The stored point is 57 m from that number on the neighbouring Place (one Census lookup, 06:42Z), and SP-3 records the same visitor typing the Place 15 seconds earlier (`dba7f0bd`). This is a third way SA-3's assumption fails, beside the two it names: a Street and a Place of the same name run side by side and share a house number, and the Census puts the two houses about 95 m apart. The comment at `MAX_DISTANCE_M` does not name this case yet; this commit is docs only, so it goes in with the next change to the script. The owner chose to write the other 35 and leave it. **Do not run the repair for this parcel alone: it would write the wrong street.** The fix is an `UPDATE` by hand to the Place's Census address, then a requeue; it is in DC, an adapter county, and holds 0 property rows since CA-1's delete. The script has no way to tell the two streets apart, and a rule that could (ask for both, take the nearer) was not built. |
| SA-12 | **Resolved in production, 2026-12-26, under the owner's one-time authorization for this one write.** Recheck dry run limited to `64a47cd8`, 07:12:03Z: 30 of 64, all `nyc_permits`. Delete with `--expect 30`, 07:12:18Z: `Deleted 30 row(s).`, exit 0; the dry run after it: 0 of 34. Requeued full scope at 07:12:45Z after its dry run, on `c78a5d6`: the property task completed with 3 queries, 0 failed, **100 rows returned, 55 matched**, and the parcel stores 34, of which 0 fail. 100 returned is the NYC permits cap, and New York stores fewer rows than it matches; both are as the county-answers writes record them, and neither was looked into here. The request is partial: its `usgs_topo` task got the same 504 (SA-13). Record: `../2026-12-stored-addresses/WRITES.md`, "Later". *Earlier status follows.* **New, open. The owner's decision. Found by the recheck dry run, 2026-12-26T06:58Z; nothing deleted, as instructed.** | **30 of `64a47cd8`'s 64 stored rows are permits for another street.** The parcel holds a Census address on Broadway in New York; 29 `nyc_permits` rows are for the same number on East Broadway and 1 for its abbreviation. They fail CA-2's rule (`257f908`, deployed 04:55Z), under which New York keeps no direction the parcel lacks. They are the only failing rows of 542 on 21 parcels. Not caused by the repair: the parcel was not touched. `python scripts/recheck_property_events.py --delete --expect 30` removes them; a requeue of the parcel comes after the delete, not before (CA-8). |
| SA-13 | **Resolved. Deployed 2026-12-26 as `0718df2` (API built 09:30:30Z; both worker machines read it at 09:31Z). The four parcels' topo tasks completed in the requeue of 2026-12-26.** *Earlier status follows.* **Cause found and the client fixed (`3060886`, 2026-12-26). Committed on branch `batch-5-6-imagery`, not merged, not pushed, not deployed, so production still asks once. The four parcels' tasks are cleared by the batch 5 and 6 requeue, which is the owner's and has not run.** TNM's gateway cuts a slow query off at 29 s with a 504; the same query asked again usually answers; our client asked once and now asks up to four times. Production on 2026-12-26, read 08:10Z: 42 topo searches, 35 complete, 7 failed, each failure at 29.8 s to 34 s. Not an outage. `../2026-12-topo-and-aerial/REPORT.md`, section 1. *Earlier status follows.* **Open. Goes to batch 5, which requeues topo for every parcel (owner, 2026-12-26). Nothing retried.** A fourth request joined the three at 07:13Z: `64a47cd8`'s requeue got the same 504 and is partial; the parcel still serves its 8 topo rows. *Earlier status follows.* **New, open. Upstream. Nothing retried.** | **Three of the eight requeued requests are partial for one failed task each, `usgs_topo`.** `ebe38b44`, `742fc436` and `7096731a`, 2026-12-26 between 06:59Z and 07:01Z: `504 Gateway Timeout` from `tnmaccess.nationalmap.gov`. Every other task of the eight completed, and the Adams property task was skipped as before. The three parcels still serve the topo maps they had (5, 7 and 6 rows, read 07:05Z), so nothing a visitor sees is missing; their latest request reads `partial`. A requeue with `--sources usgs_topo` once the upstream answers clears it. Recorded as failed, not as "no maps". *Later (2026-12-26): replay, 08:05Z to 09:04Z, the app's query for each of 51 local parcels: 25 answered at the first attempt, 50 within four, 1 at the sixth. Every failure was the 504 at 27 s to 30 s. So on a bad hour four attempts do not carry every parcel; a search that never answers still fails its task, and does not complete empty.* *Later (2026-12-26, evening): in production, 82 of 175 topo tasks met at least one timeout; 74 completed on a later attempt and 8 failed after four, then completed at one retry of the parcels. `../2026-12-topo-and-aerial/WRITES.md`.* |

## Tiles match their scene: queue batch 4 (2026-12-26)

NV-07. Report: `../2026-12-tiles-match-scene/REPORT.md`. Two code commits,
`efb7d96` and `6da6ebd`, and the docs commit `3a2ba2c`. **Merged, pushed and
deployed 2026-12-26 as `3a2ba2c`: the API was built at 07:45:41Z, and both
worker machines read `GH_SHA=3a2ba2c` at 07:52Z.** NV-07's row is where it
was, in "Naive sweep reconcile". Nothing was written to production. No
prediction was written. The batch 5 and 6 requeues
needed the API on a commit that contains `efb7d96`, and it is.

*Earlier state, true until the deploy:* two code commits on branch
`batch-4-tiles`, committed 2026-12-26, not merged, not pushed, not deployed;
production had the fault as NV-07 describes it.

**Readings in production, 2026-12-26.** The owner's, from a browser, 07:50Z to
07:53Z:

- `/api/v1/health`: `3a2ba2c`, built 07:45:41Z, status ok.
- Parcel `1a67b7ae` (Stapleton): the imagery list returns 69 snapshots, and
  all 69 carry a 16-hex `scene_key`.
- Tiles, one each for NAIP (2023-09-25), Landsat (2026-10-16) and topo (1890):
  with the right `scene`, 200 and `public, max-age=86400, immutable`; with no
  `scene`, 200 and `no-cache`. NAIP with a wrong `scene`: 200 and `no-cache`.
- The live page `/explore/1a67b7ae…`: 42 tile requests, all 42 with `?scene=`.

This session's, read-only: `fly image show -a plotline-worker` at 07:52Z gives
`GH_SHA=3a2ba2c` on both machines (`857274c1e0ee68`, `e7845415f57728`). The
change adds nothing the worker calls; its SHA is recorded because the
requeues check it.

**Not observed:** a scene replaced in production under a stable id. The
readings show the addresses and the headers. The first requeue of batch 5 or
6 is the first time the caches turn over for real.

**The owner's calls, 2026-12-26.** The hash key stands, and so does "answered,
not refused" (the report's deviations 1 and 3). The rest are in the rows
below.

| Fix | Commit | Finding | State, 2026-12-26T07:53Z |
|---|---|---|---|
| The tile proxy, its row cache, the Redis item cache and Titiler's item cache are keyed on the scene | `efb7d96` | NV-07 | Deployed as `3a2ba2c`, built 07:45:41Z |
| The page puts the scene in every tile address | `6da6ebd` | NV-07 | Live: 42 of 42 tile requests on the page carry `?scene=` |

The rows here are what the batch found and did not fix.

| # | Status | Where it stands |
|---|---|---|
| TM-1 | **Open. FIX, batch 8 (owner, 2026-12-26).** "Answered, not refused" stands, so the fix is on the page: refetch, and select again from the fresh list. *Earlier status follows.* **New, open. Not fixed: outside this batch's frontend scope, which was `applyImageryLayer.ts` alone.** | **An open page keeps the old scene after a replacement.** The list is fresh for 5 minutes (`main.tsx:11`) and is refetched only on a remount or a focus after that. The selected snapshot is an object in the store (`store.ts:19`) and is replaced only by a click. Such a page sends the old `scene`. The API answers with the row's current scene and `no-cache`, so the map shows the new picture and the chip the old date until the page refetches and the visitor selects again. Nothing is stored under the wrong address. Before `efb7d96` the same page showed the same mix after 300 s. The other choice was a 404 for a replaced `scene`, which leaves the map empty with no notice. |
| TM-2 | **Resolved, 2026-12-26, batch 8. Committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 8 (owner, 2026-12-26).** *Earlier status follows.* **New, open. One line, in a file this batch could not edit.** | **`scene_key` is not in `frontend/src/types/index.ts`, and the captured fixture `imagery-stapleton.ts` does not carry it.** `applyImageryLayer.ts` declares the field for itself. The contract test compares fixtures with types, so it does not see the gap until the fixture is captured again. *Later (2026-12-26, batch 8): `types/index.ts` declares `scene_key` on a snapshot, `withheld` on the list, `geography` on a census row, `refresh_request_id` on the search and trigger answers, and null entries in `additional_cog_urls`. `applyImageryLayer.ts` reads the field from the type and no longer declares it for itself. Captured again from the local stack at `715a5d9`: `imagery-stapleton`, `demographics-stapleton`, `demographics-adams`, `geocode-stapleton`. New captures: `parcel-stapleton`, `trigger-stapleton`. Not captured again: the three in-flight fixtures, which record one instant that has passed and carry no row that would hold a new field. The contract test now covers 14 fixtures; with any one of the new fields deleted from the types, `npm run typecheck` fails. No captured fixture holds a mosaic or a null entry in one: a unit test in `applyImageryLayer.test.ts` builds that case.* |
| TM-3 | **Accepted by the owner, 2026-12-26.** The cost is one slower first tile for a scene replaced while a page stays open, and the picture is never wrong, because a warmup only primes Titiler and the tile route picks its scene without it. *Earlier status follows.* **New, open. Low: a slower first tile, never a wrong one.** | **The page remembers warmed row ids** (`utils/warmup.ts:7`). A replaced scene under the same id is not warmed again in that session. The warmup route takes no `scene` and warms whatever the row serves. |
| TM-4 | **Open. FIX, batch 8 (owner, 2026-12-26).** *Earlier status follows.* **New, open. Low.** | **A failed thumbnail is remembered by row id.** The timeline card is keyed `img-{id}` and holds `imgError` (`Timeline.tsx:561`, `:614`). If scene A's thumbnail failed and the row now serves B, B's thumbnail stays hidden until the card remounts. Thumbnail addresses themselves name the item and are not affected by NV-07. |
| TM-5 | **Done, 2026-12-26.** The six cards were re-rendered locally after a local NAIP requeue; three changed (Navy Yard, Hudson Yards, Rodanthe). Commit `28ef764`, pushed by the owner and deployed at 18:25Z. Navy Yard is drawn from 2023, four tiles, with no black corner. *Earlier status follows.* **Step written, 2026-12-26 (`../2026-12-topo-and-aerial/REPORT.md`, step 5). The run is still the owner's and has not happened.** The renderer now takes the newest year whose mosaic covers the card (`b146851`, on branch `batch-5-6-imagery`, not merged). Without that the re-render would draw Navy Yard from 2025, which has two tiles over 59% of the card. The pictures are rendered from the local database, so the step requeues the six featured parcels locally first. *Earlier status follows.* **Scheduled (owner, 2026-12-26): the featured previews are rendered again as a step after the batch 5 and 6 requeue. The run is the owner's. Until then a featured card can show a NAIP scene the requeue replaced.** *Earlier status follows.* **New, open. The owner's script.** | **A featured card's picture is stored by slug and rendered once.** `seed_featured.py` renders `/static/featured/{slug}.jpg` from the parcel's latest NAIP scene (`preview_renderer.py`). A re-run that replaces that scene leaves the JPEG as it was until the script runs again. The card shows no date, so no date is wrong. Batch 6's NAIP requeue covers featured parcels. |
| TM-6 | **Not taken by batches 5 and 6 (2026-12-26): none of their steps uses the script. It stays recorded and unfixed.** The requeue removes the wrong topo cards itself (`4bca9d1`), and the script condemns NAIP rows by year and has no topo path. *Earlier status follows.* **Goes to batches 5 and 6 if their steps use that script (owner, 2026-12-26). If they do not, it stays recorded and unfixed.** *Earlier status follows.* **Recorded. Known since the sweep as NV-56 part 4, which had no row here.** | **`scripts/remove_uncovered_snapshots.py:274` deletes by `parcel_scenes.id` on evidence gathered before the delete.** A pipeline run in between can repoint that id at a scene that covers the parcel, and the delete then removes it. `efb7d96` does not change this. A check of the row's `scene_id` inside the deleting transaction would close it. |
| TM-7 | **Deployed 2026-12-26 as `faf6851`** (the API's `/api/v1/health` reads it, built 21:59:03Z; both worker machines read `GH_SHA=faf6851` at 22:00Z). Not seen exercised in production: no occurrence existed to exercise it. *Earlier status follows.* **Resolved (`e369056`, 2026-12-26).** **Committed 2026-12-26 on branch `batch-7a-run-truth`, not merged, not pushed, not deployed.** *Earlier status follows.* **Open. FIX, batch 7 (owner, 2026-12-26), beside NV-10, which changes the same drop.** *Earlier status follows.* **New, open. Not this batch's fault shape; found while reading.** | **A mosaic tile the list cannot sign shifts every later `?cog=N`.** The list drops the unsigned URL from `additional_cog_urls` (`api/v1/imagery.py`, `list_imagery`). The page numbers `cog` from that shortened list. The tile proxy numbers from the stored list. After a dropped tile, each later index asks for its neighbour, and the last tile is never asked for. No occurrence was looked for. *Later (2026-12-26): the list keeps one entry for every stored tile and puts `null` where one could not be signed, so position N is `?cog=N` on both sides. The page numbers by position and never reads the values. A row with a `null` tile is listed and is not counted in `withheld`; the proxy signs that tile itself when it is asked for.* |

## Topo sheets and aerial mosaics: queue batches 5 and 6 (2026-12-26)

NV-05, NV-62, R1, NAVY and SA-13, with TM-5 and TM-6. Report:
`../2026-12-topo-and-aerial/REPORT.md`. Eight code commits on branch
`batch-5-6-imagery`, and the docs commit that adds this section. **Merged,
pushed and deployed 2026-12-26 as `0718df2`: the API was built at 09:30:30Z
and both worker machines read `GH_SHA=0718df2` at 09:31Z. The requeue ran
that evening, 17:52Z to 20:58Z, under the owner's one-time authorization:
NAIP for all 175 parcels, then topo for all 175. The featured cards were
re-rendered (`28ef764`, deployed 18:25Z).** The writes and their counts:
`../2026-12-topo-and-aerial/WRITES.md`. No prediction was written. The rows for NV-05, R1,
T3, T4, L6, SA-13, CA-12, NV-12, TM-5 and TM-6 are where they were, each
with a note of this date.

*Earlier state, true until the deploy:* committed on the branch, not merged,
not pushed, not deployed; production ran `3a2ba2c` with every fault below as
its row describes it, and nothing had been written to production.

| Fix | Commit | Finding | State, 2026-12-26 |
|---|---|---|---|
| A topo sheet is selected only if its `boundingBox` contains the parcel's point | `190fb6e` | NV-05 | Deployed as `0718df2`, 09:30Z |
| A topo run names the sheets it turned away, and the reconcile removes a stored card of one; the decade's ledger row is `suppressed` / `topo_no_point_coverage` | `4bca9d1` | NV-05 | Deployed as `0718df2`, 09:30Z |
| A null `sourceId` is no id | `3800376` | NV-62 | Deployed as `0718df2`, 09:30Z |
| The NAIP selector subtracts each picked tile's footprint from the uncovered view, and may take four tiles | `ade7431` | R1, NAVY | Deployed as `0718df2`, 09:30Z |
| The NAIP search pool is 200 items, not 50 | `6936caf` | T4 | Deployed as `0718df2`, 09:30Z |
| A featured card is drawn from the newest year whose mosaic covers it | `b146851` | NAVY, TM-5 | Deployed as `0718df2`. Three of the six JPEGs changed (`28ef764`) |
| The topo search asks up to four times after a 5xx or a timeout | `3060886` | SA-13, CA-12 | Deployed as `0718df2`, 09:30Z |
| A topo answer cut at the row cap removes no stored card | `1af8622` | TA-1 | Deployed as `0718df2`, 09:30Z |

**Readings, 2026-12-26.** Local "after" is a copy of the local database with
the pipeline's own persist functions run against it and the upstream searches
replaced by that day's captured answers. No local worker ran, and the local
database itself is unchanged.

| | Local before | Local after | Production, 08:25Z, on `3a2ba2c` |
|---|---|---|---|
| Parcels | 51 | 51 | 175 |
| Topo cards | 324 | 317 | 1,090 |
| Topo cards whose sheet does not contain the parcel | 79, on 22 parcels | 4, on 3 parcels | 203, on 67 parcels |
| NAIP cards | 368 | 398 | 1,219 |
| NAIP cards with more than 5% of the 1,250 m view uncovered | 56, on 12 parcels | 14, on 6 parcels | 143, on 29 parcels |
| Worst NAIP card, share of the view covered | 60.1% | 55.3% | 55.3% |

- The production column is the state before any of this. It is the "before"
  of the owner's steps, which read both counts again after the requeue.
- Production holds no topo scene with the id `None`, no topo sheet without a
  bbox, and no NAIP tile without a footprint in a served card.
- Production's topo searches started on 2026-12-26, read 08:10Z: 42, of which
  35 complete and 7 failed with the 504. Not every search, as SA-13 and CA-12
  had it.

**After the requeue, production, 20:58Z, on `28ef764`.**

| | Before, 17:51Z | After |
|---|---|---|
| Topo cards | 1,090 | 1,057 |
| Topo cards whose sheet does not contain the parcel | 203, on 67 parcels | **5, on 3 parcels** |
| NAIP cards | 1,219 | 1,342 |
| NAIP cards with more than 5% of the view uncovered | 143, on 29 parcels | **30, on 8 parcels** |
| NAIP cards of four tiles | 0 | 66 |

- Requests: 175 NAIP, all complete. 185 topo, of which 177 complete and 8
  failed on the TNM 504; all 8 completed at one retry. Every parcel's
  latest task for both sources is complete.
- Topo: 153 wrong cards replaced by a containing sheet, 45 removed, 5 kept
  at the cap (TA-1). 12 cards are new. The ledger holds 46 decades on 31
  parcels as `suppressed` / `topo_no_point_coverage`, and none has a card.
- NAIP: no card removed, 123 new. No search reached the cap of 200.
- Topo ran one parcel at a time, because two clients at once had read
  worse than one. Of the first 175 topo tasks, 82 met at least one timeout
  and 74 of those completed on a later attempt.
- Batch 4's caches turned over under a stable row id for the first time:
  23 cards on the featured parcels changed scene key, and for each the new
  key answered `immutable` and the old key `no-cache`.
- Navy Yard 2023, four tiles: one tile for each mosaic index answered 200
  with a JPEG, through the public API.

**Not done, and not observed.** *Later (2026-12-26): the first two points
are answered by the evening's run; they are kept as written that morning.*

- No requeue ran, here or locally. The owner's steps are written from the
  script's source and were not exercised, dry or not.
- No four-tile mosaic was drawn through the tile proxy, and no featured card
  was rendered.
- `imagery.scene_footprints` reads geometry and has no unit test, because the
  suite's SQLite has none. It was run against local PostgreSQL.

| # | Status | Where it stands |
|---|---|---|
| TA-1 | **Open. FIX, batch 7: page the TNM search (owner, 2026-12-26). The guard is deployed (`0718df2`).** In production 5 wrong cards stay on the 3 parcels at the cap (`9c35ceb0`, `1dc74627`, `e513188c`), read 2026-12-26T20:58Z. *Earlier status follows.* **New, open. The deletion is guarded (`1af8622`, on the branch, not deployed). The cap itself is the owner's open decision (T3, L6).** | **A TNM answer cut at 100 products can hide the sheet over the parcel.** Hudson Yards' box holds 131 products. The 100 returned are sorted by title, which is observed and not documented. Its 1880s sheet over the parcel is past the cut, and the cut answer holds only that decade's neighbours. As first built, NV-05's removal deleted the card on that evidence. A cut answer now names no sheet as turned away; a containing sheet it does hold still replaces a stored neighbour. **The cost:** 4 local wrong cards stay, on the 3 parcels at the cap (`5c27245c`, `81b2d663`, `d2a82e6b`): the 1880s one, which a whole answer would replace, and three 1930s ones, which a whole answer would remove. In production 3 parcels hold a whole-source `indeterminate` topo row (10 rows, read 08:34Z). **New evidence for the decision:** the same search asked with a zero-area box, the point, returned at most 77 products for any local parcel and 59 for Hudson Yards, and on the 50 parcels where both answered no containing sheet is in one answer and not in the other. Not measured: whether a point answer names the stored neighbours, which the removal needs. The assumption that a cut answer is no evidence is a comment at `_search_and_persist_topo`. *Later (2026-12-26): not built on branch `batch-7a-run-truth`. That batch's brief names capped answers and topo paging as the next backend batch's.* *Later (2026-12-26, second note): by the owner, it is in the next backend batch, with TA-4, TA-7, RT-3, RT-6 and RT-8.* |
| TA-2 | **Accepted as latent by the owner, 2026-12-26: production holds no such card.** 0 of 7,525 Landsat and 0 of 2,093 Sentinel-2 cards miss their parcel, and none lacks a footprint (read 09:30Z). The assumption is a comment at the `no_covering_item` branch of `_search_and_persist_source`. *Earlier status follows.* **New, open. Latent.** | **Landsat and Sentinel-2 have NV-05's other half.** Their point filter runs before selection and its rejects are not passed to the reconcile. A year whose every scene misses the parcel is recorded `absent` / `no_covering_item`, and a card stored by an earlier run stays. Local, 2026-12-26: 0 of 2,193 Landsat and 0 of 611 Sentinel-2 cards miss their parcel, by footprint. Production was not read for this. |
| TA-3 | **Accepted as latent by the owner, 2026-12-26: STAC requires an id on every item, and no stored scene has the id `None`.** The assumption is a comment at `SelectedScene.from_stac_item`. *Earlier status follows.* **New, open. Latent.** | **`SelectedScene.from_stac_item` has NV-62's shape:** `str(item.get("id"))` stores a missing or null STAC id as the text `None`. STAC requires an id, and no local scene has that one. Not fixed. |
| TA-4 | **Open. FIX, batch 7, for CKAN and Socrata together (owner, 2026-12-26).** *Earlier status follows.* **New, open.** | **The Socrata client asks once, as the topo client did.** `socrata.py` makes one request and raises on a timeout or a non-200. CKAN does the same and is in CA-12. ArcGIS, the Census, the geocoder, the STAC search and the SAS signer retry. Not fixed: no failure of Socrata's has been read that asking again would have carried. *Later (2026-12-26): not built on branch `batch-7a-run-truth`. That batch's brief names retries for the county clients as the next backend batch's.* *Later (2026-12-26, second note): by the owner, it is in the next backend batch, with TA-1, TA-7, RT-3, RT-6 and RT-8.* |
| TA-5 | **Stands, by the owner's call of 2026-12-26: the short years keep their cards.** Every NAIP card contains its parcel; what a short one lacks is part of the surrounding view. Production after the requeue: 30 short cards on 8 parcels, the worst at 55.3% (`../2026-12-topo-and-aerial/WRITES.md`). *Earlier status follows.* **New. Not fixable by selection. Whether a year this short should be a card is not decided.** | **Some NAIP years cannot cover the view, because the collection has no more tiles.** After the fix 14 local cards are still short, on 6 parcels, and each already holds every tile of its year that adds anything. Navy Yard: 2012, 2014 and 2016 are Virginia flights with two tiles, 67.5%; 2025 has two tiles, 55.3%. Hudson Yards and `f4c63907`: 2010, 2023, 2025. `ab4104b7`: 2023, 2025. `81b2d663` and `d2a82e6b`: 2010. So the count of short cards does not reach zero after the requeue, locally or in production, whose worst card is already the 55.3% one. |
| TA-6 | **Accepted as latent by the owner, 2026-12-26: no NAIP pool reaches the cap of 200.** The largest local pool is 56, and the production requeue of 175 parcels wrote no `indeterminate` NAIP row. The assumption is a comment at the NAIP gate in `_search_and_persist_source`. *Earlier status follows.* **New, open. Latent at the new cap.** | **The NAIP gate has TA-1's shape.** On a pool at its item cap, a year whose only tiles in the pool miss the parcel is `suppressed` / `naip_no_point_coverage`, and a stored card made of those tiles is removed, although a covering tile may be past the cap. At the old cap of 50 the three Manhattan parcels' 2011 was such a year; their stored 2011 cards are made of other tiles and would have stayed. At 200 no local pool is near the cap (the largest is 56). Not fixed. |
| TA-7 | **New, open. Found by the production requeue, 2026-12-26. No decision yet.** | **TNM can answer 200 with no products where sheets exist, and the client records it as "complete, nothing there".** In the topo run two parcels (`177681ef`, `7fb423de`) got an empty answer and completed as `absent` / `no_scenes`; asked again at 20:19Z the same two boxes returned 20 and 49 products. An upstream fault arrived as an empty success, which is the state CLAUDE.md says never to make. Nothing was deleted, because an empty answer names no sheet, and both parcels were put right by a second requeue that evening, on the owner's word. The body was not kept: a TNM answer carries `errors` and `messages`, and `search_usgs_topo_products` reads neither. Only an empty answer on a parcel that already held cards can be seen this way; a short answer would not show. Their latest whole-source ledger row is still the `absent` one (NV-12's shape). *Later (2026-12-26): since `f293473` (on branch `batch-7a-run-truth`, not deployed) a topo run that answers with sheets records `*` as `ok`, which replaces a stale `absent` row. Production holds 7 parcels whose latest `*` row is `absent` / `no_scenes` under a later completed topo task: this row's two, and five from August and September. Nothing starts a run for them, because `absent` / `no_scenes` is never retried. The empty answer itself is unchanged. It was not in that batch: its brief names empty topo answers as the next backend batch's.* *Later (2026-12-26, after the deploy): `f293473` is deployed as `faf6851`. The 7 stale `absent` rows are still there after the requeue of NV-12's 14, as expected: nothing starts a run for them. **By the owner, 2026-12-26: TA-7 is in the next backend batch,** with TA-1, TA-4, RT-3, RT-6 and RT-8.* |

## Runs report the truth: queue batches 7 and 9 (2026-12-26)

NV-08, NV-09, NV-10, NV-11, NV-12 with NV-14's filter, TM-7, and the wording
items L12-sub, NV-22, FV-6 and NORM-40. Report:
`../2026-12-run-truth/REPORT.md`. Thirteen code commits on branch
`batch-7a-run-truth`, and the docs commit that adds this section.
**Committed 2026-12-26, not merged, not pushed, not deployed.** Production
was read and not written. Their rows are updated where they stand: "Naive
sweep reconcile", "Tiles match their scene", "Normalization", and L12 and T6.

*Later (2026-12-26): **merged, pushed and deployed as `faf6851`.** The API's
`/api/v1/health` reads it, built 21:59:03Z, and both worker machines read
`GH_SHA=faf6851` at 22:00Z. The two writes ran that evening under the owner's
one-time authorization: the featured `UPDATE` at 22:01:30Z (2 rows expected,
2 changed) and the topo requeue of NV-12's 14 parcels, 22:05Z to 22:10Z (14
complete, 0 failed). Record: `../2026-12-run-truth/WRITES.md`. Seen working
in production: NV-12's first half and FV-6. The other fixes had no occurrence
to exercise them. The owner's calls on RT-1 to RT-8 are in their rows.*

The rows below are what the work found and did not fix.

| # | Status | Where it stands |
|---|---|---|
| RT-1 | **Resolved, 2026-12-26, batch 8. Both halves committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed.** *Earlier status follows.* **API half built, 2026-12-26: committed on branch `batch-8-explore-states`, not merged, not pushed, not deployed. The page half is a later commit on the same branch.** **Open. FIX, batch 8, with the second id (owner, 2026-12-26).** *Earlier status follows.* **New, open. A consequence of NV-08's fix, not a defect in it. The remedy is the page's, or a second id in the answer: the owner's call, with batch 8.** | **A retry's result is not shown to the visit that started it.** The search and the trigger answer with the finished run, which is `complete` or `partial`, so the page loads once and does not poll. A backfill or a requeue running above it adds its rows after that. They show on the next load. Before the fix the page followed the retry: it showed progress, and showed "Timeline failed" on a healthy parcel if the retry failed. *Later (2026-12-26, after the deploy): by the owner: batch 8 takes it, and the answer gets the second id. *(This session's note, not a decision: the id is a field of two backend answers, `POST /geocode` and `POST /parcels/{id}/timeline`, so batch 8 edits those two routes and their schemas as well as the page.)** *Later (2026-12-26, batch 8): the field is `refresh_request_id`, nullable, on both answers. It is set when the id answered with is a finished run (`complete` or `partial`) and another run for the parcel is queued or processing, of any scope, whether this call started it or it was already in flight (`imagery.run_in_flight_above`). It is null when the page follows a run in flight, when nothing is in flight, and when the holder is stranded (older than `STALE_INFLIGHT`): nothing would end that run for the page to see. An older page ignores the field.* *Later (2026-12-26, batch 8, the page half): reproduced against the page as it stood: handed a `refresh_request_id`, it sent no request for that run and asked for nothing when the run ended. The page now reads the id from the trigger answer or, after a search, from history state beside the followed run's id, and polls it (`useRunAboveQuery`). When that run reaches `complete`, `partial` or `failed` the page asks for the imagery list, demographics and property events once. Nothing is drawn for the run: no progress, no skeleton, and no message if it failed, since the page already shows everything the finished run serves. The list is not polled while it runs. Decisions recorded here: (1) the poll is bounded on every path, as the batch requires of a new poll: it stops when the run ends, when the run is older than 45 minutes, and after 5 failed reads of its status over the life of the poll; in the last two cases the page keeps what it shows and the new rows arrive on the next load. (2) A page loaded again from the same history entry asks about the same run once more, finds it ended, and refetches once: three GETs, accepted. (3) A page loaded again from a search's history entry sends no trigger, so it does not learn of a run started after the search. That was true before this batch and is not changed by it. An API without the field leaves the page as it was; a page without this change ignores the field.* |
| RT-2 | **Accepted by the owner, 2026-12-26.** *Earlier status follows.* **New, open. Not fixed: an offline tool the owner runs and reads.** | **The featured card renderer leaves out a tile it cannot sign and writes the card.** `preview_renderer.py`, `_fetch_tile`: a signing failure is logged and the tile is skipped; the card is composed from the rest and reported as rendered. Only "every tile failed" is reported as a failure. This is NV-10's shape, in `seed_featured.py`'s render step. *Later (2026-12-26, after the deploy): accepted. *(The reason, in this session's words; the owner gave the call:)* the renderer runs only from `seed_featured.py`, offline, never on a request; a skipped tile is logged as a warning when it happens; and what it writes is a JPEG committed to `backend/static_data/featured/`, which is looked at before it ships, as `28ef764`'s three cards were. The site already says it runs offline and drops the tile (`preview_renderer.py`, `_fetch_tile`).* |
| RT-3 | **Open. FIX, next backend batch (owner, 2026-12-26): a failed full run gets the same limit a failed source has.** *Earlier status follows.* **New, open. Not fixed: the limit that fits a source does not fit a whole request, and the choice is the owner's.** | **A parcel whose full run is `failed` gets a fresh full run at every visit, with no cooldown and no limit.** `get_or_create_timeline_request` reuses only queued, processing, complete and partial. NV-09 moves "every attempted source failed" from `partial` into this state, which is what the finding asks for. One run per parcel at a time and the limit of 30 in flight are the only bounds. A count of three would shut a parcel for good after one upstream outage seen by three visitors; a cooldown would not. Production: every parcel's newest full run is `complete` (167) or `partial` (8), read 2026-12-26T21:38Z. *Later (2026-12-26, after the deploy): by the owner. This replaces "the choice is the owner's". *(This session's note, not a decision: a source's three runs are at least six hours apart because of the cooldown. A failed full run has no cooldown today, so the batch has to say what spaces its three.)** |
| RT-4 | **Accepted by the owner, 2026-12-26.** *Earlier status follows.* **New, accepted in the code, with its reason at the site (`imagery._failed_imagery_sources`, `timeline.py` beside the reconcile call).** | **The ledger holds no row for a source that failed while saving, and no report shows a source that used up its retries on task rows.** The rollback takes the staged ledger rows, so `ledger_gaps.py` and `requeue_parcels.py --from-ledger` cannot see that failure; the task row is the record and NV-11's trigger reads it. Likewise `exhausted` in `ledger_gaps.py` covers ledger groups only: a property, census or save failure that reached three runs in a row is found with the query in the report, not with a script. Production holds none of either. *Later (2026-12-26, after the deploy): accepted as it stands: the task row is the record, NV-11's trigger reads it, the count no script shows is a query in the report, and production holds no such row.* |
| RT-5 | **Open. FIX, batch 8 (owner, 2026-12-26).** *Earlier status follows.* **New, open. FIX, with batch 8: a frontend file.** | **The demographics charts mark a boundary change where `tract_fips` differs between neighbouring rows** (`chart-constants.ts:36`, `findTractBreakYears`). For Connecticut that is NV-22 again, on the charts. The response now carries `geography` on every snapshot; comparing it is the whole change. The type and three fixtures need the field. |
| RT-6 | **Open, as a question for the next backend batch (owner, 2026-12-26): why does no parcel hold a census row before 2009?** *Earlier status follows.* **New, open. Not changed: it is DEC-2000's.** | **Two README sentences still say census data reaches back to 2000**: the introduction (`README.md:17`) and the data-source table (`:81`, "Nationwide, 2000–2023"). `test_readme_decennial_floor_matches_config` pins the second to `DECENNIAL_YEARS`, which does list 2000. No featured parcel holds a census row before 2009 in production. *Later (2026-12-26, after the deploy): by the owner. **What was measured is narrower than the question:** the read of 2026-12-26 covered the six featured parcels, whose first census year is 2009 or 2010. Whether any of the 175 parcels holds a 2000 row was not read; that count is the question's first step.* |
| RT-7 | **Open. Waits for the owner (2026-12-26).** *Earlier status follows.* **New, open. Not checked, not changed.** | **Other featured sentences state things no stored data can check.** RiNo's `key_stat`, "Denver's fastest-appreciating neighborhood, 2014-2020", and its README line, "median home values tripled in a decade". Rodanthe's `key_stat`, "Shoreline retreated over 200 ft since 1984". Hudson Yards' "Landsat imagery from the 1990s shows bare tracks", which is a claim about what a 30 m picture shows, the kind T6 removed from two other cards. |
| RT-8 | **Open. Rides with the next backend batch (owner, 2026-12-26).** *Earlier status follows.* **New, open. A test fault, not a product one.** | **`test_year_ledger.py::test_ledger_gaps_reports_the_latest_outcome_per_group` fails when its file is run alone in the compose container.** It looks for `scripts/` two levels above the test, which is `/scripts` there and does not exist. It passes in a full run only because `test_ledger_gaps.py` has already loaded the module. On `main` at `163a943` too. |


## Deploys that do not happen: queue batch 10 (2026-12-25)

NV-36, Z7 and the script half of NV-37. Report:
`../2026-12-deploy-gaps/REPORT.md`. Fixes `d6657b0`, `de8dab8`, `1de7041`.
**Deployed 2026-12-25** by runs #161 (`51866354998`, push of `cb07704`) and #162 (`51866804756`, push of `91058ad`). *Notes elsewhere in this
file, dated 2026-12-25, that call these three commits "not pushed" or "not
deployed" were true when written.* Earlier state: **Committed 2026-12-25, not
pushed, not deployed.** Their rows are where they
were: Z7 in "Retry/ops batch", NV-36 in "Naive sweep reconcile", OD-1 and OD-2
below. The rows here are what the batch found and did not fix.

Checked before the change, read-only, 2026-12-25: the API and both worker
machines are on `a00c12a`; `a00c12a..c1666cf` touches only `docs/`; Titiler's
live config equals `fly.titiler.toml`. So every app matches the head of run
#160, which is the first base the new step will use.

| Run | Base | Changed paths | Ran and passed | Skipped | Production after |
|---|---|---|---|---|---|
| #161, `51866354998`, 23:47Z to 23:49Z | `c1666cf` (run #160) | 11: workflow, backend, scripts, docs | `changes`, `test` (834 passed), `deploy-api` (v107), `deploy-worker` (v99) | `deploy-titiler`, `test-frontend` | API and both worker machines on `cb07704` |
| #162, `51866804756`, 23:51Z to 23:53Z | `cb07704` (run #161) | `fly.toml`, `fly.worker.toml` | `changes`, `test` (834 passed), `deploy-api` (v108), `deploy-worker` (v100) | `deploy-titiler`, `test-frontend` | API and both worker machines on `91058ad` |

After each run `857274c1e0ee68` was started and not the standby, and
`e7845415f57728` was stopped and still standing by for it. Titiler stayed on
v13. Both `changes` logs read `run list read with: token`.

| # | Status | Where it stands |
|---|---|---|
| DG-1 | **Accepted by the owner as it stands, 2026-12-25.** The owner's reason: deploys go through the workflow only, and a manual run with `force_deploy` restores every app. The comment at the `base` step states that assumption. *Earlier status follows.* **New, open. Named, not fixed. The owner's decision.** *In effect since run #161, 2026-12-25.* | **The workflow knows only what its own runs did.** A `fly deploy` by hand, or "Re-run failed jobs" on an older run, changes production with no new run, and the next push trusts the last green one. Before `de8dab8` a rolled-back API was noticed, because the base came from its `/health`; that is gone. A per-app comparison would notice it for the API and the worker, and for Titiler only with a new stamp, at the cost of `flyctl` and two Fly tokens in `changes`. Until then the remedy is a manual run with `force_deploy`. |
| DG-2 | **Resolved by the commit that adds this note** (`fix(ci): gate the Titiler deploy on the tests`), 2026-12-25. **Committed, not pushed, so not in effect.** The owner did not accept this row once `test_titiler_config.py` was in view. Fixed the way NV-36 was: `test` also runs when the `titiler` output is true, and `deploy-titiler` needs `test`, with no status function. So a push that changes only `fly.titiler.toml` runs the backend suite first, and a failed test now skips the Titiler deploy as well as the other two. Not seen in a real run. *Earlier status follows.* **New, open. Not fixed: outside the batch.** *Unchanged by runs #161 and #162, 2026-12-25.* | **A Titiler config change deploys without tests.** `test_titiler_config.py` guards `fly.titiler.toml`, but a push that changes only that file runs no tests, and `deploy-titiler` does not need `test`. The comment in `fly.titiler.toml` says the test "fails until you do"; in CI it is not run for that push. |
| DG-3 | **Accepted by the owner as it stands, 2026-12-25.** The owner's reason: the manual run is the owner's escape hatch. *Earlier status follows.* **New, open. Not fixed. Not new behaviour.** *The restoring half is in effect since run #161, 2026-12-25; not exercised.* | **A manual run deploys whatever ref it is started on**, and `force_deploy` defaults to true. Since `de8dab8` the next push to main restores every app, because a manual run never gives a base. |
| DG-4 | **Accepted, with the mechanism.** *In effect since run #161, 2026-12-25; not exercised, both runs were green.* | **Any red job makes the next push deploy every app**, including a red `test-frontend`, which gates no deploy. The rule is "the previous run was not fully green", as the owner asked: one conclusion read from one API call, with no list of which jobs matter to keep in step. The cost is a few minutes and one restart of the worker and of Titiler per push while something is red. |
| DG-5 | **Closed 2026-12-25: verified.** Runs #161 and #162 both logged `run list read with: token`, so the workflow token reads the run list with `contents: read` only, and `actions: read` is not needed. The no-token retry was not used. The assumption about a public repository stays: nothing here shows what a private one would return. *Earlier status follows.* **Open until the first push shows it.** | **Not verified: that the workflow token can read the run list.** It has `contents: read` only. The list is public and was read with no token from outside. The step tries the token, then no token; if neither answers, every app deploys, with a warning. The `changes` log names which one answered. If it is `anonymous`, the read depends on a shared runner's unauthenticated rate limit and will sometimes fail into "everything"; `actions: read` would settle it and is the owner's decision. **Assumption:** the repository stays public. The comment at the step says so. |
| DG-6 | **Accepted by the owner as it stands, 2026-12-25.** The owner's reason: `fly image show` before a write covers the second machine. *Earlier status follows.* **New, open. Named, not fixed.** *The gate is in the worker image since run #161, 2026-12-25 (`91058ad` after #162); not run there.* | **The scripts' SHA gate reads one machine.** The worker app has two. A deploy that updates one and not the other leaves them apart, and nothing readable from inside a machine shows the other's image. `fly image show -a plotline-worker` shows both; CLAUDE.md requires it before a write. The module docstring in `app/services/deploy.py` says so. See SL-9 (6). |
| DG-7 | **Accepted by the owner as it stands, 2026-12-25.** The owner's reason: the cancelled run is visible, and the next push deploys everything. *Earlier status follows.* **Open. Not exercised.** *In effect since run #161, 2026-12-25. Runs #161 and #162 did not compete.* | **GitHub does not guarantee run order in a concurrency group** (its documentation: "ordering is not guaranteed"). Covered: a run that starts after a newer run has already run deploys nothing; without that it would put older code over newer, green. Not covered, and not covered before: if the newer run is the one cancelled while waiting, the older one deploys its own commit and main stays ahead until the next push, which then deploys everything. |

## Overlapping deploys: worker outage (2026-12-25)

**Production had no running worker from 04:09:40Z to 04:41:32Z, about 32
minutes.** No work was lost: no timeline request was created in that time,
none was in flight, and the queue was empty (read-only check, 04:42Z). Found
by reading `fly status` after a red run, not by an alert.

Three pushes to `main` inside a minute started three `Deploy` runs at once:

| Run | Commit | Worker release | Result |
|---|---|---|---|
| `51721817222` | `aca8e44` | v93 | Passed. Updated `e2862966b306d8` and started it. |
| `51721897644` | `80430f0` (#29) | v94 | **Failed:** `machine not found` for `e2862966b306d8`. |
| `51721931667` | `852ad57` (#28) | v95 | **Passed.** Replaced `e2862966b306d8` with `857274c1e0ee68`, which it created stopped and accepted as "in a good state". |

Why v95 created it stopped is inferred, not traced: it most likely copied the
state it saw while v93 was still replacing the machine.

**Recovery, by Ryan:** `fly machine start 857274c1e0ee68`. The standby
`e7845415f57728` still watched the deleted machine, so there was no failover
until about 05:02Z. flyctl 0.5.31 ignores `--standby-for`. CI's pinned 0.4.123
still accepts it: `machine update e7845415f57728 --standby-for 857274c1e0ee68`.
Checked after: worker started and answering a Celery ping, standby stopped and
watching `857274c1e0ee68`, both on `852ad57`.

These pushes also deployed queue batch 1 (`d883ed5`, `6aebcde`), which the
next section still calls not deployed. Its predictions are not scored here.
The worker boot to score them against is 04:41:23Z on `857274c1e0ee68`.

| # | Status | Where it stands |
|---|---|---|
| OD-1 | **Resolved:** `6b99e55`, 2026-12-25. *Later (2026-12-25): pushed at `d80822c` and in effect. No two runs have competed since, so it is not exercised yet.* | **Deploy runs could overlap.** NV-38 had named the missing `concurrency` group; the reconcile accepted that row for its migration window, and this half went with it. `deploy.yml` now has one workflow-level group and never cancels a run in progress. GitHub cancels older *waiting* runs, which is safe only while `changes` diffs against the deployed SHA; the comment at the site says so. **Accepted cost:** `test` and `changes` have no `timeout-minutes`, so a hung one now blocks later deploys until someone cancels it. It shows as a waiting run. *Later (2026-12-25, `de8dab8`; committed, not pushed): "safe only while `changes` diffs against the deployed SHA" is replaced.* Cancelling a waiting run is now safe because the run that replaced it finds a cancelled previous run, takes no base and deploys every app. The comment at the site is corrected, and a test runs that trace through the workflow's own steps. The `concurrency` block is unchanged. See DG-7 for run order. *Later, same day: pushed and in effect (runs #161, #162). Still not exercised: #162 was created at 23:51:11Z, after #161 ended at 23:49:25Z.* |
| OD-2 | **Resolved:** `2e7c284`, 2026-12-25. *Later (2026-12-25): pushed at `c007072`, in effect, and passed on its first run.* After the deploy, the job waits up to a minute for a started, non-standby machine on the pushed SHA, and fails without one. It assumes an always-on worker, so SL-9 would have to wake it first; the comment at the site says so. The step was run against six fake `flyctl` answers: it passes a healthy worker, and fails this outage, an old SHA, a standby running alone, missing labels and a `flyctl` error. *Original row follows.* | **`deploy-worker` passes without checking that a worker is running.** The v95 run was green while production had no worker. `deploy-api` got this check in SL-1; the worker has none. OD-1 removes the known cause, not the blind spot. SL-5 is what a visitor would see: a 202 for work nothing is doing. Likely fix: after the deploy, fail unless one non-standby machine is `started` on the pushed SHA. Related: Z7 and NV-37. *Later (2026-12-25, `de8dab8`; committed, not pushed): the step is unchanged and runs whenever `deploy-worker` does. The job's condition lost its manual-run clause; `changes` now sets `worker` for a forced manual run.* *Later, same day: pushed. The step passed on its first attempt in runs #161 and #162, each logging `running <pushed SHA>: 857274c1e0ee68`.* |

- **PREDICTION (CI, push of `6b99e55` and the docs commits):** production is on
  `852ad57`, and the diff touches `backend/tests/`, so this is a full backend
  deploy. `test` (802 passed: 801 + 1 new), `deploy-api` and `deploy-worker`
  pass; `deploy-titiler` and `test-frontend` skip. The worker keeps both
  machine ids: `857274c1e0ee68` started, `e7845415f57728` stopped and still
  watching it.
  *Falsified by:* any other test count, unless more commits are in the push; a
  new worker machine id; no started worker; a changed `standbys` value.
- **OBSERVED (run `51733225798`, push of `d80822c`): confirmed.** `test` (802
  passed), `deploy-api` and `deploy-worker` passed; `deploy-titiler` and
  `test-frontend` skipped. `/health` reports `d80822c`. The worker (v96) kept
  both machine ids: `857274c1e0ee68` is started on `d80822c` and answers a
  Celery ping, and `e7845415f57728` is stopped and still watches it. The
  worker booted at 05:40:02Z, so score batch 1 against that boot, not the
  04:41:23Z one.
- **PREDICTION (OD-1, the next two pushes close together):** the second run
  waits, with no job started, until the first one finishes. *Falsified by:*
  two `Deploy` runs `in_progress` at once. *Not exercised* until it happens.
- **PREDICTION (OD-2, push of `2e7c284`):** a full backend deploy, because the
  diff touches `backend/tests/`. `test` passes 803 (802 + 1 new), and
  `deploy-worker` logs `running <pushed SHA>: 857274c1e0ee68`, most likely on
  the first attempt. **Not verified before the push:** that CI's app-scoped
  token may run `flyctl status`. The query itself was run with flyctl 0.4.123
  under Ryan's login.
  *Falsified by:* `no started worker` on all 12 attempts. If `fly status` then
  shows a started worker on that SHA, the check is wrong and the deploy is
  fine.
- **OBSERVED (run `51734172549`, push of `c007072`): confirmed.** `test`
  passed 803. `deploy-worker` logged `running c007072…: 857274c1e0ee68` on
  the first attempt, so the app-scoped token can run `flyctl status`. The
  failing side has only been seen in the simulation. Both worker machines
  kept their ids and roles. This deploy booted the worker again, at
  05:47:24Z: score batch 1 against that boot, not the earlier ones.

## Dispatch after sleep: queue batch 1 (2026-12-24)

PB-1 and NV-13 from the reconcile's queue. Report:
`../2026-12-dispatch-after-sleep/REPORT.md`. Fixes `d883ed5` and `6aebcde`.
**Committed 2026-12-24, not pushed, not deployed.** *Later (2026-12-25 UTC):
both are deployed, and so is DS-1 (`b39ca74`), at `a00c12a`. The three rows
say how. Notes elsewhere in this file, dated 2026-12-24, that call
`d883ed5`, `6aebcde` or `b39ca74` "not deployed" were true when written.*
Their rows are in the
section above. The rows here are what the batch found and did not fix.

*Later (2026-12-25, about 23:50Z): no timeline request has been created since
2026-12-25T04:10Z. One read-only `SELECT` on the worker machine returned 0
rows. So dispatch has not been exercised in production since batch 1 was
deployed, and neither has DS-1's takeover.*

| # | Status | Where it stands |
|---|---|---|
| DS-1 | **Resolved (`fix(requests): take over a stranded request holding its parcel`, `b39ca74`, 2026-12-24). Deployed 2026-12-25 at `a00c12a`, run `51739153659`.** Read after the run, 06:27Z: `/api/v1/health` reports `a00c12a` (built 06:25:46Z); both worker machines carry `GH_SHA` `a00c12a` (v98); `857274c1e0ee68` is started and is not the standby; the standby `e7845415f57728` is stopped. Not known to be exercised in production: it needs a stranded request, and this file records none. *Earlier deploy state follows.* **On main since 2026-12-24, by the owner's instruction. Not pushed, not deployed.** *Earlier status follows. It was written while the fix was only on its branch.* **Resolved on branch `ds-1-stale-holder` (`fix(requests): take over a stranded request holding its parcel`, `b39ca74`, 2026-12-24). Not on main, not pushed, not deployed.** It lands after batch 1 is deployed and scored, by the owner's instruction. Report: `../2026-12-stale-holder/REPORT.md`. *Earlier status follows.* New, open. Not fixed. Found by this batch's search for the same shape. | **Fix (2026-12-24, branch only).** The lost-race path in `_create_queued_request` now fails a stale holder and inserts once more. Page visits, `maybe_refetch_for_backfill` and the three requeue scripts all create requests there, so one change covers the three sites; no script was edited. `_fail_stranded_request` does the failing: stale is `admission.is_stale`, judged again on the row as read under its lock; open task rows are failed with the request; the status change goes through `update_timeline_request_status`, which keeps SL-4's guard. **The page-visit takeover that already existed now uses the same helper**, so it also fails its task rows. It used to leave them for the janitor (O2's second shape). Of two callers at once, one takes over and both leave with the same new request. **Still true:** nothing fails a stranded request until someone asks for its parcel or a worker boots, so an open tab keeps polling it until then (NV-30, DS-2). With the worker down, a parcel that is asked for again gets a new request every 45 minutes; the cap bounds the total (NV-13). *Original row follows.* **A stranded request keeps its parcel's one in-flight slot, with no age check, unless it is full-scope and someone opens the page.** `_create_queued_request`'s lost-race path returns whatever holds the slot (`_find_inflight_request`), however old. The sweep's NV-13 trace named the backfill case. Staged rows confirmed two more: the three requeue scripts report "skipped, request already in flight" for a request that died hours ago, and a page visit to a parcel whose only request is a stranded scoped backfill gets that dead request back and polls it (NV-30). Read, not staged: `maybe_refetch_for_backfill` drops the parcel's backfill as "another request is in flight". Only a full-scope request is taken over (`get_or_create_timeline_request`). Today only the boot janitor clears the rest. Likely fix, S: in the lost-race path, fail a stale holder and insert once more. Left out because batch 1 lands alone. |
| DS-2 | **Deferred, confirmed by the owner 2026-12-24. The trigger is replaced, because "DS-1 is fixed" is met.** **If SL-9 is built:** close DS-2 as covered, since the janitor then runs at every wake. **If SL-9 is rejected:** build DS-2 the first time the stranded-request query below returns above 0 in production. *Earlier status and trigger follow; they no longer apply.* Deferred. Trigger: the stranded-request query below returns above 0 when the worker's last boot was over 45 minutes earlier; or SL-9 is rejected; or DS-1 is fixed, which touches the same code. | *Later (2026-12-24): the third trigger is reached. DS-1 is fixed on branch `ds-1-stale-holder` (`b39ca74`, not deployed). Looked at again and **still not built; the owner has not confirmed this.** *Later, same day: confirmed. The status column has the new trigger.* Once DS-1 is deployed a stranded request blocks neither the cap nor its parcel. What it still does is read `queued` to a tab that is polling it (NV-30), until a worker boot or the next request for that parcel. An API-side janitor would now clear only that. The first two triggers stand.* **Running the janitor without a worker boot.** The sweep's NV-13 fix had two halves, and this is the second. Not built: with the cap fixed, a stranded row blocks nothing global. What remains is that it reads `queued` until a boot (NV-30) and holds its parcel (DS-1). Under SL-9 every wake is a boot, so the janitor would run often. Run from the API it would add row locks and writes to the search path, for a case with 0 local occurrences and an unknown production count. |
| DS-3 | **Accepted.** | **Each dispatch opens and closes its own Redis connections: 17 commands, against 1 on a warm pool.** Production ran 5 dispatches in 60 days, and after a sleep the pool was never warm. A 200-parcel requeue costs about 3,400 commands, under one cent. If dispatch volume ever reaches thousands a day, hold one connection and replace it by `_MAX_IDLE_S`, as `db.py` does. |

Stranded-request query, read-only, for the checks below:
`SELECT count(*) FROM timeline_requests WHERE status IN ('queued','processing') AND updated_at < now() - interval '45 minutes'`

- **PREDICTION (CI, push of `d883ed5`, `6aebcde` and the docs commits):**
  `test` runs 801 tests (795 + 6 new) and passes. `deploy-api` and
  `deploy-worker` pass, and the boot step prints `live: <pushed SHA>`.
  `deploy-titiler` and `test-frontend` skip. Counts stay 1, 1 and 2.
  *Falsified by:* any other test count, a failed or skipped backend deploy.
- **PREDICTION (PB-1, first new-address search after a long API sleep):**
  search a new address A, wait until `fly logs` shows the API asleep for at
  least 60 minutes, then search a new address B. For B, the API logs
  `Created new timeline request` and `Timeline task dispatched` with the same
  `request_id` **under 1 s apart** (estimate 0.1 to 0.5 s: two TLS
  connections to Upstash). No `Failed to dispatch timeline task`. The worker
  starts the run within 3 s and it ends `complete` or `partial` in under
  60 s. On HEAD the same sequence is the one that hangs.
  *Falsified by:* a gap over 5 s; `Failed to dispatch timeline task` while
  `/api/v1/health` reports Redis connected; B still `queued` after 60 s with
  the worker up. A gap of 1 to 5 s is a deviation, most likely a slow TLS
  handshake, and worth one more run.
  *Added 2026-12-24, before the push, at Ryan's request. The prediction's
  text above is unchanged.*
  - **Caveat.** As written, this prediction passes whether or not PB-1 ever
    happened in production. After the fix nothing holds a connection, so
    search A does nothing. Without the before-run below, a pass means **no
    hang was observed on the new code**. It does not mean PB-1 was fixed in
    production.
  - **After the fix, search A can be skipped.** One new address after at
    least 60 minutes asleep is the whole test.
  - **PREDICTION (PB-1 before the fix, on the deployed SHA; optional):** the
    deployed SHA is `039550b` by SL-8's row; confirm with `fly image show`.
    Same sequence: A, at least 60 minutes asleep, B. A and B must be served
    by one API process: A's `Timeline task dispatched` is in the log, and
    the wake before B shows no boot or migration lines. If PB-1 is real:
    - **API log:** B's `Created new timeline request`, then **no
      `Timeline task dispatched` for that `request_id` for at least 60 s**.
      The search fails in the browser at its 30 s limit. Other requests are
      still answered.
    - **Table:** B's request is `queued`, with `updated_at` equal to
      `created_at`. The worker logs no `received` line for it.
    - **Later (inferred, not timed):** the dispatch ends after about 15
      minutes of awake time, when the kernel gives up on the socket (SL-7's
      figure). Celery then retries on a new connection and the run starts
      late. Checked locally: with the silent socket ended after 8 s, the job
      was sent at 8.02 s. If the API suspends first, B stays `queued`.
    - **Why it is likely:** SL-2's reproduction. After a long sleep the
      same server went silent on a client that did have a timeout
      (`Timeout reading from …upstash.io`).
    - *Falsified by:* B's `Timeline task dispatched` within 5 s of its
      `Created new timeline request`. Then PB-1 does not happen in production
      as simulated, most likely because the client sees the closed
      connection at once, and the fix is hardening, not a repair.
      `Failed to dispatch timeline task` in place of silence is a deviation:
      an error, not a hang.
    - *Not exercised* if it is not run, or if a deploy or cold start came
      between A and B.
    - **Effect on the stranded-request prediction:** B can be left `queued`.
      Take that prediction's pre-push count after B is 45 minutes old and
      expect **1**, not 0, unless the run started late. The deploy's worker
      boot then logs `Janitor swept stranded work` with 1.
    - Each search creates a real parcel: two for this run, one more after
      the fix.
- **PREDICTION (worker, first 10 idle minutes after the deploy):** after
  `ready`, the worker logs nothing: no line with `Connection to broker lost`,
  `Timeout`, `Cannot connect`, `reconnect` or a traceback. Its Redis
  settings are unchanged, so a day without runs sends the same number of
  commands as before the deploy (about 140,000, at 97 a minute).
  *Falsified by:* any such line in the first 10 minutes; a no-run day more
  than 20% above the days before the deploy.
- **PREDICTION (stranded requests):** the query returns **0 before the push**
  (the worker last booted on 2026-12-13T18:30Z and ran the janitor then; one
  killed run since would make it 1). At the deploy the worker logs
  `Janitor found no stranded work`. The query returns **0 again 50 minutes
  after search B**. With a count of 0, NV-13's fix is not exercised in
  production: old and new counts are equal.
  *Falsified by:* `Janitor swept stranded work` at the deploy with a number
  other than the pre-push count; any count above 0 at 50 minutes after B.


### DS-1 on branch `ds-1-stale-holder` (written 2026-12-24, before any push)

The branch is one fix commit, `b39ca74`, and one docs commit on top of main
at `26dd561`. It is to be merged after batch 1 is deployed and scored.

*Later (2026-12-24): the owner changed course. The branch was rebased onto
main at `bd80598` and main was fast-forwarded to it. The fix is on main, not
pushed, not deployed. The predictions below are not to be scored; see the
note at the top of this file.*

*Later (2026-12-25 UTC): pushed and deployed at `a00c12a`, run
`51739153659`. See DS-1's row.*

- **PREDICTION (CI, push of the branch's commits to main):** `test` runs 811
  tests, which is batch 1's 801 plus 10, and passes. If batch 1 ran another
  number N, this is N + 10.
  `test_two_visitors_at_once_share_one_new_request` **runs and is not
  skipped**: CI sets `TEST_POSTGRES_URL`. `deploy-api` and `deploy-worker`
  pass.
  *Falsified by:* any other count; that test skipped or failed.
- **PREDICTION (production, after the deploy):** nothing changes that anyone
  can see, because the stranded-request query is expected to return 0 and
  the deploy's worker boot runs the janitor. **With a count of 0 the fix is
  not exercised in production.** It is exercised only if the query returns
  1 or more between worker boots and that parcel is then asked for again.
  In that case:
  - Opening `/explore/{parcel_id}` for that parcel logs, in the API,
    `Taking over stale in-flight timeline request` with `age_minutes` over
    45 and `tasks_failed`, then `Created new timeline request` for the same
    `parcel_id` within 1 s. The stranded-request query drops by 1.
  - The old request reads `failed` with `Worker never completed the
    request`, and so does every task row under it that was open.
  - A requeue script run over that parcel prints `queued`, not `skipped …
    request already in flight`.
  *Falsified by:* `Lost request-creation race; reusing in-flight request`
  naming a request untouched for over 45 minutes; a 500 on that page; two
  in-flight requests for one parcel (the unique index should make that
  impossible); or the next check returning above 0.
- **PREDICTION (task rows, read-only check after the deploy):**
  `SELECT count(*) FROM timeline_request_tasks t JOIN timeline_requests r ON r.id = t.timeline_request_id WHERE r.status = 'failed' AND r.error_message = 'Worker never completed the request' AND r.completed_at > '<deploy time>' AND t.status IN ('queued','processing')`
  returns **0**, always. Before the fix every takeover left its open task
  rows until the next worker boot. Without the `completed_at` filter the
  count is also expected to be 0, because the janitor has run since.
  *Falsified by:* any count above 0 with the filter. A count above 0
  without it is a finding about the janitor, not about this fix.
- **Not predicted:** how often a takeover has happened.
  `SELECT count(*), max(completed_at) FROM timeline_requests WHERE error_message = 'Worker never completed the request'`
  gives the number to date. I expect it to be small and have no evidence.

## Accepted, with reasons

- **The SAS wait budgets now bound elapsed time, not sleep time.**
  `SIGN_WAIT_BATCH` (60 s) and `SIGN_WAIT_REQUEST` (2 s) keep their values and
  their split; what changed in `70437e6` is that `_sas_get` measures `spent`
  with `time.monotonic()` across the whole loop rather than summing its own
  sleeps. Counting sleep alone was equivalent while only fast 429s were
  retried. It stopped being equivalent the moment a `ReadTimeout` became
  retryable: a timed-out attempt costs `_SIGN_CLIENT_TIMEOUT_S` (10 s) of wall
  clock and no sleep at all, so four of them would have run 40 s on a route
  whose end-to-end budget is ~30 s. The new rule is strictly tighter than the
  old one — elapsed is never less than sleep — and it is what makes "give up
  inside the budget" true rather than nominal. **The assumption it rests on is
  that the signing client's timeout is 10 s**; that is now the named constant
  `_SIGN_CLIENT_TIMEOUT_S` used both to build the client and to state the
  worst case, so the two cannot drift, and the sentence is written at
  `_sas_get`.

- **ArcGIS retries 429 only; a 5xx there is still terminal on the first try.**
  Deliberate scope, not an oversight, and the asymmetry with the signing path
  (which retries 5xx after N1) is recorded rather than assumed away. Two
  reasons to leave it. A property query has one 30 s budget and several
  sibling queries, so a failed one costs a thinner result rather than a lost
  year — the cost that justified N1's 5xx retry does not exist here. And Esri
  documents the 429 and nothing else, so a 5xx retry set would be invented
  rather than sourced. Revisit with R4/R5, which add counties to the same
  client. The reasoning is at `arcgis.py:104-109`, where someone would act on
  it.

- **PC subscription key — lever unavailable.** Microsoft stopped issuing
  accounts/keys when the Hub retired (2024-06; microsoft/PlanetaryComputer#347,
  maintainer comment) and removed the key requirement from every dataset
  (#351). The APIM portal (planetarycomputer.developer.azure-api.net) exposes
  no sign-in and no subscribable product as of 2026-08-28; #464 (Dec 2025)
  asking whether existing keys still work is unanswered. Dropped from the
  retry/ops batch. N1's retry alignment and container-scoped signing
  (3b7b10e) carry the 429 regime. The other documented lever — compute in
  Azure West Europe — does not apply to Fly.
- **M4 ledger, the empty-year cloud probe costs one extra STAC request per
  empty year.** `eo:cloud_cover < 40` rides in the STAC query itself, so a
  year whose every scene is cloudy and a year the satellite never imaged both
  arrive as the same empty list — `absent/all_cloud_filtered` is not
  observable from the response. `timeline._classify_empty_chunk` re-runs the
  year once with the cloud filter dropped and `max_items=1`, only for empty
  years and only for sources carrying a cloud query. **The load-bearing
  assumption is that empty years are rare** — fleet Landsat sits at 43 of 43
  years for most parcels — so this is a handful of requests per run against
  the 55 the run already makes. It is written at the function. If a future
  source has mostly-empty years, this doubles its request count.
- **M4 ledger, `get_task_id` fails soft.** A `task_id` that will not parse as
  a UUID logs a warning and returns `None`, so the fetch continues with no
  ledger rather than raising. A fetch should not die over bookkeeping; the
  cost is that a broken task row makes the ledger silent instead of loud, and
  a source's rows going missing fleet-wide would read as "not swept".
- **M4 ledger, `idx_tty_task` is redundant.** `(task_id)` is a prefix of the
  index `uq_tty_task_group` already creates. It is built as specified; on a
  table projected to grow ~23× faster than its parent it is a small standing
  write cost, and dropping it is a one-line follow-up migration.
- **M2, client identification.** `Fly-Client-IP` takes precedence and Fly's
  proxy overwrites it on every inbound request, so the spoofable
  `X-Forwarded-For` branch is unreachable in production. This makes the
  deployment topology load-bearing, and the assumption is written into
  `rate_limit.py` at the branch itself so nobody has to find this document to
  learn it.
  *Later (2026-11-02): premise verified in production (PROD-PROBES P4,
  `../2026-11-security/VERIFY-SEC-17-19.md`). 121 warmups with unique
  spoofed `Fly-Client-IP` values gave 120 × 204 + 1 × 429 inside one
  window, so Fly overwrites the header. The accept holds.*
- **M9, routing.** Internal `.internal` addressing was implemented and
  reverted in c6213d5 — Fly private DNS is IPv6-only and it broke
  API→Titiler. The doubled public request load is the price of that
  constraint, not an oversight. Recorded next to `API_INTERNAL_URL` in
  `fly.toml` as well as here, because the temptation to "fix" it recurs.
  **Re-triaged 2026-08-22 (security audit SEC-1), accept not reversed.** The
  accept weighed doubled public request load against IPv6-only private DNS.
  Nobody had priced in the third term: with Titiler public *and* stock, the
  public endpoint was an unauthenticated open fetcher — any `url=` fetched
  from inside Plotline's Fly organisation, including `.internal` 6PN
  addresses and the container's own filesystem (URGENT.md). What that
  changes: the routing question is no longer "double load vs. IPv6" but "is
  a shared secret enough". For now it is — `52b0223`'s access token closes
  the open-fetcher half regardless of where the traffic goes, and
  `TITILER_API_DISABLE_MOSAIC` closes the fan-out half — so the accept
  stands with the token as its precondition. The structural fix (Flycast
  IPv4 private addressing, which would not hit the c6213d5 problem) needs
  its own investigation with a hypothesis for why `.internal` failed, and
  is scheduled as the M9 re-open, not done here.
  *Later (2026-11-02): the token precondition is confirmed set (P1, per
  Ryan). It is now also what SEC-18's open VRT half rests on, so losing the
  token re-opens both.*
- **Topology fact (M2, M9, SEC-17), 2026-11-02: Fly's proxy does not
  protect against BadHost.** Fly's proxy forwards malformed Host headers
  unchanged over HTTP/1.1 (`../2026-11-security/VERIFY-SEC-17-19.md`
  P2/P3; HTTP/2 is reset with `PROTOCOL_ERROR`). Fly is not a
  BadHost-compliant reverse proxy; app-level Starlette >= 1.0.1 is the
  only defence. Any future stock image must be checked for Starlette
  version before deploy.
- **M10, worker-ahead-of-schema.** The window is seconds, and closing it means
  serializing two deploy jobs to prevent a failure that has not occurred.
  *Later (2026-12-11): "the window is seconds" stops being true once the API
  sleeps. A deploy to a suspended API leaves it stopped, so the window lasts
  until the next request. See SL-1.* *Later (2026-12-12): SL-1 is fixed, so the
  window is short again and this accept holds.*
  *Later (2026-12-12): "Migrations to date are additive" was removed from this
  entry. `0019` dropped a table. The accept rests on the short window.* *Later
  (2026-12-12): to roll back past a migration, revert the code and keep the
  migration file. Without it the older image stops at boot (NV-38).*
- **M5, worker half.** The sync persist phase stalls sibling coroutines but
  cannot deadlock; at one worker it costs seconds per run.
- **L6, TNM pagination.** The audit never verified that a real quad exceeds
  100 products. Not building against an unverified premise. Still accepted as
  of 2026-08-13, now with the cap-hit warning that would supply the missing
  premise if it ever fires — see T3.
  **Deferred (2026-12-12), no longer accepted.** *The reason is false: two
  production queries reached the 100 cap (T3). Trigger: a missing decade that
  USGS lists.*
- **L10.** Traced and confirmed no credential leak; exposing upstream URLs is
  hygiene, and curated messages cost more than the disclosure is worth.
  *Hygiene, 2026-11-02:* on a malformed Host, Titiler 2.4.0's link `href`s
  expose the machine's private address (`http://172.19.23.170:8000/…`,
  P3 under SEC-17). Not routable from outside; same class as L10;
  accepted.
- **L12, JSON vs JSONB.** Cosmetic; costs a migration and a column rewrite.
  `CensusSnapshot.raw_data` is never queried by content.
- **L12, DC permit layers.** An annual manual chore. The honest mitigation is
  a reminder, not code.
  **Reminder (2026-12-12): the yearly edit is due in January 2027.** The list
  ends at 2026, and nothing warns if it is missed. Add the DC 2027 permit
  layer.

## Deferred, not accepted

- **M3, per-source scope.** The cooldown bounds the cost; it does not fix the
  shape. The open decision is whether scope lives as a `sources` column on
  `TimelineRequest` or is derived per-run from the previous request's task
  rows.
  *Decided and built 2026-08-26 — no longer deferred; see the M3 row above and
  `../2026-08-m3/REPORT.md`.* Shape A: a `sources TEXT[]` column holding
  **declared intent**, not the derived set. The derivation shape (B) was
  rejected on the ground the design investigation found rather than on taste:
  all three candidate shapes leave `_find_reusable_request` and
  `requeue_empty_property.py` reading a scoped request as if it were a full
  one, and B is the only one that stores no intent anywhere to filter on.
  Declared rather than derived because the derived set is 4, 5 or 6 wide
  depending on whether the parcel has a census tract and a county, so it
  cannot express "full scope" as a stable value — and "the parcel's current
  request is the latest full-scope one" is precisely the filter that stops a
  census-only backfill from firing the topo trigger on every page view
  forever.
- **M9, authenticating the Titiler callback.** The rate limits in 56d6647 are
  an interim mitigation, and the batch that added them established that a
  counter is the wrong instrument here: every legitimate call to `/stac`
  arrives from Titiler's single egress IP, so a per-IP limit is one shared
  bucket for all users rather than a per-visitor budget, and 600/min is set
  loose enough not to throttle real tile serving. Properly distinguishing
  Titiler from the public needs a shared secret or a signed callback. The
  routing half stays accepted regardless — this is about who may call the
  endpoint, not where the traffic goes.
  *2026-08-22:* the security audit corrected the premise — it was one
  bucket per snapshot *per IP*, not one shared bucket (SEC-3, fixed in
  `52b0223` by keying on the route template) — and supplied the shared
  secret in the other direction (API→Titiler). The Titiler→API `/stac`
  callback is still unauthenticated; the 600/min limit is now a real
  per-IP bound. Still deferred.
  *2026-08-26, and it is a partial answer rather than a fix:*
  `TimelineRequest.origin` (`user | backfill | heal`, migration 0012) is the
  first thing in the system that records **who asked** for a piece of work. It
  does not touch the Titiler callback — that is a different caller and a
  different endpoint — but it settles the shape of the question this row keeps
  running into. The instrument was missing, not the policy: nothing could
  distinguish a first-time visitor's geocode from a six-year-old Landsat gap
  being retried, so no admission policy could prefer one. With `origin` it can,
  and does (`user_admission_reserve`, default 5, holds slots back from
  `backfill`/`heal`). The same move — record the caller, then let policy read
  it — is what `/stac` needs, and a shared secret is the version of it that
  works across a process boundary. Still deferred.
- **H1's decennial half — the Housing chart still cannot show a decennial
  year.** 6def10c fixed the ACS side of the impossible-combination finding;
  the other side of the same sentence in FINDINGS.md is still true.
  `_DECENNIAL_CONFIGS` (`census.py:27-56`) fetches population and total units
  only, and `HousingChart.tsx:33-37` requires a total *plus* an owner/renter
  split, so 1990/2000/2010/2020 rows are structurally excluded from the chart
  even when fully populated. Confirmed again during the tract-vintage work,
  which is what made it visible: Stapleton's 2010 row exists and carries
  1,773 units, and the chart still will not draw it. The prerequisite is
  verifying occupancy variable names against the live Census API per vintage
  — names drift across decades, the known pattern being P001001 (2000/2010)
  vs P1_001N (2020), and an unavailable variable makes the API reject the
  whole request. Worth doing: it would extend the Housing chart from ~2009
  back to 1990.
  *Corrected 2026-08-26 (`e6afa9b`): the decennial floor is **2000**, not
  1990, and 1990 is not reachable from this API at all
  (`../2026-08-census-decennial/REPORT.md` §2) — so fixing H1's decennial
  half extends the Housing chart back to 2000, and only for the 111 parcels
  decennial 2000 answers for once the tract-width fix is swept; the other 75
  floor at 2010. The row above's "1990/2000/2010/2020 rows are structurally
  excluded" is now "2000/2010/2020". The prerequisite is unchanged and the
  work is still deferred.*
  *Later (2026-12-26): still deferred. The H1 row read as fully resolved
  until this date and now points here (UR-S12). The restyle's owner-occupied
  card does not wait for this work: it uses each parcel's first ACS year
  (UR-Q3). At `e6ebe59`, `_DECENNIAL_CONFIGS` is at `census.py:88` and
  `HousingChart.tsx:33-37` is unchanged.*
- **M7, M8, M5 (autocomplete half), L1, L3, L8 (autocomplete half), L10 hygiene, L12
  Dockerfile.** Real, and larger than a one-liner or touching shared surface.
  See the second audit's triage for the design decision each one turns on.
  *Later (2026-12-25): M5's autocomplete half and L8's autocomplete half are
  fixed by queue batch 3 (`a2f1609`), deployed 2026-12-26T04:55Z as `e9efd6d`.*

## Scheduled

*2026-08-27: the remediation arc (M4 → M3 → ops batch → Z6 → Y7/Y8 → property
outcomes) is closed and scored — last scorecard
`../2026-08-property-outcomes/SCORECARD.md` (014aa1c). The forward sequence
below was decided the same day; it replaces ad-hoc ordering with a stated one
so the reasons aren't only in conversation. Note on labels: "R#" is ambiguous
in this repo — geometry-audit remedies (FINDINGS.md §6) vs SOURCE-LANDSCAPE
recommendations (§1) — never cite a bare R-number below; qualified by
document.** *Later (2026-12-12): the source landscape is
`../../research/SOURCELANDSCAPE202608.md`.*

1. **Imagery normalization** (`docs/adr/0001-imagery-normalization.md`) —
   `scenes` + `parcel_scenes`, four additive steps, each with a prediction
   before it runs. This is the first structural change to the imagery model;
   the NAIP-selector coverage item below and any new imagery source wait on
   it so their waves write against the new shape once instead of twice.
   **2026-08-28: step 1 is DONE, in production. The ADR is Accepted.**
   Migration 0015 is deployed and applied, and the backfill ran once against
   production — 6,661 `scenes` and 12,884 `parcel_scenes`, every predicted
   quantity confirmed, idempotence observed (NORM-1 above,
   `../2026-08-normalization/STEP1-PROD-REPORT.md`). **Steps 2–4 not
   started, and nothing in production reads either new table yet.** Next
   action is step 2 (dual-write in `reconcile_source_snapshots`), which must
   first settle NORM-7 — reconcile by `cog_url` or run the STAC enrichment
   pass over `WHERE provenance = 'mosaic_url'`, or a real catalogue write can
   silently create a second `scenes` row for a tile the backfill already
   synthesized. **2026-08-28, later the same day: the enrichment pass is
   built and has run against the LOCAL database only** — local queue 88 → 0,
   every predicted quantity confirmed (NORM-7). **Production still holds its
   505 unenriched rows.** *(When this was written, migration 0016 was not yet
   deployed; it deployed later the same day, and the production enrichment run
   was then attempted and stopped at its dry-run gate without writing —
   NORM-10.)* **2026-08-28, later still: NORM-10 is fixed and tested LOCALLY
   only (`f2d6cc3`)** — not deployed, production re-run not yet done (no
   production access that session; see NORM-10 and
   `../2026-08-normalization/NORM10-FIX-REPORT.md`). The next actions in
   order are: deploy the fix, re-run the enrichment dry run against
   production, commit a production prediction, execute it once, then step 2.
   **2026-08-28, and this is the last entry in the sequence: all four are done.**
   The fix deployed as `1cc7cb7`, the dry run came back clean, the prediction
   was committed as `f3a31e1`, and `--execute` ran once (`f446c11`). **Production's
   enrichment queue is empty — 0 `mosaic_url` rows, 505 `enriched`, remainder 0,
   no 403-blocked tail** (NORM-7, NORM-10 above). **Step 2 is therefore no
   longer blocked on NORM-7.** The reasoning, stated so a skeptical reader can
   check it: step 2's dual-write inserts a `scenes` row per catalogued item it
   fetches, keyed `(collection, item_id)`. The collision NORM-7 describes needed
   a pre-existing row whose `item_id` was a *candidate* — a string the catalog
   does not use — so the unique constraint could not see the two as the same
   item. Every production `scenes` row now carries an id the catalog actually
   serves, verified by `cog_url` equality against the item's own image asset
   href, so a dual-write insert for that tile hits the unique constraint and is
   an upsert rather than a silent duplicate. There is no remainder to reason
   around: had rows been left 403-blocked, the argument would have been that PC
   will not serve such an item to the dual-write either, so it could not insert
   a colliding row — but that argument is not needed, because the count is 0.
   **What step 2 still owes:** NORM-9 (resolution comes from the source constant,
   not the item's `gsd`) and NORM-11 (that `gsd` carries float noise) are both
   decisions about what the dual-write writes, and both are still open.
   **2026-08-28, later the same day: step 2 is BUILT and SWEPT LOCALLY, and is
   NOT DEPLOYED.** `reconcile_source_snapshots` writes both shapes in one
   transaction; pipeline-written scenes carry `provenance = 'selection'`
   (migration 0017) and a footprint from birth, so the synthesized-candidate
   class cannot grow. Both debts above were paid in the same commit
   (`9526805`): `resolution_m` now comes from the item's `gsd` on **both**
   shapes, rounded to two decimals by one named function. Local sweep of all
   43 parcels: **parity 0 violations in both directions over 3,082 rows**, 0
   duplicate groups, 0 duplicate `(collection, item_id)`, 0 dangling mosaic
   references (NORM-1 above, `../2026-08-normalization/STEP2-REPORT.md`).
   **Next actions, in order: deploy 0017 and the dual-write; then a production
   step-2 sweep with a prediction written before it — and that prediction must
   account for NORM-12, because a production database whose selections are
   current will find most of them unchanged and write far less than its row
   counts suggest.** Two new remainders were opened rather than closed
   silently: NORM-13 (the NAIP resolution fix reaches inserted rows only, and
   that population does not shrink with sweeping) and NORM-14 (atomicity
   covers the reconciler, not the snapshot inserts). **Step 3 is unblocked but
   not started**, and its constraint is unchanged: the six read sites in
   `STEP1-REPORT.md` §7 are untouched and the suite passes with zero changes
   to them.
   **2026-08-29: the next actions named above are DONE. Step 2 is deployed
   (`efa4c63`) and swept over all 189 production parcels**, staged as a
   30-parcel pilot behind a parity gate and then the remaining 159, with a
   prediction committed before each stage and neither edited. It did account
   for NORM-12, and NORM-12 was still an understatement: the sweep changed **7
   selections out of 12,884 groups** and inserted **2** `scenes` rows, while
   parity held at **0 in both directions fleet-wide** with duplicates 0 of both
   kinds and dangling references 0. **Step 2's two debts are deployed but not
   observed** — no NAIP row was inserted, so NORM-9's `gsd` read and NORM-11's
   rounding have still never acted on a production row (NORM-9's row has the
   count). **Three new rows rather than a clean close:** NORM-15 (the churn
   anchor measured Planetary Computer's health, not selection drift, and the
   prediction's volume bands were wrong by ~35× because of it), NORM-16 (G4's
   signing storm did not fire, under favourable conditions, and that is not a
   fix), NORM-17 (the insert path ran exactly twice in production, so
   "deployed and swept" is not fleet-scale insert-path evidence).
   **Step 3 (read cutover) is now unblocked on evidence rather than on
   assertion** — the two shapes were measured in agreement under a live
   production pipeline over every group, with zero upstream failures in the
   window — **and NORM-17 is the qualification its prompt should carry.**
   `../2026-08-normalization/STEP2-PROD-REPORT.md`.
   **2026-08-29, later the same day: step 3 is BUILT and run LOCALLY, and is
   NOT DEPLOYED.** The five serving reads read `parcel_scenes` joined to
   `scenes` and the old ones are deleted — no feature flag, because rollback is
   reverting the deploy. The evidence is a field-by-field parity harness built
   and run while **both** paths were alive: 3,082 rows on each over 45 parcels,
   eleven of twelve fields exactly equal on every row, the old-id/new-id mapping
   a bijection over 12,373 pairs, and 12 divergences of one class. That class is
   **NORM-18**, the only new open finding of substance: the cutover makes one
   copy of an item fact the served one and insert-only makes it the oldest, so
   three local rows change from the item's real NAIP resolution to the pre-fix
   constant. It is 0 rows in production today and will open there the first time
   a NAIP selection changes. **NORM-19** records that every id the API hands out
   is now a `parcel_scenes.id`; **NORM-20** records that four existing tests were
   proving which table their fixture wrote rather than the behaviour.
   **The next action is NOT "deploy HEAD."** The harness needs both paths alive,
   so the production sequence is: deploy `160e7ba`, write a production
   prediction, run `scripts/compare_read_paths.py` read-only inside the machine
   (detached or to a file, NORM-8), score it — expecting NORM-18's production
   population to be **0**, with a nonzero count deciding whether a heal precedes
   the cutover — and only then deploy `b1acf9a`. Step 4 does not run in the same
   batch, and its cooling period is measured with the two instruments this batch
   built: the `imagery_snapshots_read` structlog event (names the caller; cannot
   see an uninstrumented read) and `scripts/snapshot_reads.py` (counts every
   access via `pg_stat_user_tables`; names none). **NORM-17's qualification is
   carried forward unchanged: "cutover verified" is a statement about which
   table the reads come from, and is not evidence that the write path is
   battle-tested at fleet scale.**
   `../2026-08-normalization/STEP3-REPORT.md`.
   **2026-08-29, later the same day: the sequence named above is DONE and STEP
   3 IS DEPLOYED.** It was not "deploy HEAD" and it was not `160e7ba` either:
   CI's script-logging guard rejected the prescribed commit, because the guard
   had only ever run at head where the harness was already deleted (NORM-21),
   so **Deploy A was `c96dbf8`** — that commit plus the logging call, with the
   guard run at the commit. A production prediction was committed before the
   harness ran (`6934770`) and scored after (`18ddb8e`), neither edited. **The
   harness ran read-only inside the API machine, detached to a file per
   NORM-8, 06:17–06:32Z: 189 parcels, 12,884 rows on each path, 52,488
   comparisons, 51,725 id pairs → 12,884 distinct ids each way, and 0
   divergences of every class**, with **NORM-18's `resolution_m` population
   0** as predicted and disclosed-as-not-blind. **Deploy B `18ddb8e`** then
   cut serving over, with `b1acf9a` verified an ancestor of the deployed sha
   and `GH_SHA` matching on all four machines. Smoke: every surface 200 except
   one Landsat tile that 502'd on a cold SAS cache and succeeded on retry
   (NORM-22, not the cutover); **all 141 served ids resolve in `parcel_scenes`
   and 0 in `imagery_snapshots`**; a mosaic parcel's 10 rows matched
   `cardinality(mosaic_scene_ids)` exactly.
   **Step 4's cooling period is RUNNING, t0 = 2026-08-29T06:41:47.270470Z**,
   with the `pg_stat_user_tables` baseline committed as
   `../2026-08-normalization/reads-t0.json` rather than left on an ephemeral
   `/tmp`. From t0 the only legitimate reader of `imagery_snapshots` is
   `reconcile_source_snapshots.existing_rows`; **step 4 needs a closing
   reading of both instruments** — the counters say how many accesses
   happened, the `imagery_snapshots_read` event says how many were the
   reconciler, and the difference is the population. No timeline request ran
   during the deploy session, so that event is **unobserved, not absent**.
   **The next action is NOT step 4.** It is the **snapshot-enrichment heal** —
   NORM-18's item-fact refresh, NORM-13's `scenes` arm and NORM-7's footprint
   backlog, as **one pass** — scheduled ahead of step 4 because all three
   write the same rows and because step 4 drops the table that still holds the
   second copy of every item fact. **NORM-17's qualification is carried
   forward unchanged: "cutover verified" is a statement about which table the
   reads come from, and is not evidence that the write path is battle-tested
   at fleet scale.** `../2026-08-normalization/STEP3-PROD-REPORT.md`.
   *2026-08-29, later: **the heal is BUILT and has RUN against the LOCAL
   database. It has NOT run in production, and that is the next action.**
   `scripts/enrich_snapshot_scenes.py` (`24b7e48`) took the local queue —
   `provenance = 'snapshot' AND footprint IS NULL AND source <> 'usgs_topo'`
   — from **1,031 to 0**: every footprint an `ST_Polygon`, none equal to its
   own bbox, 93 NAIP resolutions corrected off NORM-9's constant, 0 unmatched,
   0 errors, and a re-run that fetches nothing. Resume was exercised for real
   (SIGKILL mid-run, 600 committed, 431 resumed, 0 written twice) and the
   detached launch's exit code was **read from a `.rc` file** rather than
   inferred, which is `STEP3-PROD-REPORT.md` F3's rule paying off. **Three
   things the production session must not inherit:** NORM-23 — the six
   forbidden NAIP items now return 200, so Appendix C is no longer a floor for
   the unmatched remainder and the production prediction must derive its own;
   the production topo count, which is unmeasured here and is subtracted from
   the 6,156-row queue; and the 404 gate, which never met real data locally
   (>10, or any 404 outside `sentinel-2-l2a`, stops the run). **`usgs_topo`
   footprints stay unhealed everywhere** — no PC item exists for them, so ADR
   rule 4 is true for naip/landsat/sentinel2 and still false for topo.
   `../2026-08-normalization/SNAPSHOT-ENRICH-LOCAL-REPORT.md`;
   prediction, committed before the run and scored after:
   `.../PREDICTION-SNAPSHOT-ENRICH.md`.*
   *2026-08-29, 20:39:20Z: **the snapshot-enrichment heal is DONE in
   production and NORM-31's two-row footprint heal with it. Step 4 is still
   NOT the next action, and the cooling evidence does NOT yet support
   drafting it.** The closing reading was finally taken with the fixed
   instrument — `scripts/snapshot_reads.py` at `92ecf19`, exit `0`,
   `stats_reset` `None` at both ends so the deltas are comparable — and
   committed as `../2026-08-normalization/reads-t2.json`. **Cooling span
   t0 `06:41:47.270470Z` → t2 `20:39:20.439155Z` = 13 h 57 m 33 s.**
   **The counters, differenced against t0:** `imagery_snapshots`
   `idx_scan` **+0**, `idx_tup_fetch` **+0**, `n_tup_ins/upd/del`
   **0 / 0 / 0**, `seq_scan` **+15** with `seq_tup_read` +193,260 —
   193,260 ÷ 12,884 = **exactly 15 whole-table scans, no partial ones**.
   Meanwhile `scenes` took +5,558 index scans and `parcel_scenes` +1,684 in
   the same window, so reads were happening and **none of them went to
   `imagery_snapshots` through an index**. The only application reader left,
   `reconcile_source_snapshots.existing_rows`
   (`backend/app/services/imagery.py:1577`), filters `WHERE parcel_id = …
   AND source = …` against `idx_imagery_parcel_date`; three independent
   signals say it never ran — `idx_scan` +0, zero row modifications, and
   `max(parcel_scenes.selected_at)` still `2026-08-29 04:41:26+00`, which is
   *before* t0. The +15 sequential scans are the shape
   `count(*) FROM imagery_snapshots` makes and are consistent with this
   arc's own pre-run/post-run probes, **which is an explanation and not an
   attribution: no artifact names each of the fifteen.** **The
   `imagery_snapshots_read` half contributes almost nothing and is stated as
   a floor:** `fly logs --no-tail` serves a capped 100-line page, the API's
   spanning `20:28:52Z → 20:39:53Z` (≈11 minutes, the machine's whole life
   since the deploy), with **0** occurrences — a floor of zero over eleven
   minutes of a fourteen-hour window. The counters carried this reading; the
   log did not. **Why the verdict is "not yet", and the span is not the
   reason:** the window contains **no reconciler traffic at all**, so it
   cannot separate "the reconciler is the only reader" from "nothing read
   anything". Fourteen hours of an idle fleet is a weaker statement than it
   looks. **What would support drafting step 4:** (1) a span containing real
   fleet traffic — at least one 189-parcel reconcile sweep, or enough
   timeline requests to exercise every source — with
   `imagery_snapshots.idx_scan` moving only by the reconciler's own pulls and
   its row modifications accounted for one by one; (2) log coverage that is a
   span rather than a capped page, captured from inside the machines or a
   drain so the event count is a count; (3) a seq-scan story that is
   attributed rather than explained, which means the audit probes stop
   issuing bare `count(*)` against the table or issue it from a named logged
   path; and then (4) at least seven days with (1) and (2) holding.
   **Step 4 was not started.** `../2026-08-normalization/NORM31-PROD-REPORT.md`
   §6.*
2. **Census tabular ingest** — ACS5/decennial + TIGER tracts, replacing
   `tract_for`. Retires the `4ce1822` vintage-map stopgap (Racebrook-class
   gaps), returns 1990 via NHGIS, and gives AA2's mailing-city-vs-jurisdiction
   question a spatial answer instead of a string-parse one.
3. **MCP server v1** — **five** read-only tools on the normalized schema, plus
   a `parcel_story` prompt. *(Corrected 2026-09-11: this line said "four". The
   approved design is `describe_coverage`, `lookup_parcel` (address or lat/lon),
   `get_imagery_years`, `get_property_history`, `get_demographics`.)* AA4
   (a city-level geocode is not a parcel) is a design input to `lookup_parcel`,
   not an afterthought bolted on after the tool ships. Premises verified
   2026-09-11: `../2026-09-mcp-preflight/PREFLIGHT.md`, rows PF1-PF6 above.
4. **G8** — measure first (the 70.3% Q4 baseline is already on record,
   `../2026-08-ops-batch/SWEEP-SCORECARD.md` §9), then the remedy, then its
   sweep. Ordered after normalization so the wave writes `parcel_scenes`
   rather than the model being retired under it.
5. **Gap-fill imagery** — NYC 1924/1951 historic orthos and Landsat MSS
   1972–84 (`../../research/SOURCELANDSCAPE202608.md` §1, its R1/R2),
   ingested as scenes on the new model.

Cut line if timing tightens: after normalization, ship the MCP server and
defer census ingest — the MCP server does not depend on the census pass.

**Backlog, none blocking:**

- CI diff base = older of the API-health SHA and the worker's
  `fly image show` SHA (the fix for the 2026-08-27 worker-lag row).
  *Later (2026-12-25): not built. Z7 was fixed another way (`de8dab8`).*
- `.venv` named-volume compose fix.
- CHECK-predicate assertion in the Postgres migration test.
- Cupertino/AA4 decision (gate at geocode, flag, or delete the row).
  *Later (2026-12-25): gated at geocode (`db5a6ed`, deployed 2026-12-26T04:30Z as `1c65be3`).
  What is left is the 31 existing rows (SP-2).*
  *Later (2026-12-26): the 31 are deleted (AA4).*
- Per-dataset census scope.
- AA2's structured-city source (Photon's `city`, then TIGER places).
- AA3 street-name matching (full normalized street line to adapters).
- AA6 decision: a full-scope requeue of the 32 property-requeued parcels
  (prediction first), or a change to which request's task rows the page
  reads. AA5's 157 no-adapter rows are cosmetic and converge under any
  full-scope run.
- Photon 429 handling + the L8 remainder.
- Prediction baselines come from a stated query at writing time, not a prior
  document's table (see the property SCORECARD's Denver 9-vs-11 mismatch).

**Portfolio, alongside:** migration-lock post (three steps from publishing),
"instrument the silences" post (chat opened), scorecard-methodology LinkedIn
post, Summary-table re-tally.

- **R1, test coverage for the NAIP mosaic selector. HIGH PRIORITY.**
  `select_naip_items`' greedy viewport branch (`stac.py:772-865`) is the only
  path production takes and has **no test coverage at all**; the two existing
  tests call it without a viewport and exercise the legacy path instead
  (`test_stac.py:82, 98`). Two things make this the highest-priority coverage
  gap rather than one item on a list. First, it is the most intricate function
  in the codebase and it carries a documented approximation — "remaining
  uncovered" viewport is tracked as a single rectangle when the true residual
  is a union (`stac.py:821-825`) — that has never been exercised against a case
  where it fails. Second, it already produced a user-visible defect: G1, the
  all-New-Jersey 2023 mosaic served for a Midtown Manhattan address, and two of
  those cards were still live in production as of 2026-08-12.

  **The minimum set, and why each case exists:**
  1. *Single covering tile* — one tile fully containing the viewport returns a
     group of one, and does not consume a second slot.
  2. *Two-tile mosaic* — a viewport straddling two quads returns both, primary
     first, and the primary is the larger-overlap tile.
  3. *The mid-summer tie-break* — two tiles with identical overlap area select
     the one nearer DOY 196.
  4. *`max_tiles_per_year` is respected* — four candidate tiles, none reaching
     the coverage target, return exactly three.
  5. *`coverage_target` short-circuits* — tiles that reach 95 % at two stop at
     two even when a third would add area.
  6. *A zero-gain candidate does not get appended* — `gain <= 0` with a
     non-empty selection breaks (`stac.py:816-817`).
  7. *Degenerate viewport* — zero or negative area falls back to the legacy
     single-tile pick (`stac.py:773-776`).
  8. *Tiles with a missing or malformed `bbox`* — taken and terminated
     (`stac.py:805-808`), scored at zero area (`:791-792`).
  9. **The approximation's failure case.** Construct a year whose true residual
     is an L-shape, so the largest-residual-rectangle heuristic
     (`stac.py:846-863`) picks a rectangle that discards genuinely uncovered
     viewport, and assert the *observed* behaviour rather than the desired one.
     Whether the result is acceptable is a product judgement; the test's job is
     to make the approximation's cost visible instead of latent.

  Case 9 is the one that would have caught the shape of G1, and it is the one
  most likely to be skipped as awkward. It should be written first. The
  suppression gate (`filter_groups_containing_point`) already has tests
  (`test_stac.py:1692, 1703`) and does not need more — the gap is upstream of it.
  *Later (2026-12-12): not only untested, wrong. It double-counts overlap and
  stops at three tiles. 56 of 368 local cards miss over 5% of the view. Queue
  batch 6.*
  *Later (2026-12-26): built (`ade7431`), on branch `batch-5-6-imagery`, not
  deployed. The nine cases are written. Cases 4 and 9 assert the correct
  result, not the one this entry asked to be observed.*

- **M4, per-year failure persistence.** No longer deferred design — it is the
  next piece of real work. Four production occurrences (see the M4 row) have
  now produced the same permanent gap under a `complete` task — (1) attributed
  to Planetary Computer SAS signing, (3) and (4) lost against `api.census.gov`,
  and (2)'s cause not established — and the response to each has been a
  hand-written heal script. The recurring chore is the argument: `revalidate_landsat.py`,
  `requeue_empty_property.py`, `heal_tract_vintage_gaps.py` and now
  `requeue_parcels.py` all exist because a task cannot say which years it
  failed to fetch. *(`heal_tract_vintage_gaps.py` is historical from
  2026-08-26 — deleted in `b7c9cbb`, see Y5.)* The open design question is where per-year outcomes live —
  a column on `timeline_request_tasks`, or a per-year row — and it should be
  answered against what backfill needs to read, not what is cheapest to write.
  **First case where the ledger's `absent` outcome would have saved real work,
  2026-08-25:** O6's nine-parcel 2015 shortfall took a production read plus 18
  archive queries to tell "searched, nothing cleared 40 % cloud" from "the
  fetch failed" — a distinction a persisted per-year `absent` outcome would
  have carried in the row itself (`../2026-08-s2-year/LOGGING-FIX.md` §4).

  **Built 2026-08-25, `0814d7e` + `ef2d0a2` — the design question is answered
  and the instrumentation half is done.** A per-year *table*
  (`timeline_task_years`), not a JSONB column: the test harness is SQLite with
  neither `jsonb_each` nor GIN, the codebase has never queried JSON by content
  anywhere, and every consumer is a set query across parcels or runs
  (`../2026-08-m4-design/INVESTIGATION.md` §4, §9). What remains scheduled is
  **M3**, the half that acts on it — `maybe_refetch_for_backfill` still
  triggers on three all-or-nothing task-status probes, still has no imagery
  trigger at all, and still produces an untargeted full-pipeline re-run. Until
  it reads the ledger, the ledger is a record nothing consumes. Committed, not
  deployed as of 2026-08-25.
  *Closed (2026-12-12): `0814d7e` and `ae740cf`.*

- **Census tract ingest with a real spatial join.** Not previously written
  down anywhere in this record — added 2026-08-25 because a stopgap now
  depends on it. Today a parcel's tract comes from one geocoder call at the
  current vintage (`geocoder.py:25,28`), stored as a string on the parcel, and
  every historical year is resolved by asking the Census geocoder again at
  another vintage (`census.py:107-116`, `timeline.py:976-1003`). That is four
  network round-trips per census fetch to answer a question a TIGER tract
  table and a `ST_Contains` would answer locally, and it makes the fetch
  depend on an upstream that has already been observed to time out (N2).
  Ingesting TIGER tract geometry per vintage retires:

  - **`4ce1822`'s vintage map** (the Connecticut fix above) — a spatial join
    against per-vintage geometry needs no `(dataset, year) → vintage` table to
    maintain, and no one has to remember to add a row when a new ACS year is
    queried. **`4ce1822` is explicitly a stopgap on those terms**, and it will
    go quietly wrong the first time a year is added to `ACS5_YEARS` without a
    matching vintage entry: the year falls back to the stored tract and, for
    any state that changes county-equivalents again, silently loses the year
    the way Connecticut just did. A test that fails on an unmapped year would
    narrow that, and is not written.
  - **The tract-code width guessing** the decennial 2000 finding below would
    otherwise require: the ingest carries each vintage's own codes.
  - **The geocoder as a runtime dependency of the census path**, which is what
    makes a geocoder outage cost historical years today (mitigated, not
    removed, by the stored-tract fallback at `timeline.py:989-997`).

  Not scheduled against a date, and no design exists yet. The open questions
  are which vintages to hold (1990 and 2000 tract geometry exist in TIGER but
  the API has no 1990 decennial data to join to — see below), and whether the
  join runs at geocode time or per request.

- ~~**Retry/ops batch.**~~ **Built 2026-08-27, deployed 2026-08-27T18:29Z at
  `7807c4d`, and scored the same day by a 189-parcel sweep
  (`../2026-08-ops-batch/SWEEP-SCORECARD.md`) — every retry site shipped
  unexercised.** `70437e6` → `6daf621`. N1 5xx retry alignment, N2 census retry, ArcGIS 429
  branch, Socrata 404 collapse; `prd-tnm` was already allowlisted by `52b0223`
  and needed verification and a route-level test, not an allowlist edit. See
  the "Retry/ops batch" section above and `../2026-08-ops-batch/REPORT.md`.
  Two new open rows came out of it (Z3, Z4) and one orphaned research item now
  has a row (Z5). **The sweep added a third row (Z6, the geocoder vintage
  lookup's missing retry) and falsified one prediction (P-5); Z6 itself was
  resolved same-day (`4275908`) once its blast radius was swept at zero
  — see the Z6 row.**

- **Y7 + Y8 migration (`deployed_sha` on requests; `updated_at` on census
  snapshots).** Decided 2026-08-27; see the Y7 and Y8 rows above. Scheduled
  after the retry/ops batch. **Built same day — moved out of Scheduled, see
  the Y7/Y8/Y9 rows above.**

## To investigate

- **`2f1b332e` (Racebrook Road, Orange CT) asks the wrong tract vintage, and
  the ledger now shows it.** From the first M4 sweep
  (`../2026-08-m4-ledger/HEAL-SCORECARD.md` §11.1): every census year this
  parcel is missing recorded `absent`/`api_no_data` with detail *"empty
  response for tract `09170157100`"* — acs5 2009, acs5 2021, decennial 1990,
  2000, 2020 — while acs5 2012/2015/2018 and decennial 2010 all succeeded
  against tract **`09009157100`**. acs5 2023 succeeds against `09170157100`.
  `09009` is New Haven County; `09170` is the Greater New Haven Planning
  Region that replaced it in Connecticut's 2022 county-to-planning-region
  change. **The open question is not whether the years failed — they did not
  fail, the API returned empty — but whether asking `09170` for a 2020/2021
  vintage is the right question.** Fleet-wide this is the only parcel of 184
  missing decennial 2020 and the only one missing acs5 2021, so the tract
  choice is the only thing distinguishing it. `scripts/heal_tract_vintage_gaps.py`
  already exists for this shape and has not been evaluated against it.
  *(Historical from 2026-08-26: that script is deleted, `b7c9cbb`. It was
  evaluated first — see the paragraph below — and could not see this parcel
  anyway. Its replacement for this shape is `requeue_parcels.py
  --from-ledger`.)* This
  supersedes M4 occurrence (4)'s "nothing in the system can say whether those
  years re-failed or were never published"; the system now says.

  **Answered and fixed in code, 2026-08-25 (`4ce1822`; committed, not
  deployed, and the requeue has not run).** `../2026-08-racebrook/REPORT.md`.
  Asking `09170` for a 2020/2021 vintage is **not** the right question, and
  the API says so unambiguously: across all ten of this parcel's
  `(dataset, year)` pairs, exactly one of `09009157100` / `09170157100`
  answers and never both. `09009` answers for acs5 2009-2021 and for
  decennial 2010 **and 2020**; `09170` answers only from ACS 2022 on. The
  Census geocoder draws the same boundary — the point resolves to `09009157100`
  at `Census2010_Current`, `Census2020_Current` and `ACS2021_Current`, and to
  `09170157100` at `ACS2022_Current` and `ACS2023_Current` — which is why the
  fix is a vintage map and not a Connecticut rule. Two corrections to what is
  written above, recorded rather than rewritten: **(a)** `09170` is the
  **South Central Connecticut Planning Region**, not the "Greater New Haven
  Planning Region" (Census name, from `2022/acs/acs5`
  `get=NAME&for=county:*&in=state:09`) — the same misnaming is in the frozen
  `../2026-08-m4-ledger/HEAL-SCORECARD.md` §11.1 and stays there; **(b)**
  `scripts/heal_tract_vintage_gaps.py` (deleted 2026-08-26, `b7c9cbb`; this
  evaluation is what it was worth) has now been evaluated against it and
  **cannot see this parcel**: its selection needs a missing 2012/2015/2018
  (`:39`, `:43`, `:77-79`) and those are precisely the years Racebrook already
  has, so it would correctly report nothing to do. Three of the five years are
  recovered by the fix; decennial 1990 and 2000 are the two separate defects
  below.

  **Closed, 2026-08-26.** The requeue ran under the deployed SHA
  (`4330833`) and is scored in full in `../2026-08-racebrook/REPORT.md` §10:
  acs5 2009, acs5 2021 and decennial 2020 all recovered at `09009157100`
  with the exact predicted population and housing figures, the ledger and
  imagery matched the prediction row for row, and zero churn or anomalies
  appeared. This entry is answered; see M4 occurrence (4) above for the
  scorecard. Decennial 1990 and 2000 remain open under their own entries
  below — this closure does not touch them.

- **`_DECENNIAL_CONFIGS[1990]` points at an endpoint that has never existed,
  and the ledger has been recording it as data absence.** `census.py:49-55`
  fetches `https://api.census.gov/data/1990/dec/sf1`, which returns a Tomcat
  **404** for every tract in every state; `api.census.gov/data/1990.json` lists
  37 datasets for the 1990 vintage (CPS, CBP, PEP, SIPP) and **no `dec/*` at
  all**. `_request` maps 404 → `None` → `{}` → `absent`/`api_no_data`
  (`census.py:289-295`, `timeline.py:1069-1076`), so an endpoint error has been
  arriving in the ledger as "the API has no data for this tract". This is the
  complete explanation of the M4 sweep's *decennial 1990 is `absent` on all 184
  parcels* — the sharpest reading available of that measurement, and it says
  the fleet-wide uniformity was never about the tracts. **Unfixed and not
  attempted here:** the remedy is either dropping 1990 from `DECENNIAL_YEARS`
  or sourcing it elsewhere (the 1990 STF files exist outside the API), and
  which one is a product call. Whichever it is, an endpoint 404 and a tract
  with no data should stop being the same ledger row. Evidence:
  `../2026-08-racebrook/REPORT.md` §4.3.

  **Fixed in code 2026-08-26 (`e6afa9b`); committed, not deployed, and no
  sweep has run under it.** `../2026-08-census-decennial/REPORT.md` §2, §5.
  Two things were established beyond the earlier reading, and one correction:
  the entry above says *37 datasets*, and the discovery endpoint says **36**
  — a small number, corrected here rather than rewritten above. The stronger
  evidence is that `api.census.gov/data.json` itself, all **1,798** datasets,
  carries `dec/*` at vintages **2000, 2010 and 2020 only**; the 1990 absence
  is a property of the API's own catalogue, not of one path 404ing. Both
  halves of the remedy landed: 1990 is out of `DECENNIAL_YEARS` and
  `_DECENNIAL_CONFIGS` (so the impossible group stops being recorded — 186
  fewer `absent` rows per sweep), and the endpoint-error-as-absence collapse
  is closed — a 4xx/5xx now raises `CensusHttpStatusError` and lands as
  `failed`/`http_<status>` with the dataset path in `detail`. Where 1990
  lives is written at the config site: NHGIS or `www2.census.gov/census_1990/`,
  a download, so it returns with the census tabular ingest under Scheduled
  and not by re-adding a config. **The product claim is a separate open item**
  — see the user-facing 1990 copy entry below. Prediction for the first sweep
  carrying this: `../2026-08-m4-ledger/PREDICTION.md` P7, P10.

- **`2000/dec/sf1` addresses Connecticut tracts with four characters, and we
  always send six.** `for=tract:*&in=state:09 county:009` on that dataset
  returns `0000`, `1201`, `1202`, `1251`, … — no two-digit suffix. Our
  `157100` 204s; **`1571` returns 200** (`P001001` = 2207, `H001001` = 891).
  The same query against Denver (`state:08 county:031`) returns six-character
  codes, so the width is not uniform across states in that dataset and
  `parse_tract_fips`'s single six-character form cannot be right for both.
  This is at least part of the M4 sweep's *decennial 2000 `absent` on 137 of
  184 parcels*, which has been read as genuine absence. **Unfixed:** deriving
  a width per state from a wildcard probe is a design decision, not a patch,
  and the structural answer is the tract ingest below. **Measured on two
  counties only** — whether the width varies by state, by county, or by
  something else is unestablished. Evidence:
  `../2026-08-racebrook/REPORT.md` §4.2, §9.

  **Measured, and fixed in code 2026-08-26 (`e6afa9b`); committed, not
  deployed.** `../2026-08-census-decennial/REPORT.md` §1. The entry above
  reads this as a Connecticut width quirk of unknown breadth; it is neither
  Connecticut-specific nor a width that varies by state. **The rule is
  mechanical:** `2000/dec/sf1` addresses a tract by its basic code plus a
  *real* suffix — four characters when the tract has no suffix, six when it
  does — while 2010 and 2020 pad every code to six, which is the form a
  parcel stores. Denver's six-character codes and Connecticut's four-character
  ones are the same rule seen from two counties whose tracts happen to differ
  in whether they carry suffixes. Verified against the dataset's own tract
  inventory: **3,088 tracts, 8 counties, 8 states — no six-character code
  ends in `00`, and no four-character code padded with `00` collides with a
  six-character one.** So dropping a trailing `00` re-encodes the same tract;
  it is not a per-state guess and not a fallback to a parent.

  **Blast radius, from the ledger, all 186 parcels:** `ok` 47 / `absent` 139,
  and the split against the stored tract is perfect in both directions —
  every `ok` parcel's tract does *not* end in `00`, every one of the 80 that
  does reads `absent`, across 27 states. Asked live under the four-character
  form, **64 of those 80 answer 200**; the other 16 are listed by tract in
  §1.5. The 59 `absent` tracts that do not end in `00` are a different thing
  — a real suffix that did not exist in 2000 — and the fix deliberately
  cannot reach them, because trimming a real suffix would substitute a
  coarser geography and label it with the parcel's tract.

  **The fix is per-dataset and in one place:** a `trim_empty_tract_suffix`
  flag on the 2000 config entry, applied by `_tract_for_dataset` in
  `census.py`. Racebrook (`09170157100`) **stays absent and is the only
  parcel in the fleet expected to** — its stored county is a planning region,
  decennial 2000 has no `_GEOGRAPHY_VINTAGES` entry, and adding one is a
  separate change with its own fleet-wide behaviour (recorded under To
  investigate below). Prediction: `../2026-08-m4-ledger/PREDICTION.md` P8.

  **Healed fleet-wide, 2026-08-27 — `../2026-08-m3/HEAL-3-decennial-2000.md`.**
  One `requeue_parcels.py --from-ledger --sources census_decennial
  --include-absent-api` run against `5f3aa7d`, 139 parcels, exit 0.
  `census_snapshots` `decennial`/`2000` went **48 → 111**; the ledger's latest
  `2000` outcomes are now `ok` 111 / `absent` 76. **All 63 gained rows are on
  tracts ending `00`, and the 76 that stayed absent are 60 real-suffix tracts
  plus exactly the 16 §1.5 named — no other tract in either set.** The blast
  radius above is therefore confirmed in both directions from production, and
  the "64 of those 80 answer 200" figure can drop its UNVERIFIED marker: 63 of
  79 answered, the missing one being `6563dedf`, whose tract also ends `00` and
  which a full-scope ride-along healed 13 minutes before the sweep. Racebrook
  (`09170157100`) stayed absent and was, as this entry predicted, the only
  parcel expected to. **What this does not close:** the 76 permanent absences
  are indistinguishable in the ledger from a request that has since been fixed,
  so every future `--include-absent-api` run re-selects them — Y7 below.

- **Every user-facing "1990" claim is now false, and the copy batch has not
  run.** Recorded 2026-08-26 with the census decennial fix (`e6afa9b`). The
  decennial floor in production is **2000 for 111 parcels and 2010 for the
  other 75** once the fix is deployed and swept; 1990 has never held a single
  row in `census_snapshots` and cannot until the census tabular ingest lands.
  Inventoried with file:line and **deliberately not edited** — the copy batch
  is separate, as the NAIP 2003→2010 correction was:
  `README.md:81` ("Nationwide, **1990–2023**"), `README.md:205` ("the 1990
  data may represent a much larger geographic area"), `README.md:207` ("A
  median income of $40,000 in 1990" — median income is an ACS variable the
  decennial config never requested, so this one is doubly false),
  `README.md:17` and `README.md:28` ("Census demographic data across **four
  decades**" — three), and `scripts/seed_featured.py:59` (the Green Valley
  Ranch blurb, same count). Checked and clean: all frontend copy (no
  year-range or decade-count claim anywhere in `frontend/src`),
  `DEVELOPMENT.md`, and the MCP tool-description draft, which is not
  committed. **One deploy-state fact worth carrying into the copy batch:**
  production's `featured_locations` Green Valley Ranch row does *not* contain
  the seed script's "four decades" sentence — the deployed text is the older
  NAIP-only copy, so the false claim is in the script and would reach
  production the next time it is run. The only 1990s claim live in production
  is Hudson Yards' *"Landsat imagery from the 1990s"*, which is true.
  `census.py`'s own docstring said "Decennial Census (1990–2020)" and was
  corrected in `e6afa9b` — it is the code's claim, not product copy. Evidence:
  `../2026-08-census-decennial/REPORT.md` §3.

  **Resolved, this commit, 2026-08-26.** All six lines corrected to the true
  floor (decennial 2000, ACS5 2009); before/after and the re-verified prod
  comparison are `../2026-08-census-decennial/REPORT.md` §10. Prod's
  `green-valley-ranch` blurb still carries the older NAIP-only text, not
  the script's now-fixed sentence — confirmed unchanged and not reconciled,
  per §10. Guard added: `test_readme_decennial_floor_matches_config` in
  `backend/tests/test_census.py`, delete-the-fix verified against the
  pre-edit README.

- **`socrata.py` reads a 404 as "this county has no records" — the same
  collapse the census fix just closed, one path over.** Found 2026-08-26 by
  grepping for the shape while splitting the census reason
  (`../2026-08-census-decennial/REPORT.md` §4). `socrata.py:73-78` maps a 404
  to `return []`, and a 404 on a Socrata resource means the dataset id is
  wrong or the resource was removed — a failure — not an empty result set.
  Every other outbound client was checked and is clean: TNM
  (`usgs_topo.py:106`) raises for status and the task ends `failed`, `arcgis`
  and `ckan` raise on non-200, `stac.py:1120-1127` treats a `>= 400` as a
  broken asset and keeps the status. **Unfixed and lower-stakes than the
  census one for a structural reason: the property path has no ledger source**
  — the M4 sweep's sources are `census_*`, `landsat`, `sentinel2`, `naip`,
  `topo` — so nothing is recording the wrong answer, and nothing would read a
  right one either. Fixing it properly means deciding what the property path
  records, which is M3-adjacent work, not a patch. Recorded because an
  undocumented live instance of a shape we just spent a batch closing is
  exactly what norm 3 is for.
  *Closed (2026-12-12): `2c3f468`.*

- **Decennial 2000 has no geocoder vintage, and whether it should is
  unanswered.** Recorded 2026-08-26. `_GEOGRAPHY_VINTAGES` maps eight
  (dataset, year) pairs; decennial 2000 is not one, because its geography
  predates `Census2010_Current`, the geocoder's oldest vintage. That costs
  2000 **only** where the stored county-equivalent is not the one the 2000
  vintage answers under, which today is exactly one parcel — `2f1b332e`,
  Racebrook, whose stored county is a planning region and which therefore
  stays `absent` for 2000 even with the tract width fixed. Mapping decennial
  2000 to `Census2010_Current` would recover it, and the argument is the same
  one already accepted for acs5 2009 in `4ce1822`: the 2010 tract is strictly
  closer to 2000 geography than the 2020 one, a redistricted parcel gets the
  same 204 it gets today, so it is never worse and can only add rows. **Not
  done** — it is a fleet-wide behaviour change (three more geocoder calls per
  fetch and a different tract asked for 186 parcels) to recover one parcel,
  and it was outside the brief that found it. Whoever does it should predict
  the fleet effect first, the way the acs5 2009 ride-along was not.
  *Later (2026-12-12): locally 10 of 12 parcels with a result have no 2000
  data, not one (FV-8).*

- **A Connecticut parcel's `county` is now a planning-region name, and the
  property adapters have never seen one.** The geocoder writes
  `parcels.county = "South Central Connecticut"` for `2f1b332e` (production,
  2026-08-25), because that is the county-equivalent `BASENAME` the current
  vintage returns (`geocoder.py:352`). `get_adapter_for_county` matches on
  that string, so any future Connecticut adapter has to be keyed to planning
  regions, and `SUPPORTED_COUNTIES.md` will disagree with what the geocoder
  produces for the state. No adapter exists for Connecticut today, so nothing
  is broken now; recorded because the first one written will be written
  against the wrong key otherwise.

- **A served NAIP card is built from a tile the point-coverage gate rejects.**
  `e513188c` serves an `imagery_snapshots` row for NAIP 2023
  (`nj_m_4007309_sw_18_030_20230820_20231019`, created 2026-05-23), and the
  2026-08-26 sweep recorded that same group `suppressed` /
  `naip_no_point_coverage` naming that same item id — *"selected tiles do not
  contain the parcel"*. The gate (`14b59af`) refuses to **write** such a row;
  it does not remove one already written, and reconciliation leaves suppressed
  groups alone by the same rule that protects absent ones. So the gate has
  positively identified a served card as not covering its parcel and the card
  is still served. **One instance fleet-wide** — the other eight `suppressed`
  rows (`1754635c` ×5, `8d9ee137` ×3) have no served snapshot for their
  groups. Evidence: `../2026-08-m4-ledger/HEAL-SCORECARD.md` §5, §13.1.
  *Closed (2026-12-12): healed 2026-08-27 (G1).*

- **A total `/featured` outage renders as a healthy landing page — M11's shape,
  on the flagship surface.** `FeaturedCards.tsx:129-130` is
  `apiLocations && apiLocations.length > 0 ? apiLocations : PLACEHOLDER_CARDS`,
  and the component destructures only `data` from `useQuery` (`:110-114`) — no
  `isLoading`, no `isError`, no `status`. Loading, fetch failure and
  `{"locations": []}` therefore collapse into one branch: `data` is `undefined`
  both before the query resolves and after it fails, and `[]` when the response
  is empty. **The six fallback cards are not skeletons.** They carry real
  editorial names and blurbs (`:20-22`), render through the identical card JSX
  as live data with no dimming or shimmer (`:147-185`), and each is wrapped in
  `<Link to={`/featured/${card.slug}`}>` (`:154-155`) whose six slugs are
  byte-identical to the six real seeded slugs — verified 2026-08-24 against a
  captured `/featured` payload (`frontend/src/test/fixtures/featured-list.ts`).
  On a 5xx the client throws (`api/featured.ts:119-125` →
  `api/client.ts:38-46`), `retry: 1` (`main.tsx:12`) gives two attempts, and
  then the page sits on placeholders **permanently with no error indication
  anywhere**. The failure surfaces only one click later and on a different
  page: `FeaturedRedirectPage.tsx:45-60` for the 5xx, `:26-43` (404) for the
  unseeded case — which is also the only place the two are distinguishable.
  **The empty-response fallback is deliberate and documented** (`:3-4`, "falls
  back to static placeholders if the API returns nothing (e.g. before
  seeding)"); the failure case silently inherited it, because `apiLocations &&`
  cannot tell "returned nothing" from "failed to return". This is the same
  class as the M11 row above (Medium, `Resolved (256ed32)`, which fixed
  `ParcelInfo.tsx` and `DemographicsPanel.tsx`) — the landing page was not in
  that sweep's scope. **Not fixed, deliberately: recorded before acting**, and
  the fix is a product decision, not a mechanical one. Splitting the branch is
  two lines, but *what* an outage should show — stale placeholders with a
  banner, an empty state, or the cards suppressed — is a call about the
  flagship page that belongs to Ryan. Observed by code reading, not by
  reproducing an outage; nothing was fixed or changed in `FeaturedCards.tsx`.
  **Accepted (2026-12-12).** *The fallback cards are true and their links
  report the outage.*

- **Adams County property returns empty, every time.** The single Adams parcel
  has run five property tasks across two months — two of them after the H4
  fix shipped — and every one reported `complete` with `items_found: 0`.
  `property_events` for Adams holds zero rows, ever. H4's fix only fails a
  task when *all* queries fail, so a silently-empty adapter is
  indistinguishable from a genuinely empty result, and the database cannot
  tell them apart no matter what is queried. **This needs a ten-minute manual
  check against the county's portal before any code is written** — the answer
  determines whether this is an adapter bug, a retired endpoint, or a parcel
  with genuinely no records. Santa Clara is weaker but similar: two parcels,
  one event between them. Ops audit MEDIUM-3.

  *2026-08-27, narrowed by the retry/ops batch without any code — and the
  narrowing is the answer to half the question. Production now shows **8**
  Adams property tasks, every one `complete` with `items_found: 0`. Adams runs
  exactly **one** query, through `query_feature_service`, and **every** non-200
  from that client already raised `ArcGISError` before this batch, a 429
  included. One query, one failure, `all_queries_failed`, task `failed`. No
  Adams task has ever been `failed`. **Therefore no Adams query has ever
  errored: the portal answered 200.** So this was never a swallowed error, and
  the remaining possibilities are two, not three — the feature service returns
  zero features for that WHERE clause, or it returns rows the address matcher
  rejects (Z4 above). The manual portal check is still owed and is now a
  narrower question: does Eye On Adams return features for this address at
  all? The batch predicts Adams stays `complete:0`
  (`../2026-08-ops-batch/PREDICTION.md` P-7) — it changes nothing here, and
  saying so before the run is the point. Santa Clara is on CKAN, which never
  collapsed a status either; 16 of its 23 tasks are `complete:0` and this
  batch does not move them.*

  **CLOSED as a data question, 2026-08-27 — this is a jurisdiction gap, not
  an adapter bug, and it is confirmed twice from two independent directions.**

  *(1) Portal check, run 2026-08-27 — the ten-minute check this row has been
  asking for since the ops audit.* The exact pattern the adapter sends returns
  **`count=3`** against the county layer, so **the WHERE clause is correct**
  and the "does `CombinedAddress` hold this address in this form" candidate is
  dead. Eye On Adams's Emerson St coverage runs house numbers **5600–8371** —
  the unincorporated pocket south of roughly 84th Ave — returned ascending
  with **no `exceededTransferLimit`**, so the list is complete rather than
  truncated. **12804 Emerson is on the 128th Ave block, inside Thornton, which
  issues its own permits.** The county layer is not missing this property's
  records; it was never the authority for them.

  *(2) The scoring sweep, 2026-08-27 — `../2026-08-ops-batch/SWEEP-SCORECARD.md`
  §5.* P-7 confirmed: the task ran, completed, `items_found: 0`. The chain is
  in the worker log — `ArcGIS Feature Service query` on
  `Building_Permits_Eye_On_Adams/FeatureServer/0` with
  `where: upper(CombinedAddress) LIKE '12804 %EMERSON%'`, then
  `ArcGIS response rows: 0`, then `Property events filtered raw_count: 0
  matched_count: 0`. **`raw_count=0` is exactly what the portal check
  predicts**: a correct query against a layer whose jurisdiction excludes the
  address. The two observations were made independently and agree.

  **Nothing is owed on the portal.** All three of the previous paragraph's
  candidates are resolved: the clause is right, the list is complete, and the
  parcel's permits exist — in Thornton.

  **What is owed is code, and it is a new shape: a municipality coverage
  gate.** The adapter needs `covers(city)` at the adapter level, so an address
  inside a home-rule municipality the county layer does not serve resolves to
  the existing **skipped / not-covered** task state rather than to
  `complete:0`. This is the same distinction H4 and Z2 drew one level down —
  "we did not ask" is not "we asked and there is nothing" — and Adams is the
  first case where the boundary is jurisdictional rather than technical.
  Denver and DC are city-counties and so cannot show it; any future
  county adapter over a metro with incorporated municipalities can.

  **Z4 is not the explanation here and no longer cites Adams.** It stays open
  for the other counties, where the sweep did prove it real (DC returned
  `raw_count 1 → matched 0` on one task).

  **Two notes that survive this closure.** Eye On Adams is **2011-onward and
  status-filtered**, so even a covered address gets a partial permit history
  from it — a coverage limit, not a bug, and one nothing currently records.
  And **which `street_name` form the pipeline passes is still unanswered**:
  this parcel's query went out as `%EMERSON%` with no suffix, which happened
  not to matter here because the jurisdiction excluded it anyway. That
  question applies to **Denver and DC**, whose non-zero results could be
  thinner than they look for the same reason, and it is not closed by
  anything above.

  *Santa Clara, re-checked in the same sweep: 7 parcels, 2 with events (2
  items between them), 5 `complete:0`, zero CKAN errors across 21 queries —
  P-9 confirmed, unmoved, as predicted.*

  **Resolved-observed, deployed `fbdc2f7` 2026-08-27T23:17Z, scored
  `../2026-08-property-outcomes/SCORECARD.md` P-1/P-2 (2026-08-27T23:48Z).**
  A 32-parcel targeted requeue (`--sources property`) fired the gate live
  for the first time: the Adams parcel and four Palo Alto/Mountain View
  Santa Clara parcels resolved `skipped`/`coverage='not_covered'`/
  `queries_run=0`; both San Jose parcels stayed `covered`; **the pinned
  weak spot fired exactly as predicted** — Cupertino's city-level geocode
  (`city_from_address` returns `None`) resolved `covered` and ran 3 queries
  against nothing, `rows_returned=0`. See AA2 below for that annotation.
  Zero falsifiers triggered across all five checked conditions (SCORECARD
  §9). `CountyAdapter.covers(city)` defaults to True
  (Denver, DC and NYC are city-counties or a borough and have nothing to gate
  on); Adams denies a list of mailing cities, Santa Clara allows San Jose
  only. An address that fails the gate resolves to `skipped` with
  `coverage='not_covered'`, `items_found` NULL and **zero queries run** — the
  same "we did not ask" state the no-adapter skip already had, one level down,
  now distinguished from it by `coverage` (`no_adapter` vs `not_covered`).

  *2026-09-11: those five `not_covered` rows are on the requeue's
  property-scoped requests, which the page never serves. All five pages still
  read the pre-0014 `complete` row, showing "0 items" and no
  `NotCoveredBanner`. The gate's code is right, but its result is not what the
  pages show. See AA6.*

  **The rule's sources, and one that turned out not to be one.** The prompt
  expected the county layer's definition query to carry the jurisdiction; read
  2026-08-27, `Building_Permits_Eye_On_Adams/FeatureServer/0?f=json` has a
  null `definitionExpression` and a `definitionQuery` that filters
  `ApplicationStatus` only — **no jurisdiction at all**. So the rule is
  derived from what the layer holds: the portal check above, plus a fresh
  house-number sample taken for this batch (2026-08-27, HURON / YORK /
  WASHINGTON / EMERSON, 4,013 house numbers spanning 741–16610, **zero**
  anywhere in 9000–13600 — the Thornton/Northglenn/Federal Heights band).
  DENVER and BRIGHTON are deliberately *not* denied: `8601 EMERSON CT, DENVER,
  CO, 80229` and `16610 YORK ST, BRIGHTON, CO, 80602` both geocode to Adams
  County and the layer holds records for both, so denying on mailing city
  alone would have lost them. **Santa Clara's "weaker but similar" note is
  closed by the same gate**: four of its seven parcels (three Palo Alto, one
  Mountain View) become `not_covered` at the next run; the Cupertino parcel
  does not, and `PREDICTION.md` P-2 says so before the run and explains why.

  **Two things this does not fix.** Eye On Adams's 2011-onward,
  status-filtered coverage is still unrecorded — `coverage='covered'` says the
  county is the authority, not that its feed is complete. And the
  `street_name` question the paragraph above left open is now answered and
  filed as **AA3**: no adapter ever receives a suffix at all, so the ST/STREET
  framing was the wrong one. `../2026-08-property-outcomes/REPORT.md` §5, §7.
- **Incidental, from the same finding:** the 2026-08-11 incident parcel
  recorded `property complete:0` during the burst window while its five Denver
  peers hold 10–33 events each. Suggestive, not conclusive.
- **A task row carries an error message its own timestamps predate — and no
  code path can produce that.** Local dev DB, task
  `39e83483-9e9b-40ed-abbb-28e20eb95b80` (request
  `377e9f11-efb0-416b-94f3-7ce1ea11e125`, parcel `70a496c7`): `error_message`
  is `All Denver County property queries failed`, a string that enters the
  tree only at 256ed32 (2026-08-03, `timeline.py:840`), while its
  `started_at`/`completed_at` read 2026-03-26 and the parent request's
  `updated_at` reads 2026-05-23. The second failed property row
  (`71448f76`, 2026-08-03 20:57) is entirely self-consistent, so this is a
  one-off, not a pattern. **The code read is done** (see the Notes entry
  below): every writer of `timeline_request_tasks.status`/`error_message`
  also sets `completed_at` in the same statement, so no path leaves the
  timestamp stale while rewriting the message. If a path *did* exist it
  would mean task timestamps cannot be trusted to describe the outcome they
  sit next to — which is why this is written down rather than dismissed.
  What is left is not a code question but a provenance one: whether this row
  was hand-edited in psql during development, which is the likeliest
  explanation and would make it dev-only noise. **Do not build a fix on this
  row.** Anyone tempted to should first confirm the anomaly reproduces
  somewhere other than one developer's long-lived volume.

- **The ledger recorded its first production `failed` rows — 34 of them, six
  hours after the baseline said zero — and today's backfill cannot reach
  either parcel.** Found 2026-08-26 while gathering prod numbers for the M3
  design investigation (`../2026-08-m3-design/INVESTIGATION.md` §8.3).
  `BASELINE-failed.txt` (03:07Z, SHA `3a86dd69`) reads *"No ledger rows
  match"* and P4 was confirmed at zero `failed` fleet-wide; by ~10:00Z there
  are 34, all `read_timeout`, on two parcels created the same morning.
  (1) **`09f35468`** (New York County NY, created 08:04:56Z): `landsat/1994`
  `failed`/`read_timeout` under a `landsat` task that reads `complete` with
  `items_found` 42, request `complete`. One silently lost year — the M4 shape
  exactly. (2) **`6563dedf`** (Crawford County MI, created 09:14:34Z): **16
  contiguous Landsat years (1984-1999) and all 17 NAIP years (2010-2026)
  failed**, task rows `naip` **failed** / `sentinel2` **failed** / `landsat`
  `complete` (27 items) / `usgs_topo` `complete` / `census` `complete` /
  `property` `skipped`, **request `complete`**, and the parcel serves **27
  Landsat, 0 NAIP, 0 Sentinel-2** snapshots. **Neither is reachable by any
  self-running code path.** Walk `maybe_refetch_for_backfill`
  (`imagery.py:347-471`) against `6563dedf`: the census task exists and is
  `complete` (no trigger); `get_adapter_for_county('Crawford')` is `None`, so
  trigger 4 short-circuits and the `skipped` property task is never consulted
  (no trigger); a `usgs_topo` task row exists, and that check tests row
  absence only (no trigger). `needs_refetch` stays false on every page view,
  forever. `revalidate_landsat.py` would not find it by selection either —
  its predicate is parcels *holding* Landsat rows, and this one holds 27.
  **Three things this establishes.** (a) The instrument works: before the
  ledger, `09f35468` was undetectable and `6563dedf` was "a parcel with no
  NAIP, cause unknown" — the same sentence occurrence (4) took an
  investigation to answer. (b) The M4 row's "zero `failed` rows fleet-wide"
  was true as measured at 03:07Z and is **not edited**; this is the later
  measurement. (c) It is M3's sharpest acceptance case — a live parcel whose
  page shows no aerial imagery at all, with two `failed` task rows and 33
  `failed` ledger rows naming exactly which years to re-ask for. Whether the
  timeouts were a single upstream burst (both parcels are within 70 minutes of
  each other) or a per-parcel condition is unestablished; the logs for
  08:00-09:20Z were not read. **`6563dedf` healed, 2026-08-27 —
  `../2026-08-m3/HEAL-2-crawford.md`, scoring `../2026-08-m3/PREDICTION.md`
  P3.** Two explicit-exception writes against deployed SHA `5f3aa7d`: a
  `--from-ledger` requeue recovered all 33 `failed` groups on the first
  re-attempt (16 Landsat `ok`, 6 NAIP `ok`, 11 NAIP `absent`/`no_scenes`,
  zero re-failures), then a full-scope requeue gave Sentinel-2 its
  first-ever ledger rows (12/12 `ok` — see Y2's addendum). The parcel now
  reads `complete` and serves 43 Landsat, 6 NAIP, 12 Sentinel-2, 3 topo, 9
  census rows; no cross-source regression. **`09f35468` (New York County
  NY) is untouched and remains unfixed** — it was not in scope for this
  batch and needs its own requeue.

  **Both parcels re-checked by the retry/ops scoring sweep, 2026-08-27 —
  `../2026-08-ops-batch/SWEEP-SCORECARD.md` §4.** `6563dedf`'s 33 groups were
  all re-attempted under the new code and **none re-failed**: 16 Landsat `ok`,
  6 NAIP `ok`, 11 NAIP `absent`/`no_scenes` — group for group the same 22/11
  partition heal 2 produced a day earlier. The 11 absences are therefore
  stable rather than intermittent, which is what "real absence" was supposed
  to mean and had not been re-tested. **`09f35468` landsat 1994 is now fixed,
  and by a plain re-run rather than by anything in the batch.** It came back
  `ok` with a new snapshot row (`LT05_L2SP_013032_19941028_02_T1`,
  1994-10-28), against an explicit prediction that it would not heal
  (`../2026-08-ops-batch/PREDICTION.md` P-5, **falsified** — the guess was
  recorded so the outcome could not be read backwards, and the guess was
  wrong). No retry ran on this parcel; the mechanism is the Crawford-era one,
  a whole second task run. **The ledger now holds zero `failed` rows
  fleet-wide** — the first time that has been true since 2026-08-26 03:07Z,
  and this time it is a measurement over 16,691 recorded triples rather than
  over an empty table. The open question this row raised — single upstream
  burst or per-parcel condition — is now answered in favour of the burst: two
  parcels 70 minutes apart, both fully recovered on re-attempt, nothing
  recurring in a 189-parcel sweep.
- **UR-S8: does the panel say "No census or property records found for this
  address." when nothing was asked?** Reproduce it
  (`DemographicsPanel.tsx:119-121`, both requests disabled and no task status
  known). Owner's triage, 2026-12-26. The row, and its link to NV-31, are in
  "UI restyle investigation (2026-12-25)".
  *Closed 2026-12-26, second round, by the owner: nothing to investigate
  separately. This is NV-31 ("Naive sweep reconcile"), fixed in batch 8, and
  that batch's regression test is the reproduction. See NV-31.*
- **UR-S6: does each imagery list call make upstream signing requests, or
  only reuse cached tokens?** The list signs `cog_url` and
  `additional_cog_urls` on every call (`api/v1/imagery.py:218-237`), and the
  frontend reads neither. Owner's triage, 2026-12-26. The row is in "UI
  restyle investigation (2026-12-25)".

## Notes for future readers

- **Heal invocations via `fly ssh console -C` write their stdout to the ssh
  session, not to `fly logs`. Capture the invocation's stdout to a file in
  addition to both log streams (HEAL-3 §2).**
- **A deploy is two apps. `/api/v1/health` reports one of them.** Check
  `fly image show -a plotline-worker` before any sweep or heal (Z7).
  *Later (2026-12-25): still do. `--require-sha` now reads the worker, but
  only the machine the script is on (DG-6).*
- **`partial` is terminal and serving. It is not an error state, and the day
  something renders it as one is the day this note exists for.** A `partial`
  timeline request finished, at least one source failed, and at least one did
  not — a Crawford County parcel showing Landsat and topo while NAIP and
  Sentinel-2 both timed out. There is a timeline on the page; it has a hole in
  it. Everywhere that used to ask `status === "complete"` before unblocking a
  dependent query or stopping a poll now asks `isTimelineDelivered` or
  `isTimelineTerminal` (`frontend/src/utils/timelineStatus.ts`), and the two
  places that render an error — `ParcelInfo.tsx`'s "Timeline failed" line and
  `Timeline.tsx`'s "We couldn't build the timeline" block — deliberately still
  test `=== "failed"` and must keep doing so. Which sources failed is on the
  **task** rows, which is where `ParcelInfo`'s `unavailableSources` already
  reads it from. **`partial` deliberately carries no `error_message`**: both
  renderers of that field are gated on `failed` today, so setting one would be
  invisible now and one refactor away from becoming a red banner over a working
  timeline. The worker logs the failed source list instead. Two failure modes
  are worth naming because neither is loud: a `partial` request that is not
  treated as terminal polls forever, and a `partial` request that is not
  treated as delivered leaves demographics and property events permanently
  disabled on a page that is otherwise fine.
- **Declared scope is intent; eligibility is fact; the worker intersects
  them.** `TimelineRequest.sources` on a full run names all six sources even
  for a parcel with no county, and the worker still runs no property task. It
  is tempting to "fix" that by writing the derived set instead — don't: the
  derived set is 4, 5 or 6 wide depending on the parcel, so it cannot express
  "full scope" as a stable value, and `_find_reusable_request`'s
  `cardinality(sources) = 6` filter is what stops a scoped backfill from
  becoming the parcel's current request and firing the topo trigger on every
  page view forever. The same reasoning is why `normalize_sources` dedupes and
  sorts at the one write site: cardinality is only a sound test for full scope
  if the array cannot hold a duplicate.
- **`dd99cee`'s advisory lock silently rolled back every migration that ran
  under it; `0011` was the first.** An audit fix introduced a silent failure
  of the thing it protected — the second time (O1 was the first). Both were
  found only by measuring production against what the fix claimed, and in
  both cases the fix's own logging said it was working. The general lesson is
  in the X1 remedy rather than in the diagnosis: the runner now reads back
  what it just wrote, on a connection that cannot see its own uncommitted
  work, and refuses to exit 0 if the two disagree.
- **The M4 ledger starts at deploy and carries no history.**
  `timeline_task_years` has no backfill and cannot have one — the outcomes it
  records were never written down anywhere, which is the finding. A parcel
  last fetched before deploy has zero rows. **Absence from
  `scripts/ledger_gaps.py` output means "not yet swept", not "healthy",** and
  it stays that way until every parcel has been swept once. That is also why
  `revalidate_landsat.py` and `heal_tract_vintage_gaps.py` are not deleted
  even though the ledger subsumes their selection logic: a ledger-driven
  selection would miss every parcel the sweep has not reached.
  *Updated 2026-08-26: the fleet has since been swept once — zero parcels have
  no ledger rows — so the premise of that last sentence no longer holds, and
  `heal_tract_vintage_gaps.py` is deleted (`b7c9cbb`, Y5). The caveat itself
  stands unchanged for any parcel added after a sweep, and it is why
  `revalidate_landsat.py` keeps its fleet-wide sweep: "re-run everything under
  the new code" is not a ledger query and never will be.*
- **The ledger deliberately references no snapshot row**, and that is a
  decision, not an omission. `docs/adr/0001-imagery-normalization.md` rule 1:
  ledger rows carry `(task_id, source, group_key, outcome)` and the served row
  for a group is looked up by `(parcel_id, source, group_key)` at read time.
  That decoupling is what lets the normalization pass replace
  `imagery_snapshots` with `scenes` + `parcel_scenes` without touching this
  table. **Do not add a `snapshot_id` column, even as a nullable
  convenience.** Rule 2 of the same ADR makes `group_key` the shared
  encoding — it is defined once in `services/imagery.py` beside
  `SELECTION_SCOPES`, and `parcel_scenes.group_key` is meant to speak it too.
- **A rename can turn a mocked test into a live one, and the suite has no
  network guard.** Found 2026-08-25 while wiring the ledger: the topo path
  moved from `search_usgs_topo` to `search_usgs_topo_products`, and three
  tests in `test_timeline.py` that patched the old name began making real
  requests to `tnmaccess.nationalmap.gov` — HTTP 200, 152 KB, row-cap warning
  and all — while still passing. They now patch what the code calls. Nothing
  in the harness would have caught it; `-p no:cacheprovider` style network
  blocking is not configured. Worth a `socket`-blocking conftest hook if this
  recurs. **Resolved:** 794af9f, 2026-08-26 — `pytest-socket` with
  `--disable-socket --allow-hosts=127.0.0.1,localhost,::1` added to
  `backend/pyproject.toml`; full suite re-run clean under the guard (532
  passed under CI env), delete-the-fix confirmed on one of the three named
  tests (live-passes without the guard, blocked-fails with it), and a sweep
  of all 72 `patch`/`monkeypatch.setattr` module-path targets in `tests/`
  found none stale. See `docs/audits/2026-08-test-network-guard/REPORT.md`.
  Every "N passing" count reported before this commit may include live-
  network passes the guard would now catch.
- **M9 reads as an oversight; it isn't.** See the accept rationale above —
  c6213d5 predates the audit by three months.
- **L12's URL-normalization item cites no file.** The code is
  `config.py:83-89`, duplicated verbatim in `alembic/env.py:36-42`. Both
  copies miss `ssl=True` capitalization.
- **H4 is resolved, but bare excepts are not gone.** The adapters are clean;
  the pattern persists in the caller — `timeline.py:196, 400, 501, 650, 997,
  1000, 1024`, `imagery.py:603`, `preview_renderer.py:103`.
- **Test coverage.** `maybe_refetch_for_backfill` gained two cases via 256ed32
  and two more with the cooldown; its full decision table is still not
  covered.
- **FINDINGS.md's Redis caching claim is stale, and that document is frozen.**
  The first audit recorded "SAS tokens are cached for 10 minutes (tokens last
  ~30 minutes). stac.py handles signing gracefully — if signing fails, falls
  back to unsigned URL" (`../2026-05-first-audit/FINDINGS.md:132`). Three of
  its clauses are now false. (1) The TTL is **1200 s**, not 600
  (`_SAS_CACHE_TTL`, `stac.py:183`). (2) `sas:{url}` is no longer the sole key
  and no longer the blob path's key at all — blob hrefs sign with a
  container-scoped token cached under `sas-token:{account}/{container}` on a
  TTL derived from the token's own `se` (`stac.py:450, 491-508, 547-550`), and
  **four** other key families share the instance: `stac:{snapshot_id}` (3600 s,
  `api/imagery.py:739, 768`), `autocomplete:{q}` (300 s, `api/geocode.py:34,
  52, 147-151`), `ratelimit:{path}:{ip}` (`rate_limit.py:59, 67-70`), and
  Redis's separate role as the Celery broker and result backend
  (`celery_app.py:39-44`). *Later (2026-12-26): the first of the four is
  `stac:{scene_key}` since `efb7d96` (NV-07), committed on branch
  `batch-4-tiles` and not deployed.* *Later, same day: deployed as `3a2ba2c`.* (3) The unsigned-URL fallback is gone from every
  site — that is O1. **`../2026-08-source-inventory/INVENTORY.md`, "Caching
  ledger", is the correction of record**, including its list of what is cached
  nowhere. FINDINGS.md stays frozen and unedited, under the same rule that
  governs the Build Log.
- **The census upsert did not refresh `tract_fips`.** Found while triaging the
  phantom net-loss flag (`docs/audits/2026-08-geometry-audit/CENSUS_TRIAGE.md`
  §4), not by either audit. `demographics.py` refreshed all eleven demographic
  columns and `raw_data` on conflict but left `tract_fips` at its first-written
  value, so a re-run resolving a different ancestor tract for a year would
  overwrite the numbers while keeping the old tract's label. **Fixed in
  386f3e3**, with a regression test for the changed-tract case
  (`test_census.py::test_upsert_relabels_when_tract_changes`); the pre-existing
  idempotency test passed the same tract twice and never reached it. No
  existing row is mislabeled — see that commit message for why the pre-fix code
  paths cannot have produced one, and why no query can prove it directly.
  Unrelated to M4: no new occurrence data came out of the triage.
- **A frontend test harness exists as of 1a8bb3c (2026-08-24).** Vitest +
  @testing-library/react + jsdom, run with `npm test` in `frontend/`; the
  suite is 17 tests across `HousingChart`, `DemographicsPanel`, `ParcelInfo`,
  `useAddressAutocomplete`, `SearchInput`, `SearchBar` and the types contract
  test (15 at 1a8bb3c; L8's fix converted three `it.fails` into guards and
  added `SearchBar.test.tsx`). CI runs
  it as the `test-frontend` job behind a `frontend/**` path filter.
  **Blocking as a signal from the commit carrying this note**
  (`continue-on-error` removed): a red run is visible on the PR and has to be
  dealt with. The L8 clear-before-resolve tests landing in `07b55e0` met the
  first of the two old triggers, so **the 2026-09-30 backstop is retired** — it
  has been acted on.
  **This gates no deploy, by design.** The job is deliberately absent from
  every deploy job's `needs`, because the frontend ships through the Cloudflare
  Pages GitHub integration, which watches the repo directly and never reads an
  Actions result — adding it to `needs` would change what a red run looks like
  without stopping a byte from reaching production. A real gate is **deferred
  to its own pass**: move the Pages deploy into a `deploy-frontend` job behind
  `needs: [changes, test-frontend]` driven by `wrangler pages deploy`, and
  disconnect the Pages GitHub integration. That pass has to re-create preview
  deploys and add a Pages API token, which is why it is not this one. The
  rejected cheaper alternative — `npm ci && npm test` inside the Pages build
  command — puts the gate in dashboard config where no review sees it. Full
  trade-off in report `05-…` under `docs/audits/2026-08-frontend-tests/`.
- **A gating CI will block L8's own fix, and that is intended.** Vitest counts
  an `it.fails` test whose body throws as a *pass* — the suite is green and
  exits 0 today with four such tests in it (H1's decennial half, and L8's
  three). When the underlying bug is fixed, those tests report "Expect test to
  fail" and the run exits non-zero. `test-frontend` is blocking as of the
  commit carrying this note, so the commit that fixes L8 — or H1's decennial
  half — turns CI red until the same commit removes the corresponding `.fails`
  marker and converts the test into an ordinary regression guard. Written down
  because a fixer who does not know this reads a red CI on a correct fix as a
  broken test. Measured, not assumed: `npm test` exits **0** with all four
  `it.fails` tests present (15 passed), and **1** when an ordinary assertion is
  broken. **Observed, 2026-08-24 — confirmed:** the L8 fix commit removed its
  three markers in the same batch, exactly as predicted here, and `npm test`
  exits 0 with 17 passed. The prediction's mechanism was also re-measured
  against the fix: with `clearOnSettle` reverted to a synchronous clear, the
  suite reports **3 failed | 2 passed** plus two unhandled rejections, so the
  three tests do bite on the real defect and the empty rejection handler is
  load-bearing rather than decorative. Fixtures under `frontend/src/test/fixtures/` are real captured API
  payloads with provenance headers (endpoint, parcel, capture date, backend
  SHA), never objects built from the TypeScript types — DEVELOPMENT.md records
  what hand-built input cost the backend suite.
- **Fixture provenance is a correctness property, not bookkeeping — the first
  version of these tests got it wrong.** 7a273fd shipped a
  `demographics`/`events` pair captured from a fresh geocode *before its census
  task ran*, and paired it with a hand-typed `censusStatus="complete"`. The
  payloads were real; the combination was not. That parcel's census task in
  fact completed with **7** items and property with **9**, so the state under
  test — "completed, and there is genuinely nothing here" — was never the state
  captured. Corrected in the commit carrying this note: the complete-with-zero
  case now uses the Adams County parcel `e032a469` (9 census snapshots, zero
  property events, property task `complete` at 0 items — payloads and task rows
  from the same run), and a separate coherent in-flight triple
  (`*-inflight.ts`, all three captured in one instant, request `processing`,
  every task `queued`) covers the not-yet-fetched state. Tests now read task
  status *out of* a captured timeline-request fixture via a `statusOf` helper
  rather than typing the literal, so a status can no longer drift from the
  payload it describes. **Never hand-edit a field inside a captured fixture** —
  a fixture with one edited value is a hand-built fixture wearing a provenance
  header, which is worse than an obviously synthetic one.
- **One frontend test is expected to fail, on purpose** (H1's decennial half).
  *Was four until L8's fix; the three L8 markers were removed in the same
  commit that fixed it — see the L8 row and the gating note above.*
  `HousingChart.test.tsx` asserts via `it.fails` that a decennial year with a
  housing-unit total appears in the chart. It does not — that is H1's open
  decennial half. The captured Stapleton fixture shows the real shape: 2010 and
  2020 carry `total_housing_units` (1,773 and 2,642) with a null tenure split,
  because that is what the decennial tables return. When H1 is fixed the
  assertion starts passing and `it.fails` reports it as a **failure** — that is
  the signal to delete `.fails`, not to weaken the assertion.
- **Frontend/backend schema drift was measured across the whole surface, and
  it is two fields.** The `TimelineRequestTask` omission found earlier was not
  the tip of a pattern; it was very nearly all of it. The sweep diffed all 19
  backend `BaseModel` classes against all 16 frontend interfaces, field by
  field, and assigned every captured fixture to its declared type under `tsc`.
  Result across ~102 declared fields and 16 type pairs: **two** backend-declared
  fields missing from the frontend (`started_at`, `completed_at` on
  `TimelineRequestTask`, from `schemas/imagery.py:23-24`), **one** optionality
  mismatch (`supported_counties`), and **zero** frontend-only fields, zero
  renamed-in-transit fields, zero type mismatches. Both are fixed in the commit
  carrying this note: the timestamps land as `string | null` rather than `?`
  because no route sets `exclude_none`/`exclude_unset`/`exclude_defaults`
  (grepped: zero hits in `app/api/` and `app/main.py`) so the keys are always
  present and may be null; `supported_counties` becomes required because
  `api/v1/events.py` always populates it from
  `get_supported_county_display_names()`.
- **No backend finding: the API returns exactly its own contract.** Every
  captured fixture's key set equals its Pydantic schema's key set exactly, top
  level and nested, in both directions, across all 12 fixtures. Nothing escapes
  the response model.
- **What the contract test locks, and what it does not.**
  `src/test/types.contract.test.ts` gates on `npm run typecheck`, not `npm
  test` — Vitest strips types without checking them, so the suite passing
  proves nothing; `tsc --noEmit` is the gate, and `npm run build` already runs
  it. It **locks** 6 endpoints: `POST /geocode`, `GET
  /parcels/{id}/demographics`, `GET /parcels/{id}/events`, `GET
  /timeline-requests/{id}`, `GET /parcels/{id}/imagery`, and `GET /featured` —
  and through the last two, the `ImagerySnapshot` and `FeaturedLocation`
  element types. It does **not** cover
  `GET /parcels/{id}` (`ParcelResponse`), `GET /geocode/autocomplete`
  (`AutocompleteSuggestion`), `POST /parcels/{id}/timeline`, or `GET /health`
  (`HealthResponse`, `VersionInfo` — the frontend never calls it). Those four
  are held only by the hand diff above, which is the same process that produced
  the drift in the first place.
- **The contract test is structurally blind to optional-vs-required, and
  `supported_counties` is the proof.** All three events fixtures carried the
  field; the frontend declared it `supported_counties?: string[]`; an optional
  property accepts a present value, so `tsc` said nothing. The evidence was
  sitting in the fixtures the whole time and no amount of running the check
  would have surfaced it. Only the hand diff against the Pydantic schema found
  it. **A green contract test means no missing, extra, or mistyped field — it
  does not mean the optionality is right.** Anything that becomes optional on
  the frontend has to be justified against the backend schema by hand.
- **The check needs two mechanisms, because plain assignment is half-blind.**
  TypeScript's excess-property check fires only on object *literals*; the
  fixtures are imported consts, so `const x: T = fixture` silently accepts a
  payload carrying fields `T` never declared — which is exactly how the
  original drift survived. The test therefore pairs an assignability check
  (via a homomorphic `Mutable<T>` that strips `as const` while keeping
  `bbox`'s 4-tuple from decaying to `number[]`) with a recursive `ExtraKeys`
  walker. Both directions were confirmed by deliberate breakage and restored.
- **`PropertyEventType` declares two members no backend path can produce.**
  `zoning_change` and `assessment` have no producer: `classify_permit`
  (`services/county_adapters.py:861-890`) emits six `permit_*` values and the
  adapters emit `"sale"` directly — seven in total against the union's nine.
  Both are *read* (`constants.ts:70,75`; `Timeline.tsx:87-88` groups them under
  the "Other" filter), so they are unreachable branches rather than dead code.
  Left in place deliberately: pruning them is a product decision about future
  event types, not a drift fix. Recorded here so nobody re-derives it. No union
  is too *narrow* — every value the backend can emit is representable, checked
  for `ImagerySnapshot.source`, both `status` unions, and `dataset`.
- **`imagery-stapleton.ts` carries the one sanctioned fixture edit, and it is
  mechanical.** This contradicts the "never hand-edit a captured fixture" rule
  three bullets up, so it is written down rather than left for someone to
  discover. 20 of its 70 snapshots (`naip`, `sentinel2`) had `cog_url` values
  signed at response time with Azure SAS tokens; everything through the `?` is
  verbatim and the query string is replaced with the literal `<SAS-REDACTED>`.
  The tokens were read-only delegated SAS for Planetary Computer's *public*
  containers with a ~25h expiry — anyone can mint one anonymously — so nothing
  of value was removed, but a signature parameter does not belong in git
  history and would be stale within a day regardless. `cog_url` is `string` on
  both sides, so the redaction cannot affect what the fixture measures. The
  rule it bends is still the right rule: the edit is uniform, applied by
  pattern rather than by hand to individual values, and stated in the fixture's
  own header. **A per-value edit would not be acceptable on the same reasoning.**
  Note also that `additional_cog_urls` is null on all 70 rows, so the NAIP
  mosaic branch is declared but unexercised, and every nullable field on
  `FeaturedLocation` is non-null across all 6 rows in `featured-list.ts`.
- **Recharts leaves a text-measurement span on `document.body`, and it
  survives `cleanup()`.** It holds the last string Recharts measured, so a
  bare `getByText("2023")` on a chart test matches twice — once in the real
  `<tspan>`, once in that orphan — and fails with "found multiple elements"
  rather than anything that names the cause. Cost a debugging cycle on the
  first chart test. **Scope chart queries to the render's `container`**, e.g.
  `container.querySelectorAll(".recharts-xAxis .recharts-cartesian-axis-tick-value")`,
  never to `screen`. Noted at both sites: `HousingChart.test.tsx` and
  `src/test/setup.ts`.
- **R-numbers collide across the geometry audit (FINDINGS.md §6 remedies) and
  SOURCE-LANDSCAPE (§1 recommendations); qualify every R-citation with its
  document.** *Later (2026-12-12): the source landscape is
  `../../research/SOURCELANDSCAPE202608.md`.*
- **Erratum, `../2026-08-census-decennial/REPORT.md` §0 item 3 (frozen; corrected
  here, 2026-09-10).** It says the 404 → `None` → `{}` → `absent` mapping is
  "how a dead endpoint spent months in the ledger". The ledger was first
  populated 2026-08-26 (the first full sweep, M4 row), the same day as the fix
  in `e6afa9b`. The mapping spent months in the code, not the ledger. Source:
  `docs/posts/2026-08-instrument-the-silences.VERIFY-NOTES.md` §2 (B37) and §6
  item 1.
- **Erratum, `../2026-08-ops-batch/SWEEP-SCORECARD.md` §9.1 (frozen; corrected
  here, 2026-09-10).** It says `lookup_tract_at_vintage` "issues a bare
  `client.get` with no attempt loop". At `4275908^` it has an attempt loop
  that retries `httpx.TimeoutException` (`geocoder.py:410-418` at that commit);
  what it lacked was a retry for `ConnectError` and 5xx, which Z6 fixed.
  `../2026-08-z6-vintage-lookup/REPORT.md` §1 has it right. Source:
  `docs/posts/2026-08-instrument-the-silences.VERIFY-NOTES.md` §2 (N5) and §6
  item 3.
- **Erratum, `../2026-08-z6-vintage-lookup/REPORT.md` §1 (frozen; corrected
  here, 2026-09-10).** It cites "Denver 41.11 (`4ce1822`)" as the standing
  counterexample. The Denver 41.11 → 41.07 ancestor change is `b5a306a`'s;
  `4ce1822` only updated its test (`../2026-08-racebrook/REPORT.md` §6). A
  citation error, not a wrong fact. Source:
  `docs/posts/2026-08-instrument-the-silences.VERIFY-NOTES.md` §6 item 6.
