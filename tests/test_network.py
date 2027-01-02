from dataclasses import replace

import geopandas as gpd
import osmnx as ox
import pytest
import requests
from shapely.geometry import box

from street_canvas.errors import StreetCanvasError
from street_canvas.network import MAP_CRS, fetch_place, simplify_streets
from street_canvas.options import NetworkType


def test_simplify_projects_and_keeps_streets(raw_streets):
    streets = simplify_streets(raw_streets)
    assert streets.graph["crs"] == MAP_CRS
    assert 0 < streets.number_of_edges() <= raw_streets.number_of_edges()
    assert all(length > 0 for *_, length in streets.edges(data="length"))


def test_fetch_place_draws_the_chosen_match(monkeypatch, raw_streets):
    area = gpd.GeoDataFrame(
        {"display_name": ["Testville, Testland"], "lat": [47.985], "lon": [8.81]},
        geometry=[box(8.8, 47.98, 8.82, 47.99)],
        crs="EPSG:4326",
    )
    requested = {}

    def fake_geocode(query, which_result):
        requested.update(query=query, match=which_result)
        return area

    def fake_download(polygon, **options):
        requested.update(options, polygon=polygon)
        return raw_streets

    monkeypatch.setattr(ox, "geocode_to_gdf", fake_geocode)
    monkeypatch.setattr(ox, "graph_from_polygon", fake_download)

    place = fetch_place("Testville", NetworkType.DRIVE, match=2)

    assert place.name == "Testville, Testland"
    assert (place.latitude, place.longitude) == (47.985, 8.81)
    assert (requested["query"], requested["match"]) == ("Testville", 2)
    assert requested["polygon"] == area.geometry.iloc[0]
    assert requested["network_type"] == "drive"
    assert place.boundary.bounds[0] > 900_000  # Web Mercator metres, not degrees


@pytest.mark.parametrize(
    ("latitude", "longitude", "expected"),
    [
        (47.65918, 9.17507, "47.6592° N, 9.1751° E"),
        (-34.6037, -58.3816, "34.6037° S, 58.3816° W"),
    ],
)
def test_coordinates_name_the_hemispheres(place, latitude, longitude, expected):
    moved = replace(place, latitude=latitude, longitude=longitude)
    assert moved.coordinates == expected


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (requests.ConnectionError("offline"), "Could not reach OpenStreetMap"),
        (ValueError("no results"), "Could not get a map of 'Nowhere'"),
        (TypeError("not a polygon"), "Could not get a map of 'Nowhere'"),
    ],
)
def test_fetch_place_explains_failures(monkeypatch, error, message):
    def fail(query, which_result):
        raise error

    monkeypatch.setattr(ox, "geocode_to_gdf", fail)
    with pytest.raises(StreetCanvasError, match=message):
        fetch_place("Nowhere")
