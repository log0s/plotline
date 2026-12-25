"""Two visitors and one stranded request, on real row locks (DS-1).

``test_imagery.py`` stages the same race one step at a time on SQLite, which
has no row locks and stores timestamps as text. Here both visitors are
running at once against a migrated PostgreSQL database, so the lock in
``_fail_stranded_request``, the real ``uq_timeline_requests_parcel_inflight``
and the age of a ``timestamptz`` are all the real thing.

Skipped without ``TEST_POSTGRES_URL``, and a failure rather than a skip in CI.
The database it names is never touched: the test migrates a throwaway one.
"""

from __future__ import annotations

import logging
import os
import threading
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from alembic import command
from app.models.parcels import TimelineRequest, TimelineRequestTask
from app.services import imagery
from tests.test_migrations_postgres import (
    _MAINTENANCE_URL,
    _alembic_config,
    _database_url,
    _temp_database,
    requires_postgres,
)


def test_the_stale_holder_race_is_not_silently_skipped() -> None:
    if os.environ.get("CI") and not _MAINTENANCE_URL:
        pytest.fail(
            "TEST_POSTGRES_URL is not set, so the two-visitor test would skip. "
            "CI must run it; see .github/workflows/deploy.yml."
        )


def _stranded_parcel(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    """A parcel whose only request is a scoped backfill that died two hours ago."""
    parcel_id, stranded_id = uuid.uuid4(), uuid.uuid4()
    stamp = datetime.now(UTC) - timedelta(hours=2)
    with Session(engine) as db:
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point)"
                " VALUES (:id, '1437 Bannock St', 39.7, -104.9,"
                " ST_SetSRID(ST_MakePoint(-104.9, 39.7), 4326))"
            ),
            {"id": parcel_id},
        )
        db.add(
            TimelineRequest(
                id=stranded_id,
                parcel_id=parcel_id,
                status="processing",
                sources=["landsat"],
                origin="backfill",
                created_at=stamp,
                updated_at=stamp,
            )
        )
        db.flush()
        db.add(
            TimelineRequestTask(
                id=uuid.uuid4(),
                timeline_request_id=stranded_id,
                source="landsat",
                status="processing",
                items_found=0,
            )
        )
        db.commit()
    return parcel_id, stranded_id


def _wait_until_blocked(engine: Engine, sessions: int, timeout: float = 15.0) -> None:
    """Return once ``sessions`` backends of this database are waiting on a lock."""
    deadline = time.monotonic() + timeout
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as watcher:
        while time.monotonic() < deadline:
            waiting = watcher.execute(
                text(
                    "SELECT count(*) FROM pg_stat_activity"
                    " WHERE datname = current_database() AND wait_event_type = 'Lock'"
                )
            ).scalar_one()
            if waiting >= sessions:
                return
            time.sleep(0.05)
    pytest.fail(f"{sessions} visitors never both reached the stranded request's lock")


@requires_postgres
def test_two_visitors_at_once_share_one_new_request(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Both visitors have read the stranded holder as stale before either acts.

    That is forced, not hoped for: the test holds the holder's row lock until
    both are provably waiting on it. One must fail the holder and the other
    must find that done, and both must leave with the same new request.
    """
    with _temp_database() as url:
        with _database_url(url):
            command.upgrade(_alembic_config(), "head")
        engine = create_engine(url, poolclass=NullPool)
        try:
            parcel_id, stranded_id = _stranded_parcel(engine)
            visits = sessionmaker(bind=engine)
            outcomes: list[tuple[uuid.UUID, bool]] = []
            errors: list[BaseException] = []

            def visit() -> None:
                try:
                    with visits() as db:
                        request, created = imagery.get_or_create_timeline_request(db, parcel_id)
                        outcomes.append((request.id, created))
                except BaseException as exc:  # noqa: BLE001  # re-raised on the test's thread below
                    errors.append(exc)

            visitors = [threading.Thread(target=visit, daemon=True) for _ in range(2)]
            with (
                caplog.at_level(logging.WARNING, logger="app.services.imagery"),
                engine.connect() as holding,
            ):
                holding.execute(
                    text("SELECT 1 FROM timeline_requests WHERE id = :id FOR UPDATE"),
                    {"id": stranded_id},
                )
                for visitor in visitors:
                    visitor.start()
                _wait_until_blocked(engine, len(visitors))
                holding.rollback()
                for visitor in visitors:
                    visitor.join(timeout=20)

            if errors:
                raise errors[0]
            assert len(outcomes) == 2, "a visitor is still waiting"
            assert len({request_id for request_id, _ in outcomes}) == 1
            assert sorted(created for _, created in outcomes) == [False, True]
            new_id = outcomes[0][0]
            assert new_id != stranded_id

            with Session(engine) as db:
                requests = {
                    r.id: r.status
                    for r in db.query(TimelineRequest).filter(
                        TimelineRequest.parcel_id == parcel_id
                    )
                }
                task_statuses = [
                    t.status
                    for t in db.query(TimelineRequestTask).filter(
                        TimelineRequestTask.timeline_request_id == stranded_id
                    )
                ]
            assert requests == {stranded_id: "failed", new_id: "queued"}
            assert task_statuses == ["failed"]
            assert caplog.text.count("Taking over stale in-flight timeline request") == 1
        finally:
            engine.dispose()
