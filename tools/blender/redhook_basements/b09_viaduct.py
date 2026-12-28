"""Red Hook basement B9: the underground railway and its goods station.

Stock-brick arches over a ballasted road. A tank engine draws coal out of the tunnel mouth; beyond the buffers are the
turntable crane and the booking office, and the platform in front carries the bookstall, signals, travellers and parcels.
"""

from __future__ import annotations

import math

import coords
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak
from redhook_basements.b05_archives import gaslight, slope

Z = coords.SLOT1_Z_FLOOR
P = Z + 0.16  # platform level
EDGE = 0.22  # where the platform stops and the track bed begins
STOCK, RUST, STEEL = "#DDBE82", "#A8523C", "#B7C0C4"
LAKE, GREEN, NAVY, GOLD = "#B23A34", "#3F7257", "#3C5878", "#E3B84E"
RAIL_Y = (0.84, 1.46)
TRACK = 1.15


def _room(k) -> None:
    k.box("gravel", 0, 1.21, Z + 0.015, 10.8, 1.98, 0.03)
    for i in range(16):
        k.box("umber", -4.9 + 0.46 * i, TRACK, Z + 0.045, 0.17, 0.98, 0.05)
    for y in RAIL_Y:
        k.box(STEEL, -1.55, y, Z + 0.10, 7.7, 0.06, 0.08)
    # Platform: flags, a white nosing and its brick face
    k.box("#C9BFA8", 0, (EDGE - 2.0) / 2, Z + 0.07, 10.8, EDGE + 2.0, 0.14)
    for j in range(3):
        for i in range(9):
            k.box(("#DCD3BC", "#CDC3AA", "#D6CBB0")[(i + 2 * j) % 3], -4.8 + 1.2 * i, -1.66 + 0.66 * j, Z + 0.147, 1.17, 0.63, 0.024)
    k.box("cream", 0, EDGE - 0.10, Z + 0.15, 10.8, 0.24, 0.05)
    # The booking hall stands on the platform level too
    k.box("#C9BFA8", 3.95, 1.20, Z + 0.07, 2.9, 2.0, 0.14)
    for i in range(3):
        for j in range(3):
            k.box("#B5614A" if (i + j) % 2 else "#DCD3BC", 3.0 + 0.95 * i, 0.55 + 0.65 * j, Z + 0.15, 0.94, 0.64, 0.02)
    k.box(STOCK, 0, 2.17, Z + 1.2, 10.8, 0.05, 2.4)
    k.box(RUST, 0, 2.14, Z + 0.22, 10.8, 0.05, 0.44)
    for x, rx in ((-3.15, 1.12), (-0.55, 1.12), (1.95, 1.05)):
        ak.add_arch_ring(k.bm(RUST), x, 2.10, Z + 1.20, rx, 0.62, 0.16, 0.12, segs=14)
        k.box("#B79A66", x, 2.13, Z + 0.82, rx * 2, 0.03, 0.78)
    for x in (-4.42, -1.85, 0.72):
        k.box(RUST, x, 2.06, Z + 0.62, 0.34, 0.16, 1.24)
        k.box("limestone", x, 2.05, Z + 1.24, 0.42, 0.20, 0.10)


def _tunnel(k) -> None:
    """Headwall on the left; the train comes out of its side."""
    x0, x1, y0, y1 = -5.38, -4.52, 0.42, 2.12
    k.box(RUST, (x0 + x1) / 2, y0 + 0.10, Z + 1.2, x1 - x0, 0.20, 2.4)
    k.box(RUST, (x0 + x1) / 2, (y0 + y1) / 2, Z + 2.02, x1 - x0, y1 - y0, 0.76)
    k.box("coal", x0 + 0.1, (y0 + y1) / 2, Z + 0.9, 0.05, y1 - y0, 1.7)
    for i in range(6):
        k.box("limestone", x1 - 0.04 - 0.05 * (i % 2), y0 + 0.02, Z + 0.20 + 0.36 * i, 0.32 - 0.10 * (i % 2), 0.12, 0.32)
    for h in (0.62, 1.34, 2.06):
        k.box("#8E4230", (x0 + x1) / 2 - 0.16, y0 - 0.01, Z + h, 0.54, 0.02, 0.05)
    # Semaphore signal in front of the headwall
    k.box("cream", -5.02, y0 - 0.12, Z + 1.10, 0.07, 0.07, 1.90)
    k.box("#C4452F", -4.80, y0 - 0.15, Z + 1.88, 0.46, 0.03, 0.13)
    k.box("cream", -4.68, y0 - 0.17, Z + 1.88, 0.06, 0.02, 0.13)
    k.cyl("#4FA36B", -5.02, y0 - 0.18, Z + 1.70, 0.065, 0.065, 0.06, segs=12, axis="Y")


def _wheelset(k, xs, r, mat, y=RAIL_Y[0] - 0.04) -> None:
    for x in xs:
        k.wheel(mat, x, y, Z + 0.14 + r, r, t=0.07, spokes=8)
        k.cyl("iron", x, TRACK + 0.3, Z + 0.14 + r, r, r, 0.06, segs=16, axis="Y")


def _coal_wagon(k, x) -> None:
    k.box("umber", x, TRACK, Z + 0.46, 1.42, 0.86, 0.10)
    k.box("#8A5A3C", x, TRACK, Z + 0.74, 1.36, 0.84, 0.46)
    for dx in (-0.66, -0.22, 0.22, 0.66):
        k.box("iron", x + dx, TRACK - 0.43, Z + 0.74, 0.06, 0.03, 0.48)
    k.text("RHC 12", x, TRACK - 0.45, Z + 0.76, size=0.25, mat="cream")
    k.heap("coal", x - 0.24, TRACK, Z + 0.93, r=0.40, h=0.24, n=18)
    k.heap("coal", x + 0.28, TRACK, Z + 0.93, r=0.36, h=0.20, n=16)
    _wheelset(k, (x - 0.42, x + 0.42), 0.17, "iron")
    k.cyl("iron", x + 0.78, TRACK - 0.1, Z + 0.46, 0.06, 0.06, 0.18, segs=10, axis="X")


def _locomotive(k, x) -> None:
    """Condensing tank engine in crimson lake, 2.6 long over the buffers, running to the right."""
    fy = TRACK - 0.42
    k.box("coal", x, TRACK, Z + 0.46, 2.46, 0.80, 0.12)
    k.box(LAKE, x, fy, Z + 0.50, 2.50, 0.04, 0.10)
    _wheelset(k, (x - 0.72, x - 0.10, x + 0.46), 0.25, LAKE)
    _wheelset(k, (x + 0.98,), 0.15, "iron")
    for dx in (-0.72, -0.10, 0.46):
        k.cyl(GOLD, x + dx, fy - 0.02, Z + 0.39, 0.07, 0.07, 0.10, segs=10, axis="Y")
    k.beam(STEEL, (x - 0.72, fy - 0.08, Z + 0.30), (x + 0.46, fy - 0.08, Z + 0.30), 0.06, 0.05)
    k.box("coal", x + 0.92, fy + 0.02, Z + 0.52, 0.42, 0.14, 0.20)
    k.box("brass", x + 0.92, fy - 0.06, Z + 0.52, 0.30, 0.02, 0.05)
    # Boiler, smokebox, chimney, dome and safety valve
    zc = Z + 1.00
    k.cyl(LAKE, x + 0.28, TRACK, zc, 0.36, 0.36, 1.10, segs=26, axis="X")
    for dx in (0.02, 0.40):
        k.cyl("brass", x + dx, TRACK, zc, 0.372, 0.372, 0.045, segs=26, axis="X")
    k.cyl("coal", x + 0.98, TRACK, zc, 0.385, 0.385, 0.40, segs=26, axis="X")
    k.cyl(STEEL, x + 1.19, TRACK, zc, 0.26, 0.24, 0.04, segs=20, axis="X")
    k.lathe("coal", x + 0.98, TRACK, Z, [(0.16, 1.32), (0.105, 1.42), (0.12, 1.80), (0.17, 1.84), (0.17, 1.92)], segs=18)
    k.cyl("brass", x + 0.98, TRACK, Z + 1.86, 0.18, 0.18, 0.07, segs=18)
    k.lathe("brass", x + 0.30, TRACK, Z, [(0.18, 1.32), (0.16, 1.46), (0.15, 1.60), (0.08, 1.70), (0.02, 1.73)], segs=18, smooth=True)
    k.lathe("copper", x - 0.16, TRACK, Z, [(0.10, 1.32), (0.07, 1.44), (0.10, 1.56), (0.04, 1.58)], segs=14)
    # Side tank, cab and bunker
    k.box(LAKE, x - 0.02, fy + 0.10, Z + 0.80, 1.06, 0.18, 0.52)
    for dz in (-0.22, 0.22):
        k.box(GOLD, x - 0.02, fy + 0.0, Z + 0.80 + dz, 0.94, 0.02, 0.035)
    k.text("No. 9", x - 0.02, fy + 0.005, Z + 0.80, size=0.27, mat="cream")
    k.box(LAKE, x - 0.88, TRACK, Z + 0.80, 0.68, 0.84, 0.56)
    k.box(LAKE, x - 0.62, TRACK, Z + 1.36, 0.10, 0.84, 0.60)
    k.box(LAKE, x - 1.16, TRACK, Z + 1.36, 0.10, 0.84, 0.60)
    k.box("#55302C", x - 0.88, TRACK + 0.36, Z + 1.36, 0.50, 0.05, 0.60)
    k.box("coal", x - 0.88, TRACK, Z + 1.69, 0.84, 1.0, 0.08)
    k.box("brass", x - 0.88, fy + 0.0, Z + 1.09, 0.64, 0.05, 0.04)
    k.worker(x - 0.88, TRACK - 0.14, Z + 0.42, face=300, pose="work", coat=NAVY, hat="cap", s=0.92)
    # Buffer beam, lamp and couplings
    k.box("#C4452F", x + 1.24, TRACK, Z + 0.46, 0.08, 0.86, 0.18)
    for dy in (-0.28, 0.28):
        k.cyl("iron", x + 1.33, TRACK + dy, Z + 0.46, 0.05, 0.05, 0.12, segs=10, axis="X")
        k.cyl(STEEL, x + 1.40, TRACK + dy, Z + 0.46, 0.10, 0.10, 0.03, segs=14, axis="X")
    k.box("coal", x + 1.24, TRACK - 0.18, Z + 0.68, 0.12, 0.14, 0.20)
    k.cyl("glow", x + 1.31, TRACK - 0.18, Z + 0.68, 0.055, 0.055, 0.03, segs=10, axis="X")


def _steam(k, x) -> None:
    """Exhaust rolling back along the crown of the vault."""
    for i in range(15):
        t = i / 14
        r = 0.13 + 0.15 * min(1.0, t * 2.2) - 0.05 * t
        for _ in range(3):
            j = k.rng.uniform
            k.ball("steam" if i % 3 else "smoke", x - 3.1 * t + j(-0.6, 0.6) * r, TRACK + 0.15 + j(-0.3, 0.3) * r, Z + 2.02 + 0.10 * min(1.0, t * 5) + j(-0.5, 0.4) * r, r * j(0.75, 1.05))
    for i in range(5):
        k.ball("steam", x + 0.10 + 0.15 * i, TRACK - 0.52, Z + 0.20 + 0.03 * i, 0.08 + 0.022 * i, detail=2)


def _turntable_crane(k, x) -> None:
    k.cyl("iron", x, TRACK, Z + 0.05, 0.86, 0.86, 0.08, segs=30)
    k.cyl("#8C8F8C", x, TRACK, Z + 0.09, 0.78, 0.78, 0.03, segs=30)
    for y in RAIL_Y:
        k.box(STEEL, x, y, Z + 0.13, 1.40, 0.06, 0.06)
    # Flat truck with its crates and the bale coming down on the hook
    k.box("#4E6F8C", x - 0.02, TRACK, Z + 0.44, 1.28, 0.84, 0.13)
    _wheelset(k, (x - 0.38, x + 0.34), 0.15, "iron")
    k.crate(x - 0.40, TRACK, Z + 0.50, w=0.42, d=0.6, h=0.34)
    k.crate(x - 0.40, TRACK + 0.05, Z + 0.84, w=0.34, d=0.46, h=0.26)
    k.bale(x + 0.26, TRACK, Z + 0.70, w=0.58, d=0.5, h=0.36)
    # Hydraulic crane: ram casing, jib, tie and chain
    cx, cy = x + 0.95, 1.62
    k.box("iron", cx, cy, Z + 0.10, 0.50, 0.50, 0.20)
    k.cyl(GREEN, cx, cy, Z + 0.95, 0.12, 0.12, 1.55, segs=16)
    k.cyl(STEEL, cx, cy, Z + 1.78, 0.07, 0.07, 0.2, segs=12)
    for h in (0.24, 0.80, 1.68):
        k.cyl("brass", cx, cy, Z + h, 0.145, 0.145, 0.06, segs=16)
    tip = (x + 0.26, 1.30, Z + 1.62)
    k.beam(GREEN, (cx, cy, Z + 0.70), tip, 0.11)
    k.beam(STEEL, (cx, cy, Z + 1.80), tip, 0.05)
    k.wheel("brass", tip[0], tip[1] - 0.06, tip[2], 0.11, t=0.05, spokes=4)
    k.tube("iron", [tip, (tip[0], 1.16, Z + 1.24)], 0.022, segs=6)
    for s in (-0.24, 0.24):
        k.beam("rope", (tip[0], 1.16, Z + 1.24), (tip[0] + s, 1.12, Z + 1.05), 0.03)
    k.worker(x - 0.92, 0.62, Z + 0.02, face=40, pose="reach", coat="weld", hat="cap", apron="umber")


def _booking_office(k, x) -> None:
    y = 2.02
    k.box("#7B3F2A", x, y, Z + 0.98, 2.06, 0.18, 1.70)
    k.box(GREEN, x, y - 0.10, Z + 0.42, 2.00, 0.04, 0.50)
    k.box("cream", x, y - 0.13, Z + 0.74, 2.14, 0.20, 0.06)
    for i, dx in enumerate((-0.52, 0.52)):
        k.box("#F2DFA8", x + dx, y - 0.10, Z + 1.02, 0.54, 0.03, 0.50)
        ak.add_arch_ring(k.bm("brass"), x + dx, y - 0.12, Z + 1.24, 0.27, 0.10, 0.05, 0.05, segs=10)
        k.beam((NAVY, "#8A5E86")[i], (x + dx, y - 0.13, Z + 0.78), (x + dx, y - 0.13, Z + 1.02), 0.26, 0.05)
        k.ball("skin", x + dx, y - 0.15, Z + 1.11, 0.088, sy=0.6)
        k.ball("umber", x + dx, y - 0.13, Z + 1.145, 0.092, sy=0.6)
        for s in (-0.18, 0.18):
            k.box("brass", x + dx + s, y - 0.16, Z + 1.00, 0.025, 0.02, 0.44)
    k.sign("TICKETS", x, y - 0.16, Z + 1.57, 1.70, 0.32, board="cream", ink=NAVY, size=0.27)
    k.cyl("coal", x, y - 0.20, Z + 1.90, 0.22, 0.22, 0.10, segs=24, axis="Y")
    k.cyl("paper", x, y - 0.26, Z + 1.90, 0.175, 0.175, 0.02, segs=24, axis="Y")
    for a, l in ((0.6, 0.10), (2.0, 0.14)):
        k.beam("coal", (x, y - 0.28, Z + 1.90), (x + l * math.cos(a), y - 0.28, Z + 1.90 + l * math.sin(a)), 0.028)
    # Queue at the window
    k.worker(x - 0.98, 1.26, P, face=70, pose="stand", coat="umber", hat="topper")
    k.worker(x - 0.02, 1.10, P, face=100, pose="stand", coat="#8A5E86", skirt=True, hat="bonnet", holds="bucket")
    k.box("#8A4F33", x - 0.64, 1.10, P + 0.13, 0.36, 0.16, 0.26)
    k.box("brass", x - 0.64, 1.01, P + 0.20, 0.10, 0.02, 0.06)


def _bookstall(k, x, y) -> None:
    k.box(GREEN, x, y + 0.05, P + 0.22, 1.50, 0.50, 0.44)
    k.sign("NEWS", x, y - 0.22, P + 0.22, 1.36, 0.34, board=GREEN, ink="cream", size=0.30)
    put = slope(k, x, y - 0.22, P + 0.46, 42)
    put("oak", 0, 0.27, 0, 1.56, 0.60, 0.05)
    cols = ("vermilion", "paper", "teal", "weld", "paper", "indigo", "rose", "moss", "paper", "madder", "sulphur", "slateblue")
    for i in range(6):
        for j in range(2):
            put(cols[i + 6 * j], -0.625 + 0.25 * i, 0.14 + 0.27 * j, 0.035, 0.20, 0.23, 0.014)
            put("umber" if cols[i + 6 * j] == "paper" else "paper", -0.625 + 0.25 * i, 0.19 + 0.27 * j, 0.046, 0.14, 0.05, 0.012)
    k.worker(x + 0.30, y + 0.62, P, face=270, pose="work", coat="umber", hat="bowler", s=0.95)
    k.worker(x - 1.00, y + 0.05, P, face=5, pose="stand", coat="#6F8794", hat="topper", holds="paper")


def _signals(k, x, y) -> None:
    """Lever frame with its block instruments; every lever a colour, one of them pulled."""
    k.box("#5F7078", x, y, P + 0.13, 1.30, 0.46, 0.26)
    k.box("brass", x, y - 0.24, P + 0.20, 1.20, 0.02, 0.06)
    for i, m in enumerate(("#C4452F", "#C4452F", "#3E6E9C", "#E0A93A", "#3E6E9C", "coal")):
        lx = x - 0.50 + 0.20 * i
        lean = 0.30 if i == 3 else -0.04
        k.beam(m, (lx, y, P + 0.24), (lx, y - lean, P + 0.74), 0.07)
        k.beam(STEEL, (lx, y - lean, P + 0.72), (lx, y - lean * 1.3, P + 0.90), 0.05)
    k.worker(x - 0.98, y + 0.06, P, face=0, pose="work", coat=NAVY, hat="cap")
    k.box("mahogany", x + 0.92, y + 0.16, P + 0.42, 0.30, 0.24, 0.84)
    k.cyl("brass", x + 0.92, y + 0.03, P + 0.64, 0.11, 0.11, 0.04, segs=16, axis="Y")
    k.cyl("paper", x + 0.92, y + 0.0, P + 0.64, 0.085, 0.085, 0.03, segs=16, axis="Y")
    k.lathe("brass", x + 0.92, y + 0.16, P, [(0.10, 0.84), (0.08, 0.91), (0.02, 0.95)], segs=12)


def _travellers(k, x, y) -> None:
    for dx in (-0.55, 0.55):
        k.beam(GREEN, (x + dx, y - 0.10, P), (x + dx, y - 0.10, P + 0.40), 0.06)
        k.beam(GREEN, (x + dx, y + 0.16, P), (x + dx, y + 0.24, P + 0.78), 0.06)
    for i in range(3):
        k.box("oak", x, y - 0.10 + 0.11 * i, P + 0.40, 1.34, 0.09, 0.04)
    for h in (0.56, 0.70):
        k.box("oak", x, y + 0.22, P + h, 1.34, 0.04, 0.10)
    k.worker(x - 0.32, y + 0.06, P, face=275, pose="sit", coat="#C06A5B", skirt=True, hat="bonnet")
    k.worker(x + 0.28, y + 0.06, P, face=268, pose="sit", coat="charcoal", hat="topper", holds="paper", legs="umber")
    # Trunks and a hat box
    k.box("#8A4F33", x + 1.02, y - 0.10, P + 0.17, 0.56, 0.36, 0.34)
    k.box("tan", x + 1.00, y - 0.10, P + 0.45, 0.46, 0.32, 0.22)
    for s in (-0.14, 0.14):
        k.box("umber", x + 1.01 + s, y - 0.28, P + 0.28, 0.05, 0.02, 0.54)
    k.cyl("rose", x + 1.00, y - 0.08, P + 0.66, 0.15, 0.15, 0.20, segs=16)
    k.cyl("cream", x + 1.00, y - 0.08, P + 0.77, 0.165, 0.165, 0.05, segs=16)


def _parcels(k, x, y) -> None:
    """Parcels weighed on the platform machine, and the morning's milk."""
    k.box("iron", x - 0.10, y, P + 0.06, 0.92, 0.62, 0.12)
    k.beam("#C4452F", (x - 0.50, y + 0.20, P + 0.10), (x - 0.50, y + 0.20, P + 0.86), 0.10)
    k.cyl("brass", x - 0.50, y + 0.10, P + 0.88, 0.17, 0.17, 0.08, segs=20, axis="Y")
    k.cyl("paper", x - 0.50, y + 0.05, P + 0.88, 0.135, 0.135, 0.02, segs=20, axis="Y")
    k.beam("coal", (x - 0.50, y + 0.03, P + 0.88), (x - 0.42, y + 0.03, P + 0.96), 0.025)
    for px, pz, w, h, m in ((-0.08, 0.12, 0.40, 0.28, "tan"), (0.20, 0.12, 0.14, 0.40, "oak"), (-0.06, 0.40, 0.32, 0.20, "#B98C55")):
        k.box(m, x + px, y - 0.02, P + pz + h / 2, w, 0.36, h)
        k.box("cream", x + px, y - 0.21, P + pz + h / 2, w * 0.12 + 0.01, 0.01, h)
        k.box("cream", x + px, y - 0.21, P + pz + h / 2, w, 0.01, 0.028)
    for cx, cy in ((0.70, -0.20), (1.06, -0.12), (0.88, 0.16)):
        k.lathe(STEEL, x + cx, y + cy, P, [(0.17, 0), (0.17, 0.05), (0.155, 0.06), (0.135, 0.38), (0.075, 0.50), (0.075, 0.58), (0.10, 0.60), (0.10, 0.66), (0.03, 0.69)], segs=16)
        k.cyl("brass", x + cx, y + cy, P + 0.20, 0.158, 0.155, 0.05, segs=16)
    k.worker(x - 0.94, y + 0.02, P, face=5, pose="carry", coat=GREEN, hat="cap")
    k.worker(x + 1.22, y + 0.42, P, face=190, pose="stand", coat=NAVY, hat="cap")


def _dressing(k) -> None:
    k.sign("RED HOOK ROAD", 1.62, 2.02, Z + 1.80, 1.72, 0.32, board="cream", ink="#A8323A", size=0.215)
    k.box("#C4452F", -3.30, 2.08, Z + 1.36, 0.74, 0.03, 0.50)
    k.text("GIN", -3.30, 2.06, Z + 1.36, size=0.32, mat="cream")
    for x in (-2.72, 2.42):
        k.lamp(x, -0.12, P, h=1.95)


def build_b09(coll):
    """Build B9 inside the Slot 1 bounds."""
    k = Kit(coll, "B09", seed=9)
    _room(k)
    _tunnel(k)
    _coal_wagon(k, -3.80)
    _locomotive(k, -1.42)
    _steam(k, -0.46)
    _turntable_crane(k, 1.30)
    _booking_office(k, 3.86)
    _parcels(k, 3.6, -0.95)
    _travellers(k, 1.2, -0.95)
    _signals(k, -1.2, -0.95)
    _bookstall(k, -3.6, -0.95)
    _dressing(k)
    k.finish()
    gaslight(coll, "B09_Gaslight", energy=100.0)
