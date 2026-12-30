"""Erzeugt künstliche Testkacheln in den echten Dateiformaten, um die Pipeline ohne Download zu prüfen.

Schreibt nach data/demo/ und baut daraus web/data/. Kein echtes Ipsheim!
"""
import numpy as np
import tifffile

import build
import common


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


def main():
    common.RAW = build.RAW = common.ROOT / "data" / "demo"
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
    build.build(cfg)


if __name__ == "__main__":
    main()
