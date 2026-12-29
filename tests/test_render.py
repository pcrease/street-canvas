import networkx as nx
import numpy as np
import pytest

from street_canvas.errors import StreetCanvasError
from street_canvas.network import Place
from street_canvas.render import line_width, render_map


@pytest.mark.parametrize(
    ("length", "expected"), [(0, 1.0), (100, 1.0), (101, 1.5), (400, 2.5), (800, 3.5), (9999, 4.5)]
)
def test_line_width_grows_with_street_length(length, expected):
    assert line_width(length) == expected
    assert line_width(length, scale=2) == expected * 2


def test_render_keeps_the_place_proportions_and_border(place):
    image = render_map(place, dpi=20, border_px=30).image
    assert max(image.size) == pytest.approx(25 * 20 + 60, abs=1)
    assert image.width != image.height

    pixels = np.asarray(image.convert("L"))
    assert pixels[:30].min() == 255
    assert pixels[:, :30].min() == 255
    assert pixels.min() < 50


def test_boundary_mask_lines_up_with_the_map(place):
    rendered = render_map(place, dpi=20, border_px=30)
    mask = rendered.boundary_mask.resize(rendered.image.size)
    # The fixture's boundary covers the western half of the streets.
    left, top, right, bottom = mask.point(lambda value: 255 if value > 127 else 0).getbbox()
    streets = np.argwhere(np.asarray(rendered.image.convert("L")) < 128)
    (first_row, first_column), (last_row, last_column) = streets.min(0), streets.max(0)
    assert left == pytest.approx(first_column, abs=4)
    assert top == pytest.approx(first_row, abs=4)
    assert bottom == pytest.approx(last_row, abs=4)
    assert right == pytest.approx((first_column + last_column) / 2, abs=4)


def test_render_rejects_a_place_without_streets(place):
    empty = Place(name="Empty", streets=nx.MultiDiGraph(crs="EPSG:3857"), boundary=place.boundary)
    with pytest.raises(StreetCanvasError, match="no streets"):
        render_map(empty)
