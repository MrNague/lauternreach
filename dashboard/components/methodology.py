"""Methodik, Datenbasis und Qualitätssicherung in verständlicher Sprache."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.utils.data_loader import distance_method_description, distance_method_label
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


def render_methodology(data: pd.DataFrame) -> None:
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
    if "dijkstra" in normalized_method or "fußwegenetz" in normalized_method or "netzwerkbasiert" in normalized_method:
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

    st.markdown("### Warum macht die Berechnungsmethode einen Unterschied?")
    comparison = pd.DataFrame(
        [
            {"Zeitpunkt": "Freitag · 12 Uhr", "Methode": "Luftlinie", "Betroffene Einwohner": 1858},
            {"Zeitpunkt": "Freitag · 12 Uhr", "Methode": "Fußwegenetz", "Betroffene Einwohner": 2639},
            {"Zeitpunkt": "Freitag · 23 Uhr", "Methode": "Luftlinie", "Betroffene Einwohner": 16849},
            {"Zeitpunkt": "Freitag · 23 Uhr", "Methode": "Fußwegenetz", "Betroffene Einwohner": 20735},
            {"Zeitpunkt": "Sonntag · 08 Uhr", "Methode": "Luftlinie", "Betroffene Einwohner": 21320},
            {"Zeitpunkt": "Sonntag · 08 Uhr", "Methode": "Fußwegenetz", "Betroffene Einwohner": 28477},
        ]
    )
    method_chart = px.bar(
        comparison,
        x="Zeitpunkt",
        y="Betroffene Einwohner",
        color="Methode",
        barmode="group",
        text="Betroffene Einwohner",
        color_discrete_map={"Luftlinie": "#AAB7C4", "Fußwegenetz": BLUE},
        labels={
            "Zeitpunkt": "Verglichener Zeitpunkt",
            "Betroffene Einwohner": "Einwohner ohne passenden Bus im 25-Minuten-Limit",
            "Methode": "Berechnung",
        },
    )
    method_chart.update_traces(texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False)
    method_chart.update_layout(
        height=390,
        margin={"l": 8, "r": 16, "t": 34, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": INK, "size": 12},
        yaxis={"rangemode": "tozero", "gridcolor": "#E4EAF0"},
        xaxis={"showgrid": False},
        legend_title_text="",
    )
    st.plotly_chart(method_chart, use_container_width=True)
    st.caption(
        "Quelle: vom Data-Engineering-Team bereitgestellter Modellvergleich. "
        "Die Balken zeigen betroffene Einwohner bei identischem 25-Minuten-Grenzwert; "
        "sie werden hier nicht neu berechnet."
    )
    st.write(
        "Am Sonntagmorgen weist das Fußwegenetz-Modell 7.157 mehr betroffene Einwohner "
        "aus als das Luftlinienmodell. Der Vergleich zeigt, warum eine gerade Linie "
        "die tatsächlichen Wege nicht vollständig abbildet."
    )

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
            font={"family": "Arial, sans-serif", "color": INK, "size": 12},
            yaxis={"rangemode": "tozero", "gridcolor": "#E4EAF0"},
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

    st.markdown("### Wie stabil sind die Ergebnisse?")
    sensitivity = pd.DataFrame(
        {
            "Zeitfenster": ["Freitagmittag", "Freitag · 23:00–23:45 Uhr"],
            "Durchschnitt betroffene Einwohner": [2584.75, 28180.50],
        }
    )
    sensitivity_chart = px.bar(
        sensitivity,
        x="Zeitfenster",
        y="Durchschnitt betroffene Einwohner",
        text="Durchschnitt betroffene Einwohner",
        color="Zeitfenster",
        color_discrete_sequence=[GREEN, AMBER],
        labels={
            "Zeitfenster": "Vier untersuchte Startzeitpunkte je Zeitfenster",
            "Durchschnitt betroffene Einwohner": "Durchschnittlich betroffene Einwohner",
        },
    )
    sensitivity_chart.update_traces(
        texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False
    )
    sensitivity_chart.update_layout(
        height=340,
        showlegend=False,
        margin={"l": 8, "r": 16, "t": 30, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": INK, "size": 12},
        yaxis={"rangemode": "tozero", "gridcolor": "#E4EAF0"},
        xaxis={"showgrid": False},
    )
    st.plotly_chart(sensitivity_chart, use_container_width=True)
    left, right = st.columns(2, gap="medium")
    with left:
        st.metric("Unterschied der Stichprobenmittel", "Faktor 10,9")
        st.caption("Vergleich der beiden Vierer-Stichproben")
    with right:
        st.metric("Höchster untersuchter Wert", "40.896")
        st.caption("Freitag um 23:30 Uhr")
    st.caption(
        "Quelle: vom Data-Engineering-Team bereitgestellte Sensitivitätsauswertung. "
        "Je Zeitfenster wurden vier Startzeitpunkte betrachtet. Die Ergebnisse sind "
        "Stichproben und keine Aussage für jede Minute des Tages."
    )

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
        st.metric("61", "automatisierte Softwaretests")
        st.caption("Projektstatus laut Team-Auswertung")
    with data_quality:
        st.metric("11", "Datenqualitätsprüfungen")
        st.caption("Projektstatus laut Data-Engineering-Team")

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
