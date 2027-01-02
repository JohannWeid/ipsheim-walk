# Ipsheim zu Fuß

Ein kleines Browserspiel im Low-Poly-Look: zu Fuß durch den Markt Ipsheim in Mittelfranken laufen.
Grundlage sind die offenen Geodaten der Bayerischen Vermessungsverwaltung, gezeichnet ist alles frei.

![Marktplatz mit Brunnen und Bushäuschen, hinten das Schloss mit den Storchennestern](docs/screenshot.jpg)

Echt sind Gelände, Lage und Form der Häuser, Straßenverlauf und (wo erfasst) Fahrbahnbreite, Bach- und Bahnlinien, Feldgrenzen
sowie Lage und Höhe von Bäumen, Büschen und Hecken. Höfe, Einfahrten und Vorgärten liegen dort, wo das Luftbild sie zeigt,
erkannt wird das automatisch und deshalb nicht überall richtig. Auch das Gelände gleich außerhalb des begehbaren Gebiets ist echt,
aber ohne Gebäude. Die Hügelketten am Horizont dahinter sind erfunden, die Burg Hoheneck ist nicht zu sehen.

Erfunden sind sonst Fenster, Türen, Wandfarben, Kamine, Zäune, Laternen, Bänke, Autos, alle Figuren,
Grabsteine und alle übrigen Kleinteile. Sie stehen nach Regeln dort, wo sie hinpassen, und zeigen
nicht das wirkliche Aussehen der Grundstücke. Dem Original nachempfunden sind nur der Marktplatz mit allem im Umkreis von
rund 100 Metern (Häuser, Schloss, Rathaus, Brunnen, Pflaster), das Weingut Hofmann und die Häuser rund um die
Minispiele: Kaubenheimer Straße um Nr. 11, Waldstraße 13, 28 und 30 mit der Friedhofskirche sowie die Festhalle am Kuhwasen
mit dem Spielplatz daneben (Ritterburg, kleine Burg, Seilbahn, Karussell und Schaukeln), dazu der Bahnhof mit Bahnsteig, Güterschuppen und Parkplatz
und die Waldstraße vom Bahnübergang bis zur Praxis (Pflaster, Friedhofsmauer, Hecken, Zäune und Hausfarben) sowie die Pfarrkirche mit beiden Türmen,
Kirchhof, Pfarrhaus und Fachwerkscheune und die Oberndorfer Straße von dort bis zum Weingut (Häuser, Höfe, Zäune, Apotheke).
Auch dort sind Pflanzen, Rückseiten und Kleinigkeiten frei ergänzt, und in der Festhalle ist der Saal echten Ansichten nachempfunden, Bühne,
Bar und Halloween-Schmuck sind erfunden. Die Straßennamen kommen aus den amtlichen Adressen,
die Schilder an den Häusern sind frei platziert.

## Starten

Voraussetzungen: Python 3.10+ und ein aktueller Browser. Internet braucht nur der Download.
Die Geodaten liegen nicht im Repo. Der Download holt rund 620 MB, der Build dauert einige Minuten.

Windows (PowerShell):

    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python tools/download.py
    .venv\Scripts\python tools/build.py
    python -m http.server 8000 -d web

Linux/macOS: genauso, nur mit `.venv/bin/` statt `.venv\Scripts\`.

Danach http://localhost:8000 öffnen.

Steuerung am Rechner: WASD = laufen, Shift = rennen, Maus = umsehen, E = Leute ansprechen, ins Auto ein- und aussteigen, M = ganze Karte, Esc = Pause.

Steuerung am Handy oder Tablet: links ziehen = laufen, über den Rand hinaus = rennen, rechts wischen = umsehen,
Karte antippen = ganze Karte. Zum Ausprobieren im selben WLAN `http://<IP-Adresse des Rechners>:8000` öffnen.

Autos: In jedes geparkte Auto kann man einsteigen, das erste steht gleich beim Startpunkt. Gefahren wird mit WASD
oder dem linken Daumen (vor = Gas, zurück = bremsen und rückwärts). Aussteigen geht, sobald der Wagen langsam ist.

Leute: Im Ort sind sechzehn Leute unterwegs, die man mit E ansprechen kann. Jeder erzählt von einem Minispiel und zeigt in die Richtung, manche
haben beim zweiten Mal noch einen anderen Tipp. Das Ziel ist dann
auf der Karte hervorgehoben, und unter der Minikarte steht die Entfernung (Luftlinie). Die Marktfrau gleich beim Startpunkt kennt alle sechs
Spiele und nennt bei jedem Gespräch das nächste.

Bierpong: In der Kaubenheimer Straße steht ein Mitspieler am Tisch. Mit E ansprechen, dann mit der Maus zielen, linke Taste halten
für die Kraft und loslassen. Am Handy wischen und den Knopf halten. Wer zuerst alle Becher des anderen trifft, gewinnt. Q = aufhören.
Vor jeder Runde wählt man die Stufe, mit 1 und 2 oder durch Antippen: Normal (jeder hat sechs Becher) oder Phil (der Gegner hat nur einen).
Wessen Becher getroffen wird, der trinkt ihn aus: Danach ist einem ein paar Minuten schwindelig, die Hand wackelt beim Zielen, und auch beim
Laufen durch den Ort schwankt alles. Ein Becher wirkt zwei Minuten, mehrere bis zu fünf. Dem Mitspieler geht es genauso.

Bärlebolzen: Auf dem Trainingsplatz am Sportgelände steht Bärle im Tor, ein Braunbär im Trikot. Gleiche Steuerung, fünf Schüsse auf seinen Hintern.
Volltreffer = 3 Punkte, Rücken und Beine = 1, Kopf gilt nicht.

Fritz: Vor der Waldstraße 30 sitzt ein blauer Weimaraner. Wer ihn mit E streichelt, muss vor ihm davonlaufen, quer durch den Ort:
A und D wechseln die Spur, W springt, S duckt sich (auch Pfeiltasten, auf dem Handy wischen). Bratwürste einsammeln. Beim ersten Rempler
holt Fritz auf, beim zweiten kurz danach hat er dich.

Gabelstapler: Im Hof des Weinguts Hofmann warten vier Paletten Wein, die auf den Anhänger müssen. W und S fahren, A und D lenken
(auf dem Handy der linke Daumen), E hebt und senkt die Gabel. Die Uhr läuft, und jede zerbrochene Kiste kostet fünf Sekunden:
sachte lenken, Gabel beim Fahren unten lassen.

Schaukelspringen: Auf dem Spielplatz am Kuhwasen schaukelt ein Kind und will wissen, wer weiter springt. Linke Taste oder E halten, solange
es nach vorn geht, beim Zurückschwingen loslassen. W springt ab, kurz vor dem Boden nochmal drücken heißt sauber landen.
Auf dem Handy den Knopf halten und zum Abspringen nach oben wischen. Drei Sprünge, der weiteste zählt.

Geisterstunde: In der Festhalle ist Halloween-Party, hinein geht es am Haupteingang, und du stehst hinter der Bar. Hahn ansehen, Maustaste
halten, am blauen Strich loslassen, dann den Gast mit der passenden Blase ansehen und klicken. Es geht auch ohne Maus: A und D wechseln das
Ziel, S geht zu den Hähnen, W zu den Gästen, Leertaste zapft und schenkt aus. Bekommt DJ Rippchen Durst, reichst du ihm sein Getränk durch:
Dann kommt der Drop und das Trinkgeld zählt doppelt. Sonst macht er die Musik aus, und es gibt nur die Hälfte. 100 Sekunden Zeit, die
Uhr läuft ab dem ersten Zapfen. Hier gibt es Musik, T schaltet sie aus.

Alle Minispiele sind auf der Karte markiert. Auf der Minikarte zeigt das Zeichen am Rand die Richtung.

## Veröffentlichen, mit Passwort

    node tools/publish.mjs

fragt nach einem Passwort und baut den Ordner `dist/` (rund 19 MB, braucht Node.js 20+). Seinen Inhalt auf einen Webspace mit https laden,
fertig: Es ist kein eigenes Programm auf dem Server nötig, auch ein Unterordner geht. Die Kartendaten sind mit dem Passwort
verschlüsselt, ohne lässt sich nichts spielen. Wer es einmal eingegeben hat, wird auf dem Gerät nicht mehr gefragt.
Das Passwort wird nirgends gespeichert. Für ein neues den Befehl wiederholen und alles neu hochladen.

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

Die 3D-Bibliothek [three.js](https://threejs.org) 0.170 liegt in `web/vendor/three` (MIT-Lizenz, siehe LICENSE dort).
