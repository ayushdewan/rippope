"""Ch10 District Cutaway: Thames Telegraph Switchboard (Bit Manipulation), a cable company from roof to wharf.

  - Roof: five standards thick with porcelain insulators, a lattice mast, wires strung between them and off to the
    pole in the street, linesmen at work, and THAMES TELEGRAPH in bronze on the fascia.
  - Floor 0, instrument gallery. Back: the switchboard with its cords, needle telegraphs and Morse inkers on one long
    table under a wall map of the company's cables, the pneumatic tubes. Front: messengers' counter, Hughes printing
    telegraph with its piano keys, dial telegraph, the superintendent's desk.
  - Floor 1, battery and dynamo room. Back: vertical steam engine, a bipolar dynamo with tall copper windings, the marble
    switch panel, racks of blue Daniell cells. Front: vitriol mixing, galvanometers, an arc lamp under test,
    armature winding.
  - Floor 2, submarine cable works. Back: stranding machine, gutta-percha press, the great coil in its tank with men
    walking it round, the sheave that pays the cable out to the ship. Front: buoy store, test bench, jute and
    tar, copper drawing.
  - Street: a wagon with a cable drum, a messenger on an ordinary bicycle, a pillar box and the telegraph pole.

The walls are ashlar with a chase full of cables, and the cut floors show rows of clay cable ducts.
"""

from __future__ import annotations

import math
import pathlib
import sys

_BLENDER_DIR = str(pathlib.Path(__file__).resolve().parent.parent)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways.ch09_fleet_press import GOLD, PlateKit

COLL_NAME = "LDN_Cutaway_Ch10"

_ENGINE = "#466A8E"
_BAIZE = "#5E8468"
_WOOD = "#8E5237"
_VITRIOL = "#3C83BE"
_CABLES = ("copper", "teal", "coal", "madder", "weld", "indigo")

# Rough outlines in degrees (longitude, latitude), only as good as a wall map two feet high needs
_LANDS = {
    "rose": [
        [(-128, 50), (-140, 60), (-125, 70), (-95, 72), (-80, 64), (-62, 58), (-56, 50), (-70, 45), (-95, 49)],  # Canada
        [(-6, 50), (2, 51), (0, 55), (-3, 59), (-7, 56)],  # Britain
        [(68, 24), (76, 33), (90, 27), (85, 19), (78, 7), (73, 18)],  # India
        [(114, -22), (131, -12), (137, -14), (142, -11), (153, -27), (148, -38), (137, -34), (116, -34)],  # Australia
        [(167, -45), (178, -38), (175, -36), (169, -44)],  # New Zealand
        [(17, -29), (33, -26), (27, -34), (19, -35)],  # the Cape
    ],
    "tan": [
        [(-124, 48), (-95, 48.5), (-68, 45), (-76, 35), (-81, 26), (-97, 26), (-105, 20), (-88, 15), (-79, 8), (-95, 14), (-112, 28), (-122, 37)],
        [(-79, 8), (-62, 11), (-50, 1), (-35, -7), (-40, -21), (-57, -37), (-68, -52), (-74, -48), (-70, -18), (-81, -5)],
        [(-50, 60), (-25, 70), (-20, 80), (-55, 80)],
        [(-9, 37), (-9, 43), (-1, 44), (-4, 48), (8, 54), (12, 56), (24, 60), (28, 70), (60, 70), (100, 77), (140, 73), (178, 68), (160, 60), (140, 52), (122, 40), (121, 30), (108, 20), (104, 9), (99, 14), (90, 27), (76, 33), (66, 25), (56, 27), (60, 20), (45, 12), (35, 28), (36, 36), (27, 38), (18, 40), (12, 44), (3, 42)],
        [(-17, 15), (-6, 35), (10, 37), (32, 31), (43, 11), (51, 11), (40, -5), (34, -25.5), (17, -28), (9, 4), (-8, 5)],
        [(131, 32), (142, 36), (144, 44), (138, 37)],
        [(96, 4), (105, -6), (118, -8), (118, 6), (109, 1)],
    ],
}
_ROUTES = [
    [(-5, 50), (-30, 53), (-54, 48), (-74, 40)],
    [(-5, 50), (-13, 43), (-6, 36), (14, 36), (30, 31), (45, 12), (72, 19), (80, 13), (103, 1), (131, -12), (151, -34), (173, -41)],
    [(-5, 50), (-17, 33), (-25, 15), (-35, -8), (-43, -23), (-57, -36)],
    [(45, 12), (40, -6), (33, -30), (18, -34)],
    [(103, 1), (114, 22), (122, 31), (140, 35)],
]


def _insulator(k: PlateKit, x, y, z, s=1.0) -> None:
    """Porcelain bell on its pin."""
    k.lathe("paper", x, y, z, [(0.042 * s, 0), (0.030 * s, 0.045 * s), (0.036 * s, 0.065 * s), (0.016 * s, 0.10 * s)], segs=8)


def _wire(k: PlateKit, a, b, sag=0.12, r=0.007, mat="coal", steps=8) -> None:
    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t)) for t in (i / steps for i in range(steps + 1))]
    k.tube(mat, pts, r, segs=3, joints=False)


def _standard(k: PlateKit, x, y, z, h, arms=3, w=0.92, mat="umber"):
    """Telegraph pole with cross-arms along X. Returns the wire seats, per arm, left to right."""
    k.cyl(mat, x, y, z + h / 2, 0.065, 0.045, h, segs=8)
    k.lathe("lead", x, y, z + h, [(0.075, 0), (0.01, 0.10)], segs=8)
    seats = []
    for i in range(arms):
        az = z + h - 0.16 - 0.30 * i
        k.box("timber", x, y - 0.05, az, w, 0.06, 0.07)
        row = [(x - w / 2 + 0.07 + (w - 0.14) * j / 3, y - 0.05, az + 0.035) for j in range(4)]
        for p in row:
            _insulator(k, *p)
        seats.append([(p[0], p[1], p[2] + 0.055) for p in row])
    return seats


# ---------------------------------------------------------------------------------------------------------------------
# Building
# ---------------------------------------------------------------------------------------------------------------------
def _shell(k: PlateKit) -> None:
    z_top, z_bot, st = 3.00, -7.20, coords.SLAB_THICKNESS
    for x, y0 in ((5.60, -2.12), (-5.60, -0.60)):
        k.box("sandstone", x, (y0 + 2.46) / 2, (z_top + z_bot) / 2, 0.36, 2.46 - y0, z_top - z_bot)
        # Ashlar either side of a chase that carries the cables from the roof down to the works
        n = 18
        for i in range(n):
            zc, h = z_bot + 0.29 + i * 0.58, 0.55
            for sx in (-1, 1):
                w = 0.15 if (i + (sx > 0)) % 2 else 0.12
                k.box("limestone", x + sx * (0.215 - w / 2), y0 + 0.10, zc, w, 0.28, h, bevel=0.018)
        k.box("coal", x, y0 - 0.005, (z_top + z_bot) / 2, 0.17, 0.02, z_top - z_bot)
        for j, c in enumerate(("copper", "teal", "madder")):
            k.cyl(c, x - 0.05 + 0.05 * j, y0 - 0.03, (z_top + z_bot) / 2, 0.021, 0.021, z_top - z_bot, segs=6)
        for i in range(8):
            k.box("brass", x, y0 - 0.05, z_bot + 0.9 + i * 1.22, 0.19, 0.03, 0.05)
    k.box("#6E9490", 0, 2.33, 1.50, 10.8, 0.26, 3.00)
    k.box("#DEE2DA", 0, 2.33, coords.Z1 + 1.525, 10.8, 0.26, 3.05)
    k.box("#D3CAB5", 0, 2.33, coords.Z2 + 1.525, 10.8, 0.26, 3.05)
    # Floors: a concrete bed with a row of clay ducts, each with the cut end of a cable in it
    for i, zf in enumerate(coords.FLOOR_ZS):
        for cx, w, cy, d in ((0.31, 10.98, 0.03, 4.34), (-5.49, 0.62, 0.80, 2.80)):
            k.box("#C2B8A2" if i < 2 else "crypt", cx, cy, zf - st / 2 - 0.02, w, d, st - 0.04)
        k.box("limestone", 0.31, -2.19, zf - 0.045, 11.06, 0.16, 0.09, bevel=0.012)
        if i == 2:
            k.box("crypt", 0.31, -2.17, zf - 0.22, 11.0, 0.10, 0.26, bevel=0.02)
            continue
        k.box("limestone", 0.31, -2.18, zf - 0.335, 11.02, 0.13, 0.06, bevel=0.01)
        for j in range(26):
            dx = -4.98 + j * 0.425
            k.cyl("terracotta", dx, -2.16, zf - 0.20, 0.092, 0.092, 0.08, segs=12, axis="Y")
            k.cyl(_CABLES[(j * 5 + i) % 6], dx, -2.185, zf - 0.20, 0.050, 0.050, 0.08, segs=10, axis="Y")
    k.box("crypt", 0, 0.05, -7.16, 11.9, 4.6, 0.16, bevel=0.02)
    k.box("sandstone", 5.92, 0.15, -3.62, 0.24, 4.5, 7.10)


def _roof(k: PlateKit) -> None:
    fy = -2.16
    # Entablature with bronze lettering, stopped short of the lift head on the left
    for x0, x1, y0 in ((-5.14, 5.98, fy - 0.10), (-5.90, -5.14, -0.60)):
        cx, w, cy, d = (x0 + x1) / 2, x1 - x0, (y0 + 2.46) / 2, 2.46 - y0
        k.box("limestone", cx, cy, 3.05, w, d, 0.10, bevel=0.012)
        k.box("sandstone", cx, cy + 0.03, 3.32, w - 0.10, d - 0.06, 0.46)
        k.box("limestone", cx, cy, 3.60, w + 0.10, d + 0.10, 0.11, bevel=0.015)
        k.box("lead", cx, cy + 0.12, 3.67, w - 0.16, d - 0.30, 0.05)
    for j in range(38):
        k.box("limestone", -4.98 + j * 0.292, fy - 0.10, 3.515, 0.13, 0.12, 0.07)
    k.lettering("THAMES TELEGRAPH COMPANY", 0.42, fy - 0.09, 3.29, size=0.44, mat="#5A3A26", weight=0.0, depth=0.02)
    z = 3.69
    # Standards along the roof, the lattice mast between them
    rows = [_standard(k, x, y, z, h) for x, y, h in ((-4.35, 0.75, 1.30), (-2.55, -0.35, 1.34), (-0.70, 0.75, 1.30), (3.40, 0.75, 1.30), (4.95, -0.35, 1.26))]
    mx, my, m0, m1 = 1.35, 0.20, 0.52, 0.10
    k.box("limestone", mx, my, z + 0.06, 1.24, 1.24, 0.12, bevel=0.01)
    tiers = 5
    r_at = lambda t: m0 + (m1 - m0) * t ** 0.8
    for i in range(tiers):
        t0, t1 = i / tiers, (i + 1) / tiers
        r0, r1, z0, z1 = r_at(t0), r_at(t1), z + 0.12 + 1.34 * t0, z + 0.12 + 1.34 * t1
        ring0 = [(mx + sx * r0, my + sy * r0, z0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        ring1 = [(mx + sx * r1, my + sy * r1, z1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for j in range(4):
            n = (j + 1) % 4
            k.beam("iron", ring0[j], ring1[j], 0.045)
            k.beam("iron", ring1[j], ring1[n], 0.03)
            if j in (0, 1):
                k.beam("iron", ring0[j], ring1[n], 0.022)
                k.beam("iron", ring0[n], ring1[j], 0.022)
    k.lathe("glow", mx, my, z + 1.46, [(0.07, 0), (0.07, 0.10), (0.02, 0.14)], segs=8)
    mast = []
    for dz, w in ((0.90, 1.30), (1.22, 0.86)):
        k.box("timber", mx, my - 0.30, z + dz, w, 0.06, 0.07)
        row = [(mx - w / 2 + 0.07 + (w - 0.14) * j / 3, my - 0.30, z + dz + 0.035) for j in range(4)]
        for p in row:
            _insulator(k, *p)
        mast.append([(p[0], p[1], p[2] + 0.055) for p in row])
    # Wires from arm to arm
    chain = [rows[0], rows[1], rows[2], [mast[1], mast[0], mast[0]], rows[3], rows[4]]
    for a, b in zip(chain, chain[1:]):
        for arm in range(3):
            _wire(k, a[arm][3], b[arm][0], sag=0.10)
            if arm < 2:
                _wire(k, a[arm][1], b[arm][2], sag=0.16)
    for arm in range(2):
        for j in (0, 2):
            _wire(k, rows[4][arm][j + 1], (8.25 + 0.30 * j, 1.52, 4.40 - 0.34 * arm), sag=0.16)
    # Leads into the building, linesmen, a coil of wire and the skylight over the gallery
    for x in (-3.45, -1.60, 4.18):
        k.box("mahogany", x, 0.55, z + 0.22, 0.42, 0.34, 0.44, bevel=0.01)
        k.box("slate", x, 0.53, z + 0.46, 0.52, 0.44, 0.05)
        for j in range(3):
            _insulator(k, x - 0.13 + 0.13 * j, 0.33, z + 0.30, s=0.9)
    k.man(-3.30, -1.00, z, face=155, pose="work", coat="indigo", hat="cap", s=0.95)
    k.man(2.36, -0.70, z, face=150, pose="reach", coat="umber", hat="bowler", s=0.95)
    k.ladder((-0.70, 0.30, z), (-0.70, 0.62, z + 1.15), w=0.26, rungs=6)
    for i in range(3):
        k.ring("copper", 0.25, -1.10, z + 0.04 + 0.055 * i, 0.20, 0.028, segs=16)
    k.box("cream", -4.55, -1.10, z + 0.12, 0.80, 1.00, 0.24, bevel=0.01)
    k.box("glass", -4.55, -1.16, z + 0.27, 0.68, 0.88, 0.05, rot=(0.12, 0, 0))


# ---------------------------------------------------------------------------------------------------------------------
# Floor 0: instrument gallery
# ---------------------------------------------------------------------------------------------------------------------
def _world_map(k: PlateKit, cx, y, z0, w, h) -> None:
    lon0, lon1, lat0, lat1 = -130.0, 180.0, -56.0, 82.0
    at = lambda lon, lat, off: (cx - w / 2 + w * (lon - lon0) / (lon1 - lon0), y - off, z0 + h * (lat - lat0) / (lat1 - lat0))
    k.box("mahogany", cx, y + 0.02, z0 + h / 2, w + 0.16, 0.05, h + 0.14)
    k.box("brass", cx, y + 0.005, z0 + h / 2, w + 0.06, 0.05, h + 0.05)
    k.box("#B9D0D0", cx, y - 0.01, z0 + h / 2, w, 0.05, h)
    for mat, shapes in _LANDS.items():
        for shape in shapes:
            k.prism(mat, [at(max(lon0, a), b, 0.050 if mat == "rose" else 0.044) for a, b in shape], (0, 0.012, 0))
    for route in _ROUTES:
        k.cord("vermilion", [at(a, b, 0.070) for a, b in route], 0.020)
        for a, b in route[1:]:
            k.ball("glow", *at(a, b, 0.090), 0.034, detail=1)
    k.ball("ember", *at(-4, 51, 0.085), 0.045, detail=1)


def _seat(k: PlateKit, x, y, z, h=0.42, mat="walnut") -> None:
    k.cyl(mat, x, y, z + h - 0.02, 0.17, 0.17, 0.05, segs=14)
    k.cyl("iron", x, y, z + h / 2, 0.03, 0.03, h, segs=8)
    k.cyl("iron", x, y, z + 0.02, 0.15, 0.06, 0.04, segs=12)


def _gallery(k: PlateKit) -> None:
    z = coords.Z0
    # Polished boards run away from the viewer; a runner down the middle; panelling under sea-green paper
    for i in range(12):
        k.box("#B7824F" if i % 2 else "#A8754A", -4.80 + i * 0.885, 0.05, z + 0.006, 0.885, 4.3, 0.012)
    k.box("#7A2F33", 0.1, 0.12, z + 0.016, 10.4, 0.70, 0.012)
    for dy in (-0.27, 0.27):
        k.box("weld", 0.1, 0.12 + dy, z + 0.022, 10.4, 0.04, 0.012)
    k.box(_WOOD, 0, 2.18, z + 0.36, 10.8, 0.05, 0.72)
    k.box("mahogany", 0, 2.16, z + 0.74, 10.8, 0.08, 0.06)
    for i in range(12):
        k.box("mahogany", -4.95 + 0.9 * i, 2.15, z + 0.36, 0.62, 0.03, 0.46, bevel=0.01)
    for x in (-2.52, 2.52, 5.12):
        k.box("#A8693F", x, 2.12, z + 1.5, 0.20, 0.12, 3.0, bevel=0.01)
        k.box(GOLD, x, 2.10, z + 1.88, 0.28, 0.16, 0.12, bevel=0.01)

    # Hero: the company's cables on a map of the world, a lamp at every station
    _world_map(k, 0.0, 2.15, z + 0.88, 4.10, 1.12)

    # Room 0: the switchboard
    bx, by = -3.70, 1.72
    k.box(_WOOD, bx, by + 0.12, z + 1.00, 1.90, 0.40, 2.00, bevel=0.015)
    k.box("mahogany", bx, by + 0.10, z + 1.97, 2.02, 0.50, 0.08, bevel=0.01)
    k.box("coal", bx, by - 0.09, z + 1.32, 1.70, 0.03, 0.92)
    k.box(_WOOD, bx, by - 0.24, z + 0.70, 1.90, 0.52, 0.09, bevel=0.01)
    k.box("mahogany", bx, by - 0.12, z + 0.33, 1.84, 0.10, 0.62)
    for i in range(9):
        k.box("cream", bx - 0.72 + 0.18 * i, by - 0.115, z + 1.70, 0.13, 0.02, 0.085)
        for j in range(3):
            k.cyl("brass", bx - 0.72 + 0.18 * i, by - 0.115, z + 1.52 - 0.17 * j, 0.040, 0.040, 0.03, segs=8, axis="Y")
    for i in range(3):
        k.ball("glow", bx - 0.54 + 0.72 * i - 0.18, by - 0.12, z + 1.83, 0.038, detail=1)
    cords = [(-0.72, -0.54, 0, "madder"), (-0.54, 0.0, 1, "weld"), (-0.36, -0.72, 2, "teal"), (0.0, 0.54, 0, "cream"), (0.36, 0.18, 2, "madder"), (0.54, 0.72, 1, "weld"), (0.18, -0.18, 1, "teal")]
    for u0, u1, row, mat in cords:
        z1 = z + 1.52 - 0.17 * row
        pts = []
        for i in range(8):
            t = i / 7
            pts.append((bx + u0 + (u1 - u0) * t, by - 0.36 + 0.20 * t - 0.05 * math.sin(math.pi * t), z + 0.76 + (z1 - z - 0.76) * t ** 2.2 + 0.03))
        k.cord(mat, pts, 0.028)
        k.cyl("brass", bx + u0, by - 0.36, z + 0.79, 0.024, 0.024, 0.08, segs=8)
    _seat(k, bx - 0.42, 0.98, z)
    k.man(bx - 0.42, 0.98, z, face=85, pose="sit", coat="plum", hat="bun", skirt=False, legs="plum")
    k.man(bx + 0.46, 0.92, z, face=80, pose="work", coat="slateblue", hat="bun", skirt=True)

    # Rooms 1 and 2: one long baize-topped table
    ty = 1.42
    k.box("mahogany", 0.0, ty, z + 0.54, 4.30, 0.74, 0.07, bevel=0.01)
    k.box(_BAIZE, 0.0, ty, z + 0.58, 4.18, 0.64, 0.02)
    for x in (-2.0, -1.2, 0.0, 1.2, 2.0):
        k.lathe("mahogany", x, ty - 0.24, z, [(0.05, 0), (0.035, 0.08), (0.06, 0.30), (0.035, 0.44), (0.05, 0.52)], segs=8)
    # 1: a double-needle telegraph in its temple of a case
    nx = -1.20
    k.box("#A8693F", nx, ty + 0.05, z + 0.86, 0.62, 0.30, 0.56, bevel=0.01)
    k.prism("#A8693F", [(nx - 0.40, ty - 0.12, z + 1.14), (nx + 0.40, ty - 0.12, z + 1.14), (nx, ty - 0.12, z + 1.42)], (0, 0.34, 0))
    k.box("mahogany", nx, ty + 0.03, z + 0.62, 0.74, 0.40, 0.07, bevel=0.01)
    k.box("cream", nx, ty - 0.11, z + 0.97, 0.50, 0.02, 0.30)
    for sx, a in ((-0.12, 0.45), (0.12, -0.45)):
        k.beam("coal", (nx + sx - math.sin(a) * 0.12, ty - 0.13, z + 0.97 - math.cos(a) * 0.12), (nx + sx + math.sin(a) * 0.12, ty - 0.13, z + 0.97 + math.cos(a) * 0.12), 0.026, 0.02)
        k.cyl("brass", nx + sx, ty - 0.125, z + 0.97, 0.024, 0.024, 0.03, segs=8, axis="Y")
        k.beam("brass", (nx + sx, ty - 0.12, z + 0.75), (nx + sx * 1.3, ty - 0.24, z + 0.68), 0.03)
    # 2: a Morse inker, its reel of tape spilling into a basket
    ix = 1.20
    k.box("mahogany", ix, ty, z + 0.62, 0.66, 0.36, 0.07, bevel=0.01)
    k.box("brass", ix - 0.12, ty, z + 0.78, 0.26, 0.20, 0.25, bevel=0.012)
    k.cyl("paper", ix + 0.16, ty - 0.02, z + 1.06, 0.20, 0.20, 0.06, segs=24, axis="Y")
    k.cyl("brass", ix + 0.16, ty - 0.06, z + 1.06, 0.06, 0.06, 0.06, segs=12, axis="Y")
    k.box("brass", ix + 0.16, ty + 0.05, z + 0.86, 0.05, 0.04, 0.44)
    k.ribbon("paper", [(ix + 0.34, z + 1.02), (ix + 0.16, z + 0.90), (ix - 0.14, z + 0.925), (ix - 0.38, z + 0.90), (ix - 0.50, z + 0.72), (ix - 0.52, z + 0.32)], ty - 0.34, ty - 0.28, t=0.02)
    k.cyl("rope", ix - 0.50, ty - 0.34, z + 0.14, 0.12, 0.16, 0.28, segs=12)
    k.ball("paper", ix - 0.50, ty - 0.34, z + 0.30, 0.12, sz=0.6, detail=1, smooth=False)
    k.box("mahogany", ix + 0.52, ty - 0.12, z + 0.60, 0.24, 0.12, 0.04)
    k.beam("brass", (ix + 0.42, ty - 0.12, z + 0.66), (ix + 0.62, ty - 0.12, z + 0.68), 0.03)
    for x, face, coat, hold in ((-1.98, 0, "madder", None), (-0.42, 180, "moss", "paper"), (0.40, 0, "teal", None), (2.02, 180, "rose", "paper")):
        _seat(k, x, 0.98, z)
        k.man(x, 1.00, z, face=face + (30 if face == 0 else -30), pose="sit", coat=coat, legs=coat, hat="bun", holds=hold)

    # Room 3: pneumatic tubes to the branch offices
    k.box(_WOOD, 3.80, 1.76, z + 0.36, 1.86, 0.56, 0.72, bevel=0.01)
    k.box("mahogany", 3.80, 1.74, z + 0.74, 1.96, 0.66, 0.06, bevel=0.01)
    k.box("#A8693F", 3.80, 2.02, z + 1.16, 1.80, 0.10, 0.78)
    for i, name in enumerate(("CITY", "BOW", "WEST", "KEW")):
        x = 3.17 + 0.42 * i
        k.cyl("brass", x, 1.84, z + 2.02, 0.075, 0.075, 1.24, segs=14)
        k.lathe("brass", x, 1.84, z + 1.14, [(0.135, 0), (0.12, 0.05), (0.078, 0.18), (0.075, 0.30)], segs=16)
        k.cyl("coal", x, 1.84, z + 1.135, 0.10, 0.10, 0.02, segs=14)
        k.box("cream", x, 1.76, z + 1.60, 0.39, 0.03, 0.19)
        k.lettering(name, x, 1.74, z + 1.60, size=0.14, mat="coal", weight=-0.007, depth=0.003)
    for i, m in enumerate(("madder", "umber", "madder", "moss", "umber")):
        k.cyl(m, 3.10 + 0.17 * i, 1.55, z + 0.86, 0.052, 0.052, 0.18, segs=10)
        k.cyl("brass", 3.10 + 0.17 * i, 1.55, z + 0.955, 0.055, 0.055, 0.03, segs=10)
    k.man(4.45, 1.08, z, face=115, pose="reach", coat="charcoal", hat="none", apron="linen")
    k.box("umber", 4.42, 1.30, z + 1.10, 0.10, 0.10, 0.20)

    # Room 4: messengers' counter
    cx, cy = 3.55, -0.92
    k.box(_WOOD, cx + 0.12, cy, z + 0.34, 1.34, 0.42, 0.68, bevel=0.012)
    k.box("mahogany", cx + 0.12, cy, z + 0.70, 1.46, 0.54, 0.05, bevel=0.01)
    k.box("cream", cx + 0.12, cy - 0.22, z + 0.40, 1.26, 0.02, 0.27)
    k.lettering("MESSAGES", cx + 0.12, cy - 0.24, z + 0.40, size=0.20, mat="madder", depth=0.004)
    for i in range(4):
        k.box("paper" if i % 2 else "weld", cx - 0.32 + 0.24 * i, cy + 0.02, z + 0.75, 0.16, 0.20, 0.05 + 0.02 * i, rot=(0, 0, 0.15 * (-1) ** i))
    k.lathe("brass", cx + 0.66, cy - 0.06, z + 0.725, [(0.08, 0), (0.07, 0.05), (0.02, 0.09), (0.02, 0.13)], segs=12)
    for mx, my, face, pose in ((2.52, -1.00, 180, "stride"), (4.72, -1.05, 168, "stand")):
        k.man(mx, my, z, face=face, pose=pose, coat="indigo", legs="indigo", hat="cap", holds="paper")
        at = k._place(mx, my, z, face, 1.0)
        k.beam("umber", at(0.05, 0.16, 1.00), at(0.02, -0.18, 0.60), 0.03, 0.02)
        k.box("umber", *at(-0.02, 0.24 if face == 180 else 0.20, 0.55), 0.26, 0.10, 0.20, bevel=0.01, rot=(0, 0, math.radians(face)))

    # Room 5: the Hughes printing telegraph, played like a piano
    hx, hy = 1.35, -1.02
    k.table("mahogany", hx, hy, z, 1.10, 0.56, 0.54)
    k.box("#A8693F", hx, hy + 0.06, z + 0.62, 0.94, 0.42, 0.15, bevel=0.01)
    k.box("cream", hx, hy - 0.20, z + 0.665, 0.90, 0.16, 0.03, rot=(0.25, 0, 0))
    for i in range(12):
        if i % 7 not in (2, 6):
            k.box("coal", hx - 0.38 + 0.07 * i, hy - 0.165, z + 0.695, 0.032, 0.09, 0.03, rot=(0.25, 0, 0))
    k.wheel("brass", hx + 0.18, hy + 0.10, z + 0.86, 0.17, t=0.05, spokes=6)
    k.cyl("paper", hx - 0.18, hy + 0.10, z + 0.84, 0.12, 0.12, 0.06, segs=18, axis="Y")
    k.ribbon("paper", [(hx - 0.30, z + 0.84), (hx - 0.44, z + 0.78), (hx - 0.60, z + 0.60), (hx - 0.62, z + 0.30)], hy + 0.07, hy + 0.13, t=0.016)
    k.cyl("lead", hx + 0.18, hy - 0.34, z + 0.22, 0.09, 0.09, 0.18, segs=14)
    k.tube("iron", [(hx + 0.18, hy - 0.30, z + 0.84), (hx + 0.18, hy - 0.34, z + 0.31)], 0.012, segs=5)
    _seat(k, hx + 0.88, hy, z)
    k.man(hx + 0.88, hy, z, face=165, pose="sit", coat="weld", legs="weld", hat="bun")

    # Room 6: the dial telegraph
    dx, dy = -1.20, -1.02
    k.table("mahogany", dx, dy, z, 1.10, 0.52, 0.54)
    tilt = math.radians(48)
    k.cyl("#A8693F", dx + 0.04, dy, z + 0.70, 0.27, 0.27, 0.14, segs=24, rot=(tilt, 0, 0))
    n = (0.0, -math.sin(tilt), math.cos(tilt))
    q = lambda u, v, w: (dx + 0.04 + u, dy + v * math.cos(tilt) + w * n[1], z + 0.70 + v * math.sin(tilt) + w * n[2])
    k.cyl("cream", *q(0, 0, 0.075), 0.22, 0.22, 0.02, segs=24, rot=(tilt, 0, 0))
    for i in range(12):
        a = i * math.pi / 6
        k.cyl("brass" if i % 3 else "madder", *q(math.cos(a) * 0.245, math.sin(a) * 0.245, 0.09), 0.024, 0.024, 0.05, segs=8, rot=(tilt, 0, 0))
    k.beam("coal", q(-0.04, -0.05, 0.095), q(0.09, 0.13, 0.095), 0.028, 0.012)
    k.cyl("brass", *q(0, 0, 0.10), 0.035, 0.035, 0.03, segs=10, rot=(tilt, 0, 0))
    k.lathe("glass", dx - 0.40, dy + 0.02, z + 0.54, [(0.09, 0), (0.09, 0.14), (0.05, 0.21), (0.01, 0.23)], segs=14, smooth=True)
    k.cyl("brass", dx - 0.40, dy + 0.02, z + 0.55, 0.105, 0.105, 0.03, segs=14)
    _seat(k, dx - 0.86, dy, z)
    k.man(dx - 0.86, dy, z, face=8, pose="sit", coat="indigo", legs="indigo", hat="bun")

    # Room 7: the superintendent keeps the time and the ledger
    px, py = -3.45, -0.98
    k.box(_WOOD, px, py, z + 0.40, 0.90, 0.44, 0.80, bevel=0.01)
    k.box("mahogany", px, py - 0.01, z + 0.86, 1.02, 0.56, 0.05, rot=(0.30, 0, 0))
    k.box("paper", px - 0.12, py - 0.02, z + 0.90, 0.46, 0.36, 0.03, rot=(0.30, 0, 0))
    k.box("madder", px - 0.12, py - 0.02, z + 0.885, 0.52, 0.40, 0.02, rot=(0.30, 0, 0))
    k.clock(px + 0.02, py - 0.24, z + 0.46, 0.21, hour=10, minute=8)
    k.lathe("brass", px + 0.36, py + 0.06, z + 0.90, [(0.09, 0), (0.08, 0.06), (0.02, 0.10), (0.02, 0.14)], segs=12)
    k.man(px - 0.86, py, z, face=8, pose="work", coat="coal", hat="topper")

    # Above: wires brought in from the roof on porcelain, opal globes
    for y in (0.62, 0.80):
        k.tube("copper", [(-5.2, y, z + 2.36), (5.2, y, z + 2.36)], 0.014, segs=5)
    for x in (-4.6, -2.3, 0.0, 2.3, 4.7):
        k.box("mahogany", x, 0.71, z + 2.46, 0.10, 0.32, 0.06)
    for x in (-2.45, 0.05, 2.55):
        k.cyl("brass", x, -0.10, z + 2.66, 0.014, 0.014, 0.66, segs=6)
        k.cyl("brass", x, -0.10, z + 2.33, 0.08, 0.05, 0.06, segs=12)
        k.ball("paper", x, -0.10, z + 2.19, 0.14)


# ---------------------------------------------------------------------------------------------------------------------
# Floor 1: battery and dynamo room
# ---------------------------------------------------------------------------------------------------------------------
def _dynamo(k: PlateKit, x, y, z) -> None:
    """Bipolar dynamo of the long-legged sort: two tall wound limbs under an iron yoke, the armature between their feet."""
    k.box("limestone", x, y, z + 0.06, 1.90, 0.95, 0.12, bevel=0.015)
    k.box("iron", x, y, z + 0.17, 1.66, 0.80, 0.10, bevel=0.015)
    for sx in (-1, 1):
        lx = x + sx * 0.46
        k.box(_ENGINE, lx + sx * 0.07, y, z + 0.52, 0.56, 0.62, 0.60, bevel=0.03)
        k.cyl("iron", lx, y, z + 1.26, 0.23, 0.23, 0.98, segs=20)
        for i in range(8):
            k.cyl("copper" if i % 2 else "#C98A4E", lx, y, z + 0.88 + 0.097 * i, 0.315, 0.315, 0.097, segs=22)
        for zz in (0.84, 1.66):
            k.cyl("mahogany", lx, y, z + zz, 0.345, 0.345, 0.045, segs=22)
    k.box(_ENGINE, x, y, z + 1.82, 1.56, 0.62, 0.26, bevel=0.04)
    # Armature, commutator and brushes face the viewer
    k.cyl("coal", x, y, z + 0.54, 0.29, 0.29, 0.66, segs=24, axis="Y")
    k.cyl("copper", x, y - 0.06, z + 0.54, 0.235, 0.235, 0.66, segs=22, axis="Y")
    k.cyl("brass", x, y - 0.40, z + 0.54, 0.125, 0.125, 0.22, segs=14, axis="Y")
    for i in range(7):
        a = i * math.pi / 3.5
        k.beam("coal", (x + math.cos(a) * 0.05, y - 0.52, z + 0.54 + math.sin(a) * 0.05), (x + math.cos(a) * 0.125, y - 0.52, z + 0.54 + math.sin(a) * 0.125), 0.014, 0.012)
    for sx in (-1, 1):
        k.beam("brass", (x + sx * 0.30, y - 0.42, z + 0.72), (x + sx * 0.11, y - 0.42, z + 0.57), 0.05, 0.10)
        k.tube("madder" if sx > 0 else "coal", [(x + sx * 0.30, y - 0.42, z + 0.72), (x + sx * 0.76, y - 0.38, z + 0.98), (x + sx * 0.80, y - 0.22, z + 2.32)], 0.022, segs=6)


def _knife_switch(k: PlateKit, x, y, z, is_open) -> None:
    for dz in (-0.12, 0.12):
        k.box("copper", x, y - 0.03, z + dz, 0.11, 0.06, 0.05)
    tip = (x, y - 0.27, z + 0.10) if is_open else (x, y - 0.07, z + 0.15)
    k.beam("copper", (x, y - 0.05, z - 0.12), tip, 0.045, 0.03)
    k.beam("coal", tip, (tip[0], tip[1] - (0.06 if is_open else 0.0), tip[2] + 0.12), 0.045)


def _dynamo_room(k: PlateKit) -> None:
    z = coords.Z1
    for i in range(16):
        for j in range(6):
            k.box("#3F4247" if (i + j) % 2 else "#E3DECF", -4.92 + 0.674 * i, -1.70 + 0.70 * j, z + 0.006, 0.674, 0.70, 0.012)
    for i in range(20):
        for j in range(2):
            k.box("#8FB2BC" if (i + j) % 2 else "#C5D6D6", -5.13 + 0.54 * i, 2.19, z + 0.22 + 0.44 * j, 0.54, 0.03, 0.44)
    k.box(_ENGINE, 0, 2.18, z + 0.92, 10.8, 0.05, 0.10)
    for x in (-5.05, -2.42, 2.42, 5.05):
        k.cyl("cream", x, 2.02, z + 1.5, 0.085, 0.085, 3.0, segs=14)
        for zz in (0.12, 1.0, 1.72):
            k.cyl(_ENGINE, x, 2.02, z + zz, 0.115, 0.115, 0.09 if zz > 0.5 else 0.24, segs=14)

    # Room 0: vertical engine on an A-frame, belted to the dynamo
    ex, ey = -3.75, 1.40
    k.box("limestone", ex, ey, z + 0.07, 1.50, 1.00, 0.14, bevel=0.015)
    for sx in (-1, 1):
        k.beam(_ENGINE, (ex + sx * 0.52, ey - 0.12, z + 0.12), (ex + sx * 0.17, ey - 0.12, z + 1.22), 0.15, 0.12)
        k.box(_ENGINE, ex + sx * 0.52, ey - 0.12, z + 0.17, 0.30, 0.34, 0.08, bevel=0.01)
    k.box(_ENGINE, ex, ey - 0.12, z + 1.24, 0.66, 0.40, 0.08, bevel=0.01)
    k.cyl("mahogany", ex, ey - 0.12, z + 1.56, 0.25, 0.25, 0.54, segs=20)
    for zz in (1.31, 1.48, 1.66, 1.83):
        k.cyl("brass", ex, ey - 0.12, z + zz, 0.265, 0.265, 0.05, segs=20)
    k.lathe(_ENGINE, ex, ey - 0.12, z + 1.85, [(0.27, 0), (0.24, 0.07), (0.08, 0.12)], segs=20)
    k.cyl("lead", ex, ey - 0.12, z + 1.06, 0.035, 0.035, 0.40, segs=8)
    k.box("brass", ex, ey - 0.12, z + 0.90, 0.18, 0.14, 0.13, bevel=0.01)
    k.beam("lead", (ex, ey - 0.14, z + 0.90), (ex + 0.14, ey - 0.14, z + 0.50), 0.065)
    k.cyl("crimson", ex, ey - 0.05, z + 0.44, 0.20, 0.20, 0.08, segs=18, axis="Y")
    k.cyl("brass", ex + 0.14, ey - 0.13, z + 0.50, 0.045, 0.045, 0.12, segs=10, axis="Y")
    k.wheel("crimson", ex, ey + 0.34, z + 0.74, 0.64, t=0.16, spokes=6)
    k.tube("copper", [(ex - 0.22, ey - 0.12, z + 1.70), (ex - 0.78, ey - 0.12, z + 1.70), (ex - 0.78, ey + 0.30, z + 2.9)], 0.055)
    k.valve(ex - 0.55, ey - 0.20, z + 1.70, r=0.11)
    k.man(ex - 0.92, 0.72, z, face=50, pose="reach", coat="indigo", hat="cap")
    # Belt to the dynamo behind its left limb
    dx, dy = -1.05, 1.30
    k.cyl("timber", dx, 1.80, z + 0.54, 0.24, 0.24, 0.20, segs=18, axis="Y")
    for sgn in (1, -1):
        k.beam("umber", (ex, 1.75, z + 0.74 + sgn * 0.66), (dx, 1.80, z + 0.54 + sgn * 0.25), 0.18, 0.025)

    # Room 1 (hero): the dynamo
    _dynamo(k, dx, dy, z)
    k.man(0.12, 0.70, z, face=150, pose="work", coat="teal", hat="bowler", holds="paper")
    k.lathe("copper", dx - 0.72, 0.70, z, [(0.09, 0), (0.09, 0.12), (0.02, 0.20), (0.012, 0.32)], segs=10)

    # Room 2: marble switch panel
    px, py = 1.30, 1.78
    for sx in (-1, 1):
        k.box("iron", px + sx * 0.92, py, z + 1.02, 0.08, 0.14, 2.04)
    k.box("#EDE9DF", px, py, z + 1.20, 1.76, 0.08, 1.60, bevel=0.012)
    k.box("iron", px, py, z + 2.03, 1.92, 0.12, 0.07)
    for i, r in enumerate((0.17, 0.21, 0.17)):
        k.gauge(px - 0.50 + 0.50 * i, py - 0.08, z + 1.72, r=r)
    k.box("copper", px, py - 0.06, z + 1.40, 1.50, 0.04, 0.06)
    k.box("copper", px, py - 0.06, z + 0.72, 1.50, 0.04, 0.06)
    for i in range(4):
        x = px - 0.60 + 0.40 * i
        k.box("copper", x, py - 0.055, z + 1.30, 0.05, 0.03, 0.20)
        k.box("copper", x, py - 0.055, z + 0.82, 0.05, 0.03, 0.20)
        _knife_switch(k, x, py - 0.05, z + 1.06, is_open=i in (1, 2))
    for x in (px - 0.75, px + 0.75):
        k.ball("ember", x, py - 0.08, z + 1.72, 0.06, detail=1)
    k.box("#8A4A3C", px, 0.98, z + 0.022, 1.60, 0.60, 0.03)
    k.man(px - 0.72, 1.02, z, face=62, pose="reach", coat="umber", hat="none")

    # Room 3: Daniell cells
    rx, ry = 3.75, 1.72
    for ox in (-0.98, 0.0, 0.98):
        k.box("oak", rx + ox, ry, z + 1.0, 0.07, 0.42, 2.0)
    for r in range(4):
        sz = z + 0.16 + 0.48 * r
        k.box("oak", rx, ry, sz, 2.06, 0.44, 0.05)
        for i in range(8):
            jx = rx - 0.84 + 0.225 * i + (0.105 if i > 3 else 0.0)
            level = 0.17 + 0.02 * ((i * 7 + r * 3) % 3)
            k.cyl(_VITRIOL, jx, ry - 0.08, sz + 0.025 + level / 2, 0.088, 0.088, level, segs=12)
            k.cyl("#D5E4E4", jx, ry - 0.08, sz + 0.145 + level / 2, 0.088, 0.088, 0.24 - level, segs=12)
            k.cyl("lead", jx, ry - 0.08, sz + 0.30, 0.03, 0.03, 0.07, segs=8)
            if i % 4 != 3:
                k.beam("copper", (jx, ry - 0.08, sz + 0.33), (jx + 0.225, ry - 0.08, sz + 0.31), 0.025)
    k.ladder((4.66, 1.02, z), (4.62, 1.44, z + 1.62), w=0.30, rungs=7)
    k.man(2.88, 1.04, z, face=62, pose="work", coat="cream", hat="cap", apron="umber", holds="bucket")

    # Room 4: mixing the blue vitriol
    k.vat(3.40, -0.98, z, r=0.46, h=0.46, body="#B79468", fill=_VITRIOL)
    k.man(2.66, -0.86, z, face=0, pose="work", coat="teal", hat="cap", apron="umber")
    k.beam("timber", (3.02, -0.92, z + 0.95), (3.34, -1.00, z + 0.40), 0.04)
    k.carboy(4.22, -1.22, z, s=1.15, fill=_VITRIOL)
    k.carboy(4.64, -1.02, z, s=1.15, fill="glassgreen")
    k.carboy(4.36, -0.78, z, s=1.15, fill=_VITRIOL)
    k.heap(_VITRIOL, 3.92, -1.62, z, r=0.20, h=0.16, n=12)
    k.lathe("linen", 4.98, -0.72, z, [(0.17, 0), (0.21, 0.10), (0.20, 0.28), (0.15, 0.36)], segs=12)
    k.lathe(_VITRIOL, 4.98, -0.72, z + 0.33, [(0.15, 0), (0.10, 0.08), (0.02, 0.11)], segs=9)

    # Room 5: galvanometers
    gx, gy = 1.20, -1.02
    k.table("mahogany", gx, gy, z, 1.35, 0.54, 0.54)
    for i, (ox, a) in enumerate(((-0.42, 0.5), (0.02, -0.3))):
        k.cyl("brass", gx + ox, gy, z + 0.57, 0.16, 0.16, 0.05, segs=18)
        k.cyl("copper", gx + ox, gy, z + 0.76, 0.17, 0.17, 0.09, segs=22, axis="Y")
        k.cyl("cream", gx + ox, gy - 0.05, z + 0.76, 0.125, 0.125, 0.03, segs=20, axis="Y")
        k.beam("madder", (gx + ox, gy - 0.075, z + 0.70), (gx + ox + math.sin(a) * 0.11, gy - 0.075, z + 0.70 + math.cos(a) * 0.13), 0.02, 0.01)
    k.box("#A8693F", gx + 0.45, gy, z + 0.61, 0.34, 0.36, 0.14, bevel=0.01)
    for i in range(4):
        for j in range(2):
            k.cyl("brass", gx + 0.33 + 0.08 * i, gy - 0.08 + 0.16 * j, z + 0.71, 0.022, 0.026, 0.07, segs=8)
    for a, b, m in ((-0.26, -0.12, "madder"), (0.16, 0.30, "teal")):
        k.tube(m, [(gx + a, gy - 0.08, z + 0.60), ((2 * gx + a + b) / 2, gy - 0.20, z + 0.575), (gx + b, gy - 0.10, z + 0.60)], 0.013, segs=5)
    _seat(k, gx + 0.98, gy, z)
    k.man(gx + 0.98, gy, z, face=172, pose="sit", coat="plum", hat="none", holds="paper")

    # Room 6: an arc lamp under test
    ax, ay = -1.20, -1.02
    k.table("oak", ax, ay, z, 1.05, 0.54, 0.50)
    k.lathe("iron", ax, ay, z + 0.50, [(0.17, 0), (0.15, 0.04), (0.03, 0.07)], segs=14)
    k.cyl("brass", ax - 0.17, ay, z + 0.80, 0.018, 0.018, 0.60, segs=8)
    for zz in (0.62, 1.08):
        k.beam("brass", (ax - 0.17, ay, z + zz), (ax, ay, z + zz), 0.03)
    k.cyl("coal", ax, ay, z + 0.70, 0.026, 0.026, 0.16, segs=8)
    k.cyl("coal", ax, ay, z + 0.99, 0.026, 0.026, 0.18, segs=8)
    star = [(0.36 if i % 2 else 0.15) * (0.8 if i % 4 == 1 else 1.0) for i in range(20)]
    k.prism("glow", [(ax + q * math.cos(i * math.pi / 10), ay + 0.03, z + 0.84 + q * math.sin(i * math.pi / 10)) for i, q in enumerate(star)], (0, 0.02, 0))
    k.ball("paper", ax, ay, z + 0.84, 0.075)
    k.box(_BAIZE, ax + 0.36, ay - 0.08, z + 0.63, 0.20, 0.24, 0.22, bevel=0.01)
    k.gauge(ax + 0.36, ay - 0.21, z + 0.64, r=0.085)
    k.man(ax - 0.92, ay + 0.02, z, face=4, pose="work", coat="slateblue", hat="visor", apron="umber")

    # Room 7: winding an armature with copper wire
    wx, wy = -3.45, -1.00
    k.box(_ENGINE, wx, wy, z + 0.40, 1.44, 0.26, 0.10, bevel=0.01)
    for ox in (-0.58, 0.58):
        k.box(_ENGINE, wx + ox, wy, z + 0.20, 0.14, 0.34, 0.40, bevel=0.01)
        k.box(_ENGINE, wx + ox * 0.92, wy, z + 0.57, 0.14, 0.18, 0.30, bevel=0.01)
    k.cyl("lead", wx, wy, z + 0.66, 0.035, 0.035, 1.20, segs=8, axis="X")
    k.cyl("coal", wx + 0.05, wy, z + 0.66, 0.19, 0.19, 0.60, segs=18, axis="X")
    for i in range(4):
        k.cyl("copper", wx - 0.20 + 0.10 * i, wy, z + 0.66, 0.215, 0.215, 0.085, segs=18, axis="X")
    k.wheel("crimson", wx - 0.74, wy - 0.06, z + 0.66, 0.20, t=0.05, spokes=5, axis="X")
    k.cyl("copper", wx + 0.36, wy - 0.42, z + 0.19, 0.15, 0.15, 0.26, segs=16, axis="X")
    for ox in (-0.15, 0.15):
        k.cyl("oak", wx + 0.36 + ox, wy - 0.42, z + 0.19, 0.19, 0.19, 0.03, segs=16, axis="X")
    k.tube("copper", [(wx + 0.30, wy - 0.42, z + 0.34), (wx + 0.14, wy - 0.20, z + 0.62)], 0.012, segs=5)
    k.man(wx - 1.10, wy, z, face=0, pose="work", coat="moss", hat="cap", apron="linen")

    # Bus bars overhead on porcelain
    for j, y in enumerate((0.28, 0.52, 0.76)):
        k.box("copper", 0.1, y, z + 2.34, 10.0, 0.05, 0.07)
    for x in (-4.5, -2.4, -0.2, 2.4, 4.6):
        k.box("iron", x, 0.52, z + 2.56, 0.08, 0.80, 0.08)
        k.box("iron", x, 0.52, z + 2.80, 0.06, 0.06, 0.50)
        for y in (0.28, 0.52, 0.76):
            k.cyl("paper", x, y, z + 2.45, 0.05, 0.05, 0.13, segs=8)
    for x in (-2.35, 0.1, 2.5, 4.7):
        k.pendant(x, -0.25, z + 2.9, z + 2.20, shade=_ENGINE, r=0.17)


# ---------------------------------------------------------------------------------------------------------------------
# Floor 2: submarine cable works
# ---------------------------------------------------------------------------------------------------------------------
def _bobbin(k: PlateKit, x, y, z, a, mat) -> None:
    """Spool seen from the side, its axle along the tangent at angle `a`."""
    rot = (0, -a, 0)
    k.cyl(mat, x, y, z, 0.125, 0.125, 0.25, segs=12, rot=rot)
    ux, uz = -math.sin(a), math.cos(a)
    for s in (-1, 1):
        k.cyl("oak", x + ux * 0.135 * s, y, z + uz * 0.135 * s, 0.165, 0.165, 0.035, segs=14, rot=rot)


def _cable_works(k: PlateKit) -> None:
    z = coords.Z2
    for i in range(8):
        for j in range(4):
            k.box(("#8B8779", "#969284", "#817E72")[(i + j * 2) % 3], -4.62 + 1.345 * i, -1.55 + 1.05 * j, z + 0.006, 1.345, 1.05, 0.012)
    for _ in range(40):
        k.box("#BFB59E", k.rng.uniform(-5.2, 2.1), 2.195, z + 0.55 + 0.11 * k.rng.randrange(14), 0.26, 0.02, 0.08)
    k.box("#5E6F70", 0, 2.19, z + 0.24, 10.8, 0.03, 0.48)
    for x in (-5.0, -2.42, 0.02, 2.40):  # riveted lattice stanchions
        for dx in (-0.10, 0.10):
            k.box("iron", x + dx, 2.06, z + 1.5, 0.05, 0.12, 3.0)
        for i in range(6):
            sgn = 1 if i % 2 else -1
            k.beam("iron", (x - 0.09 * sgn, 2.02, z + 0.12 + 0.34 * i), (x + 0.09 * sgn, 2.02, z + 0.46 + 0.34 * i), 0.03)

    # Room 0: stranding. Six bobbins of copper whirl round the core they are laid on
    sx, sy, sz = -3.70, 1.48, 1.02
    k.box("limestone", sx, sy, z + 0.05, 1.70, 0.80, 0.10, bevel=0.01)
    for ox in (-1, 1):
        k.beam(_ENGINE, (sx + ox * 0.62, sy + 0.16, z + 0.10), (sx + ox * 0.10, sy + 0.16, z + sz), 0.13)
    k.ring("vermilion", sx, sy, z + sz, 0.90, 0.045, axis="Y", segs=36, sides=6)
    k.ring("vermilion", sx, sy, z + sz, 0.40, 0.035, axis="Y", segs=24, sides=6)
    for i in range(6):
        a = math.radians(30 + 60 * i)
        c, s = math.cos(a), math.sin(a)
        b = math.radians(60 * i)
        k.beam("vermilion", (sx + math.cos(b) * 0.12, sy, z + sz + math.sin(b) * 0.12), (sx + math.cos(b) * 0.90, sy, z + sz + math.sin(b) * 0.90), 0.06)
        _bobbin(k, sx + c * 0.65, sy - 0.05, z + sz + s * 0.65, a, "copper" if i % 2 else "#D29A5B")
        k.beam("copper", (sx + c * 0.52, sy - 0.12, z + sz + s * 0.52), (sx + c * 0.04, sy - 0.46, z + sz + s * 0.04), 0.036)
    k.cyl("brass", sx, sy - 0.10, z + sz, 0.15, 0.15, 0.24, segs=16, axis="Y")
    k.cyl("brass", sx, sy - 0.46, z + sz, 0.05, 0.09, 0.12, segs=12, axis="Y")
    k.beam("umber", (sx + 0.90, sy + 0.05, z + sz), (sx + 0.96, sy + 0.05, z + 3.0), 0.14, 0.03)
    k.man(-4.86, 0.92, z, face=30, pose="work", coat="indigo", hat="cap", apron="linen")

    # Room 1: gutta-percha pressed on hot
    gx, gy = -1.30, 1.42
    k.vat(gx - 0.48, gy + 0.12, z, r=0.42, h=0.62, body="copper", fill="#7B5236")
    k.furnace_mouth(gx - 0.48, gy - 0.26, z - 0.02, w=0.24, h=0.20, brick="redbrick")
    k.man(gx - 0.50, gy + 0.62, z + 0.22, face=275, pose="work", coat="madder", hat="cap", apron="umber")
    k.beam("timber", (gx - 0.44, gy + 0.32, z + 1.14), (gx - 0.36, gy + 0.02, z + 0.56), 0.045)
    k.box(_ENGINE, gx + 0.42, gy, z + 0.36, 0.62, 0.52, 0.72, bevel=0.015)
    k.cyl(_ENGINE, gx + 0.42, gy, z + 1.08, 0.25, 0.25, 0.74, segs=20)
    for zz in (0.76, 1.08, 1.42):
        k.cyl("brass", gx + 0.42, gy, z + zz, 0.27, 0.27, 0.05, segs=20)
    k.cyl("lead", gx + 0.42, gy, z + 1.66, 0.075, 0.075, 0.46, segs=10)
    k.wheel("crimson", gx + 0.42, gy, z + 1.90, 0.36, t=0.06, spokes=6, axis="Z")
    k.cyl("brass", gx + 0.42, gy - 0.30, z + 0.62, 0.13, 0.09, 0.16, segs=14, axis="Y")
    k.smoke(gx - 0.80, gy + 0.20, z + 0.80, s=0.36, puffs=5, drift=(-0.4, 0.1), mat="steam")
    # strand in from the left, black cable out through the cooling trough and up to the tank
    line_y = 0.92
    k.cord("copper", [(sx, sy - 0.52, z + sz), (sx + 0.55, line_y, z + 0.92), (gx + 0.28, line_y, z + 0.62)], 0.022)
    k.box("oak", gx + 1.00, line_y, z + 0.40, 0.62, 0.24, 0.16, bevel=0.01)
    k.box("water", gx + 1.00, line_y, z + 0.485, 0.54, 0.17, 0.02)
    for ox in (-0.22, 0.22):
        k.box("oak", gx + 1.00 + ox, line_y, z + 0.17, 0.06, 0.20, 0.34)
    k.cord("coal", [(gx + 0.46, line_y, z + 0.62), (gx + 0.78, line_y, z + 0.51), (gx + 1.22, line_y, z + 0.51), (0.04, 1.02, z + 1.96)], 0.034)

    # Room 2 (hero): the great coil, laid down turn by turn by men walking round the tank
    tx, ty, tr = 1.20, 0.98, 1.10
    n = 34
    for i in range(n):  # tank wall, cut open towards the viewer
        a = math.radians(-28 + 236 * (i + 0.5) / n)
        k.box("#7F9AA0", tx + math.cos(a) * (tr + 0.05), ty + math.sin(a) * (tr + 0.05), z + 0.42, 0.05, 2 * math.pi * tr / 360 * 236 / n * 1.08, 0.84, rot=(0, 0, a))
        k.box("crimson", tx + math.cos(a) * (tr + 0.05), ty + math.sin(a) * (tr + 0.05), z + 0.85, 0.11, 2 * math.pi * tr / 360 * 236 / n * 1.10, 0.05, rot=(0, 0, a))
    k.cyl("iron", tx, ty, z + 0.03, tr + 0.10, tr + 0.10, 0.06, segs=40)
    for layer in range(3):
        for turn in range(4):
            k.ring(("tan", "#C4A274")[(turn + layer) % 2], tx, ty, z + 0.13 + 0.13 * layer, 0.98 - 0.165 * turn, 0.078, segs=32, sides=6)
    top = z + 0.46
    k.lathe("linen", tx, ty, z + 0.06, [(0.36, 0), (0.24, 0.60), (0.12, 1.02)], segs=16)
    for i, (deg, coat, hat, pose) in enumerate(((158, "umber", "cap", "work"), (38, "indigo", "bowler", "push"), (268, "teal", "cap", "work"))):
        a = math.radians(deg)
        k.man(tx + math.cos(a) * 0.74, ty + math.sin(a) * 0.74, top, face=deg + 90, pose=pose, coat=coat, hat=hat, s=0.92)
    k.cyl("oak", 0.04, 1.02, z + 2.05, 0.17, 0.17, 0.08, segs=18, axis="Y")
    k.cyl("oak", 1.02, 1.02, z + 2.05, 0.17, 0.17, 0.08, segs=18, axis="Y")
    k.box("timber", 0.9, 1.12, z + 2.34, 3.6, 0.12, 0.14)
    for x in (0.04, 1.02, 2.30):
        k.box("iron", x, 1.08, z + 2.18, 0.05, 0.05, 0.28)
    k.cord("coal", [(0.04, 1.02, z + 2.24), (1.02, 1.02, z + 2.24), (1.20, 0.98, z + 2.02), (1.02, 0.50, z + 1.22), (0.62, 0.38, z + 0.94), (0.52, 0.60, z + 0.50)], 0.034)

    # Room 3: out through the water gate to the cable ship
    wx, wy, ww, wh = 3.78, 2.17, 2.16, 1.32
    k.box("#D7DCD3", wx, wy, z + 0.40 + wh / 2, ww, 0.05, wh + 0.2)
    k.cyl("#D7DCD3", wx, wy + 0.012, z + 0.40 + wh, ww / 2, ww / 2, 0.05, segs=28, axis="Y")
    k.box("water", wx, wy - 0.03, z + 0.52, ww, 0.05, 0.34)
    k.prism("#3B4147", [(wx - 0.58, wy - 0.07, z + 0.56), (wx + 1.06, wy - 0.07, z + 0.56), (wx + 1.06, wy - 0.07, z + 1.10), (wx - 0.10, wy - 0.07, z + 1.10), (wx - 0.72, wy - 0.07, z + 1.24)], (0, 0.03, 0))
    k.prism("vermilion", [(wx - 0.56, wy - 0.085, z + 0.52), (wx + 1.06, wy - 0.085, z + 0.52), (wx + 1.06, wy - 0.085, z + 0.68), (wx - 0.60, wy - 0.085, z + 0.68)], (0, 0.02, 0))
    k.box("cream", wx + 0.45, wy - 0.09, z + 1.16, 1.0, 0.03, 0.13)
    k.box("weld", wx + 0.55, wy - 0.09, z + 1.50, 0.26, 0.03, 0.56)
    k.box("coal", wx + 0.55, wy - 0.10, z + 1.80, 0.28, 0.03, 0.12)
    for ox in (0.02, 0.92):
        k.box("umber", wx + ox, wy - 0.09, z + 1.60, 0.045, 0.03, 1.0)
        k.beam("coal", (wx + ox, wy - 0.10, z + 2.0), (wx + ox - 0.42, wy - 0.10, z + 1.14), 0.012)
    k.lettering("CS IRIS", wx + 0.42, wy - 0.10, z + 0.90, size=0.18, mat="cream", depth=0.004)
    ak.add_arch_ring(k.bm("limestone"), wx, wy - 0.06, z + 0.40 + wh, ww / 2, ww / 2, 0.17, 0.16, segs=16)
    for s in (-1, 1):
        k.box("limestone", wx + s * (ww / 2 + 0.085), wy - 0.06, z + 0.20 + wh / 2 + 0.1, 0.17, 0.16, wh + 0.6)
    k.box("limestone", wx, wy - 0.10, z + 0.32, ww + 0.34, 0.26, 0.10, bevel=0.01)
    # paying-out sheave on its timber frame
    px, py, pr = 3.35, 1.32, 0.50
    k.wheel("oak", px, py, z + 0.92, pr, t=0.13, spokes=6)
    k.ring("coal", px, py, z + 0.92, pr + 0.03, 0.036, axis="Y", segs=32)
    for y in (py - 0.13, py + 0.13):
        for s in (-1, 1):
            k.beam("timber", (px + s * 0.48, y, z + 0.02), (px, y, z + 0.94), 0.09)
    k.cyl("iron", px, py, z + 0.92, 0.05, 0.05, 0.42, segs=10, axis="Y")
    k.cord("coal", [(1.72, 0.90, z + 0.52), (2.20, 1.05, z + 1.90), (2.40, 1.10, z + 2.16), (px + 0.02, py, z + 1.46)], 0.034)
    k.cyl("oak", 2.34, 1.08, z + 2.05, 0.13, 0.13, 0.08, segs=16, axis="Y")
    k.cord("coal", [(px + 0.38, py, z + 1.30), (px + 0.62, 1.70, z + 1.26), (wx - 0.40, wy - 0.12, z + 1.20)], 0.034)
    k.man(4.52, 0.98, z, face=172, pose="push", coat="plum", hat="bowler")
    k.tube("rope", [(px + 0.5, py - 0.2, z + 0.92), (4.05, 1.0, z + 0.86)], 0.022, segs=5)

    # Room 4: buoys and grapnels for the cable ship
    bx, by = 3.45, -0.98
    k.lathe("vermilion", bx, by, z, [(0.12, 0), (0.36, 0.22), (0.38, 0.36), (0.12, 0.84), (0.05, 0.90)], segs=20)
    k.cyl("cream", bx, by, z + 0.48, 0.325, 0.295, 0.12, segs=20)
    k.cyl("iron", bx, by, z + 0.94, 0.02, 0.02, 0.16, segs=6)
    k.ring("iron", bx, by, z + 1.04, 0.05, 0.014, axis="Y", segs=12, sides=4)
    k.box("timber", bx, by, z + 0.03, 0.90, 0.60, 0.06)
    for i in range(4):
        k.ring("rope", 4.42, -1.08, z + 0.05 + 0.075 * i, 0.27, 0.045, segs=20)
    k.beam("iron", (4.30, -0.72, z + 0.10), (4.78, -0.50, z + 0.92), 0.05)
    for a in (0, 90, 180, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.tube("iron", [(4.30, -0.72, z + 0.12), (4.30 + 0.16 * c, -0.72 + 0.16 * s, z + 0.08), (4.30 + 0.22 * c, -0.72 + 0.22 * s, z + 0.26)], 0.024, segs=5)
    k.man(2.66, -0.96, z, face=0, pose="work", coat="slateblue", hat="cap", apron="linen")
    k.beam("timber", (3.02, -1.02, z + 0.86), (3.16, -1.04, z + 0.62), 0.03)
    k.bucket(2.86, -1.42, z, fill="vermilion")

    # Room 5: every mile is tested. Mirror galvanometer, lamp and scale
    ex, ey = 1.35, -1.08
    k.table("mahogany", ex, ey, z, 1.30, 0.50, 0.46)
    k.cyl("brass", ex - 0.40, ey, z + 0.48, 0.13, 0.13, 0.04, segs=16)
    k.cyl("brass", ex - 0.40, ey, z + 0.60, 0.085, 0.085, 0.20, segs=16, axis="Y")
    k.cyl("coal", ex - 0.40, ey - 0.11, z + 0.60, 0.045, 0.045, 0.02, segs=12, axis="Y")
    k.lathe("brass", ex + 0.42, ey + 0.06, z + 0.46, [(0.08, 0), (0.07, 0.08), (0.03, 0.10)], segs=10)
    k.lathe("glow", ex + 0.42, ey + 0.06, z + 0.56, [(0.035, 0), (0.05, 0.07), (0.025, 0.20)], segs=10)
    k.box("cream", ex + 0.10, ey - 0.12, z + 0.62, 0.54, 0.02, 0.11)
    for i in range(7):
        k.box("coal", ex - 0.11 + 0.07 * i, ey - 0.135, z + 0.60, 0.010, 0.008, 0.05)
    k.box("ember", ex + 0.18, ey - 0.137, z + 0.635, 0.035, 0.008, 0.07)
    k.cord("coal", [(ex - 0.50, ey + 0.10, z + 0.50), (ex - 0.76, ey + 0.20, z + 0.46), (ex - 0.80, ey + 0.55, z + 0.05), (ex - 0.6, 0.05, z + 0.08)], 0.026)
    _seat(k, ex + 0.92, ey, z, h=0.42)
    k.man(ex + 0.92, ey, z, face=172, pose="sit", coat="weld", hat="bowler", holds="paper")

    # Room 6: jute serving and tar
    jx, jy = -1.20, -1.00
    k.box("redbrick", jx - 0.30, jy, z + 0.12, 0.62, 0.56, 0.24, bevel=0.01)
    k.box("ember", jx - 0.30, jy - 0.285, z + 0.12, 0.28, 0.02, 0.14)
    k.lathe("iron", jx - 0.30, jy, z + 0.24, [(0.20, 0), (0.30, 0.10), (0.32, 0.30), (0.28, 0.30)], segs=18)
    k.cyl("coal", jx - 0.30, jy, z + 0.525, 0.28, 0.28, 0.02, segs=18)
    k.cyl("tan", jx + 0.42, jy, z + 0.36, 0.19, 0.19, 0.34, segs=16, axis="X")
    for ox in (-0.19, 0.19):
        k.cyl("oak", jx + 0.42 + ox, jy, z + 0.36, 0.28, 0.28, 0.04, segs=18, axis="X")
        k.box("timber", jx + 0.42 + ox * 1.5, jy, z + 0.18, 0.06, 0.34, 0.36)
    k.cord("tan", [(jx + 0.40, jy, z + 0.56), (jx + 0.05, jy, z + 0.80), (jx - 0.28, jy, z + 0.56)], 0.03)
    k.man(jx - 0.94, jy + 0.02, z, face=0, pose="work", coat="umber", hat="cap", apron="charcoal")
    k.beam("timber", (jx - 0.58, jy, z + 0.88), (jx - 0.30, jy, z + 0.50), 0.035)
    k.smoke(jx - 0.20, jy + 0.1, z + 0.58, s=0.20, puffs=4, mat="darksmoke")
    for i, m in enumerate(("tan", "cream", "tan")):
        k.ball(m, jx + 0.82 + 0.02 * i, jy - 0.40 + 0.22 * i, z + 0.10, 0.11, detail=1)

    # Room 7: copper drawn down to wire
    cx, cy = -3.45, -1.02
    k.box("oak", cx, cy, z + 0.40, 1.50, 0.36, 0.09, bevel=0.01)
    for ox in (-0.62, 0.62):
        k.box("oak", cx + ox, cy, z + 0.18, 0.12, 0.34, 0.36)
    k.box("iron", cx - 0.02, cy, z + 0.56, 0.06, 0.30, 0.26, bevel=0.01)
    k.cyl("lead", cx + 0.46, cy, z + 0.54, 0.22, 0.20, 0.18, segs=20)
    for i in range(3):
        k.ring("copper", cx + 0.46, cy, z + 0.48 + 0.045 * i, 0.225, 0.022, segs=20)
    k.beam("iron", (cx + 0.46, cy, z + 0.66), (cx + 0.86, cy - 0.20, z + 0.72), 0.045)
    k.cord("copper", [(cx - 0.62, cy, z + 0.60), (cx + 0.26, cy - 0.10, z + 0.56)], 0.020)
    for i in range(4):
        k.ring("copper" if i % 2 else "#D29A5B", cx - 0.42, cy - 0.44, z + 0.04 + 0.06 * i, 0.22, 0.036, segs=20)
    k.man(cx - 1.02, cy + 0.02, z, face=0, pose="push", coat="moss", hat="cap", apron="umber")

    for x in (-2.45, 0.0, 2.55, 4.9):
        k.pendant(x, -0.20, z + 2.9, z + 2.18, shade="iron", r=0.16)
    k.tube("iron", [(-5.2, 1.94, z + 2.0), (2.5, 1.94, z + 2.0)], 0.04)


# ---------------------------------------------------------------------------------------------------------------------
# Street
# ---------------------------------------------------------------------------------------------------------------------
def _ordinary(k: PlateKit, x, y, z, s=1.0) -> None:
    """Messenger on a high-wheeled ordinary, riding to the left."""
    k.wheel("coal", x, y, z + 0.56 * s, 0.56 * s, t=0.035, spokes=12)
    k.wheel("coal", x + 0.66 * s, y, z + 0.17 * s, 0.17 * s, t=0.035, spokes=6)
    k.tube("coal", [(x, y - 0.05, z + 0.56 * s), (x + 0.02 * s, y, z + 1.20 * s), (x + 0.34 * s, y, z + 0.98 * s), (x + 0.64 * s, y, z + 0.40 * s), (x + 0.66 * s, y, z + 0.17 * s)], 0.022, segs=5)
    k.beam("coal", (x - 0.02 * s, y - 0.22 * s, z + 1.24 * s), (x - 0.02 * s, y + 0.22 * s, z + 1.24 * s), 0.03)
    k.man(x + 0.24 * s, y, z + 0.70 * s, face=180, pose="sit", coat="indigo", legs="indigo", hat="cap", s=s)
    k.box("umber", x + 0.40 * s, y - 0.12 * s, z + 1.28 * s, 0.24 * s, 0.10 * s, 0.20 * s, bevel=0.01)


def _street(k: PlateKit) -> None:
    k.street_and_earth(traffic=False)
    p = 0.075
    # Clay conduit under the paving, one way for each cable
    k.box("terracotta", 8.05, -2.27, -0.52, 0.86, 0.10, 0.42, bevel=0.01)
    for i in range(4):
        for j in range(2):
            k.cyl("coal", 7.75 + 0.20 * i, -2.325, -0.61 + 0.19 * j, 0.072, 0.072, 0.03, segs=10, axis="Y")
            k.cyl(_CABLES[(i + 3 * j) % 6], 7.75 + 0.20 * i, -2.345, -0.61 + 0.19 * j, 0.042, 0.042, 0.03, segs=8, axis="Y")
    # The pole that takes the roof wires on across town, and a linesman up it
    qx, qy, h = 8.55, 1.60, 4.52
    k.cyl("umber", qx, qy, h / 2, 0.095, 0.060, h, segs=10)
    k.lathe("lead", qx, qy, h, [(0.09, 0), (0.01, 0.12)], segs=8)
    for i in range(3):
        az = h - 0.18 - 0.34 * i
        k.box("timber", qx, qy - 0.08, az, 1.10, 0.07, 0.08)
        for j in range(4):
            _insulator(k, qx - 0.45 + 0.30 * j, qy - 0.08, az + 0.04, s=1.1)
    k.man(qx - 0.02, qy - 0.30, 1.72, face=90, pose="reach", coat="madder", hat="cap", s=0.95)
    k.ladder((qx + 0.02, 0.90, 0.0), (qx + 0.02, 1.50, 2.35), w=0.32, rungs=10)
    # Drum wagon
    s, x, y = 0.78, 7.30, 0.62
    at = k._place(x, y, 0.0, 0.0, s)
    k._wheels(at, 0.0, s, ((-0.62, 0.50), (-0.62, -0.50), (0.66, 0.50), (0.66, -0.50)), 0.30, mat="crimson")
    k.box(_ENGINE, *at(0.02, 0, 0.56), 1.86 * s, 0.86 * s, 0.11 * s, bevel=0.01)
    k.cyl("coal", *at(-0.12, 0, 1.22), 0.46 * s, 0.46 * s, 0.62 * s, segs=24, axis="Y")
    for l in (-0.35, 0.35):
        k.cyl("oak", *at(-0.12, l, 1.22), 0.64 * s, 0.64 * s, 0.07 * s, segs=26, axis="Y")
        k.cyl("timber", *at(-0.12, l * 1.14, 1.22), 0.16 * s, 0.16 * s, 0.05 * s, segs=14, axis="Y")
    k.lettering("T.T.Co", *at(-0.12, -0.40, 1.56), size=0.34 * s, mat="coal", depth=0.004)
    k.worker(*at(0.82, 0, 0.30), face=0, pose="sit", coat="umber", hat="bowler", s=s * 0.95)
    for l in (-0.28, 0.28):
        k.beam(_ENGINE, at(0.9, l, 0.58), at(2.35, l, 0.86), 0.05 * s)
    k.horse(*at(2.10, 0, 0), face=0, s=s, mat="dapple")
    # Cable from the drum down a manhole, a jointer feeding it
    k.tube("coal", [at(-0.58, 0, 1.24), (6.56, 0.20, 0.80), (6.46, -0.42, 0.10)], 0.030, segs=7)
    k.cyl("coal", 6.46, -0.46, p + 0.012, 0.20, 0.20, 0.02, segs=18)
    k.ring("iron", 6.46, -0.46, p + 0.02, 0.22, 0.025, segs=18)
    k.man(6.24, 0.10, p, face=300, pose="work", coat="teal", hat="cap", apron="umber")
    _ordinary(k, 7.80, -1.30, 0.0, s=0.95)
    # Pillar box, a lady posting a letter, a gentleman off to the counter
    k.cyl("vermilion", 6.42, -1.78, p + 0.40, 0.17, 0.17, 0.72, segs=18)
    k.cyl("coal", 6.42, -1.78, p + 0.05, 0.19, 0.19, 0.10, segs=18)
    k.lathe("vermilion", 6.42, -1.78, p + 0.76, [(0.21, 0), (0.21, 0.05), (0.10, 0.14), (0.02, 0.17)], segs=18)
    k.box("coal", 6.42, -1.955, p + 0.62, 0.17, 0.02, 0.035)
    k.box("cream", 6.42, -1.955, p + 0.42, 0.14, 0.02, 0.14)
    k.man(6.86, -1.86, p, face=175, pose="work", coat="plum", skirt=True, hat="bonnet", holds="paper")
    k.lamp(6.24, 1.90, p, h=2.1)


def build_district_cutaway(coll=None):
    """Build the Thames Telegraph section into `coll`."""
    if coll is None:
        coll = coords.get_or_create_collection(COLL_NAME, clear=True)
    k = PlateKit(coll, "Ch10", seed=1866)
    _shell(k)
    _roof(k)
    _gallery(k)
    _dynamo_room(k)
    _cable_works(k)
    _street(k)
    k.finish()
    ak.add_elevator_shaft(coll, "Ch10")
    return coll


if __name__ == "__main__":
    build_district_cutaway()
