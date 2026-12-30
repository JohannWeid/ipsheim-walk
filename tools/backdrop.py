"""Umgebung außerhalb des begehbaren Gebiets: Gelände und Wald aus denselben Kacheln, nur gröber. Gebäude fehlen dort."""
import numpy as np
import tifffile
from PIL import Image

from common import OUT
from ground import Grid, base_color, number_fields
from landuse import CODE, read_land_use
from trees import greenness

CELL = 10  # Meter je Geländefeld
WOOD = 9  # Meter je Baumgruppe


def blocks(tile, size, how):
    n = tile.shape[0] // size
    cut = tile[:n * size, :n * size].reshape(n, size, n, size, *tile.shape[2:])
    return how(cut, axis=(1, 3))


def write_backdrop(bbox, names, tiles, origin):
    """Schreibt backdrop.bin (Höhen), backdrop.jpg (Farbe) und backdrop_trees.bin."""
    corners = [(e, n) for e, n, _ in tiles("dop20", names["dop20"])]
    e0, n0 = min(c[0] for c in corners), min(c[1] for c in corners)
    e1, n1 = max(c[0] for c in corners) + 1000, max(c[1] for c in corners) + 1000
    grid = Grid((e0, n0, e1, n1), 1)
    ground = np.full(grid.shape, np.nan, np.float32)
    top = np.full(((n1 - n0) // WOOD + 1, (e1 - e0) // WOOD + 1), -np.inf, np.float32)
    small = np.zeros((grid.shape[0] // 2, grid.shape[1] // 2, 3), np.float32)  # 2 m je Bildpunkt
    for e, n, path in tiles("dgm1", names["dgm1"]):
        ground[n1 - n - 1000:n1 - n, e - e0:e - e0 + 1000] = tifffile.imread(path)
    for e, n, path in tiles("dop20", names["dop20"]):
        small[(n1 - n - 1000) // 2:(n1 - n) // 2, (e - e0) // 2:(e - e0) // 2 + 500] = blocks(tifffile.imread(path)[..., :3], 10, np.mean)
    surface = np.zeros(grid.shape, np.float32)
    for e, n, path in tiles("dom20", names["dom20"]):
        surface[n1 - n - 1000:n1 - n, e - e0:e - e0 + 1000] = blocks(tifffile.imread(path), 5, np.max)
    ground = np.where((ground < -100) | (ground > 4000) | np.isnan(ground), np.nanmin(np.where(ground > -100, ground, np.nan)), ground)

    # Farbe
    areas = read_land_use(grid.bbox)
    classes = grid.classes(areas)
    half = classes[::2, ::2]
    color = base_color(half, small, greenness(small), 0.5, number_fields(areas, grid)[::2, ::2])
    for name, tint in (("street", (150, 148, 152)), ("lane", (206, 184, 144)), ("square", (214, 200, 172)), ("stream", (98, 170, 188)),
                       ("pond", (98, 170, 188)), ("rail", (160, 142, 122))):
        color[half == CODE[name]] = tint
    Image.fromarray(color.astype(np.uint8)).save(OUT / "backdrop.jpg", quality=90)

    # Höhen an den Ecken der 10-m-Felder
    r = np.clip(np.arange(0, grid.shape[0] + 1, CELL), 0, grid.shape[0] - 1)
    c = np.clip(np.arange(0, grid.shape[1] + 1, CELL), 0, grid.shape[1] - 1)
    (ground[np.ix_(r, c)] - origin[2]).astype("<f4").tofile(OUT / "backdrop.bin")

    # Baumgruppen aus dem Oberflächenmodell
    rng = np.random.default_rng(1)
    height = surface - ground
    out = []
    leafy = np.repeat(np.repeat(greenness(small) > 0.02, 2, axis=0), 2, axis=1)
    for row in range(0, grid.shape[0] - WOOD, WOOD):
        for col in range(0, grid.shape[1] - WOOD, WOOD):
            e, n = e0 + col + WOOD / 2, n1 - row - WOOD / 2
            if bbox[0] - 4 < e < bbox[2] + 4 and bbox[1] - 4 < n < bbox[3] + 4:
                continue
            part = height[row:row + WOOD, col:col + WOOD]
            tall = (part > 3.5) & (part < 40) & leafy[row:row + WOOD, col:col + WOOD]
            if tall.sum() < 0.3 * WOOD ** 2:
                continue
            dy, dx = np.argwhere(tall)[rng.integers(tall.sum())]
            size = min(1.0, tall.mean() + 0.25)
            out.append([e0 + col + dx + 0.5, n1 - row - dy - 0.5, ground[row + dy, col + dx], np.percentile(part[tall], 80), 3 + 3.2 * size])
    points = np.array(out).reshape(-1, 5)
    np.column_stack([points[:, 0] - origin[0], points[:, 2] - origin[2], origin[1] - points[:, 1], points[:, 3:]]).astype("<f4").tofile(OUT / "backdrop_trees.bin")
    return {"backdrop": {"extent": [e0 - origin[0], origin[1] - n1, e1 - origin[0], origin[1] - n0], "cell": CELL,
                         "columns": len(c), "rows": len(r)}}
