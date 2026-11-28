"""Tests für Struktur und Semantik der synthetischen Testdaten."""

import pandas as pd
import pytest

from dashboard.utils.data_loader import CONTRACT_COLUMNS, load_data, validate_data


def test_synthetic_dataset_matches_provisional_contract():
    data = load_data()
    assert tuple(data.columns) == CONTRACT_COLUMNS
    assert data["cell_id"].nunique() >= 10
    assert data["date"].nunique() == 1
    assert data["hour"].nunique() >= 10


def test_unavailable_service_is_not_encoded_as_zero_waiting_time():
    data = load_data()
    unavailable = data.loc[~data["service_available"]]
    assert not unavailable.empty
    assert unavailable["waiting_time_min"].isna().all()
    assert unavailable["access_time_min"].isna().all()


def test_each_cell_has_only_one_record_per_hour():
    data = load_data()
    assert not data.duplicated(["cell_id", "date", "hour"]).any()


def test_duplicate_cell_hour_is_rejected():
    data = load_data()
    invalid = pd.concat([data, data.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="mehrfach"):
        validate_data(invalid)
