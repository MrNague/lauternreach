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
        font={"family": "Arial, sans-serif", "color": INK, "size": 14},
        legend_title_text="",
        hoverlabel={"bgcolor": "#FFFFFF", "font": {"color": INK, "size": 13}},
    )
    figure.update_xaxes(
        showgrid=False,
        linecolor="#AAB8C5",
        tickfont={"color": INK, "size": 12},
        title_font={"color": INK, "size": 13},
    )
    figure.update_yaxes(
        gridcolor="#D6E0E8",
        gridwidth=1,
        zeroline=False,
        tickfont={"color": INK, "size": 12},
        title_font={"color": INK, "size": 13},
    )
    return figure


def render_charts(
    hourly: pd.DataFrame,
    comparison: pd.DataFrame,
    after_dark: bool,
    synthetic: bool = False,
    threshold: int = 25,
    overview: bool = False,
) -> None:
    """Zeigt den Tagesverlauf; in der Übersicht ohne zusätzliche Detaildiagramme."""
    if hourly.empty:
        st.info("Für diesen Tag liegen keine Stundenwerte vor.")
        return

    st.markdown("### Wann wird es schwieriger, einen Bus zu erreichen?")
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
        yaxis={
            "range": [0, 100],
            "ticksuffix": "%",
            "title": "Menschen mit erreichbarer Busabfahrt",
        },
        xaxis={
            "tickmode": "linear",
            "dtick": 2,
            "ticksuffix": " Uhr",
            "title": "Uhrzeit",
        },
        showlegend=False,
    )
    for focus_hour, label, annotation_y in (
        (12, "Mittag", 86),
        (23, "Später Abend", 68),
    ):
        point = hourly.loc[hourly["hour"] == focus_hour]
        if not point.empty:
            value = float(point["accessibility_pct"].iloc[0])
            line.add_vline(
                x=focus_hour,
                line_dash="dot",
                line_color="#65788A",
                line_width=1.5,
            )
            line.add_annotation(
                x=focus_hour,
                y=annotation_y,
                text=f"<b>{label}</b><br>{value:.1f} %",
                showarrow=True,
                arrowhead=2,
                arrowcolor=INK,
                ax=0,
                ay=-28 if focus_hour == 12 else 28,
                bgcolor="#FFFFFF",
                bordercolor="#AAB8C5",
                borderwidth=1,
                borderpad=5,
                font={"color": INK, "size": 12},
            )
    st.plotly_chart(_layout(line, height=360 if overview else 340), use_container_width=True)

    if not overview:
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
        bars.update_traces(marker_color=RED, marker_line_width=0)
        bars.update_layout(
            xaxis={"tickmode": "linear", "dtick": 2, "ticksuffix": " Uhr", "title": "Uhrzeit"},
            yaxis={"title": "Einwohner ohne passende Abfahrt im Zeitlimit"},
            showlegend=False,
        )
        st.plotly_chart(_layout(bars), use_container_width=True)

    if not overview and after_dark and not comparison.empty:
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
