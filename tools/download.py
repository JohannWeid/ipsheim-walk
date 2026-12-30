"""Lädt die Geodaten nach data/raw/. Vorhandene Dateien werden übersprungen."""
import argparse
import shutil
import urllib.request

from common import LAND_USE, RAW, axes, load_config, products

MIRRORS = ["https://download1.bayernwolke.de/a/", "https://download2.bayernwolke.de/a/"]


def fetch(urls, target):
    part = target.with_name(target.name + ".part")
    error = None
    for url in urls:
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(part, "wb") as f:
                shutil.copyfileobj(r, f)
                expected = r.headers.get("Content-Length")
            if expected and part.stat().st_size != int(expected):
                raise IOError("Download unvollständig")
            part.replace(target)
            return
        except OSError as exc:
            error = exc
    raise SystemExit(f"Fehlgeschlagen: {urls[0]}: {error}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--burg", action="store_true", help="Gebiet bis Burg Hoheneck erweitern")
    ap.add_argument("--list", action="store_true", help="nur URLs anzeigen")
    args = ap.parse_args()
    bbox = load_config(args.burg)["bbox"]
    jobs = [(RAW / product / name, [mirror + path for mirror in MIRRORS]) for product, path, name in products(bbox)]
    jobs.append((RAW / "tn" / LAND_USE, [f"{mirror}tn/lkr/{LAND_USE}" for mirror in MIRRORS]))
    # Achsen gelten nur für das abgefragte Gebiet, deshalb steht es im Ordnernamen
    jobs += [(RAW / "dlm" / "_".join(map(str, bbox)) / name, [url]) for name, url in axes(bbox)]
    for target, urls in jobs:
        if args.list:
            print(urls[0])
        elif target.exists():
            print("vorhanden", target.name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            print("lade", target.parent.name, target.name, flush=True)
            fetch(urls, target)
