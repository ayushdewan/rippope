"""The ordinary city of the London atlas (`LDN_CityFabric`): terraces, trades, churches, squares and the hazy skyline.

`build_city_fabric()` fills everything that is not a landmark, the river, a street or an open space of `city_base.py`:

  1. `_quarters`  hand-placed works that own a whole block: cotton mills, vitriol works, furniture makers, printing houses,
     pottery, glassworks, brewery, tannery, brickfield, shipyard with ropewalk, gasworks and a railway goods yard,
     plus single public buildings (pavilion, theatre, crescent, market hall, hospital, workhouse, prison) and 12 steeples.
  2. `_line_streets`  joined-up terraces along both sides of every street of `london_coords.STREETS`.
  3. `_fill_blocks`  back streets, workshops, yards and gardens in whatever ground is left.
  4. `_far_city`  plain massing that fades towards the horizon behind a veil of haze.

A raster `Plan` keeps every footprint off streets, pavements, open spaces, river, landmarks and other footprints, and
`headroom()` caps the height of whatever stands between the camera and a landmark, the river or a main street.
Geometry is gathered per material in `Geo` as plain lists, so a quarter of a million faces build in a few seconds.
"""

from __future__ import annotations

import math
import pathlib
import random
import sys
from contextlib import contextmanager

import numpy as np

_THIS_DIR = pathlib.Path(__file__).resolve().parent
for _p in (str(_THIS_DIR.parent), str(_THIS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import london_coords as LC  # noqa: E402
import engraving_style as es  # noqa: E402
from city_base import in_open_space, terrain_z_at  # noqa: E402
from victorian_kit import WASHES  # noqa: E402

TAU = 2 * math.pi
CAM = LC.CAM_LOCATION
PAVEMENT = 0.12    # facades start this far from the kerb
FRONT_Y = -11.55   # the plate ends just beyond this line; anything south of it would only hide the foreground
OPEN_PAD = 0.35    # houses and trees are centred at least this far from an open space
HAZE_HEX = "#CBBEA3"
HAZE_MIX = (0.0, 0.08, 0.22, 0.42, 0.56, 0.66, 0.70)

PALETTE = {
    "stock": "#BFA269", "stock2": "#A98C5E", "red": "#9C5B46", "red2": "#AF6B4F", "sooty": "#6A5D52", "plumbrick": "#7E5348",
    "stucco": "#E2D7BF", "blush": "#D6B79C", "duckegg": "#B4BDB4", "stone": "#DDD3BD", "sand": "#CDB388", "trim": "#E6DCC6",
    "slate": "#66707A", "slate2": "#555D65", "tile": "#AC664B", "lead": "#828A8F", "roofbrown": "#76614F", "pane": "#41474A",
    "skyglass": "#A9BDBD", "pot": "#C07A52", "yard": "#C2AE89", "dirt": "#A58D69", "setts": "#A79C88", "lawn": "#8C9A66",
    "timberlight": "#C39B62", "timberdark": "#7A5B3F", "rust": "#96543C", "gasgreen": "#5F7F76", "gasred": "#9A5444", "crimsonp": "#8E3B36",
    "acidsmoke": "#C9C07A", "smoke": "#DDD4C1", "darksmoke": "#A89D8C", "white": "#F0EADA", "bluepaint": "#4C6A86",
    "iron": "#423D3A", "brass": "#C4A058", "ochre": "#C08A45", "sage": "#6F7F56",
}
SHOP_PAINT = ("moss", "madder", "indigo", "umber", "teal", "plum", "coal", "crimsonp", "bluepaint")
COATS = ("indigo", "umber", "moss", "plum", "charcoal", "madder", "slateblue", "soot")


def _material(name: str, level: int):
    hex_str = PALETTE.get(name) or WASHES.get(name) or name
    a = HAZE_MIX[level]
    rgb = [int(hex_str[i:i + 2], 16) * (1 - a) + int(HAZE_HEX[i:i + 2], 16) * a for i in (1, 3, 5)]
    soft = name in ("smoke", "darksmoke", "acidsmoke", "pane", "skyglass", "white")
    return es.make_engraved_material(
        f"Fab_{name.strip('#')}_{level}", es.hex_to_linear_rgb("#%02X%02X%02X" % tuple(int(c) for c in rgb)), hatch_scale=17.0,
        roughness=0.9, hatch_strength=(0.18 if soft else 0.40) * (1 - 0.13 * level), watercolor_var=0.12 if soft else 0.18,
    )


def haze_at(y: float) -> int:
    return 0 if y < 8.3 else 1 if y < 11.2 else 2 if y < 14.2 else 3 if y < 17.2 else 4 if y < 19.4 else 5 if y < 22.3 else 6


def lod_at(y: float) -> int:
    return 0 if y < -5.6 else 1 if y < 11.3 else 2


# ----------------------------------------------------------------------------------------------------------------------
# Geometry store
# ----------------------------------------------------------------------------------------------------------------------
def _icosphere(detail):
    import bmesh

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1.0)
    bm.verts.index_update()
    out = [tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return out


class Geo:
    """Lists of vertices and faces per material, written through a movable local frame (x right, y away, z up)."""

    def __init__(self, seed=1851):
        self.rng = random.Random(seed)
        self.store = {}
        self.frame = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0)  # cos, sin, x, y, z, scale
        self.level = 0
        self.fine = False
        self.foot = 0.0
        self.ico = {d: _icosphere(d) for d in (1, 2)}
        self.ico[0] = ([(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)],
                       [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)])
        self._strings = {}

    @contextmanager
    def at(self, x, y, z=0.0, deg=0.0, k=1.0):
        old = self.frame
        c, s, ox, oy, oz, kk = old
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        self.frame = (c * ca - s * sa, s * ca + c * sa, ox + (c * x - s * y) * kk, oy + (s * x + c * y) * kk, oz + z * kk, kk * k)
        yield self
        self.frame = old

    @contextmanager
    def lot(self, x, y, z, deg=0.0):
        """Frame for something that stands on the terrain at height `z`."""
        self.foot = z - 0.10 if z > 1e-3 else 0.0
        self.level = haze_at(y)
        with self.at(x, y, z, deg):
            yield self

    @contextmanager
    def no_ink(self, on=True):
        """What is drawn inside keeps its colour but gets no outline, which would blot out hair-fine detail."""
        old, self.fine = self.fine, self.fine or on
        yield self
        self.fine = old

    def world(self, x, y):
        c, s, ox, oy, _, k = self.frame
        return ox + (c * x - s * y) * k, oy + (s * x + c * y) * k

    def sees(self, nx=0.0, ny=-1.0, x=0.0, y=0.0):
        """Whether the camera can see a wall at local `(x, y)` with local outward normal `(nx, ny)`."""
        c, s = self.frame[:2]
        wx, wy = self.world(x, y)
        return (c * nx - s * ny) * (CAM[0] - wx) + (s * nx + c * ny) * (CAM[1] - wy) > 0.02 * abs(CAM[1] - wy)

    def add(self, mat, verts, faces, smooth=False):
        vs, fs = self.store.setdefault((mat, self.level, smooth, self.fine), ([], []))
        n = len(vs)
        c, s, ox, oy, oz, k = self.frame
        ck, sk = c * k, s * k
        foot = self.foot  # walls may sink a little into a slope, never below flat ground: Freestyle would ink them through it
        vs.extend([(ox + ck * x - sk * y, oy + sk * x + ck * y, max(foot, oz + k * z)) for x, y, z in verts])
        fs.extend([tuple([i + n for i in f]) for f in faces])

    # ---- solids: `(x, y)` is the centre, `z` the foot; undersides are left out -----------------------------------------
    def prism(self, mat, pts, z0, z1, top=None):
        n = len(pts)
        verts = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
        faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        if top is None:
            self.add(mat, verts, faces + [tuple(range(n, 2 * n))])
        else:
            self.add(mat, verts, faces)
            self.add(top, verts[n:], [tuple(range(n))])

    def box(self, mat, x, y, z, sx, sy, sz, top=None):
        a, b = sx / 2, sy / 2
        self.prism(mat, ((x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)), z, z + sz, top)

    def frustum(self, mat, x, y, z, sx, sy, tx, ty, h, top=None):
        a, b, c, d = sx / 2, sy / 2, tx / 2, ty / 2
        v = [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z),
             (x - c, y - d, z + h), (x + c, y - d, z + h), (x + c, y + d, z + h), (x - c, y + d, z + h)]
        self.add(mat, v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        self.add(top or mat, v[4:], [(0, 1, 2, 3)])

    def gable(self, wall, roof, x, y, z, sx, sy, h, axis="x", eave=0.018):
        """Pitched roof over a `sx` by `sy` block; `axis` is the direction of its ridge."""
        if axis == "x":
            a, b, e = sx / 2, sy / 2, eave * h / (sy / 2)
            v = [(x - a, y - b, z), (x - a, y + b, z), (x - a, y, z + h), (x + a, y - b, z), (x + a, y + b, z), (x + a, y, z + h)]
            r = [(x - a, y - b - eave, z - e), (x + a, y - b - eave, z - e), (x + a, y, z + h), (x - a, y, z + h), (x + a, y + b + eave, z - e), (x - a, y + b + eave, z - e)]
        else:
            a, b, e = sx / 2, sy / 2, eave * h / (sx / 2)
            v = [(x + a, y - b, z), (x - a, y - b, z), (x, y - b, z + h), (x + a, y + b, z), (x - a, y + b, z), (x, y + b, z + h)]
            r = [(x + a + eave, y - b, z - e), (x + a + eave, y + b, z - e), (x, y + b, z + h), (x, y - b, z + h), (x - a - eave, y + b, z - e), (x - a - eave, y - b, z - e)]
        self.add(wall, v, [(0, 2, 1), (3, 4, 5)])
        self.add(roof, r, [(0, 1, 2, 3), (3, 2, 4, 5)])

    def hip(self, roof, x, y, z, sx, sy, h, eave=0.02):
        a, b = sx / 2 + eave, sy / 2 + eave
        base = [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)]
        if a >= b:
            r = a - b + 1e-4
            self.add(roof, base + [(x - r, y, z + h), (x + r, y, z + h)], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)])
        else:
            r = b - a
            self.add(roof, base + [(x, y - r, z + h), (x, y + r, z + h)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)])

    def lathe(self, mat, x, y, z, profile, n=12, smooth=False, cap=True, turn=0.0):
        v = [(x + math.cos(TAU * i / n + turn) * r, y + math.sin(TAU * i / n + turn) * r, z + h) for r, h in profile for i in range(n)]
        f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(profile) - 1) for i in range(n)]
        if cap:
            f.append(tuple(range((len(profile) - 1) * n, len(profile) * n)))
        self.add(mat, v, f, smooth)

    def cyl(self, mat, x, y, z, r0, r1, h, n=10, cap=True, smooth=False):
        self.lathe(mat, x, y, z, ((r0, 0), (r1, h)), n, smooth, cap)

    def cone(self, mat, x, y, z, r, h, n=8, turn=0.0):
        v = [(x + math.cos(TAU * i / n + turn) * r, y + math.sin(TAU * i / n + turn) * r, z) for i in range(n)] + [(x, y, z + h)]
        self.add(mat, v, [(i, (i + 1) % n, n) for i in range(n)])

    def dome(self, mat, x, y, z, r, h, n=14, rings=5):
        self.lathe(mat, x, y, z, [(max(1e-3, r * math.cos(math.pi / 2 * k / rings)), h * math.sin(math.pi / 2 * k / rings)) for k in range(rings + 1)], n, True, False)

    def ball(self, mat, x, y, z, r, sx=1.0, sy=1.0, sz=1.0, detail=1, smooth=True):
        vs, fs = self.ico[detail]
        self.add(mat, [(x + a * r * sx, y + b * r * sy, z + c * r * sz) for a, b, c in vs], fs, smooth)

    def tube(self, mat, pts, r, n=6, smooth=True):
        """Pipe, rope or round log through `pts`, with a flat end on each side."""
        for p, q in zip(pts, pts[1:]):
            d = [b - a for a, b in zip(p, q)]
            m = math.sqrt(sum(c * c for c in d)) or 1.0
            d = [c / m for c in d]
            u = (d[1], -d[0], 0.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
            m = math.sqrt(sum(c * c for c in u))
            u = [c / m for c in u]
            w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
            ring = [[(u[k] * math.cos(TAU * i / n) + w[k] * math.sin(TAU * i / n)) * r for k in range(3)] for i in range(n)]
            v = [tuple(p[k] + o[k] for k in range(3)) for o in ring] + [tuple(q[k] + o[k] for k in range(3)) for o in ring]
            self.add(mat, v, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], smooth)
            self.add(mat, v, [tuple(range(n)), tuple(range(n, 2 * n))])

    def beam(self, mat, p, q, w):
        self.tube(mat, (p, q), w * 0.62, n=4, smooth=False)

    def quad(self, mat, a, b, c, d):
        self.add(mat, (a, b, c, d), ((0, 1, 2, 3),))

    def ground(self, mat, x0, y0, x1, y1, z=0.012):
        self.quad(mat, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))

    def strip(self, mat, x0, x1, y, z, h, lean=0.0):
        """Upright panel facing the front of the local frame."""
        self.quad(mat, (x0, y, z), (x1, y, z), (x1, y + lean, z + h), (x0, y + lean, z + h))

    def arch(self, mat, x, y, z, w, h, n=4):
        """Round-headed opening on a wall that faces the front of the local frame."""
        r = w / 2
        v = [(x - r, y, z), (x + r, y, z)] + [(x + r * math.cos(math.pi * i / n), y, z + h - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
        self.add(mat, v, [tuple(range(len(v)))])

    # ---- lettering and smoke -------------------------------------------------------------------------------------------
    def text(self, mat, string, x, y, z, size, width=9.0):
        """Flat lettering centred on `(x, z)`, facing the front of the local frame, no wider than `width`."""
        import bpy

        if string not in self._strings:
            curve = bpy.data.curves.new("fab_txt", "FONT")
            curve.body, curve.size, curve.resolution_u = string, 1.0, 1
            curve.align_x, curve.align_y, curve.offset = "CENTER", "CENTER", 0.012
            obj = bpy.data.objects.new("fab_txt", curve)
            bpy.context.scene.collection.objects.link(obj)
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            self._strings[string] = [tuple(v.co) for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons]
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.curves.remove(curve)
            bpy.data.meshes.remove(mesh)
        vs, fs = self._strings[string]
        size = min(size, width / (max(v[0] for v in vs) - min(v[0] for v in vs)))
        with self.no_ink():
            self.add(mat, [(x + a * size, y, z + b * size) for a, b, _ in vs], fs)

    def sign(self, string, x, y, z, w, h, board="coal", ink="cream"):
        """Lettered board on a wall that faces the front of the local frame."""
        if not self.sees(0, -1, x, y):
            return
        self.box(board, x, y - 0.012, z, w, 0.024, h)
        self.text(ink, string, x, y - 0.029, z + h * 0.48, h * 1.02, w * 0.92)

    def smoke(self, x, y, z, s=1.0, puffs=9, mat="smoke", drift=1.0):
        """Plume that rolls up, leans east with the wind and breaks into smaller puffs."""
        j = self.rng.uniform
        for i in range(puffs):
            t = i / max(1, puffs - 1)
            r = (0.055 + 0.17 * math.sin(math.pi * min(1.0, 0.12 + t * 0.92)) ** 0.8) * s
            cx, cy, cz = x + drift * s * puffs * 0.125 * t ** 1.35, y + s * puffs * 0.03 * t, z + s * puffs * 0.105 * t ** 0.85
            for _ in range(2 if t < 0.8 else 1):
                self.ball(mat, cx + j(-0.4, 0.4) * r, cy + j(-0.4, 0.4) * r, cz + j(-0.35, 0.35) * r, r * j(0.75, 1.05), detail=2 if r > 0.13 else 1)

    def finish(self, coll):
        import bpy

        no_ink = LC.get_or_create_collection("NoInk", clear=False)  # shared with other modules
        for obj in [o for o in no_ink.objects if o.name.startswith("Fab_")]:
            bpy.data.objects.remove(obj, do_unlink=True)
        for (mat, level, smooth, fine), (vs, fs) in self.store.items():
            mesh = bpy.data.meshes.new(f"Fab_{mat.strip('#')}_{level}{'s' if smooth else ''}{'_fine' if fine else ''}")
            mesh.from_pydata(vs, [], fs)
            mesh.polygons.foreach_set("use_smooth", [smooth] * len(fs))
            mesh.materials.append(_material(mat, level))
            mesh.update()
            LC.link_only(bpy.data.objects.new(mesh.name, mesh), no_ink if fine else coll)


# ----------------------------------------------------------------------------------------------------------------------
# Where things may stand, and how tall
# ----------------------------------------------------------------------------------------------------------------------
class Plan:
    RES, X0, X1, Y0, Y1 = 0.05, -27.0, 27.0, -13.4, 22.4

    def __init__(self):
        xs = np.arange(self.X0, self.X1, self.RES) + self.RES / 2
        ys = np.arange(self.Y0, self.Y1, self.RES) + self.RES / 2
        X, Y = np.meshgrid(xs, ys)
        self.taken = np.zeros(X.shape, bool)
        self.built = np.zeros(X.shape, bool)
        for half_w, pts in LC.STREETS:
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                dx, dy = bx - ax, by - ay
                t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
                self.taken |= (X - ax - t * dx) ** 2 + (Y - ay - t * dy) ** 2 < (half_w + PAVEMENT - 0.02) ** 2  # `free` checks corners exactly
        for bx in (LC.TOWER_BRIDGE_X, LC.LONDON_BRIDGE_X, LC.WESTMINSTER_BRIDGE_X):
            self.taken |= (np.abs(X - bx) < 0.75) & (np.abs(Y - LC.thames_y_at(bx)) < LC.THAMES_HALF_WIDTH + 1.18)
        for ch, d in LC.DISTRICTS.items():
            self.taken |= np.hypot(X - d.x, Y - d.y) < LC.HERO_CLEARANCE_RADIUS[ch] + 0.03
        # Open spaces: no footprint may touch one, and no house may be centred within `OPEN_PAD` of one.
        self.near_open = np.zeros(X.shape, bool)
        for j in np.flatnonzero(ys < 7.0):
            y = float(ys[j])
            for i in range(int(8.0 / self.RES), len(xs) - int(8.0 / self.RES)):  # |x| < 19 covers the plate this far south
                if in_open_space(float(xs[i]), y, OPEN_PAD):
                    self.near_open[j, i] = True
                    self.taken[j, i] |= in_open_space(float(xs[i]), y, 0.04)

    def _cells(self, cx, cy, deg, w, d):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        u = np.linspace(-w / 2, w / 2, max(2, int(w / 0.045) + 1))[None, :]
        v = np.linspace(-d / 2, d / 2, max(1, int(d / 0.045)) + 1)[:, None]
        ix = ((cx + u * c - v * s - self.X0) / self.RES).astype(int)
        iy = ((cy + u * s + v * c - self.Y0) / self.RES).astype(int)
        if ix.min() < 0 or iy.min() < 0 or ix.max() >= self.taken.shape[1] or iy.max() >= self.taken.shape[0]:
            return None
        return iy, ix

    def free(self, cx, cy, deg, w, d, house=True):
        """Whether a `w` by `d` lot fits. The insets here and in `take` keep joined lots from sharing a raster cell."""
        cells = self._cells(cx, cy, deg, w - 0.05, d - 0.05)
        if cells is None or self.taken[cells].any():
            return False
        if not house:
            return True
        return not self.near_open[self._cells(cx, cy, deg, w - 0.05, 0.0)].any() and self._off_pavement(cx, cy, deg, w, d)

    @staticmethod
    def _off_pavement(cx, cy, deg, w, d):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return all(LC.street_distance(cx + a * w / 2 * c - b * d / 2 * s, cy + a * w / 2 * s + b * d / 2 * c) >= PAVEMENT for a in (-1, 1) for b in (-1, 1))

    def free_box(self, x0, y0, w, d):
        """Fast `free` for an axis-aligned house lot given by its south-west corner."""
        i0, i1 = int((x0 + 0.025 - self.X0) / self.RES), int((x0 + w - 0.025 - self.X0) / self.RES) + 1
        j0, j1 = int((y0 + 0.025 - self.Y0) / self.RES), int((y0 + d - 0.025 - self.Y0) / self.RES) + 1
        return (not self.taken[j0:j1, i0:i1].any() and not self.near_open[(j0 + j1) // 2, i0:i1].any()
                and self._off_pavement(x0 + w / 2, y0 + d / 2, 0, w, d))

    def take(self, cx, cy, deg, w, d, built=True):
        cells = self._cells(cx, cy, deg, w - 0.06, d - 0.06)
        if cells is not None:
            self.taken[cells] = True
            self.built[cells] |= built

    def has_neighbour(self, x0, y0, w, d, reach=0.35):
        i0, i1 = int((x0 - reach - self.X0) / self.RES), int((x0 + w + reach - self.X0) / self.RES) + 1
        j0, j1 = int((y0 - reach - self.Y0) / self.RES), int((y0 + d + reach - self.Y0) / self.RES) + 1
        return bool(self.built[max(0, j0):j1, max(0, i0):i1].any())


def in_frame(x, y, h=0.6):
    """Whether something at `(x, y)` can appear on the plate or throw a shadow into it."""
    z = terrain_z_at(x, y)
    return -0.06 < LC.project_world_to_uv(x, y, z)[0] < 1.045 and LC.project_world_to_uv(x, y, z + h)[1] < 1.03


# Main streets that cross the whole plate stay visible over the roofs in front of them: (points, how much may be hidden).
_VISTAS = [(pts, 0.34 if pts[0][1] > 0 else 0.30 if pts[0][1] > -9 else 0.10) for _, pts in LC.STREETS if pts[0][0] < -29 and pts[-1][0] > 29 and pts[0][1] < 9.5]


FORECOURTS = (  # west, south, east, north, height: kept low so that what stands behind can be read
    (1.5, -14.0, 4.3, -10.8, 0.18),   # the circus
    (-4.1, 4.9, -1.9, 5.92, 0.30),    # pottery
    (3.1, 5.0, 6.9, 6.06, 0.34),      # printing houses
    (-1.2, 2.5, 2.7, 5.1, 0.25),      # portico of the Exchange
    (7.8, -10.0, 10.8, -9.1, 0.50),   # churchyard
)


def headroom(x, y, half=0.3):
    """Greatest height at `(x, y)` that leaves landmarks, the river, the circus and the main streets in view."""
    best = 9.0
    river = LC.thames_y_at(x)
    south = river - LC.THAMES_HALF_WIDTH
    if y < river:
        best = 0.52 if y > south - 2.55 else CAM[2] * (1 - (y - CAM[1]) / (south - 0.1 - CAM[1])) + 0.16
    for x0, y0, x1, y1, h in FORECOURTS:
        if x0 < x < x1 and y0 < y < y1:
            best = min(best, h)
    for d in LC.DISTRICTS.values():
        front = d.y - d.radius
        if y < front:
            s = (y - CAM[1]) / (front - CAM[1])
            if abs(x - CAM[0] - (d.x - CAM[0]) * s) < d.radius * 0.92 * s + half:
                best = min(best, CAM[2] + (0.34 - CAM[2]) * s)
    for pts, hide in _VISTAS:
        sy = float(np.interp(x, [p[0] for p in pts], [p[1] for p in pts]))
        if sy - 2.0 < y < sy:
            best = min(best, CAM[2] * (1 - (y - CAM[1]) / (sy - CAM[1])) + hide)
    return best


# ----------------------------------------------------------------------------------------------------------------------
# Small things: people, horses, goods, trees
# ----------------------------------------------------------------------------------------------------------------------
def _fine(draw):
    """Decorator for props too small to carry an outline."""
    def wrapped(g, *args, **kwargs):
        with g.no_ink():
            return draw(g, *args, **kwargs)
    return wrapped


@_fine
def person(g, x, y, z=0.012, skirt=None, k=1.0):
    r = g.rng
    skirt = r.random() < 0.35 if skirt is None else skirt
    coat = r.choice(COATS)
    with g.at(x, y, z, r.uniform(0, 360), k):
        if skirt:
            g.cyl(coat, 0, 0, 0, 0.034, 0.014, 0.125, n=6)
            g.ball("cream", 0, 0, 0.142, 0.020, detail=0)
        else:
            g.box("coal", 0, 0, 0, 0.030, 0.026, 0.06)
            g.box(coat, 0, 0, 0.055, 0.044, 0.032, 0.075)
            g.ball("skin", 0, 0, 0.146, 0.016, detail=0)
            g.cyl("coal", 0, 0, 0.154, 0.019, 0.017, 0.022 if r.random() < 0.6 else 0.042, n=6)


@_fine
def horse(g, x, y, z=0.012, deg=0.0, mat=None):
    mat = mat or g.rng.choice(("bay", "chestnut", "dapple", "umber"))
    with g.at(x, y, z, deg):
        g.box(mat, 0, 0, 0.085, 0.15, 0.052, 0.058)
        for a in (-0.06, 0.06):
            for b in (-0.017, 0.017):
                g.box(mat, a, b, 0, 0.018, 0.015, 0.088)
        g.beam(mat, (0.065, 0, 0.125), (0.105, 0, 0.185), 0.036)
        g.beam(mat, (0.098, 0, 0.186), (0.145, 0, 0.162), 0.028)
        g.beam("coal", (-0.075, 0, 0.13), (-0.095, 0, 0.06), 0.014)


def wagon(g, x, y, z=0.012, deg=0.0, load="barrels", horses=1, body="crimsonp"):
    """Dray or cart with its load, driver and horses."""
    with g.at(x, y, z, deg):
        g.box(body, 0, 0, 0.075, 0.27, 0.13, 0.022)
        for a in (-0.085, 0.085):
            for b in (-0.072, 0.072):
                g.tube("umber", ((a, b - 0.006, 0.048), (a, b + 0.006, 0.048)), 0.048, n=9)
        if load == "barrels":
            for i in range(4):
                g.cyl("timberdark", -0.095 + 0.063 * i, -0.03, 0.097, 0.028, 0.028, 0.062, n=8)
                g.cyl("timberdark", -0.095 + 0.063 * i, 0.032, 0.097, 0.028, 0.028, 0.062, n=8)
        elif load == "rolls":
            for i in range(3):
                g.tube("white", ((-0.085 + 0.085 * i, -0.055, 0.137), (-0.085 + 0.085 * i, 0.055, 0.137)), 0.040, n=9)
        elif load == "planks":
            g.box("timberlight", 0.0, 0, 0.097, 0.36, 0.09, 0.045)
        elif load == "coal":
            g.frustum("coal", 0, 0, 0.097, 0.25, 0.12, 0.08, 0.03, 0.055)
        elif load == "bales":
            for i in range(3):
                g.box("cream", -0.085 + 0.085 * i, 0, 0.097, 0.072, 0.10, 0.065)
        for h in range(horses):
            horse(g, 0.27 + 0.19 * h, 0, 0, 0)
        person(g, 0.145, 0, 0.075, skirt=False)


def barrel(g, x, y, z=0.012, k=1.0, mat="timberdark"):
    g.lathe(mat, x, y, z, ((0.026 * k, 0), (0.034 * k, 0.04 * k), (0.026 * k, 0.082 * k)), n=8)


def heap(g, mat, x, y, r, h, z=0.0):
    j, n = g.rng.uniform, 9
    v = [(x + math.cos(TAU * i / n) * r * f * j(0.86, 1.12), y + math.sin(TAU * i / n) * r * f * j(0.86, 1.12), z + h * q * j(0.92, 1.06))
         for f, q in ((1.0, 0.0), (0.66, 0.52), (0.28, 0.90)) for i in range(n)]
    v.append((x, y, z + h))
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)]
    g.add(mat, v, f + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)])


def planks(g, x, y, w, d, h, mat="timberlight", z=0.012):
    """Timber seasoning in open layers."""
    n = max(2, int(h / 0.055))
    for i in range(n):
        g.box(mat, x, y, z + i * h / n, w * (1 - 0.04 * (i % 2)), d * (1 - 0.08 * ((i + 1) % 2)), h / n * 0.62)


def tree(g, x, y, z=0.0, k=1.0, mat="sage"):
    """Plane tree of five leaf clumps. Draws nothing on or beside an open space, which has its own planting."""
    if in_open_space(*g.world(x, y), OPEN_PAD):
        return
    r = g.rng
    g.cyl("umber", x, y, z, 0.022 * k, 0.014 * k, 0.17 * k, n=5, cap=False)
    turn = r.uniform(0, TAU)
    for i in range(5):
        a, q = turn + i * TAU / 4, (0.075 if i else 0.0) * k
        g.ball(mat, x + math.cos(a) * q, y + math.sin(a) * q, z + (0.21 + 0.035 * (i % 2) + (0.0 if i else 0.09)) * k, r.uniform(0.075, 0.10) * k, detail=1, smooth=False)


@_fine
def washing(g, x0, x1, y, z=0.012):
    r = g.rng
    for x in (x0, x1):
        g.beam("timberdark", (x, y, z), (x, y, z + 0.21), 0.012)
    x = x0 + 0.02
    while x < x1 - 0.05:
        w = r.uniform(0.045, 0.085)
        g.strip(r.choice(("white", "white", "cream", "linen", "rose", "slateblue")), x, min(x1, x + w), y, z + 0.09, 0.11, 0.012)
        x += w + 0.014


def stack(g, x, y, z, h, r=0.09, mat="red", band="trim", smoke=0.0, smoke_mat="darksmoke", puffs=9):
    """Works chimney with a corbelled crown."""
    g.box(mat, x, y, z - 0.05, r * 2.9, r * 2.9, h * 0.12 + 0.05)
    g.lathe(mat, x, y, z, ((r, h * 0.10), (r * 0.62, h * 0.92), (r * 0.86, h * 0.945), (r * 0.86, h * 0.985), (r * 0.7, h)), n=10)
    for f in (0.42, 0.68):
        q = r * (1 - 0.38 * f) * 1.07
        g.lathe(band, x, y, z + h * f, ((q, 0), (q, h * 0.014)), n=10)
    g.lathe("coal", x, y, z + h + 0.003, ((r * 0.5, 0), (r * 0.5, 0.002)), n=8)
    if smoke:
        g.smoke(x, y, z + h, s=smoke, puffs=puffs, mat=smoke_mat)


def pots(g, x, y, z, sx, sy, h, mat, n=2):
    """House chimney stack with its clay pots."""
    g.box(mat, x, y, z, sx, sy, h)
    g.box("trim", x, y, z + h, sx + 0.02, sy + 0.02, 0.014)
    for i in range(n):
        for b in ((-1, 1) if sy > 0.12 else (0,)):
            with g.no_ink():
                g.lathe("pot", x + (i - (n - 1) / 2) * sx / n * 0.95, y + b * sy * 0.26, z + h + 0.014, ((0.017, 0), (0.012, 0.055)), n=5)


# ----------------------------------------------------------------------------------------------------------------------
# Terraced houses, shops and pubs
# ----------------------------------------------------------------------------------------------------------------------
FLOOR0, FLOOR = 0.27, 0.225

SHOP_SIGNS = ("TEA", "HATS", "BOOTS", "PIES", "DRAPER", "CHEMIST", "TOYS", "BAKER", "GROCER", "CLOCKS", "CHINA", "WINES", "TAILOR", "BOOKS", "COFFEE", "OYSTERS",
              "SADDLER", "CIGARS", "CORN", "GLOVES", "OPTICIAN", "MUSIC", "SILKS", "TINWARE", "CUTLER", "LACE", "UMBRELLAS", "SEEDS")
PUB_SIGNS = ("THE ANCHOR", "RED LION", "THE SHIP", "THE CROWN", "KING'S HEAD", "HOP POLE", "THE PLOUGH", "WHITE HART", "THE BELL", "BLUE POSTS")
STYLES = (  # wall, trim, roof, roof shapes it takes
    ("stock", "trim", "slate", ("ridge", "parapet", "mansard")), ("stock2", "trim", "slate2", ("ridge", "parapet")), ("red", "trim", "slate", ("ridge", "gablet", "mansard")),
    ("red2", "stone", "tile", ("ridge", "gablet")), ("sooty", "sand", "slate2", ("ridge", "parapet")), ("stucco", "white", "lead", ("parapet", "mansard")),
    ("blush", "white", "slate", ("parapet", "ridge")), ("plumbrick", "trim", "tile", ("ridge", "gablet")), ("duckegg", "white", "slate", ("parapet", "mansard")), ("stock", "red", "tile", ("ridge", "gablet")),
)


def windows(g, w, zs, n, ww, wh, lod, trim="trim", arch=False, x0=0.0, y=0.0):
    """Rows of windows on the plane `y`, facing the front of the local frame. Dark panes need no outline."""
    if not g.sees(0, -1, x0, y):
        return
    with g.no_ink():
        for z in zs:
            for i in range(n):
                x = x0 - w / 2 + w * (i + 0.5) / n
                if arch:
                    g.arch("pane", x, y - 0.006, z, ww, wh)
                elif lod < 2:
                    g.strip(trim, x - ww / 2 - 0.014, x + ww / 2 + 0.014, y - 0.004, z - 0.018, wh + 0.034)
                    g.strip("pane", x - ww / 2, x + ww / 2, y - 0.008, z, wh * 0.46)
                    g.strip("pane", x - ww / 2, x + ww / 2, y - 0.008, z + wh * 0.54, wh * 0.46)
                else:
                    g.strip("pane", x - ww / 2, x + ww / 2, y - 0.006, z, wh)


def shopfront(g, w, lod, pub=False):
    r = g.rng
    paint = r.choice(SHOP_PAINT)
    g.box(paint, 0, -0.012, 0, w * 0.97, 0.024, FLOOR0 - 0.055)
    light = r.random() < 0.5
    g.box("trim" if light else paint, 0, -0.018, FLOOR0 - 0.055, w, 0.036, 0.058)
    name = r.choice(PUB_SIGNS if pub else SHOP_SIGNS)
    if lod == 0 or pub:
        g.text("coal" if light else "cream", name, 0, -0.040, FLOOR0 - 0.027, 0.066, w * 0.9)
    else:
        with g.no_ink():
            g.strip("coal" if light else "cream", -w * 0.3, w * 0.3, -0.040, FLOOR0 - 0.036, 0.018)
    n = max(2, round(w / 0.16))
    for i in range(n):
        x = -w / 2 + w * (i + 0.5) / n
        door = i == n // 2
        with g.no_ink():
            g.strip("coal" if door else "ember" if pub else "skyglass", x - w / n * 0.40, x + w / n * 0.40, -0.027, 0.012 if door else 0.05, 0.19 if door else 0.15)
    if pub:
        g.beam("iron", (w * 0.42, 0, FLOOR0 + 0.17), (w * 0.42, -0.12, FLOOR0 + 0.17), 0.012)
        g.box(r.choice(("madder", "indigo", "moss")), w * 0.42, -0.08, FLOOR0 + 0.045, 0.016, 0.075, 0.11)
        g.ball("ember", -w * 0.3, -0.06, FLOOR0 + 0.01, 0.024, detail=0)
    elif r.random() < 0.65:
        a, b = r.choice((("madder", "cream"), ("indigo", "cream"), ("moss", "cream"), ("weld", "white"), ("linen", "white")))
        k = max(4, int(w / 0.07))
        for i in range(k):
            x0, x1 = -w * 0.46 + w * 0.92 * i / k, -w * 0.46 + w * 0.92 * (i + 1) / k
            with g.no_ink():
                g.quad(a if i % 2 else b, (x0, -0.10, 0.165), (x1, -0.10, 0.165), (x1, -0.03, 0.210), (x0, -0.03, 0.210))


def house(g, w, d, floors, style, roof, lod, kind="house", ends=(False, False), flip=False):
    """One lot of a terrace. Local origin: middle of the front wall at ground level; the front faces -y."""
    r = g.rng
    wall, trim, slates, _ = style
    H = FLOOR0 + (floors - 1) * FLOOR
    g.box(wall, 0, d / 2, -0.25, w, d, H + 0.25)
    front, back = g.sees(0, -1), g.sees(0, 1, 0, d)
    n = max(1, round(w / 0.185))
    ww, wh = min(0.092, w / n * 0.5), 0.135
    if roof == "ridge":
        h = d * r.uniform(0.30, 0.36)
        g.gable(wall, slates, 0, d / 2, H, w, d, h)
        if front and lod < 2 and w > 0.42 and r.random() < 0.45:
            for x in ((-w * 0.24, w * 0.24) if w > 0.5 else (0,)):
                g.box(trim, x, d * 0.18, H + 0.02, 0.10, d * 0.20, 0.115, top=slates)
                g.strip("pane", x - 0.032, x + 0.032, d * 0.08 - 0.005, H + 0.04, 0.075)
    elif roof == "gablet":
        h = min(0.26, w * 0.42)
        g.gable(wall, slates, 0, d / 2, H, w, d, h, axis="y")
        for seen, y, s in ((front, -0.006, 1), (back, d + 0.006, -1)):
            if seen:
                g.quad("pane", (-0.035 * s, y, H + 0.02), (0.035 * s, y, H + 0.02), (0.035 * s, y, H + 0.11), (-0.035 * s, y, H + 0.11))
    elif roof == "mansard":
        h = 0.17
        g.frustum(slates, 0, d / 2, H, w, d, w, d - 0.20, h, top="lead")
        if front or back:
            k = max(1, round(w / 0.26))
            y, s = (0.055, 1) if front else (d - 0.055, -1)
            for i in range(k):
                x = -w / 2 + w * (i + 0.5) / k
                g.box(trim, x, y, H + 0.012, 0.105, 0.09, 0.125, top="lead")
                g.quad("pane", *[(x + a * s * 0.034, y - s * 0.048, H + 0.03 + b) for a, b in ((-1, 0), (1, 0), (1, 0.08), (-1, 0.08))])
    else:
        h = 0.055
        for x, y, sx, sy in ((0, 0.018, w, 0.036), (0, d - 0.018, w, 0.036), (-w / 2 + 0.014, d / 2, 0.028, d), (w / 2 - 0.014, d / 2, 0.028, d)):
            g.box(wall if sx < sy else trim, x, y, H, sx, sy, h)
        g.hip(slates, 0, d / 2, H + 0.004, w - 0.08, d - 0.10, 0.075, eave=0)
        if lod < 2 and r.random() < 0.3:
            g.box("skyglass", 0, d * 0.5, H + 0.02, 0.13, 0.13, 0.08)
    # The stack rides on the party wall, so neighbours seem to share it.
    side = -1 if flip else 1
    if lod < 2:
        pots(g, side * (w / 2 - 0.045), d * 0.5, H - 0.02, 0.085, 0.19, h + r.uniform(0.09, 0.15), wall if wall not in ("stucco", "blush", "duckegg") else "stock2")
    elif r.random() < 0.8:
        with g.no_ink(g.level > 2):
            g.box(wall, side * (w / 2 - 0.05), d * 0.5, H, 0.09, 0.15, h + 0.12)
    zs = [FLOOR0 + 0.04 + FLOOR * i for i in range(floors - 1)]
    if front:
        with g.no_ink(lod == 2):
            g.box(trim, 0, -0.008, H - 0.035, w, 0.03, 0.035)
        windows(g, w, zs, n, ww, wh, lod, trim)
        if kind in ("shop", "pub") and lod < 2:
            shopfront(g, w, lod, pub=kind == "pub")
        else:
            door = r.randrange(n)
            for i in range(n):
                x = -w / 2 + w * (i + 0.5) / n
                if i == door:
                    with g.no_ink(lod == 2):
                        g.box(trim, x, -0.012, 0, 0.115, 0.03, 0.205)
                        g.strip(r.choice(SHOP_PAINT), x - 0.036, x + 0.036, -0.029, 0.012, 0.155)
                else:
                    windows(g, 0.1, (0.07,), 1, ww, wh, lod, trim, x0=x)
        if kind == "pub" and lod < 2 and floors > 1:
            g.sign(r.choice(("ALES & STOUT", "GIN", "FINE ALES", "PORTER")), 0, 0, H - 0.17, w * 0.86, 0.11, "crimsonp", "cream")
    if back:
        with g.at(0, d, 0, 180):
            windows(g, w, [0.07] + zs, max(1, n - 1), ww * 0.95, wh, min(lod + 1, 2), trim)
    for s in (0, 1):
        with g.at((-1, 1)[s] * w / 2, d / 2, 0, (-90, 90)[s]):
            if ends[s] and g.sees():
                if lod < 2 and roof != "parapet" and floors > 2 and r.random() < 0.22:
                    g.sign(r.choice(("SOAP", "COCOA", "PILLS", "MUSTARD", "GIN", "TEA")), 0, 0, H * 0.5, d * 0.8, 0.17, r.choice(("indigo", "crimsonp", "weld")), "cream")
                else:
                    windows(g, d * 0.8, zs, 2, 0.07, 0.115, 1)


def yard(g, w, d, y0, lod, seen):
    """Back yard behind a house: ground, brick walls and whatever the family keeps there. `seen` when the viewer looks into it."""
    r = g.rng
    g.ground(r.choice(("yard", "dirt", "setts", "yard")), -w / 2, y0, w / 2, y0 + d, 0.010 + r.random() * 0.004)
    if lod == 2 or d < 0.12:
        return
    g.box("red2", w / 2 - 0.008, y0 + d / 2, 0, 0.016, d, 0.10)
    g.box("red2", 0, y0 + d - 0.008, 0, w, 0.016, 0.10)
    if not seen:
        return
    t = r.random()
    g.box("stock2", -w / 2 + 0.07, y0 + 0.07, 0, 0.13, 0.13, 0.20)  # scullery
    g.quad("slate2", (-w / 2, y0 + 0.14, 0.195), (-w / 2, y0, 0.25), (-w / 2 + 0.14, y0, 0.25), (-w / 2 + 0.14, y0 + 0.14, 0.195))
    if t < 0.5 and d > 0.2:
        washing(g, -w / 2 + 0.05, w / 2 - 0.05, y0 + d * 0.62)
    elif t < 0.75:
        g.ground("lawn", -w * 0.2, y0 + d * 0.3, w * 0.4, y0 + d - 0.04, 0.02)
        tree(g, w * 0.12, y0 + d * 0.6, 0, r.uniform(0.6, 0.85))
    else:
        for i in range(3):
            barrel(g, w * 0.05 + 0.075 * i, y0 + d * 0.5)
        person(g, -w * 0.05, y0 + d * 0.7)


# ----------------------------------------------------------------------------------------------------------------------
# Churches: a dozen steeples, no two alike
# ----------------------------------------------------------------------------------------------------------------------
@_fine
def _vane(g, z, k=1.0):
    g.tube("brass", ((0, 0, z), (0, 0, z + 0.16 * k)), 0.007 * k, n=4)
    g.ball("brass", 0, 0, z + 0.05 * k, 0.018 * k, detail=1)
    g.box("brass", 0.015 * k, 0, z + 0.115 * k, 0.07 * k, 0.006, 0.022 * k)


def _colonnade(g, mat, z, r, h, n=8, core=0.6):
    g.cyl(mat, 0, 0, z, r * 1.12, r * 1.12, h * 0.10, n=n * 2)
    g.cyl("sand", 0, 0, z + h * 0.1, r * core, r * core, h * 0.8, n=n * 2, cap=False)
    for i in range(n):
        a = TAU * (i + 0.5) / n
        g.cyl(mat, math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, z + h * 0.1, r * 0.13, r * 0.11, h * 0.8, n=6, cap=False)
    g.cyl(mat, 0, 0, z + h * 0.88, r * 1.14, r * 1.14, h * 0.12, n=n * 2)


def _belfry(g, mat, z, s, h, arch=True):
    g.box(mat, 0, 0, z, s, s, h)
    g.box("trim", 0, 0, z + h, s + 0.05, s + 0.05, 0.03)
    for deg in (0, 90, -90):
        with g.at(0, 0, 0, deg):
            if g.sees(0, -1, 0, -s / 2):
                if arch:
                    g.arch("coal", 0, -s / 2 - 0.006, z + h * 0.18, s * 0.42, h * 0.68)
                else:
                    g.strip("coal", -s * 0.21, s * 0.21, -s / 2 - 0.006, z + h * 0.18, h * 0.6)


def _pinnacles(g, mat, z, s, h):
    for a in (-1, 1):
        for b in (-1, 1):
            g.box(mat, a * s / 2, b * s / 2, z, 0.05, 0.05, h * 0.35)
            g.cone(mat, a * s / 2, b * s / 2, z + h * 0.35, 0.036, h * 0.65, n=4, turn=math.pi / 4)


def church(g, kind, k=1.0, nave=True, stone="stone"):
    """Tower at the local origin with the nave running east of it."""
    with g.at(0, 0, 0, 0, k):
        s, h = 0.36, 0.95
        if nave:
            g.box(stone, 0.66, 0.05, -0.25, 1.0, 0.52, 0.72)
            g.gable(stone, "lead", 0.66, 0.05, 0.47, 1.0, 0.52, 0.17)
            g.box("trim", 0.66, -0.22, 0.44, 1.02, 0.03, 0.04)
            with g.at(0.66, -0.21):
                windows(g, 0.9, (0.13,), 5, 0.10, 0.25, 1, arch=True)
        g.box(stone, 0, 0, -0.25, s, s, h + 0.25)
        g.box("trim", 0, 0, 0.50, s + 0.03, s + 0.03, 0.025)
        with g.at(0, -s / 2):
            g.arch("coal", 0, -0.006, 0, 0.13, 0.25)
            if kind % 2 == 0:
                g.tube("white", ((0, -0.002, 0.70), (0, -0.014, 0.70)), 0.075, n=12)
                g.beam("coal", (0, -0.018, 0.70), (0.0, -0.018, 0.755), 0.010)
                g.beam("coal", (0, -0.018, 0.70), (0.038, -0.018, 0.695), 0.010)
        if kind == 0:  # wedding cake of diminishing octagons
            _belfry(g, stone, h, s * 0.95, 0.28)
            z, q = h + 0.31, 0.165
            for _ in range(4):
                g.lathe(stone, 0, 0, z, ((q, 0), (q, 0.17), (q * 1.14, 0.175), (q * 1.14, 0.205)), n=8, turn=math.pi / 8)
                for deg in (0, 45, -45):
                    with g.at(0, 0, 0, deg):
                        g.arch("coal", 0, -q * 0.93 - 0.006, z + 0.02, q * 0.42, 0.135)
                z, q = z + 0.205, q * 0.80
            g.cone(stone, 0, 0, z, q, 0.42, n=8)
            _vane(g, z + 0.40)
        elif kind == 1:  # columned rotunda, little lantern, obelisk
            _belfry(g, stone, h, s, 0.30)
            _pinnacles(g, stone, h + 0.33, s * 0.86, 0.16)
            _colonnade(g, stone, h + 0.33, 0.145, 0.27)
            _colonnade(g, stone, h + 0.60, 0.085, 0.16, n=6)
            g.lathe(stone, 0, 0, h + 0.76, ((0.06, 0), (0.05, 0.04), (0.004, 0.46)), n=6)
            _vane(g, h + 1.20, 1.3)
        elif kind == 2:  # lead needle behind a parapet
            _belfry(g, "stock2", h, s, 0.26)
            _pinnacles(g, stone, h + 0.29, s * 0.92, 0.15)
            g.lathe("slate2", 0, 0, h + 0.29, ((0.15, 0), (0.075, 0.18), (0.055, 0.40), (0.003, 1.05)), n=8)
            _vane(g, h + 1.32)
        elif kind == 3:  # stone broach spire with lucarnes
            g.lathe(stone, 0, 0, h, ((s * 0.72, 0), (s * 0.44, 0.16), (0.004, 1.10)), n=8, turn=math.pi / 8)
            for z, q in ((0.24, 0.135), (0.52, 0.09)):
                g.gable("coal", stone, 0, -q, h + z, 0.08, 0.06, 0.12, axis="y")
            _vane(g, h + 1.08)
        elif kind == 4:  # small copper dome and lantern
            _belfry(g, stone, h, s, 0.28)
            _colonnade(g, stone, h + 0.31, 0.16, 0.15)
            g.dome("verdigris", 0, 0, h + 0.46, 0.17, 0.19)
            _colonnade(g, stone, h + 0.63, 0.055, 0.12, n=6)
            g.dome("verdigris", 0, 0, h + 0.75, 0.065, 0.09, n=8, rings=3)
            _vane(g, h + 0.82)
        elif kind == 5:  # stepped pyramid with a statue
            _belfry(g, stone, h, s, 0.30)
            for i in range(6):
                q = s * (1.0 - 0.145 * i)
                g.box(stone, 0, 0, h + 0.33 + 0.075 * i, q, q, 0.075)
            g.cyl("sand", 0, 0, h + 0.78, 0.028, 0.012, 0.15, n=6)
            g.ball("sand", 0, 0, h + 0.95, 0.02, detail=0)
        elif kind == 6:  # crown: four ribs carrying a needle in the air
            _belfry(g, stone, h, s, 0.24, arch=False)
            _pinnacles(g, stone, h + 0.27, s * 0.94, 0.26)
            for a in (-1, 1):
                for b in (-1, 1):
                    g.tube(stone, [(a * s * 0.45 * (1 - t), b * s * 0.45 * (1 - t), h + 0.27 + 0.30 * math.sin(t * math.pi / 2)) for t in (0, 0.3, 0.6, 0.85)], 0.026, n=4)
            g.box(stone, 0, 0, h + 0.53, 0.11, 0.11, 0.16)
            g.lathe(stone, 0, 0, h + 0.69, ((0.075, 0), (0.004, 0.52)), n=6)
            _vane(g, h + 1.18)
        elif kind == 7:  # tall Gothic tower, four great pinnacles
            _belfry(g, "sand", h, s * 0.98, 0.24)
            _belfry(g, "sand", h + 0.27, s * 0.94, 0.26)
            for i in range(-1, 2):
                g.box("sand", i * 0.11, -s * 0.46, h + 0.55, 0.05, 0.03, 0.05)
            _pinnacles(g, "sand", h + 0.50, s * 0.98, 0.44)
        elif kind == 8:  # a pair of pepperpots
            for a in (-0.18, 0.18):
                with g.at(a, 0):
                    g.box(stone, 0, 0, -0.1, 0.22, 0.26, h + 0.1)
                    _colonnade(g, stone, h, 0.095, 0.18, n=6)
                    g.dome("lead", 0, 0, h + 0.18, 0.11, 0.13, n=10, rings=4)
                    _vane(g, h + 0.29, 0.8)
            _pediment(g, stone, 0, -0.17, 0.5, 0.42, 0.06, 0.13)
        elif kind == 9:  # onion on an octagon
            _belfry(g, "red", h, s * 0.96, 0.24)
            g.lathe(stone, 0, 0, h + 0.27, ((0.15, 0), (0.15, 0.16)), n=8, turn=math.pi / 8)
            g.lathe("verdigris", 0, 0, h + 0.43, ((0.11, 0), (0.165, 0.07), (0.17, 0.13), (0.11, 0.23), (0.04, 0.31), (0.012, 0.44)), n=12, smooth=True)
            _vane(g, h + 0.85)
        elif kind == 10:  # lead bell, balcony and trumpet spire
            _belfry(g, "red2", h, s * 0.96, 0.20, arch=False)
            g.lathe("lead", 0, 0, h + 0.23, ((0.20, 0), (0.19, 0.08), (0.10, 0.17)), n=8, turn=math.pi / 8)
            _colonnade(g, "lead", h + 0.40, 0.085, 0.16, n=6, core=0.35)
            g.lathe("lead", 0, 0, h + 0.56, ((0.10, 0), (0.05, 0.07), (0.026, 0.25), (0.003, 0.62)), n=8)
            _vane(g, h + 1.15)
        else:  # square stages with urns and a stone obelisk
            z = h
            for q, t in ((0.33, 0.22), (0.24, 0.19), (0.16, 0.16)):
                _belfry(g, stone, z, q, t)
                for a in (-1, 1):
                    g.lathe("sand", a * q * 0.46, -q * 0.46, z + t + 0.03, ((0.012, 0), (0.026, 0.035), (0.006, 0.075)), n=6)
                z += t + 0.03
            g.lathe(stone, 0, 0, z, ((0.075, 0), (0.05, 0.05), (0.004, 0.40)), n=4, turn=math.pi / 4)
            _vane(g, z + 0.38)


# ----------------------------------------------------------------------------------------------------------------------
# Works. Every builder draws in a frame whose origin is the south-west corner of its block, `W` wide and `D` deep.
# ----------------------------------------------------------------------------------------------------------------------
def shed(g, x, y, w, d, h, wall="red", roof="slate", rise=None, axis="x", n=0, arch=False):
    """Plain pitched building with `n` windows a floor on the front."""
    g.box(wall, x, y, -0.15, w, d, h + 0.15)
    g.gable(wall, roof, x, y, h, w, d, rise or min(w, d) * 0.32, axis=axis)
    if n:
        with g.at(x, y - d / 2):
            fl = max(1, int(h / 0.24))
            windows(g, w * 0.94, [0.07 + h / fl * i for i in range(fl)], n, min(0.10, w / n * 0.52), min(0.15, h / fl * 0.62), 1, arch=arch)


def sawtooth(g, x, y, w, d, h, n, rise=0.17, wall="red2", roof="slate", light="skyglass"):
    """Weaving shed: a row of north lights whose zigzag gables face the viewer."""
    t, x0 = w / n, x - w / 2
    right = g.world(x, y)[0] < CAM[0]  # turn the glass to the side the viewer can see
    prof = [p for i in range(n) for p in (((x0 + t * i, h), (x0 + t * (i + 0.97), h + rise)) if right else ((x0 + t * (i + 0.03), h + rise), (x0 + t * (i + 1), h)))]
    prof = [(x0, h)] + prof + [(x0 + w, h)]
    zig = [(x0, y - d / 2, -0.1), (x0 + w, y - d / 2, -0.1)] + [(px, y - d / 2, pz) for px, pz in reversed(prof)]
    g.add(wall, zig, [tuple(range(len(zig)))])
    g.box(wall, x, y, -0.1, w - 0.002, d - 0.002, h + 0.1)
    for (ax, az), (bx, bz) in zip(prof, prof[1:]):
        if abs(bz - az) > 1e-4:
            g.quad(light if bx - ax < t * 0.2 else roof, (ax, y - d / 2, az), (bx, y - d / 2, bz), (bx, y + d / 2, bz), (ax, y + d / 2, az))
    with g.at(x, y - d / 2):
        windows(g, w, (h * 0.30,), n, t * 0.36, h * 0.52, 1, arch=True)


def mill(g, x, y, w, d, floors, wall="red", name="", trim="trim", roof="slate", lod=1):
    """Fireproof spinning mill: storey upon storey of equal windows, stair tower, parapet name."""
    H = floors * 0.255
    g.box(wall, x, y, -0.2, w, d, H + 0.2)
    g.box(trim, x, y - d / 2 - 0.004, H - 0.03, w + 0.02, 0.03, 0.03)
    g.hip(roof, x, y, H, w - 0.05, d - 0.05, 0.15)
    zs = [0.06 + 0.255 * i for i in range(floors)]
    for deg, ox, oy, ln in ((0, 0, -d / 2, w), (90, w / 2, 0, d), (-90, -w / 2, 0, d)):
        with g.at(x + ox, y + oy, 0, deg):
            windows(g, ln * 0.97, zs, max(2, round(ln / 0.15)), 0.082, 0.155, lod)
            if g.sees():
                with g.no_ink():
                    for i in range(1, floors):
                        g.strip(trim, -ln / 2, ln / 2, -0.004, 0.255 * i - 0.012, 0.014)
    with g.at(x - w / 2 + 0.17, y - d / 2):
        g.box(wall, 0, -0.02, -0.2, 0.30, 0.22, H + 0.50)
        g.box(trim, 0, -0.02, H + 0.30, 0.34, 0.26, 0.03)
        g.frustum("lead", 0, -0.02, H + 0.33, 0.30, 0.22, 0.04, 0.04, 0.17)
        for i in range(floors):
            g.arch("pane", 0, -0.136, 0.08 + 0.255 * i, 0.09, 0.16)
        g.arch("white", 0, -0.136, H + 0.07, 0.15, 0.18, n=8)
    if name:
        with g.at(x + 0.16, y - d / 2):
            g.box("trim", 0, 0, H, w - 0.36, 0.05, 0.20)
            g.text("coal", name, 0, -0.03, H + 0.095, 0.22, w - 0.46)
    return H


def tenter(g, x, y, w, cloth, z=0.012, h=0.17):
    """Dyed cloth stretched on a tenter frame."""
    n = max(2, round(w / 0.22))
    for i in range(n + 1):
        px = x - w / 2 + w * i / n
        with g.no_ink():
            g.beam("timberdark", (px, y, z), (px, y + 0.01, z + h + 0.02), 0.014)
    g.strip(cloth, x - w / 2, x + w / 2, y - 0.012, z + 0.035, h - 0.03, 0.03)


def textile(g, W, D):
    """Cotton mill at the edge of the plate: spinning block, weaving shed, dyed cloth on the tenter ground."""
    g.ground("setts", 0, 0, W, D)
    mill(g, 1.30, D - 0.34, 1.42, 0.56, 4, name="ALBION MILL")
    stack(g, 2.20, D - 0.20, 0, 1.75, r=0.10, mat="red2", smoke=0.62, puffs=8)
    sawtooth(g, 3.02, D - 0.36, 1.36, 0.60, 0.28, 5)
    for i, (x, w, c) in enumerate(((2.42, 0.55, "madder"), (3.02, 0.55, "weld"), (3.52, 0.36, "indigo"), (2.30, 0.50, "cream"), (2.88, 0.55, "teal"), (3.46, 0.46, "rose"))):
        tenter(g, x, 0.40 - 0.20 * (i // 3), w, c)
    wagon(g, 1.12, 0.26, load="bales", body="indigo")
    for i in range(5):
        g.box("cream", 1.70 + 0.11 * (i % 3), 0.16 + 0.10 * (i // 3), 0.012, 0.095, 0.085, 0.08)
    for x, y in ((0.80, 0.24), (1.62, 0.36), (2.06, 0.30), (2.70, 0.30), (3.25, 0.30), (3.66, 0.52)):
        person(g, x, y)


def textile_far(g, W, D):
    """Second mill, beyond the telegraph tower: two spinning blocks, weaving shed and tenter ground."""
    g.ground("setts", 0, 0, W, D)
    mill(g, 1.02, D - 0.45, 1.98, 0.60, 6, wall="stock2", name="CROMFORD", trim="red2")
    mill(g, 2.62, D - 0.45, 0.90, 0.56, 5, wall="red2")
    mill(g, W - 0.45, D * 0.45, 0.62, 1.10, 5, wall="red")
    sawtooth(g, 1.15, 0.45, 2.1, 0.62, 0.34, 7)
    stack(g, W - 1.05, D * 0.55, 0, 2.5, r=0.12, mat="stock2", band="red2", smoke=1.0, puffs=10)
    for i, c in enumerate(("madder", "indigo", "weld")):
        tenter(g, 2.75, 0.22 + 0.25 * i, 0.7, c)


def _gasometer(g, x, y, r, lift, frame_h, mat, n=10):
    """Telescopic bell inside its cast-iron guide frame. `lift` 0..1 is how full it stands."""
    g.cyl("red2", x, y, -0.05, r * 1.06, r * 1.06, 0.13, n=20)
    z, q, h = 0.08, r * 0.97, frame_h * 0.46
    for _ in range(2 if lift > 0.5 else 1):
        k = h * (1.0 if lift > 0.5 else 0.35 + lift)
        g.cyl(mat, x, y, z, q, q, k, n=20, cap=False)
        for f in (0.03, 0.94):
            g.cyl("iron", x, y, z + k * f, q * 1.015, q * 1.015, 0.022, n=20, cap=False)
        z, q = z + k, q * 0.93
    g.lathe(mat, x, y, z, ((q / 0.93, 0), (q * 0.75, 0.05), (q * 0.35, 0.085), (0.01, 0.095)), n=20)
    ring = [(x + math.cos(TAU * i / n) * r * 1.10, y + math.sin(TAU * i / n) * r * 1.10) for i in range(n)]
    for i, (px, py) in enumerate(ring):
        g.cyl("iron", px, py, 0, 0.026, 0.018, frame_h, n=5)
        g.ball("iron", px, py, frame_h + 0.02, 0.026, detail=0)
        qx, qy = ring[(i + 1) % n]
        for f in (0.5, 0.985):
            g.beam("iron", (px, py, frame_h * f), (qx, qy, frame_h * f), 0.024)
        with g.no_ink():
            g.tube("iron", ((px, py, frame_h * 0.5), (qx, qy, frame_h * 0.97)), 0.007, n=4)
            g.tube("iron", ((qx, qy, frame_h * 0.5), (px, py, frame_h * 0.97)), 0.007, n=4)


def gasworks(g, W, D):
    """Two telescopic holders in their guide frames, with the retort house behind."""
    g.ground("dirt", 0, 0, W, D)
    _gasometer(g, 0.85, 0.95, 0.68, 1.0, 1.5, "gasgreen", n=12)
    _gasometer(g, 2.45, 1.05, 0.72, 1.0, 1.7, "gasred", n=12)
    shed(g, 1.6, D - 0.3, 2.4, 0.5, 0.6, "sooty", "slate2", n=8)
    stack(g, 3.1, D - 0.6, 0, 1.9, r=0.09, mat="red", smoke=0.8, puffs=8)


def chemical(g, W, D):
    """Vitriol and alkali works: lead chambers on piers, towers, tanks, spheres, pipe bridge, heaps, yellow smoke."""
    g.ground("dirt", 0, 0, W, D)
    for x, y, w in ((0.86, D - 0.32, 1.50), (0.80, D - 0.98, 1.36)):
        for i in range(5):
            g.box("red2", x - w / 2 + 0.08 + (w - 0.16) * i / 4, y - 0.2, 0, 0.09, 0.09, 0.18)
        g.box("lead", x, y, 0.17, w, 0.48, 0.48)
        g.gable("timberdark", "slate2", x, y, 0.65, w + 0.04, 0.52, 0.15)
        for i in range(8):
            px = x - w / 2 + w * i / 7
            g.beam("timberdark", (px, y - 0.26, 0.12), (px, y - 0.26, 0.66), 0.024)
        for z in (0.18, 0.41, 0.64):
            g.beam("timberdark", (x - w / 2, y - 0.262, z), (x + w / 2, y - 0.262, z), 0.022)
    with g.at(0.80, D - 1.25):
        g.sign("VITRIOL WORKS", 0, 0, 0.27, 1.20, 0.20, "weld", "coal")
    y = D - 0.28
    for px, h, m in ((1.84, 1.20, "plumbrick"), (2.16, 1.45, "lead")):  # Glover and Gay-Lussac towers
        g.box(m, px, y, 0, 0.24, 0.24, h)
        for f in (0.3, 0.6, 0.98):
            g.box("iron", px, y, h * f, 0.27, 0.27, 0.024)
        g.cyl("lead", px, y, h, 0.07, 0.07, 0.12, n=8)
    g.tube("copper", ((1.84, y, 1.29), (2.16, y, 1.54)), 0.030)
    g.tube("lead", ((1.55, y, 0.74), (1.68, y - 0.02, 0.92), (1.78, y, 0.96)), 0.034)
    stack(g, 2.72, y, 0, 2.45, r=0.12, mat="stock2", band="red", smoke=0.95, smoke_mat="acidsmoke", puffs=10)
    for px, py, q, m in ((1.90, D - 0.95, 0.20, "duckegg"), (2.42, D - 0.92, 0.23, "white")):  # spheres on legs
        for i in range(6):
            a = TAU * i / 6
            g.beam("iron", (px + math.cos(a) * q, py + math.sin(a) * q, 0), (px + math.cos(a) * q * 0.95, py + math.sin(a) * q * 0.95, 0.32), 0.022)
        g.ball(m, px, py, 0.34, q, detail=2)
        g.cyl("iron", px, py, 0.33, q * 1.03, q * 1.03, 0.024, n=16, cap=False)
        g.cyl("iron", px, py, 0.34 + q * 0.97, 0.03, 0.03, 0.05, n=6)
    for px, py, q, h, m in ((3.00, D - 0.72, 0.17, 0.62, "copper"), (2.98, D - 1.14, 0.16, 0.42, "rust")):
        g.cyl(m, px, py, 0, q, q, h, n=16, cap=False)
        g.cone("lead", px, py, h, q * 1.05, 0.08, n=16)
        for f in (0.2, 0.55, 0.88):
            g.cyl("iron", px, py, h * f, q * 1.025, q * 1.025, 0.018, n=16, cap=False)
    for i, m in enumerate(("moss", "crimsonp")):  # boilers on cradles
        x0 = 1.66 + 0.68 * i
        g.tube(m, ((x0, D - 1.42, 0.20), (x0 + 0.52, D - 1.42, 0.20)), 0.11, n=12)
        for px in (x0 + 0.09, x0 + 0.43):
            g.box("red2", px, D - 1.42, 0, 0.06, 0.20, 0.11)
    for px in (0.12, 0.88, 1.64, 2.40, W - 0.12):  # pipe bridge
        for b in (-0.06, 0.06):
            g.beam("iron", (px, 0.60 + b * 1.4, 0), (px, 0.60 + b, 0.40), 0.022)
        g.beam("iron", (px, 0.51, 0.38), (px, 0.69, 0.38), 0.024)
    for b, m in ((-0.06, "copper"), (0.0, "weld"), (0.06, "verdigris")):
        g.tube(m, ((0.05, 0.60 + b, 0.415), (W - 0.05, 0.60 + b, 0.415)), 0.024)
    for px, py, m in ((1.55, D - 1.42, "weld"), (2.95, D - 1.34, "verdigris")):
        g.tube(m, ((px, 0.60, 0.415), (px, py, 0.415), (px, py, 0.28)), 0.022)
    heap(g, "sulphur", 0.34, 0.30, 0.25, 0.22)
    heap(g, "white", 0.90, 0.27, 0.23, 0.19)
    heap(g, "sulphur", 1.38, 0.24, 0.16, 0.13)
    for i in range(12):
        g.lathe("glassgreen", 1.80 + 0.085 * (i % 6), 0.16 + 0.10 * (i // 6), 0.012, ((0.030, 0), (0.034, 0.035), (0.010, 0.066), (0.010, 0.085)), n=7)
    wagon(g, 2.72, 0.24, deg=180, load="barrels", body="umber")
    for px, py in ((0.62, 0.42), (1.14, 0.42), (1.66, 0.40), (2.16, 0.42), (1.30, 0.86), (2.60, 0.82), (3.05, 0.40)):
        person(g, px, py, skirt=False)


@_fine
def _chair(g, x, y, z, k, mat, deg=0):
    with g.at(x, y, z, deg, k):
        for a in (-0.04, 0.04):
            g.box(mat, a, -0.035, 0, 0.014, 0.014, 0.06)
            g.box(mat, a, 0.035, 0, 0.014, 0.014, 0.155)
        g.box("crimsonp", 0, 0, 0.06, 0.095, 0.085, 0.016)
        g.box(mat, 0, 0.038, 0.10, 0.075, 0.010, 0.050)


def furniture(g, W, D):
    """Shoreditch: seasoning timber and a saw bench on one side, chairs and wardrobes on the other, workshops behind."""
    r = g.rng
    g.ground("dirt", 0, 0, W, D)
    x = 0.02
    for w, style, name in ((0.78, STYLES[2], "CABINETS"), (0.62, STYLES[0], "CHAIRS"), (0.74, STYLES[5], "UPHOLSTERY"), (0.62, STYLES[4], "BEDSTEADS")):
        with g.at(x + w / 2, D - 0.42):
            house(g, w - 0.01, 0.40, 2, style, "parapet", 0, "shop", (x < 0.1, x > 2.0))
            g.sign(name, 0, 0, FLOOR0 + 0.075, w * 0.92, 0.13, ("crimsonp", "indigo", "moss", "coal")[int(x / 0.6) % 4], "cream")
        x += w
    with g.at(1.10, D - 0.22, FLOOR0 + FLOOR + 0.05):  # the trade sign: a gilt chair on the roof
        _chair(g, 0, 0, 0, 1.7, "brass")
    for i in range(4):
        planks(g, 0.26 + 0.40 * i, 0.56, 0.34, 0.17, r.uniform(0.12, 0.24), r.choice(("timberlight", "oak", "mahogany")))
    for row in range(3):
        for i in range(4 - row):
            y = 0.16 + 0.07 * i + 0.035 * row
            g.tube("umber", ((0.10, y, 0.045 + 0.058 * row), (0.62, y, 0.045 + 0.058 * row)), 0.034, n=7)
    g.box("timberdark", 0.98, 0.25, 0.012, 0.42, 0.13, 0.08)
    g.tube("iron", ((0.98, 0.18, 0.10), (0.98, 0.195, 0.10)), 0.085, n=14)  # circular saw
    g.box("timberlight", 1.02, 0.27, 0.092, 0.50, 0.07, 0.022)
    for i in range(12):
        _chair(g, 1.78 + 0.135 * (i % 6), 0.52 - 0.17 * (i // 6), 0.012, 0.9, r.choice(("mahogany", "oak", "walnut")), r.uniform(-30, 30))
    for i, m in enumerate(("mahogany", "walnut", "oak")):
        px = 1.42 + 0.21 * i
        g.box(m, px, 0.16, 0.012, 0.16, 0.09, 0.24)
        g.box("trim", px, 0.16, 0.252, 0.18, 0.11, 0.018)
        for a in (-0.038, 0.038):
            g.strip("skyglass" if a > 0 else "tan", px + a - 0.030, px + a + 0.030, 0.112, 0.04, 0.18)
    for i in range(3):
        g.cyl("mahogany", 2.12 + 0.20 * i, 0.14, 0.085, 0.075, 0.075, 0.014, n=12)
        g.cyl("mahogany", 2.12 + 0.20 * i, 0.14, 0.012, 0.03, 0.012, 0.075, n=6)
    for px, py in ((0.76, 0.34), (1.24, 0.30), (1.66, 0.48), (1.30, 0.62), (2.62, 0.36), (1.95, 0.24)):
        person(g, px, py)


def printing(g, W, D):
    """Tall narrow houses shouting their titles from walls and roofs."""
    r = g.rng
    g.ground("setts", 0, 0, W, D)
    specs = ((0.58, 4, STYLES[2], "TYPE FOUNDRY"), (0.62, 5, STYLES[0], "DAILY COMET"), (0.46, 4, STYLES[4], "INKS"), (0.70, 5, STYLES[5], "EVENING ECHO"), (0.50, 4, STYLES[7], "LITHO"), (0.62, 5, STYLES[2], "ALMANACK"))
    scale, x, d = W / sum(s[0] for s in specs), 0.0, D * 0.52
    for i, (w, floors, st, name) in enumerate(specs):
        w *= scale
        H = FLOOR0 + (floors - 1) * FLOOR
        with g.at(x + w / 2, D - d):
            house(g, w - 0.012, d, floors, st, "parapet", 1, "shop", (i == 0, i == len(specs) - 1), flip=bool(i % 2))
            board = ("coal", "crimsonp", "weld", "indigo", "coal", "moss")[i]
            lines = name.split(" ")
            for k, line in enumerate(reversed(lines)):
                g.sign(line, 0, 0, H - 0.50 + 0.24 * k + (0.0 if len(lines) > 1 else 0.12), w * 0.94, 0.19, board, "coal" if board == "weld" else "cream")
            if floors == 5:
                for a in (-w * 0.38, 0, w * 0.38):
                    g.beam("iron", (a, d * 0.35, H), (a, d * 0.22, H + 0.36), 0.020)
                g.box("coal", 0, d * 0.20, H + 0.10, w * 0.98, 0.02, 0.26)
                word = ("NEWS", "PRESS", "PRINT")[i // 2]
                g.text("cream", word, 0, d * 0.20 - 0.014, H + 0.225, 0.27, w * 0.88)
        x += w
    for i in range(3):
        wagon(g, W * (0.18 + 0.32 * i), D * 0.24, deg=(0, 180, 0)[i], load="rolls", body=("indigo", "crimsonp", "moss")[i])
    for i in range(6):
        px, pz = W * 0.36 + 0.10 * (i % 3) + 0.05 * (i // 3), 0.055 + 0.08 * (i // 3)
        g.tube("white", ((px, D * 0.36, pz), (px, D * 0.43, pz)), 0.045, n=9)
    for _ in range(7):
        person(g, W * r.uniform(0.05, 0.95), D * r.uniform(0.06, 0.14))


def _bottle_kiln(g, x, y, r, h, mat, smoke):
    g.lathe(mat, x, y, -0.05, ((r, 0), (r * 1.04, h * 0.18), (r * 0.98, h * 0.36), (r * 0.72, h * 0.56), (r * 0.42, h * 0.74), (r * 0.30, h * 0.90), (r * 0.36, h * 0.93), (r * 0.34, h)), n=16)
    for f, q in ((0.20, 1.07), (0.40, 0.96)):
        g.cyl("iron", x, y, h * f - 0.05, r * q, r * q, 0.018, n=16, cap=False)
    g.lathe("coal", x, y, h - 0.047, ((r * 0.26, 0), (r * 0.26, 0.003)), n=10)
    g.arch("coal", x, y - r * 1.045, 0, r * 0.55, h * 0.24)
    if smoke:
        g.smoke(x, y, h - 0.03, s=smoke, puffs=7, mat="darksmoke")


def pottery(g, W, D):
    g.ground("dirt", 0, 0, W, D)
    _bottle_kiln(g, 0.40, D - 0.40, 0.29, 1.35, "red2", 0.7)
    _bottle_kiln(g, 1.08, D - 0.46, 0.33, 1.55, "red", 0)
    _bottle_kiln(g, 1.72, D - 0.36, 0.27, 1.25, "stock2", 0.6)
    _bottle_kiln(g, 1.72, D - 1.10, 0.29, 1.30, "red2", 0)
    shed(g, 0.72, D - 1.16, 1.25, 0.42, 0.44, "stock", "tile", n=6)
    with g.at(0.72, D - 1.37):
        g.sign("POTTERY", 0, 0, 0.34, 0.95, 0.15, "indigo", "cream")
    for i in range(10):
        g.cyl("pot" if i % 3 else "cream", 0.25 + 0.10 * i, 0.55 + 0.05 * (i % 2), 0.012, 0.030, 0.038, 0.07 + 0.05 * (i % 3), n=8)
    heap(g, "white", 1.50, 0.42, 0.18, 0.14)
    wagon(g, 0.7, 0.24, load="barrels", body="umber")
    for x, y in ((0.35, 0.75), (1.3, 0.66), (1.25, 0.3)):
        person(g, x, y)


def glassworks(g, W, D):
    g.ground("setts", 0, 0, W, D)
    x, y, r, h = W * 0.44, D - 0.72, 0.58, 1.95
    g.lathe("red2", x, y, -0.05, ((r, 0), (r * 0.94, h * 0.14), (r * 0.70, h * 0.46), (r * 0.44, h * 0.80), (r * 0.36, h * 0.95), (r * 0.40, h * 0.96), (r * 0.40, h)), n=20)
    for f, q in ((0.30, 0.83), (0.62, 0.59)):
        g.cyl("trim", x, y, h * f - 0.05, r * q, r * q, 0.022, n=20, cap=False)
    for i in range(-2, 3):
        with g.at(x, y, 0, i * 34):
            g.arch("ember" if i % 2 == 0 else "coal", 0, -r * 1.0, 0, 0.17, 0.25)
    g.smoke(x, y, h - 0.05, s=0.95, puffs=9, mat="darksmoke")
    shed(g, W * 0.5, D - 1.62, W * 0.92, 0.46, 0.58, "stock2", "slate")
    with g.at(W * 0.5, D - 1.85):
        windows(g, W * 0.86, (0.05,), 6, 0.12, 0.22, 1, arch=True)
        g.sign("FLINT GLASS", 0, 0, 0.36, 1.38, 0.20, "gasgreen", "cream")
    heap(g, "glassgreen", W - 0.25, D - 1.1, 0.18, 0.15)
    for i in range(5):
        g.box("oak", 0.22 + 0.13 * i, 0.10, 0.012, 0.10, 0.08, 0.08)


def brewery(g, W, D):
    g.ground("setts", 0, 0, W, D)
    x, y = W * 0.62, D - 0.45  # brewhouse tower
    g.box("stock", x, y, -0.1, 0.95, 0.70, 1.65)
    with g.at(x, y - 0.35):
        for i in range(5):
            windows(g, 0.88, (0.08 + 0.29 * i,), 5, 0.10, 0.18, 1, arch=True)
            g.strip("red2", -0.475, 0.475, -0.004, 0.285 + 0.29 * i, 0.022)
        g.sign("HOPE BREWERY", 0, 0, 1.24, 0.94, 0.21, "moss", "cream")
    g.gable("stock", "slate", x, y, 1.55, 0.95, 0.70, 0.24)
    g.box("timberdark", x, y, 1.70, 0.62, 0.20, 0.20)
    g.gable("timberdark", "slate2", x, y, 1.90, 0.62, 0.24, 0.10)
    stack(g, x + 0.72, y + 0.05, 0, 2.15, r=0.10, mat="stock2", band="red2", smoke=0.8)
    shed(g, 0.85, D - 0.36, 1.10, 0.60, 0.72, "red2", "tile", n=6)  # maltings and kiln cowls
    for i in range(3):
        kx, ky = 0.33 + 0.52 * i, D - 1.12
        g.box("red2", kx, ky, -0.1, 0.46, 0.46, 0.62)
        g.frustum("slate", kx, ky, 0.52, 0.50, 0.50, 0.10, 0.10, 0.46)
        g.cone("white", kx + 0.012, ky, 0.96, 0.085, 0.20, n=10)
        g.box("coal", kx + 0.05, ky - 0.055, 0.99, 0.05, 0.03, 0.09)
        with g.at(kx, ky - 0.23):
            windows(g, 0.36, (0.08, 0.31), 2, 0.07, 0.13, 1)
    for i in range(5):
        for j in range(5 - i):
            px, pz = 2.42 + 0.105 * j + 0.052 * i, 0.055 + 0.088 * i
            g.tube("timberdark", ((px, 0.98, pz), (px, 1.10, pz)), 0.050, n=9)
    for i in range(14):
        barrel(g, 1.72 + 0.085 * (i % 7), 0.85 + 0.09 * (i // 7), k=1.1)
    wagon(g, 0.55, 0.42, load="barrels", horses=2)
    wagon(g, 1.75, 0.36, load="barrels", horses=2, body="moss")
    wagon(g, 2.85, 0.52, deg=180, load="barrels")
    for px, py in ((1.2, 0.62), (1.55, 0.78), (2.3, 0.86), (0.3, 0.70), (2.95, 0.85)):
        person(g, px, py, skirt=False)


def _hull(g, L, B, H, planked, mat):
    """Wooden ship along x, bow to the right: planked and decked up to `planked` of its length, bare ribs beyond."""
    n = 14
    rows = []
    for i in range(n + 1):
        t = i / n
        b = B * max(0.03, math.sin(math.pi * min(0.985, 0.03 + t * 0.90)) ** 0.55) / 2
        up = 0.16 * H * (2 * t - 1) ** 2
        foot = H * 0.55 * max(0.0, (t - 0.86) / 0.14) ** 2 + H * 0.12 * max(0.0, (0.10 - t) / 0.10)
        half = [(b, H + up), (b * 0.98, H * 0.62 + up * 0.5), (b * 0.78, H * 0.28 + foot * 0.6), (b * 0.10, foot)]
        rows.append([((t - 0.5) * L, -a, z + 0.09) for a, z in half] + [((t - 0.5) * L, a, z + 0.09) for a, z in reversed(half)])
    last = int(n * planked)
    v = [p for row in rows[:last + 1] for p in row]
    g.add(mat, v, [(8 * i + j, 8 * (i + 1) + j, 8 * (i + 1) + j + 1, 8 * i + j + 1) for i in range(last) for j in range(7)] + [tuple(range(8))], True)
    with g.no_ink():
        for j, m in ((0, "coal"), (1, "trim")):
            g.tube(m, [rows[i][j] for i in range(last + 1)], 0.011, n=4)
    g.add("timberlight", [rows[i][j] for i in range(last + 1) for j in (0, 7)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(last)])
    with g.no_ink():
        for row in rows[last:] if planked < 1 else ():
            g.tube("timberlight", row, 0.021, n=4)
    g.beam("timberdark", (-L / 2, 0, 0.07), (L / 2, 0, 0.07), 0.05)


def shipyard(g, W, D):
    """A wooden hull on the slip, half planked, with ropewalk, sheerlegs and saw shed."""
    g.ground("dirt", 0, 0, W, D)
    with g.at(1.40, 0.95, 0, -12):
        g.ground("timberdark", -1.30, -0.36, 1.35, 0.36, 0.02)
        with g.no_ink():
            for i in range(9):
                g.box("timberlight", -1.2 + 0.3 * i, 0, 0.02, 0.05, 0.62, 0.035)
        _hull(g, 2.15, 0.60, 0.50, 0.58, "umber")
        with g.no_ink():  # scaffolding
            for i in range(7):
                for b in (-0.42, 0.42):
                    x = -1.05 + 0.35 * i
                    g.beam("oak", (x, b, 0), (x, b * 0.96, 0.62), 0.020)
            for b in (-0.41, 0.41):
                g.beam("timberlight", (-1.1, b, 0.28), (1.1, b, 0.28), 0.026)
        for x in (-0.6, 0.1, 0.7):
            person(g, x, -0.41, 0.29, skirt=False)
        for b in (-1, 1):  # sheerlegs over the open end
            g.beam("timberdark", (0.75, 0.34 * b, 0), (0.95, 0, 1.45), 0.034)
        g.tube("rope", ((0.95, 0, 1.45), (0.95, 0, 0.75)), 0.007, n=4)
        g.box("timberlight", 0.95, 0, 0.70, 0.30, 0.04, 0.04)
        g.tube("rope", ((0.95, 0, 1.45), (1.50, 0, 0.02)), 0.006, n=4)
    with g.at(2.78, 1.05, 0, 68):
        _hull(g, 0.95, 0.30, 0.22, 1.0, "bluepaint")
        for x, h in ((-0.18, 1.05), (0.20, 0.90)):
            g.tube("timberdark", ((x, 0, 0.2), (x, 0, h)), 0.013, n=5)
            g.beam("timberdark", (x, -0.16, h * 0.78), (x, 0.16, h * 0.78), 0.012)
    shed(g, W * 0.5, D - 0.17, W - 0.08, 0.26, 0.22, "timberdark", "tile", rise=0.11)  # ropewalk
    with g.at(W * 0.5, D - 0.30):
        windows(g, W - 0.2, (0.06,), 17, 0.09, 0.12, 1)
    shed(g, 0.60, D - 0.66, 0.95, 0.38, 0.40, "stock2", "slate", n=4)
    with g.at(0.60, D - 0.85):
        g.sign("SHIPWRIGHTS", 0, 0, 0.27, 0.92, 0.14, "indigo", "cream")
    planks(g, 2.80, D - 0.60, 0.55, 0.22, 0.22)
    planks(g, 2.15, D - 0.58, 0.45, 0.20, 0.16, "oak")
    for i in range(4):
        g.tube("rope", ((0.22 + 0.14 * i, 0.22, 0.012), (0.22 + 0.14 * i, 0.22, 0.06)), 0.055, n=10)
    for x, y in ((0.35, 0.38), (2.1, 0.22), (2.4, 1.55), (1.2, 0.20), (0.9, 1.65)):
        person(g, x, y, skirt=False)


def tannery(g, W, D):
    """Bermondsey: hides on racks, tan pits in ranks, bark heap and louvred drying loft. Low, at the edge of the plate."""
    r = g.rng
    g.ground("dirt", 0, 0, W, D)
    shed(g, W * 0.44, D - 0.19, W * 0.80, 0.34, 0.32, "timberdark", "tile", rise=0.13)
    with g.at(W * 0.44, D - 0.36):
        with g.no_ink():
            for z in (0.03, 0.08, 0.13):
                g.strip("umber", -W * 0.38, W * 0.38, -0.006, z, 0.024)
        g.sign("TANNERS & CURRIERS", 0, 0, 0.165, 1.75, 0.15, "clay", "coal")
    heap(g, "chestnut", W - 0.26, D - 0.26, 0.21, 0.24)
    for i in range(10):
        for j in range(2):
            x, y = 0.17 + 0.272 * i, D - 0.50 - 0.19 * j
            g.box("timberdark", x, y, 0, 0.24, 0.16, 0.035)
            with g.no_ink():
                g.ground(r.choice(("umber", "rust", "moss", "tan", "ochre", "coal", "clay")), x - 0.095, y - 0.055, x + 0.095, y + 0.055, 0.038)
    for y in (0.16, 0.34):
        for i in range(10):
            x = 0.20 + 0.25 * i
            with g.no_ink():
                g.beam("timberdark", (x - 0.125, y, 0), (x - 0.125, y, 0.21), 0.013)
            g.strip(r.choice(("tan", "clay", "cream", "chestnut", "linen")), x - 0.10, x + 0.10, y - 0.01, 0.045, 0.145, 0.012)
        g.beam("timberdark", (0.06, y, 0.205), (2.58, y, 0.205), 0.012)
    for x, y in ((0.45, 0.45), (1.40, 0.42), (2.10, 0.44), (2.66, 0.60), (2.70, 0.30)):
        person(g, x, y, skirt=False)


def cooperage(g, W, D):
    """Narrow yard beside the foundry: shop at the far end, casks in ranks, staves stacked to dry."""
    g.ground("setts", 0, 0, W, D)
    shed(g, W / 2, D - 0.22, W * 0.96, 0.36, 0.40, "stock2", "tile", rise=0.13)
    with g.at(W / 2, D - 0.40):
        g.arch("coal", 0, -0.006, 0, 0.17, 0.21)
        g.sign("COOPER", 0, 0, 0.23, W * 0.92, 0.14, "moss", "cream")
    for j in range(3):
        for i in range(3 - j):
            z, x = 0.052 + 0.085 * j, W * 0.24 + 0.10 * i + 0.05 * j
            g.tube("timberdark", ((x, D - 0.86, z), (x, D - 0.76, z)), 0.048, n=9)
    for i in range(9):
        barrel(g, 0.09 + 0.135 * (i % 3), D - 1.10 - 0.11 * (i // 3), k=1.25)
    planks(g, W * 0.3, 0.22, 0.20, 0.26, 0.16)
    planks(g, W * 0.76, 0.24, 0.17, 0.30, 0.22, "oak")
    person(g, W * 0.7, D - 0.62, skirt=False)
    person(g, W * 0.4, 0.46, skirt=False)


def factory(g, W, D):
    """Distant works among the terraces: a plain mill, north lights beside it, one or two smoking stacks."""
    r = g.rng
    wall = r.choice(("red", "stock2", "sooty", "stock", "red2"))
    w = W * r.uniform(0.52, 0.64)
    left = r.random() < 0.5
    mill(g, w / 2 + 0.02 if left else W - w / 2 - 0.02, D - 0.32, w, 0.56, r.choice((4, 5, 5)), wall=wall, trim="trim" if wall != "stock2" else "red2", lod=2)
    rest = W - w - 0.10
    x = W - rest / 2 if left else rest / 2
    sawtooth(g, x, D - 0.36, rest, 0.60, 0.42, max(3, int(rest / 0.24)))
    stack(g, x + rest * 0.25, D + 0.02, 0, r.uniform(1.9, 2.5), r=0.10, mat=wall, smoke=r.uniform(0.75, 1.0), smoke_mat=r.choice(("smoke", "darksmoke")), puffs=9)
    if r.random() < 0.5:
        stack(g, x - rest * 0.25, D + 0.02, 0, r.uniform(1.6, 1.9), r=0.08, mat="red2", smoke=0.6, smoke_mat="smoke", puffs=7)


def brickfield(g, W, D):
    r = g.rng
    g.ground("clay", 0, 0, W, D)
    for i in range(6):
        y = D - 0.25 - 0.17 * i
        g.box("red2" if i % 2 else "pot", W * 0.5, y, 0, W * 0.8, 0.07, 0.10)
        g.gable("roofbrown", "roofbrown", W * 0.5, y, 0.10, W * 0.8, 0.09, 0.03)
    for x in (0.55, 1.45):
        g.frustum("red", x, 0.30, 0, 0.62, 0.42, 0.50, 0.32, 0.36)
        g.smoke(x, 0.30, 0.36, s=0.5, puffs=5)
    heap(g, "clay", W - 0.5, 0.4, 0.35, 0.22)
    for _ in range(5):
        person(g, r.uniform(0.2, W - 0.2), r.uniform(0.55, 0.7), skirt=False)


def _railway_wagon(g, x, y, mat, load):
    with g.at(x, y):
        g.box("coal", 0, 0, 0.03, 0.40, 0.10, 0.03)
        for a in (-0.13, 0.13):
            g.tube("iron", ((a, -0.065, 0.045), (a, 0.065, 0.045)), 0.034, n=8)
        if load == "van":
            g.box(mat, 0, 0, 0.06, 0.38, 0.16, 0.17)
            g.gable(mat, "lead", 0, 0, 0.23, 0.40, 0.17, 0.035)
            g.strip("coal", -0.05, 0.05, -0.085, 0.08, 0.12)
        else:
            g.box(mat, 0, 0, 0.06, 0.38, 0.16, 0.10, top=load)
            if load == "coal":
                g.frustum("coal", 0, 0, 0.16, 0.34, 0.13, 0.14, 0.03, 0.05)
            elif load == "timberlight":
                g.box("timberlight", 0, 0, 0.16, 0.36, 0.12, 0.06)
            else:
                for i in range(3):
                    g.box("cream", -0.12 + 0.12 * i, 0, 0.16, 0.10, 0.11, 0.06)


def _engine(g, x, y, mat):
    with g.at(x, y):
        g.box("coal", 0, 0, 0.04, 0.46, 0.11, 0.035)
        g.tube(mat, ((-0.02, 0, 0.135), (0.22, 0, 0.135)), 0.058, n=12)
        g.box(mat, -0.13, 0, 0.07, 0.18, 0.14, 0.17)
        g.box("coal", -0.13, 0, 0.24, 0.22, 0.17, 0.015)
        g.cyl("coal", 0.18, 0, 0.18, 0.018, 0.028, 0.11, n=8)
        g.dome("brass", 0.06, 0, 0.18, 0.028, 0.045, n=8, rings=3)
        for a in (-0.12, 0.02, 0.15):
            g.tube("crimsonp", ((a, -0.07, 0.055), (a, 0.07, 0.055)), 0.045, n=9)


def goods_yard(g, W, D):
    """Railway goods yard: coal and vans on three roads, shunting engine, depot with arches, coal staithes."""
    r = g.rng
    g.ground("gravel", 0, 0, W, D)
    lines = (0.13, 0.37, 0.61)
    for y in lines:
        with g.no_ink():
            for i in range(int(W / 0.12)):
                g.ground("umber", 0.03 + 0.12 * i, y - 0.075, 0.075 + 0.12 * i, y + 0.075, 0.018)
            for b in (-0.04, 0.04):
                g.box("iron", W / 2, y + b, 0.016, W - 0.02, 0.010, 0.014)
    paints = ("rust", "moss", "umber", "sooty", "indigo", "crimsonp")
    for j, (y, start) in enumerate(zip(lines, (0.28, 0.98, 0.35))):
        x = start
        while x < W - 0.2:
            _railway_wagon(g, x, y, r.choice(paints), r.choice(("coal", "van", "timberlight", "coal", "van", "cream")))
            x += 0.435 if r.random() < 0.8 else 0.80
    _engine(g, 0.42, lines[1], "gasgreen")
    y = D - 0.24
    g.box("stock", W * 0.42, y, -0.1, W * 0.72, 0.40, 0.52)
    g.gable("stock", "slate", W * 0.42, y, 0.42, W * 0.72, 0.40, 0.13)
    g.box("skyglass", W * 0.42, y, 0.51, W * 0.60, 0.10, 0.06)
    with g.at(W * 0.42, y - 0.20):
        for i in range(6):
            g.arch("coal", -W * 0.30 + W * 0.12 * i, -0.006, 0, 0.21, 0.23)
        g.sign("GOODS DEPOT", 0, 0, 0.255, 1.35, 0.15, "crimsonp", "cream")
    for i in range(3):
        g.box("timberdark", W * 0.82 + 0.17 * i, y, 0, 0.02, 0.36, 0.14)
        heap(g, "coal", W * 0.82 + 0.085 + 0.17 * i, y, 0.09, 0.12)
    for x in (0.10, W - 0.12):  # signals
        g.beam("white", (x, 0.24, 0), (x, 0.24, 0.50), 0.018)
        g.box("vermilion", x + 0.07, 0.24, 0.43, 0.14, 0.010, 0.035)
    for x in (0.6, 1.25, 1.9, 2.4):
        person(g, x, 0.75, skirt=False)


# ----------------------------------------------------------------------------------------------------------------------
# Public buildings
# ----------------------------------------------------------------------------------------------------------------------
def _columns(g, mat, x0, x1, y, z, h, n, r=0.026):
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        g.box(mat, x, y, z, r * 2.6, r * 2.6, h * 0.05)
        g.cyl(mat, x, y, z + h * 0.05, r, r * 0.84, h * 0.88, n=8, cap=False)
        g.box(mat, x, y, z + h * 0.93, r * 2.7, r * 2.7, h * 0.07)


def _pediment(g, mat, x, y, z, w, d, h):
    g.box(mat, x, y, z, w + 0.05, d + 0.04, 0.045)
    g.gable("sand", mat, x, y, z + 0.045, w + 0.05, d + 0.02, h, axis="y", eave=0.03)


def pavilion(g, W, D):
    """Music hall on the circus: arcade, giant columns, two pediments and a great roof sign."""
    H, n = 1.02, 9
    g.box("stucco", W / 2, D / 2 + 0.05, -0.1, W, D - 0.10, H + 0.1, top="lead")
    with g.at(W / 2, 0.10):
        for i in range(n):
            x = -W / 2 + W * (i + 0.5) / n
            g.arch("coal" if i % 2 else "ember", x, -0.006, 0, W / n * 0.68, 0.25)
            for z, h in ((0.38, 0.19), (0.63, 0.17)):
                g.arch("pane", x, -0.006, z, W / n * 0.42, h)
        g.box("trim", 0, -0.02, 0.29, W + 0.02, 0.06, 0.05)
        _columns(g, "white", -W / 2 + 0.05, W / 2 - 0.05, -0.02, 0.34, 0.52, n + 1)
        g.box("trim", 0, -0.03, 0.86, W + 0.02, 0.09, 0.06)
        g.sign("VARIETIES NIGHTLY", 0, -0.055, 0.275, W * 0.72, 0.085, "crimsonp", "cream")
        for s in (-1, 1):
            _pediment(g, "stucco", s * W * 0.33, 0.06, H, W * 0.30, 0.16, 0.13)
        for i in range(7):
            a = W * (-0.44 + 0.88 * i / 6)
            g.beam("iron", (a, 0.34, H), (a, 0.20, H + 0.52), 0.020)
        g.box("crimsonp", 0, 0.20, H + 0.20, W * 0.98, 0.025, 0.34)
        g.text("cream", "THE PAVILION", 0, 0.18, H + 0.365, 0.33, W * 0.92)
    for x, deg in ((W, 90), (0, -90)):
        with g.at(x, D / 2, 0, deg):
            windows(g, D * 0.85, (0.08, 0.40, 0.66), 5, 0.09, 0.17, 1, arch=True)
    g.dome("verdigris", W * 0.5, D * 0.70, H, 0.24, 0.20)
    for x in (0.18, W - 0.18):
        for y in (0.4, D - 0.15):
            g.beam("umber", (x, y, H), (x, y, H + 0.42), 0.012)
            g.strip("madder", x, x + 0.14, y, H + 0.32, 0.09)


def theatre(g, W, D):
    H = 0.78
    g.box("stock", W / 2, D / 2 + 0.12, -0.1, W, D - 0.24, H + 0.1, top="lead")
    g.box("stock", W / 2, D * 0.66, H, W * 0.62, D * 0.44, 0.42)
    g.hip("slate", W / 2, D * 0.66, H + 0.42, W * 0.62, D * 0.44, 0.13)
    with g.at(W / 2, 0.24):
        w = W * 0.62
        g.box("stone", 0, -0.10, -0.02, w + 0.10, 0.22, 0.07)
        _columns(g, "stone", -w / 2 + 0.03, w / 2 - 0.03, -0.14, 0.05, 0.56, 6, r=0.034)
        _pediment(g, "stone", 0, -0.08, 0.61, w + 0.06, 0.20, 0.18)
        for i in range(5):
            g.arch("ember", -w * 0.4 + w * 0.2 * i, -0.006, 0.05, 0.11, 0.24)
        for s in (-1, 1):
            g.sign("PLAYS", s * W * 0.41, 0, 0.12, W * 0.16, 0.12, "white", "madder")
            windows(g, W * 0.17, (0.48,), 1, 0.11, 0.20, 1, arch=True, x0=s * W * 0.41)
        g.sign("THEATRE ROYAL", 0, D * 0.44 - 0.24, H + 0.14, W * 0.60, 0.21, "crimsonp", "cream")
        for s in (-1, 0, 1):  # muses along the cornice
            z = 0.66 + (0.18 if s == 0 else 0)
            g.cyl("sand", s * w * 0.5, -0.12, z, 0.028, 0.010, 0.13, n=6)
            g.ball("sand", s * w * 0.5, -0.12, z + 0.145, 0.018, detail=0)


def crescent(g, W, D):
    """Regent Street's quadrant: a curved stucco range over a colonnade of shops."""
    r = g.rng
    n, H, half = 14, 0.86, math.radians(38)
    R = (W / 2 - 0.02) / math.sin(half) - 0.45
    cx, cy = W * 0.5, 0.14 - R * math.cos(half)
    rim = lambda q, a: (cx + math.sin(a) * q, cy + math.cos(a) * q)
    ang = [-half + 2 * half * i / n for i in range(n + 1)]
    g.ground("setts", 0, 0, W, D)
    for i in range(n):
        p, q, s, t = rim(R, ang[i]), rim(R, ang[i + 1]), rim(R + 0.45, ang[i + 1]), rim(R + 0.45, ang[i])
        g.prism("stucco" if i % 4 else "blush", (p, q, s, t), -0.1, H, top="lead")
        w = math.hypot(q[0] - p[0], q[1] - p[1])
        with g.at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))):
            g.strip("skyglass", -w * 0.42, w * 0.42, -0.005, 0.03, 0.17)
            g.cyl("white", -w / 2, -0.09, 0, 0.018, 0.015, 0.24, n=6, cap=False)
            g.box("trim", 0, -0.05, 0.24, w * 1.02, 0.11, 0.04)
            g.strip(r.choice(SHOP_PAINT), -w * 0.44, w * 0.44, -0.108, 0.245, 0.03)
            windows(g, w, (0.33, 0.56), 1, 0.085, 0.16, 1)
            g.box("trim", 0, -0.012, H - 0.06, w * 1.02, 0.04, 0.04)
            g.frustum("slate", 0, 0.225, H, w, 0.44, w, 0.24, 0.13)
            if i % 2:
                g.box("trim", 0, 0.05, H + 0.01, 0.09, 0.09, 0.10)
                g.strip("pane", -0.03, 0.03, 0.0, H + 0.025, 0.07)
            if i % 3 == 0:
                pots(g, 0, 0.26, H, 0.08, 0.20, 0.24, "stock2")
    for i in range(6):
        person(g, W * (0.30 + 0.08 * i), 0.16 + 0.03 * (i % 2))


def market(g, W, D):
    """Iron and glass market hall between brick pavilions."""
    r = g.rng
    g.ground("setts", 0, 0, W, D)
    y, d, k = D * 0.60, D * 0.62, 3
    g.box("red", W / 2, y, -0.1, W * 0.96, d, 0.46)
    for i in range(k):
        yy = y - d / 2 + d * (i + 0.5) / k
        g.gable("skyglass", "skyglass", W / 2, yy, 0.42, W * 0.90, d / k, 0.17)
        for j in range(13):
            x = W * 0.05 + W * 0.90 * j / 12
            g.beam("trim", (x, yy - d / k / 2, 0.425), (x, yy, 0.595), 0.014)
        g.box("iron", W / 2, yy, 0.59, W * 0.90, 0.03, 0.022)
    for x in (W * 0.06, W * 0.5, W * 0.94):
        with g.at(x, y - d / 2 + 0.02):
            g.box("stock", 0, 0.03, -0.1, 0.40, 0.30, 0.78)
            g.arch("coal", 0, -0.126, 0, 0.22, 0.36)
            _pediment(g, "stone", 0, 0.03, 0.66, 0.36, 0.28, 0.12)
    with g.at(W * 0.5, y - d / 2):
        for i in range(12):
            if abs(i - 5.5) > 1.2 and i not in (0, 11):
                g.arch("pane", -W * 0.44 + W * 0.88 * i / 11, -0.006, 0, 0.17, 0.26)
        for s in (-1, 1):
            g.sign("MARKET", s * W * 0.24, 0, 0.27, W * 0.28, 0.15, "moss", "cream")
    with g.at(W * 0.5, y):
        g.box("trim", 0, 0, 0.55, 0.28, 0.28, 0.30)
        g.tube("white", ((0, -0.135, 0.73), (0, -0.155, 0.73)), 0.085, n=12)
        g.frustum("verdigris", 0, 0, 0.85, 0.34, 0.34, 0.03, 0.03, 0.28)
    for i in range(9):  # stalls
        x = 0.25 + (W - 0.5) * i / 8
        g.quad(r.choice(("madder", "indigo", "moss", "weld")), (x - 0.12, 0.20, 0.13), (x + 0.12, 0.20, 0.13), (x + 0.12, 0.34, 0.17), (x - 0.12, 0.34, 0.17))
        g.box("timberlight", x, 0.27, 0, 0.20, 0.09, 0.07, top=r.choice(("moss", "vermilion", "weld", "ochre")))
    for i in range(12):
        person(g, r.uniform(0.1, W - 0.1), r.uniform(0.04, 0.16) if i % 2 else 0.42)


def _railings(g, x0, y0, x1, y1):
    with g.no_ink():
        for x, y, sx, sy in ((x0, (y0 + y1) / 2, 0.012, y1 - y0), (x1, (y0 + y1) / 2, 0.012, y1 - y0), ((x0 + x1) / 2, y0, x1 - x0, 0.012), ((x0 + x1) / 2, y1, x1 - x0, 0.012)):
            g.box("iron", x, y, 0, sx, sy, 0.07)


def garden_square(g, W, D):
    """Railed residential square: lawns, crossing walks, plane trees and a bandstand. Kept low behind the Exchange."""
    r = g.rng
    g.ground("setts", 0, 0, W, D)
    m = 0.10
    g.ground("lawn", m, m, W - m, D - m, 0.016)
    with g.no_ink():
        g.ground("gravel", W / 2 - 0.06, m, W / 2 + 0.06, D - m, 0.021)
        g.ground("gravel", m, D * 0.62 - 0.06, W - m, D * 0.62 + 0.06, 0.021)
    _railings(g, m, m, W - m, D - m)
    x, y = W / 2, D * 0.62
    g.cyl("stone", x, y, 0, 0.17, 0.17, 0.05, n=8)
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        g.cyl("trim", x + 0.14 * math.cos(a), y + 0.14 * math.sin(a), 0.05, 0.008, 0.008, 0.16, n=5)
    g.cone("verdigris", x, y, 0.21, 0.19, 0.11)
    n = max(3, int((D - 0.3) / 0.27))
    for i in range(n):
        yy = 0.24 + (D - 0.48) * i / (n - 1)
        for s in (-1, 1):
            tree(g, W / 2 + s * (W / 2 - 0.24), yy, 0, r.uniform(0.75, 0.95))
    for s in (-1, 1):
        tree(g, W / 2 + s * 0.34, D - 0.24, 0, 0.85)
    for i in range(9):
        person(g, W / 2 + r.uniform(-0.05, 0.05) if i % 2 else r.uniform(0.3, W - 0.3), r.uniform(0.2, D - 0.2) if i % 2 else D * 0.62 + r.uniform(-0.05, 0.05))


def flower_garden(g, W, D):
    """Small public garden between Parliament and the Exchange: flower beds, no trees, nothing over the railings."""
    r = g.rng
    g.ground("lawn", 0, 0, W, D, 0.016)
    _railings(g, 0.02, 0.02, W - 0.02, D - 0.02)
    with g.no_ink():
        g.ground("gravel", W / 2 - 0.05, 0, W / 2 + 0.05, D, 0.021)
        g.ground("gravel", 0, D / 2 - 0.05, W, D / 2 + 0.05, 0.021)
        for i in (0, 1):
            for j in (0, 1):
                x, y = W * (0.25 + 0.5 * i), D * (0.25 + 0.5 * j)
                g.box("moss", x, y, 0, W * 0.30, D * 0.26, 0.035)
                for k in range(8):
                    g.ball(("vermilion", "weld", "cream", "madder")[(i + 2 * j + k) % 4], x + W * 0.13 * r.uniform(-1, 1), y + D * 0.10 * r.uniform(-1, 1), 0.045, 0.022, detail=0)
    g.cyl("stone", W / 2, D / 2, 0, 0.09, 0.09, 0.05, n=10)
    g.cyl("stone", W / 2, D / 2, 0.05, 0.03, 0.045, 0.08, n=8)
    for i in range(5):
        person(g, W * r.uniform(0.08, 0.92), D / 2 + r.uniform(-0.04, 0.04))


def flower_carts(g, W, D):
    """Row of barrows and one cart in the lane south of the Exchange portico."""
    r = g.rng
    g.ground("setts", 0, 0, W, D)
    for i in range(3):
        x = 0.16 + 0.23 * i
        c = ("madder", "cream", "moss")[i]
        g.box("timberlight", x, D * 0.55, 0.02, 0.17, 0.10, 0.06, top=("vermilion", "weld", "sage")[i])
        g.quad(c, (x - 0.10, D * 0.35, 0.14), (x + 0.10, D * 0.35, 0.14), (x + 0.10, D * 0.75, 0.175), (x - 0.10, D * 0.75, 0.175))
        person(g, x + 0.04, D * 0.15)
    wagon(g, W - 0.22, D * 0.5, load="barrels", body="moss", horses=0)


def hospital(g, W, D):
    """Long classical front with ward pavilions and a cupola."""
    g.ground("lawn", 0, 0, W, D)
    y = D * 0.62
    shed(g, W * 0.5, y, W * 0.86, 0.40, 0.70, "stock", "slate", n=14)
    for x in (W * 0.10, W * 0.90):
        g.box("stock", x, y - 0.05, -0.1, 0.50, 0.95, 0.88)
        g.hip("slate", x, y - 0.05, 0.78, 0.50, 0.95, 0.20)
        with g.at(x, y - 0.525):
            windows(g, 0.46, (0.08, 0.31, 0.54), 3, 0.08, 0.15, 1)
    with g.at(W * 0.5, y - 0.2):
        g.box("stone", 0, 0, -0.1, 0.80, 0.24, 0.86)
        g.box("stone", 0, -0.16, 0, 0.76, 0.12, 0.24)
        _columns(g, "white", -0.33, 0.33, -0.17, 0.24, 0.44, 6)
        for i in range(5):
            g.arch("coal", -0.28 + 0.14 * i, -0.226, 0, 0.08, 0.19)
        _pediment(g, "stone", 0, -0.05, 0.70, 0.80, 0.30, 0.17)
        with g.at(0, 0.2):
            _colonnade(g, "stone", 0.92, 0.11, 0.20)
            g.dome("verdigris", 0, 0, 1.12, 0.125, 0.14, n=12)
            _vane(g, 1.25)
        g.sign("HOSPITAL", W * 0.245, 0, 0.46, 0.62, 0.15, "indigo", "cream")
    for x in (0.6, 0.95, 1.35, W - 1.35, W - 0.95, W - 0.6):
        tree(g, x, 0.28 + 0.1 * (int(x * 10) % 3), 0, 0.85)


def workhouse(g, W, D):
    """Stern cruciform plan in walled yards."""
    g.ground("yard", 0, 0, W, D)
    cx, cy = W * 0.5, D * 0.52
    for sx, sy, w, d in ((cx, cy, W * 0.86, 0.34), (cx, cy, 0.34, D * 0.82), (W * 0.06, cy, 0.30, D * 0.72), (W * 0.94, cy, 0.30, D * 0.72)):
        shed(g, sx, sy, w, d, 0.62, "stock2", "slate2", rise=0.15, axis="x" if w > d else "y", n=16 if w > d else 2)
    g.lathe("stock2", cx, cy, 0, ((0.30, 0), (0.30, 1.0)), n=8, turn=math.pi / 8)
    g.lathe("slate2", cx, cy, 1.0, ((0.34, 0), (0.05, 0.22)), n=8, turn=math.pi / 8)
    for deg in (0, 45, -45):
        with g.at(cx, cy, 0, deg):
            g.arch("pane", 0, -0.285, 0.72, 0.11, 0.20)
    g.box("stock2", W / 2, 0.04, 0, W, 0.04, 0.20)
    g.sign("UNION WORKHOUSE", W * 0.5, 0.02, 0.05, 1.5, 0.15, "coal", "cream")


def prison(g, W, D):
    """Radial wings around a watch tower inside a high wall with a castle gate."""
    g.ground("yard", 0, 0, W, D)
    cx, cy = W * 0.5, D * 0.62
    for deg, ln in ((180, 1.55), (0, 1.55), (218, 1.35), (322, 1.35), (270, 0.92)):
        with g.at(cx, cy, 0, deg):
            shed(g, ln * 0.56, 0, ln * 0.88, 0.30, 0.52, "sooty", "slate2", rise=0.14)
            for s, y in ((0, -0.15), (180, 0.15)):
                with g.at(ln * 0.56, y, 0, s):
                    windows(g, ln * 0.82, (0.08, 0.29), int(ln * 6), 0.05, 0.075, 1)
    g.lathe("sooty", cx, cy, 0, ((0.27, 0), (0.27, 0.82), (0.31, 0.84), (0.31, 0.90)), n=10)
    g.cone("slate2", cx, cy, 0.90, 0.30, 0.26, n=10)
    wall = ((0.03, 0.06), (W - 0.03, 0.06), (W - 0.03, D - 0.05), (0.03, D - 0.05))
    for (ax, ay), (bx, by) in zip(wall, wall[1:] + wall[:1]):
        g.box("sooty", (ax + bx) / 2, (ay + by) / 2, 0, abs(bx - ax) + 0.05, abs(by - ay) + 0.05, 0.28)
    with g.at(W * 0.5, 0.12):
        for x in (-0.23, 0.23):
            g.cyl("sand", x, 0, 0, 0.12, 0.12, 0.52, n=10)
            g.cyl("sand", x, 0, 0.52, 0.145, 0.145, 0.07, n=10)
        g.box("sand", 0, 0.02, 0, 0.36, 0.16, 0.44)
        g.arch("coal", 0, -0.068, 0, 0.18, 0.28)


# ----------------------------------------------------------------------------------------------------------------------
# Laying it all out
# ----------------------------------------------------------------------------------------------------------------------
QUARTERS = (  # builder, west, south, width, depth
    (textile, -9.46, -11.55, 3.70, 1.18), (furniture, -1.34, -11.55, 2.80, 1.18), (goods_yard, 4.36, -11.55, 2.64, 1.18), (tannery, 7.88, -11.55, 2.86, 1.18),
    (flower_carts, 0.06, 3.88, 1.02, 0.34), (flower_garden, 1.24, 3.90, 1.38, 0.88), (cooperage, 3.24, -8.10, 0.46, 1.85), (brickfield, 11.24, -5.70, 1.90, 1.25),
    (shipyard, -12.66, 1.78, 3.12, 2.70), (brewery, -12.72, 5.34, 3.18, 2.74), (hospital, -12.74, 8.94, 3.18, 1.94), (workhouse, -12.78, 11.68, 3.24, 2.15),
    (textile_far, -8.86, 8.92, 4.04, 1.98), (pottery, -4.03, 5.90, 2.05, 2.12), (crescent, -4.02, 8.84, 2.04, 1.20), (garden_square, -1.18, 8.84, 1.76, 2.02), (glassworks, -0.95, 11.72, 1.62, 2.02),
    (theatre, 0.72, 8.84, 1.90, 1.20), (pavilion, 3.28, 8.86, 1.95, 1.05), (printing, 3.28, 6.05, 3.48, 1.98), (chemical, 12.08, 5.75, 3.26, 2.32),
    (market, 12.12, 8.98, 3.26, 1.95), (prison, 7.72, 11.72, 3.66, 2.10), (gasworks, 3.32, 11.70, 3.55, 2.15),
    (factory, -16.95, 11.75, 2.30, 0.72), (factory, -8.80, 14.70, 2.40, 0.72), (factory, -0.95, 14.70, 2.30, 0.72), (factory, 12.35, 14.70, 2.50, 0.72),
    (factory, 5.75, 15.90, 1.20, 0.72), (factory, -16.95, 15.40, 2.20, 0.72), (factory, 16.60, 9.10, 2.20, 0.72), (factory, -11.60, 16.05, 1.60, 0.72), (factory, 7.72, 14.70, 1.15, 0.72),
)
STEEPLES = (  # x, y, kind, scale, nave
    (-8.50, 7.10, 3, 1.0, False), (-3.75, 12.50, 0, 1.15, True), (7.98, 9.60, 1, 1.15, True), (-8.40, 12.60, 6, 1.1, True), (1.95, 12.30, 10, 1.1, False), (12.70, 12.40, 2, 1.15, True),
    (-15.60, 9.80, 7, 1.15, True), (-3.75, 15.30, 5, 1.2, True), (3.80, 15.40, 4, 1.2, True), (9.60, 15.75, 11, 1.2, True), (-12.20, 15.50, 9, 1.2, True), (10.98, 7.20, 8, 1.0, False),
)


def _quarters(g, plan):
    for fn, x, y, w, d in QUARTERS:
        plan.take(x + w / 2, y + d / 2, 0, w + 0.10, d + 0.10)
        with g.lot(x, y, terrain_z_at(x + w / 2, y + d * 0.3)):
            fn(g, w, d)
    for x, y, kind, k, nave in STEEPLES:
        plan.take(x + (0.49 * k if nave else 0), y + 0.03, 0, (1.42 if nave else 0.55) * k, 0.62 * k)
        with g.lot(x, y, terrain_z_at(x, y)):
            church(g, kind, k, nave)


def _low_lot(g, w, d, room):
    """Ground that must stay low because something worth seeing lies behind it: gardens, stalls and small open-air trades."""
    r = g.rng
    kind = r.choice(("garden", "garden", "garden", "stalls", "timber", "laundry", "mason", "allotment", "carter") if room > 0.24 else ("garden", "allotment"))
    ground = {"garden": "lawn", "allotment": "earth", "stalls": "setts", "laundry": "lawn", "mason": "yard"}.get(kind, "dirt")
    g.ground(ground, -w / 2, 0, w / 2, d, 0.012 + 0.003 * r.random())
    if kind in ("garden", "allotment", "laundry"):
        with g.no_ink():
            g.box("iron", 0, 0.01, 0, w, 0.012, 0.06)
    if kind == "garden":
        with g.no_ink():
            g.ground("gravel", -w * 0.08, 0, w * 0.08, d, 0.019)
        for i in (-1, 1):
            if room > 0.3:
                tree(g, i * w * 0.27, d * r.uniform(0.3, 0.7), 0, min(1.0, room / 0.36) * r.uniform(0.7, 0.95))
            else:
                g.ball("sage", i * w * 0.27, d * 0.5, 0.03, 0.07, sz=0.7, smooth=False)
        person(g, w * 0.02, d * 0.4)
    elif kind == "allotment":
        n = max(2, int(d / 0.11))
        with g.no_ink():
            for i in range(n):
                y = d * (i + 0.6) / (n + 0.2)
                g.box(r.choice(("moss", "sage", "lawn", "grass")), -w * 0.06, y, 0.012, w * 0.72, 0.045, 0.035)
        g.box("timberdark", w * 0.40, d * 0.75, 0, 0.09, 0.09, 0.13)
        person(g, w * 0.36, d * 0.3)
    elif kind == "stalls":
        c = r.choice(("madder", "indigo", "moss", "weld"))
        for i in range(max(1, int(w / 0.26))):
            x = -w / 2 + 0.14 + 0.26 * i
            g.quad(c if i % 2 else "cream", (x - 0.10, 0.10, 0.13), (x + 0.10, 0.10, 0.13), (x + 0.10, 0.24, 0.175), (x - 0.10, 0.24, 0.175))
            g.box("timberlight", x, 0.17, 0, 0.17, 0.10, 0.07, top=r.choice(("moss", "vermilion", "weld", "cream")))
            person(g, x + 0.05, 0.30)
        for i in range(4):
            barrel(g, -w * 0.3 + 0.08 * i, d * 0.75)
    elif kind == "laundry":
        for f in (0.3, 0.58, 0.86):
            washing(g, -w * 0.42, w * 0.42, d * f)
        person(g, w * 0.1, d * 0.44, skirt=True)
    elif kind == "mason":
        for i in range(max(2, int(w / 0.15))):
            x = -w / 2 + 0.09 + 0.145 * i
            g.box("stone", x, d * 0.75, 0, 0.11, 0.08, r.uniform(0.05, 0.12))
            if i % 3 == 0:
                g.cyl("white", x, d * 0.30, 0, 0.024, 0.020, 0.15, n=7)
            elif i % 3 == 1:
                g.box("sand", x, d * 0.32, 0, 0.09, 0.09, 0.06)
        person(g, w * 0.15, d * 0.5, skirt=False)
    elif kind == "timber":
        planks(g, -w * 0.18, d * 0.35, w * 0.5, 0.17, min(0.2, room * 0.6), r.choice(("timberlight", "oak", "mahogany")))
        for i in range(3):
            g.tube("umber", ((-w * 0.4, d * 0.72 + 0.075 * i, 0.045), (w * 0.12, d * 0.72 + 0.075 * i, 0.045)), 0.034, n=7)
        person(g, w * 0.25, d * 0.3, skirt=False)
    else:
        wagon(g, -w * 0.18, d * 0.35, load=r.choice(("barrels", "coal", "bales", "planks")), body=r.choice(("moss", "crimsonp", "indigo", "umber")))
        heap(g, r.choice(("coal", "gravel", "chestnut")), w * 0.26, d * 0.74, 0.11, 0.09)


def _line_streets(g, plan):
    r = g.rng
    segments = [(half_w, a, b) for half_w, pts in LC.STREETS for a, b in zip(pts, pts[1:])]
    segments.sort(key=lambda s: abs(s[2][1] - s[1][1]) > abs(s[2][0] - s[1][0]))  # east-west rows claim the corners
    for half_w, (ax, ay), (bx, by) in segments:
        length = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / length, (by - ay) / length
        off = half_w + PAVEMENT + 0.02
        for side in (1, -1):
            nx, ny = -uy * side, ux * side
            deg = math.degrees(math.atan2(-nx, ny))
            spot = lambda along, away: (ax + ux * along + nx * away, ay + uy * along + ny * away)
            t, left, run = 0.0, 0, []
            while t < length - 0.3:
                if left <= 0:
                    style, left = r.choice(STYLES), r.randint(2, 6)
                    roof, floors, d, w0 = r.choice(style[3]), r.choice((2, 3, 3, 3, 4)), r.uniform(0.50, 0.66), r.uniform(0.40, 0.60)
                w = min(w0 * r.uniform(0.94, 1.08), length - t)
                cx, cy = spot(t + w / 2, off + d / 2)
                fits = in_frame(cx, cy, 0.8) and FRONT_Y < cy < 17.3
                if fits and not plan.free(cx, cy, deg, w, d):
                    shallow = next((q for q in (0.40, 0.26) if q < d - 0.02 and plan.free(*spot(t + w / 2, off + q / 2), deg, w, q)), 0.0)
                    fits, d = shallow > 0, shallow or d  # squeezed against an open space or a landmark
                if not fits:
                    _terrace(g, run, side, deg)
                    t, run = t + 0.05, []
                    continue
                yd = next((q for q in (0.42, 0.2) if plan.free(*spot(t + w / 2, off + d + q / 2 + 0.01), deg, w, q, house=False)), 0.0)
                room = min(headroom(*spot(t + w / 2, off + q), w / 2) for q in (0.05, d))
                plan.take(*spot(t + w / 2, off + (d + yd) / 2), deg, w, d + yd, built=room > FLOOR0 + 0.18)
                run.append((spot(t + w / 2, off), w, d, yd, floors, style, roof, room, left % 2 == 0))
                t, left = t + w, left - 1
            _terrace(g, run, side, deg)


def _terrace(g, run, side, deg):
    """Draws one unbroken row of lots. A lone lot becomes a garden or a yard: no house stands by itself on open ground."""
    r = g.rng
    lonely = sum(lot[1] for lot in run) < 0.9
    for i, ((x, y), w, d, yd, floors, style, roof, room, flip) in enumerate(run):
        ends = (i == 0, i == len(run) - 1)
        lod = lod_at(y)
        fl = floors + (r.random() < 0.18) - (r.random() < 0.12)
        while fl > 1 and FLOOR0 + (fl - 1) * FLOOR + 0.20 > room:
            fl -= 1
        fl = max(1, fl)
        with g.lot(x, y, terrain_z_at(x, y), deg):
            if FLOOR0 + 0.18 > room or (lonely and y < 8):
                _low_lot(g, w, d + yd, room)
                continue
            kind = "pub" if any(ends) and r.random() < 0.40 else "shop" if r.random() < 0.55 else "house"
            house(g, w, d, fl, style, roof, lod, kind, ends if side > 0 else ends[::-1], flip)
            if yd:
                yard(g, w, yd, d, lod, not g.sees())
            if lod == 1 and r.random() < 0.10:
                g.smoke(w / 2 - 0.04, d / 2, FLOOR0 + (fl - 1) * FLOOR + 0.36, s=0.30, puffs=5)


def _workshop(g, w, d, lod, room):
    """Anonymous small works: pitched shed or north lights, perhaps with a stub of a stack."""
    r = g.rng
    h = min(room - 0.25, r.uniform(0.42, 0.72))
    wall = r.choice(("red", "stock2", "sooty", "red2"))
    if r.random() < 0.5:
        sawtooth(g, 0, d / 2, w, d, h * 0.75, max(3, int(w / 0.28)), 0.14, wall=wall)
    else:
        shed(g, 0, d / 2, w, d, h, wall, r.choice(("slate", "slate2", "tile")), n=max(3, int(w / 0.2)))
        if lod < 2:
            g.sign(r.choice(("FOUNDRY", "BOILERS", "HAT WORKS", "ROPES", "GLUE", "STAYS", "PIANOS", "NAILS", "BELLS", "DYERS", "PAPER", "TOBACCO", "SOAP WORKS", "CANDLES")),
                   0, 0, h - 0.17, w * 0.7, 0.14, r.choice(("coal", "crimsonp", "indigo", "moss")), "cream")
    if room > 1.4:
        stack(g, w / 2 - 0.09, d - 0.09, 0, r.uniform(1.1, 1.5), r=0.055, mat=wall, smoke=0.45 if r.random() < 0.6 else 0, puffs=6)


def _fill_blocks(g, plan):
    """Back rows, workshops, courts and gardens in the ground that the street fronts left over."""
    r = g.rng
    for w, d, yd in ((1.7, 0.55, 0.25), (1.15, 0.55, 0.25), (1.15, 0.5, 0.0), (0.62, 0.45, 0.2), (0.62, 0.42, 0.0), (0.40, 0.36, 0.0)):
        y = FRONT_Y
        while y < 17.0:
            x = -24.0
            while x < 24.0:
                cx, cy = x + w / 2, y + (d + yd) / 2
                if not plan.free_box(x, y, w, d + yd):
                    x += 0.10
                    continue
                if not in_frame(cx, cy, 0.8):
                    x += 0.4
                    continue
                alone = cy < 8 and w < 1.0 and not plan.has_neighbour(x, y, w, d + yd)
                lod = max(1, lod_at(cy))
                room = min(headroom(cx, y + 0.05, w / 2), headroom(cx, y + d, w / 2))
                low = alone or room < FLOOR0 + 0.17
                plan.take(cx, cy, 0, w + 0.02, d + yd + 0.03, built=not low)
                with g.lot(cx, y, terrain_z_at(cx, cy)):
                    if low:
                        n = max(1, round(w / 0.55))
                        for i in range(n):
                            with g.at(-w / 2 + w * (i + 0.5) / n, 0):
                                _low_lot(g, w / n, d + yd, room)
                    elif w > 1.0 and room > 0.7 and r.random() < 0.24:
                        _workshop(g, w, d, lod, room)
                    else:
                        style, n = r.choice(STYLES), max(1, round(w / 0.45))
                        roof, floors, flip = r.choice(style[3]), r.choice((1, 2, 2, 3) if lod < 2 else (2, 3, 3, 4)), r.random() < 0.5
                        while floors > 1 and FLOOR0 + (floors - 1) * FLOOR + 0.2 > room:
                            floors -= 1
                        for i in range(n):
                            with g.at(-w / 2 + w * (i + 0.5) / n, 0):
                                house(g, w / n, d, floors, style, roof, lod, "house", (i == 0, i == n - 1), flip)
                    if yd and not low:
                        yard(g, w, yd, d, 2, False)
                x += w
            y += 0.10
    for _ in range(5200):  # last corners: a tree, a few casks, a passer-by
        x, y = r.uniform(-20, 20), r.uniform(FRONT_Y, 14)
        if plan.free(x, y, 0, 0.24, 0.24, house=False) and in_frame(x, y, 0.3):
            plan.take(x, y, 0, 0.26, 0.26)
            g.level, g.foot = haze_at(y), 0.0
            t, z = r.random(), terrain_z_at(x, y)
            if t < 0.45 and headroom(x, y, 0.1) > 0.3:
                tree(g, x, y, z, r.uniform(0.65, 0.95))
            elif t < 0.62:
                for i in range(3):
                    barrel(g, x - 0.07 + 0.07 * i, y + 0.03 * (i % 2), z)
            elif t < 0.75:
                g.box("oak", x - 0.04, y, z, 0.09, 0.08, 0.08)
                g.box("timberlight", x + 0.06, y + 0.02, z, 0.08, 0.07, 0.06)
            else:
                person(g, x, y, z)


def _far_city(g, plan):
    """Rooflines, stacks, domes and spires that get smaller, paler and plainer until they melt into the sky."""
    r = g.rng
    y = 17.62
    while y < 28.5:
        x = -26.0
        while x < 24.5:
            w = r.uniform(0.45, 1.25)
            z = terrain_z_at(x, y) if y < 22 else 1.62 - (y - 22) * 0.24
            if not in_frame(x + w / 2, min(y, 22.0), 1.0) or (y < 21.6 and not plan.free(x + w / 2, y + 0.2, 0, w, 0.45)):
                x += 0.12
                continue
            wall = r.choice(("stock", "red", "stock2", "sooty", "stucco", "red2", "stone"))
            t, h = r.random(), r.uniform(0.42, 0.80)
            with g.lot(x + w / 2, y, z):
                g.foot = z - 0.10 if y < 22 else 0.0
                if t < 0.80:
                    g.box(wall, 0, 0.22, -0.5, w, 0.44, h + 0.5)
                    if r.random() < 0.7:
                        g.gable(wall, r.choice(("slate", "slate2", "tile")), 0, 0.22, h, w, 0.44, 0.15)
                    else:
                        g.box("lead", 0, 0.22, h, w * 0.96, 0.38, 0.05)
                    for i in range(1 + int(w / 0.5)):
                        g.box(wall, -w / 2 + 0.08 + 0.5 * i, 0.22, h + 0.05, 0.08, 0.10, 0.20)
                    if y < 19.5:
                        windows(g, w * 0.94, (h - 0.19, h - 0.40), max(2, round(w / 0.2)), 0.07, 0.11, 2)
                elif t < 0.87:
                    g.box("red", 0, 0.22, -0.5, w, 0.44, h + 0.35)
                    stack(g, 0, 0.25, 0, r.uniform(1.3, 1.9), r=0.065, mat="red", smoke=0.55 if r.random() < 0.5 else 0, smoke_mat="smoke", puffs=7)
                elif t < 0.90:
                    q = min(0.36, w * 0.45)
                    g.cyl("stone", 0, 0.25, -0.5, q, q, h + 0.55, n=14)
                    g.dome("lead", 0, 0.25, h + 0.05, q, q * 0.9, n=14)
                    g.cyl("stone", 0, 0.25, h + 0.05 + q * 0.88, 0.05, 0.04, 0.16, n=8)
                elif t < 0.93:
                    g.box("stone", 0, 0.2, -0.5, 0.26, 0.26, h + 0.85)
                    g.cone(r.choice(("slate", "stone", "lead")), 0, 0.2, h + 0.35, 0.16, r.uniform(0.55, 0.85), n=6)
                else:
                    q = min(0.40, w * 0.45)
                    g.cyl("gasgreen", 0, 0.25, -0.5, q, q, h + 0.45, n=16)
                    for i in range(8):
                        a = TAU * i / 8
                        g.box("iron", math.cos(a) * q * 1.08, 0.25 + math.sin(a) * q * 1.08, 0, 0.03, 0.03, h + 0.2)
            x += w + (0.0 if r.random() < 0.7 else 0.10)
        y += 0.62 if y < 21.6 else 0.95


def _haze_veils(coll):
    """Three sheets of thin mist across the far city. Freestyle draws no ink behind the first, so the horizon is pure wash."""
    import bpy

    for i, (y, alpha) in enumerate(((17.44, 0.08), (19.45, 0.14), (22.35, 0.16))):
        mat = bpy.data.materials.new(f"Fab_Veil{i}")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out, mix = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeMixShader")
        clear, glow = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
        glow.inputs["Color"].default_value = (*es.hex_to_linear_rgb("#E6DCC6"), 1.0)
        mix.inputs[0].default_value = alpha
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(glow.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        mesh = bpy.data.meshes.new(f"Fab_Veil{i}")
        mesh.from_pydata([(-60, y, -2), (60, y, -2), (60, y, 14), (-60, y, 14)], [], [(0, 1, 2, 3)])
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(mesh.name, mesh)
        for ray in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
            setattr(obj, f"visible_{ray}", False)
        LC.link_only(obj, coll)


def build_city_fabric():
    coll = LC.get_or_create_collection(LC.COLL_FABRIC, clear=True)
    g, plan = Geo(), Plan()
    _quarters(g, plan)
    _line_streets(g, plan)
    _fill_blocks(g, plan)
    _far_city(g, plan)
    g.finish(coll)
    _haze_veils(coll)
    return coll
