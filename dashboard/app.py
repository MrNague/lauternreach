"""Streamlit-Dashboard für LauternReach – Day & After Dark."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import streamlit as st

from dashboard.components.charts import render_charts
from dashboard.components.kpi_cards import render_kpi_cards
from dashboard.components.mobility_map import render_mobility_map
from dashboard.components.sidebar import render_sidebar
from dashboard.components.story_insight import render_everyday_explanation, render_story_insight
from dashboard.utils.data_loader import load_data
from dashboard.utils.metrics import calculate_kpis, comparison_by_cell, get_hourly_metrics


st.set_page_config(
    page_title="LauternReach | Day & After Dark",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def get_dashboard_data(data_path: str | None):
    """Lädt und validiert die konfigurierte CSV-Datei oder die synthetischen Testdaten."""
    return load_data(data_path)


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
    configured_data_path = os.getenv("LAUTERNREACH_DATA_PATH", "").strip()
    is_synthetic = not bool(configured_data_path)
    try:
        data = get_dashboard_data(configured_data_path or None)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        st.error(f"Die Daten konnten nicht geladen oder validiert werden: {exc}")
        st.stop()

    if is_synthetic:
        st.markdown(
            '<div class="synthetic-note"><strong>⚠ SYNTHETISCHE TESTDATEN</strong> · '
            "Diese Demo verwendet ausschließlich künstlich erzeugte Bevölkerungszellen und "
            "Fahrplanindikatoren. Die Werte sind keine Messungen, keine Zensusdaten und keine "
            "echten GTFS-Fahrplandaten.</div>",
            unsafe_allow_html=True,
        )
    else:
        source_name = Path(configured_data_path).name
        st.info(
            f"Datengrundlage: **{source_name}** · Externe CSV-Datei. Bitte Herkunft, "
            "Lizenz und Zeitraum vor der Präsentation prüfen."
        )

    filters = render_sidebar(data, synthetic=is_synthetic)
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

    try:
        kpis = calculate_kpis(selected_data, threshold)
        reference_kpis = calculate_kpis(reference_data, threshold)
        comparison = comparison_by_cell(reference_data, selected_data, threshold)
    except ValueError as exc:
        st.error(f"Die ausgewählten Zeitpunkte lassen sich nicht sicher vergleichen: {exc}")
        st.stop()

    kpis["additional_affected_population"] = int(
        comparison["additional_affected_population"].sum()
    )

    render_story_insight(
        current=kpis,
        reference=reference_kpis,
        selected_hour=selected_hour,
        reference_hour=reference_hour,
        threshold=threshold,
        after_dark=selected_mode == "Day & After Dark",
        synthetic=is_synthetic,
    )
    render_everyday_explanation(
        current=kpis,
        reference=reference_kpis,
        selected_hour=selected_hour,
        reference_hour=reference_hour,
        threshold=threshold,
        after_dark=selected_mode == "Day & After Dark",
        synthetic=is_synthetic,
    )
    render_kpi_cards(kpis, reference_kpis, threshold)

    if selected_mode == "Day & After Dark":
        st.markdown("## Tages- und Abendvergleich")
        comparison_label = (
            "gleiche synthetische Bevölkerungszellen"
            if is_synthetic
            else "gleiche Bevölkerungszellen aus der geladenen Datenquelle"
        )
        st.markdown(
            f'<p class="section-note">Referenz {reference_hour:02d}:00 Uhr im Vergleich '
            f'zu {selected_hour:02d}:00 Uhr · {comparison_label}</p>',
            unsafe_allow_html=True,
        )
        left, right = st.columns(2, gap="large")
        with left:
            st.markdown(f"### Tagesreferenz · {reference_hour:02d}:00 Uhr")
            render_mobility_map(
                reference_data, threshold, map_key="map-day", height=470,
                synthetic=is_synthetic,
            )
        with right:
            st.markdown(f"### Ausgewählte Zeit · {selected_hour:02d}:00 Uhr")
            render_mobility_map(
                selected_data, threshold, map_key="map-selected", height=470,
                synthetic=is_synthetic,
            )
        worsened = int(comparison["additional_affected_population"].sum())
        scenario_label = "im synthetischen Beispielszenario" if is_synthetic else "im geladenen Datensatz"
        map_note = (
            "Die Karte zeigt synthetische Zellmittelpunkte, keine amtlichen Gebietsgrenzen."
            if is_synthetic
            else "Die Karte zeigt die Zellkoordinaten aus der geladenen Datenquelle."
        )
        st.info(
            f"Im Vergleich zur Tagesreferenz sind {scenario_label} "
            f"**{worsened:,} zusätzliche Einwohner** betroffen. {map_note}"
        )
    else:
        st.markdown("## Räumliche Erreichbarkeit")
        st.markdown(
            f'<p class="section-note">Erreichbarkeit am {selected_day_display} um '
            f'{selected_hour:02d}:00 Uhr</p>',
            unsafe_allow_html=True,
        )
        render_mobility_map(
            selected_data, threshold, map_key="map-main", height=560,
            synthetic=is_synthetic,
        )

    st.markdown("## Entwicklung im Tagesverlauf")
    hourly = get_hourly_metrics(data, selected_day, threshold)
    render_charts(
        hourly, comparison, selected_mode == "Day & After Dark",
        synthetic=is_synthetic,
    )

    with st.expander("Methodik und Datengrundlage"):
        st.markdown(
            f"""
            **Datenherkunft:** {"Synthetische Entwicklungsdaten aus dashboard/data/synthetic_mobility_testdaten.csv" if is_synthetic else f"Externe CSV-Datei: {Path(configured_data_path).name}"}. Die synthetische Datei wurde ausschließlich für die technische Entwicklung erzeugt. Bei externen Daten müssen Quelle, Lizenz und Gültigkeitszeitraum dokumentiert werden.

            **Zugangszeit:** Gehzeit plus Wartezeit bis zu einem geeigneten Abfahrtsangebot.
            Ist kein Angebot verfügbar, bleiben Warte- und Zugangszeit leer; sie werden
            ausdrücklich nicht als null Minuten interpretiert.

            **Kennzahlen:** Die Erreichbarkeit ist der Anteil der gesamten analysierten
            Bevölkerung mit bestätigtem Angebot und einer Zugangszeit bis zum gewählten
            Grenzwert. Einwohner mit fehlenden Zeitangaben werden weder als erreichbar
            noch als betroffen gezählt. Die Datenabdeckung weist den Anteil mit
            auswertbarem Status separat aus.
            Betroffene Einwohner haben eine längere Zugangszeit oder kein verfügbares
            Angebot. Die mittlere Zugangszeit wird bevölkerungsgewichtet und nur für Zellen
            mit verfügbarem Angebot berechnet. Fehlende Messwerte werden nicht als
            fehlendes Angebot umgedeutet.

            **Tagesreferenz:** {reference_hour:02d}:00 Uhr (nächstgelegener in den Daten
            vorhandener Zeitpunkt zu 12:00 Uhr). Der After-Dark-Effekt vergleicht die
            ausgewählte Uhrzeit mit dieser Referenz, ohne Einwohner über Stunden hinweg
            mehrfach zu zählen.

            **Grenzwerte:** 15, 25 und 40 Minuten sind illustrative Analyseparameter,
            keine offiziellen Mobilitätsstandards. Die Karte verwendet dieselben
            Kategorien als Orientierung.

            **Grenzen:** {"Koordinaten, Einwohnerzahlen, Geh- und Wartezeiten sowie Verfügbarkeiten sind synthetisch. Die Karte markiert künstliche Zellmittelpunkte." if is_synthetic else "Die angezeigten Ergebnisse hängen von Vollständigkeit, räumlicher Auflösung und Gültigkeitszeitraum der bereitgestellten CSV-Datei ab."} Die Analyse beschreibt den Zugang zum ÖPNV und nicht die Erreichbarkeit eines beliebigen Reiseziels. Geplante Fahrplandaten sind keine Echtzeitdaten.
            """
        )

    st.caption(
        "LauternReach · Hackathon 42 Kaiserslautern · " + ("synthetische Entwicklungsdaten" if is_synthetic else "externe Datenquelle")
    )


if __name__ == "__main__":
    main()
