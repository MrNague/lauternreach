"""Caching für den read-only Dashboard-Datenbestand und teure Stundenreihen."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.utils.data_loader import load_data
from dashboard.utils.metrics import get_hourly_metrics


@st.cache_resource(show_spinner=False, max_entries=2)
def load_dashboard_data_cached(
    data_path: str,
    modified_ns: int,
    file_size: int,
) -> pd.DataFrame:
    """Lädt den validierten Datenbestand einmal je Dateiversion in den Prozessspeicher.

    Der zurückgegebene DataFrame ist gemeinsam genutzt und muss von allen
    Dashboard-Komponenten als read-only behandelt werden.
    """
    del modified_ns, file_size  # Die Werte dienen nur der Cache-Invalidierung.
    return load_data(Path(data_path))


@st.cache_data(show_spinner=False, max_entries=12)
def get_hourly_metrics_cached(
    data_path: str,
    modified_ns: int,
    file_size: int,
    selected_date: str,
    threshold: int,
) -> pd.DataFrame:
    """Berechnet und cached eine Stundenreihe je Datei, Datum und Zeitlimit."""
    data = load_dashboard_data_cached(data_path, modified_ns, file_size)
    return get_hourly_metrics(data, selected_date, threshold)
