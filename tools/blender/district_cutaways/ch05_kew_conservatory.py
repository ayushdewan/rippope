"""District cutaway ch05: Kew Botanical Conservatory (trees and hierarchies).

An iron and glass building, sliced through its short axis so that the curved roof shows its section: low aisles, a
clerestory and the high nave of the Palm House.

  Z =  0.0  Palm House: banana grove, great palm in its box, white spiral stair and gallery, tree-fern grotto,
            cactus rockery, water-lily pool, orchid stand, a cycad on the move.
  Z = -3.4  Potting and science: herbarium, titan arum sitting for its portrait, seed drawers, Wardian cases for the
            ships, potting bench, microscopes, grafting bench, propagating frame.
  Z = -6.8  Still room and boiler house: root cellar, copper still with worm tub, quinine percolators, saddle boiler
            feeding the pipes of the house above, circulating pump, apothecary, perfume bottling, petal baskets.

Exposes `build_district_cutaway(coll)`.
"""

from __future__ import annotations

import math
import os
import sys

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bmesh
from mathutils import Matrix

import coords
import engraving_style as es
from victorian_kit import Kit
from district_cutaways import _arch_kit as ak

PI = math.pi

# Kit colours of this building. The two glasses are registered as translucent materials by `_register_glass`.
WHITE = "#EFE9DA"      # white-painted cast iron
GIRDER = "#4E6E5E"     # Kew green ironwork
GLASS = "#BFD5CB"
CLEAR = "#D3E1DB"
PALE = "#D8CFB9"       # pale floor tile
PINE = "#C2A06C"
POT = "#B4694A"
LEAF_DARK, LEAF, LEAF_FERN, LEAF_LIME, LEAF_GREY = "#48633F", "#5F7D47", "#6F9150", "#93A650", "#8A9C84"


def _register_glass() -> None:
    for hex_, alpha in ((GLASS, 0.34), (CLEAR, 0.26)):
        es.make_engraved_material(
            f"Kit_{hex_}", es.hex_to_linear_rgb(hex_), hatch_scale=18.0, roughness=0.40, specular_ior_level=0.45,
            alpha=alpha, hatch_strength=0.16, bump_strength=0.0,
        )


class _Garden(Kit):
    """`Kit` with the plants, pots and glassware of a botanic garden."""

    def _wheels(self, at, face, s, spots, r, mat="umber"):
        """As in `Kit`, but turned at full size and then scaled: the kit's gear has a smallest hub, which at the scale
        of the atlas would fill the whole wheel."""
        for f, l in spots:
            tmp = bmesh.new()
            ak.add_gear(tmp, 0, 0, 0, r, 0.055, teeth=0, spokes=10, axis="Y")
            bmesh.ops.transform(tmp, matrix=Matrix.Translation(at(f, l, r)) @ Matrix.Rotation(math.radians(face), 4, "Z") @ Matrix.Scale(s, 4), verts=tmp.verts)
            ak._merge_bm(self.bm(mat), tmp)

    # ---- leaves -------------------------------------------------------------------------------------------------
    def leaf(self, mat, p, az, elev, length, width, bend=1.2, n=6, teeth=0.0, fold=0.25, tilt=0.35, base=0.10):
        """One leaf: a folded ribbon that leaves `p` towards `az` (degrees), at `elev`, bending down by `bend` radians.

        `teeth` 0..1 cuts the edge into leaflets, `fold` hangs both halves below the rib, `tilt` turns the blade
        towards the viewer so that it does not vanish edge-on.
        """
        bm = self.bm(mat)
        a = math.radians(az)
        ca, sa = math.cos(a), math.sin(a)
        flip = 1.0 if ca >= 0 else -1.0
        px, py = -sa * flip, ca * flip
        ct, st = math.cos(tilt), math.sin(tilt)
        step = length / n
        x, y, z = p
        rows = []
        for i in range(n + 1):
            t = i / n
            e = elev - bend * t
            ce, se = math.cos(e), math.sin(e)
            w = width * max(0.03, math.sin(PI * min(1.0, base + (1 - base) * t) ** 0.8) ** 0.75) if i < n else width * 0.03
            fwd = 0.0
            if teeth > 0.0 and 0 < i < n:
                if i % 2:
                    fwd = step * 0.75
                else:
                    w *= 1.0 - teeth
            sx, sy, sz = x + ca * ce * fwd, y + sa * ce * fwd, z + se * fwd
            rows.append((
                bm.verts.new((sx + px * w * ct, sy + py * w * ct, sz + w * st - fold * w)),
                bm.verts.new((x, y, z)),
                bm.verts.new((sx - px * w * ct, sy - py * w * ct, sz - w * st - fold * w)),
            ))
            x, y, z = x + ca * ce * step, y + sa * ce * step, z + se * step
        for r0, r1 in zip(rows, rows[1:]):
            bm.faces.new((r0[0], r1[0], r1[1], r0[1]))
            bm.faces.new((r0[1], r1[1], r1[2], r0[2]))

    def rosette(self, mat, x, y, z, count, length, width, elev=0.9, bend=1.2, spread=0.25, **kw):
        """`count` leaves springing from one point, with a little irregularity."""
        r = self.rng
        a0 = r.uniform(0, 360)
        for i in range(count):
            self.leaf(mat, (x, y, z), a0 + 360.0 * i / count + r.uniform(-9, 9), elev + r.uniform(-spread, spread),
                      length * r.uniform(0.85, 1.1), width, bend=bend, **kw)

    def palm(self, x, y, z, h, fronds=12, length=1.1, width=0.17, r=0.10, lean=0.0, mat=LEAF, mat2=LEAF_DARK, trunk="tan", nuts=False, n=14):
        """Feather palm: a ringed trunk and arching, toothed fronds."""
        rings = max(4, int(h / 0.15))
        for i in range(rings):
            t = (i + 0.5) / rings
            rr = r * (1.15 - 0.45 * t) * (1.25 if i == 0 else 1.0)
            self.cyl(trunk, x + lean * t * t, y, z + h * t, rr * 0.92, rr * 1.10, h / rings * 0.98, segs=9)
        cx, cz = x + lean, z + h
        for i in range(fronds):
            az = 360.0 * i / fronds + self.rng.uniform(-8, 8)
            up = (1.05, 0.45)[i % 2] + self.rng.uniform(-0.1, 0.1)
            self.leaf((mat, mat2)[i % 2], (cx, y, cz), az, up, length * self.rng.uniform(0.9, 1.08), width, bend=1.75, n=n, teeth=0.62, fold=0.75, tilt=0.25)
        for i in range(4):
            self.leaf(LEAF_LIME, (cx, y, cz), 45 + 90 * i, 1.40, length * 0.62, width * 0.55, bend=0.45, n=8, teeth=0.5, fold=0.5)
        if nuts:
            for i in range(6):
                a = i * PI / 3
                self.ball("umber", cx + math.cos(a) * r * 1.3, y + math.sin(a) * r * 1.3, cz - 0.09, 0.062, detail=1)

    def fan_palm(self, x, y, z, h, leaves=9, r=0.26, mat=LEAF_FERN):
        """Fan palm: each leaf a pleated fan at the end of a stalk."""
        self.cyl("umber", x, y, z + h * 0.35, 0.075, 0.06, h * 0.7, segs=9)
        for i in range(leaves):
            a = 2 * PI * i / leaves + 0.3
            e = 0.35 + 0.75 * ((i * 5) % 4) / 3.0
            q = h * 0.62
            c = (x + math.cos(a) * q * math.cos(e), y + math.sin(a) * q * math.cos(e) * 0.7, z + h * 0.68 + q * math.sin(e))
            self.beam(mat, (x, y, z + h * 0.66), c, 0.018)
            bm = self.bm(mat)
            hub = bm.verts.new(c)
            tip = math.atan2(c[2] - z - h * 0.66, c[0] - x)
            rim = []
            for j in range(17):
                b = tip - 1.9 + 3.8 * j / 16
                rr = r * (1.0 if j % 2 else 0.72)
                rim.append(bm.verts.new((c[0] + math.cos(b) * rr, c[1] - 0.03 - (0.03 if j % 2 else 0.0), c[2] + math.sin(b) * rr)))
            for v0, v1 in zip(rim, rim[1:]):
                bm.faces.new((hub, v0, v1))

    def banana(self, x, y, z, h=0.95, leaves=7, length=1.05, fruit=True, side=1):
        self.lathe(LEAF_LIME, x, y, z, [(0.10, 0), (0.085, h * 0.4), (0.06, h)], segs=9)
        for i in range(leaves):
            az = 360.0 * i / leaves + self.rng.uniform(-14, 14)
            self.leaf((LEAF_FERN, LEAF, LEAF_LIME)[i % 3], (x, y, z + h - 0.03), az, self.rng.uniform(0.95, 1.35), length * self.rng.uniform(0.85, 1.1), 0.165, bend=1.55, n=9, teeth=0.16, fold=0.30, tilt=0.55, base=0.04)
        if fruit:
            fx = x + 0.24 * side
            self.tube(LEAF_LIME, [(x, y, z + h), (x + 0.14 * side, y - 0.08, z + h + 0.10), (fx, y - 0.12, z + h - 0.10), (fx, y - 0.12, z + h - 0.50)], 0.018, segs=6)
            for tier in range(3):
                self.lathe(("weld", "sulphur")[tier % 2], fx, y - 0.12, z + h - 0.24 - tier * 0.135, [(0.085, 0), (0.125, 0.07), (0.10, 0.15), (0.03, 0.17)], segs=7)
            self.lathe("plum", fx, y - 0.12, z + h - 0.62, [(0.004, 0), (0.048, 0.05), (0.02, 0.13)], segs=8)

    def tree_fern(self, x, y, z, h, length=0.8, count=9, mat=LEAF_FERN):
        for i in range(5):
            t = (i + 0.5) / 5
            self.cyl("umber", x, y, z + h * t, 0.12 - 0.03 * t, 0.10 - 0.03 * t, h / 5, segs=8)
        for i in range(count):
            self.leaf((mat, "#86A862")[i % 2], (x, y, z + h), 360.0 * i / count + self.rng.uniform(-6, 6), 0.95 - 0.35 * (i % 2), length * self.rng.uniform(0.9, 1.1), 0.21, bend=1.75, n=12, teeth=0.60, fold=0.45, tilt=0.55)
        for i in range(2):
            a = (0.6, 2.4)[i]
            top = (x + math.cos(a) * 0.14, y - 0.06, z + h + 0.34)
            pts = [(x, y, z + h)]
            for j in range(8):
                b = j * 0.8
                pts.append((top[0] + math.sin(b) * 0.075 * (1 - j / 9), top[1], top[2] + math.cos(b) * 0.075 * (1 - j / 9)))
            self.tube(LEAF_LIME, pts, 0.022, segs=6, joints=False)

    def cactus(self, x, y, z, r, h, ribs=9, mat="#6B8A5E", flower=None):
        """Ribbed column with a domed top."""
        bm = self.bm(mat)
        prof = [(r * 0.86, 0), (r, h * 0.35), (r * 0.96, h * 0.75), (r * 0.70, h * 0.92), (r * 0.25, h)]
        rings = []
        for rr, zz in prof:
            rings.append([bm.verts.new((x + math.cos(PI * i / ribs) * rr * (1.0 if i % 2 else 0.76), y + math.sin(PI * i / ribs) * rr * (1.0 if i % 2 else 0.76), z + zz)) for i in range(2 * ribs)])
        for lo, hi in zip(rings, rings[1:]):
            for i in range(2 * ribs):
                j = (i + 1) % (2 * ribs)
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bm.faces.new(rings[-1])
        if flower:
            for i in range(3):
                self.flower(flower, x + (i - 1) * r * 0.42, y - r * 0.45, z + h * (1.02 - 0.05 * abs(i - 1)), 0.055)

    def prickly_pear(self, x, y, z, s=1.0):
        for dx, dz, r, sq in ((0, 0.13, 0.13, 1.25), (-0.12, 0.34, 0.11, 1.2), (0.13, 0.33, 0.12, 1.2), (0.05, 0.52, 0.10, 1.2), (-0.20, 0.50, 0.08, 1.15), (0.24, 0.50, 0.08, 1.15)):
            self.ball("#7D9A62", x + dx * s, y, z + dz * s, r * s, sy=0.28, sz=sq, detail=2)
            if dz > 0.3:
                for j in (-1, 0, 1):
                    self.ball("madder", x + (dx + j * r * 0.55) * s, y, z + (dz + r * sq * (1.0 - 0.22 * abs(j))) * s, 0.022 * s, detail=1)

    def flower(self, mat, x, y, z, r, petals=5, heart="weld", up=0.25):
        """Open flower facing the viewer: a flat, softly lobed disc with a coloured heart."""
        bm = self.bm(mat)
        rim = []
        n = petals * 4
        for i in range(n):
            a = 2 * PI * i / n + 0.3
            rr = r * (1.0 if i % 4 in (1, 2) else 0.80)
            rim.append(bm.verts.new((x + math.cos(a) * rr, y + math.sin(a) * rr * up, z + math.sin(a) * rr)))
        bm.faces.new(rim)
        if heart:
            hb = self.bm(heart)
            hb.faces.new([hb.verts.new((x + math.cos(PI * i / 4) * r * 0.34, y - 0.012 + math.sin(PI * i / 4) * r * 0.34 * up, z + math.sin(PI * i / 4) * r * 0.34)) for i in range(8)])

    def orchid(self, x, y, z, bloom="rose", s=1.0, side=1):
        """Strap leaves and one arching spray of big blooms."""
        for az, e in ((10, 0.5), (170, 0.5), (250, 0.9)):
            self.leaf(LEAF, (x, y, z), az, e, 0.26 * s, 0.062 * s, bend=0.9, n=3, tilt=0.6)
        pts = [(x, y, z), (x + 0.03 * side * s, y - 0.02, z + 0.24 * s), (x + 0.13 * side * s, y - 0.05, z + 0.38 * s), (x + 0.28 * side * s, y - 0.07, z + 0.36 * s)]
        self.tube(LEAF_LIME, pts, 0.012 * s, segs=5, joints=False)
        for px, pz, r in ((0.05, 0.30, 0.085), (0.17, 0.42, 0.095), (0.31, 0.34, 0.090)):
            self.flower(bloom, x + px * side * s, y - 0.09, z + pz * s, r * s, heart="plum", petals=5)

    def hanging_basket(self, x, y, z_top, drop, bloom="rose"):
        z = z_top - drop
        for a in (0.2, 2.9):
            self.beam("iron", (x, y, z_top), (x + math.cos(a) * 0.20, y, z), 0.012)
        self.lathe("tan", x, y, z - 0.18, [(0.06, 0), (0.17, 0.07), (0.22, 0.18)], segs=10)
        for i in range(6):
            self.leaf((LEAF_FERN, LEAF)[i % 2], (x, y - 0.05, z), 180 + 36 * i, 0.55, 0.38, 0.075, bend=1.8, n=4, tilt=0.6)
        for dx, dz in ((-0.13, 0.05), (0.02, 0.14), (0.16, 0.04)):
            self.flower(bloom, x + dx, y - 0.15, z + dz, 0.095, heart="plum")

    def vine(self, pts, step=0.17, size=0.15, mat=LEAF, mat2=LEAF_FERN, flower=None, r=0.018):
        """Climber along `pts`: a stem with leaves on alternate sides and an occasional flower."""
        self.tube("umber", pts, r, segs=5, joints=False)
        rng, side, run = self.rng, 1, 0
        for a, b in zip(pts, pts[1:]):
            m = max(1, int(math.dist(a, b) / step))
            for i in range(m):
                t = (i + 0.5) / m
                p = [u + (v - u) * t for u, v in zip(a, b)]
                side, run = -side, run + 1
                if flower and run % 5 == 0:
                    self.flower(flower, p[0] + side * 0.06, p[1] - 0.08, p[2], 0.10)
                    continue
                L, drop = size * rng.uniform(0.9, 1.3), rng.uniform(-0.75, -0.1)
                ux, uz = side * math.cos(drop), math.sin(drop)
                bm = self.bm(mat if rng.random() < 0.6 else mat2)
                q = [(0, 0), (0.45, 0.42), (1.25, 0.0), (0.45, -0.42)]
                bm.faces.new([bm.verts.new((p[0] + (u * ux - v * uz) * L, p[1] - 0.03 - 0.03 * u, p[2] + (u * uz + v * ux) * L)) for u, v in q])

    def seedling(self, x, y, z, h=0.14, mat=LEAF_LIME):
        self.beam(LEAF, (x, y, z), (x, y, z + h * 0.7), 0.014)
        for az in (8, 172):
            self.leaf(mat, (x, y - 0.01, z + h * 0.5), az + self.rng.uniform(-15, 15), 0.75, h * 0.95, h * 0.30, bend=0.8, n=3, tilt=0.8)

    # ---- containers ---------------------------------------------------------------------------------------------
    def pot(self, x, y, z, r=0.10, h=0.17, mat=POT, soil=True):
        self.lathe(mat, x, y, z, [(r * 0.66, 0), (r * 0.90, h * 0.72), (r * 1.08, h * 0.72), (r * 1.10, h)], segs=12)
        if soil:
            self.cyl("walnut", x, y, z + h + 0.004, r * 0.92, r * 0.92, 0.01, segs=12)

    def bell_jar(self, x, y, z, r=0.16, h=0.32):
        self.lathe(CLEAR, x, y, z, [(r, 0), (r, h * 0.55), (r * 0.80, h * 0.82), (r * 0.35, h * 0.98), (0.02, h)], segs=14, smooth=True)
        self.ball(CLEAR, x, y, z + h + 0.03, 0.032, detail=1)

    def flacon(self, x, y, z, mat, h=0.16, r=0.035):
        self.lathe(mat, x, y, z, [(r, 0), (r, h * 0.55), (r * 0.35, h * 0.72), (r * 0.35, h * 0.90)], segs=8)
        self.ball("brass", x, y, z + h * 0.96, r * 0.42, detail=1)

    def basket(self, x, y, z, r=0.24, h=0.24, fill=("rose",), n=9, handle=True, petals=True):
        """Wicker basket heaped with petals or roots."""
        self.lathe("rope", x, y, z, [(r * 0.72, 0), (r * 0.98, h * 0.9), (r * 1.06, h * 0.9), (r * 1.06, h)], segs=14)
        for f in (0.25, 0.55):
            rr = r * (0.74 + 0.28 * f)
            self.cyl("tan", x, y, z + h * f, rr * 1.03, rr * 1.05, 0.02, segs=14)
        self.lathe(fill[0], x, y, z + h * 0.9, [(r * 0.96, 0), (r * 0.65, h * 0.38), (r * 0.15, h * 0.60)], segs=11)
        for i in range(n):
            a, q = i * 2.4, ((i + 0.5) / n) ** 0.5
            px, py, pz = x + math.cos(a) * r * q * 0.85, y + math.sin(a) * r * q * 0.85, z + h * (1.02 + 0.55 * (1 - q))
            if petals:
                if i % 3 == 0:
                    self.ball(fill[(i // 3 + 1) % len(fill)], px, py, pz, r * 0.34, sz=0.55, detail=2)
            else:
                self.ball(fill[(i + 1) % len(fill)], px, py, pz, r * 0.30, detail=1)
        if handle:
            pts = [(x + math.cos(PI * i / 8) * r, y, z + h + math.sin(PI * i / 8) * r * 0.95) for i in range(9)]
            self.tube("tan", pts, 0.016, segs=5, joints=False)

    def wardian(self, x, y, z, w=0.8, d=0.42, h=0.72, plants=5):
        """Glazed travelling case with a pitched glass roof and living plants inside."""
        base, eave = 0.22 * h / 0.72, 0.52 * h / 0.72
        self.box("oak", x, y, z + base / 2, w, d, base, bevel=0.01)
        self.box("walnut", x, y, z + base + 0.004, w * 0.9, d * 0.8, 0.012)
        for i in range(plants):
            px = x - w * 0.38 + w * 0.76 * i / max(1, plants - 1)
            (self.seedling if i % 2 else self._mini_palm)(px, y + 0.04 * (-1) ** i, z + base, h * 0.42)
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.box("oak", x + sx * w * 0.48, y + sy * d * 0.46, z + (base + eave) / 2, 0.035, 0.035, eave - base)
                self.beam("oak", (x + sx * w * 0.48, y + sy * d * 0.48, z + eave), (x + sx * w * 0.48, y, z + h), 0.032)
        for sy in (-1, 1):
            self.box("oak", x, y + sy * d * 0.47, z + eave, w, 0.032, 0.032)
            for f in (-0.25, 0.0, 0.25):
                self.beam("oak", (x + f * w, y + sy * d * 0.48, z + eave), (x + f * w, y, z + h), 0.018)
        self.box("oak", x, y, z + h, w * 1.02, 0.045, 0.035)
        bm = self.bm(CLEAR)
        for sy in (-1, 1):
            bm.faces.new([bm.verts.new(v) for v in ((x - w * 0.48, y + sy * d * 0.46, z + eave), (x + w * 0.48, y + sy * d * 0.46, z + eave), (x + w * 0.48, y, z + h), (x - w * 0.48, y, z + h))])
        bm.faces.new([bm.verts.new(v) for v in ((x - w * 0.48, y - d * 0.46, z + base), (x + w * 0.48, y - d * 0.46, z + base), (x + w * 0.48, y - d * 0.46, z + eave), (x - w * 0.48, y - d * 0.46, z + eave))])

    def _mini_palm(self, x, y, z, h):
        self.beam("umber", (x, y, z), (x, y, z + h * 0.45), 0.018)
        self.rosette(LEAF, x, y, z + h * 0.42, 6, h * 0.62, h * 0.13, elev=0.9, bend=1.6, n=6, teeth=0.4)

    # ---- people of the garden -----------------------------------------------------------------------------------
    def crinoline(self, x, y, z, coat, face=270, hat="bonnet", parasol=None, pose="stand"):
        """Lady visitor in a full crinoline, optionally under a parasol."""
        self.worker(x, y, z, face=face, pose=pose, coat=coat, skirt=True, hat=hat)
        self.lathe(coat, x, y, z + 0.01, [(0.36, 0), (0.34, 0.10), (0.25, 0.33), (0.12, 0.58)], segs=16)
        self.lathe("cream", x, y, z + 0.005, [(0.372, 0), (0.365, 0.045)], segs=16)
        if parasol:
            a = math.radians(face)
            px, py = x + math.cos(a) * 0.16 - math.sin(a) * 0.16, y + math.sin(a) * 0.16 + math.cos(a) * 0.16
            self.beam("umber", (px, py, z + 0.72), (px, py, z + 1.72), 0.016)
            self.lathe(parasol, px, py, z + 1.50, [(0.36, 0), (0.26, 0.10), (0.12, 0.18), (0.01, 0.23)], segs=10)

    def framed(self, x, y, z, w, h, ground="paper", bloom="rose", frame="walnut", leaf=LEAF):
        """Framed flower portrait on a back wall: one big bloom over two leaves."""
        self.box(frame, x, y, z, w, 0.035, h)
        self.box(ground, x, y - 0.02, z, w - 0.07, 0.012, h - 0.07)
        yy = y - 0.030
        bm = self.bm(leaf)
        for s in (-1, 1):
            bm.faces.new([bm.verts.new((x + dx * w * s, yy, z + dz * h)) for dx, dz in ((0.0, -0.36), (0.26, -0.28), (0.34, 0.02), (0.10, -0.08))])
        self.flower(bloom, x, yy, z + h * 0.10, min(w, h) * 0.30, heart="weld", up=0.05)

    def root(self, pts, r0, r1, mat="umber"):
        """Tapering root through `pts`."""
        bm, segs, rings = self.bm(mat), 7, []
        n = len(pts)
        for i, p in enumerate(pts):
            r = r0 + (r1 - r0) * i / (n - 1)
            a = pts[max(0, i - 1)]
            b = pts[min(n - 1, i + 1)]
            dx, dz = b[0] - a[0], b[2] - a[2]
            L = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / L, dx / L
            rings.append([bm.verts.new((p[0] + math.cos(2 * PI * j / segs) * r * nx, p[1] + math.sin(2 * PI * j / segs) * r, p[2] + math.cos(2 * PI * j / segs) * r * nz)) for j in range(segs)])
        for lo, hi in zip(rings, rings[1:]):
            for j in range(segs):
                bm.faces.new((lo[j], lo[(j + 1) % segs], hi[(j + 1) % segs], hi[j]))
        bm.faces.new(rings[-1])
        bm.faces.new(list(reversed(rings[0])))


def _quad(k, mat, pts):
    bm = k.bm(mat)
    bm.faces.new([bm.verts.new(p) for p in pts])


# ---------------------------------------------------------------------------------------------------------------------
# The building
# ---------------------------------------------------------------------------------------------------------------------
Y0, Y1 = -2.18, 2.34
# The app draws its moving lift cage over the shaft, so nothing may stand left of SHAFT_X in front of SHAFT_Y.
SHAFT_X, SHAFT_Y = -5.17, -0.62
NOTCH_X, NOTCH_Y = -5.10, -0.54   # the glasshouse steps back here to leave the lift clear


def _tile(k, mat, x, y, z, w, d, h) -> None:
    """Floor board or tile, cut back where it would run into the lift shaft."""
    x0, x1 = x - w / 2, x + w / 2
    if y - d / 2 < SHAFT_Y:
        x0 = max(x0, SHAFT_X)
    k.box(mat, (x0 + x1) / 2, y, z, x1 - x0, d, h)


def _roof_profile():
    """Section of the glasshouse, left eave to right eave, as (x, z)."""
    aisle = [(-2.9 - 2.72 * math.cos(PI / 2 * i / 7), 2.02 + 1.38 * math.sin(PI / 2 * i / 7)) for i in range(8)]
    nave = [(-2.9 * math.cos(PI / 2 * i / 9) ** 0.92, 3.72 + 1.20 * math.sin(PI / 2 * i / 9)) for i in range(9)]
    left = aisle + nave
    return left + [(0.0, 4.92)] + [(-x, z) for x, z in reversed(left)]


def _roof(k: _Garden) -> None:
    prof = _roof_profile()
    ys = (Y0, -1.05, 0.08, 1.21, Y1)
    # In front of NOTCH_Y the left aisle starts at NOTCH_X, clear of the lift
    n = next(i for i, (x, _) in enumerate(prof) if x > NOTCH_X)
    (xa, za), (xb, zb) = prof[n - 1], prof[n]
    notch = (NOTCH_X, za + (zb - za) * (NOTCH_X - xa) / (xb - xa))
    front, side = [notch] + prof[n:], prof[:n] + [notch]
    # Glass skin, one strip per bay
    for line, y0 in ((front, Y0), (side, NOTCH_Y)):
        for (x0, z0), (x1, z1) in zip(line, line[1:]):
            _quad(k, GLASS, [(x0, y0, z0), (x1, y0, z1), (x1, Y1, z1), (x0, Y1, z0)])
    for i, y in enumerate(ys):
        main = i in (0, 4)
        w = 0.13 if main else 0.075
        line = front if y < NOTCH_Y else prof
        for (x0, z0), (x1, z1) in zip(line, line[1:]):
            k.beam(WHITE, (x0, y, z0), (x1, y, z1), w, w)
    for (x0, z0), (x1, z1) in zip(side, side[1:]):
        k.beam(WHITE, (x0, NOTCH_Y, z0), (x1, NOTCH_Y, z1), 0.10, 0.10)
    k.box(WHITE, notch[0], (Y0 + NOTCH_Y) / 2, notch[1], 0.10, NOTCH_Y - Y0, 0.10)
    # Glazing bars run front to back, with heavier purlins at the eaves, clerestory and ridge
    for j, (x, z) in enumerate(prof):
        heavy = j in (0, 7, 8, 17, 26, 27, 34)
        y0 = NOTCH_Y if j < n else Y0
        k.box(WHITE, x, (y0 + Y1) / 2, z, 0.10 if heavy else 0.035, Y1 - y0, 0.10 if heavy else 0.035)
    # Ridge walk with cresting
    k.box(WHITE, 0, (Y0 + Y1) / 2, 4.97, 0.34, Y1 - Y0 + 0.05, 0.05)
    for i in range(8):
        y = Y0 + 0.1 + i * 0.61
        k.ball("brass", 0, y, 5.05, 0.05, detail=1)
    # Clerestory: small lights over the gallery
    for sx in (-1, 1):
        for i in range(12):
            k.box(WHITE, sx * 2.9, Y0 + 0.2 + i * 0.375, 3.56, 0.04, 0.035, 0.30)
    # Scroll brackets where the nave rib lands on its column
    for sx in (-1, 1):
        for y in (Y0, Y1 - 0.12):
            ak.add_arch_ring(k.bm(WHITE), sx * 2.52, y, 2.95, 0.30, 0.55, 0.05, 0.05, segs=8)
            ak.add_arch_ring(k.bm(WHITE), sx * 3.28, y, 2.62, 0.30, 0.55, 0.05, 0.05, segs=8)
    # Sunburst in the front arch, under the ridge
    ak.add_arch_ring(k.bm(WHITE), 0, Y0, 3.98, 0.62, 0.62, 0.05, 0.06, segs=14)
    for i in range(1, 8):
        a = PI * i / 8
        k.beam(WHITE, (math.cos(a) * 0.64, Y0, 3.98 + math.sin(a) * 0.64), (math.cos(a) * 2.55, Y0, 3.72 + 1.18 * math.sqrt(max(0.0, 1 - (math.cos(a) * 2.55 / 2.9) ** 2))), 0.035)
    k.box(WHITE, 0, Y0, 3.96, 1.34, 0.06, 0.05)
    k.cyl("brass", 0, Y0 - 0.03, 4.18, 0.13, 0.13, 0.05, segs=16, axis="Y")

    # Back gable: glass, mullions and transoms that stop at the roof
    def top(x):
        for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
            if x0 <= x <= x1 and x1 > x0:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return 2.0
    xs = [-5.6 + 11.2 * i / 18 for i in range(19)]
    bm = k.bm(GLASS)
    for x0, x1 in zip(xs, xs[1:]):
        bm.faces.new([bm.verts.new(v) for v in ((x0, 2.31, 0.55), (x1, 2.31, 0.55), (x1, 2.31, top(x1)), (x0, 2.31, top(x0)))])
    for i, x in enumerate(xs[1:-1]):
        t = 0.045 if (i + 1) % 3 else 0.09
        k.box(WHITE, x, 2.28, (0.55 + top(x)) / 2, t, t, top(x) - 0.55)
    for z, w in ((1.32, 0.045), (2.08, 0.07)):
        k.box(WHITE, 0, 2.27, z, 11.1, 0.04, w)
    for z in (2.90, 3.72):
        k.box(WHITE, 0, 2.27, z, 5.8, 0.04, 0.05)


def _shell(k: _Garden) -> None:
    # Foundation and slabs: green lattice girders on the cut face instead of stone
    k.box("crypt", 0, 0.10, -7.12, 12.1, 4.75, 0.20, bevel=0.03)
    for i, z in enumerate(coords.FLOOR_ZS):
        stone = "limestone" if i < 2 else "crypt"
        k.box(stone, 0.34, 0.10, z - 0.175, 11.02, 4.50, 0.35)
        k.box(stone, -5.51, 0.875, z - 0.175, 0.68, 2.95, 0.35)
        if i == 2:
            for j in range(19):
                k.box("limestone", -4.8785 + j * 0.583, -2.20, z - 0.17, 0.551, 0.12, 0.30, bevel=0.02)
            continue
        k.box(GIRDER, 0.38, -2.20, z - 0.03, 11.10, 0.14, 0.07)
        k.box(GIRDER, 0.38, -2.20, z - 0.34, 11.10, 0.14, 0.07)
        k.box("#3C5548", 0.365, -2.165, z - 0.185, 11.07, 0.05, 0.30)
        n, pitch = 23, 10.97 / 23
        for j in range(n + 1):
            x = -5.12 + pitch * j
            if i == 0 and abs(x) < 2.05:
                continue
            k.ball("brass", x, -2.275, z - 0.03, 0.022, detail=1)
            if j < n and not (i == 0 and abs(x + 0.24) < 2.15):
                x1 = x + pitch
                k.beam("#6F9480", (x, -2.22, z - 0.31), (x1, -2.22, z - 0.06), 0.045)
                k.beam("#6F9480", (x1, -2.22, z - 0.31), (x, -2.22, z - 0.06), 0.045)
        for x in (-4.8, -2.4, 0.0, 2.4, 4.8):
            k.box(GIRDER, x, 0.1, z - 0.42, 0.10, 4.3, 0.14)
    k.box("cream", 0, -2.235, -0.185, 4.0, 0.06, 0.24, bevel=0.01)
    k.text("ROYAL PALM HOUSE", 0, -2.272, -0.185, size=0.225, mat=GIRDER)

    k.box("crypt", -5.75, -1.25, -6.98, 1.2, 1.24, 0.36)  # the lift stands on this

    # Side walls. The left one begins behind the lift shaft.
    spans = {-1: ((0.88, 2.92),), 1: ((0.09, 4.52),)}
    k.cyl(WHITE, NOTCH_X, -2.12, 1.40, 0.055, 0.045, 2.80, segs=10)
    k.cyl(WHITE, NOTCH_X, -2.12, 0.08, 0.066, 0.066, 0.16, segs=10)
    k.cyl(WHITE, NOTCH_X, -2.12, 2.72, 0.045, 0.066, 0.12, segs=10)
    for sx in (-1, 1):
        for y, d in spans[sx]:
            k.box("limestone", sx * 5.62, y, 0.27, 0.36, d, 0.54)
            k.box("redbrick", sx * 5.62, y, -1.87, 0.40, d, 3.04)
            k.box("crypt", sx * 5.62, y, -5.27, 0.44, d, 3.04)
        for y in ((-0.48, 0.40, 1.35, 2.26) if sx < 0 else (-2.05, -0.95, 0.15, 1.20, 2.26)):
            k.cyl(WHITE, sx * 5.60, y, 1.28, 0.065, 0.055, 1.50, segs=10)
            k.cyl(WHITE, sx * 5.60, y, 1.98, 0.06, 0.11, 0.12, segs=10)
        if sx > 0:
            _quad(k, GLASS, [(5.62, Y0, 0.54), (5.62, Y1, 0.54), (5.62, Y1, 2.02), (5.62, Y0, 2.02)])
            for z in (1.02, 1.52):
                k.box(WHITE, 5.62, 0.1, z, 0.03, 4.4, 0.03)
        else:
            continue
        # Brick piers with cream string courses, then rubble
        for z in (-3.18, -2.55, -1.92, -1.29, -0.66):
            k.box("cream", sx * 5.62, -2.16, z, 0.46, 0.14, 0.12)
        for j in range(7):
            k.box("limestone", sx * (5.62 + 0.03 * (-1) ** j), -2.17, -6.58 + j * 0.44, 0.42 + 0.10 * (j % 2), 0.14, 0.36, bevel=0.05)
    # Back walls of the two lower floors
    k.box("cream", 0, 2.32, -1.87, 11.2, 0.22, 3.05)
    k.box("crypt", 0, 2.32, -5.27, 11.2, 0.22, 3.05)
    ak.add_elevator_shaft(k.coll, "Ch05_Kew", z_top=2.95)


# ---------------------------------------------------------------------------------------------------------------------
# Z = 0: the Palm House
# ---------------------------------------------------------------------------------------------------------------------
def _palm_house(k: _Garden) -> None:
    rng = k.rng
    # Tiled floor with the iron grating that lets the warm air up
    for ix in range(18):
        for iy in range(3):
            if (ix + iy) % 2 == 0:
                _tile(k, PALE, -5.1 + ix * 0.60, -1.80 + iy * 0.60, 0.006, 0.60, 0.60, 0.012)
    k.box("soot", 0, 0.14, 0.008, 10.8, 0.52, 0.016)
    for i in range(19):
        k.box("coal", -5.13 + i * 0.57, 0.14, 0.018, 0.25, 0.25, 0.012, rot=(0, 0, PI / 4))
    for y in (-0.13, 0.41):
        k.box("iron", 0, y, 0.024, 10.8, 0.04, 0.022)
    # Long planted bed along the back with a stone curb
    k.box("limestone", 0, 0.60, 0.10, 10.8, 0.09, 0.20, bevel=0.015)
    k.box("walnut", 0, 1.42, 0.08, 10.8, 1.56, 0.12)
    k.box("limestone", 0, 2.24, 0.27, 11.0, 0.20, 0.54)
    # Undergrowth
    for i in range(24):
        x = -5.15 + 10.3 * i / 23
        y = 1.85 if i % 2 else 0.86
        if y < 1.0 and (-1.8 < x < 2.1 or 2.9 < x < 4.5):
            y = 1.95
        m = (LEAF_FERN, LEAF_LIME, LEAF_DARK, "#7FA06A", LEAF)[i % 5]
        k.rosette(m, x, y, 0.13, 6, 0.50, (0.10, 0.075, 0.12)[i % 3], elev=1.05, bend=1.35, n=4, tilt=0.6)
        if i % 3 == 0:
            k.flower(("rose", "vermilion", "weld")[(i // 3) % 3], x + 0.05, y - 0.16, 0.50, 0.12)

    # Nave columns with climbers, brackets and the gallery along the back
    for x in (-2.9, 2.9):
        for y in (-2.06, 1.55):
            k.lathe(WHITE, x, y, 0.0, [(0.13, 0), (0.13, 0.12), (0.075, 0.22), (0.058, 1.9), (0.055, 3.25), (0.12, 3.42)], segs=12)
            k.cyl("brass", x, y, 2.04, 0.075, 0.075, 0.05, segs=12)
        k.vine([(x + 0.06, 1.46, 0.15), (x - 0.08, 1.44, 0.6), (x + 0.08, 1.44, 1.1), (x - 0.07, 1.44, 1.6), (x + 0.07, 1.44, 2.1), (x - 0.05, 1.44, 2.7), (x + 0.05, 1.44, 3.2)], step=0.16, size=0.15, flower="rose" if x < 0 else "vermilion")
    gz, gy = 2.14, 1.50
    k.box(WHITE, 0, 1.88, gz - 0.03, 5.8, 0.80, 0.06)
    for i in range(29):
        x = -2.8 + 0.2 * i
        if 1.35 < x < 1.95:
            continue
        if i % 2 == 0:
            k.box(WHITE, x, gy, gz + 0.24, 0.045, 0.03, 0.48)
    for x0, x1 in ((-2.85, 1.38), (1.98, 2.85)):
        k.box(WHITE, (x0 + x1) / 2, gy, gz + 0.49, x1 - x0, 0.055, 0.06)
        k.box(WHITE, (x0 + x1) / 2, gy, gz + 0.24, x1 - x0, 0.03, 0.04)
    for x in (-2.2, 0.15):
        k.vine([(x, gy - 0.04, gz + 0.05), (x + 0.10, gy - 0.06, gz - 0.25), (x + 0.02, gy - 0.06, gz - 0.60), (x + 0.08, gy - 0.06, gz - 0.95)], flower="rose")
    k.crinoline(0.35, 1.80, gz, "rose", face=250, parasol="cream")
    k.worker(-0.32, 1.80, gz, face=290, coat="charcoal", hat="topper")
    k.worker(2.35, 1.80, gz, face=240, pose="work", coat="indigo", hat="bowler", holds="paper")

    # 0  Banana grove, a gardener on the ladder cutting a hand of fruit
    k.banana(-4.35, 1.35, 0.13, h=1.15, length=1.15, side=1)
    k.banana(-3.30, 1.15, 0.13, h=1.30, length=1.20, side=1)
    k.banana(-3.85, 1.85, 0.13, h=0.95, length=0.95, fruit=False)
    k.ladder((-2.30, 0.80, 0.02), (-2.58, 1.12, 1.50), w=0.28, rungs=6)
    k.worker(-2.42, 0.84, 0.62, face=165, pose="reach", coat="linen", legs="umber", hat="cap", apron="indigo")

    # 1  The great palm in its painted box
    bx, by = -1.2, 1.12
    k.box(WHITE, bx, by, 0.36, 0.86, 0.86, 0.56, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(GIRDER, bx + sx * 0.43, by + sy * 0.43, 0.38, 0.09, 0.09, 0.70)
            k.ball("brass", bx + sx * 0.43, by + sy * 0.43, 0.77, 0.055, detail=1)
    for z in (0.14, 0.60):
        k.box(GIRDER, bx, by - 0.44, z, 0.80, 0.03, 0.05)
    k.beam(GIRDER, (bx - 0.38, by - 0.44, 0.16), (bx + 0.38, by - 0.44, 0.58), 0.035, 0.02)
    k.beam(GIRDER, (bx + 0.38, by - 0.44, 0.16), (bx - 0.38, by - 0.44, 0.58), 0.035, 0.02)
    k.box("walnut", bx, by, 0.645, 0.78, 0.78, 0.02)
    k.palm(bx, by, 0.62, 2.45, fronds=13, length=1.45, width=0.29, r=0.16, lean=0.08, nuts=True, n=14)
    k.box("brass", bx, by - 0.47, 0.38, 0.40, 0.02, 0.14)

    # 2  White iron spiral stair to the gallery
    sx, sy, sr, n = 1.2, 1.05, 0.62, 12
    k.cyl(WHITE, sx, sy, 1.42, 0.055, 0.055, 2.84, segs=12)
    k.ball("brass", sx, sy, 2.90, 0.085, detail=2)
    rail = []
    for i in range(n):
        a = math.radians(-155 + 235.0 * i / (n - 1) + 0)
        z = 0.14 + (gz - 0.14) * i / (n - 1)
        a0, a1 = a - 0.20, a + 0.20
        for dz0, dz1, m in ((-0.03, 0.03, WHITE),):
            bm = k.bm(m)
            lo = [bm.verts.new(v) for v in ((sx + math.cos(a) * 0.05, sy + math.sin(a) * 0.05, z + dz0), (sx + math.cos(a0) * sr, sy + math.sin(a0) * sr, z + dz0), (sx + math.cos(a1) * sr, sy + math.sin(a1) * sr, z + dz0))]
            hi = [bm.verts.new((v.co.x, v.co.y, z + dz1)) for v in lo]
            bm.faces.new(hi)
            bm.faces.new(list(reversed(lo)))
            for j in range(3):
                bm.faces.new((lo[j], lo[(j + 1) % 3], hi[(j + 1) % 3], hi[j]))
        p = (sx + math.cos(a) * sr, sy + math.sin(a) * sr, z)
        if i % 2 == 0:
            k.beam(WHITE, p, (p[0], p[1], z + 0.55), 0.034)
        rail.append((p[0], p[1], z + 0.56))
    k.tube(WHITE, rail, 0.034, segs=6, joints=False)
    k.crinoline(sx - 0.30, sy - 0.36, 0.72, "teal", face=20)
    k.worker(0.52, 0.32, 0.03, face=30, coat="moss", hat="topper")

    # 3  Tree-fern grotto with a trickle of water over the rocks
    for i in range(9):
        a = rng.uniform(0, PI)
        k.ball(("crypt", "limestone", "gravel")[i % 3], 3.75 + math.cos(a) * rng.uniform(0.2, 0.85), 1.45 + rng.uniform(-0.25, 0.3), 0.18 + rng.uniform(0, 0.42), rng.uniform(0.16, 0.27), sz=0.75, detail=1, smooth=False)
    k.box("crypt", 3.72, 1.62, 0.55, 0.55, 0.35, 0.90, bevel=0.06)
    k.box("#B9D2D6", 3.72, 1.42, 0.70, 0.30, 0.03, 0.56)
    k.box("#B9D2D6", 3.72, 1.22, 0.42, 0.38, 0.40, 0.03)
    k.box("#B9D2D6", 3.72, 1.02, 0.30, 0.34, 0.03, 0.26)
    k.lathe("limestone", 3.72, 0.98, 0.02, [(0.50, 0), (0.54, 0.16), (0.44, 0.16), (0.44, 0.10)], segs=14)
    k.cyl("water", 3.72, 0.98, 0.135, 0.44, 0.44, 0.02, segs=14)
    k.tree_fern(3.12, 1.35, 0.13, 1.20, length=0.80)
    k.tree_fern(4.52, 1.50, 0.13, 1.45, length=0.88)

    # 4  Cactus rockery
    cx, cy = 3.65, -0.95
    k.lathe("sandstone", cx, cy, 0.0, [(1.02, 0), (1.02, 0.14), (0.92, 0.16)], segs=9)
    k.lathe("gravel", cx, cy, 0.14, [(0.90, 0), (0.55, 0.12), (0.10, 0.16)], segs=9)
    k.cactus(cx + 0.02, cy + 0.25, 0.25, 0.15, 0.92, ribs=6)
    for s, z0 in ((-1, 0.60), (1, 0.74)):
        k.tube("#6B8A5E", [(cx + 0.02 + s * 0.10, cy + 0.25, z0), (cx + 0.02 + s * 0.30, cy + 0.25, z0 + 0.03), (cx + 0.02 + s * 0.32, cy + 0.25, z0 + 0.28)], 0.075, segs=8)
    k.cactus(cx - 0.52, cy - 0.18, 0.17, 0.23, 0.36, ribs=7, mat="#8AA872", flower="vermilion")
    k.prickly_pear(cx + 0.60, cy + 0.02, 0.18, s=1.05)
    k.rosette("#A3B8A6", cx + 0.12, cy - 0.46, 0.18, 9, 0.38, 0.075, elev=0.75, bend=0.15, spread=0.35, n=3, tilt=0.6)

    # 5  Water-lily pool
    px, py = 1.2, -0.98
    k.lathe("limestone", px, py, 0.0, [(1.02, 0), (1.02, 0.17), (1.07, 0.17), (1.07, 0.24), (0.90, 0.24), (0.90, 0.16)], segs=30)
    k.cyl("water", px, py, 0.185, 0.90, 0.90, 0.02, segs=30)
    for dx, dy, r in ((-0.44, 0.22, 0.34), (0.38, 0.38, 0.30), (0.44, -0.30, 0.36), (-0.34, -0.50, 0.28)):
        k.lathe(("#7FA35A", "#93B568")[dx > 0], px + dx, py + dy, 0.195, [(r * 0.95, 0), (r * 1.04, 0.07), (r * 0.95, 0.07), (r * 0.90, 0.02)], segs=18)
    for dx, dy, m, s in ((0.00, -0.05, "rose", 1.0), (-0.70, -0.12, "#F0D9D0", 0.75)):
        k.flower(m, px + dx, py + dy, 0.27, 0.24 * s, petals=7, heart=None, up=1.6)
        k.flower("#F6E6DC", px + dx, py + dy - 0.02, 0.31, 0.15 * s, petals=6, heart="weld", up=1.2)
    k.crinoline(2.42, -0.62, 0.012, "plum", face=200, parasol="rose")

    # 6  Orchid stand
    ox, oy = -1.25, -0.95
    for r, z in ((0.66, 0.24), (0.36, 0.60)):
        k.cyl(WHITE, ox, oy, z, r, r, 0.05, segs=18)
    k.lathe(WHITE, ox, oy, 0.0, [(0.30, 0), (0.26, 0.05), (0.06, 0.10), (0.05, 0.60)], segs=10)
    for a, r, z, m in ((205, 0.52, 0.265, "weld"), (262, 0.50, 0.265, "rose"), (328, 0.52, 0.265, "vermilion"), (200, 0.22, 0.625, "#F0D9D0"), (345, 0.22, 0.625, "plum")):
        x, y = ox + math.cos(math.radians(a)) * r, oy + math.sin(math.radians(a)) * r
        k.pot(x, y, z, r=0.095, h=0.13)
        k.orchid(x, y, z + 0.13, bloom=m, s=0.92, side=1 if a > 250 else -1)
    k.worker(-2.12, -0.60, 0.012, face=350, pose="work", coat="umber", hat="bowler", holds="paper")
    # Orchids in baskets on a wire across the nave
    k.beam("iron", (-2.9, -0.35, 2.85), (2.9, -0.35, 2.85), 0.014)
    for x, d, m in ((-2.30, 0.32, "rose"), (0.02, 0.45, "weld"), (2.32, 0.32, "vermilion")):
        k.hanging_basket(x, -0.35, 2.72, d, bloom=m)

    # 7  The old cycad on a trolley, two gardeners shifting it
    tx, ty = -3.62, -1.0
    k.box("timber", tx, ty, 0.20, 1.05, 0.62, 0.07)
    for dx in (-0.38, 0.38):
        for dy in (-0.27, 0.27):
            k.wheel("iron", tx + dx, ty + dy, 0.11, 0.11, t=0.05, spokes=5)
    k.lathe(POT, tx, ty, 0.24, [(0.24, 0), (0.32, 0.28), (0.35, 0.28), (0.35, 0.34)], segs=16)
    for i in range(6):
        k.cyl("umber", tx + 0.02 * i, ty, 0.60 + i * 0.055, 0.15 - 0.006 * i, 0.12 - 0.006 * i, 0.055, segs=8)
    k.rosette("#6E8F58", tx + 0.11, ty, 0.90, 11, 0.66, 0.135, elev=0.65, bend=0.95, spread=0.35, n=9, teeth=0.5, fold=0.35, tilt=0.6)
    k.ball("weld", tx + 0.11, ty, 0.97, 0.075, sz=1.6, detail=1, smooth=False)
    k.worker(tx - 1.02, ty - 0.02, 0.012, face=0, pose="push", coat="moss", legs="umber", apron="indigo")
    k.worker(tx + 1.02, ty + 0.05, 0.012, face=180, pose="push", coat="linen", legs="umber", hat="cap")
    # Watering, and a bench by the right-hand wall
    k.worker(4.92, -0.05, 0.012, face=220, coat="linen", legs="umber", hat="cap", apron="indigo", holds="bucket")


# ---------------------------------------------------------------------------------------------------------------------
# Z = -3.4: potting and science
# ---------------------------------------------------------------------------------------------------------------------
def _science(k: _Garden) -> None:
    Z = coords.Z1
    W = 2.21  # back wall face
    # Pine boards
    for i in range(7):
        _tile(k, (PINE, "#B7945F")[i % 2], 0, -1.80 + i * 0.62, Z + 0.004, 10.8, 0.62, 0.008)
    # Green tiled dado, then a wall crowded with flower portraits like the gallery of Miss North
    k.box("#94B09C", 0, W - 0.03, Z + 0.45, 11.0, 0.05, 0.90)
    k.box("walnut", 0, W - 0.05, Z + 0.93, 11.0, 0.08, 0.06)
    k.box("#E3D6B8", 0, W - 0.015, Z + 1.55, 11.0, 0.02, 1.20)
    blooms = ("rose", "vermilion", "weld", "plum", "madder", "slateblue")
    n = 0
    for x0, x1 in ((-5.3, -4.55), (-2.65, -1.20), (-0.35, 0.30), (2.45, 5.25)):
        m = max(1, round((x1 - x0) / 0.48))
        for c in range(m):
            x = x0 + (x1 - x0) * (c + 0.5) / m
            for z in (1.22, 1.70):
                k.framed(x, W - 0.04, Z + z, 0.42, 0.44, ground=("paper", "#BFD0C6", "#E0C98F", "#B4C6CC")[(n + c) % 4], bloom=blooms[n % 6], frame=("walnut", "brass", "mahogany")[n % 3], leaf=(LEAF, LEAF_DARK, LEAF_FERN)[n % 3])
                n += 1
    # Warm pipes from the boiler run along the skirting and climb to the house above
    for z in (0.12, 0.26):
        k.cyl(GIRDER, -0.2, W - 0.12, Z + z, 0.05, 0.05, 10.2, segs=10, axis="X")
    for x in (4.98, 5.18):
        k.cyl(GIRDER, x, 1.95, Z + 1.5, 0.065, 0.065, 3.0, segs=10)
        k.cyl("brass", x, 1.95, Z + 1.05, 0.085, 0.085, 0.06, segs=10)
    # Herbs drying on a line under the ceiling
    k.beam("rope", (-5.3, 0.55, Z + 2.62), (5.3, 0.55, Z + 2.62), 0.014)
    for i in range(19):
        x = -5.0 + i * 0.555
        if abs(x + 0.9) < 0.75 or abs(x + 3.62) < 1.0 or i % 2 or 0.5 < x < 2.4:
            continue
        m = (LEAF_GREY, LEAF, "plum", "weld", LEAF_FERN)[i % 5]
        for az, e in ((180, -1.0), (0, -1.0), (180, -1.35), (0, -1.35)):
            k.leaf(m, (x, 0.55 - 0.02 * (e < -1.2), Z + 2.58), az, e, 0.46, 0.075, bend=0.25, n=4, tilt=1.1)
    for x in (-2.45, 2.60):
        k.beam("iron", (x, -0.2, Z + 3.05), (x, -0.2, Z + 2.42), 0.018)
        k.lathe(GIRDER, x, -0.2, Z + 2.28, [(0.24, 0), (0.08, 0.13), (0.03, 0.17)], segs=14)
        k.ball("glow", x, -0.2, Z + 2.26, 0.075, detail=1)

    # 0  Herbarium: pigeonholes of folders and pressed sheets, a press on the table
    hx, hy = -3.62, 1.90
    k.box("mahogany", hx, hy + 0.12, Z + 0.98, 1.70, 0.34, 1.96)
    for r in range(4):
        for c in range(3):
            x, z = hx - 0.54 + c * 0.54, Z + 0.30 + r * 0.44
            k.box("walnut", x, hy - 0.052, z, 0.48, 0.02, 0.38)
            for j in range(3 if (r + c) % 3 else 2):
                k.box(("paper", "tan", "rose", "#B4C6CC")[(r + c * 2 + j) % 4], x, hy - 0.085, z - 0.13 + j * 0.095, 0.42, 0.06, 0.085)
    k.box("mahogany", hx, hy + 0.10, Z + 1.99, 1.84, 0.44, 0.07, bevel=0.01)
    k.sign("HERBARIUM", hx, hy - 0.10, Z + 1.90, 1.50, h=0.28, board="cream", ink="charcoal", size=0.21)
    k.bench(-3.55, 1.02, Z, w=1.45, d=0.55, h=0.60, mat="oak")
    for dx, m, b in ((-0.52, LEAF_DARK, "madder"), (-0.10, LEAF_FERN, "weld")):
        x = -3.55 + dx
        _quad(k, "paper", [(x - 0.19, 0.80, Z + 0.645), (x + 0.19, 0.80, Z + 0.645), (x + 0.19, 1.12, Z + 0.92), (x - 0.19, 1.12, Z + 0.92)])
        for sgn in (-1, 1):
            _quad(k, m, [(x, 0.83, Z + 0.69), (x + 0.12 * sgn, 0.87, Z + 0.73), (x + 0.15 * sgn, 0.95, Z + 0.80), (x + 0.02 * sgn, 0.93, Z + 0.78)])
        k.flower(b, x, 1.02, Z + 0.87, 0.075)
    k.box("umber", -3.02, 1.02, Z + 0.70, 0.36, 0.36, 0.05)
    for j in range(5):
        k.box(("paper", "linen")[j % 2], -3.02, 1.02, Z + 0.74 + j * 0.03, 0.32, 0.32, 0.026)
    k.box("umber", -3.02, 1.02, Z + 0.905, 0.36, 0.36, 0.05)
    for s in (-0.15, 0.15):
        k.cyl("brass", -3.02 + s, 0.92, Z + 0.84, 0.018, 0.018, 0.32, segs=8)
    k.box("iron", -3.02, 0.92, Z + 1.02, 0.34, 0.05, 0.04)
    k.worker(-4.62, 1.05, Z, face=5, pose="work", coat="teal", skirt=True, hat="none", apron="cream")

    # 1  Hero: the titan arum in flower, sitting for its portrait
    ax, ay = -0.72, 1.30
    k.lathe(POT, ax, ay, Z, [(0.36, 0), (0.47, 0.34), (0.52, 0.34), (0.52, 0.43)], segs=20)
    k.cyl("walnut", ax, ay, Z + 0.44, 0.47, 0.47, 0.02, segs=18)
    k.lathe(LEAF_LIME, ax, ay, Z + 0.42, [(0.14, 0), (0.12, 0.10), (0.13, 0.20)], segs=12)
    def front(a, h):
        """The spathe falls open towards the painter's side."""
        return max(0.0, math.cos(a + PI / 2 + 0.25)) ** 1.5 * min(1.0, h)

    for mat, off in ((LEAF_FERN, 0.0), ("#8A3650", -0.022)):
        bm, seg, rings = k.bm(mat), 24, []
        for r, h in ((0.13, 0.16), (0.24, 0.30), (0.33, 0.52), (0.44, 0.76), (0.62, 0.98), (0.74, 1.06)):
            ring = []
            for i in range(seg):
                a = 2 * PI * i / seg
                pl = 1.0 + (0.07 if i % 2 else -0.05) * min(1.0, h / 0.6)
                rr = max(0.05, r + off) * pl
                ring.append(bm.verts.new((ax + math.cos(a) * rr, ay + math.sin(a) * rr, Z + 0.42 + h * (1.0 - 0.52 * front(a, h)) + (0.012 if off else 0))))
            rings.append(ring)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    k.lathe("#D9C375", ax, ay, Z + 0.55, [(0.13, 0), (0.17, 0.35), (0.15, 0.80), (0.10, 1.20), (0.03, 1.46)], segs=12)
    k.tube("rope", [(ax - 0.50, ay - 0.35, Z + 0.72), (ax - 0.5, ay - 0.35, Z + 0.45)], 0.01, segs=4)
    # Easel, canvas and the lady who paints it
    ex, ey = -1.92, 0.62
    for dx, dy in ((-0.26, 0.0), (0.26, 0.10), (0.05, 0.42)):
        k.beam("oak", (ex + dx, ey + dy, Z), (ex + 0.02, ey + 0.14, Z + 1.42), 0.035)
    r = (math.radians(-10), 0, math.radians(-24))
    k.box("oak", ex, ey, Z + 0.62, 0.60, 0.09, 0.035, rot=(0, 0, r[2]))
    k.box("paper", ex + 0.01, ey + 0.02, Z + 0.95, 0.56, 0.03, 0.62, rot=r)
    k.box("#7A3047", ex + 0.0, ey - 0.02, Z + 0.88, 0.26, 0.02, 0.16, rot=r)
    k.box("#D9C375", ex + 0.0, ey - 0.02, Z + 1.03, 0.055, 0.03, 0.34, rot=r)
    k.box(LEAF_FERN, ex + 0.0, ey - 0.02, Z + 0.76, 0.09, 0.02, 0.10, rot=r)
    k.cyl("oak", -2.42, 0.18, Z + 0.21, 0.16, 0.16, 0.42, segs=10)
    k.worker(-2.44, 0.18, Z, face=48, pose="sit", coat="plum", skirt=False, legs="plum", hat="bonnet")
    k.lathe("plum", -2.40, 0.20, Z, [(0.30, 0), (0.24, 0.25), (0.15, 0.46)], segs=12)

    # 2  Seed drawers with counter, balance and packets
    dx0, dy0 = 1.35, 1.95
    k.box("oak", dx0, dy0 + 0.06, Z + 1.00, 2.05, 0.34, 2.00)
    for r in range(6):
        for c in range(7):
            x, z = dx0 - 0.87 + c * 0.29, Z + 0.17 + r * 0.29
            out = 0.13 if (r, c) in ((4, 1), (3, 5), (5, 4)) else 0.0
            k.box("tan" if (r + c) % 3 else PINE, x, dy0 - 0.12 - out, z, 0.27, 0.05 + 2 * out, 0.265)
            k.box("paper", x, dy0 - 0.150 - out * 2, z + 0.03, 0.17, 0.010, 0.10)
    k.sign("SEEDS", dx0, dy0 - 0.16, Z + 1.90, 1.00, h=0.28, board="cream", ink="charcoal", size=0.21)
    k.box("mahogany", 1.35, 1.12, Z + 0.32, 1.55, 0.42, 0.60, bevel=0.015)
    k.box("oak", 1.35, 1.12, Z + 0.64, 1.68, 0.52, 0.05, bevel=0.01)
    k.cyl("brass", 1.18, 1.08, Z + 0.87, 0.016, 0.022, 0.42, segs=8)
    k.beam("brass", (0.92, 1.08, Z + 1.05), (1.44, 1.08, Z + 1.08), 0.022)
    for x, z in ((0.92, 1.05), (1.44, 1.08)):
        for s in (-0.06, 0.06):
            k.beam("brass", (x, 1.08, Z + z), (x + s, 1.08, Z + z - 0.25), 0.006)
        k.lathe("brass", x, 1.08, Z + z - 0.28, [(0.04, 0), (0.095, 0.03)], segs=12)
    for i in range(7):
        k.box(("paper", "linen", "weld")[i % 3], 1.66 + 0.075 * i, 1.00 + 0.02 * (i % 2), Z + 0.735, 0.055, 0.03, 0.13, rot=(-0.15, 0, 0))
    k.heap("umber", 0.72, 1.05, Z + 0.665, r=0.11, h=0.07, n=8)
    k.worker(0.42, 1.52, Z, face=325, pose="reach", coat="umber", hat="none", apron="cream")
    k.worker(2.28, 1.30, Z, face=190, pose="work", coat="indigo", skirt=True, hat="none", apron="cream")

    # 3  Wardian cases going out to the ships
    k.crate(3.62, 1.55, Z, w=1.25, d=0.62, h=0.55, mat="oak")
    k.box("cream", 3.62, 1.262, Z + 0.71, 1.24, 0.02, 0.27)
    k.text("CALCUTTA", 3.62, 1.245, Z + 0.71, size=0.20, mat="charcoal")
    k.wardian(3.62, 1.52, Z + 0.56, w=1.15, d=0.52, h=0.95, plants=6)
    k.crate(4.58, 1.05, Z, w=0.62, d=0.5, h=0.42, mat=PINE)
    k.wardian(4.58, 1.05, Z + 0.43, w=0.62, d=0.42, h=0.62, plants=3)
    k.worker(2.86, 0.92, Z, face=35, pose="work", coat="madder", legs="umber", apron="tan", holds="hammer")
    k.beam("iron", (3.62, 1.40, Z + 3.05), (3.62, 1.40, Z + 2.55), 0.02)
    k.cyl("timber", 3.62, 1.40, Z + 1.98, 0.07, 0.07, 0.07, segs=12, axis="Y")
    k.beam("rope", (3.62, 1.40, Z + 2.6), (3.62, 1.40, Z + 2.0), 0.022)
    for s in (-0.5, 0.5):
        k.beam("rope", (3.62, 1.40, Z + 1.92), (3.62 + s, 1.50, Z + 1.35), 0.014)

    # 4  Potting bench: soil, crocks and stacked pots
    bx, by = 3.62, -0.98
    k.bench(bx, by, Z, w=1.70, d=0.60, h=0.55, mat="timber")
    k.heap("walnut", bx - 0.42, by + 0.02, Z + 0.58, r=0.32, h=0.24, n=16)
    for i, (dx, m) in enumerate(((0.02, 5), (0.26, 4), (0.52, 6))):
        for j in range(m):
            k.pot(bx + dx, by + 0.12, Z + 0.585 + j * 0.055, r=0.095, h=0.13, soil=False)
    for i in range(4):
        x = bx - 0.05 + i * 0.22
        k.pot(x, by - 0.17, Z + 0.585, r=0.075, h=0.12)
        k.seedling(x, by - 0.17, Z + 0.70, h=0.28, mat=(LEAF_LIME, LEAF_FERN)[i % 2])
    k.beam("iron", (bx - 0.35, by - 0.05, Z + 0.80), (bx - 0.18, by - 0.18, Z + 0.95), 0.03)
    k.worker(bx - 0.98, by + 0.22, Z, face=350, pose="work", coat="rose", skirt=True, hat="bonnet", apron="linen")
    # Barrow of leaf mould
    k.wheel("iron", 5.05, -1.30, Z + 0.15, 0.15, t=0.05, spokes=6)
    k.box("timber", 5.02, -0.85, Z + 0.36, 0.46, 0.66, 0.22, bevel=0.03)
    k.heap("walnut", 5.02, -0.85, Z + 0.46, r=0.27, h=0.18, n=10)

    # 5  Microscopes
    mx, my = 1.25, -0.98
    k.box("mahogany", mx, my, Z + 0.56, 1.45, 0.58, 0.06, bevel=0.012)
    for sx in (-0.62, 0.62):
        k.lathe("mahogany", mx + sx, my, Z, [(0.09, 0), (0.05, 0.10), (0.06, 0.30), (0.04, 0.54)], segs=10)
    for x, s in ((mx - 0.18, 1.25), (mx + 0.38, 0.85)):
        z = Z + 0.59
        for a in (200, 340, 90):
            k.beam("brass", (x, my, z + 0.04 * s), (x + 0.12 * s * math.cos(math.radians(a)), my + 0.12 * s * math.sin(math.radians(a)), z + 0.012), 0.035 * s, 0.02)
        k.beam("brass", (x, my, z), (x, my, z + 0.22 * s), 0.035 * s)
        k.box("iron", x + 0.05 * s, my, z + 0.13 * s, 0.17 * s, 0.12 * s, 0.02)
        k.beam("brass", (x + 0.05 * s, my, z + 0.17 * s), (x - 0.13 * s, my, z + 0.50 * s), 0.065 * s)
        k.beam("brass", (x - 0.12 * s, my, z + 0.48 * s), (x - 0.16 * s, my, z + 0.56 * s), 0.045 * s)
        k.cyl("brass", x - 0.03 * s, my, z + 0.33 * s, 0.05 * s, 0.05 * s, 0.10 * s, segs=10, axis="Y")
    k.ball(CLEAR, mx + 0.62, my + 0.05, Z + 0.80, 0.10, detail=2)
    k.cyl("brass", mx + 0.62, my + 0.05, Z + 0.65, 0.05, 0.03, 0.12, segs=10)
    for i in range(5):
        k.box(CLEAR if i % 2 else "paper", mx + 0.02 + i * 0.05, my - 0.20, Z + 0.60, 0.035, 0.12, 0.012)
    k.box("walnut", mx - 0.55, my - 0.05, Z + 0.67, 0.22, 0.26, 0.15)
    k.cyl("oak", mx - 0.80, my + 0.36, Z + 0.21, 0.15, 0.17, 0.42, segs=10)
    k.worker(mx - 0.80, my + 0.36, Z, face=335, pose="sit", coat="charcoal", hat="none")

    # 6  Grafting bench: a row of whips bound with bast
    gx, gy = -1.2, -0.98
    k.bench(gx, gy, Z, w=1.55, d=0.52, h=0.52, mat="oak")
    for i in range(4):
        x = gx - 0.58 + i * 0.32
        k.pot(x, gy + 0.06, Z + 0.555, r=0.10, h=0.14, mat=(POT, "#C58A5E")[i % 2])
        k.beam("umber", (x, gy + 0.06, Z + 0.67), (x + 0.015, gy + 0.06, Z + 1.02), 0.035)
        k.box("cream", x + 0.007, gy + 0.05, Z + 0.84, 0.075, 0.06, 0.10)
        for az in (5, 175, 270):
            k.leaf((LEAF_LIME, LEAF_FERN)[i % 2], (x + 0.015, gy + 0.06, Z + 0.99), az, 0.8, 0.20, 0.060, n=3, tilt=0.8)
    k.lathe("copper", gx + 0.70, gy - 0.10, Z + 0.62, [(0.06, 0), (0.07, 0.07), (0.075, 0.07)], segs=10)
    k.cyl("ember", gx + 0.70, gy - 0.10, Z + 0.59, 0.035, 0.035, 0.05, segs=8)
    for i in range(3):
        k.beam("iron", (gx - 0.45 + i * 0.12, gy - 0.20, Z + 0.57), (gx - 0.38 + i * 0.12, gy - 0.12, Z + 0.57), 0.02, 0.01)
    k.ball("rope", gx + 0.40, gy - 0.16, Z + 0.61, 0.06, detail=1)
    k.worker(gx + 0.42, gy + 0.50, Z, face=245, pose="work", coat="indigo", hat="cap", apron="tan")

    # 7  Propagating frame with cloches
    fx, fy = -3.62, -0.98
    k.box("redbrick", fx, fy, Z + 0.20, 1.80, 0.80, 0.40)
    k.box("cream", fx, fy, Z + 0.41, 1.86, 0.86, 0.05)
    k.box("walnut", fx, fy, Z + 0.435, 1.70, 0.70, 0.02)
    for i in (0, 2, 3, 5, 6, 8):
        k.seedling(fx - 0.76 + i * 0.19, fy - 0.10 + 0.20 * (i % 2), Z + 0.44, h=0.24, mat=(LEAF_LIME, LEAF_FERN)[i % 2])
    for i, m in ((1, "rose"), (4, "weld"), (7, "plum")):
        x = fx - 0.76 + i * 0.19
        k.seedling(x, fy - 0.02, Z + 0.44, h=0.26, mat=LEAF_FERN)
        k.flower(m, x, fy - 0.04, Z + 0.68, 0.085)
        k.bell_jar(x, fy, Z + 0.44, r=0.20, h=0.44)
    k.worker(fx - 1.22, fy + 0.10, Z, face=0, pose="work", coat="moss", legs="umber", apron="linen")
    k.lathe("copper", fx - 0.80, fy + 0.02, Z + 0.62, [(0.09, 0), (0.10, 0.16), (0.07, 0.19)], segs=10)
    k.beam("copper", (fx - 0.72, fy + 0.02, Z + 0.66), (fx - 0.52, fy, Z + 0.84), 0.022)


# ---------------------------------------------------------------------------------------------------------------------
# Z = -6.8: still room and boiler house
# ---------------------------------------------------------------------------------------------------------------------
def _still_room(k: _Garden) -> None:
    Z, rng = coords.Z2, k.rng
    W = 2.20
    # Flagstones
    for ix in range(12):
        for iy in range(6):
            _tile(k, ("#A59A86", "#978C79", "#B0A48E")[(ix * 5 + iy * 3) % 3], -4.95 + ix * 0.90 + (0.22 if iy % 2 else -0.05), -1.72 + iy * 0.70, Z + 0.008, 0.87, 0.67, 0.016)
    # Rubble wall, coursed so that no two stones overlap
    k.box("#A29378", 0, W - 0.01, Z + 1.10, 10.9, 0.02, 2.2)
    for r in range(6):
        x = -5.35 + 0.2 * (r % 2)
        while x < 5.2:
            w = rng.uniform(0.42, 0.75)
            if rng.random() < 0.42:
                k.box(("#8F836F", "#B5A78B", "#9D9079")[rng.randrange(3)], x + w / 2, W - 0.03, Z + 0.20 + r * 0.34, w - 0.08, 0.05, 0.26, bevel=0.02)
            x += w
    # 0  Root cellar; the roots of the trees outside have found the wall
    for pts, r0, r1 in (
        ([(-5.45, 2.12, 2.9), (-5.0, 2.05, 2.2), (-4.6, 2.0, 1.75), (-4.0, 1.98, 1.55), (-3.5, 1.96, 1.20), (-3.3, 1.95, 0.7)], 0.13, 0.03),
        ([(-4.6, 2.0, 1.75), (-4.5, 1.97, 1.3), (-4.75, 1.95, 0.9), (-4.65, 1.92, 0.5)], 0.075, 0.02),
        ([(-4.0, 1.98, 1.55), (-3.5, 1.95, 1.72), (-2.9, 1.95, 1.60), (-2.45, 1.95, 1.75)], 0.065, 0.015),
        ([(-3.3, 2.12, 2.9), (-3.45, 2.04, 2.2), (-3.0, 2.0, 1.85), (-2.7, 1.98, 1.35), (-2.75, 1.95, 1.0)], 0.10, 0.02),
        ([(-5.42, 1.6, 1.9), (-5.25, 1.55, 1.3), (-5.3, 1.5, 0.7)], 0.07, 0.02),
    ):
        k.root([(x, y, Z + z) for x, y, z in pts], r0, r1)
    for i, (m, m2) in enumerate((("madder", LEAF_LIME), ("cream", LEAF_FERN), ("weld", LEAF))):
        x = -4.28 + i * 0.66
        for s in (-0.32, 0.32):
            k.box("timber", x + s, 1.45, Z + 0.26, 0.05, 0.70, 0.52)
        k.box("timber", x, 1.12, Z + 0.17, 0.66, 0.05, 0.34)
        k.box("walnut", x, 1.48, Z + 0.20, 0.58, 0.64, 0.30)
        for j in range(8):
            px, py = x - 0.20 + 0.20 * (j % 3), 1.26 + 0.18 * (j // 3)
            pz = Z + 0.40 + 0.10 * (j // 3)
            k.ball(m, px, py, pz, 0.115, sz=1.1 if m != "weld" else 0.8, detail=2)
            if j in (0, 2, 4, 7):
                k.leaf(m2, (px, py, pz + 0.08), rng.choice((20, 160)), 1.2, 0.26, 0.06, n=3, tilt=0.8)
    k.basket(-3.05, 0.62, Z, r=0.22, h=0.22, fill=("madder", "clay"), n=8, petals=False)
    k.worker(-3.55, 0.50, Z, face=70, pose="work", coat="moss", legs="umber", hat="cap", apron="tan")

    # 1  Hero: the copper still on its furnace, swan neck down into the worm tub
    sx, sy = -1.45, 1.35
    k.box("redbrick", sx, sy, Z + 0.30, 1.30, 1.10, 0.60, bevel=0.015)
    for r in range(4):
        k.box("cream", sx, sy - 0.555, Z + 0.075 + r * 0.15, 1.30, 0.008, 0.010)
    k.box("limestone", sx, sy, Z + 0.62, 1.38, 1.18, 0.06, bevel=0.01)
    k.box("ember", sx - 0.05, sy - 0.565, Z + 0.24, 0.40, 0.03, 0.26)
    ak.add_arch_ring(k.bm("limestone"), sx - 0.05, sy - 0.57, Z + 0.35, 0.21, 0.16, 0.07, 0.06, segs=10)
    for i in range(4):
        k.box("iron", sx - 0.17 + i * 0.08, sy - 0.59, Z + 0.24, 0.018, 0.02, 0.26)
    k.lathe("copper", sx, sy, Z + 0.64, [(0.42, 0), (0.56, 0.12), (0.58, 0.34), (0.50, 0.56), (0.26, 0.68), (0.20, 0.74)], segs=26, smooth=True)
    k.lathe("copper", sx, sy, Z + 1.36, [(0.17, 0), (0.27, 0.10), (0.29, 0.22), (0.20, 0.38), (0.09, 0.48)], segs=20, smooth=True)
    for r, z in ((0.585, 0.94), (0.27, 1.34), (0.575, 0.77)):
        k.cyl("brass", sx, sy, Z + z, r, r, 0.045, segs=24)
    for i in range(12):
        a = i * PI / 6
        k.ball("brass", sx + math.cos(a) * 0.60, sy + math.sin(a) * 0.60, Z + 0.94, 0.02, detail=1)
    k.tube("copper", [(sx, sy, Z + 1.80), (sx + 0.10, sy, Z + 1.92), (sx + 0.32, sy - 0.02, Z + 1.95), (sx + 0.62, sy - 0.04, Z + 1.84), (sx + 0.95, sy - 0.06, Z + 1.56), (sx + 1.12, sy - 0.06, Z + 1.22)], 0.075, segs=10)
    k.gauge(sx - 0.30, sy - 0.55, Z + 1.16, r=0.085)
    wx, wy = sx + 1.42, sy - 0.05
    k.vat(wx, wy, Z, r=0.45, h=1.05, body="oak", fill="water")
    for i in range(3):
        k.tube("copper", [(wx + math.cos(a * PI / 6) * 0.30, wy + math.sin(a * PI / 6) * 0.30, Z + 1.10 + 0.04 * i + a * 0.003) for a in range(13)], 0.024, segs=6, joints=False)
    k.tube("copper", [(wx - 0.05, wy - 0.42, Z + 0.50), (wx - 0.05, wy - 0.60, Z + 0.46), (wx - 0.05, wy - 0.62, Z + 0.36)], 0.028, segs=7)
    k.carboy(wx - 0.05, wy - 0.68, Z, s=0.78, fill="weld", basket=False)
    k.worker(-2.32, 0.92, Z, face=25, pose="reach", coat="umber", hat="cap", apron="tan")

    # 2  Quinine: cinchona bark, percolators and the filter rack
    qx, qy = 1.62, 1.62
    for dx in (-0.78, 0.78):
        k.box("timber", qx + dx, qy, Z + 0.92, 0.07, 0.40, 1.84)
    for z in (0.44, 1.18, 1.80):
        k.box("timber", qx, qy, Z + z, 1.60, 0.42, 0.05)
    for i in range(4):
        x = qx - 0.57 + i * 0.38
        k.lathe(("copper", "cream", "copper", "glassgreen")[i], x, qy - 0.06, Z + 1.00, [(0.02, 0), (0.05, 0.10), (0.145, 0.50), (0.16, 0.50), (0.16, 0.55)], segs=14)
        k.cyl(("clay", "umber")[i % 2], x, qy - 0.06, Z + 1.553, 0.14, 0.14, 0.012, segs=14)
        k.beam("weld", (x, qy - 0.06, Z + 1.0), (x, qy - 0.06, Z + 0.78), 0.012)
        k.lathe(CLEAR, x, qy - 0.06, Z + 0.47, [(0.11, 0), (0.125, 0.12), (0.06, 0.24), (0.05, 0.32)], segs=12, smooth=True)
        k.cyl("weld", x, qy - 0.06, Z + 0.54, 0.105, 0.112, 0.12, segs=12)
    k.sign("QUININE", qx, qy - 0.235, Z + 1.95, 1.40, h=0.28, board="cream", ink="charcoal", size=0.21)
    for dx in (0.75, 1.10):
        k.sack(dx, 1.05, Z, s=1.15, mat="tan")
        for j in range(6):
            k.beam("mahogany", (dx + rng.uniform(-0.05, 0.05), 1.05, Z + 0.42), (dx + rng.uniform(-0.12, 0.12), 1.0, Z + 0.60), 0.035, 0.015)
    k.worker(2.18, 0.92, Z, face=130, pose="work", coat="charcoal", hat="none", apron="cream")

    # 3  Boiler house: saddle boiler in brick, firemouths, flow and return pipes to the house above
    bx, by = 3.98, 1.62
    k.box("redbrick", bx, by, Z + 0.62, 1.86, 0.90, 1.24, bevel=0.02)
    k.cyl("#6C7F85", bx, by, Z + 1.24, 0.60, 0.60, 1.72, segs=24, axis="X")
    for dx in (-0.80, -0.27, 0.27, 0.80):
        k.cyl("brass", bx + dx, by, Z + 1.24, 0.62, 0.62, 0.07, segs=24, axis="X")
    k.box("soot", bx, by - 0.47, Z + 0.52, 1.56, 0.05, 0.88)
    for dx in (-0.40, 0.40):
        k.box("ember", bx + dx, by - 0.50, Z + 0.48, 0.44, 0.03, 0.30)
        ak.add_arch_ring(k.bm("brass"), bx + dx, by - 0.51, Z + 0.62, 0.23, 0.17, 0.05, 0.05, segs=10)
        k.box("coal", bx + dx, by - 0.505, Z + 0.17, 0.46, 0.03, 0.14)
        for j in range(5):
            k.box("iron", bx + dx - 0.16 + j * 0.08, by - 0.52, Z + 0.48, 0.022, 0.02, 0.30)
    k.gauge(bx, by - 0.52, Z + 1.10, r=0.13)
    k.gauge(bx - 0.38, by - 0.52, Z + 1.10, r=0.08)
    k.lathe("brass", bx + 0.55, by, Z + 1.80, [(0.05, 0), (0.05, 0.10), (0.09, 0.14), (0.02, 0.24)], segs=10)
    for x, r in ((3.35, 0.10), (3.72, 0.07)):
        k.cyl(GIRDER, x, by - 0.05, Z + 2.40, r, r, 1.30, segs=12)
        k.cyl("brass", x, by - 0.05, Z + 1.88, r * 1.45, r * 1.45, 0.06, segs=12)
    k.tube(GIRDER, [(4.95, by - 0.1, Z + 0.35), (5.16, by - 0.1, Z + 0.35), (5.16, by - 0.1, Z + 3.05)], 0.08, segs=10)
    k.heap("coal", 4.92, 0.42, Z, r=0.42, h=0.36, n=30)
    k.worker(3.42, 0.52, Z, face=62, pose="push", coat="madder", legs="soot", hat="cap")
    k.beam("timber", (3.62, 0.82, Z + 0.82), (3.95, 1.02, Z + 0.40), 0.03)
    k.box("iron", 3.99, 1.04, Z + 0.36, 0.20, 0.18, 0.03, rot=(0.3, 0, 0.4))

    # 4  Circulating pump and valve header
    vx, vy = 3.60, -0.95
    k.box("limestone", vx, vy, Z + 0.07, 1.70, 0.66, 0.14, bevel=0.02)
    k.cyl(GIRDER, vx, vy + 0.12, Z + 0.55, 0.11, 0.11, 1.55, segs=14, axis="X")
    for dx in (-0.77, 0.77):
        k.cyl("iron", vx + dx, vy + 0.12, Z + 0.55, 0.17, 0.17, 0.06, segs=14, axis="X")
    for i, (dx, m) in enumerate(((-0.55, "vermilion"), (-0.15, "brass"), (0.25, "vermilion"))):
        k.cyl("brass", vx + dx, vy - 0.05, Z + 0.55, 0.05, 0.05, 0.28, segs=10, axis="Y")
        k.wheel(m, vx + dx, vy - 0.20, Z + 0.55, 0.16, t=0.035, spokes=5)
        k.cyl(GIRDER, vx + dx, vy + 0.12, Z + 0.30, 0.06, 0.06, 0.42, segs=10)
    k.cyl("iron", vx + 0.58, vy - 0.02, Z + 0.36, 0.13, 0.13, 0.40, segs=14)
    k.cyl("brass", vx + 0.58, vy - 0.02, Z + 0.66, 0.035, 0.035, 0.26, segs=8)
    k.wheel("iron", vx + 0.58, vy - 0.20, Z + 0.74, 0.21, t=0.05, spokes=6)
    k.worker(vx - 1.02, vy + 0.10, Z, face=0, pose="work", coat="indigo", legs="soot", hat="cap")
    k.lathe("brass", vx - 0.62, vy + 0.12, Z + 0.76, [(0.05, 0), (0.05, 0.05), (0.012, 0.12)], segs=8)

    # 5  Apothecary: mortar, balance and drug jars
    ax, ay = 1.22, -0.98
    k.box("mahogany", ax, ay, Z + 0.28, 1.50, 0.50, 0.54, bevel=0.015)
    for i in range(6):
        for j in range(2):
            k.box("tan", ax - 0.60 + i * 0.24, ay - 0.26, Z + 0.16 + j * 0.22, 0.20, 0.03, 0.17)
            k.ball("brass", ax - 0.60 + i * 0.24, ay - 0.285, Z + 0.16 + j * 0.22, 0.018, detail=1)
    k.box("limestone", ax, ay, Z + 0.57, 1.60, 0.58, 0.05, bevel=0.01)
    k.lathe("brass", ax - 0.42, ay - 0.04, Z + 0.595, [(0.08, 0), (0.07, 0.05), (0.13, 0.12), (0.17, 0.28), (0.14, 0.28), (0.10, 0.16)], segs=16)
    k.beam("brass", (ax - 0.44, ay - 0.04, Z + 0.75), (ax - 0.62, ay + 0.10, Z + 1.10), 0.04)
    for i, m in enumerate(("cream", "slateblue", "cream", "rose", "cream")):
        x = ax + 0.02 + i * 0.165
        k.lathe(m, x, ay + 0.12, Z + 0.595, [(0.055, 0), (0.07, 0.08), (0.065, 0.20), (0.04, 0.23), (0.055, 0.25), (0.02, 0.32)], segs=10)
        k.box("paper" if m != "cream" else "indigo", x, ay + 0.045, Z + 0.70, 0.075, 0.012, 0.05)
    k.box("oak", ax + 0.25, ay - 0.14, Z + 0.61, 0.34, 0.20, 0.03)
    for i in range(10):
        k.ball("cream", ax + 0.12 + (i % 5) * 0.06, ay - 0.18 + 0.07 * (i // 5), Z + 0.635, 0.018, detail=1)
    k.worker(ax - 0.98, ay + 0.24, Z, face=345, pose="work", coat="slateblue", hat="none", apron="cream")

    # 6  Perfume bottling
    px, py = -1.22, -0.98
    k.bench(px, py, Z, w=1.55, d=0.52, h=0.54, mat="oak")
    k.box("linen", px, py, Z + 0.582, 1.50, 0.50, 0.012)
    k.lathe("copper", px - 0.55, py + 0.05, Z + 0.59, [(0.13, 0), (0.14, 0.22), (0.06, 0.32), (0.07, 0.36)], segs=14)
    k.beam("copper", (px - 0.43, py + 0.02, Z + 0.68), (px - 0.30, py - 0.02, Z + 0.86), 0.022)
    cols = ("rose", "weld", "teal", "plum", "acid", "vermilion", "slateblue")
    for i in range(5):
        k.flacon(px - 0.16 + i * 0.19, py - 0.10 + 0.10 * (i % 2), Z + 0.588, cols[i], h=0.25 + 0.05 * (i % 2), r=0.065)
    k.crate(px + 0.02, py + 0.42, Z, w=0.5, d=0.3, h=0.30, mat=PINE)
    k.worker(px + 0.98, py + 0.10, Z, face=180, pose="work", coat="teal", skirt=True, hat="bonnet", apron="cream")

    # 7  Petals by the basket, and the enfleurage frames
    ex, ey = -3.72, -0.98
    k.basket(ex - 0.55, ey - 0.12, Z, r=0.30, h=0.26, fill=("rose", "#D79C93", "madder"), n=11)
    k.basket(ex + 0.12, ey - 0.32, Z, r=0.27, h=0.24, fill=("#8D77A3", "plum", "slateblue"), n=10)
    k.basket(ex + 0.05, ey + 0.38, Z, r=0.26, h=0.24, fill=("weld", "cream", "sulphur"), n=10)
    for j in range(4):
        k.box("oak", ex + 0.78, ey + 0.02, Z + 0.06 + j * 0.105, 0.52, 0.52, 0.05)
        k.box("cream", ex + 0.78, ey + 0.02, Z + 0.09 + j * 0.105, 0.46, 0.46, 0.02)
    for j in range(6):
        k.flower("rose" if j % 2 else "vermilion", ex + 0.64 + 0.15 * (j % 3), ey - 0.10 + 0.22 * (j // 3), Z + 0.44, 0.075, up=0.9)
    k.worker(ex - 1.12, ey + 0.32, Z, face=335, pose="work", coat="rose", skirt=True, hat="bonnet", apron="linen")

    # Shelf of drug jars between still and rack, onions and hot pipes overhead
    k.box("timber", 0.34, W - 0.12, Z + 1.36, 0.86, 0.20, 0.04)
    k.box("timber", 0.34, W - 0.12, Z + 1.74, 0.86, 0.20, 0.04)
    for r in (1.38, 1.76):
        for i in range(6):
            k.lathe(("cream", "slateblue", "glassgreen", "copper")[(i + int(r * 10)) % 4], 0.0 + i * 0.135, W - 0.13, Z + r, [(0.045, 0), (0.055, 0.12), (0.03, 0.17), (0.04, 0.19)], segs=8)
    for z in (2.62, 2.80):
        k.cyl(GIRDER, 1.4, 0.95, Z + z, 0.06, 0.06, 7.6, segs=10, axis="X")
    for x in (-2.0, 0.6, 2.9):
        k.box("iron", x, 0.95, Z + 2.85, 0.05, 0.16, 0.42)
    for x in (-4.1, -3.8, -2.6):
        k.beam("rope", (x, 0.75, Z + 3.0), (x, 0.75, Z + 2.02), 0.014)
        for j in range(7):
            a = j * 2.2
            k.ball(("clay", "cream", "clay")[j % 3], x + math.cos(a) * 0.055, 0.75 + math.sin(a) * 0.055, Z + 2.05 + j * 0.065, 0.055, detail=1)
    for x in (-0.1, 2.75):
        k.beam("iron", (x, -0.1, Z + 3.05), (x, -0.1, Z + 2.50), 0.016)
        k.lathe("iron", x, -0.1, Z + 2.22, [(0.07, 0), (0.09, 0.02), (0.09, 0.24), (0.03, 0.32)], segs=6)
        k.cyl("glow", x, -0.1, Z + 2.34, 0.095, 0.095, 0.17, segs=6)


# ---------------------------------------------------------------------------------------------------------------------
# The garden outside
# ---------------------------------------------------------------------------------------------------------------------
def _garden_outside(k: _Garden) -> None:
    k.street_and_earth(traffic=False)
    k.box("grass", 7.95, 0.75, 0.02, 1.95, 3.30, 0.10, bevel=0.02)
    k.box("sandstone", 7.50, -1.55, 0.02, 2.85, 1.25, 0.05)
    # A cedar whose roots run down through the section
    k.lathe("umber", 8.15, 1.35, 0.05, [(0.17, 0), (0.10, 0.25), (0.08, 1.3), (0.05, 1.9)], segs=9)
    for i, (z, r) in enumerate(((0.95, 0.95), (1.30, 0.80), (1.62, 0.62), (1.92, 0.42), (2.14, 0.24))):
        for j in range(7):
            k.leaf((LEAF_DARK, "#6A8558")[j % 2], (8.15, 1.35, z), j * 51 + i * 17, 0.30, r, 0.24, bend=0.45, n=6, teeth=0.35, fold=0.35, tilt=0.4)
    for pts, r0 in (
        ([(8.0, -2.29, -0.12), (7.85, -2.30, -0.7), (7.45, -2.30, -1.25), (7.55, -2.30, -1.75)], 0.09),
        ([(8.1, -2.29, -0.12), (8.25, -2.30, -0.65), (8.05, -2.30, -1.2), (8.2, -2.30, -1.9), (8.0, -2.30, -2.5)], 0.10),
        ([(7.85, -2.30, -0.7), (8.0, -2.30, -1.1), (7.75, -2.30, -1.7)], 0.05),
        ([(7.45, -2.30, -1.25), (7.05, -2.30, -1.45), (6.85, -2.30, -1.25)], 0.04),
    ):
        k.root(pts, r0, 0.015)
    # Clipped yew in a tub, bedding plants
    k.pot(7.05, 0.55, 0.06, r=0.22, h=0.28)
    for z, r in ((0.34, 0.26), (0.62, 0.20), (0.86, 0.14)):
        k.lathe(LEAF_DARK, 7.05, 0.55, z, [(r, 0), (r * 0.95, 0.07), (r * 0.25, 0.24)], segs=12)
    for i in range(6):
        k.rosette(LEAF_FERN, 7.20 + i * 0.32, -0.66, 0.06, 5, 0.22, 0.06, n=3)
        k.flower(("vermilion", "weld", "rose")[i % 3], 7.20 + i * 0.32, -0.74, 0.24, 0.105, up=0.6)
    # Nurseryman's cart loaded with palms for the ships, a lamp and visitors
    k.lamp(6.42, -1.75, 0.07, h=1.95)
    k.crinoline(6.50, 0.75, 0.07, "slateblue", face=250, parasol="weld")
    k.worker(6.48, 1.60, 0.07, face=280, pose="stride", coat="charcoal", hat="topper")
    k.handcart(7.85, -1.55, 0.05, face=180, load="none", man=True)
    for dx, h in ((-0.40, 0.40), (0.02, 0.55), (0.35, 0.36)):
        k.pot(7.78 + dx, -1.55, 0.40, r=0.12, h=0.17)
        k.rosette((LEAF, LEAF_FERN)[dx > 0], 7.78 + dx, -1.55, 0.56, 8, h * 1.1, 0.13, elev=1.05, bend=1.3, n=7, teeth=0.45, fold=0.4)


def build_district_cutaway(coll):
    """Build the Kew conservatory cutaway into `coll`."""
    _register_glass()
    parts = (("Shell", _shell, 5), ("Roof", _roof, 5), ("Palm", _palm_house, 1848), ("Science", _science, 1889), ("Still", _still_room, 1862), ("Garden", _garden_outside, 1840))
    for name, fn, seed in parts:
        k = _Garden(coll, f"Ch05_{name}", seed=seed)
        fn(k)
        k.finish()
    for obj in coll.objects:
        if obj.name.endswith((GLASS[1:], CLEAR[1:], CLEAR[1:] + "_s")):
            obj.visible_shadow = False
    return list(coll.objects)
