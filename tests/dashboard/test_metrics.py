"""Tests für bevölkerungsgewichtete Kennzahlen."""

import pandas as pd
import pytest

from dashboard.utils.metrics import calculate_kpis, comparison_by_cell, get_hourly_metrics
from dashboard.utils.data_loader import DEFAULT_SYNTHETIC_DATA_PATH, load_data


def test_kpis_use_one_population_count_per_selected_hour():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    day = data["date"].iloc[0]
    snapshot = data.loc[(data["date"] == day) & (data["hour"] == 12)]
    metrics = calculate_kpis(snapshot, 25)
    assert metrics["total_population"] == int(snapshot["population"].sum())
    assert metrics["known_population"] <= metrics["total_population"]
    assert 0 <= metrics["accessibility_pct"] <= 100


def test_unavailable_service_counts_as_affected_but_not_in_mean_access_time():
    snapshot = pd.DataFrame(
        {
            "cell_id": ["A", "B"],
            "population": [100, 300],
            "service_available": [True, False],
            "access_time_min": [10.0, float("nan")],
        }
    )
    metrics = calculate_kpis(snapshot, 25)
    assert metrics["affected_population"] == 300
    assert metrics["accessibility_pct"] == 25.0
    assert metrics["weighted_mean_access_min"] == 10.0


def test_missing_access_data_is_not_treated_as_no_service():
    snapshot = pd.DataFrame(
        {
            "cell_id": ["A", "B"],
            "population": [100, 300],
            "service_available": [True, True],
            "access_time_min": [10.0, float("nan")],
        }
    )
    metrics = calculate_kpis(snapshot, 25)
    assert metrics["known_population"] == 100
    assert metrics["missing_population"] == 300
    assert metrics["affected_population"] == 0
    assert metrics["accessibility_pct"] == 25.0


def test_comparison_and_hourly_series_are_available():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    day = data["date"].iloc[0]
    baseline = data.loc[(data["date"] == day) & (data["hour"] == 12)]
    night = data.loc[(data["date"] == day) & (data["hour"] == 23)]
    comparison = comparison_by_cell(baseline, night, 25)
    hourly = get_hourly_metrics(data, day, 25)
    assert len(comparison) == baseline["cell_id"].nunique()
    assert 23 in hourly["hour"].tolist()
    assert comparison["additional_affected_population"].sum() >= 0


def test_duplicate_snapshot_cell_is_rejected():
    snapshot = pd.DataFrame(
        {
            "cell_id": ["A", "A"],
            "population": [100, 100],
            "service_available": [True, True],
            "access_time_min": [10.0, 11.0],
        }
    )
    with pytest.raises(ValueError, match="mehrfach"):
        calculate_kpis(snapshot, 25)



def test_comparison_rejects_missing_cell_instead_of_silently_dropping_population():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    day = data["date"].iloc[0]
    baseline = data.loc[(data["date"] == day) & (data["hour"] == 12)]
    selected = data.loc[(data["date"] == day) & (data["hour"] == 23)].iloc[:-1]
    with pytest.raises(ValueError, match="dieselbe Menge"):
        comparison_by_cell(baseline, selected, 25)


def test_comparison_rejects_changed_population_weights():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    day = data["date"].iloc[0]
    baseline = data.loc[(data["date"] == day) & (data["hour"] == 12)].copy()
    selected = data.loc[(data["date"] == day) & (data["hour"] == 23)].copy()
    selected.loc[selected.index[0], "population"] += 1
    with pytest.raises(ValueError, match="konstant"):
        comparison_by_cell(baseline, selected, 25)


def test_negative_threshold_is_rejected():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    day = data["date"].iloc[0]
    snapshot = data.loc[(data["date"] == day) & (data["hour"] == 12)]
    with pytest.raises(ValueError, match="Grenzwert"):
        calculate_kpis(snapshot, -5)



def test_comparison_uses_explicit_after_dark_flags_at_fixed_25_minute_cutoff():
    reference = pd.DataFrame(
        {
            "cell_id": ["NEW", "ALREADY", "IMPROVED", "STILL"],
            "date": ["2026-11-27"] * 4,
            "population": [10_000, 900, 7_000, 500],
            "service_available": [True, True, True, True],
            "access_time_min": [20.0, 35.0, 35.0, 20.0],
        }
    )
    selected = pd.DataFrame(
        {
            "cell_id": ["NEW", "ALREADY", "IMPROVED", "STILL"],
            "date": ["2026-11-27"] * 4,
            "population": [10_000, 900, 7_000, 500],
            "service_available": [False, True, True, True],
            "access_time_min": [float("nan"), 45.0, 20.0, 15.0],
            "newly_affected": [True, False, False, False],
            "already_affected": [False, True, False, False],
            "improved": [False, False, True, False],
            "remains_accessible": [False, False, False, True],
        }
    )

    comparison = comparison_by_cell(reference, selected, 25)
    statuses = comparison.set_index("cell_id")["transition_status"].to_dict()

    assert statuses == {
        "NEW": "Neu betroffen",
        "ALREADY": "Bereits betroffen",
        "IMPROVED": "Verbesserte Erreichbarkeit",
        "STILL": "Weiterhin erreichbar",
    }
    assert comparison.loc[
        comparison["transition_status"] == "Neu betroffen", "population"
    ].sum() == 10_000


def test_non_25_minute_cutoff_recalculates_transitions_instead_of_using_fixed_flags():
    reference = pd.DataFrame(
        {
            "cell_id": ["A"],
            "date": ["2026-11-27"],
            "population": [100],
            "service_available": [True],
            "access_time_min": [20.0],
        }
    )
    selected = pd.DataFrame(
        {
            "cell_id": ["A"],
            "date": ["2026-11-27"],
            "population": [100],
            "service_available": [True],
            "access_time_min": [30.0],
            "newly_affected": [True],
            "already_affected": [False],
            "improved": [False],
            "remains_accessible": [False],
        }
    )

    at_25 = comparison_by_cell(reference, selected, 25)
    at_15 = comparison_by_cell(reference, selected, 15)

    assert at_25.loc[0, "transition_status"] == "Neu betroffen"
    assert at_15.loc[0, "transition_status"] == "Bereits betroffen"
