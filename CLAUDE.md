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
- Bäume: tools/trees.py findet sie aus DOM20 minus DGM1, geprüft am Grün des Luftbilds (Höhe, Kronenradius
  und Farbe sind echt, die Kronenform nicht). web/trees.js zeichnet sie, Stämme sind Hindernisse.
  Hecken unter 2,5 m fehlen. Nadelbäume werden nicht unterschieden.
- Fassaden: tools/facades.py setzt Fenster, Türen, Tore und Läden nach Nutzung, Adresse, Traufhöhe und danach,
  was vor der Wand liegt (Türen dort, wo es frei und gepflastert ist). Nicht echt, nur plausibel. Fester Zufall
  je Gebäude. web/facades.js malt die Texturen selbst.
- Überdachungen (51009_1610) sind offen gezeichnet und begehbar.
- build.py sortiert Wand und Dach nach Neigung statt nach Bezeichnung und schließt Löcher: Bei einigen Gebäuden
  (z. B. Marktplatz 12) sind die LoD2-Daten fehlerhaft.
- Straßennamen: tools/streets.py nimmt sie aus den Gebäudeadressen (streets.json). Straßenverläufe stehen nicht in
  den Daten: Als Straße gilt die große zusammenhängende Pflasterfläche im Luftbild, schmale Wege fehlen darin.
  Schilder hängen nur an Wänden mit Blick auf die eigene Straße, ihre Standorte sind erfunden.
- web/map.js: Minikarte (Norden oben) mit aktueller Straße nach den nächsten Häusern, Taste M öffnet die ganze Karte.
  web/streets.js: Schilder und Straßensuche.
- --burg ist noch nicht mit echten Daten getestet.

## Nächste Schritte (nach Absprache)
1. Fachwerk und echte Wandfarben (braucht Angaben oder eigene Fotos, steht nicht in den Geodaten)
2. Markante Gebäude (Rathaus, Kirche, Burg) nach eigenen Fotos modellieren
3. Touch-Steuerung

## Regeln
- Die Quellenangabe in web/index.html bleibt sichtbar (CC BY 4.0).
- Keine Google-Street-View- oder Google-Maps-Bilder als Texturen.
- Fotos: Personen und Kennzeichen unkenntlich machen.
