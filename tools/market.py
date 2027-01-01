"""Der Marktplatz und alles im Umkreis von 100 Metern: Beläge, Busbucht, Brunnen, Granitstelen, Beete, Laternen, Schilder, Autos.

Lage und Maße sind am amtlichen Luftbild (DOP20) abgelesen, das Aussehen an Ansichten (keine Bilder im Repo). Die Häuser dazu stehen in
market_looks.py (Farben, Fenster) und market_houses.py (Fachwerk, Gewände, Schilder). Geschätzt sind Höfe und Rückseiten. Firmennamen
fehlen absichtlich, die Autos sind erfunden, stehen aber dort, wo im Luftbild welche stehen.

Alle Zahlen sind Meter östlich und südlich von ANCHOR, unabhängig von config.json.
"""
import numpy as np
from scipy import ndimage

from ground import field_from_mask, height_on
from landmarks import BOX, GERANIUM, HEDGE, LEAF, OAK, ROD, ROSE, STEEL, inside
from market_houses import ASH, IRON, PALE, dress
from playground import DARK, Spot, strip
from props import KIND, turn_front
from sport import JOINT, SLAB, WHITE, YELLOW, band, to_map
from station import ANTHRACITE, BLUE, bike, dashes, lay, plate, post
from surface import ARCHED

PLACE = "1671636"  # Marktplatz 14, das Haus neben dem Brunnen
GRANITE, BRONZE, BARK, WATER = (222, 212, 196), (104, 82, 66), (122, 96, 78), (112, 168, 178)

# Busbucht neben der Hauptstraße und die Stellen, an denen die Kreuzung breiter ist als in den amtlichen Daten
BAY = [(-32.6, -1.6), (-30, -1.1), (-20, 0.3), (-10, 2.4), (0, 4.4), (6, 6.5), (12.1, 9.3), (13, 11), (6, 9.9), (0, 8.9), (-10, 6.8), (-20, 5.0), (-32.6, 2.5)]
JUNCTION = [[(37.4, 8.0), (41, 10.5), (44.6, 13.6), (47.2, 18), (49.2, 26), (51.6, 35), (49.5, 36), (45.5, 25), (41, 15), (37.2, 10.6)],
            [(25, 16.4), (29.5, 18.2), (33.6, 21), (37.4, 25.6), (41.2, 33), (43.6, 39), (46, 39), (41.6, 27), (38, 19), (34, 13.6), (29, 15)]]
ISLAND = [(38.6, 17), (39.5, 16.6), (42, 19), (43.8, 22), (44, 23.8), (43.2, 24.2), (41, 22.5), (39, 19.5)]  # Verkehrsinsel
FORECOURT = [(41.6, 8.6), (46, 5.6), (48.4, 5), (57.6, 37), (54.2, 42), (51.8, 35), (49.4, 26), (47.4, 18), (44.8, 13.4), (41.4, 10.6)]  # vor dem Rathaus
# An der Hauptstraße reicht der Gehsteig bis an die Häuser
BROAD = [[(14, -78), (22, -84), (31, -50), (34.6, -10), (34, -1.5), (30.4, -1.6), (27.6, -14), (25, -29), (23.8, -40), (22.8, -47), (20.2, -54)],
         [(26, -87), (32.6, -87), (36.4, -66), (39.6, -46), (41.8, -30), (44.8, -12), (47.4, -2.6), (44, 1), (40, 1)]]
# Hier liegt das Pflaster ohne Bordstein auf einer Höhe mit der Straße
FLUSH = [[(-33.6, -5), (-25.6, -4.4), (-10.1, -3.2), (10, -0.4), (31.6, -1.8), (34, 1), (33.4, 6), (28.6, 10.6), (20, 12.2), (10, 10.8), (-33.6, 2.4)],
         [(-78, -1.4), (-60, 2.5), (-36, 7.1), (-12, 11.6), (-10.6, 15.6), (-36, 11.6), (-60, 6.4), (-78, 3)]]
# Kleines Granitpflaster in Segmentbögen: Platz, Gehsteige an Haupt- und Raiffeisenstraße, Kirchplatz, Markgrafenplatz
ARCS = [[(-80, -10), (-60, -10), (-40.6, -7), (-25.5, -4), (-10, -3), (-11.5, -14), (-19, -42), (-24, -62), (-30, -75), (-20, -75), (-20, -90), (16, -92), (21, -84), (32, -40), (34, -4), (36, 4),
         (30, 11), (20, 14), (0, 11), (-34, 4), (-60, -2), (-80, -6)],
        [(-80, -4), (-60, 0), (-36, 5), (-10, 10), (-11, 17.4), (-37, 20), (-46, 23), (-58, 24), (-80, 27), (-82, 4)], FORECOURT, ISLAND,
        [(44, 42), (47.5, 41), (54, 56), (62, 64), (72, 68), (80, 68), (82, 72), (62, 76), (55, 78), (52, 66), (47, 51)]]

LOT = [(-4.2, 17.0), (3.5, 18.0), (10.5, 20.0), (18.5, 21.0), (19.3, 24), (20.7, 31), (15.7, 33.5), (15.2, 36.5), (10, 38), (3, 41), (1, 41), (0.3, 33), (-4.6, 26)]  # vor dem Gasthof
BANK_LOT = [(-100, -24.5), (-86, -24.5), (-84.5, -20), (-85, -15), (-88, -12), (-92, -11), (-100, -13)]
LANE = [(49.6, 3.4), (72.4, -2.6), (100, -9.6), (100, -4.2), (74, 2.6), (74, -1.8), (49, 4.6)]  # Gasse zur Feuerwehr, am Rathaus entlang
INN_SIDE = [(-10.9, 15.6), (-4.2, 16.9), (-4.5, 26.2), (-9.4, 26.4)]  # vor dem Eingang des Gasthofs
FLOORS = [(INN_SIDE, "paving"), (LOT, "asphalt"), (BANK_LOT, "asphalt")]
SQUARE = [(-25.4, -4), (-10.1, -3), (-11, -12), (-15.2, -28), (-18.6, -40), (-13, -40), (-11, -31.2), (2.6, -34), (8, -34), (6.4, -24), (6.4, -14.4), (8.6, -12), (9.4, -4), (10, -0.5), (20, -1.1), (21, 2),
          (25.5, 8.4), (33, 2), (34, 4), (28.6, 10.6), (20, 12.2), (10, 10.9), (-33.4, 2.4), (-33.6, -5)]
# Hier steht nichts Erfundenes, nur was area() und parked() hinstellen
CLEAR = [SQUARE, LOT, BANK_LOT, FORECOURT, ISLAND, *JUNCTION, [(-76, 0), (-38, 7), (-12, 12), (-11, 17.4), (-37, 19.4), (-58, 23.6), (-76, 20)], [(-62, -9), (-40, -6.4), (-33, -5), (-33, 2), (-62, -4)],
         [(19, 21), (33, 21), (35, 27), (26, 31.5), (20, 31)], [(26, -42), (31, -42), (35, -4), (31.6, -1.6)], [(20, -96), (16, -91), (-20, -87), (-20, -74), (16, -79), (24, -48), (30, -48)],
         [(36, 39), (39.5, 36.6), (43.5, 37.6), (50, 50), (52, 62), (47, 54), (43.6, 47), (39, 45)], [(33, -96), (28, -60), (34, -22), (48, -24), (42, -46), (37, -96)], [(36, 2), (45, -24), (50, -25), (58, 0), (46, 5)]]

ROSES = [(21.2, 1.6), (30.0, 1.2), (31.5, 1.5), (30.5, 4.6), (26.0, 7.8), (25.2, 8.0)]
# Beete mit Steinkante: Vieleck, Zahl der Sträucher, Blüten (None: grün), Größe, Höhe
GOLD, CREAMY = (240, 210, 120), (236, 226, 180)
BEDS = [([(-36.9, -2.6), (-33.5, -1.9), (-33.5, -0.2), (-36.3, -0.7)], 7, (GOLD, None, None), 0.75, 0.9),
        ([(33.0, -53.6), (34.7, -53.8), (35.0, -48.4), (33.6, -48.0)], 10, (None, CREAMY, None), 0.95, 0.8),
        ([(31.8, -64.4), (33.3, -64.6), (33.6, -60.8), (32.4, -60.6)], 6, (None, ROSE), 0.9, 0.8),
        ([(25.4, -47.0), (27.0, -47.2), (27.4, -43.6), (25.9, -43.2)], 4, (None,), 0.5, 0.9),
        ([(42.6, 9.0), (44.6, 7.6), (47.2, 10.2), (48.3, 14.2), (47.0, 15.0), (45.4, 12.6)], 13, (None, None, (230, 230, 236)), 0.9, 0.75),
        ([(3.0, 17.9), (6.8, 18.6), (10.7, 19.7), (10.4, 21.0), (6.6, 20.1), (2.8, 19.2)], 20, (None, None, CREAMY), 0.75, 0.62),
        ([(3.0, 40.6), (9.9, 37.9), (10.2, 39.4), (3.4, 42.2)], 12, (ROSE, None, CREAMY), 0.85, 0.9),
        ([(-64.6, 3.9), (-61.0, 4.6), (-61.3, 5.9), (-64.9, 5.2)], 7, (None, (196, 130, 170)), 0.8, 0.75),
        ([(-59.0, 4.8), (-56.5, 5.3), (-56.8, 6.3), (-59.2, 5.8)], 4, (None,), 0.75, 0.9),
        (ROSES, 24, (ROSE, GERANIUM, PALE, None), 0.95, 0.9)]
VERGE = [(7.5, -10.8), (9.8, -10.8), (10.2, -0.6), (7.9, -0.6)]  # Grünstreifen vor Marktplatz 10
SAPLINGS = [(10.3, 3.75, 3.9, 1.5), (26.3, -45.4, 4.4, 1.7), (33.9, -51.0, 5.4, 2.1), (-15.0, -33.0, 5.2, 1.8), (-76.6, 2.4, 4.8, 1.2), (-8.0, 30.2, 5.0, 1.7)]  # Ost, Süd, Höhe, Kronenradius
SEAT = ((8.75, -4.7), -np.pi / 2)  # Bank vor Marktplatz 10, darauf sitzt das ältere Paar (FOUNTAIN in web/locals.js)
# Autos: Platz, Richtung (Ost, Süd), Ton
PARKED = [((4.5, -9.4), (0.1, -1), 0.0), ((-16.6, 13.5), (1, 0.05), 0.46), ((-10.2, -22.6), (1, 0.1), 0.2), ((-11.2, -19.3), (1, 0.12), 0.84), ((5.2, -18.4), (0, 1), 0.6), ((17.3, 4.6), (0.22, -1), 0.72), ((20.4, 4.1), (0.2, -1), 0.3),
          ((6.4, 22.1), (0, 1), 0.92), ((16.5, 30.0), (0.1, 1), 0.1), ((3.8, 36.2), (-0.15, 1), 0.02), ((-44.8, -3.3), (1, 0.18), 0.76), ((-39.0, -2.1), (-1, -0.18), 0.05), ((-61.4, 8.6), (1, 0), 0.02),
          ((-61.4, 11.6), (1, 0), 0.62), ((-91.2, -20.3), (0.08, 1), 0.34), ((-88.6, -21.0), (0.08, 1), 0.72), ((-86.1, -21.4), (0.1, 1), 0.5), ((-89.7, -14.7), (1, 0), 0.1), ((29.0, -82.4), (0.2, 1), 0.68),
          ((33.2, -57.2), (0.12, 1), 0.02), ((-15.6, -78.4), (0.1, 1), 0.72), ((-12.7, -78.8), (0.1, 1), 0.9), ((-7.6, -79.0), (0.1, 1), 0.03), ((-4.6, -79.4), (0.1, 1), 0.3), ((6.0, -81.6), (0.16, 1), 0.06),
          ((9.0, -82.4), (0.16, 1), 0.56), ((57.4, 46.6), (0.35, 1), 0.44), ((58.0, 66.6), (0.9, 0.4), 0.7)]


def here(w):
    """Gibt es den Marktplatz in diesen Daten?"""
    return any(h["id"] == PLACE for h in w["town"]["houses"])


def fill(w, *rings):
    return w["grid"].fill([to_map(ring) for ring in rings])


def off_limits(w):
    """Abstand zu den Flächen, auf denen kein Stamm stehen darf: Busbucht, Kreuzung, Parkplätze, Brunnen."""
    if not here(w):
        return np.full(w["grid"].shape, 99.0, np.float32)
    return field_from_mask(fill(w, BAY, *JUNCTION, LOT, BANK_LOT, strip((-4.6, -3), (-0.8, -1), 1.8)), 0.5)


def saplings(w, trees):
    """Junge Bäume, die im Oberflächenmodell zu klein sind. Zeilen wie in trees, der Farbton kommt vom nächsten echten Baum."""
    rows = []
    for x, z, high, radius in SAPLINGS if here(w) else []:
        e, n = to_map((x, z))
        near = trees[np.hypot(trees[:, 0] - e, trees[:, 1] - n).argmin()]
        rows.append([e, n, float(height_on(w["surface"], w["bbox"], e, n)), high, radius, *near[5:]])
    return np.concatenate([trees, np.array(rows, float).reshape(-1, trees.shape[1])])


def streets(w):
    """Fahrbahn und Gehsteig, wie sie gezeichnet werden. w["fields"] bleibt unverändert, danach richten sich die erfundenen Kleinteile."""
    old, walk = w["fields"]["road"], w["fields"]["walk"]
    if not here(w):
        return {"road": old, "walk": walk}
    island, beds = field_from_mask(fill(w, ISLAND), 0.6), field_from_mask(fill(w, *(bed[0] for bed in BEDS)), 0.5)
    added = fill(w, BAY, *JUNCTION)
    wider = ndimage.binary_closing((old < 0) | added, iterations=2) & ndimage.binary_dilation(added, iterations=6)
    road = np.maximum(np.minimum(old, field_from_mask(wider, 0.8)), -island)
    wide = np.minimum(np.minimum(walk, field_from_mask(fill(w, FORECOURT) | fill(w, *BROAD) & (w["fields"]["private"] > 0), 0.8)), island)
    walk = np.where((road < old - 0.05) | (wide < walk - 0.05), np.maximum(wide, -road), walk)  # der übrige Ort bleibt, wie er ist
    return {"road": road, "walk": np.maximum.reduce([walk, -field_from_mask(fill(w, *FLUSH), 0.8), -beds]), "bed": np.minimum(w["fields"]["bed"], beds)}


def repaint(w, lots, materials):
    """Segmentbögen auf den öffentlichen Flächen, Asphalt auf den Parkplätzen. lots und materials wie in station.repaint."""
    if not here(w):
        return lots, materials
    arched = fill(w, *ARCS)
    lots, materials = lay(w, lots, materials, FLOORS, np.zeros(arched.shape, bool))
    # Auf dem öffentlichen Pflaster wächst nur etwas in den Beeten und direkt am Stamm, nicht unter der ganzen Krone
    trunks = dots(w, [t[:2] for t in w["trees"]], 1.1)
    hard = (arched | fill(w, *FLUSH)) & (lots > 0) & ~w["built"] & ~trunks
    w["paving"] = np.maximum(np.minimum(w["paving"], field_from_mask(hard, 0.8)), -field_from_mask(fill(w, VERGE, *(bed[0] for bed in BEDS)), 0.6))
    return lots, materials + ARCHED * ndimage.binary_dilation(arched & (lots > -0.3), iterations=3).astype(materials.dtype)


def dots(w, spots, radius):
    """Kreise um Punkte der Karte als Maske."""
    mask, grid = np.ones(w["grid"].shape, bool), w["grid"]
    for e, n in spots:
        r, c = int((grid.bbox[3] - n) * grid.res), int((e - grid.bbox[0]) * grid.res)
        if 0 <= r < mask.shape[0] and 0 <= c < mask.shape[1]:
            mask[r, c] = False
    return ndimage.distance_transform_edt(mask) < radius * grid.res


def letter(x, z, strokes, size=(0.72, 1.5), thick=0.17):
    """Buchstabe auf der Fahrbahn aus geraden Strichen, lesbar von der Hauptstraße aus."""
    turn = 0.2
    at = lambda u, v: (x + u * size[0] * np.cos(turn) - v * size[1] * np.sin(turn), z + u * size[0] * np.sin(turn) + v * size[1] * np.cos(turn))
    return [(WHITE, band(np.array(at(*a)), np.array(at(*b)), thick)) for a, b in strokes]


def markings(w):
    """Was auf den Boden gezeichnet wird: Granitrinnen, Platten, Haltelinien, Stellplätze, BUS."""
    if not here(w):
        return []
    line = lambda tone, width, *points: [(tone, band(np.array(a, float), np.array(b, float), width)) for a, b in zip(points, points[1:])]
    out = line(SLAB, 0.62, (-33, 2.1), (-24, 3.8), (-12, 6.2), (0, 8.7), (12, 10.7), (18, 11.6), (24, 11.1), (28, 9.6), (31.4, 6.6), (33.2, 2.6))  # Rinne zur Hauptstraße
    out += line(SLAB, 0.3, (-33.2, -1.7), (-30, -1.1), (-20, 0.3), (-10, 2.4), (0, 4.4), (6, 6.5), (12, 9.9))  # Kante der Busbucht
    out += line(SLAB, 0.55, (-77, -0.3), (-66, 1.8), (-54, 4.3), (-42, 6.7), (-30, 8.9), (-18, 11.1), (-12, 12.3))
    B = [((-0.5, -0.5), (-0.5, 0.5)), ((-0.5, -0.5), (0.4, -0.5)), ((-0.5, 0), (0.4, 0)), ((-0.5, 0.5), (0.4, 0.5)), ((0.46, -0.42), (0.46, -0.08)), ((0.46, 0.08), (0.46, 0.42))]
    U = [((-0.5, -0.5), (-0.5, 0.42)), ((0.5, -0.5), (0.5, 0.42)), ((-0.42, 0.5), (0.42, 0.5))]
    S = [((0.5, -0.5), (-0.42, -0.5)), ((-0.5, -0.42), (-0.5, -0.06)), ((-0.42, 0), (0.42, 0)), ((0.5, 0.06), (0.5, 0.42)), ((0.42, 0.5), (-0.5, 0.5))]
    for (x, z), strokes in zip(((-12.3, 3.9), (-8.6, 4.7), (-4.8, 5.5)), (B, U, S)):
        out += letter(x, z, strokes)
    # Gelb gestrichelte Stellplätze vor der Scheune
    dashed = lambda a, b: [(YELLOW, shape) for _, shape in dashes([a, b], 0.34, 0.3, 0.13)]
    out += dashed((-5.9, -15.0), (-10.4, -33.0))
    for i in range(6):
        a = np.array([-6.0, -15.4]) + np.array([-0.243, -0.97]) * i * 2.75
        out += dashed(tuple(a), tuple(a + np.array([-5.3, 1.2])))
    # Platten: Rand des Baumbeets, Rinne am Brunnen, Streifen vor Marktplatz 10 und 8
    for a, b in (((8.9, 2.5), (11.6, 2.3)), ((11.6, 2.3), (11.8, 5.0)), ((11.8, 5.0), (9.1, 5.2)), ((9.1, 5.2), (8.9, 2.5))):
        out += line(SLAB, 0.42, a, b)
    out += line(JOINT, 0.14, (14.6, 1.6), (15.4, 7.6)) + line(JOINT, 0.14, (18.7, 1.5), (19.4, 7.4))
    # Fußgängerampel: Haltelinien und gepunktete Ränder des Überwegs
    out += line(WHITE, 0.5, (-56.1, 0.5), (-56.5, 3.5)) + line(WHITE, 0.5, (-48.1, -0.8), (-48.5, 1.9))
    for x in (-53.7, -49.9):
        out += dashes([(x + 0.5, -2.2), (x - 0.5, 4.2)], 0.5, 0.35, 0.14)
    return out


def parked(w):
    """Autos und die Bank als Zeilen für props.bin, wie in station.parked."""
    rows = []
    lift = lambda e, n: float(height_on(w["surface"], w["bbox"], e, n))
    for spot, way, tone in PARKED if here(w) else []:
        e, n = to_map(spot)
        rows.append([e, n, lift(e, n), KIND["car"], turn_front(np.array(way) * (1, -1)), 1.0, 1.0, 0.0, tone])
    if rows:
        e, n = to_map(SEAT[0])
        rows.append([e, n, lift(e, n), KIND["bench"], SEAT[1], 1.0, 1.0, 0.0, 0.3])
    return np.array(rows, float).reshape(-1, 9)


# ---- Ausstattung ----

def lamp(k, x, z, reach, arms=1, high=4.3):
    """Straßenlaterne im Ortskern: schlanker Mast, geschwungener Arm, Glocke."""
    d = np.array(reach, float) / np.hypot(*reach)
    turn, y = float(np.arctan2(-d[1], d[0])), k.soil(x, z)
    k.block(x, z, (0.16, 0.9, 0.16), IRON, 0, -0.1, ROD)
    post(k, x, z, high, 0.09, IRON)
    for side in (1, -1)[:arms]:
        at = lambda r: (x + d[0] * r * side, z + d[1] * r * side)
        k.put(BOX, *np.insert(at(0.38), 1, y + high - 0.16), (0.8, 0.05, 0.05), IRON, turn, 0.3 * side)
        for low, wide, color in ((0.0, 0.1, IRON), (-0.16, 0.3, IRON), (-0.26, 0.56, IRON), (-0.34, 0.34, (255, 240, 198))):
            k.put(ROD, *np.insert(at(0.78), 1, y + high - 0.02 + low), (wide, 0.12, wide), color)


def trough(k, x, z, turn, bloom=GERANIUM):
    """Pflanztrog aus Stein mit Blumen."""
    s = Spot(k, (x, z), turn)
    s.box(-0.62, 0.62, -0.05, 0.42, -0.26, 0.26, GRANITE, 0.03)
    s.box(-0.54, 0.54, 0.42, 0.44, -0.19, 0.19, (104, 80, 64))
    for i in range(5):
        u = -0.46 + i * 0.23
        s.box(u - 0.16, u + 0.16, 0.4, 0.66, -0.2, 0.2, HEDGE, 0.08, LEAF)
        for du, dy, v in ((-0.07, 0.62, 0.08), (0.08, 0.68, -0.04), (0.02, 0.58, -0.12)):
            s.box(u + du - 0.08, u + du + 0.08, dy - 0.06, dy + 0.06, v - 0.08, v + 0.08, bloom, 0.05, LEAF)
    s.solid((-0.45, 0), (0.45, 0), 0.25)


def planting(k, ring, count, blooms, size, high):
    """Beet mit Steinkante in einem Vieleck, Sträucher gleichmäßig verstreut."""
    ring = np.array(ring, float)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        k.bar(a, b, -0.2, 0.2, 0.16, GRANITE, 0.04)
    low, high_, rnd, done = ring.min(axis=0), ring.max(axis=0), k.random, []
    for _ in range(900):
        p = np.array([rnd.uniform(low[0], high_[0]), rnd.uniform(low[1], high_[1])])
        if len(done) < count and inside(p[None], ring)[0] and all(np.hypot(*(p - q)) > size * 0.78 for q in done):
            k.bush(*(float(v) for v in p), size * rnd.uniform(0.75, 1.2), HEDGE, 0.0, blooms[len(done) % len(blooms)], high)
            done.append(p)


def fountain(k):
    """Trogbrunnen aus Granit auf einer hellen Platte, dahinter Wasserrinne, Stelen mit Bronzekappe und Blumentröge."""
    s = Spot(k, (-2.7, -2.0), -0.5)
    s.box(-1.75, 1.75, -0.3, 0.1, -1.35, 1.35, (232, 224, 208))
    s.box(-1.35, 1.35, 0.1, 0.24, -0.95, 0.95, GRANITE)
    for v in (-0.46, 0.46):
        s.box(-1.1, 1.1, 0.24, 0.86, v - 0.08, v + 0.08, GRANITE, 0.03)
    for u in (-1.02, 1.02):
        s.box(u - 0.08, u + 0.08, 0.24, 0.86, -0.4, 0.4, GRANITE, 0.03)
    s.box(-0.95, 0.95, 0.24, 0.74, -0.4, 0.4, WATER)
    s.box(-0.32, 0.02, 0.5, 1.22, -0.17, 0.17, GRANITE, 0.03)
    for v in (-0.26, 0.26):
        s.box(-0.19, -0.11, 1.0, 1.06, *sorted((0, v)), BRONZE)
    for v in (-0.6, 0, 0.6):
        s.solid((-1.3, v), (1.3, v), 0.3)
    k.bar((-3.3, -4.3), (-3.3, -12.1), -0.2, 0.05, 0.66, (232, 224, 208))
    k.bar((-3.3, -4.5), (-3.3, -11.9), 0.0, 0.056, 0.2, (116, 138, 142))
    for x, z in ((-1.6, -12.1), (-1.6, -9.9), (-1.7, -7.6), (-2.2, -5.2), (-1.9, 1.3)):
        turn = k.random.uniform(-0.12, 0.12)
        k.block(x, z, (0.36, 1.2, 0.36), (226, 216, 198), turn, -0.1, jitter=0.03)
        k.put(BOX, x, k.soil(x, z) + 1.15, z, (0.44, 0.07, 0.42), BRONZE, turn, 0.16)
        k.solids.append([x, z, 0.3])
    for x, z, turn in ((-1.65, -11.0, 1.57), (-1.7, -8.75, 1.57), (-5.6, -13.3, 0.24), (-7.2, -13.0, 0.24)):
        trough(k, x, z, turn)


def bus_stop(k):
    """Wartehäuschen vor der Ostwand von Marktplatz 14: dunkle Stützen, Glasdach, Schaukästen, Bank, dazu Schild, Abfallkorb und Fahrrad."""
    wall = k.wall(PLACE, 83)
    for u in (0.5, 2.15, 3.8, 5.45):
        wall.box(u - 0.06, u + 0.06, -0.2, 2.85, 0.8, 0.92, (84, 82, 84))
        wall.slab(u - 0.04, u + 0.04, (0.35, 2.3), (2.25, 2.62), 0.1, (84, 82, 84))
        k.solids.append([*wall.at(u, 0.86), 0.14])
    wall.slab(0.2, 5.75, (0.3, 2.37), (2.35, 2.72), 0.04, (150, 172, 176))
    for o, z in ((0.36, 2.4), (1.3, 2.56), (2.28, 2.72)):
        wall.box(0.15, 5.8, z - 0.03, z + 0.05, o - 0.04, o + 0.04, (84, 82, 84))
    for i, tone in enumerate(((226, 232, 226), (242, 236, 214), (222, 230, 236))):
        u = 1.32 + i * 1.65
        wall.box(u - 0.7, u + 0.7, 0.85, 2.02, 0.82, 0.9, (84, 82, 84))
        wall.box(u - 0.63, u + 0.63, 0.92, 1.95, 0.9, 0.91, tone)
        for du, dz, w, h, color in ((-0.3, 1.5, 0.5, 0.36, (132, 168, 196)), (0.3, 1.45, 0.5, 0.7, (226, 190, 130)), (-0.3, 1.02, 0.5, 0.34, (190, 210, 160))):
            wall.box(u + du - w / 2, u + du + w / 2, dz, dz + h * 0.6, 0.91, 0.915, color)
    wall.box(0.7, 5.2, 0.42, 0.48, 0.95, 1.35, OAK)
    for u in (0.9, 2.95, 5.0):
        wall.box(u - 0.04, u + 0.04, -0.1, 0.42, 1.05, 1.25, (84, 82, 84))
    k.solid(wall.at(0.7, 1.15), wall.at(5.2, 1.15), 0.22)
    x, z = wall.at(6.2, 1.15)
    k.block(x, z, (0.46, 0.78, 0.46), OAK, 0, 0, ROD)
    k.solids.append([x, z, 0.25])
    bike(Spot(k, wall.at(-0.25, 1.0), 0.3), 0, 0, (58, 120, 122))
    p = (-8.4, -1.6)
    post(k, *p, 2.8, 0.07, ASH)
    plate(k, "stop", "H", p, np.pi / 2, 2.5, 0.6, 0.6, True, None)
    plate(k, "board", "Ipsheim Marktplatz", p, np.pi / 2, 2.05, 0.66, 0.2, True, BLUE)
    k.block(-8.4, -1.75, (0.42, 0.62, 0.1), PALE, np.pi / 2, 1.05)
    # Beet vor der Scheune: Säuleneibe, Kugelbusch, Bodendecker
    barn = k.wall("1671954", 74)
    for u in (0.9, 1.3):
        x, z = barn.at(u, 0.9)
        k.block(x, z, (1.0, 3.3, 1.0), (62, 92, 66), u, 0, LEAF)
    k.solids.append([*barn.at(1.1, 0.9), 0.5])
    k.bush(*barn.at(3.4, 1.1), 1.7, (72, 108, 66), 0, None, 0.95)
    k.solids.append([*barn.at(3.4, 1.1), 0.7])
    for u in (4.9, 5.8, 9.2, 11.0, 13.4, 15.6):
        k.bush(*barn.at(u, 0.6), k.random.uniform(0.5, 0.75), (116, 138, 92), 0, None, 0.7)


def square(k):
    """Rund um den Platz: Baumfassung am Schloss, Beet vor Marktplatz 10, Rosenbeet, Zäune, Laternen, Verkehrszeichen."""
    tree = Spot(k, (1.2, -31.2), 0.17)  # Linde in einer niedrigen Steinfassung mit Bank
    ring = [(-2.1, -1.5), (-1.2, 1.7), (1.3, 1.8), (2.2, -1.3)]
    for a, b in zip(ring, ring[1:]):
        tree.beam((a[0], 0.12, a[1]), (b[0], 0.12, b[1]), 0.34, (190, 182, 168), 0.62)
        tree.solid(a, b, 0.25)
    tree.beam((-1.05, 0.5, 1.78), (1.15, 0.5, 1.86), 0.42, (206, 168, 92), 0.07)
    tree.box(-1.5, 1.6, 0.0, 0.3, -1.3, 1.5, BARK)
    for x, z in ((-9.6, -30.4), (-8.3, -30.8), (-1.5, -32.6)):
        k.bush(x, z, 0.8, (92, 118, 80))
    k.block(-1.0, -32.0, (0.5, 1.1, 0.36), ASH, 0.2)
    # Quadratisches Baumbeet, Beet am Rand der Stellplätze
    bed = Spot(k, (10.3, 3.75), 0.075)
    bed.box(-1.0, 1.0, -0.2, 0.05, -1.0, 1.0, BARK)
    for u, v, size, bloom in ((-0.6, 0.5, 0.55, (150, 120, 180)), (0.65, 0.45, 0.6, None), (0.5, -0.6, 0.45, (150, 120, 180)), (-0.55, -0.6, 0.5, None)):
        k.bush(*bed.at(u, v), size, (128, 150, 104), 0, bloom, 0.8)
    for x, z in ((8.5, -7.6), (8.4, -2.0), (8.0, -10.4)):
        k.bush(x, z, 0.7, HEDGE, 0, None, 0.8)
    k.bush(9.0, -1.0, 0.8, (140, 168, 92))
    # Hecke und Gittertor zum Hof von Marktplatz 10
    for y in (0.25, 1.05):
        k.bar((9.3, -14.2), (9.6, -11.1), y, y + 0.05, 0.04, STEEL)
    for t in np.linspace(0, 1, 17):
        k.block(9.3 + 0.3 * t, -14.2 + 3.1 * t, (0.03, 1.15, 0.03), STEEL)
    k.solid((9.3, -14.2), (9.6, -11.1), 0.12)
    for x, z, reach, arms in ((26.7, 0.25, (0, 1), 1), (6.5, -25.2, (-1, 0.1), 1), (-34.9, -4.3, (0.1, 1), 1), (11.2, -51.5, (1, 0.1), 1), (41.4, 20.4, (1, -0.3), 2), (46.9, 51.4, (1, -0.4), 1), (-62.4, -8.0, (0.1, 1), 1),
                              (-13.4, -43.0, (1, 0.1), 1), (-20.3, -66.5, (-1, 0.1), 1), (-60.0, 20.3, (0, -1), 1), (47.6, 12.0, (-1, 0.3), 1), (27.4, -73.0, (1, -0.1), 1), (-38.5, 13.5, (0, -1), 1)):
        lamp(k, x, z, reach, arms)
    for p, turn in (((8.3, -0.9), np.pi), ((22.9, -50.2), 1.37)):  # verkehrsberuhigter Bereich
        post(k, *p, 2.9, 0.06, ASH)
        plate(k, "home", "", p, turn - np.pi / 2, 2.5, 0.64, 0.92)
    # Zaun mit Granitpfosten zwischen Marktplatz 14 und 16, davor ein Beet mit Baum, Stellplätze
    k.fence([(-40.2, -6.0), (-36.6, -5.7), (-33.2, -5.3), (-29.6, -4.9), (-25.9, -4.5)], (168, 148, 126), 1.15, gap=0.16)
    for x, z in ((-36.6, -5.7), (-33.2, -5.3), (-26.1, -4.5)):
        k.block(x, z, (0.28, 1.35, 0.28), (222, 206, 180), 0.1, -0.05)
    # Stellplätze vor dem Schloss zur Hauptstraße: Mauer mit Lattenzaun neben dem Lokal
    k.stones([(24.3, -41.4), (23.3, -46.6), (18.6, -45.8)], 0.5, 0.34, (182, 168, 150))
    k.fence([(24.3, -41.5), (23.8, -44.1), (23.3, -46.5)], (92, 78, 70), 1.3, gap=0.19)
    for x, z in ((24.4, -41.2), (23.2, -46.9)):
        k.block(x, z, (0.55, 1.55, 0.55), (176, 162, 146), 0.15, -0.1, jitter=0.04)
        k.block(x, z, (0.64, 0.1, 0.64), (206, 196, 182), 0.15, 1.45)


def main_road(k):
    """Hauptstraße: Beete vor den Häusern, Tore, Einfriedungen."""
    south = k.wall("1671688", 259)
    a, b = np.array(south.at(south.width + 0.25, -0.2)), np.array(k.wall("1671687", 258).at(-0.3, -0.2))
    way = (b - a) / np.linalg.norm(b - a)
    long = float(np.linalg.norm(b - a))
    marks = [0.0, min(1.5, long * 0.25), long * 0.68, long]
    for d in marks:
        p = a + way * d
        k.block(*p, (0.5, 1.35, 0.5), (164, 152, 138), float(np.arctan2(-way[1], way[0])), -0.1, jitter=0.05)
        if d in marks[1:3]:
            k.bush(*p, 0.6, HEDGE, 1.2, GERANIUM if d > 2 else ROSE)
    for d0, d1 in zip(marks, marks[1:]):
        k.fence([tuple(a + way * (d0 + 0.28)), tuple(a + way * (d1 - 0.28))], (94, 74, 64), 1.15, gap=0.2, wide=0.13)
    # Mauer mit roter Abdeckung am Café, Hecke dahinter
    wall = [(47.9, -3.2), (52.4, -4.4), (57.0, -5.8)]
    for p, q in zip(wall, wall[1:]):
        k.bar(p, q, -0.2, 0.95, 0.3, (150, 150, 152), 0.03)
        k.bar(p, q, 0.95, 1.07, 0.4, (160, 86, 70))
        k.solid(p, q, 0.25)
    for x, z in ((50.2, -4.5), (52.0, -5.0), (54.0, -5.6), (55.8, -6.2)):
        k.bush(x, z, 1.0, (120, 152, 88), 0.2)


def town_hall_yard(k):
    """Vor dem Rathaus: Immergrünbeet, Schaltkästen, Verkehrszeichen. Dazu die Verkehrsinsel mit dem blauen Pfeil."""
    for (x, z), high in (((47.7, 4.0), 1.5), ((47.4, 6.0), 1.25)):
        k.block(x, z, (1.05, high, 0.42), (170, 172, 168), 0.25 + np.pi / 2, -0.05)
        k.solid((x, z - 0.35), (x, z + 0.35), 0.28)
    p = (46.3, 15.6)
    post(k, *p, 2.9, 0.06, ASH)
    plate(k, "yield", "", p, 2.7, 2.5, 0.86, 0.78, False, None)
    p = (42.9, 23.0)
    post(k, *p, 1.2, 0.06, ASH)
    plate(k, "arrow", "", p, 0.35, 1.25, 0.6, 0.6, False, None)
    plate(k, "arrow", "", (39.4, 17.6), 2.6, 1.25, 0.6, 0.6, False, None)
    post(k, 39.4, 17.6, 1.2, 0.06, ASH)
    for p in ((40.3, 19.0), (42.0, 21.4)):
        post(k, *p, 2.6, 0.06, ASH)
    for text, high in (("‹  Bad Windsheim  7", 2.3), ("‹  Neustadt (Aisch)  16", 1.84)):
        plate(k, "route", text, (41.15, 20.2), 2.187, high, 2.7, 0.42)


def crossing_green(k):
    """Grünfläche an der Kreuzung: Wegweiser, Infotafel, Blumentrog am Infohäuschen."""
    for (x, z), turn, rows in (((31.0, 22.6), 2.75, (("route", "‹  Bad Windsheim  7", 2.35, 1.75, 0.42), ("route", "‹  Neustadt (Aisch)  16", 1.88, 1.75, 0.42), ("plain", "‹  Bahnhof", 1.5, 1.75, 0.26), ("plain", "‹  Burg Hoheneck", 1.2, 1.75, 0.26))),
                               ((28.6, 21.9), 2.95, (("plain", "‹  Rathaus", 2.35, 1.5, 0.26), ("plain", "‹  Festhalle", 2.05, 1.5, 0.26), ("plain", "‹  Weinlehrpfad", 1.75, 1.5, 0.26), ("plain", "Kirche  ›", 1.45, 1.5, 0.26)))):
        cos, sin = np.cos(turn), -np.sin(turn)
        for u in (-0.95, 0.95):
            post(k, x + cos * u, z + sin * u, 2.7, 0.08, ANTHRACITE)
        for kind, text, high, w, h in rows:
            plate(k, kind, text, (x, z), turn, high, w, h)
    trough(k, 25.2, 23.4, 0.3)
    k.bush(21.0, 24.4, 0.9, HEDGE, 0, (240, 210, 120))
    for x, z in ((19.9, 27.6), (26.8, 23.0), (29.4, 26.2)):
        k.bush(x, z, 0.75, (120, 156, 84))


def inn_yard(k):
    """Parkplatz am Gasthof: Beet mit schmiedeeisernem Schild, Terrassenmauer mit Blumen, Strauchbeet."""
    s = Spot(k, (6.8, 19.3), 3.14159 - 0.24)
    for u in (-1.05, 1.05):
        s.box(u - 0.05, u + 0.05, -0.1, 1.25, -0.05, 0.05, IRON)
    s.box(-1.25, 1.25, 0.72, 1.26, -0.04, 0.04, IRON)
    t = np.linspace(0, np.pi, 13)
    for a, b in zip(t, t[1:]):
        for r in (1.25, 1.14):
            s.beam((-r * np.cos(a), 1.3 + r * np.sin(a), 0), (-r * np.cos(b), 1.3 + r * np.sin(b), 0), 0.045, IRON)
    s.box(-1.3, 1.3, 1.26, 1.34, -0.03, 0.03, IRON)
    for u, high in ((-0.62, 0.6), (-0.2, 0.92), (0.22, 0.88), (0.64, 0.56)):  # Figuren im Halbrund
        s.box(u - 0.11, u + 0.11, 1.32, 1.3 + high * 0.72, -0.02, 0.02, IRON)
        s.box(u - 0.07, u + 0.07, 1.3 + high * 0.74, 1.3 + high * 0.96, -0.03, 0.03, IRON, shape=LEAF)
        s.beam((u - 0.2, 1.3 + high * 0.45, 0), (u + 0.2, 1.3 + high * 0.62, 0), 0.05, IRON)
    for side in (0, np.pi):
        x, z = s.x + np.sin(s.turn + side) * 0.06, s.z + np.cos(s.turn + side) * 0.06
        k.signs.append(["partner", "Partnergemeinde", float(x), s.base + 0.99, float(z), float(s.turn + side), 2.3, 0.44])
    s.solid((-1.1, 0), (1.1, 0), 0.14)
    terrace = [(-5.6, 26.2), (-0.9, 26.9), (0.1, 33.2)]
    k.stones(terrace, 0.85, 0.36)
    for (x0, z0), (x1, z1) in zip(terrace, terrace[1:]):
        for t in np.arange(0.06, 1, 0.16):
            x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            k.put(LEAF, x, k.soil(x, z) + 1.0, z, (0.8, 0.36, 0.5), HEDGE, 0.2, jitter=0.1)
            for dx, dz in ((-0.2, 0.1), (0.15, -0.08), (0.02, 0.2)):
                k.put(LEAF, x + dx, k.soil(x, z) + 1.13, z + dz, (0.24, 0.16, 0.24), GERANIUM)
    for x, z, turn in ((-4.2, 29.2, 0.3), (-2.2, 30.0, 1.1)):  # Tische
        table = Spot(k, (x, z), turn)
        table.box(-0.7, 0.7, 0.68, 0.74, -0.4, 0.4, (176, 126, 84))
        for v in (-0.68, 0.68):
            table.box(-0.7, 0.7, 0.4, 0.46, v - 0.14, v + 0.14, (176, 126, 84))
        for u in (-0.5, 0.5):
            table.box(u - 0.04, u + 0.04, -0.05, 0.68, -0.6, 0.6, DARK)
        table.solid((-0.5, 0), (0.5, 0), 0.6)
    for z in (35.6, 37.8):
        k.bush(1.5, z + 3.2, 0.7, HEDGE)


def west_court(k):
    """Platz vor Marktplatz 9 und 13: Baum in der Steinfassung, Beete, Ampel, Schild zum Weinverkauf. Gegenüber die Höfe von 16 und 18."""
    t = np.linspace(0, 2 * np.pi, 13)
    ring = [(-53.2 + 2.3 * np.cos(a), 9.4 + 2.0 * np.sin(a)) for a in t]
    k.stones(ring, 0.45, 0.34, (196, 182, 160))
    for a in t[:-1:2]:
        k.bush(-53.2 + 1.35 * np.cos(a), 9.4 + 1.1 * np.sin(a), 0.7, HEDGE, 0.1)
    k.block(-60.0, 7.0, (1.05, 0.62, 1.05), (176, 166, 150), 0, 0, ROD)
    k.bush(-60.0, 7.0, 1.0, HEDGE, 0.5, (240, 200, 90))
    k.solids.append([-60.0, 7.0, 0.5])
    a = Spot(k, (-75.2, 2.9), 0.6)  # Aufsteller
    for v, lean in ((0.16, -0.16), (-0.16, 0.16)):
        a.beam((0, 0, v), (0, 1.05, v + lean * 0.8), 0.72, (58, 54, 56), 0.04)
    x, z = a.at(0, 0.12)
    k.signs.append(["slate", "Wein-|verkauf|››", x, a.base + 0.56, z, a.turn, 0.64, 0.86])
    a.solid((-0.2, 0), (0.2, 0), 0.25)
    # Fußgängerampel: großer Mast mit Ausleger über der Straße, gegenüber ein kurzer
    x, z, y = -56.9, 5.4, k.soil(-56.9, 5.4)
    post(k, x, z, 5.6, 0.16, ANTHRACITE)
    k.put(BOX, x + 0.55, y + 5.55, z - 2.1, (4.4, 0.11, 0.11), ANTHRACITE, 1.31, 0.05)
    signal(k, x + 1.05, z - 4.0, y + 4.75, np.pi / 2 - 0.2)
    signal(k, x + 0.05, z - 0.2, y + 2.3, np.pi / 2 - 0.2)
    x, z = -47.7, -2.6
    post(k, x, z, 3.1, 0.12, ANTHRACITE)
    signal(k, x - 0.05, z + 0.18, k.soil(x, z) + 2.3, -np.pi / 2 - 0.2)
    # Marktplatz 16 und 18: Gitter, Hecken am Weg zwischen den Höfen, Vorgarten mit Steinpfosten
    for points in ([(-60.9, -8.9), (-58.4, -8.6)], [(-54.3, -8.0), (-50.6, -7.5)]):
        p, q = points
        for h in (0.12, 0.98):
            k.bar(p, q, h, h + 0.05, 0.05, STEEL)
        for s in np.linspace(0, 1, 15):
            k.block(p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s, (0.03, 1.05, 0.03), STEEL)
        k.solid(p, q, 0.12)
    for i in range(7):
        k.bush(-58.1 - i * 0.06, -9.5 - i * 1.25, 1.35, (96, 138, 72), 0, None, 0.95)
    k.solid((-58.1, -9.5), (-58.5, -17.2), 0.5)
    k.stones([(-76.6, -8.6), (-71.9, -7.9), (-62.2, -7.4)], 0.42, 0.28, (190, 178, 160))
    for p, q in (((-76.6, -8.6), (-71.9, -7.9)), ((-71.9, -7.9), (-62.2, -7.4))):
        count = round(np.hypot(q[0] - p[0], q[1] - p[1]) / 2.4)
        for i in range(count + 1):
            x, z = (p[0] + (q[0] - p[0]) * i / count, p[1] + (q[1] - p[1]) * i / count)
            k.block(x, z, (0.3, 1.05, 0.3), (206, 196, 178), 0.1, 0, jitter=0.04)
        for h in (0.55, 0.85):
            k.bar(p, q, h, h + 0.07, 0.05, (116, 92, 78))
    for x in (-74.6, -70.2, -66.4, -63.6):
        k.bush(x, -8.35 + (x + 70) * 0.03, 0.95, HEDGE, 0, (236, 160, 176) if x > -68 else None)


def signal(k, x, z, y, turn):
    """Ampel, das grüne Licht leuchtet."""
    k.put(BOX, x, y, z, (0.34, 1.0, 0.24), (44, 46, 50), turn)
    dx, dz = np.sin(turn) * 0.13, np.cos(turn) * 0.13
    for dy, color in ((0.3, (110, 46, 42)), (0.0, (112, 92, 48)), (-0.3, (84, 214, 130))):
        k.put(ROD, x + dx, y + dy, z + dz, (0.2, 0.05, 0.2), color, turn + np.pi / 2, np.pi / 2)


def south_corner(k):
    """Markgrafenplatz: Rosen und Gartenmauer neben Marktplatz 1, Briefkasten, Bretterzaun."""
    east = k.wall("1671656", 58)
    for u, size, bloom in ((1.2, 0.8, None), (4.0, 1.25, (240, 190, 120)), (5.2, 0.8, None), (7.5, 1.1, ROSE), (7.1, 0.6, GERANIUM)):
        k.bush(*east.at(u, 0.6), size, HEDGE, 0, bloom)
    turn = east.turn
    x, z = east.at(2.9, 0.75)
    k.block(x, z, (1.1, 1.3, 0.4), (176, 178, 172), turn, -0.05)
    k.solid(east.at(2.5, 0.75), east.at(3.3, 0.75), 0.25)
    wall = [(40.7, 39.4), (43.6, 44.4)]
    k.bar(*wall, -0.3, 1.45, 0.3, (222, 190, 152), 0.02)
    way = np.array([2.9, 5.0]) / np.hypot(2.9, 5.0)
    for s in np.arange(0.12, 5.75, 0.24):  # Ziegel auf der Mauer
        p = np.array(wall[0]) + way * s
        k.block(*p, (0.2, 0.12, 0.62), (92, 88, 92), float(np.arctan2(-way[1], way[0])), 1.43, jitter=0.07)
    k.solid(*wall, 0.25)
    box = np.array(wall[0]) + way * 0.55 + np.array([0.5, -0.29])
    k.block(*box, (0.5, 1.25, 0.42), (250, 204, 60), float(np.arctan2(-way[1], way[0])), 0.1)
    k.block(*box, (0.56, 0.14, 0.5), (250, 204, 60), float(np.arctan2(-way[1], way[0])), 1.33)
    k.solids.append([*(float(v) for v in box), 0.3])
    k.fence([(43.6, 44.4), (45.2, 47.5), (46.7, 50.4)], (132, 116, 104), 1.55, gap=0.17, wide=0.155)
    k.put(BOX, 46.95, k.soil(46.9, 50.6) + 1.25, 50.6, (0.34, 0.5, 0.2), (196, 58, 50), turn)


def bank_lot(k):
    """Parkplatz vor Kirchplatz 2 und der Grünstreifen gegenüber."""
    for x, z in ((-77.2, -12.0), (-76.9, -15.5), (-76.6, -19.5), (-76.4, -23.0)):
        k.bush(x, z, 0.8, HEDGE, 0, (236, 210, 120) if z < -18 else None)
    p = (-83.6, -12.8)
    post(k, *p, 2.6, 0.06, ASH)
    plate(k, "parking", "P", p, np.pi * 0.06, 2.2, 0.56, 0.56, True)


def area(k):
    if "1671954" in k.houses:
        bus_stop(k)
    for bed in BEDS:
        planting(k, *bed)
    fountain(k)
    square(k)
    if "1671688" in k.houses and "1671687" in k.houses:
        main_road(k)
    town_hall_yard(k)
    crossing_green(k)
    inn_yard(k)
    west_court(k)
    if "1671656" in k.houses:
        south_corner(k)
    bank_lot(k)
    dress(k)
