# Ipsheim zu Fuß

Browserspiel: durch den Markt Ipsheim (Mittelfranken) laufen. Sprache mit dem Nutzer: Deutsch.
Ziel zuerst: begehbar. Danach schrittweise wiedererkennbar. Spielinhalt: Herumlaufen, Autofahren, Leute, die Hinweise geben, und sechs Minispiele (Bierpong, Bärlebolzen, Fritz, Gabelstapler, Schaukelspringen, Geisterstunde), mehr nur nach Absprache.

## Befehle
    python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
    python tools/make_demo.py      # Testdaten (kein echtes Ipsheim)
    python tools/download.py       # echte Geodaten, mit --burg bis Burg Hoheneck
    python tools/build.py          # data/raw -> web/data (gleiches --burg verwenden)
    python -m http.server 8000 -d web
    node tools/publish.mjs         # dist/ zum Hochladen, fragt nach einem Passwort

## Aufbau
- config.json: Gebiet (UTM32 / EPSG:25832, Meter), Startpunkt
- tools/: Download und Konvertierung
- web/: three.js 0.170 ohne Build-Schritt, liegt in web/vendor/three (nur die gebrauchten Dateien, unverändert vom npm-Paket)
- Lokale Koordinaten: x = Ost, y = Höhe, z = Süd, Ursprung = Startpunkt

## Stand
- Läuft mit echten Daten (geprüft am 30.12.2026): Kachel-URLs, DGM 1000x1000, LZW-TIFF, CityGML 1.0
  ohne BuildingPart, Grundrisse deckungsgleich mit dem Luftbild.
- Gebiet reicht bis zum östlichen Ortsrand, Startpunkt ist der Marktplatz mit Blick nach Westen zur Kirche.
- Optik: Low-Poly-Indie-Look mit warmer Nachmittagssonne. Echt bleiben Lage, Form und Höhe, frei sind Farben und Muster.
  Das Luftbild ist nicht mehr zu sehen, es liefert nur Farbtöne und Beläge.
- web/style.js: Licht, Himmel, Muster, painted() (Lambert mit eigenem Shader-Stück), Swarm (viele gleiche Dinge, nur die
  Umgebung wird gezeichnet), Culling. Schatten werden nur beim Laufen neu gerechnet. scene.matrixWorldAutoUpdate ist aus:
  Was sich bewegt, muss updateMatrixWorld() selbst aufrufen.
- Boden: tools/ground.py schreibt Grundfarbe (ground.jpg) und Abstandsfelder (layers_a: Fahrbahn, Gehsteig, Pflaster;
  layers_b: Wasser, Weg, Bahn; layers_c: Hauswand, Baumschatten, Solar; layers_d in halber Auflösung: privates Grundstück, Beet,
  Belagnummer). Der Shader in web/ground.js malt daraus scharfe Kanten. Gehsteige sind ein eigenes Netz, 11 cm über dem Gelände.
- Beläge: tools/surface.py trennt Bewuchs und Belag am Grünanteil des Luftbilds. Was über 2 m hoch und nicht grün ist (Dachränder
  ragen im Luftbild über den Grundriss hinaus), gilt als unbekannt, dort entscheidet die Umgebung. Jeder Hof bekommt genau einen Belag.
  Höfe sehen absichtlich anders aus als Gehsteig und Straße, an der Grundstücksgrenze liegt eine Steinreihe.
  Zum Prüfen Zufallspunkte am Luftbild beurteilen, ausgesuchte Problemstellen allein täuschen.
- tools/landuse.py liest Nutzung (TN-Zip) und Achsen (WFS). Die Achsen liegen bis zu 30 m daneben, align() in ground.py zieht sie
  in die amtliche Straßenfläche. Stücke, die auf privaten Grundstücken bleiben, fallen weg: Das sind Hofzufahrten.
  Breite echt oder geschätzt. Gehsteige gibt es, wo die Straßenfläche breiter ist als die Fahrbahn und kein Grünstreifen liegt.
- Zäune stehen an der Grundstücksgrenze, nicht am Gehsteig (fences in props.py).
- Dächer: tools/roofs.py ergänzt Überstand, Traufbrett und Kamin, Ziegelfarbe nach dem Luftbild.
- Brücken (Funktion 53001_1800) sind keine Hindernisse: build.py schreibt ihre Fahrbahnhöhe nach decks.json. Auch Steg und Bahnsteigkante aus
  station.py stehen dort (kit.decks).
- Gebäude, deren Boden über dem Gelände liegt, bekommen einen Sockel (skirt in build.py).
- Bäume: tools/trees.py findet sie aus DOM20 minus DGM1, geprüft am Grün des Luftbilds (Höhe, Kronenradius
  und Farbton sind echt, die Kronenform nicht). Stämme sind Hindernisse. Nadelbäume werden nicht unterschieden.
  Der Stamm steht zuerst unter dem Kronengipfel. clear_ways() rückt alle, die so auf Straße, Weg, Sportbelag, Spielgerät oder im Bach
  stünden, bis zu 5 m an den Rand (plant in build.py). Die Kleinteile richten sich weiter nach den Gipfeln (peaks), sonst würfelt der ganze Ort neu.
- Ausstattung: tools/props.py. Büsche und Hecken (0,55 bis 2,6 m) sind echt, der Rest ist erfunden und nach Regeln gesetzt.
  Neue Art: in KINDS (props.py und web/props.js, gleiche Reihenfolge) und MODELS eintragen.
- Sportgelände am Kuhwasen: tools/sport.py enthält alle Maße, von Hand am amtlichen Luftbild abgelesen (Meter ab ANCHOR, unabhängig von
  config.json): Hauptplatz, Banden, Laufbahn, Allwetterplatz, Sprunggrube, Trainingsplatz, Masten, Zäune. Beläge und Linien stehen in courts.bin,
  an den Geländedreiecken zerschnitten (drape), damit sie aufliegen. Die Banden stehen in sport.json, gezeichnet wird beides in web/sport.js.
  Die Werbung ist erfunden, keine echten Firmen. Andere Sportplätze schätzt weiterhin pitch() in props.py.
- Gras und Blumen: web/grass.js, komplett im Shader, Bewuchs aus plants.png.
- Fernsicht: tools/backdrop.py nimmt Gelände und Wald der ganzen geladenen Kacheln (ohne Gebäude, die Burg ist nicht zu sehen),
  dahinter erfundene Hügelketten.
- Fassaden: tools/facades.py setzt Fenster, Türen, Tore und Läden nach Nutzung, Adresse, Traufhöhe und danach,
  was vor der Wand liegt. Nicht echt, nur plausibel. Fester Zufall je Gebäude. Alle Bilder in einem Atlas (web/facades.js).
- Nachgebaute Häuser: tools/landmarks.py (Weingut Hofmann, Kaubenheimer Straße rund um Nr. 11, Waldstraße 30, 28, 13 und Friedhofskirche, Festhalle,
  Bahnhof mit Güterschuppen).
  LOOKS: Farben je LoD2-Kennung, FRONTS: Fenster und Türen je Wand in Metern, HOLES: Loggia und Durchgang, PAVED: Höfe, die das Luftbild nicht
  richtig zeigt, CLEARED: Höfe ohne erfundene Dinge. Alles Weitere (Fachwerk, Balkon, Zäune,
  Pflanzen, Schilder) sind Grundkörper, die winery, pong_corner, fritz_home und sports_ground setzen, gezeichnet in web/landmarks.js.
  Abgelesen an Ansichten der echten Häuser, keine Bilder im Repo. Nur nach Luftbild: Hütten am Sportplatz und alle Rückseiten.
  Der feste Zufall der übrigen Häuser und Kleinteile bleibt gleich: erst alles erzeugen, dann ersetzen (remodel) und wegräumen (tidy).
  Weiteres Haus: Kennung und Wandmaße aus den LoD2-Daten holen, Eintrag in LOOKS und FRONTS.
- Spielplatz am Kuhwasen und Vorplatz der Festhalle: tools/playground.py (Ritterburg, kleine Burg, Seilbahn vom Hügel, Karussell, Schaukeln).
  Art und Aussehen der Geräte nach Ansichten, Kiesflächen und Hügel nach Luftbild und Gelände, die genaue Verteilung ist geschätzt.
  Gezeichnet wird alles als Teile in landmarks.bin (je Teil 40 Byte), Kies liegt im Feld path, Pflaster in paving. FREE: hier weder Bäume noch
  Erfundenes, darin auch RUN, eine Ecke der Fritz-Strecke. Schriftzug, Bänke und Fahrradständer an der Halle sind erfunden.
- Bahnhof und das Stück bis zur Festhalle: tools/station.py (Bahnhofsgebäude, Bahnsteig, Wartehaus, Güterschuppen, Fahrradstand, Pumpe, Parkplatz mit
  Ladesäule, Bahnübergang an der Bahnhofstraße, Steg). Lage und Maße nach Luftbild, Gelände und Oberflächenmodell, Aussehen nach Ansichten. Geschätzt: Giebel und
  Straßenseite des Schuppens, Anbau des Bahnhofs, Schranken. Der Steg ist erfunden, der Fußweg aus den amtlichen Daten liefe sonst durch den Bach.
  beside(s, off) rechnet neben dem Gleis, lot(u, v) auf dem Parkplatz. FLOORS: Beläge, MEADOWS: Wiese, CLEAR: nichts Erfundenes, BAYS und PARKED:
  Buchten und abgestellte Autos. repaint() ändert Beläge, markings() die gemalten Flächen in courts.bin. REPLACED in landmarks.py blendet ein Gebäude der
  LoD2-Daten aus, das hier genauer gezeichnet wird. Kein Logo der Bahn, kein Zug.
- Marktplatz und alles im Umkreis von rund 100 m: tools/market.py (Platz, Beläge, Brunnen, Busbucht, Kreuzung, Beete, Laternen, Schilder, Autos),
  tools/market_looks.py (Farben und Fenster je Haus), tools/market_houses.py (Fachwerk, Gewände, Gauben, Schilder, Einstieg dress). Lage und Maße nach
  Luftbild, Aussehen nach Ansichten, geschätzt sind Höfe, Rückseiten und die Ziele auf den Wegweisern. Betriebe heißen nur Gasthof, Bank, Café, Pizzeria.
  ARCS: Segmentbogenpflaster auf öffentlichem Boden. ARCHED in surface.py wird dazu auf die Belagnummer in layers_d gezählt, der Shader malt die Bögen.
  FLUSH: Pflaster ohne Bordstein auf Straßenhöhe, BROAD: Gehsteig bis an die Häuser, BEDS: Beete, SAPLINGS: Bäume, die im Oberflächenmodell fehlen.
  streets() ändert Fahrbahn und Gehsteig nur für die Zeichnung, w["fields"] bleibt gleich, sonst würfelt der Ort neu. Der Startpunkt muss frei bleiben.
  Nach Änderungen an LOOKS, CLEAR oder SAPLINGS reicht furnish() nicht, dann ganz neu bauen.
- Vom Bahnhof zur Praxis (Waldstraße 19): tools/waldstrasse.py (Bahnübergang ohne Schranken, Vorplatz und Mauer am Friedhof, Pflasterbänder, Inseln, Hecken,
  Zäune, Laternen, Autos, Gauben), tools/waldstrasse_looks.py (Farben und Fenster je Haus). Lage und Maße nach Luftbild, Aussehen nach Ansichten, geschätzt
  sind Höfe, Rückseiten und die Straße "Am Bahnhof". Die Praxis heißt nur "Praxis", keine Namen. Belag paver (Nummer 5 in layers_d) ist graues Rechteckpflaster,
  er gilt auch für Gehsteig und Plätze, granite ist Großpflaster. Der Ton PAVER in courts.bin pflastert Stücke der Fahrbahn, gezeichnet mit PAVERS aus
  web/ground.js. streets() nimmt das Ergebnis aus market.py und ändert nur die Zeichnung. Die Inseln halten 2 m Abstand zur Fritz-Strecke (ROUTE).
  CLEAR räumt alles Erfundene entlang der Straße weg, Hecken und Jägerzäune stellt parked() neu auf.
  FLUSH: hier gibt es keinen Bordstein. In FRONTS gehört die Breite dazu, sobald mehrere Wände eines Hauses in fast dieselbe Richtung schauen, sonst
  trifft es die breiteste.
- Pfarrkirche am Kirchplatz: tools/church.py (beide Türme, Portale, Fachwerk, Uhren, Storchennester, Kirchhof, dazu Pfarrhaus, Scheune und rosa Eckhaus),
  tools/church_looks.py (Farben und Fenster). Mauern und die Dächer von Langhaus und Chor kommen aus LoD2. Die Turmdächer sind dort nur Pyramiden: pointed()
  lässt sie weg, helmets() setzt Zwiebelhaube und Laterne als achteckige Mäntel ein (HOOD, SPIRE, TILED, LANTERN: Höhe und Breite, nach dem
  Oberflächenmodell), rebuild() rückt die Ostwand des großen Turms ins Langhaus, wo sie in echt steht. Der Chor ist rund, seine drei Fenster sitzen auf
  eigenen Ebenen (Face, glaze). Höhen zählen ab FLOOR. Kirchenfenster: LEAD und LOW in facades.py. Aussehen nach Ansichten, Wege und Hecken nach Luftbild,
  geschätzt sind Gedenkstein, Bänke und was im Luftbild im Schatten liegt. Nach Änderungen an HOOD usw. ganz neu bauen.
- Oberndorfer Straße von der Kirche bis zum Weingut (Nr. 2 bis 18, Apotheke, Nr. 15): tools/oberndorfer.py (Gehsteige, Rinnen, Höfe, Zäune, Beete, Laternen, Gauben,
  Vorgarten und Terrasse von Nr. 18, dazu am rosa Eckhaus das Strauchbeet und am großen Kirchturm die überdachte Treppe), tools/oberndorfer_looks.py (Farben und
  Fenster). Lage und Maße nach Luftbild, Aussehen nach Ansichten, geschätzt sind Rückseiten und Höfe, soweit man sie von der Straße nicht sieht. Die Apotheke heißt nur
  Apotheke, ohne Logo. Der Hof des Weinguts bleibt in landmarks.py. CENTRE ist die Mitte der Fahrbahn, reach(half) der Streifen daneben. Belag tar (Nummer 7 in
  layers_d) ist Asphalt auf dem Gehsteig. gutter() legt die Granitrinne an den Fahrbahnrand. NO_MODULES: dunkle Dächer, die find_solar für Solarmodule hält, MODULES:
  die echten. ahead() rückt Fenster vor, wo eine Wand in den Daten schräg zur gemeinsamen Ebene steht, sonst verdeckt sie die Fasche.
  Ein neuer Ort kommt in build.py immer ans Ende der Listen und bekommt einen eigenen Durchgang von clear_ways, damit anderswo alles stehen bleibt.
- Überdachungen (51009_1610) sind offen gezeichnet und begehbar.
- build.py sortiert Wand und Dach nach Neigung statt nach Bezeichnung und schließt Löcher: Bei einigen Gebäuden
  (z. B. Marktplatz 12) sind die LoD2-Daten fehlerhaft.
- Straßennamen: tools/streets.py nimmt sie aus den Gebäudeadressen (streets.json).
  Schilder hängen nur an Wänden mit Blick auf die eigene Straße, ihre Standorte sind erfunden.
- web/map.js: Minikarte (Norden oben, Bild aus map.jpg) mit aktueller Straße, Taste M oder Antippen öffnet die ganze Karte.
  Minispiele sind markiert (place am Spiel, Zeichen in ICONS), außerhalb der Minikarte zeigt das Zeichen am Rand die Richtung.
- Autos: web/cars.js. Alle geparkten sind fahrbar. Am Startpunkt steht eins aus PARKED in tools/market.py (in anderen Gebieten first_car in props.py). Beim Einsteigen
  wird die Instanz aus dem Swarm genommen und ein eigenes Netz gezeichnet, beim Aussteigen steht sie am neuen Platz.
  Geparkte Autos sind Hindernisse über cars.gap, nicht über solids. Der fahrende Wagen hat statt Schattenkarte einen Fleck.
  Kein Verkehr, keine Schäden, nach dem Neuladen steht alles wieder am alten Platz.
- Minispiele: Kein eigener Raum (Ausnahme: die Festhalle von innen), die Kamera fährt an einen festen Platz (SPOT in Spielkoordinaten, also vom Startpunkt in config.json
  abhängig). web/stage.js ist das gemeinsame Gerüst (Kamerafahrt, Kraftbalken, Sprechblase, Aufhören). Ein Spiel liefert place, playing,
  near, start, prompt, play, update und wenn gewünscht greet (Text statt "Ansprechen") und steht in games in main.js.
- Figuren: web/people.js, Aussehen in LOOKS, Haltung über person.pose (Winkel wie in REST). lively = Silhouette am Boden statt
  Schattenkarte, denn die in jedem Bild neu zu rechnen kostet 8 ms. person.hang hängt die Figur an der Hüfte auf (Schaukel, Flug),
  statues() backt eine Figur in mehreren festen Haltungen zu Netzen für viele Zuschauer. Verkleidungen stehen in web/costumes.js und hängen über
  gear (Kopf) und wear (Oberkörper) am Aussehen. Frei gestaltet: keine Fotos und keine Namen ins Repo.
- Leute im Ort: web/locals.js, sechzehn erfundene Figuren, die auf die Minispiele hinweisen. LOCALS: Platz in Spielkoordinaten (vom Startpunkt in
  config.json abhängig), Aussehen, Ding daneben, Sprüche, Haltung (idle, für Bewegung eine Funktion der Zeit). tips nennt das Spiel mit dem Namen aus
  place, der muss genau passen, null ist ein allgemeiner Hinweis. Kommt ein Minispiel dazu, auch TIPS (Marktfrau) ergänzen. onBench setzt jemanden auf
  eine Bank aus props.bin (FOUNTAIN, passend zu SEAT in tools/market.py). Das Gespräch läuft ohne stage, die Blase ist #chat, der Spieler kann
  weitergehen. Ab NEAR Metern (LIVELY, wer sich bewegt) ist jede Figur nur ein Netz (person.bake), das spart Zeichenaufträge. Neue Plätze: frei von
  Straße, Türen und mindestens 5 m neben der Fritz-Strecke. aim in web/map.js hebt das Ziel hervor, bis man dort ist (THERE).
- Bierpong: web/pong.js, vor der Kaubenheimer Straße 11. Gerechnet wird in Tischkoordinaten, launch() liefert den Wurf, der genau am
  Ziel landet. Vor jeder Runde wählt man die Stufe (LEVELS: Normal, bei Phil hat der Gegner nur einen Becher), die Knöpfe dafür macht stage.choose
  (Ziffern oder Antippen, am Rechner ist der Mauszeiger gefangen). Schwierigkeit: SKILL, CHARGE, REACH, HAND (Wackeln mit Schwips).
- Schwips: web/tipsy.js. Wessen Becher beim Bierpong getroffen wird, der trinkt ihn (drink). level von 0 bis 1 lässt das Bild schwanken und doppelt
  erscheinen, auch außerhalb des Spiels, und lenkt beim Laufen ab. Geschwankt wird nur beim Zeichnen (draw in main.js statt renderer.render), camera bleibt
  unverändert. In Minispielen kippt das Bild nur, sonst stimmt das Fadenkreuz nicht. Solange dizzy gilt, ist die Auflösung niedriger, das gleicht die Kosten aus.
  Dauer: FIRST, MORE, MOST. Der Mitspieler hat seinen eigenen (hisTipsy). Trinkhaltung: SIPPING in people.js, auch für die Gäste der Geisterstunde.
- Bärlebolzen (nach dem Klassiker Arschbolzen): web/bolzen.js, am südlichen Tor des Trainingsplatzes am Kuhwasen. Im Tor steht Bärle, ein
  Braunbär mit Menschenfigur: Seine Körperteile stehen in web/bear.js, Gelenke und Posen sind die aus people.js. SPOT muss zum südlichen Tor von TRAINING in
  tools/sport.py passen. Gerechnet wird in Torkoordinaten. ZONES sind die Trefferzonen an den Gelenken, dazu POINTS, LINES
  (Sprüche) und keeperPose (Reaktion). Schwierigkeit: SWAY, PACE, CHARGE.
- Fritz: web/fritz.js, Endloslauf ab Waldstraße 30, der Hund selbst steht in web/dog.js. Gelaufen wird auf echten Straßen: ROUTE ist ein
  geschlossener Rundkurs von 1,6 km in Spielkoordinaten (vom Startpunkt in config.json abhängig), gerechnet wird in s (Meter entlang) und side
  (Meter rechts der Mitte). Neben der Strecke müssen knapp 2 m frei sein, nach Änderungen an Bäumen, Zäunen oder Laternen nachprüfen. Geparkte
  Autos räumt cars.clear für die Dauer des Laufs weg. Die Kamera fährt über stage.carry mit. addRow setzt Hindernisse so, dass die Spur path immer
  zu schaffen ist. Schwierigkeit: PACE, RISE, GRUDGE und die Anteile in addRow. Neues Hindernis: Eintrag in THINGS.
- Gabelstapler: web/stapler.js, im Hof des Weinguts Hofmann, Modelle in web/forklift.js. Vier Paletten müssen auf den Anhänger, Zeit plus FINE
  Sekunden je zerbrochene Kiste. Gerechnet wird in Hofkoordinaten (YARD), HOMES, TRAILER, START und HELPER müssen zu winery in
  tools/landmarks.py passen. stage.open mit drive: true lässt die Autosteuerung an (controls.drive). Gelenkt wird hinten. Eine Taste für die
  Gabel, option() entscheidet nach der Lage. room() prüft Stapler und Ladung gegen alles, dafür sind die eigenen Hindernisse (OWN) im Spiel
  abgeschaltet. Schwierigkeit: SOFT, LIMIT, TOP und die Toleranzen in straight, liftable und slotBelow. Der Helfer ist frei erfunden.
- Schaukelspringen: web/swing.js, auf der Doppelschaukel des Spielplatzes gegen ein Kind. SPOT muss zu SWINGS in tools/playground.py passen, die
  Sitze zeichnet das Spiel (swing ohne seat). Halten = Schwung, nach oben = Absprung, kurz vor dem Boden nochmal drücken = Landung.
  Schwierigkeit: PUSH, BOOST, CLEAN (Zeitfenster der Landung), RIVAL (Weiten des Kindes).
- Geisterstunde: web/bar.js (Ablauf) und web/hall.js (Saal), Eingang an der Haupttür der Festhalle. Halloween-Party, der Spieler steht hinter der
  Bar. Nach Ansichten: Dach mit Leimbindern, Fensterbänder mit blauen Rahmen, graue Latten, Körbe, Ringe, Uhr, blaues Licht. Erfunden: Lage und
  Aussehen der Bar, Bühne, Schmuck, Gäste und DJ Rippchen. Der Saal entsteht erst beim ersten Betreten und liegt
  am echten Platz auf einer eigenen Ebene (LAYER, camera.layers) mit eigenem Licht: Drinnen wird nur er gezeichnet, draußen nie. Neues im Saal
  braucht deshalb hall.settle(). Gerechnet wird in Saalkoordinaten (HALL), der Spieler steht fest (STAND).
  Ziel ist, was der Mitte des Bilds am nächsten liegt (aims, AIM), option() entscheidet, was der Druck tut. Die Uhr startet mit dem ersten Zapfen.
  mode (groove, rise, drop, stop) steuert Musik, Licht, Menge und Trinkgeld zugleich.
  Schwierigkeit: flow in DRINKS, NICE und FAIR (Füllstand), EVERY, PATIENCE, TWICE, THIRST und DRY (Durst des DJs).
- Musik: web/music.js, nur in der Geisterstunde, selbst geschrieben und im Browser erzeugt (WebAudio), keine Tondateien. beat ist der Takt, nach dem
  Licht und Menge gehen, er läuft auch ohne Ton weiter. Ausschalten über sound in stage.open (Knopf und Taste T).
- web/controls.js: Maus und Tastatur oder Touch (linke Hälfte Daumenstick, rechte Hälfte umsehen). Es zählt, womit das
  Startbild angeklickt wird. Im Hochformat ist der Blickwinkel größer. Touch ist nur mit nachgestellten Gesten getestet,
  noch nicht auf einem echten Handy.
- Tempo: Ziel sind 60 Bilder/s auf Intel-UHD-Grafik. Wenige Zeichenaufträge sind wichtiger als wenige Dreiecke.
  main.js senkt bei Bedarf die Auflösung.
- Veröffentlichen: Nur für Freunde, mit Passwort. tools/publish.mjs packt web/data in eine verschlüsselte Datei (PBKDF2, AES-GCM), web/data.js
  fragt nach dem Passwort und öffnet sie. Deshalb Dateien aus data/ nur über load() und loadImage() holen, nie direkt mit fetch oder src.
  Ob verschlüsselt ist, steht in <script id="lock">, das publish.mjs in index.html einsetzt. Der Code selbst ist lesbar (Repo ist öffentlich).
  Braucht https (crypto.subtle). Passwörter und dist/ gehören nicht ins Repo.
- --burg ist noch nicht mit echten Daten getestet.

## Nächste Schritte (nach Absprache)
1. Weitere Häuser wie in tools/landmarks.py nachbauen (braucht Angaben oder eigene Fotos)
2. Burg Hoheneck

## Regeln
- Die Quellenangabe in web/index.html bleibt sichtbar (CC BY 4.0).
- Keine Google-Street-View- oder Google-Maps-Bilder als Texturen.
- Fotos: Personen und Kennzeichen unkenntlich machen.
