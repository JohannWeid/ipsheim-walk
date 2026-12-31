"""Bäume aus Oberflächenmodell (DOM20) minus Gelände (DGM1), geprüft am Grün des Luftbilds (DOP20)."""
import numpy as np
import tifffile
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

RES = 2  # Rasterzellen pro Meter
MIN_HEIGHT, MAX_HEIGHT = 2.5, 45.0
MIN_RADIUS, MAX_RADIUS = 0.8, 7.0
MAX_SHIFT = 5.0  # so weit darf ein Stamm rücken


def mosaic(bbox, tiles):
    """Kacheln (e, n, Pfad) zu einem Raster mit RES Zellen pro Meter zusammensetzen, Zeile 0 = Norden."""
    e0, n0, e1, n1 = bbox
    out = None
    for e, n, path in tiles:
        tile = tifffile.imread(path)
        bands = tile[..., None] if tile.ndim == 2 else tile[..., :3]
        small = np.stack([np.asarray(Image.fromarray(bands[..., i].astype(np.float32)).resize((1000 * RES, 1000 * RES), Image.BOX))
                          for i in range(bands.shape[2])], axis=-1)
        if out is None:
            out = np.full(((n1 - n0) * RES, (e1 - e0) * RES, small.shape[2]), np.nan, np.float32)
        x0, x1 = max(e0, e), min(e1, e + 1000)
        y0, y1 = max(n0, n), min(n1, n + 1000)
        out[(n1 - y1) * RES:(n1 - y0) * RES, (x0 - e0) * RES:(x1 - e0) * RES] = \
            small[(n + 1000 - y1) * RES:(n + 1000 - y0) * RES, (x0 - e) * RES:(x1 - e) * RES]
    return out


def crowns(rows, cols, cr, cc):
    """Ordnet jede Kronenzelle dem nächsten Gipfel zu: (nah genug, Gipfel, Abstand, Radius je Gipfel in m)."""
    dist, owner = cKDTree(np.column_stack([rows, cols])).query(np.column_stack([cr, cc]), distance_upper_bound=MAX_RADIUS * RES)
    near = np.isfinite(dist)
    radius = np.sqrt(np.bincount(owner[near], minlength=len(rows)) / np.pi) / RES
    return near, owner, dist, radius


def greenness(rgb):
    """Grünanteil je Zelle: über 0 grün, um 0 grau, darunter rötlich."""
    smooth = np.stack([ndimage.gaussian_filter(rgb[..., i], 1.0) for i in range(3)], axis=-1)
    return (2 * smooth[..., 1] - smooth[..., 0] - smooth[..., 2]) / (smooth.sum(axis=-1) + 1)


def growth(bbox, terrain, dom_tiles):
    """(Höhe über dem Gelände, Geländehöhe) mit RES Zellen pro Meter."""
    size = ((bbox[2] - bbox[0]) * RES, (bbox[3] - bbox[1]) * RES)
    surface = mosaic(bbox, dom_tiles)[..., 0]
    ground = np.asarray(Image.fromarray(terrain).resize(size, Image.BILINEAR))
    return np.where((surface > -100) & (surface < 4000), surface - ground, 0), ground


def find_trees(bbox, height, ground, polygons, rgb, green):
    """Liefert je Baum: Ost, Nord, Höhe des Stammfußes, Baumhöhe, Kronenradius, Rot, Grün, Blau (0-255).

    height, ground: aus growth. polygons: Grundrisse von Gebäuden und Brücken als Listen von (Ost, Nord), dort gibt es keine Bäume.
    rgb, green: Luftbild und Grünanteil mit RES Zellen pro Meter.
    """
    e0, n0, e1, n1 = bbox
    size = ((e1 - e0) * RES, (n1 - n0) * RES)

    # Gebäude samt Dachüberstand ausblenden
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    for poly in polygons:
        draw.polygon([((e - e0) * RES, (n1 - n) * RES) for e, n in poly], fill=1)
    to_house = ndimage.distance_transform_edt(np.asarray(mask) == 0) / RES
    built = to_house <= 1

    canopy = (height > MIN_HEIGHT) & (height < MAX_HEIGHT) & ~built
    canopy = ndimage.binary_opening(canopy, iterations=1)
    smooth = ndimage.gaussian_filter(np.where(canopy, height, 0), 1.2)

    # Kronengipfel: höchster Punkt im Umkreis, der mit der Baumhöhe wächst
    peaks = np.zeros(canopy.shape, bool)
    for low, high, radius in ((0, 6, 1.5), (6, 12, 2.25), (12, 20, 3.0), (20, 99, 3.75)):
        r = round(radius * RES)
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
        top = smooth == ndimage.maximum_filter(smooth, footprint=xx ** 2 + yy ** 2 <= r * r)
        peaks |= top & (smooth >= low) & (smooth < high)
    rows, cols = np.nonzero(peaks & canopy)

    if not len(rows):
        return np.zeros((0, 8))

    # Lücken in dichten Gehölzen: wo keine Krone hinreicht, kommt mitten in die Lücke ein weiterer Baum
    cr, cc = np.nonzero(canopy)
    near, owner, dist, radius = crowns(rows, cols, cr, cc)
    covered = np.zeros(len(cr), bool)
    covered[near] = dist[near] <= radius[owner[near]] * RES
    gaps = np.zeros(canopy.shape, bool)
    gaps[cr[~covered], cc[~covered]] = True
    depth = ndimage.distance_transform_edt(gaps)
    depth += np.random.default_rng(0).random(depth.shape) * 1e-3  # Gleichstände auflösen
    extra = (depth == ndimage.maximum_filter(depth, size=4 * RES + 1)) & (depth >= 1.25 * RES)
    more_rows, more_cols = np.nonzero(extra)
    rows, cols = np.append(rows, more_rows), np.append(cols, more_cols)

    near, owner, dist, radius = crowns(rows, cols, cr, cc)
    cr, cc, owner, dist = cr[near], cc[near], owner[near], dist[near]
    # Farbe nur aus dem Kronenkern, am Rand mischen sich Schatten und Nachbarn hinein
    core = dist <= np.maximum(0.6 * radius[owner] * RES, 1)
    cr, cc, owner = cr[core], cc[core], owner[core]
    cells = np.bincount(owner, minlength=len(rows))
    mean = lambda values: np.bincount(owner, values, minlength=len(rows)) / np.maximum(cells, 1)
    leaf = mean(green[cr, cc])
    color = np.column_stack([mean(rgb[cr, cc, i]) for i in range(3)])
    tall = ndimage.maximum_filter(height * canopy, size=3)[rows, cols]

    # Schwellen an bekannten Stellen im Luftbild gemessen: Hausschatten wirken leicht grünlich,
    # Blutbuchen und Blutpflaumen sind dunkel mit violettem Stich
    house = to_house[rows, cols]
    red, blue, bright = color[:, 0], color[:, 2], color.mean(axis=1)
    leafy = leaf > np.where((house < 3) & (radius < 2.2), 0.058, 0.02)
    purple = (leaf < -0.025) & (bright > 55) & (bright < 95) & (np.abs(red - blue) < 10) & (house > 3) & (radius > 1.2)
    keep = (radius >= MIN_RADIUS) & (leafy | purple) & (tall < MAX_HEIGHT)
    trees = np.column_stack([e0 + (cols + 0.5) / RES, n1 - (rows + 0.5) / RES, ground[rows, cols], tall,
                             np.minimum(radius, MAX_RADIUS), color])
    return trees[keep]


def clear_ways(trees, ways, water, blocked, bbox, ground):
    """Rückt Stämme von Wegen und aus dem Wasser an den Rand.

    Ein Baum steht zunächst unter seinem Kronengipfel. Hängt die Krone über einen Weg, stünde er mitten darauf.
    ways: Abstand zum nächsten Weg in m (innen negativ). water: ebenso zum Wasser, am Ufer darf ein Stamm stehen.
    blocked: Zellen, in die kein Stamm rücken soll (Häuser, Höfe). ground: Geländehöhe. Alle mit RES Zellen pro Meter.
    Wer in der Nähe keinen Platz findet oder dort auf einen anderen Stamm träfe, fällt weg.
    """
    if not len(trees):
        return trees
    e0, n1 = bbox[0], bbox[3]
    row, col = ((n1 - trees[:, 1]) * RES).astype(int), ((trees[:, 0] - e0) * RES).astype(int)
    stuck = (ways[row, col] < 0.45) | (water[row, col] < -0.5)
    spots = np.argwhere(~blocked & (ways >= 0.7) & (water >= -0.3))
    away, spot = cKDTree(spots).query(np.column_stack([row, col])[stuck], distance_upper_bound=MAX_SHIFT * RES)
    out, index = trees.copy(), np.flatnonzero(stuck)
    free = ~stuck
    for k in np.argsort(away, kind="stable"):
        if not np.isfinite(away[k]):
            continue
        i, (r, c) = index[k], spots[spot[k]]
        e, n = e0 + (c + 0.5) / RES, n1 - (r + 0.5) / RES
        room = np.hypot(*(out[free, :2] - (e, n)).T).min(initial=99)
        if room > min(1.6, 0.6 * trees[i, 4] + 0.4):
            out[i, :3], free[i] = (e, n, ground[r, c]), True
    return out[free]
