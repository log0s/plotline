"""Waking the worker (SL-9).

The worker is a Fly machine that stops itself when idle. A request to its
Flycast address makes Fly's proxy start it, and the proxy holds the request
until the worker's listener answers: 5.3 s and 5.4 s at the stage 1 gate
(2027-01-01). Nothing here waits for that answer. A wake goes out from its own
thread, on its own connection, after the caller has moved on; the answer is
only logged.

No connection is kept between wakes, for the reason the publisher keeps none
(PB-1): the API machine suspends, and a kept socket is dead when it resumes.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import UTC, datetime

import httpx

from app.config import get_settings
from app.services.admission import as_utc

logger = logging.getLogger(__name__)

# The wake's own thread gives up after these. A worker boot is about 7 s, and
# the proxy holds the request for most of it.
_CONNECT_TIMEOUT_S = 5.0
_ANSWER_TIMEOUT_S = 20.0

# A visitor typing an address, or a crawler on the autocomplete route, sends
# at most one wake in this window. An unneeded one costs a request the worker
# answers in milliseconds; once the worker may stop itself it also costs one
# idle period awake, so the worst case is a worker that never sleeps, which
# is what it cost before it could.
EARLY_WAKE_WINDOW_S = 60.0

# A run still queued after this long was not picked up by the wake its
# dispatch sent: the wake failed, or the worker was stopping as it arrived.
# Longer than a boot, so a wake that is working is not repeated.
QUEUED_REWAKE_AFTER_S = 15.0

# A dispatch wakes the worker twice: at once, and again this much later. The
# first can be answered by a worker that is on its way down. Once the idle
# exit has decided to stop, the listener still answers 200 until the process
# is gone, so that wake starts nothing and the job it was sent for sits in
# Redis beside a stopped machine. By the second wake that worker has stopped
# (its warm shutdown took 4.8 s in production, 2027-01-01) and the proxy
# starts it. Without this a run with no page open to poll it would wait for
# the next visitor. A second wake that was not needed costs one request.
DISPATCH_WAKE_AGAIN_AFTER_S = 10.0

_lock = threading.Lock()
_last_sent_at = 0.0


def wake_worker(
    reason: str, *, min_interval_s: float = 0.0, again_after_s: float | None = None
) -> bool:
    """Ask Fly's proxy to start the worker. True if a wake was sent.

    Returns at once and never raises: the request is made on another thread.
    With ``min_interval_s``, nothing is sent if any wake went out that
    recently. With ``again_after_s``, the same thread asks a second time that
    long after the first was answered.
    """
    url = get_settings().worker_wake_url
    if not url or not _claim(min_interval_s):
        return False
    try:
        threading.Thread(
            target=_send, args=(url, reason, again_after_s), name="worker-wake", daemon=True
        ).start()
    except RuntimeError as exc:
        logger.error("Worker wake not sent", extra={"reason": reason, "error": str(exc)})
        return False
    return True


def rewake_if_waiting(status: str, created_at: datetime | None) -> bool:
    """Wake again for a run that is still queued after a wake should have worked."""
    if status != "queued" or created_at is None:
        return False
    waited = (datetime.now(UTC) - as_utc(created_at)).total_seconds()
    if waited < QUEUED_REWAKE_AFTER_S:
        return False
    return wake_worker("queued_run", min_interval_s=QUEUED_REWAKE_AFTER_S)


def _claim(min_interval_s: float) -> bool:
    # The wall clock, as in db.py: a monotonic clock stops while the API
    # machine is suspended, and would hold a wake back after it resumes.
    global _last_sent_at
    now = time.time()
    with _lock:
        if 0 <= now - _last_sent_at < min_interval_s:
            return False
        _last_sent_at = now
        return True


def _send(url: str, reason: str, again_after_s: float | None = None) -> None:
    _request(url, reason)
    if again_after_s is None:
        return
    time.sleep(again_after_s)
    _request(url, f"{reason}_again")


def _request(url: str, reason: str) -> None:
    started = time.monotonic()
    try:
        response = httpx.get(
            url, timeout=httpx.Timeout(_ANSWER_TIMEOUT_S, connect=_CONNECT_TIMEOUT_S)
        )
    except httpx.HTTPError as exc:
        logger.error(
            "Worker wake failed",
            extra={"reason": reason, "error": type(exc).__name__, "elapsed_ms": _ms(started)},
        )
        return
    log = logger.info if response.status_code == 200 else logger.error
    log(
        "Worker wake answered",
        extra={"reason": reason, "status": response.status_code, "elapsed_ms": _ms(started)},
    )


def _ms(started: float) -> int:
    return round((time.monotonic() - started) * 1000)
