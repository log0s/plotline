"""Tests for Census API client, FIPS parsing, demographics service, and endpoint."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.services.census import (
    _ACS5_VARIABLES,
    CensusApiError,
    CensusFetcher,
    CensusMissingKeyError,
    _parse_response,
    _to_number,
    parse_tract_fips,
)
from app.services.demographics import (
    CensusSnapshotRow,
    compute_subtitles,
    get_census_snapshots,
    upsert_census_snapshot,
)

# ── FIPS parsing ──────────────────────────────────────────────────────────────


class TestParseTractFips:
    def test_valid_fips(self) -> None:
        state, county, tract = parse_tract_fips("08031006202")
        assert state == "08"
        assert county == "031"
        assert tract == "006202"

    def test_different_fips(self) -> None:
        state, county, tract = parse_tract_fips("36061002300")
        assert state == "36"
        assert county == "061"
        assert tract == "002300"

    def test_invalid_length(self) -> None:
        with pytest.raises(ValueError, match="11-character"):
            parse_tract_fips("0803100")

    def test_empty_string(self) -> None:
        with pytest.raises(ValueError, match="11-character"):
            parse_tract_fips("")


# ── Census API response parsing ───────────────────────────────────────────────


class TestParseResponse:
    def test_normal_response(self) -> None:
        data = [
            ["B01003_001E", "B19013_001E", "state", "county", "tract"],
            ["4523", "52340", "08", "031", "006202"],
        ]
        result = _parse_response(data)
        assert result == {"B01003_001E": 4523, "B19013_001E": 52340}

    def test_empty_response(self) -> None:
        assert _parse_response([]) == {}
        assert _parse_response([["header"]]) == {}

    def test_excludes_geography_fields(self) -> None:
        data = [
            ["B01003_001E", "state", "county", "tract"],
            ["1000", "08", "031", "006202"],
        ]
        result = _parse_response(data)
        assert "state" not in result
        assert "county" not in result
        assert "tract" not in result
        assert result["B01003_001E"] == 1000


class TestToNumber:
    def test_integer(self) -> None:
        assert _to_number("4523") == 4523

    def test_float(self) -> None:
        assert _to_number("34.2") == 34.2

    def test_not_available_sentinel(self) -> None:
        assert _to_number("-666666666") is None

    def test_other_acs_annotation_values(self) -> None:
        # ACS uses several large negative annotation values, not just one.
        assert _to_number("-999999999") is None
        assert _to_number("-888888888") is None
        assert _to_number("-555555555") is None
        assert _to_number("-222222222") is None
        assert _to_number("-666666666.0") is None

    def test_none(self) -> None:
        assert _to_number(None) is None

    def test_empty_string(self) -> None:
        assert _to_number("") is None

    def test_non_numeric(self) -> None:
        assert _to_number("N/A") is None


# ── CensusFetcher ─────────────────────────────────────────────────────────────

# Captured verbatim from the live API: 2023 ACS5, tract 36061007600.
# Internally consistent the way real responses are — owner + renter ==
# occupied (345 + 1080 == 1425) and occupied + vacant == total
# (1425 + 201 == 1626) — which hand-built fixtures rarely are.
_LIVE_ACS5_2023 = {
    "B01003_001E": "2455",
    "B19013_001E": "164188",
    "B25077_001E": "2000001",
    "B25035_001E": "1938",
    "B25001_001E": "1626",
    "B25002_003E": "201",
    "B25003_001E": "1425",
    "B25003_002E": "345",
    "B25003_003E": "1080",
    "B01002_001E": "34.4",
    "B25064_001E": "2840",
}


def _acs5_api_response(overrides: dict[str, str] | None = None) -> list[list[str]]:
    """Build a response covering exactly the variables we currently request.

    The header is driven off _ACS5_VARIABLES so the fixture cannot drift from
    the real request the way a hardcoded header row can, and it is checked
    against _LIVE_ACS5_2023 — a fixed capture of a real response, and the only
    thing here that is *not* derived from _ACS5_VARIABLES. Comparing the two
    is what makes a variable added to or dropped from the request fail: a
    check of _ACS5_VARIABLES against itself would pass either way.

    Both directions are hard failures, including additions: there is no
    honest value to invent for a new variable, so a new one must be captured
    from the live API before these tests can pass.

    `overrides` replaces the captured value for a variable (e.g. with an
    unavailable-data sentinel).
    """
    overrides = overrides or {}
    stale = [v for v in overrides if v not in _ACS5_VARIABLES]
    assert not stale, f"Override for variable we no longer request: {stale}"

    variables = list(_ACS5_VARIABLES.keys())
    missing = [v for v in variables if v not in _LIVE_ACS5_2023]
    dropped = [v for v in _LIVE_ACS5_2023 if v not in _ACS5_VARIABLES]
    assert not missing, f"Requested but not captured: {missing}; capture from the live API"
    assert not dropped, (
        f"Captured but no longer requested: {dropped}; "
        "drop it from _LIVE_ACS5_2023 if the removal was intended"
    )

    values = {**_LIVE_ACS5_2023, **overrides}
    return [
        [*variables, "state", "county", "tract"],
        [*(values[v] for v in variables), "36", "061", "007600"],
    ]


class TestCensusFetcher:
    @pytest.mark.asyncio
    async def test_fetch_acs5_success(self) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = _acs5_api_response()

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        result = await fetcher.fetch_acs5(2023, "36", "061", "007600")

        # Every requested variable survives the round trip — a sampled
        # assertion would miss one silently dropped by _normalize. The
        # request itself is pinned against the live capture in the helper.
        assert set(result) == set(_ACS5_VARIABLES.values())

        assert result["total_population"] == 2455
        assert result["median_household_income"] == 164188
        assert result["median_home_value"] == 2000001
        assert result["median_age"] == 34.4
        assert result["median_gross_rent"] == 2840

    @pytest.mark.asyncio
    async def test_fetch_decennial_2020(self) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["P1_001N", "H1_001N", "state", "county", "tract"],
            ["5200", "2100", "08", "031", "006202"],
        ]

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        result = await fetcher.fetch_decennial(2020, "08", "031", "006202")
        assert result["total_population"] == 5200
        assert result["total_housing_units"] == 2100

    @pytest.mark.asyncio
    async def test_fetch_decennial_2000_variable_names(self) -> None:
        """2000 uses P001001/H001001 instead of 2020's P1_001N/H1_001N."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["P001001", "H001001", "state", "county", "tract"],
            ["2841", "1205", "08", "031", "006202"],
        ]

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        result = await fetcher.fetch_decennial(2000, "08", "031", "006202")
        assert result["total_population"] == 2841
        assert result["total_housing_units"] == 1205

    @pytest.mark.asyncio
    async def test_fetch_returns_empty_on_204(self) -> None:
        """204 = tract doesn't exist in this vintage. Should return empty dict."""
        mock_response = MagicMock()
        mock_response.status_code = 204

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        result = await fetcher.fetch_acs5(2009, "08", "031", "999999")
        assert result == {}

    @pytest.mark.asyncio
    async def test_fetch_raises_on_404(self) -> None:
        """Delete-the-fix: `raise CensusHttpStatusError(...)` in `_request`.

        404 means the URL does not resolve — it is not a tract with no data.
        Reverting to the old `if resp.status_code in (204, 404): return None`
        makes this return `{}`, which is exactly the collapse that recorded
        `1990/dec/sf1`'s dead endpoint as `absent`/`api_no_data` on every
        parcel in the fleet.
        """
        from app.services.census import CensusHttpStatusError

        mock_response = MagicMock()
        mock_response.status_code = 404

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        with pytest.raises(CensusHttpStatusError) as caught:
            await fetcher.fetch_decennial(2000, "08", "031", "999999")

        assert caught.value.status_code == 404
        assert caught.value.path == "/2000/dec/sf1"
        # The key lives in the query string and must never ride along.
        assert "key" not in str(caught.value)

    @pytest.mark.asyncio
    async def test_fetch_decennial_unsupported_year(self) -> None:
        """Year without config should return empty dict."""
        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        result = await fetcher.fetch_decennial(1980, "08", "031", "006202")
        assert result == {}
        fetcher.client.get.assert_not_called()

    @pytest.mark.asyncio
    async def test_request_raises_on_http_error(self) -> None:
        """Network errors in _request should raise CensusApiError — after retries."""
        from app.services.census import CensusApiError

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(side_effect=httpx.ConnectError("refused"))

        with (
            patch("app.services.census.asyncio.sleep", new_callable=AsyncMock),
            pytest.raises(CensusApiError, match="HTTP error"),
        ):
            await fetcher.fetch_acs5(2023, "08", "031", "006202")

    @pytest.mark.asyncio
    async def test_request_raises_on_unexpected_status(self) -> None:
        """A non-200, non-204 response raises, carrying status and dataset."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.headers = {}

        fetcher = CensusFetcher(api_key="secret-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        with (
            patch("app.services.census.asyncio.sleep", new_callable=AsyncMock),
            pytest.raises(CensusApiError, match="500") as caught,
        ):
            await fetcher.fetch_acs5(2023, "08", "031", "006202")

        # The dataset path, so a ledger `detail` names the URL that failed —
        # and never the query string, where the key is.
        assert "/2023/acs/acs5" in str(caught.value)
        assert "secret-key" not in str(caught.value)

    @pytest.mark.asyncio
    async def test_timeout_then_200_recovers_the_year(self) -> None:
        """N2: one read timeout no longer costs the parcel a census year.

        Delete-the-fix: drop ``httpx.ReadTimeout`` from
        ``_RETRYABLE_TRANSPORT`` and the first timeout raises, which is
        exactly M4 occurrence 3 — four ReadTimeouts against api.census.gov,
        none of them retried, two years lost off one Maricopa parcel.
        """
        ok = MagicMock()
        ok.status_code = 200
        ok.headers = {}
        ok.json = MagicMock(return_value=[["P1_001N", "H1_001N"], ["4200", "1700"]])

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(side_effect=[httpx.ReadTimeout("timed out"), ok])

        with patch("app.services.census.asyncio.sleep", new_callable=AsyncMock) as sleep:
            result = await fetcher.fetch_decennial(2020, "04", "013", "610500")

        assert result["total_population"] == 4200
        assert fetcher.client.get.await_count == 2
        assert sleep.await_count == 1

    @pytest.mark.asyncio
    async def test_three_timeouts_raise_as_read_timeout_for_the_ledger(self) -> None:
        """The Crawford shape: exhausted retries are a failure, with the cause intact.

        ``_census_failure_reason`` reads the transport type off ``__cause__``,
        so the ledger records ``failed``/``read_timeout`` rather than ``other``
        — and never ``absent``, which is what a swallowed error would look
        like to a heal.
        """
        from app.services.census import _RETRY_ATTEMPTS, CensusApiError
        from app.tasks.timeline import _census_failure_reason

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(side_effect=httpx.ReadTimeout("timed out"))

        with (
            patch("app.services.census.asyncio.sleep", new_callable=AsyncMock),
            pytest.raises(CensusApiError) as caught,
        ):
            await fetcher.fetch_acs5(2021, "04", "013", "610500")

        assert fetcher.client.get.await_count == _RETRY_ATTEMPTS
        assert _census_failure_reason(caught.value) == "read_timeout"

    @pytest.mark.asyncio
    async def test_a_404_raises_once_with_no_retry(self) -> None:
        """404 is a settled answer — retrying it would spend the budget on it."""
        from app.services.census import CensusHttpStatusError

        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.headers = {}

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        with (
            patch("app.services.census.asyncio.sleep", new_callable=AsyncMock) as sleep,
            pytest.raises(CensusHttpStatusError),
        ):
            await fetcher.fetch_decennial(2000, "08", "031", "999999")

        assert fetcher.client.get.await_count == 1
        assert sleep.await_count == 0

    @pytest.mark.asyncio
    async def test_exhausted_5xx_keeps_its_status_for_the_ledger(self) -> None:
        """A 503 that never clears reaches the ledger as ``http_503``."""
        from app.services.census import _RETRY_ATTEMPTS, CensusHttpStatusError
        from app.tasks.timeline import _census_failure_reason

        mock_response = MagicMock()
        mock_response.status_code = 503
        mock_response.text = "Service Unavailable"
        mock_response.headers = {}

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        with (
            patch("app.services.census.asyncio.sleep", new_callable=AsyncMock),
            pytest.raises(CensusHttpStatusError) as caught,
        ):
            await fetcher.fetch_acs5(2023, "08", "031", "006202")

        assert fetcher.client.get.await_count == _RETRY_ATTEMPTS
        assert _census_failure_reason(caught.value) == "http_503"

    @pytest.mark.asyncio
    async def test_retry_honours_retry_after_and_jitters_upward(self) -> None:
        """A ``Retry-After`` is honoured, and never undercut by the jitter."""
        from app.services.census import _RETRY_JITTER_FRACTION

        throttled = MagicMock()
        throttled.status_code = 503
        throttled.text = ""
        throttled.headers = {"retry-after": "5"}
        ok = MagicMock()
        ok.status_code = 200
        ok.headers = {}
        ok.json = MagicMock(return_value=[["B01003_001E"], ["1234"]])

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(side_effect=[throttled, ok])

        with patch("app.services.census.asyncio.sleep", new_callable=AsyncMock) as sleep:
            result = await fetcher.fetch_acs5(2023, "08", "031", "006202")

        assert result["total_population"] == 1234
        slept = sleep.await_args_list[0].args[0]
        assert 5.0 <= slept <= 5.0 * (1.0 + _RETRY_JITTER_FRACTION)

    @pytest.mark.asyncio
    async def test_retry_budget_keeps_the_census_task_inside_its_time_limit(self) -> None:
        """The retry bound and the Celery limit it is sized against, in one place.

        Worst case is ``_RETRY_ATTEMPTS`` attempts of ``census_api_timeout``
        plus the backoff, over the 9 years the task fetches. If either number
        moves, this is where the arithmetic stops working.
        """
        from app.config import get_settings
        from app.services.census import (
            _RETRY_ATTEMPTS,
            _RETRY_BUDGET_S,
            ACS5_YEARS,
            DECENNIAL_YEARS,
        )
        from app.tasks.timeline import fetch_imagery_timeline

        per_attempt = get_settings().census_api_timeout
        worst_request = _RETRY_ATTEMPTS * per_attempt + _RETRY_BUDGET_S
        worst_task = worst_request * (len(DECENNIAL_YEARS) + len(ACS5_YEARS))

        assert worst_task < fetch_imagery_timeline.soft_time_limit

    @pytest.mark.asyncio
    async def test_decennial_2000_asks_for_the_four_character_tract(self) -> None:
        """Delete-the-fix: `_tract_for_dataset` on the 2000 config.

        `2000/dec/sf1` addresses a tract by its basic code plus a real
        suffix. A stored `002500` is tract 25 with no suffix, and the
        six-character form 204s — 80 of 186 parcels in the fleet. Reverting
        the trim sends `002500` and this test fails on the asked `for=`.
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json = MagicMock(return_value=[["P001001", "H001001"], ["1981", "988"]])

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        result = await fetcher.fetch_decennial(2000, "13", "121", "002500")

        assert result["total_population"] == 1981
        assert fetcher.client.get.await_args.kwargs["params"]["for"] == "tract:0025"

    @pytest.mark.asyncio
    async def test_decennial_2000_keeps_a_real_tract_suffix(self) -> None:
        """A suffixed tract is left alone.

        `009903` is tract 99.03. Trimming it would ask for tract 99 — a
        different, coarser geography — and label the answer with the
        parcel's tract. The 2000 vintage has no `009903`, and 204 is the
        correct outcome.
        """
        mock_response = MagicMock()
        mock_response.status_code = 204

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        assert await fetcher.fetch_decennial(2000, "36", "061", "009903") == {}
        assert fetcher.client.get.await_args.kwargs["params"]["for"] == "tract:009903"

    @pytest.mark.asyncio
    async def test_decennial_2010_pads_every_tract_to_six(self) -> None:
        """The trim is per-dataset: 2010 and 2020 use the six-character form."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json = MagicMock(return_value=[["P001001", "H001001"], ["2000", "900"]])

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        await fetcher.fetch_decennial(2010, "13", "121", "002500")
        assert fetcher.client.get.await_args.kwargs["params"]["for"] == "tract:002500"

    def test_1990_is_not_attempted(self) -> None:
        """There is no 1990 decennial dataset on api.census.gov.

        `data.json` lists `dec/*` at vintages 2000, 2010 and 2020 only, and
        `1990/dec/sf1` is a 404. Attempting it produced one impossible
        `absent` row per parcel per sweep. 1990 returns via the census
        tabular ingest (NHGIS / www2 download), not by re-adding a config.
        """
        from app.services.census import _DECENNIAL_CONFIGS, DECENNIAL_YEARS

        assert 1990 not in DECENNIAL_YEARS
        assert 1990 not in _DECENNIAL_CONFIGS
        assert DECENNIAL_YEARS == [2000, 2010, 2020]

    def test_readme_decennial_floor_matches_config(self) -> None:
        """README's stated Census coverage floor must track DECENNIAL_YEARS.

        Prevents a repeat of the "1990" copy drift: if the decennial floor
        ever moves, this fails until the README is updated too.
        """
        from pathlib import Path

        from app.services.census import DECENNIAL_YEARS

        readme = Path(__file__).resolve().parents[2] / "README.md"
        if not readme.exists():
            pytest.skip("README.md not mounted in this test environment")
        text = readme.read_text()
        floor = min(DECENNIAL_YEARS)

        assert f"Nationwide, {floor}–2023" in text
        for line in text.splitlines():
            if "1990" in line and "census" in line.lower():
                pytest.fail(f"README line names 1990 in a Census context: {line!r}")

    @pytest.mark.asyncio
    async def test_close_calls_aclose(self) -> None:
        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        await fetcher.close()
        fetcher.client.aclose.assert_called_once()

    @pytest.mark.asyncio
    async def test_init_without_key_raises(self) -> None:
        with pytest.raises(CensusMissingKeyError, match="CENSUS_API_KEY"):
            CensusFetcher()

    @pytest.mark.asyncio
    async def test_302_missing_key_redirect(self) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 302
        mock_response.headers = {
            "location": "https://api.census.gov/data/missing_key.html",
            "x-datawebapi-keyerror": "1",
        }

        fetcher = CensusFetcher(api_key="expired-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        with pytest.raises(CensusMissingKeyError, match="missing or invalid"):
            await fetcher.fetch_acs5(2023, "08", "031", "006202")

    @pytest.mark.asyncio
    async def test_sentinel_value_handled(self) -> None:
        """Census API returns -666666666 for unavailable data."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = _acs5_api_response(
            {
                "B19013_001E": "-666666666",
                "B25077_001E": "-666666666",
                "B25064_001E": "-666666666",
            }
        )

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        result = await fetcher.fetch_acs5(2009, "36", "061", "007600")

        # A sentinel nulls the value but must not drop the field, so the key
        # set still tracks _ACS5_VARIABLES exactly.
        assert set(result) == set(_ACS5_VARIABLES.values())

        assert result["total_population"] == 2455
        assert result["median_household_income"] is None
        assert result["median_home_value"] is None
        assert result["median_gross_rent"] is None
        assert result["median_year_built"] == 1938


# ── Housing pipeline (fetch → persist) ───────────────────────────────────────


class TestHousingPipeline:
    """The path HousingChart depends on: fetch_acs5 → upsert → persisted row."""

    @pytest.mark.asyncio
    async def test_acs5_row_satisfies_housing_chart_filter(self, db) -> None:
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point, census_tract_id) "
                "VALUES (:id, :addr, :lat, :lng, :pt, :tract)"
            ),
            {
                "id": parcel_id,
                "addr": "350 5th Ave",
                "lat": 40.748,
                "lng": -73.985,
                "pt": "POINT(-73.985 40.748)",
                "tract": "36061007600",
            },
        )
        db.commit()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = _acs5_api_response()

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(return_value=mock_response)

        data = await fetcher.fetch_acs5(2023, "36", "061", "007600")

        # The total-units variable must actually be on the wire — its absence
        # is what left every ACS row without a total.
        requested = fetcher.client.get.call_args.kwargs["params"]["get"]
        assert "B25001_001E" in requested

        pid = uuid.UUID(parcel_id)
        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="36061007600",
            dataset="acs5",
            year=2023,
            data=data,
            raw_data=data,
        )

        (row,) = get_census_snapshots(db, pid)

        # Exactly the combination HousingChart filters on.
        assert row.total_housing_units is not None
        assert row.owner_occupied_units is not None or row.renter_occupied_units is not None

        assert row.total_housing_units == 1626
        assert row.occupied_housing_units == 1425
        assert row.owner_occupied_units == 345
        assert row.renter_occupied_units == 1080

        # 201 vacant / 1626 total — previously uncomputable, so always NULL.
        assert row.vacancy_rate is not None
        assert abs(row.vacancy_rate - 0.1236) < 0.001

    @pytest.mark.asyncio
    async def test_unavailable_variable_drops_field_instead_of_year(self) -> None:
        """A vintage missing one variable must not cost us the whole year."""
        rejected = MagicMock()
        rejected.status_code = 400
        rejected.text = "error: unknown variable 'B25002_003E'"

        ok = MagicMock()
        ok.status_code = 200
        variables = [v for v in _ACS5_VARIABLES if v != "B25002_003E"]
        ok.json.return_value = [
            [*variables, "state", "county", "tract"],
            [*(_LIVE_ACS5_2023[v] for v in variables), "36", "061", "007600"],
        ]

        fetcher = CensusFetcher(api_key="test-key")
        fetcher.client = AsyncMock()
        fetcher.client.get = AsyncMock(side_effect=[rejected, ok])

        data = await fetcher.fetch_acs5(2009, "36", "061", "007600")

        assert "vacant_housing_units" not in data
        assert data["total_housing_units"] == 1626
        assert data["total_population"] == 2455

        retried = fetcher.client.get.call_args.kwargs["params"]["get"]
        assert "B25002_003E" not in retried

    def test_vacancy_rate_derived_when_vacant_count_absent(self, db) -> None:
        """Older vintages may lack B25002_003E; vacancy still derives."""
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point, census_tract_id) "
                "VALUES (:id, :addr, :lat, :lng, :pt, :tract)"
            ),
            {
                "id": parcel_id,
                "addr": "350 5th Ave",
                "lat": 40.748,
                "lng": -73.985,
                "pt": "POINT(-73.985 40.748)",
                "tract": "36061007600",
            },
        )
        db.commit()

        pid = uuid.UUID(parcel_id)
        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="36061007600",
            dataset="acs5",
            year=2009,
            data={
                "total_population": 2455,
                "total_housing_units": 1626,
                "occupied_housing_units": 1425,
                "owner_occupied_units": 345,
                "renter_occupied_units": 1080,
            },
        )

        (row,) = get_census_snapshots(db, pid)
        assert row.vacancy_rate is not None
        assert abs(row.vacancy_rate - 0.1236) < 0.001


# ── Demographics service (DB layer) ──────────────────────────────────────────


class TestDemographicsService:
    def test_vacancy_rate_computation(self, db) -> None:
        """Exercise the vacancy_rate formula in isolation.

        The input is deliberately not a shape the real pipeline can produce:
        occupied/total are set with no owner/renter split, purely to pin the
        (total - occupied) / total arithmetic. The real fetch → upsert path is
        covered by
        TestHousingPipeline::test_acs5_row_satisfies_housing_chart_filter.
        """
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point, census_tract_id) "
                "VALUES (:id, :addr, :lat, :lng, :pt, :tract)"
            ),
            {
                "id": parcel_id,
                "addr": "123 Main St",
                "lat": 39.7,
                "lng": -104.9,
                "pt": "POINT(-104.9 39.7)",
                "tract": "08031006202",
            },
        )
        db.commit()

        pid = uuid.UUID(parcel_id)
        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="08031006202",
            dataset="acs5",
            year=2023,
            data={
                "total_population": 4523,
                "median_household_income": 52340,
                "median_home_value": 215000,
                "occupied_housing_units": 1764,
                "total_housing_units": 1876,
            },
        )

        rows = get_census_snapshots(db, pid)
        assert len(rows) == 1
        assert rows[0].year == 2023
        assert rows[0].total_population == 4523
        assert rows[0].vacancy_rate is not None
        assert abs(rows[0].vacancy_rate - 0.0597) < 0.01

    def test_idempotent_upsert(self, db) -> None:
        """Running upsert twice with same (parcel, dataset, year) should not create duplicates."""
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point) "
                "VALUES (:id, :addr, :lat, :lng, :pt)"
            ),
            {
                "id": parcel_id,
                "addr": "456 Oak Ave",
                "lat": 39.7,
                "lng": -104.9,
                "pt": "POINT(-104.9 39.7)",
            },
        )
        db.commit()

        pid = uuid.UUID(parcel_id)
        data = {"total_population": 3000, "total_housing_units": 1200}

        upsert_census_snapshot(
            db, parcel_id=pid, tract_fips="08031006202", dataset="decennial", year=2020, data=data
        )
        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="08031006202",
            dataset="decennial",
            year=2020,
            data={"total_population": 3100, "total_housing_units": 1250},
        )

        rows = get_census_snapshots(db, pid)
        assert len(rows) == 1
        assert rows[0].total_population == 3100  # Updated, not duplicated
        assert rows[0].tract_fips == "08031006202"

    def test_upsert_relabels_when_tract_changes(self, db) -> None:
        """A re-run resolving a different ancestor tract relabels the row it refreshes."""
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point) "
                "VALUES (:id, :addr, :lat, :lng, :pt)"
            ),
            {
                "id": parcel_id,
                "addr": "789 Elm St",
                "lat": 38.9,
                "lng": -77.0,
                "pt": "POINT(-77.0 38.9)",
            },
        )
        db.commit()

        pid = uuid.UUID(parcel_id)

        # First write lands on the current (2020) tract.
        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="11001006202",
            dataset="acs5",
            year=2015,
            data={"total_population": 3000},
        )
        # Re-run resolves the 2010-vintage ancestor for the same year.
        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="11001980000",
            dataset="acs5",
            year=2015,
            data={"total_population": 2750},
        )

        rows = get_census_snapshots(db, pid)
        assert len(rows) == 1
        assert rows[0].tract_fips == "11001980000"
        assert rows[0].total_population == 2750

    def _updated_at(self, db, parcel_id: uuid.UUID) -> str:
        from sqlalchemy import text

        row = db.execute(
            text(
                "SELECT updated_at FROM census_snapshots "
                "WHERE parcel_id = :pid AND dataset = 'decennial' AND year = 2020"
            ),
            {"pid": str(parcel_id)},
        ).first()
        assert row is not None
        return row[0]

    def test_upsert_bumps_updated_at_on_changed_values(self, db) -> None:
        """Y8: a heal that changes a stored value must be provable — the row's
        updated_at has to move, not just its values."""
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point) "
                "VALUES (:id, 'x', 39.7, -104.9, 'POINT(-104.9 39.7)')"
            ),
            {"id": parcel_id},
        )
        db.commit()
        pid = uuid.UUID(parcel_id)

        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="08031006202",
            dataset="decennial",
            year=2020,
            data={"total_population": 3000},
        )
        first = self._updated_at(db, pid)

        upsert_census_snapshot(
            db,
            parcel_id=pid,
            tract_fips="08031006202",
            dataset="decennial",
            year=2020,
            data={"total_population": 3100},
        )
        second = self._updated_at(db, pid)

        assert second != first

    def test_upsert_bumps_updated_at_even_when_values_are_identical(self, db) -> None:
        """Pinned, not incidental: DO UPDATE always writes updated_at, so an
        idempotent re-run that resolves to the same numbers still proves it
        ran — that is the whole point of the column over a value diff."""
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point) "
                "VALUES (:id, 'x', 39.7, -104.9, 'POINT(-104.9 39.7)')"
            ),
            {"id": parcel_id},
        )
        db.commit()
        pid = uuid.UUID(parcel_id)
        data = {"total_population": 3000}

        upsert_census_snapshot(
            db, parcel_id=pid, tract_fips="08031006202", dataset="decennial", year=2020, data=data
        )
        first = self._updated_at(db, pid)

        upsert_census_snapshot(
            db, parcel_id=pid, tract_fips="08031006202", dataset="decennial", year=2020, data=data
        )
        second = self._updated_at(db, pid)

        assert second != first


# ── Subtitle generation ───────────────────────────────────────────────────────


class TestComputeSubtitles:
    def test_population_growth(self) -> None:
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips="08031006202",
                dataset="decennial",
                year=1990,
                total_population=2000,
            ),
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips="08031006202",
                dataset="acs5",
                year=2023,
                total_population=8000,
                median_household_income=65000,
                median_home_value=350000,
                occupied_housing_units=3000,
                owner_occupied_units=1800,
            ),
        ]
        subtitles = compute_subtitles(snapshots)
        assert any("300%" in s for s in subtitles)
        assert any("Population grew" in s for s in subtitles)

    def test_empty_snapshots(self) -> None:
        assert compute_subtitles([]) == []

    def test_home_value_subtitle(self) -> None:
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips="08031006202",
                dataset="acs5",
                year=2009,
                median_home_value=200000,
            ),
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips="08031006202",
                dataset="acs5",
                year=2023,
                median_home_value=450000,
            ),
        ]
        subtitles = compute_subtitles(snapshots)
        assert any("home value" in s.lower() for s in subtitles)
        assert any("125%" in s for s in subtitles)

    @pytest.mark.parametrize(
        ("last", "expected"),
        [
            (5020, "Population held steady since 2010 (5,000 → 5,020)"),
            (4980, "Population held steady since 2010 (5,000 → 4,980)"),
            (5000, "Population held steady since 2010 (5,000 → 5,000)"),
            (5030, "Population grew 1% since 2010 (5,000 → 5,030)"),
            (4970, "Population declined 1% since 2010 (5,000 → 4,970)"),
        ],
    )
    def test_a_population_change_that_rounds_to_zero_held_steady(
        self, last: int, expected: str
    ) -> None:
        """L12: 0.4% growth read "Population declined 0%".

        Delete-the-fix: choose the verb by ``pct > 0`` alone.
        """
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips="08031006202",
                dataset="acs5",
                year=year,
                total_population=pop,
            )
            for year, pop in [(2010, 5000), (2023, last)]
        ]

        assert compute_subtitles(snapshots) == [expected]

    @pytest.mark.parametrize(
        ("last", "expected"),
        [
            (200_900, "Median home value held steady since 2009 ($200,000 → $200,900, nominal)"),
            (199_100, "Median home value held steady since 2009 ($200,000 → $199,100, nominal)"),
            (203_000, "Median home value rose 2% since 2009 ($200,000 → $203,000, nominal)"),
            (197_000, "Median home value fell 2% since 2009 ($200,000 → $197,000, nominal)"),
        ],
    )
    def test_a_home_value_change_that_rounds_to_zero_held_steady(
        self, last: int, expected: str
    ) -> None:
        """L12's second site: 0.45% growth read "Median home value fell 0%"."""
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips="08031006202",
                dataset="acs5",
                year=year,
                median_home_value=value,
            )
            for year, value in [(2009, 200_000), (2023, last)]
        ]

        assert compute_subtitles(snapshots) == [expected]

    def test_no_delta_spans_a_tract_boundary_change(self) -> None:
        """The Stapleton shape: 41.07 through 2018, then the 2020 split to 41.11.

        Units fall from 4,649 to 2,389 across the seam because the polygon got
        smaller, not because homes disappeared. A subtitle comparing the two
        would state a 48% decline as fact.
        """
        old, new = "08031004107", "08031004111"
        series = [
            (2010, "decennial", old, 3810, 1773, 1000),
            (2012, "acs5", old, 4200, 1727, 1100),
            (2015, "acs5", old, 5800, 2611, 1600),
            (2018, "acs5", old, 9100, 4649, 3000),
            (2020, "decennial", new, 6848, 2642, None),
            (2021, "acs5", new, 6620, 2389, 1769),
            (2023, "acs5", new, 6972, 2612, 1883),
        ]
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips=tract,
                dataset=dataset,
                year=year,
                total_population=pop,
                total_housing_units=units,
                occupied_housing_units=owner and units,
                owner_occupied_units=owner,
                median_age=37.3 if year == 2023 else None,
            )
            for year, dataset, tract, pop, units, owner in series
        ]

        subtitles = compute_subtitles(snapshots)
        pop_subtitle = next(s for s in subtitles if s.startswith("Population"))

        # 2010 → 2018 inside 41.07, not 2010 → 2023 across the split.
        assert "3,810 → 9,100" in pop_subtitle
        assert "6,972" not in pop_subtitle
        assert "before the 2020 tract boundary change" in pop_subtitle

        # Single-year facts still come from the newest data, not the span.
        assert any("Median resident age: 37.3" in s for s in subtitles)

    def test_connecticuts_county_recode_is_not_a_boundary_change(self) -> None:
        """NV-22, the Orange CT shape: tract 1571 under New Haven County
        through ACS 2021, and under the South Central planning region from
        ACS 2022. The same tract, so the trend runs to 2023 and names no
        boundary change.

        Delete-the-fix: compare whole FIPS codes and the sentence stops at
        2021 "before the 2023 tract boundary change".
        """
        county, region = "09009157100", "09170157100"
        series = [
            (2010, "decennial", county, 5100),
            (2015, "acs5", county, 5200),
            (2020, "decennial", county, 5300),
            (2021, "acs5", county, 5350),
            (2023, "acs5", region, 5610),
        ]
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips=tract,
                dataset=dataset,
                year=year,
                total_population=pop,
            )
            for year, dataset, tract, pop in series
        ]

        assert compute_subtitles(snapshots) == ["Population grew 10% since 2010 (5,100 → 5,610)"]

    def test_a_connecticut_tract_that_was_redrawn_is_still_a_boundary_change(self) -> None:
        """The recode forgives the county part only. A different tract code
        in Connecticut is a different area, as anywhere."""
        series = [
            (2010, "decennial", "09009157100", 5100),
            (2015, "acs5", "09009157100", 5200),
            (2021, "acs5", "09009157201", 2600),
            (2023, "acs5", "09170157201", 2700),
        ]
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips=tract,
                dataset=dataset,
                year=year,
                total_population=pop,
            )
            for year, dataset, tract, pop in series
        ]

        (pop_subtitle,) = compute_subtitles(snapshots)
        assert "since 2021 (2,600 → 2,700), within current tract boundaries" in pop_subtitle

    def test_another_states_county_part_still_counts(self) -> None:
        """Only a documented recode is forgiven. Elsewhere a changed county
        part is a changed FIPS and the series is split."""
        series = [
            (2015, "acs5", "08031004107", 5800),
            (2018, "acs5", "08031004107", 6100),
            (2023, "acs5", "08005004107", 6972),
        ]
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips=tract,
                dataset=dataset,
                year=year,
                total_population=pop,
            )
            for year, dataset, tract, pop in series
        ]

        (pop_subtitle,) = compute_subtitles(snapshots)
        assert "before the 2023 tract boundary change" in pop_subtitle

    def test_current_boundary_span_is_labelled(self) -> None:
        """When the longest run is the current tract, say so rather than nothing."""
        old, new = "08031004107", "08031004111"
        series = [
            (2015, "acs5", old, 5800),
            (2018, "acs5", new, 6100),
            (2021, "acs5", new, 6620),
            (2023, "acs5", new, 6972),
        ]
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips=tract,
                dataset=dataset,
                year=year,
                total_population=pop,
            )
            for year, dataset, tract, pop in series
        ]

        pop_subtitle = next(s for s in compute_subtitles(snapshots) if s.startswith("Population"))
        assert "since 2018" in pop_subtitle
        assert "within current tract boundaries" in pop_subtitle

    def test_unchanged_tract_carries_no_scope_wording(self) -> None:
        """Green Valley Ranch never split — its subtitles must read as before."""
        snapshots = [
            CensusSnapshotRow(
                id=uuid.uuid4(),
                parcel_id=uuid.uuid4(),
                tract_fips="08031008388",
                dataset="acs5",
                year=year,
                total_population=pop,
            )
            for year, pop in [(2012, 6399), (2018, 9517), (2023, 14568)]
        ]

        pop_subtitle = next(s for s in compute_subtitles(snapshots) if s.startswith("Population"))
        assert "6,399 → 14,568" in pop_subtitle
        assert "boundaries" not in pop_subtitle

    # STATUS.md UR-S7. A count of 0 is an answer. Both trends tested the
    # count's truthiness, which dropped the year as if it were missing.

    @staticmethod
    def _housing(year: int, owner: int | None, occupied: int | None) -> CensusSnapshotRow:
        return CensusSnapshotRow(
            id=uuid.uuid4(),
            parcel_id=uuid.uuid4(),
            tract_fips="36061009900",
            dataset="acs5",
            year=year,
            occupied_housing_units=occupied,
            owner_occupied_units=owner,
        )

    def test_a_real_zero_owner_share_is_shown_as_zero(self) -> None:
        snapshots = [self._housing(2012, 150, 500), self._housing(2021, 0, 487)]
        assert compute_subtitles(snapshots) == ["Owner-occupied shifted from 30% to 0%"]

    def test_a_missing_owner_count_is_not_a_zero_share(self) -> None:
        snapshots = [self._housing(2012, 150, 500), self._housing(2021, None, 487)]
        assert compute_subtitles(snapshots) == []

    def test_no_occupied_home_gives_no_owner_share(self) -> None:
        snapshots = [self._housing(2012, 150, 500), self._housing(2021, 0, 0)]
        assert compute_subtitles(snapshots) == []

    @staticmethod
    def _population(year: int, pop: int | None) -> CensusSnapshotRow:
        return CensusSnapshotRow(
            id=uuid.uuid4(),
            parcel_id=uuid.uuid4(),
            tract_fips="36061009900",
            dataset="acs5",
            year=year,
            total_population=pop,
        )

    def test_a_population_that_fell_to_zero_ends_at_zero(self) -> None:
        snapshots = [self._population(y, p) for y, p in [(2012, 1200), (2018, 900), (2023, 0)]]
        assert compute_subtitles(snapshots) == ["Population declined 100% since 2012 (1,200 → 0)"]

    def test_a_missing_population_is_not_a_zero(self) -> None:
        snapshots = [self._population(y, p) for y, p in [(2012, 1200), (2018, 900), (2023, None)]]
        assert compute_subtitles(snapshots) == ["Population declined 25% since 2012 (1,200 → 900)"]

    def test_a_population_trend_is_measured_from_the_first_year_above_zero(self) -> None:
        snapshots = [self._population(y, p) for y, p in [(2012, 0), (2018, 400), (2023, 1000)]]
        assert compute_subtitles(snapshots) == ["Population grew 150% since 2018 (400 → 1,000)"]

    def test_a_population_that_was_only_ever_zero_has_no_trend(self) -> None:
        snapshots = [self._population(y, p) for y, p in [(2012, 0), (2023, 0)]]
        assert compute_subtitles(snapshots) == []


# ── Demographics endpoint ─────────────────────────────────────────────────────


class TestDemographicsEndpoint:
    def test_get_demographics_404(self, client) -> None:
        fake_id = str(uuid.uuid4())
        resp = client.get(f"/api/v1/parcels/{fake_id}/demographics")
        assert resp.status_code == 404

    def test_get_demographics_empty(self, client, db) -> None:
        """A parcel with no census data should return empty snapshots."""
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point, census_tract_id) "
                "VALUES (:id, :addr, :lat, :lng, :pt, :tract)"
            ),
            {
                "id": parcel_id,
                "addr": "789 Elm St",
                "lat": 39.7,
                "lng": -104.9,
                "pt": "POINT(-104.9 39.7)",
                "tract": "08031006202",
            },
        )
        db.commit()

        resp = client.get(f"/api/v1/parcels/{parcel_id}/demographics")
        assert resp.status_code == 200
        data = resp.json()
        assert data["parcel_id"] == parcel_id
        assert data["tract_fips"] == "08031006202"
        assert data["snapshots"] == []
        assert isinstance(data["subtitles"], list)
        assert "notes" in data

    def test_get_demographics_with_data(self, client, db) -> None:
        """Insert census data and verify the endpoint returns it sorted."""
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point, census_tract_id) "
                "VALUES (:id, :addr, :lat, :lng, :pt, :tract)"
            ),
            {
                "id": parcel_id,
                "addr": "100 Test Blvd",
                "lat": 39.7,
                "lng": -104.9,
                "pt": "POINT(-104.9 39.7)",
                "tract": "08031006202",
            },
        )
        # Insert two census snapshots
        snap1 = str(uuid.uuid4())
        snap2 = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO census_snapshots (id, parcel_id, tract_fips, dataset, year, total_population) "
                "VALUES (:id, :pid, :tract, :ds, :yr, :pop)"
            ),
            {
                "id": snap1,
                "pid": parcel_id,
                "tract": "08031006202",
                "ds": "decennial",
                "yr": 2020,
                "pop": 5000,
            },
        )
        db.execute(
            text(
                "INSERT INTO census_snapshots (id, parcel_id, tract_fips, dataset, year, total_population, median_household_income) "
                "VALUES (:id, :pid, :tract, :ds, :yr, :pop, :inc)"
            ),
            {
                "id": snap2,
                "pid": parcel_id,
                "tract": "08031006202",
                "ds": "acs5",
                "yr": 2023,
                "pop": 5500,
                "inc": 72000,
            },
        )
        db.commit()

        resp = client.get(f"/api/v1/parcels/{parcel_id}/demographics")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["snapshots"]) == 2
        assert data["snapshots"][0]["year"] == 2020
        assert data["snapshots"][1]["year"] == 2023
        assert data["snapshots"][1]["median_household_income"] == 72000

    def test_snapshots_carry_the_geography_the_sentences_compare(self, client, db) -> None:
        """NV-22 for the charts: the page marks a boundary change where two
        neighbouring rows differ, and it compared FIPS codes. Each row now
        says which area it describes, by the rule ``find_tract_runs`` uses.

        Delete-the-fix: serve ``tract_fips`` as ``geography`` and the two
        Connecticut rows differ.
        """
        from sqlalchemy import text

        parcel_id = str(uuid.uuid4())
        db.execute(
            text(
                "INSERT INTO parcels (id, address, latitude, longitude, point, census_tract_id) "
                "VALUES (:id, 'x', 41.28, -73.02, 'POINT(-73.02 41.28)', '09170157100')"
            ),
            {"id": parcel_id},
        )
        for year, tract in ((2021, "09009157100"), (2023, "09170157100")):
            db.execute(
                text(
                    "INSERT INTO census_snapshots"
                    " (id, parcel_id, tract_fips, dataset, year, total_population)"
                    " VALUES (:id, :pid, :tract, 'acs5', :yr, 5000)"
                ),
                {"id": str(uuid.uuid4()), "pid": parcel_id, "tract": tract, "yr": year},
            )
        db.commit()

        snapshots = client.get(f"/api/v1/parcels/{parcel_id}/demographics").json()["snapshots"]

        assert [s["tract_fips"] for s in snapshots] == ["09009157100", "09170157100"]
        assert snapshots[0]["geography"] == snapshots[1]["geography"] == "09157100"
