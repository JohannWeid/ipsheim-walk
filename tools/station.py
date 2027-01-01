"""Der Bahnhof Ipsheim und das Stück bis zur Festhalle: Bahnsteig, Güterschuppen, Parkplatz, Bahnübergänge und der Steg über den Bach.

Lage und Maße sind am amtlichen Luftbild (DOP20), am Gelände und am Oberflächenmodell abgelesen: Kante, Breite und Höhe des Bahnsteigs, Vordach,
Wartehaus, Fahrradstand, Buchten, Betonstreifen, Pflanzreihen, Haltelinien. Farben und Aussehen des Bahnhofs, des Wartehauses, der
Schilder und der Ladesäule stammen von Ansichten (keine Bilder im Repo). Geschätzt sind die Seiten ohne Ansicht: beide Giebel und die
Straßenseite des Güterschuppens, die Rückseite des Bahnhofs, der Anbau, die Schranken und der Steg.

Alle Zahlen sind Meter östlich und südlich von ANCHOR, unabhängig von config.json.
"""
import numpy as np
from scipy import ndimage

from ground import PALETTE, field_from_mask, height_on
from landmarks import BOX, CONCRETE, CREAM, GERANIUM, HEDGE, OAK, RING, ROD, ROOF, STEEL, STONE
from playground import DARK, LARCH, RED, Spot, bench, strip
from props import KIND, turn_front
from sport import BAY, JOINT, SLAB, WHITE, band, to_map
from surface import MATERIALS

OLIVE, TIMBER = (146, 158, 104), (222, 214, 194)
SHEET, SHELTER, BLUE, ANTHRACITE = (156, 164, 168), (204, 210, 210), (46, 74, 140), (70, 76, 84)
TILE, OCHRE = (186, 82, 72), (250, 246, 232)

# Gleisachse von Südwest nach Nordost, wie in den amtlichen Daten
TRACK = np.array([(177.2, 177.9), (198.2, 159.0), (209.1, 148.6), (229.5, 128.5), (256.4, 100.2), (265.8, 90.7), (297.0, 56.3), (398.2, -53.9)])
EDGE, SLABS = 1.9, 3.3  # Bahnsteigkante und Ende der Platten: Meter neben der Gleisachse
START, OLD_END, END = (196.0, 161.0), (224.0, 130.5), (277.6, 77.6)  # Anfang, Beginn des breiten Teils und Ende des Bahnsteigs


def along(p):
    """Strecke bis zum Lotpunkt von p auf der Gleisachse."""
    best, run = (np.inf, 0.0), 0.0
    for a, b in zip(TRACK, TRACK[1:]):
        way = b - a
        long = np.linalg.norm(way)
        t = np.clip((np.array(p) - a) @ way / long ** 2, 0, 1)
        best = min(best, (float(np.linalg.norm(a + way * t - p)), run + long * t))
        run += long
    return best[1]


def beside(s, off):
    """Punkt neben dem Gleis, off Meter nach Nordwesten, und die Richtung des Gleises."""
    for a, b in zip(TRACK, TRACK[1:]):
        long = np.linalg.norm(b - a)
        if s <= long or b is TRACK[-1]:
            way = (b - a) / long
            return a + way * s + np.array([way[1], -way[0]]) * off, way
        s -= long


def edging(p, q, near, far, step=2.0):
    """Streifen neben dem Gleis von p bis q als konvexe Vierecke."""
    marks = np.linspace(along(p), along(q), max(2, round(abs(along(q) - along(p)) / step) + 1))
    return [[tuple(beside(a, near)[0]), tuple(beside(b, near)[0]), tuple(beside(b, far)[0]), tuple(beside(a, far)[0])] for a, b in zip(marks, marks[1:])]


CORNER, EU, EV = np.array([350.5, -47.35]), np.array([0.677, -0.736]), np.array([0.736, 0.677])  # Parkplatz: u am Gleis entlang, v zum Gleis hin


def lot(u, v):
    return tuple(float(c) for c in CORNER + EU * u + EV * v)


def plot(u0, u1, v0, v1):
    return [lot(u0, v0), lot(u1, v0), lot(u1, v1), lot(u0, v1)]


LOT = [(360.4, -55.8), (366.3, -57.3), (378.5, -46.4), (380.6, -42.8), (373.0, -35.4), lot(-103.3, 24.2), (296.0, 42.8), (290.1, 37.4), (284.8, 31.3), lot(-96, 0.4),
       lot(-52.5, 0.0), lot(-37, 0.0), (323.0, -23.5), (332.6, -34.6), (335.7, -29.4), (338.4, -35.0), (342.6, -38.2), (349.0, -44.2), (350.5, -47.4)]
LANE = [(378.3, -46.6), (381.4, -43.2), (393.4, -55.4), (391.0, -58.2)]  # Zufahrt zum Schalthaus am Bahnübergang
# Buchten: am Nordwestrand und zu beiden Seiten der Streifen, mit der Richtung, in die man einparkt
BAYS = [([(351.0, -47.2), (360.3, -55.3), (363.8, -52.1), (354.4, -43.6)], "v"), ([(343.0, -37.9), (349.2, -43.8), (353.0, -40.2), (346.7, -34.2)], "v"),
        ([(336.0, -29.6), (338.4, -33.9), (343.0, -29.6), (339.4, -26.0)], "v"), (plot(-51.9, -36, 0.1, 4.9), "v"), (plot(-64, -53.1, 0.1, 4.9), "v"),
        (plot(12.6, 17.0, 5.0, 21.2), "u"), (plot(0.5, 5.3, 12.6, 22.4), "u"), (plot(-5.3, -0.5, 12.6, 23.2), "u"), (plot(-17.0, -12.2, 12.4, 23.2), "u"),
        (plot(-22.3, -18.0, 12.4, 23.2), "u"), (plot(-34.5, -29.8, 12.4, 23.2), "u"), (plot(-40.0, -35.5, 12.4, 23.2), "u"),
        (plot(-52.0, -47.3, 12.4, 23.2), "u"), (plot(-57.8, -53.0, 12.4, 23.2), "u"), (plot(-69.5, -64.8, 13.6, 23.2), "u")]
SHRUBS = [(17.6, np.arange(6.2, 20.6, 2.1)), (12.9, (1.9, 3.8, 5.7)), (0.0, (14.6, 15.8, 19.4)), (-17.5, (12.6, 14.0, 16.4, 18.0, 20.6, 22.6)),
          (-35.0, (13.2, 15.0, 17.6, 19.6, 22.6)), (-52.5, (11.4, 13.0, 15.4, 17.0, 19.0, 21.4, 23.2))]
PARKED = [((348.3, -20.8), 1, 0.13), ((351.2, -18.4), 1, 0.55), ((323.4, 2.7), 1, 0.8), ((311.6, 0.9), 0, 0.35), ((318.0, 11.6), -1, 0.66), ((321.4, 15.2), -1, 0.27),
          ((296.4, 33.4), 0, 0.9), ((357.4, -48.6), 0, 0.42), ((366.0, -38.2), 1, 0.72)]  # Platz, Richtung (1 und -1: am Gleis entlang), Ton

BED = [(259.9, 64.9), (261.4, 63.3), (263.8, 62.6), (265.6, 63.6), (265.9, 66.0), (264.6, 68.2), (262.0, 68.6), (260.3, 67.2)]  # Rondell mit der alten Pumpe
PLACE = [(266.1, 61.2), (269.5, 59.7), (275.4, 65.3), (279.4, 69.0), (281.0, 71.8), (277.2, 76.4), (262.6, 91.6), (256.6, 87.4), (264.4, 79.0), (271.0, 73.6), (271.0, 69.0), (267.4, 64.4)]
SIDE = [(276.0, 65.6), (296.2, 43.0), (299.0, 45.6), (281.2, 67.0), (279.6, 69.2)]  # Betonstreifen zwischen Schuppen und Gleis
APRON = [(266.0, 60.9), (269.4, 59.7), (290.1, 37.4), (284.8, 31.3), (279.6, 37.0), (272.6, 46.6), (266.4, 52.6), (258.4, 55.4), (256.8, 58.6), (259.4, 62.4)]  # Vorplatz bis zum Schuppen
PARK_PATH = strip((219.6, 60.6), (238.4, 75.6), 0.85)
STEG = ((325.1, -61.9), (321.2, -54.8))  # Steg, wo der Fußweg zur Festhalle den Bach kreuzt
YARD = [(256.4, 86.6), (255.6, 89.4), (246.6, 101.6), (245.0, 96.4), (249.0, 88.6), (253.0, 85.6)]  # Wiese mit Spielturm hinter dem Zaun

WIDE, NARROWER = edging(OLD_END, END, EDGE - 0.1, 5.1), edging(START, OLD_END, EDGE - 0.1, 4.1)
SIDING = edging((294.0, 59.5), (383.0, -37.3), 2.0, 4.6, 6.0)  # Schotterweg neben dem Gleis
# Bereich, in dem nur die genannten Flächen befestigt sind, der Rest ist Wiese
AROUND = [(284.0, 30.0), (287.6, 20.4), (316.2, -12.6), (321.6, -19.8), (333.2, -36.0), (338.0, -41.4), (352.2, -52.4), (366.4, -58.8), (392.0, -59.4), (395.6, -57.0),
          (386.0, -44.0), (300.0, 50.4), (296.4, 42.8), (290.1, 37.4)]
FLOORS = [(LOT, "asphalt"), (LANE, "gravel"), (APRON, "concrete"), (PLACE, "concrete"), (SIDE, "concrete"), (PARK_PATH, "paving"),
          *((ring, "concrete") for ring in (*NARROWER, *WIDE)), *((ring, "gravel") for ring in SIDING)]
MEADOWS = [BED, YARD, [(313.4, 18.6), (316.4, 15.4), (320.0, 21.4), (317.4, 25.2), (314.6, 23.4)]]  # das letzte: Sitzgruppe am Parkplatz
# Hier steht nichts Erfundenes: keine Zäune, Büsche, Bänke
CLEAR = [LOT, LANE, PLACE, SIDE, APRON, BED, YARD, [(260.8, 71.8), (262.8, 68.2), (270.6, 74.2), (265.6, 76.2)], *NARROWER, *WIDE, *edging(START, END, 4.0, 7.4, 8.0), *SIDING, strip(*STEG, 2.2), PARK_PATH]

STATION, SHED = "1671706", "1672097"
ROAD = [(317.1, -22.8), (326.7, -34.4), (332.6, -41.1), (334.9, -43.4), (339.2, -47.4), (343.8, -51.5), (348.6, -55.0), (353.8, -58.0), (357.7, -59.8), (363.2, -61.8),
        (369.0, -63.3), (375.0, -64.3), (381.0, -64.6), (387.0, -64.2), (392.0, -63.3)]
# Bahnübergänge: Mitte, Richtung der Straße, Abstand der Haltelinien, Platz der beiden Schranken (jeweils rechts der Fahrbahn)
CROSSINGS = [((403.0, -60.4), (0.955, 0.296), 8.8, ((394.5, -58.5), (411.5, -62.3))), ((176.6, 177.1), (0.735, 0.678), 7.8, ((172.2, 178.9), (184.9, 178.4)))]


def here(w):
    """Gibt es den Bahnhof in diesen Daten?"""
    return any(h["id"] == STATION for h in w["town"]["houses"])


def off_limits(w):
    """Abstand zu den Flächen, auf denen kein Stamm stehen darf: Parkplatz, Bahnsteig, Steg."""
    if not here(w):
        return np.full(w["grid"].shape, 99.0, np.float32)
    return field_from_mask(w["grid"].fill([to_map(ring) for ring in (LOT, PLACE, SIDE, *NARROWER, *WIDE, strip(*STEG, 1.7))]), 0.5)


def dashes(points, on, off, width=0.12):
    """Gestrichelte Mittellinie entlang eines Linienzugs."""
    points = np.array(points, float)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
    at = lambda s: np.array([np.interp(s, run, points[:, 0]), np.interp(s, run, points[:, 1])])
    return [(WHITE, band(at(s), at(min(s + on, run[-1])), width)) for s in np.arange(off, run[-1] - 0.5, on + off)]


def markings(w):
    """Was im Bahnhofsumfeld auf den Boden gezeichnet wird, wie surfaces in sport.py."""
    if not here(w):
        return []
    out = []
    for u, v0, v1 in ((0.0, 0.0, 24.5), (-17.5, 0.0, 24.6), (-35.0, 4.0, 25.0), (-52.5, 0.0, 14.3), (-70.0, 0.4, 13.3)):
        out.append((SLAB, plot(u - 0.36, u + 0.36, v0, v1)))
    out += [(SLAB, [(284.6, 31.9), (285.4, 31.1), (290.4, 36.4), (289.7, 37.1)]), (SLAB, plot(-103, -70.4, 12.9, 13.35))]
    for ring, heading in BAYS:
        out.append((BAY, ring))
        a, b, c, d = (np.array(p, float) for p in ring)
        if heading == "u":  # nebeneinander quer zum Gleis
            a, b, c, d = b, c, d, a
        count = max(1, round(np.linalg.norm(b - a) / 2.45))
        out += [(JOINT, band(a + (b - a) * t, d + (c - d) * t, 0.16)) for t in np.linspace(0, 1, count + 1)]
    for (x, z), (dx, dz), stop, _ in CROSSINGS:  # durchgezogene Linie und Haltelinien
        c, way = np.array([x, z]), np.array([dx, dz])
        right = np.array([-dz, dx])
        out.append((WHITE, band(c - way * (stop + 2), c + way * (stop + 2), 0.12)))
        for s in (-1, 1):
            out.append((WHITE, band(c + way * s * stop - right * s * 0.15, c + way * s * stop - right * s * 2.6, 0.5)))
    return out + dashes(ROAD, 2.8, 3.2)


def repaint(w, materials):
    """Legt Beläge und Wiesen rund um den Bahnhof fest. Liefert (Grundstücksfeld, Belagnummern) und ändert w["paving"] und die Grundfarbe.

    lawn und firm sagen plants() in props.py, wo dadurch Gras wächst und wo keines mehr.
    """
    lots = w["fields"]["private"]
    w["lawn"], w["firm"] = np.zeros(lots.shape, bool), np.zeros(lots.shape, bool)
    if not here(w):
        return lots, materials
    fill = lambda *rings: w["grid"].fill([to_map(ring) for ring in rings])
    lots, materials = lay(w, lots, materials, FLOORS, (fill(AROUND) & ~fill(*(ring for ring, _ in FLOORS))) | fill(*MEADOWS))
    w["solar"] = w["solar"] | fill([(273.0, 63.0), (275.3, 65.1), (296.0, 42.8), (293.3, 40.2)])  # die ganze Südostseite des Schuppens
    return lots, materials


def lay(w, lots, materials, floors, green):
    """Verlegt Beläge, floors: (Vieleck, Name aus MATERIALS), und macht aus der Fläche green Wiese. Ergänzt lawn, firm, paving und base in w."""
    f, fill = w["fields"], lambda *rings: w["grid"].fill([to_map(ring) for ring in rings])
    materials, fixed = materials.copy(), np.minimum.reduce([f["road"], f["walk"], f["water"], f["rail"]]) < 0.3
    green = green & ~fixed & ~w["built"]
    firm = fill(*(ring for ring, _ in floors)) & ~green
    w["lawn"], w["firm"] = w["lawn"] | green, w["firm"] | firm
    w["paving"] = np.maximum(w["paving"], -field_from_mask(green, 0.8))
    w["base"][green] = PALETTE["lawn"]
    hard = field_from_mask(firm, 0.8)
    w["paving"], lots = np.minimum(w["paving"], hard), np.minimum(lots, hard)
    for ring, name in floors:
        materials[fill(ring)] = list(MATERIALS).index(name)
    # Ein Stück über den Rand hinaus gilt derselbe Belag, denn der Shader liest die Nummer leicht verwackelt
    far, near = ndimage.distance_transform_edt(~firm, return_indices=True)
    return lots, np.where(far < 6, materials[tuple(near)], materials)


def parked(w):
    """Autos auf dem Parkplatz als Zeilen für props.bin (Ost, Nord, Höhe, Art, Drehung, Länge, Höhe, Anstieg, Ton)."""
    rows = []
    for (x, z), way, tone in PARKED if here(w) else []:
        (e, n), d = to_map((x, z)), (EU * way if way else -EV)
        rows.append([e, n, float(height_on(w["surface"], w["bbox"], e, n)), KIND["car"], turn_front(d * (1, -1)), 1.0, 1.0, 0.0, tone])
    return np.array(rows, float).reshape(-1, 9)


def post(k, x, z, high, thick=0.09, color=STEEL, low=0.0):
    k.block(x, z, (thick, high + 0.3, thick), color, 0, low - 0.3, ROD)
    k.solids.append([float(x), float(z), 0.14])


def plate(k, kind, text, spot, turn, high, w, h, both=False, back=STEEL):
    """Schild an einem Mast, auf Wunsch von beiden Seiten zu lesen."""
    y = k.soil(*spot) + high
    for side in (0, np.pi) if both else (0,):
        x, z = spot[0] + np.sin(turn + side) * 0.075, spot[1] + np.cos(turn + side) * 0.075
        k.signs.append([kind, text, float(x), y, float(z), float(turn + side), w, h])
    if back:
        k.put(BOX, float(spot[0] + np.sin(turn) * 0.05), y, float(spot[1] + np.cos(turn) * 0.05), (w * 0.94, h * 0.94, 0.03), back, turn)


def shed_plinth(wall, high=0.72):
    """Sockel aus zwei Lagen Sandstein."""
    for r, (low, top) in enumerate(((-0.2, high / 2), (high / 2, high))):
        edges = np.clip(np.arange(-0.5 * r, wall.width + 1.1, 1.05), 0, wall.width)
        for a, b in zip(edges, edges[1:]):
            if b - a > 0.1:
                wall.box(a + 0.01, b - 0.01, low, top - 0.015, 0, 0.07, (214, 196, 164), 0.07)


def arch(wall, u, z, radius, color, wide=0.2, out=0.07, parts=8):
    """Halbkreisbogen aus geraden Stücken."""
    t = np.linspace(0, np.pi, parts + 1)
    for a, b in zip(t, t[1:]):
        wall.beam(u - radius * np.cos(a), z + radius * np.sin(a), u - radius * np.cos(b), z + radius * np.sin(b), wide, color, 0, out)


def fan(wall, u, z, radius):
    """Halbrundes Oberlicht mit weißen Sprossen."""
    for i in range(6):
        low, high = radius * i / 6, radius * (i + 1) / 6
        half = np.sqrt(radius ** 2 - ((low + high) / 2) ** 2)
        wall.box(u - half, u + half, z + low, z + high, 0, 0.03, (96, 128, 150))
    wall.box(u - radius, u + radius, z - 0.05, z + 0.05, 0, 0.06, (252, 250, 244))
    for t in (np.pi / 4, np.pi / 2, 3 * np.pi / 4):
        wall.beam(u, z, u + radius * np.cos(t), z + radius * np.sin(t), 0.06, (252, 250, 244), 0, 0.05)


def station_house(k):
    """Bahnhof: mintgrüner Putz mit olivgrünen Bändern und Fenstereinfassungen, Vordach am Bahnsteig, flacher Anbau mit Gründach."""
    for heading, windows in ((222, (3.25, 7.25)), (132.5, (2.05, 5.55, 9.05)), (42.6, (3.25, 7.25)), (312.7, (2.05, 5.55, 9.05))):
        wall = k.wall(STATION, heading)
        for z0, z1, out in ((5.2, 5.38, 0.07), (8.0, 8.12, 0.05), (8.5, 9.1, 0.04)):
            wall.box(-out, wall.width + out, z0, z1, 0, out, OLIVE)
        wall.box(-0.05, wall.width + 0.05, -0.2, 0.5, 0, 0.05, (190, 192, 176))
        for u in windows:
            wall.surround(u, 5.55, 1.02, 1.75, OLIVE, 0.17)
            wall.box(u - 0.72, u + 0.72, 5.36, 5.46, 0, 0.12, OLIVE)
    side, track, yard = k.wall(STATION, 222), k.wall(STATION, 132.5), k.wall(STATION, 42.6)
    for wall in (side, yard):
        for u in (3.25, 7.25):
            wall.surround(u, 1.45, 1.05, 1.9, OLIVE, 0.17)
    for u, z, w, h in ((2.05, 0.15, 1.25, 2.6), (5.55, 1.45, 1.05, 1.9), (9.05, 0.15, 1.25, 2.6)):
        track.surround(u, z, w, h, OLIVE, 0.17)
    for wall, u in ((side, side.width - 0.12), (track, track.width - 0.12)):  # Fallrohre
        wall.rod(u, 0.13, 0.1, 8.9, 0.12, (166, 174, 172))
    # Vordach: Blech auf Sparren und geschwungenen Holzkonsolen
    at = lambda o: 4.95 - o * 0.4
    track.slab(0.15, track.width - 0.15, (0.0, at(0)), (3.05, at(3.05)), 0.07, SHEET)
    for u in np.linspace(0.35, track.width - 0.35, 6):
        track.slab(u - 0.06, u + 0.06, (0.0, at(0) - 0.13), (2.95, at(2.95) - 0.13), 0.16, TIMBER)
        for (o0, z0), (o1, z1) in (((0.06, 2.7), (0.55, 3.35)), ((0.55, 3.35), (1.35, 3.85)), ((1.35, 3.85), (2.35, 3.86))):
            track.slab(u - 0.06, u + 0.06, (o0, z0), (o1, z1), 0.13, TIMBER)
        track.box(u - 0.07, u + 0.07, 2.5, 4.6, 0, 0.1, TIMBER)
    for o in (1.25, 2.3):
        track.box(0.15, track.width - 0.15, at(o) - 0.33, at(o) - 0.2, o - 0.06, o + 0.06, TIMBER)
    track.box(0.15, track.width - 0.15, at(3.05) - 0.16, at(3.05) + 0.03, 2.98, 3.06, TIMBER)
    for u in (0.17, track.width - 0.17):  # Bretter im Giebel des Vordachs
        for o in np.arange(0.2, 2.9, 0.24):
            track.box(u - 0.02, u + 0.02, at(o) - 0.52, at(o) - 0.06, o - 0.11, o + 0.11, TIMBER, 0.05)
    k.bush(*track.at(-0.3, 1.1), 1.3, HEDGE, 0, None, 1.3)
    k.put(BOX, 255.7, side.floor + 12.0, 77.3, (0.62, 1.7, 0.62), (170, 96, 78), track.turn)
    k.put(BOX, 255.7, side.floor + 12.9, 77.3, (0.74, 0.12, 0.74), (214, 196, 172), track.turn)
    # Anbau: weiße Wände, Attika, Gründach
    ends = ((319.3, 28.4), (309, 8.13), (219, 8.32), (128.8, 8.16), (139.4, 9.63), (139.4, 6.89), (49.2, 4.21), (229.3, 4.22), (43, 2.07), (132.7, 2.82))
    for heading, width in ends:
        wall = k.wall(STATION, heading, width)
        wall.box(0, wall.width, -0.3, 3.66, 0, 0.03, CREAM)
        wall.box(-0.2, wall.width + 0.2, 3.42, 3.92, -0.22, 0.44, (244, 242, 234))
    long, bend = k.wall(STATION, 319.3, 28.4), k.wall(STATION, 309, 8.13)
    long.box(3.0, 28.4, 3.6, 3.78, -6.3, -0.1, (150, 126, 96))
    long.box(10.7, 17.4, 3.6, 3.79, -10.5, -6.2, (132, 138, 92))
    bend.box(0.1, 8.0, 3.6, 3.77, -8.0, -0.1, (144, 130, 94))
    for u, o, size in ((6.5, -3.0, 1.5), (12.4, -2.2, 0.9), (20.0, -4.1, 1.1), (24.6, -2.4, 0.8)):
        x, z = long.at(u, o)
        k.put(BOX, x, long.floor + 3.85, z, (size, 0.34, 0.9), (226, 226, 222), long.turn)


def shed(k):
    """Güterschuppen: gelber Putz, helle Lisenen und Bögen, Sandsteinsockel, Rampen mit Schleppdächern zur Straße."""
    track, street, west, east = (k.wall(SHED, heading) for heading in (132.9, 312.9, 223.2, 42.8))
    for wall in (track, street, west, east):
        shed_plinth(wall)
        wall.quoins(OCHRE)
    posts = np.linspace(0.3, track.width - 0.3, 8)
    for u in posts:
        track.box(u - 0.26, u + 0.26, 0.7, 5.5, 0, 0.1, OCHRE)
        track.box(u - 0.34, u + 0.34, 5.35, 5.55, 0, 0.14, OCHRE)
    track.box(0, track.width, 5.5, 5.72, 0, 0.12, OCHRE)
    for i, (a, b) in enumerate(zip(posts, posts[1:])):
        u = (a + b) / 2
        if i % 2:
            arch(track, u, 3.3, 1.42, OCHRE, 0.24)
            for s in (-1, 1):
                track.box(u + s * 1.42 - 0.12, u + s * 1.42 + 0.12, 0.7, 3.3, 0, 0.07, OCHRE)
            track.box(u - 1.3, u + 1.3, 3.26, 3.36, 0, 0.06, OAK)
        else:
            fan(track, u, 3.05, 0.85)
            arch(track, u, 3.02, 0.98, OCHRE, 0.22)
            for s in (-1, 1):
                track.box(u + s * 0.98 - 0.11, u + s * 0.98 + 0.11, 1.45, 3.02, 0, 0.07, OCHRE)
            track.box(u - 1.16, u + 1.16, 1.32, 1.46, 0, 0.12, (214, 196, 164))
    for u0, u1, gates in ((3.4, 7.6, (5.5,)), (19.2, 25.2, (20.75, 23.65))):
        street.box(u0 - 0.3, u1 + 0.3, -0.3, 0.86, 0.07, 1.5, (202, 186, 158), 0.04)
        street.box(u0 - 0.38, u1 + 0.38, 0.86, 1.0, 0.07, 1.6, CONCRETE)
        for i in range(4):  # Stufen am Ende der Rampe
            street.box(u1 + 0.38 + i * 0.3, u1 + 0.68 + i * 0.3, -0.3, 0.8 - i * 0.2, 0.2, 1.4, CONCRETE, 0.03)
        k.solid(street.at(u0 - 0.2, 1.3), street.at(u1 + 1.3, 1.3), 0.3)
        k.solid(street.at(u0 - 0.2, 0.5), street.at(u0 - 0.2, 1.3), 0.3)
        out, at = 2.75, lambda o: 6.25 - o * 0.42
        street.slab(u0 - 0.35, u1 + 0.35, (0.0, at(0)), (out, at(out)), 0.12, TILE)
        street.slab(u0 - 0.3, u1 + 0.3, (0.0, at(0) - 0.1), (out - 0.06, at(out - 0.06) - 0.1), 0.06, TIMBER)
        street.box(u0 - 0.36, u1 + 0.36, at(out) - 0.2, at(out) + 0.02, out - 0.05, out + 0.02, OAK)
        for u in np.linspace(u0, u1, 3 if len(gates) == 1 else 4):
            street.slab(u - 0.07, u + 0.07, (0.05, 3.85), (2.2, at(2.2) - 0.2), 0.14, OAK)
            street.slab(u - 0.07, u + 0.07, (0.0, at(0) - 0.2), (out - 0.1, at(out - 0.1) - 0.2), 0.14, OAK)
            street.box(u - 0.07, u + 0.07, 3.7, 5.95, 0, 0.14, OAK)
        for u in gates:
            street.surround(u, 1.0, 2.3, 2.6, OCHRE, 0.2)
    for u in (1.5, 10.1, 12.9, 15.7, 28.4):
        street.surround(u, 1.85, 1.0, 1.5, OCHRE, 0.16)
        street.box(u - 0.72, u + 0.72, 1.68, 1.78, 0, 0.12, (214, 196, 164))
    for wall, us in ((west, (2.2, 5.76)), (east, (6.1,))):
        for u in us:
            wall.surround(u, 1.75, 1.0, 1.5, OCHRE, 0.16)
            wall.box(u - 0.72, u + 0.72, 1.58, 1.68, 0, 0.12, (214, 196, 164))
        fan(wall, 3.98, 5.6, 0.55)
        arch(wall, 3.98, 5.6, 0.62, OCHRE, 0.16)
        wall.box(3.98 - 0.72, 3.98 + 0.72, 5.48, 5.58, 0, 0.1, (214, 196, 164))
    for u in (1.7, 3.6):
        east.surround(u, 0.1, 1.0, 2.15, OCHRE, 0.14)
    east.sign("wc", "WC", 2.65, 2.55, 0.62, 0.62, 0.09)
    k.solid(east.at(0.3, 0.15), east.at(7.6, 0.15), 0.1)


def platform(k):
    """Bahnsteig: helle Kante, Platten, weißer Strich, dazu die begehbare Höhe. Das Gelände fällt hier nur schräg ab."""
    marks = np.linspace(along(START), along(END), round((along(END) - along(START)) / 2.2) + 1)
    top = [k.soil(*beside(s, 3.7)[0]) + 0.02 for s in marks]
    def piece(i, near, far, low, high, color, jitter=0.0):
        (p, _), (q, _) = beside(marks[i], (near + far) / 2), beside(marks[i + 1], (near + far) / 2)
        long = np.hypot(*(q - p))
        k.put(BOX, (p[0] + q[0]) / 2, (top[i] + top[i + 1]) / 2 + (low + high) / 2, (p[1] + q[1]) / 2, (np.hypot(long, top[i + 1] - top[i]) + 0.01, high - low, far - near), color,
              float(np.arctan2(p[1] - q[1], q[0] - p[0])), float(np.arctan2(top[i + 1] - top[i], long)), jitter)
    for i in range(len(marks) - 1):
        piece(i, EDGE, EDGE + 0.32, -0.62, 0.0, (226, 220, 206), 0.03)
        piece(i, EDGE + 0.32, SLABS, -0.5, -0.008, (178, 172, 164), 0.02)
        piece(i, SLABS - 0.16, SLABS - 0.02, -0.1, 0.0, (250, 248, 240))
        corners = [np.array([*to_map(beside(marks[j], off)[0]), top[j]]) for j, off in ((i, EDGE - 0.15), (i + 1, EDGE - 0.15), (i + 1, 3.9), (i, 3.9))]
        k.decks += [np.array(corners[:3]), np.array([corners[0], corners[2], corners[3]])]


def lantern(k, x, z, reach, high=5.6, heads=1, color=(168, 176, 180)):
    """Mast mit flachen Leuchten in Richtung reach (Ost, Süd)."""
    d = np.array(reach, float) / np.hypot(*reach)
    turn, y = float(np.arctan2(-d[1], d[0])), k.soil(x, z)
    post(k, x, z, high, 0.13, color)
    for side in (1, -1)[:heads]:
        k.put(BOX, x + d[0] * 0.5 * side, y + high + 0.03, z + d[1] * 0.5 * side, (0.9, 0.1, 0.26), color, turn, 0.12 * side)
        k.put(BOX, x + d[0] * 0.62 * side, y + high - 0.02, z + d[1] * 0.62 * side, (0.56, 0.05, 0.2), (255, 246, 214), turn, 0.12 * side)


def furniture(k):
    """Auf dem Bahnsteig: Wartehaus aus Beton, Namensschilder, Anzeige, Lampen, Fahrradstand, Geländer."""
    s, h = Spot(k, (257.0, 91.1), 0.834), 2.3  # u nach Nordosten, v zum Gleis
    for a, b in (((-1.25, -1.2), (1.3, -1.2)), ((1.3, -1.2), (1.3, 0.75)), ((-1.45, -1.0), (-1.45, 0.45))):
        s.beam((a[0], h / 2 - 0.1, a[1]), (b[0], h / 2 - 0.1, b[1]), 0.16, SHELTER, h + 0.2)
        s.solid(a, b, 0.2)
    for cu, cv, r, t0, t1 in ((-0.75, 0.45, 0.7, np.pi, np.pi / 2), (-1.25, -1.0, 0.2, np.pi, 1.5 * np.pi)):  # runde Ecken
        t = np.linspace(t0, t1, 6)
        for a, b in zip(t, t[1:]):
            s.beam((cu + r * np.cos(a), h / 2 - 0.1, cv + r * np.sin(a)), (cu + r * np.cos(b), h / 2 - 0.1, cv + r * np.sin(b)), 0.16, SHELTER, h + 0.2)
    s.solid((-1.3, 0.7), (-0.75, 1.1), 0.18)
    s.box(-1.3, 1.2, 0.0, h, -1.1, -1.06, ANTHRACITE)
    s.box(-1.5, 1.35, -0.2, 0.05, -1.25, 1.4, CONCRETE)
    s.box(-1.75, 1.75, h, h + 0.17, -1.45, 1.5, (196, 200, 198))
    for v in (-0.86, -0.7):
        s.box(-0.9, 1.1, 0.44, 0.5, v - 0.07, v + 0.07, OAK)
    for u in (-0.7, 0.9):
        s.box(u - 0.04, u + 0.04, 0, 0.44, -0.92, -0.64, STEEL)
    near = lambda spot, off: tuple(float(c) for c in beside(along(spot), off)[0])
    facing = lambda spot: beside(along(spot), 0)[1]
    across = lambda spot: np.array([-facing(spot)[1], facing(spot)[0]])  # zum Gleis hin
    for spot, off in (((253.6, 96.6), 5.5), ((274.6, 80.6), 4.9), ((226.0, 126.0), 4.5)):  # Ipsheim, quer zum Gleis
        p, way = near(spot, off), facing(spot)
        post(k, *p, 2.95, 0.1)
        plate(k, "station", "Ipsheim", p, float(np.arctan2(way[0], way[1])), 2.75, 1.7, 0.42, True, BLUE)
    for spot, off, warn in (((254.9, 94.4), 5.35, True), ((275.0, 80.2), 5.6, True), ((240.0, 117.6), 4.5, False), ((222.0, 136.0), 4.5, False), ((204.0, 153.4), 4.4, False)):
        p, way = near(spot, off), facing(spot)
        lantern(k, *p, across(spot))
        if warn:
            plate(k, "warn", "", p, float(np.arctan2(-way[0], -way[1])), 3.35, 0.62, 0.56, False, None)
    p, way = near((269.4, 86.4), 4.3), facing((269.4, 86.4))  # Anzeige
    post(k, *p, 3.1, 0.12)
    x, z = p
    turn = float(np.arctan2(-way[0], -way[1]))
    k.put(BOX, x, k.soil(x, z) + 2.75, z, (1.5, 0.34, 0.16), BLUE, turn)
    plate(k, "board", "Gleis 1   Neustadt (Aisch)", (x - way[0] * 0.03, z - way[1] * 0.03), turn, 2.75, 1.42, 0.27, False, None)
    plate(k, "board", "Gleis 1   Steinach (b Rothenb.)", (x + way[0] * 0.03, z + way[1] * 0.03), turn + np.pi, 2.75, 1.42, 0.27, False, None)
    for u in (-1.6, 1.9):  # zwei Bänke vor dem Bahnhof
        q = np.array([262.6, 84.4]) + np.array(way) * u
        bench(k, tuple(q), 0.834, STEEL)
    # Ende des Bahnsteigs: Geländer, Schild "kein Durchgang", grüner Eimer
    a, b = near(END, 2.3), near(END, 5.4)
    for t in np.linspace(0, 1, 3):
        post(k, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 1.05, 0.06)
    for y in (0.55, 1.02):
        k.bar(a, b, y, y + 0.06, 0.06, STEEL)
    k.solid(a, b, 0.12)
    p = near((276.4, 78.9), 2.75)
    post(k, *p, 2.3, 0.07)
    plate(k, "ban", "", p, float(np.arctan2(-way[0], -way[1])), 2.1, 0.52, 0.52, False, None)
    p = near((276.2, 79.1), 4.6)
    post(k, *p, 1.1, 0.06)
    k.block(*p, (0.36, 0.52, 0.3), (122, 196, 76), 0.834, 0.6)
    # Fahrradstand: weißes Flachdach auf Pfosten, Bügel und ein paar Räder
    s = Spot(k, (275.5, 68.5), 0.834)
    s.box(-2.4, 2.4, 2.3, 2.5, -2.2, 2.2, (240, 240, 234))
    for u in (-2.15, 0, 2.15):
        for v in (-1.95, 1.95):
            s.box(u - 0.06, u + 0.06, -0.2, 2.3, v - 0.06, v + 0.06, (236, 238, 234))
            k.solids.append([*(float(c) for c in s.at(u, v)), 0.15])
    for i in range(5):  # Warnanstrich am Pfosten vorn
        s.box(-2.22, -2.08, 0.1 + i * 0.36, 0.28 + i * 0.36, 1.88, 2.02, RED)
    for i in range(7):
        u = -1.95 + i * 0.65
        x, z = s.at(u, -0.9)
        k.put(RING, x, s.base + 0.34, z, (0.8, 0.9, 0.9), STEEL, s.turn + np.pi / 2)
    for i, color in ((0, (196, 74, 60)), (2, (66, 104, 150)), (3, (84, 90, 96)), (6, (92, 150, 110))):
        bike(s, -1.95 + i * 0.65 + 0.16, 0.1, color)
    s.solid((-2.0, -0.6), (2.0, -0.6), 0.5)


def bike(s, u, v, color):
    """Fahrrad quer zu u: zwei Räder, Rahmen, Sattel und Lenker."""
    for dv in (-0.54, 0.54):
        x, z = s.at(u, v + dv)
        s.kit.put(RING, x, s.base + 0.34, z, (0.72, 0.72, 0.6), (64, 62, 68), s.turn + np.pi / 2)
    for p, q in (((0.34, -0.54), (0.86, -0.38)), ((0.82, -0.36), (0.34, 0.04)), ((0.34, 0.04), (0.84, 0.16)), ((0.8, -0.36), (0.8, 0.14)), ((0.34, 0.04), (0.34, 0.54)), ((0.34, 0.54), (0.8, 0.14))):
        s.beam((u, p[0], v + p[1]), (u, q[0], v + q[1]), 0.045, color)
    s.box(u - 0.07, u + 0.07, 0.84, 0.9, v + 0.06, v + 0.32, DARK)
    s.box(u - 0.28, u + 0.28, 0.9, 0.94, v - 0.44, v - 0.39, DARK)


def garden(k):
    """Wiese hinter dem Bahnsteig: Gitterzaun und Spielturm mit grünen Dächern. Davor das Rondell mit der alten Pumpe."""
    line = [tuple(beside(along(p), 6.9)[0]) for p in ((236.0, 121.4), (243.0, 114.2), (249.0, 108.0), (254.0, 102.8))] + [(254.9, 90.2), (256.0, 86.6)]
    for p, q in zip(line, line[1:]):
        p, q = np.array(p, float), np.array(q, float)
        long = np.linalg.norm(q - p)
        for t in np.arange(0, long, 2.5) / long:
            k.block(*(p + (q - p) * t), (0.07, 1.4, 0.07), ANTHRACITE)
        for y in (0.08, 0.44, 0.8, 1.16):
            k.bar(p, q, y, y + 0.03, 0.03, ANTHRACITE)
        for t in np.arange(0.12, long, 0.24) / long:
            k.block(*(p + (q - p) * t), (0.022, 1.16, 0.022), ANTHRACITE, 0, 0.05)
        k.solid(p, q, 0.14)
    s, brown, roof = Spot(k, (251.4, 91.9), 0.834), (98, 74, 62), (122, 196, 120)
    for side in (-1.5, 1.5):
        for a in s.corners(side, 0, 0.55):
            s.box(a[0] - 0.07, a[0] + 0.07, -0.2, 2.9, a[1] - 0.07, a[1] + 0.07, brown, shape=ROD)
        s.box(side - 0.6, side + 0.6, 1.32, 1.42, -0.6, 0.6, brown)
        s.box(side - 0.95, side + 0.95, 2.85, 3.5, -0.95, 0.95, roof, shape=ROOF)
        for v in (-0.55, 0.55):
            for y in (1.75, 2.1):
                s.beam((side - 0.55, y, v), (side + 0.55, y, v), 0.07, brown, round_=True)
    for v in (-0.5, 0.5):
        for y in (1.36, 1.75, 2.1):
            s.beam((-0.95, y, v), (0.95, y, v), 0.07, brown, round_=True)
    for u in np.linspace(-0.85, 0.85, 7):
        s.box(u - 0.1, u + 0.1, 1.32, 1.4, -0.5, 0.5, brown, 0.06)
    s.slide(-2.05, 0, 1.42, -2.3, 0.5, (54, 56, 62))
    s.beam((2.1, 1.42, 0), (2.9, 0.0, 0), 0.9, (92, 182, 84), 0.06)  # Kletterwand
    for a, b in (((-2.05, -0.55), (2.05, -0.55)), ((-2.05, 0.55), (2.05, 0.55)), ((2.05, -0.5), (2.8, 0.0)), ((-2.2, 0), (-4.9, 0))):
        s.solid(a, b, 0.25)
    # Rondell: raue Steine ringsum, Wasserzapfstelle aus Gusseisen
    for p, q in zip(BED, BED[1:] + BED[:1]):
        p, q = np.array(p), np.array(q)
        count = max(2, round(np.linalg.norm(q - p) / 0.46))
        for i in range(count):
            x, z = p + (q - p) * (i + 0.5) / count
            r = k.random.uniform
            k.block(float(x), float(z), (r(0.4, 0.56), r(0.26, 0.4), r(0.32, 0.46)), STONE, r(0, 3), -0.1, jitter=0.1)
        k.solid(p, q, 0.24)
    x, z, iron = 263.9, 64.5, (122, 112, 100)
    k.block(x, z, (0.5, 0.14, 0.5), (110, 92, 78), 0, 0, ROD)
    for low, high, wide in ((0.1, 0.82, 0.2), (0.82, 0.98, 0.3), (0.98, 1.34, 0.17), (1.34, 1.72, 0.22), (1.72, 1.76, 0.27)):
        k.block(x, z, (wide, high - low, wide), iron, 0, low, ROD)
    k.put(ROD, x - 0.27, k.soil(x, z) + 1.5, z - 0.1, (0.09, 0.5, 0.09), iron, 2.8, np.pi / 2)
    k.block(x - 0.5, z - 0.18, (0.11, 0.2, 0.11), iron, 0, 1.34, ROD)
    for bx, bz, size, bloom in ((262.0, 66.2, 0.9, GERANIUM), (264.2, 66.8, 0.7, None), (261.5, 64.8, 0.55, (240, 200, 90))):
        k.bush(bx, bz, size, HEDGE, 0, bloom)


def car_park(k):
    """Parkplatz: Leuchten und Sträucher auf den Streifen, Einfassung, Ladesäule, Sitzplatz, Schilder."""
    for u, v in ((0.0, 14.3), (-17.5, 14.6), (-35.0, 14.1), (-52.5, 14.4), (-70.0, 13.9)):
        x, z = lot(u, v)
        lantern(k, x, z, EU, 5.2, 2, ANTHRACITE)
    for u, vs in SHRUBS:
        for v in vs:
            x, z = lot(u + 0.1, float(v))
            k.bush(x, z, k.random.uniform(0.6, 0.95), HEDGE, 0, None, 0.8)
            k.solids.append([x, z, 0.3])
    curb = lambda *points: [k.bar(p, q, -0.2, 0.13, 0.16, (226, 220, 206)) for p, q in zip(points, points[1:])]
    curb(lot(17.6, 4.9), lot(17.6, 21.2))
    curb(lot(12.9, 1.6), lot(12.9, 6.3))
    curb((333.6, -34.0), (334.0, -31.6), (335.5, -29.4), (339.3, -25.8))
    curb((338.4, -35.0), (342.6, -38.2), (349.0, -44.2), (350.5, -47.4), (360.4, -55.8))
    curb(lot(-37, 0), lot(-52.5, 0), lot(-64, 0.1), lot(-96, 0.4))
    curb((373.0, -35.4), lot(-103, 24.2))
    # Ladesäule am Rand der Buchten zur Straße, daneben das Schild
    c = Spot(k, lot(-53.9, -0.9), float(np.arctan2(EV[0], EV[1])))
    c.box(-1.4, 0.9, -0.2, 0.05, -0.55, 0.55, (222, 218, 208))
    c.box(-0.24, 0.24, 0.05, 1.62, -0.16, 0.16, (150, 156, 158))
    c.box(-0.21, 0.21, 1.1, 1.5, 0.155, 0.17, (64, 70, 76))
    c.box(0.06, 0.13, 0.35, 1.05, 0.155, 0.17, (206, 74, 54))
    c.box(-0.12, 0.02, 0.5, 0.72, 0.155, 0.2, DARK)
    c.solid((-0.15, 0), (0.15, 0), 0.25)
    p = c.at(-0.95, 0.1)
    post(k, *p, 2.3, 0.06)
    plate(k, "charge", "", p, c.turn, 2.0, 0.6, 0.6)
    # Sitzgruppe im Grünen am unteren Ende
    t = Spot(k, (316.0, 20.0), 0.834)
    t.box(-0.9, 0.9, 0.68, 0.76, -0.4, 0.4, LARCH)
    for v in (-0.75, 0.75):
        t.box(-0.9, 0.9, 0.4, 0.46, v - 0.15, v + 0.15, LARCH)
    for u in (-0.65, 0.65):
        t.beam((u, -0.1, -0.7), (u, 0.7, 0.2), 0.09, OAK)
        t.beam((u, -0.1, 0.7), (u, 0.7, -0.2), 0.09, OAK)
        t.box(u - 0.04, u + 0.04, 0.34, 0.4, -0.85, 0.85, OAK)
    t.solid((-0.7, 0), (0.7, 0), 0.75)
    k.bush(317.8, 23.6, 1.2, HEDGE)
    # Schilder: Parkplatz an der Einfahrt, Bushaltestelle am kleinen Park, Wegweiser zur Festhalle
    p = (334.6, -33.0)
    post(k, *p, 2.5, 0.06)
    plate(k, "parking", "P", p, float(np.arctan2(-0.66, -0.75)), 2.15, 0.62, 0.62, True)
    p = (243.8, 57.2)
    post(k, *p, 2.7, 0.07, (120, 170, 90))
    plate(k, "stop", "H", p, np.pi / 2, 2.45, 0.6, 0.6, True, None)
    plate(k, "board", "Ipsheim Bahnhof", p, np.pi / 2, 1.95, 0.7, 0.2, True, BLUE)
    p = (317.6, -51.6)
    post(k, *p, 2.5, 0.08, OAK)
    plate(k, "way", "‹  Festhalle", p, 0.72, 2.25, 1.15, 0.27, False, OAK)
    plate(k, "way", "Bahnhof  ›", p, 0.72, 1.92, 1.15, 0.27, False, OAK)
    bench(k, (229.9, 67.6), 2.46)


def crossing(k, way, spots):
    """Halbschranken, Andreaskreuz und Lichtzeichen auf beiden Seiten des Gleises, die Schranken stehen offen."""
    for s, at in zip((-1, 1), spots):
        p = Spot(k, at, float(np.arctan2(way[0] * s, way[1] * s)))  # Blick zum ankommenden Verkehr
        p.box(-0.26, 0.26, -0.2, 1.05, -0.22, 0.22, (236, 236, 230))
        for i in range(9):  # Schrankenbaum, fast senkrecht
            a, b = (1.0 + i * 0.5, 1.5 + i * 0.5)
            p.beam((-0.02 * a, a, 0), (-0.02 * b, b, 0), 0.09, RED if i % 2 else (250, 248, 242), 0.13)
        p.box(0.48, 0.58, -0.2, 3.1, -0.05, 0.05, STEEL)
        for lean in (-1, 1):  # Andreaskreuz
            p.beam((0.53 - 0.46, 2.72 - 0.34 * lean, 0.08), (0.53 + 0.46, 2.72 + 0.34 * lean, 0.08), 0.03, (250, 248, 242), 0.15)
            for end in (-1, 1):
                p.beam((0.53 + end * 0.3, 2.72 + end * 0.222 * lean, 0.1), (0.53 + end * 0.46, 2.72 + end * 0.34 * lean, 0.1), 0.03, RED, 0.15)
        p.box(0.33, 0.73, 1.55, 2.25, 0.02, 0.14, (44, 44, 50))
        p.box(0.45, 0.61, 1.98, 2.14, 0.14, 0.17, (120, 52, 46), shape=BOX)
        p.box(0.45, 0.61, 1.68, 1.84, 0.14, 0.17, (140, 116, 56), shape=BOX)
        p.solid((-0.1, 0), (0.5, 0), 0.25)


def bridge(k):
    """Holzsteg mit Geländer über den Bach. Ohne ihn liefe der Fußweg zur Festhalle durchs Wasser."""
    p, q = np.array(STEG[0]), np.array(STEG[1])
    long, turn = np.linalg.norm(q - p), float(np.arctan2(p[1] - q[1], q[0] - p[0]))
    s = Spot(k, tuple((p + q) / 2), turn, 0.0)
    a, b, half = k.soil(*p) + 0.05, k.soil(*q) + 0.05, 1.15
    top = lambda u: a + (b - a) * (u / long + 0.5) + 0.16 * (1 - (2 * u / long) ** 2)
    edges = np.linspace(-long / 2, long / 2, 39)
    for u0, u1 in zip(edges, edges[1:]):
        m = (u0 + u1) / 2
        s.box(u0 + 0.012, u1 - 0.012, top(m) - 0.06, top(m), -half, half, LARCH, 0.07)
    beams = np.linspace(-long / 2, long / 2, 7)
    for v in (-half + 0.1, half - 0.1):
        for u0, u1 in zip(beams, beams[1:]):
            s.beam((u0, top(u0) - 0.19, v), (u1, top(u1) - 0.19, v), 0.16, OAK, 0.24)
            for y, thick in ((1.02, 0.09), (0.56, 0.06)):
                s.beam((u0, top(u0) + y, v), (u1, top(u1) + y, v), thick, OAK)
        for u in beams:
            s.box(u - 0.05, u + 0.05, top(u) - 0.3, top(u) + 1.06, v - 0.05, v + 0.05, OAK)
        s.solid((-long / 2, v + np.sign(v) * 0.12), (long / 2, v + np.sign(v) * 0.12), 0.1)
    for u in (-long / 2 + 0.1, long / 2 - 0.1):  # Auflager am Ufer
        s.box(u - 0.35, u + 0.35, top(u) - 1.1, top(u) - 0.3, -half - 0.15, half + 0.15, CONCRETE)
    for u0, u1 in zip(beams, beams[1:]):
        ring = [np.array([*to_map(s.at(u, v)), top(u)]) for u, v in ((u0, -1.5), (u1, -1.5), (u1, 1.5), (u0, 1.5))]
        k.decks += [np.array(ring[:3]), np.array([ring[0], ring[2], ring[3]])]
    for x, z, size in ((319.0, -62.2, 1.1), (327.6, -60.0, 1.3), (326.2, -54.4, 0.9), (318.9, -56.6, 0.8), (330.4, -58.6, 1.0)):  # Ufergrün
        k.bush(x, z, size, (128, 164, 84), -0.1, None, 1.0)


def area(k):
    station_house(k)
    if SHED in k.houses:
        shed(k)
    platform(k)
    furniture(k)
    garden(k)
    car_park(k)
    for _, way, _, spots in CROSSINGS:
        crossing(k, way, spots)
    # Schalthaus am Bahnübergang
    s = Spot(k, (390.6, -53.8), 0.83)
    s.box(-1.5, 1.5, -0.3, 2.2, -1.0, 1.0, (238, 238, 230))
    s.box(-1.65, 1.65, 2.2, 2.34, -1.15, 1.15, (196, 200, 198))
    s.box(-0.5, 0.5, 0.05, 2.0, 1.0, 1.03, (132, 142, 146))
    for v in (-0.8, 0, 0.8):
        s.solid((-1.3, v), (1.3, v), 0.3)
    bridge(k)
