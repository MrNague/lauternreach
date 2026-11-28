
"""Bevölkerungsgewichtete Kennzahlen und After-Dark-Analyse."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

ACCESS_THRESHOLD_MIN = 25
REFERENCE_HOUR = 12


def calculate_metrics(data: pd.DataFrame) -> pd.DataFrame:
    """Berechnet die zentralen Kennzahlen je Analysezeitpunkt."""

    rows = []

    for (day, hour), group in data.groupby(["date", "hour"]):

        population = group["population"].sum()

        available = (
            group["service_available"]
            & group["access_time_min"].notna()
        )

        reachable = (
            available
            & group["access_time_min"].le(ACCESS_THRESHOLD_MIN)
        )

        reachable_population = group.loc[
            reachable, "population"
        ].sum()

        unavailable_population = group.loc[
            ~available, "population"
        ].sum()

        available_data = group.loc[available]

        mean_access = (
            np.average(
                available_data["access_time_min"],
                weights=available_data["population"],
            )
            if available_data["population"].sum() > 0
            else np.nan
        )

        rows.append({
            "date": day,
            "hour": hour,
            "total_population": population,
            "reachable_population": reachable_population,
            "affected_population": population - reachable_population,
            "unavailable_population": unavailable_population,
            "coverage_pct": reachable_population / population * 100,
            "weighted_mean_access_min": mean_access,
        })

    return pd.DataFrame(rows)


def calculate_after_dark(data: pd.DataFrame) -> pd.DataFrame:
    """Vergleicht die Erreichbarkeit mit der Tagesreferenz."""

    reference = data.loc[
        data["hour"] == REFERENCE_HOUR,
        [
            "cell_id",
            "date",
            "service_available",
            "access_time_min",
        ],
    ].rename(columns={
        "service_available": "reference_available",
        "access_time_min": "reference_time",
    })

    comparison = data.merge(
        reference,
        on=["cell_id", "date"],
        how="left",
        validate="many_to_one",
    )

    before = (
        comparison["reference_available"]
        & comparison["reference_time"].le(ACCESS_THRESHOLD_MIN)
    )

    now = (
        comparison["service_available"]
        & comparison["access_time_min"].le(ACCESS_THRESHOLD_MIN)
    )

    comparison["newly_affected"] = before & ~now
    comparison["already_affected"] = ~before & ~now
    comparison["improved"] = ~before & now
    comparison["remains_accessible"] = before & now

    comparison["lost_service"] = (
        comparison["reference_available"]
        & ~comparison["service_available"]
    )

    return comparison


def main() -> None:
    """Erzeugt Kennzahlen und räumliche Vergleichsdaten."""

    data = pd.read_parquet(
        PROCESSED / "accessibility_kl.parquet"
    )

    assert not data.duplicated(
        ["cell_id", "date", "hour"]
    ).any()

    metrics = calculate_metrics(data)
    comparison = calculate_after_dark(data)

    metrics.to_csv(
        PROCESSED / "hourly_metrics.csv",
        index=False,
    )

    comparison.to_parquet(
        PROCESSED / "after_dark_kl.parquet",
        index=False,
    )

    print("\n=== After-Dark-Analyse ===")

    for (day, hour), group in comparison.groupby(
        ["date", "hour"]
    ):

        if hour not in [8, 12, 20, 22, 23]:
            continue

        newly_affected = group.loc[
            group["newly_affected"], "population"
        ].sum()

        already_affected = group.loc[
            group["already_affected"], "population"
        ].sum()

        improved = group.loc[
            group["improved"], "population"
        ].sum()

        lost = group.loc[
            group["lost_service"], "population"
        ].sum()

        print(f"\n{day} | {hour:02d}:00 Uhr")
        print(f"Neu betroffen: {newly_affected:,}")
        print(f"Weiterhin betroffen: {already_affected:,}")
        print(f"Verbesserung: {improved:,}")
        print(f"Kein erreichbares Angebot mehr: {lost:,}")

    print("\n=== Stundenbezogene Kennzahlen ===")
    print(metrics.round(2).to_string(index=False))

    print("\nExport:")
    print("hourly_metrics.csv")
    print("after_dark_kl.parquet")


if __name__ == "__main__":
    main()
