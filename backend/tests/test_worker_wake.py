"""The API's wake of a worker that may be stopped (SL-9)."""

from __future__ import annotations

import logging
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services import imagery as imagery_service
from app.services import worker_wake

_URL = "http://plotline-worker.test/"


class _Proxy:
    """Stands in for Fly's proxy: records each wake request and answers it."""

    def __init__(self) -> None:
        self.error: Exception | None = None
        self.status = 200
        self.hold = threading.Event()
        self.hold.set()
        self.urls: list[str] = []
        self.seen: list[str | float] = []
        self.answered = threading.Semaphore(0)

    def __call__(self, url: str, **kwargs: Any) -> httpx.Response:
        self.urls.append(url)
        self.seen.append("wake")
        try:
            self.hold.wait(5)
            if self.error is not None:
                raise self.error
            return httpx.Response(self.status)
        finally:
            self.answered.release()

    def wait_for_answers(self, count: int = 1) -> None:
        """Until ``count`` wakes were answered and their threads have logged."""
        for _ in range(count):
            assert self.answered.acquire(timeout=5), "a wake never finished"
        for thread in threading.enumerate():
            if thread.name == "worker-wake":
                thread.join(5)


@pytest.fixture
def proxy(monkeypatch: pytest.MonkeyPatch) -> _Proxy:
    """Wakes switched on, no wake sent yet, and the request answered here.

    A wake thread's wait before its second request is noted and not waited.
    """
    fake = _Proxy()
    clock = SimpleNamespace(time=time.time, monotonic=time.monotonic, sleep=fake.seen.append)
    monkeypatch.setattr(worker_wake, "time", clock)
    monkeypatch.setattr(worker_wake, "get_settings", lambda: SimpleNamespace(worker_wake_url=_URL))
    monkeypatch.setattr(worker_wake, "_last_sent_at", 0.0)
    monkeypatch.setattr(worker_wake.httpx, "get", fake)
    return fake


def _parcel(db: Session) -> uuid.UUID:
    parcel_id = uuid.uuid4()
    db.execute(
        text(
            "INSERT INTO parcels (id, address, latitude, longitude, point) "
            "VALUES (:id, 'Test St', 39.7, -105.0, 'POINT(-105.0 39.7)')"
        ),
        {"id": str(parcel_id)},
    )
    db.commit()
    return parcel_id


def _run_status(db: Session, request_id: str) -> str:
    return str(
        db.execute(
            text("SELECT status FROM timeline_requests WHERE id = :id"),
            {"id": uuid.UUID(request_id).hex},
        ).scalar()
    )


def _queued_run(db: Session, *, age_s: float, status: str = "queued") -> uuid.UUID:
    request, _ = imagery_service.get_or_create_timeline_request(db, _parcel(db))
    created = datetime.now(UTC) - timedelta(seconds=age_s)
    db.execute(
        text("UPDATE timeline_requests SET created_at = :at, status = :status WHERE id = :id"),
        {"at": created.strftime("%Y-%m-%d %H:%M:%S"), "status": status, "id": request.id.hex},
    )
    db.commit()
    db.expire_all()
    return request.id


# ── Dispatch ──────────────────────────────────────────────────────────────────


def test_a_dispatch_wakes_the_worker(client: TestClient, db: Session, proxy: _Proxy) -> None:
    with patch.object(imagery_service, "_publish_timeline_task"):
        response = client.post(f"/api/v1/parcels/{_parcel(db)}/timeline")

    assert response.status_code == 202
    proxy.wait_for_answers(2)
    assert proxy.urls == [_URL, _URL]


def test_a_dispatch_wakes_again_once_a_stopping_worker_has_stopped(
    client: TestClient, db: Session, proxy: _Proxy, caplog: pytest.LogCaptureFixture
) -> None:
    """A worker on its way down answers the first wake and starts nothing."""
    with (
        patch.object(imagery_service, "_publish_timeline_task"),
        caplog.at_level(logging.INFO, logger="app.services.worker_wake"),
    ):
        client.post(f"/api/v1/parcels/{_parcel(db)}/timeline")
        proxy.wait_for_answers(2)

    assert proxy.seen == ["wake", worker_wake.DISPATCH_WAKE_AGAIN_AFTER_S, "wake"]
    assert worker_wake.DISPATCH_WAKE_AGAIN_AFTER_S > 4.8, "the stop seen in production"
    answers = [r.reason for r in caplog.records if r.message == "Worker wake answered"]  # type: ignore[attr-defined]  # fields passed as logging `extra`
    assert answers == ["dispatch", "dispatch_again"]


def test_only_a_dispatch_wakes_twice(client: TestClient, db: Session, proxy: _Proxy) -> None:
    assert _autocomplete(client, "1437 bannock").status_code == 200
    proxy.wait_for_answers()

    assert proxy.seen == ["wake"]


def test_a_failed_wake_fails_neither_the_post_nor_the_row(
    client: TestClient, db: Session, proxy: _Proxy, caplog: pytest.LogCaptureFixture
) -> None:
    """The job is in the queue either way, and the status route wakes again."""
    proxy.error = httpx.ConnectError("connection refused")

    with (
        patch.object(imagery_service, "_publish_timeline_task"),
        caplog.at_level(logging.ERROR, logger="app.services.worker_wake"),
    ):
        response = client.post(f"/api/v1/parcels/{_parcel(db)}/timeline")
        proxy.wait_for_answers(2)

    assert response.status_code == 202
    assert _run_status(db, response.json()["timeline_request_id"]) == "queued"
    failures = [r for r in caplog.records if r.message == "Worker wake failed"]
    assert [(r.reason, r.error) for r in failures] == [  # type: ignore[attr-defined]  # fields passed as logging `extra`
        ("dispatch", "ConnectError"),
        ("dispatch_again", "ConnectError"),
    ]


def test_a_wake_that_cannot_be_started_fails_neither_the_post_nor_the_row(
    client: TestClient, db: Session, proxy: _Proxy
) -> None:
    """The one failure that happens on the request's own thread."""

    class _NoThreads:
        def __init__(self, **kwargs: Any) -> None:
            pass

        def start(self) -> None:
            raise RuntimeError("can't start new thread")

    with (
        patch.object(imagery_service, "_publish_timeline_task"),
        patch.object(worker_wake.threading, "Thread", _NoThreads),
    ):
        response = client.post(f"/api/v1/parcels/{_parcel(db)}/timeline")

    assert response.status_code == 202
    assert _run_status(db, response.json()["timeline_request_id"]) == "queued"
    assert proxy.urls == []


def test_the_post_does_not_wait_for_the_wake(
    client: TestClient, db: Session, proxy: _Proxy
) -> None:
    """The proxy may hold the wake for the whole boot; the answer may not."""
    proxy.hold.clear()

    with patch.object(imagery_service, "_publish_timeline_task"):
        response = client.post(f"/api/v1/parcels/{_parcel(db)}/timeline")
    still_held = not proxy.answered.acquire(blocking=False)
    proxy.hold.set()
    proxy.wait_for_answers(0 if not still_held else 1)

    assert response.status_code == 202
    assert still_held, "the POST answered only after the wake did"


def test_a_job_that_was_not_queued_sends_no_wake(db: Session, proxy: _Proxy) -> None:
    from kombu.exceptions import OperationalError

    request, _ = imagery_service.get_or_create_timeline_request(db, _parcel(db))

    with patch.object(
        imagery_service, "_publish_timeline_task", side_effect=OperationalError("broker down")
    ):
        assert imagery_service.dispatch_timeline_task(db, request) is False

    assert worker_wake._last_sent_at == 0.0
    assert proxy.urls == []


def test_no_wake_is_sent_when_no_address_is_configured(db: Session) -> None:
    """Local runs, and scripts on the worker's own machine."""
    request, _ = imagery_service.get_or_create_timeline_request(db, _parcel(db))

    with (
        patch.object(imagery_service, "_publish_timeline_task"),
        patch.object(worker_wake.httpx, "get") as get,
        patch.object(worker_wake.threading, "Thread") as thread,
    ):
        assert imagery_service.dispatch_timeline_task(db, request) is True

    get.assert_not_called()
    thread.assert_not_called()


def test_an_answer_that_is_not_200_is_logged_as_an_error(
    proxy: _Proxy, caplog: pytest.LogCaptureFixture
) -> None:
    proxy.status = 503

    with caplog.at_level(logging.INFO, logger="app.services.worker_wake"):
        assert worker_wake.wake_worker("dispatch") is True
        proxy.wait_for_answers()

    [record] = [r for r in caplog.records if r.message == "Worker wake answered"]
    assert record.levelno == logging.ERROR
    assert record.status == 503  # type: ignore[attr-defined]  # field passed as logging `extra`


# ── Status route ──────────────────────────────────────────────────────────────


def test_the_status_route_wakes_again_for_an_old_queued_run(
    client: TestClient, db: Session, proxy: _Proxy
) -> None:
    run = _queued_run(db, age_s=worker_wake.QUEUED_REWAKE_AFTER_S + 5)

    assert client.get(f"/api/v1/timeline-requests/{run}").json()["status"] == "queued"

    proxy.wait_for_answers()
    assert proxy.urls == [_URL]


def test_the_status_route_does_not_wake_for_a_fresh_queued_run(
    client: TestClient, db: Session, proxy: _Proxy
) -> None:
    """Its dispatch sent a wake moments ago, and a boot takes about 10 s."""
    run = _queued_run(db, age_s=1)

    assert client.get(f"/api/v1/timeline-requests/{run}").json()["status"] == "queued"

    assert worker_wake._last_sent_at == 0.0
    assert proxy.urls == []


def test_the_status_route_does_not_wake_for_a_run_a_worker_has(
    client: TestClient, db: Session, proxy: _Proxy
) -> None:
    run = _queued_run(db, age_s=600, status="processing")

    assert client.get(f"/api/v1/timeline-requests/{run}").json()["status"] == "processing"

    assert worker_wake._last_sent_at == 0.0
    assert proxy.urls == []


def test_a_polling_page_sends_one_wake_per_window(
    client: TestClient, db: Session, proxy: _Proxy
) -> None:
    """The page asks every 2 s for as long as the run is in flight."""
    run = _queued_run(db, age_s=600)

    for _ in range(5):
        client.get(f"/api/v1/timeline-requests/{run}")

    proxy.wait_for_answers()
    assert proxy.urls == [_URL]


# ── Autocomplete ──────────────────────────────────────────────────────────────


def _autocomplete(client: TestClient, q: str) -> httpx.Response:
    """One autocomplete request, answered from the route's cache."""
    with patch("app.api.v1.geocode._cached_suggestions", return_value=[]):
        return client.get("/api/v1/geocode/autocomplete", params={"q": q})


def test_a_burst_of_autocomplete_requests_sends_one_wake(
    client: TestClient, proxy: _Proxy, monkeypatch: pytest.MonkeyPatch
) -> None:
    for typed in ("143", "1437", "1437 b", "1437 ba", "1437 bannock"):
        assert _autocomplete(client, typed).status_code == 200

    proxy.wait_for_answers()
    assert proxy.urls == [_URL]

    # The window ends: the bound is one a window, not one ever.
    monkeypatch.setattr(
        worker_wake, "_last_sent_at", worker_wake._last_sent_at - worker_wake.EARLY_WAKE_WINDOW_S
    )
    assert _autocomplete(client, "1437 bannock st").status_code == 200
    proxy.wait_for_answers()
    assert len(proxy.urls) == 2


def test_the_autocomplete_answer_does_not_wait_for_the_wake(
    client: TestClient, proxy: _Proxy
) -> None:
    proxy.hold.clear()

    response = _autocomplete(client, "1437 bannock")
    still_held = not proxy.answered.acquire(blocking=False)
    proxy.hold.set()
    proxy.wait_for_answers(0 if not still_held else 1)

    assert response.status_code == 200
    assert proxy.urls == [_URL]
    assert still_held, "the suggestions were answered only after the wake was"


def test_a_wake_sent_for_a_dispatch_counts_against_the_autocomplete_window(
    client: TestClient, proxy: _Proxy
) -> None:
    assert worker_wake.wake_worker("dispatch") is True
    proxy.wait_for_answers()

    assert _autocomplete(client, "1437 bannock").status_code == 200

    assert proxy.urls == [_URL]


# ── The start of a search ─────────────────────────────────────────────────────


def _search(client: TestClient, address: str, geocoder: Any) -> httpx.Response:
    with patch("app.api.v1.geocode.geocoder_service.geocode_address", geocoder):
        return client.post("/api/v1/geocode", json={"address": address})


def test_a_search_wakes_the_worker_before_the_geocoder_is_asked(
    client: TestClient, proxy: _Proxy
) -> None:
    """The dispatch comes a second or two later; the boot should not wait for it."""
    from app.services import geocoder as geocoder_service

    claimed_before_geocoding = []

    async def geocoder(**kwargs: Any) -> None:
        claimed_before_geocoding.append(worker_wake._last_sent_at > 0)
        raise geocoder_service.AddressNotFoundError("no match")

    response = _search(client, "1437 Bannock St, Denver, CO 80202", geocoder)
    proxy.wait_for_answers()

    assert response.status_code == 422
    assert claimed_before_geocoding == [True]
    assert proxy.seen == ["wake"]


def test_a_search_that_is_refused_unasked_sends_no_wake(client: TestClient, proxy: _Proxy) -> None:
    async def geocoder(**kwargs: Any) -> None:
        raise AssertionError("an address with no place is not geocoded")

    assert _search(client, "1437 Bannock St", geocoder).status_code == 422

    assert worker_wake._last_sent_at == 0.0
    assert proxy.urls == []


def test_a_search_after_typing_sends_no_second_early_wake(
    client: TestClient, proxy: _Proxy
) -> None:
    from app.services import geocoder as geocoder_service

    async def geocoder(**kwargs: Any) -> None:
        raise geocoder_service.AddressNotFoundError("no match")

    assert _autocomplete(client, "1437 bannock").status_code == 200
    proxy.wait_for_answers()
    _search(client, "1437 Bannock St, Denver, CO 80202", geocoder)

    assert proxy.urls == [_URL]


def test_the_wake_address_must_be_a_url() -> None:
    from pydantic import ValidationError

    from app.config import Settings

    base = {"database_url": "postgresql://test:test@localhost/test", "_env_file": None}
    assert Settings(**base, worker_wake_url="").worker_wake_url is None  # type: ignore[arg-type]  # pydantic-settings' _env_file is not in the model's signature
    with pytest.raises(ValidationError):
        Settings(**base, worker_wake_url="plotline-worker.flycast")  # type: ignore[arg-type]  # as above
