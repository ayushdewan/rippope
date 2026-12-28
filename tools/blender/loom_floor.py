"""Red Hook weaving shed (Z0): the training floor, "Syntax Looms".

The cloth goes round the room in the order of the stations of `coords.ROOM_XY`:

    back row, left to right     warping mill, slasher sizing frame, Jacquard loom, carpet loom
    front row, right to left    dobby loom, plain power loom, inspection table, folding and baling

One line shaft above the middle alley drives them all through slanting belts. The hero is the Jacquard, whose
head and chain of punched cards rise above the girder of the shell.
"""

from __future__ import annotations

import math
import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import coords as C
from shell import inlay, inlay_front, inlay_top

F = C.Z0 + 0.03  # top of the boards
FRAME = "#5F8472"  # the mill's green for cast iron
SHAFT_Y, SHAFT_Z = 0.30, F + 1.77


def _floor(k) -> None:
    """Honey maple boards with a worn, paler alley and lint swept into drifts."""
    k.box("#C99C64", 0.1, 0.72, F - 0.03, 10.6, 2.96, 0.06)
    k.box("#C99C64", 0.1, -1.38, F - 0.03, 10.6, 1.24, 0.06)
    tints = ("#C08F55", "#D3AC78", "#BC8B52", "#DDBB8A", "#DDBB8A", "#C6975D", "#D1A871")
    for i, m in enumerate(tints):
        y = -1.78 + i * 0.58
        for j in range(4):
            inlay_top(k, m if (i + j) % 3 else "#CFA46C", -3.98 + j * 2.66 + (0.4 if i % 2 else 0.0), y, F, 2.55, 0.27)
    for x, y, r in ((-2.35, 0.25, 0.14), (0.10, -0.20, 0.12), (2.45, 0.15, 0.15), (2.4, -1.75, 0.10)):
        k.ball("cream", x, y, F + 0.01, r, sx=1.5, sz=0.30, detail=1)


def _loom(k, x, y, w=1.40, d=0.92, h=0.50, warp="cream", cloth="indigo", heddle="linen", frame=FRAME, arch=0.84, roll=0.13, wheel=1) -> None:
    """Cast-iron power loom, its breast beam and woven cloth towards the viewer. The caller figures the cloth."""
    yf, yb = y - d / 2, y + d / 2
    for s in (-1, 1):
        sx = x + s * w / 2
        k.beam(frame, (sx, yf + 0.02, F), (sx, yf + 0.02, F + h + 0.03), 0.12, 0.13)
        k.beam(frame, (sx, yb - 0.02, F), (sx, yb - 0.02, F + h + 0.10), 0.12, 0.13)
        k.box(frame, sx, y, F + h - 0.01, 0.12, d, 0.12)
        if arch:
            k.beam(frame, (sx, y + 0.06, F + h), (sx, y + 0.06, F + arch), 0.12, 0.16)
    if arch:
        k.box(frame, x, y + 0.06, F + arch + 0.03, w + 0.14, 0.13, 0.11, bevel=0.015)
    # Woven cloth: over the breast beam, down the front, on to its roller
    k.box(cloth, x, yf + 0.17, F + h + 0.05, w - 0.18, 0.40, 0.03)
    k.box(cloth, x, yf - 0.07, F + h / 2 + 0.09, w - 0.18, 0.03, h - 0.12)
    k.cyl("timber", x, yf - 0.02, F + h + 0.02, 0.07, 0.07, w - 0.14, segs=12, axis="X")
    k.cyl(cloth, x, yf - 0.02, F + 0.16, roll, roll, w - 0.18, segs=16, axis="X")
    # Sley and reed, one bank of healds, the warp and its beam
    k.box("brass", x, yf + 0.40, F + h + 0.13, w - 0.04, 0.07, 0.16, bevel=0.01)
    if heddle:
        k.box("timber", x, y + 0.20, F + h + 0.30, w - 0.10, 0.07, 0.08)
        k.box(heddle, x, y + 0.20, F + h + 0.14, w - 0.20, 0.03, 0.26)
    k.box(warp, x, y + 0.36, F + h + 0.09, w - 0.24, 0.42, 0.025)
    k.cyl(warp, x, yb + 0.04, F + h * 0.62, 0.20, 0.20, w - 0.20, segs=16, axis="X")
    if wheel:
        k.wheel("iron", x + wheel * (w / 2 + 0.13), y + 0.14, F + 0.36, 0.23, t=0.07, spokes=5, axis="X")


def _belt(k, x, y, z, pulley=0.20) -> None:
    """Pulley on the line shaft and a slanting leather belt down to a machine."""
    r = pulley * 0.75
    k.cyl("timber", x, SHAFT_Y, SHAFT_Z, pulley, pulley, 0.16, segs=18, axis="X")
    k.cyl("timber", x, y, z, r, r, 0.14, segs=16, axis="X")
    for s in (-1, 1):
        k.beam("tan", (x, SHAFT_Y + s * pulley, SHAFT_Z), (x, y + s * r, z), 0.12, 0.018)


def _overhead(k) -> None:
    k.cyl("brass", 0.0, SHAFT_Y, SHAFT_Z, 0.055, 0.055, 10.7, segs=10, axis="X")
    for x in (-4.9, -2.42, 0.0, 2.42, 4.95):
        k.box(FRAME, x, SHAFT_Y, SHAFT_Z + 0.34, 0.12, 0.12, 0.90)
        k.box(FRAME, x, SHAFT_Y, SHAFT_Z, 0.20, 0.20, 0.18, bevel=0.02)
    for x, y, z in ((-2.90, 1.10, F + 0.45), (-0.10, 1.20, F + 0.50), (4.62, 1.10, F + 0.46), (4.52, -0.80, F + 0.40), (0.30, -0.80, F + 0.40)):
        _belt(k, x, y, z)
    # Gas pendants, where the app draws their light
    for x, y, z in C.KEY_LIGHTS_3D["gaslamps_z0"]:
        k.beam("brass", (x, y, z + 0.10), (x, y, z + 0.40), 0.03)
        k.lathe("#3F5B50", x, y, z + 0.02, [(0.23, 0.0), (0.13, 0.08), (0.05, 0.14)], segs=14)
        k.ball("glow", x, y, z, 0.085, detail=1)
    # Slim columns carrying the girder at the cut edge
    for x in (-2.4, 0.0, 2.4):
        k.lathe(FRAME, x, -1.97, F - 0.03, [(0.11, 0.0), (0.11, 0.07), (0.06, 0.14), (0.05, 2.28), (0.08, 2.34), (0.11, 2.46)], segs=10)
        for s in (-1, 1):
            k.beam(FRAME, (x, -1.97, F + 2.16), (x + s * 0.24, -1.97, F + 2.42), 0.06)


def _warping_mill(k) -> None:
    """Room 0: the yarn is wound off a creel of bobbins on to a great upright reel."""
    x, y = -3.95, 1.15
    k.cyl("timber", x, y, F + 0.06, 0.66, 0.66, 0.10, segs=20)
    bands = ("madder", "cream", "indigo", "weld", "madder", "cream", "indigo")
    for i, m in enumerate(bands):
        k.cyl(m, x, y, F + 0.23 + 0.225 * i, 0.56, 0.56, 0.225, segs=22)
    for i in range(8):
        a = math.radians(45 * i + 22)
        k.box("oak", x + math.cos(a) * 0.57, y + math.sin(a) * 0.57, F + 0.92, 0.10, 0.09, 1.66, rot=(0, 0, a))
    k.cyl("timber", x, y, F + 1.76, 0.66, 0.66, 0.08, segs=20)
    k.cyl("brass", x, y, F + 1.90, 0.07, 0.05, 0.24, segs=10)
    # Creel: pegs with coloured bobbins, the threads drawn together by the sliding heck
    cx, cy = -2.55, 1.72
    k.box("oak", cx, cy + 0.08, F + 0.80, 0.86, 0.05, 1.56)
    for r in range(4):
        for c in range(3):
            k.cyl(("madder", "cream", "indigo", "weld")[r], cx - 0.26 + c * 0.26, cy - 0.04, F + 0.42 + r * 0.33, 0.075, 0.10, 0.22, segs=10)
    k.box("brass", -3.22, 0.90, F + 0.92, 0.12, 0.12, 0.40, bevel=0.015)
    k.beam("timber", (-3.22, 0.90, F), (-3.22, 0.90, F + 1.72), 0.08)
    for r, m in enumerate(("weld", "indigo", "cream", "madder")):
        z = F + 1.41 - r * 0.33
        k.sheet(m, (-3.20, 0.90, F + 1.05 - r * 0.08), (cx - 0.34, cy - 0.06, z), (cx - 0.34, cy - 0.06, z + 0.05), (-3.20, 0.90, F + 1.10 - r * 0.08), nx=1, nz=1)
    k.worker(-2.72, 0.62, F, face=165, pose="work", coat="teal", skirt=True, hat="none", apron="cream")


def _sizing_frame(k) -> None:
    """Room 1: the slasher. White warp runs through a trough of hot size and over copper drying cylinders."""
    y, d = 1.28, 0.86
    yf = y - d / 2
    for x, r in ((-2.02, 0.26), (-0.36, 0.28)):
        k.cyl("paper", x, y, F + 0.46, r, r, d - 0.12, segs=18, axis="Y")
        k.cyl(FRAME, x, yf + 0.02, F + 0.46, r + 0.07, r + 0.07, 0.05, segs=20, axis="Y")
        k.cyl("brass", x, yf - 0.02, F + 0.46, 0.08, 0.08, 0.06, segs=12, axis="Y")
        k.box(FRAME, x, yf - 0.01, F + 0.15, 0.16, 0.08, 0.30)
    k.box("copper", -1.62, y, F + 0.40, 0.46, d + 0.04, 0.30, bevel=0.03)
    k.box("cream", -1.62, y, F + 0.555, 0.36, d - 0.10, 0.02)
    k.box(FRAME, -1.62, yf, F + 0.12, 0.34, 0.08, 0.26)
    # Two drying cylinders with spoked ends, the warp wrapped over them
    for x, z, r in ((-1.12, 0.92, 0.42), (-0.62, 1.22, 0.30)):
        k.cyl("paper", x, y, F + z, r + 0.02, r + 0.02, d - 0.20, segs=28, axis="Y")
        k.cyl("copper", x, y, F + z, r - 0.01, r - 0.01, d, segs=28, axis="Y")
        for i in range(5):
            a = math.radians(72 * i + 18)
            c, sn = math.cos(a), math.sin(a)
            q = [(0.25, -0.05), (0.85, -0.05), (0.85, 0.05), (0.25, 0.05)]
            inlay(k, "coal", [(x + r * (u * c - v * sn), yf, F + z + r * (u * sn + v * c)) for u, v in q])
        k.cyl("brass", x, yf - 0.02, F + z, r * 0.24, r * 0.24, 0.06, segs=14, axis="Y")
        k.box(FRAME, x, yf + 0.05, F + (z - r) / 2, 0.16, 0.10, z - r + 0.04)
    for (xa, za), (xb, zb) in (((-2.02, 0.74), (-1.74, 0.72)), ((-1.50, 0.66), (-1.42, 1.20)), ((-1.05, 1.355), (-0.86, 1.42)), ((-0.33, 1.20), (-0.10, 0.52))):
        k.sheet("paper", (xa, y - 0.32, F + za), (xb, y - 0.32, F + zb), (xb, y + 0.32, F + zb), (xa, y + 0.32, F + za), nx=1, nz=1)
    for x, z, r in ((-1.74, 0.82, 0.10), (-1.62, 1.02, 0.14), (-1.78, 1.24, 0.17)):
        k.ball("steam", x, y - 0.1, F + z, r)
        k.ball("steam", x + 0.11, y, F + z + 0.06, r * 0.8)
    k.barrel(-2.12, 0.52, F, s=0.9)
    k.worker(-1.50, 0.42, F, face=70, pose="work", coat="slateblue", hat="cap", apron="linen")


def _jacquard(k) -> None:
    """Room 2, the hero: a tall gantry over a damask loom, its harness fanned out below, its cards falling in a chain."""
    x, y, w = 1.22, 1.05, 1.56
    crimson = "#A2323F"
    _loom(k, x, y, w=w, d=1.05, h=0.74, warp="weld", cloth=crimson, heddle="", frame="mahogany", arch=0, roll=0.17, wheel=0)
    yf = y - 1.05 / 2 - 0.085
    for i in range(4):
        cx = x - 0.51 + i * 0.34
        for j, dz in enumerate((0.36, 0.58)):
            inlay_front(k, "weld", cx, yf, F + dz, 0.20, 0.20, lozenge=True)
            inlay_front(k, crimson, cx, yf - 0.007, F + dz, 0.08, 0.08, lozenge=True)
        inlay_top(k, "weld", cx, y - 0.32, F + 0.805, 0.18, 0.18, lozenge=True)
    top = F + 2.02
    for s in (-1, 1):
        px = x + s * (w / 2 + 0.02)
        for yy in (y - 0.22, y + 0.42):
            k.box("mahogany", px, yy, (F + top) / 2, 0.13, 0.13, top - F)
        k.box("mahogany", px, y + 0.10, top, 0.13, 0.78, 0.14)
    k.box("mahogany", x, y - 0.22, top, w + 0.17, 0.13, 0.14, bevel=0.012)
    k.box("mahogany", x, y + 0.42, top, w + 0.17, 0.13, 0.14)
    # Harness: cords fanned from the head to the comber board, then straight down through it to the warp
    hy = y + 0.02
    z1, z2, z3 = F + 1.96, F + 1.30, F + 0.84
    k.sheet("cream", (x - 0.62, hy, z2), (x + 0.62, hy, z2), (x + 0.36, hy, z1), (x - 0.36, hy, z1), nx=1, nz=1)
    k.sheet("cream", (x - 0.62, hy, z3), (x + 0.62, hy, z3), (x + 0.62, hy, z2), (x - 0.62, hy, z2), nx=1, nz=1)
    for i in range(12):
        t = (i - 5.5) / 6
        inlay(k, "umber", [(x + t * 0.62 - 0.013, hy, z2), (x + t * 0.62 + 0.013, hy, z2), (x + t * 0.36 + 0.010, hy, z1), (x + t * 0.36 - 0.010, hy, z1)])
        inlay(k, "umber", [(x + t * 0.62 - 0.013, hy, z3), (x + t * 0.62 + 0.013, hy, z3), (x + t * 0.62 + 0.013, hy, z2), (x + t * 0.62 - 0.013, hy, z2)])
    k.box("oak", x, hy - 0.02, z2, w - 0.12, 0.18, 0.08, bevel=0.01)
    k.box("brass", x, hy - 0.06, z3 + 0.02, w - 0.16, 0.08, 0.12, bevel=0.01)
    # The head with its rows of hooks, the lifting lever and its rod
    k.box("mahogany", x, y + 0.08, top + 0.21, 1.02, 0.56, 0.30, bevel=0.015)
    k.box("brass", x, y + 0.08, top + 0.39, 1.12, 0.64, 0.08, bevel=0.015)
    for i in range(8):
        inlay_front(k, "brass", x - 0.42 + i * 0.12, y - 0.20, top + 0.21, 0.05, 0.22)
    k.beam("iron", (x + 0.40, y + 0.1, top + 0.46), (x + 1.02, y + 0.1, top + 0.20), 0.09)
    k.beam("iron", (x + 1.02, y + 0.1, top + 0.20), (x + 1.02, y + 0.1, F + 0.55), 0.06)
    # The endless chain of punched cards, over its square cylinder and down into a heap
    cx, cy = x - 1.13, y - 0.16
    k.box("mahogany", x - 0.80, cy + 0.06, top + 0.30, 0.90, 0.11, 0.11)
    k.box("brass", cx, cy + 0.03, top + 0.28, 0.58, 0.19, 0.19, bevel=0.02)
    holes = ("10110", "01101", "11011", "10101", "01110", "11001", "00111", "10011", "11100", "01011", "10110", "11010")
    n = len(holes)
    for i, row in enumerate(holes):
        z = top + 0.26 - i * 0.175
        yy = cy - 0.09 - 0.03 * math.sin(math.pi * i / n)
        k.box("#F0DFB4", cx, yy, z, 0.56, 0.025, 0.165)
        for j, bit in enumerate(row):
            if bit == "1":
                inlay_front(k, "coal", cx - 0.19 + j * 0.095, yy - 0.0125, z, 0.058, 0.080)
    for i in range(3):
        k.box("#F0DFB4", cx + 0.02 * (-1) ** i, cy - 0.20, F + 0.04 + i * 0.05, 0.56, 0.30, 0.045)
    k.worker(2.30, 0.28, F, face=140, pose="work", coat="plum", skirt=True, hat="none", apron="cream")


def _carpet_loom(k) -> None:
    """Room 3: a creel of worsted bobbins behind a carpet that comes off the loom patterned and thick."""
    x, y, w = 3.78, 0.98, 1.42
    red, frame = "#8A3B35", "#7A5A48"
    _loom(k, x, y, w=w, d=0.95, h=0.70, warp="linen", cloth=red, heddle="", frame=frame, arch=0.98, roll=0.22, wheel=0)
    yf = y - 0.95 / 2 - 0.085
    inlay_front(k, "indigo", x, yf, F + 0.47, w - 0.38, 0.36)
    for i in range(3):
        for size, m in ((0.26, "weld"), (0.14, red)):
            inlay_front(k, m, x + (i - 1) * 0.33, yf - (0.005 if m == "weld" else 0.010), F + 0.47, size, size, lozenge=True)
    # The finished length unrolled on the boards
    k.box(red, x, y - 1.00, F + 0.02, w - 0.18, 0.62, 0.04)
    inlay_top(k, "indigo", x, y - 1.00, F + 0.04, w - 0.40, 0.42)
    for i in range(4):
        inlay_top(k, "weld", x + (i - 1.5) * 0.26, y - 1.00, F + 0.046, 0.20, 0.28, lozenge=True)
    # Creel
    cols = ("madder", "weld", "moss", "indigo", "cream", "rose", "teal")
    k.box("oak", x, 2.06, F + 1.30, 1.80, 0.05, 1.10)
    for r in range(4):
        for c in range(7):
            k.cyl(cols[(r * 2 + c) % 7], x - 0.72 + c * 0.24, 1.95, F + 0.90 + r * 0.27, 0.075, 0.095, 0.19, segs=10)
    k.sheet("weld", (x - 0.55, y + 0.10, F + 0.80), (x + 0.55, y + 0.10, F + 0.80), (x + 0.74, 1.84, F + 1.02), (x - 0.74, 1.84, F + 1.02), nx=1, nz=1)
    for i, m in enumerate(("madder", "indigo", "moss", "cream", "madder", "teal")):
        t0, t1 = -0.92 + i * 0.33, -0.78 + i * 0.33
        inlay(k, m, [(x + t0 * 0.55, y + 0.10, F + 0.80), (x + t1 * 0.55, y + 0.10, F + 0.80), (x + t1 * 0.74, 1.84, F + 1.02), (x + t0 * 0.74, 1.84, F + 1.02)], up=(0, 0, 1))
    k.worker(2.88, 0.62, F, face=40, pose="work", coat="umber", hat="cap", apron="tan")


def _dobby_loom(k) -> None:
    """Room 4: checks, woven on many shafts lifted by a dobby with its lattice of pegs."""
    x, y, w = 3.62, -0.98, 1.40
    _loom(k, x, y, w=w, warp="moss", cloth="cream", heddle="linen", arch=0.80)
    yf = y - 0.46 - 0.085
    for i in range(5):
        cx = x - 0.48 + i * 0.24
        inlay_front(k, "moss" if i % 2 else "madder", cx, yf, F + 0.34, 0.09, 0.36)
        inlay_top(k, "moss" if i % 2 else "madder", cx, y - 0.29, F + 0.565, 0.09, 0.36)
    for z in (0.24, 0.42):
        inlay_front(k, "moss", x, yf - 0.007, F + z, w - 0.20, 0.06)
    # Dobby head on the near left post with its hanging lattice
    dx = x - w / 2 - 0.02
    k.box("mahogany", dx, y + 0.02, F + 1.02, 0.30, 0.42, 0.28, bevel=0.015)
    k.cyl("brass", dx, y - 0.24, F + 1.02, 0.11, 0.11, 0.34, segs=8, axis="X")
    for i in range(5):
        k.box("oak", dx, y - 0.37, F + 0.94 - i * 0.12, 0.34, 0.05, 0.11)
        for j in range(3):
            if (i + j) % 2:
                inlay_front(k, "coal", dx - 0.10 + j * 0.10, y - 0.395, F + 0.94 - i * 0.12, 0.05, 0.05)
    k.worker(4.86, -1.30, F, face=165, pose="work", coat="madder", skirt=True, hat="bonnet", apron="cream")


def _plain_loom(k) -> None:
    """Room 5: grey calico with a blue stripe on a plain loom, and the tackler who keeps it going."""
    x, y, w = 1.18, -0.98, 1.40
    _loom(k, x, y, w=w, warp="cream", cloth="paper", heddle="tan", arch=0.78, frame="slateblue", wheel=-1)
    yf = y - 0.46 - 0.085
    for i in range(5):
        cx = x - 0.48 + i * 0.24
        inlay_front(k, "indigo", cx, yf, F + 0.34, 0.07, 0.38)
        inlay_top(k, "indigo", cx, y - 0.29, F + 0.565, 0.07, 0.36)
    k.box("mahogany", x - 0.26, y - 0.24, F + 0.60, 0.26, 0.08, 0.07, bevel=0.02)
    k.worker(2.12, -1.42, F, face=150, pose="work", coat="indigo", hat="bowler", holds="hammer")


def _inspection(k) -> None:
    """Room 6: the piece is drawn over a sloping table against the light; a mender burls the faults."""
    x, y, w = -1.18, -0.95, 1.36
    blue = "#4F7FA0"
    for s in (-1, 1):
        sx = x + s * w / 2
        k.beam("oak", (sx, y - 0.36, F), (sx, y - 0.36, F + 0.44), 0.11)
        k.beam("oak", (sx, y + 0.38, F), (sx, y + 0.38, F + 0.80), 0.11)
        k.beam("oak", (sx, y - 0.42, F + 0.40), (sx, y + 0.44, F + 0.78), 0.11, 0.10)
    a, b = (y - 0.40, F + 0.46), (y + 0.40, F + 0.82)
    k.sheet(blue, (x - 0.60, a[0], a[1]), (x + 0.60, a[0], a[1]), (x + 0.60, b[0], b[1]), (x - 0.60, b[0], b[1]), nx=1, nz=1)
    k.box(blue, x, y - 0.42, F + 0.31, 1.20, 0.03, 0.30)
    for i in range(4):
        cx = x - 0.45 + i * 0.30
        inlay(k, "weld", [(cx - 0.035, a[0], a[1]), (cx + 0.035, a[0], a[1]), (cx + 0.035, b[0], b[1]), (cx - 0.035, b[0], b[1])], up=(0, 0, 1))
        inlay_front(k, "weld", cx, y - 0.435, F + 0.31, 0.07, 0.28)
    k.cyl(blue, x, y - 0.36, F + 0.15, 0.14, 0.14, 1.20, segs=14, axis="X")
    k.cyl("oak", x, y + 0.44, F + 0.83, 0.07, 0.07, w, segs=10, axis="X")
    # Magnifying glass
    k.cyl("brass", x + 0.22, y - 0.12, F + 0.74, 0.15, 0.15, 0.05, segs=18, rot=(math.radians(50), 0, 0))
    k.cyl("paper", x + 0.22, y - 0.135, F + 0.75, 0.105, 0.105, 0.05, segs=18, rot=(math.radians(50), 0, 0))
    k.beam("brass", (x + 0.34, y - 0.05, F + 0.74), (x + 0.66, y + 0.20, F + 0.76), 0.05)
    k.worker(-2.10, -1.12, F, face=15, pose="work", coat="moss", skirt=True, hat="none", apron="cream")
    k.box("oak", -0.24, -1.42, F + 0.20, 0.32, 0.32, 0.40)
    k.worker(-0.24, -1.40, F - 0.02, face=170, pose="sit", coat="rose", hat="bonnet", legs="rose", holds="paper")


def _folding(k) -> None:
    """Room 7: finished pieces are folded, ticketed, roped into bales and wheeled to the lift."""
    x, y = -3.55, -0.78
    k.box("oak", x, y, F + 0.50, 1.40, 0.62, 0.09, bevel=0.012)
    for ox in (-0.60, 0.60):
        k.box("oak", x + ox, y - 0.22, F + 0.23, 0.12, 0.12, 0.46)
    top = F + 0.545
    for i, (m, m2, n) in enumerate((("madder", "rose", 4), ("weld", "cream", 3), ("indigo", "slateblue", 5))):
        for j in range(n):
            k.box(m if j % 2 == 0 else m2, x - 0.46 + i * 0.40, y - 0.02, top + 0.04 + j * 0.08, 0.34, 0.44, 0.08, bevel=0.02)
        k.box("paper", x - 0.46 + i * 0.40, y - 0.25, top + n * 0.04, 0.14, 0.02, 0.10)
    k.sheet("teal", (x + 0.50, y - 0.33, F + 0.14), (x + 0.78, y - 0.33, F + 0.14), (x + 0.78, y - 0.33, F + 0.56), (x + 0.50, y - 0.33, F + 0.56), nx=2, nz=1)
    k.worker(x + 0.10, y + 0.62, F, face=275, pose="work", coat="charcoal", hat="bowler", apron="linen")
    # Bales ready for the lift, stencilled with the mill's mark
    for bx, by, bz, m in ((-4.48, -1.62, 0.0, "cloth"), (-3.74, -1.66, 0.0, "linen")):
        k.bale(bx, by, F + bz, w=0.68, d=0.44, h=0.40, mat=m)
        k.text("R H", bx, by - 0.235, F + bz + 0.20, size=0.19, mat="madder")
    k.worker(-2.98, -1.50, F, face=180, pose="push", coat="umber", hat="cap")


def _walls(k) -> None:
    """What hangs between the windows: finished bolts, the rules and the fire buckets."""
    k.shelf(0.0, 1.98, F + 0.02, w=0.62, h=1.36, d=0.22, rows=4, goods="bolts", mat="oak")
    k.shelf(-5.02, 1.98, F + 0.02, w=0.62, h=1.40, d=0.22, rows=4, goods="bolts", mat="oak")
    k.box("paper", 2.46, 2.12, F + 1.36, 0.50, 0.03, 0.44)
    k.text("RULES", 2.46, 2.095, F + 1.47, size=0.17, mat="madder")
    for dz in (0.0, 0.09):
        inlay_front(k, "soot", 2.46, 2.105, F + 1.22 + dz, 0.36, 0.035)
    # Skips of bobbins in the alley
    for x, y, m in ((-0.62, 0.30, "weld"), (2.52, -0.42, "madder"), (5.02, 0.35, "teal")):
        k.box("rope", x, y, F + 0.15, 0.46, 0.34, 0.28, bevel=0.015)
        for i in range(3):
            k.cyl(m if i % 2 else "cream", x - 0.13 + i * 0.13, y, F + 0.33, 0.065, 0.065, 0.20, segs=8, rot=(0.5 * (-1) ** i, 0.2, 0))


def build_loom_floor():
    """Build `RH_Floor_Z0` and return the collection."""
    from victorian_kit import Kit

    coll = C.get_or_create_collection(C.COLL_Z0, clear=True)
    k = Kit(coll, "RH_Looms")
    _floor(k)
    _walls(k)
    _overhead(k)
    _warping_mill(k)
    _sizing_frame(k)
    _jacquard(k)
    _carpet_loom(k)
    _dobby_loom(k)
    _plain_loom(k)
    _inspection(k)
    _folding(k)
    k.finish()
    return coll


if __name__ == "__main__":
    build_loom_floor()
