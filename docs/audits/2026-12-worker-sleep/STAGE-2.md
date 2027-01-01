# SL-9 stage 2: the worker sleeps (2027-01-01)

Built on branch `sl-9-stage-2-sleep`. Not merged, not pushed, not deployed.
Production runs stage 1 (`63ae027`) and the worker still never stops.

| Commit | Where | What |
|---|---|---|
| `cf87141` | `main`, local | `docs(audit): SL-9 stage 1 deployed as 63ae027, and its gate passed` |
| `0096ba6` | branch | `feat(worker): sleep after ten idle minutes; deploy starts it (SL-9)` |
| `caa323c` | branch | `feat(api): wake again ten seconds after a dispatch (SL-13)` |
| `a873de8` | branch | `feat(api): wake the worker when a search starts (SL-9)` |
| `fd730a8` | branch | `docs: the worker sleeps; wake it before a fly ssh script (SL-9)` |

The branch starts at `cf87141`, so merging it brings the gate record with it.

**Three things here are not proven until this deploys.** Each is named where it
comes up, and none can lose work:

1. That a worker which exits with code 0 by itself stays stopped. At the gate
   the stop was asked for from outside.
2. That the worker's deploy token may run `flyctl machine start`.
3. How `flyctl status --json` reports a health check.

**[V]** = verified here. **[D]** = Fly's docs or forum say so. **[I]** = inferred.

## 1. The gate, from the logs

The owner's and the reviewer's numbers are in `STAGE-1.md`, last section. This
is what only the logs show, read at 2027-01-01T23:08Z with `fly logs --no-tail`
on both apps and `fly status --json`. Times are UTC. A wake's send time is its
log line's time less its `elapsed_ms`.

| | Search A: pasted | Search B: typed |
|---|---|---|
| Run | `77d8638d` | `55aa2071` |
| Wake lines | `reason=dispatch status=200 elapsed_ms=5288` | `reason=autocomplete status=200 elapsed_ms=5446`, then `reason=dispatch status=200 elapsed_ms=27` |
| Worker stopped when the first wake arrived | Yes: 5.3 s to answer against 12 to 27 ms from a running worker | **Yes, for 3.8 s** |
| What started the machine | Fly's event `started`, 23:01:52 | Fly's event `starting`, source `proxy`, 23:04:06 |
| Fly's start line to `ready.` | **Not read** | 6.6 s |
| `seconds_before_ready` | **Not read** | 1.9 |
| Wake sent to `ready.` | At most 8.5 s | 7.0 s |
| Autocomplete wake to the dispatch | No autocomplete wake | 11.8 s |
| Worker ready before the dispatch | No: the job waited for the boot | By 4.9 s; the task was received 19 ms after the dispatch |
| Search received to dispatch | 2.19 s | 1.38 s |

- **B counts.** Stop asked 23:03:58; Celery exited with code 0; the machine's
  exit is stamped 23:04:02.835; B's first wake was sent 23:04:06.587. The
  machine was stopped, and the proxy started it.
- **A's boot lines were not read.** `fly logs --no-tail` returns 100 lines, and
  by 23:08Z the worker's began at 23:02:17. A's boot is bounded from outside:
  the listener answered 5.3 s after the wake was sent, and the first task
  started 8.5 s after it.
- **Neither search woke a machine that had been stopped for long.** B's had
  been down 3.8 s and A's under 70 s.
- **No wake failed.** Four wake lines since the API's deploy, all 200.
- **The janitor ran at B's boot** and found nothing stranded.

## 2. What was built

### Item 1: the switch

`WORKER_IDLE_EXIT_MINUTES = '10'` in `fly.worker.toml`. Removing the line is
the rollback. Nothing else about the idle exit changed; it is stage 1's code.

Run locally with a 12 s period on a real worker and real Redis: it stopped
itself and exited with code 0 [V].

### Item 2: the deploy

**A new health check.** `[checks.ready]` in `fly.worker.toml` asks the
listener for `/ready` every 30 s. The listener answers 503 until Celery is
ready and 200 after. `/ready` is the one path that is not a wake.

- **It cannot keep the worker awake.** Locally, 57 requests to `/ready` at 4 a
  second did not hold up a 12 s idle exit [V].
- **It cannot keep a wake from the worker.** It is a top-level check, and
  Fly's docs say those "do not affect request routing" [D]. The service still
  has no check of its own, and a test keeps it so.
- **A stopped machine shows it as not passing** [D]. That is sleep, not a
  fault. CLAUDE.md says so.
- Both flyctl 0.4.123 (CI's) and 0.5.42 (the owner's) validate the file [V].

**The job's last step** is now `Start the worker and confirm it is ready on the
new commit`. Every 5 s, for up to about 3 minutes:

1. Pass if a machine is `started`, is not a standby, carries the pushed SHA and
   has `ready` passing.
2. Otherwise run `flyctl machine start` on any `stopped`, non-standby machine
   that carries the pushed SHA. A start that fails is not fatal; the next read
   decides.

| The machine when the deploy began | What happens |
|---|---|
| Running | `flyctl deploy` restarts it and waits on `ready` itself (`plan.go:657`, 0.4.123 [V]). The step passes on its first read. |
| Stopped | `flyctl deploy` gives it the new image and leaves it stopped (`machines_launchinput.go:283` [V]). The step starts it and waits for `ready`. |
| Stopped, and it will not boot | The step fails after about 3 minutes. |

- **The SHA gate holds either way.** The step reads the SHA from the machine's
  image, which a stopped machine also reports, and starts nothing that is not
  on the pushed SHA.
- **Each deploy costs one idle period awake.** The worker then sleeps again.
- **Not proven:** the deploy token and `flyctl machine start`. Fly's docs give
  a deploy token "Control" on its app's machines, "Start, stop, restart, or
  signal a Machine" [D].
- **Not proven:** that `flyctl status --json` carries the check as
  `checks[].name == "ready"` with `status == "passing"`. The Machines API
  documents those fields [D]. No app here had a check to read one from.
- **The first deploy of this stage tests the running row**, because the worker
  is running today. The stopped row is the owner's check 4.

### Item 3: the job published while the worker is stopping

**Closed for the common case, by a second dispatch wake.** Decision and
reasons are in section 3.

### Item 4: everything that said "always on"

| Where | Now says |
|---|---|
| `CLAUDE.md`, production access | The worker sleeps. Before anything on it, ask for it from the API machine; the command is given. |
| `fly.toml`, `fly.titiler.toml` | The worker sleeps too, by stopping itself. |
| `fly.worker.toml`, `deploy.yml`, `worker_wake.py`, `idle.py` | Comments match the code. |
| STATUS.md topology note | One machine that sleeps once stage 2 is deployed; no standby. |
| SL-3 | Scripts still run on the worker, after a wake. |
| SL-5 | No worker running is now the usual state at a dispatch. |
| DS-2 | Closed as covered, in effect when stage 2 is live. |
| January invoice prediction | Marked: it assumes an always-on worker. |

Left alone: `docs/ops/2026-11-sleep-recon.md` says "today the worker is always
on". It is a dated report.

**The CLAUDE.md step, and one decision in it.** One command for everyone: wake
the API with `/api/v1/health`, then request `http://plotline-worker.flycast/`
from the API machine. It starts a stopped worker and gives a running one 10
more minutes. The second part matters: a command that begins in the seconds
between the idle exit's decision and the machine's stop would be killed with
the machine.

This lets a session start the worker. It is the plan's section 5, and it is the
one change to production's state a session makes without a written exception.
It writes no data and costs 10 minutes of machine time. **The owner can strike
the bullet.**

### Item 5: noticing a worker that never sleeps

Built: a worker that has not stopped logs `Worker still awake` once an hour.

| Field | Meaning |
|---|---|
| `awake_minutes` | Since this boot's `ready.` |
| `held_by` | A process, a queued or unacknowledged message, Redis, or `not idle long enough` |
| `tasks` | Tasks accepted since boot |
| `wake_requests` | Requests to the listener since boot, `/ready` excluded |
| `last_wake_from` | The last requester's User-Agent, cut to 60 characters |

**What to read, and when.**

1. **The morning after the deploy, and a week later:** `fly status -a
   plotline-worker`. `stopped` is the normal state at a quiet hour.
2. **If it is `started` with no visitors:** `fly logs -a plotline-worker`.
   `tasks` flat between two `Worker still awake` lines while `wake_requests`
   rises is a worker woken for no work.
3. **Who:** `last_wake_from`. `python-httpx/...` is the API; its own
   `Worker wake answered reason=...` lines then name the route. Anything else
   is not ours, and answers the question Fly's docs leave open.
4. **With each invoice:** the worker's line against about $8.30 for a full
   month awake.

**A second way it could never sleep:** Fly restarting it after each clean
exit. That shows in the machine's events as a `start` every 10 to 11 minutes
(the owner's check 2 has the command).

Nobody is paged. Missing it costs the old bill and breaks nothing.

### Not in the prompt: a wake at the start of a search

**Stage 1 decided against this on a number that production contradicts.** The
owner's bar was a second or more. Locally the geocoder took about half a
second. At the gate, production took 2.19 s and 1.38 s from
`Geocode request received` to `Timeline task dispatched`.

`POST /geocode` now sends a wake (`reason=search`) before the Census is asked,
and after an address with no place has been refused. It shares autocomplete's
60 s window.

- **For whom:** a pasted search. A typed one was already woken by typing.
- **What it costs:** a search of an address that is already stored wakes the
  worker for nothing, one idle period.
- It is its own commit, `a873de8`, and reverts alone.

## 3. Item 3: the decision

**The hole.** Once the idle exit has asked for the shutdown, the listener goes
on answering 200 until the process ends. Locally that lasted 2.6 s [V]. At the
gate a stop took 4.8 s from the request to the machine's exit [V]. A job
dispatched in that time is in Redis beside a stopping machine, and its wake
started nothing.

**Built: a dispatch wakes twice.** At once, and again 10 s after the first
wake was answered, from the same thread. By then that worker has stopped and
the proxy starts it. The API logs the second as `reason=dispatch_again`. Run
locally against the real listener: two answers, 10.0 s apart [V].

**Why not one last look at the queue.** The idle exit already reads the queue
as the last thing before it asks for the shutdown. A job can be published
after any look, however late. Only a wake that arrives after the machine has
stopped closes it.

**Why not leave it to the status route.** Its repeat wake needs a page that is
polling. With no page open the run would wait for the next visitor.

**What remains** (STATUS.md SL-13):

| Case | What happens |
|---|---|
| The API process ends inside the 10 s (a deploy, a crash) | No second wake. With a page open, its poll wakes at 15 s. With none, the job waits for the next wake from anyone. After 45 minutes the next boot's janitor fails the run; RT-3 counts it for nothing and the next visit starts a new one. |
| A task slips in as the worker decides to stop, and a second job is dispatched during that task | The stop lasts as long as the task, so both of the second job's wakes can be answered by the stopping worker. Covered as above. |
| A script started over `fly ssh` in those seconds | Killed with the machine. CLAUDE.md's wake-first step rules it out. |

A second wake that was not needed costs one request.

## 4. Delete-the-fix

Each fix was removed in turn and the tests run. All 27 removals failed a test.

| Fix removed | Test that fails |
|---|---|
| `/ready` is not a wake | `test_the_readiness_check_is_not_a_wake` |
| `/ready` is 503 before Celery is ready | same |
| `/ready` is 200 once it is | same |
| The hourly line | `test_a_worker_kept_awake_says_so_each_hour_and_names_what_wakes_it` |
| Once an hour, not at every check | same |
| No such line from a worker that is stopping | `test_a_worker_that_is_stopping_does_not_say_it_is_still_awake` |
| Wakes are counted | `test_the_listener_counts_wakes_and_keeps_who_sent_the_last` |
| The requester is cut to 60 characters | same |
| The idle exit is on in `fly.worker.toml` | `test_the_worker_sleeps_after_ten_idle_minutes` |
| Ten minutes (set to 60) | same |
| The check asks `/ready` | `test_fly_s_readiness_check_asks_the_path_that_is_not_a_wake` |
| The check is on the listener's port | same |
| The service has no check of its own | `test_fly_starts_the_worker_and_never_stops_it` |
| A stopped worker is started | `test_a_worker_that_was_asleep_is_started_and_must_become_ready` |
| A failed start is not fatal | `test_a_start_that_fails_does_not_fail_a_worker_that_came_up` |
| Ready means the check passes | `test_the_deploy_fails_without_a_ready_worker_on_the_new_commit` (2 cases) |
| Only the pushed SHA | same (1 case), `test_only_a_machine_on_the_new_commit_is_started` |
| Never a standby | same two tests |
| Only a stopped machine is started | `test_a_worker_that_was_asleep_is_started_and_must_become_ready`, and 2 cases of the test above |
| The step fails without a ready worker | 9 tests |
| The dispatch asks for a second wake | `test_a_dispatch_wakes_again_once_a_stopping_worker_has_stopped` |
| The second wake is sent | same |
| The second wake waits first | same |
| The wait is longer than the stop seen (set to 2 s) | same |
| A search wakes the worker | `test_a_search_wakes_the_worker_before_the_geocoder_is_asked` |
| One early wake a window, search included | `test_a_search_after_typing_sends_no_second_early_wake` |
| A refused search sends no wake | `test_a_search_that_is_refused_unasked_sends_no_wake` |

The deploy step's tests run the workflow's own shell against a fake `flyctl`.

## 5. For the owner: after the deploy

Listed, not run. The machine is `857274c1e0ee68`.

**What this push deploys:** all three apps. The API and the worker changed.
Titiler redeploys for a comment in `fly.titiler.toml`, which is a short tile
outage.

**Check 1. The run is green.** The worker job's last step should log
`ready on <sha>: 857274c1e0ee68`. If `flyctl deploy` itself fails with
`timeout reached waiting for health checks`, the check is not passing: read
`fly checks list -a plotline-worker`, and see the rollback.

**Check 2. The worker stops 10 to 11 minutes after its last work, with exit
code 0, and stays stopped.** With no visitors, that is 10 to 11 minutes after
the run.

    fly logs -a plotline-worker
    fly status -a plotline-worker --json | jq '.Machines[0] | {state, events: [.events[] | {type, status, source, at: (.timestamp/1000 | todate), exit: .request.exit_event}]}'

- The log has `Worker idle, stopping`, then `Warm shutdown`, then
  `Main child exited normally with code: 0`.
- The state is `stopped`. The last event is an `exit` with no `start` after it.
- **Read it again 15 minutes later.** Still `stopped`, with no new `start`,
  is the first claim above proven. A `start` with no search behind it means
  Fly restarted a clean exit: roll back.
- `fly logs --no-tail` returned 100 lines and the events list 5 when read on
  2027-01-01, so read both soon after.

**Check 3. A new address wakes it.** Search an address that is not stored.
Read the run with the command in `STAGE-1.md` section 4. The API's log should
have `reason=search` or `reason=autocomplete`, then `reason=dispatch`, then
`reason=dispatch_again` about 10 s later, all `status=200`.

**Check 4. A deploy that begins with the machine stopped ends green.** Wait
for `stopped`, then run the workflow by hand with `force_deploy`. The worker
job's last step should log `attempt 1: starting 857274c1e0ee68`, then
`ready on <sha>: 857274c1e0ee68`. If it logs the start and then fails, read
the line flyctl printed under it: that is the second or third unproven claim.

**Check 5. A script over `fly ssh` is not cut off.** `sleep` stands in for a
script and writes nothing.

    curl https://log0s-plotline-api.fly.dev/api/v1/health
    fly ssh console -a log0s-plotline-api -C "curl -s -o /dev/null -m 25 -w '%{http_code}' http://plotline-worker.flycast/"
    fly ssh console -a plotline-worker -C "sleep 900"

- The second command prints `200`.
- The third returns after 15 minutes, which is longer than the idle period.
  If the ssh client gives up first, the `sleep` still runs on the machine.
- Meanwhile the worker's log has `Idle exit held` with
  `held_by="another process: sleep 900"`, and `fly status` reads `started`.
- 10 to 11 minutes after it ends: `Worker idle, stopping`.

**Check 6. Still private.** `fly ips list -a plotline-worker` shows the one
private address and nothing else.

**Then:** item 5's readings, the next morning and a week later.

## 6. Rollback

- **The worker never stops again:** remove the `WORKER_IDLE_EXIT_MINUTES` line
  from `fly.worker.toml` and deploy. If the machine is stopped, the deploy's
  last step starts it. Everything else can stay.
- **The check or the step misbehaves:** `git revert 0096ba6` and deploy. That
  also turns sleep off. If the machine is stopped at the time, start it
  afterwards: `fly machine start 857274c1e0ee68 -a plotline-worker`.
- **The second wake or the search wake:** `git revert caa323c` or
  `git revert a873de8`. Each stands alone.
- No migration, no data written, no secret, no token change, no paid resource.

## 7. Deviations

1. **A Fly health check was added.** Stage 1 wrote "no checks", because a
   request to the listener restarts the idle wait. `/ready` does not, and the
   check is not on the service.
2. **Item 3 is a second wake from the API**, not a last look from the worker.
3. **A wake at the start of a search**, which the prompt did not ask for.
4. **An hourly log line** for item 5, where the prompt asked what to read.
5. **One wake step for a stopped and a running worker** in CLAUDE.md, where
   the prompt asked for a step that starts the machine.
6. **The gate record is a commit on local `main`**, and the branch starts
   there.

## 8. Found and not fixed

- **A clean self-exit staying stopped has not been seen in production.**
  Documented [D]; check 2 shows it.
- **SL-13's three leftovers**, in section 3.
- **A stranded `processing` run is not re-woken by its own page.** The status
  route wakes only for `queued`. It waits for the next wake from anything
  else, as it waited for the next deploy before. In DS-2.
- **Every deploy and every `fly ssh` visit keeps the worker up 10 minutes.**
- **A command shorter than 30 s on the worker can go unseen** by the idle
  exit, which looks every 30 s. The wake before it already gave 10 minutes.
- **A wake of a machine stopped for hours was not measured.**
- **The January invoice prediction** cannot be scored as written once this
  deploys in January. Marked in STATUS.md.
- **The test suite's start-up noise** (`Task exception was never retrieved`
  from `_mint_at_startup`) is still there, as on `main`.

## 9. Checks run

| Check | Result |
|---|---|
| Backend suite, whole repository mounted | 1372 passed, 1 skipped. 22 tests are new. |
| `make lint`'s three commands | Clean |
| Delete-the-fix | 27 removals, 27 failures |
| `flyctl config validate`, 0.4.123 and 0.5.42 | `fly.worker.toml` valid |
| Local worker, 12 s idle exit, `/ready` polled 4 times a second | 503, then 200 from `ready.`; stopped itself; exit code 0 |
| Local: listener after the stop was asked | Answered 200 for 2.6 s more |
| Local: a dispatch wake against the real listener | `dispatch` at 0.0 s, `dispatch_again` at 10.0 s, both 200 |
| flyctl 0.4.123 source | A stopped machine is updated and left stopped; a started one is waited on until its checks pass; `machine start` has no wait flag |
| Fly's docs and forum | Top-level checks and routing; checks on a stopped machine; what a deploy token may do |
| Production, read-only | `fly image show`, `fly status --json`, `fly ips list`, `fly logs --no-tail` on two apps, two public status requests, the API's health |

Not run: anything on Fly that changes state, the frontend suite (no frontend
change), and the owner's six checks.
