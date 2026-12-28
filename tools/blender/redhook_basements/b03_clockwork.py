"""Red Hook B3, the Clockwork Loom-Crypt: makers of clocks, watches, instruments and calculating engines.

A panelled showroom-workshop with bottle-green paper, parquet and green-shaded lamps, everything in it brass and
mahogany. Round the stations of `coords.ROOM_XY` a movement is cut, turned, assembled and given its face:

    back row, left to right     wheel-cutting engine, turret clock on test, the Difference Engine, card-cutting piano
    front row, right to left    dial painter, escapement bench, instrument engraver, treadle lathe

The hero is the Difference Engine: five columns of figure wheels in a brass frame, the last one still being fitted.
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

F = C.SLOT1_Z_FLOOR + 0.05
X0, X1, Y0, Y1 = C.SLOT1_X_MIN, C.SLOT1_X_MAX, C.SLOT1_Y_MIN, C.SLOT1_Y_MAX
WALL = Y1 - 0.08
PAPER, PAPER_LIT = "#557A66", "#658B75"
STEEL = "#9AA5AB"


def _room(k) -> None:
    # Parquet in two woods, laid as lozenges
    k.box("#A56F42", 0, (Y0 + Y1) / 2, F - 0.04, X1 - X0, Y1 - Y0, 0.08)
    for i in range(12):
        for j in range(5):
            x, y = -4.95 + i * 0.90, -1.50 + j * 0.80
            inlay_top(k, "#C79258" if (i + j) % 2 else "#7D4B2C", x, y, F, 0.84, 0.74, lozenge=True)
    # Turkey carpet down the middle
    k.box("#8E3A34", 0.0, 0.06, F + 0.012, 9.4, 0.46, 0.03)
    inlay_top(k, "#2F4A5E", 0.0, 0.06, F + 0.027, 9.1, 0.32, soft=True)
    for i in range(15):
        inlay_top(k, "weld" if i % 2 else "rose", -4.2 + i * 0.6, 0.06, F + 0.032, 0.40, 0.24, lozenge=True, soft=True)
    # Paper over a panelled dado
    k.box(PAPER, 0, Y1 - 0.04, F + 1.45, X1 - X0, 0.08, 2.9)
    for i in range(27):
        inlay_front(k, PAPER_LIT, -5.2 + i * 0.4, WALL, F + 1.60, 0.17, 1.30)
        inlay_front(k, "weld", -5.0 + i * 0.4, WALL, F + 1.22 + 0.36 * (i % 2), 0.09, 0.14, lozenge=True)
    k.box("#7D5638", 0, WALL - 0.03, F + 0.46, X1 - X0, 0.06, 0.92)
    k.box("mahogany", 0, WALL - 0.06, F + 0.93, X1 - X0, 0.12, 0.09, bevel=0.015)
    for i in range(12):
        inlay_front(k, "#9A6E48", -4.95 + i * 0.9, WALL - 0.06, F + 0.48, 0.66, 0.60)
    for x in (-5.28, -2.42, -0.02, 2.62, 5.28):
        k.box("mahogany", x, WALL - 0.05, F + 1.45, 0.20, 0.14, 2.9, bevel=0.015)
        k.box("brass", x, WALL - 0.08, F + 1.80, 0.28, 0.18, 0.09, bevel=0.015)


def _dial(k, x, y, z, r, hands=(10, 2), marks=12) -> None:
    """Enamel clock face towards the viewer."""
    k.cyl("brass", x, y, z, r, r, 0.06, segs=26, axis="Y")
    k.cyl("paper", x, y - 0.03, z, r * 0.84, r * 0.84, 0.03, segs=26, axis="Y")
    for i in range(marks):
        a = 2 * math.pi * i / marks
        c, s = math.sin(a), math.cos(a)
        u, w = r * 0.70, r * 0.10
        inlay(k, "coal", [(x + c * (u - w) - s * w * 0.55, y - 0.045, z + s * (u - w) + c * w * 0.55), (x + c * (u + w) - s * w * 0.55, y - 0.045, z + s * (u + w) + c * w * 0.55), (x + c * (u + w) + s * w * 0.55, y - 0.045, z + s * (u + w) - c * w * 0.55), (x + c * (u - w) + s * w * 0.55, y - 0.045, z + s * (u - w) - c * w * 0.55)])
    for h, ln in zip(hands, (0.42, 0.62)):
        a = 2 * math.pi * h / 12
        k.beam("coal", (x, y - 0.06, z), (x + math.sin(a) * r * ln, y - 0.06, z + math.cos(a) * r * ln), max(0.02, r * 0.09), 0.012)


def _regulator(k, x, z0, h, hands, wood="mahogany") -> None:
    """Glazed wall regulator with its pendulum."""
    y = WALL - 0.10
    k.box(wood, x, y, z0 + h / 2, 0.40, 0.18, h, bevel=0.015)
    inlay_front(k, "#2E2A28", x, y - 0.09, z0 + h * 0.34, 0.25, h * 0.46)
    k.beam("brass", (x, y - 0.11, z0 + h * 0.62), (x + 0.04, y - 0.11, z0 + h * 0.24), 0.025)
    k.cyl("brass", x + 0.04, y - 0.12, z0 + h * 0.23, 0.075, 0.075, 0.03, segs=16, axis="Y")
    _dial(k, x, y - 0.10, z0 + h - 0.20, 0.165, hands, marks=4)
    k.lathe(wood, x, y, z0 + h, [(0.24, 0.0), (0.20, 0.05), (0.06, 0.12), (0.03, 0.20)], segs=4)


def _wall_goods(k) -> None:
    _regulator(k, -1.90, F + 0.98, 0.92, (10, 2))
    _regulator(k, -1.18, F + 0.92, 0.98, (1, 7), wood="walnut")
    _regulator(k, -0.50, F + 0.98, 0.92, (4, 11))
    # Barometer, thermometer and a globe on a bracket at the ends
    k.box("walnut", -2.90, WALL - 0.05, F + 1.42, 0.16, 0.08, 0.86, bevel=0.02)
    k.gauge(-2.90, WALL - 0.12, F + 1.24, r=0.17)
    k.shelf(-4.45, 2.0, F + 0.98, w=1.15, h=0.86, d=0.20, rows=2, goods="boxes", mat="mahogany")
    for x in (-3.6, -1.2, 1.2, 3.6):
        if x != 1.2:
            k.beam("brass", (x, -0.25, F + 2.30), (x, -0.25, F + 2.80), 0.035)
            k.lathe("#2F6B52", x, -0.25, F + 2.18, [(0.27, 0.0), (0.20, 0.08), (0.05, 0.13)], segs=16)
            k.ball("glow", x, -0.25, F + 2.17, 0.10, detail=1)


def _wheel_cutter(k) -> None:
    """Room 0: the dividing plate of the wheel-cutting engine, big as a table."""
    x, y = -3.62, 1.02
    k.lathe("mahogany", x, y, F, [(0.50, 0.0), (0.50, 0.08), (0.16, 0.20), (0.13, 0.56), (0.24, 0.66)], segs=18)
    k.cyl("brass", x, y, F + 0.71, 0.80, 0.80, 0.09, segs=36)
    for r, n in ((0.66, 30), (0.50, 22)):
        for i in range(n):
            a = 2 * math.pi * i / n
            inlay_top(k, "coal", x + math.cos(a) * r, y + math.sin(a) * r, F + 0.755, 0.045, 0.045)
    k.cyl(STEEL, x, y, F + 0.95, 0.06, 0.06, 0.44, segs=12)
    # The wheel being cut and the cutter frame leaning over it
    cog(k, "brass", x, y, F + 1.18, 0.30, t=0.08, teeth=20, spokes=5, axis="Z")
    for s in (-1, 1):
        k.beam("#3F5A66", (x + s * 0.20 + 0.62, y + 0.30, F + 0.72), (x + s * 0.16 + 0.52, y + 0.10, F + 1.62), 0.10)
    k.box("#3F5A66", x + 0.52, y + 0.10, F + 1.62, 0.54, 0.16, 0.13, bevel=0.015)
    k.cyl(STEEL, x + 0.40, y - 0.02, F + 1.22, 0.13, 0.13, 0.05, segs=18, axis="Y")
    k.beam(STEEL, (x + 0.42, y + 0.02, F + 1.22), (x + 0.50, y + 0.06, F + 1.60), 0.07)
    cog(k, "brass", x + 0.56, y - 0.02, F + 1.62, 0.25, t=0.06, spokes=5, teeth=0)
    k.worker(-4.72, 0.72, F, face=15, pose="work", coat="madder", hat="none", apron="moss")
    k.beam("brass", (-4.36, 0.80, F + 0.88), (x - 0.74, 0.84, F + 0.80), 0.045)


def _turret_clock(k) -> None:
    """Room 1: a church clock's flat-bed movement running on the test horses."""
    x, y = -1.20, 1.00
    red = "#9A3F33"
    for s in (-1, 1):
        k.beam("oak", (x + s * 0.70, y - 0.28, F), (x + s * 0.62, y, F + 0.42), 0.12)
        k.beam("oak", (x + s * 0.70, y + 0.28, F), (x + s * 0.62, y, F + 0.42), 0.12)
    k.box(red, x, y - 0.24, F + 0.46, 1.66, 0.11, 0.13, bevel=0.012)
    k.box(red, x, y + 0.24, F + 0.46, 1.66, 0.11, 0.13, bevel=0.012)
    for s in (-0.78, -0.10, 0.78):
        k.beam(red, (x + s, y - 0.24, F + 0.50), (x + s * 0.8, y - 0.24, F + 0.98), 0.09)
    k.cyl("rope", x - 0.40, y, F + 0.82, 0.21, 0.21, 0.44, segs=18, axis="Y")
    cog(k, "brass", x - 0.40, y - 0.32, F + 0.82, 0.37, t=0.08, teeth=22, spokes=5)
    cog(k, "brass", x + 0.22, y - 0.30, F + 0.92, 0.23, t=0.08, teeth=15, spokes=4, phase=0.12)
    cog(k, STEEL, x + 0.62, y - 0.32, F + 0.76, 0.17, t=0.08, teeth=11, spokes=4)
    # Escape wheel, pallets and the pendulum
    cog(k, "brass", x + 0.62, y - 0.26, F + 1.12, 0.14, t=0.07, teeth=10, spokes=3)
    k.beam(STEEL, (x + 0.46, y - 0.28, F + 1.26), (x + 0.78, y - 0.28, F + 1.26), 0.06)
    k.beam(STEEL, (x + 0.86, y - 0.10, F + 1.32), (x + 0.96, y - 0.10, F + 0.26), 0.05)
    k.cyl("brass", x + 0.96, y - 0.12, F + 0.24, 0.14, 0.14, 0.09, segs=20, axis="Y")
    k.worker(-2.36, 0.62, F, face=40, pose="work", coat="tan", hat="bowler")


def _difference_engine(k) -> None:
    """Room 2, the hero."""
    x, y = 1.30, 1.42
    w, d = 2.24, 0.78
    k.box("mahogany", x, y, F + 0.10, w + 0.16, d + 0.14, 0.20, bevel=0.025)
    k.box("brass", x, y, F + 0.25, w, d, 0.10, bevel=0.015)
    top = F + 1.72
    k.box("brass", x, y, top, w, d, 0.11, bevel=0.015)
    for s in (-1, 1):
        for t in (-1, 1):
            k.lathe("brass", x + s * (w / 2 - 0.08), y + t * (d / 2 - 0.08), F + 0.28, [(0.095, 0.0), (0.06, 0.08), (0.055, 0.68), (0.085, 0.72), (0.055, 0.78), (0.06, 1.32), (0.095, 1.40)], segs=12)
    # Columns of figure wheels: brass rims over white number rings
    for c in range(5):
        cx, cy = x - 0.80 + c * 0.40, y - 0.12
        n = 7 if c < 4 else 3
        k.cyl(STEEL, cx, cy, F + 1.0, 0.045, 0.045, 1.42, segs=8)
        for i in range(n):
            z = F + 0.38 + i * 0.188
            k.cyl("paper", cx, cy, z, 0.150, 0.150, 0.09, segs=18)
            k.cyl("brass" if (i + c) % 3 else STEEL, cx, cy, z + 0.092, 0.175, 0.175, 0.095, segs=18)
            for j in range(-2, 3):
                a = math.radians(-90 + j * 26 + 13 * (i % 2))
                nx, ny = math.cos(a), math.sin(a)
                px, py = cx + nx * 0.149, cy + ny * 0.149
                inlay(k, "coal", [(px - ny * 0.014, py + nx * 0.014, z - 0.026), (px + ny * 0.014, py - nx * 0.014, z - 0.026), (px + ny * 0.014, py - nx * 0.014, z + 0.030), (px - ny * 0.014, py + nx * 0.014, z + 0.030)], up=(nx, ny, 0), proud=0.004, sunk=0.008)
    # Gear train on the crown plate and the crank at the side
    for i, (r, m) in enumerate(((0.17, "brass"), (0.13, STEEL), (0.21, "brass"), (0.13, STEEL), (0.17, "brass"))):
        cog(k, m, x - 0.80 + i * 0.40, y - 0.20, top + 0.17, r, t=0.08, teeth=12, spokes=4)
    k.beam("brass", (x - 0.98, y - 0.12, top + 0.17), (x + 0.98, y - 0.12, top + 0.17), 0.05)
    cog(k, "mahogany", x - w / 2 - 0.12, y - 0.20, F + 0.98, 0.36, t=0.08, spokes=6, axis="X", teeth=0)
    cog(k, "brass", x + w / 2 + 0.02, y - d / 2 - 0.02, F + 1.42, 0.24, t=0.08, teeth=16, spokes=5)
    cog(k, "brass", x + w / 2 + 0.02, y - d / 2 - 0.02, F + 0.96, 0.18, t=0.08, teeth=12, spokes=4)
    # The fitter, a wheel in his hand; the inventor with his drawing
    k.worker(2.42, 0.56, F, face=115, pose="work", coat="slateblue", hat="none", apron="linen")
    k.cyl("brass", 2.26, 0.90, F + 0.90, 0.16, 0.16, 0.08, segs=18, rot=(math.radians(70), 0, 0))
    k.worker(0.30, 0.66, F, face=60, pose="stand", coat="#8A5C80", hat="topper", holds="paper")


def _card_piano(k) -> None:
    """Room 3: punched cards for the looms, cut at a piano of keys and laced into chains."""
    x, y = 3.90, 1.05
    k.box("mahogany", x, y + 0.14, F + 0.62, 1.10, 0.50, 1.24, bevel=0.02)
    k.box("mahogany", x, y - 0.26, F + 0.60, 1.10, 0.42, 0.14, bevel=0.015)
    for s in (-1, 1):
        k.box("mahogany", x + s * 0.48, y - 0.40, F + 0.28, 0.12, 0.12, 0.56)
    k.box("paper", x, y - 0.34, F + 0.685, 0.94, 0.20, 0.04)
    for i in range(9):
        inlay_top(k, "coal", x - 0.40 + i * 0.10, y - 0.30, F + 0.705, 0.045, 0.11)
    k.box("brass", x, y - 0.13, F + 0.90, 0.92, 0.08, 0.30, bevel=0.015)
    for i in range(7):
        inlay_front(k, "coal", x - 0.36 + i * 0.12, y - 0.17, F + 0.92, 0.05, 0.05)
    k.box("#F0DFB4", x + 0.12, y - 0.20, F + 0.80, 0.62, 0.03, 0.17)
    # The pattern on squared paper above it
    k.box("paper", x, y - 0.04, F + 1.48, 0.86, 0.04, 0.46)
    for i in range(7):
        for j in range(4):
            if (i * i + j * 3 + i * j) % 3:
                inlay_front(k, "crimson" if (i + j) % 2 else "indigo", x - 0.33 + i * 0.11, y - 0.06, F + 1.32 + j * 0.105, 0.085, 0.080)
    # Finished chain of cards hung down the wall
    bits = ("1011", "0110", "1101", "1010", "0111", "1100", "1011", "0101")
    for i, row in enumerate(bits):
        z = F + 1.86 - i * 0.165
        k.box("#F0DFB4", 4.92, 1.94, z, 0.52, 0.03, 0.155)
        for j, b in enumerate(row):
            if b == "1":
                inlay_front(k, "coal", 4.92 - 0.165 + j * 0.11, 1.925, z, 0.06, 0.07)
    k.box("oak", 3.42, 0.48, F + 0.20, 0.30, 0.30, 0.40)
    k.worker(3.62, 0.36, F, face=80, pose="sit", coat="madder", hat="none", skirt=False, legs="madder")
    for i in range(3):
        k.box("#F0DFB4", 4.92 - 0.02 * i, 0.72, F + 0.05 + i * 0.07, 0.54, 0.34, 0.065)


def _dial_painter(k) -> None:
    """Room 4: enamel dials lettered by hand."""
    x, y = 3.60, -0.95
    k.box("oak", x, y, F + 0.46, 1.44, 0.56, 0.09, bevel=0.015)
    for sx in (-0.62, 0.62):
        k.box("oak", x + sx, y, F + 0.21, 0.12, 0.44, 0.42)
    # Dials upright on the bench, one large on its easel
    _dial(k, x + 0.10, y - 0.06, F + 0.83, 0.33, (10, 2))
    _dial(k, x + 0.58, y - 0.14, F + 0.67, 0.17, (8, 5), marks=4)
    k.beam("oak", (x + 0.10, y + 0.16, F + 0.50), (x + 0.10, y + 0.04, F + 1.02), 0.08)
    for i, m in enumerate(("indigo", "madder", "coal")):
        k.cyl(m, x - 0.36 - i * 0.13, y - 0.14, F + 0.56, 0.055, 0.055, 0.11, segs=10)
    _dial(k, 4.92, -1.62, F + 0.30, 0.30, (6, 12))
    k.beam("oak", (4.92, -1.40, F), (4.92, -1.58, F + 0.56), 0.07)
    k.worker(2.72, -1.10, F, face=20, pose="work", coat="teal", skirt=True, hat="none", apron="cream")


def _escapement_bench(k) -> None:
    """Room 5: an anchor escapement set up under a glass, watch parts in their trays."""
    x, y = 1.20, -0.95
    k.box("mahogany", x, y, F + 0.44, 1.46, 0.56, 0.09, bevel=0.015)
    for sx in (-0.50, 0.50):
        k.box("mahogany", x + sx, y, F + 0.20, 0.40, 0.50, 0.40, bevel=0.01)
        for dz in (0.11, 0.29):
            k.box("oak", x + sx, y - 0.26, F + dz, 0.32, 0.02, 0.13)
            k.ball("brass", x + sx, y - 0.28, F + dz, 0.03, detail=1)
    # Escape wheel and anchor, large as life
    k.box("brass", x - 0.18, y + 0.04, F + 0.52, 0.52, 0.22, 0.07, bevel=0.012)
    cog(k, "brass", x - 0.18, y, F + 0.78, 0.21, t=0.06, teeth=15, spokes=4)
    pts = [(x - 0.40, y - 0.02, F + 0.96), (x - 0.18, y - 0.02, F + 1.12), (x + 0.04, y - 0.02, F + 0.96)]
    k.beam(STEEL, pts[0], pts[1], 0.075)
    k.beam(STEEL, pts[1], pts[2], 0.075)
    k.cyl("brass", x - 0.18, y - 0.06, F + 1.12, 0.05, 0.05, 0.08, segs=10, axis="Y")
    # Glass domes over finished movements
    for i, (dx, r) in enumerate(((0.36, 0.15), (0.62, 0.11))):
        k.cyl("walnut", x + dx, y - 0.02, F + 0.51, r + 0.03, r + 0.03, 0.05, segs=18)
        k.lathe("#D5E2DF", x + dx, y - 0.02, F + 0.535, [(r, 0.0), (r, r * 1.3), (r * 0.72, r * 2.0), (0.02, r * 2.35)], segs=18, smooth=True)
        k.cyl("brass", x + dx, y - r - 0.03, F + 0.66, r * 0.50, r * 0.50, 0.03, segs=14, axis="Y")
    k.worker(0.24, -1.32, F, face=35, pose="work", coat="slateblue", hat="none", apron="linen")


def _instrument_maker(k) -> None:
    """Room 6: a theodolite and a sextant divided and engraved by lamplight through a water globe."""
    x, y = -1.20, -0.95
    k.box("oak", x, y, F + 0.44, 1.40, 0.56, 0.09, bevel=0.015)
    for sx in (-0.58, 0.58):
        k.beam("oak", (x + sx * 1.05, y - 0.20, F), (x + sx, y - 0.16, F + 0.42), 0.11)
        k.beam("oak", (x + sx * 1.05, y + 0.20, F), (x + sx, y + 0.16, F + 0.42), 0.11)
    # Sextant propped towards the viewer
    cx, cz, y1 = x - 0.36, F + 1.02, y - 0.06
    for a0 in range(-125, -55, 14):
        a, b = math.radians(a0), math.radians(a0 + 14.5)
        k.beam("brass", (cx + 0.46 * math.cos(a), y1, cz + 0.46 * math.sin(a)), (cx + 0.46 * math.cos(b), y1, cz + 0.46 * math.sin(b)), 0.09, 0.05)
    for a0 in (-125, -90, -55):
        a = math.radians(a0)
        k.beam("brass" if a0 != -90 else STEEL, (cx, y1, cz), (cx + 0.46 * math.cos(a), y1, cz + 0.46 * math.sin(a)), 0.06, 0.05)
    k.cyl(STEEL, cx, y1 - 0.02, cz, 0.06, 0.06, 0.08, segs=12, axis="Y")
    # Theodolite
    tx = x + 0.12
    k.lathe("brass", tx, y, F + 0.49, [(0.16, 0.0), (0.16, 0.05), (0.06, 0.09), (0.06, 0.16), (0.15, 0.19), (0.15, 0.24)], segs=16)
    k.cyl("brass", tx, y - 0.03, F + 0.90, 0.14, 0.14, 0.06, segs=20, axis="Y")
    k.cyl(STEEL, tx, y - 0.08, F + 0.92, 0.055, 0.045, 0.46, segs=12, axis="X", rot=(0, math.radians(-14), 0))
    # Water globe and lamp
    k.lathe("oak", x + 0.56, y, F + 0.48, [(0.10, 0.0), (0.04, 0.05), (0.05, 0.14)], segs=10)
    k.ball("#BFD6DA", x + 0.56, y, F + 0.75, 0.145)
    k.worker(-0.18, -1.24, F, face=165, pose="work", coat="indigo", hat="cap", apron="tan")


def _treadle_lathe(k) -> None:
    """Room 7: arbors and pillars turned at a foot lathe."""
    x, y = -3.52, -0.95
    g = "#3F6656"
    for s in (-1, 1):
        k.beam(g, (x + s * 0.70, y - 0.26, F), (x + s * 0.58, y, F + 0.62), 0.12)
        k.beam(g, (x + s * 0.70, y + 0.26, F), (x + s * 0.58, y, F + 0.62), 0.12)
    k.box(g, x, y, F + 0.64, 1.50, 0.24, 0.12, bevel=0.015)
    cog(k, STEEL, x - 0.26, y - 0.08, F + 0.34, 0.31, t=0.08, spokes=6, teeth=0)
    k.box("oak", x + 0.10, y - 0.24, F + 0.06, 0.86, 0.24, 0.06, bevel=0.01)
    k.beam("iron", (x + 0.30, y - 0.22, F + 0.08), (x - 0.20, y - 0.16, F + 0.38), 0.05)
    # Headstock with stepped pulley, work and tailstock
    k.box("brass", x - 0.52, y, F + 0.82, 0.13, 0.20, 0.28, bevel=0.012)
    for i, r in enumerate((0.16, 0.12, 0.085)):
        k.cyl("mahogany", x - 0.40 + i * 0.075, y, F + 0.88, r, r, 0.075, segs=18, axis="X")
    k.box("brass", x - 0.14, y, F + 0.82, 0.10, 0.20, 0.28, bevel=0.012)
    k.cyl("brass", x + 0.12, y, F + 0.88, 0.075, 0.075, 0.36, segs=14, axis="X")
    k.cyl("brass", x + 0.16, y, F + 0.88, 0.11, 0.11, 0.06, segs=16, axis="X")
    k.cyl(STEEL, x + 0.38, y, F + 0.88, 0.02, 0.06, 0.18, segs=10, axis="X", rot=(0, 0, math.pi))
    k.box("brass", x + 0.52, y, F + 0.80, 0.18, 0.20, 0.24, bevel=0.012)
    cog(k, "brass", x + 0.68, y, F + 0.88, 0.12, t=0.05, spokes=4, axis="X", teeth=0)
    k.beam("tan", (x - 0.42, y - 0.16, F + 0.86), (x - 0.56, y - 0.12, F + 0.40), 0.05, 0.03)
    k.beam("tan", (x - 0.28, y - 0.16, F + 0.86), (x + 0.02, y - 0.12, F + 0.42), 0.05, 0.03)
    k.worker(-2.68, -1.30, F, face=160, pose="work", coat="umber", hat="cap", apron="linen")
    # Barstock and blanks
    k.box("oak", -4.86, -1.40, F + 0.17, 0.60, 0.42, 0.34, bevel=0.015)
    for i, (r, m) in enumerate(((0.20, "brass"), (0.16, STEEL), (0.13, "brass"))):
        k.cyl(m, -4.90 + i * 0.06, -1.40, F + 0.37 + i * 0.065, r, r, 0.06, segs=18)


def build_b03(coll):
    """Build the clock and calculating-engine workshop into `coll` (slot 1)."""
    from victorian_kit import Kit

    k = Kit(coll, "B03")
    _room(k)
    _wall_goods(k)
    _wheel_cutter(k)
    _turret_clock(k)
    _difference_engine(k)
    _card_piano(k)
    _dial_painter(k)
    _escapement_bench(k)
    _instrument_maker(k)
    _treadle_lathe(k)
    k.finish()
    return coll
