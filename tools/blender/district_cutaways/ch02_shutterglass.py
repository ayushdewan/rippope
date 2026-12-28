"""Chapter 2, Shutterglass Exchange (Binary Search & Two Pointers): a glass palace above its own glassworks.

  - Above, under the glazed transept: brokers crowd the trading ring before a price board whose shutters open and shut.
    Tickers, board steps, crier's rostrum, cashier, glass samples, despatch tubes.
  - Middle, the opticians and photographers: lens grinding, a lighthouse lens, the daguerreotype studio and its camera,
    the red-lit darkroom, magic lantern, shutter workshop, telescope testing.
  - Below, the glasshouse: batch and cullet, the pot furnace in its cone, blowers at the marver, a crown disc spinning,
    cylinders being flattened, the annealing lehr and crates of panes in straw.
"""

from __future__ import annotations

import math

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways.ch04_railworks import disc_wheel, globe_lamp, half_disc, placed, prism
from victorian_kit import Kit

CREAM = "#EDE3CB"      # painted iron
BLUE = "#7FA3B8"
RED = "#B4584A"
STOCK = "#B2935C"      # London stock brick
PANE = "#BFD8CF"       # new glass, seen thick
PANE2 = "#94BBB0"
STEEL = "#A3A6A4"


def _flag(k: Kit, x, y, z, h=0.62, mat=RED, w=0.42) -> None:
    k.cyl("cream", x, y, z + h / 2, 0.022, 0.018, h, segs=6)
    k.sheet(mat, (x + 0.02, y, z + h - 0.26), (x + w, y, z + h - 0.24), (x + w, y, z + h - 0.02), (x + 0.02, y, z + h), nx=6, nz=1, ripple=0.03, waves=1.0)


def _lattice(k: Kit, x0, x1, y, z0, z1, pitch=0.46, back=BLUE) -> None:
    """Painted iron lattice girder facing the viewer."""
    h = z1 - z0
    k.box(back, (x0 + x1) / 2, y + 0.05, (z0 + z1) / 2, x1 - x0, 0.05, h)
    for z, t in ((z0 + 0.03, 0.06), (z1 - 0.04, 0.08)):
        k.box(CREAM, (x0 + x1) / 2, y - 0.02, z, x1 - x0 + 0.04, 0.16, t)
    n = max(1, round((x1 - x0) / pitch))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        k.beam(CREAM, (a, y, z0 + 0.05), (b, y, z1 - 0.06), 0.045)
        k.beam(CREAM, (b, y, z0 + 0.05), (a, y, z1 - 0.06), 0.045)


def _furrow_roof(k: Kit, x0, x1, y0, y1, z, n) -> None:
    """Paxton's ridge-and-furrow glazing: a row of little glass gables."""
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + w * i
        prism(k.bm("glass"), [(a + 0.02, z), (a + w - 0.02, z), (a + w / 2, z + w * 0.42)], y0, y1)
        for p, q in (((a, z), (a + w / 2, z + w * 0.44)), ((a + w / 2, z + w * 0.44), (a + w, z))):
            k.beam(CREAM, (p[0], y0 - 0.02, p[1]), (q[0], y0 - 0.02, q[1]), 0.05)
        k.box(CREAM, a + w / 2, (y0 + y1) / 2, z + w * 0.44, 0.04, y1 - y0, 0.04)


def _shell(k: Kit, coll) -> None:
    """Three storeys, three ages of building: painted iron and glass over rusticated Portland over stock brick."""
    z1, z2 = coords.Z1, coords.Z2
    for x, y0, y1 in ((5.60, -2.12, 2.45), (-5.60, -0.55, 2.45)):
        cy, sy = (y0 + y1) / 2, y1 - y0
        # Iron and glass
        k.box("glass", x, cy, 1.70, 0.06, sy, 3.3)
        n = 5 if sy > 4 else 3
        for i in range(n):
            yy = y0 + 0.10 + (sy - 0.20) * i / (n - 1)
            k.cyl(BLUE, x, yy, 1.70, 0.11, 0.10, 3.30, segs=12)
            for h in (0.14, 1.28, 3.20):
                k.cyl(CREAM, x, yy, h, 0.17, 0.17, 0.13, segs=12)
        for h in (0.62, 2.30):
            k.box(CREAM, x, cy, h, 0.12, sy, 0.08)
        # Rusticated stone
        z, i = z1 + 0.0, 0
        while z < -0.36:
            h = min(0.43, -0.35 - z)
            k.box("limestone", x + (0.02 if i % 2 else 0), cy, z + h / 2, 0.44, sy + (0.05 if i % 2 else 0), h - 0.025, bevel=0.035)
            z, i = z + 0.436, i + 1
        # Stock brick with a battered foot
        k.box(STOCK, x, cy, z2 + 1.40, 0.42, sy, 3.3)
        k.box(STOCK, x, cy, z2 + 0.24, 0.56, sy + 0.12, 0.50, bevel=0.03)
        for h in (0.52, 1.30, 2.08):
            k.box("sandstone", x, cy, z2 + h, 0.50, sy + 0.07, 0.12, bevel=0.01)
    floors = ((coords.Z0, CREAM), (z1, "#9C7D57"), (z2, "#8F8068"))
    for zf, mat in floors:
        k.box(mat, 0.30, 0.20, zf - 0.18, 11.0, 4.5, 0.345)
        k.box("limestone", -5.5, 0.95, zf - 0.18, 0.6, 3.02, 0.34)
    _lattice(k, -5.2, 5.84, -2.10, -0.36, 0.0)
    # The stone floor edge has dentils, the lowest a plain kerb of setts
    k.box("limestone", 0.32, -2.10, z1 - 0.19, 11.06, 0.12, 0.32)
    k.box("sandstone", 0.32, -2.14, z1 - 0.04, 11.14, 0.24, 0.09, bevel=0.015)
    for i in range(28):
        k.box("sandstone", -4.98 + i * 0.393, -2.18, z1 - 0.17, 0.17, 0.10, 0.13)
    for i in range(14):
        k.box("cobble" if i % 2 else "sandstone", -4.80 + i * 0.787, -2.12, z2 - 0.17, 0.76, 0.16, 0.33, bevel=0.03)
    k.box("cobble", -0.2, 0.18, -7.29, 12.3, 4.75, 0.20, bevel=0.02)
    ak.add_elevator_shaft(coll, k.prefix, z_top=2.95)
    k.box(CREAM, 0.30, -2.20, -0.18, 5.1, 0.05, 0.34, bevel=0.01)
    k.text("SHUTTERGLASS EXCHANGE", 0.30, -2.235, -0.18, size=0.31)

    # Side aisles: lattice eaves under furrowed glass, a set-back clerestory, flags along both
    for side in (-1, 1):
        a, b = sorted((side * 2.78, side * (5.70 if side > 0 else 5.12)))
        _lattice(k, a, b, -2.02, 3.32, 3.60, pitch=0.42)
        _furrow_roof(k, a, b, -2.05, 2.40, 3.60, 5 if side > 0 else 4)
        c, d = sorted((side * 2.72, side * 4.10))
        k.box("glass", (c + d) / 2, 0.80, 3.98, d - c, 3.1, 0.56)
        for i in range(4):
            x = c + (d - c) * i / 3
            k.box(BLUE, x, -0.78, 3.98, 0.08, 0.08, 0.60)
        k.box(CREAM, (c + d) / 2, 0.80, 4.28, d - c + 0.12, 3.25, 0.08)
        _furrow_roof(k, c, d, -0.82, 2.38, 4.32, 3)
        for x, y, z, m in ((side * 4.04, -0.8, 4.32, "weld"), (side * (5.56 if side > 0 else 4.95), -1.98, 3.60, "indigo" if side > 0 else "madder")):
            _flag(k, x, y, z, mat=m)
    # Central transept: fan-ribbed arch, glazed vault
    rx, rz, zs, n = 2.78, 2.02, 2.86, 20
    pt = lambda i, q: (-(rx - q) * math.cos(math.pi * i / n), zs + (rz - q) * math.sin(math.pi * i / n))
    for y in (-2.02, 2.30):
        for q, w, m in ((0.0, 0.15, CREAM), (0.40, 0.08, BLUE)):
            for i in range(n):
                a, b = pt(i, q), pt(i + 1, q)
                k.beam(m, (a[0], y, a[1]), (b[0], y, b[1]), w, 0.12)
        for i in range(1, n):
            a, b = pt(i, 0.04), pt(i, 0.38)
            k.beam(RED if i % 2 else CREAM, (a[0], y, a[1]), (b[0], y, b[1]), 0.06)
    for i in range(n):
        a, b = pt(i, -0.05), pt(i + 1, -0.05)
        prism(k.bm("glass"), [a, b, (b[0], b[1] + 0.05), (a[0], a[1] + 0.05)], -1.0, 2.40)
        if i % 2 == 0:
            k.box(CREAM, a[0], 0.2, a[1] + 0.06, 0.06, 4.3, 0.06)
    for y in (-0.95, 0.15, 1.25):
        for i in range(n):
            a, b = pt(i, -0.12), pt(i + 1, -0.12)
            k.beam(CREAM, (a[0], y, a[1]), (b[0], y, b[1]), 0.08)
    for x in (-2.78, 2.78):
        for y in (-2.02, 2.05):
            k.cyl(BLUE, x, y, 1.43, 0.075, 0.065, 2.86, segs=10)
            for h in (0.10, 1.30, 2.78):
                k.cyl(CREAM, x, y, h, 0.13, 0.13, 0.12, segs=10)
    for i in range(5):
        k.lathe("brass", 0, -1.7 + i * 0.95, zs + rz + 0.08, [(0.05, 0), (0.07, 0.06), (0.01, 0.20)], segs=6)
    _flag(k, 0.0, -2.02, zs + rz + 0.05, h=0.50, mat=RED, w=0.60)


def _pane_rack(k: Kit, x, y, z, w, h, mats, tilt=0.0) -> None:
    n = len(mats)
    for i, m in enumerate(mats):
        k.box(m, x - w / 2 + w * (i + 0.5) / n, y, z + h / 2, w / n * 0.82, 0.05, h, rot=(tilt, 0, 0))


# ---- Z0: the exchange -----------------------------------------------------------------------------------------------
def _exchange(k: Kit) -> None:
    z = coords.Z0
    for i in range(10):
        for j in range(4):
            if (i + j) % 2:
                k.box("#A9BDBB", -4.62 + i * 1.09, -1.52 + j * 1.05, 0.006, 1.07, 1.03, 0.016)
    # Glazed far wall over panelling
    k.box("glass", 0, 2.32, 1.75, 10.8, 0.06, 3.3)
    fan = [(-2.7, 2.86), (2.7, 2.86)] + [(2.68 * math.cos(math.pi * i / 14), 2.86 + 1.94 * math.sin(math.pi * i / 14)) for i in range(1, 14)]
    prism(k.bm("glass"), fan, 2.30, 2.36)
    for i in range(1, 8):
        a = math.pi * i / 8
        k.beam(CREAM, (0.7 * math.cos(a), 2.26, 2.92 + 0.5 * math.sin(a)), (2.6 * math.cos(a), 2.26, 2.86 + 1.88 * math.sin(a)), 0.05)
    for q in (0.32, 0.64):
        for i in range(12):
            a, b = math.pi * i / 12, math.pi * (i + 1) / 12
            k.beam(CREAM, (2.7 * q * math.cos(a), 2.26, 2.88 + 1.95 * q * math.sin(a)), (2.7 * q * math.cos(b), 2.26, 2.88 + 1.95 * q * math.sin(b)), 0.05)
    k.box("mahogany", 0, 2.24, 0.46, 10.8, 0.10, 0.92)
    k.box(CREAM, 0, 2.20, 0.95, 10.8, 0.12, 0.08)
    for i in range(9):
        k.box("#A9674F", -4.6 + i * 1.15, 2.175, 0.50, 0.86, 0.03, 0.60, bevel=0.01)
    for i in range(13):
        x = -5.1 + i * 0.85
        if abs(x) > 2.3:
            k.box(CREAM, x, 2.24, 2.1, 0.07, 0.08, 2.4)
    for x in (-3.9, 3.9):
        k.box(CREAM, x, 2.24, 2.42, 3.0, 0.08, 0.07)

    # Gallery on both sides, with onlookers
    for side in (-1, 1):
        cx = side * 3.92
        k.box(CREAM, cx, 1.86, 1.20, 2.96, 0.72, 0.11, bevel=0.01)
        k.box(RED, cx, 1.50, 1.43, 2.96, 0.06, 0.32)
        k.box("brass", cx, 1.48, 1.63, 3.0, 0.10, 0.07)
        for i in range(5):
            k.box(CREAM, cx - 1.2 + i * 0.6, 1.46, 1.43, 0.20, 0.02, 0.20, rot=(0, math.pi / 4, 0))
        for dx in (-1.38, 1.38):
            k.cyl(BLUE, cx + dx, 1.54, 0.58, 0.07, 0.06, 1.16, segs=10)
            k.cyl(CREAM, cx + dx, 1.54, 1.08, 0.12, 0.14, 0.12, segs=10)
    for x, c, h, sk, p in ((-4.55, "plum", "bonnet", True, "stand"), (-4.05, "charcoal", "topper", False, "stand"), (-3.05, "moss", "bowler", False, "reach"),
                           (3.10, "slateblue", "topper", False, "work"), (4.05, "rose", "bonnet", True, "stand"), (4.48, "umber", "bowler", False, "stand")):
        k.worker(x, 1.86, 1.25, face=270, pose=p, coat=c, skirt=sk, hat=h, s=0.94)

    # The price board: four glasses, four settlement days, shutters open or closed
    k.box("mahogany", 0, 2.12, 1.76, 3.66, 0.14, 2.06, bevel=0.02)
    k.box("brass", 0, 2.06, 2.83, 3.80, 0.24, 0.09)
    prism(k.bm("mahogany"), [(-1.0, 2.86), (1.0, 2.86), (0, 3.16)], 2.04, 2.16)
    prices = ("4/2", None, "3/9", "7/6", None, None, "4/4", None, "4/0", "5/3", None, "7/2", None, "5/6", "3/8", None)
    for c, name in enumerate(("SHEET", "CROWN", "PLATE", "FLINT")):
        x = -1.32 + c * 0.88
        k.box("weld", x, 2.03, 2.61, 0.84, 0.04, 0.27)
        k.text(name, x, 2.0, 2.61, size=0.215)
        for r in range(4):
            zz, price = 2.28 - r * 0.375, prices[r * 4 + c]
            if price:
                k.box("paper", x, 2.03, zz, 0.81, 0.04, 0.32)
                k.text(price, x, 2.0, zz, size=0.27)
            else:
                k.box("#4E7468", x, 2.02, zz, 0.82, 0.06, 0.33)
                for d in (-0.08, 0.04):
                    k.box("#7FA091", x, 1.985, zz + d, 0.72, 0.03, 0.05)

    # Hanging clock
    k.beam("brass", (0, 0.15, 4.75), (0, 0.15, 3.98), 0.035)
    k.box(BLUE, 0, 0.15, 3.62, 0.62, 0.40, 0.62, bevel=0.03)
    k.lathe("brass", 0, 0.15, 3.93, [(0.34, 0), (0.12, 0.10), (0.03, 0.20)], segs=8)
    k.lathe("brass", 0, 0.15, 3.18, [(0.02, 0), (0.16, 0.10), (0.30, 0.13)], segs=8)
    k.cyl("brass", 0, -0.07, 3.62, 0.27, 0.27, 0.05, segs=22, axis="Y")
    k.cyl("paper", 0, -0.10, 3.62, 0.225, 0.225, 0.03, segs=22, axis="Y")
    k.beam("coal", (0, -0.13, 3.62), (0.0, -0.13, 3.80), 0.03, 0.01)
    k.beam("coal", (0, -0.13, 3.62), (0.11, -0.13, 3.55), 0.035, 0.01)

    # 0: tickers under glass, spilling tape
    k.bench(-3.72, 1.02, z, w=1.70, d=0.50, h=0.60, mat="mahogany")
    for i, x in enumerate((-4.28, -3.74, -3.20)):
        k.cyl("brass", x, 1.02, 0.68, 0.17, 0.17, 0.08, segs=16)
        k.lathe("glass", x, 1.06, 0.72, [(0.15, 0), (0.155, 0.22), (0.10, 0.34), (0.02, 0.38)], segs=16, smooth=True)
        k.cyl("brass", x, 0.88, 0.86, 0.10, 0.10, 0.05, segs=16, axis="Y")
        k.cyl("paper", x, 0.84, 0.86, 0.055, 0.055, 0.03, segs=12, axis="Y")
        k.sheet("paper", (x - 0.04, 0.80, 0.72), (x + 0.04, 0.80, 0.72), (x + 0.10, 0.62, 0.24), (x + 0.02, 0.62, 0.24), nx=1, nz=4)
        k.cyl("rope", x + 0.05, 0.58, 0.13, 0.13, 0.17, 0.26, segs=12)
        k.ball("paper", x + 0.05, 0.58, 0.28, 0.13, sz=0.6, detail=1, smooth=False)
    k.worker(-4.86, 0.72, z, face=25, pose="work", coat="slateblue", hat="none", holds="paper")
    k.worker(-2.74, 0.55, z, face=150, pose="work", coat="charcoal", hat="topper")

    # 1: board man on the rolling steps
    for i in range(4):
        k.box("oak", -1.62 + i * 0.20, 1.35, 0.10 + i * 0.10, 0.20, 0.56, 0.20 + i * 0.20)
    k.box("oak", -0.72, 1.35, 0.40, 0.40, 0.56, 0.80)
    for x in (-1.60, -0.56):
        disc_wheel(k, x, 1.04, 0.10, 0.10, mat="iron")
    k.tube("brass", [(-1.62, 1.08, 0.70), (-0.90, 1.08, 1.32), (-0.54, 1.08, 1.32), (-0.54, 1.08, 0.78)], 0.03)
    k.worker(-0.76, 1.40, 0.80, face=95, pose="reach", coat=BLUE, apron="linen", hat="none")
    k.beam("timber", (-0.62, 1.55, 1.95), (-0.52, 1.95, 2.42), 0.04)

    # 2: the crier in his rostrum
    k.lathe("mahogany", 1.25, 1.20, z, [(0.50, 0), (0.50, 0.10), (0.36, 0.18), (0.42, 0.80), (0.50, 0.84), (0.50, 0.92)], segs=8)
    k.box(CREAM, 1.25, 0.80, 0.52, 0.26, 0.04, 0.40)
    k.worker(1.25, 1.20, 0.55, face=265, pose="reach", coat="crimson", hat="topper")
    k.lathe("brass", 1.10, 0.96, 1.86, [(0.13, 0), (0.09, 0.08), (0.07, 0.18), (0.02, 0.22)], segs=12)

    # 3: cashier's cage
    k.box("mahogany", 3.72, 1.10, 0.42, 1.70, 0.44, 0.84, bevel=0.015)
    k.box("oak", 3.72, 1.06, 0.86, 1.80, 0.56, 0.06)
    k.box(CREAM, 3.72, 1.08, 1.60, 1.36, 0.05, 0.28, bevel=0.01)
    k.text("CASHIER", 3.72, 1.045, 1.60, size=0.25)
    for x in (2.92, 3.42, 4.02, 4.52):
        k.box("brass", x, 1.10, 1.16, 0.07, 0.07, 0.58)
    k.box("brass", 3.72, 1.10, 1.46, 1.70, 0.09, 0.08)
    for x in (3.09, 3.25, 4.19, 4.35):
        k.box("brass", x, 1.10, 1.16, 0.035, 0.03, 0.56)
    k.worker(3.72, 1.48, z, face=270, pose="work", coat="moss", hat="none", s=0.9)
    for i in range(3):
        k.cyl("brass", 3.30 + i * 0.13, 0.94, 0.93 + 0.02 * i, 0.05, 0.05, 0.08 + 0.04 * i, segs=10)
    k.worker(4.62, 0.42, z, face=110, pose="stand", coat="plum", skirt=True, hat="bonnet")

    # 5 and 6: the trading ring
    def oval(mat, a, b, z0, z1):
        ak.add_cylinder(k.bm(mat), 0, 0, 0, 1, 1, 1, segs=20)
        bm = k.bm(mat)
        for v in list(bm.verts)[-40:]:
            v.co.x, v.co.y, v.co.z = v.co.x * a, -0.92 + v.co.y * b, (z0 + z1) / 2 + v.co.z * (z1 - z0)

    oval("mahogany", 2.36, 1.04, 0.0, 0.10)
    oval("oak", 2.16, 0.88, 0.10, 0.18)
    oval("teal", 1.52, 0.56, 0.18, 0.20)
    for x, y, face, pose, coat, hat in (
        (-1.66, -0.42, 325, "reach", "indigo", "topper"), (-0.48, -0.30, 215, "reach", "moss", "topper"), (0.18, -0.26, 325, "reach", "madder", "topper"),
        (1.72, -0.40, 215, "work", "plum", "bowler"), (-2.02, -1.22, 20, "work", "tan", "topper"), (-0.42, -1.62, 120, "reach", "slateblue", "bowler"),
        (0.30, -1.60, 50, "stand", "umber", "topper"), (2.00, -1.26, 165, "reach", "charcoal", "topper"), (-1.02, -0.46, 270, "work", "charcoal", "none")):
        k.worker(x, y, 0.18, face=face, pose=pose, coat=coat, hat=hat, holds="paper" if pose == "work" and hat != "none" else None)
    # ... bids written down on the left, a crown of glass under the hammer on the right
    k.lathe("mahogany", -0.98, -0.92, 0.20, [(0.20, 0), (0.06, 0.08), (0.06, 0.52)], segs=8)
    k.box("mahogany", -0.98, -0.94, 0.80, 0.62, 0.42, 0.10, rot=(math.radians(20), 0, 0))
    k.box("paper", -0.98, -0.96, 0.87, 0.46, 0.32, 0.03, rot=(math.radians(20), 0, 0))
    for dx in (-0.22, 0.22):
        k.beam("oak", (0.98 + dx * 0.4, -0.88, 1.22), (0.98 + dx, -0.98, 0.20), 0.05)
    for r, m, d in ((0.42, PANE2, 0.0), (0.34, PANE, 0.015), (0.18, PANE2, 0.03), (0.08, PANE, 0.05)):
        k.cyl(m, 0.98, -1.02 - d, 0.80, r, r, 0.03, segs=26, axis="Y")

    # 7: despatch tubes
    k.box("oak", -3.72, -0.95, 0.31, 1.50, 0.50, 0.62, bevel=0.015)
    k.box("mahogany", -3.72, -0.97, 0.65, 1.62, 0.62, 0.06)
    k.box(CREAM, -3.72, -1.215, 0.34, 1.24, 0.02, 0.30)
    k.text("DESPATCH", -3.72, -1.23, 0.34, size=0.24)
    for i, x in enumerate((-4.22, -3.90, -3.58)):
        k.tube("brass", [(x, -0.72, 0.66), (x, -0.72, 1.02), (x, -0.90, 1.14)], 0.065, segs=10)
        k.cyl("brass", x, -0.98, 1.17, 0.11, 0.075, 0.10, segs=12, axis="Y", rot=(math.radians(-20), 0, 0))
    for i in range(3):
        k.cyl(("madder", "indigo", "weld")[i], -3.22 + i * 0.05, -1.02 + i * 0.09, 0.74, 0.05, 0.05, 0.24, segs=10, axis="X")
    k.worker(-4.78, -0.95, z, face=10, pose="work", coat=RED, hat="cap")
    k.worker(-2.72, -1.35, z, face=20, pose="stride", coat=RED, hat="cap", holds="paper")

    # 4: samples of coloured glass
    k.bench(3.75, -1.0, z, w=1.70, d=0.56, h=0.52, mat="mahogany")
    k.box("crimson", 3.75, -1.0, 0.57, 1.60, 0.52, 0.03)
    _pane_rack(k, 3.42, -0.84, 0.60, 0.92, 0.44, ("#B7463C", "#4C6FA0", "#D9A93C", "#5E8F63", PANE, "#7D5A86"))
    for x, m, prof in ((4.06, PANE, [(0.08, 0), (0.12, 0.10), (0.04, 0.24), (0.05, 0.32), (0.05, 0.40)]), (4.34, "#B7463C", [(0.08, 0), (0.02, 0.05), (0.02, 0.16), (0.09, 0.22), (0.10, 0.34)]),
                       (3.98, "#4C6FA0", None), (4.52, PANE2, [(0.05, 0), (0.10, 0.06), (0.13, 0.26)])):
        if prof:
            k.lathe(m, x, -1.02 if m != PANE else -0.90, 0.59, prof, segs=12, smooth=True)
    k.worker(2.62, -1.42, z, face=25, pose="work", coat="tan", hat="topper")
    k.worker(4.98, -0.88, z, face=190, pose="work", coat="charcoal", apron="linen", hat="none")


# ---- Z1: lenses and likenesses --------------------------------------------------------------------------------------
def _portrait(k: Kit, x, z, s=1.0, coat="charcoal", oval=True) -> None:
    y = 2.17
    if oval:
        k.cyl("brass", x, y, z, 0.19 * s, 0.19 * s, 0.05, segs=18, axis="Y")
        k.cyl("paper", x, y - 0.03, z, 0.145 * s, 0.145 * s, 0.03, segs=18, axis="Y")
    else:
        k.box("brass", x, y, z, 0.36 * s, 0.05, 0.42 * s)
        k.box("paper", x, y - 0.03, z, 0.27 * s, 0.03, 0.33 * s)
    k.cyl("skin", x, y - 0.05, z + 0.035 * s, 0.045 * s, 0.045 * s, 0.02, segs=10, axis="Y")
    k.box(coat, x, y - 0.05, z - 0.06 * s, 0.13 * s, 0.02, 0.09 * s)


def _opticians(k: Kit) -> None:
    z = coords.Z1
    k.box("#93A58E", 0, 2.32, z + 1.52, 10.8, 0.24, 3.05)
    k.box("mahogany", 0, 2.18, z + 0.36, 10.8, 0.05, 0.72)
    k.box("oak", 0, 2.17, z + 0.74, 10.8, 0.08, 0.06)
    for i in range(6):
        k.box("#7F6445", 0.1, -1.72 + i * 0.70, z + 0.004, 10.6, 0.035, 0.014)
    for x in (-2.42, 0.05, 2.62):
        k.box("limestone", x, 2.12, z + 1.5, 0.22, 0.14, 3.0, bevel=0.01)

    # 0: lens grinding, driven from the shaft
    k.bench(-3.75, 1.10, z, w=1.80, d=0.56, h=0.62, mat="oak")
    for x in (-4.28, -3.40):
        k.lathe("iron", x, 1.10, z + 0.66, [(0.06, 0), (0.07, 0.06), (0.24, 0.10), (0.25, 0.18)], segs=18)
        k.lathe(PANE, x, 1.10, z + 0.83, [(0.17, 0), (0.15, 0.05), (0.06, 0.09)], segs=16, smooth=True)
        k.beam("brass", (x, 1.10, z + 0.94), (x + 0.34, 1.36, z + 1.12), 0.04)
    k.wheel("vermilion", -3.84, 0.86, z + 0.34, 0.27, t=0.06, spokes=6)
    k.lineshaft(-5.3, -2.65, 1.80, z + 1.92, drops=((-4.28, 1.34, z + 0.50), (-3.40, 1.34, z + 0.50)), hangers=2, pulley=0.19)
    k.worker(-4.98, 0.72, z, face=25, pose="work", coat="slateblue", apron="linen", hat="cap")
    k.worker(-2.72, 0.78, z, face=165, pose="work", coat="umber", apron="cream", hat="none")
    for i in range(3):
        k.cyl(PANE if i % 2 else PANE2, -3.00, 1.02, z + 0.68 + i * 0.05, 0.13, 0.13, 0.04, segs=14)

    # test card and a shelf of blanks behind the grinders
    k.box("mahogany", -4.86, 2.17, z + 1.36, 0.66, 0.05, 0.98, bevel=0.01)
    k.box("paper", -4.86, 2.14, z + 1.36, 0.58, 0.03, 0.90)
    for line, h, size in (("E", 1.64, 0.32), ("A Z", 1.36, 0.24), ("T O P", 1.10, 0.18)):
        k.text(line, -4.86, 2.12, z + h, size=size)
    k.box("oak", -3.12, 2.06, z + 1.24, 0.66, 0.22, 0.05)
    for i in range(4):
        k.cyl(PANE if i % 2 else PANE2, -3.36 + i * 0.16, 2.02, z + 1.38, 0.115, 0.115, 0.05, segs=16, axis="Y")

    # 1: lighthouse lens, the pride of the shop
    lx, ly = -1.16, 1.30
    k.lathe("iron", lx, ly, z, [(0.46, 0), (0.46, 0.08), (0.20, 0.16), (0.20, 0.28), (0.56, 0.34), (0.56, 0.40)], segs=16)
    prof = [0.40, 0.47, 0.52, 0.56, 0.58, 0.58, 0.56, 0.52, 0.46, 0.38, 0.28]
    for i, r in enumerate(prof):
        k.cyl(PANE if i % 2 else PANE2, lx, ly, z + 0.46 + i * 0.122, r * 0.93, r, 0.112, segs=22)
    for deg in (200, 236, 304, 340):
        a = math.radians(deg)
        for i in range(len(prof) - 1):
            p, q = prof[i] + 0.02, prof[i + 1] + 0.02
            k.beam("brass", (lx + p * math.cos(a), ly + p * math.sin(a), z + 0.44 + i * 0.122), (lx + q * math.cos(a), ly + q * math.sin(a), z + 0.44 + (i + 1) * 0.122), 0.045)
    for r, m, d in ((0.31, "brass", 0.0), (0.27, PANE, 0.02), (0.19, PANE2, 0.04), (0.12, "glow", 0.06)):
        k.cyl(m, lx, ly - 0.57 - d, z + 1.02, r, r, 0.05, segs=22, axis="Y")
    k.lathe("brass", lx, ly, z + 1.76, [(0.32, 0), (0.20, 0.08), (0.05, 0.14), (0.05, 0.20)], segs=16)
    k.worker(-0.34, 0.72, z, face=150, pose="reach", coat="moss", apron="linen", hat="none")
    k.worker(-1.98, 0.70, z, face=35, pose="work", coat="indigo", hat="cap")

    # 2: the sitter before a painted park
    k.box("crimson", 1.32, 0.55, z + 0.012, 2.30, 1.90, 0.02)
    k.box("weld", 1.32, -0.36, z + 0.018, 2.30, 0.07, 0.02)
    bx = 1.36
    k.box("oak", bx, 2.04, z + 1.02, 2.10, 0.06, 2.04)
    k.box("#B9D0D3", bx, 1.99, z + 1.10, 1.96, 0.03, 1.84)
    prism(k.bm("moss"), [(bx - 0.98, z + 0.2), (bx + 0.98, z + 0.2), (bx + 0.98, z + 1.02), (bx + 0.5, z + 1.22), (bx + 0.05, z + 0.98), (bx - 0.45, z + 1.12), (bx - 0.98, z + 0.92)], 1.94, 1.98)
    k.box("water", bx + 0.30, 1.935, z + 0.72, 1.0, 0.02, 0.22)
    k.cyl("cream", bx - 0.72, 1.93, z + 1.05, 0.12, 0.10, 1.60, segs=10)
    k.box("cream", bx - 0.72, 1.93, z + 1.86, 0.34, 0.16, 0.10)
    k.box("indigo", bx - 0.93, 1.90, z + 1.55, 0.20, 0.06, 0.92, rot=(0, math.radians(8), 0))
    for dx, dz, r in ((0.36, 1.58, 0.10), (0.52, 1.63, 0.14), (0.70, 1.58, 0.11)):
        k.cyl("cream", bx + dx, 1.955, z + dz, r, r, 0.02, segs=18, axis="Y")
    # posing chair, sitter and head clamp
    cx, cy = 1.50, 1.10
    k.box("madder", cx, cy, z + 0.34, 0.54, 0.48, 0.16, bevel=0.03)
    k.box("madder", cx, cy + 0.24, z + 0.74, 0.56, 0.10, 0.74, bevel=0.04)
    for dx in (-0.29, 0.29):
        k.box("madder", cx + dx, cy, z + 0.52, 0.10, 0.44, 0.12, bevel=0.03)
        k.box("mahogany", cx + dx * 0.85, cy - 0.20, z + 0.13, 0.07, 0.07, 0.26)
    k.worker(cx, cy, z, face=262, pose="sit", coat="teal", legs="teal", hat="bonnet")
    k.cyl("teal", cx, cy - 0.20, z + 0.24, 0.32, 0.18, 0.44, segs=10)
    k.tube("iron", [(cx + 0.42, cy + 0.10, z), (cx + 0.42, cy + 0.10, z + 1.20), (cx + 0.16, cy + 0.05, z + 1.22)], 0.025)
    k.lathe("limestone", 2.22, 1.25, z, [(0.17, 0), (0.12, 0.08), (0.11, 0.60), (0.17, 0.66), (0.17, 0.72)], segs=12)
    for i in range(7):
        a = i * 0.9
        k.beam("sage", (2.22, 1.25, z + 0.72), (2.22 + 0.24 * math.cos(a), 1.25 + 0.2 * math.sin(a), z + 1.0 + 0.05 * (i % 3)), 0.07, 0.03)

    # 5: camera on its tripod, the photographer under the cloth
    def camera(t):
        t.box("mahogany", 0.24, 0, 1.12, 0.10, 0.44, 0.46, bevel=0.01)
        for i in range(4):
            t.box("coal" if i % 2 else "#5A3431", 0.14 - i * 0.075, 0, 1.12, 0.07, 0.36, 0.38)
        t.box("mahogany", -0.20, 0, 1.12, 0.12, 0.46, 0.48, bevel=0.01)
        t.cyl("brass", 0.40, 0, 1.14, 0.12, 0.12, 0.24, segs=14, axis="X")
        t.cyl("brass", 0.52, 0, 1.14, 0.15, 0.15, 0.05, segs=14, axis="X")
        t.box("oak", 0.02, 0, 0.86, 0.66, 0.24, 0.05)
        for f, l in ((0.42, 0.0), (-0.34, 0.32), (-0.34, -0.32)):
            t.beam("oak", (0.02, 0, 0.84), (f, l, 0.0), 0.055)
        t.box("coal", -0.42, 0, 1.08, 0.38, 0.42, 0.42, bevel=0.05)
        t.box("coal", -0.36, 0, 0.78, 0.26, 0.44, 0.26, bevel=0.03)

    placed(k, camera, 0.86, -0.72, z, face=62)
    k.worker(0.52, -1.42, z, face=62, pose="work", coat="umber", hat="none", s=0.92)
    k.worker(2.10, -1.20, z, face=125, pose="reach", coat="slateblue", hat="bowler")
    k.box("paper", 2.06, -1.02, z + 1.42, 0.26, 0.04, 0.32)

    # 3: darkroom
    dx = 3.80
    k.box("#6B2A26", dx, 2.10, z + 0.98, 2.00, 0.06, 1.96)
    for x in (dx - 1.02, dx + 1.02):
        k.box("umber", x, 1.42, z + 1.0, 0.10, 1.40, 2.0)
    k.box("umber", dx, 0.74, z + 1.92, 2.16, 0.10, 0.36)
    k.box(CREAM, dx, 0.68, z + 1.92, 1.54, 0.03, 0.27)
    k.text("DARK ROOM", dx, 0.66, z + 1.92, size=0.24)
    k.box("#8C3A30", dx, 1.42, z + 0.02, 1.96, 1.36, 0.03)
    k.box("timber", dx, 1.70, z + 0.62, 1.80, 0.56, 0.08)
    for i, m in enumerate(("#D08A74", "#C9B79A", "#B7463C")):
        k.box("cream", dx - 0.58 + i * 0.52, 1.66, z + 0.69, 0.44, 0.40, 0.07)
        k.box(m, dx - 0.58 + i * 0.52, 1.66, z + 0.73, 0.36, 0.32, 0.02)
    k.lathe("ember", dx + 0.62, 1.86, z + 1.36, [(0.09, 0), (0.13, 0.22)], segs=6)
    k.lathe("iron", dx + 0.62, 1.86, z + 1.58, [(0.17, 0), (0.05, 0.10), (0.05, 0.16)], segs=6)
    k.box("timber", dx - 0.30, 2.0, z + 1.26, 1.10, 0.16, 0.05)
    for i in range(6):
        k.cyl(("#B7463C", "weld", "teal")[i % 3], dx - 0.74 + i * 0.17, 1.98, z + 1.37, 0.055, 0.045, 0.18, segs=8)
    k.worker(dx + 0.10, 1.18, z, face=95, pose="work", coat="madder", apron="linen", hat="none")
    k.beam("rope", (dx - 0.95, 1.0, z + 1.62), (dx + 0.95, 1.0, z + 1.62), 0.02)
    for i in range(3):
        k.box("paper", dx - 0.72 + i * 0.30, 1.0, z + 1.47, 0.20, 0.02, 0.26)

    # 4: magic lantern throwing a ship on the sheet
    k.lathe("oak", 3.45, -0.98, z, [(0.30, 0), (0.06, 0.08), (0.06, 0.52), (0.34, 0.56), (0.34, 0.62)], segs=14)
    k.box(RED, 3.40, -0.98, z + 0.85, 0.44, 0.34, 0.44, bevel=0.03)
    k.lathe("coal", 3.36, -0.98, z + 1.07, [(0.14, 0), (0.07, 0.08), (0.07, 0.28), (0.12, 0.32), (0.03, 0.40)], segs=12)
    k.cyl("brass", 3.72, -0.98, z + 0.86, 0.11, 0.09, 0.24, segs=14, axis="X")
    k.cyl("brass", 3.88, -0.98, z + 0.86, 0.13, 0.13, 0.10, segs=14, axis="X")
    k.box(PANE, 3.62, -0.98, z + 0.88, 0.04, 0.58, 0.18)
    k.worker(2.88, -1.12, z, face=10, pose="work", coat="charcoal", hat="topper")

    def screen(t):
        t.box("mahogany", 0, 0, 0.78, 1.22, 0.06, 1.24)
        t.box("paper", 0, -0.04, 0.78, 1.10, 0.03, 1.12)
        t.cyl("glow", 0, -0.06, 0.80, 0.49, 0.49, 0.02, segs=28, axis="Y")
        t.cyl("#A9C6CF", 0, -0.075, 0.80, 0.44, 0.44, 0.02, segs=28, axis="Y")
        prism(t.bm("water"), [(-0.42, 0.68)] + [(-0.44 * math.cos(math.pi * i / 10), 0.70 - 0.34 * math.sin(math.pi * i / 10)) for i in range(1, 10)] + [(0.42, 0.68)], -0.10, -0.085)
        prism(t.bm("umber"), [(-0.24, 0.72), (0.24, 0.72), (0.17, 0.60), (-0.18, 0.60)], -0.12, -0.10)
        t.box("umber", 0.0, -0.11, 0.88, 0.03, 0.02, 0.36)
        prism(t.bm("cream"), [(-0.17, 0.77), (0.17, 0.77), (0.12, 1.02), (-0.12, 1.02)], -0.12, -0.105)
        for x in (-0.5, 0.5):
            t.beam("mahogany", (x, 0, 0.2), (x, -0.22, 0.0), 0.06)
            t.beam("mahogany", (x, 0, 0.2), (x, 0.22, 0.0), 0.06)

    placed(k, screen, 4.78, -0.52, z, face=-24)

    # 6: shutter workshop
    k.bench(-1.24, -1.0, z, w=1.70, d=0.54, h=0.58, mat="timber", vise=True)
    sx, sz = -1.30, z + 1.0
    k.cyl("brass", sx, -0.92, sz, 0.38, 0.38, 0.09, segs=28, axis="Y")
    k.cyl("#4B565C", sx, -0.965, sz, 0.32, 0.32, 0.03, segs=28, axis="Y")
    for i in range(6):
        a = math.pi * i / 3
        k.beam(STEEL if i % 2 else "#7C868A", (sx + 0.14 * math.cos(a), -0.99, sz + 0.14 * math.sin(a)), (sx + 0.27 * math.cos(a + 1.0), -0.99, sz + 0.27 * math.sin(a + 1.0)), 0.13, 0.02)
    k.cyl("glow", sx, -1.0, sz, 0.10, 0.10, 0.03, segs=6, axis="Y")
    k.box("brass", sx, -0.92, z + 0.63, 0.30, 0.20, 0.06)
    for x, r in ((-0.72, 0.15), (-1.88, 0.13)):
        k.cyl("brass", x, -1.02, z + 0.63 + r, r, r, 0.07, segs=18, axis="Y")
        k.box("coal", x - r * 0.42, -1.07, z + 0.63 + r, r * 0.72, 0.02, r * 1.2)
        k.box(PANE, x + r * 0.42, -1.07, z + 0.63 + r, r * 0.50, 0.02, r * 1.1)
    k.worker(-0.14, -1.20, z, face=165, pose="work", coat="weld", skirt=True, apron="cream", hat="bonnet")
    k.worker(-2.32, -1.18, z, face=10, pose="work", coat="indigo", apron="tan", hat="cap", holds="hammer")

    # 7: proving a telescope
    k.beam("brass", (-4.36, -0.92, z + 0.98), (-3.55, -0.98, z + 1.06), 0.13)
    k.cyl("brass", -3.24, -1.0, z + 1.09, 0.115, 0.125, 0.80, segs=16, axis="X", rot=(0, math.radians(-5), 0))
    k.cyl("mahogany", -3.86, -0.96, z + 1.03, 0.10, 0.10, 0.46, segs=16, axis="X", rot=(0, math.radians(-5), 0))
    k.cyl("brass", -2.84, -1.02, z + 1.13, 0.155, 0.155, 0.10, segs=16, axis="X", rot=(0, math.radians(-5), 0))
    for f, l in ((-0.42, -0.25), (0.42, -0.25), (0.0, 0.34)):
        k.beam("mahogany", (-3.55, -0.97, z + 0.94), (-3.55 + f, -0.97 + l, z), 0.06)
    k.worker(-4.72, -0.90, z, face=0, pose="work", coat="plum", hat="none")
    k.box("oak", -2.92, -1.60, z + 0.16, 0.66, 0.36, 0.30, bevel=0.01)
    for i in range(4):
        k.cyl(PANE if i % 2 else PANE2, -3.14 + i * 0.145, -1.60, z + 0.40, 0.13, 0.13, 0.04, segs=14, axis="X")

    # Likenesses on the walls, lamps
    for x, h, c, ov in ((-0.30, 1.62, "indigo", True), (-0.30, 1.16, "plum", False), (-1.98, 1.66, "madder", False), (2.42, 1.62, "charcoal", True)):
        _portrait(k, x, z + h, coat=c, oval=ov)
    for x in (-2.95, 0.15, 2.55):
        globe_lamp(k, x, -0.35, z + 3.02, 0.55)


# ---- Z2: the glasshouse ---------------------------------------------------------------------------------------------
def _port(t: Kit) -> None:
    """Working hole of the furnace, facing -Y at the origin."""
    t.box("#A2553D", 0, 0.06, 0.02, 0.62, 0.20, 0.78, bevel=0.02)
    prism(t.bm("ember"), [(-0.19, -0.26), (0.19, -0.26)] + half_disc(0, 0.02, 0.19, 10), -0.07, -0.05)
    prism(t.bm("glow"), [(-0.10, -0.24), (0.10, -0.24)] + half_disc(0, 0.0, 0.10, 8), -0.085, -0.07)
    ak.add_arch_ring(t.bm("limestone"), 0, -0.07, 0.02, 0.20, 0.20, 0.08, 0.08, segs=10)
    t.box("iron", 0, -0.13, -0.30, 0.62, 0.20, 0.06)


def _glasshouse(k: Kit) -> None:
    z = coords.Z2
    k.box("#A27C54", 0, 2.32, z + 1.52, 10.8, 0.24, 3.05)
    for i in range(34):
        bx, bz = k.rng.uniform(-5.1, 5.1), z + 1.0 + 0.115 * k.rng.randrange(0, 9)
        k.box("#8A6243" if i % 2 else "#B58E62", bx, 2.195, bz, 0.30, 0.02, 0.095)
    for i, x in enumerate((-4.95, -2.35, 2.42, 4.95)):
        k.box("redbrick", x, 2.14, z + 1.5, 0.34, 0.16, 3.0, bevel=0.01)
    for i in range(9):
        for j in range(3):
            if (i * 2 + j) % 3 == 0:
                k.box("#A08F74", -4.6 + i * 1.18, -1.35 + j * 1.3, z + 0.004, 1.14, 1.26, 0.014)

    # Furnace: pots behind glowing ports, and the cone that draws it
    fx, fy = 0.10, 1.52
    k.lathe("redbrick", fx, fy, z, [(1.38, 0), (1.38, 0.16), (1.24, 0.20), (1.24, 1.18), (1.34, 1.22), (1.34, 1.32)], segs=24)
    k.lathe("terracotta", fx, fy, z + 1.32, [(1.22, 0), (0.98, 0.55), (0.74, 1.10), (0.62, 1.70)], segs=24)
    for h, r in ((1.62, 1.12), (1.98, 0.955), (2.34, 0.80)):
        k.cyl("iron", fx, fy, z + h, r, r - 0.02, 0.06, segs=24)
    for deg in (-140, -90, -40):
        a = math.radians(deg)
        placed(k, _port, fx + 1.22 * math.cos(a), fy + 1.22 * math.sin(a), z + 0.78, face=deg + 90)
    for deg in (-115, -65):
        a = math.radians(deg)
        k.box("iron", fx + 1.25 * math.cos(a), fy + 1.25 * math.sin(a), z + 0.44, 0.30, 0.06, 0.26, rot=(0, 0, a + math.pi / 2))
    k.heap("coal", 0.10, -0.02, z, r=0.34, h=0.20, n=12)

    # 0: the batch, bins of sand, soda and lime; fireclay pots; shelf of ware
    for x, m, word in ((-4.62, "sandstone", "SAND"), (-3.86, "cream", "SODA"), (-3.10, "#A9A294", "LIME")):
        k.box("timber", x, 1.40, z + 0.32, 0.70, 0.86, 0.64)
        k.heap(m, x, 1.40, z + 0.62, r=0.36, h=0.34, n=6)
        k.box(CREAM, x, 0.955, z + 0.36, 0.58, 0.02, 0.24)
        k.text(word, x, 0.94, z + 0.36, size=0.19)
    k.worker(-4.92, 0.46, z, face=60, pose="work", coat="slateblue", apron="linen", hat="cap")
    k.beam("timber", (-4.72, 0.70, z + 0.80), (-4.56, 1.12, z + 0.98), 0.04)
    k.lathe("#D3B48C", -2.36, 1.62, z, [(0.26, 0), (0.32, 0.42), (0.35, 0.72), (0.28, 0.72), (0.24, 0.40)], segs=16)
    k.lathe("#D3B48C", -2.52, 1.02, z, [(0.20, 0), (0.25, 0.34), (0.27, 0.56), (0.21, 0.56), (0.18, 0.30)], segs=16)
    k.box("timber", -3.80, 2.04, z + 1.30, 2.0, 0.26, 0.06)
    ware = ([(0.10, 0), (0.12, 0.20), (0.04, 0.32), (0.05, 0.42)], [(0.07, 0), (0.02, 0.06), (0.02, 0.18), (0.10, 0.28), (0.11, 0.40)], [(0.13, 0), (0.15, 0.14), (0.05, 0.26), (0.05, 0.34)])
    for i in range(7):
        k.lathe((PANE, "#6F9A78", "#B7463C", PANE2, "#4C6FA0", "weld", PANE)[i], -4.64 + i * 0.285, 2.02, z + 1.33, ware[i % 3], segs=10, smooth=True)

    # 1: gathering metal at the left-hand port
    k.worker(-1.42, 0.18, z, face=42, pose="work", coat="linen", apron="chestnut", hat="none")
    k.beam(STEEL, (-1.55, 0.05, z + 0.95), (-0.80, 0.72, z + 0.76), 0.035)
    k.ball("ember", -0.86, 0.66, z + 0.77, 0.09, detail=1)
    k.worker(-1.92, 0.72, z, face=300, pose="stride", coat="moss", apron="linen", hat="cap")

    # 2: flashing a crown at the glory hole
    cx, cy, cz = 1.92, 0.42, z + 1.02
    for r, m, d in ((0.66, PANE2, 0.0), (0.55, PANE, 0.015), (0.36, PANE2, 0.03), (0.20, PANE, 0.045), (0.08, "ember", 0.07)):
        k.cyl(m, cx, cy - d, cz, r, r, 0.03, segs=34, axis="Y")
    k.beam(STEEL, (cx, cy, cz), (2.62, 1.18, z + 0.86), 0.04)
    k.worker(2.72, 1.18, z, face=215, pose="work", coat="linen", legs="umber", apron="chestnut", hat="none")

    # 3: annealing lehr with a tray of sheets coming out
    lx = 3.98
    k.box("redbrick", lx, 1.66, z + 0.58, 2.04, 1.10, 1.16, bevel=0.015)
    k.box("limestone", lx, 1.62, z + 1.18, 2.14, 1.20, 0.09, bevel=0.01)
    opening = [(lx - 0.80, z + 0.30), (lx + 0.12, z + 0.30)] + half_disc(lx - 0.34, z + 0.56, 0.46, 12)
    prism(k.bm("coal"), opening, 1.09, 1.12)
    prism(k.bm("ember"), [(lx - 0.66, z + 0.34), (lx - 0.02, z + 0.34)] + half_disc(lx - 0.34, z + 0.54, 0.32, 12), 1.07, 1.09)
    ak.add_arch_ring(k.bm("limestone"), lx - 0.34, 1.08, z + 0.56, 0.46, 0.46, 0.10, 0.08, segs=12)
    k.box("iron", lx + 0.62, 1.08, z + 0.58, 0.46, 0.05, 0.56, bevel=0.01)
    k.box("brass", lx + 0.62, 1.04, z + 0.60, 0.20, 0.04, 0.05)
    k.box("iron", lx - 0.34, 0.86, z + 0.34, 0.78, 0.70, 0.06)
    for i in range(5):
        k.box(PANE if i % 2 else PANE2, lx - 0.34, 0.98 - i * 0.11, z + 0.54, 0.56, 0.03, 0.34)
    for d in (-0.62, -0.06):
        disc_wheel(k, lx + d, 0.52, z + 0.14, 0.13, mat="iron")
    k.box("redbrick", lx + 0.55, 1.90, z + 2.0, 0.60, 0.50, 1.60)
    for i in range(3):
        k.carboy(lx - 0.78 + i * 0.40, 1.45, z + 1.22, s=0.95, fill=("glassgreen", PANE, "#6F9A78")[i])
    k.worker(4.92, 0.52, z, face=150, pose="work", coat="madder", skirt=True, apron="cream", hat="bonnet")

    # 7: cullet sorted by colour
    for x, mats in ((-4.22, (PANE, PANE2)), (-3.22, ("#6F9A78", "#4C8A78"))):
        k.box("timber", x, -0.55, z + 0.24, 0.98, 0.06, 0.48)
        for dx in (-0.49, 0.49):
            k.box("timber", x + dx, -0.92, z + 0.20, 0.06, 0.78, 0.40)
        k.lathe(mats[0], x, -0.92, z, [(0.44, 0), (0.30, 0.22), (0.05, 0.40)], segs=9)
        for i in range(13):
            a, q = k.rng.uniform(0, 6.28), k.rng.random() ** 0.5
            k.box(mats[i % 2], x + 0.42 * q * math.cos(a), -0.92 + 0.38 * q * math.sin(a), z + 0.42 * (1 - q) + 0.05, 0.22, 0.17, 0.04,
                  rot=(k.rng.uniform(-0.9, 0.9), k.rng.uniform(-0.9, 0.9), k.rng.uniform(0, 3)))
    k.worker(-5.08, -1.34, z, face=20, pose="work", coat="plum", skirt=True, apron="linen", hat="bonnet")
    k.worker(-2.40, -0.42, z, face=205, pose="work", coat="teal", skirt=True, apron="cream", hat="bonnet")

    # 6: marver and the gaffer's chair
    k.box(STEEL, -1.10, -1.02, z + 0.46, 0.94, 0.52, 0.10, bevel=0.01)
    for dx in (-0.38, 0.38):
        k.box("iron", -1.10 + dx, -1.02, z + 0.21, 0.10, 0.42, 0.42)
    k.beam(STEEL, (-1.86, -1.02, z + 0.78), (-0.98, -1.02, z + 0.60), 0.035)
    k.cyl("ember", -0.88, -1.02, z + 0.60, 0.09, 0.07, 0.28, segs=12, axis="X")
    k.worker(-2.00, -1.02, z, face=0, pose="work", coat="linen", apron="chestnut", hat="cap")
    # a bubble on the iron
    k.worker(0.10, -1.10, z, face=195, pose="work", coat=BLUE, apron="tan", hat="none")
    k.beam(STEEL, (-0.10, -1.16, z + 1.17), (-0.42, -1.32, z + 0.52), 0.035)
    k.ball(PANE, -0.48, -1.35, z + 0.36, 0.20, sz=1.15, detail=2)

    # 5: cylinders split and flattened
    k.box("limestone", 1.52, -0.95, z + 0.36, 1.20, 0.62, 0.14, bevel=0.02)
    for dx in (-0.46, 0.46):
        k.box("redbrick", 1.52 + dx, -0.95, z + 0.15, 0.20, 0.50, 0.30)
    half = [(1.52 - 0.42 + 0.84 * i / 10, z + 0.45 + 0.24 * (2 * i / 10 - 1) ** 2) for i in range(11)]
    prism(k.bm(PANE), half + [(x, h + 0.035) for x, h in reversed(half)], -1.20, -0.70)
    k.beam("timber", (2.30, -1.02, z + 0.98), (1.60, -0.95, z + 0.52), 0.045)
    k.box("oak", 1.60, -0.95, z + 0.53, 0.20, 0.16, 0.09)
    k.worker(2.48, -1.06, z, face=172, pose="work", coat="umber", apron="linen", hat="cap")
    for x, y in ((0.62, -0.62), (0.80, -1.02), (0.56, -1.32)):
        k.cyl(PANE2, x, y, z + 0.42, 0.13, 0.13, 0.82, segs=16)
        k.cyl("coal", x, y, z + 0.832, 0.105, 0.105, 0.01, segs=16)

    # 4: panes packed in straw
    for x, y, w in ((3.42, -0.95, 0.82), (4.42, -0.82, 0.72)):
        for dy in (-0.24, 0.24):
            k.box("oak", x, y + dy, z + 0.24, w, 0.05, 0.46)
        for dx in (-w / 2, w / 2):
            k.box("oak", x + dx, y, z + 0.24, 0.05, 0.50, 0.46)
        k.heap("weld", x, y, z + 0.30, r=w * 0.42, h=0.20, n=10)
        for i in range(3):
            k.box((PANE2, PANE, PANE2)[i], x + (0.05, -0.04, 0.03)[i], y + 0.14 - i * 0.10, z + 0.60 - i * 0.07, w * 0.72, 0.03, 0.52)
    k.box(CREAM, 3.42, -1.225, z + 0.25, 0.70, 0.02, 0.26)
    k.text("GLASS", 3.42, -1.24, z + 0.25, size=0.20)
    k.worker(2.84, -1.36, z, face=20, pose="work", coat="indigo", apron="tan", hat="cap")
    k.worker(5.05, -1.05, z, face=170, pose="work", coat="moss", hat="bowler")
    for i in range(12):
        k.box("weld", 3.0 + i * 0.19, -1.78 + 0.1 * (i % 3), z + 0.02, 0.16, 0.03, 0.02, rot=(0, 0, i * 0.8))

    # Notice, irons racked on the wall
    k.box(CREAM, -1.84, 2.14, z + 1.62, 0.62, 0.04, 0.52, bevel=0.01)
    k.text("MIND", -1.84, 2.11, z + 1.73, size=0.20, mat="madder")
    k.text("GLASS", -1.84, 2.11, z + 1.52, size=0.18)
    k.box("timber", 3.06, 2.13, z + 1.52, 0.72, 0.06, 0.08)
    for i in range(4):
        k.beam(STEEL, (2.80 + i * 0.16, 2.08, z + 1.86), (2.80 + i * 0.16, 2.08, z + 1.22), 0.045)
    for x in (-3.0, 3.1):
        globe_lamp(k, x, -0.30, z + 3.02, 0.55)


def _street(k: Kit) -> None:
    k.street_and_earth(x0=5.84, width=3.35, traffic=False, pipes=False)
    k.lamp(6.08, -1.85, 0.07)
    k.omnibus(6.86, 1.02, 0.0, face=0, s=0.72, body="crimson", ad="COCOA")
    # A travelling glazier with his frame of panes
    gx, gy = 7.62, -1.05
    k.worker(gx, gy, 0.0, face=180, pose="stride", coat="umber", hat="cap")
    k.box("oak", gx + 0.26, gy, 0.86, 0.07, 0.86, 0.92)
    for i in range(3):
        k.box((PANE, "#B7463C", PANE2)[i], gx + 0.33 + i * 0.05, gy, 0.90, 0.03, 0.74, 0.76)
    k.crate(8.62, -1.10, 0.0, w=0.62, d=0.5, h=0.62)
    k.box(PANE, 8.55, -1.10, 0.72, 0.05, 0.40, 0.36)
    k.worker(6.44, -0.85, 0.07, face=290, coat="teal", skirt=True, hat="bonnet")
    k.worker(6.70, -1.55, 0.07, face=200, pose="stand", coat="charcoal", hat="topper")
    # In the ground: the flue of the glasshouse, a gas main, and what the Romans left
    y0 = -2.27
    ak.add_arch_ring(k.bm("redbrick"), 6.60, y0, -5.55, 0.42, 0.42, 0.15, 0.14, segs=14)
    k.box("redbrick", 6.60, y0, -5.98, 1.14, 0.14, 0.14)
    prism(k.bm("coal"), [(6.18, -5.92), (7.02, -5.92)] + half_disc(6.60, -5.55, 0.42), y0 + 0.01, y0 + 0.05)
    k.heap("ember", 6.60, y0 + 0.02, -5.92, r=0.30, h=0.16, n=8)
    k.cyl("iron", 6.75, y0, -0.72, 0.17, 0.17, 0.12, segs=18, axis="Y")
    k.cyl("coal", 6.75, y0 - 0.06, -0.72, 0.12, 0.12, 0.03, segs=18, axis="Y")
    k.lathe("terracotta", 7.45, y0, -2.75, [(0.03, 0), (0.17, 0.22), (0.20, 0.42), (0.08, 0.62), (0.10, 0.70)], segs=14)
    for i in range(4):
        k.box(("cream", "madder", "slateblue", "weld")[i], 6.28 + i * 0.20, y0, -3.42, 0.18, 0.08, 0.10)
    k.box("cream", 6.58, y0, -3.52, 0.84, 0.09, 0.08)


def build_district_cutaway(coll) -> None:
    """Build the Shutterglass Exchange section inside `coll`."""
    k = Kit(coll, "CH02_Glass", seed=1851)
    _shell(k, coll)
    _exchange(k)
    _opticians(k)
    _glasshouse(k)
    _street(k)
    k.finish()
