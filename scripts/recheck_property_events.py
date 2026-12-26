#!/usr/bin/env python3
"""Re-check stored property rows against today's address matcher (REC-1).

Saving a property row is ``ON CONFLICT DO NOTHING`` and nothing deletes one,
so a row the matcher accepted once is served for good. The matcher was fixed
on 2026-08-03 (H5) and again in 2026-12 (NV-02): every row stored under an
older one is still on the page, right or wrong. The featured Navy Yard
address held 33 permits for ``1300 44TH ST NE``.

This reads every stored row's address back out of its ``raw_data``, the way
its adapter read it when it was fetched, and judges each parcel's rows
together with ``match_records``: the same call, with the same county
knowledge, that the property task makes on a fresh answer. A row with no
address, or from a source no adapter writes any more, is not judged and is
never deleted.

The verdict is the matcher's alone. It is whatever code this image carries,
so the SHA is printed with the counts; run it on the image whose matcher you
mean.

Dry run is the default. It prints the count of failing rows by county, by
source and by parcel, with the addresses that failed, and deletes nothing.

Deleting takes ``--delete --expect N``, where N is the total the dry run
printed. The rows are found again inside the deleting transaction, and the
run refuses, deleting nothing, if that count is not N or if the DELETE
reports a different number of rows.

Deleting does not correct the item count a finished task row shows. A
full-scope requeue after it does.

    python scripts/recheck_property_events.py
    python scripts/recheck_property_events.py --parcel <uuid>
    python scripts/recheck_property_events.py --delete --expect <N>
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import dataclass, field

from sqlalchemy import bindparam, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.logging_config import configure_script_logging
from app.services.address_normalizer import match_records
from app.services.county_adapters import get_adapter_for_county, stored_record_address

_ROWS = text(
    """
    SELECT e.id, e.source, e.raw_data,
           p.id AS parcel_id, p.county, p.state_fips,
           coalesce(p.normalized_address, p.address) AS parcel_address
    FROM property_events e
    JOIN parcels p ON p.id = e.parcel_id
    ORDER BY p.id, e.source, e.id
    """
)


@dataclass
class ParcelVerdict:
    parcel_id: str
    address: str
    county: str
    rows: int = 0
    not_judged: int = 0
    wrong_ids: list[str] = field(default_factory=list)
    wrong: Counter[tuple[str, str]] = field(default_factory=Counter)
    undecided: frozenset[str] = frozenset()


def _county_label(county: str | None, state_fips: str | None) -> str:
    return f"{county or 'no county'}, {state_fips or 'no state'}"


def recheck(db: Session, parcel_id: str | None = None) -> list[ParcelVerdict]:
    """Judge every stored row, one parcel's rows together."""
    by_parcel: dict[str, list[tuple[str, str, str | None]]] = {}
    parcels: dict[str, tuple[str, str | None, str | None]] = {}
    for row in db.execute(_ROWS).mappings():
        pid = str(row["parcel_id"])
        if parcel_id is not None and pid != parcel_id:
            continue
        raw = row["raw_data"]
        if isinstance(raw, str):
            raw = json.loads(raw)
        address = stored_record_address(row["source"], raw) if raw else None
        by_parcel.setdefault(pid, []).append((str(row["id"]), row["source"], address))
        parcels[pid] = (row["parcel_address"] or "", row["county"], row["state_fips"])

    verdicts = []
    for pid, rows in by_parcel.items():
        parcel_address, county, state_fips = parcels[pid]
        adapter = get_adapter_for_county(county, state_fips) if county else None
        matches = match_records(
            parcel_address,
            [address for _, _, address in rows],
            implied_directions=adapter.implied_directions if adapter else frozenset(),
        )
        verdict = ParcelVerdict(
            parcel_id=pid,
            address=parcel_address.split(",")[0],
            county=_county_label(county, state_fips),
            rows=len(rows),
            undecided=matches.undecided,
        )
        for (event_id, source, address), keep in zip(rows, matches.keep, strict=True):
            if address is None:
                verdict.not_judged += 1
            elif not keep:
                verdict.wrong_ids.append(event_id)
                verdict.wrong[(source, address)] += 1
        verdicts.append(verdict)
    return verdicts


def print_report(verdicts: list[ParcelVerdict]) -> int:
    total_rows = sum(v.rows for v in verdicts)
    total_wrong = sum(len(v.wrong_ids) for v in verdicts)
    print(
        f"Re-checked {total_rows} stored property row(s) on {len(verdicts)} parcel(s) "
        f"with the matcher in image {get_settings().git_sha}."
    )

    print("\nBy county (failing / stored):")
    by_county: dict[str, list[int]] = {}
    for v in verdicts:
        counts = by_county.setdefault(v.county, [0, 0])
        counts[0] += len(v.wrong_ids)
        counts[1] += v.rows
    for county in sorted(by_county):
        wrong, rows = by_county[county]
        print(f"  {county}: {wrong} / {rows}")

    print("\nBy source (failing):")
    by_source: Counter[str] = Counter()
    for v in verdicts:
        for (source, _), count in v.wrong.items():
            by_source[source] += count
    for source in sorted(by_source):
        print(f"  {source}: {by_source[source]}")

    print("\nBy parcel (failing / stored), with the addresses that failed:")
    for v in sorted(verdicts, key=lambda v: (-len(v.wrong_ids), v.address)):
        if not v.wrong_ids and not v.undecided:
            continue
        print(f"  {v.parcel_id}  {v.address}  [{v.county}]: {len(v.wrong_ids)} / {v.rows}")
        if v.undecided:
            print(f"      direction undecided, all withheld: {', '.join(sorted(v.undecided))}")
        for (source, address), count in sorted(v.wrong.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"      {count:>4} x {source}  {address}")

    not_judged = sum(v.not_judged for v in verdicts)
    if not_judged:
        print(f"\nNot judged, and kept: {not_judged} row(s) with no address or no adapter source.")
    print(f"\nTOTAL: {total_wrong} of {total_rows} stored row(s) fail the matcher.")
    return total_wrong


def delete_wrong(db: Session, verdicts: list[ParcelVerdict], expect: int) -> int:
    """Delete the failing rows, or raise and delete nothing."""
    ids = [event_id for v in verdicts for event_id in v.wrong_ids]
    if len(ids) != expect:
        raise SystemExit(
            f"REFUSING to delete: {len(ids)} row(s) fail the matcher now, and "
            f"--expect says {expect}. Run the dry run again and read it."
        )
    if not ids:
        return 0
    result = db.execute(
        text("DELETE FROM property_events WHERE id IN :ids").bindparams(
            bindparam("ids", expanding=True)
        ),
        {"ids": ids},
    )
    deleted: int = result.rowcount  # type: ignore[attr-defined]  # text() returns a CursorResult, which has rowcount
    if deleted != expect:
        db.rollback()
        raise SystemExit(
            f"REFUSING to commit: the DELETE reported {deleted} row(s), not {expect}. Rolled back."
        )
    db.commit()
    return deleted


def main() -> None:
    configure_script_logging()

    parser = argparse.ArgumentParser(
        description="Re-check stored property rows against the address matcher"
    )
    parser.add_argument("--parcel", help="Only this parcel id")
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Delete the failing rows. Without it this is a dry run.",
    )
    parser.add_argument(
        "--expect",
        type=int,
        help="The total the dry run printed. Required with --delete; the run "
        "refuses if the count is different now.",
    )
    args = parser.parse_args()
    if args.delete and args.expect is None:
        parser.error("--delete needs --expect N, the total the dry run printed")
    if args.expect is not None and not args.delete:
        parser.error("--expect only means something with --delete")

    with SessionLocal() as db:
        verdicts = recheck(db, args.parcel)
        total_wrong = print_report(verdicts)
        if not args.delete:
            print(
                "\nDry run: nothing deleted. To delete exactly these rows: "
                f"--delete --expect {total_wrong}"
            )
            return
        deleted = delete_wrong(db, verdicts, args.expect)
        print(f"\nDeleted {deleted} row(s).")


if __name__ == "__main__":
    main()
