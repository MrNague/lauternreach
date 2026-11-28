"""Laden und Prüfen des synthetischen Datensatzes anhand des vorläufigen Data Contracts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_mobility_testdaten.csv"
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


def validate_data(data: pd.DataFrame) -> None:
    """Prüft die Struktur und verhindert die Verwechslung von fehlenden Werten mit null."""
    missing_columns = [column for column in CONTRACT_COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError(f"Fehlende Spalten im vorläufigen Data Contract: {missing_columns}")

    if data.empty:
        raise ValueError("Der Datensatz enthält keine Zeilen.")
    if data[["cell_id", "latitude", "longitude", "population", "date", "hour"]].isna().any().any():
        raise ValueError("Zell-ID, Koordinaten, Einwohner, Datum und Stunde dürfen nicht leer sein.")
    if (data["population"] <= 0).any():
        raise ValueError("Die synthetischen Einwohnerzahlen müssen größer als null sein.")
    if not data["hour"].between(0, 23).all():
        raise ValueError("Die Uhrzeit muss zwischen 0 und 23 Uhr liegen.")
    if data.duplicated(["cell_id", "date", "hour"]).any():
        raise ValueError("Eine Bevölkerungszelle darf pro Datum und Stunde nicht mehrfach vorkommen.")
    if data["service_available"].isna().any():
        raise ValueError("Die Verfügbarkeit muss explizit wahr oder falsch sein.")

    unavailable = ~data["service_available"].astype(bool)
    if data.loc[unavailable, ["waiting_time_min", "access_time_min"]].notna().any().any():
        raise ValueError(
            "Ohne verfügbares Angebot müssen Warte- und Zugangszeit leer bleiben, nicht null sein."
        )

    valid_access = data["service_available"].astype(bool) & data["access_time_min"].notna()
    expected = data.loc[valid_access, "walking_time_min"] + data.loc[valid_access, "waiting_time_min"]
    observed = data.loc[valid_access, "access_time_min"]
    if not (expected - observed).abs().le(0.01).all():
        raise ValueError("Die Zugangszeit entspricht nicht Gehzeit plus Wartezeit.")


def load_data(path: str | Path | None = None) -> pd.DataFrame:
    """Lädt den ausdrücklich synthetischen CSV-Datensatz und validiert seine Spalten."""
    file_path = Path(path) if path is not None else DATA_PATH
    if not file_path.exists():
        raise FileNotFoundError(f"Synthetische Testdaten nicht gefunden: {file_path}")

    data = pd.read_csv(file_path, dtype={"cell_id": "string", "date": "string"})
    for column in (
        "latitude",
        "longitude",
        "walking_time_min",
        "waiting_time_min",
        "access_time_min",
        "after_dark_gap_min",
    ):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data["population"] = pd.to_numeric(data["population"], errors="raise").astype("int64")
    data["hour"] = pd.to_numeric(data["hour"], errors="raise").astype("int64")
    if data["service_available"].dtype != bool:
        values = data["service_available"].astype(str).str.strip().str.lower()
        if not values.isin(["true", "false"]).all():
            raise ValueError("service_available darf nur true oder false enthalten.")
        data["service_available"] = values.eq("true")

    validate_data(data)
    return data.loc[:, CONTRACT_COLUMNS].sort_values(["date", "hour", "cell_id"]).reset_index(drop=True)
