
"""Vergleich des Luftlinienmodells mit dem Fußwegenetzmodell."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

BASELINE = ROOT / "data" / "baseline"
PROCESSED = ROOT / "data" / "processed"


def main() -> None:
    """Vergleicht beide Modelle anhand identischer Zeitpunkte."""

    baseline = pd.read_csv(
        BASELINE / "hourly_metrics.csv"
    )

    network = pd.read_csv(
        PROCESSED / "hourly_metrics.csv"
    )

    comparison = baseline.merge(
        network,
        on=["date", "hour"],
        suffixes=("_baseline", "_network"),
        validate="one_to_one",
    )

    comparison["additional_affected_population"] = (
        comparison["affected_population_network"]
        - comparison["affected_population_baseline"]
    )

    comparison["coverage_difference_pp"] = (
        comparison["coverage_pct_network"]
        - comparison["coverage_pct_baseline"]
    )

    comparison["access_time_difference_min"] = (
        comparison["weighted_mean_access_min_network"]
        - comparison["weighted_mean_access_min_baseline"]
    )

    columns = [
        "date",
        "hour",
        "affected_population_baseline",
        "affected_population_network",
        "additional_affected_population",
        "coverage_difference_pp",
    ]

    selected = comparison.loc[
        comparison["hour"].isin([8, 12, 20, 22, 23]),
        columns,
    ]

    print("\n=== Methodenvergleich ===")
    print(selected.round(2).to_string(index=False))

    # Einwohner ohne räumlichen Haltestellenzugang.
    population = pd.read_parquet(
        PROCESSED / "population_kl.parquet"
    )

    distances = pd.read_parquet(
        PROCESSED / "network_distances.parquet"
    )

    uncovered = population.loc[
        ~population["cell_id"].isin(distances["cell_id"])
    ]

    print("\n=== Räumliche Versorgungslücken ===")
    print(f"Gitterzellen: {len(uncovered):,}")
    print(f"Einwohner: {uncovered['population'].sum():,}")

    comparison.to_csv(
        PROCESSED / "model_comparison.csv",
        index=False,
    )

    print("\nExport: model_comparison.csv")


if __name__ == "__main__":
    main()
