"""Regressionstests für die Kartenfarben und Pop-ups des Dashboards."""

import pandas as pd

from dashboard.components.mobility_map import (
    _status_color,
    _transition_color,
    create_mobility_map,
)
from dashboard.utils.data_loader import DEFAULT_SYNTHETIC_DATA_PATH, load_data


def test_map_uses_all_six_accessibility_states():
    cases = [
        (True, 12.0, "#238b57"),
        (True, 20.0, "#e4bd32"),
        (True, 32.0, "#e17b28"),
        (True, 48.0, "#c74747"),
        (False, float("nan"), "#343a40"),
        (True, float("nan"), "#cbd2d9"),
    ]

    for service_available, access_time, expected_color in cases:
        row = pd.Series(
            {
                "service_available": service_available,
                "access_time_min": access_time,
            }
        )
        assert _status_color(row) == expected_color


def test_synthetic_map_popups_disclose_synthetic_cells():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 23)]
    rendered_map = create_mobility_map(snapshot, synthetic=True).get_root().render()

    assert "Synthetische Zelle" in rendered_map
    assert "Kein Abfahrtangebot" in rendered_map
    assert "Wartezeit:" in rendered_map
    assert "Zugangszeit:" in rendered_map


def test_external_map_popups_do_not_call_cells_synthetic():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 12)]
    rendered_map = create_mobility_map(snapshot, synthetic=False).get_root().render()

    assert "Bevölkerungszelle" in rendered_map
    assert "Synthetische Zelle" not in rendered_map


def test_map_is_centered_on_kaiserslautern():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 20)]
    rendered_map = create_mobility_map(snapshot).get_root().render()

    assert "49.4401" in rendered_map
    assert "7.7491" in rendered_map
    assert "Kaiserslautern" in rendered_map



def test_map_uses_openstreetmap_tiles_without_cartodb_warning():
    import warnings

    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 12)]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        rendered_map = create_mobility_map(snapshot).get_root().render()

    assert "tile.openstreetmap.org" in rendered_map
    assert not any("CartoDB tiles now require an API key" in str(item.message) for item in caught)



def test_day_and_evening_comparison_maps_use_the_same_geographic_extent():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    first_date = data["date"].iloc[0]
    day = data.loc[(data["date"] == first_date) & (data["hour"] == 12)]
    evening = data.loc[(data["date"] == first_date) & (data["hour"] == 20)]

    day_html = create_mobility_map(day).get_root().render()
    evening_html = create_mobility_map(evening).get_root().render()

    def bounds_configuration(rendered_html):
        return rendered_html.split("fitBounds(", 1)[1].split(");", 1)[0]

    assert bounds_configuration(day_html) == bounds_configuration(evening_html)



def test_external_map_popups_explain_60_minute_availability_and_nearest_stop():
    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[
        (data["date"] == data["date"].iloc[0]) & (data["hour"] == 12)
    ].copy()
    snapshot["nearest_stop_id"] = "STOP-42"
    snapshot["nearest_stop_name"] = "Hauptbahnhof"
    snapshot["distance_method"] = "straight_line"
    unavailable_index = snapshot.index[0]
    snapshot.loc[unavailable_index, "service_available"] = False
    snapshot.loc[unavailable_index, "waiting_time_min"] = float("nan")
    snapshot.loc[unavailable_index, "access_time_min"] = float("nan")

    rendered_map = create_mobility_map(snapshot, synthetic=False).get_root().render()

    assert "Hauptbahnhof" in rendered_map
    assert "STOP-42" in rendered_map
    assert "straight_line" in rendered_map
    assert "60-Minuten-Horizont" in rendered_map



def test_transition_map_has_all_four_requested_categories_and_unknown_state():
    cases = [
        ("Weiterhin erreichbar", "#238b57"),
        ("Neu betroffen", "#c74747"),
        ("Bereits betroffen", "#343a40"),
        ("Verbesserte Erreichbarkeit", "#2878b5"),
        ("Keine Daten", "#cbd2d9"),
    ]
    for label, expected_color in cases:
        row = pd.Series({"transition_status": label})
        assert _transition_color(row) == expected_color

    data = load_data(DEFAULT_SYNTHETIC_DATA_PATH)
    snapshot = data.loc[
        (data["date"] == data["date"].iloc[0]) & (data["hour"] == 12)
    ].head(5).copy()
    snapshot["transition_status"] = [
        "Weiterhin erreichbar",
        "Neu betroffen",
        "Bereits betroffen",
        "Verbesserte Erreichbarkeit",
        "Keine Daten",
    ]
    rendered_map = create_mobility_map(
        snapshot, synthetic=False, transition=True
    ).get_root().render()

    for label, color in cases:
        assert label in rendered_map
        assert color in rendered_map
