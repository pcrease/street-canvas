"""Draw a street network as a black and white map."""

from dataclasses import dataclass

import networkx as nx
import numpy as np
import osmnx as ox
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image, ImageDraw, ImageOps
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry

from street_canvas.errors import StreetCanvasError
from street_canvas.network import Place

# Longest side of the drawing, before the white border is added.
FIGURE_INCHES = 25

# Longest side of the boundary mask. It only drives a soft fade, so it can be small.
MASK_PIXELS = 1024

# (longest street length in metres, line width in points at line scale 1)
LINE_WIDTHS = [(100, 1.0), (200, 1.5), (400, 2.5), (800, 3.5), (float("inf"), 4.5)]


@dataclass(frozen=True)
class RenderedMap:
    """A map image and a matching mask that is white inside the place's boundary."""

    image: Image.Image
    boundary_mask: Image.Image


@dataclass(frozen=True)
class Extent:
    """The area covered by an image, in map units."""

    left: float
    bottom: float
    right: float
    top: float

    @property
    def width(self) -> float:
        """Width in map units."""
        return self.right - self.left

    @property
    def height(self) -> float:
        """Height in map units."""
        return self.top - self.bottom


def line_width(length: float, scale: float = 1.0) -> float:
    """Return the line width for a street, so that longer streets stand out."""
    return next(width for limit, width in LINE_WIDTHS if length <= limit) * scale


def render_map(
    place: Place, *, dpi: int = 300, line_scale: float = 1.0, border_px: int = 600
) -> RenderedMap:
    """Draw a place's streets in black on white, surrounded by a plain border."""
    if place.streets.number_of_edges() == 0:
        raise StreetCanvasError("The place has no streets to draw.")

    image, extent = _draw_streets(place.streets, dpi, line_scale)
    border_units = border_px * extent.width / image.width
    bordered = Extent(
        extent.left - border_units,
        extent.bottom - border_units,
        extent.right + border_units,
        extent.top + border_units,
    )
    return RenderedMap(
        image=ImageOps.expand(image, border=border_px, fill="white"),
        boundary_mask=_draw_boundary(place.boundary, bordered),
    )


def _draw_streets(
    streets: nx.MultiDiGraph, dpi: int, line_scale: float
) -> tuple[Image.Image, Extent]:
    left, bottom, right, top = ox.graph_to_gdfs(streets, nodes=False).total_bounds
    longest = max(right - left, top - bottom)
    if longest <= 0:
        raise StreetCanvasError("The streets do not cover an area that can be drawn.")
    pad = longest * 0.02
    extent = Extent(left - pad, bottom - pad, right + pad, top + pad)

    # Size the figure to the map's own proportions, so the axes fill it exactly
    # and every pixel corresponds to a known position.
    inches_per_unit = FIGURE_INCHES / max(extent.width, extent.height)
    figure = Figure(
        figsize=(extent.width * inches_per_unit, extent.height * inches_per_unit),
        dpi=dpi,
        facecolor="white",
    )
    canvas = FigureCanvasAgg(figure)
    axes = figure.add_axes((0, 0, 1, 1))
    ox.plot_graph(
        streets,
        ax=axes,
        bbox=(extent.left, extent.bottom, extent.right, extent.top),
        node_size=0,
        edge_color="black",
        edge_linewidth=[
            line_width(length, line_scale)
            for _, _, length in streets.edges(data="length", default=0)
        ],
        show=False,
    )
    canvas.draw()  # type: ignore[no-untyped-call]
    pixels = np.asarray(canvas.buffer_rgba())  # type: ignore[no-untyped-call]
    return Image.fromarray(pixels).convert("RGB"), extent


def _draw_boundary(boundary: BaseGeometry, extent: Extent) -> Image.Image:
    pixels_per_unit = MASK_PIXELS / max(extent.width, extent.height)
    size = (
        max(1, round(extent.width * pixels_per_unit)),
        max(1, round(extent.height * pixels_per_unit)),
    )
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)

    def draw_ring(ring: BaseGeometry, fill: int) -> None:
        draw.polygon(
            [
                ((x - extent.left) * pixels_per_unit, (extent.top - y) * pixels_per_unit)
                for x, y, *_ in ring.coords
            ],
            fill=fill,
        )

    polygons = boundary.geoms if isinstance(boundary, MultiPolygon) else [boundary]
    for polygon in polygons:
        if isinstance(polygon, Polygon):
            draw_ring(polygon.exterior, 255)
            for hole in polygon.interiors:
                draw_ring(hole, 0)
    return mask
