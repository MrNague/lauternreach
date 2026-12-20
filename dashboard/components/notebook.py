"""Interaktives Skizzenbuch für den Freitagsvergleich."""

from pathlib import Path

import streamlit as st

from dashboard.components.map_renderer import (
    create_scatter_deck,
    map_bounds,
    render_scatter_deck,
)
from dashboard.components.mobility_map import (
    MOBILITY_TOOLTIP_HTML,
    build_mobility_map_data,
)
from dashboard.utils.metrics import calculate_kpis

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SECTIONS = ["Übersicht", "Mobilitätsatlas", "Mobilitätslabor", "Methodik & Daten"]


def apply_styles():
    css = (ASSETS / "notebook.css").read_text(encoding="utf-8")
    for asset in ("caveat.woff2", "bus.webp"):
        encoded = (ASSETS / (asset + ".b64")).read_text(encoding="ascii")
        css = css.replace("{" + asset + "}", "".join(encoded.split()))
    st.html(f"<style>{css}</style>")


def navigation():
    with st.container(key="journal_nav"):
        logo, menu = st.columns([1, 2.7], vertical_alignment="center")
        logo.html('<div class="wordmark">LauternReach</div>')
        selected = menu.radio(
            "Bereiche",
            SECTIONS,
            horizontal=True,
            label_visibility="collapsed",
            key="dashboard_section",
        )
    return SECTIONS, selected


def access_points(snapshot, limit):
    """Verwendet dieselbe Zeitgrenze und Fehlwertlogik wie calculate_kpis."""
    points = build_mobility_map_data(snapshot)
    offered = snapshot["service_available"].astype(bool)
    times = snapshot["access_time_min"]
    reached = (offered & times.le(limit)).fillna(False).to_numpy(dtype=bool)
    missing = (offered & times.isna()).to_numpy(dtype=bool)
    channels = ["red", "green", "blue"]
    points[channels] = [208, 54, 39]
    points["status_label"] = "Nicht erreichbar"
    points.loc[reached, channels] = [21, 64, 202]
    points.loc[reached, "status_label"] = "Erreichbar"
    points.loc[missing, channels] = [109, 105, 99]
    points.loc[missing, "status_label"] = "Keine Daten"
    return points


def comparison_row(hour, metrics):
    share = float(metrics["accessibility_pct"])
    label = f"{share:.2f}".replace(".", ",")
    icon = "☼" if hour == 12 else "☾"
    return f"""
    <div class="reading"><span>{icon} {hour}:00 Uhr</span><b>{label} %</b></div>
    <div class="track"><div style="width:{share:.4f}%"></div></div>
    """


def render_notebook(data):
    playing = st.session_state.get("journal_playing", False)
    st.fragment(run_every=2.5 if playing else None)(_render_view)(data, playing)


def _render_view(data, playing):

    friday = data.loc[data["date"].astype(str).eq("2026-11-27")]
    hours = sorted(int(h) for h in friday["hour"].unique())
    if not {12, 23}.issubset(hours):
        return
    title, date, budget = st.columns([2, 1.4, 1], vertical_alignment="center")
    title.markdown("## Wer erreicht den Bus?")
    date.html('<div class="dateline">Kaiserslautern · Fr. 27.11.2026</div>')
    limit = budget.selectbox(
        "Zeitbudget",
        [10, 15, 20, 25, 30, 45, 60],
        index=3,
        format_func=lambda n: f"Zeitbudget · {n} min",
        label_visibility="collapsed",
        key="journal_budget",
    )
    sheet, map_column = st.columns([1, 2], gap="medium")
    with sheet:
        noon, night = [
            calculate_kpis(friday.loc[friday["hour"].eq(h)], limit) for h in (12, 23)
        ]
        count = f"{night['affected_population']:,}".replace(",", ".")
        st.html(f"""
        <section class="sheet">
          <div class="bus" aria-hidden="true"></div>
          <div class="sheetTitle">Erreichbarkeit im Vergleich</div>
          {comparison_row(12, noon)}
          {comparison_row(23, night)}
          <div class="remark">Um 23 Uhr erreichen <strong>{count}</strong> Menschen
          innerhalb von {limit} Minuten keinen Bus.</div>
        </section>""")
    with map_column:
        panel = st.container(key="journal_map")
        control, timeline = st.columns([1, 7], vertical_alignment="center")
        if control.button(
            "Pause" if playing else "Start",
            key="journal_play",
            help="Tagesverlauf abspielen oder anhalten",
        ):
            st.session_state.journal_playing = not playing
            st.rerun()
        if playing:
            previous = st.session_state.get("journal_hour", 23)
            st.session_state.journal_hour = hours[
                (hours.index(previous) + 1) % len(hours)
            ]
        hour = timeline.select_slider(
            "Uhrzeit",
            options=hours,
            value=None if "journal_hour" in st.session_state else 23,
            format_func=lambda h: f"{h:02d}:00",
            key="journal_hour",
            label_visibility="collapsed",
        )
        snapshot = friday.loc[friday["hour"].eq(hour)]
        share = calculate_kpis(snapshot, limit)["accessibility_pct"]
        points = access_points(snapshot, limit)
        tooltip = MOBILITY_TOOLTIP_HTML.replace(
            "Veränderung: {transition_label}<br/>", ""
        )
        deck = create_scatter_deck(points, map_bounds(snapshot), tooltip)
        # Auch die äußeren Wohngebiete auf schmalen Bildschirmen zeigen.
        deck.initial_view_state.zoom -= 0.85
        with panel:
            label = f"{share:.2f}".replace(".", ",")
            st.html(
                f'<div class="keyline"><b>{hour:02d}:00 Uhr · {label} %</b>'
                "<span>Erreichbar</span><span>Nicht erreichbar</span><span>Keine Daten</span></div>"
            )
            render_scatter_deck(deck, map_key="journal", height=415)
    st.caption(
        "Anteil der Bevölkerung mit erreichbarer Busabfahrt · Fußweg und Wartezeit zusammen. "
        "Jeder Punkt steht für ein Wohngebiet. Der Vergleich zeigt immer 12 und 23 Uhr."
    )
