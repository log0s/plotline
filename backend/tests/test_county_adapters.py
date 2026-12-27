"""Tests for county adapter WHERE-clause construction and parallel fan-out."""

from __future__ import annotations

import json
from datetime import date
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.services.county_adapters import (
    AdamsCountyAdapter,
    DCAdapter,
    DenverAdapter,
    NewYorkCountyAdapter,
    SantaClaraAdapter,
    _escape_sql_literal,
    get_adapter_for_county,
)
from app.services.open_data import PagedRows

# ── _escape_sql_literal ────────────────────────────────────────────────────────


def test_escape_doubles_single_quotes() -> None:
    assert _escape_sql_literal("O'Brien") == "O''Brien"


def test_escape_strips_non_printable() -> None:
    assert _escape_sql_literal("MAIN\x00ST\n") == "MAINST"


def test_escape_caps_length_at_100() -> None:
    long = "A" * 250
    assert len(_escape_sql_literal(long)) == 100


# ── DenverAdapter — escape applied + parallel residential/commercial ──────────


@pytest.mark.asyncio
async def test_denver_permits_escapes_and_fans_out() -> None:
    """fetch_permits should escape the address and gather residential +
    commercial in parallel (both URLs hit, regardless of order)."""
    adapter = DenverAdapter()
    with patch(
        "app.services.county_adapters.query_feature_service",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_permits("1437", "BANNOCK")

    assert mock_query.call_count == 2
    urls_hit = {call.args[0] for call in mock_query.call_args_list}
    assert urls_hit == {
        adapter.RESIDENTIAL_PERMITS_URL,
        adapter.COMMERCIAL_PERMITS_URL,
    }
    # Both calls share the same WHERE clause
    wheres = {call.kwargs["where"] for call in mock_query.call_args_list}
    assert wheres == {"upper(ADDRESS) LIKE '1437 %BANNOCK%'"}


@pytest.mark.asyncio
async def test_denver_permits_escapes_apostrophe_in_street_name() -> None:
    """An address like 'O'BRIEN ST' must not break the WHERE syntax."""
    adapter = DenverAdapter()
    with patch(
        "app.services.county_adapters.query_feature_service",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_permits("100", "O'BRIEN")

    where = mock_query.call_args_list[0].kwargs["where"]
    # Doubled apostrophe is the standard SQL escape
    assert "O''BRIEN" in where
    assert "'O'BRIEN'" not in where  # would-be-broken raw form


# ── DC adapter — 7-layer parallel fan-out ─────────────────────────────────────


@pytest.mark.asyncio
async def test_dc_permits_fans_out_across_seven_layers() -> None:
    adapter = DCAdapter()
    with patch(
        "app.services.county_adapters.query_feature_service",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_permits("1300", "4TH")

    assert mock_query.call_count == len(adapter.PERMIT_LAYERS) == 7
    where = mock_query.call_args_list[0].kwargs["where"]
    assert where == "upper(FULL_ADDRESS) LIKE '1300 %4TH%'"


@pytest.mark.asyncio
async def test_dc_sales_escapes_address() -> None:
    adapter = DCAdapter()
    with patch(
        "app.services.county_adapters.query_feature_service",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_sales("1600", "PENNSYLVANIA")

    where = mock_query.call_args_list[0].kwargs["where"]
    assert where == "upper(PROPERTY_ADDRESS) LIKE '1600 %PENNSYLVANIA%' AND LAST_SALE_PRICE > 0"


@pytest.mark.asyncio
async def test_dc_sales_asks_for_priced_rows_newest_first_under_a_cap_that_fits() -> None:
    """FV-3 and G6: the featured Navy Yard address kept 20 unordered rows of 324.

    Read from DC's layer on 2026-12-25 for ``1300 %4%``: 324 rows, 245 with a
    price, 129 of those at 1300 4TH ST SE itself. Delete-the-fix, one line at
    a time: drop the price filter and the first assertion fails; drop the
    order and the second does. The cap that was once 20 is gone: the third
    holds the adapter to passing none, and
    ``test_an_answer_longer_than_one_page_is_read_whole`` holds the client.
    """
    from app.services.address_normalizer import extract_search_terms

    adapter = DCAdapter()
    with patch(
        "app.services.county_adapters.query_feature_service",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_sales(*extract_search_terms("1300 4TH ST SE, WASHINGTON, DC, 20003"))

    kwargs = mock_query.call_args_list[0].kwargs
    assert kwargs["where"] == "upper(PROPERTY_ADDRESS) LIKE '1300 %4%' AND LAST_SALE_PRICE > 0"
    assert kwargs["order_by"] == "LAST_SALE_DATE DESC"
    # No cap of the adapter's own: the client reads every page (NEW-3).
    assert "result_record_count" not in kwargs
    assert "max_pages" not in kwargs


def test_dc_permit_fee_is_not_a_valuation() -> None:
    """NV-21: FEES_PAID was stored as the permit's value and shown as "Valuation".

    Delete-the-fix: store ``fees`` in ``permit_valuation`` again and the
    first assertion fails.
    """
    event = DCAdapter()._parse_permit(
        {
            "PERMIT_ID": "B2301234",
            "PERMIT_TYPE_NAME": "CONSTRUCTION",
            "FULL_ADDRESS": "1300 4TH ST SE, WASHINGTON, DC 20003",
            "FEES_PAID": 78338,
        }
    )

    assert event.permit_valuation is None
    assert "($78,338 fees)" in event.description
    assert event.raw_data["FEES_PAID"] == 78338


# ── Adams adapter ─────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_adams_permits_where_uses_combined_address() -> None:
    adapter = AdamsCountyAdapter()
    with patch(
        "app.services.county_adapters.query_feature_service",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_permits("12345", "FOX RUN")

    where = mock_query.call_args_list[0].kwargs["where"]
    assert where == "upper(CombinedAddress) LIKE '12345 %FOX RUN%'"


# ── NYC adapter — borough filters preserved alongside escape ──────────────────


@pytest.mark.asyncio
async def test_nyc_sales_includes_borough_and_escape() -> None:
    adapter = NewYorkCountyAdapter()
    with patch(
        "app.services.county_adapters.query_socrata",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_sales("350", "5TH AVE")

    # Both sales datasets are queried: annualized history + rolling year
    assert mock_query.call_count == 2
    queried = {c.args[1] for c in mock_query.call_args_list}
    assert queried == {"w2pb-icbu", "usep-8jbt"}
    where = mock_query.call_args_list[0].kwargs["where"]
    assert "borough='1'" in where
    assert "'350 %5TH AVE%'" in where
    assert "sale_price > 0" in where


@pytest.mark.asyncio
async def test_nyc_sales_finds_a_street_with_a_direction_and_an_ordinal() -> None:
    """FV-1: "350 W 42ND ST" asked for "350 42" and found none of 274 sales.

    The pattern and both counts were read from NYC's feed on 2026-12-25:
    0 priced rows for ``'%350 42%'``, and 243 annualized plus 31 rolling for
    ``'350 %42%'``. Delete-the-fix: restore ``'%{sn} {sname}%'`` and the
    first assertion fails. ``limit=200`` cut one dataset's answer; the second
    holds the adapter to passing no cap.
    """
    from app.services.address_normalizer import extract_search_terms, is_address_match

    parcel = "350 W 42ND ST, NEW YORK, NY, 10036"
    adapter = NewYorkCountyAdapter()
    with patch(
        "app.services.county_adapters.query_socrata",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_sales(*extract_search_terms(parcel))

    for call in mock_query.call_args_list:
        assert call.kwargs["where"] == (
            "borough='1' AND upper(address) LIKE '350 %42%' AND sale_price > 0"
        )
        # 596 rows was the widest answer seen for this pattern in one
        # dataset. No cap of the adapter's own: every page is read (NEW-3).
        assert "limit" not in call.kwargs
        assert "max_pages" not in call.kwargs
    # The spellings that pattern returns for this building.
    for stored in (
        "350 WEST 42ND STREET",
        "350 WEST 42ND   STREET",
        "350 W 42 ST",
        "350 WEST 42ND",
    ):
        assert is_address_match(parcel, stored), stored


@pytest.mark.asyncio
async def test_nyc_permits_escapes_in_borough_filter() -> None:
    adapter = NewYorkCountyAdapter()
    with patch(
        "app.services.county_adapters.query_socrata",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        # Apostrophe in number is impossible but exercise on street_name
        await adapter.fetch_permits("350", "O'CONNELL")

    where = mock_query.call_args_list[0].kwargs["where"]
    assert "borough='MANHATTAN'" in where
    assert "house__='350'" in where
    # Apostrophe doubled inside the LIKE pattern
    assert "O''CONNELL" in where


# ── Santa Clara / San Jose — CKAN fan-out ─────────────────────────────────────


@pytest.mark.asyncio
async def test_san_jose_permits_fans_out_across_resources() -> None:
    adapter = SantaClaraAdapter()
    with patch(
        "app.services.county_adapters.query_ckan_datastore",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_permits("200", "SANTA CLARA")

    assert mock_query.call_count == len(adapter.PERMIT_RESOURCES) == 3
    qs = {call.kwargs["q"] for call in mock_query.call_args_list}
    assert qs == {"200 SANTA CLARA"}


@pytest.mark.asyncio
async def test_san_jose_searches_a_numbered_street_as_the_feed_spells_it() -> None:
    """CA-5: full text matches whole words, so "444 5" does not find
    "444 S 5TH ST". Delete-the-fix: search for the bare street name again."""
    adapter = SantaClaraAdapter()
    location = "444 S 5TH ST  , SAN JOSE CA 95112-5644"
    words = set(location.replace(",", " ").split())

    async def full_text(domain: str, resource_id: str, *, q: str) -> PagedRows:
        return PagedRows([{"gx_location": location}] if set(q.upper().split()) <= words else [])

    with patch("app.services.county_adapters.query_ckan_datastore", side_effect=full_text):
        result = await adapter.fetch_permits("444", "5")

    assert len(result.events) == len(adapter.PERMIT_RESOURCES)
    assert result.queries_failed == 0


# ── Adapter registry sanity ───────────────────────────────────────────────────


def test_which_counties_say_what_the_census_drops() -> None:
    """NV-02, CA-2: each claim is evidence-bound, so adding a county here is
    a decision. Denver's Census addresses lose N and E; New York County's
    and DC's lose nothing; the rest are not known."""
    from app.services.county_adapters import COUNTY_ADAPTERS

    implied = {a.county_name: a.implied_directions for a in COUNTY_ADAPTERS.values()}
    assert implied.pop("Denver") == {"N", "E"}
    assert implied.pop("New York") == frozenset()
    assert implied.pop("District of Columbia") == frozenset()
    assert implied
    assert set(implied.values()) == {None}


def test_new_york_does_not_keep_a_direction_the_parcel_lacks() -> None:
    """CA-2: Park Avenue South is another street. Delete-the-fix: remove
    ``implied_directions`` from ``NewYorkCountyAdapter``."""
    from app.services.address_normalizer import match_records

    result = match_records(
        "245 PARK AVE, NEW YORK, NY, 10167",
        ["245 PARK AVENUE", "245 PARK AVENUE SOUTH", "245 PARK AVE 12A"],
        implied_directions=NewYorkCountyAdapter().implied_directions,
    )

    assert result.keep == [True, False, True]
    assert result.undecided == frozenset()


def test_new_york_still_matches_its_own_direction() -> None:
    from app.services.address_normalizer import match_records

    result = match_records(
        "500 W 33RD ST, NEW YORK, NY, 10001",
        ["500 WEST 33 STREET", "500 W 33RD ST", "500 EAST 33 STREET"],
        implied_directions=NewYorkCountyAdapter().implied_directions,
    )

    assert result.keep == [True, True, False]


def test_dc_does_not_keep_a_quadrant_the_parcel_lacks() -> None:
    """CA-2. Delete-the-fix: remove ``implied_directions`` from ``DCAdapter``."""
    from app.services.address_normalizer import match_records

    implied = DCAdapter().implied_directions
    lacks = match_records("1300 4TH ST", ["1300 4TH ST SE"], implied_directions=implied)
    has = match_records(
        "1300 4TH ST SE, WASHINGTON, DC, 20003",
        ["1300 4TH ST SE", "1300 4TH ST SE RU-1", "1300 4TH ST NW"],
        implied_directions=implied,
    )

    assert lacks.keep == [False]
    assert has.keep == [True, True, False]


def test_adapter_registry_strips_county_suffix_and_lowercases() -> None:
    assert isinstance(get_adapter_for_county("Denver County", "08"), DenverAdapter)
    assert isinstance(get_adapter_for_county("denver", "08"), DenverAdapter)
    assert isinstance(get_adapter_for_county("New York", "36"), NewYorkCountyAdapter)
    assert get_adapter_for_county("Nonexistent", "08") is None


# ── Malformed portal responses ────────────────────────────────────────────────
#
# A portal answering 200 with an HTML error page used to raise a bare
# JSONDecodeError out of resp.json(). That escaped the per-query handler
# (which catches portal-failure types only) and failed the whole property
# task, discarding other portals' successful queries with it.

_HTML_BODY = (
    "<html><head><title>502 Bad Gateway</title></head>"
    "<body><h1>502 Bad Gateway</h1><p>nginx</p></body></html>"
)


def _html_200_response() -> MagicMock:
    resp = MagicMock()
    resp.status_code = 200
    resp.text = _HTML_BODY
    resp.json.side_effect = json.JSONDecodeError("Expecting value", _HTML_BODY, 0)
    return resp


def _json_200_response(payload: object) -> MagicMock:
    resp = MagicMock()
    resp.status_code = 200
    resp.text = "{}"
    resp.json.return_value = payload
    return resp


@pytest.mark.asyncio
async def test_arcgis_html_body_raises_arcgis_error() -> None:
    from app.services.arcgis import ArcGISError, query_feature_service

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            return_value=_html_200_response(),
        ),
        pytest.raises(ArcGISError, match="invalid JSON"),
    ):
        await query_feature_service("https://example.com/FeatureServer/0")


def _429_response(retry_after: str | None = None) -> MagicMock:
    resp = MagicMock()
    resp.status_code = 429
    resp.text = "Rate limit exceeded"
    resp.headers = {"retry-after": retry_after} if retry_after else {}
    return resp


@pytest.mark.asyncio
async def test_arcgis_retries_a_429_then_succeeds() -> None:
    """Esri rate-limits hosted feature services; a 429 means slow down."""
    from app.services.arcgis import query_feature_service

    good = _json_200_response({"features": [{"attributes": {"PERMIT_NUM": "1"}}]})

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[_429_response(), good],
        ) as get,
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock) as sleep,
    ):
        rows = await query_feature_service("https://example.com/FeatureServer/0")

    assert rows == PagedRows([{"PERMIT_NUM": "1"}])
    assert get.await_count == 2
    assert sleep.await_count == 1


@pytest.mark.asyncio
async def test_arcgis_caps_an_absurd_retry_after() -> None:
    """A portal free to ask for minutes cannot spend the query's whole budget."""
    from app.services.arcgis import query_feature_service
    from app.services.open_data import RETRY_AFTER_CAP_S as _RETRY_AFTER_CAP_S
    from app.services.open_data import RETRY_JITTER_FRACTION as _RETRY_JITTER_FRACTION

    good = _json_200_response({"features": []})

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[_429_response(retry_after="600"), good],
        ),
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock) as sleep,
    ):
        await query_feature_service("https://example.com/FeatureServer/0")

    slept = sleep.await_args_list[0].args[0]
    assert _RETRY_AFTER_CAP_S <= slept <= _RETRY_AFTER_CAP_S * (1.0 + _RETRY_JITTER_FRACTION)


@pytest.mark.asyncio
async def test_arcgis_exhausted_429_raises_naming_the_status() -> None:
    """An unclearing 429 is a failed query, never zero rows.

    Delete-the-fix: drop the `if resp.status_code == 429` raise and the
    generic non-200 branch below it still raises — but drop the retry and a
    single throttled request fails a query that one sleep would have served.
    """
    from app.services.arcgis import ArcGISError, query_feature_service
    from app.services.open_data import RETRY_ATTEMPTS as _RETRY_ATTEMPTS

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            return_value=_429_response(retry_after="1"),
        ) as get,
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock),
        pytest.raises(ArcGISError, match="429"),
    ):
        await query_feature_service("https://example.com/FeatureServer/0")

    assert get.await_count == _RETRY_ATTEMPTS


@pytest.mark.asyncio
async def test_arcgis_429_does_not_outlive_the_query_budget() -> None:
    """The retry lives inside the caller's 30 s timeout, it does not extend it."""
    from app.services.arcgis import ArcGISError, query_feature_service

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            return_value=_429_response(retry_after="20"),
        ) as get,
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock) as sleep,
        pytest.raises(ArcGISError, match="429"),
    ):
        await query_feature_service("https://example.com/FeatureServer/0", timeout=5.0)

    assert sleep.await_count == 0, "a 20 s backoff overshoots a 5 s query budget"
    assert get.await_count == 1


@pytest.mark.asyncio
async def test_exhausted_429_marks_the_property_query_failed_not_empty() -> None:
    """The rollup must see a failed query, not a county with no permits.

    Denver fans out to two permit layers, so one 429-exhausted query leaves
    the task `complete` under the all-or-nothing rule at
    tasks/timeline.py:1291 — but `queries_failed` carries it, which is what
    a reader of the row and any future partial-status rule reads.
    """
    adapter = DenverAdapter()
    good = _json_200_response({"features": []})

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[*[_429_response()] * 3, good],
        ),
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock),
    ):
        result = await adapter.fetch_permits("1437", "BANNOCK")

    assert result.queries_attempted == 2
    assert result.queries_failed == 1
    assert result.events == []


@pytest.mark.asyncio
async def test_every_query_429_fails_the_property_task() -> None:
    """All queries throttled is an outage, and `all_queries_failed` says so."""
    adapter = AdamsCountyAdapter()

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            return_value=_429_response(),
        ),
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock),
    ):
        result = await adapter.fetch_permits("100", "MAIN")

    assert result.all_queries_failed


# ── TA-4: the three clients ask again after a transient failure ──────────────
#
# Socrata and CKAN asked once. One 503 from San Jose's CKAN, answered in
# 0.4 s, was a failed query and a ``partial`` property task (CA-12). ArcGIS
# asked again after a 429 and nothing else.


def _status_response(status: int) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status
    resp.text = f"status {status}"
    resp.headers = {}
    return resp


_CKAN_OK = {"success": True, "result": {"records": [{"FOLDERNUMBER": "F-1"}]}}
_ARCGIS_OK = {"features": [{"attributes": {"PERMIT_NUM": "1"}}]}


async def _ask_socrata() -> object:
    from app.services.socrata import query_socrata

    return await query_socrata("data.cityofnewyork.us", "ipu4-2q9a")


async def _ask_ckan() -> object:
    from app.services.ckan import query_ckan_datastore

    return await query_ckan_datastore("data.sanjoseca.gov", "some-resource-id")


async def _ask_arcgis() -> object:
    from app.services.arcgis import query_feature_service

    return await query_feature_service("https://example.com/FeatureServer/0")


_CLIENTS = [
    pytest.param(_ask_socrata, [{"job__": "1"}], [{"job__": "1"}], id="socrata"),
    pytest.param(_ask_ckan, _CKAN_OK, [{"FOLDERNUMBER": "F-1"}], id="ckan"),
    pytest.param(_ask_arcgis, _ARCGIS_OK, [{"PERMIT_NUM": "1"}], id="arcgis"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "payload", "rows"), _CLIENTS)
@pytest.mark.parametrize("status", [500, 502, 503, 504])
async def test_a_5xx_is_asked_again_and_the_answer_is_whole(
    ask: Any, payload: object, rows: Any, status: int
) -> None:
    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[_status_response(status), _json_200_response(payload)],
        ) as get,
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock) as sleep,
    ):
        assert await ask() == PagedRows(rows)

    assert get.await_count == 2
    assert sleep.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "payload", "rows"), _CLIENTS)
async def test_a_refused_connection_is_asked_again(ask: Any, payload: object, rows: Any) -> None:
    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[httpx.ConnectError("refused"), _json_200_response(payload)],
        ) as get,
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock),
    ):
        assert await ask() == PagedRows(rows)

    assert get.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "payload", "rows"), _CLIENTS)
@pytest.mark.parametrize("status", [400, 403, 404])
async def test_a_4xx_is_an_answer_and_is_not_asked_again(
    ask: Any, payload: object, rows: object, status: int
) -> None:
    from app.services.county_adapters import QUERY_ERRORS

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[_status_response(status), _json_200_response(payload)],
        ) as get,
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock) as sleep,
        pytest.raises(QUERY_ERRORS, match=str(status)),
    ):
        await ask()

    assert get.await_count == 1
    assert sleep.await_count == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "payload", "rows"), _CLIENTS)
async def test_a_5xx_that_never_clears_is_a_failed_query_not_zero_rows(
    ask: Any, payload: object, rows: object
) -> None:
    from app.services.county_adapters import QUERY_ERRORS
    from app.services.open_data import RETRY_ATTEMPTS

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            return_value=_status_response(503),
        ) as get,
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock),
        pytest.raises(QUERY_ERRORS, match="503"),
    ):
        await ask()

    assert get.await_count == RETRY_ATTEMPTS


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "payload", "rows"), _CLIENTS)
async def test_a_request_that_used_the_whole_budget_is_not_asked_again(
    ask: Any, payload: object, rows: object
) -> None:
    """A read timeout has already cost the query its 30 s."""
    from app.services.county_adapters import QUERY_ERRORS

    clock = iter([0.0, 31.0])
    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[httpx.ReadTimeout("slow"), _json_200_response(payload)],
        ) as get,
        patch("app.services.open_data.time.monotonic", side_effect=lambda: next(clock)),
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock) as sleep,
        pytest.raises(QUERY_ERRORS, match="Timeout"),
    ):
        await ask()

    assert get.await_count == 1
    assert sleep.await_count == 0


@pytest.mark.asyncio
async def test_one_503_from_san_jose_is_not_a_failed_query() -> None:
    """CA-12's shape: three resources, one answers 503 once."""
    adapter = SantaClaraAdapter()
    empty = _json_200_response({"success": True, "result": {"records": []}})

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            side_effect=[_status_response(503), empty, empty, empty],
        ),
        patch("app.services.open_data.asyncio.sleep", new_callable=AsyncMock),
    ):
        result = await adapter.fetch_permits("200", "SANTA CLARA")

    assert result.queries_attempted == 3
    assert result.queries_failed == 0


# ── NEW-3: an answer is read to its end, or says it was cut ─────────────────
#
# Each client asked for one page and logged a warning when it came back full.
# The three states are tested for each: whole (zero rows included), cut at
# the page bound, and failed.


def _socrata_page(rows: list[dict[str, Any]], more: bool) -> MagicMock:
    return _json_200_response(rows)


def _ckan_page(rows: list[dict[str, Any]], more: bool) -> MagicMock:
    return _json_200_response({"success": True, "result": {"records": rows}})


def _arcgis_page(rows: list[dict[str, Any]], more: bool) -> MagicMock:
    body: dict[str, Any] = {"features": [{"attributes": row} for row in rows]}
    if more:
        body["exceededTransferLimit"] = True
    return _json_200_response(body)


async def _paged_socrata(**kwargs: Any) -> Any:
    from app.services.socrata import query_socrata

    return await query_socrata("data.cityofnewyork.us", "ipu4-2q9a", **kwargs)


async def _paged_ckan(**kwargs: Any) -> Any:
    from app.services.ckan import query_ckan_datastore

    return await query_ckan_datastore("data.sanjoseca.gov", "some-resource-id", **kwargs)


async def _paged_arcgis(**kwargs: Any) -> Any:
    from app.services.arcgis import query_feature_service

    return await query_feature_service("https://example.com/FeatureServer/0", **kwargs)


# client, page builder, the request's offset key, its order key, how the order ends
_PAGED = [
    pytest.param(_paged_socrata, _socrata_page, "$offset", "$order", ":id", id="socrata"),
    pytest.param(_paged_ckan, _ckan_page, "offset", "sort", "_id asc", id="ckan"),
    pytest.param(
        _paged_arcgis, _arcgis_page, "resultOffset", "orderByFields", "OBJECTID", id="arcgis"
    ),
]
_ROWS = [{"n": 1}, {"n": 2}, {"n": 3}, {"n": 4}, {"n": 5}]


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "page", "offset_key", "order_key", "order_end"), _PAGED)
async def test_an_answer_longer_than_one_page_is_read_whole(
    ask: Any, page: Any, offset_key: str, order_key: str, order_end: str
) -> None:
    """Delete-the-fix: return after the first page and three rows are lost."""
    pages = [page(_ROWS[0:2], True), page(_ROWS[2:4], True), page(_ROWS[4:5], False)]
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=pages) as get:
        answer = await ask(page_size=2)

    assert answer == PagedRows(_ROWS, truncated=False)
    sent = [call.kwargs["params"] for call in get.await_args_list]
    assert [p[offset_key] for p in sent] == [0, 2, 4]
    # Every page is asked for in one order that no two rows can tie in.
    assert all(p[order_key].endswith(order_end) for p in sent)


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "page", "offset_key", "order_key", "order_end"), _PAGED)
async def test_an_answer_with_rows_left_at_the_page_bound_says_it_was_cut(
    ask: Any, page: Any, offset_key: str, order_key: str, order_end: str
) -> None:
    pages = [page(_ROWS[0:2], True), page(_ROWS[2:4], True), page(_ROWS[4:5], False)]
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=pages) as get:
        answer = await ask(page_size=2, max_pages=2)

    assert answer == PagedRows(_ROWS[0:4], truncated=True)
    assert get.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "page", "offset_key", "order_key", "order_end"), _PAGED)
async def test_an_answer_with_no_rows_is_whole(
    ask: Any, page: Any, offset_key: str, order_key: str, order_end: str
) -> None:
    with patch(
        "httpx.AsyncClient.get", new_callable=AsyncMock, return_value=page([], False)
    ) as get:
        answer = await ask()

    assert answer == PagedRows([], truncated=False)
    assert get.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("ask", "page", "offset_key", "order_key", "order_end"), _PAGED)
async def test_a_page_that_fails_fails_the_query_and_keeps_no_rows(
    ask: Any, page: Any, offset_key: str, order_key: str, order_end: str
) -> None:
    """The first page's rows are not an answer. Never a smaller success."""
    from app.services.county_adapters import QUERY_ERRORS

    pages = [page(_ROWS[0:2], True), _status_response(404)]
    with (
        patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=pages),
        pytest.raises(QUERY_ERRORS, match="404"),
    ):
        await ask(page_size=2)


@pytest.mark.asyncio
async def test_arcgis_reads_on_when_the_layer_shortens_a_page() -> None:
    """A layer whose own limit is under the page size sets the flag on a short page."""
    pages = [_arcgis_page(_ROWS[0:1], True), _arcgis_page(_ROWS[1:2], False)]
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=pages) as get:
        answer = await _paged_arcgis(page_size=2)

    assert answer == PagedRows(_ROWS[0:2], truncated=False)
    assert [c.kwargs["params"]["resultOffset"] for c in get.await_args_list] == [0, 1]


@pytest.mark.asyncio
async def test_ckan_reads_to_the_total_and_no_further() -> None:
    def ckan(rows: list[dict[str, Any]], total: int) -> MagicMock:
        return _json_200_response({"success": True, "result": {"records": rows, "total": total}})

    pages = [ckan(_ROWS[0:2], 4), ckan(_ROWS[2:4], 4)]
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=pages) as get:
        answer = await _paged_ckan(page_size=2)

    assert answer == PagedRows(_ROWS[0:4], truncated=False)
    assert get.await_count == 2, "the second page is full, and the total says it is the last"


@pytest.mark.asyncio
async def test_nyc_permits_are_not_ordered_by_the_text_date() -> None:
    """``issuance_date`` is text in two spellings: an order on it is by month."""
    adapter = NewYorkCountyAdapter()
    with patch(
        "app.services.county_adapters.query_socrata",
        new_callable=AsyncMock,
        return_value=PagedRows([]),
    ) as mock_query:
        await adapter.fetch_permits("2", "BROADWAY")

    assert "order" not in mock_query.call_args.kwargs


@pytest.mark.asyncio
async def test_a_cut_answer_reaches_the_rollup_as_cut_with_its_rows() -> None:
    adapter = NewYorkCountyAdapter()
    row = {"job__": "1", "house__": "2", "street_name": "BROADWAY"}
    with patch(
        "app.services.county_adapters.query_socrata",
        new_callable=AsyncMock,
        return_value=PagedRows([row], truncated=True),
    ):
        result = await adapter.fetch_permits("2", "BROADWAY")

    assert (result.queries_attempted, result.queries_failed, result.queries_truncated) == (1, 0, 1)
    assert len(result.events) == 1


# ── NYC permits: one row per work permit, kept by a rule ────────────────────
#
# Modelled on the rows NYC's feed held for one address on 2026-12-27: a job
# is an application, and it carries several permits. The id was the job.


def _dob(
    job: str, doc: str, kind: str, subtype: str | None, sequence: str, issued: str, serial: str
) -> dict[str, Any]:
    row = {
        "job__": job,
        "job_doc___": doc,
        "permit_type": kind,
        "permit_sequence__": sequence,
        "issuance_date": issued,
        "permit_si_no": serial,
        "filing_status": "INITIAL" if sequence == "01" else "RENEWAL",
        "house__": "2",
        "street_name": "BROADWAY",
    }
    if subtype:
        row["permit_subtype"] = subtype
    return row


_ONE_JOB = [
    _dob("102011163", "02", "EW", "MH", "02", "05/08/2001", "1397322"),  # a renewal
    _dob("102011163", "01", "EW", "OT", "01", "05/11/1999", "1165247"),  # held twice,
    _dob("102011163", "01", "EW", "OT", "01", "1999-05-11", "906469"),  # in two spellings
    _dob("102011163", "03", "PL", None, "01", "05/25/1999", "1171953"),
    _dob("102011163", "02", "EW", "MH", "01", "05/11/1999", "1165284"),
    _dob("102011163", "04", "EW", "OT", "01", "05/11/1999", "1165288"),  # another document
]


def test_a_nyc_permit_id_tells_the_permits_of_one_job_apart() -> None:
    """Delete-the-fix: key by ``job__`` again and all six rows share one id."""
    ids = {NewYorkCountyAdapter.permit_record_id(row) for row in _ONE_JOB}

    assert ids == {
        "102011163-01-EW-OT",
        "102011163-02-EW-MH",
        "102011163-03-PL",
        "102011163-04-EW-OT",
    }
    assert NewYorkCountyAdapter.permit_record_id({"permit_type": "EW"}) == ""


@pytest.mark.parametrize("rows", [_ONE_JOB, _ONE_JOB[::-1]], ids=["as read", "reversed"])
def test_a_permit_issued_more_than_once_is_kept_by_rule_not_by_arrival(
    rows: list[dict[str, Any]],
) -> None:
    """The first issuance, then the lower serial of two identical rows.

    Delete-the-fix: keep whichever row arrives first and one of the two
    orders keeps the renewal and the higher serial.
    """
    kept = {
        NewYorkCountyAdapter.permit_record_id(row): row["permit_si_no"]
        for row in NewYorkCountyAdapter.first_issuances(rows)
    }

    assert kept == {
        "102011163-01-EW-OT": "906469",
        "102011163-02-EW-MH": "1165284",
        "102011163-03-PL": "1171953",
        "102011163-04-EW-OT": "1165288",
    }


@pytest.mark.asyncio
async def test_nyc_permits_returns_each_work_permit_once() -> None:
    adapter = NewYorkCountyAdapter()
    with patch(
        "app.services.county_adapters.query_socrata",
        new_callable=AsyncMock,
        return_value=PagedRows(list(_ONE_JOB)),
    ):
        result = await adapter.fetch_permits("2", "BROADWAY")

    ids = [event.source_record_id for event in result.events]
    assert sorted(ids) == [
        "102011163-01-EW-OT",
        "102011163-02-EW-MH",
        "102011163-03-PL",
        "102011163-04-EW-OT",
    ]
    # The mechanical permit is dated by its first issue, not its renewal.
    mechanical = next(e for e in result.events if e.source_record_id == "102011163-02-EW-MH")
    assert mechanical.event_date == date(1999, 5, 11)
    assert "RENEWAL" not in mechanical.description


@pytest.mark.asyncio
async def test_socrata_404_raises_rather_than_returning_zero_rows() -> None:
    """Delete-the-fix: restore `if resp.status_code == 404: return []`.

    A retired or renamed 4x4 resource id then reads as "this address has no
    records" — the complete-with-zero shape, on a path with no ledger to
    correct it later.
    """
    from app.services.socrata import SocrataError, query_socrata

    resp = MagicMock()
    resp.status_code = 404
    resp.text = "Not found"

    with (
        patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=resp),
        pytest.raises(SocrataError, match="404"),
    ):
        await query_socrata("data.cityofnewyork.us", "ipu4-2q9a")


@pytest.mark.asyncio
async def test_nyc_404_yields_a_failed_query_not_items_found_zero() -> None:
    """The NYC permits dataset 404ing must reach the rollup as a failure."""
    adapter = NewYorkCountyAdapter()
    resp = MagicMock()
    resp.status_code = 404
    resp.text = "Not found"

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=resp):
        result = await adapter.fetch_permits("350", "5TH AVE")

    assert result.queries_attempted == 1
    assert result.queries_failed == 1
    assert result.all_queries_failed, "an outage, not an address with no permits"


@pytest.mark.asyncio
async def test_socrata_html_body_raises_socrata_error() -> None:
    from app.services.socrata import SocrataError, query_socrata

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            return_value=_html_200_response(),
        ),
        pytest.raises(SocrataError, match="invalid JSON"),
    ):
        await query_socrata("data.cityofnewyork.us", "ipu4-2q9a")


@pytest.mark.asyncio
async def test_ckan_html_body_raises_ckan_error() -> None:
    from app.services.ckan import CKANError, query_ckan_datastore

    with (
        patch(
            "httpx.AsyncClient.get",
            new_callable=AsyncMock,
            return_value=_html_200_response(),
        ),
        pytest.raises(CKANError, match="invalid JSON"),
    ):
        await query_ckan_datastore("data.sanjoseca.gov", "some-resource-id")


@pytest.mark.asyncio
async def test_one_malformed_query_does_not_discard_the_others() -> None:
    """Denver fans out to two permit layers. One returning HTML costs one
    query, not the whole fetch."""
    adapter = DenverAdapter()
    good = _json_200_response(
        {
            "features": [
                {
                    "attributes": {
                        "PERMIT_NUM": "2024-BLD-001",
                        "ADDRESS": "1437 N BANNOCK ST",
                        "CLASS": "New Building",
                        "DATE_ISSUED": 1700000000000,
                    }
                }
            ]
        }
    )

    with patch(
        "httpx.AsyncClient.get",
        new_callable=AsyncMock,
        side_effect=[_html_200_response(), good],
    ):
        result = await adapter.fetch_permits("1437", "BANNOCK")

    assert result.queries_attempted == 2
    assert result.queries_failed == 1
    assert not result.all_queries_failed
    # The surviving layer's record is still here
    assert [e.source_record_id for e in result.events] == ["2024-BLD-001"]


# ── Municipality coverage gate ───────────────────────────────────────────────


def test_covers_defaults_to_true_for_city_county_adapters() -> None:
    """Denver, DC and Manhattan have no boundary below the county to gate on."""
    from app.services.county_adapters import DCAdapter, DenverAdapter, NewYorkCountyAdapter

    for adapter in (DenverAdapter(), DCAdapter(), NewYorkCountyAdapter()):
        assert adapter.covers("ANY CITY") is True
        assert adapter.covers(None) is True


@pytest.mark.parametrize(
    ("city", "covered"),
    [
        # The confirmed instance: 12804 Emerson is Thornton's to permit.
        ("THORNTON", False),
        ("Thornton", False),
        ("  northglenn ", False),
        ("COMMERCE CITY", False),
        # Mailing cities for large unincorporated pockets the layer does
        # cover — 8601 EMERSON CT geocodes to DENVER in Adams County and
        # 16610 YORK ST to BRIGHTON, and the layer holds records for both.
        ("DENVER", True),
        ("BRIGHTON", True),
        ("STRASBURG", True),
        # Never deny on missing data.
        (None, True),
        ("", True),
    ],
)
def test_adams_covers_unincorporated_only(city: str | None, covered: bool) -> None:
    """Delete-the-fix: return True unconditionally from AdamsCountyAdapter.covers
    and the Thornton rows fail — which is the state that reported 12804 Emerson
    as complete:0 rather than not-covered."""
    from app.services.county_adapters import AdamsCountyAdapter

    assert AdamsCountyAdapter().covers(city) is covered


@pytest.mark.parametrize(
    ("city", "covered"),
    [
        ("SAN JOSE", True),
        ("san jose", True),
        ("SUNNYVALE", False),
        ("MOUNTAIN VIEW", False),
        ("CUPERTINO", False),
        (None, True),
    ],
)
def test_santa_clara_covers_san_jose_only(city: str | None, covered: bool) -> None:
    """data.sanjoseca.gov is one city's portal, not the county's."""
    from app.services.county_adapters import SantaClaraAdapter

    assert SantaClaraAdapter().covers(city) is covered
