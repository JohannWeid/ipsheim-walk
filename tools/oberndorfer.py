"""Die Oberndorfer Straße von der Kirche bis zum Weingut Hofmann: Gehsteige, Rinnen, Höfe, Zäune, Beete, Laternen und was an den Häusern plastisch ist.

Lage und Maße sind am amtlichen Luftbild (DOP20) abgelesen, das Aussehen an Ansichten (keine Bilder im Repo). Farben und Fenster stehen in
oberndorfer_looks.py. Geschätzt sind Höfe, soweit man sie von der Straße nicht sieht, und alle Rückseiten. Namen fehlen absichtlich, die Apotheke
heißt nur Apotheke. Der Hof des Weinguts selbst steht in landmarks.py, denn nach ihm richtet sich das Gabelstaplerspiel.

Alle Zahlen sind Meter östlich und südlich von ANCHOR, unabhängig von config.json.
"""
import numpy as np
from scipy import ndimage

from ground import field_from_mask, height_on
from landmarks import BOX, CONCRETE, GERANIUM, HEDGE, IVY, LEAF, ROD, ROSE, STEEL
from market import dots, fill
from market_houses import GLAZED, IRON, PALE, arch_top, hanging_sign, infill, pipe, railing, roof_at, sconce, skylight, strips, timber, trims, verge
from oberndorfer_looks import (BARN, FLATS, GARAGE_11, HUT, N1, N10, N12, N14, N15, N16, N18, N2, N4, N6, N8, OBER_FRONTS, OBER_LOOKS, OBER_PLINTHS, OBER_TRIMS, OCHRE, OLD_BARN, PHARMACY, PORT,
                               SIDE_16, STABLE, UMBER)
from playground import Spot, strip, swing
from props import KIND, turn_front
from sport import PAVER, band, to_map
from station import ANTHRACITE, arch, lay, plate, post
from surface import MATERIALS
from waldstrasse import long_dormer, rows_of, split

PLACE, SAPLINGS = N16, []
TIMBER, GREY, SANDY, RENDER = (128, 84, 58), (178, 182, 186), (206, 190, 160), (228, 220, 202)  # Fachwerk Nr. 4, Gewände der Apotheke, Bruchstein, Putzpfeiler
SLATS, CHESTNUT, TILES, HORTENSIA = (126, 112, 104), (92, 66, 54), [(206, 174, 142), (186, 144, 116), (160, 120, 100)], (246, 246, 236)
MAST = (150, 156, 156)

# Mitte der Fahrbahn von der Kreuzung an der Kirche bis hinter das Weingut
CENTRE = [(-168.6, -4.0), (-171.4, 2.0), (-173.0, 13.0), (-173.6, 22.0), (-174.1, 31.0), (-174.6, 39.0), (-176.5, 49.0), (-177.4, 57.0), (-178.6, 66.0), (-180.5, 76.0), (-182.8, 84.0), (-185.3, 92.0),
          (-189.3, 101.0), (-192.8, 109.0), (-197.3, 117.2), (-202.2, 124.2), (-208.3, 130.8), (-214.6, 136.5), (-220.2, 143.3), (-226.8, 150.2), (-232.6, 156.9), (-238.8, 164.2)]
CORNER = [(-186.0, -4.5), (-173.5, -4.5), (-171.0, 3.0), (-186.0, 3.0)]  # Gehsteig um das gelbe Eckhaus
FORECOURT = [(-182.6, 96.2), (-180.9, 101.9), (-180.9, 103.0), (-182.3, 115.2), (-184.2, 119.2), (-191.6, 120.2), (-194.4, 121.6), (-196.4, 118.9), (-190.4, 110.0), (-186.6, 101.6), (-184.6, 97.4)]  # Pflaster vor der Apotheke
YARD_4 = [(-178.4, 18.5), (-179.4, 24.7), (-195.3, 23.7), (-201.4, 24.0), (-201.4, 18.0)]
YARD_6 = [(-180.6, 34.3), (-181.3, 39.3), (-184.2, 39.7), (-190.7, 39.3), (-196.0, 38.0), (-195.9, 33.2)]
YARD_8 = [(-182.4, 55.4), (-197.1, 55.4), (-197.1, 50.9), (-214.8, 50.2), (-215.0, 60.0), (-205.0, 60.0), (-184.9, 60.3), (-182.8, 60.3)]
YARD_14 = [(-187.2, 74.1), (-214.8, 73.8), (-216.4, 77.6), (-191.0, 79.6), (-188.7, 80.0)]
COBBLES = [(-219.0, 89.0), (-214.3, 90.4), (-194.5, 95.4), (-192.8, 97.4), (-196.0, 103.2), (-214.5, 98.2)]  # Hof von Nr. 16
RED_YARD = [(-227.2, 91.2), (-219.4, 90.6), (-214.6, 98.2), (-214.5, 105.0), (-222.0, 104.4), (-228.6, 104.0)]
GRID_BAYS = [(-214.4, 98.4), (-196.2, 103.3), (-200.8, 109.6), (-211.2, 106.6), (-214.4, 105.4)]  # Rasengitter
YARD_18 = [(-225.2, 120.6), (-209.5, 123.4), (-211.4, 126.4), (-214.8, 129.0), (-216.4, 130.2), (-220.3, 128.3), (-226.4, 126.9)]
YARD_STABLE = [(-225.1, 118.8), (-236.0, 118.3), (-237.2, 126.4), (-226.6, 126.9)]
TERRACE = [(-216.0, 129.6), (-219.4, 132.6), (-221.1, 131.6), (-220.4, 128.4)]
DRIVE_11, DRIVE_15 = [(-174.8, 80.2), (-163.8, 82.6), (-165.8, 93.6), (-172.8, 92.9), (-176.4, 84.6)], [(-201.4, 132.0), (-204.0, 134.8), (-206.5, 139.2), (-198.4, 146.8), (-193.6, 149.0), (-193.6, 141.0), (-197.2, 135.4)]
FLOORS = [(YARD_4, "paving"), (YARD_6, "paver"), (YARD_8, "asphalt"), (YARD_14, "concrete"), (COBBLES, "granite"), (GRID_BAYS, "gravel"), (RED_YARD, "brick"), (YARD_18, "granite"), (YARD_STABLE, "concrete"), (TERRACE, "paving"),
          (DRIVE_11, "concrete"), (DRIVE_15, "concrete")]
GARDEN_18 = [(-201.2, 109.7), (-203.0, 114.3), (-206.6, 120.3), (-209.0, 123.0), (-207.6, 113.5), (-214.6, 112.2), (-214.6, 110.6), (-214.0, 105.8), (-211.4, 106.8)]
LAWNS = [[(-192.0, 3.6), (-178.0, 4.0), (-177.8, 8.5), (-192.0, 8.1)], [(-181.4, 39.6), (-184.1, 40.0), (-184.3, 45.2), (-182.4, 45.3)], GARDEN_18, [(-170.0, 63.8), (-174.0, 79.6), (-171.2, 79.6), (-167.6, 63.8)],
         [(-176.0, 85.4), (-180.8, 101.6), (-177.6, 101.6), (-173.8, 93.6), (-173.2, 86.0)]]
CROSSING_GREEN = [(-164.2, 3.6), (-167.2, 4.0), (-169.0, 12.4), (-169.8, 18.6), (-169.1, 18.9), (-163.5, 4.6)]  # Strauchbeet am rosa Eckhaus

# ---- Zäune, Hecken, Mauern ----
LONG_FENCE = [[(-170.3, 63.9), (-171.6, 69.0), (-172.8, 73.2), (-173.8, 76.9), (-174.6, 79.9)], [(-176.4, 84.5), (-177.8, 89.3), (-179.1, 93.5), (-180.2, 97.3), (-181.0, 101.4)]]  # zwischen Pfarrhaus und Apotheke
GARDEN_FENCE = [(-190.4, 119.9), (-194.4, 123.2), (-197.4, 127.0), (-200.6, 131.0)]
FENCE_15 = [[(-204.4, 134.9), (-207.0, 137.4), (-209.6, 139.9), (-210.7, 141.1)], [(-212.3, 142.8), (-214.6, 145.2), (-217.6, 148.4)]]
HEDGES = [([(-169.2, 64.4), (-170.5, 69.2), (-171.7, 73.4), (-173.0, 78.6)], 1.55, 2), ([(-175.5, 86.0), (-176.9, 90.2), (-178.6, 95.8), (-179.6, 99.8)], 1.55, 2)]  # Zug, Höhe, Reihen
LAMPS = [((-176.5, -6.2), (0.6, -0.8)), ((-181.9, 46.4), (1, 0.05)), ((-193.5, 94.3), (0.94, -0.34)), ((-219.3, 133.3), (0.7, -0.72))]  # Peitschenlaternen: Platz, Richtung des Arms
# Autos: Platz, Richtung (Ost, Süd), Ton
PARKED = [((-189.6, 19.9), (1, 0.03), 0.05), ((-223.8, 93.2), (-1, -0.06), 0.05), ((-223.5, 96.4), (-1, -0.06), 0.95), ((-212.0, 103.0), (1, 0.28), 0.85), ((-205.4, 102.7), (-1, -0.24), 0.55),
          ((-185.9, 106.4), (0.42, -0.91), 0.95), ((-187.2, 116.6), (0.96, -0.2), 0.85)]
NO_MODULES = (N2, N4, N6, N8, N10, N12, N14, N16, N18, STABLE, BARN, "8600081", "8600083", "1671895", "1671897", "1671903", "1672332")  # dunkle Dächer, die das Luftbild für Solarmodule hält
MODULES = [[(-192.6, 14.0), (-188.6, 14.1), (-188.6, 14.9), (-192.6, 14.8)], [(-206.6, 70.9), (-202.9, 70.9), (-202.9, 72.3), (-206.6, 72.3)]]  # die echten

corner = lambda p, half: [(p[0] + half * np.cos(a), p[1] + half * np.sin(a)) for a in np.arange(12) * np.pi / 6]  # schließt die Lücken zwischen den Streifen
reach = lambda half: [*(strip(a, b, half) for a, b in zip(CENTRE[1:], CENTRE[2:])), *(corner(p, half) for p in CENTRE[2:-1])]
lines = lambda *groups: [strip(p, q, 1.2) for points in groups for p, q in zip(points, points[1:])]
# Hier steht nichts Erfundenes, auch keine Büsche: was es hier gibt, stellt area() hin
CLEAR = [*reach(7.4), FORECOURT, *LAWNS, *(ring for ring, _ in FLOORS), *lines(*LONG_FENCE, GARDEN_FENCE, *FENCE_15, *(h[0] for h in HEDGES)), CROSSING_GREEN, [(-196.0, 39.0), (-181.0, 39.0), (-181.0, 45.3), (-196.0, 45.0)],
         [(-229.0, 90.0), (-213.0, 88.0), (-194.0, 94.0), (-200.0, 111.0), (-226.0, 111.0)], [(-214.8, 73.0), (-187.0, 73.0), (-190.0, 84.0), (-214.8, 80.2)]]


def here(w):
    """Gibt es die Oberndorfer Straße in diesen Daten?"""
    return any(h["id"] == PLACE for h in w["town"]["houses"])


def off_limits(w):
    """Abstand zu den Flächen, auf denen kein Stamm stehen darf."""
    return field_from_mask(fill(w, YARD_4, YARD_6, YARD_8, COBBLES, RED_YARD, GRID_BAYS, YARD_18, DRIVE_11, DRIVE_15), 0.5)


def repaint(w, lots, materials):
    """Asphalt auf den Gehsteigen, graues Pflaster vor der Apotheke, Höfe und Wiesen. lots und materials wie in station.repaint."""
    if not here(w):
        return lots, materials
    lots, materials = lay(w, lots, materials, FLOORS, fill(w, *LAWNS))
    public = (lots > 0) | (w["fields"]["walk"] < 0.6)
    materials[fill(w, *reach(9.0), CORNER) & public] = MATERIALS.index("tar")
    materials[fill(w, FORECOURT)] = MATERIALS.index("paver")
    trunks = dots(w, [t[:2] for t in w["trees"]], 0.7)
    beds = fill(w, CROSSING_GREEN)
    hard = fill(w, FORECOURT) | fill(w, *reach(6.0)) & (lots > 0) & ~beds
    w["paving"] = np.maximum(np.minimum(w["paving"], field_from_mask(hard & ~w["built"] & ~trunks, 0.8)), -field_from_mask(beds, 0.6))
    w["firm"] = w["firm"] | hard
    dark = ndimage.binary_dilation(w["grid"].fill([h["ground"][:, :2] for h in w["town"]["houses"] if h["id"] in NO_MODULES]), iterations=3)
    w["solar"] = w["solar"] & ~dark | fill(w, *MODULES)
    return lots, materials


def gutter(w, side, start=0):
    """Rand der Fahrbahn als Linienzug, side: 1 für Westen, -1 für Osten."""
    road, run = w["fields"]["road"], []
    for a, b in zip(CENTRE[start:], CENTRE[start + 1:]):
        a, b = np.array(a), np.array(b)
        way = (b - a) / np.linalg.norm(b - a)
        out = np.array([-way[1], way[0]]) * side
        for t in np.arange(0, np.linalg.norm(b - a), 1.6):
            steps = a + way * t + out * np.arange(1.6, 5.4, 0.1)[:, None]
            off = np.flatnonzero(road[w["grid"].cell(*to_map(steps).T)] > 0)
            if len(off):
                run.append(steps[off[0]] - out * 0.27)
    return ndimage.gaussian_filter1d(np.array(run), 1.8, axis=0, mode="nearest")


def markings(w):
    """Die Rinnen aus Granitpflaster am Rand der Fahrbahn."""
    if not here(w):
        return []
    edges = [gutter(w, 1), gutter(w, -1, 13)]
    return [(PAVER, band(a, b, 0.5)) for run in edges for a, b in zip(run, run[1:]) if np.hypot(*(b - a)) < 3]


def parked(w):
    """Autos und Hecken als Zeilen für props.bin, wie in station.parked."""
    rows = []
    for spot, way, tone in PARKED if here(w) else []:
        e, n = to_map(spot)
        rows.append([e, n, float(height_on(w["surface"], w["bbox"], e, n)), KIND["car"], turn_front(np.array(way) * (1, -1)), 1.0, 1.0, 0.0, tone])
    for i, (points, high, deep) in enumerate(HEDGES if here(w) else []):
        for k in range(deep):
            rows += rows_of(w, [(x + 0.34 * (2 * k - deep + 1), z) for x, z in points], "hedge", high * (1 + 0.04 * k), 0.15 + 0.34 * ((i + k) % 3))
    return np.array(rows, float).reshape(-1, 9)


# ---- Helfer ----

def facing(a, b):
    """Drehung eines Teils, das von a nach b läuft."""
    return float(np.arctan2(a[1] - b[1], b[0] - a[0]))


def whip(k, x, z, way, high=7.0):
    """Peitschenlaterne: hoher Mast, schräger Arm, flacher Kopf."""
    d = np.array(way, float) / np.hypot(*way)
    turn, y = facing((0, 0), d), k.soil(x, z)
    post(k, x, z, high, 0.15, MAST)
    k.put(BOX, x + d[0] * 0.75, y + high + 0.18, z + d[1] * 0.75, (1.62, 0.08, 0.08), MAST, turn, 0.26)
    k.put(BOX, x + d[0] * 2.0, y + high + 0.46, z + d[1] * 2.0, (1.1, 0.11, 0.26), MAST, turn, 0.1)
    k.put(BOX, x + d[0] * 2.05, y + high + 0.4, z + d[1] * 2.05, (0.8, 0.05, 0.2), (255, 246, 214), turn, 0.1)


def pillar(k, x, z, high, color, turn=0.0, wide=0.36, cap=(196, 190, 180), stones=False):
    """Zaunpfeiler mit Abdeckplatte, auf Wunsch aus Bruchstein."""
    for i in range(round(high / 0.22) if stones else 1):
        size = (wide, high / round(high / 0.22) if stones else high + 0.3, wide)
        k.block(x, z, size, color, turn, i * size[1] - (0.05 if stones else 0.3), jitter=0.1 if stones else 0.02)
    k.block(x, z, (wide + 0.1, 0.08, wide + 0.1), cap, turn, high - 0.02)
    k.solids.append([float(x), float(z), wide * 0.6])


def rods(k, points, high, color=ANTHRACITE, base=0.0, tone=(168, 172, 176), gap=0.14, knobs=True):
    """Zaun aus Metallstäben, auf Wunsch auf einem Sockel und mit Kugeln obenauf."""
    for p, q in zip(points, points[1:]):
        for a, b in split(p, q, 2.3):
            if base:
                k.bar(a, b, -0.3, base, 0.24, tone, 0.02)
            for z in (base + 0.12, high - 0.16):
                k.bar(a, b, z, z + 0.04, 0.035, color)
            k.block(*a, (0.06, high + 0.1, 0.06), color, 0, -0.04)
            for t in (np.arange(round(np.linalg.norm(b - a) / gap)) + 0.5) / round(np.linalg.norm(b - a) / gap):
                k.block(*(a + (b - a) * t), (0.022, high - base - 0.06, 0.022), color, 0, base + 0.08)
                if knobs:
                    k.block(*(a + (b - a) * t), (0.055, 0.055, 0.055), color, 0.6, high)
        k.block(*q, (0.06, high + 0.1, 0.06), color, 0, -0.04)
        k.solid(p, q, 0.12)


def scrolls(k, p, q, high, color=PALE):
    """Ziergitter in Weiß: Rahmen, Stäbe und Kreise."""
    p, q = np.array(p, float), np.array(q, float)
    long, turn = np.linalg.norm(q - p), facing(p, q)
    for z in (0.14, high * 0.5, high):
        k.bar(p, q, z, z + 0.035, 0.03, color)
    for t in np.linspace(0, 1, max(2, round(long / 0.2)) + 1):
        k.block(*(p + (q - p) * t), (0.025, high - 0.1, 0.025), color, turn, 0.14)
    for t in (np.arange(max(1, round(long / 0.5))) + 0.5) / max(1, round(long / 0.5)):
        x, z = p + (q - p) * t
        for lean in (0.78, -0.78):
            k.put(BOX, x, k.soil(x, z) + high * 0.75, z, (0.36, 0.03, 0.035), color, turn, lean)
    k.solid(p, q, 0.12)


def bowl(k, x, z, low, bloom):
    """Blumenschale auf einem Pfeiler."""
    k.block(x, z, (0.42, 0.16, 0.42), (190, 112, 82), 0.4, low)
    k.bush(x, z, 0.66, HEDGE, low + 0.06, bloom)
    for a in np.arange(7) * 0.9:
        k.put(LEAF, x + 0.27 * np.cos(a), k.soil(x, z) + low + 0.34, z + 0.27 * np.sin(a), (0.2, 0.17, 0.2), bloom, a)


def clinker(k, p, q, high, thick, size=0.42):
    """Mauer oder Einfassung aus bunten Riemchen."""
    rows = max(1, round(high / 0.17))
    for r in range(rows):
        for i, (a, b) in enumerate(split(p, q, size)):
            k.bar(a, b, r * high / rows - (0.3 if r == 0 else 0), (r + 1) * high / rows - 0.012, thick, TILES[k.random.randrange(3)], 0.06)


def dish(wall, u, back, color=(222, 220, 214)):
    """Satellitenschüssel auf dem Dach."""
    low = roof_at(wall, u, back)
    if np.isfinite(low):
        wall.box(u - 0.03, u + 0.03, low - 0.1, low + 0.95, -back - 0.03, -back + 0.03, STEEL)
        x, z = wall.at(u, -back + 0.1)
        wall.kit.put(ROD, x, wall.floor + low + 1.0, z, (0.8, 0.06, 0.8), color, wall.turn + np.pi / 2, 1.25)


def gabled(wall, u, back, w, h, front, roof, deep, gable, panes=2):
    """Zwerchhaus oder Gaube mit spitzem Dach und einzelnen Fenstern."""
    low = roof_at(wall, u, back)
    if not np.isfinite(low):
        return
    wall.box(u - w / 2, u + w / 2, low - 0.6, low + h, -back - deep, -back, front)
    for i in range(5):  # Giebelfeld in Stufen, verdeckt vom Dachrand
        wall.box(u - w / 2 * (1 - i / 5), u + w / 2 * (1 - i / 5), low + h + gable * i / 5 - 0.1, low + h + gable * (i + 1) / 5 - 0.1, -back - 0.4, -back, front)
    for i in range(panes):
        c = u + (i - (panes - 1) / 2) * 1.05
        wall.box(c - 0.45, c + 0.45, low + 0.2, low + 1.25, -back, -back + 0.03, PALE)
        for s in (-0.2, 0.2):
            wall.box(c + s - 0.17, c + s + 0.17, low + 0.28, low + 1.17, -back + 0.03, -back + 0.045, GLAZED)
    for s in (-1, 1):
        wall.beam(u + s * (w / 2 + 0.2), low + h - 0.08, u, low + h + gable, 0.1, roof, -back - deep, -back + 0.18)


def aerial(wall, u, back, high=2.2):
    """Antenne mit kurzen Querstäben."""
    low = roof_at(wall, u, back)
    if np.isfinite(low):
        wall.box(u - 0.025, u + 0.025, low - 0.2, low + high, -back - 0.025, -back + 0.025, STEEL)
        for i in range(4):
            wall.box(u - 0.45 + 0.06 * i, u + 0.45 - 0.06 * i, low + high * 0.62 + 0.2 * i, low + high * 0.62 + 0.2 * i + 0.025, -back - 0.02, -back + 0.02, STEEL)


def vault(wall, u, w, spring, color, out=0.03, low=-0.1):
    """Dunkle Öffnung mit rundem Bogen."""
    wall.box(u - w / 2, u + w / 2, low, spring, 0, out, color)
    for i in range(5):
        half = np.sqrt(max(0.0, 1 - ((i + 0.5) / 5) ** 2)) * w / 2
        wall.box(u - half, u + half, spring + w / 2 * i / 5, spring + w / 2 * (i + 1) / 5, 0, out, color)


def column(k, x, z, high, wide, color=(78, 112, 74)):
    """Schlankes immergrünes Gehölz."""
    for low, top, size in ((0.02, 0.5, 1.0), (0.28, 0.78, 0.9), (0.55, 1.0, 0.6)):
        k.put(LEAF, x, k.soil(x, z) + high * (low + top) / 2, z, (wide * size, high * (top - low) * 1.15, wide * size), color, low * 9, jitter=0.07)
    k.solids.append([float(x), float(z), wide * 0.4])


# ---- Westseite ----

def corner_two(k):
    """Nr. 2: gelber Rauputz, unten helle Platten, Zwerchhaus über der Straße. Daneben Metallzaun mit Tor und Säulenwacholder."""
    east, roof = k.wall(N2, 93.8), OBER_LOOKS[N2][1]
    infill(east, 0, east.width, -0.2, (240, 226, 202), 0.02, z1=3.35)
    for z in np.arange(0.5, 3.3, 0.55):
        east.box(0, east.width, z, z + 0.02, 0.02, 0.024, (208, 194, 170))
    east.box(-0.03, east.width + 0.03, 3.33, 3.43, 0, 0.05, (250, 244, 228))
    gabled(east, 4.3, 0.35, 2.7, 1.55, OCHRE, roof, 2.6, 0.95)
    aerial(east, 4.3, 3.9)
    south = k.wall(N2, 183.2)
    south.steps(9.6, 1.6, 0.2, 1)
    pipe(south, south.width - 0.2)
    for x, z in ((-180.0, 4.7), (-182.0, 4.6), (-183.0, 4.6)):
        column(k, x, z, 3.6, 0.75, (92, 132, 76))
    rods(k, [(-177.75, 3.9), (-177.7, 6.2)], 1.5, GREY)
    rods(k, [(-177.68, 6.35), (-177.62, 8.5)], 1.5, GREY)
    k.block(-177.9, 6.3, (0.34, 0.42, 0.22), (196, 200, 204), np.pi / 2, 0.85)


def blue_four(k):
    """Nr. 4: blauer Putz, braunes Fachwerk mit hellen Feldern im Giebel, zum Hof eine lange Schleppgaube."""
    east, south, roof = k.wall(N4, 92.2), k.wall(N4, 181.8), OBER_LOOKS[N4][1]
    infill(east, 0, east.width, 3.72, (252, 244, 226))
    holes = [item for item in OBER_FRONTS[(N4, 92.2)] if item[2] > 4]
    timber(east, TIMBER, (4.0, 5.98, 7.3, 8.3), holes, step=1.35, wide=0.19)
    for u0, u1 in ((1.05, 2.15), (3.15, 2.45), (8.65, 7.55), (6.55, 7.25)):  # Streben im unteren Feld
        east.beam(u0, 4.05, u1, 5.9, 0.16, TIMBER, 0, 0.042)
    for u0, u1 in ((3.3, 3.9), (6.4, 5.8)):
        east.beam(u0, 6.05, u1, 7.25, 0.14, TIMBER, 0, 0.042)
    for low, high, out, tone in ((3.42, 3.56, 0.08, (148, 98, 68)), (3.56, 3.72, 0.13, (104, 66, 48)), (3.72, 3.88, 0.17, (136, 88, 62))):  # profilierte Schwelle
        east.box(-0.04, east.width + 0.04, low, high, 0, out, tone)
    verge(east, TIMBER, 0.24, out=0.12)
    long_dormer(south, 8.4, 0.9, 8.6, 1.1, (104, 72, 58), roof, 4, GLAZED)
    south.steps(6.4, 1.5, 0.1, 1)
    south.box(15.3, 15.62, 1.25, 1.6, 0, 0.14, (70, 74, 82))  # Briefkasten
    red = (198, 62, 50)
    for a, b in (((-178.3, 18.75), (-178.95, 20.1)), ((-179.95, 24.6), (-179.9, 23.0))):  # die beiden Flügel des roten Hoftors stehen offen
        k.fence([a, b], red, 1.25, gap=0.13)


def cream_six(k):
    """Nr. 6: cremeweißer Giebel hinter einem Stabzaun mit Kugeln, im Süden Tor und Gartenzaun."""
    east = k.wall(N6, 94)
    verge(east, (122, 86, 66), 0.2, out=0.08)
    k.wall(N6, 4).steps(9.0, 1.5, 0.1, 1)
    k.wall(N6, 184).steps(9.4, 1.5, 0.1, 1)
    rods(k, [(-179.95, 34.45), (-179.25, 24.95)], 1.05, base=0.3)
    for i in range(11):
        k.bush(*east.at(0.5 + i * 0.84, 0.3), 0.42, HEDGE, 0.0, (246, 226, 120) if i % 4 == 1 else None)
    rods(k, [(-179.95, 34.45), (-180.55, 37.0)], 1.15)
    rods(k, [(-180.6, 37.2), (-181.2, 39.4), (-182.0, 45.1)], 1.15)


def garden_house(k):
    """Die kleine weiße Hütte mit Brettergiebel, davor Hortensien, Rosen und ein Hydrant."""
    east, side = k.wall(HUT, 93.8), k.wall(HUT, 3.8)
    infill(east, 0, east.width, 2.75, (112, 72, 60), 0.03, 0.12)
    for u in np.arange(0.1, east.width, 0.19):
        high = east.top(min(max(u, 0.05), east.width - 0.05)) - 0.08
        if high > 2.8:
            east.box(u - 0.012, u + 0.012, 2.75, high, 0.03, 0.04, (80, 50, 42))
    verge(east, (112, 72, 60), 0.16, out=0.1)
    for u, s in ((0.6, 0.9), (1.5, 0.75), (4.4, 0.8)):
        k.bush(*side.at(u, 0.6), s, HEDGE, 0, HORTENSIA)
    for x, z, s, bloom in ((-183.3, 41.0, 0.8, None), (-183.4, 42.4, 0.95, ROSE), (-183.2, 44.0, 1.25, None), (-182.7, 44.6, 0.8, GERANIUM), (-185.6, 44.6, 1.1, None)):
        k.bush(x, z, s, HEDGE, 0, bloom)
        k.solids.append([x, z, s * 0.35])
    x, z = -181.5, 45.5
    for size, low in (((0.22, 0.7, 0.22), -0.05), ((0.28, 0.1, 0.28), 0.6)):
        k.block(x, z, size, (206, 58, 46), 0, low, ROD)
    k.block(x, z, (0.42, 0.11, 0.11), (186, 50, 42), 0.3, 0.4)
    k.solids.append([x, z, 0.2])


def green_eight(k):
    """Nr. 8: grüner Giebel mit braunen Läden, davor ein Beet mit Rose und Kugelbusch. Nr. 10: schmal und hell."""
    east, south = k.wall(N8, 90.2), k.wall(N8, 179.7)
    verge(east, (230, 146, 98), 0.2, out=0.08)
    east.bed(0.1, 9.8, 1.15, [None], 0.5, (110, 92, 82), 0.75)
    for u, s, tone, bloom in ((1.9, 1.15, HEDGE, (226, 74, 96)), (4.6, 1.75, (78, 122, 66), None), (7.0, 1.2, (132, 170, 92), None), (8.6, 1.5, HEDGE, None)):
        k.bush(*east.at(u, 0.85), s, tone, 0.05, bloom)
        k.solids.append([*east.at(u, 0.85), s * 0.36])
    dish(east, 3.2, 1.2)
    south.steps(8.1, 1.5, 0.1, 1)
    pipe(south, south.width - 0.15)
    slim, north = k.wall(N10, 91.2), k.wall(N10, 0.9)
    verge(slim, (96, 82, 78), 0.16, out=0.08)
    north.slab(4.5, 6.1, (0.0, 2.75), (0.95, 2.5), 0.08, (112, 92, 88))
    for u in (4.6, 6.0):
        north.beam(u, 2.1, u, 2.5, 0.06, UMBER, 0, 0.5)
    north.steps(5.3, 1.3, 0.1, 1)
    pipe(north, 0.15)


def salmon_twelve(k):
    """Nr. 12 und 14: lachsrosa, Beet mit Einfassung aus Riemchen, Efeu an der Ecke, blaugraues Tor zwischen Riemchenpfeilern."""
    east, south = k.wall(N12, 91.8), k.wall(N12, 180.9)
    verge(east, (72, 60, 58), 0.18, out=0.08)
    east.bed(0.7, 7.9, 1.3, [None], 0.5, CONCRETE, 0.8)
    a, b = east.at(0.6, 1.42), east.at(7.95, 1.42)
    clinker(k, a, b, 0.3, 0.18)
    for u, s, bloom in ((1.3, 1.0, (226, 74, 110)), (2.6, 1.2, None), (3.9, 0.9, (186, 62, 70)), (5.0, 0.75, None), (6.0, 1.05, None), (7.3, 1.1, (246, 214, 120))):
        k.bush(*east.at(u, 0.75), s, HEDGE, 0.05, bloom)
        k.solids.append([*east.at(u, 0.75), s * 0.34])
    east.vine(0.0, 0.5, 0.1, 5.3, IVY, 0.5)
    south.vine(south.width - 0.9, south.width, 0.1, 5.3, IVY, 0.5)
    south.steps(5.9, 1.6, 0.1, 1)
    k.wall(N14, 180.7).steps(9.2, 1.6, 0.1, 1)
    gate, turn = (92, 112, 132), facing((-187.5, 75.2), (-188.3, 78.4))
    for x, z in ((-187.4, 74.9), (-188.35, 78.6)):
        for i in range(8):
            k.block(x, z, (0.44, 0.165, 0.44), TILES[i % 3], turn, i * 0.17 - 0.05, jitter=0.08)
        k.block(x, z, (0.52, 0.08, 0.52), (150, 128, 112), turn, 1.3)
        k.solids.append([x, z, 0.3])
    a, b = np.array([-188.3, 78.2]), np.array([-190.9, 78.5])  # der Flügel steht offen
    for z in (0.15, 1.1):
        k.bar(a, b, z, z + 0.06, 0.05, gate)
    for t in np.linspace(0.02, 0.98, 15):
        k.block(*(a + (b - a) * t), (0.13, 1.05, 0.03), gate, facing(a, b), 0.13)
    k.solid(a, b, 0.12)
    wall = [(-188.5, 78.9), (-189.3, 81.0), (-191.3, 83.9)]
    for p, q in zip(wall, wall[1:]):
        clinker(k, p, q, 1.2, 0.3)
        k.bar(p, q, 1.2, 1.28, 0.4, (150, 128, 112))
        k.solid(p, q, 0.2)
    for x, z, s in ((-190.2, 80.0, 1.3), (-191.6, 82.0, 1.5), (-193.4, 81.2, 1.2)):
        k.bush(x, z, s, HEDGE, 0.1, None, 1.25)


def dark_sixteen(k):
    """Nr. 16: dunkelgrün mit weißen Faschen, Portal zum Hof, lange helle Gaube, Waschbetontröge an der Straße."""
    east, south, north, roof = k.wall(N16, 104.3), k.wall(N16, 194.8), k.wall(N16, 13.8), OBER_LOOKS[N16][1]
    verge(east, (86, 62, 56), 0.22, out=0.1)
    for which, wall in (((N16, 104.3), east), ((N16, 194.8), south)):
        for _, u, z, w, h, *_ in OBER_FRONTS[which]:
            if 1 < w < 1.2:
                arch_top(wall, u, z + h + 0.17, w + 0.34, 0.07, PALE)
    for u in (3.3, 8.1):  # Gitter
        for du in np.linspace(-0.42, 0.42, 6):
            south.box(u + du - 0.012, u + du + 0.012, 1.15, 2.4, 0.08, 0.1, PALE)
        for z in (1.45, 2.1):
            south.box(u - 0.5, u + 0.5, z, z + 0.03, 0.08, 0.1, PALE)
    stone = (150, 156, 152)
    for s in (-1, 1):
        south.box(13.0 + s * 1.55 - 0.2, 13.0 + s * 1.55 + 0.2, -0.3, 2.65, 0, 0.34, stone)
    south.box(11.1, 14.9, 2.6, 2.85, 0, 0.5, stone)
    south.box(11.0, 15.0, 2.85, 2.93, 0, 0.6, (112, 116, 114))
    low = roof_at(south, 10.6, 1.7)
    if np.isfinite(low):  # Gaube mit zwei Fenstern und weißen Platten
        south.box(5.4, 15.8, low - 0.6, low + 1.25, -4.6, -1.7, (246, 244, 238))
        for u in (6.6, 8.9):
            south.box(u - 0.55, u + 0.55, low + 0.25, low + 1.1, -1.7, -1.67, (96, 74, 62))
            south.box(u - 0.45, u + 0.45, low + 0.33, low + 1.02, -1.67, -1.65, GLAZED)
        for u in (10.4, 12.2, 14.0):
            south.box(u - 0.02, u + 0.02, low, low + 1.2, -1.7, -1.68, (206, 204, 198))
        south.slab(5.2, 16.0, (-4.6, low + 1.95), (-1.35, low + 1.27), 0.1, roof)
    for u, back in ((3.0, 1.4), (4.6, 1.4), (9.0, 4.6)):
        skylight(south, u, back)
    long_dormer(north, 8.4, 1.5, 7.2, 1.15, (128, 92, 74), roof, 3, GLAZED)
    for u in (3.2, 9.9):
        x, z = east.at(u, 0.42)
        k.block(x, z, (0.66, 0.42, 0.66), (196, 188, 174), 0.3, -0.05, ROD, 0.04)
        k.bush(x, z, 0.55, HEDGE, 0.34, (246, 214, 120) if u < 5 else None)
        k.solids.append([x, z, 0.34])


def yard_sixteen(k):
    """Hof von Nr. 16: weißes Mehrfamilienhaus mit Gauben, Unterstand mit drei Rundbögen und Fachwerkgiebel."""
    east, roof = k.wall(FLATS, 95.4), OBER_LOOKS[FLATS][1]
    for u in (1.7, 9.9, 13.9):
        gabled(east, u, 0.75, 1.55, 1.3, (88, 78, 76), roof, 2.4, 0.75, 1)
    gabled(east, 5.4, 0.02, 3.5, 1.5, (250, 249, 245), roof, 3.4, 1.5)
    east.steps(9.9, 2.8, 0.45, 3)
    east.surround(9.9, 0.45, 2.1, 2.3, (214, 206, 194), 0.16)
    yard, gable = k.wall(PORT, 8.6), k.wall(PORT, 98.6)
    for u in (1.35, 3.7, 6.05):
        vault(yard, u, 1.75, 1.5, (84, 74, 70))
        arch(yard, u, 1.5, 0.94, (226, 222, 212), 0.14, 0.05, 7)
    beams = (134, 84, 64)
    gable.box(0, gable.width, 2.85, 3.0, 0, 0.05, beams)
    for u0, z0, u1, z1 in ((1.55, 2.95, 1.55, 4.25), (3.4, 2.95, 3.4, 4.25), (0.75, 2.95, 1.5, 3.75), (4.2, 2.95, 3.45, 3.75), (1.55, 4.2, 3.4, 4.2)):
        gable.beam(u0, z0, u1, z1, 0.13, beams)
    gable.box(1.65, 3.3, 3.1, 4.1, 0, 0.03, (84, 74, 70))
    verge(gable, beams, 0.16, out=0.08)
    for u in (0.8, 1.9, 3.0, 4.1):
        k.bush(*gable.at(u, 0.5), 0.5, HEDGE, 0, (246, 236, 180))
    gate = k.wall(SIDE_16, 181.8)
    gate.steps(2.0, 3.0, 0.05, 1)


def white_eighteen(k):
    """Nr. 18: weißes Haus mit Walmdach, Vorgarten hinter Bruchsteinmauer und Ziergitter, gepflasterter Hof mit Fachwerkscheune, Terrasse."""
    south, east, north = k.wall(N18, 189.8), k.wall(N18, 100.5), k.wall(N18, 10)
    south.steps(7.9, 2.3, 0.72, 4)
    for o, high in ((0.3, 1.55), (1.45, 0.95)):
        south.box(6.72, 6.76, high - 0.95, high, o - 0.02, o + 0.02, IRON)
    south.slab(6.72, 6.77, (0.3, 1.55), (1.45, 0.95), 0.04, IRON)
    south.surround(7.9, 0.72, 1.15, 2.2, (206, 198, 184), 0.14)
    dish(south, 10.6, 3.6)
    for wall, u in ((south, south.width - 0.15), (north, 5.0)):
        pipe(wall, u)
    s = Spot(k, south.at(5.0, 0.55), south.turn)  # grüne Bank
    for v, y in ((-0.1, 0.42), (0.1, 0.42), (-0.24, 0.62), (-0.24, 0.8)):
        s.box(-0.75, 0.75, y, y + 0.06, v - 0.05, v + 0.05, (74, 128, 92))
    for u in (-0.65, 0.65):
        s.box(u - 0.04, u + 0.04, -0.1, 0.84, -0.26, 0.14, (56, 96, 70))
    s.solid((-0.6, 0), (0.6, 0), 0.25)
    column(k, *east.at(5.1, 1.0), 5.4, 1.7)
    for spot, size, bloom in ((north.at(3.4, 2.0), 2.3, (232, 150, 190)), (north.at(1.0, 1.0), 1.3, HORTENSIA), (north.at(-0.6, 0.9), 1.2, HORTENSIA), (east.at(8.6, 1.3), 1.1, HORTENSIA), (east.at(7.2, 1.9), 0.8, ROSE), (east.at(2.2, 0.8), 0.7, None)):
        k.bush(*spot, size, HEDGE, 0, bloom)
        k.solids.append([*spot, size * 0.34])
    # Mauer mit Gitter am Vorgarten, zwei Pfeiler an der Gartentür, offenes Hoftor
    garden = [(-201.9, 110.6), (-203.3, 114.2), (-205.6, 118.4), (-208.9, 123.1)]
    for p, q in zip(garden, garden[1:]):
        k.stones([p, q], 0.42, 0.3, SANDY)
        for a, b in split(p, q, 2.0):
            k.bar(a, b, 0.4, 0.44, 0.34, (190, 176, 150))
            for z in (0.52, 1.0):
                k.bar(a, b, z, z + 0.035, 0.03, PALE)
            for t in np.arange(0.05, 1, 0.1):
                k.block(*(a + (b - a) * t), (0.02, 0.52, 0.02), PALE, 0, 0.48)
    bloom = [(236, 96, 120), (240, 130, 96), (236, 96, 120)]
    for i, (x, z) in enumerate(((-201.8, 110.3), (-205.7, 118.6), (-209.1, 123.5), (-210.5, 125.3))):
        pillar(k, x, z, 1.15, SANDY, 0.7, 0.5, stones=True)
        bowl(k, x, z, 1.16, bloom[i % 3])
    scrolls(k, (-209.3, 123.8), (-210.3, 125.0), 1.0)
    for a, b in (((-210.8, 125.7), (-212.4, 124.1)),):
        scrolls(k, a, b, 1.05)
    scrolls(k, (-214.3, 128.7), (-212.7, 127.3), 1.05)
    # Terrasse: Mäuerchen mit Gitter, weiße Stühle, Schirm, Spalier vor der hellen Wand
    for x, z in ((-214.6, 129.0), (-218.2, 132.2)):
        pillar(k, x, z, 1.15, SANDY, 0.7, 0.5, stones=True)
        bowl(k, x, z, 1.16, (236, 96, 120))
    k.stones([(-214.8, 129.2), (-218.0, 132.0)], 0.4, 0.3, SANDY)
    scrolls(k, (-214.9, 129.3), (-217.9, 131.9), 1.05)
    t = Spot(k, (-218.3, 129.9), 0.72)
    t.box(-0.5, 0.5, 0.68, 0.73, -0.4, 0.4, PALE)
    t.box(-0.05, 0.05, 0, 0.7, -0.05, 0.05, PALE)
    for u, v, turn in ((-0.85, 0.0, 0), (0.85, 0.0, 0), (0.0, 0.75, 0), (0.0, -0.75, 0)):
        t.box(u - 0.22, u + 0.22, 0.4, 0.45, v - 0.22, v + 0.22, PALE)
        for du, dv in ((-0.19, -0.19), (0.19, -0.19), (-0.19, 0.19), (0.19, 0.19)):
            t.box(u + du - 0.02, u + du + 0.02, 0, 0.4, v + dv - 0.02, v + dv + 0.02, PALE)
        back = (np.sign(u) * 0.22, np.sign(v) * 0.22)
        t.box(u + back[0] - (0.02 if u else 0.2), u + back[0] + (0.02 if u else 0.2), 0.45, 0.88, v + back[1] - (0.02 if v else 0.2), v + back[1] + (0.02 if v else 0.2), PALE)
    t.solid((-0.7, 0), (0.7, 0), 0.5)
    k.block(-217.0, 129.3, (0.06, 2.3, 0.06), (200, 196, 186), 0, 0, ROD)
    k.block(-217.0, 129.3, (0.26, 1.25, 0.26), (226, 220, 204), 0, 1.15, ROD)
    k.solids.append([-217.0, 129.3, 0.15])
    shed = k.wall("1671892", 103.3)
    shed.vine(0.1, shed.width - 0.1, 0.9, 2.5, IVY, 0.5, 0.8)
    for u in (1.0, 2.8):
        shed.leaf(u, 1.8, 0.3, (0.3, 0.3, 0.2), ROSE)
    k.fence([(-218.6, 132.4), (-220.9, 133.6)], (146, 160, 170), 1.2, 0.35)
    for low, tone in ((1.1, (226, 96, 72)), (1.5, (52, 128, 150))):  # Plakat an der Laterne
        k.block(*LAMPS[3][0], (0.42, 0.38, 0.2), tone, 0.75, low)
    # Scheune im Hof: oben Fachwerk, unten ein offenes Tor
    barn = k.wall(STABLE, 182.8)
    beams = (92, 66, 58)
    timber(barn, beams, (2.75, 3.9, 5.0), [(0, u, 3.5, 0.85, 1.05) for u in (2.4, 5.6, 8.8)], step=1.2, wide=0.16)
    barn.box(5.6, 8.2, -0.1, 2.45, 0, 0.03, (66, 60, 60))
    for a, b in ((5.5, 5.62), (8.18, 8.3)):
        barn.box(a, b, -0.1, 2.5, 0, 0.07, beams)
    barn.box(5.5, 8.3, 2.42, 2.56, 0, 0.07, beams)
    big = k.wall(BARN, 94.1)
    big.box(0, big.width, -0.3, 0.6, 0, 0.05, (206, 194, 172))


# ---- Ostseite ----

def crossing(k):
    """Am rosa Eckhaus: graue Sturzbalken, Strauchbeet mit gelbem Bordstein, Baken und Vorfahrtsschild. Dazu die Scheune an der Kirche."""
    west = k.wall(N1, 291.1)
    for z in (2.45, 5.25):
        for u in (2.3, 5.2, 8.1, 11.0, 13.9):
            west.box(u - 1.5, u + 0.62, z + 0.06, z + 0.2, 0, 0.05, (160, 158, 156))
    edge = [(-166.1, 4.4), (-167.6, 9.0), (-168.4, 13.4), (-168.9, 18.0)]
    for p, q in zip(edge, edge[1:]):
        for a, b in split(p, q, 1.0):
            k.bar(a, b, -0.2, 0.17, 0.2, (240, 196, 78), 0.05)
    for i in range(13):
        t = i / 12
        x, z = np.array([-164.9, 5.4]) + np.array([-3.5, 11.8]) * t + (0.28 * (-1) ** i, 0)
        k.bush(float(x), float(z), 1.0 + 0.2 * k.random.random(), (118, 128, 74), 0, None, 0.85)
    k.solid((-165.4, 5.0), (-168.7, 17.0), 0.35)
    for spot in ((-166.2, 3.9), (-167.9, 7.4)):
        post(k, *spot, 1.1, 0.07, STEEL)
        plate(k, "marker", "", spot, np.pi, 0.85, 0.28, 0.9, True, PALE)
    post(k, -165.9, 4.9, 3.1, 0.08, STEEL)
    plate(k, "priority", "", (-165.9, 4.9), np.pi + 0.3, 2.75, 0.66, 0.66, False, GREY)
    street, gable = k.wall(OLD_BARN, 272.6), k.wall(OLD_BARN, 182.1)
    street.vine(5.4, 7.9, 0.1, 2.5, (72, 104, 62), 0.6)
    gable.vine(3.3, 3.8, 0.1, 2.5, (72, 104, 62), 0.4)
    for u, s, bloom in ((1.6, 0.8, None), (2.6, 0.9, None), (4.2, 0.8, (236, 140, 120)), (5.2, 0.85, ROSE)):
        k.bush(*gable.at(u, 0.55), s, HEDGE, 0, bloom)
    gable.sign("plain", "P  Kirche", 0.9, 1.25, 0.6, 0.34)
    covered_stairs(k)


def covered_stairs(k):
    """Überdachte Holztreppe an der Südseite des großen Kirchturms."""
    if "1671643" not in k.houses:
        return
    wall, wood, lead = k.wall("1671643", 179.3, 7.4), (122, 102, 86), (160, 170, 180)
    for i in range(12):
        u = 1.3 + i * 0.4
        wall.box(u, u + 0.44, 0.1 + i * 0.27, 0.17 + i * 0.27, 0.15, 1.35, wood, 0.05)
    for o in (0.15, 1.35):
        wall.beam(1.2, -0.05, 6.1, 3.25, 0.22, wood, o - 0.04, o + 0.04)
    wall.beam(1.2, 0.95, 6.1, 4.25, 0.08, wood, 1.32, 1.4)
    for u in np.arange(1.35, 6.1, 0.3):
        low = -0.05 + (u - 1.2) * 0.673
        wall.box(u - 0.04, u + 0.04, low, low + 1.02, 1.33, 1.37, wood, 0.06)
    for u in (1.1, 3.6, 6.1):
        low, high = -0.3 if u < 2 else (u - 1.2) * 0.673 - 0.1, 2.5 + (u - 0.6) * 0.66
        wall.box(u - 0.07, u + 0.07, low, high, 1.32, 1.46, wood)
    wall.box(6.0, 6.14, -0.3, 3.3, 1.32, 1.46, wood)
    wall.beam(0.3, 2.45, 6.28, 6.4, 0.09, lead, 0, 1.75)
    for o in (0.35, 0.7, 1.05, 1.4):
        wall.beam(0.3, 2.5, 6.28, 6.45, 0.05, (136, 146, 158), o - 0.02, o + 0.02)
    k.solid(wall.at(1.4, 1.35), wall.at(6.1, 1.35), 0.2)
    k.solid(wall.at(2.6, 0.5), wall.at(6.1, 0.5), 0.4)


def long_fence(k):
    """Zaun am Pfarrgarten: Putzsockel mit Pfeilern, dazwischen graubraune Latten, ein Schiebetor und die Garage."""
    for points in LONG_FENCE:
        for p, q in zip(points, points[1:]):
            k.fence([p, q], SLATS, 1.28, 0.42, gap=0.125, wide=0.1)
            for a, b in split(p, q, 2.2):
                k.bar(a, b, -0.3, 0.44, 0.25, RENDER, 0.02)
        for (x, z), (u, v) in zip(points, points[1:] + [points[-2]]):
            pillar(k, x, z, 1.36, RENDER, facing((x, z), (u, v)), 0.38, (206, 198, 182))
    a, b = np.array([-176.25, 84.2]), np.array([-174.1, 84.4])  # das Tor steht offen
    k.fence([a, b], SLATS, 1.25, gap=0.125, wide=0.1)
    yard = k.wall(GARAGE_11, 7.3)
    for u in (1.8, 4.85):
        yard.box(u - 1.25, u + 1.25, -0.1, 2.25, 0, 0.03, (78, 72, 72))
    verge(k.wall(GARAGE_11, 277.3), (122, 86, 66), 0.18, out=0.08)


def pharmacy(k):
    """Apotheke: graue Lisenen, Gurt und Gesims, Rampe mit Geländer, lange Gaube an der Nordseite, ein Schild ohne Logo."""
    west, north, south = k.wall(PHARMACY, 276.4), k.wall(PHARMACY, 6.4), k.wall(PHARMACY, 186.6)
    roof = OBER_LOOKS[PHARMACY][1]
    strips(west, GREY, 0.62)
    strips(north, GREY, 0.62, left=False)
    strips(south, GREY, 0.62, right=False)
    for wall, u0, u1 in ((west, -0.06, west.width + 0.06), (north, north.width - 0.75, north.width + 0.05), (south, -0.05, 0.75)):
        wall.box(u0, u1, 3.42, 3.58, 0, 0.1, GREY)
        wall.box(u0, u1, 3.3, 3.42, 0, 0.06, GREY)
    for wall in (west, north, south):
        wall.box(-0.05, wall.width + 0.05, 6.08, 6.24, 0, 0.1, GREY)
        wall.box(-0.1, wall.width + 0.1, 6.24, 6.42, 0, 0.2, GREY)
    for u, w in ((1.95, 1.9), (4.55, 1.9), (9.85, 1.9)):
        west.box(u - w / 2, u + w / 2, 2.72, 2.84, 0, 0.14, GREY)
    west.sign("letters", "APOTHEKE", 5.9, 3.6, 5.6, 0.44, 0.03)
    north.sign("letters", "A|P|O|T|H|E|K|E", north.width - 1.0, 3.2, 0.34, 2.3, 0.05)
    north.box(north.width - 1.2, north.width - 0.8, 3.15, 5.55, 0, 0.03, PALE)
    hanging_sign(west, 7.9, 2.75, "Apotheke", "pharmacy", 0.95, 0.5)
    sconce(north, north.width - 1.6, 3.5)
    long_dormer(north, 8.4, 1.3, 9.0, 1.15, (150, 100, 74), roof, 5, GLAZED, 3.0)
    low = roof_at(north, 11.6, 4.6)
    if np.isfinite(low):
        north.box(11.2, 12.0, low - 0.6, low + 1.9, -5.0, -4.2, (150, 154, 160))
        north.box(11.1, 12.1, low + 1.9, low + 2.0, -5.1, -4.1, (120, 124, 130))
    skylight(south, 9.8, 2.4, 2.4, 1.3, (70, 82, 110))
    # Rampe von links zur Tür, Podest und Stufen nach rechts
    low, paving = west.soil(6.0), (176, 176, 172)
    west.beam(0.9, low + 0.0, 6.5, 0.37, 0.16, paving, 0, 1.25)
    west.box(6.4, 8.1, low - 0.3, 0.45, 0, 1.25, paving)
    for i in range(2):
        west.box(8.1 + i * 0.34, 8.44 + i * 0.34, low - 0.3, 0.3 - i * 0.15, 0, 1.25, paving)
    for z in (0.5, 0.95):
        west.beam(0.9, low + z, 6.5, 0.45 + z, 0.045, STEEL, 1.18, 1.225)
        west.box(6.5, 7.9, 0.43 + z, 0.475 + z, 1.18, 1.225, STEEL)
    for u in (0.9, 2.8, 4.7, 6.5, 7.9):
        foot = low + (0.45 - low) * min(max((u - 0.9) / 5.6, 0), 1)
        west.box(u - 0.025, u + 0.025, foot, foot + 0.97, 1.18, 1.23, STEEL)
    k.solid(west.at(0.9, 1.2), west.at(7.9, 1.2), 0.12)
    for u, o in ((8.3, 1.7), (11.2, 0.5)):
        x, z = west.at(u, o)
        k.block(x, z, (0.56, 0.62, 0.56), (196, 104, 76), 0, 0, ROD)
        k.block(x, z, (0.64, 0.1, 0.64), (206, 116, 86), 0, 0.56, ROD)
        k.bush(x, z, 0.62, HEDGE, 0.58, GERANIUM)
        k.solids.append([x, z, 0.33])
    west.box(0.14, 0.5, 1.0, 1.5, 0.04, 0.2, (226, 228, 228))  # Briefkasten
    rods(k, [(-180.95, 101.6), (-181.0, 102.7)], 1.3, IRON, knobs=False)
    for x, z in ((-183.0, 117.2), (-185.6, 119.6)):
        pillar(k, x, z, 1.1, SANDY, 0.3, 0.55, stones=True)


def garden_east(k):
    """Garten zwischen Apotheke und Nr. 15: dunkler Lattenzaun auf Sandstein, Efeu, Schaukel, Lebensbäume, Geschwindigkeitsanzeige."""
    for p, q in zip(GARDEN_FENCE, GARDEN_FENCE[1:]):
        k.stones([p, q], 0.32, 0.3, SANDY)
        k.fence([p, q], CHESTNUT, 1.2, 0.3, gap=0.16)
        for t in (0, 0.5):
            x, z = np.array(p) + (np.array(q) - p) * t
            pillar(k, float(x), float(z), 1.2, SANDY, 0.85, 0.42, stones=True)
    k.fence([GARDEN_FENCE[-1], (-198.6, 133.6), (-196.4, 136.0)], CHESTNUT, 1.2, 0.3, gap=0.16)
    pillar(k, *GARDEN_FENCE[-1], 1.2, SANDY, 0.85, 0.42, stones=True)
    a, b = np.array(GARDEN_FENCE[2]), np.array(GARDEN_FENCE[3])
    for t, s in ((0.28, 1.1), (0.5, 1.4), (0.75, 1.0)):
        k.crown(*np.insert(a + (b - a) * t, 1, 0.85), s, IVY, 0.85)
    swing(k, (-188.6, 126.0), 0.5, 2, 2.6, 2.1, (70, 140, 96), "legs")
    for i in range(7):
        column(k, -192.6 + i * 0.75, 129.4 - i * 0.1, 1.15 + 0.1 * (i % 3), 0.5, (96, 132, 62))
    column(k, -186.9, 130.0, 2.9, 1.5, (62, 100, 64))
    spot, turn = (-194.9, 122.4), 2.52  # Anzeige für das Tempo, darüber ein Solarmodul
    post(k, *spot, 3.5, 0.09, STEEL)
    k.put(BOX, spot[0], k.soil(*spot) + 2.65, spot[1], (0.8, 0.8, 0.12), (188, 52, 44), turn)
    k.put(BOX, spot[0], k.soil(*spot) + 2.65, spot[1], (0.7, 0.7, 0.14), (34, 34, 40), turn)
    k.signs.append(["speed", "47", spot[0] + np.sin(turn) * 0.08, k.soil(*spot) + 2.65, spot[1] + np.cos(turn) * 0.08, turn, 0.62, 0.5])
    k.put(BOX, spot[0], k.soil(*spot) + 3.6, spot[1], (0.7, 0.05, 0.5), (46, 56, 84), 0.0, 0.4)


def sage_fifteen(k):
    """Nr. 15: graugrüner Giebel mit langem Balkon, zur Straße ein Vorbau mit schrägen Wangen und der große Blechkamin."""
    gable, street = k.wall(N15, 44.2), k.wall(N15, 314.1)
    verge(gable, (70, 56, 52), 0.24, out=0.12)
    gable.box(0.2, 7.9, 3.0, 3.24, 0, 1.45, (196, 190, 178))
    railing(gable, 0.25, 7.85, 3.18, 1.42, 1.0, (88, 62, 52), gap=0.15)
    for u in (0.6, 3.9, 7.2):
        gable.box(u - 0.07, u + 0.07, 2.75, 2.95, 0, 1.35, (88, 62, 52))
    aerial(gable, 5.5, 0.8)
    hood = (96, 76, 66)
    street.beam(5.0, -0.1, 5.35, 2.95, 0.16, hood, 0, 1.0)
    street.beam(7.3, -0.1, 6.95, 2.95, 0.16, hood, 0, 1.0)
    street.box(4.95, 7.35, 2.85, 3.0, 0, 1.15, (80, 62, 54))
    street.box(5.35, 6.95, 0.1, 2.85, 0, 0.06, (118, 98, 86))
    street.box(5.7, 6.65, 0.15, 2.25, 0.06, 0.09, (88, 62, 52))
    street.box(5.95, 6.4, 1.3, 2.05, 0.09, 0.1, GLAZED)
    street.steps(6.15, 1.5, 0.15, 1)
    low = roof_at(street, 7.9, 1.9)
    if np.isfinite(low):  # Kamin aus Blech
        street.box(7.35, 8.45, low - 0.6, low + 2.3, -2.45, -1.35, (94, 92, 98))
        for i in range(6):
            street.box(7.42 + i * 0.19, 7.47 + i * 0.19, low, low + 2.3, -1.35, -1.32, (70, 68, 74))
        street.box(7.25, 8.55, low + 2.3, low + 2.4, -2.55, -1.25, (70, 68, 74))
    for points in FENCE_15:
        k.fence(points, CHESTNUT, 1.15, 0.12, gap=0.15)
    k.fence([FENCE_15[0][0], (-203.6, 136.2), (-205.0, 138.0)], CHESTNUT, 1.15, 0.12, gap=0.15)
    for (x, z), s, bloom in (((-206.6, 138.4), 1.1, (236, 110, 120)), ((-205.6, 137.0), 0.8, None)):
        k.bush(x, z, s, HEDGE, 0, bloom, 1.3)
    x, z = -201.5, 131.9  # Stromkasten an der Einfahrt
    turn = facing((-200.6, 131.0), (-204.4, 134.9))
    k.block(x, z, (0.75, 1.05, 0.34), (214, 216, 208), turn, -0.05, jitter=0)
    k.block(x, z, (0.82, 0.07, 0.42), (176, 180, 174), turn, 1.0, jitter=0)
    k.block(x + 0.18 * np.sin(turn), z + 0.18 * np.cos(turn), (0.02, 0.9, 0.02), (150, 154, 150), turn, 0.04)
    k.solid((x - 0.25, z + 0.25), (x + 0.25, z - 0.25), 0.3)
    x, z = -203.9, 135.4  # Verkehrsspiegel
    post(k, x, z, 2.1, 0.07, STEEL)
    for size, tone in (((0.86, 0.62, 0.05), PALE), ((0.7, 0.46, 0.07), (186, 212, 222))):
        k.put(BOX, x, k.soil(x, z) + 2.0, z, size, tone, 0.9)
    for du in (-0.3, 0.0, 0.3):
        for dy in (-0.27, 0.27):
            k.put(BOX, x + du * np.cos(0.9) + 0.03 * np.sin(0.9), k.soil(x, z) + 2.0 + dy, z - du * np.sin(0.9) + 0.03 * np.cos(0.9), (0.15, 0.08, 0.03), (206, 58, 46), 0.9)


def area(k):
    have = lambda *names: all(name in k.houses for name in names)
    for spot, way in LAMPS:
        whip(k, *spot, way)
    if have(N2, N4):
        corner_two(k)
        blue_four(k)
    if have(N6, HUT):
        cream_six(k)
        garden_house(k)
    if have(N8, N10, N12, N14):
        green_eight(k)
        salmon_twelve(k)
    dark_sixteen(k)
    if have(FLATS, PORT, SIDE_16):
        yard_sixteen(k)
    if have(N18, STABLE, BARN, "1671892"):
        white_eighteen(k)
    if have(N1, OLD_BARN):
        crossing(k)
    if have(GARAGE_11, PHARMACY):
        long_fence(k)
        pharmacy(k)
    if have(N15):
        garden_east(k)
        sage_fifteen(k)
    if have(*OBER_TRIMS, *OBER_PLINTHS):
        trims(k, OBER_TRIMS, OBER_PLINTHS)
