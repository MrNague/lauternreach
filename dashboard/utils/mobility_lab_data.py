"""Laden und Prüfen echter Mobility-Lab-Ergebnisse."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SIMULATION_DIR = REPO_ROOT / "data" / "processed"
BASE_DATE, BASE_HOUR, BASE_THRESHOLD_MIN = "2026-11-27", 23, 25

OPTIMIZATION_COLUMNS = (
    "additional_trips", "scenario_id", "route_id", "route_name", "departure_time",
    "first_stop_name", "last_stop_name", "marginal_gain", "cumulative_gain",
    "affected_before", "affected_after", "coverage_before_pct",
    "coverage_after_pct", "coverage_gain_pp",
)
SCENARIO_COLUMNS = (
    "scenario_id", "date", "hour", "threshold_min", "route_name", "departure_time",
    "stop_count", "affected_before", "affected_after", "newly_reached_population",
    "coverage_before_pct", "coverage_after_pct", "coverage_gain_pp",
    "first_stop_name", "last_stop_name",
)
MAP_COLUMNS = (
    "additional_trips", "cell_id", "latitude", "longitude", "population",
    "access_before_min", "access_after_min", "reachable_before", "reachable_after",
    "newly_reached", "transition_status", "date", "hour", "threshold_min",
)


def _check_columns(data: pd.DataFrame, required: tuple[str, ...], source: str) -> None:
    missing = sorted(set(required) - set(data.columns))
    if missing:
        raise ValueError(f"{source}: benötigte Spalten fehlen: {', '.join(missing)}")
    if data.empty:
        raise ValueError(f"{source}: die Datei enthält keine Datensätze.")


def load_optimization_results(data_dir: str | Path = DEFAULT_SIMULATION_DIR) -> pd.DataFrame:
    path = Path(data_dir) / "optimization_results.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    data = pd.read_csv(path, dtype={"scenario_id": "string", "route_id": "string"})
    _check_columns(data, OPTIMIZATION_COLUMNS, path.name)
    numeric = (
        "additional_trips", "marginal_gain", "cumulative_gain", "affected_before",
        "affected_after", "coverage_before_pct", "coverage_after_pct", "coverage_gain_pp",
    )
    for column in numeric:
        data[column] = pd.to_numeric(data[column], errors="raise")
    if data[list(numeric)].isna().any().any():
        raise ValueError("optimization_results.csv enthält fehlende Kennzahlen.")
    if (data["additional_trips"] % 1 != 0).any():
        raise ValueError("additional_trips muss ganzzahlig sein.")
    data["additional_trips"] = data["additional_trips"].astype(int)
    if not data["additional_trips"].between(1, 10).all():
        raise ValueError("additional_trips muss zwischen 1 und 10 liegen.")
    if data["additional_trips"].duplicated().any():
        raise ValueError("Für jede Anzahl zusätzlicher Fahrten darf es nur ein Ergebnis geben.")
    data = data.sort_values("additional_trips").reset_index(drop=True)
    expected_marginal = data["cumulative_gain"].diff()
    expected_marginal.iloc[0] = data["cumulative_gain"].iloc[0]
    if not (expected_marginal.to_numpy() == data["marginal_gain"].to_numpy()).all():
        raise ValueError("marginal_gain und cumulative_gain passen nicht zusammen.")
    if not (data["affected_after"] == data["affected_before"] - data["cumulative_gain"]).all():
        raise ValueError("affected_after passt nicht zum kumulativen Bevölkerungsgewinn.")
    if not (
        (data["coverage_before_pct"] + data["coverage_gain_pp"] - data["coverage_after_pct"])
        .abs() < 0.02
    ).all():
        raise ValueError("coverage_gain_pp passt nicht zu Vorher- und Nachher-Erreichbarkeit.")
    for column in ("affected_before", "coverage_before_pct"):
        if data[column].nunique(dropna=False) != 1:
            raise ValueError(f"{column} muss über alle Optimierungsschritte gleich bleiben.")
    if (data["affected_after"] < 0).any():
        raise ValueError("affected_after darf nicht negativ sein.")
    if not data["coverage_after_pct"].between(0, 100).all():
        raise ValueError("coverage_after_pct muss zwischen 0 und 100 liegen.")
    if (data[["marginal_gain", "cumulative_gain"]] < 0).any().any():
        raise ValueError("Bevölkerungsgewinne dürfen nicht negativ sein.")
    return data


def load_simulation_scenarios(data_dir: str | Path = DEFAULT_SIMULATION_DIR) -> pd.DataFrame | None:
    path = Path(data_dir) / "simulation_scenarios.csv"
    if not path.exists():
        return None
    data = pd.read_csv(path, dtype={"scenario_id": "string", "route_id": "string"})
    _check_columns(data, SCENARIO_COLUMNS, path.name)
    data["date"] = data["date"].astype(str)
    for column in ("hour", "threshold_min"):
        data[column] = pd.to_numeric(data[column], errors="raise").astype(int)
    data = data.loc[
        (data["date"] == BASE_DATE)
        & (data["hour"] == BASE_HOUR)
        & (data["threshold_min"] == BASE_THRESHOLD_MIN)
    ].copy()
    if data.empty:
        raise ValueError("Keine Einzelfahrten-Ergebnisse für Freitag 23 Uhr und 25 Minuten gefunden.")
    return data.reset_index(drop=True)


def load_optimization_map(data_dir: str | Path = DEFAULT_SIMULATION_DIR) -> pd.DataFrame | None:
    path = Path(data_dir) / "optimization_map.parquet"
    if not path.exists():
        return None
    data = pd.read_parquet(path, engine="pyarrow")
    _check_columns(data, MAP_COLUMNS, path.name)
    for column in ("additional_trips", "hour", "threshold_min", "population"):
        data[column] = pd.to_numeric(data[column], errors="raise")
    if (data["additional_trips"] % 1 != 0).any():
        raise ValueError("additional_trips muss ganzzahlig sein.")
    data["additional_trips"] = data["additional_trips"].astype(int)
    for column in ("reachable_before", "reachable_after", "newly_reached"):
        if not pd.api.types.is_bool_dtype(data[column]):
            values = data[column].astype("string").str.strip().str.lower()
            if not values.isin(["true", "false"]).all():
                raise ValueError(f"{column} muss boolesch sein.")
            data[column] = values.eq("true")
        if data[column].isna().any():
            raise ValueError(f"{column} darf nicht fehlen.")
    for column in ("access_before_min", "access_after_min"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data["population"] = pd.to_numeric(data["population"], errors="raise")
    if data["population"].isna().any() or (data["population"] < 0).any():
        raise ValueError("population muss eine nicht-negative Zahl sein.")
    if (data["additional_trips"] < 1).any() or (data["additional_trips"] > 10).any():
        raise ValueError("Die Karte muss Zusatzfahrten von 1 bis 10 abbilden.")
    data["date"] = data["date"].astype(str)
    data = data.loc[
        (data["date"] == BASE_DATE)
        & (data["hour"] == BASE_HOUR)
        & (data["threshold_min"] == BASE_THRESHOLD_MIN)
    ].copy()
    if data.empty:
        raise ValueError("Keine räumlichen Ergebnisse für Freitag 23 Uhr und 25 Minuten gefunden.")
    if data.duplicated(["additional_trips", "cell_id"]).any():
        raise ValueError("Ein Wohngebiet kommt je Fahrtenzahl mehrfach vor.")
    for column in ("latitude", "longitude"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
        if data[column].isna().any():
            raise ValueError(f"{column} enthält ungültige Koordinaten.")
    if not data["latitude"].between(-90, 90).all() or not data["longitude"].between(-180, 180).all():
        raise ValueError("Koordinaten liegen außerhalb WGS84.")
    return data.sort_values(["additional_trips", "cell_id"]).reset_index(drop=True)


def build_optimization_curve(results: pd.DataFrame) -> pd.DataFrame:
    """Ergänzt die echte Optimierungskurve um den Zustand ohne Zusatzfahrt."""
    if results.empty:
        raise ValueError("Es liegen keine Optimierungsergebnisse vor.")
    first = results.iloc[0]
    baseline = {
        "additional_trips": 0, "scenario_id": "Ausgangslage",
        "route_name": "Keine Zusatzfahrt", "departure_time": "—",
        "first_stop_name": "—", "last_stop_name": "—", "marginal_gain": 0,
        "cumulative_gain": 0, "affected_before": int(first["affected_before"]),
        "affected_after": int(first["affected_before"]),
        "coverage_before_pct": float(first["coverage_before_pct"]),
        "coverage_after_pct": float(first["coverage_before_pct"]), "coverage_gain_pp": 0.0,
    }
    return pd.concat([pd.DataFrame([baseline]), results], ignore_index=True).sort_values(
        "additional_trips"
    ).reset_index(drop=True)
