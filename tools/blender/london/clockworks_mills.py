"""London atlas landmarks: Big Ben Clockworks (chapter 3) and Sifting Sorting Mills (chapter 1).

`build_clockworks_mills()` fills the collection `LDN_ClockMills`:

  - `DISTRICTS[3]`, the Palace of Westminster from the river: the panelled range with its slated roof, the Victoria
    Tower and flag at the west end, the octagonal central lantern, Westminster Hall behind, and at the east end a tall
    slim clock tower with gilt and blue dial stages, belfry, two-tier roof and Ayrton light. In front, a lawn with
    railings and planes, a statue, cabs, an omnibus and a crowd.
  - `DISTRICTS[1]`, the tide mill and wool warehouse: stock brick under weatherboard and a pantiled gambrel, a lucam
    hoisting sacks from the yard, a red-brick warehouse with loophole doors, a round kiln with its cowl, the waterwheel
    turning face-on in its race, a smoking stack, drays, porters and a loading dock.

Masses and silhouettes go to `LDN_ClockMills` and are inked. Windows, tracery, crowds, horses, ropes and railings go to
the shared `NoInk` collection, where they keep their colour but take no outline, which would blot them out at this scale.
"""

from __future__ import annotations

import math
import os
import random
import sys

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
import bmesh
from mathutils import Matrix

import london_coords as LC
from victorian_kit import Kit, LONDON_S
from district_cutaways import _arch_kit as ak

S = LONDON_S
TAU = 2.0 * math.pi

HONEY, HONEY_DK, PALE = "#DEC593", "#B99C68", "#F0E5C9"
PANE, GILT, ROYAL = "#4A5866", "#D9A93C", "#3E5C86"
STOCK, BOARD, PANTILE, PANTILE_DK = "#C6A871", "#EFE6D0", "#B0684A", "#8A4C34"


class _MiniKit(Kit):
    """The shared kit with cart wheels drawn to scale: `_arch_kit.add_gear` has minimum sizes that swamp a 6 cm wheel."""

    def _wheels(self, at, face, s, spots, r, mat="umber"):
        turn = Matrix.Rotation(math.radians(face), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
        for f, l in spots:
            tmp = bmesh.new()
            _annulus(tmp, r * s * 0.80, r * s, 0.05 * s, 14)
            _annulus(tmp, 0.0005, r * s * 0.22, 0.09 * s, 8)
            for i in range(3):
                bar = bmesh.new()
                bmesh.ops.create_cube(bar, size=1.0)
                bar.transform(Matrix.Rotation(math.pi * i / 3, 4, "Z") @ Matrix.Diagonal((r * s * 1.7, 0.07 * s, 0.03 * s, 1.0)))
                ak._merge_bm(tmp, bar)
            tmp.transform(Matrix.Translation(at(f, l, r)) @ turn)
            ak._merge_bm(self.bm(mat), tmp)


# ---------------------------------------------------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------------------------------------------------
def _prism(k, mat, pts, t0, t1, axis="Y"):
    """Extrude an outline: X-Z points along Y, Y-Z points along X, or X-Y points along Z."""
    place = {"Y": lambda p, t: (p[0], t, p[1]), "X": lambda p, t: (t, p[0], p[1]), "Z": lambda p, t: (p[0], p[1], t)}[axis]
    bm = k.bm(mat)
    a, b = ([bm.verts.new(place(p, t)) for p in pts] for t in (t0, t1))
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[i], b[i], b[j], a[j]))


def _annulus(bm, r0, r1, t, segs):
    """Flat ring of thickness `t` in the XY plane."""
    rows = []
    for i in range(segs):
        c, s = math.cos(TAU * i / segs), math.sin(TAU * i / segs)
        rows.append([bm.verts.new((c * r, s * r, h)) for r, h in ((r0, -t / 2), (r1, -t / 2), (r1, t / 2), (r0, t / 2))])
    for i in range(segs):
        p, q = rows[i], rows[(i + 1) % segs]
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))


def _hoop(k, mat, x, y, z, r0, r1, t, segs=36):
    """Ring standing in the X-Z plane."""
    tmp = bmesh.new()
    _annulus(tmp, r0, r1, t, segs)
    tmp.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    ak._merge_bm(k.bm(mat), tmp)


def _spire(k, mat, x, y, z, w, profile):
    """Four-sided roof from `(half width, height)` pairs, square to the walls."""
    k_pts = [(r * math.sqrt(2) * w, h) for r, h in profile]
    tmp = bmesh.new()
    rows = [[tmp.verts.new((math.cos(TAU * i / 4 + math.pi / 4) * max(r, 1e-3), math.sin(TAU * i / 4 + math.pi / 4) * max(r, 1e-3), h)) for i in range(4)] for r, h in k_pts]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(4):
            j = (i + 1) % 4
            tmp.faces.new((lo[i], lo[j], hi[j], hi[i]))
    tmp.faces.new(rows[0][::-1])
    tmp.faces.new(rows[-1])
    tmp.transform(Matrix.Translation((x, y, z)))
    ak._merge_bm(k.bm(mat), tmp)


def _pointed(x, z, w, h):
    return [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h * 0.68), (x + w * 0.30, z + h * 0.87), (x, z + h), (x - w * 0.30, z + h * 0.87), (x - w / 2, z + h * 0.68)]


def _lancet(f, x, y, z, w, h, side="-Y", light=PANE):
    """Glazed gothic light set proud of the wall at `y` (or of the wall at `x` when `side` is +X)."""
    if side == "-Y":
        _prism(f, light, _pointed(x, z, w, h), y - 0.008, y + 0.01)
    else:
        _prism(f, light, _pointed(y, z, w, h), x - 0.01, x + 0.008, axis="X")


def _arched(f, x, y, z, w, h, side="-Y", head="redbrick", light=PANE):
    """Mill window: dark panes, pale glazing bar, brick head and stone sill."""
    seg = lambda c: [(c - w / 2, z), (c + w / 2, z), (c + w / 2, z + h * 0.86), (c + w * 0.25, z + h), (c - w * 0.25, z + h), (c - w / 2, z + h * 0.86)]
    if side == "-Y":
        _prism(f, light, seg(x), y - 0.008, y + 0.01)
        f.box("cream", x, y - 0.010, z + h * 0.48, 0.012, 0.008, h * 0.92)
        f.box("cream", x, y - 0.010, z + h * 0.50, w, 0.008, 0.012)
        f.box("limestone", x, y - 0.012, z - 0.010, w * 1.35, 0.03, 0.020)
        f.box(head, x, y - 0.010, z + h + 0.014, w * 1.25, 0.02, 0.026)
    else:
        _prism(f, light, seg(y), x - 0.01, x + 0.008, axis="X")
        f.box("cream", x + 0.010, y, z + h * 0.48, 0.008, 0.012, h * 0.92)
        f.box(head, x + 0.010, y, z + h + 0.014, 0.02, w * 1.25, 0.026)


def _words(f, mat, s, x, y, z, size):
    c = bpy.data.curves.new("cm_txt", "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y, c.resolution_u = s, size, 0.002, "CENTER", "CENTER", 1
    o = bpy.data.objects.new("cm_txt", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    f.bm(mat).from_mesh(me)
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.curves.remove(c)
    bpy.data.meshes.remove(me)


def _crowd(f, rng, spots, z):
    """Passers-by at `(x, y)`, each in a coat, hat and bearing of their own."""
    for x, y in spots:
        lady = rng.random() < 0.40
        f.worker(x, y, z, face=rng.uniform(0, 360), s=S, pose=rng.choice(("stand", "stride", "stride")), skirt=lady,
                 coat=rng.choice(("plum", "madder", "teal", "rose", "moss", "indigo") if lady else ("charcoal", "indigo", "umber", "soot", "tan")),
                 hat="bonnet" if lady else rng.choice(("topper", "topper", "bowler", "cap")))


# ---------------------------------------------------------------------------------------------------------------------
# Chapter 3: the Palace of Westminster and its clock tower
# ---------------------------------------------------------------------------------------------------------------------
def _dial(k, f, x, y, z, r, side="-Y"):
    """Opal dial in a gilt and blue square, hands at ten past ten."""
    ax = "Y" if side == "-Y" else "X"

    def at(u, v, d):
        return (x + u, y - d, z + v) if side == "-Y" else (x + d, y + u, z + v)

    def slab(kit, mat, u, v, d, su, sv, t, ang=0.0):
        rot = (0, ang, 0) if side == "-Y" else (-ang, 0, 0)
        size = (su, t, sv) if side == "-Y" else (t, su, sv)
        kit.box(mat, *at(u, v, d), *size, rot=rot)

    slab(k, GILT, 0, 0, 0.006, r * 2.34, r * 2.34, 0.02)
    slab(f, ROYAL, 0, 0, 0.018, r * 2.18, r * 2.18, 0.012)
    k.cyl("paper", *at(0, 0, 0.026), r, r, 0.018, segs=28, axis=ax)
    for i in range(12):
        a = TAU * i / 12
        slab(f, "coal", math.sin(a) * r * 0.80, math.cos(a) * r * 0.80, 0.038, r * (0.13 if i % 3 == 0 else 0.08), r * 0.24, 0.006, a)
    for deg, length, w in ((-58, 0.55, 0.15), (58, 0.86, 0.11)):
        a = math.radians(deg)
        slab(f, "coal", math.sin(a) * r * length * 0.42, math.cos(a) * r * length * 0.42, 0.044, r * w, r * length, 0.006, a)
    f.cyl(GILT, *at(0, 0, 0.050), r * 0.11, r * 0.11, 0.01, segs=10, axis=ax)


def _turret(k, f, x, y, z0, z1, r, h):
    """Octagonal corner turret with a gilt-tipped cap."""
    k.cyl(PALE, x, y, (z0 + z1) / 2, r, r, z1 - z0, segs=8)
    k.lathe("slate", x, y, z1, [(r * 1.15, 0), (r * 0.55, h * 0.45), (0.005, h)], segs=8)
    f.cyl(GILT, x, y, z1 + h + 0.02, 0.012, 0.003, 0.09, segs=6)


def _palace(k, f, rng):
    spec = LC.DISTRICTS[3]
    bx, by, z0 = spec.x, spec.y, LC.PLINTH_Z_TOP
    # New Palace Yard: flagged pavement, a carriage sweep along the river side, two railed lawns.
    c = 0.34
    _prism(k, "limestone", [(bx - 1.12 + c, by - 1.06), (bx + 1.12 - c, by - 1.06), (bx + 1.12, by - 1.06 + c), (bx + 1.12, by + 0.92 - c), (bx + 1.12 - c, by + 0.92), (bx - 1.12 + c, by + 0.92), (bx - 1.12, by + 0.92 - c), (bx - 1.12, by - 1.06 + c)], z0 - 0.01, z0 + 0.034, axis="Z")
    pz = z0 + 0.034
    _prism(f, "cobble", [(bx - 1.02, by - 0.98 + 0.30), (bx - 0.72, by - 0.98), (bx + 0.72, by - 0.98), (bx + 1.02, by - 0.98 + 0.30), (bx + 1.02, by - 0.62), (bx - 1.02, by - 0.62)], pz - 0.01, pz + 0.004, axis="Z")
    for i in range(9):
        f.box(HONEY_DK, bx - 0.96 + 0.24 * i, by - 0.585, pz + 0.002, 0.008, 0.055, 0.006)
    for cx, w in ((bx - 0.62, 0.62), (bx + 0.13, 0.52)):
        k.box("grass", cx, by - 0.505, pz + 0.010, w, 0.11, 0.022)
        n = int(w / 0.045)
        for i in range(n + 1):
            f.box("iron", cx - w / 2 + w * i / n, by - 0.565, pz + 0.045, 0.008, 0.008, 0.09)
        f.box("iron", cx, by - 0.565, pz + 0.075, w, 0.008, 0.010)

    # River range: seven panelled bays between buttresses, battlements, steep slates and gilt cresting.
    hx, hy, w, d, h = bx - 0.24, by - 0.04, 1.24, 0.72, 0.66
    fy = hy - d / 2
    k.box("sandstone", hx, hy, pz + h / 2, w, d, h)
    for q, t in ((0.10, 0.045), (h, 0.045)):
        k.box("limestone", hx, hy, pz + q, w + 0.05, d + 0.05, t)
    ry = 0.46
    for s in (-1, 1):
        _prism(k, "slate", [(hy + s * (d / 2 - 0.05), pz + h + 0.02), (hy, pz + h + ry), (hy, pz + h + 0.02)], hx - w / 2 + 0.04, hx + w / 2 - 0.04, axis="X")
    for i in range(5):
        q = (i + 0.7) / 6
        f.box("#56677A", hx, hy - (d / 2 - 0.05) * (1 - q) - 0.004, pz + h + 0.02 + (ry - 0.02) * q, w - 0.10, 0.012, 0.010)
    f.box(GILT, hx, hy, pz + h + ry + 0.012, w - 0.08, 0.018, 0.022)
    for i in range(14):
        f.cyl(GILT, hx - w / 2 + 0.09 + 0.0815 * i, hy, pz + h + ry + 0.045, 0.013, 0.002, 0.055, segs=4)
    n = 7
    bw = (w - 0.12) / n
    for i in range(n + 1):
        x = hx - w / 2 + 0.06 + bw * i
        f.box(PALE, x, fy - 0.022, pz + h * 0.52, 0.036, 0.05, h * 1.04)
        f.box("limestone", x, fy - 0.022, pz + h + 0.055, 0.050, 0.055, 0.05)
        f.cyl(PALE, x, fy - 0.022, pz + h + 0.13, 0.026, 0.003, 0.11, segs=4)
        if i < n:
            m = x + bw / 2
            for dx in (-0.034, 0.034):
                _lancet(f, m + dx, fy, pz + 0.15, 0.046, 0.18)
                _lancet(f, m + dx, fy, pz + 0.39, 0.046, 0.21)
            f.box(PALE, m, fy - 0.010, pz + 0.36, bw * 0.72, 0.02, 0.022)
            f.box(GILT, m, fy - 0.014, pz + 0.36, 0.030, 0.02, 0.026)
            f.box("limestone", m, fy - 0.010, pz + h + 0.045, bw * 0.42, 0.04, 0.05)
    for i in range(3):
        k.box(PALE, hx - 0.36 + 0.36 * i, fy + 0.13, pz + h + 0.16, 0.10, 0.12, 0.17)
        _prism(k, "slate", [(hx - 0.42 + 0.36 * i, pz + h + 0.24), (hx - 0.30 + 0.36 * i, pz + h + 0.24), (hx - 0.36 + 0.36 * i, pz + h + 0.34)], fy + 0.05, fy + 0.24)
        _lancet(f, hx - 0.36 + 0.36 * i, fy + 0.07, pz + h + 0.10, 0.05, 0.12)
    # Westminster Hall behind, gable to the river.
    vx, vy = bx - 0.34, by + 0.50
    k.box("sandstone", vx, vy, pz + 0.36, 0.70, 0.62, 0.72)
    _prism(k, "slate", [(vx - 0.38, pz + 0.72), (vx + 0.38, pz + 0.72), (vx, pz + 1.26)], vy - 0.30, vy + 0.33)

    # Central lantern over the lobby.
    lx, ly = bx - 0.24, by + 0.02
    k.cyl(HONEY, lx, ly, pz + 1.20, 0.15, 0.15, 0.36, segs=8)
    k.cyl("limestone", lx, ly, pz + 1.39, 0.17, 0.17, 0.03, segs=8)
    k.lathe("slate", lx, ly, pz + 1.40, [(0.15, 0), (0.065, 0.20), (0.004, 0.52)], segs=8)
    for a in (-2.35, -1.57, -0.79, 0.0):
        f.box(PANE, lx + math.cos(a) * 0.142, ly + math.sin(a) * 0.142, pz + 1.22, 0.012, 0.055, 0.24, rot=(0, 0, a))
    f.cyl(GILT, lx, ly, pz + 1.96, 0.012, 0.002, 0.10, segs=6)

    # Victoria Tower with its great arch, corner turrets and flag.
    tx, ty, tw, th = bx - 0.80, by - 0.05, 0.38, 1.44
    k.box("sandstone", tx, ty, pz + th / 2, tw, tw, th)
    for q in (0.48, 1.02, th):
        k.box("limestone", tx, ty, pz + q, tw + 0.05, tw + 0.05, 0.035)
    _lancet(f, tx, ty - tw / 2, pz + 0.04, 0.17, 0.38, light="coal")
    for dx in (-0.09, 0.0, 0.09):
        _lancet(f, tx + dx, ty - tw / 2, pz + 0.55, 0.060, 0.42)
        _lancet(f, tx + dx, ty - tw / 2, pz + 1.09, 0.060, 0.28)
        for q in (0.55, 1.09):
            f.box(PALE, tx + dx + 0.045, ty - tw / 2 - 0.006, pz + q + 0.15, 0.018, 0.02, 0.34)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _turret(k, f, tx + sx * tw * 0.5, ty + sy * tw * 0.5, pz, pz + th + 0.10, 0.052, 0.20)
    _spire(k, "slate", tx, ty, pz + th, tw, [(0.44, 0), (0.12, 0.13)])
    f.cyl("umber", tx, ty, pz + th + 0.44, 0.010, 0.007, 0.66, segs=6)
    f.box("madder", tx + 0.145, ty, pz + th + 0.67, 0.28, 0.010, 0.17)
    f.box(ROYAL, tx + 0.065, ty - 0.004, pz + th + 0.71, 0.12, 0.010, 0.09)
    f.box("cream", tx + 0.065, ty - 0.008, pz + th + 0.71, 0.12, 0.010, 0.022)
    f.box("cream", tx + 0.065, ty - 0.008, pz + th + 0.71, 0.022, 0.010, 0.09)

    # The clock tower: slim panelled shaft, corbelled dial stage, belfry, two-tier roof with the Ayrton light.
    tx, ty, tw = bx + 0.64, by - 0.04, 0.42
    s1, c1, b1 = pz + 1.72, pz + 2.24, pz + 2.50
    k.box("sandstone", tx, ty, (pz + s1) / 2, tw, tw, s1 - pz)
    k.box("limestone", tx, ty, pz + 0.10, tw + 0.08, tw + 0.08, 0.20)
    for q in (0.55, 0.95, 1.35):
        k.box("limestone", tx, ty, pz + q, tw + 0.035, tw + 0.035, 0.028)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box("limestone", tx + sx * tw * 0.47, ty + sy * tw * 0.47, (pz + s1) / 2, 0.075, 0.075, s1 - pz)
    for q, hh in ((0.24, 0.27), (0.60, 0.30), (1.00, 0.30), (1.40, 0.26)):
        for u in (-0.105, -0.035, 0.035, 0.105):
            f.box(HONEY_DK, tx + u, ty - tw / 2 - 0.004, pz + q + hh / 2, 0.036, 0.012, hh)
            f.box(HONEY_DK, tx + tw / 2 + 0.004, ty + u, pz + q + hh / 2, 0.012, 0.036, hh)
        _lancet(f, tx - 0.035, ty - tw / 2 - 0.008, pz + q + 0.04, 0.030, hh * 0.72)
        _lancet(f, tx + 0.035, ty - tw / 2 - 0.008, pz + q + 0.04, 0.030, hh * 0.72)
    cw = 0.52
    _spire(k, "limestone", tx, ty, s1 - 0.07, 1.0, [(tw / 2, 0), (cw / 2 + 0.02, 0.08), (cw / 2 + 0.02, 0.11)])
    k.box("sandstone", tx, ty, (s1 + c1) / 2, cw, cw, c1 - s1)
    k.box("limestone", tx, ty, c1 + 0.02, cw + 0.08, cw + 0.08, 0.05)
    f.box(GILT, tx, ty, c1 - 0.012, cw + 0.05, cw + 0.05, 0.020)
    _dial(k, f, tx, ty - cw / 2, (s1 + c1) / 2 + 0.015, 0.205)
    _dial(k, f, tx + cw / 2, ty, (s1 + c1) / 2 + 0.015, 0.205, side="+X")
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = tx + sx * cw / 2, ty + sy * cw / 2
            k.box("limestone", px, py, (s1 + c1) / 2 + 0.03, 0.065, 0.065, c1 - s1 + 0.10)
            k.cyl(GILT, px, py, c1 + 0.17, 0.034, 0.003, 0.22, segs=4)
    bw = 0.42
    k.box("sandstone", tx, ty, (c1 + b1) / 2 + 0.02, bw, bw, b1 - c1)
    for u in (-0.135, -0.045, 0.045, 0.135):
        _lancet(f, tx + u, ty - bw / 2, c1 + 0.065, 0.055, 0.16, light="coal")
        _lancet(f, tx + bw / 2, ty + u, c1 + 0.065, 0.055, 0.16, side="+X", light="coal")
    k.box(GILT, tx, ty, b1 + 0.03, bw + 0.08, bw + 0.08, 0.035)
    _spire(k, "slate", tx, ty, b1 + 0.045, 1.0, [(0.225, 0), (0.155, 0.16), (0.105, 0.36)])
    for dx, dz in ((-0.09, 0.07), (0.09, 0.07), (0.0, 0.18)):
        f.box(GILT, tx + dx, ty - 0.20 + dz * 0.42, b1 + 0.045 + dz, 0.050, 0.05, 0.06)
        f.cyl(GILT, tx + dx, ty - 0.20 + dz * 0.42, b1 + 0.095 + dz, 0.036, 0.002, 0.045, segs=4)
    z = b1 + 0.405
    k.box(GILT, tx, ty, z + 0.012, 0.25, 0.25, 0.025)
    f.box("glow", tx, ty, z + 0.075, 0.15, 0.15, 0.10)
    for sx in (-1, 1):
        for sy in (-1, 1):
            f.box(GILT, tx + sx * 0.085, ty + sy * 0.085, z + 0.075, 0.022, 0.022, 0.12)
    _spire(k, "slate", tx, ty, z + 0.13, 1.0, [(0.115, 0), (0.055, 0.14), (0.004, 0.40)])
    f.cyl(GILT, tx, ty, z + 0.57, 0.010, 0.002, 0.13, segs=6)

    # Life in the yard: a mounted statue, planes, lamps, cabs, an omnibus and the crowd.
    k.box("limestone", bx - 0.30, by - 0.50, pz + 0.06, 0.15, 0.09, 0.11)
    f.horse(bx - 0.31, by - 0.50, pz + 0.115, face=180, s=0.11, mat="verdigris")
    f.worker(bx - 0.31, by - 0.50, pz + 0.17, face=180, pose="sit", coat="verdigris", legs="verdigris", hat="none", s=0.11)
    for x, s in ((-0.86, 0.15), (-0.60, 0.13), (0.30, 0.14), (0.99, 0.17)):
        f.tree(bx + x, by - (0.50 if x < 0.9 else 0.22), pz + 0.02, s=s)
    for x in (-0.98, -0.44, -0.12, 0.44, 0.93):
        f.lamp(bx + x, by - 0.615, pz, h=1.9, s=0.13)
    f.omnibus(bx - 0.46, by - 0.77, pz, face=0, s=S, body="moss", ad="TEA")
    f.hansom(bx + 0.42, by - 0.74, pz, face=180, s=S)
    f.hansom(bx + 0.56, by - 0.90, pz, face=0, s=S, body="#5A2E2A")
    f.hansom(bx - 0.62, by - 0.92, pz, face=8, s=S)
    f.cart(bx + 0.94, by + 0.18, pz, face=265, s=S, load="crates")
    _crowd(f, rng, [(bx + x, by + y) for x, y in ((-0.98, -0.66), (-0.92, -0.60), (-0.74, -0.60), (-0.20, -0.60), (-0.05, -0.61), (0.02, -0.70), (0.08, -0.88), (0.16, -0.60), (0.50, -0.58), (0.58, -0.56), (0.70, -0.60), (0.80, -0.66), (0.95, -0.46), (1.00, -0.30), (-0.18, -0.95), (0.20, -0.98), (0.32, -0.62), (0.98, -0.02))], pz)
    f.worker(bx + 0.88, by - 0.52, pz, face=290, pose="reach", coat="#33456A", legs="#2E3B57", hat="bowler", s=S)
    for i, mat in enumerate(("rose", "weld", "madder")):
        f.ball(mat, bx + 0.10 + 0.035 * i, by - 0.635, pz + 0.025, 0.017, detail=1)


# ---------------------------------------------------------------------------------------------------------------------
# Chapter 1: the mills
# ---------------------------------------------------------------------------------------------------------------------
def _pantiles(f, x_eave, x_ridge, z_eave, z_ridge, y0, y1, courses):
    """Shadow lines of the tile courses on one slope of a roof whose ridge runs along Y."""
    for i in range(1, courses):
        q = i / courses
        x, z = x_eave + (x_ridge - x_eave) * q, z_eave + (z_ridge - z_eave) * q
        s = 1 if x_eave > x_ridge else -1
        f.box(PANTILE_DK, x + s * 0.006, (y0 + y1) / 2, z + 0.008, 0.014, y1 - y0, 0.014)


def _gambrel(k, f, cx, w, y0, y1, z, h1, h2, mat=PANTILE, over=0.04):
    """Two-pitch mill roof with its ridge along Y and a boarded gable to the yard."""
    e, kx = w / 2 + over, w * 0.34
    outer = [(cx - e, z), (cx - kx, z + h1), (cx, z + h1 + h2), (cx + kx, z + h1), (cx + e, z)]
    t = 0.035
    inner = [(cx - e + t * 1.6, z), (cx - kx + t * 0.7, z + h1 - t), (cx, z + h1 + h2 - t * 1.4), (cx + kx - t * 0.7, z + h1 - t), (cx + e - t * 1.6, z)]
    for i in range(4):
        _prism(k, mat, [outer[i], outer[i + 1], inner[i + 1], inner[i]], y0 - over, y1 + over)
    _prism(k, BOARD, inner, y0, y1)
    for s in (-1, 1):
        _pantiles(f, cx + s * e, cx + s * kx, z, z + h1, y0 - over, y1 + over, 4)
        _pantiles(f, cx + s * kx, cx, z + h1, z + h1 + h2, y0 - over, y1 + over, 4)
    k.box(PANTILE_DK, cx, (y0 + y1) / 2, z + h1 + h2 + 0.012, 0.05, y1 - y0 + 2 * over, 0.04)


def _mills(k, f, rng):
    spec = LC.DISTRICTS[1]
    mx, my, z0 = spec.x, spec.y, LC.PLINTH_Z_TOP
    # Cobbled yard inside a stone kerb, cart tracks worn across it.
    c = 0.36
    yard = lambda q: [(mx - q + c, my - q + 0.04), (mx + q - c, my - q + 0.04), (mx + q, my - q + 0.04 + c), (mx + q, my + 0.98 - c), (mx + q - c, my + 0.98), (mx - q + c, my + 0.98), (mx - q, my + 0.98 - c), (mx - q, my - q + 0.04 + c)]
    _prism(k, "limestone", yard(1.15), z0 - 0.01, z0 + 0.028, axis="Z")
    _prism(f, "cobble", yard(1.10), z0 + 0.018, z0 + 0.036, axis="Z")
    pz = z0 + 0.036
    for dy in (-0.80, -0.87):
        f.box("gravel", mx - 0.10, my + dy, pz + 0.001, 1.60, 0.020, 0.006)

    # Flour mill: two storeys of stock brick, a boarded floor, pantiled gambrel.
    ax, aw, y0, y1 = mx - 0.44, 0.78, my - 0.47, my + 0.71
    k.box(STOCK, ax, (y0 + y1) / 2, pz + 0.36, aw, y1 - y0, 0.72)
    k.box(BOARD, ax, (y0 + y1) / 2, pz + 0.89, aw + 0.02, y1 - y0 + 0.02, 0.34)
    k.box("redbrick", ax, (y0 + y1) / 2, pz + 0.71, aw + 0.035, y1 - y0 + 0.035, 0.03)
    k.box("redbrick", ax, (y0 + y1) / 2, pz + 0.03, aw + 0.03, y1 - y0 + 0.03, 0.06)
    for i in range(4):
        f.box("#CDBF9E", ax, y0 - 0.012, pz + 0.77 + 0.075 * i, aw + 0.02, 0.008, 0.009)
    _gambrel(k, f, ax, aw, y0, y1, pz + 1.06, 0.34, 0.24)
    for dx in (-0.28, 0.28):
        for q in (0.12, 0.43):
            _arched(f, ax + dx, y0, pz + q, 0.12, 0.19)
        _arched(f, ax + dx, y0 - 0.012, pz + 0.81, 0.12, 0.16, head=BOARD)
    for i in range(4):
        for q in (0.12, 0.43):
            _arched(f, ax - aw / 2, y0 + 0.18 + 0.27 * i, pz + q, 0.12, 0.19)
    # Loophole doors up the middle, then the lucam with its beam, chain and sack.
    for q in (0.03, 0.40):
        f.box("umber", ax, y0 - 0.008, pz + q + 0.13, 0.17, 0.03, 0.25)
        f.box("oak", ax, y0 - 0.05, pz + q + 0.005, 0.24, 0.09, 0.02)
    lz, ly = pz + 1.06, y0 - 0.14
    k.box(BOARD, ax, ly, lz + 0.13, 0.27, 0.32, 0.30)
    for s in (-1, 1):
        _prism(k, PANTILE, [(ax + s * 0.18, lz + 0.26), (ax, lz + 0.43), (ax, lz + 0.39), (ax + s * 0.155, lz + 0.25)], ly - 0.19, ly + 0.24)
    _prism(k, BOARD, [(ax - 0.135, lz + 0.27), (ax + 0.135, lz + 0.27), (ax, lz + 0.39)], ly - 0.155, ly + 0.1)
    f.box("umber", ax, ly - 0.165, lz + 0.12, 0.13, 0.02, 0.21)
    for s in (-1, 1):
        f.beam("umber", (ax + s * 0.115, y0, pz + 0.90), (ax + s * 0.115, ly - 0.11, lz - 0.01), 0.026)
    k.box("timber", ax, ly - 0.22, lz + 0.29, 0.04, 0.15, 0.04)
    f.beam("coal", (ax, ly - 0.27, lz + 0.28), (ax, ly - 0.27, pz + 0.62), 0.012)
    k.lathe("linen", ax, ly - 0.27, pz + 0.47, [(0.045, 0), (0.062, 0.04), (0.052, 0.11), (0.018, 0.16)], segs=9)
    f.box("cream", ax, y0 - 0.026, pz + 0.735, 0.74, 0.02, 0.135)
    _words(f, "charcoal", "FLOUR", ax, y0 - 0.040, pz + 0.735, 0.145)
    # Louvred ventilator on the ridge.
    k.box(BOARD, ax, my + 0.22, pz + 1.70, 0.17, 0.26, 0.14)
    for q in (1.67, 1.71, 1.75):
        f.box("umber", ax, my + 0.085, pz + q, 0.13, 0.01, 0.018)
    _spire(k, "copperroof", ax, my + 0.22, pz + 1.77, 1.0, [(0.125, 0), (0.01, 0.13)])
    f.cyl(GILT, ax, my + 0.22, pz + 1.96, 0.008, 0.004, 0.14, segs=5)

    # Wool warehouse: red brick, stone bands, slate gable, a wall crane swinging a bale.
    wx, ww, v0, v1, wh = mx + 0.16, 0.62, my - 0.55, my + 0.51, 0.88
    k.box("redbrick", wx, (v0 + v1) / 2, pz + wh / 2, ww, v1 - v0, wh)
    for q in (0.45, wh):
        k.box("limestone", wx, (v0 + v1) / 2, pz + q, ww + 0.03, v1 - v0 + 0.03, 0.028)
    _prism(k, "redbrick", [(wx - ww / 2, pz + wh), (wx + ww / 2, pz + wh), (wx, pz + wh + 0.46)], v0 + 0.01, v1)
    for s in (-1, 1):
        _prism(k, "slate", [(wx + s * (ww / 2 + 0.05), pz + wh - 0.01), (wx, pz + wh + 0.53), (wx, pz + wh + 0.47), (wx + s * (ww / 2 + 0.01), pz + wh - 0.02)], v0 - 0.05, v1 + 0.04)
        for i in range(1, 6):
            q = i / 6
            f.box("#56677A", wx + s * (ww / 2 + 0.05) * (1 - q) + s * 0.006, (v0 + v1) / 2, pz + wh + 0.53 * q + 0.004, 0.012, v1 - v0 + 0.08, 0.012)
    k.box("lead", wx, (v0 + v1) / 2, pz + wh + 0.54, 0.05, v1 - v0 + 0.10, 0.035)
    for q in (0.04, 0.48):
        f.box("moss", wx, v0 - 0.008, pz + q + 0.14, 0.16, 0.03, 0.27)
        f.box("oak", wx, v0 - 0.045, pz + q + 0.005, 0.24, 0.08, 0.02)
        for dx in (-0.21, 0.21):
            _arched(f, wx + dx, v0, pz + q + 0.06, 0.11, 0.20, head="limestone")
        for i in range(3):
            _arched(f, wx + ww / 2, v0 + 0.22 + 0.30 * i, pz + q + 0.06, 0.11, 0.20, side="+X", head="limestone")
    f.cyl("limestone", wx, v0 - 0.002, pz + wh + 0.27, 0.082, 0.082, 0.03, segs=18, axis="Y")
    f.cyl(PANE, wx, v0 - 0.012, pz + wh + 0.27, 0.058, 0.058, 0.03, segs=18, axis="Y")
    f.box("cream", wx, v0 - 0.020, pz + wh + 0.085, 0.50, 0.02, 0.135)
    _words(f, "charcoal", "WOOL", wx, v0 - 0.034, pz + wh + 0.085, 0.145)
    k.beam("iron", (wx + 0.13, v0, pz + 0.86), (wx + 0.07, v0 - 0.27, pz + 0.86), 0.022)
    k.beam("iron", (wx + 0.13, v0, pz + 0.68), (wx + 0.08, v0 - 0.22, pz + 0.85), 0.016)
    f.beam("coal", (wx + 0.07, v0 - 0.26, pz + 0.85), (wx + 0.07, v0 - 0.26, pz + 0.42), 0.010)
    k.box("cloth", wx + 0.07, v0 - 0.26, pz + 0.37, 0.13, 0.09, 0.10)

    # Round drying kiln with a tiled cone and a white cowl.
    sx, sy = mx + 0.24, my + 0.70
    k.cyl(STOCK, sx, sy, pz + 0.56, 0.23, 0.22, 1.12, segs=18)
    k.cyl("redbrick", sx, sy, pz + 1.11, 0.245, 0.245, 0.04, segs=18)
    k.lathe(PANTILE, sx, sy, pz + 1.12, [(0.25, 0), (0.07, 0.42)], segs=18)
    k.lathe(BOARD, sx, sy, pz + 1.53, [(0.075, 0), (0.080, 0.06), (0.015, 0.20)], segs=10)
    # Boiler stack.
    k.chimney(mx - 0.80, my + 0.56, pz, h=2.12, r=0.135, mat="terracotta", smoke=False)
    f.smoke(mx - 0.80, my + 0.56, pz + 2.12, s=0.34, puffs=8, drift=(0.9, 0.2), mat="darksmoke")

    # Mill race out of the wheel arch and round to the front of the yard.
    rx0, rx1, ry0, ry1 = mx + 0.47, mx + 1.04, my - 0.30, my + 0.02
    for x, y, w, d in (((rx0 + rx1) / 2, (ry0 + ry1) / 2, rx1 - rx0, ry1 - ry0), (mx + 0.90, my - 0.60, 0.28, 0.62)):
        k.box("limestone", x, y, pz + 0.020, w + 0.08, d + 0.08, 0.05)
    for x, y, w, d in (((rx0 + rx1) / 2, (ry0 + ry1) / 2, rx1 - rx0, ry1 - ry0), (mx + 0.90, my - 0.59, 0.28, 0.64)):
        f.box("water", x, y, pz + 0.042, w, d, 0.014)
    for i in range(7):
        f.box("steam", mx + 0.83 + 0.05 * (i % 3), my - 0.24 - 0.10 * i, pz + 0.051, 0.10, 0.012, 0.006)
    # The wheel stands face-on: ringed rims in ink, spokes and floats in colour.
    qx, qy, qz, r, qw = mx + 0.80, my - 0.15, pz + 0.44, 0.415, 0.17
    for y in (qy - qw / 2, qy + qw / 2):
        _hoop(f, "#B98A52", qx, y, qz, r - 0.080, r, 0.03)
        _hoop(f, "umber", qx, y, qz, r, r + 0.014, 0.034)
        _hoop(f, "umber", qx, y, qz, r - 0.092, r - 0.080, 0.034)
        for i in range(8):
            a = TAU * i / 8 + 0.2
            f.beam("oak", (qx, y, qz), (qx + math.cos(a) * (r - 0.05), y, qz + math.sin(a) * (r - 0.05)), 0.040, 0.026)
    for i in range(18):
        a = TAU * i / 18
        f.box("#8C6B45", qx + math.cos(a) * (r + 0.004), qy, qz + math.sin(a) * (r + 0.004), 0.075, qw + 0.05, 0.020, rot=(0, -a, 0))
    f.cyl("iron", qx, qy, qz, 0.060, 0.060, qw + 0.18, segs=12, axis="Y")
    f.box("limestone", qx, qy + 0.20, pz + 0.21, 0.12, 0.08, 0.42)
    k.box("umber", mx + 0.475, qy, pz + 0.12, 0.02, 0.24, 0.20)
    # Launder on trestles from the back, spilling on to the floats.
    k.box("oak", qx - 0.02, my + 0.26, pz + 0.92, 0.20, 0.66, 0.09)
    f.box("water", qx - 0.02, my + 0.255, pz + 0.968, 0.12, 0.66, 0.010)
    for y in (my + 0.20, my + 0.52):
        for s in (-1, 1):
            f.beam("umber", (qx - 0.02 + s * 0.12, y, pz), (qx - 0.02 + s * 0.06, y, pz + 0.90), 0.035)
    for i in range(6):
        a = math.radians(74 - 17 * i)
        f.ball("steam", qx + math.cos(a) * (r + 0.035), qy, qz + math.sin(a) * (r + 0.035), 0.035, sy=1.9, detail=1)
    for i in range(6):
        f.ball("steam", qx + 0.10 + 0.03 * i, qy - 0.10 + 0.04 * (i % 3), pz + 0.06, 0.028 + 0.008 * (i % 3), detail=1)

    # Loading dock, drays, barrows, stacks and hands.
    k.box("oak", mx - 0.44, my - 0.60, pz + 0.040, 0.76, 0.16, 0.07)
    for i in range(7):
        f.sack(mx - 0.77 + 0.065 * i, my - 0.60 + 0.03 * (i % 2), pz + 0.075, s=0.24, mat=("linen", PALE)[i % 2])
    for i, (x, y, q) in enumerate(((0.33, -0.66, 0), (0.44, -0.66, 0), (0.385, -0.66, 1), (0.33, -0.76, 0))):
        f.box("cloth", mx + x, my + y, pz + 0.042 + 0.085 * q, 0.10, 0.085, 0.08)
    for x, y in ((-0.98, -0.52), (-1.00, -0.42), (-0.93, -0.45)):
        f.barrel(mx + x, my + y, pz, s=0.20)
    f.cart(mx - 0.58, my - 0.83, pz, face=0, s=S * 1.05, load="sacks", body="#8A3F30")
    f.cart(mx + 0.40, my - 0.92, pz, face=180, s=S * 1.05, load="bales", body="#4F6E5C")
    f.handcart(mx + 0.30, my - 0.79, pz, face=170, s=S, load="bales")
    f.handcart(mx - 0.96, my - 0.68, pz, face=20, s=S, load="crates")
    for x, y, face, pose, coat, hat in (
        (-0.70, -0.70, 80, "reach", "linen", "cap"), (-0.42, -0.72, 90, "carry", "umber", "none"), (-0.24, -0.66, 100, "carry", "tan", "none"),
        (-0.18, -0.76, 200, "stand", "charcoal", "topper"), (0.14, -0.68, 60, "work", "indigo", "cap"), (0.22, -0.72, 95, "reach", "moss", "cap"),
        (-0.62, -0.58, 270, "work", "cream", "cap"), (0.58, -0.70, 180, "stride", "soot", "bowler"), (-0.05, -0.98, 10, "stride", "umber", "cap"),
        (0.62, -0.36, 60, "work", "teal", "cap"), (-0.98, -0.20, 270, "carry", "slateblue", "none")):
        f.worker(mx + x, my + y, pz + (0.075 if y == -0.58 else 0.0), face=face, pose=pose, coat=coat, hat=hat, legs="umber", s=S)
    for x, y in ((0.02, -0.72), (0.06, -0.70)):
        f.worker(mx + x, my + y, pz, face=200, coat=("madder", "teal")[x > 0.04], skirt=True, hat="bonnet", apron="cream", s=S)
    for x, y in ((-1.02, -0.62), (0.60, -0.78)):
        f.lamp(mx + x, my + y, pz, h=1.9, s=0.14)


def build_clockworks_mills():
    """Build both landmarks; returns their inked collection."""
    coll = LC.get_or_create_collection(LC.COLL_CLOCK_MILLS, clear=True)
    fine_coll = LC.get_or_create_collection("NoInk", clear=False)
    for obj in [o for o in fine_coll.objects if o.name.startswith("CM_")]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for name, build, seed in (("BigBen", _palace, 1859), ("Mills", _mills, 1801)):
        ink, fine = Kit(coll, f"CM_{name}", seed=seed), _MiniKit(fine_coll, f"CM_{name}_fine", seed=seed)
        build(ink, fine, random.Random(seed))
        ink.finish()
        fine.finish()
    return coll


if __name__ == "__main__":
    build_clockworks_mills()
