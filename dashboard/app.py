"""Streamlit-Dashboard für LauternReach – Day & After Dark."""

from __future__ import annotations

from datetime import date

import streamlit as st

from dashboard.components.charts import render_charts
from dashboard.components.kpi_cards import render_kpi_cards
from dashboard.components.mobility_map import render_mobility_map
from dashboard.components.sidebar import render_sidebar
from dashboard.utils.data_loader import load_data
from dashboard.utils.metrics import calculate_kpis, comparison_by_cell, get_hourly_metrics


st.set_page_config(
    page_title="LauternReach | Day & After Dark",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def get_dashboard_data():
    """Lädt und validiert den mitgelieferten synthetischen Beispieldatensatz."""
    return load_data()


def apply_styles() -> None:
    """Wendet die zurückhaltende, projektortaugliche Gestaltung an."""
    st.markdown(
        """
        <style>
          .block-container {padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1500px;}
          h1, h2, h3 {color: #172b4d; letter-spacing: -0.025em;}
          [data-testid="stMetric"] {background: #ffffff; border: 1px solid #dfe6ef;
            border-radius: 12px; padding: 16px 18px; min-height: 132px;}
          [data-testid="stMetricLabel"] p {color: #52647a; font-size: .88rem;}
          [data-testid="stMetricValue"] {color: #123b68; font-size: 1.8rem;}
          .synthetic-note {border: 1px solid #e6b65c; background: #fff8e8; color: #68460b;
            border-radius: 10px; padding: 12px 16px; margin: 12px 0 20px 0;}
          .section-note {color: #607087; font-size: .92rem; margin-top: -8px;}
          div[data-testid="stTabs"] button {font-weight: 600;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    apply_styles()

    st.title("LauternReach")
    st.subheader("Wie gut ist Kaiserslautern erreichbar – auch nach 20 Uhr?")
    st.markdown(
        '<div class="synthetic-note"><strong>⚠ SYNTHETISCHE TESTDATEN</strong> · '
        "Diese Demo verwendet ausschließlich künstlich erzeugte Bevölkerungszellen und "
        "Fahrplanindikatoren. Die Werte sind keine Messungen, keine Zensusdaten und keine "
        "echten GTFS-Fahrplandaten.</div>",
        unsafe_allow_html=True,
    )

    try:
        data = get_dashboard_data()
    except (OSError, ValueError, KeyError) as exc:
        st.error(f"Die Testdaten konnten nicht geladen werden: {exc}")
        st.stop()

    filters = render_sidebar(data)
    selected_day = filters["date"]
    selected_day_display = date.fromisoformat(selected_day).strftime("%d.%m.%Y")
    selected_hour = filters["hour"]
    threshold = filters["threshold"]
    selected_mode = filters["mode"]

    selected_data = data.loc[
        (data["date"] == selected_day) & (data["hour"] == selected_hour)
    ].copy()
    available_hours = sorted(data.loc[data["date"] == selected_day, "hour"].unique())
    reference_hour = min(available_hours, key=lambda hour: abs(int(hour) - 12))
    reference_data = data.loc[
        (data["date"] == selected_day) & (data["hour"] == reference_hour)
    ].copy()

    if selected_data.empty or reference_data.empty:
        st.error("Für die gewählte Kombination aus Tag und Uhrzeit liegen keine Daten vor.")
        st.stop()

    kpis = calculate_kpis(selected_data, threshold)
    reference_kpis = calculate_kpis(reference_data, threshold)
    comparison = comparison_by_cell(reference_data, selected_data, threshold)
    kpis["additional_affected_population"] = int(
        comparison["additional_affected_population"].sum()
    )

    render_kpi_cards(kpis, reference_kpis, threshold)

    if selected_mode == "Day & After Dark":
        st.markdown("## Tages- und Abendvergleich")
        st.markdown(
            f'<p class="section-note">Referenz {reference_hour:02d}:00 Uhr im Vergleich '
            f'zu {selected_hour:02d}:00 Uhr · gleiche synthetische Bevölkerungszellen</p>',
            unsafe_allow_html=True,
        )
        left, right = st.columns(2, gap="large")
        with left:
            st.markdown(f"### Tagesreferenz · {reference_hour:02d}:00 Uhr")
            render_mobility_map(
                reference_data, threshold, map_key="map-day", height=470
            )
        with right:
            st.markdown(f"### Ausgewählte Zeit · {selected_hour:02d}:00 Uhr")
            render_mobility_map(
                selected_data, threshold, map_key="map-selected", height=470
            )
        worsened = int(comparison["additional_affected_population"].sum())
        st.info(
            f"Im Vergleich zur Tagesreferenz sind in diesem Beispielszenario "
            f"**{worsened:,} zusätzliche Einwohner** betroffen. "
            "Die Karte zeigt synthetische Zellmittelpunkte, keine amtlichen Gebietsgrenzen."
        )
    else:
        st.markdown("## Räumliche Erreichbarkeit")
        st.markdown(
            f'<p class="section-note">Erreichbarkeit am {selected_day_display} um '
            f'{selected_hour:02d}:00 Uhr</p>',
            unsafe_allow_html=True,
        )
        render_mobility_map(selected_data, threshold, map_key="map-main", height=560)

    st.markdown("## Entwicklung im Tagesverlauf")
    hourly = get_hourly_metrics(data, selected_day, threshold)
    render_charts(hourly, comparison, selected_mode == "Day & After Dark")

    with st.expander("Methodik und Datengrundlage"):
        st.markdown(
            f"""
            **Datenherkunft:** Mitgelieferter, reproduzierbarer Beispieldatensatz
            `dashboard/data/synthetic_mobility_testdaten.csv`. Er wurde ausschließlich
            für die technische Entwicklung erzeugt. Die geplanten offiziellen Quellen
            sind [42 Kaiserslautern – Daten](https://42kaiserslautern.de/data), GTFS,
            Zensus und OpenStreetMap. Sie sind in dieser Demo noch nicht eingelesen.

            **Zugangszeit:** Gehzeit plus Wartezeit bis zu einem geeigneten Abfahrtsangebot.
            Ist kein Angebot verfügbar, bleiben Warte- und Zugangszeit leer; sie werden
            ausdrücklich nicht als null Minuten interpretiert.

            **Kennzahlen:** Die Erreichbarkeit ist der Bevölkerungsanteil mit verfügbarem
            Angebot und einer Zugangszeit bis zum gewählten Grenzwert. Betroffene Einwohner
            haben eine längere Zugangszeit oder kein verfügbares Angebot. Die mittlere
            Zugangszeit wird bevölkerungsgewichtet und nur für Zellen mit verfügbarem
            Angebot berechnet. Fehlende Messwerte werden nicht als fehlendes Angebot
            umgedeutet.

            **Tagesreferenz:** {reference_hour:02d}:00 Uhr (nächstgelegener in den Daten
            vorhandener Zeitpunkt zu 12:00 Uhr). Der After-Dark-Effekt vergleicht die
            ausgewählte Uhrzeit mit dieser Referenz, ohne Einwohner über Stunden hinweg
            mehrfach zu zählen.

            **Grenzwerte:** 15, 25 und 40 Minuten sind illustrative Analyseparameter,
            keine offiziellen Mobilitätsstandards. Die Karte verwendet dieselben
            Kategorien als Orientierung.

            **Grenzen:** Koordinaten, Einwohnerzahlen, Geh- und Wartezeiten sowie die
            Verfügbarkeiten sind synthetisch. Die Karte markiert künstliche Zellmittelpunkte,
            keine realen Zensusgeometrien oder Haltestellen. Die Analyse beschreibt den
            Zugang zum ÖPNV und nicht die Erreichbarkeit eines beliebigen Reiseziels.
            Geplante Fahrplandaten wären außerdem keine Echtzeitdaten.
            """
        )

    st.caption(
        "LauternReach · Hackathon 42 Kaiserslautern · Entwicklungsansicht mit synthetischen Testdaten"
    )


if __name__ == "__main__":
    main()
