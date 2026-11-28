# Mobility Lab – Simulation und Optimierung

## 1. Zielsetzung

LauternReach erweitert die klassische Erreichbarkeitsanalyse um ein modellbasiertes Werkzeug zur Entscheidungsunterstützung.

Neben der Identifikation räumlicher und zeitlicher Mobilitätslücken untersucht das Mobility Lab, welche hypothetischen Zusatzfahrten den größten Nutzen für die Bevölkerung erzielen könnten.

## 2. Untersuchungsszenario

- Untersuchungstag: Freitag, 27. November 2026
- Analysezeitpunkt: 23:00 Uhr
- Maximale Zugangszeit: 25 Minuten
- Gehgeschwindigkeit: 4 km/h
- Maximaler Gehbereich: 1.000 Meter
- Analysehorizont: 60 Minuten
- Analysierte Bevölkerung: 99.625 Einwohner
- Bevölkerungszellen: 2.179

Die Zugangszeit umfasst die Gehzeit zur Haltestelle und die Wartezeit bis zur nächsten geeigneten Busabfahrt.

## 3. Simulation Engine

Das Simulation Engine verwendet bestehende lokale GTFS-Fahrtprofile als Grundlage für hypothetische Zusatzfahrten.

Die Reihenfolge der berücksichtigten Haltepunkte und die relativen zeitlichen Abstände zwischen diesen bleiben erhalten.

Untersucht werden fünf mögliche Startzeitpunkte am ersten berücksichtigten lokalen Haltepunkt:

- 23:00 Uhr
- 23:05 Uhr
- 23:10 Uhr
- 23:15 Uhr
- 23:20 Uhr

Insgesamt wurden 378 unterschiedliche Fahrtprofile und 1.890 hypothetische Fahrtszenarien untersucht.

Davon erzielen 1.205 Szenarien einen positiven Bevölkerungsnutzen.

Die Berechnung verwendet die bereits ermittelten Dijkstra-Gehentfernungen zwischen Bevölkerungszellen und Haltepunkten.

## 4. Optimierungsverfahren

Das Optimierungsproblem wird als bevölkerungsgewichtetes Maximum-Coverage-Problem formuliert.

Ein Greedy-Algorithmus wählt iterativ diejenige Zusatzfahrt aus, die den größten zusätzlichen Bevölkerungsnutzen erzielt.

Bereits begünstigte Bevölkerungszellen werden bei weiteren Auswahlentscheidungen nicht erneut berücksichtigt.

Der Algorithmus liefert eine effiziente Näherungslösung. Ein globales Optimum für mehrere Zusatzfahrten wird nicht garantiert.

## 5. Ergebnisse

| Zusatzfahrten | Neu erreichbare Einwohner | Erreichbarkeit | Weiterhin betroffen |
| ------------: | ------------------------: | -------------: | ------------------: |
|             0 |                         0 |        79,19 % |              20.735 |
|             1 |                     5.187 |        84,39 % |              15.548 |
|             2 |                     9.680 |        88,90 % |              11.055 |
|             3 |                    13.073 |        92,31 % |               7.662 |
|             4 |                    15.750 |        95,00 % |               4.985 |
|             5 |                    18.396 |        97,65 % |               2.339 |
|             6 |                    19.482 |        98,74 % |               1.253 |
|             7 |                    19.815 |        99,08 % |                 920 |
|             8 |                    19.939 |        99,20 % |                 796 |
|             9 |                    20.061 |        99,32 % |                 674 |
|            10 |                    20.165 |        99,43 % |                 570 |

## 6. Zentrale Erkenntnis

Mit fünf gezielt ausgewählten hypothetischen Zusatzfahrten steigt die modellierte nächtliche Buserreichbarkeit von 79,19 % auf 97,65 %.

Damit erreicht die simulierte Erreichbarkeit ein vergleichbares Niveau wie am Freitagmittag (97,35 %).

18.396 zusätzliche Einwohner könnten unter den Modellannahmen innerhalb von 25 Minuten eine Busabfahrt erreichen.

Der abnehmende Grenznutzen weiterer Zusatzfahrten verdeutlicht den Vorteil einer gezielten Priorisierung.

## 7. Rechenleistung

Gemessene Laufzeiten auf dem Entwicklungsrechner:

- Simulation von 1.890 Szenarien: 12,29 Sekunden
- Greedy-Optimierung: 0,70 Sekunden

Die Laufzeiten sind hardware- und datenabhängig.

## 8. Qualitätssicherung

Die Erweiterung umfasst zwölf zusätzliche Unit-Tests für Simulation und Optimierung.

Insgesamt wurden 73 automatisierte Tests erfolgreich ausgeführt.

Die räumlichen Optimierungsergebnisse enthalten für jedes der zehn kumulativen Szenarien genau 2.179 Bevölkerungszellen.

Die Summe der neu erreichten Einwohner stimmt für alle Szenarien mit den aggregierten Optimierungsergebnissen überein.

## 9. Reproduzierbarkeit

Nach Ausführung der vorgelagerten Datenverarbeitung:

```bash
uv run python src/simulation.py
uv run python src/optimizer.py
uv run python -m pytest tests/ -v
```

Ergebnisdateien:

- `data/processed/simulation_scenarios.csv`
- `data/processed/optimization_results.csv`
- `data/processed/optimization_map.parquet`

Interne Zwischendateien:

- `data/processed/simulation_candidates.npz`
- `data/processed/simulation_cells.parquet`

Die internen Zwischendateien werden lokal durch das Simulation Engine erzeugt.

## 10. Methodische Einschränkungen

Die Simulation dient der Untersuchung hypothetischer Maßnahmen und ersetzt keine betriebliche Verkehrsplanung.

Nicht berücksichtigt werden:

- Fahrzeug- und Personalverfügbarkeit.
- Betriebskosten.
- Fahrzeugkapazitäten.
- Betriebliche Umlaufplanung.
- Tatsächliche Verspätungen und Betriebsausfälle.
- Individuelle Mobilitätsbedürfnisse.
- Nachfrage nach konkreten Fahrtzielen.
- Die vollständige Reisekette bis zum Ziel.

Der Optimierungsalgorithmus maximiert den Bevölkerungsnutzen bei einer begrenzten Anzahl zusätzlicher Fahrten, nicht den wirtschaftlichen Nutzen.

Die Ergebnisse gelten für den untersuchten Zeitpunkt, die betrachteten Kandidaten und die festgelegten Modellannahmen. Sie dürfen nicht ohne weitere Untersuchung auf andere Zeiträume übertragen werden.

## 11. Schlussfolgerung

LauternReach verbindet datenbasierte Diagnose, räumliche Analyse, hypothetische Simulation und kombinatorische Optimierung.

Das Mobility Lab liefert nachvollziehbare Hinweise darauf, welche Maßnahmen in einer weiterführenden Verkehrsplanung untersucht werden könnten.