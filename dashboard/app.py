"""Präsentationsreifes Streamlit-Dashboard für LauternReach."""

from __future__ import annotations

import sys
from pathlib import Path

# Projektwurzel für lokale und Cloud-Ausführung verfügbar machen.
ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


import streamlit as st

from dashboard.components.charts import render_charts
from dashboard.components.local_context import render_local_context_examples
from dashboard.components.methodology import render_methodology
from dashboard.components.mobility_atlas import render_mobility_atlas
from dashboard.components.mobility_lab import render_mobility_lab
from dashboard.components.mobility_map import render_mobility_map
from dashboard.components.notebook import apply_styles, navigation, render_notebook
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


def render_overview(
    data,
    synthetic: bool,
    method_description: str,
    data_path: str,
    data_mtime_ns: int,
    data_size: int,
) -> None:
    """Erzählt die zentrale Freitagsgeschichte und zeigt den Kartenvergleich zuerst."""
    render_notebook(data)
    st.markdown("### Im Detail · 25 Minuten Zeitbudget")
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
        "links der Freitagmittag, rechts die Veränderung bis 23 Uhr.</p>",
        unsafe_allow_html=True,
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### 12:00 Uhr · Am Tag")
        render_mobility_map(
            friday_noon,
            25,
            map_key="overview-noon",
            height=510,
            synthetic=synthetic,
        )
    with right:
        st.markdown("#### 23:00 Uhr · Was sich verändert")
        render_mobility_map(
            night_transition_map,
            25,
            map_key="overview-night",
            height=510,
            synthetic=synthetic,
            transition=True,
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
    sections, selected_section = navigation()

    if selected_section != sections[0]:
        st.session_state.journal_playing = False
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

    st.caption(
        f"{len(data):,}".replace(",", ".")
        + " Zeit- und Gebietsdatensätze · "
        + f"{data['cell_id'].nunique():,}".replace(",", ".")
        + " Wohngebiete · "
        + f"{int(data.groupby('cell_id', observed=True)['population'].first().sum()):,}".replace(
            ",", "."
        )
        + " Einwohner · planmäßige Busabfahrten"
    )
    render_footer(method_label)


if __name__ == "__main__":
    main()
