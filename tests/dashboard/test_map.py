"""Regressionstests für die Kartenfarben und Pop-ups des Dashboards."""

import pandas as pd

from dashboard.components.mobility_map import _status_color, create_mobility_map
from dashboard.utils.data_loader import load_data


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
    data = load_data()
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 23)]
    rendered_map = create_mobility_map(snapshot, synthetic=True).get_root().render()

    assert "Synthetische Zelle" in rendered_map
    assert "Kein Abfahrtangebot" in rendered_map
    assert "Wartezeit:" in rendered_map
    assert "Zugangszeit:" in rendered_map


def test_external_map_popups_do_not_call_cells_synthetic():
    data = load_data()
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 12)]
    rendered_map = create_mobility_map(snapshot, synthetic=False).get_root().render()

    assert "Bevölkerungszelle" in rendered_map
    assert "Synthetische Zelle" not in rendered_map


def test_map_is_centered_on_kaiserslautern():
    data = load_data()
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 20)]
    rendered_map = create_mobility_map(snapshot).get_root().render()

    assert "49.4401" in rendered_map
    assert "7.7491" in rendered_map
    assert "Kaiserslautern" in rendered_map



def test_map_uses_openstreetmap_tiles_without_cartodb_warning():
    import warnings

    data = load_data()
    snapshot = data.loc[(data["date"] == data["date"].iloc[0]) & (data["hour"] == 12)]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        rendered_map = create_mobility_map(snapshot).get_root().render()

    assert "tile.openstreetmap.org" in rendered_map
    assert not any("CartoDB tiles now require an API key" in str(item.message) for item in caught)
