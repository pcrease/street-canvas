"""Download and simplify street networks from OpenStreetMap."""

from dataclasses import dataclass

import networkx as nx
import osmnx as ox
import requests
from shapely.geometry.base import BaseGeometry

from street_canvas.errors import StreetCanvasError
from street_canvas.options import NetworkType

# Web Mercator. It keeps local shapes, so towns look as they do on web maps.
MAP_CRS = "EPSG:3857"

# Junctions closer together than this, in map units, are merged into one.
JUNCTION_TOLERANCE = 10


@dataclass(frozen=True)
class Place:
    """A town's full name and position, with its streets and boundary in ``MAP_CRS``."""

    name: str
    streets: nx.MultiDiGraph
    boundary: BaseGeometry
    latitude: float
    longitude: float

    @property
    def coordinates(self) -> str:
        """The position in degrees, for example '47.6592° N, 9.1751° E'."""
        north_south = "N" if self.latitude >= 0 else "S"
        east_west = "E" if self.longitude >= 0 else "W"
        return f"{abs(self.latitude):.4f}° {north_south}, {abs(self.longitude):.4f}° {east_west}"


def fetch_place(
    query: str, network_type: NetworkType = NetworkType.ALL, match: int | None = None
) -> Place:
    """Download the streets and boundary of a place.

    Args:
        query: The place name to search for.
        network_type: Which streets to include.
        match: Which search result to use, counting from 1. By default, the
            first result that is an area.
    """
    try:
        area = ox.geocode_to_gdf(query, which_result=match)
        streets = ox.graph_from_polygon(
            area.geometry.iloc[0], network_type=network_type.value, simplify=False, retain_all=True
        )
    except requests.RequestException as error:
        raise StreetCanvasError(f"Could not reach OpenStreetMap: {error}") from error
    except (TypeError, ValueError) as error:
        # OSMnx raises TypeError when the match is a point rather than an area.
        # Its "no results" errors are subclasses of ValueError.
        raise StreetCanvasError(f"Could not get a map of {query!r}: {error}") from error
    return Place(
        name=area["display_name"].iloc[0],
        streets=simplify_streets(streets),
        boundary=area.to_crs(MAP_CRS).geometry.iloc[0],
        latitude=area["lat"].iloc[0],
        longitude=area["lon"].iloc[0],
    )


def use_overpass_server(url: str) -> None:
    """Download streets from the Overpass server at ``url``, ending in ``/api``."""
    ox.settings.overpass_url = url.rstrip("/")
    # OSMnx reads the server's status page to decide how long to wait. It only
    # understands servers with a fixed number of slots, and waits forever on
    # those without a rate limit.
    ox.settings.overpass_rate_limit = False


def simplify_streets(streets: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """Project a raw OSM graph and merge the detail that would clutter a poster.

    Nodes that only describe a bend are folded into their street, except where
    the OSM way changes. Clusters of nearby junctions become a single junction.
    """
    simplified = ox.simplify_graph(streets, edge_attrs_differ=["osmid"])
    projected = ox.project_graph(simplified, to_crs=MAP_CRS)
    return ox.consolidate_intersections(
        projected, tolerance=JUNCTION_TOLERANCE, rebuild_graph=True, dead_ends=False
    )
