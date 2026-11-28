"""Interaktives Mobility Lab mit echten Ergebnissen des Greedy-Optimizers."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components.mobility_lab_map import optimization_map_bounds, render_optimization_map
from dashboard.utils.mobility_lab_data import (
    DEFAULT_SIMULATION_DIR,
    build_optimization_curve,
    load_optimization_map,
    load_optimization_results,
    load_simulation_scenarios,
)

INK, BLUE, TEAL = "#102B40", "#286C9F", "#38A6A0"


@st.cache_data(show_spinner=False)
def _load_results(directory: str) -> pd.DataFrame:
    return load_optimization_results(directory)


@st.cache_data(show_spinner=False)
def _load_scenarios(directory: str) -> pd.DataFrame | None:
    return load_simulation_scenarios(directory)


@st.cache_data(show_spinner=False)
def _load_map(directory: str) -> pd.DataFrame | None:
    return load_optimization_map(directory)


def _number(value: int | float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def _percent(value: float) -> str:
    return f"{value:.2f}".replace(".", ",") + " %"


def _render_charts(curve: pd.DataFrame, selected: int) -> None:
    st.markdown("### Wie wächst der Nutzen mit jeder zusätzlichen Fahrt?")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### Zusätzlich erreichbare Einwohner")
        figure = px.line(
            curve, x="additional_trips", y="cumulative_gain", markers=True,
            labels={
                "additional_trips": "Zusätzliche Busfahrten",
                "cumulative_gain": "Zusätzlich erreichbare Einwohner",
            },
        )
        figure.update_traces(
            line={"color": TEAL, "width": 3},
            marker={"size": 8, "color": TEAL},
        )
        figure.add_vline(x=selected, line_dash="dash", line_color=INK, opacity=0.65)
        figure.update_layout(
            height=330, margin={"l": 8, "r": 12, "t": 28, "b": 12},
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font={"family": "Arial, sans-serif", "color": INK, "size": 12},
            xaxis={"dtick": 1, "showgrid": False},
            yaxis={"rangemode": "tozero", "gridcolor": "#E4EAF0"}, showlegend=False,
        )
        st.plotly_chart(figure, use_container_width=True)
    with right:
        st.markdown("#### Was bringt die jeweils nächste Fahrt?")
        marginal = curve.loc[curve["additional_trips"] > 0].copy()
        figure = px.bar(
            marginal, x="additional_trips", y="marginal_gain",
            labels={
                "additional_trips": "Fahrt Nummer",
                "marginal_gain": "Zusätzlich erreichte Einwohner",
            },
        )
        figure.update_traces(marker_color=BLUE, marker_line_width=0)
        figure.add_vline(x=selected, line_dash="dash", line_color=INK, opacity=0.65)
        figure.update_layout(
            height=330, margin={"l": 8, "r": 12, "t": 28, "b": 12},
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font={"family": "Arial, sans-serif", "color": INK, "size": 12},
            xaxis={"dtick": 1, "showgrid": False},
            yaxis={"rangemode": "tozero", "gridcolor": "#E4EAF0"}, showlegend=False,
        )
        st.plotly_chart(figure, use_container_width=True)
    st.caption(
        "Der kumulative Nutzen zeigt, wie viele Menschen durch alle bisher ausgewählten "
        "Zusatzfahrten neu eine passende Abfahrt erreichen. Der Grenznutzen zeigt den "
        "zusätzlichen Gewinn der jeweils nächsten Fahrt."
    )


def render_mobility_lab(data_dir: str | Path = DEFAULT_SIMULATION_DIR) -> None:
    st.markdown("## Was könnten wir verbessern?")
    st.markdown(
        '<p class="lr-section-intro">Erkunde, wie zusätzliche Busfahrten den Zugang '
        'zum Bus in Kaiserslautern verändern könnten.</p>',
        unsafe_allow_html=True,
    )
    st.warning(
        "Alle Szenarien sind hypothetisch. Fahrzeug- und Personalverfügbarkeit, "
        "Betriebskosten und betriebliche Machbarkeit wurden nicht bewertet."
    )
    directory = str(Path(data_dir))
    try:
        results = _load_results(directory)
    except FileNotFoundError as exc:
        missing = Path(exc.filename or str(exc))
        st.info(
            "Die Optimierungsergebnisse sind hier noch nicht verfügbar. "
            f"Erwartete Datei: {missing}. Bitte stelle die freigegebenen Dateien aus "
            "feat/mobility-intelligence unter data/processed bereit."
        )
        return
    except (ValueError, OSError, KeyError) as exc:
        st.error(f"Die Optimierungsergebnisse konnten nicht sicher geladen werden: {exc}")
        return

    curve = build_optimization_curve(results)
    available = [0, *results["additional_trips"].astype(int).tolist()]
    default = 5 if 5 in available else available[-1]
    st.markdown("### Wie viele zusätzliche Fahrten möchtest du untersuchen?")
    st.caption("Der Regler bietet nur Fahrtenzahlen an, für die echte Optimierungsergebnisse vorliegen.")
    if available == list(range(11)):
        selected = st.slider(
            "Anzahl zusätzlicher Busfahrten", min_value=0, max_value=10,
            value=default, step=1, format="%d Fahrten", key="mobility_lab_trips",
        )
    else:
        selected = st.select_slider(
            "Anzahl zusätzlicher Busfahrten", options=available, value=default,
            format_func=lambda value: f"{value} Fahrten",
            key="mobility_lab_trips_available",
        )

    row = curve.loc[curve["additional_trips"] == selected].iloc[0]
    before_pct, after_pct = float(row.coverage_before_pct), float(row.coverage_after_pct)
    gain, marginal, remaining = (
        int(row.cumulative_gain), int(row.marginal_gain), int(row.affected_after)
    )
    st.markdown(
        f"""
        <section style="background:{INK};color:#fff;border-radius:18px;
          padding:clamp(1.35rem,3vw,2.25rem);margin:.6rem 0 1.2rem;">
          <div style="font-size:.76rem;font-weight:800;letter-spacing:.12em;
            color:#C9DCE9;text-transform:uppercase;">
            {selected} zusätzliche {"Busfahrt" if selected == 1 else "Busfahrten"}
            · Freitag, 27. November · 23:00 Uhr
          </div>
          <div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:.65rem;
            margin:.45rem 0 .25rem;">
            <span style="font-size:clamp(2rem,4vw,3.3rem);font-weight:800;color:#fff;">
              {_percent(before_pct)}
            </span>
            <span style="font-size:1.55rem;color:#C9DCE9;">→</span>
            <span style="font-size:clamp(2.5rem,5vw,4.2rem);font-weight:850;color:#fff;">
              {_percent(after_pct)}
            </span>
          </div>
          <div style="font-size:1.05rem;color:#F3F7FA;line-height:1.5;">
            So könnte sich der Anteil der Menschen verändern, die innerhalb von
            25 Minuten eine passende Busabfahrt erreichen.
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    columns = st.columns(4, gap="medium")
    with columns[0]:
        st.metric("Zusätzlich erreichbar", _number(gain))
        st.caption("Durch alle ausgewählten Zusatzfahrten")
    with columns[1]:
        st.metric("Weiterhin betroffen", _number(remaining))
        st.caption("Nach der ausgewählten Simulation")
    with columns[2]:
        st.metric("Gewinn durch die letzte Fahrt", _number(marginal) if selected else "—")
        st.caption(f"Zusätzliche Menschen durch Fahrt Nummer {selected}" if selected else "Keine Zusatzfahrt ausgewählt")
    with columns[3]:
        st.metric("Verbesserung der Erreichbarkeit", f"+{_percent(after_pct - before_pct)}")
        st.caption("Prozentpunkte gegenüber der Ausgangslage")

    st.markdown("### Wo verändert sich die Stadt?")
    try:
        spatial = _load_map(directory)
    except FileNotFoundError:
        spatial = None
    except (ValueError, OSError, KeyError) as exc:
        spatial = None
        st.warning(f"Die räumlichen Ergebnisse konnten nicht geladen werden: {exc}")
    if spatial is None:
        st.info(
            "Die räumlichen Vorher-Nachher-Daten liegen noch nicht vor. "
            "Kennzahlen und Nutzenkurven basieren weiterhin auf der Optimierungstabelle."
        )
    else:
        chosen_map_trips = selected if selected > 0 else int(spatial["additional_trips"].min())
        map_data = spatial.loc[spatial["additional_trips"] == chosen_map_trips].copy()
        if map_data.empty:
            st.warning(
                f"Für {selected} Zusatzfahrten ist keine Karte enthalten. "
                "Es werden keine Positionen ergänzt."
            )
        else:
            bounds = optimization_map_bounds(map_data)
            before_map, after_map = st.columns(2, gap="large")
            with before_map:
                st.markdown("#### Heute · Ausgangslage")
                render_optimization_map(map_data, "before", bounds, "mobility-lab-before")
            with after_map:
                st.markdown(f"#### Mit {selected} Zusatzfahrten")
                render_optimization_map(map_data, "after", bounds, "mobility-lab-after")
            st.caption(
                "Beide Karten zeigen dieselben Wohngebiete mit identischem Kartenausschnitt. "
                "Die Punkte sind echte Zellmittelpunkte aus der Optimierungsdatei. "
                "Es werden keine Buslinien oder Haltestellenverläufe erfunden."
            )

    _render_charts(curve, selected)

    st.markdown("### Welche Fahrten stecken im ausgewählten Szenario?")
    routes = results.loc[results["additional_trips"] <= selected].sort_values("additional_trips")
    if routes.empty:
        st.info("In der Ausgangslage sind keine zusätzlichen Fahrten ausgewählt.")
    else:
        display = routes[
            [
                "additional_trips", "route_name", "departure_time", "first_stop_name",
                "last_stop_name", "marginal_gain", "cumulative_gain", "coverage_after_pct",
            ]
        ].rename(
            columns={
                "additional_trips": "Fahrt Nr.",
                "route_name": "Linie / Fahrtprofil",
                "departure_time": "Zeit am ersten betrachteten Halt",
                "first_stop_name": "Erster betrachteter Halt",
                "last_stop_name": "Letzter betrachteter Halt",
                "marginal_gain": "Zusätzlich erreichbar",
                "cumulative_gain": "Insgesamt zusätzlich erreichbar",
                "coverage_after_pct": "Erreichbarkeit danach (%)",
            }
        )
        st.dataframe(
            display, hide_index=True, use_container_width=True,
            column_config={
                "Zusätzlich erreichbar": st.column_config.NumberColumn(format="%d"),
                "Insgesamt zusätzlich erreichbar": st.column_config.NumberColumn(format="%d"),
                "Erreichbarkeit danach (%)": st.column_config.NumberColumn(format="%.2f %%"),
            },
        )
    st.caption(
        "Die Uhrzeit bezeichnet den simulierten Zeitpunkt am ersten berücksichtigten "
        "lokalen Haltepunkt. Sie ist nicht zwingend der tatsächliche Linienstart."
    )

    try:
        scenarios = _load_scenarios(directory)
    except (ValueError, OSError, KeyError) as exc:
        scenarios = None
        st.caption(f"Einzelszenarien sind derzeit nicht verfügbar: {exc}")
    if scenarios is not None:
        positive = int(
            pd.to_numeric(scenarios["newly_reached_population"], errors="coerce")
            .fillna(0).gt(0).sum()
        )
        st.caption(
            f"In der bereitgestellten Szenario-Datei sind {_number(positive)} "
            "Einzelfahrten mit positivem Bevölkerungsnutzen enthalten."
        )
    st.caption(
        "Die Simulation basiert auf GTFS-Fahrtprofilen, Zensusdaten und Dijkstra-Gehzeiten. "
        "Sie beschreibt hypothetische zusätzliche Fahrten, keine beschlossene Änderung "
        "des Fahrplans. Kosten, Personal, Fahrzeuge und betriebliche Umsetzbarkeit sind "
        "nicht Teil dieser Bewertung."
    )
