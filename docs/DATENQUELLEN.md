# Datenquellen und Lizenzen

LauternReach basiert auf drei öffentlich zugänglichen Datenquellen, die räumlich und zeitlich miteinander verknüpft werden.

## 1. VRN – GTFS-Sollfahrplandaten

**Datenanbieter:** Verkehrsverbund Rhein-Neckar (VRN)

**Datenformat:** General Transit Feed Specification (GTFS)

**Feed-Version:** 19.11.2026

**Gültigkeitszeitraum:** 19.11.2026–31.12.2026

**Abrufdatum:** 28.11.2026

**Lizenz:** Creative Commons Namensnennung 4.0 International (CC BY 4.0)

**Verwendete Dateien:**

- stops.txt
- routes.txt
- trips.txt
- stop_times.txt
- calendar.txt
- calendar_dates.txt
- feed_info.txt

**Verwendungszweck:** Identifikation relevanter Bushaltepunkte, gültiger Fahrten und planmäßiger Abfahrtszeiten.

**Datenverarbeitung:** Räumliche Filterung, Auswahl des Busverkehrs, Kalenderaufbereitung und zeitabhängige Erreichbarkeitsberechnung.

**Einschränkungen:** Sollfahrplandaten bilden keine tatsächlichen Verspätungen oder kurzfristigen Fahrtausfälle ab.

**Quellen:**

- https://opendata.vrn.de/
- https://opendata.vrn.de/nutzungsbedingungen
- https://creativecommons.org/licenses/by/4.0/deed.de

## 2. Zensus 2022 – Bevölkerungsdaten

**Datenanbieter:** Statistische Ämter des Bundes und der Länder

**Datensatz:** Bevölkerungszahl in 100-Meter-Gitterzellen

**Zensusstichtag:** 15.05.2022

**Abrufdatum:** 28.11.2026

**Räumliche Auflösung:** 100 × 100 Meter

**Koordinatenreferenzsystem:** EPSG:3035

**Lizenz:** Datenlizenz Deutschland – Namensnennung – Version 2.0

**Verwendete Datei:** `Zensus2022_Bevoelkerungszahl_100m-Gitter.csv`

**Verwendungszweck:** Bevölkerungsgewichtete Auswertung der räumlichen und zeitlichen Buserreichbarkeit.

**Datenverarbeitung:** Filterung anhand der Stadtgrenze Kaiserslauterns, Koordinatentransformation und Verknüpfung mit den Erreichbarkeitsergebnissen.

**Ergebnis der Datenaufbereitung:** 2.179 Gitterzellen mit insgesamt 99.625 Einwohnern.

**Einschränkungen:** Die Daten entsprechen dem Zensusstichtag 2022. Bevölkerungsentwicklungen nach diesem Zeitpunkt sowie statistische Geheimhaltungsverfahren sind bei der Interpretation zu berücksichtigen.

**Quellen:**

- https://www.destatis.de/zensus2022
- https://www.destatis.de/static/DE/zensus/gitterdaten/Zensus2022_Bevoelkerungszahl.zip
- https://www.govdata.de/dl-de/by-2-0

## 3. OpenStreetMap – Fußwegenetz und Stadtgrenze

**Datenanbieter:** OpenStreetMap-Mitwirkende

**Bezugsquelle:** Geofabrik GmbH und Nominatim

**Abrufdatum:** 28.11.2026

**Datensatz:** OpenStreetMap-Extrakt Rheinland-Pfalz

**Datenformat:** OSM PBF

**Lizenz:** Open Data Commons Open Database License 1.0 (ODbL)

**Verwendungszweck:**

- Bestimmung des administrativen Untersuchungsgebiets.
- Aufbau eines gewichteten Fußwegenetzes.
- Berechnung modellierter Gehentfernungen mittels Dijkstra.

**Datenverarbeitung:** Räumliche Extraktion, Filterung potenziell begehbarer Wege, Graphkonstruktion und Berechnung kürzester Wege.

**Ergebnis der Netzwerkaufbereitung:**

- 142.244 Knoten
- 155.932 Kanten
- 44.015 gültige Wegverbindungen zwischen Bevölkerungszellen und Haltepunkten

**Einschränkungen:** Die Vollständigkeit und Aktualität der kartierten Wege können räumlich variieren. Das Modell berücksichtigt nicht sämtliche lokalen Zugangsrestriktionen, Hindernisse oder individuellen Mobilitätseinschränkungen.

**Quellen:**

- https://www.openstreetmap.org/copyright
- https://download.geofabrik.de/europe/germany/rheinland-pfalz.html
- https://opendatacommons.org/licenses/odbl/1-0/

## 4. Quellenangabe für Visualisierungen

Daten: Verkehrsverbund Rhein-Neckar (VRN), CC BY 4.0; Zensus 2022, Statistische Ämter des Bundes und der Länder, dl-de/by-2-0; © OpenStreetMap-Mitwirkende, ODbL 1.0.

Aufbereitung, Modellierung und Berechnung: LauternReach, 2026.

Alle dargestellten Erreichbarkeitskennzahlen sind eigene modellbasierte Berechnungen auf Grundlage der genannten Datenquellen.

## 5. Weitergabe und Reproduzierbarkeit

Die ursprünglichen Datenquellen behalten ihre jeweiligen Lizenzbedingungen.

Bei der Weitergabe abgeleiteter Daten sind insbesondere die Namensnennungspflichten sowie gegebenenfalls die Weitergabebedingungen der ODbL zu beachten.

Die Rohdaten werden aufgrund ihrer Größe nicht direkt im Git-Repository gespeichert. Die Datenverarbeitung erfolgt über dokumentierte Python-Module.
