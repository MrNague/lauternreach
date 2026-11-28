
"""Aufbereitung der GTFS-Fahrplandaten für Kaiserslautern."""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
GTFS = ROOT / "data" / "raw" / "gtfs"
PROCESSED = ROOT / "data" / "processed"

ANALYSIS_DATES = [
    date(2026, 11, 27),
    date(2026, 11, 28),
    date(2026, 11, 29),
]

WEEKDAYS = [
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


def active_services(
    day: date,
    calendar: pd.DataFrame,
    exceptions: pd.DataFrame,
) -> set[str]:
    """Ermittelt alle gültigen Verkehrsangebote eines Betriebstages."""

    day_code = int(day.strftime("%Y%m%d"))
    weekday = WEEKDAYS[day.weekday()]

    mask = (
        (calendar["start_date"] <= day_code)
        & (calendar["end_date"] >= day_code)
        & (calendar[weekday] == 1)
    )

    services = set(calendar.loc[mask, "service_id"])

    daily_exceptions = exceptions.loc[
        exceptions["date"] == day_code
    ]

    added = set(
        daily_exceptions.loc[
            daily_exceptions["exception_type"] == 1,
            "service_id",
        ]
    )

    removed = set(
        daily_exceptions.loc[
            daily_exceptions["exception_type"] == 2,
            "service_id",
        ]
    )

    return (services | added) - removed


def load_local_departures() -> pd.DataFrame:
    """Filtert lokale Bushaltepunkte und planmäßige Abfahrten."""

    stops = pd.read_parquet(
        PROCESSED / "stops_kl.parquet"
    )

    stop_ids = set(stops["stop_id"].astype(str))

    routes = pd.read_csv(
        GTFS / "routes.txt",
        dtype={"route_id": str},
        encoding="utf-8-sig",
    )

    # GTFS-Verkehrsmitteltyp 3 entspricht dem Busverkehr.
    bus_routes = routes.loc[
        routes["route_type"] == 3,
        ["route_id", "route_short_name"],
    ]

    trips = pd.read_csv(
        GTFS / "trips.txt",
        dtype=str,
        encoding="utf-8-sig",
        usecols=["trip_id", "route_id", "service_id"],
    )

    trips = trips.merge(
        bus_routes,
        on="route_id",
        how="inner",
    )

    trip_ids = set(trips["trip_id"])

    parts = []

    for chunk in pd.read_csv(
        GTFS / "stop_times.txt",
        chunksize=250_000,
        encoding="utf-8-sig",
        dtype={
            "trip_id": str,
            "stop_id": str,
            "departure_time": str,
        },
        usecols=[
            "trip_id",
            "stop_id",
            "departure_time",
            "pickup_type",
        ],
    ):
        mask = (
            chunk["stop_id"].isin(stop_ids)
            & chunk["trip_id"].isin(trip_ids)
            & chunk["pickup_type"].fillna(0).eq(0)
        )

        parts.append(
            chunk.loc[mask].copy()
        )

    departures = pd.concat(parts, ignore_index=True)

    departures = departures.merge(
        trips,
        on="trip_id",
        how="inner",
    )

    # GTFS erlaubt Uhrzeiten nach Mitternacht,
    # beispielsweise 25:15:00.
    times = departures["departure_time"].str.extract(
        r"^(\d+):([0-5]\d):([0-5]\d)$"
    )

    times = times.apply(pd.to_numeric, errors="coerce")

    departures["departure_seconds"] = (
        times[0] * 3600
        + times[1] * 60
        + times[2]
    )

    invalid = departures["departure_seconds"].isna()

    print(
        f"Ungültige Abfahrtszeiten: {invalid.sum()}"
    )

    departures = departures.loc[~invalid].copy()

    departures["departure_seconds"] = (
        departures["departure_seconds"].astype(int)
    )

    print(
        f"Lokale Fahrplaneinträge: {len(departures):,}"
    )

    return departures


def build_schedule() -> pd.DataFrame:
    """Erzeugt kalenderbezogene Abfahrtsdaten."""

    calendar = pd.read_csv(
        GTFS / "calendar.txt",
        dtype={"service_id": str},
        encoding="utf-8-sig",
    )

    exceptions = pd.read_csv(
        GTFS / "calendar_dates.txt",
        dtype={"service_id": str},
        encoding="utf-8-sig",
    )

    departures = load_local_departures()

    # Benachbarte Betriebstage berücksichtigen,
    # insbesondere Fahrten nach Mitternacht.
    service_days = set()

    for day in ANALYSIS_DATES:
        service_days.update(
            [
                day - timedelta(days=1),
                day,
                day + timedelta(days=1),
            ]
        )

    results = []

    for day in sorted(service_days):
        services = active_services(
            day, calendar, exceptions
        )

        daily = departures.loc[
            departures["service_id"].isin(services)
        ].copy()

        daily["service_date"] = day.isoformat()

        daily["departure_datetime"] = (
            pd.Timestamp(day)
            + pd.to_timedelta(
                daily["departure_seconds"],
                unit="s",
            )
        )

        daily["date"] = (
            daily["departure_datetime"]
            .dt.strftime("%Y-%m-%d")
        )

        daily["hour"] = (
            daily["departure_datetime"].dt.hour
        )

        results.append(daily)

    schedule = pd.concat(
        results, ignore_index=True
    )

    schedule = schedule.drop_duplicates(
        subset=[
            "service_date",
            "trip_id",
            "stop_id",
            "departure_datetime",
        ]
    )

    schedule = schedule.sort_values(
        ["stop_id", "departure_datetime"]
    ).reset_index(drop=True)

    return schedule


def main() -> None:
    """Speichert den lokalen Fahrplan und prüft die Ergebnisse."""

    schedule = build_schedule()

    if schedule.empty:
        raise ValueError(
            "Keine gültigen Abfahrten gefunden."
        )

    output = PROCESSED / "departures_kl.parquet"

    schedule.to_parquet(
        output,
        index=False,
    )

    print("\n=== Fahrplanstatistik ===")

    for day in ANALYSIS_DATES:
        daily = schedule.loc[
            schedule["date"] == day.isoformat()
        ]

        evening = daily.loc[daily["hour"] >= 20]

        print(f"\nDatum: {day}")
        print(f"Abfahrten: {len(daily):,}")
        print(
            f"Bediente Haltepunkte: "
            f"{daily['stop_id'].nunique()}"
        )
        print(
            f"Abfahrten ab 20 Uhr: {len(evening):,}"
        )
        print(
            f"Haltepunkte ab 20 Uhr: "
            f"{evening['stop_id'].nunique()}"
        )

        hourly = (
            daily.groupby("hour")
            .size()
            .reindex(range(24), fill_value=0)
        )

        print("\nAbfahrten je Stunde:")
        print(hourly.to_string())

    print(f"\nExport: {output.name}")
    print("Fahrplanaufbereitung abgeschlossen.")


if __name__ == "__main__":
    main()
