"""Das Sportgelände am Kuhwasen: Hauptplatz mit Banden, Laufbahn, Allwetterplatz, Sprunggrube, Sandfeld und Trainingsplatz.

Lage und Maße sind von Hand am amtlichen Luftbild (DOP20) abgelesen, auf etwa einen halben Meter genau. Verlauf der Banden und
Zäune und die Höhe der großen Masten stammen aus dem Oberflächenmodell (DOM20). Erfunden sind Farben, Netze und die Werbung.

Alle Zahlen sind Meter östlich und südlich von ANCHOR. Das ist der Startpunkt, aber unabhängig von config.json festgehalten.
"""
import json
import random

import numpy as np
from PIL import Image, ImageDraw

from ground import PALETTE, height_on
from landuse import CODE

ANCHOR = (607279, 5487048)
TARTAN, SLAB, SAND, BAY, PAVER, WHITE, YELLOW, JOINT = range(8)  # Reihenfolge wie TONES in web/sport.js, BAY und JOINT braucht station.py, PAVER waldstrasse.py
PAINT = {TARTAN: (190, 96, 78), SLAB: (222, 212, 194), SAND: (236, 214, 164)}  # Farbe auf der Karte und unter dem gezeichneten Belag
LIFT = {SLAB: 0.012, TARTAN: 0.018, SAND: 0.018, BAY: 0.012, PAVER: 0.012, WHITE: 0.03, YELLOW: 0.03, JOINT: 0.03}


class Frame:
    """Platz mit Mitte und Richtung: u läuft längs, v quer (von oben gesehen rechts von u)."""

    def __init__(self, x, z, dx, dz):
        self.c, self.u = np.array([x, z]), np.array([dx, dz]) / np.hypot(dx, dz)
        self.v = np.array([-self.u[1], self.u[0]])

    def at(self, u, v):
        return self.c + self.u * u + self.v * v

    def rect(self, u0, u1, v0, v1):
        return [self.at(u0, v0), self.at(u1, v0), self.at(u1, v1), self.at(u0, v1)]


MAIN, MAIN_SIZE = Frame(251.1, -259.4, 81.1, 55.45), (98.2, 69.0)
TRAINING, TRAINING_SIZE = Frame(390.85, -249.0, 38.3, 70.4), (80.1, 50.0)
COURT, COURT_SIZE = Frame(334.7, -212.15, 24.6, 32.5), (43.4, 27.7)
TRACK, TRACK_SIZE = Frame(335.5, -244.6, 72.6, 95.5), (119.9, 5.4)
BEACH = Frame(250.25, -325.0, 11.1, -15.4)
PIT = (-31.9, -23.3, -11.7, -4.5)  # Sprunggrube in Koordinaten von COURT: u von, bis, v von, bis

# Banden mit Werbung zum Platz hin: die nördliche Längsseite und um die Ecke die Ostseite. Bei der Trainerbank ist ein Durchgang
BOARDS = [[(229.7, -318.0), (256.4, -299.5)], [(265.0, -293.5), (313.2, -260.2), (313.8, -258.0), (284.0, -214.0)]]
# Geländer: an der Straße (mit Eingang bei den Stufen), am Hang neben der Laufbahn
RAILINGS = [[(196.5, -253.0), (214.1, -240.5), (231.0, -229.6)], [(246.6, -218.9), (258.6, -210.0), (271.4, -199.1)],
            [(293.2, -279.2), (318.9, -260.9)], [(319.6, -258.6), (309.6, -244.2)]]
# Ballfangzäune mit ihrer Höhe
NETS = [([(220.8, -311.0), (187.5, -264.6)], 4.5, 0.2), ([(361.7, -286.6), (383.3, -297.6)], 4.0, 0.9), ([(396.7, -202.6), (429.2, -210.3)], 4.0, 0.9)]
MASTS = [(239.6, -312.8, 10), (276.0, -287.6, 10), (307.9, -289.8, 8), (339.0, -249.6, 10), (301.4, -229.8, 15), (359.0, -252.1, 15.5),
         (372.8, -217.8, 15.5), (369.7, -207.7, 15.5)]
# Steinhaufen an der Böschung: Mitte, halbe Länge, halbe Breite (längs der Bande)
ROCKS = [((305.2, -240.4), 7.0, 1.4), ((294.5, -222.6), 3.0, 2.6)]
# Der Feldweg am Graben steht im Kataster, ist im Luftbild aber zugewachsen
OVERGROWN = [(284, -323), (293, -327), (352, -274), (381, -196), (370, -196), (343, -262), (283, -314)]


def slabs():
    """Gepflasterte Flächen als konvexe Vielecke, ohne Überschneidung mit Laufbahn, Platz und Grube."""
    c, (u0, u1, v0, v1), half = COURT, PIT, COURT_SIZE[1] / 2
    edge = -17.4  # Rand der Laufbahn
    return [
        c.rect(-33.0, u0, edge, -2.3), c.rect(u0, u1, edge, v0), c.rect(u0, u1, v1, -2.3), c.rect(u1, -21.7, edge, -2.3),  # um die Grube
        c.rect(-21.7, -17.3, edge, -half), c.rect(-14.8, 15.8, edge, -half), c.rect(18.2, 24.0, edge, -half),  # zwischen Platz und Laufbahn
        c.rect(21.7, 24.0, -half, half),
        *(TRACK.rect(-TRACK_SIZE[0] / 2 - 0.25, TRACK_SIZE[0] / 2 + 0.25, *v) for v in ((-2.95, -2.7), (2.7, 2.95))),  # Randsteine der Laufbahn
        [(366.6, -208.8), (368.5, -210.0), (374.6, -197.8), (372.2, -201.2)],
        band((293.2, -279.4), (318.6, -261.3), 0.45), band((319.9, -258.8), (309.9, -244.2), 0.4),
        [(310.4, -221.0), (316.7, -226.7), (310.4, -235.0), (305.0, -227.9)],  # Terrasse an der Hütte
        [(288.2, -283.3), (293.3, -290.8), (297.7, -285.7), (292.9, -279.75)],  # Kugelstoßen
        band((299.6, -236.6), (283.8, -212.6), 1.3), band((288.4, -221.0), (303.5, -211.4), 1.3),  # Weg hinter der Bande
    ]


def band(a, b, width):
    a, b = np.array(a, float), np.array(b, float)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.array([-way[1], way[0]]) * width / 2
    return [a - side, b - side, b + side, a + side]


def line(points, tone=WHITE, width=0.12, dash=None):
    """Linienzug als Streifen, mit dash = (Strich, Lücke) gestrichelt."""
    out = []
    for a, b in zip(points, points[1:]):
        a, b = np.array(a, float), np.array(b, float)
        length = np.linalg.norm(b - a)
        way = (b - a) / length
        if dash:
            out += [(tone, band(a + way * t, a + way * min(t + dash[0], length), width)) for t in np.arange(0, length, sum(dash))]
        else:
            out.append((tone, band(a - way * width / 2, b + way * width / 2, width)))
    return out


def arc(f, u, v, radius, start, end, steps=16):
    return [f.at(u + radius * np.cos(t), v + radius * np.sin(t)) for t in np.linspace(start, end, steps + 1)]


def football_lines():
    """Alle Linien des Hauptplatzes nach den Regeln."""
    f, (length, width) = MAIN, MAIN_SIZE
    a, b, out = length / 2, width / 2, []
    out += line([f.at(-a, -b), f.at(a, -b), f.at(a, b), f.at(-a, b), f.at(-a, -b)]) + line([f.at(0, -b), f.at(0, b)])
    out += line(arc(f, 0, 0, 9.15, 0, 2 * np.pi, 40)) + line(arc(f, 0, 0, 0.12, 0, 2 * np.pi, 6), width=0.2)
    for s in (-1, 1):
        for deep, wide in ((16.5, 20.16), (5.5, 9.16)):
            out += line([f.at(s * a, -wide), f.at(s * (a - deep), -wide), f.at(s * (a - deep), wide), f.at(s * a, wide)])
        reach = np.arccos(5.5 / 9.15)  # Bogen am Strafraum um den Elfmeterpunkt
        middle = np.pi if s > 0 else 0
        out += line(arc(f, s * (a - 11), 0, 9.15, middle - reach, middle + reach)) + line(arc(f, s * (a - 11), 0, 0.1, 0, 2 * np.pi, 6), width=0.2)
    return out


def court_lines():
    """Handballfeld in Gelb, die Bahnen zur Sprunggrube und ein Basketballkorbraum quer dazu in Weiß."""
    f, out = COURT, []
    out += line([f.at(-20, -10), f.at(20, -10), f.at(20, 10), f.at(-20, 10), f.at(-20, -10)], YELLOW, 0.08) + line([f.at(0, -10), f.at(0, 10)], YELLOW, 0.08)
    for s in (-1, 1):
        for radius, dash in ((6, None), (9, (0.6, 0.6))):  # Torraum und Freiwurflinie: gerades Stück vor dem Tor, dann Viertelkreise
            points = []
            for t in np.linspace(0, np.pi / 2, 9):
                points.append((s * (20 - radius * np.sin(t)), -1.5 - radius * np.cos(t)))
            points += [(u, -v) for u, v in points[::-1]]
            out += line([f.at(u, v) for u, v in points if abs(v) <= 10.01], YELLOW, 0.08, dash)
        out += line([f.at(s * 13, -0.5), f.at(s * 13, 0.5)], YELLOW, 0.08)
        # Korbraum: die Körbe stehen an den Längsseiten einander gegenüber
        out += line([f.at(-1.8, s * 13.6), f.at(-1.8, s * 8.8), f.at(1.8, s * 8.8), f.at(1.8, s * 13.6)], width=0.06)
        out += line(arc(f, 0, s * 8.8, 1.8, 0, -s * np.pi, 12), width=0.06)
    for v in (-4.9, -6.1, -7.3, -8.5, -9.8, -11.0):
        out += line([f.at(-21.6, v), f.at(12.5, v)], width=0.06)
    return out


def track_lines():
    f, (length, width) = TRACK, TRACK_SIZE
    a, out = length / 2, []
    for lane in range(5):
        v = (lane - 2) * 1.22
        out += line([f.at(-a + (0 if lane in (0, 4) else 17.1), v), f.at(a, v)], width=0.06)
    for mark in (0, 17.1, 42.1, 67.1, 92.1, 117.1):  # Rand, 100-, 75-, 50- und 25-m-Start, Ziel
        out += line([f.at(-a + mark, -2.44), f.at(-a + mark, 2.44)], width=0.1)
    return out


def surfaces():
    """Alles, was auf den Boden gemalt wird: (Ton, konvexes Vieleck)."""
    out = [(SLAB, p) for p in slabs()]
    a, b = COURT_SIZE[0] / 2, COURT_SIZE[1] / 2
    out += [(TARTAN, COURT.rect(-a, a, -b, b)), (TARTAN, COURT.rect(-17.3, -14.8, -17.4, -b)), (TARTAN, COURT.rect(15.8, 18.2, -17.4, -b))]
    a, b = TRACK_SIZE[0] / 2, TRACK_SIZE[1] / 2
    out += [(TARTAN, TRACK.rect(-a, a, -b, b)), (SAND, COURT.rect(*PIT)), (SAND, BEACH.rect(-9.5, 9.5, -6.1, 6.1))]
    out += football_lines() + court_lines() + track_lines() + line(BEACH.rect(-8, 8, -4, 4) + [BEACH.at(-8, -4)], width=0.06)
    return out + line([(291.25 + 1.07 * np.cos(t), -285.0 + 1.07 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 17)], width=0.06)


def to_map(points):
    """Meter östlich und südlich von ANCHOR -> (Ost, Nord)."""
    return np.array(points, float) * (1, -1) + ANCHOR


def present(w):
    """Gibt es das Gelände in diesen Daten? In der künstlichen Testwelt und in anderen Gebieten nicht."""
    grid, spots = w["grid"], to_map([f.c for f in (MAIN, TRAINING, COURT)])
    e0, n0, e1, n1 = grid.bbox
    return all(e0 < e < e1 and n0 < n < n1 and w["classes"][grid.cell(e, n)] == CODE["sport"] for e, n in spots)


def covers(ring):
    """Liegt ein hier beschriebener Platz auf dieser Nutzungsfläche?"""
    mask = Image.new("1", tuple(int(v) for v in np.ptp(ring, axis=0) + 2))
    low = ring.min(axis=0)
    ImageDraw.Draw(mask).polygon([tuple(p - low) for p in ring], fill=1)
    spots = [to_map(f.c) - low for f in (MAIN, TRAINING, COURT)]
    return any(0 <= x < mask.width and 0 <= y < mask.height and mask.getpixel((int(x), int(y))) for x, y in spots)


def open_path(w):
    """Abstandsfeld der Feldwege ohne das zugewachsene Stück am Graben."""
    path = w["fields"]["path"]
    return np.where(w["grid"].fill([to_map(OVERGROWN)]), np.maximum(path, 2), path) if present(w) else path


def no_masts(trees):
    """Die Flutlichtmasten ragen im Oberflächenmodell auf wie dünne Bäume."""
    return trees[[all(np.hypot(*(to_map((x, z)) - t[:2])) > 1.5 for x, z, _ in MASTS) for t in trees]] if len(trees) else trees


def color_ground(w):
    """Malt Beläge, Mähstreifen und abgespielte Stellen in die Grundfarbe, damit auch Karte und Fernsicht stimmen."""
    if not present(w):
        return
    grid, base = w["grid"], w["base"]
    for name, rings in w["areas"]:
        if name == "sport" and covers(np.asarray(rings[0])):
            base[grid.fill(rings[:1]) & (w["classes"] == CODE["sport"])] = PALETTE["lawn"]
    a, b = MAIN_SIZE[0] / 2, MAIN_SIZE[1] / 2
    base[grid.fill([to_map(MAIN.rect(-a - 2, a + 2, -b - 2, b + 2))])] = PALETTE["sport"]
    for i, u in enumerate(np.linspace(-a, a, 19)[:-1]):
        if i % 2:
            base[grid.fill([to_map(MAIN.rect(u, u + 2 * a / 18, -b, b))])] = np.array(PALETTE["sport"]) * (0.92, 0.94, 0.92)
    a, b = TRAINING_SIZE[0] / 2, TRAINING_SIZE[1] / 2
    base[grid.fill([to_map(TRAINING.rect(-a - 2, a + 2, -b, b))])] = np.array(PALETTE["sport"]) * (1.06, 1.0, 1.0)
    for frame, u, v, reach in ((TRAINING, -a + 4, 0, 5), (TRAINING, a - 4, 0, 5), (TRAINING, 0, 0, 8), (MAIN, -45, 0, 3.5), (MAIN, 45, 0, 3.5)):
        e, n = to_map(frame.at(u, v))
        r0, c0 = grid.cell(e, n)
        k = int(reach * 2.5 * grid.res)
        rows, cols = np.ogrid[-k:k + 1, -k:k + 1]
        worn = np.exp(-(rows ** 2 + cols ** 2) / (reach * grid.res) ** 2)[..., None] * 0.55
        spot = base[r0 - k:r0 + k + 1, c0 - k:c0 + k + 1]
        spot[:] = spot * (1 - worn) + np.array(PALETTE["meadow3"]) * worn
    for tone, shape in surfaces():
        if tone in PAINT:
            base[grid.fill([to_map(shape)])] = PAINT[tone]


def claim(s):
    """Hält die Plätze frei. Tore, Bänke und Banden stecken im Oberflächenmodell und gälten sonst als Büsche."""
    if not present(s.w):
        return
    a, b = MAIN_SIZE[0] / 2, MAIN_SIZE[1] / 2
    shapes = [MAIN.rect(-a - 3, a + 3, -b - 1, b + 1), TRAINING.rect(-42.5, 42.5, -22, 22)]
    shapes += [p for tone, p in surfaces() if tone in PAINT]
    shapes += [band(p, q, 1.6) for lines in (BOARDS, RAILINGS, [n[0] for n in NETS]) for points in lines for p, q in zip(points, points[1:])]
    shapes += [band((257.5, -300.9), (263.6, -296.6), 3.5), band((231.5, -228.3), (243.5, -219.6), 3), band((190, -265.5), (193.5, -270), 3),
               band((267.0, -201.2), (271.5, -197.8), 3)]
    s.taken |= s.grid.fill([to_map(p) for p in shapes])
    s.turf = s.grid.fill([to_map(p) for p in shapes[:2]])  # hier wächst trotzdem Rasen


def equip(s):
    """Stellt Tore, Masten, Zäune, Bänke und Netze auf."""
    if not present(s.w):
        return
    s.fields = {**s.fields, "path": open_path(s.w)}

    def put(kind, x, z, toward=None, angle=0.0, **more):
        """toward: Richtung (Ost, Süd), in die die Vorderseite zeigt."""
        s.put(kind, *to_map((x, z)), float(np.arctan2(toward[0], toward[1])) if toward is not None else angle, **more)

    def fence(kind, points, step, high=1.0, tone=0.5):
        for p, q in zip(points, points[1:]):
            p, q = np.array(p, float), np.array(q, float)
            count = max(1, round(np.linalg.norm(q - p) / step))
            for i in range(count):
                a, b = p + (q - p) * i / count, p + (q - p) * (i + 1) / count
                (e0, n0), (e1, n1) = to_map(a), to_map(b)
                z = height_on(s.w["surface"], s.bbox, np.array([e0, e1]), np.array([n0, n1]))
                s.put(kind, (e0 + e1) / 2, (n0 + n1) / 2, float(np.arctan2(n1 - n0, e1 - e0)), float(np.linalg.norm(b - a)), high, float(z[1] - z[0]), tone)

    a, b = MAIN_SIZE[0] / 2, MAIN_SIZE[1] / 2
    for sign in (-1, 1):
        put("biggoal", *MAIN.at(sign * a, 0), -MAIN.u * sign)
        put("goal", *TRAINING.at(sign * TRAINING_SIZE[0] / 2, 0), -TRAINING.u * sign)
        put("handgoal", *COURT.at(sign * 20, 0), -COURT.u * sign)
        put("hoop", *COURT.at(0, sign * 14.7), -COURT.v * sign)
        for side in (-1, 1):
            put("flag", *MAIN.at(sign * a, side * b), MAIN.u)
    put("goal", 191.7, -267.8, (0.83, 0.56), tone=0.5)  # abgestellte Trainingstore
    put("goal", 269.2, -199.5, (0.57, -0.82), tone=0.5)
    put("beachnet", *BEACH.c, BEACH.u)
    put("dugout", 260.6, -299.0, MAIN.v)
    for p, q in (((232.4, -227.0), (242.4, -219.9)), ((252.8, -213.0), (259.0, -208.4))):
        way = np.subtract(q, p)
        length = float(np.hypot(*way))
        put("stand", *np.mean([p, q], axis=0), (way[1], -way[0]), size=length)
    for x, z, high in MASTS:
        look = MAIN.c if x < 305 else COURT.c if x < 345 else TRAINING.c
        put("mast", x, z, look - (x, z), high=high / 10)
    rng, slope = random.Random(17), Frame(0, 0, *MAIN.v)
    for (x, z), long, wide in ROCKS:
        for _ in range(round(long * wide * 3)):
            r, t = np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
            put("rock", *((x, z) + slope.at(r * np.cos(t) * long, r * np.sin(t) * wide)), angle=rng.uniform(0, 6.28), size=rng.uniform(0.6, 1.4), high=rng.uniform(0.6, 1.3), tone=rng.random())
    for points in RAILINGS:
        fence("railing", points, 2.5)
    for points, high, tone in NETS:
        fence("net", points, 2.5, high / 4, tone)


def clip(poly, axis, limit, keep_above):
    """Schneidet ein konvexes Vieleck an axis · p = limit ab."""
    out, side = [], [(p @ axis - limit) * (1 if keep_above else -1) for p in poly]
    for i, p in enumerate(poly):
        q, a, b = poly[(i + 1) % len(poly)], side[i], side[(i + 1) % len(poly)]
        if a >= 0:
            out.append(p)
        if (a > 0 > b) or (a < 0 < b):
            out.append(p + (q - p) * a / (a - b))
    return out


def drape(poly, bbox):
    """Zerlegt ein konvexes Vieleck (Ost, Nord) entlang der gezeichneten Geländedreiecke, damit es überall genau aufliegt."""
    cells = np.column_stack([(poly[:, 0] - bbox[0] - 0.5) / 2, (bbox[3] - poly[:, 1] - 0.5) / 2])
    x, y, both, tris = np.array([1.0, 0]), np.array([0, 1.0]), np.array([1.0, 1.0]), []
    for i in range(int(np.floor(cells[:, 0].min())), int(np.ceil(cells[:, 0].max()))):
        strip = clip(clip(list(cells), x, i, True), x, i + 1, False)
        if len(strip) < 3:
            continue
        for j in range(int(np.floor(min(p[1] for p in strip))), int(np.ceil(max(p[1] for p in strip)))):
            cell = clip(clip(strip, y, j, True), y, j + 1, False)
            for upper in (True, False):
                part = clip(cell, both, i + j + 1, upper) if len(cell) > 2 else []
                tris += [(part[0], part[k], part[k + 1]) for k in range(1, len(part) - 1)]
    tris = np.array(tris).reshape(-1, 3, 2)
    return np.stack([tris[..., 0] * 2 + bbox[0] + 0.5, bbox[3] - 0.5 - tris[..., 1] * 2], axis=-1)


def write_sport(w, out, more=()):
    """Schreibt courts.bin (x, y, z, Ton je Ecke) und sport.json mit den Banden [x, y, z, Drehung, Länge, Anstieg]. more: weitere Flächen wie in surfaces."""
    here, origin, bbox, surface = present(w), w["origin"], w["grid"].bbox, w["surface"]
    rows = []
    for tone, shape in [*(surfaces() if here else []), *more]:
        tris = drape(to_map(shape), bbox)
        (x1, y1), (x2, y2) = (tris[:, 1] - tris[:, 0]).T, (tris[:, 2] - tris[:, 0]).T
        turn = x1 * y2 - y1 * x2
        tris = tris[np.abs(turn) > 1e-6]
        turn = turn[np.abs(turn) > 1e-6]
        tris[turn < 0] = tris[turn < 0][:, ::-1]  # von oben sichtbar
        h = height_on(surface, bbox, tris[..., 0], tris[..., 1]) + LIFT[tone]
        rows.append(np.stack([tris[..., 0] - origin[0], h - origin[2], origin[1] - tris[..., 1], np.full(h.shape, tone)], axis=-1).reshape(-1, 4))
    (np.concatenate(rows) if rows else np.zeros((0, 4))).astype("<f4").tofile(out / "courts.bin")
    boards = []
    for p, q in [pair for points in BOARDS if here for pair in zip(to_map(points), to_map(points)[1:])]:
        count = round(np.linalg.norm(q - p) / 3)
        ends = p + (q - p) * np.linspace(0, 1, count + 1)[:, None]
        z = height_on(surface, bbox, *ends.T) - origin[2]
        way = (q - p) / np.linalg.norm(q - p)
        turn = float(np.arctan2(way[1], way[0]))  # die Vorderseite zeigt damit rechts von der Laufrichtung der Punkte, zum Platz
        for a, b, za, zb in zip(ends, ends[1:], z, z[1:]):
            m = (a + b) / 2
            boards.append([round(float(v), 3) for v in (m[0] - origin[0], (za + zb) / 2, origin[1] - m[1], turn, np.linalg.norm(b - a), zb - za)])
    (out / "sport.json").write_text(json.dumps({"boards": boards}), encoding="utf-8")
    return len(boards)
