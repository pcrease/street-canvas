import networkx as nx
import osmnx as ox
import pytest
from shapely.geometry import box

from street_canvas.network import MAP_CRS, Place, simplify_streets


@pytest.fixture
def raw_streets() -> nx.MultiDiGraph:
    """A 5 by 4 grid of streets, shaped like an unsimplified OSMnx download."""
    graph = nx.MultiDiGraph(crs="EPSG:4326", simplified=False)
    columns, rows, step = 5, 4, 0.003
    for row in range(rows):
        for column in range(columns):
            graph.add_node(
                row * columns + column, x=8.8 + column * step, y=47.98 + row * step, street_count=4
            )

    def add_street(start: int, end: int, osmid: int) -> None:
        for u, v in ((start, end), (end, start)):
            graph.add_edge(u, v, osmid=osmid, length=220.0, oneway=False, reversed=u > v)

    for row in range(rows):
        for column in range(columns):
            node = row * columns + column
            if column < columns - 1:
                add_street(node, node + 1, 100 + row)
            if row < rows - 1:
                add_street(node, node + columns, 200 + column)
    return graph


@pytest.fixture
def place(raw_streets: nx.MultiDiGraph) -> Place:
    """The grid, with a boundary around its western half only."""
    streets = simplify_streets(raw_streets)
    left, bottom, right, top = ox.graph_to_gdfs(streets, nodes=False).total_bounds
    assert streets.graph["crs"] == MAP_CRS
    return Place(
        name="Testville, Testland",
        streets=streets,
        boundary=box(left, bottom, (left + right) / 2, top),
        latitude=47.98,
        longitude=8.8,
    )
