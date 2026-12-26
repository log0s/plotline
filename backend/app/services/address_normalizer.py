"""Address normalization and fuzzy matching for county record lookups.

County property records use wildly inconsistent address formats.
This module provides utilities to normalize addresses for comparison
and to extract search terms for Socrata LIKE queries.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Standard USPS suffix abbreviations
SUFFIX_MAP = {
    "AVENUE": "AVE",
    "AV": "AVE",
    "STREET": "ST",
    "BOULEVARD": "BLVD",
    "DRIVE": "DR",
    "ROAD": "RD",
    "LANE": "LN",
    "COURT": "CT",
    "PLACE": "PL",
    "CIRCLE": "CIR",
    "TERRACE": "TER",
    "PARKWAY": "PKWY",
    "WAY": "WAY",
    "TRAIL": "TRL",
    "HIGHWAY": "HWY",
    "EXPRESSWAY": "EXPY",
    "FREEWAY": "FWY",
    "ALLEY": "ALY",
    "CROSSING": "XING",
}

# Spelled-out directionals → their abbreviation. Counties disagree here:
# the Census geocoder emits "E 17TH ST" while NYC DOB emits "EAST 17 STREET".
DIRECTIONAL_MAP = {
    "NORTH": "N",
    "SOUTH": "S",
    "EAST": "E",
    "WEST": "W",
    "NORTHEAST": "NE",
    "NORTHWEST": "NW",
    "SOUTHEAST": "SE",
    "SOUTHWEST": "SW",
}

# Two-letter directional abbreviations, plus the spelled-out forms
DIRECTIONALS = set(DIRECTIONAL_MAP) | set(DIRECTIONAL_MAP.values())

# What normalize_address leaves behind for a direction and for a street type.
DIRECTION_ABBREVIATIONS = frozenset(DIRECTIONAL_MAP.values())
STREET_SUFFIXES = frozenset(SUFFIX_MAP.values())

# 17TH → 17, 1ST → 1. Numeric tokens only: a bare "ST" is a street suffix
# and "MAIN" isn't an ordinal, so anchoring on leading digits is the whole
# guard we need.
_ORDINAL_RE = re.compile(r"^(\d+)(?:ST|ND|RD|TH)$")


def normalize_address(address: str) -> str:
    """Normalize an address for fuzzy matching against county records.

    - Uppercases
    - Strips punctuation that would otherwise stick to tokens ("AVE," vs "AVE")
    - Strips unit/apt/suite/# suffixes
    - Standardizes street type suffixes (AVENUE → AVE, etc.)
    - Abbreviates directionals (EAST → E)
    - Drops ordinal suffixes from numbered streets (17TH → 17)
    - Collapses whitespace

    Substitutions apply to whole tokens only. Replacing substrings would
    turn "EASTON ST" into "E ON ST" and "1ST AVE" into "1 AVE" for the
    wrong reason.
    """
    addr = address.upper().strip()
    # Periods are dropped rather than spaced: "N.W." has to survive as one
    # token, or the quadrant splits into {N, W} and stops matching "NW".
    addr = addr.replace(",", " ").replace(".", "")
    # Remove unit/apt/suite designators and everything after them. The
    # designator must be a standalone token — without the \b this regex
    # eats street names like WEBSTER, STERLING, or CAPTAIN from the inside.
    addr = re.sub(r"\s+(?:APT|UNIT|STE|SUITE)\b\s*\S*|\s*#\s*\S*", "", addr)

    tokens: list[str] = []
    for raw in addr.split():
        token = SUFFIX_MAP.get(raw, raw)
        token = DIRECTIONAL_MAP.get(token, token)
        ordinal = _ORDINAL_RE.match(token)
        tokens.append(ordinal.group(1) if ordinal else token)
    return " ".join(tokens)


def extract_search_terms(address: str) -> tuple[str, str]:
    """Extract street number and first street name word for a LIKE query.

    Returns (street_number, street_name_start).
    Example: "1600 Pennsylvania Ave NW" → ("1600", "PENNSYLVANIA")
    """
    normalized = normalize_address(address)
    parts = normalized.split()
    if len(parts) < 2:
        return (parts[0] if parts else "", "")

    street_number = parts[0]
    # Skip directional prefix if present (e.g., "E 49TH AVE")
    idx = 1
    if parts[idx] in DIRECTIONALS and len(parts) > 2:
        idx = 2
    return street_number, parts[idx] if idx < len(parts) else parts[1]


def city_from_address(address: str) -> str | None:
    """The city component of a geocoded address, or None if there isn't one.

    The Census geocoder's ``matchedAddress`` — what ``parcels.normalized_address``
    holds — is comma-delimited street, city, state, ZIP:
    ``"12804 EMERSON ST, THORNTON, CO, 80241"``. There is no city column on
    ``parcels`` and no city field on ``GeocodeResult``, so this line is the
    only place the city exists, which is why the county adapters' coverage
    gate reads it from here.

    Uppercased and stripped, matching how the adapters spell their city sets.
    A raw user-typed address that was never geocoded may have no second
    component at all; None is the honest answer there, and ``covers()``
    treats it as "don't know, don't deny".

    Production carries more than one shape (read 2026-08-27): the strict
    Census form ``"12804 EMERSON ST, THORNTON, CO, 80241"``, a
    spelled-out one ``"12804 Emerson Street, Thornton, Colorado 80241"``,
    and city-level geocodes with no street line at all —
    ``"Cupertino, California 95014"``, where the second component is the
    *state*, not the city. A component containing digits is therefore
    rejected: a US city name has none, and returning "CALIFORNIA 95014" as a
    city would let an allowlist adapter deny an address on a reading it never
    actually made.
    """
    parts = [p.strip() for p in address.split(",")]
    if len(parts) < 2 or not parts[1]:
        return None
    city = parts[1].upper()
    if any(c.isdigit() for c in city):
        return None
    return city


def _street_line(address: str) -> str:
    """The street portion of an address — everything before the first comma.

    Geocoder addresses look like "245 PARK AVE, NEW YORK, NY, 10167" while
    county records carry only the street line; comparing full-vs-street can
    never score well, so both sides are reduced to the street line first.
    """
    return address.split(",", 1)[0]


@dataclass(frozen=True)
class _Street:
    """A street line taken apart: ``N`` / ``MARTIN LUTHER KING`` / ``BLVD`` / ``SW``."""

    number: str
    name: tuple[str, ...]
    suffix: str | None
    directions: frozenset[str]


def _parse_street(address: str) -> _Street | None:
    """Take apart a clean street line, the parcel's side of a comparison.

    Read from the outside in, so a lettered street keeps its name:
    ``500 E ST SW`` is E Street, not a street with no name and an E prefix.
    Each step leaves at least one word for the name.
    """
    tokens = normalize_address(_street_line(address)).split()
    if len(tokens) < 2:
        return None
    number, rest = tokens[0], tokens[1:]
    directions: set[str] = set()
    suffix = None
    if len(rest) >= 2 and rest[-1] in DIRECTION_ABBREVIATIONS:
        directions.add(rest.pop())
    if len(rest) >= 2 and rest[-1] in STREET_SUFFIXES:
        suffix = rest.pop()
    if len(rest) >= 2 and rest[0] in DIRECTION_ABBREVIATIONS:
        directions.add(rest.pop(0))
    return _Street(number, tuple(rest), suffix, frozenset(directions))


def _read_tail(tail: list[str]) -> tuple[str | None, str | None] | None:
    """What follows the street name in a county record: (suffix, direction).

    County records run on after the street: ``1600 N BROADWAY 470``,
    ``1300 4TH ST SE RU-1``, ``1600 PENNSYLVANIA AVE SE WASHINGTON DC 20003``.
    Once a suffix or a direction closes the name, the rest is a unit, a city
    or a ZIP and is not read. With neither, the next token has to look like a
    unit. A word there is one more word of a longer street name, or a suffix
    this module does not know, and ``None`` says the name did not end here.
    """
    suffix = direction = None
    rest = tail
    if rest and rest[0] in STREET_SUFFIXES:
        suffix, rest = rest[0], rest[1:]
    if rest and rest[0] in DIRECTION_ABBREVIATIONS:
        direction = rest[0]
    if suffix or direction or not tail:
        return suffix, direction
    if tail[0].isalpha():
        return None
    # "10 W 33 ST" read against W Street: 33 is the name, not a unit.
    if len(tail) > 1 and tail[1] in STREET_SUFFIXES:
        return None
    return None, None


def _match_record(parcel: _Street, record_address: str) -> _Street | None:
    """Read a county record as the parcel's street, or ``None`` if it is not.

    The record is read against the parcel's name, because only the parcel's
    side is clean enough to take apart alone.
    """
    tokens = normalize_address(_street_line(record_address)).split()
    if len(tokens) < 2 or tokens[0] != parcel.number:
        return None
    rest = tokens[1:]
    width = len(parcel.name)
    prefixes: list[str | None] = [None]
    if rest[0] in DIRECTION_ABBREVIATIONS:
        prefixes.append(rest[0])
    for prefix in prefixes:
        body = rest if prefix is None else rest[1:]
        if tuple(body[:width]) != parcel.name:
            continue
        tail = _read_tail(body[width:])
        if tail is None:
            continue
        suffix, direction = tail
        return _Street(
            parcel.number,
            parcel.name,
            suffix,
            frozenset(d for d in (prefix, direction) if d),
        )
    return None


def is_address_match(parcel_address: str, record_address: str) -> bool:
    """Check if a record's address refers to the parcel's street address.

    The street number must match exactly, and so must every word of the
    street name, in order. An overlap score used to stand here, and it let
    one different word through in a longer name: ``100 MARTIN LUTHER KING
    BLVD`` matched ``100 MARTIN LUTHER QUEEN BLVD`` at 3 of 4 (NV-02).

    Normalization folds the formatting counties disagree on (EAST/E,
    17TH/17, STREET/ST) before anything is compared.

    The suffix and the directions are not name words and are compared on
    their own:

    * A suffix rejects only when both sides have a known one and they
      differ: ``100 MAIN ST`` is not ``100 MAIN AVE``. A record with no
      suffix passes (Denver writes ``2901 BLAKE``).
    * A direction rejects only when the two sides disagree: ``100 N MAIN
      ST`` is not ``100 S MAIN ST``. One side leaving a direction out
      passes, because the Census drops directions that county records keep
      (``1437 BANNOCK ST`` is Denver's ``1437 N BANNOCK ST``).
    """
    parcel = _parse_street(parcel_address)
    if parcel is None:
        return False
    record = _match_record(parcel, record_address)
    if record is None:
        return False
    if parcel.suffix and record.suffix and parcel.suffix != record.suffix:
        return False
    return parcel.directions <= record.directions or record.directions <= parcel.directions
