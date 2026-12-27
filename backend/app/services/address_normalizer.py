"""Address normalization and fuzzy matching for county record lookups.

County property records use wildly inconsistent address formats.
This module provides utilities to normalize addresses for comparison
and to extract search terms for Socrata LIKE queries.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

# Standard USPS suffix abbreviations
SUFFIX_MAP = {
    "AVENUE": "AVE",
    "AV": "AVE",
    "STREET": "ST",
    # Typed by a visitor and stored as the parcel's address before NV-23:
    # production's "1535 fillmore str" matched none of Denver's 7 rows for
    # 1535 N FILLMORE ST, because an unknown word after the name rejects
    # (CA-11).
    "STR": "ST",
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
    "LOOP": "LOOP",
    "SQUARE": "SQ",
    # San Jose's permit system has its own two-letter street types. Counted
    # in its 17,120 active permits on 2026-12-25, and each checked against
    # the Census geocoder's spelling of the same street: WY 1,398, CL 360,
    # BL 263, PY 66, LP 62, EX 53, TR 36, SQ 20, HY 4. It does not use CI;
    # its Circle is CL. A type missing from this map makes the matcher read
    # the record as a longer street name and reject it (FV-2).
    "PY": "PKWY",
    "WY": "WAY",
    "BL": "BLVD",
    "CL": "CIR",
    "LP": "LOOP",
    "EX": "EXPY",
    "TR": "TER",
    "HY": "HWY",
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
    return " ".join(_normalize_token(raw) for raw in _clean_tokens(address))


def _clean_tokens(address: str) -> list[str]:
    """Uppercase tokens with punctuation and unit designators removed."""
    addr = address.upper().strip()
    # Periods are dropped rather than spaced: "N.W." has to survive as one
    # token, or the quadrant splits into {N, W} and stops matching "NW".
    addr = addr.replace(",", " ").replace(".", "")
    # Remove unit/apt/suite designators and everything after them. The
    # designator must be a standalone token — without the \b this regex
    # eats street names like WEBSTER, STERLING, or CAPTAIN from the inside.
    addr = re.sub(r"\s+(?:APT|UNIT|STE|SUITE)\b\s*\S*|\s*#\s*\S*", "", addr)
    return addr.split()


def _strip_ordinal(token: str) -> str:
    ordinal = _ORDINAL_RE.match(token)
    return ordinal.group(1) if ordinal else token


def with_ordinal(street_name: str) -> str:
    """Put the ordinal ending back on a numbered street: 5 → 5TH, 21 → 21ST.

    ``extract_search_terms`` drops it. A name that is not a number is
    returned as it is.
    """
    if not street_name.isdecimal():
        return street_name
    if street_name[-2:] in {"11", "12", "13"}:
        return f"{street_name}TH"
    return street_name + {"1": "ST", "2": "ND", "3": "RD"}.get(street_name[-1], "TH")


def _normalize_token(raw: str) -> str:
    token = SUFFIX_MAP.get(raw, raw)
    return _strip_ordinal(DIRECTIONAL_MAP.get(token, token))


def _name_span(rest: list[str]) -> tuple[int, int]:
    """Where the street name sits in the normalized tokens after the number.

    Read from the outside in, so a lettered street keeps its name:
    ``E ST SW`` is E Street, not a street with no name and an E prefix.
    Each step leaves at least one word for the name.
    """
    start, end = 0, len(rest)
    if end - start >= 2 and rest[end - 1] in DIRECTION_ABBREVIATIONS:
        end -= 1
    if end - start >= 2 and rest[end - 1] in STREET_SUFFIXES:
        end -= 1
    if end - start >= 2 and rest[start] in DIRECTION_ABBREVIATIONS:
        start += 1
    return start, end


def extract_search_terms(address: str) -> tuple[str, str]:
    """Extract street number and first street name word for a LIKE query.

    Returns (street_number, street_name_start).
    Example: "1600 Pennsylvania Ave NW" → ("1600", "PENNSYLVANIA")

    The word is found the way the matcher finds the name, and returned as
    the address spells it, not as ``normalize_address`` abbreviates it.
    Taking the second token and skipping one direction used to return the
    suffix for a lettered street (``500 E ST SW`` gave ``ST``), and an
    abbreviation no county stores for a name that is also a street type
    (``1200 COURT PL`` gave ``CT``) (NV-17). The ordinal ending is still
    dropped: NYC DOB stores ``17``, not ``17TH``.
    """
    raw = _clean_tokens(_street_line(address))
    if len(raw) < 2:
        return (raw[0] if raw else "", "")
    start, _ = _name_span([_normalize_token(token) for token in raw[1:]])
    return raw[0], _strip_ordinal(raw[1 + start])


# 1437, 123A, 40-12 (Queens). An ordinal such as 12TH is a street name.
_HOUSE_NUMBER_RE = re.compile(r"^\d+(?:-\d+)?[A-Z]?$")


def house_number(address: str) -> str | None:
    """The house number an address starts with, or None when it has none.

    ``"Bannock Street, Denver, Colorado"`` and ``"Cupertino, California
    95014"`` have none. Neither has ``"12345, Berlin, New York"``: a number
    with no street after it is not a house on one.
    """
    tokens = _clean_tokens(_street_line(address))
    if len(tokens) < 2 or not _HOUSE_NUMBER_RE.match(tokens[0]):
        return None
    return tokens[0]


# The fifty states and DC, as _clean_tokens leaves them.
STATE_CODES = {
    "ALABAMA": "AL",
    "ALASKA": "AK",
    "ARIZONA": "AZ",
    "ARKANSAS": "AR",
    "CALIFORNIA": "CA",
    "COLORADO": "CO",
    "CONNECTICUT": "CT",
    "DELAWARE": "DE",
    "DISTRICT OF COLUMBIA": "DC",
    "FLORIDA": "FL",
    "GEORGIA": "GA",
    "HAWAII": "HI",
    "IDAHO": "ID",
    "ILLINOIS": "IL",
    "INDIANA": "IN",
    "IOWA": "IA",
    "KANSAS": "KS",
    "KENTUCKY": "KY",
    "LOUISIANA": "LA",
    "MAINE": "ME",
    "MARYLAND": "MD",
    "MASSACHUSETTS": "MA",
    "MICHIGAN": "MI",
    "MINNESOTA": "MN",
    "MISSISSIPPI": "MS",
    "MISSOURI": "MO",
    "MONTANA": "MT",
    "NEBRASKA": "NE",
    "NEVADA": "NV",
    "NEW HAMPSHIRE": "NH",
    "NEW JERSEY": "NJ",
    "NEW MEXICO": "NM",
    "NEW YORK": "NY",
    "NORTH CAROLINA": "NC",
    "NORTH DAKOTA": "ND",
    "OHIO": "OH",
    "OKLAHOMA": "OK",
    "OREGON": "OR",
    "PENNSYLVANIA": "PA",
    "RHODE ISLAND": "RI",
    "SOUTH CAROLINA": "SC",
    "SOUTH DAKOTA": "SD",
    "TENNESSEE": "TN",
    "TEXAS": "TX",
    "UTAH": "UT",
    "VERMONT": "VT",
    "VIRGINIA": "VA",
    "WASHINGTON": "WA",
    "WEST VIRGINIA": "WV",
    "WISCONSIN": "WI",
    "WYOMING": "WY",
}

_ZIP_RE = re.compile(r"^\d{5}(?:-\d{4})?$")


def _is_direction(word: str) -> bool:
    return DIRECTIONAL_MAP.get(word, word) in DIRECTION_ABBREVIATIONS


def _is_street_type(word: str) -> bool:
    return SUFFIX_MAP.get(word, word) in STREET_SUFFIXES


def _is_street_word(word: str) -> bool:
    return _is_direction(word) or _is_street_type(word)


def state_name_width(words: Sequence[str]) -> int:
    """How many trailing words spell a state's name: 2 for ``... NEW YORK``, else 0."""
    return next(
        (width for width in (3, 2, 1) if " ".join(words[-width:]) in STATE_CODES),
        0,
    )


def _ends_in_state(words: list[str]) -> bool:
    """Whether the words after a house number end in a state, not in the street.

    A state's name is also a street's: ``1600 Pennsylvania`` and ``500 East
    Washington`` name no state, so a name counts only with another word
    before it. Three codes are street words too, NE, CT and WY, and the
    Census read the ``ne`` of ``4321 12th Pl ne`` as Nebraska (SP-3). Such a
    code never counts by itself; ``Dodge St Omaha NE`` names its place by
    the city (``_has_city_after_street``).
    """
    width = state_name_width(words)
    if width and not all(_is_direction(word) for word in words[:-width]):
        return True
    return len(words) > 1 and words[-1] in STATE_CODES.values() and not _is_street_word(words[-1])


def _has_city_after_street(words: list[str]) -> bool:
    """Whether a word follows the street's type that is not the street's own.

    ``Decatur St Denver`` has one. ``12th Pl NE`` and ``Main St B2`` do not: a
    direction and a unit belong to the street. A type that opens the name is
    part of it (``St Charles Ave``, ``Avenue A``), so a name word has to come
    first.
    """
    return any(
        _is_street_type(word)
        and not all(_is_street_word(before) for before in words[:i])
        and any(later.isalpha() and not _is_street_word(later) for later in words[i + 1 :])
        for i, word in enumerate(words)
    )


def has_city_state_or_zip(address: str) -> bool:
    """Whether an address says where its street is.

    ``1535 fillmore str`` does not, and the Census geocoder answers such a
    line with the same street in some other place (SP-3). Any one of the
    three is enough: a ZIP after the first word, a word after a comma, a
    state at the end, or a city after the street's type. A unit after a
    comma is not a place.

    It reads text, so it is wrong at the edges, both ways. ``100 Broadway
    Denver`` reads as a street alone, because nothing ends the street's name.
    ``500 Mount Washington`` reads as a street in Washington. The first is
    asked for a state or a ZIP; the second goes to the Census as every
    address did before this rule.
    """
    tokens = _clean_tokens(address)
    street = _clean_tokens(_street_line(address))
    if any(_ZIP_RE.match(token) for token in tokens[1:]):
        return True
    if any(any(c.isalpha() for c in token) for token in tokens[len(street) :]):
        return True
    return _ends_in_state(street[1:]) or _has_city_after_street(street[1:])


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
    """Take apart a clean street line, the parcel's side of a comparison."""
    tokens = normalize_address(_street_line(address)).split()
    if len(tokens) < 2:
        return None
    number, rest = tokens[0], tokens[1:]
    start, end = _name_span(rest)
    after = rest[end:]
    suffix = after[0] if after and after[0] in STREET_SUFFIXES else None
    directions = [*rest[:start], *(t for t in after if t in DIRECTION_ABBREVIATIONS)]
    return _Street(number, tuple(rest[start:end]), suffix, frozenset(directions))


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


def extra_directions(parcel_address: str, record_address: str) -> frozenset[str] | None:
    """The directions a matching record carries that the parcel's address lacks.

    ``None`` when the record is not the parcel's street. An empty set is a
    match with nothing extra. ``1600 BROADWAY`` against ``1600 N BROADWAY``
    gives ``{"N"}``: a match, and a direction someone has to vouch for, which
    is what ``match_records`` does.
    """
    parcel = _parse_street(parcel_address)
    if parcel is None:
        return None
    record = _match_record(parcel, record_address)
    if record is None:
        return None
    # A street type the parcel's street lacks is another street, as one that
    # differs is: 2 BROADWAY kept four permits of 2 BROADWAY TERRACE, another
    # building in another ZIP (UA-2). Fail-closed, as an extra direction is.
    #
    # The other way round stays open, as a record that drops the parcel's
    # direction does: a record with no type passes. ASSUMPTION (UA-4): a
    # county that leaves the type off has no second street of that name at
    # that number. Counted in production on 2026-12-27: 5 of 2,089 stored
    # rows, all Denver permits, on 3 parcels that each hold rows with the
    # type written out.
    if record.suffix and record.suffix != parcel.suffix:
        return None
    if not (parcel.directions <= record.directions or record.directions <= parcel.directions):
        return None
    return record.directions - parcel.directions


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

    * A suffix rejects when the record has a known one that is not the
      parcel's: ``100 MAIN ST`` is not ``100 MAIN AVE``, and ``2 BROADWAY``
      is not ``2 BROADWAY TERRACE`` (UA-2). A record with no suffix passes
      (Denver writes ``2901 BLAKE``).
    * A direction rejects only when the two sides disagree: ``100 N MAIN
      ST`` is not ``100 S MAIN ST``. One side leaving a direction out
      passes, because the Census drops directions that county records keep
      (``1437 BANNOCK ST`` is Denver's ``1437 N BANNOCK ST``).

    This judges one record alone, so ``1600 BROADWAY`` matches both
    ``1600 N BROADWAY`` and ``1600 S BROADWAY``. Choosing between them
    takes the whole answer: use ``match_records`` for a set of records.
    """
    return extra_directions(parcel_address, record_address) is not None


@dataclass(frozen=True)
class RecordMatches:
    """Which records of one county answer belong to the parcel.

    ``undecided`` holds the directions that were withheld because nothing
    said which one is the parcel's. It is empty whenever a choice was made.
    """

    keep: list[bool]
    undecided: frozenset[str]


def match_records(
    parcel_address: str,
    record_addresses: Sequence[str | None],
    *,
    implied_directions: frozenset[str] | None = None,
) -> RecordMatches:
    """Match a set of records to the parcel, never keeping two directions of one street.

    A record whose direction the parcel's address lacks matches one at a
    time, and so do its opposites: ``1600 BROADWAY`` took Denver's 97
    permits for ``1600 N BROADWAY`` and one for ``1600 S BROADWAY``, four
    kilometres south (NV-02). The owner's rule (2026-12-24): never keep both
    directions of one street. What picks:

    1. A record with no extra direction is always kept.
    2. If the county says which directions the Census leaves off its
       addresses (``implied_directions``), those are kept and every other
       extra direction is dropped. This also drops a wrong direction that
       arrives alone, as ``1500 S PEARL ST`` did for ``1500 PEARL ST``.
       An empty set says the Census leaves none off there, so no extra
       direction is kept: ``245 PARK AVE`` is not ``245 PARK AVENUE SOUTH``
       (CA-2).
    3. With no such knowledge (``None``), one extra direction in the whole
       set is kept: the county writes a direction the Census dropped, and
       nothing contradicts it.
    4. With no such knowledge and two or more, none is kept. Nothing here
       can say which is the parcel's, and keeping both is what the rule
       forbids. They are reported in ``undecided``.

    A record with no address is kept, as before: there is nothing to judge.
    """
    extras = [
        frozenset[str]() if address is None else extra_directions(parcel_address, address)
        for address in record_addresses
    ]
    seen = {extra for extra in extras if extra}
    undecided = frozenset[str]()
    if implied_directions is not None:
        allowed = {extra for extra in seen if extra <= implied_directions}
    elif len(seen) <= 1:
        allowed = seen
    else:
        allowed = set()
        undecided = frozenset().union(*seen)
    keep = [extra is not None and (not extra or extra in allowed) for extra in extras]
    return RecordMatches(keep=keep, undecided=undecided)
