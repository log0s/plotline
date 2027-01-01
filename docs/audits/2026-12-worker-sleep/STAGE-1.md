# SL-9 stage 1: the wake path (2026-12-31)

Built on branch `sl-9-stage-1-wake`, from `main` at `aa82cd2`. Not merged, not
pushed, not deployed. Production is on `c8a5143` (both worker machines, read
with `fly image show`, 2027-01-01T05:10Z).

| Commit | What |
|---|---|
| `ed8752c` | `feat(worker): wake listener, idle exit and Fly service (SL-9)` |
| `ff40ad0` | `feat(api): wake the worker at dispatch, on a poll and on typing (SL-9)` |
| `a9d5939` | `test(api): a job that was not queued claims no wake (SL-9)` |

**The worker still never stops.** `WORKER_IDLE_EXIT_MINUTES` is set nowhere.
Stage 2 is not in this work.

**The two untested claims are still untested**, and nothing built here relies
on either: that a Flycast request starts a stopped machine of this app, and how
long the proxy holds that request. The gate in section 4 tests both.

**[V]** = verified here (command run or source read). **[D]** = Fly's docs or
forum say so. **[I]** = inferred.

## 1. The plan's claims at HEAD

| Plan's claim | Now | How it was checked |
|---|---|---|
| A Flycast request starts a stopped machine (§3) | **Untested.** Documented [D] | "When a request arrives and no Machine is running, Fly Proxy starts a stopped Machine"; private apps need "a Flycast private IPv6 address" (docs.fly.io/launch/autostop-autostart). Gate G3. |
| How long the proxy holds the request (§8) | **Untested.** No number in the docs [D] | A forum post by the proxy's developer: up to 15 connection attempts while it starts a machine; one user's log shows 38 s. Gate G3 reads it. |
| Flycast avoids the IPv6 problem of `c6213d5` (§3) | **Untested.** Documented [D] | "Your app to bind to `0.0.0.0:port`" (docs.fly.io/networking/flycast). The listener binds `0.0.0.0:8080`. Gate G1. |
| `auto_stop_machines = "off"` with `auto_start_machines = true` is a documented pattern (§2) | Holds [D] | "If your app already shuts down when idle, then you can set `auto_start_machines = true` and `auto_stop_machines = "off"`" (same page). |
| Celery stops itself with code 0 through `state.should_stop = 0` (§3) | Holds [V] | Celery 5.6.3, production's command, real Redis, prefork: exit code 0. Also a test that runs a real worker process. |
| `SIGINT` makes Celery exit 1 (§3 trap) | Holds [V] | Run locally: one `SIGINT` exits 1, one `SIGTERM` exits 0. New: a second `SIGINT` exits 0 (SL-12). |
| Fly leaves a machine stopped after exit 0 under `on-failure` (§3) | Holds [D], policy now read [V] | Both machines: `on-failure`, 10 retries (`fly status --json`). The plan had this as not checked (§8). |
| Stopping loses no queued work (§3) | Not re-run | One local run: queued with the worker stopped, completed after it started. The plan's 200-message test was not repeated. |
| Boot takes 9.1 to 9.7 s (§3) | Not re-read | Without mingle the local boot is about 1 s shorter. Gate G3 measures production. |
| Adding a service clears the standby flag (§3 trap) | Holds [V][D] | flyctl 0.4.123 `machines_launchinput.go:199`. New [D]: flyctl from 0.5.15 creates no standbys at all; CI pins 0.4.123. |
| The worker has no addresses, and flyctl adds them only on a first deploy (§3) | Holds [V] | `fly ips list`: none. `deploy_first.go:31`. The deploy now also passes `--no-public-ips`. |
| The status route can re-wake; the page polls every 2 s (§4) | Holds [V] | `queries.ts`: 2 s, and it gives up 45 minutes after the run was created. |
| The janitor fails an unread row "after 45 minutes" (§4) | **Corrected earlier** | It does that at the next worker boot (SL-9 note 2). Unchanged here. |
| An ssh command is a child of hallpass, outside Celery's tree (§5) | Holds [V] | Read on the worker, 2027-01-01T05:10Z: `/fly/init` (1), `/.fly/hallpass`, Celery and two children; the probe itself was hallpass's child. 67 kernel threads have an empty command line. |
| `fly ssh` cannot reach a stopped machine (§5) | Holds [D] | "one of the app's started Machines" (docs.fly.io/flyctl/ssh-console). |
| `dispatch_timeline_task` is the only place work is queued (§6) | Holds [V] | `_publish_timeline_task` has one caller. Its callers: two routes, the backfill, three scripts. Batch 1 changed the publish, not this. |
| Send the wake "after the response" (§4) | **Changed** | It goes out from its own thread at dispatch. See deviations. |
| Which machine `fly scale count 1` keeps (§8) | **Now read** [V] | The first one the API lists is destroyed, with kill, whatever its state (SL-11). |
| The three Celery flags cut a third of idle Redis commands (§7) | Holds [V] | Measured 120 s, idle local worker: 68 a minute with them, 97 without (2026-12-24). `PUBLISH` goes to 0. |
| The worker's Redis connections have no socket timeout, so no suspend (§2) | Holds [V] | `publisher_connection` sets timeouts for the publisher only. |
| Draft predictions (§6) | **Dropped** | By the owner. The gate measures. |

## 2. What was built

### Item 1: the listener

`backend/app/tasks/idle.py`. An HTTP listener on `0.0.0.0:8080`, on a thread of
the worker's main process. `GET` and `HEAD` answer 200 with an empty body;
anything else gets 501. It starts at `celeryd_init`: before the pool forks and
before the broker connection. At `ready` the worker logs
`Wake listener up ... seconds_before_ready=<n>` (1.2 s locally with mingle,
0.2 s without). A port that cannot be bound is logged and the worker carries on.

### Item 2: the idle exit

Same file. Off unless `WORKER_IDLE_EXIT_MINUTES` is set. Every 30 s, on the
worker's own timer:

1. Busy, and the wait starts again, if a task is received or running, a task
   was accepted since the last check, or a process exists that is not
   `/fly/init`, `/.fly/hallpass`, a kernel thread, or the worker's own tree.
2. Not yet, if less than the idle period has passed since it was last busy or
   since the last wake request.
3. Held, if Redis has a message in `celery`, an entry in `unacked`, or does
   not answer. Redis is asked last because it is the only check that costs
   commands.
4. Otherwise it sets `celery.worker.state.should_stop = 0`, once. Celery does
   a warm shutdown and the process exits 0.

It logs `Idle exit held` with the reason when the reason changes, and
`Worker idle, stopping` when it stops.

### Item 3: the wake

`backend/app/services/worker_wake.py`. `wake_worker(reason)` sends
`GET $WORKER_WAKE_URL` from its own thread and returns at once.

| From | When | Bound |
|---|---|---|
| a. `dispatch_timeline_task` | After the publish, outside its error handler | One per dispatch |
| b. Status route | Run is `queued` and was created over 15 s ago | One per 15 s |
| c. Autocomplete route | Every request, before the cache is read | One per 60 s, and none if any wake went out in the last 60 s |

The same rules for all three:

- **A failed or slow wake never fails the request and never touches the row.**
  The request thread makes no network call for the wake.
- **Delay to the answer: the time to start a thread.** No network wait at all.
  The thread itself gives up after 5 s to connect and 20 s for an answer.
- **It is logged.** `Worker wake answered` with `reason`, `status` and
  `elapsed_ms` (info for 200, error otherwise), or `Worker wake failed` with
  the error's name, as an error. A wake held back by its window is not logged.
- **The window is per API process.** Production runs one.
  `docker-compose.prod.yml` runs four.
- `WORKER_WAKE_URL` unset means no wake. It is set in `fly.toml` and for the
  local API in `docker-compose.yml`. It is not set on the worker, so scripts
  there send none.

**What an unneeded wake costs.** In stage 1: one request, answered in
milliseconds, no Redis command, no database query. Once the worker may stop
itself: one idle period awake. The worst case, a crawler on autocomplete all
day, is a worker that never sleeps, which is what it costs today.

**A wake at the start of a search was not built.** The owner's bar was a second
or more. The Census geocoder answered six public landmark addresses in 0.33 to
0.56 s from the local API container, so it would buy about half a second.
Production's number is readable at the gate: the API's
`Geocode request received` and `Timeline task dispatched` lines.

### Item 4: Fly config and the deploy

`fly.worker.toml`: a `[[services]]` block (`internal_port = 8080`, port 80 with
the `http` handler, `auto_stop_machines = 'off'`, `auto_start_machines = true`,
no checks) and `[[restart]]` with `policy = 'on-failure'`, `retries = 10`.
Both flyctl 0.4.123 (CI's, checksum-verified) and 0.5.42 (the owner's)
validate the file.

`deploy.yml`: the worker's deploy gains `--ha=false` and `--no-public-ips`.

- **The standby.** With a service, the next deploy removes its standby
  designation and it becomes an ordinary stopped second worker that the proxy
  may start. So it is removed before the deploy (section 4, step 2).
- **The worker-up step.** Unchanged, and still right: the worker is always on
  and a deploy restarts a started machine. Its filter still refuses a standby.
  Its comment now says stage 2 must start the machine first.
- **The scripts' SHA gate.** Unchanged. It reads the image of the machine it
  runs on. With one machine that is the only image (DG-6).

### Item 5: the three flags

`--without-gossip --without-mingle --without-heartbeat` are on the worker's
command in `fly.worker.toml` and `docker-compose.yml`. Nothing reads them: the
worker-up step asks Fly, the scripts' gate reads the image, and no code calls
Celery's inspect or control.

### Delete-the-fix

Each fix was removed in turn and the named test failed. All 34 removals
failed a test.

| Fix removed | Test that fails |
|---|---|
| Task-in-hand check | `test_no_stop_while_a_task_runs` |
| `unacked` check | `test_no_stop_while_unacked_is_not_empty` |
| Queue check | `test_no_stop_while_a_message_is_queued` |
| "Redis did not answer" check | `test_no_stop_when_redis_cannot_say` |
| Other-process check | `test_no_stop_while_another_process_exists` |
| Unreadable `/proc` check | `test_no_stop_when_the_process_list_cannot_be_read` |
| Wake restarts the wait | `test_a_wake_request_restarts_the_wait` |
| init and hallpass are Fly's | `test_a_machine_running_only_the_worker_has_no_other_process` |
| Own tree is not "another" | same |
| `should_stop = 0` changed to 1 | `test_the_stop_is_a_warm_shutdown_with_exit_code_0` |
| `should_stop = 0` replaced by `SIGINT` | `test_a_real_worker_that_goes_idle_exits_0` |
| Shutdown asked once | `test_an_idle_worker_stops_once` |
| Listener notes the wake | `test_the_listener_answers_200_and_notes_the_wake` |
| Bind failure is not fatal | `test_a_port_that_is_taken_does_not_stop_the_worker` |
| Dispatch's wake call | `test_a_dispatch_wakes_the_worker` |
| Wake moved above the publish | `test_a_job_that_was_not_queued_sends_no_wake` (and the one above) |
| `except httpx.HTTPError` in the wake | `test_a_failed_wake_fails_neither_the_post_nor_the_row` |
| The wake's own thread (sent inline) | `test_the_post_does_not_wait_for_the_wake`, `test_the_autocomplete_answer_does_not_wait_for_the_wake` |
| `except RuntimeError` at thread start | `test_a_wake_that_cannot_be_started_fails_neither_the_post_nor_the_row` |
| Status route's call | `test_the_status_route_wakes_again_for_an_old_queued_run` |
| The 15 s age check | `test_the_status_route_does_not_wake_for_a_fresh_queued_run` |
| The `queued` check | `test_the_status_route_does_not_wake_for_a_run_a_worker_has` |
| The status route's window | `test_a_polling_page_sends_one_wake_per_window` |
| Autocomplete's call | `test_a_burst_of_autocomplete_requests_sends_one_wake` |
| Autocomplete's window | same |
| Non-200 is an error | `test_an_answer_that_is_not_200_is_logged_as_an_error` |
| URL validation | `test_the_wake_address_must_be_a_url` |
| Service port 8080 | `test_fly_sends_wake_requests_to_the_port_the_listener_is_on` |
| `auto_stop_machines = 'off'` | `test_fly_starts_the_worker_and_never_stops_it` |
| `auto_start_machines = true` | same |
| `policy = 'on-failure'` | `test_an_exit_with_code_0_leaves_the_machine_stopped` |
| Compose command equals production's | `test_compose_runs_the_worker_with_production_s_command` |
| `--ha=false` | `test_worker_deploy_makes_one_machine_and_no_public_address` |
| `--no-public-ips` | same |

**One placement has no test of its own.** "Outside dispatch's error handler"
cannot be told apart by a test, because `wake_worker` cannot raise: its one
synchronous failure is caught inside it, and that catch has a test.

## 3. Item 6: behaviour once the worker can be asleep

Read in the code. Nothing was found wrong, so nothing was changed.

| Case | What happens |
|---|---|
| **A run whose wake fails** | The publish succeeded, so the job is in Redis and the row is `queued`. The open page polls, and after 15 s each poll window sends another wake. If nobody polls, it waits for the next wake from anyone. Started within 45 minutes: it runs. After 45 minutes: the next boot's janitor fails it. It has no task rows, so RT-3 counts it for nothing, and the next visit starts a new run at once. If the row is still `queued` and stale at that visit, DS-1 takes it over. |
| **The janitor** | Unchanged; it runs at `worker_ready`. Under stage 2 every wake is a boot, so it runs at every wake. DS-2 closes as covered when stage 2 is live. Nothing changes in stage 1. |
| **The limit of 30** | Unchanged. A run that is not picked up counts for its first 45 minutes. If wakes failed entirely under stage 2, the 31st new address inside 45 minutes would get the 503. Existing addresses are never affected. |
| **The page polling a queued run (NV-30)** | The poll is what re-wakes. A tab left on a run whose job was lost would, under stage 2, keep the worker awake until the page gives up at 45 minutes. A client that never gives up would keep it awake for good. Bounded by today's bill. |
| **`requeue_parcels.py` and other `fly ssh` scripts** | Nothing changes in stage 1. Under stage 2 the machine must be started first, and `fly ssh` cannot do that; CLAUDE.md will need the step. Once a script runs, the idle exit holds for as long as its process exists and for a full idle period after. The scripts' dispatches send no wake (no URL on the worker) and need none. The SHA gate reads the image and asks no process. |

## 4. The owner's steps

Listed, not run. Machine ids are as read on 2027-01-01T05:10Z: `857274c1e0ee68`
is started, `e7845415f57728` is the stopped standby.

### Before the deploy

**Step 1. The private address.**

    fly ips allocate-v6 --private -a plotline-worker

- Prints: a one-row table with an `fdaa:` address of type private.
- Check: `fly ips list -a plotline-worker` shows that one row and nothing else.
- Undo: `fly ips release <the address> -a plotline-worker`.
- Cost: none expected [I]. Fly's pricing page charges only for a dedicated
  IPv4 and does not name Flycast; flyctl asks to confirm a charge for
  `allocate-v4` and not for this. **If flyctl asks about a charge, stop.**

**Step 2. Remove the standby.** Look first: `fly status -a plotline-worker`.

Recommended, because it names the machine:

    fly machine destroy e7845415f57728 -a plotline-worker

The command the plan named:

    fly scale count 1 -a plotline-worker

- `scale count` prints `App 'plotline-worker' is going to be scaled according
  to this plan:` and `-1 machines for group 'worker' on region 'lax' ...`,
  then asks `Scale app plotline-worker?`. After a yes:
  `Destroyed <id> group:worker region:lax ...`. **That last line is the first
  place it names the machine.** It destroys the first machine the API lists,
  with kill (SL-11). Today the standby is listed first; nothing promises that.
- Which machine is left: `857274c1e0ee68`, if the standby was the one removed.
- Confirm it is running: `fly status -a plotline-worker` shows one machine,
  `857274c1e0ee68`, `started`. `fly logs -a plotline-worker` shows work or an
  idle worker, not a boot.
- If the running one was destroyed instead:
  `fly machine start e7845415f57728 -a plotline-worker`. It has the same
  image. Jobs queued meanwhile wait in Redis.
- **Undo: there is none with flyctl 0.5.42.** `fly machine clone --standby-for`
  is deprecated and ignored, so a standby cannot be made again. A clone gives
  an ordinary second machine. What is given up is a spare if the host fails,
  which the plan accepted, and the deploy would have ended the standby anyway.

**Step 3. Verify the worker is private, before and after the deploy.**

- `fly ips list -a plotline-worker`: one private v6. No v4, no public v6.
- From outside Fly: `curl -m 5 http://plotline-worker.fly.dev/` must fail. Today
  it fails with curl's exit code 6, could not resolve host.
- `plotline-worker.flycast` must not resolve from outside Fly. Today it does
  not.

### The gate, after the deploy

**G1. The API reaches the worker over Flycast** (worker running).

    curl -s https://log0s-plotline-api.fly.dev/api/v1/health | jq .version.sha
    fly ssh console -a log0s-plotline-api -C "curl -s -o /dev/null -m 10 -w '%{http_code} %{time_total}s\n' http://plotline-worker.flycast/"

Pass: `200`. The same command form, pointed at the API's own health route,
answered `200 0.34s` on 2027-01-01. Or type three letters in the search box and read
`fly logs -a log0s-plotline-api` for
`Worker wake answered ... reason=autocomplete status=200`.
If this fails, stop here. Nothing was stopped.

**G2. Stop the worker by hand.**

    fly machine stop 857274c1e0ee68 --signal SIGTERM -a plotline-worker
    fly status -a plotline-worker

`SIGTERM` makes Celery exit 0, the same exit stage 2 will make (SL-12). Pass:
`stopped`, and still `stopped` 30 s later.

**G3. Search A: a new address, pasted and submitted at once.** Take
`timeline_request_id` from the `POST /geocode` answer in the browser's network
tab; `is_new` must be `true`.

**G4. When A has finished, stop the worker again** as in G2.

**G5. Search B: a different new address, typed at normal speed.**

For each search, the three numbers come from one public request:

    curl -s https://log0s-plotline-api.fly.dev/api/v1/timeline-requests/<id> | jq -c 'def t: sub("\\.[0-9]+"; "") | fromdateiso8601; (.created_at | t) as $q | {status, queued_to_processing_s: (([.tasks[] | .started_at // empty | t] | min) - $q), first_image_s: (([.tasks[] | select(.source != "census" and .source != "property" and (.items_found // 0) > 0) | .completed_at // empty | t] | min) - $q), start_to_finish_s: ((.completed_at | t) - $q)}'

| Number | Where it is read |
|---|---|
| Queued to processing | `created_at` to the earliest task `started_at`. Whole seconds. |
| Time to the first image | `created_at` to the first imagery source that finished with items. The page shows it at its next 3 s poll. |
| Start to finish | `created_at` to `completed_at`. The always-on median was 37 s. |
| How long the proxy held the wake | API log: `Worker wake answered reason=dispatch ... elapsed_ms=<n>`. A `Worker wake failed error=ReadTimeout` beside a machine that did start means it held over 20 s. |
| What typing bought (B only) | API log: the time of `reason=autocomplete` against the time of `Timeline task dispatched`. |
| Boot | Worker log: Fly's start line to `ready.`, and `Wake listener up ... seconds_before_ready`. |

**The gate passes** if both runs reach `processing` with nobody starting the
machine by hand. Whether B's numbers are good enough for stage 2 is the
owner's call; nothing here predicts them.

### If the gate fails

Nothing is lost if the machine is started within 45 minutes of the search.

1. `fly machine start 857274c1e0ee68 -a plotline-worker`, then confirm
   `started` with `fly status`.
2. The queued job is in Redis with no expiry and runs at boot. Check it with
   the request above.
3. Past 45 minutes the boot's janitor fails the run. It shows as failed, counts
   for nothing toward the retry limit, and opening the address again starts a
   new run at once.
4. Keep for diagnosis: the API's `Worker wake` lines, `fly ips list`, and
   `fly status -a plotline-worker --json | jq '.Machines[].config.services'`.
5. The worker never stops itself in stage 1, so the deployed code can stay.
   Stage 2 does not start.

If the machine restarts by itself after G2, that answers SL-12's open question
and is worth writing down before going on.

## 5. Rollback

- **Lightest:** remove `WORKER_WAKE_URL` from `fly.toml` and deploy. No wake is
  sent. The listener stays and does nothing.
- **Full:** `git revert a9d5939 ff40ad0 ed8752c` and deploy, then
  `fly ips release <the address> -a plotline-worker`.
- No migration, no data written, no secret, no token change.
- The standby does not come back (section 4, step 2).

## 6. Deviations from the plan and the prompt

1. **The wake is sent from a thread at dispatch, not "after the response".**
   It keeps one mechanism for routes, services and scripts, and the answer
   still never waits.
2. **A wake request restarts the worker's idle wait.** The prompt says the
   listener "does nothing else". No work arrives there, but without this the
   worker could stop under a visitor who is typing. The cost: a timer that
   requests the listener keeps the worker awake, so the service has no checks.
3. **No wake at the start of a search.** Measured at about half a second.
4. **`--no-public-ips` on the worker's deploy.** Not in the plan. It turns
   "flyctl only does this on a first deploy" into a flag.
5. **`fly machine destroy` is recommended over `fly scale count 1`** (SL-11).
6. **The gate stops the worker with `SIGTERM`**, so the stop is a clean exit.
7. **Another process restarts the idle wait** instead of only holding it, so
   the machine stays up a full period after a script ends.
8. **`WORKER_WAKE_URL` is set for the local API** in `docker-compose.yml`, so
   the request production sends is exercised locally.
9. **The draft predictions are dropped**, by the owner.

## 7. Found and not fixed

- **A job published while the worker is stopping** (stage 2 only) stays in
  Redis. Only the status route's repeat wake brings the worker back; with no
  page open it waits for the next wake. In STATUS.md under SL-9.
- **The proxy's behaviour when the client gives up before the machine is up**
  is not documented. The wake thread waits 20 s, so it matters only if a boot
  takes longer.
- **Nothing documents whether anything requests a service's port when it has
  no checks.** If something does, the worker would never sleep under stage 2,
  and `Idle exit held` would not show it, because a wake request is "not idle
  yet" and is not logged. Stage 2 should watch for a worker that never stops.
- **flyctl differs between CI (0.4.123) and the owner's machine (0.5.42).**
  From 0.5.15 flyctl makes no standbys and ignores `--standby-for`.
- **The deploy jobs for the API and the worker run side by side.** While the
  API is new and the worker is old, wakes fail and are logged as errors.
  Harmless, and worth knowing when reading the log.
- **The test suite's app start-up still tries a real Planetary Computer
  connection**, which `pytest-socket` blocks; it prints
  `Task exception was never retrieved` for `_mint_at_startup`. Seen on `main`
  too. Not looked into.
- **Stage 2's list**, unchanged: start the worker in `deploy-worker` and check
  it is ready; the wake step in CLAUDE.md's production access; the "always on"
  wording in `fly.titiler.toml`, SL-3, SL-5 and the topology note.

## 8. Checks run

| Check | Result |
|---|---|
| Backend suite, whole repository mounted | 1350 passed, 1 skipped. 41 tests are new. |
| `make lint` (ruff check, ruff format, mypy) | Clean |
| Delete-the-fix | 34 removals, 34 failures |
| `flyctl config validate`, 0.4.123 and 0.5.42 | Both files valid |
| Local worker, real Redis: idle exit | Exit code 0 after the idle period |
| Same, with an entry in `unacked` | Held: `1 unacknowledged` |
| Same, with another process running | Held; stopped one idle period after it ended |
| Local: two autocomplete requests | One wake, answered 200 in 7 ms |
| Local: new address with the worker stopped | Wake failed and was logged; run stayed `queued`; re-wake at 18 s; run completed after the worker started |
| Local: `SIGTERM` and `SIGINT`, once each | Exit 0 and exit 1 |
| Idle Redis commands with the flags, 120 s | About 68 a minute |
| Production, read-only | `fly image show`, `fly ips list`, `fly status --json`, one process listing over `fly ssh console -C` |

Not run: anything on Fly that changes state, the frontend suite (no frontend
change), and the plan's 200-message stop test.

## Later (2027-01-01): deployed, and the gate passed

Added after the fact. Everything above is as it was written on 2026-12-31.

**Deployed as `63ae027`**, deploy #184 (run `53212279414`), green in 2m 36s.
Read after it: the API's health reports `63ae027`, built 2027-01-01T22:54:54Z;
`fly image show -a plotline-worker` reads `GH_SHA=63ae027` on the one machine.

**The owner's steps before the deploy.** Private address `fdaa:58:2ead:0:1::3`
allocated; flyctl asked about no charge. The standby `e7845415f57728` was
destroyed. One machine is left, `857274c1e0ee68`. Read at 23:08Z: `fly ips
list` shows that one address, type `private ingress`, and nothing else;
`fly status --json` shows one machine, no standbys, the service on 8080 with
autostart on and autostop off, restart policy `on-failure`.

**Both untested claims now hold.** A Flycast request starts a stopped machine
of this app, and the proxy held the request until the listener answered: 5.3 s
and 5.4 s, each answered 200. The wake's own thread waits 20 s.

### What the owner and the reviewer measured

| | Search A: pasted, submitted at once | Search B: typed at normal speed |
|---|---|---|
| Parcel, run | `53feeb7b`, `77d8638d` | `f6d223e2`, `55aa2071` |
| First task started, from `created_at` | 9.7 s | 2.2 s |
| First images | 13.2 s | 5.9 s |
| Finished | 50.7 s | 79.8 s, of which `usgs_topo` took 79.6 s |
| On the page, from Enter | geocode answer 2.5 s, first cards 16.4 s, complete 53.1 s | not recorded |

G1, with the worker running: the curl from the API machine to
`http://plotline-worker.flycast/` answered 200 in 0.012 s. The owner's verdict:
it felt fine, and stage 2 goes ahead.

### What only the logs show

Read by a session on 2027-01-01 at 23:08Z with `fly logs --no-tail` on both
apps and `fly status --json`. Times are UTC. A wake's send time is its log
line's time less its `elapsed_ms`.

| | Search A | Search B |
|---|---|---|
| Worker stopped before it | **Yes.** The dispatch wake took 5,288 ms; a running worker answers in 12 to 27 ms. When it stopped is not in what was read | **Yes, for 3.8 s.** Stop asked 23:03:58; Celery exited with code 0 and the machine's exit is stamped 23:04:02.835; the first wake was sent 23:04:06.587 |
| Who started the machine | Fly's event: `started` 23:01:52 | Fly's events: `starting`, source `proxy`, 23:04:06; `started` 23:04:07 |
| Wake lines | `reason=dispatch status=200 elapsed_ms=5288` | `reason=autocomplete status=200 elapsed_ms=5446`, then `reason=dispatch status=200 elapsed_ms=27` |
| Autocomplete wake | None sent | One, 11.8 s before the dispatch |
| Fly's start line to `ready.` | **Not read** | 6.6 s (Firecracker's line 23:04:06.890; `ready.` 23:04:13.537) |
| `seconds_before_ready` | **Not read** | 1.9 |
| Wake sent to `ready.` | At most 8.5 s: the first task started then | 7.0 s |
| `ready.` to the dispatch | The job was already waiting | Ready 4.9 s before it; the task was received 19 ms after it |
| `Geocode request received` to `Timeline task dispatched` | 2.19 s | 1.38 s |

- **B counts.** The machine was stopped when B's first wake arrived, and the
  proxy is what started it.
- **Neither search woke a machine that had been stopped for long.** B's had
  been down 3.8 s. A's stop came after G1, whose ssh session opened at
  23:00:42, so it had been down under 70 s. A machine stopped for hours was
  not measured.
- **A's boot lines were not read.** `fly logs --no-tail` returns the last 100
  lines, and by 23:08Z the worker's began at 23:02:17. A's boot is bounded
  from outside: the listener answered 5.3 s after the wake was sent, and the
  first task started 8.5 s after it.
- **The janitor ran at B's boot** and found nothing.
- **No wake failed.** Four wake lines in the API's log since its deploy, all
  200: the three above and one at 22:56:31 with the worker running
  (`reason=autocomplete`, 24 ms).
- **A stopped machine stayed stopped** until a wake: SL-12 has what this does
  and does not answer.

**A decision above is overturned by these numbers.** Section 2 did not build a
wake at the start of a search, because the geocoder answered in about half a
second locally and the owner's bar was a second or more. In production the
time from `Geocode request received` to `Timeline task dispatched` was 2.19 s
and 1.38 s. The geocoder was 0.59 s and 0.38 s of that; the rest is the
database writes and the publish, which opens a new connection to Redis each
time. Stage 2's report takes this up.
