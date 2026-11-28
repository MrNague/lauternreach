
"""Bevölkerungsgewichtete Optimierung zusätzlicher Busfahrten."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

MAX_ADDITIONAL_TRIPS = 10
ACCESS_THRESHOLD_MIN = 25


def greedy_maximum_coverage(
    masks: np.ndarray,
    population: np.ndarray,
    max_trips: int,
) -> list[tuple[int, int, int]]:
    """Wählt Szenarien nach ihrem zusätzlichen Bevölkerungsnutzen."""

    covered = np.zeros(
        len(population),
        dtype=bool,
    )

    selected = np.zeros(
        len(masks),
        dtype=bool,
    )

    results = []

    for _ in range(max_trips):

        # Bereits begünstigte Einwohner werden nicht erneut gezählt.
        remaining_weights = np.where(
            covered,
            0,
            population,
        )

        gains = masks @ remaining_weights

        gains[selected] = -1

        best_index = int(np.argmax(gains))
        marginal_gain = int(gains[best_index])

        if marginal_gain <= 0:
            break

        selected[best_index] = True
        covered |= masks[best_index]

        cumulative_gain = int(
            population[covered].sum()
        )

        results.append((
            best_index,
            marginal_gain,
            cumulative_gain,
        ))

    return results


def main() -> None:
    """Optimiert Fahrtszenarien und exportiert Kartendaten."""

    start = perf_counter()

    scenarios = pd.read_csv(
        PROCESSED / "simulation_scenarios.csv",
        dtype={"scenario_id": str},
    ).set_index("scenario_id")

    cells = pd.read_parquet(
        PROCESSED / "simulation_cells.parquet"
    ).reset_index(drop=True)

    with np.load(
        PROCESSED / "simulation_candidates.npz",
        allow_pickle=False,
    ) as candidates:

        scenario_ids = candidates["scenario_ids"]
        masks = candidates["masks"]
        access_times = candidates["access_times"]

    population = cells["population"].to_numpy(
        dtype=np.int64
    )

    baseline_times = (
        cells["access_time_min"]
        .fillna(np.inf)
        .to_numpy(dtype=float)
    )

    baseline_reachable = (
        baseline_times <= ACCESS_THRESHOLD_MIN
    )

    total_population = int(population.sum())

    affected_before = int(
        population[~baseline_reachable].sum()
    )

    assert total_population == 99625
    assert affected_before == 20735
    assert cells["cell_id"].is_unique

    assert masks.shape == (
        len(scenario_ids),
        len(cells),
    )

    assert access_times.shape == masks.shape

    assert len(set(scenario_ids)) == len(scenario_ids)

    assert set(scenario_ids) == set(scenarios.index)

    assert not masks[:, baseline_reachable].any()

    expected_masks = (
        ~baseline_reachable[None, :]
        & (access_times <= ACCESS_THRESHOLD_MIN)
    )

    assert np.array_equal(masks, expected_masks)

    expected_gains = scenarios.loc[
        scenario_ids,
        "newly_reached_population",
    ].to_numpy()

    assert np.array_equal(
        masks @ population,
        expected_gains,
    )

    selected = greedy_maximum_coverage(
        masks,
        population,
        MAX_ADDITIONAL_TRIPS,
    )

    if not selected:
        raise ValueError(
            "Keine wirksame Zusatzfahrt gefunden."
        )

    rows = []
    map_parts = []

    current_times = baseline_times.copy()
    previous_gain = 0

    for step, (
        index,
        marginal_gain,
        cumulative_gain,
    ) in enumerate(selected, start=1):

        scenario_id = str(scenario_ids[index])

        scenario = scenarios.loc[scenario_id]

        current_times = np.minimum(
            current_times,
            access_times[index],
        )

        reachable_after = (
            current_times <= ACCESS_THRESHOLD_MIN
        )

        newly_reached = (
            ~baseline_reachable
            & reachable_after
        )

        affected_after = int(
            population[~reachable_after].sum()
        )

        coverage_before = (
            (total_population - affected_before)
            / total_population * 100
        )

        coverage_after = (
            (total_population - affected_after)
            / total_population * 100
        )

        assert cumulative_gain == int(
            population[newly_reached].sum()
        )

        assert marginal_gain == (
            cumulative_gain - previous_gain
        )

        assert affected_after == (
            affected_before - cumulative_gain
        )

        previous_gain = cumulative_gain

        rows.append({
            "additional_trips": step,
            "scenario_id": scenario_id,
            "route_id": scenario["route_id"],
            "route_name": scenario["route_name"],
            "departure_time": scenario["departure_time"],
            "first_stop_name": scenario["first_stop_name"],
            "last_stop_name": scenario["last_stop_name"],
            "marginal_gain": marginal_gain,
            "cumulative_gain": cumulative_gain,
            "affected_before": affected_before,
            "affected_after": affected_after,
            "coverage_before_pct": coverage_before,
            "coverage_after_pct": coverage_after,
            "coverage_gain_pp": (
                coverage_after - coverage_before
            ),
        })

        # Räumlicher Vorher-Nachher-Vergleich.
        map_data = cells.copy()

        map_data = map_data.rename(
            columns={
                "access_time_min": "access_before_min"
            }
        )

        map_data["access_after_min"] = np.where(
            np.isfinite(current_times),
            current_times,
            np.nan,
        )

        map_data["reachable_before"] = (
            baseline_reachable
        )

        map_data["reachable_after"] = (
            reachable_after
        )

        map_data["newly_reached"] = newly_reached

        map_data["transition_status"] = np.select(
            [
                baseline_reachable,
                newly_reached,
            ],
            [
                "Weiterhin erreichbar",
                "Neu erreichbar",
            ],
            default="Weiterhin betroffen",
        )

        map_data["additional_trips"] = step
        map_data["date"] = "2026-11-27"
        map_data["hour"] = 23
        map_data["threshold_min"] = (
            ACCESS_THRESHOLD_MIN
        )

        map_parts.append(map_data)

    results = pd.DataFrame(rows)

    results.to_csv(
        PROCESSED / "optimization_results.csv",
        index=False,
    )

    pd.concat(
        map_parts,
        ignore_index=True,
    ).to_parquet(
        PROCESSED / "optimization_map.parquet",
        index=False,
    )

    assert results[
        "cumulative_gain"
    ].is_monotonic_increasing

    assert results[
        "affected_after"
    ].is_monotonic_decreasing

    print("\n=== Smart Mobility Optimizer ===")

    columns = [
        "additional_trips",
        "route_name",
        "departure_time",
        "marginal_gain",
        "cumulative_gain",
        "affected_after",
        "coverage_after_pct",
    ]

    print(
        results[columns]
        .round(2)
        .to_string(index=False)
    )

    print("\n=== Zusammenfassung ===")

    for count in [1, 2, 3, 5, 10]:

        row = results.loc[
            results["additional_trips"].eq(count)
        ]

        if row.empty:
            continue

        row = row.iloc[0]

        print(
            f"{count} Zusatzfahrt(en): "
            f"+{row['cumulative_gain']:,} Einwohner | "
            f"{row['coverage_after_pct']:.2f}% "
            "Erreichbarkeit"
        )

    print(
        f"\nLaufzeit: "
        f"{perf_counter() - start:.2f} Sekunden"
    )

    print("\nExport:")
    print("optimization_results.csv")
    print("optimization_map.parquet")


if __name__ == "__main__":
    main()
