"""Geocode endpoints — POST /api/v1/geocode, GET /api/v1/geocode/autocomplete."""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.api.rate_limit import RateLimit
from app.config import Settings, get_settings
from app.db import get_db, get_redis
from app.schemas.geocode import (
    AutocompleteSuggestion,
    GeocodeRequest,
    GeocodeResponse,
)
from app.services import geocoder as geocoder_service
from app.services import imagery as imagery_service
from app.services import parcels as parcels_service
from app.services import worker_wake
from app.services.address_normalizer import has_city_state_or_zip
from app.services.admission import REFUSED_DETAIL, AdmissionRefused

logger = logging.getLogger(__name__)
router = APIRouter()

# Continental US bounding box (west, south, east, north)
_US_BBOX = "-125.0,24.0,-66.0,50.0"

_AUTOCOMPLETE_CACHE_TTL = 300  # 5 minutes


_PHOTON_UNAVAILABLE = (
    "Address suggestions are currently unavailable. You can still type the full address."
)

# What reading a decoded Photon body raises when it is not shaped the way
# Photon documents. pydantic's ValidationError is a ValueError.
_PHOTON_SHAPE_ERRORS = (AttributeError, KeyError, TypeError, ValueError)


def _photon_unavailable(reason: str, **extra: object) -> HTTPException:
    """A Photon failure, as a 502 the client can tell from "no matches" (N4)."""
    logger.warning("Photon unavailable", extra={"reason": reason, **extra})
    return HTTPException(status_code=502, detail=_PHOTON_UNAVAILABLE)


def _cached_suggestions(cache_key: str) -> list[AutocompleteSuggestion] | None:
    try:
        cached = get_redis().get(cache_key)
    except (RedisError, OSError) as exc:
        logger.debug("Autocomplete cache read failed: %s", exc)
        return None
    if cached is None:
        return None
    return [AutocompleteSuggestion(**s) for s in json.loads(cached)]


def _store_suggestions(cache_key: str, results: list[AutocompleteSuggestion]) -> None:
    """Cache results, and record the coordinates as served so POST /geocode
    can accept them back (geocoder.remember_served_coordinates)."""
    try:
        get_redis().set(
            cache_key,
            json.dumps([s.model_dump() for s in results]),
            ex=_AUTOCOMPLETE_CACHE_TTL,
        )
        geocoder_service.remember_served_coordinates(
            get_redis(), [(s.lat, s.lon, s.display_name) for s in results]
        )
    except (RedisError, OSError) as exc:
        logger.debug("Autocomplete cache write failed: %s", exc)


async def _photon_features(q: str) -> list[dict[str, Any]]:
    """Photon's features for a query. Every failure is a 502, never an empty list."""
    try:
        async with httpx.AsyncClient(
            timeout=3,
            headers={"User-Agent": "Plotline/1.0 (address-history-app)"},
        ) as client:
            resp = await client.get(
                "https://photon.komoot.io/api",
                params={
                    "q": q,
                    "bbox": _US_BBOX,
                    "limit": 6,
                    "lang": "en",
                },
            )
            resp.raise_for_status()
    except httpx.RequestError as exc:
        raise _photon_unavailable("request failed", error=type(exc).__name__) from exc
    except httpx.HTTPStatusError as exc:
        raise _photon_unavailable("bad status", status=exc.response.status_code) from exc

    try:
        features = resp.json()["features"]
    except _PHOTON_SHAPE_ERRORS as exc:
        raise _photon_unavailable("body is not a feature collection") from exc
    if not isinstance(features, list):
        raise _photon_unavailable("features is not a list")
    return features


def _suggestions(features: list[dict[str, Any]]) -> list[AutocompleteSuggestion]:
    results: list[AutocompleteSuggestion] = []
    seen_names: set[str] = set()
    for feature in features:
        props = feature.get("properties", {})

        # Filter to US results only (bbox is a hint, not a hard filter)
        if props.get("countrycode", "").upper() != "US":
            continue

        coords = feature.get("geometry", {}).get("coordinates", [])
        if len(coords) < 2:
            continue

        # A result with no house number is a street, a town or a desert:
        # a point that is not a property. It is not offered, so its
        # coordinates are never recorded as served and POST /geocode cannot
        # make a parcel of it (AA4).
        housenumber = props.get("housenumber", "")
        street = props.get("street", "")
        if not (housenumber and street):
            continue

        city = props.get("city") or props.get("town") or props.get("village") or ""
        state = props.get("state", "")
        postcode = props.get("postcode", "")

        # Assemble: "123 Main St, Denver, Colorado 80202"
        parts: list[str] = [f"{housenumber} {street}"]
        if city:
            parts.append(city)
        if state:
            state_part = state
            if postcode:
                state_part = f"{state} {postcode}"
            parts.append(state_part)

        display_name = ", ".join(parts)

        # Deduplicate identical display names (Photon often returns
        # multiple OSM nodes for the same address)
        if display_name in seen_names:
            continue
        seen_names.add(display_name)

        results.append(
            AutocompleteSuggestion(
                display_name=display_name,
                lat=coords[1],
                lon=coords[0],
                place_type=props.get("osm_value", props.get("type", "")),
                city=city,
                state=state,
            )
        )

        if len(results) >= 5:
            break
    return results


@router.get(
    "/geocode/autocomplete",
    response_model=list[AutocompleteSuggestion],
    summary="Address autocomplete suggestions",
    description=(
        "Returns address suggestions for typeahead search, powered by "
        "Photon (OSM). Results are bounded to the continental US. An empty "
        "list means Photon had no match; a Photon failure is a 502."
    ),
    responses={
        429: {"description": "Rate limit exceeded"},
        502: {"description": "Photon is unavailable or returned an unusable body"},
    },
    dependencies=[Depends(RateLimit(times=60, seconds=60))],
)
async def autocomplete(
    q: str = Query(..., min_length=3, max_length=200, description="Partial address query"),
    settings: Settings = Depends(get_settings),
) -> list[AutocompleteSuggestion]:
    """Proxy Photon geocoder for US address autocomplete."""
    # Someone is typing an address, so the worker gets its boot time now
    # instead of after the search is sent (SL-9). Not awaited.
    worker_wake.wake_worker("autocomplete", min_interval_s=worker_wake.EARLY_WAKE_WINDOW_S)

    # "house" was added with AA4: a list cached before it can hold a street
    # or a town, and must not be served after it.
    cache_key = f"autocomplete:house:{q.lower().strip()}"

    # The Redis client is synchronous, so both calls leave the event loop (M5).
    cached = await run_in_threadpool(_cached_suggestions, cache_key)
    if cached is not None:
        return cached

    features = await _photon_features(q)
    try:
        results = _suggestions(features)
    except _PHOTON_SHAPE_ERRORS as exc:
        raise _photon_unavailable("feature has an unexpected shape") from exc

    # A failure never reaches this line, so it is never cached as "no matches".
    await run_in_threadpool(_store_suggestions, cache_key, results)
    return results


_NO_PLACE = (
    "This address needs a city and state, or a ZIP code, before it can be placed. "
    "For example: 1437 Bannock St, Denver, CO 80202."
)


def _served_name_for(lat: float, lon: float) -> str | None:
    """Display name autocomplete served with this pair; None if it never did
    or Redis cannot say (closed: unverifiable coordinates are not used)."""
    try:
        return geocoder_service.served_display_name(get_redis(), lat, lon)
    except (RedisError, OSError) as exc:
        logger.warning("Served-coordinate check failed closed", extra={"error": str(exc)})
        return None


@router.post(
    "/geocode",
    response_model=GeocodeResponse,
    status_code=200,
    summary="Geocode a US address",
    description=(
        "Submits an address to the US Census Geocoder, deduplicates against "
        "existing parcels of the same address within 50 m, and returns the parcel record."
    ),
    responses={
        422: {
            "description": "Address could not be geocoded, names no city, state or ZIP, "
            "or validation failed"
        },
        429: {"description": "Rate limit exceeded"},
        502: {"description": "Upstream Census Geocoder API is unavailable"},
        503: {"description": "New searches paused (kill switch or queue at capacity)"},
    },
    # Fails closed: this route creates parcels and dispatches worker runs,
    # the costs the limiter exists to bound.
    dependencies=[Depends(RateLimit(times=10, seconds=60, fail_closed=True))],
)
async def geocode_address(
    body: GeocodeRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> GeocodeResponse:
    """Geocode an address and persist the result."""
    logger.info("Geocode request received", extra={"address": body.address})

    # A street with no city, state or ZIP is not sent to the Census as it
    # stands: the Census answers with the same street in some other place,
    # and that place was stored (SP-3). A suggestion this backend served
    # names the place, so its address is asked for in the typed text's stead.
    census_address = body.address
    if not has_city_state_or_zip(body.address):
        served_name = None
        if body.lat is not None and body.lon is not None:
            served_name = await run_in_threadpool(_served_name_for, body.lat, body.lon)
        if served_name is None:
            logger.warning(
                "Refusing an address with no city, state or ZIP",
                extra={"address": body.address},
            )
            raise HTTPException(status_code=422, detail=_NO_PLACE)
        census_address = served_name

    # Wake the worker now, not at the dispatch: in production the dispatch
    # came 1.4 s and 2.2 s after this point (2027-01-01), and the worker's
    # boot is what a new address waits on (SL-9). A search of a known address
    # wakes it for nothing, which the window shared with autocomplete bounds.
    worker_wake.wake_worker("search", min_interval_s=worker_wake.EARLY_WAKE_WINDOW_S)

    # 1. Geocode — always try forward geocoding first for accurate
    #    house-level coordinates.  When the frontend supplies coords from
    #    autocomplete (Photon), those are often street-level only, so we
    #    use them as a fallback via reverse geocoding — but only coordinates
    #    this backend served from autocomplete. Anything else would let a
    #    caller create a parcel, and run the full pipeline, anywhere on
    #    Earth under any text (security audit SEC-2, SEC-5).
    try:
        if body.lat is not None and body.lon is not None:
            try:
                geocode_result = await geocoder_service.geocode_address(
                    address=census_address,
                    settings=settings,
                )
            except (
                geocoder_service.AddressNotFoundError,
                geocoder_service.GeocoderUnavailableError,
            ) as exc:
                served_name = await run_in_threadpool(_served_name_for, body.lat, body.lon)
                if served_name is None:
                    logger.warning(
                        "Refusing coordinates this backend did not serve",
                        extra={"address": body.address, "lat": body.lat, "lon": body.lon},
                    )
                    # The forward call's own answer stands. Turning it into
                    # "not found" told a visitor to check the spelling while
                    # the geocoder was down, and the landing page's example
                    # chips always arrive here (NV-23).
                    raise
                logger.info(
                    "Forward geocode failed, falling back to reverse",
                    extra={"address": body.address, "reason": str(exc)},
                )
                geocode_result = await geocoder_service.reverse_geocode(
                    latitude=body.lat,
                    longitude=body.lon,
                    address=served_name,
                    settings=settings,
                )
        else:
            geocode_result = await geocoder_service.geocode_address(
                address=census_address,
                settings=settings,
            )
    except geocoder_service.GeocoderUnavailableError as exc:
        logger.error("Census Geocoder unreachable", extra={"error": str(exc)})
        raise HTTPException(
            status_code=502,
            detail="The Census Geocoder API is currently unavailable. Please try again later.",
        ) from exc
    except geocoder_service.AddressNotFoundError as exc:
        logger.warning("Address not geocodable", extra={"address": body.address})
        raise HTTPException(
            status_code=422,
            detail="Could not match this address. Please check the spelling and include city and state.",
        ) from exc

    # Steps 2 and 3 are synchronous DB work — run them in the threadpool so
    # they don't block the event loop of this async handler.

    # 2. Deduplicate / upsert parcel
    try:
        parcel, is_new = await run_in_threadpool(
            parcels_service.get_or_create_parcel,
            db=db,
            address=body.address,
            geocode_result=geocode_result,
            settings=settings,
        )
    except AdmissionRefused as exc:
        raise HTTPException(
            status_code=503, detail=REFUSED_DETAIL, headers={"Retry-After": "120"}
        ) from exc

    logger.info(
        "Geocode complete",
        extra={
            "parcel_id": str(parcel.id),
            "is_new": is_new,
            "lat": parcel.latitude,
            "lng": parcel.longitude,
        },
    )

    # 3. Kick off imagery timeline fetch (idempotent — reuses an in-flight
    #    or complete request when one exists). DB errors here are non-fatal:
    #    the geocode result is still returned, just without a timeline id.
    def _ensure_timeline_request() -> tuple[uuid.UUID | None, uuid.UUID | None]:
        try:
            timeline_req, is_new_request = imagery_service.get_or_create_timeline_request(
                db, parcel.id
            )

            if is_new_request:
                imagery_service.dispatch_timeline_task(db, timeline_req)
                return timeline_req.id, None

            timeline_req = imagery_service.start_backfill_if_due(db, parcel, timeline_req)
            running = imagery_service.run_in_flight_above(db, parcel.id, timeline_req)
            return timeline_req.id, running.id if running else None
        except AdmissionRefused as exc:
            # The parcel was admitted a moment ago; the queue filled in
            # between. The page still renders from the parcel row and the
            # explore page's own trigger retries the dispatch.
            logger.warning(
                "Timeline dispatch refused after parcel creation",
                extra={"parcel_id": str(parcel.id), "reason": exc.reason},
            )
            return None, None
        except SQLAlchemyError as exc:
            logger.error(
                "Failed to create timeline request",
                extra={"parcel_id": str(parcel.id), "error": str(exc)},
            )
            return None, None

    timeline_request_id, refresh_request_id = await run_in_threadpool(_ensure_timeline_request)

    return GeocodeResponse(
        parcel_id=parcel.id,
        address=parcel.address,
        normalized_address=parcel.normalized_address,
        latitude=parcel.latitude,
        longitude=parcel.longitude,
        census_tract=parcel.census_tract_id,
        is_new=is_new,
        timeline_request_id=timeline_request_id,
        refresh_request_id=refresh_request_id,
    )
