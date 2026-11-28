"""Interaktive Erkundung der zeitlichen Veränderung im Mobilitätsatlas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.charts import render_charts
from dashboard.components.mobility_map import render_mobility_map
from dashboard.components.sidebar import render_atlas_filters
from dashboard.utils.metrics import comparison_by_cell, get_hourly_metrics


def render_mobility_atlas(data: pd.DataFrame, synthetic: bool = False) -> None:
    """Zeigt dieselben Wohngebiete mittags und zur ausgewählten Uhrzeit."""
    st.markdown("## Wo ist der Weg zum Bus schwierig?")
    st.markdown(
        '<p class="lr-section-intro">Wähle einen Tag und eine Uhrzeit. '
        'Die Karten zeigen, wie sich der Zugang zu passenden Busabfahrten verändert.</p>',
        unsafe_allow_html=True,
    )

    filters = render_atlas_filters(data)
    selected_date = str(filters["date"])
    selected_hour = int(filters["hour"])
    threshold = int(filters["threshold"])

    day_data = data.loc[data["date"].astype(str) == selected_date]
    available_hours = sorted(day_data["hour"].dropna().astype(int).unique().tolist())
    if not available_hours:
        st.info("Für diesen Tag liegen keine Stundenwerte vor.")
        return

    reference_hour = min(available_hours, key=lambda hour: abs(hour - 12))
    reference_data = day_data.loc[day_data["hour"] == reference_hour].copy()
    selected_data = day_data.loc[day_data["hour"] == selected_hour].copy()
    if reference_data.empty or selected_data.empty:
        st.warning("Für diese Auswahl fehlen Daten. Bitte wähle einen anderen Zeitpunkt.")
        return

    try:
        comparison = comparison_by_cell(reference_data, selected_data, threshold)
    except ValueError as exc:
        st.error(f"Die Wohngebiete lassen sich nicht sicher vergleichen: {exc}")
        return

    transition_map_data = selected_data.merge(
        comparison[["cell_id", "transition_status"]],
        on="cell_id",
        how="left",
        validate="one_to_one",
    )

    st.markdown(
        f"### {pd.to_datetime(selected_date).strftime('%A, %d. %B %Y')} · "
        f"{selected_hour:02d}:00 Uhr"
    )
    st.caption(
        f"Zeitlimit: {threshold} Minuten · Vergleich mit {reference_hour:02d}:00 Uhr. "
        "Beide Karten zeigen denselben geografischen Ausschnitt."
    )

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(f"#### {reference_hour:02d}:00 Uhr · Tagesreferenz")
        render_mobility_map(
            reference_data, threshold, map_key="atlas-reference", height=590,
            synthetic=synthetic,
        )
    with right:
        st.markdown(f"#### {selected_hour:02d}:00 Uhr · Veränderung")
        render_mobility_map(
            transition_map_data, threshold, map_key="atlas-transition", height=590,
            synthetic=synthetic, transition=True,
        )

    newly_affected = int(
        comparison.loc[
            comparison["transition_status"] == "Neu betroffen", "population"
        ].sum()
    )
    improved = int(
        comparison.loc[
            comparison["transition_status"] == "Verbesserte Erreichbarkeit", "population"
        ].sum()
    )
    if selected_hour == reference_hour:
        st.info(
            f"Du siehst gerade die Tagesreferenz um {reference_hour:02d}:00 Uhr. "
            "Wähle oben eine spätere Uhrzeit, um die Veränderung zu entdecken."
        )
    else:
        st.info(
            f"Seit {reference_hour:02d}:00 Uhr sind in Gebieten mit zuvor bestätigtem "
            f"Buszugang {newly_affected:,}".replace(",", ".")
            + " Einwohner neu betroffen. "
            + (
                f"Für {improved:,}".replace(",", ".")
                + " Einwohner hat sich der Zugang verbessert."
                if improved else "In anderen Gebieten ist keine Verbesserung ausgewiesen."
            )
        )

    st.caption(
        "Gemeint ist nur der Weg bis zum Einstieg: Fußweg plus Wartezeit bis zu einer "
        "planmäßigen Abfahrt. Die anschließende Busfahrt und tatsächliche Verspätungen "
        "sind nicht enthalten."
    )
    st.caption(
        "Die Datei enthält Zellmittelpunkte, keine verifizierten Polygonumrisse. "
        "Deshalb zeigen wir Punkte und erfinden keine Gebietsflächen."
    )

    hourly = get_hourly_metrics(data, selected_date, threshold)
    render_charts(
        hourly,
        comparison,
        after_dark=selected_hour != reference_hour,
        synthetic=synthetic,
        threshold=threshold,
    )
