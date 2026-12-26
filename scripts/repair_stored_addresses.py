#!/usr/bin/env python3
"""Give a parcel that stores typed text its Census address (SP-2, SP-4).

From 2026-06-16 to 2026-08-22 the reverse fallback stored the request's own
text as ``normalized_address``: ``1535 fillmore str``, ``524 Whittier``. The
county feeds are matched on that column, so such a parcel matches on less
than an address, or on nothing. The point stored beside the text is the
suggestion the visitor picked, and is the one thing here that says which
house was meant.

For each such parcel this asks the Census for the stored text and takes the
answer only where it is that house:

* **The text is asked for with a place.** Text that names no city, state or
  ZIP is not sent as it stands, because the Census answers with the same
  street somewhere else (SP-3). The Census is asked which ZIP code area the
  stored point lies in, and the street line is sent with that ZIP:
  ``1535 fillmore str, 80206``. Text that does name a place is asked for as
  it stands first, and with the ZIP only if that answer is not taken: a
  visitor who stopped typing in the middle of the city left ``..., Norw``.
* **The answer keeps the house number** the stored text begins with.
* **The answer's point is within ``MAX_DISTANCE_M`` of the stored point.**
* **No other parcel holds the answer.** Where one does, the two are one
  house stored twice (NORM-6), and which to keep is not decided here.

Only ``normalized_address`` is written. The point, the county and the tract
stay as they are: they were read from the stored point, and the imagery was
fetched for it. A parcel left alone is not touched in any way.

Which parcels: every one whose ``normalized_address`` is not a Census
matched address and begins with a house number. One that is a Photon
display name (it ends in a spelled-out state) is typed by nobody, and is
only listed unless ``--photon-named`` is passed. One with no house number is
not a property and is only counted; ``delete_non_property_parcels.py`` is
the tool for those.

Dry run is the default. It prints, for each parcel id, the stored address,
then either the Census address with what was asked and the distance, or why
the parcel was left alone. Nothing is written.

Writing takes ``--write --expect N``, where N is the number of changes the
dry run printed. The Census is asked again, and the run refuses, writing
nothing, if the number of changes is not N, if any parcel could not be
asked, or if a parcel no longer stores the address the Census was asked
for. A Census outage is never read as "left alone".

Writing does not re-run the property feeds. The dry run ends with the
changed parcels that are in a county with an adapter: requeue those, full
scope, after the write.

    python scripts/repair_stored_addresses.py
    python scripts/repair_stored_addresses.py --parcel <uuid> [--parcel <uuid>]
    python scripts/repair_stored_addresses.py --write --expect <N>
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import math
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import SessionLocal
from app.logging_config import configure_script_logging
from app.services import geocoder
from app.services.address_normalizer import (
    has_city_state_or_zip,
    house_number,
    state_name_width,
)
from app.services.county_adapters import get_adapter_for_county

logger = logging.getLogger("repair_stored_addresses")

# How far the Census's point may lie from the stored one.
#
# They are two measurements of one house. The stored point is Photon's and
# sits on the building. The Census's is interpolated along the block's
# address range and set off from the street's centre line, so it slides
# along the block and stops short of a deep lot. Half a short block of slide
# and a setback come to some tens of metres.
#
# A wrong answer is the same number on the same street name elsewhere.
# Another town is kilometres off. The near miss is the other half of a split
# street: 20 N Main and 20 S Main face each other across the zero line, about
# a block apart. 100 m is one short city block (Denver's are 80 m by 120 m),
# and twice the 50 m inside which a new search is taken to be the stored
# parcel (``parcel_dedup_radius_meters``).
#
# ASSUMPTION: a right answer is within a block, and a wrong one is not.
# Both halves have a known exception, and the dry run prints what is needed
# to see each:
#
# * A landing-page chip's stored point was typed by hand, not served by
#   Photon. The local database's four are 75 m to 233 m from the Census's
#   point for the same full address (read 2026-12-26). One left alone for
#   its distance prints the distance and the Census's answer, and can be
#   taken alone with --parcel and --max-distance-m.
# * A house number under 100 on a split street: 20 N Main and 20 S Main can
#   be 50 m apart, and the distance cannot tell them. Read the old and the
#   new address of any such change before writing.
MAX_DISTANCE_M = 100.0

# The Census's matchedAddress: upper case, in four comma parts. The same
# pattern the 2026-12 counts were made with (search-right-place REPORT.md).
_CENSUS_ADDRESS = re.compile(r"^[0-9A-Z][0-9A-Z .&/-]*, [A-Z][A-Z .-]*, [A-Z][A-Z], [0-9]{5}$")

_ZIP = re.compile(r"^\d{5}(?:-\d{4})?$")

_PARCELS = text(
    """
    SELECT id, normalized_address, latitude, longitude, county, state_fips
    FROM parcels
    WHERE normalized_address IS NOT NULL
    ORDER BY created_at, id
    """
)

_UPDATE = text(
    "UPDATE parcels SET normalized_address = :new WHERE id = :id AND normalized_address = :old"
)


@dataclass
class Verdict:
    parcel_id: str
    kind: str
    old: str
    latitude: float
    longitude: float
    county: str
    supported: bool
    asked: str | None = None
    new: str | None = None
    distance_m: float | None = None
    left_alone: list[str] = field(default_factory=list)
    not_asked: str | None = None

    @property
    def changes(self) -> bool:
        return self.new is not None and not self.left_alone and self.not_asked is None


def is_photon_name(address: str) -> bool:
    """A Photon display name ends in a spelled-out state: ``..., Colorado 80206``."""
    words = address.upper().replace(",", " ").split()
    if words and _ZIP.match(words[-1]):
        words = words[:-1]
    return "," in address and state_name_width(words) > 0


def kind_of(address: str) -> str | None:
    """``typed``, ``photon`` or ``no house number``; None for a Census address."""
    if _CENSUS_ADDRESS.match(address):
        return None
    if house_number(address) is None:
        return "no house number"
    return "photon" if is_photon_name(address) else "typed"


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * 6_371_000.0 * math.asin(math.sqrt(a))


def read_parcels(db: Session) -> tuple[list[Verdict], dict[str, list[str]]]:
    """Every parcel that does not store a Census address, and who stores what."""
    candidates: list[Verdict] = []
    holders: dict[str, list[str]] = {}
    for row in db.execute(_PARCELS).mappings():
        address = row["normalized_address"]
        holders.setdefault(address, []).append(str(row["id"]))
        kind = kind_of(address)
        if kind is None:
            continue
        county, state_fips = row["county"], row["state_fips"]
        candidates.append(
            Verdict(
                parcel_id=str(row["id"]),
                kind=kind,
                old=address,
                latitude=float(row["latitude"]),
                longitude=float(row["longitude"]),
                county=f"{county or 'no county'}, {state_fips or 'no state'}",
                supported=bool(county) and get_adapter_for_county(county, state_fips) is not None,
            )
        )
    return candidates, holders


async def questions(verdict: Verdict, settings: Settings) -> AsyncIterator[str]:
    """What to ask the Census for, best first. The ZIP is looked up only if needed."""
    if has_city_state_or_zip(verdict.old):
        yield verdict.old
    zip_code = await geocoder.zip_at_point(verdict.latitude, verdict.longitude, settings)
    if zip_code is not None:
        yield f"{verdict.old.split(',')[0].strip()}, {zip_code}"


async def judge(verdict: Verdict, settings: Settings, max_distance_m: float) -> None:
    """Ask the Census for one parcel's stored text and record what came of it."""
    refusals: list[str] = []
    async for question in questions(verdict, settings):
        try:
            answer = await geocoder.geocode_address(question, settings)
        except geocoder.AddressNotFoundError:
            refusals.append(f"the Census has no match for {question!r}")
            continue
        new = answer.normalized_address
        distance = distance_m(
            verdict.latitude, verdict.longitude, answer.latitude, answer.longitude
        )
        if house_number(new) != house_number(verdict.old):
            refusals.append(f"asked as {question!r}, the Census answered for another house: {new}")
        elif distance > max_distance_m:
            refusals.append(
                f"asked as {question!r}, the Census put it {distance:,.0f} m "
                f"from the stored point: {new}"
            )
        else:
            verdict.asked, verdict.new, verdict.distance_m = question, new, distance
            return
    verdict.left_alone = refusals or ["it names no place, and its point lies in no ZIP code area"]


async def judge_all(
    verdicts: list[Verdict],
    settings: Settings,
    max_distance_m: float,
    pause_s: float = 0.5,
) -> None:
    for i, verdict in enumerate(verdicts):
        try:
            await judge(verdict, settings, max_distance_m)
        except geocoder.GeocoderUnavailableError as exc:
            verdict.not_asked = str(exc)
        if i < len(verdicts) - 1:
            await asyncio.sleep(pause_s)


def leave_twins_alone(verdicts: list[Verdict], holders: dict[str, list[str]]) -> None:
    """Do not write an address another parcel holds, or is about to.

    The two are one house stored twice (NORM-6). Writing would make them
    read the same and settle nothing: which of the two to keep is not this
    script's decision.
    """
    after = {address: list(ids) for address, ids in holders.items()}
    changing = [v for v in verdicts if v.changes and v.new]
    for v in changing:
        after.setdefault(str(v.new), []).append(v.parcel_id)
    for v in changing:
        twins = [pid for pid in after[str(v.new)] if pid != v.parcel_id]
        if twins:
            v.left_alone = [f"parcel {twin} holds {v.new} already (NORM-6)" for twin in twins]


def print_report(verdicts: list[Verdict], skipped: dict[str, list[Verdict]]) -> list[Verdict]:
    changes = [v for v in verdicts if v.changes]
    print(
        f"Asked the Census about {len(verdicts)} parcel(s) "
        f"with the code in image {get_settings().git_sha}."
    )
    for v in verdicts:
        print(f"\n{v.parcel_id}  {v.kind}  [{v.county}]")
        print(f"    old: {v.old}")
        if v.not_asked:
            print(f"    NOT ASKED, the Census failed: {v.not_asked}")
        elif v.left_alone:
            for reason in v.left_alone:
                print(f"    left alone: {reason}")
        else:
            print(f"    new: {v.new}")
            print(f"    asked as {v.asked!r}; {v.distance_m:,.0f} m from the stored point")

    for kind, rows in skipped.items():
        if not rows:
            continue
        print(f"\nNot asked, {kind}: {len(rows)} parcel(s)")
        for v in rows:
            print(f"    {v.parcel_id}  {v.old}")

    not_asked = sum(1 for v in verdicts if v.not_asked)
    left_alone = sum(1 for v in verdicts if v.left_alone)
    print(
        f"\nTOTAL: {len(changes)} parcel(s) would change, {left_alone} left alone, "
        f"{not_asked} the Census could not be asked about."
    )
    requeue = [v.parcel_id for v in changes if v.supported]
    if requeue:
        print(f"\nChanging, in a county with an adapter ({len(requeue)}); requeue after the write:")
        print("    " + " ".join(requeue))
    return changes


def write_changes(db: Session, changes: list[Verdict], expect: int) -> int:
    """Write every change, or raise and write nothing."""
    if len(changes) != expect:
        raise SystemExit(
            f"REFUSING to write: {len(changes)} parcel(s) would change now, and "
            f"--expect says {expect}. Run the dry run again and read it."
        )
    for v in changes:
        result = db.execute(_UPDATE, {"new": v.new, "id": v.parcel_id, "old": v.old})
        updated: int = result.rowcount  # type: ignore[attr-defined]  # text() returns a CursorResult, which has rowcount
        if updated != 1:
            db.rollback()
            raise SystemExit(
                f"REFUSING to commit: parcel {v.parcel_id} no longer stores the address "
                "the Census was asked for. Rolled back; nothing is written."
            )
    db.commit()
    for v in changes:
        logger.info(
            "Stored address repaired",
            extra={
                "parcel_id": v.parcel_id,
                "old": v.old,
                "new": v.new,
                "distance_m": round(v.distance_m or 0.0),
            },
        )
    return len(changes)


def main() -> None:
    configure_script_logging()

    parser = argparse.ArgumentParser(
        description="Give parcels that store typed text their Census address"
    )
    parser.add_argument("--parcel", action="append", help="Only this parcel id. Repeatable.")
    parser.add_argument(
        "--photon-named",
        action="store_true",
        help="Also ask about parcels that store a Photon display name.",
    )
    parser.add_argument(
        "--max-distance-m",
        type=float,
        default=MAX_DISTANCE_M,
        help=f"How far the Census's point may lie from the stored one. Default {MAX_DISTANCE_M:g}.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write the changes. Without it this is a dry run.",
    )
    parser.add_argument(
        "--expect",
        type=int,
        help="The number of changes the dry run printed. Required with --write; "
        "the run refuses if the number is different now.",
    )
    args = parser.parse_args()
    if args.write and args.expect is None:
        parser.error("--write needs --expect N, the number of changes the dry run printed")
    if args.expect is not None and not args.write:
        parser.error("--expect only means something with --write")

    with SessionLocal() as db:
        candidates, holders = read_parcels(db)
    if args.parcel:
        wanted = set(args.parcel)
        candidates = [v for v in candidates if v.parcel_id in wanted]

    asked_kinds = {"typed", "photon"} if args.photon_named else {"typed"}
    verdicts = [v for v in candidates if v.kind in asked_kinds]
    skipped = {
        "a Photon name, not typed text (--photon-named asks)": [
            v for v in candidates if v.kind == "photon" and v.kind not in asked_kinds
        ],
        "no house number": [v for v in candidates if v.kind == "no house number"],
    }

    asyncio.run(judge_all(verdicts, get_settings(), args.max_distance_m))
    leave_twins_alone(verdicts, holders)
    changes = print_report(verdicts, skipped)
    not_asked = sum(1 for v in verdicts if v.not_asked)

    if not args.write:
        print(
            "\nDry run: nothing written. To write exactly these changes, pass the same "
            f"flags again with: --write --expect {len(changes)}"
        )
        if not_asked:
            raise SystemExit(1)
        return
    if not_asked:
        raise SystemExit(
            f"REFUSING to write: the Census could not be asked about {not_asked} parcel(s). "
            "Nothing is written. Run it again when the Census answers."
        )
    with SessionLocal() as db:
        written = write_changes(db, changes, args.expect)
    print(f"\nWrote {written} address(es).")


if __name__ == "__main__":
    main()
