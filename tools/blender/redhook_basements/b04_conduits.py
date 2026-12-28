"""Red Hook B4, Catacomb Conduits: the new sewers and the gasworks under London.

No room at all but a meeting of tunnels: blue brick walks on both sides of a green stream, lit by lanterns on the left
and by retorts on the right. Round the stations of `coords.ROOM_XY`:

    back row, left to right     miners in a timbered heading, penstock gates, the storm drain, gas retort bench
    front row, right to left    purifiers, gas mains and valves, the pump, lamplighter's store

The hero is the junction in the middle, where two egg-shaped sewers join the great one and pour out towards us.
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
from shell import inlay, inlay_front, inlay_top

B = C.SLOT1_Z_FLOOR + 0.01  # bed of the channel
F = C.SLOT1_Z_FLOOR + 0.24  # top of the brick walks
W = B + 0.10                # water
X0, X1, Y0, Y1 = C.SLOT1_X_MIN, C.SLOT1_X_MAX, C.SLOT1_Y_MIN, C.SLOT1_Y_MAX
BLUE = "#6A7382"            # Staffordshire blue brick
STOCK = "#C6A768"           # yellow London stock brick
CLAY = "#A9794C"
WATER = "#5F8F86"
FOAM = "#C9DCCB"
CH = 0.62                   # half width of the channel
FACE = 1.58                 # near face of the junction


def _egg(cx, z, r, grow=0.0, n=18):
    """Outline of an egg-shaped sewer, `r` at the springing and `3r` high, standing on `z`; clockwise from its toe."""
    r1, zc = r + grow, z + 2 * r
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 - 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        if s >= 0:
            pts.append((cx + c * r1, zc + s * r1))
        else:
            half = r1 * (abs(c) ** 0.85) * (1.0 if c >= 0 else -1.0)
            pts.append((cx + half * (1.0 - 0.18 * abs(s)), zc + s * (2 * r + grow)))
    return pts[:-1]


def _tunnel(k, cx, z, r, y0, ring=0.17, brick=STOCK) -> None:
    """Brick ring standing proud of the face at `y0`, and the barrel running back into the dark."""
    inner, outer = _egg(cx, z, r), _egg(cx, z, r, ring)
    n = len(inner)
    for m, lo, hi, a, b in ((brick, inner, outer, y0 - 0.12, y0 + 0.10),):
        bm = k.bm(m)
        rings = [[bm.verts.new((x, y, zz)) for x, zz in loop] for loop, y in ((lo, a), (hi, a), (hi, b), (lo, b))]
        for i in range(n):
            j = (i + 1) % n
            for q in range(4):
                bm.faces.new((rings[q][i], rings[q][j], rings[(q + 1) % 4][j], rings[(q + 1) % 4][i]))
    # Voussoirs: every other one in blue
    for i in range(0, n, 2):
        j = (i + 1) % n
        q = [inner[i], inner[j], outer[j], outer[i]]
        inlay(k, BLUE, [(x, y0 - 0.12, zz) for x, zz in q])
    # The barrel is drawn as darkening rings, each smaller and a little higher, as an engraver would
    for i, m in enumerate(("#B07A52", "#7E523B", "#4C342B", "#231D1C")):
        loop = _egg(cx, z + 0.05 * i, r * (1.0 - 0.17 * i))
        bm = k.bm(m)
        bm.faces.new([bm.verts.new((x, y0 - 0.012 * (i + 1), zz)) for x, zz in loop])


def _ground(k) -> None:
    # Bed, water and the two walks with stone kerbs
    k.box("crypt", 0, (Y0 + Y1) / 2, B - 0.02, X1 - X0, Y1 - Y0, 0.036)
    k.box(WATER, 0, (Y0 + FACE) / 2, B + 0.05, 2 * CH, FACE - Y0, 0.10)
    for x0, x1 in ((X0, -CH), (CH, X1)):
        cx, w = (x0 + x1) / 2, x1 - x0
        k.box(BLUE, cx, (Y0 + Y1) / 2, (B + F) / 2, w, Y1 - Y0, F - B)
        k.box(STOCK, cx, Y0 + 0.02, F - 0.10, w, 0.05, 0.07)
        n = int(w / 0.46)
        for i in range(n):
            for j in range(7):
                if (i + 2 * j) % 3:
                    inlay_top(k, ("#7F8896", "#59626F", "#747D88")[(i + j) % 3], x0 + 0.28 + (i + 0.5 * (j % 2)) * 0.44, Y0 + 0.34 + j * 0.40, F, 0.40, 0.18)
    for s in (-1, 1):
        k.box("limestone", s * (CH + 0.07), (Y0 + FACE) / 2, F + 0.01, 0.16, FACE - Y0, 0.07, bevel=0.012)
    # Ripples and foam running out of the junction
    for i, (x, y, w) in enumerate(((-0.30, 0.55, 0.30), (0.25, 0.30, 0.34), (-0.10, 0.00, 0.40), (0.32, -0.32, 0.26), (-0.34, -0.60, 0.26), (0.10, -0.92, 0.42), (-0.24, -1.26, 0.34), (0.30, -1.56, 0.28), (-0.05, -1.80, 0.40))):
        inlay_top(k, FOAM if i % 2 else "#86B0A4", x, y, W, w * 1.15, 0.13, lozenge=True, soft=True)


def _junction(k) -> None:
    """The hero: the great sewer with a branch on each side, their bricks interlocking."""
    k.box("#CDB07A", 0, (FACE + Y1) / 2, F + 1.35, 5.20, Y1 - FACE, 2.9)
    # Odd bricks picked out in the stock-brick face, clear of the three rings
    for i in range(26):
        for j in range(13):
            x, z = -2.28 + (i + 0.5 * (j % 2)) * 0.18, F + 0.12 + j * 0.15
            if (3 * i + 5 * j) % 7 < 3 and abs(x) < 2.30:
                inlay_front(k, ("#B9935C", "#DEC592", "#C08A5A")[(i + j) % 3], x, FACE, z, 0.16, 0.075)
    for x, m in ((-2.52, STOCK), (2.52, STOCK)):
        k.box(m, x, FACE - 0.06, F + 1.35, 0.26, 0.24, 2.9, bevel=0.015)
        for i in range(5):
            k.box(BLUE, x, FACE - 0.08, F + 0.20 + i * 0.44, 0.30, 0.28, 0.13, bevel=0.012)
    y = FACE
    _tunnel(k, 0.0, B + 0.02, 0.64, y, ring=0.19, brick="#B4553D")
    for s in (-1, 1):
        _tunnel(k, s * 1.60, F + 0.10, 0.47, y, ring=0.16, brick="terracotta")
        # Branch water falls over its stone lip into a side channel and round to the stream
        k.box("limestone", s * 1.60, y - 0.18, F + 0.10, 0.70, 0.16, 0.16, bevel=0.015)
    inlay_front(k, WATER, 0.0, y - 0.055, W + 0.06, 0.70, 0.24)
    for x, zz in ((-0.32, 0.03), (0.0, 0.05), (0.34, 0.03), (-0.16, 0.10), (0.18, 0.11)):
        k.ball(FOAM, x, y - 0.12, W + zz, 0.10, sz=0.6, detail=1)
    # Keystone with the board's date
    k.box("limestone", 0, y - 0.18, B + 2.02, 0.74, 0.12, 0.28, bevel=0.015)
    k.text("1865", 0, y - 0.25, B + 2.015, size=0.24, mat="coal", depth=0.006)
    # A lantern hung in the crown of the great sewer
    k.beam("iron", (0.0, y - 0.16, B + 1.92), (0.0, y - 0.16, B + 1.72), 0.04)
    k.lathe("glow", 0.0, y - 0.16, B + 1.50, [(0.08, 0.0), (0.12, 0.18)], segs=8)
    k.lathe("brass", 0.0, y - 0.16, B + 1.68, [(0.15, 0.0), (0.04, 0.09)], segs=8)


def _penstocks(k) -> None:
    """Room 1: an iron penstock half raised by its handwheel over the left branch."""
    x, y = -1.60, FACE - 0.22
    for s in (-1, 1):
        k.box("#3F5A66", x + s * 0.60, y, F + 0.92, 0.14, 0.14, 1.84, bevel=0.012)
    k.box("#3F5A66", x, y, F + 1.84, 1.36, 0.18, 0.15, bevel=0.015)
    k.box("#A9BABB", x, y - 0.02, F + 1.10, 1.06, 0.08, 0.72, bevel=0.012)
    for dz in (-0.22, 0.0, 0.22):
        k.box("#3F5A66", x, y - 0.07, F + 1.10 + dz, 1.06, 0.04, 0.09)
    k.cyl("brass", x, y - 0.02, F + 1.66, 0.06, 0.06, 0.50, segs=10)
    k.wheel("crimson", x, y - 0.18, F + 1.72, 0.30, t=0.07, spokes=6)
    # Water let under it
    k.box(WATER, x, y - 0.02, F + 0.30, 0.72, 0.05, 0.42)
    for dx in (-0.24, 0.0, 0.24):
        inlay_front(k, FOAM, x + dx, y - 0.045, F + 0.30, 0.07, 0.34)
    k.box("limestone", x, y - 0.32, F + 0.035, 1.20, 0.60, 0.07, bevel=0.012)
    k.box(WATER, x + 0.10, y - 0.32, F + 0.075, 0.90, 0.44, 0.02)
    k.box(WATER, x + 0.75, y - 0.32, F + 0.062, 0.52, 0.30, 0.02)
    k.worker(-2.36, 0.62, F, face=40, pose="reach", coat="#5F86B8", hat="cap", legs="soot")


def _storm_drain(k) -> None:
    """Room 2: flushers in waders raking silt out of the right branch by lantern light."""
    x, y = 1.60, FACE - 0.16
    k.box(WATER, x, y - 0.30, F + 0.02, 1.10, 0.62, 0.05)
    k.box(WATER, x - 0.76, y - 0.30, F + 0.02, 0.60, 0.30, 0.05)
    for dx, dy, w in ((-0.3, -0.2, 0.30), (0.2, -0.42, 0.36), (0.36, -0.15, 0.22)):
        inlay_top(k, FOAM, x + dx, y + dy, F + 0.045, w, 0.12, lozenge=True, soft=True)
    k.heap("#5C4C3A", x + 0.44, y - 0.10, F + 0.02, r=0.30, h=0.24, n=8)
    k.worker(1.26, 0.86, F, face=60, pose="work", coat="#C9A24A", hat="cap", legs="#3A3330", holds="broom")
    k.worker(2.18, 0.52, F, face=130, pose="stride", coat="soot", hat="bowler", legs="#3A3330")
    k.lathe("glow", 2.02, 0.42, F + 0.46, [(0.07, 0.0), (0.095, 0.17)], segs=8)
    k.lathe("brass", 2.02, 0.42, F + 0.63, [(0.12, 0.0), (0.04, 0.08)], segs=8)
    k.cyl("brass", 2.02, 0.42, F + 0.44, 0.09, 0.09, 0.05, segs=8)


def _heading(k) -> None:
    """Room 0: miners driving the next length through the clay under timber."""
    # Raw ground: clay with gravel over it
    k.box(CLAY, -4.02, Y1 - 0.20, F + 0.75, 2.76, 0.38, 1.60)
    k.box("#8F8267", -4.02, Y1 - 0.22, F + 1.70, 2.76, 0.42, 0.40)
    k.box("#7A5B3C", -4.02, Y1 - 0.20, F + 2.20, 2.76, 0.38, 0.70)
    for i in range(9):
        k.ball("limestone", -5.2 + i * 0.30, Y1 - 0.42, F + 1.60 + 0.16 * (i % 3) * 0.7, 0.07 + 0.02 * (i % 2), sz=0.7, detail=1, smooth=False)
    # The face, stepped, and its timbering
    cx, y = -3.72, 1.55
    k.cyl("#3A2E25", cx, Y1 - 0.41, F + 0.86, 0.72, 0.72, 0.06, segs=24, axis="Y")
    k.box("#3A2E25", cx, Y1 - 0.41, F + 0.44, 1.44, 0.06, 0.88)
    for dx, dz, r in ((-0.30, 0.30, 0.34), (0.30, 0.26, 0.32), (0.02, 0.52, 0.36), (-0.36, 0.74, 0.24), (0.34, 0.72, 0.25)):
        k.ball(CLAY, cx + dx, Y1 - 0.42, F + dz, r, sy=0.5, detail=1, smooth=False)
    for dx in (-0.80, 0.80):
        k.box("oak", cx + dx, y - 0.10, F + 0.80, 0.16, 0.18, 1.60)
        k.beam("oak", (cx + dx, y - 0.10, F + 1.18), (cx + dx * 0.52, y - 0.10, F + 1.60), 0.11)
    k.box("oak", cx, y - 0.10, F + 1.66, 1.92, 0.22, 0.17)
    for i in range(6):
        k.box("timber", cx - 0.75 + i * 0.30, y + 0.10, F + 1.80, 0.26, 0.42, 0.07)
    # Spoil truck on rails, half full
    for s in (-0.16, 0.16):
        k.box("iron", -4.06, 0.60 + s, F + 0.02, 2.3, 0.05, 0.05)
    k.box("#7A4B3A", -4.66, 0.60, F + 0.36, 0.78, 0.46, 0.38, bevel=0.02)
    for s in (-0.24, 0.24):
        k.cyl("iron", -4.66 + s, 0.34, F + 0.13, 0.12, 0.12, 0.06, segs=14, axis="Y")
    k.heap(CLAY, -4.66, 0.60, F + 0.52, r=0.34, h=0.24, n=8)
    k.worker(-3.92, 1.06, F, face=65, pose="work", coat="cream", hat="cap", legs="umber", holds="hammer")
    k.worker(-3.02, 0.90, F, face=130, pose="push", coat="madder", hat="none", legs="soot")
    k.beam("oak", (-3.26, 1.18, F + 0.86), (-3.50, 1.50, F + 0.24), 0.05)


def _retorts(k) -> None:
    """Room 3: the retort bench, coal baked for gas behind six glowing mouths."""
    x, y = 3.98, 1.78
    k.box("redbrick", x, y, F + 1.02, 2.56, 0.72, 2.04, bevel=0.02)
    for dz in (0.10, 1.02, 1.92):
        k.box(STOCK, x, y - 0.37, F + dz, 2.58, 0.04, 0.09)
    yf = y - 0.36
    for i in range(3):
        for j in range(2):
            cx, cz = x - 0.80 + i * 0.80, F + 0.46 + j * 0.88
            lit = (i + j) % 3 != 1
            k.cyl("iron", cx, yf - 0.05, cz, 0.285, 0.285, 0.14, segs=20, axis="Y")
            if lit:
                k.cyl("ember", cx, yf - 0.125, cz, 0.215, 0.215, 0.03, segs=18, axis="Y")
                inlay_front(k, "glow", cx, yf - 0.14, cz - 0.05, 0.24, 0.14, lozenge=True)
            else:
                k.cyl("#59626B", cx, yf - 0.13, cz, 0.235, 0.235, 0.05, segs=18, axis="Y")
                k.box("brass", cx, yf - 0.17, cz, 0.44, 0.04, 0.07)
    # Ascension pipes to the hydraulic main
    for i in range(4):
        cx = x - 1.20 + i * 0.80
        k.cyl("iron", cx, yf - 0.10, F + 1.06, 0.075, 0.075, 1.86, segs=12)
        for dz in (0.92, 1.70):
            k.cyl("brass", cx, yf - 0.10, F + dz, 0.105, 0.105, 0.06, segs=12)
    k.cyl("#59626B", x, yf - 0.10, F + 2.02, 0.17, 0.17, 2.6, segs=16, axis="X")
    # Stokers
    k.worker(3.18, 0.52, F, face=80, pose="work", coat="cream", hat="none", legs="umber")
    k.beam("iron", (3.22, 0.60, F + 0.84), (3.20, 1.36, F + 0.50), 0.05)
    k.worker(4.72, 0.48, F, face=95, pose="push", coat="madder", hat="cap", legs="soot")
    k.heap("coal", 4.00, 0.72, F, r=0.36, h=0.32, n=12)
    k.box("ember", 3.62, 1.16, F + 0.03, 0.30, 0.18, 0.05, bevel=0.01)


def _purifiers(k) -> None:
    """Room 4: gas bubbled through trays of lime in shallow iron boxes with lifting lids."""
    x, y = 3.66, -1.02
    g = "#6F8F7E"
    for i, cx in enumerate((x - 0.52, x + 0.56)):
        k.box(g, cx, y, F + 0.24, 0.96, 0.80, 0.48, bevel=0.02)
        for dx in (-0.30, 0.0, 0.30):
            k.box("#4E6A5E", cx + dx, y - 0.41, F + 0.24, 0.08, 0.04, 0.46)
        k.box("#4E6A5E", cx, y, F + 0.50, 1.04, 0.88, 0.07, bevel=0.012)
    k.box("#E8E4D2", x - 0.52, y, F + 0.545, 0.84, 0.68, 0.03)
    for i in range(3):
        inlay_top(k, "#B9B79C", x - 0.80 + i * 0.28, y, F + 0.56, 0.08, 0.56)
    # Second box closed, its lid on a small gantry
    k.box(g, x + 0.56, y, F + 0.60, 0.90, 0.74, 0.12, bevel=0.03)
    k.beam("iron", (x + 0.56, y, F + 0.66), (x + 0.56, y, F + 0.90), 0.05)
    k.wheel("crimson", x + 0.56, y - 0.02, F + 0.92, 0.15, t=0.05, spokes=4)
    k.tube("#59626B", [(x + 0.02, y + 0.10, F + 0.72), (x + 0.02, y + 0.10, F + 0.30)], 0.09, segs=12)
    k.worker(4.96, -1.32, F, face=170, pose="work", coat="moss", hat="bowler", apron="linen")
    k.sack(2.72, -1.66, F, s=0.9, mat="paper")


def _gas_mains(k) -> None:
    """Room 5: flanged mains with a great valve and its pressure gauge."""
    x, y = 1.42, -0.98
    c1, c2 = "#8B4F3C", "#59626B"
    k.cyl(c1, x, y + 0.14, F + 0.30, 0.23, 0.23, 1.44, segs=20, axis="X")
    for dx in (-0.66, -0.24, 0.24, 0.66):
        k.cyl(c2, x + dx, y + 0.14, F + 0.30, 0.31, 0.31, 0.08, segs=20, axis="X")
    k.cyl(c1, x, y + 0.14, F + 0.60, 0.17, 0.13, 0.30, segs=16)
    k.cyl("brass", x, y + 0.14, F + 0.80, 0.05, 0.05, 0.22, segs=10)
    k.wheel("crimson", x, y + 0.06, F + 0.88, 0.28, t=0.07, spokes=6)
    k.cyl(c2, x + 0.10, y - 0.34, F + 0.16, 0.13, 0.13, 1.30, segs=16, axis="X")
    for dx in (-0.36, 0.50):
        k.cyl(c1, x + dx, y - 0.34, F + 0.16, 0.18, 0.18, 0.07, segs=16, axis="X")
    k.gauge(x + 0.50, y - 0.06, F + 0.74, r=0.17)
    k.beam("brass", (x + 0.50, y, F + 0.42), (x + 0.50, y, F + 0.60), 0.05)
    k.worker(2.42, -0.86, F, face=165, pose="work", coat="slateblue", hat="cap", apron="tan")


def _pump(k) -> None:
    """Room 6: two men at the beam of a brass-barrelled pump, its hose down in the stream."""
    x, y = -1.58, -0.98
    k.box("oak", x, y, F + 0.10, 1.10, 0.66, 0.20, bevel=0.02)
    for dx in (-0.22, 0.22):
        k.cyl("brass", x + dx, y, F + 0.42, 0.15, 0.15, 0.46, segs=18)
        k.cyl("copper", x + dx, y, F + 0.66, 0.18, 0.18, 0.06, segs=18)
        k.beam("iron", (x + dx, y, F + 0.68), (x + dx, y, F + 0.96), 0.05)
    k.box("#A5483A", x, y, F + 0.62, 0.12, 0.30, 0.76, bevel=0.012)
    k.beam("oak", (x - 0.86, y, F + 0.84), (x + 0.74, y, F + 1.08), 0.09)
    k.tube("umber", [(x + 0.30, y - 0.30, F + 0.24), (x + 0.74, y - 0.44, F + 0.22), (x + 1.08, y - 0.52, F + 0.08), (x + 1.14, y - 0.52, B + 0.12)], 0.075, segs=10)
    k.worker(-2.70, -1.02, F, face=0, pose="work", coat="madder", hat="cap", legs="soot")
    k.worker(-0.92, -0.92, F, face=175, pose="work", coat="umber", hat="bowler", legs="soot")


def _lamp_store(k) -> None:
    """Room 7: the lamplighter fills his lanterns and shoulders his ladder."""
    x, y = -3.86, -0.92
    k.box("#3F6656", x, y + 0.06, F + 0.40, 1.24, 0.42, 0.07, bevel=0.01)
    k.box("#3F6656", x, y + 0.24, F + 0.40, 1.24, 0.05, 0.80)
    for s in (-1, 1):
        k.box("#3F6656", x + s * 0.58, y + 0.06, F + 0.40, 0.10, 0.42, 0.80)
    for i in range(3):
        cx = x - 0.36 + i * 0.36
        k.lathe("glow", cx, y + 0.02, F + 0.47, [(0.075, 0.0), (0.125, 0.22)], segs=6)
        k.lathe("brass", cx, y + 0.02, F + 0.69, [(0.155, 0.0), (0.05, 0.09), (0.02, 0.15)], segs=6)
        k.cyl(("copper", "brass", "copper")[i], cx, y + 0.0, F + 0.14, 0.12, 0.12, 0.27, segs=14)
    k.ladder((-4.94, -1.10, F), (-4.80, -0.52, F + 1.66), w=0.40, rungs=6, mat="oak")
    k.worker(-3.06, -1.42, F, face=200, pose="work", coat="#7A6A8A", hat="topper")
    k.beam("oak", (-3.40, -1.42, F + 0.30), (-3.18, -1.50, F + 1.74), 0.05)
    k.ball("glow", -3.17, -1.50, F + 1.78, 0.075, detail=1)
    k.barrel(-4.42, -1.68, F, s=0.8, mat="#3F6656")
    k.box("paper", -4.42, -1.855, F + 0.22, 0.24, 0.02, 0.12)
    k.text("OIL", -4.42, -1.872, F + 0.22, size=0.11, mat="coal")


def _overhead(k) -> None:
    """A service main slung along the vault, with a drip and two lanterns."""
    y, z = 0.55, F + 2.10
    k.cyl("#59626B", -3.98, y, z, 0.12, 0.12, 2.75, segs=14, axis="X")
    k.cyl("#59626B", 3.98, y, z + 0.02, 0.12, 0.12, 2.75, segs=14, axis="X")
    for x in (-4.9, -3.3, 3.3, 4.9):
        k.cyl("#8B4F3C", x, y, z, 0.17, 0.17, 0.09, segs=14, axis="X")
        k.beam("iron", (x + 0.18, y, z + 0.1), (x + 0.18, y, z + 0.6), 0.045)
    for x in (-2.55, 2.55):
        k.lathe("glow", x, 0.90, F + 1.52, [(0.085, 0.0), (0.125, 0.22)], segs=8)
        k.lathe("brass", x, 0.90, F + 1.74, [(0.16, 0.0), (0.05, 0.10)], segs=8)
        k.cyl("brass", x, 0.90, F + 1.50, 0.11, 0.11, 0.05, segs=8)


def build_b04(coll):
    """Build the sewers and gasworks into `coll` (slot 1)."""
    from victorian_kit import Kit

    k = Kit(coll, "B04")
    _ground(k)
    _junction(k)
    _heading(k)
    _penstocks(k)
    _storm_drain(k)
    _retorts(k)
    _purifiers(k)
    _gas_mains(k)
    _pump(k)
    _lamp_store(k)
    _overhead(k)
    k.finish()
    return coll
