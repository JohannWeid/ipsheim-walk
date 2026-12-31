"""Dächer mit Überstand, Traufbrett und Kamin. Form und Farbton sind echt, Überstand und Kamine erfunden."""
import random

import numpy as np

EAVE, VERGE, BOARD = 0.45, 0.3, 0.2  # Überstand an Traufe und Giebel, Höhe des Traufbretts (Meter)
TILES = {
    "red": [(204, 98, 72), (214, 112, 78), (190, 88, 68), (222, 124, 88)],
    "brown": [(164, 92, 76), (150, 86, 74), (176, 104, 84)],
    "slate": [(98, 100, 118), (110, 112, 128), (88, 92, 108)],
    "grey": [(176, 172, 164), (188, 184, 176)],
}
BOARDS = [(244, 236, 220), (150, 104, 74), (124, 88, 68), (232, 222, 204)]
BRICK, CAP = (178, 98, 78), (120, 116, 122)


def tile_color(rgb, rng):
    """Ziegelfarbe aus der Palette, die zum mittleren Farbton im Luftbild passt."""
    r, g, b = rgb
    bright = (r + g + b) / 3
    warm = (r - b) / max(bright, 1)
    kind = "red" if warm > 0.28 else "brown" if warm > 0.1 else "grey" if bright > 150 else "slate"
    return rng.choice(TILES[kind])


def normal_of(ring):
    q = ring - ring[0]
    n = np.cross(q, np.roll(q, -1, axis=0)).sum(axis=0)
    return n / max(np.linalg.norm(n), 1e-9)


def widen(polygons, reach, roof_at):
    """Schiebt freie Dachkanten nach außen, außer sie stoßen an eine höhere Wand.

    roof_at(Ost, Nord): Dachhöhe an einer Stelle. Liefert (neue Ringe, Kanten [(alt a, alt b, neu a, neu b)]).
    """
    key = lambda p: tuple(np.round(p[:2], 1))
    count = {}
    for rings in polygons:
        r = rings[0]
        for a, b in zip(r, np.roll(r, -1, axis=0)):
            edge = frozenset((key(a), key(b)))
            count[edge] = count.get(edge, 0) + 1
    result, rims = [], []
    for rings in polygons:
        r = rings[0]
        n = normal_of(r)
        if n[2] < 0:
            r, n = r[::-1], -n
        if n[2] < 0.15:
            result.append(rings)
            continue
        size = len(r)
        nxt = np.roll(r, -1, axis=0) - r
        flat = np.hypot(nxt[:, 0], nxt[:, 1])
        out = np.column_stack([nxt[:, 1], -nxt[:, 0]]) / np.maximum(flat, 1e-9)[:, None]
        middle = (r + np.roll(r, -1, axis=0)) / 2
        higher = roof_at(*(middle[:, :2] + out * 0.4).T) > middle[:, 2] + 0.2
        free = np.array([count[frozenset((key(r[i]), key(r[(i + 1) % size])))] == 1 and flat[i] > 0.05 and not higher[i] for i in range(size)])
        level = np.abs(nxt[:, 2]) < 0.15 * np.maximum(flat, 1e-9)
        push = np.where(level, EAVE, VERGE) * reach
        moved = r.copy()
        for i in range(size):
            p, q = (i - 1) % size, i  # Kante davor und danach
            if free[p] and free[q]:
                m = np.array([out[p], out[q]])
                det = np.linalg.det(m)
                step = np.linalg.solve(m, [push[p], push[q]]) if abs(det) > 0.25 else out[q] * push[q]
            elif free[p] or free[q]:
                edge, other = (p, (i + 1) % size) if free[p] else (q, p)
                along = r[i, :2] - r[other, :2]
                along = along / max(np.linalg.norm(along), 1e-9)
                cos = along @ out[edge]
                step = along * push[edge] / cos if cos > 0.35 else out[edge] * push[edge]
            else:
                continue
            length = np.linalg.norm(step)
            step = step * min(1, 1.2 / max(length, 1e-9))
            step = step * min(1, 0.7 / max(abs(n[:2] @ step) / n[2], 1e-9))  # spitze Turmdächer hingen sonst weit herunter
            moved[i, :2] += step
            moved[i, 2] -= (n[0] * step[0] + n[1] * step[1]) / n[2]
        result.append([moved] + rings[1:])
        rims += [(r[i], r[(i + 1) % size], moved[i], moved[(i + 1) % size]) for i in range(size) if free[i]]
    return result, rims


def boards(rims):
    """Traufbretter und Untersichten als Dreiecke (n, 3) entlang der freien Dachkanten."""
    down, quads = np.array([0, 0, BOARD]), []
    for a, b, a2, b2 in rims:
        quads += [a2 - down, b2 - down, b2, a2 - down, b2, a2]  # Brett
        quads += [b - down, b2 - down, a2 - down, b - down, a2 - down, a - down]  # Untersicht
    return np.array(quads).reshape(-1, 3)


def box(center, size, turn, low, high):
    """Quader ohne Boden als Dreiecke. center: (Ost, Nord), turn: Drehung in rad."""
    c, s = np.cos(turn), np.sin(turn)
    corners = [np.array([center[0] + c * x - s * y, center[1] + s * x + c * y])
               for x, y in ((-size[0], -size[1]), (size[0], -size[1]), (size[0], size[1]), (-size[0], size[1]))]
    at = lambda i, z: (*corners[i % 4], z)
    quads = [at(0, high), at(1, high), at(2, high), at(0, high), at(2, high), at(3, high)]
    for i in range(4):
        quads += [at(i, low), at(i + 1, low), at(i + 1, high), at(i, low), at(i + 1, high), at(i, high)]
    return np.array(quads)


def chimney(polygons, rng):
    """Kamin neben dem längsten First: (Dreiecke, Farben, Rauchpunkt) oder None."""
    best = None
    top = max(rings[0][:, 2].max() for rings in polygons)
    for rings in polygons:
        r = rings[0]
        for a, b in zip(r, np.roll(r, -1, axis=0)):
            length = np.hypot(*(b - a)[:2])
            if abs(a[2] - b[2]) < 0.1 and a[2] > top - 0.4 and length > 3 and (best is None or length > best[0]):
                best = (length, a, b)
    if best is None:
        return None
    _, a, b = best
    t = rng.choice((rng.uniform(0.2, 0.35), rng.uniform(0.65, 0.8)))
    turn = float(np.arctan2(b[1] - a[1], b[0] - a[0]))
    side = np.array([-np.sin(turn), np.cos(turn)]) * rng.choice((-0.6, 0.6))
    spot = a[:2] + (b[:2] - a[:2]) * t + side
    high = a[2] + rng.uniform(0.7, 1.0)
    stack, lid = box(spot, (0.3, 0.26), turn, a[2] - 1.2, high), box(spot, (0.38, 0.34), turn, high, high + 0.12)
    colors = np.concatenate([np.tile(BRICK, (len(stack), 1)), np.tile(CAP, (len(lid), 1))])
    return np.concatenate([stack, lid]), colors, (*spot, high + 0.2)


def dress_roof(polygons, kind, area, index, roof_at, board=None):
    """(Dachringe mit Überstand, Holz- und Kamindreiecke, deren Farben, Rauchpunkt). board: Farbe der Traufbretter, wenn bekannt."""
    rng = random.Random(f"dach {index}")
    if not polygons:
        return polygons, np.zeros((0, 3)), np.zeros((0, 3)), None
    wide, rims = widen(polygons, 1.0 if kind != "garage" and area > 25 else 0.4, roof_at)
    trim = boards(rims)
    tone = rng.choice(BOARDS) if len(trim) else BOARDS[0]
    colors = np.tile(board or tone, (len(trim), 1)) if len(trim) else np.zeros((0, 3))
    smoke = None
    if kind == "house" and area > 55:
        stack = chimney(polygons, rng)
        if stack:
            trim, colors = np.concatenate([trim, stack[0]]), np.concatenate([colors, stack[1]])
            smoke = stack[2] if rng.random() < 0.16 else None
    return wide, trim, colors, smoke
