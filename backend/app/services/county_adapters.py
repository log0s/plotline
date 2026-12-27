"""County open data adapters for property history.

Each adapter isolates one county's portal quirks — platform, field names,
resource IDs, date formats — behind a common interface, so adding a county
doesn't change the core pipeline. The registry spans three platforms:
ArcGIS Feature Services (Denver, Adams, DC), CKAN (Santa Clara / San Jose)
and Socrata (New York County).

Architecture:
    CountyAdapter (ABC) → DenverAdapter, AdamsCountyAdapter, ...
    COUNTY_ADAPTERS registry → get_adapter_for_county(county_name, state_fips)
"""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date
from typing import Any

import httpx

from app.services.address_normalizer import with_ordinal
from app.services.arcgis import ArcGISError, query_feature_service
from app.services.ckan import CKANError, query_ckan_datastore
from app.services.open_data import PagedRows
from app.services.socrata import SocrataError, query_socrata

logger = logging.getLogger(__name__)

# Errors that mean "this portal didn't answer" rather than a bug in our code.
# The clients wrap their httpx failures into these, but the httpx types are
# listed too so a direct-transport failure can't escape as an unexpected error.
QUERY_ERRORS = (
    ArcGISError,
    SocrataError,
    CKANError,
    httpx.HTTPStatusError,
    httpx.TimeoutException,
    httpx.TransportError,
)


# ── Shared helpers ────────────────────────────────────────────────────────────


def _escape_sql_literal(s: str) -> str:
    """Escape a user-supplied string for inclusion in a WHERE literal.

    These adapters build WHERE clauses by f-string for ArcGIS Feature
    Services and Socrata SoQL — both honor the SQL convention of doubling
    single quotes. We also strip non-printable characters and cap length;
    addresses never legitimately exceed ~100 chars and longer strings just
    bloat the upstream query.
    """
    cleaned = "".join(c for c in s if c.isprintable())[:100]
    return cleaned.replace("'", "''")


def parse_date(value: str | None) -> date | None:
    """Parse an ISO-8601 or date-only string — the shared cross-platform parser.

    Used directly by the NYC sales path and as the fallback for the ArcGIS
    epoch-millisecond and San Jose ``M/D/YYYY`` parsers, so it is not
    Socrata-specific despite where it started.
    """
    if not value:
        return None
    try:
        # Trailing time components are common: "2020-01-15T00:00:00.000"
        return date.fromisoformat(value[:10])
    except (ValueError, TypeError):
        return None


def safe_int(value: Any) -> int | None:
    """Coerce a value to int, returning None on failure."""
    if value is None:
        return None
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None


# Sorts after every real sequence or serial number.
_LAST = 10**12


# ── Normalized event dataclass ────────────────────────────────────────────────


@dataclass
class PropertyEventData:
    """Normalized property event from any county source.

    ``situs_address`` is the record's street address in whatever field the
    county uses — the timeline task fuzzy-matches it against the parcel
    address to reject records the broad LIKE query pulled in.
    """

    event_type: str
    event_date: date | None
    sale_price: int | None
    permit_type: str | None
    permit_description: str | None
    permit_valuation: int | None
    description: str
    source: str
    source_record_id: str
    raw_data: dict[str, Any]
    situs_address: str | None = None


@dataclass
class SourceFetchResult:
    """Events from one adapter method, plus how many queries actually ran.

    A county portal outage and "this address has no records" both produce an
    empty ``events`` list, so the caller needs the query counts to tell them
    apart. Adapters with no public API for a source return zero attempts —
    that's neither success nor failure, just nothing to ask.

    ``queries_truncated`` is the third state (NEW-3): the query answered,
    and the answer still had rows left at the page bound. Its rows are kept
    and the history is known to be short.
    """

    events: list[PropertyEventData] = field(default_factory=list)
    queries_attempted: int = 0
    queries_failed: int = 0
    queries_truncated: int = 0

    @property
    def all_queries_failed(self) -> bool:
        return self.queries_attempted > 0 and self.queries_failed == self.queries_attempted


def _collect(
    chunks: Sequence[PagedRows | None],
    parse_row: Callable[[dict[str, Any]], PropertyEventData | None],
) -> SourceFetchResult:
    """Parse query results into events.

    A ``None`` chunk is a query that failed. A chunk cut at the page bound
    is counted too, and its rows are kept.
    """
    events: list[PropertyEventData] = []
    failed = 0
    truncated = 0
    for chunk in chunks:
        if chunk is None:
            failed += 1
            continue
        truncated += chunk.truncated
        for row in chunk.rows:
            event = parse_row(row)
            if event is not None:
                events.append(event)
    return SourceFetchResult(
        events=events,
        queries_attempted=len(chunks),
        queries_failed=failed,
        queries_truncated=truncated,
    )


# ── Base adapter ──────────────────────────────────────────────────────────────


class CountyAdapter(ABC):
    """Base class for county open data adapters."""

    @property
    @abstractmethod
    def county_name(self) -> str:
        """Human-readable county name."""
        ...

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Name shown to users, qualified by state (e.g. "Denver County, CO").

        Abstract so a new adapter can't be registered without one — the API
        serves these to the UI, which would otherwise silently drop it.
        """
        ...

    def covers(self, city: str | None) -> bool:
        """Is this address inside the jurisdiction this adapter can answer for?

        Default ``True``: a city-county adapter (Denver, DC) or a
        borough-wide one (New York) has no boundary below the county, so
        there is nothing to gate on.

        ``city`` is the geocoder's *mailing* city, which is not the same thing
        as the jurisdiction that issues permits. A ``None`` city therefore
        never denies: the coverage verdict is only allowed to turn a real
        answer into "we did not ask" when it knows something, never when it
        knows nothing.
        """
        return True

    # Directions this county writes on an address and the Census leaves off.
    # ``None`` means "not known", and ``match_records`` then keeps one extra
    # direction and none of two. A set is a statement and needs evidence:
    # that the Census drops these, and that it keeps the others. The empty
    # set states that the Census drops none here, so a record with a
    # direction the parcel's address lacks is another street.
    implied_directions: frozenset[str] | None = None

    @abstractmethod
    async def fetch_sales(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        """Fetch property sale records matching the address."""
        ...

    @abstractmethod
    async def fetch_permits(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        """Fetch building permit records matching the address."""
        ...


# ── Denver County adapter ─────────────────────────────────────────────────────


class DenverAdapter(CountyAdapter):
    """Adapter for Denver County open data (ArcGIS Hub).

    Denver migrated from Socrata (data.denvergov.org) to ArcGIS Hub in ~2025.
    Permits are available via ArcGIS Feature Services (residential + commercial).
    Property sales data is no longer available via public API.
    """

    _ARCGIS_BASE = "https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services"
    RESIDENTIAL_PERMITS_URL = f"{_ARCGIS_BASE}/ODC_DEV_RESIDENTIALCONSTPERMIT_P/FeatureServer/316"
    COMMERCIAL_PERMITS_URL = f"{_ARCGIS_BASE}/ODC_DEV_COMMERCIALCONSTPERMIT_P/FeatureServer/317"

    # Denver writes N and E on its addresses; the Census leaves them off and
    # keeps S and W. So a parcel address with no direction is the north or
    # east one, and a permit for the S or W street of the same name is
    # another place (NV-02, STATUS.md).
    #
    # ASSUMPTION, read from the Census geocoder on 2026-12-25: it answered
    # "1600 N Broadway", "1500 N Pearl St" and "1437 N Bannock St" with no
    # direction, "8340 E Northfield Blvd" likewise, and kept the S on
    # "1600 S Broadway" and "1500 S Pearl St". Read on 2026-12-26: it kept
    # the W on "1900 W 32nd Ave" (CA-7). If the Census ever drops an S or a
    # W here, that parcel's permits are all rejected: the task shows it as
    # rows returned and none matched.
    implied_directions = frozenset({"N", "E"})

    @property
    def county_name(self) -> str:
        return "Denver"

    @property
    def display_name(self) -> str:
        return "Denver County, CO"

    async def fetch_sales(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        # Denver property sales are no longer available via public API
        # (Socrata dataset hmrh-5s3x was retired when Denver moved to ArcGIS Hub)
        return SourceFetchResult()

    async def fetch_permits(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        # Use the full ADDRESS field with LIKE — handles directional prefixes
        # (e.g. "1437 N BANNOCK ST") and case variations reliably.
        sn = _escape_sql_literal(street_number)
        sname = _escape_sql_literal(street_name)
        where = f"upper(ADDRESS) LIKE '{sn} %{sname}%'"

        async def _query(url: str, label: str) -> PagedRows | None:
            try:
                return await query_feature_service(
                    url,
                    where=where,
                    order_by="DATE_ISSUED DESC",
                )
            except QUERY_ERRORS as exc:
                logger.warning("Denver permits query failed", extra={"label": label}, exc_info=exc)
                return None

        chunks = await asyncio.gather(
            _query(self.RESIDENTIAL_PERMITS_URL, "residential"),
            _query(self.COMMERCIAL_PERMITS_URL, "commercial"),
        )
        return _collect(chunks, self._parse_permit)

    def _parse_permit(self, row: dict[str, Any]) -> PropertyEventData:
        event_date = _parse_epoch_ms(row.get("DATE_ISSUED"))

        raw_type = row.get("CLASS") or "Permit"
        return PropertyEventData(
            event_type=classify_permit(raw_type),
            event_date=event_date,
            sale_price=None,
            permit_type=raw_type,
            permit_description=None,
            permit_valuation=safe_int(row.get("VALUATION")),
            description=self._format_permit_description(row, raw_type),
            source="denver_permits",
            source_record_id=row.get("PERMIT_NUM") or "",
            raw_data=row,
            situs_address=row.get("ADDRESS"),
        )

    def _format_permit_description(self, row: dict[str, Any], ptype: str) -> str:
        parts: list[str] = [ptype]
        val = safe_int(row.get("VALUATION"))
        if val and val > 0:
            parts.append(f"(${val:,} valuation)")
        contractor = row.get("CONTRACTOR_NAME")
        if contractor:
            parts.append(f"— {contractor[:80]}")
        return " ".join(parts)


# ── Adams County adapter ──────────────────────────────────────────────────────


class AdamsCountyAdapter(CountyAdapter):
    """Adapter for Adams County open data (ArcGIS Hub).

    Adams County migrated from Socrata (data.adcogov.org) to ArcGIS Hub.
    Building permits are available via the "Eye On Adams" Feature Service.
    Property sales data is not available via public API.

    Note: Adams County only covers unincorporated areas. Municipalities like
    Thornton, Westminster, etc. issue their own permits, so addresses within
    those cities may return no results.
    """

    PERMITS_URL = (
        "https://services3.arcgis.com/4PNQOtAivErR7nbT/arcgis/rest/services"
        "/Building_Permits_Eye_On_Adams/FeatureServer/0"
    )

    # Mailing cities the Eye On Adams layer is not the permit authority for.
    #
    # The rule is a DENYlist, not an allowlist, because the county serves the
    # residual: everything that is not one of these municipalities. The layer's
    # own ``definitionQuery`` (read 2026-08-27) filters on ApplicationStatus
    # only and encodes no jurisdiction at all, so this list is derived from
    # what the layer actually holds:
    #
    #   * Thornton — 12804 Emerson St returns count=0 while the same street's
    #     records run 5600–8371 and 8601–8651, i.e. the county's Emerson
    #     coverage stops exactly where Thornton's limits begin (STATUS.md, the
    #     Adams row, portal check of 2026-08-27).
    #   * Sampled 2026-08-27 across HURON, YORK, WASHINGTON and EMERSON: 4,013
    #     house numbers spanning 741–16610, and **zero** anywhere in
    #     9000–13600 — the band that is Thornton, Northglenn and Federal
    #     Heights. The gap is the jurisdiction.
    #
    # DENVER and BRIGHTON are deliberately absent: both are mailing cities for
    # large unincorporated pockets the layer does cover — 8601 EMERSON CT
    # geocodes to DENVER in Adams County, 16610 YORK ST to BRIGHTON, and the
    # layer holds records for both. Denying on mailing city alone would lose
    # them.
    #
    # ACCEPTED RISK (STATUS.md AA2): the geocoder returns a mailing city, not
    # a jurisdiction, so an unincorporated address whose mail is addressed to
    # one of these cities resolves to ``not_covered`` and is never queried.
    # That is a false negative in the safe direction — "we did not ask" rather
    # than a fabricated "there is nothing here" — but it is a real one, and
    # anyone adding a city to this list is adding that risk with it. Add a
    # city only with the same evidence shape as above: a house-number band the
    # layer holds nothing in.
    NOT_COVERED_CITIES = frozenset(
        {
            "THORNTON",
            "NORTHGLENN",
            "WESTMINSTER",
            "COMMERCE CITY",
            "FEDERAL HEIGHTS",
            "AURORA",
            "ARVADA",
        }
    )

    @property
    def county_name(self) -> str:
        return "Adams"

    def covers(self, city: str | None) -> bool:
        if not city:
            return True
        return city.strip().upper() not in self.NOT_COVERED_CITIES

    @property
    def display_name(self) -> str:
        return "Adams County, CO"

    async def fetch_sales(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        # Adams County property sales are not available via public API
        return SourceFetchResult()

    async def fetch_permits(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        sn = _escape_sql_literal(street_number)
        sname = _escape_sql_literal(street_name)
        where = f"upper(CombinedAddress) LIKE '{sn} %{sname}%'"
        rows: PagedRows | None
        try:
            rows = await query_feature_service(
                self.PERMITS_URL,
                where=where,
                order_by="CaseOpened DESC",
            )
        except QUERY_ERRORS as exc:
            logger.warning("Adams County permits query failed", exc_info=exc)
            rows = None
        return _collect([rows], self._parse_permit)

    def _parse_permit(self, row: dict[str, Any]) -> PropertyEventData:
        event_date = _parse_epoch_ms(row.get("CaseOpened"))

        raw_type = row.get("TypeOfWork") or row.get("ClassOfWork") or "Permit"
        description_text = row.get("Description") or ""
        return PropertyEventData(
            event_type=classify_permit(raw_type),
            event_date=event_date,
            sale_price=None,
            permit_type=raw_type,
            permit_description=description_text or None,
            permit_valuation=None,
            description=self._format_permit_description(row, raw_type, description_text),
            source="adams_permits",
            source_record_id=row.get("RecordID_") or "",
            raw_data=row,
            situs_address=row.get("CombinedAddress"),
        )

    def _format_permit_description(
        self,
        row: dict[str, Any],
        ptype: str,
        description: str,
    ) -> str:
        parts: list[str] = [ptype]
        if description:
            parts.append(f"— {description[:120]}")
        return " ".join(parts)


# ── District of Columbia adapter ──────────────────────────────────────────────


class DCAdapter(CountyAdapter):
    """Adapter for District of Columbia open data (ArcGIS Hub).

    DC publishes property data via DCGIS ArcGIS REST services:
    - Sales: ITSPE FACTS table (Property and Land MapServer, layer 56)
    - Permits: DCRA Building Permits split by year (FEEDS/DCRA MapServer)
    """

    _PROPERTY_BASE = (
        "https://maps2.dcgis.dc.gov/dcgis/rest/services"
        "/DCGIS_DATA/Property_and_Land_WebMercator/MapServer"
    )
    SALES_URL = f"{_PROPERTY_BASE}/56"  # ITSPE FACTS — address + last sale
    # PROPERTY_ADDRESS ends in the ZIP, so one search word matches far more
    # than its street: "1300 %4%" is 324 rows, 245 of them with a price
    # (read 2026-12-25). The cap was once 20 with no order, so which rows
    # came back was up to the server (FV-3, G6). Every page is read now
    # (NEW-3).

    _PERMITS_BASE = "https://maps2.dcgis.dc.gov/dcgis/rest/services/FEEDS/DCRA/MapServer"
    # Year-specific permit layers (query recent years for reasonable coverage)
    PERMIT_LAYERS: list[tuple[int, str]] = [
        (18, "2026"),
        (17, "2025"),
        (16, "2024"),
        (15, "2023"),
        (14, "2022"),
        (3, "2021"),
        (2, "2020"),
    ]

    # The Census keeps the quadrant on a DC address, and the quadrant is
    # what tells 1300 4th St SE from 1300 4th St NW. So a record with a
    # quadrant the parcel's address lacks is not kept (CA-2).
    #
    # ASSUMPTION, read from the Census geocoder on 2026-12-26: it answered
    # "4321 12th Pl NE" with "4321 12TH PL NE, WASHINGTON, DC, 20017".
    # Stored Census answers hold the other three: "1600 PENNSYLVANIA AVE
    # NW", "1300 4TH ST SE", "760 MAINE AVE SW". Asked for "1600
    # Pennsylvania Ave" with no quadrant, it chose SE and did not leave it
    # off. If the Census ever drops a quadrant here, that parcel's records
    # are all rejected: the task shows it as rows returned and none
    # matched. The same happens to a parcel whose address is text a
    # visitor typed with no quadrant, such as production's "524 Whittier".
    implied_directions = frozenset()

    @property
    def county_name(self) -> str:
        return "District of Columbia"

    @property
    def display_name(self) -> str:
        return "Washington, DC"

    async def fetch_sales(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        sn = _escape_sql_literal(street_number)
        sname = _escape_sql_literal(street_name)
        # Anchored at the start — a leading wildcard would also match
        # "1100 X" when searching for "100 X". Rows with no price are not
        # sales (_parse_sale drops them), so they are not fetched: they only
        # use up the cap.
        where = f"upper(PROPERTY_ADDRESS) LIKE '{sn} %{sname}%' AND LAST_SALE_PRICE > 0"
        rows: PagedRows | None
        try:
            rows = await query_feature_service(
                self.SALES_URL,
                where=where,
                out_fields=(
                    "SSL,PROPERTY_ADDRESS,LAST_SALE_PRICE,LAST_SALE_DATE,"
                    "DEED_DATE,LAND_USE_DESCRIPTION,"
                    "APPRAISED_VALUE_CURRENT_TOTAL"
                ),
                order_by="LAST_SALE_DATE DESC",
            )
        except QUERY_ERRORS as exc:
            logger.warning("DC sales query failed", exc_info=exc)
            rows = None
        return _collect([rows], self._parse_sale)

    def _parse_sale(self, row: dict[str, Any]) -> PropertyEventData | None:
        if not row.get("LAST_SALE_PRICE"):
            return None
        raw_date = row.get("LAST_SALE_DATE") or row.get("DEED_DATE")
        event_date = _parse_epoch_ms(raw_date)
        price = safe_int(row.get("LAST_SALE_PRICE"))

        parts: list[str] = ["Property sale"]
        if price and price > 0:
            parts.append(f"for ${price:,}")
        land_use = row.get("LAND_USE_DESCRIPTION")
        if land_use:
            parts.append(f"({land_use})")

        return PropertyEventData(
            event_type="sale",
            event_date=event_date,
            sale_price=price,
            permit_type=None,
            permit_description=None,
            permit_valuation=None,
            description=" ".join(parts),
            source="dc_sales",
            source_record_id=row.get("SSL") or "",
            raw_data=row,
            situs_address=row.get("PROPERTY_ADDRESS"),
        )

    async def fetch_permits(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        sn = _escape_sql_literal(street_number)
        sname = _escape_sql_literal(street_name)
        where = f"upper(FULL_ADDRESS) LIKE '{sn} %{sname}%'"

        async def _query(layer_id: int, year_label: str) -> PagedRows | None:
            url = f"{self._PERMITS_BASE}/{layer_id}"
            try:
                return await query_feature_service(
                    url,
                    where=where,
                    order_by="ISSUE_DATE DESC",
                )
            except QUERY_ERRORS as exc:
                logger.warning(
                    "DC permits query failed", extra={"year_label": year_label}, exc_info=exc
                )
                return None

        chunks = await asyncio.gather(*(_query(lid, label) for lid, label in self.PERMIT_LAYERS))
        return _collect(chunks, self._parse_permit)

    def _parse_permit(self, row: dict[str, Any]) -> PropertyEventData:
        event_date = _parse_epoch_ms(row.get("ISSUE_DATE"))

        # Combine type and subtype for richer classification
        raw_type = row.get("PERMIT_TYPE_NAME") or "Permit"
        subtype = row.get("PERMIT_SUBTYPE_NAME") or ""
        classify_input = f"{raw_type} {subtype}".strip()

        desc_of_work = row.get("DESC_OF_WORK") or ""
        parts: list[str] = [raw_type]
        if subtype:
            parts.append(f"— {subtype}")
        if desc_of_work:
            parts.append(f": {desc_of_work[:120]}")
        fees = safe_int(row.get("FEES_PAID"))
        if fees and fees > 0:
            parts.append(f"(${fees:,} fees)")

        return PropertyEventData(
            event_type=classify_permit(classify_input),
            event_date=event_date,
            sale_price=None,
            permit_type=raw_type,
            permit_description=desc_of_work or None,
            # FEES_PAID is what the applicant paid the District, not what the
            # work is worth. It was stored here and shown as "Valuation"
            # (NV-21). DC publishes no valuation; the fee stays in the
            # description, named as a fee, and in raw_data.
            permit_valuation=None,
            description=" ".join(parts),
            source="dc_permits",
            source_record_id=row.get("PERMIT_ID") or "",
            raw_data=row,
            situs_address=row.get("FULL_ADDRESS"),
        )


# ── Santa Clara County adapter (San Jose) ────────────────────────────────────


class SantaClaraAdapter(CountyAdapter):
    """Adapter for Santa Clara County / City of San Jose open data (CKAN).

    San Jose publishes building permits on data.sanjoseca.gov (CKAN-based).
    Property sales data is not publicly available via API.

    Note: This adapter covers City of San Jose addresses. Other cities in
    Santa Clara County (Sunnyvale, Mountain View, Cupertino, etc.) may have
    their own portals or no public data.
    """

    DOMAIN = "data.sanjoseca.gov"
    # Multiple permit datasets cover different statuses
    PERMIT_RESOURCES: list[tuple[str, str]] = [
        ("761b7ae8-3be1-4ad6-923d-c7af6404a904", "active"),
        ("89ccdad9-7309-4826-a5f3-2fcf1fcb20fa", "under_inspection"),
        ("df4b8461-0c7a-4d16-b85d-ff7f71c5fed5", "expired"),
    ]

    # An ALLOWlist, the inverse of Adams's rule, because the source is the
    # inverse: ``data.sanjoseca.gov`` is the City of San Jose's own portal,
    # not the county's, so San Jose is the whole of what it can answer for.
    # Sunnyvale, Mountain View, Cupertino, Palo Alto and the rest run their
    # own permit systems, and the county has no countywide feed to fall back
    # on. Same mailing-city caveat as Adams (STATUS.md AA2): a ``None`` city
    # never denies.
    COVERED_CITIES = frozenset({"SAN JOSE"})

    @property
    def county_name(self) -> str:
        return "Santa Clara"

    def covers(self, city: str | None) -> bool:
        if not city:
            return True
        return city.strip().upper() in self.COVERED_CITIES

    @property
    def display_name(self) -> str:
        return "Santa Clara County, CA"

    async def fetch_sales(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        # Santa Clara County property sales are not available via public API
        return SourceFetchResult()

    async def fetch_permits(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        # ASSUMPTION: CKAN full text matches whole words, as PostgreSQL's
        # does, so the bare "5" the other counties search for does not find
        # "444 S 5TH ST". Read on 2026-12-26: q=5TH returned 71 active
        # permits, and the five rows read were all on 5TH ST (CA-5).
        search_term = f"{street_number} {with_ordinal(street_name)}"

        async def _query(resource_id: str, label: str) -> PagedRows | None:
            try:
                return await query_ckan_datastore(
                    self.DOMAIN,
                    resource_id,
                    q=search_term,
                )
            except QUERY_ERRORS as exc:
                logger.warning(
                    "San Jose permits query failed", extra={"label": label}, exc_info=exc
                )
                return None

        chunks = await asyncio.gather(*(_query(rid, label) for rid, label in self.PERMIT_RESOURCES))

        # Filter to rows whose street number actually matches — a substring
        # check would let "12" match "512 S 1ST ST".
        def parse_row(row: dict[str, Any]) -> PropertyEventData | None:
            location = (row.get("gx_location") or "").upper()
            tokens = location.split()
            if not tokens or tokens[0] != street_number or street_name.upper() not in location:
                return None
            return self._parse_permit(row)

        return _collect(chunks, parse_row)

    def _parse_permit(self, row: dict[str, Any]) -> PropertyEventData:
        event_date = self._parse_sj_date(row.get("ISSUEDATE"))

        raw_type = row.get("WORKDESCRIPTION") or row.get("FOLDERDESC") or "Permit"
        folder_name = row.get("FOLDERNAME") or ""

        parts: list[str] = [raw_type]
        if folder_name:
            parts.append(f"— {folder_name[:120]}")
        val = safe_int(row.get("PERMITVALUATION"))
        if val and val > 0:
            parts.append(f"(${val:,} valuation)")
        contractor = row.get("CONTRACTOR")
        if contractor:
            parts.append(f"by {contractor[:60]}")

        return PropertyEventData(
            event_type=classify_permit(raw_type),
            event_date=event_date,
            sale_price=None,
            permit_type=raw_type,
            permit_description=folder_name or None,
            permit_valuation=safe_int(row.get("PERMITVALUATION")),
            description=" ".join(parts),
            source="san_jose_permits",
            source_record_id=row.get("FOLDERNUMBER") or "",
            raw_data=row,
            situs_address=row.get("gx_location"),
        )

    @staticmethod
    def _parse_sj_date(value: str | None) -> date | None:
        """Parse San Jose date format: '3/8/2026 12:00:00 AM'."""
        if not value:
            return None
        try:
            # Take only the date part before the space
            date_part = value.split(" ")[0]
            parts = date_part.split("/")
            if len(parts) == 3:
                month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
                return date(year, month, day)
        except (ValueError, TypeError, IndexError):
            pass
        # Fall back to ISO parse
        return parse_date(value)


# ── New York County (Manhattan) adapter ──────────────────────────────────────


class NewYorkCountyAdapter(CountyAdapter):
    """Adapter for New York County (Manhattan) via NYC Open Data (Socrata).

    NYC publishes comprehensive property data on data.cityofnewyork.us:
    - Sales: Annualized Calendar Sales (w2pb-icbu, 2016+ history) plus
      Rolling Calendar Sales (usep-8jbt, trailing ~12 months — the only
      source for the current year). Overlapping rows dedupe on the
      block-lot-date record id at upsert time. Both filtered to borough 1
      (Manhattan).
    - Permits: DOB Permit Issuance (ipu4-2q9a), filtered to borough MANHATTAN.
    """

    DOMAIN = "data.cityofnewyork.us"
    SALES_RESOURCES: list[tuple[str, str]] = [
        ("w2pb-icbu", "annualized"),
        ("usep-8jbt", "rolling"),
    ]
    PERMITS_RESOURCE = "ipu4-2q9a"
    # One search word matches other streets too: "350 %42%" returned 243
    # priced rows from the annualized dataset (read 2026-12-25), and the
    # backlog review saw 596 from one dataset. A cap under that let the
    # newest rows of other streets crowd out the parcel's own, so every page
    # is read (NEW-3).

    # The Census keeps the direction on a Manhattan address, where Park
    # Avenue and Park Avenue South are two streets. So a record with a
    # direction the parcel's address lacks is not kept: 245 PARK AVE used to
    # keep 245 PARK AVENUE SOUTH (CA-2).
    #
    # ASSUMPTION, read from the Census geocoder on 2026-12-26: it answered
    # "245 Park Ave S" with "245 PARK AVE S, NEW YORK, NY, 10003". Stored
    # Census answers hold a W and an N: "500 W 33RD ST", "300 N END AVE".
    # If the Census ever drops a direction here, that parcel's records are
    # all rejected: the task shows it as rows returned and none matched.
    implied_directions = frozenset()

    @property
    def county_name(self) -> str:
        return "New York"

    @property
    def display_name(self) -> str:
        return "New York County, NY"

    async def fetch_sales(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        sn = _escape_sql_literal(street_number)
        sname = _escape_sql_literal(street_name)
        # A wildcard between the number and the word, as every other adapter
        # has. The search word has no direction and no ordinal ending, so
        # "350 W 42ND ST" is ("350", "42"), and "350 42" with nothing between
        # found none of NYC's "350 WEST 42ND STREET" rows (FV-1). Anchored at
        # the start, so "1350 ..." no longer matches either.
        where = f"borough='1' AND upper(address) LIKE '{sn} %{sname}%' AND sale_price > 0"

        async def _query(resource_id: str, label: str) -> PagedRows | None:
            try:
                return await query_socrata(
                    self.DOMAIN,
                    resource_id,
                    where=where,
                    order="sale_date DESC",
                    app_token=app_token,
                )
            except QUERY_ERRORS as exc:
                logger.warning("NYC sales query failed", extra={"label": label}, exc_info=exc)
                return None

        chunks = await asyncio.gather(*(_query(rid, label) for rid, label in self.SALES_RESOURCES))
        return _collect(chunks, self._parse_sale)

    def _parse_sale(self, row: dict[str, Any]) -> PropertyEventData:
        event_date = parse_date(row.get("sale_date"))
        price = safe_int(row.get("sale_price"))

        parts: list[str] = ["Property sale"]
        if price and price > 0:
            parts.append(f"for ${price:,}")
        neighborhood = row.get("neighborhood")
        if neighborhood:
            parts.append(f"in {neighborhood.title()}")
        bldg_class = row.get("building_class_category")
        if bldg_class:
            parts.append(f"({bldg_class.strip()})")

        # Unique ID from block + lot + sale date.
        #
        # ACCEPTED, latent (CA-4): two apartments of one co-op share a lot,
        # so two of them sold on one day would share this id and the second
        # would not be stored. ASSUMPTION: that has not happened at any
        # stored parcel. Read from both datasets on 2026-12-27 for the one
        # parcel that holds sales: 9 rows, no two with the same block, lot
        # and date. Putting the apartment in the id changes the id of every
        # stored sale, so it waits for a read that finds a dropped one.
        block = row.get("block", "")
        lot = row.get("lot", "")
        sale_dt = row.get("sale_date", "")[:10]
        source_id = f"{block}-{lot}-{sale_dt}"

        return PropertyEventData(
            event_type="sale",
            event_date=event_date,
            sale_price=price,
            permit_type=None,
            permit_description=None,
            permit_valuation=None,
            description=" ".join(parts),
            source="nyc_sales",
            source_record_id=source_id,
            raw_data=row,
            situs_address=row.get("address"),
        )

    async def fetch_permits(
        self,
        street_number: str,
        street_name: str,
        *,
        app_token: str | None = None,
    ) -> SourceFetchResult:
        sn = _escape_sql_literal(street_number)
        sname = _escape_sql_literal(street_name)
        where = f"borough='MANHATTAN' AND house__='{sn}' AND upper(street_name) LIKE '%{sname}%'"
        rows: PagedRows | None
        try:
            # No date in the order. ``issuance_date`` is text in two
            # spellings, 2013-11-18 and 11/18/2013, so "issuance_date DESC"
            # put the undated rows first, then the few ISO ones, then every
            # year's Decembers down to its Januaries. Cut at 100, that kept
            # the second half of each year and no particular years: at one
            # address the 100 ended at July, of 197 (read 2026-12-27,
            # NEW-3). Every page is read now, in the dataset's row order.
            answer = await query_socrata(
                self.DOMAIN,
                self.PERMITS_RESOURCE,
                where=where,
                app_token=app_token,
            )
            rows = PagedRows(self.first_issuances(answer.rows), answer.truncated)
        except QUERY_ERRORS as exc:
            logger.warning("NYC permits query failed", exc_info=exc)
            rows = None
        return _collect([rows], self._parse_permit)

    @staticmethod
    def permit_record_id(row: dict[str, Any]) -> str:
        """One work permit: job, document, permit type and subtype.

        The id was the job number alone, and a job is an application that
        carries several permits: plumbing, mechanical and general work are
        each issued their own. One address matched 55 rows and stored 34
        (SA-12), and which permit of a job was kept was whichever arrived
        first. Read from NYC's feed on 2026-12-27 for that address: 106 rows
        are 58 jobs and 86 work permits. The other 20 rows are a permit
        issued again: 15 renewals, and 5 rows the dataset holds twice under
        two ``permit_si_no`` values and two date spellings. So
        ``permit_si_no`` is not the id: it would show those five twice.

        This is the form DOB writes a permit number in (``102011163-01-EW-OT``).
        "" when the row has no job number, and such a row is not stored.
        """
        job = str(row.get("job__") or "").strip()
        if not job:
            return ""
        rest = (row.get("job_doc___"), row.get("permit_type"), row.get("permit_subtype"))
        return "-".join([job, *(str(part).strip() for part in rest if part)])

    @classmethod
    def _issuance_order(cls, row: dict[str, Any]) -> tuple[int, date, int]:
        sequence = safe_int(row.get("permit_sequence__"))
        serial = safe_int(row.get("permit_si_no"))
        return (
            _LAST if sequence is None else sequence,
            cls._parse_nyc_date(row.get("issuance_date")) or date.max,
            _LAST if serial is None else serial,
        )

    @classmethod
    def first_issuances(cls, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """One row per work permit: the first time it was issued.

        The rule, in order: the lowest ``permit_sequence__`` (01 is the
        initial issue, 02 on are renewals), then the earliest issuance date,
        then the lowest ``permit_si_no``. The last only separates the rows
        the dataset holds twice, which differ in nothing a card shows. A
        renewal is the same permit with a later expiry, so it is not a card
        of its own; its date is not the date the permit was issued.

        Rows with no job number have no id and are passed through.
        """
        first: dict[str, dict[str, Any]] = {}
        no_id: list[dict[str, Any]] = []
        for row in rows:
            record_id = cls.permit_record_id(row)
            if not record_id:
                no_id.append(row)
            elif record_id not in first or cls._issuance_order(row) < cls._issuance_order(
                first[record_id]
            ):
                first[record_id] = row
        return [*first.values(), *no_id]

    def _parse_permit(self, row: dict[str, Any]) -> PropertyEventData:
        event_date = self._parse_nyc_date(row.get("issuance_date"))

        job_type = row.get("job_type", "")
        permit_type_raw = row.get("permit_type", "")
        # Map NYC DOB job types to human-readable labels
        job_type_labels = {
            "NB": "New Building",
            "A1": "Major Alteration",
            "A2": "Minor Alteration",
            "A3": "Minor Alteration",
            "DM": "Demolition",
        }
        readable_type = job_type_labels.get(job_type, permit_type_raw or "Permit")

        parts: list[str] = [readable_type]
        owner = row.get("owner_s_business_name")
        if owner:
            parts.append(f"— {owner[:80]}")
        filing = row.get("filing_status")
        if filing and filing != "INITIAL":
            parts.append(f"({filing})")

        house = (row.get("house__") or "").strip()
        street = (row.get("street_name") or "").strip()
        situs = f"{house} {street}".strip() or None

        return PropertyEventData(
            event_type=classify_permit(readable_type),
            event_date=event_date,
            sale_price=None,
            permit_type=readable_type,
            permit_description=None,
            permit_valuation=None,
            description=" ".join(parts),
            source="nyc_permits",
            source_record_id=self.permit_record_id(row),
            raw_data=row,
            situs_address=situs,
        )

    @staticmethod
    def _parse_nyc_date(value: str | None) -> date | None:
        """Parse NYC DOB date format: 'MM/DD/YYYY' or ISO-8601."""
        if not value:
            return None
        # Try ISO first (some fields use it)
        iso_result = parse_date(value)
        if iso_result:
            return iso_result
        # Try MM/DD/YYYY
        try:
            parts = value.split("/")
            if len(parts) == 3:
                month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
                return date(year, month, day)
        except (ValueError, TypeError, IndexError):
            pass
        return None


# ── What a sale row sold ──────────────────────────────────────────────────────


def sale_unit(
    source: str, source_record_id: str | None, raw_data: dict[str, Any] | None
) -> str | None:
    """The thing a sale row sold, so two sales can be known to be of one unit.

    One address is often many units: 1300 4TH ST SE is 129 priced lots in
    DC's layer. A price change means something only between two sales of
    the same one (NV-20). ``None`` when the source does not say, and a row
    with no unit is never paired with another.

    * DC: the SSL (square, suffix, lot), which is one condo unit.
    * NYC: block and lot, plus the apartment. A condo unit has its own lot.
      A co-op's units share the building's lot and differ only by the
      apartment, which NYC writes in ``apartment_number`` or after a comma
      in the address.
    """
    raw = raw_data or {}
    if source == "dc_sales":
        return source_record_id or None
    if source == "nyc_sales":
        block, lot = raw.get("block"), raw.get("lot")
        if not block or not lot:
            return None
        apartment = str(raw.get("apartment_number") or "").strip()
        if not apartment:
            apartment = str(raw.get("address") or "").partition(",")[2].strip()
        return f"{block}-{lot}-{apartment.upper()}"
    return None


# ── Shared epoch-ms date parser ──────────────────────────────────────────────


def _parse_epoch_ms(value: Any) -> date | None:
    """Parse an ArcGIS epoch-millisecond timestamp to a date."""
    if value is None:
        return None
    try:
        from datetime import datetime

        return datetime.fromtimestamp(int(value) / 1000, tz=UTC).date()
    except (ValueError, TypeError, OSError):
        return parse_date(str(value))


# ── Permit classification ─────────────────────────────────────────────────────


def classify_permit(raw_type: str) -> str:
    """Normalize a raw permit type string into our event_type enum."""
    raw = raw_type.upper()
    # Before the keyword checks: "RENEWAL" contains "NEW" and would
    # otherwise classify as a building permit.
    if "RENEWAL" in raw:
        return "permit_other"
    if "DEMO" in raw:
        return "permit_demolition"
    if "ELEC" in raw:
        return "permit_electrical"
    if "MECH" in raw:
        return "permit_mechanical"
    if "PLUM" in raw:
        return "permit_plumbing"
    if any(
        k in raw
        for k in (
            "BUILD",
            "BLDR",
            "NEW",
            "ADDITION",
            "REMODEL",
            "ALTERATION",
            "TENANT FINISH",
            "RENOVATION",
        )
    ):
        return "permit_building"
    return "permit_other"


# ── Adapter registry ──────────────────────────────────────────────────────────

# Keyed by county name and state FIPS. A county name is not unique: twelve
# states have an Adams County, and by name alone every one of them got
# Colorado's data source (NV-01).
COUNTY_ADAPTERS: dict[tuple[str, str], CountyAdapter] = {
    ("denver", "08"): DenverAdapter(),
    ("adams", "08"): AdamsCountyAdapter(),
    ("district of columbia", "11"): DCAdapter(),
    ("santa clara", "06"): SantaClaraAdapter(),
    ("new york", "36"): NewYorkCountyAdapter(),
}


def get_adapter_for_county(county: str, state_fips: str | None) -> CountyAdapter | None:
    """Return the adapter for this county in this state, or None.

    A parcel whose state is unknown gets None: the name alone cannot say
    which Adams County it is.
    """
    if not state_fips:
        return None
    normalized = county.lower().replace(" county", "").strip()
    return COUNTY_ADAPTERS.get((normalized, state_fips))


# Every source name an adapter writes, with the method that parses its rows.
_ROW_PARSERS: dict[str, Callable[[dict[str, Any]], PropertyEventData | None]] = {
    "denver_permits": DenverAdapter()._parse_permit,
    "adams_permits": AdamsCountyAdapter()._parse_permit,
    "dc_sales": DCAdapter()._parse_sale,
    "dc_permits": DCAdapter()._parse_permit,
    "san_jose_permits": SantaClaraAdapter()._parse_permit,
    "nyc_sales": NewYorkCountyAdapter()._parse_sale,
    "nyc_permits": NewYorkCountyAdapter()._parse_permit,
}


def stored_record_address(source: str, raw_data: dict[str, Any]) -> str | None:
    """A stored row's street address, read as its adapter read it when fetched.

    ``property_events`` has no address column: the address the matcher
    judged lives only in ``raw_data``, under a different field per source.
    Re-parsing the row is what keeps a re-check of stored rows on the same
    address the fetch saw. ``None`` for a source no adapter writes, or a row
    with no address.
    """
    parse = _ROW_PARSERS.get(source)
    if parse is None:
        return None
    event = parse(raw_data)
    return (event.situs_address or None) if event else None


def get_supported_counties() -> list[str]:
    """Return list of supported county names."""
    return [adapter.county_name for adapter in COUNTY_ADAPTERS.values()]


def get_supported_county_display_names() -> list[str]:
    """Return state-qualified county names for display in the UI."""
    return [adapter.display_name for adapter in COUNTY_ADAPTERS.values()]
