"""Victorian London landmarks: the Shutterglass Exchange and the Thames Underground Railworks (`LDN_RailGlass`).

  - Chapter 2, Shutterglass Exchange: a stepped iron and glass palace after Paxton, painted cream and blue. Two glazed
    tiers, a long vaulted nave, a tall transept with a fan gable over the entrance portico, flags along every eave, and
    the brick cone of its glassworks smoking behind. Carriages and a crowd in the forecourt.
  - Chapter 4, Thames Underground Railworks: a brick terminus raised on a viaduct. Station house with a clock tower, a
    train shed with a glazed gable, one express steaming out over the arches while another runs in, an underground line
    diving into the brickwork, and cabs on the rank below.

Everything is built around each landmark's own origin and moved into place on `finish()`. What must read as a shape goes
through the kit and gets an ink line; hair-fine things (people, horses, wheels, rails, thin mullions) go through
`k.fine`, which ends up in the shared `NoInk` collection and is drawn in colour only.
"""

from __future__ import annotations

import math
import os
import sys

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402

from district_cutaways import _arch_kit as ak  # noqa: E402
from district_cutaways.ch04_railworks import half_disc, prism, prism_x  # noqa: E402
from london_coords import COLL_RAIL_GLASS, DISTRICTS, get_or_create_collection  # noqa: E402
from victorian_kit import LONDON_S, Kit  # noqa: E402

CREAM = "#EDE3CB"
BLUE = "#7FA3B8"
RED = "#B4584A"
GREEN = "#3F5A4C"
STEEL = "#A3A6A4"
APPLE = "#5B7F55"
LAKE = "#8A3B38"
OLIVE = "#8E7B3A"
PANE = "#46545A"


class Mini(Kit):
    """A `Kit` for the atlas: few facets, solid wheels, an origin added when it finishes, and a twin without ink."""

    def __init__(self, coll, prefix, origin=(0.0, 0.0), seed=1851, fine_coll=None, twin=True):
        super().__init__(coll, prefix, seed)
        self.origin = origin
        self.fine = Mini(fine_coll, prefix + "Fine", origin, seed + 1, twin=False) if twin else self

    def ball(self, mat, x, y, z, r, sx=1.0, sy=1.0, sz=1.0, detail=2, smooth=True) -> None:
        super().ball(mat, x, y, z, r, sx, sy, sz, detail=1, smooth=smooth)

    def cyl(self, mat, x, y, z, r0, r1, h, segs=16, axis="Z", rot=None) -> None:
        super().cyl(mat, x, y, z, r0, r1, h, segs=min(segs, 12), axis=axis, rot=rot)

    def _wheels(self, at, face, s, spots, r, mat="umber") -> None:
        for f, l in spots:
            x, y, z = at(f, l, r)
            for m, q, w in ((mat, 1.0, 0.07), ("tan", 0.72, 0.11)):
                self.cyl(m, x, y, z, r * q * s, r * q * s, w * s, segs=12, axis="Y", rot=(0, 0, math.radians(face)))

    def text(self, string, x, y, z, **kw) -> None:
        super().text(string, x + self.origin[0], y + self.origin[1], z, **kw)

    def place(self, build, x, y, z, face=0.0, s=1.0, **kw) -> None:
        """Run `build(kit, **kw)` at the origin, then drop both its inked and its fine parts here."""
        t = Mini(None, "tmp")
        build(t, **kw)
        m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(face), 4, "Z") @ Matrix.Scale(s, 4)
        for src, dst in ((t, self), (t.fine, self.fine)):
            for key, bm in src._bms.items():
                bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
                ak._merge_bm(dst.bm(*key), bm)

    def finish(self) -> None:
        if self.fine is not self:
            self.fine.finish()
        for bm in self._bms.values():
            bmesh.ops.translate(bm, vec=(*self.origin, 0.0), verts=bm.verts)
        super().finish()


# ---- street life ----------------------------------------------------------------------------------------------------
COATS = ("charcoal", "umber", "indigo", "moss", "plum", "madder", "slateblue", "tan", "teal", "rose")


def _folk(k: Mini, x, y, z=0.03, coat=None, lady=None) -> None:
    """A passer-by 0.17 tall."""
    f = k.fine
    lady = f.rng.random() < 0.4 if lady is None else lady
    coat = coat or f.rng.choice(COATS)
    if lady:
        f.cyl(coat, x, y, z + 0.042, 0.034, 0.015, 0.085, segs=8)
    else:
        for d in (-0.010, 0.010):
            f.box("charcoal", x + d, y, z + 0.034, 0.014, 0.016, 0.068)
    f.cyl(coat, x, y, z + 0.094, 0.018, 0.022, 0.056, segs=7)
    for d in (-0.024, 0.024):
        f.box(coat, x + d, y - 0.006, z + 0.090, 0.010, 0.014, 0.054)
    f.ball("skin", x, y - 0.002, z + 0.136, 0.014)
    if lady:
        f.ball("cream", x, y + 0.005, z + 0.144, 0.017)
    else:
        f.cyl("coal", x, y, z + 0.149, 0.020, 0.020, 0.004, segs=8)
        f.cyl("coal", x, y, z + 0.164, 0.012, 0.014, 0.030, segs=7)


def _crowd(k: Mini, n, x0, x1, y0, y1, keep=lambda x, y: True) -> None:
    done = tries = 0
    while done < n and tries < n * 20:
        tries += 1
        x, y = k.fine.rng.uniform(x0, x1), k.fine.rng.uniform(y0, y1)
        if keep(x, y):
            _folk(k, x, y)
            done += 1


def _lamp(k: Mini, x, y, z=0.03) -> None:
    f = k.fine
    f.cyl("iron", x, y, z + 0.13, 0.014, 0.009, 0.26, segs=6)
    f.cyl("glow", x, y, z + 0.285, 0.016, 0.026, 0.05, segs=6)
    f.cyl("iron", x, y, z + 0.322, 0.032, 0.004, 0.028, segs=6)


def _flag(k: Mini, x, y, z, mat, h=0.24, w=0.17) -> None:
    k.fine.cyl("umber", x, y, z + h / 2, 0.011, 0.008, h, segs=6)
    k.fine.sheet(mat, (x, y, z + h - 0.10), (x + w, y, z + h - 0.09), (x + w, y, z + h - 0.005), (x, y, z + h), nx=5, nz=1, ripple=0.014, waves=1.0)


# ---- Chapter 2: Shutterglass Exchange -------------------------------------------------------------------------------
def _glass_tier(k: Mini, x0, x1, y0, y1, z0, z1, bays) -> None:
    """Glazed storey with cream columns, a blue frieze and a cream cornice; every other mullion is hair-fine."""
    cx, cy, cz, h = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, z1 - z0
    k.box("glass", cx, cy, cz, x1 - x0 - 0.03, y1 - y0 - 0.03, h)
    k.fine.box(CREAM, cx, cy, z0 + 0.03, x1 - x0, y1 - y0, 0.06)
    k.fine.box(BLUE, cx, cy, z1 - 0.055, x1 - x0, y1 - y0, 0.06)
    k.box(CREAM, cx, cy, z1, x1 - x0 + 0.05, y1 - y0 + 0.05, 0.05)
    # Ridge-and-furrow glazing on the flat
    n = bays * 2
    for i in range(n):
        a, w = x0 + (x1 - x0) * i / n, (x1 - x0) / n
        prism(k.fine.bm("glass"), [(a + 0.006, z1 + 0.024), (a + w - 0.006, z1 + 0.024), (a + w / 2, z1 + 0.024 + w * 0.42)], y0 + 0.03, y1 - 0.03)
        k.fine.box(CREAM, a + w / 2, cy, z1 + 0.026 + w * 0.42, 0.010, y1 - y0 - 0.05, 0.010)
    w = (x1 - x0) / bays
    for i in range(bays * 2 + 1):
        x = x0 + w * i / 2
        if i % 2 == 0:
            (k if i in (0, bays * 2) else k.fine).box(CREAM, x, y0, cz, 0.036, 0.036, h)
        else:
            for d in (-w / 4, 0, w / 4):
                k.fine.box(CREAM, x + d, y0 + 0.006, cz, 0.012, 0.016, h)
            ak.add_arch_ring(k.fine.bm(CREAM), x, y0 + 0.004, z1 - 0.15, w * 0.36, w * 0.36, 0.014, 0.018, segs=8)
    k.fine.box(CREAM, cx, y0 + 0.006, z0 + h * 0.42, x1 - x0, 0.016, 0.012)
    side = max(2, round((y1 - y0) / w))
    for i in range(side + 1):
        for x in (x0, x1):
            k.fine.box(CREAM, x, y0 + (y1 - y0) * i / side, cz, 0.036, 0.036, h)


def _vault(k: Mini, along, c0, c1, mid, z, r, rise, ribs) -> None:
    """Glazed barrel along X or Y between `c0` and `c1`, centred on `mid`: inked main ribs, fine glazing bars between."""
    pts = [(p, z + (q - z) * rise / r) for p, q in half_disc(mid, z, r, 14)]
    ring = [(mid + (p - mid) * 1.04, z + (q - z) * 1.05) for p, q in pts]
    (prism_x if along == "X" else prism)(k.bm("glass"), pts, c0, c1)
    for i in range(ribs * 3 + 1):
        c = c0 + (c1 - c0) * i / (ribs * 3)
        for a, b in zip(ring, ring[1:]):
            p, q = ((c, a[0], a[1]), (c, b[0], b[1])) if along == "X" else ((a[0], c, a[1]), (b[0], c, b[1]))
            (k if i in (0, ribs * 3) else k.fine).beam(CREAM, p, q, 0.034 if i % 3 == 0 else 0.012)
    for j in (1, 3, 5, 7, 9, 11, 13):
        a = ring[j]
        p, q = ((c0, *a), (c1, *a)) if along == "X" else ((a[0], c0, a[1]), (a[0], c1, a[1]))
        k.fine.beam(BLUE if j == 7 else CREAM, p, q, 0.036 if j == 7 else 0.014)


def _shutterglass(coll, noink) -> None:
    spec = DISTRICTS[2]
    k = Mini(coll, "LDN_Shutterglass", (spec.x, spec.y), seed=1851, fine_coll=noink)
    # Forecourt: gravel sweep, flagged apron
    outline = [(-1.18, -0.62), (-0.86, -1.02), (-0.30, -1.20), (0.30, -1.20), (0.86, -1.02), (1.18, -0.62), (1.18, 1.04), (-1.18, 1.04)]
    bm = k.bm("cobble")
    top, bot = ([bm.verts.new((x, y, z)) for x, y in outline] for z in (0.030, -0.02))
    bm.faces.new(top)
    for i in range(len(top)):
        j = (i + 1) % len(top)
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    k.box("limestone", 0, -0.62, 0.036, 1.30, 0.30, 0.03)
    k.box("limestone", 0, 0.30, 0.036, 2.30, 1.34, 0.03)
    for i in range(9):
        k.fine.box("gravel", -0.52 + i * 0.13, -0.62, 0.052, 0.008, 0.30, 0.002)

    # The palace: two stepped tiers, nave, transept
    _glass_tier(k, -1.10, 1.10, -0.30, 0.92, 0.05, 0.46, 10)
    _glass_tier(k, -0.84, 0.84, -0.14, 0.80, 0.48, 0.80, 8)
    _vault(k, "X", -0.82, 0.82, 0.33, 0.82, 0.38, 0.36, 6)
    k.box("glass", 0, 0.20, 0.62, 0.94, 1.36, 1.14)
    for x in (-0.47, -0.235, 0.235, 0.47):
        (k if abs(x) > 0.4 else k.fine).box(CREAM, x, -0.49, 0.62, 0.050, 0.05, 1.16)
    for z, m in ((0.50, BLUE), (0.56, CREAM), (0.84, CREAM), (1.14, BLUE), (1.20, CREAM)):
        k.fine.box(m, 0, 0.20, z, 1.00, 1.42, 0.05)
    for x in (-0.35, -0.12, 0.12, 0.35):
        ak.add_arch_ring(k.fine.bm(CREAM), x, -0.495, 0.96, 0.085, 0.085, 0.025, 0.04, segs=8)
        for d in (-0.05, 0.0, 0.05):
            k.fine.box(CREAM, x + d, -0.49, 0.98, 0.012, 0.02, 0.24)
    _vault(k, "Y", -0.50, 0.90, 0.0, 1.22, 0.47, 0.50, 5)
    for r in (0.20, 0.33):
        ak.add_arch_ring(k.fine.bm(CREAM), 0, -0.515, 1.22, r, r * 1.06, 0.024, 0.04, segs=14)
    for i in range(1, 16):
        a, main = math.pi * i / 16, i % 2 == 0
        k.fine.beam(BLUE if i % 4 == 0 else CREAM, (0.09 * math.cos(a), -0.52, 1.22 + 0.09 * math.sin(a)),
                                     (0.46 * math.cos(a), -0.52, 1.22 + 0.49 * math.sin(a)), 0.026 if main else 0.012)
    ak.add_arch_ring(k.bm(RED), 0, -0.52, 1.22, 0.475, 0.505, 0.045, 0.05, segs=16)
    k.cyl("paper", 0, -0.545, 1.22, 0.095, 0.095, 0.03, segs=12, axis="Y")
    k.fine.beam("coal", (0, -0.565, 1.22), (0, -0.565, 1.29), 0.014)
    k.fine.beam("coal", (0, -0.565, 1.22), (0.045, -0.565, 1.20), 0.014)

    # Portico: steps, columns, name board
    for i in range(3):
        (k if i == 0 else k.fine).box("limestone" if i % 2 else "cobble", 0, -0.70 - 0.05 * (2 - i), 0.045 + 0.03 * i, 1.10, 0.36, 0.03)
    for x in (-0.48, -0.29, 0.29, 0.48):
        k.cyl(CREAM, x, -0.80, 0.28, 0.030, 0.024, 0.36, segs=8)
        k.box(CREAM, x, -0.80, 0.455, 0.075, 0.075, 0.03)
    prism(k.bm("umber"), [(-0.17, 0.10), (0.17, 0.10)] + half_disc(0, 0.29, 0.17, 8), -0.545, -0.525)
    k.box(CREAM, 0, -0.67, 0.545, 1.14, 0.34, 0.15)
    k.box(BLUE, 0, -0.67, 0.63, 1.20, 0.38, 0.03)
    k.fine.text("EXCHANGE", 0, -0.848, 0.545, size=0.165)
    for i in range(12):
        k.fine.box(CREAM, -0.55 + i * 0.10, -0.85, 0.675, 0.016, 0.016, 0.06)
    k.fine.box(CREAM, 0, -0.85, 0.71, 1.14, 0.02, 0.014)

    # Flags along every eave, one great one on the crown
    tints = ("madder", "indigo", "weld", "moss")
    for i, x in enumerate((-1.08, -0.86, -0.64, 0.64, 0.86, 1.08)):
        _flag(k, x, -0.28, 0.48, tints[i % 4])
    for i, x in enumerate((-0.82, -0.60, 0.60, 0.82)):
        _flag(k, x, -0.12, 0.82, tints[(i + 1) % 4])
    for i, x in enumerate((-0.50, 0.50)):
        _flag(k, x, -0.80, 0.64, tints[i], h=0.24)
    _flag(k, 0.0, -0.46, 1.76, RED, h=0.44, w=0.24)
    k.cyl("brass", 0, 0.20, 1.80, 0.05, 0.01, 0.14, segs=8)

    # The glasshouse cone at the back
    k.lathe("redbrick", 0.86, 0.98, 0.0, [(0.30, 0), (0.29, 0.40), (0.18, 1.02), (0.13, 1.34), (0.15, 1.38), (0.11, 1.44)], segs=14)
    for h, r in ((0.62, 0.262), (0.98, 0.196), (1.26, 0.152)):
        k.cyl("limestone", 0.86, 0.98, h, r, r - 0.005, 0.03, segs=12)
    k.smoke(0.86, 0.98, 1.44, s=0.30, puffs=6, drift=(0.8, 0.2), mat="darksmoke")

    # Carriages and company
    f = k.fine
    f.hansom(-0.66, -0.93, 0.03, face=12, s=LONDON_S)
    f.hansom(0.46, -1.07, 0.03, face=4, s=LONDON_S, body="indigo")
    f.cart(-0.98, -0.52, 0.03, face=60, s=LONDON_S, load="crates")
    f.omnibus(0.62, -0.80, 0.03, face=-28, s=LONDON_S, body="crimson")
    for x, y in ((-0.72, -0.62), (0.72, -0.60), (-0.30, -1.16), (0.30, -1.16), (1.12, -0.56), (-1.10, -0.60)):
        _lamp(k, x, y)
    for x in (-0.98, 0.98):
        k.cyl("terracotta", x, -0.44, 0.07, 0.045, 0.06, 0.08, segs=8)
        k.ball("sage", x, -0.44, 0.18, 0.09, smooth=False)

    def clear(x, y):
        inside = y > -1.16 + 0.44 * max(0.0, abs(x) - 0.30) / 0.88 * 1.3
        carriage = (-0.80 < x < -0.24 and y < -0.80) or (x > 0.34 and y < -0.62)
        return inside and not carriage and not (abs(x) < 0.58 and y > -0.88)

    _crowd(k, 30, -1.05, 0.75, -1.12, -0.52, clear)
    for x in (-0.38, -0.08, 0.16, 0.38):
        _folk(k, x, -0.80, z=0.12)
    k.finish()


# ---- Chapter 4: Thames Underground Railworks ------------------------------------------------------------------------
def _running_wheels(t: Mini, spots, r, mat="iron", y=0.056) -> None:
    for f in spots:
        for side in (-y, y):
            t.fine.cyl(STEEL, f, side, r, r, r, 0.016, segs=12, axis="Y")
            t.fine.cyl(mat, f, side, r, r * 0.76, r * 0.76, 0.022, segs=10, axis="Y")
            t.fine.cyl("brass", f, side, r, r * 0.25, r * 0.25, 0.028, segs=6, axis="Y")


def _engine(t: Mini, body=APPLE) -> None:
    """Express engine 0.54 long, running towards +X, rail top at z = 0."""
    t.fine.box(LAKE, 0.0, 0, 0.078, 0.50, 0.12, 0.018)
    t.fine.box(LAKE, 0.0, 0, 0.055, 0.48, 0.07, 0.030)
    t.cyl(body, 0.065, 0, 0.145, 0.056, 0.056, 0.29, segs=12, axis="X")
    t.cyl("coal", 0.225, 0, 0.145, 0.060, 0.060, 0.08, segs=12, axis="X")
    t.fine.cyl(STEEL, 0.268, 0, 0.145, 0.040, 0.030, 0.014, segs=10, axis="X")
    for f in (-0.05, 0.03, 0.11, 0.18):
        t.fine.cyl("brass", f, 0, 0.145, 0.0585, 0.0585, 0.010, segs=12, axis="X")
    t.box(body, -0.140, 0, 0.150, 0.13, 0.125, 0.130)
    t.fine.box("coal", -0.150, 0, 0.226, 0.17, 0.140, 0.018)
    t.fine.box("cream", -0.135, 0, 0.184, 0.055, 0.130, 0.045)
    t.cyl("coal", 0.225, 0, 0.240, 0.020, 0.026, 0.090, segs=8)
    t.fine.cyl("copper", 0.225, 0, 0.290, 0.036, 0.032, 0.022, segs=8)
    t.ball("brass", 0.07, 0, 0.212, 0.034)
    t.fine.box("crimson", 0.262, 0, 0.066, 0.016, 0.130, 0.034)
    for y in (-0.060, 0.060):
        prism(t.fine.bm(body), half_disc(-0.02, 0.086, 0.060, 8), y - 0.006, y + 0.006)
        ak.add_arch_ring(t.fine.bm("brass"), -0.02, y, 0.086, 0.056, 0.056, 0.008, 0.016, segs=8)
        t.fine.cyl(body, 0.19, y * 1.08, 0.052, 0.018, 0.018, 0.07, segs=8, axis="X")
        t.fine.beam(STEEL, (0.155, y * 1.16, 0.052), (-0.01, y * 1.16, 0.044), 0.008)
        t.fine.ball("glow", 0.276, y * 0.7, 0.098, 0.013)
        t.fine.cyl("iron", 0.282, y * 0.75, 0.066, 0.014, 0.014, 0.024, segs=8, axis="X")
    _running_wheels(t, (-0.02,), 0.062, mat=LAKE)
    _running_wheels(t, (0.14, 0.215, -0.17), 0.032)


def _tender(t: Mini, body=APPLE) -> None:
    t.fine.box("iron", 0, 0, 0.068, 0.22, 0.11, 0.020)
    t.box(body, 0, 0, 0.115, 0.22, 0.125, 0.080)
    for y in (-0.064, 0.064):
        for z in (0.092, 0.138):
            t.fine.box("weld", 0, y, z, 0.19, 0.003, 0.005)
    t.ball("coal", 0, 0, 0.158, 0.075, sx=1.25, sy=0.72, sz=0.42, smooth=False)
    _running_wheels(t, (-0.075, 0.0, 0.075), 0.032)


def _carriage(t: Mini, body=LAKE, upper=CREAM, length=0.36) -> None:
    t.fine.box("iron", 0, 0, 0.062, length - 0.02, 0.09, 0.022)
    t.box(body, 0, 0, 0.135, length, 0.125, 0.130)
    t.fine.box(upper, 0, 0, 0.172, length - 0.008, 0.127, 0.050)
    n = 4
    for i in range(n):
        cx = -length / 2 + length * (i + 0.5) / n
        for d in (-0.027, 0, 0.027):
            t.fine.box(PANE, cx + d, 0, 0.172, 0.019, 0.129, 0.036)
        for d in (-0.013, 0.013):
            t.fine.box("coal", cx + d, 0, 0.135, 0.003, 0.127, 0.120)
    arc = [(0.072 * math.cos(math.pi * i / 6), 0.200 + 0.030 * math.sin(math.pi * i / 6)) for i in range(7)]
    prism_x(t.bm("soot"), arc, -length / 2 - 0.006, length / 2 + 0.006)
    _running_wheels(t, (-length / 2 + 0.05, -length / 2 + 0.11, length / 2 - 0.11, length / 2 - 0.05), 0.028)


def _rails(k: Mini, pts, z, gauge=0.085) -> None:
    """Track laid along a polyline: ballast, sleepers, rails."""
    f = k.fine
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        d = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / d, (bx - ax) / d
        a = math.atan2(by - ay, bx - ax)
        f.box("gravel", (ax + bx) / 2, (ay + by) / 2, z + 0.002, d + 0.02, gauge + 0.09, 0.006, rot=(0, 0, a))
        n = max(1, round(d / 0.05))
        for i in range(n):
            t = (i + 0.5) / n
            f.box("umber", ax + (bx - ax) * t, ay + (by - ay) * t, z + 0.007, 0.018, gauge + 0.05, 0.010, rot=(0, 0, a))
        for s in (-gauge / 2, gauge / 2):
            f.beam(STEEL, (ax + nx * s, ay + ny * s, z + 0.018), (bx + nx * s, by + ny * s, z + 0.018), 0.010)


def _sash(k: Mini, x, y, z, w, h, arched=True) -> None:
    """Dark window with a stone surround on a south wall."""
    pts = [(x - w / 2, z), (x + w / 2, z)] + (half_disc(x, z + h, w / 2, 6) if arched else [(x + w / 2, z + h), (x - w / 2, z + h)])
    prism(k.fine.bm("limestone"), [(x + (p - x) * 1.5, z + (q - z) * 1.12 - 0.012) for p, q in pts], y - 0.012, y + 0.01)
    prism(k.fine.bm(PANE), pts, y - 0.020, y)
    k.fine.box(CREAM, x, y - 0.022, z + h * 0.55, 0.007, 0.006, h * 1.1)
    k.fine.box(CREAM, x, y - 0.022, z + h * 0.6, w, 0.006, 0.007)


def _railworks(coll, noink) -> None:
    spec = DISTRICTS[4]
    k = Mini(coll, "LDN_Railworks", (spec.x, spec.y), seed=1863, fine_coll=noink)
    f = k.fine
    deck = 0.50

    # Station yard, setts with flagged pavements
    k.box("cobble", 0, -0.66, 0.012, 2.40, 0.84, 0.040)
    k.box("limestone", -0.26, -0.52, 0.030, 1.74, 0.14, 0.036)
    k.box("limestone", 0, -1.06, 0.022, 2.44, 0.05, 0.050)
    k.box("cobble", 0, 0.30, 0.010, 2.44, 1.52, 0.036)
    for i in range(13):
        f.box("gravel", -1.08 + i * 0.135, -0.52, 0.049, 0.008, 0.14, 0.002)

    # Viaduct and the arches under the station
    k.box("redbrick", 0, 0.30, deck / 2, 2.30, 1.40, deck)
    k.box("redbrick", 0, -0.21, deck / 2, 3.02, 0.44, deck)
    k.box("limestone", 0, -0.21, deck - 0.02, 3.08, 0.52, 0.045)
    k.box("limestone", 0, 0.545, deck - 0.02, 2.36, 0.97, 0.045)
    fronts = ("coal", "door", "coal", "door", "entrance", "coal", "door", "coal", None, "coal")
    for i, kind in enumerate(fronts):
        x = -1.34 + i * 0.298
        k.box("terracotta", x - 0.149, -0.445, 0.22, 0.062, 0.05, 0.44)
        f.box("limestone", x - 0.149, -0.450, 0.255, 0.080, 0.06, 0.030)
        if kind is None:
            continue
        ak.add_arch_ring(f.bm("limestone"), x, -0.440, 0.26, 0.108, 0.108, 0.028, 0.03, segs=10)
        fill = {"coal": "coal", "door": "moss", "entrance": "glow"}[kind]
        prism(k.bm(fill), [(x - 0.105, 0.03), (x + 0.105, 0.03)] + half_disc(x, 0.26, 0.105, 8), -0.443, -0.430)
        if kind == "door":
            for d in (-0.05, 0.0, 0.05):
                f.box("coal", x + d, -0.446, 0.16, 0.007, 0.010, 0.26)
        elif kind == "coal" and i % 2 == 0:
            k.box(RED if i % 4 else "weld", x, -0.49, 0.262, 0.24, 0.11, 0.014, rot=(math.radians(24), 0, 0))
            k.box("oak", x, -0.50, 0.085, 0.20, 0.07, 0.085)
            for j in range(5):
                f.ball(("madder", "weld", "moss", "cream", "vermilion")[j], x - 0.07 + j * 0.035, -0.50, 0.135, 0.017)
    k.box("terracotta", 1.49, -0.445, 0.22, 0.062, 0.05, 0.44)
    for x in (-1.50, 1.50):
        k.box("redbrick", x, -0.21, 0.30, 0.10, 0.52, 0.60)
        k.box("limestone", x, -0.21, 0.61, 0.13, 0.55, 0.035)
    # Railing along the viaduct edge
    for i in range(38):
        f.box("iron", -1.44 + i * 0.078, -0.45, deck + 0.035, 0.008, 0.008, 0.07)
    f.box("iron", 0, -0.45, deck + 0.068, 2.92, 0.010, 0.010)

    # Entrance canopy over the cab rank
    k.box("glass", -0.148, -0.60, 0.40, 0.84, 0.32, 0.018)
    for i in range(11):
        f.box(GREEN, -0.55 + i * 0.0805, -0.60, 0.412, 0.012, 0.33, 0.012)
    k.box(GREEN, -0.148, -0.765, 0.385, 0.88, 0.022, 0.060)
    for x in (-0.55, -0.148, 0.254):
        k.cyl(GREEN, x, -0.75, 0.20, 0.014, 0.012, 0.36, segs=6)

    # Station house: banded brick, tall slate roof, dormers and stacks
    hx, hy, hw, hd, z1 = -0.80, 0.56, 0.68, 0.74, 1.12
    k.box("redbrick", hx, hy, (deck + z1) / 2, hw, hd, z1 - deck)
    for z in (0.80, z1):
        k.box("limestone", hx, hy, z, hw + 0.04, hd + 0.04, 0.035)
    for i in range(4):
        x = hx - 0.245 + i * 0.163
        _sash(k, x, hy - hd / 2, 0.585, 0.070, 0.11)
        _sash(k, x, hy - hd / 2, 0.885, 0.070, 0.11)
    prism_x(k.bm("slate"), [(hy - hd / 2 - 0.03, z1 + 0.015), (hy + hd / 2 + 0.03, z1 + 0.015), (hy + 0.06, z1 + 0.42), (hy - 0.06, z1 + 0.42)], hx - hw / 2 + 0.02, hx + hw / 2 + 0.01)
    k.box("brass", hx, hy, z1 + 0.43, hw, 0.13, 0.022)
    for i in range(12):
        f.box("iron", hx - 0.32 + i * 0.058, hy, z1 + 0.465, 0.010, 0.010, 0.05)
    for x in (hx - 0.18, hx + 0.08):
        k.box("terracotta", x, hy - 0.27, z1 + 0.14, 0.11, 0.18, 0.17)
        prism(k.bm("slate"), [(x - 0.075, z1 + 0.22), (x + 0.075, z1 + 0.22), (x, z1 + 0.33)], hy - 0.38, hy - 0.12)
        k.box(PANE, x, hy - 0.363, z1 + 0.14, 0.055, 0.012, 0.09)
    for x, y in ((hx - 0.30, hy + 0.12), (hx + 0.20, hy + 0.14)):
        k.box("redbrick", x, y, z1 + 0.40, 0.10, 0.15, 0.40)
        k.box("limestone", x, y, z1 + 0.60, 0.125, 0.175, 0.03)
        for d in (-0.04, 0.04):
            f.cyl("terracotta", x, y + d, z1 + 0.65, 0.022, 0.018, 0.08, segs=6)

    # Clock tower
    tx, ty, tw = -0.40, 0.17, 0.28
    k.box("redbrick", tx, ty, 1.20, tw, tw, 1.42)
    for z in (0.84, 1.16, 1.46, 1.90):
        k.box("limestone", tx, ty, z, tw + 0.05, tw + 0.05, 0.035)
    for dx in (-tw / 2, tw / 2):
        for dy in (-tw / 2, tw / 2):
            k.box("limestone", tx + dx, ty + dy, 1.68, 0.045, 0.045, 0.44)
            k.cyl("limestone", tx + dx, ty + dy, 1.98, 0.034, 0.004, 0.15, segs=4)
    _sash(k, tx, ty - tw / 2, 0.93, 0.075, 0.12)
    _sash(k, tx, ty - tw / 2, 1.24, 0.075, 0.12)
    front = ty - tw / 2
    for ax, dx, dy in (("Y", 0, -1), ("X", 1, 0)):
        for m, r, o in (("brass", 0.125, 0.012), ("paper", 0.103, 0.022)):
            k.cyl(m, tx + dx * (tw / 2 + o), ty + dy * (tw / 2 + o), 1.68, r, r, 0.024, segs=12, axis=ax)
    for i in range(12):
        a = math.pi * i / 6
        f.box("coal", tx + 0.084 * math.cos(a), front - 0.036, 1.68 + 0.084 * math.sin(a), 0.010, 0.004, 0.010)
    f.beam("coal", (tx, front - 0.038, 1.68), (tx, front - 0.038, 1.755), 0.012)
    f.beam("coal", (tx, front - 0.038, 1.68), (tx - 0.05, front - 0.038, 1.66), 0.014)
    k.cyl("slate", tx, ty, 2.16, 0.215, 0.012, 0.50, segs=4, rot=(0, 0, math.pi / 4))
    f.cyl("brass", tx, ty, 2.47, 0.012, 0.004, 0.18, segs=5)
    f.ball("brass", tx, ty, 2.41, 0.022)

    # Train shed: glazed barrel with an open, fan-lit gable to the south
    sx, r, sz, y0, y1 = 0.46, 0.60, 0.74, 0.24, 1.00
    for x in (sx - r - 0.045, sx + r + 0.045):
        k.box("redbrick", x, (y0 + y1) / 2, (deck + sz) / 2 + 0.04, 0.10, y1 - y0, sz - deck + 0.10)
        k.box("redbrick", x, y0 + 0.02, 0.84, 0.14, 0.14, 0.70)
        k.box("limestone", x, y0 + 0.02, 1.20, 0.17, 0.17, 0.035)
        k.cyl("slate", x, y0 + 0.02, 1.31, 0.125, 0.01, 0.20, segs=4, rot=(0, 0, math.pi / 4))
    arc = [(p, sz + q * 0.98) for p, q in half_disc(sx, 0, r, 16)]
    out = lambda p, q: (sx + (p[0] - sx) * q, sz + (p[1] - sz) * q)
    for m, i, j in (("slate", 0, 3), ("glass", 3, 13), ("slate", 13, 16)):
        prism(k.bm(m), arc[i:j + 1] + [out(p, 1.05) for p in reversed(arc[i:j + 1])], y0, y1)
    for i in range(16):
        y = y0 + (y1 - y0) * i / 15
        ak.add_arch_ring((k if i in (0, 15) else f).bm(GREEN), sx, y, sz, r * 1.045, r * 1.03, 0.030 if i % 5 == 0 else 0.014, 0.030 if i % 5 == 0 else 0.012, segs=16)
    for j in range(3, 14):
        p = out(arc[j], 1.065)
        f.beam(GREEN, (p[0], y0, p[1]), (p[0], y1, p[1]), 0.014)
    k.box("cream", sx, (y0 + y1) / 2, sz + r + 0.05, 0.14, y1 - y0 - 0.06, 0.05)
    prism(k.bm("slate"), [(sx - 0.10, sz + r + 0.07), (sx + 0.10, sz + r + 0.07), (sx, sz + r + 0.13)], y0 + 0.01, y1)
    prism(k.bm("#4B4F4E"), [(sx - r, deck), (sx + r, deck)] + arc, y0 + 0.36, y0 + 0.40)
    prism(k.bm("glass"), [p for p in arc if p[1] > sz + 0.21], y0 + 0.02, y0 + 0.05)
    k.box(GREEN, sx, y0 + 0.01, sz + 0.215, r * 1.90, 0.04, 0.035)
    for i in range(-6, 7):
        x, main = i * 0.08, i % 3 == 0
        f.beam(GREEN, (sx + x, y0 + 0.005, sz + 0.22), (sx + x, y0 + 0.005, sz + 0.98 * math.sqrt(r * r - x * x)), 0.020 if main else 0.010)
    k.cyl("brass", sx, y0 - 0.02, sz + 0.40, 0.085, 0.085, 0.03, segs=12, axis="Y")
    k.cyl("paper", sx, y0 - 0.04, sz + 0.40, 0.065, 0.065, 0.02, segs=12, axis="Y")
    f.beam("coal", (sx, y0 - 0.055, sz + 0.40), (sx + 0.03, y0 - 0.055, sz + 0.44), 0.010)

    # Roads: out of the shed and round to the east, and the through line in from the west
    z, ex, bend = deck + 0.004, 0.40, 0.36
    ry, zz = 0.08 - bend, z + 0.024
    curve = [(ex, 0.55), (ex, 0.08)] + [(ex + bend * (1 - math.cos(math.pi * i / 12)), 0.08 - bend * math.sin(math.pi * i / 12)) for i in range(1, 7)] + [(1.44, ry)]
    _rails(k, curve, z)
    _rails(k, [(-1.44, ry), (0.76, ry)], z)
    _rails(k, [(-1.44, -0.09), (0.05, -0.09)], z)
    _rails(k, [(0.78, 0.55), (0.78, 0.02)], z)
    a = math.radians(52)
    k.place(_engine, 1.16, ry, zz)
    k.place(_tender, 0.79, ry, zz, face=-4)
    k.place(_carriage, ex + bend * (1 - math.cos(a)) - 0.02, 0.08 - bend * math.sin(a) + 0.03, zz, face=-42)
    k.place(_carriage, ex, 0.24, zz, face=270)
    k.place(_engine, -0.44, ry, zz, body=LAKE)
    k.place(_tender, -0.81, ry, zz, body=LAKE)
    k.place(_carriage, -1.12, ry, zz, body=GREEN)
    k.place(_engine, 0.78, 0.26, zz, face=270, body=OLIVE)
    for px, py, s, n, dr in ((1.38, ry, 0.30, 6, (-1.5, 0.25)), (-0.21, ry, 0.24, 5, (-1.6, 0.25)), (0.78, 0.03, 0.17, 4, (0.7, 0.2))):
        k.smoke(px, py, zz + 0.32, s=s, puffs=n, drift=dr, mat="steam")
    # Signal gantry across the throat
    for x in (0.12, 0.98):
        f.box("cream", x, -0.03, deck + 0.20, 0.024, 0.024, 0.40)
    f.box("cream", 0.55, -0.03, deck + 0.40, 0.90, 0.026, 0.035)
    for x, m, t in ((0.28, RED, 0.0), (0.55, RED, 0.6), (0.85, "weld", 0.0)):
        f.box("cream", x, -0.03, deck + 0.50, 0.018, 0.018, 0.20)
        f.box(m, x - 0.055 * math.cos(t), -0.045, deck + 0.575 - 0.055 * math.sin(t), 0.12, 0.012, 0.038, rot=(0, -t, 0))

    # The underground dives under the arches
    ux = 1.044
    ak.add_arch_ring(k.bm("limestone"), ux, -0.475, 0.23, 0.150, 0.150, 0.045, 0.08, segs=12)
    prism(k.bm("coal"), [(ux - 0.15, 0.0), (ux + 0.15, 0.0)] + half_disc(ux, 0.23, 0.15, 10), -0.470, -0.445)
    for d in (-0.20, 0.20):
        k.box("redbrick", ux + d, -0.70, 0.085, 0.05, 0.52, 0.17)
        k.box("limestone", ux + d, -0.70, 0.180, 0.07, 0.54, 0.025)
    _rails(k, [(ux, -0.45), (ux, -0.96)], 0.036)
    k.box(CREAM, ux - 0.02, -0.482, 0.452, 0.74, 0.03, 0.115)
    f.text("UNDERGROUND", ux - 0.02, -0.50, 0.452, size=0.088)
    k.place(_engine, ux, -0.62, 0.058, face=270, s=0.86, body=OLIVE)
    k.smoke(ux + 0.02, -0.80, 0.34, s=0.15, puffs=4, drift=(1.2, 0.3), mat="steam")

    # Cab rank, omnibus, travellers
    for x, y, d, b in ((-0.86, -0.72, 180, "coal"), (-0.36, -0.86, 180, "indigo"), (0.12, -0.86, 180, "coal")):
        f.hansom(x, y, 0.032, face=d, s=LONDON_S, body=b)
    f.omnibus(0.40, -0.99, 0.032, face=0, s=LONDON_S, body="moss")
    f.cart(-1.02, -0.98, 0.032, face=0, s=LONDON_S, load="crates")
    for x, y in ((-1.14, -0.56), (0.42, -0.62), (0.74, -0.62), (-0.66, -1.02), (0.02, -1.02)):
        _lamp(k, x, y)
    _crowd(k, 16, -1.12, 0.70, -0.60, -0.50)
    _crowd(k, 8, 0.30, 0.78, -0.86, -0.66)
    for x, y in ((-0.02, 0.02), (0.08, 0.06), (0.60, 0.04), (0.62, 0.14), (1.06, 0.06), (1.10, 0.14), (-0.14, 0.03), (-0.62, 0.08), (-0.74, 0.06), (-1.02, 0.08)):
        _folk(k, x, y, z=deck)
    k.finish()


def build_railworks_glass():
    """Build Chapter 2 Shutterglass Exchange and Chapter 4 Thames Underground Railworks; returns their collection."""
    coll = get_or_create_collection(COLL_RAIL_GLASS, clear=True)
    noink = get_or_create_collection("NoInk", clear=False)
    _shutterglass(coll, noink)
    _railworks(coll, noink)
    return coll


if __name__ == "__main__":
    build_railworks_glass()
