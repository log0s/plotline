"""Clients must survive connections that died while the machine was suspended (SL-7)."""

from __future__ import annotations

import asyncio
import socket
import threading
import time
import uuid
from asyncio import StreamWriter
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from unittest.mock import patch

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import db
from app.models.parcels import TimelineRequest


def test_engine_bounds_connections_that_died_during_suspend() -> None:
    with (
        patch.object(db.engine.dialect, "connect", side_effect=RuntimeError("stop")) as connect,
        pytest.raises(RuntimeError, match="stop"),
    ):
        db.engine.raw_connection()

    assert 0 < connect.call_args.kwargs["tcp_user_timeout"] <= 5000
    # Fly suspends after about five idle minutes; recycle sooner than that.
    assert 0 < db.engine.pool._recycle < 300


@asynccontextmanager
async def _redis_that_can_die() -> AsyncIterator[tuple[set[StreamWriter], set[StreamWriter]]]:
    """A fake Redis. Connections moved into ``dead`` stay open and stop answering."""
    live: set[StreamWriter] = set()
    dead: set[StreamWriter] = set()

    async def serve(reader: asyncio.StreamReader, writer: StreamWriter) -> None:
        live.add(writer)
        while data := await reader.read(4096):
            if writer not in dead:
                writer.write(b"+PONG\r\n" if b"PING" in data else b"+OK\r\n" * data.count(b"*"))
        writer.close()

    server = await asyncio.start_server(serve, "127.0.0.1", 0)
    url = f"redis://127.0.0.1:{server.sockets[0].getsockname()[1]}/0"
    with patch.object(db.settings, "redis_url", url), patch.object(db, "_REDIS_TIMEOUT", 0.2):
        try:
            yield live, dead
        finally:
            await db.close_async_redis()
            server.close()


@pytest.mark.asyncio
async def test_first_redis_command_after_a_dead_connection_succeeds() -> None:
    async with _redis_that_can_die() as (live, dead):
        client = db.get_async_redis()
        assert await client.ping()
        dead |= live
        assert await client.ping()
        assert len(live) == 2


@pytest.mark.asyncio
async def test_idle_async_redis_skips_dead_connections_without_waiting() -> None:
    async with _redis_that_can_die() as (live, dead):
        with patch.object(db, "_REDIS_RETRIES", 0):
            first = db.get_async_redis()
            assert await first.ping()
            assert db.get_async_redis() is first
            dead |= live
            db._async_redis_last_used[asyncio.get_running_loop()] -= db._MAX_IDLE_S + 1
            assert await db.get_async_redis().ping()


@pytest.mark.asyncio
async def test_closing_a_dead_redis_connection_does_not_raise(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Over TLS the close waits for a reply that never comes (SL-8)."""

    async def never_confirmed(_writer: StreamWriter) -> None:
        await asyncio.Event().wait()

    async with _redis_that_can_die():
        assert await db.get_async_redis().ping()
        with patch.object(StreamWriter, "wait_closed", never_confirmed):
            await db.close_async_redis()

    assert "Redis close failed" in caplog.text
    assert asyncio.get_running_loop() not in db._async_redis_clients


def test_idle_sync_redis_is_replaced() -> None:
    first = db.get_redis()
    assert db.get_redis() is first
    with patch.object(db, "_redis_last_used", time.time() - db._MAX_IDLE_S - 1):
        assert db.get_redis() is not first


# ── The job publisher (PB-1) ──────────────────────────────────────────────────


class _Broker:
    """A fake Redis for Celery's publisher.

    Connections in ``dead`` stay open and stop answering, which is what a
    suspend leaves behind. ``silent`` does that to every connection, new ones
    included.
    """

    def __init__(self) -> None:
        self.connections: list[socket.socket] = []
        self.dead: set[socket.socket] = set()
        self.silent = False
        self.jobs_queued = 0
        self._server = socket.create_server(("127.0.0.1", 0))
        self.url = f"redis://127.0.0.1:{self._server.getsockname()[1]}/0"
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self) -> None:
        while True:
            try:
                conn, _ = self._server.accept()
            except OSError:
                return
            self.connections.append(conn)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        queued_in_transaction: int | None = None
        while True:
            try:
                data = conn.recv(65536)
            except OSError:
                return
            if not data:
                return
            if self.silent or conn in self.dead:
                continue
            reply = b""
            for name in _command_names(data):
                if name == b"MULTI":
                    queued_in_transaction = 0
                    reply += b"+OK\r\n"
                elif name == b"EXEC":
                    reply += b"*%d\r\n" % (queued_in_transaction or 0)
                    reply += b":0\r\n" * (queued_in_transaction or 0)
                    queued_in_transaction = None
                elif queued_in_transaction is not None:
                    queued_in_transaction += 1
                    reply += b"+QUEUED\r\n"
                elif name == b"PING":
                    reply += b"+PONG\r\n"
                else:
                    self.jobs_queued += name == b"LPUSH"
                    reply += b"+OK\r\n" if name == b"CLIENT" else b":1\r\n"
            conn.sendall(reply)

    def close(self) -> None:
        self._server.close()
        for conn in self.connections:
            conn.close()


def _command_names(data: bytes) -> list[bytes]:
    """The command name of each RESP array in one read."""
    names = []
    lines = iter(data.split(b"\r\n"))
    for line in lines:
        if not line.startswith(b"*"):
            continue
        arguments = [next(lines) for _ in range(2 * int(line[1:]))][1::2]
        names.append(arguments[0].upper())
    return names


@contextmanager
def _broker_that_can_die() -> Iterator[_Broker]:
    from app.tasks.celery_app import celery_app

    broker = _Broker()
    real_url = celery_app.conf.broker_url
    celery_app.conf.broker_url = broker.url
    try:
        with patch.object(db, "_REDIS_TIMEOUT", 0.2):
            yield broker
    finally:
        celery_app.conf.broker_url = real_url
        broker.close()


def _queued_request(session: Session) -> TimelineRequest:
    from app.services.imagery import get_or_create_timeline_request

    parcel_id = uuid.uuid4()
    session.execute(
        text(
            "INSERT INTO parcels (id, address, latitude, longitude, point) "
            "VALUES (:id, 'x', 39.7, -105.0, 'POINT(-105.0 39.7)')"
        ),
        {"id": str(parcel_id)},
    )
    session.commit()
    request, _ = get_or_create_timeline_request(session, parcel_id)
    return request


def _dispatch(session: Session, request: TimelineRequest) -> bool:
    """Dispatch on a watchdog: a hang must fail the test, not stall the suite."""
    from app.services.imagery import dispatch_timeline_task

    outcome: list[bool] = []
    worker = threading.Thread(
        target=lambda: outcome.append(dispatch_timeline_task(session, request)), daemon=True
    )
    worker.start()
    worker.join(5)
    assert outcome, "dispatch_timeline_task was still waiting on the broker after 5 s"
    return outcome[0]


def test_dispatch_does_not_reuse_a_connection_that_died_during_suspend(db: Session) -> None:
    with _broker_that_can_die() as broker:
        assert _dispatch(db, _queued_request(db)) is True
        broker.dead.update(broker.connections)

        assert _dispatch(db, _queued_request(db)) is True
        assert broker.jobs_queued == 2


def test_dispatch_to_a_broker_that_stopped_answering_fails_the_request(db: Session) -> None:
    with _broker_that_can_die() as broker:
        broker.silent = True
        request = _queued_request(db)

        assert _dispatch(db, request) is False

    assert request.status == "failed"
    assert request.error_message == "Could not queue the timeline job"
