"""Farben, Fenster und Türen der Häuser an der Oberndorfer Straße zwischen Kirche und Weingut, aufgebaut wie LOOKS und FRONTS in landmarks.py.

Nach Ansichten von Hand eingetragen (nur Maße und Farben, keine Bilder). Alles Plastische steht in oberndorfer.py. Geschätzt sind Rückseiten,
Hofseiten, die von der Straße aus nicht zu sehen sind, und die Nordseite von Nr. 2.
"""
from facades import BROWN, DOOR, GARAGE, GATE, GLASS, MUNTIN, NARROW, PLANKS, ROLLER, SHOP, SHUTTER, SMALL, WHITE, WINDOW, row, with_shutters

N1, N2, N4, N6, N8, N10, N12, N14, N16, N18 = "1671642", "1671607", "1671606", "1671605", "1671604", "1671603", "1671601", "1671602", "1671600", "1671599"
HUT, FLATS, PORT, PHARMACY, GARAGE_11, N15 = "1671902", "1671889", "1671893", "1671646", "1671963", "1671850"
STABLE, BARN, SHED, SIDE_16, OLD_BARN = "1672331", "1672330", "1671892", "1671894", "1671961"  # Hof von Nr. 18, Anbau von Nr. 16, Scheune an der Kirche
OCHRE, LILAC, PINKISH, MOSS, LEMON, SAGE = (228, 176, 78), (164, 184, 236), (240, 148, 118), (124, 148, 126), (250, 224, 148), (142, 168, 140)
WALNUT, UMBER, TAUPE, BLIND, WINE = (116, 78, 60), (122, 76, 66), (98, 72, 60), (232, 232, 228), (136, 62, 66)

# Je Haus: Putz, Ziegel, Traufbrett
OBER_LOOKS = {
    N2: (OCHRE, (148, 104, 86), (104, 80, 68)), N4: (LILAC, (172, 82, 64), (112, 78, 58)), N6: ((244, 240, 220), (206, 102, 74), (122, 86, 66)), HUT: ((250, 249, 245), (222, 98, 66), (110, 72, 60)),
    N8: ((192, 204, 120), (172, 88, 70), (230, 146, 98)), N10: ((216, 220, 182), (112, 92, 88), (96, 82, 78)), N12: (PINKISH, (106, 86, 84), (72, 60, 58)), N14: (PINKISH, (106, 86, 84), (72, 60, 58)),
    N16: (MOSS, (168, 86, 72), (86, 62, 56)), SIDE_16: ((232, 226, 210), (210, 104, 76), (110, 82, 70)), FLATS: ((250, 249, 245), (224, 108, 72), (240, 236, 228)), PORT: ((250, 249, 245), (224, 104, 70), (124, 74, 60)),
    N18: ((249, 248, 244), (142, 118, 106), (92, 70, 60)), STABLE: ((249, 248, 244), (196, 104, 78), (92, 62, 54)), BARN: ((236, 226, 204), (206, 112, 84), (110, 82, 70)), SHED: ((242, 228, 190), (150, 120, 110), (110, 82, 70)),
    PHARMACY: (LEMON, (180, 94, 74), (170, 172, 174)), GARAGE_11: ((250, 249, 245), (152, 98, 80), (122, 86, 66)), N15: (SAGE, (124, 92, 82), (70, 56, 52)),
}


def grid(art, us, zs, w, h, color=WHITE):
    return [(art, u, z, w, h, color) for z in zs for u in us]


def one_sided(us, z, w, h, color):
    """Fenster, an denen nur links ein Laden hängt."""
    return row(MUNTIN, us, z, w, h) + [(SHUTTER, u - w * 0.98, z, w * 0.86, h, color) for u in us]


def ahead(items, out=0.08):
    """Rückt Fenster vor, wo die Wand in den Daten hinter die gemeinsame Ebene läuft und die Fasche sie sonst verdeckt."""
    return [(*item, out) for item in items]


STREET_8 = (1.7, 4.95, 8.2)
# (Haus, Blickrichtung, Breite, wenn mehrere Wände in fast dieselbe Richtung schauen): Öffnungen (Art, Mitte u, Unterkante z, Breite, Höhe, Farbe)
OBER_FRONTS = {
    # Nr. 2: gelbes Eckhaus, Straße, Hof, Schulstraße
    (N2, 93.8): [*row(ROLLER, (2.3, 6.2), 1.05, 1.3, 1.25, BLIND), *row(WINDOW, (2.3, 6.2), 4.05, 1.3, 1.4)],
    (N2, 183.2): [*grid(WINDOW, (2.6, 6.2, 13.0), (1.05, 4.05), 1.25, 1.35), (WINDOW, 9.6, 4.05, 1.25, 1.35, WHITE), (DOOR, 9.6, 0.2, 1.1, 2.2, WALNUT)],
    (N2, 3.8): [*grid(WINDOW, (2.4, 6.0, 13.2, 17.0), (1.05, 4.05), 1.25, 1.35), (WINDOW, 9.6, 4.05, 1.25, 1.35, WHITE), (DOOR, 9.6, 0.15, 1.1, 2.2, WALNUT)],
    (N2, 273.8): row(WINDOW, (2.4, 6.4), 4.6, 1.1, 1.2),
    # Nr. 4: blau, oben Fachwerk
    (N4, 92.2): [(WINDOW, 2.75, 0.75, 1.9, 1.55, WHITE), (WINDOW, 8.35, 1.0, 0.85, 1.2, WHITE), *row(MUNTIN, (4.5, 5.5), 4.75, 0.72, 1.1), *row(NARROW, (4.45, 5.25), 7.5, 0.24, 0.45)],
    (N4, 181.8): [(WINDOW, 13.1, 0.95, 1.5, 1.35, WHITE), (WINDOW, 9.3, 0.95, 1.3, 1.35, WHITE), (DOOR, 6.4, 0.1, 1.1, 2.15, WALNUT), *row(WINDOW, (1.8, 4.2), 0.95, 1.2, 1.35)],
    (N4, 1.9): row(WINDOW, (2.4, 6.0, 9.6), 0.95, 1.2, 1.35), (N4, 271.8): [(WINDOW, 4.8, 4.8, 1.1, 1.15, WHITE)],
    # Nr. 6: cremeweiß, Giebel zur Straße
    (N6, 94): [*grid(MUNTIN, (2.75, 6.6), (1.0, 3.75), 1.5, 1.3), (MUNTIN, 4.66, 6.6, 1.2, 1.15, WHITE)],
    (N6, 4): [*grid(MUNTIN, (2.1, 5.4, 12.6), (1.0, 3.75), 1.05, 1.25), (MUNTIN, 9.0, 3.75, 1.05, 1.25, WHITE), (DOOR, 9.0, 0.1, 1.1, 2.15, WALNUT)],
    (N6, 184): [*grid(MUNTIN, (2.6, 6.0, 12.9), (1.0, 3.75), 1.2, 1.3), (MUNTIN, 9.4, 3.75, 1.2, 1.3, WHITE), (DOOR, 9.4, 0.1, 1.1, 2.15, WALNUT)],
    (N6, 273.3): [*grid(MUNTIN, (2.6, 6.7), (1.0, 3.75), 1.1, 1.25)],
    (HUT, 93.8): [(MUNTIN, 2.3, 0.95, 0.6, 0.85, WHITE)], (HUT, 3.8): [(MUNTIN, 2.1, 1.0, 0.6, 0.8, WHITE)], (HUT, 183.7): [(DOOR, 2.4, 0.05, 0.95, 2.0, WHITE)],
    # Nr. 8: grün mit braunen Brettläden
    (N8, 90.2): [*with_shutters(STREET_8, 1.0, 1.1, 1.35, UMBER, MUNTIN), *with_shutters(STREET_8, 3.85, 1.1, 1.4, UMBER, MUNTIN), *with_shutters((3.45, 6.45), 6.45, 0.9, 1.15, UMBER, MUNTIN), (SMALL, 4.96, 8.5, 0.6, 0.65, WHITE)],
    (N8, 179.7): [*with_shutters((2.0, 5.2, 11.0), 1.0, 1.1, 1.3, UMBER, MUNTIN), (DOOR, 8.1, 0.1, 1.1, 2.15, WALNUT), *with_shutters((2.0, 5.2, 8.1, 11.0), 3.75, 1.1, 1.25, UMBER, MUNTIN)],
    (N8, 1.2): [item for z in (1.0, 3.75) for item in with_shutters((2.0, 6.3, 10.6), z, 1.1, 1.25, UMBER, MUNTIN)],
    (N8, 270): ahead([*with_shutters((2.6, 7.6), 1.0, 1.0, 1.25, UMBER, MUNTIN), *with_shutters((2.6, 7.6), 3.75, 1.0, 1.25, UMBER, MUNTIN)]),
    # Nr. 10: schmal, heller Rauputz
    (N10, 91.2): [(WINDOW, 2.5, 0.85, 1.6, 1.2, WHITE), (WINDOW, 2.5, 3.65, 1.5, 1.3, WHITE), *row(NARROW, (2.27, 2.73), 6.25, 0.34, 0.75)],
    (N10, 0.9): [(WINDOW, 2.5, 1.0, 1.35, 1.05, WHITE), (DOOR, 5.3, 0.1, 1.05, 2.15, WALNUT), *row(WINDOW, (8.4, 12.6, 16.8), 1.0, 1.15, 1.2), *row(WINDOW, (2.5, 5.3, 8.4, 12.6, 16.8), 3.7, 0.95, 1.15)],
    (N10, 270.9): [(WINDOW, 2.4, 3.7, 1.2, 1.25, WHITE)], (N10, 181.3): [],
    # Nr. 12 und 14: lachsrosa mit halb geschlossenen Rollläden
    (N12, 91.8): [(ROLLER, 2.15, 0.9, 1.45, 1.3, BLIND), (ROLLER, 5.75, 0.9, 1.9, 1.3, BLIND), (ROLLER, 2.15, 3.7, 1.35, 1.35, BLIND), (ROLLER, 5.75, 3.7, 1.7, 1.35, BLIND), *row(ROLLER, (3.05, 5.0), 6.2, 0.95, 1.15, BLIND)],
    (N12, 180.9): [*row(ROLLER, (2.3, 9.4), 0.9, 1.4, 1.3, BLIND), (DOOR, 5.9, 0.1, 1.1, 2.2, (226, 222, 212)), *row(ROLLER, (2.3, 5.9, 9.4), 3.7, 1.25, 1.3, BLIND)], (N12, 1.8): [], (N12, 269.7): [],
    (N14, 180.7): [*grid(ROLLER, (2.2, 5.6, 12.8), (1.1, 3.95), 1.3, 1.3, BLIND), (ROLLER, 9.2, 3.95, 1.3, 1.3, BLIND), (DOOR, 9.2, 0.1, 1.1, 2.2, (226, 222, 212))], (N14, 89.7): [], (N14, 270.9): grid(ROLLER, (2.3, 5.7), (1.1, 3.95), 1.2, 1.3, BLIND), (N14, 0.6): [],
    # Nr. 16: dunkelgrün, braune Fenster mit breiten weißen Faschen
    (N16, 104.3): [*grid(BROWN, (1.9, 4.45, 7.0, 9.35), (1.1, 3.8), 1.05, 1.35), (ROLLER, 3.35, 6.5, 1.0, 1.15, BLIND), *row(BROWN, (5.65, 7.75), 6.5, 0.9, 1.15), (SMALL, 5.55, 8.95, 0.6, 0.7, WHITE)],
    (N16, 194.8): [*row(BROWN, (3.3, 5.7, 8.1, 10.5), 3.8, 1.05, 1.35), *row(BROWN, (3.3, 5.7), 1.15, 1.05, 1.25), *row(ROLLER, (8.1, 10.4), 1.15, 1.05, 1.25, BLIND),
                    *ahead([*row(BROWN, (12.9, 15.4, 18.0), 3.8, 1.05, 1.35), *row(BROWN, (15.9, 18.3), 1.15, 1.05, 1.25), (GARAGE, 13.0, 0.1, 2.5, 2.3, (246, 245, 240))])],
    (N16, 13.8): [*grid(BROWN, (2.2, 5.6, 9.2, 12.8), (1.1, 3.8), 1.05, 1.3)], (N16, 284.7): [],
    (SIDE_16, 183.3): [(GATE, 2.2, 0.05, 2.9, 2.5, WALNUT)], (SIDE_16, 181.8): [(GATE, 2.0, 0.05, 2.8, 2.9, WALNUT)],
    # Das weiße Mehrfamilienhaus im Hof, Unterstand mit Rundbögen
    (FLATS, 95.4): [*row(WINDOW, (1.7, 4.0), 1.15, 0.95, 1.4), (ROLLER, 6.4, 1.15, 0.95, 1.4, BLIND), (DOOR, 9.9, 0.45, 2.1, 2.3, WALNUT), (WINDOW, 13.9, 1.15, 1.2, 1.4, WHITE),
                    *row(ROLLER, (1.7, 4.7, 6.1), 4.2, 0.95, 1.4, BLIND), (SMALL, 7.9, 4.5, 0.7, 1.0, WHITE), *row(WINDOW, (10.2, 13.9), 4.2, 1.15, 1.4)],
    (FLATS, 5.5): grid(WINDOW, (3.0, 6.0, 9.0), (1.15, 4.2), 1.15, 1.4), (FLATS, 185.5): grid(WINDOW, (3.0, 9.0), (1.15, 4.2), 1.15, 1.4), (FLATS, 275.4): grid(WINDOW, (2.4, 6.2, 10.2, 14.0), (1.15, 4.2), 1.25, 1.4),
    (PORT, 98.6): [], (PORT, 8.6): [], (PORT, 273.4): [], (PORT, 188.7): [],
    # Nr. 18: weiß mit Walmdach, Haustür zum Hof. Im Hof die Scheunen mit offenem Tor
    (N18, 189.8): [(WINDOW, 1.5, 1.55, 0.8, 1.1, WHITE), (ROLLER, 4.1, 1.45, 1.6, 1.3, BLIND), (DOOR, 7.9, 0.72, 1.15, 2.2, (246, 246, 242)), (WINDOW, 12.8, 1.3, 2.5, 1.5, WHITE), (WINDOW, 1.5, 4.55, 0.8, 1.15, WHITE),
                  (WINDOW, 4.1, 4.45, 1.6, 1.3, WHITE), (WINDOW, 7.9, 4.45, 0.9, 1.3, WHITE), (WINDOW, 12.8, 4.3, 2.3, 1.5, WHITE)],
    (N18, 100.5): [(WINDOW, 2.4, 1.3, 2.2, 1.5, WHITE), (WINDOW, 7.7, 1.3, 1.25, 1.45, WHITE), (WINDOW, 2.4, 4.35, 2.2, 1.45, WHITE), (WINDOW, 7.7, 4.35, 1.25, 1.45, WHITE)],
    (N18, 10): [(WINDOW, 2.6, 1.3, 1.6, 1.4, WHITE), (WINDOW, 2.6, 4.4, 1.3, 1.35, WHITE), *row(SMALL, (6.6, 9.6), 4.7, 0.75, 1.0), (WINDOW, 12.4, 4.4, 1.2, 1.35, WHITE)], (N18, 279.8): [],
    (STABLE, 182.8): [(WINDOW, 9.6, 1.0, 1.0, 1.1, WHITE), *row(MUNTIN, (2.4, 5.6, 8.8), 3.5, 0.85, 1.05)],
    (BARN, 94.1): [(GATE, 5.0, 0.05, 3.6, 3.3, WALNUT)], (BARN, 185.2): [(PLANKS, 5.3, 4.6, 1.2, 1.4, WALNUT)],
    (SHED, 103.3): [], (SHED, 191.9): [], (SHED, 12.5): [(DOOR, 3.0, 0.05, 1.0, 2.05, (226, 222, 212))], (SHED, 282.6): [],
    # Apotheke: links zwei Schaufenster, dann die Tür, rechts noch ein Schaufenster
    (PHARMACY, 276.4): [*row(WINDOW, (1.95, 4.55, 7.2, 9.85), 4.05, 1.05, 1.5), *row(SHOP, (1.95, 4.55, 9.85), 0.8, 1.45, 1.85, (150, 154, 158)), (GLASS, 7.2, 0.45, 1.15, 2.3, (104, 108, 112))],
    (PHARMACY, 6.4): [*row(WINDOW, (2.4, 5.6, 8.8, 12.0, 14.9), 4.05, 1.05, 1.45), *row(WINDOW, (2.4, 5.6, 8.8, 12.0), 1.2, 1.05, 1.45)],
    (PHARMACY, 186.6): [*grid(WINDOW, (2.6, 6.2, 13.4), (1.2, 4.05), 1.05, 1.45), (WINDOW, 9.8, 4.05, 1.05, 1.45, WHITE), (DOOR, 9.8, 0.3, 1.1, 2.2, WALNUT)], (PHARMACY, 96): row(WINDOW, (2.2, 9.6), 4.05, 1.05, 1.45),
    (GARAGE_11, 7.3): [], (GARAGE_11, 277.3): [(SMALL, 2.9, 3.6, 0.7, 0.7, WHITE)], (GARAGE_11, 96.9): [], (GARAGE_11, 187.3): [],
    # Nr. 15: Giebel mit Balkon zur Einfahrt, davor die Garage, Straßenseite mit Vorbau
    (N15, 44.2, 11.0): [(WINDOW, 5.8, 1.0, 1.35, 1.2, WHITE), (ROLLER, 9.1, 0.85, 1.6, 1.4, BLIND), (WINDOW, 3.3, 3.85, 1.9, 1.25, WHITE), (GLASS, 6.1, 3.15, 0.95, 2.05, WHITE),
                  *row(WINDOW, (4.25, 6.85), 6.4, 0.9, 1.15), (SMALL, 5.55, 8.75, 0.55, 0.75, WHITE)],
    (N15, 314.1): [(BROWN, 2.3, 1.0, 1.75, 1.35, WHITE), (ROLLER, 9.0, 1.05, 1.05, 1.25, BLIND), (BROWN, 12.6, 1.05, 1.2, 1.25, WHITE), (BROWN, 2.3, 3.85, 1.65, 1.35, WHITE), *row(BROWN, (6.1, 9.0, 12.6), 3.95, 0.95, 1.2)],
    (N15, 134.1): [*row(WINDOW, (3.0, 7.0), 4.0, 1.2, 1.2)], (N15, 220.2): [], (N15, 127.1): [], (N15, 43.1, 3.4): [(GARAGE, 1.7, 0.05, 2.7, 2.15, (238, 238, 234))], (N15, 304.2, 1.28): [], (N15, 44, 1.6): [],
    # Das rosa Eckhaus gegenüber (siehe church_looks.py): zur Straße hängt je Fenster nur ein Laden
    (N1, 291.1): [item for z in (1.1, 3.9) for item in one_sided((2.3, 5.2, 8.1, 11.0, 13.9), z, 1.0, 1.35, WINE)],
    # Fachwerkscheune an der Kirche: Tor und Tür zur Straße, im Giebel nur die Läden
    (OLD_BARN, 272.6): [(SMALL, 1.5, 1.35, 0.8, 0.7, WHITE), (PLANKS, 4.4, 0.05, 1.1, 2.1, TAUPE), (GATE, 10.3, 0.05, 3.3, 2.3, TAUPE), *row(PLANKS, (3.0, 6.5, 10.0), 3.0, 1.0, 1.15, WALNUT)],
    (OLD_BARN, 182.1): row(PLANKS, (2.0, 4.1), 3.0, 1.0, 1.2, WALNUT),
}

# Faschen um die Fenster, Sockel (Höhe, Farbe)
OBER_TRIMS = {
    N2: ((250, 246, 232), 0.09), N4: ((250, 248, 242), 0.08), N6: ((192, 188, 182), 0.12), HUT: ((228, 228, 224), 0.06), N8: ((250, 250, 246), 0.07), N10: ((248, 248, 240), 0.08), N12: ((250, 246, 240), 0.1), N14: ((250, 246, 240), 0.1),
    N16: ((250, 249, 245), 0.17), N18: ((226, 222, 214), 0.06), PHARMACY: ((178, 182, 186), 0.11), N15: ((226, 218, 200), 0.1), FLATS: ((236, 234, 228), 0.06),
}
OBER_PLINTHS = {
    N4: (0.3, (150, 152, 160)), N6: (0.35, (186, 180, 168)), N8: (0.35, (178, 184, 136)), N10: (0.35, (176, 178, 156)), N12: (0.3, (186, 134, 114)), N14: (0.3, (186, 134, 114)), N16: (0.5, (200, 200, 192)),
    N18: (0.55, (214, 212, 206)), PHARMACY: (0.42, (176, 176, 172)), N15: (0.4, (120, 138, 120)), FLATS: (0.4, (214, 210, 202)),
}
