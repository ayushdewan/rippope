"""The top floor of the Hope Brewery: maltings and mash house.

Barley comes up through the trap on the sack hoist, soaks in the steep and dries over the malt kiln. The mill cracks the malt, a
bucket elevator and a copper screw under the ceiling carry the grist to its hopper, and the masher below runs it into the mash
tun. In the last tun copper arms rain hot liquor over the grain. The hops wait in their pockets.
`ch13_hope_brewery.py` builds the house round it.
"""

from __future__ import annotations

import math

from mathutils import Vector

ROLLER_Z = 1.22  # of the malt mill, clear of the sparge arms in front of it
BARLEY, MALT, GRIST, MASH = "#E0B84E", "#D3B064", "#E0C58A", "#D3B064"
HOPS, HOPS_DARK = "grass", "#93B568"
PLANK, PALE_OAK, STAVE = "oak", "#B08D60", "#A5804F"
WORT = "#A97F33"
MOUSE = "#8A8379"
SHAFT_Y, SHAFT_Z = 1.80, 1.86


# ---- parts ------------------------------------------------------------------------------------------------------
def _pyramid(k, mat, x, y, z0, half0, z1, half1) -> None:
    """Four-sided funnel or hood: `half0` and `half1` are half the width and half the depth at the heights `z0` and `z1`."""
    bm = k.bm(mat)
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    lo, hi = ([bm.verts.new((x + sx * h[0], y + sy * h[1], z)) for sx, sy in corners] for h, z in ((half0, z0), (half1, z1)))
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def _hopper(k, x, y, z0, half0, z1, half1, fill, mat=PLANK, heap=0.13) -> None:
    """Planked funnel with iron corners and a rim, heaped with `fill`."""
    _pyramid(k, mat, x, y, z0, half0, z1, half1)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        k.beam("iron", (x + sx * half0[0], y + sy * half0[1], z0), (x + sx * half1[0], y + sy * half1[1], z1), 0.045)
    for s in (-1, 1):
        k.box(PALE_OAK, x, y + s * half1[1], z1, half1[0] * 2 + 0.08, 0.06, 0.09)
        k.box(PALE_OAK, x + s * half1[0], y, z1, 0.06, half1[1] * 2 + 0.08, 0.09)
    _pyramid(k, fill, x, y, z1 + 0.005, (half1[0] - 0.04, half1[1] - 0.04), z1 + heap, (half1[0] * 0.22, half1[1] * 0.22))


def _staves(k, x, y, z0, z1, r, mats, n=22, wall=0.07) -> None:
    """Open round tub of upright staves in the colors `mats`, taken in turn."""
    for i in range(n):
        k.sweep(mats[i % len(mats)], x, y, z0, [(r - wall, 0), (r, 0), (r, z1 - z0), (r - wall, z1 - z0)], a0=360 * i / n, a1=360 * (i + 1) / n, segs=2)


def _chain(k, p0, p1, link=0.115, t=0.013, mat="iron") -> None:
    """Chain of long links, each turned a quarter against the last."""
    a, b = Vector(p0), Vector(p1)
    way = (b - a).normalized()
    side = way.cross(Vector((0, 1, 0))).normalized()
    n = max(1, round((b - a).length / (link * 0.76)))
    for i in range(n):
        mid = a.lerp(b, (i + 0.5) / n)
        across = side if i % 2 == 0 else Vector((0, 1, 0))
        ring = [mid + way * math.cos(math.tau * j / 10) * link * 0.5 + across * math.sin(math.tau * j / 10) * link * 0.30 for j in range(11)]
        k.tube(mat, [tuple(p) for p in ring], t, segs=5, joints=False)


def _hop_heap(k, x, y, z, rx, ry, h, n, r=0.055) -> None:
    """Loose hop cones, light and dark green."""
    for _ in range(n):
        a, q = k.rng.uniform(0, math.tau), k.rng.random() ** 0.5
        k.ball(HOPS if k.rng.random() < 0.7 else HOPS_DARK, x + math.cos(a) * rx * q, y + math.sin(a) * ry * q, z + h * (1 - q * q) + r * 0.6, r * k.rng.uniform(0.8, 1.2), sz=1.2, detail=1, smooth=False)


def _sack_lying(k, x, y, z, length=0.46, r=0.15) -> None:
    """Sack on its side with the mouth to the right, `z` being what it lies on."""
    k.ball("linen", x - length * 0.32, y, z + r, r, sx=1.25, detail=2)
    k.cyl("linen", x, y, z + r, r * 0.97, r * 0.78, length * 0.62, segs=12, axis="X")
    k.cyl("linen", x + length * 0.40, y, z + r, r * 0.62, r * 0.95, length * 0.20, segs=12, axis="X")


def _handwheel(k, x, y, z, r, mat="madder", axis="Y") -> None:
    """Open valve wheel: a round rim on three spokes."""
    k.ring(mat, x, y, z, r, 0.018, axis=axis, segs=18)
    for i in range(3):
        a = math.tau * i / 3 + math.pi / 2
        u, v = math.cos(a) * r, math.sin(a) * r
        k.beam(mat, (x, y, z), (x + u, y, z + v) if axis == "Y" else (x + u, y + v, z), 0.024)
    k.cyl("brass", x, y, z, 0.028, 0.028, 0.08, segs=8, axis=axis)


# ---- back row ---------------------------------------------------------------------------------------------------
def _grain_hoist(k, z) -> None:
    y = 1.15
    # Oak gallows over the trap
    for x in (-4.66, -2.76):
        k.box(PLANK, x, y, z + 1.08, 0.13, 0.15, 2.16)
        k.box(PLANK, x, y, z + 0.05, 0.20, 0.78, 0.10, bevel=0.01)
        s = 1 if x < -3.6 else -1
        k.beam(PLANK, (x, y, z + 1.72), (x + s * 0.36, y, z + 2.10), 0.09)
    k.box(PLANK, -3.71, y, z + 2.17, 2.24, 0.17, 0.16)
    for x in (-4.66, -2.76):
        k.box("iron", x, y - 0.09, z + 2.12, 0.18, 0.02, 0.22)
    # Trap with its two leaves thrown back
    tx = -4.08
    k.box("coal", tx, 1.08, z + 0.010, 0.84, 0.90, 0.020)
    for s in (-1, 1):
        k.box(PALE_OAK, tx + s * 0.53, 1.08, z + 0.21, 0.05, 0.88, 0.44, rot=(0, s * 0.42, 0))
        k.box("iron", tx + s * 0.50, 0.80, z + 0.20, 0.05, 0.06, 0.40, rot=(0, s * 0.42, 0))
    # Rope wheel, drum and sheave
    wx, wy, wz = -3.18, 0.90, z + SHAFT_Z
    k.wheel("madder", wx, wy, wz - 0.16, 0.45, t=0.08, spokes=8)
    k.cyl("iron", wx, 1.35, wz - 0.16, 0.045, 0.045, 1.0, segs=10, axis="Y")
    k.cyl(PALE_OAK, wx, 1.10, wz - 0.16, 0.15, 0.15, 0.26, segs=16, axis="Y")
    k.cyl("brass", wx, wy - 0.08, wz - 0.16, 0.07, 0.07, 0.06, segs=12, axis="Y")
    k.box("iron", wx, 1.30, z + 1.93, 0.10, 0.08, 0.50)
    k.wheel("iron", tx + 0.11, 1.04, z + 1.93, 0.13, t=0.07, spokes=4)
    for dy in (-0.07, 0.07):
        k.box("iron", tx + 0.11, 1.04 + dy, z + 2.02, 0.06, 0.02, 0.24)
    _chain(k, (wx, 1.04, wz - 0.01), (tx + 0.13, 1.04, z + 2.05))
    # The sack on its way up
    _chain(k, (tx, 1.04, z + 1.96), (tx, 1.04, z + 1.50))
    k.ring("iron", tx, 1.04, z + 1.46, 0.055, 0.016)
    k.sack(tx, 1.04, z + 0.90, s=1.35)
    k.cyl("rope", tx, 1.04, z + 1.385, 0.105, 0.105, 0.05, segs=10)
    # Endless rope over the wheel, in the hands of the hoistman
    top = wz - 0.16
    k.tube("rope", [(wx + 0.46, wy, top), (wx + 0.47, wy, z + 0.95), (wx + 0.36, wy - 0.02, z + 0.30), (wx, wy - 0.03, z + 0.12), (wx - 0.36, wy, z + 0.30), (wx - 0.46, wy, top)], 0.020, segs=6)
    k.worker(-2.36, 0.90, z, face=180, pose="reach", coat="indigo", hat="cap", apron="linen")
    # Barley waiting for the steep
    for dx, dy, dz in ((-5.00, 1.62, 0), (-4.64, 1.76, 0), (-4.82, 1.69, 0.36)):
        k.sack(dx, dy, z + dz, s=1.05)


def _barley_steep(k, z) -> None:
    x, y, w, d, lo, hi = -0.92, 1.14, 1.60, 1.20, 0.56, 1.28
    # Oak trestle
    for dx in (-w / 2 + 0.08, 0.0, w / 2 - 0.08):
        for dy in (-d / 2 + 0.08, d / 2 - 0.08):
            k.box(PLANK, x + dx, y + dy, z + lo / 2, 0.13, 0.13, lo)
    k.box(PLANK, x, y, z + lo - 0.04, w + 0.10, d + 0.06, 0.10)
    # Lead-lined cistern
    for s in (-1, 1):
        k.box("lead", x, y + s * (d / 2 - 0.04), z + (lo + hi) / 2, w, 0.08, hi - lo)
        k.box("lead", x + s * (w / 2 - 0.04), y, z + (lo + hi) / 2, 0.08, d - 0.1, hi - lo)
        k.box(PALE_OAK, x, y + s * (d / 2 - 0.02), z + hi + 0.02, w + 0.12, 0.13, 0.06, bevel=0.01)
        k.box(PALE_OAK, x + s * (w / 2 - 0.02), y, z + hi + 0.02, 0.13, d + 0.05, 0.06, bevel=0.01)
    for i in range(5):
        k.box(PLANK, x - w / 2 + 0.06 + (w - 0.12) * i / 4, y - d / 2 - 0.02, z + (lo + hi) / 2, 0.09, 0.07, hi - lo)
    k.sign("STEEP", x + 0.075, y - d / 2 - 0.075, z + 1.10, 0.47, h=0.18, board="cream", ink="charcoal", size=0.130, t=0.03)
    k.box("water", x, y, z + hi - 0.05, w - 0.14, d - 0.14, 0.04)
    k.lathe(BARLEY, x - 0.34, y - 0.02, z + hi - 0.04, [(0.36, 0), (0.25, 0.09), (0.12, 0.18), (0.03, 0.22)], segs=13)
    for i in range(16):
        k.ball(BARLEY, x + k.rng.uniform(0.0, 0.66), y + k.rng.uniform(-0.36, 0.36), z + hi - 0.028, 0.034, sx=1.3, sz=0.5, detail=1, smooth=False)
    # Sluice at the foot, open
    sx, sy = x + 0.52, y - d / 2
    for s in (-1, 1):
        k.box("iron", sx + s * 0.14, sy - 0.07, z + 0.98, 0.05, 0.06, 0.90)
    k.box("iron", sx, sy - 0.07, z + 1.44, 0.36, 0.08, 0.06)
    k.box("copper", sx, sy - 0.07, z + 0.98, 0.24, 0.03, 0.34)
    k.cyl("brass", sx, sy - 0.07, z + 1.34, 0.018, 0.018, 0.46, segs=8)
    _handwheel(k, sx, sy - 0.07, z + 1.62, 0.13, axis="Z")
    k.box("water", sx, sy - 0.10, z + 0.74, 0.22, 0.10, 0.13)
    k.sheet("water", (sx - 0.11, sy - 0.15, z + 0.78), (sx + 0.11, sy - 0.15, z + 0.78), (sx + 0.14, sy - 0.30, z + 0.20), (sx - 0.14, sy - 0.30, z + 0.20), nx=2, nz=3)
    k.vat(sx, sy - 0.30, z, r=0.25, h=0.24, body=PLANK, fill="water")
    # Swan neck that fills it
    px, py = x - w / 2 - 0.14, 1.62
    k.tube("copper", [(px, py, z), (px, py, z + 1.60), (px + 0.10, py - 0.04, z + 1.72), (px + 0.34, py - 0.10, z + 1.72), (px + 0.44, py - 0.13, z + 1.60)], 0.042)
    k.cyl("water", px + 0.45, py - 0.13, z + 1.39, 0.026, 0.034, 0.44, segs=8)
    _handwheel(k, px, py - 0.08, z + 1.36, 0.11)
    # A sack tipped in over the rim
    k.box(PALE_OAK, x - w / 2 - 0.10, 0.88, z + hi + 0.07, 0.62, 0.36, 0.04)
    _sack_lying(k, x - w / 2 - 0.06, 0.88, z + hi + 0.09)
    k.beam(BARLEY, (x - w / 2 + 0.17, 0.90, z + hi + 0.22), (x - w / 2 + 0.38, 0.98, z + hi + 0.02), 0.12, 0.07)
    # The man who turns the grain
    k.box(PALE_OAK, 0.14, 1.12, z + 0.17, 0.36, 0.42, 0.34, bevel=0.01)
    k.worker(0.16, 1.12, z + 0.34, face=184, pose="work", coat="moss", legs="umber", hat="cap", apron="linen")
    k.beam("timber", (0.10, 1.02, z + 1.66), (-0.62, 1.06, z + 1.22), 0.035)


def _malt_kiln(k, z) -> None:
    x, y, w, d = 1.22, 1.20, 1.56, 1.06
    front = y - d / 2
    k.box("limestone", x, y, z + 0.06, w + 0.12, d + 0.10, 0.12)
    k.box("redbrick", x, y, z + 0.66, w, d, 1.10)
    for h in (0.52, 1.18):
        k.box("terracotta", x, y, z + h, w + 0.07, d + 0.07, 0.06)
    # Two arched fires
    for fx in (x - 0.42, x + 0.42):
        k.box("coal", fx, front - 0.01, z + 0.70, 0.50, 0.03, 0.34)
        k.cyl("coal", fx, front - 0.01, z + 0.84, 0.25, 0.25, 0.03, segs=20, axis="Y")
        k.box("ember", fx, front - 0.03, z + 0.68, 0.40, 0.03, 0.28)
        k.cyl("ember", fx, front - 0.03, z + 0.82, 0.20, 0.20, 0.03, segs=20, axis="Y")
        for i, s in enumerate((-0.10, 0.0, 0.10)):
            k.lathe("whitehot", fx + s, front - 0.06, z + 0.57, [(0.05, 0), (0.06, 0.07), (0.03, 0.18 + 0.05 * (i % 2)), (0.004, 0.27 + 0.07 * (i % 2))], segs=7)
        k.box("iron", fx, front - 0.10, z + 0.56, 0.48, 0.10, 0.04)
        for i in range(9):
            a = math.radians(180 * i / 8)
            k.box("limestone" if i == 4 else "terracotta", fx + math.cos(a) * 0.29, front - 0.03, z + 0.84 + math.sin(a) * 0.29, 0.09, 0.08, 0.10, rot=(0, -a, 0))
        k.light(fx, front - 0.45, z + 0.80, 9, r=0.15)
    # Heat rises through the gap below the perforated floor
    k.box("ember", x, y, z + 1.25, w - 0.10, d - 0.10, 0.08)
    for i in range(9):
        k.box("iron", x - w / 2 + 0.04 + (w - 0.08) * i / 8, front + 0.02, z + 1.25, 0.05, 0.05, 0.10)
    k.box("iron", x, y, z + 1.325, w + 0.16, d + 0.14, 0.05)
    k.box("brass", x, front - 0.075, z + 1.335, w + 0.17, 0.02, 0.07)
    k.box(MALT, x, y, z + 1.38, w + 0.02, d, 0.08, bevel=0.02)
    _pyramid(k, MALT, x, y, z + 1.42, (w / 2 - 0.02, d / 2 - 0.02), z + 1.52, (w / 2 - 0.30, 0.16))
    k.light(x, front - 0.05, z + 1.68, 7, color=(1.0, 0.86, 0.60), r=0.2)
    # Hood on iron posts, and the flue that goes up to the cowl on the roof
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("iron", x + sx * (w / 2 + 0.02), y + sy * (d / 2 + 0.01), z + 1.58, 0.06, 0.06, 0.50)
    k.box("copper", x, y, z + 1.85, w + 0.18, d + 0.14, 0.07)
    _pyramid(k, "terracotta", x, y + 0.05, z + 1.88, (w / 2 + 0.04, d / 2 + 0.02), z + 2.28, (0.26, 0.24))
    k.cyl("iron", 1.20, 1.40, z + 2.65, 0.22, 0.22, 0.80, segs=16)
    # The maltster with his long rake
    k.box(PALE_OAK, 2.27, 0.62, z + 0.15, 0.40, 0.40, 0.30, bevel=0.01)
    k.worker(2.29, 0.62, z + 0.30, face=162, pose="work", coat="madder", legs="umber", hat="cap", apron="linen")
    k.beam("timber", (2.50, 0.50, z + 1.06), (1.52, 0.86, z + 1.58), 0.035)
    k.box("timber", 1.50, 0.87, z + 1.55, 0.05, 0.34, 0.09, rot=(0, 0, -0.35))


def _malt_mill(k, z) -> None:
    x, y = 3.62, 1.15
    front = 0.74
    # Green cast-iron frame: two plates tied together
    outline = [(-0.66, 0), (-0.40, 0), (-0.34, 0.20), (0.34, 0.20), (0.40, 0), (0.66, 0), (0.58, 0.72), (0.58, 1.58), (-0.58, 1.58), (-0.58, 0.72)]
    for dy in (front, 1.56):
        k.prism("moss", [(x + a, z + b) for a, b in outline], dy - 0.05, dy + 0.05)
    k.box("moss", x, y, z + 1.56, 1.20, 0.86, 0.08, bevel=0.01)
    k.box("moss", x, y, z + 0.80, 1.12, 0.80, 0.80)
    k.box("brass", x, front - 0.06, z + 1.56, 1.18, 0.03, 0.05)
    # Fluted rollers, seen on their ends, with the malt running between them
    for s in (-1, 1):
        rx, rz = x + s * 0.265, z + ROLLER_Z
        k.cyl("iron", rx, front - 0.12, rz, 0.215, 0.215, 0.16, segs=22, axis="Y")
        for i in range(18):
            a = math.tau * i / 18
            k.box("#8D97A0", rx + math.cos(a) * 0.222, front - 0.12, rz + math.sin(a) * 0.222, 0.045, 0.17, 0.038, rot=(0, -a, 0))
        k.cyl("#8D97A0", rx, front - 0.205, rz, 0.15, 0.15, 0.02, segs=18, axis="Y")
        k.cyl("brass", rx, front - 0.23, rz, 0.075, 0.075, 0.05, segs=14, axis="Y")
        k.box("brass", rx, front - 0.20, rz + 0.30, 0.10, 0.04, 0.10)
    k.beam(MALT, (x, front - 0.12, z + 1.60), (x, front - 0.12, z + 1.32), 0.09, 0.09)
    k.beam(GRIST, (x, front - 0.12, z + 1.14), (x, front - 0.12, z + 0.56), 0.16, 0.08)
    k.box(PLANK, x, front - 0.16, z + 0.34, 0.92, 0.34, 0.32)
    k.lathe(GRIST, x, front - 0.16, z + 0.48, [(0.17, 0), (0.09, 0.08), (0.02, 0.13)], segs=10)
    # Hopper on short posts
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("iron", x + sx * 0.52, y + sy * 0.34, z + 1.80, 0.05, 0.05, 0.44)
    _hopper(k, x, y, z + 1.60, (0.12, 0.14), z + 2.00, (0.60, 0.42), MALT, mat=PALE_OAK, heap=0.15)
    # Flywheel, and the belt to the right-hand roller
    fx, fy, fz, fr, pr = 4.66, 0.92, z + 1.50, 0.40, 0.10
    px, py, pz = x + 0.265, front - 0.30, z + ROLLER_Z
    k.wheel("iron", fx, fy, fz, fr, t=0.10, spokes=6)
    k.cyl("brass", fx, fy - 0.10, fz, 0.07, 0.07, 0.06, segs=12, axis="Y")
    k.cyl("iron", fx, 1.36, fz, 0.045, 0.045, 0.92, segs=10, axis="Y")
    k.box("moss", fx, 1.10, z + 0.76, 0.12, 0.12, 1.52)
    k.box("moss", fx, 1.10, z + 0.05, 0.36, 0.40, 0.10, bevel=0.01)
    k.cyl("umber", px, py, pz, pr, pr, 0.08, segs=14, axis="Y")
    k.cyl("brass", px, py - 0.05, pz, 0.045, 0.045, 0.03, segs=10, axis="Y")
    way, off = math.atan2(pz - fz, px - fx), math.acos((fr - pr) / math.hypot(px - fx, pz - fz))
    for a in (way - off, way + off):
        ca, sa = math.cos(a), math.sin(a)
        k.beam("umber", (fx + ca * (fr + 0.01), fy - 0.06, fz + sa * (fr + 0.01)), (px + ca * (pr + 0.01), py, pz + sa * (pr + 0.01)), 0.09, 0.022)
    # The miller shovels malt from the floor
    _spill(k, MALT, 4.52, -0.06, z, 0.32, 0.26)
    k.worker(5.02, 0.02, z, face=188, pose="work", coat="weld", legs="umber", hat="cap", apron="linen")
    k.beam("timber", (4.84, 0.00, z + 1.06), (4.62, -0.06, z + 0.42), 0.035)
    k.box("iron", 4.56, -0.08, z + 0.32, 0.24, 0.22, 0.03, rot=(0, -0.95, 0))


def _line_shaft(k, z) -> None:
    """One shaft along the back wall, geared to both wheels, drives the hoist and the mill."""
    k.cyl("iron", 0.74, SHAFT_Y, z + SHAFT_Z - 0.13, 0.04, 0.04, 8.0, segs=10, axis="X")
    for x in (-2.4, 0.0, 2.4):  # brackets on the columns of the house
        k.box("iron", x, 1.92, z + SHAFT_Z - 0.13, 0.10, 0.24, 0.09)
        k.box("iron", x, SHAFT_Y, z + SHAFT_Z - 0.13, 0.13, 0.13, 0.15, bevel=0.01)
        k.beam("iron", (x, 2.02, z + SHAFT_Z - 0.44), (x, SHAFT_Y + 0.05, z + SHAFT_Z - 0.20), 0.05)
    for x, h in ((-3.18, 1.70), (4.66, 1.50)):
        k.gear("brass", x, SHAFT_Y - 0.12, z + h, 0.17, 0.06, teeth=12, spokes=4)


# ---- from the mill to the hopper ----------------------------------------------------------------------------------
def _grist_conveyor(k, z) -> None:
    """Bucket elevator beside the mill, then an open trough with a copper screw that ends in a sleeve over the hopper."""
    ex, ey = 2.74, 0.98
    for dx in (-0.15, 0.15):
        k.box(PLANK, ex + dx, ey, z + 1.17, 0.04, 0.26, 2.34)
    k.box(PLANK, ex, ey + 0.12, z + 1.17, 0.30, 0.03, 2.34)
    k.box(PLANK, ex, ey, z + 0.24, 0.36, 0.34, 0.48, bevel=0.01)
    k.box(PLANK, ex, ey - 0.02, z + 2.38, 0.40, 0.40, 0.24, bevel=0.01)
    k.box("umber", ex, ey + 0.02, z + 1.30, 0.14, 0.02, 1.90)
    for i in range(6):
        h = z + 0.62 + 0.27 * i
        k.prism("brass", [(ey - 0.16, h + 0.13), (ey + 0.01, h + 0.13), (ey + 0.01, h), (ey - 0.07, h)], ex - 0.10, ex + 0.10, plane="YZ")
        k.lathe(GRIST, ex, ey - 0.075, h + 0.13, [(0.075, 0), (0.05, 0.03), (0.01, 0.05)], segs=8)
    k.beam(PLANK, (3.12, 0.62, z + 0.36), (ex + 0.06, 0.86, z + 0.30), 0.18, 0.16)
    # Trough
    a, b = Vector((ex - 0.02, 0.62, z + 2.20)), Vector((-1.50, -0.86, z + 2.08))
    way = (b - a).normalized()
    side = Vector((-way.y, way.x, 0)).normalized()
    if side.y > 0:
        side = -side  # towards the viewer
    up = Vector((0, 0, 1))
    line = lambda mat, off, h, wide, high: k.beam(mat, tuple(a + side * off + up * h), tuple(b + side * off + up * h), wide, high)
    line(PALE_OAK, 0.0, -0.11, 0.28, 0.035)
    line(PALE_OAK, -0.13, 0.0, 0.03, 0.24)
    line(PALE_OAK, 0.13, -0.07, 0.03, 0.10)
    line(GRIST, 0.0, -0.075, 0.22, 0.05)
    k.tube("iron", [tuple(a), tuple(b)], 0.022, segs=8)
    length, pitch = (b - a).length, 0.20
    n = int(length / pitch * 12)
    helix = [a + way * (length * i / n) + (side * math.cos(math.tau * i / 12) + up * math.sin(math.tau * i / 12)) * 0.078 for i in range(n + 1)]
    k.tube("copper", [tuple(p) for p in helix], 0.017, segs=5, joints=False)
    for end in (a, b):
        k.box(PALE_OAK, *(end + up * -0.01), 0.05, 0.30, 0.26, rot=(0, 0, math.atan2(way.y, way.x)))
    k.beam(PLANK, (ex, ey - 0.16, z + 2.38), tuple(a + up * 0.10), 0.22, 0.10)
    for t in (0.14, 0.50, 0.90):
        p = a.lerp(b, t)
        for s in (-0.16, 0.16):
            q = p + side * s
            k.tube("iron", [(q.x, q.y, p.z - 0.14), (q.x, q.y, z + 3.05)], 0.014, segs=6)
        k.beam("iron", tuple(p + side * -0.18 + up * -0.145), tuple(p + side * 0.18 + up * -0.145), 0.05, 0.03)
    # Canvas sleeve
    k.lathe("linen", b.x + 0.06, b.y, z + 1.52, [(0.10, 0), (0.13, 0.10), (0.10, 0.24), (0.13, 0.34), (0.10, 0.46)], segs=12)
    k.cyl("rope", b.x + 0.06, b.y, z + 1.93, 0.112, 0.112, 0.03, segs=12)


# ---- front row --------------------------------------------------------------------------------------------------
def _pocket(k, x, y, z, h, r, word) -> None:
    """Hop pocket: a long sack stuffed hard, with an ear at each upper corner and the grower's stencil."""
    k.lathe("linen", x, y, z, [(r * 0.78, 0), (r * 0.98, 0.07), (r, h * 0.45), (r * 0.96, h * 0.82), (r * 0.62, h * 0.95), (r * 0.12, h)], segs=16)
    for s in (-1, 1):
        k.ball("linen", x + s * r * 0.72, y, z + h * 0.94, 0.065, sz=1.3, detail=1)
        k.cyl("rope", x + s * r * 0.70, y, z + h * 0.90, 0.052, 0.052, 0.025, segs=8)
    for i, part in enumerate(word):
        k.text(part, x, 0.0, z + h * 0.62 - 0.16 * i, size=0.14, mat="charcoal", depth=0.02)
        # The stencil lies round the sack. Flat letters would stand off it and throw shadows.
        for v in k.coll.objects[f"{k.prefix}_txt{k._text_i - 1}"].data.vertices:
            v.co.y += y - math.sqrt(max(0.0, (r + 0.004) ** 2 - (v.co.x - x) ** 2))


def _hop_pockets(k, z) -> None:
    _pocket(k, -3.78, -0.62, z, 1.24, 0.26, ("HOPE", "1884"))
    _pocket(k, -3.28, -0.98, z, 1.24, 0.27, ("KENT", "No 7"))
    # The pocket that is being trodden full hangs in its frame
    x, y = -2.67, -0.92
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.beam(PLANK, (x + sx * 0.33, y + sy * 0.33, z), (x + sx * 0.29, y + sy * 0.29, z + 0.92), 0.06)
        k.box(PLANK, x + sx * 0.29, y, z + 0.92, 0.07, 0.68, 0.07)
        k.box(PLANK, x, y + sx * 0.29, z + 0.92, 0.68, 0.07, 0.07)
    k.sweep("linen", x, y, z, [(0.17, 0.06), (0.235, 0.14), (0.25, 0.60), (0.25, 0.97), (0.23, 0.97), (0.22, 0.60), (0.15, 0.10)], segs=16)
    k.ring("iron", x, y, z + 0.97, 0.25, 0.018, axis="Z", segs=20)
    k.cyl(HOPS, x, y, z + 0.93, 0.225, 0.225, 0.06, segs=14)
    _hop_heap(k, x, y, z + 0.94, 0.22, 0.22, 0.07, 44, r=0.05)
    k.worker(x, y, z + 0.44, face=262, pose="stand", coat="plum", legs="umber", hat="cap")
    # The one cut open for the copper, and the girl who picks it over
    ox, oy, r = -4.62, -1.22, 0.25
    arc = [math.radians(v) for v in range(-215, 36, 25)]
    shell = [(oy + math.cos(t) * r, z + r + math.sin(t) * r) for t in arc] + [(oy + math.cos(t) * (r - 0.03), z + r + math.sin(t) * (r - 0.03)) for t in reversed(arc)]
    k.prism("linen", shell, ox - 0.40, ox + 0.44, plane="YZ")
    k.cyl("linen", ox - 0.42, oy, z + r, r * 0.80, r, 0.06, segs=18, axis="X")
    k.cyl(HOPS_DARK, ox + 0.01, oy, z + r - 0.01, r - 0.04, r - 0.04, 0.82, segs=16, axis="X")
    _hop_heap(k, ox + 0.02, oy, z + 0.38, 0.40, 0.17, 0.12, 70)
    _hop_heap(k, ox + 0.66, oy - 0.10, z, 0.36, 0.30, 0.20, 80)
    k.lathe(HOPS_DARK, ox + 0.66, oy - 0.10, z, [(0.34, 0), (0.22, 0.10), (0.03, 0.20)], segs=11)
    k.kneeler(ox - 0.20, oy + 0.55, z, 274, coat="rose", hat="bonnet", apron="cream")
    k.cyl("rope", -3.58, -1.64, z + 0.12, 0.15, 0.20, 0.24, segs=14)
    k.ring("rope", -3.58, -1.64, z + 0.24, 0.20, 0.022, axis="Z", segs=16)
    _hop_heap(k, -3.58, -1.64, z + 0.20, 0.16, 0.16, 0.10, 26, r=0.05)


def _grist_hopper(k, z) -> None:
    x, y = -1.50, -0.92
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(PLANK, x + sx * 0.50, y + sy * 0.48, z + 0.71, 0.10, 0.10, 1.42)
        k.box(PLANK, x + sx * 0.50, y, z + 0.22, 0.07, 0.88, 0.08)
        k.beam(PLANK, (x + sx * 0.48, y - 0.48, z + 0.58), (x + sx * 0.24, y - 0.48, z + 0.30), 0.06)
    k.box(PLANK, x, y - 0.48, z + 0.26, 0.94, 0.07, 0.09)
    _hopper(k, x, y, z + 1.00, (0.13, 0.13), z + 1.42, (0.50, 0.48), GRIST, mat="#B7824F", heap=0.17)
    k.box("iron", x, y - 0.32, z + 1.20, 0.72, 0.02, 0.05, rot=(-0.71, 0, 0))
    # Slide gate and its handle
    k.box("copper", x, y, z + 0.985, 0.34, 0.34, 0.05)
    k.box("iron", x + 0.24, y, z + 0.955, 0.66, 0.20, 0.025)
    k.beam("iron", (x + 0.56, y, z + 0.955), (x + 0.70, y - 0.24, z + 0.90), 0.035)
    k.cyl("madder", x + 0.70, y - 0.26, z + 0.89, 0.030, 0.030, 0.22, segs=8, axis="Y")
    k.worker(-0.44, -1.30, z, face=166, pose="work", coat="teal", skirt=True, hat="bonnet", apron="cream")
    # Steel's masher: grist and hot liquor meet in a copper barrel on the way to the tun
    k.cyl("copper", x, y, z + 0.93, 0.10, 0.13, 0.08, segs=14)
    k.cyl("copper", x + 0.95, y, z + 0.80, 0.135, 0.135, 2.34, segs=18, axis="X")
    for dx in (-0.21, 0.24, 0.80, 1.34, 1.80):
        k.cyl("brass", x + dx, y, z + 0.80, 0.150, 0.150, 0.05, segs=18, axis="X")
    k.cyl("copper", x + 2.09, y, z + 0.72, 0.10, 0.11, 0.16, segs=14)
    k.cyl(MASH, x + 2.09, y, z + 0.63, 0.08, 0.07, 0.10, segs=10)
    k.box(PLANK, x + 1.28, y, z + 0.33, 0.12, 0.26, 0.66)
    k.tube("copper", [(x - 0.06, y - 0.20, z), (x - 0.06, y - 0.20, z + 0.56), (x - 0.06, y - 0.06, z + 0.70)], 0.035)
    _handwheel(k, x - 0.06, y - 0.27, z + 0.46, 0.10)


def _mash_tun(k, z) -> None:
    x, y, r = 1.24, -0.92, 0.84
    k.cyl("iron", x, y, z + 0.04, r - 0.10, r - 0.10, 0.08, segs=24)
    _staves(k, x, y, z + 0.07, z + 0.70, r, (PLANK, STAVE, PLANK, "#B08D60"))
    for h in (0.17, 0.42, 0.62):
        k.sweep("iron", x, y, z + h, [(r - 0.01, 0), (r + 0.018, 0), (r + 0.018, 0.05), (r - 0.01, 0.05)], segs=44)
    k.cyl(MASH, x, y, z + 0.42, r - 0.06, r - 0.06, 0.40, segs=32)
    # Rakes turning in the mash
    k.cyl("iron", x, y, z + 0.92, 0.050, 0.050, 0.64, segs=12)
    k.cyl("brass", x, y, z + 0.80, 0.10, 0.10, 0.12, segs=14)
    for deg in (-24, -96, 156, 84):
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        k.beam("iron", (x, y, z + 0.80), (x + ca * 0.58, y + sa * 0.58, z + 0.80), 0.055, 0.05)
        for i in range(5):
            q = 0.17 + 0.098 * i
            k.beam("iron", (x + ca * q, y + sa * q, z + 0.80), (x + ca * q, y + sa * q, z + 0.60), 0.030)
    # Copper lid: the back half is down, the front half is off
    outer = [(r + 0.03, 0.0), (r + 0.02, 0.10), (0.70, 0.27), (0.46, 0.40), (0.22, 0.47), (0.10, 0.49)]
    inner = [(max(q - 0.03, 0.05), h - 0.025) for q, h in outer]
    k.sweep("copper", x, y, z + 0.71, outer + inner[::-1], a0=0, a1=180, segs=20)
    for a in (0, 45, 90, 135, 180):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for (qa, ha), (qb, hb) in zip(outer, outer[1:]):
            k.beam("brass", (x + ca * qa, y + sa * qa, z + 0.715 + ha), (x + ca * qb, y + sa * qb, z + 0.715 + hb), 0.035, 0.03)
    k.cyl("brass", x, y, z + 1.22, 0.12, 0.14, 0.08, segs=16)
    k.ball("brass", x, y, z + 1.29, 0.07, detail=2)
    # Tap at the foot
    k.cyl("brass", x + 0.30, y - r - 0.03, z + 0.20, 0.045, 0.045, 0.16, segs=10, axis="Y")
    for dx, dz, s in ((0.52, 0.92, 0.36), (0.30, 1.02, 0.26)):
        k.smoke(x + dx - 0.95, y - 0.10, z + dz, s=s, puffs=4, drift=(-0.5, 0.0), mat="steam")


def _sparge_arms(k, z) -> None:
    x, y, r = 3.62, -0.92, 0.84
    for i in range(6):
        a = math.radians(30 + 60 * i)
        k.cyl("iron", x + math.cos(a) * 0.68, y + math.sin(a) * 0.68, z + 0.10, 0.05, 0.075, 0.20, segs=10)
    # Shallow copper tun
    k.sweep("copper", x, y, z + 0.20, [(0.05, 0), (r, 0), (r, 0.32), (r - 0.05, 0.32), (r - 0.05, 0.05), (0.05, 0.05)], segs=40)
    for h in (0.21, 0.49):
        k.sweep("brass", x, y, z + h, [(r - 0.01, 0), (r + 0.025, 0), (r + 0.025, 0.045), (r - 0.01, 0.045)], segs=40)
    k.rivets("brass", [(x + math.cos(math.radians(a)) * (r + 0.005), y + math.sin(math.radians(a)) * (r + 0.005), z + 0.37) for a in range(-172, 0, 13)], 0.020)
    k.cyl(MASH, x, y, z + 0.36, r - 0.05, r - 0.05, 0.22, segs=32)
    # Brass column with a cup, four perforated arms and their rain
    k.lathe("brass", x, y, z + 0.46, [(0.13, 0), (0.06, 0.08), (0.045, 0.36), (0.10, 0.40), (0.10, 0.50), (0.05, 0.54)], segs=14)
    k.lathe("copper", x, y, z + 1.00, [(0.05, 0), (0.17, 0.13), (0.19, 0.13), (0.19, 0.16), (0.15, 0.16)], segs=16)
    for deg in (-16, 74, 164, 254):
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        k.tube("copper", [(x + ca * 0.08, y + sa * 0.08, z + 0.91), (x + ca * 0.76, y + sa * 0.76, z + 0.91)], 0.042, segs=10)
        k.ball("brass", x + ca * 0.77, y + sa * 0.77, z + 0.91, 0.055, detail=1)
        for i in range(6):
            q = 0.17 + 0.108 * i
            k.beam("water", (x + ca * q, y + sa * q, z + 0.875), (x + ca * q - sa * 0.03, y + sa * q + ca * 0.03, z + 0.47), 0.026)
    # Hot liquor comes up through the floor and over in a swan neck
    px, py = 4.72, -0.42
    k.tube("copper", [(px, py, z), (px, py, z + 1.20), (px - 0.10, py - 0.05, z + 1.30), (x + 0.10, y + 0.05, z + 1.30), (x, y, z + 1.24), (x, y, z + 1.18)], 0.038)
    k.cyl("water", x, y, z + 1.15, 0.026, 0.026, 0.10, segs=8)
    _handwheel(k, px, py - 0.08, z + 0.74, 0.12)
    k.cyl("brass", px, py, z + 0.04, 0.09, 0.09, 0.08, segs=12)
    # Sweet wort runs off into a tub
    k.cyl("brass", x + 0.42, y - 0.80, z + 0.30, 0.035, 0.035, 0.20, segs=10, axis="Y")
    k.cyl(WORT, x + 0.42, y - 0.90, z + 0.21, 0.020, 0.024, 0.20, segs=8)
    k.vat(x + 0.42, y - 0.92, z, r=0.15, h=0.15, body=STAVE, fill=WORT)
    k.worker(2.46, -0.84, z, face=292, pose="work", coat="charcoal", hat="topper", holds="paper")


# ---- small things -----------------------------------------------------------------------------------------------
def _cat(k, x, y, z, mat="coal") -> None:
    """Cat stalking to the right, low in front, tail up."""
    k.ball(mat, x - 0.12, y, z + 0.155, 0.095, sx=1.25, sz=1.05)
    k.ball(mat, x + 0.04, y, z + 0.125, 0.080, sx=1.5)
    k.ball(mat, x + 0.21, y - 0.01, z + 0.155, 0.068)
    for s in (-1, 1):
        k.beam(mat, (x + 0.20, y + s * 0.035, z + 0.20), (x + 0.20, y + s * 0.045, z + 0.255), 0.035)
        k.beam(mat, (x + 0.10, y + s * 0.045, z + 0.11), (x + 0.22, y + s * 0.045, z + 0.02), 0.040)
        k.beam(mat, (x - 0.15, y + s * 0.050, z + 0.12), (x - 0.12, y + s * 0.050, z + 0.02), 0.050)
    k.tube(mat, [(x - 0.22, y, z + 0.19), (x - 0.31, y, z + 0.24), (x - 0.34, y, z + 0.34), (x - 0.29, y, z + 0.42)], 0.022, segs=7)


def _mouse(k, x, y, z) -> None:
    k.ball(MOUSE, x, y, z + 0.035, 0.036, sx=1.6, detail=1)
    k.ball(MOUSE, x + 0.055, y, z + 0.040, 0.025, sx=1.3, detail=1)
    k.tube("rose", [(x - 0.05, y, z + 0.02), (x - 0.11, y - 0.02, z + 0.015), (x - 0.16, y + 0.01, z + 0.015)], 0.008, segs=5)


def _spill(k, mat, x, y, z, r, h) -> None:
    k.lathe(mat, x, y, z, [(r, 0), (r * 0.6, h * 0.6), (r * 0.12, h)], segs=11)


def _shovel(k, foot, top) -> None:
    """Wooden malt shovel leaning from `foot` to `top`."""
    a, b = Vector(foot), Vector(top)
    k.beam("timber", tuple(a.lerp(b, 0.22)), top, 0.035)
    k.beam(PALE_OAK, foot, tuple(a.lerp(b, 0.30)), 0.20, 0.03)


def _story(k, z) -> None:
    _cat(k, -0.98, -1.80, z)
    _mouse(k, 0.10, -1.86, z)
    _mouse(k, 0.36, -1.90, z)
    _spill(k, MALT, 0.02, -1.70, z, 0.22, 0.10)
    _spill(k, GRIST, 2.42, -1.55, z, 0.20, 0.08)
    k.bucket(5.02, -1.50, z, s=1.15, mat=PLANK, fill="water")
    k.bucket(4.74, -1.78, z, s=1.0, mat=STAVE)
    _shovel(k, (2.38, 0.98, z), (2.07, 1.10, z + 1.10))


def build(k, z) -> None:
    for x in (-3.0, 0.2, 3.2):
        k.light(x, -0.8, z + 2.55, 42, color=(1.0, 0.94, 0.82), r=0.7)
    _line_shaft(k, z)
    _grain_hoist(k, z)
    _barley_steep(k, z)
    _malt_kiln(k, z)
    _malt_mill(k, z)
    _grist_conveyor(k, z)
    _hop_pockets(k, z)
    _grist_hopper(k, z)
    _mash_tun(k, z)
    _sparge_arms(k, z)
    _story(k, z)
