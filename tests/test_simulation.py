
"""Unit-Tests für hypothetische zusätzliche Busfahrten."""

import numpy as np
import pytest

from src.simulation import evaluate_candidate


def make_template():
    """Erstellt ein minimales Fahrtprofil für die Tests."""

    return {
        "trip_id": "T1",
        "route_id": "R1",
        "route_name": "Testlinie",
        "stop_ids": ["H1"],
        "offsets_seconds": np.array([0]),
        "first_stop_id": "H1",
        "last_stop_id": "H1",
    }


def test_additional_trip_improves_access():
    """Eine erreichbare Zusatzfahrt verbessert die Zugangszeit."""

    connections = {
        "H1": (
            np.array([0]),
            np.array([5.0]),
        )
    }

    metadata, mask, times = evaluate_candidate(
        make_template(),
        10,
        connections,
        np.array([40.0]),
        np.array([100]),
    )

    assert metadata["newly_reached_population"] == 100
    assert mask[0]
    assert times[0] == pytest.approx(10)


def test_departure_before_arrival():
    """Eine nicht rechtzeitig erreichbare Abfahrt bringt keinen Nutzen."""

    connections = {
        "H1": (
            np.array([0]),
            np.array([15.0]),
        )
    }

    metadata, mask, times = evaluate_candidate(
        make_template(),
        10,
        connections,
        np.array([40.0]),
        np.array([100]),
    )

    assert metadata["newly_reached_population"] == 0
    assert not mask[0]
    assert times[0] == 40


def test_no_worsening():
    """Zusatzfahrten verschlechtern bestehende Zugangszeiten nicht."""

    connections = {
        "H1": (
            np.array([0]),
            np.array([2.0]),
        )
    }

    _, _, times = evaluate_candidate(
        make_template(),
        10,
        connections,
        np.array([5.0]),
        np.array([100]),
    )

    assert times[0] == 5


def test_already_reachable_not_counted_again():
    """Bereits erreichbare Einwohner werden nicht als neu erreicht gezählt."""

    connections = {
        "H1": (
            np.array([0]),
            np.array([2.0]),
        )
    }

    metadata, mask, _ = evaluate_candidate(
        make_template(),
        5,
        connections,
        np.array([20.0]),
        np.array([100]),
    )

    assert metadata["newly_reached_population"] == 0
    assert not mask[0]


def test_previous_unavailable_service():
    """Eine Zusatzfahrt kann bisher fehlenden Zugang ermöglichen."""

    connections = {
        "H1": (
            np.array([0]),
            np.array([5.0]),
        )
    }

    metadata, mask, times = evaluate_candidate(
        make_template(),
        15,
        connections,
        np.array([np.inf]),
        np.array([200]),
    )

    assert metadata["newly_reached_population"] == 200
    assert mask[0]
    assert times[0] == 15
