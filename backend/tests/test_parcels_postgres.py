"""The 50 m parcel lookup, on real PostGIS (NV-03).

Every test in ``test_parcels.py`` replaces ``find_nearby_parcel``, and SQLite
has no ``ST_DWithin``, so until this file nothing executed the query. Here it
runs against a migrated PostgreSQL database: the distance is real metres and
the rows are real parcels.

Skipped without ``TEST_POSTGRES_URL``, and a failure rather than a skip in CI.
The database it names is never touched: the test migrates a throwaway one.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from alembic import command
from app.config import get_settings
from app.models.parcels import Parcel
from app.services.geocoder import GeocodeResult
from app.services.parcels import get_or_create_parcel
from tests.test_migrations_postgres import (
    _MAINTENANCE_URL,
    _alembic_config,
    _database_url,
    _temp_database,
    requires_postgres,
)

# One degree of latitude is about 111 km, so 0.0001 is about 11 m.
_LAT, _LON = 39.7391, -104.9847
_METRES = 0.0001 / 11.1


def test_the_parcel_lookup_is_not_silently_skipped() -> None:
    if os.environ.get("CI") and not _MAINTENANCE_URL:
        pytest.fail(
            "TEST_POSTGRES_URL is not set, so the PostGIS parcel test would skip. "
            "CI must run it; see .github/workflows/deploy.yml."
        )


@pytest.fixture
def pg() -> Iterator[Session]:
    with _temp_database() as url:
        with _database_url(url):
            command.upgrade(_alembic_config(), "head")
        engine = create_engine(url, poolclass=NullPool)
        try:
            with Session(engine) as session:
                yield session
        finally:
            engine.dispose()


def _search(db: Session, address: str, metres_north: float = 0.0) -> tuple[Parcel, bool]:
    result = GeocodeResult(
        normalized_address=address,
        latitude=_LAT + metres_north * _METRES,
        longitude=_LON,
        census_tract_id="08031000200",
        county="Denver",
        state_fips="08",
    )
    return get_or_create_parcel(db, address, result, get_settings())


@requires_postgres
def test_the_house_next_door_is_not_returned_as_your_address(pg: Session) -> None:
    """The finding: 22 m from 1437 Bannock returned 1437 Bannock."""
    bannock, _ = _search(pg, "1437 BANNOCK ST, DENVER, CO, 80202")

    neighbour, is_new = _search(pg, "1435 BANNOCK ST, DENVER, CO, 80202", metres_north=22)

    assert is_new is True
    assert neighbour.id != bannock.id
    assert neighbour.normalized_address == "1435 BANNOCK ST, DENVER, CO, 80202"


@requires_postgres
def test_the_same_house_number_nearby_is_the_same_parcel(pg: Session) -> None:
    """Photon and the Census spell one house two ways (NORM-6)."""
    bannock, _ = _search(pg, "1437 BANNOCK ST, DENVER, CO, 80202")

    again, is_new = _search(pg, "1437 Bannock Street, Denver, Colorado 80202", metres_north=22)

    assert is_new is False
    assert again.id == bannock.id


@requires_postgres
def test_the_same_house_number_beyond_the_radius_is_another_parcel(pg: Session) -> None:
    bannock, _ = _search(pg, "1437 BANNOCK ST, DENVER, CO, 80202")

    far, is_new = _search(pg, "1437 BANNOCK ST, DENVER, CO, 80202", metres_north=60)

    assert is_new is True
    assert far.id != bannock.id


@requires_postgres
def test_a_nearer_neighbour_does_not_hide_the_same_address(pg: Session) -> None:
    """The nearest row is not the answer when a farther one is the address."""
    bannock, _ = _search(pg, "1437 BANNOCK ST, DENVER, CO, 80202", metres_north=30)
    _search(pg, "1435 BANNOCK ST, DENVER, CO, 80202", metres_north=5)

    found, is_new = _search(pg, "1437 Bannock St, Denver, CO 80202")

    assert is_new is False
    assert found.id == bannock.id


@requires_postgres
def test_a_row_with_no_house_number_takes_only_its_own_address(pg: Session) -> None:
    """A bare street stored before AA4 must not answer for the houses on it."""
    street, _ = _search(pg, "Bannock Street, Denver, Colorado 80273")

    house, house_is_new = _search(pg, "1437 BANNOCK ST, DENVER, CO, 80202", metres_north=10)
    same, same_is_new = _search(pg, "bannock street,  denver, colorado 80273", metres_north=10)

    assert house_is_new is True
    assert house.id != street.id
    assert same_is_new is False
    assert same.id == street.id
