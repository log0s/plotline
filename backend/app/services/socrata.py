"""Socrata SODA API client.

Provides a generic async function for querying any Socrata open data portal.
Used by county adapters to fetch property sales, permits, and other records.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.services.open_data import (
    MAX_PAGES,
    PAGE_SIZE,
    Page,
    PagedRows,
    get_with_retry,
    read_all_pages,
)

logger = logging.getLogger(__name__)


class SocrataError(Exception):
    """Raised when a Socrata API request fails."""


async def query_socrata(
    domain: str,
    resource_id: str,
    *,
    where: str | None = None,
    order: str | None = None,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES,
    app_token: str | None = None,
    timeout: float = 30.0,
) -> PagedRows:
    """Query a Socrata dataset via the SODA API and return every matching row.

    Args:
        domain: Socrata portal hostname (e.g. "data.denvergov.org").
        resource_id: The 4x4 dataset identifier (e.g. "hmrh-5s3x").
        where: SoQL WHERE clause (optional).
        order: SoQL ORDER clause (optional). The row's own ``:id`` is always
            appended: paging needs an order in which no two rows tie.
        page_size: Rows asked for per page.
        max_pages: Pages read before the answer is returned as cut.
        app_token: Optional Socrata app token for higher rate limits.
        timeout: HTTP timeout and retry budget, in seconds, per page.

    Returns:
        The rows, and whether they were cut at the page bound.

    Raises:
        SocrataError: On HTTP errors or unexpected responses. A transient
            failure is asked again within ``timeout`` first (``open_data``);
            any other 4xx is the portal's answer and raises at once.
    """
    params: dict[str, str | int] = {
        "$limit": page_size,
        "$order": f"{order}, :id" if order else ":id",
    }
    if where:
        params["$where"] = where

    headers: dict[str, str] = {}
    if app_token:
        headers["X-App-Token"] = app_token

    logger.info(
        "Socrata query",
        extra={"domain": domain, "resource": resource_id, "where": where},
    )

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:

        async def fetch_page(offset: int) -> Page:
            rows = await _get_page(
                client, domain, resource_id, {**params, "$offset": offset}, headers, timeout
            )
            # SODA does not say how many rows a query matches, so a full
            # page is the only sign of another.
            return Page(rows, more=len(rows) >= page_size)

        answer = await read_all_pages(
            fetch_page, max_pages=max_pages, what=f"{domain}/{resource_id}"
        )

    logger.info(
        "Socrata response",
        extra={
            "domain": domain,
            "resource": resource_id,
            "rows": len(answer.rows),
            "truncated": answer.truncated,
        },
    )
    return answer


async def _get_page(
    client: httpx.AsyncClient,
    domain: str,
    resource_id: str,
    params: dict[str, str | int],
    headers: dict[str, str],
    timeout: float,
) -> list[dict[str, Any]]:
    url = f"https://{domain}/resource/{resource_id}.json"
    try:
        resp = await get_with_retry(client, url, params=params, headers=headers, budget_s=timeout)
    except httpx.TimeoutException as exc:
        raise SocrataError(f"Timeout querying {domain}/{resource_id}") from exc
    except httpx.RequestError as exc:
        raise SocrataError(f"Request error: {exc}") from exc

    # A 404 raises like any other non-200. It used to return `[]`, which
    # made a retired or renamed dataset — the 4x4 resource ids in
    # `county_adapters.py` are the only thing between us and one — read as
    # "this address has no sales", and the property task then completed
    # with zero. Property has no per-year ledger (m3-design §6), so the
    # task status is the whole record: an adapter that cannot tell the two
    # apart leaves nothing behind that a later reader could correct.
    if resp.status_code != 200:
        logger.error(
            "Socrata error response",
            extra={
                "domain": domain,
                "resource": resource_id,
                "status": resp.status_code,
                "body": resp.text[:500],
            },
        )
        raise SocrataError(f"Socrata returned {resp.status_code} for {domain}/{resource_id}")

    # A portal can answer 200 with an HTML error page or a truncated
    # body. Wrapping the decode here keeps it a SocrataError, so the
    # caller's per-query handler fails one query instead of the task.
    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        logger.error(
            "Socrata returned non-JSON body",
            extra={"domain": domain, "resource": resource_id, "body": resp.text[:200]},
        )
        raise SocrataError(
            f"Socrata returned invalid JSON for {domain}/{resource_id}: {resp.text[:200]}"
        ) from exc

    if not isinstance(data, list):
        raise SocrataError(f"Unexpected response type: {type(data).__name__}")
    return data
