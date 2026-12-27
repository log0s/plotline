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


# ── Paging the search, and checking it against TNM's own count (TA-1) ───────
#
# The shape is the one TNM sent on 2026-12-27: ``total`` is the box's count on
# every page, and ``errors`` is an empty list on a real answer.

_BOX = (-105.0, 39.0, -104.0, 40.0)
_REQUEST = httpx.Request("GET", usgs_topo.TNM_API_URL)


def _tnm(
    items: list[dict[str, Any]],
    total: int | None,
    errors: list[str] | None = None,
) -> httpx.Response:
    body: dict[str, Any] = {"items": items, "errors": errors or [], "messages": []}
    if total is not None:
        body["total"] = total
    return httpx.Response(200, json=body, request=_REQUEST)


def _box_of(count: int) -> list[dict[str, Any]]:
    return [_product(f"s{i:03d}", "1965-01-01") for i in range(count)]


async def _search_pages(
    pages: list[Any], *, page_size: int = 10, max_pages: int = 5
) -> tuple[usgs_topo.TopoSearchResult, list[dict[str, Any]]]:
    """Run one search against these answers. Returns it and each request's params."""
    client = MagicMock()
    client.get = AsyncMock(side_effect=pages)
    with patch.object(usgs_topo, "_get_tnm_client", return_value=client):
        result = await usgs_topo.search_usgs_topo_products(_BOX, page_size, max_pages)
    return result, [call.kwargs["params"] for call in client.get.await_args_list]


@pytest.mark.asyncio
async def test_a_box_under_one_page_is_one_request_and_whole() -> None:
    result, asked = await _search_pages([_tnm(_box_of(9), 9)])

    assert (len(result.items), result.products, result.truncated) == (9, 9, False)
    # The request this client has always made: no offset.
    assert asked == [
        {
            "datasets": "Historical Topographic Maps",
            "bbox": "-105.0,39.0,-104.0,40.0",
            "max": 10,
            "outputFormat": "JSON",
        }
    ]


@pytest.mark.asyncio
async def test_a_box_of_more_than_one_page_is_read_to_its_end() -> None:
    """Delete-the-fix: one page, and the 15 past the first are never read."""
    box = _box_of(25)

    result, asked = await _search_pages(
        [_tnm(box[:10], 25), _tnm(box[10:20], 25), _tnm(box[20:], 25)]
    )

    assert [i["sourceId"] for i in result.items] == [p["sourceId"] for p in box]
    assert (result.products, result.truncated) == (25, False)
    assert [params.get("offset") for params in asked] == [None, 10, 20]


@pytest.mark.asyncio
async def test_a_box_that_ends_on_a_page_boundary_asks_no_further() -> None:
    box = _box_of(20)

    result, asked = await _search_pages([_tnm(box[:10], 20), _tnm(box[10:], 20)])

    assert (result.products, result.truncated, len(asked)) == (20, False, 2)


@pytest.mark.asyncio
async def test_a_box_past_the_page_bound_is_cut_and_says_so(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The bound is not a way to call a cut answer whole."""
    box = _box_of(60)
    pages = [_tnm(box[i : i + 10], 60) for i in range(0, 60, 10)]

    with caplog.at_level(logging.WARNING, logger="app.services.usgs_topo"):
        result, asked = await _search_pages(pages, max_pages=5)

    assert (result.products, result.truncated, len(asked)) == (50, True, 5)
    record = next(r for r in caplog.records if "TNM answer is cut" in r.getMessage())
    assert (record.read, record.total) == (50, 60)  # type: ignore[attr-defined]  # logging extras
    assert record.resource == "Historical Topographic Maps"  # type: ignore[attr-defined]  # ditto


@pytest.mark.asyncio
async def test_pages_that_shifted_between_requests_are_cut_not_whole() -> None:
    """Titles repeat, so the order is not total. A product read on both pages
    means another was on neither.

    Delete-the-fix: count rows read instead of products, and 20 of 20 is whole.
    """
    box = _box_of(20)
    shifted = [box[9], *box[11:]]

    result, _ = await _search_pages([_tnm(box[:10], 20), _tnm(shifted, 20)])

    assert result.products == 19
    assert result.truncated is True
    assert len({i["sourceId"] for i in result.items}) == 19


@pytest.mark.asyncio
async def test_the_cut_check_counts_products_not_geotiff_survivors() -> None:
    """The GeoTIFF filter runs after the count, so a box whose products mostly
    lack a GeoTIFF is still read whole, and is still cut past the bound."""
    box = _box_of(3) + [{"sourceId": f"n{i}", "publicationDate": "1965-01-01"} for i in range(17)]

    whole, _ = await _search_pages([_tnm(box[:10], 20), _tnm(box[10:], 20)])
    cut, _ = await _search_pages([_tnm(box[:10], 20), _tnm(box[10:], 20)], max_pages=1)

    assert (len(whole.items), whole.products, whole.truncated) == (3, 20, False)
    assert (len(cut.items), cut.products, cut.truncated) == (3, 10, True)


@pytest.mark.asyncio
async def test_an_answer_with_no_total_falls_back_to_the_full_page_rule() -> None:
    """What this client did before it read ``total``: a full last page may
    not be the last."""
    box = _box_of(25)

    whole, asked = await _search_pages(
        [_tnm(box[:10], None), _tnm(box[10:20], None), _tnm(box[20:], None)]
    )
    cut, _ = await _search_pages([_tnm(box[:10], None), _tnm(box[10:20], None)], max_pages=2)

    assert (whole.products, whole.truncated, len(asked)) == (25, False, 3)
    assert (cut.products, cut.truncated) == (20, True)


@pytest.mark.asyncio
async def test_a_page_that_fails_fails_the_search_not_a_smaller_one() -> None:
    box = _box_of(25)
    refused = httpx.Response(400, json={}, request=_REQUEST)

    with pytest.raises(httpx.HTTPStatusError):
        await _search_pages([_tnm(box[:10], 25), refused])


# ── A 200 that is not an answer (TA-7) ───────────────────────────────────────


@pytest.mark.asyncio
async def test_a_true_empty_answer_is_zero_products_and_is_logged_whole(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Complete with zero. What it means is the caller's to decide, and the
    body is in the log for whoever has to settle the next one."""
    with caplog.at_level(logging.WARNING, logger="app.services.usgs_topo"):
        result, asked = await _search_pages([_tnm([], 0)])

    assert (result.items, result.products, result.truncated) == ([], 0, False)
    assert len(asked) == 1
    record = next(r for r in caplog.records if "no products" in r.getMessage())
    assert record.total == 0  # type: ignore[attr-defined]  # logging extras
    assert '"items":[]' in record.body.replace(" ", "")  # type: ignore[attr-defined]  # ditto


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answer",
    [
        _tnm([], 0, errors=["ScienceBase did not respond"]),
        _tnm(_box_of(2), 2, errors=["partial result"]),
        httpx.Response(200, json={"message": "Endpoint request timed out"}, request=_REQUEST),
        httpx.Response(200, json={"total": 3, "items": None}, request=_REQUEST),
        httpx.Response(200, json=["not", "an", "object"], request=_REQUEST),
    ],
    ids=["errors, no items", "errors beside items", "no item list", "null items", "not an object"],
)
async def test_an_answer_that_carries_an_error_or_no_items_is_a_failure(
    answer: httpx.Response, caplog: pytest.LogCaptureFixture
) -> None:
    """Delete-the-fix: ``data.get("items", [])`` again, and four of these are
    "no maps here" and one is a whole answer with an error in it."""
    with (
        caplog.at_level(logging.ERROR, logger="app.services.usgs_topo"),
        pytest.raises(usgs_topo.TopoSearchError),
    ):
        await _search_pages([answer])

    record = next(r for r in caplog.records if "not a search result" in r.getMessage())
    assert record.body == answer.text[:1000]  # type: ignore[attr-defined]  # logging extras


@pytest.mark.asyncio
async def test_a_total_with_no_products_sent_is_a_failure() -> None:
    with pytest.raises(usgs_topo.TopoSearchError, match="holds 20 products and sent none"):
        await _search_pages([_tnm([], 20)])


# ── Asking again after a gateway timeout (SA-13, CA-12) ──────────────────────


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


# ── Asking again after TNM's faulty 200 (STATUS.md TA-7) ─────────────────────
#
# Three states: the fault clears and the answer is whole; it never clears and
# the search fails; a true empty answer is an answer and is asked once.

# The body the worker logged at 2026-12-27T06:23:22Z, whole.
_FAULTY_BODY = {
    "error": "Expecting value: line 1 column 1 (char 0)",
    "showToast": True,
    "toastMessage": "Expecting value: line 1 column 1 (char 0)",
    "toastType": "warning",
}


def _faulty() -> httpx.Response:
    return httpx.Response(200, json=_FAULTY_BODY, request=_REQUEST)


@pytest.mark.asyncio
async def test_a_faulty_200_is_asked_again_and_the_answer_is_whole(no_waiting: AsyncMock) -> None:
    """Delete-the-fix: drop ``_is_faulty_answer`` from ``_get_with_retry`` and
    the first body fails the search, as it failed production's on 2026-12-27."""
    sheet = _sheet("over", "1955-01-01", _OVER)

    result, client = await _search_through([_faulty(), _faulty(), _tnm([sheet], 1)])

    assert [i["sourceId"] for i in result.items] == ["over"]
    assert result.truncated is False
    assert client.get.await_count == 3
    assert no_waiting.await_count == 2


@pytest.mark.asyncio
async def test_a_faulty_200_that_never_clears_fails_and_is_logged(
    no_waiting: AsyncMock, caplog: pytest.LogCaptureFixture
) -> None:
    """Four attempts, as for a 504, then the failure. Never "no maps here"."""
    client = MagicMock()
    client.get = AsyncMock(side_effect=[_faulty() for _ in range(6)])
    with (
        patch.object(usgs_topo, "_get_tnm_client", return_value=client),
        caplog.at_level(logging.ERROR, logger="app.services.usgs_topo"),
        pytest.raises(usgs_topo.TopoSearchError, match="no item list"),
    ):
        await usgs_topo.search_usgs_topo_products((-105, 39, -104, 40))

    assert client.get.await_count == 4
    record = next(r for r in caplog.records if "not a search result" in r.getMessage())
    assert "Expecting value" in record.body  # type: ignore[attr-defined]  # logging extras


@pytest.mark.asyncio
async def test_a_faulty_200_is_asked_again_inside_the_same_budget(no_waiting: AsyncMock) -> None:
    """Each attempt here takes 60 s, so the second is the last, as for a 504."""
    clock = iter(range(0, 6000, 60))
    client = MagicMock()
    client.get = AsyncMock(side_effect=[_faulty() for _ in range(6)])
    with (
        patch.object(usgs_topo.time, "monotonic", side_effect=lambda: next(clock)),
        patch.object(usgs_topo, "_get_tnm_client", return_value=client),
        pytest.raises(usgs_topo.TopoSearchError),
    ):
        await usgs_topo.search_usgs_topo_products((-105, 39, -104, 40))

    assert client.get.await_count == 2
    assert no_waiting.await_count == 1


@pytest.mark.asyncio
async def test_a_gateway_timeout_and_a_faulty_200_share_the_attempts(no_waiting: AsyncMock) -> None:
    with pytest.raises(usgs_topo.TopoSearchError):
        await _search_through([_answer(504), _faulty(), _answer(504), _faulty(), _tnm([], 0)])

    assert no_waiting.await_count == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("answer", "fails"),
    [
        (_tnm([], 0), False),
        (
            httpx.Response(200, json={"message": "Endpoint request timed out"}, request=_REQUEST),
            True,
        ),
        (
            httpx.Response(200, json={"error": "x", "total": 0, "items": []}, request=_REQUEST),
            False,
        ),
    ],
    ids=["a true empty answer", "a body with no error key", "an error beside an item list"],
)
async def test_only_the_faulty_shape_is_asked_again(
    no_waiting: AsyncMock, answer: httpx.Response, fails: bool
) -> None:
    """A 200 that is an answer, or some other shape, is read as it stands: once."""
    client = MagicMock()
    client.get = AsyncMock(side_effect=[answer, _tnm(_box_of(3), 3)])
    with patch.object(usgs_topo, "_get_tnm_client", return_value=client):
        if fails:
            with pytest.raises(usgs_topo.TopoSearchError):
                await usgs_topo.search_usgs_topo_products((-105, 39, -104, 40))
        else:
            result = await usgs_topo.search_usgs_topo_products((-105, 39, -104, 40))
            assert result.products == 0

    assert client.get.await_count == 1
    no_waiting.assert_not_awaited()
