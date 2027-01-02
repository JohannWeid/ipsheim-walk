"""Das Stück vom Bahnhof zur Praxis in der Waldstraße 19: Bahnübergang, Vorplatz und Mauer am Friedhof, Pflasterbänder, Hecken, Zäune, Laternen.

Lage und Maße sind am amtlichen Luftbild (DOP20) abgelesen, das Aussehen an Ansichten (keine Bilder im Repo). Die Häuser dazu stehen in
waldstrasse_looks.py (Farben, Fenster). Geschätzt sind Höfe, Rückseiten und die Straße "Am Bahnhof". Namen fehlen absichtlich, die Praxis heißt
nur Praxis. Die beiden Inseln liegen etwas weiter am Rand als in echt, denn durch die Waldstraße läuft Fritz (ROUTE in web/fritz.js).

Alle Zahlen sind Meter östlich und südlich von ANCHOR, unabhängig von config.json.
"""
import numpy as np
from scipy import ndimage

from ground import PALETTE, field_from_mask, height_on
from landmarks import BOX, CONCRETE, GERANIUM, HEDGE, IVY, LEAF, OAK, ROD, ROSE, STEEL, VIOLET, inside
from market import dots, fill, planting
from market_houses import GLAZED, PALE, infill, railing, roof_at, skylight, trims, verge
from playground import DARK, RED, Spot, strip
from props import KIND, turn_along, turn_front
from sport import JOINT, PAVER, WHITE, band, to_map
from station import ANTHRACITE, dashes, lantern, lay, plate, post
from surface import MATERIALS
from waldstrasse_looks import DARK_PANES, WALD_PLINTHS, WALD_TRIMS

PLACE = "1671788"  # Waldstraße 19
SANDSTONE, COPING, PLASTER, IRONWORK = (212, 190, 156), (122, 112, 106), (186, 182, 174), (58, 56, 58)
KLINKER, SLATS, PINE = (160, 88, 72), (94, 78, 70), (196, 160, 118)

# Mitte der Fahrbahn vom Bahnübergang bis zur Einmündung am Ortsrand
CENTRE = [(163.0, 164.0), (175.3, 176.3), (199.3, 195.9), (247.3, 230.1), (271.2, 246.5), (305.8, 268.5), (350.0, 293.6)]
# Über die ganze Breite gepflasterte Stücke der Fahrbahn: Ecken im Nordwesten, Nordosten, Südosten, Südwesten. An den Straßenrand schneidet sie across() zu
BANDS = [[(196.4, 189.8), (213.4, 201.8), (208.8, 207.0), (192.0, 195.6)], [(225.6, 210.2), (231.8, 214.6), (228.6, 221.6), (221.4, 217.6)],
         [(283.8, 249.2), (290.4, 253.6), (286.2, 261.4), (279.4, 257.6)], [(335.0, 279.6), (341.0, 283.4), (336.6, 290.6), (330.6, 287.2)]]
# Vorplatz zwischen Fahrbahn und Friedhof, auf einer Höhe mit der Straße
PLAZA = [(190.4, 193.2), (200.0, 200.4), (210.0, 207.0), (221.4, 215.0), (223.4, 219.6), (217.6, 217.0), (211.4, 213.2), (207.6, 210.8), (204.6, 208.2), (201.6, 206.0), (198.6, 205.4), (197.2, 208.4),
         (194.1, 206.1), (195.4, 203.9), (195.0, 201.8), (192.4, 199.5), (189.6, 198.2), (187.2, 195.8)]
BAYS = [[(198.6, 200.4), (203.8, 204.0), (202.2, 206.2), (197.2, 202.6)], [(208.2, 207.2), (213.4, 210.8), (211.8, 213.0), (206.8, 209.6)], [(215.8, 212.6), (220.4, 215.8), (218.9, 217.9), (214.4, 214.9)]]
KERB = [(222.8, 219.0), (226.8, 221.2), (238.4, 228.8), (236.8, 231.2), (226.0, 223.8)]  # Pflasterstreifen vor Waldstraße 28, kein erhöhter Gehsteig
FLUSH = [(188.0, 190.5), (194.0, 191.5), (214.0, 206.5), (224.0, 214.5), (229.0, 218.0), (240.0, 225.5), (238.0, 233.0), (224.0, 226.0), (221.0, 221.0), (190.0, 202.0)]  # hier gibt es keinen Bordstein
# Gehsteig am Bahnübergang, den die amtlichen Daten hier nicht hergeben, und das Stück über das Gleis
WALKS = [[(163.0, 160.6), (163.4, 157.6), (165.2, 157.2), (172.4, 165.0), (179.0, 169.3), (175.8, 173.2), (170.0, 167.6)], [(185.6, 180.6), (187.9, 177.2), (189.6, 180.8), (193.4, 184.0), (190.6, 187.0)]]
OVER_TRACK = [(175.3, 173.8), (179.0, 169.3), (187.9, 177.2), (185.0, 181.3)]
# Wiese: Dreieck an der Einmündung, Böschung am Gleis, Streifen vor Mauer und Kirche. Die Böschung schneidet etwas von der Straße ab, die in den Daten zu breit ist
VERGE = [(178.0, 182.8), (183.6, 187.4), (190.2, 192.8), (187.0, 196.0), (183.0, 191.4), (177.6, 186.4)]
LAWNS = [VERGE, [(165.0, 155.6), (167.4, 153.2), (172.2, 150.2), (172.4, 162.6), (170.8, 163.0)], [(187.0, 196.2), (189.6, 198.6), (192.4, 199.9), (194.6, 201.8), (195.0, 203.8), (193.7, 205.6), (185.8, 199.4)],
         [(197.8, 208.4), (198.9, 205.9), (201.5, 206.5), (204.4, 208.6), (207.5, 211.3), (211.3, 213.7), (217.5, 217.5), (221.6, 220.0), (217.9, 225.0), (215.2, 221.6), (206.3, 214.8), (205.5, 214.5)]]
GATE_PATH = [(194.1, 206.1), (197.2, 208.4), (186.2, 221.8), (181.8, 226.0), (179.8, 223.8), (184.0, 219.4)]
# Inseln mit Steinkante in der Fahrbahn
ISLANDS = [[(225.3, 211.7), (226.5, 211.2), (229.6, 213.3), (228.7, 214.3)], [(286.8, 253.7), (287.6, 252.5), (290.3, 254.3), (289.6, 255.5)]]
SURGERY_BEDS = [[(309.8, 257.6), (311.2, 256.3), (315.4, 260.6), (314.2, 262.0)], [(317.2, 267.3), (320.2, 263.9), (321.4, 265.0), (318.4, 268.2)]]
DRIVE = [(313.4, 271.8), (312.4, 266.8), (316.0, 261.0), (318.8, 257.4), (319.4, 251.0), (323.2, 247.6), (326.2, 251.0), (322.0, 257.6), (320.2, 264.2), (317.0, 270.6)]
STALLS, APRON = [(304.6, 262.6), (309.4, 257.6), (314.4, 262.0), (312.8, 267.0), (313.0, 269.6), (306.2, 266.0)], [(314.2, 272.0), (321.0, 264.4), (327.4, 269.0), (323.0, 275.4)]
FRONT_13 = [(225.2, 208.0), (227.2, 208.8), (234.8, 214.2), (241.2, 218.6), (240.2, 220.4), (226.0, 210.8)]  # vor dem Zaun von Nr. 13
LANE_28 = [(221.8, 221.4), (226.4, 221.0), (226.4, 225.0), (219.4, 237.0), (214.6, 237.0)]  # Streifen neben Waldstraße 28
YARD_13, YARD_15 = [(234.4, 214.0), (240.0, 207.6), (246.6, 203.0), (250.4, 209.0), (247.6, 219.4), (245.4, 220.6)], [(270.6, 238.2), (274.8, 231.0), (281.6, 226.6), (286.0, 229.2), (279.0, 244.0)]
FORECOURT_36 = [(330.4, 289.0), (334.0, 291.2), (335.6, 297.0), (332.6, 295.4)]
PATH_34 = [(311.4, 275.4), (314.6, 277.4), (306.4, 290.6), (303.0, 290.6)]
BARN_YARD = [(186.0, 117.0), (193.6, 110.0), (204.0, 98.8), (207.0, 101.8), (196.0, 114.0), (190.4, 119.8)]  # Asphalt vor der Scheune am Bahnhof
FLOORS = [(GATE_PATH, "concrete"), (DRIVE, "brick"), (STALLS, "paver"), (APRON, "paver"), (YARD_13, "paver"), (FRONT_13, "paver"), (LANE_28, "paver"), (YARD_15, "paver"), (FORECOURT_36, "paver"), (PATH_34, "paver"), (BARN_YARD, "asphalt")]
WALK_GREY = [(158.5, 163), (160.5, 157), (165, 151), (171.5, 146), (175.8, 150.5), (200, 178), (232, 203), (262, 226), (300, 250), (357, 286), (354, 300), (300, 276), (284, 276), (268, 266), (250, 250), (222, 236), (214, 238), (222, 222), (186, 200), (170, 185), (160, 172)]  # graues Betonpflaster statt heller Platten

# ---- Hecken, Zäune, Mauern: Linienzüge am Rand der Grundstücke ----
HEDGES = [([(198.6, 187.9), (203.6, 191.8), (208.4, 196.2), (210.3, 197.8)], 1.45, 2), ([(212.9, 199.8), (214.6, 200.8), (219.0, 202.3), (223.4, 200.5), (227.4, 197.0), (232.0, 192.2)], 1.45, 2),  # Nr. 11, mit Gartentor
          ([(248.4, 223.2), (255.0, 227.6), (259.6, 230.9)], 1.55, 2), ([(234.9, 214.9), (241.0, 218.6), (244.6, 220.9)], 1.2, 1),  # Nr. 13
          ([(286.0, 248.3), (295.0, 254.0), (304.4, 259.8)], 1.5, 2), ([(324.9, 271.9), (335.0, 278.2), (345.0, 284.4), (353.6, 289.6)], 1.55, 2),  # an der Wiese, Praxis
          ([(151.8, 146.6), (153.8, 147.9), (156.0, 146.9), (158.6, 143.8), (160.6, 141.5)], 1.2, 1)]  # Nr. 9
MESHES = [[(285.2, 249.2), (295.0, 255.3), (304.6, 261.1)], [(323.6, 272.4), (335.0, 279.5), (345.0, 285.6), (354.0, 290.9)], [(272.0, 239.2), (274.2, 240.7)], [(278.2, 243.4), (281.0, 245.2)]]  # Stahlmatten
# Jägerzäune auf einem Mäuerchen: Punkte, Farbe des Sockels, Pfeiler
LATTICES = [([(275.6, 256.6), (279.0, 258.6), (284.4, 261.9), (290.4, 265.3)], KLINKER, True), ([(296.0, 268.6), (303.0, 272.5), (309.8, 276.2)], CONCRETE, False),
            ([(315.0, 279.2), (322.0, 283.3), (329.8, 288.0)], CONCRETE, True), ([(334.6, 291.0), (341.0, 294.6), (347.2, 298.0)], CONCRETE, True)]
RUBBLE = [[(178.5, 193.3), (185.8, 199.7), (193.5, 205.7)], [(197.8, 208.9), (205.3, 214.4)]]  # Bruchsteinmauer am Friedhof, dazwischen das Tor
RENDERED = [(178.5, 193.3), (172.7, 192.2), (168.5, 197.4), (160.2, 208.8), (153.0, 219.2)]  # der verputzte Teil im Westen
LAMPS = [((199.7, 190.6), (-0.55, 0.83)), ((236.4, 216.2), (-0.56, 0.83)), ((264.2, 235.0), (-0.54, 0.84)), ((291.2, 252.3), (-0.53, 0.85)), ((329.4, 275.5), (-0.53, 0.85)), ((351.4, 289.2), (-0.5, 0.86)), ((183.2, 188.2), (0.6, -0.8))]
SAPLINGS = [(199.6, 207.2, 5.2, 1.7), (192.7, 202.7, 3.9, 1.1)]  # Ost, Süd, Höhe, Kronenradius: im Oberflächenmodell zu klein
# Kante zwischen Fahrbahn und Vorplatz
SEAM = [(190.6, 193.5), (200.0, 200.6), (210.0, 207.2), (221.2, 215.2)]
PICKETS_22 = [(161.0, 168.6), (163.3, 172.2), (163.4, 176.4), (160.0, 180.6), (152.6, 187.4)]  # heller Lattenzaun
# Autos: Platz, Richtung (Ost, Süd), Ton
PARKED = [((201.9, 203.9), (-0.82, -0.57), 0.2), ((211.0, 210.9), (-0.82, -0.57), 0.66), ((202.0, 171.0), (0.45, -0.9), 0.92), ((205.0, 168.2), (0.45, -0.9), 0.7), ((258.0, 233.6), (-0.82, -0.57), 0.94), ((278.6, 247.4), (0.84, 0.54), 0.72),
          ((311.4, 262.8), (0.5, 0.87), 0.9), ((308.4, 260.9), (-0.74, 0.67), 0.3), ((198.6, 107.4), (-0.7, -0.7), 0.05), ((202.4, 103.0), (0.7, 0.7), 0.95), ((348.6, 289.9), (-0.84, -0.54), 0.96), ((283.6, 231.4), (0.55, -0.83), 0.8)]

reach = lambda half: [strip(a, b, half) for a, b in zip(CENTRE, CENTRE[1:])]
lines = lambda *groups: [strip(p, q, 1.3) for group in groups for points in group for p, q in zip(points, points[1:])]
# Hier steht nichts Erfundenes, auch keine Büsche: was es hier gibt, stellt area() hin
CLEAR = [*reach(6.6), PLAZA, KERB, OVER_TRACK, *WALKS, *LAWNS, GATE_PATH, DRIVE, STALLS, APRON, YARD_13, YARD_15, PATH_34, FORECOURT_36, BARN_YARD, *SURGERY_BEDS, [(196.4, 203.6), (204.0, 204.0), (204.0, 212.0), (196.4, 211.0)],
         *lines([h[0] for h in HEDGES], MESHES, [f[0] for f in LATTICES], RUBBLE, [RENDERED]), *(strip(p, q, 2.2) for p, q in zip(PICKETS_22, PICKETS_22[1:])), [(172.0, 146.6), (185.0, 136.0), (192.4, 143.4), (183.6, 156.6), (171.6, 164.0)], [(166.0, 142.0), (184.6, 123.6), (187.0, 125.6), (168.8, 144.4)]]


def here(w):
    """Gibt es die Waldstraße in diesen Daten?"""
    return any(h["id"] == PLACE for h in w["town"]["houses"])


def off_limits(w):
    """Abstand zu den Flächen, auf denen kein Stamm stehen darf."""
    if not here(w):
        return np.full(w["grid"].shape, 99.0, np.float32)
    return field_from_mask(fill(w, PLAZA, OVER_TRACK, *WALKS, GATE_PATH, APRON, STALLS, YARD_13), 0.5)


def carriageway(w, road):
    """Fahrbahn ohne die Inseln und ohne die Böschung am Gleis."""
    return np.maximum.reduce([road, -field_from_mask(fill(w, *ISLANDS), 0.5), -field_from_mask(fill(w, VERGE), 0.8)])


def streets(w, drawn):
    """Fahrbahn, Gehsteig und Beete, wie sie gezeichnet werden. drawn: das Ergebnis von market.streets."""
    if not here(w):
        return drawn
    road, beds = carriageway(w, drawn["road"]), field_from_mask(fill(w, *ISLANDS, *SURGERY_BEDS), 0.5)
    lawn, flush = field_from_mask(fill(w, VERGE), 0.8), field_from_mask(fill(w, PLAZA, KERB, OVER_TRACK, FLUSH, *ISLANDS), 0.8)
    walk = np.minimum(drawn["walk"], np.maximum(field_from_mask(fill(w, *WALKS), 0.8), 0.02 - road))
    return {**drawn, "road": road, "walk": np.maximum.reduce([walk, -flush, -lawn]), "bed": np.minimum(drawn["bed"], beds)}


def repaint(w, lots, materials):
    """Graues Pflaster an der Waldstraße, Höfe und Wiesen. lots und materials wie in station.repaint."""
    if not here(w):
        return lots, materials
    lots, materials = lay(w, lots, materials, FLOORS, fill(w, *LAWNS))
    materials[fill(w, WALK_GREY) & ((lots > 0) | (w["fields"]["walk"] < 0.6)) | fill(w, PLAZA, KERB, OVER_TRACK, *WALKS)] = MATERIALS.index("paver")
    trunks = dots(w, [t[:2] for t in w["trees"]], 0.7)
    seam = fill(w, FLUSH) & (w["fields"]["road"] < 0.8)
    w["paving"] = np.minimum(w["paving"], field_from_mask((fill(w, PLAZA, KERB) | seam) & ~w["built"] & ~trunks, 0.8))
    w["firm"] = w["firm"] | fill(w, PLAZA, KERB, OVER_TRACK, *WALKS) | seam  # kein Gras zwischen den Steinen
    lawn = fill(w, VERGE)  # liegt zum Teil auf der amtlichen Fahrbahn, deshalb nicht über lay()
    w["lawn"], w["base"][lawn] = w["lawn"] | lawn, PALETTE["lawn"]
    w["paving"] = np.maximum(w["paving"], -field_from_mask(lawn, 0.8))
    return lots, materials


def across(w, road, ring):
    """Schneidet ein Pflasterband in schmale Streifen quer zur Straße, die genau bis zum Rand der Fahrbahn reichen."""
    a, b, c, d = (np.array(p) for p in ring)
    t, far, cuts = np.linspace(0, 1, 121)[:, None], max(2, round(np.linalg.norm(b - a) / 0.6)), []
    for s in np.linspace(0, 1, far + 1):
        line = (a + (b - a) * s) * (1 - t) + (d + (c - d) * s) * t
        off = road[w["grid"].cell(*to_map(line).T)] > 0.05
        north, south = np.flatnonzero(off[:61]), np.flatnonzero(off[60:])
        cuts.append((line[north[-1] if len(north) else 0], line[60 + south[0] if len(south) else 120]))
    return [(PAVER, np.array([p, r, s, q])) for (p, q), (r, s) in zip(cuts, cuts[1:])]


def south_edge(w, road):
    """Südlicher Rand der Fahrbahn als Linienzüge, unterbrochen an den Einmündungen."""
    grid, out, run = w["grid"], [], []
    for (a, b) in zip(CENTRE[1:], CENTRE[2:]):
        a, b = np.array(a), np.array(b)
        way = (b - a) / np.linalg.norm(b - a)
        side = np.array([-way[1], way[0]])
        for t in np.arange(0, np.linalg.norm(b - a), 2.0):
            steps = a + way * t + side * np.arange(1.5, 5.4, 0.1)[:, None]
            e, n = to_map(steps).T
            off = np.flatnonzero(road[grid.cell(e, n)] > 0)
            if len(off) and not inside((a + way * t + side * 3)[None], FLUSH)[0]:
                run.append(steps[off[0]] - side * 0.16)
            elif run:
                out, run = [*out, run], []
    return [ndimage.gaussian_filter1d(np.array(run), 1.6, axis=0, mode="nearest") for run in [*out, run] if len(run) > 3]


def markings(w):
    """Was auf den Boden gezeichnet wird: Pflasterbänder, Zeilerrinnen, Haltelinien und der Weg über das Gleis."""
    if not here(w):
        return []
    line = lambda tone, width, *points: [(tone, band(np.array(a, float), np.array(b, float), width)) for a, b in zip(points, points[1:])]
    road = carriageway(w, w["fields"]["road"])
    out = [(PAVER, OVER_TRACK), *(strip for ring in BANDS for strip in across(w, road, ring))]
    for run in south_edge(w, road):
        for a, b in zip(run, run[1:]):
            if np.hypot(*(b - a)) < 3.2:
                out += line(PAVER, 0.32, a, b)
    for ring in BAYS:
        out += line(JOINT, 0.13, *ring, ring[0])
    south = np.array([-0.95, 1.4])  # bis hierher reicht die amtliche Fahrbahn höchstens in den Vorplatz
    out += [(PAVER, np.array([a, b, b + south, a + south])) for a, b in zip(np.array(SEAM), np.array(SEAM[1:]))] + line(JOINT, 0.16, *SEAM)
    # Bahnübergang: Entwässerungsrinnen quer, Haltelinien, Strichlinie, weiße Ränder am Gehsteig
    for a, b in (((171.5, 177.4), (177.4, 171.7)), ((178.8, 182.9), (184.1, 178.0))):
        out += line(PAVER, 0.5, a, b) + line(JOINT, 0.14, a, b)
    out += line(WHITE, 0.55, (163.7, 168.3), (165.6, 166.5)) + line(WHITE, 0.55, (182.6, 182.9), (184.9, 180.8))
    out += line(WHITE, 0.14, (176.6, 172.5), (186.2, 180.0)) + line(WHITE, 0.14, (178.9, 169.8), (187.6, 177.5))
    out += dashes([(167.2, 168.4), (173.6, 174.2)], 2.6, 1.6, 0.14) + dashes([(183.0, 182.4), (194.0, 191.6)], 2.6, 1.9, 0.14) + dashes([(163.4, 149.4), (171.5, 145.0), (176.8, 140.2)], 2.2, 1.9, 0.14)
    return out


def rows_of(w, points, kind, high, tone, lift=0.0, step=2.0):
    """Hecke oder Jägerzaun entlang eines Linienzugs als Zeilen für props.bin."""
    rows = []
    for p, q in zip(points, points[1:]):
        p, q = to_map(p), to_map(q)
        ends = p + (q - p) * np.linspace(0, 1, max(1, round(np.linalg.norm(q - p) / step)) + 1)[:, None]
        h = height_on(w["surface"], w["bbox"], *ends.T)
        for a, b, ha, hb in zip(ends, ends[1:], h, h[1:]):
            rows.append([*(a + b) / 2, (ha + hb) / 2 + lift, KIND[kind], turn_along(b - a), np.linalg.norm(b - a), high, hb - ha, tone])
    return rows


def parked(w):
    """Autos, Hecken und Jägerzäune als Zeilen für props.bin, wie in station.parked."""
    rows = []
    for spot, way, tone in PARKED if here(w) else []:
        e, n = to_map(spot)
        rows.append([e, n, float(height_on(w["surface"], w["bbox"], e, n)), KIND["car"], turn_front(np.array(way) * (1, -1)), 1.0, 1.0, 0.0, tone])
    for i, (points, high, deep) in enumerate(HEDGES if here(w) else []):
        for k in range(deep):  # dicke Hecken bestehen aus zwei Reihen
            shift = np.array([0.17, -0.25]) * (2 * k - (deep - 1))
            rows += rows_of(w, [tuple(np.array(p) + shift) for p in points], "hedge", high * (1 + 0.03 * k), (0.1 + 0.34 * ((i + k) % 3)))
    for points, _, _ in LATTICES if here(w) else []:
        rows += rows_of(w, points, "lattice", 0.95, 0.2, 0.3)
    return np.array(rows, float).reshape(-1, 9)


# ---- Ausstattung ----

def split(p, q, step):
    """Teilt eine Strecke in gleiche Stücke."""
    p, q = np.array(p, float), np.array(q, float)
    marks = p + (q - p) * np.linspace(0, 1, max(1, round(np.linalg.norm(q - p) / step)) + 1)[:, None]
    return list(zip(marks, marks[1:]))


def mesh(k, points, high=1.15, color=(92, 100, 104)):
    """Zaun aus Stahlmatten."""
    for p, q in zip(points, points[1:]):
        for a, b in split(p, q, 2.5):
            k.block(*a, (0.07, high + 0.08, 0.07), color, 0, -0.05)
            for z in (0.1, high * 0.37, high * 0.68, high - 0.03):
                k.bar(a, b, z, z + 0.03, 0.03, color)
            for t in (np.arange(9) + 0.5) / 9:
                k.block(*(a + (b - a) * t), (0.018, high, 0.018), color, 0, 0.04)
        k.block(*q, (0.07, high + 0.08, 0.07), color, 0, -0.05)
        k.solid(p, q, 0.1)


def cross_sign(k, spot, turn):
    """Andreaskreuz an einem Mast."""
    s = Spot(k, spot, turn)
    post(k, *spot, 2.95, 0.08, STEEL)
    for lean in (-1, 1):
        s.beam((-0.5, 2.55 - 0.36 * lean, 0.07), (0.5, 2.55 + 0.36 * lean, 0.07), 0.03, (250, 248, 242), 0.17)
        for end in (-1, 1):
            s.beam((end * 0.34, 2.55 + end * 0.245 * lean, 0.09), (end * 0.5, 2.55 + end * 0.36 * lean, 0.09), 0.03, RED, 0.17)


def level_crossing(k):
    """Bahnübergang ohne Schranken: Andreaskreuze, Platten zwischen den Schienen, Tempo 10, alter Telegrafenmast."""
    a, b = np.array([174.2, 180.6]), np.array([183.4, 172.3])
    side = np.array([b[1] - a[1], a[0] - b[0]]) / np.linalg.norm(b - a)
    for p, q in split(a, b, 1.6):
        k.bar(p, q, -0.1, 0.075, 1.2, (112, 108, 110), 0.05)
        for s in (-1, 1):
            k.bar(p + side * s * 1.08, q + side * s * 1.08, -0.1, 0.06, 0.62, (128, 124, 124), 0.05)
    west, east = -2.42, 0.72  # Blick zum ankommenden Verkehr: nach Nordwesten, nach Südosten
    for spot, turn in (((171.4, 179.6), west), ((179.8, 167.9), west), ((189.4, 177.0), east), ((179.2, 185.6), east)):
        cross_sign(k, spot, turn)
    for spot, turn in (((162.0, 169.6), west), ((188.2, 191.9), east), ((231.4, 212.7), 0.97), ((231.0, 225.2), 0.97)):
        post(k, *spot, 2.5, 0.07, STEEL)
        plate(k, "limit", "10", spot, turn, 2.2, 0.6, 0.6, False, None)
        k.put(ROD, spot[0] + np.sin(turn) * 0.045, k.soil(*spot) + 2.2, spot[1] + np.cos(turn) * 0.045, (0.58, 0.02, 0.58), (168, 170, 172), turn + np.pi / 2, np.pi / 2)  # Rückseite
    for spot, turn in (((232.6, 213.6), 0.97), ((232.4, 226.2), 0.97)):  # Bake vor dem Übergang
        post(k, *spot, 1.1, 0.07, STEEL)
        plate(k, "bake", "3", spot, turn, 0.75, 0.32, 1.0, False, PALE)
    x, z = 176.4, 188.6
    k.put(ROD, x, k.soil(x, z) + 4.0, z, (0.24, 8.4, 0.24), (118, 96, 80), 0, 0.02)
    for h in (7.4, 6.9):
        k.put(BOX, x, k.soil(x, z) + h, z, (1.5, 0.1, 0.1), (104, 84, 70), 0.83)
        for u in (-0.62, -0.3, 0.3, 0.62):
            k.put(ROD, x + u * np.cos(0.83), k.soil(x, z) + h + 0.13, z - u * np.sin(0.83), (0.08, 0.16, 0.08), PALE)
    k.solids.append([x, z, 0.2])
    k.block(174.6, 186.4, (0.9, 1.1, 0.5), (214, 214, 206), 0.83, -0.1)
    k.solids.append([174.6, 186.4, 0.45])


def churchyard(k):
    """Friedhofsmauer aus Bruchstein mit Abdeckplatten, im Westen verputzt, dazu das Tor mit Steinpfeilern und der Vorplatz."""
    for points in RUBBLE:
        k.stones(points, 1.42, 0.4, SANDSTONE)
        for p, q in zip(points, points[1:]):
            for a, b in split(p, q, 1.5):
                k.bar(a, b, 1.42, 1.51, 0.52, COPING, 0.05)
    for p, q in zip(RENDERED, RENDERED[1:]):
        for a, b in split(p, q, 3.0):
            k.bar(a, b, -0.3, 1.45, 0.3, PLASTER, 0.02)
            k.bar(a, b, 1.45, 1.53, 0.42, COPING, 0.03)
        k.solid(p, q, 0.22)
    a, b = np.array([193.9, 206.0]), np.array([197.4, 208.6])
    turn = float(np.arctan2(a[1] - b[1], b[0] - a[0]))
    for x, z in (a, b):
        k.block(x, z, (0.62, 2.45, 0.62), (230, 216, 192), turn, -0.2, jitter=0.03)
        k.block(x, z, (0.8, 0.13, 0.8), (206, 192, 168), turn, 2.25)
        k.block(x, z, (0.5, 0.22, 0.5), (230, 216, 192), turn, 2.38)
        k.solids.append([float(x), float(z), 0.42])
    for (x, z), t in ((a, turn - 1.9), (b, turn + np.pi + 1.9)):  # die beiden Flügel stehen offen
        s = Spot(k, (float(x), float(z)), t)
        for y in (0.25, 1.1, 1.75):
            s.box(0.3, 1.75, y, y + 0.05, -0.02, 0.02, IRONWORK)
        for i, u in enumerate(np.linspace(0.32, 1.73, 12)):
            s.box(u - 0.014, u + 0.014, 0.12, 1.86 + 0.16 * np.sin(np.pi * i / 11), -0.014, 0.014, IRONWORK)
        s.solid((0.4, 0), (1.7, 0), 0.1)
    s = Spot(k, (200.6, 208.9), np.pi - 0.65)  # Aushang, daneben ein Poller mit Leuchte
    for u in (-0.55, 0.55):
        s.box(u - 0.04, u + 0.04, -0.2, 1.9, -0.04, 0.04, DARK)
    s.box(-0.62, 0.62, 0.95, 1.85, -0.06, 0.06, DARK)
    s.box(-0.54, 0.54, 1.02, 1.78, 0.06, 0.07, (236, 234, 224))
    for u, y, w, h in ((-0.27, 1.4, 0.36, 0.3), (0.2, 1.35, 0.4, 0.38), (-0.2, 1.08, 0.5, 0.2)):
        s.box(u - w / 2, u + w / 2, y, y + h, 0.07, 0.075, (252, 250, 244))
    s.solid((-0.5, 0), (0.5, 0), 0.12)
    for x, z in ((192.0, 203.2), (212.6, 216.6)):
        k.block(x, z, (0.16, 0.85, 0.16), ANTHRACITE, 0, 0, ROD)
        k.block(x, z, (0.17, 0.14, 0.17), (255, 244, 210), 0, 0.82, ROD)
        k.solids.append([x, z, 0.15])
    for x, z in ((193.2, 200.4), (202.6, 207.9), (189.4, 195.6)):  # Bänke: Betonblock mit dunkler Holzauflage
        s = Spot(k, (x, z), -0.65)
        s.box(-1.35, 1.35, -0.1, 0.4, -0.26, 0.26, (214, 208, 198), 0.02)
        for v in (-0.17, 0, 0.17):
            s.box(-1.3, 1.3, 0.4, 0.46, v - 0.07, v + 0.07, (98, 72, 58), 0.05)
        s.solid((-1.2, 0), (1.2, 0), 0.3)
    stand = Spot(k, (187.9, 197.1), -0.65)  # Fahrradständer als Spirale
    t = np.linspace(0, 5 * 2 * np.pi, 41)
    for a, b in zip(t, t[1:]):
        point = lambda v: (-0.95 + 1.9 * v / t[-1], 0.38 + 0.36 * np.cos(v), 0.3 * np.sin(v))
        stand.beam(point(a), point(b), 0.05, STEEL)
    stand.solid((-0.8, 0), (0.8, 0), 0.25)
    for x, z in ((186.6, 198.0), (199.6, 207.2), (192.7, 202.7)):  # Pfähle an den jungen Bäumen
        for dx, dz in ((-0.5, -0.35), (0.5, 0.35)):
            k.block(x + dx, z + dz, (0.09, 1.7, 0.09), PINE, 0, -0.1, ROD)
        k.bar((x - 0.5, z - 0.35), (x + 0.5, z + 0.35), 1.35, 1.42, 0.05, PINE)


def pane(wall, u, z, w, h, count, shade, frame=(74, 78, 84)):
    """Fenster mit dunklem Rahmen, shade: wie weit der Rollladen unten ist."""
    wall.box(u - w / 2, u + w / 2, z, z + h, 0, 0.045, frame)
    wide = (w - 0.07) / count
    for i in range(count):
        a = u - w / 2 + 0.07 + i * wide
        wall.box(a, a + wide - 0.07, z + 0.07, z + h - 0.07, 0.045, 0.06, GLAZED)
    if shade:
        wall.box(u - w / 2 + 0.04, u + w / 2 - 0.04, z + h * (1 - shade), z + h - 0.03, 0.06, 0.075, (104, 110, 118))
    wall.box(u - w / 2 - 0.05, u + w / 2 + 0.05, z - 0.06, z, 0, 0.12, (206, 204, 200))


def long_dormer(wall, u, back, w, h, tone, roof, count, shutter=(226, 218, 204), deep=2.6):
    """Breite Schleppgaube mit mehreren Fenstern nebeneinander, die Rollläden halb unten."""
    low = roof_at(wall, u, back)
    if not np.isfinite(low):
        return
    wall.box(u - w / 2, u + w / 2, low - 0.6, low + h, -back - deep, -back, tone)
    wide = w / count
    for i in range(count):
        c = u - w / 2 + wide * (i + 0.5)
        for grow, out, color, top in ((0.36, 0.03, PALE, 0.16), (0.3, 0.05, GLAZED, 0.22), (0.3, 0.07, shutter, 0.22)):
            base = low + 0.3 if color != shutter else low + h * 0.62
            wall.box(c - wide * grow, c + wide * grow, base + (0.06 if color == GLAZED else 0), low + h - top, -back, -back + out, color)
    wall.slab(u - w / 2 - 0.18, u + w / 2 + 0.18, (-back - deep, low + h + 0.62), (-back + 0.26, low + h + 0.02), 0.1, roof)


def houses_west(k):
    """Vor dem Gleis: Waldstraße 9, 18, 20, 22, das weiße Eckhaus und Am Bahnhof 1."""
    nine = k.wall("1671672", 136.6, 8.71)
    for u in (1.6, 4.1, 6.5):
        nine.surround(u, 3.8, 1.15, 1.3, (246, 246, 244), 0.07)
    x, z = 161.0, 140.6  # Carport aus Stahl und Glas mit Blumenampeln
    port = Spot(k, (x - 1.0, z - 1.8), -0.82 + np.pi)
    for u in (-1.5, 1.5):
        for v in (-2.3, 2.3):
            port.box(u - 0.05, u + 0.05, -0.2, 2.35, v - 0.05, v + 0.05, STEEL)
            port.solid((u, v), (u, v), 0.1)
        port.box(u - 0.05, u + 0.05, 2.35, 2.45, -2.4, 2.4, STEEL)
    port.box(-1.7, 1.7, 2.45, 2.5, -2.55, 2.55, (176, 204, 208))
    for u in (-1.3, 0, 1.3):
        port.box(u - 0.22, u + 0.22, 1.85, 2.15, 2.25, 2.65, HEDGE, 0.06, LEAF)
        for du, dy in ((-0.1, 1.95), (0.1, 2.02), (0, 1.84)):
            port.box(u + du - 0.1, u + du + 0.1, dy - 0.08, dy + 0.08, 2.55, 2.72, (236, 130, 168), 0.05, LEAF)
    # Nr. 22: Efeu am Giebel, braune Schleppgaube, Zaun zum Gleis, Linde
    street, gable = k.wall("1671836", 43.5), k.wall("1671836", 133.6)
    gable.vine(0.1, 1.2, 0.2, 4.6, IVY, 0.5)
    gable.vine(7.9, 9.0, 0.2, 4.4, IVY, 0.5)
    gable.vine(2.3, 6.8, 5.4, 6.1, IVY, 0.5, 0.9)
    long_dormer(street, 7.3, 1.1, 5.2, 1.45, (128, 92, 74), (176, 78, 62), 3, (226, 160, 142))
    street.steps(7.4, 1.6, 0.35, 2)
    k.fence(PICKETS_22, PINE, 1.1, gap=0.17)
    # Nr. 20: drei Dachfenster, Bank und Blumenbeet. Nr. 18 liegt etwas zurück
    white = k.wall("1671835", 46.8)
    for u in (2.6, 5.9, 9.2):
        skylight(white, u, 1.7)
    white.steps(7.2, 1.7, 0.25, 2)
    white.bed(0.3, 6.1, 0.9, [GERANIUM, (246, 206, 84), None, GERANIUM, (246, 206, 84)], 0.55)
    s = Spot(k, white.at(9.9, 0.55), white.turn)
    s.box(-0.7, 0.7, 0.4, 0.46, -0.2, 0.22, OAK)
    s.box(-0.7, 0.7, 0.6, 0.86, -0.24, -0.18, OAK)
    for u in (-0.6, 0.6):
        s.box(u - 0.04, u + 0.04, -0.1, 0.6, -0.2, 0.16, DARK)
    s.solid((-0.6, 0), (0.6, 0), 0.25)
    # Eckhaus: Pergola mit Solardach, Sichtschutz aus dunklen Streifen, große Fichte
    side = k.wall("7427582", 222.7)
    verge(side, (78, 82, 88), 0.2)
    for u in (0.3, 4.1, 7.9):
        side.box(u - 0.07, u + 0.07, -0.3, 2.55, 2.9, 3.04, ANTHRACITE)
        side.box(u - 0.05, u + 0.05, 2.5, 2.62, 0, 3.1, ANTHRACITE)
        k.solids.append([*side.at(u, 2.97), 0.12])
    side.slab(0.1, 8.1, (0.0, 2.86), (3.2, 2.6), 0.07, (44, 52, 74))
    for o in (0.8, 1.6, 2.4):
        side.slab(0.15, 8.05, (o - 0.02, 2.86 - o * 0.08 + 0.045), (o + 0.02, 2.86 - o * 0.08 + 0.042), 0.02, (150, 158, 172))
    for points in ([(172.4, 163.2), (172.2, 152.0), (173.0, 149.6), (176.2, 146.4)], [(176.2, 146.4), (178.6, 143.8)]):
        for p, q in zip(points, points[1:]):
            for a, b in split(p, q, 2.4):
                k.block(*a, (0.09, 1.9, 0.09), (70, 74, 80), 0, -0.1)
                for i in range(6):
                    k.bar(a, b, 0.05 + i * 0.29, 0.325 + i * 0.29, 0.035, (84, 88, 96) if i % 2 else (98, 103, 111))
            k.solid(p, q, 0.12)
        k.block(*points[-1], (0.09, 1.9, 0.09), (70, 74, 80), 0, -0.1)
    # Am Bahnhof 1: Balkon auf Pfosten, Zaun zur Straße, Brennholz
    loggia = k.wall("1671674", 43.4, 5.99)
    loggia.box(0.9, 4.5, 3.15, 3.35, 0, 1.5, (222, 212, 196))
    railing(loggia, 1.0, 4.4, 3.35, 1.45, 0.95, (150, 110, 84))
    for u in (1.0, 4.4):
        loggia.box(u - 0.08, u + 0.08, -0.2, 3.15, 1.3, 1.46, PALE)
        k.solids.append([*loggia.at(u, 1.38), 0.14])
    k.fence([(167.9, 142.0), (175.9, 133.8), (184.9, 124.6)], (126, 90, 68), 1.25, 0.2)
    k.block(167.7, 142.2, (0.34, 1.45, 0.34), PALE, 0.8, -0.1)
    k.solids.append([167.7, 142.2, 0.25])


def houses_north(k):
    """Nordseite: Waldstraße 11 mit Gartentor und überdachter Terrasse, 13 mit Gaube und Carport, 15 mit Vorgarten, Gewächshaus."""
    dark = (56, 52, 52)
    for width in (7.01, 7.09):
        gable = k.wall("1671831", 223.5, width)
        verge(gable, dark, 0.24, out=0.1)
    terrace = k.wall("1671831", 223.3, 5.11)
    for u in (0.15, 2.5, 4.9):
        terrace.box(u - 0.07, u + 0.07, -0.2, 2.5, 2.1, 2.24, OAK)
        k.solids.append([*terrace.at(u, 2.17), 0.12])
    terrace.slab(0, 5.1, (0, 2.95), (2.45, 2.55), 0.1, (150, 104, 76))
    terrace.box(0, 5.1, -0.1, 0.12, 0, 2.4, (166, 122, 88))
    railing(terrace, 0.15, 4.9, 0.1, 2.17, 0.9, OAK, False)
    a, b = np.array([210.6, 198.1]), np.array([212.6, 199.6])  # Gartentor zwischen Natursteinpfeilern
    turn = float(np.arctan2(a[1] - b[1], b[0] - a[0]))
    for x, z in (a, b):
        for i in range(5):
            k.block(x, z, (0.46, 0.27, 0.46), (196, 180, 152), turn, i * 0.28 - 0.1, jitter=0.09)
        k.solids.append([float(x), float(z), 0.3])
    k.block(*b, (0.4, 0.26, 0.4), (190, 110, 78), turn, 1.3)
    k.bush(*b, 0.55, HEDGE, 1.5, GERANIUM)
    k.block(a[0] - 0.1, a[1] + 0.32, (0.36, 0.34, 0.16), (64, 104, 164), turn, 0.8)
    way = (b - a) / np.linalg.norm(b - a)
    p, q = a + way * 0.28, b - way * 0.28
    for y in (0.15, 1.05):
        k.bar(p, q, y, y + 0.05, 0.04, STEEL)
    for t in np.linspace(0.04, 0.96, 12):
        k.block(*(p + (q - p) * t), (0.022, 1.0, 0.022), STEEL, 0, 0.12)
    k.solid(p, q, 0.12)
    for points in ([(198.2, 188.6), (203.2, 192.5), (208.0, 196.9), (210.2, 198.6)], [(213.0, 200.7), (214.4, 201.6), (219.0, 203.2), (223.8, 201.3)]):
        for p, q in zip(points, points[1:]):  # niedrige Steinkante vor der Hecke
            for a, b in split(p, q, 1.1):
                k.bar(a, b, -0.2, 0.26, 0.2, (190, 176, 154), 0.07)
    x, z = 201.9, 186.9  # Blutpflaume
    k.put(ROD, x, k.soil(x, z) + 1.0, z, (0.2, 2.2, 0.2), (96, 74, 66))
    k.crown(x, 3.2, z, 4.1, (112, 58, 66))
    k.solids.append([x, z, 0.22])
    if "1671826" not in k.houses or "1672234" not in k.houses:
        return
    # Nr. 13: braune Gaube, Tür mit Bogendach und Stufen, dunkler Zaun auf einem Mäuerchen mit Waschbetonpfeilern, Carport
    yard, green = k.wall("1671826", 135.6), (58, 96, 70)
    long_dormer(yard, 4.5, 0.9, 5.6, 1.35, (120, 86, 70), (196, 86, 64), 4)
    yard.steps(7.3, 1.9, 0.15, 2, color=(206, 190, 166))
    t = np.linspace(0, np.pi, 8)
    for a, b in zip(t, t[1:]):
        yard.beam(7.3 - 0.95 * np.cos(a), 2.45 + 0.42 * np.sin(a), 7.3 - 0.95 * np.cos(b), 2.45 + 0.42 * np.sin(b), 0.07, green, 0, 0.95)
    for u, bloom in ((6.0, GERANIUM), (8.6, ROSE)):
        k.block(*yard.at(u, 0.7), (0.45, 0.42, 0.45), (190, 110, 78), yard.turn)
        k.bush(*yard.at(u, 0.7), 0.7, HEDGE, 0.36, bloom)
        k.solids.append([*yard.at(u, 0.7), 0.3])
    k.fence([(225.9, 205.0), (226.4, 209.0), (229.8, 211.6), (233.6, 214.2)], SLATS, 1.25, 0.4, gap=0.17, wide=0.11)
    for x, z in ((225.9, 205.0), (226.4, 209.0), (229.8, 211.6), (233.6, 214.2), (236.8, 216.0)):
        k.block(x, z, (0.34, 1.45, 0.34), (198, 188, 172), 0.6, -0.1, jitter=0.03)
        k.block(x, z, (0.42, 0.07, 0.42), (168, 160, 150), 0.6, 1.35)
        k.solids.append([x, z, 0.24])
    port = Spot(k, (243.4, 215.6), -0.58)
    for u in (-3.4, 0, 3.4):
        for v in (-2.5, 2.5):
            port.box(u - 0.08, u + 0.08, -0.4, 2.45, v - 0.08, v + 0.08, (150, 108, 78))
            port.solid((u, v), (u, v), 0.14)
    for v in (-2.5, 2.5):
        port.box(-3.8, 3.8, 2.4, 2.58, v - 0.07, v + 0.07, (150, 108, 78))
    port.box(-4.0, 4.0, 2.58, 2.66, -3.0, 3.0, (226, 224, 216))
    port.box(-4.02, 4.02, 2.5, 2.7, 2.98, 3.04, (150, 108, 78))
    # Nr. 15: Efeu, blühender Vorgarten ohne Zaun
    front, west = k.wall("1671800", 214.2), k.wall("1671800", 304.8, 8.11)
    front.vine(0.1, 1.2, 0.2, 2.9, IVY, 0.5)
    front.vine(7.4, 8.5, 0.2, 2.9, IVY, 0.5)
    west.vine(6.8, 8.0, 0.2, 3.4, IVY, 0.5)
    tones = [(232, 150, 180), None, (150, 160, 226), (246, 240, 240), None, ROSE, VIOLET]
    for i in range(20):
        u, o = 0.3 + (i % 10) * 0.9, 1.0 + 1.05 * (i // 10)
        k.bush(*front.at(u, o), 0.72 + 0.3 * k.random.random(), HEDGE, 0, tones[i % 7])
    k.solid(front.at(0.3, 1.1), front.at(8.3, 1.1), 0.35)
    # Gewächshaus: Glas mit weißen Sprossen
    for name, heads in (("8600078", (125.4, 305.4)),):
        for heading in heads:
            glass = k.wall(name, heading)
            glass.slab(0, glass.width, (-1.84, 2.62), (0.1, 1.14), 0.05, (176, 202, 204))
            for u in np.linspace(0.05, glass.width - 0.05, 15):
                glass.box(u - 0.03, u + 0.03, 0, 1.15, 0, 0.04, PALE)
                glass.slab(u - 0.03, u + 0.03, (-1.84, 2.66), (0.1, 1.18), 0.04, PALE)
            glass.box(0, glass.width, -0.1, 0.25, 0, 0.06, (196, 190, 180))


def houses_south(k):
    """Südseite: Waldstraße 32 mit Gaube und Blaufichten, 34 mit Holzgeschoss, 36."""
    front = k.wall("1671844", 26.1)
    front.steps(7.6, 1.6, 0.2, 1)
    for x, z, high in ((273.9, 262.6, 4.6), (291.6, 269.4, 5.2)):  # Blaufichten
        for i in range(5):
            s = (2.5 - i * 0.46) * high / 5
            k.put(LEAF, x, k.soil(x, z) + 0.7 + i * high / 5.6, z, (s, high / 3.4, s), (108, 142, 138), i * 1.1, jitter=0.07)
        k.solids.append([x, z, 0.5])
    for heading, width in ((30.6, 99), (300.4, 99), (120.5, 99), (210.9, 99)):  # Nr. 34: Obergeschoss aus dunklem Holz
        wall = k.wall("1671846", heading)
        infill(wall, 0, wall.width, 2.95, (104, 74, 58), 0.02, 0.5)
        wall.box(-0.03, wall.width + 0.03, 2.86, 2.98, 0, 0.07, (84, 60, 50))
        for u in np.arange(0.25, wall.width, 0.5):
            wall.box(u - 0.02, u + 0.02, 2.98, wall.top(min(max(u, 0.05), wall.width - 0.05)) - 0.12, 0, 0.032, (84, 60, 50))
    wall = k.wall("1671846", 30.6)
    for u, back in ((6.8, 3.2), (11.9, 2.6)):  # zwei Satellitenschüsseln
        low = roof_at(wall, u, back)
        if np.isfinite(low):
            wall.box(u - 0.03, u + 0.03, low, low + 0.95, -back - 0.03, -back + 0.03, STEEL)
            x, z = wall.at(u, -back + 0.1)
            k.put(ROD, x, wall.floor + low + 0.95, z, (0.8, 0.06, 0.8), (214, 212, 208), wall.turn + np.pi / 2, 1.25)
    wall.steps(9.6, 1.9, 0.15, 1)
    for x, z in ((311.1, 276.9), (313.9, 278.6)):  # Betonpfosten am Holztor von Nr. 34, Steinpfeiler bei 36
        k.block(x, z, (0.28, 1.4, 0.28), CONCRETE, 0.55, -0.1)
        k.solids.append([x, z, 0.2])
    for x, z in ((330.2, 288.3), (334.3, 290.8)):
        for i in range(5):
            k.block(x, z, (0.42, 0.27, 0.42), (204, 184, 150), 0.55, i * 0.28 - 0.1, jitter=0.08)
        k.solids.append([x, z, 0.28])
    k.block(347.9, 298.6, (1.1, 1.15, 0.4), (176, 178, 174), -0.5, -0.05)  # Verteilerkasten
    k.solid((347.5, 298.4), (348.3, 298.9), 0.25)


def surgery(k):
    """Praxis: Garage, Beete mit Kugelsträuchern, Schild, Edelstahlkamin, ein Kugelbäumchen an der Einfahrt."""
    for ring in SURGERY_BEDS:
        planting(k, ring, 7, (None, None, (246, 226, 232)), 0.85, 0.85)
    x, z = 318.2, 266.9
    for u in (-0.62, 0.62):
        post(k, x + u * 0.8, z + u * 0.6, 1.85, 0.07, STEEL)
    turn = -0.64
    for flip in (0, np.pi):
        k.signs.append(["surgery", "Praxis", x + np.sin(turn + flip) * 0.05, k.soil(x, z) + 1.42, z + np.cos(turn + flip) * 0.05, turn + flip, 1.5, 0.78])
    k.put(BOX, x, k.soil(x, z) + 1.42, z, (1.48, 0.76, 0.05), PALE, turn)
    x, z = 320.0, 265.2
    k.put(ROD, x, k.soil(x, z) + 0.95, z, (0.09, 1.9, 0.09), OAK)
    k.crown(x, 2.25, z, 1.25, (104, 148, 78))
    k.solids.append([x, z, 0.2])
    east = k.wall("1671788", 87)
    east.rod(5.2, 0.22, 0.2, 9.3, 0.24, (204, 208, 210))
    east.rod(5.2, 0.22, 9.3, 9.42, 0.36, (184, 188, 190))
    gate = k.wall("1672195", 222.5)
    gate.surround(3.75, 0.03, 5.2, 2.25, (254, 236, 196), 0.14)
    for p, q in split((323.6, 272.5), (354.0, 290.9), 3.0):  # niedriger Betonbord unter dem Zaun
        k.bar(p, q, -0.2, 0.14, 0.14, CONCRETE, 0.03)


def barn(k):
    """Die große graue Holzscheune am Ende: Bretterschalung, Ortgang und Holzstapel vor dem Giebel."""
    for heading in (296.4, 207, 116.7):
        wall = k.wall("1672193", heading)
        for u in np.arange(0.3, wall.width, 0.42):
            high = wall.top(min(max(u, 0.05), wall.width - 0.05)) - 0.12
            wall.box(u - 0.04, u + 0.04, 0, high, 0, 0.03, (150, 142, 134), 0.1)
        wall.box(0, wall.width, -0.3, 0.5, 0, 0.06, (184, 176, 164))
    gable = k.wall("1672193", 296.4)
    verge(gable, (122, 112, 104), 0.24, out=0.1)
    for u0, u1 in ((0.4, 3.4), (8.7, 11.6)):
        gable.box(u0, u1, -0.1, 1.35, 0.15, 1.05, (112, 84, 66))
        for i in range(int((u1 - u0) / 0.27)):
            for j in range(5):
                gable.box(u0 + i * 0.27 + 0.02, u0 + i * 0.27 + 0.24, 0.02 + j * 0.27, 0.26 + j * 0.27, 1.0, 1.1, k.random.choice([(222, 184, 134), (206, 164, 114), (180, 136, 96)]), 0.06)
        k.solid(gable.at(u0, 0.6), gable.at(u1, 0.6), 0.5)


def details(k):
    """Dunkle Fenster, Faschen und Sockel an allen Häusern."""
    for (name, *which), items in DARK_PANES.items():
        wall = k.wall(name, *which)
        for item in items:
            pane(wall, *item)
    trims(k, WALD_TRIMS, WALD_PLINTHS)


def area(k):
    have = lambda *names: all(name in k.houses for name in names)
    level_crossing(k)
    churchyard(k)
    for spot, way in LAMPS:
        lantern(k, *spot, way, 5.4)
    for points in MESHES:
        mesh(k, points)
    for points, color, pillars in LATTICES:
        for p, q in zip(points, points[1:]):
            for a, b in split(p, q, 2.4):
                k.bar(a, b, -0.3, 0.32, 0.24, color, 0.04)
        for x, z in points if pillars else []:
            k.block(x, z, (0.36, 1.35, 0.36), color, 0.55, -0.1, jitter=0.03)
            k.block(x, z, (0.44, 0.07, 0.44), (196, 190, 182), 0.55, 1.25)
            k.solids.append([x, z, 0.24])
    for ring in ISLANDS:
        planting(k, ring, 6, (None, (246, 226, 232), None), 0.6, 0.8)
        k.solids.append([*(float(v) for v in np.mean(ring, axis=0)), 0.7])
    for spot, turn in (((229.0, 213.6), 0.97), ((287.5, 253.3), 0.97 + np.pi)):  # rot-weiße Bake
        post(k, *spot, 1.0, 0.07, STEEL, 0.1)
        plate(k, "marker", "", spot, turn, 0.85, 0.28, 0.9, True, PALE)
    if have("1671672", "1671836", "1671835", "7427582", "1671674"):
        houses_west(k)
    if have("1671831", "1671800", "8600078"):
        houses_north(k)
    if have("1671844", "1671846", "1671845"):
        houses_south(k)
    if have("1672195"):
        surgery(k)
    if have("1672193"):
        barn(k)
    if all(key[0] in k.houses for key in DARK_PANES):
        details(k)
