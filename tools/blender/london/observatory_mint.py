"""London atlas landmarks: Greenwich Observatory (chapter 7) and the Royal Mint (chapter 8).

`build_observatory_mint()` fills the `LDN_ObsMint` collection around `DISTRICTS[7]` and `DISTRICTS[8]`:

  - Greenwich: a grassy hill with a winding path, trees, picnickers and the park deer, a brick bastion terrace with
    telescopes for the public, the domed rotunda with the great refractor looking out of its slit, the transit wing
    with its meridian shutters open, a small altazimuth dome and the time-ball turret.
  - The Mint: a paved and railed forecourt with sentry boxes, bullion wagons under escort, Smirke's long stone front
    with its portico and clock tower, and the melting-house stacks smoking in the yard behind.

People, animals, wheels and railings go into the shared `NoInk` collection, where they keep their wash but take no
outline that would blot them out at this scale.
"""

from __future__ import annotations

import math
import os
import sys
from typing import Sequence, Tuple

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
for _p in (_BLENDER_DIR, _THIS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy
from mathutils import Vector

import london_coords as LC
from district_cutaways.ch07_observatory import InstrumentKit
from victorian_kit import LONDON_S as S

BRICK, STONE, PORTLAND, SHADE = "terracotta", "#E0D5BC", "#D9D2C0", "#BDB29A"
VERDE, RIB, PANE, GOLD = "#6F9A87", "#54796B", "#4A555D", "#E2B548"
LAWN, LAWN_DARK, GRAVEL = "#8E9C66", "#7F8E5B", "#DCCDA8"
Outline = Sequence[Tuple[float, float]]


class Plate(InstrumentKit):
    """Adds the few shapes a building needs when it is seen from above and from any side."""

    def prism(self, mat, outline: Outline, x, y, z0, z1) -> None:
        """Ground plan `outline` (counter-clockwise, relative to `x, y`) raised from `z0` to `z1`; `z0` may be a height
        per corner, for walls that stand on a slope."""
        bm = self.bm(mat)
        feet = z0 if isinstance(z0, (list, tuple)) else [z0] * len(outline)
        lo = [bm.verts.new((x + px, y + py, foot)) for (px, py), foot in zip(outline, feet)]
        hi = [bm.verts.new((x + px, y + py, z1)) for px, py in outline]
        bm.faces.new(hi), bm.faces.new(list(reversed(lo)))
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))

    def pane(self, x, y, z, w, h, facing=270.0, arched=True, mat=PANE, t=0.012) -> None:
        """Window or doorway standing `t` proud of a wall that looks towards `facing` degrees; `z` is the sill."""
        a = math.radians(facing)
        n, u = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        pts = [(-w / 2, 0), (w / 2, 0), (w / 2, h)]
        pts += [(math.cos(math.radians(d)) * w / 2, h + math.sin(math.radians(d)) * w / 2) for d in (36, 72, 108, 144)] if arched else []
        pts.append((-w / 2, h))
        bm, o = self.bm(mat), Vector((x, y, z))
        front = [bm.verts.new(o + u * pu + Vector((0, 0, pz)) + n * t) for pu, pz in pts]
        back = [bm.verts.new(o + u * pu + Vector((0, 0, pz)) - n * t) for pu, pz in pts]
        bm.faces.new(front), bm.faces.new(list(reversed(back)))
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((front[i], back[i], back[j], front[j]))

    def hipped(self, mat, x, y, z, w, d, h, inset_x, inset_y) -> None:
        bm, (hw, hd) = self.bm(mat), (w / 2, d / 2)
        lo = [bm.verts.new((x + sx * hw, y + sy * hd, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        hi = [bm.verts.new((x + sx * (hw - inset_x), y + sy * (hd - inset_y), z + h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        bm.faces.new(hi)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))

    def gabled(self, mat, x, y, z, w, d, h) -> None:
        """Roof with its ridge along X."""
        bm = self.bm(mat)
        v = [bm.verts.new((x + sx * w / 2, y + py, z + pz)) for sx in (-1, 1) for py, pz in ((-d / 2, 0), (d / 2, 0), (0, h))]
        for f in ((0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)):
            bm.faces.new([v[i] for i in f])

    def dome(self, mat, rib, x, y, z, r, h, ribs=12, slit=None, bulge=0.05) -> None:
        """Ribbed dome; `slit` is `(azimuth, half width)` in degrees of an open shutter."""
        at = lambda az, up, off=0.0: (
            x + math.cos(math.radians(az)) * (r * math.cos(math.radians(up)) * (1 + bulge * math.sin(math.radians(2 * up))) + off),
            y + math.sin(math.radians(az)) * (r * math.cos(math.radians(up)) * (1 + bulge * math.sin(math.radians(2 * up))) + off),
            z + h * math.sin(math.radians(up)),
        )
        a0, a1 = (slit[0] + slit[1], slit[0] - slit[1] + 360.0) if slit else (0.0, 360.0)
        n, m, bm = 36, 8, self.bm(mat, smooth=True)
        rows = [[bm.verts.new(at(a0 + (a1 - a0) * i / n, 84.0 * j / m)) for j in range(m + 1)] for i in range(n + 1 if slit else n)]
        for i in range(n):
            p, q = rows[i], rows[(i + 1) % len(rows)]
            for j in range(m):
                bm.faces.new((p[j], q[j], q[j + 1], p[j + 1]))
        for i in range(ribs + 1 if slit else ribs):
            az = a0 + (a1 - a0) * i / ribs
            edge = slit and i in (0, ribs)
            pts = [at(az, 84.0 * j / 6, 0.004) for j in range(7)]
            for p, q in zip(pts, pts[1:]):
                self.beam("brass" if edge else rib, p, q, 0.034 if edge else 0.020)
        self.cyl("brass" if slit else rib, x, y, z + h * 1.0, r * 0.14, r * 0.10, h * 0.06, segs=12)


def _street_tree(k: Plate, x, y, z, s=1.0, mat="sage") -> None:
    k.cyl("umber", x, y, z + 0.09 * s, 0.018 * s, 0.014 * s, 0.18 * s, segs=6)
    for dx, dy, dz, r in ((-0.06, -0.02, 0.25, 0.105), (0.07, 0.01, 0.24, 0.095), (0.0, 0.03, 0.34, 0.105)):
        k.ball(mat, x + dx * s, y + dy * s, z + dz * s, r * s, detail=1, smooth=False)


def _public_telescope(ink: Plate, fine: Plate, x, y, z, aim: float) -> None:
    a = math.radians(aim)
    for t in (90, 210, 330):
        fine.beam("mahogany", (x + 0.05 * math.cos(math.radians(t)), y + 0.05 * math.sin(math.radians(t)), z), (x, y, z + 0.12), 0.012)
    d = Vector((math.cos(a) * 0.86, math.sin(a) * 0.86, 0.50))
    c = Vector((x, y, z + 0.13))
    fine.rod("brass", c - d * 0.09, c + d * 0.13, 0.014, 0.020, segs=10)
    fine.worker(x - 0.13 * math.cos(a), y - 0.13 * math.sin(a), z, face=aim, pose="work", coat=fine.rng.choice(("indigo", "madder", "umber")), hat="topper", s=S)


# ---- Chapter 7: Greenwich ---------------------------------------------------------------------------------------------
TERRACE_Z = 0.64
TERRACE = [(-0.98, -0.34), (-0.62, -0.66), (0.44, -0.78), (0.94, -0.46), (0.98, 0.36), (0.42, 0.84), (-0.66, 0.86), (-0.98, 0.50)]


def _hill_z(r: float, a: float) -> float:
    """Height of the lawn at radius `r` and angle `a` (radians) from the middle of the hill."""
    rim = 1.50 + 0.045 * math.sin(3 * a + 1.0)
    t = max(0.0, min(1.0, (rim - r) / (rim - 0.80)))
    return 0.03 + 0.47 * (t * t * (3 - 2 * t)) ** 0.85 + 0.016 * math.sin(5 * a) * math.sin(math.pi * t)


def _greenwich_hill(k: Plate, fine: Plate, ox, oy) -> None:
    at = lambda r, deg, up=0.0: (ox + r * math.cos(math.radians(deg)), oy + r * math.sin(math.radians(deg)), _hill_z(r, math.radians(deg)) + up)
    radii, n = (0.60, 0.80, 0.92, 1.04, 1.16, 1.28, 1.40, 1.50, 1.56), 60
    bm = k.bm(LAWN, smooth=True)
    rows = [[bm.verts.new(at(r, 360.0 * i / n)) for i in range(n)] for r in radii] + [[bm.verts.new(at(1.565, 360.0 * i / n, -0.06)) for i in range(n)]]
    for p, q in zip(rows, rows[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((p[i], q[i], q[j], p[j]))
    # The path climbs in two turns from the park gate to the terrace steps
    turns = ((1.53, -44), (1.38, -62), (1.29, -90), (1.18, -124), (1.08, -128), (0.99, -104), (0.86, -78))
    pts = []
    for (r0, a0), (r1, a1) in zip(turns, turns[1:]):
        pts += [at(r0 + (r1 - r0) * i / 7, a0 + (a1 - a0) * i / 7, 0.012) for i in range(7)]
    pts.append(at(0.84, -76, 0.02))
    bm = k.bm(GRAVEL)
    edges = []
    for i, p in enumerate(pts):
        d = Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])
        side = Vector((-d.y, d.x, 0)).normalized() * 0.052
        edges.append((bm.verts.new(Vector(p) - side), bm.verts.new(Vector(p) + side)))
    for (a, b), (c, d) in zip(edges, edges[1:]):
        bm.faces.new((a, c, d, b))
    # Shepherd gate with its public clock
    gx, gy, _ = at(1.52, -44)
    for dx, dy in ((-0.075, -0.075), (0.075, 0.075)):
        k.box(BRICK, gx + dx, gy + dy, 0.15, 0.09, 0.09, 0.30), k.box(STONE, gx + dx, gy + dy, 0.315, 0.12, 0.12, 0.04)
    k.cyl("brass", gx - 0.075, gy - 0.13, 0.20, 0.050, 0.050, 0.03, segs=16, axis="Y"), k.cyl("paper", gx - 0.075, gy - 0.147, 0.20, 0.037, 0.037, 0.01, segs=16, axis="Y")

    for deg, r, s in ((28, 1.24, 1.15), (52, 1.32, 1.3), (76, 1.18, 1.1), (100, 1.34, 1.35), (126, 1.20, 1.15), (150, 1.32, 1.3), (176, 1.22, 1.05), (8, 1.36, 1.0), (202, 1.38, 0.9), (-14, 1.42, 0.8)):
        _street_tree(k, *at(r, deg), s=s, mat="sage" if int(deg) % 4 else "moss")
    # Picnics on the grass, under a parasol
    for deg, r, cloth in ((-148, 1.24, "madder"), (-26, 1.20, "indigo"), (-108, 1.42, "cream")):
        x, y, z = at(r, deg, 0.012)
        k.box(cloth, x, y, z + 0.004, 0.16, 0.11, 0.008, rot=(0.30, 0, 0.3))
        for i, (dx, dy) in enumerate(((-0.10, 0.02), (0.09, 0.04), (0.02, 0.09))):
            hr, ha = math.hypot(x + dx - ox, y + dy - oy), math.atan2(y + dy - oy, x + dx - ox)
            fine.worker(x + dx, y + dy, _hill_z(hr, ha) - 0.04, face=(0, 180, 270)[i], pose="sit", s=S, coat=("rose", "slateblue", "cream")[i], skirt=i != 1, hat=("bonnet", "topper", "bonnet")[i])
        fine.cyl("paper" if cloth != "cream" else "rose", x + 0.10, y + 0.05, z + 0.17, 0.070, 0.006, 0.045, segs=10)
        fine.box("oak", x, y, z + 0.025, 0.045, 0.035, 0.03)
    # Strollers on the path, deer under the trees, a boy's kite above them all
    for i, (deg, r, f, coat, skirt, hat) in enumerate(((-68, 1.355, 180, "charcoal", False, "topper"), (-74, 1.335, 180, "plum", True, "bonnet"), (-112, 1.225, 165, "moss", False, "bowler"), (-119, 1.045, 20, "madder", True, "bonnet"), (-94, 0.94, 40, "umber", False, "topper"))):
        fine.worker(*at(r, deg, 0.012), face=f, pose="stride" if not skirt else "stand", coat=coat, skirt=skirt, hat=hat, s=S)
    for deg, r, f in ((-164, 1.34, 200), (-172, 1.28, 150), (-8, 1.22, 340)):
        fine.horse(*at(r, deg), face=f, s=S * 0.62, mat="tan")
    x, y, z = at(1.10, -160)
    fine.worker(x, y, z, face=150, pose="reach", coat="indigo", hat="cap", s=S)
    fine.tube("cream", [(x - 0.04, y, z + 0.17), (x - 0.22, y - 0.06, z + 0.48), (x - 0.42, y - 0.08, z + 0.84)], 0.004, segs=4, joints=False)
    k.plate("vermilion", [(0, -0.10), (0.065, 0.03), (0, 0.08), (-0.065, 0.03)], y - 0.08, 0.01, at=(x - 0.43, z + 0.90))


def _terrace(k: Plate, fine: Plate, ox, oy) -> None:
    # Freestyle inks long buried edges through the lawn, so every wall stops just under the grass
    lawn = lambda x, y: _hill_z(math.hypot(x, y), math.atan2(y, x)) - 0.03
    k.prism(BRICK, TERRACE, ox, oy, [lawn(x, y) for x, y in TERRACE], TERRACE_Z - 0.03)
    k.prism(STONE, [(px * 1.02, py * 1.02) for px, py in TERRACE], ox, oy, TERRACE_Z - 0.035, TERRACE_Z)
    k.prism("#CFC3A6", [(px * 0.93, py * 0.93) for px, py in TERRACE], ox, oy, TERRACE_Z - 0.01, TERRACE_Z + 0.006)
    # Buttresses, and the prime meridian running out across the lawn
    for x, y in ((-0.80, -0.51), (-0.30, -0.71), (0.70, -0.63)):
        z0 = lawn(x, y)
        k.box(STONE, ox + x, oy + y, (z0 + 0.62) / 2, 0.07, 0.07, 0.62 - z0)
    fine.box(GOLD, ox - 0.42, oy - 0.42, TERRACE_Z + 0.008, 0.035, 0.52, 0.012)
    for i in range(6):
        r = 0.74 + 0.13 * i
        fine.box(GOLD, ox - 0.42, oy - r, _hill_z(math.hypot(0.42, r), math.atan2(-r, -0.42)) + 0.012, 0.035, 0.09, 0.012)
    for (ax, ay), (bx, by) in zip(TERRACE, TERRACE[1:] + TERRACE[:1]):
        n = max(2, int(math.hypot(bx - ax, by - ay) / 0.085))
        for i in range(n):
            t = i / n
            fine.box("iron", ox + ax + (bx - ax) * t, oy + ay + (by - ay) * t, TERRACE_Z + 0.045, 0.012, 0.012, 0.09)
        fine.beam("iron", (ox + ax, oy + ay, TERRACE_Z + 0.09), (ox + bx, oy + by, TERRACE_Z + 0.09), 0.014)
    _public_telescope(k, fine, ox - 0.12, oy - 0.62, TERRACE_Z, -70)
    _public_telescope(k, fine, ox + 0.62, oy - 0.52, TERRACE_Z, -30)
    for x, y, f, coat, skirt, hat in ((-0.72, -0.40, 280, "plum", True, "bonnet"), (-0.62, -0.38, 260, "charcoal", False, "topper"), (0.18, -0.64, 120, "rose", True, "bonnet"), (0.28, -0.62, 170, "slateblue", False, "bowler"), (0.80, -0.30, 200, "teal", True, "bonnet")):
        fine.worker(ox + x, oy + y, TERRACE_Z, face=f, coat=coat, skirt=skirt, hat=hat, s=S)
    for x, y in ((-0.88, -0.36), (0.42, -0.70)):
        fine.lamp(ox + x, oy + y, TERRACE_Z, h=1.9, s=0.13)


def _observatory(k: Plate, fine: Plate, ox, oy) -> None:
    z = TERRACE_Z
    rx, ry = ox + 0.14, oy + 0.06
    # Rotunda
    k.cyl(STONE, rx, ry, z + 0.07, 0.68, 0.66, 0.14, segs=32)
    k.cyl(BRICK, rx, ry, z + 0.50, 0.605, 0.60, 0.74, segs=32)
    k.cyl(STONE, rx, ry, z + 0.51, 0.625, 0.625, 0.05, segs=32), k.cyl(STONE, rx, ry, z + 0.88, 0.67, 0.67, 0.07, segs=32)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        k.box(STONE, rx + 0.605 * math.cos(a), ry + 0.605 * math.sin(a), z + 0.50, 0.05, 0.10, 0.72, rot=(0, 0, a))
        a = 360.0 * i / 8
        for zs, h in ((0.19, 0.17), (0.58, 0.15)):
            k.pane(rx + 0.603 * math.cos(math.radians(a)), ry + 0.603 * math.sin(math.radians(a)), z + zs, 0.15, h, facing=a)
    # Dome with the great refractor in its slit
    slit = -40.0
    zd = z + 0.95
    k.cyl("brass", rx, ry, zd, 0.625, 0.625, 0.05, segs=36)
    k.cyl("#3C4C58", rx, ry, zd + 0.22, 0.52, 0.34, 0.44, segs=24)
    k.dome(VERDE, RIB, rx, ry, zd + 0.02, 0.60, 0.74, slit=(slit, 19.0), bulge=0.10)
    d = Vector((math.cos(math.radians(slit)) * 0.80, math.sin(math.radians(slit)) * 0.80, 0.60))
    o = Vector((rx, ry, zd + 0.16))
    k.rod("brass", o + d * 0.05, o + d * 0.62, 0.080, 0.098, segs=16), k.rod("#33524C", o + d * 0.62, o + d * 0.92, 0.098, 0.105, segs=16)
    k.rod("brass", o + d * 0.90, o + d * 0.98, 0.125, segs=16), k.rod("glass", o + d * 0.975, o + d * 0.99, 0.100, segs=16)
    # Armillary crown at the height of the chapter's beacon
    zc = OBS_BEACON + 0.10
    k.rod("brass", (rx, ry, zd + 0.74), (rx, ry, zc - 0.17), 0.035, 0.022)
    fine.ring(GOLD, (rx, ry, zc), 0.19, 0.020, normal=(0.45, -1, 0.1), segs=32), fine.ring(GOLD, (rx, ry, zc), 0.165, 0.016, normal=(0.2, -0.45, 1), segs=32)
    k.ball(GOLD, rx, ry, zc, 0.070)
    fine.rod(GOLD, (rx, ry, zc - 0.18), (rx, ry, zc + 0.22), 0.012, 0.008)

    # Transit wing with its meridian shutters thrown open
    wx, wy = ox - 0.60, oy + 0.10
    k.box(STONE, wx, wy, z + 0.05, 0.70, 0.62, 0.10), k.box(BRICK, wx, wy, z + 0.30, 0.64, 0.56, 0.42), k.box(STONE, wx, wy, z + 0.52, 0.69, 0.61, 0.05)
    k.gabled("slate", wx, wy, z + 0.54, 0.70, 0.62, 0.30)
    slope = math.atan2(0.30, 0.31)
    k.box("coal", wx + 0.02, wy - 0.155, z + 0.70, 0.10, 0.36, 0.02, rot=(slope, 0, 0))
    for s in (-1, 1):
        k.box(VERDE, wx + 0.02 + s * 0.095, wy - 0.165, z + 0.725, 0.09, 0.36, 0.02, rot=(slope, 0, 0))
    for dx in (-0.17, 0.17):
        k.pane(wx + dx, wy - 0.28, z + 0.15, 0.13, 0.18)
    k.box(BRICK, wx - 0.24, wy + 0.16, z + 0.76, 0.12, 0.12, 0.44), k.box(STONE, wx - 0.24, wy + 0.16, z + 0.98, 0.15, 0.15, 0.04)

    # Time-ball turret; the ball has just been hoisted
    tx, ty = ox - 0.50, oy + 0.56
    k.cyl(BRICK, tx, ty, z + 0.44, 0.22, 0.20, 0.88, segs=8), k.cyl(STONE, tx, ty, z + 0.90, 0.25, 0.25, 0.06, segs=8)
    k.lathe(VERDE, tx, ty, z + 0.93, [(0.22, 0), (0.17, 0.05), (0.06, 0.12), (0.03, 0.18)], segs=8)
    fine.rod("cream", (tx, ty, z + 1.08), (tx, ty, z + 1.66), 0.022, 0.014)
    k.ball("vermilion", tx, ty, z + 1.37, 0.105)
    fine.beam("iron", (tx - 0.10, ty, z + 1.58), (tx + 0.10, ty, z + 1.58), 0.018)

    # Altazimuth pavilion on the east bastion
    px, py = ox + 0.80, oy + 0.10
    k.cyl(STONE, px, py, z + 0.03, 0.18, 0.18, 0.06, segs=8), k.cyl(BRICK, px, py, z + 0.20, 0.15, 0.15, 0.30, segs=8), k.cyl(STONE, px, py, z + 0.36, 0.175, 0.175, 0.04, segs=8)
    k.dome(VERDE, RIB, px, py, z + 0.38, 0.15, 0.17, ribs=6)
    k.pane(px, py - 0.142, z + 0.06, 0.085, 0.13)


OBS_BEACON = LC.DISTRICTS[7].beacon_z


# ---- Chapter 8: the Royal Mint --------------------------------------------------------------------------------------------
YARD = [(-0.86, -1.24), (0.86, -1.24), (1.30, -0.78), (1.30, 0.80), (0.98, 1.16), (-0.98, 1.16), (-1.30, 0.80), (-1.30, -0.78)]


def _guard(k: Plate, x, y, z, face) -> None:
    k.worker(x, y, z, face=face, coat="#BE3A30", legs="#2E3440", hat="none", s=S)
    k.ball("coal", x, y, z + 1.36 * S, 0.145 * S, sz=1.4, detail=1)
    a = math.radians(face)
    hx, hy = x + math.sin(a) * 0.20 * S, y - math.cos(a) * 0.20 * S
    k.beam("umber", (hx, hy, z + 0.5 * S), (hx, hy, z + 1.8 * S), 0.05 * S)


def _bullion_wagon(k: Plate, x, y, z, face) -> None:
    k.cart(x, y, z, face=face, s=S * 1.12, load="none", body="#33475E")
    a = math.radians(face)
    k.box("#33475E", x, y, z + 0.135, 0.19, 0.105, 0.10, rot=(0, 0, a)), k.box("coal", x, y, z + 0.19, 0.205, 0.12, 0.012, rot=(0, 0, a))
    k.box(GOLD, x, y, z + 0.135, 0.09, 0.110, 0.045, rot=(0, 0, a))
    k.worker(x + math.cos(a) * 0.08, y + math.sin(a) * 0.08, z + 0.15, face=face, pose="sit", coat="umber", hat="topper", s=S)


def _forecourt(k: Plate, fine: Plate, mx, my) -> None:
    zg = 0.04
    k.prism(SHADE, [(px * 1.03, py * 1.03) for px, py in YARD], mx, my, -0.02, 0.028)
    k.prism("#CDC2A9", YARD, mx, my, 0.0, zg)
    # Carriage sweep of darker setts round a bronze statue of the Queen
    k.prism("cobble", [(-0.15, -1.24), (0.15, -1.24), (0.24, -1.10), (0.92, -1.04), (1.06, -0.86), (-1.06, -0.86), (-0.92, -1.04), (-0.24, -1.10)], mx, my, zg - 0.01, zg + 0.008)
    # Railing with stone piers, gate and the sentries' boxes
    walls = ((YARD[7], YARD[0]), (YARD[0], (-0.20, -1.24)), ((0.20, -1.24), YARD[1]), (YARD[1], YARD[2]), (YARD[2], YARD[3]), (YARD[6], YARD[7]))
    for (ax, ay), (bx, by) in walls:
        k.beam(PORTLAND, (mx + ax, my + ay, zg + 0.03), (mx + bx, my + by, zg + 0.03), 0.055, 0.06)
        n = int(math.hypot(bx - ax, by - ay) / 0.055)
        for i in range(1, n):
            t = i / n
            fine.box("iron", mx + ax + (bx - ax) * t, my + ay + (by - ay) * t, zg + 0.12, 0.011, 0.011, 0.14)
        fine.beam("iron", (mx + ax, my + ay, zg + 0.17), (mx + bx, my + by, zg + 0.17), 0.014)
    for px, py in (YARD[7], YARD[0], YARD[1], YARD[2], YARD[3], YARD[6]):
        k.box(PORTLAND, mx + px, my + py, zg + 0.13, 0.10, 0.10, 0.26), k.ball(GOLD, mx + px, my + py, zg + 0.29, 0.042, detail=1)
    for s in (-1, 1):
        gx, gy = mx + s * 0.20, my - 1.24
        k.box(PORTLAND, gx, gy, zg + 0.19, 0.12, 0.12, 0.38), k.box(STONE, gx, gy, zg + 0.39, 0.16, 0.16, 0.04), k.ball(GOLD, gx, gy, zg + 0.45, 0.055)
        for i in range(4):
            fine.box("iron", gx - s * (0.075 + 0.022 * i), gy + 0.03 + 0.045 * i, zg + 0.15, 0.012, 0.012, 0.26)
        bx, by = mx + s * 0.42, my - 1.13
        k.box("#40607F", bx, by, zg + 0.13, 0.12, 0.12, 0.26), k.pane(bx, by - 0.060, zg + 0.01, 0.07, 0.16, mat="coal")
        k.hipped("slate", bx, by, zg + 0.26, 0.15, 0.15, 0.07, 0.074, 0.074)
        _guard(fine, bx + s * 0.13, by - 0.05, zg, 270)
        fine.lamp(mx + s * 1.10, my - 0.80, zg, h=1.9, s=0.14)
    # Two wagons with their escorts: one laden in the sweep, one leaving by the gate
    _bullion_wagon(fine, mx - 0.72, my - 0.98, zg, 0)
    for dx, dy in ((-0.90, -0.88), (-0.52, -0.87), (-0.94, -1.08), (-0.30, -0.90)):
        _guard(fine, mx + dx, my + dy, zg, 0)
    _bullion_wagon(fine, mx + 0.50, my - 0.96, zg, 180)
    for dx, dy in ((0.72, -0.86), (0.76, -1.04), (0.30, -0.86)):
        _guard(fine, mx + dx, my + dy, zg, 180)
    for x, y, f, coat, skirt, hat in ((-0.06, -0.90, 90, "charcoal", False, "topper"), (0.05, -0.92, 100, "plum", True, "bonnet"), (0.98, -0.62, 200, "umber", False, "topper"), (1.12, -0.30, 260, "moss", False, "bowler"), (-1.12, -0.40, 290, "slateblue", False, "topper"), (-1.10, -0.55, 80, "rose", True, "bonnet"), (0.03, -1.36, 90, "indigo", False, "topper")):
        fine.worker(mx + x, my + y, zg if y > -1.24 else 0.0, face=f, coat=coat, skirt=skirt, hat=hat, s=S)


def _mint_front(k: Plate, mx, my) -> None:
    zg, hy = 0.04, my + 0.06
    k.box(SHADE, mx, hy, zg + 0.05, 1.80, 1.08, 0.10)
    for i in range(3):
        k.box(STONE, mx, my - 0.72 + 0.055 * i, zg + 0.022 + 0.040 * i, 1.24 - 0.05 * i, 0.16, 0.044)
    # Rusticated ground storey, plain upper storey, end pavilions brought forward
    k.box("#C3B89F", mx, hy, zg + 0.24, 1.64, 0.94, 0.28)
    k.box(PORTLAND, mx, hy, zg + 0.64, 1.60, 0.90, 0.54)
    k.box(STONE, mx, hy, zg + 0.39, 1.70, 1.00, 0.04), k.box(STONE, mx, hy, zg + 0.94, 1.74, 1.04, 0.08)
    for s in (-1, 1):
        px = mx + s * 0.78
        k.box("#C3B89F", px, hy, zg + 0.24, 0.34, 1.06, 0.29), k.box(PORTLAND, px, hy, zg + 0.68, 0.32, 1.02, 0.62)
        k.box(STONE, px, hy, zg + 0.39, 0.38, 1.10, 0.045), k.box(STONE, px, hy, zg + 1.00, 0.40, 1.12, 0.08)
        k.hipped("slate", px, hy, zg + 1.04, 0.36, 1.06, 0.16, 0.15, 0.18)
        k.pane(px, hy - 0.53, zg + 0.12, 0.13, 0.14), k.pane(px, hy - 0.51, zg + 0.50, 0.12, 0.26, arched=False)
        for dy in (-0.32, 0.0, 0.32):
            k.pane(px + s * 0.17, hy + dy, zg + 0.12, 0.13, 0.14, facing=0 if s > 0 else 180), k.pane(px + s * 0.16, hy + dy, zg + 0.50, 0.12, 0.26, facing=0 if s > 0 else 180, arched=False)
    k.hipped("slate", mx, hy, zg + 0.98, 1.24, 0.98, 0.22, 0.20, 0.36)
    # Portico
    py = hy - 0.62
    for i in range(6):
        cx = mx - 0.49 + 0.196 * i
        k.box(STONE, cx, py, zg + 0.145, 0.11, 0.11, 0.05), k.cyl(PORTLAND, cx, py, zg + 0.52, 0.045, 0.036, 0.70, segs=14), k.box(STONE, cx, py, zg + 0.88, 0.105, 0.105, 0.045)
    k.pane(mx, hy - 0.505, zg + 0.10, 0.17, 0.38, mat="mahogany")
    for dx in (-0.33, 0.33):
        k.pane(mx + dx, hy - 0.45, zg + 0.46, 0.12, 0.26, arched=False)
    k.box(STONE, mx, py + 0.10, zg + 0.95, 1.20, 0.36, 0.09), k.box(STONE, mx, py + 0.09, zg + 1.02, 1.30, 0.42, 0.05)
    k.plate(PORTLAND, [(-0.62, 0), (0.62, 0), (0, 0.31)], py + 0.10, 0.36, at=(mx, zg + 1.045))
    for s in (-1, 1):
        k.beam(STONE, (mx + s * 0.67, py + 0.08, zg + 1.06), (mx, py + 0.08, zg + 1.39), 0.42, 0.05)
    k.cyl(GOLD, mx, py - 0.09, zg + 1.155, 0.085, 0.085, 0.03, segs=22, axis="Y")


def _mint_clock_tower(k: Plate, mx, my) -> None:
    zg, ty = 0.04, my + 0.16
    k.box(PORTLAND, mx, ty, zg + 1.30, 0.52, 0.52, 0.56), k.box(STONE, mx, ty, zg + 1.59, 0.62, 0.62, 0.06)
    k.cyl("brass", mx, ty - 0.265, zg + 1.38, 0.155, 0.155, 0.03, segs=26, axis="Y"), k.cyl("paper", mx, ty - 0.285, zg + 1.38, 0.125, 0.125, 0.012, segs=26, axis="Y")
    k.beam("coal", (mx, ty - 0.295, zg + 1.38), (mx - 0.055, ty - 0.295, zg + 1.43), 0.008, 0.026), k.beam("coal", (mx, ty - 0.295, zg + 1.38), (mx + 0.03, ty - 0.295, zg + 1.475), 0.008, 0.022)
    k.pane(mx + 0.26, ty, zg + 1.26, 0.14, 0.18, facing=0)
    k.box("#3C4C58", mx, ty, zg + 1.74, 0.34, 0.34, 0.26)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(PORTLAND, mx + sx * 0.18, ty + sy * 0.18, zg + 1.74, 0.09, 0.09, 0.26)
    k.box(STONE, mx, ty, zg + 1.89, 0.54, 0.54, 0.05)
    k.lathe("lead", mx, ty, zg + 1.91, [(0.30, 0), (0.21, 0.07), (0.10, 0.18), (0.045, 0.24)], segs=8)
    # A gilt sovereign for a weathervane, at the height of the chapter's beacon
    zc = MINT_BEACON + 0.18
    k.rod("brass", (mx, ty, zg + 2.12), (mx, ty, zc - 0.10), 0.024)
    k.cyl(GOLD, mx, ty, zc, 0.135, 0.135, 0.045, segs=28, axis="Y"), k.ring("#B98A2F", (mx, ty - 0.026, zc), 0.098, 0.012, segs=24, tube=4)


def _melting_yard(k: Plate, fine: Plate, mx, my) -> None:
    """Brick melting houses behind the stone front, their stacks smoking over its roof."""
    zg, y = 0.04, my + 0.88
    k.box("redbrick", mx, y, zg + 0.36, 1.80, 0.42, 0.72), k.box(STONE, mx, y, zg + 0.73, 1.86, 0.48, 0.04)
    k.gabled("slate", mx, y, zg + 0.75, 1.86, 0.48, 0.22), k.box("iron", mx, y, zg + 0.97, 1.10, 0.12, 0.10)
    for dx, h, r, mat in ((-0.74, 1.95, 0.105, "redbrick"), (-0.44, 1.62, 0.090, "sandstone"), (0.46, 1.66, 0.090, "sandstone"), (0.76, 2.02, 0.105, "redbrick")):
        x = mx + dx
        k.box(STONE, x, y + 0.02, zg + 0.80, r * 2.9, r * 2.9, 0.16)
        k.lathe(mat, x, y + 0.02, zg + 0.1, [(r, 0.6), (r * 0.74, h * 0.90), (r * 1.05, h * 0.92), (r * 1.05, h * 0.97), (r * 0.8, h)], segs=14)
        k.cyl(STONE, x, y + 0.02, zg + 0.1 + h * 0.70, r * 0.95, r * 0.93, 0.035, segs=14)
        k.smoke(x, y + 0.02, zg + 0.12 + h, s=0.19 if h > 1.8 else 0.15, puffs=6, drift=(1.1, 0.25), mat="darksmoke")
    for i, (dx, dy) in enumerate(((1.10, 0.55), (1.14, 0.42), (-1.12, 0.50))):
        fine.heap("coal", mx + dx, my + dy, zg, r=0.07, h=0.05, n=6)
        fine.worker(mx + dx, my + dy - 0.14, zg, face=90, pose="work", coat=("umber", "slateblue", "madder")[i], hat="cap", s=S)


MINT_BEACON = LC.DISTRICTS[8].beacon_z


def build_observatory_mint():
    """Build Greenwich Observatory and the Royal Mint; returns the `LDN_ObsMint` collection."""
    coll = LC.get_or_create_collection(LC.COLL_OBS_MINT, clear=True)
    shared = LC.get_or_create_collection("NoInk", clear=False)
    for obj in [o for o in shared.objects if o.name.startswith("ObsMint_")]:
        bpy.data.objects.remove(obj, do_unlink=True)
    ink, fine = Plate(coll, "ObsMint", seed=1675), Plate(shared, "ObsMint_fine", seed=1810)

    ox, oy = LC.DISTRICTS[7].x, LC.DISTRICTS[7].y
    _greenwich_hill(ink, fine, ox, oy)
    _terrace(ink, fine, ox, oy)
    _observatory(ink, fine, ox, oy)

    mx, my = LC.DISTRICTS[8].x, LC.DISTRICTS[8].y
    _forecourt(ink, fine, mx, my)
    _mint_front(ink, mx, my)
    _mint_clock_tower(ink, mx, my)
    _melting_yard(ink, fine, mx, my)

    ink.finish()
    fine.finish()
    return coll


if __name__ == "__main__":
    build_observatory_mint()
