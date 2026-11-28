
"""Sensitivitätsanalyse der zeitabhängigen Buserreichbarkeit."""

from pathlib import Path
from time import perf_counter

import geopandas as gpd
import numpy as np
import pandas as pd

from accessibility import (
    build_candidates,
    build_departure_index,
    calculate_access,
)


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

THRESHOLDS = [15, 20, 25, 30, 40, 60]

SELECTED_HOURS = [8, 12, 20, 22, 23]

ANALYSIS_DATES = [
    "2026-11-27",
    "2026-11-28",
    "2026-11-29",
]


def threshold_analysis(
    data: pd.DataFrame,
) -> pd.DataFrame:
    """Untersucht verschiedene Zugangszeitschwellen."""

    rows = []

    for (day, hour), group in data.groupby(
        ["date", "hour"]
    ):
        total_population = group["population"].sum()

        for threshold in THRESHOLDS:

            reachable = (
                group["service_available"]
                & group["access_time_min"].le(threshold)
            )

            reachable_population = group.loc[
                reachable, "population"
            ].sum()

            rows.append({
                "date": day,
                "hour": hour,
                "threshold_min": threshold,
                "total_population": total_population,
                "reachable_population": reachable_population,
                "affected_population": (
                    total_population - reachable_population
                ),
                "coverage_pct": (
                    reachable_population
                    / total_population
                    * 100
                ),
            })

    return pd.DataFrame(rows)


def temporal_analysis() -> pd.DataFrame:
    """Untersucht die Erreichbarkeit in 15-Minuten-Schritten."""

    population = gpd.read_parquet(
        PROCESSED / "population_kl.parquet"
    ).reset_index(drop=True)

    stops = gpd.read_parquet(
        PROCESSED / "stops_kl.parquet"
    ).reset_index(drop=True)

    schedule = pd.read_parquet(
        PROCESSED / "departures_kl.parquet"
    )

    candidates = build_candidates(
        population,
        stops,
    )

    departure_index = build_departure_index(
        schedule,
        stops["stop_id"].tolist(),
    )

    weights = population["population"].to_numpy()
    total_population = weights.sum()

    rows = []

    for day in ANALYSIS_DATES:

        print(f"\nZeitliche Analyse: {day}")

        for hour in SELECTED_HOURS:

            for minute in [0, 15, 30, 45]:

                timestamp = (
                    pd.Timestamp(day)
                    + pd.Timedelta(
                        hours=hour,
                        minutes=minute,
                    )
                )

                start_seconds = int(
                    timestamp.value // 10**9
                )

                access_times = np.array([
                    calculate_access(
                        start_seconds,
                        candidate,
                        departure_index,
                    )[2]
                    for candidate in candidates
                ])

                reachable = (
                    np.isfinite(access_times)
                    & (access_times <= 25)
                )

                reachable_population = weights[
                    reachable
                ].sum()

                rows.append({
                    "date": day,
                    "hour": hour,
                    "minute": minute,
                    "time": f"{hour:02d}:{minute:02d}",
                    "total_population": total_population,
                    "reachable_population": reachable_population,
                    "affected_population": (
                        total_population - reachable_population
                    ),
                    "coverage_pct": (
                        reachable_population
                        / total_population
                        * 100
                    ),
                })

            print(f"{hour:02d}:00–{hour:02d}:45 abgeschlossen")

    return pd.DataFrame(rows)


def main() -> None:
    """Führt beide Sensitivitätsanalysen durch."""

    start = perf_counter()

    data = pd.read_parquet(
        PROCESSED / "accessibility_kl.parquet"
    )

    assert data["distance_method"].eq(
        "Fußwegenetz (Dijkstra)"
    ).all()

    thresholds = threshold_analysis(data)
    temporal = temporal_analysis()

    # Mit größerer Zeitschwelle darf die
    # Erreichbarkeit nicht abnehmen.
    for _, group in thresholds.groupby(["date", "hour"]):

        ordered = group.sort_values("threshold_min")

        assert ordered[
            "reachable_population"
        ].is_monotonic_increasing

    thresholds.to_csv(
        PROCESSED / "threshold_sensitivity.csv",
        index=False,
    )

    temporal.to_csv(
        PROCESSED / "temporal_sensitivity.csv",
        index=False,
    )

    summary = (
        temporal.groupby(["date", "hour"])
        .agg(
            mean_affected=("affected_population", "mean"),
            min_affected=("affected_population", "min"),
            max_affected=("affected_population", "max"),
            mean_coverage_pct=("coverage_pct", "mean"),
        )
        .reset_index()
    )

    summary.to_csv(
        PROCESSED / "temporal_sensitivity_summary.csv",
        index=False,
    )

    print("\n=== Schwellenwertanalyse ===")

    selected = thresholds.loc[
        thresholds["hour"].isin([12, 23])
    ]

    pivot = selected.pivot(
        index=["date", "hour"],
        columns="threshold_min",
        values="affected_population",
    )

    print(pivot.to_string())

    print("\n=== Zeitliche Robustheit ===")
    print(summary.round(2).to_string(index=False))

    print("\n=== Freitag: 12 Uhr und 23 Uhr ===")

    friday = temporal.loc[
        (temporal["date"] == "2026-11-27")
        & temporal["hour"].isin([12, 23])
    ]

    print(friday.round(2).to_string(index=False))

    print("\n=== Export ===")
    print("threshold_sensitivity.csv")
    print("temporal_sensitivity.csv")
    print("temporal_sensitivity_summary.csv")

    print(
        f"\nLaufzeit: "
        f"{perf_counter() - start:.2f} Sekunden"
    )

    print("Sensitivitätsanalyse abgeschlossen.")


if __name__ == "__main__":
    main()
