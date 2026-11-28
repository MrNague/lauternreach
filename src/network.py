
"""Aufbau eines lokalen Fußwegenetzes aus OpenStreetMap."""

from pathlib import Path
from time import perf_counter
from math import hypot

import geopandas as gpd
import networkx as nx
import osmium

from pyproj import Transformer


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

WALKABLE_HIGHWAYS = {
    "footway",
    "path",
    "pedestrian",
    "living_street",
    "residential",
    "service",
    "unclassified",
    "tertiary",
    "tertiary_link",
    "secondary",
    "secondary_link",
    "primary",
    "primary_link",
    "steps",
    "track",
    "cycleway",
    "road",
}

BLOCKED_ACCESS = {"private", "no"}

FOOT_ALLOWED = {
    "yes",
    "designated",
    "permissive",
    "official",
}


class WalkingNetworkHandler(osmium.SimpleHandler):
    """Extrahiert potenziell begehbare Straßen und Wege."""

    def __init__(self, bounds):
        super().__init__()

        self.bounds = bounds
        self.graph = nx.Graph()

        self.transformer = Transformer.from_crs(
            "EPSG:4326",
            "EPSG:3035",
            always_xy=True,
        )

        self.graph.graph["crs"] = "EPSG:3035"

    def inside(self, lon, lat):
        """Prüft, ob ein Punkt im Untersuchungsbereich liegt."""

        min_x, min_y, max_x, max_y = self.bounds

        return (
            min_x <= lon <= max_x
            and min_y <= lat <= max_y
        )

    def way(self, way):
        """Verarbeitet einen potenziell begehbaren OSM-Weg."""

        highway = way.tags.get("highway")

        if highway not in WALKABLE_HIGHWAYS:
            return

        foot = way.tags.get("foot", "")
        access = way.tags.get("access", "")

        if foot in BLOCKED_ACCESS:
            return

        if access in BLOCKED_ACCESS and foot not in FOOT_ALLOWED:
            return

        if highway == "cycleway" and foot not in FOOT_ALLOWED:
            return

        if way.tags.get("motorroad") == "yes":
            return

        previous = None

        for node in way.nodes:

            if not node.location.valid():
                previous = None
                continue

            lon = node.location.lon
            lat = node.location.lat

            if not self.inside(lon, lat):
                previous = None
                continue

            node_id = int(node.ref)

            if node_id not in self.graph:

                x, y = self.transformer.transform(lon, lat)

                self.graph.add_node(
                    node_id,
                    x=float(x),
                    y=float(y),
                    longitude=float(lon),
                    latitude=float(lat),
                )

            if previous is not None and previous != node_id:

                a = self.graph.nodes[previous]
                b = self.graph.nodes[node_id]

                distance = hypot(
                    a["x"] - b["x"],
                    a["y"] - b["y"],
                )

                if distance > 0:

                    self.graph.add_edge(
                        previous,
                        node_id,
                        length=float(distance),
                    )

            previous = node_id


def main():
    """Erstellt und speichert das lokale Fußwegenetz."""

    start = perf_counter()

    boundary = gpd.read_file(
        RAW / "kaiserslautern_boundary.geojson"
    ).to_crs("EPSG:3035")

    # Puffer verhindert eine zu frühe Abschneidung
    # von Wegen in Grenznähe.
    buffered = boundary.copy()

    buffered["geometry"] = buffered.geometry.buffer(2000)

    bounds = buffered.to_crs("EPSG:4326").total_bounds

    print("\n=== Aufbau des Fußwegenetzes ===")
    print("OSM-Datei wird verarbeitet ...")

    handler = WalkingNetworkHandler(bounds)

    handler.apply_file(
        str(RAW / "rheinland-pfalz.osm.pbf"),
        locations=True,
        idx="flex_mem",
    )

    graph = handler.graph

    graph.remove_nodes_from(
        list(nx.isolates(graph))
    )

    if graph.number_of_nodes() == 0:
        raise ValueError("Kein Fußwegenetz gefunden.")

    components = list(nx.connected_components(graph))

    largest = max(components, key=len)

    total_length = sum(
        edge["length"]
        for _, _, edge in graph.edges(data=True)
    )

    print("\n=== Netzwerkstatistik ===")
    print(f"Knoten: {graph.number_of_nodes():,}")
    print(f"Kanten: {graph.number_of_edges():,}")
    print(f"Zusammenhangskomponenten: {len(components):,}")
    print(f"Größte Komponente: {len(largest):,} Knoten")
    print(f"Netzlänge: {total_length / 1000:,.2f} km")

    output = PROCESSED / "walking_network.graphml"

    nx.write_graphml(graph, output)

    print(f"\nExport: {output.name}")
    print(f"Laufzeit: {perf_counter() - start:.2f} Sekunden")


if __name__ == "__main__":
    main()
