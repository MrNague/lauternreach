"""Tests für die Sensitivitätsansicht der Methodik."""

import pandas as pd

from dashboard.components.methodology import build_threshold_sensitivity


def test_threshold_sensitivity_uses_existing_kpi_calculation():
    rows = []
    for day, hour, access_times in [
        ("2026-11-27", 12, [10.0, 20.0, 35.0]),
        ("2026-11-27", 23, [20.0, 30.0, 45.0]),
    ]:
        for index, access_time in enumerate(access_times):
            rows.append(
                {
                    "cell_id": f"CELL-{index}",
                    "date": day,
                    "hour": hour,
                    "population": 100,
                    "service_available": True,
                    "access_time_min": access_time,
                }
            )

    result = build_threshold_sensitivity(pd.DataFrame(rows))
    observed = result.set_index(["Zeitpunkt", "Zeitlimit"])["Betroffene Einwohner"]

    assert observed.loc[("Freitag · 12 Uhr", "15 Minuten")] == 200
    assert observed.loc[("Freitag · 12 Uhr", "25 Minuten")] == 100
    assert observed.loc[("Freitag · 12 Uhr", "40 Minuten")] == 0
    assert observed.loc[("Freitag · 23 Uhr", "15 Minuten")] == 300
    assert observed.loc[("Freitag · 23 Uhr", "25 Minuten")] == 200
    assert observed.loc[("Freitag · 23 Uhr", "40 Minuten")] == 100


def test_threshold_sensitivity_returns_empty_when_friday_snapshots_are_missing():
    data = pd.DataFrame(
        {
            "cell_id": ["CELL-A"],
            "date": ["2026-11-28"],
            "hour": [12],
            "population": [100],
            "service_available": [True],
            "access_time_min": [10.0],
        }
    )

    assert build_threshold_sensitivity(data).empty
