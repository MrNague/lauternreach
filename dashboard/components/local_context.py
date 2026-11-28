"""Lokale, datenbelegte Beispiele aus dem Fünf-Fahrten-Optimierungsszenario."""

from __future__ import annotations

from pathlib import Path
import streamlit as st

from dashboard.utils.mobility_lab_data import DEFAULT_SIMULATION_DIR, load_optimization_results


@st.cache_data(show_spinner=False)
def _load_optimization_results(directory: str):
    return load_optimization_results(directory)


def render_local_context_examples(data_dir: str | Path = DEFAULT_SIMULATION_DIR) -> None:
    """Zeigt echte Fahrtprofile und Haltepunktnamen, aber keine erfundenen Routen."""
    try:
        results = _load_optimization_results(str(Path(data_dir)))
    except FileNotFoundError:
        st.caption(
            "Lokale Fahrtbeispiele erscheinen, sobald die freigegebene "
            "optimization_results.csv aus dem Daten-Branch bereitliegt."
        )
        return
    except (OSError, ValueError, KeyError) as exc:
        st.warning(f"Die lokalen Fahrtbeispiele konnten nicht geprüft werden: {exc}")
        return

    selected = results.loc[results["additional_trips"] <= 5].sort_values("additional_trips")
    if selected.empty:
        st.info("Für das Fünf-Fahrten-Szenario liegen keine ausgewählten Fahrtprofile vor.")
        return

    st.markdown("### Kaiserslautern konkret")
    st.write(
        "Das Fünf-Fahrten-Szenario nutzt reale GTFS-Fahrtprofile. "
        "Die Tabelle zeigt die hinterlegten Liniennamen und die ersten und letzten "
        "betrachteten Haltepunkte."
    )
    display = selected[
        [
            "additional_trips", "route_name", "departure_time",
            "first_stop_name", "last_stop_name", "marginal_gain",
        ]
    ].rename(columns={
        "additional_trips": "Fahrt Nr.",
        "route_name": "Linie / Fahrtprofil",
        "departure_time": "Zeit am ersten betrachteten Halt",
        "first_stop_name": "Erster betrachteter Halt",
        "last_stop_name": "Letzter betrachteter Halt",
        "marginal_gain": "Zusätzlich erreichbar",
    })
    st.dataframe(
        display,
        hide_index=True,
        use_container_width=True,
        column_config={"Zusätzlich erreichbar": st.column_config.NumberColumn(format="%d")},
    )
    st.caption(
        "Die Uhrzeit bezeichnet den simulierten Zeitpunkt am ersten berücksichtigten "
        "lokalen Haltepunkt. Die beiden Haltepunkte sind keine gezeichnete oder geprüfte "
        "Liniengeometrie. Das Szenario bleibt hypothetisch."
    )
