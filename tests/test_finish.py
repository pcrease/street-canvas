import sys
from types import SimpleNamespace

import pytest
from PIL import Image, ImageChops

from street_canvas import finish
from street_canvas.errors import StreetCanvasError
from street_canvas.finish import (
    add_caption,
    add_credit,
    check_caption,
    fade_to_boundary,
    fit_to_page,
)
from street_canvas.options import PageSize


def test_fade_keeps_the_inside_and_whitens_the_outside():
    mask = Image.new("L", (100, 100), 0)
    mask.paste(255, (0, 0, 50, 100))
    faded = fade_to_boundary(Image.new("RGB", (200, 200), "black"), mask, fade=0.1)
    assert faded.size == (200, 200)
    assert faded.getpixel((50, 100)) == (0, 0, 0)
    assert 0 < faded.getpixel((108, 100))[0] < 255
    assert faded.getpixel((180, 100)) == (255, 255, 255)


@pytest.mark.parametrize(
    ("image_size", "expected"), [((300, 200), (2339, 1654)), ((200, 300), (1654, 2339))]
)
def test_page_follows_the_image_orientation(image_size, expected):
    page = fit_to_page(Image.new("RGB", image_size, "red"), PageSize.A4, dpi=200)
    assert page.size == expected


def test_page_does_not_stretch_the_image():
    page = fit_to_page(Image.new("RGB", (100, 100), "red"), PageSize.A4, dpi=50)
    assert page.getpixel((page.width // 2, page.height // 2)) == (255, 0, 0)
    assert page.getpixel((page.width // 2, 2)) == (255, 255, 255)


def test_remove_background_blends_soft_edges_without_darkening(monkeypatch):
    mask = Image.new("L", (3, 1))
    mask.putdata([0, 128, 255])
    fake = SimpleNamespace(
        new_session=lambda name: None, remove=lambda image, session, only_mask: mask
    )
    monkeypatch.setitem(sys.modules, "rembg", fake)

    result = finish.remove_background(Image.new("RGB", (3, 1), (200, 200, 200)))

    assert [result.getpixel((x, 0))[0] for x in range(3)] == [255, 227, 200]


def credit_box(image: Image.Image) -> tuple[int, int, int, int]:
    """The area that the credit changed."""
    box = ImageChops.difference(image, add_credit(image, dpi=300)).getbbox()
    assert box is not None
    return box


@pytest.mark.parametrize("colour", ["white", "black"])
def test_credit_is_small_and_in_the_bottom_right_corner(colour):
    left, top, right, bottom = credit_box(Image.new("RGB", (2480, 3508), colour))
    assert left > 2480 / 2
    assert top > 3508 * 0.95
    assert 2380 < right < 2480
    assert 3408 < bottom < 3508


def test_credit_has_the_same_size_on_every_page():
    small = credit_box(Image.new("RGB", (2480, 3508), "white"))
    large = credit_box(Image.new("RGB", (4961, 7016), "white"))
    assert large[2] - large[0] == small[2] - small[0]


def test_credit_shrinks_to_fit_a_narrow_image():
    left, _, right, _ = credit_box(Image.new("RGB", (400, 600), "white"))
    assert left > 0
    assert right < 400
    assert right - left > 200


def test_credit_keeps_transparency():
    credited = add_credit(Image.new("RGBA", (800, 800), (0, 0, 0, 0)), dpi=100)
    assert credited.getpixel((0, 0)) == (0, 0, 0, 0)


def ink_rows(image: Image.Image) -> list[tuple[int, int]]:
    """The (first, last) rows of each block of text on a white image."""
    rows = [
        image.crop((0, y, image.width, y + 1)).convert("L").getextrema()[0] < 255
        for y in range(image.height)
    ]
    edges = [y for y in range(1, len(rows)) if rows[y] != rows[y - 1]]
    return list(zip(edges[::2], edges[1::2], strict=True))


@pytest.mark.parametrize("image_size", [(300, 200), (200, 300)])
@pytest.mark.parametrize("dpi", [50, 200])
def test_captioned_page_has_the_paper_size(image_size, dpi):
    image = Image.new("RGB", image_size, "red")
    page = fit_to_page(image, PageSize.A4, dpi, captioned=True)
    captioned = add_caption(page, "Testville", "1° N", dpi)
    assert captioned.size == fit_to_page(image, PageSize.A4, dpi).size


def test_caption_goes_below_the_map_and_above_the_credit():
    image = Image.new("RGB", (1000, 400), "white")
    captioned = add_caption(image, "Testville", "47.9800° N, 8.8000° E", dpi=100)
    title, subtitle = ink_rows(captioned)
    assert title[0] > image.height
    assert title[1] - title[0] > 2 * (subtitle[1] - subtitle[0])
    left, _, right, _ = ImageChops.invert(captioned).getbbox()
    assert abs((left + right) / 2 - 500) < 5

    credit = ImageChops.difference(captioned, add_credit(captioned, dpi=100)).getbbox()
    assert credit[1] > subtitle[1]


def test_caption_without_a_subtitle_has_one_line():
    captioned = add_caption(Image.new("RGB", (1000, 400), "white"), "TEST", None, dpi=100)
    assert len(ink_rows(captioned)) == 1


def test_long_title_shrinks_to_fit():
    captioned = add_caption(Image.new("RGB", (600, 400), "white"), "Long " * 30, None, dpi=100)
    left, _, right, _ = ImageChops.invert(captioned).getbbox()
    assert left >= 600 * 0.09
    assert right <= 600 * 0.91


@pytest.mark.parametrize("title", ["Köln", "Łódź", "Αθήνα", "Москва"])
def test_caption_accepts_accents_and_other_alphabets(title):
    check_caption(title, "50.9° N")


@pytest.mark.parametrize(
    ("title", "subtitle", "message"),
    [
        (None, "x", "needs a --title"),
        (" ", None, "--title is empty"),
        ("東京", None, "no '東', '京'"),
        ("Tokyo", "東京", "no '東', '京'"),
    ],
)
def test_caption_that_cannot_be_drawn_is_refused(title, subtitle, message):
    with pytest.raises(StreetCanvasError, match=message):
        check_caption(title, subtitle)
