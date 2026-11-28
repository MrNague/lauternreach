"""Wenige, auf die Kernfragen fokussierte Plotly-Diagramme."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st


def render_charts(
    hourly: pd.DataFrame,
    comparison: pd.DataFrame,
    after_dark: bool,
    synthetic: bool = True,
    threshold: int = 25,
) -> None:
    """Zeigt Tagesverlauf und die Zellen mit dem größten Handlungsbedarf."""
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("### Bestätigte Erreichbarkeit im Tagesverlauf")
        figure = px.line(
            hourly,
            x="hour",
            y="accessibility_pct",
            markers=True,
            labels={"hour": "Uhrzeit", "accessibility_pct": "Bestätigt erreichbare Bevölkerung (%)"},
        )
        figure.update_traces(line={"width": 3}, marker={"size": 7})
        figure.update_layout(
            height=330,
            margin={"l": 8, "r": 12, "t": 20, "b": 8},
            yaxis={"range": [0, 100], "ticksuffix": "%"},
            xaxis={"tickmode": "linear", "dtick": 2, "ticksuffix": " Uhr"},
            showlegend=False,
        )
        st.plotly_chart(figure, use_container_width=True)

    with right:
        st.markdown(f"### Nicht innerhalb von {threshold} Minuten erreichbare Einwohner")
        figure = px.bar(
            hourly,
            x="hour",
            y="affected_population",
            labels={"hour": "Uhrzeit", "affected_population": f"Nicht innerhalb von {threshold} Minuten erreichbar"},
        )
        figure.update_layout(
            height=330,
            margin={"l": 8, "r": 12, "t": 20, "b": 8},
            xaxis={"tickmode": "linear", "dtick": 2, "ticksuffix": " Uhr"},
            showlegend=False,
        )
        st.plotly_chart(figure, use_container_width=True)

    st.markdown("### Gebiete mit dem größten Handlungsbedarf")
    if after_dark:
        priority = comparison.sort_values(
            ["additional_affected_population", "severity_score"], ascending=False
        ).head(8)
    else:
        priority = comparison.sort_values("severity_score", ascending=False).head(8)
    priority = priority.loc[priority["severity_score"] > 0].copy()

    if priority.empty:
        st.success("Für diesen Zeitpunkt gibt es keine auffälligen Zellen.")
        return

    cell_prefix = "Synthetische Zelle " if synthetic else "Zelle "
    priority["cell_label"] = cell_prefix + priority["cell_id"].astype(str)
    priority["availability_label"] = priority["service_available"].map(
        {True: "Angebot verfügbar", False: "Kein Angebot"}
    )
    figure = px.bar(
        priority.sort_values("severity_score"),
        x="severity_score",
        y="cell_label",
        orientation="h",
        color="availability_label",
        color_discrete_map={
            "Angebot verfügbar": "#d97732",
            "Kein Angebot": "#343a40",
        },
        labels={
            "severity_score": "Handlungsbedarf (illustrativer Score)",
            "cell_label": "Bevölkerungszelle",
            "availability_label": "Status",
        },
    )
    figure.update_layout(
        height=330,
        margin={"l": 8, "r": 12, "t": 20, "b": 8},
        legend_title_text="",
    )
    st.plotly_chart(figure, use_container_width=True)
    st.caption(
        "Der Handlungsbedarf-Score ist ein transparenter Visualisierungshilfswert "
        "aus Zugangszeit und Angebotsverfügbarkeit. Er ist keine vom Data-Engineering-Team "
        "berechnete Kennzahl und ersetzt keine fachliche Priorisierung."
    )
