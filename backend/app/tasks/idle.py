"""The worker's wake listener and its idle exit (SL-9).

Both live in the worker's main process, never in a pool child.

**The listener** is what Fly's proxy connects to when the API asks for the
worker (``services/worker_wake.py``). The proxy starts a stopped machine and
sends the request on; this answers 200. No work arrives here: jobs come over
Redis. It starts before the pool and before the broker connection, so the
proxy is not kept waiting on Redis.

``/ready`` is the one path that is not a wake. It answers 200 once Celery is
ready and 503 before. Fly's health check reads it (fly.worker.toml), and the
deploy waits for it; a check that counted as a wake would keep the worker
awake for good.

**The idle exit** is off unless ``WORKER_IDLE_EXIT_MINUTES`` is set. With it,
the worker stops itself when it has had nothing to do for that long, and the
machine stays stopped until the next wake. It stops by asking Celery for a
warm shutdown with exit code 0. A signal is the wrong way: Celery answers
SIGINT, Fly's stop signal, with exit code 1, and the machine's ``on-failure``
restart policy starts it again.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from kombu.transport.redis import Channel
from redis.exceptions import RedisError

from app.config import get_settings

logger = logging.getLogger(__name__)

# fly.worker.toml's internal_port; tests/test_worker_idle.py keeps them equal.
LISTEN_PORT = 8080

# fly.worker.toml's check path; the same test keeps them equal.
READY_PATH = "/ready"

# Seconds between idle checks.
_CHECK_EVERY_S = 30.0

# A worker that has not stopped says so this often (SL-9): the line is how a
# worker that never sleeps gets noticed, and it names what kept it up.
_SAY_AWAKE_EVERY_S = 3600.0

# What a Fly machine runs besides the app, read on the production worker on
# 2026-12-31: PID 1 is /fly/init, and /.fly/hallpass is Fly's ssh server. A
# command sent with `fly ssh console -C` is a child of hallpass. If Fly adds a
# process of its own, the worker stays awake and logs what held it.
_FLY_PROCESSES = frozenset({"/fly/init", "/.fly/hallpass"})

# The Redis transport's hash of delivered, unacknowledged messages. This repo
# sets no `unacked_key` transport option; one that did would have to be read
# here too.
_UNACKED_KEY: str = Channel.unacked_key

_last_wake_at = 0.0
_wake_count = 0
_last_wake_from = ""
_listening_since: float | None = None
_ready = False


class _WakeHandler(BaseHTTPRequestHandler):
    # The listener answers one connection at a time, so a silent one is
    # dropped after this many seconds.
    timeout = 5

    def do_GET(self) -> None:
        if self.path == READY_PATH:
            self._answer(200 if _ready else 503)
            return
        _note_wake(self.headers.get("User-Agent", ""))
        self._answer(200)

    def _answer(self, status: int) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_HEAD = do_GET

    def log_message(self, format: str, *args: object) -> None:
        # Silent. The default writes every request to stderr from this
        # thread, and the pool forks from this process: a child forked while
        # the write held stderr's lock could never log again.
        return


def serve_wake_requests(port: int = LISTEN_PORT) -> HTTPServer | None:
    """Start the listener on its own thread. None if the port cannot be bound.

    Never fatal: a worker that cannot be woken still does the work it has.
    Pool children inherit the listening socket and never accept on it.
    """
    try:
        server = HTTPServer(("0.0.0.0", port), _WakeHandler)
    except OSError as exc:
        logger.error("Wake listener could not bind", extra={"port": port, "error": str(exc)})
        return None
    threading.Thread(target=server.serve_forever, name="wake-listener", daemon=True).start()
    return server


def start_wake_listener(**kwargs: object) -> None:
    """``celeryd_init``: the earliest point that runs only in a worker."""
    global _listening_since
    if serve_wake_requests() is not None:
        _listening_since = time.monotonic()


def _note_wake(sender: str) -> None:
    global _last_wake_at, _wake_count, _last_wake_from
    _last_wake_at = time.monotonic()
    _wake_count += 1
    _last_wake_from = sender[:60]


def report_wake_listener(**kwargs: object) -> None:
    """``worker_ready``: ``/ready`` answers 200 from here on.

    Also says how long the listener was up before Celery was; said here
    because logging is not configured yet when the listener starts.
    """
    global _ready
    _ready = True
    if _listening_since is None:
        logger.error("Wake listener is not up", extra={"port": LISTEN_PORT})
        return
    logger.info(
        "Wake listener up",
        extra={
            "port": LISTEN_PORT,
            "seconds_before_ready": round(time.monotonic() - _listening_since, 1),
        },
    )


def last_wake_at() -> float:
    """When a wake request last arrived, on the monotonic clock. 0.0 if never."""
    return _last_wake_at


def wakes_received() -> tuple[int, str]:
    """How many wake requests arrived since boot, and the last one's User-Agent."""
    return _wake_count, _last_wake_from


# ── Idle exit ─────────────────────────────────────────────────────────────────


def read_processes(proc: Path = Path("/proc")) -> dict[int, tuple[int, str]] | None:
    """Every process on the machine as ``pid -> (parent pid, command line)``.

    None if ``/proc`` cannot be listed. Kernel threads and zombies have an
    empty command line.
    """
    try:
        entries = [entry for entry in proc.iterdir() if entry.name.isdigit()]
    except OSError:
        return None
    found: dict[int, tuple[int, str]] = {}
    for entry in entries:
        try:
            stat = (entry / "stat").read_text()
            command = (entry / "cmdline").read_bytes()
        except OSError:
            continue  # it exited while being read
        parent = int(stat.rsplit(")", 1)[1].split()[1])
        found[int(entry.name)] = (
            parent,
            command.replace(b"\0", b" ").decode(errors="replace").strip(),
        )
    return found


def _ancestors(pid: int, processes: dict[int, tuple[int, str]]) -> set[int]:
    seen: set[int] = set()
    while pid in processes and pid not in seen:
        seen.add(pid)
        pid = processes[pid][0]
    return seen


def other_processes(processes: dict[int, tuple[int, str]], own_pid: int) -> list[str]:
    """Commands that are neither Fly's nor this worker's: someone else's work.

    A script started over ``fly ssh`` is one, whether it is still a child of
    hallpass or was detached and handed to init. The worker's own tree is
    itself, its pool children and whatever launched it.
    """
    mine = _ancestors(own_pid, processes)
    others = []
    for pid, (_parent, command) in sorted(processes.items()):
        if pid == 1 or not command or command.split()[0] in _FLY_PROCESSES:
            continue
        if pid in mine or own_pid in _ancestors(pid, processes):
            continue
        others.append(command)
    return others


def _other_processes_now() -> list[str] | None:
    processes = read_processes()
    if processes is None:
        return None
    return other_processes(processes, os.getpid())


def _tasks_in_hand() -> int:
    from celery.worker import state

    return len(state.requests)


def _tasks_accepted() -> int:
    from celery.worker import state

    return int(state.all_total_count[0])


def _stop_worker() -> None:
    from celery.worker import state

    # Read by the worker's loop on its next turn. 0 is the exit code; any
    # other value here, or a signal, and Fly restarts the machine.
    state.should_stop = 0


class IdleExit:
    """Stops the worker once it has had nothing to do for ``idle_seconds``.

    Busy is any of: a task received or running, a task accepted since the
    last check, a wake request, or a process on the machine that is not the
    worker's or Fly's. Each restarts the wait, so a script run over
    ``fly ssh`` keeps the machine up for the whole period after it ends.

    While it has not stopped it says so once an hour, with what is holding it
    and how many tasks and wake requests it has had. Tasks that do not rise
    between two of those lines while wake requests do is a worker kept up by
    something that brings it no work.

    Once idle that long, the broker is asked last, because it is the one
    check that costs Redis commands: a message waiting, or one delivered and
    not acknowledged, holds the worker up. So does a Redis that cannot
    answer; staying awake only costs money.
    """

    def __init__(
        self,
        idle_seconds: float,
        *,
        backlog: Callable[[], tuple[int, int] | None],
        clock: Callable[[], float] = time.monotonic,
        in_hand: Callable[[], int] = _tasks_in_hand,
        accepted: Callable[[], int] = _tasks_accepted,
        others: Callable[[], list[str] | None] = _other_processes_now,
        last_wake: Callable[[], float] = last_wake_at,
        wakes: Callable[[], tuple[int, str]] = wakes_received,
        stop: Callable[[], None] = _stop_worker,
    ) -> None:
        self.idle_seconds = idle_seconds
        self.interval = min(_CHECK_EVERY_S, idle_seconds)
        self._backlog = backlog
        self._clock = clock
        self._in_hand = in_hand
        self._accepted = accepted
        self._others = others
        self._last_wake = last_wake
        self._wakes = wakes
        self._stop = stop
        self._busy_at = clock()
        self._awake_since = self._said_awake_at = clock()
        self._accepted_seen = accepted()
        self._held_by: str | None = None
        self._stopping = False

    def install(self, timer: Any) -> None:
        """Run ``check`` on the worker's own timer, in its main process."""
        timer.call_repeatedly(self.interval, self.check)

    def check(self) -> None:
        if self._stopping:
            return
        held_by = self._busy() or self._waiting() or self._broker_holds()
        if held_by is None:
            logger.warning("Worker idle, stopping", extra={"idle_seconds": self.idle_seconds})
            self._stopping = True
            self._stop()
        elif held_by != self._held_by and held_by != _NOT_YET:
            logger.info("Idle exit held", extra={"held_by": held_by})
        self._held_by = held_by
        self._say_if_long_awake()

    def _say_if_long_awake(self) -> None:
        now = self._clock()
        if self._stopping or now - self._said_awake_at < _SAY_AWAKE_EVERY_S:
            return
        self._said_awake_at = now
        wake_requests, last_wake_from = self._wakes()
        logger.warning(
            "Worker still awake",
            extra={
                "awake_minutes": round((now - self._awake_since) / 60),
                "held_by": self._held_by,
                "tasks": self._accepted(),
                "wake_requests": wake_requests,
                "last_wake_from": last_wake_from,
            },
        )

    def _busy(self) -> str | None:
        reason = self._busy_reason()
        if reason is not None:
            self._busy_at = self._clock()
        return reason

    def _busy_reason(self) -> str | None:
        accepted = self._accepted()
        if self._in_hand() or accepted != self._accepted_seen:
            self._accepted_seen = accepted
            return "a task is running"
        others = self._others()
        if others is None:
            return "the process list could not be read"
        if others:
            # The program and its first argument: enough to name a script,
            # and no more of a command line than that goes to the log.
            return "another process: " + " ".join(others[0].split()[:2])
        return None

    def _waiting(self) -> str | None:
        since = max(self._busy_at, self._last_wake())
        return _NOT_YET if self._clock() - since < self.idle_seconds else None

    def _broker_holds(self) -> str | None:
        backlog = self._backlog()
        if backlog is None:
            return "Redis did not answer"
        queued, unacked = backlog
        if queued:
            return f"{queued} queued"
        if unacked:
            return f"{unacked} unacknowledged"
        return None


_NOT_YET = "not idle long enough"


def broker_backlog(queue: str) -> tuple[int, int] | None:
    """Messages waiting in ``queue`` and messages delivered but unacknowledged.

    None if Redis cannot say. Runs on the worker's event loop, which it can
    block for a few seconds (db.py's timeouts); it is reached only when the
    worker has been idle for the whole period.
    """
    from app.db import get_redis

    try:
        pipe = get_redis().pipeline(transaction=False)
        pipe.llen(queue)
        pipe.hlen(_UNACKED_KEY)
        queued, unacked = pipe.execute()
    except (RedisError, OSError) as exc:
        logger.warning("Idle check could not read the broker", extra={"error": str(exc)})
        return None
    return int(queued), int(unacked)


def start_idle_exit(sender: Any = None, **kwargs: object) -> None:
    """``worker_ready``: turn the idle exit on if the environment asks for it."""
    minutes = get_settings().worker_idle_exit_minutes
    if minutes is None:
        return
    queue = sender.app.conf.task_default_queue
    IdleExit(minutes * 60, backlog=lambda: broker_backlog(queue)).install(sender.timer)
    logger.info("Idle exit on", extra={"idle_minutes": minutes})
