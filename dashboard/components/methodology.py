"""Methodik, Datenbasis und Qualitätssicherung in verständlicher Sprache."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.utils.data_loader import distance_method_description, distance_method_label
from dashboard.utils.methodology_data import (
    DEFAULT_ANALYSIS_DIR,
    load_method_comparison,
    load_temporal_sensitivity_point,
    load_temporal_sensitivity_summary,
)
from dashboard.utils.metrics import calculate_kpis


INK = "#102B40"
BLUE = "#286C9F"
GREEN = "#398778"
AMBER = "#D9AA53"


def build_threshold_sensitivity(data: pd.DataFrame) -> pd.DataFrame:
    """Berechnet die Wirkung der drei Zeitlimits mit der bestehenden KPI-Funktion."""
    rows: list[dict[str, object]] = []
    for day, hour, label in (
        ("2026-11-27", 12, "Freitag · 12 Uhr"),
        ("2026-11-27", 23, "Freitag · 23 Uhr"),
    ):
        snapshot = data.loc[
            (data["date"].astype(str) == day) & (data["hour"] == hour)
        ]
        if snapshot.empty:
            continue
        for threshold in (15, 25, 40):
            metrics = calculate_kpis(snapshot, threshold)
            rows.append(
                {
                    "Zeitpunkt": label,
                    "Zeitlimit": f"{threshold} Minuten",
                    "Betroffene Einwohner": int(metrics["affected_population"]),
                }
            )
    return pd.DataFrame(rows)


def _render_method_comparison(data_dir: str | Path) -> None:
    st.markdown("### Warum macht die Berechnungsmethode einen Unterschied?")
    try:
        comparison = load_method_comparison(data_dir)
    except (OSError, ValueError, KeyError) as exc:
        st.warning(f"Der Methodenvergleich konnte nicht geprüft werden: {exc}")
        return
    if comparison is None:
        st.info(
            "Der Methodenvergleich wird angezeigt, sobald die Datei model_comparison.csv "
            "aus dem Daten-Branch unter data/processed/ vorliegt."
        )
        return

    chart = px.bar(
        comparison,
        x="Zeitpunkt",
        y="Betroffene Einwohner",
        color="Methode",
        barmode="group",
        text="Betroffene Einwohner",
        color_discrete_map={
            "Luftlinie": "#AAB7C4",
            "Fußwegenetz (Dijkstra)": BLUE,
        },
        labels={
            "Zeitpunkt": "Verglichener Zeitpunkt",
            "Betroffene Einwohner": "Einwohner ohne passende Busabfahrt im 25-Minuten-Limit",
            "Methode": "Berechnung",
        },
    )
    chart.update_traces(
        texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False
    )
    chart.update_layout(
        height=390,
        margin={"l": 8, "r": 16, "t": 34, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": INK, "size": 13},
        yaxis={"rangemode": "tozero", "gridcolor": "#D6E0E8"},
        xaxis={"showgrid": False},
        legend_title_text="",
    )
    st.plotly_chart(chart, use_container_width=True)

    sunday = comparison.loc[
        comparison["Zeitpunkt"] == "Sonntag · 08 Uhr"
    ].set_index("Methode")
    if {"Luftlinie", "Fußwegenetz (Dijkstra)"}.issubset(sunday.index):
        difference = int(
            sunday.loc["Fußwegenetz (Dijkstra)", "Betroffene Einwohner"]
            - sunday.loc["Luftlinie", "Betroffene Einwohner"]
        )
        st.write(
            f"Am Sonntagmorgen weist das Fußwegenetz-Modell {difference:,}".replace(",", ".")
            + " mehr betroffene Einwohner aus als das Luftlinienmodell. "
            "Die Werte stammen aus dem bereitgestellten Modellvergleich."
        )
    st.caption(
        "Quelle: model_comparison.csv des Data-Engineering-Teams. "
        "Beide Methoden verwenden denselben Bevölkerungsnenner und denselben 25-Minuten-Grenzwert."
    )


def _render_temporal_sensitivity(data_dir: str | Path) -> None:
    st.markdown("### Wie stark schwankt die Erreichbarkeit innerhalb einer Stunde?")
    try:
        summary = load_temporal_sensitivity_summary(data_dir)
        point = load_temporal_sensitivity_point(data_dir)
    except (OSError, ValueError, KeyError) as exc:
        st.warning(f"Die zeitliche Sensitivität konnte nicht geprüft werden: {exc}")
        return
    if summary is None:
        st.info(
            "Die zeitliche Sensitivität wird angezeigt, sobald die Datei "
            "temporal_sensitivity_summary.csv aus dem Daten-Branch vorliegt."
        )
        return

    chart = px.bar(
        summary,
        x="Zeitfenster",
        y="mean_affected",
        error_y="Obere Spannweite",
        error_y_minus="Untere Spannweite",
        text="mean_affected",
        color="Zeitfenster",
        color_discrete_sequence=[GREEN, AMBER],
        labels={
            "Zeitfenster": "Vier Viertelstundenpunkte",
            "mean_affected": "Durchschnittlich betroffene Einwohner",
        },
    )
    chart.update_traces(
        texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False
    )
    chart.update_layout(
        height=360,
        showlegend=False,
        margin={"l": 8, "r": 16, "t": 30, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": INK, "size": 13},
        yaxis={"rangemode": "tozero", "gridcolor": "#D6E0E8"},
        xaxis={"showgrid": False},
    )
    st.plotly_chart(chart, use_container_width=True)
    st.caption(
        "Die Balken zeigen den Mittelwert von vier Startzeitpunkten je Stundenfenster. "
        "Die Fehlerbalken zeigen den kleinsten und größten der vier Werte. "
        "Das ist nicht identisch mit der einzelnen Momentaufnahme um 23:00 Uhr."
    )
    if point is not None:
        left, right = st.columns(2, gap="medium")
        with left:
            st.metric(
                f"Einzelwert am Freitag um {point['time']} Uhr",
                f"{int(point['affected_population']):,}".replace(",", "."),
                help="Ein konkreter Viertelstundenwert, nicht der Mittelwert des gesamten Stundenfensters.",
            )
        with right:
            st.metric(
                "Erreichbarkeit um diesen Zeitpunkt",
                f"{float(point['coverage_pct']):.2f}".replace(".", ",") + " %",
            )
        st.caption(
            "Der Einzelwert um 23:30 Uhr kann deutlich vom Snapshot um 23:00 Uhr "
            "und vom Mittelwert des Zeitfensters 23:00–23:45 Uhr abweichen."
        )


def render_methodology(
    data: pd.DataFrame,
    data_dir: str | Path = DEFAULT_ANALYSIS_DIR,
) -> None:
    """Erklärt zuerst das Ergebnis in Alltagssprache und danach die Berechnung."""
    method_label = distance_method_label(data)
    method_description = distance_method_description(data)

    st.markdown("## Wie wissen wir das?")
    st.markdown(
        '<p class="lr-section-intro">Hier zeigen wir, welche Daten wir verwenden, '
        'wie wir rechnen und wo die Grenzen der Analyse liegen.</p>',
        unsafe_allow_html=True,
    )
    st.markdown("### Wie berechnen wir den Weg zum Bus?")
    st.write(
        "Für jedes Wohngebiet prüfen wir, wie lange Menschen brauchen, um eine passende "
        "Busabfahrt zu erreichen. Dazu zählen wir den Fußweg bis zur Haltestelle und die "
        "Wartezeit bis zur nächsten geeigneten planmäßigen Abfahrt zusammen."
    )
    st.info(method_description)

    normalized_method = method_label.lower()
    if (
        "dijkstra" in normalized_method
        or "fußwegenetz" in normalized_method
        or "netzwerkbasiert" in normalized_method
    ):
        with st.expander("Wie berechnet das Fußwegenetz den Weg?", expanded=False):
            st.write(
                "Statt eine gerade Linie zwischen Wohngebiet und Haltestelle zu messen, "
                "sucht das Modell einen Weg durch das verfügbare Fußwegenetz. Dabei werden "
                "mögliche Wegabschnitte Schritt für Schritt berücksichtigt. "
                "So können Umwege und die tatsächliche Lage von Wegen in die Gehzeit eingehen."
            )
            st.caption(
                f"Im geladenen Datensatz ist als Berechnungsverfahren ausgewiesen: {method_label}."
            )
    elif "luftlinie" in normalized_method:
        with st.expander("Was bedeutet Luftlinienentfernung?", expanded=False):
            st.write(
                "Hier wird die direkte Entfernung zwischen Wohngebiet und Haltestelle "
                "betrachtet. Tatsächliche Wege können länger sein, zum Beispiel wenn "
                "Straßen, Wege oder Querungsmöglichkeiten einen Umweg erfordern."
            )
            st.caption(
                "Die angezeigten Ergebnisse stammen aus der Luftlinien-Methode; "
                "sie bilden keine vollständigen Fußwege über das Straßennetz ab."
            )
    else:
        with st.expander("Wie wurde der Weg berechnet?", expanded=False):
            st.write(method_description)
            st.caption(f"Im Datensatz ausgewiesene Methode: {method_label}.")

    _render_method_comparison(data_dir)

    st.markdown("### Wie verändert sich das Ergebnis mit dem Zeitlimit?")
    threshold_sensitivity = build_threshold_sensitivity(data)
    if not threshold_sensitivity.empty:
        threshold_chart = px.bar(
            threshold_sensitivity,
            x="Zeitlimit",
            y="Betroffene Einwohner",
            color="Zeitpunkt",
            barmode="group",
            text="Betroffene Einwohner",
            color_discrete_map={
                "Freitag · 12 Uhr": GREEN,
                "Freitag · 23 Uhr": AMBER,
            },
            labels={
                "Zeitlimit": "Zeit bis zur passenden Busabfahrt",
                "Betroffene Einwohner": "Einwohner außerhalb des Zeitlimits",
                "Zeitpunkt": "Wann?",
            },
        )
        threshold_chart.update_traces(
            texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False
        )
        threshold_chart.update_layout(
            height=360,
            margin={"l": 8, "r": 16, "t": 28, "b": 10},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font={"family": "Arial, sans-serif", "color": INK, "size": 13},
            yaxis={"rangemode": "tozero", "gridcolor": "#D6E0E8"},
            xaxis={"showgrid": False},
            legend_title_text="",
        )
        st.plotly_chart(threshold_chart, use_container_width=True)
        st.caption(
            "Diese Gegenüberstellung wird live aus den geladenen Analyseergebnissen "
            "und derselben KPI-Funktion wie die übrigen Kennzahlen berechnet. "
            "15, 25 und 40 Minuten sind gewählte Vergleichswerte, keine amtlichen Standards."
        )
    else:
        st.info("Für den Freitag liegen nicht alle benötigten Zeitpunkte zur Zeitlimit-Analyse vor.")

    _render_temporal_sensitivity(data_dir)

    st.markdown("### Welche Daten stecken dahinter?")
    facts = [
        ("99.625", "Einwohner"),
        ("2.179", "Wohngebiete · 100 × 100 m"),
        ("597", "Haltestellen"),
        ("142.244", "Knoten im Fußwegenetz"),
        ("155.932", "Verbindungen im Fußwegenetz"),
        ("44.015", "berechnete Wegverbindungen"),
        ("156.888", "Zeit- und Gebietsdatensätze"),
    ]
    columns = st.columns(4, gap="medium")
    for index, (value, label) in enumerate(facts):
        with columns[index % 4]:
            st.metric(label, value)

    st.markdown("### Wie wurde die Qualität geprüft?")
    quality, data_quality = st.columns(2, gap="medium")
    with quality:
        st.metric("71", "Dashboardtests bestanden")
        st.caption("Letzter bestätigter CI-Lauf am 28.11.2026")
    with data_quality:
        st.metric("11", "Datenqualitätsprüfungen")
        st.caption("Laut Data-Engineering-Team")

    st.markdown("### Was kann die Analyse – und was nicht?")
    st.write(
        "Die Analyse bewertet den Zugang bis zum Einstieg in eine planmäßige Busabfahrt. "
        "Sie beschreibt nicht die anschließende Fahrt bis zum Ziel."
    )
    st.markdown(
        "- Tatsächliche Verspätungen und kurzfristige Ausfälle sind nicht modelliert.\n"
        "- Ein Zeitlimit von 15, 25 oder 40 Minuten ist ein gewählter Analysewert, kein offizieller Mobilitätsstandard.\n"
        "- Fehlende Angaben werden nicht als null Minuten und nicht automatisch als fehlendes Angebot behandelt.\n"
        "- Eine fehlende passende Abfahrt bedeutet: Im 60-Minuten-Analysehorizont und im untersuchten Gehbereich wurde keine geeignete Abfahrt gefunden.\n"
        "- Die Analyse zeigt mögliche Zugangshürden. Sie bewertet nicht die gesamte Qualität einer Reise."
    )

    st.markdown("### Datenquellen, Lizenzen und KI-Einsatz")
    st.markdown(
        "- **Busfahrpläne:** VRN (CC BY 4.0).\n"
        "- **Bevölkerung:** Zensus 2022 – Statistische Ämter des Bundes und der Länder (dl-de/by-2-0).\n"
        "- **Fußwegenetz und Kartengrundlage:** © OpenStreetMap-Mitwirkende (ODbL 1.0).\n"
        "- **KI-Unterstützung:** KI wurde bei der Entwicklung von Texten und Oberflächencode unterstützend eingesetzt. Die angezeigten Analysewerte stammen aus der Datenpipeline des Projektteams."
    )
    st.caption(
        "Die Datenquellen werden mit ihren jeweiligen Lizenzangaben ausgewiesen. "
        "Die Kartenansicht verwendet die OpenStreetMap-Kartengrundlage."
    )
