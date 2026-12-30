"""Lädt die Geodaten nach data/raw/. Vorhandene Dateien werden übersprungen."""
import argparse
import shutil
import urllib.request

from common import RAW, load_config, products

MIRRORS = ["https://download1.bayernwolke.de/a/", "https://download2.bayernwolke.de/a/"]


def fetch(path, target):
    part = target.with_name(target.name + ".part")
    error = None
    for mirror in MIRRORS:
        try:
            with urllib.request.urlopen(mirror + path, timeout=60) as r, open(part, "wb") as f:
                shutil.copyfileobj(r, f)
                expected = r.headers.get("Content-Length")
            if expected and part.stat().st_size != int(expected):
                raise IOError("Download unvollständig")
            part.replace(target)
            return
        except OSError as exc:
            error = exc
    raise SystemExit(f"Fehlgeschlagen: {path}: {error}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--burg", action="store_true", help="Gebiet bis Burg Hoheneck erweitern")
    ap.add_argument("--list", action="store_true", help="nur URLs anzeigen")
    args = ap.parse_args()
    for product, path, name in products(load_config(args.burg)["bbox"]):
        target = RAW / product / name
        if args.list:
            print(MIRRORS[0] + path)
        elif target.exists():
            print("vorhanden", target.name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            print("lade", product, name, flush=True)
            fetch(path, target)
