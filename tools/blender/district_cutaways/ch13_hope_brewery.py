"""Ch13 district cutaway: Hope Brewery.

A tower brewery of stock brick, read from the top down as the making of beer:
  - Roof: three malt kilns with white cowls, the third cut open over its drying floor, and the brewhouse tower with the cold
    liquor tank in its loft and a louvred lantern on the ridge.
  - Z =  0.0  Maltings and mash house, in `_ch13_mash.py`. Cream walls, oak boards on iron joists.
  - Z = -3.4  Copper house and fermenting room, in `_ch13_copper.py`. Stock brick, wet stone flags on jack arches.
  - Z = -6.8  Cellars and cooperage, in `_ch13_cellar.py`. Brick vaults on cold stone.
  - Right: the yard with a loaded dray and the tall stack, and below it the brewery's well.

This file is the building. Whatever stands in the rooms belongs to the three modules, so nothing here comes nearer to the back
row than y = 1.95.
"""

from __future__ import annotations

import importlib
import math
import os
import pathlib
import random
import sys

_BLENDER_DIR = str(pathlib.Path(__file__).resolve().parent.parent)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
from mathutils import Matrix, Vector

import coords
import engraving_style as es
from district_cutaways import _arch_kit as ak
from district_cutaways.ch11_iron_foundry import PlateKit

# Each has `build(k, z)`, which puts the eight machines of a floor and its people on level `z`. No walls, floors or roof.
FLOORS = ("_ch13_mash", "_ch13_copper", "_ch13_cellar")

FRONT, BACK = -2.10, 2.20
LIFT_X, LIFT_Y = -5.17, -0.60  # keep x < LIFT_X, y < LIFT_Y clear: the app draws the moving cage there
COLUMNS = (-4.85, -2.4, 0.0, 2.4, 4.85)
EAVE = 3.00                    # lower edge of the front beam under the roof
DECK = 3.30                    # floor of the lofts

STOCK = "stock"                # yellow London stock brick
SIDE = "yardside"              # the same brick on the wall to the yard, which lies in the shade all day
DAY = "daylight"               # panes that glow with daylight
BLUE = "bluebrick"             # hard blue brick, as laid in damp cellars
PLASTER = "#EADFC6"
LIVERY = "#3E6A54"             # the green of the firm
BOARD_A, BOARD_B = "#B48E5C", "#D3BD93"
FLAG_A, FLAG_B, FLAG_C = "#9C9484", "#A59C88", "#8B8474"
MALT = "#E0C58A"

# Materials with a name of their own: (name, color, glow). The pen lays bricks on whatever is called Brick, and the panes share
# the wash that the mills of chapter 1 already have.
OWN = {STOCK: ("Eng_CreamBrick", "#C6A871", 0.0), SIDE: ("CH13_YardBrick", "#C6A871", 0.0), DAY: ("CH01_daylight", "#E6ECE2", 0.45), BLUE: ("Eng_BlueBrick", "#5C6470", 0.0)}


class BreweryKit(PlateKit):
    """`PlateKit` plus stock brick, blue brick and daylight."""

    def finish(self) -> None:
        for key in [q for q in self._bms if q[0] in OWN]:
            bm = self._bms.pop(key)
            name, color, glow = OWN[key[0]]
            rgb = es.hex_to_linear_rgb(color)
            mat = es.make_engraved_material(name, rgb, hatch_scale=18.0, emission_rgb=rgb, emission_strength=glow, hatch_strength=0.3)
            ak.new_mesh_obj(f"{self.prefix}_{key[0]}", bm, self.coll, mat, smooth=key[1])
        super().finish()

    def plate(self, mat, pts, t) -> None:
        """Flat polygon in space, `t` thick to the side its normal points to: roof slopes and boards that lie askew."""
        pts = [Vector(p) for p in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized() * t
        bm = self.bm(mat)
        lo, hi = [bm.verts.new(p) for p in pts], [bm.verts.new(p + n) for p in pts]
        bm.faces.new(lo)
        bm.faces.new(hi[::-1])
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((lo[i], hi[i], hi[j], lo[j]))

    def slates(self, a, b, c, d, n) -> None:
        """Roof slope of `n` courses, each lying on the one below it. `a` to `b` is its lower edge as seen from outside, `d` to `c` the upper."""
        a, b, c, d = (Vector(p) for p in (a, b, c, d))
        out = (b - a).cross(d - a).normalized()
        self.plate("slate", (a, b, c, d), 0.02)
        for i in range(n):
            la, lb, ua, ub = a.lerp(d, i / n), b.lerp(c, i / n), a.lerp(d, (i + 1) / n), b.lerp(c, (i + 1) / n)
            self._course("slate", la, lb, ub, ua, out, 0.060)
            wide = (lb - la).length
            for _ in range(round(wide / 0.85)):  # here and there a slate that sits a little proud
                u, w = self.rng.uniform(0.04, 0.92), 0.20 / wide
                p, q = la.lerp(lb, u), la.lerp(lb, min(0.98, u + w))
                self._course(self.rng.choice(("slate", "slate", "lead")), p, q, ua.lerp(ub, min(0.98, u + w)), ua.lerp(ub, u), out, 0.075)

    def _course(self, mat, la, lb, ub, ua, out, lift) -> None:
        bm = self.bm(mat)
        lo = [bm.verts.new(p) for p in (la, lb, ub, ua)]
        hi = [bm.verts.new(p + out * h) for p, h in ((la, lift), (lb, lift), (ub, 0.022), (ua, 0.022))]
        bm.faces.new(lo)
        bm.faces.new(hi[::-1])
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((lo[i], hi[i], hi[j], lo[j]))

    def text(self, string, x, y, z, size=0.3, mat="charcoal", depth=0.012, **more) -> None:
        """As in the kit, but the curves of large letters are round."""
        super().text(string, x, y, z, size=size, mat=mat, depth=depth, **more)
        if size > 0.3:
            obj = self.coll.objects[f"{self.prefix}_txt{self._text_i - 1}"]
            curve = bpy.data.curves.new("round", "FONT")
            curve.body, curve.size, curve.extrude, curve.align_x, curve.align_y, curve.resolution_u = string, size, depth, "CENTER", "CENTER", 6
            tmp = bpy.data.objects.new("round", curve)
            bpy.context.scene.collection.objects.link(tmp)
            mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            turn = math.radians(more.get("face", 270.0) - 270.0)
            mesh.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X"))
            mesh.materials.clear()
            mesh.materials.append(obj.data.materials[0])
            obj.data = mesh
            bpy.data.objects.remove(tmp, do_unlink=True)
            bpy.data.curves.remove(curve)

    def slab(self, mat, x0, x1, y0, y1, z, h) -> None:
        """Level slab with its top at `z`, left out where the lift runs."""
        if y0 < LIFT_Y and x0 < LIFT_X:
            if y1 <= LIFT_Y:
                x0 = LIFT_X
            else:
                self.slab(mat, LIFT_X, x1, y0, LIFT_Y, z, h)
                y0 = LIFT_Y
        if x1 - x0 > 0.03 and y1 - y0 > 0.01:
            self.box(mat, (x0 + x1) / 2, (y0 + y1) / 2, z - h / 2, x1 - x0, y1 - y0, h)

    def valve(self, x, y, z, r=0.13, mat="crimson", axis="Y") -> None:
        """Hand wheel facing the viewer, open between its spokes even when it is small."""
        self.ring(mat, x, y, z, r, 0.018, axis=axis, segs=14)
        for i in range(3):
            a = math.pi * i / 3 + 0.3
            self.beam(mat, (x - math.cos(a) * r, y, z - math.sin(a) * r), (x + math.cos(a) * r, y, z + math.sin(a) * r), 0.024)
        self.cyl("brass", x, y + 0.03, z, 0.035, 0.035, 0.14, segs=8, axis=axis)

    def cask(self, x, y, z, r=0.20, l=0.44, mat="timber", mark="") -> None:
        """Cask lying on `z` with its head to the viewer."""
        prof = [(0.78, -0.5), (0.96, -0.2), (1.0, 0.0), (0.96, 0.2), (0.78, 0.5)]
        for (ra, a), (rb, b) in zip(prof, prof[1:]):
            self.cyl(mat, x, y + (a + b) / 2 * l, z + r, r * rb, r * ra, (b - a) * l, segs=16, axis="Y")
        for h, q in ((-0.42, 0.88), (-0.20, 1.0), (0.20, 1.0)):
            self.cyl("iron", x, y + h * l, z + r, r * q, r * q, 0.035, segs=16, axis="Y")
        self.cyl("oak", x, y - l / 2 - 0.004, z + r, r * 0.66, r * 0.66, 0.02, segs=16, axis="Y")
        if mark:
            self.text(mark, x, y - l / 2 - 0.02, z + r, size=r * 0.8, mat="charcoal", depth=0.004)


# ---- walls, floors and windows -----------------------------------------------------------------------------------
def _window(k: BreweryKit, x, z0, w, h, frame="cream", ring="redbrick") -> None:
    """Round-headed brewery window with iron glazing bars, `h` from sill to crown."""
    r, y = w / 2, BACK - 0.02
    spring = z0 + h - r
    arc = [(x + math.cos(math.pi * i / 12) * r, spring + math.sin(math.pi * i / 12) * r) for i in range(13)]
    k.prism(DAY, [(x - r, z0), (x + r, z0)] + arc, y - 0.02, y + 0.04)
    ak.add_arch_ring(k.bm(ring), x, y - 0.03, spring, r, r, 0.11, 0.10, segs=9)
    for s in (-1, 1):
        k.box(frame, x + s * (r - 0.015), y - 0.04, (z0 + spring) / 2, 0.045, 0.05, spring - z0)
    k.box(frame, x, y - 0.035, z0 + h / 2, 0.028, 0.04, h)
    for i in range(3):
        k.box(frame, x, y - 0.035, z0 + 0.015 + (spring - z0) * i / 2, w, 0.04, 0.028)
    k.box("limestone", x, y - 0.06, z0 - 0.035, w + 0.16, 0.14, 0.07, bevel=0.01)


def _windows(k: BreweryKit, z, w, h, **kw) -> None:
    """The same row on every floor, in pairs beside the columns, so that the wall behind the machines stays empty."""
    for c in COLUMNS:
        for s in (-1, 1):
            if abs(c + s * 0.60) < 4.6:
                _window(k, c + s * 0.60, z, w, h, **kw)


def _column(k: BreweryKit, x, z, h, mat="iron") -> None:
    k.lathe(mat, x, 2.06, z, [(0.16, 0), (0.16, 0.10), (0.09, 0.18), (0.075, h - 0.55), (0.13, h - 0.46), (0.13, h - 0.36), (0.075, h - 0.3), (0.075, h)], segs=12)
    k.cyl("brass", x, 2.06, z + 0.20, 0.105, 0.10, 0.045, segs=12)


def _flags(k: BreweryKit, z, tones, rows, wide, seed, x1=5.42) -> None:
    """Paving slabs with open joints on a dark bed."""
    rng = random.Random(seed)
    k.slab("crypt", -5.8, x1, FRONT, 2.3, z - 0.02, 0.07)
    d = (BACK + 0.05 - FRONT) / rows
    for r in range(rows):
        x = -5.75 - rng.uniform(0, 0.6)
        while x < x1:
            w = rng.uniform(*wide)
            k.slab(rng.choice(tones), max(-5.75, x) + 0.012, min(x1, x + w) - 0.012, FRONT + r * d + (0.012 if r else -0.02), FRONT + (r + 1) * d - 0.012, z, 0.05)
            x += w


def _puddle(k: BreweryKit, x, y, z, r) -> None:
    n = 14
    pts = [(x + math.cos(2 * math.pi * i / n) * r * k.rng.uniform(0.75, 1.15), y + math.sin(2 * math.pi * i / n) * r * k.rng.uniform(0.38, 0.55)) for i in range(n)]
    k.prism("water", pts, z + 0.002, z + 0.008, plane="XY")


def _board_floor(k: BreweryKit, z) -> None:
    """Oak boards on iron joists whose sawn ends show at the cut."""
    n = 10
    for i in range(n):
        y = FRONT + (2.3 - FRONT) * i / n
        k.slab(BOARD_A if i % 2 else BOARD_B, -5.7, 5.42, y, y + (2.3 - FRONT) / n - 0.006, z, 0.06)
    k.slab("oak", LIFT_X, 5.42, FRONT - 0.05, FRONT, z + 0.005, 0.075)
    k.slab("cream", -5.7, 5.42, FRONT + 0.03, 2.25, z - 0.32, 0.03)
    k.slab("umber", -5.7, 5.42, FRONT + 0.45, 2.25, z - 0.06, 0.26)
    n = 20
    for i in range(n + 1):
        x = LIFT_X + 0.10 + (5.32 - LIFT_X - 0.10) * i / n
        k.box("iron", x, FRONT + 0.25, z - 0.19, 0.045, 0.56, 0.20)
        for dz in (-0.08, -0.30):
            k.box("iron", x, FRONT + 0.23, z + dz, 0.17, 0.58, 0.04)


def _jack_arches(k: BreweryKit, z) -> None:
    """Brick arches turned between iron girders, with the flags bedded on rubble over them."""
    n, st = 7, coords.SLAB_THICKNESS
    w = (5.42 - LIFT_X) / n
    for i in range(n):
        a, b = LIFT_X + i * w + 0.07, LIFT_X + (i + 1) * w - 0.07
        mid, half, rise = (a + b) / 2, (b - a) / 2, 0.13
        curve = [(mid - half + 2 * half * j / 12, z - st + 0.03 + rise * (1 - (2 * j / 12 - 1) ** 2)) for j in range(13)]
        k.prism("terracotta", curve + [(x, h + 0.085) for x, h in curve[::-1]], FRONT + 0.06, 2.25)
        for j in range(11):  # the bricks of the ring, on edge at the cut
            u = 2 * (j + 0.5) / 11 - 1
            k.box("redbrick" if j % 2 else "terracotta", mid + u * half, FRONT + 0.05, z - st + 0.073 + rise * (1 - u * u), 2 * half / 11 - 0.012, 0.12, 0.088, rot=(0, math.atan(2 * rise * u / half), 0))
        k.prism("#C6AE82", [(x, h + 0.085) for x, h in curve] + [(b, z - 0.08), (a, z - 0.08)], FRONT + 0.06, 2.25)
    for i in range(n + 1):
        x = min(5.36, max(LIFT_X + 0.11, LIFT_X + i * w))
        k.box("iron", x, 0.05, z - st / 2 - 0.05, 0.05, 4.4, st - 0.10)
        for dz in (-0.11, -st + 0.02):
            k.box("iron", x, FRONT + 0.03, z + dz, 0.22, 0.20, 0.045)


def _brick_end(k: BreweryKit, x, y, w, z0, z1, mats, step=0.24) -> None:
    """Cut end of a wall, long and short bricks in turn."""
    n = max(1, round((z1 - z0) / step))
    h = (z1 - z0) / n
    for i in range(n):
        k.box(mats[i % len(mats)], x, y, z0 + h * (i + 0.5), w * (1.08 if i % 2 else 0.92), 0.10, h - 0.012, bevel=0.008)


def _lantern(k: BreweryKit, x, y, z_top, drop=0.16) -> None:
    k.cyl("iron", x, y, z_top - drop / 2, 0.012, 0.012, drop, segs=6)
    z = z_top - drop
    k.cyl("iron", x, y, z - 0.03, 0.115, 0.03, 0.08, segs=8)
    k.cyl("glow", x, y, z - 0.145, 0.062, 0.085, 0.15, segs=8)
    k.cyl("iron", x, y, z - 0.23, 0.05, 0.07, 0.03, segs=8)


def _shell(k: BreweryKit) -> None:
    z0, z1, z2 = coords.FLOOR_ZS
    tops = {z0: EAVE, z1: z0 - 0.3, z2: z1 - 0.3}
    walls = {z0: PLASTER, z1: STOCK, z2: BLUE}
    ends = {z0: (STOCK, "redbrick"), z1: (STOCK, STOCK, "redbrick"), z2: ("limestone", "crypt")}
    for z, top in tops.items():
        mid, h = (z + top) / 2 - 0.02, top - z + 0.06
        if z != z2:
            k.box(walls[z], 0.0, BACK + 0.13, mid, 11.6, 0.26, h)
        k.box(walls[z], -5.60, 0.85, mid, 0.40, 2.90, h)
        k.box(SIDE if z != z2 else "crypt", 5.60, 0.12, mid, 0.40, 4.36, h)
        step = 0.36 if z == z2 else 0.24
        _brick_end(k, 5.60, FRONT - 0.03, 0.42, z, top, ends[z], step)
        _brick_end(k, -5.60, LIFT_Y - 0.03, 0.40, z - 0.3, top, ends[z], step)
        _brick_end(k, -5.06, FRONT + 0.02, 0.20, z, top, ends[z], step)
        for x in (-4.6, -2.4, 0.0, 2.4, 4.6):
            _lantern(k, x, FRONT + 0.16, top)
    for z in (z0, z1):  # tie plates at the floors
        k.box(STOCK, 5.60, FRONT - 0.02, z - 0.16, 0.42, 0.10, 0.30)
        k.cyl("iron", 5.60, FRONT - 0.10, z - 0.17, 0.15, 0.15, 0.05, segs=12, axis="Y")
        k.cyl("brass", 5.60, FRONT - 0.13, z - 0.17, 0.05, 0.05, 0.05, segs=8, axis="Y")

    # Maltings: plaster over a painted dado
    k.box("#D3BD93", 0.2, BACK - 0.02, 0.36, 10.4, 0.06, 0.72)
    k.box(LIVERY, 0.2, BACK - 0.03, 0.745, 10.4, 0.08, 0.06)
    _windows(k, 0.98, 0.56, 0.86)
    _board_floor(k, z0)
    # Copper house: bare brick with red courses
    for h in (0.62, 1.86):
        k.box("redbrick", 0.2, BACK - 0.01, z1 + h, 10.4, 0.05, 0.09)
    _windows(k, z1 + 0.94, 0.50, 0.70, frame="iron")
    _jack_arches(k, z1)
    _flags(k, z1, (FLAG_A, FLAG_B, "limestone"), 6, (0.7, 1.2), 5)
    k.box("iron", 0.10, 0.10, z1 + 0.004, 10.3, 0.15, 0.012)
    for i in range(69):
        k.box("limestone", -4.97 + i * 0.15, 0.10, z1 + 0.009, 0.05, 0.10, 0.010)
    for x, y, r in ((-2.38, -0.42, 0.36), (0.05, 0.62, 0.34), (2.45, -0.30, 0.38), (-4.72, 0.42, 0.28), (4.95, 0.55, 0.30), (0.0, -1.62, 0.32), (-2.45, -1.72, 0.25), (2.38, -1.70, 0.27)):
        _puddle(k, x, y, z1, r)
    for x in COLUMNS:
        _column(k, x, z0, EAVE - z0, LIVERY)
        _column(k, x, z1, z0 - 0.35 - z1)
    _vaults(k, z2)
    _flags(k, z2, (FLAG_C, FLAG_A, "crypt"), 5, (0.9, 1.5), 9)
    k.box("#5F574A", 0.10, 0.10, z2 + 0.002, 10.3, 0.09, 0.012)
    # Footings of dressed stone
    k.slab("crypt", -5.95, 5.8, FRONT, 2.4, z2 - 0.09, 0.26)
    for i in range(20):
        k.box(("limestone", "#B5A88E", "#A2957C")[i % 3], -6.04 + i * 0.607, FRONT - 0.04, z2 - 0.16, 0.585, 0.16, 0.26, bevel=0.02)
    k.box("crypt", -0.22, 0.05, -7.13, 12.44, 4.7, 0.14)
    k.box("crypt", 5.94, 0.10, -3.60, 0.26, 4.5, 7.1)
    for h in (0.9, 2.2):  # the yard side has the same red courses as the front
        k.box("redbrick", 5.81, 0.10, h, 0.04, 4.36, 0.09)
    ak.add_elevator_shaft(k.coll, k.prefix, z_top=2.95)


def _vaults(k: BreweryKit, z) -> None:
    """Four brick vaults that run back into the hill, seen at their mouths."""
    r, spring, top = 0.92, z + 0.98, z + 3.1
    k.box("crypt", 0.0, 2.72, z + 1.4, 11.6, 0.20, 3.3)
    for x in coords.STATION_XS:
        arc = [(x + math.cos(math.pi * i / 20) * r, spring + math.sin(math.pi * i / 20) * r) for i in range(21)]
        x0, x1 = x - 1.2, x + 1.2
        k.prism(BLUE, [(x1, z), (x1, top), (x0, top), (x0, z), (x - r, z)] + arc[::-1] + [(x + r, z)], BACK, 2.64)
        n = 15
        for i in range(n):  # the ring, brick by brick
            a = math.pi * (i + 0.5) / n
            k.box("limestone" if i % 2 else STOCK, x + math.cos(a) * (r + 0.09), BACK - 0.03, spring + math.sin(a) * (r + 0.09), 0.20, 0.12, math.pi * (r + 0.09) / n - 0.016, rot=(0, -a, 0))
    for s in (-1, 1):
        k.box(BLUE, s * 5.1, 2.42, z + 1.5, 0.62, 0.44, 3.2)
    for x in COLUMNS:
        x = max(-4.8, min(4.8, x))
        k.box(STOCK, x, 2.16, z + 0.62, 0.40, 0.16, 0.86)
        k.box("limestone", x, 2.14, z + 0.10, 0.50, 0.22, 0.20, bevel=0.015)
        k.box("limestone", x, 2.13, z + 1.08, 0.52, 0.26, 0.13, bevel=0.015)


# ---- what joins the floors ----------------------------------------------------------------------------------------
def _flanged(k: BreweryKit, mat, pts, r, every=0.85) -> None:
    """Pipe through `pts` with a bolted collar wherever two lengths meet."""
    k.tube(mat, pts, r, segs=10)
    for a, b in zip(pts, pts[1:]):
        va, d = Vector(a), Vector(b) - Vector(a)
        n = max(1, round(d.length / every))
        for i in range(n):
            p, u = va + d * ((i + 0.5) / n), d.normalized() * 0.025
            k.tube("brass", [tuple(p - u), tuple(p + u)], r * 1.3, segs=10, joints=False)


def _services(k: BreweryKit) -> None:
    z0, z1, z2 = coords.FLOOR_ZS
    y = 2.02
    # Malt chute: a boarded trunk from the loft past the mash house to the grains tub on the middle floor
    cx = -0.27
    k.box("oak", cx, y, (EAVE + z1 + 0.85) / 2, 0.22, 0.22, EAVE - z1 - 0.85)
    for z in (2.0, 1.1, 0.2, -1.2, -2.2):
        k.box("iron", cx, y, z, 0.25, 0.25, 0.05)
    k.box("umber", cx, y - 0.12, z0 + 0.65, 0.16, 0.03, 0.28)
    k.box("brass", cx + 0.03, y - 0.14, z0 + 0.65, 0.03, 0.03, 0.09)
    k.prism("oak", [(cx - 0.15, z1 + 0.92), (cx + 0.15, z1 + 0.92), (cx + 0.08, z1 + 0.66), (cx - 0.08, z1 + 0.66)], y - 0.13, y + 0.10)
    k.vat(cx, y - 0.08, z1, r=0.21, h=0.32, fill=MALT)
    # Wort main in the copper house, fed from the mash tun above, with a leg down to the porter in the cellar
    h = z1 + 1.99
    _flanged(k, "copper", [(-4.62, y, h), (5.40, y, h)], 0.065, every=1.2)
    _flanged(k, "copper", [(2.20, y, z0 + 0.62), (2.20, y, h)], 0.065, every=1.1)
    k.valve(2.20, y - 0.10, z0 + 0.66, r=0.13)
    _flanged(k, "copper", [(-4.62, y, h), (-4.62, y, z2 + 1.45)], 0.065, every=1.1)
    k.valve(-4.62, y - 0.12, z2 + 1.50, r=0.12)
    # Hot liquor, painted red, from the copper to the sparge arms and the loft
    _flanged(k, "crimson", [(-2.60, y, z1), (-2.60, y, EAVE)], 0.05, every=1.1)
    k.valve(-2.60, y - 0.09, z1 + 0.80, r=0.11, mat="iron")
    k.gauge(-2.40, 1.90, z0 + 1.45, 0.13)
    k.gauge(2.40, 1.90, z1 + 1.40, 0.13)
    # Line shaft in the cellar and the upright that carries its power to the top floor
    sy, sz = 1.98, z2 + 2.0  # the bevel wheels of the engine mesh with it at x = 1.91
    k.cyl("iron", 0.05, sy, sz, 0.05, 0.05, 10.2, segs=10, axis="X")
    for x in COLUMNS:
        x = max(-4.8, min(4.8, x))
        k.box("iron", x, sy + 0.09, sz - 0.02, 0.20, 0.26, 0.20, bevel=0.015)
        k.box("brass", x, sy - 0.05, sz, 0.11, 0.05, 0.13, bevel=0.01)
    for x, r in ((-2.02, 0.19), (2.12, 0.19), (4.42, 0.17)):
        k.wheel("iron", x, sy, sz, r, t=0.09, spokes=5, axis="X")
    ux = 0.24
    k.cyl("iron", ux, sy, (sz + EAVE) / 2, 0.042, 0.042, EAVE - sz, segs=10)
    k.gear("brass", ux + 0.11, sy, sz, 0.15, 0.05, teeth=12, spokes=4, axis="X")
    k.gear("brass", ux, sy, sz + 0.12, 0.13, 0.05, teeth=12, spokes=4, axis="Z")
    for z in (z1 + 1.40, z0 + 1.40):
        k.box("iron", ux - 0.08, sy + 0.05, z, 0.26, 0.12, 0.07)
        k.cyl("brass", ux, sy, z, 0.07, 0.07, 0.12, segs=10)


# ---- the roof ----------------------------------------------------------------------------------------------------
KILNS = (-3.92, -1.36, 1.20)   # the third is cut open above the malt kiln of the top floor
KILN_W, KILN_EAVE, KILN_TOP = 2.36, 3.78, 4.62
MID = 0.10                     # the ridges stand over the middle of the house


def _cowl(k: BreweryKit, x, y, z, turn=1) -> None:
    """White timber cowl that turns its back to the wind."""
    k.box("lead", x, y, z + 0.03, 0.62, 0.62, 0.08, bevel=0.01)
    k.lathe("cream", x, y, z + 0.07, [(0.27, 0), (0.285, 0.05), (0.24, 0.20), (0.13, 0.46), (0.05, 0.60)], segs=14)
    k.plate("coal", [(x + turn * 0.00, y - 0.285, z + 0.15), (x + turn * 0.17, y - 0.250, z + 0.15), (x + turn * 0.10, y - 0.165, z + 0.45), (x + turn * 0.00, y - 0.175, z + 0.45)], 0.05 * -turn)
    k.beam("cream", (x + 0.03, y, z + 0.63), (x - turn * 0.44, y, z + 0.71), 0.035, 0.05)
    k.prism("cream", [(x - turn * 0.40, z + 0.64), (x - turn * 0.62, z + 0.62), (x - turn * 0.62, z + 0.82), (x - turn * 0.40, z + 0.76)], y - 0.015, y + 0.015)


def _kiln(k: BreweryKit, cx, cut=False) -> None:
    w, y0, y1 = KILN_W / 2, FRONT - 0.02, 2.36
    e, ze, zt, t = w + 0.08, KILN_EAVE, KILN_TOP, 0.24
    base = {(sx, sy): (cx + sx * e, (y1 + 0.08) if sy > 0 else (y0 - 0.10), ze) for sx in (-1, 1) for sy in (-1, 1)}
    head = {(sx, sy): (cx + sx * t, MID + sy * t, zt) for sx in (-1, 1) for sy in (-1, 1)}
    if not cut:
        k.box("redbrick", cx, (y0 + y1) / 2, (DECK + ze) / 2, 2 * w, y1 - y0, ze - DECK)
        for u in (-0.55, 0.0, 0.55):  # draught holes
            k.box("coal", cx + u, y0 - 0.005, ze - 0.20, 0.26, 0.03, 0.12)
            ak.add_arch_ring(k.bm(STOCK), cx + u, y0 - 0.01, ze - 0.14, 0.13, 0.07, 0.05, 0.05, segs=6)
        sides = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))]
        for a, b in sides:
            k.slates(base[a], base[b], head[b], head[a], 9)
        for q in ((-1, -1), (1, -1), (1, 1)):
            up = Vector((q[0] * 0.03, q[1] * 0.02, 0.06))
            k.beam("lead", tuple(Vector(base[q]) + up), tuple(Vector(head[q]) + up), 0.09, 0.07)
        k.box("lead", cx, y0 - 0.12, ze - 0.02, 2 * e + 0.02, 0.09, 0.08)
    else:
        # The front half is gone: walls and roof in section, a bed of malt on the wire floor and the man who turns it
        yc = MID - 0.12
        for s in (-1, 1):
            k.box("redbrick", cx + s * (w - 0.08), (y0 + y1) / 2, (DECK + ze) / 2, 0.16, y1 - y0, ze - DECK)
            k.box("limestone", cx + s * (w - 0.08), (y0 + yc) / 2, ze + 0.02, 0.20, yc - y0, 0.05, bevel=0.01)
            hb, ht = base[(s, 1)], head[(s, 1)]
            pts = [(hb[0], yc, ze), hb, ht, (ht[0], yc, zt)]
            k.plate("slate", pts if s > 0 else pts[::-1], 0.07)
            k.plate("oak", pts[::-1] if s > 0 else pts, 0.05)
            k.beam("timber", (hb[0] - s * 0.06, yc, ze - 0.02), (ht[0] - s * 0.03, yc, zt - 0.02), 0.11, 0.12)
            for f in (0.30, 0.62, 0.92):
                y = yc + (hb[1] - yc) * f
                g = min(1.0, (hb[1] - y) / (hb[1] - ht[1]))
                k.beam("timber", (hb[0] - s * 0.10, y, ze - 0.02), (hb[0] + (ht[0] - hb[0]) * g - s * 0.08, y, ze + (zt - ze) * g - 0.05), 0.07)
        k.box("redbrick", cx, y1 - 0.08, (DECK + ze) / 2, 2 * w, 0.16, ze - DECK)
        back = [base[(-1, 1)], base[(1, 1)], head[(1, 1)], head[(-1, 1)]]
        k.plate("slate", back[::-1], 0.07)
        k.plate("oak", back, 0.05)
        for u in (-0.66, -0.22, 0.22, 0.66):
            g = min(1.0, (1 - abs(u)) / (1 - t / e))
            k.beam("timber", (cx + u * e, base[(1, 1)][1] - 0.12, ze), (cx + u * e * (1 if g < 1 else 0.35), base[(1, 1)][1] + (head[(1, 1)][1] - base[(1, 1)][1]) * g - 0.08, ze + (zt - ze) * g - 0.05), 0.07)
        k.box("timber", cx, yc, ze + 0.40, 1.46, 0.09, 0.09)
        k.box(MALT, cx, 0.02, DECK + 0.07, 2 * w - 0.34, y1 - y0 - 0.34, 0.14)
        for i in range(7):  # raked in ridges
            k.beam(MALT, (cx - 0.92 + i * 0.30, y0 + 0.28, DECK + 0.14), (cx - 0.92 + i * 0.30, 1.9, DECK + 0.14), 0.13, 0.05)
        k.worker(cx - 0.42, -0.72, DECK + 0.14, face=330, pose="work", coat="linen", legs="tan", hat="cap", s=0.66)
        k.beam("timber", (cx - 0.24, -0.92, DECK + 0.62), (cx + 0.36, -1.30, DECK + 0.20), 0.030)
        k.box("oak", cx + 0.40, -1.33, DECK + 0.19, 0.20, 0.16, 0.03, rot=(0, 0.3, -0.5))
        _lantern(k, cx + 0.34, yc - 0.12, ze + 0.40, drop=0.08)
    k.box("timber", cx, MID, zt + 0.02, 2 * t + 0.08, 2 * t + 0.08, 0.10)
    _cowl(k, cx, MID, zt + 0.06)


def _tower(k: BreweryKit) -> None:
    """Top of the brewhouse tower: a loft with the cold liquor tank and the malt store under a slated ridge."""
    x0, x1, ze, zr = 2.56, 5.84, 4.48, 4.78
    cx, w, yr = (x0 + x1) / 2, x1 - x0, MID
    k.box(STOCK, cx, BACK + 0.10, (DECK + ze) / 2, w, 0.22, ze - DECK)
    for x in (x0 + 0.13, x1 - 0.13):
        k.prism(STOCK if x < cx else SIDE, [(FRONT, DECK), (2.30, DECK), (2.30, ze), (yr, zr), (FRONT, ze)], x - 0.13, x + 0.13, plane="YZ")
        _brick_end(k, x, FRONT - 0.03, 0.28, DECK + 0.05, ze, (STOCK, "redbrick"), 0.21)
    k.box("redbrick", x1 + 0.01, 0.10, DECK + 0.55, 0.04, 4.36, 0.09)
    k.box(SIDE, x1 + 0.005, 0.12, (EAVE + DECK) / 2, 0.02, 4.36, DECK - EAVE + 0.02)  # hides the end of the deck
    k.slab("oak", x0, x1, FRONT, 2.2, DECK + 0.02, 0.05)
    # Slates in courses, with a lead ridge
    front = ((FRONT - 0.28, ze - 0.05), (yr, zr + 0.02))
    back = ((2.55, ze - 0.05), (yr, zr + 0.02))
    a, b = front
    k.slates((x0 - 0.10, *a), (x1 + 0.10, *a), (x1 + 0.10, *b), (x0 - 0.10, *b), 8)
    a, b = back
    k.plate("slate", [(x1 + 0.10, *a), (x0 - 0.10, *a), (x0 - 0.10, *b), (x1 + 0.10, *b)], 0.09)
    k.box("cream", cx, FRONT - 0.29, ze - 0.03, w + 0.22, 0.05, 0.13)
    k.box("lead", cx, yr, zr + 0.11, w + 0.22, 0.16, 0.07)
    # Louvred lantern astride the ridge
    lw, lz = 1.90, zr + 0.06
    k.box("umber", cx, yr, lz + 0.19, lw - 0.1, 0.62, 0.38)
    for i in range(4):
        k.box("cream", cx, yr - 0.35, lz + 0.08 + i * 0.085, lw, 0.10, 0.028, rot=(math.radians(32), 0, 0))
        k.box("cream", cx - lw / 2 + lw * i / 3, yr - 0.36, lz + 0.19, 0.07, 0.10, 0.40)
    for s in (-1, 1):
        k.plate("slate", [(cx - lw / 2 - 0.14, yr + s * 0.50, lz + 0.37), (cx + lw / 2 + 0.14, yr + s * 0.50, lz + 0.37), (cx + lw / 2 + 0.14, yr, lz + 0.55), (cx - lw / 2 - 0.14, yr, lz + 0.55)][::1 if s < 0 else -1], 0.05)
    # A gilt cask for a weathercock
    k.cyl("iron", cx, yr, lz + 0.62, 0.016, 0.016, 0.14, segs=6)
    for d, r0, r1 in ((-0.06, 0.055, 0.08), (0.06, 0.08, 0.055)):
        k.cyl("brass", cx + d, yr, lz + 0.72, r0, r1, 0.12, segs=12, axis="X")

    # The loft: riveted tank on bearers, sacks and the man who carries them in
    tx, ty, tw, td, th = 4.72, -0.86, 1.44, 1.50, 0.54
    for y in (ty - 0.65, ty + 0.65):
        k.box("timber", tx, y, DECK + 0.07, tw + 0.1, 0.14, 0.12)
    k.box("slateblue", tx, ty, DECK + 0.13 + th / 2, tw, td, th)
    k.box("water", tx, ty, DECK + 0.13 + th + 0.004, tw - 0.12, td - 0.12, 0.012)
    for i in range(4):
        k.box("iron", tx - tw / 2 + tw * i / 3, ty - td / 2 - 0.01, DECK + 0.13 + th / 2, 0.04, 0.04, th)
    for h in (0.02, th - 0.02):
        k.box("iron", tx, ty - td / 2 - 0.01, DECK + 0.13 + h, tw + 0.05, 0.05, 0.05)
    k.rivets("brass", [(tx - tw / 2 + 0.11 + 0.244 * i, ty - td / 2 - 0.02, DECK + 0.13 + th * j) for i in range(6) for j in (0.16, 0.86)], 0.02)
    k.tube("copper", [(tx - 0.40, ty - td / 2, DECK + 0.26), (tx - 0.40, ty - td / 2 - 0.22, DECK + 0.26), (tx - 0.40, ty - td / 2 - 0.22, DECK)], 0.05)
    k.valve(tx - 0.40, ty - td / 2 - 0.30, DECK + 0.28, r=0.09)
    k.text("WELL WATER", tx, ty - td / 2 - 0.02, DECK + 0.13 + th * 0.52, size=0.19, mat="cream")
    for x, y, h in ((3.00, -1.45, 0), (3.28, -1.40, 0), (3.14, -1.15, 0), (3.14, -1.42, 0.27), (2.94, -1.86, 0)):
        k.sack(x, y, DECK + 0.02 + h, s=0.78)
    k.worker(3.66, -1.72, DECK + 0.02, face=200, pose="work", coat="madder", hat="cap", apron="linen", s=0.66)
    _lantern(k, 3.42, -1.92, ze + 0.02, drop=0.12)


def _roof(k: BreweryKit) -> None:
    # Front beam and the deck behind it
    k.slab("timber", LIFT_X, 5.84, FRONT - 0.06, 2.4, DECK, DECK - EAVE)
    k.box(STOCK, -5.51, 0.92, (EAVE + DECK) / 2 + 0.05, 0.68, 2.98, DECK - EAVE + 0.14)
    k.box("limestone", -5.51, -0.56, DECK + 0.15, 0.74, 0.12, 0.07, bevel=0.01)
    k.plate("slate", [(-5.88, LIFT_Y + 0.04, DECK + 0.12), (-5.14, LIFT_Y + 0.04, DECK + 0.12), (-5.14, 2.4, DECK + 0.40), (-5.88, 2.4, DECK + 0.40)], 0.05)
    # The copper's flue goes up inside the back wall and comes out behind the lift
    x, y = -5.44, 1.98
    k.box("redbrick", x, y, DECK + 0.45, 0.52, 0.44, 0.80)
    k.box(STOCK, x, y, DECK + 0.70, 0.56, 0.48, 0.09)
    k.box("limestone", x, y, DECK + 0.88, 0.62, 0.54, 0.08, bevel=0.01)
    for dx in (-0.13, 0.13):
        k.lathe("terracotta", x + dx, y, DECK + 0.91, [(0.10, 0), (0.08, 0.16), (0.105, 0.19), (0.09, 0.25)], segs=10)
    _plume(k, x + 0.13, y, DECK + 1.20, 0.42, 0.30, 0.045, 0.09, 6)
    mid, wide = (LIFT_X + 5.86) / 2, 5.86 - LIFT_X
    k.box("limestone", mid, FRONT - 0.10, EAVE + 0.035, wide, 0.14, 0.07, bevel=0.01)
    k.box("umber", mid, FRONT - 0.09, EAVE + 0.20, wide, 0.06, 0.30)
    k.box("limestone", mid, FRONT - 0.12, DECK + 0.09, wide + 0.06, 0.20, 0.08, bevel=0.01)
    k.sign("HOPE BREWERY", mid, FRONT - 0.22, EAVE + 0.20, 5.0, h=0.50, board=LIVERY, ink="cream", size=0.50)
    for x, s in ((-3.70, "MALTINGS"), (4.40, "ALE & PORTER")):
        k.sign(s, x, FRONT - 0.17, EAVE + 0.20, 2.0, h=0.30, board="cream", ink="#5A2018", size=0.22)
    for x in KILNS:
        _kiln(k, x, cut=x == KILNS[2])
    _tower(k)
    k.box("lead", 2.47, 0.1, DECK + 0.12, 0.18, 4.5, 0.10)


# ---- the yard ----------------------------------------------------------------------------------------------------
def _ground(k: BreweryKit, wx, r_out) -> None:
    """The street's section as in the other buildings, but with a hole for the well at `wx`."""
    x0, width, y0, y1, z_bot = 6.05, 2.90, -2.25, 2.45, -7.2
    cy, d = (y0 + y1) / 2, y1 - y0
    k.box("cobble", x0 + width / 2, cy, -0.07, width, d, 0.14)
    layers = [("gravel", 0.55), ("earth", 1.55), ("clay", 1.75), ("gravel", 0.50), ("earth", 1.40), ("crypt", 1.40)]
    total = sum(h for _, h in layers)
    top, scale = -0.14, (-0.14 - z_bot) / total
    edge = lambda f: width * (1.0 - 0.55 * f ** 1.3)
    for i, (mat, h) in enumerate(layers):
        hh = h * scale
        w0, w1 = edge(i / len(layers)), edge((i + 1) / len(layers))
        rim = [(x0 + w0 + (w1 - w0) * j / 5 + (k.rng.uniform(-0.09, 0.09) if 0 < j < 5 else 0.0), top - hh * j / 5) for j in range(6)]
        k.prism(mat, [(x0, top), (wx - r_out, top), (wx - r_out, top - hh), (x0, top - hh)], y0, y1)
        k.prism(mat, [(wx + r_out, top)] + rim + [(wx + r_out, top - hh)], y0, y1)
        for _ in range(int(3 + h * 3)):
            x = k.rng.uniform(wx + r_out + 0.10, x0 + w1 - 0.1)
            k.ball("limestone" if mat != "crypt" else "soot", x, y0, top - k.rng.uniform(0.08, 0.92) * hh, k.rng.uniform(0.03, 0.08), sz=0.65, detail=1, smooth=False)
        top -= hh


def _well(k: BreweryKit, x) -> None:
    """The brewery's own well, cut down the middle: steining, water, and the pipe that the engine draws on."""
    y0, r, t, bottom, level = -2.25, 0.33, 0.11, -6.95, -5.72
    n = 22
    h = (-0.14 - bottom) / n
    for i in range(n):
        k.sweep("redbrick" if i % 4 == 3 else STOCK, x, y0, bottom + i * h, [(r, 0.006), (r + t, 0.006), (r + t, h - 0.006), (r, h - 0.006)], a0=0.0, a1=180.0, segs=12)
    half = [(x + math.cos(math.pi * i / 12) * (r + 0.01), y0 + math.sin(math.pi * i / 12) * (r + 0.01)) for i in range(13)]
    k.prism("water", half, bottom + 0.10, level, plane="XY")
    k.prism("gravel", half, bottom - 0.02, bottom + 0.10, plane="XY")
    k.box("crypt", x, y0 + 0.3, bottom - 0.13, 2 * (r + t), 0.6, 0.22)
    for i in range(17):  # step irons
        k.box("iron", x + 0.13, y0 + 0.28, -0.55 - i * 0.30, 0.17, 0.05, 0.025)
    p, py = x - 0.22, y0 + 0.08
    _flanged(k, "iron", [(p, py, bottom + 0.35), (p, py, 0.0)], 0.045, every=0.95)
    k.cyl("brass", p, py, bottom + 0.32, 0.075, 0.075, 0.22, segs=10)
    _flanged(k, "iron", [(p, py, -5.50), (p, y0 - 0.07, -5.50), (5.32, y0 - 0.07, -5.50)], 0.045, every=0.6)
    k.box("iron", 5.60, y0 - 0.03, -5.50, 0.26, 0.05, 0.26, bevel=0.01)
    k.rivets("brass", [(5.60 + a, y0 - 0.06, -5.50 + b) for a in (-0.095, 0.095) for b in (-0.095, 0.095)], 0.018)
    # Pump on its stone at the kerb
    k.box("limestone", x - 0.02, -1.98, 0.04, 0.92, 0.52, 0.08, bevel=0.015)
    k.box(LIVERY, p, -1.98, 0.50, 0.17, 0.17, 0.86, bevel=0.015)
    k.box(LIVERY, p, -1.98, 0.95, 0.24, 0.24, 0.07, bevel=0.01)
    k.ball("brass", p, -1.98, 1.03, 0.06, detail=1)
    k.tube("iron", [(p, -2.05, 0.62), (p, -2.24, 0.62), (p, -2.26, 0.53)], 0.03)
    k.tube("iron", [(p + 0.08, -1.98, 0.82), (p + 0.30, -1.98, 0.92), (p + 0.40, -1.98, 0.42)], 0.022)
    k.bucket(p, -2.13, 0.08, s=0.95, fill="water")


def _dray(k: BreweryKit, x, y, z) -> None:
    """Brewer's dray: a long low bed of casks behind a grey shire."""
    k.box(LIVERY, x, y, z + 0.52, 1.86, 0.80, 0.08, bevel=0.01)
    k.box("crimson", x, y - 0.41, z + 0.47, 1.86, 0.03, 0.06)
    for s in (-1, 1):
        k.wheel("crimson", x - 0.52, y + s * 0.46, z + 0.36, 0.36, t=0.06, spokes=10)
        k.wheel("crimson", x + 0.60, y + s * 0.46, z + 0.28, 0.28, t=0.06, spokes=8)
        k.cyl("iron", x - 0.52, y + s * 0.50, z + 0.36, 0.07, 0.07, 0.08, segs=10, axis="Y")
        k.cyl("iron", x + 0.60, y + s * 0.50, z + 0.28, 0.06, 0.06, 0.08, segs=10, axis="Y")
        k.box("umber", x - 0.18, y + s * 0.38, z + 0.59, 1.40, 0.04, 0.07)
    for i in range(4):
        k.cask(x - 0.72 + i * 0.36, y - 0.02, z + 0.56, r=0.175, l=0.64, mat="oak" if i % 2 else "timber")
    for i in range(3):
        k.cask(x - 0.54 + i * 0.36, y - 0.02, z + 0.86, r=0.175, l=0.64, mat="timber" if i % 2 else "oak")
    k.box(LIVERY, x + 0.76, y, z + 0.76, 0.32, 0.70, 0.42, bevel=0.015)
    k.worker(x + 0.72, y - 0.05, z + 0.57, face=0, pose="sit", coat="madder", hat="bowler", s=0.92)
    for s in (-1, 1):
        k.beam("umber", (x + 0.86, y + s * 0.25, z + 0.50), (x + 1.95, y + s * 0.25, z + 0.72), 0.045)
    k.horse(x + 1.62, y, z, face=0, s=0.86, mat="dapple")
    k.beam("coal", (x + 1.0, y - 0.05, z + 1.18), (x + 2.18, y - 0.06, z + 1.16), 0.014)


def _stack(k: BreweryKit, x, y, top) -> None:
    """The tall stack beside the tower, banded in red."""
    k.box("limestone", x, y, 0.10, 1.06, 1.06, 0.20, bevel=0.02)
    k.box(STOCK, x, y, 0.62, 0.90, 0.90, 0.84)
    k.box("limestone", x, y, 1.07, 1.0, 1.0, 0.09, bevel=0.015)
    r = lambda z: 0.40 - 0.13 * (z - 1.1) / (top - 1.1)
    k.lathe(STOCK, x, y, 0, [(r(1.1), 1.1), (r(top - 0.4), top - 0.4), (r(top) + 0.09, top - 0.22), (r(top) + 0.09, top - 0.06), (r(top), top)], segs=18)
    for z in (1.75, 2.45, 3.15, 3.85):
        k.cyl("redbrick", x, y, z, r(z) + 0.022, r(z + 0.1) + 0.022, 0.13, segs=18)
    k.cyl("redbrick", x, y, top - 0.14, r(top) + 0.11, r(top) + 0.11, 0.09, segs=18)
    k.cyl("coal", x, y, top + 0.004, r(top) * 0.72, r(top) * 0.72, 0.012, segs=16)


def _plume(k: BreweryKit, x, y, z, reach, rise, r0, r1, n, mat="darksmoke") -> None:
    """Smoke that the west wind lays flat before it reaches the top of the sheet."""
    for i in range(n):
        t = i / (n - 1)
        r = r0 + (r1 - r0) * t
        for _ in range(3):
            j = k.rng.uniform
            k.ball(mat, x + reach * t ** 1.3 + j(-0.5, 0.5) * r, y + j(-0.4, 0.4) * r, z + rise * t ** 0.6 + j(-0.35, 0.35) * r, r * j(0.72, 1.05), detail=2)


def _yard(k: BreweryKit) -> None:
    wx = 6.58
    _ground(k, wx, 0.44)
    _well(k, wx)
    _stack(k, 7.74, 1.12, 4.92)
    _plume(k, 7.76, 1.12, 4.98, 1.65, 0.24, 0.07, 0.17, 10)
    _dray(k, 7.16, -0.55, 0.0)
    for r in range(3):
        for i in range(3 - r):
            k.cask(6.32 + (i + r * 0.5) * 0.37, 1.95, 0.02 + r * 0.32, r=0.185, l=0.44, mat="oak" if (i + r) % 2 else "timber")
    k.worker(6.46, 0.42, 0.0, face=320, pose="reach", coat="indigo", hat="cap", apron="tan")
    k.worker(8.72, 0.62, 0.0, face=215, pose="work", coat="charcoal", hat="topper", holds="paper")
    k.barrel(8.72, -1.72, 0.0, s=0.95)


# ------------------------------------------------------------------------------------------------------------------
def build_district_cutaway(coll) -> None:
    # CH13_FLOORS=_ch13_mash builds that floor alone, for a quick look.
    wanted = [f for f in os.environ.get("CH13_FLOORS", "").split(",") if f] or FLOORS
    k = BreweryKit(coll, "Ch13_Shell")
    _shell(k)
    _services(k)
    _roof(k)
    _yard(k)
    k.finish()
    for name, z in zip(FLOORS, coords.FLOOR_ZS):
        if name not in wanted or not (pathlib.Path(__file__).parent / f"{name}.py").exists():
            continue
        k = BreweryKit(coll, f"Ch13{name[5:].title()}")
        importlib.import_module(f"district_cutaways.{name}").build(k, z)
        k.finish()
