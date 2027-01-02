"""Nachgebaute Häuser: Weingut Hofmann, der Bahnhof (siehe station.py) und die Gebäude rund um die Minispiele.

Form und Lage kommen wie überall aus LoD2. Farben, Fenster, Türen, Fachwerk, Loggia, Balkon, Zäune und Vordächer sind hier von Hand
nach Ansichten der echten Häuser eingetragen (nur Maße und Farben, keine Bilder). Bei den Hütten am Sportplatz gab es keine
Ansicht vom Boden aus, sie sind nur nach dem Luftbild gestaltet.

Häuser heißen nach den letzten sieben Stellen ihrer LoD2-Kennung, Wände zusätzlich nach ihrer Blickrichtung (Grad, 0 = Nord).
Schauen mehrere Wände in dieselbe Richtung, zählt die breiteste oder die mit der angegebenen Breite.
An einer Wand zählt u in Metern von der linken Ecke (von außen gesehen), z ab dem Gebäudeboden, o nach vorn.
Freie Punkte sind Meter östlich und südlich von ANCHOR, also unabhängig von config.json.
"""
import json
import random

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from church_looks import CHURCH_FRONTS, CHURCH_LOOKS, RECTORY
from facades import (ARCHED, BAND, BLUE, BROWN, DOOR, GARAGE, GATE, GLASS, MUNTIN, NARROW, PLANKS, ROLLER, SHUTTER, SMALL, WHITE, WINDOW, facades_of, row, with_shutters)
from ground import field_from_mask, height_on
from market_looks import MARKET_FRONTS, MARKET_LOOKS
from oberndorfer_looks import OBER_FRONTS, OBER_LOOKS
from surface import MATERIALS
from waldstrasse_looks import WALD_FRONTS, WALD_LOOKS

ANCHOR = np.array([607279.0, 5487048.0])
BOX, ROD, LEAF, RING, ROOF = range(5)  # Formen wie in web/landmarks.js

OX, OAK, DARK, SLATE = (142, 56, 46), (112, 74, 54), (74, 58, 52), (82, 88, 96)
STONE, CONCRETE, STEEL, CREAM = (206, 180, 140), (188, 184, 176), (176, 182, 188), (250, 246, 236)
IVY, HEDGE, ROSE, GERANIUM, VIOLET = (104, 150, 72), (92, 140, 72), (232, 132, 150), (222, 66, 54), (150, 92, 186)
RUST, MAUVE = (164, 90, 52), (184, 142, 134)

REPLACED = ("8204115",)  # Überdachung am Bahnhof, station.py zeichnet sie genauer
NO_CHIMNEY = ("1672097", RECTORY)
# Je Haus: Putz, Ziegel, Traufbrett
LOOKS = {
    # Weingut Hofmann, Oberndorfer Straße 20: Wohnhaus, Scheune mit Vinothek, Garagenbau
    "1644616": ((250, 244, 228), (124, 82, 70), (120, 84, 64)),
    "1644666": ((248, 238, 214), (112, 76, 66), (120, 84, 64)),
    "1672329": ((248, 238, 214), (118, 80, 70), (120, 84, 64)),
    # Bierpong: Kaubenheimer Straße 11, daneben 9, 7, 5 mit Garagen, 8, 10, 12, die große Scheune, die Halle und die Hofscheune
    "1672348": ((224, 216, 200), (150, 80, 66), (92, 104, 98)),
    "1672347": ((206, 218, 228), (182, 96, 74), (232, 222, 204)),
    "1672346": ((250, 240, 214), (108, 80, 74), (124, 88, 68)),
    "1672374": ((214, 208, 220), (124, 86, 74), (142, 70, 54)),
    "1672375": ((184, 186, 188), (216, 72, 54), (200, 62, 48)),
    "1672376": ((214, 216, 178), (112, 88, 82), (112, 84, 70)),
    "1672372": ((250, 232, 176), (150, 98, 82), (110, 78, 60)),
    "1672518": ((240, 198, 112), (158, 96, 78), (124, 88, 68)),
    "1672519": ((244, 238, 224), (132, 92, 80), (124, 88, 68)),
    "1672458": ((248, 246, 240), (186, 66, 58), (236, 230, 218)),
    "1672456": ((214, 176, 134), (196, 92, 66), (124, 88, 68)),
    "1672535": ((214, 208, 220), (150, 146, 142), (142, 70, 54)),
    "1672536": ((214, 208, 220), (150, 146, 142), (142, 70, 54)),
    "1672537": ((214, 208, 220), (150, 146, 142), (142, 70, 54)),
    # Fritz: Waldstraße 30 mit Garagenflügel, 28, Friedhofskirche, 13
    "1671843": ((253, 250, 242), (178, 92, 68), OX),
    "1672255": ((253, 250, 242), (190, 100, 74), OX),
    "1672254": ((250, 246, 236), (190, 98, 74), (128, 72, 56)),
    "1671842": ((236, 196, 122), (166, 80, 66), (206, 198, 186)),
    "1671826": ((252, 236, 178), (206, 90, 66), (240, 234, 220)),
    # Bärlebolzen: Festhalle am Kuhwasen und die Hütten am Sportplatz
    "1672325": ((250, 248, 242), (150, 84, 72), (96, 112, 132)),
    "6333546": ((96, 116, 142), (112, 78, 70), None), "6333551": ((96, 116, 142), (112, 78, 70), None),  # Vordächer
    "1672494": ((166, 120, 84), (124, 80, 68), (240, 234, 220)),
    "1672493": ((178, 130, 92), (164, 84, 68), (124, 88, 68)),
    "0107812": ((244, 236, 218), (118, 80, 70), (250, 248, 242)),
    # Bahnhof, Güterschuppen, das gelbe Haus gegenüber dem Parkplatz
    "1671706": ((210, 232, 194), (190, 92, 70), (166, 174, 172)),
    "1672097": ((246, 224, 160), (186, 82, 72), (124, 88, 68)),
    "1671704": ((248, 222, 150), (176, 84, 68), (240, 234, 220)),
    **MARKET_LOOKS, **WALD_LOOKS, **CHURCH_LOOKS, **OBER_LOOKS,
}


BEIGE, MAROON, GREEN = (255, 238, 216), (128, 56, 48), (62, 104, 74)
# (Haus, Blickrichtung): Öffnungen (Art, Mitte u, Unterkante z, Breite, Höhe, Farbe, optional Tiefe o). Andere Wände behalten die erzeugten.
FRONTS = {
    # Wohnhaus, Hofseite: links die Straße, rechts die Vinothek
    ("1644616", 12): [(BROWN, 2.75, 1.45, 2.3, 1.3, WHITE), (DOOR, 6.2, 0.45, 1.1, 2.15, (150, 98, 64)), (NARROW, 7.9, 1.5, 0.65, 1.2, WHITE),
                      *row(BROWN, (10.7, 13.6), 1.4, 1.3, 1.35), (PLANKS, 16.5, 0.35, 1.05, 2.15, (214, 146, 84)),
                      *row(BROWN, (1.5, 4.25, 7.0, 10.7, 13.65, 16.6), 3.95, 1.2, 1.25)],
    ("1644616", 102): [*row(BROWN, (3.3, 8.9), 1.55, 1.15, 1.35), *row(BROWN, (3.3, 8.9), 4.35, 1.15, 1.35), (BROWN, 6.2, 8.5, 0.95, 1.1, WHITE),
                       *row(SHUTTER, (4.5, 10.1), 1.5, 1.1, 1.45, (206, 124, 70)), *row(SHUTTER, (4.5, 10.1), 4.3, 1.1, 1.45, (206, 124, 70))],
    ("1644666", 102): [(GLASS, 22.3, 0.38, 2.45, 2.75, WHITE, 0.12), (GLASS, 17.35, 0.36, 1.2, 2.2, WHITE), (SMALL, 7, 3.6, 0.8, 0.65, WHITE)],
    ("1672329", 190): [(GARAGE, 1.65, 0.1, 2.1, 2.15, SLATE), (GARAGE, 8.1, -0.05, 4.6, 2.35, SLATE), (PLANKS, 17.6, 0.0, 1.05, 2.1, SLATE),
                       *row(BAND, (5.2, 10.4, 15.4, 20.0, 24.4), 3.0, 2.7, 0.95)],
    ("1672329", 100): [],
    # Kaubenheimer Straße 11: links Rollladenfenster, rechts die Loggia (Rückwand 1,5 m tiefer), dann der Giebel hinter dem Biertisch
    ("1672348", 62): [*row(ROLLER, (2.7,), 1.4, 2.1, 1.4), *row(ROLLER, (2.7,), 4.3, 2.1, 1.4),
                      (DOOR, 6.75, 0.65, 1.0, 2.1, (112, 78, 66), -1.46), (ROLLER, 8.7, 1.4, 1.5, 1.3, WHITE, -1.46),
                      (ROLLER, 7.05, 4.25, 1.3, 1.35, WHITE, -1.46), (NARROW, 8.9, 3.4, 0.95, 2.2, WHITE, -1.46)],
    ("1672348", 152): [*row(ROLLER, (2.5, 7.4), 1.4, 1.5, 1.35, BEIGE), *row(ROLLER, (2.5, 7.4), 4.25, 1.5, 1.35, BEIGE), *row(ROLLER, (3.8, 6.3), 7.1, 1.2, 1.2, BEIGE)],
    ("1672348", 332): [*row(ROLLER, (2.7, 7.6), 1.4, 1.5, 1.35, BEIGE), *row(ROLLER, (2.7, 7.6), 4.25, 1.5, 1.35, BEIGE), (ROLLER, 5.05, 7.1, 1.2, 1.2, BEIGE)],
    ("1672348", 242): [*row(ROLLER, (2.2, 5.1, 8.0), 4.25, 1.4, 1.35, BEIGE), *row(ROLLER, (2.2, 8.0), 1.4, 1.4, 1.35, BEIGE), (DOOR, 5.1, 0.05, 1.0, 2.1, (112, 78, 66))],
    ("1672374", 336): [*row(ROLLER, (4.05,), 1.3, 2.4, 1.35), *row(ROLLER, (4.05,), 4.1, 2.4, 1.35), *row(WINDOW, (3.0, 5.1), 7.0, 0.8, 0.9)],
    ("1672374", 66): [*row(ROLLER, (3.1, 6.3, 9.9), 1.3, 1.5, 1.35), *row(ROLLER, (3.1, 6.3, 9.9), 4.1, 1.5, 1.35)],
    ("1672535", 66): row(GARAGE, (1.75, 4.95), -0.02, 2.6, 2.05, (156, 104, 72)),
    ("1672375", 247): [*with_shutters((2.0, 8.6), 0.95, 1.05, 1.3, MAROON, MUNTIN), (DOOR, 5.3, 0.1, 1.1, 2.15, MAROON)],
    ("1672375", 338): [*with_shutters((3.9,), 0.95, 1.05, 1.3, MAROON, MUNTIN), *with_shutters((3.9,), 3.6, 1.0, 1.2, MAROON, MUNTIN)],
    ("1672376", 247): [*row(BROWN, (2.3, 9.0), 1.0, 1.15, 1.3), (PLANKS, 5.5, 0.1, 1.15, 2.2, MAROON), (NARROW, 6.45, 0.1, 0.55, 2.2, WHITE)],
    ("1672372", 247): [*row(BROWN, (2.5, 8.2), 1.15, 1.2, 1.3), *row(BROWN, (2.5, 5.35, 8.2), 3.55, 1.2, 1.3)],
    ("1672372", 157): [*row(BROWN, (2.0, 5.4), 1.15, 1.1, 1.3), *row(BROWN, (2.0, 5.4), 3.55, 1.1, 1.3), (BROWN, 3.7, 6.2, 0.9, 1.1, WHITE)],
    ("1672518", 247): row(WINDOW, (2.4, 5.6, 8.8, 12.0, 15.2), 1.5, 1.05, 1.35),
    # Waldstraße 30: weißes Erdgeschoss, darüber Fachwerk
    ("1671843", 34): [*row(MUNTIN, (3.0, 7.5), 1.05, 1.3, 1.45), *row(MUNTIN, (3.0, 7.5), 4.2, 1.1, 1.15), (MUNTIN, 5.25, 7.0, 0.72, 0.8, WHITE)],
    ("1671843", 124): row(MUNTIN, (1.8, 10.95), 1.05, 1.1, 1.35),
    ("1671843", 214): [*row(MUNTIN, (2.4, 5.25, 8.1), 1.05, 1.2, 1.4), *row(MUNTIN, (3.7, 6.8), 4.2, 1.1, 1.15)],
    ("1672255", 34): [*row(GARAGE, (1.85, 4.95), 0.05, 2.6, 2.2, OX), (PLANKS, 8.4, 0.1, 1.0, 2.05, (118, 82, 62), -2.16), (DOOR, 11.1, 0.38, 1.05, 2.15, (76, 112, 164))],
    # Waldstraße 28: Tor, Kellertür unter dem Vordach
    ("1672254", 33): [*row(PLANKS, (1.65, 3.2), 0.4, 1.55, 3.9, (122, 80, 60)), (PLANKS, 8.6, 0.25, 1.05, 2.0, (66, 58, 56)), (SMALL, 8.3, 4.1, 0.7, 0.7, WHITE)],
    ("1672254", 299): [(PLANKS, 4.2, 2.7, 1.1, 1.35, (122, 80, 60)), *row(SMALL, (8.4, 13.2), 1.9, 0.75, 0.65)],
    ("1671842", 38): row(ARCHED, (2.0, 5.55, 9.1), 1.9, 1.35, 3.6, (226, 222, 214)),
    ("1671842", 218): row(ARCHED, (2.0, 5.5, 9.0), 2.3, 1.35, 3.4, (226, 222, 214)),
    ("1671826", 226): [*with_shutters((2.1, 5.4), 1.2, 1.1, 1.3, GREEN), *with_shutters((2.6, 5.4), 5.2, 1.0, 1.15, GREEN)],
    ("1671826", 136): [*with_shutters((1.9, 4.9), 1.2, 1.1, 1.3, GREEN), (DOOR, 7.3, 0.15, 1.05, 2.1, (62, 104, 74)), *with_shutters((11.2,), 1.2, 1.1, 1.3, GREEN)],
    # Festhalle: Halle und Seitenbau
    ("1672325", 326, 15.6): [*row(BLUE, (1.7, 3.5, 5.3, 7.1), 0.75, 0.95, 2.1), *row(BLUE, (9.4, 12.6), 4.7, 1.35, 1.4), (BLUE, 11.0, 4.7, 0.75, 1.4, WHITE)],
    ("1672325", 326, 7.8): [*row(BLUE, (1.6, 3.6, 5.6), 0.75, 0.95, 2.1)],
    ("1672325", 326, 3.6): [(GLASS, 1.8, 0.3, 1.9, 2.4, WHITE)],
    ("1672325", 326, 17): [],
    ("1672325", 236): row(BLUE, tuple(np.arange(2.2, 27, 2.95)), 1.0, 1.5, 2.3),
    ("1672325", 146): [*row(BLUE, (4.4, 8.5, 12.6), 4.7, 1.5, 1.5)],
    ("1672325", 146, 8.33): row(BLUE, (1.7, 4.15, 6.6), 1.15, 1.3, 1.6),
    ("1672325", 146, 6.22): [*row(BLUE, (1.05, 5.15), 1.15, 0.75, 1.6), (GLASS, 3.1, 0.3, 1.9, 2.3, WHITE)],
    ("1672325", 146, 8.65): row(BLUE, (1.9, 4.4, 6.9), 1.15, 1.3, 1.6),
    ("1672325", 236, 5.38): row(BLUE, (1.6, 3.8), 1.15, 1.3, 1.6),
    ("1672325", 236, 7.99): row(BLUE, (1.5, 4.0, 6.5), 1.15, 1.3, 1.6),
    ("1672325", 236, 2.12): [], ("1672325", 56, 2.12): [],
    ("1672325", 56): [*row(BLUE, tuple(np.arange(2.6, 40, 4.0)), 1.0, 1.3, 1.6), *row(DOOR, (12.6, 28.6), 0.12, 1.15, 2.2, (74, 110, 168))],
    ("1672494", 60): [], ("1672494", 330): [(PLANKS, 3.0, 0.0, 1.0, 2.05, (110, 146, 104))],
    ("1672494", 240): [(PLANKS, 2.2, 0.0, 1.0, 2.05, (110, 146, 104)), *row(BROWN, (5.2, 8.4), 1.1, 1.2, 1.0)],
    ("1672493", 125): [(PLANKS, 6.6, 0.3, 1.0, 2.05, (110, 146, 104))], ("1672493", 305): [*row(BROWN, (2.4, 5.7), 1.2, 1.3, 0.9)],
    ("0107812", 166): [*row(GARAGE, (2.4, 5.6), 0.1, 2.7, 2.3, (110, 146, 104)), (PLANKS, 8.9, 0.1, 1.0, 2.05, (110, 146, 104))],
    ("0107812", 256): [(BROWN, 2.8, 1.2, 1.2, 1.0, WHITE)],
    # Bahnhof: Giebel zum Bahnsteigende, Gleisseite mit Türen unter dem Vordach, dann der Anbau
    ("1671706", 222): [*row(MUNTIN, (3.25, 7.25), 1.45, 1.05, 1.9), *row(MUNTIN, (3.25, 7.25), 5.55, 1.02, 1.75)],
    ("1671706", 42.6): [*row(MUNTIN, (3.25, 7.25), 1.45, 1.05, 1.9), *row(MUNTIN, (3.25, 7.25), 5.55, 1.02, 1.75)],
    ("1671706", 132.5): [*row(DOOR, (2.05, 9.05), 0.15, 1.25, 2.6, (126, 140, 92)), *row(MUNTIN, (5.55,), 1.45, 1.05, 1.9), *row(MUNTIN, (2.05, 5.55, 9.05), 5.55, 1.02, 1.75)],
    ("1671706", 312.7): row(MUNTIN, (2.05, 5.55, 9.05), 5.55, 1.02, 1.75),
    ("1671706", 319.3, 28.4): [*row(WINDOW, (3.2, 6.4, 9.6, 15.6, 18.8, 22.0, 25.2), 1.05, 1.5, 1.4), (DOOR, 12.6, 0.1, 1.2, 2.3, (126, 140, 92))],
    ("1671706", 309, 8.13): row(WINDOW, (2.4, 5.7), 1.05, 1.5, 1.4),
    ("1671706", 219, 8.32): row(WINDOW, (2.4, 5.9), 1.05, 1.5, 1.4),
    ("1671706", 139.4, 9.63): row(GLASS, (2.0, 4.8, 7.6), 0.15, 2.2, 2.4),
    ("1671706", 139.4, 6.89): row(GLASS, (2.0, 4.9), 0.15, 2.2, 2.4),
    ("1671706", 128.8, 8.16): row(WINDOW, (2.3, 5.8), 1.05, 1.4, 1.4),
    # Güterschuppen: Gleisseite, Straße mit Ladetoren, Giebel (am nordöstlichen die Toiletten)
    ("1672097", 132.9): [*row(MUNTIN, (2.43, 10.94, 19.44, 27.95), 1.55, 1.7, 1.45), *row(GATE, (6.68, 15.19, 23.7), 0.72, 2.6, 2.55, (150, 104, 72))],
    ("1672097", 312.9): [*row(GATE, (5.5, 20.75, 23.65), 1.0, 2.3, 2.6, (150, 104, 72)), *row(MUNTIN, (1.5, 10.1, 12.9, 15.7, 28.4), 1.85, 1.0, 1.5)],
    ("1672097", 223.2): row(MUNTIN, (2.2, 5.76), 1.75, 1.0, 1.5),
    ("1672097", 42.8): [*row(DOOR, (1.7, 3.6), 0.1, 1.0, 2.15, (150, 158, 150)), *row(MUNTIN, (6.1,), 1.75, 1.0, 1.5)],
    **MARKET_FRONTS, **WALD_FRONTS, **CHURCH_FRONTS, **OBER_FRONTS,
}
# Löcher in Wänden: u von bis, z von bis
HOLES = {("1672348", 62): (5.95, 9.95, 0.1, 6.15), ("1672255", 34): (6.95, 9.75, 0.06, 2.6)}
WEST_YARD = [(-257.4, 141.5), (-254.8, 129.9), (-228.2, 135), (-229.3, 140), (-232.4, 143.4), (-233.4, 148.5), (-236.4, 155), (-238.3, 157.2), (-241.2, 156.8), (-239, 145.2)]
FORECOURT = [(254.2, 250.2), (264.6, 257.4), (270, 249.2), (257.6, 240.6), (254.6, 245.6)]  # Vorplatz Waldstraße 30
CLEARED = [WEST_YARD, [(-88.6, -375.5), (-93, -384.5), (-96.5, -392.5), (-108, -392), (-104, -380), (-92, -377)], FORECOURT]  # hier nichts Erfundenes, auch keine Büsche
PLANTS, FIXED = ("bush", "hedge"), ("lamp", "rock", "net", "railing", "mast")  # FIXED bleibt überall stehen
LOOSE = ("bench", "bin", "planter", "pot", "flowers", "bed", "parasol", "gnome", "laundry", "woodpile", "swing", "slide", "sandbox", "rock", "lamp", "townsign")  # weicht einem Stamm
TRELLIS = [(-80, -359.5), (-76, -358.5), (-71.5, -339.5), (-74.5, -339)]  # vor Haus 7 ein Jägerzaun statt des erfundenen Lattenzauns
HALL_FRONT = [(282.8, -136.4), (289, -141.2), (293.2, -147), (297, -147.4), (301, -144.2), (298.6, -141.6), (296.4, -142.4), (291.4, -139.4), (287.6, -137.2)]  # Vorplatz der Festhalle
PAVED = [([*WEST_YARD[:5], (-239, 145.2)], "paving"), (FORECOURT, "granite"), (HALL_FRONT, "paving")]  # im Luftbild von Bäumen und Schatten verdeckt


def angle_of(heading):
    return np.array([np.sin(np.radians(heading)), np.cos(np.radians(heading))])


def front_of(house, heading, width=99):
    """Wand eines Hauses in dieser Blickrichtung, deren Breite am besten passt."""
    walls = [f for f in house["fronts"] if f.normal @ angle_of(heading) > 0.997]
    return min(walls, key=lambda f: abs(f.width - width)) if walls else None


def carve(name, walls):
    """Schneidet die Löcher aus HOLES in die Wandflächen, gezeichnet wird dann die Nische dahinter aus einzelnen Teilen."""
    for (house, heading), (u0, u1, z0, z1) in HOLES.items():
        if house != name:
            continue
        floor = min(rings[0][:, 2].min() for rings in walls)
        front = front_of({"fronts": list(facades_of(walls))}, heading)
        for i, rings in enumerate(walls):
            if abs((rings[0][:, :2] @ front.normal).mean() - front.offset) < 0.1 and np.ptp(rings[0][:, :2] @ front.right) > u1:
                hole = [(*front.point(front.u0 + u), floor + z) for u, z in ((u0, z0), (u0, z1), (u1, z1), (u1, z0))]
                walls = [*walls[:i], [*rings, np.array(hole)], *walls[i + 1:]]
    return walls


def marked(houses):
    """Die beschriebenen Häuser, soweit sie in diesen Daten vorkommen: in der Testwelt und anderswo keines."""
    found = {}
    for number, h in enumerate(houses):
        if h["id"] in LOOKS:
            found[h["id"]] = {**h, "number": number, "fronts": [f for f in facades_of(h["walls"]) if f.width > 1], "floor": float(h["ground"][:, 2].min())}
    return found


def remodel(openings, owner, houses):
    """Ersetzt an den beschriebenen Wänden die erzeugten Fenster und Türen (Zeilen wie in build_facades) durch die echten."""
    keep, rows = np.ones(len(openings), bool), []
    for name, house in marked(houses).items():
        for (key, *which), items in FRONTS.items():
            front = front_of(house, *which) if key == name else None
            if front is None:
                continue
            normal = np.column_stack([np.sin(openings[:, 3]), -np.cos(openings[:, 3])])
            along = openings[:, :2] @ front.right - front.u0
            keep &= ~((owner == house["number"]) & (normal @ front.normal > 0.997) & (np.abs(openings[:, :2] @ front.normal - front.offset) < 0.4) & (along > 0) & (along < front.width))
            for art, u, z, w, h, color, *out in items:
                e, n = front.point(front.u0 + u, front.bulge(front.u0 + u, w) + (out[0] if out else 0))
                rows.append([e, n, house["floor"] + z + h / 2, np.arctan2(front.normal[0], -front.normal[1]), w, h, art, *color])
    return np.concatenate([openings[keep], np.array(rows, float).reshape(-1, 10)])


class Kit:
    """Sammelt Teile (Form, Mitte, Drehung, Neigung in der Ansicht, Breite, Höhe, Tiefe, Farbe), Schilder und Hindernisse."""

    def __init__(self, w):
        self.surface, self.bbox, self.houses = w["surface"], w["bbox"], marked(w["town"]["houses"])
        self.site = w["site"]
        self.parts, self.signs, self.solids, self.random = [], [], [], random.Random(20)
        self.decks = []  # Dreiecke (Ost, Nord, Höhe), auf denen man läuft: Steg und Bahnsteig

    def soil(self, x, z):
        return float(height_on(self.surface, self.bbox, ANCHOR[0] + x, ANCHOR[1] - z))

    def put(self, shape, x, y, z, size, color, turn=0.0, roll=0.0, jitter=0.0):
        k = 1 + self.random.uniform(-jitter, jitter)
        r, g, b = (min(255, max(0, int(c * k))) for c in color)
        self.parts.append([shape, x, y, z, turn, roll, *size, r * 65536 + g * 256 + b])

    def bar(self, p, q, low, high, thick, color, jitter=0.0, shape=BOX):
        """Balken oder Wandstück zwischen zwei Punkten, folgt dem Gelände. low, high: Höhe über dem Boden."""
        (x0, z0), (x1, z1) = p, q
        a, b = self.soil(x0, z0), self.soil(x1, z1)
        long = float(np.hypot(x1 - x0, z1 - z0))
        self.put(shape, (x0 + x1) / 2, (a + b + low + high) / 2, (z0 + z1) / 2, (np.hypot(long, b - a), high - low, thick), color,
                 float(np.arctan2(z0 - z1, x1 - x0)), float(np.arctan2(b - a, long)), jitter)

    def block(self, x, z, size, color, turn=0.0, low=0.0, shape=BOX, jitter=0.0):
        self.put(shape, x, self.soil(x, z) + low + size[1] / 2, z, size, color, turn, 0.0, jitter)

    def bush(self, x, z, size, color, low=0.0, bloom=None, high=0.9):
        if size < 0.68:
            self.put(LEAF, x, self.soil(x, z) + low + size * high * 0.45, z, (size, size * high, size), color, self.random.uniform(0, 6), jitter=0.08)
        else:
            self.crown(x, low + size * high * 0.45, z, size, color, high)
        for _ in range(int(size * 9) if bloom else 0):
            a, r = self.random.uniform(0, 6.28), size * self.random.uniform(0.15, 0.46)
            self.put(LEAF, x + np.cos(a) * r, self.soil(x, z) + low + size * high * self.random.uniform(0.6, 0.95), z + np.sin(a) * r, (0.13,) * 3, bloom, a)

    def crown(self, x, y, z, size, color, high=1.0):
        """Runde Krone aus mehreren Ballen, y ist die Mitte in Metern über dem Boden."""
        for dx, dy, dz, s in ((0, 0.05, 0, 0.8), (0.24, -0.1, 0.14, 0.6), (-0.26, -0.06, 0.12, 0.58), (0.02, -0.08, -0.26, 0.6), (-0.06, 0.24, 0.04, 0.55)):
            self.put(LEAF, x + dx * size, self.soil(x, z) + y + dy * size * high, z + dz * size, (s * size, s * size * high, s * size), color, dx * 9, jitter=0.1)

    def solid(self, p, q, radius=0.15):
        count = max(1, int(np.ceil(np.hypot(q[0] - p[0], q[1] - p[1]) / 0.35)))
        self.solids += [[p[0] + (q[0] - p[0]) * i / count, p[1] + (q[1] - p[1]) * i / count, radius] for i in range(count + 1)]

    def fence(self, points, color, high=1.0, plinth=0.0, post=None, gap=0.15, wide=0.085):
        """Lattenzaun, auf Wunsch auf einem Betonsockel und mit andersfarbigen Pfosten."""
        for p, q in zip(points, points[1:]):
            p, q = np.array(p, float), np.array(q, float)
            count = max(1, round(np.linalg.norm(q - p) / 2.2))
            for i in range(count):
                a, b = p + (q - p) * i / count, p + (q - p) * (i + 1) / count
                if plinth:
                    self.bar(a, b, -0.3, plinth, 0.2, CONCRETE, 0.03)
                for z in (plinth + 0.2, high - 0.22):
                    self.bar(a, b, z, z + 0.08, 0.04, color)
                self.block(*a, (0.1, high + 0.05, 0.1), post or color, low=0)
                boards = max(1, round(np.linalg.norm(b - a) / gap))
                turn = float(np.arctan2(a[1] - b[1], b[0] - a[0]))
                out = np.array([np.sin(turn), np.cos(turn)]) * 0.035
                for k in range(boards):
                    self.block(*(a + (b - a) * (k + 0.5) / boards + out), (wide, high - plinth - 0.08, 0.022), color, turn, plinth + 0.08, jitter=0.06)
            self.block(*q, (0.1, high + 0.05, 0.1), post or color)
            self.solid(p, q)

    def stones(self, points, high, thick=0.35, color=STONE, solid=True):
        """Mauer aus hellen Natursteinen in versetzten Lagen."""
        rows = max(1, round(high / 0.24))
        for p, q in zip(points, points[1:]):
            p, q = np.array(p, float), np.array(q, float)
            long = np.linalg.norm(q - p)
            for r in range(rows):
                edges = np.clip(np.arange(-0.25 * (r % 2), long + 0.5, 0.52) + np.array([self.random.uniform(-0.08, 0.08) for _ in np.arange(-0.25 * (r % 2), long + 0.5, 0.52)]), 0, long)
                for a, b in zip(edges, edges[1:]):
                    if b - a > 0.05:
                        t = thick * self.random.uniform(0.86, 1.05)
                        self.bar(p + (q - p) * a / long, p + (q - p) * (b - 0.02) / long, r * high / rows - (0.3 if r == 0 else 0), (r + 1) * high / rows - 0.015, t, color, 0.09)
            if solid:
                self.solid(p, q, 0.2)

    def wall(self, name, *which):
        return Wall(self, self.houses[name], front_of(self.houses[name], *which))


class Wall:
    """Teile an einer Hauswand: u von links nach rechts, z ab Gebäudeboden, o nach vorn."""

    def __init__(self, kit, house, front):
        self.kit, self.floor, self.front, self.width = kit, house["floor"], front, front.width
        self.turn = float(np.arctan2(front.normal[0], -front.normal[1]))

    def at(self, u, o=0.0):
        e, n = self.front.point(self.front.u0 + u, o)
        return e - ANCHOR[0], ANCHOR[1] - n

    def top(self, u):
        return self.front.top(self.front.u0 + u) - self.floor

    def soil(self, u, o=0.5):
        return self.kit.soil(*self.at(u, o)) - self.floor

    def box(self, u0, u1, z0, z1, o0, o1, color, jitter=0.0):
        x, z = self.at((u0 + u1) / 2, (o0 + o1) / 2)
        self.kit.put(BOX, x, self.floor + (z0 + z1) / 2, z, (u1 - u0, z1 - z0, o1 - o0), color, self.turn, jitter=jitter)

    def beam(self, u0, z0, u1, z1, wide, color, o0=0.0, o1=0.045):
        x, z = self.at((u0 + u1) / 2, (o0 + o1) / 2)
        self.kit.put(BOX, x, self.floor + (z0 + z1) / 2, z, (np.hypot(u1 - u0, z1 - z0), wide, o1 - o0), color, self.turn, float(np.arctan2(z1 - z0, u1 - u0)))

    def slab(self, u0, u1, back, front, thick, color):
        """Schräge Platte, back und front: (o, z) an der Wand und vorn."""
        (o0, z0), (o1, z1) = back, front
        x, z = self.at((u0 + u1) / 2, (o0 + o1) / 2)
        self.kit.put(BOX, x, self.floor + (z0 + z1) / 2, z, (np.hypot(o1 - o0, z1 - z0), thick, u1 - u0), color, self.turn - np.pi / 2, float(np.arctan2(z1 - z0, o1 - o0)))

    def rod(self, u, o, z0, z1, thick, color):
        x, z = self.at(u, o)
        self.kit.put(ROD, x, self.floor + (z0 + z1) / 2, z, (thick, z1 - z0, thick), color)

    def cross(self, u0, u1, z0, z1, color, wide=0.13):
        self.beam(u0, z0, u1, z1, wide, color)
        self.beam(u0, z1, u1, z0, wide, color, 0.0, 0.04)

    def leaf(self, u, z, o, size, color):
        x, y = self.at(u, o)
        self.kit.put(LEAF, x, self.floor + z, y, size, color, self.turn, self.kit.random.uniform(-0.3, 0.3), 0.1)

    def vine(self, u0, u1, z0, z1, color=IVY, size=0.55, dense=1.0):
        """Kletterpflanze, die die Fläche bedeckt. Gleichmäßig verteilt, damit keine Lücken bleiben."""
        rnd, step = self.kit.random, size * 0.62 / dense
        for u in np.arange(u0 + step / 2, u1 + step / 2, step):
            for z in np.arange(z0 + step / 2, z1 + step / 2, step):
                if rnd.random() < 0.9:
                    s = size * rnd.uniform(0.7, 1.25)
                    self.leaf(u + rnd.uniform(-0.4, 0.4) * step, z + rnd.uniform(-0.45, 0.45) * step, 0.06, (s, s * 0.8, rnd.uniform(0.2, 0.36)), color)

    def flowers(self, u, z, wide, bloom, o=0.14, box=OAK):
        """Blumenkasten unter einem Fenster, z ist die Fensterunterkante."""
        rnd = self.kit.random
        self.box(u - wide / 2, u + wide / 2, z - 0.2, z - 0.02, o - 0.1, o + 0.1, box)
        for i in range(round(wide / 0.17)):
            v = u - wide / 2 + (i + 0.5) * 0.17
            self.leaf(v, z + 0.03, o + 0.02, (0.24, 0.2, 0.26), HEDGE)
            for _ in range(2):
                self.leaf(v + rnd.uniform(-0.07, 0.07), z + rnd.uniform(-0.14, 0.14), o + rnd.uniform(0.08, 0.15), (0.12, 0.11, 0.12), bloom)

    def surround(self, u, z, w, h, color=CREAM, wide=0.14):
        """Fasche um eine Öffnung."""
        self.box(u - w / 2 - wide, u + w / 2 + wide, z - wide, z + h + wide, 0, 0.025, color)

    def bed(self, u0, u1, depth, bloom, size=0.7, curb=CONCRETE, gap=0.62, near=0.08):
        """Beet an der Wand mit Sträuchern in den genannten Blütenfarben."""
        kit, a, b = self.kit, self.at(u0, near + depth / 2), self.at(u1, near + depth / 2)
        kit.bar(a, b, -0.2, 0.09, depth, (122, 92, 70))
        kit.bar(self.at(u0, near + depth), self.at(u1, near + depth), -0.2, 0.15, 0.1, curb)
        for i in range(max(1, round((u1 - u0 - 0.3) / gap))):
            u = u0 + 0.35 + i * gap
            kit.bush(*self.at(u, near + depth * kit.random.uniform(0.35, 0.6)), size * kit.random.uniform(0.8, 1.2), HEDGE, 0.05, bloom[i % len(bloom)])
        kit.solid(self.at(u0 + 0.2, near + depth - 0.1), self.at(u1 - 0.2, near + depth - 0.1), 0.12)

    def niche(self, depth, color, ceiling, floor_color, floor=None):
        """Kleidet das Loch dieser Wand aus."""
        u0, u1, z0, z1 = HOLES[next(k for k in HOLES if self.kit.houses[k[0]]["floor"] == self.floor and angle_of(k[1]) @ self.front.normal > 0.997)]
        floor = z0 if floor is None else floor
        self.box(u0 - 0.1, u1 + 0.1, z0 - 0.1, z1 + 0.1, -depth - 0.1, -depth, color)
        self.box(u0 - 0.1, u0, z0 - 0.1, z1 + 0.1, -depth, -0.002, color)
        self.box(u1, u1 + 0.1, z0 - 0.1, z1 + 0.1, -depth, -0.002, color)
        self.box(u0 - 0.1, u1 + 0.1, z1, z1 + 0.1, -depth, -0.002, ceiling)
        self.box(u0, u1, z0 - 0.1, floor, -depth, -0.004, floor_color)

    def steps(self, u, wide, z, count, o=0.0, color=CONCRETE):
        """Stufen vor einer Tür, die oberste endet bei z."""
        low = self.soil(u) - 0.2
        for i in range(count):
            self.box(u - wide / 2, u + wide / 2, low, z - i * (z - self.soil(u)) / count, o, o + 0.32 * (i + 1) + 0.12, color, 0.03)

    def quoins(self, color, left=True, right=True):
        """Ecksteine, abwechselnd lang und kurz."""
        for side, on in ((0, left), (1, right)):
            for i, z in enumerate(np.arange(0.1, self.top(0.1 if side == 0 else self.width - 0.1) - 0.3, 0.46) if on else []):
                w = 0.62 if i % 2 else 0.4
                self.box(0 if side == 0 else self.width - w, w if side == 0 else self.width, z, z + 0.43, 0, 0.035, color, 0.06)

    def sign(self, kind, text, u, z, w, h, o=0.03):
        x, y = self.at(u, o)
        self.kit.signs.append([kind, text, x, self.floor + z + h / 2, y, self.turn, w, h])


def winery(k):
    """Weingut Hofmann: Hof mit Vinothek, Einfahrt mit Zaun, Pfeilern und Fahnen."""
    yard, gable, barn, garage = k.wall("1644616", 12), k.wall("1644616", 102), k.wall("1644666", 102), k.wall("1672329", 190)
    slats = (172, 92, 62)
    for u0, u1 in ((2.25, 3.5), (5.0, 6.25), (7.75, 9.95), (11.45, 12.9), (14.4, 15.85)):  # Holzfelder zwischen den oberen Fenstern
        for i in range(9):
            yard.box(u0, u1, 3.85 + i * 0.165, 3.98 + i * 0.165, 0, 0.05, slats, 0.05)
    yard.box(0, yard.width, 5.42, 5.56, 0, 0.05, (228, 196, 138))
    for u in np.arange(0.4, yard.width, 0.8):
        yard.box(u - 0.06, u + 0.06, 5.52, 5.68, 0, 0.34, OAK)
    for u in (1.5, 4.25, 7.0, 10.7, 13.65, 16.6):
        yard.flowers(u, 3.95, 1.15, VIOLET)
    for u in (10.7, 13.6):
        yard.flowers(u, 1.4, 1.25, VIOLET)
    for u, w in ((2.75, 2.5), (13.6, 1.5)):  # Markisen
        yard.slab(u - w / 2, u + w / 2, (0.02, 3.12), (0.75, 2.72), 0.04, (92, 84, 84))
    yard.surround(6.2, 0.45, 1.1, 2.15, (226, 214, 192), 0.16)
    yard.steps(6.2, 1.7, 0.45, 2)
    yard.steps(16.5, 1.5, 0.35, 2)
    yard.box(5.05, 5.2, 2.0, 2.32, 0.02, 0.2, DARK)  # Wandlaterne
    yard.box(5.0, 5.25, 2.32, 2.36, 0, 0.25, DARK)
    for i in range(2):  # Kübel neben den Türen
        k.block(*yard.at(5.0 + i * 2.45, 0.45), (0.42, 0.45, 0.42), (196, 116, 80), yard.turn)
        k.bush(*yard.at(5.0 + i * 2.45, 0.45), 0.6, HEDGE, 0.42, VIOLET)
    # Straßengiebel mit Ausleger, davor Sträucher und ein runder Ahorn
    gable.beam(0.12, 5.25, 0.12, 5.3, 0.05, DARK, 0, 1.25)
    gable.beam(0.12, 4.75, 0.12, 4.8, 0.04, DARK, 0, 0.7)
    x, z = gable.at(0.12, 0.72)
    for flip in (0, np.pi):
        k.signs.append(["shield", "Weingut|Hofmann", x + 0.02 * np.cos(flip + gable.turn - np.pi / 2), gable.floor + 4.72, z, gable.turn - np.pi / 2 + flip, 0.95, 0.72])
    for u, s in ((0.8, 1.2), (2.0, 1.4), (5.2, 1.3), (6.4, 1.5), (7.6, 1.2), (11.6, 1.2)):
        k.bush(*gable.at(u, 0.95), s, HEDGE)
    k.put(ROD, -235.3, k.soil(-235.3, 147) + 0.8, 147.0, (0.16, 1.7, 0.16), (122, 96, 78))
    k.crown(-235.3, 2.35, 147.0, 1.9, (150, 74, 66))
    k.solids.append([-235.3, 147.0, 0.2])

    # Vinothek: vorspringender Rahmen, Glastür, Buchstaben, Weinlaub
    for u0, u1 in ((20.7, 21.05), (23.55, 23.9)):
        barn.box(u0, u1, 0.2, 3.25, 0, 0.85, STEEL)
    barn.box(20.7, 23.9, 3.2, 3.62, 0, 0.85, STEEL)
    barn.box(21.05, 23.55, 0.1, 0.42, -0.02, 0.9, CONCRETE)
    barn.sign("letters", "VINOTHEK", 22.3, 3.78, 3.1, 0.52, 0.05)
    barn.vine(19.4, 25.9, 4.55, 5.3, IVY, 0.5)
    barn.vine(24.6, 26.0, 0.4, 4.6, (92, 138, 74), 0.5)
    barn.box(14.12, 15.7, 2.95, 5.9, 0, 1.25, (150, 146, 140))  # verbretterter Übergang zum Wohnhaus
    for u in np.arange(14.2, 15.7, 0.2):
        barn.box(u, u + 0.03, 2.95, 5.9, 1.25, 1.27, (112, 108, 104))
    for u in (19.6, 25.0):
        k.block(*barn.at(u, 0.75), (0.5, 0.6, 0.5), SLATE, barn.turn)
        k.bush(*barn.at(u, 0.75), 0.75, (120, 160, 100), 0.55, (246, 226, 232))
        k.solids.append([*barn.at(u, 0.75), 0.3])
    k.solids += [[*barn.at(u, 0.5), 0.25] for u in (20.85, 23.75)]

    # Garagenbau: Weinranke unter der Traufe, Zypresse, Kübel
    garage.vine(0.3, 26.6, 4.0, 4.3, IVY, 0.42)
    for u in (0.3, 3.35, 13.0, 26.4):
        garage.vine(u - 0.12, u + 0.12, 0.2, 4.2, IVY, 0.38)
    x, z = garage.at(13.9, 0.75)  # Zypresse
    for low, high, wide in ((0.1, 2.2, 0.8), (1.2, 3.1, 0.72), (2.2, 4.0, 0.5)):
        k.put(LEAF, x, k.soil(x, z) + (low + high) / 2, z, (wide, high - low, wide), (78, 116, 70), low)
    k.solids.append([x, z, 0.4])
    for u, s, bloom in ((3.5, 0.7, None), (11.6, 0.75, VIOLET), (12.7, 0.6, None), (15.6, 0.7, None), (19.2, 0.85, (250, 214, 222)), (21.4, 0.8, VIOLET), (23.6, 0.7, None)):
        spot = garage.at(u, 0.55)
        k.block(*spot, (0.45, 0.42, 0.45), (196, 116, 80) if bloom else SLATE, garage.turn)
        k.bush(*spot, s, HEDGE, 0.38, bloom)
        k.solids.append([*spot, 0.28])

    # Im Hof: rostiger Stahlring, Hochbeet mit Kugelbäumchen, Sitzplatz, hoher Kübel
    x, z = garage.at(4.4, 1.0)
    k.put(RING, x, k.soil(x, z) + 0.78, z, (1.5, 1.5, 1.6), RUST, garage.turn + 0.3)
    k.solids.append([x, z, 0.6])
    a, b = np.array(barn.at(16.6, 3.0)), np.array(barn.at(19.2, 3.0))
    side = np.array(barn.at(16.6, 4.1)) - a
    k.stones([a, b, b + side, a + side, a], 0.62, 0.3)
    k.bar(a + side / 2, b + side / 2, 0, 0.55, 0.9, (122, 92, 70))
    for t in (0.2, 0.55, 0.85):
        x, z = a + side / 2 + (b - a) * t
        k.put(ROD, x, k.soil(x, z) + 1.0, z, (0.08, 1.1, 0.08), OAK)
        k.crown(x, 1.8, z, 0.85, HEDGE)
        k.bush(x + 0.25, z + 0.1, 0.4, HEDGE, 0.5, VIOLET)
    lime = (188, 200, 84)
    for u, o, turn in ((14.9, 5.2, 0), (17.6, 5.6, np.pi)):  # Palettensofas mit gelbgrünen Polstern
        x, z = barn.at(u + 0.6, o + 0.9)
        t = barn.turn + turn
        k.block(x, z, (1.7, 0.28, 0.8), (186, 146, 104), t)
        k.block(x, z, (1.6, 0.16, 0.72), lime, t, 0.28)
        k.block(x - np.sin(t) * 0.36, z - np.cos(t) * 0.36, (1.6, 0.42, 0.14), lime, t, 0.42)
        k.solids += [[x + np.cos(t) * s, z - np.sin(t) * s, 0.42] for s in (-0.5, 0, 0.5)]
    x, z = barn.at(16.85, 6.35)
    k.block(x, z, (0.7, 0.36, 0.7), (186, 146, 104), barn.turn)
    k.solids.append([x, z, 0.4])
    x, z = barn.at(19.9, 8.6)
    k.block(x, z, (0.6, 1.0, 0.6), DARK, barn.turn)
    k.bush(x, z, 0.95, (120, 160, 100), 0.95)
    k.solids.append([x, z, 0.36])

    # Straßenseite: Pfeiler, Lattenzaun auf Sockel, Banner, Fahnen
    for x, z in ((-233.4, 143.9), (-230.3, 139.1)):
        for i in range(6):
            k.block(x, z, (0.5, 0.24, 0.5), STONE, -0.25, i * 0.25, jitter=0.08)
        k.block(x, z, (0.62, 0.09, 0.62), CONCRETE, -0.25, 1.5)
        k.solids.append([x, z, 0.36])
    grey = (146, 160, 170)
    k.fence([(-233.5, 144.3), (-233.2, 146.6), (-233.5, 149.0), (-235.0, 152.0), (-237.0, 155.0)], grey, 1.15, 0.35)
    k.fence([(-230.0, 138.9), (-227.6, 137.4), (-224.6, 136.9)], grey, 1.1, 0.35)
    k.fence([(-224.6, 136.9), (-222.6, 135.6), (-221.0, 133.4)], grey, 1.2, 0.35)
    a, b = np.array([-233.75, 149.6]), np.array([-235.2, 152.5])
    turn, m = float(np.arctan2(a[1] - b[1], b[0] - a[0])) + np.pi, (a + b) / 2 + (0.35, -0.12)
    k.signs.append(["banner", "Weingut|Hofmann", m[0], k.soil(*m) + 0.95, m[1], turn, 2.6, 0.95])
    for x, z in ((-236.0, 148.6), (-236.9, 151.6)):
        k.put(ROD, x, k.soil(x, z) + 3.2, z, (0.09, 6.5, 0.09), CREAM)
        cos, sin = np.cos(1.06), np.sin(1.06)  # die Fahnen hängen längs zur Straße
        for high, size, color, roll in ((5.0, (0.95, 2.5, 0.03), (44, 84, 150), 0), (4.4, (0.96, 0.26, 0.036), (196, 208, 84), 0.22)):
            k.put(BOX, x + cos * 0.53, k.soil(x, z) + high, z - sin * 0.53, size, color, 1.06, roll)
        k.solids.append([x, z, 0.12])


def pong_corner(k):
    """Kaubenheimer Straße rund um Hausnummer 11."""
    front, gable = k.wall("1672348", 62), k.wall("1672348", 152)
    u0, u1, _, z1 = HOLES[("1672348", 62)]
    # Loggia über zwei Stockwerke, oben Holzbalkon mit Geranien, unten Eingang mit Stufen
    front.niche(1.5, MAUVE, (150, 108, 78), CONCRETE, 0.62)
    front.box(u0, u1, 3.12, 3.38, -1.5, 0.02, (206, 196, 180))
    for u in np.arange(u0 + 0.02, u1 - 0.1, 0.152):
        front.box(u, u + 0.135, 3.32, 4.3, -0.03, 0.02, (104, 68, 50), 0.12)
    front.box(u0, u1, 4.28, 4.38, -0.09, 0.06, (92, 60, 46))
    for u in np.arange(u0 + 0.55, u1, 0.98):
        front.flowers(u, 4.32, 0.95, GERANIUM, 0.16)
    green = (104, 120, 110)
    front.box(5.5, 5.95, 0.1, 6.75, 0, 0.1, green)  # Pfeiler neben der Loggia
    front.box(9.95, 10.25, 0.1, 6.7, 0, 0.03, green)
    front.rod(10.2, 0.12, 0.1, 6.6, 0.1, green)
    front.box(-0.02, 5.5, 3.06, 3.2, 0, 0.03, (206, 196, 180))
    for i in range(3):
        front.box(6.05, 7.75, -0.1, 0.5 - i * 0.16, 0, 0.3 * (i + 1), CONCRETE, 0.03)
    front.sign("number", "11", 5.72, 1.75, 0.3, 0.3, 0.12)
    front.bed(0.2, 5.3, 0.85, [ROSE, GERANIUM, (250, 236, 190)], 0.72)
    for u, bloom in ((8.4, (134, 152, 220)), (9.35, ROSE)):  # Hortensien vor der Loggia
        k.block(*front.at(u, 0.4), (0.5, 0.42, 0.5), OAK, front.turn)
        k.bush(*front.at(u, 0.4), 0.72, HEDGE, 0.36, bloom)
    k.solids += [[*front.at(u, 0.4), 0.3] for u in (8.4, 9.35)]
    k.block(*front.at(3.4, 1.35), (1.3, 0.4, 0.45), OAK, front.turn)  # Holztrog
    for i in range(4):
        k.bush(*front.at(2.95 + i * 0.3, 1.35), 0.4, HEDGE, 0.36, GERANIUM if i % 2 else (250, 214, 90))
    k.solid(front.at(2.9, 1.35), front.at(3.9, 1.35), 0.25)
    gable.bed(0.3, 5.9, 0.6, [ROSE, (250, 236, 190)], 0.55)
    gable.box(0, 10.1, 3.06, 3.2, 0, 0.03, (206, 196, 180))
    gable.rod(9.95, 0.1, 0.1, 6.6, 0.1, green)

    # Hof nördlich: grauer Zaun mit weißen Pfosten, dahinter Brennholz
    k.fence([(-89.4, -376.6), (-91.8, -382.6), (-95.4, -391.6)], (146, 146, 146), 1.15, 0, CREAM)
    for x, z, long in ((-99.8, -386.6, 8.0), (-103.2, -386.0, 7.0)):
        turn = 1.32  # die Stapel liegen fast in Nord-Süd-Richtung
        along, out = np.array([np.cos(turn), -np.sin(turn)]), np.array([np.sin(turn), np.cos(turn)])
        k.block(x, z, (long, 1.5, 1.3), (96, 68, 52), turn)
        for i in range(int(long / 0.27)):
            for j in range(6):  # gespaltene Scheite, jedes etwas verdreht
                x1, z1 = np.array([x, z]) + along * ((i + 0.5 + 0.5 * (j % 2)) * 0.27 - long / 2) + out * k.random.uniform(-0.07, 0.07)
                s = k.random.uniform(0.19, 0.27)
                k.put(BOX, x1, k.soil(x1, z1) + 0.13 + j * 0.265, z1, (s, s * k.random.uniform(0.7, 1), 1.46), k.random.choice([(226, 188, 136), (214, 172, 120), (186, 140, 98)]),
                      turn, k.random.uniform(-0.8, 0.8), 0.08)
        a, b = np.array([x, z]) - along * long / 2, np.array([x, z]) + along * long / 2
        k.solid(a, b, 0.8)

    # Nr. 9: Pergola vor dem Giebel. Nr. 7: Bruchsteinmäuerchen und breiter Kamin
    nine = k.wall("1672347", 146)
    for u in (0.4, 3.9):
        for o in (0.35, 2.3):
            nine.rod(u, o, nine.soil(u, o) - 0.1, 2.75, 0.13, OAK)
            k.solids.append([*nine.at(u, o), 0.12])
        nine.box(u - 0.06, u + 0.06, 2.72, 2.88, 0, 2.6, OAK)
    for o in np.arange(0.3, 2.6, 0.42):
        nine.box(0.1, 4.2, 2.88, 2.97, o - 0.04, o + 0.04, OAK)
        nine.leaf(k.random.uniform(0.5, 3.8), 3.0, o, (0.9, 0.3, 0.6), IVY)
    # Nr. 12: Gitter und helle Faschen unten. Nr. 10: roter Sockel, helle Faschen
    twelve, ten = k.wall("1672372", 247), k.wall("1672376", 247)
    for u in (2.5, 8.2):
        twelve.surround(u, 1.15, 1.2, 1.3)
        for i in range(7):
            twelve.box(u - 0.54 + i * 0.17, u - 0.52 + i * 0.17, 1.15, 2.45, 0.08, 0.1, DARK)
        for z in (1.35, 2.2):
            twelve.box(u - 0.6, u + 0.6, z, z + 0.025, 0.08, 0.1, DARK)
    for z in np.arange(0.6, 5.1, 0.42):
        twelve.box(0.02, twelve.width - 0.02, z, z + 0.02, 0, 0.012, (222, 200, 146))  # Fugen der Platten
    red = (142, 82, 66)
    for a, b in ((0, 4.85), (6.8, ten.width)):
        ten.box(a, b, -0.1, 0.62, 0, 0.035, red)
    for u in (2.3, 9.0):
        ten.surround(u, 1.0, 1.15, 1.3)
    ten.box(4.75, 6.9, 0.05, 2.46, 0, 0.025, CREAM)
    # Scheune: verwitterte Bretterfelder zwischen weißen Pfeilern auf Betonfüßen
    barn = k.wall("1672518", 247)
    start, bays = 17.6, 7
    wide = (barn.width - start) / bays
    for i in range(bays + 1):
        u = min(start + i * wide, barn.width - 0.24)
        barn.box(u - 0.24, u + 0.24, 0.9, 4.95, 0, 0.22, CREAM)
        barn.box(u - 0.32, u + 0.32, -0.3, 0.95, 0, 0.3, CONCRETE)
    for i in range(bays):
        a, b = start + i * wide + 0.24, start + (i + 1) * wide - 0.24
        barn.box(a, b, -0.3, 0.5, 0, 0.12, CONCRETE, 0.04)
        for u in np.linspace(a, b, 17)[:-1]:
            barn.box(u, u + (b - a) / 16 - 0.02, 0.5, 4.95, 0, 0.07 + 0.03 * k.random.random(), (112, 80, 62), 0.2)
    barn.box(start, barn.width, 4.72, 4.98, 0, 0.26, CREAM)
    # Nr. 5: Dachterrasse über den Garagen
    for name, heading, z in (("1672535", 66, 2.42), ("1672535", 335, 2.42)):
        wall = k.wall(name, heading)
        for u in np.arange(0.05, wall.width, 0.16):
            wall.box(u, u + 0.03, z, z + 0.95, -0.12, -0.09, (142, 70, 54))
        wall.box(0, wall.width, z + 0.95, z + 1.02, -0.15, -0.06, (142, 70, 54))


def fritz_home(k):
    """Waldstraße 30 mit Fachwerkgiebel, dazu 28 und die Friedhofskirche."""
    gable, wing = k.wall("1671843", 34), k.wall("1672255", 34)
    wide, top = gable.width, gable.top
    gable.box(0, wide, 2.95, 3.17, 0, 0.07, OX)  # Schwelle
    beam = lambda u0, z0, u1, z1, w=0.16: gable.beam(u0, z0, u1, z1, w, OX)
    for u in (0.1, 1.35, 2.33, 3.67, 5.25, 6.83, 8.17, 9.2, wide - 0.1):
        beam(u, 3.1, u, min(top(u) - 0.08, 5.85))
    for u in (3.4, 4.72, 5.78, 7.15):
        beam(u, 5.9, u, top(u) - 0.1)
    slope = (top(wide / 2) - top(0.05)) / (wide / 2)
    level = lambda z, inset=0.1: ((z - top(0.05)) / slope + inset, wide - (z - top(0.05)) / slope - inset)
    a, b = level(5.85)
    beam(a, 5.85, b, 5.85, 0.2)
    for z in (4.08, 5.45):  # Riegel, an den Fenstern entlang
        a, b = level(z) if z > top(0.05) else (0.05, wide - 0.05)
        beam(a, z, b, z, 0.14)
    for z in (6.9, 7.9):
        a, b = level(z)
        beam(a, z, b, z, 0.13)
    for u in (3.0, 7.5):
        gable.cross(u - 0.6, u + 0.6, 3.17, 4.02, OX)
        gable.flowers(u, 1.05, 1.3, GERANIUM)
        gable.surround(u, 4.2, 1.1, 1.15, OX, 0.06)
    gable.cross(4.8, 5.7, 5.95, 6.85, OX)
    for side in (-1, 1):
        m = wide / 2
        for u0, z0, u1, z1 in ((4.95, 3.17, 4.05, 4.02), (1.5, 5.4, 0.3 + 0.9, 4.15), (1.55, 4.15, 2.2, 5.4), (0.1, 5.45, 1.5, 4.15), (2.95, 5.95, 1.95, 6.85)):
            beam(m + side * u0, z0, m + side * u1, z1, 0.13)
    # Staudenbeet hinter niedriger Sandsteinmauer, Hortensien
    a, b = gable.at(0.3, 1.75), gable.at(wide - 0.4, 1.75)
    k.stones([gable.at(0.3, 0.3), a, b, gable.at(wide - 0.4, 0.3)], 0.42)
    k.bar(gable.at(0.4, 0.95), gable.at(wide - 0.5, 0.95), -0.1, 0.3, 1.4, (122, 92, 70))
    tones = [(226, 142, 176), (134, 152, 220), None, (250, 236, 190), VIOLET, (246, 240, 240)]
    for i in range(13):
        k.bush(*gable.at(0.9 + i * 0.73, 0.75 + 0.55 * (i % 2)), k.random.uniform(0.55, 0.85), HEDGE, 0.25, tones[i % 6])
    # Garagenflügel: offener Durchgang, blaue Haustür, roter Balken, wilder Wein
    wing.niche(2.2, (236, 230, 218), (150, 108, 78), CONCRETE)
    u0, u1, _, z1 = HOLES[("1672255", 34)]
    wing.box(u0 - 0.12, u1 + 0.12, z1, z1 + 0.2, 0, 0.08, OX)
    for u in (u0 - 0.06, u1 + 0.06):
        wing.box(u - 0.08, u + 0.08, 0, z1, 0, 0.06, OX)
    wing.box(0, wing.width, 3.22, 3.42, 0, 0.08, OX)
    wing.steps(11.1, 1.7, 0.38, 2)
    wing.sign("number", "30", 10.15, 1.7, 0.3, 0.3)
    wine = (128, 146, 66)
    wing.vine(6.2, 12.3, 2.85, 3.5, wine, 0.55)
    wing.vine(9.95, 10.3, 0.2, 2.8, wine, 0.4)
    for i in range(46):  # auf dem Dach, zum First hin schmaler
        t = k.random.random() ** 1.4
        wing.leaf(k.random.uniform(6 + 2.4 * t, 12.3 - 1.6 * t), 3.6 + 1.5 * t, 0.3 - 1.35 * t, (0.75, 0.3, 0.75), wine)
    # Zur Straße ein niedriges Natursteinmäuerchen am Fuß der Böschung, dahinter üppige Stauden
    edge = [np.array(p) for p in ((236.0, 229.9), (240.4, 232.6), (243.6, 234.5), (245.6, 235.2), (248.6, 236.5), (253.4, 240.0))]
    k.stones(edge, 0.48, 0.34)
    for p, q in zip(edge, edge[1:]):
        count = max(2, round(np.linalg.norm(q - p) / 0.8))
        for i in range(count):
            x, z = p + (q - p) * (i + 0.5) / count + np.array([-0.53, 0.85]) * (0.62 + 0.75 * (i % 2))
            k.bush(float(x), float(z), k.random.uniform(0.65, 1.15), (104, 148, 78) if i % 3 else (132, 160, 92), 0.1, tones[i % 6])
    for x, z in ((256.8, 250.2), (259.2, 245.2)):  # Bäume in Sandsteinringen
        ring = [(x + 0.95 * np.cos(t), z + 0.95 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)]
        k.stones(ring, 0.36, 0.28)
        for t in np.linspace(0.3, 6, 6):
            k.bush(x + 0.55 * np.cos(t), z + 0.55 * np.sin(t), 0.5, HEDGE, 0.1, tones[int(t) % 6])

    # Waldstraße 28: rotbrauner Sockel, Tor, Schild der Häckerstube, Vordach über der Kellertür
    front, long = k.wall("1672254", 33), k.wall("1672254", 299)
    base = (142, 82, 66)
    front.box(4.1, front.width, 0, 0.95, 0, 0.04, base)
    front.box(0, 0.78, 0, 1.15, 0, 0.04, base)
    for i in range(8):  # der Boden steigt an der Langseite
        a, b = long.width * i / 8, long.width * (i + 1) / 8
        long.box(a, b, 0, long.soil((a + b) / 2) + 0.6, 0, 0.04, base)
    front.box(0.78, 4.08, 4.3, 4.5, 0, 0.1, OAK)
    front.box(2.4, 2.45, 0.4, 4.3, 0.05, 0.07, DARK)
    front.sign("inn", "Winzerhof &|Häckerstube|Engel", 6.0, 3.35, 2.5, 1.25, 0.06)
    for u in (7.5, 9.7):  # kleines Satteldach auf runden Holzstützen
        front.rod(u, 1.2, 0.1, 2.5, 0.15, (150, 98, 70))
        k.solids.append([*front.at(u, 1.2), 0.12])
        front.box(u - 0.06, u + 0.06, 2.45, 2.57, 0, 1.3, (150, 98, 70))
    front.box(7.44, 9.76, 2.45, 2.57, 1.14, 1.26, (150, 98, 70))
    for s in (-1, 1):
        front.beam(8.6 + s * 1.42, 2.5, 8.6, 3.4, 0.11, (196, 92, 68), 0, 1.45)
    for i in range(6):  # Holzgiebel
        front.box(8.6 - 1.05 + i * 0.175, 8.6 + 1.05 - i * 0.175, 2.57 + i * 0.12, 2.69 + i * 0.12, 1.14, 1.2, (142, 92, 66), 0.06)
    front.beam(10.0, 3.6, 10.0, 3.66, 0.05, DARK, 0, 0.5)  # Laterne an der Ecke
    front.box(9.9, 10.1, 3.2, 3.55, 0.35, 0.55, (250, 226, 160))
    # Friedhofskirche: Ecken und Fenstergewände aus grauem Sandstein, Dachreiter
    grey = (178, 172, 164)
    for heading, windows, z, h in ((38, (2.0, 5.55, 9.1), 1.9, 3.6), (218, (2.0, 5.5, 9.0), 2.3, 3.4), (307, (), 0, 0)):
        wall = k.wall("1671842", heading)
        wall.quoins(grey)
        wall.box(0, wall.width, wall.top(1) - 0.32, wall.top(1) - 0.08, 0, 0.12, grey)
        for u in windows:
            wall.box(u - 0.85, u + 0.85, z - 0.2, z, 0, 0.1, grey)
            for s in (-1, 1):
                wall.box(u + s * 0.76 - 0.09, u + s * 0.76 + 0.09, z, z + h - 0.55, 0, 0.05, grey, 0.05)


def sports_ground(k):
    """Festhalle am Kuhwasen und Hütten am Sportplatz."""
    side, blue = k.wall("1672325", 236), (96, 116, 142)
    for width, us in ((15.6, (1.7, 3.5, 5.3, 7.1)), (7.8, (1.6, 3.6, 5.6))):  # weiße Brüstungen
        entry = k.wall("1672325", 326, width)
        for u in us:
            entry.box(u - 0.55, u + 0.55, 0.3, 0.75, 0, 0.05, CREAM)
        entry.vine(0.1, 0.8, 0.4, 2.9)
    for u in np.arange(2.2, 27, 2.95):  # weiße Brüstungen unter den hohen Fenstern
        side.box(u - 0.8, u + 0.8, 0.45, 1.0, 0, 0.05, CREAM)
    for u in np.arange(0.7, 28, 2.95):
        side.box(u - 0.09, u + 0.09, 0.2, 3.5, 0, 0.07, blue)
    door = k.wall("1672325", 326, 3.63)  # Haupteingang
    door.sign("letters", "FESTHALLE", 1.8, 2.85, 2.9, 0.42, 0.05)
    k.wall("1672325", 326, 15.6).bed(0.3, 8.4, 1.0, [ROSE, None, GERANIUM, VIOLET, None], 0.5)
    back = k.wall("1672325", 146, 6.22)  # Seiteneingang mit Vordach
    back.box(1.75, 4.45, 2.78, 2.9, 0, 1.5, blue)
    for u in (1.85, 4.35):
        back.rod(u, 1.4, 0.1, 2.8, 0.1, blue)
        k.solids.append([*(float(v) for v in back.at(u, 1.4)), 0.12])
    long = k.wall("1672325", 56)  # Straßenseite: Vordächer über den Nebentüren, dazu Fallrohre
    for u in (12.6, 28.6):
        long.box(u - 0.9, u + 0.9, 2.5, 2.6, 0, 1.0, blue)
        long.box(u - 0.8, u + 0.8, -0.2, 0.12, 0, 0.9, CONCRETE)
    for u in (0.35, 20.6, long.width - 0.35):
        long.rod(u, 0.09, 0, 3.55, 0.1, blue)
    # Hütten: Holzschalung
    for name, tone in (("1672494", (150, 106, 74)), ("1672493", (164, 118, 82))):
        for f in k.houses[name]["fronts"]:
            wall = Wall(k, k.houses[name], f)
            for u in np.arange(0.24, wall.width - 0.05, 0.24):
                wall.box(u - 0.015, u + 0.015, 0, min(wall.top(u), wall.top(max(u - 0.02, 0.01))) - 0.05, 0, 0.02, tuple(int(c * 0.72) for c in tone))


PLACES = [(winery, "1644616"), (pong_corner, "1672348"), (fritz_home, "1671843"), (sports_ground, "1672325")]


def write_landmarks(w, out, more=()):
    """Schreibt landmarks.bin (je Teil: Form, x, y, z, Drehung, Neigung, Breite, Höhe, Tiefe, Farbe) und landmarks.json (Schilder, Hindernisse).

    more: weitere Orte wie in PLACES.
    """
    kit = Kit(w)
    for build, house in [*PLACES, *more]:
        if house in kit.houses:
            build(kit)
    shift = ANCHOR - np.array(w["origin"][:2])
    parts = np.array(kit.parts, float).reshape(-1, 10)
    parts[:, 1:4] += (shift[0], -w["origin"][2], -shift[1])
    parts.astype("<f4").tofile(out / "landmarks.bin")
    signs = [[kind, text, *(round(float(v), 3) for v in (x + shift[0], y - w["origin"][2], z - shift[1], *rest))] for kind, text, x, y, z, *rest in kit.signs]
    solids = [[round(float(x + shift[0]), 2), round(float(z - shift[1]), 2), r] for x, z, r in kit.solids]
    (out / "landmarks.json").write_text(json.dumps({"signs": signs, "solids": solids}, ensure_ascii=False), encoding="utf-8")
    w["landmarks"] = kit


def pave(w):
    """(Abstandsfeld des Pflasters, Belagnummern) mit den Höfen aus PAVED."""
    field, materials, houses = w["fields"]["paved"], w["materials"].copy(), marked(w["town"]["houses"])
    for ring, name in PAVED if houses else []:
        area = w["grid"].fill([np.array(ring) * (1, -1) + ANCHOR])
        field = np.minimum(field, field_from_mask(area, 0.8))
        materials[ndimage.binary_dilation(area, iterations=4)] = list(MATERIALS).index(name)
    return field, materials


def inside(points, ring):
    """Welche Punkte (x, z) liegen in dem Vieleck?"""
    a, b = np.array(ring, float), np.roll(np.array(ring, float), -1, axis=0)
    x, z = points[:, :1], points[:, 1:]
    rise = np.where(b[:, 1] == a[:, 1], 1, b[:, 1] - a[:, 1])
    return (((a[:, 1] > z) != (b[:, 1] > z)) & (x < a[:, 0] + (z - a[:, 1]) * (b[:, 0] - a[:, 0]) / rise)).sum(axis=1) % 2 == 1


def tidy(rows, w, kinds):
    """Nimmt erfundene Dinge weg, die vor einer beschriebenen Wand oder in einem der freien Höfe stünden. rows wie in props.bin (Ost, Nord ...)."""
    names, points = np.array(kinds)[rows[:, 3].astype(int)], (rows[:, :2] - ANCHOR) * (1, -1)
    drop, plant, solids = np.zeros(len(rows), bool), np.isin(names, PLANTS), np.array(w["landmarks"].solids).reshape(-1, 3)
    houses = w["landmarks"].houses
    for ring in [*CLEARED, *w["cleared"]] if houses else []:
        drop |= inside(points, ring)
    if len(w["shifted"]):  # Stämme, die erst nach dem Aufstellen der Kleinteile vom Weg gerückt sind
        reach, _ = cKDTree(w["shifted"]).query(rows[:, :2])
        drop |= (reach < 0.7) & np.isin(names, LOOSE)
    for name, *which in FRONTS:
        front = front_of(houses[name], *which) if name in houses else None
        if front is None:
            continue
        out, u = rows[:, :2] @ front.normal - front.offset, rows[:, :2] @ front.right - front.u0
        drop |= (u > -0.3) & (u < front.width + 0.3) & (out > -0.5) & (out < np.where(plant, 1.0, 2.6)) & ~np.isin(names, FIXED)
    if len(solids):
        near, _ = cKDTree(solids[:, :2]).query(points)
        drop |= (near < 0.75) & ~np.isin(names, FIXED)
    if "1672348" in houses:
        rows[inside(points, TRELLIS) & (names == "picket"), 3] = kinds.index("lattice")
    return rows[~drop]
