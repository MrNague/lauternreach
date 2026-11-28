"""Präsentationsreifes Streamlit-Dashboard für LauternReach."""

from __future__ import annotations
import sys
from pathlib import Path

# Projektwurzel für lokale und Cloud-Ausführung verfügbar machen.
ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import html

import streamlit as st

from dashboard.components.charts import render_charts
from dashboard.components.local_context import render_local_context_examples
from dashboard.components.methodology import render_methodology
from dashboard.components.mobility_atlas import render_mobility_atlas
from dashboard.components.mobility_lab import render_mobility_lab
from dashboard.components.mobility_map import render_mobility_map
from dashboard.components.release_highlights import render_release_highlights
from dashboard.utils.data_loader import (
    distance_method_description,
    distance_method_label,
    is_synthetic_dataset,
    resolve_data_path,
)
from dashboard.utils.performance_cache import (
    get_hourly_metrics_cached,
    load_dashboard_data_cached,
)


st.set_page_config(
    page_title="LauternReach | Mobilität darf nicht mit dem Tag enden",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def apply_styles() -> None:
    """Setzt die ruhige, kontrastreiche visuelle Identität von LauternReach."""
    st.markdown(
        """
        <style>
          :root {
            --lr-ink: #102B40;
            --lr-blue: #286C9F;
            --lr-green: #398778;
            --lr-amber: #D9AA53;
            --lr-red: #C65C4C;
            --lr-bg: #F1F5F9;
            --lr-muted: #526579;
            --lr-line: #D8E1E9;
          }
          .stApp {background: var(--lr-bg);}
          .block-container {
            max-width: 1780px;
            padding: 1.4rem clamp(1.2rem, 3vw, 3.4rem) 2.4rem;
          }
          h1, h2, h3, h4,
          .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4,
          [data-testid="stMarkdownContainer"] h1,
          [data-testid="stMarkdownContainer"] h2,
          [data-testid="stMarkdownContainer"] h3,
          [data-testid="stMarkdownContainer"] h4 {
            color: var(--lr-ink) !important;
            opacity: 1 !important;
            letter-spacing: -0.025em;
          }
          h1 {font-size: clamp(2.2rem, 4vw, 3.5rem); font-weight: 780;}
          h2 {font-size: clamp(1.45rem, 2.2vw, 2rem); font-weight: 730;}
          h3 {font-size: 1.16rem; font-weight: 700;}
          p, li, label, .stCaption,
          [data-testid="stCaptionContainer"],
          [data-testid="stCaptionContainer"] p {
            color: var(--lr-muted) !important;
            line-height: 1.55;
            opacity: 1 !important;
          }
          .stMarkdown p {color: var(--lr-ink);}
          .lr-brand {
            display: flex; justify-content: space-between; align-items: flex-end;
            gap: 1rem; padding: .35rem 0 1.1rem;
          }
          .lr-eyebrow {
            color: var(--lr-blue); font-size: .76rem; font-weight: 800;
            letter-spacing: .13em; text-transform: uppercase; margin-bottom: .35rem;
          }
          .lr-brand h1 {
            color: var(--lr-ink); margin: 0; line-height: 1.05;
          }
          .lr-brand-slogan {
            color: var(--lr-ink); margin: .55rem 0 .1rem;
            font-size: clamp(1.2rem, 2vw, 1.55rem); font-weight: 780;
            line-height: 1.2;
          }
          .lr-brand-promise {
            color: var(--lr-muted); margin: .25rem 0 0; font-size: 1rem;
            line-height: 1.5; max-width: 760px;
          }
          .lr-location {
            color: var(--lr-muted); font-weight: 700; font-size: .78rem;
            letter-spacing: .1em; text-align: right; white-space: nowrap;
          }
          .lr-section-intro {
            color: var(--lr-muted); font-size: 1rem; margin: -.35rem 0 1.2rem;
            max-width: 940px;
          }
          .lr-hero {
            background: var(--lr-ink); color: #fff; padding: clamp(1.5rem, 3vw, 2.5rem);
            border-radius: 18px; margin: .65rem 0 1.25rem;
          }
          .lr-hero-kicker {
            font-size: .76rem; font-weight: 800; letter-spacing: .12em;
            color: #C9DCE9; text-transform: uppercase; margin-bottom: .75rem;
          }
          .lr-hero-headline {
            color: #fff; font-size: clamp(1.7rem, 3vw, 2.55rem);
            font-weight: 780; line-height: 1.05; letter-spacing: -.035em;
          }
          .lr-hero-number {
            color: #fff; font-size: clamp(3.2rem, 7vw, 5.5rem);
            font-weight: 820; line-height: 1; letter-spacing: -.06em;
            margin: .55rem 0;
          }
          .lr-hero-copy {
            color: #F3F7FA; font-size: clamp(1rem, 1.45vw, 1.2rem);
            line-height: 1.5; max-width: 940px;
          }
          .lr-hero-note {
            color: #D8E6EF; font-size: .9rem; margin-top: .9rem;
            max-width: 1000px; line-height: 1.55;
          }
          .lr-hero-bar {
            display: flex; width: 100%; height: 13px; overflow: hidden;
            border-radius: 999px; margin-top: 1.15rem; background: #354F62;
          }
          .lr-hero-bar-reachable {background: #53A895;}
          .lr-hero-bar-affected {background: #E17B6D;}
          .lr-hero-bar-unknown {background: #AAB8C5;}
          .lr-hero-bar-labels {
            display: flex; justify-content: space-between; flex-wrap: wrap;
            gap: .45rem; color: #FFFFFF; font-size: .82rem; margin-top: .5rem;
          }
          .lr-journey-caption {
            color: var(--lr-muted); font-size: .83rem; font-weight: 650;
            margin: .1rem 0 .45rem; letter-spacing: .01em;
          }
          [data-testid="stMetric"] {
            background: #FFFFFF; border: 1px solid var(--lr-line);
            border-radius: 14px; padding: 1rem 1.1rem; min-height: 124px;
          }
          [data-testid="stMetricLabel"] p {
            color: var(--lr-muted); font-weight: 650; font-size: .88rem;
          }
          [data-testid="stMetricValue"] {
            color: var(--lr-ink); font-size: clamp(1.5rem, 2.2vw, 2rem);
            font-weight: 760;
          }
          [data-testid="stMetricDelta"] {font-size: .8rem;}
          div[role="radiogroup"] {
            gap: .45rem; background: #E5ECF2; padding: .35rem;
            border: 1px solid var(--lr-line); border-radius: 12px;
          }
          div[role="radiogroup"] label {
            border-radius: 8px; padding: .45rem .8rem;
          }
          div[data-testid="stExpander"] {
            background: #FFFFFF; border: 1px solid var(--lr-line);
            border-radius: 12px;
          }
          .lr-footnote {
            color: var(--lr-muted); font-size: .82rem; line-height: 1.55;
          }
          .data-attribution {
            border-top: 1px solid var(--lr-line); margin-top: 2rem;
            padding-top: 1rem; color: var(--lr-muted); font-size: .78rem;
            line-height: 1.55;
          }
          .data-attribution p {margin: 0 0 .25rem;}
          @media (max-width: 760px) {
            .lr-brand {align-items: flex-start; flex-direction: column;}
            .lr-location {text-align: left;}
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(method_label: str) -> None:
    """Zeigt Produktname und den tatsächlich geladenen Berechnungsansatz."""
    st.markdown(
        f"""
        <div class="lr-brand">
          <div>
            <div class="lr-eyebrow">Mobilität in Kaiserslautern</div>
            <h1>LauternReach</h1>
            <p class="lr-brand-slogan">Mobilität darf nicht mit dem Tag enden.</p>
            <p class="lr-brand-promise">Wir zeigen, wo der Weg zum Bus abends schwieriger wird – und was helfen könnte.</p>
          </div>
          <div class="lr-location">
            KAISERSLAUTERN<br>
            <span style="font-weight:500;letter-spacing:0">Berechnung: {html.escape(method_label)}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overview(
    data,
    synthetic: bool,
    method_description: str,
    data_path: str,
    data_mtime_ns: int,
    data_size: int,
) -> None:
    """Erzählt die zentrale Freitagsgeschichte und zeigt den Kartenvergleich zuerst."""
    st.markdown("## Gleicher Wohnort. Andere Uhrzeit.")
    st.markdown(
        '<p class="lr-section-intro">Was sich für Menschen in Kaiserslautern verändert, '
        'wenn es später wird und weniger passende Busabfahrten erreichbar sind.</p>',
        unsafe_allow_html=True,
    )

    highlights = render_release_highlights(data, synthetic=synthetic)
    if highlights is None:
        st.warning(
            "Die zentrale Geschichte ist nicht vollständig verfügbar. "
            "Für Freitag 12 und 23 Uhr sowie Sonntag 8 Uhr fehlen benötigte Daten."
        )
        return

    friday_noon = data.loc[
        (data["date"].astype(str) == "2026-11-27") & (data["hour"] == 12)
    ].copy()
    friday_night = data.loc[
        (data["date"].astype(str) == "2026-11-27") & (data["hour"] == 23)
    ].copy()
    transitions = highlights["friday_transitions"]
    night_transition_map = friday_night.merge(
        transitions[["cell_id", "transition_status"]],
        on="cell_id",
        how="left",
        validate="one_to_one",
    )

    st.markdown("### Wo verändert sich der Zugang zum Bus?")
    st.markdown(
        '<p class="lr-section-intro">Dieselbe Stadt, dieselben Wohngebiete: '
        'links der Freitagmittag, rechts die Veränderung bis 23 Uhr.</p>',
        unsafe_allow_html=True,
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### 12:00 Uhr · Am Tag")
        render_mobility_map(
            friday_noon, 25, map_key="overview-noon", height=510,
            synthetic=synthetic,
        )
    with right:
        st.markdown("#### 23:00 Uhr · Was sich verändert")
        render_mobility_map(
            night_transition_map, 25, map_key="overview-night", height=510,
            synthetic=synthetic, transition=True,
        )

    st.caption(
        "Die Punkte markieren die Mittelpunkte der 100-Meter-Auswertungsgebiete. "
        "Exakte Gebietsgrenzen sind in der geladenen Datendatei nicht enthalten; "
        "deshalb werden keine Flächenumrisse geschätzt."
    )

    hourly = get_hourly_metrics_cached(
        data_path, data_mtime_ns, data_size, "2026-11-27", 25
    )
    render_charts(
        hourly,
        transitions,
        after_dark=True,
        synthetic=synthetic,
        threshold=25,
        overview=True,
    )

    render_local_context_examples()

    st.markdown("### Was bedeutet das im Alltag?")
    st.write(
        "Das Modell betrachtet den Weg von einem Wohngebiet bis zu einer passenden "
        "planmäßigen Busabfahrt. Dafür werden Fußweg und Wartezeit zusammengezählt. "
        "Die anschließende Busfahrt bis zum eigentlichen Ziel ist nicht enthalten."
    )
    st.caption(method_description)


def render_footer(method_label: str) -> None:
    """Setzt die Quellen- und Lizenzangaben dauerhaft ans Seitenende."""
    st.caption(
        f"LauternReach · Hackathon 42 Kaiserslautern · {method_label} · Datenstand 27.–29.11.2026"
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


def main() -> None:
    apply_styles()
    data_path = resolve_data_path()
    try:
        data_stat = data_path.stat()
        data = load_dashboard_data_cached(
            str(data_path), data_stat.st_mtime_ns, data_stat.st_size
        )
        synthetic = is_synthetic_dataset(data, data_path)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as exc:
        st.error(f"Die echten Analyseergebnisse konnten nicht geladen werden: {exc}")
        st.info(
            "Lege die freigegebene Datei unter data/processed/after_dark_kl.parquet "
            "ab oder setze LAUTERNREACH_DATA_PATH auf den bereitgestellten Datenpfad."
        )
        st.stop()
        return

    if synthetic:
        st.error(
            "Echte Analyseergebnisse fehlen. Die gebündelten Beispieldaten werden "
            "nicht als Ersatz für die Hackathon-Präsentation angezeigt."
        )
        st.info(
            "Bitte stelle data/processed/after_dark_kl.parquet bereit. "
            "Synthetische Testdaten bleiben ausschließlich für die technische Entwicklung."
        )
        st.stop()
        return

    method_label = distance_method_label(data)
    method_description = distance_method_description(data)
    render_header(method_label)

    st.caption(
        f"{len(data):,}".replace(",", ".")
        + " Zeit- und Gebietsdatensätze · "
        + f"{data['cell_id'].nunique():,}".replace(",", ".")
        + " Wohngebiete · "
        + f"{int(data.groupby('cell_id', observed=True)['population'].first().sum()):,}".replace(",", ".")
        + " Einwohner · planmäßige Busabfahrten"
    )

    sections = [
        "01 · Überblick",
        "02 · Mobilitätsatlas",
        "03 · Verbesserungen",
        "04 · Methodik & Daten",
    ]
    st.markdown(
        '<div class="lr-journey-caption">Verstehen → Orte entdecken → Verbesserungen prüfen → Ergebnisse nachvollziehen</div>',
        unsafe_allow_html=True,
    )
    selected_section = st.radio(
        "Bereiche",
        sections,
        index=0,
        horizontal=True,
        label_visibility="collapsed",
        key="dashboard_section",
    )
    st.divider()

    if selected_section == sections[0]:
        render_overview(
            data,
            synthetic=False,
            method_description=method_description,
            data_path=str(data_path),
            data_mtime_ns=data_stat.st_mtime_ns,
            data_size=data_stat.st_size,
        )
    elif selected_section == sections[1]:
        render_mobility_atlas(
            data,
            synthetic=False,
            data_path=str(data_path),
            data_mtime_ns=data_stat.st_mtime_ns,
            data_size=data_stat.st_size,
        )
    elif selected_section == sections[2]:
        render_mobility_lab()
    else:
        render_methodology(data)

    render_footer(method_label)


if __name__ == "__main__":
    main()
