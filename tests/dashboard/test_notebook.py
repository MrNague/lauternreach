"""Prüft die Übereinstimmung von Übersichtskarte und Bevölkerungskennzahlen."""

import pandas as pd
import pytest

from dashboard.components.notebook import access_points
from dashboard.utils.metrics import calculate_kpis


@pytest.mark.parametrize("limit", [15, 25, 30])
def test_map_matches_population(limit):
    sample = pd.DataFrame(
        {
            "cell_id": list("abcde"),
            "latitude": 49.44,
            "longitude": 7.75,
            "hour": 23,
            "population": [10, 20, 40, 80, 160],
            "service_available": [True, True, True, False, True],
            "walking_time_min": 5,
            "waiting_time_min": [10, 20, 25, None, None],
            "access_time_min": [15, 25, 30, None, None],
        },
        index=[1, 3, 5, 7, 9],
    )
    before = sample.copy()
    labels = access_points(sample, limit)["status_label"]
    metrics = calculate_kpis(sample, limit)
    totals = sample.population.reset_index(drop=True).groupby(labels).sum()
    assert totals.get("Erreichbar", 0) == metrics["reachable_population"]
    assert totals.get("Nicht erreichbar", 0) == metrics["affected_population"]
    assert totals["Keine Daten"] == metrics["missing_population"]
    pd.testing.assert_frame_equal(sample, before)
