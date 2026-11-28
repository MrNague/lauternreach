
"""Unit-Tests für die zeitabhängige Erreichbarkeitsberechnung."""

import numpy as np
import pytest

from src.accessibility import calculate_access


def test_direct_departure():
    """Eine erreichbare Abfahrt wird korrekt ausgewählt."""

    candidates = (
        np.array([0]),
        np.array([5.0]),
    )

    departures = [
        np.array([600]),
    ]

    walk, wait, access, stop = calculate_access(
        0, candidates, departures
    )

    assert walk == pytest.approx(5)
    assert wait == pytest.approx(5)
    assert access == pytest.approx(10)
    assert stop == 0


def test_missed_departure():
    """Eine Abfahrt vor der Ankunft wird übersprungen."""

    candidates = (
        np.array([0]),
        np.array([5.0]),
    )

    departures = [
        np.array([120, 900]),
    ]

    _, _, access, _ = calculate_access(
        0, candidates, departures
    )

    assert access == pytest.approx(15)


def test_farther_stop_is_faster():
    """Der nächste Haltepunkt ist nicht immer optimal."""

    candidates = (
        np.array([0, 1]),
        np.array([3.0, 8.0]),
    )

    departures = [
        np.array([1800]),
        np.array([600]),
    ]

    _, _, access, stop = calculate_access(
        0, candidates, departures
    )

    assert access == pytest.approx(10)
    assert stop == 1


def test_no_departures():
    """Fehlende Abfahrten werden korrekt gekennzeichnet."""

    candidates = (
        np.array([0]),
        np.array([5.0]),
    )

    departures = [
        np.array([], dtype=int),
    ]

    walk, wait, access, stop = calculate_access(
        0, candidates, departures
    )

    assert np.isnan(walk)
    assert np.isnan(wait)
    assert np.isnan(access)
    assert stop is None


def test_no_candidate_stops():
    """Eine Zelle ohne Haltepunkte bleibt nicht erreichbar."""

    candidates = (
        np.array([], dtype=int),
        np.array([], dtype=float),
    )

    _, _, access, stop = calculate_access(
        0, candidates, []
    )

    assert np.isnan(access)
    assert stop is None


def test_exact_arrival():
    """Eine Abfahrt zum Ankunftszeitpunkt ist erreichbar."""

    candidates = (
        np.array([0]),
        np.array([5.0]),
    )

    departures = [
        np.array([300]),
    ]

    walk, wait, access, _ = calculate_access(
        0, candidates, departures
    )

    assert walk == pytest.approx(5)
    assert wait == pytest.approx(0)
    assert access == pytest.approx(5)


def test_access_horizon():
    """Abfahrten außerhalb von 60 Minuten werden verworfen."""

    candidates = (
        np.array([0]),
        np.array([5.0]),
    )

    departures = [
        np.array([3660]),
    ]

    _, _, access, stop = calculate_access(
        0, candidates, departures
    )

    assert np.isnan(access)
    assert stop is None


def test_exact_horizon():
    """Eine Zugangszeit von genau 60 Minuten ist gültig."""

    candidates = (
        np.array([0]),
        np.array([5.0]),
    )

    departures = [
        np.array([3600]),
    ]

    _, _, access, stop = calculate_access(
        0, candidates, departures
    )

    assert access == pytest.approx(60)
    assert stop == 0


def test_departure_after_midnight():
    """Abfahrten nach Mitternacht werden berücksichtigt."""

    candidates = (
        np.array([0]),
        np.array([5.0]),
    )

    start = 23 * 3600 + 55 * 60

    departures = [
        np.array([24 * 3600 + 10 * 60]),
    ]

    _, _, access, stop = calculate_access(
        start, candidates, departures
    )

    assert access == pytest.approx(15)
    assert stop == 0
