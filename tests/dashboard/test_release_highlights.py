"""Tests für die prominent dargestellten After-Dark-Kernaussagen."""

import pandas as pd

from dashboard.components.release_highlights import calculate_release_highlights


def test_release_highlights_match_the_teammates_three_reference_findings():
    populations = {"CELL-A": 1858, "CELL-B": 14991, "CELL-C": 4471}
    records = []
    scenarios = [
        ("2026-11-27", 12, {"CELL-A"}),
        ("2026-11-27", 23, {"CELL-A", "CELL-B"}),
        ("2026-11-29", 8, {"CELL-A", "CELL-B", "CELL-C"}),
    ]
    for day, hour, unavailable_cells in scenarios:
        for cell_id, population in populations.items():
            unavailable = cell_id in unavailable_cells
            records.append(
                {
                    "cell_id": cell_id,
                    "population": population,
                    "date": day,
                    "hour": hour,
                    "service_available": not unavailable,
                    "access_time_min": float("nan") if unavailable else 20.0,
                }
            )

    highlights = calculate_release_highlights(pd.DataFrame(records))

    assert highlights["friday_noon"]["affected_population"] == 1_858
    assert highlights["friday_evening"]["affected_population"] == 16_849
    assert highlights["sunday_morning"]["affected_population"] == 21_320


def test_release_highlights_apply_the_fixed_25_minute_threshold():
    records = []
    for day, hour in [
        ("2026-11-27", 12),
        ("2026-11-27", 23),
        ("2026-11-29", 8),
    ]:
        records.extend(
            [
                {
                    "cell_id": "CELL-A",
                    "population": 100,
                    "date": day,
                    "hour": hour,
                    "service_available": True,
                    "access_time_min": 26.0,
                },
                {
                    "cell_id": "CELL-B",
                    "population": 200,
                    "date": day,
                    "hour": hour,
                    "service_available": True,
                    "access_time_min": 25.0,
                },
            ]
        )

    highlights = calculate_release_highlights(pd.DataFrame(records))

    assert highlights["friday_noon"]["affected_population"] == 100
    assert highlights["friday_evening"]["affected_population"] == 100
    assert highlights["sunday_morning"]["affected_population"] == 100


def test_newly_affected_population_is_cell_transition_not_net_population_change():
    populations = {
        "NEW-A": 10_000,
        "NEW-B": 5_129,
        "STILL": 500,
        "ALREADY": 900,
        "IMPROVED": 7_000,
        "UNKNOWN": 42,
    }
    noon_states = {
        "NEW-A": (True, 20.0),
        "NEW-B": (True, 25.0),
        "STILL": (True, 15.0),
        "ALREADY": (True, 35.0),
        "IMPROVED": (True, 35.0),
        "UNKNOWN": (True, float("nan")),
    }
    evening_states = {
        "NEW-A": (True, 31.0),
        "NEW-B": (False, float("nan")),
        "STILL": (True, 15.0),
        "ALREADY": (True, 45.0),
        "IMPROVED": (True, 20.0),
        "UNKNOWN": (True, float("nan")),
    }

    records = []
    for day, hour, states in [
        ("2026-11-27", 12, noon_states),
        ("2026-11-27", 23, evening_states),
        ("2026-11-29", 8, evening_states),
    ]:
        for cell_id, population in populations.items():
            service_available, access_time = states[cell_id]
            records.append(
                {
                    "cell_id": cell_id,
                    "population": population,
                    "date": day,
                    "hour": hour,
                    "service_available": service_available,
                    "access_time_min": access_time,
                }
            )

    highlights = calculate_release_highlights(pd.DataFrame(records))

    assert highlights["friday_newly_affected_population"] == 15_129
    # Improvements elsewhere mean the net increase is smaller than the people
    # who individually move from reachable to affected.
    aggregate_net_change = (
        highlights["friday_evening"]["affected_population"]
        - highlights["friday_noon"]["affected_population"]
    )
    assert aggregate_net_change != 15_129
    assert highlights["friday_transition_population"]["Neu betroffen"] == 15_129
    assert highlights["friday_transition_population"]["Verbesserte Erreichbarkeit"] == 7_000
