"""Filter für Datum, Tageszeit, Analyseansicht und Zugangszeitgrenze."""

from __future__ import annotations

import pandas as pd
import streamlit as st


def render_sidebar(data: pd.DataFrame, synthetic: bool = True) -> dict[str, object]:
    """Zeigt nur Tage und Uhrzeiten an, für die tatsächlich Datensätze vorliegen."""
    st.sidebar.title("Analysefilter")
    st.sidebar.caption("Alle Ansichten werden aus denselben Filterwerten aktualisiert.")

    dates = sorted(data["date"].dropna().astype(str).unique().tolist())
    selected_date = st.sidebar.selectbox(
        "Analysierter Tag",
        dates,
        format_func=lambda value: pd.to_datetime(value).strftime("%d.%m.%Y"),
    )
    day_data = data.loc[data["date"].astype(str) == selected_date]
    hours = sorted(day_data["hour"].dropna().astype(int).unique().tolist())
    if not hours:
        raise ValueError("Für den ausgewählten Tag gibt es keine gültigen Uhrzeiten.")

    quick_targets = {"Morgen": 8, "Mittag": 12, "Abend": 20, "Nacht": 23}
    quick_label = st.sidebar.selectbox("Schnellwahl", list(quick_targets), index=3)
    target_hour = min(hours, key=lambda value: abs(value - quick_targets[quick_label]))

    previous_date = st.session_state.get("_dashboard_date")
    previous_quick = st.session_state.get("_dashboard_quick")
    current_hour = st.session_state.get("dashboard_hour")
    if (
        previous_date != selected_date
        or previous_quick != quick_label
        or current_hour not in hours
    ):
        st.session_state["dashboard_hour"] = target_hour
    st.session_state["_dashboard_date"] = selected_date
    st.session_state["_dashboard_quick"] = quick_label

    selected_hour = st.sidebar.select_slider(
        "Uhrzeit",
        options=hours,
        format_func=lambda value: f"{value:02d}:00 Uhr",
        key="dashboard_hour",
    )

    threshold = st.sidebar.radio(
        "Maximal akzeptierte Zugangszeit",
        options=[15, 25, 40],
        index=1,
        format_func=lambda value: f"{value} Minuten",
    )
    mode = st.sidebar.radio(
        "Ansicht",
        options=["Tagesanalyse", "Day & After Dark"],
        index=1,
    )

    st.sidebar.divider()
    if synthetic:
        st.sidebar.caption(
            "Hinweis: Die angezeigten Werte sind synthetische Testdaten und dienen nur der UI-Entwicklung."
        )
    else:
        st.sidebar.caption("Echte Parquet-Analyse · 27.–29.11.2026 · Luftlinienentfernung (erste Version).")
    return {
        "date": selected_date,
        "hour": int(selected_hour),
        "threshold": int(threshold),
        "mode": mode,
    }
