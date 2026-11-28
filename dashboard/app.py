"""Streamlit-Dashboard für LauternReach – Day & After Dark."""

from __future__ import annotations

from datetime import date

import streamlit as st

from dashboard.components.charts import render_charts
from dashboard.components.kpi_cards import render_kpi_cards
from dashboard.components.mobility_map import render_mobility_map
from dashboard.components.release_highlights import render_release_highlights
from dashboard.components.sidebar import render_sidebar
from dashboard.components.story_insight import render_everyday_explanation, render_story_insight
from dashboard.utils.data_loader import (
    distance_method_description,
    distance_method_label,
    is_synthetic_dataset,
    load_data,
    resolve_data_path,
)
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
          .after-dark-hero {background: linear-gradient(110deg, #102d4d, #174b70);
            border-radius: 16px; padding: 26px 30px; margin: 8px 0 22px 0; color: #fff;
            box-shadow: 0 8px 22px rgba(20, 52, 83, .14);}
          .after-dark-eyebrow {font-size: .78rem; font-weight: 750; letter-spacing: .11em;
            color: #d7e8f5; margin-bottom: 5px;}
          .after-dark-number {font-size: clamp(2.9rem, 6vw, 4.7rem); line-height: 1.05;
            font-weight: 800; letter-spacing: -.055em; color: #fff;}
          .after-dark-copy {font-size: 1.2rem; line-height: 1.45; font-weight: 650;
            max-width: 860px; color: #fff; margin-top: 8px;}
          .after-dark-foot {font-size: .9rem; line-height: 1.5; color: #d7e8f5;
            margin-top: 12px; max-width: 860px;}
          .data-attribution {border-top: 1px solid #dfe6ef; margin-top: 1.6rem;
            padding-top: .9rem; color: #68778a; font-size: .78rem; line-height: 1.55;}
          .data-attribution p {margin: 0 0 .25rem 0;}
          div[data-testid="stTabs"] button {font-weight: 600;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    apply_styles()

    st.title("LauternReach")
    st.subheader("Wie gut ist Kaiserslautern erreichbar – auch nach 20 Uhr?")
    data_path = resolve_data_path()
    try:
        data = get_dashboard_data(str(data_path))
        is_synthetic = is_synthetic_dataset(data, data_path)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as exc:
        st.error(f"Die Analysedaten konnten nicht geladen oder validiert werden: {exc}")
        st.stop()

    method_label = distance_method_label(data)
    method_description = distance_method_description(data)
    if is_synthetic:
        st.markdown(
            '<div class="synthetic-note"><strong>⚠ SYNTHETISCHE TESTDATEN</strong> · '
            "Die echte Parquet-Analyse wurde nicht gefunden. Diese Demo verwendet "
            "ausschließlich künstlich erzeugte Entwicklungsdaten.</div>",
            unsafe_allow_html=True,
        )
    else:
        unique_cells = data["cell_id"].nunique()
        residents = int(data.groupby("cell_id", observed=True)["population"].first().sum())
        after_dark_flags_loaded = all(
            column in data.columns
            for column in (
                "newly_affected",
                "already_affected",
                "improved",
                "remains_accessible",
            )
        )
        after_dark_source_note = (
            " · Zellbezogene After-Dark-Übergänge geladen"
            if after_dark_flags_loaded
            else " · Berechneter Tagesvergleich (Fallback-Datenquelle)"
        )
        st.info(
            f"**Echte Analysedaten** · 27.–29. November 2026 · "
            f"{len(data):,}".replace(",", ".") + " Datensätze · "
            + f"{unique_cells:,}".replace(",", ".") + " Gitterzellen · "
            + f"{residents:,}".replace(",", ".") + " Einwohner · "
            + f"**{method_label}** · planmäßige Abfahrtszeiten"
            + after_dark_source_note
            + ". " + method_description
        )

    filters = render_sidebar(data, synthetic=is_synthetic)
    render_release_highlights(data, synthetic=is_synthetic)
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
            st.markdown(f"### Veränderung bis {selected_hour:02d}:00 Uhr")
            transition_map_data = selected_data.merge(
                comparison[["cell_id", "transition_status"]],
                on="cell_id",
                how="left",
                validate="one_to_one",
            )
            render_mobility_map(
                transition_map_data, threshold, map_key="map-transition", height=470,
                synthetic=is_synthetic, transition=True,
            )
        newly_affected = int(
            comparison.loc[
                comparison["transition_status"] == "Neu betroffen", "population"
            ].sum()
        )
        transition_note = (
            "Die Karte zeigt synthetische Zellmittelpunkte, keine amtlichen Gebietsgrenzen."
            if is_synthetic
            else "Die Karte zeigt die Zellkoordinaten der Analysezellen."
        )
        st.info(
            f"Zwischen {reference_hour:02d}:00 und {selected_hour:02d}:00 Uhr wechseln "
            f"**{newly_affected:,} Einwohner** von erreichbar zu nicht innerhalb von "
            f"{threshold} Minuten erreichbar. {transition_note}"
        )
        status_population = (
            comparison.groupby("transition_status", observed=True)["population"]
            .sum()
            .astype(int)
            .to_dict()
        )
        st.caption(
            " · ".join(
                f"{label}: {status_population.get(label, 0):,}".replace(",", ".")
                for label in (
                    "Weiterhin erreichbar",
                    "Neu betroffen",
                    "Bereits betroffen",
                    "Verbesserte Erreichbarkeit",
                )
            )
            + " Einwohner nach Übergangskategorie"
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
        threshold=threshold,
    )

    with st.expander("Methodik und Datengrundlage"):
        st.markdown(
            f"""
            **Datenherkunft:** {"Synthetische Entwicklungsdaten aus dashboard/data/synthetic_mobility_testdaten.csv" if is_synthetic else f"Echte Analyseergebnisse aus {data_path.name}"}. {"Die synthetische Datei dient ausschließlich der technischen Entwicklung." if is_synthetic else f"Analyseverfahren: {method_label}. {method_description}"}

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

            **Tagesreferenz:** {reference_hour:02d}:00 Uhr (bei den finalen Analysedaten exakt 12:00 Uhr desselben Tages). Der After-Dark-Effekt vergleicht die
            ausgewählte Uhrzeit mit dieser Referenz, ohne Einwohner über Stunden hinweg
            mehrfach zu zählen.

            **Grenzwerte:** 15, 25 und 40 Minuten sind illustrative Analyseparameter,
            keine offiziellen Mobilitätsstandards. Die Karte verwendet dieselben
            Kategorien als Orientierung.

            **Angebotsdefinition:** Bei service_available = False gibt es innerhalb des Analysehorizonts von 60 Minuten und des maximalen Gehbereichs keine geeignete Busabfahrt. Fehlende Zugangszeiten (NaN) bleiben unbekannt und werden nicht als 0 Minuten behandelt.

            **Zeitbasis:** Die Erreichbarkeit wird anhand planmäßiger Abfahrtszeiten bewertet. Tatsächliche Verspätungen oder kurzfristige Betriebsausfälle sind damit nicht abgebildet.

            **After-Dark-Übergänge:** "Neu betroffen" sind Zellen, die um 12:00 Uhr innerhalb von 25 Minuten erreichbar sind und zum Vergleichszeitpunkt nicht mehr. "Verbesserte Erreichbarkeit" kennzeichnet den umgekehrten Wechsel. Nicht eindeutig auswertbare Vergleiche bleiben als fehlende Daten markiert.

            **Grenzen:** {"Koordinaten, Einwohnerzahlen, Geh- und Wartezeiten sowie Verfügbarkeiten sind synthetisch. Die Karte markiert künstliche Zellmittelpunkte." if is_synthetic else "Die Analyse basiert auf den in den Quelldaten ausgewiesenen räumlichen Verfahren und planmäßigen Abfahrtszeiten. Tatsächliche Verspätungen oder kurzfristige Betriebsausfälle sind nicht abgebildet."} Die Analyse beschreibt den Zugang bis zum Einstieg in den Bus, nicht die gesamte Reise bis zum Ziel.
            """
        )

    st.caption(
        "LauternReach · Hackathon 42 Kaiserslautern · " + ("synthetische Entwicklungsdaten" if is_synthetic else f"{method_label} · Datenstand 27.–29.11.2026")
    )

    st.markdown(
        """
        <footer class="data-attribution">
          <p>Datenquellen: VRN (CC BY 4.0) · Zensus 2022 – Statistische Ämter des Bundes und der Länder (dl-de/by-2-0) · ©️ OpenStreetMap-Mitwirkende (ODbL 1.0).</p>
          <p>Eigene modellbasierte Berechnungen – LauternReach 2026.</p>
        </footer>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
