"""Pillow-facing half of the featured preview renderer (decode + composite).

No other test touches Pillow, so these are what a Pillow upgrade is checked
against: Titiler's PNG-with-alpha decode, the black canvas, transparency
falling through, overlap order, and the RGB flatten before the JPEG save.
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image

from app.services.preview_renderer import composite_tiles, decode_tile

W, H = 4, 2
RED = (200, 10, 10, 255)
BLUE = (10, 10, 200, 255)
CLEAR = (0, 0, 0, 0)


def _png(pixels: list[tuple[int, int, int, int]]) -> bytes:
    img = Image.new("RGBA", (W, H))
    img.putdata(pixels)
    buf = BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def _left_half(colour: tuple[int, int, int, int]) -> list[tuple[int, int, int, int]]:
    return [colour, colour, CLEAR, CLEAR] * H


def _right_half(colour: tuple[int, int, int, int]) -> list[tuple[int, int, int, int]]:
    return [CLEAR, CLEAR, colour, colour] * H


def test_decode_tile_keeps_titiler_alpha() -> None:
    tile = decode_tile(_png(_left_half(RED)))

    assert tile.mode == "RGBA"
    assert tile.size == (W, H)
    assert tile.getpixel((0, 0)) == RED
    assert tile.getpixel((3, 0))[3] == 0


def test_decode_tile_promotes_rgb_png_to_opaque_rgba() -> None:
    buf = BytesIO()
    Image.new("RGB", (W, H), (1, 2, 3)).save(buf, "PNG")

    assert decode_tile(buf.getvalue()).getpixel((0, 0)) == (1, 2, 3, 255)


def test_mosaic_component_fills_the_primary_tiles_gap() -> None:
    primary = decode_tile(_png(_left_half(RED)))
    component = decode_tile(_png(_right_half(BLUE)))

    out = composite_tiles([primary, component], W, H)

    assert out.mode == "RGB"
    assert out.size == (W, H)
    assert [out.getpixel((x, 0)) for x in range(W)] == [RED[:3]] * 2 + [BLUE[:3]] * 2


def test_pixels_no_tile_covers_stay_black() -> None:
    out = composite_tiles([decode_tile(_png(_left_half(RED)))], W, H)

    assert out.getpixel((3, 1)) == (0, 0, 0)


def test_primary_tile_wins_where_both_are_opaque() -> None:
    primary = decode_tile(_png([RED] * (W * H)))
    component = decode_tile(_png(_left_half(BLUE)))

    out = composite_tiles([primary, component], W, H)

    assert [out.getpixel((x, 0)) for x in range(W)] == [RED[:3]] * W


def test_earlier_component_wins_over_later_component() -> None:
    primary = decode_tile(_png(_left_half(RED)))
    first = decode_tile(_png([BLUE] * (W * H)))
    second = decode_tile(_png([(10, 200, 10, 255)] * (W * H)))

    out = composite_tiles([primary, first, second], W, H)

    assert [out.getpixel((x, 0)) for x in range(W)] == [RED[:3]] * 2 + [BLUE[:3]] * 2


def test_flattened_preview_saves_as_jpeg() -> None:
    out = composite_tiles([decode_tile(_png(_left_half(RED)))], W, H)
    buf = BytesIO()
    out.save(buf, "JPEG", quality=85, optimize=True)

    assert Image.open(BytesIO(buf.getvalue())).format == "JPEG"
