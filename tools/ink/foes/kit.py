"""Iron, copper and timber for the enemies: solids that can be bent, posed and written as a scene for `ink`.

A creature looks along -x, its own left and right lie along y, and z is up. Lengths are free, since `Foe.write` fits the creature
to the sheet. `Foe.at` is where the next solid goes: a 4x4 frame, set for a while by `with f.frame(...)`.

A creature that moves is built anew for every frame, by a function of its pose, out of the same solids in the same order. The pose of the
first frame of its idle clip is the one it is painted in: `Foe.write` is given both and tells `ink --figure` where every point stood then, and
hatching, wash, paper and shade belong to that place. So they travel with a solid and never crawl.
"""

from __future__ import annotations

import contextlib
import math
import pathlib

import numpy as np

SMOOTH = 1 << 31
TAU = 2 * math.pi


def stuff(wash, ink, strong=1.0, hatch=0.55, line=1.0, glow=False):
    """What something is made of: the wash and the pen (sRGB), how strong the wash is, how much is hatched, and the weight of lines."""
    return dict(wash=wash, ink=ink, strong=strong, hatch=hatch, line=line, glow=glow)


# ---------------------------------------------------------------------------------------------------------------------
# Points and frames
# ---------------------------------------------------------------------------------------------------------------------
def v(*a):
    return np.array(a, float)


def unit(a):
    n = np.linalg.norm(a)
    return a / n if n > 1e-12 else np.array([0.0, 0.0, 1.0])


def move(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def scale(x, y=None, z=None):
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


def turn(axis, deg):
    """Turned about an axis ('x', 'y', 'z' or a vector) through the origin."""
    a = unit(np.array({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis] if isinstance(axis, str) else axis, float))
    t = math.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    m = np.eye(4)
    m[:3, :3] = np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * (k @ k)
    return m


def aim(at, way, up=(0, 0, 1)):
    """A frame at `at` whose z runs along `way` and whose x is as close to `up` as it can be."""
    z = unit(np.array(way, float))
    u = np.array(up, float)
    x = u - z * u.dot(z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross(z, (0.0, 1.0, 0.0))
    x = unit(x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, at
    return m


def curve(pts, n=40, closed=False):
    """A smooth way through `pts` with `n` points at even distances. Points may carry more numbers, such as a radius."""
    p = np.array(pts, float)
    if len(p) == 2 and not closed:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        # Centripetal enough for hand-placed points, and never loops back on itself where they lie close.
        m0, m1 = (c - a) * 0.5, (d - b) * 0.5
        k = np.linalg.norm((c - b)[:3])
        for m in (m0, m1):
            s = np.linalg.norm(m[:3])
            if s > 1.3 * k > 0:
                m *= 1.3 * k / s
        out.append((2 * t**3 - 3 * t**2 + 1) * b + (t**3 - 2 * t**2 + t) * m0 + (-2 * t**3 + 3 * t**2) * c + (t**3 - t**2) * m1)
    out = np.vstack(out + [q[-2:-1]])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))])
    s = np.linspace(0, far[-1], n)
    return np.stack([np.interp(s, far, out[:, i]) for i in range(out.shape[1])], 1)


def length(path):
    return float(np.linalg.norm(np.diff(np.array(path)[:, :3], axis=0), axis=1).sum())


def about(at, axis, deg):
    """A turn about an axis through `at`."""
    return move(*at) @ turn(axis, deg) @ move(*(-q for q in at))


def keys(i, table):
    """The pose of frame `i` out of a table of name: [(frame, value), ...], eased from each to the next. Values may be tuples."""
    out = {}
    for name, row in table.items():
        t = [r[0] for r in row]
        k = min(max(int(np.searchsorted(t, i, "right")) - 1, 0), len(row) - 1)
        a, b = row[k], row[min(k + 1, len(row) - 1)]
        q = 0.0 if b[0] <= a[0] else min(max((i - a[0]) / (b[0] - a[0]), 0.0), 1.0)
        q = q * q * (3 - 2 * q)
        x, y = np.array(a[1], float), np.array(b[1], float)
        w = x + (y - x) * q
        out[name] = float(w) if w.ndim == 0 else tuple(w.tolist())
    return out


def reach(hip, knee, foot, hip1, foot1):
    """Where the knee of a leg goes when its hip and foot move to `hip1` and `foot1`, and where the foot ends if that is too far."""
    hip, knee, foot, hip1, foot1 = (np.array(q, float) for q in (hip, knee, foot, hip1, foot1))
    a, b = np.linalg.norm(knee - hip), np.linalg.norm(foot - knee)
    w = foot1 - hip1
    d = np.linalg.norm(w)
    if d > (a + b) * 0.998:
        w = w * (a + b) * 0.998 / d
        foot1, d = hip1 + w, (a + b) * 0.998
    d = max(d, abs(a - b) * 1.002)
    u, u0 = w / np.linalg.norm(w), unit(foot - hip)
    pole = (knee - hip) - u0 * (knee - hip).dot(u0)
    pole = unit(pole - u * pole.dot(u))
    x = (a * a - b * b + d * d) / (2 * d)
    return hip1 + u * x + pole * math.sqrt(max(a * a - x * x, 0.0)), foot1


def frames(path, up=(0, 1, 0)):
    """A frame at every point of a way: z along it, x carried along without twisting, starting toward `up`."""
    p = np.array(path, float)[:, :3]
    d = np.gradient(p, axis=0)
    out = []
    x = np.array(up, float)
    for i in range(len(p)):
        z = unit(d[i])
        x = x - z * x.dot(z)
        x = unit(x) if np.linalg.norm(x) > 1e-6 else unit(np.cross(z, (0.3, 0.5, 0.8)))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, p[i]
        out.append(m)
    return out


def ears(poly):
    """Cuts a simple polygon into triangles."""
    p = np.array(poly, float)
    x, y = p[:, 0], p[:, 1]
    turned = (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0
    idx = list(range(len(p)))[::-1] if turned else list(range(len(p)))
    out = []

    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if side(p[i], p[j], p[l]) <= 1e-12:
                continue
            if any(side(p[i], p[j], p[m]) >= -1e-12 and side(p[j], p[l], p[m]) >= -1e-12 and side(p[l], p[i], p[m]) >= -1e-12 for m in idx if m not in (i, j, l)):
                continue
            out.append((i, j, l))
            del idx[k]
            break
        else:
            del idx[0]
    out.append(tuple(idx))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The creature
# ---------------------------------------------------------------------------------------------------------------------
class Carry:
    """What carries a solid that moves by itself: its frame, the shapes that is pushed through, and the frame of the solid."""
    def __init__(self, at, shapes, there, lit=None):
        self.at, self.shapes, self.there, self.lit = at, shapes, there, lit

    def put(self, q):
        p = apply(self.at, q)
        for fn, m in reversed(self.shapes):
            p = fn(p) @ m[:3, :3].T + m[:3, 3]
        return p


def apply(m, p):
    return p @ m[:3, :3].T + m[:3, 3]


# What is thinner than this is shaded along its length, or it looks like a screw; what is wider is shaded around.
SLIM = 0.3


class Foe:
    def __init__(self):
        self.at = np.eye(4)
        self.home = "body"
        self.shapes = []
        self.pts, self.tris, self.rows = [], [], []
        self.locals, self.holds, self.flows, self.welds, self.grains, self.carry = [], [], [], [], [], None
        self.n = self.solids = 0
        self.kins, self.nth = {}, None
        self.objects, self.mats = {}, {}

    @contextlib.contextmanager
    def frame(self, *ms):
        back = self.at
        for m in ms:
            self.at = self.at @ m
        yield self
        self.at = back

    @contextlib.contextmanager
    def shaped(self, fn):
        """What is built inside is pushed through `fn`, which takes and gives points of the frame that is current now."""
        back, self.at = self.at, np.eye(4)
        self.shapes.append((fn, back))
        yield self
        self.shapes.pop()
        self.at = back

    @contextlib.contextmanager
    def turning(self, axis, deg, lit=None):
        """A wheel that turns by whole teeth or spokes. Its marks and its shade stay where they are while the shape turns, so that the
        next tooth looks like the one before. `lit` is a frame that takes it out of the shade to where the light is asked for. Does not go
        inside another `turning` or `passing`."""
        back = self.carry, self.at
        self.carry = Carry(self.at, list(self.shapes), None, lit)
        self.at = self.at @ turn(axis, deg)
        yield self
        self.carry, self.at = back

    @contextlib.contextmanager
    def spinning(self, axis, deg):
        """A wheel, a drum or a shuttle that turns as far as it likes. Its marks go round with it, but the light stays where it is: the
        side toward the sun is the bright one at every moment. Does not go inside another of these three."""
        back = self.carry, self.at
        self.carry = Carry(self.at, list(self.shapes), "round")
        self.at = self.at @ turn(axis, deg)
        yield self
        self.carry, self.at = back

    @contextlib.contextmanager
    def passing(self, *ms, lit=None):
        """Something that moves up one place in a row of its like: a card, a link, a figure. The light is that of where it is, and all of
        the row have the same marks if they are built alike. If the row itself bends, `lit` is a frame that says where this member would be
        if the row lay as it does at rest."""
        back = self.carry, self.at
        there = self.at
        for m in ms:
            there = there @ m
        self.carry = Carry(self.at, list(self.shapes), there, lit)
        self.at, self.nth = there, 0
        yield self
        self.carry, self.at = back
        self.nth = None

    @contextlib.contextmanager
    def named(self, name):
        """Solids of one name are one object: the brush and the pen treat them alike."""
        back, self.home = self.home, name
        yield self
        self.home = back

    def add(self, mat, pts, tris, smooth=False, part=None, flow=None, weld=None, grain=None):
        """`flow` holds for every point how far along the shape it is, how far around it, and how thick the shape is there: the pen follows
        them. `weld` gives points that are one with an earlier point. `grain` is the way the wood runs in something with flat sides."""
        loc = np.array(pts, float)
        n = len(loc)
        aux = np.vstack([loc, loc.mean(0), loc.mean(0) + (np.zeros(3) if grain is None else np.array(grain, float) * 0.01)])
        p, hold = self.through(aux)
        t = np.array(tris, int)
        if part is None:
            part = self.solids
            self.solids += 1
            # What the pen knows a solid by: in a row it is the place in the member, so that every member gets the same strokes.
            self.kins[part] = part if self.nth is None else 5000 + self.nth
            self.nth = None if self.nth is None else self.nth + 1
        o = self.objects.setdefault(self.home, len(self.objects))
        m = self.mats.setdefault(mat, len(self.mats))
        there = self.carry.there if self.carry is not None and isinstance(self.carry.there, np.ndarray) else np.eye(4)
        big = (abs(np.linalg.det(self.at[:3, :3])) / max(abs(np.linalg.det(there[:3, :3])), 1e-30)) ** (1 / 3)
        if flow is None:
            flow = np.full((n, 2), np.nan)
        else:
            along, around, thick = (np.broadcast_to(np.asarray(q, float), n) * big for q in flow)
            slim = thick < SLIM
            flow = np.stack([np.where(slim, around, along), np.where(slim, along, around)], 1)
        self.pts.append(p[:n])
        self.locals.append(loc)
        self.holds.append(hold)
        self.flows.append(flow)
        self.welds.append((np.arange(n) if weld is None else np.array(weld, int)) + self.n)
        self.grains.append((p[n:], len(t)))
        self.tris.append(t + self.n)
        self.rows.append(np.column_stack([np.tile([o, m], (len(t), 1)), np.broadcast_to(np.asarray(smooth, int), len(t)), np.full(len(t), part)]))
        self.n += n
        return part

    def through(self, p):
        """Points of the frame as points of the creature and, if something carries them, where that has them."""
        c, hold = self.carry, None
        p = p @ self.at[:3, :3].T + self.at[:3, 3]
        for k in range(len(self.shapes), -1, -1):
            if c is not None and len(c.shapes) == k:
                q = apply(np.linalg.inv(c.at), p)
                hold = (c, q, q if c.there is None or isinstance(c.there, str) else apply(np.linalg.inv(c.there), p))
            if k:
                fn, m = self.shapes[k - 1]
                p = fn(p) @ m[:3, :3].T + m[:3, 3]
        return p, hold

    # -- solids ------------------------------------------------------------------------------------------------------
    def block(self, mat, size, at=(0, 0, 0), bevel=0.0, taper=(1.0, 1.0), part=None):
        """A box around `at`. `taper` narrows its upper end along x and y."""
        s = np.array(size, float) / 2
        b = min(bevel, s.min() * 0.9)
        if b <= 0:
            c = np.array([[x, y, z] for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)], float) * s
            tri = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
        else:
            # Octagon in plan with cut edges above and below.
            def ring(inset, z):
                x, y = s[0] - inset, s[1] - inset
                k = b
                return [(x - k, -y, z), (x, -y + k, z), (x, y - k, z), (x - k, y, z), (-x + k, y, z), (-x, y - k, z), (-x, -y + k, z), (-x + k, -y, z)]
            r = [ring(b, -s[2]), ring(0, -s[2] + b), ring(0, s[2] - b), ring(b, s[2])]
            c = np.array([q for l in r for q in l], float)
            tri = []
            for l in range(3):
                for i in range(8):
                    a, e = l * 8 + i, l * 8 + (i + 1) % 8
                    tri += [(a, e, a + 8), (e, e + 8, a + 8)]
            tri += [(0, i + 1, i) for i in range(1, 7)] + [(24, 24 + i, 25 + i) for i in range(1, 7)]
        t = (c[:, 2] / s[2] + 1) / 2
        c = c * np.stack([1 + (taper[0] - 1) * t, 1 + (taper[1] - 1) * t, np.ones(len(c))], 1)
        return self.add(mat, c + np.array(at, float), tri, part=part, grain=np.eye(3)[int(np.argmax(s))])

    def beam(self, mat, a, b, w, d=None, up=(0, 0, 1), bevel=0.0, taper=1.0):
        """A squared timber from `a` to `b`, `d` deep toward `up` and `w` across."""
        a, b = np.array(a, float), np.array(b, float)
        n = np.linalg.norm(b - a)
        with self.frame(aim((a + b) / 2, b - a, up)):
            return self.block(mat, (d or w, w, n), bevel=bevel, taper=(taper, taper))

    def tube(self, mat, path, r, segs=20, smooth=True, flat=1.0, up=(0, 1, 0), caps=True, part=None):
        """A pipe along a way; `r` is one radius, one for every point, or a function of 0..1. `flat` squeezes it toward `up`."""
        p = np.array(path, float)
        n = len(p)
        if callable(r):
            r = [r(i / (n - 1)) for i in range(n)]
        r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r) if np.ndim(r) else np.full(n, float(r))
        a = np.arange(segs + 1) / segs * TAU
        k = segs + 1
        ring = np.stack([np.cos(a) * flat, np.sin(a), np.zeros(k)], 1)
        fr = frames(p, up)
        pts = np.vstack([(ring * max(r[i], 1e-4)) @ m[:3, :3].T + m[:3, 3] for i, m in enumerate(fr)])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))])
        mean = float(np.mean(r))
        along, around = np.repeat(far, k), np.tile(a, n) * mean
        weld = np.arange(n * k)
        weld[segs::k] -= segs
        tri = []
        for i in range(n - 1):
            for j in range(segs):
                q = i * k + j
                tri += [(q, q + 1, q + k), (q + 1, q + k + 1, q + k)]
        part = self.add(mat, pts, tri, smooth, part, (along, around, mean), weld)
        if caps:
            for i, w in ((0, -1), (n - 1, 1)):
                m = fr[i]
                self.add(mat, pts[i * k:i * k + segs], [(0, q + 1, q) if w < 0 else (0, q, q + 1) for q in range(1, segs - 1)], False, part)
        return part

    def lathe(self, mat, profile, segs=32, smooth=True, crease=38.0, arc=(0.0, 360.0), part=None):
        """Turned about z: `profile` is (radius, height) from the bottom up. Where it bends by more than `crease` there is an edge."""
        q = np.array(profile, float)
        full = abs(arc[1] - arc[0]) >= 359.9
        k = segs + 1
        a = np.radians(np.linspace(arc[0], arc[1], k))
        runs = [[q[0]]]
        for i in range(1, len(q)):
            runs[-1].append(q[i])
            if 0 < i < len(q) - 1:
                d, e = unit(np.append(q[i] - q[i - 1], 0)), unit(np.append(q[i + 1] - q[i], 0))
                if math.degrees(math.acos(max(-1.0, min(1.0, d.dot(e))))) > crease:
                    runs.append([q[i]])
        pts, tri, flow, n = [], [], [], 0
        for run in runs:
            run = np.array(run)
            far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))])
            mean = max(float(run[:, 0].mean()), 1e-3)
            # A disc is always shaded in rings.
            wide = 1e3 if np.ptp(run[:, 0]) > 2.5 * np.ptp(run[:, 1]) else mean
            for (rad, z), s in zip(run, far):
                pts.append(np.stack([np.cos(a) * max(rad, 1e-4), np.sin(a) * max(rad, 1e-4), np.full(k, z)], 1))
                flow.append(np.stack([np.full(k, s if wide < 1e3 else rad), (a - a[0]) * mean, np.full(k, wide)], 1))
            for i in range(len(run) - 1):
                for j in range(segs):
                    s = n + i * k + j
                    tri += [(s, s + 1, s + k), (s + 1, s + k + 1, s + k)]
            n += len(run) * k
        weld = np.arange(n)
        if full:
            weld[segs::k] -= segs
        return self.add(mat, np.vstack(pts), tri, smooth, part, np.vstack(flow).T, weld)

    def rod(self, mat, a, b, r, r2=None, segs=18, smooth=True):
        """A round bar from `a` to `b` with flat ends."""
        a, b = np.array(a, float), np.array(b, float)
        n = np.linalg.norm(b - a)
        with self.frame(aim(a, b - a)):
            return self.lathe(mat, [(0, 0), (r, 0), (r if r2 is None else r2, n), (0, n)], segs, smooth)

    def ball(self, mat, at, r, segs=28, m=None, part=None):
        """An egg; `r` is one radius or three."""
        r = np.full(3, float(r)) if np.ndim(r) == 0 else np.array(r, float)
        a = np.linspace(-math.pi / 2, math.pi / 2, segs // 2 + 1)
        with self.frame(move(*at), np.eye(4) if m is None else m, scale(*r)):
            return self.lathe(mat, [(math.cos(t), math.sin(t)) for t in a], segs, crease=170, part=part)

    def plate(self, mat, poly, t, at=0.0, smooth=False, part=None):
        """A flat piece cut out of sheet in the x-y plane of the frame, `t` thick around z = `at`."""
        p = np.array(poly, float)
        n = len(p)
        cut = ears(p)
        lo = np.column_stack([p, np.full(n, at - t / 2)])
        hi = np.column_stack([p, np.full(n, at + t / 2)])
        turned = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() < 0
        tri = [(a, c, b) for a, b, c in cut] + [(a + n, b + n, c + n) for a, b, c in cut]
        pts = np.vstack([lo, hi, lo, hi])
        for i in range(n):
            j = (i + 1) % n
            q = [(2 * n + i, 2 * n + j, 3 * n + i), (2 * n + j, 3 * n + j, 3 * n + i)]
            tri += [(a, c, b) for a, b, c in q] if turned else q
        return self.add(mat, pts, tri, smooth, part)

    def ribbon(self, mat, path, wide, t=0.03, side=(0, 1, 0), u=(-0.5, 0.5), span=(0.0, 1.0), smooth=True, lift=0.0):
        """Cloth or paper along a way, `side` pointing across it. `u` and `span` cut a piece out of it, for patterns laid `lift` above."""
        p = np.array(path, float)
        n = len(p)
        lo, hi = span[0] * (n - 1), span[1] * (n - 1)
        at = np.unique(np.concatenate([[lo, hi], np.arange(math.ceil(lo), math.floor(hi) + 1)]))
        d = np.gradient(p[:, :3], axis=0)
        wide = np.interp(at / (n - 1), np.linspace(0, 1, len(wide)), wide) if np.ndim(wide) else np.full(len(at), wide)
        c = np.stack([np.interp(at, np.arange(n), p[:, i]) for i in range(3)], 1)
        d = np.stack([np.interp(at, np.arange(n), d[:, i]) for i in range(3)], 1)
        sides = np.array(side, float)
        rows = []
        for i in range(len(at)):
            z = unit(d[i])
            s = sides if sides.ndim == 1 else np.array([np.interp(at[i], np.arange(n), sides[:, q]) for q in range(3)])
            s = unit(s - z * s.dot(z))
            up = np.cross(z, s)
            for q, h in ((u[0], lift - t / 2), (u[1], lift - t / 2), (u[1], lift + t / 2), (u[0], lift + t / 2)):
                rows.append(c[i] + s * q * wide[i] + up * h)
        # Each of the four sides has its own points, so that only the bend is round.
        k = len(at)
        r = np.array(rows).reshape(k, 4, 3)
        pts, tri, flow = [], [], []
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        for q in range(4):
            b = len(pts)
            for i in range(k):
                pts += [r[i, q], r[i, (q + 1) % 4]]
                flow += [(far[i], (q % 2) * wide[i]), (far[i], (1 - q % 2) * wide[i])]
            for i in range(k - 1):
                a = b + 2 * i
                tri += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
        b = len(pts)
        pts += list(r[0]) + list(r[-1])
        tri += [(b, b + 2, b + 1), (b, b + 3, b + 2), (b + 4, b + 5, b + 6), (b + 4, b + 6, b + 7)]
        flow += [(0.0, 0.0)] * 8
        return self.add(mat, pts, tri, smooth, flow=(*np.array(flow).T, 1.0))

    def gear(self, mat, r, t, teeth=16, spokes=5, hub=0.24, rim=0.24, tooth=0.16, bore=None, spoke=0.15, hubmat=None):
        """A cog wheel about z, in the frame. `rim`, `hub`, `spoke` and `tooth` are parts of `r`. Without spokes it is solid."""
        a0 = r * (1 - tooth)
        out = []
        for i in range(teeth):
            for k, q in ((-0.27, a0), (-0.15, r), (0.15, r), (0.27, a0)):
                a = (i + k) / teeth * TAU
                out.append((q * math.cos(a), q * math.sin(a)))
        part = self.solids
        if not spokes:
            self.plate(mat, out, t)
        else:
            self.annulus(mat, out, a0 - r * rim, t)
            for i in range(spokes):
                a = i / spokes * TAU + 0.2
                c, s = math.cos(a), math.sin(a)
                w0, w1 = r * spoke / 2, r * spoke / 2 * 0.72
                r0, r1 = r * hub * 0.8, a0 - r * rim * 0.8
                self.plate(mat, [(r0 * c + w0 * s, r0 * s - w0 * c), (r1 * c + w1 * s, r1 * s - w1 * c), (r1 * c - w1 * s, r1 * s + w1 * c), (r0 * c - w0 * s, r0 * s + w0 * c)], t * 0.62, part=part)
        self.lathe(hubmat or mat, [(0, -t * 0.8), (r * hub, -t * 0.8), (r * hub, t * 0.8), (r * hub * 0.5, t * 1.05), (0, t * 1.05)], 20)
        return part

    def annulus(self, mat, outer, inner, t, part=None):
        """A flat ring whose outer edge is any outline around the origin and whose inner edge is round."""
        p = np.array(outer, float)
        n = len(p)
        a = np.arctan2(p[:, 1], p[:, 0])
        q = np.stack([np.cos(a), np.sin(a)], 1) * inner
        lay = lambda c, z: np.column_stack([c, np.full(n, z)])
        h = t / 2
        pts = np.vstack([lay(p, h), lay(q, h), lay(p, -h), lay(q, -h), lay(p, h), lay(p, -h), lay(q, h), lay(q, -h)])
        tri = []
        for i in range(n):
            j = (i + 1) % n
            for b, w in ((0, 1), (2 * n, -1)):
                f = [(b + i, b + j, b + n + i), (b + j, b + n + j, b + n + i)]
                tri += [(x, z, y) for x, y, z in f] if w == 1 else f
            tri += [(4 * n + i, 5 * n + i, 4 * n + j), (4 * n + j, 5 * n + i, 5 * n + j)]
            tri += [(6 * n + i, 6 * n + j, 7 * n + i), (6 * n + j, 7 * n + j, 7 * n + i)]
        return self.add(mat, pts, tri, False, part)

    def ring(self, mat, r, tube, arc=(0.0, 360.0), segs=48, thin=12):
        """A hoop of round bar about z."""
        a = np.radians(np.linspace(arc[0], arc[1], segs + 1))
        return self.tube(mat, np.stack([np.cos(a) * r, np.sin(a) * r, a * 0], 1), tube, thin, up=(0, 0, 1), caps=abs(arc[1] - arc[0]) < 359)

    def rivets(self, mat, spots, r, way=(0, 0, 1)):
        for p in spots:
            with self.frame(aim(p, way)):
                self.lathe(mat, [(r, 0), (r * 0.8, r * 0.55), (0, r * 0.8)], 10, crease=80)

    # -- lettering ---------------------------------------------------------------------------------------------------
    def write_line(self, mat, text, high, weight=0.17, t=0.02, gap=0.24):
        """Letters in the x-y plane of the frame, from x = 0 on, as an object the brush writes in solid ink. Returns how long they are."""
        x = 0.0
        with self.named("print"):
            for ch in text:
                strokes, wide = LETTERS[ch]
                for line in strokes:
                    for a, b in zip(line, line[1:]):
                        a, b = v(x + a[0] * high, a[1] * high), v(x + b[0] * high, b[1] * high)
                        d = unit(np.append(b - a, 0))[:2] * weight * high / 2
                        s = v(-d[1], d[0])
                        self.plate(mat, [a - d - s, b + d - s, b + d + s, a - d + s], t)
                x += (wide + gap) * high
        return x - gap * high

    # -- the scene ---------------------------------------------------------------------------------------------------
    def mesh(self):
        return np.vstack(self.pts), np.vstack(self.tris), np.vstack(self.rows)

    def anchors(self, rest):
        """For every point, where the light finds it and where its marks are, in the pose `rest`; and for every triangle its grain, and
        whether it throws no shadow on the rest of the creature because it moves about by itself."""
        for i, (a, b) in enumerate(zip(self.pts, rest.pts)):
            assert len(a) == len(b) and len(self.tris[i]) == len(rest.tris[i]), f"add no. {i} has another number of points or triangles than at rest"
        assert len(self.pts) == len(rest.pts), f"{len(self.pts)} pieces, but {len(rest.pts)} at rest"
        lit, marks, grain, free, flow = [], [], [], [], []
        for i, (now, then, loc, hold) in enumerate(zip(self.pts, rest.pts, self.locals, self.holds)):
            (g, count), n, alone, way = rest.grains[i], len(now), hold is not None, rest.flows[i]
            if hold is not None:
                c = rest.holds[i][0]
                own = self.holds[i][0].lit
                l = c.put(hold[1] if own is None else apply(own, hold[2]))
                m = l if c.there is None else hold[2]
                g = l[n:] if c.there is None else hold[2][n:]
                if isinstance(c.there, str):
                    m, g = then, rest.grains[i][0]
                l, m = l[:n], m[:n]
            elif np.ptp(then, 0).max() < 0.2 * np.ptp(now, 0).max():
                # Steam that is not there yet at rest
                l, m, alone, way = now, loc, True, self.flows[i]
            else:
                l = m = then
            lit.append(l)
            marks.append(m)
            grain.append(np.tile(g[1] - g[0], (count, 1)))
            free.append(np.full(count, alone))
            flow.append(way)
        return np.vstack(lit), np.vstack(marks), np.vstack(grain), np.concatenate(free), np.vstack(flow)

    def nth_row(self, i):
        """Whether piece `i` belongs to a member of a row."""
        return self.holds[i] is not None and isinstance(self.holds[i][0].there, np.ndarray)

    def camera(self, yaw, raised, px, foot, room, zoom=None):
        """The view, for the pose it is asked of: turned toward the viewer by `yaw`, seen from `raised` degrees above, as large as the
        sheet allows (or `zoom` dots of 576 to a length of 1), with its lowest point `foot` dots above the lower edge."""
        one = px / 576
        p = apply(turn("z", yaw), self.mesh()[0])
        e = math.radians(raised)
        right, up, back = v(1, 0, 0), v(0, math.sin(e), math.cos(e)), v(0, -math.cos(e), math.sin(e))
        x, y = p @ right, p @ up
        left, top, end = (q * one for q in room)
        k = zoom * one if zoom else min((px - left - end) / (x.max() - x.min()), (px - foot * one - top) / (y.max() - y.min()))
        cx = (x.max() + x.min()) / 2 + (end - left) / 2 / k
        cy = y.min() + (px / 2 - foot * one) / k
        o = right * cx + up * cy + back * 60.0
        view = np.eye(4)
        for i, a in enumerate((right, up, back)):
            view[i, :3], view[i, 3] = a, -a.dot(o)
        half = px / 2 / k
        return view, np.array([[1 / half, 0, 0, 0], [0, 1 / half, 0, 0], [0, 0, -0.01, -1], [0, 0, 0, 1]], float)

    def write(self, folder, stuffs, yaw=30.0, raised=8.0, px=576, foot=8, room=(5, 5, 5), zoom=None, rest=None, lamps=(), hide=()):
        """Writes the scene. `rest` is the same creature in the pose it is painted in, which also sets the camera; `room` is what stays free
        around that pose to the left, above and to the right, in dots of a sheet of 576."""
        folder = pathlib.Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        rest = rest or self
        view, clip = rest.camera(yaw, raised, px, foot, room, zoom)
        about = turn("z", yaw)
        p, t, r = self.mesh()
        p = apply(about, p)
        lit, marks, grain, free, flow = self.anchors(rest)
        lit, marks, grain = apply(about, lit), apply(about, marks), grain @ about[:3, :3].T
        faces = np.zeros((len(t), 5), "<u4")
        faces[:, :3] = t
        faces[:, 3] = r[:, 0]
        faces[:, 4] = r[:, 1] + r[:, 2] * SMOOTH
        # How a round shape faces where the light finds it; a seam is no edge
        a, b, c = (lit[t[:, i]] for i in range(3))
        n = np.cross(b - a, c - a)
        weld = np.concatenate(self.welds)
        bend = np.zeros_like(lit)
        for i in range(3):
            np.add.at(bend, weld[t[:, i]], n)
        bend = bend[weld]
        bend /= np.maximum(np.linalg.norm(bend, axis=1), 1e-12)[:, None]
        grain /= np.maximum(np.linalg.norm(grain, axis=1), 1e-12)[:, None]
        # How large every solid is
        sizes = np.zeros((self.solids, 3))
        sizes[:, 2] = [self.kins.get(i, i) for i in range(self.solids)]
        rows = np.concatenate([np.full(len(q), self.nth_row(i)) for i, q in enumerate(self.pts)])
        own = np.where(rows[:, None], marks, lit)
        for part in range(self.solids):
            q = own[np.unique(t[r[:, 3] == part])]
            if len(q):
                q = q - q.mean(0)
                axes = np.linalg.eigh(q.T @ q)[1]
                e = np.sort(np.ptp(q @ axes, 0))[::-1]
                sizes[part, :2] = math.sqrt(e[0] * e[1]), e[1]
        now = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1)
        good = now > 1e-9
        with open(folder / "mesh.bin", "wb") as f:
            f.write(b"INK1" + np.array([len(p), good.sum()], "<u4").tobytes() + p.astype("<f4").tobytes() + faces[good].tobytes())
        (folder / "parts.bin").write_bytes(r[good, 3].astype("<u4").tobytes())
        points = np.hstack([lit, bend, marks, flow]).astype("<f4")
        (folder / "marks.bin").write_bytes(b"MRK1" + np.array([len(p), good.sum(), self.solids], "<u4").tobytes() + points.tobytes()
                                           + np.hstack([grain[good], free[good, None]]).astype("<f4").tobytes() + sizes.astype("<f4").tobytes())
        table(folder / "objects.tsv", "index name collection".split(), [(i, f"Foe_{n}", "foe_NoInk" if n in hide else "foe") for n, i in self.objects.items()])
        rows = []
        for name, i in self.mats.items():
            s = stuffs[name]
            c = [(q / 255) ** 2.2 for q in s["wash"]]
            rows.append((i, name, *c, *(c if s.get("glow") else (0, 0, 0)), 0.9, 0, 1))
        table(folder / "materials.tsv", "index name base_r base_g base_b emission_r emission_g emission_b roughness metallic alpha".split(), rows)
        table(folder / "lights.tsv", "type px py pz dx dy dz r g b energy size".split(), [("SUN", 0, 0, 0, 0.5, 0.6, -0.6, 1, 1, 1, 2.65, 0.08), *lamps])
        table(folder / "views.tsv", ["name", "projection", "width", "height", *(f"{q}_{i}{j}" for q in ("view", "clip") for i in range(4) for j in range(4))],
              [("foe", "ORTHO", px, px, *view.ravel(), *clip.ravel())])


def table(path, head, rows):
    path.write_text("\n".join("\t".join(str(c) if not isinstance(c, float) else f"{c:.9g}" for c in r) for r in [head, *rows]) + "\n")


def _arc(cx, cy, rx, ry, a, b, n=9):
    return [(cx + rx * math.cos(math.radians(t)), cy + ry * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]


# Strokes of the few letters and figures the machines wear, one high and as wide as the number says.
LETTERS = {
    "0": ([_arc(0.3, 0.5, 0.28, 0.5, 0, 360, 17)], 0.6),
    "1": ([[(0.08, 0.8), (0.28, 1), (0.28, 0)]], 0.4),
    "2": ([[*_arc(0.3, 0.72, 0.27, 0.28, 170, -40), (0.02, 0), (0.6, 0)]], 0.6),
    "3": ([[*_arc(0.27, 0.74, 0.26, 0.26, 150, -90), *_arc(0.27, 0.25, 0.3, 0.25, 90, -150)]], 0.58),
    "4": ([[(0.45, 0), (0.45, 1), (0, 0.3), (0.62, 0.3)]], 0.62),
    "5": ([[(0.52, 1), (0.08, 1), (0.05, 0.56), *_arc(0.26, 0.3, 0.3, 0.3, 110, -140)]], 0.58),
    "6": ([[(0.45, 1), *_arc(0.3, 0.3, 0.28, 0.3, 165, 525, 17)]], 0.6),
    "7": ([[(0, 1), (0.55, 1), (0.18, 0)]], 0.55),
    "8": ([_arc(0.29, 0.75, 0.23, 0.25, 0, 360, 15), _arc(0.29, 0.26, 0.29, 0.26, 0, 360, 15)], 0.58),
    "9": ([[*_arc(0.3, 0.7, 0.28, 0.3, -15, 345, 17), (0.15, 0)]], 0.6),
    "A": ([[(0, 0), (0.33, 1), (0.66, 0)], [(0.14, 0.34), (0.52, 0.34)]], 0.66),
    "E": ([[(0.5, 1), (0, 1), (0, 0), (0.5, 0)], [(0, 0.52), (0.42, 0.52)]], 0.5),
    "N": ([[(0, 0), (0, 1), (0.6, 0), (0.6, 1)]], 0.6),
    "O": ([_arc(0.38, 0.5, 0.38, 0.5, 0, 360, 19)], 0.76),
    "R": ([[(0, 0), (0, 1), *_arc(0.26, 0.75, 0.26, 0.25, 90, -90), (0, 0.5)], [(0.22, 0.5), (0.56, 0)]], 0.56),
    "T": ([[(0, 1), (0.64, 1)], [(0.32, 1), (0.32, 0)]], 0.64),
    "D": ([[(0, 0), (0, 1), (0.2, 1), *_arc(0.2, 0.5, 0.38, 0.5, 90, -90), (0, 0)]], 0.58),
    ".": ([[(0.05, 0.03), (0.09, 0.03)]], 0.14),
    " ": ([], 0.3),
}
