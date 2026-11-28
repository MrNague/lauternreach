
"""Zeitabhängige Erreichbarkeitsanalyse des Busverkehrs."""

from pathlib import Path
from time import perf_counter

import geopandas as gpd
import numpy as np
import pandas as pd
#from scipy.spatial


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

WALK_SPEED_M_PER_MIN = 4000 / 60
MAX_WALK_DISTANCE_M = 1000
MAX_ACCESS_TIME_MIN = 60
REFERENCE_HOUR = 12

ANALYSIS_DATES = [
    "2026-11-27",
    "2026-11-28",
    "2026-11-29",
]



def build_candidates(
    population: gpd.GeoDataFrame,
    stops: gpd.GeoDataFrame,
) -> list:
    """Lädt die mittels Dijkstra berechneten Gehentfernungen."""

    distances = pd.read_parquet(
        PROCESSED / "network_distances.parquet"
    )

    stop_index = {
        stop_id: i
        for i, stop_id in enumerate(stops["stop_id"])
    }

    distances["stop_index"] = (
        distances["stop_id"].map(stop_index)
    )

    if distances["stop_index"].isna().any():
        raise ValueError("Unbekannte Haltestellen-ID.")

    groups = {
        cell_id: group
        for cell_id, group in distances.groupby("cell_id")
    }

    results = []

    for cell_id in population["cell_id"]:

        group = groups.get(cell_id)

        if group is None:
            results.append((
                np.array([], dtype=int),
                np.array([], dtype=float),
            ))
            continue

        indices = group["stop_index"].to_numpy(dtype=int)

        walking_times = (
            group["distance_m"].to_numpy(dtype=float)
            / WALK_SPEED_M_PER_MIN
        )

        results.append((indices, walking_times))

    print("\n=== Netzwerkbasierte Kandidaten ===")
    print(f"Gültige Verbindungen: {len(distances):,}")

    return results


def build_departure_index(
    schedule: pd.DataFrame,
    stop_ids: list,
) -> list[np.ndarray]:
    """Erzeugt sortierte Abfahrtszeiten je Haltepunkt."""

    index = {}

    for stop_id, group in schedule.groupby("stop_id"):
        timestamps = (
            pd.to_datetime(group["departure_datetime"])
            .to_numpy(dtype="datetime64[s]")
            .astype(np.int64)
        )

        index[stop_id] = np.unique(timestamps)

    return [
        index.get(
            stop_id,
            np.array([], dtype=np.int64),
        )
        for stop_id in stop_ids
    ]


def calculate_access(
    start_seconds: int,
    candidates: tuple,
    departure_index: list,
) -> tuple:
    """Berechnet den frühesten erreichbaren Busabfahrtzeitpunkt."""

    indices, walking_times = candidates

    best_access = np.inf
    best_walk = np.nan
    best_wait = np.nan
    best_stop = None

    for stop_index, walk_min in zip(
        indices, walking_times
    ):
        departures = departure_index[stop_index]

        arrival = (
            start_seconds
            + int(np.ceil(walk_min * 60))
        )

        # Binäre Suche nach der nächsten erreichbaren Abfahrt.
        position = np.searchsorted(
            departures,
            arrival,
            side="left",
        )

        if position >= len(departures):
            continue

        departure = departures[position]

        access_min = (
            departure - start_seconds
        ) / 60

        if (
            access_min <= MAX_ACCESS_TIME_MIN
            and access_min < best_access
        ):
            best_access = access_min
            best_walk = walk_min
            best_wait = access_min - walk_min
            best_stop = stop_index

    if best_stop is None:
        return np.nan, np.nan, np.nan, None

    return (
        best_walk,
        best_wait,
        best_access,
        best_stop,
    )


def main() -> None:
    """Berechnet und exportiert die zeitliche Erreichbarkeit."""

    start = perf_counter()

    population = gpd.read_parquet(
        PROCESSED / "population_kl.parquet"
    ).reset_index(drop=True)

    stops = gpd.read_parquet(
        PROCESSED / "stops_kl.parquet"
    ).reset_index(drop=True)

    schedule = pd.read_parquet(
        PROCESSED / "departures_kl.parquet"
    )

    assert population.crs == stops.crs
    assert population.crs.is_projected
    assert population["cell_id"].is_unique

    stop_ids = stops["stop_id"].tolist()
    stop_names = stops["stop_name"].tolist()

    candidates = build_candidates(
        population,
        stops,
    )

    departure_index = build_departure_index(
        schedule,
        stop_ids,
    )

    cells = population[
        [
            "cell_id",
            "latitude",
            "longitude",
            "population",
        ]
    ].to_dict("records")

    rows = []

    for day in ANALYSIS_DATES:

        print(f"\n=== Analyse: {day} ===")

        for hour in range(24):

            timestamp = (
                pd.Timestamp(day)
                + pd.Timedelta(hours=hour)
            )

            start_seconds = int(
                timestamp.value // 10**9
            )

            for i, cell in enumerate(cells):

                walk, wait, access, stop_index = (
                    calculate_access(
                        start_seconds,
                        candidates[i],
                        departure_index,
                    )
                )

                available = stop_index is not None

                rows.append(
                    {
                        **cell,
                        "date": day,
                        "hour": hour,
                        "walking_time_min": walk,
                        "waiting_time_min": wait,
                        "access_time_min": access,
                        "service_available": available,
                        "nearest_stop_id": (
                            stop_ids[stop_index]
                            if available else None
                        ),
                        "nearest_stop_name": (
                            stop_names[stop_index]
                            if available else None
                        ),
                        "distance_method": "Fußwegenetz (Dijkstra)",
                    }
                )

            print(
                f"{hour:02d}:00 Uhr abgeschlossen"
            )

    result = pd.DataFrame(rows)

    # Vergleich mit der Tagesreferenz um 12 Uhr.
    reference = result.loc[
        result["hour"] == REFERENCE_HOUR,
        ["cell_id", "date", "access_time_min"],
    ].rename(
        columns={
            "access_time_min": "reference_access_min"
        }
    )

    result = result.merge(
        reference,
        on=["cell_id", "date"],
        how="left",
        validate="many_to_one",
    )

    result["after_dark_gap_min"] = (
        result["access_time_min"]
        - result["reference_access_min"]
    )

    result["population"] = (
        result["population"].astype(int)
    )

    result.to_parquet(
        PROCESSED / "accessibility_kl.parquet",
        index=False,
    )

    print("\n=== Ergebnisse ===")
    print(f"Datensätze: {len(result):,}")
    print(f"Gitterzellen: {len(population):,}")
    print(
        f"Einwohner: {population['population'].sum():,}"
    )
    print(
        f"Laufzeit: {perf_counter() - start:.2f} Sekunden"
    )

    print("\n=== Erreichbarkeit innerhalb von 25 Minuten ===")

    for day in ANALYSIS_DATES:
        for hour in [8, 12, 20, 22, 23]:

            subset = result.loc[
                (result["date"] == day)
                & (result["hour"] == hour)
            ]

            total = subset["population"].sum()

            reachable = subset.loc[
                subset["service_available"]
                & subset["access_time_min"].le(25),
                "population",
            ].sum()

            affected = total - reachable

            print(
                f"{day} | {hour:02d}:00 | "
                f"Erreichbar: {reachable:,} | "
                f"Betroffen: {affected:,} | "
                f"Anteil: {reachable / total:.1%}"
            )

    print("\nExport: accessibility_kl.parquet")


if __name__ == "__main__":
    main()
