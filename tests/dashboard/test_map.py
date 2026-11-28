"""Regressionstests für die performanten WebGL-Karten des Dashboards."""

import json

import pandas as pd

from dashboard.components.mobility_map import (
    _status_color,
    _transition_color,
    MOBILITY_TOOLTIP_HTML,
    build_mobility_map_data,
    create_mobility_map,
)
from dashboard.utils.data_loader import DEFAULT_SYNTHETIC_DATA_PATH, load_data


def test_map_uses_all_six_accessibility_states():
    cases = [
        (True, 12.0, "#398778"),
        (True, 20.0, "#D9AA53"),
        (True, 32.0, "#C9825D"),
        (True, 48.0, "#C65C4C"),
        (False, float("nan"), "#536273"),
        (True, float("nan"), "#CBD5E1"),
    ]
    for service_available, access_time, expected_color in cases:
        row = pd.Series({
            "service_available": service_available,
            "access_time_min": access_time,
        })
        assert _status_color(row) == expected_color


def test_webgl_map_uses_one_scatterplot_layer_for_all_cells():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[data["hour"] == 23]
    deck = create_mobility_map(snapshot, synthetic=True)
    spec = json.loads(deck.to_json())

    assert len(spec["layers"]) == 1
    assert spec["layers"][0]["@@type"] == "ScatterplotLayer"
    assert len(spec["layers"][0]["data"]) == len(snapshot)
    assert spec["layers"][0]["pickable"] is True


def test_map_tooltip_contains_human_readable_synthetic_disclosure():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[data["hour"] == 23]
    deck = create_mobility_map(snapshot, synthetic=True)
    frame = build_mobility_map_data(snapshot, synthetic=True)

    assert "Synthetisches Test-Wohngebiet" in MOBILITY_TOOLTIP_HTML
    assert "Einwohner:" in MOBILITY_TOOLTIP_HTML
    assert "Wartezeit:" in MOBILITY_TOOLTIP_HTML
    assert "Zugangszeit:" in MOBILITY_TOOLTIP_HTML
    assert frame["area_label"].eq("Synthetisches Test-Wohngebiet").all()
    assert len(deck.layers) == 1


def test_external_map_tooltip_uses_residential_cells_not_synthetic_label():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[data["hour"] == 12]
    frame = build_mobility_map_data(snapshot, synthetic=False)

    assert frame["area_label"].eq("Wohngebiet").all()
    assert not frame["area_label"].str.contains("Synthetisch").any()


def test_map_is_centered_on_the_actual_kaiserslautern_cells():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[data["hour"] == 20]
    view = create_mobility_map(snapshot).initial_view_state

    assert snapshot["latitude"].min() <= view.latitude <= snapshot["latitude"].max()
    assert snapshot["longitude"].min() <= view.longitude <= snapshot["longitude"].max()


def test_day_and_evening_maps_have_the_same_initial_view():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    day = data.loc[data["hour"] == 12]
    evening = data.loc[data["hour"] == 20]
    day_view = create_mobility_map(day).initial_view_state
    evening_view = create_mobility_map(evening).initial_view_state

    assert day_view.latitude == evening_view.latitude
    assert day_view.longitude == evening_view.longitude
    assert day_view.zoom == evening_view.zoom


def test_map_uses_public_carto_basemap_style_without_an_api_key():
    deck = create_mobility_map(
        load_data(DEFAULT_SYNTHETIC_DATA_PATH).query("hour == 12")
    )
    spec = json.loads(deck.to_json())

    assert spec.get("mapStyle") is None


def test_external_map_data_explains_availability_and_nearest_stop():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[data["hour"] == 12].copy()
    snapshot["nearest_stop_id"] = "STOP-42"
    snapshot["nearest_stop_name"] = "Hauptbahnhof"
    snapshot["distance_method"] = "straight_line"
    unavailable_index = snapshot.index[0]
    snapshot.loc[unavailable_index, "service_available"] = False
    snapshot.loc[unavailable_index, "waiting_time_min"] = float("nan")
    snapshot.loc[unavailable_index, "access_time_min"] = float("nan")

    frame = build_mobility_map_data(snapshot, synthetic=False)

    assert "Hauptbahnhof" in frame["stop_label"].tolist()
    assert any("STOP-42" in value for value in frame["stop_id_label"].tolist())
    assert "straight_line" in frame["method_label"].tolist()
    assert "Keine passende Abfahrt im 60-Minuten-Horizont" in frame["status_label"].tolist()


def test_transition_map_preserves_all_requested_categories_and_colors():
    cases = [
        ("Weiterhin erreichbar", "#398778"),
        ("Neu betroffen", "#C65C4C"),
        ("Bereits betroffen", "#536273"),
        ("Verbesserte Erreichbarkeit", "#286C9F"),
        ("Keine Daten", "#CBD5E1"),
    ]
    for label, expected_color in cases:
        row = pd.Series({"transition_status": label})
        assert _transition_color(row) == expected_color

    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[data["hour"] == 12].head(5).copy()
    snapshot["transition_status"] = [label for label, _ in cases]
    frame = build_mobility_map_data(snapshot, transition=True)

    for label, expected_color in cases:
        matching = frame.loc[frame["status_label"] == label].iloc[0]
        rgb = tuple(int(matching[column]) for column in ("red", "green", "blue"))
        assert rgb == tuple(bytes.fromhex(expected_color[1:]))
