"""Tests für die verständlichen Standardwerte des Mobilitätsatlas."""

import pytest

from dashboard.components.sidebar import (
    DEFAULT_ANALYSIS_DATE,
    DEFAULT_ANALYSIS_HOUR,
    choose_default_date,
    choose_default_hour,
    format_date_german,
)


def test_default_date_prefers_friday_release_date():
    assert choose_default_date(
        ["2026-11-28", "2026-11-27", "2026-11-29"]
    ) == DEFAULT_ANALYSIS_DATE


def test_default_date_falls_back_to_first_available_date():
    assert choose_default_date(["2026-11-28", "2026-11-29"]) == "2026-11-28"


def test_default_date_rejects_empty_choices():
    with pytest.raises(ValueError, match="keine Tage"):
        choose_default_date([])


def test_default_hour_prefers_23_when_available():
    assert choose_default_hour([8, 12, 20, 23]) == DEFAULT_ANALYSIS_HOUR


def test_default_hour_chooses_nearest_late_hour_when_23_is_missing():
    assert choose_default_hour([8, 12, 20]) == 20


def test_default_hour_rejects_empty_choices():
    with pytest.raises(ValueError, match="keine Uhrzeiten"):
        choose_default_hour([])


def test_date_format_is_german_independent_of_machine_locale():
    assert format_date_german("2026-11-27") == "Freitag, 27. November 2026"
