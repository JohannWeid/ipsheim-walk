# Ipsheim zu Fuß

Ein kleines Browserspiel: zu Fuß durch den Markt Ipsheim in Mittelfranken laufen.
Gelände, Luftbild, Gebäude und Bäume stammen aus den offenen Geodaten der Bayerischen Vermessungsverwaltung.

![Blick die Straße entlang zur Kirche St. Johannis](docs/screenshot.jpg)

Lage, Form und Höhe der Gebäude und Bäume sind echt. Fenster, Türen, Tore, Läden und Wandfarben sind nach
Regeln erfunden und zeigen nicht das wirkliche Aussehen der Häuser. Die Straßennamen kommen aus den amtlichen
Adressen, die Straßenschilder an den Häusern sind frei platziert.

## Starten

Voraussetzungen: Python 3.10+, ein aktueller Browser und Internet (three.js kommt vom CDN).
Die Geodaten liegen nicht im Repo. Der Download holt rund 590 MB.

Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python tools/download.py
    .venv\Scripts\python tools/build.py
    python -m http.server 8000 -d web

Linux/macOS: genauso, nur mit `.venv/bin/` statt `.venv\Scripts\`.

Danach http://localhost:8000 öffnen.

Steuerung: WASD = laufen, Shift = rennen, Maus = umsehen, M = ganze Karte, Esc = Pause.

## Varianten

- `tools/make_demo.py` baut ohne Download eine künstliche Testwelt (kein echtes Ipsheim).
- `--burg` bei `download.py` und `build.py` erweitert das Gebiet bis zur Burg Hoheneck (noch nicht getestet).
- Gebiet und Startpunkt stehen in `config.json` (UTM32 / EPSG:25832, Meter).

## Daten

Datenquelle: Bayerische Vermessungsverwaltung – [www.geodaten.bayern.de](https://www.geodaten.bayern.de)
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de)), Daten verändert.
Verwendet werden DGM1 (Gelände), DOP20 (Luftbild), LoD2 (Gebäude und Adressen) und DOM20 (Oberfläche, daraus die Bäume). Das gilt auch für das Bild oben.
