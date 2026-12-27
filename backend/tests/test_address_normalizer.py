"""Tests for address normalization and fuzzy matching.

Every county in the pipeline spells addresses differently, and this module
is the only thing reconciling them. The formats below are the real ones:
Census geocoder output, NYC DOB permits, NYC sales, Denver ArcGIS, DC
DCGIS, San Jose CKAN, Adams County ArcGIS.

The true-negative table matters as much as the true-positive one — a
matcher that accepts everything is worse than one that rejects too much,
because wrong records get attributed to a building silently.
"""

from __future__ import annotations

import pytest

from app.services.address_normalizer import (
    extra_directions,
    extract_search_terms,
    has_city_state_or_zip,
    house_number,
    is_address_match,
    match_records,
    normalize_address,
    with_ordinal,
)

# ── normalize_address ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Census geocoder output — the parcel side of every comparison
        ("245 E 17TH ST", "245 E 17 ST"),
        ("1600 PENNSYLVANIA AVE NW", "1600 PENNSYLVANIA AVE NW"),
        # NYC DOB permits: directionals spelled out, ordinal suffixes dropped
        ("245 EAST 17 STREET", "245 E 17 ST"),
        ("350 WEST 42 STREET", "350 W 42 ST"),
        # NYC sales: ordinals kept, suffix spelled out
        ("245 EAST 17TH STREET", "245 E 17 ST"),
        # Denver ArcGIS
        ("1437 N BANNOCK ST", "1437 N BANNOCK ST"),
        ("8340 NORTHFIELD BLVD", "8340 NORTHFIELD BLVD"),
        # DC — quadrant preserved, AVENUE folded
        ("100 MARYLAND AVENUE NE", "100 MARYLAND AVE NE"),
        # San Jose CKAN
        ("200 E SANTA CLARA ST", "200 E SANTA CLARA ST"),
        # Adams County
        ("12345 FOX RUN CIRCLE", "12345 FOX RUN CIR"),
        # Compound directionals
        ("500 SOUTHWEST TEMPLE ST", "500 SW TEMPLE ST"),
        ("500 NORTHEAST 1ST AVE", "500 NE 1 AVE"),
        # Ordinals of every suffix form
        ("1 1ST ST", "1 1 ST"),
        ("2 2ND AVE", "2 2 AVE"),
        ("3 3RD PL", "3 3 PL"),
        ("4 4TH BLVD", "4 4 BLVD"),
        # Whole-token substitution only — these must survive intact
        ("100 EASTON ST", "100 EASTON ST"),
        ("100 WESTMINSTER AVE", "100 WESTMINSTER AVE"),
        ("100 STERLING DR", "100 STERLING DR"),
        ("100 WEBSTER AVE", "100 WEBSTER AVE"),
        # A street literally named for a direction still folds — both sides
        # get the same treatment, so they still meet
        ("100 SOUTH ST", "100 S ST"),
        # Units and punctuation
        ("245 E 17th St, Apt 4B", "245 E 17 ST"),
        ("245 E 17th St #4B", "245 E 17 ST"),
        ("245 E 17th St, Suite 200", "245 E 17 ST"),
        ("245 E 17th St Unit 3", "245 E 17 ST"),
        # Periods dropped, not spaced — "N.W." must stay one token
        ("1600 Pennsylvania Ave., N.W.", "1600 PENNSYLVANIA AVE NW"),
        ("123 ST. MARY ST", "123 ST MARY ST"),
        # No street number
        ("SOUTH LEMAY AVENUE", "S LEMAY AVE"),
        # Degenerate input
        ("", ""),
        ("   ", ""),
        (",,,", ""),
        ("#5", ""),
        # Unicode and unusual characters pass through rather than exploding
        ("123 CAFÉ ST", "123 CAFÉ ST"),
        ("123 O'BRIEN ST", "123 O'BRIEN ST"),
        ("12-34 45TH ST", "12-34 45 ST"),
    ],
)
def test_normalize_address(raw: str, expected: str) -> None:
    assert normalize_address(raw) == expected


# ── is_address_match — true positives ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("parcel", "record", "why"),
    [
        (
            "245 E 17TH ST, NEW YORK, NY, 10003",
            "245 EAST 17 STREET",
            "NYC DOB spells out the directional and drops the ordinal",
        ),
        (
            "245 E 17TH ST, NEW YORK, NY, 10003",
            "245 EAST 17TH STREET",
            "NYC sales spells out the directional only",
        ),
        (
            "350 W 42ND ST, NEW YORK, NY, 10036",
            "350 WEST 42 STREET",
            "same building, both variations at once",
        ),
        (
            "1600 PENNSYLVANIA AVE NW, WASHINGTON, DC, 20500",
            "1600 PENNSYLVANIA AVENUE NW",
            "DC sales spells out the suffix",
        ),
        (
            "100 MARYLAND AVE NE, WASHINGTON, DC, 20002",
            "100 MARYLAND AVENUE NE",
            "DC quadrant preserved on both sides",
        ),
        (
            "1437 BANNOCK ST, DENVER, CO, 80202",
            "1437 N BANNOCK ST",
            "county record carries a directional the geocoder dropped",
        ),
        (
            "200 E SANTA CLARA ST, SAN JOSE, CA, 95113",
            "200 EAST SANTA CLARA STREET",
            "San Jose spells everything out",
        ),
        (
            "12345 FOX RUN CIR, BRIGHTON, CO, 80601",
            "12345 FOX RUN CIRCLE",
            "Adams County spells out the suffix",
        ),
        (
            "245 E 17TH ST, NEW YORK, NY, 10003",
            "245 E 17TH ST APT 4B",
            "unit designators are stripped before comparison",
        ),
        (
            "500 NE 1ST AVE, MIAMI, FL, 33132",
            "500 NORTHEAST 1 AVENUE",
            "compound directional plus ordinal",
        ),
        (
            "1600 PENNSYLVANIA AVE NW, WASHINGTON, DC, 20500",
            "1600 Pennsylvania Ave. N.W.",
            "punctuated quadrant stays a single token",
        ),
    ],
)
def test_is_address_match_true_positives(parcel: str, record: str, why: str) -> None:
    assert is_address_match(parcel, record), why


# ── is_address_match — true negatives ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("parcel", "record", "why"),
    [
        (
            "100 N MAIN ST",
            "100 S MAIN ST",
            "opposite directionals are different streets",
        ),
        (
            "100 NORTH MAIN ST",
            "100 S MAIN ST",
            "spelling out the directional must not hide the mismatch",
        ),
        (
            "100 E 17TH ST",
            "100 WEST 17 STREET",
            "normalization must not collapse E into W",
        ),
        (
            "100 MAIN ST",
            "1000 MAIN ST",
            "near-miss street number",
        ),
        (
            "100 MAIN ST",
            "100 MAIN AVE",
            "same name, different street type",
        ),
        (
            "245 E 17TH ST",
            "245 E 18TH ST",
            "adjacent numbered street",
        ),
        (
            "100 MAIN ST",
            "100 OAK ST",
            "unrelated street name",
        ),
        (
            "100 EASTON ST",
            "100 E ON ST",
            "substring substitution would have made these equal",
        ),
        (
            "245 E 17TH ST",
            "",
            "empty record address",
        ),
        (
            "",
            "245 E 17TH ST",
            "empty parcel address",
        ),
        (
            "245 E 17TH ST",
            "MAIN ST",
            "record with no street number",
        ),
        (
            "245",
            "245",
            "street number alone carries no street identity",
        ),
    ],
)
def test_is_address_match_true_negatives(parcel: str, record: str, why: str) -> None:
    assert not is_address_match(parcel, record), why


# ── is_address_match: every street-name word (NV-02) ─────────────────────────
#
# Delete-the-fix: put the overlap score back (shared tokens / smaller set,
# accepted at 0.7 or more) and six of the eight rejected rows pass as
# matches, all but the Connecticut Avenue and Park Row ones, while
# "2901 Blake 160" is rejected at 0.5.


@pytest.mark.parametrize(
    ("parcel", "record", "why"),
    [
        (
            "100 MARTIN LUTHER KING BLVD",
            "100 MARTIN LUTHER QUEEN BLVD",
            "one different word in a longer name scored 3 of 4",
        ),
        (
            "100 E MAIN ST N",
            "100 E OAK ST N",
            "the directions and the suffix outvoted the name",
        ),
        (
            "1300 4TH ST SE, WASHINGTON, DC, 20003",
            "1300 U ST SE 4, WASHINGTON, DC 20020",
            "a stored local row: unit 4 on U Street stood in for 4th Street",
        ),
        (
            "500 E ST SW, WASHINGTON, DC, 20024",
            "500 E CAPITOL ST SW",
            "E Street is not East Capitol Street",
        ),
        (
            "10 WEST ST, NEW YORK, NY, 10004",
            "10 WEST 33RD STREET",
            "a number before the suffix is the street's name, not a unit",
        ),
        (
            "1300 4TH ST SE, WASHINGTON, DC, 20003",
            "1300 CONNECTICUT AVE NW 4TH FL, WASHINGTON, DC 20036",
            "a stored local row: the search word matched a floor",
        ),
        (
            "100 PARK AVE, NEW YORK, NY, 10017",
            "100 PARK ROW",
            "a word after the name is another street, or a suffix not known here",
        ),
        (
            "100 MARTIN LUTHER BLVD",
            "100 MARTIN LUTHER KING BLVD",
            "the record's name is longer than the parcel's",
        ),
    ],
)
def test_a_different_street_name_word_is_rejected(parcel: str, record: str, why: str) -> None:
    assert not is_address_match(parcel, record), why


@pytest.mark.parametrize(
    ("parcel", "record", "why"),
    [
        # Every record below is a stored local row or a shape one has.
        ("2901 BLAKE ST, DENVER, CO, 80205", "2901 Blake 160", "no suffix, then a unit"),
        ("1201 16TH ST, DENVER, CO, 80202", "1201 16th", "no suffix at all"),
        ("1600 BROADWAY, DENVER, CO, 80202", "1600 N Broadway 2400 Ste", "a suite number"),
        ("1600 BROADWAY, DENVER, CO, 80202", "1600 N BROADWAY 22ND FL", "a floor"),
        ("1201 16TH ST, DENVER, CO, 80202", "1201 16TH ST EXT WALL", "words after the suffix"),
        ("4800 N TELLURIDE ST, DENVER, CO, 80249", "4800 TELLURIDE", "the record drops both"),
        (
            "1300 4TH ST SE, WASHINGTON, DC, 20003",
            "1300 4TH ST SE # 1002 WASHINGTON DC 20003-2554",
            "DC sales run the city and ZIP on with no comma",
        ),
        ("1300 4TH ST SE, WASHINGTON, DC, 20003", "1300 4TH ST SE RU-1", "a retail unit"),
        (
            "200 E Santa Clara St",
            "200 E SANTA CLARA ST , SAN JOSE CA 95113-3399",
            "a two-word name",
        ),
        ("500 E ST SW, WASHINGTON, DC, 20024", "500 E ST SW", "a lettered street"),
        ("1200 COURT PL, DENVER, CO, 80204", "1200 Court Pl", "a name that is also a suffix"),
        (
            "100 AVENUE OF THE AMERICAS, NEW YORK, NY, 10013",
            "100 AVENUE OF THE AMERICAS",
            "a name that starts with a suffix",
        ),
    ],
)
def test_real_record_shapes_still_match(parcel: str, record: str, why: str) -> None:
    assert is_address_match(parcel, record), why


# ── San Jose's street types (FV-2) ───────────────────────────────────────────


@pytest.mark.parametrize(
    ("parcel", "record"),
    [
        # The local parcel: 4 rows returned, 0 matched, complete.
        (
            "5460 COUNTRY CLUB PKWY, SAN JOSE, CA, 95138",
            "5460  COUNTRY CLUB PY  , SAN JOSE CA 95138",
        ),
        # The rest are San Jose's spelling and the Census geocoder's, both
        # read on 2026-12-25.
        (
            "1309 SAN TOMAS AQUINO PKWY, SAN JOSE, CA, 95130",
            "1309  SAN TOMAS AQUINO PY  , SAN JOSE",
        ),
        ("1000 BLOSSOM RIVER WAY, SAN JOSE, CA, 95123", "1000  BLOSSOM RIVER WY 5 , SAN JOSE CA"),
        ("10 ALMADEN BLVD, SAN JOSE, CA, 95113", "10  ALMADEN BL  , SAN JOSE CA 95113-0017"),
        ("1000 LA TERRACE CIR, SAN JOSE, CA, 95123", "1000  LA TERRACE CL  , SAN JOSE CA"),
        ("1112 MALLARD RIDGE LOOP, SAN JOSE, CA, 95120", "1112  MALLARD RIDGE LP  , SAN JOSE CA"),
        ("1007 CAPITOL EXPY, SAN JOSE, CA, 95121", "1007 E CAPITOL EX  , SAN JOSE CA 95121-2415"),
        ("1071 RYMAR TER, SAN JOSE, CA, 95133", "1071  RYMAR TR  , SAN JOSE CA 95133-0000"),
        ("1360 CHARMWOOD SQ, SAN JOSE, CA, 95117", "1360  CHARMWOOD SQ  , SAN JOSE CA"),
        ("1555 OLD BAYSHORE HWY, SAN JOSE, CA, 95112", "1555  OLD BAYSHORE HY  , SAN JOSE CA"),
    ],
)
def test_san_jose_street_types_match_the_census_spelling(parcel: str, record: str) -> None:
    """FV-2: ``PY`` was unknown, so Country Club Parkway matched nothing.

    Delete-the-fix: remove any of these abbreviations from ``SUFFIX_MAP`` and
    its row fails, all but SQ, which the two sides already spell alike.
    """
    assert is_address_match(parcel, record)


def test_an_unknown_street_type_is_not_another_types_match() -> None:
    assert not is_address_match("10 ALMADEN BLVD, SAN JOSE, CA", "10  ALMADEN WY  , SAN JOSE CA")
    assert not is_address_match("10 ALMADEN BLVD, SAN JOSE, CA", "10  ALMADEN CI  , SAN JOSE CA")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("1", "1ST"),
        ("2", "2ND"),
        ("3", "3RD"),
        ("5", "5TH"),
        ("11", "11TH"),
        ("12", "12TH"),
        ("13", "13TH"),
        ("21", "21ST"),
        ("33", "33RD"),
        ("112", "112TH"),
        ("SANTA CLARA", "SANTA CLARA"),
        ("5TH", "5TH"),
        ("", ""),
    ],
)
def test_with_ordinal(name: str, expected: str) -> None:
    assert with_ordinal(name) == expected


def test_str_is_a_street() -> None:
    """CA-11: production's ``1535 fillmore str`` returned 7 Denver rows and
    matched none. Delete-the-fix: remove ``STR`` from ``SUFFIX_MAP``."""
    assert normalize_address("1535 fillmore str") == "1535 FILLMORE ST"
    assert is_address_match("1535 fillmore str", "1535 N FILLMORE ST")
    matches = match_records(
        "1535 fillmore str",
        ["1535 N FILLMORE ST", "1535 N Fillmore St 101", "1535 S FILLMORE ST"],
        implied_directions=_DENVER,
    )
    assert matches.keep == [True, True, False]
    assert not is_address_match("1535 fillmore str", "1535 FILLMORE AVE")


# ── match_records: never both directions of one street (NV-02) ───────────────
#
# Delete-the-fix: make ``match_records`` keep every record that matches alone
# (``keep = [extra is not None for extra in extras]``) and the S BROADWAY,
# S PEARL and two-direction tests below all fail.

_DENVER = frozenset({"N", "E"})


def test_extra_directions_names_what_the_parcel_lacks() -> None:
    assert extra_directions("1600 BROADWAY", "1600 N Broadway 470") == {"N"}
    assert extra_directions("1600 BROADWAY", "1600 BROADWAY") == frozenset()
    assert extra_directions("4800 N TELLURIDE ST", "4800 TELLURIDE") == frozenset()
    assert extra_directions("1300 4TH ST", "1300 4TH ST SE") == {"SE"}
    assert extra_directions("100 N MAIN ST", "100 S MAIN ST") is None
    assert extra_directions("1600 BROADWAY", "1600 GLENARM PL") is None


def test_denver_keeps_north_broadway_and_drops_south() -> None:
    """The local parcel: 97 permits at 1600 N BROADWAY, one at 1600 S BROADWAY."""
    records = ["1600 N Broadway", "1600 S Broadway", "1600 BROADWAY", "1600 N BROADWAY 470"]

    result = match_records("1600 BROADWAY, DENVER, CO, 80202", records, implied_directions=_DENVER)

    assert result.keep == [True, False, True, True]
    assert result.undecided == frozenset()


def test_denver_keeps_the_direction_the_census_dropped() -> None:
    bannock = match_records(
        "1437 BANNOCK ST, DENVER, CO, 80202",
        ["1437 N Bannock St", "1437 N BANNOCK ST 484"],
        implied_directions=_DENVER,
    )
    northfield = match_records(
        "8340 NORTHFIELD BLVD, DENVER, CO, 80238",
        ["8340 E Northfield Blvd 1670 Unit"],
        implied_directions=_DENVER,
    )

    assert bannock.keep == [True, True]
    assert northfield.keep == [True]


def test_denver_drops_a_south_record_that_arrives_alone() -> None:
    """The other local wrong row: 1500 PEARL ST is at Colfax, and its one
    stored permit is for 1500 S PEARL ST, five kilometres south."""
    result = match_records(
        "1500 PEARL ST, DENVER, CO, 80203", ["1500 S PEARL ST 100"], implied_directions=_DENVER
    )

    assert result.keep == [False]


def test_denver_keeps_a_west_parcel_on_its_own_street() -> None:
    """CA-7: the Census answered "1900 W 32nd Ave" with the W kept, so a W
    parcel is matched on its W and Denver's rule has nothing to add."""
    records = ["1900 W 32ND AVE", "1900 W 32nd Ave 2", "1900 E 32ND AVE", "1900 32ND AVE"]

    result = match_records(
        "1900 W 32ND AVE, DENVER, CO, 80211", records, implied_directions=_DENVER
    )

    assert result.keep == [True, True, False, True]


def test_one_extra_direction_is_kept_where_the_county_is_not_known() -> None:
    result = match_records("100 MAIN ST", ["100 N MAIN ST", "100 MAIN ST", "100 N MAIN ST 2"])

    assert result.keep == [True, True, True]
    assert result.undecided == frozenset()


def test_two_extra_directions_keep_neither_where_the_county_is_not_known() -> None:
    """Cannot decide: both are withheld and named, and the bare record stays."""
    records = ["100 N MAIN ST", "100 S MAIN ST", "100 MAIN ST", "100 OAK ST"]

    result = match_records("100 MAIN ST", records)

    assert result.keep == [False, False, True, False]
    assert result.undecided == {"N", "S"}


def test_a_parcel_with_its_own_direction_needs_no_choice() -> None:
    records = ["4800 N TELLURIDE ST", "4800 TELLURIDE", "4800 S TELLURIDE ST"]

    for implied in (_DENVER, None, frozenset[str]()):
        result = match_records("4800 N TELLURIDE ST", records, implied_directions=implied)
        assert result.keep == [True, True, False]
        assert result.undecided == frozenset()


def test_no_extra_direction_is_kept_where_the_census_drops_none() -> None:
    """An empty set is a statement, not "unknown": one extra direction, which
    is kept where nothing is known, is dropped here (CA-2)."""
    records = ["245 PARK AVENUE", "245 PARK AVENUE SOUTH"]

    unknown = match_records("245 PARK AVE", records)
    drops_none = match_records("245 PARK AVE", records, implied_directions=frozenset())

    assert unknown.keep == [True, True]
    assert drops_none.keep == [True, False]
    assert drops_none.undecided == frozenset()


def test_a_record_with_no_address_is_kept() -> None:
    assert match_records("100 MAIN ST", [None, "100 OAK ST"]).keep == [True, False]


# ── A street type the parcel's street lacks (STATUS.md UA-2) ─────────────────
#
# Parcel 64a47cd8 is 2 Broadway. Its permit answer of 2026-12-27 held 86 rows
# for 2 BROADWAY and 4 for 2 BROADWAY TERRACE, another building in another
# ZIP, and all 90 were kept.

_TWO_BROADWAY = "2 BROADWAY, NEW YORK, NY, 10004"


@pytest.mark.parametrize(
    "record",
    ["2 BROADWAY TERRACE", "2 BROADWAY TER", "2 Broadway Terrace 3", "2 BROADWAY PLACE"],
    ids=["production's record", "abbreviated", "with a unit", "another type"],
)
def test_a_street_type_the_parcel_lacks_is_another_street(record: str) -> None:
    """Delete-the-fix: put ``parcel.suffix and`` back in ``extra_directions``
    and each of these is the parcel's own street."""
    assert extra_directions(_TWO_BROADWAY, record) is None
    assert not is_address_match(_TWO_BROADWAY, record)


@pytest.mark.parametrize("record", ["2 BROADWAY", "2 Broadway 22ND FL", "2 BROADWAY 1410"])
def test_a_parcel_on_a_street_with_no_type_keeps_its_own_records(record: str) -> None:
    assert is_address_match(_TWO_BROADWAY, record)


@pytest.mark.parametrize("implied", [frozenset[str](), None], ids=["New York", "county not known"])
def test_productions_answer_keeps_the_86_and_drops_the_4(implied: frozenset[str] | None) -> None:
    """Fail-closed whatever is known of the county: a lone extra type is not
    kept the way a lone extra direction is where nothing is known."""
    records = ["2 BROADWAY"] * 86 + ["2 BROADWAY TERRACE"] * 4

    result = match_records(_TWO_BROADWAY, records, implied_directions=implied)

    assert result.keep == [True] * 86 + [False] * 4
    assert result.undecided == frozenset()


def test_an_answer_that_is_all_the_other_street_keeps_nothing() -> None:
    """Complete with zero: the answer was read, and none of it is the parcel's."""
    result = match_records(_TWO_BROADWAY, ["2 BROADWAY TERRACE"] * 4)

    assert result.keep == [False] * 4


def test_a_record_that_drops_the_parcels_type_is_still_kept() -> None:
    """The other way round is accepted, not fixed (UA-4): Denver writes
    ``2901 BLAKE`` for Blake Street. A different type is still another street."""
    parcel = "2901 BLAKE ST, DENVER, CO, 80205"

    assert is_address_match(parcel, "2901 BLAKE")
    assert not is_address_match(parcel, "2901 BLAKE AVE")


# ── extract_search_terms ──────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1600 Pennsylvania Ave NW", ("1600", "PENNSYLVANIA")),
        # Directional prefix skipped so the LIKE query targets the name
        ("1437 N Bannock St", ("1437", "BANNOCK")),
        ("245 EAST 17 STREET", ("245", "17")),
        # Ordinal dropped here too — NYC DOB stores "17", so a "17TH"
        # search term would return nothing to match against
        ("245 E 17TH ST", ("245", "17")),
        ("", ("", "")),
        ("245", ("245", "")),
    ],
)
def test_extract_search_terms(raw: str, expected: tuple[str, str]) -> None:
    assert extract_search_terms(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected", "was"),
    [
        ("500 E ST SW, WASHINGTON, DC, 20024", ("500", "E"), "ST: the suffix of a lettered street"),
        ("10 WEST ST, NEW YORK, NY, 10004", ("10", "WEST"), "ST: West read as a direction"),
        ("1200 COURT PL, DENVER, CO, 80204", ("1200", "COURT"), "CT: no county stores it so"),
        (
            "100 AVENUE OF THE AMERICAS, NEW YORK, NY, 10013",
            ("100", "AVENUE"),
            "AVE: the name's first word, abbreviated as if it were the suffix",
        ),
    ],
)
def test_search_terms_keep_the_real_street_name(
    raw: str, expected: tuple[str, str], was: str
) -> None:
    """NV-17: the reconcile's four examples.

    Delete-the-fix: take the second normalized token and skip one direction,
    as before, and each row returns what its third column says.
    """
    assert extract_search_terms(raw) == expected, was


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("245 PARK AVE, NEW YORK, NY, 10167", ("245", "PARK")),
        ("350 5TH AVE, NEW YORK, NY, 10118", ("350", "5")),
        ("1300 4TH ST SE, WASHINGTON, DC, 20003", ("1300", "4")),
        ("1600 BROADWAY, DENVER, CO, 80202", ("1600", "BROADWAY")),
        ("4800 N TELLURIDE ST, DENVER, CO, 80249", ("4800", "TELLURIDE")),
        ("200 E Santa Clara St", ("200", "SANTA")),
        ("2 West Loop Road", ("2", "LOOP")),
        ("760 MAINE AVE SW, WASHINGTON, DC, 20024", ("760", "MAINE")),
    ],
)
def test_search_terms_for_ordinary_streets_are_unchanged(
    raw: str, expected: tuple[str, str]
) -> None:
    assert extract_search_terms(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("12804 EMERSON ST, THORNTON, CO, 80241", "THORNTON"),
        ("8601 EMERSON CT, DENVER, CO, 80229", "DENVER"),
        # Lowercase and stray whitespace are the geocoder's, not ours.
        ("200 E Santa Clara St, san jose , CA, 95113", "SAN JOSE"),
        # A raw address that was never geocoded has no city component; None
        # is the honest answer, and covers() reads it as "don't deny".
        # Production's other real shapes, read 2026-08-27.
        ("12804 Emerson Street, Thornton, Colorado 80241", "THORNTON"),
        # A city-level geocode has no street line, so the second component is
        # the state. Digits give it away; a city name has none.
        ("Cupertino, California 95014", None),
        ("1600 PENNSYLVANIA AVE NW", None),
        ("", None),
        ("123 MAIN ST,", None),
    ],
)
def test_city_from_address(raw: str, expected: str | None) -> None:
    from app.services.address_normalizer import city_from_address

    assert city_from_address(raw) == expected


# ── house_number (NV-03, AA4) ────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("1437 BANNOCK ST, DENVER, CO, 80202", "1437"),
        ("1437 Bannock Street, Denver, Colorado 80202", "1437"),
        ("123a Main St, Springfield", "123A"),
        ("40-12 Bell Blvd, Queens, NY", "40-12"),
        ("1 World Trade Center, New York", "1"),
        ("Bannock Street, Denver, Colorado 80273", None),
        ("16th Street Mall, Denver, Colorado", None),
        ("Cupertino, California 95014", None),
        ("12345, Berlin, New York", None),
        ("", None),
    ],
)
def test_house_number(address: str, expected: str | None) -> None:
    assert house_number(address) == expected


# ── has_city_state_or_zip (SP-3) ─────────────────────────────────────────────


@pytest.mark.parametrize(
    "address",
    [
        # The landing page's chips, the seed addresses, a Photon name
        "1600 Pennsylvania Ave NW, Washington, DC 20500",
        "1437 Bannock St, Denver, CO 80202",
        "4321 12th Place Northeast, Washington, District of Columbia 20017",
        # A comma and a word: a city, or a state
        "1 world trade center, ny ny",
        "3602 Decatur St, Denver",
        # A ZIP alone
        "1535 fillmore st 80206",
        "524 Whittier St NW 20012-2746",
        # A state at the end, with no comma
        "1600 Pennsylvania Ave NW Washington DC",
        "350 5th Ave New York NY",
        "100 Broadway New York",
        "123 Main St Denver Colorado",
        # A city after the street's type, with or without NE, CT or WY
        "3602 Decatur St Denver",
        "4321 Dodge St Omaha NE",
        "123 Main St Hartford CT",
        "200 W 24th St Cheyenne WY",
        "100 N St Charles Ave New Orleans",
    ],
)
def test_an_address_that_says_where_it_is(address: str) -> None:
    assert has_city_state_or_zip(address)


@pytest.mark.parametrize(
    "address",
    [
        # Production's fragments, by shape (SP-2, SP-3)
        "4321 12",
        "1535 fillmore str",
        "3602 decatur",
        "524 Whittier",
        # The Census read this "ne" as Nebraska and stored the parcel in Omaha
        "4321 12th Pl ne",
        "123 Oak Hill Ct",
        "500 Court Pl NE",
        # A street named for a state
        "1600 Pennsylvania",
        "500 East Washington",
        "100 New York",
        "742 West Virginia",
        # A type that opens the street's name, and a type inside it
        "100 St Charles Ave",
        "100 N St Charles Ave",
        "12 Avenue A",
        "1200 Court Pl",
        # A ZIP-shaped house number, a unit with or without a comma
        "12345 Main St",
        "12 Main St B2",
        "12 Main St, Apt 4",
        "12 Main St, #4",
        # Read as a street alone: nothing ends the street's name
        "100 Broadway Denver",
    ],
)
def test_a_street_alone_does_not_say_where_it_is(address: str) -> None:
    assert not has_city_state_or_zip(address)
