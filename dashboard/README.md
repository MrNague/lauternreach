# LauternReach – Dashboard

## Lokaler Start auf macOS (Apple Silicon)

Das Dashboard verwendet Python 3.11. Um \`pyproject.toml\` und \`uv.lock\` bis zur Abstimmung im Team unverändert zu lassen, werden die UI-Abhängigkeiten für den Start nur temporär über \`uv run --with\` bereitgestellt:

\`\`\`bash
uv run --python 3.11 \\
  --with streamlit \\
  --with pandas \\
  --with plotly \\
  --with folium \\
  --with streamlit-folium \\
  streamlit run dashboard/app.py
\`\`\`

Streamlit öffnet die lokale Anwendung üblicherweise unter \`http://localhost:8501\`.

## Tests

\`\`\`bash
uv run --python 3.11 --with pytest --with pandas pytest tests/dashboard -q
\`\`\`

## Testdaten und Datenschnittstelle

\`dashboard/data/synthetic_mobility_testdaten.csv\` enthält ausschließlich künstlich erzeugte Testdaten. Die Spalten entsprechen unverändert dem vorläufigen Data Contract. Die Daten dürfen nicht als reale Zensus-, GTFS- oder Echtzeitdaten interpretiert werden.

Für Zellen ohne Abfahrtangebot sind \`waiting_time_min\`, \`access_time_min\` und \`after_dark_gap_min\` leer. Das Dashboard stellt diese Fälle als „Kein Angebot“ dar und verwechselt sie nicht mit null Minuten. Fehlende Werte bei ansonsten vorhandenem Angebot werden separat als „Keine Daten“ dargestellt.

## Implementierungsnotizen

- Die synthetischen Punkte sind illustrative Zellmittelpunkte und keine amtlichen Gebietsgeometrien.
- Die Tagesreferenz ist der nächstgelegene vorhandene Zeitpunkt zu 12:00 Uhr.
- Die Grenzwerte 15, 25 und 40 Minuten sind illustrative Filterparameter.
- Vor Änderungen an \`pyproject.toml\`, \`uv.lock\` oder dem Data Contract ist eine Abstimmung mit dem Data-Engineering-Team erforderlich.
