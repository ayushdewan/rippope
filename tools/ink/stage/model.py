"""A small modeller for the ink renderer: solids are put together here and written in the format that src/scene.blood reads."""
import pathlib

import numpy as np
import shapely


def wobble(seed, t, size, pace=1.0):
    """A line that wanders by about `size`: the same seed gives the same line, so two stones can share an edge."""
    d = np.random.default_rng(seed)
    t = np.asarray(t, float)
    out = np.zeros_like(t)
    for k, much in ((1.1, 0.55), (2.7, 0.45), (6.3, 0.30)):
        out += much * np.sin(t * k * pace * d.uniform(0.8, 1.25) * 2 + d.uniform(0, 6.283))
    return out * size


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Model:
    def __init__(self):
        self.points, self.faces, self.parts = [], [], []
        self.objects, self.stuffs = {}, {}
        self.solids = 0

    def solid(self, points, faces, thing, stuff, round_=False, home="Hall", part=None):
        """Adds a solid. Points are not shared between solids, so every solid gets its own edge."""
        thing = self.objects.setdefault((thing, home), len(self.objects))
        stuff = self.stuffs.setdefault(stuff, len(self.stuffs))
        first = len(self.points)
        self.points.extend(map(tuple, points))
        if part is None:
            part = self.solids
            self.solids += 1
        for a, b, c in faces:
            self.faces.append((a + first, b + first, c + first, thing, stuff | (0x80000000 if round_ else 0)))
            self.parts.append(part)
        return part

    # Shapes

    def slab(self, shape, at, right, up, deep, thing, stuff, lean=(0.0, 0.0), **more):
        """A flat piece with the outline `shape`, seen from its front: `right` and `up` span the front, and it is `deep` thick behind it.
        `lean` tips the front by so much for every step to the right and up."""
        right, up = np.asarray(right, float), np.asarray(up, float)
        out = np.cross(right, up)
        at = np.asarray(at, float)
        parts = [shape] if shape.geom_type == "Polygon" else [g for g in getattr(shape, "geoms", []) if g.geom_type == "Polygon"]
        for p in parts:
            if p.area < 1e-5:
                continue
            p = shapely.orient_polygons(p)
            mid = np.array(p.centroid.coords[0])
            points, faces, seen = [], [], {}

            def corner(q, back):
                key = (round(q[0], 6), round(q[1], 6), back)
                if key not in seen:
                    seen[key] = len(points)
                    rise = lean[0] * (q[0] - mid[0]) + lean[1] * (q[1] - mid[1])
                    points.append(at + right * q[0] + up * q[1] + out * (-deep if back else rise))
                return seen[key]

            for t in shapely.constrained_delaunay_triangles(p).geoms:
                t = shapely.orient_polygons(t)
                faces.append([corner(q, False) for q in list(t.exterior.coords)[:3]])
            for ring in [p.exterior, *p.interiors]:
                run = list(ring.coords)
                for a, b in zip(run, run[1:]):
                    a0, b0, a1, b1 = corner(a, False), corner(b, False), corner(a, True), corner(b, True)
                    faces += [(a0, a1, b1), (a0, b1, b0)]
            self.solid(points, faces, thing, stuff, **more)

    def sheet(self, place, nu, nv, thing, stuff, round_=True, **more):
        """A bent surface: place(u, v) for u and v from 0 to 1."""
        points = [place(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        faces = []
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i
                faces += [(a, a + 1, a + nu + 2), (a, a + nu + 2, a + nu + 1)]
        self.solid(points, faces, thing, stuff, round_=round_, **more)

    def turned(self, foot, axis, profile, thing, stuff, sides=24, round_=True, twist=0.0, ends=True, **more):
        """A thing turned on a lathe: `profile` lists (height, radius) along `axis` from `foot`."""
        axis = unit(axis)
        side = unit(np.cross(axis, (0.31, 0.95, 0.05) if abs(axis[2]) > 0.8 or abs(axis[0]) > 0.8 else (0, 0, 1)))
        other = np.cross(axis, side)
        foot = np.asarray(foot, float)
        rings = []
        for h, r in profile:
            a = np.arange(sides) / sides * 2 * np.pi + twist
            rings.append([foot + axis * h + side * r * np.cos(q) + other * r * np.sin(q) for q in a])
        part = more.pop("part", None)
        for k in range(len(rings) - 1):
            points = rings[k] + rings[k + 1]
            faces = []
            for i in range(sides):
                j = (i + 1) % sides
                faces += [(i, j, sides + j), (i, sides + j, sides + i)]
            part = self.solid(points, faces, thing, stuff, round_=round_, part=part, **more)
        if ends:
            for ring, flip in ((rings[0], True), (rings[-1], False)):
                faces = [(0, i + 1, i) if flip else (0, i, i + 1) for i in range(1, sides - 1)]
                self.solid(ring, faces, thing, stuff, part=part, **more)
        return part

    def rod(self, a, b, r, thing, stuff, sides=12, **more):
        a, b = np.asarray(a, float), np.asarray(b, float)
        return self.turned(a, b - a, [(0, r), (np.linalg.norm(b - a), r)], thing, stuff, sides=sides, **more)

    def tube(self, path, r, thing, stuff, sides=10, flat=1.0, across=None, **more):
        """A bent rod along `path`. `r` may be a list. `flat` squeezes it along `across`, for iron bands."""
        path = np.asarray(path, float)
        n = len(path)
        r = np.broadcast_to(r, n)
        points, faces = [], []
        side = None
        for i in range(n):
            way = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            if across is not None:
                side = unit(np.asarray(across, float) - way * np.dot(across, way))
            elif side is None:
                side = unit(np.cross(way, (0.2, 0.1, 1.0) if abs(way[2]) < 0.9 else (1, 0, 0)))
            else:
                side = unit(side - way * np.dot(side, way))
            other = np.cross(way, side)
            for k in range(sides):
                q = k / sides * 2 * np.pi
                points.append(path[i] + side * r[i] * flat * np.cos(q) + other * r[i] * np.sin(q))
        for i in range(n - 1):
            for k in range(sides):
                a, b = i * sides + k, i * sides + (k + 1) % sides
                faces += [(a, b, b + sides), (a, b + sides, a + sides)]
        part = self.solid(points, faces, thing, stuff, round_=True, **more)
        for i, flip in ((0, True), (n - 1, False)):
            ring = points[i * sides:(i + 1) * sides]
            self.solid(ring, [(0, k + 1, k) if flip else (0, k, k + 1) for k in range(1, sides - 1)], thing, stuff, part=part, **more)
        return part

    def box(self, low, high, thing, stuff, **more):
        (x0, y0, z0), (x1, y1, z1) = low, high
        p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        f = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
        self.solid(p, f, thing, stuff, **more)

    # Files

    def write(self, folder, views, shines=(), lights=()):
        """`views` are the rows of views.tsv, see `level_view`. `shines` are the materials that glow."""
        folder = pathlib.Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / "mesh.bin", "wb") as f:
            f.write(b"INK1")
            f.write(np.array([len(self.points), len(self.faces)], "<u4").tobytes())
            f.write(np.array(self.points, "<f4").tobytes())
            f.write(np.array(self.faces, "<u4").tobytes())
        (folder / "parts.bin").write_bytes(np.array(self.parts, "<u4").tobytes())

        def table(name, head, rows):
            (folder / name).write_text("\n".join("\t".join(map(str, r)) for r in [head, *rows]) + "\n")

        table("objects.tsv", ["index", "name", "collection"], [(i, name, home) for (name, home), i in self.objects.items()])
        glow = lambda name: (1.0, 0.7, 0.2) if name in shines else (0, 0, 0)
        table("materials.tsv", "index name base_r base_g base_b emission_r emission_g emission_b roughness metallic alpha".split(),
              [(i, name, 0.4, 0.4, 0.4, *glow(name), 0.9, 0, 1) for name, i in self.stuffs.items()])
        table("lights.tsv", "type px py pz dx dy dz r g b energy size".split(), lights)
        rows = [(name, kind, w, h, *place, *clip) for name, kind, w, h, place, clip in views]
        table("views.tsv", "name projection width height".split() + [f"view_{i}{j}" for i in range(4) for j in range(4)] + [f"clip_{i}{j}" for i in range(4) for j in range(4)], rows)


def level_view(name, w, h, eye, focal, horizon):
    """A camera that looks along +y without tilting. `focal` is its focal length and `horizon` the row of the horizon, both in dots."""
    x, y, z = eye
    place = [1, 0, 0, -x, 0, 0, 1, -z, 0, -1, 0, y, 0, 0, 0, 1]
    clip = [2 * focal / w, 0, 0, 0, 0, 2 * focal / h, 2 * horizon / h - 1, 0, 0, 0, -1, -0.2, 0, 0, -1, 0]
    return name, "PERSP", w, h, place, clip
