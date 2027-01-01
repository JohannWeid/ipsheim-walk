"""Ausstattung: Büsche, Zäune, Laternen, Bänke, Autos und andere Kleinteile.

Echt sind nur Büsche und Hecken (Oberflächenmodell minus Gelände, geprüft am Grün des Luftbilds), die Bahnlinie und die
Lage von Friedhof, Spielplatz, Sportplatz und Weinbergen, dazu das Sportgelände aus sport.py. Alles andere ist erfunden und steht nach Regeln dort, wo es
hinpasst (fester Zufall, bei jedem Build gleich).

Winkel wie in three.js: Drehung um die Hochachse, bei 0 zeigt die Länge nach Osten und die Vorderseite nach Süden.
"""
import random

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

from facades import DOOR, GARAGE
from ground import center_dashes, contour_mesh, field_from_mask, height_on, resample
from landuse import CODE
from sport import claim, covers, equip, present

# Reihenfolge wie in web/props.js
KINDS = ["bush", "hedge", "picket", "lattice", "wall", "bench", "lamp", "bin", "planter", "pot", "car", "fountain", "shelter", "swing", "slide",
         "sandbox", "grave", "vine", "goal", "bale", "sleeper", "bed", "parasol", "gnome", "woodpile", "townsign", "flowers", "laundry",
         "biggoal", "handgoal", "railing", "net", "mast", "dugout", "stand", "flag", "hoop", "beachnet", "rock"]
KIND = {name: i for i, name in enumerate(KINDS)}

turn_front = lambda d: float(np.arctan2(d[0], -d[1]))  # Vorderseite zeigt in Richtung d (Ost, Nord)
turn_along = lambda d: float(np.arctan2(d[1], d[0]))  # Länge liegt in Richtung d
front_of = lambda a: np.array([np.sin(a), -np.cos(a)])
along_of = lambda a: np.array([np.cos(a), np.sin(a)])


class Stage:
    """Merkt sich, was wo steht, und beantwortet Fragen nach freiem Platz."""

    def __init__(self, w):
        self.w, self.grid, self.bbox = w, w["grid"], w["bbox"]
        self.fields, self.classes = w["fields"], w["classes"]
        self.fields["house"] = np.where(w["built"], -1.0, ndimage.distance_transform_edt(~w["built"]) / self.grid.res).astype(np.float32)
        self.taken, self.turf = np.zeros(self.grid.shape, bool), np.zeros(self.grid.shape, bool)
        self.rows = []
        self.trees = cKDTree(w["peaks"][:, :2]) if len(w["peaks"]) else cKDTree(np.zeros((1, 2)))

    def at(self, name, e, n):
        return self.fields[name][self.grid.cell(e, n)]

    def is_class(self, e, n, *names):
        return np.isin(self.classes[self.grid.cell(e, n)], [CODE[c] for c in names])

    def inside(self, e, n, margin=3):
        return (e > self.bbox[0] + margin) & (e < self.bbox[2] - margin) & (n > self.bbox[1] + margin) & (n < self.bbox[3] - margin)

    def box(self, e, n, angle, length, depth):
        """Punkte eines Rechtecks im Abstand von höchstens 0,5 m."""
        a, f = along_of(angle), front_of(angle)
        u = np.linspace(-length / 2, length / 2, int(length * 2) + 2)
        v = np.linspace(-depth / 2, depth / 2, int(depth * 2) + 2)
        u, v = (g.ravel() for g in np.meshgrid(u, v))
        return e + u * a[0] + v * f[0], n + u * a[1] + v * f[1]

    def free(self, e, n, angle=0.0, length=0.6, depth=0.6, road=0.25, walk=0.05, house=0.1, trunk=0.5):
        """Ist das Rechteck frei von Fahrbahn, Gehsteig, Häusern, Wasser, Gleisen, Stämmen und anderen Dingen?"""
        if not self.inside(e, n):
            return False
        x, y = self.box(e, n, angle, length, depth)
        if self.taken[self.grid.cell(x, y)].any() or self.trees.query([e, n])[0] < max(length, depth) / 2 + trunk:
            return False
        limits = (("road", road), ("walk", walk), ("house", house), ("water", 0.6), ("rail", 1.0))
        return all((self.at(name, x, y) > limit).all() for name, limit in limits)

    def put(self, kind, e, n, angle=0.0, size=1.0, high=1.0, rise=0.0, tone=0.0, claim=None):
        lift = 0.11 if self.at("walk", e, n) < 0 else 0.0
        z = float(height_on(self.w["surface"], self.bbox, e, n)) + lift
        self.rows.append([e, n, z, KIND[kind], angle, size, high, rise, tone])
        if claim:
            self.taken[self.grid.cell(*self.box(e, n, angle, *claim))] = True

    def count(self, kind):
        return sum(r[3] == KIND[kind] for r in self.rows)


def spread(points, gap):
    """Lässt von dicht liegenden Punkten nur einen je gap Meter übrig: Indizes."""
    kept, tree = [], {}
    for i, (e, n) in enumerate(points):
        c, r = int(e // gap), int(n // gap)
        if all(np.hypot(e - x, n - y) >= gap for dc in (-1, 0, 1) for dr in (-1, 0, 1) for x, y in tree.get((c + dc, r + dr), [])):
            tree.setdefault((c, r), []).append((e, n))
            kept.append(i)
    return kept


def bushes(s):
    """Büsche und Hecken: echte Lage und Höhe."""
    w, f = s.w, s.fields
    height, green = w["height"], w["green"]
    crown = ndimage.binary_dilation(height > 2.6, iterations=2)
    open_land = np.isin(s.classes, [CODE["field"], CODE["vineyard"], CODE["none"]])
    grassy = np.isin(s.classes, [CODE["meadow"], CODE["sport"]])
    mask = (height > np.where(grassy, 1.1, 0.55)) & (height <= 2.6) & (green > 0.03) & ~crown & ~open_land
    mask &= (f["house"] > 0.6) & (f["road"] > 0.4) & (f["walk"] > 0.3) & (f["path"] > 0.4) & (f["water"] > 0.4) & (f["rail"] > 0.8)
    mask = ndimage.binary_opening(mask, iterations=1)
    row, col = np.nonzero(mask)
    order = np.random.default_rng(2).permutation(len(row))
    e, n = s.grid.centers(row[order], col[order])
    kept = spread(np.column_stack([e, n]), 1.0)
    tall = ndimage.maximum_filter(np.where(mask, height, 0), size=3)[row[order], col[order]]
    rng = random.Random(2)
    for i in kept:
        high = max(0.6, tall[i] * 0.95)
        look = rng.uniform(0, 6.28), rng.uniform(0.6, 0.76) + 0.12 * high, high, 0.0, rng.random()
        if not s.taken[s.grid.cell(e[i], n[i])]:
            s.put("bush", e[i], n[i], *look)
    s.leafy = mask


def polylines(rims):
    """Verkettet gerichtete Randstrecken zu Linien."""
    key = lambda p: (round(p[0], 2), round(p[1], 2))
    follow = {key(a): (a, b) for a, b in rims}
    starts = set(follow) - {key(b) for _, b in rims}
    lines = []
    while follow:
        k = starts.pop() if starts else next(iter(follow))
        line = []
        while k in follow:
            a, b = follow.pop(k)
            line.append(a)
            k = key(b)
        if line:
            lines.append(np.array([*line, b]))
    return lines


def runs(mask):
    """Zusammenhängende Stücke True: (Anfang, Ende)."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(int), [0]])))
    return list(zip(edges[::2], edges[1::2]))


def fences(s):
    """Zäune, Mäuerchen und Schnitthecken zwischen Straße und Garten. Vor gepflasterten Einfahrten bleibt offen."""
    f = s.fields
    edge = np.minimum(f["road"], f["walk"])
    own, open_land = (np.isin(s.classes, [CODE[c] for c in names]) for names in (("home", "garden", "farmyard", "industry", "public"), ("street", "lane", "square")))
    front = np.maximum(field_from_mask(own, 0.7), 0.3 - edge)  # Grundstücke ohne das, was die Straße einnimmt
    houses = [h for h in s.w["town"]["houses"] if h["address"]] or s.w["town"]["houses"]
    if not houses:
        return
    near = cKDTree(np.array([h["ground"][:, :2].mean(axis=0) for h in houses]))
    _, rims = contour_mesh(front + 0.15, s.grid)
    slope = np.gradient(ndimage.gaussian_filter(front, 1.0))
    for line in polylines(rims):
        if len(line) < 8:
            continue
        line, way = resample(line, 0.25)
        cell = s.grid.cell(line[:, 0], line[:, 1])
        out = np.column_stack([-slope[1][cell], slope[0][cell]])  # ins Grundstück hinein
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
        e, n = (line + out * 0.8).T
        garden = s.is_class(e, n, "home", "garden", "farmyard", "public") & (s.at("paved", e, n) > 0.15) & (s.at("house", e, n) > 0.5)
        ahead = s.grid.cell(*np.clip(line - out * 1.1, [s.bbox[0], s.bbox[1]], [s.bbox[2], s.bbox[3]]).T)
        garden &= (open_land[ahead] | (edge[ahead] < 0.3)) & (edge[cell] < 9)
        clear = (s.at("house", *line.T) > 0.35) & (s.at("path", e, n) > 0.8) & (s.at("water", e, n) > 0.8) & (s.at("rail", e, n) > 1.5)
        hedge = ndimage.uniform_filter1d((s.leafy[s.grid.cell(e, n)] | s.leafy[cell]).astype(float), 9) > 0.55
        good = ndimage.binary_opening(ndimage.binary_closing(garden, iterations=1) & clear & ~hedge & s.inside(e, n), iterations=5)
        _, owner = near.query(np.column_stack([e, n]))
        for a, b in runs(good):
            cuts = [a, *(a + 1 + np.flatnonzero(np.diff(owner[a:b]))), b]  # je Grundstück ein Stück
            for c, d in zip(cuts, cuts[1:]):
                if d - c >= 6:
                    build_fence(s, line[c:d], int(owner[(c + d) // 2]))


def build_fence(s, line, number):
    rng = random.Random(f"zaun {number}")
    style = rng.choices(["none", "hedge", "picket", "lattice", "wall"], [0.1, 0.28, 0.32, 0.12, 0.18])[0]
    tone, high = rng.random(), {"hedge": rng.uniform(0.9, 1.35), "wall": rng.uniform(0.5, 0.75)}.get(style, 1.0)
    if style == "none":
        return
    count = max(1, round((len(line) - 1) * 0.25 / 2.0))
    posts = line[np.linspace(0, len(line) - 1, count + 1).astype(int)]
    z = height_on(s.w["surface"], s.bbox, posts[:, 0], posts[:, 1])
    for (a, za), (b, zb) in zip(zip(posts, z), zip(posts[1:], z[1:])):
        length = float(np.linalg.norm(b - a))
        if length > 0.4:
            middle = (a + b) / 2
            s.rows.append([*middle, (za + zb) / 2, KIND[style], turn_along(b - a), length, high, zb - za, tone])
            s.taken[s.grid.cell(*s.box(*middle, turn_along(b - a), length, 0.3))] = True


def lamps(s):
    """Straßenlaternen etwa alle 32 m, abwechselnd links und rechts."""
    spots = []
    near = s.fields["house"] < 22
    for road in s.w["roads"]:
        if road["kind"] != "road":
            continue
        line, way = road["points"], road["way"]
        for turn, i in enumerate(range(16, len(line) - 6, 64)):
            for sign in ((1, -1) if turn % 2 else (-1, 1)):
                side = np.array([-way[i][1], way[i][0]]) * sign
                steps = np.arange(road["half"] + 0.3, road["half"] + 3.0, 0.1)
                e, n = line[i][0] + side[0] * steps, line[i][1] + side[1] * steps
                walk = s.at("walk", e, n) < -0.1
                k = np.flatnonzero(walk)[-1] if walk.any() else 3  # Hinterkante des Gehsteigs
                p = np.array([e[k], n[k]])
                if not s.inside(*p) or not near[s.grid.cell(*p)] or s.at("road", *p) < 0.2 or s.at("house", *p) < 0.3:
                    continue
                if s.taken[s.grid.cell(*p)] or any(np.hypot(*(p - q)) < 21 for q in spots):
                    continue
                spots.append(p)
                s.put("lamp", *p, turn_front(-side), claim=(0.5, 0.5))
                break


def doorsteps(s, openings):
    """Hausbänke, Blumentöpfe und Autos vor Türen und Garagen."""
    rng = random.Random(5)
    for e, n, z, angle, width, high, art, *_ in openings:
        front, along, p = front_of(angle), along_of(angle), np.array([e, n])
        if art == DOOR and z - high / 2 < height_on(s.w["surface"], s.bbox, e, n) + 0.8:
            sign = rng.choice((1, -1))
            if rng.random() < 0.13:
                q = p + along * sign * (width / 2 + 1.35) + front * 0.42
                back = q - front * 0.75
                if s.free(*q, angle, 1.7, 0.5, house=0.0, walk=-9) and s.at("house", *back) < 0:
                    s.put("bench", *q, angle, tone=rng.random(), claim=(1.9, 0.7))
            for side in (1, -1):
                q = p + along * side * (width / 2 + 0.42) + front * 0.34
                if rng.random() < 0.3 and s.free(*q, angle, 0.3, 0.3, house=0.0, walk=-9):
                    s.put("pot", *q, rng.uniform(0, 6), rng.uniform(0.85, 1.25), tone=rng.random(), claim=(0.4, 0.4))
        if art == GARAGE and rng.random() < 0.42:
            q = p + front * rng.uniform(3.0, 3.8) + along * rng.uniform(-0.2, 0.2)
            if s.free(*q, angle, 1.9, 4.3, road=0.4, walk=0.2) and s.at("paved", *q) < 0.3:
                s.put("car", *q, angle + (np.pi if rng.random() < 0.7 else 0), tone=rng.random(), claim=(2.0, 4.6))


def roadside(s):
    """Parkende Autos, Bänke mit Mülleimer, Kübel, Bushäuschen und Ortsschilder entlang der Straßen."""
    rng = random.Random(8)
    seats, tubs, signs = [], [], []
    town = ndimage.binary_dilation(np.isin(s.classes[::4, ::4], [CODE[c] for c in ("home", "farmyard", "industry", "public")]), iterations=9)
    in_town = lambda p: town[tuple(np.minimum(np.array(s.grid.cell(*p)) // 4, np.array(town.shape) - 1))]
    for road in s.w["roads"]:
        line, way, half = road["points"], road["way"], road["half"]
        left = np.column_stack([-way[:, 1], way[:, 0]])
        for i in range(24, len(line) - 24, 12):
            sign = rng.choice((1, -1))
            side, p = left[i] * sign, line[i]
            if road["kind"] == "road" and road["paved"] and not road["main"] and half >= 2.4 and rng.random() < 0.13:
                q = p + side * (half - 0.95)
                edge = [line[i + d] + left[i + d] * sign * (half + 0.9) for d in (-14, -7, 0, 7, 14)]
                x, y = s.box(*q, turn_along(way[i]), 4.6, 2.0)
                if s.inside(*q) and s.at("house", *q) < 16 and all(s.at("road", *c) > 0.3 for c in edge) and not s.taken[s.grid.cell(x, y)].any():
                    heading = way[i] * (-1 if sign > 0 else 1)
                    s.put("car", *q, turn_front(heading), tone=rng.random(), claim=(2.2, 9.0))
                    continue
            if road["kind"] == "road" and s.inside(*p) and s.at("house", *p) < 25:
                q = p + side * (half + 2.4)
                green = s.at("paved", *(q + side * 0.8)) > 0.4 or s.is_class(*q, "square", "park", "cemetery")
                if green and rng.random() < 0.3 and all(np.hypot(*(q - c)) > 55 for c in seats) and s.free(*q, turn_front(-side), 2.0, 0.7):
                    s.put("bench", *q, turn_front(-side), tone=rng.random(), claim=(2.2, 0.9))
                    seats.append(q)
                    b = q + way[i] * 1.6
                    if s.free(*b, 0, 0.4, 0.4):
                        s.put("bin", *b, turn_front(-side), claim=(0.6, 0.6))
                    continue
                q = p + side * (half + 2.1)
                if np.hypot(*(q - np.array(s.w["origin"][:2]))) < 190 and all(np.hypot(*(q - c)) > 17 for c in tubs) and s.at("paved", *q) < 0 \
                        and s.free(*q, turn_front(-side), 1.3, 0.8, house=1.4):
                    s.put("planter", *q, turn_front(-side), tone=rng.random(), claim=(1.5, 0.9))
                    tubs.append(q)
            if road["kind"] in ("track", "path") and rng.random() < 0.22:
                q = p + side * (half + 1.0)
                if all(np.hypot(*(q - c)) > 150 for c in seats) and s.free(*q, turn_front(-side), 2.0, 0.8, house=2) and s.trees.query(q)[0] < 14:
                    s.put("bench", *q, turn_front(-side), tone=rng.random(), claim=(2.2, 0.9))
                    seats.append(q)
        if not road["main"]:
            continue
        inside = np.array([in_town(p) for p in line])
        for i in np.flatnonzero(np.diff(inside.astype(int))):
            out = way[i] * (1 if inside[i] else -1)  # ortsauswärts
            q = line[i] + np.array([-out[1], out[0]]) * (half + 1.3)  # rechts, wer hineinfährt
            if all(np.hypot(*(q - c)) > 160 for c in signs) and s.free(*q, turn_front(out), 1.2, 0.3):
                s.put("townsign", *q, turn_front(out), claim=(1.2, 0.4))
                signs.append(q)
    stops = []
    for road in sorted((r for r in s.w["roads"] if r["main"]), key=lambda r: np.hypot(*(r["points"].mean(axis=0) - np.array(s.w["origin"][:2])))):
        line, way = road["points"], road["way"]
        for i in range(20, len(line) - 20, 4):
            for sign in (1, -1):
                side = np.array([-way[i][1], way[i][0]]) * sign
                for gap in (2.4, 2.9, 3.4):
                    q = line[i] + side * (road["half"] + gap)
                    if len(stops) < 3 and all(np.hypot(*(q - c)) > 330 for c in stops) and s.inside(*q) and s.at("house", *q) < 20 \
                            and s.free(*q, turn_front(-side), 3.4, 1.7, house=0.5, trunk=0.8):
                        s.put("shelter", *q, turn_front(-side), claim=(4.0, 2.2))
                        stops.append(q)


def fountain(s):
    """Ein Brunnen auf der freiesten gepflasterten Stelle am Marktplatz, dazu Bänke."""
    e0, n0 = s.w["origin"][:2]
    best = None
    for e in np.arange(e0 - 45, e0 + 45, 1.0):
        for n in np.arange(n0 - 35, n0 + 35, 1.0):
            if s.at("paved", e, n) > -1 or np.hypot(e - e0, n - n0) < 9:
                continue
            room = min(s.at("road", e, n) - 1.0, s.at("walk", e, n), s.at("house", e, n) - 1.5, s.trees.query([e, n])[0] - 0.5)
            score = room - 0.03 * np.hypot(e - e0, n - n0)
            if room > 1.7 and (best is None or score > best[0]):
                best = (score, e, n)
    if best is None:
        return
    _, e, n = best
    s.put("fountain", e, n, 0.4, claim=(4.2, 4.2))
    for angle in (0.4, 2.0, 3.54, 5.1):
        q = np.array([e, n]) + front_of(angle) * 3.3
        if s.free(*q, angle + np.pi, 1.8, 0.6, house=0.6):
            s.put("bench", *q, angle + np.pi, tone=0.2, claim=(2.0, 0.8))


def first_car(s):
    """Ein Auto gleich beim Startpunkt, damit man das Fahren sofort entdeckt."""
    start, best = np.array(s.w["origin"][:2]), None
    ways = [(p, w) for road in s.w["roads"] if road["kind"] == "road" for p, w in zip(road["points"], road["way"])]
    if not ways:
        return
    points = cKDTree([p for p, _ in ways])
    for de in np.arange(-20, 20, 1.0):
        for dn in np.arange(-20, 20, 1.0):
            p, away = start + (de, dn), np.hypot(de + 9, dn - 4)  # am liebsten schräg rechts vor dem Spieler
            if abs(dn) < 3 or (best and away >= best[0]):
                continue
            angle = turn_front(ways[points.query(p)[1]][1])
            if s.at("paved", *p) < 0 and s.free(*p, angle, 2.6, 5.4, road=0.6, walk=0.3, house=0.8, trunk=0.8):
                best = (away, p, angle)
    if best:
        s.put("car", *best[1], best[2], tone=0.0, claim=(2.6, 5.4))


def axis_of(ring):
    """Richtung der längsten Seite."""
    legs = np.roll(ring, -1, axis=0) - ring
    leg = legs[np.linalg.norm(legs, axis=1).argmax()]
    return leg / np.linalg.norm(leg)


def rows_in(ring, name, s, step, gap):
    """Punkte in Reihen entlang der längsten Seite einer Fläche: (Ost, Nord), Richtung."""
    a = axis_of(ring)
    b = np.array([-a[1], a[0]])
    u, v = ring @ a, ring @ b
    uu, vv = np.meshgrid(np.arange(u.min() + step / 2, u.max(), step), np.arange(v.min() + gap / 2, v.max(), gap))
    pts = uu.ravel()[:, None] * a + vv.ravel()[:, None] * b
    pts = pts[s.inside(*pts.T)]
    return pts[s.is_class(*pts.T, name)] if len(pts) else pts, a


def pitch(s, ring):
    """Größtes Spielfeld, das auf die Fläche passt: (Mitte, Richtung, Länge, Breite) oder None."""
    lo, hi = ring.min(axis=0), ring.max(axis=0)
    empty = s.fields["house"] > 2
    good = np.isin(s.classes, [CODE["sport"]]) & (s.w["height"] < 0.7) & (s.fields["path"] > 0) & (s.fields["paved"] > 0) & (s.fields["road"] > 0)
    for length, width in ((96, 60), (84, 54), (70, 46), (54, 34), (40, 25)):
        best = None
        for angle in np.arange(0, np.pi, np.pi / 24):
            for e in np.arange(lo[0], hi[0], 5):
                for n in np.arange(lo[1], hi[1], 5):
                    a, f = along_of(angle), front_of(angle)
                    u, v = (g.ravel() for g in np.meshgrid(np.linspace(-0.5, 0.5, 17) * length, np.linspace(-0.5, 0.5, 11) * width))
                    x, y = e + u * a[0] + v * f[0], n + u * a[1] + v * f[1]
                    if s.inside(x, y).all() and empty[s.grid.cell(x, y)].all():
                        share = good[s.grid.cell(x, y)].mean()
                        if share > 0.975 and (best is None or share > best[0]):
                            best = (share, np.array([e, n]), angle)
        if best:
            return best[1], best[2], length, width
    return None


def stroke(a, b, width=0.12):
    """Gerade weiße Linie als Vierecke in 2-m-Stücken, damit sie dem Gelände folgt."""
    count = max(1, int(np.linalg.norm(b - a) / 2))
    way = (b - a) / np.linalg.norm(b - a)
    side = np.array([-way[1], way[0]]) * width / 2
    pts = [a + (b - a) * t for t in np.linspace(0, 1, count + 1)]
    return [[p - side, q - side, q + side, p + side] for p, q in zip(pts, pts[1:])]


def places(s):
    """Friedhof, Spielplatz, Sportplatz, Weinberge, Heuballen. Liefert die Linien der Spielfelder."""
    rng, lines, pitches = random.Random(11), [], []
    for name, rings in s.w["areas"]:
        ring = np.asarray(rings[0])
        if name == "cemetery":
            pts, a = rows_in(ring, name, s, 1.9, 3.1)
            for e, n in pts:
                if rng.random() < 0.82 and s.free(e, n, turn_along(a), 1.0, 1.6, house=1.5) and s.at("path", e, n) > 1 and s.at("paved", e, n) > 0.2:
                    s.put("grave", e, n, turn_along(a), rng.uniform(0.85, 1.1), rng.uniform(0.85, 1.2), tone=rng.random(), claim=(1.2, 2.0))
        elif name == "vineyard":
            pts, a = rows_in(ring, name, s, 2.4, 2.3)
            for e, n in pts:
                if s.free(e, n, turn_along(a), 2.2, 0.5) and s.at("path", e, n) > 0.8:
                    d = height_on(s.w["surface"], s.bbox, np.array([e, e + a[0]]), np.array([n, n + a[1]]))
                    s.put("vine", e, n, turn_along(a), 2.4, rng.uniform(0.9, 1.1), rise=float(d[1] - d[0]) * 2.4, tone=rng.random())
        elif name == "playground":
            c = ring.mean(axis=0)
            for kind, dx, dy, size in (("swing", -4, 2.5, (3.4, 2.4)), ("slide", 3.5, 3, (1.4, 4)), ("sandbox", 3, -3.5, (3, 3)), ("bench", -4, -4, (2, 0.8))):
                for k in range(40):
                    q = c + np.array([dx, dy]) + np.array([rng.uniform(-1, 1), rng.uniform(-1, 1)]) * k * 0.15
                    if s.is_class(*q, "playground") and s.free(*q, 0.3, *size):
                        s.put(kind, *q, 0.3, tone=rng.random(), claim=size)
                        break
        elif name == "sport" and not (present(s.w) and covers(ring)):  # das eingemessene Gelände steht in sport.py
            found = pitch(s, ring)
            if not found or any(np.hypot(*(found[0] - q)) < 50 for q in pitches):
                continue
            c, angle, length, width = found
            pitches.append(c)
            a, f = along_of(angle), front_of(angle)
            spot = lambda u, v: c + a * u * length / 2 + f * v * width / 2
            for p, q in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((0, -1), (0, 1))):
                lines += stroke(spot(*p), spot(*q))
            for sign in (-1, 1):
                deep, wide = min(16.5, length * 0.16) / (length / 2), min(20, width * 0.3) / (width / 2)
                corner = [spot(sign, -wide), spot(sign * (1 - deep), -wide), spot(sign * (1 - deep), wide), spot(sign, wide)]
                for p, q in zip(corner, corner[1:]):
                    lines += stroke(p, q)
                s.put("goal", *spot(sign, 0), turn_front(-a * sign), claim=(8, 2))
            circle = [c + (along_of(t) * min(9.15, width * 0.15)) for t in np.linspace(0, 2 * np.pi, 33)]
            for p, q in zip(circle, circle[1:]):
                lines += stroke(p, q)
    # Heuballen in lockeren Gruppen auf Wiesen
    row, col = np.nonzero(np.isin(s.classes[::20, ::20], [CODE["meadow"]]))
    for k in random.Random(3).sample(range(len(row)), min(26, len(row))):
        e, n = s.grid.centers(row[k] * 20, col[k] * 20)
        angle = rng.uniform(0, 3)
        for j in range(rng.randint(2, 5)):
            q = np.array([e, n]) + along_of(angle) * j * rng.uniform(7, 11) + front_of(angle) * rng.uniform(-2, 2)
            if s.free(*q, 0, 2, 2, road=4, house=12, trunk=2) and s.is_class(*q, "meadow") and s.at("path", *q) > 1.5 and s.at("rail", *q) > 4:
                s.put("bale", *q, angle + rng.uniform(-0.3, 0.3), rng.uniform(0.9, 1.1), tone=rng.random(), claim=(2, 2))
    return lines


def gardens(s):
    """Beete, Sonnenschirme, Wäschespinnen, Gartenzwerge, Holzstapel und Blumen an Hauswänden."""
    rng = random.Random(13)
    for house in s.w["town"]["houses"]:
        ring = house["ground"][:, :2]
        if ring_turn(ring) < 0:
            ring = ring[::-1]
        barn, extras = house["kind"] == "barn", 0
        for a, b in zip(ring, np.roll(ring, -1, axis=0)):
            length = np.linalg.norm(b - a)
            if length < 2.5:
                continue
            t = (b - a) / length
            out = np.array([t[1], -t[0]])
            angle = turn_front(out)
            if barn and length > 4.5 and rng.random() < 0.2:
                q = a + t * rng.uniform(1.6, length - 1.6) + out * 0.5
                if s.free(*q, angle, 2.4, 0.6, house=0.0, road=0.5):
                    s.put("woodpile", *q, angle, tone=rng.random(), claim=(2.6, 0.8))
            if house["kind"] != "house":
                continue
            for u in np.arange(0.9, length - 0.8, 1.1):  # Blumen an der Wand, wo Rasen davor liegt
                q = a + t * u + out * 0.55
                if rng.random() < 0.4 and s.at("paved", *(q + out * 0.3)) > 0.1 and s.free(*q, angle, 0.5, 0.3, house=0.0, trunk=0.8):
                    s.put("flowers", *q, rng.uniform(0, 6), rng.uniform(0.8, 1.25), tone=rng.random(), claim=(0.6, 0.6))
            for _ in range(3):  # Dinge im Garten
                q = a + t * rng.uniform(0, length) + out * rng.uniform(2.2, 9)
                kind, size = rng.choices([("bed", (2.6, 1.4)), ("parasol", (2.6, 2.6)), ("laundry", (2.4, 2.4)), ("gnome", (0.5, 0.5))], [0.45, 0.25, 0.12, 0.18])[0]
                if extras < 2 and rng.random() < 0.3 and s.inside(*q) and s.is_class(*q, "home", "garden", "farmyard") and s.at("paved", *q) > 0.2 \
                        and not s.leafy[s.grid.cell(*q)] and s.free(*q, angle, *size, road=2.5, walk=1.6, house=0.8, trunk=1.0):
                    s.put(kind, *q, angle, rng.uniform(0.9, 1.1), tone=rng.random(), claim=size)
                    extras += 1


def ring_turn(ring):
    x, y = ring[:, 0] - ring[0, 0], ring[:, 1] - ring[0, 1]
    return x @ np.roll(y, -1) - y @ np.roll(x, -1)


def railway(s):
    """Schwellen als Kleinteile, die Schienen als Dreiecke (Ost, Nord, Höhe)."""
    tris = []
    for axis in s.w["axes"]:
        if axis["kind"] != "rail":
            continue
        line, way = resample(axis["points"], 0.65)
        ok = s.inside(*line.T)
        z = height_on(s.w["surface"], s.bbox, *line.T)
        crossing = s.at("road", *line.T) < 0.4
        for p, d, good, over in zip(line, way, ok, crossing):
            if good and not over:
                s.put("sleeper", *p, turn_front(d))
        side = np.column_stack([-way[:, 1], way[:, 0]])
        for sign in (-1, 1):
            for i in range(0, len(line) - 3, 3):
                if not ok[i] or not ok[i + 3]:
                    continue
                low, high = -0.05, 0.03 if crossing[i:i + 4].any() else 0.2
                a0, a1 = line[i] + side[i] * (sign * 0.75 - 0.04), line[i] + side[i] * (sign * 0.75 + 0.04)
                b0, b1 = line[i + 3] + side[i + 3] * (sign * 0.75 - 0.04), line[i + 3] + side[i + 3] * (sign * 0.75 + 0.04)
                at = lambda p, k, h: (*p, z[k] + h)
                for q in ([at(a0, i, high), at(a1, i, high), at(b1, i + 3, high), at(b0, i + 3, high)],
                          [at(a0, i, low), at(a0, i, high), at(b0, i + 3, high), at(b0, i + 3, low)],
                          [at(a1, i, high), at(a1, i, low), at(b1, i + 3, low), at(b1, i + 3, high)]):
                    tris += [q[0], q[1], q[2], q[0], q[2], q[3]]
    return np.array(tris).reshape(-1, 3)


def plants(s):
    """Bewuchs je Zelle: 0 keiner, 1 Rasen, 2 Wiese, 3 wildes Grün, 4 Acker, 5 Sportrasen, 6 Beet."""
    f, out = s.fields, np.zeros(s.grid.shape, np.uint8)
    for value, names in ((1, ("home", "farmyard", "industry", "public", "garden", "park", "cemetery", "playground", "street", "lane", "square")),
                         (2, ("meadow", "vineyard")), (3, ("wild", "wood", "stream", "pond", "rail")), (4, ("field",)), (5, ("sport",))):
        out[np.isin(s.classes, [CODE[n] for n in names])] = value
    out[f["bed"] < 0] = 6
    out[s.w["lawn"]] = 1
    bare = s.taken & ~s.turf
    for name, edge in (("paved", 0.2), ("road", 0.15), ("walk", 0.15), ("path", 0.2), ("water", 0.2), ("rail", 0.2), ("house", 0.35)):
        bare |= f[name] < edge
    out[bare & ~s.w["lawn"] | s.w["firm"]] = 0
    return out


# So viel Platz (Radius in Metern) braucht ein Ding, damit es nicht im Busch verschwindet
ELBOW_ROOM = {"bench": 1.3, "lamp": 0.5, "bin": 0.7, "gnome": 0.9, "bed": 1.5, "parasol": 1.7, "laundry": 1.6, "flowers": 0.6, "planter": 0.8}


def prune(rows):
    """Nimmt die wenigen Büsche weg, in denen sonst Bänke, Beete und Ähnliches steckten."""
    bush = np.flatnonzero(rows[:, 3] == KIND["bush"])
    if not len(bush):
        return rows
    crowns, drop = cKDTree(rows[bush, :2]), set()
    for kind, room in ELBOW_ROOM.items():
        for near in crowns.query_ball_point(rows[rows[:, 3] == KIND[kind], :2], room + 0.6):
            drop.update(near)
    return np.delete(rows, bush[sorted(drop)], axis=0)


def place_props(w, openings, out):
    """Stellt alles auf und schreibt Schienen (rails.bin), weiße Linien (dashes.bin) und Bewuchs (plants.png).

    Liefert die Zeilen für props.bin.
    """
    s = Stage(w)
    origin = w["origin"]
    s.taken[s.fields["house"] < 0] = True
    fountain(s)
    first_car(s)
    claim(s)
    bushes(s)
    lines = places(s)
    equip(s)
    doorsteps(s, openings)
    fences(s)
    roadside(s)
    lamps(s)
    gardens(s)
    rails = railway(s)
    if len(rails):
        rails = np.column_stack([rails[:, 0] - origin[0], rails[:, 2] - origin[2], origin[1] - rails[:, 1]])
    rails.astype("<f4").tofile(out / "rails.bin")

    quads = np.concatenate([center_dashes(w["roads"]), np.array(lines).reshape(-1, 4, 2)])
    h = height_on(w["surface"], w["bbox"], quads[..., 0], quads[..., 1]) + 0.02
    q = np.stack([quads[..., 0] - origin[0], h - origin[2], origin[1] - quads[..., 1]], axis=-1)
    q[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3).astype("<f4").tofile(out / "dashes.bin")
    s.fields = {**s.fields, "paved": w["paving"], "path": w["paths"]}  # erst hier, damit alles Übrige an seinem Platz bleibt
    Image.fromarray(plants(s)).save(out / "plants.png")
    return prune(np.array(s.rows).reshape(-1, 9))
