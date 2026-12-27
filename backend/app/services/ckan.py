"""CKAN Datastore API client.

Generic async helper for querying CKAN open data portals, used by county
adapters for jurisdictions that publish data on CKAN (e.g. San Jose).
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


class CKANError(Exception):
    """Raised when a CKAN Datastore query fails."""


async def query_ckan_datastore(
    domain: str,
    resource_id: str,
    *,
    q: str | None = None,
    filters: dict[str, Any] | None = None,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES,
    timeout: float = 30.0,
) -> PagedRows:
    """Query a CKAN Datastore resource and return every matching row.

    Args:
        domain: CKAN portal hostname (e.g. "data.sanjoseca.gov").
        resource_id: The resource UUID.
        q: Full-text search query (optional).
        filters: Dict of exact-match filters (optional).
        page_size: Rows asked for per page.
        max_pages: Pages read before the answer is returned as cut.
        timeout: HTTP timeout and retry budget, in seconds, per page.

    Returns:
        The rows, and whether they were cut at the page bound.

    Raises:
        CKANError: On HTTP errors or unexpected responses. A transient
            failure is asked again within ``timeout`` first (``open_data``);
            any other 4xx is the portal's answer and raises at once.
    """
    params: dict[str, str | int] = {
        "resource_id": resource_id,
        "limit": page_size,
        # The datastore's own row number. Without a sort the order of a
        # search is the server's to choose, and two pages of it need not be
        # two parts of one list (NEW-3). San Jose accepts it beside ``q``
        # (read 2026-12-27).
        "sort": "_id asc",
    }
    if q:
        params["q"] = q
    if filters:
        params["filters"] = json.dumps(filters)

    logger.info(
        "CKAN datastore query",
        extra={"domain": domain, "resource": resource_id, "q": q},
    )

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:

        async def fetch_page(offset: int) -> Page:
            return await _get_page(
                client, domain, resource_id, {**params, "offset": offset}, page_size, timeout
            )

        answer = await read_all_pages(
            fetch_page, max_pages=max_pages, what=f"{domain}/{resource_id}"
        )

    logger.info(
        "CKAN response",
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
    page_size: int,
    timeout: float,
) -> Page:
    url = f"https://{domain}/api/3/action/datastore_search"
    try:
        resp = await get_with_retry(client, url, params=params, budget_s=timeout)
    except httpx.TimeoutException as exc:
        raise CKANError(f"Timeout querying {domain}/{resource_id}") from exc
    except httpx.RequestError as exc:
        raise CKANError(f"Request error: {exc}") from exc

    if resp.status_code != 200:
        logger.error(
            "CKAN error response",
            extra={
                "domain": domain,
                "resource": resource_id,
                "status": resp.status_code,
                "body": resp.text[:500],
            },
        )
        raise CKANError(f"CKAN returned {resp.status_code} for {domain}/{resource_id}")

    # A portal can answer 200 with an HTML error page or a truncated
    # body. Wrapping the decode here keeps it a CKANError, so the
    # caller's per-query handler fails one query instead of the task.
    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        logger.error(
            "CKAN returned non-JSON body",
            extra={"domain": domain, "resource": resource_id, "body": resp.text[:200]},
        )
        raise CKANError(
            f"CKAN returned invalid JSON for {domain}/{resource_id}: {resp.text[:200]}"
        ) from exc

    if not isinstance(data, dict):
        raise CKANError(f"Unexpected response type: {type(data).__name__}")

    if not data.get("success"):
        error = data.get("error", {})
        raise CKANError(f"CKAN query error: {error.get('message', error)}")

    result = data.get("result", {})
    records: list[dict[str, Any]] = result.get("records", [])
    # ``total`` is the search's whole count when the portal sends an exact
    # one. A full page is the fallback sign of another.
    total = result.get("total")
    if isinstance(total, int) and not result.get("total_was_estimated"):
        more = int(params["offset"]) + len(records) < total
    else:
        more = len(records) >= page_size
    return Page(records, more)
