
"""Netzwerkbasierte Gehentfernungen mittels Dijkstra."""

from pathlib import Path
from time import perf_counter

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd

from scipy.spatial import cKDTree


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

MAX_WALK_DISTANCE_M = 1000
MAX_SNAP_DISTANCE_M = 200


def main() -> None:
    """Berechnet erreichbare Haltepunkte je Bevölkerungszelle."""

    start = perf_counter()

    print("Fußwegenetz wird geladen ...")

    graph = nx.read_graphml(
        PROCESSED / "walking_network.graphml"
    )

    population = gpd.read_parquet(
        PROCESSED / "population_kl.parquet"
    ).reset_index(drop=True)

    stops = gpd.read_parquet(
        PROCESSED / "stops_kl.parquet"
    ).reset_index(drop=True)

    assert population.crs == stops.crs
    assert population.crs.to_epsg() == 3035

    # Räumlicher Index für die Zuordnung zum Wegenetz.
    node_ids = list(graph.nodes)

    node_xy = np.array([
        (
            float(graph.nodes[node]["x"]),
            float(graph.nodes[node]["y"]),
        )
        for node in node_ids
    ])

    tree = cKDTree(node_xy)

    population_xy = np.column_stack([
        population.geometry.x,
        population.geometry.y,
    ])

    stop_xy = np.column_stack([
        stops.geometry.x,
        stops.geometry.y,
    ])

    population_offsets, population_indices = tree.query(
        population_xy
    )

    stop_offsets, stop_indices = tree.query(stop_xy)

    population_nodes = [
        node_ids[i] for i in population_indices
    ]

    stop_nodes = [
        node_ids[i] for i in stop_indices
    ]

    print("\n=== Netzwerkzuordnung ===")
    print(f"Gitterzellen: {len(population_nodes):,}")
    print(f"Haltepunkte: {len(stop_nodes):,}")

    print(
        "Mittlere Zuordnungsdistanz der Gitterzellen: "
        f"{population_offsets.mean():.2f} m"
    )

    print(
        "Mittlere Zuordnungsdistanz der Haltepunkte: "
        f"{stop_offsets.mean():.2f} m"
    )

    valid_population = (
        population_offsets <= MAX_SNAP_DISTANCE_M
    )

    valid_stops = (
        stop_offsets <= MAX_SNAP_DISTANCE_M
    )

    print(
        f"Nicht zuordenbare Gitterzellen: "
        f"{(~valid_population).sum()}"
    )

    print(
        f"Nicht zuordenbare Haltepunkte: "
        f"{(~valid_stops).sum()}"
    )

    # Luftlinienbasierte Kandidaten reduzieren
    # die Anzahl der benötigten Vergleiche.
    stop_tree = cKDTree(stop_xy)

    candidates = stop_tree.query_ball_point(
        population_xy,
        r=MAX_WALK_DISTANCE_M,
    )

    rows = []
    distance_cache = {}

    print("\n=== Dijkstra-Berechnung ===")

    for i, source_node in enumerate(population_nodes):

        if not valid_population[i]:
            continue

        if source_node not in distance_cache:

            distance_cache[source_node] = (
                nx.single_source_dijkstra_path_length(
                    graph,
                    source=source_node,
                    cutoff=MAX_WALK_DISTANCE_M,
                    weight="length",
                )
            )

        distances = distance_cache[source_node]

        for j in candidates[i]:

            if not valid_stops[j]:
                continue

            target_node = stop_nodes[j]

            if target_node not in distances:
                continue

            # Anschlusswege zwischen Koordinate und
            # Netzwerkknoten werden berücksichtigt.
            total_distance = (
                population_offsets[i]
                + distances[target_node]
                + stop_offsets[j]
            )

            if total_distance > MAX_WALK_DISTANCE_M:
                continue

            rows.append({
                "cell_id": population.iloc[i]["cell_id"],
                "stop_id": stops.iloc[j]["stop_id"],
                "distance_m": float(total_distance),
            })

        if (i + 1) % 250 == 0:
            print(
                f"{i + 1}/{len(population)} "
                "Gitterzellen verarbeitet"
            )

    result = pd.DataFrame(
        rows,
        columns=["cell_id", "stop_id", "distance_m"],
    )

    if result.empty:
        raise ValueError(
            "Keine erreichbaren Haltepunkte gefunden."
        )

    assert not result.duplicated(
        ["cell_id", "stop_id"]
    ).any()

    assert result["distance_m"].between(
        0, MAX_WALK_DISTANCE_M
    ).all()

    result.to_parquet(
        PROCESSED / "network_distances.parquet",
        index=False,
    )

    print("\n=== Ergebnisse ===")
    print(f"Gitterzellen insgesamt: {len(population):,}")
    print(
        "Gitterzellen mit Haltestellenzugang: "
        f"{result['cell_id'].nunique():,}"
    )
    print(f"Gültige Verbindungen: {len(result):,}")
    print(
        f"Dijkstra-Ausführungen: "
        f"{len(distance_cache):,}"
    )
    print(
        f"Mittlere Gehstrecke: "
        f"{result['distance_m'].mean():.2f} m"
    )
    print(
        f"Laufzeit: {perf_counter() - start:.2f} Sekunden"
    )
    print("\nExport: network_distances.parquet")


if __name__ == "__main__":
    main()
