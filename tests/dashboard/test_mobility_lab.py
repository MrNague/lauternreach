"""Tests für echte Mobility-Lab-Daten und performante Vorher-Nachher-Karten."""

import json

import pandas as pd
import pytest

from dashboard.components.mobility_lab_map import (
    build_optimization_map_data,
    create_optimization_map,
    map_data_for_trip_count,
    optimization_map_bounds,
    optimization_status_color,
)
from dashboard.utils.mobility_lab_data import (
    build_optimization_curve,
    load_optimization_map,
    load_optimization_results,
    load_simulation_scenarios,
)


def optimizer_rows():
    return pd.DataFrame([
        {
            "additional_trips": 1, "scenario_id": "S00001", "route_id": "route-1",
            "route_name": "SWK 112", "departure_time": "23:10",
            "first_stop_name": "Gersweilerhof", "last_stop_name": "Stadtmitte",
            "marginal_gain": 5187, "cumulative_gain": 5187,
            "affected_before": 20735, "affected_after": 15548,
            "coverage_before_pct": 79.186951, "coverage_after_pct": 84.393475,
            "coverage_gain_pp": 5.206524,
        },
        {
            "additional_trips": 2, "scenario_id": "S00002", "route_id": "route-2",
            "route_name": "E 206", "departure_time": "23:10",
            "first_stop_name": "Hohenecken", "last_stop_name": "Einsiedlerhof",
            "marginal_gain": 4493, "cumulative_gain": 9680,
            "affected_before": 20735, "affected_after": 11055,
            "coverage_before_pct": 79.186951, "coverage_after_pct": 88.903387,
            "coverage_gain_pp": 9.716436,
        },
    ])


def map_rows():
    return pd.DataFrame([
        {
            "additional_trips": 1, "cell_id": "A", "latitude": 49.44,
            "longitude": 7.75, "population": 100, "access_before_min": 15.0,
            "access_after_min": 15.0, "reachable_before": True,
            "reachable_after": True, "newly_reached": False,
            "transition_status": "Weiterhin erreichbar", "date": "2026-11-27",
            "hour": 23, "threshold_min": 25,
        },
        {
            "additional_trips": 1, "cell_id": "B", "latitude": 49.441,
            "longitude": 7.751, "population": 200, "access_before_min": 35.0,
            "access_after_min": 18.0, "reachable_before": False,
            "reachable_after": True, "newly_reached": True,
            "transition_status": "Neu erreichbar", "date": "2026-11-27",
            "hour": 23, "threshold_min": 25,
        },
        {
            "additional_trips": 1, "cell_id": "C", "latitude": 49.442,
            "longitude": 7.752, "population": 300, "access_before_min": 40.0,
            "access_after_min": 40.0, "reachable_before": False,
            "reachable_after": False, "newly_reached": False,
            "transition_status": "Weiterhin betroffen", "date": "2026-11-27",
            "hour": 23, "threshold_min": 25,
        },
    ])


def test_optimizer_loader_reads_and_orders_real_rows(tmp_path):
    optimizer_rows().sample(frac=1, random_state=7).to_csv(
        tmp_path / "optimization_results.csv", index=False
    )
    loaded = load_optimization_results(tmp_path)
    assert loaded["additional_trips"].tolist() == [1, 2]
    assert loaded.loc[0, "marginal_gain"] == 5187
    assert loaded.loc[1, "cumulative_gain"] == 9680


def test_optimizer_loader_rejects_duplicate_trip_counts(tmp_path):
    source = pd.concat([optimizer_rows(), optimizer_rows().iloc[[0]]])
    source.to_csv(tmp_path / "optimization_results.csv", index=False)
    with pytest.raises(ValueError, match="nur ein Ergebnis"):
        load_optimization_results(tmp_path)


def test_optimizer_curve_adds_real_zero_trip_baseline():
    curve = build_optimization_curve(optimizer_rows())
    assert curve["additional_trips"].tolist() == [0, 1, 2]
    assert curve.loc[0, "cumulative_gain"] == 0
    assert curve.loc[0, "affected_after"] == 20735
    assert curve.loc[2, "cumulative_gain"] == 9680


def test_scenario_loader_filters_friday_23_at_25_minutes(tmp_path):
    pd.DataFrame([
        {
            "scenario_id": "S1", "date": "2026-11-27", "hour": 23,
            "threshold_min": 25, "route_name": "SWK 112", "departure_time": "23:10",
            "stop_count": 23, "affected_before": 20735, "affected_after": 15548,
            "newly_reached_population": 5187, "coverage_before_pct": 79.19,
            "coverage_after_pct": 84.39, "coverage_gain_pp": 5.2,
            "first_stop_name": "Gersweilerhof", "last_stop_name": "Stadtmitte",
        },
        {
            "scenario_id": "S2", "date": "2026-11-27", "hour": 20,
            "threshold_min": 25, "route_name": "SWK 112", "departure_time": "20:10",
            "stop_count": 23, "affected_before": 100, "affected_after": 90,
            "newly_reached_population": 10, "coverage_before_pct": 99,
            "coverage_after_pct": 99.1, "coverage_gain_pp": .1,
            "first_stop_name": "Start", "last_stop_name": "End",
        },
    ]).to_csv(tmp_path / "simulation_scenarios.csv", index=False)
    loaded = load_simulation_scenarios(tmp_path)
    assert loaded is not None
    assert loaded["scenario_id"].tolist() == ["S1"]


def test_optimization_map_loader_preserves_real_boolean_states(tmp_path):
    map_rows().to_parquet(tmp_path / "optimization_map.parquet", index=False)
    loaded = load_optimization_map(tmp_path)
    assert loaded is not None
    assert len(loaded) == 3
    assert loaded["newly_reached"].tolist() == [False, True, False]


def test_map_colors_show_before_and_simulated_states():
    data = map_rows().set_index("cell_id")
    assert optimization_status_color(data.loc["A"], "before") == "#398778"
    assert optimization_status_color(data.loc["B"], "before") == "#C65C4C"
    assert optimization_status_color(data.loc["B"], "after") == "#38A6A0"
    assert optimization_status_color(data.loc["C"], "after") == "#C65C4C"


def test_before_after_maps_share_the_same_webgl_camera_and_draw_no_routes():
    data = map_rows()
    bounds = optimization_map_bounds(data)
    before = create_optimization_map(data, "before", bounds)
    after = create_optimization_map(data, "after", bounds)

    before_view = before.initial_view_state
    after_view = after.initial_view_state
    assert before_view.latitude == after_view.latitude
    assert before_view.longitude == after_view.longitude
    assert before_view.zoom == after_view.zoom
    assert len(before.layers) == 1
    assert len(after.layers) == 1
    assert before.layers[0].type == "ScatterplotLayer"
    assert after.layers[0].type == "ScatterplotLayer"
    after_spec = json.loads(after.to_json())
    assert len(after_spec["layers"][0]["data"]) == len(data)


def test_map_data_selection_never_substitutes_another_trip_count():
    source = map_rows()
    assert map_data_for_trip_count(source, 1)["cell_id"].tolist() == ["A", "B", "C"]
    assert map_data_for_trip_count(source, 5).empty


def test_zero_trip_map_reuses_the_original_state_without_simulated_gain():
    source = map_rows()
    baseline = map_data_for_trip_count(source, 0).set_index("cell_id")
    assert baseline["reachable_after"].equals(baseline["reachable_before"])
    assert not baseline["newly_reached"].any()
    assert baseline.loc["B", "access_after_min"] == baseline.loc["B", "access_before_min"]
    assert baseline["additional_trips"].eq(0).all()


def test_map_data_rejects_out_of_range_trip_count():
    with pytest.raises(ValueError, match="zwischen 0 und 10"):
        map_data_for_trip_count(map_rows(), 11)


def test_optimization_map_data_uses_all_three_requested_colours():
    prepared = build_optimization_map_data(map_rows(), "after").set_index("status_label")
    assert tuple(prepared.loc["Weiterhin erreichbar", ["red", "green", "blue"]]) == (57, 135, 120)
    assert tuple(prepared.loc["Neu erreichbar", ["red", "green", "blue"]]) == (56, 166, 160)
    assert tuple(prepared.loc["Weiterhin betroffen", ["red", "green", "blue"]]) == (198, 92, 76)
