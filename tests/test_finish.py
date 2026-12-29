import sys
from types import SimpleNamespace

import pytest
from PIL import Image, ImageChops

from street_canvas import finish
from street_canvas.finish import add_credit, fade_to_boundary, fit_to_page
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
