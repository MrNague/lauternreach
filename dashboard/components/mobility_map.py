"""Interaktive Erreichbarkeitskarten mit einem GPU-beschleunigten WebGL-Layer."""

from __future__ import annotations

import html

import numpy as np
import pandas as pd
import streamlit as st

from dashboard.components.map_renderer import (
    create_scatter_deck,
    map_bounds,
    render_scatter_deck,
)


TRANSITION_COLORS = {
    "Weiterhin erreichbar": "#398778",
    "Neu betroffen": "#C65C4C",
    "Bereits betroffen": "#536273",
    "Verbesserte Erreichbarkeit": "#286C9F",
    "Keine Daten": "#CBD5E1",
}
ACCESS_COLORS = {
    "#398778": (57, 135, 120),
    "#286C9F": (40, 108, 159),
    "#D9AA53": (217, 170, 83),
    "#C9825D": (201, 130, 93),
    "#C65C4C": (198, 92, 76),
    "#536273": (83, 98, 115),
    "#CBD5E1": (203, 213, 225),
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


def build_mobility_map_data(
    data: pd.DataFrame,
    synthetic: bool = False,
    transition: bool = False,
) -> pd.DataFrame:
    """Bereitet kompakte Tooltip- und Farbfelder vektorisiert für WebGL auf."""
    required = {
        "cell_id", "latitude", "longitude", "population", "hour",
        "service_available", "walking_time_min", "waiting_time_min",
        "access_time_min",
    }
    missing = sorted(required - set(data.columns))
    if missing:
        raise ValueError(f"Für die Mobilitätskarte fehlen Spalten: {missing}")
    if data.empty:
        raise ValueError("Für die Mobilitätskarte liegen keine Daten vor.")

    frame = data.copy()
    if transition:
        if "transition_status" not in frame.columns:
            raise ValueError("Für die Übergangskarte fehlt transition_status.")
        labels = frame["transition_status"].fillna("Keine Daten").astype(str)
        colors = labels.map(TRANSITION_COLORS).fillna(TRANSITION_COLORS["Keine Daten"])
    else:
        available = frame["service_available"].astype(bool)
        access = pd.to_numeric(frame["access_time_min"], errors="coerce")
        labels = pd.Series(
            np.select(
                [
                    ~available,
                    available & access.isna(),
                    access.le(15),
                    access.le(25),
                    access.le(40),
                ],
                [
                    "Keine passende Abfahrt im 60-Minuten-Horizont",
                    "Keine verlässlichen Angaben",
                    "Bis 15 Minuten",
                    "16 bis 25 Minuten",
                    "26 bis 40 Minuten",
                ],
                default="Mehr als 40 Minuten",
            ),
            index=frame.index,
            dtype="string",
        )
        color_values = np.select(
            [
                ~available,
                available & access.isna(),
                access.le(15),
                access.le(25),
                access.le(40),
            ],
            [
                "#536273",
                "#CBD5E1",
                "#398778",
                "#D9AA53",
                "#C9825D",
            ],
            default="#C65C4C",
        )
        colors = pd.Series(color_values, index=frame.index, dtype="string")

    rgb = colors.map(ACCESS_COLORS)
    if rgb.isna().any():
        raise ValueError("Für einen Kartenstatus ist keine Farbe definiert.")

    frame["status_label"] = labels
    frame["red"] = rgb.map(lambda value: value[0]).astype("uint8")
    frame["green"] = rgb.map(lambda value: value[1]).astype("uint8")
    frame["blue"] = rgb.map(lambda value: value[2]).astype("uint8")
    frame["radius_m"] = 48
    frame["population_label"] = frame["population"].map(
        lambda value: f"{int(value):,}".replace(",", ".")
    )
    frame["area_label"] = (
        "Synthetisches Test-Wohngebiet" if synthetic else "Wohngebiet"
    )
    frame["access_label"] = frame["access_time_min"].map(_display_minutes)
    frame["walking_label"] = frame["walking_time_min"].map(_display_minutes)
    frame["waiting_label"] = frame["waiting_time_min"].map(_display_minutes)
    frame["hour_label"] = pd.to_numeric(frame["hour"], errors="raise").map(
        lambda value: f"{int(value):02d}:00 Uhr"
    )
    frame["stop_label"] = frame.get(
        "nearest_stop_name",
        pd.Series("Keine Haltestelle angegeben", index=frame.index),
    ).fillna("Keine Haltestelle angegeben").astype(str).map(html.escape)
    stop_ids = frame.get(
        "nearest_stop_id", pd.Series("", index=frame.index)
    ).fillna("").astype(str)
    frame["stop_id_label"] = stop_ids.map(
        lambda value: f" ({html.escape(value)})" if value.strip() else ""
    )
    frame["method_label"] = frame.get(
        "distance_method", pd.Series("Nicht angegeben", index=frame.index)
    ).fillna("Nicht angegeben").astype(str).map(html.escape)
    frame["cell_label"] = frame["cell_id"].astype(str).map(html.escape)
    frame["transition_label"] = labels.map(html.escape)
    return frame[
        [
            "latitude", "longitude", "red", "green", "blue", "radius_m",
            "population_label", "area_label", "access_label", "walking_label",
            "waiting_label", "hour_label", "stop_label", "stop_id_label",
            "method_label", "cell_label", "transition_label", "status_label",
        ]
    ].reset_index(drop=True)


def create_mobility_map(
    data: pd.DataFrame,
    height: int = 540,
    synthetic: bool = False,
    transition: bool = False,
):
    """Erzeugt eine interaktive WebGL-Karte statt tausender einzelner Leaflet-Marker."""
    frame = build_mobility_map_data(data, synthetic=synthetic, transition=transition)
    tooltip = """
    <div style="font-family:Arial,sans-serif;line-height:1.55;min-width:190px;">
      <strong>{area_label}</strong><br/>
      Einwohner: <strong>{population_label}</strong><br/>
      Uhrzeit: {hour_label}<br/>
      <strong>{status_label}</strong><br/>
      Fußweg: {walking_label}<br/>
      Wartezeit: {waiting_label}<br/>
      Zugangszeit: <strong>{access_label}</strong><br/>
      Haltestelle: {stop_label}{stop_id_label}<br/>
      Veränderung: {transition_label}<br/>
      <span style="font-size:10px;color:#65788A;">
        Gebietsreferenz: {cell_label}<br/>Berechnung: {method_label}
      </span>
    </div>
    """
    return create_scatter_deck(frame, map_bounds(data), tooltip)


def _render_legend(transition: bool = False) -> None:
    if transition:
        items = [
            ("#398778", "Weiterhin erreichbar"),
            ("#C65C4C", "Neu betroffen"),
            ("#536273", "Bereits betroffen"),
            ("#286C9F", "Verbesserte Erreichbarkeit"),
            ("#CBD5E1", "Keine Daten"),
        ]
        heading = "Veränderung seit 12 Uhr"
    else:
        items = [
            ("#398778", "Bis 15 Minuten"),
            ("#D9AA53", "16 bis 25 Minuten"),
            ("#C9825D", "26 bis 40 Minuten"),
            ("#C65C4C", "Mehr als 40 Minuten"),
            ("#536273", "Keine passende Abfahrt"),
            ("#CBD5E1", "Keine Angaben"),
        ]
        heading = "Zeit bis zur Busabfahrt"
    spans = " ".join(
        f'<span style="white-space:nowrap;margin-right:14px;">'
        f'<span style="display:inline-block;width:10px;height:10px;'
        f'border-radius:50%;background:{color};margin-right:5px;"></span>{html.escape(label)}</span>'
        for color, label in items
    )
    st.markdown(
        f'<div style="font-size:.82rem;color:#526579;line-height:1.9;">'
        f'<strong>{heading}:</strong> {spans}</div>',
        unsafe_allow_html=True,
    )


def render_mobility_map(
    data: pd.DataFrame,
    threshold: int,
    map_key: str,
    height: int = 540,
    synthetic: bool = False,
    transition: bool = False,
) -> None:
    """Rendert eine WebGL-Karte mit kompakten, verständlichen Tooltips."""
    map_object = create_mobility_map(
        data, height=height, synthetic=synthetic, transition=transition
    )
    render_scatter_deck(map_object, map_key=map_key, height=height)
    _render_legend(transition=transition)
    if transition:
        compared_hour = int(data["hour"].iloc[0]) if not data.empty else 0
        st.caption(
            f"Vergleich: 12:00 mit {compared_hour:02d}:00 Uhr · Zeitlimit: {threshold} Minuten. "
            "Die Farben zeigen, ob ein Gebiet erreichbar blieb, neu betroffen wurde "
            "oder sich verbessert hat."
        )
    else:
        st.caption(
            "Die Farben zeigen die modellierte Zeit bis zu einer passenden Busabfahrt. "
            f"Das gewählte Zeitlimit beträgt {threshold} Minuten."
        )
    if synthetic:
        st.caption("Synthetische Beispieldaten – nicht für die Präsentation verwenden.")
