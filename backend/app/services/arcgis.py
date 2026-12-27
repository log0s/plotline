"""ArcGIS Feature Service query client.

Generic async helper for querying ArcGIS REST Feature Services, used by
county adapters after Denver migrated from Socrata to ArcGIS Hub.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.services.open_data import get_with_retry

logger = logging.getLogger(__name__)


class ArcGISError(Exception):
    """Raised when an ArcGIS Feature Service query fails."""


async def query_feature_service(
    service_url: str,
    *,
    where: str = "1=1",
    out_fields: str = "*",
    result_record_count: int = 100,
    order_by: str | None = None,
    timeout: float = 30.0,
) -> list[dict[str, Any]]:
    """Query an ArcGIS Feature Service layer and return attribute rows.

    Args:
        service_url: Full URL to the Feature Service layer
            (e.g. "https://services1.arcgis.com/.../FeatureServer/316").
        where: SQL WHERE clause for filtering.
        out_fields: Comma-separated field names or "*".
        result_record_count: Max rows to return.
        order_by: ORDER BY clause (e.g. "DATE_ISSUED DESC").
        timeout: HTTP request timeout in seconds.

    Returns:
        List of attribute dicts (geometry stripped).

    Raises:
        ArcGISError: On HTTP errors or unexpected responses. A transient
            failure is asked again within ``timeout`` (``open_data``); one
            that never clears raises rather than returning zero rows, so the
            property rollup counts it as a failed query.
    """
    params: dict[str, str | int] = {
        "where": where,
        "outFields": out_fields,
        "resultRecordCount": result_record_count,
        "f": "json",
        "returnGeometry": "false",
    }
    if order_by:
        params["orderByFields"] = order_by

    url = f"{service_url}/query"

    logger.info(
        "ArcGIS Feature Service query",
        extra={"url": service_url, "where": where},
    )

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        # Esri acknowledges rate limiting on hosted feature services ("If
        # you receive a 429 response, the request has been rate limited",
        # developers.arcgis.com, query-features guide) with no published
        # number. A 429, a 5xx and a transport failure are asked again by
        # the rule the three county clients share; ``timeout`` is the whole
        # query's budget, sleeping included.
        try:
            resp = await get_with_retry(client, url, params=params, budget_s=timeout)
        except httpx.TimeoutException as exc:
            raise ArcGISError(f"Timeout querying {service_url}") from exc
        except httpx.RequestError as exc:
            raise ArcGISError(f"Request error: {exc}") from exc

        if resp.status_code == 429:
            logger.error(
                "ArcGIS rate limit not cleared; failing the query",
                extra={"url": service_url, "where": where},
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

        logger.info(
            "ArcGIS response",
            extra={"url": service_url, "rows": len(rows)},
        )
        if len(rows) >= result_record_count:
            logger.warning(
                "ArcGIS query hit its row cap — results are truncated",
                extra={"url": service_url, "cap": result_record_count, "where": where},
            )
        return rows
