"""The worker's wake listener and its idle exit (SL-9)."""

from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.tasks import idle

_IDLE_S = 600.0


class _Worker:
    """A worker that has been idle for longer than the limit, unless told otherwise."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.in_hand = 0
        self.accepted = 0
        self.others: list[str] | None = []
        self.backlog: tuple[int, int] | None = (0, 0)
        self.last_wake = 0.0
        self.wakes = (0, "")
        self.stops = 0
        self.idle_exit = idle.IdleExit(
            _IDLE_S,
            backlog=lambda: self.backlog,
            clock=lambda: self.now,
            in_hand=lambda: self.in_hand,
            accepted=lambda: self.accepted,
            others=lambda: self.others,
            last_wake=lambda: self.last_wake,
            wakes=lambda: self.wakes,
            stop=self._stop,
        )
        self.now += _IDLE_S + 1

    def _stop(self) -> None:
        self.stops += 1

    def check(self) -> int:
        self.idle_exit.check()
        return self.stops


def test_an_idle_worker_stops_once() -> None:
    """The shutdown is asked for one time; the checks go on while it completes."""
    worker = _Worker()

    assert worker.check() == 1
    assert worker.check() == 1


def test_no_stop_before_the_idle_period_is_over() -> None:
    worker = _Worker()
    worker.now -= 2

    assert worker.check() == 0


def test_no_stop_while_a_task_runs() -> None:
    worker = _Worker()
    worker.in_hand = 1

    assert worker.check() == 0


def test_a_task_that_ran_between_checks_restarts_the_wait() -> None:
    worker = _Worker()
    worker.accepted = 1

    assert worker.check() == 0
    worker.now += _IDLE_S - 1
    assert worker.check() == 0
    worker.now += 2
    assert worker.check() == 1


def test_no_stop_while_a_message_is_queued() -> None:
    worker = _Worker()
    worker.backlog = (1, 0)

    assert worker.check() == 0


def test_no_stop_while_unacked_is_not_empty() -> None:
    """A killed run's message waits there for Redis to deliver it again."""
    worker = _Worker()
    worker.backlog = (0, 1)

    assert worker.check() == 0


def test_no_stop_when_redis_cannot_say() -> None:
    worker = _Worker()
    worker.backlog = None

    assert worker.check() == 0


def test_no_stop_while_another_process_exists() -> None:
    """A script run over `fly ssh` must not have the machine stopped under it."""
    worker = _Worker()
    worker.others = ["python scripts/requeue_parcels.py --require-sha abc"]

    assert worker.check() == 0


def test_the_machine_stays_up_for_the_whole_period_after_a_script_ends() -> None:
    worker = _Worker()
    worker.others = ["python scripts/ledger_gaps.py"]
    assert worker.check() == 0

    worker.others = []
    worker.now += _IDLE_S - 1
    assert worker.check() == 0
    worker.now += 2
    assert worker.check() == 1


def test_no_stop_when_the_process_list_cannot_be_read() -> None:
    worker = _Worker()
    worker.others = None

    assert worker.check() == 0


def test_a_wake_request_restarts_the_wait() -> None:
    """Someone is typing an address: the worker must not stop before they send it."""
    worker = _Worker()
    worker.last_wake = worker.now - 5

    assert worker.check() == 0


# ── A worker that never sleeps ────────────────────────────────────────────────


def _still_awake(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.message == "Worker still awake"]


def test_a_worker_kept_awake_says_so_each_hour_and_names_what_wakes_it(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Something requests the listener every minute and brings no work."""
    worker = _Worker()
    started = worker.now - _IDLE_S - 1
    caplog.set_level(logging.WARNING, logger="app.tasks.idle")

    for minute in range(1, 121):
        worker.now = started + minute * 60
        worker.last_wake = worker.now
        worker.wakes = (minute, "some-prober/1.0")
        assert worker.check() == 0

    lines = _still_awake(caplog)
    assert [(r.awake_minutes, r.wake_requests) for r in lines] == [(60, 60), (120, 120)]  # type: ignore[attr-defined]  # fields passed as logging `extra`
    assert {(r.tasks, r.last_wake_from, r.held_by) for r in lines} == {  # type: ignore[attr-defined]  # fields passed as logging `extra`
        (0, "some-prober/1.0", "not idle long enough")
    }


def test_a_worker_that_is_stopping_does_not_say_it_is_still_awake(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """It worked for two hours and is now idle: the line to read is the stop."""
    worker = _Worker()
    worker.now += 2 * 3600
    caplog.set_level(logging.WARNING, logger="app.tasks.idle")

    assert worker.check() == 1

    assert _still_awake(caplog) == []


# ── What counts as another process ────────────────────────────────────────────

_CELERY = "/usr/local/bin/python /usr/local/bin/celery -A app.tasks.celery_app worker"

# The production worker machine as read on 2026-12-31, with its 67 kernel
# threads cut to two.
_MACHINE: dict[int, tuple[int, str]] = {
    1: (0, "/fly/init"),
    2: (0, ""),
    15: (2, ""),
    594: (1, "/.fly/hallpass"),
    596: (1, _CELERY),
    606: (596, _CELERY),
    607: (596, _CELERY),
}


def test_a_machine_running_only_the_worker_has_no_other_process() -> None:
    assert idle.other_processes(_MACHINE, own_pid=596) == []


def test_a_command_run_over_fly_ssh_is_another_process() -> None:
    machine = {**_MACHINE, 648: (594, "python scripts/ledger_gaps.py --stopped-runs")}

    assert idle.other_processes(machine, own_pid=596) == [
        "python scripts/ledger_gaps.py --stopped-runs"
    ]


def test_a_detached_script_handed_to_init_is_another_process() -> None:
    machine = {**_MACHINE, 700: (1, "python scripts/requeue_parcels.py")}

    assert idle.other_processes(machine, own_pid=596) == ["python scripts/requeue_parcels.py"]


def test_what_launched_the_worker_is_not_another_process() -> None:
    """Locally the worker can sit under a shell; on Fly its parent is init."""
    machine = {1: (0, "sh -c celery"), 7: (1, _CELERY), 9: (7, _CELERY)}

    assert idle.other_processes(machine, own_pid=7) == []


def test_processes_are_read_from_proc(tmp_path: Path) -> None:
    for pid, stat, cmdline in (
        (1, "1 (init) S 0 1 1", b"/fly/init\0"),
        (42, "42 (my (odd) name) S 1 42 42", b"python\0scripts/x.py\0"),
        (43, "43 (kworker) I 2 0 0", b""),
    ):
        (tmp_path / str(pid)).mkdir()
        (tmp_path / str(pid) / "stat").write_text(stat)
        (tmp_path / str(pid) / "cmdline").write_bytes(cmdline)
    (tmp_path / "meminfo").write_text("")
    (tmp_path / "77").mkdir()  # exited while being read

    assert idle.read_processes(tmp_path) == {
        1: (0, "/fly/init"),
        42: (1, "python scripts/x.py"),
        43: (2, ""),
    }
    assert idle.read_processes(tmp_path / "missing") is None


def test_this_machine_s_own_processes_can_be_read() -> None:
    processes = idle.read_processes()

    assert processes is not None
    assert os.getpid() in processes


# ── The exit code ─────────────────────────────────────────────────────────────


def test_the_stop_is_a_warm_shutdown_with_exit_code_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """Any other code, and Fly's on-failure policy starts the machine again."""
    from celery.exceptions import WorkerShutdown
    from celery.worker import state

    monkeypatch.setattr(state, "should_stop", None)

    idle._stop_worker()

    with pytest.raises(WorkerShutdown) as stopped:
        state.maybe_shutdown()
    assert stopped.value.code == 0


def test_a_real_worker_that_goes_idle_exits_0() -> None:
    """The whole path through Celery: the timer, the shutdown, the process's code."""
    backend = Path(__file__).resolve().parents[1]
    done = subprocess.run(  # noqa: S603  # fixed arguments, this interpreter
        [
            sys.executable,
            "-m",
            "celery",
            "-A",
            "tests.fixtures.idle_worker_app",
            "worker",
            "--concurrency=1",
            "--without-gossip",
            "--without-mingle",
            "--without-heartbeat",
            "--loglevel=warning",
        ],
        cwd=backend,
        env={**os.environ, "PYTHONPATH": str(backend)},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert done.returncode == 0, done.stderr[-2000:]
    assert "Worker idle, stopping" in done.stderr + done.stdout


# ── The listener ──────────────────────────────────────────────────────────────


@pytest.mark.enable_socket
def test_the_listener_answers_200_and_notes_the_wake() -> None:
    server = idle.serve_wake_requests(port=0)
    assert server is not None
    try:
        before = idle.last_wake_at()
        response = httpx.get(f"http://127.0.0.1:{server.server_address[1]}/", trust_env=False)
        assert (response.status_code, response.content) == (200, b"")
        assert idle.last_wake_at() > before
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.enable_socket
def test_the_readiness_check_is_not_a_wake(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fly asks every 30 s; if that counted, the worker would never sleep."""
    monkeypatch.setattr(idle, "_ready", False)
    server = idle.serve_wake_requests(port=0)
    assert server is not None
    url = f"http://127.0.0.1:{server.server_address[1]}{idle.READY_PATH}"
    try:
        before = (idle.last_wake_at(), idle.wakes_received())
        assert httpx.get(url, trust_env=False).status_code == 503
        idle.report_wake_listener()
        assert httpx.get(url, trust_env=False).status_code == 200
        assert (idle.last_wake_at(), idle.wakes_received()) == before
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.enable_socket
def test_the_listener_counts_wakes_and_keeps_who_sent_the_last(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(idle, "_wake_count", 0)
    server = idle.serve_wake_requests(port=0)
    assert server is not None
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    try:
        httpx.get(url, trust_env=False, headers={"User-Agent": "first"})
        httpx.get(url, trust_env=False, headers={"User-Agent": "x" * 200})
        assert idle.wakes_received() == (2, "x" * 60)
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.enable_socket
def test_a_port_that_is_taken_does_not_stop_the_worker() -> None:
    first = idle.serve_wake_requests(port=0)
    assert first is not None
    try:
        assert idle.serve_wake_requests(port=first.server_address[1]) is None
    finally:
        first.shutdown()
        first.server_close()


# ── Fly's config ──────────────────────────────────────────────────────────────

_REPO = Path(__file__).resolve().parents[2]
_FLY_WORKER = _REPO / "fly.worker.toml"
_needs_repo = pytest.mark.skipif(
    not _FLY_WORKER.exists(),
    reason=f"{_FLY_WORKER} not present; the compose test container mounts only ./backend",
)


def _worker_config() -> dict[str, Any]:
    return tomllib.loads(_FLY_WORKER.read_text())


@_needs_repo
def test_fly_sends_wake_requests_to_the_port_the_listener_is_on() -> None:
    [service] = _worker_config()["services"]

    assert service["internal_port"] == idle.LISTEN_PORT
    assert service["ports"] == [{"port": 80, "handlers": ["http"]}]


@_needs_repo
def test_fly_starts_the_worker_and_never_stops_it() -> None:
    """The proxy cannot see a run in progress, so only the worker may stop itself."""
    [service] = _worker_config()["services"]

    assert service["auto_start_machines"] is True
    assert service["auto_stop_machines"] == "off"
    assert "tcp_checks" not in service
    assert "http_checks" not in service


@_needs_repo
def test_the_worker_sleeps_after_ten_idle_minutes() -> None:
    from app.config import Settings

    minutes = _worker_config()["env"]["WORKER_IDLE_EXIT_MINUTES"]

    assert Settings(worker_idle_exit_minutes=minutes).worker_idle_exit_minutes == 10


@_needs_repo
def test_fly_s_readiness_check_asks_the_path_that_is_not_a_wake() -> None:
    check = _worker_config()["checks"]["ready"]

    assert (check["type"], check["method"]) == ("http", "get")
    assert (check["port"], check["path"]) == (idle.LISTEN_PORT, idle.READY_PATH)
    assert check["processes"] == ["worker"]


@_needs_repo
def test_an_exit_with_code_0_leaves_the_machine_stopped() -> None:
    [restart] = _worker_config()["restart"]

    assert restart["policy"] == "on-failure"


@_needs_repo
def test_compose_runs_the_worker_with_production_s_command() -> None:
    compose = (_REPO / "docker-compose.yml").read_text()
    worker = re.search(r"^  worker:\n((?:    .*\n|\s*\n)+)", compose, re.M)
    assert worker, "worker service not found in docker-compose.yml"
    command = re.search(r"^    command: (.+)$", worker.group(1), re.M)

    assert command and command.group(1) == _worker_config()["processes"]["worker"]
