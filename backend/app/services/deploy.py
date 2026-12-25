"""What the worker's image says about itself.

The re-queue scripts gate on this. A heal is only as good as the code the
worker runs it with, so ``requeue_parcels.py`` refuses to queue unless that
code is the SHA the operator vouched for, and ``revalidate_landsat.py`` uses
the same answer to skip parcels a previous run already swept under it.

Both used to ask the API's ``/api/v1/health``. That is the wrong app: a
worker deploy can fail beside a good API deploy, and the gate then passed
while the worker ran old code (NV-37). The scripts run on a worker machine
(SL-3), where this process and the Celery worker share one image, so the
answer is read from the image itself: ``GIT_SHA`` / ``BUILT_AT``
(``Dockerfile.fly``), and Fly's ``FLY_APP_NAME`` to know this is a worker
machine. Nothing is asked of a running process, so the answer is the same
when no worker process is up (SL-9).

It vouches for this machine only. The worker app has a second machine, and
a deploy that updated one and not the other leaves them apart. Nothing
readable from inside a machine shows the other's image;
``fly image show -a plotline-worker`` does.

``built`` is the **image build** time, stamped by CI at ``docker build``,
not the moment the machine started running it. The gap is the rest of the
CI job, minutes rather than hours.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime

from pydantic import BaseModel

from app.config import get_settings

# fly.worker.toml's `app`. Fly sets FLY_APP_NAME on every machine of the app,
# and `fly ssh console -C` sessions see it.
WORKER_APP = "plotline-worker"


class DeployedVersion(BaseModel):
    """Build identity of the worker image this process runs from."""

    sha: str
    built: datetime | None


def worker_image_version() -> DeployedVersion:
    """Read this process's own image, if it is a worker machine's.

    Raises ``RuntimeError`` with an operator-readable message otherwise:
    on the API's machine, or outside Fly, this process's image says nothing
    about the code the worker runs, so there is no answer and never a pass.
    An unstamped image (``sha`` of ``unknown``) is refused the same way.

    ``built`` is ``None`` when the image carries no build stamp or one that
    will not parse; a caller using it as a time cutoff must decide what to
    do about that rather than silently treating it as the epoch. It is the
    build time, so it *precedes* the deploy: work done in the gap between
    build and rollout ran against the previous code while carrying a
    timestamp after this one.
    """
    app = os.environ.get("FLY_APP_NAME")
    if app != WORKER_APP:
        where = f"on {app}" if app else "not on a Fly machine"
        raise RuntimeError(
            f"this process is {where}, so its image says nothing about the "
            f"worker's code. Run the script on {WORKER_APP}"
        )

    settings = get_settings()
    if not settings.git_sha or settings.git_sha == "unknown":
        raise RuntimeError(f"this image reports its build SHA as {settings.git_sha!r}")

    return DeployedVersion(sha=settings.git_sha, built=_parse_built(settings.built_at))


def _parse_built(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw or raw == "unknown":
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
