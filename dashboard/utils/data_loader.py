"""Laden und Prüfen der finalen LauternReach-Analyseergebnisse."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SYNTHETIC_DATA_PATH = (
    REPO_ROOT / "dashboard" / "data" / "synthetic_mobility_testdaten.csv"
)
DEFAULT_PROCESSED_DATA_PATH = (
    REPO_ROOT / "data" / "processed" / "after_dark_kl.parquet"
)
LEGACY_PROCESSED_DATA_PATH = (
    REPO_ROOT / "data" / "processed" / "accessibility_kl.parquet"
)
DATA_ENV_VAR = "LAUTERNREACH_DATA_PATH"

AFTER_DARK_FLAG_COLUMNS = (
    "newly_affected",
    "already_affected",
    "improved",
    "remains_accessible",
)
AFTER_DARK_OPTIONAL_COLUMNS = (
    "reference_available",
    "reference_time",
    *AFTER_DARK_FLAG_COLUMNS,
    "lost_service",
)
AFTER_DARK_BOOL_COLUMNS = (
    "reference_available",
    *AFTER_DARK_FLAG_COLUMNS,
    "lost_service",
)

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
    "service_available",
    "nearest_stop_id",
    "nearest_stop_name",
    "distance_method",
    "reference_access_min",
    "after_dark_gap_min",
)
SYNTHETIC_SOURCE_COLUMNS = (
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
    "reference_access_min",
    "after_dark_gap_min",
)
OPTIONAL_NUMERIC_COLUMNS = ("reference_time",)
TIME_COLUMNS = (
    "walking_time_min",
    "waiting_time_min",
    "access_time_min",
    "reference_access_min",
    "reference_time",
)

EXPECTED_RELEASE_DATES = {"2026-11-27", "2026-11-28", "2026-11-29"}
EXPECTED_RELEASE_HOURS = set(range(24))
EXPECTED_RELEASE_CELL_COUNT = 2_179
EXPECTED_RELEASE_POPULATION = 99_625
EXPECTED_RELEASE_ROW_COUNT = EXPECTED_RELEASE_CELL_COUNT * 3 * 24


def resolve_data_path(path: str | Path | None = None) -> Path:
    """Nimmt den expliziten Pfad, sonst die echte Parquet-Datei, sonst Demo-Daten."""
    configured_path = path or os.getenv(DATA_ENV_VAR, "").strip()
    if configured_path:
        return Path(configured_path).expanduser()
    if DEFAULT_PROCESSED_DATA_PATH.exists():
        return DEFAULT_PROCESSED_DATA_PATH
    if LEGACY_PROCESSED_DATA_PATH.exists():
        return LEGACY_PROCESSED_DATA_PATH
    return DEFAULT_SYNTHETIC_DATA_PATH


def _is_synthetic_source(file_path: Path, data: pd.DataFrame) -> bool:
    """Erkennt die gebündelte UI-Demo auch dann, wenn sie für Tests kopiert wurde."""
    if file_path.resolve() == DEFAULT_SYNTHETIC_DATA_PATH.resolve():
        return True
    methods = data["distance_method"].dropna().astype("string").str.lower().unique()
    return len(methods) == 1 and methods[0] == "synthetisch"


def is_synthetic_dataset(data: pd.DataFrame, path: str | Path) -> bool:
    """Liefert das UI-Kennzeichen für den synthetischen Fallback."""
    return _is_synthetic_source(Path(path), data)


def distance_method_label(data: pd.DataFrame) -> str:
    """Gibt die Distanzmethodik in verständlicher Sprache aus."""
    methods = sorted(
        data["distance_method"].dropna().astype("string").str.strip().unique().tolist()
    )
    if not methods:
        return "Methode nicht angegeben"

    labels = []
    for method in methods:
        normalized = method.lower().replace("-", "_").replace(" ", "_")
        if any(token in normalized for token in ("luft", "straight", "euclid", "haversine", "great_circle", "greatcircle", "airline", "geodesic", "crow_fly")):
            label = "Luftlinienentfernung"
        elif any(token in normalized for token in ("fußwegenetz", "fusswegenetz", "walking_network", "dijkstra")):
            label = "Fußwegenetz (Dijkstra)"
        elif any(token in normalized for token in ("network", "netzwerk", "walking_route", "osrm", "routing")):
            label = "Netzwerkbasierte Entfernung"
        elif normalized == "synthetisch":
            label = "Synthetische Beispieldaten"
        else:
            label = method
        if label not in labels:
            labels.append(label)

    if labels == ["Luftlinienentfernung"]:
        return "Luftlinienentfernung (erste Version)"
    return " / ".join(labels)


def distance_method_description(data: pd.DataFrame) -> str:
    """Erklärt die räumliche Methode, die in den geladenen Daten ausgewiesen ist."""
    raw_methods = (
        data["distance_method"].dropna().astype("string").str.strip().str.lower()
    )
    normalized_methods = {
        method.replace("-", "_").replace(" ", "_") for method in raw_methods
    }
    if normalized_methods and all(
        any(token in method for token in ("fußwegenetz", "fusswegenetz", "walking_network", "dijkstra"))
        for method in normalized_methods
    ):
        return (
            "Die Gehzeiten werden über ein Fußwegenetz (Dijkstra) berechnet. "
            "Die Wartezeiten beruhen auf planmäßigen Abfahrtszeiten; tatsächliche "
            "Verspätungen sind nicht abgebildet."
        )
    if normalized_methods and all(
        any(token in method for token in ("luft", "straight", "euclid", "haversine", "great_circle", "greatcircle", "airline", "geodesic", "crow_fly"))
        for method in normalized_methods
    ):
        return (
            "Die Gehzeiten beruhen auf Luftlinienentfernungen; vollständige "
            "Fußwegenetzwerke sind in dieser Datenversion nicht enthalten. "
            "Die Wartezeiten beruhen auf planmäßigen Abfahrtszeiten; tatsächliche "
            "Verspätungen sind nicht abgebildet."
        )
    return (
        f"Räumliche Berechnung: {distance_method_label(data)}. "
        "Die Wartezeiten beruhen auf planmäßigen Abfahrtszeiten; tatsächliche "
        "Verspätungen sind nicht abgebildet."
    )


def validate_data(data: pd.DataFrame) -> None:
    """Prüft Struktur, Datentypen und fachlich zulässige Werte des finalen Contracts."""
    missing_columns = [column for column in CONTRACT_COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError(f"Fehlende Spalten im finalen Data Contract: {missing_columns}")
    if data.empty:
        raise ValueError("Der Datensatz enthält keine Zeilen.")

    required = [
        "cell_id",
        "latitude",
        "longitude",
        "population",
        "date",
        "hour",
        "distance_method",
    ]
    if data[required].isna().any().any():
        raise ValueError(
            "Zell-ID, Koordinaten, Einwohner, Datum, Stunde und distance_method dürfen nicht leer sein."
        )
    if data["cell_id"].astype("string").str.strip().eq("").any():
        raise ValueError("Zell-IDs dürfen nicht leer sein.")
    if data["distance_method"].astype("string").str.strip().eq("").any():
        raise ValueError("distance_method darf nicht leer sein.")

    parsed_dates = pd.to_datetime(data["date"], format="%Y-%m-%d", errors="coerce")
    if parsed_dates.isna().any():
        raise ValueError("date muss ein gültiges Datum im Format JJJJ-MM-TT enthalten.")

    if data["service_available"].isna().any() or not pd.api.types.is_bool_dtype(
        data["service_available"]
    ):
        raise ValueError("service_available muss boolesch sein und darf nicht fehlen.")

    present_after_dark_flags = [
        column for column in AFTER_DARK_FLAG_COLUMNS if column in data.columns
    ]
    if present_after_dark_flags and len(present_after_dark_flags) != len(AFTER_DARK_FLAG_COLUMNS):
        missing_flags = sorted(set(AFTER_DARK_FLAG_COLUMNS) - set(present_after_dark_flags))
        raise ValueError(f"Unvollständige After-Dark-Flags: {missing_flags}")
    present_boolean_columns = [
        column for column in AFTER_DARK_BOOL_COLUMNS if column in data.columns
    ]
    for column in present_boolean_columns:
        if data[column].isna().any() or not pd.api.types.is_bool_dtype(data[column]):
            raise ValueError(f"{column} muss boolesch sein und darf nicht fehlen.")
    if all(column in data.columns for column in AFTER_DARK_FLAG_COLUMNS):
        flag_total = data[list(AFTER_DARK_FLAG_COLUMNS)].astype("int8").sum(axis=1)
        if (flag_total > 1).any():
            raise ValueError("After-Dark-Übergangsflags dürfen sich nicht überschneiden.")

    population = pd.to_numeric(data["population"], errors="raise")
    if population.isna().any() or (population < 0).any() or (population % 1 != 0).any():
        raise ValueError("population muss eine nicht-negative ganze Zahl je Gitterzelle sein.")

    hour = pd.to_numeric(data["hour"], errors="raise")
    if hour.isna().any() or (hour % 1 != 0).any() or not hour.between(0, 23).all():
        raise ValueError("Die Uhrzeit muss eine ganze Zahl zwischen 0 und 23 sein.")

    coordinates = data[["latitude", "longitude"]].to_numpy(dtype=float)
    if not np.isfinite(coordinates).all():
        raise ValueError("Geografische Koordinaten müssen endliche Zahlen sein.")
    if not data["latitude"].between(-90, 90).all():
        raise ValueError("Der Breitengrad muss zwischen -90 und 90 liegen (WGS84).")
    if not data["longitude"].between(-180, 180).all():
        raise ValueError("Der Längengrad muss zwischen -180 und 180 liegen (WGS84).")

    for column in (*NUMERIC_COLUMNS, *OPTIONAL_NUMERIC_COLUMNS):
        if column not in data.columns:
            continue
        values = data[column].dropna().to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError(f"{column} darf keine unendlichen Werte enthalten.")
    for column in TIME_COLUMNS:
        if column in data.columns and (data[column].dropna() < 0).any():
            raise ValueError(f"{column} darf keine negativen Minutenwerte enthalten.")

    if data.duplicated(["cell_id", "date", "hour"]).any():
        raise ValueError("Eine Bevölkerungszelle darf pro Datum und Stunde nicht mehrfach vorkommen.")

    unavailable = ~data["service_available"]
    if data.loc[unavailable, ["waiting_time_min", "access_time_min"]].notna().any().any():
        raise ValueError(
            "Bei service_available=False müssen Warte- und Zugangszeit NaN sein, nicht 0."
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


def validate_release_dataset(data: pd.DataFrame) -> None:
    """Prüft die zugesagte Vollständigkeit des Analyse-Releases vom 27.–29.11.2026."""
    dates = set(data["date"].astype(str).unique())
    if dates != EXPECTED_RELEASE_DATES:
        raise ValueError(
            "Das Analyse-Release muss genau den 27., 28. und 29. November 2026 enthalten."
        )

    cells = set(data["cell_id"].astype(str).unique())
    if len(cells) != EXPECTED_RELEASE_CELL_COUNT:
        raise ValueError(
            f"Erwartet werden {EXPECTED_RELEASE_CELL_COUNT:,} Gitterzellen, "
            f"gefunden wurden {len(cells):,}."
        )
    if len(data) != EXPECTED_RELEASE_ROW_COUNT:
        raise ValueError(
            f"Erwartet werden {EXPECTED_RELEASE_ROW_COUNT:,} Datensätze, gefunden wurden {len(data):,}."
        )

    hours_by_date = data.groupby("date", observed=True)["hour"].agg(
        lambda values: set(values.astype(int))
    )
    if any(hours != EXPECTED_RELEASE_HOURS for hours in hours_by_date):
        raise ValueError("Für jeden Analysetag müssen alle 24 Stunden (00–23 Uhr) vorliegen.")

    snapshot_sizes = data.groupby(["date", "hour"], observed=True).size()
    if len(snapshot_sizes) != len(EXPECTED_RELEASE_DATES) * 24 or not (
        snapshot_sizes == EXPECTED_RELEASE_CELL_COUNT
    ).all():
        raise ValueError(
            "Jeder der 72 Tageszeitpunkte muss genau einen Datensatz je Gitterzelle enthalten."
        )

    population_per_cell = data.groupby("cell_id", observed=True)["population"]
    if (population_per_cell.nunique() != 1).any():
        raise ValueError("Die Bevölkerung einer Gitterzelle muss über alle Zeitpunkte konstant bleiben.")
    total_population = int(population_per_cell.first().sum())
    if total_population != EXPECTED_RELEASE_POPULATION:
        raise ValueError(
            f"Erwartet werden {EXPECTED_RELEASE_POPULATION:,} Einwohner, "
            f"gefunden wurden {total_population:,}."
        )

    noon = data.loc[data["hour"] == 12, ["date", "cell_id", "access_time_min"]].rename(
        columns={"access_time_min": "_noon_access"}
    )
    joined = data.merge(noon, on=["date", "cell_id"], how="left", validate="many_to_one")
    observed_reference = joined["reference_access_min"].astype("float64").to_numpy()
    expected_reference = joined["_noon_access"].astype("float64").to_numpy()
    references_match = np.isclose(
        observed_reference,
        expected_reference,
        atol=0.01,
        equal_nan=True,
    )
    if not references_match.all():
        raise ValueError(
            "reference_access_min muss der Zugangszeit um 12:00 Uhr desselben Tages entsprechen."
        )


def _read_source(file_path: Path) -> pd.DataFrame:
    suffix = file_path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        return pd.read_parquet(file_path, engine="pyarrow")
    if suffix == ".csv":
        return pd.read_csv(
            file_path,
            dtype={
                "cell_id": "string",
                "date": "string",
                "nearest_stop_id": "string",
                "nearest_stop_name": "string",
                "distance_method": "string",
            },
        )
    raise ValueError("Unterstützte Datenformate sind .parquet, .pq und .csv.")


def _add_synthetic_contract_fields(data: pd.DataFrame) -> pd.DataFrame:
    """Ergänzt nur für die alte UI-Demo die neuen, nicht synthetisierbaren Felder."""
    result = data.copy()
    result["nearest_stop_id"] = pd.NA
    result["nearest_stop_name"] = pd.NA
    result["distance_method"] = "synthetisch"

    noon = result.loc[result["hour"] == 12, ["date", "cell_id", "access_time_min"]]
    reference_lookup = noon.set_index(["date", "cell_id"])["access_time_min"].to_dict()
    result["reference_access_min"] = [
        reference_lookup.get((day, cell_id))
        for day, cell_id in zip(result["date"], result["cell_id"])
    ]
    return result


def load_data(path: str | Path | None = None) -> pd.DataFrame:
    """Lädt den finalen Parquet-/CSV-Contract oder die synthetischen Fallback-Daten."""
    file_path = resolve_data_path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Daten-Datei nicht gefunden: {file_path}")

    data = _read_source(file_path)
    if "date" not in data.columns:
        raise ValueError("Die Datenquelle enthält keine Spalte 'date'.")
    if "service_available" not in data.columns:
        raise ValueError("Die Datenquelle enthält keine Spalte 'service_available'.")

    parsed_dates = pd.to_datetime(data["date"], errors="coerce")
    if parsed_dates.isna().any():
        raise ValueError("date muss ein gültiges Datum enthalten.")
    data["date"] = parsed_dates.dt.strftime("%Y-%m-%d")

    missing_base = [column for column in SYNTHETIC_SOURCE_COLUMNS if column not in data.columns]
    if missing_base:
        raise ValueError(f"Fehlende Basis-Spalten: {missing_base}")

    for column in NUMERIC_COLUMNS:
        if column not in data.columns:
            data[column] = np.nan
        values = data[column].replace(r"^\s*$", pd.NA, regex=True)
        data[column] = pd.to_numeric(values, errors="raise")

    for column in OPTIONAL_NUMERIC_COLUMNS:
        if column in data.columns:
            values = data[column].replace(r"^\s*$", pd.NA, regex=True)
            data[column] = pd.to_numeric(values, errors="raise")

    for column in AFTER_DARK_BOOL_COLUMNS:
        if column not in data.columns:
            continue
        if data[column].isna().any():
            raise ValueError(f"{column} darf keine fehlenden Werte enthalten.")
        if not pd.api.types.is_bool_dtype(data[column]):
            normalized = data[column].astype("string").str.strip().str.lower()
            if not normalized.isin(["true", "false"]).all():
                raise ValueError(f"{column} darf nur true oder false enthalten.")
            data[column] = normalized.eq("true")

    for column in ("population", "hour"):
        values = pd.to_numeric(data[column], errors="raise")
        if values.isna().any() or (values % 1 != 0).any():
            raise ValueError(f"{column} muss aus ganzen Zahlen bestehen.")
        data[column] = values.astype("int64")

    if data["service_available"].isna().any():
        raise ValueError("service_available darf nicht fehlen.")
    if pd.api.types.is_bool_dtype(data["service_available"]):
        data["service_available"] = data["service_available"].astype(bool)
    else:
        availability = data["service_available"].astype("string").str.strip().str.lower()
        if not availability.isin(["true", "false"]).all():
            raise ValueError("service_available darf nur true oder false enthalten.")
        data["service_available"] = availability.eq("true")

    data["cell_id"] = data["cell_id"].astype("string")
    synthetic = file_path.resolve() == DEFAULT_SYNTHETIC_DATA_PATH.resolve()
    if synthetic:
        data = _add_synthetic_contract_fields(data)
    else:
        missing_final = [column for column in CONTRACT_COLUMNS if column not in data.columns]
        if missing_final:
            raise ValueError(f"Fehlende Spalten im finalen Data Contract: {missing_final}")

    for column in ("nearest_stop_id", "nearest_stop_name", "distance_method"):
        data[column] = data[column].astype("string")

    validate_data(data)
    synthetic = _is_synthetic_source(file_path, data)
    if not synthetic:
        validate_release_dataset(data)

    output_columns = [
        *CONTRACT_COLUMNS,
        *[column for column in AFTER_DARK_OPTIONAL_COLUMNS if column in data.columns],
    ]
    return (
        data.loc[:, output_columns]
        .sort_values(["date", "hour", "cell_id"])
        .reset_index(drop=True)
    )
