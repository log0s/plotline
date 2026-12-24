# Letting the Fly worker sleep: investigation and plan (2026-12-13)

Report only. No code, config or machine state was changed. Follows SL-3 and
SL-5 in `../2026-08-second-audit/STATUS.md`.

**[V]** = verified (command run, source read, or Fly's docs quoted).
**[I]** = inferred. Deployed SHA during this work: `039550b`.

## Verdict

**It can be done, and it is worth doing if about 10 extra seconds on a new
address is acceptable.** The worker should *stop itself* after 10 idle
minutes, and the API should wake it with a private HTTP request when it queues
work. Do not use suspend for it.

| | Today | Sleeping worker |
|---|---|---|
| Worker machine | about $8.30/month (ledger's figure) | about $0.10 to $0.15 (disk only) [I] |
| Idle Redis commands | about 4 million/month, about $8 | close to 0 |
| New address, start to finish | about 37 s (median) | about 47 to 50 s [I] |
| Address already in Plotline | no worker needed | no change |

## 1. How much the worker is used [V]

Read from production `timeline_requests`, in a read-only transaction.

- **5 runs in the last 60 days, 1 in the last 30.** Median run 37 s, longest
  40 s. Queue and unacknowledged messages were both 0.
- With a 10-minute idle limit, that is 5 wakes and 0.9 hours awake in 60 days.
- The gaps are days long, so nearly every new address would meet a sleeping
  worker. The extra wait is the normal case, not a rare one.

**Idle Redis traffic.** Measured for 60 s on a local worker with production's
flags: 61 `BRPOP` + 30 `PUBLISH` + 2 `PING`, about 1.5 commands a second, or
4 million a month. At Upstash's pay-as-you-go price ($0.20 per 100K) that is
about **$8 a month**.

- **The bill agrees.** The owner reports a steady average of about $8 a month
  (2026-12-13). Fixed plans start at $10, so this is pay-as-you-go [I], and
  nearly all of it is the idle worker.
- Production's `INFO` reported 5 to 6 commands a second, not 1.5. That rate
  would cost about $29 a month, so the bill supports 1.5.

## 2. Why not the obvious options

| Option | Verdict |
|---|---|
| Put the worker on `suspend` like the API | **No.** Fly's proxy counts only its own traffic, so it can freeze a run halfway. On resume, Celery's Redis socket may be dead, and it has no timeout (`kombu/transport/redis.py:646`): the SL-7 hang again [I]. |
| API starts the worker through Fly's Machines API | **No.** It needs a Fly token on the public API app. SEC-19 just narrowed those tokens. |
| Run Celery inside the API machine | **No.** The API has 512 MB, and the worker was OOM-killed at that size. The proxy could also suspend it mid-run. |
| **Worker stops itself, private request wakes it** | **Yes.** Fly documents this pattern: `auto_stop_machines = "off"` with `auto_start_machines = true`. No token needed. |

## 3. What has to be true, and whether it is

| Claim | Result |
|---|---|
| A private Flycast request can start a stopped machine | Documented [V docs]. **Not tested here.** |
| Flycast avoids the IPv6 problem that reverted `.internal` in `c6213d5` | The docs require binding `0.0.0.0`, not IPv6 [V docs]. **Not tested here.** |
| Celery can stop itself cleanly | Yes. Setting `state.should_stop = 0` exited with code 0 [V, local]. |
| Fly leaves it stopped after that | Yes for exit code 0 under `on-failure`, the documented default [V docs]. |
| Stopping loses no queued work | 200 messages sent while the worker stopped itself: 76 ran, 124 stayed queued, 0 lost. The next start ran all 124 [V, local]. |
| Boot time | 9.1 s and 9.7 s from machine start to `ready` in two production deploys [V]. Waking adds Fly's own start time [I]. |

**Trap: `SIGINT` is the wrong way to stop it.** Fly's default stop signal makes
Celery exit with code **1** (seen in production logs and locally), and
`on-failure` restarts that. The worker must exit 0 from inside.

**Trap: adding a service changes the standby.** flyctl clears the standby flag
once the app has a service (`machines_launchinput.go:198`, v0.4.123). The
second machine becomes an ordinary worker, and the proxy may start either one.
Go down to 1 machine and add `--ha=false`, as the API and Titiler already do.
The cost is the same one accepted there: no spare if the host fails.

**Not a trap: public exposure.** The worker has no IP addresses [V], and flyctl
adds them only on an app's first deploy (`deploy_first.go:31`).

## 4. What it does to SL-5 (the silent 202)

SL-5 is rare today because the worker is always on. Sleep removes that, so the
wake has to be reliable.

| Failure | What covers it |
|---|---|
| The wake request fails | `GET /timeline-requests/{id}` wakes again when a row has been `queued` for over 15 s. The open page already polls it every 2 s. |
| A job arrives while the worker is stopping | Same. The message stays in Redis (section 3). |
| Wake fails and the visitor closes the page | **Not covered.** The message waits for the next wake. After 45 minutes the janitor fails the row, and the next visit starts a new run. Same as SL-5 today, and visible. |
| A run is killed and its message is unacknowledged | The worker stays awake while `unacked` is not empty, so Redis can redeliver it after about an hour, as today. |
| Redis is down during the idle check | Stay awake. The only cost is money. |

The wake must not delay the POST: send it after the response, and log failures
as errors. Don't fail the row when one wake fails, because polling retries it.

## 5. What it does to SL-3 (scripts over `fly ssh`)

SL-3 says to run scripts on the worker because it is always on. Two changes:

1. **The worker must not stop under a running script.** In production, an ssh
   command is a child of `/.fly/hallpass`, outside Celery's process tree [V].
   A detached script may be re-parented to init [I]. So the rule is: any
   process other than init, hallpass and Celery's own tree keeps it awake.
   That needs nothing from the person running the script.
2. **`fly ssh` can't reach a stopped machine** [I]. Wake it first. Sessions
   can't run `fly machine start`, so they would request the wake URL from the
   API machine, after `/health` wakes that. CLAUDE.md's "Production access"
   section needs this step.

`fly image show` reads the SHA without waking anything.

## 6. Plan

Two deploys, so the wake path is proven while the worker is still always on.

**Stage 1: add the wake path. The worker still never stops.** About 2 to 3
hours of session time.

1. Worker: a small HTTP listener on `0.0.0.0:8080` that answers 200 and does
   nothing else. It starts before Celery is ready, so the proxy isn't kept
   waiting.
2. Worker: the idle check, off unless `WORKER_IDLE_EXIT_MINUTES` is set. It
   stops the worker only when nothing is running, `celery` and `unacked` are
   empty, and no other process exists (section 5).
3. API: wake from `dispatch_timeline_task`, the only place work is queued, and
   again from the status route.
4. `fly.worker.toml`: the service, `auto_stop_machines = "off"`,
   `auto_start_machines = true`, an explicit `on-failure` restart policy.
   `deploy.yml`: `--ha=false`.
5. Owner, before the deploy: `fly ips allocate-v6 --private -a plotline-worker`
   and `fly scale count 1 -a plotline-worker`. Then check which machine is left
   and that it is running.

**Gate:** the API reaches the worker over Flycast, and the owner stops the
worker by hand and a new address wakes it and completes. If not, stop here;
nothing has been lost.

**Stage 2: turn sleep on.** About 1 hour.

1. Set `WORKER_IDLE_EXIT_MINUTES = "10"` in `fly.worker.toml`. Removing that
   line is the rollback.
2. `deploy.yml`: start the worker after its deploy and check that it reports
   ready. A deploy leaves a stopped machine stopped
   (`machines_launchinput.go:283`), so without this a green run wouldn't prove
   the new worker boots (the SL-1 problem).
3. Update what says "always on": CLAUDE.md, the comments in `fly.toml` and
   `fly.titiler.toml`, SL-3, SL-5, and the topology note in STATUS.md.

**Tests that must fail with the fix removed:** does not stop while a task runs,
while `unacked` is non-empty, or while another process exists; exits 0; a
failed wake doesn't fail the POST or the row; the status route wakes again for
an old `queued` row and not for a fresh one.

**Draft predictions,** to be copied into STATUS.md before stage 2 runs:

- New address with the worker stopped: `queued` to `processing` in 10 to 15 s,
  finished in under 60 s. Over 30 s to `processing` falsifies it.
- The worker stops 10 to 11 minutes after its last run, with exit code 0, and
  stays stopped.
- Awake time in the first 30 days is under 5 hours.

**Side effect:** the January 2027 invoice prediction (about $9) includes $8.30
for an always-on worker. Stage 2 before February makes it unscorable as
written.

## 7. Smaller change that stands alone

`--without-gossip --without-mingle --without-heartbeat` removes a third of the
idle Redis commands (91 to 60 a minute [V, local]) and should cut about 1.5 s
from boot [I, from the mingle step in production logs]. There is one worker, so
it has no peers to talk to. It fits in stage 1, or alone if sleep is rejected.

## 8. Not checked

- Whether Flycast wakes this app, and how long the proxy holds the request.
  Stage 1's gate answers both.
- The Upstash plan name and command count. Inferred from the bill (section 1).
- Per-machine restart policy and state. `fly machine` is denied to sessions.
- Whether `fly scale count 1` keeps the primary or the standby.
