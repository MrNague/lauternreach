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
    loaded = load_data()
    assert len(loaded) == len(source)
    assert loaded["cell_id"].tolist() == source.sort_values(
        ["date", "hour", "cell_id"]
    )["cell_id"].tolist()



def test_parquet_loader_preserves_nan_and_final_contract_columns(tmp_path, monkeypatch):
    from dashboard.utils import data_loader

    source = pd.DataFrame(
        {
            "cell_id": ["CELL-A", "CELL-B"],
            "latitude": [49.44, 49.441],
            "longitude": [7.75, 7.751],
            "population": [100, 200],
            "date": ["2026-11-27", "2026-11-27"],
            "hour": [23, 23],
            "walking_time_min": [8.0, 12.0],
            "waiting_time_min": [float("nan"), 5.0],
            "access_time_min": [float("nan"), 17.0],
            "service_available": [False, True],
            "nearest_stop_id": [pd.NA, "STOP-1"],
            "nearest_stop_name": [pd.NA, "Hauptbahnhof"],
            "distance_method": ["straight_line", "straight_line"],
            "reference_access_min": [10.0, 12.0],
            "after_dark_gap_min": [float("nan"), 5.0],
        }
    )
    parquet_path = tmp_path / "accessibility_kl.parquet"
    source.to_parquet(parquet_path, index=False)

    # This focused fixture tests Parquet I/O and NaN handling; full release
    # dimensions are tested separately against validate_release_dataset.
    monkeypatch.setattr(data_loader, "validate_release_dataset", lambda frame: None)
    loaded = load_data(parquet_path)

    assert tuple(loaded.columns) == CONTRACT_COLUMNS
    unavailable = loaded.loc[~loaded["service_available"]].iloc[0]
    assert pd.isna(unavailable["waiting_time_min"])
    assert pd.isna(unavailable["access_time_min"])
    assert unavailable["service_available"] is False or not bool(
        unavailable["service_available"]
    )
    assert loaded.loc[loaded["cell_id"] == "CELL-B", "access_time_min"].iloc[0] == 17.0


def test_release_dataset_validation_accepts_the_promised_72_snapshots():
    from dashboard.utils.data_loader import validate_release_dataset

    cell_count = 2_179
    cell_ids = [f"CELL-{index:04d}" for index in range(cell_count)]
    populations = [45] * cell_count
    populations[0] += 99_625 - sum(populations)
    dates = ["2026-11-27", "2026-11-28", "2026-11-29"]
    rows = []
    for day in dates:
        for hour in range(24):
            for cell_id, population in zip(cell_ids, populations):
                rows.append(
                    {
                        "cell_id": cell_id,
                        "latitude": 49.44,
                        "longitude": 7.75,
                        "population": population,
                        "date": day,
                        "hour": hour,
                        "walking_time_min": 5.0,
                        "waiting_time_min": 5.0,
                        "access_time_min": 10.0,
                        "service_available": True,
                        "nearest_stop_id": "STOP-1",
                        "nearest_stop_name": "Hauptbahnhof",
                        "distance_method": "straight_line",
                        "reference_access_min": 10.0,
                        "after_dark_gap_min": 0.0,
                    }
                )
    release = pd.DataFrame(rows)
    validate_release_dataset(release)


def test_release_dataset_validation_rejects_incomplete_release():
    from dashboard.utils.data_loader import validate_release_dataset

    # Build only the population aggregation input shape and verify that the
    # release validator fails early on its structural contract.
    release = pd.DataFrame(
        {
            "date": ["2026-11-27"],
            "hour": [12],
            "cell_id": ["CELL-1"],
            "population": [99_624],
        }
    )
    with pytest.raises(ValueError, match="genau den 27"):
        validate_release_dataset(release)


def test_real_parquet_path_is_preferred_when_present(tmp_path, monkeypatch):
    from dashboard.utils import data_loader

    parquet_path = tmp_path / "accessibility_kl.parquet"
    parquet_path.touch()
    monkeypatch.setattr(data_loader, "DEFAULT_PROCESSED_DATA_PATH", parquet_path)
    monkeypatch.delenv("LAUTERNREACH_DATA_PATH", raising=False)

    assert data_loader.resolve_data_path() == parquet_path



def test_distance_method_label_identifies_straight_line_calculation():
    from dashboard.utils.data_loader import distance_method_label

    frame = pd.DataFrame(
        {"distance_method": ["haversine", "haversine"]}
    )

    assert distance_method_label(frame) == "Luftlinienentfernung (erste Version)"


def test_zero_population_grid_cells_are_allowed():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    data.loc[data.index[0], "population"] = 0

    validate_data(data)



def test_after_dark_parquet_preserves_explicit_transition_flags(tmp_path, monkeypatch):
    from dashboard.utils import data_loader

    source = pd.DataFrame(
        {
            "cell_id": ["CELL-A", "CELL-B"],
            "latitude": [49.44, 49.441],
            "longitude": [7.75, 7.751],
            "population": [100, 200],
            "date": ["2026-11-27", "2026-11-27"],
            "hour": [23, 23],
            "walking_time_min": [float("nan"), 8.0],
            "waiting_time_min": [float("nan"), 5.0],
            "access_time_min": [float("nan"), 13.0],
            "service_available": [False, True],
            "nearest_stop_id": [pd.NA, "STOP-1"],
            "nearest_stop_name": [pd.NA, "Hauptbahnhof"],
            "distance_method": ["Luftlinie", "Luftlinie"],
            "reference_access_min": [20.0, 10.0],
            "after_dark_gap_min": [float("nan"), 3.0],
            "reference_available": [True, True],
            "reference_time": [20.0, 10.0],
            "newly_affected": [True, False],
            "already_affected": [False, False],
            "improved": [False, False],
            "remains_accessible": [False, True],
            "lost_service": [True, False],
        }
    )
    path = tmp_path / "after_dark_kl.parquet"
    source.to_parquet(path, index=False)
    monkeypatch.setattr(data_loader, "validate_release_dataset", lambda frame: None)

    loaded = load_data(path)

    assert set(data_loader.AFTER_DARK_FLAG_COLUMNS).issubset(loaded.columns)
    assert loaded["newly_affected"].tolist() == [True, False]
    assert loaded["remains_accessible"].tolist() == [False, True]
    assert loaded["reference_available"].tolist() == [True, True]
    assert loaded["lost_service"].tolist() == [True, False]
    assert loaded.loc[loaded["cell_id"] == "CELL-A", "access_time_min"].isna().all()


def test_after_dark_transition_flags_must_be_complete_and_exclusive():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH).head(2).copy()
    for column in (
        "newly_affected",
        "already_affected",
        "improved",
        "remains_accessible",
    ):
        data[column] = False

    data.loc[data.index[0], "newly_affected"] = True
    data.loc[data.index[0], "improved"] = True
    with pytest.raises(ValueError, match="nicht überschneiden"):
        validate_data(data)


def test_after_dark_path_is_preferred_over_legacy_parquet(tmp_path, monkeypatch):
    from dashboard.utils import data_loader

    after_dark = tmp_path / "after_dark_kl.parquet"
    legacy = tmp_path / "accessibility_kl.parquet"
    after_dark.touch()
    legacy.touch()
    monkeypatch.setattr(data_loader, "DEFAULT_PROCESSED_DATA_PATH", after_dark)
    monkeypatch.setattr(data_loader, "LEGACY_PROCESSED_DATA_PATH", legacy)
    monkeypatch.delenv("LAUTERNREACH_DATA_PATH", raising=False)

    assert data_loader.resolve_data_path() == after_dark


def test_distance_method_label_recognizes_dijkstra_walking_network():
    from dashboard.utils.data_loader import distance_method_label

    frame = pd.DataFrame(
        {"distance_method": ["Fußwegenetz (Dijkstra)", "Fußwegenetz (Dijkstra)"]}
    )

    assert distance_method_label(frame) == "Fußwegenetz (Dijkstra)"


def test_distance_method_description_matches_loaded_dijkstra_method():
    from dashboard.utils.data_loader import distance_method_description

    frame = pd.DataFrame(
        {"distance_method": ["Fußwegenetz (Dijkstra)"]}
    )
    description = distance_method_description(frame)

    assert "Fußwegenetz (Dijkstra)" in description
    assert "Luftlinienentfernungen" not in description
    assert "planmäßigen Abfahrtszeiten" in description


def test_distance_method_description_preserves_straight_line_limitation():
    from dashboard.utils.data_loader import distance_method_description

    frame = pd.DataFrame({"distance_method": ["Luftlinie"]})
    description = distance_method_description(frame)

    assert "Luftlinienentfernungen" in description
    assert "Fußwegenetzwerke" in description
