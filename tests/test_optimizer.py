
"""Unit-Tests für die bevölkerungsgewichtete Szenariooptimierung."""

import numpy as np

from src.optimizer import greedy_maximum_coverage


def test_best_weighted_candidate():
    """Das Szenario mit dem größten Bevölkerungsnutzen gewinnt."""

    population = np.array([100, 200, 500])

    masks = np.array([
        [True, True, False],
        [False, False, True],
    ])

    result = greedy_maximum_coverage(
        masks, population, 1
    )

    assert result == [(1, 500, 500)]


def test_no_double_counting():
    """Überlappende Bevölkerungszellen werden nur einmal gezählt."""

    population = np.array([100, 200, 300])

    masks = np.array([
        [True, True, False],
        [False, True, True],
    ])

    result = greedy_maximum_coverage(
        masks, population, 2
    )

    assert result == [
        (1, 500, 500),
        (0, 100, 600),
    ]


def test_zero_budget():
    """Ohne Zusatzfahrten bleibt die Auswahl leer."""

    population = np.array([100])
    masks = np.array([[True]])

    assert greedy_maximum_coverage(
        masks, population, 0
    ) == []


def test_no_positive_gain():
    """Szenarien ohne Nutzen werden nicht ausgewählt."""

    population = np.array([100, 200])

    masks = np.array([
        [False, False],
        [False, False],
    ])

    assert greedy_maximum_coverage(
        masks, population, 5
    ) == []


def test_duplicate_coverage():
    """Identische Abdeckungen erzeugen keinen doppelten Nutzen."""

    population = np.array([100, 200])

    masks = np.array([
        [True, True],
        [True, True],
    ])

    result = greedy_maximum_coverage(
        masks, population, 10
    )

    assert len(result) == 1
    assert result[0][2] == 300


def test_budget_constraint():
    """Die maximale Anzahl an Zusatzfahrten wird eingehalten."""

    population = np.array([100, 200, 300])

    masks = np.eye(3, dtype=bool)

    result = greedy_maximum_coverage(
        masks, population, 2
    )

    assert len(result) == 2
    assert result[-1][2] == 500


def test_cumulative_gain_is_monotonic():
    """Der kumulative Nutzen darf nicht abnehmen."""

    population = np.array([100, 200, 300, 400])

    masks = np.eye(4, dtype=bool)

    result = greedy_maximum_coverage(
        masks, population, 4
    )

    gains = [row[2] for row in result]

    assert gains == sorted(gains)
    assert gains[-1] == population.sum()
