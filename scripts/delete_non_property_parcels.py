#!/usr/bin/env python3
"""Delete parcels that are not properties, with everything that hangs on them (AA4, SP-2).

Before 2026-12-26 (AA4) a picked suggestion with no house number became a
parcel: a town, a street, a forest, an airport terminal. Every source was
run against its point, and its county's feeds are still asked for it on
every run. Nothing removes such a row.

What a parcel id is referenced by, and so what this deletes, children
first, in one transaction:

1. ``timeline_task_years``     through its task
2. ``timeline_request_tasks``  through its request
3. ``timeline_requests``
4. ``parcel_scenes``
5. ``census_snapshots``
6. ``property_events``
7. ``parcels``

Every one of those foreign keys cascades in production (read 2026-12-26),
so deleting the parcel alone would remove the same rows. They are deleted
by name so that each is counted, and so that the count is what ``--expect``
checks.

Not deleted:

* ``featured_locations``. It cascades too, which is why a featured parcel
  is refused: deleting one would take a card off the landing page.
* ``scenes``. A scene is stored once however many parcels serve it, and
  ``parcel_scenes`` points at it, not the other way round. It stays, as in
  ``remove_uncovered_snapshots.py``.

Nothing outside the database holds a parcel id: no Redis key, no file, and
a queued job carries a request id. A bookmarked ``/explore/<id>`` answers
"Parcel not found" afterwards.

Refused, and one refusal stops the whole run:

* an id that is not a parcel;
* a featured parcel, and one whose street line is a seeded address
  (``seed.py``, ``seed_featured.py``);
* a parcel with a request queued or processing: a worker may be writing
  rows for it;
* a parcel whose address has a house number, unless
  ``--allow-house-number``: that is a property;
* on PostgreSQL, a table that references ``parcels`` and is not in the
  list above. A migration added it after this script was written.

Dry run is the default. With no ids it lists every parcel with no house
number; with ids, those. It prints the row counts by table for each parcel
and deletes nothing.

Deleting takes ``--delete --expect N`` and the ids, where N is the total
the dry run printed. The parcels are locked and counted again inside the
deleting transaction, and the run refuses, deleting nothing, if that count
is not N or if the DELETEs report a different number of rows.

    python scripts/delete_non_property_parcels.py
    python scripts/delete_non_property_parcels.py <uuid> [<uuid> ...]
    python scripts/delete_non_property_parcels.py --delete --expect <N> <uuid> [<uuid> ...]
"""

from __future__ import annotations

import argparse
import logging
import uuid
from dataclasses import dataclass, field

from seed import SEED_ADDRESSES
from seed_featured import FEATURED_LOCATIONS
from sqlalchemy import TextClause, bindparam, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.logging_config import configure_script_logging
from app.services.address_normalizer import house_number, normalize_address

logger = logging.getLogger("delete_non_property_parcels")

_OF_REQUESTS = "SELECT id FROM timeline_requests WHERE parcel_id IN :ids"

# Children first. The order is the order of deletion.
TABLES: tuple[tuple[str, str], ...] = (
    (
        "timeline_task_years",
        "task_id IN (SELECT id FROM timeline_request_tasks"
        f" WHERE timeline_request_id IN ({_OF_REQUESTS}))",
    ),
    ("timeline_request_tasks", f"timeline_request_id IN ({_OF_REQUESTS})"),
    ("timeline_requests", "parcel_id IN :ids"),
    ("parcel_scenes", "parcel_id IN :ids"),
    ("census_snapshots", "parcel_id IN :ids"),
    ("property_events", "parcel_id IN :ids"),
    ("parcels", "id IN :ids"),
)

# Every table that reaches parcels through foreign keys, however far down.
_REFERENCING = text(
    """
    WITH RECURSIVE referencing AS (
        SELECT conrelid FROM pg_constraint
        WHERE contype = 'f' AND confrelid = 'parcels'::regclass
        UNION
        SELECT c.conrelid FROM pg_constraint c
        JOIN referencing r ON c.confrelid = r.conrelid
        WHERE c.contype = 'f'
    )
    SELECT conrelid::regclass::text FROM referencing
    """
)


def _street(address: str | None) -> str:
    return normalize_address((address or "").split(",", 1)[0])


_SEEDED = {_street(a) for a in SEED_ADDRESSES} | {
    _street(str(loc["address"])) for loc in FEATURED_LOCATIONS
}


@dataclass
class ParcelRows:
    parcel_id: str
    address: str = ""
    county: str = ""
    counts: dict[str, int] = field(default_factory=dict)
    refusals: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return sum(self.counts.values())


def _ids(sql: str) -> TextClause:
    return text(sql).bindparams(bindparam("ids", expanding=True))


def _count(db: Session, table: str, where: str, ids: list[str]) -> int:
    return int(
        db.execute(_ids(f"SELECT count(*) FROM {table} WHERE {where}"), {"ids": ids}).scalar_one()
    )


def unknown_tables(db: Session) -> list[str]:
    """Tables that reference parcels and that this script would not delete from."""
    if db.get_bind().dialect.name != "postgresql":
        return []
    known = {table for table, _ in TABLES} | {"featured_locations"}
    return sorted({row[0] for row in db.execute(_REFERENCING)} - known)


def parcels_without_a_house_number(db: Session) -> list[str]:
    rows = db.execute(
        text("SELECT id, coalesce(normalized_address, address) FROM parcels ORDER BY created_at")
    )
    return [str(pid) for pid, address in rows if house_number(address) is None]


def survey(db: Session, ids: list[str], allow_house_number: bool) -> list[ParcelRows]:
    """Count each parcel's rows by table and say why any may not be deleted."""
    surveyed = []
    for parcel_id in ids:
        row = db.execute(
            text(
                "SELECT address, normalized_address, county, state_fips FROM parcels WHERE id = :id"
            ),
            {"id": parcel_id},
        ).first()
        if row is None:
            surveyed.append(ParcelRows(parcel_id, refusals=["no such parcel"]))
            continue
        address, normalized, county, state_fips = row
        parcel = ParcelRows(
            parcel_id,
            address=normalized or address,
            county=f"{county or 'no county'}, {state_fips or 'no state'}",
            counts={table: _count(db, table, where, [parcel_id]) for table, where in TABLES},
        )
        if _count(db, "featured_locations", "parcel_id IN :ids", [parcel_id]):
            parcel.refusals.append("it is a featured location")
        if {_street(address), _street(normalized)} & _SEEDED:
            parcel.refusals.append("it is a seeded address")
        if _count(
            db,
            "timeline_requests",
            "parcel_id IN :ids AND status IN ('queued', 'processing')",
            [parcel_id],
        ):
            parcel.refusals.append("a request for it is queued or processing")
        if house_number(parcel.address) is not None and not allow_house_number:
            parcel.refusals.append(
                "its address has a house number, so it is a property (--allow-house-number)"
            )
        surveyed.append(parcel)
    return surveyed


def print_report(surveyed: list[ParcelRows], unknown: list[str]) -> int:
    print(f"Counted {len(surveyed)} parcel(s) with the code in image {get_settings().git_sha}.")
    for parcel in surveyed:
        print(f"\n{parcel.parcel_id}  {parcel.address}  [{parcel.county}]")
        if parcel.counts:
            print("    " + " | ".join(f"{table} {n}" for table, n in parcel.counts.items()))
            print(f"    = {parcel.total} row(s)")
        for refusal in parcel.refusals:
            print(f"    REFUSED: {refusal}")

    print("\nBy table:")
    for table, _ in TABLES:
        print(f"  {table}: {sum(p.counts.get(table, 0) for p in surveyed)}")
    for table in unknown:
        print(f"\nREFUSED: table {table} references parcels and this script does not know it.")

    total = sum(p.total for p in surveyed)
    refused = sum(1 for p in surveyed if p.refusals)
    print(f"\nTOTAL: {total} row(s) on {len(surveyed)} parcel(s); {refused} parcel(s) refused.")
    return total


def _refuse_if_any(surveyed: list[ParcelRows], unknown: list[str]) -> None:
    refused = [p.parcel_id for p in surveyed if p.refusals]
    if refused or unknown:
        raise SystemExit(
            f"REFUSING to delete: {len(refused)} parcel(s) refused"
            + (f" and {len(unknown)} unknown table(s)" if unknown else "")
            + ". Nothing is deleted. Read the lines marked REFUSED."
        )


def delete_parcels(db: Session, ids: list[str], expect: int, allow_house_number: bool) -> int:
    """Delete the parcels and their rows, or raise and delete nothing."""
    if db.get_bind().dialect.name == "postgresql":
        # Inserting a child row takes a key-share lock on its parcel, so no
        # row can be added under these parcels between the count and the
        # commit.
        db.execute(_ids("SELECT id FROM parcels WHERE id IN :ids FOR UPDATE"), {"ids": ids})
    surveyed = survey(db, ids, allow_house_number)
    unknown = unknown_tables(db)
    total = sum(p.total for p in surveyed)
    if any(p.refusals for p in surveyed) or unknown:
        db.rollback()
        print_report(surveyed, unknown)
        _refuse_if_any(surveyed, unknown)
    if total != expect:
        db.rollback()
        raise SystemExit(
            f"REFUSING to delete: these parcels hold {total} row(s) now, and "
            f"--expect says {expect}. Run the dry run again and read it."
        )

    deleted = 0
    for table, where in TABLES:
        result = db.execute(_ids(f"DELETE FROM {table} WHERE {where}"), {"ids": ids})
        deleted += result.rowcount  # type: ignore[attr-defined]  # text() returns a CursorResult, which has rowcount
    if deleted != expect:
        db.rollback()
        raise SystemExit(
            f"REFUSING to commit: the DELETEs reported {deleted} row(s), not {expect}. Rolled back."
        )
    db.commit()
    for parcel in surveyed:
        logger.info(
            "Parcel deleted",
            extra={"parcel_id": parcel.parcel_id, "address": parcel.address, "rows": parcel.total},
        )
    return deleted


def _parcel_id(value: str) -> str:
    try:
        return str(uuid.UUID(value))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not a full parcel id") from exc


def main() -> None:
    configure_script_logging()

    parser = argparse.ArgumentParser(description="Delete parcels that are not properties")
    parser.add_argument(
        "ids",
        nargs="*",
        type=_parcel_id,
        help="Parcel ids, in full. With none, the dry run lists every parcel with no house number.",
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Delete the listed parcels. Without it this is a dry run.",
    )
    parser.add_argument(
        "--expect",
        type=int,
        help="The total the dry run printed. Required with --delete; the run "
        "refuses if the count is different now.",
    )
    parser.add_argument(
        "--allow-house-number",
        action="store_true",
        help="Do not refuse a parcel whose address has a house number.",
    )
    args = parser.parse_args()
    if args.delete and args.expect is None:
        parser.error("--delete needs --expect N, the total the dry run printed")
    if args.delete and not args.ids:
        parser.error("--delete needs the parcel ids, each written out")
    if args.expect is not None and not args.delete:
        parser.error("--expect only means something with --delete")
    ids = list(dict.fromkeys(args.ids))

    with SessionLocal() as db:
        if args.delete:
            deleted = delete_parcels(db, ids, args.expect, args.allow_house_number)
            print(f"\nDeleted {deleted} row(s) on {len(ids)} parcel(s).")
            return
        ids = ids or parcels_without_a_house_number(db)
        surveyed = survey(db, ids, args.allow_house_number)
        unknown = unknown_tables(db)
        total = print_report(surveyed, unknown)
        print("\nDry run: nothing deleted.")
        if any(p.refusals for p in surveyed) or unknown:
            print("A delete of this list would be refused.")
            return
        print(
            "To delete exactly these parcels, pass the same flags and all "
            f"{len(ids)} id(s) again with: --delete --expect {total}"
        )
        print("\n" + " ".join(ids))


if __name__ == "__main__":
    main()
