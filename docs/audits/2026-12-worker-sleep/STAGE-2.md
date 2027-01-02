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

## Later (2027-01-02): deployed, and the six checks passed

Added after the fact. Everything above is as it was written on 2027-01-01.
Times are UTC; the deploy was late on 2027-01-01 and the checks ran into
2027-01-02.

**Deployed as `acfdd73`**, deploy #185 (run `53218301854`), green in 2m 40s:
`test`, `deploy-api`, `deploy-worker` and `deploy-titiler`. The API's health
reads `acfdd73`, built 2027-01-01T23:47:49Z (the owner's reviewer, 23:49Z).
The worker's image reads `GH_SHA=acfdd73` (`fly status --json`, 23:59Z). **The
worker sleeps.**

### The three claims that were unproven

| Claim | Now | Seen in |
|---|---|---|
| A worker that exits with code 0 by itself stays stopped | **Holds** | Four stops. After each, Fly's runner logged `machine exited with exit code 0, not restarting`. |
| The worker's deploy token may run `flyctl machine start` | **Holds** | Deploy #186: `857274c1e0ee68 has been started`. Fly's event: `start`, `starting`, source `user`. |
| `flyctl status --json` reports the check as `checks[].name == "ready"`, `status == "passing"` | **Holds** | The step passed on it in #185 and #186. A stopped machine reads `warning`, "the machine hasn't started". |

### The checks

| # | Check | Result | When |
|---|---|---|---|
| 1 | The run is green | **Passed.** Last step: `ready on acfdd73…: 857274c1e0ee68`, no start attempt. The worker was running, so `flyctl deploy` restarted it and waited on `ready` itself | #185, 23:45:56 to 23:48:36 |
| 2 | Stops by itself with exit code 0 and stays stopped | **Passed.** Four stops, table below. Two clean reads 15 minutes after a stop | 23:58:30 to 01:26:26 |
| 3 | A new address wakes it | **Passed.** Run `5fe1369d`; the first task started 8.2 s after `created_at` | 00:02:17 |
| 4 | A deploy that begins with the machine stopped ends green | **Passed.** #186, a forced manual run, green in 2m 47s. It started the machine and read it ready 13 s later | 00:15:34 to 00:18:21 |
| 5 | A script over `fly ssh` is not cut off | **Passed.** `sleep 900` ran all 905 s and returned 0; the worker stopped 9 m 53 s after it ended | 00:44:49 to 01:10:05 |
| 6 | Still private | **Passed.** One address, `fdaa:58:2ead:0:1::3`, `private ingress`. From outside, `plotline-worker.fly.dev` and `plotline-worker.flycast` do not resolve | 23:59:46, 01:26:26 |

Checks 1, 3 and 4 were run by the owner and the owner's reviewer. Checks 2, 5
and 6 were run by a session, read-only except for check 5's wake.

### Check 2: the four stops

| | Up because | `ready.` | `Worker idle, stopping` | Machine's exit | Slept until |
|---|---|---|---|---|---|
| 1 | Deploy #185 | 23:48:27.2 | 23:58:27.5 | 23:58:30.5 | 00:02:17, check 3's search: 3 m 47 s |
| 2 | Check 3's search | 00:02:24.6 | 00:12:55.0 | 00:12:58 | 00:18:06, check 4's deploy: 5 m 8 s |
| 3 | Deploy #186 | 00:18:14.2 | 00:28:14.6 | 00:28:18 | 00:44:54, check 5's wake: 16 m 36 s |
| 4 | Check 5 | 00:45:01.7 | 01:10:02.3 | 01:10:05.4 | Still stopped at the last read, 16 m 21 s later |

- **Each exit had code 0**: `Main child exited normally with code: 0`, then
  the runner's `machine exited with exit code 0, not restarting`.
- **Every start has a known cause.** Fly's events name the proxy for check 3
  and check 5 and `user` for check 4; the API's log has the search, and run
  #186 has the start. Nothing started the machine by itself.
- **The reads.** 23:59:32: stopped, 1 m after stop 1. 00:15:02: stopped after
  stop 2; stop 1's sleep had been ended by check 3. 00:29:25: stopped after
  stop 3; stop 2's sleep had been ended by check 4. **00:44:39: stopped,
  16 m 21 s after stop 3, no event and no log line since.**
  **01:26:26: stopped,
  16 m 21 s after stop 4, no event and no log line since.**
- **Stops 1 and 3 came 10 m 0.3 s after `ready.`**, with no work and no wake
  in between.

### Check 3: what the logs add

The owner's reviewer entered a new address in one go, with no autocomplete.
Parcel `8d9f2fb0`, run `5fe1369d`. The reviewer's numbers, from `created_at`:
first task started 8.2 s, first images 11.3 s, finished 64.1 s, of which
`usgs_topo` took 63.9 s. On the page, from Enter: geocode answer 2.5 s, first
cards 12.9 s, complete 66.5 s.

| Wake line in the API's log | Sent | Answered |
|---|---|---|
| `reason=search status=200 elapsed_ms=5699` | 00:02:17.164, 2 ms after `Geocode request received` | 00:02:22.863 |
| `reason=dispatch status=200 elapsed_ms=11358` | 00:02:19.326, with `Timeline task dispatched` | 00:02:30.685 |
| `reason=dispatch_again status=200 elapsed_ms=20` | 00:02:40.687, 10.0 s after the first was answered | 00:02:40.707 |

- **The search wake went out 2.16 s before the dispatch.** That is what the
  wake at the start of a search bought this run.
- **Boot:** Firecracker's line 00:02:17.478, `ready.` 00:02:24.595, so 7.1 s.
  The listener was up 2.2 s before `ready.`. The task was received 58 ms
  after `ready.`, 5.3 s after its dispatch.
- **The machine had been stopped for 3 m 47 s.**
- The reviewer gives 00:02:10 for the search; the API's log has the request
  at 00:02:17.16.
- Against stage 1's pasted search: first task 8.2 s against 9.7 s, first
  images 11.3 s against 13.2 s. One run each.

### Check 4: what the run shows

Deploy #186 (run `53221580011`), `workflow_dispatch` with `force_deploy`. The
machine had been stopped since 00:12:58.

    00:18:05.88  attempt 1: starting 857274c1e0ee68
    00:18:07.84  857274c1e0ee68 has been started
    00:18:08.12  attempt 1: no ready worker on acfdd73…
    00:18:13.63  attempt 2: no ready worker on acfdd73…
    00:18:19.11  ready on acfdd73…: 857274c1e0ee68

Fly's events: `update` and `promote` with the machine `stopped` at 00:18:02,
then `start`, source `user`, at 00:18:06. The worker logged `ready.` at
00:18:14.2 and stopped itself 10 minutes later.

### Check 5: the script

| Time | What |
|---|---|
| 00:44:49 | `curl …/api/v1/health`: `acfdd73` |
| 00:44:52 | From the API machine, `curl http://plotline-worker.flycast/`: `200` in 5.98 s. The worker had been stopped 16 m 36 s |
| 00:44:54 | Fly's event: `start`, source `proxy`. `ready.` at 00:45:01.7, 6.9 s after Firecracker's line |
| 00:45:04 | `fly ssh console -a plotline-worker -C "sleep 900"` begins |
| 00:45:31 | Worker: `Idle exit held`, `held_by="another process: sleep 900"` |
| 00:58:32 | Read: `started`, `ready` passing. 13 m 30 s after `ready.`, past the idle period |
| 01:00:09 | The ssh command returns, exit code 0, after 905 s |
| 01:10:02 | Worker: `Worker idle, stopping`, 9 m 53 s after the script ended |
| 01:10:05 | Exit code 0, `not restarting` |

### The owner's calls

All four flagged choices stand, by the owner, 2027-01-02:

1. The wake at the start of a search (`a873de8`).
2. CLAUDE.md lets a session wake the worker from the API machine.
3. The `ready` health check.
4. Titiler redeployed for a comment. Accepted because its image is pinned by
   digest. A Stapleton NAIP tile answered 200 after the restart.

### Found during the checks, not fixed

- **The idle period runs from the last look that saw the work, not from its
  end** (SL-15). Stop 2 came 9 m 33 s after its task ended, and stop 4 came
  9 m 53 s after the script ended. The worker looks every 30 s and stamps the
  time when it sees work, so a stop comes 9.5 to 10 minutes after work ends,
  and 10 to 10.5 minutes after a wake. Section 5 above says "10 to 11 minutes
  after its last work"; that is wrong by up to 90 s. Nothing is lost by it:
  the worker never stops with work in hand.
- **Section 5's check 2 expects a `Warm shutdown` line. There is none.**
  Celery prints that from its signal handler, and the idle exit sends no
  signal. What shows the stop is `Worker idle, stopping`, then
  `Main child exited normally with code: 0` about 3 s later.
- **Fly logs `Health check 'ready' … has failed` as an error at every stop
  and in the first seconds of every boot.** Expected: the listener is not up
  for the first 4 to 5 s, and a stopped machine answers nothing. Nothing acts
  on it. It is noise for anyone reading the log (SL-14).
- **One dispatch wake took 11.4 s** (check 3), while the search wake in
  flight beside it took 5.7 s. Both were 200 and nothing waited on either.
  Not explained. The listener answers one connection at a time and drops a
  silent one only after 5 s, so a held connection would delay the next; the
  proxy's own retry timing for a second request during a start is the other
  candidate. A wake held past 20 s would be logged as failed though the
  machine had started (SL-16).
- **A machine stopped for hours has still not been measured.** The longest
  here was 16 m 36 s, and its wake answered in 5.98 s.

## Later (2027-01-02, second addition): a correction, the owner's calls, one more read

**Correction: the push of `bdf45c0` was not a docs-only run.** The session that
wrote the record above reported that the push "should not trigger a deploy",
because it touched only `docs/` and `CLAUDE.md`. That was wrong, and the
owner's reviewer read it the same way.

- **What happened:** deploy #187 (run `53229784885`) deployed all three apps,
  green in 3m 3s.
- **Why:** the run before it was #186, the manual forced deploy of check 4.
  The workflow takes its diff base only from a previous run that was a green
  push. With no base it treats everything as changed. `deploy.yml` says so in
  its header; the session did not read it before answering.
- **The code is the same as `acfdd73`.** `bdf45c0` changed documents only.
- **Production is on `bdf45c0`.** The API's health reads it, built
  2027-01-02T01:32:58Z, and a Stapleton NAIP tile answered 200 (the owner's
  reviewer, 01:34Z). The worker's image reads `GH_SHA=bdf45c0`
  (`fly status --json`, 04:10Z).
- **It started the sleeping worker once more**, as a deploy does: Fly's events
  have `update` and `promote` with the machine `stopped` at 01:33:18, then
  `start`, source `user`, at 01:33:22.
- **CLAUDE.md's deploy paragraph now says it:** the first push after a manual
  Deploy run deploys all three apps, whatever it changes.

**One more read, 2027-01-02T04:10:02Z, nothing sent to the worker.**

| | |
|---|---|
| State | `stopped`, `ready` reads `warning` |
| `ready.` after deploy #187's start | 01:33:29.6, with `seconds_before_ready` 2.1 |
| `Worker idle, stopping` | 01:43:29.9, which is 10 m 0.3 s after `ready.` |
| Exit | Code 0 at 01:43:33.7; Fly's runner: `not restarting` |
| Since | No event and no log line. Stopped for 2 h 26 m |

That is the fifth stop since sleep went live, and the longest the machine has
been seen stopped.

**The owner's calls, 2027-01-02:**

1. **SL-15: not built, accepted as it is.** A stop 9.5 to 10 minutes after
   work ends loses nothing, and CLAUDE.md says 9.5 to 10.
2. **SL-16: stays open, as low.** Seen once, both wakes answered 200, and
   nothing waits on either.
3. **The health-check error lines at every stop and boot:** noted in SL-14,
   nothing to do.
