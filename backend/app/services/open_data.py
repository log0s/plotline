"""What the three county open-data clients share: one retry rule, one paging rule.

ArcGIS, Socrata and CKAN portals fail the same transient ways, and until
TA-4 only the ArcGIS client asked again, and only after a 429. One 503 from
San Jose's CKAN, answered in 0.4 s, was one failed query and a ``partial``
property task (CA-12).

Each client also asked for one page and logged a warning when it came back
full (NEW-3). The task still said ``complete``. Four of production's five
New York permit answers were cut at 100 rows that way, of 197 to 1,924.
"""

from __future__ import annotations

import asyncio
import logging
import random
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx

logger = logging.getLogger(__name__)

RETRY_ATTEMPTS = 3

# A 429 is "slow down". The 5xx four are a gateway or a backend that did not
# answer this time. Every other 4xx is the portal's answer to the request as
# written, a retired dataset or a query it will not parse, and asking again
# gets the same answer: it is returned at once.
RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})

# Cap on an honoured ``Retry-After``. Esri publishes no value, so a portal is
# free to ask for minutes; the whole query has its budget to live and a
# longer sleep would only burn it before raising anyway.
RETRY_AFTER_CAP_S = 20.0

RETRY_JITTER_FRACTION = 0.25

# One query reads at most PAGE_SIZE * MAX_PAGES rows: 5,000. The largest
# answer read in production is 1,924 (NYC permits, 2026-12-27). An answer
# with rows left at the bound is cut, and says so (``PagedRows.truncated``).
PAGE_SIZE = 1000
MAX_PAGES = 5


@dataclass(frozen=True)
class Page:
    """One page of an answer. ``more``: the service holds rows after it."""

    rows: list[dict[str, Any]]
    more: bool


@dataclass(frozen=True)
class PagedRows:
    """A whole answer, or one cut at the page bound.

    The three states a caller has to keep apart: rows with ``truncated``
    false is the whole answer, and no rows is then "nothing there";
    ``truncated`` is an answer known to be missing rows; a failure is the
    client's exception, never a ``PagedRows``.
    """

    rows: list[dict[str, Any]]
    truncated: bool = False


async def read_all_pages(
    fetch_page: Callable[[int], Awaitable[Page]],
    *,
    max_pages: int = MAX_PAGES,
    what: str,
) -> PagedRows:
    """Read pages from offset 0 until the service says there is no more.

    ``fetch_page`` takes the offset, which is the number of rows read so
    far, so a service that hands back a shorter page than was asked for is
    still read in order. Its queries must carry a total order, or two pages
    can hold the same row and miss another. A page that fails raises through
    here: the rows already read are not an answer.
    """
    rows: list[dict[str, Any]] = []
    for _ in range(max_pages):
        page = await fetch_page(len(rows))
        rows.extend(page.rows)
        if not page.more:
            return PagedRows(rows)
        if not page.rows:
            break
    logger.warning(
        "Open-data answer is cut at the page bound",
        extra={"what": what, "rows": len(rows), "max_pages": max_pages},
    )
    return PagedRows(rows, truncated=True)


def _retry_wait(resp: httpx.Response | None, fallback: float) -> float:
    """Seconds to wait before asking again, from Retry-After or the backoff.

    Jitter is upward-only so a burst of parcels refused together does not
    resume in lockstep; ``Retry-After`` is never undercut, only capped.
    """
    raw = resp.headers.get("retry-after") if resp is not None else None
    wait = fallback
    if isinstance(raw, str) and raw:
        try:
            wait = min(max(0.0, float(raw.strip())), RETRY_AFTER_CAP_S)
        except ValueError:
            wait = fallback  # HTTP-date form: fall back to the backoff
    return wait * (1.0 + random.random() * RETRY_JITTER_FRACTION)


def _may_ask_again(attempt: int, started: float, wait: float, budget_s: float) -> bool:
    return attempt < RETRY_ATTEMPTS and time.monotonic() - started + wait <= budget_s


async def get_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict[str, str | int],
    headers: dict[str, str] | None = None,
    budget_s: float,
) -> httpx.Response:
    """GET, asking again after a transient failure, inside ``budget_s``.

    Returns the last response when the attempts or the budget run out,
    whatever its status, and re-raises the last transport error: the caller
    turns either into its own failed query. A query that could not be made
    is never an empty result.

    ``budget_s`` is the whole query's time, sleeping included: another
    attempt starts only while the time already spent leaves room for the
    wait. So a refusal that arrives in under a second is asked again, and a
    request that spent the full timeout waiting is not, which keeps a query
    inside the time its caller already assumes.
    """
    started = time.monotonic()
    delay = 1.0
    attempt = 0
    while True:
        attempt += 1
        try:
            resp = await client.get(url, params=params, headers=headers)
        except httpx.TransportError as exc:
            wait = _retry_wait(None, delay)
            if not _may_ask_again(attempt, started, wait, budget_s):
                raise
            failure = type(exc).__name__
        else:
            if resp.status_code not in RETRYABLE_STATUSES:
                return resp
            wait = _retry_wait(resp, delay)
            if not _may_ask_again(attempt, started, wait, budget_s):
                return resp
            failure = str(resp.status_code)

        logger.warning(
            "Open-data query failed; asking again",
            extra={"url": url, "failure": failure, "attempt": attempt, "wait_s": wait},
        )
        await asyncio.sleep(wait)
        delay *= 2
