# Ipsheim zu Fuß

Browserspiel: durch den Markt Ipsheim (Mittelfranken) laufen. Sprache mit dem Nutzer: Deutsch.
Ziel zuerst: begehbar. Danach schrittweise wiedererkennbar. Kein Spielinhalt außer Herumlaufen.

## Befehle
    python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
    python tools/make_demo.py      # Testdaten (kein echtes Ipsheim)
    python tools/download.py       # echte Geodaten, mit --burg bis Burg Hoheneck
    python tools/build.py          # data/raw -> web/data (gleiches --burg verwenden)
    python -m http.server 8000 -d web

## Aufbau
- config.json: Gebiet (UTM32 / EPSG:25832, Meter), Startpunkt
- tools/: Download und Konvertierung
- web/: three.js ohne Build-Schritt (CDN, braucht Internet)
- Lokale Koordinaten: x = Ost, y = Höhe, z = Süd, Ursprung = Startpunkt

## Stand
- Läuft mit echten Daten (geprüft am 30.12.2026): Kachel-URLs, DGM 1000x1000, LZW-TIFF, CityGML 1.0
  ohne BuildingPart, Grundrisse deckungsgleich mit dem Luftbild.
- Gebiet reicht bis zum östlichen Ortsrand, Startpunkt ist der Marktplatz mit Blick nach Westen zur Kirche.
- Brücken (Funktion 53001_1800) sind keine Hindernisse: build.py schreibt ihre Fahrbahnhöhe nach decks.json.
- Gebäude, deren Boden über dem Gelände liegt, bekommen einen Sockel (skirt in build.py).
- --burg ist noch nicht mit echten Daten getestet.

## Nächste Schritte (nach Absprache)
1. Bäume (aus DOM20/Laserdaten oder OpenStreetMap)
2. Fassaden: Fenster, Türen, Fachwerk prozedural
3. Markante Gebäude (Rathaus, Kirche, Burg) nach eigenen Fotos modellieren
4. Minikarte, Straßennamen, Touch-Steuerung

## Regeln
- Die Quellenangabe in web/index.html bleibt sichtbar (CC BY 4.0).
- Keine Google-Street-View- oder Google-Maps-Bilder als Texturen.
- Fotos: Personen und Kennzeichen unkenntlich machen.
