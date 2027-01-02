"""Was liegt auf dem Boden? Rasen, Beet oder Belag je Zelle, abgelesen am amtlichen Luftbild.

Rasen und Pflaster trennen sich am Grünanteil auch im Hausschatten sauber. Wo das Luftbild den Boden nicht zeigt
(Baumkronen, Autos und Dachränder, die im Luftbild über den Grundriss hinausragen), entscheidet die Umgebung.
"""
import numpy as np
from scipy import ndimage

from landuse import CODE

GREEN = 0.02  # Grünanteil, ab dem eine Fläche bewachsen ist
MATERIALS = ("asphalt", "concrete", "paving", "brick", "gravel", "paver", "granite", "tar")  # Reihenfolge wie in web/ground.js, dort stehen die Farben. Die letzten drei nur von Hand
ARCHED = 8  # dazugezählt: Das öffentliche Pflaster liegt hier in Segmentbögen (market.py), nur mit Nummern bis 4


def blur_known(values, weight, sigma):
    """Weichgezeichnetes Mittel, in dem jede Zelle nach ihrer Verlässlichkeit zählt."""
    total = ndimage.gaussian_filter(weight.astype(np.float32), sigma)
    return ndimage.gaussian_filter((values * weight).astype(np.float32), sigma) / np.maximum(total, 1e-6)


def drop_specks(mask, area):
    """Entfernt zusammenhängende Flecken unter area Zellen."""
    labels, _ = ndimage.label(mask)
    return mask & (np.bincount(labels.ravel())[labels] >= area)


def read_ground(classes, built, rgb, green, height, res):
    """Liefert (bewachsen, Beet) als Raster für alle bebauten Flächen, Straßen und Plätze.

    rgb, green, height: Luftbild, Grünanteil und Höhe über dem Gelände in derselben Auflösung wie classes.
    """
    is_class = lambda *names: np.isin(classes, [CODE[n] for n in names])
    soft = np.stack([ndimage.gaussian_filter(rgb[..., i], 1.0) for i in range(3)], axis=-1)
    bright = soft.mean(axis=-1)
    warm = (soft[..., 0] - soft[..., 2]) / (soft.sum(axis=-1) + 1)
    # Erde und trockener Rasen sind bräunlich, aber dunkler als warmes Pflaster
    earth = (warm > 0.04) & (green > -0.012) & (bright > 70) & (bright < 162)
    leaf = np.clip((green - np.where(bright < 95, GREEN / 2, GREEN)) / 0.02 + 0.5, 0, 1)  # im Schatten ist Grün blasser
    leaf = np.where(earth, np.maximum(leaf, 0.8), leaf)

    to_house = ndimage.distance_transform_edt(~built) / res
    weight = np.ones(classes.shape, np.float32)
    tall = height > 2.0
    crown = tall & ~built & (ndimage.gaussian_filter(green, res) > GREEN)
    leaf = np.where(crown, np.where(is_class("street", "lane", "square"), 0.5, 0.85), leaf)
    weight[crown] = 0.12
    weight[(height > 0.8) & ~tall & (green < GREEN)] = 0.15  # Autos, Mauern, Stapel
    weight[tall & ~crown] = 0.0  # Dachränder, Schuppen, kahle Bäume
    weight[to_house < 0.9] *= 0.03
    weight[built] = 0.0

    # Wo der Boden nicht zu sehen ist, zählt der weitere Umkreis und zuletzt die nächste bekannte Stelle
    grown, wider = (blur_known(leaf, weight, m * res) > 0.5 for m in (0.5, 1.5))
    seen, known = (ndimage.gaussian_filter(weight, m * res) > least for m, least in ((0.5, 0.04), (1.5, 0.02)))
    near = ndimage.distance_transform_edt(~known, return_indices=True, return_distances=False)
    grown = np.where(seen, grown, wider[tuple(near)])
    gaps = ndimage.binary_closing(np.pad(built, 4), iterations=res)[4:-4, 4:-4]  # Fugen zwischen Häusern
    grown &= ~gaps
    grown = ~drop_specks(~grown & ~built, 6 * res ** 2) & ~built
    grown = drop_specks(grown, 3 * res ** 2)

    bed = blur_known(earth & (green < 0.035) & (bright < 150), weight, 0.7 * res) > 0.55
    bed &= grown & is_class("home", "farmyard", "public", "street", "square") & (to_house > 0.3)
    return grown, drop_specks(ndimage.binary_opening(bed, np.ones((3, 3))), 5 * res ** 2)


def read_materials(yards, rgb, green, height, res):
    """Belag je Zelle als Nummer in MATERIALS. Jeder Hof bekommt genau einen, auch neben dem Hof gilt er weiter.

    yards: befestigte private Flächen ohne Gebäude.
    """
    soft = np.stack([ndimage.gaussian_filter(rgb[..., i], 1.0) for i in range(3)], axis=-1)
    bright = soft.mean(axis=-1)
    warm = (soft[..., 0] - soft[..., 2]) / (soft.sum(axis=-1) + 1)
    brick = (green < -0.012) & (warm > 0.024)
    number = {name: i for i, name in enumerate(MATERIALS)}
    kind = np.select([brick, (bright < 165) & (warm < 0.018), bright < 158, warm < 0.018],
                     [number[k] for k in ("brick", "asphalt", "gravel", "concrete")], number["paving"])
    lit = np.where((bright > 118) & (height < 0.7), 1.0, 0.01)  # im Schatten ist die Farbe unsicher
    # Schmale Verbindungen trennen Höfe: erst schrumpfen, dann nummerieren, dann den Rest dem nächsten Hof zuschlagen
    core = ndimage.distance_transform_edt(np.pad(yards, 1))[1:-1, 1:-1] > 1.4 * res
    core |= yards & ~ndimage.binary_dilation(core, iterations=3 * res)
    whole, _ = ndimage.label(yards)
    large = drop_specks(core, 40 * res ** 2)  # kleine Ecken gehören zum großen Hof daneben
    core = large | (core & ~np.isin(whole, np.unique(whole[large])))
    if not core.any():
        return np.full(yards.shape, number["paving"], np.uint8)
    labels, count = ndimage.label(core)
    near = ndimage.distance_transform_edt(labels == 0, return_indices=True, return_distances=False)
    labels = labels[tuple(near)]
    votes = np.stack([np.bincount(labels[yards], (lit * (kind == k))[yards], count + 1) for k in range(len(MATERIALS))])
    return votes.argmax(axis=0).astype(np.uint8)[labels]
