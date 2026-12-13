"""Database and Redis connection management.

SQLAlchemy sessions are synchronous throughout; async request handlers push
DB work into the threadpool rather than the ORM being async. The engine and
sessionmaker are created once at module import time from DATABASE_URL.

Redis has two client families here rather than one: a shared synchronous
client in binary mode, and a set of asyncio clients keyed by event loop —
``redis.asyncio`` connections are loop-affine and the Celery worker runs
each task in its own ``asyncio.run()`` loop.
"""

from __future__ import annotations

import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# Connections unused for longer than this may have slept through a suspend.
# Fly suspends after about five idle minutes, so this has to stay below that.
# Measured on the wall clock: a monotonic clock stops while suspended.
_MAX_IDLE_S = 240

# The API machine suspends when idle (fly.toml) and wakes with a pool full of
# connections the far side has silently dropped. Pre-ping alone cannot detect
# that: the ping is never acknowledged and the kernel retries it for ~15
# minutes, hanging the request. pool_recycle replaces anything old enough to
# have slept; tcp_user_timeout bounds the ping on whatever is left.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=_MAX_IDLE_S,
    connect_args={"tcp_user_timeout": 5000},
    pool_size=10,
    max_overflow=20,
    echo=(settings.app_env == "development"),
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency — yields a DB session and ensures it's closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    """Probe the database — used by the health endpoint.

    Wraps the probe in a 2-second statement_timeout so a slow but
    not-quite-dead Postgres can't make the health endpoint hang
    (which would let a load balancer think the instance is healthy
    while requests pile up behind a stuck DB).

    SET LOCAL is scoped to the transaction, so the setting won't leak
    back into pooled connections used by request handlers.
    """
    from sqlalchemy.exc import SQLAlchemyError

    try:
        with engine.connect() as conn, conn.begin():
            conn.execute(text("SET LOCAL statement_timeout = '2s'"))
            conn.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False


# ── Redis ────────────────────────────────────────────────────────────────────

import asyncio  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

import redis as _redis_lib  # noqa: E402
import redis.asyncio as _redis_async_lib  # noqa: E402
from redis.asyncio.retry import Retry as _AsyncRetry  # noqa: E402
from redis.backoff import NoBackoff  # noqa: E402
from redis.retry import Retry as _Retry  # noqa: E402

# Without these, a Redis whose TCP connection is up but which has stopped
# answering blocks forever: the health probe, every rate-limit check, and
# the SAS cache all wait on a reply that never comes, and the fail-open
# `except (RedisError, OSError)` never gets the chance to fire. Matches the
# 2-second statement_timeout the DB probe above uses for the same reason.
_REDIS_TIMEOUT = 2

# One retry, on a fresh connection: the first command after a suspend can land
# on a dead socket, and the fail-closed rate limiter turns that into a 503.
_REDIS_RETRIES = 1

_redis_lock = threading.Lock()
_async_redis_lock = threading.Lock()
_redis_client: _redis_lib.Redis[bytes] | None = None
_redis_last_used = 0.0
# Keyed by event loop: the Celery worker runs each task in its own
# asyncio.run() loop, and redis.asyncio connections are loop-affine —
# a single shared client breaks under concurrent tasks.
_async_redis_clients: dict[asyncio.AbstractEventLoop, _redis_async_lib.Redis[bytes]] = {}
_async_redis_last_used: dict[asyncio.AbstractEventLoop, float] = {}


def _went_idle(last_used: float) -> bool:
    """Whether a client's connections may have died while the machine slept.

    Callers replace the client rather than disconnect it, so a command still
    in flight on the old one finishes undisturbed. The retry below covers
    anything this misses, at the cost of one ``_REDIS_TIMEOUT``.
    """
    return time.time() - last_used > _MAX_IDLE_S


def get_redis() -> _redis_lib.Redis[bytes]:
    """Return a shared Redis client (binary mode for tile bytes)."""
    global _redis_client, _redis_last_used
    with _redis_lock:
        if _redis_client is None or _went_idle(_redis_last_used):
            _redis_client = _redis_lib.from_url(
                settings.redis_url,
                decode_responses=False,
                socket_timeout=_REDIS_TIMEOUT,
                socket_connect_timeout=_REDIS_TIMEOUT,
                retry=_Retry(NoBackoff(), _REDIS_RETRIES),
            )
        _redis_last_used = time.time()
        return _redis_client


def get_async_redis() -> _redis_async_lib.Redis[bytes]:
    """Return an asyncio Redis client bound to the running event loop."""
    loop = asyncio.get_running_loop()
    with _async_redis_lock:
        client = _async_redis_clients.get(loop)
        if client is None or _went_idle(_async_redis_last_used[loop]):
            client = _redis_async_lib.from_url(
                settings.redis_url,
                decode_responses=False,
                socket_timeout=_REDIS_TIMEOUT,
                socket_connect_timeout=_REDIS_TIMEOUT,
                retry=_AsyncRetry(NoBackoff(), _REDIS_RETRIES),
            )
            _async_redis_clients[loop] = client
        _async_redis_last_used[loop] = time.time()
        return client


async def close_async_redis() -> None:
    """Close this event loop's async Redis client and release connections.

    Over TLS a close waits for the server's reply, which never comes on a
    connection that died during suspend. That must not raise: this runs in
    ``finally`` blocks, where it would replace a finished run's result.
    """
    loop = asyncio.get_running_loop()
    client = _async_redis_clients.pop(loop, None)
    _async_redis_last_used.pop(loop, None)
    if client is None:
        return
    try:
        # type-ignore: types-redis stubs lag redis 5+, where aclose()
        # replaces the deprecated close()
        await client.aclose()  # type: ignore[attr-defined]
    except (_redis_lib.RedisError, OSError) as exc:
        logger.warning("Redis close failed: %s", exc)


def check_redis_connection() -> bool:
    """Probe Redis — used by the health endpoint."""
    try:
        return get_redis().ping()
    except (_redis_lib.RedisError, OSError):
        return False
