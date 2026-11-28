"""Kompakte Darstellung der vier zentralen Mobilitätskennzahlen."""

from __future__ import annotations

import streamlit as st


def render_kpi_cards(current: dict[str, float | int], reference: dict[str, float | int], threshold: int) -> None:
    """Zeigt bevölkerungsgewichtete Kennzahlen für genau einen Zeitpunkt."""
    columns = st.columns(4, gap="medium")
    coverage = current["known_population"] / current["total_population"] * 100 if current["total_population"] else 0
    change = current["accessibility_pct"] - reference["accessibility_pct"]
    additional = current["additional_affected_population"]

    with columns[0]:
        st.metric(
            "Erreichbarkeit",
            f"{current['accessibility_pct']:.1f} %",
            help=(
                f"Anteil der gesamten analysierten Bevölkerung mit bestätigtem Zugang "
                f"innerhalb von {threshold} Minuten. Einwohner ohne verwertbare "
                "Zeitangabe werden nicht als betroffen gewertet und über die Datenabdeckung ausgewiesen."
            ),
        )
        st.caption(f"Bis {threshold} Min. · Datenabdeckung {coverage:.1f} %")
    with columns[1]:
        st.metric(
            "Betroffene Einwohner",
            f"{int(current['affected_population']):,}".replace(",", "."),
            help="Einwohner mit längerer Zugangszeit als dem Grenzwert oder ohne Angebot.",
        )
        st.caption("Zu lange Zugangszeit oder kein Angebot")
    with columns[2]:
        mean = current["weighted_mean_access_min"]
        st.metric(
            "Mittlere Zugangszeit",
            f"{mean:.1f} Min." if mean == mean else "Keine Daten",
            help="Bevölkerungsgewichteter Mittelwert nur für Zellen mit verfügbarem Angebot.",
        )
        st.caption("Nur Zellen mit verfügbarem Angebot")
    with columns[3]:
        st.metric(
            "After-Dark-Effekt",
            f"{change:+.1f} Pp.",
            help="Veränderung der Erreichbarkeit gegenüber der Tagesreferenz in Prozentpunkten.",
        )
        st.caption(
            f"{int(additional):,}".replace(",", ".")
            + " zusätzlich Betroffene gegenüber der Tagesreferenz"
        )
