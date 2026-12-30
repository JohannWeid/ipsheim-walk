"""Erzeugt künstliche Testkacheln in den echten Dateiformaten, um die Pipeline ohne Download zu prüfen.

Schreibt nach data/demo/ und baut daraus web/data/. Kein echtes Ipsheim!
"""
import struct
import zipfile

import numpy as np
import tifffile

import build
import common
import landuse


def surface(kind, pts):
    coords = " ".join(f"{x} {y} {z}" for x, y, z in pts + pts[:1])
    return (f"<bldg:boundedBy><bldg:{kind}><gml:Polygon><gml:exterior><gml:LinearRing>"
            f"<gml:posList>{coords}</gml:posList></gml:LinearRing></gml:exterior></gml:Polygon></bldg:{kind}></bldg:boundedBy>")


def house(e, n, h, address, w=10, d=8, wall=5, roof=3):
    a, b, c, dd = (e, n), (e + w, n), (e + w, n + d), (e, n + d)
    low = lambda p: (p[0], p[1], h)
    top = lambda p: (p[0], p[1], h + wall)
    r0, r1 = (e, n + d / 2, h + wall + roof), (e + w, n + d / 2, h + wall + roof)
    parts = [surface("GroundSurface", [low(a), low(dd), low(c), low(b)]),
             surface("WallSurface", [low(a), low(b), top(b), top(a)]),
             surface("WallSurface", [low(c), low(dd), top(dd), top(c)]),
             surface("WallSurface", [low(b), low(c), top(c), r1, top(b)]),
             surface("WallSurface", [low(dd), low(a), top(a), r0, top(dd)]),
             surface("RoofSurface", [top(a), top(b), r1, r0]),
             surface("RoofSurface", [top(c), top(dd), r0, r1])]
    parts.append(f"<bldg:address><core:Address><xal:ThoroughfareName>{address}</xal:ThoroughfareName></core:Address></bldg:address>")
    return "<core:cityObjectMember><bldg:Building>" + "".join(parts) + "</bldg:Building></core:cityObjectMember>"


def write_land_use(path, areas):
    """Kleines Shapefile im Zip wie das der Tatsächlichen Nutzung. areas: (nutzart, bez, (Ost0, Nord0, Ost1, Nord1))."""
    shp, shx, records, at = b"", b"", b"", 50
    for i, (use, detail, (e0, n0, e1, n1)) in enumerate(areas):
        ring = [(e0, n0), (e0, n1), (e1, n1), (e1, n0), (e0, n0)]
        body = struct.pack("<i4d3i", 5, e0, n0, e1, n1, 1, 5, 0) + b"".join(struct.pack("<2d", *p) for p in ring)
        shp += struct.pack(">2i", i + 1, len(body) // 2) + body
        shx += struct.pack(">2i", at, len(body) // 2)
        at += 4 + len(body) // 2
        records += b" " + use.encode().ljust(80) + detail.encode().ljust(80)
    head = struct.pack("<BBBBIHH20x", 3, 126, 1, 1, len(areas), 32 + 2 * 32 + 1, 161)
    columns = b"".join(name.ljust(11, b"\0") + b"C" + bytes(4) + bytes([80]) + bytes(15) for name in (b"nutzart", b"bez"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for ext, content in (("shp", bytes(100) + shp), ("shx", bytes(100) + shx), ("dbf", head + columns + b"\r" + records)):
            archive.writestr(f"Nutzung.{ext}", content)


def write_axes(folder, lines):
    """Achsen als GML. lines: {Objektart: [(Punkte, Zusatzfelder)]}."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in common.AXES:
        parts = []
        for points, extra in lines.get(name, []):
            tags = "".join(f"<adv:{k}>{v}</adv:{k}>" for k, v in extra.items())
            coords = " ".join(f"{e} {n}" for e, n in points)
            parts.append(f"<adv:{name}><gml:LineString><gml:posList>{coords}</gml:posList></gml:LineString>{tags}</adv:{name}>")
        (folder / f"{name}.gml").write_text('<members xmlns:adv="http://www.adv-online.de/namespaces/adv/gid/7.1" '
                                            'xmlns:gml="http://www.opengis.net/gml/3.2">' + "".join(parts) + "</members>", encoding="utf-8")


def main():
    common.RAW = build.RAW = landuse.RAW = common.ROOT / "data" / "demo"
    cfg = common.load_config()
    se, sn = cfg["start"]
    height = lambda e, n: 305 + 6 * np.sin(e / 180) + 4 * np.cos(n / 130)
    for product, _, name in common.products(cfg["bbox"]):
        path = build.RAW / product / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if product == "dgm1":
            e, n = (int(v) * 1000 for v in name[:-4].split("_"))
            xx, yy = np.meshgrid(e + 0.5 + np.arange(1000), n + 999.5 - np.arange(1000))
            tifffile.imwrite(path, height(xx, yy).astype(np.float32), compression="deflate")
        elif product == "dop20":
            img = np.full((5000, 5000, 3), (110, 140, 80), np.uint8)
            img[::250] = img[:, ::250] = (150, 150, 140)
            top = (int(name[2:-4].split("_")[1]) * 1000 + 1000 - sn) * 5  # Straße zwischen den Hausreihen
            img[max(top - 20, 0):max(top + 20, 0)] = (150, 150, 150)
            tifffile.imwrite(path, img, photometric="rgb", compression="deflate")
        elif product == "dom20":
            # Gelände plus eine Reihe halbkugelförmiger Bäume südlich der Häuser
            e, n = (int(v) * 1000 for v in name[2:-4].split("_"))
            ee, nn = e + 0.1 + 0.2 * np.arange(5000)[None, :], n + 999.9 - 0.2 * np.arange(5000)[:, None]
            surface = height(ee, nn)
            for i in range(-4, 5):
                d2 = (ee - se - i * 18) ** 2 + (nn - sn + 40) ** 2
                surface = np.maximum(surface, np.where(d2 < 9, height(ee, nn) + 5 + np.sqrt(np.maximum(9 - d2, 0)), 0))
            tifffile.imwrite(path, surface.astype(np.float32), compression="deflate")
        else:
            e, n = (int(v) * 1000 for v in name[:-4].split("_"))
            houses = []
            for i in range(-4, 5):
                for j in (-1, 1):
                    he, hn = se + i * 18, sn + j * 14 - 4
                    if e <= he < e + 2000 and n <= hn < n + 2000:
                        name = "Testweg" if i < 0 else "Beispielstraße"
                        houses.append(house(he, hn, float(height(he, hn)), f"{name} {2 * abs(i) + (j > 0)}"))
            path.write_text('<core:CityModel xmlns:core="http://www.opengis.net/citygml/1.0" '
                            'xmlns:bldg="http://www.opengis.net/citygml/building/1.0" '
                            'xmlns:xal="urn:oasis:names:tc:ciq:xsdschema:xAL:2.0" '
                            'xmlns:gml="http://www.opengis.net/gml">' + "".join(houses) + "</core:CityModel>",
                            encoding="utf-8")
    e0, n0, e1, n1 = cfg["bbox"]
    write_land_use(build.RAW / "tn" / common.LAND_USE, [
        ("Landwirtschaft", "Grünland", (e0, n0, e1, n1)), ("Landwirtschaft", "Ackerland", (e0, sn + 120, e1, n1)),
        ("Wohnbaufläche", "", (se - 100, sn - 60, se + 110, sn + 60)), ("Straßenverkehr", "", (e0, sn - 5, e1, sn + 5)),
        ("Fließgewässer", "", (e0, sn - 100, e1, sn - 94)), ("Landwirtschaft", "Rebfläche", (se + 130, sn + 20, se + 180, sn + 60)),
        ("Sport-, Freizeit- und Erholungsfläche", "Sportanlage", (se - 260, sn + 15, se - 130, sn + 100)),
        ("Sport-, Freizeit- und Erholungsfläche", "Spielplatz, Bolzplatz", (se + 120, sn - 50, se + 145, sn - 25)),
    ])
    write_axes(build.RAW / "dlm" / "_".join(map(str, cfg["bbox"])), {
        "AX_Strassenachse": [([(e0, sn), (e1, sn)], {"breiteDerFahrbahn": 6, "besondereVerkehrsbedeutung": 1000})],
        "AX_Fahrwegachse": [([(se + 115, sn), (se + 115, n1)], {"befestigung": 2000})],
        "AX_Bahnstrecke": [([(e0, sn - 140), (e1, sn - 140)], {})],
    })
    build.furnish(build.survey(cfg))


if __name__ == "__main__":
    main()
