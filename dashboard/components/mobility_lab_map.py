"""Vorher-Nachher-Karten der Optimierung mit einem GPU-beschleunigten WebGL-Layer."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.components.map_renderer import (
    create_scatter_deck,
    map_bounds,
    render_scatter_deck,
)


GREEN, BLUE, RED = "#398778", "#38A6A0", "#C65C4C"
COLOR_RGB = {
    GREEN: (57, 135, 120),
    BLUE: (56, 166, 160),
    RED: (198, 92, 76),
}


def optimization_map_bounds(data: pd.DataFrame) -> list[list[float]]:
    """Kompatible Schnittstelle für den gemeinsamen Karten-Ausschnitt."""
    return map_bounds(data)


def map_data_for_trip_count(data: pd.DataFrame, trip_count: int) -> pd.DataFrame:
    """Liefert echte Kartendaten für n Fahrten; null bedeutet exakt den Ausgangszustand."""
    if trip_count < 0 or trip_count > 10:
        raise ValueError("Die Anzahl zusätzlicher Fahrten muss zwischen 0 und 10 liegen.")
    if trip_count == 0:
        available = data["additional_trips"].dropna().astype(int)
        if available.empty:
            return data.iloc[0:0].copy()
        source_count = int(available.min())
        baseline = data.loc[data["additional_trips"] == source_count].copy()
        if baseline.empty:
            return baseline
        baseline["reachable_after"] = baseline["reachable_before"].astype(bool)
        baseline["newly_reached"] = False
        baseline["access_after_min"] = baseline["access_before_min"]
        baseline["transition_status"] = baseline["reachable_before"].map(
            {True: "Weiterhin erreichbar", False: "Weiterhin betroffen"}
        )
        baseline["additional_trips"] = 0
        return baseline
    return data.loc[data["additional_trips"] == trip_count].copy()


def optimization_status_color(row: pd.Series, view: str) -> str:
    before, after, newly = (
        bool(row["reachable_before"]),
        bool(row["reachable_after"]),
        bool(row["newly_reached"]),
    )
    if view == "before":
        return GREEN if before else RED
    if before and after:
        return GREEN
    if newly or (not before and after):
        return BLUE
    return RED


def _minutes(value: object) -> str:
    return "Keine passende Abfahrt" if pd.isna(value) else (
        f"{float(value):.1f} Minuten".replace(".", ",")
    )


def build_optimization_map_data(data: pd.DataFrame, view: str) -> pd.DataFrame:
    """Bereitet eine kompakte WebGL-Tabelle mit echten Bevölkerungszellen auf."""
    if view not in {"before", "after"}:
        raise ValueError("view muss 'before' oder 'after' sein.")
    required = {
        "latitude", "longitude", "population", "reachable_before",
        "reachable_after", "newly_reached",
    }
    missing = sorted(required - set(data.columns))
    if missing:
        raise ValueError(f"Für die Optimierungskarte fehlen Spalten: {missing}")
    if data.empty:
        raise ValueError("Für die Optimierungskarte liegen keine Wohngebiete vor.")

    frame = data.copy()
    before = frame["reachable_before"].astype(bool)
    after = frame["reachable_after"].astype(bool)
    newly = frame["newly_reached"].astype(bool)
    if view == "before":
        status = pd.Series("Weiterhin betroffen", index=frame.index, dtype="string")
        status.loc[before] = "Weiterhin erreichbar"
    else:
        status = pd.Series("Weiterhin betroffen", index=frame.index, dtype="string")
        status.loc[before & after] = "Weiterhin erreichbar"
        status.loc[newly | (~before & after)] = "Neu erreichbar"

    colors = status.map({
        "Weiterhin erreichbar": GREEN,
        "Neu erreichbar": BLUE,
        "Weiterhin betroffen": RED,
    }).map(COLOR_RGB)
    frame["status_label"] = status
    frame["red"] = colors.map(lambda color: color[0]).astype("uint8")
    frame["green"] = colors.map(lambda color: color[1]).astype("uint8")
    frame["blue"] = colors.map(lambda color: color[2]).astype("uint8")
    frame["radius_m"] = 48
    frame["population_label"] = frame["population"].map(
        lambda value: f"{int(value):,}".replace(",", ".")
    )
    access_column = "access_before_min" if view == "before" else "access_after_min"
    frame["access_label"] = frame[access_column].map(_minutes)
    return frame[
        [
            "latitude", "longitude", "red", "green", "blue", "radius_m",
            "population_label", "status_label", "access_label",
        ]
    ].reset_index(drop=True)


def create_optimization_map(
    data: pd.DataFrame,
    view: str,
    bounds: list[list[float]],
):
    """Erzeugt nur berechnete Wohngebiets-Zellen und zeichnet keine Linien."""
    frame = build_optimization_map_data(data, view)
    tooltip = """
    <div style="font-family:Arial,sans-serif;line-height:1.55;min-width:175px;">
      <strong>Wohngebiet</strong><br/>
      Einwohner: <strong>{population_label}</strong><br/>
      Zustand: <strong>{status_label}</strong><br/>
      Zeit bis zum Bus: {access_label}
    </div>
    """
    return create_scatter_deck(frame, bounds, tooltip)


def render_optimization_map(
    data: pd.DataFrame,
    view: str,
    bounds: list[list[float]],
    map_key: str,
    height: int = 560,
) -> None:
    deck = create_optimization_map(data, view, bounds)
    render_scatter_deck(deck, map_key=map_key, height=height)
    if view == "before":
        st.caption(
            "Ausgangslage: Grün bedeutet, dass ein Bus innerhalb des Zeitlimits erreichbar ist; "
            "Rot bedeutet, dass das im Modell nicht gelingt."
        )
    else:
        st.caption(
            "Simulation: Türkis zeigt Wohngebiete, die durch die ausgewählten Zusatzfahrten "
            "neu erreichbar werden. Der Kartenausschnitt bleibt identisch."
        )
