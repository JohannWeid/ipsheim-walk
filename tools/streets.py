"""Straßennamen aus den Gebäudeadressen: Häuser je Straße, Kartenbeschriftungen und Schilder an Hauswänden.

Namen und Adressen sind echt, die Standorte der Schilder sind erfunden. Wo Straßen verlaufen, steht nicht in
den Daten: Als Straße gilt die große zusammenhängende Pflasterfläche im Luftbild.
"""
import re
from collections import defaultdict

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from facades import facades_of

LABEL_SPACING = 160.0  # Meter zwischen zwei Beschriftungen derselben Straße
SIGN_SPACING = 70.0
SIGN_HEIGHT = 0.3
ROAD_RES = 2  # Zellen pro Meter


def split_address(text):
    """'Hauptstraße 10a' -> ('Hauptstraße', 10); ohne Hausnummer None."""
    match = re.fullmatch(r"(.+?)\s+(\d+)\s*\w?", (text or "").strip())
    return (match[1], int(match[2])) if match else None


def find_roads(site):
    """Raster der Straßenflächen: weder grün noch überdacht, mindestens 4,5 m breit, zusammenhängend über 4000 m²."""
    e0, n0, e1, n1 = site.bbox
    row, col = np.mgrid[0:(n1 - n0) * ROAD_RES, 0:(e1 - e0) * ROAD_RES]
    e, n = e0 + (col + 0.5) / ROAD_RES, n1 - (row + 0.5) / ROAD_RES
    paved = (site.at("green", e, n) < 0.05) & ~np.isfinite(site.at("roof", e, n))
    r = 5
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    label, _ = ndimage.label(ndimage.binary_opening(paved, np.hypot(y, x) <= 2.25 * ROAD_RES))
    size = np.bincount(label.ravel())
    size[0] = 0
    return size[label] > 4000 * ROAD_RES ** 2


class Neighbourhood:
    """Zu welcher Straße gehören die Häuser rund um einen Punkt?"""

    def __init__(self, points, names):
        self.tree, self.names = cKDTree(points), np.array(names)

    def share(self, point, name, skip):
        """Anteil der nächsten fünf Häuser (ohne das Haus an der Stelle skip), die zur Straße name gehören."""
        gaps, ids = self.tree.query(point, k=min(6, len(self.names)))
        weight = np.where(np.asarray(skip) == ids, 0, 1 / (gaps + 5))
        return float(weight[self.names[ids] == name].sum() / max(weight.sum(), 1e-9))


def labels(houses, street, road, room, site):
    """Beschriftungen (Ost, Nord, Winkel) auf der Fahrbahn, dort wo die Häuser einer Straße dicht stehen.

    road: Punkte auf der Fahrbahn, die zur Straße mit der Nummer street gehören, room: deren Abstand zum Rand.
    """
    gaps = np.linalg.norm(houses[:, None] - houses[None], axis=2)
    turns = np.radians(np.arange(-90, 90, 5))
    steps = np.arange(1, 71)
    chosen = []
    for seed in np.argsort(-(gaps < 60).sum(axis=1), kind="stable"):
        if any(gaps[seed, other] < LABEL_SPACING for other in chosen):
            continue
        chosen.append(seed)
        spot, angle = houses[gaps[seed] < 60].mean(axis=0), 0.0
        away = np.linalg.norm(road - spot, axis=1)
        near = np.argsort(away)[:900]
        near = near[away[near] < 90]
        if len(near):
            # Schrift dorthin und so gedreht, dass die Straße in beide Richtungen möglichst weit geradeaus läuft
            runs = []
            for sign in (1, -1):
                e = road[near, 0, None, None] + sign * np.cos(turns)[:, None] * steps
                n = road[near, 1, None, None] + sign * np.sin(turns)[:, None] * steps
                clear = np.logical_and.accumulate(site.at("road", e, n), axis=2)
                runs.append((clear & (site.at("street", e, n) == street)).sum(axis=2))
            run = np.minimum(*runs)
            score = run.max(axis=1) - 0.3 * away[near] + 3 * np.minimum(room[near], 3)
            best = np.argmax(score)
            if run[best].max() >= 15:  # sonst nur ein Hof, dann bleibt der Name bei den Häusern
                spot = road[near[best]]
                angle = turns[run[best] == run[best].max()]
                angle = float(np.arctan2(np.sin(2 * angle).mean(), np.cos(2 * angle).mean()) / 2)  # 90 und -90 Grad sind gleich
        yield (*spot, angle)


def sign_for(house, index, name, site, neighbourhood):
    """Beste Stelle für ein Schild als (Güte, passt, Schild): mit freiem Blick auf die Straße dieses Namens."""
    ring = house["ground"]
    base = float(np.median(site.at("terrain", ring[:, 0], ring[:, 1])))
    width, z = 0.085 * len(name) + 0.2, base + 2.62  # zwischen den Fenstern von Erd- und Obergeschoss
    steps = np.arange(1, 21)
    best = None
    for f in facades_of(house["walls"]):
        if f.width < width + 0.6:
            continue
        edge = width / 2 + 0.4
        for u, bonus in ((f.u0 + edge, 0.1), (f.u1 - edge, 0.1), ((f.u0 + f.u1) / 2, 0)):
            if not (f.fits(u, z, width, SIGN_HEIGHT, side=0.1, above=0.1) and f.visible(site, u, z, width)):
                continue
            ahead = f.point(u, steps)
            seen = np.cumsum(np.isfinite(site.at("roof", *ahead))) == 0
            road = site.at("road", *ahead) & seen
            if not road.any():
                continue
            distance = steps[np.argmax(road)]
            share = neighbourhood.share(f.point(u, distance + 2), name, index)
            score = share + 1 - distance / 20 + 0.5 * road.mean() + bonus
            if best is None or score > best[0]:
                e, n = f.point(u)
                turn = float(np.arctan2(f.normal[0], -f.normal[1]))
                best = (score, share >= 0.4 and distance <= 15, (e, n, z + SIGN_HEIGHT / 2, turn, width))
    return best


def build_streets(houses, site):
    """Je Straße: name, houses (Ost, Nord), labels (Ost, Nord, Winkel), signs (Ost, Nord, Höhe, Drehung, Breite)."""
    homes = [h for h in houses if h["address"]]
    if not homes:
        return []
    points = np.array([h["ground"][:, :2].mean(axis=0) for h in homes])
    names = [h["address"][0] for h in homes]
    neighbourhood = Neighbourhood(points, names)

    mask = find_roads(site)
    site.layers["road"] = (mask, ROAD_RES)
    row, col = np.nonzero(mask[::4, ::4])  # alle 2 m
    road = np.column_stack([site.bbox[0] + (col * 4 + 0.5) / ROAD_RES, site.bbox[3] - (row * 4 + 0.5) / ROAD_RES])
    room = ndimage.distance_transform_edt(mask)[row * 4, col * 4] / ROAD_RES
    # Eine Fahrbahn gehört zur Straße der nächsten Hauswand (Mittelpunkte lägen bei großen Hallen zu weit weg)
    walls = [np.concatenate([a + (b - a) * np.linspace(0, 1, 6)[:-1, None] for a, b in zip(r, np.roll(r, -1, axis=0))])
             for r in (h["ground"][:, :2] for h in homes)]
    away, owner = cKDTree(np.concatenate(walls)).query(road)
    owner = np.repeat(np.arange(len(homes)), [len(w) for w in walls])[owner]
    numbers = {name: i for i, name in enumerate(sorted(set(names)))}
    owner = np.where(away < 35, np.array([numbers[name] for name in names])[owner], -1)
    street = np.full(mask[::4, ::4].shape, -1)
    street[row, col] = owner
    site.layers["street"] = (street, ROAD_RES / 4)

    members = defaultdict(list)
    for i, name in enumerate(names):
        members[name].append(i)
    result = []
    for name, ids in sorted(members.items()):
        found = [(i, sign_for(homes[i], i, name, site, neighbourhood)) for i in ids if homes[i]["kind"] == "house"]
        found = sorted(((i, s) for i, s in found if s), key=lambda f: -f[1][0])
        good = [f for f in found if f[1][1]] or found[:1]
        signs, places = [], []
        for i, (_, _, sign) in good:
            if all(np.hypot(*(points[i] - p)) >= SIGN_SPACING for p in places):
                signs.append(sign)
                places.append(points[i])
        own = owner == numbers[name]
        result.append({"name": name, "houses": points[ids], "signs": signs,
                       "labels": list(labels(points[ids], numbers[name], road[own], room[own], site))})
    return result
