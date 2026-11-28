"""Tests für Struktur und Semantik der synthetischen Testdaten."""

import pandas as pd
import pytest

from dashboard.utils.data_loader import (
    CONTRACT_COLUMNS,
    DEFAULT_SYNTHETIC_DATA_PATH,
    load_data,
    validate_data,
)


def test_synthetic_dataset_matches_provisional_contract():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    assert tuple(data.columns) == CONTRACT_COLUMNS
    assert data["cell_id"].nunique() >= 10
    assert data["date"].nunique() == 1
    assert data["hour"].nunique() >= 10


def test_unavailable_service_is_not_encoded_as_zero_waiting_time():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    unavailable = data.loc[~data["service_available"]]
    assert not unavailable.empty
    assert unavailable["waiting_time_min"].isna().all()
    assert unavailable["access_time_min"].isna().all()


def test_each_cell_has_only_one_record_per_hour():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    assert not data.duplicated(["cell_id", "date", "hour"]).any()


def test_duplicate_cell_hour_is_rejected():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    invalid = pd.concat([data, data.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="mehrfach"):
        validate_data(invalid)


def test_invalid_wgs84_coordinates_are_rejected():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    data.loc[data.index[0], "latitude"] = 95.0
    with pytest.raises(ValueError, match="Breitengrad"):
        validate_data(data)


def test_fractional_population_is_rejected_in_csv(tmp_path):
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    # Pandas prevents lossy assignment into an int64 column in recent versions.
    # Convert to object so the invalid CSV token can be written and tested by load_data.
    data["population"] = data["population"].astype("object")
    data.loc[data.index[0], "population"] = "100.5"
    path = tmp_path / "fractional_population.csv"
    data.to_csv(path, index=False)
    with pytest.raises(ValueError, match="population"):
        load_data(path)


def test_invalid_numeric_text_is_not_silently_converted_to_missing(tmp_path):
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    # Keep the malformed token as text in the fixture; the loader must reject it.
    data["walking_time_min"] = data["walking_time_min"].astype("object")
    data.loc[data.index[0], "walking_time_min"] = "not-a-number"
    path = tmp_path / "invalid_time.csv"
    data.to_csv(path, index=False)
    with pytest.raises((ValueError, TypeError)):
        load_data(path)


def test_negative_time_is_rejected():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    data.loc[data.index[0], "walking_time_min"] = -1.0
    with pytest.raises(ValueError, match="negative|negativen"):
        validate_data(data)


def test_invalid_date_format_is_rejected():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    data["date"] = "15-05-2026"
    with pytest.raises(ValueError, match="JJJJ-MM-TT"):
        validate_data(data)


def test_configured_data_path_is_used(tmp_path, monkeypatch):
    source = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    path = tmp_path / "external_data.csv"
    source.to_csv(path, index=False)
    monkeypatch.setenv("LAUTERNREACH_DATA_PATH", str(path))
    loaded = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    assert len(loaded) == len(source)
    assert loaded["cell_id"].tolist() == source.sort_values(
        ["date", "hour", "cell_id"]
    )["cell_id"].tolist()
