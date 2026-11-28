"""Zurückhaltende Diagramme, die Veränderungen im Alltag verständlich machen."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st


INK = "#102B40"
BLUE = "#286C9F"
GREEN = "#398778"
AMBER = "#D9AA53"
RED = "#C65C4C"


def _layout(figure, height: int = 320):
    figure.update_layout(
        height=height,
        margin={"l": 8, "r": 16, "t": 28, "b": 12},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": INK, "size": 12},
        legend_title_text="",
        hoverlabel={"bgcolor": "#FFFFFF", "font": {"color": INK}},
    )
    figure.update_xaxes(showgrid=False, linecolor="#D8E1E9")
    figure.update_yaxes(gridcolor="#E4EAF0", zeroline=False)
    return figure


def render_charts(
    hourly: pd.DataFrame,
    comparison: pd.DataFrame,
    after_dark: bool,
    synthetic: bool = False,
    threshold: int = 25,
) -> None:
    """Zeigt den Tagesverlauf und – falls möglich – die Veränderung seit Mittag."""
    if hourly.empty:
        st.info("Für diesen Tag liegen keine Stundenwerte vor.")
        return

    st.markdown("### Wann erreichen die meisten Menschen einen Bus?")
    st.caption(
        f"Anteil der Bevölkerung mit einer passenden Busabfahrt innerhalb von {threshold} Minuten."
    )
    line = px.line(
        hourly,
        x="hour",
        y="accessibility_pct",
        markers=True,
        labels={
            "hour": "Uhrzeit",
            "accessibility_pct": "Menschen mit erreichbarer Busabfahrt",
        },
    )
    line.update_traces(
        line={"color": BLUE, "width": 3},
        marker={"size": 7, "color": BLUE},
    )
    line.update_layout(
        yaxis={"range": [0, 100], "ticksuffix": "%"},
        xaxis={"tickmode": "linear", "dtick": 2, "ticksuffix": " Uhr"},
        showlegend=False,
    )
    st.plotly_chart(_layout(line), use_container_width=True)

    st.markdown("### Wie viele Menschen erreichen keinen Bus rechtzeitig?")
    bars = px.bar(
        hourly,
        x="hour",
        y="affected_population",
        labels={
            "hour": "Uhrzeit",
            "affected_population": "Einwohner ohne passende Abfahrt im Zeitlimit",
        },
    )
    bars.update_traces(marker_color=AMBER, marker_line_width=0)
    bars.update_layout(
        xaxis={"tickmode": "linear", "dtick": 2, "ticksuffix": " Uhr"},
        showlegend=False,
    )
    st.plotly_chart(_layout(bars), use_container_width=True)

    if after_dark and not comparison.empty:
        status_order = [
            "Weiterhin erreichbar",
            "Neu betroffen",
            "Bereits betroffen",
            "Verbesserte Erreichbarkeit",
            "Keine Daten",
        ]
        status_colors = {
            "Weiterhin erreichbar": GREEN,
            "Neu betroffen": RED,
            "Bereits betroffen": "#536273",
            "Verbesserte Erreichbarkeit": BLUE,
            "Keine Daten": "#CBD5E1",
        }
        status = (
            comparison.groupby("transition_status", observed=True)["population"]
            .sum()
            .reindex(status_order, fill_value=0)
            .rename("Einwohner")
            .reset_index()
            .rename(columns={"transition_status": "Veränderung"})
        )
        st.markdown("### Was hat sich seit Mittag verändert?")
        st.caption(
            "Jede Person wird ihrem Wohngebiet genau einmal zugeordnet. "
            "Fehlende Angaben bleiben als eigene Kategorie sichtbar."
        )
        transition_chart = px.bar(
            status,
            x="Einwohner",
            y="Veränderung",
            orientation="h",
            color="Veränderung",
            color_discrete_map=status_colors,
            category_orders={"Veränderung": list(reversed(status_order))},
            labels={"Einwohner": "Einwohner", "Veränderung": ""},
        )
        transition_chart.update_traces(marker_line_width=0)
        transition_chart.update_layout(
            showlegend=False,
            xaxis={"rangemode": "tozero"},
        )
        st.plotly_chart(
            _layout(transition_chart, height=350), use_container_width=True
        )

    if synthetic:
        st.caption("Diese Darstellung verwendet synthetische Entwicklungsdaten.")
