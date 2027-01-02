"""Farben, Fenster und Türen der Pfarrkirche und der Häuser am Kirchhof, aufgebaut wie LOOKS und FRONTS in landmarks.py.

Nach Ansichten von Hand eingetragen (nur Maße und Farben, keine Bilder). Alles Plastische steht in church.py. Geschätzt sind die Ostseite des
Pfarrhauses, die Westseite der Scheune und die Hofseite des rosa Hauses.
"""
from facades import DOOR, LEAD, LOUVER, LOW, MUNTIN, PLANKS, SMALL, WHITE, row, with_shutters

CHURCH, VESTRY, RECTORY, BARN, PINK = "1671643", "1671962", "1671644", "1671961", "1671642"
BLINDS, WINE, WALNUT, SLATS = (164, 184, 200), (136, 62, 66), (116, 78, 60), (206, 188, 168)

# Je Haus: Putz, Ziegel, Traufbrett
CHURCH_LOOKS = {
    CHURCH: ((247, 242, 228), (178, 88, 68), (200, 196, 182)), VESTRY: ((249, 247, 240), (206, 102, 76), (200, 196, 182)),
    RECTORY: ((248, 244, 234), (192, 96, 72), (200, 190, 170)), BARN: ((236, 190, 172), (150, 88, 70), (92, 74, 64)), PINK: ((248, 200, 180), (182, 90, 70), (236, 226, 212)),
}

AXES_N, AXES_S = (4.2, 9.6, 15.0), (3.6, 9.0, 14.4)  # Fensterachsen am Langhaus, in der mittleren liegt das Portal
TALL, SHORT = (5.1, 1.45, 3.95), (2.42, 1.45, 1.98)  # Unterkante, Breite, Höhe der hohen und der kleinen Fenster
BELL = (20.2, 1.15, 2.1)  # Schallöffnungen
BELLS = {359.4: 3.9, 89: 3.75, 179.3: 3.75, 269: 3.7}  # Blickrichtung: Mitte der Schallöffnung


def nave(axes):
    return [(LEAD, u, *TALL, WHITE) for u in axes] + [(LOW, u, *SHORT, WHITE) for u in (axes[0], axes[2])]


def storeys(us, shutters=BLINDS):
    """Zwei Geschosse des Pfarrhauses."""
    return [item for z in (1.4, 4.6) for item in with_shutters(us, z, 1.05, 1.7, shutters, MUNTIN)]


CHURCH_FRONTS = {
    (CHURCH, 359.5, 18.7): nave(AXES_N), (CHURCH, 177.8, 18.62): nave(AXES_S),
    **{(CHURCH, heading, 7.4): [(LOUVER, u, *BELL, SLATS)] for heading, u in BELLS.items()},
    **{(CHURCH, heading, width): [] for heading, width in ((358.9, 5.04), (89.4, 5.71), (269.4, 3.81), (0.9, 3.35), (178.5, 4.52), (175.8, 2.95))},
    (VESTRY, 268.6): [(DOOR, 1.9, 0.05, 1.0, 2.05, (150, 152, 154))], (VESTRY, 177.5): [(SMALL, 2.3, 1.2, 0.7, 0.8, WHITE)], (VESTRY, 87.5): [],
    # Pfarrhaus: Straßenseite, Garten, Hof mit der Haustür, Osten
    (RECTORY, 272.6): storeys((2.4, 6.2, 10.0)),
    (RECTORY, 183.1): [*storeys((1.8, 4.8, 7.8, 10.8, 16.8, 19.4)), *with_shutters((13.8,), 4.6, 1.05, 1.7, BLINDS, MUNTIN), (DOOR, 13.8, 0.3, 1.2, 2.5, WALNUT)],
    (RECTORY, 2.8): [*storeys((1.8, 4.6, 7.4, 13.4, 16.2, 19.0)), *with_shutters((10.4,), 4.6, 1.05, 1.7, BLINDS, MUNTIN), (DOOR, 10.4, 0.75, 1.2, 2.3, WALNUT)],
    (RECTORY, 92.6): [*storeys((2.4, 5.4)), *with_shutters((9.6,), 4.6, 1.05, 1.7, BLINDS, MUNTIN)],
    # Fachwerkscheune: unten Putz, oben Läden im Fachwerk
    (BARN, 182.1): [(PLANKS, 1.3, 0.05, 1.3, 2.1, WALNUT), (PLANKS, 2.0, 3.0, 1.0, 1.2, WALNUT), (PLANKS, 4.1, 3.0, 1.0, 1.2, WALNUT)],
    (BARN, 2.5): [(PLANKS, 3.0, 3.0, 1.0, 1.2, WALNUT)],
    (BARN, 92.6): [(PLANKS, 3.0, 0.05, 2.4, 2.2, WALNUT), *row(PLANKS, (3.0, 6.5, 10.0), 3.0, 1.0, 1.15, WALNUT), (SMALL, 8.6, 1.2, 0.8, 0.7, WHITE)],
    (BARN, 272.6): [(PLANKS, 9.8, 0.05, 1.1, 2.0, WALNUT), *row(PLANKS, (3.0, 6.5, 10.0), 3.0, 1.0, 1.15, WALNUT)],
    # Das rosa Haus an der Ecke: Giebel zur Scheune, Straßenseite, Giebel im Norden, Hof
    (PINK, 201): [*with_shutters((2.4, 6.8), 1.1, 1.0, 1.35, WINE, MUNTIN), *with_shutters((2.4, 6.8), 3.9, 1.0, 1.35, WINE, MUNTIN), *row(SMALL, (3.7, 5.6), 6.9, 0.75, 0.95)],
    (PINK, 21.1): [*with_shutters((2.4, 6.8), 1.1, 1.0, 1.35, WINE, MUNTIN), *with_shutters((2.4, 6.8), 3.9, 1.0, 1.35, WINE, MUNTIN), *row(SMALL, (3.7, 5.6), 6.9, 0.75, 0.95)],
    (PINK, 291.1): [item for z in (1.1, 3.9) for item in with_shutters((1.9, 4.9, 7.9, 10.9, 13.8), z, 1.0, 1.35, WINE, MUNTIN)],
    (PINK, 110.9, 11.97): [*with_shutters((1.9, 4.6, 10.0), 1.1, 1.0, 1.35, WINE, MUNTIN), (DOOR, 7.3, 0.1, 1.1, 2.15, WINE), *with_shutters((1.9, 4.6, 7.3, 10.0), 3.9, 1.0, 1.35, WINE, MUNTIN)],
}
CHURCH_TRIMS = {RECTORY: ((208, 198, 176), 0.15), PINK: ((190, 184, 176), 0.13)}
CHURCH_PLINTHS = {PINK: (0.5, (190, 168, 158)), BARN: (0.35, (190, 176, 164)), RECTORY: (0.6, (196, 184, 160))}
