"""Optionale, echte Ergebnisdateien für Methoden- und Zeitsensitivität."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ANALYSIS_DIR = REPO_ROOT / "data" / "processed"

MODEL_COLUMNS = (
    "date", "hour", "total_population_baseline", "affected_population_baseline",
    "coverage_pct_baseline", "total_population_network",
    "affected_population_network", "coverage_pct_network",
)
TEMPORAL_SUMMARY_COLUMNS = (
    "date", "hour", "mean_affected", "min_affected", "max_affected",
    "mean_coverage_pct",
)
TEMPORAL_POINT_COLUMNS = (
    "date", "hour", "minute", "time", "total_population",
    "affected_population", "coverage_pct",
)
COMPARISON_TIMES = (
    ("2026-11-27", 12, "Freitag · 12 Uhr"),
    ("2026-11-27", 23, "Freitag · 23 Uhr"),
    ("2026-11-29", 8, "Sonntag · 08 Uhr"),
)


def _read_optional_csv(
    data_dir: str | Path, filename: str, required: tuple[str, ...]
) -> pd.DataFrame | None:
    path = Path(data_dir) / filename
    if not path.exists():
        return None
    data = pd.read_csv(path)
    missing = sorted(set(required) - set(data.columns))
    if missing:
        raise ValueError(f"{filename}: benötigte Spalten fehlen: {', '.join(missing)}")
    if data.empty:
        raise ValueError(f"{filename}: die Datei enthält keine Datensätze.")
    return data


def load_method_comparison(
    data_dir: str | Path = DEFAULT_ANALYSIS_DIR,
) -> pd.DataFrame | None:
    """Lädt den gelieferten Vergleich Luftlinie gegen Fußwegenetz."""
    raw = _read_optional_csv(data_dir, "model_comparison.csv", MODEL_COLUMNS)
    if raw is None:
        return None
    raw["date"] = raw["date"].astype(str)
    raw["hour"] = pd.to_numeric(raw["hour"], errors="raise").astype(int)
    numeric = (
        "total_population_baseline", "affected_population_baseline",
        "coverage_pct_baseline", "total_population_network",
        "affected_population_network", "coverage_pct_network",
    )
    for column in numeric:
        raw[column] = pd.to_numeric(raw[column], errors="raise")
    if raw[list(numeric)].isna().any().any():
        raise ValueError("model_comparison.csv enthält fehlende Kennzahlen.")

    rows: list[dict[str, object]] = []
    for day, hour, label in COMPARISON_TIMES:
        matches = raw.loc[(raw["date"] == day) & (raw["hour"] == hour)]
        if matches.empty:
            continue
        if len(matches) != 1:
            raise ValueError(f"model_comparison.csv enthält mehrere Zeilen für {label}.")
        item = matches.iloc[0]
        if item["total_population_baseline"] != item["total_population_network"]:
            raise ValueError(f"Die Bevölkerungsbasis für {label} unterscheidet sich.")
        rows.extend([
            {
                "Zeitpunkt": label,
                "Methode": "Luftlinie",
                "Betroffene Einwohner": int(item["affected_population_baseline"]),
                "Erreichbarkeit (%)": float(item["coverage_pct_baseline"]),
            },
            {
                "Zeitpunkt": label,
                "Methode": "Fußwegenetz (Dijkstra)",
                "Betroffene Einwohner": int(item["affected_population_network"]),
                "Erreichbarkeit (%)": float(item["coverage_pct_network"]),
            },
        ])
    if not rows:
        raise ValueError("model_comparison.csv enthält keine benötigten Vergleichszeiten.")
    return pd.DataFrame(rows)


def load_temporal_sensitivity_summary(
    data_dir: str | Path = DEFAULT_ANALYSIS_DIR,
) -> pd.DataFrame | None:
    """Lädt Mittelwert und Min-/Max-Spannweite aus vier Viertelstundenpunkten."""
    data = _read_optional_csv(
        data_dir, "temporal_sensitivity_summary.csv", TEMPORAL_SUMMARY_COLUMNS
    )
    if data is None:
        return None
    data["date"] = data["date"].astype(str)
    data["hour"] = pd.to_numeric(data["hour"], errors="raise").astype(int)
    numeric = ("mean_affected", "min_affected", "max_affected", "mean_coverage_pct")
    for column in numeric:
        data[column] = pd.to_numeric(data[column], errors="raise")
    if data[list(numeric)].isna().any().any():
        raise ValueError("temporal_sensitivity_summary.csv enthält fehlende Kennzahlen.")
    data = data.loc[
        (data["date"] == "2026-11-27") & data["hour"].isin([12, 23])
    ].copy()
    if data.empty:
        raise ValueError("Keine passenden Freitag-Zeitfenster in der Sensitivitätsdatei.")
    if (data["min_affected"] > data["mean_affected"]).any() or (
        data["mean_affected"] > data["max_affected"]
    ).any():
        raise ValueError("Die zeitliche Sensitivität enthält eine ungültige Min-/Max-Spannweite.")
    if not data["mean_coverage_pct"].between(0, 100).all():
        raise ValueError("mean_coverage_pct muss zwischen 0 und 100 liegen.")
    data["Zeitfenster"] = data["hour"].map({
        12: "Freitag · 12:00–12:45 Uhr",
        23: "Freitag · 23:00–23:45 Uhr",
    })
    data["Obere Spannweite"] = data["max_affected"] - data["mean_affected"]
    data["Untere Spannweite"] = data["mean_affected"] - data["min_affected"]
    return data.sort_values("hour").reset_index(drop=True)


def load_temporal_sensitivity_point(
    data_dir: str | Path = DEFAULT_ANALYSIS_DIR,
    day: str = "2026-11-27",
    hour: int = 23,
    minute: int = 30,
) -> dict[str, object] | None:
    """Lädt einen Viertelstundenwert getrennt vom Stundenmittel."""
    data = _read_optional_csv(data_dir, "temporal_sensitivity.csv", TEMPORAL_POINT_COLUMNS)
    if data is None:
        return None
    data["date"] = data["date"].astype(str)
    for column in ("hour", "minute"):
        data[column] = pd.to_numeric(data[column], errors="raise").astype(int)
    selected = data.loc[
        (data["date"] == day) & (data["hour"] == hour) & (data["minute"] == minute)
    ]
    if selected.empty:
        return None
    if len(selected) != 1:
        raise ValueError("Der angeforderte Viertelstundenwert ist mehrfach vorhanden.")
    row = selected.iloc[0]
    return {
        "time": str(row["time"]),
        "affected_population": int(row["affected_population"]),
        "coverage_pct": float(row["coverage_pct"]),
    }
