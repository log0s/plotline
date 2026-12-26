"""scripts/repair_stored_addresses.py (SP-2, SP-4): typed text to a Census address.

The script lives outside the backend package, so it is loaded by path. The
Census is never called: both lookups are replaced.
"""

from __future__ import annotations

import contextlib
import importlib.util
import sys
import uuid
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings
from app.services.geocoder import (
    AddressNotFoundError,
    GeocodeResult,
    GeocoderUnavailableError,
)

_HERE = Path(__file__).resolve()
_SCRIPT = next(
    p / "scripts" / "repair_stored_addresses.py"
    for p in _HERE.parents
    if (p / "scripts" / "repair_stored_addresses.py").exists()
)


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("repair_stored_addresses", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["repair_stored_addresses"] = module
    spec.loader.exec_module(module)
    return module


script = _load_script()

# Denver. One degree of latitude is about 111 km, so 0.0002 is about 22 m.
_LAT, _LON = 39.7405, -104.9527
_NEAR = (_LAT + 0.0002, _LON)
_OMAHA = (41.2565, -95.9345)

_FILLMORE = "1535 N FILLMORE ST, DENVER, CO, 80206"


def _parcel(
    db: Session, address: str, county: str | None = "Denver", state: str | None = "08"
) -> str:
    parcel_id = str(uuid.uuid4())
    db.execute(
        text(
            "INSERT INTO parcels"
            " (id, address, normalized_address, latitude, longitude, county, state_fips)"
            " VALUES (:id, :address, :address, :lat, :lon, :county, :state)"
        ),
        {
            "id": parcel_id,
            "address": address,
            "lat": _LAT,
            "lon": _LON,
            "county": county,
            "state": state,
        },
    )
    return parcel_id


def _stored(db: Session, parcel_id: str) -> str:
    return str(
        db.execute(
            text("SELECT normalized_address FROM parcels WHERE id = :id"), {"id": parcel_id}
        ).scalar_one()
    )


class Census:
    """Stands in for both lookups and records what was asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.zip_lookups = 0
        self.zip_code: str | None = "80206"
        self.answers: dict[str, GeocodeResult | Exception] = {}

    def answer(self, question: str, address: str, point: tuple[float, float] = _NEAR) -> None:
        self.answers[question] = GeocodeResult(
            normalized_address=address,
            latitude=point[0],
            longitude=point[1],
            census_tract_id=None,
            county=None,
            state_fips=None,
        )

    async def geocode_address(self, address: str, settings: Settings) -> GeocodeResult:
        self.asked.append(address)
        answer = self.answers.get(address, AddressNotFoundError(address))
        if isinstance(answer, Exception):
            raise answer
        return answer

    async def zip_at_point(
        self, latitude: float, longitude: float, settings: Settings
    ) -> str | None:
        self.zip_lookups += 1
        return self.zip_code


@pytest.fixture
def census(db: Session, monkeypatch: pytest.MonkeyPatch) -> Census:
    fake = Census()
    monkeypatch.setattr(script.geocoder, "geocode_address", fake.geocode_address)
    monkeypatch.setattr(script.geocoder, "zip_at_point", fake.zip_at_point)
    monkeypatch.setattr(script, "SessionLocal", lambda: contextlib.nullcontext(db))

    async def no_sleep(seconds: float) -> None:
        return None

    monkeypatch.setattr(script.asyncio, "sleep", no_sleep)
    return fake


def _run(monkeypatch: pytest.MonkeyPatch, *args: str) -> None:
    monkeypatch.setattr(sys, "argv", ["repair_stored_addresses.py", *args])
    script.main()


@pytest.mark.parametrize(
    ("address", "kind"),
    [
        ("1535 N FILLMORE ST, DENVER, CO, 80206", None),
        ("1535 fillmore str", "typed"),
        ("1600 Pennsylvania Ave NW, Washington, DC 20500", "typed"),
        ("1 world trade center, ny ny", "typed"),
        ("3246 Clay Street, Denver, Colorado 80211", "photon"),
        ("4321 12th Place Northeast, Washington, District of Columbia", "photon"),
        ("Cupertino, California 95014", "no house number"),
        ("South Lemay Avenue, Fort Collins, Colorado 80525", "no house number"),
    ],
)
def test_which_parcels_are_typed_text(address: str, kind: str | None) -> None:
    assert script.kind_of(address) == kind


def test_a_fragment_is_asked_for_with_the_zip_at_its_point(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """Sent as typed, the Census answers with the same street in another
    place, or with nothing (SP-3). Delete-the-fix: ask for ``verdict.old``."""
    parcel = _parcel(db, "1535 fillmore str")
    census.answer("1535 fillmore str, 80206", _FILLMORE)

    _run(monkeypatch)

    assert census.asked == ["1535 fillmore str, 80206"]
    out = capsys.readouterr().out
    assert f"{parcel}  typed  [Denver, 08]" in out
    assert "old: 1535 fillmore str" in out
    assert f"new: {_FILLMORE}" in out
    assert "22 m from the stored point" in out
    assert "TOTAL: 1 parcel(s) would change, 0 left alone" in out
    assert "--write --expect 1" in out
    assert f"requeue after the write:\n    {parcel}" in out
    assert _stored(db, parcel) == "1535 fillmore str"


def test_text_that_names_a_place_is_asked_for_as_it_stands(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch
) -> None:
    chip = "1437 Bannock St, Denver, CO 80202"
    _parcel(db, chip)
    census.answer(chip, "1437 BANNOCK ST, DENVER, CO, 80202")

    _run(monkeypatch)

    assert census.asked == [chip]
    assert census.zip_lookups == 0


def test_an_answer_far_from_the_stored_point_is_left_alone(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """The Census's 1535 Fillmore in Omaha is not this parcel. Delete-the-fix:
    drop the distance test and Omaha is written."""
    parcel = _parcel(db, "1535 fillmore str")
    census.answer("1535 fillmore str, 80206", "1535 FILLMORE ST, OMAHA, NE, 68102", _OMAHA)

    _run(monkeypatch)

    out = capsys.readouterr().out
    assert "left alone: asked as '1535 fillmore str, 80206', the Census put it" in out
    assert "from the stored point: 1535 FILLMORE ST, OMAHA, NE, 68102" in out
    assert "TOTAL: 0 parcel(s) would change, 1 left alone" in out

    _run(monkeypatch, "--write", "--expect", "0")
    assert _stored(db, parcel) == "1535 fillmore str"


def test_the_distance_is_a_block(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """99 m is the same house and 101 m is not; --max-distance-m moves the line."""
    _parcel(db, "1535 fillmore str")
    metre = 1 / 111_195
    census.answer("1535 fillmore str, 80206", _FILLMORE, (_LAT + 99 * metre, _LON))
    _run(monkeypatch)
    assert "TOTAL: 1 parcel(s) would change" in capsys.readouterr().out

    census.answer("1535 fillmore str, 80206", _FILLMORE, (_LAT + 101 * metre, _LON))
    _run(monkeypatch)
    assert "TOTAL: 0 parcel(s) would change, 1 left alone" in capsys.readouterr().out

    _run(monkeypatch, "--max-distance-m", "150")
    assert "TOTAL: 1 parcel(s) would change" in capsys.readouterr().out


def test_an_answer_for_another_house_number_is_left_alone(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    _parcel(db, "1535 fillmore str")
    census.answer("1535 fillmore str, 80206", "1537 N FILLMORE ST, DENVER, CO, 80206")

    _run(monkeypatch)

    out = capsys.readouterr().out
    assert "the Census answered for another house: 1537 N FILLMORE ST" in out
    assert "TOTAL: 0 parcel(s) would change, 1 left alone" in out


def test_no_match_and_no_zip_are_left_alone(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    _parcel(db, "1 world trade center, ny ny")
    _parcel(db, "3602 decatur")
    census.zip_code = None

    _run(monkeypatch)

    out = capsys.readouterr().out
    assert "left alone: the Census has no match for '1 world trade center, ny ny'" in out
    assert "left alone: it names no place, and its point lies in no ZIP code area" in out
    assert census.asked == ["1 world trade center, ny ny"]
    assert census.zip_lookups == 2


def test_a_half_typed_city_is_asked_for_again_with_the_zip(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """``..., Den`` names a place by its comma, and the Census knows no such
    city. The street line goes again with the ZIP at the stored point."""
    _parcel(db, "3602 Decatur St, Den")
    census.answer("3602 Decatur St, 80206", "3602 DECATUR ST, DENVER, CO, 80211")

    _run(monkeypatch)

    assert census.asked == ["3602 Decatur St, Den", "3602 Decatur St, 80206"]
    out = capsys.readouterr().out
    assert "new: 3602 DECATUR ST, DENVER, CO, 80211" in out
    assert "asked as '3602 Decatur St, 80206'" in out


def test_an_answer_that_is_taken_is_not_asked_for_again(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch
) -> None:
    _parcel(db, "3602 Decatur St, Denver")
    census.answer("3602 Decatur St, Denver", "3602 DECATUR ST, DENVER, CO, 80211")

    _run(monkeypatch)

    assert census.asked == ["3602 Decatur St, Denver"]
    assert census.zip_lookups == 0


def test_a_trailing_comma_is_not_sent(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch
) -> None:
    _parcel(db, "1535 fillmore str,")

    _run(monkeypatch)

    assert census.asked == ["1535 fillmore str, 80206"]


def test_only_typed_text_is_asked_about(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """A Census address is not a candidate. A place with no house number and
    a Photon name are listed and not asked."""
    _parcel(db, _FILLMORE)
    town = _parcel(db, "Cupertino, California 95014")
    photon = _parcel(db, "3246 Clay Street, Denver, Colorado 80211")

    _run(monkeypatch)

    assert census.asked == []
    out = capsys.readouterr().out
    assert "Asked the Census about 0 parcel(s)" in out
    assert "Not asked, no house number: 1 parcel(s)" in out
    assert f"{town}  Cupertino, California 95014" in out
    assert "Not asked, a Photon name, not typed text (--photon-named asks): 1 parcel(s)" in out
    assert f"{photon}  3246 Clay Street" in out


def test_a_photon_name_is_asked_about_on_request(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    name = "3246 Clay Street, Denver, Colorado 80211"
    parcel = _parcel(db, name)
    census.answer(name, "3246 CLAY ST, DENVER, CO, 80211")

    _run(monkeypatch, "--photon-named", "--write", "--expect", "1")

    assert census.asked == [name]
    assert _stored(db, parcel) == "3246 CLAY ST, DENVER, CO, 80211"


def test_parcel_narrows_the_run(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch
) -> None:
    _parcel(db, "1535 fillmore str")
    other = _parcel(db, "524 Whittier", "District of Columbia", "11")

    _run(monkeypatch, "--parcel", other)

    assert census.asked == ["524 Whittier, 80206"]


def test_write_changes_the_normalized_address_and_nothing_else(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    parcel = _parcel(db, "1535 fillmore str")
    untouched = _parcel(db, "3602 decatur")
    census.answer("1535 fillmore str, 80206", _FILLMORE)

    _run(monkeypatch, "--write", "--expect", "1")

    assert "Wrote 1 address(es)." in capsys.readouterr().out
    row = db.execute(
        text("SELECT address, normalized_address, latitude, longitude FROM parcels WHERE id = :id"),
        {"id": parcel},
    ).one()
    assert tuple(row) == ("1535 fillmore str", _FILLMORE, _LAT, _LON)
    assert _stored(db, untouched) == "3602 decatur"


@pytest.mark.parametrize("expect", ["0", "2"])
def test_write_refuses_when_the_count_is_not_the_dry_runs(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, expect: str
) -> None:
    """Delete-the-fix: drop the ``len(changes) != expect`` refusal and it writes."""
    parcel = _parcel(db, "1535 fillmore str")
    census.answer("1535 fillmore str, 80206", _FILLMORE)

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "--write", "--expect", expect)

    assert "REFUSING to write: 1 parcel(s) would change now" in str(exc.value)
    assert _stored(db, parcel) == "1535 fillmore str"


def test_a_census_outage_is_not_a_verdict(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """An outage is neither a change nor "left alone", and it stops the write
    even when the count happens to match."""
    ok = _parcel(db, "1535 fillmore str")
    _parcel(db, "3602 decatur")
    census.answer("1535 fillmore str, 80206", _FILLMORE)
    census.answers["3602 decatur, 80206"] = GeocoderUnavailableError("HTTP 503")

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch)
    assert exc.value.code == 1
    out = capsys.readouterr().out
    assert "NOT ASKED, the Census failed: HTTP 503" in out
    assert "TOTAL: 1 parcel(s) would change, 0 left alone, 1 the Census could not be asked" in out

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "--write", "--expect", "1")
    assert "REFUSING to write: the Census could not be asked about 1 parcel(s)" in str(exc.value)
    assert _stored(db, ok) == "1535 fillmore str"


def test_write_refuses_when_a_parcel_changed_since_it_was_read(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch
) -> None:
    _parcel(db, "1535 fillmore str")
    second = _parcel(db, "3602 decatur")
    census.answer("1535 fillmore str, 80206", _FILLMORE)
    census.answer("3602 decatur, 80206", "3602 DECATUR ST, DENVER, CO, 80211")
    candidates, holders = script.read_parcels(db)
    script.asyncio.run(script.judge_all(candidates, Settings(), script.MAX_DISTANCE_M))
    db.execute(
        text("UPDATE parcels SET normalized_address = 'someone else wrote this' WHERE id = :id"),
        {"id": second},
    )
    rolled_back: list[bool] = []
    monkeypatch.setattr(db, "rollback", lambda: rolled_back.append(True))
    monkeypatch.setattr(db, "commit", lambda: pytest.fail("committed a short write"))

    with pytest.raises(SystemExit) as exc:
        script.write_changes(db, candidates, 2)

    assert f"parcel {second} no longer stores the address" in str(exc.value)
    assert rolled_back == [True]


def test_an_address_another_parcel_holds_is_not_written(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    """A landing-page chip's parcel sits beside the Census's parcel for the
    same address: one house stored twice (NORM-6). Delete-the-fix: drop
    ``leave_twins_alone`` and the two read the same."""
    twin = _parcel(db, _FILLMORE)
    typed = _parcel(db, "1535 fillmore str")
    census.answer("1535 fillmore str, 80206", _FILLMORE)

    _run(monkeypatch, "--write", "--expect", "0")

    assert (
        f"left alone: parcel {twin} holds {_FILLMORE} already (NORM-6)" in capsys.readouterr().out
    )
    assert _stored(db, typed) == "1535 fillmore str"


def test_two_parcels_that_would_become_one_address_are_both_left_alone(
    db: Session, census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    first = _parcel(db, "1535 fillmore str")
    second = _parcel(db, "1535 fillmore")
    census.answer("1535 fillmore str, 80206", _FILLMORE)
    census.answer("1535 fillmore, 80206", _FILLMORE)

    _run(monkeypatch)

    out = capsys.readouterr().out
    assert f"left alone: parcel {second} holds {_FILLMORE} already (NORM-6)" in out
    assert f"left alone: parcel {first} holds {_FILLMORE} already (NORM-6)" in out
    assert "TOTAL: 0 parcel(s) would change, 2 left alone" in out


def test_write_needs_the_expected_count(
    census: Census, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "--write")

    assert exc.value.code == 2
    assert "--write needs --expect N" in capsys.readouterr().err
