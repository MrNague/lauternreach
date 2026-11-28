"""Transparenter Einstieg in die spätere Szenario-Simulation."""

from __future__ import annotations

import streamlit as st


def render_mobility_lab(simulation_result: dict | None = None) -> None:
    """Zeigt nur echte Simulationsergebnisse; bis dahin bleibt das Modul sichtbar vorbereitet."""
    st.markdown("## Was könnten wir verbessern?")
    st.markdown(
        '<p class="lr-section-intro">Hier können später zusätzliche Busfahrten '
        'und ihre mögliche Wirkung auf die Erreichbarkeit verglichen werden.</p>',
        unsafe_allow_html=True,
    )

    if simulation_result is None:
        st.info(
            "Die Szenario-Simulation ist vorbereitet, aber noch nicht verfügbar. "
            "Das Data-Engineering-Team stellt die berechneten Szenarien separat bereit."
        )
        st.markdown("### So wird das Mobility Lab funktionieren")
        first, second, third = st.columns(3, gap="large")
        with first:
            st.markdown("#### 1 · Ausgangslage wählen")
            st.write(
                "Wähle einen Tag, eine Uhrzeit und den Bereich, in dem sich der Buszugang "
                "verbessern soll."
            )
        with second:
            st.markdown("#### 2 · Szenario berechnen")
            st.write(
                "Das Analysemodell bewertet ein vom Team bereitgestelltes zusätzliches "
                "Fahrtenangebot."
            )
        with third:
            st.markdown("#### 3 · Wirkung vergleichen")
            st.write(
                "Vergleiche die heutige Situation mit dem berechneten Szenario: "
                "Wer könnte neu einen Bus erreichen und wo bleiben Lücken?"
            )

        st.divider()
        st.markdown("### Was später sichtbar wird")
        st.markdown(
            "- Wie viele Einwohner zusätzlich eine passende Abfahrt erreichen könnten.\n"
            "- Wie sich die Erreichbarkeit in Prozent verändert.\n"
            "- Welche Gebiete weiterhin schwer erreichbar bleiben.\n"
            "- Welche räumlichen Veränderungen das Szenario mit sich bringt."
        )
        st.caption(
            "Es werden bewusst keine Verbesserungszahlen, Kosten oder betrieblichen "
            "Machbarkeiten angezeigt, solange keine echten Simulationsergebnisse vorliegen."
        )
        return

    st.warning(
        "Für dieses Simulationsergebnis ist noch keine freigegebene Darstellung "
        "hinterlegt. Die Daten werden deshalb nicht ungeprüft interpretiert."
    )
