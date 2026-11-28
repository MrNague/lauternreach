"""Kernaussage und alltagsnahe Einordnung für die Dashboard-Auswahl."""

from __future__ import annotations

from collections.abc import Mapping

import streamlit as st


def _format_population(value: float | int) -> str:
    return f"{int(value):,}".replace(",", ".")


def _format_percent(value: float | int) -> str:
    return f"{float(value):.1f}".replace(".", ",") + " %"


def _format_percentage_points(value: float | int) -> str:
    return f"{float(value):.1f}".replace(".", ",") + " Prozentpunkte"


def build_story_insight(
    current: Mapping[str, float | int],
    reference: Mapping[str, float | int],
    selected_hour: int,
    reference_hour: int,
    threshold: int,
    after_dark: bool,
    synthetic: bool,
) -> tuple[str, str]:
    """Erzeugt eine belegte, filterabhängige Kernaussage samt Datenabdeckung."""
    source = (
        "Synthetisches Beispielszenario"
        if synthetic
        else "Ausgewählter Datensatz"
    )
    total = int(current["total_population"])
    known = int(current["known_population"])
    coverage = known / total * 100 if total else 0.0
    reachable = int(current["reachable_population"])
    affected = int(current["affected_population"])

    if not after_dark:
        headline = (
            f"{source}: Um {selected_hour:02d}:00 Uhr haben "
            f"{_format_percent(current['accessibility_pct'])} der analysierten "
            f"Bevölkerung bestätigten ÖPNV-Zugang innerhalb von {threshold} Minuten."
        )
        detail = (
            f"{_format_population(reachable)} von {_format_population(total)} "
            f"analysierten Einwohnern sind innerhalb des Grenzwerts erreichbar. "
            f"{_format_population(affected)} gelten als betroffen. "
            f"Datenabdeckung: {_format_percent(coverage)}."
        )
        return headline, detail

    if selected_hour == reference_hour:
        headline = (
            f"{source}: {selected_hour:02d}:00 Uhr ist zugleich die Tagesreferenz."
        )
        detail = (
            "Wähle eine andere Uhrzeit, um die Veränderung gegenüber der "
            "Tagesreferenz zu sehen. "
            f"Aktuelle Erreichbarkeit: {_format_percent(current['accessibility_pct'])}; "
            f"Datenabdeckung: {_format_percent(coverage)}."
        )
        return headline, detail

    change = float(current["accessibility_pct"]) - float(reference["accessibility_pct"])
    if change < -0.05:
        trend = f"sinkt um {_format_percentage_points(abs(change))}"
    elif change > 0.05:
        trend = f"steigt um {_format_percentage_points(change)}"
    else:
        trend = "bleibt nahezu unverändert"

    headline = f"{source}: Die bestätigte Erreichbarkeit {trend}."
    detail = (
        f"{reference_hour:02d}:00 Uhr: {_format_percent(reference['accessibility_pct'])} "
        f"→ {selected_hour:02d}:00 Uhr: {_format_percent(current['accessibility_pct'])} "
        f"(Grenzwert: {threshold} Minuten)."
    )
    additional = int(current.get("additional_affected_population", 0))
    if additional:
        detail += (
            f" Für {_format_population(additional)} Einwohner in zuvor erreichbaren "
            "Zellen gilt der Grenzwert jetzt nicht mehr oder es besteht kein Angebot."
        )
    else:
        detail += " In zuvor erreichbaren Zellen sind keine Einwohner neu außerhalb des Grenzwerts."
    detail += f" Datenabdeckung zur ausgewählten Uhrzeit: {_format_percent(coverage)}."
    return headline, detail


def build_everyday_explanation(
    current: Mapping[str, float | int],
    reference: Mapping[str, float | int],
    selected_hour: int,
    reference_hour: int,
    threshold: int,
    after_dark: bool,
    synthetic: bool,
) -> tuple[str, str]:
    """Übersetzt Kennzahlen in Alltagssprache, ohne die Aussage zu überdehnen."""
    source = (
        "Im synthetischen Beispielszenario"
        if synthetic
        else "Im ausgewählten Datensatz"
    )

    if after_dark and selected_hour == reference_hour:
        message = (
            f"Du schaust gerade auf die Tagesreferenz um {reference_hour:02d}:00 Uhr. "
            "Wähle eine andere Uhrzeit, um zu sehen, wie sich der Zugang am späteren "
            "Tag verändert."
        )
    elif after_dark:
        change = float(current["accessibility_pct"]) - float(reference["accessibility_pct"])
        additional = int(current.get("additional_affected_population", 0))
        if change < -0.05 and additional > 0:
            message = (
                f"{source} liegen um {selected_hour:02d}:00 Uhr Bevölkerungszellen mit "
                f"insgesamt {_format_population(additional)} Einwohnern nicht mehr "
                f"innerhalb der {threshold}-Minuten-Grenze, die sie um "
                f"{reference_hour:02d}:00 Uhr noch eingehalten haben – oder dort gibt "
                "es kein passendes Abfahrtangebot."
            )
        elif change > 0.05:
            message = (
                f"{source} ist der Zugang um {selected_hour:02d}:00 Uhr im Vergleich "
                f"zu {reference_hour:02d}:00 Uhr für einen größeren Bevölkerungsanteil "
                f"innerhalb von {threshold} Minuten möglich "
                f"(plus {_format_percentage_points(change)})."
            )
        else:
            message = (
                f"{source} unterscheidet sich der Zugang um {selected_hour:02d}:00 Uhr "
                f"nur wenig von der Tagesreferenz um {reference_hour:02d}:00 Uhr."
            )
    else:
        message = (
            f"Wenn du um {selected_hour:02d}:00 Uhr losmöchtest, zeigt dieser Wert, "
            f"für welchen Anteil der Bevölkerung ein passendes Abfahrtangebot innerhalb "
            f"von {threshold} Minuten erreichbar ist: "
            f"{_format_percent(current['accessibility_pct'])}."
        )

    caveat = (
        "Gemeint ist nur der Zugang bis zum Einstieg – also Fußweg plus Wartezeit "
        "bis zu einer passenden Abfahrt. Die anschließende Fahrt und die Dauer bis "
        "zum eigentlichen Ziel sind hier nicht enthalten."
    )
    return message, caveat


def render_story_insight(
    current: Mapping[str, float | int],
    reference: Mapping[str, float | int],
    selected_hour: int,
    reference_hour: int,
    threshold: int,
    after_dark: bool,
    synthetic: bool,
) -> None:
    """Zeigt die Kernaussage vor den Detail-KPIs."""
    headline, detail = build_story_insight(
        current=current,
        reference=reference,
        selected_hour=selected_hour,
        reference_hour=reference_hour,
        threshold=threshold,
        after_dark=after_dark,
        synthetic=synthetic,
    )
    st.markdown("## Auf einen Blick")
    st.markdown(f"**{headline}**")
    st.caption(detail)


def render_everyday_explanation(
    current: Mapping[str, float | int],
    reference: Mapping[str, float | int],
    selected_hour: int,
    reference_hour: int,
    threshold: int,
    after_dark: bool,
    synthetic: bool,
) -> None:
    """Zeigt die alltagsnahe Bedeutung mitsamt einer klaren Abgrenzung."""
    message, caveat = build_everyday_explanation(
        current=current,
        reference=reference,
        selected_hour=selected_hour,
        reference_hour=reference_hour,
        threshold=threshold,
        after_dark=after_dark,
        synthetic=synthetic,
    )
    with st.container(border=True):
        st.markdown("### Was bedeutet das im Alltag?")
        st.write(message)
        st.caption(caveat)
