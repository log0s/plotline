#!/usr/bin/env python3
"""Give stored NYC permit rows the id the adapter now writes (queue batch 7b).

A stored ``nyc_permits`` row was keyed by its job number. The adapter now
keys a permit by job, document, permit type and subtype
(``NewYorkCountyAdapter.permit_record_id``), because one job carries several
permits. Saving is ``ON CONFLICT DO NOTHING`` on the id, so without this a
run after the deploy stores every permit again beside its old-keyed copy,
and the page shows it twice.

For each stored row the new id is computed from the row's own ``raw_data``:

* **re-key** — the id changes and no row of that parcel holds the new one.
  One ``UPDATE`` of ``source_record_id``. Nothing a card shows changes.
* **delete** — another row of that parcel already holds the new id, which
  happens only if a property run got in before this script. The old-keyed
  row is the second copy of that permit and is deleted.
* a row already on its new id, or with no ``raw_data`` to compute one from,
  is left alone and counted.

Run it after the deploy and **before** the property requeue of New York
parcels. Then every row is a re-key and none is a delete.

It does not choose which issuance of a permit is stored. A stored row that
is a renewal stays a renewal: the run after this skips an id that exists.
The dry run counts those.

Dry run is the default and writes nothing. Writing takes ``--write --expect
N``, where N is the total the dry run printed. The rows are planned again
inside the writing transaction, and the run refuses, writing nothing, if
that total is not N or if a statement reports a different number of rows.

    python scripts/rekey_nyc_permits.py
    python scripts/rekey_nyc_permits.py --write --expect <N>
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
from app.services.county_adapters import NewYorkCountyAdapter

_ROWS = text(
    """
    SELECT id, parcel_id, source_record_id, raw_data
    FROM property_events
    WHERE source = 'nyc_permits'
    ORDER BY parcel_id, id
    """
)


@dataclass
class Plan:
    rekey: dict[str, str] = field(default_factory=dict)  # row id -> new record id
    delete: list[str] = field(default_factory=list)
    unchanged: int = 0
    no_raw_data: int = 0
    later_issuance: int = 0
    by_parcel: Counter[str] = field(default_factory=Counter)

    @property
    def total(self) -> int:
        return len(self.rekey) + len(self.delete)


def plan(db: Session) -> Plan:
    """What a write would do, computed from the rows as they are now."""
    rows = []
    for row in db.execute(_ROWS).mappings():
        raw = row["raw_data"]
        if isinstance(raw, str):
            raw = json.loads(raw)
        rows.append((str(row["id"]), str(row["parcel_id"]), row["source_record_id"], raw))

    result = Plan()
    # Ids a parcel holds once the plan has run: the ones staying as they are,
    # then each re-key as it is planned.
    held: dict[str, set[str]] = {}
    pending = []
    for row_id, parcel_id, stored_id, raw in rows:
        new_id = NewYorkCountyAdapter.permit_record_id(raw) if raw else ""
        if not new_id:
            result.no_raw_data += 1
        elif new_id == stored_id:
            result.unchanged += 1
            held.setdefault(parcel_id, set()).add(new_id)
        else:
            pending.append((row_id, parcel_id, new_id))
        if raw and (raw.get("permit_sequence__") or "01") != "01":
            result.later_issuance += 1

    for row_id, parcel_id, new_id in pending:
        parcel_held = held.setdefault(parcel_id, set())
        if new_id in parcel_held:
            result.delete.append(row_id)
        else:
            result.rekey[row_id] = new_id
            parcel_held.add(new_id)
        result.by_parcel[parcel_id] += 1
    return result


def print_report(result: Plan) -> None:
    print(f"Stored nyc_permits rows, planned with the adapter in image {get_settings().git_sha}.")
    print(f"  to re-key:               {len(result.rekey)}")
    print(f"  to delete (second copy): {len(result.delete)}")
    print(f"  already on the new id:   {result.unchanged}")
    print(f"  no raw_data, left alone: {result.no_raw_data}")
    if result.by_parcel:
        print("\nBy parcel (rows to change):")
        for parcel_id, count in sorted(result.by_parcel.items()):
            print(f"  {parcel_id}: {count}")
    print(
        f"\nNot changed by this script: {result.later_issuance} stored row(s) are a later "
        "issuance of their permit (a renewal). They stay as they are."
    )
    print(f"\nTOTAL: {result.total} row(s) to change.")


def apply(db: Session, result: Plan, expect: int) -> int:
    """Write the plan, or raise and write nothing."""
    if result.total != expect:
        raise SystemExit(
            f"REFUSING to write: {result.total} row(s) would change now, and "
            f"--expect says {expect}. Run the dry run again and read it."
        )
    changed = 0
    if result.delete:
        deleted = db.execute(
            text("DELETE FROM property_events WHERE id IN :ids").bindparams(
                bindparam("ids", expanding=True)
            ),
            {"ids": result.delete},
        )
        changed += deleted.rowcount  # type: ignore[attr-defined]  # text() returns a CursorResult, which has rowcount
    for row_id, new_id in result.rekey.items():
        updated = db.execute(
            text(
                "UPDATE property_events SET source_record_id = :new_id"
                " WHERE id = :id AND source = 'nyc_permits'"
            ),
            {"new_id": new_id, "id": row_id},
        )
        changed += updated.rowcount  # type: ignore[attr-defined]  # text() returns a CursorResult, which has rowcount
    if changed != expect:
        db.rollback()
        raise SystemExit(
            f"REFUSING to commit: the statements reported {changed} row(s), "
            f"not {expect}. Rolled back."
        )
    db.commit()
    return changed


def main() -> None:
    configure_script_logging()

    parser = argparse.ArgumentParser(description="Re-key stored NYC permit rows")
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write the changes. Without it this is a dry run.",
    )
    parser.add_argument(
        "--expect",
        type=int,
        help="The total the dry run printed. Required with --write; the run "
        "refuses if the total is different now.",
    )
    args = parser.parse_args()
    if args.write and args.expect is None:
        parser.error("--write needs --expect N, the total the dry run printed")
    if args.expect is not None and not args.write:
        parser.error("--expect only means something with --write")

    with SessionLocal() as db:
        result = plan(db)
        print_report(result)
        if not args.write:
            print(
                "\nDry run: nothing written. To change exactly these rows: "
                f"--write --expect {result.total}"
            )
            return
        changed = apply(db, result, args.expect)
        print(f"\nChanged {changed} row(s).")


if __name__ == "__main__":
    main()
