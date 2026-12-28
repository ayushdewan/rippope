"""Red Hook B1, Cellar Cisterns: the dye and bleach works of the mill.

A limewashed brick cellar with wet blue flags and a gutter that runs with yesterday's colours. Round the stations of
`coords.ROOM_XY` the cloth is ground for, scoured, dyed, dried, mangled, winched, vatted in indigo and bleached:

    back row, left to right     edge-runner mill for dyewoods, dash wheel, the great copper, drying rails
    front row, right to left    mangle, winch vat, sunken indigo vats, bleaching cisterns

The hero is the copper: a brick-set boiling pan with a length of turkey-red cloth drawn up out of the steam.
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
from shell import arcade, cog, inlay, inlay_front, inlay_top

F = C.SLOT1_Z_FLOOR + 0.09  # top of the flags
X0, X1, Y0, Y1 = C.SLOT1_X_MIN, C.SLOT1_X_MAX, C.SLOT1_Y_MIN, C.SLOT1_Y_MAX
LIME = "#E9E2D0"
RED = "#B53A32"


def _room(k) -> None:
    # Wet flags on both sides of the gutter
    flag = "#93A0A5"
    for y0, y1 in ((Y0, 0.02), (0.34, Y1)):
        k.box(flag, 0, (y0 + y1) / 2, F - 0.06, X1 - X0, y1 - y0, 0.12)
    rows = ((-1.63, 0.52), (-1.02, 0.52), (-0.40, 0.52), (0.72, 0.52), (1.36, 0.52))
    for r, (y, d) in enumerate(rows):
        x = X0 + 0.06 + (0.45 if r % 2 else 0.0)
        i = 0
        while x + 0.9 < X1:
            tint = ("#A9B4B6", "#7E8C93", "#9FABAE", "#B4BCBB")[(i * 3 + r * 2) % 4]
            if (i + r) % 3:
                inlay_top(k, tint, x + 0.45, y, F, 0.82, d)
            x += 0.92
            i += 1
    # The gutter, running from red to blue
    k.box("crypt", 0, 0.18, F - 0.085, X1 - X0, 0.34, 0.03)
    stream = ("#6F8088", "#6D7F92", "#4A6A94", "#4E5E8E", "#6A4F7E", "#8E3F5C", "#A83C3C", "#B06A3C", "#C2963F")
    w = (X1 - X0) / len(stream)
    for i, m in enumerate(stream):
        k.box(m, X0 + (i + 0.5) * w, 0.18, F - 0.055, w, 0.30, 0.03)
    for x in (-2.4, 0.0, 2.4):
        k.box("iron", x, 0.18, F + 0.005, 0.46, 0.40, 0.03)
        for i in range(3):
            inlay_top(k, "coal", x - 0.12 + i * 0.12, 0.18, F + 0.02, 0.05, 0.28)
    # Limewashed arcade over dark brick recesses
    k.box("#7E4C3C", 0, Y1 - 0.02, F + 1.45, X1 - X0, 0.04, 2.9)
    bays = [(x, 0.98, F + 1.05, 0.72) for x in C.STATION_XS]
    arcade(k, LIME, X0, X1, Y1 - 0.18, Y1 - 0.04, F, F + 2.75, bays)
    for x, hw, spring, rise in bays:
        ak.add_arch_ring(k.bm("terracotta"), x, Y1 - 0.20, spring, hw, rise, 0.16, 0.10, segs=11)
    for x in (-4.9, -2.4, 0.0, 2.4, 4.9):
        k.box(LIME, x, Y1 - 0.24, F + 0.52, 0.40, 0.20, 1.04, bevel=0.03)
        k.box("limestone", x, Y1 - 0.25, F + 1.05, 0.50, 0.26, 0.12, bevel=0.02)
        inlay_front(k, "#A9B8B4", x, Y1 - 0.34, F + 0.34, 0.36, 0.60)  # damp rising
    # Steam main and its branches
    k.tube("copper", [(X0 + 0.1, 1.86, F + 1.93), (X1 - 0.1, 1.86, F + 1.93)], 0.065, segs=10)
    for x in (-2.4, 2.4):
        k.cyl("brass", x, 1.86, F + 1.93, 0.10, 0.10, 0.12, segs=12, axis="X")


def _hank(k, mat, x, y, z, h=0.46) -> None:
    """Skein of dyed yarn hanging from a pole at `z`."""
    k.lathe(mat, x, y, z - h, [(0.05, 0.0), (0.085, 0.05), (0.080, h * 0.6), (0.060, h * 0.8), (0.070, h + 0.05)], segs=8)
    k.cyl("cream" if mat != "cream" else "indigo", x, y, z - h * 0.28, 0.078, 0.074, 0.06, segs=8)


def _overhead(k) -> None:
    y, z = 0.30, F + 2.17
    k.cyl("oak", -2.75, y, z, 0.045, 0.045, 5.1, segs=8, axis="X")
    cols = (RED, "weld", "indigo", "moss", "#D77F4C", "plum", "teal", "cream", RED, "indigo", "weld", "rose", "moss", "#4A6A94", "plum")
    for i, m in enumerate(cols):
        if i not in (4, 10):
            _hank(k, m, -5.12 + i * 0.335, y, z)
    k.sign("DYE HOUSE", 4.10, 0.30, F + 2.12, 1.75, h=0.34, board="#2F4A6A", ink="#F0E7D2")
    for x in (2.42, 0.02):
        k.beam("brass", (x, -0.35, F + 2.36), (x, -0.35, F + 2.75), 0.035)
        k.lathe("copper", x, -0.35, F + 2.26, [(0.20, 0.0), (0.11, 0.07), (0.05, 0.12)], segs=12)
        k.ball("glow", x, -0.35, F + 2.24, 0.08, detail=1)


def _dyewood_mill(k) -> None:
    """Room 0: a granite edge runner crushing madder root in its pan, casks of drugs around it."""
    x, y = -3.62, 1.05
    k.cyl("oak", x, y, F + 0.18, 0.74, 0.74, 0.36, segs=22)
    k.cyl("limestone", x, y, F + 0.42, 0.82, 0.82, 0.14, segs=22)
    k.cyl(RED, x, y, F + 0.495, 0.70, 0.70, 0.02, segs=22)
    k.cyl("oak", x, y, F + 1.20, 0.10, 0.08, 1.45, segs=10)
    cog(k, "slateblue", x, y - 0.02, F + 1.80, 0.36, t=0.10, teeth=16, spokes=5, axis="Z")
    # The stone rolls on its edge, seen face on
    k.cyl("#A7A49C", x - 0.10, y - 0.40, F + 0.92, 0.42, 0.42, 0.20, segs=26, axis="Y")
    k.cyl("oak", x - 0.10, y - 0.52, F + 0.92, 0.14, 0.14, 0.08, segs=12, axis="Y")
    k.cyl("iron", x - 0.10, y - 0.56, F + 0.92, 0.06, 0.06, 0.08, segs=10, axis="Y")
    for a in range(0, 360, 60):
        c, s = math.cos(math.radians(a + 15)), math.sin(math.radians(a + 15))
        inlay_front(k, "#8B877E", x - 0.10 + c * 0.27, y - 0.50, F + 0.92 + s * 0.27, 0.07, 0.07, lozenge=True)
    k.beam("oak", (x - 0.10, y - 0.40, F + 0.92), (x, y, F + 0.92), 0.10)
    for bx, by, m, label in ((-4.95, 0.98, "oak", "MADDER"), (-4.98, 0.50, "timber", "WELD")):
        k.barrel(bx, by, F, s=1.15, mat=m)
        k.box("paper", bx, by - 0.235, F + 0.33, 0.38, 0.02, 0.15)
        k.text(label, bx, by - 0.255, F + 0.33, size=0.10, mat="coal")
    k.shelf(-3.60, 2.05, F + 0.75, w=1.30, h=0.90, d=0.18, rows=2, goods="jars", mat="oak")
    k.worker(-2.72, 0.72, F, face=170, pose="push", coat="tan", hat="cap", apron=RED)


def _dash_wheel(k) -> None:
    """Room 1: the dash wheel, a hollow drum that tumbles cloth in running water."""
    x, y, r = -1.16, 1.25, 0.76
    z = F + 0.94
    k.box("oak", x, y, F + 0.20, 1.80, 0.76, 0.40, bevel=0.02)
    k.box("#8FB3BC", x, y, F + 0.41, 1.66, 0.62, 0.02)
    k.cyl("oak", x, y, z, r, r, 0.46, segs=30, axis="Y")
    ak.add_arch_ring(k.bm("iron"), x, y - 0.24, z, r - 0.09, r - 0.09, 0.10, 0.05, segs=16)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        px, pz = x + math.cos(a) * 0.42, z + math.sin(a) * 0.42
        k.cyl("limestone", px, y - 0.235, pz, 0.215, 0.215, 0.04, segs=18, axis="Y")
        k.cyl("coal", px, y - 0.25, pz, 0.165, 0.165, 0.04, segs=18, axis="Y")
        k.ball(("paper", "rose", "paper", "weld")[i], px, y - 0.26, pz - 0.05, 0.115, sy=0.5, detail=1)
    k.cyl("brass", x, y - 0.27, z, 0.11, 0.11, 0.08, segs=14, axis="Y")
    k.box("timber", x, y - 0.37, F + 0.33, 1.86, 0.14, 0.14, bevel=0.015)
    k.tube("copper", [(x + 0.92, 1.86, F + 1.90), (x + 0.92, 1.30, F + 1.90), (x + 0.92, 1.30, F + 1.66)], 0.06)
    for px, pz, q in ((x + 0.90, 0.50, 0.10), (x + 0.74, 0.46, 0.08), (x - 0.86, 0.46, 0.09)):
        k.ball("steam", px, y - 0.30, F + pz, q, detail=1)
    k.worker(-0.02, 0.86, F, face=165, pose="work", coat="slateblue", skirt=True, hat="bonnet", apron="linen")


def _copper(k) -> None:
    """Room 2, the hero."""
    x, y = 1.28, 1.05
    k.cyl("redbrick", x, y, F + 0.46, 0.84, 0.84, 0.92, segs=22)
    for z, m in ((0.05, "limestone"), (0.93, "limestone")):
        k.cyl(m, x, y, F + z, 0.90, 0.90, 0.10, segs=22)
    for z in (0.34, 0.62):
        k.cyl("#C98B6C", x, y, F + z, 0.850, 0.850, 0.07, segs=22)
    k.box("redbrick", x - 0.02, y - 0.80, F + 0.50, 0.74, 0.20, 0.74, bevel=0.015)
    k.box("ember", x - 0.02, y - 0.905, F + 0.50, 0.42, 0.03, 0.34)
    k.cyl("ember", x - 0.02, y - 0.905, F + 0.66, 0.21, 0.21, 0.03, segs=16, axis="Y")
    ak.add_arch_ring(k.bm("iron"), x - 0.02, y - 0.92, F + 0.66, 0.21, 0.21, 0.07, 0.04, segs=8)
    # Pan and liquor
    k.lathe("copper", x, y, F + 0.98, [(0.70, 0.0), (0.80, 0.12), (0.84, 0.30), (0.90, 0.34)], segs=26, smooth=False)
    k.cyl("brass", x, y, F + 1.33, 0.92, 0.92, 0.05, segs=26)
    k.cyl("#8E2B2B", x, y, F + 1.355, 0.80, 0.80, 0.02, segs=26)
    # Winch over the copper and the cloth coming up over it
    zr = F + 1.88
    for s in (-1, 1):
        k.box("oak", x + s * 0.98, y + 0.05, F + 0.98, 0.13, 0.15, 1.96)
        k.cyl("oak", x + s * 0.66, y + 0.05, zr, 0.24, 0.24, 0.07, segs=8, axis="X")
    k.cyl("oak", x, y + 0.05, zr, 0.05, 0.05, 2.0, segs=8, axis="X")
    k.cyl(RED, x, y + 0.05, zr, 0.17, 0.17, 1.22, segs=10, axis="X")
    zb, zt, yb, yt = F + 1.36, zr + 0.10, y - 0.42, y - 0.10
    k.sheet(RED, (x - 0.46, yb, zb), (x + 0.46, yb, zb), (x + 0.58, yt, zt), (x - 0.58, yt, zt), nx=1, nz=1)
    for i in range(5):
        t0, t1 = -0.80 + i * 0.36, -0.66 + i * 0.36
        inlay(k, "#8E2B2B" if i % 2 else "#D0584A", [(x + t0 * 0.46, yb, zb), (x + t1 * 0.46, yb, zb), (x + t1 * 0.58, yt, zt), (x + t0 * 0.58, yt, zt)])
    k.wheel("iron", x + 1.10, y + 0.05, zr, 0.24, t=0.06, spokes=5, axis="X")
    for dx, dy, dz, q in ((-0.64, -0.30, 0.08, 0.14), (-0.76, -0.24, 0.26, 0.16), (-0.88, -0.10, 0.48, 0.13), (0.66, -0.34, 0.08, 0.13), (0.76, -0.26, 0.24, 0.15)):
        k.ball("steam", x + dx, y + dy, F + 1.36 + dz, q)
        k.ball("steam", x + dx + 0.12, y + dy + 0.05, F + 1.42 + dz, q * 0.75)
    # The master dyer on his step, stirring with a pole
    k.box("oak", 2.52, 0.80, F + 0.24, 0.66, 0.60, 0.48, bevel=0.015)
    k.worker(2.50, 0.78, F + 0.48, face=165, pose="work", coat="cream", hat="none", apron=RED)
    k.beam("oak", (2.62, 0.62, F + 1.56), (1.72, 0.66, F + 1.34), 0.06)
    k.heap("coal", 0.12, 0.62, F, r=0.26, h=0.18, n=8)


def _drying_rails(k) -> None:
    """Room 3: lengths of finished colour hung over rails."""
    zt = F + 1.88
    for px in (3.02, 5.18):
        k.box("oak", px, 1.55, F + 0.98, 0.11, 0.12, 1.96)
    k.cyl("oak", 4.10, 1.55, zt, 0.05, 0.05, 2.3, segs=8, axis="X")
    for i, (m, m2, drop) in enumerate((("weld", "#E3C06A", 1.45), ("teal", "#6FA3A2", 1.25), ("#D77F4C", "#E59E6E", 1.50), ("plum", "#8A6380", 1.30))):
        x = 3.38 + i * 0.49
        k.sheet(m, (x - 0.21, 1.46, zt - drop), (x + 0.21, 1.46, zt - drop), (x + 0.21, 1.48, zt + 0.05), (x - 0.21, 1.48, zt + 0.05), nx=6, nz=1, ripple=0.018, waves=1.5)
        inlay(k, m2, [(x - 0.03, 1.435, zt - drop + 0.03), (x + 0.07, 1.435, zt - drop + 0.03), (x + 0.07, 1.455, zt), (x - 0.03, 1.455, zt)])
    k.worker(4.62, 0.95, F, face=100, pose="reach", coat="moss", skirt=True, hat="none", apron="linen")
    k.box("rope", 3.30, 0.72, F + 0.16, 0.56, 0.40, 0.32, bevel=0.02)
    for i, m in enumerate(("teal", "weld", RED)):
        k.ball(m, 3.14 + i * 0.16, 0.72, F + 0.36, 0.13, sz=0.7, detail=1)


def _mangle(k) -> None:
    """Room 4: wet cloth squeezed between two great sycamore bowls."""
    x, y, w = 3.62, -0.92, 1.12
    g = "#4F6F78"
    for s in (-1, 1):
        sx = x + s * (w / 2 + 0.08)
        k.beam(g, (sx, y - 0.30, F), (sx, y - 0.08, F + 0.92), 0.13)
        k.beam(g, (sx, y + 0.30, F), (sx, y + 0.08, F + 0.92), 0.13)
        k.box(g, sx, y, F + 0.94, 0.14, 0.30, 0.12, bevel=0.015)
        k.beam("brass", (sx, y, F + 0.98), (sx, y, F + 1.12), 0.07)
    k.cyl("#E3D3B0", x, y, F + 0.46, 0.17, 0.17, w, segs=18, axis="X")
    k.cyl("#E3D3B0", x, y, F + 0.79, 0.16, 0.16, w, segs=18, axis="X")
    k.sheet("teal", (x - 0.42, y - 0.52, F + 0.18), (x + 0.42, y - 0.52, F + 0.18), (x + 0.42, y - 0.14, F + 0.63), (x - 0.42, y - 0.14, F + 0.63), nx=1, nz=1)
    for i in range(3):
        cx = x - 0.24 + i * 0.24
        inlay(k, "#7FB0AE", [(cx - 0.04, y - 0.52, F + 0.18), (cx + 0.04, y - 0.52, F + 0.18), (cx + 0.04, y - 0.14, F + 0.63), (cx - 0.04, y - 0.14, F + 0.63)])
    k.box("timber", x, y - 0.62, F + 0.13, 1.04, 0.34, 0.26, bevel=0.015)
    k.box("teal", x, y - 0.62, F + 0.25, 0.92, 0.24, 0.08, bevel=0.02)
    k.wheel("iron", x + w / 2 + 0.26, y, F + 0.79, 0.34, t=0.08, spokes=6, axis="X")
    k.worker(4.92, -1.18, F, face=165, pose="push", coat="indigo", hat="cap", apron="linen")


def _winch_vat(k) -> None:
    """Room 5: cloth run round and round through the liquor in endless ropes."""
    x, y, w, d = 1.16, -0.98, 1.56, 0.74
    k.box("timber", x, y, F + 0.23, w, d, 0.46, bevel=0.02)
    for s in (-0.55, 0.0, 0.55):
        k.box("iron", x + s, y - d / 2 - 0.01, F + 0.23, 0.10, 0.03, 0.46)
    k.box("weld", x, y, F + 0.465, w - 0.14, d - 0.14, 0.02)
    zr = F + 0.80
    for s in (-1, 1):
        k.box("timber", x + s * (w / 2 - 0.02), y, F + 0.64, 0.11, 0.16, 0.46)
        k.cyl("oak", x + s * (w / 2 - 0.14), y, zr, 0.21, 0.21, 0.06, segs=8, axis="X")
    k.cyl("oak", x, y, zr, 0.13, 0.13, w - 0.30, segs=8, axis="X")
    for i, m in enumerate(("moss", "#87A05A", "moss")):
        cx = x - 0.38 + i * 0.38
        k.sheet(m, (cx - 0.12, y - 0.27, F + 0.47), (cx + 0.12, y - 0.27, F + 0.47), (cx + 0.12, y - 0.17, zr + 0.10), (cx - 0.12, y - 0.17, zr + 0.10), nx=1, nz=1)
        k.cyl(m, cx, y, zr, 0.20, 0.20, 0.24, segs=10, axis="X")
        inlay(k, "#B5C47E", [(cx - 0.02, y - 0.27, F + 0.48), (cx + 0.05, y - 0.27, F + 0.48), (cx + 0.05, y - 0.17, zr + 0.08), (cx - 0.02, y - 0.17, zr + 0.08)])
    k.worker(2.28, -1.12, F, face=170, pose="work", coat="tan", hat="cap", apron="moss")
    for dx, dz, q in ((-0.60, 0.60, 0.09), (-0.70, 0.76, 0.11)):
        k.ball("steam", x + dx, y - 0.2, F + dz, q)


def _indigo_vats(k) -> None:
    """Room 6: three vats sunk in the floor; cloth comes up green and turns blue in the air."""
    for x, y in ((-1.86, -1.38), (-1.18, -0.78), (-0.50, -1.38)):
        k.cyl("limestone", x, y, F + 0.04, 0.45, 0.43, 0.10, segs=20)
        k.cyl("#22365C", x, y, F + 0.095, 0.35, 0.35, 0.02, segs=20)
        for i in range(3):
            a = i * 2.1 + x
            inlay_top(k, "#8A6A9A" if i else "#5F86B8", x + math.cos(a) * 0.17, y + math.sin(a) * 0.17, F + 0.105, 0.16, 0.10, lozenge=True)
    # Two dyers with a pole, the cloth half out of the middle vat
    k.cyl("oak", -1.18, -0.80, F + 0.82, 0.045, 0.045, 1.62, segs=8, axis="X")
    k.sheet("#6F9A6A", (-1.42, -0.86, F + 0.10), (-0.94, -0.86, F + 0.10), (-0.88, -0.86, F + 0.42), (-1.48, -0.86, F + 0.42), nx=1, nz=1)
    k.sheet("#3E6C9E", (-1.48, -0.86, F + 0.42), (-0.88, -0.86, F + 0.42), (-0.84, -0.86, F + 0.86), (-1.52, -0.86, F + 0.86), nx=1, nz=1)
    for dx in (-0.20, 0.02, 0.22):
        inlay_front(k, "#5F8CBE", -1.18 + dx, -0.86, F + 0.64, 0.06, 0.40)
    k.worker(-2.18, -0.74, F, face=0, pose="work", coat="cream", hat="none", apron="indigo", legs="indigo")
    k.worker(-0.18, -0.74, F, face=180, pose="work", coat="slateblue", hat="cap", apron="indigo", legs="charcoal")


def _bleach(k) -> None:
    """Room 7: grey cloth whitened in cisterns of lime and vitriol."""
    for x, m, y in ((-4.10, "#D8E3D2", -0.86), (-3.18, "#EFEBDD", -0.86)):
        k.box("limestone", x, y, F + 0.23, 0.86, 0.80, 0.46, bevel=0.025)
        k.box("sandstone", x, y - 0.41, F + 0.23, 0.60, 0.02, 0.26)
        k.box(m, x, y, F + 0.465, 0.64, 0.58, 0.02)
    for dx, dz, w in ((-0.14, 0.50, 0.40), (0.10, 0.56, 0.34), (-0.02, 0.63, 0.24)):
        k.cyl("paper", -3.18 + dx, -0.82, F + dz, 0.09, 0.09, w, segs=8, axis="X")
    k.sheet("paper", (-3.06, -1.30, F + 0.08), (-2.80, -1.30, F + 0.08), (-2.80, -1.28, F + 0.52), (-3.06, -1.28, F + 0.52), nx=2, nz=1)
    k.sheet("paper", (-3.06, -1.28, F + 0.52), (-2.80, -1.28, F + 0.52), (-2.86, -0.80, F + 0.54), (-3.10, -0.80, F + 0.54), nx=1, nz=1)
    k.worker(-3.66, -0.26, F, face=285, pose="work", coat="rose", skirt=True, hat="bonnet", apron="paper")
    k.beam("oak", (-3.52, -0.62, F + 0.92), (-4.12, -0.92, F + 0.46), 0.05)
    k.barrel(-4.66, -1.62, F, s=0.92, mat="oak")
    k.box("paper", -4.66, -1.815, F + 0.27, 0.32, 0.02, 0.14)
    k.text("LIME", -4.66, -1.835, F + 0.27, size=0.12, mat="coal")
    k.carboy(-4.12, -1.66, F, s=0.85)
    k.carboy(-3.72, -1.70, F, s=0.85, fill="acid")


def build_b01(coll=None):
    """Build the dye and bleach works into `coll` (slot 1)."""
    from victorian_kit import Kit

    if coll is None:
        coll = C.get_or_create_collection(C.COLL_Z1, clear=True)
    k = Kit(coll, "B01")
    _room(k)
    _overhead(k)
    _dyewood_mill(k)
    _dash_wheel(k)
    _copper(k)
    _drying_rails(k)
    _mangle(k)
    _winch_vat(k)
    _indigo_vats(k)
    _bleach(k)
    k.finish()
    return coll


if __name__ == "__main__":
    build_b01()
