
"""Simulation zusätzlicher Busfahrten auf bestehenden Linien."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

ANALYSIS_DATE = "2026-11-27"
ANALYSIS_HOUR = 23

ACCESS_THRESHOLD_MIN = 25
MAX_ACCESS_TIME_MIN = 60
WALK_SPEED_M_PER_MIN = 4000 / 60

START_MINUTES = [0, 5, 10, 15, 20]


def build_trip_templates(
    schedule: pd.DataFrame,
) -> list[dict]:
    """Extrahiert unterschiedliche lokale Fahrtprofile."""

    daily = schedule.loc[
        schedule["service_date"].eq(ANALYSIS_DATE)
    ].copy()

    templates = []
    signatures = set()

    for trip_id, group in daily.groupby("trip_id"):

        group = group.sort_values(
            "departure_seconds"
        )

        if group["stop_id"].nunique() < 2:
            continue

        first_departure = int(
            group["departure_seconds"].min()
        )

        offsets = (
            group["departure_seconds"]
            - first_departure
        ).astype(int)

        stop_ids = group["stop_id"].tolist()

        route_id = str(group["route_id"].iloc[0])
        route_name = str(
            group["route_short_name"].iloc[0]
        )

        signature = (
            route_id,
            tuple(zip(stop_ids, offsets)),
        )

        if signature in signatures:
            continue

        signatures.add(signature)

        templates.append({
            "trip_id": str(trip_id),
            "route_id": route_id,
            "route_name": route_name,
            "stop_ids": stop_ids,
            "offsets_seconds": offsets.to_numpy(),
            "first_stop_id": stop_ids[0],
            "last_stop_id": stop_ids[-1],
        })

    return templates


def evaluate_candidate(
    template: dict,
    start_minute: int,
    stop_connections: dict,
    baseline_times: np.ndarray,
    population: np.ndarray,
) -> tuple[dict, np.ndarray, np.ndarray]:
    """Bewertet eine hypothetische zusätzliche Busfahrt."""

    simulated = baseline_times.copy()

    for stop_id, offset in zip(
        template["stop_ids"],
        template["offsets_seconds"],
    ):

        connections = stop_connections.get(stop_id)

        if connections is None:
            continue

        cell_indices, walking_times = connections

        departure_min = (
            start_minute + offset / 60
        )

        if departure_min > MAX_ACCESS_TIME_MIN:
            continue

        # Einstieg ist nur nach Erreichen
        # des Haltepunkts möglich.
        feasible = (
            np.ceil(walking_times * 60)
            <= departure_min * 60 + 1e-8
        )

        indices = cell_indices[feasible]

        simulated[indices] = np.minimum(
            simulated[indices],
            departure_min,
        )

    before = baseline_times <= ACCESS_THRESHOLD_MIN
    after = simulated <= ACCESS_THRESHOLD_MIN

    newly_reached = ~before & after

    gained_population = int(
        population[newly_reached].sum()
    )

    affected_before = int(
        population[~before].sum()
    )

    affected_after = int(
        population[~after].sum()
    )

    metadata = {
        "date": ANALYSIS_DATE,
        "hour": ANALYSIS_HOUR,
        "threshold_min": ACCESS_THRESHOLD_MIN,
        "route_id": template["route_id"],
        "route_name": template["route_name"],
        "source_trip_id": template["trip_id"],
        "first_stop_id": template["first_stop_id"],
        "last_stop_id": template["last_stop_id"],
        "departure_time": (
            f"{ANALYSIS_HOUR:02d}:{start_minute:02d}"
        ),
        "stop_count": len(
            set(template["stop_ids"])
        ),
        "affected_before": affected_before,
        "affected_after": affected_after,
        "newly_reached_population": gained_population,
        "coverage_before_pct": float(
            population[before].sum()
            / population.sum() * 100
        ),
        "coverage_after_pct": float(
            population[after].sum()
            / population.sum() * 100
        ),
    }

    return metadata, newly_reached, simulated


def main() -> None:
    """Berechnet und exportiert alle Fahrtszenarien."""

    start = perf_counter()

    accessibility = pd.read_parquet(
        PROCESSED / "accessibility_kl.parquet"
    )

    distances = pd.read_parquet(
        PROCESSED / "network_distances.parquet"
    )

    schedule = pd.read_parquet(
        PROCESSED / "departures_kl.parquet"
    )

    stops = pd.read_parquet(
        PROCESSED / "stops_kl.parquet"
    )

    baseline = accessibility.loc[
        accessibility["date"].eq(ANALYSIS_DATE)
        & accessibility["hour"].eq(ANALYSIS_HOUR)
    ].copy().reset_index(drop=True)

    assert len(baseline) == 2179
    assert baseline["cell_id"].is_unique
    assert baseline["population"].sum() == 99625
    assert baseline["distance_method"].eq(
        "Fußwegenetz (Dijkstra)"
    ).all()

    population = baseline["population"].to_numpy(
        dtype=np.int64
    )

    baseline_times = (
        baseline["access_time_min"]
        .fillna(np.inf)
        .to_numpy(dtype=float)
    )

    cell_index = {
        cell_id: i
        for i, cell_id in enumerate(
            baseline["cell_id"]
        )
    }

    distances["cell_index"] = (
        distances["cell_id"].map(cell_index)
    )

    assert distances["cell_index"].notna().all()

    distances["walking_time_min"] = (
        distances["distance_m"]
        / WALK_SPEED_M_PER_MIN
    )

    stop_connections = {
        stop_id: (
            group["cell_index"].to_numpy(dtype=int),
            group["walking_time_min"].to_numpy(
                dtype=float
            ),
        )
        for stop_id, group in distances.groupby(
            "stop_id"
        )
    }

    stop_names = (
        stops.set_index("stop_id")["stop_name"]
        .to_dict()
    )

    templates = build_trip_templates(schedule)

    print("\n=== Mobility Simulator ===")
    print(f"Fahrtprofile: {len(templates):,}")
    print(
        f"Potenzielle Szenarien: "
        f"{len(templates) * len(START_MINUTES):,}"
    )

    records = []
    all_masks = []
    all_times = []

    for i, template in enumerate(templates):

        for minute in START_MINUTES:

            metadata, mask, times = evaluate_candidate(
                template,
                minute,
                stop_connections,
                baseline_times,
                population,
            )

            if metadata["newly_reached_population"] == 0:
                continue

            scenario_id = f"S{len(records) + 1:05d}"

            metadata["scenario_id"] = scenario_id

            metadata["first_stop_name"] = stop_names.get(
                metadata["first_stop_id"], ""
            )

            metadata["last_stop_name"] = stop_names.get(
                metadata["last_stop_id"], ""
            )

            metadata["coverage_gain_pp"] = (
                metadata["coverage_after_pct"]
                - metadata["coverage_before_pct"]
            )

            records.append(metadata)
            all_masks.append(mask)
            all_times.append(times)

        if (i + 1) % 100 == 0:
            print(
                f"{i + 1}/{len(templates)} "
                "Fahrtprofile verarbeitet"
            )

    if not records:
        raise ValueError(
            "Keine wirksamen Fahrtszenarien gefunden."
        )

    scenarios = pd.DataFrame(records)

    scenarios = scenarios.sort_values(
        ["newly_reached_population", "scenario_id"],
        ascending=[False, True],
    )

    scenarios.to_csv(
        PROCESSED / "simulation_scenarios.csv",
        index=False,
    )

    # Interne Matrizen für den Optimierungsalgorithmus.
    np.savez_compressed(
        PROCESSED / "simulation_candidates.npz",
        scenario_ids=np.array(
            [record["scenario_id"] for record in records]
        ),
        masks=np.asarray(all_masks, dtype=bool),
        access_times=np.asarray(
            all_times,
            dtype=np.float32,
        ),
    )

    baseline[
        [
            "cell_id",
            "latitude",
            "longitude",
            "population",
            "access_time_min",
        ]
    ].to_parquet(
        PROCESSED / "simulation_cells.parquet",
        index=False,
    )

    print("\n=== Beste Einzelfahrtszenarien ===")

    columns = [
        "scenario_id",
        "route_name",
        "departure_time",
        "newly_reached_population",
        "affected_after",
        "coverage_after_pct",
    ]

    print(
        scenarios[columns]
        .head(15)
        .round(2)
        .to_string(index=False)
    )

    print(
        f"\nWirksame Szenarien: "
        f"{len(scenarios):,}"
    )

    print(
        f"Laufzeit: "
        f"{perf_counter() - start:.2f} Sekunden"
    )

    print("\nExport:")
    print("simulation_scenarios.csv")
    print("simulation_candidates.npz")
    print("simulation_cells.parquet")


if __name__ == "__main__":
    main()
