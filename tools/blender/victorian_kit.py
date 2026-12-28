"""Shared Victorian props for every plate: people, horses, vehicles, goods, line shafts, pipes, signs and smoke.

A `Kit` gathers geometry per material and turns it into one mesh per material on `finish()`, so a floor
crowded with hundreds of props still renders as a few dozen objects.

    k = Kit(coll, "B06")
    k.worker(-3.6, -0.4, Z, face=90, pose="work", coat="indigo", hat="cap")
    k.barrel(2.0, 1.6, Z)
    k.finish()

Units are those of the caller's scene. In the cutaways a person is 1.35 tall (the default) and a floor is 3.05
high. In the London atlas pass `s=LONDON_S` so that people stand about 0.17 tall beside the houses.
`face` is in degrees: 0 looks along +X (right), 90 along +Y (away), 180 left, 270 towards the viewer.
"""

from __future__ import annotations

import math
import random
from typing import Dict, Optional, Sequence, Tuple

import bpy
import bmesh
from mathutils import Matrix, Vector

import engraving_style as es
from district_cutaways import _arch_kit as ak

LONDON_S = 0.125
PERSON_H = 1.35

# Hand-tinted washes that the 19 stone, wood and metal presets of `engraving_style` do not cover.
WASHES: Dict[str, str] = {
    "indigo": "#3F5878", "madder": "#A0473A", "weld": "#D0A33F", "moss": "#5F7350", "plum": "#6D4A63",
    "teal": "#4F7F80", "rose": "#C38378", "cream": "#EADFC8", "linen": "#D9CBAE", "charcoal": "#3B3633",
    "soot": "#55504B", "coal": "#2B2725", "slateblue": "#66788A", "umber": "#6A4A33", "tan": "#A98458",
    "skin": "#DDB08D", "chestnut": "#7A4B2F", "bay": "#5A3A28", "dapple": "#A8A198", "paper": "#F0E7D2",
    "acid": "#A9B25A", "verdigris": "#6F9A87", "vermilion": "#C0503A", "sulphur": "#D9BF55", "copper": "#B5713F",
    "mahogany": "#7B3F2A", "oak": "#9A7547", "walnut": "#5E4330", "rope": "#BFA273", "earth": "#8B7355",
    "clay": "#A07850", "gravel": "#9C8F79", "smoke": "#D6CCB8", "darksmoke": "#A79C8A", "steam": "#F2EBDB",
    "grass": "#7E8A5C", "glassgreen": "#8FA98F", "ember": "#E08A3C",
}
_PRESETS = {
    "limestone": es.mat_limestone, "sandstone": es.mat_sandstone, "terracotta": es.mat_terracotta_brick,
    "redbrick": es.mat_red_brick, "slate": es.mat_slate_roof, "lead": es.mat_lead_dome,
    "copperroof": es.mat_verdigris_copper, "timber": es.mat_aged_timber, "brass": es.mat_burnished_brass,
    "iron": es.mat_wrought_iron, "glass": es.mat_engraved_glass, "sage": es.mat_botanical_sage,
    "water": es.mat_thames_water, "cobble": es.mat_cobblestone, "ochre": es.mat_furnace_ochre,
    "crimson": es.mat_crimson_sienna, "cloth": es.mat_parchment_cloth, "crypt": es.mat_deep_crypt_stone,
    "glow": es.mat_lantern_glow,
}


def wash(name: str):
    """Material by kit name: a preset (`"brass"`), a wash (`"indigo"`) or any `"#RRGGBB"`."""
    if name in _PRESETS:
        return _PRESETS[name]()
    if name in ("ember",):
        rgb = es.hex_to_linear_rgb(WASHES[name])
        return es.make_engraved_material("Kit_ember", rgb, hatch_scale=26.0, emission_rgb=rgb, emission_strength=1.5, hatch_strength=0.12)
    hex_str = WASHES.get(name, name)
    soft = name in ("smoke", "darksmoke", "steam", "paper", "skin")
    return es.make_engraved_material(
        f"Kit_{name}", es.hex_to_linear_rgb(hex_str), hatch_scale=18.0, roughness=0.92,
        hatch_strength=0.22 if soft else 0.40, watercolor_var=0.12 if soft else 0.18,
    )


class Kit:
    """Collects props per material. Call `finish()` once at the end."""

    def __init__(self, coll, prefix: str, seed: int = 1851):
        self.coll = coll
        self.prefix = prefix
        self.rng = random.Random(seed)
        self._bms: Dict[Tuple[str, bool], bmesh.types.BMesh] = {}
        self._text_i = 0

    def bm(self, mat: str, smooth: bool = False) -> bmesh.types.BMesh:
        """The mesh that collects everything made of `mat`; pass it to any `_arch_kit` function."""
        key = (mat, smooth)
        if key not in self._bms:
            self._bms[key] = bmesh.new()
        return self._bms[key]

    def finish(self) -> None:
        for (mat, smooth), bm in self._bms.items():
            if len(bm.verts) == 0:
                bm.free()
                continue
            ak.new_mesh_obj(f"{self.prefix}_{mat.strip('#')}{'_s' if smooth else ''}", bm, self.coll, wash(mat), smooth=smooth)
        self._bms = {}

    # ---- basic solids -------------------------------------------------------------------------------------------
    def box(self, mat, x, y, z, sx, sy, sz, bevel=0.0, rot=None) -> None:
        """Box centered on `(x, y, z)`; `rot` is an XYZ Euler in radians."""
        ak.add_box(self.bm(mat), x, y, z, sx, sy, sz, bevel=bevel, rot_euler=rot)

    def cyl(self, mat, x, y, z, r0, r1, h, segs=16, axis="Z", rot=None) -> None:
        """Cylinder or frustum centered on `(x, y, z)`."""
        ak.add_cylinder(self.bm(mat), x, y, z, r0, r1, h, segs=segs, axis=axis, rot_euler=rot)

    def beam(self, mat, p0, p1, w, d=None) -> None:
        ak.add_beam(self.bm(mat), p0, p1, w, d)

    def ball(self, mat, x, y, z, r, sx=1.0, sy=1.0, sz=1.0, detail=2, smooth=True) -> None:
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=detail, radius=r)
        bmesh.ops.transform(tmp, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=tmp.verts)
        ak._merge_bm(self.bm(mat, smooth), tmp)

    def tube(self, mat, pts: Sequence[Tuple[float, float, float]], r: float, segs: int = 8, joints: bool = True) -> None:
        """Round pipe, rope or cable through `pts`."""
        for a, b in zip(pts, pts[1:]):
            va, vb = Vector(a), Vector(b)
            d = vb - va
            if d.length < 1e-5:
                continue
            tmp = bmesh.new()
            bmesh.ops.create_cone(tmp, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=d.length)
            m = Matrix.Translation((va + vb) * 0.5) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
            ak._merge_bm(self.bm(mat), tmp)
        if joints:
            for p in pts[1:-1]:
                self.ball(mat, *p, r * 1.12, detail=1, smooth=False)

    def lathe(self, mat, x, y, z, profile: Sequence[Tuple[float, float]], segs=20, smooth=False) -> None:
        """Turned solid from `(radius, height)` pairs: retorts, bells, vases, bottle kilns, carboys."""
        bm = self.bm(mat, smooth)
        rings = []
        for r, h in profile:
            rings.append([bm.verts.new((x + math.cos(2 * math.pi * i / segs) * max(r, 1e-3), y + math.sin(2 * math.pi * i / segs) * max(r, 1e-3), z + h)) for i in range(segs)])
        for lo, hi in zip(rings, rings[1:]):
            for i in range(segs):
                j = (i + 1) % segs
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    def sheet(self, mat, p00, p10, p11, p01, sag=0.0, nx=8, nz=4, ripple=0.0, waves=3.0) -> None:
        """Cloth or paper hung between four corners, optionally sagging (down) and rippling (along Y)."""
        bm = self.bm(mat)
        A, B, C, D = (Vector(p) for p in (p00, p10, p11, p01))
        grid = []
        for j in range(nz + 1):
            v = j / nz
            row = []
            for i in range(nx + 1):
                u = i / nx
                p = (A * (1 - u) + B * u) * (1 - v) + (D * (1 - u) + C * u) * v
                p.z -= sag * 4 * u * (1 - u)
                p.y += ripple * math.sin(u * waves * 2 * math.pi)
                row.append(bm.verts.new(p))
            grid.append(row)
        for j in range(nz):
            for i in range(nx):
                bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))

    def gear(self, mat, x, y, z, r, t=0.08, teeth=18, spokes=6, axis="Y", phase=0.0) -> None:
        ak.add_gear(self.bm(mat), x, y, z, r, t, teeth=teeth, spokes=spokes, axis=axis, phase=phase)

    def wheel(self, mat, x, y, z, r, t=0.05, spokes=10, axis="Y") -> None:
        """Spoked cart wheel, handwheel or pulley without teeth."""
        ak.add_gear(self.bm(mat), x, y, z, r, t, teeth=0, spokes=spokes, axis=axis)

    def text(self, string: str, x, y, z, size=0.3, mat="charcoal", face=270.0, depth=0.012, align="CENTER", flat=False) -> None:
        """Raised serif lettering. By default it stands upright and reads from the front of a plate."""
        curve = bpy.data.curves.new(f"{self.prefix}_txt{self._text_i}", "FONT")
        curve.body, curve.size, curve.extrude = string, size, depth
        curve.align_x, curve.align_y = align, "CENTER"
        curve.resolution_u = 2
        tmp_obj = bpy.data.objects.new("tmp_txt", curve)
        bpy.context.scene.collection.objects.link(tmp_obj)
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(tmp_obj.evaluated_get(dg))
        bpy.data.objects.remove(tmp_obj, do_unlink=True)
        bpy.data.curves.remove(curve)
        rot = Matrix.Identity(4) if flat else Matrix.Rotation(math.radians(90), 4, "X")
        mesh.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(face - 270.0), 4, "Z") @ rot)
        mesh.materials.clear()
        obj = bpy.data.objects.new(f"{self.prefix}_txt{self._text_i}", mesh)
        mesh.materials.append(wash(mat))
        self.coll.objects.link(obj)
        self._text_i += 1

    def sign(self, string, x, y, z, w, h=0.34, board="umber", ink="cream", size=None, t=0.05) -> None:
        """Painted fascia board with raised lettering, facing the viewer. `size` defaults to what fits."""
        fit = min(h * 0.72, w / max(1, len(string)) * 1.45)
        self.box(board, x, y, z, w, t, h, bevel=0.01)
        for dz in (-1, 1):
            self.box("brass", x, y - t * 0.5, z + dz * (h * 0.5 - 0.015), w, 0.02, 0.022)
        self.text(string, x, y - t * 0.5 - 0.012, z, size=size or fit, mat=ink)

    # ---- people and animals -------------------------------------------------------------------------------------
    def _place(self, x, y, z, face, s):
        a = math.radians(face)
        ca, sa = math.cos(a), math.sin(a)
        return lambda f, l, u: (x + (f * ca - l * sa) * s, y + (f * sa + l * ca) * s, z + u * s)

    def worker(self, x, y, z, face=270.0, pose="stand", coat="indigo", legs="charcoal", hat="cap", apron: Optional[str] = None, skirt=False, s=1.0, holds: Optional[str] = None) -> None:
        """A person 1.35 tall with feet at `z`.

        pose: stand | work (both hands forward) | reach (hands up) | carry (a load on the shoulder) | push (leaning)
              | sit (on something 0.42 high) | stride
        hat: cap | topper | bowler | bonnet | none.  apron: a material.  skirt: a long dress in `coat`.
        holds: hammer | paper | bucket | broom, in the leading hand.
        """
        at = self._place(x, y, z, face, s)
        lean = {"push": 0.20, "work": 0.07, "stride": 0.05}.get(pose, 0.0)
        hip = 0.60 if pose != "sit" else 0.46
        sh = hip + 0.42
        if skirt:
            c = at(0, 0, hip * 0.5)
            self.cyl(coat, *c, 0.225 * s, 0.10 * s, hip * s, segs=10)
        elif pose == "sit":
            for l in (-0.07, 0.07):
                self.beam(legs, at(0.0, l, hip), at(0.30, l, hip - 0.02), 0.095 * s)
                self.beam(legs, at(0.30, l, hip - 0.02), at(0.30, l, 0.03), 0.080 * s)
        else:
            st = 0.17 if pose in ("stride", "push") else 0.03
            for l, f in ((-0.07, st), (0.07, -st)):
                self.beam(legs, at(0, l, hip), at(f, l, 0.05), 0.095 * s)
                self.beam("coal", at(f - 0.05, l, 0.03), at(f + 0.11, l, 0.03), 0.07 * s, 0.06 * s)
        self.beam(coat, at(0, 0, hip - 0.04), at(lean, 0, sh), 0.20 * s, 0.27 * s)
        if not skirt:
            self.beam(coat, at(0, 0, hip - 0.18), at(0, 0, hip + 0.02), 0.19 * s, 0.25 * s)
        if apron:
            self.beam(apron, at(0.10, 0, hip - 0.26), at(0.10 + lean, 0, sh - 0.08), 0.035 * s, 0.21 * s)
        # Arms from shoulder to elbow to hand
        hands = {
            "stand": ((0.06, 0.20, sh - 0.38), (0.06, -0.20, sh - 0.38)),
            "work": ((0.36, 0.13, sh - 0.16), (0.36, -0.13, sh - 0.20)),
            "reach": ((0.24, 0.14, sh + 0.34), (0.24, -0.14, sh + 0.34)),
            "carry": ((0.10, 0.20, sh + 0.16), (0.16, -0.18, sh - 0.24)),
            "push": ((0.52, 0.13, sh - 0.10), (0.52, -0.13, sh - 0.10)),
            "sit": ((0.32, 0.11, sh - 0.22), (0.32, -0.11, sh - 0.22)),
            "stride": ((0.20, 0.18, sh - 0.30), (-0.14, -0.18, sh - 0.32)),
        }[pose]
        for hand, side in zip(hands, (1, -1)):
            top = (lean, side * 0.155, sh - 0.04)
            elbow = ((top[0] + hand[0]) * 0.5 - 0.03, side * 0.20, (top[2] + hand[2]) * 0.5 - 0.05)
            self.beam(coat, at(*top), at(*elbow), 0.075 * s)
            self.beam(coat, at(*elbow), at(*hand), 0.065 * s)
            self.ball("skin", *at(*hand), 0.042 * s, detail=1)
        # Head, hair and hat
        hf, hz = lean * 1.25, sh + 0.17
        self.beam("skin", at(lean, 0, sh - 0.02), at(hf, 0, hz - 0.05), 0.075 * s)
        self.ball("skin", *at(hf, 0, hz), 0.098 * s, sz=1.12)
        self.ball("umber", *at(hf - 0.028, 0, hz + 0.022), 0.096 * s, sz=1.05)
        if hat == "cap":
            self.cyl("soot", *at(hf, 0, hz + 0.085), 0.112 * s, 0.098 * s, 0.06 * s, segs=12)
            self.beam("soot", at(hf + 0.07, 0, hz + 0.062), at(hf + 0.16, 0, hz + 0.05), 0.13 * s, 0.022 * s)
        elif hat == "topper":
            self.cyl("coal", *at(hf, 0, hz + 0.075), 0.155 * s, 0.155 * s, 0.02 * s, segs=14)
            self.cyl("coal", *at(hf, 0, hz + 0.19), 0.092 * s, 0.102 * s, 0.22 * s, segs=14)
        elif hat == "bowler":
            self.cyl("coal", *at(hf, 0, hz + 0.075), 0.145 * s, 0.145 * s, 0.02 * s, segs=14)
            self.ball("coal", *at(hf, 0, hz + 0.09), 0.100 * s)
        elif hat == "bonnet":
            self.ball("cream", *at(hf - 0.03, 0, hz + 0.03), 0.122 * s)
            self.cyl("cream", *at(hf + 0.01, 0, hz + 0.03), 0.135 * s, 0.135 * s, 0.03 * s, segs=12, rot=(0, math.radians(75), math.radians(face)))
        if pose == "carry":
            self.ball("rope", *at(-0.02, 0.10, sh + 0.24), 0.19 * s, sx=1.5, sz=0.75, detail=1)
        h0 = hands[0]
        if holds == "hammer":
            self.beam("timber", at(*h0), at(h0[0] + 0.10, h0[1], h0[2] + 0.34), 0.03 * s)
            self.beam("iron", at(h0[0] + 0.02, h0[1], h0[2] + 0.34), at(h0[0] + 0.20, h0[1], h0[2] + 0.34), 0.08 * s)
        elif holds == "paper":
            self.beam("paper", at(h0[0], -0.12, h0[2] + 0.06), at(h0[0], 0.12, h0[2] + 0.06), 0.012 * s, 0.26 * s)
        elif holds == "bucket":
            self.bucket(*at(h0[0], h0[1], h0[2] - 0.28), s=s)
        elif holds == "broom":
            self.beam("timber", at(h0[0], h0[1], sh + 0.10), at(h0[0] + 0.22, h0[1], 0.08), 0.028 * s)
            self.beam("rope", at(h0[0] + 0.18, h0[1] - 0.09, 0.05), at(h0[0] + 0.18, h0[1] + 0.09, 0.05), 0.09 * s)

    def horse(self, x, y, z, face=0.0, s=1.0, mat="bay") -> None:
        """Draught horse about 1.45 tall at the shoulder's scale, with collar and blinkers."""
        at = self._place(x, y, z, face, s)
        c = at(0, 0, 0.88)
        self.ball(mat, *c, 0.27 * s, sx=1.0, detail=2)
        self.beam(mat, at(-0.42, 0, 0.90), at(0.42, 0, 0.90), 0.40 * s, 0.36 * s)
        self.ball(mat, *at(-0.44, 0, 0.92), 0.235 * s)
        self.ball(mat, *at(0.42, 0, 0.90), 0.225 * s)
        for f, l, k in ((-0.46, 0.11, -0.06), (-0.40, -0.11, 0.08), (0.42, 0.11, 0.10), (0.38, -0.11, -0.08)):
            self.beam(mat, at(f, l, 0.80), at(f + k * 0.4, l, 0.42), 0.12 * s)
            self.beam(mat, at(f + k * 0.4, l, 0.42), at(f + k, l, 0.08), 0.075 * s)
            self.cyl("coal", *at(f + k, l, 0.04), 0.075 * s, 0.055 * s, 0.08 * s, segs=8)
        self.beam(mat, at(0.46, 0, 0.98), at(0.74, 0, 1.40), 0.17 * s, 0.14 * s)
        self.beam(mat, at(0.70, 0, 1.44), at(1.00, 0, 1.22), 0.14 * s, 0.12 * s)
        self.beam("coal", at(0.42, 0, 1.16), at(0.66, 0, 1.50), 0.05 * s, 0.05 * s)
        for l in (-0.05, 0.05):
            self.beam(mat, at(0.70, l, 1.48), at(0.71, l, 1.60), 0.04 * s)
        self.beam("coal", at(-0.64, 0, 0.98), at(-0.78, 0, 0.45), 0.075 * s)
        self.cyl("umber", *at(0.50, 0, 1.02), 0.25 * s, 0.25 * s, 0.07 * s, segs=14, rot=(0, math.radians(62), math.radians(face)))

    # ---- vehicles -----------------------------------------------------------------------------------------------
    def _wheels(self, at, face, s, spots, r, mat="umber"):
        a = math.radians(face)
        for f, l in spots:
            x, y, z = at(f, l, r)
            tmp = bmesh.new()
            ak.add_gear(tmp, 0, 0, 0, r * s, 0.055 * s, teeth=0, spokes=10, axis="Y")
            bmesh.ops.transform(tmp, matrix=Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Z"), verts=tmp.verts)
            ak._merge_bm(self.bm(mat), tmp)

    def _obox(self, mat, at, face, s, f, l, u, sf, sl, su, bevel=0.0):
        x, y, z = at(f, l, u)
        self.box(mat, x, y, z, sf * s, sl * s, su * s, bevel=bevel * s, rot=(0, 0, math.radians(face)))

    def cart(self, x, y, z, face=0.0, s=1.0, load="sacks", horse=True, body="umber") -> None:
        """Two-wheeled horse cart. load: sacks | barrels | bales | coal | crates | none."""
        at = self._place(x, y, z, face, s)
        self._wheels(at, face, s, ((0, 0.46), (0, -0.46)), 0.44)
        self._obox(body, at, face, s, 0, 0, 0.62, 1.40, 0.78, 0.09)
        for l in (-0.38, 0.38):
            self._obox(body, at, face, s, 0, l, 0.80, 1.40, 0.05, 0.28)
        self._obox(body, at, face, s, -0.69, 0, 0.80, 0.05, 0.78, 0.28)
        for l in (-0.28, 0.28):
            self.beam(body, at(0.6, l, 0.66), at(1.95, l, 0.86), 0.05 * s)
        for i in range(4):
            f, l = -0.42 + 0.28 * i, 0.14 * (-1) ** i
            if load == "sacks":
                self.sack(*at(f, l, 0.68), s=s)
            elif load == "barrels":
                self.barrel(*at(f * 1.1, l, 0.66), s=s * 0.8)
            elif load == "bales":
                self._obox("cloth", at, face, s, f, l * 0.3, 0.88 + 0.18 * (i % 2), 0.32, 0.62, 0.34, bevel=0.03)
            elif load == "crates":
                self._obox("oak", at, face, s, f, l, 0.88, 0.30, 0.42, 0.36, bevel=0.01)
        if load == "coal":
            self.heap("coal", *at(0, 0, 0.68), r=0.42 * s, h=0.34 * s)
        if horse:
            self.horse(*at(1.75, 0, 0), face=face, s=s, mat=self.rng.choice(("bay", "chestnut", "dapple")))

    def hansom(self, x, y, z, face=0.0, s=1.0, body="coal") -> None:
        """Hansom cab: two tall wheels, a hooded box, the driver perched high at the back, and a horse."""
        at = self._place(x, y, z, face, s)
        self._wheels(at, face, s, ((-0.05, 0.48), (-0.05, -0.48)), 0.55)
        self._obox(body, at, face, s, -0.08, 0, 0.98, 0.78, 0.74, 0.86, bevel=0.05)
        self._obox("cream", at, face, s, 0.0, 0, 1.20, 0.34, 0.76, 0.30)
        self._obox(body, at, face, s, 0.0, 0, 1.45, 1.00, 0.80, 0.07, bevel=0.02)
        self._obox("crimson", at, face, s, 0.36, 0, 0.66, 0.40, 0.70, 0.08)
        self._obox(body, at, face, s, -0.58, 0, 1.34, 0.28, 0.44, 0.08)
        self.worker(*at(-0.56, 0, 0.94), face=face, pose="sit", coat="umber", hat="topper", s=s * 0.95)
        for l in (-0.30, 0.30):
            self.beam(body, at(0.3, l, 0.70), at(1.95, l, 0.86), 0.045 * s)
        self.beam("umber", at(-0.30, 0.1, 1.95), at(1.35, 0.08, 1.05), 0.014 * s)
        self.horse(*at(1.70, 0, 0), face=face, s=s, mat=self.rng.choice(("bay", "chestnut")))

    def omnibus(self, x, y, z, face=0.0, s=1.0, body="moss", ad="BOVRIL") -> None:
        """Knifeboard horse omnibus: open top deck with passengers, an advertisement board and two horses."""
        at = self._place(x, y, z, face, s)
        self._wheels(at, face, s, ((-0.75, 0.55), (-0.75, -0.55)), 0.46)
        self._wheels(at, face, s, ((0.85, 0.55), (0.85, -0.55)), 0.36)
        self._obox(body, at, face, s, 0, 0, 0.92, 2.40, 0.98, 0.62, bevel=0.04)
        self._obox("cream", at, face, s, 0, 0, 1.36, 2.20, 0.94, 0.34)
        for i in range(6):
            self._obox(body, at, face, s, -1.05 + 0.42 * i, 0, 1.36, 0.06, 1.0, 0.36)
        self._obox(body, at, face, s, 0, 0, 1.58, 2.52, 1.04, 0.08, bevel=0.02)
        for l in (-0.50, 0.50):
            self._obox("cream", at, face, s, 0, l, 1.80, 2.30, 0.04, 0.32)
        self._obox("umber", at, face, s, 0, 0, 1.80, 2.0, 0.10, 0.30)
        if s > 0.3:
            fx, fy, fz = at(0, -0.53, 1.80)
            self.text(ad, fx, fy, fz, size=0.27 * s, mat="madder", face=face + 270.0)
        for i in range(4):
            for l, turn in ((0.24, 90), (-0.24, -90)):
                if self.rng.random() < 0.8:
                    self.worker(*at(-0.8 + 0.5 * i, l * 0.55, 1.52), face=face + turn, pose="sit", s=s * 0.9, coat=self.rng.choice(("umber", "indigo", "plum", "moss", "soot")), hat=self.rng.choice(("topper", "bowler", "bonnet")))
        self.worker(*at(1.18, 0, 1.24), face=face, pose="sit", coat="umber", hat="topper", s=s)
        for l in (-0.32, 0.32):
            self.horse(*at(2.35, l, 0), face=face, s=s * 0.95, mat=self.rng.choice(("bay", "chestnut", "dapple")))

    def handcart(self, x, y, z, face=0.0, s=1.0, load="bales", man=True) -> None:
        """Porter's barrow, pushed in the direction it faces."""
        at = self._place(x, y, z, face, s)
        self._wheels(at, face, s, ((0.2, 0.26), (0.2, -0.26)), 0.20, mat="iron")
        self._obox("timber", at, face, s, 0.1, 0, 0.32, 0.92, 0.50, 0.06)
        for l in (-0.2, 0.2):
            self.beam("timber", at(-0.3, l, 0.33), at(-0.85, l, 0.72), 0.04 * s)
        if load == "bales":
            self._obox("cloth", at, face, s, 0.12, 0, 0.52, 0.70, 0.44, 0.34, bevel=0.03)
            self._obox("rope", at, face, s, 0.12, 0, 0.52, 0.05, 0.46, 0.36)
        elif load == "bolts":
            for i, m in enumerate(("madder", "indigo", "weld")):
                self.beam(m, at(-0.05 + 0.18 * i, -0.30, 0.44), at(-0.05 + 0.18 * i, 0.30, 0.44), 0.16 * s)
        elif load == "coal":
            self.heap("coal", *at(0.12, 0, 0.34), r=0.34 * s, h=0.26 * s)
        elif load == "crates":
            self._obox("oak", at, face, s, 0.12, 0, 0.54, 0.62, 0.42, 0.38, bevel=0.01)
        if man:
            self.worker(*at(-1.18, 0, 0), face=face, pose="push", coat=self.rng.choice(("umber", "indigo", "moss")), s=s)

    # ---- goods --------------------------------------------------------------------------------------------------
    def barrel(self, x, y, z, s=1.0, mat="timber", lying=False) -> None:
        """Hooped cask 0.55 tall standing on `z`, or lying along X."""
        if lying:
            self.cyl(mat, x, y, z + 0.19 * s, 0.19 * s, 0.19 * s, 0.34 * s, segs=14, axis="X")
            for d in (-0.22, 0.22):
                self.cyl(mat, x + d * s, y, z + 0.19 * s, 0.165 * s, 0.165 * s, 0.10 * s, segs=14, axis="X")
            for d in (-0.17, 0.17):
                self.cyl("iron", x + d * s, y, z + 0.19 * s, 0.198 * s, 0.198 * s, 0.035 * s, segs=14, axis="X")
            return
        self.lathe(mat, x, y, z, [(0.155 * s, 0), (0.195 * s, 0.17 * s), (0.20 * s, 0.275 * s), (0.195 * s, 0.38 * s), (0.155 * s, 0.55 * s)], segs=14)
        for h, r in ((0.09, 0.183), (0.45, 0.183)):
            self.cyl("iron", x, y, z + h * s, r * s, r * s, 0.035 * s, segs=14)

    def crate(self, x, y, z, w=0.5, d=0.45, h=0.42, mat="oak", rot=0.0) -> None:
        self.box(mat, x, y, z + h / 2, w, d, h, bevel=0.008, rot=(0, 0, math.radians(rot)))
        for e in (0.06, 0.94):
            self.box("timber", x, y, z + h * e, w * 1.05, d * 1.05, h * 0.09, rot=(0, 0, math.radians(rot)))

    def sack(self, x, y, z, s=1.0, mat="linen") -> None:
        self.lathe(mat, x, y, z, [(0.13 * s, 0), (0.175 * s, 0.09 * s), (0.165 * s, 0.24 * s), (0.07 * s, 0.36 * s), (0.09 * s, 0.43 * s)], segs=10)

    def bale(self, x, y, z, w=0.62, d=0.46, h=0.42, mat="cloth") -> None:
        """Roped cotton or wool bale."""
        self.box(mat, x, y, z + h / 2, w, d, h, bevel=0.05)
        for f in (-0.28, 0.28):
            self.box("rope", x + f * w, y, z + h / 2, 0.035, d * 1.03, h * 1.03)

    def bolts(self, x, y, z, colors=("madder", "indigo", "weld", "moss", "plum", "cream"), length=0.75, r=0.085, axis="Y") -> None:
        """Pyramid of rolled cloth, up to six bolts."""
        spots = [(-1, 0), (0, 0), (1, 0), (-0.5, 1), (0.5, 1), (0, 2)]
        for c, (i, j) in zip(colors, spots):
            off, up = i * r * 2.04, r + j * r * 1.76
            p = (x + off, y, z + up) if axis == "Y" else (x, y + off, z + up)
            self.cyl(c, *p, r, r, length, segs=12, axis=axis)
            self.cyl("timber", *p, r * 0.25, r * 0.25, length * 1.10, segs=6, axis=axis)

    def heap(self, mat, x, y, z, r=0.5, h=0.35, n=26) -> None:
        """Loose heap of lumps: coal, ore, slag, cullet, rags."""
        self.lathe(mat, x, y, z, [(r, 0), (r * 0.72, h * 0.45), (r * 0.30, h * 0.9), (r * 0.05, h)], segs=11)
        for _ in range(n):
            a, q = self.rng.uniform(0, 2 * math.pi), self.rng.random() ** 0.5
            self.ball(mat, x + math.cos(a) * r * q, y + math.sin(a) * r * q, z + h * (1 - q) * 0.95 + 0.01, r * self.rng.uniform(0.08, 0.17), detail=0 + 1, smooth=False)

    def bucket(self, x, y, z, s=1.0, mat="timber", fill: Optional[str] = None) -> None:
        self.cyl(mat, x, y, z + 0.11 * s, 0.085 * s, 0.115 * s, 0.22 * s, segs=12)
        self.cyl("iron", x, y, z + 0.17 * s, 0.114 * s, 0.116 * s, 0.025 * s, segs=12)
        if fill:
            self.cyl(fill, x, y, z + 0.222 * s, 0.10 * s, 0.10 * s, 0.012 * s, segs=12)

    def vat(self, x, y, z, r=0.5, h=0.6, body="timber", fill="indigo") -> None:
        """Open hooped tub full of `fill`."""
        self.cyl(body, x, y, z + h / 2, r * 0.94, r, h, segs=22)
        for f in (0.14, 0.52, 0.88):
            self.cyl("iron", x, y, z + h * f, r * 1.015, r * 1.02, 0.04, segs=22)
        self.cyl(fill, x, y, z + h + 0.004, r * 0.90, r * 0.90, 0.02, segs=22)

    def carboy(self, x, y, z, s=1.0, fill="glassgreen", basket=True) -> None:
        """Glass acid carboy in a wicker basket."""
        self.lathe(fill, x, y, z, [(0.10 * s, 0), (0.17 * s, 0.06 * s), (0.18 * s, 0.20 * s), (0.10 * s, 0.32 * s), (0.035 * s, 0.36 * s), (0.035 * s, 0.46 * s), (0.05 * s, 0.47 * s)], segs=14, smooth=True)
        if basket:
            self.cyl("rope", x, y, z + 0.09 * s, 0.175 * s, 0.195 * s, 0.18 * s, segs=14)

    def shelf(self, x, y, z, w=1.4, h=1.3, d=0.26, rows=4, goods="jars", mat="timber") -> None:
        """Stocked open shelves standing on `z`, seen from the front. goods: jars | books | bolts | boxes | type."""
        for dx in (-w / 2, w / 2):
            self.box(mat, x + dx, y, z + h / 2, 0.05, d, h)
        self.box(mat, x, y + d / 2 - 0.01, z + h / 2, w, 0.02, h)
        gap = h / rows
        for r in range(rows + 1):
            self.box(mat, x, y, z + r * gap, w + 0.05, d, 0.035)
        for r in range(rows):
            base, px = z + r * gap + 0.018, x - w / 2 + 0.06
            while px < x + w / 2 - 0.10:
                t = self.rng.random()
                if goods == "jars":
                    jr = 0.035 + 0.025 * t
                    self.cyl(self.rng.choice(("cream", "glassgreen", "teal", "copper", "sulphur", "slateblue")), px + jr, y - 0.03, base + gap * 0.27, jr, jr, gap * 0.54, segs=10)
                    self.cyl("umber", px + jr, y - 0.03, base + gap * 0.57, jr * 0.55, jr * 0.55, gap * 0.08, segs=8)
                    px += jr * 2 + 0.025
                elif goods == "books":
                    bw = 0.035 + 0.03 * t
                    self.box(self.rng.choice(("madder", "moss", "indigo", "umber", "tan", "plum")), px + bw / 2, y - 0.02, base + gap * (0.33 + 0.08 * t), bw, d * 0.7, gap * (0.66 + 0.16 * t))
                    px += bw + 0.006
                elif goods == "bolts":
                    br = min(gap * 0.36, 0.09)
                    self.cyl(self.rng.choice(("madder", "indigo", "weld", "moss", "plum", "cream", "teal", "rose")), px + br, y - 0.05, base + br, br, br, d * 1.1, segs=10, axis="Y")
                    px += br * 2 + 0.012
                else:
                    bw = 0.12 + 0.10 * t
                    self.box("oak" if goods == "boxes" else "tan", px + bw / 2, y - 0.02, base + gap * 0.32, bw, d * 0.8, gap * 0.6, bevel=0.006)
                    self.box("paper", px + bw / 2, y - 0.02 - d * 0.41, base + gap * 0.34, bw * 0.5, 0.012, gap * 0.22)
                    px += bw + 0.02

    def bench(self, x, y, z, w=1.2, d=0.5, h=0.62, mat="timber", vise=False) -> None:
        self.box(mat, x, y, z + h, w, d, 0.07, bevel=0.01)
        for dx in (-w / 2 + 0.06, w / 2 - 0.06):
            for dy in (-d / 2 + 0.05, d / 2 - 0.05):
                self.box(mat, x + dx, y + dy, z + h / 2, 0.07, 0.07, h)
        self.box(mat, x, y, z + h * 0.28, w * 0.92, d * 0.7, 0.04)
        if vise:
            self.box("iron", x - w * 0.32, y - d / 2 - 0.05, z + h + 0.04, 0.14, 0.12, 0.16, bevel=0.01)

    def ladder(self, p0, p1, w=0.30, rungs=9, mat="timber") -> None:
        for l in (-w / 2, w / 2):
            self.beam(mat, (p0[0] + l, p0[1], p0[2]), (p1[0] + l, p1[1], p1[2]), 0.045)
        for i in range(1, rungs):
            t = i / rungs
            c = [a + (b - a) * t for a, b in zip(p0, p1)]
            self.beam(mat, (c[0] - w / 2, c[1], c[2]), (c[0] + w / 2, c[1], c[2]), 0.03)

    # ---- plant --------------------------------------------------------------------------------------------------
    def lineshaft(self, x0, x1, y, z, drops: Sequence[Tuple[float, float, float]] = (), r=0.045, hangers=5, pulley=0.24) -> None:
        """Overhead shaft along X with hangers and, for each `(x, y, z)` drop, a pulley and a slanting belt."""
        self.cyl("iron", (x0 + x1) / 2, y, z, r, r, abs(x1 - x0), segs=10, axis="X")
        for i in range(hangers):
            hx = x0 + (x1 - x0) * (i + 0.5) / hangers
            self.box("iron", hx, y, z + 0.16, 0.07, 0.10, 0.32)
            self.box("iron", hx, y, z, 0.13, 0.16, 0.13, bevel=0.01)
        for dx, dy, dz in drops:
            self.cyl("timber", dx, y, z, pulley, pulley, 0.11, segs=18, axis="X")
            self.cyl("timber", dx, dy, dz, pulley * 0.62, pulley * 0.62, 0.11, segs=16, axis="X")
            for side in (-1, 1):
                self.beam("umber", (dx, y + side * pulley, z), (dx, dy + side * pulley * 0.62, dz), 0.09, 0.016)

    def valve(self, x, y, z, r=0.12, mat="crimson", axis="Y") -> None:
        self.wheel(mat, x, y, z, r, t=0.03, spokes=5, axis=axis)
        self.cyl("brass", x, y + (0.05 if axis == "Y" else 0), z, r * 0.2, r * 0.2, 0.12, segs=8, axis=axis)

    def gauge(self, x, y, z, r=0.13) -> None:
        """Brass-rimmed pressure dial facing the viewer."""
        self.cyl("brass", x, y, z, r, r, 0.07, segs=20, axis="Y")
        self.cyl("paper", x, y - 0.037, z, r * 0.82, r * 0.82, 0.012, segs=20, axis="Y")
        self.beam("madder", (x, y - 0.048, z), (x + r * 0.42, y - 0.048, z + r * 0.48), 0.016)

    def furnace_mouth(self, x, y, z, w=0.6, h=0.6, brick="redbrick") -> None:
        """Arched, glowing fire door set in brickwork, facing the viewer."""
        self.box(brick, x, y, z + h * 0.75, w * 1.6, 0.30, h * 1.5, bevel=0.015)
        self.box("ember", x, y - 0.155, z + h * 0.42, w * 0.78, 0.02, h * 0.55)
        self.cyl("ember", x, y - 0.155, z + h * 0.68, w * 0.39, w * 0.39, 0.02, segs=20, axis="Y")
        ak.add_arch_ring(self.bm("limestone"), x, y - 0.17, z + h * 0.68, w * 0.40, w * 0.40, 0.09, 0.06, segs=12)
        for i in range(5):
            self.box("iron", x + (i - 2) * w * 0.15, y - 0.175, z + h * 0.42, 0.022, 0.022, h * 0.56)

    def lamp(self, x, y, z, h=1.9, s=1.0) -> None:
        """Cast-iron street gas lamp."""
        self.lathe("iron", x, y, z, [(0.13 * s, 0), (0.13 * s, 0.10 * s), (0.06 * s, 0.22 * s), (0.038 * s, 0.40 * s), (0.03 * s, (h - 0.3) * s)], segs=10)
        self.beam("iron", (x - 0.16 * s, y, z + (h - 0.46) * s), (x + 0.16 * s, y, z + (h - 0.46) * s), 0.03 * s)
        self.lathe("glow", x, y, z + (h - 0.30) * s, [(0.07 * s, 0), (0.13 * s, 0.26 * s)], segs=6)
        self.lathe("iron", x, y, z + (h - 0.04) * s, [(0.15 * s, 0), (0.05 * s, 0.10 * s), (0.015 * s, 0.20 * s)], segs=6)

    def smoke(self, x, y, z, s=1.0, puffs=8, drift=(0.55, 0.15), mat="smoke") -> None:
        """Rolling plume of engraved puffs rising from `(x, y, z)` and leaning with the wind."""
        t = 0.0
        for i in range(puffs):
            t = i / max(1, puffs - 1)
            r = (0.13 + 0.26 * t) * s
            cx = x + drift[0] * s * puffs * 0.20 * t ** 1.5
            cy = y + drift[1] * s * puffs * 0.20 * t ** 1.5
            cz = z + puffs * 0.21 * s * t
            for _ in range(3):
                j = self.rng.uniform
                self.ball(mat, cx + j(-0.5, 0.5) * r, cy + j(-0.4, 0.4) * r, cz + j(-0.4, 0.4) * r, r * j(0.72, 1.05), detail=2)

    def chimney(self, x, y, z, h=3.0, r=0.34, mat="redbrick", smoke=True, s_smoke=1.0) -> None:
        """Tapered factory stack with a corbelled crown, bands and (optionally) a plume."""
        self.box("limestone", x, y, z + h * 0.05, r * 2.7, r * 2.7, h * 0.10, bevel=0.01)
        self.lathe(mat, x, y, z, [(r, h * 0.08), (r * 0.62, h * 0.90), (r * 0.82, h * 0.94), (r * 0.82, h * 0.98), (r * 0.66, h)], segs=16)
        for f in (0.35, 0.62):
            rr = r * (1 - 0.38 * f) * 1.04
            self.cyl("limestone", x, y, z + h * f, rr, rr, h * 0.012, segs=16)
        self.cyl("coal", x, y, z + h + 0.004, r * 0.48, r * 0.48, 0.012, segs=16)
        if smoke:
            self.smoke(x, y, z + h, s=s_smoke, mat="darksmoke")

    def tree(self, x, y, z, s=1.0, mat="sage") -> None:
        """Round plane tree about 1.6 tall built from leaf clumps, not a lollipop."""
        self.lathe("umber", x, y, z, [(0.07 * s, 0), (0.045 * s, 0.35 * s), (0.05 * s, 0.75 * s)], segs=7)
        for i in range(9):
            a = i * 2.4
            q = (0.12 + 0.30 * ((i * 37) % 10) / 10.0) * s
            self.ball(mat, x + math.cos(a) * q, y + math.sin(a) * q, z + (0.85 + 0.55 * ((i * 53) % 10) / 10.0) * s, self.rng.uniform(0.22, 0.34) * s, detail=1, smooth=False)

    # ---- the street and the ground under it ---------------------------------------------------------------------
    def street_and_earth(self, side=1, x0=6.05, width=2.9, z=0.0, y0=-2.25, y1=2.45, z_bot=-7.2, traffic=True, pipes=True) -> None:
        """Section through the street beside a building: paving at `z`, then clay, gravel and pipes down to `z_bot`.

        `side` is 1 for the right of the plate and -1 for the left. The outer edge is broken off like an engraving
        that fades into the paper. Add trade-specific carts and people on top yourself, at `x0 .. x0 + width`.
        """
        cy, d = (y0 + y1) / 2, y1 - y0
        self.box("cobble", side * (x0 + width / 2), cy, z - 0.07, width, d, 0.14)
        self.box("limestone", side * (x0 + 0.42), cy, z + 0.03, 0.84, d, 0.09, bevel=0.01)
        layers = [("gravel", 0.55), ("earth", 1.55), ("clay", 1.75), ("gravel", 0.50), ("earth", 1.40), ("crypt", 1.40)]
        total = sum(h for _, h in layers)
        top, k = z - 0.14, (z - 0.14 - z_bot) / total
        # Each stratum is one block with a ragged outer edge, so the section reads as ground and not as shelves.
        edge = lambda f: width * (1.0 - 0.55 * f ** 1.3)
        for i, (mat, h) in enumerate(layers):
            hh = h * k
            bm = self.bm(mat)
            w0, w1 = edge(i / len(layers)), edge((i + 1) / len(layers))
            n = 5
            rim = [(w0 + (w1 - w0) * j / n + (self.rng.uniform(-0.09, 0.09) if 0 < j < n else 0.0), top - hh * j / n) for j in range(n + 1)]
            loop = [(0.0, top)] + rim + [(0.0, top - hh)]
            front = [bm.verts.new((side * (x0 + px), y0, pz)) for px, pz in loop]
            back = [bm.verts.new((side * (x0 + px), y1, pz)) for px, pz in loop]
            bm.faces.new(front)
            bm.faces.new(list(reversed(back)))
            for j in range(len(loop)):
                m = (j + 1) % len(loop)
                bm.faces.new((front[j], back[j], back[m], front[m]))
            for _ in range(int(3 + h * 3)):
                self.ball("limestone" if mat != "crypt" else "soot", side * (x0 + self.rng.uniform(0.15, w1 - 0.1)), y0, top - self.rng.uniform(0.08, 0.92) * hh, self.rng.uniform(0.03, 0.09), sz=0.65, detail=1, smooth=False)
            top -= hh
        if pipes:
            self.cyl("iron", side * (x0 + 0.9), y0 - 0.02, z - 0.62, 0.13, 0.13, 0.12, segs=16, axis="Y")
            self.cyl("coal", side * (x0 + 0.9), y0 - 0.09, z - 0.62, 0.09, 0.09, 0.02, segs=16, axis="Y")
            sx, sz = side * (x0 + 1.05), z - 2.05
            ak.add_arch_ring(self.bm("redbrick"), sx, y0 - 0.02, sz, 0.42, 0.42, 0.13, 0.14, segs=14)
            self.box("redbrick", sx, y0 - 0.02, sz - 0.48, 1.10, 0.14, 0.13)
            self.box("coal", sx, y0 + 0.02, sz - 0.02, 0.82, 0.08, 0.80)
            self.box("water", sx, y0 - 0.03, sz - 0.33, 0.80, 0.06, 0.16)
        if traffic:
            self.lamp(side * (x0 + 0.55), y0 + 0.5, z + 0.07)
            self.worker(side * (x0 + 0.45), 0.4, z + 0.07, face=270 if side > 0 else 300, coat="plum", skirt=True, hat="bonnet")
            self.worker(side * (x0 + 0.75), 1.3, z + 0.07, face=250, pose="stride", coat="charcoal", hat="topper")
