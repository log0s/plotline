"""Clients must survive connections that died while the machine was suspended (SL-7)."""

from __future__ import annotations

import asyncio
import time
from asyncio import StreamWriter
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import patch

import pytest

from app import db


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
