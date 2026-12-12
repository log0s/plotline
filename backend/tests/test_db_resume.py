"""Clients must survive connections that died while the machine was suspended (SL-7)."""

from __future__ import annotations

import asyncio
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


@pytest.mark.asyncio
async def test_first_redis_command_after_a_dead_connection_succeeds() -> None:
    dead: set[asyncio.StreamWriter] = set()
    live: set[asyncio.StreamWriter] = set()

    async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        live.add(writer)
        while data := await reader.read(4096):
            if writer not in dead:
                writer.write(b"+PONG\r\n" if b"PING" in data else b"+OK\r\n" * data.count(b"*"))
        writer.close()

    server = await asyncio.start_server(serve, "127.0.0.1", 0)
    url = f"redis://127.0.0.1:{server.sockets[0].getsockname()[1]}/0"
    with patch.object(db.settings, "redis_url", url), patch.object(db, "_REDIS_TIMEOUT", 0.2):
        try:
            client = db.get_async_redis()
            assert await client.ping()
            dead |= live
            assert await client.ping()
        finally:
            await db.close_async_redis()
            server.close()
    assert len(live) == 2
