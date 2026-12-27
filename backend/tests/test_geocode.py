"""Tests for POST /api/v1/geocode and the geocoder service."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from app.services.geocoder import (
    AddressNotFoundError,
    GeocodeResult,
    GeocoderUnavailableError,
)

# ── Fixtures ──────────────────────────────────────────────────────────────────

SAMPLE_GEOCODE_RESULT = GeocodeResult(
    normalized_address="1600 PENNSYLVANIA AVE NW, WASHINGTON, DC, 20500",
    latitude=38.8977,
    longitude=-77.0365,
    census_tract_id="11001006202",
    county="District of Columbia",
    state_fips="11",
)

SAMPLE_PARCEL_ID = uuid.uuid4()


def make_mock_parcel(is_new: bool = True) -> tuple[MagicMock, bool]:
    """Build a mock Parcel ORM object."""
    parcel = MagicMock()
    parcel.id = SAMPLE_PARCEL_ID
    parcel.address = "1600 Pennsylvania Ave NW, Washington DC"
    parcel.normalized_address = SAMPLE_GEOCODE_RESULT.normalized_address
    parcel.latitude = SAMPLE_GEOCODE_RESULT.latitude
    parcel.longitude = SAMPLE_GEOCODE_RESULT.longitude
    parcel.census_tract_id = SAMPLE_GEOCODE_RESULT.census_tract_id
    return parcel, is_new


# ── Endpoint tests ────────────────────────────────────────────────────────────


def _mock_timeline_request() -> MagicMock:
    """Build a mock TimelineRequest with a stable ID."""
    req = MagicMock()
    req.id = uuid.uuid4()
    req.status = "queued"
    return req


def test_geocode_success(client: TestClient) -> None:
    """A valid address returns 200 with parcel data including timeline_request_id."""
    mock_parcel, _ = make_mock_parcel(is_new=True)
    mock_req = _mock_timeline_request()

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, True),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(mock_req, True),
        ),
        patch("app.tasks.timeline.fetch_imagery_timeline") as mock_task,
    ):
        mock_task.delay = MagicMock()
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["parcel_id"] == str(SAMPLE_PARCEL_ID)
    assert body["latitude"] == pytest.approx(38.8977, rel=1e-3)
    assert body["longitude"] == pytest.approx(-77.0365, rel=1e-3)
    assert body["census_tract"] == "11001006202"
    assert body["is_new"] is True
    assert body["timeline_request_id"] == str(mock_req.id)


def test_geocode_dedup_returns_existing(client: TestClient) -> None:
    """When a nearby parcel exists, is_new is False."""
    mock_parcel, _ = make_mock_parcel(is_new=False)
    mock_req = _mock_timeline_request()
    mock_req.status = "complete"

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, False),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(mock_req, False),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.maybe_refetch_for_backfill",
            return_value=None,
        ),
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["is_new"] is False
    assert body["timeline_request_id"] == str(mock_req.id)


def test_geocode_answers_with_the_full_run_when_a_scoped_backfill_starts(
    client: TestClient,
) -> None:
    """NV-08: searching a healthy address must not hand the page a small
    backfill's id. If that backfill failed, the page said "Timeline failed".

    Delete-the-fix: return the request ``maybe_refetch_for_backfill`` produced
    and the id assertion fails.
    """
    mock_parcel, _ = make_mock_parcel(is_new=False)
    full_run = _mock_timeline_request()
    full_run.status = "complete"
    backfill = _mock_timeline_request()
    backfill.sources = ["landsat"]

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, False),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(full_run, False),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.maybe_refetch_for_backfill",
            return_value=backfill,
        ),
        patch(
            "app.api.v1.geocode.imagery_service.dispatch_timeline_task",
            return_value=True,
        ) as dispatch,
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    assert response.status_code == 200
    assert response.json()["timeline_request_id"] == str(full_run.id)
    assert dispatch.call_args.args[1] is backfill


def test_geocode_names_the_run_in_flight_above_the_finished_one(
    client: TestClient,
) -> None:
    """RT-1: the search that starts a backfill is told its id, so the page
    can show what it adds without a reload.

    Delete-the-fix: drop ``refresh_request_id`` from the geocode answer and
    the field is null.
    """
    mock_parcel, _ = make_mock_parcel(is_new=False)
    full_run = _mock_timeline_request()
    full_run.status = "complete"
    backfill = _mock_timeline_request()

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, False),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(full_run, False),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.start_backfill_if_due",
            return_value=full_run,
        ),
        patch(
            "app.api.v1.geocode.imagery_service.run_in_flight_above",
            return_value=backfill,
        ) as above,
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["timeline_request_id"] == str(full_run.id)
    assert body["refresh_request_id"] == str(backfill.id)
    assert above.call_args.args[1:] == (mock_parcel.id, full_run)


def test_a_new_run_has_no_second_run(client: TestClient) -> None:
    """A first search follows the run it started, and only that run."""
    mock_parcel, _ = make_mock_parcel(is_new=True)
    new_run = _mock_timeline_request()

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, True),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(new_run, True),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.dispatch_timeline_task",
            return_value=True,
        ),
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["timeline_request_id"] == str(new_run.id)
    assert body["refresh_request_id"] is None


def test_geocode_address_not_found_returns_422(client: TestClient) -> None:
    """An address that can't be geocoded returns 422."""
    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            side_effect=AddressNotFoundError("No match found"),
        ),
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "999 Fake Street, Nowhere, ZZ 00000"},
        )

    assert response.status_code == 422
    assert "could not match" in response.json()["detail"].lower()


def test_geocode_upstream_unavailable_returns_502(client: TestClient) -> None:
    """A Census Geocoder network error returns 502."""
    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            side_effect=GeocoderUnavailableError("Connection refused"),
        ),
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    assert response.status_code == 502
    assert "unavailable" in response.json()["detail"].lower()


def test_geocode_empty_address_returns_422(client: TestClient) -> None:
    """An empty address fails Pydantic validation with 422."""
    response = client.post("/api/v1/geocode", json={"address": ""})
    assert response.status_code == 422


def test_geocode_missing_address_field_returns_422(client: TestClient) -> None:
    """Missing address field fails with 422."""
    response = client.post("/api/v1/geocode", json={})
    assert response.status_code == 422


def test_geocode_with_coords_tries_forward_first(client: TestClient) -> None:
    """When coords are provided, forward geocoding is tried first."""
    mock_parcel, _ = make_mock_parcel(is_new=True)
    mock_req = _mock_timeline_request()

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ) as mock_forward,
        patch(
            "app.api.v1.geocode.geocoder_service.reverse_geocode",
            new_callable=AsyncMock,
        ) as mock_reverse,
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, True),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(mock_req, True),
        ),
        patch("app.tasks.timeline.fetch_imagery_timeline") as mock_task,
    ):
        mock_task.delay = MagicMock()
        response = client.post(
            "/api/v1/geocode",
            json={"address": "7809 S Lemay Ave, Fort Collins, CO", "lat": 40.55, "lon": -105.06},
        )

    assert response.status_code == 200
    mock_forward.assert_called_once()
    mock_reverse.assert_not_called()


def test_geocode_with_coords_falls_back_to_reverse(client: TestClient) -> None:
    """When forward geocoding fails with coords *this backend served*, falls
    back to reverse — and the served display name, not the caller's text,
    becomes the stored address (security audit SEC-5)."""
    mock_parcel, _ = make_mock_parcel(is_new=True)
    mock_req = _mock_timeline_request()

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            side_effect=AddressNotFoundError("No match"),
        ),
        patch(
            "app.api.v1.geocode._served_name_for",
            return_value="7809 South Lemay Avenue, Fort Collins, Colorado 80525",
        ),
        patch(
            "app.api.v1.geocode.geocoder_service.reverse_geocode",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ) as mock_reverse,
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, True),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(mock_req, True),
        ),
        patch("app.tasks.timeline.fetch_imagery_timeline") as mock_task,
    ):
        mock_task.delay = MagicMock()
        response = client.post(
            "/api/v1/geocode",
            json={
                "address": "7809 South Lemay Avenue, Fort Collins, Colorado",
                "lat": 40.55,
                "lon": -105.06,
            },
        )

    assert response.status_code == 200
    mock_reverse.assert_called_once()
    assert (
        mock_reverse.call_args.kwargs["address"]
        == "7809 South Lemay Avenue, Fort Collins, Colorado 80525"
    )


def test_geocode_refuses_coordinates_the_backend_did_not_serve(client: TestClient) -> None:
    """Arbitrary lat/lon with an unmatchable string used to create a parcel
    anywhere on Earth and run the full pipeline (security audit SEC-2)."""
    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            side_effect=AddressNotFoundError("No match"),
        ),
        patch("app.api.v1.geocode._served_name_for", return_value=None),
        patch("app.api.v1.geocode.geocoder_service.reverse_geocode", new_callable=AsyncMock) as rev,
        patch("app.api.v1.geocode.parcels_service.get_or_create_parcel") as create,
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "zzzz not an address, Nowhere, CO", "lat": -33.86, "lon": 151.21},
        )

    assert response.status_code == 422
    rev.assert_not_called()
    create.assert_not_called()


def test_geocode_outage_with_unserved_coordinates_is_an_outage(client: TestClient) -> None:
    """The example chips send coordinates autocomplete never served. With the
    geocoder down they were told to check the spelling (NV-23)."""
    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            side_effect=GeocoderUnavailableError("Census Geocoder returned HTTP 503"),
        ),
        patch("app.api.v1.geocode._served_name_for", return_value=None),
        patch("app.api.v1.geocode.geocoder_service.reverse_geocode", new_callable=AsyncMock) as rev,
        patch("app.api.v1.geocode.parcels_service.get_or_create_parcel") as create,
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1437 Bannock St, Denver, CO 80202", "lat": 39.7392, "lon": -104.9876},
        )

    assert response.status_code == 502
    assert "unavailable" in response.json()["detail"]
    assert "spelling" not in response.json()["detail"]
    rev.assert_not_called()
    create.assert_not_called()


def test_geocode_refuses_coordinates_when_redis_is_down(client: TestClient) -> None:
    """The served-coordinate check fails closed; the forward path is untouched."""
    from redis.exceptions import RedisError

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            side_effect=AddressNotFoundError("No match"),
        ),
        patch("app.api.v1.geocode.get_redis", side_effect=RedisError("down")),
        patch("app.api.v1.geocode.geocoder_service.reverse_geocode", new_callable=AsyncMock) as rev,
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "zzzz not an address, Nowhere, CO", "lat": 40.55, "lon": -105.06},
        )

    assert response.status_code == 422
    rev.assert_not_called()


def test_a_typed_address_with_no_place_is_not_sent_to_the_census(client: TestClient) -> None:
    """``4321 12th Pl ne`` went to the Census as typed and was stored in
    Omaha (SP-3). The refusal says what is missing."""
    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ) as forward,
        patch("app.api.v1.geocode.parcels_service.get_or_create_parcel") as create,
    ):
        response = client.post("/api/v1/geocode", json={"address": "4321 12th Pl ne"})

    assert response.status_code == 422
    assert "needs a city and state, or a ZIP code" in response.json()["detail"]
    forward.assert_not_called()
    create.assert_not_called()


def test_a_picked_suggestion_is_asked_for_by_its_own_address(client: TestClient) -> None:
    """The explore page still sends the typed text with a picked suggestion's
    coordinates (SP-1). The pick is not refused: the Census is asked for the
    address this backend served with those coordinates."""
    mock_parcel, _ = make_mock_parcel(is_new=True)
    served = "4321 12th Place Northeast, Washington, District of Columbia 20017"

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ) as forward,
        patch("app.api.v1.geocode._served_name_for", return_value=served),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, True),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(_mock_timeline_request(), False),
        ),
        patch("app.api.v1.geocode.imagery_service.maybe_refetch_for_backfill", return_value=None),
    ):
        response = client.post(
            "/api/v1/geocode", json={"address": "4321 12", "lat": 38.94, "lon": -76.99}
        )

    assert response.status_code == 200
    assert forward.call_args.kwargs["address"] == served


def test_a_typed_address_with_no_place_and_unserved_coordinates_is_refused(
    client: TestClient,
) -> None:
    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address", new_callable=AsyncMock
        ) as forward,
        patch("app.api.v1.geocode._served_name_for", return_value=None),
    ):
        response = client.post(
            "/api/v1/geocode", json={"address": "4321 12", "lat": 38.94, "lon": -76.99}
        )

    assert response.status_code == 422
    assert "needs a city and state, or a ZIP code" in response.json()["detail"]
    forward.assert_not_called()


def test_served_coordinates_round_trip() -> None:
    """What autocomplete records is exactly what POST /geocode looks up."""
    from app.services.geocoder import remember_served_coordinates, served_display_name

    store: dict[str, str] = {}
    pipe = MagicMock()
    pipe.set = MagicMock(side_effect=lambda k, v, ex: store.__setitem__(k, v))
    redis = MagicMock()
    redis.pipeline = MagicMock(return_value=pipe)
    redis.get = MagicMock(side_effect=lambda k: store.get(k))

    remember_served_coordinates(redis, [(40.55, -105.06, "7809 South Lemay Avenue, Fort Collins")])

    assert served_display_name(redis, 40.55, -105.06) == "7809 South Lemay Avenue, Fort Collins"
    assert served_display_name(redis, 40.56, -105.06) is None
    assert pipe.set.call_args.kwargs["ex"] == 6 * 3600


# ── GET /geocode/autocomplete ────────────────────────────────────────────────


def _photon_feature(lon: float, lat: float, **properties: str) -> dict[str, Any]:
    return {
        "geometry": {"coordinates": [lon, lat]},
        "properties": {"countrycode": "US", **properties},
    }


def _photon(handler: Callable[[httpx.Request], httpx.Response]) -> Any:
    """Answer the route's Photon request with ``handler``, through real httpx."""
    real_client = httpx.AsyncClient

    def client(**kwargs: Any) -> httpx.AsyncClient:
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    return patch("app.api.v1.geocode.httpx.AsyncClient", client)


def _empty_redis() -> MagicMock:
    redis = MagicMock()
    redis.get.return_value = None
    return redis


_PHOTON_MIXED = {
    "features": [
        _photon_feature(
            -105.0764,
            40.4759,
            housenumber="7809",
            street="South Lemay Avenue",
            city="Fort Collins",
            state="Colorado",
            postcode="80525",
            osm_value="house",
        ),
        _photon_feature(
            -105.0571,
            40.5411,
            name="South Lemay Avenue",
            street="South Lemay Avenue",
            city="Fort Collins",
            state="Colorado",
            postcode="80525",
            osm_value="secondary",
        ),
        _photon_feature(
            -122.0322,
            37.3230,
            name="Cupertino",
            state="California",
            postcode="95014",
            osm_value="city",
        ),
        _photon_feature(
            -116.8656,
            36.4622,
            name="Death Valley",
            housenumber="1",
            state="California",
            osm_value="locality",
        ),
    ]
}


def test_autocomplete_offers_only_results_with_a_house_number(client: TestClient) -> None:
    """A street, a town and a place are points that are not properties (AA4)."""
    redis = _empty_redis()
    with (
        _photon(lambda request: httpx.Response(200, json=_PHOTON_MIXED)),
        patch("app.api.v1.geocode.get_redis", return_value=redis),
        patch("app.api.v1.geocode.geocoder_service.remember_served_coordinates"),
    ):
        response = client.get("/api/v1/geocode/autocomplete", params={"q": "south lemay"})

    assert response.status_code == 200
    assert [s["display_name"] for s in response.json()] == [
        "7809 South Lemay Avenue, Fort Collins, Colorado 80525"
    ]
    # Not the key a list cached before the rule sits under.
    redis.get.assert_called_once_with("autocomplete:house:south lemay")


def test_autocomplete_records_only_house_coordinates_as_served(client: TestClient) -> None:
    """What is recorded is what POST /geocode will accept back, so a bare
    street's point must never be in it (AA4)."""
    with (
        _photon(lambda request: httpx.Response(200, json=_PHOTON_MIXED)),
        patch("app.api.v1.geocode.get_redis", return_value=_empty_redis()),
        patch("app.api.v1.geocode.geocoder_service.remember_served_coordinates") as remember,
    ):
        client.get("/api/v1/geocode/autocomplete", params={"q": "south lemay"})

    remember.assert_called_once()
    assert remember.call_args.args[1] == [
        (40.4759, -105.0764, "7809 South Lemay Avenue, Fort Collins, Colorado 80525")
    ]


def test_served_coordinates_from_before_the_house_rule_are_not_read() -> None:
    """A pair recorded when streets and towns were recorded too must not be
    accepted after the deploy: the key those were written under is gone."""
    from app.services.geocoder import served_display_name

    redis = MagicMock()
    redis.get.return_value = None

    served_display_name(redis, 40.55, -105.06)

    key = redis.get.call_args.args[0]
    assert key == "served-house:40.55000,-105.06000"
    assert not key.startswith("served-coords:")


def _raise_connect_error(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("connection refused", request=request)


@pytest.mark.parametrize(
    "handler",
    [
        pytest.param(_raise_connect_error, id="network error"),
        pytest.param(lambda request: httpx.Response(503), id="bad status"),
        pytest.param(lambda request: httpx.Response(429), id="throttled by Photon"),
        pytest.param(
            lambda request: httpx.Response(200, text="<html>maintenance</html>"),
            id="200 with a non-JSON body",
        ),
        pytest.param(lambda request: httpx.Response(200, json=[]), id="JSON that is not an object"),
        pytest.param(
            lambda request: httpx.Response(200, json={"message": "error"}), id="no features"
        ),
        pytest.param(
            lambda request: httpx.Response(200, json={"features": [{"properties": None}]}),
            id="a feature with no properties",
        ),
    ],
)
def test_autocomplete_photon_failure_is_a_502_not_an_empty_list(
    client: TestClient, handler: Callable[[httpx.Request], httpx.Response]
) -> None:
    """An outage and "no address matches" were the same empty list (N4), and a
    non-JSON 200 was a raw 500 (NEW-1). A failure is also never cached."""
    redis = _empty_redis()
    with _photon(handler), patch("app.api.v1.geocode.get_redis", return_value=redis):
        response = client.get("/api/v1/geocode/autocomplete", params={"q": "1437 bannock"})

    assert response.status_code == 502
    assert "unavailable" in response.json()["detail"]
    redis.set.assert_not_called()


def test_autocomplete_no_match_is_still_an_empty_list(client: TestClient) -> None:
    """The other state: Photon answered, and nothing matched."""
    redis = _empty_redis()
    with (
        _photon(lambda request: httpx.Response(200, json={"features": []})),
        patch("app.api.v1.geocode.get_redis", return_value=redis),
    ):
        response = client.get("/api/v1/geocode/autocomplete", params={"q": "zzzz qqqq"})

    assert response.status_code == 200
    assert response.json() == []
    redis.set.assert_called_once()


def test_autocomplete_keeps_redis_off_the_event_loop(client: TestClient) -> None:
    """The Redis client is synchronous. On the loop, a slow Redis stalled every
    other request this process was serving (M5)."""
    import threading

    threads: dict[str, int] = {}

    def photon(request: httpx.Request) -> httpx.Response:
        threads["loop"] = threading.get_ident()
        return httpx.Response(200, json=_PHOTON_MIXED)

    redis = MagicMock()
    redis.get.side_effect = lambda key: threads.__setitem__("read", threading.get_ident())
    redis.set.side_effect = lambda *a, **kw: threads.__setitem__("write", threading.get_ident())

    with _photon(photon), patch("app.api.v1.geocode.get_redis", return_value=redis):
        response = client.get("/api/v1/geocode/autocomplete", params={"q": "south lemay"})

    assert response.status_code == 200
    assert threads["read"] != threads["loop"]
    assert threads["write"] != threads["loop"]


def test_geocode_503s_when_admission_is_refused(client: TestClient) -> None:
    from app.services.admission import AdmissionRefused

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            side_effect=AdmissionRefused("kill_switch"),
        ),
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    assert response.status_code == 503
    assert response.headers["retry-after"] == "120"
    assert "Existing timelines are still available" in response.json()["detail"]


# ── Service unit tests ────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_geocoder_service_parses_census_response() -> None:
    """geocode_address() correctly parses a real Census API response structure."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    mock_response = {
        "result": {
            "addressMatches": [
                {
                    "matchedAddress": "1600 PENNSYLVANIA AVE NW, WASHINGTON, DC, 20500",
                    "coordinates": {"x": -77.0365, "y": 38.8977},
                    "geographies": {},
                }
            ]
        }
    }

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        result = await geocode_address("1600 Pennsylvania Ave NW", settings)

    assert result.latitude == pytest.approx(38.8977, rel=1e-4)
    assert result.longitude == pytest.approx(-77.0365, rel=1e-4)
    assert "PENNSYLVANIA" in result.normalized_address


@pytest.mark.asyncio
async def test_geocoder_service_raises_on_empty_matches() -> None:
    """geocode_address() raises AddressNotFoundError when API returns no matches."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    mock_response = {"result": {"addressMatches": []}}

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        with pytest.raises(AddressNotFoundError):
            await geocode_address("999 Fake St, Nowhere", settings)


@pytest.mark.asyncio
async def test_geocoder_service_raises_on_timeout() -> None:
    """geocode_address() raises GeocoderUnavailableError on timeout."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            side_effect=httpx.TimeoutException("timed out")
        )
        with pytest.raises(GeocoderUnavailableError, match="timed out"):
            await geocode_address("1600 Pennsylvania Ave NW", settings)


@pytest.mark.asyncio
async def test_geocoder_service_parses_census_tract() -> None:
    """geocode_address() extracts census tract FIPS from geographies."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    mock_response = {
        "result": {
            "addressMatches": [
                {
                    "matchedAddress": "123 MAIN ST, DENVER, CO, 80202",
                    "coordinates": {"x": -104.9903, "y": 39.7392},
                    "geographies": {
                        "Census Tracts": [{"STATE": "08", "COUNTY": "031", "TRACT": "006202"}],
                        "Counties": [{"BASENAME": "Denver"}],
                    },
                }
            ]
        }
    }

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        result = await geocode_address("123 Main St, Denver CO", settings)

    assert result.census_tract_id == "08031006202"
    assert result.county == "Denver"
    assert result.state_fips == "08"


@pytest.mark.asyncio
async def test_geocoder_county_is_none_without_counties_layer() -> None:
    """A missing Counties layer yields None, never the tract's name.

    The old fallback stored "Census Tract 62.02" as the county — truthy,
    so the only-if-empty backfill never healed it, and adapter lookup
    failed for that parcel forever.
    """
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    mock_response = {
        "result": {
            "addressMatches": [
                {
                    "matchedAddress": "123 MAIN ST, DENVER, CO, 80202",
                    "coordinates": {"x": -104.9903, "y": 39.7392},
                    "geographies": {
                        "Census Tracts": [
                            {
                                "STATE": "08",
                                "COUNTY": "031",
                                "TRACT": "006202",
                                "NAME": "Census Tract 62.02",
                            }
                        ],
                    },
                }
            ]
        }
    }

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        result = await geocode_address("123 Main St, Denver CO", settings)

    assert result.census_tract_id == "08031006202"
    assert result.county is None


@pytest.mark.asyncio
async def test_reverse_geocoder_county_is_none_without_counties_layer() -> None:
    """Same guarantee on the reverse-geocode path."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import reverse_geocode

    settings = get_settings()

    mock_response = {
        "result": {
            "geographies": {
                "Census Tracts": [
                    {
                        "STATE": "08",
                        "COUNTY": "031",
                        "TRACT": "006202",
                        "NAME": "Census Tract 62.02",
                    }
                ],
            }
        }
    }

    with respx.mock:
        respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        result = await reverse_geocode(39.7392, -104.9903, "123 Main St", settings)

    assert result.census_tract_id == "08031006202"
    assert result.county is None


@pytest.mark.asyncio
async def test_geocoder_raises_on_http_error() -> None:
    """Non-timeout HTTP errors should raise GeocoderUnavailableError."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )
        with pytest.raises(GeocoderUnavailableError, match="HTTP 500"):
            await geocode_address("123 Main St", settings)


@pytest.mark.asyncio
async def test_geocoder_raises_on_network_error() -> None:
    """Network errors should raise GeocoderUnavailableError."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            side_effect=httpx.ConnectError("Connection refused")
        )
        with pytest.raises(GeocoderUnavailableError, match="Network error"):
            await geocode_address("123 Main St", settings)


# ── Reverse geocoder ─────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_reverse_geocode_success() -> None:
    """reverse_geocode() returns census metadata for known coordinates."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import reverse_geocode

    settings = get_settings()

    mock_response = {
        "result": {
            "geographies": {
                "Census Tracts": [{"STATE": "08", "COUNTY": "031", "TRACT": "006202"}],
                "Counties": [{"BASENAME": "Denver"}],
            }
        }
    }

    with respx.mock:
        respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        result = await reverse_geocode(
            latitude=39.7392,
            longitude=-104.9903,
            address="123 Main St, Denver CO",
            settings=settings,
        )

    assert result.latitude == 39.7392
    assert result.longitude == -104.9903
    assert result.census_tract_id == "08031006202"
    assert result.county == "Denver"


@pytest.mark.asyncio
async def test_reverse_geocode_timeout_retries() -> None:
    """reverse_geocode() retries on timeout and eventually raises."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import reverse_geocode

    settings = get_settings()

    with respx.mock:
        respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            side_effect=httpx.TimeoutException("timed out")
        )
        with pytest.raises(GeocoderUnavailableError, match="timed out"):
            await reverse_geocode(
                latitude=39.7392,
                longitude=-104.9903,
                address="123 Main St",
                settings=settings,
            )


@pytest.mark.asyncio
async def test_reverse_geocode_http_error() -> None:
    """reverse_geocode() raises on HTTP status errors."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import reverse_geocode

    settings = get_settings()

    with respx.mock:
        respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(503, text="Service Unavailable")
        )
        with pytest.raises(GeocoderUnavailableError):
            await reverse_geocode(
                latitude=39.7392,
                longitude=-104.9903,
                address="123 Main St",
                settings=settings,
            )


@pytest.mark.asyncio
async def test_reverse_geocode_no_tracts_returns_none_fields() -> None:
    """reverse_geocode() with empty geographies returns None for census fields."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import reverse_geocode

    settings = get_settings()

    mock_response = {"result": {"geographies": {}}}

    with respx.mock:
        respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        result = await reverse_geocode(
            latitude=39.7392,
            longitude=-104.9903,
            address="123 Main St",
            settings=settings,
        )

    assert result.census_tract_id is None
    assert result.county is None


# ── 200-with-HTML and malformed-payload guards (audit finding M1) ─────────────

_MAINTENANCE_HTML = (
    "<html><head><title>Service Unavailable</title></head>"
    "<body><h1>The geocoder is temporarily down for maintenance.</h1></body></html>"
)


@pytest.mark.asyncio
async def test_geocoder_service_raises_on_html_200() -> None:
    """A 200 carrying the HTML maintenance page is an outage, not a decode crash."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(
                200, text=_MAINTENANCE_HTML, headers={"content-type": "text/html"}
            )
        )
        with pytest.raises(GeocoderUnavailableError) as exc_info:
            await geocode_address("1600 Pennsylvania Ave NW", settings)

    # The body has to reach the message, or the logs say nothing about what came back.
    assert "maintenance" in str(exc_info.value)


@pytest.mark.asyncio
async def test_geocoder_service_raises_on_non_object_json() -> None:
    """A 200 whose body decodes to a non-object is an outage, not an AttributeError."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=["unexpected", "list"])
        )
        with pytest.raises(GeocoderUnavailableError):
            await geocode_address("1600 Pennsylvania Ave NW", settings)


@pytest.mark.asyncio
async def test_geocoder_service_raises_on_missing_coordinates() -> None:
    """Valid JSON with a match but no coordinates raises rather than KeyError."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    mock_response = {
        "result": {
            "addressMatches": [
                {
                    "matchedAddress": "1600 PENNSYLVANIA AVE NW, WASHINGTON, DC, 20500",
                    "geographies": {},
                }
            ]
        }
    }

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        with pytest.raises(GeocoderUnavailableError):
            await geocode_address("1600 Pennsylvania Ave NW", settings)


@pytest.mark.asyncio
async def test_geocoder_service_raises_on_non_numeric_coordinates() -> None:
    """Coordinates that aren't numbers raise GeocoderUnavailableError, not ValueError."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import geocode_address

    settings = get_settings()

    mock_response = {
        "result": {
            "addressMatches": [
                {
                    "matchedAddress": "1600 PENNSYLVANIA AVE NW",
                    "coordinates": {"x": "not-a-number", "y": None},
                    "geographies": {},
                }
            ]
        }
    }

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        with pytest.raises(GeocoderUnavailableError):
            await geocode_address("1600 Pennsylvania Ave NW", settings)


@pytest.mark.asyncio
async def test_reverse_geocoder_raises_on_html_200() -> None:
    """The reverse path has the same guard — the twin of the forward one."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import reverse_geocode

    settings = get_settings()

    with respx.mock:
        respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(
                200, text=_MAINTENANCE_HTML, headers={"content-type": "text/html"}
            )
        )
        with pytest.raises(GeocoderUnavailableError):
            await reverse_geocode(
                latitude=39.7392,
                longitude=-104.9903,
                address="123 Main St",
                settings=settings,
            )


def test_geocode_endpoint_html_200_returns_502(client: TestClient) -> None:
    """End to end: an HTML maintenance page reaches the client as 502, not 500."""
    import httpx
    import respx

    from app.config import get_settings

    settings = get_settings()

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(
                200, text=_MAINTENANCE_HTML, headers={"content-type": "text/html"}
            )
        )
        response = client.post(
            "/api/v1/geocode", json={"address": "1600 Pennsylvania Ave NW, Washington DC"}
        )

    assert response.status_code == 502


def test_geocode_endpoint_missing_coordinates_returns_502(client: TestClient) -> None:
    """A structurally wrong 200 payload also surfaces as 502, not 500."""
    import httpx
    import respx

    from app.config import get_settings

    settings = get_settings()

    mock_response = {"result": {"addressMatches": [{"matchedAddress": "1600 PENNSYLVANIA AVE NW"}]}}

    with respx.mock:
        respx.get(settings.census_geocoder_url).mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        response = client.post(
            "/api/v1/geocode", json={"address": "1600 Pennsylvania Ave NW, Washington DC"}
        )

    assert response.status_code == 502


# ── Per-vintage tract lookup ─────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_lookup_tract_at_vintage_returns_ancestor_tract() -> None:
    """The 2010 vintage resolves the ancestor of a tract created in 2020."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import lookup_tract_at_vintage

    settings = get_settings()

    # Captured shape of a Census2010_Current response for the Stapleton point,
    # whose current-vintage tract is 08031004111.
    mock_response = {
        "result": {
            "geographies": {
                "Census Tracts": [{"STATE": "08", "COUNTY": "031", "TRACT": "004107"}],
            }
        }
    }

    with respx.mock:
        route = respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(200, json=mock_response)
        )
        tract = await lookup_tract_at_vintage(
            39.78518536945, -104.891391524528, "Census2010_Current", settings
        )

    assert tract == "08031004107"
    assert route.calls.last.request.url.params["vintage"] == "Census2010_Current"


@pytest.mark.asyncio
async def test_lookup_tract_at_vintage_returns_none_without_tract() -> None:
    """A vintage with no tract for the point yields None, not a bad FIPS."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import lookup_tract_at_vintage

    settings = get_settings()

    with respx.mock:
        respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(200, json={"result": {"geographies": {}}})
        )
        tract = await lookup_tract_at_vintage(
            39.78518536945, -104.891391524528, "Census2010_Current", settings
        )

    assert tract is None


@pytest.mark.asyncio
async def test_lookup_tract_at_vintage_retries_timeout_then_succeeds() -> None:
    """Z6: a ReadTimeout must not be terminal on the first attempt.

    Before the fix, only `httpx.TimeoutException` retried at all, and
    `ConnectError`/5xx raised immediately — but this pins that the timeout
    path itself resolves once the upstream recovers, on the retry policy that
    now also covers those other two.
    """
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import lookup_tract_at_vintage

    settings = get_settings()

    mock_response = {
        "result": {
            "geographies": {"Census Tracts": [{"STATE": "08", "COUNTY": "031", "TRACT": "004107"}]}
        }
    }

    with (
        respx.mock,
        patch("app.services.geocoder.asyncio.sleep", new_callable=AsyncMock),
    ):
        route = respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            side_effect=[
                httpx.ReadTimeout("timed out"),
                httpx.Response(200, json=mock_response),
            ]
        )
        tract = await lookup_tract_at_vintage(
            39.78518536945, -104.891391524528, "Census2010_Current", settings
        )

    assert tract == "08031004107"
    assert route.call_count == 2


@pytest.mark.asyncio
async def test_lookup_tract_at_vintage_exhausts_retries_on_repeated_timeout() -> None:
    """Three ReadTimeouts exhaust the retry budget and raise, carrying the
    ReadTimeout on `__cause__` so the caller's ledger reason is `read_timeout`
    (Z6 — the sweep's one transient failure, `docs/audits/2026-08-ops-batch/
    SWEEP-SCORECARD.md` §9.1)."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import GeocoderUnavailableError, lookup_tract_at_vintage

    settings = get_settings()

    with (
        respx.mock,
        patch("app.services.geocoder.asyncio.sleep", new_callable=AsyncMock),
    ):
        route = respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            side_effect=httpx.ReadTimeout("timed out")
        )

        with pytest.raises(GeocoderUnavailableError) as exc_info:
            await lookup_tract_at_vintage(
                39.78518536945, -104.891391524528, "Census2010_Current", settings
            )

    assert route.call_count == 3
    assert isinstance(exc_info.value.__cause__, httpx.ReadTimeout)


@pytest.mark.asyncio
async def test_lookup_tract_at_vintage_404_is_terminal_no_retry() -> None:
    """A 404 is a settled answer, not an outage — one attempt, no retry."""
    import httpx
    import respx

    from app.config import get_settings
    from app.services.geocoder import GeocoderUnavailableError, lookup_tract_at_vintage

    settings = get_settings()

    with (
        respx.mock,
        patch("app.services.geocoder.asyncio.sleep", new_callable=AsyncMock),
    ):
        route = respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(404)
        )

        with pytest.raises(GeocoderUnavailableError) as exc_info:
            await lookup_tract_at_vintage(
                39.78518536945, -104.891391524528, "Census2010_Current", settings
            )

    assert route.call_count == 1
    assert isinstance(exc_info.value.__cause__, httpx.HTTPStatusError)
    assert exc_info.value.__cause__.response.status_code == 404


# ── ZIP at a point (SP-2's repair) ───────────────────────────────────────────

_ZCTA = "2020 Census ZIP Code Tabulation Areas"


async def _zip_at_point_with(geographies: dict[str, Any]) -> str | None:
    import respx

    from app.config import get_settings
    from app.services.geocoder import zip_at_point

    with respx.mock:
        route = respx.get("https://geocoding.geo.census.gov/geocoder/geographies/coordinates").mock(
            return_value=httpx.Response(200, json={"result": {"geographies": geographies}})
        )
        found = await zip_at_point(38.8468, -76.9275, get_settings())
    assert route.calls.last.request.url.params["layers"] == _ZCTA
    return found


@pytest.mark.asyncio
async def test_zip_at_point_reads_the_zip_code_area() -> None:
    assert await _zip_at_point_with({_ZCTA: [{"ZCTA5": "20746", "GEOID": "20746"}]}) == "20746"


@pytest.mark.asyncio
async def test_zip_at_point_is_none_where_the_census_has_no_geography() -> None:
    """Open desert lies in no ZIP code area; the Census answers with ``{}``."""
    assert await _zip_at_point_with({}) is None


@pytest.mark.asyncio
async def test_zip_at_point_without_its_layer_is_an_outage_not_no_zip() -> None:
    """Asked for a layer name it does not know, the Census answers with its
    default layers (read 2026-12-26). That is not "no ZIP here"."""
    with pytest.raises(GeocoderUnavailableError):
        await _zip_at_point_with({"States": [{"BASENAME": "Maryland"}]})


def test_a_search_for_a_parcel_whose_run_failed_starts_nothing_inside_the_cooldown(
    client: TestClient,
) -> None:
    """RT-3 at the search. The service answers a held parcel with its failed
    run and ``is_new`` false; the route then dispatches nothing and names no
    second run. The real backfill functions run: a failed run has nothing
    finished to backfill.
    """
    from app.services import imagery

    mock_parcel, _ = make_mock_parcel(is_new=False)
    failed_run = _mock_timeline_request()
    failed_run.status = "failed"

    with (
        patch(
            "app.api.v1.geocode.geocoder_service.geocode_address",
            new_callable=AsyncMock,
            return_value=SAMPLE_GEOCODE_RESULT,
        ),
        patch(
            "app.api.v1.geocode.parcels_service.get_or_create_parcel",
            return_value=(mock_parcel, False),
        ),
        patch(
            "app.api.v1.geocode.imagery_service.get_or_create_timeline_request",
            return_value=(failed_run, False),
        ),
        patch.object(imagery, "dispatch_timeline_task") as dispatch,
        patch.object(imagery, "maybe_refetch_for_backfill") as backfill,
    ):
        response = client.post(
            "/api/v1/geocode",
            json={"address": "1600 Pennsylvania Ave NW, Washington DC"},
        )

    body = response.json()
    assert response.status_code == 200
    assert body["timeline_request_id"] == str(failed_run.id)
    assert body["refresh_request_id"] is None
    dispatch.assert_not_called()
    backfill.assert_not_called()
