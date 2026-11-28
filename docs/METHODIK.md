# Wissenschaftliche Methodik

## 1. Forschungsfrage

Wie verändert sich die räumliche und zeitliche Erreichbarkeit des Busverkehrs für die Bevölkerung Kaiserslauterns im Tagesverlauf und zwischen Werktagen und Wochenendtagen?

## 2. Untersuchungsgebiet

Das Untersuchungsgebiet umfasst die administrative Stadtfläche Kaiserslauterns von rund 139,68 km².

Die Bevölkerungsdaten werden anhand der Mittelpunkte der 100-Meter-Gitterzellen räumlich gefiltert.

Insgesamt umfasst die Analyse 2.179 Bevölkerungszellen mit 99.625 Einwohnern gemäß Zensus 2022.

Haltepunkte außerhalb der Stadtgrenze werden innerhalb eines zusätzlichen Puffers von 1.000 Metern berücksichtigt.

## 3. Untersuchungszeitraum

- Freitag, 27. November 2026
- Samstag, 28. November 2026
- Sonntag, 29. November 2026

Pro Tag werden 24 stündliche Startzeitpunkte untersucht. Daraus ergeben sich insgesamt 72 reguläre Analysezeitpunkte.

## 4. Modellparameter

| Parameter                          | Wert       |
| ---------------------------------- | ---------- |
| Gehgeschwindigkeit                 | 4 km/h     |
| Maximale Gehstrecke                | 1.000 m    |
| Maximale Netzwerkzuordnungsdistanz | 200 m      |
| Analysehorizont                    | 60 Minuten |
| Zentrale Zugangszeitschwelle       | 25 Minuten |
| Tagesreferenz                      | 12:00 Uhr  |
| Verkehrsmittel                     | Bus        |
| Koordinatenreferenzsystem          | EPSG:3035  |

Die Parameter sind Modellannahmen und keine verbindlichen verkehrsplanerischen Standards.

## 5. Fahrplanaufbereitung

Die GTFS-Dateien werden anhand der relevanten Haltepunkte und Buslinien gefiltert.

Die Gültigkeit der Fahrten wird mithilfe der Dateien `calendar.txt` und `calendar_dates.txt` bestimmt.

Abfahrten nach Mitternacht werden unter Berücksichtigung des jeweiligen Betriebstages verarbeitet.

Es werden reguläre Einstiegsmöglichkeiten berücksichtigt. Andere Verkehrsmittel und bedarfsabhängige Einstiegsangebote sind nicht Bestandteil der Analyse.

## 6. Räumliche Modellierung

Aus OpenStreetMap wird ein gewichteter, ungerichteter Graph potenziell begehbarer Straßen und Wege aufgebaut.

Die Knoten repräsentieren räumliche Wegpunkte. Die Kantengewichte entsprechen den berechneten metrischen Entfernungen.

Bevölkerungszellen und Haltepunkte werden mithilfe eines KD-Trees dem jeweils nächstgelegenen Netzwerkknoten zugeordnet.

Der Dijkstra-Algorithmus bestimmt die kürzesten gewichteten Wege innerhalb der maximalen Gehstrecke.

Anschlussentfernungen zwischen den ursprünglichen Koordinaten und den Netzwerkknoten werden zusätzlich berücksichtigt.

## 7. Zeitabhängige Erreichbarkeit

Die Zugangszeit setzt sich aus Gehzeit und Wartezeit zusammen.

**Zugangszeit = Gehzeit + Wartezeit**

Für jeden räumlich erreichbaren Haltepunkt wird zunächst die Ankunftszeit berechnet.

Anschließend wird mittels binärer Suche die nächste planmäßige Busabfahrt nach der Ankunft bestimmt.

Aus allen gültigen Haltepunkten wird die Verbindung mit der geringsten gesamten Zugangszeit ausgewählt.

Der geografisch nächstgelegene Haltepunkt ist deshalb nicht zwangsläufig die optimale Wahl.

## 8. Bevölkerungsgewichtete Auswertung

Jede Gitterzelle wird entsprechend ihrer Einwohnerzahl gewichtet.

Eine Zelle gilt im zentralen Modell als erreichbar, wenn innerhalb von höchstens 25 Minuten eine geeignete Busabfahrt erreicht werden kann.

Die Erreichbarkeitsquote ergibt sich aus dem Verhältnis der Einwohner in erreichbaren Zellen zur gesamten untersuchten Bevölkerung.

Fehlende erreichbare Abfahrten innerhalb des Analysehorizonts werden als fehlende Zugangszeit gespeichert und nicht durch null ersetzt.

## 9. After-Dark-Analyse

Die Erreichbarkeit zu einem ausgewählten Zeitpunkt wird mit der Erreichbarkeit um 12 Uhr desselben Tages verglichen.

Dabei werden vier Kategorien unterschieden:

- Weiterhin erreichbar
- Neu betroffen
- Weiterhin betroffen
- Verbesserte Erreichbarkeit

Diese Kategorien ermöglichen eine räumlich differenzierte Betrachtung zeitlicher Mobilitätslücken.

## 10. Methodenvergleich

Das netzwerkbasierte Modell wird mit einem Luftlinienmodell verglichen.

Beide Modelle verwenden identische Bevölkerungsdaten, Fahrpläne und zeitliche Analyseparameter.

Der Vergleich quantifiziert den Einfluss der räumlichen Entfernungsmethode auf die berechnete Buserreichbarkeit.

## 11. Sensitivitätsanalyse

Untersucht werden Zugangszeitschwellen von 15, 20, 25, 30, 40 und 60 Minuten.

Zusätzlich werden für ausgewählte Stunden vier Startzeitpunkte im Abstand von jeweils 15 Minuten analysiert.

Dadurch wird geprüft, ob die zentralen Ergebnisse auch bei veränderten Schwellenwerten und Startzeitpunkten bestehen bleiben.

Die daraus berechneten Mittelwerte sind Stichprobenmittelwerte und keine kontinuierlichen Stundenmittelwerte.

## 12. Qualitätssicherung

Die Analyse umfasst elf automatisierte Datenkonsistenzprüfungen und neun Unit-Tests des zeitabhängigen Erreichbarkeitsalgorithmus.

Alle Prüfungen wurden erfolgreich bestanden.

Wiederholte Ausführungen mit denselben Eingangsdaten ergaben identische ausgewiesene Analysekennzahlen.

## 13. Methodische Grenzen

- Die Einwohnerzahlen stammen aus dem Zensus 2022 und stellen keine Echtzeitbevölkerung dar.
- Alle Einwohner einer Gitterzelle werden durch deren Mittelpunkt repräsentiert.
- Die Gehgeschwindigkeit ist für alle Einwohner identisch.
- Die Zuordnung zum Fußwegenetz erfolgt näherungsweise.
- Individuelle Einschränkungen, Steigungen und sämtliche lokalen Wegrestriktionen werden nicht vollständig berücksichtigt.
- Die GTFS-Daten enthalten planmäßige und keine beobachteten Abfahrten.
- Die Analyse untersucht den Zugang zu einer Busabfahrt, nicht die Erreichbarkeit eines bestimmten Reiseziels.
- Drei ausgewählte Untersuchungstage sind nicht automatisch repräsentativ für das gesamte Jahr.
- Interne Qualitätsprüfungen ersetzen keine externe Validierung anhand realer Wege und beobachteter Fahrzeiten.
