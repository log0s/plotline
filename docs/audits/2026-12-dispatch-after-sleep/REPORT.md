# Dispatch after sleep: queue batch 1, PB-1 and NV-13 (2026-12-24)

Batch 1 of the merged fix queue in `../2026-12-reconcile/RECONCILE.md`.
Started at `d14ad12`.

| Commit | What |
|---|---|
| `2de4058` | Phase 0: the reconcile's rows applied to STATUS.md |
| `d883ed5` | PB-1: each job is published on its own bounded connection |
| `6aebcde` | NV-13: stranded requests no longer count against the cap |
| this commit | This report, STATUS.md updates and predictions |

**Committed, not pushed, not deployed.** Production was not touched or read.

## Result

- **PB-1 is fixed.** The dispatch that had not finished after 60 s now takes
  0.01 s. A Redis that stops answering fails the dispatch in 4.0 s, and the
  request reads `failed`.
- **NV-13 is fixed for the cap.** A request untouched for over 45 minutes is
  not counted. The janitor still runs only at worker boot. That half is
  deferred with a trigger (DS-2).
- **Both gates passed.** An idle worker sent the same commands with and
  without the change, and logged nothing after `ready`.
- **One new open finding, DS-1.** A stranded request still blocks its own
  parcel. It is recorded and not fixed.

## Phase 0: the ledger

Commit `2de4058`, STATUS.md only. All rows in sections A, B and C were found
by id and applied. **None could not be placed.**

- **A:** the new section, with 36 rows, plus the 9 FV and NEW rows from the
  backlog review in the same table.
- **B:** all 12 lines.
- **C:** all 33 lines, which touch 45 rows or entries.

Where the reconcile gave no exact text, or where I did not apply it to the
letter:

| Item | What I did |
|---|---|
| Status changes | The new status comes first, then "Earlier status follows", then the old text. Nothing was deleted. |
| Summary table | M7, L1 and L3 moved from Open to Accepted. The table had no such column, so I added one and recounted those three rows. The ledger's own rule is that a stale count is not a record. |
| T4's SQL | The old queries are kept and a note says they read a dropped table, followed by the new query. The reconcile said "replace". |
| FV-4 | A note on T3: Hudson Yards is a third cap hit. My wording. |
| FV-8 | Tagged on the decennial 2000 note that section C already gives. |
| January 2027 reminder | Added to the accepted "L12, DC permit layers" entry. |
| Dead references | The source-landscape path is corrected in the Scheduled list. Notes are added where the name appears without a path, on PF3 (ADR 0002) and on the 2026-11 intro (dependency report). |
| Accepted, L6 | Marked "Deferred, no longer accepted" in place. It was not moved to the Deferred section. |
| Accepted, M10 | "Migrations to date are additive" is removed, and a dated note says so. |
| Section A intro | Two sentences added: whose ids FV and NEW are, and that the rows were applied on 2026-12-24 while the notes keep the reconcile's date. |

All 11 commit hashes cited in sections B and C are ancestors of HEAD.

## Every Redis connection the API can hold

Counted with `CLIENT LIST` on a local Redis, from one process that did each
thing in turn.

| # | Connection | Opened by | Held after use | What bounds a dead socket |
|---|---|---|---|---|
| 1 | Sync client | `db.get_redis()`: geocode cache, served coordinates, `/health` | 1 | 2 s socket timeout, 1 retry on a new connection, replaced after 240 s idle |
| 2 | Async client, one per event loop | `db.get_async_redis()`: rate limiter, SAS and STAC caches, startup mint | 1 | The same three |
| 3 | Celery's broker pool | `.delay()` at HEAD | **2** (one that sent `PING`, one that sent `LPUSH`) | **Nothing.** No timeout, no health check on send, no age. This is PB-1. |
| 3, after | One connection per publish | `dispatch_timeline_task` | **0** | Closed after the publish. 2 s socket and connect timeouts, 1 retry. |
| 4 | Celery's result backend | Nothing | **0** | Not applicable: never connected |

**There is no fourth.**

- The backend object is created when `.delay()` returns its result handle,
  but it opens no socket. `task_ignore_result=True` skips the one call that
  would subscribe (`backend.on_task_call`), and nothing in `app/` or
  `scripts/` reads a result. Checked: the result's `ignored` is true, the
  backend's pubsub was never started, and the connection count did not move.
- `task_send_sent_event` is false, and nothing uses `celery_app.control`.
- `redis.from_url` appears only in `db.py`. `celery_app.py` is the only other
  file that reads `redis_url`.

One correction to the reconcile: PB-1 is "a third connection", but it is two
sockets. kombu's channel opens one for its opening `PING` and another for
the `LPUSH`. Both went silent together.

## Mechanism

### PB-1

**Chosen: a broker connection per publish, with the timeouts on that
connection only.**

```python
with publisher_connection() as connection:
    fetch_imagery_timeline.apply_async(
        (request_id,), connection=connection,
        retry_policy={"max_retries": connections._REDIS_RETRIES},
    )
```

- `publisher_connection()` (`celery_app.py`) is
  `celery_app.connection_for_write(transport_options=…)` with `socket_timeout`
  and `socket_connect_timeout` set to `db._REDIS_TIMEOUT` (2 s).
- Nothing is kept between dispatches, so no publisher socket can sleep
  through a suspend.
- The retry count is `db._REDIS_RETRIES` (1). Celery's default is 3.
- A failure is still `kombu.exceptions.OperationalError`, which the existing
  handler in `dispatch_timeline_task` already catches.

**Rejected:**

| Option | Why not |
|---|---|
| The `_MAX_IDLE_S` rule on Celery's pool, which the spec preferred | kombu does not allow it cleanly. The pool records no age for a connection. The only reset is what `Celery._after_fork` does: set `_pool` and `amqp._producer_pool` to `None`, both private. `pool.force_close_all()` closes the pool for good. |
| Our own held connection, replaced by `_MAX_IDLE_S` as `db.py` does | It works, but a kombu connection is not safe to share between request threads, so it needs a lock around every publish. Production ran 5 dispatches in 60 days and the API sleeps after 5 idle minutes, so the held connection would be replaced before nearly every use. It would behave like the chosen option, with more state. |
| A global `socket_timeout` in `broker_transport_options` | It reaches the worker's consumer (item 6 below). And every dispatch after a sleep would first wait out the 2 s timeout: 2.01 s measured. |
| `broker_pool_limit = None` | Also global, and still needs the global timeout. |

So the rule shared with `db.py` is the timeout and the retry count, not
`_MAX_IDLE_S`. A connection that is never kept has an idle age of zero.

**What reaches the worker's consumer connection (item 6).** kombu builds both
of a channel's pools from one `_connparams()`: the pool used for `LPUSH`, and
the pool used for `BRPOP` and the pubsub listener. So any
`broker_transport_options` value reaches the worker's blocking read. With this
change `conf.broker_transport_options` is still `{}`. Read from the running
code: the worker's consumer channel has `socket_timeout=None`,
`socket_connect_timeout=None`, `health_check_interval=25` (kombu's default),
as before. The publisher's channel has 2 and 2.

**Timings.** `scratchpad` scripts, real kombu, real local Redis behind a proxy
that can stop forwarding without closing.

| Case | HEAD | Global 2 s timeout | This batch |
|---|---|---|---|
| First dispatch | 0.09 s | 0.13 s | 0.09 s |
| Dispatch after the held connections went silent | **not finished at 60 s** | 2.01 s | **0.01 s** |
| Redis accepts and never answers | hangs | not measured | fails in 4.00 s |
| Same, over TLS with certificate checks | not finished at 30 s | not measured | fails in 4.03 s |
| Unroutable Redis host | not measured | not measured | fails in 4.21 s |
| Connection refused | not measured | not measured | fails in 0.01 s |
| After Redis recovers | not measured | not measured | 0.01 s (0.12 s over TLS) |

No job was queued by a dispatch that failed.

**Cost.** 17 Redis commands per dispatch, against 17 for a pool's first
dispatch and 1 for each later one. It is the connection setup and the queue
declaration, repeated. Recorded as DS-3, accepted.

### NV-13

**Chosen: leave stale rows out of the count, compared in Python.**

- `STALE_INFLIGHT`, `as_utc` and the new `is_stale(updated_at)` live in
  `admission.py`. `imagery.py` imports them, and `_is_stale_inflight` is now
  one line that calls `is_stale`. The takeover, the janitor and the cap use
  one predicate.
- `inflight_depth` selects `updated_at` for the in-flight rows and counts
  those that are not stale. That is at most the cap plus what is stranded.
- `ensure_admission` and `wait_for_admission_slot` both still call
  `inflight_depth`. Nothing in it depends on a worker.

**Rejected: a `WHERE updated_at >= :cutoff` filter in SQL.** It is correct on
PostgreSQL, but the test database would compare text, which is the trap
`sweep_stranded_work`'s comment describes.

**A behaviour change to know about.** With the worker down, admission used to
stop at 30 for good. Now it admits up to 30 more every 45 minutes. I accepted
that: each is one row and one Redis message, and the old behaviour is the
deadlock under SL-9. It is in STATUS.md and in `inflight_depth`'s docstring.

**API-side janitor: not worth adding now. Deferred as DS-2.**

- With the cap fixed, a stranded row blocks nothing global.
- Under SL-9 every wake is a boot, so the boot janitor would run often.
- From the API it would add row locks and writes to the search path, for a
  case with 0 local occurrences.
- Trigger: the stranded-request query returns above 0 when the worker last
  booted over 45 minutes earlier; or SL-9 is rejected; or DS-1 is fixed.

## Gate

**Item 8: passed.** A local worker ran `celery -A app.tasks.celery_app worker
--loglevel=info --concurrency=2`, production's command, on this batch's code.
Redis command counts were reset 27 s after `ready` and read 606 s later.

| Command | This batch, 606 s | HEAD, 606 s | Report section 1, per minute |
|---|---|---|---|
| `BRPOP` | 601 | 599 | 61 |
| `PUBLISH` | 303 | 302 | 30 |
| `PING` | 170 | 171 | 2 |
| `SET`, `GET`, `DEL`, `EVALSHA`, `ZREVRANGEBYSCORE` | 6 each | 6 each | not seen |
| **Total** | **1,104** | **1,108** | 93 |

- **Log:** 0 lines after `ready` in the 10 minutes. No reconnect, timeout or
  error. No restart.
- **Against the worker-sleep report:** `BRPOP` and `PUBLISH` match. `PING` and
  the five restore commands do not, and they are the same on unmodified HEAD,
  so the difference is the sample length, not this batch.
  - About 121 of the `PING`s are Docker's health check on the Redis container
    (inferred: one every 5 s). That leaves about 50 from the worker, 5 a
    minute, where the 60 s sample saw 2.
  - The worker's own total is about 97 a minute, not 91 to 93. SL-10 has a
    note.
- The HEAD run used a `git worktree` of `2de4058` mounted into the same
  worker container.

**Item 9: passed.** 0.01 s, against "not finished at 60 s".

## Tests

Six new tests. The suite is 775 passed, 26 skipped locally (769 before). CI
should run 801. `ruff check`, `ruff format --check` and `mypy app/` pass on
both fix commits. The PB-1 commit was tested alone from a `git archive`
(771 passed).

| Test | With its fix removed |
|---|---|
| `test_dispatch_does_not_reuse_a_connection_that_died_during_suspend` | **Fails.** With `.delay()` restored, the second dispatch is still waiting after 5 s. |
| `test_dispatch_to_a_broker_that_stopped_answering_fails_the_request` | **Fails** with the timeouts removed, and with `.delay()` restored when run alone: still waiting after 5 s. Run after the test above with `.delay()` restored, it passes for a wrong reason: Celery's pool still points at the first test's closed broker. |
| `test_a_stranded_request_does_not_count_against_the_cap` | **Fails.** |
| `test_a_request_just_short_of_stale_still_counts` | Passes. It is the control. It **fails** when the comparison is reversed. |
| `test_the_janitor_fails_exactly_the_requests_the_cap_stopped_counting` | **Fails.** |
| `test_the_wait_and_the_gate_agree_about_stranded_requests` | **Fails.** It also fails when only the wait, or only the gate, is given an unbounded count of its own. |

- The PB-1 tests use a small fake Redis in `test_db_resume.py` whose
  connections can stop answering without closing. A watchdog thread turns a
  hang into a failure.
- `test_dispatch_timeline_task_marks_failed_when_broker_down` was edited: it
  mocked `.delay`, and the call is now `.apply_async`.

**Where the age comparison is exercised.** In Python, in `admission.is_stale`,
on a `datetime` that SQLAlchemy returns. No SQL compares timestamps, so
SQLite's text ordering is not involved. The test rows are 44 and 46 minutes
old, one minute either side of the limit.

**Not covered by a test:** PostgreSQL returning timezone-aware values to the
same function. The janitor has read them that way in production since O2.

## The same shape elsewhere (item 12)

Searched `backend/app`, `scripts` and `frontend/src` for every read of
`queued` or `processing`.

| Site | Age bound? | Verdict |
|---|---|---|
| `inflight_depth` | Now yes | Fixed here |
| `get_or_create_timeline_request` → `_find_reusable_request` | Yes, the stale takeover | Fine, but only for a full-scope request |
| `_create_queued_request` → `_find_inflight_request`, the lost-race path | **No** | **DS-1, new, open** |
| `maybe_refetch_for_backfill`: "another request is in flight" | **No** | DS-1 |
| `requeue_parcels.py`, `requeue_empty_property.py`, `revalidate_landsat.py`: "skipped, request already in flight" | **No** | DS-1. All three go through `create_queued_request_waiting`. |
| The same three scripts' wait for a slot | Now yes | They use `wait_for_admission_slot`, so they got the fix |
| `backfill_census_housing.py:76` creates `queued` rows and never dispatches them | Now yes | They stop counting after 45 minutes. NV-40 still says not to run it. |
| `sweep_stranded_work` | Yes | Fine |
| `Timeline.tsx`, `ParcelInfo.tsx`, `DemographicsPanel.tsx` poll while in flight | No | NV-30, already deferred |

**DS-1, checked with staged rows** in a throwaway test, not committed:

1. A requeue script reaching a parcel whose full-scope request died hours ago
   reports "skipped, request already in flight".
2. A page visit to a parcel whose only request is a stranded scoped backfill
   gets that dead request back.
3. A page visit to a parcel with a stranded full-scope request takes it over.
   This is the case that works.

The sweep's NV-13 entry already named the backfill case. The fix is small:
fail a stale holder in the lost-race path and insert once more. I did not make
it, because this batch lands alone and its predictions should score one change
per concern. **Decision for you:** fix DS-1 next, or leave it for SL-9's batch.

**Resolved:** `b39ca74`, 2026-12-24, on branch `ds-1-stale-holder` — not on
main, **not deployed**. Report: `../2026-12-stale-holder/REPORT.md`.
*Later, same day: on main. Not pushed, not deployed.*

## Predictions, as written into STATUS.md

Stranded-request query:
`SELECT count(*) FROM timeline_requests WHERE status IN ('queued','processing') AND updated_at < now() - interval '45 minutes'`

1. **CI.** `test` runs 801 tests (795 + 6) and passes. `deploy-api` and
   `deploy-worker` pass, and the boot step prints `live: <pushed SHA>`.
   `deploy-titiler` and `test-frontend` skip. Counts stay 1, 1 and 2.
   *Falsified by:* any other test count, a failed or skipped backend deploy.
2. **PB-1.** Search a new address A, wait until the API has slept at least 60
   minutes, search a new address B. For B, `Created new timeline request` and
   `Timeline task dispatched` are under 1 s apart (estimate 0.1 to 0.5 s). No
   `Failed to dispatch timeline task`. The worker starts within 3 s and the
   run ends `complete` or `partial` in under 60 s.
   *Falsified by:* a gap over 5 s; a dispatch failure while `/health` reports
   Redis connected; B still `queued` after 60 s with the worker up. A gap of
   1 to 5 s is a deviation.
3. **Worker, first 10 idle minutes.** Nothing logged after `ready`. A day
   without runs sends about 140,000 commands, as before.
   *Falsified by:* a line with `Connection to broker lost`, `Timeout`,
   `Cannot connect`, `reconnect` or a traceback; a no-run day over 20% above
   the days before.
4. **Stranded requests.** 0 before the push. `Janitor found no stranded work`
   at the deploy. 0 again 50 minutes after search B. With 0 stranded rows,
   NV-13's fix is not exercised in production.
   *Falsified by:* `Janitor swept stranded work` with a number other than the
   pre-push count; any count above 0 at 50 minutes after B.

## Steps for you

*Later (2026-12-25): scoring is retired (STATUS.md, the note near its top).
The steps below are kept as written and are no longer to be followed. The
only step left is one new-address search, as a smoke test.*

Nothing here was run against production. The wrapper is the reconcile's, and
I ran the three queries on the local database inside it first. Keep the space
after `<SQL>`.

```
fly ssh console -a plotline-worker -C "python -c \"
from sqlalchemy import text
from app.db import SessionLocal
s = SessionLocal()
s.execute(text('SET TRANSACTION READ ONLY'))
print(s.execute(text('''<SQL> ''')).fetchall())\""
```

**Before the push**

1. Run the stranded-request query and write the number beside prediction 4.

**After the push**

2. Check CI against prediction 1. Confirm the worker's image with
   `fly image show -a plotline-worker` (`GH_SHA`).
3. `fly logs -a plotline-worker`: read the boot for `Janitor found no stranded
   work` and `ready`, then watch 10 minutes for prediction 3.

**Exercising PB-1**

4. Search an address Plotline does not hold (A). This is what gave HEAD a
   connection to lose. It creates a real parcel.
5. Leave the site alone until `fly logs -a log0s-plotline-api` shows the API
   suspended for at least 60 minutes.
6. Search a second new address (B).
7. In the API's log, find B's two lines by `request_id` and take the gap from
   Fly's timestamps, not your own clock:
   - `Created new timeline request`
   - `Timeline task dispatched`
   - there should be no `Failed to dispatch timeline task`
8. In the worker's log, find `Task app.tasks.timeline.fetch_imagery_timeline[…]
   received` and the time it finished.
9. Fifty minutes later, run the stranded-request query again.

**Other read-only checks**

| SQL | Reading |
|---|---|
| `SELECT status, origin, count(*), min(updated_at) FROM timeline_requests WHERE status IN ('queued','processing') GROUP BY 1, 2` | What is in flight now, and how old. A stale `backfill` or `heal` row is a DS-1 case. |
| `SELECT id, status, origin, created_at, updated_at, completed_at, error_message FROM timeline_requests ORDER BY created_at DESC LIMIT 3` | A and B, with their times and outcome |

If the Upstash console shows commands per day, note one no-run day before the
push and one after, for prediction 3.

### Added 2026-12-24, before the push: what prediction 2 does not show

Added at Ryan's request. Nothing above is changed.

**The caveat.** Steps 4 to 9 pass whether or not PB-1 ever happened in
production. After the fix nothing holds a connection, so search A does
nothing. Without a before-run, a pass means no hang was observed on the new
code. It does not mean PB-1 was fixed in production.

**After the fix, skip step 4.** Search one new address after at least 60
minutes asleep, then steps 7 to 9.

**Optional before-run, on the deployed SHA** (`039550b` by SL-8's row; confirm
with `fly image show`). If it is not run, PB-1 scores as not exercised in
production.

1. Run the stranded-request query first and note it for prediction 4.
2. Search a new address A. Check the API logged `Timeline task dispatched`.
3. Wait until the API has been suspended for at least 60 minutes. There must
   be no deploy in between. When it wakes, the log must show a resume, with
   no boot or migration lines.
4. Search a second new address B.

| Where | If PB-1 is real | If it is not |
|---|---|---|
| API log, B's `request_id` | `Created new timeline request`, then no `Timeline task dispatched` for at least 60 s | The two lines under 5 s apart |
| Browser | The search fails at 30 s | The page opens |
| `SELECT id, status, created_at, updated_at FROM timeline_requests ORDER BY created_at DESC LIMIT 2` | B is `queued`, `updated_at` equals `created_at` | B is `processing`, then `complete` or `partial` |
| Worker log | No `received` line for B | A `received` line within seconds |

- **What happens later (inferred, not timed).** The dispatch ends after about
  15 minutes of awake time, when the kernel gives up on the socket. Celery
  then retries on a new connection and the run starts late. Locally, with the
  silent socket ended after 8 s, the job was sent at 8.02 s. If the API
  suspends first, B stays `queued`.
- **Falsified by** the right-hand column. Then PB-1 does not happen in
  production as simulated, and the fix is hardening, not a repair.
  `Failed to dispatch timeline task` is a deviation: an error, not a hang.
- **It changes prediction 4.** If B is left `queued`, the pre-push count is 1
  once B is 45 minutes old, and the deploy's worker boot logs
  `Janitor swept stranded work` with 1.
- It creates two real parcels, and the after-run one more.

## Not verified

- **Upstash itself.** TLS was checked against a local endpoint with a
  self-signed certificate. The publisher uses the same connection factory as
  before, so its TLS settings are unchanged, but its handshake and reply
  times from Fly are not measured. Prediction 2 measures them.
- **A real suspend.** Silent connections were simulated with a proxy.
- **The production stranded count.**
- **The share of `PING` that is Docker's health check.** Inferred from its
  5 s interval.

## Deviations

1. **The mechanism is not the `_MAX_IDLE_S` rule.** kombu does not allow it
   cleanly. Reasons are under Mechanism.
2. **The gate could not fail in the way item 8 expected,** because the chosen
   settings do not reach the worker. I ran it anyway, and added a run on
   unmodified HEAD, because the report's 60 s baseline differs from any
   10-minute run on `PING`.
3. **The code was written before the gate ran,** since the gate needs it. The
   fix commits were made only after both gates passed.
4. **Publish retries on this path drop from Celery's 3 to 1.** That keeps a
   failed dispatch to about 4 s.
5. **Tests ran in an idle container from the API image,** not through
   `docker compose exec api`, as in the reconcile. Starting the API calls
   Planetary Computer. `uv sync --locked --dry-run` passed, and no dependency
   changed.
6. **Frozen documents got dated notes only:** three in `RECONCILE.md` (PB-1
   resolved, NV-13 resolved, the rows now applied) and one in `SWEEP.md`
   (NV-13).
7. **Phase 0 went beyond "as written"** in the ways listed in its table.
8. **Three rows were added that the spec did not ask for:** DS-1, DS-2 and
   DS-3, plus notes on SL-10, NV-30 and NV-40.
9. **The Phase 0 commit has the model trailer but not the session trailer**
   the later commits carry. That instruction arrived after it was made.
10. **Local services were started and stopped by this session:** Postgres,
    Redis, the worker and one idle container. The local worker's boot janitor
    ran against the local database and found nothing.
