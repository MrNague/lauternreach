# LauternReach – Dashboard

## Lokaler Start auf macOS (Apple Silicon)

Das Dashboard verwendet Python 3.11. Änderungen an pyproject.toml und uv.lock bleiben bis zur Abstimmung im Team unangetastet. Die UI-Abhängigkeiten werden daher für den Start nur temporär über uv bereitgestellt:

~~~bash
uv run --no-project --python 3.11 \
  --with streamlit \
  --with pandas \
  --with plotly \
  --with folium \
  --with streamlit-folium \
  python -m streamlit run dashboard/app.py
~~~

Streamlit öffnet die lokale Anwendung üblicherweise unter http://localhost:8501.

## Eine andere CSV-Datenquelle verwenden

Ohne Konfiguration lädt das Dashboard ausschließlich die synthetischen Testdaten. Für eine vom Data-Engineering-Team bereitgestellte CSV-Datei kann der Pfad zur Laufzeit gesetzt werden, ohne den gemeinsamen Data Contract, pyproject.toml oder uv.lock zu verändern:

~~~bash
export LAUTERNREACH_DATA_PATH="/absoluter/pfad/zur/aufbereiteten_datei.csv"
uv run --no-project --python 3.11 \
  --with streamlit --with pandas --with plotly --with folium --with streamlit-folium \
  python -m streamlit run dashboard/app.py
~~~

Die Datei muss die Spalten des vorläufigen Data Contracts enthalten. Die Anwendung validiert Spalten, WGS84-Koordinaten, Datum, Uhrzeit, Einwohnerzahlen, Verfügbarkeitswerte und die Berechnung der Zugangszeit. Bei unvollständigen Zell-Zeit-Kombinationen wird der Day-&-After-Dark-Vergleich bewusst abgebrochen, damit Einwohner nicht stillschweigend aus dem Vergleich verschwinden.

## Kartengrundlage

Die interaktive Karte verwendet die Standard-Kacheln von OpenStreetMap. Folium zeigt die erforderliche Quellenangabe automatisch auf der Karte an. Für die Hackathon-Demo ist die normale interaktive Ansicht vorgesehen: keine automatischen Kachel-Downloads, kein Vorladen ganzer Stadtgebiete und keine Offline-Karten. Bei einer öffentlichen oder stark genutzten Bereitstellung müssen die [OpenStreetMap Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/) und deren Kapazitätsgrenzen beachtet werden; für höheren Traffic ist ein geeigneter Kachelanbieter oder ein eigener Tile-Server zu wählen.

Um wieder die synthetische Demo zu starten, die Variable entfernen:

~~~bash
unset LAUTERNREACH_DATA_PATH
~~~

## Tests

~~~bash
uv run --no-project --python 3.11 \
  --with pytest --with pandas --with numpy \
  --with folium --with streamlit --with streamlit-folium \
  python -m pytest tests/dashboard -q
~~~

## Testdaten und Datenschnittstelle

dashboard/data/synthetic_mobility_testdaten.csv enthält ausschließlich künstlich erzeugte Testdaten. Die Spalten entsprechen unverändert dem vorläufigen Data Contract. Die Daten dürfen nicht als reale Zensus-, GTFS- oder Echtzeitdaten interpretiert werden.

Für Zellen ohne Abfahrtangebot sind waiting_time_min, access_time_min und after_dark_gap_min leer. Das Dashboard stellt diese Fälle als „Kein Angebot“ dar und verwechselt sie nicht mit null Minuten. Fehlende Werte bei ansonsten vorhandenem Angebot werden separat als „Keine Daten“ dargestellt.

## Implementierungsnotizen

- Die synthetischen Punkte sind illustrative Zellmittelpunkte und keine amtlichen Gebietsgeometrien.
- Die Tagesreferenz ist der nächstgelegene vorhandene Zeitpunkt zu 12:00 Uhr.
- Die Grenzwerte 15, 25 und 40 Minuten sind illustrative Filterparameter.
- Vor Änderungen an pyproject.toml, uv.lock oder dem Data Contract ist eine Abstimmung mit dem Data-Engineering-Team erforderlich.
