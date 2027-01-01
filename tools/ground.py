"""Gemalter Boden: Fahrbahnen, Gehsteige, Höfe, Wege, Wasser und Bahn als Abstandsfelder, dazu die Grundfarbe.

Lage der Straßen, Fahrbahnbreiten, Gewässer und Nutzung sind echt. Gehsteige liegen dort, wo die Straßenfläche
breiter ist als die Fahrbahn. Farben und Muster sind frei gestaltet.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

from landuse import BUILT, CODE

RES = 2  # Rasterzellen pro Meter
REACH = 4.0  # Abstandsfelder reichen so viele Meter über die Kante hinaus
CURB = 0.11  # Höhe der Gehsteige

PALETTE = {
    "lawn": (142, 184, 92), "lawn2": (124, 170, 84), "meadow": (160, 192, 98), "meadow2": (142, 178, 88), "meadow3": (184, 200, 116),
    "wild": (170, 184, 110), "wood": (108, 144, 76), "wheat": (228, 200, 116), "crop": (140, 178, 86), "young": (166, 196, 98), "soil": (186, 148, 104),
    "rape": (238, 214, 84), "stubble": (212, 192, 132), "vineyard": (176, 170, 104), "sport": (118, 178, 88), "sand": (236, 214, 164),
    "gravel": (208, 192, 160), "cemetery": (134, 176, 100),
}


class Grid:
    """Raster über dem Gebiet, Zeile 0 = Norden."""

    def __init__(self, bbox, res=RES):
        self.bbox, self.res = bbox, res
        self.shape = ((bbox[3] - bbox[1]) * res, (bbox[2] - bbox[0]) * res)

    def cell(self, e, n):
        col = np.clip(((np.asarray(e) - self.bbox[0]) * self.res).astype(int), 0, self.shape[1] - 1)
        row = np.clip(((self.bbox[3] - np.asarray(n)) * self.res).astype(int), 0, self.shape[0] - 1)
        return row, col

    def centers(self, row, col):
        return self.bbox[0] + (col + 0.5) / self.res, self.bbox[3] - (row + 0.5) / self.res

    def pixels(self, ring):
        return [((e - self.bbox[0]) * self.res - 0.5, (self.bbox[3] - n) * self.res - 0.5) for e, n in ring]

    def classes(self, areas):
        out = np.zeros(self.shape, np.uint8)
        for name, rings in areas:
            pts = np.concatenate([self.pixels(r) for r in rings])
            c0, r0 = np.maximum(np.floor(pts.min(axis=0)).astype(int) - 1, 0)
            c1, r1 = np.minimum(np.ceil(pts.max(axis=0)).astype(int) + 2, self.shape[::-1])
            if c0 >= c1 or r0 >= r1:
                continue
            mask = Image.new("L", (int(c1 - c0), int(r1 - r0)))
            draw = ImageDraw.Draw(mask)
            for i, r in enumerate(rings):
                draw.polygon([(x - c0, y - r0) for x, y in self.pixels(r)], fill=int(i == 0))
            out[r0:r1, c0:c1][np.asarray(mask) > 0] = CODE[name]
        return out

    def fill(self, polygons):
        mask = Image.new("L", self.shape[::-1])
        draw = ImageDraw.Draw(mask)
        for poly in polygons:
            draw.polygon(self.pixels(poly), fill=1)
        return np.asarray(mask) > 0


def resample(points, step=0.5):
    """Linie in gleichmäßige Punkte zerlegen: (Punkte, Richtungen)."""
    legs = np.linalg.norm(np.diff(points, axis=0), axis=1)
    keep = np.append(True, legs > 1e-6)
    points = points[keep]
    along = np.append(0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1)))
    count = max(2, int(along[-1] / step) + 1)
    s = np.linspace(0, along[-1], count)
    line = np.column_stack([np.interp(s, along, points[:, i]) for i in range(2)])
    # Knicke der amtlichen Linien etwas ausrunden, Enden bleiben fest
    if count > 12:
        soft = ndimage.gaussian_filter1d(line, 5, axis=0, mode="nearest")
        fade = np.clip(np.minimum(np.arange(count), np.arange(count)[::-1]) / 10, 0, 1)[:, None]
        line = line * (1 - fade) + soft * fade
    way = np.gradient(line, axis=0)
    return line, way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)


def smooth_known(values, known, sigma):
    """Gleitender Mittelwert nur über bekannte Werte, sonst 0."""
    weight = ndimage.gaussian_filter1d(known.astype(float), sigma, mode="nearest")
    total = ndimage.gaussian_filter1d(np.where(known, values, 0.0), sigma, mode="nearest")
    return np.where(weight > 1e-3, total / np.maximum(weight, 1e-3), 0.0)


def field_of(points, half, grid, reach=REACH + 1):
    """Abstand zur Kante eines Bandes um points (innen negativ). half: halbe Breite je Punkt."""
    out = np.full(grid.shape, reach, np.float32)
    if not len(points):
        return out
    seen = np.zeros(grid.shape, bool)
    seen[grid.cell(points[:, 0], points[:, 1])] = True
    limit = float(np.max(half)) + reach
    near = ndimage.distance_transform_edt(~seen) < (limit + 1) * grid.res
    row, col = np.nonzero(near)
    e, n = grid.centers(row, col)
    for width in np.unique(np.round(half, 1)):  # je Breite einzeln, damit schmale Bänder breite nicht verdrängen
        chosen = np.round(half, 1) == width
        dist, _ = cKDTree(points[chosen]).query(np.column_stack([e, n]), distance_upper_bound=width + reach, workers=-1)
        dist = np.where(np.isfinite(dist), dist - width, reach)
        out[row, col] = np.minimum(out[row, col], dist)
    return out


def field_from_mask(mask, soft=1.5):
    """Abstandsfeld einer Rasterfläche mit geglätteter Kante."""
    if not mask.any():
        return np.full(mask.shape, REACH + 1, np.float32)
    d = ndimage.distance_transform_edt(~mask) - ndimage.distance_transform_edt(mask)
    return ndimage.gaussian_filter((d / RES).astype(np.float32), soft)


def align(line, side, corridor, grid, reach):
    """Seitlicher Versatz je Punkt, der die Achse in die Mitte der amtlichen Straßenfläche legt.

    Die Achsen sind grob gezeichnet und liegen manchmal 20 m daneben im Garten. Gesucht ist der günstigste Weg, der
    möglichst in der Fläche bleibt, wenig abweicht und keine Sprünge macht (dynamische Programmierung).
    reach: größter Versatz in Metern.
    """
    step = 0.5
    offsets = np.arange(-reach, reach + step, step)
    e = line[:, 0, None] + side[:, 0, None] * offsets
    n = line[:, 1, None] + side[:, 1, None] * offsets
    inside = corridor[grid.cell(e, n)]
    before, after = np.zeros(inside.shape), np.zeros(inside.shape)  # Schritte bis zum Rand der Fläche
    for k in range(len(offsets)):
        before[:, k] = np.where(inside[:, k], (before[:, k - 1] if k else 0) + 1, 0)
        after[:, -1 - k] = np.where(inside[:, -1 - k], (after[:, -k] if k else 0) + 1, 0)
    width, middle = (before + after - 1) * step, (after - before) / 2 * step
    cost = np.where(inside, np.where(width > 16, 0.6, np.where(width < 2, 1.2, np.minimum(0.4 * middle ** 2, 1.2))), 1.8)
    cost += 0.02 * np.abs(offsets)
    total, back = cost[0].copy(), np.zeros(cost.shape, np.int8)
    for i in range(1, len(cost)):
        ways = np.stack([np.append(np.inf, total[:-1]) + 0.9, total, np.append(total[1:], np.inf) + 0.9])
        back[i] = ways.argmin(axis=0) - 1
        total = ways.min(axis=0) + cost[i]
    k = int(total.argmin())
    path = np.empty(len(cost), int)
    for i in range(len(cost) - 1, -1, -1):
        path[i] = k
        k += back[i, k]
    return ndimage.gaussian_filter1d(offsets[path], 6, mode="nearest")


def pieces(keep, shortest):
    """Zusammenhängende Stücke True als Ausschnitte, kurze fallen weg."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], keep.astype(int), [0]])))
    return [slice(a, b) for a, b in zip(edges[::2], edges[1::2]) if b - a >= shortest or b - a == len(keep)]


def lay_roads(axes, corridor, yards, grown, near_house, grid):
    """Richtet Achsen in der Straßenfläche aus und legt Fahrbahnbreite und Gehsteige fest.

    corridor: Straßen, Wege und Plätze ohne Gebäude. yards: private Grundstücke, dort gibt es keine Straßen.
    grown: bewachsene Flächen, dort gibt es keine Gehsteige. Liefert dicts mit points, way, half (Fahrbahn),
    halves (halbe Breite je Punkt), walks (Punkte und halbe Breite je Seite), kind, paved, main.
    """
    steps = np.arange(0, 11, 0.25)
    result = []
    left_of = lambda way: np.column_stack([-way[:, 1], way[:, 0]])
    for axis in axes:
        if axis["kind"] not in ("road", "track", "path"):
            continue
        line, way = resample(axis["points"])
        side = left_of(way)
        reach = 12 if axis["kind"] == "path" else 32  # Fußwege haben oft keine eigene Fläche und bleiben, wo sie sind
        line, way = resample(line + side * align(line, side, corridor, grid, reach)[:, None])
        cell = grid.cell(line[:, 0], line[:, 1])
        for part in pieces(~ndimage.binary_opening(yards[cell], iterations=8), 24):
            piece = lay_road(axis, line[part], way[part], left_of(way[part]), corridor, grown, near_house, grid, steps)
            result.append(piece)
    # Kurze Stücke ohne Anschluss sind Reste auf Parkplätzen und in Höfen
    trees = [cKDTree(r["points"]) for r in result]
    joined = lambda i: any(j != i and trees[j].count_neighbors(trees[i], 1.0 + r["half"] + result[i]["half"]) for j, r in enumerate(result))
    return [r for i, r in enumerate(result) if len(r["points"]) >= 80 or joined(i)]


def lay_road(axis, line, way, side, corridor, grown, near_house, grid, steps):
    """Breite und Gehsteige für ein Straßenstück."""
    def room(sign):
        e = line[:, 0, None] + sign * side[:, 0, None] * steps
        n = line[:, 1, None] + sign * side[:, 1, None] * steps
        inside = np.logical_and.accumulate(corridor[grid.cell(e, n)], axis=1)
        return inside.sum(axis=1) * 0.25

    left, right = room(1), room(-1)
    total = left + right
    known = (total > 2.5) & (total < 14) & (left > 0.3) & (right > 0.3)
    space = float(np.median(total[known])) if known.any() else 0.0
    kind, width = axis["kind"], axis["width"]
    if kind == "road":
        if not width:
            width = min(space - 3, 6.0) if space >= 7.6 else space - 1.6 if space >= 5.6 else max(3.0, min(space - 0.3, 5.0))
    else:
        width = 3.0 if kind == "track" else 1.9
    spare = space - width
    shift = np.zeros(len(line))
    if kind == "road" and 1.2 <= spare < 2.6:  # Platz für nur einen Gehsteig, immer auf derselben Himmelsseite
        shift = shift - np.sign(side @ np.array([0.6, 0.8])) * spare / 2
        shift = ndimage.gaussian_filter1d(shift, 12, mode="nearest")
    line = line + side * shift[:, None]
    walks = []
    if kind == "road":
        for sign, free in ((1, left - shift), (-1, right + shift)):
            gap = np.clip(ndimage.median_filter(free, 31, mode="nearest") - width / 2, 0, 2.0)
            lane = [grown[grid.cell(*(line + sign * side * (width / 2 + d)).T)] for d in (0.6, 1.0, 1.4)]
            verge = ndimage.uniform_filter1d(np.mean(lane, axis=0), 25, mode="nearest") > 0.5  # Grünstreifen statt Gehsteig
            here = (gap >= 0.9) & near_house[grid.cell(line[:, 0], line[:, 1])] & ~verge
            here = ndimage.binary_opening(ndimage.binary_closing(np.pad(here, 12, mode="edge"), iterations=10), iterations=10)[12:-12]
            if here.any():
                breadth = np.clip(smooth_known(gap, gap >= 0.9, 10), 1.2, 2.0)
                walks.append((line[here] + sign * side[here] * (width / 2 + breadth[here] / 2)[:, None], breadth[here] / 2))
    halves = np.full(len(line), width / 2)
    if kind != "road" and axis["paved"]:  # Gassen, die amtlich als Weg geführt werden, sind so breit wie ihre Fläche
        halves = np.maximum(halves, np.clip(smooth_known(total, (total > 2.5) & (total < 6.5), 8) / 2 - 0.2, 0, 2.2))
    return {"points": line, "way": way, "half": width / 2, "halves": halves, "walks": walks, "kind": kind, "paved": axis["paved"], "main": axis["main"]}


def build_fields(grid, classes, built, bridges, grown, bed, axes):
    """Abstandsfelder road, walk, paved, private, bed, water, path, rail (Meter, innen negativ) und die ausgerichteten Straßen.

    built, bridges: Raster der Gebäude und der Brücken samt Umgebung. grown, bed: bewachsene Flächen und Beete aus surface.py.
    """
    is_class = lambda *names: np.isin(classes, [CODE[n] for n in names])
    corridor = is_class("street", "lane", "square") & ~built
    near_house = ndimage.distance_transform_edt(~built) < 16 * grid.res
    near_house &= ndimage.distance_transform_edt(~np.isin(classes, BUILT)) < 6 * grid.res
    yards = is_class("home", "farmyard", "industry", "public") & (ndimage.distance_transform_edt(~corridor) > 1.5 * grid.res)
    roads = lay_roads(axes, corridor, yards, grown, near_house, grid)

    def band(chosen):
        points = [r["points"] for r in chosen]
        half = [r["halves"] for r in chosen]
        return field_of(np.concatenate(points), np.concatenate(half), grid) if points else field_of(np.zeros((0, 2)), np.zeros(0), grid)

    fields = {}
    fields["road"] = ndimage.gaussian_filter(band([r for r in roads if r["paved"]]), 2.0)  # rundet Einmündungen aus
    walks = [w for r in roads for w in r["walks"]]
    walk = field_of(np.concatenate([w[0] for w in walks]), np.concatenate([w[1] for w in walks]), grid) if walks else field_of(np.zeros((0, 2)), np.zeros(0), grid)
    walk = ndimage.gaussian_filter(walk, 1.0)

    lines = [resample(a["points"])[0] for a in axes if a["kind"] == "rail"]
    fields["rail"] = field_of(np.concatenate(lines), np.full(sum(map(len, lines)), 1.9), grid) if lines else np.full(grid.shape, REACH + 1, np.float32)
    water = is_class("stream", "pond")
    wet = field_from_mask(water)
    fields["water"] = np.where(bridges, wet, np.maximum(wet, -fields["road"] - 0.5))  # ohne Brücke ist es ein Durchlass
    walk = np.maximum(np.maximum(walk, -fields["road"]), -fields["rail"] + 0.6)
    fields["walk"] = np.maximum(walk, -fields["water"])

    unpaved = band([r for r in roads if not r["paved"]])
    done = np.minimum(unpaved, fields["road"]) < 2.5
    rest = ndimage.binary_opening(is_class("lane") & ~built & ~done & ~near_house, iterations=2)  # im Ort zählt der Belag
    fields["path"] = np.minimum(ndimage.gaussian_filter(unpaved, 1.0), field_from_mask(rest) + 0.3)

    # Belag überall, wo im Ort nichts wächst. Unter Häusern gilt er als fortgesetzt, damit an der Wand keine Lücke bleibt
    hard = np.isin(classes, BUILT) & ~is_class("garden", "park", "cemetery", "playground") & ~water & ~grown
    fields["paved"] = field_from_mask(hard, 1.0)
    private = is_class("home", "farmyard", "industry")
    fields["private"] = field_from_mask(private, 0.7)
    fields["bed"] = field_from_mask(bed & (np.minimum(fields["road"], fields["walk"]) > 0.2), 1.0)
    return fields, roads


def base_color(classes, rgb, green, res, parcels=None):
    """Grundfarbe des Bodens je Zelle: Nutzung bestimmt die Farbfamilie, das Luftbild den Ton.

    parcels: Nummer der Ackerfläche je Zelle, damit grüne Äcker sich voneinander unterscheiden.
    """
    soft = np.stack([ndimage.gaussian_filter(rgb[..., i], 1.5 * res) for i in range(3)], axis=-1)
    bright = soft.mean(axis=-1)
    tone = soft / np.maximum(bright[..., None], 1)
    out = np.empty(rgb.shape, np.float32)
    out[:] = PALETTE["meadow"]
    pick = lambda *names: np.isin(classes, [CODE[n] for n in names])

    local = ndimage.gaussian_filter(bright, 12 * res)
    lighter = bright > local + 2
    lawn = np.where(lighter[..., None], PALETTE["lawn"], PALETTE["lawn2"])
    towns = np.isin(classes, BUILT)
    out[towns] = lawn[towns]
    meadow = pick("meadow", "none")
    out[meadow] = np.where(lighter[..., None], PALETTE["meadow"], PALETTE["meadow2"])[meadow]
    dry = meadow & (tone[..., 0] > 1.0) & (bright > 120)
    out[dry] = PALETTE["meadow3"]
    out[pick("wild", "rail")] = PALETTE["wild"]
    out[pick("wood")] = PALETTE["wood"]
    for name in ("vineyard", "sport", "cemetery"):
        out[pick(name)] = PALETTE[name]
    out[pick("playground")] = PALETTE["lawn"]

    # Äcker: Reife und Kultur am Luftbild ablesen
    field = pick("field")
    leaf = ndimage.gaussian_filter(green, 1.5 * res)
    yellow = (tone[..., 0] - tone[..., 2] > 0.55) & (bright > 120)
    kind = np.select([yellow, leaf > 0.07, bright > 150, tone[..., 0] > 1.12], [0, 1, 2, 3], 4)
    votes = np.stack([ndimage.uniform_filter((kind == k).astype(np.float32), 2 * int(4 * res) + 1) for k in range(5)])
    table = np.array([PALETTE[n] for n in ("rape", "crop", "stubble", "soil", "wheat")], float)
    chosen = table[votes.argmax(axis=0)]
    if parcels is not None:
        mix = np.random.default_rng(4).choice(5, size=int(parcels.max()) + 1, p=[0.3, 0.3, 0.2, 0.12, 0.08])
        crops = np.array([PALETTE["crop"], PALETTE["wheat"], PALETTE["young"], PALETTE["stubble"], PALETTE["soil"]], float)
        plain = votes.argmax(axis=0) == 1
        chosen[plain] = crops[mix[parcels[plain]]]
    out[field] = chosen[field]
    return out


def number_fields(areas, grid):
    """Nummeriert Ackerflächen, große werden durch Wege und Gräben ohnehin schon getrennt."""
    out = np.zeros(grid.shape, np.int32)
    for i, (name, rings) in enumerate(areas):
        if name == "field":
            out[grid.fill(rings[:1])] = i + 1
    return out


def encode(field):
    return np.clip(np.round(128 + field * 30), 0, 255).astype(np.uint8)


def surface_heights(terrain):
    """Höhen, wie das Spiel sie zeichnet: jeder zweite Meter, dazwischen zwei Dreiecke je Feld."""
    return terrain[::2, ::2]


def height_on(surface, bbox, e, n):
    """Höhe der gezeichneten Geländefläche an beliebigen Punkten."""
    x = np.clip((np.asarray(e) - bbox[0] - 0.5) / 2, 0, surface.shape[1] - 1.001)
    z = np.clip((bbox[3] - np.asarray(n) - 0.5) / 2, 0, surface.shape[0] - 1.001)
    c, r = x.astype(int), z.astype(int)
    fx, fz = x - c, z - r
    a, b, d, f = surface[r, c], surface[r, c + 1], surface[r + 1, c], surface[r + 1, c + 1]
    return np.where(fx + fz <= 1, a + fx * (b - a) + fz * (d - a), f + (1 - fx) * (d - f) + (1 - fz) * (b - f))


def contour_mesh(field, grid):
    """Zerlegt die Fläche field < 0 in Dreiecke (Ost, Nord) und Randstrecken; Kanten liegen genau auf der Nulllinie."""
    v = np.stack([field[:-1, :-1], field[:-1, 1:], field[1:, 1:], field[1:, :-1]], axis=-1)  # im Uhrzeigersinn ab Nordwest
    inside = v < 0
    code = inside @ np.array([1, 2, 4, 8])
    corner = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
    tris, rims = [], []
    # ganz bedeckte Felder je Zeile zu Stücken bis 2 m Länge zusammenfassen, das halbiert die Dreiecke
    row, col = np.nonzero(code == 15)
    if len(row):
        first = np.append(True, (np.diff(row) != 0) | (np.diff(col) != 1))
        place = np.arange(len(row)) - np.maximum.accumulate(np.where(first, np.arange(len(row)), 0))
        starts = np.nonzero(place % 4 == 0)[0]
        length = np.diff(np.append(starts, len(row)))
        r, c = row[starts], col[starts]
        nw, ne, se, sw = (np.column_stack(grid.centers(r + dr, c + dc)) for dr, dc in ((0, 0), (0, length), (1, length), (1, 0)))
        tris += [np.stack([nw, ne, se], axis=1), np.stack([nw, se, sw], axis=1)]
    for case in range(1, 15):
        row, col = np.nonzero(code == case)
        if not len(row):
            continue
        values, shape, cuts = v[row, col], [], []
        for i in range(4):
            j = (i + 1) % 4
            if case >> i & 1:
                shape.append(np.broadcast_to(corner[i], (len(row), 2)))
            if (case >> i & 1) != (case >> j & 1):
                t = (values[:, i] / (values[:, i] - values[:, j]))[:, None]
                cuts.append((len(shape), case >> i & 1))
                shape.append(corner[i] * (1 - t) + corner[j] * t)
        place = lambda p: np.column_stack(grid.centers(row + p[:, 1], col + p[:, 0]))
        shape = [place(p) for p in shape]
        for k in range(1, len(shape) - 1):
            tris.append(np.stack([shape[0], shape[k], shape[k + 1]], axis=1))
        for at, leaving in cuts:
            if leaving:  # von hier läuft der Rand bis zum nächsten Schnittpunkt
                rims.append(np.stack([shape[at], shape[(at + 1) % len(shape)]], axis=1))
    empty = np.zeros((0, 3, 2)), np.zeros((0, 2, 2))
    return np.concatenate(tris) if tris else empty[0], np.concatenate(rims) if rims else empty[1]


def center_dashes(roads):
    """Mittelstriche der Durchgangsstraßen als Vierecke (n, 4, 2)."""
    quads = []
    for road in roads:
        if not road["main"] or road["half"] < 2.6:
            continue
        line, way = road["points"], road["way"]
        for i in range(8, len(line) - 14, 13):  # alle 6,5 m ein Strich von 3 m
            for k in range(i, i + 6, 2):  # in kurzen Stücken, damit er Kurven folgt
                a, b = line[k], line[k + 2]
                side = np.array([-way[k][1], way[k][0]]) * 0.07
                quads.append([a - side, b - side, b + side, a + side])
    return np.array(quads).reshape(-1, 4, 2)


def find_solar(rgb, built):
    """Solarmodule: dunkle, bläuliche Flächen auf Dächern, zu Rechtecken begradigt."""
    soft = np.stack([ndimage.gaussian_filter(rgb[..., i], 0.7) for i in range(3)], axis=-1)
    dark = (soft.mean(axis=-1) < 128) & (soft[..., 2] - soft[..., 0] > 9)
    mask = ndimage.binary_opening(ndimage.binary_closing(dark & built, iterations=1), iterations=2)
    labels, _ = ndimage.label(mask)
    out = Image.new("L", mask.shape[::-1])
    draw = ImageDraw.Draw(out)
    for i, where in enumerate(ndimage.find_objects(labels)):
        row, col = np.nonzero(labels[where] == i + 1)
        points = np.column_stack([col + where[1].start, row + where[0].start]).astype(float)
        if len(points) < 24:
            continue
        best = None
        for angle in np.arange(0, np.pi / 2, np.pi / 60):  # kleinstes umschließendes Rechteck
            axes = np.array([[np.cos(angle), np.sin(angle)], [-np.sin(angle), np.cos(angle)]])
            uv = points @ axes.T
            lo, hi = np.percentile(uv, 3, axis=0), np.percentile(uv, 97, axis=0)
            area = np.prod(hi - lo + 1)
            if best is None or area < best[0]:
                best = (area, axes, lo - 0.5, hi + 0.5)
        area, axes, lo, hi = best
        if len(points) > 0.62 * area:
            draw.polygon([tuple(np.array(c) @ axes) for c in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))], fill=1)
        else:
            draw.point([tuple(p) for p in points], fill=1)
    return (np.asarray(out) > 0) & built


def map_image(base, fields, built):
    """Karte im selben Stil wie der Boden. Höfe sind dunkler als Straßen und Plätze."""
    out = base.copy()
    out[fields["paved"] < 0] = (236, 228, 212)
    out[(fields["paved"] < 0) & (fields["private"] < 0)] = (212, 196, 170)
    for name, color in (("bed", (168, 132, 98)), ("path", (214, 192, 150)), ("water", (104, 176, 194)), ("rail", (150, 134, 120)),
                        ("walk", (240, 232, 216)), ("road", (255, 252, 244))):
        out[fields[name] < 0] = color
    edge = (np.minimum(fields["road"], fields["walk"]) < 0.4) & (np.minimum(fields["road"], fields["walk"]) >= 0)
    out[edge] = out[edge] * 0.8
    out[built] = (206, 112, 84)
    out[built & ~ndimage.binary_erosion(built)] = (150, 74, 58)
    return Image.fromarray(out.astype(np.uint8))


def write_ground(out, grid, fields, materials, base, built, solar, trees, surface, origin):
    """Schreibt Farb- und Abstandsbilder, Gehsteige und Bordsteine."""
    bbox = grid.bbox
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(out / "ground.jpg", quality=92)
    map_image(base, fields, built).save(out / "map.jpg", quality=90)
    house = np.where(built, -1.0, ndimage.distance_transform_edt(~built) / grid.res)
    disc = Image.new("L", grid.shape[::-1])
    draw = ImageDraw.Draw(disc)
    for e, n, _, _, radius, *_ in trees:
        x, y = (e - bbox[0]) * grid.res, (bbox[3] - n) * grid.res
        draw.ellipse([x - radius * 1.8, y - radius * 1.8, x + radius * 1.8, y + radius * 1.8], fill=255)
    shade = ndimage.gaussian_filter(np.asarray(disc, np.float32), 1.6)
    layers = {"layers_a.png": ("road", "walk", "paved"), "layers_b.png": ("water", "path", "rail")}
    for name, parts in layers.items():
        Image.fromarray(np.stack([encode(fields[p]) for p in parts], axis=-1)).save(out / name)
    Image.fromarray(np.stack([encode(house), shade.astype(np.uint8), encode(field_from_mask(solar, 0.35))], axis=-1)).save(out / "layers_c.png")

    # Grundstücke, Beete und Belag der Höfe in halber Auflösung, das reicht für diese ruhigen Flächen
    coarse = [encode(sum(fields[p][r::2, c::2] for r in (0, 1) for c in (0, 1)) / 4) for p in ("private", "bed")]
    Image.fromarray(np.stack([*coarse, materials[::2, ::2] * 20], axis=-1)).save(out / "layers_d.png")

    def lift(points, by):
        h = height_on(surface, bbox, points[..., 0], points[..., 1]) + by
        return np.stack([points[..., 0] - origin[0], h - origin[2], origin[1] - points[..., 1]], axis=-1)

    tris, rims = contour_mesh(np.where(built, 1.0, fields["walk"]), grid)
    top = lift(tris, CURB)
    flip = np.cross(top[:, 1] - top[:, 0], top[:, 2] - top[:, 0])[:, 1] < 0
    top[flip] = top[flip][:, ::-1]
    top.reshape(-1, 3).astype("<f4").tofile(out / "walks.bin")
    high, low = lift(rims, CURB), lift(rims, -0.12)
    a, b, c, d = high[:, 0], high[:, 1], low[:, 1], low[:, 0]
    np.stack([a, b, c, a, c, d], axis=1).reshape(-1, 3).astype("<f4").tofile(out / "curbs.bin")
