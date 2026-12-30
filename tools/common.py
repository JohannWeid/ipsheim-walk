"""Gemeinsames: Konfiguration und Kachelraster der Bayerischen Vermessungsverwaltung."""
import json
import math
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "web" / "data"

LAND_USE = "tn_09575.zip"  # Tatsächliche Nutzung, Landkreis Neustadt a.d.Aisch-Bad Windsheim
WFS = "https://geoservices.bayern.de/wfs/v1/ogc_atkis_basisdlm.cgi"
AXES = ["AX_Strassenachse", "AX_Fahrwegachse", "AX_WegPfadSteig", "AX_Bahnstrecke", "AX_Gewaesserachse"]


def load_config(with_burg=False):
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    if with_burg:
        a, b = cfg["bbox"], cfg["extra_areas"]["burg"]
        cfg["bbox"] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
    return cfg


def tiles(bbox, size_km):
    """Südwest-Ecken (in km) aller Kacheln, die die Bounding Box schneiden."""
    step = size_km * 1000
    e0, n0, e1, n1 = bbox
    for e in range(math.floor(e0 / step), math.ceil(e1 / step)):
        for n in range(math.floor(n0 / step), math.ceil(n1 / step)):
            yield e * size_km, n * size_km


def products(bbox):
    """(Produkt, URL-Pfad, Dateiname) für jede benötigte Kachel."""
    for e, n in tiles(bbox, 1):
        yield "dgm1", f"dgm/dgm1/{e}_{n}.tif", f"{e}_{n}.tif"
        yield "dop20", f"dop20/data/32{e}_{n}.tif", f"32{e}_{n}.tif"
        yield "dom20", f"dom20/DOM/32{e}_{n}_20_DOM.tif", f"32{e}_{n}.tif"
    for e, n in tiles(bbox, 2):
        yield "lod2", f"lod2/citygml/{e}_{n}.gml", f"{e}_{n}.gml"


def axes(bbox):
    """(Dateiname, URL) der Straßen-, Wege-, Bahn- und Gewässerachsen aus dem Basis-DLM."""
    for name in AXES:
        yield f"{name}.gml", WFS + "?" + urlencode({
            "SERVICE": "WFS", "REQUEST": "GetFeature", "VERSION": "2.0.0", "TYPENAMES": f"adv:{name}",
            "NAMESPACES": "xmlns(adv,http://www.adv-online.de/namespaces/adv/gid/7.1)",
            "BBOX": ",".join(map(str, bbox)) + ",urn:ogc:def:crs:EPSG::25832",
        })
