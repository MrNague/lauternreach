"""Datengetriebene Kernaussage zum Buszugang am Tag und am Abend."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.utils.metrics import calculate_kpis, comparison_by_cell


FRIDAY = "2026-11-27"
SUNDAY = "2026-11-29"
HIGHLIGHT_THRESHOLD_MIN = 25


def _format_count(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")


def _format_percent(value: float | int) -> str:
    return f"{float(value):.2f}".replace(".", ",") + " %"


def _snapshot(data: pd.DataFrame, day: str, hour: int) -> dict[str, int | float]:
    selected = data.loc[
        (data["date"].astype(str) == day) & (data["hour"] == hour)
    ]
    if selected.empty:
        raise ValueError(f"Für {day} um {hour:02d}:00 Uhr liegen keine Daten vor.")
    return calculate_kpis(selected, HIGHLIGHT_THRESHOLD_MIN)


def _friday_transition(data: pd.DataFrame) -> pd.DataFrame:
    noon = data.loc[
        (data["date"].astype(str) == FRIDAY) & (data["hour"] == 12)
    ].copy()
    evening = data.loc[
        (data["date"].astype(str) == FRIDAY) & (data["hour"] == 23)
    ].copy()
    if noon.empty or evening.empty:
        raise ValueError("Für den Freitagsvergleich müssen 12:00 und 23:00 Uhr vorliegen.")
    return comparison_by_cell(noon, evening, HIGHLIGHT_THRESHOLD_MIN)


def calculate_release_highlights(data: pd.DataFrame) -> dict[str, object]:
    """Berechnet die Präsentationskennzahlen unverändert aus den Analyseergebnissen."""
    transitions = _friday_transition(data)
    newly_affected = int(
        transitions.loc[
            transitions["transition_status"] == "Neu betroffen", "population"
        ].sum()
    )
    transition_population = (
        transitions.groupby("transition_status", observed=True)["population"]
        .sum()
        .astype(int)
        .to_dict()
    )
    return {
        "friday_noon": _snapshot(data, FRIDAY, 12),
        "friday_evening": _snapshot(data, FRIDAY, 23),
        "sunday_morning": _snapshot(data, SUNDAY, 8),
        "friday_newly_affected_population": newly_affected,
        "friday_transition_population": transition_population,
        "friday_transitions": transitions,
    }


def render_release_highlights(
    data: pd.DataFrame, synthetic: bool = False
) -> dict[str, object] | None:
    """Zeigt eine klare Hauptaussage und vier verständliche Vergleichswerte."""
    if synthetic:
        st.error("Für die Präsentation werden keine synthetischen Ergebnisse angezeigt.")
        return None

    try:
        highlights = calculate_release_highlights(data)
    except ValueError as exc:
        st.warning(f"Die zentrale Auswertung ist nicht vollständig verfügbar: {exc}")
        return None

    noon = highlights["friday_noon"]
    evening = highlights["friday_evening"]
    sunday = highlights["sunday_morning"]
    newly_affected = int(highlights["friday_newly_affected_population"])
    total_population = int(evening["total_population"])
    affected_share = (
        int(evening["affected_population"]) / total_population * 100
        if total_population else 0.0
    )

    reachable_share = float(evening["accessibility_pct"])
    affected_count = int(evening["affected_population"])
    reachable_count = int(evening["reachable_population"])
    missing_count = int(evening["missing_population"])
    missing_share = (
        missing_count / total_population * 100 if total_population else 0.0
    )
    missing_segment = (
        f'<div class="lr-hero-bar-unknown" style="width:{missing_share:.4f}%"></div>'
        if missing_count else ""
    )
    missing_legend = (
        f'<span>{_format_percent(missing_share)} · {_format_count(missing_count)} ohne verlässliche Angaben</span>'
        if missing_count else ""
    )
    st.markdown(
        f"""
        <section class="lr-hero" aria-label="Zentrale Erkenntnis">
          <div class="lr-hero-kicker">Freitag, 27. November · 23:00 Uhr · Zeitlimit 25 Minuten</div>
          <div class="lr-hero-headline">Rund jeder Fünfte.</div>
          <div class="lr-hero-number">{_format_count(affected_count)}</div>
          <div class="lr-hero-copy">
            Einwohner erreichen nach unserem Modell am späten Freitagabend
            keine passende Busabfahrt innerhalb von 25 Minuten.
          </div>
          <div class="lr-hero-note">
            Das sind {affected_share:.1f} % der analysierten Bevölkerung.
            { _format_count(newly_affected) } Einwohner sind seit Mittag neu betroffen.
            Gemeint ist der Weg bis zum Einstieg in den Bus – nicht die gesamte Fahrt bis zum Ziel.
          </div>
          <div class="lr-hero-bar" role="img"
               aria-label="{reachable_share:.1f} Prozent erreichbar, {affected_share:.1f} Prozent nicht erreichbar">
            <div class="lr-hero-bar-reachable" style="width:{reachable_share:.4f}%"></div>
            <div class="lr-hero-bar-affected" style="width:{affected_share:.4f}%"></div>
            {missing_segment}
          </div>
          <div class="lr-hero-bar-labels">
            <span>{_format_percent(reachable_share)} · {_format_count(reachable_count)} erreichen einen Bus</span>
            <span>{_format_percent(affected_share)} · {_format_count(affected_count)} erreichen keinen Bus rechtzeitig</span>
            {missing_legend}
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    first, second, third, fourth = st.columns(4, gap="medium")
    with first:
        st.metric(
            "Mittag · 12:00 Uhr",
            _format_percent(noon["accessibility_pct"]),
            help="Anteil der analysierten Einwohner, die innerhalb von 25 Minuten eine passende Busabfahrt erreichen.",
        )
        st.caption("Können mittags rechtzeitig einen Bus erreichen")
    with second:
        st.metric(
            "Später Abend · 23:00 Uhr",
            _format_percent(evening["accessibility_pct"]),
            help="Anteil der analysierten Einwohner, die um 23 Uhr innerhalb von 25 Minuten eine passende Busabfahrt erreichen.",
        )
        st.caption("Können abends rechtzeitig einen Bus erreichen")
    with third:
        st.metric(
            "Neu betroffen seit 12 Uhr",
            _format_count(newly_affected),
            help="Einwohner in Gebieten, die mittags noch innerhalb von 25 Minuten erreichbar waren und es um 23 Uhr nicht mehr sind.",
            delta="verlieren den Zugang",
            delta_color="inverse",
        )
        st.caption("Menschen, für die sich der Zugang verschlechtert")
    with fourth:
        st.metric(
            "Sonntag · 08:00 Uhr",
            _format_count(int(sunday["affected_population"])),
            help="Einwohner, die am Sonntag um 8 Uhr keine passende Abfahrt innerhalb von 25 Minuten erreichen.",
        )
        st.caption("Können sonntagmorgens keinen Bus rechtzeitig erreichen")

    st.caption(
        "Die Zahl am Abend (20.735) umfasst alle zu diesem Zeitpunkt Betroffenen. "
        "Die 18.195 neu Betroffenen sind nur diejenigen, deren Gebiet sich seit Mittag "
        "verschlechtert hat. Verbesserungen in anderen Gebieten werden getrennt gezählt."
    )
    return highlights
