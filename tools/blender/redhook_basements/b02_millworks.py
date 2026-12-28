"""Red Hook B2, Sifting Millworks: cotton preparation and spinning.

A cream and duck-egg fireproof mill floor on red quarry tiles, white with fly. Raw cotton goes round the stations of
`coords.ROOM_XY` in the order of the trade:

    back row, left to right     bale breaker, scutcher, carding engine, drawing frame
    front row, right to left    roving frame, ring frame, reeling swift, bundling press

The hero is the spinning mule on the stage behind them: ninety cops on one long carriage, the yarn drawn out from
the rollers and the creel of rovings above.
"""

from __future__ import annotations

import math
import pathlib
import sys

_BLENDER_DIR = str(pathlib.Path(__file__).resolve().parent.parent)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import coords as C
from district_cutaways import _arch_kit as ak
from shell import cog, inlay, inlay_front, inlay_top

F = C.SLOT1_Z_FLOOR + 0.05  # top of the tiles
D = F + 0.70                # top of the mule stage
X0, X1, Y0, Y1 = C.SLOT1_X_MIN, C.SLOT1_X_MAX, C.SLOT1_Y_MIN, C.SLOT1_Y_MAX
STAGE_Y = 1.14              # near edge of the stage
COTTON = "#F7F1E2"
CREAM = "#EFE0BE"
DUCK = "#7FA8A0"
BLACK = "#71826A"           # olive machine green
SHAFT_Y, SHAFT_Z = 0.12, F + 2.36


def _room(k) -> None:
    k.box("#BE7A5C", 0, (Y0 + STAGE_Y) / 2, F - 0.04, X1 - X0, STAGE_Y - Y0, 0.08)
    for i in range(18):
        for j in range(5):
            if (i + j) % 2:
                inlay_top(k, "#D39A78" if (i * 5 + j * 3) % 4 else "#A9664B", X0 + 0.32 + i * 0.6, Y0 + 0.40 + j * 0.6, F, 0.58, 0.58)
    # Cream wall with a duck-egg band, brick jack arches springing from iron beams
    k.box(CREAM, 0, Y1 - 0.03, F + 1.45, X1 - X0, 0.06, 2.9)
    k.box(DUCK, 0, Y1 - 0.075, F + 1.93, X1 - X0, 0.03, 0.10)
    # The stage
    k.box("oak", 0, (STAGE_Y + Y1) / 2, D - 0.05, X1 - X0, Y1 - STAGE_Y, 0.10)
    k.box(DUCK, 0, STAGE_Y - 0.02, D - 0.08, X1 - X0, 0.06, 0.16)
    k.box("#C98B6C", 0, STAGE_Y + 0.10, F + 0.27, X1 - X0, 0.10, 0.54)
    for i in range(9):
        k.box(DUCK, -5.2 + i * 1.3, STAGE_Y, F + 0.27, 0.14, 0.12, 0.54)
    # Fly on the floor
    for x, y, r in ((-4.9, 0.05, 0.20), (-2.55, -0.20, 0.15), (-0.15, 0.10, 0.13), (2.45, -0.05, 0.16), (5.0, 0.10, 0.18), (0.05, -1.80, 0.12), (2.45, -1.82, 0.13)):
        k.ball(COTTON, x, y, F, r, sx=1.5, sz=0.32, detail=1)


def _belt(k, x, y, z, r=0.15, pulley=0.20) -> None:
    k.cyl("oak", x, SHAFT_Y, SHAFT_Z, pulley, pulley, 0.16, segs=18, axis="X")
    k.cyl("oak", x, y, z, r, r, 0.14, segs=16, axis="X")
    for s in (-1, 1):
        k.beam("tan", (x, SHAFT_Y + s * pulley, SHAFT_Z), (x, y + s * r, z), 0.11, 0.018)


def _overhead(k) -> None:
    k.cyl("brass", 0, SHAFT_Y, SHAFT_Z, 0.055, 0.055, X1 - X0 - 0.1, segs=10, axis="X")
    for x in (-5.0, -2.42, 0.0, 2.42, 5.0):
        k.box(DUCK, x, SHAFT_Y, SHAFT_Z + 0.30, 0.13, 0.13, 0.42)
        k.box(DUCK, x, SHAFT_Y, SHAFT_Z, 0.22, 0.22, 0.18, bevel=0.02)
    for x, y, z in ((-0.28, 0.72, F + 0.62), (2.16, 0.72, F + 0.50), (0.24, -0.88, F + 0.34), (4.64, -0.88, F + 0.34)):
        _belt(k, x, y, z)


def _mule(k) -> None:
    """The hero: Crompton's mule with its carriage half way out."""
    xa, xb = -4.95, 4.55
    cx, w = (xa + xb) / 2, xb - xa
    yc, yr = 1.50, 1.96        # carriage and roller beam
    red = "#A5483A"
    # Creel of rovings
    k.box("#8C6A48", cx, 2.06, D + 1.02, w, 0.05, 0.66)
    for z in (0.70, 0.98):
        k.box("oak", cx, 2.00, D + z, w, 0.16, 0.05)
    n = 34
    for i in range(n):
        x = xa + 0.16 + i * (w - 0.32) / (n - 1)
        if abs(x) < 0.52:
            continue
        for z, m in ((0.70, COTTON), (0.98, "#F3D9C4" if i % 2 else COTTON)):
            k.cyl(m, x, 1.96, D + z + 0.13, 0.095, 0.075, 0.20, segs=9)
    # Roller beam and yarn
    k.box("brass", cx, yr - 0.02, D + 0.60, w, 0.14, 0.12, bevel=0.015)
    for sx0, sx1 in ((xa, -0.45), (0.45, xb)):
        lo, hi = (yc - 0.02, D + 0.40), (yr - 0.10, D + 0.60)
        k.sheet(COTTON, (sx0, lo[0], lo[1]), (sx1, lo[0], lo[1]), (sx1, hi[0], hi[1]), (sx0, hi[0], hi[1]), nx=1, nz=1)
        m = int((sx1 - sx0) / 0.125)
        for i in range(1, m):
            x = sx0 + i * (sx1 - sx0) / m
            inlay(k, "#A98E6A", [(x - 0.016, lo[0], lo[1]), (x + 0.016, lo[0], lo[1]), (x + 0.012, hi[0], hi[1]), (x - 0.012, hi[0], hi[1])], proud=0.004, sunk=0.010)
        # Cops on their spindles
        m = int((sx1 - sx0) / 0.17)
        for i in range(m):
            x = sx0 + (i + 0.5) * (sx1 - sx0) / m
            k.lathe(COTTON if i % 6 else "#E9B9A0", x, yc - 0.10, D + 0.21, [(0.045, 0.0), (0.070, 0.06), (0.055, 0.17), (0.012, 0.31)], segs=8)
    # Carriage on its rails
    k.box(red, cx, yc - 0.05, D + 0.145, w, 0.34, 0.15, bevel=0.015)
    inlay_front(k, "weld", cx, yc - 0.22, D + 0.145, w - 0.2, 0.035)
    for x in (-4.6, -3.1, -1.5, 1.5, 3.0, 4.3):
        k.box("iron", x, 1.62, D + 0.015, 0.09, 0.90, 0.03)
        k.cyl("iron", x, yc - 0.20, D + 0.07, 0.075, 0.075, 0.07, segs=14, axis="Y")
    # Headstock with its rim wheel, quadrant and driving belt
    k.box(BLACK, 0, 1.72, D + 0.56, 0.80, 0.50, 1.12, bevel=0.02)
    cog(k, "#A5483A", 0, 1.42, D + 0.80, 0.33, t=0.09, teeth=0, spokes=6)
    cog(k, "brass", -0.24, 1.42, D + 0.38, 0.17, t=0.08, teeth=11, spokes=4)
    cog(k, "brass", 0.20, 1.40, D + 0.36, 0.20, t=0.08, teeth=12, spokes=4)
    # Minder and piecer
    k.worker(-2.35, 1.16, D, face=75, pose="work", coat="#8FB0CE", hat="cap", apron="linen")
    k.worker(2.62, 1.16, D, face=105, pose="work", coat="#D99A8C", skirt=True, hat="none", apron="cream")


def _bale_breaker(k) -> None:
    """Room 0: a bale torn open and fed up a spiked lattice into the breaker."""
    x, y = -2.98, 0.62
    k.box("#5B8391", x + 0.10, y, F + 0.60, 0.92, 0.72, 1.20, bevel=0.02)
    k.box("#3E5A66", x + 0.10, y, F + 1.23, 1.02, 0.80, 0.08, bevel=0.015)
    inlay_front(k, "coal", x + 0.10, y - 0.36, F + 0.88, 0.70, 0.46)
    for dx, r in ((-0.12, 0.17), (0.24, 0.13)):
        k.cyl("brass", x + dx, y - 0.37, F + 0.88, r, r, 0.05, segs=12, axis="Y")
        for i in range(8):
            a = math.radians(45 * i)
            k.box("iron", x + dx + math.cos(a) * r, y - 0.385, F + 0.88 + math.sin(a) * r, 0.07, 0.03, 0.05, rot=(0, -a, 0))
    # Feed lattice
    k.beam("oak", (x - 1.02, y, F + 0.30), (x - 0.34, y, F + 1.08), 0.60, 0.09)
    for i in range(5):
        t = i / 4.0
        k.box("timber", x - 1.02 + 0.66 * t - 0.05, y, F + 0.36 + 0.76 * t, 0.05, 0.60, 0.06, rot=(0, math.radians(-48), 0))
    for dx, dz, r in ((-0.86, 0.62, 0.17), (-0.64, 0.88, 0.16), (-0.44, 1.12, 0.14)):
        k.ball(COTTON, x + dx, y - 0.05, F + dz, r, sy=1.6, detail=1)
    # The opened bale
    k.box(COTTON, -4.98, 0.86, F + 0.32, 0.62, 0.50, 0.64, bevel=0.06)
    k.box("rope", -4.98, 0.86, F + 0.20, 0.66, 0.53, 0.06)
    for dx, dz in ((-0.14, 0.68), (0.12, 0.72), (0.02, 0.80)):
        k.ball(COTTON, -4.98 + dx, 0.82, F + dz, 0.17, detail=1)
    k.worker(-4.62, 0.36, F, face=30, pose="work", coat="tan", hat="cap")


def _scutcher(k) -> None:
    """Room 1: the scutcher beats and fans the cotton into a thick white lap."""
    y = 0.70
    yf = y - 0.35
    k.box(BLACK, -1.17, y, F + 0.24, 1.70, 0.62, 0.48, bevel=0.02)
    k.cyl(BLACK, -1.47, y, F + 0.56, 0.38, 0.38, 0.66, segs=26, axis="Y")
    k.cyl("brass", -1.47, yf + 0.01, F + 0.56, 0.24, 0.24, 0.04, segs=20, axis="Y")
    for i in range(3):
        a = math.radians(120 * i + 20)
        c, s = math.cos(a), math.sin(a)
        inlay(k, "coal", [(-1.47 + 0.20 * (u * c - v * s), yf - 0.01, F + 0.56 + 0.20 * (u * s + v * c)) for u, v in ((0.0, -0.18), (0.95, -0.18), (0.95, 0.18), (0.0, 0.18))])
    k.cyl(BLACK, -0.91, y, F + 0.52, 0.24, 0.24, 0.64, segs=22, axis="Y")
    k.box("tan", -1.98, y, F + 0.44, 0.46, 0.56, 0.07)
    k.ball(COTTON, -1.98, y, F + 0.50, 0.17, sx=1.3, sy=1.5, sz=0.6, detail=1)
    # The lap: a roll of felted cotton
    k.cyl(COTTON, -0.45, y, F + 0.70, 0.29, 0.29, 0.62, segs=24, axis="Y")
    for r in (0.21, 0.13):
        k.cyl("#E4D7BC" if r > 0.2 else COTTON, -0.45, y - 0.312 - (0.21 - r) * 0.1, F + 0.70, r, r, 0.02, segs=20, axis="Y")
    k.cyl("iron", -0.45, y - 0.32, F + 0.70, 0.05, 0.05, 0.08, segs=10, axis="Y")
    k.beam(BLACK, (-0.45, yf, F + 0.40), (-0.45, yf, F + 0.66), 0.12, 0.06)


def _carding_engine(k) -> None:
    """Room 2: the great wire-clothed cylinder under its flats, combing the lap into a sliver."""
    x, y = 1.18, 0.70
    yf = y - 0.34
    z, r = F + 0.60, 0.46
    green = "#5E8273"
    k.box(green, x, y, F + 0.10, 1.86, 0.70, 0.20, bevel=0.015)
    k.cyl("#D8CDB4", x, y, z, r, r, 0.60, segs=32, axis="Y")
    ak.add_gear(k.bm(green), x, yf, z, r + 0.01, 0.07, teeth=0, spokes=6, axis="Y")
    for i in range(8):
        a = math.radians(32 + i * 16.5)
        k.box("mahogany", x + math.cos(a) * (r + 0.05), y, z + math.sin(a) * (r + 0.05), 0.07, 0.66, 0.115, rot=(0, -a, 0))
    k.cyl("brass", x - 0.62, y, F + 0.42, 0.17, 0.17, 0.64, segs=18, axis="Y")
    k.cyl("#D8CDB4", x + 0.66, y, F + 0.48, 0.23, 0.23, 0.60, segs=22, axis="Y")
    k.cyl(green, x + 0.66, yf, F + 0.48, 0.09, 0.09, 0.08, segs=12, axis="Y")
    k.cyl(COTTON, x - 0.86, y, F + 0.72, 0.20, 0.20, 0.62, segs=20, axis="Y")
    k.cyl("#E4D7BC", x - 0.86, y - 0.315, F + 0.72, 0.11, 0.11, 0.02, segs=16, axis="Y")
    # Sliver into its can
    k.tube(COTTON, [(x + 0.88, y - 0.10, F + 0.56), (x + 1.02, y - 0.16, F + 0.82), (x + 1.12, y - 0.22, F + 0.58)], 0.055)
    k.cyl("#B9B4A6", x + 1.14, y - 0.22, F + 0.27, 0.15, 0.15, 0.54, segs=16)
    k.cyl(COTTON, x + 1.14, y - 0.22, F + 0.55, 0.13, 0.13, 0.04, segs=14)
    k.worker(0.10, 0.30, F, face=45, pose="work", coat="moss", hat="bowler", apron="linen")


def _drawing_frame(k) -> None:
    """Room 3: slivers from many cans drawn together between rollers."""
    x, y = 3.72, 0.82
    red = "#8E4B3C"
    k.box(red, x, y + 0.06, F + 0.74, 1.90, 0.40, 0.18, bevel=0.02)
    for s in (-1, 1):
        k.box(red, x + s * 0.88, y + 0.06, F + 0.33, 0.15, 0.36, 0.66)
    k.cyl("brass", x, y - 0.12, F + 0.88, 0.055, 0.055, 1.80, segs=10, axis="X")
    k.cyl("brass", x, y + 0.08, F + 0.90, 0.075, 0.075, 1.80, segs=10, axis="X")
    k.box("mahogany", x, y + 0.04, F + 1.02, 1.80, 0.26, 0.08, bevel=0.012)
    for i in range(6):
        cx = x - 0.80 + i * 0.32
        k.cyl("#B9B4A6", cx, y - 0.34, F + 0.26, 0.135, 0.135, 0.52, segs=14)
        k.cyl("brass", cx, y - 0.34, F + 0.47, 0.142, 0.142, 0.05, segs=14)
        k.cyl(COTTON, cx, y - 0.34, F + 0.53, 0.115, 0.115, 0.05, segs=12)
        k.tube(COTTON, [(cx, y - 0.34, F + 0.55), (cx + 0.02, y - 0.20, F + 0.90)], 0.045)
    k.worker(5.02, 0.42, F, face=160, pose="work", coat="#9A7090", skirt=True, hat="bonnet", apron="cream")


def _bobbin_row(k, x, y, z, n, pitch, r, h, mats, flyer=False) -> None:
    for i in range(n):
        cx = x + (i - (n - 1) / 2) * pitch
        k.cyl(mats[i % len(mats)], cx, y, z + h / 2, r, r, h, segs=12)
        if flyer:
            k.beam("iron", (cx - r - 0.02, y - 0.01, z + 0.02), (cx - r - 0.02, y - 0.01, z + h + 0.07), 0.035)
            k.beam("iron", (cx + r + 0.02, y - 0.01, z + 0.02), (cx + r + 0.02, y - 0.01, z + h + 0.07), 0.035)
            k.beam("iron", (cx - r - 0.03, y - 0.01, z + h + 0.07), (cx + r + 0.03, y - 0.01, z + h + 0.07), 0.045)


def _roving_frame(k) -> None:
    """Room 4: the flyer frame, twisting sliver into soft roving on fat bobbins."""
    x, y = 3.62, -0.95
    g = "#4F7280"
    k.box(g, x, y, F + 0.13, 1.72, 0.60, 0.26, bevel=0.02)
    inlay_front(k, "weld", x, y - 0.30, F + 0.13, 1.50, 0.05)
    for s in (-1, 1):
        k.box(g, x + s * 0.86, y, F + 0.42, 0.16, 0.56, 0.84, bevel=0.02)
        k.cyl("brass", x + s * 0.86, y - 0.29, F + 0.55, 0.12, 0.12, 0.05, segs=14, axis="Y")
    k.box("brass", x, y - 0.05, F + 0.28, 1.56, 0.40, 0.04)
    _bobbin_row(k, x, y - 0.16, F + 0.30, 5, 0.31, 0.095, 0.26, (COTTON, "#F3D9C4"), flyer=True)
    k.cyl("brass", x, y + 0.12, F + 0.82, 0.07, 0.07, 1.60, segs=10, axis="X")
    k.box("mahogany", x, y + 0.16, F + 0.74, 1.60, 0.16, 0.07)
    k.worker(4.98, -1.42, F, face=160, pose="work", coat="teal", skirt=True, hat="none", apron="cream")


def _ring_frame(k) -> None:
    """Room 5: the new American ring frame: rovings on top, coloured tubes of finished yarn below."""
    x, y = 1.18, -0.95
    g = "#A5483A"
    for s in (-1, 1):
        k.box(g, x + s * 0.80, y, F + 0.42, 0.14, 0.46, 0.84, bevel=0.02)
    k.box(g, x, y, F + 0.12, 1.50, 0.44, 0.24, bevel=0.02)
    k.box("brass", x, y - 0.12, F + 0.26, 1.46, 0.24, 0.05)
    _bobbin_row(k, x, y - 0.14, F + 0.285, 9, 0.165, 0.052, 0.24, ("weld", COTTON, "#6FA3A2", COTTON))
    k.box("brass", x, y - 0.02, F + 0.61, 1.50, 0.14, 0.08, bevel=0.012)
    k.box("oak", x, y + 0.06, F + 0.82, 1.62, 0.26, 0.05)
    _bobbin_row(k, x, y + 0.04, F + 0.845, 7, 0.215, 0.075, 0.18, (COTTON,))
    k.box("rope", 2.36, -1.62, F + 0.16, 0.50, 0.34, 0.32, bevel=0.02)
    for i, m in enumerate(("weld", COTTON, "#6FA3A2")):
        k.cyl(m, 2.22 + i * 0.13, -1.62, F + 0.36, 0.06, 0.05, 0.22, segs=8, rot=(0.4 * (-1) ** i, 0.3, 0))
    k.worker(2.34, -1.00, F, face=170, pose="work", coat="charcoal", hat="cap", apron="tan")


def _reeling(k) -> None:
    """Room 6: yarn wound into hanks on a six-armed swift."""
    x, y, z = -1.20, -0.95, F + 0.60
    for s in (-1, 1):
        k.beam("oak", (x + s * 0.74, y - 0.30, F), (x + s * 0.74, y, z + 0.03), 0.11)
        k.beam("oak", (x + s * 0.74, y + 0.30, F), (x + s * 0.74, y, z + 0.03), 0.11)
        for i in range(3):
            a = math.radians(60 * i + 15)
            k.beam("oak", (x + s * 0.58, y - math.cos(a) * 0.36, z - math.sin(a) * 0.36), (x + s * 0.58, y + math.cos(a) * 0.36, z + math.sin(a) * 0.36), 0.08, 0.05)
    k.cyl("iron", x, y, z, 0.04, 0.04, 1.66, segs=8, axis="X")
    for i, m in enumerate((COTTON, "#E9B9A0", COTTON, "#B9D0C8", COTTON)):
        k.cyl(m, x - 0.42 + i * 0.21, y, z, 0.35, 0.35, 0.15, segs=6, axis="X", rot=(math.radians(15), 0, 0))
    k.beam("iron", (x + 0.84, y, z), (x + 0.84, y - 0.20, z + 0.12), 0.06)
    k.cyl("oak", x + 0.90, y - 0.20, z + 0.12, 0.04, 0.04, 0.16, segs=8, axis="X")
    k.worker(-0.10, -1.32, F, face=160, pose="work", coat="indigo", skirt=True, hat="bonnet", apron="cream")


def _bundling_press(k) -> None:
    """Room 7: hanks squeezed into ten-pound bundles, papered in blue and carted off."""
    x, y = -3.98, -0.92
    k.box("oak", x, y, F + 0.16, 0.96, 0.62, 0.32, bevel=0.02)
    for s in (-1, 1):
        k.box("#4F7280", x + s * 0.42, y, F + 0.68, 0.13, 0.20, 0.86)
    k.box("#4F7280", x, y, F + 1.12, 1.04, 0.26, 0.15, bevel=0.02)
    k.box(COTTON, x, y, F + 0.46, 0.66, 0.50, 0.28, bevel=0.03)
    for i in range(3):
        k.box("rope", x - 0.20 + i * 0.20, y, F + 0.46, 0.045, 0.53, 0.30)
    k.box("oak", x, y, F + 0.65, 0.72, 0.54, 0.09, bevel=0.012)
    k.cyl("brass", x, y, F + 0.96, 0.075, 0.075, 0.56, segs=10)
    k.wheel("brass", x, y, F + 1.28, 0.30, t=0.06, spokes=5, axis="Z")
    for bx, by, bz, m in ((-2.34, -1.60, 0.0, "#5F86B8"), (-2.82, -1.60, 0.0, COTTON), (-2.58, -1.56, 0.24, "#5F86B8")):
        k.box(m, bx, by, F + bz + 0.12, 0.44, 0.40, 0.24, bevel=0.025)
        k.box("rope", bx, by, F + bz + 0.12, 0.05, 0.42, 0.255)
    k.worker(-3.20, -1.20, F, face=165, pose="work", coat="umber", hat="cap", apron="linen")


def build_b02(coll=None):
    """Build the cotton spinning floor into `coll` (slot 1)."""
    from victorian_kit import Kit

    if coll is None:
        coll = C.get_or_create_collection(C.COLL_Z1, clear=True)
    k = Kit(coll, "B02")
    _room(k)
    _overhead(k)
    _mule(k)
    _bale_breaker(k)
    _scutcher(k)
    _carding_engine(k)
    _drawing_frame(k)
    _roving_frame(k)
    _ring_frame(k)
    _reeling(k)
    _bundling_press(k)
    k.finish()
    return coll


if __name__ == "__main__":
    build_b02()
