"""Was an den Häusern rund um den Marktplatz plastisch ist: Gewände, Sockel, Ecksteine, Fachwerk, Balkone, Gauben, Schilder, Blumen.

Abgelesen an Ansichten der echten Häuser (keine Bilder im Repo), Farben und Fenster stehen in market_looks.py. Schriften sind neutral gehalten
oder erfunden. u zählt an einer Wand von links, z ab Gebäudeboden, o nach vorn, alles in Metern (siehe Wall in landmarks.py).
"""
import numpy as np

from facades import CASEMENT, DOOR, GLASS, MUNTIN, NARROW, BROWN, ROLLER, SEGMENT, SHOP, SINGLE
from landmarks import ANCHOR, BOX, CONCRETE, FRONTS, GERANIUM, HEDGE, IVY, LEAF, OAK, RING, ROD, STEEL, front_of
from market_looks import CASTLE_ROW, HALL_ROW, MARKET_LOOKS
from station import ANTHRACITE, arch, shed_plinth

PALE, SAND, WARM, ASH = (250, 248, 242), (218, 208, 190), (240, 230, 208), (176, 172, 168)
PIPE, IRON, WOOD, GLAZED = (96, 78, 70), (62, 60, 62), (122, 84, 64), (104, 136, 158)

# Gewände: Farbe und Breite an allen Fenstern der beschriebenen Seiten
TRIMS = {
    "1671636": (SAND, 0.15), "1671954": (PALE, 0.1), "1671949": (WARM, 0.13), "1671635": ((224, 234, 240), 0.1), "1671951": (PALE, 0.09), "1671633": ((240, 242, 228), 0.1),
    "1671632": ((158, 168, 178), 0.15), "1671631": ((190, 182, 166), 0.11), "1671689": (PALE, 0.07), "1671688": ((244, 236, 212), 0.16), "1671687": (PALE, 0.13),
    "1671690": (PALE, 0.1), "1671693": (PALE, 0.11), "1671941": (PALE, 0.08), "1671627": (PALE, 0.1), "1671628": (PALE, 0.1), "1671629": ((228, 226, 220), 0.1),
    "1671638": (PALE, 0.11), "1672067": (PALE, 0.12), "1671686": ((252, 236, 226), 0.12), "1671685": (PALE, 0.17), "1671684": ((196, 190, 172), 0.15),
    "1671657": (PALE, 0.12), "1671658": (PALE, 0.11), "1671659": ((226, 222, 214), 0.1), "1671668": (PALE, 0.11), "1671661": ((230, 226, 216), 0.1), "1671662": (PALE, 0.11),
    "1671656": (PALE, 0.09), "1671655": (PALE, 0.11), "1671654": (PALE, 0.11), "1671653": ((158, 84, 72), 0.15), "1671652": ((226, 226, 224), 0.08),
    "1671650": ((228, 226, 220), 0.09), "1671648": ((206, 200, 190), 0.15), "1671647": (PALE, 0.11), "1671615": ((236, 216, 186), 0.1),
}
# Sockel: Höhe und Farbe
PLINTHS = {
    "1671636": (0.34, (206, 200, 190)), "1671954": (0.3, (196, 190, 180)), "1671949": (0.4, (206, 200, 188)), "1671635": (0.42, (222, 226, 226)), "1671633": (0.55, (140, 98, 82)),
    "1671632": (0.95, (200, 198, 192)), "1671631": (0.5, (186, 192, 194)), "1671687": (0.55, (168, 154, 156)), "1671690": (0.5, (200, 168, 164)), "1671693": (0.5, (168, 160, 170)),
    "1671627": (0.5, (188, 180, 170)), "1671628": (0.4, (176, 170, 160)), "1671629": (0.55, (186, 184, 180)), "1671638": (0.45, (172, 166, 176)), "1672067": (0.45, (160, 148, 148)),
    "1671686": (0.5, (152, 148, 144)), "1671684": (0.7, (196, 178, 140)), "1671657": (0.4, (186, 162, 176)), "1671658": (0.4, (170, 194, 170)), "1671659": (0.45, (196, 192, 184)),
    "1671668": (0.45, (164, 172, 196)), "1671656": (0.35, (190, 184, 168)), "1671655": (0.6, (176, 200, 208)), "1671654": (0.5, (206, 194, 142)), "1671652": (0.4, (196, 196, 196)),
    "1671650": (0.5, (200, 198, 194)), "1671648": (0.55, (190, 186, 180)), "1671647": (0.5, (204, 194, 168)), "1671639": (0.35, (206, 180, 160)), "1671640": (0.45, (196, 192, 184)),
}
FRAMED = (CASEMENT, SINGLE, SEGMENT, SHOP, ROLLER, BROWN, MUNTIN, GLASS, DOOR, NARROW)


# ---- Helfer, die für mehrere Häuser gelten ----

def trims(k, colors=TRIMS, plinths=PLINTHS):
    """Gewände mit Fensterbank und Sockel an allen beschriebenen Seiten."""
    for (name, *which), items in FRONTS.items():
        if name not in {*colors, *plinths} or name not in k.houses or not items:
            continue
        wall = k.wall(name, *which)
        color, wide = colors.get(name, (None, 0))
        for art, u, z, w, h, *_ in items if color else []:
            if art not in FRAMED or min(w, h) < 0.55:
                continue
            high = h * 0.9 if art == SEGMENT else h
            if art in (DOOR, GLASS) and z < 1:  # bis zum Boden
                wall.box(u - w / 2 - wide, u + w / 2 + wide, z - 0.05, z + h + wide, 0, 0.025, color)
            else:
                wall.surround(u, z, w, high, color, wide)
                wall.box(u - w / 2 - wide - 0.03, u + w / 2 + wide + 0.03, z - wide - 0.05, z - wide + 0.05, 0, 0.09, color)
            if art == SEGMENT:
                arch_top(wall, u, z + high, w + 2 * wide, h - high + wide, color)
        if name in plinths:
            high, tone = plinths[name]
            gaps = sorted((u - w / 2 - wide, u + w / 2 + wide) for art, u, z, w, h, *_ in items if z < high + 0.1)
            at = 0.0
            for a, b in [*gaps, (wall.width, wall.width)]:
                if a - at > 0.05:
                    wall.box(at, a, -0.35, high, 0, 0.045, tone)
                at = max(at, b)


def arch_top(wall, u, z, w, h, color):
    """Flacher Bogen über einem Stichbogenfenster."""
    for i in range(3):
        half = w / 2 * (1 - 0.16 * (i + 0.5) ** 1.5)
        wall.box(u - half, u + half, z + h * i / 3 - 0.01, z + h * (i + 1) / 3, 0, 0.025, color)


def reach(wall, z, u0, u1):
    """Von wo bis wo ist die Wand in dieser Höhe noch da (am Giebel immer schmaler)?"""
    us = np.linspace(max(u0, 0.02), min(u1, wall.width - 0.02), 161)
    high = us[np.array([wall.top(u) for u in us]) > z + 0.05]
    return (float(high.min()), float(high.max())) if len(high) else None


def verge(wall, color, wide=0.2, u0=0.0, u1=None, out=0.05, z=0.0):
    """Balken unter der Dachkante, folgt dem Giebel."""
    us = np.linspace(u0 + 0.03, (u1 or wall.width) - 0.03, 41)
    tops = [wall.top(u) - wide / 2 - 0.03 for u in us]
    start = 0
    for i in range(1, len(us)):
        last = i == len(us) - 1
        if last or abs((tops[i + 1] - tops[i]) - (tops[start + 1] - tops[start])) > 0.02:
            if tops[start] > z and tops[i] > z:
                wall.beam(us[start], tops[start], us[i], tops[i], wide, color, 0, out)
            start = i


def timber(wall, color, rails, windows=(), u0=0.0, u1=None, step=1.25, wide=0.17, out=0.05, braces=True, middle=True):
    """Fachwerk: Riegel auf den Höhen rails, Pfosten neben den Fenstern und in den Lücken, Streben an den Rändern. Alles endet an der Dachkante."""
    u1 = wall.width if u1 is None else u1
    top = lambda u: wall.top(min(max(u, 0.02), wall.width - 0.02)) - 0.1
    for z in rails:
        span = reach(wall, z, u0, u1)
        if span and span[1] - span[0] > 0.4:
            wall.beam(span[0], z, span[1], z, wide, color, 0, out)
    for low, high in zip(rails, rails[1:]):
        span = reach(wall, low, u0, u1)
        if not span or span[1] - span[0] < 0.6:
            continue
        holes = [(u - w / 2 - 0.1, u + w / 2 + 0.1, z, z + h) for _, u, z, w, h, *_ in windows if z < high and z + h > low and span[0] < u < span[1]]
        marks = sorted({span[0] + wide / 2, span[1] - wide / 2, *(x for hole in holes for x in hole[:2])})
        blocked = lambda u: any(a + 0.02 < u < b - 0.02 for a, b, _, _ in holes)
        posts = []
        for a, b in zip(marks, marks[1:]):
            count = 1 if blocked((a + b) / 2) else max(1, round((b - a) / step))
            posts += [a + (b - a) * i / count for i in range(count)]
        posts.append(marks[-1])
        for u in posts:
            if min(high, top(u)) - low > 0.3:
                wall.beam(u, low, u, min(high, top(u)), wide, color, 0, out)
        for a, b, z0, z1 in holes:  # Riegel unter und über dem Fenster
            for z in (z0 - 0.08, z1 + 0.08):
                if low + 0.15 < z < high - 0.15:
                    wall.beam(a, z, b, z, wide * 0.85, color, 0, out)
        fields = [(a, b) for a, b in zip(posts, posts[1:]) if b - a > 0.35 and not blocked((a + b) / 2)]
        for i, (a, b) in enumerate(fields):
            if min(top(a), top(b)) < low + 0.7:
                continue
            tall = min(high, top(a), top(b))
            if braces and (a == posts[0] or b == posts[-1]) and tall > high - 0.3:
                wall.beam(*((a, tall, b, low) if b == posts[-1] else (a, low, b, tall)), wide * 0.85, color, 0, out - 0.01)
            elif middle:
                wall.beam(a, (low + tall) / 2, b, (low + tall) / 2, wide * 0.8, color, 0, out - 0.005)


def infill(wall, u0, u1, z0, color, out=0.02, step=0.22, z1=99.0):
    """Andere Putzfarbe ab der Höhe z0 bis zur Dachkante."""
    edges = np.linspace(u0, u1, max(2, round((u1 - u0) / step) + 1))
    run = None
    for a, b in zip(edges, edges[1:]):
        high = min(z1, wall.top(max(a, 0.01)) - 0.04, wall.top(min(b, wall.width - 0.01)) - 0.04)
        if run and abs(run[2] - high) < 0.01:
            run = (run[0], b, high)
            continue
        if run and run[2] > z0:
            wall.box(run[0], run[1], z0, run[2], 0, out, color)
        run = (a, b, high)
    if run[2] > z0:
        wall.box(run[0], run[1], z0, run[2], 0, out, color)


def strips(wall, color, wide=0.45, left=True, right=True, z0=0.0, out=0.04, rows=False):
    """Ecklisenen, auf Wunsch mit Fugen wie Quader."""
    for on, a, b in ((left, 0.0, wide), (right, wall.width - wide, wall.width)):
        high = min(wall.top(a + 0.05), wall.top(b - 0.05)) - 0.05
        for z in np.arange(z0, high - 0.2, 0.46) if on and rows else []:
            wall.box(a, b, z, min(z + 0.42, high), 0, out + 0.02, color)
        if on:
            wall.box(a, b, z0, high, 0, out - 0.02 if rows else out, tuple(int(c * 0.86) for c in color) if rows else color)


def pipe(wall, u, high=None, low=0.1, color=PIPE, o=0.1):
    wall.rod(u, o, low, high or wall.top(min(max(u, 0.05), wall.width - 0.05)) - 0.1, 0.1, color)


def blooms(wall, u, z, wide, color=GERANIUM, o=0.16):
    """Blumenkasten mit Geranien aus wenigen Teilen, für lange Fensterreihen."""
    wall.box(u - wide / 2, u + wide / 2, z - 0.2, z - 0.05, o - 0.09, o + 0.09, (124, 96, 74))
    count = max(2, round(wide / 0.42))
    for i in range(count):
        v = u - wide / 2 + wide * (i + 0.5) / count
        wall.leaf(v, z + 0.02, o + 0.01, (0.46, 0.24, 0.3), HEDGE)
        for dv, dz in ((-0.11, 0.05), (0.09, 0.09), (0.0, -0.06)):
            wall.leaf(v + dv, z + dz, o + 0.12, (0.24, 0.17, 0.14), color)


def roof_at(wall, u, back):
    """Dachhöhe über dem Gebäudeboden, back Meter hinter der Wand."""
    x, z = wall.at(u, -back)
    return float(wall.kit.site.at("roof", ANCHOR[0] + x, ANCHOR[1] - z)) - wall.floor


def skylight(wall, u, back, w=0.85, long=1.15, glass=(120, 150, 168)):
    """Dachfenster, liegt in der Dachfläche."""
    a, b = roof_at(wall, u, back), roof_at(wall, u, back + 0.9)
    if not (np.isfinite(a) and np.isfinite(b)):
        return
    rise, flat = (b - a) / 0.9, long / np.hypot(1, (b - a) / 0.9)
    for grow, lift, color in ((0.0, 0.05, ANTHRACITE), (-0.1, 0.09, glass)):
        wall.slab(u - w / 2 - grow, u + w / 2 + grow, (-back - flat - grow, a + rise * (flat + grow) + lift), (-back + grow, a - rise * grow + lift), 0.07, color)


def dormer(wall, u, back, w, h, front, roof, deep=2.2, glass=GLAZED, frame=PALE, gable=0.0):
    """Gaube: Kasten, der aus dem Dach ragt, mit Fenster und flachem Dach oder Giebel (gable: Höhe des Giebels)."""
    low = roof_at(wall, u, back)
    if not np.isfinite(low):
        return
    wall.box(u - w / 2, u + w / 2, low - 0.5, low + h, -back - deep, -back, front)
    wall.box(u - w / 2 + 0.16, u + w / 2 - 0.16, low + 0.22, low + h - 0.14, -back, -back + 0.03, frame)
    for s in (-1, 1):
        a, b = sorted((u + s * 0.03, u + s * (w / 2 - 0.22)))
        wall.box(a, b, low + 0.29, low + h - 0.21, -back + 0.03, -back + 0.05, glass)
    if gable:
        for s in (-1, 1):
            wall.beam(u + s * (w / 2 + 0.16), low + h - 0.04, u, low + h + gable, 0.1, roof, -back - deep, -back + 0.16)
        wall.box(u - w / 4, u + w / 4, low + h, low + h + gable * 0.5, -back - 0.3, -back - 0.01, front)
    else:
        wall.slab(u - w / 2 - 0.12, u + w / 2 + 0.12, (-back - deep, low + h + 0.34), (-back + 0.16, low + h + 0.02), 0.1, roof)


def railing(wall, u0, u1, z, o, high=0.95, color=OAK, side=True, gap=0.14, solid=False):
    """Balkongeländer mit senkrechten Brettern, side: auch an beiden Seiten bis zur Wand."""
    for z1 in (z + 0.12, z + high):
        wall.box(u0, u1, z1 - 0.05, z1 + 0.05, o - 0.05, o + 0.05, color)
        for u in (u0, u1) if side else ():
            wall.box(u - 0.05, u + 0.05, z1 - 0.05, z1 + 0.05, 0, o, color)
    for u in np.arange(u0 + gap / 2, u1, gap):
        wall.box(u - gap * 0.34, u + gap * 0.34, z + 0.1, z + high, o - 0.015, o + 0.015, color, 0.05)
    for o1 in np.arange(0.1, o, gap * 1.4) if side else ():
        for u in (u0, u1):
            wall.box(u - 0.015, u + 0.015, z + 0.1, z + high, o1 - 0.04, o1 + 0.04, color, 0.05)
    if solid:
        wall.kit.solid(wall.at(u0, o), wall.at(u1, o), 0.12)


def boards(wall, color, step=0.34, z0=0.0, u0=0.0, u1=None):
    """Deckleisten einer senkrechten Bretterschalung."""
    for u in np.arange(u0 + step / 2, u1 or wall.width, step):
        high = wall.top(min(max(u, 0.02), wall.width - 0.02)) - 0.1
        if high > z0 + 0.3:
            wall.box(u - 0.035, u + 0.035, z0, high, 0, 0.03, color, 0.08)


def sconce(wall, u, z, color=IRON):
    """Laterne an der Hauswand."""
    wall.box(u - 0.03, u + 0.03, z + 0.05, z + 0.11, 0, 0.3, color)
    wall.box(u - 0.09, u + 0.09, z - 0.28, z + 0.02, 0.2, 0.38, (255, 232, 176))
    wall.box(u - 0.13, u + 0.13, z + 0.0, z + 0.06, 0.16, 0.42, color)


def hanging_sign(wall, u, z, text, kind="inn", w=0.9, h=0.6):
    """Ausleger quer zur Wand, von beiden Seiten zu lesen."""
    kit = wall.kit
    wall.box(u - 0.025, u + 0.025, z + h + 0.1, z + h + 0.15, 0, w + 0.3, IRON)
    wall.beam(u, z + h + 0.12, u, z + h - 0.3, 0.03, IRON, 0.03, 0.06)
    x, y = wall.at(u, w / 2 + 0.22)
    kit.put(BOX, x, wall.floor + z + h / 2, y, (w * 0.97, h * 0.97, 0.05), OAK, wall.turn + np.pi / 2)
    for side in (1, -1):
        sx, sy = wall.at(u + side * 0.03, w / 2 + 0.22)
        kit.signs.append([kind, text, sx, wall.floor + z + h / 2, sy, wall.turn + side * np.pi / 2, w, h])


# ---- Nordseite des Platzes ----

def red_house(k):
    """Marktplatz 14: weinrot mit beigen Ecken, rechts davon die Scheune mit dem roten Fachwerkband."""
    south, west, east = (k.wall("1671636", heading) for heading in (184, 272, 83))
    for wall in (south, east):
        strips(wall, SAND)
    strips(west, SAND, left=False)
    for u, back in ((4.2, 1.9), (10.4, 1.9)):
        skylight(south, u, back)
    for u, back in ((2.6, 1.7), (5.6, 2.2)):
        skylight(east, u, back)
    south.steps(8.7, 1.5, 0.12, 1)
    pipe(south, 0.16)
    pipe(east, east.width - 0.2)
    barn = k.wall("1671954", 74)
    barn.box(0, barn.width, 2.95, 5.22, 0, 0.022, (196, 66, 62))
    timber(barn, (202, 190, 166), (2.98, 4.1, 5.2), [o for o in FRONTS[("1671954", 74)] if o[2] > 3 and o[0] != 1], step=1.45, braces=False, middle=False)
    for u in (0.9, 5.4, 10.6, 15.8):
        barn.beam(u, 3.0, u + 0.7, 4.08, 0.14, (202, 190, 166), 0, 0.04)
    barn.box(0, 0.5, 0, 5.2, 0, 0.05, SAND)
    pipe(barn, 8.55, color=IRON)
    hall = k.wall("1671953", 168)
    hall.box(0, hall.width, -0.3, 0.5, 0, 0.04, (150, 146, 142))


def castle(k):
    """Marktplatz 12: gelb mit hellen Ecken und Gesimsen, im Süden der Turm mit dem Storchennest."""
    south, east, north, west = (k.wall("1671949", h, w) for h, w in ((169, 13.9), (79, 41.4), (349, 13.9), (259, 41.5)))
    for u0, u1, high in ((2.87, 3.47, 15.3), (10.68, 11.28, 15.3)):
        for z in np.arange(0.4, high, 0.62):  # Ecksteine des Turms
            wide = 0.18 if round(z / 0.62) % 2 else 0
            south.box(u0 - (wide if u0 > 5 else 0), u1 + (wide if u0 < 5 else 0), z, min(z + 0.58, high), 0, 0.045, WARM, 0.03)
    south.box(2.75, 11.4, 15.1, 15.34, 0, 0.12, WARM)
    south.box(2.68, 11.48, 15.34, 15.66, 0, 0.24, WARM)
    for wall, a in ((k.wall("1671949", 78.7, 5.05), 0), (k.wall("1671949", 258.7, 5.05), 0)):
        wall.box(-0.1, wall.width, 15.34, 15.66, 0, 0.24, WARM)
        wall.box(0, wall.width, 15.1, 15.34, 0, 0.12, WARM)
    # Portal mit Rundbogen, Laterne, Gedenktafel
    for s in (-1, 1):
        south.box(7.5 + s * 0.86 - 0.16, 7.5 + s * 0.86 + 0.16, 0, 2.25, 0, 0.1, WARM)
    arch(south, 7.5, 2.22, 0.86, WARM, 0.32, 0.1, 7)
    south.box(7.33, 7.67, 2.85, 3.3, 0, 0.14, WARM)
    south.box(6.85, 8.15, 2.35, 2.9, 0, 0.035, PALE)
    sconce(south, 7.5, 3.75)
    south.box(1.9, 3.2, 1.35, 1.9, 0, 0.06, ASH)
    south.steps(7.5, 2.2, 0.16, 1)
    # Lange Seiten: Gesims unter dem Dach, Ecksteine, Gitter vor den Fenstern unten
    for wall in (east, west):
        start, end = (5.6, 41.3) if wall is east else (0.1, 35.9)
        wall.box(start, end, 11.5, 11.78, 0, 0.16, WARM)
        wall.box(start, end, 11.3, 11.5, 0, 0.08, WARM)
        for z in np.arange(0.3, 11.2, 0.6):
            wide = 0.72 if round(z / 0.6) % 2 else 0.48
            for u in (0.0, wall.width - wide):
                if z < wall.top(u + 0.25) - 0.9:
                    wall.box(u, u + wide, z, z + 0.56, 0, 0.045, WARM, 0.03)
        for art, u, z, w, h, *_ in FRONTS[("1671949", 79, 41.4) if wall is east else ("1671949", 259, 41.5)]:
            for du in (-0.24, 0, 0.24) if art == SEGMENT else ():
                wall.box(u + du - 0.015, u + du + 0.015, z, z + h * 0.9, 0.07, 0.1, IRON)
            for dz in (0.35, 0.8) if art == SEGMENT else ():
                wall.box(u - w / 2, u + w / 2, z + dz, z + dz + 0.03, 0.06, 0.09, IRON)
        pipe(wall, 18.6 if wall is east else 22.8, 11.3)
    u = CASTLE_ROW[3]  # großer Rundbogen der Ostseite
    for s in (-1, 1):
        east.box(u + s * 1.47 - 0.2, u + s * 1.47 + 0.2, 0, 2.6, 0, 0.1, PALE)
    arch(east, u, 2.55, 1.47, PALE, 0.4, 0.1, 10)
    for i in range(5):  # Oberlicht im Bogen
        half = np.sqrt(max(0.0, 1.27 ** 2 - (0.1 + 0.25 * i) ** 2))
        east.box(u - half, u + half, 2.6 + 0.25 * i, 2.85 + 0.25 * i, 0, 0.035, GLAZED)
    for a in (-0.6, 0, 0.6):
        east.beam(u, 2.6, u + np.sin(a) * 1.25, 2.6 + np.cos(a) * 1.25, 0.06, PALE, 0, 0.05)
    east.steps(u, 3.0, 0.1, 1)
    north.box(0, north.width, 11.4, 11.7, 0, 0.14, WARM)
    strips(north, WARM, 0.55, z0=0.3)
    # Storchennest auf der Turmspitze und auf dem Kamin daneben, beide gibt es wirklich
    spots = [(south.at(u, -o), roof_at(south, u, o)) for u in np.linspace(5, 9.3, 18) for o in np.linspace(1.2, 4.6, 14)]
    (x, z), high = max(spots, key=lambda s: s[1])
    nest(k, x, z, south.floor + high - 0.15, 1.5, 2)
    (x, z), high = south.at(10.6, -3.4), roof_at(south, 10.6, 3.4)
    k.put(BOX, x, south.floor + high + 0.5, z, (0.6, 1.9, 0.6), (190, 104, 84), south.turn)
    nest(k, x, z, south.floor + high + 1.45, 1.1, 1)


def nest(k, x, z, y, wide, birds):
    """Storchennest: Kranz aus Reisig, darin Störche."""
    rnd = k.random
    k.put(ROD, x, y + 0.2, z, (wide * 0.86, 0.42, wide * 0.86), (118, 92, 70))
    for i in range(14):
        a = i * 0.449
        k.put(BOX, x + np.cos(a) * wide * 0.38, y + rnd.uniform(0.16, 0.44), z + np.sin(a) * wide * 0.38, (wide * 0.62, 0.06, 0.06), (142, 112, 84), a + np.pi / 2 + rnd.uniform(-0.3, 0.3), rnd.uniform(-0.16, 0.16), 0.12)
    for i in range(birds):
        side = 0.26 * (2 * i - birds + 1)
        bx, bz, turn = x + side, z + 0.05, 0.5 + i * 2.3
        dx, dz = np.cos(turn), -np.sin(turn)
        k.put(LEAF, bx, y + 1.02, bz, (0.62, 0.34, 0.3), PALE, turn, 0.25)
        k.put(LEAF, bx - dx * 0.24, y + 0.94, bz - dz * 0.24, (0.42, 0.2, 0.24), (40, 38, 42), turn, 0.2)
        k.put(BOX, bx + dx * 0.3, y + 1.26, bz + dz * 0.3, (0.09, 0.36, 0.09), PALE, turn, -0.3)
        k.put(LEAF, bx + dx * 0.36, y + 1.46, bz + dz * 0.36, (0.18, 0.14, 0.13), PALE, turn)
        k.put(BOX, bx + dx * 0.55, y + 1.42, bz + dz * 0.55, (0.32, 0.045, 0.045), (214, 62, 44), turn, -0.18)
        for s in (-0.05, 0.05):
            k.put(ROD, bx + dz * s, y + 0.62, bz - dx * s, (0.035, 0.6, 0.035), (214, 62, 44))


def blue_house(k):
    """Marktplatz 10: hellblau, Laden mit Haustür daneben, Fachwerkgiebel über dem ersten Stock, Weinranke. Dahinter der braune Bretteranbau."""
    south, west = k.wall("1671635", 177), k.wall("1671635", 267, 10.9)
    infill(south, 4.78, south.width, 6.02, PALE)
    gable = [o for o in FRONTS[("1671635", 177)] if o[2] > 6]
    timber(south, (126, 62, 46), (6.1, 7.98, 9.1), gable, 4.78, step=1.1)
    verge(south, (126, 62, 46), 0.2, 4.78, z=6.2)
    south.box(4.72, south.width, 5.9, 6.06, 0, 0.14, (126, 62, 46))
    south.vine(0.2, south.width - 0.1, 2.85, 3.35, IVY, 0.5)
    south.box(5.02, 5.1, 0.05, 2.6, 0.03, 0.09, PALE)
    south.steps(5.95, 2.1, 0.08, 1)
    south.sign("board", "Laden", 2.45, 2.68, 1.5, 0.28, 0.06)
    pipe(south, 0.14)
    pipe(south, south.width - 0.1)
    for wall in (k.wall("1671951", 263), k.wall("1671951", 83), k.wall("1671951", 350)):
        boards(wall, (102, 56, 50), 0.3, 2.7)
    carport = k.wall("1671951", 263)
    for u0, u1 in ((0.35, 3.0), (3.25, 5.9), (6.15, carport.width - 0.3)):  # offene Stellplätze unter dem Holzgeschoss
        carport.box(u0, u1, 0.0, 2.45, 0, 0.03, (62, 54, 52))
        carport.box(u0 + 0.1, u1 - 0.1, 0.0, 1.0, 0.03, 0.04, (84, 76, 72))
    carport.box(0, carport.width, 2.5, 2.72, 0, 0.1, (102, 56, 50))


def green_house(k):
    """Marktplatz 8: hellgrün mit Klinkersockel."""
    south, east = k.wall("1671633", 177), k.wall("1671633", 83)
    for wall, u in ((south, 7.35), (east, 0.12), (south, 0.16)):
        pipe(wall, u)
    for r in range(3):
        south.box(0, south.width, 0.1 + r * 0.16, 0.115 + r * 0.16, 0.045, 0.05, (190, 160, 140))
    east.sign("number", "8", 3.3, 2.5, 0.28, 0.22)


# ---- Hauptstraße ----

def pizzeria(k):
    """Hauptstraße 3: Lokal mit zwei Ladenfenstern, runden Schild und Stufen, hinten ein Holzvorbau."""
    east = k.wall("1671632", 78)
    east.steps(9.3, 2.0, 0.95, 3, 0.0, (176, 176, 174))
    k.solid(east.at(8.4, 0.9), east.at(10.2, 0.9), 0.15)
    for art, u, z, w, h, *_ in FRONTS[("1671632", 78)][:3]:
        for s in (-1, 1):
            east.box(u + s * (w / 2 + 0.11) - 0.13, u + s * (w / 2 + 0.11) + 0.13, 0.3, z + h + 0.1, 0, 0.06, (158, 168, 178))
        east.box(u - w / 2 - 0.3, u + w / 2 + 0.3, z + h + 0.06, z + h + 0.34, 0, 0.1, (158, 168, 178))
    for u, color in ((6.6, (222, 92, 60)), (12.1, (232, 176, 84))):  # Plakate unten im Schaufenster
        east.box(u - 0.76, u + 0.76, 1.3, 1.68, 0.04, 0.06, color)
    east.sign("oval", "Pizzeria", 10.75, 3.35, 0.85, 1.1, 0.07)
    east.rod(10.45, 0.55, 0.9, 1.6, 0.24, (70, 72, 76))
    for u, z in ((8.2, 3.2), (11.0, 3.2)):
        sconce(east, u, z)
    pipe(east, 0.15)
    pipe(east, east.width - 0.15)
    boards(k.wall("1671632", 258, 4.4), (118, 76, 62), 0.28, 2.6)


def bank(k):
    """Hauptstraße 5: graue Bank mit Ziegelschürze vor dem zweiten Stock, Gauben, Markise und Rampe am Eingang."""
    east, south, north, west = k.wall("1671631", 79), k.wall("1671631", 169), k.wall("1671631", 349, 13.11), k.wall("1671631", 259)
    tile, gutter = (176, 84, 66), (88, 70, 66)
    for wall in (east, west):
        wall.slab(-0.15, wall.width + 0.15, (0.0, 8.55), (0.42, 6.32), 0.12, tile)
        wall.box(-0.15, wall.width + 0.15, 6.14, 6.3, 0, 0.52, gutter)
        for u in np.linspace(2.9, wall.width - 2.9, 5):
            wall.box(u - 0.62, u + 0.62, 6.75, 8.3, 0, 0.44, PALE)
            for s in (-1, 1):
                wall.box(*sorted((u + s * 0.04, u + s * 0.5)), 6.95, 8.1, 0.44, 0.46, GLAZED)
            wall.slab(u - 0.78, u + 0.78, (0.0, 8.66), (0.62, 8.26), 0.1, tile)
        wall.box(0, wall.width, 3.86, 4.02, 0, 0.05, (190, 196, 198))
    for wall in (south, north):
        verge(wall, gutter, 0.26, z=6)
    east.box(2.4, 5.9, 3.1, 3.78, 0, 0.1, (150, 158, 166))
    east.sign("station", "Bank", 4.15, 3.14, 3.4, 0.6, 0.12)
    # Eingang: Markise, Rampe mit Geländer
    east.slab(7.3, 10.3, (0.02, 3.5), (1.05, 2.95), 0.07, (72, 74, 82))
    for u in np.arange(7.35, 10.3, 0.22):
        east.box(u, u + 0.16, 2.78, 2.96, 1.02, 1.06, (72, 74, 82))
    east.box(7.3, 11.4, -0.3, 0.42, 0.05, 1.5, (186, 186, 182))
    east.slab(11.4, 11.4 + 0.01, (0.05, 0.3), (1.5, 0.3), 0.1, CONCRETE)
    for i in range(6):
        east.box(11.4 + i * 0.55, 11.95 + i * 0.55, -0.3, 0.36 - i * 0.065, 0.05, 1.5, (186, 186, 182))
    for i, u in enumerate((9.95, 11.4, 13.0, 14.6)):
        base = 0.42 if u < 11.5 else 0.42 - (u - 11.4) * 0.12
        east.rod(u, 1.42, base - 0.1, base + 0.95, 0.05, STEEL)
    for dz in (0.45, 0.92):
        east.beam(9.95, 0.42 + dz, 11.4, 0.42 + dz, 0.05, STEEL, 1.4, 1.45)
        east.beam(11.4, 0.42 + dz, 14.6, 0.04 + dz, 0.05, STEEL, 1.4, 1.45)
    k.solid(east.at(9.95, 1.42), east.at(14.6, 1.42), 0.1)
    k.solid(east.at(7.4, 1.42), east.at(7.9, 1.42), 0.1)
    pipe(east, 0.16, 6.1)
    pipe(east, east.width - 0.16, 6.1)
    south.sign("station", "Bank", 0.62, 3.05, 0.7, 0.42, 0.06)


def main_street(k):
    """Hauptstraße 2, 4, 6, 8, 12 und die Fachwerkscheune gegenüber."""
    west = k.wall("1671689", 261)
    shed_plinth(west, 0.5)
    west.steps(6.15, 1.5, 0.55, 3)
    for u in (5.3, 7.0):  # Geländer an der Treppe
        west.rod(u, 1.0, -0.1, 1.35, 0.04, IRON)
        west.beam(u, 1.45, u, 1.35, 0.04, IRON, 0.05, 1.02)
        west.box(u - 0.02, u + 0.02, 1.33, 1.37, 0.05, 1.02, IRON)
    k.solid(west.at(5.3, 0.9), west.at(7.0, 0.9), 0.12)
    sconce(west, 7.15, 2.3)
    pipe(west, west.width - 0.12)
    lilac, side = k.wall("1671688", 259), k.wall("1671688", 169)
    for wall in (lilac, side):
        shed_plinth(wall, 0.72)
    lilac.sign("number", "4", 8.9, 2.3, 0.26, 0.2)
    pipe(lilac, 0.12)
    balcony = k.wall("1671693", 255)
    balcony.box(3.6, 6.8, 2.72, 2.9, 0, 1.3, CONCRETE)
    railing(balcony, 3.65, 6.75, 2.9, 1.25, 0.95, (170, 66, 58))
    blooms(balcony, 5.2, 3.95, 2.9, GERANIUM, 1.36)
    for heading, rails in ((167, (3.6, 4.85, 6.75, 8.2, 9.6)), (76, (3.6, 4.95))):
        wall = k.wall("1671941", heading)
        timber(wall, (128, 150, 166), rails, [o for o in FRONTS[("1671941", heading)] if o[2] > 3.4 and o[0] != 1], step=1.4)
        if heading == 167:
            verge(wall, (128, 150, 166), z=3.4)


def station_street(k):
    """Raiffeisenstraße 2, 4, 6 und 1."""
    west = k.wall("1671627", 257)
    west.box(4.9, 9.9, 3.08, 3.28, 0, 1.3, CONCRETE)
    railing(west, 4.95, 9.85, 3.28, 1.25, 0.92, (130, 92, 70))
    front = k.wall("1671628", 156)
    front.box(0.6, 7.2, 3.22, 3.42, 0, 1.25, CONCRETE)
    railing(front, 0.65, 7.15, 3.42, 1.2, 0.92, (126, 88, 68))
    blooms(front, 3.9, 4.45, 6.2, GERANIUM, 1.32)
    sconce(k.wall("1671628", 245), 2.9, 2.35)
    k.wall("1671627", 168).steps(5.9, 1.5, 0.35, 2)
    k.wall("1671629", 142).steps(6.8, 1.5, 0.35, 2)
    k.wall("1671638", 346).steps(10.4, 1.6, 0.16, 1)


# ---- Ostseite ----

def cafe(k):
    """Marktplatz 6: rosa mit grünen Gittern unter den Fenstern, Schaukasten und einem schwarzen Motorrad als Ausleger."""
    west, south, grey = k.wall("1671686", 254), k.wall("1671686", 162, 23.1), k.wall("1672067", 254)
    for art, u, z, w, *_ in FRONTS[("1671686", 254)]:
        for dz in (0.04, 0.24):
            west.box(u - w / 2 - 0.1, u + w / 2 + 0.1, z - 0.2 + dz, z - 0.17 + dz, 0.24, 0.27, (70, 104, 92))
        for v in np.arange(u - w / 2 - 0.08, u + w / 2 + 0.1, 0.16):
            west.box(v - 0.012, v + 0.012, z - 0.16, z + 0.08, 0.245, 0.265, (70, 104, 92))
    west.sign("cafe", "Café", 4.65, 2.15, 1.0, 1.1, 0.05)
    west.box(8.35, 9.3, 1.0, 2.05, 0, 0.07, PALE)
    west.box(8.43, 9.22, 1.08, 1.97, 0.07, 0.08, (232, 226, 206))
    for z in (3.0, 4.32):  # Motorrad, senkrecht an der Wand: Räder, Rahmen, Gabel, Tank, Sitzbank, Motor, Auspuff
        x, y = west.at(8.95, 0.2)
        k.put(RING, x, west.floor + z, y, (0.64, 0.64, 1.0), IRON, west.turn)
        west.box(8.89, 9.01, z - 0.06, z + 0.06, 0.14, 0.26, STEEL)
    west.beam(8.95, 3.0, 8.8, 3.62, 0.07, IRON, 0.16, 0.24)
    west.beam(8.95, 4.32, 8.6, 3.92, 0.06, STEEL, 0.15, 0.25)
    west.box(8.5, 8.56, 3.9, 3.96, 0.04, 0.5, IRON)
    west.box(8.58, 8.78, 3.52, 3.9, 0.11, 0.29, (96, 40, 40))
    west.box(8.62, 8.74, 3.02, 3.5, 0.13, 0.27, IRON)
    west.box(8.78, 9.06, 3.46, 3.84, 0.12, 0.28, STEEL)
    west.beam(9.06, 3.5, 9.1, 2.8, 0.07, STEEL, 0.26, 0.33)
    south.vine(8.2, 16.2, 0.3, 4.6, IVY, 0.75, 0.9)
    west.box(0.2, 0.85, 0.75, 1.85, 0.02, 0.3, (222, 206, 160))
    for wall in (west, south):
        pipe(wall, wall.width - 0.14 if wall is west else 0.14)
    pipe(grey, 0.14)
    station = k.wall("1672064", 255)
    station.box(0.4, station.width - 0.4, 3.78, 4.3, 0, 0.06, PALE)
    station.sign("fire", "FEUERWEHR", station.width / 2, 3.82, 4.4, 0.44, 0.08)
    barn, long = k.wall("1672063", 255), k.wall("1672063", 164)
    timber(barn, (134, 84, 62), (0.5, 3.1, 4.4, 5.9, 7.2), [(5, 2.4, 0.1, 2.8, 2.8)], step=1.3)
    verge(barn, (134, 84, 62), z=3)
    timber(long, (134, 84, 62), (0.5, 1.75, 2.95), FRONTS[("1672063", 164)], step=1.35)


def town_hall(k):
    """Rathaus: gelb mit weißen Bändern, Geranien an jedem Fenster, Portal mit Rundbogen, Fledermausgauben, Kamine, Fahnenmasten."""
    west, north, south = k.wall("1671685", 254), k.wall("1671685", 345), k.wall("1671685", 165, 13.7)
    edge, stone, mid = (238, 236, 230), (190, 188, 184), HALL_ROW[5]
    for wall, left, right in ((west, True, True), (north, False, True), (south, True, False)):
        strips(wall, edge, 1.1, left, right, 0.95, 0.06, rows=True)
        wall.box(0, wall.width, 4.2, 4.42, 0, 0.09, edge)
        wall.box(0, wall.width, 4.02, 4.2, 0, 0.05, edge)
        wall.box(0, wall.width, 8.3, 8.72, 0, 0.16, edge)
        wall.box(0, wall.width, 8.08, 8.3, 0, 0.08, edge)
        wall.box(0, wall.width, -0.4, 0.92, 0, 0.07, stone)
        wall.box(0, wall.width, 0.88, 0.98, 0, 0.1, edge)
    for u in HALL_ROW:
        for z in (1.3, 5.25):
            if u != mid or z > 4:
                blooms(west, u, z + 0.05, 1.3)
        if u != mid:  # Kellerfenster
            west.box(u - 0.4, u + 0.4, 0.12, 0.5, 0.07, 0.08, (104, 100, 100))
            west.box(u - 0.28, u + 0.28, 0.5, 0.62, 0.07, 0.08, (104, 100, 100))
    # Portal: Pilaster, Bogen, Balkonband
    for s in (-1, 1):
        west.box(mid + s * 1.42 - 0.26, mid + s * 1.42 + 0.26, 0, 4.05, 0, 0.16, edge)
        west.box(mid + s * 1.42 - 0.32, mid + s * 1.42 + 0.32, 3.6, 3.8, 0, 0.2, edge)
        west.box(mid + s * 2.15 - 0.24, mid + s * 2.15 + 0.24, 1.5, 2.15, 0.02, 0.05, (232, 226, 206))
    arch(west, mid, 2.7, 1.0, edge, 0.3, 0.12, 8)
    for i in range(4):
        half = np.sqrt(0.88 ** 2 - (0.1 + 0.2 * i) ** 2)
        west.box(mid - half, mid + half, 2.7 + 0.2 * i, 2.9 + 0.2 * i, 0, 0.035, GLAZED)
    for a in (-0.7, 0, 0.7):
        west.beam(mid, 2.7, mid + np.sin(a) * 0.85, 2.7 + np.cos(a) * 0.85, 0.05, PALE, 0, 0.05)
    west.sign("letters", "Rathaus", mid, 3.84, 1.9, 0.36, 0.17)
    west.steps(mid, 2.3, 0.2, 1, 0.0, stone)
    for u in (4.4, 9.95, 21.1, 26.65):
        pipe(west, u - 1.39, 8.2)
    for u in (4.2, 15.0, 21.9):
        pipe(north, u, 8.2)
    # Dach: Fledermausgauben, Kamine auf dem First
    for i, u in enumerate(np.linspace(4.6, 26.4, 5)):
        bat_dormer(west, u, 1.7)
    for u in (6.4, 12.6, 18.6, 24.6):
        back = max(np.arange(3.0, 9.0, 0.25), key=lambda b: roof_at(west, u, b))
        x, z = west.at(u, -back)
        y = west.floor + roof_at(west, u, back)
        k.put(BOX, x, y + 0.45, z, (0.95, 1.7, 0.62), (196, 104, 82), west.turn)
        k.put(BOX, x, y + 1.36, z, (1.08, 0.12, 0.75), (222, 206, 186), west.turn)
    for u in (9.3, 12.5, 18.5):  # Fahnenmasten
        x, z = west.at(u, 2.1)
        k.block(x, z, (0.11, 8.6, 0.11), (226, 226, 222), 0, -0.1, ROD)
        k.put(LEAF, x, k.soil(x, z) + 8.6, z, (0.2, 0.2, 0.2), (222, 190, 96))
        k.solids.append([x, z, 0.15])


def bat_dormer(wall, u, back, half=1.25, high=0.62):
    """Fledermausgaube: flacher geschwungener Buckel im Dach mit dunklem Fenster."""
    low = roof_at(wall, u, back)
    if not np.isfinite(low):
        return
    tile, curve = MARKET_LOOKS["1671685"][1], lambda t: high * (0.5 + 0.5 * np.cos(np.pi * t))
    marks = np.linspace(-1, 1, 9)
    for a, b in zip(marks, marks[1:]):
        wall.beam(u + a * half, low + curve(a) + 0.1, u + b * half, low + curve(b) + 0.1, 0.1, tile, -back - 1.7, -back + 0.12)
        h = min(curve(a), curve(b))
        if h > 0.12:
            wall.box(u + a * half, u + b * half, low - 0.1, low + h + 0.06, -back - 0.4, -back - 0.02, (70, 66, 70))
    wall.box(u - 0.3, u + 0.3, low + 0.1, low + high - 0.12, -back - 0.02, -back + 0.02, GLAZED)


# ---- Markgrafenplatz ----

def margrave(k):
    """Markgrafenplatz 1: ockergelber Giebel mit Stichbogenfenstern, hinten heller Flügel mit Holzbalkon."""
    west, south, back = k.wall("1671684", 250), k.wall("1671684", 167, 12.2), k.wall("1671684", 166, 17.6)
    back.box(0, back.width, -0.3, 7.55, 0, 0.02, (238, 234, 242))
    for z in (4.15, 8.0):
        west.box(0, west.width, z, z + 0.1, 0, 0.05, (206, 184, 130))
    verge(west, (98, 72, 62), 0.26, z=7)
    west.sign("inn", "Wirtshaus", 8.5, 3.28, 3.0, 0.78, 0.07)
    sconce(west, 8.5, 3.15)
    back.box(1.0, 8.2, 3.55, 3.75, 0, 1.45, WOOD)
    railing(back, 1.05, 8.15, 3.75, 1.4, 0.95, WOOD)
    for u in (1.1, 4.6, 8.1):
        back.box(u - 0.08, u + 0.08, 0, 7.0, 1.32, 1.48, WOOD)
    back.slab(0.8, 8.4, (0.0, 7.5), (1.75, 6.95), 0.1, (158, 78, 64))
    blooms(back, 4.6, 4.75, 6.6, GERANIUM, 1.54)
    for u in (1.1, 4.6, 8.1):
        k.solids.append([*back.at(u, 1.4), 0.15])
    south.steps(10.2, 1.9, 0.35, 2)
    barn = k.wall("1672062", 171)
    infill(barn, 0.02, barn.width - 0.02, 4.9, (122, 84, 68), 0.02, 0.3)
    boards(barn, (104, 70, 58), 0.4, 4.9)
    lilac, mint = k.wall("1671657", 73), k.wall("1671658", 73)
    for wall in (lilac, mint):
        pipe(wall, 0.14)
        wall.steps(5.4, 1.4, 0.22, 1)
    side = k.wall("1671657", 341)
    side.box(1.3, 2.5, 3.5, 3.9, 0.02, 0.05, PALE)
    planks = (92, 72, 64)
    for heading in (74, 159, 339, 254):
        wall = front_or_none(k, "1672001", heading)
        if wall:
            boards(wall, planks, 0.32)


# ---- Südseite ----

def corner_house(k):
    """Marktplatz 1: zur Straße niedrig und weiß, rechts ein Quergiebel mit Fachwerk, den die Gebäudedaten nicht kennen."""
    east, north = k.wall("1671656", 58), k.wall("1671656", 331)
    green, beam, a, b = MARKET_LOOKS["1671656"][0], (134, 78, 60), 8.75, 13.53
    mid, eaves, ridge = (a + b) / 2, 5.25, 7.9
    east.box(0, a, -0.3, 3.05, 0, 0.022, (250, 248, 242))
    east.box(a, b, 2.6, eaves, -3.0, 0.02, green)
    rows = np.linspace(eaves, ridge, 13)
    for z0, z1 in zip(rows, rows[1:]):
        half = (b - a) / 2 * (ridge - z1) / (ridge - eaves)
        if half > 0.05:
            east.box(mid - half - 0.06, mid + half + 0.06, z0, z1, -1.0, 0.02, green)
    for s in (-1, 1):  # Dachflächen des Quergiebels
        x = (b - a) / 2 + 0.3
        east.beam(mid + s * x, eaves - 0.3, mid, ridge + 0.06, 0.13, MARKET_LOOKS["1671656"][1], -4.6, 0.38)
        east.beam(mid + s * x, eaves - 0.38, mid, ridge - 0.03, 0.08, beam, 0.22, 0.34)
    for z, half in ((2.95, 2.39), (3.95, 2.39), (5.2, 2.39), (6.55, 1.25)):
        east.beam(mid - half, z, mid + half, z, 0.17, beam, 0.02, 0.07)
    for u in (a + 0.1, a + 0.95, a + 1.75, mid, a + 3.0, a + 3.85, b - 0.1):
        east.beam(u, 2.95, u, 5.2, 0.16, beam, 0.02, 0.07)
    for u, high in ((mid - 1.25, 6.4), (mid - 0.48, 6.95), (mid + 0.48, 6.95), (mid + 1.25, 6.4)):
        east.beam(u, 5.2, u, high, 0.15, beam, 0.02, 0.07)
    for u0, u1 in ((a + 0.95, a + 0.15), (b - 0.95, b - 0.15)):
        east.beam(u0, 3.0, u1, 5.1, 0.14, beam, 0.02, 0.06)
    for u, z, w, h in ((a + 1.35, 4.05, 0.72, 1.0), (a + 2.7, 4.05, 0.72, 1.0), (a + 4.1, 4.05, 0.62, 1.0), (mid, 5.65, 0.66, 0.85)):
        east.box(u - w / 2 - 0.06, u + w / 2 + 0.06, z - 0.06, z + h + 0.06, 0.02, 0.075, PALE)
        east.box(u - w / 2, u + w / 2, z, z + h, 0.07, 0.085, GLAZED)
        east.box(u - 0.025, u + 0.025, z, z + h, 0.08, 0.095, PALE)
    for u in np.arange(0.05, 2.4, 0.3):  # Bretter an der Wange des Giebels
        east.box(a - 0.03, a + 0.01, 3.05 + u * 0.95, 5.1, -u - 0.3, -u, (150, 84, 58), 0.07)
    for u, back in ((3.4, 1.3), (6.2, 1.4)):
        skylight(east, u, back, 0.9, 1.3)
    pipe(east, a - 0.12, 2.95)
    verge(north, (110, 82, 70), 0.2, z=3)


def info_house(k):
    """Infohäuschen an der Kreuzung: schwarz-weißes Fachwerk unter einem Zeltdach, blaue Schilder mit dem i."""
    beam = (58, 50, 48)
    for heading in (341, 251, 161, 70):
        wall = k.wall("1671998", heading)
        timber(wall, beam, (0.35, 1.45, 2.55), (), step=1.15, wide=0.2)
        wall.box(0, wall.width, -0.3, 0.3, 0, 0.05, (176, 170, 160))
        k.solid(wall.at(0.2, 0.05), wall.at(wall.width - 0.2, 0.05), 0.08)
    front, side = k.wall("1671998", 341), k.wall("1671998", 251)
    front.box(0.5, 2.1, 0.75, 2.2, 0.05, 0.1, (92, 66, 54))
    front.sign("plan", "Ipsheim", 1.3, 0.82, 1.45, 1.3, 0.12)
    front.sign("info", "i", 2.75, 2.45, 0.5, 0.5, 0.2)
    side.sign("info", "i", 1.8, 2.45, 0.5, 0.5, 0.2)
    for wall, u in ((front, 2.75), (side, 1.8)):
        wall.box(u - 0.24, u + 0.24, 2.46, 2.94, 0.02, 0.19, STEEL)


def south_side(k):
    """Marktplatz 3 und 5: Giebelhäuser hinter dem Parkplatz, an Nr. 5 Weinreben über die ganze Länge, dahinter Fachwerkscheunen."""
    yellow, gable = k.wall("1671654", 86), k.wall("1671654", 355)
    yellow.vine(0.2, yellow.width - 0.2, 2.75, 3.3, IVY, 0.55)
    yellow.vine(3.3, 3.9, 0.3, 2.8, IVY, 0.5)
    gable.vine(0.3, gable.width - 0.3, 2.7, 3.25, IVY, 0.55)
    k.wall("1671655", 342).sign("number", "3", 7.6, 2.5, 0.26, 0.2)
    k.wall("1671655", 72).steps(8.3, 1.5, 0.45, 2)
    yellow.steps(5.4, 1.5, 0.35, 2)
    for name in ("1671992", "1671993"):
        for heading in (72, 342):
            wall = front_or_none(k, name, heading)
            if wall:
                timber(wall, (146, 140, 134), (0.6, 2.2, 3.7, 5.2, 6.6), (), step=1.3)


def front_or_none(k, name, *which):
    return k.wall(name, *which) if front_of(k.houses[name], *which) else None


def inn(k):
    """Marktplatz 7: Gasthof mit rotbraunen Gewänden, Schriftzug, Treppe, Efeu und Weinfässern, daneben Garage und grauer Flügel mit Glaserker."""
    east, north, link, wing = k.wall("1671653", 84, 17.0), k.wall("1671653", 355, 12.4), k.wall("1671653", 355, 6.5), k.wall("1671653", 355, 9.2)
    red = TRIMS["1671653"][0]
    for wall, base in ((east, 1.75), (north, 1.55)):
        for art, u, z, w, h, *_ in FRONTS[("1671653", 84, 17.0) if wall is east else ("1671653", 355, 12.4)]:
            if art == SEGMENT:
                blooms(wall, u, z + 0.03, w + 0.3)
        wall.box(0, wall.width, 0.9, base + 0.75, 0, 0.05, (206, 180, 146))
        wall.box(0, wall.width, 8.75, 8.95, 0, 0.1, (232, 206, 166))
    east.sign("gothic", "Gasthof", 10.9, 5.5, 5.4, 0.72, 0.04)
    north.sign("gothic", "Gasthof", 5.6, 5.45, 5.0, 0.7, 0.04)
    north.sign("crest", "", 5.9, 2.35, 0.62, 0.72, 0.1)
    # Portal mit Vorbau und Treppe
    for s in (-1, 1):
        east.box(7.1 + s * 0.95 - 0.14, 7.1 + s * 0.95 + 0.14, 2.7, 5.25, 0, 0.22, red)
    east.box(5.9, 8.3, 5.2, 5.42, 0, 0.42, red)
    east.box(6.05, 8.15, 5.42, 5.56, 0, 0.3, red)
    east.box(6.0, 8.2, 1.2, 2.72, 0.05, 1.5, (196, 176, 148))
    for i in range(7):
        east.box(6.05, 8.15, 1.2, 2.72 - (i + 1) * 0.15, 1.5 + i * 0.3, 1.84 + i * 0.3, (206, 196, 180), 0.03)
    for u in (6.02, 8.18):
        for o, base in ((0.2, 2.72), (1.5, 2.72), (3.5, 1.75)):
            east.rod(u, o, base - 0.1, base + 0.95, 0.045, IRON)
        east.slab(u - 0.025, u + 0.025, (0.1, 3.65), (1.5, 3.65), 0.05, IRON)
        east.slab(u - 0.025, u + 0.025, (1.5, 3.65), (3.5, 2.68), 0.05, IRON)
        k.solid(east.at(u, 0.2), east.at(u, 3.5), 0.12)
    steps = [np.array([*(ANCHOR + np.array(east.at(u, o)) * (1, -1)), east.floor + z]) for u, o, z in ((6.05, 0.0, 2.72), (8.15, 0.0, 2.72), (8.15, 1.55, 2.72), (6.05, 1.55, 2.72))]
    down = [np.array([*(ANCHOR + np.array(east.at(u, o)) * (1, -1)), east.floor + z]) for u, o, z in ((6.05, 1.5, 2.72), (8.15, 1.5, 2.72), (8.15, 3.75, 1.65), (6.05, 3.75, 1.65))]
    for ring in (steps, down):
        k.decks += [np.array(ring[:3]), np.array([ring[0], ring[2], ring[3]])]
    east.vine(8.3, 9.3, 1.7, 4.4, IVY, 0.6)
    east.vine(0.1, 3.6, 4.75, 5.3, IVY, 0.5)
    for i, (u, z) in enumerate(((11.3, 1.62), (12.15, 1.62), (11.72, 2.3))):  # drei Weinfässer, liegend gestapelt
        barrel(k, east, u, z + 0.3, 1.1)
    k.solid(east.at(11.0, 1.1), east.at(12.5, 1.1), 0.4)
    for u in (10.4, 13.3, 14.4, 15.5):
        x, z = east.at(u, 0.7)
        k.bush(x, z, 0.85, HEDGE, 0, (240, 226, 120) if u > 13 else None)
    for wall, u, z in ((east, 12.3, 4.6), (north, 2.95, 4.6), (north, 9.15, 4.75)):
        sconce(wall, u, z)
    hanging_sign(east, 15.75, 6.0, "Gasthof", w=1.0, h=0.66)
    skylight(east, 5.0, 2.2, 0.6, 0.7)
    skylight(east, 10.5, 3.4, 0.6, 0.7)
    north.vine(10.2, 12.2, 1.5, 3.0, (74, 110, 62), 0.6)
    # Zwischenbau: Ziegelschräge über Tür und Garage, rotes Terrassengeländer
    link.slab(-0.1, link.width + 0.1, (0.0, 4.35), (1.35, 3.45), 0.1, (190, 92, 72))
    link.box(-0.1, link.width + 0.1, 3.3, 3.48, 1.24, 1.36, (176, 172, 168))
    link.box(0, link.width, 4.2, 4.36, -0.2, 0.06, ASH)
    railing(link, 0.0, link.width, 4.36, 0.0, 0.85, (166, 56, 52), side=False, gap=0.2)
    blooms(link, 1.1, 2.1, 1.0)
    link.leaf(3.55, 2.1, 0.25, (0.45, 1.7, 0.45), HEDGE)
    # Grauer Flügel: Putzfugen, Erker aus Glas mit roten Rahmen
    wing.box(0, wing.width, 0.9, 5.2, 0, 0.02, (214, 210, 200))
    infill(wing, 0, wing.width, 5.2, (206, 202, 194), 0.02, 0.3)
    for z in np.arange(1.9, 5.4, 0.55):
        wing.box(0, wing.width, z, z + 0.035, 0.0, 0.03, (164, 160, 152))
    wing.box(0, wing.width, 0.8, 1.75, 0, 0.05, (168, 166, 160))
    wing.box(2.95, 6.25, 5.15, 8.6, 0.0, 1.0, PALE)
    for z0, z1, tone in ((5.3, 5.95, (236, 238, 238)), (6.05, 7.2, GLAZED), (7.3, 8.45, GLAZED)):
        for i in range(4):
            wing.box(3.05 + i * 0.79, 3.77 + i * 0.79, z0, z1, 1.0, 1.02, tone)
        for o in (0.15, 0.58):
            wing.box(2.92, 2.95, z0, z1, o, o + 0.36, tone)
            wing.box(6.25, 6.28, z0, z1, o, o + 0.36, tone)
    for z in (5.15, 5.95, 7.2, 8.45):
        wing.box(2.9, 6.3, z, z + 0.1, 0.0, 1.05, (150, 48, 48))
    for i in range(5):
        wing.box(2.94 + i * 0.79, 3.06 + i * 0.79, 5.2, 8.5, 0.98, 1.05, (150, 48, 48))
    wing.slab(2.8, 6.4, (0.0, 9.0), (1.2, 8.6), 0.1, MARKET_LOOKS["1671653"][1])
    verge(wing, (112, 84, 72), 0.24, z=8)


def barrel(k, wall, u, z, o):
    """Liegendes Fass mit Blick auf den Deckel."""
    turn, x0, z0 = wall.turn, *wall.at(u, o)
    dx, dz = np.sin(turn), np.cos(turn)
    for s, wide in ((0.0, 0.8), (-0.3, 0.7), (0.3, 0.7)):
        k.put(ROD, x0 + dx * s, wall.floor + z, z0 + dz * s, (wide, 0.34, wide), (132, 84, 56), turn + np.pi / 2, np.pi / 2)
    for s in (-0.16, 0.16, 0.46):
        k.put(ROD, x0 + dx * s, wall.floor + z, z0 + dz * s, (0.83 if abs(s) < 0.2 else 0.74, 0.05, 0.83 if abs(s) < 0.2 else 0.74), (74, 62, 58), turn + np.pi / 2, np.pi / 2)


def white_house(k):
    """Marktplatz 9: weiß, hohes Glasfeld mit spitzem Abschluss und zwei kleinen Balkonen. Daneben Nr. 13."""
    bay = k.wall("1671652", 349, 3.49)
    for z in (2.72, 5.5):  # Geländer vor den oberen Türen
        for dz in (0.45, 0.95):
            bay.box(0.3, 3.2, z + dz, z + dz + 0.04, 0.3, 0.34, STEEL)
        for u in np.arange(0.35, 3.25, 0.19):
            bay.box(u - 0.012, u + 0.012, z + 0.1, z + 0.97, 0.31, 0.33, STEEL)
        bay.box(0.25, 3.25, z, z + 0.1, 0, 0.36, (206, 206, 204))
    for u, z0, z1 in ((1.02, 8.3, 9.0), (2.48, 8.3, 9.0), (1.75, 8.3, 9.75)):  # schräge Scheiben im Giebel
        bay.box(u - (0.3 if u == 1.75 else 0.42), u + (0.3 if u == 1.75 else 0.42), z0, z1, 0, 0.05, GLAZED)
    bay.beam(0.45, 8.95, 1.75, 10.05, 0.12, PALE, 0, 0.07)
    bay.beam(3.05, 8.95, 1.75, 10.05, 0.12, PALE, 0, 0.07)
    bay.box(1.69, 1.81, 0.2, 9.9, 0.0, 0.07, PALE)
    for u in (0.1, 3.39):
        bay.box(u - 0.1, u + 0.1, 0, 8.9, 0, 0.05, (230, 230, 228))
    door = k.wall("1671650", 350, 3.6)
    door.slab(0.5, 3.1, (0.0, 2.95), (1.1, 2.6), 0.08, (196, 98, 72))
    door.steps(1.8, 1.8, 0.25, 1)


def pink_corner(k):
    """Marktplatz 15: helles Rosa, rotes Traufbrett, schmiedeeiserner Ausleger."""
    north, east = k.wall("1671648", 4), k.wall("1671648", 94)
    north.box(0, north.width, north.top(4) - 0.32, north.top(4) - 0.08, 0, 0.1, (140, 52, 52))
    blooms(north, 5.1, 1.0, 1.1, (224, 120, 140))
    for z in (4.1, 4.9):
        north.box(0.62, 0.66, z, z + 0.04, 0, 0.9, IRON)
    x, y = north.at(0.64, 0.62)
    k.put(RING, x, north.floor + 4.5, y, (0.7, 0.7, 0.7), IRON, north.turn + np.pi / 2)
    for dz, size in ((0.0, 0.16), (-0.14, 0.14), (0.05, 0.13)):
        k.put(LEAF, x + dz * 0.5, north.floor + 4.42 + dz, y, (size,) * 3, (110, 66, 130))
    pipe(north, 8.9)
    pipe(east, 0.14)
    east.vine(8.4, 9.6, 0.2, 3.0, (196, 120, 132), 0.5)


# ---- Westseite ----

def half_timbered(k):
    """Marktplatz 18: schwarzes Fachwerk über weißem Erdgeschoss, grüne Läden."""
    beam = (66, 56, 52)
    south, east, west = k.wall("1671640", 178), k.wall("1671640", 89, 9.5), k.wall("1671640", 268)
    plain = lambda *key: [o for o in FRONTS[("1671640", *key)] if o[2] > 3 and o[0] != 1]
    timber(south, beam, (3.0, 5.75, 8.35, 9.9), plain(178), step=1.15)
    verge(south, beam, 0.22, z=3)
    timber(east, beam, (3.0, 5.8), plain(89, 9.5), step=1.1)
    timber(west, beam, (3.0, 5.8), plain(268), u0=6.0, step=1.2)
    for u in np.arange(0.5, south.width, 0.85):  # Balkenköpfe
        south.box(u - 0.09, u + 0.09, 2.72, 2.9, 0, 0.13, beam)
    sconce(east, 6.2, 2.3)
    east.steps(5.3, 1.5, 0.5, 2)
    wing = k.wall("1671640", 89.2, 8.5)  # Laube am hinteren Teil
    wing.box(0.2, 8.3, 2.7, 2.86, 0, 1.1, WOOD)
    railing(wing, 0.25, 8.25, 2.86, 1.05, 0.9, WOOD)


def peach_house(k):
    """Marktplatz 16: pfirsichfarben mit dunklen Läden, Kletterpflanze an der Westecke."""
    south, west = k.wall("1671639", 187), k.wall("1671639", 260)
    verge(south, (98, 66, 56), 0.18, z=5)
    south.vine(0.0, 0.5, 0.2, 4.6, IVY, 0.5)
    west.vine(0.3, 2.4, 0.2, 4.4, IVY, 0.6, 0.8)
    south.sign("number", "16", 0.95, 2.75, 0.26, 0.2)


def savings_bank(k):
    """Kirchplatz 2: unten Klinker und rote Fensterfelder, darüber ein Betonbalkon über die ganze Breite."""
    south, east = k.wall("1671615", 178), k.wall("1671615", 89)
    brick, red = (196, 170, 142), (196, 58, 54)
    for wall, holes in ((south, ((0.95, 2.85), (3.25, 5.15), (6.6, 8.6))), (east, ((1.3, 3.3), (5.6, 7.6), (9.9, 11.9)))):
        at = 0.0
        for a, b in [*holes, (wall.width, wall.width)]:
            wall.box(at, a - 0.1, -0.3, 3.0, 0, 0.05, brick)
            at = b + 0.1
        wall.box(0, wall.width, 2.72, 3.05, 0, 0.06, brick)
    for u in (1.9, 4.2):
        for s in (-1, 1):
            south.box(u + s * 0.86 - 0.1, u + s * 0.86 + 0.1, 0.6, 2.72, 0.02, 0.08, red)
    south.sign("fire", "Bank", 7.6, 2.72, 1.8, 0.42, 0.09)
    south.box(-0.2, south.width + 0.1, 3.1, 3.32, 0, 1.7, CONCRETE)
    south.box(-0.2, south.width + 0.1, 3.32, 4.25, 1.6, 1.72, (212, 206, 196))
    for u in (-0.2, south.width):
        south.box(u, u + 0.1, 3.32, 4.25, 0, 1.6, (212, 206, 196))
    blooms(south, 2.6, 4.45, 3.4, GERANIUM, 1.66)
    south.slab(-0.3, south.width + 0.2, (0.0, 7.5), (2.0, 6.95), 0.1, (196, 92, 68))
    for u in (0.1, south.width - 0.1):
        south.box(u - 0.07, u + 0.07, 4.2, 7.0, 1.58, 1.72, WOOD)
    verge(south, (110, 82, 70), 0.24, z=7)
    pipe(east, 0.15)
    x, z = south.at(2.95, 3.4)  # Fahnenmast
    k.block(x, z, (0.1, 7.4, 0.1), (226, 226, 222), 0, -0.1, ROD)
    k.solids.append([x, z, 0.15])


BUILDERS = [(red_house, ("1671636", "1671954", "1671953")), (castle, ("1671949",)), (blue_house, ("1671635", "1671951")), (green_house, ("1671633",)), (pizzeria, ("1671632",)),
            (bank, ("1671631",)), (main_street, ("1671689", "1671688", "1671693", "1671941")), (station_street, ("1671627", "1671628", "1671629", "1671638")),
            (cafe, ("1671686", "1672067", "1672064", "1672063")), (town_hall, ("1671685",)), (margrave, ("1671684", "1672062", "1671657", "1671658", "1672001")),
            (corner_house, ("1671656",)), (info_house, ("1671998",)), (south_side, ("1671655", "1671654", "1671992", "1671993")), (inn, ("1671653",)),
            (white_house, ("1671652", "1671650")), (pink_corner, ("1671648",)), (half_timbered, ("1671640",)), (peach_house, ("1671639",)), (savings_bank, ("1671615",))]


def dress(k):
    trims(k)
    for build, names in BUILDERS:
        if all(name in k.houses for name in names):
            build(k)
