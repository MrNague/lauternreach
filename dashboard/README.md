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
  --with folium \
  --with streamlit-folium \
  python -m streamlit run dashboard/app.py
~~~

Streamlit öffnet die lokale Anwendung üblicherweise unter http://localhost:8501.

## Echte Analyseergebnisse laden

Die Anwendung sucht standardmäßig automatisch nach:

`data/processed/after_dark_kl.parquet`

Lege die vom Data-Engineering-Team bereitgestellte Datei unter diesem Pfad im Projekt-Root ab. Ist sie vorhanden, wird sie automatisch gegenüber den synthetischen Testdaten bevorzugt. Alternativ lässt sich ein abweichender Pfad setzen:

~~~bash
export LAUTERNREACH_DATA_PATH="/absoluter/pfad/zur/accessibility_kl.parquet"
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

Ohne die echte Parquet-Datei nutzt die Anwendung weiterhin den synthetischen UI-Fallback. Dieser wird in der Oberfläche klar gekennzeichnet und darf nicht als reale Analyse präsentiert werden.

## Kartengrundlage

Die interaktive Karte verwendet die Standard-Kacheln von OpenStreetMap. Folium zeigt die erforderliche Quellenangabe automatisch auf der Karte an. Für die Hackathon-Demo ist die normale interaktive Ansicht vorgesehen: keine automatischen Kachel-Downloads, kein Vorladen ganzer Stadtgebiete und keine Offline-Karten. Bei einer öffentlichen oder stark genutzten Bereitstellung müssen die [OpenStreetMap Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/) und deren Kapazitätsgrenzen beachtet werden; für höheren Traffic ist ein geeigneter Kachelanbieter oder ein eigener Tile-Server zu wählen.

## Tests

~~~bash
uv run --no-project --python 3.11 \
  --with pytest --with pandas --with numpy --with pyarrow \
  --with folium --with streamlit --with streamlit-folium \
  python -m pytest tests/dashboard -q
~~~

## Implementierungsnotizen

- Die synthetischen Punkte sind illustrative Zellmittelpunkte und keine amtlichen Gebietsgeometrien.
- Die Tagesreferenz des finalen Releases ist exakt 12:00 Uhr desselben Kalendertags.
- Der primäre After-Dark-Highlight-Vergleich bleibt bei 25 Minuten, auch wenn der interaktive Filter geändert wird.
- Vor Änderungen am finalen Data Contract oder an den gemeinsam verwalteten Projektabhängigkeiten ist eine Abstimmung mit dem Data-Engineering-Team erforderlich.
