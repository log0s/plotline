"""Socrata SODA API client.

Provides a generic async function for querying any Socrata open data portal.
Used by county adapters to fetch property sales, permits, and other records.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.services.open_data import get_with_retry

logger = logging.getLogger(__name__)


class SocrataError(Exception):
    """Raised when a Socrata API request fails."""


async def query_socrata(
    domain: str,
    resource_id: str,
    *,
    where: str | None = None,
    order: str | None = None,
    limit: int = 100,
    app_token: str | None = None,
    timeout: float = 30.0,
) -> list[dict[str, Any]]:
    """Query a Socrata dataset via the SODA API.

    Args:
        domain: Socrata portal hostname (e.g. "data.denvergov.org").
        resource_id: The 4x4 dataset identifier (e.g. "hmrh-5s3x").
        where: SoQL WHERE clause (optional).
        order: SoQL ORDER clause (optional).
        limit: Maximum rows to return (default 100).
        app_token: Optional Socrata app token for higher rate limits.
        timeout: HTTP request timeout in seconds.

    Returns:
        List of row dicts from the Socrata response.

    Raises:
        SocrataError: On HTTP errors or unexpected responses. A transient
            failure is asked again within ``timeout`` first (``open_data``);
            any other 4xx is the portal's answer and raises at once.
    """
    url = f"https://{domain}/resource/{resource_id}.json"
    params: dict[str, str | int] = {"$limit": limit}
    if where:
        params["$where"] = where
    if order:
        params["$order"] = order

    headers: dict[str, str] = {}
    if app_token:
        headers["X-App-Token"] = app_token

    logger.info(
        "Socrata query",
        extra={"domain": domain, "resource": resource_id, "where": where},
    )

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        try:
            resp = await get_with_retry(
                client, url, params=params, headers=headers, budget_s=timeout
            )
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

        logger.info(
            "Socrata response",
            extra={"domain": domain, "resource": resource_id, "rows": len(data)},
        )
        if len(data) >= limit:
            logger.warning(
                "Socrata query hit its row cap — results are truncated",
                extra={"domain": domain, "resource": resource_id, "cap": limit, "where": where},
            )
        return data
