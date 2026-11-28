"""Interaktive Karte mit verständlichen Angaben zu Wohngebieten."""

from __future__ import annotations

import html
import math

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium


CENTER = (49.4401, 7.7491)


TRANSITION_COLORS = {
    "Weiterhin erreichbar": "#398778",
    "Neu betroffen": "#C65C4C",
    "Bereits betroffen": "#536273",
    "Verbesserte Erreichbarkeit": "#286C9F",
    "Keine Daten": "#CBD5E1",
}


def _status_color(row: pd.Series) -> str:
    """Ordnet Zugangszeiten den vereinbarten Zeitklassen zu."""
    if not bool(row["service_available"]):
        return "#536273"
    value = row["access_time_min"]
    if pd.isna(value):
        return "#CBD5E1"
    if value <= 15:
        return "#398778"
    if value <= 25:
        return "#D9AA53"
    if value <= 40:
        return "#C9825D"
    return "#C65C4C"


def _transition_color(row: pd.Series) -> str:
    """Färbt Gebiete nach ihrer Veränderung gegenüber der Tagesreferenz."""
    return TRANSITION_COLORS.get(
        str(row.get("transition_status", "Keine Daten")), "#CBD5E1"
    )


def _display_minutes(value: object) -> str:
    return "Keine Daten" if pd.isna(value) else f"{float(value):.1f} Min.".replace(".", ",")


def _add_legend(map_object: folium.Map, transition: bool = False) -> None:
    """Ergänzt eine kurze Legende in Alltagssprache."""
    if transition:
        legend = """
        <div style="position:fixed; bottom:22px; left:22px; z-index:9999;
          background:#fff; border:1px solid #D8E1E9; border-radius:9px; padding:10px 12px;
          box-shadow:0 1px 5px rgba(16,43,64,.12); font:12px/1.65 Arial,sans-serif; color:#102B40;">
          <strong>Was hat sich seit 12 Uhr verändert?</strong><br>
          <span style="color:#398778">●</span> Weiterhin gut erreichbar<br>
          <span style="color:#C65C4C">●</span> Neu schwerer erreichbar<br>
          <span style="color:#536273">●</span> Schon mittags schwer erreichbar<br>
          <span style="color:#286C9F">●</span> Zugang hat sich verbessert<br>
          <span style="color:#CBD5E1">●</span> Keine verlässlichen Angaben
        </div>
        """
    else:
        legend = """
        <div style="position:fixed; bottom:22px; left:22px; z-index:9999;
          background:#fff; border:1px solid #D8E1E9; border-radius:9px; padding:10px 12px;
          box-shadow:0 1px 5px rgba(16,43,64,.12); font:12px/1.65 Arial,sans-serif; color:#102B40;">
          <strong>Zeit bis zu einer Busabfahrt</strong><br>
          <span style="color:#398778">●</span> Bis 15 Minuten<br>
          <span style="color:#D9AA53">●</span> 16 bis 25 Minuten<br>
          <span style="color:#C9825D">●</span> 26 bis 40 Minuten<br>
          <span style="color:#C65C4C">●</span> Mehr als 40 Minuten<br>
          <span style="color:#536273">●</span> Keine passende Abfahrt<br>
          <span style="color:#CBD5E1">●</span> Keine Angaben
        </div>
        """
    map_object.get_root().html.add_child(folium.Element(legend))


def create_mobility_map(
    data: pd.DataFrame,
    height: int = 540,
    synthetic: bool = False,
    transition: bool = False,
) -> folium.Map:
    """Erzeugt eine interaktive Karte für einen Zeitpunkt oder den Tagesvergleich."""
    map_object = folium.Map(
        location=CENTER,
        zoom_start=13,
        tiles="OpenStreetMap",
        control_scale=True,
        prefer_canvas=True,
    )

    for _, row in data.iterrows():
        available = bool(row["service_available"])
        status = (
            "Kein Abfahrtangebot im 60-Minuten-Horizont"
            if not available
            else "Passende Abfahrt vorhanden"
        )
        waiting = _display_minutes(row["waiting_time_min"])
        access = _display_minutes(row["access_time_min"])
        population = int(row["population"])
        population_label = f"{population:,}".replace(",", ".")
        area_label = (
            "Synthetische Zelle · Test-Wohngebiet"
            if synthetic
            else "Wohngebiet · Bevölkerungszelle"
        )
        stop_name = row.get("nearest_stop_name")
        stop_id = row.get("nearest_stop_id")
        method = row.get("distance_method")
        stop_label = (
            str(stop_name)
            if pd.notna(stop_name) and str(stop_name).strip()
            else "Keine Haltestelle angegeben"
        )
        stop_id_label = (
            f" ({html.escape(str(stop_id))})"
            if pd.notna(stop_id) and str(stop_id).strip()
            else ""
        )
        method_label = html.escape(str(method)) if pd.notna(method) else "Nicht angegeben"
        stop_label = html.escape(stop_label)
        transition_label = str(row.get("transition_status", "Keine Daten"))
        transition_details = (
            f"Veränderung seit 12:00 Uhr: <strong>{html.escape(transition_label)}</strong><br>"
            if transition
            else ""
        )
        popup_html = f"""
        <div style="font-family:Arial,sans-serif; min-width:205px; color:#102B40; line-height:1.55;">
          <strong>{area_label}</strong><br>
          Einwohner: <strong>{population_label}</strong><br>
          Uhrzeit: {int(row['hour']):02d}:00 Uhr<br>
          {transition_details}
          Fußweg bis zur Haltestelle: {_display_minutes(row['walking_time_min'])}<br>
          Wartezeit: {waiting} (bis zur passenden Abfahrt)<br>
          Zugangszeit: <strong>{access}</strong> (bis zum Einstieg in den Bus)<br>
          Angebot: {status}<br>
          Nächste Haltestelle: {stop_label}{stop_id_label}<br>
          <span style="color:#718096;font-size:10px;">Interne Gebietsreferenz: {html.escape(str(row['cell_id']))}</span><br>
          <span style="color:#718096;font-size:10px;">Berechnung: {method_label}</span>
        </div>
        """
        marker_color = _transition_color(row) if transition else _status_color(row)
        tooltip_status = transition_label if transition else status
        folium.CircleMarker(
            location=(float(row["latitude"]), float(row["longitude"])),
            radius=max(3, min(7, 2.5 + math.sqrt(population) / 30)),
            color=marker_color,
            weight=1,
            fill=True,
            fill_color=marker_color,
            fill_opacity=0.82,
            tooltip=f"{population_label} Einwohner · {access} · {tooltip_status}",
            popup=folium.Popup(popup_html, max_width=290),
        ).add_to(map_object)

    _add_legend(map_object, transition=transition)
    folium.map.Marker(
        CENTER,
        icon=folium.DivIcon(
            html='<div style="font-size:11px;font-weight:700;color:#102B40;'
            'text-shadow:1px 1px white">Kaiserslautern · Stadtzentrum</div>',
            icon_size=(180, 18),
            icon_anchor=(0, -10),
        ),
    ).add_to(map_object)

    # Identische Zellkoordinaten ergeben in allen Zeitständen denselben Kartenausschnitt.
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
    synthetic: bool = False,
    transition: bool = False,
) -> None:
    """Rendert eine Karte mit erklärter Legende und transparentem Datenhinweis."""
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
            f"Vergleich: 12:00 mit {compared_hour:02d}:00 Uhr · Zeitlimit: {threshold} Minuten. "
            "Die Farben zeigen, ob ein Gebiet erreichbar blieb, neu betroffen wurde "
            "oder sich verbessert hat."
        )
    else:
        st.caption(
            f"Die Farben zeigen die modellierte Zeit bis zu einer passenden Busabfahrt. "
            f"Das gewählte Zeitlimit beträgt {threshold} Minuten."
        )
    if synthetic:
        st.caption("Synthetische Beispieldaten – nicht für die Präsentation verwenden.")
