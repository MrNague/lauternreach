"""Tests für datengetriebene Methoden- und Zeitsensitivitätsanzeigen."""

import pandas as pd
import pytest

from dashboard.utils.methodology_data import (
    load_method_comparison,
    load_temporal_sensitivity_point,
    load_temporal_sensitivity_summary,
)


def test_method_comparison_uses_supplied_baseline_and_network_rows(tmp_path):
    pd.DataFrame([
        {
            "date": "2026-11-27", "hour": 23,
            "total_population_baseline": 99625, "affected_population_baseline": 16849,
            "coverage_pct_baseline": 83.0875, "total_population_network": 99625,
            "affected_population_network": 20735, "coverage_pct_network": 79.1869,
        },
        {
            "date": "2026-11-29", "hour": 8,
            "total_population_baseline": 99625, "affected_population_baseline": 21320,
            "coverage_pct_baseline": 78.5997, "total_population_network": 99625,
            "affected_population_network": 28477, "coverage_pct_network": 71.4158,
        },
    ]).to_csv(tmp_path / "model_comparison.csv", index=False)

    result = load_method_comparison(tmp_path)
    sunday = result.loc[result["Zeitpunkt"] == "Sonntag · 08 Uhr"].set_index("Methode")
    assert sunday.loc["Luftlinie", "Betroffene Einwohner"] == 21320
    assert sunday.loc["Fußwegenetz (Dijkstra)", "Betroffene Einwohner"] == 28477


def test_method_comparison_rejects_different_population_denominators(tmp_path):
    pd.DataFrame([{
        "date": "2026-11-27", "hour": 12,
        "total_population_baseline": 99625, "affected_population_baseline": 1858,
        "coverage_pct_baseline": 98.1, "total_population_network": 99624,
        "affected_population_network": 2639, "coverage_pct_network": 97.3,
    }]).to_csv(tmp_path / "model_comparison.csv", index=False)

    with pytest.raises(ValueError, match="Bevölkerungsbasis"):
        load_method_comparison(tmp_path)


def test_temporal_summary_preserves_four_point_range(tmp_path):
    pd.DataFrame([
        {
            "date": "2026-11-27", "hour": 23, "mean_affected": 28180.5,
            "min_affected": 18206, "max_affected": 40896, "mean_coverage_pct": 71.7134,
        },
        {
            "date": "2026-11-27", "hour": 12, "mean_affected": 2584.75,
            "min_affected": 822, "max_affected": 3738, "mean_coverage_pct": 97.4055,
        },
    ]).to_csv(tmp_path / "temporal_sensitivity_summary.csv", index=False)

    result = load_temporal_sensitivity_summary(tmp_path).set_index("hour")
    assert result.loc[23, "mean_affected"] == 28180.5
    assert result.loc[23, "Obere Spannweite"] == 40896 - 28180.5
    assert result.loc[23, "Untere Spannweite"] == 28180.5 - 18206


def test_temporal_point_is_kept_separate_from_hourly_mean(tmp_path):
    pd.DataFrame([{
        "date": "2026-11-27", "hour": 23, "minute": 30, "time": "23:30",
        "total_population": 99625, "affected_population": 40896,
        "coverage_pct": 58.9501,
    }]).to_csv(tmp_path / "temporal_sensitivity.csv", index=False)

    point = load_temporal_sensitivity_point(tmp_path)
    assert point["time"] == "23:30"
    assert point["affected_population"] == 40896
    assert point["coverage_pct"] == pytest.approx(58.9501)


def test_optional_method_files_return_none_when_absent(tmp_path):
    assert load_method_comparison(tmp_path) is None
    assert load_temporal_sensitivity_summary(tmp_path) is None
    assert load_temporal_sensitivity_point(tmp_path) is None
