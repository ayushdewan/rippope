"""Westminster Iron Foundry, the Thames Citadel and the elevated railway of the London atlas (`LDN_FoundryAtmos`).

  - Chapter 11, the foundry: gabled casting hall with its bay aglow, cupolas, blast furnace, gantry crane pouring in
    the yard, slag tips, coke wagons and a pair of tall stacks.
  - Chapter 12, the citadel, after St Paul's: ribbed lead dome on a colonnaded drum, stone lantern, twin west towers,
    paired columns, and a railed churchyard with plane trees and a crowd.
  - Brick viaducts with trains. They run down the carriageways of `london_coords.STREETS`, which keeps them clear of
    every landmark and terrace, and cross the Thames on two lattice bridges beyond the road bridges.

Shapes that must read go into `LDN_FoundryAtmos` and are inked. People, vehicles, railings, ropes, wheels and smoke go
into the shared `NoInk` collection, where they are coloured but not outlined. River traffic belongs to `city_base.py`.
"""

from __future__ import annotations

import math
import os
import sys
from typing import List, Tuple

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from london_coords import COLL_FOUNDRY_ATMOS, DISTRICTS, THAMES_HALF_WIDTH, get_or_create_collection, thames_y_at  # noqa: E402

WIND = (1.35, 0.25)  # steam of the engines; every plume of the plate leans east
S = 0.125            # `victorian_kit.LONDON_S`
FOUNDRY_TURN = -14.0  # degrees
STONE, TRIM, PANE = "#E6DCC6", "limestone", "#4A5058"
PREFIX = "LDN_FA_"

Point = Tuple[float, float]


def _kits(coll, plain, name, seed):
    """An inked kit and an unlined one for the same site."""
    from district_cutaways.ch11_iron_foundry import PlateKit

    return PlateKit(coll, f"{PREFIX}{name}", seed=seed), PlateKit(plain, f"{PREFIX}{name}Fine", seed=seed + 1)


def _set_down(kits, x=0.0, y=0.0, deg=0.0) -> None:
    """Finish kits that were built round the origin and move them to their plot."""
    for k in kits:
        k.finish()
        for obj in k.coll.objects:
            if obj.name.startswith(k.prefix + "_"):
                obj.location = (x, y, 0.0)
                obj.rotation_euler = (0.0, 0.0, math.radians(deg))


def _crowd(f, spots, z) -> None:
    coats = ("indigo", "umber", "plum", "moss", "charcoal", "madder", "slateblue", "teal")
    for i, (x, y) in enumerate(spots):
        lady = i % 3 == 1
        f.worker(x, y, z, face=f.rng.uniform(0, 360), pose="stand" if lady else f.rng.choice(("stand", "stride")), coat=coats[i % len(coats)],
                 hat="bonnet" if lady else f.rng.choice(("topper", "bowler", "cap")), skirt=lady, s=S * 1.12)


SMOKE = ("#8F8475", "darksmoke", "#BDB29F", "smoke")  # from the chimney mouth to the frayed end


def _plume(f, x, y, z, reach, rise, r0, r1, back=0.0, turn=0.0) -> None:
    """Billowing smoke: narrow and dark at the mouth, swelling, breaking up and paling as it drifts `reach` east.

    `back` is its drift to the north and `turn` the angle in degrees by which the site will be rotated afterwards.
    """
    j = f.rng.uniform
    a = math.radians(-turn)
    dx, dy = reach * math.cos(a) - back * math.sin(a), reach * math.sin(a) + back * math.cos(a)
    t = 0.0
    while t < 1.0:
        r = r0 + (r1 - r0) * t ** 0.8
        c = (x + dx * t ** 1.25, y + dy * t ** 1.25, z + rise * t ** 0.8)
        tone = lambda: SMOKE[min(3, max(0, int(t * 3.5 + j(-0.25, 0.35))))]
        f.ball(tone(), c[0] + j(-0.2, 0.2) * r, c[1] + j(-0.2, 0.2) * r, c[2] + j(-0.2, 0.2) * r, r * j(0.72, 1.0), sz=j(0.8, 0.95))
        for _ in range(4):  # smaller lumps budding from the core
            u, v, q = j(0, 2 * math.pi), j(-0.6, 1.0), j(0.40, 0.74)
            h = math.sqrt(max(0.0, 1 - v * v)) * 0.70
            f.ball(tone(), c[0] + math.cos(u) * h * r, c[1] + math.sin(u) * h * r, c[2] + v * r * 0.62, r * q, sz=j(0.8, 1.0))
        t += 0.42 * r / math.hypot(reach, rise)
    for i in range(4):  # last wisps
        q = r1 * (0.42 - 0.07 * i)
        f.ball(SMOKE[3], x + dx * (1.04 + 0.05 * i), y + dy * (1.04 + 0.05 * i), z + rise + j(-0.3, 0.6) * r1, q, sx=1.3, sz=0.7)


# ---------------------------------------------------------------------------
# Chapter 11: Westminster Iron Foundry
# ---------------------------------------------------------------------------
def _foundry(k, f) -> None:
    z = 0.05
    brick, soot, iron = "redbrick", "#6B4A40", "iron"
    # Yard of setts and cinders behind a low brick wall
    k.box("cobble", 0.0, -0.15, z / 2, 2.50, 2.30, z)
    for x, y, sx, sy in ((0.0, 0.98, 2.5, 0.06), (-1.22, -0.15, 0.06, 2.3), (1.22, -0.15, 0.06, 2.3), (-0.95, -1.27, 0.6, 0.06), (0.62, -1.27, 1.26, 0.06)):
        k.box(brick, x, y, z + 0.07, sx, sy, 0.14)
    for x in (-0.65, -0.01):
        k.box(TRIM, x, -1.27, z + 0.13, 0.10, 0.10, 0.26)
    for x, y, r in ((-0.35, -0.85, 0.30), (0.75, -0.65, 0.34), (-0.9, 0.45, 0.24)):
        f.cyl("#6E6055", x, y, z + 0.004, r, r, 0.008, segs=14)

    # Casting hall: gable to the river, louvred monitor along the ridge, three glowing arches
    hx, y0, y1, w, he, hr = -0.12, -0.32, 0.86, 0.76, 0.80, 1.16
    k.prism(brick, [(hx - w, z), (hx + w, z), (hx + w, he), (hx, hr), (hx - w, he)], y0, y1)
    for s in (-1, 1):
        k.prism("slate", [(hx + s * (w + 0.07), he - 0.03), (hx, hr), (hx, hr + 0.06), (hx + s * (w + 0.07), he + 0.03)], y0 - 0.06, y1 + 0.05)
    k.box(soot, hx, (y0 + y1) / 2, hr + 0.06, 0.44, y1 - y0 - 0.14, 0.24)
    for i in range(3):
        k.box("timber", hx, y0 + 0.05, hr + 0.00 + i * 0.07, 0.40, 0.04, 0.035)
    for s in (-1, 1):
        k.prism("slate", [(hx + s * 0.29, hr + 0.16), (hx, hr + 0.30), (hx, hr + 0.35), (hx + s * 0.29, hr + 0.21)], y0 + 0.00, y1 - 0.04)
    for x, r, h, glow in ((hx, 0.21, 0.30, "whitehot"), (hx - 0.50, 0.13, 0.26, "hot"), (hx + 0.50, 0.13, 0.26, "hot")):
        arch = [(x - r, z), (x + r, z)] + [(x + r * math.cos(math.pi * i / 10), z + h + r * math.sin(math.pi * i / 10)) for i in range(11)]
        k.prism("hot" if glow == "whitehot" else "ember", arch, y0 - 0.012, y0 + 0.01)
        f.ball(glow, x, y0 - 0.02, z + h * 0.45, r * 0.62, sy=0.12, sz=0.9)
        for i in range(8):
            a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8
            k.beam(TRIM, (x + math.cos(a0) * (r + 0.02), y0 - 0.02, z + h + math.sin(a0) * (r + 0.02)), (x + math.cos(a1) * (r + 0.02), y0 - 0.02, z + h + math.sin(a1) * (r + 0.02)), 0.045)
        for s in (-1, 1):
            k.box(TRIM, x + s * (r + 0.02), y0 - 0.02, z + h / 2, 0.045, 0.045, h)
    k.box("#7A2E24", hx - 0.03, y0 - 0.03, 0.74, 1.14, 0.04, 0.17)
    f.text("IRON FOUNDRY", hx - 0.03, y0 - 0.055, 0.74, size=0.150, mat="#FBF0D2", depth=0.004)
    for i in range(4):  # flank windows, seen past the right corner
        k.box(PANE, hx + w + 0.005, y0 + 0.18 + i * 0.27, z + 0.42, 0.02, 0.15, 0.34)
    # Cupolas through the roof, alight
    for x, y, top, reach in ((hx - 0.42, 0.42, 1.72, 0.55), (hx + 0.40, 0.55, 1.80, 0.36)):
        k.lathe(brick, x, y, 0.85, [(0.125, 0), (0.105, top - 1.02), (0.135, top - 0.98), (0.135, top - 0.90), (0.11, top - 0.85)], segs=12)
        k.cyl(iron, x, y, 1.36, 0.125, 0.125, 0.035, segs=12)
        f.lathe("hot", x, y, top - 0.01, [(0.085, 0), (0.075, 0.05), (0.03, 0.14), (0.005, 0.21)], segs=8)
        _plume(f, x + 0.03, y, top + 0.14, reach, 0.42, 0.035, 0.095, turn=FOUNDRY_TURN)

    # Blast furnace with its hoist, and the running iron
    fx, fy = -0.98, 0.10
    k.lathe("#5F5650", fx, fy, z, [(0.21, 0), (0.21, 0.10), (0.18, 0.14), (0.22, 0.55), (0.15, 1.02), (0.18, 1.06), (0.18, 1.12), (0.08, 1.24)], segs=14)
    for h in (0.30, 0.58, 0.84):
        k.cyl(iron, fx, fy, z + h, 0.225 if h < 0.7 else 0.195, 0.225 if h < 0.7 else 0.185, 0.035, segs=14)
    f.box("hot", fx + 0.02, fy - 0.205, z + 0.055, 0.075, 0.03, 0.11)
    k.beam(iron, (fx + 0.05, 0.92, z + 0.1), (fx, fy + 0.10, z + 1.14), 0.09, 0.03)
    f.lathe("hot", fx, fy, z + 1.22, [(0.06, 0), (0.05, 0.05), (0.004, 0.17)], segs=7)
    _plume(f, fx + 0.02, fy, z + 1.36, 0.34, 0.30, 0.03, 0.075, turn=FOUNDRY_TURN)
    f.beam("hot", (fx + 0.02, fy - 0.20, z + 0.02), (-0.62, -0.62, z + 0.02), 0.045, 0.012)
    for i in range(5):  # pig bed
        f.beam("hot" if i % 2 else "cherry", (-0.66 + i * 0.075, -0.60, z + 0.015), (-0.66 + i * 0.075, -0.86, z + 0.015), 0.034, 0.014)

    # The two tall stacks, iron bound
    for x, y, top, reach, rise, back in ((0.92, 0.62, 2.50, 0.62, 0.20, -0.14), (1.02, 0.14, 2.34, 0.70, 0.46, 0.0)):
        k.box(TRIM, x, y, z + 0.13, 0.42, 0.42, 0.26)
        k.lathe(brick, x, y, z + 0.26, [(0.165, 0), (0.100, top - 0.50), (0.135, top - 0.44), (0.135, top - 0.36), (0.105, top - 0.31)], segs=14)
        for t in (0.22, 0.46, 0.70):
            r = 0.165 - 0.065 * t + 0.012
            k.cyl(iron, x, y, z + 0.26 + t * (top - 0.5), r, r, 0.04, segs=14)
        _plume(f, x, y, top + 0.01, reach, rise, 0.055, 0.145, back=back, turn=FOUNDRY_TURN)

    # Gantry crane pouring over the moulds
    gx, gy, gh = 0.76, -0.66, 0.70
    for x in (gx - 0.38, gx + 0.38):
        for s in (-1, 1):
            k.beam(iron, (x, gy + s * 0.22, z), (x, gy + s * 0.05, gh), 0.045)
        f.beam(iron, (x, gy - 0.13, z + 0.4), (x, gy + 0.13, z + 0.4), 0.025)
    k.box("slateblue", gx, gy, gh + 0.04, 0.92, 0.12, 0.08)
    k.box("crimson", gx + 0.08, gy, gh + 0.12, 0.16, 0.16, 0.08)
    for s in (-1, 1):
        f.beam(iron, (gx + 0.08 + s * 0.05, gy, gh), (gx + 0.08 + s * 0.11, gy, z + 0.50), 0.016)
    t = math.radians(38)
    k.cyl("#5F5650", gx + 0.08, gy, z + 0.40, 0.085, 0.120, 0.19, segs=14, rot=(0, t, 0))
    f.cyl("whitehot", gx + 0.08 + 0.10 * math.sin(t), gy, z + 0.40 + 0.10 * math.cos(t), 0.100, 0.100, 0.012, segs=14, rot=(0, t, 0))
    f.tube("whitehot", [(gx + 0.21, gy, z + 0.42), (gx + 0.24, gy, z + 0.36), (gx + 0.25, gy, z + 0.13)], 0.020, segs=6)
    for x in (gx - 0.21, gx + 0.02, gx + 0.25):
        k.box("#5F5650", x, gy, z + 0.06, 0.20, 0.30, 0.12)
        f.cyl("hot", x, gy, z + 0.125, 0.04, 0.04, 0.012, segs=8)

    # Slag tips, coke wagons on the siding, pig iron, a dray and the shift
    for x, y, r, h in ((-0.95, -0.92, 0.23, 0.22), (-0.72, -1.08, 0.15, 0.13)):
        k.lathe("#6E6660", x, y, z, [(r, 0), (r * 0.72, h * 0.5), (r * 0.28, h * 0.92), (r * 0.05, h)], segs=9)
        for u, v, w in ((0.0, -0.10, 0.98), (0.22, -0.34, 0.72), (-0.26, -0.40, 0.62), (0.12, -0.62, 0.42), (0.46, -0.44, 0.44)):
            f.ball("cherry", x + r * u, y + r * v, z + h * w, 0.024, sz=0.7, detail=1)
    for y in (-1.10, -1.02):
        f.box(iron, 0.62, y, z + 0.012, 1.16, 0.014, 0.018)
    for i in range(3):
        x = 0.24 + i * 0.36
        k.box(("timber", "crimson", "timber")[i], x, -1.06, z + 0.12, 0.29, 0.15, 0.12)
        f.heap("coal", x, -1.06, z + 0.17, r=0.115, h=0.08, n=7)
        for dx in (-0.09, 0.09):
            f.cyl(iron, x + dx, -1.14, z + 0.04, 0.04, 0.04, 0.02, segs=9, axis="Y")
    for r in range(2):
        for i in range(3 - r):
            f.box("#5F5650", -0.36 + (i + r / 2) * 0.09, -1.10, z + 0.025 + r * 0.045, 0.07, 0.20, 0.04)
    f.cart(-0.33, -1.42, 0.02, face=0, s=S * 1.1, load="crates")
    for x, y, face, pose, coat in ((-0.42, -0.52, 200, "work", "indigo"), (-0.72, -0.40, 300, "work", "madder"), (0.42, -0.42, 300, "reach", "umber"), (1.10, -0.60, 180, "work", "moss"),
                                   (0.10, -0.50, 90, "push", "weld"), (0.02, -0.86, 10, "stride", "slateblue"), (-0.18, -1.14, 60, "carry", "tan"), (0.50, -0.94, 120, "work", "rose"), (-0.60, -0.92, 160, "work", "teal")):
        f.worker(x, y, z, face=face, pose=pose, coat=coat, s=S * 1.12)


# ---------------------------------------------------------------------------
# Chapter 12: The Thames Citadel, after St Paul's from the river
# ---------------------------------------------------------------------------
def _order(k, x, y, z, h, r, mat=TRIM) -> None:
    """Column with base and flared capital, kept coarse enough to read as one clean stroke at this scale."""
    k.lathe(mat, x, y, z, [(r * 1.35, 0), (r, r * 0.9), (r * 0.86, h - r * 2.0), (r * 1.45, h)], segs=9)


def _window(k, x, y, z, w, h) -> None:
    """Round-headed opening with a sill, on a wall that faces the viewer."""
    k.prism(PANE, [(x - w / 2, z), (x + w / 2, z)] + [(x + w / 2 * math.cos(math.pi * i / 6), z + h - w / 2 + w / 2 * math.sin(math.pi * i / 6)) for i in range(7)], y - 0.012, y + 0.01)
    k.box(TRIM, x, y - 0.02, z - 0.015, w + 0.06, 0.05, 0.03)


def _citadel(k, f) -> None:
    # Churchyard: paving, lawns, a dwarf wall with railings, gates to the south
    z = 0.04
    k.box("cobble", 0.02, -0.05, z / 2, 3.56, 2.44, z)
    for x, y, sx, sy in ((-1.18, -0.94, 1.02, 0.44), (1.26, -0.94, 0.94, 0.44), (-1.10, 0.90, 1.10, 0.40), (1.22, 0.90, 0.96, 0.40)):
        k.box("grass", x, y, z + 0.008, sx, sy, 0.016)
    runs = (((-1.74, -1.25), (-0.44, -1.25)), ((0.60, -1.25), (1.78, -1.25)), ((-1.74, -1.25), (-1.74, 1.15)), ((1.78, -1.25), (1.78, 1.15)), ((-1.74, 1.15), (1.78, 1.15)))
    for (ax, ay), (bx, by) in runs:
        k.beam(TRIM, (ax, ay, z + 0.02), (bx, by, z + 0.02), 0.05, 0.05)
        n = max(2, int(math.dist((ax, ay), (bx, by)) / 0.075))
        for i in range(n + 1):
            x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
            f.box("iron", x, y, z + 0.09, 0.012, 0.012, 0.11)
        f.beam("iron", (ax, ay, z + 0.13), (bx, by, z + 0.13), 0.014)
    for x in (-0.44, 0.60):
        k.box(TRIM, x, -1.25, z + 0.11, 0.09, 0.09, 0.22)
        f.ball(TRIM, x, -1.25, z + 0.25, 0.04, detail=1)

    # Body of the church: nave and choir, transepts, apse, each in two storeys under a balustrade
    tx, zp, zm, ze = 0.08, 0.20, 0.74, 1.28
    k.box(TRIM, 0.04, 0, (z + zp) / 2, 3.02, 1.16, zp - z)
    k.box(TRIM, tx, 0, (z + zp) / 2, 1.30, 1.80, zp - z)
    for cx, sx, sy in ((0.04, 2.80, 1.02), (tx, 1.16, 1.64)):
        k.box(STONE, cx, 0, (zp + ze) / 2, sx, sy, ze - zp)
        k.box(TRIM, cx, 0, zm, sx + 0.08, sy + 0.08, 0.05)
        k.box(TRIM, cx, 0, ze + 0.01, sx + 0.13, sy + 0.13, 0.07)
        k.box(STONE, cx, 0, ze + 0.09, sx + 0.02, sy + 0.02, 0.10)
        k.box("lead", cx, 0, ze + 0.145, sx - 0.06, sy - 0.06, 0.02)
    for lo, hi, r in ((zp, ze, 0.34), (zm - 0.025, zm + 0.025, 0.38), (ze - 0.02, ze + 0.045, 0.40), (ze + 0.045, ze + 0.13, 0.35)):
        k.cyl(STONE if r in (0.34, 0.35) else TRIM, 1.44, 0, (lo + hi) / 2, r, r, hi - lo, segs=24)
    for a in (-75, -40, -5):
        for h in (0.30, 0.86):
            f.box(PANE, 1.44 + 0.34 * math.cos(math.radians(a)), 0.34 * math.sin(math.radians(a)), h + 0.14, 0.02, 0.11, 0.28, rot=(0, 0, math.radians(a)))
    # Windows between coupled pilasters
    wy = -0.51
    for x in (-0.94, -0.64, 0.80, 1.10):
        _window(k, x, wy, 0.32, 0.12, 0.30)
        _window(k, x, wy, 0.86, 0.12, 0.30)
    for x in (-0.79, 0.95, 1.25):
        for dx in (-0.030, 0.030):
            for lo, hi in ((zp, zm - 0.03), (zm + 0.03, ze - 0.03)):
                k.box(TRIM, x + dx, wy - 0.015, (lo + hi) / 2, 0.036, 0.04, hi - lo)

    # South transept: coupled columns in two storeys, pediment, statues, and the round flight of steps
    fy = -0.82
    for r, h in ((0.60, 0.05), (0.52, 0.10), (0.44, 0.15)):
        k.cyl(TRIM, tx, fy - 0.10, z + h / 2, r, r, h, segs=30)
    k.box(TRIM, tx, fy - 0.08, zp - 0.01, 1.20, 0.26, 0.04)
    for x in (-0.50, -0.40, -0.20, -0.10, 0.10, 0.20, 0.40, 0.50):
        _order(k, tx + x, fy - 0.11, zp + 0.01, zm - zp - 0.06, 0.030)
        _order(k, tx + x, fy - 0.10, zm + 0.03, ze - zm - 0.06, 0.027)
    k.box(TRIM, tx, fy - 0.08, zm, 1.20, 0.24, 0.055)
    k.box(TRIM, tx, fy - 0.08, ze + 0.005, 1.22, 0.25, 0.075)
    k.box("umber", tx, fy - 0.005, 0.38, 0.13, 0.03, 0.34)
    for x in (-0.30, 0.30):
        _window(k, tx + x, fy, 0.32, 0.12, 0.28)
    for x in (-0.30, 0.0, 0.30):
        _window(k, tx + x, fy, 0.86, 0.12, 0.28)
    k.prism("sandstone", [(tx - 0.56, ze + 0.04), (tx + 0.56, ze + 0.04), (tx, ze + 0.30)], fy - 0.16, fy + 0.30)
    for s in (-1, 1):
        k.prism(TRIM, [(tx + s * 0.64, ze + 0.04), (tx, ze + 0.32), (tx, ze + 0.38), (tx + s * 0.70, ze + 0.06)], fy - 0.21, fy + 0.30)
    for x, h in ((0, 0.10), (-0.16, 0.07), (0.16, 0.07), (-0.30, 0.05), (0.30, 0.05)):
        f.lathe(STONE, tx + x, fy - 0.17, ze + 0.06, [(0.025, 0), (0.015, h), (0.004, h * 1.4)], segs=6)
    for x, h in ((0, ze + 0.36), (-0.62, ze + 0.08), (0.62, ze + 0.08)):
        k.lathe(TRIM, tx + x, fy - 0.14, h, [(0.04, 0), (0.024, 0.08), (0.032, 0.13), (0.006, 0.19)], segs=7)

    # West front: portico in profile and the two bell towers with their clocks
    k.box(TRIM, -1.52, 0, zm, 0.22, 0.64, 0.05)
    k.box(TRIM, -1.52, 0, ze, 0.24, 0.66, 0.07)
    k.prism(TRIM, [(-0.36, ze + 0.03), (0.36, ze + 0.03), (0, ze + 0.26)], -1.65, -1.38, plane="YZ")
    for y in (-0.27, -0.19, 0.19, 0.27):
        _order(k, -1.58, y, zp, zm - zp - 0.03, 0.030)
        _order(k, -1.58, y, zm + 0.03, ze - zm - 0.06, 0.027)
    for s in (-1, 1):
        x, y = -1.24, s * 0.46
        k.box(STONE, x, y, ze + 0.32, 0.44, 0.44, 0.60)
        for dx in (-0.18, 0.18):
            k.box(TRIM, x + dx, y - 0.225, ze + 0.32, 0.05, 0.04, 0.58)
        k.box(TRIM, x, y, ze + 0.63, 0.52, 0.52, 0.06)
        if s < 0:
            k.cyl("brass", x, y - 0.23, ze + 0.36, 0.125, 0.125, 0.03, segs=20, axis="Y")
            f.cyl("paper", x, y - 0.25, ze + 0.36, 0.10, 0.10, 0.02, segs=18, axis="Y")
            f.beam("coal", (x, y - 0.265, ze + 0.36), (x + 0.055, y - 0.265, ze + 0.39), 0.018)
            f.beam("coal", (x, y - 0.265, ze + 0.36), (x, y - 0.265, ze + 0.445), 0.014)
        zb = ze + 0.66
        k.cyl(PANE, x, y, zb + 0.18, 0.11, 0.11, 0.36, segs=12)
        for i in range(8):
            a = math.radians(i * 45 + 22.5)
            _order(k, x + math.cos(a) * 0.185, y + math.sin(a) * 0.185, zb, 0.36, 0.026)
        k.cyl(TRIM, x, y, zb + 0.39, 0.24, 0.25, 0.06, segs=16)
        k.lathe(STONE, x, y, zb + 0.42, [(0.16, 0), (0.15, 0.11), (0.18, 0.13)], segs=12)
        k.lathe("lead", x, y, zb + 0.55, [(0.17, 0), (0.16, 0.07), (0.09, 0.15), (0.06, 0.25), (0.02, 0.33)], segs=14)
        f.lathe("brass", x, y, zb + 0.87, [(0.025, 0), (0.045, 0.04), (0.03, 0.10), (0.004, 0.18)], segs=8)

    # Drum: plain base lit by the Whispering Gallery's windows, colonnade with solid niches, Stone Gallery, attic
    pol = lambda r, deg: (tx + math.cos(math.radians(deg)) * r, math.sin(math.radians(deg)) * r)
    k.box(STONE, tx, 0, ze + 0.19, 1.62, 1.44, 0.16)
    k.lathe(STONE, tx, 0, ze + 0.26, [(0.90, 0), (0.88, 0.20), (0.93, 0.22), (0.93, 0.27)], segs=40)
    for i in range(12):
        f.box(PANE, *pol(0.892, i * 30 + 15), ze + 0.36, 0.02, 0.10, 0.09, rot=(0, 0, math.radians(i * 30 + 15)))
    zc, hc = ze + 0.53, 0.60
    k.cyl("#B9AB90", tx, 0, zc + hc / 2, 0.66, 0.66, hc, segs=32)
    for i in range(24):
        a = i * 15 + 7.5
        _order(k, *pol(0.84, a), zc, hc, 0.032)
        if i % 3 == 1:
            k.box(STONE, *pol(0.80, a + 7.5), zc + hc / 2, 0.10, 0.17, hc, rot=(0, 0, math.radians(a + 7.5)))
        else:
            f.box(PANE, *pol(0.665, a + 7.5), zc + hc * 0.48, 0.02, 0.10, hc * 0.66, rot=(0, 0, math.radians(a + 7.5)))
    k.lathe(TRIM, tx, 0, zc + hc, [(0.90, 0), (0.95, 0.05), (0.95, 0.09), (0.74, 0.09)], segs=40)
    for i in range(48):
        f.box(TRIM, *pol(0.915, i * 7.5), zc + hc + 0.125, 0.022, 0.022, 0.07)
    f.sweep(TRIM, tx, 0, zc + hc, [(0.89, 0.155), (0.94, 0.155), (0.94, 0.18), (0.89, 0.18)], segs=36)
    za = zc + hc + 0.09
    k.lathe(STONE, tx, 0, za, [(0.76, 0), (0.75, 0.20), (0.80, 0.22), (0.80, 0.26)], segs=36)
    for i in range(16):
        f.box(PANE, *pol(0.762, i * 22.5 + 11), za + 0.11, 0.02, 0.10, 0.11, rot=(0, 0, math.radians(i * 22.5 + 11)))

    # Lead dome with raised ribs, Golden Gallery, stone lantern, ball and cross
    zd, rd, hd = za + 0.26, 0.77, 1.02
    curve = [(rd * math.cos(math.radians(78 * i / 11)) ** 0.88, hd * math.sin(math.radians(78 * i / 11)) ** 0.96) for i in range(12)]
    k.lathe("lead", tx, 0, zd, curve, segs=48, smooth=True)
    for i in range(24):
        pts = [(*pol(r + 0.004, i * 15), zd + h) for r, h in curve]
        k.tube("#5C6C7A", pts, 0.013, segs=5, joints=False)
    zl = zd + curve[-1][1]
    k.cyl("brass", tx, 0, zl + 0.03, 0.25, 0.25, 0.05, segs=20)
    k.cyl(PANE, tx, 0, zl + 0.21, 0.09, 0.09, 0.32, segs=10)
    for i in range(8):
        _order(k, *pol(0.150, i * 45 + 22.5), zl + 0.05, 0.31, 0.024)
    k.cyl(TRIM, tx, 0, zl + 0.385, 0.20, 0.19, 0.05, segs=16)
    k.lathe("lead", tx, 0, zl + 0.41, [(0.14, 0), (0.10, 0.07), (0.04, 0.12)], segs=12)
    k.ball("brass", tx, 0, zl + 0.57, 0.055)
    f.beam("brass", (tx, 0, zl + 0.60), (tx, 0, zl + 0.82), 0.022)
    f.beam("brass", (tx - 0.065, 0, zl + 0.74), (tx + 0.065, 0, zl + 0.74), 0.022)

    # Plane trees, Queen Anne, the congregation and its carriages
    for x, y, s in ((-1.58, -1.02, 0.40), (-1.18, -1.06, 0.36), (1.00, -1.06, 0.34), (1.40, -1.02, 0.42), (1.66, -0.56, 0.36), (-1.60, 0.92, 0.42), (-0.98, 0.98, 0.40), (0.95, 0.98, 0.40), (1.50, 0.94, 0.44)):
        k.tree(x, y, z, s=s)
    k.lathe(TRIM, -0.78, -0.98, z, [(0.10, 0), (0.07, 0.05), (0.06, 0.18), (0.08, 0.20)], segs=8)
    k.lathe(STONE, -0.78, -0.98, z + 0.20, [(0.05, 0), (0.028, 0.10), (0.034, 0.15), (0.008, 0.22)], segs=8)
    _crowd(f, [(-0.36, -1.12), (-0.22, -1.18), (-0.10, -1.08), (0.10, -1.16), (0.24, -1.14), (0.42, -1.10), (0.52, -1.17), (-0.58, -1.12), (-0.98, -0.80), (-0.66, -0.76), (0.80, -0.82), (0.72, -1.08), (1.20, -0.76),
               (1.52, -0.82), (-1.40, -0.70), (-1.62, -0.50), (-1.66, -0.10), (-1.64, 0.26), (1.66, 0.10)], z)
    _crowd(f, [(tx + dx, dy) for dx, dy in ((-0.40, -1.16), (-0.30, -1.26), (-0.17, -1.17), (-0.06, -1.29), (0.06, -1.20), (0.17, -1.28), (0.27, -1.18), (0.38, -1.24))], z + 0.06)
    _crowd(f, [(tx + dx, -1.06) for dx in (-0.27, -0.12, 0.02, 0.15, 0.30)], z + 0.16)
    f.omnibus(-1.15, -1.42, 0.02, face=0, s=S * 1.05, body="crimson", ad="LUDGATE")
    f.hansom(1.05, -1.42, 0.02, face=180, s=S * 1.05)


# ---------------------------------------------------------------------------
# Elevated railway
# ---------------------------------------------------------------------------
DECK = 0.46       # height of the ballast
HALF = 0.125      # half the width of the viaduct
BAY = 0.42        # one arch

# `city_base.py` reads LINES to keep traffic and ships clear of the trains.
# Northern line and its river crossing, then the western branch. Both keep to the carriageways of `STREETS`.
LINES: List[List[Point]] = [
    [(-20.0, 8.66), (-9.0, 8.61), (0.0, 8.51), (9.0, 8.61), (11.66, 8.63), (11.65, 1.05), (11.66, -0.25), (11.42, -1.45), (10.80, -3.30), (11.20, -13.0)],
    [(-9.20, 8.48), (-9.20, -0.20), (-9.45, -1.50), (-9.80, -3.20), (-9.80, -13.0)],
]


def _resample(points: List[Point], step: float) -> List[Point]:
    """Even steps along the polyline, with its corners eased inside the width of a street."""
    eased = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        for (p, q) in ((b, a), (b, c)):
            d = math.dist(p, q)
            t = min(0.36, d * 0.4) / d
            eased.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    eased.append(points[-1])
    out, carry = [eased[0]], 0.0
    for a, b in zip(eased, eased[1:]):
        d = math.dist(a, b)
        s = step - carry
        while s <= d:
            out.append((a[0] + (b[0] - a[0]) * s / d, a[1] + (b[1] - a[1]) * s / d))
            s += step
        carry = d - (s - step)
    return out


def _over_river(x: float, y: float, pad=0.10) -> bool:
    return abs(y - thames_y_at(x)) < THAMES_HALF_WIDTH + pad


def _brick_bay(k, p: Point, q: Point) -> None:
    """One arch of the viaduct between `p` and `q`."""
    L = math.dist(p, q)
    tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    r, foot = L / 2 - 0.055, 0.17
    loop = [(0, 0), (0.055, 0), (0.055, foot)] + [(L / 2 - r * math.cos(math.pi * i / 8), foot + r * math.sin(math.pi * i / 8)) for i in range(1, 8)] + [(L - 0.055, foot), (L - 0.055, 0), (L, 0), (L, DECK), (0, DECK)]
    bm = k.bm("redbrick")
    sides = []
    for s in (-1, 1):
        sides.append([bm.verts.new((p[0] + tx * u - ty * s * HALF, p[1] + ty * u + tx * s * HALF, v)) for u, v in loop])
    bm.faces.new(sides[0])
    bm.faces.new(list(reversed(sides[1])))
    for i in range(len(loop)):
        j = (i + 1) % len(loop)
        bm.faces.new((sides[0][i], sides[1][i], sides[1][j], sides[0][j]))


def _girder_span(k, f, p: Point, q: Point) -> None:
    """Wrought-iron lattice span on a pair of cylinder piers at `q`."""
    L = math.dist(p, q)
    tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    side = lambda pt, s, h: (pt[0] - ty * s * (HALF + 0.02), pt[1] + tx * s * (HALF + 0.02), h)
    n = 5
    for s in (-1, 1):
        k.beam("#5B6B70", side(p, s, DECK - 0.03), side(q, s, DECK - 0.03), 0.04, 0.07)
        f.beam("#5B6B70", side(p, s, DECK + 0.13), side(q, s, DECK + 0.13), 0.03, 0.03)
        for i in range(n):
            a = (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
            b = (p[0] + (q[0] - p[0]) * (i + 1) / n, p[1] + (q[1] - p[1]) * (i + 1) / n)
            f.beam("#5B6B70", side(a, s, DECK - 0.05), side(b, s, DECK + 0.13), 0.022)
            f.beam("#5B6B70", side(a, s, DECK + 0.13), side(b, s, DECK - 0.05), 0.022)
        k.beam("#5B6B70", side(q, s, DECK - 0.05), side(q, s, DECK + 0.15), 0.05)


def _train(k, f, path: List[Point], start: int, coaches: int, colour: str, step=1) -> None:
    """Tank engine and coaches standing on the resampled line, the engine at index `start`, running along `step`."""
    def at(d):
        i = start - step * int(d // BAY)
        a, b = path[i], path[i - step]
        t = (d % BAY) / BAY
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, math.atan2(a[1] - b[1], a[0] - b[0])

    z = DECK + 0.04
    x, y, a = at(0.0)
    ca, sa = math.cos(a), math.sin(a)
    on = lambda u, h: (x + ca * u, y + sa * u, z + h)
    rot = (0, 0, a)
    k.cyl("#3F6B4B", *on(0.05, 0.095), 0.055, 0.055, 0.24, segs=12, axis="X", rot=rot)
    k.box("#3F6B4B", *on(-0.13, 0.11), 0.13, 0.14, 0.17, rot=rot)
    k.box("coal", *on(-0.13, 0.205), 0.16, 0.16, 0.025, rot=rot)
    k.lathe("coal", *on(0.13, 0.14), [(0.024, 0), (0.020, 0.07), (0.034, 0.10)], segs=9)
    f.ball("brass", *on(0.04, 0.155), 0.028, detail=1)
    f.box("crimson", *on(0.02, 0.035), 0.34, 0.13, 0.035, rot=rot)
    for u in (-0.12, 0.0, 0.12):
        for s in (-1, 1):
            wx, wy, wz = on(u, 0.028)
            f.cyl("iron", wx - sa * s * 0.068, wy + ca * s * 0.068, wz, 0.034, 0.034, 0.012, segs=9, axis="Y", rot=rot)
    f.smoke(*on(0.13, 0.27), s=0.30, puffs=8, drift=WIND, mat="steam")
    for i in range(coaches):
        x, y, a = at(0.42 + i * 0.43)
        rot = (0, 0, a)
        k.box(colour, x, y, z + 0.085, 0.38, 0.145, 0.13, rot=rot)
        f.box("cream", x, y, z + 0.118, 0.34, 0.151, 0.050, rot=rot)
        for u in (-0.115, 0.0, 0.115):
            f.box(PANE, x + math.cos(a) * u, y + math.sin(a) * u, z + 0.118, 0.055, 0.157, 0.038, rot=rot)
        k.box("#6F665C", x, y, z + 0.162, 0.40, 0.165, 0.025, rot=rot)
        f.box("iron", x, y, z + 0.015, 0.34, 0.12, 0.03, rot=rot)


def _railway(k, f) -> List[List[Point]]:
    """Lay every line: brick arches on land, lattice spans over the Thames."""
    paths = []
    for line in LINES:
        path = _resample(line, BAY)
        paths.append(path)
        wet = [i for i, (p, q) in enumerate(zip(path, path[1:])) if _over_river((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)]
        for i, (p, q) in enumerate(zip(path, path[1:])):
            L = math.dist(p, q)
            nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
            f.box("gravel", (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, DECK + 0.01, L + 0.02, 0.20, 0.03, rot=(0, 0, math.atan2(q[1] - p[1], q[0] - p[0])))
            for s in (-0.045, 0.045):
                f.beam("iron", (p[0] + nx * s, p[1] + ny * s, DECK + 0.032), (q[0] + nx * s, q[1] + ny * s, DECK + 0.032), 0.012)
            if i in wet:
                continue
            _brick_bay(k, p, q)
            for s in (-HALF, HALF):
                k.beam(TRIM, (p[0] + nx * s, p[1] + ny * s, DECK + 0.03), (q[0] + nx * s, q[1] + ny * s, DECK + 0.03), 0.035, 0.05)
        ends = [path[wet[0]], path[wet[-1] + 1]]
        spans = 4  # leaves the fairway open for the barges of `city_base.py`
        knots = []
        for i in range(spans + 1):
            u = wet[0] + (wet[-1] + 1 - wet[0]) * i / spans
            a, b = path[int(u)], path[int(u) + 1]
            knots.append((a[0] + (b[0] - a[0]) * (u % 1), a[1] + (b[1] - a[1]) * (u % 1)))
        for i, (p, q) in enumerate(zip(knots, knots[1:])):
            _girder_span(k, f, p, q)
            if i < spans - 1:
                for s in (-1, 1):
                    k.cyl("#8B8A80", q[0] + s * 0.10, q[1], -0.05, 0.065, 0.055, 0.92, segs=10)
                    k.cyl(TRIM, q[0] + s * 0.10, q[1], -0.20, 0.09, 0.09, 0.12, segs=10)
        for (x, y), s in ((ends[0], 1), (ends[1], -1)):  # abutment towers on the quays
            for d in (-1, 1):
                k.box(TRIM, x + d * 0.17, y + s * 0.04, 0.38, 0.08, 0.14, 0.76)
                k.box(STONE, x + d * 0.17, y + s * 0.04, 0.78, 0.11, 0.17, 0.05)
    return paths


def _nearest(path: List[Point], x: float, y: float) -> int:
    return min(range(len(path)), key=lambda i: math.dist(path[i], (x, y)))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def build_foundry_atmosphere():
    """Build and return collection `LDN_FoundryAtmos`; unlined detail goes into the shared `NoInk`."""
    import bpy

    coll = get_or_create_collection(COLL_FOUNDRY_ATMOS, clear=True)
    plain = get_or_create_collection("NoInk", clear=False)  # shared by every module, so only our own leftovers go
    for obj in [o for o in plain.objects if o.name.startswith(PREFIX)]:
        bpy.data.objects.remove(obj, do_unlink=True)

    kits = _kits(coll, plain, "Foundry", 1839)
    _foundry(*kits)
    _set_down(kits, DISTRICTS[11].x, DISTRICTS[11].y, FOUNDRY_TURN)

    kits = _kits(coll, plain, "Citadel", 1710)
    _citadel(*kits)
    _set_down(kits, DISTRICTS[12].x, DISTRICTS[12].y, 4.0)

    k, f = _kits(coll, plain, "Railway", 1863)
    north, west = _railway(k, f)
    _train(k, f, north, _nearest(north, -1.0, 8.5), 6, "#7A3B2E")
    _train(k, f, north, _nearest(north, 6.6, 8.6), 4, "#35506E")
    _train(k, f, north, _nearest(north, 11.35, -0.4), 5, "#7A3B2E", step=-1)
    _train(k, f, west, _nearest(west, -9.55, -1.6), 4, "#35506E")
    _set_down((k, f))
    return coll


if __name__ == "__main__":
    build_foundry_atmosphere()
