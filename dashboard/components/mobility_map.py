"""Interaktive Folium-Karte mit bewusst gekennzeichneten synthetischen Zellpunkten."""

from __future__ import annotations

import math

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium


CENTER = (49.4401, 7.7491)


TRANSITION_COLORS = {
    "Weiterhin erreichbar": "#238b57",
    "Neu betroffen": "#c74747",
    "Bereits betroffen": "#343a40",
    "Verbesserte Erreichbarkeit": "#2878b5",
    "Keine Daten": "#cbd2d9",
}


def _status_color(row: pd.Series) -> str:
    """Ordnet Zugangszeiten den vereinbarten illustrativen Kartenklassen zu."""
    if not bool(row["service_available"]):
        return "#343a40"  # Kein Angebot
    value = row["access_time_min"]
    if pd.isna(value):
        return "#cbd2d9"  # Fehlende Daten
    if value <= 15:
        return "#238b57"
    if value <= 25:
        return "#e4bd32"
    if value <= 40:
        return "#e17b28"
    return "#c74747"


def _transition_color(row: pd.Series) -> str:
    """Färbt Zellen nach ihrer Veränderung gegenüber der Tagesreferenz."""
    return TRANSITION_COLORS.get(str(row.get("transition_status", "Keine Daten")), "#cbd2d9")


def _display_minutes(value: object) -> str:
    return "Keine Daten" if pd.isna(value) else f"{float(value):.1f} Min."


def _add_legend(map_object: folium.Map, transition: bool = False) -> None:
    """Ergänzt eine kompakte Legende für Zeitklassen oder After-Dark-Übergänge."""
    if transition:
        legend = """
        <div style="position:fixed; bottom:22px; left:22px; z-index:9999;
          background:#fff; border:1px solid #cbd5e1; border-radius:8px; padding:10px 12px;
          box-shadow:0 1px 5px rgba(0,0,0,.15); font:12px/1.6 Arial,sans-serif; color:#1f2937;">
          <strong>Veränderung seit 12:00 Uhr</strong><br>
          <span style="color:#238b57">●</span> Weiterhin erreichbar<br>
          <span style="color:#c74747">●</span> Neu betroffen<br>
          <span style="color:#343a40">●</span> Bereits betroffen<br>
          <span style="color:#2878b5">●</span> Verbesserte Erreichbarkeit<br>
          <span style="color:#cbd2d9">●</span> Keine Daten
        </div>
        """
    else:
        legend = """
        <div style="position:fixed; bottom:22px; left:22px; z-index:9999;
          background:#fff; border:1px solid #cbd5e1; border-radius:8px; padding:10px 12px;
          box-shadow:0 1px 5px rgba(0,0,0,.15); font:12px/1.6 Arial,sans-serif; color:#1f2937;">
          <strong>Zugangszeit</strong><br>
          <span style="color:#238b57">●</span> bis 15 Min.<br>
          <span style="color:#e4bd32">●</span> über 15 bis 25 Min.<br>
          <span style="color:#e17b28">●</span> über 25 bis 40 Min.<br>
          <span style="color:#c74747">●</span> über 40 Min.<br>
          <span style="color:#343a40">●</span> Kein Angebot (60 Min.)<br>
          <span style="color:#cbd2d9">●</span> Keine Daten
        </div>
        """
    map_object.get_root().html.add_child(folium.Element(legend))


def create_mobility_map(
    data: pd.DataFrame,
    height: int = 540,
    synthetic: bool = True,
    transition: bool = False,
) -> folium.Map:
    """Erzeugt eine interaktive Karte für einen Tag und einen Zeitpunkt."""
    map_object = folium.Map(
        location=CENTER,
        zoom_start=13,
        # OpenStreetMap's standard tile layer avoids the Carto basemap API-key warning.
        tiles="OpenStreetMap",
        control_scale=True,
        prefer_canvas=True,
    )

    for _, row in data.iterrows():
        status = (
            "Angebot verfügbar"
            if bool(row["service_available"])
            else "Kein Abfahrtangebot im 60-Minuten-Horizont"
        )
        waiting = _display_minutes(row["waiting_time_min"])
        access = _display_minutes(row["access_time_min"])
        population_label = f"{int(row['population']):,}".replace(",", ".")
        cell_title = "Synthetische Zelle" if synthetic else "Bevölkerungszelle"
        stop_name = row.get("nearest_stop_name")
        stop_id = row.get("nearest_stop_id")
        method = row.get("distance_method")
        stop_label = (
            str(stop_name)
            if pd.notna(stop_name) and str(stop_name).strip()
            else "Keine Haltestelle angegeben"
        )
        stop_id_label = (
            f" ({stop_id})" if pd.notna(stop_id) and str(stop_id).strip() else ""
        )
        method_label = str(method) if pd.notna(method) else "Nicht angegeben"
        transition_label = str(row.get("transition_status", "Keine Daten"))
        transition_details = (
            f"Veränderung seit 12:00 Uhr: <strong>{transition_label}</strong><br>"
            if transition
            else ""
        )
        popup_html = f"""
        <div style="font-family:Arial,sans-serif; min-width:190px; color:#172b4d">
          <strong>{cell_title} {row['cell_id']}</strong><br>
          Einwohner: {population_label}<br>
          Uhrzeit: {int(row['hour']):02d}:00 Uhr<br>
          {transition_details}
          Gehzeit: {_display_minutes(row['walking_time_min'])}<br>
          Wartezeit: {waiting}<br>
          Zugangszeit: <strong>{access}</strong><br>
          Referenz um 12:00 Uhr: {_display_minutes(row.get("reference_access_min"))}<br>
          Veränderung zur Referenz: {_display_minutes(row.get("after_dark_gap_min"))}<br>
          Angebot: {status}<br>
          Nächste Haltestelle: {stop_label}{stop_id_label}<br>
          Distanzmethode: {method_label}
        </div>
        """
        marker_color = _transition_color(row) if transition else _status_color(row)
        tooltip_status = transition_label if transition else status
        folium.CircleMarker(
            location=(float(row["latitude"]), float(row["longitude"])),
            radius=max(6, min(12, 5 + math.sqrt(int(row["population"])) / 9)),
            color=marker_color,
            weight=1.5,
            fill=True,
            fill_color=marker_color,
            fill_opacity=0.82,
            tooltip=f"{row['cell_id']} · {access} · {tooltip_status}",
            popup=folium.Popup(popup_html, max_width=260),
        ).add_to(map_object)

    _add_legend(map_object, transition=transition)
    folium.map.Marker(
        CENTER,
        icon=folium.DivIcon(
            html='<div style="font-size:11px;font-weight:700;color:#173b63;'
            'text-shadow:1px 1px white">Kaiserslautern · Stadtzentrum</div>',
            icon_size=(180, 18),
            icon_anchor=(0, -10),
        ),
    ).add_to(map_object)

    # Fit both comparison maps to their cell coordinates. Since cells are stable
    # across hours, the daytime and evening maps now open at the same extent.
    locations = data[["latitude", "longitude"]].dropna().astype(float)
    if not locations.empty:
        south = float(locations["latitude"].min())
        north = float(locations["latitude"].max())
        west = float(locations["longitude"].min())
        east = float(locations["longitude"].max())
        if north - south < 0.002:
            south -= 0.001
            north += 0.001
        if east - west < 0.002:
            west -= 0.001
            east += 0.001
        map_object.fit_bounds(
            [[south, west], [north, east]],
            padding=(28, 28),
            max_zoom=14,
        )
    return map_object


def render_mobility_map(
    data: pd.DataFrame,
    threshold: int,
    map_key: str,
    height: int = 540,
    synthetic: bool = True,
    transition: bool = False,
) -> None:
    """Rendert eine Zeitklassen- oder After-Dark-Übergangskarte."""
    map_object = create_mobility_map(
        data, height=height, synthetic=synthetic, transition=transition
    )
    st_folium(
        map_object,
        width=None,
        height=height,
        key=map_key,
        returned_objects=[],
    )
    if transition:
        compared_hour = int(data["hour"].iloc[0]) if not data.empty else 0
        st.caption(
            f"Vergleich: 12:00 mit {compared_hour:02d}:00 Uhr · Grenzwert: {threshold} Min. "
            "Grün = weiterhin erreichbar · Rot = neu betroffen · Dunkelgrau = bereits betroffen · "
            "Blau = verbesserte Erreichbarkeit · Hellgrau = keine verlässlichen Vergleichsdaten. "
            + ("Alle dargestellten Zellpunkte sind synthetisch." if synthetic else "Dargestellt sind die Zellkoordinaten der Analysezellen.")
        )
    else:
        st.caption(
            f"Kartenfarben: grün bis 15, gelb bis 25, orange bis 40 und rot über 40 Minuten. "
            f"Der aktuell gewählte KPI-Grenzwert beträgt {threshold} Minuten. "
            "Dunkelgrau = keine geeignete Abfahrt im 60-Minuten-Horizont · Hellgrau = fehlende Daten. "
            + ("Alle dargestellten Zellpunkte sind synthetisch." if synthetic else "Dargestellt sind die Zellkoordinaten der Analysezellen.")
        )
