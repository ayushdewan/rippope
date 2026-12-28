"""Ground, River Thames, bridges, quays, streets and shipping of the London atlas (`LDN_Base`).

`build_city_base()` lays one planar map of the city (earth, yards, parks, quays, pavements and setts from
`london_coords.STREETS`), cuts the river and a wet dock into it, spans the river with three different bridges and
fills water and streets with traffic. `city_fabric.py` imports `terrain_z_at` and `in_open_space` from here.

Figures and vehicles are low-poly versions of the `victorian_kit` ones, in the same units (a person is 1.35 tall
before scaling), because several hundred of them have to fit in one plate.
"""

from __future__ import annotations

import contextlib
import functools
import math
import pathlib
import random
import sys
from typing import Dict, List, Tuple

_THIS_DIR = pathlib.Path(__file__).resolve().parent
_BLENDER_DIR = _THIS_DIR.parent
for _p in (str(_BLENDER_DIR), str(_THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import london_coords as LC  # noqa: E402
import engraving_style as ES  # noqa: E402

S = 0.130         # people and vehicles in the streets
S_RIVER = 0.150   # a little larger afloat, so that crews read
HW = LC.THAMES_HALF_WIDTH
ZW = LC.THAMES_WATER_Z
WALL = 0.16
PAVE_W = 0.10
Y_FAR = 23.0

# Ground kept open by this module (x0, y0, x1, y1). `city_fabric.py` should not build houses or trees here.
OPEN_SPACES: Dict[str, Tuple[float, float, float, float]] = {
    "circus": (1.85, -11.0, 3.95, -8.9),            # Piccadilly-style crossing with the winged statue
    "circus_view": (1.95, -13.0, 3.85, -11.0),      # nothing tall between the viewer and the circus
    "arena": (0.20, -5.15, 2.40, -3.10),            # the duelling amphitheatre beside London Bridge
    "dock": (7.45, -5.45, 10.50, -2.90),            # wet dock basin with quays
    "coal_wharf": (5.40, -5.60, 6.45, -2.90),
    "boatyard": (-13.70, -6.00, -10.10, -3.00),
    "greenwich_garden": (-9.50, -6.30, -8.35, -3.20),
    "kew_parterre": (-1.35, -9.55, 2.40, -8.70),    # lawn and beds in front of the Conservatory
    "square": (-8.60, -9.30, -6.40, -7.40),         # railed garden square
    "churchyard": (8.10, -9.10, 10.40, -7.00),
    "allotments": (-5.05, -13.00, -2.00, -10.45),
    "park": (12.05, 1.10, 15.35, 4.85),
}
CIRCUS = (2.9, -9.93)
DOCK = (7.95, -5.00, 10.05, -3.50)      # water of the basin
DOCK_GATE = (8.62, 9.38)                # its entrance from the river
BEACHES = ((-13.9, -10.0), (10.9, 14.4))  # stretches of the south bank with foreshore instead of a wall


def in_open_space(x: float, y: float, pad: float = 0.0) -> bool:
    """True on the quays and in the parks, squares, dock and arena that must stay free of houses."""
    if abs(y - LC.thames_y_at(x)) < LC.THAMES_HALF_WIDTH + 0.62 + pad:
        return True
    return any(x0 - pad < x < x1 + pad and y0 - pad < y < y1 + pad for x0, y0, x1, y1 in OPEN_SPACES.values())


def terrain_z_at(x: float, y: float) -> float:
    """Ground height: flat through the city, rising to low hills north of y = 10.5 and a little in the far south."""
    z = 0.0
    if y > 10.5:
        t = min(1.0, (y - 10.5) / 11.5)
        smooth_t = t * t * (3.0 - 2.0 * t)
        undul = 0.18 * math.sin(x * 0.22 + 0.6) + 0.12 * math.cos(x * 0.41 - y * 0.15)
        z += smooth_t * (1.55 + undul)
    elif y < -11.5:
        t = min(1.0, (-11.5 - y) / 8.5)
        z += t * t * 0.45
    return z


def _build_river_polyline(samples_per_seg: int = 10) -> List[Tuple[float, float]]:
    pts = LC.THAMES_POINTS
    n = len(pts)
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out: List[Tuple[float, float]] = []
    for i in range(n - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        steps = samples_per_seg if i < n - 2 else samples_per_seg + 1
        for s in range(steps):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * (2.0 * p1[a] + (-p0[a] + p2[a]) * t + (2.0 * p0[a] - 5.0 * p1[a] + 4.0 * p2[a] - p3[a]) * t2 + (-p0[a] + 3.0 * p1[a] - 3.0 * p2[a] + p3[a]) * t3)
                for a in (0, 1)))
    return out


_RIVER_POLY = _build_river_polyline(10)


def _river_y(x: float) -> float:
    poly = _RIVER_POLY
    if x <= poly[0][0]:
        return poly[0][1]
    if x >= poly[-1][0]:
        return poly[-1][1]
    lo, hi = 0, len(poly) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if poly[mid][0] <= x:
            lo = mid
        else:
            hi = mid
    (x0, y0), (x1, y1) = poly[lo], poly[hi]
    return y0 + (x - x0) / ((x1 - x0) or 1.0) * (y1 - y0)


def _river_angle(x: float) -> float:
    return math.degrees(math.atan2(_river_y(x + 0.15) - _river_y(x - 0.15), 0.30))


def _bank(x: float, off: float, side: int) -> Tuple[float, float]:
    """Point `off` from the centre line of the river, towards the north (`side` 1) or south (-1) bank."""
    a = math.radians(_river_angle(x))
    return x - math.sin(a) * off * side, _river_y(x) + math.cos(a) * off * side


def _rail_distance(x: float, y: float) -> float:
    """Distance to the centre line of the elevated railway, which stands in some of the streets and in the river."""
    from foundry_atmosphere import LINES

    best = 1e9
    for pts in LINES:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def _visible(x: float, y: float, pad: float = 0.8) -> bool:
    return -12.8 < y and -8.2 - 0.45 * (y + 12) - pad < x < 10.6 + 0.294 * (y + 12) + pad


# ---------------------------------------------------------------------------------------------------------------------
# Mesh collector and small solids
# ---------------------------------------------------------------------------------------------------------------------
def _icosphere(detail: int):
    t = (1 + 5 ** 0.5) / 2
    vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    unit = lambda v: tuple(c / math.sqrt(sum(d * d for d in v)) for c in v)
    vs = [unit(v) for v in vs]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
          (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(detail):
        cache, out = {}, []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                vs.append(unit(tuple((p + q) / 2 for p, q in zip(vs[a], vs[b]))))
                cache[k] = len(vs) - 1
            return cache[k]

        for a, b, c in fs:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            out += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        fs = out
    return vs, fs


_ICO = [_icosphere(0), _icosphere(1)]


def frame(x, y, z, face=0.0, s=1.0, slope=0.0):
    """Local axes (forward, left, up) of something standing at `(x, y, z)` and looking along `face` degrees."""
    a = math.radians(face)
    ca, sa = math.cos(a), math.sin(a)
    return lambda f, l, u: (x + (f * ca - l * sa) * s, y + (f * sa + l * ca) * s, z + (u + f * slope) * s)


def _unlined(method):
    """The same for methods of objects that carry their mesher as `self.M`."""
    @functools.wraps(method)
    def wrapped(self, *a, **k):
        with self.M.no_ink():
            return method(self, *a, **k)
    return wrapped


def fine(fn):
    """Decorator for figures and fittings that are drawn without an outline; the mesher is the first argument."""
    @functools.wraps(fn)
    def wrapped(M, *a, **k):
        with M.no_ink():
            return fn(M, *a, **k)
    return wrapped


class Mesher:
    """Collects plain vertex and face lists per material; far quicker than one bmesh operator per solid."""

    def __init__(self):
        self.parts: Dict[Tuple[str, bool, bool], Tuple[list, list]] = {}
        self.fine = False

    @contextlib.contextmanager
    def no_ink(self):
        """What is added inside goes to the `NoInk` collection: too small to carry an outline."""
        was, self.fine = self.fine, True
        yield
        self.fine = was

    @contextlib.contextmanager
    def inked(self, yes=True):
        """Outline this part after all, inside `no_ink`."""
        was, self.fine = self.fine, not yes
        yield
        self.fine = was

    def add(self, mat, verts, faces, smooth=False):
        vs, fs = self.parts.setdefault((mat, smooth, self.fine), ([], []))
        n = len(vs)
        vs.extend(verts)
        fs.extend(tuple(i + n for i in f) for f in faces)

    def face(self, mat, pts, smooth=False):
        self.add(mat, pts, [tuple(range(len(pts)))], smooth)

    def loft(self, mat, rings, closed=True, caps=(False, False), smooth=False):
        n = len(rings[0])
        faces = []
        for r in range(len(rings) - 1):
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                faces.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i))
        if caps[0]:
            faces.append(tuple(reversed(range(n))))
        if caps[1]:
            faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
        self.add(mat, [p for r in rings for p in r], faces, smooth)

    def box(self, mat, at, f, l, u, sf, sl, su, top=1.0, topf=None):
        """Box centred on `(f, l)` whose underside is at `u`; the top may be narrower."""
        tf = top if topf is None else topf
        lo = [at(f + a * sf / 2, l + b * sl / 2, u) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        hi = [at(f + a * sf / 2 * tf, l + b * sl / 2 * top, u + su) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.loft(mat, [lo, hi], caps=(False, True))

    def post(self, mat, at, f, l, u0, u1, r0, r1, n=8, cap=True, smooth=True, turn=0.0):
        ring = lambda r, u: [at(f + r * math.cos(turn + 2 * math.pi * i / n), l + r * math.sin(turn + 2 * math.pi * i / n), u) for i in range(n)]
        self.loft(mat, [ring(r0, u0), ring(r1, u1)], smooth=smooth)
        if cap and r1 > 1e-3:
            self.face(mat, ring(r1, u1))

    def turned(self, mat, at, f, l, profile, n=10, smooth=True, turn=0.0):
        """Solid of revolution from `(radius, height)` pairs."""
        for (r0, u0), (r1, u1) in zip(profile, profile[1:]):
            self.post(mat, at, f, l, u0, u1, max(r0, 1e-3), max(r1, 1e-3), n, cap=False, smooth=smooth, turn=turn)
        if profile[-1][0] > 0.004:
            r, u = profile[-1]
            self.face(mat, [at(f + r * math.cos(turn + 2 * math.pi * i / n), l + r * math.sin(turn + 2 * math.pi * i / n), u) for i in range(n)])

    def rod(self, mat, p, q, r, n=3, r1=None):
        d = [b - a for a, b in zip(p, q)]
        ln = math.sqrt(sum(c * c for c in d)) or 1.0
        d = [c / ln for c in d]
        ref = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = [d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0]]
        m = math.sqrt(sum(c * c for c in u))
        u = [c / m for c in u]
        v = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]
        rings = []
        for c, rr in ((p, r), (q, r if r1 is None else r1)):
            rings.append([tuple(c[k] + rr * (math.cos(2 * math.pi * i / n) * u[k] + math.sin(2 * math.pi * i / n) * v[k]) for k in range(3)) for i in range(n)])
        with self.no_ink() if r <= 0.008 or self.fine else contextlib.nullcontext():
            self.loft(mat, rings, smooth=n > 4)

    def ball(self, mat, p, r, sx=1.0, sy=1.0, sz=1.0, detail=0, smooth=True):
        vs, fs = _ICO[detail]
        with self.no_ink() if r <= 0.03 or self.fine else contextlib.nullcontext():
            self.add(mat, [(p[0] + a * r * sx, p[1] + b * r * sy, p[2] + c * r * sz) for a, b, c in vs], fs, smooth)

    def cloth(self, mat, a, b, c, d, belly=(0.0, 0.0, 0.0), nu=4, nv=3, smooth=True):
        """Sail, flag or awning between four corners, bulging by `belly` in the middle."""
        rows = []
        for j in range(nv + 1):
            v = j / nv
            row = []
            for i in range(nu + 1):
                u = i / nu
                k = 16 * u * (1 - u) * v * (1 - v)
                row.append(tuple((a[n] * (1 - u) + b[n] * u) * (1 - v) + (d[n] * (1 - u) + c[n] * u) * v + belly[n] * k for n in range(3)))
            rows.append(row)
        self.loft(mat, rows, closed=False, smooth=smooth)

    def finish(self, prefix, coll, materials):
        import bmesh
        import bpy

        no_ink = LC.get_or_create_collection("NoInk", clear=False)
        for obj in [o for o in no_ink.objects if o.name.startswith(prefix + "_")]:
            bpy.data.objects.remove(obj, do_unlink=True)
        for (mat, smooth, fine), (vs, fs) in self.parts.items():
            mesh = bpy.data.meshes.new(f"{prefix}_{mat.strip('#')}{'_s' if smooth else ''}{'_fine' if fine else ''}")
            mesh.from_pydata(vs, [], fs)
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces:
                f.smooth = smooth
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(materials(mat))
            LC.link_only(bpy.data.objects.new(mesh.name, mesh), no_ink if fine else coll)


# ---------------------------------------------------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------------------------------------------------
def _material(name: str):
    """Kit wash, preset or hex colour, plus the painted ground and water of this module."""
    from victorian_kit import wash

    lin = ES.hex_to_linear_rgb
    if name == "ground":
        mat = ES.make_engraved_material("LDN_Ground", lin("#BCAC8C"), hatch_scale=22.0, roughness=0.94, hatch_strength=0.30, watercolor_var=0.10)
        _repaint(mat, 0.42, [(0.32, "#949069"), (0.43, "#B3A47F"), (0.52, "#C8B791"), (0.62, "#B0946C"), (0.72, "#96825F")])
        return mat
    if name == "setts":
        mat = ES.make_engraved_material("LDN_Setts", lin("#8B857B"), hatch_scale=26.0, roughness=0.90, hatch_strength=0.34, watercolor_var=0.10)
        _repaint(mat, 0.9, [(0.30, "#8B8579"), (0.50, "#A1998A"), (0.72, "#B0A28A")], bricks=9.0)
        return mat
    if name == "yardsetts":
        mat = ES.make_engraved_material("LDN_YardSetts", lin("#A2937C"), hatch_scale=22.0, roughness=0.92, hatch_strength=0.34)
        _repaint(mat, 1.1, [(0.30, "#928571"), (0.50, "#A69780"), (0.72, "#B4A48A")], bricks=7.0)
        return mat
    if name == "flags":
        mat = ES.make_engraved_material("LDN_Flags", lin("#D9CDB3"), hatch_scale=20.0, roughness=0.92, hatch_strength=0.24, watercolor_var=0.10)
        _repaint(mat, 1.2, [(0.30, "#CBBE9F"), (0.55, "#DACEB3"), (0.75, "#E2D8C0")], bricks=4.5)
        return mat
    if name == "lawn":
        mat = ES.make_engraved_material("LDN_Lawn", lin("#8B9A62"), hatch_scale=30.0, roughness=0.95, hatch_strength=0.36, watercolor_var=0.16)
        _repaint(mat, 1.3, [(0.30, "#7C8D59"), (0.52, "#93A069"), (0.75, "#A8AC74")])
        return mat
    if name == "mud":
        mat = ES.make_engraved_material("LDN_Mud", lin("#8C7657"), hatch_scale=18.0, roughness=0.86, hatch_strength=0.42, watercolor_var=0.20, horizontal_hatch=True)
        _repaint(mat, 1.6, [(0.30, "#786650"), (0.52, "#927C5C"), (0.75, "#A8916C")])
        return mat
    if name == "thames":
        mat = ES.make_engraved_material("LDN_Water", lin("#7E969B"), hatch_scale=5.6, roughness=0.70, hatch_strength=0.50, bump_strength=0.05, specular_ior_level=0.20, horizontal_hatch=True)
        _repaint_water(mat)
        return mat
    return wash(name)


def _wash_node(mat):
    """The mix node holding the flat wash; None once it has been repainted."""
    return next((n for n in mat.node_tree.nodes if n.type == "MIX" and not n.inputs[6].is_linked and not n.inputs[7].is_linked), None)


def _ramp(nt, stops):
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*ES.hex_to_linear_rgb(stops[0][1]), 1.0)
    el[1].position, el[1].color = stops[-1][0], (*ES.hex_to_linear_rgb(stops[-1][1]), 1.0)
    for pos, hx in stops[1:-1]:
        el.new(pos).color = (*ES.hex_to_linear_rgb(hx), 1.0)
    return ramp


def _repaint(mat, scale, stops, bricks=0.0):
    """Swap the flat wash for broad blots of several tints, optionally coursed like paving."""
    nt = mat.node_tree
    mix = _wash_node(mat)
    if mix is None:
        return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, 4.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = _ramp(nt, stops)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    dark = nt.nodes.new("ShaderNodeHueSaturation")
    dark.inputs["Value"].default_value = 0.88
    nt.links.new(ramp.outputs["Color"], dark.inputs["Color"])
    nt.links.new(dark.outputs["Color"], mix.inputs[6])
    top = ramp.outputs["Color"]
    if bricks:
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Scale"].default_value = bricks
        br.inputs["Mortar Size"].default_value = 0.035
        br.inputs["Color1"].default_value = (1, 1, 1, 1)
        br.inputs["Color2"].default_value = (0.86, 0.86, 0.86, 1)
        br.inputs["Mortar"].default_value = (0.55, 0.52, 0.48, 1)
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs[0].default_value = 0.8
        nt.links.new(top, mul.inputs[6])
        nt.links.new(br.outputs["Color"], mul.inputs[7])
        top = mul.outputs[2]
    nt.links.new(top, mix.inputs[7])


def _repaint_water(mat):
    """Tonal bands from the per-vertex `tone` (0 deep shade, 1 bright wake), broken up by long horizontal streaks."""
    nt = mat.node_tree
    mix = _wash_node(mat)
    if mix is None:
        return
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "tone"
    tc = nt.nodes.new("ShaderNodeTexCoord")
    stretch = nt.nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (0.7, 7.0, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.0, 3.0
    nt.links.new(tc.outputs["Object"], stretch.inputs["Vector"])
    nt.links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.42
    nt.links.new(noise.outputs["Fac"], add.inputs[0])
    nt.links.new(attr.outputs["Fac"], add.inputs[2])
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation, sub.inputs[1].default_value = "SUBTRACT", 0.21
    nt.links.new(add.outputs["Value"], sub.inputs[0])
    ramp = _ramp(nt, [(0.0, "#3E5A66"), (0.28, "#5C7D87"), (0.50, "#7E9DA1"), (0.72, "#A3B9B2"), (1.0, "#DDE2D2")])
    nt.links.new(sub.outputs["Value"], ramp.inputs["Fac"])
    dark = nt.nodes.new("ShaderNodeHueSaturation")
    dark.inputs["Value"].default_value = 0.88
    nt.links.new(ramp.outputs["Color"], dark.inputs["Color"])
    nt.links.new(dark.outputs["Color"], mix.inputs[6])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])


# ---------------------------------------------------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------------------------------------------------
COATS = ("indigo", "madder", "moss", "plum", "umber", "slateblue", "teal", "tan", "#5A5450", "#7C6A58")
DRESSES = ("plum", "madder", "teal", "rose", "weld", "moss", "slateblue", "cream")
HATS = ("topper", "topper", "bowler", "cap", "bowler", "cap")


@fine
def person(M, x, y, z, face, coat, hat="topper", s=S, pose="stand", skirt=False, far=False, parasol=None):
    """pose: stand | walk | sit (origin on the seat) | row (sitting, arms out) | work."""
    at = frame(x, y, z, face, s)
    sit = pose in ("sit", "row")
    base = -0.46 if sit else 0.0
    lean = {"row": 0.10, "work": 0.08}.get(pose, 0.0)
    if skirt:
        M.post(coat, at, 0, 0, 0 if not sit else -0.02, 0.62 + base, 0.25, 0.10, 6, cap=False)
    elif not sit:
        st = 0.13 if pose == "walk" else 0.02
        for l, f in ((0, 0),) if far else ((-0.08, st), (0.08, -st)):
            M.rod("charcoal", at(f, l, 0), at(0, l * 0.8, 0.52), (0.09 if far else 0.055) * s)
    n = 5 if far else 6
    sh = 1.06 + base
    ring = lambda f, u, a, b: [at(f + a * math.cos(2 * math.pi * i / n), b * math.sin(2 * math.pi * i / n), u) for i in range(n)]
    M.loft(coat, [ring(0, 0.40 + base if not sit else 0.0, 0.13, 0.17), ring(lean * 0.7, sh - 0.10, 0.12, 0.17), ring(lean, sh, 0.05, 0.07)], caps=(False, True), smooth=True)
    if not far:
        reach = {"row": 0.40, "work": 0.34}.get(pose, 0.07)
        for l in (-1, 1):
            M.rod(coat, at(lean, l * 0.17, sh - 0.10), at(reach, l * (0.12 if reach > 0.1 else 0.21), sh - (0.24 if reach > 0.1 else 0.46)), 0.045 * s)
    h = sh + 0.13

    def bead(mat, f, u, r):
        c, q = at(f, 0, u), r * s
        M.add(mat, [(c[0] + a * q, c[1] + b * q, c[2] + d * q) for a, b, d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))],
              [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], True)

    bead("skin", lean * 1.2, h, 0.125)
    disc = lambda r, u, m: M.face(m, [at(lean * 1.2 + r * math.cos(math.pi * i / 3), r * math.sin(math.pi * i / 3), u) for i in range(6)])
    if hat == "topper":
        disc(0.17, h + 0.06, "coal")
        M.post("coal", at, lean * 1.2, 0, h + 0.06, h + 0.29, 0.10, 0.115, 5)
    elif hat == "bowler":
        disc(0.16, h + 0.06, "charcoal")
        M.post("charcoal", at, lean * 1.2, 0, h + 0.06, h + 0.17, 0.115, 0.07, 5)
    elif hat == "boater":
        disc(0.18, h + 0.06, "cream")
        M.post("cream", at, lean * 1.2, 0, h + 0.06, h + 0.17, 0.11, 0.11, 6)
    elif hat == "cocked":
        M.post("coal", at, lean * 1.2, 0, h + 0.04, h + 0.16, 0.17, 0.05, 3 if far else 5)
    elif hat == "bonnet":
        bead("cream" if coat != "cream" else "rose", lean * 1.2 - 0.03, h + 0.04, 0.145)
    elif hat == "cap":
        M.post("#6B6258", at, lean * 1.2 + 0.02, 0, h + 0.03, h + 0.12, 0.135, 0.10, 5)
    if parasol:
        M.rod("umber", at(0.10, 0.14, sh - 0.2), at(0.02, 0.05, h + 0.42), 0.014 * s)
        M.post(parasol, at, 0.02, 0.05, h + 0.26, h + 0.46, 0.38, 0.02, 8, cap=False, smooth=False)


def anybody(M, rng, x, y, z, face, s=S, pose="stand", far=False):
    if rng.random() < 0.36:
        person(M, x, y, z, face, rng.choice(DRESSES), "bonnet", s, pose, skirt=True, far=far,
               parasol=rng.choice(("cream", "rose", "weld", "teal")) if not far and rng.random() < 0.22 and pose in ("stand", "walk") else None)
    else:
        person(M, x, y, z, face, rng.choice(COATS), rng.choice(HATS), s, pose, far=far)


@fine
def horse(M, x, y, z, face, s=S, mat="bay", slope=0.0):
    at = frame(x, y, z, face, s, slope)
    ring = lambda f, w, c, h: [at(f, w * math.sin(math.pi * i / 3), c + h * math.cos(math.pi * i / 3)) for i in range(6)]
    M.loft(mat, [ring(-0.68, 0.07, 0.98, 0.10), ring(-0.52, 0.21, 0.95, 0.25), ring(0.0, 0.21, 0.89, 0.24), ring(0.44, 0.21, 0.94, 0.26), ring(0.62, 0.08, 1.02, 0.13)], caps=(True, True), smooth=True)
    M.loft(mat, [[at(f - 0.13, l, u + 0.10) if k < 2 else at(f + 0.11, l, u - 0.08) for k, l in enumerate((-w, w, w, -w))] for f, u, w in ((0.42, 1.05, 0.11), (0.76, 1.52, 0.07))], caps=(False, True))
    M.loft(mat, [[at(f, l, u + du) for l, du in ((-w, -w), (w, -w), (w, w), (-w, w))] for f, u, w in ((0.70, 1.50, 0.09), (1.06, 1.26, 0.055))], caps=(True, True))
    for f, l, k in ((-0.48, 0.12, -0.10), (-0.42, -0.12, 0.12), (0.42, 0.12, 0.16), (0.36, -0.12, -0.10)):
        M.rod(mat, at(f, l, 0.85), at(f + k, l, 0.0), 0.065 * s, 3)
    M.rod("coal", at(-0.66, 0, 1.02), at(-0.82, 0, 0.42), 0.05 * s, 3)
    M.rod("umber", at(0.46, -0.17, 0.75), at(0.50, 0.17, 1.25), 0.03 * s, 3)


# ---------------------------------------------------------------------------------------------------------------------
# Vehicles (all face along `face`; the horse stands in front)
# ---------------------------------------------------------------------------------------------------------------------
HORSES = ("bay", "chestnut", "dapple", "chestnut", "#8A5B3C")


@fine
def wheel(M, at, f, l, r, mat="umber", far=False, spokes=4):
    n = 7 if far else 10
    ring = lambda rr, dl: [at(f + rr * math.cos(2 * math.pi * i / n), l + dl, r + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]
    if far:
        M.loft(mat, [ring(r, -0.03), ring(r, 0.03)], caps=(True, True))
        return
    M.loft(mat, [ring(r * 0.80, -0.03), ring(r, -0.03), ring(r, 0.03), ring(r * 0.80, 0.03)])
    for i in range(spokes):
        a = math.pi * i / spokes
        dx, dz = r * 0.86 * math.cos(a), r * 0.86 * math.sin(a)
        M.face(mat, [at(f - dx - dz * 0.07, l, r - dz + dx * 0.07), at(f + dx - dz * 0.07, l, r + dz + dx * 0.07), at(f + dx + dz * 0.07, l, r + dz - dx * 0.07), at(f - dx + dz * 0.07, l, r - dz - dx * 0.07)])


class Traffic:
    """Vehicles by name; every method takes position, heading and an optional slope of the road."""

    LENGTH = {"hansom": 3.5, "omnibus": 4.9, "cart": 3.5, "dray": 5.0, "hay": 4.8, "van": 4.4, "growler": 4.2, "barrow": 1.9, "rider": 1.9}

    def __init__(self, M, rng):
        self.M, self.rng = M, rng

    def put(self, kind, x, y, z, face, s=S, far=False, slope=0.0):
        # The origin given is the middle of the turnout, horse included
        L = self.LENGTH[kind]
        off = {"hansom": -1.0, "omnibus": -1.05, "cart": -1.05, "dray": -1.0, "hay": -1.0, "van": -0.95, "growler": -0.95}.get(kind, 0.0) * s
        a = math.radians(face)
        with self.M.no_ink():
            getattr(self, kind)(x + off * math.cos(a), y + off * math.sin(a), z + off * slope, face, s, far, slope)
        return L * s

    def _horse(self, at, f, l, face, s, slope):
        horse(self.M, *at(f, l, 0), face, s, self.rng.choice(HORSES), slope)

    def _shafts(self, at, f0, f1, w, s, mat="umber"):
        for l in (-w, w):
            self.M.rod(mat, at(f0, l, 0.66), at(f1, l * 0.75, 0.88), 0.028 * s)

    def hansom(self, x, y, z, face, s, far, slope, body=None):
        M, at = self.M, frame(x, y, z, face, s, slope)
        body = body or self.rng.choice(("#3C3A3C", "#3C3A3C", "#54382E", "#2F4650", "#6A3A32"))
        for l in (-0.50, 0.50):
            wheel(M, at, -0.05, l, 0.56, self.rng.choice(("weld", "madder", "umber")), far)
        with M.inked(not far):
            M.box(body, at, -0.06, 0, 0.55, 0.80, 0.78, 0.42)
        M.box("cream", at, -0.10, 0, 0.97, 0.66, 0.74, 0.34)
        M.box(body, at, -0.02, 0, 1.31, 1.00, 0.84, 0.08)
        M.box("madder", at, 0.42, 0, 0.58, 0.30, 0.70, 0.10)
        person(M, *at(-0.62, 0, 1.30), face, self.rng.choice(("umber", "tan", "slateblue")), "topper", s, "sit", far=far)
        self._shafts(at, 0.3, 2.05, 0.28, s, body)
        self._horse(at, 1.62, 0, face, s, slope)

    def growler(self, x, y, z, face, s, far, slope):
        M, at = self.M, frame(x, y, z, face, s, slope)
        body = self.rng.choice(("indigo", "madder", "#3F5B49", "#4A3B52", "weld"))
        for f, r in ((-0.55, 0.42), (0.68, 0.34)):
            for l in (-0.46, 0.46):
                wheel(M, at, f, l, r, "umber", far)
        with M.inked(not far):
            M.box(body, at, -0.05, 0, 0.42, 1.30, 0.76, 0.42, top=1.05)
        M.box("cream", at, -0.05, 0, 0.84, 1.10, 0.72, 0.36)
        M.box("#3C3A3C", at, -0.05, 0, 1.20, 1.36, 0.86, 0.09)
        person(M, *at(0.82, 0, 1.02), face, "umber", "topper", s, "sit", far=far)
        self._shafts(at, 0.8, 2.5, 0.26, s)
        self._horse(at, 2.0, 0, face, s, slope)

    def omnibus(self, x, y, z, face, s, far, slope):
        M, rng, at = self.M, self.rng, frame(x, y, z, face, s, slope)
        body = rng.choice(("moss", "madder", "weld", "indigo", "vermilion", "teal"))
        for f, r in ((-0.72, 0.46), (0.86, 0.36)):
            for l in (-0.54, 0.54):
                wheel(M, at, f, l, r, "weld" if body != "weld" else "madder", far)
        with M.inked(not far):
            M.box(body, at, 0, 0, 0.50, 2.45, 0.98, 0.62)
        M.box("#4A4F52", at, 0, 0, 1.12, 2.30, 0.92, 0.36)
        for i in range(2 if far else 6):
            M.box("cream", at, -1.1 + (2.2 if far else 0.44) * i, 0, 1.12, 0.07, 0.96, 0.36)
        M.box("cream", at, 0, 0, 1.48, 2.60, 1.06, 0.07)
        ad, ink = rng.choice((("cream", "madder"), ("weld", "indigo"), ("vermilion", "cream"), ("#E8E0CC", "moss"), ("indigo", "cream")))
        for l in (-0.52, 0.52):
            M.box(ad, at, 0, l, 1.55, 2.35, 0.04, 0.32)
            if not far:
                M.box(ink, at, -0.05, l * 1.045, 1.63, 1.70, 0.03, 0.15)
        for i in range(3 if far else 4):
            for l, turn in ((0.22, 90), (-0.22, -90)):
                if rng.random() < 0.86:
                    f = (-0.85 + 0.75 * i) if far else (-0.9 + 0.56 * i)
                    lady = rng.random() < 0.3
                    person(M, *at(f, l, 1.62), face + turn, rng.choice(DRESSES if lady else COATS), "bonnet" if lady else rng.choice(HATS), s, "sit", far=True)
        person(M, *at(1.18, 0, 1.46), face, "umber", "topper", s, "sit", far=far)
        M.rod("umber", at(1.2, 0, 0.7), at(3.3, 0, 0.8), 0.03 * s)
        for l in (-0.30, 0.30):
            self._horse(at, 2.30, l, face, s * 0.95, slope)

    def cart(self, x, y, z, face, s, far, slope):
        M, rng, at = self.M, self.rng, frame(x, y, z, face, s, slope)
        body = rng.choice(("umber", "indigo", "oak", "madder", "moss"))
        for l in (-0.48, 0.48):
            wheel(M, at, 0, l, 0.45, "umber", far)
        with M.inked(not far):
            M.box(body, at, 0, 0, 0.55, 1.45, 0.80, 0.34, top=1.10)
        self._load(at, rng.choice(("sacks", "coal", "crates", "bales", "greens")), -0.5, 0.5, 0.89, 0.62, s)
        person(M, *at(0.72, 0, 1.02), face, rng.choice(COATS), "cap", s, "sit", far=far)
        self._shafts(at, 0.6, 2.05, 0.27, s, body)
        self._horse(at, 1.70, 0, face, s, slope)

    def dray(self, x, y, z, face, s, far, slope):
        M, at = self.M, frame(x, y, z, face, s, slope)
        for f, r in ((-0.75, 0.40), (0.80, 0.32)):
            for l in (-0.46, 0.46):
                wheel(M, at, f, l, r, "madder", far)
        with M.inked(not far):
            M.box("oak", at, 0, 0, 0.62, 2.40, 0.90, 0.10)
        for i in range(4):
            for l in (-0.22, 0.22):
                M.post("#A8743F", at, -0.88 + 0.52 * i, l, 0.72, 1.18, 0.20, 0.20, 8)
        person(M, *at(1.10, 0, 1.00), face, "madder", "bowler", s, "sit", far=far)
        M.rod("umber", at(1.2, 0, 0.6), at(3.2, 0, 0.8), 0.03 * s)
        for l in (-0.28, 0.28):
            self._horse(at, 2.35, l, face, s, slope)

    def hay(self, x, y, z, face, s, far, slope):
        M, at = self.M, frame(x, y, z, face, s, slope)
        for f in (-0.75, 0.80):
            for l in (-0.48, 0.48):
                wheel(M, at, f, l, 0.40, "vermilion", far)
        M.box("indigo", at, 0, 0, 0.62, 2.30, 0.90, 0.20, top=1.1)
        with M.inked(not far):
            M.box("#D9B963", at, 0, 0, 0.82, 2.60, 1.16, 0.62, top=1.08, topf=1.02)
        M.box("#CDA94F", at, 0, 0, 1.44, 2.55, 1.10, 0.28, top=0.62, topf=0.80)
        for f in (-0.6, 0.6):
            M.box("rope", at, f, 0, 0.82, 0.05, 1.26, 0.64)
        person(M, *at(0.2, 0, 1.74), face, "tan", "cap", s, "sit", far=far)
        self._shafts(at, 1.1, 2.7, 0.27, s)
        self._horse(at, 2.30, 0, face, s, slope)

    def van(self, x, y, z, face, s, far, slope):
        M, rng, at = self.M, self.rng, frame(x, y, z, face, s, slope)
        body, tilt = rng.choice((("madder", "cream"), ("indigo", "linen"), ("moss", "cream"), ("weld", "#C9C2AE")))
        for f, r in ((-0.6, 0.40), (0.65, 0.32)):
            for l in (-0.46, 0.46):
                wheel(M, at, f, l, r, "umber", far)
        M.box(body, at, 0, 0, 0.50, 1.90, 0.86, 0.44)
        arch = lambda f: [at(f, 0.45 * math.cos(math.pi * i / 6), 0.94 + 0.62 * math.sin(math.pi * i / 6)) for i in range(7)]
        with M.inked(not far):
            M.loft(tilt, [arch(-0.95), arch(0.70)], closed=False, smooth=True)
        M.face(tilt, arch(-0.95))
        M.face("#5C5247", arch(0.70))
        person(M, *at(0.92, 0, 1.04), face, rng.choice(COATS), "bowler", s, "sit", far=far)
        self._shafts(at, 0.8, 2.4, 0.26, s)
        self._horse(at, 1.95, 0, face, s, slope)

    def barrow(self, x, y, z, face, s, far, slope):
        M, rng, at = self.M, self.rng, frame(x, y, z, face, s, slope)
        for l in (-0.32, 0.32):
            wheel(M, at, 0.45, l, 0.26, "umber", far)
        with M.inked(not far):
            M.box("oak", at, 0.40, 0, 0.40, 1.10, 0.66, 0.12, top=1.08)
        self._load(at, rng.choice(("greens", "oranges", "crates", "bales", "flowers")), 0.0, 0.8, 0.52, 0.46, s)
        for l in (-0.22, 0.22):
            M.rod("oak", at(-0.1, l, 0.46), at(-0.62, l, 0.74), 0.028 * s)
        person(M, *at(-0.92, 0, 0), face, rng.choice(COATS), "cap", s, "work", far=far)

    def rider(self, x, y, z, face, s, far, slope):
        self._horse(frame(x, y, z, face, s, slope), 0, 0, face, s, slope)
        person(self.M, *frame(x, y, z, face, s, slope)(0, 0, 1.10), face, self.rng.choice(("vermilion", "indigo", "charcoal")), "topper", s, "sit", far=far)

    def _load(self, at, load, f0, f1, u, w, s):
        M, n = self.M, 4
        if load == "coal":
            M.box("coal", at, (f0 + f1) / 2, 0, u - 0.03, f1 - f0 + 0.25, w * 1.15, 0.24, top=0.35, topf=0.5)
            return
        for i in range(n):
            f, l = f0 + (f1 - f0) * i / (n - 1), w * 0.24 * (-1) ** i
            if load == "sacks":
                M.ball("linen", at(f, l, u + 0.13), 0.20 * s, sz=0.85)
            elif load == "crates":
                M.box("#B98B55", at, f, l, u, 0.26, w * 0.46, 0.22 + 0.10 * (i % 2))
            elif load == "bales":
                M.box("cream", at, f, 0, u, 0.24, w * 0.95, 0.30 - 0.06 * (i % 2))
            elif load == "flowers":
                M.ball(("rose", "weld", "vermilion", "cream")[i], at(f, l, u + 0.08), 0.15 * s)
            else:
                M.ball(("#6F8A4A", "#8BA05A") [i % 2] if load == "greens" else "#D98A3A", at(f, l, u + 0.07), 0.17 * s, sz=0.8)


# ---------------------------------------------------------------------------------------------------------------------
# Street furniture and goods
# ---------------------------------------------------------------------------------------------------------------------
@fine
def lamp(M, x, y, z, h=0.34, globes=1):
    at = frame(x, y, z)
    M.turned("iron", at, 0, 0, [(0.022, 0), (0.020, 0.035), (0.008, 0.055), (0.006, h - 0.05)], n=4, smooth=False)
    spots = [(0, 0)] if globes == 1 else [(-0.045, 0), (0.045, 0), (0, 0.0)]
    for i, (f, l) in enumerate(spots):
        up = h - 0.05 + (0.045 if globes > 1 and i == 2 else 0)
        M.post("glow", at, f, l, up, up + 0.045, 0.012, 0.022, 4, smooth=False)
        M.post("iron", at, f, l, up + 0.045, up + 0.068, 0.026, 0.004, 4, cap=False, smooth=False)
    if globes > 1:
        M.rod("iron", at(-0.045, 0, h - 0.055), at(0.045, 0, h - 0.055), 0.006)


def tree(M, rng, x, y, z, h=0.5, mat="sage", clumps=5):
    at = frame(x, y, z)
    M.post("umber", at, 0, 0, 0, h * 0.55, h * 0.045, h * 0.03, 5, cap=False)
    for i in range(clumps):
        a, q = i * 2.4 + rng.random(), h * (0.10 + 0.17 * ((i * 37) % 10) / 10)
        M.ball(mat, at(math.cos(a) * q, math.sin(a) * q, h * (0.56 + 0.30 * ((i * 53) % 10) / 10)), h * rng.uniform(0.17, 0.24), sz=0.9, smooth=False)


@fine
def barrel(M, at, f, l, u, s=1.0, mat="#A8743F"):
    M.turned(mat, at, f, l, [(0.030 * s, u), (0.040 * s, u + 0.035 * s), (0.030 * s, u + 0.075 * s)], n=8)


@fine
def bale(M, at, f, l, u, sf=0.13, sl=0.10, su=0.09, mat="cream"):
    M.box(mat, at, f, l, u, sf, sl, su)
    M.box("rope", at, f, l, u, sf * 0.10, sl * 1.06, su * 1.05)


def heap(M, rng, at, f, l, u, r, h, mat="coal"):
    M.turned(mat, at, f, l, [(r, u), (r * 0.62, u + h * 0.55), (r * 0.16, u + h)], n=9, smooth=False)
    for _ in range(5):
        a, q = rng.uniform(0, 6.28), rng.uniform(0.5, 1.05)
        M.ball(mat, at(f + r * q * math.cos(a), l + r * q * math.sin(a), u + h * max(0, 1 - q) * 0.8), r * 0.14, smooth=False)


def planks(M, at, f, l, u, sf=0.42, sl=0.13, layers=3):
    for i in range(layers):
        M.box(("#C79F63", "#B98B4F")[i % 2], at, f + 0.01 * (-1) ** i, l, u + i * 0.026, sf, sl * (1 - 0.10 * i), 0.022)


def goods(M, rng, at, spots, u):
    for f, l in spots:
        kind = rng.randrange(4)
        if kind == 0:
            for df, dl in ((0, 0), (0.085, 0.01), (0.04, 0.075)):
                barrel(M, at, f + df, l + dl, u)
        elif kind == 1:
            bale(M, at, f, l, u)
            bale(M, at, f + 0.02, l + 0.11, u)
            bale(M, at, f + 0.01, l + 0.05, u + 0.09, mat="linen")
        elif kind == 2:
            M.box("#B98B55", at, f, l, u, 0.12, 0.10, 0.09)
            M.box("oak", at, f + 0.12, l + 0.02, u, 0.09, 0.09, 0.07)
        else:
            planks(M, at, f, l, u, 0.34, 0.12, 3)


@fine
def crane(M, x, y, z, face, h=0.70, reach=0.55, load="bale", mat="indigo"):
    """Swinging wharf crane: king post, jib, stay, winch and a load on the chain."""
    at = frame(x, y, z, face)
    M.post("limestone", at, 0, 0, 0, 0.05, 0.10, 0.09, 8)
    M.post(mat, at, 0, 0, 0.05, h * 0.72, 0.030, 0.022, 6)
    M.box("umber", at, -0.09, 0, 0.07, 0.14, 0.12, 0.10)
    M.post("iron", at, -0.02, 0.075, 0.09, 0.105, 0.045, 0.045, 8)
    tip = at(reach, 0, h)
    for l in (-0.03, 0.03):
        M.rod(mat, at(0.02, l, h * 0.18), tip, 0.011, 4)
    M.rod(mat, at(0, 0, h * 0.70), tip, 0.007)
    M.rod(mat, at(-0.13, 0, 0.12), at(0, 0, h * 0.70), 0.008)
    drop = at(reach, 0, h * 0.38)
    M.rod("iron", tip, drop, 0.004)
    lt = frame(*at(reach, 0, h * 0.38 - 0.09), face)
    if load == "bale":
        bale(M, lt, 0, 0, 0)
    elif load == "barrel":
        barrel(M, lt, 0, 0, 0)
    else:
        M.post("iron", lt, 0, 0, 0.02, 0.09, 0.032, 0.045, 8)


def flag(M, at, f, l, u, height, w, h, style="red", trail=-1.0, r=0.006):
    """Staff with a waving flag. style: red (ensign) | city | blue | gold | any colour name."""
    M.rod("umber", at(f, l, u), at(f, l, u + height), r, 4)
    M.ball("brass", at(f, l, u + height), r * 2)
    fld = {"red": "vermilion", "city": "cream", "blue": "indigo", "gold": "weld"}.get(style, style)
    n = 5
    wave = lambda k: 0.09 * w * math.sin(k / n * 2 * math.pi) * (0.4 + k / n)
    row = lambda v: [at(f + trail * w * k / n, l + wave(k), u + height - 0.01 - h * v - 0.10 * h * (k / n) ** 2) for k in range(n + 1)]
    M.loft(fld, [row(0), row(1)], closed=False, smooth=True)
    band = {"red": "indigo", "city": "vermilion", "blue": "cream", "gold": "madder"}.get(style)
    if not band:
        return
    with M.no_ink():
        for eps in (-0.004, 0.004):
            if style in ("red", "blue"):
                pts = [at(f + trail * w * k / n, l + wave(k) + eps, u + height - 0.01 - h * v) for k, v in ((0, 0), (2, 0), (2, 0.5), (0, 0.5))]
                M.face(band, pts)
            else:
                M.loft(band, [[at(f + trail * w * k / n, l + wave(k) + eps, u + height - 0.01 - h * v - 0.10 * h * (k / n) ** 2) for k in range(n + 1)] for v in (0.38, 0.62)], closed=False)
                M.loft(band, [[at(f + trail * w * k, l + eps, u + height - 0.01 - h * v) for v in (0, 1)] for k in (0.30, 0.46)], closed=False)


@fine
def railing(M, pts, z=0.0, h=0.10, step=0.12, mat="iron"):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(ln / step))
        M.rod(mat, (x0, y0, z + h * 0.85), (x1, y1, z + h * 0.85), 0.005)
        for i in range(n + 1):
            t = i / n
            p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            M.rod(mat, (*p, z), (*p, z + h), 0.005)


# ---------------------------------------------------------------------------------------------------------------------
# 1. Plan of the city: one planar subdivision, coloured by what lies there
# ---------------------------------------------------------------------------------------------------------------------
# tag: (priority, material, height above the terrain)
LAYERS = {
    "ground": (0, "ground", 0.0),
    "yard": (1, "yardsetts", 0.0), "garden": (1, "lawn", 0.0), "dirt": (1, "mud", 0.0), "gravelyard": (1, "#C8B791", 0.0),
    "court": (2, "flags", 0.0),
    "quay": (3, "flags", 0.0), "wharf": (3, "oak", 0.0),
    "lawn": (4, "lawn", 0.0), "moss": (4, "#76845A", 0.0), "plot": (4, "#9A7C57", 0.0), "market": (4, "yardsetts", 0.0),
    "path": (5, "#D6C6A0", 0.0),
    "bed": (6, "#6E8248", 0.0), "crop": (6, "#8FA052", 0.0), "crop2": (6, "#B7A24E", 0.0),
    "pond": (7, "#8FB0B4", 0.0),
    "puddle": (7, "#A3A79B", 0.0),
    "pave": (8, "flags", 0.024),
    "road": (9, "setts", 0.005),
    "dock": (10, None, 0.0),
    "river": (11, None, 0.0),
}
# Plain washes of colour on the ground; the lines belong to kerbs, quays and railed gardens
WASHES_ONLY = ("ground", "yard", "garden", "dirt", "gravelyard", "court", "puddle")


class Plan:
    def __init__(self):
        self.pts, self.polys, self.tags = [], [], []

    def poly(self, tag, pts):
        n = len(self.pts)
        self.pts.extend(pts)
        self.polys.append(list(range(n, n + len(pts))))
        self.tags.append(tag)

    def rect(self, tag, x0, y0, x1, y1):
        self.poly(tag, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def disc(self, tag, x, y, r, n=28, sy=1.0, turn=0.0):
        self.poly(tag, [(x + r * math.cos(turn + 2 * math.pi * i / n), y + r * sy * math.sin(turn + 2 * math.pi * i / n)) for i in range(n)])

    def ribbon(self, tag, pts, w, w_in=None):
        """Strip of half-width `w` along a polyline, cut into quads."""
        dirs = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
        dirs = [(dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)) for dx, dy in dirs]
        side = []
        for i, p in enumerate(pts):
            d0, d1 = dirs[max(0, i - 1)], dirs[min(len(dirs) - 1, i)]
            nx, ny = -(d0[1] + d1[1]), d0[0] + d1[0]
            m = math.hypot(nx, ny)
            nx, ny = nx / m, ny / m
            k = w / max(0.5, nx * -d1[1] + ny * d1[0])
            side.append(((p[0] + nx * k, p[1] + ny * k), (p[0] - nx * k, p[1] - ny * k)))
        for (a, b), (c, d) in zip(side, side[1:]):
            self.poly(tag, [b, d, c, a])

    def build(self, M):
        from mathutils import Vector
        from mathutils.geometry import delaunay_2d_cdt

        vs, _, fs, _, _, src = delaunay_2d_cdt([Vector(p) for p in self.pts], [], self.polys, 1, 1e-4, True)
        zs = [terrain_z_at(v.x, v.y) for v in vs]
        layers: Dict[str, list] = {}
        for f, ids in zip(fs, src):
            tag = max((self.tags[i] for i in ids), key=lambda t: LAYERS[t][0], default=None)
            if tag and LAYERS[tag][1]:
                layers.setdefault(tag, []).append(f)
        for tag, faces in layers.items():
            _, mat, up = LAYERS[tag]
            M.fine = tag in WASHES_ONLY
            used = {i: k for k, i in enumerate(sorted({i for f in faces for i in f}))}
            M.add(mat, [(vs[i].x, vs[i].y, zs[i] + up) for i in used], [tuple(used[i] for i in f) for f in faces])
            M.fine = False
            if tag == "pave":
                count: Dict[Tuple[int, int], int] = {}
                for f in faces:
                    for a, b in zip(f, f[1:] + f[:1]):
                        k = (min(a, b), max(a, b))
                        count[k] = count.get(k, 0) + 1
                for (a, b), n in count.items():
                    if n == 1:
                        M.face("limestone", [(vs[a].x, vs[a].y, zs[a] - 0.01), (vs[b].x, vs[b].y, zs[b] - 0.01), (vs[b].x, vs[b].y, zs[b] + up), (vs[a].x, vs[a].y, zs[a] + up)])


def _street_points(pts, step_flat=3.0, step_hill=1.5):
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        n = max(1, math.ceil(ln / (step_hill if max(y0, y1) > 10.5 else step_flat)))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
    return out


def _clip_visible(pts, pad=2.0):
    keep = [i for i, p in enumerate(pts) if _visible(*p, pad=pad)]
    return pts[max(0, keep[0] - 1): keep[-1] + 2] if keep else []


def _build_plan(M, rng):
    P = Plan()
    x_cuts = [LC.CITY_X_MIN + 4 * i for i in range(16)]
    y_cuts = [LC.CITY_Y_MIN, -17.0, -14.5, -13.0, -11.5, -6.0, 5.0, 10.5] + [10.5 + 1.15 * i for i in range(1, 11)] + [Y_FAR]
    for x0, x1 in zip(x_cuts, x_cuts[1:]):
        for y0, y1 in zip(y_cuts, y_cuts[1:]):
            P.rect("ground", x0, y0, x1, y1)
    xs = [p[0] for p in _RIVER_POLY[::3]] + [_RIVER_POLY[-1][0]]
    for x0, x1 in zip(xs, xs[1:]):
        P.poly("river", [_bank(x0, HW + WALL - 0.02, -1), _bank(x1, HW + WALL - 0.02, -1), _bank(x1, HW + WALL - 0.02, 1), _bank(x0, HW + WALL - 0.02, 1)])
        xm = (x0 + x1) / 2
        for side in (1, -1):
            if side < 0 and any(a < xm < b for a, b in BEACHES):
                continue
            tag = "wharf" if _bank_style(xm, side) == "timber" else "quay"
            P.poly(tag, [_bank(x0, HW + 0.1, side), _bank(x1, HW + 0.1, side), _bank(x1, HW + 0.52, side), _bank(x0, HW + 0.52, side)])
    for hw, pts in LC.STREETS:
        pp = _clip_visible(_street_points(pts))
        if len(pp) > 1:
            P.ribbon("road", pp, hw)
            P.ribbon("pave", pp, hw + PAVE_W)
    P.disc("road", *CIRCUS, 0.98, 32)
    P.disc("pave", *CIRCUS, 1.12, 32)
    for d in LC.DISTRICTS.values():
        P.disc("court", d.x, d.y, d.radius * 1.04)

    # Open spaces
    x0, y0, x1, y1 = OPEN_SPACES["square"]
    P.rect("path", x0, y0, x1, y1)
    cx, cy, g = (x0 + x1) / 2, (y0 + y1) / 2, 0.12
    for a, b in ((x0 + g, cx - 0.07), (cx + 0.07, x1 - g)):
        for c, d in ((y0 + g, cy - 0.07), (cy + 0.07, y1 - g)):
            P.rect("bed", a, c, b, d)
    P.disc("path", cx, cy, 0.24, 14)
    x0, y0, x1, y1 = OPEN_SPACES["churchyard"]
    P.rect("moss", x0, y0, x1, y1)
    P.ribbon("path", [(x0, y0 + 0.5), (x0 + 0.9, y0 + 0.7), (x0 + 1.3, y0 + 1.25), (x1, y0 + 1.4)], 0.07)
    x0, y0, x1, y1 = OPEN_SPACES["kew_parterre"]
    P.rect("lawn", x0, y0, x1, y1)
    P.ribbon("path", [(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], 0.06)
    P.rect("path", 0.28, y0, 0.52, y1)
    for i in range(7):
        bx = x0 + 0.28 + i * 0.53
        if abs(bx - 0.4) > 0.3:
            for by in (y0 + 0.17, y1 - 0.17):
                P.disc("bed", bx, by, 0.13, 10, 0.75)
    x0, y0, x1, y1 = OPEN_SPACES["greenwich_garden"]
    P.rect("lawn", x0, y0 + 0.35, x1, y1 - 0.1)
    P.ribbon("path", [(x0 + 0.5, y0 + 0.3), (x0 + 0.7, y0 + 1.2), (x0 + 0.4, y1 - 0.8), (x0 + 0.7, y1)], 0.06)
    x0, y0, x1, y1 = OPEN_SPACES["allotments"]
    P.rect("plot", x0, y0, x1, y1)
    for i in range(6):
        for j in range(3):
            ax, ay = x0 + 0.10 + i * 0.50, y0 + 0.80 + j * 0.60
            for k in range(4):
                P.rect(("crop", "crop2", "bed")[(i * 2 + j) % 3], ax + 0.03 + k * 0.095, ay, ax + 0.085 + k * 0.095, ay + 0.48)
    x0, y0, x1, y1 = OPEN_SPACES["park"]
    P.rect("lawn", x0, y0, x1, y1)
    P.disc("pond", x0 + 1.9, y0 + 1.5, 0.62, 18, 0.42)
    P.ribbon("path", [(x0, y0 + 0.8), (x0 + 1.0, y0 + 0.75), (x0 + 1.9, y0 + 0.95), (x1, y0 + 0.7)], 0.08)
    P.ribbon("path", [(x0 + 0.8, y0 + 0.75), (x0 + 0.9, y0 + 2.0), (x0 + 1.9, y0 + 2.6), (x0 + 2.2, y1)], 0.07)
    P.rect("market", *OPEN_SPACES["arena"])
    P.rect("yard", *OPEN_SPACES["dock"])
    P.rect("yard", *OPEN_SPACES["coal_wharf"])
    x0, y0, x1, y1 = OPEN_SPACES["boatyard"]
    P.rect("dirt", x0, y0, x1, y1)
    P.rect("dirt", 10.9, -4.6, 14.2, -3.0)
    P.rect("dock", *DOCK)
    P.rect("dock", DOCK_GATE[0], DOCK[3] - 0.1, DOCK_GATE[1], -2.6)

    # Back yards, gardens and trodden earth in the blocks between the streets, and puddles in the ruts
    for _ in range(260):
        x, y = rng.uniform(-18, 18), rng.uniform(-12.5, 14)
        if not _visible(x, y) or in_open_space(x, y, 0.2):
            continue
        w, d = rng.uniform(0.3, 0.9), rng.uniform(0.25, 0.7)
        P.rect(rng.choice(("yard", "yard", "garden", "garden", "dirt", "gravelyard")), x - w, y - d, x + w, y + d)
    for _ in range(90):
        x, y = rng.uniform(-13, 14), rng.uniform(-12, 9)
        if _visible(x, y) and LC.street_distance(x, y) > -0.12 and not any(math.hypot(x - d.x, y - d.y) < d.radius * 1.1 for d in LC.DISTRICTS.values()):
            n, r = 9, rng.uniform(0.04, 0.10)
            P.poly("puddle", [(x + r * 1.5 * math.cos(2 * math.pi * i / n) * rng.uniform(0.75, 1.1), y + r * 0.7 * math.sin(2 * math.pi * i / n) * rng.uniform(0.75, 1.1)) for i in range(n)])
    P.build(M)


# ---------------------------------------------------------------------------------------------------------------------
# 2. River: water, walls, foreshore and wharves
# ---------------------------------------------------------------------------------------------------------------------
def _bank_style(x, side):
    if side > 0:
        return "timber" if x < -8.9 or x > 11.0 else "stone"
    return "timber" if -4.0 < x < 2.55 or 5.3 < x < 6.5 or x > 10.5 or x < -9.9 else "stone"


def _xs(x0, x1, step=0.5):
    n = max(1, math.ceil((x1 - x0) / step))
    return [x0 + (x1 - x0) * i / n for i in range(n + 1)]


def _bank_loft(M, mat, x0, x1, side, profile, closed=True, step=0.5):
    """Extrude a `(offset, z)` cross-section along the bank."""
    rings = [[(*_bank(x, off, side), z) for off, z in profile] for x in _xs(x0, x1, step)]
    M.loft(mat, rings, closed=closed, caps=(closed, closed))


def _build_water(coll, materials, boats):
    import bpy

    bridges = (LC.TOWER_BRIDGE_X, LC.LONDON_BRIDGE_X, LC.WESTMINSTER_BRIDGE_X)
    xs = _xs(-30, -14, 1.0)[:-1] + _xs(-14, 14.6, 0.15)[:-1] + _xs(14.6, 30, 1.0)
    lats = [-(HW + 0.08) + (2 * HW + 0.16) * j / 24 for j in range(25)]
    local = []
    for x, y, face, L, B, moving in boats:
        a = math.radians(face)
        local.append((x, y, math.cos(a), math.sin(a), L, B, moving))

    def tone(x, y, lat):
        t = 0.60 + 0.10 * math.sin(lat * 5.2 + 1.3 * math.sin(x * 0.55)) + 0.05 * math.sin(x * 2.1 + lat * 9)
        t -= 0.42 * max(0.0, 1 - (HW - lat) / 0.34)
        t -= 0.34 * max(0.0, 1 - (HW + lat) / 0.42)
        for bx in bridges:
            d = abs(x - 0.10 - bx)
            if d < 0.95:
                t -= 0.34 * (1 - max(0.0, d - 0.35) / 0.60)
        for bx, by, ca, sa, L, B, moving in local:
            dx, dy = x - bx, y - by
            if abs(dx) > L * 2.2 or abs(dy) > L * 2.2:
                continue
            f, l = dx * ca + dy * sa, -dx * sa + dy * ca
            # Reflection below the hull, drawn towards the viewer
            f2, l2 = dx * ca + (dy + 0.13) * sa, -dx * sa + (dy + 0.13) * ca
            q = (f2 / (L * 0.56)) ** 2 + (l2 / (B * 0.5 + 0.13)) ** 2
            if q < 1:
                t -= 0.40 * (1 - q) ** 0.5
            if moving and f < -L * 0.30:
                b = -f - L * 0.30
                if b < L * 1.1:
                    arm = abs(abs(l) - B * 0.35 - b * 0.20)
                    t += 0.55 * moving * max(0.0, 1 - arm / 0.10) * (1 - b / (L * 1.1))
                    if abs(l) < B * 0.4:
                        t += 0.22 * moving * (1 - b / (L * 1.1))
        return max(0.0, min(1.0, t))

    def sheet(name, rows, tones):
        n = len(rows[0])
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([p for r in rows for p in r], [], [(r * n + i, (r + 1) * n + i, (r + 1) * n + i + 1, r * n + i + 1) for r in range(len(rows) - 1) for i in range(n - 1)])
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", tones)
        mesh.materials.append(materials("thames"))
        LC.link_only(bpy.data.objects.new(name, mesh), coll)

    rows, tones = [], []
    for x in xs:
        row = []
        for lat in lats:
            px, py = _bank(x, lat, 1)
            row.append((px, py, ZW + 0.006 * math.sin(px * 2.4 + py * 1.6)))
            tones.append(tone(px, py, lat))
        rows.append(row)
    sheet("LDN_ThamesWater", rows, tones)
    x0, y0, x1, y1 = DOCK
    rows = [[(x, y, ZW + 0.03) for y in _xs(y0 - 0.02, y1 + 0.02, 0.2)] for x in _xs(x0 - 0.02, x1 + 0.02, 0.2)]
    sheet("LDN_DockWater", rows, [0.32 + 0.14 * math.sin(p[1] * 9) for r in rows for p in r])
    rows = [[(x, y, ZW + 0.03) for y in (y1, -3.1, -2.70)] for x in (DOCK_GATE[0] - 0.02, DOCK_GATE[1] + 0.02)]
    sheet("LDN_DockGateWater", rows, [0.35] * 6)


def _ripples(M, rng, boats):
    """Short engraved strokes in the open water, in nests of two to four."""
    n = 0
    while n < 80:
        x, lat = rng.uniform(-12.8, 13.6), rng.uniform(-1.6, 1.5)
        y = _river_y(x) + lat
        if any(abs(x - bx) < 0.55 for bx in (LC.TOWER_BRIDGE_X, LC.LONDON_BRIDGE_X, LC.WESTMINSTER_BRIDGE_X)):
            continue
        if any(math.hypot(x - b[0], y - b[1]) < b[3] * 0.5 + 0.12 for b in boats):
            continue
        n += 1
        for i in range(rng.randrange(2, 5)):
            w, dy, dx = rng.uniform(0.10, 0.26), i * 0.055, rng.uniform(-0.05, 0.05)
            up = [(x + dx + w * (k / 4 - 0.5), y + dy + 0.018 * math.sin(k / 4 * math.pi), ZW + 0.010) for k in range(5)]
            dn = [(p[0], p[1] - 0.010 * math.sin(k / 4 * math.pi), p[2]) for k, p in enumerate(up)]
            with M.no_ink():
                M.loft("#48626C" if i % 2 else "#E4E7D8", [up, dn], closed=False)


def _build_banks(M, rng):
    top, bed = LC.EMBANKMENT_TOP_Z, LC.THAMES_BED_Z
    runs = {1: [(-30, -8.9), (-8.9, 11.0), (11.0, 30)], -1: [(-30, -13.9), (-10.0, -4.0), (-4.0, 2.55), (2.55, 5.3), (5.3, 6.5), (6.5, DOCK_GATE[0]), (DOCK_GATE[1], 10.5), (10.5, 10.9), (14.4, 30)]}
    for side, spans in runs.items():
        for x0, x1 in spans:
            stone = _bank_style((x0 + x1) / 2, side) == "stone"
            step = 2.0 if x0 < -14.5 or x1 > 14.5 else 0.5
            if stone:
                _bank_loft(M, "limestone", x0, x1, side, [(HW, bed), (HW, top - 0.035), (HW + WALL, top - 0.035), (HW + WALL, bed)], step=step)
                _bank_loft(M, "sandstone", x0, x1, side, [(HW - 0.03, top - 0.035), (HW - 0.03, top), (HW + WALL + 0.01, top), (HW + WALL + 0.01, top - 0.035)], step=step)
                if side > 0:
                    _bank_loft(M, "sandstone", x0, x1, side, [(HW - 0.015, -0.10), (HW - 0.015, -0.085), (HW + 0.01, -0.085), (HW + 0.01, -0.10)], step=step)
                    _bank_loft(M, "moss", x0, x1, side, [(HW - 0.008, ZW), (HW - 0.008, ZW + 0.045), (HW + 0.01, ZW + 0.045), (HW + 0.01, ZW)], step=step)
            else:
                _bank_loft(M, "#6F5439", x0, x1, side, [(HW + 0.02, bed), (HW + 0.02, 0.0), (HW + WALL, 0.0), (HW + WALL, bed)], step=step)
                _bank_loft(M, "oak", x0, x1, side, [(HW - 0.03, -0.02), (HW - 0.03, 0.015), (HW + WALL + 0.02, 0.015), (HW + WALL + 0.02, -0.02)], step=step)
                for x in _xs(max(x0, -14.2) + 0.08, min(x1, 14.4) - 0.08, 0.24):
                    at = frame(*_bank(x, HW - 0.01, side), 0)
                    M.post("umber", at, 0, 0, bed, 0.045, 0.022, 0.020, 5, smooth=False)

    # North wall: buttresses, drain arches, mooring rings, lamps and stairs
    x = -8.6
    while x < 10.9:
        if not any(abs(x - b) < 0.75 for b in (LC.TOWER_BRIDGE_X, LC.LONDON_BRIDGE_X, LC.WESTMINSTER_BRIDGE_X)):
            at = frame(*_bank(x, HW - 0.01, 1), 0, _river_angle(x))
            M.box("limestone", at, 0, 0, ZW - 0.05, 0.13, 0.08, 0.33, top=0.9)
            M.box("sandstone", at, 0, 0, top - 0.01, 0.15, 0.12, 0.03)
            for df in (0.28, 0.56):
                M.post("iron", frame(*at(df, -0.012, 0), 0), 0, 0, -0.135, -0.11, 0.020, 0.020, 6)
        x += 0.95
    for x in (-3.15, 0.95, 5.9, 8.0):
        cx, cy = _bank(x, HW - 0.012, 1)
        M.face("coal", [(cx + 0.075 * math.cos(math.pi * i / 8), cy, -0.20 + 0.085 * math.sin(math.pi * i / 8)) for i in range(9)])
    for x, w, n in ((9.2, 0.95, 6), (2.15, 0.42, 6), (-1.45, 0.42, 6), (-6.0, 0.36, 5)):
        at = frame(*_bank(x, HW, 1), 0, _river_angle(x) - 90)
        for i in range(n):
            M.box("limestone", at, 0.03 + 0.055 * i, 0, bed, 0.06, w, top - 0.045 * (i + 1) - bed)
        for l in (-w / 2 - 0.04, w / 2 + 0.04):
            M.box("sandstone", at, 0.16, l, bed, 0.36, 0.07, top + 0.03 - bed)
            lamp(M, *at(0.28, l, top + 0.03), 0.26)

    for side, x0, x1 in ((1, -3.9, -0.85), (1, 0.45, 6.2), (1, 7.4, 10.9), (-1, -9.5, -5.3), (-1, 2.65, 5.25), (-1, 7.45, 8.5), (-1, 9.5, 10.5)):
        pts = [_bank(x, HW + 0.13, side) for x in _xs(x0, x1, 0.5)]
        railing(M, pts, top, 0.075, 0.125)
        for x in _xs(x0 + 0.2, x1 - 0.2, 0.95):
            lamp(M, *_bank(x, HW + 0.26, side), 0.0, 0.36 if side > 0 else 0.30)
    for x in (-3.55, -2.85, -2.2, -1.1, 3.1, 3.75, 4.4, 5.05, 5.7, 7.5, 10.7):
        tree(M, rng, *_bank(x + 0.12, HW + 0.40, 1), 0.0, rng.uniform(0.46, 0.56))
    for x in (-9.3, -8.6, -5.7, 2.95, 5.1, 7.6):
        tree(M, rng, *_bank(x, HW + 0.42, -1), 0.0, rng.uniform(0.36, 0.44), "moss")

    # Foreshore
    for x0, x1 in BEACHES:
        rings = []
        for k, x in enumerate(_xs(x0, x1, 0.25)):
            end = min(1.0, min(x - x0, x1 - x) / 0.5 + 0.35)
            reach = (0.75 + 0.16 * math.sin(k * 1.3) + 0.08 * math.sin(k * 2.9)) * end
            rings.append([(*_bank(x, HW + WALL + 0.02, -1), 0.0), (*_bank(x, HW - reach * 0.35, -1), -0.09), (*_bank(x, HW - reach, -1), ZW - 0.03)])
        M.loft("mud", rings, closed=False, smooth=True)
    rings = []
    for k, x in enumerate(_xs(-3.85, -0.75, 0.2)):
        reach = 0.42 + 0.13 * math.sin(k * 1.1) + 0.07 * math.sin(k * 2.7)
        rings.append([(*_bank(x, HW + 0.02, 1), ZW + 0.07), (*_bank(x, HW - reach, 1), ZW - 0.02)])
    M.loft("mud", rings, closed=False, smooth=True)

    # North wharves with cranes and goods
    for x, face, load, mat in ((-12.6, -80, "bale", "indigo"), (-10.0, -100, "barrel", "madder"), (12.35, -75, "bale", "moss"), (13.7, -100, "bucket", "indigo")):
        crane(M, *_bank(x, HW + 0.22, 1), 0.01, face, 0.72, 0.62, load, mat)
    for x in _xs(-13.6, -9.7, 0.42) + _xs(12.0, 14.2, 0.42):
        if rng.random() < 0.85:
            goods(M, rng, frame(*_bank(x, HW + 0.36, 1), 0.0, _river_angle(x)), [(0, 0)], 0.0)
        anybody(M, rng, *_bank(x + 0.2, HW + 0.18, 1), 0.015, rng.uniform(0, 360))
    for x in (-8.1, -7.5, -6.7):
        at = frame(*_bank(x, HW + 0.20, 1), 0.0, 0)
        for i, m in enumerate(("cream", "linen")):
            bale(M, at, 0.14 * i, 0, 0.0, mat=m)
        person(M, *at(-0.12, 0, 0), 0, "indigo", "cap", S, "work")

    # Steamboat pier: a pontoon with a striped shelter and two gangways
    px = 4.35
    at = frame(*_bank(px, HW - 0.42, 1), ZW, _river_angle(px))
    M.box("#7E5E3D", at, 0, 0, -0.04, 1.75, 0.34, 0.11)
    M.box("oak", at, 0, 0, 0.07, 1.80, 0.38, 0.02)
    for f in (-0.62, 0.62):
        gx, gy, gz = at(f, 0.17, 0.09)
        ex, ey = _bank(px + f, HW + 0.02, 1)
        M.face("oak", [(gx - 0.07, gy, gz), (gx + 0.07, gy, gz), (ex + 0.07, ey, top), (ex - 0.07, ey, top)])
        for d in (-0.07, 0.07):
            M.rod("cream", (gx + d, gy, gz + 0.09), (ex + d, ey, top + 0.09), 0.005)
    for i in range(6):
        M.cloth(("cream", "vermilion")[i % 2], at(-0.36 + 0.12 * i, -0.13, 0.27), at(-0.24 + 0.12 * i, -0.13, 0.27), at(-0.24 + 0.12 * i, 0.13, 0.33), at(-0.36 + 0.12 * i, 0.13, 0.33), nu=1, nv=1, smooth=False)
    for f in (-0.36, 0.36):
        for l in (-0.13, 0.13):
            M.rod("umber", at(f, l, 0.09), at(f, l, 0.30), 0.007)
    for f in (-0.86, 0.86):
        flag(M, at, f, 0.12, 0.09, 0.34, 0.16, 0.10, "blue" if f < 0 else "red")
    for i in range(13):
        anybody(M, rng, *at(-0.78 + 0.125 * i + rng.uniform(-0.03, 0.03), rng.uniform(-0.12, 0.1), 0.09), rng.uniform(230, 310), S_RIVER * 0.94)

    # South wharves: jetties, low cranes, coal
    for x, ln, w in ((-1.15, 0.72, 0.26), (0.62, 0.62, 0.30), (2.12, 0.62, 0.26)):
        at = frame(*_bank(x, HW + 0.02, -1), 0.0, 90)
        M.box("oak", at, ln / 2, 0, -0.03, ln, w, 0.03)
        for f in (0.15, ln * 0.55, ln - 0.03):
            for l in (-w / 2, w / 2):
                M.post("umber", at, f, l, bed, 0.05, 0.022, 0.020, 5, smooth=False)
        goods(M, rng, at, [(ln * 0.75, -0.04)], 0.0)
        for f in (0.2, 0.42):
            person(M, *at(f, 0.05, 0), rng.choice((0, 180)), rng.choice(COATS), "cap", S, "work")
    for x in _xs(-3.7, -1.6, 0.42):
        goods(M, rng, frame(*_bank(x, HW + 0.34, -1), 0.0), [(0, 0)], 0.0)
        person(M, *_bank(x + 0.2, HW + 0.2, -1), 0.015, rng.uniform(0, 360), rng.choice(COATS), "cap", S, "work")
    crane(M, *_bank(2.45, HW + 0.24, -1), 0.0, 105, 0.46, 0.50, "barrel", "madder")
    crane(M, *_bank(5.75, HW + 0.24, -1), 0.0, 80, 0.48, 0.55, "bucket", "indigo")
    at = frame(0, 0, 0)
    for x, y, r, h in ((5.72, -3.55, 0.24, 0.20), (6.18, -3.80, 0.20, 0.17), (5.78, -4.25, 0.27, 0.23), (6.12, -4.75, 0.22, 0.18)):
        heap(M, rng, at, x, y, 0, r, h)
    for x, y, f in ((6.0, -3.45, 200), (5.52, -3.95, 40), (6.1, -4.25, 180), (5.75, -4.75, 10), (5.62, -3.10, 90)):
        person(M, x, y, 0, f, rng.choice(COATS), "cap", S, "work")

    # Boatyard: a wherry in frame on the slip, timber stacks, a tar cauldron and boats drawn up
    at = frame(-11.6, -4.05, 0.02, 78)
    for f in _xs(-0.75, 0.75, 0.15):
        w = 0.26 * (1 - (abs(f) / 0.95) ** 2.2)
        with M.no_ink():
            M.loft("#D0A868", [[at(f + d, w * math.sin(a), 0.07 + 0.30 * (1 - math.cos(a)) * 0.9) for d in (-0.012, 0.012)] for a in [(-1.25 + 2.5 * i / 8) for i in range(9)]], closed=False)
    M.rod("umber", at(-0.85, 0, 0.05), at(0.85, 0, 0.05), 0.022, 4)
    for u, k in ((0.13, 0.62), (0.22, 0.85), (0.32, 0.97)):
        for sgn in (-1, 1):
            pts = [at(f, sgn * 0.262 * k * (1 - (abs(f) / 0.95) ** 2.2), u) for f in _xs(-0.78, 0.78, 0.26)]
            for p, q in zip(pts, pts[1:]):
                M.rod("#B98B4F", p, q, 0.010, 4)
    for f, l, t in ((-0.4, 0.42, 180 + 78 + 90), (0.3, 0.42, 78 - 90), (0.1, -0.44, 78 + 90)):
        person(M, *at(f, l, 0), t, rng.choice(COATS), "cap", S, "work")
    at = frame(0, 0, 0)
    for x, y in ((-12.7, -4.3), (-12.65, -4.75), (-10.6, -4.9), (-13.1, -5.3)):
        planks(M, frame(x, y, 0, rng.uniform(-12, 12)), 0, 0, 0, 0.62, 0.22, 5)
    M.turned("iron", at, -10.75, -4.2, [(0.05, 0.03), (0.075, 0.08), (0.07, 0.13)], n=8)


def _build_dock(M, rng, fleet):
    x0, y0, x1, y1 = DOCK
    bed, w = -0.50, 0.10
    at = frame(0, 0, 0)
    walls = [(x0 - w, y0 - w, x1 + w, y0), (x0 - w, y0, x0, y1), (x1, y0, x1 + w, y1), (x0 - w, y1, DOCK_GATE[0], y1 + w), (DOCK_GATE[1], y1, x1 + w, y1 + w),
             (DOCK_GATE[0] - w, y1 + w, DOCK_GATE[0], -2.86), (DOCK_GATE[1], y1 + w, DOCK_GATE[1] + w, -2.86)]
    for a, b, c, d in walls:
        M.box("limestone", at, (a + c) / 2, (b + d) / 2, bed, c - a, d - b, 0.03 - bed)
    for sgn, gx in ((1, DOCK_GATE[0]), (-1, DOCK_GATE[1])):
        M.loft("#5B4A38", [[(gx, -3.36, z), (gx + sgn * 0.24, -3.18, z), (gx + sgn * 0.24, -3.14, z), (gx, -3.32, z)] for z in (bed, -0.03)], caps=(False, True))
        M.rod("cream", (gx - sgn * 0.05, -3.33, 0.02), (gx + sgn * 0.22, -3.17, 0.02), 0.010, 4)
    railing(M, [(x0 - 0.42, y0 - 0.32), (x1 + 0.36, y0 - 0.32)], 0, 0.09, 0.14)
    crane(M, x1 + 0.22, -4.55, 0.02, 180, 0.46, 0.42, "bale", "moss")
    crane(M, x0 - 0.24, -3.95, 0.02, 0, 0.46, 0.42, "barrel", "madder")
    goods(M, rng, at, [(x0 + 0.25, y0 - 0.22), (x0 + 0.75, y0 - 0.24), (x0 + 1.25, y0 - 0.2), (x0 + 1.72, y0 - 0.22), (x0 - 0.33, -4.55), (x0 - 0.30, -3.45), (x1 + 0.2, -3.75), (x1 + 0.2, -5.05), (8.15, -3.22), (9.75, -3.24)], 0.0)
    for _ in range(16):
        s = rng.random()
        x, y = (rng.uniform(x0, x1), y0 - 0.14) if s < 0.5 else ((rng.choice((x0 - 0.16, x1 + 0.13)), rng.uniform(y0, y1)))
        person(M, x, y, 0.03, rng.uniform(0, 360), rng.choice(COATS), rng.choice(("cap", "cap", "bowler")), S, rng.choice(("work", "walk", "stand")))
    zd = ZW + 0.03
    fleet.lighter(8.75, y0 + 0.26, 0, 1.20, "bales", "madder", z=zd)
    fleet.lighter(8.55, -3.80, 184, 1.05, "timber", "moss", z=zd)
    fleet.lighter(9.72, -4.15, 91, 1.05, "barrels", "indigo", z=zd)
    fleet.wherry(9.15, -4.28, 25, "cream", 2, z=zd)


# ---------------------------------------------------------------------------------------------------------------------
# 3. Fleet
# ---------------------------------------------------------------------------------------------------------------------
class Fleet:
    def __init__(self, M, rng):
        self.M, self.rng = M, rng
        self.boats: List[Tuple[float, float, float, float, float, float]] = []

    def _launch(self, x, y, face, L, B, moving, z):
        if z is None:
            self.boats.append((x, y, face, L, B, moving))
        return frame(x, y, ZW if z is None else z, face)

    def hull(self, at, L, B, H, bands, bow=0.04, stern=0.02, p=2.6, transom=0.25, floor=None, deck="oak", gun="oak", n=10, rake=0.03):
        """Hull with planked bands `[(material, top fraction), ...]` from the waterline up, a gunwale and a deck."""
        M = self.M
        ts = [-0.5 + i / n for i in range(n + 1)]
        width = lambda t: B / 2 * max(transom if t < 0 else 0.03, (1 - abs(2 * t) ** p) ** 0.75)
        rail = lambda t: H + bow * max(0.0, 2 * t) ** 2.6 + stern * max(0.0, -2 * t) ** 2.6
        # `k` runs from the waterline (0) to the rail (1); the sides flare outwards
        pt = lambda t, k, sgn, w=1.0: at(t * L * (1 - rake * (1 - k)), sgn * width(t) * (0.76 + 0.24 * k) * w, -0.03 + (rail(t) + 0.03) * k)
        lo = 0.0
        broad = max(b - a for a, b in zip([0.0] + [h for _, h in bands], [h for _, h in bands]))
        for mat, hi in bands:
            # Only the broadest strake is outlined, or the lines would swallow the paint
            with contextlib.nullcontext() if hi - lo > broad - 1e-6 else M.no_ink():
                for sgn in (-1, 1):
                    M.loft(mat, [[pt(t, lo, sgn), pt(t, hi, sgn)] for t in ts], closed=False, smooth=True)
                M.face(mat, [pt(-0.5, lo, -1), pt(-0.5, lo, 1), pt(-0.5, hi, 1), pt(-0.5, hi, -1)])
            lo = hi
        fl = H * 0.45 if floor is None else floor
        with M.no_ink():
            for sgn in (-1, 1):
                M.loft(gun, [[pt(t, 1, sgn, 1.04), pt(t, 1, sgn, 0.82)] for t in ts], closed=False)
                M.loft("#8A6A4A", [[pt(t, 1, sgn, 0.82), at(t * L * 0.97, sgn * width(t) * 0.80, fl + (rail(t) - H) * 0.7)] for t in ts], closed=False)
            M.loft(deck, [[at(t * L * 0.97, -width(t) * 0.80, fl + (rail(t) - H) * 0.7), at(t * L * 0.97, width(t) * 0.80, fl + (rail(t) - H) * 0.7)] for t in ts], closed=False)
        return width, rail

    def oar(self, at, f, sgn, b, u, out, sweep=-0.06, mat="cream", r=0.0055, dip=-0.005):
        tip = at(f + sweep, sgn * (b + out), dip)
        self.M.rod(mat, at(f + 0.02, sgn * (b - 0.05), u + 0.02), tip, r)
        a, c = at(f + sweep * 0.72, sgn * (b + out * 0.74), dip + 0.012), tip
        n = at(0.016, 0, 0)
        o = at(0, 0, 0)
        d = (n[0] - o[0], n[1] - o[1], 0.004)
        with self.M.no_ink():
            self.M.face(mat, [(a[0] - d[0], a[1] - d[1], a[2]), (a[0] + d[0], a[1] + d[1], a[2]), (c[0] + d[0], c[1] + d[1], c[2]), (c[0] - d[0], c[1] - d[1], c[2])])

    def state_barge(self, x, y, face, hull="madder", livery="vermilion", ensign="red", bow_flag="city", cabin="cream", L=2.75, pairs=9):
        """Livery company barge: gilded hull, liveried oarsmen, glazed cabin with guests on its roof."""
        M, rng = self.M, self.rng
        at = self._launch(x, y, face, L, 0.62, 0.8, None)
        B, H = 0.38, 0.125
        self.hull(at, L, B, H, [(hull, 0.62), ("weld", 0.84), (hull, 1.0)], bow=0.13, stern=0.10, p=3.2, transom=0.45, gun="brass", floor=0.05)
        # Prow scroll and stern carving
        M.turned("brass", frame(*at(L * 0.495, 0, 0.20), face), 0, 0, [(0.012, 0), (0.030, 0.035), (0.012, 0.07), (0.022, 0.09)], n=6)
        M.box("brass", at, -L * 0.49, 0, 0.12, 0.05, 0.16, 0.14, top=0.6)
        # Cabin
        c0, c1, w = -L * 0.44, -L * 0.13, B * 0.80
        cm, cl = (c0 + c1) / 2, c1 - c0
        M.box(hull, at, cm, 0, 0.05, cl, w, 0.075)
        M.box("#33465A", at, cm, 0, 0.125, cl * 0.98, w * 0.96, 0.095)
        with M.no_ink():
            for i in range(7):
                M.box(cabin, at, c0 + 0.012 + (cl - 0.024) * i / 6, 0, 0.125, 0.026, w * 1.0, 0.095)
            M.box("brass", at, cm, 0, 0.215, cl + 0.05, w + 0.05, 0.025)
        M.box(cabin, at, cm, 0, 0.24, cl + 0.02, w + 0.02, 0.016)
        for l in (-w / 2, w / 2):
            M.rod("brass", at(c0, l, 0.30), at(c1, l, 0.30), 0.005)
            for i in range(6):
                M.rod("brass", at(c0 + cl * i / 5, l, 0.25), at(c0 + cl * i / 5, l, 0.30), 0.005)
        for i in range(7):
            f, l = c0 + 0.06 + (cl - 0.12) * i / 6, (0.055, -0.06, 0.01)[i % 3]
            lady = i % 3 == 1
            person(M, *at(f, l, 0.256), face + rng.uniform(-70, 70), rng.choice(DRESSES) if lady else rng.choice(("vermilion", "indigo", "plum", "umber")), "bonnet" if lady else "topper", S_RIVER, "stand", skirt=lady)
        # Oarsmen look astern
        f0, f1 = -L * 0.08, L * 0.36
        for i in range(pairs):
            f = f0 + (f1 - f0) * i / (pairs - 1)
            for sgn in (-1, 1):
                person(M, *at(f + 0.03, sgn * 0.075, 0.085), face + 180, livery, "cocked", S_RIVER * 0.95, "row", far=True)
                self.oar(at, f, sgn, B * 0.5, 0.10, 0.30, -0.10, "cream", 0.006)
        person(M, *at(L * 0.42, 0, 0.09), face, livery, "cocked", S_RIVER, "stand")
        person(M, *at(-L * 0.465, 0, 0.12), face, livery, "cocked", S_RIVER, "work")
        flag(M, at, -L * 0.485, 0, 0.18, 0.74, 0.62, 0.36, ensign, r=0.009)
        flag(M, at, c1 - 0.02, 0, 0.25, 0.56, 0.40, 0.24, "gold", r=0.007)
        flag(M, at, L * 0.455, 0, 0.12, 0.54, 0.42, 0.26, bow_flag, r=0.007)

    def wherry(self, x, y, face, hull="madder", people=3, L=0.72, z=None, moving=0.5, sail=False):
        M, rng = self.M, self.rng
        at = self._launch(x, y, face, L, 0.24, moving, z)
        self.hull(at, L, 0.20, 0.062, [(hull, 1.0)], bow=0.045, stern=0.035, p=2.2, transom=0.10, floor=0.028, n=8, deck="#A98458")
        rowers = 1 if people <= 3 else 2
        for i in range(rowers):
            f = 0.12 - 0.17 * i
            person(M, *at(f, 0, 0.055), face + 180, rng.choice(("cream", "madder", "indigo", "moss")), rng.choice(("cap", "boater")), S_RIVER, "row")
            for sgn in (-1, 1):
                self.oar(at, f - 0.05, sgn, 0.09, 0.06, 0.22)
        for i in range(people - rowers):
            f = (-0.12 if rowers == 1 else -0.22) - 0.09 * (i // 2)
            if i == people - rowers - 1 and people > 3:
                f = 0.25
            lady = rng.random() < 0.4
            person(M, *at(f, (0.045 if i % 2 else -0.045) if people > 2 else 0, 0.055), face + rng.uniform(-40, 40), rng.choice(DRESSES if lady else COATS), "bonnet" if lady else rng.choice(("topper", "topper", "bowler")), S_RIVER, "sit",
                   parasol=rng.choice(("rose", "cream", "weld")) if lady and rng.random() < 0.5 else None)
        if sail:
            M.rod("umber", at(0.12, 0, 0.03), at(0.10, 0, 0.62), 0.007, 4)
            M.cloth("cream", at(0.11, 0, 0.12), at(-0.24, 0.05, 0.14), at(-0.20, 0.03, 0.54), at(0.10, 0, 0.50), belly=(0, 0, 0))

    def lighter(self, x, y, face, L=1.15, load="coal", hull="#5B4A3A", z=None, moving=0.0, men=1):
        M, rng = self.M, self.rng
        at = self._launch(x, y, face, L, 0.34, moving, z)
        self.hull(at, L, 0.33, 0.085, [("#4C3F33", 0.55), (hull, 1.0)], bow=0.03, stern=0.03, p=7.0, transom=0.62, floor=0.045, n=8, gun="tan")
        for f in _xs(-L * 0.30, L * 0.26, 0.20):
            if load == "coal":
                M.turned("coal", at, f, 0, [(0.13, 0.05), (0.08, 0.11), (0.02, 0.15)], n=8, smooth=False)
            elif load == "bales":
                for l in (-0.065, 0.065):
                    bale(M, at, f, l, 0.05, 0.16, 0.115, 0.085, "cream" if l > 0 else "linen")
                if abs(f) < L * 0.2:
                    bale(M, at, f + 0.05, 0, 0.135, 0.16, 0.12, 0.08)
            elif load == "barrels":
                for l in (-0.075, 0.015, 0.10):
                    barrel(M, at, f, l, 0.05, 1.05)
            elif load == "crates":
                M.box("#B98B55", at, f, 0.05, 0.05, 0.13, 0.12, 0.10)
                M.box("oak", at, f + 0.01, -0.07, 0.05, 0.12, 0.10, 0.07)
        if load == "timber":
            planks(M, at, 0, 0.06, 0.05, L * 0.66, 0.11, 5)
            planks(M, at, 0.02, -0.075, 0.05, L * 0.62, 0.10, 4)
        elif load == "hay":
            M.box("#D9B963", at, -0.02, 0, 0.05, L * 0.66, 0.30, 0.17, top=1.08)
            M.box("#CDA94F", at, -0.02, 0, 0.22, L * 0.66, 0.31, 0.10, top=0.55, topf=0.85)
        for i in range(men):
            f = -L * 0.42 if i == 0 else L * 0.40
            person(M, *at(f, 0.02, 0.055), face + (0 if i == 0 else 180), rng.choice(COATS), "cap", S_RIVER, "work")
            M.rod("tan", at(f + 0.05, 0.03, 0.22), at(f - 0.16, 0.24, -0.02), 0.006)

    def sailing_barge(self, x, y, face, hull="#3E4A52", sail="#A8573A", swing=1, L=1.50, scale=1.0, topsail=True):
        """Thames spritsail barge: flat hull, leeboards, and a tan mainsail held out by its long sprit."""
        M = self.M
        at0 = self._launch(x, y, face, L, 0.36, 0.6, None)
        at = at0
        self.hull(at, L, 0.34, 0.12, [(hull, 0.60), ("cream", 0.72), (hull, 1.0)], bow=0.07, stern=0.05, p=4.5, transom=0.6, floor=0.07, gun="weld")
        M.box("#8E7450", at, -0.16, 0, 0.07, 0.44, 0.20, 0.055)
        M.box("#8E7450", at, 0.36, 0, 0.07, 0.20, 0.18, 0.05)
        for sgn in (-1, 1):
            M.face("umber", [at(0.10, sgn * 0.180, 0.11), at(-0.16, sgn * 0.185, 0.10), at(-0.24, sgn * 0.20, -0.02), at(0.06, sgn * 0.19, -0.02)])
        k = scale
        off = 0.10 * swing
        mast, top = 0.80 * k, 1.18 * k
        m = lambda u: at(0.18, 0, u)
        M.rod("oak", m(0.05), m(mast), 0.012, 5)
        M.rod("oak", m(mast - 0.05), m(top), 0.007, 4)
        peak = at(-0.52, off * 2.0, 0.98 * k)
        M.rod("oak", at(0.17, 0.01, 0.16), peak, 0.009, 4)
        M.cloth(sail, m(0.17), at(-0.56, off * 1.6, 0.18), peak, m(mast - 0.03), belly=(0, 0.09 * swing, 0))
        if topsail:
            M.cloth(sail, m(mast), peak, m(top - 0.02), m(top - 0.03), belly=(0, 0.03 * swing, 0), nu=2, nv=2)
        M.cloth(sail, at(L * 0.49, 0, 0.17), at(0.22, off * 1.2, 0.17), m(mast - 0.05), m(mast - 0.06), belly=(0, 0.06 * swing, 0), nu=3, nv=3)
        M.rod("oak", at(-L * 0.42, 0, 0.1), at(-L * 0.42, 0, 0.50 * k), 0.007, 4)
        M.cloth(sail, at(-L * 0.42, 0, 0.16), at(-L * 0.62, off * 0.5, 0.17), at(-L * 0.58, off * 0.6, 0.48 * k), at(-L * 0.42, 0, 0.42 * k), nu=2, nv=2)
        flag(M, at, 0.18, 0, top - 0.02, 0.09, 0.16, 0.055, "vermilion", r=0.004)
        person(M, *at(-L * 0.36, 0.03, 0.09), face, "indigo", "bowler", S_RIVER, "work")
        person(M, *at(L * 0.27, -0.05, 0.12), face + 60, "madder", "cap", S_RIVER, "stand")

    def steamer(self, x, y, face, hull="#35383B", box="cream", funnel="madder", L=2.2, crowd=20, smoke=9, moving=1.0, stripe="cream"):
        """River paddle steamer with fan-painted paddle boxes, a tall funnel, an awning and a crowded deck."""
        M, rng = self.M, self.rng
        at = self._launch(x, y, face, L, 0.56, moving, None)
        self.hull(at, L, 0.32, 0.12, [("vermilion", 0.28), (hull, 0.74), (stripe, 0.86), (hull, 1.0)], bow=0.07, stern=0.03, p=2.8, transom=0.3, floor=0.09, gun="brass", deck="#D3B27C")
        for sgn in (-1, 1):
            arch = lambda r, l, n=10: [at(r * math.cos(math.pi * i / n), sgn * l, 0.055 + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
            M.loft(box, [arch(0.205, 0.15), arch(0.205, 0.285)], closed=False, smooth=True)
            M.face(box, arch(0.205, 0.285))
            for i in range(1, 8):
                a = math.pi * i / 8
                with M.no_ink():
                    M.face("brass" if i % 2 else funnel, [at(0.05 * math.cos(a - 0.10), sgn * 0.288, 0.07 + 0.05 * math.sin(a)), at(0.185 * math.cos(a - 0.11), sgn * 0.288, 0.06 + 0.185 * math.sin(a - 0.11)), at(0.185 * math.cos(a + 0.11), sgn * 0.288, 0.06 + 0.185 * math.sin(a + 0.11))])
            M.box("oak", at, 0, sgn * 0.215, 0.04, 0.62, 0.15, 0.02)
        M.box("oak", at, 0.0, 0, 0.262, 0.15, 0.56, 0.018)
        for l in (-0.27, 0.27):
            M.rod("brass", at(-0.07, l, 0.33), at(0.07, l, 0.33), 0.005)
        person(M, *at(0.0, 0.05, 0.28), face, "indigo", "bowler", S_RIVER, "stand")
        M.box("cream", at, -0.30, 0, 0.09, 0.30, 0.18, 0.10)
        M.box("umber", at, -0.30, 0, 0.19, 0.34, 0.21, 0.018)
        M.post(funnel, at, 0.17, 0, 0.09, 0.50, 0.050, 0.046, 10)
        M.post("cream", at, 0.17, 0, 0.42, 0.50, 0.049, 0.048, 10, cap=False)
        M.post("coal", at, 0.17, 0, 0.50, 0.62, 0.048, 0.054, 10)
        # Striped awning aft
        a0, a1 = -L * 0.43, -0.50
        for i in range(8):
            f0, f1 = a0 + (a1 - a0) * i / 8, a0 + (a1 - a0) * (i + 1) / 8
            for sgn in (-1, 1):
                M.face(("cream", "madder")[i % 2], [at(f0, 0, 0.345), at(f1, 0, 0.345), at(f1, sgn * 0.13, 0.31), at(f0, sgn * 0.13, 0.31)])
        for f in (a0, (a0 + a1) / 2, a1):
            for l in (-0.12, 0.12):
                M.rod("cream", at(f, l, 0.09), at(f, l, 0.315), 0.005)
        for i in range(crowd):
            aft = i < crowd * 0.45
            f = rng.uniform(a0 + 0.03, a1) if aft else rng.uniform(0.28, L * 0.40)
            w = 0.11 if aft or f < L * 0.28 else 0.06
            anybody(M, rng, *at(f, rng.uniform(-w, w), 0.09), rng.uniform(0, 360), S_RIVER * 0.95, far=aft)
        flag(M, at, -L * 0.485, 0, 0.12, 0.48, 0.42, 0.24, "red", r=0.007)
        M.rod("oak", at(L * 0.38, 0, 0.1), at(L * 0.38, 0, 0.72), 0.008, 4)
        flag(M, at, L * 0.38, 0, 0.60, 0.12, 0.22, 0.08, "blue", r=0.004)
        self.smoke(at(0.17, 0, 0.66), face, smoke, 0.055)

    def smoke(self, p, face, n, r, mat="darksmoke"):
        a = math.radians(face + 180)
        for i in range(n):
            t = i / max(1, n - 1)
            q = r * (0.9 + 1.5 * t)
            for _ in range(2):
                j = self.rng.uniform
                self.M.ball(mat, (p[0] + math.cos(a) * 0.75 * t ** 1.2 + j(-0.5, 0.5) * q, p[1] + 0.25 * t + math.sin(a) * 0.4 * t + j(-0.4, 0.4) * q, p[2] + 0.34 * t ** 0.7 + j(-0.3, 0.3) * q), q * j(0.75, 1.05), detail=1)

    @_unlined
    def _mast(self, at, f, u, h, spars, r=0.012, beam=0.2, furled="cream"):
        """Bare mast with yards, furled sails and shrouds with ratlines."""
        M = self.M
        M.rod("umber", at(f, 0, u), at(f, 0, u + h * 0.62), r * 1.25, 5)
        M.rod("umber", at(f, 0, u + h * 0.58), at(f, 0, u + h), r * 0.8, 4)
        # Yards are braced round, so that they show from the side as well
        brace = lambda side, d: (f + d + side * 0.80, side * 0.60)
        M.box("umber", at, f, 0, u + h * 0.56, 0.07, 0.12, 0.012)
        for frac, w in spars:
            z = u + h * frac
            M.rod("umber", at(*brace(-w / 2, 0.02), z), at(*brace(w / 2, 0.02), z), 0.009, 4)
            for i in range(4):
                a, b = -w * 0.45 + w * 0.9 * i / 4, -w * 0.45 + w * 0.9 * (i + 1) / 4
                M.rod(furled, at(*brace(a, 0.025), z + 0.017), at(*brace(b, 0.025), z + 0.017), 0.019 - 0.004 * abs(i - 1.5), 5)
        for sgn in (-1, 1):
            feet = [at(f + d, sgn * beam, u + 0.05) for d in (-0.13, -0.05, 0.03)]
            head = at(f, sgn * 0.03, u + h * 0.56)
            for p in feet:
                M.rod("#4A4038", p, head, 0.003)
            for t in (0.2, 0.4, 0.6, 0.8):
                a, b = (tuple(p[k] + (head[k] - p[k]) * t for k in range(3)) for p in (feet[0], feet[-1]))
                M.rod("#4A4038", a, b, 0.002)

    def tall_ship(self, x, y, face, hull="#37393B", stripe="cream", L=3.0, tall=1.0):
        M, rng = self.M, self.rng
        at = self._launch(x, y, face, L, 0.62, 0.0, None)
        B, H = 0.50, 0.25
        self.hull(at, L, B, H, [("#7B4638", 0.22), (hull, 0.52), (stripe, 0.74), (hull, 1.0)], bow=0.10, stern=0.13, p=3.4, transom=0.62, floor=0.19, gun="weld", n=12, deck="#C9A66C")
        for i in range(9):
            f = -L * 0.34 + L * 0.68 * i / 8
            w = B / 2 * (1 - abs(2 * f / L) ** 3.4) ** 0.75
            for sgn in (-1, 1):
                M.box("coal", at, f, sgn * (w * 0.925 + 0.004), 0.125, 0.055, 0.02, 0.045)
        M.box("#C9A66C", at, -L * 0.36, 0, 0.19, L * 0.20, B * 0.62, 0.09)
        for i in range(5):
            M.box("glow", at, -L * 0.502, -0.12 + 0.06 * i, 0.20, 0.02, 0.035, 0.045)
        M.box("umber", at, 0.05, 0, 0.19, 0.24, 0.17, 0.06)
        M.box("cream", at, -0.42, 0, 0.19, 0.22, 0.10, 0.07)
        M.rod("oak", at(L * 0.44, 0, 0.30), at(L * 0.64, 0, 0.44), 0.012, 5, 0.006)
        masts = [(L * 0.27, 1.55 * tall), (-0.02, 1.75 * tall), (-L * 0.28, 1.40 * tall)]
        for i, (f, h) in enumerate(masts):
            self._mast(at, f, 0.18, h, [(0.40, 0.80 - 0.10 * (i == 2)), (0.60, 0.62), (0.78, 0.44)], beam=0.22)
            flag(M, at, f, 0, 0.18 + h - 0.02, 0.08, 0.20, 0.06, ("red", "blue", "vermilion")[i], r=0.004)
        rope = lambda p, q: M.rod("#4A4038", p, q, 0.0025)
        rope(at(L * 0.64, 0, 0.44), at(masts[0][0], 0, 0.18 + masts[0][1] * 0.95))
        rope(at(L * 0.54, 0, 0.37), at(masts[0][0], 0, 0.18 + masts[0][1] * 0.58))
        for (f0, h0), (f1, h1) in zip(masts, masts[1:]):
            rope(at(f0, 0, 0.24), at(f1, 0, 0.18 + h1 * 0.58))
            rope(at(f0, 0, 0.18 + h0 * 0.6), at(f1, 0, 0.18 + h1 * 0.94))
        rope(at(-L * 0.49, 0, 0.35), at(masts[2][0], 0, 0.18 + masts[2][1] * 0.94))
        flag(M, at, -L * 0.49, 0, 0.34, 0.50, 0.48, 0.28, "red", r=0.007)
        for i in range(7):
            person(M, *at(rng.uniform(-L * 0.24, L * 0.34), rng.uniform(-0.12, 0.12), 0.19), rng.uniform(0, 360), rng.choice(COATS), "cap", S_RIVER, rng.choice(("work", "walk")))

    def collier(self, x, y, face, L=1.6):
        """Coal brig with two bare masts; men heave baskets over the side."""
        M, rng = self.M, self.rng
        at = self._launch(x, y, face, L, 0.42, 0.0, None)
        self.hull(at, L, 0.38, 0.17, [("#7B4638", 0.30), ("#3A3A38", 0.80), ("#C9A24C", 1.0)], bow=0.07, stern=0.07, p=3.2, transom=0.6, floor=0.12, deck="#A98458")
        M.box("coal", at, 0.0, 0, 0.12, 0.42, 0.20, 0.05, top=0.8)
        M.box("moss", at, -L * 0.34, 0, 0.12, 0.24, 0.20, 0.08)
        M.rod("oak", at(L * 0.44, 0, 0.20), at(L * 0.62, 0, 0.30), 0.009, 4)
        for f, h in ((L * 0.22, 1.02), (-L * 0.18, 1.10)):
            self._mast(at, f, 0.12, h, [(0.44, 0.56), (0.70, 0.40)], 0.010, 0.17, "tan")
        M.rod("#4A4038", at(L * 0.62, 0, 0.30), at(L * 0.22, 0, 1.08), 0.0025)
        M.rod("#4A4038", at(L * 0.22, 0, 0.72), at(-L * 0.18, 0, 1.16), 0.0025)
        for f, l, t in ((0.12, 0.14, 90), (-0.10, -0.14, -90), (0.05, -0.13, -90), (-0.2, 0.13, 90), (L * 0.36, 0, 0)):
            person(M, *at(f, l, 0.12), face + t, rng.choice(COATS), "cap", S_RIVER, "work")
        for sgn in (-1, 1):
            M.post("iron", at, 0.0, sgn * 0.23, 0.24, 0.30, 0.030, 0.038, 8)
            M.rod("iron", at(0.0, sgn * 0.23, 0.30), at(L * 0.02, sgn * 0.12, 0.62), 0.003)
        flag(M, at, -L * 0.49, 0, 0.22, 0.28, 0.24, 0.14, "red")

    def eight(self, x, y, face, colour="#8FB6DE", shell="#D9A95A"):
        """Rowing eight with cox: a needle of a hull and all blades together."""
        M = self.M
        L = 2.0
        at = self._launch(x, y, face, L, 0.5, 0.5, None)
        self.hull(at, L, 0.105, 0.040, [(shell, 1.0)], bow=0.02, stern=0.02, p=2.0, transom=0.05, floor=0.022, n=10, gun="cream", deck="cream")
        for i in range(8):
            f = -0.56 + 0.165 * i
            person(M, *at(f, 0, 0.035), face + 180, "cream", "boater", S_RIVER, "row")
            M.post(colour, frame(*at(f, 0, 0.035), face, S_RIVER), 0.05, 0, 0.22, 0.34, 0.145, 0.150, 8, cap=False)
            self.oar(at, f - 0.05, 1 if i % 2 else -1, 0.05, 0.05, 0.40, -0.13, "oak", 0.006)
        person(M, *at(-0.76, 0, 0.035), face, colour, "cap", S_RIVER, "sit")
        flag(M, at, L * 0.47, 0, 0.04, 0.13, 0.11, 0.06, colour, r=0.004)

    def tug(self, x, y, face):
        M = self.M
        at = self._launch(x, y, face, 0.95, 0.36, 0.9, None)
        self.hull(at, 0.95, 0.27, 0.11, [("vermilion", 0.3), ("#2F4A45", 1.0)], bow=0.08, stern=0.03, p=2.8, transom=0.4, floor=0.08, gun="weld")
        M.box("cream", at, 0.10, 0, 0.08, 0.20, 0.15, 0.13)
        M.box("umber", at, 0.10, 0, 0.21, 0.25, 0.20, 0.018)
        M.post("#C9A24C", at, -0.12, 0, 0.08, 0.36, 0.045, 0.042, 9)
        M.post("coal", at, -0.12, 0, 0.36, 0.44, 0.043, 0.050, 9)
        person(M, *at(-0.30, 0, 0.08), face, "indigo", "cap", S_RIVER, "work")
        person(M, *at(0.30, 0.02, 0.09), face, "madder", "cap", S_RIVER, "stand")
        self.smoke(at(-0.12, 0, 0.48), face, 6, 0.045)


def _build_fleet(M, rng):
    """Everything afloat, set out by hand as (x, offset north of mid-channel, heading)."""
    F = Fleet(M, rng)
    p = lambda x, lat: (x, _river_y(x) + lat)

    # The procession: three livery barges and the gentry's wherries around them
    F.state_barge(*p(2.02, -0.12), 183, "madder", "vermilion", "city", "red")
    F.state_barge(*p(8.85, 0.66), 177, "indigo", "slateblue", "city", "red", cabin="linen", L=2.85)
    F.state_barge(*p(9.30, -0.36), 175, "#3F6B50", "weld", "blue", "red", L=2.6, pairs=8)
    F.eight(*p(1.56, -0.86), 2)

    F.steamer(*p(4.65, 0.88), 0, L=2.1, crowd=22)
    F.steamer(*p(-11.4, -0.35), 8, "#2F5266", "madder", "#D3A646", L=2.1, crowd=16, stripe="weld")
    F.tug(*p(-6.15, 0.35), 178)

    F.sailing_barge(*p(3.25, 0.62), 174, "#3B5B66", "#A8573A", 1)
    F.sailing_barge(*p(-6.15, -0.62), 12, "#4A4440", "#B4683F", -1)
    F.sailing_barge(*p(12.75, -0.25), 168, "#3F5B49", "#B4683F", 1, scale=1.05)
    F.sailing_barge(*p(-8.10, 0.80), 4, "#3C4850", "#A8573A", -1, scale=0.72, topsail=False)

    F.tall_ship(*p(-11.35, 1.42), 182)
    F.tall_ship(*p(13.55, 1.42), 174, "#5A3B2E", "weld", 2.6, 0.95)
    F.collier(*p(-2.45, 0.72), 176)
    F.collier(*p(5.55, -1.48), 3, 1.35)

    for x, lat, face, load, hull, moving, men in (
        (-2.45, 1.14, 178, "coal", "#6A5038", 0, 2), (-2.35, 0.30, 175, "coal", "#4F5E52", 0, 1),
        (-7.75, 1.62, 1, "bales", "madder", 0, 1), (-6.45, 1.60, 0, "bales", "indigo", 0, 1),
        (-3.42, -0.25, 4, "timber", "moss", 0.4, 1), (1.10, 1.52, 1, "barrels", "teal", 0, 1),
        (5.72, 0.02, 178, "hay", "#7A3F34", 0.5, 1), (10.35, 1.52, -5, "crates", "#8C5A34", 0, 1),
        (13.0, -1.22, -8, "coal", "#4F5E52", 0, 1), (-11.95, -1.12, 5, "hay", "indigo", 0.4, 1),
        (9.0, -1.45, 95, "barrels", "madder", 0.3, 1),
    ):
        F.lighter(*p(x, lat), face + 0.0, 1.05, load, hull, moving=moving, men=men)

    hulls = ("madder", "moss", "indigo", "cream", "teal", "weld", "vermilion", "#8C5A34")
    spots = [
        # x, offset, heading, people
        (0.98, 0.66, 192, 4), (1.90, 0.86, 14, 3), (2.05, 1.30, 165, 5), (1.36, -1.52, 4, 2), (2.72, -1.25, 165, 4), (2.95, 1.30, 20, 3),
        (5.85, 0.62, 200, 4), (6.05, 1.35, 100, 3), (7.72, -0.86, 188, 5), (8.48, 1.36, 8, 4), (10.75, 0.98, 200, 4), (7.66, 1.44, 172, 2),
        (10.78, 0.22, 170, 6), (10.45, -1.30, 25, 3), (7.85, -1.35, 175, 3), (12.45, 0.62, 190, 4), (12.0, -1.05, 15, 3),
        (-1.25, -0.10, 65, 3), (-1.30, 0.85, 170, 4), (-1.34, -1.05, 185, 5), (-3.75, 0.62, 80, 3), (-3.5, 1.35, 215, 2),
        (-5.58, 1.10, 200, 4), (-7.05, 1.05, 170, 3), (-5.35, -0.10, 95, 3), (-6.9, -1.35, 5, 4), (-10.15, 0.62, 190, 4), (-10.2, -0.62, 20, 3), (-10.6, -1.10, 195, 5), (-8.55, 0.10, 175, 4), (-12.75, 0.45, 15, 3),
    ]
    for i, (x, lat, face, n) in enumerate(spots):
        F.wherry(*p(x, lat), face, hulls[(i * 5) % 8], n, L=0.72 + 0.10 * (n > 4))
    # Drawn up on the mud, empty
    for x, off, side, face, z, hull in ((-3.25, 1.68, 1, 100, -0.17, "teal"), (-2.75, 1.70, 1, 70, -0.17, "vermilion"), (-1.95, 1.66, 1, 95, -0.17, "cream"),
                                        (-13.2, 1.72, -1, 70, -0.08, "moss"), (-12.5, 1.62, -1, 100, -0.10, "madder"), (-10.55, 1.70, -1, 82, -0.09, "indigo"),
                                        (11.45, 1.66, -1, 95, -0.09, "weld"), (12.15, 1.74, -1, 75, -0.08, "teal"), (13.0, 1.66, -1, 100, -0.09, "madder")):
        at = frame(*_bank(x, off, side), z, face)
        F.hull(at, 0.66, 0.19, 0.075, [(hull, 1.0)], bow=0.045, stern=0.03, p=2.2, transom=0.10, floor=0.03, n=8)
        for f in (-0.12, 0.12):
            M.box("tan", at, f, 0, 0.055, 0.05, 0.16, 0.012)
    return F


# ---------------------------------------------------------------------------------------------------------------------
# 4. Bridges
# ---------------------------------------------------------------------------------------------------------------------
class Bridge:
    """Deck running north along Y at `x`; `z(s)` is the road level at distance `s` from mid-river."""

    def __init__(self, M, x, half_w, z_bank, rise, ramp=0.62):
        self.M, self.x, self.yc, self.w = M, x, _river_y(x), half_w
        self.z_bank, self.rise, self.ramp = z_bank, rise, ramp

    def z(self, s):
        a = abs(s)
        if a <= HW:
            return self.z_bank + self.rise * (1 - (a / HW) ** 2)
        t = min(1.0, (a - HW) / self.ramp)
        return self.z_bank + (0.008 - self.z_bank) * t * t * (3 - 2 * t)

    def cx(self, s):
        """The landward ends lean with the street they join."""
        if abs(s) <= HW:
            return self.x
        bend = {(-4.6, 1): -0.5 / 1.6, (-4.6, -1): 0.1 / 1.6, (-0.2, 1): -0.55 / 1.8, (-0.2, -1): 0.1 / 2.8, (6.8, 1): 0.3 / 2.2, (6.8, -1): -0.1 / 3.2}
        k = bend.get((self.x, 1 if s > 0 else -1), 0.0)
        return self.x + (k if s > 0 else -k) * (abs(s) - HW)

    def p(self, dx, s, dz=0.0):
        return (self.cx(s) + dx, self.yc + s, self.z(s) + dz)

    def strip(self, mat, x0, x1, dz=0.0, thick=0.0, s0=None, s1=None, step=0.2):
        end = HW + self.ramp
        ss = _xs(-end if s0 is None else s0, end if s1 is None else s1, step)
        if thick:
            self.M.loft(mat, [[self.p(x0, s, dz), self.p(x1, s, dz), self.p(x1, s, dz + thick), self.p(x0, s, dz + thick)] for s in ss], caps=(True, True))
        else:
            self.M.loft(mat, [[self.p(x0, s, dz), self.p(x1, s, dz)] for s in ss], closed=False)

    def abutments(self, mat):
        """Side walls of the approach ramps on both banks."""
        for sgn in (-1, 1):
            ss = [sgn * s for s in _xs(HW - 0.05, HW + self.ramp, 0.1)]
            for dx in (-self.w, self.w):
                self.M.loft(mat, [[(self.cx(s) + dx, self.yc + s, -0.02), self.p(dx, s, 0.0)] for s in ss], closed=False)

    def arches(self, mat, ring, edges, z_spring, crown_gap, pier=0.09, soffit=None, segs=8):
        """Pierced side walls and vaults for the spans between `edges`."""
        M = self.M
        for a, b in zip(edges, edges[1:]):
            m, r = (a + b) / 2, (b - a) / 2 - pier
            top = min(self.z(a), self.z(b), self.z(m)) - crown_gap
            curve = [(m + r * math.cos(math.pi * (1 - i / segs)), z_spring + (top - z_spring) * math.sin(math.pi * i / segs)) for i in range(segs + 1)]
            for sgn in (-1, 1):
                x = self.x + sgn * self.w
                M.loft(mat, [[(x, self.yc + s, z), (x, self.yc + s, self.z(s))] for s, z in curve], closed=False)
                for e, c in ((a, curve[0][0]), (b, curve[-1][0])):
                    M.face(mat, [(x, self.yc + e, -0.5), (x, self.yc + c, -0.5), (x, self.yc + c, self.z(c)), (x, self.yc + e, self.z(e))])
                M.loft(ring, [[(x + sgn * 0.012, self.yc + s, z), (x + sgn * 0.012, self.yc + m + (s - m) * 1.10, z + 0.032)] for s, z in curve], closed=False)
            M.loft(soffit or mat, [[(self.x - self.w, self.yc + s, z), (self.x + self.w, self.yc + s, z)] for s, z in curve], closed=False)
            for c in (curve[0][0], curve[-1][0]):
                M.face(mat, [(self.x - self.w, self.yc + c, -0.5), (self.x + self.w, self.yc + c, -0.5), (self.x + self.w, self.yc + c, z_spring), (self.x - self.w, self.yc + c, z_spring)])


def _bridge_traffic(B, T, rng, kinds, lane, span, gap, walkers, walk_x):
    """Nose-to-tail vehicles keeping left on a bridge, and people along its pavements."""
    for north in (True, False):
        s = -span + rng.uniform(0, 0.2)
        i = rng.randrange(len(kinds))
        while s < span - 0.2:
            kind = kinds[i % len(kinds)]
            i += 1
            ln = T.LENGTH[kind] * S
            mid = s + ln / 2
            if mid > span:
                break
            slope = (B.z(mid + 0.1) - B.z(mid - 0.1)) / 0.2 * (1 if north else -1)
            T.put(kind, B.cx(mid) + (-lane if north else lane), B.yc + mid, B.z(mid) + 0.012, 90 if north else 270, slope=slope)
            s += ln + gap * rng.uniform(0.5, 1.6)
    for _ in range(walkers):
        s, sgn = rng.uniform(-span, span), rng.choice((-1, 1))
        anybody(B.M, rng, B.cx(s) + sgn * walk_x + rng.uniform(-0.015, 0.015), B.yc + s, B.z(s) + 0.025, rng.choice((90, 270)) + rng.uniform(-15, 15), pose="walk")


def _build_london_bridge(M, T, rng):
    B = Bridge(M, LC.LONDON_BRIDGE_X, 0.38, 0.17, 0.10)
    edges = [-HW - 0.02 + (2 * HW + 0.04) * i / 5 for i in range(6)]
    B.arches("sandstone", "limestone", edges, ZW + 0.02, 0.06, pier=0.13, soffit="#8E7C62")
    B.abutments("sandstone")
    B.strip("setts", -0.275, 0.275, 0.010)
    for sgn in (-1, 1):
        B.strip("flags", sgn * 0.275, sgn * 0.36, 0.0, 0.024)
        B.strip("limestone", sgn * 0.355, sgn * 0.40, 0.0, 0.085)
        B.strip("sandstone", sgn * 0.345, sgn * 0.41, 0.085, 0.016)
    for i, e in enumerate(edges):
        for sgn in (-1, 1):
            x, y = B.x + sgn * B.w, B.yc + e
            # Starling at the waterline, cutwater above it, and a refuge or a domed alcove at road level
            out = lambda r, d, z: [(x, y - r, z), (x + sgn * d * 0.62, y - r * 0.72, z), (x + sgn * d, y, z), (x + sgn * d * 0.62, y + r * 0.72, z), (x, y + r, z)]
            if 0 < i < 5:
                M.loft("#7A6248", [out(0.20, 0.30, -0.5), out(0.20, 0.30, ZW + 0.05)], closed=False)
                M.face("#8E7C62", out(0.20, 0.30, ZW + 0.05))
            M.loft("sandstone", [out(0.13, 0.17, -0.5), out(0.13, 0.17, B.z(e) + 0.085)], closed=False)
            M.face("flags", out(0.13, 0.17, B.z(e) + 0.03))
            M.loft("limestone", [out(0.14, 0.18, B.z(e) + 0.080), out(0.14, 0.18, B.z(e) + 0.100)], closed=False)
            at = frame(x + sgn * 0.07, y, B.z(e) + 0.03)
            if i in (1, 4):
                M.turned("limestone", at, 0, 0, [(0.095, 0.0), (0.095, 0.19), (0.108, 0.195), (0.108, 0.21), (0.085, 0.25), (0.045, 0.285), (0.004, 0.30)], n=10)
                M.face("#6E6250", [(x - sgn * 0.030, y + 0.055 * math.cos(math.pi * k / 6), B.z(e) + 0.13 + 0.05 * math.sin(math.pi * k / 6)) for k in range(7)] + [(x - sgn * 0.030, y - 0.055, B.z(e) + 0.03), (x - sgn * 0.030, y + 0.055, B.z(e) + 0.03)])
            else:
                lamp(M, *at(0, 0, 0.05), 0.30)
    _bridge_traffic(B, T, rng, ("omnibus", "hansom", "cart", "dray", "hansom", "omnibus", "van", "growler", "hay", "cart"), 0.135, HW + 0.5, 0.09, 40, 0.315)


def _build_westminster_bridge(M, T, rng):
    B = Bridge(M, LC.WESTMINSTER_BRIDGE_X, 0.32, 0.11, 0.05)
    green, pale = "#4F9163", "#A8CC98"
    edges = [-HW - 0.02 + (2 * HW + 0.04) * i / 5 for i in range(6)]
    B.arches(green, pale, edges, ZW + 0.03, 0.035, pier=0.05, soffit="#4A6E53", segs=10)
    B.abutments("limestone")
    B.strip("setts", -0.22, 0.22, 0.010)
    for sgn in (-1, 1):
        B.strip("flags", sgn * 0.22, sgn * 0.30, 0.0, 0.022)
        # Open ironwork parapet: plinth, rail, posts and a band of quatrefoils
        B.strip(green, sgn * 0.305, sgn * 0.330, 0.0, 0.030)
        B.strip(pale, sgn * 0.300, sgn * 0.335, 0.080, 0.014)
        for s in _xs(-HW - 0.55, HW + 0.55, 0.085):
            x, y, z = B.p(sgn * 0.318, s, 0.03)
            with M.no_ink():
                M.rod(green, (x, y, z), (x, y, z + 0.055), 0.010, 4)
    for i, e in enumerate(edges):
        for sgn in (-1, 1):
            at = frame(B.x + sgn * 0.36, B.yc + e, 0)
            M.post("limestone", at, 0, 0, -0.5, B.z(e) - 0.02, 0.10, 0.085, 8, smooth=False)
            M.post(green, at, -sgn * 0.03, 0, B.z(e) - 0.02, B.z(e) + 0.125, 0.045, 0.040, 8, smooth=False)
            lamp(M, *at(-sgn * 0.03, 0, B.z(e) + 0.125), 0.27, globes=3)
    for sgn in (-1, 1):
        for i in range(5):
            m = (edges[i] + edges[i + 1]) / 2
            M.ball("brass", (B.x + sgn * 0.335, B.yc + m, B.z(m) - 0.012), 0.020)
    _bridge_traffic(B, T, rng, ("hansom", "growler", "omnibus", "rider", "hansom", "van"), 0.108, HW + 0.4, 0.42, 26, 0.26)


def _build_tower_bridge(M, T, rng):
    B = Bridge(M, LC.TOWER_BRIDGE_X, 0.27, 0.17, 0.06)
    blue, pale, stone, trim = "#6F93A8", "#D6DED8", "#CDBE9F", "limestone"
    B.abutments(stone)
    B.strip("setts", -0.19, 0.19, 0.010)
    B.strip(blue, -0.27, 0.27, -0.055, 0.050, -HW, HW)
    for sgn in (-1, 1):
        B.strip("flags", sgn * 0.19, sgn * 0.26, 0.0, 0.022)
        B.strip(blue, sgn * 0.255, sgn * 0.275, 0.0, 0.080)
        B.strip(pale, sgn * 0.250, sgn * 0.280, 0.080, 0.012)
        for s in _xs(-HW, HW, 0.16):
            x, y, z = B.p(sgn * 0.278, s, 0.015)
            M.rod(pale, (x, y - 0.05, z), (x, y + 0.05, z + 0.055), 0.004)
    ts = 0.66
    for sgn in (-1, 1):
        s = sgn * ts
        yt, zt = B.yc + s, B.z(s)
        at = frame(B.x, yt, 0)
        # Granite pier with rounded ends
        pier = lambda k, z: [(B.x + 0.52 * k * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)), yt + 0.27 * k * math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a)), z) for a in [2 * math.pi * i / 16 for i in range(16)]]
        M.loft("#A79C86", [pier(1.06, -0.5), pier(1.0, zt - 0.10)])
        M.loft(trim, [pier(1.05, zt - 0.10), pier(1.05, zt - 0.05)], caps=(False, True))
        # Tower: two legs either side of the road, then the shaft above the gothic arch
        d, w = 0.42, 0.54
        for l in (-1, 1):
            M.box(stone, at, l * (w / 2 - 0.045), 0, zt - 0.05, 0.10, d, 0.40)
        for face in (-1, 1):
            y = yt + face * d / 2
            arch = [(-0.175, 0.0), (-0.175, 0.17), (-0.12, 0.27), (0.0, 0.335), (0.12, 0.27), (0.175, 0.17), (0.175, 0.0)]
            M.loft(stone, [[(B.x + ax, y, zt + az), (B.x + ax * (1.02), y, zt + 0.36)] for ax, az in arch[1:-1]], closed=False)
            M.loft(trim, [[(B.x + ax, y + face * 0.012, zt + az), (B.x + ax * 1.17, y + face * 0.012, zt + az * 1.08)] for ax, az in arch], closed=False)
        M.box(stone, at, 0, 0, zt + 0.35, w, d, 0.62)
        for u, k in ((0.35, 1.05), (0.64, 1.04), (0.95, 1.08)):
            M.box(trim, at, 0, 0, zt + u, w * k, d * k, 0.030)
        for face in (-1, 1):
            for dx in (-0.12, 0.0, 0.12):
                for u, h in ((0.42, 0.16), (0.72, 0.17)):
                    y = yt + face * (d / 2 + 0.006)
                    M.face("#4B5257", [(B.x + dx + a, y, zt + u + b * h) for a, b in ((-0.034, 0), (0.034, 0), (0.034, 0.7), (0, 1), (-0.034, 0.7))])
            for dy in (-0.09, 0.09):
                for u, h in ((0.42, 0.16), (0.72, 0.17)):
                    x = B.x + face * (w / 2 + 0.006)
                    M.face("#4B5257", [(x, yt + dy + a, zt + u + b * h) for a, b in ((-0.034, 0), (0.034, 0), (0.034, 0.7), (0, 1), (-0.034, 0.7))])
        # Steep slate roof with gilt cresting, gables and four turrets
        M.loft("slate", [[(B.x + a * w * 0.46, yt + b * d * 0.46, zt + 0.98) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(B.x + a * 0.07, yt + b * 0.03, zt + 1.36) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], caps=(False, True))
        M.box("brass", at, 0, 0, zt + 1.36, 0.17, 0.03, 0.022)
        M.rod("brass", (B.x, yt, zt + 1.37), (B.x, yt, zt + 1.52), 0.008, 4, 0.002)
        for face in (-1, 1):
            y = yt + face * d * 0.50
            M.loft(stone, [[(B.x - 0.10, y, zt + 0.98), (B.x + 0.10, y, zt + 0.98), (B.x + 0.10, y, zt + 1.08), (B.x, y, zt + 1.20), (B.x - 0.10, y, zt + 1.08)],
                           [(B.x - 0.10, y - face * 0.12, zt + 0.98), (B.x + 0.10, y - face * 0.12, zt + 0.98), (B.x + 0.10, y - face * 0.12, zt + 1.08), (B.x, y - face * 0.12, zt + 1.20), (B.x - 0.10, y - face * 0.12, zt + 1.08)]], caps=(True, True))
            M.face("glow", [(B.x + a, y + face * 0.006, zt + 1.01 + b) for a, b in ((-0.035, 0), (0.035, 0), (0.035, 0.07), (0, 0.11), (-0.035, 0.07))])
        for a in (-1, 1):
            for b in (-1, 1):
                M.turned(trim, at, a * w * 0.5, b * d * 0.5, [(0.062, zt - 0.05), (0.062, zt + 1.02), (0.074, zt + 1.04), (0.074, zt + 1.09), (0.058, zt + 1.09)], n=8, smooth=False)
                M.post("slate", at, a * w * 0.5, b * d * 0.5, zt + 1.09, zt + 1.36, 0.062, 0.004, 8, cap=False, smooth=False)
                M.rod("brass", at(a * w * 0.5, b * d * 0.5, zt + 1.34), at(a * w * 0.5, b * d * 0.5, zt + 1.42), 0.005)
        # Suspension chains from the tower down to the gate on the bank
        for l in (-0.265, 0.265):
            s0, s1 = sgn * (ts + d / 2), sgn * (HW + 0.10)
            prev = None
            for k in range(11):
                t = k / 10
                ss = s0 + (s1 - s0) * t
                zc = zt + 0.72 * (1 - t) ** 2.0 + 0.10 + 0.24 * max(0.0, t - 0.55) ** 1.4
                p = (B.x + l, B.yc + ss, zc)
                if prev:
                    M.loft(blue, [[(q[0] - 0.012, q[1], q[2] - 0.028), (q[0] + 0.012, q[1], q[2] - 0.028), (q[0] + 0.012, q[1], q[2] + 0.028), (q[0] - 0.012, q[1], q[2] + 0.028)] for q in (prev, p)])
                    M.rod(pale, p, (p[0], p[1], B.z(ss) + 0.08), 0.004)
                prev = p
        # Gate tower on the bank
        sg = sgn * (HW + 0.10)
        zg, yg = B.z(sg), B.yc + sg
        ag = frame(B.x, yg, 0)
        for l in (-1, 1):
            M.box(stone, ag, l * 0.285, 0, -0.45, 0.14, 0.22, zg + 0.78)
            M.box(trim, ag, l * 0.285, 0, zg + 0.33, 0.17, 0.25, 0.022)
            M.post("slate", ag, l * 0.285, 0, zg + 0.352, zg + 0.50, 0.105, 0.006, 4, cap=False, smooth=False, turn=math.pi / 4)
        M.box(stone, ag, 0, 0, zg + 0.235, 0.44, 0.17, 0.10)
        M.box(trim, ag, 0, 0, zg + 0.335, 0.47, 0.20, 0.018)
    # High-level walkways, braced with lattice
    zt = B.z(ts)
    y0, y1 = B.yc - ts + 0.21, B.yc + ts - 0.21
    for l in (-0.15, 0.15):
        for dx in (-0.055, 0.055):
            x = B.x + l + dx
            for z in (zt + 0.66, zt + 0.79):
                M.loft(blue, [[(x - 0.010, y, z), (x + 0.010, y, z), (x + 0.010, y, z + 0.022), (x - 0.010, y, z + 0.022)] for y in (y0, y1)])
            n = 6
            for i in range(n):
                a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                M.rod(pale, (x, a, zt + 0.68), (x, b, zt + 0.80), 0.005)
                M.rod(pale, (x, b, zt + 0.68), (x, a, zt + 0.80), 0.005)
        M.loft(blue, [[(B.x + l - 0.055, y, zt + 0.665), (B.x + l + 0.055, y, zt + 0.665)] for y in (y0, y1)], closed=False)
        M.loft("slate", [[(B.x + l - 0.075, y, zt + 0.81), (B.x + l, y, zt + 0.86), (B.x + l + 0.075, y, zt + 0.81)] for y in (y0, y1)], closed=False)
    flag(M, frame(B.x, B.yc - ts, 0, 0), 0, 0, zt + 1.36, 0.36, 0.26, 0.15, "red")
    _bridge_traffic(B, T, rng, ("hansom", "van", "omnibus", "cart", "growler"), 0.095, HW + 0.4, 0.36, 18, 0.225)


# ---------------------------------------------------------------------------------------------------------------------
# 5. Streets: traffic, people, lamps, the circus and the stalls
# ---------------------------------------------------------------------------------------------------------------------
def _walk(pts):
    """Yield-able position and heading at a distance along a polyline."""
    segs, total = [], 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        segs.append((total, ln, x0, y0, (x1 - x0) / ln, (y1 - y0) / ln))
        total += ln

    def at(d):
        for s0, ln, x0, y0, dx, dy in reversed(segs):
            if d >= s0:
                return x0 + dx * (d - s0), y0 + dy * (d - s0), dx, dy
        s0, ln, x0, y0, dx, dy = segs[0]
        return x0, y0, dx, dy

    return total, at


def _busy(x, y):
    """How crowded a street is, 0 to 1."""
    b = 0.46 if y < -4 else 0.30 if y < 5 else 0.14 if y < 9 else 0.0
    for hx, hy, r, k in ((*CIRCUS, 2.6, 0.4), (-0.3, -4.2, 2.0, 0.4), (6.9, -4.2, 1.8, 0.3), (-4.8, -4.5, 1.8, 0.3), (-0.6, 2.6, 2.0, 0.4), (7.0, 2.6, 1.8, 0.3), (-4.9, 2.6, 1.8, 0.3)):
        b += k * max(0.0, 1 - math.hypot(x - hx, y - hy) / r)
    return min(1.0, b)


def _build_street_life(M, T, rng):
    taken: List[Tuple[float, float, float]] = []

    def blocked(x, y, r):
        if not _visible(x, y, 0.4) or y > 15:
            return True
        if abs(y - _river_y(x)) < HW + 0.72 or math.hypot(x - CIRCUS[0], y - CIRCUS[1]) < 1.12 + r * 0.6:
            return True
        if _rail_distance(x, y) < 0.30:
            return True
        return any(math.hypot(x - a, y - b) < r + c for a, b, c in taken)

    kinds = ["hansom"] * 7 + ["omnibus"] * 3 + ["cart"] * 4 + ["van"] * 3 + ["growler"] * 3 + ["dray", "hay", "barrow", "barrow", "rider"]
    for hw, pts in sorted(LC.STREETS, key=lambda st: -st[0]):
        total, at = _walk(pts)
        for lane in (1, -1):
            d = rng.uniform(0.2, 1.0)
            while d < total:
                x, y, dx, dy = at(d)
                if not _visible(x, y, 0.4):
                    d += 0.5
                    continue
                kind = rng.choice(kinds)
                ln = T.LENGTH[kind] * S
                b = _busy(x, y)
                # Keep left: the lane to the left of the direction of travel
                hx, hy = dx * lane, dy * lane
                px, py = x - hy * hw * 0.48, y + hx * hw * 0.48
                if not blocked(px, py, ln * 0.36):
                    far = y > 0
                    T.put(kind, px, py, terrain_z_at(px, py) + 0.006, math.degrees(math.atan2(hy, hx)), far=far)
                    taken.append((px, py, ln * 0.40))
                d += ln + 0.10 + rng.expovariate(1.0) * (4.2 * (1.08 - b) ** 1.4 if y < 9 else 26.0)
        for side in (1, -1):
            d = rng.uniform(0, 0.5)
            while d < total:
                x, y, dx, dy = at(d)
                b = _busy(x, y)
                px, py = x - dy * side * (hw + 0.05), y + dx * side * (hw + 0.05)
                ok = _visible(px, py, 0.2) and y < 8.8 and LC.street_distance(px, py) > 0.02 and abs(py - _river_y(px)) > HW + 0.7 and math.hypot(px - CIRCUS[0], py - CIRCUS[1]) > 1.1
                if ok:
                    head = math.degrees(math.atan2(dy, dx)) + (0 if rng.random() < 0.5 else 180)
                    far = y > 0
                    for k in range(1 if rng.random() < 0.65 else 2):
                        anybody(M, rng, px + dx * 0.012 * k - dy * 0.042 * k * side, py + dy * 0.012 * k + dx * 0.042 * k * side, 0.024, head + rng.uniform(-20, 20), pose="walk", far=far)
                d += 0.12 + rng.expovariate(1.0) * 1.9 * (1.15 - b) if _visible(px, py, 0.2) else 0.5
            d = 0.7 if side > 0 else 1.5
            while d < total:
                x, y, dx, dy = at(d)
                px, py = x - dy * side * (hw + 0.025), y + dx * side * (hw + 0.025)
                if _visible(px, py, 0.1) and y < 12.5 and LC.street_distance(px, py) > 0.0 and abs(py - _river_y(px)) > HW + 0.75 and math.hypot(px - CIRCUS[0], py - CIRCUS[1]) > 1.1:
                    lamp(M, px, py, terrain_z_at(px, py) + 0.02, 0.32)
                d += 1.6


def _build_circus(M, T, rng):
    cx, cy = CIRCUS
    at = frame(cx, cy, 0.005)
    for i, r in enumerate((0.34, 0.29, 0.24)):
        M.post("limestone", at, 0, 0, 0.022 * i, 0.022 * (i + 1), r, r, 8, smooth=False, turn=math.pi / 8)
    bronze, pale = "#7E8F77", "#D2D6C8"
    M.turned(bronze, at, 0, 0, [(0.150, 0.066), (0.165, 0.085), (0.175, 0.120), (0.168, 0.128)], n=16)
    M.post("#A9C2C4", at, 0, 0, 0.112, 0.116, 0.160, 0.160, 16)
    M.turned(bronze, at, 0, 0, [(0.075, 0.11), (0.050, 0.17), (0.036, 0.24), (0.045, 0.27), (0.110, 0.305), (0.116, 0.322), (0.105, 0.326)], n=12)
    M.post("#A9C2C4", at, 0, 0, 0.318, 0.320, 0.105, 0.105, 12)
    M.turned(bronze, at, 0, 0, [(0.036, 0.32), (0.026, 0.40), (0.022, 0.44), (0.050, 0.465), (0.052, 0.478), (0.024, 0.482), (0.020, 0.515)], n=10)
    for i in range(8):
        a = 2 * math.pi * i / 8
        pts = [at(math.cos(a) * r, math.sin(a) * r, u) for r, u in ((0.108, 0.325), (0.140, 0.30), (0.152, 0.23), (0.156, 0.125))]
        for p, q in zip(pts, pts[1:]):
            M.rod("#DCE6E2", p, q, 0.005)
    # The winged archer on one foot, bow arm out to the south-west
    st = frame(cx, cy, 0.52, 258, 0.33)
    with M.no_ink():
        M.rod(pale, st(0, 0, 0), st(0.05, 0.02, 0.48), 0.012, 5, 0.017)
        M.rod(pale, st(0.05, -0.03, 0.46), st(-0.22, -0.05, 0.40), 0.015, 5, 0.012)
        M.rod(pale, st(-0.22, -0.05, 0.40), st(-0.44, -0.06, 0.55), 0.011, 5, 0.007)
        M.loft(pale, [[st(f + 0.075 * math.cos(math.pi * i / 4), w * math.sin(math.pi * i / 4), u) for i in range(8)] for f, w, u in ((0.04, 0.09, 0.44), (0.08, 0.08, 0.60), (0.15, 0.12, 0.82), (0.17, 0.04, 0.90))], caps=(True, True), smooth=True)
        M.ball(pale, st(0.21, 0, 1.0), 0.029)
        M.rod(pale, st(0.16, 0.10, 0.83), st(0.56, 0.16, 0.86), 0.010, 5, 0.007)
        M.rod(pale, st(0.16, -0.10, 0.83), st(0.02, -0.26, 0.74), 0.010, 5, 0.007)
        bow = [st(0.56 - 0.10 * math.cos(k * 0.5), 0.16, 0.86 + 0.32 * math.sin(k * 0.5)) for k in range(-3, 4)]
        for p, q in zip(bow, bow[1:]):
            M.rod("brass", p, q, 0.005)
        for sgn in (-1, 1):
            M.face(pale, [st(0.06, sgn * 0.05, 0.84), st(-0.10, sgn * 0.20, 1.20), st(-0.30, sgn * 0.36, 1.34), st(-0.34, sgn * 0.34, 1.05), st(-0.24, sgn * 0.24, 0.78), st(-0.02, sgn * 0.08, 0.68)])
    # Flower sellers on the steps
    for i in range(9):
        a = 2 * math.pi * i / 9 + 0.2
        px, py, _ = at(math.cos(a) * 0.295, math.sin(a) * 0.295, 0)
        person(M, px, py, 0.034 if i % 2 else 0.03, math.degrees(a), rng.choice(DRESSES), "bonnet", S, "stand" if i % 2 else "sit", skirt=True)
        for k in range(3):
            M.ball(("rose", "weld", "vermilion", "cream")[(i + k) % 4], at(math.cos(a + 0.12 + 0.05 * k) * 0.35, math.sin(a + 0.12 + 0.05 * k) * 0.35, 0.02), 0.020)
    # Traffic circulates clockwise in two rings
    inner = ["hansom", "growler", "hansom", "van"]
    for i, kind in enumerate(inner):
        a = 2 * math.pi * i / len(inner) + 0.35
        T.put(kind, cx + 0.555 * math.cos(a), cy + 0.555 * math.sin(a), 0.006, math.degrees(a) - 90)
    outer = ["omnibus", "hansom", "growler", "omnibus", "hansom", "cart"]
    for i, kind in enumerate(outer):
        a = 2 * math.pi * i / len(outer) + 0.10
        T.put(kind, cx + 0.835 * math.cos(a), cy + 0.835 * math.sin(a), 0.006, math.degrees(a) - 90)
    for i in range(30):
        a = 2 * math.pi * i / 30 + rng.uniform(-0.06, 0.06)
        px, py = cx + 1.055 * math.cos(a), cy + 1.055 * math.sin(a)
        if LC.street_distance(px, py) > 0.02:
            anybody(M, rng, px, py, 0.024, math.degrees(a) + rng.choice((90, -90, 180)))
            if i % 4 == 0:
                lamp(M, cx + 1.0 * math.cos(a + 0.08), cy + 1.0 * math.sin(a + 0.08), 0.02, 0.38, globes=3)


def _stall(M, rng, x, y, face, colours, goods_kind):
    at = frame(x, y, 0, face)
    M.box("oak", at, 0, 0, 0.055, 0.34, 0.15, 0.018)
    for f in (-0.16, 0.16):
        for l, h in ((-0.07, 0.20), (0.08, 0.25)):
            M.rod("umber", at(f, l, 0), at(f, l, h), 0.006)
    for i in range(6):
        f0, f1 = -0.19 + 0.38 * i / 6, -0.19 + 0.38 * (i + 1) / 6
        M.face(colours[i % 2], [at(f0, -0.12, 0.185), at(f1, -0.12, 0.185), at(f1, 0.09, 0.255), at(f0, 0.09, 0.255)])
        M.face(colours[i % 2], [at(f0, -0.12, 0.185), at(f1, -0.12, 0.185), at(f1, -0.12, 0.160), at(f0, -0.12, 0.160)])
    tint = {"fruit": ("#D98A3A", "#B5413A", "#8BA05A"), "greens": ("#6F8A4A", "#8BA05A", "#B9C27A"), "fish": ("#A9B8BC", "#8FA3AA", "#C9D0CC"), "flowers": ("rose", "weld", "vermilion"), "cloth": ("indigo", "madder", "weld")}[goods_kind]
    for i in range(6):
        M.ball(tint[i % 3], at(-0.13 + 0.052 * i, -0.055 + 0.05 * (i % 2), 0.080), 0.026, sz=0.7)
    person(M, *at(0.02, 0.06, 0), face - 90, rng.choice(COATS), rng.choice(("cap", "bowler")), S)
    for f in (-0.12, 0.06):
        if rng.random() < 0.85:
            anybody(M, rng, *at(f + rng.uniform(-0.03, 0.03), -0.20 - rng.uniform(0, 0.05), 0), face + 90)


def _build_open_spaces(M, T, rng):
    stripes = (("cream", "vermilion"), ("cream", "indigo"), ("cream", "moss"), ("weld", "madder"), ("cream", "teal"))
    kinds = ("fruit", "greens", "fish", "flowers", "cloth")
    # Stalls selling to the crowd at the amphitheatre
    for n, (x, y) in enumerate(((0.42, -3.36), (2.18, -3.36), (0.40, -4.62), (2.20, -4.62))):
        _stall(M, rng, x, y, 0, stripes[n], kinds[(n * 2) % 5])
    T.put("barrow", 0.36, -4.02, 0.0, 90)

    at = frame(0, 0, 0)
    x0, y0, x1, y1 = OPEN_SPACES["square"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    railing(M, [(x0, y0), (cx - 0.1, y0)], 0, 0.11, 0.10)
    railing(M, [(cx + 0.1, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 0, 0.11, 0.10)
    M.turned("limestone", at, cx, cy, [(0.10, 0), (0.10, 0.03), (0.05, 0.05), (0.045, 0.20), (0.07, 0.22), (0.07, 0.24)], n=8, smooth=False)
    horse(M, cx, cy, 0.24, 200, S * 0.95, "verdigris")
    person(M, cx, cy, 0.24 + 1.08 * S, 200, "verdigris", "cocked", S, "sit")
    for i, (dx, dy) in enumerate(((-0.80, -0.55), (-0.85, 0.50), (-0.35, 0.72), (0.40, 0.70), (0.85, 0.45), (0.82, -0.50), (0.35, -0.72), (-0.40, -0.70))):
        tree(M, rng, cx + dx, cy + dy, 0, rng.uniform(0.40, 0.58), ("sage", "#7F8F55", "moss")[i % 3])
    for dx, dy, f in ((-0.5, 0.02, 0), (0.55, -0.03, 180), (0.03, 0.5, 270), (-0.02, -0.45, 90), (0.28, 0.02, 180), (0.3, 0.06, 170)):
        anybody(M, rng, cx + dx, cy + dy, 0, f, pose="walk")

    x0, y0, x1, y1 = OPEN_SPACES["churchyard"]
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y0 + 0.62), (x0, y1)), ((x0, y0), (x0, y0 + 0.38))):
        M.box("limestone", frame((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), 0, 0, 0, math.hypot(b[0] - a[0], b[1] - a[1]), 0.05, 0.09)
    for i in range(9):
        for j in range(6):
            x, y = x0 + 0.20 + 0.235 * i + rng.uniform(-0.03, 0.03), y0 + 0.22 + 0.33 * j + rng.uniform(-0.03, 0.03)
            near = min(abs(y - (y0 + 0.5 + 0.22 * (x - x0) / 0.9)), 9) if x < x0 + 0.9 else abs(y - (y0 + 1.3))
            if near < 0.14 or rng.random() < 0.18:
                continue
            g, stone = frame(x, y, 0, 90 + rng.uniform(-8, 8)), rng.choice(("limestone", "#B9B3A3", "#A8AA9A"))
            k = rng.random()
            if k < 0.68:
                M.box(stone, g, 0, 0, 0, 0.022, 0.065, rng.uniform(0.075, 0.11), top=0.8)
            elif k < 0.84:
                M.box(stone, g, 0, 0, 0, 0.018, 0.022, 0.13)
                M.box(stone, g, 0, 0, 0.075, 0.018, 0.075, 0.022)
            else:
                M.box(stone, g, 0, 0, 0, 0.15, 0.08, 0.055)
    for dx, dy in ((0.25, 1.85), (1.15, 1.90), (2.05, 1.75), (2.10, 0.30), (0.95, 0.20)):
        for u, r in ((0.10, 0.10), (0.22, 0.085), (0.34, 0.055)):
            M.ball("#4F6149", (x0 + dx, y0 + dy, u), r, sz=1.35, smooth=False)
    for dx, dy, f in ((0.62, 0.66, 20), (0.70, 0.60, 20), (1.75, 1.33, 180)):
        person(M, x0 + dx, y0 + dy, 0, f, "charcoal", "topper" if f == 20 else "bonnet", S, "walk", skirt=f != 20)

    x0, y0, x1, y1 = OPEN_SPACES["kew_parterre"]
    for i in range(7):
        bx = x0 + 0.28 + i * 0.53
        if abs(bx - 0.4) > 0.3:
            for by in (y0 + 0.17, y1 - 0.17):
                for k in range(5):
                    a = 2 * math.pi * k / 5
                    M.ball(("vermilion", "weld", "rose", "cream")[(i + (by > -9)) % 4], (bx + 0.075 * math.cos(a), by + 0.055 * math.sin(a), 0.016), 0.028, smooth=False)
        cone = x0 + 0.02 + i * 0.53
        if abs(cone - 0.4) > 0.16:
            M.post("moss", at, cone + 0.02, (y0 + y1) / 2 + 0.13, 0, 0.15, 0.045, 0.004, 8, cap=False)
    for i in range(12):
        anybody(M, rng, rng.uniform(x0 + 0.1, x1 - 0.1), (y0 + y1) / 2 + rng.uniform(-0.04, 0.04), 0, rng.choice((0, 180)), pose="walk")

    x0, y0, x1, y1 = OPEN_SPACES["greenwich_garden"]
    for dx, dy, h in ((0.2, 0.75, 0.55), (0.9, 0.9, 0.50), (0.25, 1.6, 0.5), (0.95, 1.75, 0.46), (0.2, 2.35, 0.40), (0.95, 2.55, 0.38)):
        tree(M, rng, x0 + dx, y0 + dy, 0, h, rng.choice(("sage", "#7F8F55")))
    for dy in (0.9, 1.7, 2.3):
        anybody(M, rng, x0 + 0.6, y0 + dy, 0, 90, pose="walk")

    x0, y0, x1, y1 = OPEN_SPACES["allotments"]
    for i in range(6):
        for j in range(3):
            ax, ay = x0 + 0.10 + i * 0.50, y0 + 0.80 + j * 0.60
            if ay > -12.2 and (i + j) % 3 != 1:
                for k in range(4):
                    for m in range(3):
                        M.ball(("#6F8A4A", "#8BA05A", "#5F7350")[(i + k) % 3], (ax + 0.057 + k * 0.095, ay + 0.08 + m * 0.16, 0.016), 0.029, sz=0.8, smooth=False)
    for sx, sy in ((x0 + 0.62, y1 - 0.12), (x1 - 0.42, y1 - 0.14)):
        g = frame(sx, sy, 0, 90)
        M.box("#8C6A45", g, 0, 0, 0, 0.16, 0.20, 0.15)
        M.loft("slate", [[g(f, -0.12, 0.15), g(f, 0, 0.22), g(f, 0.12, 0.15)] for f in (-0.10, 0.10)], closed=False)
    for dx, dy in ((1.05, 1.95), (2.05, 1.30), (0.55, 1.35)):
        person(M, x0 + dx, y0 + dy, 0, rng.uniform(0, 360), rng.choice(COATS), "cap", S, "work")

    x0, y0, x1, y1 = OPEN_SPACES["park"]
    for dx, dy, h in ((0.3, 0.35, 0.5), (1.3, 0.3, 0.55), (2.5, 0.35, 0.5), (0.35, 1.5, 0.62), (0.4, 2.5, 0.66), (1.35, 3.1, 0.7), (2.9, 1.3, 0.6), (2.85, 2.2, 0.66), (2.6, 3.2, 0.7), (0.5, 3.3, 0.7), (1.7, 2.1, 0.55)):
        tree(M, rng, x0 + dx, y0 + dy, 0, h, rng.choice(("sage", "#7F8F55", "moss")))
    b = frame(x0 + 2.35, y0 + 2.45, 0)
    M.post("limestone", b, 0, 0, 0, 0.05, 0.21, 0.21, 8, smooth=False)
    for i in range(8):
        a = 2 * math.pi * i / 8
        M.rod("cream", b(0.18 * math.cos(a), 0.18 * math.sin(a), 0.05), b(0.18 * math.cos(a), 0.18 * math.sin(a), 0.28), 0.007)
    M.turned("#5E8F68", b, 0, 0, [(0.23, 0.28), (0.15, 0.35), (0.03, 0.42), (0.004, 0.50)], n=8, smooth=False)
    for i in range(12):
        anybody(M, rng, rng.uniform(x0 + 0.1, x1 - 0.1), y0 + 0.82 + rng.uniform(-0.06, 0.06), 0, rng.choice((0, 180)), pose="walk", far=True)
    T.put("growler", x0 + 1.55, y0 + 0.86, 0, 10, far=True)

    # Below the circus: a green cabmen's shelter, a horse trough, flower stalls and waiting cabs
    g = frame(3.55, -11.62, 0, 90)
    M.box("#4F7A58", g, 0, 0, 0, 0.20, 0.42, 0.17)
    M.box("cream", g, 0, 0, 0.17, 0.21, 0.43, 0.025)
    M.loft("#3F6248", [[g(-0.13, l, 0.19), g(0, l, 0.27), g(0.13, l, 0.19)] for l in (-0.25, 0.25)], closed=False)
    M.box("limestone", at, 2.42, -11.12, 0, 0.34, 0.10, 0.07)
    M.face("#A9C2C4", [(2.27, -11.155, 0.072), (2.57, -11.155, 0.072), (2.57, -11.085, 0.072), (2.27, -11.085, 0.072)])
    for x, y, tint, kind in ((2.12, -11.62, ("cream", "vermilion"), "flowers"), (2.42, -12.0, ("weld", "madder"), "fruit"), (3.40, -12.15, ("cream", "teal"), "greens")):
        _stall(M, rng, x, y, 0, tint, kind)
    for x, y, f, k in ((3.42, -11.18, 180, "hansom"), (3.92, -11.18, 180, "growler")):
        T.put(k, x, y, 0.0, f)
    # Boatyard: shed, saw-pit and a second hull bottom up
    g = frame(-13.05, -5.75, 0, 0)
    M.box("#8C6A45", g, 0, 0, 0, 0.95, 0.42, 0.24)
    M.loft("slate", [[g(f, -0.27, 0.23), g(f, 0, 0.40), g(f, 0.27, 0.23)] for f in (-0.52, 0.52)], closed=False)
    M.face("coal", [g(-0.18, -0.214, 0.0), g(0.18, -0.214, 0.0), g(0.18, -0.214, 0.19), g(-0.18, -0.214, 0.19)])
    g = frame(-10.75, -5.15, 0, 20)
    M.loft("moss", [[g(f, 0.17 * math.cos(math.pi * i / 6) * (1 - (abs(f) / 0.52) ** 2.2), 0.03 + 0.15 * math.sin(math.pi * i / 6) * (1 - (abs(f) / 0.60) ** 2)) for i in range(7)] for f in _xs(-0.48, 0.48, 0.16)], closed=False, smooth=True)
    for x, y, f in ((-10.45, -4.85, 220), (-11.05, -5.40, 40), (-12.35, -5.05, 90), (-12.1, -4.7, 270), (-13.3, -4.9, 0)):
        person(M, x, y, 0, f, rng.choice(COATS), "cap", S, "work")
    for x, y, r in ((-12.25, -4.88, 8), (-11.05, -5.75, -6)):
        planks(M, frame(x, y, 0.05, r), 0, 0, 0, 0.70, 0.16, 3)

    for x, y, f, k in ((2.75, -11.75, 20, "barrow"), (6.05, -5.35, 90, "cart"), (-12.0, -5.5, 10, "cart"), (-10.6, -5.55, 180, "barrow"), (12.0, -4.2, 175, "cart")):
        T.put(k, x, y, 0.0, f)


def build_city_base():
    """Build ground, river, bridges, quays, streets and fleet; returns the collection `LDN_Base`."""
    coll = LC.get_or_create_collection(LC.COLL_BASE, clear=True)
    M = Mesher()
    T = Traffic(M, random.Random(1851))
    fleet = _build_fleet(M, random.Random(1749))
    _build_plan(M, random.Random(1862))
    _build_banks(M, random.Random(1870))
    _build_dock(M, random.Random(1828), fleet)
    _build_water(coll, _material, fleet.boats)
    _ripples(M, random.Random(1814), fleet.boats)
    _build_tower_bridge(M, T, random.Random(1894))
    _build_london_bridge(M, T, random.Random(1831))
    _build_westminster_bridge(M, T, random.Random(1862))
    _build_street_life(M, T, random.Random(1888))
    _build_circus(M, T, random.Random(1893))
    _build_open_spaces(M, T, random.Random(1840))
    M.finish("LDN_Base", coll, _material)
    return coll


if __name__ == "__main__":
    build_city_base()
