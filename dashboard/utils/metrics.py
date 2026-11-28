"""Nachvollziehbare, bevölkerungsgewichtete Kennzahlen für einen einzelnen Zeitpunkt."""

from __future__ import annotations

import pandas as pd


def _validate_snapshot(data: pd.DataFrame) -> None:
    """Stellt sicher, dass jede Zelle in einem Zeitpunkt nur einmal gezählt wird."""
    if data.empty:
        raise ValueError("Für diesen Zeitpunkt liegen keine Daten vor.")
    if data["cell_id"].duplicated().any():
        raise ValueError("Eine Bevölkerungszelle ist im Zeitpunkt mehrfach vorhanden.")


def _validate_threshold(threshold: int) -> None:
    """Verhindert negative oder nicht ganzzahlige Zugangszeitgrenzen."""
    if isinstance(threshold, bool) or int(threshold) != threshold or threshold < 0:
        raise ValueError("Der Grenzwert muss eine nicht-negative ganze Minutenzahl sein.")


def calculate_kpis(data: pd.DataFrame, threshold: int) -> dict[str, float | int]:
    """Berechnet Erreichbarkeit und Einwohnerzahlen ohne Mehrfachzählung über Stunden."""
    _validate_snapshot(data)
    _validate_threshold(threshold)
    snapshot = data.copy()
    population = snapshot["population"].astype(float)
    offered = snapshot["service_available"].astype(bool)
    access_known = snapshot["access_time_min"].notna()

    # Kein Angebot ist ein bekannter Zustand; fehlende Zugangszeit bei verfügbarem
    # Angebot bleibt dagegen unbekannt und wird nicht als betroffene Person gewertet.
    known = (~offered) | (offered & access_known)
    reachable = offered & access_known & snapshot["access_time_min"].le(threshold)
    affected = known & ~reachable
    valid_mean = offered & access_known

    total_population = int(population.sum())
    known_population = int(population.loc[known].sum())
    reachable_population = int(population.loc[reachable].sum())
    affected_population = int(population.loc[affected].sum())
    missing_population = total_population - known_population
    mean_access = (
        float((population.loc[valid_mean] * snapshot.loc[valid_mean, "access_time_min"]).sum()
              / population.loc[valid_mean].sum())
        if population.loc[valid_mean].sum() > 0
        else float("nan")
    )

    return {
        "total_population": total_population,
        "known_population": known_population,
        "missing_population": missing_population,
        "reachable_population": reachable_population,
        "affected_population": affected_population,
        # Der Nenner ist die gesamte analysierte Bevölkerung. Fehlende Werte werden
        # nicht als betroffen gewertet, aber auch nicht als bestätigte Erreichbarkeit.
        "accessibility_pct": (
            reachable_population / total_population * 100 if total_population else 0.0
        ),
        "weighted_mean_access_min": mean_access,
    }


def comparison_by_cell(
    reference: pd.DataFrame,
    selected: pd.DataFrame,
    threshold: int,
) -> pd.DataFrame:
    """Vergleicht zwei Zeitpunkte zellweise und markiert neu betroffene Einwohner."""
    _validate_snapshot(reference)
    _validate_snapshot(selected)
    _validate_threshold(threshold)

    reference_cells = set(reference["cell_id"].astype(str))
    selected_cells = set(selected["cell_id"].astype(str))
    if reference_cells != selected_cells:
        raise ValueError(
            "Tagesreferenz und ausgewählte Uhrzeit müssen dieselbe Menge an Bevölkerungszellen enthalten. "
            "Fehlende Zell-Zeit-Kombinationen müssen als fehlende Daten explizit abgebildet werden."
        )
    if "date" in reference.columns and "date" in selected.columns:
        reference_dates = set(reference["date"].astype(str))
        selected_dates = set(selected["date"].astype(str))
        if reference_dates != selected_dates:
            raise ValueError("Der Tagesvergleich muss innerhalb desselben Kalendertags erfolgen.")

    population_reference = reference.set_index("cell_id")["population"].sort_index()
    population_selected = selected.set_index("cell_id")["population"].sort_index()
    if not population_reference.equals(population_selected):
        raise ValueError("Die Einwohnerzahl einer Bevölkerungszelle muss im Tagesvergleich konstant bleiben.")

    base = reference[["cell_id", "population", "service_available", "access_time_min"]].rename(
        columns={
            "population": "population_reference",
            "service_available": "service_available_reference",
            "access_time_min": "access_time_reference",
        }
    )
    current = selected[["cell_id", "population", "service_available", "access_time_min"]].rename(
        columns={
            "population": "population_selected",
            "service_available": "service_available",
            "access_time_min": "access_time_selected",
        }
    )
    result = base.merge(current, on="cell_id", how="inner", validate="one_to_one")
    result["population"] = result["population_selected"]

    current_known = (~result["service_available"]) | (
        result["service_available"] & result["access_time_selected"].notna()
    )
    base_reachable = (
        result["service_available_reference"].astype(bool)
        & result["access_time_reference"].notna()
        & result["access_time_reference"].le(threshold)
    )
    current_reachable = (
        result["service_available"].astype(bool)
        & result["access_time_selected"].notna()
        & result["access_time_selected"].le(threshold)
    )
    reference_known = (~result["service_available_reference"].astype(bool)) | (
        result["service_available_reference"].astype(bool)
        & result["access_time_reference"].notna()
    )

    # Keep unknown observations separate: a NaN is not a loss of service.
    transition = pd.Series("Keine Daten", index=result.index, dtype="string")
    transition.loc[base_reachable & current_reachable] = "Weiterhin erreichbar"
    transition.loc[base_reachable & current_known & ~current_reachable] = "Neu betroffen"
    transition.loc[
        reference_known & ~base_reachable & current_known & ~current_reachable
    ] = "Bereits betroffen"
    transition.loc[reference_known & ~base_reachable & current_reachable] = (
        "Verbesserte Erreichbarkeit"
    )
    result["transition_status"] = transition

    # The enriched release provides explicit, precomputed transitions against
    # the noon reference. Use those only at their fixed 25-minute definition;
    # other interactive thresholds continue to be calculated from access times.
    flag_columns = {
        "remains_accessible": "Weiterhin erreichbar",
        "newly_affected": "Neu betroffen",
        "already_affected": "Bereits betroffen",
        "improved": "Verbesserte Erreichbarkeit",
    }
    if threshold == 25 and all(column in selected.columns for column in flag_columns):
        selected_flags = (
            selected.set_index("cell_id")[list(flag_columns)]
            .reindex(result["cell_id"].astype(str))
        )
        explicit_transition = pd.Series(
            "Keine Daten", index=result.index, dtype="string"
        )
        for flag, label in flag_columns.items():
            explicit_transition.loc[selected_flags[flag].fillna(False).to_numpy()] = label
        result["transition_status"] = explicit_transition

    result["additional_affected_population"] = result["population"].where(
        base_reachable & current_known & ~current_reachable, 0
    )
    result["newly_without_service"] = (
        base_reachable & ~result["service_available"].astype(bool)
    )
    result["severity_score"] = 0.0
    no_service = ~result["service_available"].astype(bool)
    over_limit = result["service_available"].astype(bool) & result["access_time_selected"].gt(threshold)
    result.loc[no_service, "severity_score"] = 60.0
    result.loc[over_limit, "severity_score"] = (
        result.loc[over_limit, "access_time_selected"] - threshold + 25.0
    )
    missing = result["service_available"].astype(bool) & result["access_time_selected"].isna()
    result.loc[missing, "severity_score"] = float("nan")
    result["known_at_selected_time"] = current_known
    return result


def get_hourly_metrics(data: pd.DataFrame, selected_date: str, threshold: int) -> pd.DataFrame:
    """Erstellt eine Kennzahlenreihe; Einwohner werden pro Stunde nur einmal gezählt."""
    rows: list[dict[str, float | int]] = []
    day = data.loc[data["date"].astype(str) == str(selected_date)]
    for hour, snapshot in day.groupby("hour", sort=True):
        metrics = calculate_kpis(snapshot, threshold)
        rows.append(
            {
                "hour": int(hour),
                "accessibility_pct": float(metrics["accessibility_pct"]),
                "affected_population": int(metrics["affected_population"]),
            }
        )
    return pd.DataFrame(rows)
