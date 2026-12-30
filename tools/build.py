"""Rohdaten (data/raw) -> Spieldaten (web/data).

Lokale Koordinaten wie in three.js: x = Ost, y = Höhe, z = Süd, Ursprung = Startpunkt.
"""
import argparse
import json
import random
from collections import Counter, defaultdict

import mapbox_earcut
import numpy as np
import tifffile
from lxml import etree
from PIL import Image

from common import OUT, RAW, load_config, products
from facades import Site, build_facades, kind_of
from streets import build_streets, split_address
from trees import RES, find_trees, greenness, mosaic

Image.MAX_IMAGE_PIXELS = None
GML = "{http://www.opengis.net/gml}"
BRIDGE = "53001_1800"  # Gebäudefunktion "Brücke" in den LoD2-Daten
WALL_COLORS = [(232, 224, 204), (220, 205, 175), (238, 236, 228), (205, 170, 140), (214, 196, 150), (190, 186, 176)]
BRIDGE_COLOR = (150, 148, 142)
CANOPY_COLOR = (124, 102, 80)


def require(product, name):
    path = RAW / product / name
    if not path.exists():
        raise SystemExit(f"Fehlt: {path} (zuerst tools/download.py ausführen)")
    return path


def build_terrain(bbox, names):
    """1-m-Höhenraster, Zeile 0 = Norden."""
    e0, n0, e1, n1 = bbox
    grid = np.full((n1 - n0, e1 - e0), np.nan, np.float32)
    for name in names:
        e, n = (int(v) * 1000 for v in name[:-4].split("_"))
        tile = tifffile.imread(require("dgm1", name)).astype(np.float32)
        if tile.shape != (1000, 1000):
            raise SystemExit(f"Unerwartete DGM-Größe {tile.shape} in {name}")
        x0, x1 = max(e0, e), min(e1, e + 1000)
        y0, y1 = max(n0, n), min(n1, n + 1000)
        grid[n1 - y1:n1 - y0, x0 - e0:x1 - e0] = tile[n + 1000 - y1:n + 1000 - y0, x0 - e:x1 - e]
    grid[(grid < -100) | (grid > 4000)] = np.nan
    if np.isnan(grid).all():
        raise SystemExit("Keine gültigen Höhenwerte")
    return np.where(np.isnan(grid), np.nanmin(grid), grid).astype(np.float32)


def build_texture(bbox, names, max_size):
    e0, n0, e1, n1 = bbox
    scale = min(5.0, max_size / max(e1 - e0, n1 - n0))  # Pixel pro Meter, DOP20 = 5
    canvas = Image.new("RGB", (round((e1 - e0) * scale), round((n1 - n0) * scale)))
    for name in names:
        e, n = (int(v) * 1000 for v in name[2:-4].split("_"))
        arr = tifffile.imread(require("dop20", name))
        side = round(1000 * scale)
        img = Image.fromarray(arr[..., :3]).resize((side, side), Image.LANCZOS)
        canvas.paste(img, (round((e - e0) * scale), round((n1 - n - 1000) * scale)))
    canvas.save(OUT / "ground.jpg", quality=88)


def ring(element):
    pos = element.find(f".//{GML}posList")
    if pos is not None:
        values = np.array(pos.text.split(), float)
    else:
        values = np.array(" ".join(p.text for p in element.iter(f"{GML}pos")).split(), float)
    pts = values.reshape(-1, 3)
    return pts[:-1] if len(pts) > 1 and np.allclose(pts[0], pts[-1]) else pts


def ring_area(pts):
    x, y = pts[:, 0] - pts[0, 0], pts[:, 1] - pts[0, 1]
    return abs(x @ np.roll(y, -1) - y @ np.roll(x, -1)) / 2


def slope(rings):
    """z-Anteil der Flächennormale: 1 = waagrecht nach oben, 0 = senkrechte Wand, -1 = nach unten."""
    q = rings[0] - rings[0][0]
    normal = np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)
    return normal[2] / max(np.linalg.norm(normal), 1e-9)


def missing_faces(polygons, floor):
    """Fehlende Flächen eines Gebäudes: geschlossene Züge aus Kanten, an die nur eine Fläche grenzt."""
    edges = Counter()
    for ring in (r for rings in polygons for r in rings):
        pts = [tuple(p) for p in ring.round(2)]
        edges.update((a, b) for a, b in zip(pts, pts[1:] + pts[:1]) if a != b)
    follow = defaultdict(list)
    for (a, b), n in edges.items():
        if edges.get((b, a), 0) < n and max(a[2], b[2]) > floor + 0.05:
            follow[b].append(a)
    faces = []
    while follow:
        start = next(iter(follow))
        path, here = [], start
        while here in follow:
            path.append(here)
            step = follow[here].pop()
            if not follow[here]:
                del follow[here]
            here = step
        face = np.array(path)
        if here == start and len(face) >= 3:
            q = face - face[0]
            normal = np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)
            size = np.linalg.norm(normal)
            if size > 1 and np.abs(q @ normal / size).max() < 0.3:
                faces.append([face])
    return faces


def triangulate(rings):
    """Planares 3D-Polygon (außen + Löcher) in Dreiecke zerlegen."""
    pts = np.concatenate(rings)
    outer = rings[0] - rings[0][0]
    normal = np.cross(outer, np.roll(outer, -1, axis=0)).sum(axis=0)
    keep = [i for i in range(3) if i != int(np.argmax(np.abs(normal)))]
    ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    idx = mapbox_earcut.triangulate_float64(np.ascontiguousarray(pts[:, keep] - pts[0, keep]), ends)
    tris = pts[idx].reshape(-1, 3, 3)
    flip = np.einsum("ij,j->i", np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), normal) < 0
    tris[flip] = tris[flip][:, ::-1]
    return tris


def local(points, origin):
    e, n, h = origin
    return np.stack([points[..., 0] - e, points[..., 2] - h, n - points[..., 1]], axis=-1)


def deck_cells(tris, bbox, decks):
    """Fahrbahnhöhe einer Brücke für alle Rasterzellen, deren Mitte unter ihren Deckflächen liegt."""
    e0, n0, e1, n1 = bbox
    for tri in tris:
        base = np.column_stack([tri[1, :2] - tri[0, :2], tri[2, :2] - tri[0, :2]])
        if abs(np.linalg.det(base)) < 1e-6:
            continue
        lo, hi = np.floor(tri[:, :2].min(axis=0)).astype(int), np.ceil(tri[:, :2].max(axis=0)).astype(int)
        for e in range(max(lo[0], e0), min(hi[0], e1)):
            for n in range(max(lo[1], n0), min(hi[1], n1)):
                u, v = np.linalg.solve(base, np.array([e + 0.5, n + 0.5]) - tri[0, :2])
                if u >= 0 and v >= 0 and u + v <= 1:
                    cell = (n1 - 1 - n) * (e1 - e0) + e - e0
                    height = tri[0, 2] + u * (tri[1, 2] - tri[0, 2]) + v * (tri[2, 2] - tri[0, 2])
                    decks[cell] = max(decks.get(cell, -np.inf), float(height))


def ground_at(p, terrain, bbox):
    row, col = int(bbox[3] - p[1]), int(p[0] - bbox[0])
    return terrain[min(max(row, 0), terrain.shape[0] - 1), min(max(col, 0), terrain.shape[1] - 1)]


def canopy_frame(walls, terrain, bbox):
    """Überdachung: LoD2 liefert geschlossene Kästen, gezeichnet werden nur Dachkante und Pfosten."""
    quads, posts = [], []
    for rings in walls:
        r = rings[0]
        q = r - r[0]
        normal = np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)
        for a, b in zip(r, np.roll(r, -1, axis=0)):
            if (b[0] - a[0]) * -normal[1] + (b[1] - a[1]) * normal[0] >= -0.05 * np.linalg.norm(normal):
                continue  # nur Oberkanten, sie laufen von außen gesehen nach links
            drop = np.array([0, 0, 0.3])
            quads += [a, b, b - drop, a, b - drop, a - drop]
            posts += [p for p in (a, b) if all(np.hypot(*(p - o)[:2]) > 1.2 for o in posts)]
    for p in posts:
        low, high = ground_at(p, terrain, bbox) - 0.2, p[2] - 0.05
        corners = [p[:2] + np.array(d) * 0.08 for d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
            a, b, c, d = (ax, ay, low), (bx, by, low), (bx, by, high), (ax, ay, high)
            quads += [a, b, c, a, c, d]
    return np.array(quads).reshape(-1, 3)


def skirt(rings, terrain, bbox):
    """Sockel: Wände vom Gebäudeboden hinab ins Gelände, wo der Boden sonst in der Luft hinge."""
    quads = []
    for r in rings:
        low = np.array([ground_at(p, terrain, bbox) for p in r]) - 0.3
        for i in range(len(r)):
            j = (i + 1) % len(r)
            if r[i, 2] - low[i] > 0.35 or r[j, 2] - low[j] > 0.35:
                a, b = r[i], r[j]
                c, d = np.array([b[0], b[1], min(low[j], b[2])]), np.array([a[0], a[1], min(low[i], a[2])])
                quads += [a, b, c, a, c, d]
    return np.array(quads).reshape(-1, 3)


def build_buildings(bbox, names, origin, terrain):
    e0, n0, e1, n1 = bbox
    walls, colors, roofs, footprints, outlines, decks = [], [], [], [], [], {}
    houses, roof_tris = [], []
    count = 0
    for name in names:
        for _, el in etree.iterparse(str(require("lod2", name)), tag="{*}Building", resolve_entities=False):
            surfaces = {"WallSurface": [], "RoofSurface": [], "GroundSurface": []}
            for surface in el.iter("{*}WallSurface", "{*}RoofSurface", "{*}GroundSurface"):
                kind = etree.QName(surface).localname
                for poly in surface.iter(f"{GML}Polygon"):
                    rings = [ring(poly.find(f"{GML}exterior"))]
                    rings += [ring(i) for i in poly.findall(f"{GML}interior")]
                    if len(rings[0]) >= 3:
                        surfaces[kind].append(rings)
            # Einige Gebäude haben vertauschte Bezeichnungen und Löcher: nach Neigung sortieren und schließen
            shell = [rings for polys in surfaces.values() for rings in polys]
            if shell:
                floor = min(rings[0][:, 2].min() for rings in shell)
                upper = [rings for kind in ("WallSurface", "RoofSurface") for rings in surfaces[kind]
                         if slope(rings) > -0.9 or rings[0][:, 2].max() > floor + 0.05]
                upper += missing_faces(shell, floor)
                surfaces["WallSurface"] = [rings for rings in upper if abs(slope(rings)) < 0.1]
                surfaces["RoofSurface"] = [rings for rings in upper if abs(slope(rings)) >= 0.1]
            every = [r[0] for polys in surfaces.values() for r in polys]
            function = el.findtext("{*}function")
            bridge = function == BRIDGE
            address = el.findtext(".//{*}ThoroughfareName")
            el.clear()
            if not every:
                continue
            e, n = np.concatenate(every)[:, :2].mean(axis=0)
            if not (e0 <= e < e1 and n0 <= n < n1):
                continue
            count += 1
            canopy = kind_of(function) == "canopy"
            solid = not bridge and not canopy  # Hindernis mit Wänden
            color = BRIDGE_COLOR if bridge else CANOPY_COLOR if canopy else random.Random(count).choice(WALL_COLORS)
            if canopy:
                sides = [canopy_frame(surfaces["WallSurface"], terrain, bbox)]
            else:
                sides = [triangulate(rings).reshape(-1, 3) for rings in surfaces["WallSurface"]]
            if solid:
                sides += [skirt(rings, terrain, bbox) for rings in surfaces["GroundSurface"]]
            for tris in sides:
                walls.append(local(tris, origin))
                colors.append(np.tile(color, (len(tris), 1)))
            for rings in surfaces["RoofSurface"]:
                tris = triangulate(rings)
                roofs.append(local(tris, origin).reshape(-1, 3))
                if solid:
                    roof_tris.append(tris)
                if bridge:
                    deck_cells(tris, bbox, decks)
            outlines += [rings[0][:, :2] for rings in surfaces["GroundSurface"]]
            if surfaces["GroundSurface"] and solid:
                ground = max((rings[0] for rings in surfaces["GroundSurface"]), key=ring_area)
                area = ring_area(ground)
                houses.append({"kind": kind_of(function, address is not None, area), "area": area, "address": split_address(address),
                               "walls": surfaces["WallSurface"], "ground": ground})
            for rings in surfaces["GroundSurface"] if solid else []:
                footprints.append([[round(float(p[0] - origin[0]), 2), round(float(origin[1] - p[1]), 2)] for p in rings[0]])
    for filename, parts, dtype in (("walls.bin", walls, "<f4"), ("wall_colors.bin", colors, "u1"), ("roofs.bin", roofs, "<f4")):
        data = np.concatenate(parts) if parts else np.zeros((0, 3))
        data.astype(dtype).tofile(OUT / filename)
    (OUT / "footprints.json").write_text(json.dumps(footprints))
    # [Rasterzelle, Höhe]: hier läuft man auf der Brücke statt im Bachbett
    (OUT / "decks.json").write_text(json.dumps([[c, round(h - origin[2], 2)] for c, h in decks.items()]))
    return count, outlines, houses, np.concatenate(roof_tris) if roof_tris else np.zeros((0, 3, 3))


def tiles(product, names):
    """(Ost, Nord, Pfad) der 20-cm-Kacheln."""
    return [(*(int(v) * 1000 for v in name[2:-4].split("_")), require(product, name)) for name in names]


def write_points(name, points, origin):
    """Zeilen aus Ost, Nord, Höhe und weiteren Werten als float32 mit lokalen Koordinaten speichern."""
    np.column_stack([local(points[:, :3], origin), points[:, 3:]]).astype("<f4").tofile(OUT / name)
    return len(points)


def write_streets(streets, origin):
    """streets.json: je Straße Name, Häuser [x, z], Beschriftungen [x, z, Winkel], Schilder [x, y, z, Drehung, Breite]."""
    e, n, h = origin
    data = [{
        "name": street["name"],
        "houses": [[round(p[0] - e, 1), round(n - p[1], 1)] for p in street["houses"]],
        "labels": [[round(x - e, 1), round(n - y, 1), round(-angle, 3)] for x, y, angle in street["labels"]],
        "signs": [[round(x - e, 3), round(z - h, 3), round(n - y, 3), round(turn, 4), round(width, 2)]
                  for x, y, z, turn, width in street["signs"]],
    } for street in streets]
    (OUT / "streets.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return len(data)


def build(cfg):
    bbox = cfg["bbox"]
    names = {"dgm1": [], "dop20": [], "dom20": [], "lod2": []}
    for product, _, name in products(bbox):
        names[product].append(name)
    OUT.mkdir(parents=True, exist_ok=True)

    terrain = build_terrain(bbox, names["dgm1"])
    e, n = cfg["start"]
    ground = float(terrain[bbox[3] - n, e - bbox[0]])
    origin = (e, n, ground)
    (terrain - ground).astype("<f4").tofile(OUT / "terrain.bin")
    build_texture(bbox, names["dop20"], cfg["max_texture"])
    count, outlines, houses, roofs = build_buildings(bbox, names["lod2"], origin, terrain)
    rgb = mosaic(bbox, tiles("dop20", names["dop20"]))
    green = greenness(rgb)
    # trees.bin: x, y, z, Höhe, Kronenradius, Rot, Grün, Blau
    tree_count = write_points("trees.bin", find_trees(bbox, terrain, outlines, tiles("dom20", names["dom20"]), rgb, green), origin)
    # facades.bin: x, y, z, Drehung, Breite, Höhe, Art, Rot, Grün, Blau
    site = Site(bbox, terrain, roofs, (green, RES))
    facade_count = write_points("facades.bin", build_facades(houses, site), origin)
    street_count = write_streets(build_streets(houses, site), origin)

    meta = {
        "width": terrain.shape[1],
        "height": terrain.shape[0],
        # Mitte der nordwestlichsten Rasterzelle und Außenkanten des Luftbilds, lokal
        "x0": bbox[0] + 0.5 - e,
        "z0": n - bbox[3] + 0.5,
        "extent": [bbox[0] - e, n - bbox[3], bbox[2] - e, n - bbox[1]],
        "buildings": count,
        "trees": tree_count,
    }
    (OUT / "meta.json").write_text(json.dumps(meta))
    print(f"Fertig: {terrain.shape[1]} x {terrain.shape[0]} m, {count} Gebäude, {tree_count} Bäume, {facade_count} Fenster und Türen, "
          f"{street_count} Straßen -> {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--burg", action="store_true", help="Gebiet bis Burg Hoheneck erweitern")
    build(load_config(ap.parse_args().burg))
