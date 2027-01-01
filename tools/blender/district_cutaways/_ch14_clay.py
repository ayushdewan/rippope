"""The clay house of the Loving Cup Pottery: clay is stirred, pressed, kneaded and thrown into cups.

Back row: Clay Blunger, Filter Press, Pug Mill, Throwing Wheel. Front row: Wedging Bench, Jigger Wheel, Slip Moulds, Handle Bench.
"""

from __future__ import annotations

import math

import coords
from district_cutaways._ch14_ware import (BISCUIT, CLAY, COBALT, GLAZE, PALE_OAK, PLANK, SLIP, PotteryKit, board, board_of_cups, cup, heap, jug, lump, on, plates, shelf, stool, table, teapot, vase)

PLASTER_MOULD = "paper"


def _blunger(k: PotteryKit, x, y, z) -> None:
    """Round tub cut open, with the paddles that stir clay and water into slip, and the gears that turn them."""
    r, h, foot = 0.84, 0.92, z + 0.12
    k.cyl("limestone", x, y, z + 0.06, r + 0.10, r + 0.08, 0.12, segs=28)
    a0, a1 = -48, 228
    n = 22
    for i in range(n):
        p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        k.sweep(PLANK if i % 3 else PALE_OAK, x, y, foot, [(r - 0.07, 0), (r, 0), (r, h), (r - 0.07, h)], p + 0.35, q - 0.35, segs=1)
    for f in (0.10, 0.50, 0.90):
        k.sweep("iron", x, y, foot + h * f, [(r, -0.035), (r + 0.022, -0.035), (r + 0.022, 0.035), (r, 0.035)], a0, a1, segs=28)
    k.cyl(SLIP, x, y, foot + 0.25, r - 0.075, r - 0.075, 0.50, segs=30)
    for rr in (0.22, 0.42, 0.62):  # the slip goes round
        k.sweep(CLAY, x, y, foot + 0.50, [(rr, 0), (rr + 0.035, 0), (rr + 0.035, 0.010), (rr, 0.010)], 190 + rr * 90, 420 + rr * 50, segs=18)
    # Shaft with two arms, each with its paddles
    top = z + 2.02
    k.cyl("iron", x, y, (foot + top) / 2, 0.050, 0.050, top - foot, segs=12)
    for turn, hh in ((20, 0.74), (110, 0.60)):
        a, b = on(x, y, r - 0.14, turn), on(x, y, r - 0.14, turn + 180)
        k.beam("timber", (*a, foot + hh), (*b, foot + hh), 0.075)
        for s in (-1, 1):
            for rr in (0.34, 0.60):
                px, py = on(x, y, rr, turn + (0 if s > 0 else 180))
                k.box(PALE_OAK, px, py, foot + hh - 0.20, 0.12, 0.035, 0.40, rot=(0, 0, math.radians(turn + 30)))
    # Frame and gears over it
    for s in (-1, 1):
        k.box(COBALT, x + s * 0.90, y + 0.30, z + 1.05, 0.13, 0.15, 2.10)
        k.beam(COBALT, (x + s * 0.84, y + 0.30, z + 1.62), (x + s * 0.46, y + 0.30, z + 1.98), 0.08)
    k.box(COBALT, x, y + 0.30, z + 2.06, 2.00, 0.18, 0.14)
    k.box("iron", x, y + 0.13, z + 2.02, 0.20, 0.42, 0.10)
    k.gear("iron", x, y, z + 1.86, 0.36, t=0.09, teeth=22, spokes=6, axis="Z")
    k.gear("brass", x + 0.37, y - 0.02, z + 2.10, 0.20, t=0.08, teeth=14, spokes=5, axis="X")
    k.cyl("iron", x + 0.80, y, z + 2.10, 0.035, 0.035, 0.90, segs=10, axis="X")
    k.cyl("timber", x + 1.16, y, z + 2.10, 0.20, 0.20, 0.10, segs=18, axis="X")
    # A lad throws clay in
    k.box("timber", x - 1.14, y - 0.30, z + 0.19, 0.50, 0.50, 0.38)
    k.worker(x - 1.14, y - 0.28, z + 0.38, face=12, pose="reach", coat="weld", hat="cap", apron="linen")
    lump(k, x - 0.84, y - 0.22, z + 1.68, 0.24, 0.20, 0.17, 0.2)
    lump(k, x - 0.36, y - 0.20, z + 1.30, 0.16, 0.14, 0.12, 0.7)
    heap(k, CLAY, x - 0.94, y - 0.86, z, 0.25, 0.20, n=14, grain=0.075)


def _filter_press(k: PotteryKit, x, y, z) -> None:
    """A long row of cloth-lined frames squeezed together by a screw; the water drips out and the clay stays in."""
    x0, x1, mid = x - 0.94, x + 0.92, z + 0.92
    for px, w in ((x0, 0.14), (x1 - 0.20, 0.16)):
        k.prism("iron", [(px - w, z), (px + w, z), (px + w * 0.55, z + 0.36), (px - w * 0.55, z + 0.36)], y - 0.40, y + 0.40)
        k.box("iron", px, y, mid, w, 0.94, 1.10, bevel=0.02)
    for s in (-1, 1):
        k.cyl("lead", (x0 + x1) / 2 - 0.08, y + s * 0.49, mid + 0.08, 0.040, 0.040, x1 - x0, segs=10, axis="X")
    n = 13
    step = 1.18 / n
    for i in range(n):
        px = x0 + 0.17 + step * (i + 0.5)
        k.box("timber" if i % 2 else PALE_OAK, px, y, mid, step * 0.62, 0.84, 0.96, bevel=0.008)
        k.box("linen", px + step * 0.42, y, mid + 0.01, step * 0.30, 0.90, 1.03)
        for s in (-1, 1):
            k.box("iron", px, y + s * 0.47, mid + 0.14, step * 0.45, 0.14, 0.06)
    # Follower, screw and capstan
    fx = x0 + 0.17 + 1.18 + 0.05
    k.box("iron", fx, y, mid, 0.09, 0.88, 1.00, bevel=0.02)
    k.cyl("lead", (fx + x1 + 0.25) / 2, y, mid, 0.060, 0.060, x1 + 0.25 - fx, segs=12, axis="X")
    for i in range(7):
        k.cyl("iron", fx + 0.10 + i * 0.042, y, mid, 0.072, 0.072, 0.016, segs=12, axis="X")
    k.wheel("crimson", x1 + 0.18, y - 0.04, mid, 0.44, t=0.06, spokes=6, axis="X")
    k.cyl("brass", x1 + 0.22, y - 0.04, mid, 0.09, 0.07, 0.12, segs=12, axis="X")
    # Trough with the water that has come out
    k.box("lead", x - 0.16, y - 0.10, z + 0.20, 1.34, 0.72, 0.05)
    for dy in (-0.45, 0.25):
        k.box("lead", x - 0.16, y + dy, z + 0.27, 1.34, 0.04, 0.16)
    k.box("water", x - 0.16, y - 0.10, z + 0.26, 1.28, 0.64, 0.03)
    for i in range(9):
        k.cyl("water", x0 + 0.24 + i * 0.13, y - 0.40, z + 0.36 - 0.02 * (i % 3), 0.013, 0.020, 0.09, segs=6)
    # Slip comes in by a pipe with a gauge
    k.tube("copper", [(x0 - 0.06, y, mid + 0.30), (x0 - 0.22, y, mid + 0.30), (x0 - 0.22, y + 0.30, mid + 0.30), (x0 - 0.22, y + 0.30, z + 2.30), (x - 2.0, y + 0.30, z + 2.30)], 0.050, segs=12)
    k.cyl("brass", x0 - 0.06, y, mid + 0.30, 0.085, 0.085, 0.08, segs=12, axis="X")
    k.cyl("brass", x0 + 0.02, y, mid + 0.62, 0.022, 0.022, 0.16, segs=8)
    k.gauge(x0 + 0.02, y - 0.02, mid + 0.80, r=0.13)
    # Cakes of pressed clay, rolled up, on a barrow
    for i, (dx, dz) in enumerate(((-0.17, 0.0), (0.17, 0.0), (0.0, 0.17))):
        k.cyl(CLAY, x + 0.10 + dx, y - 0.82, z + 0.20 + dz, 0.10, 0.10, 0.42, segs=12, axis="Y")
    k.box("timber", x + 0.10, y - 0.82, z + 0.075, 0.72, 0.46, 0.05)
    for s in (-1, 1):
        k.cyl("iron", x + 0.10 + s * 0.24, y - 1.02, z + 0.05, 0.05, 0.05, 0.05, segs=10, axis="Y")


def _pug_mill(k: PotteryKit, x, y, z) -> None:
    """Iron barrel with knives on a shaft, cut open. Lumps go in at the top, a smooth bar comes out at the foot."""
    foot, h = z + 0.52, 1.30
    a0, a1 = -40, 220
    for s in (-1, 1):
        for dy in (-0.30, 0.30):
            k.box("timber", x + s * 0.36, y + dy, z + 0.22, 0.14, 0.14, 0.44)
    k.box("timber", x, y, z + 0.47, 1.06, 0.92, 0.10, bevel=0.01)
    prof = lambda t: 0.40 + 0.14 * t
    k.sweep(COBALT, x, y, foot, [(prof(0) - 0.05, 0), (prof(0), 0), (prof(1), h), (prof(1) - 0.05, h)], a0, a1, segs=26)
    for f in (0.03, 0.36, 0.69, 0.97):
        k.sweep("brass", x, y, foot + h * f, [(prof(f), -0.03), (prof(f) + 0.028, -0.03), (prof(f) + 0.028, 0.03), (prof(f), 0.03)], a0, a1, segs=26)
    k.cyl(COBALT, x, y, foot + 0.02, prof(0), prof(0), 0.04, segs=26)
    # Clay inside, and the knives in it
    k.lathe(CLAY, x, y, foot + 0.04, [(0.34, 0), (0.36, 0.24), (0.37, 0.40), (0.30, 0.47), (0.14, 0.52), (0.05, 0.53)], segs=22)
    k.cyl("lead", x, y, foot + 0.95, 0.050, 0.050, 1.90, segs=12)
    for i in range(5):
        d, hh = 205 + i * 42, foot + 0.50 + i * 0.17
        for turn in (0, 180):
            px, py = on(x, y, 0.22, d + turn)
            k.box("lead", px, py, hh, 0.46, 0.10, 0.035, rot=(math.radians(24), 0, math.radians(d + turn)))
    # Hopper, bevel gears and the shaft from the wall
    k.sweep("iron", x, y, foot + h, [(0.50, 0), (0.54, 0), (0.70, 0.20), (0.66, 0.20)], a0, a1, segs=26)
    k.gear("iron", x, y, foot + 1.72, 0.32, t=0.09, teeth=20, spokes=5, axis="Z")
    k.gear("brass", x + 0.33, y, foot + 1.93, 0.18, t=0.08, teeth=12, spokes=5, axis="X")
    k.cyl("iron", x + 0.66, y, foot + 1.93, 0.035, 0.035, 0.66, segs=10, axis="X")
    k.wheel("timber", x + 0.96, y, foot + 1.93, 0.25, t=0.10, spokes=6, axis="X")
    for s in (-1, 1):
        k.beam("umber", (x + 0.96, y + s * 0.24, foot + 1.93), (x + 0.96, y + 0.10 + s * 0.20, z + 3.02), 0.08, 0.018)
    # The bar of clay on its rollers, cut into bricks by a wire
    my = y - 0.52
    k.box("iron", x + 0.34, my + 0.06, foot + 0.19, 0.34, 0.30, 0.34, bevel=0.015)
    k.box("timber", x + 0.94, my, z + 0.49, 1.00, 0.36, 0.06)
    for dx in (0.56, 1.34):
        k.box("timber", x + dx, my, z + 0.23, 0.08, 0.30, 0.46)
    for i in range(6):
        k.cyl("lead", x + 0.56 + i * 0.155, my, z + 0.55, 0.030, 0.030, 0.34, segs=8, axis="Y")
    k.box(CLAY, x + 0.72, my, z + 0.70, 0.46, 0.23, 0.22, bevel=0.012)
    for i, t in enumerate((0.05, -0.06)):
        lump(k, x + 1.08 + i * 0.22, my, z + 0.59, 0.17, 0.23, 0.22, t)
    k.beam("iron", (x + 0.96, my - 0.19, z + 0.56), (x + 0.96, my - 0.19, z + 1.00), 0.022)
    k.beam("iron", (x + 0.96, my + 0.19, z + 0.56), (x + 0.96, my + 0.19, z + 1.00), 0.022)
    k.beam("brass", (x + 0.96, my - 0.19, z + 1.00), (x + 0.96, my + 0.19, z + 1.00), 0.022)
    # Feeder on steps
    for i in range(2):
        k.box("timber", x - 0.86, y - 0.30 + i * 0.16, z + 0.14 + i * 0.28, 0.48, 0.46 - i * 0.14, 0.28)
    k.worker(x - 0.86, y - 0.16, z + 0.56, face=10, pose="reach", coat="madder", hat="cap", apron="linen")
    lump(k, x - 0.56, y - 0.14, z + 1.86, 0.22, 0.18, 0.16, 0.15)


def _throwing_wheel(k: PotteryKit, x, y, z) -> None:
    """The thrower draws up a great vase while a girl turns the big wheel that drives the small one by a rope."""
    bx, by = x + 0.62, y + 0.10
    k.box("timber", bx, by + 0.28, z + 0.06, 0.90, 0.14, 0.12)
    for s in (-1, 1):
        k.box("timber", bx + s * 0.40, by + 0.28, z + 0.72, 0.10, 0.12, 1.44)
        k.beam("timber", (bx + s * 0.40, by - 0.36, z + 0.05), (bx + s * 0.40, by + 0.26, z + 0.90), 0.07)
    k.wheel(COBALT, bx, by + 0.02, z + 0.84, 0.70, t=0.10, spokes=8)
    k.ring("rope", bx, by + 0.02, z + 0.84, 0.715, 0.022, segs=30)
    k.cyl("brass", bx, by - 0.08, z + 0.84, 0.095, 0.095, 0.14, segs=14, axis="Y")
    k.beam("iron", (bx, by - 0.16, z + 0.84), (bx + 0.24, by - 0.16, z + 1.06), 0.045)
    k.cyl("timber", bx + 0.24, by - 0.24, z + 1.06, 0.030, 0.030, 0.18, segs=8, axis="Y")
    k.worker(bx + 0.62, by - 0.30, z, face=168, pose="work", coat="plum", skirt=True, hat="bonnet", apron="cream")
    # The wheel of the thrower, in its tray
    wx, wy, head = x - 0.52, y - 0.16, z + 0.62
    k.box(PLANK, wx, wy, head - 0.10, 0.94, 0.72, 0.06)
    for dy in (-0.36, 0.36):
        k.box(PLANK, wx, wy + dy, head - 0.02, 0.98, 0.05, 0.20)
    for dx in (-0.48, 0.48):
        k.box(PLANK, wx + dx, wy, head - 0.02, 0.05, 0.72, 0.20)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("timber", wx + sx * 0.42, wy + sy * 0.30, z + 0.26, 0.09, 0.09, 0.52)
    k.cyl("iron", wx, wy, z + 0.36, 0.035, 0.035, 0.60, segs=10)
    k.cyl("timber", wx, wy, z + 0.30, 0.13, 0.13, 0.08, segs=16)
    k.cyl("lead", wx, wy, head + 0.03, 0.27, 0.27, 0.05, segs=24)
    for s in (-1, 1):  # the rope to it
        k.beam("rope", (wx, wy + s * 0.13, z + 0.30), (bx - 0.10, by + 0.02, z + 0.84 + s * 0.69), 0.022)
    vase(k, wx, wy, head + 0.055, h=0.86, mat=CLAY, wide=0.36)
    for f, r in ((0.40, 0.245), (0.50, 0.245), (0.60, 0.225)):
        k.cyl(SLIP, wx, wy, head + 0.055 + 0.86 * f, r, r, 0.012, segs=22)
    k.worker(wx - 0.68, wy + 0.02, z + 0.16, face=0, pose="work", coat="teal", hat="none", apron="linen")
    k.box("timber", wx - 0.68, wy + 0.02, z + 0.08, 0.36, 0.40, 0.16)
    k.bucket(wx + 0.28, wy - 0.56, z, s=1.0, fill=SLIP)
    # What is done stands on shelves above
    for i, (hh, n) in enumerate(((1.92, 8), (2.36, 7))):
        top = shelf(k, x - 0.10, 1.86, z + hh, 2.00)
        for j in range(n):
            px = x - 0.96 + (j + 0.5) * 1.72 / n
            if i == 0:
                cup(k, px, 1.80, top, 1.25, CLAY if j % 3 else BISCUIT)
            else:
                vase(k, px, 1.80, top, 0.34, CLAY if j % 2 else BISCUIT, 0.46)


# ---- the front row ------------------------------------------------------------------------------------------------
def _wedging_bench(k: PotteryKit, x, y, z) -> None:
    """Clay is cut with a wire and slammed down on a slab until no air is left in it."""
    top = z + 0.56
    for s in (-1, 1):
        k.box("redbrick", x + s * 0.56, y, z + 0.20, 0.30, 0.56, 0.40)
    k.box("limestone", x, y, z + 0.48, 1.62, 0.70, 0.16, bevel=0.015)
    lump(k, x - 0.02, y - 0.04, top, 0.42, 0.34, 0.20, 0.08)
    for dx, dy in ((-0.27, -0.10), (0.26, -0.15), (0.24, 0.12), (-0.25, 0.14)):  # what flies off
        k.ball(CLAY, x + dx, y + dy, top + 0.06, 0.035, detail=1, smooth=False)
    # Post with the cutting wire
    k.box("timber", x + 0.72, y + 0.20, top + 0.28, 0.07, 0.07, 0.56)
    k.beam("iron", (x + 0.72, y + 0.20, top + 0.53), (x + 0.44, y - 0.28, top + 0.01), 0.016)
    lump(k, x + 0.55, y + 0.02, top, 0.20, 0.24, 0.20, -0.2)
    # The wedger with a lump over his head
    k.worker(x - 0.44, y + 0.50, z, face=300, pose="reach", coat="indigo", hat="cap", apron="cream")
    lump(k, x - 0.33, y + 0.28, z + 1.34, 0.38, 0.28, 0.19, 0.5)
    # Clay as it comes from the pit, and wedged bricks under a wet cloth
    heap(k, CLAY, x - 1.06, y - 0.20, z, 0.28, 0.30, n=20, grain=0.085)
    k.box("timber", x + 0.02, y - 0.60, z + 0.04, 0.94, 0.34, 0.06)
    for i in range(4):
        lump(k, x - 0.33 + i * 0.235, y - 0.60, z + 0.07, 0.20, 0.25, 0.16, 0.04 * (-1) ** i)
    k.beam("timber", (x - 1.02, y - 0.52, z + 0.02), (x - 0.84, y + 0.10, z + 1.02), 0.04)
    k.box("lead", x - 1.03, y - 0.54, z + 0.05, 0.20, 0.04, 0.24, rot=(0.25, 0, 0.2))


def _jigger(k: PotteryKit, x, y, z) -> None:
    """A bat of clay is pressed on a turning mould by an iron profile on an arm, and it is a plate."""
    top = table(k, x, y, z, 1.10, d=0.62, h=0.52)
    px = x - 0.10
    k.cyl("iron", px, y, z + 0.27, 0.035, 0.035, 0.50, segs=10)
    k.wheel("iron", px, y, z + 0.15, 0.30, t=0.06, spokes=5, axis="Z")
    k.cyl("lead", px, y, top + 0.05, 0.17, 0.20, 0.10, segs=20)
    k.lathe(PLASTER_MOULD, px, y, top + 0.10, [(0.27, 0), (0.29, 0.07), (0.20, 0.13), (0.02, 0.15)], segs=24)
    k.lathe(CLAY, px, y, top + 0.155, [(0.29, 0), (0.295, 0.025), (0.21, 0.09), (0.15, 0.10), (0.145, 0.13), (0.02, 0.12)], segs=24)
    # Arm with its profile and weight
    hx = x + 0.44
    k.box(COBALT, hx, y + 0.06, top + 0.28, 0.11, 0.13, 0.56, bevel=0.01)
    k.cyl("brass", hx, y - 0.03, top + 0.50, 0.055, 0.055, 0.10, segs=12, axis="Y")
    k.beam("iron", (hx + 0.34, y, top + 0.66), (px - 0.36, y, top + 0.38), 0.06)
    k.ball("iron", hx + 0.34, y, top + 0.66, 0.085)
    k.prism("lead", [(px - 0.20, top + 0.31), (px + 0.01, top + 0.31), (px + 0.01, top + 0.46), (px - 0.20, top + 0.40)], y - 0.015, y + 0.015)
    k.ball("timber", px - 0.40, y, top + 0.37, 0.045, detail=1)
    k.worker(x - 0.80, y + 0.10, z, face=355, pose="work", coat="moss", hat="cap", apron="cream")
    # Plates on their moulds on a board on the floor, and the runner with more of them
    board(k, x + 0.10, y - 0.62, z + 0.08, 1.16, 0.34)
    for dx in (-0.42, 0.62):
        k.box("timber", x + dx, y - 0.62, z + 0.04, 0.08, 0.30, 0.08)
    for i in range(3):
        plates(k, x - 0.28 + i * 0.38, y - 0.62, z + 0.116, (3, 4, 2)[i], 0.16, BISCUIT if i == 1 else CLAY)
    k.worker(x + 0.98, y - 0.10, z, face=300, pose="work", coat="rose", legs="umber", hat="cap", s=0.82)
    plates(k, x + 1.12, y - 0.36, z + 0.72, 4, 0.17, CLAY)


def _slip_moulds(k: PotteryKit, x, y, z) -> None:
    """Slip is poured into moulds of plaster. One is open, and a teapot stands in it."""
    top = table(k, x, y, z, 1.66, d=0.66, h=0.52)
    k.box("lead", x, y - 0.02, top + 0.012, 1.50, 0.54, 0.024)
    # Closed moulds held by cord
    for dx, w, hh in ((-0.64, 0.24, 0.30), (-0.34, 0.26, 0.36)):
        for s in (-1, 1):
            k.box(PLASTER_MOULD, x + dx + s * (w / 4 + 0.004), y, top + 0.024 + hh / 2, w / 2, 0.30, hh, bevel=0.012)
        for f in (0.28, 0.72):
            k.box("rope", x + dx, y, top + 0.024 + hh * f, w + 0.022, 0.322, 0.026)
        k.cyl(SLIP, x + dx, y, top + 0.024 + hh + 0.004, 0.060, 0.060, 0.012, segs=12)
    # The open one: its hollow halves to left and right of what was cast
    for s in (-1, 1):
        k.box(PLASTER_MOULD, x + 0.26 + s * 0.38, y + 0.04, top + 0.21, 0.12, 0.34, 0.37, bevel=0.012, rot=(0, 0, math.radians(-s * 24)))
        k.ball(SLIP, x + 0.26 + s * 0.322, y - 0.005, top + 0.20, 0.13, sx=0.18)
    teapot(k, x + 0.28, y - 0.02, top + 0.024, 1.02, CLAY, side=1)
    # The caster pours from a jug
    k.worker(x - 0.78, y + 0.44, z, face=322, pose="work", coat="weld", hat="cap", apron="linen")
    jug(k, x - 0.42, y + 0.10, z + 1.02, 0.85, COBALT, side=-1)
    k.beam(SLIP, (x - 0.32, y + 0.08, z + 1.26), (x - 0.34, y, top + 0.40), 0.030)
    k.worker(x + 0.72, y + 0.46, z, face=245, pose="work", coat="plum", skirt=True, hat="bonnet", apron="cream")
    # Tub of slip, and what was cast before
    k.vat(x - 0.66, y - 0.56, z, r=0.25, h=0.30, body="oak", fill=SLIP)
    board(k, x + 0.34, y - 0.60, z + 0.06, 1.02, 0.28)
    for i in range(3):
        teapot(k, x + 0.02 + i * 0.34, y - 0.60, z + 0.096, 0.62, BISCUIT if i == 1 else CLAY, side=1)


def _handle_bench(k: PotteryKit, x, y, z) -> None:
    """Two ears are stuck on every cup. On the bench stands the biggest of the day."""
    top = table(k, x, y, z, 1.70, d=0.66, h=0.54)
    cup(k, x - 0.02, y + 0.02, top, 3.1, CLAY, ears=())
    for s in (-1, 1):
        k.tube(CLAY, [(x - 0.02 + s * (0.20 + 0.17 * math.sin(math.pi * i / 8)), y + 0.02, top + 0.31 + 0.145 * math.cos(math.pi * i / 8)) for i in range(9)], 0.036, segs=8, joints=False)
    k.cyl(COBALT, x - 0.02, y + 0.02, top + 0.017, 0.20, 0.20, 0.034, segs=18)
    # Women who hold them on while they set
    k.worker(x - 0.60, y + 0.44, z, face=325, pose="work", coat="madder", skirt=True, hat="bonnet", apron="cream")
    k.worker(x + 0.60, y + 0.44, z, face=215, pose="work", coat="teal", skirt=True, hat="bonnet", apron="cream")
    # Ears in a row, ready to be stuck on, and a pot of slip for glue
    for i in range(5):
        k.tube(CLAY, [(x + 0.40 + i * 0.085 + 0.03 * math.sin(math.pi * j / 5), y - 0.20, top + 0.08 + 0.06 * math.cos(math.pi * j / 5)) for j in range(6)], 0.014, segs=6, joints=False)
    k.cyl(GLAZE, x - 0.62, y - 0.16, top + 0.06, 0.07, 0.085, 0.12, segs=12)
    k.cyl(SLIP, x - 0.62, y - 0.16, top + 0.123, 0.07, 0.07, 0.010, segs=12)
    k.beam("timber", (x - 0.62, y - 0.16, top + 0.10), (x - 0.50, y - 0.18, top + 0.30), 0.022)
    # Done: cups on boards on the lower shelf and before the bench
    for dx in (-0.48, 0.48):
        k.box("timber", x + dx, y - 0.58, z + 0.05, 0.08, 0.26, 0.10)
    board_of_cups(k, x, y - 0.58, z + 0.10, 5, CLAY, 1.15, ears=(-1, 1), deep=0.26)
    stool(k, x + 1.06, y - 0.30, z, h=0.34)
    cup(k, x + 1.06, y - 0.30, z + 0.34, 1.3, BISCUIT, ears=(-1, 1))


def build(k: PotteryKit, z: float) -> None:
    back, front = coords.ROW_BACK_Y, coords.ROW_FRONT_Y
    for make, x in zip((_blunger, _filter_press, _pug_mill, _throwing_wheel), coords.STATION_XS):
        make(k, x, back, z)
    for make, x in zip((_wedging_bench, _jigger, _slip_moulds, _handle_bench), coords.STATION_XS):
        make(k, x, front, z)
