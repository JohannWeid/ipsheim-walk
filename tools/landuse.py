"""Liest Nutzungsflächen (ALKIS Tatsächliche Nutzung) und Verkehrsachsen (ATKIS Basis-DLM)."""
import struct
import zipfile

import numpy as np
from lxml import etree

from common import LAND_USE, RAW, axes

GML3 = "{http://www.opengis.net/gml/3.2}"

# Klassen im Nutzungsraster, 0 = unbekannt (wird wie Grünland behandelt)
CLASSES = ["none", "home", "farmyard", "industry", "public", "garden", "park", "sport", "playground", "cemetery",
           "street", "lane", "square", "rail", "field", "meadow", "vineyard", "wood", "wild", "stream", "pond"]
CODE = {name: i for i, name in enumerate(CLASSES)}
BUILT = [CODE[c] for c in ("home", "farmyard", "industry", "public", "garden", "park", "playground", "cemetery", "street", "lane", "square")]


def class_of(use, detail):
    if use == "Landwirtschaft":
        return {"Ackerland": "field", "Rebfläche": "vineyard"}.get(detail, "meadow")
    if use == "Sport-, Freizeit- und Erholungsfläche":
        return {"Sportanlage": "sport", "Spielplatz, Bolzplatz": "playground", "Grünanlage": "park"}.get(detail, "garden")
    if use == "Fläche gemischter Nutzung":
        return "home" if "Wohnen" in detail else "farmyard"
    return {
        "Wohnbaufläche": "home", "Industrie- und Gewerbefläche": "industry", "Fläche besonderer funktionaler Prägung": "public",
        "Friedhof": "cemetery", "Straßenverkehr": "street", "Weg": "lane", "Platz": "square", "Bahnverkehr": "rail",
        "Gehölz": "wood", "Wald": "wood", "Unland/Vegetationslose Fläche": "wild", "Fließgewässer": "stream",
        "Stehendes Gewässer": "pond",
    }.get(use, "meadow")


def read_land_use(bbox):
    """Flächen im Gebiet als (Klasse, Ringe), Ringe als Felder (Ost, Nord)."""
    path = RAW / "tn" / LAND_USE
    if not path.exists():
        raise SystemExit(f"Fehlt: {path} (zuerst tools/download.py ausführen)")
    with zipfile.ZipFile(path) as archive:
        shp, shx, dbf = (archive.read(f"Nutzung.{ext}") for ext in ("shp", "shx", "dbf"))
    head, size = struct.unpack("<HH", dbf[8:12])
    fields, at, start = {}, 32, 1
    while dbf[at] != 13:
        name, length = dbf[at:at + 11].split(b"\0")[0].decode(), dbf[at + 16]
        fields[name] = slice(start, start + length)
        start += length
        at += 32
    result = []
    for i, offset in enumerate(np.frombuffer(shx[100:], ">i4").reshape(-1, 2)[:, 0].astype(np.int64) * 2):
        if struct.unpack_from("<i", shp, offset + 8)[0] == 0:
            continue
        x0, y0, x1, y1 = struct.unpack_from("<4d", shp, offset + 12)
        if x1 < bbox[0] or x0 > bbox[2] or y1 < bbox[1] or y0 > bbox[3]:
            continue
        parts, count = struct.unpack_from("<ii", shp, offset + 44)
        starts = [*struct.unpack_from(f"<{parts}i", shp, offset + 52), count]
        points = np.frombuffer(shp, "<f8", count * 2, offset + 52 + 4 * parts).reshape(-1, 2)
        record = dbf[head + i * size:head + (i + 1) * size]
        use, detail = (record[fields[k]].decode("utf-8", "replace").strip() for k in ("nutzart", "bez"))
        result.append((class_of(use, detail), [points[a:b] for a, b in zip(starts, starts[1:])]))
    return result


def read_axes(bbox):
    """Achsen als dicts: kind (road, track, path, rail, stream), points, width (m oder None), paved, main."""
    kinds = {"AX_Strassenachse": "road", "AX_Fahrwegachse": "track", "AX_WegPfadSteig": "path",
             "AX_Bahnstrecke": "rail", "AX_Gewaesserachse": "stream"}
    result = []
    for name, _ in axes(bbox):
        path = RAW / "dlm" / "_".join(map(str, bbox)) / name
        if not path.exists():
            raise SystemExit(f"Fehlt: {path} (zuerst tools/download.py ausführen)")
        kind = kinds[name[:-4]]
        for el in etree.parse(str(path)).getroot().iter("{*}" + name[:-4]):
            width = el.findtext("{*}breiteDerFahrbahn")
            for line in el.iter(f"{GML3}posList"):
                points = np.array(line.text.split(), float).reshape(-1, 2)
                if len(points) >= 2:
                    result.append({
                        "kind": kind, "points": points, "width": float(width) if width else None,
                        "paved": el.findtext("{*}befestigung") != "2000",
                        "main": el.findtext("{*}besondereVerkehrsbedeutung") == "1000",
                    })
    return result
