"""A Celery app with no broker to reach, for test_worker_idle.py.

It runs as a real worker process with the production idle exit installed,
so the exit code under test is the one Celery itself returns.
"""

from __future__ import annotations

from typing import Any

from celery import Celery
from celery.signals import worker_ready

from app.tasks import idle

app = Celery("idle-exit-test", broker="memory://")


def _install(sender: Any = None, **kwargs: object) -> None:
    idle.IdleExit(1.0, backlog=lambda: (0, 0), others=lambda: []).install(sender.timer)


worker_ready.connect(_install)
