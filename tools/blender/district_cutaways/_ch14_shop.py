"""The decorating shop of the Loving Cup Pottery: ware is printed, painted, gilded and packed, and the great cup is shown.

Back row: Transfer Press, Muffle Kiln, Gilding Wheel, Plate Dresser. Front row: Burnishing Bench, Enamel Palettes, Straw Crate,
Loving Cup.
"""

from __future__ import annotations

import math

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways._ch14_ware import COBALT, GLAZE, KILN, PALE_OAK, PLANK, PotteryKit, board, cup, fire_mouth, jug, loop, on, plates, stool, table, teapot, vase, willow

COLORS = ("vermilion", "weld", "moss", "plum", "teal", "rose")


def _transfer_press(k: PotteryKit, x, y, z) -> None:
    """Copper plates full of blue are rolled through with damp tissue, and the prints hang up to dry."""
    bed = z + 0.78
    for s in (-1, 1):
        for dy in (-0.34, 0.34):
            k.prism("iron", [(x + s * 0.34, z), (x + s * 0.20, z), (x + s * 0.13, z + 1.46), (x + s * 0.24, z + 1.46)], y + dy - 0.06, y + dy + 0.06)
    for dy in (-0.34, 0.34):
        k.box("iron", x, y + dy, z + 1.50, 0.66, 0.16, 0.14, bevel=0.015)
        k.box("iron", x, y + dy, z + 0.10, 0.78, 0.13, 0.12)
        k.cyl("brass", x, y + dy, z + 1.64, 0.045, 0.045, 0.20, segs=10)
        k.ball("brass", x, y + dy, z + 1.76, 0.065, detail=1)
    k.cyl("lead", x, y, bed + 0.24, 0.20, 0.20, 0.58, segs=22, axis="Y")
    k.cyl("lead", x, y, bed - 0.22, 0.18, 0.18, 0.58, segs=22, axis="Y")
    k.box(PLANK, x + 0.05, y, bed, 1.72, 0.52, 0.06)
    k.box("copper", x - 0.50, y, bed + 0.045, 0.44, 0.40, 0.03)
    for i in range(4):
        k.box(COBALT, x - 0.64 + i * 0.095, y, bed + 0.063, 0.045, 0.30, 0.008)
    k.box("paper", x + 0.58, y - 0.02, bed + 0.04, 0.46, 0.44, 0.018)
    k.ring(COBALT, x + 0.58, y - 0.02, bed + 0.054, 0.15, 0.016, axis="Z", segs=18)
    # Star wheel, turned hand over hand
    hub, f = bed + 0.24, y - 0.48
    k.cyl("brass", x, f, hub, 0.10, 0.10, 0.12, segs=16, axis="Y")
    for i in range(8):
        a = math.tau * i / 8 + 0.2
        k.beam("crimson", (x, f, hub), (x + math.cos(a) * 0.60, f, hub + math.sin(a) * 0.60), 0.060)
        k.ball("brass", x + math.cos(a) * 0.62, f, hub + math.sin(a) * 0.62, 0.045, detail=1)
    k.ring("crimson", x, f, hub, 0.36, 0.024, segs=24)
    k.worker(x - 0.74, y - 0.66, z, face=18, pose="reach", coat="indigo", hat="cap", apron="paper")
    k.worker(x + 1.00, y - 0.20, z, face=190, pose="work", coat="rose", skirt=True, hat="bonnet", apron="cream")
    # Prints on a line
    k.tube("rope", [(x - 1.00, 1.86, z + 2.44), (x, 1.86, z + 2.38), (x + 1.00, 1.86, z + 2.44)], 0.014, segs=6)
    for i in range(5):
        px = x - 0.76 + i * 0.38
        k.box("paper", px, 1.84, z + 2.16, 0.30, 0.016, 0.44)
        for s in (-1, 1):
            k.box(PALE_OAK, px + s * 0.11, 1.83, z + 2.385, 0.025, 0.03, 0.08)
        if i % 2:
            k.ring(COBALT, px, 1.826, z + 2.15, 0.105, 0.014, segs=16)
            k.ball(COBALT, px, 1.826, z + 2.15, 0.045, sy=0.2, detail=1)
        else:
            for dz in (-0.11, 0.0, 0.11):
                k.box(COBALT, px, 1.828, z + 2.14 + dz, 0.22, 0.008, 0.035)
                k.ball(COBALT, px, 1.826, z + 2.14 + dz, 0.036, sy=0.2, detail=1)


def _muffle_kiln(k: PotteryKit, x, y, z) -> None:
    """Small kiln whose inner chamber keeps the flames off the colors. Its iron door stands open."""
    w, top, front = 1.44, 1.46, y - 0.46
    k.box("limestone", x, y + 0.06, z + 0.06, w + 0.20, 1.18, 0.12)
    k.box(KILN, x, y + 0.06, z + 0.12 + (top - 0.12) / 2, w, 1.02, top - 0.12)
    arc = [(x + math.cos(math.pi * i / 14) * w / 2, z + top + math.sin(math.pi * i / 14) * 0.40) for i in range(15)]
    k.prism(KILN, arc, front + 0.01, y + 0.57)
    k.box("limestone", x, front, z + top, w + 0.08, 0.06, 0.08)
    for s in (-1, 1):  # buckstays and tie bars
        k.box("iron", x + s * (w / 2 - 0.04), front - 0.03, z + 0.86, 0.09, 0.09, 1.60)
    k.cyl("iron", x, front - 0.03, z + 1.64, 0.022, 0.022, w, segs=8, axis="X")
    # Muffle with its ware before the glow
    my, mw, mz = front - 0.02, 0.74, z + 0.66
    vault = [(x + math.cos(math.pi * i / 12) * mw / 2, mz + 0.40 + math.sin(math.pi * i / 12) * 0.28) for i in range(13)]
    k.prism("hot", [(x - mw / 2, mz), (x + mw / 2, mz), *vault], my - 0.012, my + 0.06)
    ak.add_arch_ring(k.bm("iron"), x, my - 0.03, mz + 0.40, mw / 2, 0.28, 0.07, 0.09, segs=14)
    for s in (-1, 1):
        k.box("iron", x + s * (mw / 2 + 0.035), my - 0.03, mz + 0.20, 0.07, 0.09, 0.40)
    k.box("iron", x, my - 0.14, mz - 0.01, mw + 0.16, 0.30, 0.05)
    vase(k, x, my - 0.14, mz + 0.016, 0.56, GLAZE, 0.40, bands=((0.24, 0.05, "vermilion"), (0.52, 0.16, COBALT), (0.97, 0.05, "brass")))
    cup(k, x - 0.25, my - 0.16, mz + 0.016, 1.3, GLAZE, ears=(-1,), band="vermilion")
    cup(k, x + 0.25, my - 0.16, mz + 0.016, 1.3, GLAZE, ears=(1,), band="moss")
    k.light(x, my - 0.5, mz + 0.35, 16, r=0.2)
    # Door, swung to the right, and the fire under the muffle
    k.box("iron", x + mw / 2 + 0.24, my - 0.24, mz + 0.34, 0.50, 0.05, 0.70, rot=(0, 0, -0.95))
    k.cyl("brass", x + mw / 2 + 0.30, my - 0.34, mz + 0.34, 0.05, 0.05, 0.05, segs=10, axis="Y")
    fire_mouth(k, x, front - 0.02, z + 0.14, w=0.38, h=0.36, watts=10)
    # Flue into the vault
    k.cyl("iron", x + 0.34, y + 0.20, z + 2.24, 0.13, 0.13, 1.20, segs=16)
    for dz in (1.82, 2.40):
        k.cyl("brass", x + 0.34, y + 0.20, z + dz, 0.145, 0.145, 0.05, segs=16)
    k.worker(x - 1.00, y - 0.60, z, face=10, pose="work", coat="madder", hat="cap", apron="tan")
    k.beam("iron", (x - 0.72, y - 0.60, z + 0.84), (x - 0.34, my - 0.18, mz + 0.06), 0.030)
    k.heap("coal", x + 0.96, y - 0.44, z, r=0.24, h=0.22, n=16)


def _gilding_wheel(k: PotteryKit, x, y, z) -> None:
    """A vase turns on a little wheel under the brush of the gilder, who has gold worth a year's wages in a saucer."""
    top = table(k, x, y - 0.20, z, 1.50, d=0.66, h=0.60, top="mahogany", legs="mahogany")
    wx, wy = x - 0.08, y - 0.24
    k.lathe("brass", wx, wy, top, [(0.17, 0), (0.17, 0.03), (0.05, 0.07), (0.05, 0.14), (0.25, 0.16), (0.25, 0.20)], segs=24)
    vase(k, wx, wy, top + 0.20, 1.06, GLAZE, 0.44, bands=((0.03, 0.05, "brass"), (0.20, 0.03, "brass"), (0.46, 0.20, COBALT), (0.36, 0.02, "brass"), (0.58, 0.02, "brass"), (0.86, 0.03, "brass"), (0.985, 0.03, "brass")))
    for s in (-1, 1):
        loop(k, "brass", wx + s * 0.21, wy, top + 0.20 + 0.74, 0.16, 0.15, s, 0.024)
    for d in (225, 255, 285, 315):  # stars of gold on the blue
        px, py = on(wx, wy, 0.372, d)
        k.ball("brass", px, py, top + 0.20 + 0.49, 0.042, detail=1, smooth=False)
    # The gilder, with his arm on a rest
    k.box("mahogany", x + 0.94, y - 0.24, z + 0.21, 0.34, 0.34, 0.42)
    k.worker(x + 0.94, y - 0.24, z + 0.02, face=182, pose="sit", coat="plum", hat="topper", apron="linen")
    k.beam("timber", (x + 0.64, y - 0.36, z + 0.84), (wx + 0.40, wy - 0.04, top + 0.56), 0.022)
    k.ball("brass", wx + 0.395, wy - 0.045, top + 0.56, 0.030, detail=1)
    # Gold, and the globe of water that gathers the light of his lamp
    plates(k, x + 0.42, y - 0.36, top, 1, 0.12, GLAZE)
    k.cyl("brass", x + 0.42, y - 0.36, top + 0.040, 0.075, 0.075, 0.012, segs=14)
    k.lathe("brass", x - 0.58, y - 0.22, top, [(0.11, 0), (0.11, 0.03), (0.03, 0.06), (0.03, 0.30), (0.08, 0.33)], segs=14)
    k.ball("glass", x - 0.58, y - 0.22, top + 0.47, 0.155)
    k.worker(x - 1.04, y - 0.16, z, face=350, pose="stand", coat="moss", skirt=True, hat="bonnet", apron="cream")
    # Vases that are finished, on a shelf in the vault
    k.box("mahogany", x, 1.90, z + 1.78, 1.56, 0.26, 0.05)
    for s in (-1, 1):
        k.beam("brass", (x + s * 0.60, 2.02, z + 1.56), (x + s * 0.60, 1.82, z + 1.75), 0.03)
    for i in range(5):
        vase(k, x - 0.60 + i * 0.30, 1.88, z + 1.805, (0.42, 0.50, 0.40, 0.50, 0.42)[i], (COBALT, GLAZE, "vermilion", GLAZE, COBALT)[i], 0.44, bands=((0.46, 0.05, "brass"), (0.97, 0.05, "brass")))


def _plate_dresser(k: PotteryKit, x, y, z) -> None:
    """A dresser up to the vault with the whole service in blue and white."""
    w, h, yb = 2.06, 2.62, y + 0.36
    k.box("mahogany", x, yb - 0.10, z + 0.36, w, 0.62, 0.72)
    k.box(PALE_OAK, x, yb - 0.12, z + 0.745, w + 0.10, 0.70, 0.06, bevel=0.01)
    for i in range(3):
        px = x - 0.66 + i * 0.66
        k.box(PALE_OAK, px, yb - 0.42, z + 0.34, 0.56, 0.03, 0.52)
        k.box("mahogany", px, yb - 0.44, z + 0.34, 0.42, 0.02, 0.38)
        k.ball("brass", px + 0.15, yb - 0.46, z + 0.36, 0.028, detail=1)
    k.box("mahogany", x, yb + 0.20, z + 1.66, w, 0.05, 1.80)
    for s in (-1, 1):
        k.box("mahogany", x + s * (w / 2 - 0.04), yb + 0.06, z + 1.66, 0.08, 0.32, 1.80)
    k.prism(PALE_OAK, [(x - w / 2 - 0.10, z + h - 0.08), (x + w / 2 + 0.10, z + h - 0.08), (x + w / 2 + 0.10, z + h), (x + 0.30, z + h + 0.04), (x, z + h + 0.24), (x - 0.30, z + h + 0.04), (x - w / 2 - 0.10, z + h)], yb - 0.16, yb + 0.20)
    k.ball("brass", x, yb - 0.17, z + h + 0.08, 0.065, sy=0.4)
    for row, (hh, r, n) in enumerate(((0.80, 0.245, 4), (1.40, 0.235, 4), (1.96, 0.235, 4))):
        if row:
            k.box(PALE_OAK, x, yb + 0.04, z + hh - 0.03, w - 0.14, 0.30, 0.045)
            for i in range(8):  # cups on hooks under each shelf
                cup(k, x - 0.84 + i * 0.24, yb - 0.10, z + hh - 0.20, 0.72, COBALT if (i + row) % 2 else GLAZE, ears=(1,))
        for i in range(n):
            willow(k, x + (i - (n - 1) / 2) * 0.485, yb + 0.13, z + hh + r + 0.01, r)
    for dx, make in ((-0.72, teapot), (0.06, jug), (0.70, teapot)):
        make(k, x + dx, yb - 0.24, z + 0.775, 0.92, GLAZE, band=COBALT)
    k.worker(x - 1.10, y - 0.36, z, face=40, pose="reach", coat="teal", skirt=True, hat="bonnet", apron="cream")


# ---- the front row ------------------------------------------------------------------------------------------------
def _burnishing_bench(k: PotteryKit, x, y, z) -> None:
    """Gold comes out of the kiln dull. Women rub it bright with agate and sand."""
    top = table(k, x, y, z, 1.86, d=0.62, h=0.52, top=COBALT)
    k.box("linen", x - 0.04, y - 0.05, top + 0.006, 1.50, 0.46, 0.012)
    for dx, face, coat in ((-0.70, 310, "rose"), (0.70, 232, "madder")):
        k.worker(x + dx, y + 0.52, z, face=face, pose="work", coat=coat, skirt=True, hat="bonnet", apron="cream")
    for dx in (-0.44, 0.04, 0.50):  # a goblet of gold before each
        px = x + dx
        k.lathe("brass", px, y - 0.02, top + 0.012, [(0.10, 0), (0.10, 0.02), (0.03, 0.06), (0.03, 0.12), (0.10, 0.18), (0.135, 0.34), (0.12, 0.34), (0.08, 0.22)], segs=16)
        k.cyl(COBALT, px, y - 0.02, top + 0.262, 0.120, 0.128, 0.050, segs=16)
        for s in (-1, 1):
            loop(k, "brass", px + s * 0.11, y - 0.02, top + 0.245, 0.065, 0.060, s, 0.014)
    k.bucket(x - 0.80, y - 0.12, top, s=0.62, mat="lead", fill="sandstone")
    # Before the bench: what is done, in a row, and what is broken
    board(k, x - 0.24, y - 0.60, z + 0.10, 1.20, 0.26)
    for dx in (-0.70, 0.22):
        k.box("timber", x + dx, y - 0.60, z + 0.05, 0.08, 0.24, 0.10)
    for i in range(5):
        cup(k, x - 0.70 + i * 0.235, y - 0.60, z + 0.136, 1.15, GLAZE if i % 2 else COBALT, ears=(-1, 1), band="brass")
    stool(k, x + 0.84, y - 0.48, z, h=0.34)
    teapot(k, x + 0.84, y - 0.48, z + 0.34, 0.80, GLAZE, side=1, band="brass")


def _enamel_palettes(k: PotteryKit, x, y, z) -> None:
    """Flowers are painted over the glaze from saucers of ground glass: red, yellow, green, purple."""
    top = table(k, x, y, z, 1.66, d=0.66, h=0.52)
    # The palette with its thumb hole, propped up toward the viewer
    px, pz = x + 0.34, top + 0.30
    outline = [(px + math.cos(math.tau * i / 26) * 0.40 * (1.0 - 0.10 * math.cos(2 * math.tau * i / 26 + 0.6)), pz + math.sin(math.tau * i / 26) * 0.285) for i in range(26)]
    k.prism(PALE_OAK, outline, y - 0.02, y + 0.02)
    k.cyl("umber", px + 0.20, y - 0.024, pz - 0.10, 0.055, 0.055, 0.012, segs=14, axis="Y")
    for i, mat in enumerate(COLORS):
        a = math.radians(200 - i * 36)
        k.ball(mat, px + math.cos(a) * 0.26, y - 0.03, pz + 0.01 + math.sin(a) * 0.175, 0.064, sy=0.35)
    k.beam("timber", (px, y + 0.24, top), (px, y + 0.02, top + 0.50), 0.035)
    # Saucers of color and brushes in a pot
    for i, mat in enumerate(COLORS[:4]):
        plates(k, x - 0.10 - i * 0.185, y - 0.22, top, 1, 0.085, GLAZE)
        k.cyl(mat, x - 0.10 - i * 0.185, y - 0.22, top + 0.034, 0.055, 0.055, 0.012, segs=12)
    cup(k, x + 0.72, y - 0.16, top, 0.95, COBALT, ears=())
    for dx, dy, mat in ((-0.05, 0.0, "vermilion"), (0.0, 0.02, "moss"), (0.06, -0.01, "plum")):
        k.beam("timber", (x + 0.72, y - 0.16, top + 0.06), (x + 0.72 + dx, y - 0.16 + dy, top + 0.36), 0.016)
        k.ball(mat, x + 0.72 + dx * 1.05, y - 0.16 + dy, top + 0.375, 0.026, sz=1.6, detail=1)
    # The vase under the brush
    vx, vy = x - 0.34, y + 0.06
    vase(k, vx, vy, top, 0.62, GLAZE, 0.46, bands=((0.10, 0.04, COBALT), (0.84, 0.05, COBALT)))
    for d, hh, mat in ((232, 0.25, "vermilion"), (262, 0.33, "rose"), (292, 0.23, "weld"), (250, 0.17, "plum"), (280, 0.40, "vermilion")):
        qx, qy = on(vx, vy, 0.215, d)
        for j in range(5):
            k.ball(mat, qx + 0.034 * math.cos(math.tau * j / 5), qy, top + hh + 0.034 * math.sin(math.tau * j / 5), 0.024, detail=1)
        k.ball("weld", qx, qy - 0.015, top + hh, 0.018, detail=1)
    for d, hh in ((245, 0.29), (275, 0.27), (268, 0.18)):
        qx, qy = on(vx, vy, 0.218, d)
        k.ball("moss", qx, qy, top + hh, 0.030, sx=1.5, sz=0.6, detail=1)
    k.worker(x - 0.86, y + 0.20, z, face=345, pose="work", coat="indigo", hat="none", apron="linen")
    k.beam("timber", (x - 0.56, y + 0.10, z + 0.84), (vx - 0.20, vy - 0.08, top + 0.33), 0.018)
    k.worker(x + 0.72, y + 0.50, z, face=225, pose="work", coat="plum", skirt=True, hat="bonnet", apron="cream")
    # Colors in their jars under the table
    for i in range(6):
        k.cyl("glassgreen", x - 0.46 + i * 0.185, y - 0.52, z + 0.09, 0.070, 0.070, 0.18, segs=12)
        k.cyl(COLORS[i], x - 0.46 + i * 0.185, y - 0.52, z + 0.07, 0.073, 0.073, 0.11, segs=12)
        k.cyl("umber", x - 0.46 + i * 0.185, y - 0.52, z + 0.20, 0.045, 0.045, 0.04, segs=10)


def _straw_crate(k: PotteryKit, x, y, z) -> None:
    """Crate of hazel rods, full of straw and plates, that will go to New York."""
    w, d, h, cx = 1.16, 0.70, 0.66, x - 0.04
    k.box(PLANK, cx, y, z + 0.04, w, d, 0.08)
    for dy in (-d / 2, d / 2):
        for i in range(9):
            k.box(PALE_OAK if i % 2 else PLANK, cx - w / 2 + 0.03 + i * (w - 0.06) / 8, y + dy, z + h / 2, 0.055, 0.04, h)
        for dz in (0.14, 0.38, 0.62):
            k.box("timber", cx, y + dy * 1.04, z + dz, w + 0.06, 0.035, 0.065)
    for s in (-1, 1):
        for i in range(5):
            k.box(PLANK, cx + s * w / 2, y - d / 2 + 0.06 + i * (d - 0.12) / 4, z + h / 2, 0.04, 0.055, h)
        k.box("timber", cx + s * w / 2, y, z + 0.62, 0.04, d + 0.06, 0.065)
    k.box("rope", cx, y, z + 0.33, w - 0.08, d - 0.08, 0.54)
    # Straw that stands out, and the service in it
    for _ in range(64):
        px, py = cx + k.rng.uniform(-0.54, 0.54), y + k.rng.uniform(-0.30, 0.30)
        a = k.rng.uniform(0, math.tau)
        k.beam("rope" if k.rng.random() < 0.6 else "weld", (px, py, z + 0.58), (px + math.cos(a) * 0.15, py + math.sin(a) * 0.10, z + 0.60 + k.rng.uniform(0.08, 0.20)), 0.016)
    for i in range(4):
        k.cyl(GLAZE, cx - 0.34 + i * 0.075, y - 0.04, z + 0.70, 0.19, 0.17, 0.028, segs=20, axis="X")
        k.cyl(COBALT, cx - 0.34 + i * 0.075, y - 0.04, z + 0.70, 0.193, 0.193, 0.008, segs=20, axis="X")
    teapot(k, cx + 0.24, y - 0.06, z + 0.60, 1.05, GLAZE, side=1, band=COBALT)
    k.box("cream", cx + 0.02, y - d / 2 - 0.045, z + 0.38, 0.72, 0.02, 0.25)
    k.text("NEW YORK", cx + 0.02, y - d / 2 - 0.060, z + 0.38, size=0.118, mat="charcoal")
    # Packer with an armful, and the boy who brings more
    k.worker(x - 0.34, y + 0.62, z, face=292, pose="work", coat="moss", hat="cap", apron="tan")
    k.worker(x + 0.92, y + 0.16, z, face=195, pose="work", coat="vermilion", legs="umber", hat="cap", s=0.90)
    plates(k, x + 0.62, y + 0.06, z + 0.74, 5, 0.17, GLAZE, rim=COBALT)
    k.heap("rope", x - 0.94, y - 0.34, z, r=0.28, h=0.22, n=10)
    for _ in range(26):
        a, q = k.rng.uniform(0, math.tau), k.rng.uniform(0.05, 0.30)
        px, py = x - 0.94 + math.cos(a) * q, y - 0.34 + math.sin(a) * q
        k.beam("weld" if k.rng.random() < 0.5 else "rope", (px, py, z + 0.22 * (1 - q / 0.32)), (px + math.cos(a) * 0.14, py + math.sin(a) * 0.12, z + 0.26 * (1 - q / 0.34) + 0.05), 0.016)


def _smooth(pts, n=5) -> list:
    """The curve through `pts` with `n` pieces between two of them."""
    full, out = [pts[0], *pts, pts[-1]], []
    for p0, p1, p2, p3 in zip(full, full[1:], full[2:], full[3:]):
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return [*out, pts[-1]]


def _loving_cup(k: PotteryKit, x, y, z) -> None:
    """The cup that gave the firm its name, taller than the woman who dusts it: two ears, so that two can hold it."""
    for r, h0, h, mat in ((0.84, 0.0, 0.12, "limestone"), (0.66, 0.12, 0.12, "mahogany"), (0.56, 0.24, 0.05, "brass")):
        k.cyl(mat, x, y, z + h0 + h / 2, r, r, h, segs=32)
    foot = z + 0.29
    prof = [(0.34, 0), (0.36, 0.05), (0.26, 0.11), (0.12, 0.20), (0.11, 0.28), (0.22, 0.36), (0.44, 0.56), (0.55, 0.84), (0.60, 1.16), (0.64, 1.36), (0.58, 1.36), (0.52, 1.10)]
    k.lathe(GLAZE, x, y, foot, prof, segs=40)

    def girth(h) -> float:
        for (ra, ha), (rb, hb) in zip(prof, prof[1:10]):
            if ha <= h <= hb:
                return ra + (rb - ra) * (h - ha) / (hb - ha)
        return 0.64

    def band(mat, h0, h1, out=0.006) -> None:
        k.sweep(mat, x, y, foot, [(girth(h0), h0), (girth(h0) + out, h0), (girth(h1) + out, h1), (girth(h1), h1)], 0, 360, segs=40)

    band("brass", 0.0, 0.05, 0.014)
    band(COBALT, 0.06, 0.11)
    k.cyl("brass", x, y, foot + 0.24, 0.155, 0.155, 0.055, segs=24)
    band(COBALT, 0.40, 0.56)
    band("brass", 0.565, 0.595, 0.014)
    band(COBALT, 1.06, 1.27)
    band("brass", 1.025, 1.055, 0.014)
    band("brass", 1.285, 1.36, 0.016)
    for d in range(192, 352, 16):  # stars on the blue, and leaves that hang below it
        px, py = on(x, y, girth(1.165) + 0.008, d)
        k.ball("weld", px, py, foot + 1.165, 0.036, detail=1, smooth=False)
        px, py = on(x, y, girth(0.98) + 0.004, d + 8)
        k.ball("moss", px, py, foot + 0.975, 0.030, sz=1.5, detail=1)
    # The medallion: a laurel round a crossed brush and blade
    f, mz = y - girth(0.80) - 0.030, foot + 0.80
    k.cyl("weld", x, f + 0.03, mz, 0.185, 0.185, 0.05, segs=28, axis="Y")
    k.cyl(GLAZE, x, f, mz, 0.150, 0.150, 0.022, segs=28, axis="Y")
    for s in (-1, 1):
        for j in range(6):
            a = math.radians(-70 + j * 26)
            k.ball("moss", x + s * math.cos(a) * 0.112, f - 0.014, mz + math.sin(a) * 0.112, 0.024, sz=1.3, detail=1)
        k.beam("vermilion" if s > 0 else COBALT, (x - s * 0.060, f - 0.018, mz - 0.07), (x + s * 0.060, f - 0.018, mz + 0.07), 0.026, 0.012)
    # Ears
    for s in (-1, 1):
        pts = [(0.56, 0.62), (0.72, 0.60), (0.88, 0.72), (0.95, 0.92), (0.92, 1.12), (0.80, 1.26), (0.66, 1.24), (0.60, 1.14)]
        k.tube("brass", [(x + s * a, y, foot + b) for a, b in _smooth(pts)], 0.050, segs=10, joints=False)
        k.ball("brass", x + s * 0.93, y, foot + 1.03, 0.085)
        k.ball(COBALT, x + s * 0.93, y - 0.06, foot + 1.03, 0.045, detail=1)
    k.light(x - 0.3, y - 0.9, z + 1.5, 9, color=(1.0, 0.72, 0.36), r=0.2)
    # Posts with a red cord, and those who came to see it
    for dx in (-0.94, 0.94):
        k.lathe("brass", x + dx, y - 0.66, z, [(0.11, 0), (0.11, 0.03), (0.03, 0.06), (0.03, 0.50), (0.06, 0.54), (0.01, 0.60)], segs=12)
    k.tube("crimson", [(x - 0.94 + 1.88 * i / 12, y - 0.66, z + 0.46 - 0.20 * math.sin(math.pi * i / 12)) for i in range(13)], 0.026, segs=8, joints=False)
    k.worker(x - 1.10, y + 0.02, z, face=8, pose="reach", coat="rose", skirt=True, hat="bonnet", apron="cream")
    k.beam("timber", (x - 0.86, y - 0.10, z + 1.36), (x - 0.60, y - 0.16, z + 1.56), 0.022)
    k.ball("weld", x - 0.58, y - 0.17, z + 1.58, 0.065, sz=1.3, detail=1, smooth=False)


def build(k: PotteryKit, z: float) -> None:
    back, front = coords.ROW_BACK_Y, coords.ROW_FRONT_Y
    for make, x in zip((_transfer_press, _muffle_kiln, _gilding_wheel, _plate_dresser), coords.STATION_XS):
        make(k, x, back, z)
    for make, x in zip((_burnishing_bench, _enamel_palettes, _straw_crate, _loving_cup), coords.STATION_XS):
        make(k, x, front, z)
