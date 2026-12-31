"""Der Spielplatz am Kuhwasen und der Vorplatz der Festhalle daneben.

Der Hügel steckt im Geländemodell, helle Kiesflächen sind im Luftbild zwischen den Bäumen zu sehen. Welche Geräte es gibt und wie sie
aussehen, ist an Ansichten abgelesen (keine Bilder im Repo). Welches Gerät auf welcher Fläche steht, ist aus den Blickrichtungen geschätzt.

Alle Zahlen sind Meter östlich und südlich von ANCHOR, unabhängig von config.json.
"""
import numpy as np

from ground import field_from_mask
from landmarks import BOX, CONCRETE, GERANIUM, HEDGE, OAK, RING, ROD, ROOF, STEEL, VIOLET
from sport import COURT, COURT_SIZE, PIT, TRACK, TRACK_SIZE, open_path, present, to_map

PANEL, POST, LARCH, SHINGLE = (170, 174, 172), (146, 156, 158), (206, 148, 92), (150, 128, 112)
CHUTE, DARK, GREEN, ROPE = (206, 214, 208), (74, 82, 86), (58, 92, 74), (92, 84, 76)
RED, BLUE, YELLOW, RUBBER = (206, 70, 58), (62, 96, 168), (240, 192, 72), (70, 72, 78)


def blob(x, z, a, b, turn=0.0, seed=0):
    """Kiesfläche mit unregelmäßigem Rand: Mitte, halbe Länge, halbe Breite, Drehung."""
    t = np.linspace(0, 2 * np.pi, 25)[:-1]
    r = 1 + 0.09 * np.sin(2 * t + seed) + 0.07 * np.sin(3 * t + 2.3 * seed)
    u, v = a * r * np.cos(t), b * r * np.sin(t)
    return [(float(x + p * np.cos(turn) - q * np.sin(turn)), float(z + p * np.sin(turn) + q * np.cos(turn))) for p, q in zip(u, v)]


CASTLE, FORT, WHEEL = (369.4, -150.6), (355.0, -141.6), (358.6, -150.6)
TODDLER, SWINGS = (383.6, -149.2), (391.2, -153.2)
RIDE = ((346.2, -138.8), (353.4, -163.6))  # Seilbahn: vom Hügel hinaus zur Wiese
RIDERS = [((364.6, -141.4), 0.7, BLUE, YELLOW), ((361.6, -136.4), -0.5, RED, YELLOW)]
BENCHES = [((362.6, -156.3), 2.75), ((349.6, -146.4), 2.0), ((378.4, -146.0), -1.3), ((386.6, -156.6), 3.0)]
GRAVEL = [blob(*CASTLE, 8.0, 5.6, 0.25, 1), blob(*FORT, 5.6, 3.9, 0.45, 2), blob(*SWINGS, 4.2, 3.0, 0.2, 3), blob(*TODDLER, 2.0, 1.5, 0.2, 4),
          blob(RIDE[1][0], RIDE[1][1], 2.4, 1.8, 0, 5)]

PLATE = [(WHEEL[0] + 2.8 * np.cos(a), WHEEL[1] + 2.8 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]]


def strip(p, q, half):
    p, q = np.array(p), np.array(q)
    side = np.array([q[1] - p[1], p[0] - q[0]]) / np.hypot(*(q - p)) * half
    return [tuple(v) for v in (p - side, q - side, q + side, p + side)]


RUN = strip((330.5, -33.0), (338.5, -47.5), 2.6)  # hier schneidet die Fritz-Strecke (web/fritz.js) eine Ecke der Bahnhofstraße
FREE = [*GRAVEL, blob(*WHEEL, 3.0, 3.0), strip(*RIDE, 2.2), RUN]  # hier steht weder ein Baum noch etwas Erfundenes


def keep_clear(w):
    """Abstand zu den Flächen, auf denen kein Stamm stehen darf: Spielgeräte, Allwetterplatz, Laufbahn, Sprunggrube."""
    if not present(w):
        return np.full(w["grid"].shape, 99.0, np.float32)
    whole = lambda frame, size: frame.rect(-size[0] / 2, size[0] / 2, -size[1] / 2, size[1] / 2)
    courts = [whole(COURT, COURT_SIZE), COURT.rect(*PIT), whole(TRACK, TRACK_SIZE)]
    return field_from_mask(w["grid"].fill([to_map(ring) for ring in (*FREE, *courts)]), 0.5)


def add_grounds(w):
    """Ergänzt die gezeichneten Wege um die Kiesflächen und das Pflaster um den Platz unter dem Karussell."""
    w["paths"] = open_path(w)
    if present(w):
        for name, rings in (("paths", GRAVEL), ("paving", [PLATE])):
            w[name] = np.minimum(w[name], field_from_mask(w["grid"].fill([to_map(ring) for ring in rings]), 0.8))


class Spot:
    """Rechnet in einem eigenen Winkel um einen Punkt: u nach rechts und v nach vorn (von vorn gesehen), y über dem Boden in der Mitte."""

    def __init__(self, kit, at, turn, base=None):
        self.kit, (self.x, self.z), self.turn = kit, at, turn
        self.base = kit.soil(*at) if base is None else base
        self.cos, self.sin = np.cos(turn), np.sin(turn)

    def at(self, u, v):
        return self.x + u * self.cos + v * self.sin, self.z - u * self.sin + v * self.cos

    def box(self, u0, u1, y0, y1, v0, v1, color, jitter=0.0, shape=BOX):
        x, z = self.at((u0 + u1) / 2, (v0 + v1) / 2)
        self.kit.put(shape, x, self.base + (y0 + y1) / 2, z, (u1 - u0, y1 - y0, v1 - v0), color, self.turn, jitter=jitter)

    def beam(self, p, q, thick, color, high=None, round_=False):
        """Balken, Platte oder Stange zwischen zwei Punkten (u, y, v)."""
        (x0, z0), (x1, z1) = self.at(p[0], p[2]), self.at(q[0], q[2])
        flat, rise = np.hypot(x1 - x0, z1 - z0), q[1] - p[1]
        turn, roll, long = np.arctan2(z0 - z1, x1 - x0) if flat > 1e-6 else self.turn, np.arctan2(rise, flat), np.hypot(flat, rise)
        size = (thick, long, thick) if round_ else (long, high or thick, thick)
        self.kit.put(ROD if round_ else BOX, (x0 + x1) / 2, self.base + (p[1] + q[1]) / 2, (z0 + z1) / 2, size, color, float(turn), float(roll - (np.pi / 2 if round_ else 0)))

    def boards(self, a, b, y0, y1, color=LARCH, gap=0.15):
        """Senkrechte Bretter zwischen zwei Punkten (u, v)."""
        a, b = np.array(a, float), np.array(b, float)
        count = max(1, round(np.linalg.norm(b - a) / gap))
        for i in range(count):
            p, q = a + (b - a) * (i + 0.08) / count, a + (b - a) * (i + 0.92) / count
            self.beam((p[0], (y0 + y1) / 2, p[1]), (q[0], (y0 + y1) / 2, q[1]), 0.03, tuple(c * self.kit.random.uniform(0.9, 1.06) for c in color), y1 - y0)

    def panel(self, a, b, y0, y1, color=PANEL):
        self.beam((a[0], (y0 + y1) / 2, a[1]), (b[0], (y0 + y1) / 2, b[1]), 0.05, color, y1 - y0)

    def solid(self, a, b, radius=0.12):
        self.kit.solid(self.at(*a), self.at(*b), radius)

    def corners(self, u, v, half):
        return [(u - half, v - half), (u + half, v - half), (u + half, v + half), (u - half, v + half)]

    def tower(self, u, v, half, deck, top, crown, battlement=True):
        """Vier Pfosten mit Boden und Zinnenkranz oder Spitzdach."""
        ring = self.corners(u, v, half)
        for a in ring:
            self.box(a[0] - 0.05, a[0] + 0.05, -0.3, top, a[1] - 0.05, a[1] + 0.05, POST)
        self.box(u - half, u + half, deck - 0.09, deck, v - half, v + half, LARCH)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            a, b = np.array(a), np.array(b)
            self.panel(a, b, top - crown, top)
            for i in range(3 if battlement else 0):
                self.panel(a + (b - a) * (i * 0.4), a + (b - a) * (i * 0.4 + 0.2), top, top + 0.16)
            for i in range(3):  # Bögen unter dem Kranz
                self.panel(a + (b - a) * (i / 3 + 0.02), a + (b - a) * (i / 3 + 0.1), top - crown - 0.14, top - crown)
        if not battlement:
            self.box(u - half - 0.24, u + half + 0.24, top, top + half * 1.25, v - half - 0.24, v + half + 0.24, SHINGLE, shape=ROOF)
        return ring

    def slide(self, u, v, high, long, wide, color=CHUTE):
        """Rutsche in Richtung u: Rinne mit zwei Wangen und flachem Auslauf."""
        for (u0, y0), (u1, y1) in (((u, high), (u + 0.35, high)), ((u + 0.35, high), (u + long, 0.32)), ((u + long, 0.32), (u + long + 0.7, 0.28))):
            self.beam((u0, y0, v), (u1, y1, v), wide, color, 0.05)
            for side in (-1, 1):
                self.beam((u0, y0 + 0.09, v + side * wide / 2), (u1, y1 + 0.09, v + side * wide / 2), 0.05, color, 0.24)
        self.box(u + long + 0.55, u + long + 0.63, -0.1, 0.28, v - 0.1, v + 0.1, POST)
        self.solid((u + 0.4, v), (u + long + 0.6, v), 0.3)


def castle(k):
    """Ritterburg: Turm mit Zinnen, Torhaus mit Zugbrücke, Turm mit Spitzdach, Hängebrücke und Rutschenturm."""
    s, h = Spot(k, CASTLE, -0.26), 0.68
    s.tower(-3.0, 0, h, 1.9, 3.75, 0.5)
    s.tower(-0.4, 0, h, 1.9, 4.1, 0.6, battlement=False)
    s.tower(2.9, -0.7, h, 2.2, 4.3, 0.55)
    for front in (h, -h):  # Torhaus zwischen den ersten Türmen
        s.boards((-3.0 + h, front), (-0.4 - h, front), 1.95, 2.65)
        s.panel((-3.0 + h, front), (-0.4 - h, front), 2.65, 2.85)
    s.box(-3.0 + h, -0.4 - h, 1.81, 1.9, -h, h, LARCH)
    for side in (-1, 1):
        s.panel((-1.7 + side * 0.62, h), (-1.7 + side * 0.36, h), 0.2, 1.8)
    s.panel((-2.3, h), (-1.1, h), 1.35, 1.8)
    s.box(-1.9, -1.5, 2.05, 2.6, h + 0.02, h + 0.06, (250, 246, 236))  # Wappen
    s.box(-1.9, -1.7, 2.32, 2.6, h + 0.05, h + 0.08, RED)
    s.box(-1.7, -1.5, 2.05, 2.32, h + 0.05, h + 0.08, RED)
    s.box(-2.36, -1.04, 0.16, 0.24, -h, h, LARCH)
    s.beam((-1.7, 0.2, h), (-1.7, 0.02, h + 2.1), 1.1, LARCH, 0.07)  # Zugbrücke mit Seilen
    for side in (-1, 1):
        s.beam((-1.7 + side * 0.5, 1.95, h), (-1.7 + side * 0.5, 0.06, h + 2.0), 0.035, ROPE, round_=True)
    for u, sides in ((-3.0, ((0, 1), (3, 0), (2, 3))), (-0.4, ((0, 1), (2, 3)))):  # Bretterwände oben und unten
        ring = s.corners(u, 0, h)
        for a, b in sides:
            s.boards(ring[a], ring[b], 0.35, 1.1)
            s.boards(ring[a], ring[b], 1.95, 2.7)
    for u, y in ((-3.0, 2.72), (-0.4, 2.72)):  # Fenster in den Türmen
        s.panel((u - 0.28, h), (u + 0.28, h), y - 0.05, y + 0.55, LARCH)
        s.box(u - 0.15, u + 0.15, y + 0.06, y + 0.42, h + 0.02, h + 0.05, (222, 226, 220))
    for i in range(7):  # Hängebrücke
        u = -0.4 + h + 0.12 + i * 0.31
        s.box(u, u + 0.2, 1.86 - 0.12 * np.sin((i + 0.5) / 7 * np.pi) + 0.04 * i, 1.93 - 0.12 * np.sin((i + 0.5) / 7 * np.pi) + 0.04 * i, -0.75, 0.05, LARCH, 0.08)
    for v in (-0.78, 0.08):
        for y in (2.35, 2.75):
            s.beam((-0.4 + h, y, v), (2.9 - h, y + 0.2, v), 0.04, ROPE, round_=True)
    ring = s.corners(2.9, -0.7, h)
    for a, b in ((0, 1), (2, 3)):
        s.boards(ring[a], ring[b], 2.25, 3.0)
    s.panel(ring[2], ring[3], 0.3, 1.1)
    s.slide(2.9 + h, -0.7, 2.2, 3.5, 0.56)
    for i in range(5):  # Kletternetz am Zinnenturm
        s.beam((-3.0 - h - 1.1 + i * 0.22, 0.25 + i * 0.36, -0.5), (-3.0 - h - 1.1 + i * 0.22, 0.25 + i * 0.36, 0.5), 0.045, ROPE, round_=True)
    for v in (-0.5, 0, 0.5):
        s.beam((-3.0 - h - 1.25, -0.1, v), (-3.0 - h, 1.95, v), 0.09 if v else 0.045, LARCH if v else ROPE)
    s.box(2.9 - h - 0.7, 2.9 - h - 0.64, -0.2, 3.1, 0.5, 0.56, STEEL, shape=ROD)  # Stange zum Hinabrutschen
    for a, b in (((-3.7, -0.7), (0.3, -0.7)), ((-3.7, 0.7), (-2.3, 0.7)), ((-1.1, 0.7), (0.3, 0.7)), ((-3.7, -0.7), (-3.7, 0.7)), ((0.3, -0.7), (0.3, 0.7)),
                 ((-2.3, 0.75), (-1.1, 0.75)), ((-4.6, -0.4), (-4.6, 0.4)), ((2.2, -1.4), (3.6, -1.4)), ((2.2, 0), (3.6, 0)), ((3.6, -1.4), (3.6, 0)), ((2.2, -1.4), (2.2, 0))):
        s.solid(a, b)


def fort(k):
    """Kleine Burg für die Jüngsten: Turm mit Spitzdach, Kriechröhre, Rampen und kurze Rutsche."""
    s, h = Spot(k, FORT, 0.12), 0.62
    ring = s.tower(0, 0, h, 0.75, 2.55, 0.5, battlement=False)
    s.boards(ring[0], ring[1], 0.8, 1.4, OAK)
    s.boards((h, -h), (h, -0.3), 0.8, 1.4, OAK)
    s.beam((-h - 0.95, 1.12, 0), (-h, 1.12, 0), 0.78, CHUTE, round_=True)  # Kriechröhre zur Plattform nebenan
    for u in (-h - 0.95, -h):
        s.panel((u, -h), (u, h), 0.68, 1.6)
    s.box(-h - 1.95, -h - 0.95, 0.66, 0.75, -h, h, LARCH)
    for u, v in ((-h - 1.95, -h), (-h - 1.95, h), (-h - 0.95, -h), (-h - 0.95, h)):
        s.box(u - 0.05, u + 0.05, -0.3, 1.7, v - 0.05, v + 0.05, POST)
    s.boards((-h - 1.95, -h), (-h - 0.95, -h), 0.8, 1.45, OAK)
    s.boards((-h - 1.95, -h), (-h - 1.95, h), 0.8, 1.45, OAK)
    s.beam((-0.34, 0.72, h), (-0.34, 0.0, h + 1.05), 0.6, DARK, 0.05)  # Rampe mit Trittleisten
    for i in range(4):
        t = (i + 0.6) / 4.4
        s.beam((-0.6, 0.77 - 0.72 * t, h + 1.05 * t), (-0.08, 0.77 - 0.72 * t, h + 1.05 * t), 0.07, LARCH, round_=True)
    s.beam((0.34, 0.72, h), (0.34, 0.0, h + 0.75), 0.58, DARK, 0.05)  # Kletterwand mit Griffen
    for u, t, color in ((0.2, 0.25, GREEN), (0.46, 0.4, BLUE), (0.22, 0.6, RED), (0.46, 0.78, YELLOW)):
        x, z = s.at(u, h + 0.75 * t)
        k.put(BOX, x, s.base + 0.76 - 0.72 * t, z, (0.09, 0.08, 0.09), color, s.turn + 0.5)
    s.slide(h, 0.1, 0.75, 1.5, 0.46)
    for a, b in (((-h - 2.0, -h), (h, -h)), ((-h - 2.0, h), (h, h)), ((-h - 2.0, -h), (-h - 2.0, h)), ((h, -h), (h, h)), ((-0.5, h + 0.6), (0.5, h + 0.5))):
        s.solid(a, b)


def cable_ride(k):
    """Doppelte Seilbahn: zwei Stahlböcke, durchhängende Seile und je ein Teller zum Draufsetzen."""
    (x0, z0), (x1, z1) = RIDE
    long, turn = np.hypot(x1 - x0, z1 - z0), float(np.arctan2(z0 - z1, x1 - x0))
    s = Spot(k, RIDE[0], turn)
    end, high = k.soil(x1, z1) - s.base, 3.1
    for u, foot in ((0.0, 0.0), (long, end)):
        for side in (-1, 1):
            for lean in (-1, 1):
                p, q = s.at(u + lean * 1.25, side * 2.0), (u, foot + high, side * 1.55)
                s.beam((u + lean * 1.25, k.soil(*p) - s.base - 0.15, side * 2.0), q, 0.13, DARK, round_=True)
                k.solids.append([*(float(v) for v in p), 0.12])
        s.beam((u, foot + high, -1.6), (u, foot + high, 1.6), 0.14, DARK, round_=True)
    drop = lambda t: high + (end - 0.25) * t - 0.55 * 4 * t * (1 - t)
    for side, t in ((-1, 0.09), (1, 0.62)):
        for i in range(8):
            a, b = i / 8, (i + 1) / 8
            s.beam((a * long, drop(a), side), (b * long, drop(b), side), 0.035, DARK, round_=True)
        x, z = s.at(t * long, side)
        ground, top = k.soil(x, z), s.base + drop(t)
        low = ground + 0.55
        k.put(BOX, x, top - 0.02, z, (0.34, 0.16, 0.1), YELLOW, turn)
        k.put(ROD, x, (top + low) / 2, z, (0.05, top - low, 0.05), DARK)
        k.put(ROD, x, low, z, (0.36, 0.09, 0.36), RUBBER)
    # Anlauf aus Brettern auf dem Hügel
    s.box(-0.5, 0.9, -0.1, 0.08, -1.3, 1.3, OAK)


def carousel(k):
    """Drehscheibe mit Geländer."""
    s = Spot(k, WHEEL, 0.3)
    s.box(-0.95, 0.95, 0.12, 0.2, -0.95, 0.95, STEEL, shape=ROD)
    s.box(-0.07, 0.07, 0.0, 0.85, -0.07, 0.07, STEEL, shape=ROD)
    s.box(-0.3, 0.3, 0.8, 0.86, -0.3, 0.3, STEEL, shape=ROD)
    around = [(0.9 * np.cos(a), 0.9 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)]
    for i, (a, b) in enumerate(zip(around, around[1:])):
        s.beam((a[0], 0.2, a[1]), (a[0], 0.95, a[1]), 0.045, STEEL, round_=True)
        for y in (0.6, 0.95) if i != 2 else ():
            s.beam((a[0], y, a[1]), (b[0], y, b[1]), 0.045, STEEL, round_=True)
        if i % 3:
            s.beam((a[0] * 0.8, 0.48, a[1] * 0.8), (b[0] * 0.8, 0.48, b[1] * 0.8), 0.26, GREEN, 0.05)
    k.solids += [[*(float(v) for v in s.at(0.55 * np.cos(a), 0.55 * np.sin(a))), 0.42] for a in np.linspace(0, 2 * np.pi, 7)[:-1]]


def swing(k, at, turn, seats, wide, high, color, frame, seat=RUBBER):
    """Schaukel. frame: "legs" mit schrägen Beinen, "gate" mit zwei Pfosten. Ohne seat fehlen die Sitze, die zeichnet dann web/swing.js."""
    s, half = Spot(k, at, turn), wide / 2
    s.beam((-half, high, 0), (half, high, 0), 0.1, color, round_=True)
    for u in np.linspace(-half, half, seats + 1) if frame == "legs" else (-half, half):
        for v in (-0.85, 0.85) if frame == "legs" else (0,):
            s.beam((u, -0.2, v), (u, high, 0), 0.1 if frame == "legs" else 0.13, color, round_=True)
            k.solids.append([*(float(c) for c in s.at(u, v)), 0.12])
    for i in range(seats if seat else 0):
        u, back = -half + wide * (i + 0.5) / seats, 0.22 * (-1) ** i
        for side in (-0.21, 0.21):
            s.beam((u + side, high, 0), (u + side, 0.5, back), 0.025, STEEL, round_=True)
        s.box(u - 0.25, u + 0.25, 0.46, 0.52, back - 0.1, back + 0.1, seat)
        if frame == "gate":  # Kleinkindersitz mit Bügel
            s.box(u - 0.25, u + 0.25, 0.62, 0.78, back + 0.1, back + 0.15, RED)
            s.box(u - 0.25, u + 0.25, 0.5, 0.78, back - 0.15, back - 0.1, RED)


def rider(k, at, turn, body, mane):
    """Federtier: Pferd auf einer gelben Spirale."""
    s = Spot(k, at, turn)
    s.box(-0.25, 0.25, -0.1, 0.04, -0.25, 0.25, CONCRETE)
    for i in range(4):
        x, z = s.at(0, 0)
        k.put(ROD, x, s.base + 0.09 + i * 0.1, z, (0.24, 0.05, 0.24), YELLOW, i)
    s.box(-0.42, 0.34, 0.46, 0.74, -0.03, 0.03, body)
    s.beam((0.2, 0.62, 0), (0.42, 1.0, 0), 0.06, body, 0.24)
    s.box(0.34, 0.64, 0.9, 1.08, -0.035, 0.035, body)
    s.beam((0.1, 0.78, 0), (0.3, 1.12, 0), 0.07, mane, 0.08)
    s.beam((-0.42, 0.7, 0), (-0.62, 0.5, 0), 0.05, mane, 0.12)
    s.box(-0.22, 0.12, 0.74, 0.8, -0.14, 0.14, mane)
    s.box(0.2, 0.24, 0.84, 0.88, -0.2, 0.2, DARK)
    s.box(-0.02, 0.02, 0.4, 0.44, -0.24, 0.24, DARK)
    k.solids.append([float(at[0]), float(at[1]), 0.35])


def bench(k, at, turn, tone=LARCH):
    s = Spot(k, at, turn)
    for u in (-0.7, 0.7):
        s.box(u - 0.05, u + 0.05, -0.2, 0.42, -0.2, 0.2, DARK)
        s.beam((u, 0.4, -0.2), (u, 0.88, -0.32), 0.06, DARK)
    for v in (-0.13, 0.02, 0.17):
        s.box(-0.95, 0.95, 0.42, 0.47, v - 0.06, v + 0.06, tone, 0.05)
    for y, v in ((0.62, -0.23), (0.8, -0.27)):
        s.box(-0.95, 0.95, y - 0.06, y + 0.06, v - 0.02, v + 0.02, tone, 0.05)
    s.solid((-0.8, 0), (0.8, 0), 0.25)


def forecourt(k):
    """Vor dem Haupteingang der Festhalle: Fahrradständer, Bänke, Schaukasten und Blumenkübel. Aufstellung frei nach dem Luftbild."""
    stand = Spot(k, (286.0, -139.9), 0.62)
    for i in range(7):
        u = (i - 3) * 0.62
        x, z = stand.at(u, 0)
        k.put(RING, x, k.soil(x, z) + 0.34, z, (0.86, 0.95, 0.9), STEEL, stand.turn + np.pi / 2)
    stand.beam((-2.1, 0.06, 0.36), (2.1, 0.06, 0.36), 0.06, STEEL)
    stand.beam((-2.1, 0.06, -0.36), (2.1, 0.06, -0.36), 0.06, STEEL)
    stand.solid((-1.9, 0), (1.9, 0), 0.3)
    bench(k, (290.4, -144.2), 0.95)
    bench(k, (280.9, -136.0), 0.62)
    board = Spot(k, (299.6, -145.6), -0.5)
    for u in (-0.6, 0.6):
        board.box(u - 0.04, u + 0.04, -0.2, 2.0, -0.04, 0.04, STEEL)
        k.solids.append([*(float(v) for v in board.at(u, 0)), 0.12])
    board.box(-0.66, 0.66, 0.95, 1.95, -0.05, 0.05, (96, 116, 142))
    for u, y, wide, high, color in ((-0.36, 1.62, 0.36, 0.44, (250, 246, 236)), (0.08, 1.6, 0.34, 0.5, YELLOW), (0.44, 1.65, 0.24, 0.34, (250, 246, 236)),
                                    (-0.3, 1.18, 0.46, 0.3, (190, 214, 226)), (0.26, 1.16, 0.46, 0.32, (232, 150, 120))):
        board.box(u - wide / 2, u + wide / 2, y - high / 2, y + high / 2, 0.05, 0.06, color)
    for x, z, bloom in ((288.1, -138.6, GERANIUM), (284.0, -135.9, VIOLET)):
        k.block(x, z, (0.8, 0.5, 0.8), CONCRETE, 0.62)
        k.bush(x, z, 0.66, HEDGE, 0.42, bloom)
        k.solids.append([x, z, 0.45])


def play_area(k):
    forecourt(k)
    castle(k)
    fort(k)
    cable_ride(k)
    carousel(k)
    swing(k, SWINGS, 0.45, 2, 3.6, 2.45, (132, 158, 172), "legs", None)
    swing(k, TODDLER, 0.2, 1, 1.5, 2.15, GREEN, "gate", RED)
    for spec in RIDERS:
        rider(k, *spec)
    for spec in BENCHES:
        bench(k, *spec)
    # Mülleimer und Schild am Zugang von der Straße
    k.block(363.9, -157.2, (0.42, 0.85, 0.42), GREEN, 0, 0, ROD)
    k.solids.append([363.9, -157.2, 0.25])
    s = Spot(k, (324.6, -121.6), -1.0)
    for u in (-0.62, 0.62):
        s.box(u - 0.05, u + 0.05, -0.2, 1.9, -0.05, 0.05, OAK)
        k.solids.append([*(float(v) for v in s.at(u, 0)), 0.12])
    s.box(-0.72, 0.72, 1.1, 1.8, -0.025, 0.025, OAK)
    x, z = s.at(0, 0.03)
    k.signs.append(["play", "Spielplatz|Kuhwasen", x, s.base + 1.45, z, s.turn, 1.3, 0.58])
