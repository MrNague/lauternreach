"""Prominente, datengetriebene After-Dark-Kernaussagen für das November-Release."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.utils.metrics import calculate_kpis


FRIDAY = "2026-11-27"
SUNDAY = "2026-11-29"
HIGHLIGHT_THRESHOLD_MIN = 25


def _snapshot(data: pd.DataFrame, day: str, hour: int) -> dict[str, int | float]:
    selected = data.loc[
        (data["date"].astype(str) == day) & (data["hour"] == hour)
    ]
    if selected.empty:
        raise ValueError(f"Für {day} um {hour:02d}:00 Uhr liegen keine Daten vor.")
    return calculate_kpis(selected, HIGHLIGHT_THRESHOLD_MIN)


def calculate_release_highlights(data: pd.DataFrame) -> dict[str, dict[str, int | float]]:
    """Berechnet die drei freigegebenen Vergleichszeitpunkte dynamisch aus den Daten."""
    return {
        "friday_noon": _snapshot(data, FRIDAY, 12),
        "friday_evening": _snapshot(data, FRIDAY, 23),
        "sunday_morning": _snapshot(data, SUNDAY, 8),
    }


def render_release_highlights(data: pd.DataFrame, synthetic: bool = False) -> None:
    """Stellt Freitagabend und Sonntagmorgen vor den interaktiven Detailansichten heraus."""
    if synthetic:
        return

    try:
        highlights = calculate_release_highlights(data)
    except ValueError as exc:
        st.warning(f"Die After-Dark-Kernaussage ist noch nicht vollständig verfügbar: {exc}")
        return

    noon = int(highlights["friday_noon"]["affected_population"])
    friday_night = int(highlights["friday_evening"]["affected_population"])
    sunday_morning = int(highlights["sunday_morning"]["affected_population"])
    increase = friday_night - noon
    multiple = friday_night / noon if noon else float("nan")

    st.markdown("## After Dark: Was sich beim Buszugang verändert")
    st.caption(
        "Drei Zeitpunkte aus dem Analyse-Release · fester Vergleichsgrenzwert: 25 Minuten"
    )

    first, second, third = st.columns(3, gap="medium")
    with first:
        st.metric(
            "Freitag · 12:00 Uhr",
            f"{noon:,}".replace(",", "."),
            help="Einwohner, deren Zugang zum Busangebot zu diesem Zeitpunkt nicht innerhalb von 25 Minuten bestätigt ist.",
        )
        st.caption("Nicht innerhalb von 25 Min. erreichbar")
    with second:
        st.metric(
            "Freitag · 23:00 Uhr",
            f"{friday_night:,}".replace(",", "."),
            delta=f"+{increase:,}".replace(",", ".") + " gegenüber 12 Uhr",
            delta_color="inverse",
            help="Berechnet aus der Zahl der Einwohner mit Zugangszeit über 25 Minuten oder ohne geeignetes Abfahrtangebot.",
        )
        st.caption(
            f"{multiple:.1f}× so viele wie am Freitagmittag".replace(".", ",")
            if pd.notna(multiple)
            else "Vergleich zum Freitagmittag"
        )
    with third:
        st.metric(
            "Sonntag · 08:00 Uhr",
            f"{sunday_morning:,}".replace(",", "."),
            help="Einwohner, deren Zugang zum Busangebot am Sonntagmorgen nicht innerhalb von 25 Minuten bestätigt ist.",
        )
        st.caption("Nicht innerhalb von 25 Min. erreichbar")

    st.markdown(
        f"**Am Freitag steigt die Zahl von {_format_count(noon)} um 12 Uhr "
        f"auf {_format_count(friday_night)} um 23 Uhr – ein Plus von "
        f"{_format_count(increase)} Einwohnern.** Am Sonntagmorgen um 8 Uhr "
        f"sind {_format_count(sunday_morning)} Einwohner betroffen."
    )
    st.caption(
        "Als betroffen zählen Zellen mit mehr als 25 Minuten Zugangszeit sowie Zellen "
        "ohne geeignetes Abfahrtangebot. Bei service_available = False gibt es innerhalb "
        "des Analysehorizonts von 60 Minuten und des maximalen Gehbereichs keine passende "
        "Busabfahrt. Fehlende Zugangszeiten (NaN) werden nicht als 0 Minuten behandelt."
    )


def _format_count(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")
