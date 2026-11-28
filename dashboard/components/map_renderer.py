"""Gemeinsamer, performanter WebGL-Kartenrenderer für das Dashboard."""

from __future__ import annotations

import math
from collections.abc import Sequence

import pandas as pd
import pydeck as pdk
import streamlit as st


KAISERSLAUTERN_CENTER = (49.4401, 7.7491)


def map_bounds(data: pd.DataFrame) -> list[list[float]]:
    """Berechnet den gemeinsamen Kartenausschnitt aus den echten Zellkoordinaten."""
    if data.empty:
        raise ValueError("Für die Karte liegen keine Wohngebiete vor.")
    coordinates = data[["latitude", "longitude"]].apply(
        pd.to_numeric, errors="coerce"
    )
    if coordinates.isna().any().any():
        raise ValueError("Die Karte enthält ungültige Koordinaten.")
    south = float(coordinates["latitude"].min())
    north = float(coordinates["latitude"].max())
    west = float(coordinates["longitude"].min())
    east = float(coordinates["longitude"].max())
    if north - south < 0.002:
        south -= 0.001
        north += 0.001
    if east - west < 0.002:
        west -= 0.001
        east += 0.001
    return [[south, west], [north, east]]


def _view_state(
    bounds: Sequence[Sequence[float]],
    *,
    width_px: int = 900,
    height_px: int = 560,
) -> pdk.ViewState:
    """Erzeugt einen stabilen Startausschnitt für beide Vergleichskarten."""
    (south, west), (north, east) = bounds
    latitude = (float(south) + float(north)) / 2
    longitude = (float(west) + float(east)) / 2
    latitude_span = max(float(north) - float(south), 0.002)
    longitude_span = max(
        (float(east) - float(west)) * math.cos(math.radians(latitude)),
        0.002,
    )
    aspect = max(width_px / max(height_px, 1), 0.5)
    span = max(latitude_span, longitude_span / aspect)
    zoom = max(10.0, min(14.0, math.log2(360.0 / (span * 1.35))))
    return pdk.ViewState(
        latitude=latitude,
        longitude=longitude,
        zoom=zoom,
        min_zoom=9,
        max_zoom=16,
        pitch=0,
        bearing=0,
    )


def create_scatter_deck(
    data: pd.DataFrame,
    bounds: Sequence[Sequence[float]],
    tooltip_html: str,
) -> pdk.Deck:
    """Rendert tausende Zellen mit einem einzigen GPU-beschleunigten ScatterplotLayer."""
    required = {
        "latitude", "longitude", "red", "green", "blue", "radius_m"
    }
    missing = sorted(required - set(data.columns))
    if missing:
        raise ValueError(f"Kartendaten enthalten nicht alle Renderer-Spalten: {missing}")
    if data.empty:
        raise ValueError("Für die Karte liegen keine darstellbaren Wohngebiete vor.")

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=data,
        id="wohngebiete",
        get_position="[longitude, latitude]",
        get_fill_color="[red, green, blue, 225]",
        get_line_color=[16, 43, 64, 150],
        get_radius="radius_m",
        radius_min_pixels=3,
        radius_max_pixels=8,
        line_width_min_pixels=0.6,
        stroked=True,
        filled=True,
        pickable=True,
        auto_highlight=True,
        highlight_color=[245, 190, 67, 255],
        opacity=0.9,
    )
    return pdk.Deck(
        layers=[layer],
        initial_view_state=_view_state(bounds),
        map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
        tooltip={
            "html": tooltip_html,
            "style": {
                "backgroundColor": "#FFFFFF",
                "color": "#102B40",
                "fontSize": "12px",
                "padding": "10px",
            },
        },
    )


def render_scatter_deck(
    deck: pdk.Deck,
    *,
    map_key: str,
    height: int,
) -> None:
    """Zeigt eine PyDeck-Karte ohne Folium-/HTML-Marker pro Wohngebiet."""
    st.pydeck_chart(
        deck,
        width="stretch",
        height=height,
        key=map_key,
        on_select="ignore",
    )
