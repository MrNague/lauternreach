"""Tests für den datenbasierten lokalen Mobilitätskontext."""

import pandas as pd

from dashboard.utils.mobility_lab_data import load_optimization_results


def test_local_optimizer_examples_have_actual_kaiserslautern_stop_names(tmp_path):
    pd.DataFrame([{
        "additional_trips": 1, "scenario_id": "S00675", "route_id": "de:vrn:01112:b",
        "route_name": "SWK 112", "departure_time": "23:10",
        "first_stop_name": "Kaiserslautern, Gersweilerhof",
        "last_stop_name": "Kaisersl., Stadtmitte Bstg FSued",
        "marginal_gain": 5187, "cumulative_gain": 5187,
        "affected_before": 20735, "affected_after": 15548,
        "coverage_before_pct": 79.186951, "coverage_after_pct": 84.393475,
        "coverage_gain_pp": 5.206524,
    }]).to_csv(tmp_path / "optimization_results.csv", index=False)

    result = load_optimization_results(tmp_path)
    assert result.loc[0, "route_name"] == "SWK 112"
    assert "Gersweilerhof" in result.loc[0, "first_stop_name"]
