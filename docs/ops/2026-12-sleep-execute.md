# Sleep: execution report (2026-12-11)

Follows `2026-11-sleep-recon.md`. Nothing is pushed or deployed. No fly
command that changes state was run.

**[V]** = verified (command run, or code read at the cited line).
**[I]** = inferred.

| Commit | What | Hash |
|---|---|---|
| A | suspend config, `--ha=false`, STATUS topology and predictions | `bfef9df` |
| B | janitor guard, tests, STATUS rows SL-4 to SL-6, this report | the commit that adds this file (a commit can't contain its own hash): `git log -1 --format=%h -- docs/ops/2026-12-sleep-execute.md` |

## 1. Premises

All hold. Checked at HEAD `a7adbdc` before any change.

**a. Autostop and machine counts [V].** `fly.toml:24-26` and
`fly.titiler.toml:84-86` both had `off` / `true` / `1`. `fly config show` gives
the same for the running releases.

| App | `fly scale show` |
|---|---|
| log0s-plotline-api | 1 (512 MB, lax) |
| plotline-titiler | 1 (1024 MB, lax) |
| plotline-worker | 2 (1024 MB, lax), one being the standby per O7 |

**b. Titiler [V].** `fly.titiler.toml` is committed and the tree was clean.
The file pins index digest `5b739117…`; production runs `29286aa3…`, labelled
version 2.4.0. They are the same image: `docker buildx imagetools inspect`
lists `29286aa3…` as the pinned index's `linux/amd64` manifest. The recon's
1.2.1 / 2.4.0 drift is gone.

**c. The recon's two findings [V].**

- *Revival:* `_run_timeline_inner` (`timeline.py:1516`) locked the row and set
  `processing` at `:1552` with no status check.
- *Silent 202:* `imagery.py:392` (service) calls `.delay()`, and the route
  (`api/v1/imagery.py`) returns 202 whatever the dispatch result. Observed
  locally with no worker: 202, queue length 1.

**Correction to the recon.** It says a late message plus a re-POST runs two
pipelines. With the replacement still queued or running, the old message
instead crashes on the unique index `uq_timeline_requests_parcel_inflight`
[V, reproduced]. Two pipelines needed the replacement to have finished
first [I].

**d. Suspend restrictions**
(<https://docs.fly.io/reference/suspend-resume>, read 2026-12-11).

| Requirement | API | Titiler |
|---|---|---|
| 2 GB memory or less | 512 MB, pass [V] | 1024 MB, pass [V] |
| No swap | none in release config, pass [V] | same [V] |
| No schedule | none in release config, pass [V] | same [V] |
| Updated since 2024-06-20 | released today, pass [V] | released today, pass [V] |

I read release config, not per-machine config. `fly machine list` was denied
to the recon session, so I did not try it; section 7 has it for you.

**e. Every deploy command in the repo [V].**

| Site (before the change) | App | `--ha=false` now |
|---|---|---|
| `.github/workflows/deploy.yml:248` | log0s-plotline-api | yes |
| `.github/workflows/deploy.yml:270` | plotline-worker | no, on purpose |
| `.github/workflows/deploy.yml:291` | plotline-titiler | yes |

No script or Makefile target deploys. Other matches are comments, tests that
search for the string, and audit prose.

## 2. Suspend config

Both files now have `suspend` / `true` / `0`, with the comment about the
worker. `fly.worker.toml` is untouched. The flyctl version CI pins validates
both files [V].

## 3. Machine-count guard

- **The pinned flyctl supports it [V].** I downloaded v0.4.123, checked it
  against CI's sha256, and ran `deploy --help`: `--ha  Create spare machines
  that increases app availability (default true)`. Docs:
  <https://docs.fly.io/flyctl/deploy>.
- **Your premise is right [V].** In v0.4.123's source, the extra machine is
  created only for a process group with no machines, and `--ha=false` skips it.
- **For the worker:** Fly's docs say v0.5.15 and later no longer creates
  standbys. Existing ones keep working. After a CI pin bump past that, a
  destroyed standby won't be recreated.

## 4. Janitor guard

**Is staying failed the right behavior?** Yes. The client has already been
told `failed` and stopped polling, `failed` requests are never reused, and the
next visit starts a fresh one. The cost: a request that waited out a worker
outage longer than 45 minutes used to finish late, and now needs a new visit.

**The fix.** `update_timeline_request_status` re-reads the row under a lock
and refuses to change a finished one. `_run_timeline_inner` exits when refused.

Writes that could overwrite a finished request:

| Site | Result |
|---|---|
| Task start, `failed` request | fixed (the reported bug) |
| Task start, `complete` or `partial` request redelivered | fixed |
| Final status write, after a takeover failed the running request | fixed |
| Timeout handler and general error handler, after completion | fixed |
| Stale takeover, when the run finishes between read and write | fixed; now reuses the finished request |
| `sweep_stranded_work` | left: it only selects in-flight rows, under a lock |
| `update_request_task` and `create_request_tasks` (per-source rows) | left: the reset is now behind the guard, and a late per-source result is true |
| `scripts/backfill_census_housing.py` | left: writes a source row on purpose, never the request status |
| Migrations 0010 and 0012 | left: one-time, already applied |

**Evidence [V].**

| Local run, real Postgres and Celery | Before | After |
|---|---|---|
| Request 3 h old, worker boots | `complete`, still showing "Stranded…" | stays `failed` |
| Same, plus a re-POST | old message crashes on the unique index | old one refused, new one completes |

The log order also confirms the recon's guess that the janitor runs before the
first message is read.

**Tests.** 7 new. Five mutations, each turning at least one test red: no
terminal check (7 fail), no re-read (1), refusal ignored at task start (3),
only `failed` guarded (5), takeover always replaces (1).

Full suite: 763 passed, 25 skipped; 776 passed, 12 skipped with Postgres
enabled. The workflow and Titiler config tests, which the container normally
skips, pass with the repo mounted (10). ruff and mypy are clean.

## 5. Report only

**Duplicate pipeline after 45 minutes.** Commit B removes the late-message
version as a side effect, because the old message is now refused. One path
remains: a redelivered run keeps its first timestamp, so a re-POST can replace
it while it is running (SL-6).

**The 202: delay or loss?**

| Situation | Outcome |
|---|---|
| Worker back before the row is 45 min old | **Delay.** The message waits in Redis with no expiry, then runs. |
| Worker boots after 45 min | **Loss.** The janitor fails the row first, then the message is refused. Before commit B this was a delay. |
| Same parcel re-POSTed after 45 min | **Moved.** The old request fails, a new one is queued. |
| Redis loses the queue | **Loss.** The row says `queued` until the janitor or a re-POST fails it [I]. |
| Redis unreachable at submit | **Not silent.** The row is failed at once, and polling shows it, though the POST still returns 202. |

An open page stops polling after 45 minutes (`queries.ts:37`), so it never
shows a later result.

## 6. STATUS.md

New section "Sleep: suspend and single machines". Commit A: topology, three
predictions, SL-1 to SL-3, and a Later note on M10. Commit B: SL-4 (janitor
revival, resolved), SL-5 (silent 202, open), SL-6 (open).

**Suspend brings three new hazards. Read these before pushing.**

1. **SL-1: a deploy to a sleeping API doesn't start it** [V in flyctl source].
   Migrations wait for the next request while the worker already runs the new
   code. Curl `/health` after each push.
2. **SL-2: the first search after a resume may get a 503** [I]. The Redis
   clients don't retry [V], and the search rate limiter fails closed [V].
3. **SL-3: `fly ssh` scripts on the API can be frozen mid-run** [I]. Run them
   on `plotline-worker`.

## 7. Verifying the deploy

Needs `jq`. Commands marked * were not run here.

**1. Watch CI.** All of `test`, `deploy-api`, `deploy-worker` and
`deploy-titiler` must say `success`. `skipped` is wrong for Titiler this time.

```sh
gh run watch $(gh run list --workflow deploy.yml -L1 --json databaseId -q '.[0].databaseId')
gh run view  $(gh run list --workflow deploy.yml -L1 --json databaseId -q '.[0].databaseId') --json jobs -q '.jobs[]|[.name,.conclusion]|@tsv'
```

If only `deploy-titiler` failed, rerun it before pushing anything else: *
`gh run rerun <run-id> --failed`. Otherwise the next push compares against the
API's new SHA and drops the Titiler change without a warning (Z7).

**2. Wake the API and check the SHA.** This also runs any waiting migration.

```sh
curl -s --max-time 60 https://log0s-plotline-api.fly.dev/api/v1/health | jq .version.sha
```

**3. Config and count.** Expect `suspend` / `true` / `0`, and COUNT 1.

```sh
for a in log0s-plotline-api plotline-titiler; do
  fly config show -a $a | jq -c .http_service
  fly scale show -a $a
done
fly scale show  -a plotline-worker    # expect 2
fly image show  -a plotline-worker    # expect GH_SHA = the pushed commit
```

**4. The machines themselves.** * Step 3 shows the release; this shows what
the proxy acts on.

```sh
for a in log0s-plotline-api plotline-titiler; do
  fly machine list -a $a --json | jq -c '.[]|{id,state,svc:[.config.services[]|{autostop,autostart,min_machines_running}]}'
done
```

**5. Cold-load timing.** Save as `coldload.sh`. Tested warm.

```sh
API=https://log0s-plotline-api.fly.dev/api/v1
N=${1:-0}   # use a new number each run, so the tile is never a cached one
t(){ curl -s -o "${3:-/dev/null}" --max-time 60 -w "$1 %{http_code} %{time_total}s\n" "$2"; }
F=$(mktemp)
t featured $API/featured $F
row(){ jq -r ".. | objects | select(.slug? == \"hudson-yards\") | .$1" $F; }
t imagery $API/parcels/$(row parcel_id)/imagery
t tile $API/imagery/$(row latest_snapshot_id)/tiles/16/$((19296 + N))/24630
```

1. Close every Plotline tab and wait 15 minutes.
2. Run step 4. Both apps must say `suspended`. `stopped` means you are about to
   measure a cold start, so score it against that prediction instead.
3. Run `bash coldload.sh 2`, and add the three times. Predicted: about 6 s
   (4.5 to 9 s) resumed, 12 to 20 s cold-started.
4. Run `bash coldload.sh 3` straight away for the warm number.
5. Repeat on two other occasions, with a new number each time.

**6. Score SL-2.** After another sleep, make your *first* action a search for a
featured address on the site. A "temporarily unavailable" error confirms SL-2.

## Deviations from the spec

1. **The guard covers every finished status, not only `failed`.** Same bug at
   the same line: a redelivered message would reset a `complete` timeline.
2. **Commit A has more than 6c and 6d.** SL-1 to SL-3 and the M10 note are
   consequences of suspend, so they revert with it.
3. **One STATUS row beyond 6a and 6b in commit B:** SL-6, found while tracing.
4. **Commit B removes most of the duplicate pipeline**, which item 5 marked
   report-only. The guard can't avoid it.
5. **Commit B's hash is a command, not a value.** SL-4 names the commit by
   subject, for the same reason.
