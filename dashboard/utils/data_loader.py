"""Laden und Prüfen des synthetischen Datensatzes anhand des vorläufigen Data Contracts."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_mobility_testdaten.csv"
DATA_ENV_VAR = "LAUTERNREACH_DATA_PATH"
CONTRACT_COLUMNS = (
    "cell_id",
    "latitude",
    "longitude",
    "population",
    "date",
    "hour",
    "walking_time_min",
    "waiting_time_min",
    "access_time_min",
    "after_dark_gap_min",
    "service_available",
)
NUMERIC_COLUMNS = (
    "latitude",
    "longitude",
    "walking_time_min",
    "waiting_time_min",
    "access_time_min",
    "after_dark_gap_min",
)
TIME_COLUMNS = ("walking_time_min", "waiting_time_min", "access_time_min")


def validate_data(data: pd.DataFrame) -> None:
    """Prüft Struktur, Datentypen und fachlich zulässige Werte."""
    missing_columns = [column for column in CONTRACT_COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError(f"Fehlende Spalten im vorläufigen Data Contract: {missing_columns}")
    if data.empty:
        raise ValueError("Der Datensatz enthält keine Zeilen.")

    required = ["cell_id", "latitude", "longitude", "population", "date", "hour"]
    if data[required].isna().any().any():
        raise ValueError("Zell-ID, Koordinaten, Einwohner, Datum und Stunde dürfen nicht leer sein.")
    if data["cell_id"].astype("string").str.strip().eq("").any():
        raise ValueError("Zell-IDs dürfen nicht leer sein.")
    if data["date"].astype("string").str.strip().eq("").any():
        raise ValueError("Datumsangaben dürfen nicht leer sein.")
    parsed_dates = pd.to_datetime(data["date"], format="%Y-%m-%d", errors="coerce")
    if parsed_dates.isna().any():
        raise ValueError("date muss ein gültiges Datum im Format JJJJ-MM-TT enthalten.")

    if not pd.api.types.is_bool_dtype(data["service_available"]):
        raise ValueError("service_available muss als boolescher Wert vorliegen.")

    population = pd.to_numeric(data["population"], errors="raise")
    if (population <= 0).any() or (population % 1 != 0).any():
        raise ValueError("Einwohnerzahlen müssen positive ganze Zahlen sein.")

    hour = pd.to_numeric(data["hour"], errors="raise")
    if (hour % 1 != 0).any() or not hour.between(0, 23).all():
        raise ValueError("Die Uhrzeit muss eine ganze Zahl zwischen 0 und 23 sein.")

    coordinates = data[["latitude", "longitude"]].to_numpy(dtype=float)
    if not np.isfinite(coordinates).all():
        raise ValueError("Geografische Koordinaten müssen endliche Zahlen sein.")
    if not data["latitude"].between(-90, 90).all():
        raise ValueError("Der Breitengrad muss zwischen -90 und 90 liegen (WGS84).")
    if not data["longitude"].between(-180, 180).all():
        raise ValueError("Der Längengrad muss zwischen -180 und 180 liegen (WGS84).")

    for column in NUMERIC_COLUMNS:
        values = data[column].dropna().to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError(f"{column} darf keine unendlichen Werte enthalten.")
    for column in TIME_COLUMNS:
        if (data[column].dropna() < 0).any():
            raise ValueError(f"{column} darf keine negativen Minutenwerte enthalten.")

    if data.duplicated(["cell_id", "date", "hour"]).any():
        raise ValueError("Eine Bevölkerungszelle darf pro Datum und Stunde nicht mehrfach vorkommen.")

    unavailable = ~data["service_available"]
    if data.loc[unavailable, ["waiting_time_min", "access_time_min"]].notna().any().any():
        raise ValueError(
            "Ohne verfügbares Angebot müssen Warte- und Zugangszeit leer bleiben, nicht null sein."
        )

    valid_access = data["service_available"] & data["access_time_min"].notna()
    if data.loc[valid_access, ["walking_time_min", "waiting_time_min"]].isna().any().any():
        raise ValueError(
            "Bei bekannter Zugangszeit müssen Geh- und Wartezeit ebenfalls vorhanden sein."
        )
    expected = (
        data.loc[valid_access, "walking_time_min"]
        + data.loc[valid_access, "waiting_time_min"]
    )
    observed = data.loc[valid_access, "access_time_min"]
    if not np.isclose(expected.to_numpy(), observed.to_numpy(), atol=0.01).all():
        raise ValueError("Die Zugangszeit entspricht nicht Gehzeit plus Wartezeit.")


def load_data(path: str | Path | None = None) -> pd.DataFrame:
    """Lädt eine CSV-Datei; ohne Pfadvariable werden synthetische Testdaten verwendet."""
    configured_path = path or os.getenv(DATA_ENV_VAR)
    file_path = Path(configured_path) if configured_path else DEFAULT_DATA_PATH
    if not file_path.exists():
        raise FileNotFoundError(f"Daten-Datei nicht gefunden: {file_path}")

    data = pd.read_csv(file_path, dtype={"cell_id": "string", "date": "string"})
    for column in NUMERIC_COLUMNS:
        # Leere CSV-Felder bleiben gültige fehlende Werte; andere ungültige Zeichen
        # werden ausdrücklich abgewiesen, statt still zu NaN zu werden.
        values = data[column].replace(r"^\s*$", pd.NA, regex=True)
        data[column] = pd.to_numeric(values, errors="raise")

    for column in ("population", "hour"):
        values = pd.to_numeric(data[column], errors="raise")
        if values.isna().any() or (values % 1 != 0).any():
            raise ValueError(f"{column} muss aus ganzen Zahlen bestehen.")
        data[column] = values.astype("int64")

    availability = data["service_available"].astype("string").str.strip().str.lower()
    if availability.isna().any() or not availability.isin(["true", "false"]).all():
        raise ValueError("service_available darf nur true oder false enthalten.")
    data["service_available"] = availability.eq("true")

    validate_data(data)
    return (
        data.loc[:, CONTRACT_COLUMNS]
        .sort_values(["date", "hour", "cell_id"])
        .reset_index(drop=True)
    )
