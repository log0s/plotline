"""ArcGIS Feature Service query client.

Generic async helper for querying ArcGIS REST Feature Services, used by
county adapters after Denver migrated from Socrata to ArcGIS Hub.
"""

from __future__ import annotations

import json
import logging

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


class ArcGISError(Exception):
    """Raised when an ArcGIS Feature Service query fails."""


async def query_feature_service(
    service_url: str,
    *,
    where: str = "1=1",
    out_fields: str = "*",
    order_by: str | None = None,
    object_id_field: str = "OBJECTID",
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES,
    timeout: float = 30.0,
) -> PagedRows:
    """Query an ArcGIS Feature Service layer and return every matching row.

    Args:
        service_url: Full URL to the Feature Service layer
            (e.g. "https://services1.arcgis.com/.../FeatureServer/316").
        where: SQL WHERE clause for filtering.
        out_fields: Comma-separated field names or "*".
        order_by: ORDER BY clause (e.g. "DATE_ISSUED DESC"). The object id
            is always appended: a date is shared by many rows, and paging
            needs an order in which no two rows tie.
        object_id_field: The layer's object id field. Every layer the
            adapters read names it OBJECTID, in one case or another, and
            the services match it without regard to case (read 2026-12-27).
        page_size: Rows asked for per page. Every layer read allows 2,000.
        max_pages: Pages read before the answer is returned as cut.
        timeout: HTTP timeout and retry budget, in seconds, per page.

    Returns:
        The attribute rows (geometry stripped), and whether they were cut
        at the page bound.

    Raises:
        ArcGISError: On HTTP errors or unexpected responses. A transient
            failure is asked again within ``timeout`` (``open_data``); one
            that never clears raises rather than returning zero rows, so the
            property rollup counts it as a failed query.
    """
    params: dict[str, str | int] = {
        "where": where,
        "outFields": out_fields,
        "resultRecordCount": page_size,
        "orderByFields": f"{order_by}, {object_id_field}" if order_by else object_id_field,
        "f": "json",
        "returnGeometry": "false",
    }

    logger.info(
        "ArcGIS Feature Service query",
        extra={"url": service_url, "where": where},
    )

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:

        async def fetch_page(offset: int) -> Page:
            return await _get_page(
                client, service_url, {**params, "resultOffset": offset}, page_size, timeout
            )

        answer = await read_all_pages(fetch_page, max_pages=max_pages, what=service_url)

    logger.info(
        "ArcGIS response",
        extra={"url": service_url, "rows": len(answer.rows), "truncated": answer.truncated},
    )
    return answer


async def _get_page(
    client: httpx.AsyncClient,
    service_url: str,
    params: dict[str, str | int],
    page_size: int,
    timeout: float,
) -> Page:
    # Esri acknowledges rate limiting on hosted feature services ("If you
    # receive a 429 response, the request has been rate limited",
    # developers.arcgis.com, query-features guide) with no published number.
    # A 429, a 5xx and a transport failure are asked again by the rule the
    # three county clients share; ``timeout`` is the whole page's budget,
    # sleeping included.
    try:
        resp = await get_with_retry(client, f"{service_url}/query", params=params, budget_s=timeout)
    except httpx.TimeoutException as exc:
        raise ArcGISError(f"Timeout querying {service_url}") from exc
    except httpx.RequestError as exc:
        raise ArcGISError(f"Request error: {exc}") from exc

    if resp.status_code == 429:
        logger.error(
            "ArcGIS rate limit not cleared; failing the query",
            extra={"url": service_url, "where": params.get("where")},
        )
        raise ArcGISError(f"ArcGIS returned 429 (rate limited) for {service_url}")

    if resp.status_code != 200:
        logger.error(
            "ArcGIS error response",
            extra={"url": service_url, "status": resp.status_code, "body": resp.text[:500]},
        )
        raise ArcGISError(f"ArcGIS returned {resp.status_code} for {service_url}")

    # A portal can answer 200 with an HTML error page or a truncated
    # body. Wrapping the decode here keeps it an ArcGISError, so the
    # caller's per-query handler fails one query instead of the task.
    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        logger.error(
            "ArcGIS returned non-JSON body",
            extra={"url": service_url, "body": resp.text[:200]},
        )
        raise ArcGISError(
            f"ArcGIS returned invalid JSON for {service_url}: {resp.text[:200]}"
        ) from exc

    if not isinstance(data, dict):
        raise ArcGISError(f"Unexpected response type: {type(data).__name__}")

    if "error" in data:
        err = data["error"]
        raise ArcGISError(f"ArcGIS query error: {err.get('message', err)}")

    features = data.get("features", [])
    rows = [f["attributes"] for f in features if "attributes" in f]
    # ``exceededTransferLimit`` is the layer saying rows are left, and it is
    # set on a page the layer itself shortened. A full page without the flag
    # is asked about too: one more request, in place of trusting a missing
    # key to mean "that was all".
    more = data.get("exceededTransferLimit") is True or len(features) >= page_size
    return Page(rows, more)
