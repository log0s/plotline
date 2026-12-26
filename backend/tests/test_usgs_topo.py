"""Tests for the USGS Historical Topographic Maps service (TNM API)."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import date
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.services import usgs_topo


def _product(source_id: str, pub_date: str) -> dict[str, Any]:
    return {
        "sourceId": source_id,
        "publicationDate": pub_date,
        "urls": {"GeoTIFF": f"https://example.com/{source_id}.tif"},
    }


# ── Publication date ─────────────────────────────────────────────────────────


def test_publication_date_reads_the_year() -> None:
    assert usgs_topo.extract_publication_date(_product("a", "1965-06-01")) == date(1965, 1, 1)


@pytest.mark.parametrize("pub_date", ["", "n/a", "unknown", "19"])
def test_publication_date_is_none_when_unparseable(pub_date: str) -> None:
    """No invented year. This used to return date(1900, 1, 1)."""
    assert usgs_topo.extract_publication_date(_product("a", pub_date)) is None


def test_publication_date_is_none_when_absent() -> None:
    assert usgs_topo.extract_publication_date({"sourceId": "a"}) is None


# ── Source id ────────────────────────────────────────────────────────────────


def test_source_id_is_read_as_text() -> None:
    assert usgs_topo.extract_source_id({"sourceId": "5e83a1f4"}) == "5e83a1f4"


@pytest.mark.parametrize("product", [{}, {"sourceId": None}, {"sourceId": ""}])
def test_a_product_with_no_source_id_has_an_empty_one(product: dict[str, Any]) -> None:
    """NV-62. Delete-the-fix: the `is None` test in `extract_source_id`. A null
    id came back as the text "None"."""
    assert usgs_topo.extract_source_id(product) == ""


# ── Selection: only a sheet that contains the parcel (NV-05) ────────────────

_LAT, _LNG = 39.5, -104.5
_OVER = (-104.5625, 39.4375, -104.4375, 39.5625)
_NEXT_DOOR = (-104.4375, 39.4375, -104.3125, 39.5625)


def _sheet(
    source_id: str,
    pub_date: str,
    bounds: tuple[float, float, float, float] | None,
    extent: str = "7.5 x 7.5 minute",
) -> dict[str, Any]:
    sheet = _product(source_id, pub_date) | {"extent": extent}
    if bounds is not None:
        sheet["boundingBox"] = dict(zip(("minX", "minY", "maxX", "maxY"), bounds, strict=True))
    return sheet


def _selected_ids(items: list[dict[str, Any]]) -> list[str]:
    return [str(i["sourceId"]) for i in usgs_topo.select_topo_items(items, _LAT, _LNG)]


def test_the_sheet_over_the_parcel_beats_a_finer_sheet_next_door() -> None:
    """Delete-the-fix: `sheet_contains_point` in `select_topo_items`. Ranked on
    detail and date alone, the 7.5-minute neighbour wins the decade."""
    items = [
        _sheet("next-door", "1955-01-01", _NEXT_DOOR),
        _sheet("over", "1957-01-01", _OVER, extent="15 x 15 minute"),
    ]

    assert _selected_ids(items) == ["over"]


def test_a_decade_with_no_sheet_over_the_parcel_selects_nothing() -> None:
    items = [
        _sheet("next-door-1955", "1955-01-01", _NEXT_DOOR),
        _sheet("over-1963", "1963-01-01", _OVER),
    ]

    assert _selected_ids(items) == ["over-1963"]


def test_a_parcel_on_the_sheet_edge_is_on_the_sheet() -> None:
    """Two quads share the edge a parcel sits on; neither is the wrong map."""
    west, south, east, north = _OVER
    on_the_edge = (_LNG, south, east, north)

    assert _selected_ids([_sheet("edge", "1955-01-01", on_the_edge)]) == ["edge"]


@pytest.mark.parametrize(
    "bounding_box", [None, {}, {"minX": "west", "minY": 39.0, "maxX": -104.0, "maxY": 40.0}]
)
def test_a_sheet_with_no_readable_extent_is_not_selected(bounding_box: object) -> None:
    sheet = _sheet("no-extent", "1955-01-01", None)
    if bounding_box is not None:
        sheet["boundingBox"] = bounding_box

    assert _selected_ids([sheet]) == []


def test_the_sheets_turned_away_are_named_by_decade() -> None:
    """Delete-the-fix for the reconcile's evidence: these ids are what lets a
    run remove a wrong card already stored."""
    items = [
        _sheet("next-door-1955", "1955-01-01", _NEXT_DOOR),
        _sheet("next-door-1958", "1958-01-01", _NEXT_DOOR),
        _sheet("over-1957", "1957-01-01", _OVER),
        _sheet("next-door-1963", "1963-01-01", _NEXT_DOOR),
        _sheet("", "1971-01-01", _NEXT_DOOR),
        _sheet("no-year", "", _NEXT_DOOR),
    ]

    assert usgs_topo.sheets_not_containing_point(items, _LAT, _LNG) == {
        "1950s": {"next-door-1955", "next-door-1958"},
        "1960s": {"next-door-1963"},
    }


# ── Cap-hit warning ──────────────────────────────────────────────────────────


def _mock_client(items: list[dict[str, Any]]) -> MagicMock:
    resp = MagicMock()
    resp.json.return_value = {"items": items}
    resp.raise_for_status = MagicMock()
    client = MagicMock()
    client.get = AsyncMock(return_value=resp)
    return client


async def _search_returning(items: list[dict[str, Any]], max_items: int) -> None:
    with patch.object(usgs_topo, "_get_tnm_client", return_value=_mock_client(items)):
        await usgs_topo.search_usgs_topo((-105, 39, -104, 40), max_items=max_items)


@pytest.mark.asyncio
async def test_warns_when_tnm_returns_exactly_its_cap(
    caplog: pytest.LogCaptureFixture,
) -> None:
    items = [_product(f"s{i}", "1965-01-01") for i in range(10)]
    with caplog.at_level(logging.WARNING, logger="app.services.usgs_topo"):
        await _search_returning(items, 10)

    assert "TNM query hit its row cap" in caplog.text
    record = next(r for r in caplog.records if "hit its row cap" in r.getMessage())
    assert record.cap == 10  # type: ignore[attr-defined]  # structlog-style extra
    assert record.resource == "Historical Topographic Maps"  # type: ignore[attr-defined]  # ditto


@pytest.mark.asyncio
async def test_no_warning_below_the_cap(caplog: pytest.LogCaptureFixture) -> None:
    items = [_product(f"s{i}", "1965-01-01") for i in range(9)]
    with caplog.at_level(logging.WARNING, logger="app.services.usgs_topo"):
        await _search_returning(items, 10)

    assert "hit its row cap" not in caplog.text


@pytest.mark.asyncio
async def test_cap_check_counts_raw_products_not_geotiff_survivors(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The GeoTIFF filter runs after the cap; truncation happens upstream of it,
    so a full page whose products mostly lack a GeoTIFF is still truncated."""
    items = [_product(f"s{i}", "1965-01-01") for i in range(3)]
    items += [{"sourceId": f"n{i}", "publicationDate": "1965-01-01"} for i in range(7)]
    with caplog.at_level(logging.WARNING, logger="app.services.usgs_topo"):
        await _search_returning(items, 10)

    assert "TNM query hit its row cap" in caplog.text


# ── Asking again after a gateway timeout (SA-13, CA-12) ──────────────────────

_REQUEST = httpx.Request("GET", usgs_topo.TNM_API_URL)


def _answer(status: int, items: list[dict[str, Any]] | None = None) -> httpx.Response:
    return httpx.Response(status, json={"items": items or []}, request=_REQUEST)


@pytest.fixture
def no_waiting() -> Iterator[AsyncMock]:
    with patch.object(usgs_topo.asyncio, "sleep", new_callable=AsyncMock) as sleep:
        yield sleep


async def _search_through(answers: list[Any]) -> tuple[usgs_topo.TopoSearchResult, MagicMock]:
    client = MagicMock()
    client.get = AsyncMock(side_effect=answers)
    with patch.object(usgs_topo, "_get_tnm_client", return_value=client):
        return await usgs_topo.search_usgs_topo_products((-105, 39, -104, 40)), client


@pytest.mark.asyncio
async def test_a_gateway_timeout_is_asked_again(no_waiting: AsyncMock) -> None:
    """Delete-the-fix: `_get_with_retry`, back to one `client.get`. The 504 is
    the one TNM's gateway sent on 2026-12-26; the same query then answered."""
    sheet = _sheet("over", "1955-01-01", _OVER)

    result, client = await _search_through([_answer(504), _answer(504), _answer(200, [sheet])])

    assert [i["sourceId"] for i in result.items] == ["over"]
    assert client.get.await_count == 3


@pytest.mark.asyncio
async def test_a_read_timeout_is_asked_again(no_waiting: AsyncMock) -> None:
    result, client = await _search_through([httpx.ReadTimeout("slow"), _answer(200)])

    assert result.items == []
    assert client.get.await_count == 2


@pytest.mark.asyncio
async def test_a_search_that_never_answers_fails_and_is_not_empty(
    no_waiting: AsyncMock,
) -> None:
    """Four attempts, then the failure the caller records. Not "no maps"."""
    with pytest.raises(httpx.HTTPStatusError) as raised:
        await _search_through([_answer(504)] * 5)

    assert raised.value.response.status_code == 504
    assert no_waiting.await_count == 3


@pytest.mark.asyncio
async def test_a_refusal_is_not_asked_again(no_waiting: AsyncMock) -> None:
    """A 4xx is an answer about the request. Asking again changes nothing."""
    client = MagicMock()
    client.get = AsyncMock(side_effect=[_answer(400), _answer(200)])
    with (
        patch.object(usgs_topo, "_get_tnm_client", return_value=client),
        pytest.raises(httpx.HTTPStatusError),
    ):
        await usgs_topo.search_usgs_topo_products((-105, 39, -104, 40))

    assert client.get.await_count == 1


@pytest.mark.asyncio
async def test_no_attempt_starts_once_the_time_budget_is_spent(no_waiting: AsyncMock) -> None:
    """Each attempt here takes 60 s, so the second is the last."""
    clock = iter(range(0, 6000, 60))
    with (
        patch.object(usgs_topo.time, "monotonic", side_effect=lambda: next(clock)),
        pytest.raises(httpx.HTTPStatusError),
    ):
        await _search_through([_answer(504)] * 5)

    assert no_waiting.await_count == 1
