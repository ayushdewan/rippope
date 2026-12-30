"""Middle floor of the Hope Brewery: copper house and fermenting room.

The back row is the way of the wort, from left to right: boiled with hops in the copper, strained in the hop back, pumped over the
cooler and run into the fermenting vat. The front row is what comes of it: yeast in the press, foam in the skimming trough, cold from
the ice machine, and the exciseman at his desk who taxes all of it.
"""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix

from district_cutaways import _arch_kit as ak
from district_cutaways.ch11_iron_foundry import PlateKit

WORT = "#C2963F"
YEAST = "#E0C98F"
PALE = "#8FB2BC"   # paint of the ice machine
ICE = "#BFD8CF"
LIGHT_OAK = "#B08D60"
CEILING = 3.05


def _rows(n, a, b):
    """`n` numbers from `a` to `b`."""
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def _on(x, y, r, deg):
    """The point `r` away from `(x, y)` in the direction `deg`."""
    a = math.radians(deg)
    return x + r * math.cos(a), y + r * math.sin(a)


def _froth(k: PlateKit, spots, mat="cream", grain=0.030) -> None:
    """Foam: balls at `(x, y, z, radius)` melted into one soft lump, so that the pen draws its edge and not every ball."""
    balls = bmesh.new()
    for x, y, z, r in spots:
        bmesh.ops.create_icosphere(balls, subdivisions=2, radius=r, matrix=Matrix.Translation((x, y, z)))
    mesh = bpy.data.meshes.new("tmp_foam")
    balls.to_mesh(mesh)
    balls.free()
    obj = bpy.data.objects.new("tmp_foam", mesh)
    bpy.context.scene.collection.objects.link(obj)
    melt = obj.modifiers.new("melt", "REMESH")
    melt.mode, melt.voxel_size = "VOXEL", grain
    soft = obj.modifiers.new("soft", "SMOOTH")
    soft.factor, soft.iterations = 0.5, 2
    lump = bmesh.new()
    lump.from_mesh(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    ak._merge_bm(k.bm(mat, True), lump)
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def _hops(k: PlateKit, spots) -> None:
    """Hop cones at `(x, y, z, radius)`, two greens mixed."""
    for i, (x, y, z, r) in enumerate(spots):
        k.ball("grass" if i % 3 == 0 else "moss", x, y, z, r, sx=0.9, sz=1.2)


def _flame(k: PlateKit, mat, x, y, z, w, h, lean=0.0) -> None:
    """One tongue of fire, flat to the viewer."""
    side = [(-0.34, 0), (-0.50, 0.20), (-0.42, 0.42), (-0.20, 0.66), (-0.10, 0.82), (0.02, 1.0), (0.10, 0.76), (0.28, 0.58), (0.46, 0.36), (0.48, 0.16), (0.34, 0)]
    k.prism(mat, [(x + a * w + lean * b * b, z + b * h) for a, b in side], y - 0.02, y + 0.02)


def _thermometer(k: PlateKit, x, y, z, h=0.42) -> None:
    """Brass-backed thermometer facing the viewer, its foot at `z`."""
    k.box("brass", x, y, z + h / 2, 0.095, 0.03, h, bevel=0.008)
    k.box("paper", x, y - 0.02, z + h * 0.54, 0.060, 0.012, h * 0.74)
    k.box("crimson", x, y - 0.03, z + h * 0.40, 0.020, 0.012, h * 0.52)
    k.ball("crimson", x, y - 0.03, z + h * 0.13, 0.030, detail=1)


# ---- the way of the wort ----------------------------------------------------------------------------------------
def _brewing_copper(k: PlateKit, x, y, z) -> None:
    """Domed kettle walled in over its fire. Hops go in by the man-hole, the wort leaves by the cock on the right."""
    front, back, top = y - 0.80, y + 0.68, z + 0.92
    fx, r = x + 0.20, 0.42
    # Brickwork with a deep arched fire mouth
    crown = [(fx + r * math.cos(math.pi * i / 14), z + 0.44 + 0.36 * math.sin(math.pi * i / 14)) for i in range(15)]
    k.prism("redbrick", [(x + 0.98, z), (x + 0.98, top), (x - 0.98, top), (x - 0.98, z), (fx - r, z), *crown[::-1], (fx + r, z)], front, front + 0.62)
    k.box("redbrick", x, (front + 0.62 + back) / 2, z + 0.46, 1.96, back - front - 0.62, 0.92)
    k.box("limestone", x, (front + back) / 2 - 0.02, top + 0.03, 2.06, back - front + 0.12, 0.07, bevel=0.01)
    ak.add_arch_ring(k.bm("sandstone"), fx, front - 0.02, z + 0.44, r, 0.36, 0.09, 0.09, segs=11)
    for s in (-1, 1):
        k.box("sandstone", fx + s * (r + 0.045), front - 0.02, z + 0.22, 0.09, 0.09, 0.44)
        k.box("iron", x + s * 0.90, front - 0.03, z + 0.46, 0.08, 0.05, 0.92)
    # The fire itself: a red glow, tongues before it and coal on the bars
    k.box("cherry", fx, front + 0.60, z + 0.42, 2 * r, 0.03, 0.80)
    k.box("iron", fx, front + 0.28, z + 0.13, 2 * r, 0.58, 0.05)
    for i in range(8):
        k.box("iron", fx - 0.35 + 0.10 * i, front - 0.02, z + 0.155, 0.035, 0.12, 0.05)
    for dx, w, h, lean in ((-0.30, 0.26, 0.44, 0.06), (-0.10, 0.30, 0.60, -0.04), (0.12, 0.30, 0.56, 0.05), (0.31, 0.24, 0.42, -0.05)):
        _flame(k, "hot", fx + dx, front + 0.40, z + 0.18, w, h, lean)
    for dx, w, h, lean in ((-0.22, 0.17, 0.28, 0.04), (0.0, 0.22, 0.40, 0.05), (0.22, 0.17, 0.30, -0.05)):
        _flame(k, "whitehot", fx + dx, front + 0.30, z + 0.18, w, h, lean)
    for i, (dx, dy) in enumerate(((-0.33, 0.14), (-0.22, 0.08), (-0.10, 0.12), (0.02, 0.08), (0.13, 0.13), (0.24, 0.08), (0.34, 0.15), (-0.16, 0.20), (0.18, 0.21))):
        k.ball("coal" if i % 2 == 0 else "hot", fx + dx, front + dy, z + 0.195, 0.066 + 0.012 * (i % 3), detail=1, smooth=False)

    # The kettle: belly, girdle and dome
    base = top + 0.04
    dome = [(0.83, 0.44), (0.80, 0.54), (0.72, 0.68), (0.58, 0.82), (0.40, 0.93), (0.22, 1.00), (0.17, 1.05)]
    k.lathe("copper", x, y, base, [(0.62, 0), (0.78, 0.08), (0.86, 0.22), (0.86, 0.38), (0.83, 0.44)], segs=32)
    k.lathe("copper", x, y, base, dome, segs=32)
    k.cyl("brass", x, y, base + 0.41, 0.885, 0.885, 0.07, segs=32)
    k.rivets("copper", [(*_on(x, y, 0.89, d), base + 0.41) for d in range(186, 356, 12)], 0.020)
    for d in (238, 276, 314, 352):
        seam = [(*_on(x, y, r + 0.004, d), base + h) for r, h in dome[:-1]]
        k.tube("#A8672E", seam, 0.017, segs=6, joints=False)
    k.cyl("brass", x, y, base + 1.05, 0.20, 0.20, 0.05, segs=18)
    # Neck for the steam, bent over into the flue
    neck, flue = base + 1.20, (x - 0.80, y + 0.52)
    k.tube("copper", [(x, y, base + 1.0), (x, y, neck), (flue[0] + 0.1, flue[1] - 0.1, neck)], 0.115, segs=14)
    k.box("redbrick", *flue, (top + z + CEILING) / 2, 0.52, 0.42, z + CEILING - top)
    k.box("limestone", *flue, z + 1.52, 0.60, 0.46, 0.08)
    # Man-hole, open, with its lid thrown back
    turn = math.radians(216)
    px, py = _on(x, y, 0.655, 216)
    pz, lean = base + 0.76, math.radians(47)
    out = (math.sin(lean) * math.cos(turn), math.sin(lean) * math.sin(turn), math.cos(lean))
    up = (-math.cos(lean) * math.cos(turn), -math.cos(lean) * math.sin(turn), math.sin(lean))
    at = lambda u, n: (px + up[0] * u + out[0] * n, py + up[1] * u + out[1] * n, pz + up[2] * u + out[2] * n)
    k.cyl("brass", *at(0, 0.02), 0.245, 0.245, 0.12, segs=20, rot=(0, lean, turn))
    k.cyl("coal", *at(0, 0.082), 0.195, 0.195, 0.01, segs=20, rot=(0, lean, turn))
    k.cyl("copper", *at(0.27, 0.27), 0.225, 0.225, 0.04, segs=20, rot=(0, math.pi / 2 - lean, turn + math.pi))
    k.ball("brass", *at(0.31, 0.27), 0.05, detail=1)
    k.gauge(x + 0.10, y - 0.90, base + 0.20, r=0.12)
    k.heap("coal", x + 1.16, y - 0.42, z, r=0.28, h=0.24, n=18)
    k.light(fx, front - 0.25, z + 0.50, 45)

    # Stoker with a shovel of coal
    k.worker(x + 1.08, front - 0.46, z, face=152, pose="push", coat="madder", hat="cap", apron="umber")
    k.beam("oak", (x + 0.86, front - 0.32, z + 0.98), (fx + 0.32, front - 0.12, z + 0.40), 0.035)
    k.box("iron", fx + 0.23, front - 0.09, z + 0.33, 0.24, 0.20, 0.03, rot=(0, 0.5, 2.8))
    k.ball("coal", fx + 0.22, front - 0.09, z + 0.39, 0.07, detail=1, smooth=False)
    for dx, dy, r in ((0.36, -0.52, 0.055), (0.20, -0.36, 0.04), (0.50, -0.30, 0.045)):
        k.ball("coal", fx + dx, front + dy, z + 0.02 + r * 0.6, r, detail=1, smooth=False)

    # Staging on the left, and the boy who tips the hops in
    sx, sy, deck = x - 1.34, y - 0.25, z + 0.68
    k.box("oak", sx, sy, deck, 0.70, 1.10, 0.07)
    for dx in (-0.30, 0.30):
        for dy in (-0.48, 0.48):
            k.box("timber", sx + dx, sy + dy, z + 0.325, 0.075, 0.075, 0.65)
    k.beam("timber", (sx - 0.30, sy - 0.50, z + 0.10), (sx + 0.30, sy - 0.50, z + 0.56), 0.05)
    deck += 0.035
    k.worker(sx + 0.02, sy - 0.20, deck, face=8, pose="reach", coat="weld", hat="cap", apron="linen")
    hands = (sx + 0.30, sy - 0.16, deck + 1.33)
    tip = math.radians(116)
    k.cyl("linen", hands[0] + 0.05, hands[1], hands[2] - 0.02, 0.19, 0.15, 0.46, segs=14, rot=(0, tip, 0))
    k.ball("linen", hands[0] - 0.16, hands[1], hands[2] + 0.08, 0.19, detail=2)
    mouth, hole = (hands[0] + 0.27, hands[1], hands[2] - 0.13), at(0, 0.10)
    k.ball("moss", *mouth, 0.120)
    _hops(k, [(mouth[0] + dx, mouth[1] - 0.06, mouth[2] + dz, 0.045) for dx, dz in ((0.06, 0.05), (0.09, -0.03), (0.0, -0.06), (0.03, 0.0))])
    _hops(k, [(*(p + (q - p) * i / 11 + d * (-1) ** i for p, q, d in zip(mouth, hole, (0.035, 0.02, 0.0))), 0.042) for i in range(12)])
    k.sack(sx - 0.14, sy + 0.36, deck, s=1.05, mat="rope")


def _wort_main(k: PlateKit, z) -> None:
    """The copper pipe from vessel to vessel, with its cocks and the pump that lifts the wort over the cooler."""
    # Copper to hop back, ending in an open spout
    k.tube("copper", [(-2.72, 1.12, z + 1.38), (-1.62, 1.12, z + 1.35), (-1.62, 1.12, z + 1.24)], 0.060, segs=12)
    k.cyl("brass", -2.34, 1.12, z + 1.37, 0.095, 0.095, 0.14, segs=12, axis="X")
    k.cyl("brass", -2.34, 1.12, z + 1.49, 0.025, 0.025, 0.16, segs=8)
    k.wheel("crimson", -2.34, 1.10, z + 1.59, 0.12, t=0.035, spokes=5)
    k.cyl(WORT, -1.62, 1.12, z + 1.17, 0.050, 0.036, 0.20, segs=10)
    # Hop back to pump, and up to the head of the cooler
    px, py = -0.16, 1.28
    k.tube("copper", [(-0.80, py, z + 0.48), (-0.80, py, z + 0.20), (px, py, z + 0.20)], 0.055, segs=12)
    k.cyl("iron", px, py, z + 0.06, 0.22, 0.20, 0.12, segs=16)
    k.lathe("brass", px, py, z + 0.12, [(0.13, 0), (0.13, 0.52), (0.17, 0.54), (0.17, 0.60), (0.12, 0.62)], segs=16)
    k.lathe("copper", px, py, z + 0.72, [(0.12, 0), (0.16, 0.10), (0.16, 0.24), (0.10, 0.36), (0.055, 0.41)], segs=16)
    k.wheel("iron", px + 0.02, py - 0.24, z + 0.62, 0.21, t=0.04, spokes=5)
    k.cyl("iron", px + 0.02, py - 0.14, z + 0.62, 0.03, 0.03, 0.20, segs=8, axis="Y")
    k.tube("copper", [(px, py, z + 1.10), (px, py, z + 2.12), (0.46, py - 0.05, z + 2.12)], 0.055, segs=12)
    k.cyl("brass", px, py, z + 1.42, 0.085, 0.085, 0.05, segs=12)
    # Cooler to vat
    k.tube("copper", [(2.14, 1.10, z + 0.52), (2.90, 1.10, z + 0.52)], 0.060, segs=12)
    k.cyl("brass", 2.56, 1.10, z + 0.52, 0.095, 0.095, 0.14, segs=12, axis="X")
    k.cyl("brass", 2.56, 1.10, z + 0.68, 0.025, 0.025, 0.20, segs=8)
    k.wheel("crimson", 2.56, 1.07, z + 0.80, 0.13, t=0.035, spokes=5)


def _hop_back(k: PlateKit, x, y, z) -> None:
    """Copper strainer on iron legs, cut open: hops above the slotted floor, clear wort under it."""
    r, foot, h = 0.72, z + 0.50, 0.58
    for d in (45, 135, 225, 315):
        k.lathe("iron", *_on(x, y, 0.56, d), z, [(0.085, 0), (0.05, 0.08), (0.045, 0.40), (0.08, 0.48)], segs=10)
    k.cyl("iron", x, y, foot, r + 0.03, r + 0.03, 0.06, segs=32)
    a0, a1 = -52, 232
    k.sweep("copper", x, y, foot + 0.03, [(r - 0.045, 0), (r, 0), (r, h), (r - 0.045, h)], a0, a1, segs=30)
    for hh in (0.10, 0.36):
        k.sweep("brass", x, y, foot + hh, [(r, 0), (r + 0.02, 0), (r + 0.02, 0.05), (r, 0.05)], a0, a1, segs=30)
    k.sweep("brass", x, y, foot + h, [(r - 0.06, 0), (r + 0.035, 0), (r + 0.035, 0.055), (r - 0.06, 0.055)], a0, a1, segs=30)
    for d in (a0, a1):
        px, py = _on(x, y, r - 0.015, d)
        k.box("brass", px, py, foot + 0.03 + h / 2, 0.07, 0.07, h + 0.05, rot=(0, 0, math.radians(d)))
    k.cyl(WORT, x, y, foot + 0.115, r - 0.05, r - 0.05, 0.17, segs=32)
    k.cyl("copper", x, y, foot + 0.215, r - 0.046, r - 0.046, 0.05, segs=32)
    for d in range(236, 308, 8):
        k.box("coal", *_on(x, y, r - 0.044, d), foot + 0.215, 0.012, 0.045, 0.024, rot=(0, 0, math.radians(d)))
    k.cyl("moss", x, y, foot + 0.40, r - 0.055, r - 0.055, 0.32, segs=32)
    k.lathe("moss", x + 0.12, y + 0.04, foot + 0.55, [(0.54, 0), (0.44, 0.08), (0.22, 0.15), (0.04, 0.18)], segs=20, smooth=True)
    k.ball(WORT, x - 0.42, y - 0.03, foot + 0.562, 0.20, sy=0.8, sz=0.10)
    cones = []
    for _ in range(90):
        a, q = k.rng.uniform(0, 2 * math.pi), k.rng.random() ** 0.5
        px, py = x + 0.12 + math.cos(a) * 0.52 * q, y + 0.02 + math.sin(a) * 0.58 * q
        if math.hypot(px - x + 0.42, py - y + 0.03) > 0.20:
            cones.append((px, py, foot + 0.575 + 0.15 * (1 - q), k.rng.uniform(0.040, 0.058)))
    for _ in range(46):
        cones.append((*_on(x, y, r - 0.085, k.rng.uniform(236, 304)), foot + k.rng.uniform(0.27, 0.54), k.rng.uniform(0.040, 0.058)))
    _hops(k, cones)

    # Man forking the spent hops over
    k.worker(x - 0.80, y - 0.92, z, face=52, pose="work", coat="teal", hat="cap", apron="linen")
    grip, prong = (x - 0.62, y - 0.72, z + 0.86), (x - 0.30, y - 0.18, z + 1.32)
    k.beam("oak", (grip[0] - 0.14, grip[1] - 0.20, z + 0.66), prong, 0.032)
    for s in (-1, 0, 1):
        k.beam("iron", prong, (prong[0] + 0.10 + 0.05 * s, prong[1] + 0.12 - 0.04 * s, prong[2] + 0.05), 0.018)
    _hops(k, [(prong[0] + dx, prong[1] + 0.05, prong[2] + dz, 0.050) for dx, dz in ((0.02, 0.04), (0.10, 0.05), (0.17, 0.08), (0.06, 0.12), (0.13, 0.14), (0.09, 0.19))])


def _wort_cooler(k: PlateKit, x, y, z) -> None:
    """Wort running in a film down a stack of cold pipes, from a gutter on top into a broad tray."""
    wide, n = 1.46, 10
    levels = _rows(n, z + 0.72, z + 1.86)
    for s in (-1, 1):
        k.box("mahogany", x + s * 0.70, y + 0.13, z + 1.02, 0.10, 0.10, 2.04)
        k.beam("mahogany", (x + s * 0.70, y + 0.60, z), (x + s * 0.70, y + 0.16, z + 1.30), 0.07)
    for i, h in enumerate(levels):
        k.cyl("lead", x, y, h, 0.056, 0.056, wide, segs=14, axis="X")
        for s in (-1, 1):
            k.cyl("copper", x + s * wide / 2, y, h, 0.066, 0.066, 0.06, segs=14, axis="X")
        if i + 1 < n:
            s, mid, r = (-1) ** i, (h + levels[i + 1]) / 2, (levels[i + 1] - h) / 2
            bend = [(x + s * (wide / 2 + 0.03 + 0.10 * math.cos(math.pi * j / 6 - math.pi / 2)), y, mid + r * math.sin(math.pi * j / 6 - math.pi / 2)) for j in range(7)]
            k.tube("copper", bend, 0.042, segs=8)
    # Gutter with holes along its foot, and the film below it
    k.prism("copper", [(y - 0.17, z + 2.08), (y - 0.10, z + 1.94), (y + 0.10, z + 1.94), (y + 0.17, z + 2.08)], x - 0.86, x + 0.86, plane="YZ")
    k.box(WORT, x, y, z + 2.083, 1.64, 0.27, 0.012)
    for dx in (-0.86, 0.86):
        k.box("copper", x + dx, y, z + 2.02, 0.04, 0.38, 0.18)
    px = x - wide / 2 + 0.10
    while px < x + wide / 2 - 0.08:
        w, low = k.rng.uniform(0.035, 0.10), k.rng.choice((0.62, 0.62, 0.62, 0.90, 1.15))
        k.box(WORT, px, y - 0.064, z + (1.94 + low) / 2, w, 0.022, 1.94 - low)
        px += w + k.rng.uniform(0.05, 0.10)
    # Tray on trestles
    k.box("copper", x, y - 0.06, z + 0.50, 1.92, 0.74, 0.04)
    for dy in (-0.42, 0.30):
        k.box("copper", x, y + dy, z + 0.56, 1.92, 0.04, 0.14)
    for dx in (-0.95, 0.95):
        k.box("copper", x + dx, y - 0.06, z + 0.56, 0.04, 0.74, 0.14)
        k.box("mahogany", x + dx * 0.88, y - 0.06, z + 0.24, 0.08, 0.60, 0.48)
    k.box(WORT, x, y - 0.06, z + 0.58, 1.86, 0.68, 0.02)
    _thermometer(k, x + 0.55, y - 0.10, z + 1.22, h=0.46)


def _fermenting_vat(k: PlateKit, x, y, z) -> None:
    """Tall open vat of oak staves in iron hoops, its yeast working up into a crown and over the edge."""
    r0, r1, h, foot = 0.88, 0.80, 1.30, z + 0.10
    for dy in (-0.45, 0.0, 0.45):
        k.box("timber", x, y + dy, z + 0.05, 1.46, 0.14, 0.10)
    n = 26
    for i in range(n):
        a = 360 * i / n
        k.sweep(LIGHT_OAK if i % 5 in (1, 3) else "oak", x, y, foot, [(r0 - 0.06, 0), (r0, 0), (r1, h), (r1 - 0.06, h)], a + 0.35, a + 360 / n - 0.35, segs=1)
    rim = lambda f: r0 + (r1 - r0) * f
    for f in (0.07, 0.34, 0.66, 0.93):
        k.cyl("iron", x, y, foot + h * f, rim(f) + 0.018, rim(f) + 0.014, 0.065, segs=n)
        k.box("brass", *_on(x, y, rim(f) + 0.02, 262), foot + h * f, 0.07, 0.03, 0.045, rot=(0, 0, math.radians(-8)))
    top = foot + h
    foam = [(*_on(x, y, 0.70, d), top + 0.05 + 0.03 * math.sin(d), 0.17 + 0.03 * math.cos(d * 1.7)) for d in range(0, 360, 20)]
    foam += [(*_on(x, y, 0.42, d), top + 0.20, 0.22 + 0.03 * math.sin(d)) for d in range(10, 360, 50)]
    foam += [(x - 0.10, y - 0.06, top + 0.30, 0.24), (x + 0.18, y + 0.04, top + 0.27, 0.22), (x, y, top + 0.05, 0.36)]
    # Tongues of foam down the staves
    for d, low, fat in ((219, 0.56, 0.085), (241, 0.26, 0.095), (263, 0.40, 0.075), (285, 0.74, 0.090), (307, 0.34, 0.085)):
        steps = int(low / 0.05)
        for i in range(steps + 1):
            f = 1 - i / steps * low / h
            foam.append((*_on(x, y, rim(f), d + 1.5 * math.sin(i)), foot + h * f, fat * (1.12 - 0.42 * i / steps)))
        foam.append((*_on(x, y, rim(1 - low / h), d), top - low - 0.02, fat * 1.02))
    _froth(k, foam)

    # Ladder against the side, and a boy skimming with a long ladle
    foot_x, head_x = x + 1.42, x + 0.86
    for dy in (-0.17, 0.17):
        k.beam("timber", (foot_x, y - 0.10 + dy, z), (head_x, y - 0.10 + dy, z + 1.60), 0.05)
    for i in range(1, 8):
        t = i / 8
        k.beam("timber", (foot_x + (head_x - foot_x) * t, y - 0.28, z + 1.60 * t), (foot_x + (head_x - foot_x) * t, y + 0.08, z + 1.60 * t), 0.035)
    k.worker(x + 1.22, y - 0.10, z + 0.60, face=176, pose="work", coat="moss", hat="cap", apron="linen")
    scoop = (x + 0.40, y - 0.40, top + 0.36)
    k.beam("oak", (x + 1.00, y - 0.12, z + 1.40), scoop, 0.03)
    k.lathe("copper", scoop[0] - 0.05, scoop[1], scoop[2] - 0.07, [(0.05, 0), (0.12, 0.04), (0.13, 0.11)], segs=14)
    _froth(k, [(scoop[0] - 0.05, scoop[1], scoop[2] + 0.06, 0.11)])


# ---- the front row ----------------------------------------------------------------------------------------------
def _yeast_press(k: PlateKit, x, y, z) -> None:
    """Iron screw press squeezing the beer out of folded cloths full of yeast."""
    for s in (-1, 1):
        k.prism("iron", [(x + s * 0.60, z), (x + s * 0.34, z), (x + s * 0.40, z + 0.30), (x + s * 0.54, z + 0.30)], y - 0.26, y + 0.26)
        k.cyl("iron", x + s * 0.46, y, z + 0.76, 0.045, 0.045, 0.80, segs=12)
        k.lathe("brass", x + s * 0.46, y, z + 1.27, [(0.07, 0), (0.07, 0.05), (0.03, 0.09)], segs=10)
    k.box("iron", x, y, z + 0.33, 1.18, 0.62, 0.08, bevel=0.01)
    k.box("lead", x, y, z + 0.40, 1.02, 0.66, 0.06)
    k.box(WORT, x, y, z + 0.432, 0.94, 0.58, 0.01)
    k.prism("lead", [(x + 0.46, z + 0.42), (x + 0.68, z + 0.36), (x + 0.68, z + 0.33), (x + 0.46, z + 0.37)], y - 0.26, y - 0.12)
    k.beam(WORT, (x + 0.69, y - 0.19, z + 0.37), (x + 0.71, y - 0.19, z + 0.18), 0.03)
    k.bucket(x + 0.72, y - 0.19, z, s=1.15, fill=WORT)
    # Boards and cloths, with yeast swelling out between them
    h = z + 0.445
    for i in range(6):
        k.box("oak", x, y, h + 0.0125, 0.74, 0.50, 0.025)
        k.box("cream", x, y, h + 0.053, 0.66, 0.46, 0.056, bevel=0.012)
        for dx in (-0.24, -0.05, 0.17, 0.27):
            k.ball(YEAST, x + dx + 0.03 * (-1) ** i, y - 0.235, h + 0.050, 0.030, sx=1.6, detail=1)
        h += 0.082
    k.box("iron", x, y, h + 0.03, 0.72, 0.50, 0.06, bevel=0.01)
    k.cyl("iron", x, y, h + 0.09, 0.12, 0.09, 0.08, segs=14)
    # Crosshead, screw and capstan wheel
    k.prism("iron", [(x - 0.56, z + 1.14), (x - 0.18, z + 1.08), (x + 0.18, z + 1.08), (x + 0.56, z + 1.14), (x + 0.56, z + 1.24), (x + 0.16, z + 1.29), (x - 0.16, z + 1.29), (x - 0.56, z + 1.24)], y - 0.10, y + 0.10)
    k.cyl("brass", x, y, z + 1.19, 0.11, 0.11, 0.24, segs=14)
    for i in range(6):
        k.cyl("lead", x, y, h + 0.13 + i * 0.024, 0.055, 0.055, 0.013, segs=12)
    k.cyl("lead", x, y, (h + z + 1.40) / 2, 0.042, 0.042, z + 1.40 - h, segs=12)
    k.wheel("crimson", x, y, z + 1.38, 0.46, t=0.05, spokes=4, axis="Z")
    k.cyl("brass", x, y, z + 1.40, 0.075, 0.06, 0.08, segs=12)
    # Cakes of pressed yeast in a tray
    k.box("oak", x + 0.42, y - 0.62, z + 0.05, 0.56, 0.36, 0.10)
    for dx, dz in ((-0.17, 0.0), (0.0, 0.0), (0.17, 0.0), (-0.08, 0.10), (0.09, 0.10)):
        k.box(YEAST, x + 0.42 + dx, y - 0.62, z + 0.145 + dz, 0.15, 0.24, 0.09, bevel=0.012)
    k.worker(x - 0.76, y + 0.02, z, face=0, pose="reach", coat="indigo", hat="cap", apron="cream")


def _skimming_trough(k: PlateKit, x, y, z) -> None:
    """Slate trough, its foam pushed along by a board that hangs from a trolley on a rail."""
    w, d, low, top = 1.80, 0.66, z + 0.18, z + 0.54
    for dx in (-0.72, 0.0, 0.72):
        k.box("limestone", x + dx, y, z + 0.09, 0.16, d - 0.10, 0.18)
    k.box("slateblue", x, y, low + 0.03, w, d, 0.06)
    for s in (-1, 1):
        k.box("slateblue", x, y + s * (d / 2 - 0.03), (low + top) / 2, w, 0.06, top - low)
    k.box("slateblue", x - w / 2 + 0.03, y, (low + top) / 2, 0.06, d, top - low)
    k.box("slateblue", x + w / 2 - 0.03, y, (low + top) / 2 - 0.06, 0.06, d, top - low - 0.12)
    for dx in (-0.62, 0.0, 0.62):
        k.box("iron", x + dx, y - d / 2 - 0.012, (low + top) / 2, 0.05, 0.03, top - low + 0.02)
        k.ball("brass", x + dx, y - d / 2 - 0.035, (low + top) / 2, 0.032, detail=1)
    # Foam: thin behind the board, heaped before it, falling into a tub
    k.box("cream", x - 0.30, y, top - 0.10, w - 0.70, d - 0.13, 0.10)
    k.box("cream", x + 0.45, y, top - 0.06, 0.82, d - 0.13, 0.14)
    bx, tx, ty = x + 0.12, x + w / 2 + 0.23, y - 0.10
    foam = [(bx + dx, y + dy, top + dz, r) for dx, dy, dz, r in (
        (0.16, -0.14, 0.02, 0.13), (0.20, 0.13, 0.05, 0.16), (0.34, -0.17, 0.03, 0.12), (0.32, 0.0, 0.12, 0.17), (0.44, 0.10, 0.05, 0.16), (0.50, -0.14, 0.02, 0.14),
        (0.62, 0.12, 0.01, 0.13), (0.64, -0.10, -0.01, 0.13), (0.76, -0.02, -0.05, 0.13), (0.84, -0.06, -0.12, 0.11), (0.88, -0.08, -0.20, 0.09))]
    foam += [(tx - 0.08, ty, z + 0.30, 0.13), (tx + 0.06, ty - 0.05, z + 0.30, 0.13), (tx + 0.10, ty + 0.06, z + 0.27, 0.11), (tx + 0.04, ty - 0.20, z + 0.22, 0.07), (tx + 0.05, ty - 0.23, z + 0.14, 0.05)]
    _froth(k, foam)
    _froth(k, [(x - 0.80 + 0.075 * (i % 12), y - 0.21 + 0.14 * (i % 4), top - 0.075, 0.080 + 0.012 * (i % 3)) for i in range(36)])
    k.vat(tx, ty, z, r=0.23, h=0.25, body="oak", fill="cream")
    # Rail, trolley and board
    for s in (-1, 1):
        k.box("iron", x + s * (w / 2 - 0.02), y + d / 2 + 0.03, z + 0.44, 0.06, 0.06, 0.88)
        k.beam("iron", (x + s * (w / 2 - 0.02), y + d / 2 + 0.03, z + 0.86), (x + s * (w / 2 - 0.02), y, z + 0.86), 0.05)
    k.box("iron", x, y, z + 0.86, w + 0.10, 0.045, 0.06)
    for dx in (-0.11, 0.11):
        k.wheel("iron", bx + dx, y - 0.05, z + 0.91, 0.075, t=0.04, spokes=4)
    k.box("crimson", bx, y - 0.06, z + 0.81, 0.34, 0.03, 0.07)
    k.beam("oak", (bx, y - 0.04, z + 0.82), (bx, y, z + 0.60), 0.05)
    k.box("oak", bx, y, top + 0.06, 0.56, 0.035, 0.28, rot=(0, 0, math.radians(38)))
    # Skimmer at her handle
    k.worker(x + 0.84, y + 0.56, z, face=214, pose="work", coat="plum", skirt=True, hat="bonnet", apron="cream")
    k.beam("oak", (x + 0.60, y + 0.40, z + 0.88), (bx, y + 0.02, z + 0.68), 0.035)


def _ice_machine(k: PlateKit, x, y, z) -> None:
    """Ammonia compressor lying on its bed, with flywheel, and the coil that it keeps white with frost."""
    k.box("limestone", x, y, z + 0.04, 1.84, 0.70, 0.08, bevel=0.01)
    wx, axle = x - 0.52, z + 0.58
    k.prism(PALE, [(x - 0.72, z + 0.08), (x + 0.48, z + 0.08), (x + 0.48, z + 0.40), (x + 0.02, z + 0.40), (x - 0.18, z + 0.30), (x - 0.72, z + 0.30)], y - 0.06, y + 0.22)
    k.prism(PALE, [(wx - 0.15, z + 0.30), (wx + 0.15, z + 0.30), (wx + 0.07, axle + 0.08), (wx - 0.07, axle + 0.08)], y - 0.02, y + 0.18)
    k.wheel("iron", wx, y - 0.16, axle, 0.48, t=0.09, spokes=6)
    k.cyl("brass", wx, y - 0.23, axle, 0.085, 0.085, 0.10, segs=14, axis="Y")
    k.cyl("iron", wx, y + 0.02, axle, 0.045, 0.045, 0.36, segs=10, axis="Y")
    # Cylinder with brass covers, rod and guide
    cx = x + 0.26
    k.cyl(PALE, cx, y, axle, 0.185, 0.185, 0.46, segs=22, axis="X")
    for dx in (-0.24, 0.24):
        k.cyl("brass", cx + dx, y, axle, 0.215, 0.215, 0.05, segs=22, axis="X")
        k.rivets("iron", [(cx + dx - 0.03, y - 0.17 * math.cos(t), axle + 0.17 * math.sin(t)) for t in (-0.8, 0.0, 0.8)], 0.018)
    k.cyl("lead", cx - 0.38, y, axle, 0.030, 0.030, 0.30, segs=10, axis="X")
    k.beam("iron", (wx + 0.10, y - 0.05, axle + 0.16), (cx - 0.48, y - 0.02, axle), 0.055)
    for dx in (-0.12, 0.12):
        k.lathe("brass", cx + dx, y, axle + 0.17, [(0.065, 0), (0.065, 0.07), (0.04, 0.10), (0.04, 0.16)], segs=12)
    k.tube("paper", [(cx - 0.12, y, axle + 0.32), (cx - 0.12, y, z + 1.16), (x + 0.64, y, z + 1.16)], 0.040, segs=10)
    k.gauge(cx + 0.12, y - 0.02, axle + 0.42, r=0.095)
    # The coil in its drip pan, hung with icicles
    qx, qr, turns = x + 0.70, 0.215, 7
    k.cyl("lead", qx, y, z + 0.12, 0.30, 0.32, 0.10, segs=22)
    k.cyl(ICE, qx, y, z + 0.62, 0.13, 0.13, 0.95, segs=14)
    coil = [(*_on(qx, y, qr, 360 * i / 16), z + 0.22 + 0.93 * i / (16 * turns)) for i in range(16 * turns + 1)]
    k.tube("paper", coil, 0.046, segs=7, joints=False)
    for d in range(200, 345, 24):
        px, py = _on(qx, y, qr + 0.015, d)
        k.cyl(ICE, px, py, z + 1.02 - 0.03 * (d % 5), 0.004, 0.022, 0.16, segs=6)
    _froth(k, [(*_on(qx, y, 0.27, d), z + 0.17, 0.06 + 0.02 * (d % 3)) for d in range(180, 370, 14)], mat="paper")
    # The cold goes back into the pipes of the cooler
    k.tube("paper", [(qx, y, z + 1.14), (qx, y, z + 1.30), (2.20, y + 0.45, z + 1.30), (2.20, 1.20, z + 1.30), (2.04, 1.20, z + 1.30)], 0.045, segs=10)
    for t in (0.15, 0.35, 0.6, 0.8):
        k.cyl(ICE, qx + (2.20 - qx) * t, y + 0.45 * t, z + 1.20, 0.004, 0.020, 0.13, segs=6)
    # Blocks of ice drawn from the pan
    for dx, dz, turn in ((0.12, 0.0, 0.10), (0.46, 0.0, -0.12), (0.28, 0.21, 0.05)):
        k.box(ICE, x + dx, y - 0.62, z + 0.105 + dz, 0.30, 0.24, 0.20, bevel=0.015, rot=(0, 0, turn))


def _excise_desk(k: PlateKit, x, y, z) -> None:
    """High desk of the Excise: ledger, saccharometers in their jars, and a till under lock."""
    w, d, low, top = 1.34, 0.50, z + 0.44, z + 0.90
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.lathe("mahogany", x + sx * (w / 2 - 0.07), y + sy * (d / 2 - 0.07), z, [(0.045, 0), (0.03, 0.05), (0.055, 0.14), (0.03, 0.24), (0.05, 0.44)], segs=10)
        k.box("mahogany", x + sx * (w / 2 - 0.07), y, z + 0.14, 0.05, d - 0.14, 0.05)
    k.box("mahogany", x, y, z + 0.14, w - 0.12, 0.05, 0.05)
    k.box("mahogany", x, y, (low + top) / 2, w, d, top - low)
    k.box("mahogany", x, y, top + 0.02, w + 0.10, d + 0.10, 0.045, bevel=0.01)
    # Front: the painted name and an iron-bound till
    k.box("cream", x - 0.20, y - d / 2 - 0.012, z + 0.69, 0.80, 0.03, 0.26)
    k.text("EXCISE", x - 0.20, y - d / 2 - 0.04, z + 0.69, size=0.215, mat="charcoal")
    k.box("iron", x + 0.43, y - d / 2 - 0.02, z + 0.67, 0.34, 0.06, 0.34)
    k.box("brass", x + 0.43, y - d / 2 - 0.065, z + 0.65, 0.12, 0.05, 0.12, bevel=0.01)
    k.ring("brass", x + 0.43, y - d / 2 - 0.065, z + 0.715, 0.045, 0.014, segs=12)
    # Ledger open on a slope towards the light
    tilt = math.radians(34)
    lx, ly, lz = x - 0.36, y - 0.02, top + 0.17
    k.prism("mahogany", [(ly - 0.22, top + 0.04), (ly + 0.20, top + 0.04), (ly + 0.20, top + 0.31), (ly - 0.22, top + 0.06)], lx - 0.29, lx + 0.29, plane="YZ")
    on = lambda u, v, off: (lx + u, ly + v * math.cos(tilt) - off * math.sin(tilt), lz + 0.02 + v * math.sin(tilt) + off * math.cos(tilt))
    k.box("madder", *on(0, 0, 0.015), 0.56, 0.42, 0.02, rot=(tilt, 0, 0))
    for s in (-1, 1):
        k.box("paper", *on(s * 0.128, 0, 0.04), 0.25, 0.37, 0.035, rot=(tilt, 0, 0))
        for i in range(5):
            k.box("charcoal", *on(s * 0.128, 0.11 - 0.055 * i, 0.062), 0.17, 0.010, 0.006, rot=(tilt, 0, 0))
    # Samples in glass jars, each with its float
    for dx, h, fill in ((0.06, 0.26, WORT), (0.22, 0.34, "chestnut"), (0.38, 0.28, WORT)):
        jx, jy = x + dx, y - 0.06
        k.cyl("glassgreen", jx, jy, top + 0.055, 0.075, 0.075, 0.03, segs=14)
        k.cyl(fill, jx, jy, top + 0.07 + h * 0.36, 0.062, 0.062, h * 0.72, segs=14)
        k.cyl("glassgreen", jx, jy, top + 0.07 + h * 0.86, 0.062, 0.062, h * 0.28, segs=14)
        k.cyl("brass", jx, jy, top + 0.12 + h * 1.02, 0.011, 0.011, h * 0.45, segs=6)
    # The exciseman with his glass
    ex, ey = x + 0.98, y + 0.08
    k.worker(ex, ey, z, face=192, pose="work", coat="indigo", hat="topper")
    hand, lens = (ex - 0.38, ey + 0.05, z + 0.84), (ex - 0.33, ey - 0.10, z + 1.19)
    k.beam("umber", hand, (lens[0] - 0.01, lens[1] + 0.02, lens[2] - 0.12), 0.03)
    k.ring("brass", *lens, 0.105, 0.018, segs=18, tilt=28)
    k.cyl("glass", *lens, 0.095, 0.095, 0.012, segs=18, axis="Y", rot=(0, 0, math.radians(28)))


def build(k: PlateKit, z: float) -> None:
    _brewing_copper(k, -3.42, 1.17, z)
    _hop_back(k, -1.20, 1.15, z)
    _wort_cooler(k, 1.20, 1.20, z)
    _fermenting_vat(k, 3.62, 1.12, z)
    _wort_main(k, z)

    _yeast_press(k, -3.98, -0.95, z)
    _skimming_trough(k, -1.26, -0.95, z)
    _ice_machine(k, 1.20, -0.95, z)
    _excise_desk(k, 3.52, -0.95, z)

    # The brewer at the cock of the vat
    k.worker(2.36, 0.46, z, face=66, pose="work", coat="rose", hat="bowler", apron="cream")

    # Sack of hops waiting to go up to the copper
    hx, hy = -4.64, -1.60
    k.box("rope", hx, hy, z + 0.21, 0.46, 0.32, 0.42, bevel=0.05)
    k.box("rope", hx, hy, z + 0.41, 0.49, 0.35, 0.07, bevel=0.018)
    k.ball("moss", hx, hy, z + 0.42, 0.19, sx=1.05, sy=0.72, sz=0.62)
    _hops(k, [(hx - 0.17 + 0.057 * i, hy + 0.09 * ((i * 3 % 5) / 2 - 1.1), z + 0.475 + 0.055 * math.sin(math.pi * i / 6), 0.047) for i in range(7)])
    _hops(k, [(hx - 0.13 + 0.065 * i, hy - 0.10, z + 0.475 + 0.02 * (i % 2), 0.045) for i in range(5)])
    _hops(k, [(hx + 0.36, hy - 0.05, z + 0.055, 0.042), (hx + 0.29, hy - 0.16, z + 0.055, 0.040)])
    k.text("HOPS", hx, hy - 0.166, z + 0.21, size=0.12, mat="charcoal")
