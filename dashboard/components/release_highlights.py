"""Prominente, datengetriebene After-Dark-Kernaussagen für das November-Release."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.utils.metrics import calculate_kpis, comparison_by_cell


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
    """Berechnet Summen und Zellübergänge dynamisch aus den Analyseergebnissen."""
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


def render_release_highlights(data: pd.DataFrame, synthetic: bool = False) -> None:
    """Stellt den Verlust an Buszugang vor allen interaktiven Detailansichten heraus."""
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
    newly_affected = int(highlights["friday_newly_affected_population"])
    net_change = friday_night - noon
    multiple = friday_night / noon if noon else float("nan")

    st.markdown("## After Dark: Was sich beim Buszugang verändert")
    st.caption(
        "Freitag, 27. November · Zellweiser Vergleich von 12:00 bis 23:00 Uhr · "
        "fester Grenzwert: 25 Minuten"
    )
    st.markdown(
        f"""
        <div class="after-dark-hero" role="group" aria-label="Kernaussage der After-Dark-Analyse">
          <div class="after-dark-eyebrow">NEU BETROFFEN ZWISCHEN 12 UND 23 UHR</div>
          <div class="after-dark-number">{_format_count(newly_affected)}</div>
          <div class="after-dark-copy">
            Einwohner verlieren am Freitag den Zugang zu einer geeigneten Busabfahrt
            innerhalb von 25 Minuten.
          </div>
          <div class="after-dark-foot">
            Gezählt werden die Einwohner der Zellen, die mittags noch erreichbar sind
            und um 23 Uhr nicht mehr.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    first, second, third = st.columns(3, gap="medium")
    with first:
        st.metric(
            "Freitag · 12:00 Uhr",
            _format_count(noon),
            help="Einwohner, deren Zugang zum Busangebot zu diesem Zeitpunkt nicht innerhalb von 25 Minuten bestätigt ist.",
        )
        st.caption("Bereits nicht innerhalb von 25 Min. erreichbar")
    with second:
        st.metric(
            "Freitag · 23:00 Uhr",
            _format_count(friday_night),
            delta=(f"{net_change:+,}".replace(",", ".") + " Saldo seit 12 Uhr"),
            delta_color="inverse",
            help="Gesamtzahl der um 23 Uhr Betroffenen. Der Saldo unterscheidet sich von den neu betroffenen Einwohnern, weil sich auch Erreichbarkeit verbessern kann.",
        )
        st.caption(
            f"{multiple:.1f}× so viele insgesamt wie am Freitagmittag".replace(".", ",")
            if pd.notna(multiple)
            else "Gesamtzahl im Vergleich zum Freitagmittag"
        )
    with third:
        st.metric(
            "Sonntag · 08:00 Uhr",
            _format_count(sunday_morning),
            help="Einwohner, deren Zugang zum Busangebot am Sonntagmorgen nicht innerhalb von 25 Minuten bestätigt ist.",
        )
        st.caption("Nicht innerhalb von 25 Min. erreichbar")

    st.caption(
        "Wichtig: Die Zahl der neu Betroffenen ist eine Zell-zu-Zell-Übergangszahl. "
        f"Der reine Saldo der Gesamtbetroffenheit beträgt {_format_count(net_change)} Einwohner "
        "und ist nicht dasselbe wie die Zahl der Menschen, die den Zugang verlieren."
    )
    st.caption(
        "Als betroffen zählen Zellen mit mehr als 25 Minuten Zugangszeit sowie Zellen "
        "ohne geeignetes Abfahrtangebot. Bei service_available = False gibt es innerhalb "
        "des Analysehorizonts von 60 Minuten und des maximalen Gehbereichs keine passende "
        "Busabfahrt. Fehlende Zugangszeiten (NaN) bleiben unbekannt und werden nicht als "
        "0 Minuten behandelt."
    )


def _format_count(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")
