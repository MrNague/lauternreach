
"""Qualitätssicherung der LauternReach-Analyseergebnisse."""

from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def main() -> None:
    """Prüft die Vollständigkeit und Konsistenz der Ergebnisse."""

    data = pd.read_parquet(
        PROCESSED / "accessibility_kl.parquet"
    )

    metrics = pd.read_csv(
        PROCESSED / "hourly_metrics.csv"
    )

    comparison = pd.read_parquet(
        PROCESSED / "after_dark_kl.parquet"
    )

    checks = {}

    checks["Vollständige Analysezeitpunkte"] = (
        data.groupby(["date", "hour"]).ngroups == 72
    )

    checks["Vollständige Bevölkerungszellen"] = (
        data.groupby(["date", "hour"])["cell_id"]
        .nunique().eq(2179).all()
    )

    checks["Keine doppelten Datensätze"] = (
        not data.duplicated(
            ["cell_id", "date", "hour"]
        ).any()
    )

    checks["Konstante Gesamtbevölkerung"] = (
        data.groupby(["date", "hour"])["population"]
        .sum().eq(99625).all()
    )

    available = data.loc[data["service_available"]]

    checks["Korrekte Zugangszeiten"] = np.allclose(
        available["walking_time_min"]
        + available["waiting_time_min"],
        available["access_time_min"],
    )

    checks["Keine negativen Wartezeiten"] = (
        available["waiting_time_min"].ge(0).all()
    )

    checks["Gültiger Analysehorizont"] = (
        available["access_time_min"].between(0, 60).all()
    )

    checks["Fehlende Angebote korrekt markiert"] = (
        data.loc[
            ~data["service_available"],
            "access_time_min",
        ].isna().all()
    )

    checks["Konsistente Einwohnerzahlen"] = (
        (
            metrics["reachable_population"]
            + metrics["affected_population"]
        ).eq(metrics["total_population"]).all()
    )

    checks["Gültige Prozentwerte"] = (
        metrics["coverage_pct"].between(0, 100).all()
    )

    categories = [
        "newly_affected",
        "already_affected",
        "improved",
        "remains_accessible",
    ]

    checks["Eindeutige After-Dark-Kategorien"] = (
        comparison[categories].sum(axis=1).eq(1).all()
    )

    print("\n=== LauternReach – Qualitätsprüfung ===\n")

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}")

    passed = sum(bool(value) for value in checks.values())

    print(f"\nErgebnis: {passed}/{len(checks)} Prüfungen bestanden.")

    if not all(checks.values()):
        raise SystemExit(1)

    print("Alle Konsistenzprüfungen erfolgreich.")


if __name__ == "__main__":
    main()
