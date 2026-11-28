
"""Einlesen und räumliche Aufbereitung der LauternReach-Daten."""

from pathlib import Path

import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

GTFS = RAW / "gtfs"
ZENSUS = RAW / "zensus"

CRS_WGS84 = "EPSG:4326"
CRS_METRIC = "EPSG:3035"

STOP_BUFFER_M = 1000


def load_boundary() -> gpd.GeoDataFrame:
    """Lädt die administrative Stadtgrenze von Kaiserslautern."""

    boundary = gpd.read_file(
        RAW / "kaiserslautern_boundary.geojson"
    ).to_crs(CRS_METRIC)

    print("\n=== Stadtgrenze ===")
    print(f"Fläche: {boundary.area.sum() / 1e6:.2f} km²")
    print(f"CRS: {boundary.crs}")

    return boundary


def load_population(
    boundary: gpd.GeoDataFrame,
) -> gpd.GeoDataFrame:
    """Lädt die Einwohnerzahlen innerhalb der Stadtgrenze."""

    path = ZENSUS / "Zensus2022_Bevoelkerungszahl_100m-Gitter.csv"

    min_x, min_y, max_x, max_y = boundary.total_bounds

    parts = []

    for chunk in pd.read_csv(
        path,
        sep=";",
        chunksize=250_000,
        encoding="utf-8-sig",
    ):
        chunk = chunk.rename(
            columns={
                "GITTER_ID_100m": "cell_id",
                "x_mp_100m": "x",
                "y_mp_100m": "y",
                "Einwohner": "population",
            }
        )

        chunk["population"] = pd.to_numeric(
            chunk["population"], errors="coerce"
        )

        mask = (
            chunk["x"].between(min_x, max_x)
            & chunk["y"].between(min_y, max_y)
        )

        parts.append(chunk.loc[mask].copy())

    population = pd.concat(parts, ignore_index=True)

    cells = gpd.GeoDataFrame(
        population,
        geometry=gpd.points_from_xy(
            population["x"],
            population["y"],
        ),
        crs=CRS_METRIC,
    )

    cells = gpd.sjoin(
        cells,
        boundary[["geometry"]],
        predicate="intersects",
        how="inner",
    ).drop(columns="index_right")

    invalid = cells["population"].isna() | (cells["population"] < 0)

    print(f"Ungültige Einwohnerwerte: {invalid.sum()}")

    cells = cells.loc[~invalid].copy()
    cells = cells.drop_duplicates(subset="cell_id")
    cells = cells.reset_index(drop=True)

    geographic = cells.to_crs(CRS_WGS84)

    cells["latitude"] = geographic.geometry.y
    cells["longitude"] = geographic.geometry.x

    print("\n=== Bevölkerungsdaten ===")
    print(f"Gitterzellen: {len(cells):,}")
    print(f"Einwohner: {cells['population'].sum():,.0f}")

    return cells


def load_stops(
    boundary: gpd.GeoDataFrame,
) -> gpd.GeoDataFrame:
    """Lädt Haltestellen im Stadtgebiet und dessen Umgebung."""

    stops = pd.read_csv(
        GTFS / "stops.txt",
        dtype={"stop_id": str},
        encoding="utf-8-sig",
    )

    stops["stop_lat"] = pd.to_numeric(
        stops["stop_lat"], errors="coerce"
    )
    stops["stop_lon"] = pd.to_numeric(
        stops["stop_lon"], errors="coerce"
    )

    stops = stops.dropna(subset=["stop_lat", "stop_lon"])

    # Nur Haltepunkte, keine übergeordneten Stationen.
    stops = stops.loc[
        stops["location_type"].fillna(0).eq(0)
    ].copy()

    stops = gpd.GeoDataFrame(
        stops,
        geometry=gpd.points_from_xy(
            stops["stop_lon"],
            stops["stop_lat"],
        ),
        crs=CRS_WGS84,
    ).to_crs(CRS_METRIC)

    # Grenznahe Haltestellen können ebenfalls relevant sein.
    search_area = boundary.geometry.union_all().buffer(STOP_BUFFER_M)

    stops = stops.loc[
        stops.geometry.intersects(search_area)
    ].copy()

    stops = stops.reset_index(drop=True)

    print("\n=== Haltestellen ===")
    print(f"Relevante Haltepunkte: {len(stops):,}")

    print(
        stops[
            ["stop_id", "stop_name", "stop_lat", "stop_lon"]
        ].head(10).to_string(index=False)
    )

    return stops


def main() -> None:
    """Führt die räumliche Datenaufbereitung aus."""

    PROCESSED.mkdir(parents=True, exist_ok=True)

    boundary = load_boundary()
    population = load_population(boundary)
    stops = load_stops(boundary)

    population.to_parquet(
        PROCESSED / "population_kl.parquet",
        index=False,
    )

    stops.to_parquet(
        PROCESSED / "stops_kl.parquet",
        index=False,
    )

    print("\n=== Datenexport ===")
    print("population_kl.parquet")
    print("stops_kl.parquet")
    print("\nRäumliche Datenaufbereitung abgeschlossen.")


if __name__ == "__main__":
    main()
