# DS-1: a stranded request no longer holds its parcel

2026-12-24. Branch `ds-1-stale-holder`, cut from main at `26dd561`.
Fix: `b39ca74`. **Not on main, not pushed, not deployed.** It lands after
batch 1 (`d883ed5`, `6aebcde`) is deployed and scored.

*Later (2026-12-24): the owner changed course. The branch was rebased onto
main at `bd80598` and main was fast-forwarded to it. The fix is on main,
**not pushed, not deployed**. The prediction rule was retired the same day,
so nothing below is to be scored. Rebased suite, with PostgreSQL: 798
passed, 15 skipped. 14 of the 15 need files outside `backend/` and pass
when the whole repository is mounted.*

Ledger: `../2026-08-second-audit/STATUS.md`, row DS-1 and the predictions under
"DS-1 on branch". Finding: `../2026-12-dispatch-after-sleep/REPORT.md`, the
shape-grep table.

## What was wrong

One request per parcel may be `queued` or `processing`
(`uq_timeline_requests_parcel_inflight`). A request the worker lost kept that
slot until the next worker boot. Only a full-scope request was ever taken
over, and only by a page visit.

| Who asked | What they got before | Now |
|---|---|---|
| Page visit, parcel's only request is a dead scoped backfill | The dead request, to poll | A new full-scope request |
| Requeue script (all three) | "skipped, request already in flight" | A new request, queued |
| `maybe_refetch_for_backfill` | Nothing: "another request is in flight" | A new scoped request |
| Page visit, dead full-scope request | A new request; task rows left open for the janitor | A new request; task rows failed |

## The fix

One change site covers the first three rows. Page visits, backfill and the
three scripts all create requests in `_create_queued_request`, so no script
and no backfill code was edited.

1. `_create_queued_request` loses the insert to a holder. If the holder is
   stale it calls `_fail_stranded_request` and inserts once more.
2. `_fail_stranded_request` locks the row and reads `status` and `updated_at`
   again. If the row is no longer stale it does nothing.
3. Otherwise it fails the open task rows (`_fail_open_tasks`, the janitor's
   own helper) and fails the request through
   `update_timeline_request_status`, which holds SL-4's terminal-status guard.
   One transaction.
4. `get_or_create_timeline_request`'s existing takeover calls the same helper.

Stale is `admission.is_stale`, through `_is_stale_inflight`. There is no
second definition.

**Two visitors at once.** Both lose the insert and both read the holder as
stale. The row lock orders them. The first fails the holder. The second reads
`failed` under the lock and does nothing. Both then insert; the unique index
lets one win, and the other returns the winner's request. The retry is not
conditional on having done the takeover, which is what makes the second
visitor end on the new request and not the dead one.

**A late message.** If the dead request's Celery message is still in Redis,
the worker drops it when it arrives: `update_timeline_request_status` refuses
to move a `failed` request to `processing` (`tasks/timeline.py`, SL-4). The
parcel does not run twice.

## Tests

10 new. Suite: 784 passed, 27 skipped without PostgreSQL; 798 passed, 13
skipped with `TEST_POSTGRES_URL` set to the local container. `ruff check`,
`ruff format --check` and `mypy app/` are clean.

| Test | Fails with |
|---|---|
| `test_a_page_visit_replaces_a_stranded_scoped_request` | D1, D5 |
| `test_a_requeue_script_replaces_a_stranded_request` | D1, D5 |
| `test_a_backfill_replaces_a_stranded_scoped_request` | D1, D5 |
| `test_a_page_visit_takeover_fails_the_task_rows_too` | D2, D5 |
| `test_a_live_holder_is_still_reused` (control) | D6 |
| `test_of_two_visitors_only_one_takes_over` | D1, D4, D5 |
| `test_a_holder_the_worker_just_picked_up_is_not_taken_over` | D3, D6 |
| `test_a_stranded_request_does_not_make_the_script_skip_its_parcel` (`requeue_parcels.py` `main()`) | D1, D5 |
| `test_two_visitors_at_once_share_one_new_request` (PostgreSQL) | D1, D4, D5 |
| `test_the_stale_holder_race_is_not_silently_skipped` | CI guard, not a regression test |

| Mutation | What was removed |
|---|---|
| D1 | The takeover in the lost-race path |
| D2 | The helper in the page-visit path: request failed, task rows not |
| D3 | The re-read under the lock |
| D4 | The insert retry for the caller that did not take over |
| D5 | Failing the task rows |
| D6 | Both staleness checks: any holder is taken over |

- **The three staged cases** from batch 1's report are rows 1, 2 and 4 of the
  first table, plus the existing `test_get_or_create_takes_over_stale_inflight`.
- **Where the age comparison runs.** On SQLite it is in Python, on aware
  datetimes. The PostgreSQL test runs it on a real `timestamptz`.
- **The PostgreSQL test forces the race.** It holds the stranded row's lock
  until `pg_stat_activity` shows both visitors waiting on it, then lets go. It
  migrates a throwaway database and drops it.
- D3 does not fail the PostgreSQL test. With both visitors stale-reading the
  same row, SL-4's guard alone gives the right end state. D3 matters when a
  worker picks the request up in between, which the SQLite test stages.

## Chosen differently, with reasons

1. **One site changed, not three.** The spec lists the lost-race path,
   `maybe_refetch_for_backfill` and the three scripts. The last two reach the
   first. A check in each would be three copies of one rule.
2. **A fourth site changed: the page-visit takeover that already worked.** It
   now fails its task rows and re-reads under the lock. Leaving it would have
   kept two takeovers with different effects.
3. **Takeovers write `Worker never completed the request` on task rows**, the
   message the page-visit takeover already put on the request. The janitor's
   message ends "(janitor)", and the janitor did not do this.
4. **The janitor was not rewritten to use the helper.** It locks every
   in-flight row with `SKIP LOCKED` and writes in bulk. It shares
   `_is_stale_inflight` and `_fail_open_tasks` with the helper.
5. **A new test file** for the PostgreSQL case. It needs a migrated throwaway
   database and borrows `test_migrations_postgres.py`'s helpers.
6. **DS-2 is still not built.** Its trigger "DS-1 is fixed" is reached.
   STATUS.md records that I looked again and why I would still defer. That is
   yours to confirm.

## Not verified

- Nothing in production. The fix is expected to be unexercised there while
  the stranded-request count is 0.
- The PostgreSQL test has run only against the local container, not in CI.
- Two callers at once were run for the page-visit path only. Scripts and
  backfill use the same code and were run one caller at a time.

## Steps for you

*Later (2026-12-25): scoring is retired (STATUS.md, the note near its top).
The steps below are kept as written and are no longer to be followed. The
only step left is one new-address search, as a smoke test.*

After batch 1 is scored:

1. Merge `ds-1-stale-holder` into main and push.
2. Check CI: `test` runs 811 tests and the PostgreSQL two-visitor test is not
   skipped.
3. After the deploy, run the task-row check from STATUS.md's third DS-1
   prediction. Expect 0.
4. Score the production prediction as not exercised unless the
   stranded-request query has returned 1 or more between worker boots.
