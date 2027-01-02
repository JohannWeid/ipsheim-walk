"""Die Pfarrkirche am Kirchplatz mit Kirchhof, Pfarrhaus, Fachwerkscheune und dem rosa Eckhaus.

Grundriss, Mauern und die Dächer von Langhaus und Chor stammen aus LoD2. Die beiden Turmdächer sind dort nur Pyramiden, hier stehen stattdessen
die Zwiebelhaube und das Ziegeldach mit Laterne (HOOD, LANTERN), Höhen und Breiten nach dem Oberflächenmodell. Auch der große Turm ist in LoD2 zu
schmal: Er reicht in echt gut einen Meter weiter in das Langhaus, rebuild() rückt seine Ostwand dorthin. Portale, Fenster, Fachwerk, Uhren und
Storchennester sind nach Ansichten gebaut (keine Bilder im Repo), Farben und Fenster stehen in church_looks.py. Wege, Wiesen, Hecken und Mauern
sind am Luftbild abgelesen. Geschätzt sind der Gedenkstein, die Bänke und alles, was im Luftbild im Schatten liegt.

Alle Zahlen sind Meter östlich und südlich von ANCHOR, Höhen zählen ab dem Kirchenboden FLOOR.
"""
import numpy as np

from church_looks import AXES_N, AXES_S, BARN, BELL, BELLS, CHURCH, CHURCH_LOOKS, CHURCH_PLINTHS, CHURCH_TRIMS, PINK, RECTORY, SHORT, TALL, VESTRY
from facades import ARCHED, LEAD, WHITE
from ground import field_from_mask, height_on
from landmarks import ANCHOR, BOX, HEDGE, LEAF, RING, ROD, STEEL, Wall, inside
from market import dots, fill, lamp, trough
from market_houses import IRON, PALE, bat_dormer, infill, nest, pipe, roof_at, timber, trims, verge
from playground import DARK, Spot
from props import KIND, turn_front
from sport import to_map
from station import ANTHRACITE, arch, lay, post
from waldstrasse import rows_of

PLACE, SEAM = CHURCH, 0.5  # SEAM: Auch Dachflächen, die bis auf so viele Meter gleich hoch anschließen, bekommen an der Fuge kein Traufbrett
FLOOR = 303.16
SLATE, LEADEN, ASHLAR = (92, 98, 112), (168, 176, 184), (206, 203, 190)  # Schiefer, Blech, heller Sandstein an Fenstern und Portalen
RUBBLE, FRAME, EAVES, COPPER = (184, 172, 156), (104, 46, 42), (98, 82, 72), (126, 92, 70)
NIGHT, FIELD = (52, 48, 54), (252, 248, 236)

# ---- Türme ----
EAST = -149.05  # so weit reicht der große Turm in das Langhaus
TOWER, CHOIR_TOWER = (-152.73, 28.58), (-128.87, 21.68)  # Mitten der Türme
LANTERN_AT = (-128.87, 21.5)
# Querschnitte von unten nach oben: Höhe, Breite des Achtecks oder (halbe Breite Ost, halbe Breite Süd) für ein Rechteck
HOOD = [(23.25, (4.05, 4.05)), (23.95, 6.3), (24.3, 5.9), (24.75, 6.3), (25.4, 6.55), (26.1, 6.25), (26.8, 5.35), (27.4, 4.1), (27.9, 3.05), (28.35, 2.5), (28.8, 2.3)]
SPIRE = [(28.75, 2.95), (29.25, 2.35), (30.3, 1.75), (31.9, 1.05), (33.6, 0.16)]
TILED = [(13.4, (2.98, 3.3)), (13.85, (2.45, 2.75)), (15.95, (0.8, 0.8))]  # rotes Dach des Chorturms
LANTERN = [(17.6, 3.35), (18.0, 2.65), (18.5, 2.2), (19.8, 1.55), (22.5, 0.15)]

# ---- Kirchhof ----
NORTH_WALK = [(-118.2, 12.8), (-121.0, 13.5), (-138.2, 13.9), (-139.2, 11.6), (-146.6, 11.5), (-151.6, 10.4), (-153.0, 15.4), (-157.4, 18.4), (-160.3, 22.4), (-161.8, 27.0), (-161.9, 33.0),
              (-160.2, 33.0), (-160.0, 25.6), (-158.4, 22.6), (-155.2, 20.4), (-150.0, 18.0), (-142.5, 17.7), (-142.5, 23.0), (-139.5, 23.0), (-139.5, 17.6), (-134.5, 17.5), (-131.6, 19.0), (-126.2, 19.0),
              (-126.0, 17.3), (-118.2, 17.3)]
SOUTH_WALK = [(-161.9, 32.8), (-150.2, 32.6), (-149.9, 35.9), (-131.2, 35.2), (-131.2, 36.9), (-138.9, 37.7), (-138.9, 48.2), (-119.4, 48.5), (-119.4, 49.5), (-146.6, 49.1), (-146.6, 48.1), (-140.4, 48.2),
              (-140.4, 38.0), (-150.0, 38.2), (-161.9, 38.8)]
STALLS = [(-171.6, 40.4), (-161.9, 40.4), (-161.9, 38.4), (-156.9, 38.6), (-156.4, 40.4), (-156.3, 47.4), (-153.6, 49.4), (-169.4, 48.8), (-171.6, 47.2)]  # Parkplatz zwischen Scheune und Pfarrhaus
FLOORS = [(NORTH_WALK, "paver"), (SOUTH_WALK, "concrete"), (STALLS, "paver")]
LAWNS = [[(-138.4, -3.4), (-119.6, -4.0), (-118.9, 12.5), (-121.0, 13.4), (-138.2, 13.7)], [(-155.8, 38.9), (-140.6, 38.3), (-140.6, 48.0), (-146.8, 48.0), (-153.4, 49.1), (-156.1, 47.3)],
         [(-138.7, 37.9), (-131.0, 37.1), (-126.5, 36.6), (-126.5, 33.1), (-119.6, 32.7), (-118.9, 31.4), (-118.9, 48.2), (-138.7, 48.0)], [(-139.3, 17.9), (-134.6, 17.8), (-131.7, 19.2), (-131.7, 22.6), (-139.3, 22.7)],
         [(-158.3, 22.8), (-155.1, 20.7), (-150.0, 18.3), (-142.7, 18.0), (-142.7, 22.8), (-151.4, 23.2), (-156.6, 24.8), (-156.6, 32.4), (-159.8, 32.4), (-159.8, 25.6)],
         [(-126.0, 17.6), (-118.9, 17.6), (-118.6, 23.6), (-119.6, 23.7), (-122.0, 22.7), (-126.1, 22.3)]]
CLEAR = [[(-138.9, -5.9), (-117.9, -6.3), (-117.9, 52.3), (-131.2, 52.3), (-131.2, 50.4), (-146.8, 50.4), (-156.0, 49.8), (-171.5, 49.2), (-171.5, 40.3), (-161.9, 40.3), (-161.9, 26.0), (-160.4, 22.6), (-155.0, 10.0), (-152.0, 9.0), (-138.9, 9.0)]]
SAPLINGS = []
# Hecken: Linienzug, Höhe, Reihen
HEDGES = [([(-138.5, 1.6), (-138.6, 9.4)], 1.5, 2), ([(-139.6, 10.4), (-146.4, 10.4)], 1.1, 1), ([(-141.8, 50.1), (-131.8, 50.2)], 1.2, 1), ([(-130.8, 50.6), (-120.0, 50.9)], 1.6, 2), ([(-156.1, 40.9), (-156.0, 46.4)], 0.7, 1)]
WALLS = [[(-118.75, 32.9), (-118.85, 48.2)], [(-143.6, 51.0), (-137.6, 51.3)]]  # Natursteinmauern: am Kindergartenweg und hinter dem Kirchhof
PARKED = [((-165.6, 43.0), (1, 0.03), 0.34)]


def here(w):
    """Gibt es die Kirche in diesen Daten?"""
    return any(h["id"] == PLACE for h in w["town"]["houses"])


# ---- Mauern und Dächer, aufgerufen in build.py ----

def rebuild(name, walls):
    """Rückt die Ostwand des großen Turms in das Langhaus und kappt den Chorturm an der Traufe. walls: Ringe je Wandfläche wie in build_buildings."""
    if name != CHURCH:
        return walls
    spots = lambda rings: (rings[0] - (*ANCHOR, FLOOR)) * (1, -1, 1)
    old = lambda p: np.ptp(p[:, 0]) < 0.3 and abs(p[:, 0].mean() + 150.1) < 0.3 and p[:, 2].max() > 20 and np.ptp(p[:, 1]) > 6
    face = lambda a, b: [np.array([(*a, 12.0), (*b, 12.0), (*b, 23.1), (*a, 23.1)]) * (1, -1, 1) + (*ANCHOR, FLOOR)]  # von außen gesehen von links nach rechts
    slim = lambda p: p[:, 0].min() > -131.6 and p[:, 0].max() < -126.1 and p[:, 1].max() < 24.9  # Wände des Chorturms
    capped = [np.column_stack([r[:, :2], np.minimum(r[:, 2], FLOOR + 13.5)]) if slim(spots([r])) else r for r in (rings[0] for rings in walls) if not old(spots([r]))]
    sliver = lambda r: r[:, 2].min() > FLOOR + 10 and extent(r) < 0.25 * np.hypot(*np.ptp(r[:, :2], axis=0))  # schmale Reste zwischen zwei Dachflächen
    return [[r] for r in capped if np.ptp(r[:, 2]) > 0.1 and not sliver(r)] + [
        face((EAST, 32.32), (EAST, 24.77)), face((EAST, 24.77), (-150.21, 24.79)), face((-150.07, 32.33), (EAST, 32.32))]


def extent(ring):
    """Flächeninhalt einer senkrechten oder schrägen Fläche."""
    q = ring - ring[0]
    return np.linalg.norm(np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)) / 2


def pointed(name, rings):
    """Gehört diese Dachfläche zu einem der beiden Türme? Dann wird sie nicht gezeichnet."""
    return name == CHURCH and rings[0][:, 2].min() > FLOOR + 13.3


def welded(name, covers):
    """Dachflächen der Kirche ohne die winzigen Versätze der LoD2-Daten, sonst klaffen an Fugen und runder Traufe Spalte. Turmdächer entfallen."""
    if name != CHURCH:
        return covers
    known, out = [], []
    for rings in covers:
        ring = []
        for p in rings[0] if not pointed(name, rings) else []:
            near = next((q for q in known if np.hypot(*(p - q)[:2]) < 0.2 and abs(p[2] - q[2]) < 0.3), None)
            if near is None:
                known.append(near := p)
            if not any(near is q for q in ring):
                ring.append(near)
        if len(ring) > 2:
            out.append([np.array(ring)])
    return out


def outline(size):
    """Acht Ecken eines Querschnitts (Ost, Süd). Beim Rechteck fallen je zwei zusammen."""
    angles = np.pi / 8 + np.arange(8) * np.pi / 4
    way = np.column_stack([np.cos(angles), np.sin(angles)])
    return np.sign(way) * size if isinstance(size, tuple) else way * size / 2 / np.cos(np.pi / 8)


def loft(at, sections):
    """Mantel über aufeinanderfolgende Querschnitte als Dreiecke (n, 3, 3) in Karten-Koordinaten."""
    rings = [np.column_stack([outline(size) + at, np.full(8, high)]) for high, size in sections]
    tris = []
    for low, top in zip(rings, rings[1:]):
        for i in range(8):
            a, b, c, d = low[i], low[(i + 1) % 8], top[(i + 1) % 8], top[i]
            tris += [t for t in ((a, b, c), (a, c, d)) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-6]
    return np.array(tris) * (1, -1, 1) + (*ANCHOR, FLOOR)


def helmets(name, tiles):
    """[(Dreiecke, Farbe)] der Turmdächer, tiles: Ziegelfarbe der Kirche."""
    if name != CHURCH:
        return []
    return [(loft(CHOIR_TOWER, TILED), tiles)] + [(loft(at, sections), SLATE) for at, sections in ((TOWER, HOOD), (TOWER, SPIRE), (LANTERN_AT, LANTERN))]


# ---- Chor: eine Rundung aus schmalen Flächen, die Fenster sitzen deshalb auf eigenen Ebenen ----
APSE, ROUND = (-123.05, 27.75), 4.9
BAYS = (45, 90, 135)  # Himmelsrichtungen der drei großen Fenster
GREAT = (4.6, 1.9, 4.65)  # Unterkante, Breite, Höhe


def on_apse(heading, out=0.0):
    a = np.radians(heading)
    return APSE[0] + np.sin(a) * (ROUND + out), APSE[1] - np.cos(a) * (ROUND + out)


def glaze(rows, houses):
    """Nimmt die erzeugten Kirchenfenster weg und setzt die drei großen am Chor. rows wie in remodel (Ost, Nord, Höhe, Drehung, Breite, Höhe, Art, Farbe)."""
    if not any(h["id"] == CHURCH for h in houses):
        return rows
    spots = (rows[:, :2] - ANCHOR) * (1, -1)
    rows = rows[~(inside(spots, [(-158, 18), (-117, 18), (-117, 37), (-158, 37)]) & (rows[:, 6] == ARCHED))]
    z, w, h = GREAT
    new = [[*to_map(on_apse(heading, 0.02)), FLOOR + z + h / 2, np.pi - np.radians(heading), w, h, LEAD, *WHITE] for heading in BAYS]
    return np.concatenate([rows, np.array(new, float)])


# ---- Boden ----

def off_limits(w):
    """Abstand zu den Flächen, auf denen kein Stamm stehen darf."""
    return field_from_mask(fill(w, NORTH_WALK, SOUTH_WALK, STALLS), 0.5) if here(w) else np.full(w["grid"].shape, 99.0, np.float32)


def streets(w, drawn):
    """Der Parkplatz ist keine Fahrbahn. drawn: das Ergebnis von waldstrasse.streets."""
    if not here(w):
        return drawn
    lot = field_from_mask(fill(w, STALLS), 0.5)
    return {**drawn, "road": np.maximum(drawn["road"], -lot), "walk": np.maximum(drawn["walk"], -lot)}


def repaint(w, lots, materials):
    """Wege, Parkplatz und Wiesen. lots und materials wie in station.repaint."""
    if not here(w):
        return lots, materials
    lots, materials = lay(w, lots, materials, FLOORS, fill(w, *LAWNS))
    trunks = dots(w, [t[:2] for t in w["trees"]], 0.7)
    w["paving"] = np.minimum(w["paving"], field_from_mask(fill(w, STALLS) & ~w["built"] & ~trunks, 0.8))
    return lots, materials


def parked(w):
    """Auto und Hecken als Zeilen für props.bin, wie in station.parked."""
    rows = []
    for spot, way, tone in PARKED if here(w) else []:
        e, n = to_map(spot)
        rows.append([e, n, float(height_on(w["surface"], w["bbox"], e, n)), KIND["car"], turn_front(np.array(way) * (1, -1)), 1.0, 1.0, 0.0, tone])
    for i, (points, high, deep) in enumerate(HEDGES if here(w) else []):
        way = np.array(points[-1], float) - points[0]
        side = np.array([-way[1], way[0]]) / np.hypot(*way) * 0.3
        for k in range(deep):
            rows += rows_of(w, [tuple(np.array(p) + side * (2 * k - deep + 1)) for p in points], "hedge", high * (1 + 0.04 * k), 0.15 + 0.34 * ((i + k) % 3))
    return np.array(rows, float).reshape(-1, 9)


# ---- Helfer ----

class Face(Wall):
    """Gedachte Wand um einen Punkt, u zählt ab der linken Kante wie bei Wall. Für Türme und die Rundung des Chors."""

    def __init__(self, kit, spot, turn, width, high=99.0):
        self.kit, self.floor, self.turn, self.width, self.spot, self.high = kit, FLOOR, turn, width, spot, high

    def at(self, u, o=0.0):
        u -= self.width / 2
        return self.spot[0] + u * np.cos(self.turn) + o * np.sin(self.turn), self.spot[1] - u * np.sin(self.turn) + o * np.cos(self.turn)

    def top(self, u):
        return self.high


def sides(k, at, half_x, half_z, high=99.0):
    """Die vier Seiten eines Turms: Süd, Ost, Nord, West."""
    x, z = at
    return [Face(k, (x, z + half_z), 0.0, 2 * half_x, high), Face(k, (x + half_x, z), np.pi / 2, 2 * half_z, high),
            Face(k, (x, z - half_z), np.pi, 2 * half_x, high), Face(k, (x - half_x, z), -np.pi / 2, 2 * half_z, high)]


def prism(k, at, low, high, wide, color):
    """Achteckige Scheibe aus vier gedrehten Kästen."""
    for i in range(4):
        k.put(BOX, at[0], FLOOR + (low + high) / 2, at[1], (wide, high - low, wide * 0.4142), color, i * np.pi / 4)


def rim(wall, z0, z1, out, color, grow=0.0):
    wall.box(-grow, wall.width + grow, z0, z1, 0, out, color)


def stone_frame(wall, u, z, w, h, wide, color=ASHLAR, sill=0.0, back=0.0, out=0.1):
    """Gewände um ein Rundbogenfenster, sill: so weit kragt die Sohlbank vor."""
    spring = z + h - w / 2
    for s in (-1, 1):
        a, b = sorted((u + s * w / 2, u + s * (w / 2 + wide)))
        wall.box(a, b, z - wide * 0.8, spring, -back, out, color)
    t = np.linspace(0, np.pi, 10)
    mid = w / 2 + wide / 2
    for a, b in zip(t, t[1:]):
        wall.beam(u - mid * np.cos(a), spring + mid * np.sin(a), u - mid * np.cos(b), spring + mid * np.sin(b), wide, color, -back, out)
    wall.box(u - w / 2, u + w / 2, z - wide * 0.8, z, -back, out, color)
    if sill:
        wall.box(u - w / 2 - wide - 0.12, u + w / 2 + wide + 0.12, z - 0.24, z - 0.08, 0, sill, color)
        wall.box(u - w / 2 - wide - 0.14, u + w / 2 + wide + 0.14, z - 0.08, z - 0.03, 0, sill + 0.04, (150, 146, 138))


# ---- Langhaus und Chor ----

def portal(wall, u):
    """Sandsteinportal: zwei Pilaster, Rundbogen mit Kugel, verkröpftes Gebälk, dahinter die zweiflügelige Tür."""
    r, spring, deep = 0.86, 2.0, 0.32
    wall.box(u - r, u + r, -0.1, spring + r, 0, 0.05, (72, 50, 42))  # Türblatt
    for s in (-1, 1):
        wall.box(*sorted((u + s * 0.03, u + s * 0.78)), 0.02, spring - 0.03, 0.05, 0.09, (112, 74, 54))
        for z0, z1 in ((0.2, 0.75), (0.9, 1.75)):
            wall.box(*sorted((u + s * 0.16, u + s * 0.66)), z0, z1, 0.09, 0.12, (134, 92, 68))
        wall.box(*sorted((u + s * 0.05, u + s * 0.11)), 1.0, 1.16, 0.12, 0.18, (196, 170, 110))
        for i in range(7):  # Zwickel neben dem Bogen
            low, high = spring + r * i / 7, spring + r * (i + 1) / 7
            half = np.sqrt(max(0.0, r * r - ((low + high) / 2 - spring) ** 2))
            wall.box(*sorted((u + s * half, u + s * 1.3)), low, high, 0, deep, ASHLAR)
        wall.box(*sorted((u + s * r, u + s * 1.3)), -0.3, spring, 0, deep, ASHLAR)
        wall.box(*sorted((u + s * 1.2, u + s * 1.78)), -0.3, 3.35, 0, deep + 0.08, ASHLAR, 0.02)  # Pilaster
        wall.box(*sorted((u + s * 1.14, u + s * 1.84)), -0.3, 0.3, 0, deep + 0.15, ASHLAR)
        wall.box(*sorted((u + s * r, u + s * 1.84)), spring - 0.08, spring + 0.08, 0, deep + 0.13, ASHLAR)  # Kämpfer
        wall.box(*sorted((u + s * 1.1, u + s * 1.9)), 3.3, 3.78, 0, deep + 0.16, ASHLAR)
    for i in range(5):  # Oberlicht
        low, high = r * i / 5, r * (i + 1) / 5
        half = np.sqrt(max(0.0, r * r - high * high)) * 0.94 + 0.04
        wall.box(u - half, u + half, spring + low, spring + high, 0.05, 0.08, (84, 104, 114))
    wall.box(u - r, u + r, spring - 0.05, spring + 0.05, 0.05, 0.13, (112, 74, 54))
    for t in (np.pi / 4, np.pi / 2, 3 * np.pi / 4):
        wall.beam(u, spring, u + r * np.cos(t), spring + r * np.sin(t), 0.06, (112, 74, 54), 0.05, 0.11)
    wall.box(u - 1.3, u + 1.3, spring + r, 3.35, 0, deep, ASHLAR)
    arch(wall, u, spring, r + 0.09, (224, 221, 208), 0.2, deep + 0.05, 9)
    wall.box(u - 1.75, u + 1.75, 3.35, 3.72, 0, deep + 0.05, ASHLAR)
    wall.box(u - 1.96, u + 1.96, 3.72, 3.9, 0, deep + 0.26, (214, 211, 198))
    wall.box(u - 2.04, u + 2.04, 3.9, 3.97, 0, deep + 0.34, (126, 122, 118))
    for v, size in ((0, 0.3), (-0.17, 0.16), (0.17, 0.16), (0, 0.18)):  # Schlussstein: Kugel im Kranz
        wall.leaf(u + v, 3.1 if size > 0.2 else 3.02, deep + 0.08, (size, size * 1.1, 0.18), (224, 221, 208))
    low = wall.soil(u, 0.9)
    wall.box(u - 1.5, u + 1.5, low - 0.3, max(low + 0.05, -0.02), 0.05, 0.95, (190, 186, 176))


def nave(k):
    """Langhaus: Portal in der Mitte beider Seiten, Gewände, Gesims, Lisenen und Fallrohre."""
    for wall, us, west in ((k.wall(CHURCH, 359.5, 18.7), AXES_N, True), (k.wall(CHURCH, 177.8, 18.62), AXES_S, False)):
        portal(wall, us[1])
        z, w, h = TALL
        for i, u in enumerate(us):
            stone_frame(wall, u, z, w, h, 0.34, sill=0.0 if i == 1 else 0.24)
            if i == 1:
                continue
            low, _, high = SHORT
            for s in (-1, 1):
                wall.box(*sorted((u + s * w / 2, u + s * (w / 2 + 0.34))), low - 0.3, z - 0.2, 0, 0.1, ASHLAR)
            wall.box(u - w / 2, u + w / 2, low + high, z - 0.2, 0, 0.1, ASHLAR)
            wall.box(u - w / 2 - 0.46, u + w / 2 + 0.46, low - 0.2, low - 0.03, 0, 0.24, ASHLAR)
            wall.box(u - w / 2 - 0.34, u + w / 2 + 0.34, low - 0.32, low - 0.2, 0, 0.1, ASHLAR)
        end = wall.width - 0.95 if west else 0.0  # breite Lisene neben dem großen Turm
        wall.box(end, end + 0.95, -0.3, 9.5, 0, 0.1, ASHLAR)
        eave = min(wall.top(0.3), wall.top(wall.width - 0.3)) - 0.45  # das Dach fällt bis zur Vorderkante des Gesimses ab
        rim(wall, eave - 0.3, eave - 0.14, 0.14, ASHLAR)
        rim(wall, eave - 0.14, eave, 0.28, (214, 211, 198))
        for a, b in ((0.95 if not west else 0.0, us[1] - 2.0), (us[1] + 2.0, wall.width - (0.95 if west else 0.0))):
            wall.box(a, b, 0.84, 0.92, 0, 0.06, (128, 122, 114))
        for u in (0.3, wall.width - 0.3):
            pipe(wall, u, eave - 0.1, 0.0, (128, 104, 92), 0.16)
    north = k.wall(CHURCH, 359.5, 18.7)
    u = AXES_N[1] + 2.35
    north.box(u - 0.17, u + 0.17, 1.25, 1.75, 0, 0.05, (232, 228, 214))  # Hinweistafel und Leuchte neben dem Portal
    north.box(u - 0.04, u + 0.04, 2.35, 2.42, 0, 0.3, IRON)
    north.box(u - 0.1, u + 0.1, 2.1, 2.36, 0.2, 0.4, (255, 240, 204))


def choir(k):
    """Chor: drei große Fenster, dazwischen Lisenen, umlaufendes Gesims und Sockelleiste."""
    z, w, h = GREAT
    for heading in BAYS:
        stone_frame(Face(k, on_apse(heading), np.pi - np.radians(heading), 0.0), 0.0, z, w, h, 0.46, back=0.34, out=0.13)
    for heading in (67.5, 112.5):
        Face(k, on_apse(heading, -0.1), np.pi - np.radians(heading), 0.0).box(-0.32, 0.32, -0.3, 9.8, -0.2, 0.2, ASHLAR)
    for x, z_, turn in ((-124.9, 22.87, np.pi), (-122.3, 22.96, np.pi - 0.12), (-123.9, 32.63, 0.0), (-122.3, 32.5, 0.12)):
        Face(k, (x, z_), turn, 0.0).box(-0.32, 0.32, -0.3, 9.8, -0.2, 0.1, ASHLAR)
    ring = np.array([(-126.34, 22.86), (-122.53, 22.91), (-121.61, 23.09), (-120.65, 23.49), (-119.88, 23.99), (-119.29, 24.64), (-118.8, 25.37), (-118.41, 26.31), (-118.19, 27.68), (-118.26, 28.51), (-118.48, 29.31),
                     (-119.0, 30.4), (-119.56, 31.13), (-120.51, 31.83), (-121.59, 32.33), (-122.54, 32.54), (-126.6, 32.75)])
    for a, b in zip(ring, ring[1:]):
        way = b - a
        face = Face(k, tuple((a + b) / 2), float(np.arctan2(way[1], -way[0])), np.hypot(*way))  # der Zug läuft außen herum von Nord nach Süd
        rim(face, 9.78, 9.96, 0.14, ASHLAR, 0.04)
        rim(face, 9.96, 10.14, 0.28, (214, 211, 198), 0.08)
        rim(face, 0.84, 0.92, 0.06, (128, 122, 114))


# ---- Die beiden Türme ----

def clock(wall, u, z=21.45, size=1.95):
    """Zifferblatt: roter Grund, dunkler Ring mit goldenen Ziffern."""
    wall.sign("clock", "10:08", u, z - size / 2, size, size, 0.05)


def ashlars(wall, high, rnd):
    """Unregelmäßiges Quadermauerwerk: eine Grundfläche und darauf einzelne Steine in anderen Tönen."""
    wall.box(0, wall.width, -0.4, high, 0, 0.03, RUBBLE)
    for r, z in enumerate(np.arange(0.0, high - 0.3, 0.46)):
        for u in np.arange(-0.45 * (r % 2), wall.width, 0.92):
            if rnd.random() < 0.46:
                tone, a, b = rnd.choice(((198, 184, 164), (168, 154, 140), (178, 160, 148), (206, 194, 176), (158, 148, 138))), max(0.0, u + 0.02), min(wall.width, u + 0.9 * rnd.uniform(0.6, 1))
                if b - a > 0.15:
                    wall.box(a, b, z + 0.02, min(z + 0.44, high), 0.03, 0.05 + rnd.uniform(0, 0.03), tone, 0.05)


def west_tower(k):
    """Großer Turm: unten Quader mit Gesimsen, darüber die verputzte Glockenstube mit Uhren, Schallöffnungen und Storchennestern."""
    z, w, h = BELL
    walls = {heading: k.wall(CHURCH, heading, 7.4) for heading in BELLS}
    for heading, wall in walls.items():
        if heading != 89:
            ashlars(wall, 18.5, k.random)
        for low, out in ((5.2, 0.12), (10.7, 0.12), (17.1, 0.14), (18.5, 0.1)):
            rim(wall, low, low + 0.2, out, (196, 186, 170), out if heading != 89 else 0)
        stone_frame(wall, BELLS[heading], z, w, h, 0.26, (196, 180, 164), 0.16)
        rim(wall, 22.72, 22.95, 0.16, (150, 128, 112), 0.16)
        rim(wall, 22.95, 23.28, 0.34, EAVES, 0.34)
    clock(walls[359.4], 1.65)
    clock(walls[89], 1.3)
    clock(walls[179.3], 1.45)
    for wall, u in ((walls[359.4], 0.25), (walls[179.3], 7.05)):
        pipe(wall, u, 23.0, 11.0 if wall is walls[359.4] else 14.0, (150, 156, 164), 0.2)
    for wall, u, z0 in ((walls[269], 3.7, 7.2), (walls[269], 3.7, 13.4), (walls[359.4], 4.6, 13.6)):  # schmale Schlitze im Mauerwerk
        wall.box(u - 0.36, u + 0.36, z0 - 0.2, z0 + 1.3, 0.03, 0.11, (206, 194, 176))
        wall.box(u - 0.15, u + 0.15, z0, z0 + 1.1, 0.11, 0.125, NIGHT)
    prism(k, TOWER, 24.22, 24.38, 6.1, LEADEN)
    prism(k, TOWER, 28.72, 28.82, 2.98, (74, 80, 94))
    weathercock(k, TOWER, 33.5)
    for x, z_, birds in ((-149.5, 25.1, 1), (-149.6, 32.0, 2), (-155.9, 25.3, 1)):
        nest(k, x, z_, FLOOR + 23.42, 1.6, birds)


def weathercock(k, at, low):
    """Kugel, Stange und goldener Hahn."""
    x, z = at
    k.put(ROD, x, FLOOR + low + 0.8, z, (0.07, 1.7, 0.07), IRON)
    k.put(LEAF, x, FLOOR + low + 0.35, z, (0.46, 0.44, 0.46), COPPER)
    y, turn = FLOOR + low + 1.75, 0.5
    dx, dz = np.cos(turn), -np.sin(turn)
    gold = (206, 160, 74)
    k.put(BOX, x, y - 0.3, z, (1.1, 0.04, 0.04), IRON, turn)
    k.put(LEAF, x, y, z, (0.62, 0.34, 0.12), gold, turn)
    k.put(BOX, x + dx * 0.3, y + 0.2, z + dz * 0.3, (0.13, 0.34, 0.06), gold, turn, -0.3)
    k.put(LEAF, x + dx * 0.38, y + 0.38, z + dz * 0.38, (0.24, 0.2, 0.09), gold, turn)
    k.put(BOX, x + dx * 0.38, y + 0.5, z + dz * 0.38, (0.16, 0.1, 0.04), (196, 72, 52), turn)
    for i, r in enumerate((0.35, 0.75, 1.15)):
        k.put(BOX, x - dx * (0.34 + 0.05 * i), y + 0.2 - 0.07 * i, z - dz * (0.34 + 0.05 * i), (0.56, 0.1, 0.05), gold, turn, -r)


def choir_tower(k):
    """Chorturm: glatter Putz mit Luken, oben ein Fachwerkgeschoss, darüber Schiefertrommel und offene Laterne."""
    for i, wall in enumerate(sides(k, CHOIR_TOWER, 2.53, 2.87, 13.5)):
        mid = wall.width / 2
        infill(wall, 0, wall.width, 10.85, FIELD, 0.02, 2.0)
        for z0, z1 in ((10.62, 10.9), (13.22, 13.5)):
            wall.box(-0.09, wall.width + 0.05, z0, z1, 0, 0.09, FRAME)
        wall.box(-0.075, 0.0, 10.62, 13.5, 0, 0.075, FRAME)  # schließt die Ecke zwischen den Eckpfosten
        for u in (0.13, mid - 0.44, mid + 0.44, wall.width - 0.13):
            wall.beam(u, 10.8, u, 13.3, 0.26 if u in (0.13, wall.width - 0.13) else 0.17, FRAME, 0, 0.075)
        for a, b in ((0.24, mid - 0.5), (mid + 0.5, wall.width - 0.24)):
            for z in (11.72, 12.56):
                wall.beam(a, z, b, z, 0.15, FRAME, 0, 0.06)
            wall.beam(a, 10.88, b, 13.25, 0.16, FRAME, 0, 0.07)
            wall.beam(a, 13.25, b, 10.88, 0.16, FRAME, 0, 0.065)
        for z in (11.72, 12.62):
            wall.beam(mid - 0.44, z, mid + 0.44, z, 0.13, FRAME, 0, 0.06)
        wall.box(mid - 0.34, mid + 0.34, 11.8, 12.55, 0, 0.04, NIGHT)
        wall.box(mid - 0.02, mid + 0.02, 11.8, 12.55, 0.04, 0.06, FRAME)
        wall.box(-0.44, wall.width + 0.44, 13.26, 13.44, 0.3, 0.5, EAVES)  # Dachrinne
    east, north = k.wall(CHURCH, 89.4, 5.71), k.wall(CHURCH, 358.9, 5.04)
    east.box(3.05, 3.6, 6.2, 7.05, 0, 0.02, (206, 200, 186))
    east.box(3.12, 3.53, 6.27, 6.98, 0.02, 0.03, NIGHT)
    for wall, u, z in ((east, 3.3, 9.0), (east, 3.3, 3.4), (north, 2.5, 9.0)):
        wall.box(u - 0.2, u + 0.2, z - 0.07, z + 0.85, 0, 0.02, (206, 200, 186))
        wall.box(u - 0.11, u + 0.11, z, z + 0.78, 0.02, 0.03, NIGHT)
    for wall in (east, north):
        wall.box(0 if wall is north else 1.7, wall.width, 0.84, 0.92, 0, 0.05, (128, 122, 114))
    u = 3.35  # kleine Rundbogentür
    north.box(u - 0.46, u + 0.46, -0.1, 1.62, 0, 0.05, (122, 82, 60))
    for i in range(4):
        half = np.sqrt(0.46 ** 2 - (0.46 * (i + 0.5) / 4) ** 2)
        north.box(u - half, u + half, 1.62 + 0.115 * i, 1.62 + 0.115 * (i + 1), 0, 0.05, (122, 82, 60))
    for s in (-1, 1):
        north.box(*sorted((u + s * 0.46, u + s * 0.7)), -0.3, 1.62, 0, 0.13, ASHLAR)
    arch(north, u, 1.62, 0.58, ASHLAR, 0.24, 0.13)
    for z in (0.35, 1.3):
        north.box(u - 0.42, u + 0.1, z, z + 0.07, 0.05, 0.07, IRON)
    north.box(u - 0.75, u + 0.75, north.soil(u) - 0.2, 0.0, 0, 0.5, (190, 186, 176))
    # Trommel, Laterne und Helm
    for i, low in enumerate(np.arange(14.3, 16.15, 0.19)):
        prism(k, LANTERN_AT, low, low + 0.19, 2.5 + 0.03 * (i % 2), (88, 94, 108) if i % 2 else (100, 106, 120))
    prism(k, LANTERN_AT, 16.16, 16.34, 2.8, (74, 78, 90))
    prism(k, LANTERN_AT, 16.34, 17.62, 1.5, (40, 36, 42))
    half = 2.34 / 2 * np.tan(np.pi / 8)
    for i in range(8):
        turn = i * np.pi / 4
        face = Face(k, (LANTERN_AT[0] + np.sin(turn) * 1.17, LANTERN_AT[1] + np.cos(turn) * 1.17), turn, 0.0)
        for s in (-1, 1):
            face.box(*sorted((s * half, s * (half - 0.13))), 16.34, 17.6, -0.16, 0.02, (86, 78, 80))
            face.box(*sorted((s * (half - 0.13), s * (half - 0.25))), 17.1, 17.6, -0.12, 0.0, (86, 78, 80))
        face.box(-half, half, 17.28, 17.6, -0.12, 0.01, (86, 78, 80))
        face.box(-half, half, 16.34, 16.62, -0.08, 0.0, (74, 66, 68))
    prism(k, LANTERN_AT, 17.5, 17.62, 3.3, (72, 62, 60))
    x, z = LANTERN_AT
    k.put(ROD, x, FLOOR + 23.0, z, (0.05, 1.5, 0.05), IRON)
    k.put(LEAF, x, FLOOR + 22.75, z, (0.36, 0.34, 0.36), COPPER)
    k.put(BOX, x + 0.24, FLOOR + 23.5, z - 0.06, (0.5, 0.26, 0.03), COPPER, 0.25)
    k.put(BOX, x, FLOOR + 23.85, z, (0.05, 0.3, 0.05), COPPER)


def ridge_nests(k):
    """Storchennester auf dem First: eines am Ende des Chors, eines auf einem Gestell über dem Langhaus."""
    nest(k, -123.75, 27.8, FLOOR + 15.1, 1.5, 2)
    x, z, y = -136.3, 28.85, FLOOR + 17.1
    for dx in (-0.45, 0.45):
        for dz in (-0.45, 0.45):
            k.put(ROD, x + dx, y + 0.1, z + dz, (0.07, 1.2, 0.07), (112, 84, 66))
    k.put(BOX, x, y + 0.68, z, (1.3, 0.08, 1.3), (112, 84, 66))
    nest(k, x, z, y + 0.74, 1.5, 2)


# ---- Nachbarhäuser ----

def rectory(k):
    """Pfarrhaus: Quadersockel, Ecklisenen, Gurtgesims, Fledermausgauben im Walmdach und die Haustür mit Treppe zum Hof."""
    west, south, north, east = (k.wall(RECTORY, heading) for heading in (272.6, 183.1, 2.8, 92.6))
    stone = (212, 202, 180)
    for wall in (west, south, north, east):
        rim(wall, 3.66, 3.9, 0.1, stone)
        eave = wall.top(wall.width / 2)
        rim(wall, eave - 0.56, eave - 0.3, 0.16, stone)
        for a in (0.0, wall.width - 0.62):  # Ecklisenen mit Fugen
            wall.box(a, a + 0.62, 0.6, eave - 0.5, 0, 0.02, tuple(int(c * 0.86) for c in stone))
            for z in np.arange(0.6, eave - 0.9, 0.46):
                wall.box(a, a + 0.62, z, min(z + 0.42, eave - 0.5), 0, 0.06, stone)
    for wall, us in ((west, (2.4, 6.2, 10.0)), (south, (1.8, 4.8, 7.8, 10.8, 13.8, 16.8, 19.4)), (north, (1.8, 4.6, 7.4, 10.4, 13.4, 16.2, 19.0)), (east, (2.4, 5.4, 9.6))):
        for u in us:  # Schürzen unter den oberen Fenstern
            wall.box(u - 0.56, u + 0.56, 3.95, 4.42, 0, 0.05, stone)
    tile = CHURCH_LOOKS[RECTORY][1]
    for u, back in ((5.0, 1.7), (10.5, 1.7), (16.0, 1.7), (7.8, 3.5), (13.2, 3.5)):
        bat_dormer(south, u, back, 1.0, 0.55, tile)
    for u in (6.4, 14.4):  # zwei dunkle Kamine nahe am First
        y = roof_at(north, u, 4.2)
        if np.isfinite(y):
            north.box(u - 0.4, u + 0.4, y - 0.8, y + 1.5, -4.6, -3.9, (106, 84, 76))
            north.box(u - 0.48, u + 0.48, y + 1.5, y + 1.64, -4.68, -3.82, (150, 146, 142))
    u = 10.4
    north.steps(u, 2.0, 0.74, 4, 0.0, (196, 188, 174))
    for s in (-1, 1):
        north.box(u + s * 0.96 - 0.03, u + s * 0.96 + 0.03, 0.1, 1.7, 0.1, 0.16, IRON)
        north.box(u + s * 0.96 - 0.03, u + s * 0.96 + 0.03, -0.3, 1.0, 1.3, 1.36, IRON)
        north.slab(u + s * 0.96 - 0.03, u + s * 0.96 + 0.03, (0.13, 1.7), (1.33, 1.0), 0.05, IRON)
    for a, b in ((1.0, 5.0), (5.0, 8.9), (11.9, 15.6), (15.6, 19.0)):  # Beet mit Büschen neben der Treppe, in Stücken wegen des Gefälles
        north.bed(a, b, 1.0, (None, (236, 226, 236), None, (240, 200, 210)), 0.75, (196, 184, 160), 0.8)


def old_barn(k):
    """Scheune: unten Putz, oben schwarzgraues Fachwerk mit weißen Gefachen."""
    beams = (80, 66, 62)
    for heading in (182.1, 2.5, 92.6, 272.6):
        wall, gable = k.wall(BARN, heading), heading in (182.1, 2.5)
        infill(wall, 0, wall.width, 2.55, FIELD)
        shutters = [(0, u, 3.0, 1.0, 1.2) for u in ({182.1: (2.0, 4.1), 2.5: (3.0,)}[heading] if gable else (3.0, 6.5, 10.0))]
        timber(wall, beams, (2.6, 3.8, 4.95, 6.2, 7.3) if gable else (2.6, 3.8, 4.95), shutters, step=1.1, wide=0.17)
        if gable:
            verge(wall, beams, 0.18, z=2.6)
    yard = k.wall(BARN, 92.6)
    yard.rod(yard.width / 2, 0.4, 5.0, 5.01, 0.1, (96, 134, 104))
    yard.box(0, yard.width, 4.9, 5.02, 0.38, 0.5, (96, 134, 104))  # grüne Dachrinne
    pipe(yard, 0.3, 4.9, 0.0, (96, 134, 104), 0.14)


def vestry(k):
    """Kleiner Anbau am Chor mit weißem Strebepfeiler."""
    k.wall(VESTRY, 177.5).box(3.9, 4.5, -0.3, 2.3, 0, 0.5, (244, 240, 230))
    k.wall(VESTRY, 268.6).surround(1.9, 0.05, 1.0, 2.05, ASHLAR, 0.14)


# ---- Kirchhof ----

def notice(k, spot, turn):
    """Schaukasten auf zwei Pfosten."""
    s = Spot(k, spot, turn)
    for u in (-0.6, 0.6):
        s.box(u - 0.05, u + 0.05, -0.2, 2.1, -0.05, 0.05, DARK)
    s.box(-0.66, 0.66, 0.95, 1.98, -0.08, 0.08, (92, 66, 52))
    s.box(-0.56, 0.56, 1.04, 1.88, 0.08, 0.09, (236, 234, 224))
    for u, y, w, h, tone in ((-0.3, 1.42, 0.38, 0.38, PALE), (0.18, 1.3, 0.42, 0.5, (250, 226, 160)), (-0.28, 1.1, 0.42, 0.24, (206, 222, 230))):
        s.box(u - w / 2, u + w / 2, y, y + h, 0.09, 0.096, tone)
    s.box(-0.76, 0.76, 1.98, 2.06, -0.2, 0.22, (92, 66, 52))
    s.solid((-0.55, 0), (0.55, 0), 0.14)


def bench(k, spot, turn):
    s = Spot(k, spot, turn)
    for u in (-0.72, 0.72):
        s.box(u - 0.05, u + 0.05, -0.1, 0.42, -0.2, 0.2, IRON)
        s.box(u - 0.04, u + 0.04, 0.4, 0.92, -0.27, -0.2, IRON)
    for v in (-0.15, 0.0, 0.15):
        s.box(-0.95, 0.95, 0.42, 0.47, v - 0.06, v + 0.06, (150, 102, 70), 0.06)
    for y in (0.6, 0.78):
        s.box(-0.95, 0.95, y, y + 0.12, -0.24, -0.2, (150, 102, 70), 0.06)
    s.solid((-0.8, 0), (0.8, 0), 0.28)


def churchyard(k):
    """Mauern, Gedenkstein unter den Bäumen, Schaukasten, Bänke, Fahnenmast, Hydrant und Laternen."""
    for points in WALLS:
        k.stones(points, 0.95, 0.42, (196, 182, 158))
        for p, q in zip(points, points[1:]):
            count = max(1, round(np.hypot(q[0] - p[0], q[1] - p[1]) / 1.6))
            ends = np.array(p) + (np.array(q) - p) * np.linspace(0, 1, count + 1)[:, None]
            for a, b in zip(ends, ends[1:]):
                k.bar(a, b, 0.95, 1.04, 0.52, (172, 164, 150), 0.06)
    stone = Spot(k, (-135.4, 10.6), 0.35)
    for half, low, high, tone in ((0.85, -0.3, 0.22, (186, 180, 168)), (0.62, 0.22, 0.5, (196, 190, 178)), (0.4, 0.5, 1.75, (206, 200, 186)), (0.5, 1.75, 1.9, (186, 180, 168))):
        stone.box(-half, half, low, high, -half, half, tone, 0.02)
    stone.box(-0.09, 0.09, 1.9, 2.85, -0.09, 0.09, (206, 200, 186))
    stone.box(-0.32, 0.32, 2.4, 2.58, -0.08, 0.08, (206, 200, 186))
    stone.box(-0.26, 0.26, 0.85, 1.45, 0.4, 0.42, (150, 144, 136))
    stone.solid((-0.3, 0), (0.3, 0), 0.6)
    notice(k, (-137.2, 19.6), np.pi)
    bench(k, (-129.6, 12.7), 0.0)
    bench(k, (-133.2, 12.9), 0.0)
    bench(k, (-144.0, 39.1), 0.0)
    for x, z in ((-142.9, 22.2), (-139.1, 22.2), (-142.9, 36.05), (-138.6, 35.9)):
        trough(k, x, z, 0.0)
    post(k, -155.6, 18.0, 7.4, 0.11, PALE)  # Fahnenmast
    k.block(-155.6, 18.0, (0.2, 0.14, 0.2), (206, 160, 74), 0, 7.4, ROD)
    x, z = -119.4, 17.9
    k.block(x, z, (0.24, 0.72, 0.24), (206, 58, 46), 0, -0.05, ROD)
    k.block(x, z, (0.3, 0.1, 0.3), (206, 58, 46), 0, 0.62, ROD)
    k.block(x, z, (0.44, 0.12, 0.12), (186, 50, 42), 0.3, 0.42)
    k.solids.append([x, z, 0.2])
    lamp(k, -149.6, 17.4, (0.2, -1))
    lamp(k, -141.1, 38.6, (1, 0.2))


def area(k):
    have = lambda *names: all(name in k.houses for name in names)
    nave(k)
    choir(k)
    west_tower(k)
    choir_tower(k)
    ridge_nests(k)
    churchyard(k)
    if have(RECTORY):
        rectory(k)
    if have(BARN):
        old_barn(k)
    if have(VESTRY):
        vestry(k)
    if have(RECTORY, BARN, PINK):
        trims(k, CHURCH_TRIMS, CHURCH_PLINTHS)
