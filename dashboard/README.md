# LauternReach – Dashboard

## Lokaler Start auf macOS (Apple Silicon)

Das Dashboard verwendet Python 3.11. Änderungen an `pyproject.toml` und `uv.lock` bleiben bis zur Abstimmung im Team unangetastet. Die UI-Abhängigkeiten werden daher für den Start nur temporär über `uv` bereitgestellt:

~~~bash
uv run --no-project --python 3.11 \
  --with streamlit \
  --with pandas \
  --with numpy \
  --with pyarrow \
  --with plotly \
  --with pydeck \
  python -m streamlit run dashboard/app.py
~~~

Streamlit öffnet die lokale Anwendung üblicherweise unter http://localhost:8501.

## Echte Analyseergebnisse laden

Die Anwendung sucht standardmäßig automatisch nach:

`data/processed/after_dark_kl.parquet`

Lege die vom Data-Engineering-Team bereitgestellte Datei unter diesem Pfad im Projekt-Root ab. Ist sie vorhanden, wird sie automatisch gegenüber den synthetischen Testdaten bevorzugt. Alternativ lässt sich ein abweichender Pfad setzen:

~~~bash
export LAUTERNREACH_DATA_PATH="/absoluter/pfad/zur/after_dark_kl.parquet"
~~~

Der finale Data Contract wird unverändert eingelesen:

- `cell_id`, `latitude`, `longitude`, `population`, `date`, `hour`
- `walking_time_min`, `waiting_time_min`, `access_time_min`, `service_available`
- `nearest_stop_id`, `nearest_stop_name`, `distance_method`
- `reference_access_min`, `after_dark_gap_min`
- `reference_available`, `reference_time`, `newly_affected`, `already_affected`, `improved`, `remains_accessible`, `lost_service` (im erweiterten After-Dark-Release)

Die Release-Prüfung erwartet 156.888 Zeilen, 2.179 Zellen, insgesamt 99.625 Einwohner, die drei Tage 27.–29. November 2026 und alle 24 Stunden pro Tag. `reference_access_min` muss der Zugangszeit um 12:00 Uhr desselben Tages entsprechen.

Das Dashboard zeigt Freitag 12:00 vs. 23:00 Uhr sowie Sonntag 08:00 Uhr prominent bei einem festen 25-Minuten-Grenzwert. Die After-Dark-Übergangskarte nutzt bei diesem Grenzwert die expliziten Flags aus `after_dark_kl.parquet`: `remains_accessible`, `newly_affected`, `already_affected` und `improved`. Für andere interaktive Grenzwerte werden die Übergänge aus den Zugangszeiten neu berechnet, da die gelieferten Flags den festen 25-Minuten-Vergleich abbilden. Die Kennzahlen und Kartenstatus werden nicht als feste Werte in die Oberfläche geschrieben.

**Distanzmethode:** Das Dashboard liest `distance_method` aus den Quelldaten und passt Methodenlabel und Erläuterung daran an. Bei `Luftlinie` bzw. vergleichbaren Luftlinienverfahren wird darauf hingewiesen, dass keine vollständigen Fußwegenetzwerke enthalten sind. Bei `Fußwegenetz (Dijkstra)` wird die netzwerkbasierte Gehzeitberechnung ausgewiesen. Planmäßige Abfahrtszeiten bilden weiterhin die Grundlage der Wartezeit; tatsächliche Verspätungen werden nicht modelliert.

**Kein Angebot:** `service_available = False` bedeutet, dass innerhalb des 60-Minuten-Analysehorizonts und des maximalen Gehbereichs keine geeignete Busabfahrt erreichbar ist. In diesem Fall bleiben Warte- und Zugangszeit `NaN`. Fehlende Werte werden niemals als 0 Minuten interpretiert.

Ohne die echte Parquet-Datei stoppt die Anwendung mit einem klaren Hinweis. Synthetische Daten bleiben ausschließlich für Tests und technische Entwicklung verfügbar.

## Methodenvergleich und zeitliche Sensitivität

Der Methodikbereich liest Vergleich und Sensitivitätswerte aus den vom Data-Engineering-Team bereitgestellten Dateien:

- model_comparison.csv: Luftlinie und Fußwegenetz bei Freitag 12 Uhr, Freitag 23 Uhr und Sonntag 8 Uhr.
- temporal_sensitivity_summary.csv: Mittelwert, Minimum und Maximum aus vier Viertelstundenpunkten je Stundenfenster.
- temporal_sensitivity.csv: einzelne Viertelstundenwerte. Der Einzelwert um 23:30 Uhr ist nicht mit der einzelnen Momentaufnahme um 23:00 Uhr oder dem Mittelwert des Stundenfensters 23:00–23:45 Uhr gleichzusetzen.

Fehlen diese Dateien, zeigt die Methodik einen Hinweis statt fest eingetragene Beispielwerte zu verwenden. Die 15-, 25- und 40-Minuten-Sensitivität wird weiterhin mit der bestehenden KPI-Funktion auf Basis der geladenen Analyseergebnisse berechnet.

## Lokale Beispiele aus dem Optimierer

Die Übersichtsseite kann die fünf Fahrtprofile aus optimization_results.csv mit ihren tatsächlichen Liniennamen und ersten/letzten betrachteten Haltepunkten zeigen. Dies sind lokale Datenbezüge, keine geprüften Liniengeometrien. Die simulierte Abfahrtszeit bezeichnet den Zeitpunkt am ersten betrachteten lokalen Halt. Die Szenarien bleiben hypothetisch.

## Mobility Lab – echte Optimierungsergebnisse

Das Mobility Lab lädt die drei vom Data-Engineering-Team bereitgestellten Dateien aus `data/processed/`:

- `optimization_results.csv`: Greedy-Auswahl für 1 bis 10 Zusatzfahrten, einschließlich marginaler und kumulativer Bevölkerungsgewinne sowie Erreichbarkeit vorher/nachher.
- `optimization_map.parquet`: echte Wohngebiets-Zellmittelpunkte und Erreichbarkeitsstatus für die räumliche Vorher-Nachher-Karte.
- `simulation_scenarios.csv`: Einzelfahrten-Szenarien für Freitag, 27.11.2026, 23:00 Uhr und 25 Minuten.

Die Dateien werden vom Team auf `feat/mobility-intelligence` gepflegt und bleiben außerhalb des Dashboard-Branches. Für die lokale Darstellung können sie ohne Aufnahme in den Dashboard-Commit aus diesem Branch wiederhergestellt werden:

~~~bash
git fetch origin
git restore --source=origin/feat/mobility-intelligence -- \
  data/processed/simulation_scenarios.csv \
  data/processed/optimization_results.csv \
  data/processed/optimization_map.parquet
~~~

Der Regler öffnet standardmäßig fünf Zusatzfahrten und bietet nur Fahrtenzahlen an, für die Optimierungsergebnisse vorliegen. Null Zusatzfahrten zeigt die unveränderte Ausgangslage. Die Vorher- und Nachher-Karten verwenden dieselben Zellkoordinaten und denselben Kartenausschnitt. Türkis markiert neu erreichbare Gebiete. Buslinien oder Haltestellenverläufe werden nicht aus den Szenariobezeichnungen abgeleitet oder eingezeichnet.

Die angezeigte Abfahrtszeit ist der simulierte Zeitpunkt am ersten berücksichtigten lokalen Halt und nicht zwingend der tatsächliche Linienstart.

**Hypothetische Szenarien:** Die Simulation basiert auf GTFS-Fahrtprofilen, Zensusdaten und Dijkstra-Gehentfernungen. Sie bewertet weder Fahrzeug- und Personalverfügbarkeit noch Kosten oder betriebliche Machbarkeit. Die Ergebnisse sind keine Zusage oder unmittelbar umsetzbare Fahrplanempfehlung.

## Kartengrundlage

Die interaktive Karte verwendet die Standard-Kacheln von OpenStreetMap. Folium zeigt die erforderliche Quellenangabe automatisch auf der Karte an. Für die Hackathon-Demo ist die normale interaktive Ansicht vorgesehen: keine automatischen Kachel-Downloads, kein Vorladen ganzer Stadtgebiete und keine Offline-Karten. Bei einer öffentlichen oder stark genutzten Bereitstellung müssen die [OpenStreetMap Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/) und deren Kapazitätsgrenzen beachtet werden; für höheren Traffic ist ein geeigneter Kachelanbieter oder ein eigener Tile-Server zu wählen.

## Tests

~~~bash
uv run --no-project --python 3.11 \
  --with pytest --with pandas --with numpy --with pyarrow \
  --with pydeck --with streamlit \
  python -m pytest tests/dashboard -q
~~~

## Implementierungsnotizen

- Die synthetischen Punkte sind illustrative Zellmittelpunkte und keine amtlichen Gebietsgeometrien.
- Die Tagesreferenz des finalen Releases ist exakt 12:00 Uhr desselben Kalendertags.
- Der primäre After-Dark-Highlight-Vergleich bleibt bei 25 Minuten, auch wenn der interaktive Filter geändert wird.
- Vor Änderungen am finalen Data Contract oder an den gemeinsam verwalteten Projektabhängigkeiten ist eine Abstimmung mit dem Data-Engineering-Team erforderlich.


## Performance der Streamlit-Bereitstellung

Streamlit Community Cloud verwendet \`dashboard/requirements.txt\` als schlanken Dashboard-Dependency-Satz. Der gemeinsame Root-Lockfile und die Analyse-Abhängigkeiten bleiben unverändert.

Die Karten werden mit einem PyDeck-\`ScatterplotLayer\` je Karte gerendert. Das ersetzt einzelne Folium-/Leaflet-Marker mit separaten Popup-Objekten durch einen kompakten GPU-beschleunigten Layer. Detailinformationen erscheinen beim Überfahren einer Wohngebietszelle als Tooltip. Die echten Zellkoordinaten, die vereinbarten Farben und identische Vergleichsausschnitte bleiben erhalten.

Der validierte Haupt-DataFrame wird pro Prozess als read-only Ressource zwischengespeichert. Dateipfad, Änderungszeit und Dateigröße bilden den Cache-Schlüssel, damit ein aktualisierter Datenstand einen neuen Cache-Eintrag erhält. Stundenreihen werden separat nach Datendatei, Datum und Zeitlimit gecacht. Atlas- und Mobility-Lab-Interaktionen laufen in Streamlit-Fragments und lösen keine vollständige App-Ausführung aus.

**Wichtig:** Der gemeinsam genutzte Haupt-DataFrame ist read-only. Bei Änderungen sind explizite Kopien zu erstellen.


## Performance-Architektur

Für Streamlit Community Cloud liegt \`dashboard/requirements.txt\` direkt neben dem Entry-Point \`dashboard/app.py\`. Community Cloud prüft zuerst das Verzeichnis des Entry-Points und erst danach den Repository-Root; dadurch bleibt der Dashboard-Dependency-Satz schlank, ohne \`pyproject.toml\` oder \`uv.lock\` des gemeinsamen Projekts zu ändern.

Die Karten verwenden je Ansicht einen PyDeck-\`ScatterplotLayer\` statt tausender einzelner Folium-/Leaflet-Markerobjekte. Tooltips zeigen die Details erst beim Überfahren einer Wohngebietszelle. Die Karten behalten ihre echten Koordinaten, die vereinbarten Farben und identische Vergleichsausschnitte.

Der validierte Haupt-DataFrame wird pro App-Prozess als read-only Ressource zwischengespeichert. Dateipfad, Änderungszeit und Dateigröße bilden den Cache-Schlüssel, damit ein geänderter Datenbestand einen neuen Cache-Eintrag erhält. Stundenreihen werden separat nach Datendatei, Datum und Zeitlimit gecacht. Atlas- und Mobility-Lab-Widgets laufen innerhalb von Streamlit-Fragments, sodass ihre Interaktionen nicht die vollständige App neu ausführen.

Der gemeinsam genutzte DataFrame muss read-only bleiben. Komponenten, die Daten verändern müssen, erstellen dafür eine explizite Kopie.
