"""Fassaden: verteilt Fenster, Türen, Tore und Läden auf die Wände der LoD2-Gebäude.

Echt sind Wandflächen, Nutzung, Traufhöhe und was davor liegt. Fenster und Türen selbst stehen in keinen
offenen Daten, sie werden nach Regeln gesetzt (fester Zufall je Gebäude, also bei jedem Build gleich).
"""
import random

import numpy as np

WINDOW, SHUTTER, SMALL, DOOR, GARAGE, GATE, ARCHED, LOUVER = range(8)
# nur an den nachgebauten Häusern (landmarks.py, market_looks.py), die letzten beiden sind die Kirchenfenster (church_looks.py)
BROWN, BLUE, MUNTIN, ROLLER, BAND, GLASS, PLANKS, NARROW, CASEMENT, SINGLE, SEGMENT, SHOP, LEAD, LOW = range(8, 22)
ROOF_RES = 4  # Zellen pro Meter im Dachhöhenraster

WHITE = (255, 255, 255)
SHUTTERS = [(92, 140, 96), (156, 98, 66), (176, 84, 66), (96, 134, 156), (206, 164, 98), (118, 152, 128)]
DOORS = [(162, 104, 66), (120, 82, 62), (86, 128, 104), (98, 126, 152), (232, 224, 208), (184, 78, 62), (214, 160, 78)]
GARAGES = [(244, 238, 224), (204, 198, 186), (164, 116, 80), (120, 132, 146), (226, 206, 170)]
GATES = [(156, 108, 72), (130, 90, 64), (178, 128, 86), (102, 134, 104), (150, 84, 66)]


def row(art, us, z, w, h, color=WHITE):
    return [(art, u, z, w, h, color) for u in us]


def with_shutters(us, z, w, h, color, art=WINDOW):
    return row(art, us, z, w, h) + [(SHUTTER, u + s * w * 0.76, z, w * 0.48, h, color) for u in us for s in (-1, 1)]


def kind_of(function, has_address=False, area=0.0):
    code = (function or "").split("_")[-1]
    if code == "2463":
        return "garage"
    if code == "1610":
        return "canopy"
    if code in ("3041", "3043"):
        return "church"
    if code in ("2000", "9998", "2523") and (not has_address or area > 700):
        return "barn"  # auch Hallen; mit Adresse und kleiner ist es meist ein Hof- oder Geschäftshaus
    return "house"


def roof_raster(bbox, roofs):
    """Höchste Dachhöhe je Zelle, -inf wo kein Dach ist. roofs: Dreiecke (n, 3, 3)."""
    e0, n0, e1, n1 = bbox
    grid = np.full(((n1 - n0) * ROOF_RES, (e1 - e0) * ROOF_RES), -np.inf, np.float32)
    for tri in roofs:
        x, y = (tri[:, 0] - e0) * ROOF_RES, (n1 - tri[:, 1]) * ROOF_RES
        det = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(det) < 1e-6:
            continue
        c0, c1 = max(int(x.min()), 0), min(int(x.max()) + 1, grid.shape[1])
        r0, r1 = max(int(y.min()), 0), min(int(y.max()) + 1, grid.shape[0])
        if c0 >= c1 or r0 >= r1:
            continue
        px, py = np.arange(c0, c1)[None, :] + 0.5 - x[0], np.arange(r0, r1)[:, None] + 0.5 - y[0]
        u = (px * (y[2] - y[0]) - py * (x[2] - x[0])) / det
        v = (py * (x[1] - x[0]) - px * (y[1] - y[0])) / det
        z = np.where((u >= 0) & (v >= 0) & (u + v <= 1),
                     tri[0, 2] + u * (tri[1, 2] - tri[0, 2]) + v * (tri[2, 2] - tri[0, 2]), -np.inf)
        grid[r0:r1, c0:c1] = np.maximum(grid[r0:r1, c0:c1], z)
    return grid


def raster_at(grid, res, bbox, e, n):
    """Wert eines Rasters an UTM-Punkten."""
    if np.ndim(e) == 0:  # einzelne Punkte ohne Umweg über Felder, das spart viel Zeit
        col, row = int((e - bbox[0]) * res), int((bbox[3] - n) * res)
        return grid[min(max(row, 0), grid.shape[0] - 1), min(max(col, 0), grid.shape[1] - 1)]
    col = ((e - bbox[0]) * res).astype(int)
    row = ((bbox[3] - n) * res).astype(int)
    return grid[np.minimum(np.maximum(row, 0), grid.shape[0] - 1), np.minimum(np.maximum(col, 0), grid.shape[1] - 1)]


class Site:
    """Fragt Raster an beliebigen UTM-Punkten ab. roofs: aus roof_raster, green: (Raster, Zellen pro Meter)."""

    def __init__(self, bbox, terrain, roofs, green):
        self.bbox, self.layers = bbox, {"terrain": (terrain, 1), "roof": (roofs, ROOF_RES), "green": green}

    def at(self, layer, e, n):
        return raster_at(*self.layers[layer], self.bbox, e, n)


class Facade:
    """Zusammenhängende Wand in einer Ebene. u läuft von außen gesehen nach rechts, in Metern."""

    def __init__(self, normal, offset, polygons, depths):
        self.normal, self.right, self.offset = normal, np.array([-normal[1], normal[0]]), offset
        self.polygons = polygons  # je Polygon eine Liste von Ringen (u, z)
        self.depths = depths  # je Polygon (Steigung, Abstand): so weit steht es an der Stelle u vor der gemeinsamen Ebene
        us = np.concatenate([p[0][:, 0] for p in polygons])
        self.u0, self.u1 = us.min(), us.max()
        self.width = self.u1 - self.u0

    def point(self, u, out=0.0):
        e = self.right[0] * u + self.normal[0] * (self.offset + out)
        return e, self.right[1] * u + self.normal[1] * (self.offset + out)

    def bulge(self, u, w):
        """Wie weit die Wand zwischen u - w/2 und u + w/2 vor der gemeinsamen Ebene steht."""
        out = [k * x + d for p, (k, d) in zip(self.polygons, self.depths) for x in (u - w / 2, u + w / 2)
               if p[0][:, 0].min() <= x <= p[0][:, 0].max()]
        return max(out, default=0.0)

    def contains(self, u, z):
        u, z = np.atleast_1d(u)[:, None], np.atleast_1d(z)[:, None]
        hit = np.zeros(len(u), bool)
        for rings in self.polygons:
            odd = np.zeros(len(u), bool)
            for r in rings:
                a, b = r, np.roll(r, -1, axis=0)
                cross = (a[:, 1] > z) != (b[:, 1] > z)
                dz = np.where(b[:, 1] == a[:, 1], 1, b[:, 1] - a[:, 1])
                odd ^= (cross & (u < a[:, 0] + (z - a[:, 1]) * (b[:, 0] - a[:, 0]) / dz)).sum(axis=1) % 2 == 1
            hit |= odd
        return hit

    def top(self, u):
        """Oberkante der Wand an der Stelle u."""
        best = -np.inf
        for rings in self.polygons:
            a, b = rings[0], np.roll(rings[0], -1, axis=0)
            span = (np.minimum(a[:, 0], b[:, 0]) <= u) & (np.maximum(a[:, 0], b[:, 0]) >= u) & (a[:, 0] != b[:, 0])
            if span.any():
                a, b = a[span], b[span]
                best = max(best, (a[:, 1] + (u - a[:, 0]) * (b[:, 1] - a[:, 1]) / (b[:, 0] - a[:, 0])).max())
        return best

    def fits(self, u, z, w, h, side=0.2, above=0.25):
        """Passt ein Rechteck (Mitte u, Unterkante z) mit etwas Rand vollständig auf die Wand?"""
        us = np.array([u - w / 2 - side, u, u + w / 2 + side] * 2)
        return self.contains(us, np.repeat([z, z + h + above], 3)).all()

    def visible(self, site, u, z, w):
        """Nicht von einem Nachbar- oder Anbaudach verdeckt."""
        for out in (0.4, 0.8, 1.3):
            for du in (-w / 2, 0, w / 2):
                if site.at("roof", *self.point(u + du, out)) > z - 0.2:
                    return False
        return True

    def access(self, site, u):
        """Wie gut taugt die Stelle als Eingang? Freier Platz und Pflaster davor zählen."""
        steps = np.arange(1, 9)
        e, n = self.point(u, steps)
        roof = site.at("roof", e, n)
        free = int(np.argmax(np.isfinite(roof))) if np.isfinite(roof).any() else len(steps)
        green = site.at("green", e[:5], n[:5])
        return free / len(steps) + 1.3 * float((green < 0.05).mean())


def facades_of(walls):
    """Koplanare Wandstücke zusammenfassen (LoD2 teilt Wände an jedem Nachbargebäude)."""
    planes = []
    for rings in walls:
        q = rings[0] - rings[0][0]
        normal = np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)
        length = np.linalg.norm(normal)
        if length < 0.5 or abs(normal[2]) > 0.2 * length:
            continue
        normal = normal[:2] / np.linalg.norm(normal[:2])
        offset = float((rings[0][:, :2] @ normal).mean())
        for plane in planes:
            if plane[0] @ normal > 0.9994 and abs((rings[0][:, :2] @ plane[0]).mean() - plane[1]) < 0.08:
                plane[2].append(rings)
                break
        else:
            planes.append((normal, offset, [rings]))
    for normal, offset, members in planes:
        right = np.array([-normal[1], normal[0]])
        flat = []
        for rings in members:
            poly = [np.column_stack([r[:, :2] @ right, r[:, 2]]) for r in rings]
            flat.append((poly, np.polyfit(poly[0][:, 0], rings[0][:, :2] @ normal - offset, 1) if np.ptp(poly[0][:, 0]) > 0.3 else (0.0, 0.0)))
        flat.sort(key=lambda p: p[0][0][:, 0].min())
        run, end = [], None
        for poly, depth in flat:
            if run and poly[0][:, 0].min() > end + 0.15:
                yield Facade(normal, offset, *zip(*run))
                run, end = [], None
            run.append((poly, depth))
            end = poly[0][:, 0].max() if end is None else max(end, poly[0][:, 0].max())
        yield Facade(normal, offset, *zip(*run))


def eave_of(facades):
    """Traufhöhe als breitengewichteter Median der Wandhöhen an den Ecken."""
    ends = sorted((min(f.top(f.u0 + 0.05), f.top(f.u1 - 0.05)), f.width) for f in facades)
    half = sum(w for _, w in ends) / 2
    for z, w in ends:
        half -= w
        if half <= 0:
            return z


def openings(house, index, site):
    """Alle Öffnungen eines Gebäudes: (Fassade, Art, u, Unterkante, Breite, Höhe, Farbe)."""
    kind, area = house["kind"], house["area"]
    facades = [f for f in facades_of(house["walls"]) if f.width >= 1.2]
    if not facades:
        return []
    rng = random.Random(f"fassade {index}")
    ring = house["ground"]
    base = float(np.median(site.at("terrain", ring[:, 0], ring[:, 1])))
    eave = eave_of(facades)
    out = []

    def soil(f, u):
        return float(site.at("terrain", *f.point(u, 0.6)))

    def columns(f, spacing):
        count = max(1, int(f.width / spacing))
        return [f.u0 + f.width * (i + 0.5) / count for i in range(count)]

    def entrance(w, h, spacing, art, color, count=1, minimum=0.0):
        """Tür oder Tor an die zugänglichste Stelle setzen, Fenster dort entfallen."""
        spots = []
        for f in facades:
            if f.width < max(w + 0.4, minimum):
                continue
            for u in columns(f, max(spacing, w + 0.4)):
                z = soil(f, u)
                if f.fits(u, z + 0.15, w, h - 0.15, side=0.1, above=0.1) and f.visible(site, u, z + 1, w):
                    spots.append((f.access(site, u) + 0.15 * rng.random(), f, u, z))
        spots.sort(key=lambda s: -s[0])
        for _, f, u, z in [s for s in spots if s[1] is spots[0][1]][:count]:
            out.append((f, art, u, z, w, h, color))
        return bool(spots)

    def free(f, u, z, w, h):
        return not any(f is g and abs(u - gu) < (w + gw) / 2 + 0.15 and z < gz + gh + 0.1 and gz < z + h + 0.1
                       for g, _, gu, gz, gw, gh, _ in out)

    if kind == "garage":
        wide = 2.5 if area < 60 else 3.0
        color = rng.choice(GARAGES)
        count = 1 if area < 30 else 2
        for w, h in ((wide, 2.15), (2.3, 2.0), (2.0, 1.8)):
            if entrance(w, h, w + 0.5, GARAGE, color, count):
                break
        return out

    if kind == "church":
        entrance(1.7, 2.8, 3.0, DOOR, DOORS[1], minimum=3)
        for f in facades:
            top = min(f.top(f.u0 + 0.3), f.top(f.u1 - 0.3))
            tall = top - base
            if tall > 14 and f.width < 10:  # Turm: Schallöffnung oben, Schlitze darunter
                spots = [(LOUVER, top - 3.6, 1.5, 2.6)] + [(SMALL, z, 0.5, 1.0) for z in np.arange(base + 6, top - 6, 5)]
                spots = [(art, (f.u0 + f.u1) / 2, z, w, h) for art, z, w, h in spots]
            else:
                h = min(0.5 * tall, 4.2)
                spots = [(ARCHED, u, base + 0.32 * tall, min(1.3, h / 2.2), h) for u in columns(f, 4.2)] if tall > 3 else []
            for art, u, z, w, h in spots:
                if f.fits(u, z, w, h) and f.visible(site, u, z, w) and free(f, u, z, w, h):
                    out.append((f, art, u, z, w, h, WHITE))
        return out

    if kind == "barn":
        wall = eave - base
        color = rng.choice(GATES)
        if area < 16:
            entrance(0.9, min(1.9, wall - 0.2), 2.0, DOOR, color)
            return out
        for w, h in ((3.4, 3.4), (2.8, 2.8), (2.3, 2.2), (1.1, 2.0)):
            if h < wall - 0.15 and (w < 3 or area > 90):
                if entrance(w, h, w + 1.0, GATE if w > 2 else DOOR, color, 1 + int(area > 400) + int(area > 900)):
                    break
        w, h = (1.8, 0.8) if area > 500 else (0.8, 0.65)
        spacing = rng.uniform(4.0, 5.5)
        for f in facades:
            for u in columns(f, spacing):
                for z in (eave - 1.35, eave + 1.1):  # unter der Traufe, dazu im Giebel
                    if z > soil(f, u) + 0.9 and f.fits(u, z, w, h) and f.visible(site, u, z, w) and free(f, u, z, w, h):
                        out.append((f, SMALL, u, z, w, h, WHITE))
        return out

    # Wohnhaus und alles mit Adresse
    storeys = max(1, round((eave - base) / 2.9))
    storey = min(3.6, max(2.55, (eave - base) / storeys))
    w, h, spacing = rng.uniform(0.95, 1.2), rng.uniform(1.2, 1.4), rng.uniform(2.3, 2.9)
    shutters = rng.choice(SHUTTERS) if rng.random() < 0.35 else None
    if area > 30:
        entrance(1.1, 2.15, spacing, DOOR, rng.choice(DOORS), minimum=2)
    for f in facades:
        if f.width < 1.9:
            continue
        for u in columns(f, spacing):
            ground, top = soil(f, u), f.top(u)
            for level in range(-1, 9):
                z = base + 0.2 + level * storey + 0.85
                if z + h > top:
                    break
                if z < ground + 0.5 or not f.fits(u, z, w, h) or not f.visible(site, u, z, w) or not free(f, u, z, w, h):
                    continue
                out.append((f, WINDOW, u, z, w, h, WHITE))
                leaf = w * 0.5
                if shutters and f.fits(u, z, w + 2 * leaf, h, side=0.05) and spacing > w + 2 * leaf + 0.15:
                    out += [(f, SHUTTER, u + side * (w + leaf) / 2, z, leaf, h, shutters) for side in (-1, 1)]
    return out


def build_facades(houses, site):
    """Je Öffnung: Ost, Nord, Höhe der Mitte, Drehung um die Hochachse, Breite, Höhe, Art, Rot, Grün, Blau. Dazu die Nummer ihres Hauses.

    houses: dicts mit kind, area, walls (Ringe je Wand), ground (Ring).
    """
    rows, owner = [], []
    for index, house in enumerate(houses):
        for f, art, u, z, w, h, color in openings(house, index, site):
            e, n = f.point(u, f.bulge(u, w))
            rows.append([e, n, z + h / 2, np.arctan2(f.normal[0], -f.normal[1]), w, h, art, *color])
            owner.append(index)
    return np.array(rows, float).reshape(-1, 10), np.array(owner, int)
