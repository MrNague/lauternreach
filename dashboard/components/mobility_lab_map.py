"""Vorher-Nachher-Karten der räumlichen Wirkung zusätzlicher Busfahrten."""

from __future__ import annotations

import html
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

GREEN, BLUE, RED = "#398778", "#38A6A0", "#C65C4C"
INK, MUTED = "#102B40", "#65788A"


def optimization_map_bounds(data: pd.DataFrame) -> list[list[float]]:
    if data.empty:
        raise ValueError("Für die Karte liegen keine Wohngebiete vor.")
    south, north = float(data.latitude.min()), float(data.latitude.max())
    west, east = float(data.longitude.min()), float(data.longitude.max())
    if north - south < 0.002:
        south, north = south - 0.001, north + 0.001
    if east - west < 0.002:
        west, east = west - 0.001, east + 0.001
    return [[south, west], [north, east]]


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


def create_optimization_map(
    data: pd.DataFrame, view: str, bounds: list[list[float]]
) -> folium.Map:
    """Zeichnet nur Zellmittelpunkte aus der Ergebnisdatei, keine Routenlinien."""
    if view not in {"before", "after"}:
        raise ValueError("view muss 'before' oder 'after' sein.")
    center = [
        (bounds[0][0] + bounds[1][0]) / 2,
        (bounds[0][1] + bounds[1][1]) / 2,
    ]
    map_object = folium.Map(
        location=center, zoom_start=13, tiles="OpenStreetMap",
        control_scale=True, prefer_canvas=True,
    )
    for _, row in data.iterrows():
        before, after, newly = (
            bool(row["reachable_before"]),
            bool(row["reachable_after"]),
            bool(row["newly_reached"]),
        )
        color = optimization_status_color(row, view)
        if view == "before":
            status, time_value = (
                ("Erreichbar", _minutes(row["access_before_min"]))
                if before else ("Betroffen", _minutes(row["access_before_min"]))
            )
        elif before and after:
            status, time_value = "Weiterhin erreichbar", _minutes(row["access_after_min"])
        elif newly or (not before and after):
            status, time_value = "Neu erreichbar", _minutes(row["access_after_min"])
        else:
            status, time_value = "Weiterhin betroffen", _minutes(row["access_after_min"])
        people = f"{int(row['population']):,}".replace(",", ".")
        popup = f"""
        <div style="font:13px/1.55 Arial,sans-serif;color:{INK};min-width:190px;">
          <strong>Wohngebiet</strong><br>
          Einwohner: <strong>{people}</strong><br>
          Zustand: {html.escape(status)}<br>
          Zeit bis zum Bus: {html.escape(time_value)}<br>
          <span style="font-size:11px;color:{MUTED}">
            {"Ausgangslage" if view == "before" else "Simuliertes Ergebnis"}
          </span>
        </div>
        """
        folium.CircleMarker(
            location=(float(row.latitude), float(row.longitude)),
            radius=4.5, color=color, weight=0.8, fill=True,
            fill_color=color, fill_opacity=0.86,
            tooltip=f"{people} Einwohner · {status}",
            popup=folium.Popup(popup, max_width=270),
        ).add_to(map_object)

    legend = f"""
    <div style="position:fixed;bottom:20px;left:20px;z-index:9999;
      background:#fff;border:1px solid #D8E1E9;border-radius:9px;
      padding:10px 12px;box-shadow:0 1px 5px rgba(16,43,64,.12);
      font:12px/1.7 Arial,sans-serif;color:{INK};">
      <strong>Was zeigt die Karte?</strong><br>
      <span style="color:{GREEN}">●</span> Weiterhin erreichbar<br>
      <span style="color:{BLUE}">●</span> Neu erreichbar<br>
      <span style="color:{RED}">●</span> Weiterhin betroffen
    </div>
    """
    map_object.get_root().html.add_child(folium.Element(legend))
    map_object.fit_bounds(bounds, padding=(28, 28), max_zoom=14)
    return map_object


def render_optimization_map(
    data: pd.DataFrame,
    view: str,
    bounds: list[list[float]],
    map_key: str,
    height: int = 560,
) -> None:
    map_object = create_optimization_map(data, view, bounds)
    st_folium(map_object, width=None, height=height, key=map_key, returned_objects=[])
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
