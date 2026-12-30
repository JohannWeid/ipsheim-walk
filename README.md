# Ipsheim zu Fuß

Ein kleines Browserspiel im Low-Poly-Look: zu Fuß durch den Markt Ipsheim in Mittelfranken laufen.
Grundlage sind die offenen Geodaten der Bayerischen Vermessungsverwaltung, gezeichnet ist alles frei.

![Marktplatz mit Brunnen, hinten der Turm der Kirche St. Johannis](docs/screenshot.jpg)

Echt sind Gelände, Lage und Form der Häuser, Straßenverlauf und (wo erfasst) Fahrbahnbreite, Bach- und Bahnlinien, Feldgrenzen
sowie Lage und Höhe von Bäumen, Büschen und Hecken. Höfe, Einfahrten und Vorgärten liegen dort, wo das Luftbild sie zeigt,
erkannt wird das automatisch und deshalb nicht überall richtig. Auch das Gelände gleich außerhalb des begehbaren Gebiets ist echt,
aber ohne Gebäude. Die Hügelketten am Horizont dahinter sind erfunden, die Burg Hoheneck ist nicht zu sehen.

Erfunden sind Fenster, Türen, Wandfarben, Kamine, Zäune, Laternen, Bänke, Autos, alle Figuren, der Brunnen am Marktplatz,
Bushäuschen, Grabsteine und alle übrigen Kleinteile. Sie stehen nach Regeln dort, wo sie hinpassen, und zeigen
nicht das wirkliche Aussehen der Grundstücke. Die Straßennamen kommen aus den amtlichen Adressen, die Schilder
an den Häusern sind frei platziert.

## Starten

Voraussetzungen: Python 3.10+, ein aktueller Browser und Internet (three.js kommt vom CDN).
Die Geodaten liegen nicht im Repo. Der Download holt rund 620 MB, der Build dauert einige Minuten.

Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python tools/download.py
    .venv\Scripts\python tools/build.py
    python -m http.server 8000 -d web

Linux/macOS: genauso, nur mit `.venv/bin/` statt `.venv\Scripts\`.

Danach http://localhost:8000 öffnen.

Steuerung am Rechner: WASD = laufen, Shift = rennen, Maus = umsehen, E = ins Auto ein- und aussteigen, M = ganze Karte, Esc = Pause.

Steuerung am Handy oder Tablet: links ziehen = laufen, über den Rand hinaus = rennen, rechts wischen = umsehen,
Karte antippen = ganze Karte. Zum Ausprobieren im selben WLAN `http://<IP-Adresse des Rechners>:8000` öffnen.

Autos: In jedes geparkte Auto kann man einsteigen, das erste steht gleich beim Startpunkt. Gefahren wird mit WASD
oder dem linken Daumen (vor = Gas, zurück = bremsen und rückwärts). Aussteigen geht, sobald der Wagen langsam ist.

Bierpong: In der Kaubenheimer Straße steht ein Mitspieler am Tisch. Mit E ansprechen, dann mit der Maus zielen, linke Taste halten
für die Kraft und loslassen. Am Handy wischen und den Knopf halten. Wer zuerst alle sechs Becher trifft, gewinnt. Q = aufhören.

Arschbolzen: Auf dem Bolzplatz im Osten stehen drei Jungs am Tor. Gleiche Steuerung, fünf Schüsse auf den Hintern des Jungen im Tor.
Volltreffer = 3 Punkte, Rücken und Beine = 1, Kopf gilt nicht.

Fritz: Vor der Waldstraße 30 sitzt ein blauer Weimaraner. Wer ihn mit E streichelt, muss vor ihm davonlaufen, quer durch den Ort:
A und D wechseln die Spur, W springt, S duckt sich (auch Pfeiltasten, auf dem Handy wischen). Bratwürste einsammeln. Beim ersten Rempler
holt Fritz auf, beim zweiten kurz danach hat er dich.

Alle Minispiele sind auf der Karte markiert. Auf der Minikarte zeigt das Zeichen am Rand die Richtung.

## Varianten

- `tools/make_demo.py` baut ohne Download eine künstliche Testwelt (kein echtes Ipsheim).
- `--burg` bei `download.py` und `build.py` erweitert das Gebiet bis zur Burg Hoheneck (noch nicht getestet).
- Gebiet und Startpunkt stehen in `config.json` (UTM32 / EPSG:25832, Meter).

## Daten

Datenquelle: Bayerische Vermessungsverwaltung – [www.geodaten.bayern.de](https://www.geodaten.bayern.de)
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de)), Daten verändert.
Verwendet werden DGM1 (Gelände), DOM20 (Oberfläche, daraus Bäume und Büsche), DOP20 (Luftbild, daraus nur Farbtöne und
Beläge), LoD2 (Gebäude und Adressen), die Tatsächliche Nutzung aus ALKIS (Flächen) und die Verkehrs- und Gewässerachsen
aus dem ATKIS Basis-DLM. Das gilt auch für das Bild oben.
