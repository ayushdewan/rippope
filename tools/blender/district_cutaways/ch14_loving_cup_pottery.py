"""Ch14 district cutaway: Loving Cup Pottery.

A potbank of red brick, read from the top down as the making of a cup:
  - Roof: clay tiles with the necks of three bottle kilns through them, and the pattern loft under the sign of the firm, a cup
    with two ears.
  - Z =  0.0  The clay house, in `_ch14_clay.py`. Limewashed walls, oak boards on iron joists.
  - Z = -3.4  The ovens, in `_ch14_ovens.py`. Bare brick, quarry tiles on jack arches.
  - Z = -6.8  The decorating shop, in `_ch14_shop.py`. White vaults, a floor of blue and white tiles.
  - Right: the yard with a bottle oven and a clay cart, and below it the pit that the clay comes from.

This file is the building. Whatever stands in the rooms belongs to the three modules, so nothing here comes nearer to the back
row than y = 1.95. The ware and the kit are in `_ch14_ware.py`.
"""

from __future__ import annotations

import importlib
import math
import os
import pathlib
import sys

_BLENDER_DIR = str(pathlib.Path(__file__).resolve().parent.parent)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways import _ch14_ware as ware
from district_cutaways._ch14_ware import BISCUIT, CLAY, COBALT, GLAZE, KILN, SAGGAR, TILE, PotteryKit
from district_cutaways.ch13_hope_brewery import BACK, COLUMNS, DECK, EAVE, FRONT, LIFT_X, LIFT_Y, _board_floor, _brick_end, _column, _jack_arches, _lantern, _plume, _window

# Each has `build(k, z)`, which puts the eight machines of a floor and its people on level `z`. No walls, floors or roof.
FLOORS = ("_ch14_clay", "_ch14_ovens", "_ch14_shop")

PLASTER = "#EADFC6"
MARL = "#B98A66"                # the red clay of the pit
OVENS = (-1.2, 1.2)             # where the ovens of the middle floor stand; their necks go up behind the back wall
BOTTLES = ((-3.72, 1.00, 5.02), (-1.20, 1.08, 5.20), (1.32, 0.98, 4.94))  # x, radius and top of the kilns on the roof
LOFT = 2.66                     # the pattern loft begins here


# ---- walls and floors -------------------------------------------------------------------------------------------
def _paving(k: PotteryKit, z) -> None:
    """Quarry tiles, red and buff."""
    k.slab("crypt", -5.8, 5.42, FRONT, 2.3, z - 0.02, 0.07)
    rows, n = 9, 22
    d, w = (BACK + 0.05 - FRONT) / rows, (5.42 + 5.75) / n
    for r in range(rows):
        for i in range(n):
            x = -5.75 + i * w
            mat = ("terracotta", "#B98A66", "sandstone", "terracotta", "#B98A66")[(i * 2 + r * 3 + (i * r) % 3) % 5]
            k.slab(mat, x + 0.010, x + w - 0.010, FRONT + r * d + (0.010 if r else -0.02), FRONT + (r + 1) * d - 0.010, z, 0.05)


def _chequers(k: PotteryKit, z) -> None:
    """Blue and white tiles set square."""
    k.slab("crypt", -5.8, 5.42, FRONT, 2.3, z - 0.02, 0.07)
    rows, n = 10, 25
    d, w = (BACK + 0.05 - FRONT) / rows, (5.42 + 5.75) / n
    for r in range(rows):
        for i in range(n):
            x = -5.75 + i * w
            k.slab(GLAZE if (i + r) % 2 else "#8FB2BC", x + 0.006, x + w - 0.006, FRONT + r * d + (0.006 if r else -0.02), FRONT + (r + 1) * d - 0.006, z, 0.05)


def _tile_band(k: PotteryKit, z, x0=-5.3, x1=5.35) -> None:
    """A course of painted tiles along the back wall."""
    n = round((x1 - x0) / 0.235)
    w = (x1 - x0) / n
    y = BACK - 0.01
    k.box(COBALT, (x0 + x1) / 2, y, z, x1 - x0, 0.03, w + 0.07)
    for i in range(n):
        x = x0 + (i + 0.5) * w
        k.box(GLAZE, x, y - 0.02, z, w - 0.022, 0.03, w - 0.022)
        q = w * 0.34
        if i % 2:
            k.prism(COBALT, [(x - q, z), (x, z - q), (x + q, z), (x, z + q)], y - 0.042, y - 0.034)
        else:
            k.ring(COBALT, x, y - 0.038, z, q * 0.8, 0.014, segs=10)


def _vaults(k: PotteryKit, z) -> None:
    """Four whitewashed vaults whose mouths are turned in red brick."""
    r, spring, top = 0.96, z + 1.32, z + 3.1
    k.box("crypt", 0.0, 2.72, z + 1.4, 11.6, 0.20, 3.3)
    for x in coords.STATION_XS:
        arc = [(x + math.cos(math.pi * i / 20) * r, spring + math.sin(math.pi * i / 20) * r) for i in range(21)]
        x0, x1 = x - 1.2, x + 1.2
        k.prism(PLASTER, [(x1, z), (x1, top), (x0, top), (x0, z), (x - r, z)] + arc[::-1] + [(x + r, z)], BACK, 2.64)
        n = 17
        for i in range(n):
            a = math.pi * (i + 0.5) / n
            k.box("redbrick" if i % 2 else "terracotta", x + math.cos(a) * (r + 0.08), BACK - 0.03, spring + math.sin(a) * (r + 0.08), 0.18, 0.12, math.pi * (r + 0.08) / n - 0.014, rot=(0, -a, 0))
    for s in (-1, 1):
        k.box(PLASTER, s * 5.1, 2.42, z + 1.5, 0.62, 0.44, 3.2)
    for x in COLUMNS:
        x = max(-4.8, min(4.8, x))
        k.box("redbrick", x, 2.14, z + 0.66, 0.34, 0.16, 1.12)
        k.box("limestone", x, 2.12, z + 0.10, 0.44, 0.22, 0.20, bevel=0.015)
        k.box("limestone", x, 2.11, z + 1.27, 0.46, 0.26, 0.13, bevel=0.015)


def _shell(k: PotteryKit) -> None:
    z0, z1, z2 = coords.FLOOR_ZS
    tops = {z0: EAVE, z1: z0 - 0.3, z2: z1 - 0.3}
    walls = {z0: PLASTER, z1: "redbrick", z2: PLASTER}
    for z, top in tops.items():
        mid, h = (z + top) / 2 - 0.02, top - z + 0.06
        if z != z2:
            k.box(walls[z], 0.0, BACK + 0.13, mid, 11.6, 0.26, h)
        k.box(walls[z], -5.60, 0.85, mid, 0.40, 2.90, h)
        k.box("redbrick", 5.60, 0.12, mid, 0.40, 4.36, h)
        ends = ("redbrick", "redbrick", "limestone") if z != z2 else ("limestone", "redbrick")
        step = 0.36 if z == z2 else 0.24
        _brick_end(k, 5.60, FRONT - 0.03, 0.42, z, top, ends, step)
        _brick_end(k, -5.60, LIFT_Y - 0.03, 0.40, z - 0.3, top, ends, step)
        _brick_end(k, -5.06, FRONT + 0.02, 0.20, z, top, ends, step)
        for x in (-4.6, -2.4, 0.0, 2.4, 4.6):
            _lantern(k, x, FRONT + 0.16, top)
    for z in (z0, z1):  # tie plates at the floors
        k.box("redbrick", 5.60, FRONT - 0.02, z - 0.16, 0.42, 0.10, 0.30)
        k.cyl("iron", 5.60, FRONT - 0.10, z - 0.17, 0.15, 0.15, 0.05, segs=12, axis="Y")
        k.cyl("brass", 5.60, FRONT - 0.13, z - 0.17, 0.05, 0.05, 0.05, segs=8, axis="Y")

    # Clay house: limewash over a blue dado, with a window beside every column
    k.box("#8FB2BC", 0.2, BACK - 0.02, 0.36, 10.4, 0.06, 0.72)
    k.box(COBALT, 0.2, BACK - 0.03, 0.745, 10.4, 0.08, 0.06)
    for x in (-4.45, -2.72, -0.24, 0.24, 2.72, 4.45):
        _window(k, x, 1.02, 0.50, 0.92)
    _board_floor(k, z0)
    for x in OVENS:  # the necks of the two ovens below, which warm the room on their way to the roof
        k.sweep(KILN, x, BACK + 0.06, z0, [(0.30, 0), (0.50, 0), (0.40, 1.6), (0.38, EAVE), (0.30, EAVE)], a0=180, a1=360, segs=14)
        for h in (0.50, 1.50, 2.50):
            r = 0.50 - 0.0625 * h if h < 1.6 else 0.40 - 0.014 * (h - 1.6)
            k.sweep("iron", x, BACK + 0.06, z0 + h, [(r - 0.02, 0), (r + 0.022, 0), (r + 0.022, 0.06), (r - 0.02, 0.06)], a0=180, a1=360, segs=14)
    # The ovens: bare brick with courses of blue
    for h in (0.62, 2.10):
        k.box("crypt", 0.2, BACK - 0.01, z1 + h, 10.4, 0.05, 0.09)
    for x in (-4.45, 4.45):
        _window(k, x, z1 + 1.02, 0.52, 0.80, frame="iron", ring="limestone")
    _jack_arches(k, z1)
    _paving(k, z1)
    for x in COLUMNS:
        _column(k, x, z0, EAVE - z0, COBALT)
        if abs(x) > 2.0:
            _column(k, x, z1, z0 - 0.35 - z1)
    _vaults(k, z2)
    _tile_band(k, z2 + 2.62)
    _jack_arches(k, z2)
    _chequers(k, z2)
    # Footings of dressed stone
    k.slab("crypt", -5.95, 5.8, FRONT, 2.4, z2 - 0.09, 0.26)
    for i in range(20):
        k.box(("limestone", "#B5A88E", "#A2957C")[i % 3], -6.04 + i * 0.607, FRONT - 0.04, z2 - 0.16, 0.585, 0.16, 0.26, bevel=0.02)
    k.box("crypt", -0.22, 0.05, -7.13, 12.44, 4.7, 0.14)
    k.box("crypt", 5.94, 0.10, -3.60, 0.26, 4.5, 7.1)
    for h in (0.9, 2.2):
        k.box("limestone", 5.81, 0.10, h, 0.04, 4.36, 0.09)
    ak.add_elevator_shaft(k.coll, k.prefix, z_top=2.95)


# ---- bottle kilns -----------------------------------------------------------------------------------------------
# The outline of a bottle from foot to lip: how wide and how high, as parts of its radius and its height.
BOTTLE = ((1.00, 0.0), (1.04, 0.16), (1.00, 0.34), (0.86, 0.50), (0.64, 0.64), (0.47, 0.78), (0.40, 0.92), (0.49, 0.94), (0.49, 0.985), (0.40, 1.0))


def _girth(f) -> float:
    for (ra, ha), (rb, hb) in zip(BOTTLE, BOTTLE[1:]):
        if ha <= f <= hb:
            return ra + (rb - ra) * (f - ha) / (hb - ha)
    return BOTTLE[-1][0]


def _bottle(k: PotteryKit, x, y, z, r, top, bands=(0.12, 0.30, 0.47, 0.62, 0.80), smoke=0.0) -> None:
    """A bottle of brick from `z` to `top`, held by iron bands."""
    h = top - z
    k.lathe(KILN, x, y, z, [(r * a, h * b) for a, b in BOTTLE], segs=24)
    for f in bands:
        k.cyl("iron", x, y, z + h * f, r * _girth(f) + 0.024, r * _girth(f + 0.01) + 0.024, 0.055, segs=24)
        k.box("brass", x + 0.10, y - r * _girth(f) - 0.02, z + h * f, 0.09, 0.05, 0.08)  # where a band is drawn tight
    k.cyl("limestone", x, y, z + h * 0.962, r * 0.50, r * 0.50, 0.05, segs=24)
    k.cyl("coal", x, y, top + 0.004, r * 0.30, r * 0.30, 0.012, segs=16)
    if smoke:
        _plume(k, x + 0.05, y, top + 0.05, smoke, 0.20, 0.07, 0.15, 9)


# ---- the roof ---------------------------------------------------------------------------------------------------
def _roof(k: PotteryKit) -> None:
    k.slab("timber", LIFT_X, 5.84, FRONT - 0.06, 2.4, DECK, DECK - EAVE)
    k.box("redbrick", -5.51, 0.92, (EAVE + DECK) / 2 + 0.05, 0.68, 2.98, DECK - EAVE + 0.14)
    k.box("limestone", -5.51, -0.56, DECK + 0.15, 0.74, 0.12, 0.07, bevel=0.01)
    k.tiles((-5.88, LIFT_Y + 0.04, DECK + 0.12), (-5.14, LIFT_Y + 0.04, DECK + 0.12), (-5.14, 2.4, DECK + 0.40), (-5.88, 2.4, DECK + 0.40), 7)
    mid, wide = (LIFT_X + 5.86) / 2, 5.86 - LIFT_X
    k.box("limestone", mid, FRONT - 0.10, EAVE + 0.035, wide, 0.14, 0.07, bevel=0.01)
    k.box("umber", mid, FRONT - 0.09, EAVE + 0.20, wide, 0.06, 0.30)
    k.box("limestone", mid, FRONT - 0.12, DECK + 0.09, wide + 0.06, 0.20, 0.08, bevel=0.01)
    k.sign("LOVING CUP POTTERY", mid, FRONT - 0.22, EAVE + 0.20, 6.10, h=0.50, board=COBALT, ink="cream", size=0.46)
    for x, s in ((-3.98, "CLAY & SLIP"), (4.67, "FINE CHINA")):
        k.sign(s, x, FRONT - 0.17, EAVE + 0.20, 1.78, h=0.30, board="cream", ink=COBALT, size=0.20)
    # A long tiled slope, and the kilns that stand in it
    x0, x1, ridge, zr = LIFT_X - 0.02, LOFT - 0.10, 1.30, 4.02
    k.tiles((x0, FRONT - 0.20, DECK + 0.13), (x1, FRONT - 0.20, DECK + 0.13), (x1, ridge, zr), (x0, ridge, zr), 12)
    k.plate(TILE, [(x1, 2.5, DECK + 0.10), (x0, 2.5, DECK + 0.10), (x0, ridge, zr), (x1, ridge, zr)], 0.07)
    k.prism("redbrick", [(FRONT - 0.10, DECK + 0.05), (2.4, DECK + 0.05), (ridge, zr - 0.02)], x0 + 0.02, x0 + 0.20, plane="YZ")
    k.cyl(TILE, (x0 + x1) / 2, ridge, zr + 0.07, 0.085, 0.085, x1 - x0, segs=10, axis="X")
    for i in range(16):
        k.cyl("terracotta", x0 + 0.24 + i * (x1 - x0) / 16, ridge, zr + 0.07, 0.10, 0.10, 0.06, segs=10, axis="X")
    for i, (x, r, top) in enumerate(BOTTLES):
        _bottle(k, x, 0.42, DECK + 0.10, r, top, bands=(0.36, 0.52, 0.66, 0.81), smoke=(1.30, 0.0, 0.95)[i])
    for x in (-2.46, 0.06):  # dormers between them
        _dormer(k, x)
    _loft(k)


def _dormer(k: PotteryKit, x) -> None:
    y, z = -1.52, 3.52
    k.prism(PLASTER, [(x - 0.25, z), (x + 0.25, z), (x + 0.25, z + 0.30), (x, z + 0.50), (x - 0.25, z + 0.30)], y, y + 0.9)
    k.box("daylight", x, y - 0.01, z + 0.20, 0.30, 0.03, 0.26)
    for dx in (-0.15, 0.0, 0.15):
        k.box("cream", x + dx, y - 0.03, z + 0.20, 0.030, 0.03, 0.28)
    for dz in (0.07, 0.20, 0.33):
        k.box("cream", x, y - 0.03, z + dz, 0.33, 0.03, 0.030)
    for s in (-1, 1):
        k.plate(TILE, [(x + s * 0.34, y - 0.10, z + 0.25), (x, y - 0.10, z + 0.53), (x, y + 1.0, z + 0.53), (x + s * 0.34, y + 1.0, z + 0.25)][::1 if s < 0 else -1], 0.06)


def _loft(k: PotteryKit) -> None:
    """Under the gable on the right: patterns of a hundred years on their shelves, and the man who knows them all."""
    x0, x1, ze, zr = LOFT, 5.84, 4.02, 4.66
    cx, w = (x0 + x1) / 2, x1 - x0
    gable = [(x0, DECK), (x1, DECK), (x1, ze), (cx, zr), (x0, ze)]
    k.prism(PLASTER, gable, BACK, BACK + 0.22)
    for s, x in ((-1, x0 + 0.13), (1, x1 - 0.13)):
        k.box("redbrick", x, 0.10, (DECK + ze) / 2, 0.26, 4.4, ze - DECK)
        _brick_end(k, x, FRONT - 0.03, 0.28, DECK + 0.05, ze, ("redbrick", "limestone", "redbrick"), 0.24)
        a, b = (cx + s * (w / 2 + 0.16), ze - 0.06), (cx, zr + 0.02)
        front, back = FRONT - 0.24, 2.5
        corners = [(a[0], front, a[1]), (b[0], front, b[1]), (b[0], back, b[1]), (a[0], back, a[1])]
        # As seen from outside the lower edge runs from back to front on the left slope, and the other way on the right.
        if s < 0:
            k.tiles(corners[3], corners[0], corners[1], corners[2], 7)
        else:
            k.tiles(corners[0], corners[3], corners[2], corners[1], 7)
        k.beam("cream", (a[0], front - 0.03, a[1] - 0.02), (b[0], front - 0.03, b[1] - 0.02), 0.15, 0.06)
        k.beam("timber", (a[0] - s * 0.30, FRONT + 0.03, a[1] + 0.02), (b[0], FRONT + 0.03, b[1] - 0.14), 0.11, 0.10)
    k.box("timber", cx, FRONT + 0.03, ze + 0.02, w - 0.4, 0.10, 0.10)
    k.cyl(TILE, cx, 0.12, zr + 0.07, 0.08, 0.08, 4.8, segs=10, axis="Y")
    k.slab("oak", x0, x1, FRONT, 2.2, DECK + 0.02, 0.05)
    # Shelves of pattern pieces along the back, each of another shape
    y = 1.35
    for h in (0.05, 0.42):
        k.box("oak", cx + 0.25, y, DECK + h, 2.20, 0.34, 0.04)
    for i in range(8):
        x, low, high = cx - 0.72 + i * 0.27, DECK + 0.07, DECK + 0.44
        (ware.jug if i % 2 else ware.vase)(k, x, y - 0.02, low, *((0.95, (BISCUIT, GLAZE, COBALT, BISCUIT)[i // 2]) if i % 2 else (0.30, (GLAZE, BISCUIT, CLAY, COBALT)[i // 2], 0.52)))
        ware.cup(k, x, y - 0.02, high, 1.25, (COBALT, GLAZE, BISCUIT, "weld")[i % 4], ears=(-1, 1))
    for dx in (-1.08, 1.10):
        k.box("oak", cx + 0.25 + dx, y, DECK + 0.38, 0.05, 0.34, 0.74)
    # The modeller at his bench with a cup as large as his head
    top = ware.table(k, cx - 0.50, -1.30, DECK + 0.02, 0.96, d=0.44, h=0.28)
    ware.cup(k, cx - 0.52, -1.36, top, 2.1, CLAY, ears=(-1, 1))
    k.worker(cx - 1.06, -1.14, DECK + 0.02, face=350, pose="work", coat="plum", hat="none", apron="linen", s=0.62)
    k.worker(cx + 0.72, -1.16, DECK + 0.02, face=200, pose="stand", coat="charcoal", hat="topper", holds="paper", s=0.62)
    _lantern(k, cx + 0.16, -1.92, ze - 0.02, drop=0.10)
    # The sign of the firm on the ridge
    _great_sign(k, cx, FRONT + 0.25, zr + 0.06)


def _great_sign(k: PotteryKit, x, y, z) -> None:
    """A cup with two ears, as tall as a boy, in white and blue with a gilt rim."""
    k.box("limestone", x, y, z + 0.05, 0.50, 0.42, 0.14, bevel=0.015)
    at = z + 0.12
    k.lathe(GLAZE, x, y, at, [(0.18, 0), (0.19, 0.04), (0.08, 0.10), (0.20, 0.20), (0.29, 0.36), (0.315, 0.56), (0.28, 0.56), (0.24, 0.40)], segs=22)
    for h, r, t, mat in ((0.03, 0.195, 0.035, "brass"), (0.36, 0.293, 0.09, COBALT), (0.545, 0.322, 0.035, "brass")):
        k.cyl(mat, x, y, at + h, r, r + (0.012 if mat == COBALT else 0.0), t, segs=22)
    for s in (-1, 1):
        ware.loop(k, "brass", x + s * 0.28, y, at + 0.36, 0.17, 0.155, s, 0.030)


# ---- the yard ---------------------------------------------------------------------------------------------------
PIT_X, PIT_R = 6.62, 0.40       # the shaft
GALLERY = (-5.95, -4.55, 7.72)  # its gallery: floor, roof and how far it runs to the right


def _ground(k: PotteryKit) -> None:
    """The street's section as in the other buildings, but with a shaft in it and a gallery that follows the seam of clay."""
    x0, width, y0, y1 = 6.05, 2.90, -2.25, 2.45
    cy, d = (y0 + y1) / 2, y1 - y0
    k.box("cobble", x0 + width / 2, cy, -0.07, width, d, 0.14)
    low, high, far = GALLERY
    layers = [("gravel", -0.14, -0.72), ("earth", -0.72, -1.95), ("clay", -1.95, -3.05), ("gravel", -3.05, -3.50), ("earth", -3.50, -4.35), (MARL, -4.35, high), (MARL, high, low), (MARL, low, -6.25), ("crypt", -6.25, -7.20)]
    edge = lambda z: width * (1.0 - 0.55 * ((-0.14 - z) / 7.06) ** 1.3)
    for mat, top, bottom in layers:
        hh, hollow = top - bottom, (top, bottom) == (high, low)
        right = far if hollow else PIT_X + PIT_R
        shut = bottom < low - 0.01  # below the gallery nothing has been dug
        left_end = PIT_X + PIT_R if shut else PIT_X - PIT_R
        rim = [(x0 + edge(top - hh * j / 5) + (k.rng.uniform(-0.08, 0.08) if 0 < j < 5 else 0.0), top - hh * j / 5) for j in range(6)]
        k.prism(mat, [(x0, top), (left_end, top), (left_end, bottom), (x0, bottom)], y0, y1)
        k.prism(mat, [(right, top)] + rim + [(right, bottom)], y0, y1)
        for _ in range(int(2 + hh * 5)):
            x = k.rng.uniform(right + 0.08, max(right + 0.1, x0 + edge(bottom) - 0.1))
            k.ball("limestone" if mat != "crypt" else "soot", x, y0, top - k.rng.uniform(0.1, 0.9) * hh, k.rng.uniform(0.03, 0.07), sz=0.65, detail=1, smooth=False)
    # What one sees in the hole: its back in the dark, props and a roof of boards
    k.box("#5D4D40", PIT_X, y0 + 1.05, (high - 0.14) / 2, 2 * PIT_R, 0.05, -high)
    k.box("#5D4D40", (PIT_X - PIT_R + far) / 2, y0 + 1.25, (low + high) / 2, far - PIT_X + PIT_R, 0.05, high - low)
    k.box(MARL, (PIT_X - PIT_R + far) / 2, y0 + 0.62, low - 0.03, far - PIT_X + PIT_R, 1.24, 0.06)


def _pit(k: PotteryKit) -> None:
    low, high, far = GALLERY
    y0 = -2.25
    n = 9
    for i in range(n):  # the shaft is lined with boards
        z = -0.30 - i * (-0.30 - high) / (n - 1)
        for s in (-1, 1):
            k.box("oak", PIT_X + s * (PIT_R - 0.03), y0 + 0.45, z, 0.06, 0.95, 0.14)
        k.box("timber", PIT_X, y0 + 0.98, z, 2 * PIT_R, 0.05, 0.10)
    k.ladder((PIT_X + 0.20, y0 + 0.82, low), (PIT_X + 0.20, y0 + 0.82, 0.30), w=0.22, rungs=26)
    # Props and a cap
    for x in (PIT_X + PIT_R + 0.03, far - 0.10):
        k.box("timber", x, y0 + 0.20, (low + high) / 2, 0.11, 0.11, high - low)
    k.box("oak", (PIT_X + PIT_R + far) / 2, y0 + 0.20, high - 0.07, far - PIT_X - PIT_R + 0.10, 0.22, 0.10)
    # The pitman cuts the clay from the face, and his lamp
    k.worker(far - 0.42, y0 + 0.62, low, face=8, pose="work", coat="madder", legs="umber", hat="cap", s=0.80)
    k.beam("timber", (far - 0.30, y0 + 0.55, low + 0.50), (far + 0.02, y0 + 0.50, low + 0.86), 0.035)
    k.beam("iron", (far - 0.06, y0 + 0.50, low + 0.96), (far + 0.08, y0 + 0.50, low + 0.70), 0.05)
    ware.heap(k, CLAY, far - 0.20, y0 + 0.34, low, 0.24, 0.20, n=14, grain=0.07)
    _lantern(k, PIT_X + PIT_R + 0.24, y0 + 0.30, high - 0.10, drop=0.08)
    k.light(PIT_X + PIT_R + 0.24, y0 + 0.05, high - 0.40, 10, r=0.12)
    # A bucket on its way up
    k.tube("rope", [(PIT_X - 0.13, y0 + 0.42, -3.10), (PIT_X - 0.13, y0 + 0.42, 0.78)], 0.016, segs=6)
    k.cyl("timber", PIT_X - 0.13, y0 + 0.42, -3.34, 0.13, 0.17, 0.30, segs=12)
    k.cyl("iron", PIT_X - 0.13, y0 + 0.42, -3.27, 0.165, 0.170, 0.035, segs=12)
    ware.heap(k, CLAY, PIT_X - 0.13, y0 + 0.42, -3.20, 0.15, 0.12, n=8, grain=0.06)
    # The windlass over the shaft
    k.box("coal", PIT_X, y0 + 0.45, 0.004, 2 * PIT_R, 0.86, 0.012)
    for s in (-1, 1):
        k.box("oak", PIT_X + s * 0.45, y0 + 0.42, 0.06, 0.09, 1.00, 0.12)
        for dy in (-0.28, 0.28):
            k.beam("oak", (PIT_X + s * 0.45, y0 + 0.42 + dy, 0.10), (PIT_X + s * 0.45, y0 + 0.42, 0.88), 0.065)
    k.cyl(ware.PALE_OAK, PIT_X, y0 + 0.42, 0.82, 0.10, 0.10, 0.84, segs=14, axis="X")
    for i in range(5):
        k.cyl("rope", PIT_X - 0.20 + 0.035 * i, y0 + 0.42, 0.82, 0.118, 0.118, 0.026, segs=12, axis="X")
    k.tube("iron", [(PIT_X + 0.42, y0 + 0.42, 0.82), (PIT_X + 0.56, y0 + 0.42, 0.82), (PIT_X + 0.56, y0 + 0.26, 0.98), (PIT_X + 0.74, y0 + 0.26, 0.98)], 0.022, segs=6)
    k.worker(PIT_X + 0.92, y0 + 0.50, 0.0, face=188, pose="work", coat="indigo", hat="cap", apron="tan")


def _yard(k: PotteryKit) -> None:
    _ground(k)
    _pit(k)
    # The oven in the yard, with its door and a fire on either side
    x, y, r = 7.72, 1.22, 1.06
    _bottle(k, x, y, 0.0, r, 4.86, smoke=0.72)
    k.cyl("limestone", x, y, 0.08, r + 0.10, r + 0.08, 0.16, segs=24)
    front = y - r * 1.04
    arc = [(x + math.cos(math.pi * i / 10) * 0.27, 0.92 + math.sin(math.pi * i / 10) * 0.27) for i in range(11)]
    k.prism("coal", [(x - 0.27, 0.16), (x + 0.27, 0.16)] + arc, front - 0.03, front + 0.25)
    ak.add_arch_ring(k.bm("limestone"), x, front - 0.04, 0.92, 0.27, 0.27, 0.09, 0.12, segs=9)
    for s in (-1, 1):
        k.box("limestone", x + s * 0.315, front - 0.04, 0.53, 0.09, 0.12, 0.76)
    ware.bung(k, x - 0.02, front + 0.02, 0.16, 4, r=0.18)
    k.sign("No 4", x, front - 0.06, 1.56, 0.52, h=0.22, board="cream", ink=COBALT, size=0.16)
    # What is carted in and what is thrown away
    ware.heap(k, CLAY, 8.50, 0.02, 0.0, 0.34, 0.34, n=26)
    k.worker(8.02, -0.34, 0.0, face=20, pose="push", coat="weld", legs="umber", hat="cap", apron="linen")
    k.beam("timber", (8.16, -0.36, 0.86), (8.40, -0.22, 0.26), 0.035)
    k.worker(6.50, 0.22, 0.0, face=10, pose="carry", coat="rose", legs="umber", hat="cap")
    for i, (dx, dy) in enumerate(((0.0, 0.0), (0.30, -0.05), (0.60, 0.02))):
        ware.jug(k, 8.12 + dx, -1.78 + dy, 0.0, 1.35, (BISCUIT, COBALT, SAGGAR)[i], side=(-1, 1, 1)[i])
    ware.shards(k, 7.74, -1.72, 0.0, 0.16, 5)


# ------------------------------------------------------------------------------------------------------------------
def build_district_cutaway(coll) -> None:
    # CH14_FLOORS=_ch14_clay builds that floor alone, for a quick look.
    wanted = [f for f in os.environ.get("CH14_FLOORS", "").split(",") if f] or FLOORS
    k = PotteryKit(coll, "Ch14_Shell")
    _shell(k)
    _roof(k)
    _yard(k)
    k.finish()
    for name, z in zip(FLOORS, coords.FLOOR_ZS):
        if name not in wanted or not (pathlib.Path(__file__).parent / f"{name}.py").exists():
            continue
        k = PotteryKit(coll, f"Ch14{name[5:].title()}")
        importlib.import_module(f"district_cutaways.{name}").build(k, z)
        k.finish()
