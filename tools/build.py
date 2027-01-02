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
from scipy import ndimage

import church
import market
import oberndorfer
import station
import waldstrasse
from backdrop import write_backdrop
from common import OUT, RAW, load_config, products
from facades import ROOF_RES, Site, build_facades, kind_of, raster_at, roof_raster
from ground import Grid, base_color, build_fields, find_solar, number_fields, surface_heights, write_ground
from landmarks import LOOKS, NO_CHIMNEY, REPLACED, carve, pave, remodel, tidy, write_landmarks
from landuse import read_axes, read_land_use
from playground import FREE, add_grounds, keep_clear, play_area
from props import KINDS, place_props
from roofs import dress_roof, tile_color
from sport import color_ground, no_masts, open_path, present, write_sport
from streets import build_streets, split_address
from surface import read_ground, read_materials
from trees import RES, clear_ways, find_trees, greenness, growth, mosaic

GML = "{http://www.opengis.net/gml}"
BRIDGE = "53001_1800"  # Gebäudefunktion "Brücke" in den LoD2-Daten
# Putzfarben fränkischer Orte, etwas kräftiger als in echt
WALL_COLORS = [(250, 236, 210), (250, 216, 160), (252, 246, 234), (240, 182, 146), (246, 200, 132), (216, 224, 200),
               (244, 208, 190), (206, 218, 226), (234, 168, 128), (250, 228, 190)]
BARN_COLORS = [(196, 152, 112), (214, 176, 134), (178, 134, 100), (226, 206, 172), (190, 120, 92)]
HALL_COLORS = [(222, 218, 206), (200, 208, 206), (216, 200, 172)]
BRIDGE_COLOR = (190, 180, 164)
CANOPY_COLOR = (156, 112, 78)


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


def roof_color(ground, rgb, bbox):
    """Mittlere Luftbildfarbe eines Dachs."""
    row, col = [], []
    for t in np.linspace(0.15, 0.75, 4):  # Ringe zur Mitte hin
        pts = ground[:, :2] + (ground[:, :2].mean(axis=0) - ground[:, :2]) * t
        col += list((pts[:, 0] - bbox[0]) * RES)
        row += list((bbox[3] - pts[:, 1]) * RES)
    row, col = np.clip(np.array(row, int), 0, rgb.shape[0] - 1), np.clip(np.array(col, int), 0, rgb.shape[1] - 1)
    return np.median(rgb[row, col], axis=0)


def build_buildings(bbox, names, origin, terrain, rgb):
    e0, n0, e1, n1 = bbox
    walls, colors, tiles_, tile_colors, bridge_tris, footprints, outlines, bridges, decks = [], [], [], [], [], [], [], [], {}
    houses, roof_tris, smoke, tops = [], [], [], []
    count = 0
    for file in names:
        for _, el in etree.iterparse(str(require("lod2", file)), tag="{*}Building", resolve_entities=False):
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
            name = (el.get(f"{GML}id") or "")[-7:]
            el.clear()
            if not every:
                continue
            e, n = np.concatenate(every)[:, :2].mean(axis=0)
            if not (e0 <= e < e1 and n0 <= n < n1):
                continue
            count += 1
            ground = max((rings[0] for rings in surfaces["GroundSurface"]), key=ring_area, default=None)
            area = ring_area(ground) if ground is not None else 0.0
            kind = "bridge" if bridge else kind_of(function, address is not None, area)
            solid = kind not in ("bridge", "canopy")  # Hindernis mit Wänden
            rng = random.Random(count)
            color = {"bridge": BRIDGE_COLOR, "canopy": CANOPY_COLOR}.get(kind) or rng.choice(
                WALL_COLORS if kind in ("house", "garage", "church") else HALL_COLORS if area > 500 else BARN_COLORS)
            if kind == "church":
                color = WALL_COLORS[0]
            color, real_tiles, board = LOOKS.get(name, (color, None, None))
            surfaces["WallSurface"] = church.rebuild(name, surfaces["WallSurface"])
            if name in REPLACED:
                surfaces["WallSurface"], surfaces["RoofSurface"] = [], []
            if kind == "canopy":
                sides = [canopy_frame(surfaces["WallSurface"], terrain, bbox)]
            else:
                sides = [triangulate(rings).reshape(-1, 3) for rings in carve(name, surfaces["WallSurface"])]
            if solid:
                sides += [skirt(rings, terrain, bbox) for rings in surfaces["GroundSurface"]]
            foot = float(np.median([ground_at(p, terrain, bbox) for p in ground])) if ground is not None else 0.0
            for tris in sides:
                if len(tris):
                    walls.append(np.column_stack([local(tris, origin), tris[:, 2] - foot if solid else np.full(len(tris), -9.0)]))
                    colors.append(np.tile(color, (len(tris), 1)))
            covers = [(rings, triangulate(rings)) for rings in surfaces["RoofSurface"]]
            if kind == "bridge":
                for _, tris in covers:
                    deck_cells(tris, bbox, decks)
                    bridge_tris.append(local(tris, origin).reshape(-1, 3))
            else:
                shade = tile_color(roof_color(ground, rgb, bbox), rng) if ground is not None else CANOPY_COLOR
                tops.append((church.welded(name, [rings for rings, _ in covers]), "barn" if name in NO_CHIMNEY else kind, area, count, real_tiles or shade, board, church.SEAM if name == church.CHURCH else 0.0))
                for tris, tone in church.helmets(name, real_tiles):
                    tiles_.append(local(tris, origin).reshape(-1, 3))
                    tile_colors.append(np.tile(tone, (len(tris) * 3, 1)))
                if solid:
                    roof_tris += [tris for _, tris in covers]
            outlines += [rings[0][:, :2] for rings in surfaces["GroundSurface"]]
            if kind == "bridge":
                bridges += [rings[0][:, :2] for rings in surfaces["GroundSurface"]]
            if ground is not None and solid:
                houses.append({"id": name, "kind": kind, "area": area, "address": split_address(address), "walls": surfaces["WallSurface"], "ground": ground})
            for rings in surfaces["GroundSurface"] if solid else []:
                footprints.append([[round(float(p[0] - origin[0]), 2), round(float(origin[1] - p[1]), 2)] for p in rings[0]])
    # Dächer erst jetzt, weil ihr Überstand von den Nachbardächern abhängt
    raster = roof_raster(bbox, np.concatenate(roof_tris) if roof_tris else [])
    for covers, kind, area, number, shade, board, seam in tops:
        if kind != "canopy":
            covers, trim, trim_colors, puff = dress_roof(covers, kind, area, number, lambda e, n: raster_at(raster, ROOF_RES, bbox, e, n) + seam, board)
            walls.append(np.column_stack([local(trim, origin), np.full(len(trim), -9.0)]))  # -9: Holz und Ziegel ohne Putz
            colors.append(trim_colors)
            if puff:
                smoke.append(local(np.array(puff), origin).round(2).tolist())
        for rings in covers:
            tris = triangulate(rings)
            tiles_.append(local(tris, origin).reshape(-1, 3))
            tile_colors.append(np.tile(shade, (tris.shape[0] * 3, 1)))
    # walls.bin: x, y, z, Höhe über dem Boden (-9 = Holz, Ziegel, Beton)
    for filename, parts, dtype, width in (("walls.bin", walls, "<f4", 4), ("wall_colors.bin", colors, "u1", 3), ("bridges.bin", bridge_tris, "<f4", 3),
                                          ("roofs.bin", tiles_, "<f4", 3), ("roof_colors.bin", tile_colors, "u1", 3)):
        data = np.concatenate(parts) if parts else np.zeros((0, width))
        data.astype(dtype).tofile(OUT / filename)
    (OUT / "footprints.json").write_text(json.dumps(footprints))
    return {"count": count, "outlines": outlines, "bridges": bridges, "houses": houses, "smoke": smoke, "footprints": footprints,
            "roofs": raster, "decks": decks}


def tiles(product, names):
    """(Ost, Nord, Pfad) der Kacheln. Luftbild und Oberfläche tragen die Zone 32 im Namen."""
    return [(*(int(v[-m:]) * 1000 for v, m in zip(name[:-4].split("_"), (3, 4))), require(product, name)) for name in names]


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


def survey(cfg):
    """Rechenintensiver Teil: Gebäude, Bäume, Boden. Schreibt Gelände, Häuser und Bäume."""
    bbox = cfg["bbox"]
    names = {"dgm1": [], "dop20": [], "dom20": [], "lod2": []}
    for product, _, name in products(bbox):
        names[product].append(name)
    OUT.mkdir(parents=True, exist_ok=True)

    terrain = build_terrain(bbox, names["dgm1"])
    e, n = cfg["start"]
    origin = (e, n, float(terrain[bbox[3] - n, e - bbox[0]]))
    surface = surface_heights(terrain)
    (surface - origin[2]).astype("<f4").tofile(OUT / "terrain.bin")
    rgb = mosaic(bbox, tiles("dop20", names["dop20"]))
    green = greenness(rgb)
    town = build_buildings(bbox, names["lod2"], origin, terrain, rgb)
    houses = town["houses"]
    height, soil = growth(bbox, terrain, tiles("dom20", names["dom20"]))
    trees = no_masts(find_trees(bbox, height, soil, town["outlines"], rgb, green))

    grid = Grid(bbox, RES)
    areas, axes = read_land_use(bbox), read_axes(bbox)
    classes = grid.classes(areas)
    built = grid.fill([h["ground"][:, :2] for h in houses])
    near_bridge = ndimage.binary_dilation(grid.fill(town["bridges"]), iterations=3 * RES) if town["bridges"] else np.zeros(grid.shape, bool)
    grown, bed = read_ground(classes, built, rgb, green, height, RES)
    fields, roads = build_fields(grid, classes, built, near_bridge, grown, bed, axes)
    materials = read_materials((fields["paved"] < 0.3) & (fields["private"] < 0) & ~built, rgb, green, height, RES)
    base = base_color(classes, rgb, green, RES, number_fields(areas, grid))
    site = Site(bbox, terrain, town["roofs"], (green, RES))
    site.layers["road"] = (np.minimum(fields["road"], fields["walk"]) < 0, RES)
    w = {"bbox": bbox, "names": names, "origin": origin, "surface": surface, "town": town, "peaks": trees, "grid": grid, "areas": areas,
         "classes": classes, "built": built, "fields": fields, "roads": roads, "base": base, "solar": find_solar(rgb, built & ~grid.fill([h["ground"][:, :2] for h in houses if h["kind"] == "church"])), "site": site,
         "height": height, "green": green, "axes": axes, "materials": materials}
    plant(w, soil)
    return w


def plant(w, soil):
    """Rückt die Bäume von den Wegen und schreibt trees.bin: x, y, z, Höhe, Kronenradius, Rot, Grün, Blau.

    peaks bleiben die Kronengipfel. Nach ihnen richten sich die erfundenen Kleinteile, damit deren fester Zufall gleich bleibt.
    """
    f, house = w["fields"], ndimage.distance_transform_edt(~w["built"]) / RES
    ways = np.minimum.reduce([f["road"], f["walk"], open_path(w), f["rail"] - 1, keep_clear(w), station.off_limits(w), market.off_limits(w), waldstrasse.off_limits(w)])
    w["trees"] = clear_ways(w["peaks"], ways, f["water"], (house < 1) | (f["paved"] < 0.3), w["bbox"], soil)
    for place in (church, oberndorfer):  # eigene Durchgänge, sonst wechseln anderswo Bäume die Straßenseite, die zu beiden gleich weit haben
        if place.here(w):
            ways = np.minimum(ways, place.off_limits(w))
            w["trees"] = clear_ways(w["trees"], ways, f["water"], (house < 1) | (f["paved"] < 0.3), w["bbox"], soil)
    for place in (market, waldstrasse, church, oberndorfer):
        if place.here(w):
            w["trees"] = market.saplings(w, w["trees"], place.SAPLINGS)
    write_points("trees.bin", w["trees"], w["origin"])
    known = {tuple(p) for p in w["peaks"][:, :2]}
    w["shifted"] = np.array([t[:2] for t in w["trees"] if tuple(t[:2]) not in known]).reshape(-1, 2)
    w["cleared"] = [*(FREE if present(w) else []), *(ring for place in (station, market, waldstrasse, church, oberndorfer) if place.here(w) for ring in place.CLEAR)]


def furnish(w):
    """Schreibt Boden, Fassaden, Straßennamen und Umgebung aus dem Ergebnis von survey."""
    bbox, origin, grid, site, houses = w["bbox"], w["origin"], w["grid"], w["site"], w["town"]["houses"]
    e, n, _ = origin
    color_ground(w)
    write_sport(w, OUT, station.markings(w) + market.markings(w) + waldstrasse.markings(w) + oberndorfer.markings(w))
    w["paving"], materials = pave(w)
    add_grounds(w)
    lots, materials = station.repaint(w, materials)
    for place in (market, waldstrasse, church, oberndorfer):
        lots, materials = place.repaint(w, lots, materials)
    write_ground(OUT, grid, {**w["fields"], **church.streets(w, waldstrasse.streets(w, market.streets(w))), "path": w["paths"], "paved": w["paving"], "private": lots}, materials, w["base"], w["built"], w["solar"], w["trees"], w["surface"], origin)
    # facades.bin: x, y, z, Drehung, Breite, Höhe, Art, Rot, Grün, Blau
    openings, owner = build_facades(houses, site)
    facade_count = write_points("facades.bin", church.glaze(remodel(openings, owner, houses), houses), origin)
    write_landmarks(w, OUT, [(play_area, "1672325"), (station.area, station.STATION), *((place.area, place.PLACE) for place in (market, waldstrasse, church, oberndorfer))])
    # [Rasterzelle, Höhe]: hier läuft man auf Brücke, Steg oder Bahnsteig statt auf dem Gelände darunter
    decks = dict(w["town"]["decks"])
    deck_cells(w["landmarks"].decks, bbox, decks)
    (OUT / "decks.json").write_text(json.dumps([[c, round(h - origin[2], 2)] for c, h in decks.items()]))
    # props.bin: x, y, z, Art, Drehung, Länge, Höhe, Anstieg über die Länge, Ton (siehe tools/props.py)
    prop_count = write_points("props.bin", np.concatenate([tidy(place_props(w, openings, OUT), w, KINDS), *(place.parked(w) for place in (station, market, waldstrasse, church, oberndorfer))]), origin)
    street_count = write_streets(build_streets(houses, site), origin)
    meta = {
        "columns": w["surface"].shape[1], "rows": w["surface"].shape[0],
        # Ecke des Höhenrasters (Abstand 2 m) und Außenkanten des Gebiets, lokal
        "x0": bbox[0] + 0.5 - e, "z0": n - bbox[3] + 0.5,
        "extent": [bbox[0] - e, n - bbox[3], bbox[2] - e, n - bbox[1]],
        "smoke": w["town"]["smoke"], **write_backdrop(bbox, w["names"], tiles, origin),
    }
    (OUT / "meta.json").write_text(json.dumps(meta))
    print(f"Fertig: {bbox[2] - bbox[0]} x {bbox[3] - bbox[1]} m, {w['town']['count']} Gebäude, {len(w['trees'])} Bäume, "
          f"{facade_count} Fenster und Türen, {street_count} Straßen, {prop_count} Büsche und Kleinteile -> {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--burg", action="store_true", help="Gebiet bis Burg Hoheneck erweitern")
    furnish(survey(load_config(ap.parse_args().burg)))
