"""Demographics service layer.

Handles database operations for census_snapshots — upserts from the Census API
and queries for the demographics endpoint.

Uses raw SQL (like imagery.py) to keep things SQLite-compatible for tests.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import text as sa_text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@dataclass
class CensusSnapshotRow:
    """Lightweight row representation, avoids ORM for test compatibility."""

    id: uuid.UUID
    parcel_id: uuid.UUID
    tract_fips: str
    dataset: str
    year: int
    total_population: int | None = None
    median_household_income: int | None = None
    median_home_value: int | None = None
    median_year_built: int | None = None
    total_housing_units: int | None = None
    occupied_housing_units: int | None = None
    owner_occupied_units: int | None = None
    renter_occupied_units: int | None = None
    vacancy_rate: float | None = None
    median_age: float | None = None
    median_gross_rent: int | None = None
    raw_data: dict[str, Any] | None = None


def upsert_census_snapshot(
    db: Session,
    *,
    parcel_id: uuid.UUID,
    tract_fips: str,
    dataset: str,
    year: int,
    data: dict[str, Any],
    raw_data: dict[str, Any] | None = None,
) -> bool:
    """Insert a census snapshot, updating on conflict (idempotent).

    ``tract_fips`` is refreshed alongside the values: the conflict target is
    (parcel_id, dataset, year), so a re-run that resolves a different ancestor
    tract for the year must relabel the row it refreshes, or the row would
    carry one tract's label over another tract's numbers.

    ``updated_at`` moves on every conflict, including an idempotent re-run
    that resolves to identical values — a heal is provable by "the row was
    touched", not by "the row's values differ", since a value that was
    already correct touching-but-unchanged is still evidence the heal ran.

    Returns True if a row was inserted/updated.
    """
    vacancy_rate: float | None = None
    total_housing = data.get("total_housing_units")
    occupied = data.get("occupied_housing_units")
    vacant = data.get("vacant_housing_units")
    if total_housing and total_housing > 0:
        if vacant is not None:
            vacancy_rate = round(vacant / total_housing, 4)
        elif occupied is not None:
            vacancy_rate = round((total_housing - occupied) / total_housing, 4)

    snap_id = uuid.uuid4()
    now = datetime.now(tz=UTC).isoformat()

    sql = sa_text(
        """
        INSERT INTO census_snapshots
            (id, parcel_id, tract_fips, dataset, year,
             total_population, median_household_income, median_home_value,
             median_year_built, total_housing_units, occupied_housing_units,
             owner_occupied_units, renter_occupied_units, vacancy_rate,
             median_age, median_gross_rent, raw_data, updated_at)
        VALUES
            (:id, :parcel_id, :tract_fips, :dataset, :year,
             :total_population, :median_household_income, :median_home_value,
             :median_year_built, :total_housing_units, :occupied_housing_units,
             :owner_occupied_units, :renter_occupied_units, :vacancy_rate,
             :median_age, :median_gross_rent, :raw_data, :updated_at)
        ON CONFLICT (parcel_id, dataset, year) DO UPDATE SET
            tract_fips = EXCLUDED.tract_fips,
            total_population = EXCLUDED.total_population,
            median_household_income = EXCLUDED.median_household_income,
            median_home_value = EXCLUDED.median_home_value,
            median_year_built = EXCLUDED.median_year_built,
            total_housing_units = EXCLUDED.total_housing_units,
            occupied_housing_units = EXCLUDED.occupied_housing_units,
            owner_occupied_units = EXCLUDED.owner_occupied_units,
            renter_occupied_units = EXCLUDED.renter_occupied_units,
            vacancy_rate = EXCLUDED.vacancy_rate,
            median_age = EXCLUDED.median_age,
            median_gross_rent = EXCLUDED.median_gross_rent,
            raw_data = EXCLUDED.raw_data,
            updated_at = EXCLUDED.updated_at
        """
    )

    import json

    params = {
        "id": str(snap_id),
        "parcel_id": str(parcel_id),
        "tract_fips": tract_fips,
        "dataset": dataset,
        "year": year,
        "total_population": data.get("total_population"),
        "median_household_income": data.get("median_household_income"),
        "median_home_value": data.get("median_home_value"),
        "median_year_built": data.get("median_year_built"),
        "total_housing_units": data.get("total_housing_units"),
        "occupied_housing_units": data.get("occupied_housing_units"),
        "owner_occupied_units": data.get("owner_occupied_units"),
        "renter_occupied_units": data.get("renter_occupied_units"),
        "vacancy_rate": vacancy_rate,
        "median_age": data.get("median_age"),
        "median_gross_rent": data.get("median_gross_rent"),
        "raw_data": json.dumps(raw_data) if raw_data else None,
        "updated_at": now,
    }

    db.execute(sql, params)
    db.commit()
    return True


def count_census_snapshots(
    db: Session,
    parcel_id: uuid.UUID,
) -> int:
    """Return the total number of census snapshots for a parcel."""
    row = db.execute(
        sa_text("SELECT COUNT(*) FROM census_snapshots WHERE parcel_id = :parcel_id"),
        {"parcel_id": str(parcel_id)},
    ).scalar()
    return int(row or 0)


def get_census_snapshots(
    db: Session,
    parcel_id: uuid.UUID,
) -> list[CensusSnapshotRow]:
    """Return all census snapshots for a parcel, sorted by year ascending."""
    sql = sa_text(
        """
        SELECT id, parcel_id, tract_fips, dataset, year,
               total_population, median_household_income, median_home_value,
               median_year_built, total_housing_units, occupied_housing_units,
               owner_occupied_units, renter_occupied_units, vacancy_rate,
               median_age, median_gross_rent, raw_data
        FROM census_snapshots
        WHERE parcel_id = :parcel_id
        ORDER BY year ASC
        """
    )

    rows = db.execute(sql, {"parcel_id": str(parcel_id)}).mappings().all()
    results = []
    for row in rows:
        raw = row["raw_data"]
        if isinstance(raw, str):
            import json

            raw = json.loads(raw)
        results.append(
            CensusSnapshotRow(
                id=uuid.UUID(str(row["id"])),
                parcel_id=uuid.UUID(str(row["parcel_id"])),
                tract_fips=row["tract_fips"],
                dataset=row["dataset"],
                year=row["year"],
                total_population=row["total_population"],
                median_household_income=row["median_household_income"],
                median_home_value=row["median_home_value"],
                median_year_built=row["median_year_built"],
                total_housing_units=row["total_housing_units"],
                occupied_housing_units=row["occupied_housing_units"],
                owner_occupied_units=row["owner_occupied_units"],
                renter_occupied_units=row["renter_occupied_units"],
                vacancy_rate=row["vacancy_rate"],
                median_age=row["median_age"],
                median_gross_rent=row["median_gross_rent"],
                raw_data=raw,
            )
        )
    return results


# States whose county-equivalent codes were replaced without any tract being
# redrawn. Connecticut's eight counties became nine planning regions in ACS
# 2022: Orange CT is 09009157100 through 2021 and 09170157100 after, the same
# tract 1571 (``census.py``'s vintage map cites the Census Bureau's notice).
_RECODED_PARENT_STATES = frozenset({"09"})


def geography_key(tract_fips: str) -> str:
    """What two snapshots must share to describe the same area.

    Served on every snapshot as ``geography``, so the page's charts split a
    series by the rule the sentences use.

    The whole FIPS, except where the county part changed by recode alone
    (NV-22): there the state and the tract code are the geography. One
    parcel's series cannot cross a real county line, so dropping the county
    part cannot join two different tracts.
    """
    if tract_fips[:2] in _RECODED_PARENT_STATES:
        return tract_fips[:2] + tract_fips[5:]
    return tract_fips


def find_tract_runs(
    snapshots: list[CensusSnapshotRow],
) -> list[list[CensusSnapshotRow]]:
    """Split year-ascending snapshots into runs sharing one tract geography.

    More than one run means the tract was redrawn somewhere in the series, so
    counts either side of the seam describe different areas.
    """
    runs: list[list[CensusSnapshotRow]] = []
    for snap in snapshots:
        if runs and geography_key(runs[-1][-1].tract_fips) == geography_key(snap.tract_fips):
            runs[-1].append(snap)
        else:
            runs.append([snap])
    return runs


def _comparable_span(
    snapshots: list[CensusSnapshotRow],
) -> tuple[list[CensusSnapshotRow], str]:
    """Return the longest single-geography run plus wording that scopes it.

    Every subtitle is a delta, and a delta computed across a tract split is
    fiction — the 2020 Denver split alone would report a 48% housing "decline"
    that is only a smaller polygon.  Ties go to the more recent run.  The
    suffix is empty when the series never changes geography.
    """
    runs = find_tract_runs(snapshots)
    if len(runs) <= 1:
        return snapshots, ""

    best = runs[0]
    for run in runs[1:]:
        if len(run) >= len(best):
            best = run

    if best[-1] is snapshots[-1]:
        return best, ", within current tract boundaries"

    # The run ends at a seam: name the year the boundaries changed.
    break_year = snapshots[snapshots.index(best[-1]) + 1].year
    return best, f", before the {break_year} tract boundary change"


def _trend_phrase(pct: int, up: str, down: str) -> str:
    """The verb and size of a rounded change: "grew 12%", "declined 3%".

    A change that rounds to zero is "held steady". Choosing the verb by
    ``pct > 0`` alone called 0.4% growth "declined 0%" (L12).
    """
    if pct == 0:
        return "held steady"
    return f"{up if pct > 0 else down} {abs(pct)}%"


def compute_subtitles(snapshots: list[CensusSnapshotRow]) -> list[str]:
    """Generate interpretive subtitle strings from census data trends.

    Returns a list of plain-English observations about the data.
    """
    if not snapshots:
        return []

    # Trends compare two years and so must stay inside one geography; the
    # latest-value subtitles below describe a single year and use the full
    # series.
    span, scope = _comparable_span(snapshots)

    subtitles: list[str] = []

    # Population trend. A count of 0 is an answer, not a missing one (UR-S7):
    # a tract that emptied ends at 0, and the trend says so. Only the year a
    # percentage is measured from has to be above 0, so that is the first
    # year that is.
    pop_points = [(s.year, s.total_population) for s in span if s.total_population is not None]
    base = next(((year, pop) for year, pop in pop_points if pop > 0), None)
    if base is not None and pop_points[-1][0] > base[0]:
        first_year, first_pop = base
        last_pop = pop_points[-1][1]
        pct = round(((last_pop - first_pop) / first_pop) * 100)
        subtitles.append(
            f"Population {_trend_phrase(pct, 'grew', 'declined')} since {first_year} "
            f"({first_pop:,} → {last_pop:,}){scope}"
        )

    # Home value trend (ACS only). Truthiness is kept here and on the two
    # latest-value lines below: a median of 0 dollars, age 0 or year 0 is the
    # Census saying it has no median, not a value (UR-S7's grep).
    value_points = [
        (s.year, s.median_home_value) for s in span if s.median_home_value and s.dataset == "acs5"
    ]
    if len(value_points) >= 2:
        first_year, first_val = value_points[0]
        last_year, last_val = value_points[-1]
        if first_val > 0:
            pct = round(((last_val - first_val) / first_val) * 100)
            subtitles.append(
                f"Median home value {_trend_phrase(pct, 'rose', 'fell')} since {first_year} "
                f"(${first_val:,} → ${last_val:,}, nominal){scope}"
            )

    # Ownership shift. No owner-occupied home is 0%, a real share (UR-S7):
    # testing the count's truthiness dropped the year, and a tract that went
    # from 30% to 0% reported the shift to its last year above 0. Only the
    # occupied count has to be above 0, because it is the divisor.
    owner_points = [
        (s.year, s.owner_occupied_units, s.occupied_housing_units)
        for s in span
        if s.owner_occupied_units is not None and s.occupied_housing_units
    ]
    if len(owner_points) >= 2:
        _, first_own, first_occ = owner_points[0]
        _, last_own, last_occ = owner_points[-1]
        first_pct = round(first_own / first_occ * 100)
        last_pct = round(last_own / last_occ * 100)
        if abs(first_pct - last_pct) >= 3:
            subtitles.append(f"Owner-occupied shifted from {first_pct}% to {last_pct}%{scope}")

    # Median age (latest)
    latest_age = next(
        (s.median_age for s in reversed(snapshots) if s.median_age),
        None,
    )
    if latest_age:
        subtitles.append(f"Median resident age: {latest_age:.1f}")

    # Median year built (latest)
    latest_built = next(
        (s.median_year_built for s in reversed(snapshots) if s.median_year_built),
        None,
    )
    if latest_built:
        subtitles.append(f"Typical home built in {latest_built}")

    return subtitles
