"""The ovens of the Loving Cup Pottery: ware is dried, fired, dipped in glaze and fired again.

Back row: Drying Stove, Biscuit Oven, Glost Oven, Saggar Bungs. Front row: Saggar Bench, Glaze Tub, Heat Gauge, Coal Tram.
"""

from __future__ import annotations

import math

import coords
from district_cutaways import _arch_kit as ak
from district_cutaways._ch14_ware import (BISCUIT, CLAY, COBALT, GLAZE, KILN, PALE_OAK, PLANK, SAGGAR, PotteryKit, board, bung, cup, fire_mouth, flame, jug, on, open_saggar, plates, saggar,
                                          stool, table, teapot, vase)

OVEN = ((1.00, 0.0), (1.03, 0.50), (1.00, 1.10), (0.86, 1.66), (0.62, 2.16), (0.44, 2.60), (0.40, 3.02))  # radius and height of its outside


def _drying_stove(k: PotteryKit, x, y, z) -> None:
    """Round shelves that turn on a post in a warm niche, over an iron stove."""
    k.sweep("redbrick", x, y, z, [(0.90, 0), (1.04, 0), (1.04, 2.46), (0.90, 2.46)], -8, 188, segs=22)
    k.sweep("limestone", x, y, z + 2.46, [(0.86, 0), (1.10, 0), (1.10, 0.09), (0.86, 0.09)], -8, 188, segs=22)
    for d in (-8, 188):
        px, py = on(x, y, 0.97, d)
        k.box("limestone", px, py, z + 1.23, 0.18, 0.12, 2.46)
    # Stove
    k.cyl("iron", x, y - 0.06, z + 0.07, 0.56, 0.52, 0.14, segs=22)
    k.lathe("iron", x, y - 0.06, z + 0.14, [(0.46, 0), (0.50, 0.10), (0.50, 0.40), (0.40, 0.50), (0.10, 0.54)], segs=22)
    fire_mouth(k, x, y - 0.56, z + 0.16, w=0.34, h=0.32, watts=9)
    k.cyl("brass", x, y - 0.06, z + 0.58, 0.515, 0.515, 0.04, segs=22)
    # Post and shelves, each with other ware
    k.cyl("timber", x, y, z + 1.50, 0.060, 0.060, 1.90, segs=12)
    for i, hh in enumerate((0.78, 1.22, 1.66, 2.10)):
        k.cyl(PLANK, x, y, z + hh, 0.80, 0.80, 0.045, segs=28)
        k.cyl("iron", x, y, z + hh - 0.006, 0.812, 0.812, 0.022, segs=28)
        for j in range(7):
            px, py = on(x, y, 0.64, 192 + j * 26)
            if i == 0:
                jug(k, px, py, z + hh + 0.022, 0.86, CLAY if j % 2 else BISCUIT, side=1 if j > 2 else -1)
            elif i == 1:
                cup(k, px, py, z + hh + 0.022, 1.35, BISCUIT if j % 3 else CLAY, ears=(-1, 1))
            elif i == 2:
                if j % 2:
                    vase(k, px, py, z + hh + 0.022, 0.30, CLAY, 0.5)
                else:
                    teapot(k, px, py, z + hh + 0.022, 0.72, BISCUIT, side=1 if j > 2 else -1)
            else:
                plates(k, px, py, z + hh + 0.022, 3 + j % 3, 0.15, BISCUIT)
    for d in range(0, 360, 45):  # handles to turn it by
        px, py = on(x, y, 0.84, d + 12)
        k.ball("brass", px, py, z + 1.22, 0.028, detail=1)
    k.worker(x - 1.18, y - 0.56, z, face=24, pose="work", coat="plum", skirt=True, hat="bonnet", apron="cream")


def _hovel(k: PotteryKit, x, y, z) -> None:
    """Firebox built against an oven, its front at `y`."""
    k.box(KILN, x, y + 0.20, z + 0.32, 0.56, 0.44, 0.64)
    k.box("limestone", x, y + 0.19, z + 0.67, 0.62, 0.48, 0.07, bevel=0.01)
    fire_mouth(k, x, y, z + 0.02, w=0.36, h=0.50)


def _bands(k: PotteryKit, x, y, z, heights, a0, a1) -> None:
    for h in heights:
        for (ra, ha), (rb, hb) in zip(OVEN, OVEN[1:]):
            if ha <= h <= hb:
                r = ra + (rb - ra) * (h - ha) / (hb - ha)
                k.sweep("iron", x, y, z + h, [(r - 0.02, -0.03), (r + 0.026, -0.03), (r + 0.026, 0.03), (r - 0.02, 0.03)], a0, a1, segs=28)
                break


def _biscuit_oven(k: PotteryKit, x, y, z) -> None:
    """Bottle oven with its front cut away: bungs of saggars to the crown, and fire drawn up between them."""
    a0, a1 = -42, 222
    inner = [(max(0.18, r - 0.17), h) for r, h in OVEN]
    k.sweep(KILN, x, y, z, [*OVEN, *inner[::-1]], a0, a1, segs=30)
    for d in (a0, a1):  # the cut shows where the walls are double
        c = [(x + r * math.cos(math.radians(d)), y + r * math.sin(math.radians(d)) - 0.012, z + h) for r, h in [(r - 0.085, h) for r, h in OVEN]]
        for p, q in zip(c, c[1:]):
            k.beam("cherry", p, q, 0.045, 0.02)
    _bands(k, x, y, z, (0.34, 0.98, 1.62, 2.30), a0, a1)
    k.cyl("limestone", x, y, z + 0.05, 1.08, 1.06, 0.10, segs=30)
    k.cyl("cherry", x, y, z + 0.106, 0.80, 0.80, 0.014, segs=28)
    # Bungs, the tallest in the middle
    for dx, dy, n, r in ((-0.46, 0.26, 6, 0.19), (0.46, 0.26, 6, 0.19), (0.0, 0.42, 8, 0.19), (-0.40, -0.18, 5, 0.19), (0.40, -0.18, 5, 0.19)):
        bung(k, x + dx, y + dy, z + 0.11, n, r=r, h=0.20)
    top = bung(k, x, y - 0.06, z + 0.11, 5, r=0.20, h=0.20)
    open_saggar(k, x, y - 0.06, top, r=0.22, h=0.24)
    for dx, dy, w, hh in ((-0.21, -0.30, 0.14, 0.80), (0.20, -0.30, 0.15, 0.94), (-0.62, 0.02, 0.16, 1.10), (0.63, 0.02, 0.16, 1.02)):
        flame(k, "hot", x + dx, y + dy, z + 0.11, w, hh, 0.03 * (1 if dx < 0 else -1))
        flame(k, "whitehot", x + dx, y + dy - 0.03, z + 0.11, w * 0.5, hh * 0.55)
    k.light(x, y - 0.55, z + 0.9, 24, r=0.3)
    for s in (-1, 1):
        _hovel(k, x + s * 0.92, y - 0.98, z)
    k.worker(x - 1.34, y - 0.62, z, face=340, pose="work", coat="madder", legs="umber", hat="cap", apron="tan")
    k.beam("iron", (x - 1.06, y - 0.72, z + 0.84), (x - 0.90, y - 1.14, z + 0.20), 0.028)


def _glost_oven(k: PotteryKit, x, y, z) -> None:
    """The second oven is closed. Its door has just been broken open, and the glaze shines inside."""
    k.lathe(KILN, x, y, z, list(OVEN), segs=30)
    k.cyl("limestone", x, y, z + 0.05, 1.08, 1.06, 0.10, segs=30)
    _bands(k, x, y, z, (1.62, 2.02, 2.50), 0, 360)
    _bands(k, x, y, z, (0.34, 0.98), -60, 240)
    front = y - 1.03
    arc = [(x + math.cos(math.pi * i / 12) * 0.32, z + 0.96 + math.sin(math.pi * i / 12) * 0.32) for i in range(13)]
    k.prism("hot", [(x - 0.32, z + 0.10), (x + 0.32, z + 0.10), *arc], front - 0.02, front + 0.20)
    ak.add_arch_ring(k.bm("limestone"), x, front - 0.04, z + 0.96, 0.32, 0.32, 0.10, 0.14, segs=11)
    for s in (-1, 1):
        k.box("limestone", x + s * 0.37, front - 0.04, z + 0.53, 0.10, 0.14, 0.86)
    for i, mat in enumerate((GLAZE, COBALT, GLAZE)):  # shelves of white ware before the glow
        k.box(SAGGAR, x, front - 0.06, z + 0.16 + i * 0.33, 0.62, 0.10, 0.035)
        for dx in (-0.19, 0.0, 0.19):
            cup(k, x + dx, front - 0.07, z + 0.18 + i * 0.33, 1.05, mat if dx else GLAZE, ears=())
    k.light(x, front - 0.5, z + 0.8, 22, r=0.25)
    # Bricks of the door on the floor
    for dx, dy, t in ((-0.40, -0.34, 0.2), (-0.20, -0.42, -0.5), (-0.32, -0.38, 0.9)):
        k.box("redbrick", x + dx, front + dy, z + (0.15 if t == 0.9 else 0.05), 0.20, 0.10, 0.09, rot=(0, 0, t))
    _hovel(k, x - 0.92, y - 0.98, z)
    # Two who carry the ware out
    k.worker(x + 0.66, front - 0.06, z, face=160, pose="work", coat="teal", hat="cap", apron="linen")
    saggar(k, x + 0.40, front - 0.24, z + 0.76, 0.16, 0.16)
    k.worker(x + 1.16, y - 0.30, z, face=330, pose="carry", coat="indigo", legs="umber", hat="cap")


def _saggar_bungs(k: PotteryKit, x, y, z) -> None:
    """Saggars stacked as high as the joists, and the man on the ladder who puts up one more."""
    for dx, dy, n, r in ((-0.10, 0.56, 12, 0.24), (0.44, 0.60, 13, 0.24), (1.00, 0.54, 11, 0.24), (0.10, 0.08, 9, 0.25), (0.66, 0.08, 10, 0.25), (1.18, 0.02, 7, 0.24), (0.38, -0.42, 4, 0.25), (0.92, -0.44, 5, 0.25)):
        bung(k, x + dx, y + dy, z, n, r=r, h=0.205)
    foot, head = (x - 0.78, y - 0.34, z), (x - 0.34, y + 0.10, z + 2.20)
    k.ladder(foot, head, w=0.34, rungs=10)
    k.worker(x - 0.62, y - 0.30, z + 0.74, face=35, pose="reach", coat="weld", legs="umber", hat="none", apron="tan")
    saggar(k, x - 0.38, y - 0.14, z + 2.06, 0.20, 0.18)
    open_saggar(k, x + 0.38, y - 0.42, z + 0.82, r=0.25, h=0.25, mat=CLAY)


# ---- the front row ------------------------------------------------------------------------------------------------
def _saggar_bench(k: PotteryKit, x, y, z) -> None:
    """The bottom knocker beats fireclay flat in an iron ring, and bends the side of a saggar round a drum."""
    top = table(k, x, y, z, 1.66, d=0.70, h=0.50)
    # Ring with the bottom in it
    k.cyl(SAGGAR, x - 0.38, y - 0.02, top + 0.025, 0.27, 0.27, 0.05, segs=24)
    k.ring("iron", x - 0.38, y - 0.02, top + 0.035, 0.285, 0.032, axis="Z", segs=24)
    # The mawl comes down
    k.worker(x - 0.62, y + 0.52, z, face=298, pose="reach", coat="indigo", hat="cap", apron="tan")
    k.beam("timber", (x - 0.52, y + 0.30, z + 1.36), (x - 0.38, y + 0.06, z + 1.16), 0.045)
    k.cyl(PALE_OAK, x - 0.36, y + 0.02, z + 1.04, 0.17, 0.17, 0.20, segs=16)
    k.cyl("iron", x - 0.36, y + 0.02, z + 0.97, 0.176, 0.176, 0.03, segs=16)
    # Drum with a strip of clay round it
    dx = x + 0.42
    k.cyl(PALE_OAK, dx, y, top + 0.19, 0.20, 0.20, 0.38, segs=20)
    k.sweep(SAGGAR, dx, y, top + 0.01, [(0.205, 0), (0.245, 0), (0.245, 0.24), (0.205, 0.24)], 150, 440, segs=24)
    k.box(SAGGAR, dx + 0.34, y - 0.19, top + 0.13, 0.28, 0.035, 0.24, rot=(0, 0, 0.25))
    k.cyl("iron", dx, y, top + 0.42, 0.035, 0.035, 0.10, segs=10)
    k.beam("timber", (dx - 0.16, y, top + 0.46), (dx + 0.16, y, top + 0.46), 0.045)
    # Made already, still wet
    for px, n in ((-0.84, 2), (0.10, 1), (0.64, 2)):
        for i in range(n):
            k.cyl(CLAY, x + px, y - 0.64, z + 0.10 + i * 0.20, 0.205, 0.210, 0.185, segs=18)
            k.cyl(CLAY, x + px, y - 0.64, z + 0.175 + i * 0.20, 0.225, 0.225, 0.034, segs=18)
    k.worker(x + 0.94, y + 0.30, z, face=205, pose="work", coat="moss", legs="umber", hat="cap", apron="linen")


def _glaze_tub(k: PotteryKit, x, y, z) -> None:
    """The dipper draws a plate through the glaze with a turn of the wrist. It dries on pegs beside him."""
    tx, ty, r, h = x - 0.34, y - 0.08, 0.62, 0.56
    k.cyl("timber", tx, ty, z + h / 2, r * 0.95, r, h, segs=26)
    for f in (0.14, 0.52, 0.88):
        k.cyl("brass" if f == 0.52 else "iron", tx, ty, z + h * f, r * (0.95 + 0.05 * f) + 0.012, r * (0.95 + 0.05 * f) + 0.014, 0.045, segs=26)
    k.cyl(GLAZE, tx, ty, z + h + 0.005, r * 0.91, r * 0.91, 0.02, segs=26)
    for rr in (0.18, 0.30):
        k.ring("#8FB2BC", tx + 0.08, ty - 0.04, z + h + 0.016, rr, 0.008, axis="Z", segs=20)
    k.beam(PALE_OAK, (tx - 0.44, ty - 0.20, z + h + 0.03), (tx - 0.16, ty + 0.10, z + h + 0.52), 0.035)
    # A plate half in the glaze, held by its rim
    k.cyl(GLAZE, tx + 0.08, ty - 0.04, z + h + 0.15, 0.22, 0.22, 0.035, segs=22, axis="Y")
    k.ring(BISCUIT, tx + 0.08, ty - 0.062, z + h + 0.15, 0.15, 0.010, segs=18)
    k.worker(tx + 0.02, ty + 0.72, z, face=272, pose="work", coat="teal", hat="cap", apron="paper")
    for dx, dz in ((-0.02, 0.0), (0.17, 0.01)):
        k.ball(GLAZE, tx + dx, ty - 0.05, z + h + 0.02, 0.035, sz=0.5, detail=1)
    # Rack with plates on edge, and drops under it
    rx = x + 0.82
    for dz in (0.34, 0.80):
        for dy in (-0.16, 0.16):
            k.box(PLANK, rx, y + dy, z + dz, 0.86, 0.045, 0.045)
    for s in (-1, 1):
        for dy in (-0.16, 0.16):
            k.box("timber", rx + s * 0.42, y + dy, z + 0.52, 0.055, 0.055, 1.04)
        k.box("timber", rx + s * 0.42, y, z + 0.06, 0.07, 0.44, 0.07)
    for row, dz in enumerate((0.34, 0.80)):
        for i in range(6):
            k.cyl(GLAZE if (i + row) % 4 else COBALT, rx - 0.32 + i * 0.13, y - 0.02, z + dz + 0.175, 0.165, 0.150, 0.030, segs=18, axis="X")
    k.box("lead", rx, y, z + 0.12, 0.72, 0.30, 0.03)
    for i in range(4):
        k.ball(GLAZE, rx - 0.24 + i * 0.16, y - 0.10, z + 0.14, 0.035, sz=0.35, detail=1)
    # Cups that wait
    board(k, x - 0.86, y - 0.66, z + 0.02, 0.66, 0.24)
    for i in range(3):
        cup(k, x - 1.06 + i * 0.21, y - 0.66, z + 0.056, 1.05, BISCUIT, ears=(1,))


def _heat_gauge(k: PotteryKit, x, y, z) -> None:
    """A dial as large as a cartwheel tells how hot the oven is. Three cones of clay tell it better: one has melted, one bows."""
    gx, gz, r = x - 0.30, z + 1.06, 0.42
    k.lathe("iron", gx, y, z, [(0.30, 0), (0.30, 0.06), (0.12, 0.14), (0.065, 0.24), (0.065, 0.62), (0.11, 0.66)], segs=18)
    k.cyl("brass", gx, y, gz, r, r, 0.14, segs=32, axis="Y")
    k.cyl("paper", gx, y - 0.075, gz, r * 0.88, r * 0.88, 0.014, segs=32, axis="Y")
    f = y - 0.086
    for i, mat in enumerate(("#8FB2BC", "weld", "hot", "cherry", "madder")):  # from warm to white heat
        a, b = math.radians(215 - i * 50), math.radians(215 - (i + 1) * 50 + 4)
        arc = [(gx + math.cos(a + (b - a) * j / 6) * q, gz + math.sin(a + (b - a) * j / 6) * q) for q, js in ((r * 0.80, range(7)), (r * 0.58, range(6, -1, -1))) for j in js]
        k.prism(mat, arc, f - 0.006, f)
    k.beam("coal", (gx - 0.05, f - 0.016, gz - 0.07), (gx + 0.19, f - 0.016, gz + 0.25), 0.030, 0.012)
    k.cyl("brass", gx, f - 0.01, gz, 0.045, 0.045, 0.035, segs=12, axis="Y")
    # Rod to the oven behind it
    k.tube("copper", [(gx, y + 0.06, gz), (gx, y + 0.30, gz), (gx - 0.34, y + 0.66, gz - 0.10), (gx - 0.34, y + 1.0, gz - 0.10)], 0.030, segs=8)
    # The cones on their stand
    cx = x + 0.48
    top = table(k, cx, y - 0.10, z, 0.74, d=0.44, h=0.46)
    k.box(SAGGAR, cx, y - 0.12, top + 0.03, 0.62, 0.16, 0.06)
    for i, mat in enumerate((BISCUIT, CLAY, COBALT)):
        px, bend = cx - 0.20 + i * 0.20, math.radians((150, 60, 0)[i])
        pts = [(px, y - 0.12, top + 0.06)]
        for j in range(6):  # each turns a little further over than the last piece of it
            a = bend * (j + 0.5) / 6
            pts.append((pts[-1][0] + 0.055 * math.sin(a), y - 0.12, pts[-1][2] + 0.055 * math.cos(a)))
        for j, (p, q) in enumerate(zip(pts, pts[1:])):
            k.beam(mat, p, q, 0.085 * (1 - j / 7.5))
    # The fireman with his book
    k.worker(x + 1.06, y + 0.12, z, face=212, pose="stand", coat="charcoal", hat="bowler", holds="paper")
    k.worker(x - 0.96, y + 0.20, z, face=335, pose="stand", coat="madder", legs="umber", hat="cap", apron="tan")
    stool(k, x - 0.90, y - 0.50, z, h=0.30)
    saggar(k, x - 0.90, y - 0.50, z + 0.30, 0.17, 0.16)


def _coal_tram(k: PotteryKit, x, y, z) -> None:
    """Fourteen tons of coal for one firing come in on rails."""
    for dy in (-0.26, 0.26):
        k.box("lead", x + 0.02, y + dy, z + 0.055, 2.70, 0.045, 0.05)
    for i in range(8):
        k.box("timber", x - 1.20 + i * 0.35, y, z + 0.018, 0.12, 0.78, 0.036)
    tx, low = x + 0.16, z + 0.30
    for dx in (-0.34, 0.34):
        for dy in (-0.27, 0.27):
            k.wheel("iron", tx + dx, y + dy, z + 0.21, 0.15, t=0.05, spokes=6)
        k.cyl("iron", tx + dx, y, z + 0.21, 0.025, 0.025, 0.56, segs=8, axis="Y")
    k.box("timber", tx, y, low, 1.16, 0.50, 0.07)
    body = [(tx - 0.46, low + 0.04), (tx + 0.46, low + 0.04), (tx + 0.66, low + 0.52), (tx - 0.66, low + 0.52)]
    k.prism(COBALT, body, y - 0.34, y + 0.34)
    k.box("iron", tx, y, low + 0.52, 1.38, 0.74, 0.05)
    for dx in (-0.42, 0.0, 0.42):
        k.beam("iron", (tx + dx * 0.85, y - 0.355, low + 0.06), (tx + dx * 1.15, y - 0.355, low + 0.50), 0.05, 0.02)
        for dz in (0.14, 0.40):
            k.ball("brass", tx + dx * (0.85 + 0.6 * dz), y - 0.372, low + dz, 0.024, detail=1)
    k.heap("coal", tx, y, low + 0.50, r=0.58, h=0.40, n=46)
    k.text("14", tx - 0.21, y - 0.362, low + 0.28, size=0.24, mat="cream")
    # Fireman with his shovel, and the boy who pushes
    k.worker(x - 0.92, y - 0.02, z, face=12, pose="work", coat="vermilion", legs="umber", hat="cap", apron="tan")
    k.beam("timber", (x - 0.74, y - 0.06, z + 0.70), (x - 0.36, y - 0.10, z + 1.08), 0.040)
    k.box("lead", x - 0.28, y - 0.10, z + 1.15, 0.24, 0.20, 0.035, rot=(0, -0.72, 0))
    for dx, dz in ((-0.30, 1.20), (-0.22, 1.24), (-0.25, 1.30)):
        k.ball("coal", x + dx, y - 0.10, z + dz, 0.060, detail=1, smooth=False)
    k.worker(x + 1.16, y + 0.04, z, face=182, pose="push", coat="weld", legs="umber", hat="cap", s=0.94)
    for dx, dy, r in ((-0.62, -0.58, 0.07), (-0.46, -0.66, 0.05), (-0.78, -0.50, 0.055), (0.52, -0.62, 0.06), (0.66, -0.56, 0.045)):
        k.ball("coal", x + dx, y + dy, z + r * 0.7, r, detail=1, smooth=False)


def build(k: PotteryKit, z: float) -> None:
    back, front = coords.ROW_BACK_Y, coords.ROW_FRONT_Y
    for make, x in zip((_drying_stove, _biscuit_oven, _glost_oven, _saggar_bungs), coords.STATION_XS):
        make(k, x, back, z)
    for make, x in zip((_saggar_bench, _glaze_tub, _heat_gauge, _coal_tram), coords.STATION_XS):
        make(k, x, front, z)
