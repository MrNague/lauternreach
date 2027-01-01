# LauternReach — Day & After Dark

**Gleiche Stadt. Gleicher Wohnort. Andere Uhrzeit.**

Eine bevölkerungsgewichtete, zeitabhängige Analyse der Buserreichbarkeit in Kaiserslautern.

Entwickelt im Rahmen des Hackathons an der 42 Kaiserslautern am 28. November 2026.

## Motivation

Eine Haltestelle in der Nähe bedeutet nicht automatisch gute Mobilität. Entscheidend ist auch, wann ein Bus tatsächlich laut Fahrplan abfährt und wie lange der Fußweg zur Haltestelle dauert.

LauternReach untersucht deshalb nicht nur die räumliche, sondern auch die zeitliche Erreichbarkeit des Busverkehrs in Kaiserslautern.

## Zentrale Erkenntnis

Am Freitagmittag erreichen nach unserem Modell 97,35 % der untersuchten Bevölkerung innerhalb von 25 Minuten eine Busabfahrt. Um 23 Uhr sind es nur noch 79,19 %.

Damit kann um 23 Uhr etwa jeder fünfte Einwohner innerhalb von 25 Minuten keine geeignete Busabfahrt erreichen.

## Ergebnisse

| Kennzahl                   |    Ergebnis |
| -------------------------- | ----------: |
| Analysierte Einwohner      |      99.625 |
| Bevölkerungszellen         |       2.179 |
| Räumliche Auflösung        | 100 × 100 m |
| Untersuchte Haltepunkte    |         597 |
| Netzwerkknoten             |     142.244 |
| Netzwerkkanten             |     155.932 |
| Berechnete Wegverbindungen |      44.015 |
| Reguläre Analysezeitpunkte |          72 |
| Analysedatensätze          |     156.888 |
| Unit-Tests                 |         9/9 |
| Datenqualitätsprüfungen    |       11/11 |

## Funktionsweise

LauternReach kombiniert drei Datenquellen:

- VRN-GTFS-Fahrplandaten
- Zensus 2022 – Bevölkerungsdaten im 100-Meter-Gitter
- OpenStreetMap – Fußwegenetz und Stadtgrenze

Mithilfe des Dijkstra-Algorithmus werden modellierte Gehentfernungen zwischen Bevölkerungszellen und Haltepunkten berechnet.

Eine binäre Suche in den sortierten Fahrplandaten bestimmt anschließend die frühestmögliche erreichbare Busabfahrt.

Die Ergebnisse werden bevölkerungsgewichtet ausgewertet und für eine interaktive Visualisierung bereitgestellt.

## Technologie

Python 3.11, pandas, NumPy, GeoPandas, SciPy, NetworkX, PyOsmium, PyArrow, Streamlit, Folium, Plotly, pytest, uv und Git.

## Installation

```bash
git clone https://github.com/MrNague/lauternreach.git
cd lauternreach
uv sync
```

## Datenverarbeitung

Nach Bereitstellung der erforderlichen Rohdaten:

```bash
uv run python src/ingestion.py
uv run python src/schedule.py
uv run python src/network.py
uv run python src/network_access.py
uv run python src/accessibility.py
uv run python src/metrics.py
uv run python src/validation.py
uv run python src/sensitivity.py
```

Der Methodenvergleich setzt zusätzlich die zuvor separat erzeugten Ergebnisse des Luftlinienmodells im Verzeichnis `data/baseline/` voraus.

## Qualitätssicherung

```bash
uv run python -m pytest tests/ -v
uv run python src/validation.py
```

## Grenzen der Analyse

LauternReach ist ein datenbasiertes Analysemodell und kein Echtzeit-Navigationssystem.

Die Berechnung berücksichtigt planmäßige Busabfahrten, eine konstante Gehgeschwindigkeit von 4 km/h und eine maximale modellierte Gehstrecke von 1.000 Metern.

Verspätungen, individuelle Mobilitätseinschränkungen, vollständige Barrierefreiheit und die Erreichbarkeit konkreter Reiseziele werden nicht untersucht.

## Dokumentation

- [Methodik](docs/METHODIK.md)
- [Datenquellen](docs/DATENQUELLEN.md)
- [Ergebnisse](docs/ERGEBNISSE.md)

## Ziel

LauternReach soll Bürgern, Verkehrsplanern und kommunalen Entscheidungsträgern helfen, räumliche und zeitliche Mobilitätslücken besser zu erkennen.
## Mobility Lab

LauternReach untersucht zusätzlich hypothetische
Verbesserungen des bestehenden Busangebots.

- Simulation von 1.890 Fahrtszenarien
- Bevölkerungsgewichtete Maximum-Coverage-Optimierung
- Räumlicher Vorher-Nachher-Vergleich
- Analyse des marginalen und kumulativen Nutzens

Die vollständige Beschreibung der Methodik,
Ergebnisse und Einschränkungen befindet sich in
[Mobility Lab](docs/MOBILITY_LAB.md).

## Lizenz

Code: [MIT](LICENSE). Die verwendeten Daten (VRN, Zensus 2022, OpenStreetMap) behalten ihre eigenen Lizenzen.
