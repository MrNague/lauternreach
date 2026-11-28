"""Tests für die filterabhängige Kernaussage des Dashboards."""

from dashboard.components.story_insight import (
    build_everyday_explanation,
    build_story_insight,
)


def _metrics(
    accessibility_pct: float,
    *,
    total: int = 1000,
    known: int = 950,
    reachable: int = 600,
    affected: int = 350,
    additional: int = 120,
) -> dict[str, float | int]:
    return {
        "total_population": total,
        "known_population": known,
        "reachable_population": reachable,
        "affected_population": affected,
        "accessibility_pct": accessibility_pct,
        "additional_affected_population": additional,
    }


def test_day_and_after_dark_insight_explains_drop_and_newly_affected_people():
    headline, detail = build_story_insight(
        current=_metrics(48.0, additional=120),
        reference=_metrics(65.0),
        selected_hour=23,
        reference_hour=12,
        threshold=25,
        after_dark=True,
        synthetic=True,
    )

    assert "Synthetisches Beispielszenario" in headline
    assert "sinkt um 17,0 Prozentpunkte" in headline
    assert "12:00 Uhr: 65,0 %" in detail
    assert "23:00 Uhr: 48,0 %" in detail
    assert "120 Einwohner" in detail
    assert "Datenabdeckung zur ausgewählten Uhrzeit: 95,0 %" in detail


def test_snapshot_insight_summarizes_reachability_and_coverage():
    headline, detail = build_story_insight(
        current=_metrics(60.0),
        reference=_metrics(65.0),
        selected_hour=20,
        reference_hour=12,
        threshold=25,
        after_dark=False,
        synthetic=False,
    )

    assert "Ausgewählter Datensatz" in headline
    assert "20:00 Uhr" in headline
    assert "60,0 %" in headline
    assert "600 von 1.000" in detail
    assert "350 gelten als betroffen" in detail
    assert "Datenabdeckung: 95,0 %" in detail


def test_selecting_reference_hour_explains_that_no_time_comparison_is_shown():
    headline, detail = build_story_insight(
        current=_metrics(65.0),
        reference=_metrics(65.0),
        selected_hour=12,
        reference_hour=12,
        threshold=25,
        after_dark=True,
        synthetic=True,
    )

    assert "zugleich die Tagesreferenz" in headline
    assert "Wähle eine andere Uhrzeit" in detail


def test_improving_accessibility_is_described_as_an_increase_in_percentage_points():
    headline, _ = build_story_insight(
        current=_metrics(70.0),
        reference=_metrics(65.0),
        selected_hour=20,
        reference_hour=12,
        threshold=25,
        after_dark=True,
        synthetic=False,
    )

    assert "steigt um 5,0 Prozentpunkte" in headline


def test_unchanged_accessibility_is_described_without_claiming_an_increase_or_drop():
    headline, _ = build_story_insight(
        current=_metrics(65.02),
        reference=_metrics(65.0),
        selected_hour=20,
        reference_hour=12,
        threshold=25,
        after_dark=True,
        synthetic=False,
    )

    assert "bleibt nahezu unverändert" in headline



def test_everyday_explanation_translates_evening_drop_without_overclaiming():
    message, caveat = build_everyday_explanation(
        current=_metrics(59.5, additional=3712),
        reference=_metrics(85.4),
        selected_hour=20,
        reference_hour=12,
        threshold=25,
        after_dark=True,
        synthetic=True,
    )

    assert "synthetischen Beispielszenario" in message
    assert "3.712 Einwohnern" in message
    assert "25-Minuten-Grenze" in message
    assert "Fußweg plus Wartezeit" in caveat
    assert "anschließende Fahrt" in caveat


def test_everyday_explanation_for_single_snapshot_uses_plain_language():
    message, caveat = build_everyday_explanation(
        current=_metrics(59.5),
        reference=_metrics(85.4),
        selected_hour=20,
        reference_hour=12,
        threshold=25,
        after_dark=False,
        synthetic=False,
    )

    assert "Wenn du um 20:00 Uhr losmöchtest" in message
    assert "59,5 %" in message
    assert "Im ausgewählten Datensatz" not in message
    assert "bis zum Einstieg" in caveat


def test_everyday_explanation_guides_user_when_day_reference_is_selected():
    message, _ = build_everyday_explanation(
        current=_metrics(85.4),
        reference=_metrics(85.4),
        selected_hour=12,
        reference_hour=12,
        threshold=25,
        after_dark=True,
        synthetic=True,
    )

    assert "Tagesreferenz um 12:00 Uhr" in message
    assert "Wähle eine andere Uhrzeit" in message
