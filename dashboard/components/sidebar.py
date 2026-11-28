"""Leicht verständliche Filter für die Erkundung im Mobilitätsatlas."""

from __future__ import annotations

import pandas as pd
import streamlit as st


DEFAULT_ANALYSIS_DATE = "2026-11-27"
DEFAULT_ANALYSIS_HOUR = 23


def choose_default_date(dates: list[str]) -> str:
    """Bevorzugt den Freitags-Datensatz des Releases, falls vorhanden."""
    if not dates:
        raise ValueError("Für die Analyse sind keine Tage verfügbar.")
    return DEFAULT_ANALYSIS_DATE if DEFAULT_ANALYSIS_DATE in dates else dates[0]


def choose_default_hour(hours: list[int], preferred: int = DEFAULT_ANALYSIS_HOUR) -> int:
    """Wählt 23 Uhr, sonst die zeitlich nächstgelegene verfügbare Stunde."""
    if not hours:
        raise ValueError("Für den ausgewählten Tag sind keine Uhrzeiten verfügbar.")
    return preferred if preferred in hours else min(hours, key=lambda hour: abs(hour - preferred))


def format_date_german(value: str) -> str:
    """Formatiert Datum und Wochentag unabhängig von der System-Locale auf Deutsch."""
    parsed = pd.to_datetime(value)
    weekdays = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
    months = (
        "Januar", "Februar", "März", "April", "Mai", "Juni",
        "Juli", "August", "September", "Oktober", "November", "Dezember",
    )
    return (
        f"{weekdays[parsed.weekday()]}, {parsed.day:02d}. "
        f"{months[parsed.month - 1]} {parsed.year}"
    )


def render_atlas_filters(data: pd.DataFrame) -> dict[str, object]:
    """Zeigt Datum, Tageszeit und Zeitgrenze direkt über dem Atlas."""
    dates = sorted(data["date"].dropna().astype(str).unique().tolist())
    default_date = choose_default_date(dates)

    st.markdown("### Was möchtest du erkunden?")
    with st.container(border=True):
        date_column, period_column, hour_column, threshold_column = st.columns(
            [1.25, 1, 1.5, 1.1], gap="medium"
        )
        with date_column:
            selected_date = st.selectbox(
                "Tag",
                dates,
                index=dates.index(default_date),
                format_func=format_date_german,
                key="atlas_date",
            )

        day_data = data.loc[data["date"].astype(str) == selected_date]
        hours = sorted(day_data["hour"].dropna().astype(int).unique().tolist())
        if not hours:
            raise ValueError("Für den ausgewählten Tag gibt es keine gültigen Uhrzeiten.")

        quick_targets = {
            "Morgen": 8,
            "Mittag": 12,
            "Abend": 20,
            "Später Abend": 23,
        }
        with period_column:
            period = st.selectbox(
                "Tageszeit",
                list(quick_targets),
                index=3,
                key="atlas_period",
            )
        target_hour = choose_default_hour(hours, quick_targets[period])

        previous_date = st.session_state.get("_atlas_previous_date")
        previous_period = st.session_state.get("_atlas_previous_period")
        current_hour = st.session_state.get("atlas_hour")
        if (
            previous_date != selected_date
            or previous_period != period
            or current_hour not in hours
        ):
            st.session_state["atlas_hour"] = target_hour
        st.session_state["_atlas_previous_date"] = selected_date
        st.session_state["_atlas_previous_period"] = period

        with hour_column:
            selected_hour = st.select_slider(
                "Uhrzeit",
                options=hours,
                format_func=lambda value: f"{value:02d}:00 Uhr",
                key="atlas_hour",
            )
        with threshold_column:
            threshold = st.radio(
                "Zeitlimit",
                [15, 25, 40],
                index=1,
                horizontal=True,
                format_func=lambda value: f"{value} Min.",
                key="atlas_threshold",
            )

    return {
        "date": selected_date,
        "hour": int(selected_hour),
        "threshold": int(threshold),
    }


# Backwards-compatible name for any existing dashboard imports.
render_sidebar = render_atlas_filters
