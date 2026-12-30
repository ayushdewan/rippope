"""A pocket of hops, as they stand in rows in every brewery, and what grew in the dark inside it. A pocket is a sack as tall as a man, trodden full
from above by somebody who stands in it; its four corners are tied off with a handful of hops in each, so that two men can lift it. The upper two
are his ears, out of the lower two come his legs. He is slit open for a grin, his teeth and his nose are the best of the harvest, and the bines have
gone on growing: they are his arms, the right one long enough for a whip with a leaf on the end that slaps like a hand.

The sack is one skin, `Sack`: rings from the lower seam to the upper one, round where he is full and flat where he is sewn. `drain` lets the hops
out of it, the lower ones first, until the cloth lies over the heap. Eyes, mouth, stencil and seam are put on it by `spot` and `put`, so they go
where the cloth goes. Whatever is put there is told in degrees around from the front, to the viewer's right, and 0..1 of the way up.
"""

from __future__ import annotations

import math

import numpy as np

from kit import LETTERS, TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from moth import bent
from steam import facing, wisp
from stevedore import STENCIL, loft
from still import play

VIEW = dict(yaw=34, raised=8)
SHEET = facing(**VIEW)
RIGHT, UP, NEAR = SHEET[:3, 0], SHEET[:3, 1], SHEET[:3, 2]
AHEAD = unit(v(NEAR[0], NEAR[1], 0))  # along the floor toward the viewer
NONE = 1e-4

HIGH = 2.95  # of the full sack
RINGS, AROUND = 44, 52
SEAM = 61.0  # where the side is sewn, and where it goes
STITCHES, CONES, WISPS = 11, 88, 6
LONG, SHORT = 2.55, 1.95  # the two arms
THIGH, SHIN = 0.72, 0.74

#         way up  half as wide  half as deep  how square  over the heap: height, half as wide, half as deep
SHAPE = ((0.00, 0.40, 0.30, 2.0, 0.00, 1.20, 0.85),
         (0.02, 0.72, 0.58, 2.2, 0.02, 1.40, 0.98),
         (0.07, 0.92, 0.80, 2.4, 0.06, 1.42, 1.00),
         (0.17, 1.02, 0.95, 2.4, 0.22, 1.34, 0.96),
         (0.32, 1.08, 1.00, 2.3, 0.50, 1.22, 0.88),
         (0.48, 1.03, 0.94, 2.3, 0.80, 1.12, 0.78),
         (0.62, 0.97, 0.86, 2.3, 1.05, 1.04, 0.68),
         (0.76, 0.93, 0.74, 2.3, 1.28, 0.97, 0.55),
         (0.87, 0.92, 0.52, 2.2, 1.43, 0.93, 0.38),
         (0.95, 0.93, 0.27, 2.1, 1.51, 0.91, 0.20),
         (1.00, 0.94, 0.05, 2.0, 1.55, 0.90, 0.05))

REST = dict(
    hips=(0.0, 0.0, 1.3),  # the middle of the lower seam
    turned=24.0,  # to the viewer
    twist=0.0,  # the upper end turned farther than the lower one
    lean=(2.0, 0.0),  # back, and to the viewer's right
    bend=(-3.0, 0.0),  # the same for the upper end alone
    squash=1.0,
    drain=0.0,
    dent=0.0,  # a blow in the belly
    ears=((58.0, -46.0), (62.0, -54.0)),  # the far one and the near one: how steep they stand, and how far the tips hang
    lids=(0.0, 0.1),  # 1 is shut, below 0 they are wide open
    brow=(0.0, 16.0),  # how high, how fierce
    gaze=(-10.0, 0.0),
    gape=0.55,
    grin=1.0,  # -1 is the opposite
    nose=(0.0, 0.0),  # it swings to the right, and up
    rip=0.0,  # how far the seam has gone
    # Arms: the way they point on the sheet at eight places along them, 0 to the right and 90 up; how much nearer the end is than the shoulder
    whip=(182.0, 184.0, 196.0, 262.0, 354.0, 440.0, 492.0, 476.0),
    whipnear=0.5,
    arm=(22.0, 2.0, -30.0, -72.0, -108.0, -130.0, -122.0, -100.0),
    armnear=0.55,
    palms=(0.0, 0.0),  # how far the leaves at the ends are bent on
    # Feet: right, near and up on the floor of the sheet, which way the toes point there (180 left, 270 to the viewer), and how far they are up
    far=(-0.62, -0.1, 0.0, 188.0, 0.0),
    near=(0.42, 0.28, 0.0, 214.0, 0.0),
    tuft=0.0,  # what grows on his head leans to the right
    heap=0.0,
    cones=((0.0, 0.0, 0.0, 0.0, 0.0),) * CONES,  # hops in the air or on the heap: where, how large, and how far turned
    wisps=((0.0, 0.0, 0.0, 0.0, 0.0),) * WISPS,  # the yellow dust of the hops: where, how large, and its age 0..1
)


def on_sheet(right, up, near=0.0):
    return RIGHT * right + UP * up + NEAR * near


def on_floor(right, near, up=0.0):
    return RIGHT * right + AHEAD * near + v(0, 0, up)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------------------------------------------------------------
# The sack
# ---------------------------------------------------------------------------------------------------------------------
class Sack:
    """Where the skin is in a pose. `put(a, t, lift)` are points on it, `spot(a, t)` a frame that stands on it."""

    def __init__(self, p):
        self.p = p
        t, wide, deep, square, low, wide1, deep1 = np.array(SHAPE).T
        s = np.linspace(0, 1, 161)
        # The lower part runs empty first and hangs there, thin; when it comes to the floor it spreads over the heap
        d = smooth(1.75 * p["drain"] - 0.75 * s)
        g = float(smooth((p["drain"] - 0.5) / 0.5))
        mix = lambda a, b, thin: np.interp(s, t, a) * (1 - (1 - thin) * d) * (1 - g) + np.interp(s, t, b) * g
        rise = (HIGH * (1 - 0.35 * d) * (1 - g) + np.gradient(np.interp(s, t, low), s) * g) * p["squash"]
        z = np.concatenate([[0], np.cumsum((rise[1:] + rise[:-1]) / 2)]) / 160
        fat = p["squash"] ** -0.6
        self.s, self.d, self.z = s, 0.45 * d * (1 - g) + g, z
        self.wide, self.deep, self.square = mix(wide, wide1, 0.86) * fat, mix(deep, deep1, 0.55) * fat, np.interp(s, t, square)
        # The way of the middle: it leans, and the upper end leans farther
        q = z / max(z[-1], 1e-6)
        back = np.radians(p["lean"][0] + p["bend"][0] * q)
        side = np.radians(p["lean"][1] + p["bend"][1] * q)
        step = np.gradient(z)
        self.x, self.y = np.cumsum(np.sin(back) * step), np.cumsum(-np.sin(side) * step)
        self.h = np.cumsum(np.cos(back) * np.cos(side) * step) - step[0]
        self.back, self.side = back, side
        self.at = move(*p["hips"]) @ turn("z", p["turned"])

    def put(self, a, t, lift=0.0):
        a, t = np.broadcast_arrays(np.asarray(a, float), np.asarray(t, float))
        q = self.bare(a, t)
        if np.any(np.asarray(lift) != 0):
            q = q + self.normal(a, t) * np.broadcast_to(lift, a.shape)[..., None]
        return q

    def normal(self, a, t):
        around = self.bare(a + 1.5, t) - self.bare(a - 1.5, t)
        up = self.bare(a, np.minimum(t + 0.012, 1.0)) - self.bare(a, np.maximum(t - 0.012, 0.0))
        n = np.cross(around, up)
        return n / np.maximum(np.linalg.norm(n, axis=-1), 1e-9)[..., None]

    def bare(self, a, t):
        of = lambda row: np.interp(t, self.s, row)
        w = np.radians(a)
        c, s = np.cos(w), np.sin(w)
        k = 2 / of(self.square)
        d = of(self.d)
        # Hops press through the linen; where it is empty it falls in folds
        lumps = 0.022 * np.sin(3 * w + 9 * t + 1.0) + 0.018 * np.sin(5 * w - 14 * t) + 0.014 * np.sin(8 * w + 23 * t + 2.0)
        lumps = lumps * np.clip((1 - t) / 0.15, 0, 1)
        folds = (0.10 * np.sin(9 * w + 2.2 * np.sin(2 * w)) + 0.045 * np.sin(17 * w + 1.0)) * np.clip((1 - t) / 0.6, 0, 1) ** 0.8
        # Tight at the ears, so that creases run from there
        crease = 0.03 * np.sin(26 * w) * np.exp(-((1 - t) / 0.09) ** 2) * np.abs(s) ** 2
        r = 1 + lumps * (1 - d) + folds * np.sin(np.pi * np.minimum(d, 1)) * 0.5 + folds * d + crease
        x = -of(self.deep) * np.sign(c) * np.abs(c) ** k * r
        y = -of(self.wide) * np.sign(s) * np.abs(s) ** k * r
        # The seam above hangs between the ears
        sag = 0.17 * (np.abs(y) / np.maximum(of(self.wide), 1e-6)) ** 2 * np.clip((t - 0.72) / 0.28, 0, 1) ** 1.5
        hit = self.p["dent"] * np.exp(-((t - 0.4) / 0.2) ** 2 - (a / 48) ** 2)
        x = x + 0.55 * hit
        turnby = np.radians(self.p["twist"] * t)
        x, y = x * np.cos(turnby) - y * np.sin(turnby), x * np.sin(turnby) + y * np.cos(turnby)
        back, side = of(self.back), of(self.side)
        out = np.stack([of(self.x) + x * np.cos(back) + sag * np.sin(back), of(self.y) + y * np.cos(side) - sag * np.sin(side),
                        of(self.h) - x * np.sin(back) + y * np.sin(side) + sag], -1)
        out = out @ self.at[:3, :3].T + self.at[:3, 3]
        # Cloth lies on the floor and not under it
        out[..., 2] = np.maximum(out[..., 2], 0.03 + 0.02 * np.sin(5 * w))
        return out

    def spot(self, a, t, level=0.0, lift=0.0):
        """z stands on the skin, y runs up along it, x to the viewer's right. `level` turns it to stand upright."""
        a, t = np.array(float(a)), np.array(float(t))
        n = self.normal(a, t)
        n = unit(n * v(1, 1, 1 - level))
        up = unit(v(0, 0, 1) - n * n[2]) if n[2] < 0.98 else unit(-v(n[0], n[1], 0))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(up, n), up, n, self.bare(a, t) + n * lift
        return m


def skin(f, sack):
    a = np.arange(AROUND) / AROUND * 360
    # Closer rings where it bends
    t = np.concatenate([[0, 0.01, 0.025, 0.045], np.linspace(0.07, 0.84, RINGS - 12), np.linspace(0.86, 1.0, 8)])
    rings = [sack.put(a, np.full(AROUND, q)) for q in t]
    loft(f, "linen", rings, ends=(True, True))


def across(f, mat, sack, at, way, long, thick, lift=0.02, size=1.0):
    """A stitch on the skin; `way` is 0 to the right and 90 up."""
    with f.frame(sack.spot(*at), turn("z", way), scale(max(size, NONE))):
        f.tube(mat, [(-long / 2, 0, -0.02), (-long * 0.3, 0, lift + thick * 0.7), (long * 0.3, 0, lift + thick * 0.7), (long / 2, 0, -0.02)], thick,
               7)


def patch(f, mat, sack, rows, lift):
    """What lies on the skin between two edges: `rows` are lines of (degrees, way up), the lowest first."""
    r = np.array(rows, float)
    n, k = r.shape[:2]
    pts = sack.put(r[..., 0], r[..., 1], lift).reshape(-1, 3)
    f.add(mat, pts, [q for i in range(n - 1) for j in range(k - 1) for w in (i * k + j,) for q in ((w, w + 1, w + k), (w + 1, w + k + 1, w + k))],
          True)


def seams(f, sack, p):
    """Sewn along the top, and down the side that is seen. Every stitch of that goes by itself."""
    y = np.linspace(-1, 1, 25)
    top = np.degrees(np.arcsin(np.clip(y, -0.999, 0.999)))
    # A hem stands up above the seam
    edge = sack.put(top, np.full(25, 1.0))
    out = unit(edge[12] - sack.put(0.0, 0.9)) * v(0.3, 0.3, 1)
    r = [edge - out * 0.05, edge + out * 0.11]
    side = sack.spot(0, 0.86, 1.0)[:3, 2] * 0.045
    loft(f, "linen2", [np.vstack([q + side, q[::-1] - side]) for q in r], ends=(False, True))
    for k in range(9):
        a = math.degrees(math.asin(-0.86 + 1.72 * k / 8))
        across(f, "twine", sack, (a, 0.965), 90 + (14 if k % 2 else -14), 0.24, 0.032)
    for k in range(STITCHES):
        t = 0.1 + 0.74 * k / (STITCHES - 1)
        gone = opened(p["rip"], t) > 0.12
        for s in (-1, 1):
            across(f, "twine", sack, (SEAM, t), 38 * s, 0.32, 0.03, size=0.0 if gone else 1.0)


def opened(rip, t):
    """How wide the seam stands open at `t`, 0..1; it goes in the middle first."""
    far = 0.05 + 0.33 * rip
    return min(rip * 1.4, 1.0) * max(1 - ((t - 0.36) / far) ** 2, 0.0) ** 0.6 if rip > 0 else 0.0


def ragged(n, seed, high):
    rng = np.random.default_rng(seed)
    return np.convolve(np.pad(rng.uniform(-1, 1, n), 1, "edge"), [0.25, 0.5, 0.25], "valid") * high


def tear(f, sack, p):
    """The seam that has gone, and the green in it."""
    n = 23
    t = np.linspace(0.36 - 0.05 - 0.33 * p["rip"], 0.36 + 0.05 + 0.33 * p["rip"], n)
    wide = np.array([opened(p["rip"], q) for q in t]) * (30 + 16 * p["drain"])
    a0, a1 = SEAM - wide * (1 + ragged(n, 4, 0.3)), SEAM + wide * 0.8 * (1 + ragged(n, 5, 0.3))
    cols = [np.stack([a0 + (a1 - a0) * q, t], 1) for q in np.linspace(0, 1, 5)]
    patch(f, "dark", sack, np.array(cols).transpose(1, 0, 2), 0.02)
    for a, s in ((a0, -1), (a1, 1)):
        f.tube("hem", sack.put(a, t, 0.03), [0.01, 0.05, 0.065, 0.05, 0.01] if p["rip"] > 0 else NONE, 7)
    # Hops that press out of it
    rng = np.random.default_rng(8)
    for k in range(12):
        q = 0.36 + (0.05 + 0.33 * p["rip"]) * (-0.72 + 1.44 * k / 11)
        w = opened(p["rip"], q)
        with f.frame(sack.spot(SEAM + 22 * w * (1 if k % 2 else -1) * rng.uniform(0.2, 0.7), q), scale(max(w, NONE)), turn("z", rng.uniform(0, 360)),
                     turn("x", 60)):
            small(f, 0.36, 0.13)


ROUND = [(0.27 + 0.27 * math.cos(q), 0.5 + 0.5 * math.sin(q)) for q in np.radians(np.linspace(-78, 78, 9))]
# Letters and figures as a stencil has them, held together by bridges that stay bare
SIGNS = {"H": (STENCIL["H"], 0.58), "O": ([ROUND, [(0.54 - x, y) for x, y in ROUND]], 0.54), "P": (STENCIL["R"][:3], 0.52),
         "E": ([[(0, 0), (0, 0.46)], [(0, 0.54), (0, 1)], [(0.1, 0.94), (0.46, 0.94)], [(0.1, 0.5), (0.4, 0.5)], [(0.1, 0.06), (0.46, 0.06)]], 0.46),
         "1": ([[(0.02, 0.8), (0.2, 1), (0.2, 0)]], 0.28), "8": (LETTERS["8"][0], 0.58), "4": (LETTERS["4"][0], 0.62)}


def stencil(f, sack):
    """What the brewery paints on its pockets."""
    each = 1 / 0.0178  # degrees to a length of 1 on the belly
    for text, high, x, t, pen in (("HOPE", 0.54, -37.0, 0.225, 0.054), ("1884", 0.27, -21.0, 0.1, 0.036)):
        for ch in text:
            lines, wide = SIGNS[ch]
            with f.named("print"):
                for line in lines:
                    p = np.array([a + (b - a) * w for a, b in zip(np.array(line[:-1], float),
                                                                  np.array(line[1:], float)) for w in (0, 0.5)] + [line[-1]], float) * high
                    d = np.gradient(p, axis=0)
                    d /= np.linalg.norm(d, axis=1)[:, None]
                    s = np.stack([-d[:, 1], d[:, 0]], 1) * pen
                    k = len(p)
                    q = np.vstack([p - s, p + s])
                    f.add("paint", sack.put(x + q[:, 0] * each, t + q[:, 1] / HIGH, 0.012),
                          [t_ for i in range(k - 1) for t_ in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))])
            x += (wide + 0.2) * high * each


# ---------------------------------------------------------------------------------------------------------------------
# What grows
# ---------------------------------------------------------------------------------------------------------------------
def hop(f, long, r, tiers=5, each=5):
    """A cone of the hop, hanging down from the origin: scales over scales."""
    f.lathe("hops2", [(0.1 * r, -long * 0.96), (0.42 * r, -long * 0.8), (0.72 * r, -long * 0.5), (0.7 * r, -long * 0.22), (0.3 * r, -0.02 * long),
                      (0.1 * r, 0)], 12)
    pts, tri = [], []
    for k in range(tiers):
        u = k / tiers
        wide = r * math.sin(math.pi * (0.2 + 0.68 * u) ** 0.86) ** 0.75
        top, deep = -long * (0.02 + 0.86 * u), long * 1.5 / tiers
        for j in range(each):
            a, h = (j + 0.5 * (k % 2)) / each * TAU, TAU / each * 0.56
            on = lambda b, w, z: (math.cos(b) * w, math.sin(b) * w, z)
            n = len(pts)
            pts += [on(a, wide * 0.6, top), on(a - h, wide * 0.9, top - deep * 0.42), on(a, wide * 1.12, top - deep * 0.45),
                    on(a + h, wide * 0.9, top - deep * 0.42),
                    on(a, wide * 0.86 if k < tiers - 1 else 0.1 * r, top - deep)]
            tri += [(n, n + 1, n + 2), (n, n + 2, n + 3), (n + 1, n + 4, n + 2), (n + 2, n + 4, n + 3)]
    f.add("hops", pts, tri, True)


def small(f, long, r):
    """A cone that is one of many."""
    row = [(0.08 * r, 0.0)]
    for k, w in enumerate((0.72, 1.0, 0.95, 0.66)):
        row += [(w * r, -long * (0.2 + 0.235 * k)), (w * r * 0.66, -long * (0.235 + 0.235 * k))]
    f.lathe("hops", [*row[:-1], (0.06 * r, -long)], 9, crease=50)


LOBES = ((90, 1.0), (32, 0.86), (-28, 0.5), (208, 0.5), (148, 0.86))


def leaf(f, size, mat="leaf", bow=0.0, veins=True):
    """A leaf of the hop, in the x-y plane from the origin up along y: lobes like fingers, with teeth. `bow` bends it toward -z."""
    mid = v(0, 0.3)
    out = []
    for k, (a, r) in enumerate(LOBES):
        w = math.radians(a)
        d, s = v(math.cos(w), math.sin(w)), v(-math.sin(w), math.cos(w)) * (0.25 if r > 0.6 else 0.17)
        out += [mid + d * r * q + s * e for q, e in ((0.62, 1.0), (0.7, 0.72), (0.85, 0.52), (1.0, 0.0), (0.85, -0.52), (0.7, -0.72), (0.62, -1.0))]
        # The bay before the next lobe, and the stalk
        b, q = ((61, 0.46), (2, 0.36), (270, 0.18), (178, 0.36), (119, 0.46))[k]
        out.append(mid + v(math.cos(math.radians(b)), math.sin(math.radians(b))) * q)
    poly = np.array(out) * size

    def bowed(q):
        q = np.array(q, float)
        q[:, 2] -= bow * size * (q[:, 1] / size) ** 2 * np.sign(q[:, 1]) + 0.22 * np.abs(q[:, 0]) ** 1.5 / size**0.5
        return q

    with f.shaped(bowed):
        f.plate(mat, poly, 0.03 * size + 0.012)
        if veins:
            pts, tri = [], []
            for a, r in LOBES:
                w = math.radians(a)
                d, s = v(math.cos(w), math.sin(w)), v(-math.sin(w), math.cos(w)) * 0.022
                for q0, q1 in ((0.0, 0.4), (0.4, 0.84)):
                    n = len(pts)
                    pts += [(*(mid + d * r * q0 - s * (1 - q0)) * size, 0.03), (*(mid + d * r * q1 - s * (1 - q1)) * size, 0.03),
                            (*(mid + d * r * q1 + s * (1 - q1)) * size, 0.03), (*(mid + d * r * q0 + s * (1 - q0)) * size, 0.03)]
                    tri += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
            f.add("vein", pts, tri)


def bine(f, way, r, turns=3.0):
    """Two strands that wind about each other, thinner toward the end."""
    n = 46
    path = curve(way, n)
    fr = frames(path, NEAR)
    t = np.linspace(0, 1, n)
    a = t * turns * TAU
    for mat, k in (("bine", 0.0), ("bine2", math.pi)):
        thick = np.interp(t, [0, 0.1, 0.8, 1], [1.0, 1.0, 0.8, 0.6]) * r * (1.0 if not k else 0.8)
        f.tube(mat, [m[:3, 3] + (m[:3, 0] * math.cos(w + k) + m[:3, 1] * math.sin(w + k)) * r * 0.72 for m, w in zip(fr, a)], thick, 9)
    return path


def beside(path, i, side, tilt=0.0, out=0.75):
    """A frame at a place of a bine for a leaf that grows to one side of it: y away from the bine, z to the viewer."""
    d = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
    z = unit(NEAR + UP * 0.25 - d * d.dot(NEAR + UP * 0.25) * 0.6)
    s = unit(np.cross(z, d)) * side
    y = unit(s * out + d * (1 - out))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = unit(np.cross(y, z)), y, unit(np.cross(np.cross(y, z), y)), path[i]
    return m @ turn("y", tilt)


def tendril(f, m, long, curl, r=0.03):
    """It starts straight, in the frame along y, and winds itself up."""
    n = 26
    t = np.linspace(0, 1, n)
    a = np.radians(curl) * t**2.2
    q = np.cumsum(np.stack([np.sin(a), np.cos(a), 0.12 * t], 1) * long / n, 0)
    with f.frame(m):
        f.tube("bine", np.vstack([[0, 0, 0], q]), [r, r * 0.9, r * 0.6], 7)


def limb(start, angles, long, near):
    """The way of an arm on the sheet from the shoulder on, which keeps its length whatever it does."""
    n = 61
    t = np.linspace(0, 1, n)
    k = np.linspace(0, 1, len(angles))
    a = np.array(angles, float)
    # Smooth through these directions
    m = np.gradient(a, k)
    i = np.minimum((t * (len(a) - 1)).astype(int), len(a) - 2)
    h = k[1]
    u = (t - k[i]) / h
    w = (2 * u**3 - 3 * u**2 + 1) * a[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (3 * u**2 - 2 * u**3) * a[i + 1] + (u**3 - u**2) * h * m[i + 1]
    w = np.radians(w)
    d = RIGHT * np.cos(w)[:, None] + UP * np.sin(w)[:, None]
    q = start + np.concatenate([[np.zeros(3)], np.cumsum(d[1:], 0) * long / (n - 1)]) + NEAR * (near * smooth(t))[:, None]
    q[:, 2] = np.maximum(q[:, 2], 0.09)
    return q


def palm(f, way, size, bow, flip):
    """The leaf at the end of an arm, spread like a hand."""
    d = unit(way[-1] - way[-5])
    z = unit(NEAR - d * d.dot(NEAR))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(d, z), d, z, way[-1] - d * 0.08
    with f.frame(m, turn("y", 24 * flip)):
        leaf(f, size, bow=bow)


def shoe(f, ankle, foot):
    """The end of a bine that has rolled itself up into the shoe of a goblin."""
    right, near, up, way, tip = foot
    w = math.radians(way)
    ahead = RIGHT * math.cos(w) - AHEAD * math.sin(w)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ahead, np.cross((0, 0, 1), ahead), (0, 0, 1), ankle
    with f.frame(m, turn("y", -tip)):
        f.tube("shoe", curve([(-0.2, 0, -0.03), (0.0, 0, 0.0), (0.24, 0, -0.03), (0.5, 0, -0.04), (0.72, 0, 0.04), (0.82, 0, 0.22), (0.74, 0, 0.38),
                              (0.6, 0, 0.36),
                              (0.58, 0, 0.26)], 30), [0.04, 0.15, 0.17, 0.155, 0.13, 0.1, 0.075, 0.055, 0.04, 0.015], 14)
        f.lathe("cuff", [(0.1, 0.1), (0.2, 0.1), (0.21, 0.15), (0.17, 0.2), (0.1, 0.2)], 16)


def leg(f, sack, p, side):
    a, foot = (-68, p["far"]) if side < 0 else (68, p["near"])
    hip = sack.put(float(a), 0.04, -0.12)
    ankle = on_floor(foot[0], foot[1], foot[2] + 0.17)
    out = unit(RIGHT * side * 0.8 + AHEAD * 0.35 + v(0, 0, 0.25))
    hip[2] = max(hip[2], 0.36)
    knee, ankle = bent(hip, ankle + v(0, 0, 0.05), THIGH, SHIN, out)
    knee[2] = max(knee[2], 0.12)
    ankle = ankle - v(0, 0, 0.05)
    ankle[2] = max(ankle[2], 0.17)
    path = bine(f, [hip, (hip + knee) / 2 + out * 0.05, knee, (knee + ankle) / 2 - out * 0.03, ankle + v(0, 0, 0.05)], 0.088, 2.5)
    with f.frame(beside(path, 25, side, 10)):
        leaf(f, 0.42, veins=False)
    # The corner that it grows out of is tied off
    m = aim(hip + (sack.put(float(a), 0.04) - hip) * 0.9, unit(knee - hip))
    with f.frame(m):
        f.lathe("linen", [(0.1, -0.24), (0.36, -0.2), (0.3, -0.02), (0.17, 0.12), (0.24, 0.24), (0.22, 0.28), (0.08, 0.27)], 18)
        f.lathe("twine", [(0.12, 0.06), (0.21, 0.06), (0.23, 0.1), (0.21, 0.15), (0.12, 0.15)], 16)
    shoe(f, ankle, foot)


def ear(f, sack, side, stand, hang):
    """An upper corner of the pocket, tied off with a handful of hops in it."""
    root = sack.put(90.0 * side, 0.985)
    out = unit((root - sack.put(-90.0 * side, 0.985)))
    up = unit(sack.put(0.0, 1.0) - sack.put(0.0, 0.8))
    up = unit(up - out * out.dot(up))
    n = 22
    t = np.linspace(0, 1, n)
    a = np.radians(stand + hang * t**1.4 * 1.6)
    d = out * np.cos(a)[:, None] + up * np.sin(a)[:, None]
    way = root - d[0] * 0.24 + np.concatenate([[np.zeros(3)], np.cumsum(d[1:], 0) * 1.42 / (n - 1)])
    way[:, 2] = np.maximum(way[:, 2], 0.12)
    front = unit(np.cross(out, up)) * side
    r = np.interp(t, [0, 0.12, 0.23, 0.29, 0.36, 0.5, 0.64, 0.8, 0.92, 1], [0.3, 0.25, 0.14, 0.12, 0.17, 0.25, 0.24, 0.15, 0.07, 0.012])
    f.tube("linen", way, r, 16, flat=0.55, up=front)
    fr = frames(way, front)
    i = 5
    with f.frame(fr[i] @ scale(0.62, 1, 1)):
        f.lathe("twine", [(0.1, -0.08), (0.165, -0.075), (0.18, -0.04), (0.16, 0.0), (0.18, 0.04), (0.165, 0.075), (0.1, 0.08)], 16)
    # The inside of the ear is a slit, and green
    inner = way[8:21] + front * (r[8:21] * 0.55 + 0.012)[:, None]
    f.ribbon("hops2", inner, np.interp(np.linspace(0, 1, 13), [0, 0.3, 0.6, 1], [0.03, 0.2, 0.17, 0.01]), 0.02, side=np.cross(front, d[8:21]))


# ---------------------------------------------------------------------------------------------------------------------
# The face
# ---------------------------------------------------------------------------------------------------------------------
def eyeball(f, r, gaze, lid, side, tilt=0.0):
    """It looks along z, y is up. `gaze` is to the right and up; `lid` is 0 wide open and 1 shut. The lids are half balls whose poles come over
    from above and from below."""
    f.ball("white", (0, 0, 0), r, 26)
    with f.frame(turn("y", gaze[0]), turn("x", -gaze[1])):
        for mat, w, lift in (("iris", 38, 0.008), ("hole", 21, 0.016)):
            q = np.radians(np.linspace(0, w, 6))
            f.lathe(mat, [(math.sin(x) * (r + lift), math.cos(x) * (r + lift)) for x in q[::-1]], 24, crease=80)
        with f.frame(turn("x", -13), turn("y", -13)):
            f.lathe("glint", [(0.05, r + 0.012), (0.045, r + 0.022), (0.004, r + 0.024)], 10, crease=80)
    cap = [(math.cos(q) * (r + 0.05), math.sin(q) * (r + 0.05)) for q in np.linspace(0, math.pi / 2, 9)]
    with f.frame(turn("z", -side * tilt), turn("x", -(118 - 70 * lid))):
        f.lathe("lid", [(r - 0.01, 0.0), *cap], 28, crease=60)
    with f.frame(turn("x", 128)):
        f.lathe("lid", [(r - 0.01, 0.0), *((x * 0.985, z * 0.985) for x, z in cap)], 28, crease=60)


def eye(f, sack, p, side):
    r = 0.33 if side > 0 else 0.29
    high, fierce = p["brow"]
    with f.frame(sack.spot(26 * side, 0.785, 0.55, -0.1)):
        eyeball(f, r, p["gaze"], p["lids"][0 if side < 0 else 1], side, 7)
        # The hole is hemmed
        with f.frame(move(0, 0, 0.1)):
            f.ring("twine", r + 0.05, 0.05, segs=30, thin=8)
        # A leaf for a brow
        with f.frame(move(side * 0.05, r + 0.1 + 0.16 * high, 0.2), turn("z", side * (90 + 4) + side * (fierce - 8)), move(0, -0.3, 0),
                     turn("y", -8 * side), scale(0.6, 1.2, 1)):
            leaf(f, 0.44, "brow", 0.12, veins=False)


def mouth(f, sack, p):
    n = 27
    u = np.linspace(-1, 1, n)
    g = p["gape"]
    line = 0.55 + p["grin"] * (0.085 * np.abs(u) ** 1.7 - 0.03)
    open_ = (0.012 + 0.085 * g) * np.maximum(1 - np.abs(u) ** 2.6, 0) ** 0.7
    a = 56 * u
    lower, upper = line - open_ * 1.15 + ragged(n, 1, 0.006), line + open_ * 0.85 + ragged(n, 2, 0.006)
    patch(f, "maw", sack, [np.stack([a, lower + (upper - lower) * q], 1) for q in np.linspace(0, 1, 6)], 0.018)
    # Teeth, and none like the next
    for row, edge, count, down in ((0, upper, 7, 1), (1, lower, 6, -1)):
        for k in range(count):
            x = (k + 0.5) / count * 1.6 - 0.8
            size = (0.75 + 0.35 * ((k * 3 + row) % 4) / 3) * (0.35 + 0.65 * min(g / 0.5, 1.4)) * (1 - 0.35 * abs(x))
            with f.frame(sack.spot(56 * x, float(np.interp(x, u, edge)), 0.0, 0.05), turn("z", (0 if down > 0 else 180) + 8 * math.sin(k * 2.3)),
                         turn("x", -84), scale(size)):
                small_tooth(f)
    for edge in (upper, lower):
        f.tube("hem", sack.put(a, edge, 0.03), [0.02, 0.05, 0.055, 0.05, 0.02], 8)
    # Two stitches that have held, one in either corner
    for x in (-0.93, 0.93):
        across(f, "twine", sack, (56 * x, float(np.interp(x, u, line))), 90 - 20 * np.sign(x), 0.3, 0.034, 0.05)


def small_tooth(f):
    small_ = [(0.06, 0.02), (0.1, -0.02), (0.108, -0.07), (0.075, -0.09), (0.09, -0.15), (0.055, -0.17), (0.06, -0.22), (0.012, -0.29)]
    f.lathe("tooth", small_, 9, crease=50)


def nose(f, sack, p):
    right, up = p["nose"]
    with f.frame(sack.spot(0, 0.7, 0.7, 0.0), turn("z", right), turn("x", 228 + up)):
        f.lathe("bine", [(0.03, 0.12), (0.07, 0.1), (0.06, -0.02), (0.03, -0.05)], 10)
        with f.frame(move(0, 0, 0.02)):
            hop(f, 0.86, 0.23)


def tuft(f, sack, p):
    """What has grown out of the seam on top."""
    m = sack.spot(0, 0.9, 1.0)
    m[:3, 3] = sack.put(0.0, 1.0) - m[:3, 2] * 0.03
    s = p["tuft"]
    with f.frame(m, turn("z", -s)):
        for a, size, back in ((34, 0.62, -0.06), (-30, 0.56, -0.1), (4, 0.6, 0.05)):
            with f.frame(move(-a * 0.004, -0.06, back), turn("z", a), turn("x", 14)):
                leaf(f, size, "leaf" if a > 0 else "leaf2", 0.25)
    tendril(f, m @ move(0.05, 0, 0.0) @ turn("z", -12 - 1.5 * s), 1.55, 640, 0.045)
    tendril(f, m @ move(-0.1, 0, 0.02) @ turn("z", 20 - 1.2 * s) @ scale(-1, 1, 1) @ np.diag([1, 1, -1, 1.0]), 0.95, 560, 0.038)


# ---------------------------------------------------------------------------------------------------------------------
# The heap
# ---------------------------------------------------------------------------------------------------------------------
MOUND = (0.62, -0.36, 1.2, 0.62, 0.74)  # right and near of its middle, half as wide, half as deep, high


def mound(f, size):
    right, near, wide, deep, high = MOUND
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 3] = RIGHT, -AHEAD, on_floor(right, near)
    rows, n = [], 34
    a = np.arange(n) / n * TAU
    for q in np.linspace(1, 0.06, 11):
        bump = 1 + 0.07 * np.sin(7 * a + 9 * q) + 0.07 * np.sin(12 * a - 14 * q)
        rows.append(np.stack([np.cos(a) * wide * q * bump, np.sin(a) * deep * q * bump, high * (1 - q * q) ** 0.9 * bump], 1))
    with f.frame(m, scale(max(0.3 + 0.7 * size if size > 0 else 0, NONE), None, max(size, NONE))):
        loft(f, "hops2", rows, ends=(False, True))


def places():
    """Where the hops come to lie: the outermost first, some rolled away over the floor, all on the side that is seen."""
    right, near, wide, deep, high = MOUND
    rng = np.random.default_rng(12)
    out = []
    for k in range(CONES):
        q = 1.24 - 1.18 * (k / (CONES - 1)) ** 0.85 + rng.uniform(-0.04, 0.04)
        a = math.radians(-90 + 125 * math.sin(k * 2.4) * min(1.0, 0.55 + q * 0.5))
        up = high * max(1 - q * q, 0) ** 0.9
        out.append((*on_floor(right + math.cos(a) * wide * q, near - math.sin(a) * deep * q, up + 0.12).tolist(), rng.uniform(1.05, 1.4),
                    rng.uniform(0, 360)))
    return out


PLACES = places()


def arm(f, sack, p, side, angles, long, near, t, size):
    """A bine out of the side of the sack at the height `t`, with a hand of the size `size`."""
    start = sack.put(88.0 * side, t, -0.1)
    way = limb(start, angles, long - size * 0.7, near)
    path = bine(f, way, 0.09 if side < 0 else 0.085, 5.0 if side < 0 else 3.5)
    with f.frame(aim(start, unit(way[6] - way[0]))):
        f.lathe("hem", [(0.1, 0.02), (0.22, 0.04), (0.25, 0.1), (0.21, 0.15), (0.1, 0.13)], 16)
    for k, (i, s, big) in enumerate(((13, 1, 0.4), (24, -1, 0.34), (34, 1, 0.3)) if side < 0 else ((16, 1, 0.36), (29, -1, 0.3))):
        with f.frame(beside(path, i, s, 12 * s)):
            leaf(f, big, "leaf2" if k % 2 else "leaf", 0.15, veins=False)
    tendril(f, beside(path, 19, -1, 0, 0.6), 0.75, 620, 0.032)
    palm(f, way, size, 0.1 + p["palms"][0 if side < 0 else 1], side)


def grounded(q):
    """What would be under the floor lies flat on it."""
    q = np.array(q, float)
    q[:, 2] = np.maximum(q[:, 2], 0.02 + 0.04 * np.tanh(q[:, 2]))
    return q


def goblin(**change):
    p = {**REST, **change}
    f = Foe()
    sack = Sack(p)
    # What stands behind comes first, so that nothing depends on it
    with f.shaped(grounded):
        for side in (-1, 1):
            leg(f, sack, p, side)
    skin(f, sack)
    for side, (stand, hang) in zip((-1, 1), p["ears"]):
        ear(f, sack, side, stand, hang)
    seams(f, sack, p)
    stencil(f, sack)
    tear(f, sack, p)
    mouth(f, sack, p)
    for side in (-1, 1):
        eye(f, sack, p, side)
    nose(f, sack, p)
    tuft(f, sack, p)
    with f.shaped(grounded):
        arm(f, sack, p, -1, p["whip"], LONG, p["whipnear"], 0.66, 0.78)
        arm(f, sack, p, 1, p["arm"], SHORT, p["armnear"], 0.62, 0.62)
    mound(f, p["heap"])
    for i, (x, y, z, size, a) in enumerate(p["cones"]):
        # Lit as if they hung above him, or they turn dark in his shade
        m = move(x, y, z) @ turn("z", a) @ turn("x", 80 + 20 * math.sin(i)) @ scale(max(size, NONE)) @ move(0, 0, 0.2)
        with f.passing(m, lit=move(0, 0, 60) @ m):
            small(f, 0.4, 0.15)
    for i, (x, y, z, size, age) in enumerate(p["wisps"]):
        wisp(f, SHEET, (x, y, z), size, age, seed=i + 3)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def moved(row, *by):
    return tuple(a + b for a, b in zip(row, by))


def idle(i):
    """He treads himself full, one foot and then the other, and beckons."""
    w = i / 24 * TAU
    # He does not lift himself far: half of what a wave gives, counted from where it begins
    half = lambda wave: wave(0.0) + (wave(w) - wave(0.0)) * 0.5
    s, late = half(math.sin), half(lambda q: math.sin(q - 0.8))
    press, after = half(lambda q: math.cos(2 * q)), half(lambda q: math.cos(2 * q - 0.9))
    x, y, z = REST["hips"]
    side = on_floor(0.07 * s, 0)
    far, near = REST["far"], REST["near"]
    return dict(
        hips=(x + side[0], y + side[1], z - 0.055 * press), lean=(REST["lean"][0], -2.6 * s), bend=(REST["bend"][0] + 1.2 * after, 3.0 * late),
        squash=1.0 - 0.03 * press,
        far=(far[0], far[1], 0.34 * max(s, 0.0), far[3], 20 * max(s, 0.0)), near=(near[0], near[1], 0.34 * max(-s, 0.0), near[3], 20 * max(-s, 0.0)),
        ears=((58.0 + 3 * after, -46.0 - 9 * after), (62.0 + 3 * after, -54.0 - 9 * after)),
        whip=moved(REST["whip"], *(k * late for k in (2.0, 2.0, 3.0, 4.0, 2.0, -4.0, -12.0, -22.0))),
        palms=(0.16 * math.sin(2 * w - 1.6), 0.05 * after),
        arm=moved(REST["arm"], *(k * after for k in (2.0, 2.0, 3.0, 3.0, 2.0, 0.0, -2.0, -4.0))),
        nose=(7.0 * late, 3.0 * after), tuft=5.0 * late, gape=0.55 + 0.05 * after,
        lids=tuple(q + {15: 0.55, 16: 0.95, 17: 0.5}.get(i, 0.0) * (1 - q) for q in REST["lids"]),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def shifted(right, near, up):
    return tuple((v(*START["hips"]) + on_floor(right, near, up)).tolist())


def spray(i, start, life, n, centre, angles, far, first=0, size=1.0):
    """Hops that a blow drives out, in the places `first` and on of the row."""
    out = {}
    for k in range(n):
        t = (i - start - 0.25 * (k % 3)) / life
        if 0 < t < 1:
            a = math.radians(angles[0] + (angles[1] - angles[0]) * ((k * 5) % n + 0.5) / n)
            go = far * (0.65 + 0.35 * ((k * 3) % 4) / 3) * (1 - (1 - t) ** 1.7)
            at = on_sheet(centre[0] + math.cos(a) * go, centre[1] + math.sin(a) * go - 1.9 * t * t, centre[2])
            out[first + k] = (*at.tolist(), size * (0.8 + 0.3 * (k % 3) / 2) * min(4 * (1 - t), 1.0), 50.0 * k + 420 * t)
    return out


def flying(some):
    return tuple(some.get(k, (0.0,) * 5) for k in range(CONES))


def puffs(i, table):
    """Dust: (right, up, near), how large, when it starts and how long it lasts."""
    out = [(*on_sheet(*at).tolist(), size, (i - start) / life) if 0 < i - start < life else (0.0,) * 5 for at, size, start, life in table]
    return tuple(out + [(0.0,) * 5] * (WISPS - len(out)))


def hit(i):
    """The blow goes into the linen up to the elbow, and hops come out where he grins."""
    far = START["far"]
    struck = dict(hips=shifted(0.14, 0, -0.1), lean=(9.0, 2.0), bend=(-22.0, 0.0), squash=0.93, dent=0.6, lids=(1.0, 0.9), brow=(-0.4, 26.0),
                  gape=1.25, ears=((78.0, 30.0), (30.0, 30.0)), nose=(-30.0, 34.0), tuft=-26.0, far=(far[0] + 0.02, far[1], 0.2, far[3], 24.0),
                  whip=(150.0, 160.0, 182.0, 226.0, 280.0, 330.0, 360.0, 380.0), arm=(74.0, 64.0, 44.0, 10.0, -36.0, -70.0, -90.0, -100.0),
                  palms=(-0.2, -0.3))
    reel = {**struck, "hips": shifted(0.17, 0, -0.03), "lean": (8.0, 3.0), "bend": (3.0, 2.0), "squash": 1.0, "dent": 0.3, "gape": 0.9,
            "nose": (24.0, 8.0), "ears": ((70.0, -70.0), (74.0, -80.0)), "lids": (0.9, 0.6)}
    back = dict(hips=shifted(-0.05, 0, 0.03), lean=(-3.0, -1.0), bend=(-8.0, -2.0), squash=1.04, dent=-0.15, lids=(0.0, 0.0), brow=(0.4, 24.0),
                gape=0.4, nose=(-12.0, -4.0), tuft=12.0)
    pose = act(i, [(0, {}), (1, struck), (3, reel), (5, back), (7, {})])
    pose["cones"] = flying(spray(i, 0.6, 5.2, 7, (-0.75, 2.75, 1.4), (100, 205), 1.7))
    pose["wisps"] = puffs(i, (((-1.0, 2.9, 1.7), 0.5, 0.5, 4.6), ((-1.35, 2.3, 1.7), 0.4, 1.0, 4.8), ((0.9, 2.6, 1.5), 0.36, 0.7, 4.4)))
    return pose


def strike(i):
    """The bine goes up behind his ears, uncoiled, and comes down over them with the flat of the leaf."""
    far, near = START["far"], START["near"]
    coil = dict(hips=shifted(0.08, 0, -0.42), lean=(6.0, 1.0), bend=(4.0, 2.0), twist=16.0, squash=0.92, lids=(0.25, 0.3), brow=(-0.2, 28.0),
                gape=0.25, whip=(158.0, 146.0, 140.0, 150.0, 182.0, 218.0, 246.0, 248.0), whipnear=0.0,
                arm=(30.0, 16.0, -4.0, -40.0, -84.0, -130.0, -160.0, -170.0), ears=((50.0, -70.0), (52.0, -76.0)), nose=(8.0, 0.0), tuft=-8.0)
    high = {**coil, "hips": shifted(0.12, 0, -0.4), "lean": (9.0, 1.0), "bend": (7.0, 2.0), "twist": 24.0, "squash": 0.97, "gape": 0.7,
            "lids": (0.0, 0.1), "whip": (104.0, 97.0, 91.0, 84.0, 68.0, 40.0, 10.0, -8.0), "whipnear": -0.5, "tuft": -14.0}
    over = {**coil, "hips": shifted(0.1, 0, -0.46), "lean": (7.0, 1.0), "twist": 20.0, "gape": 0.45, "lids": (0.1, 0.2), "whipnear": -0.5,
            "whip": (136.0, 118.0, 104.0, 98.0, 88.0, 62.0, 24.0, 4.0)}
    swing = dict(hips=shifted(0.12, 0, -0.04), lean=(-4.0, -2.0), bend=(-6.0, -4.0), twist=-4.0, squash=1.03, lids=(0.0, 0.0), brow=(0.3, 30.0),
                 gape=1.1,
                 whip=(166.0, 158.0, 146.0, 126.0, 100.0, 72.0, 46.0, 26.0), whipnear=0.1, arm=(50.0, 40.0, 20.0, -10.0, -50.0, -80.0, -90.0, -90.0),
                 far=(far[0] - 0.24, far[1], 0.24, far[3], 20.0), near=near, ears=((74.0, -20.0), (54.0, -20.0)), nose=(-20.0, 16.0), tuft=16.0)
    slap = {**swing, "hips": shifted(0.36, 0.05, -0.16), "lean": (-11.0, -3.0), "bend": (-12.0, -4.0), "twist": -16.0, "squash": 0.97, "gape": 1.25,
            "whip": (92.0, 114.0, 146.0, 184.0, 214.0, 232.0, 236.0, 228.0), "whipnear": 0.7, "far": (far[0] - 0.42, far[1], 0.0, far[3], 0.0),
            "near": (near[0], near[1], 0.0, near[3], -10.0), "ears": ((92.0, 10.0), (36.0, 10.0)), "nose": (-26.0, 24.0), "tuft": 24.0,
            "palms": (0.25, -0.2)}
    after = {**slap, "whip": (140.0, 166.0, 196.0, 220.0, 238.0, 252.0, 264.0, 274.0), "ears": ((70.0, -60.0), (70.0, -60.0)), "nose": (12.0, 4.0),
             "gape": 1.0}
    drag = dict(hips=shifted(-0.04, 0, -0.06), lean=(-5.0, -1.0), bend=(-6.0, -1.0), twist=-4.0, gape=0.8, brow=(0.3, 14.0), lids=(0.2, 0.3),
                whip=(186.0, 200.0, 222.0, 254.0, 294.0, 332.0, 356.0, 366.0), whipnear=0.6, far=(far[0] - 0.26, far[1], 0.16, far[3], 14.0))
    curl = dict(hips=shifted(0.03, 0, 0.02), lean=(3.0, 0.0), whip=(178.0, 184.0, 200.0, 262.0, 346.0, 424.0, 470.0, 470.0), gape=0.7)
    pose = act(i, [(0, {}), (3, coil), (4, over), (5, high), (6, swing), (7, slap), (8, after), (10, drag), (12, curl), (13, {})])
    pose["cones"] = flying(spray(i, 6.7, 5.0, 8, (-1.95, 2.75, 1.0), (-20, 160), 1.15))
    pose["wisps"] = puffs(i, (((-2.0, 3.2, 1.0), 0.5, 6.6, 4.8), ((-1.85, 2.4, 1.1), 0.44, 7.0, 5.0), ((-1.7, 3.6, 0.8), 0.34, 7.3, 4.4)))
    return pose


def pour(i):
    """The hops out of the seam: each falls to its own place, and the heap grows under them."""
    out = {}
    for k in range(CONES):
        q = k / (CONES - 1)
        late, life, hop_ = (9.4, 4.4, 1.5) if k == CONES - 1 else (3.0 + 7.2 * q**0.85, 3.2, 0.4 + 0.5 * ((k * 7) % 5) / 4)
        t = (i - late) / life
        if t <= 0:
            continue
        t = min(t, 1.0)
        x, y, z, size, a = PLACES[k]
        start = on_floor(0.55 + 0.35 * q + 0.12 * math.sin(k * 2.0), 0.85 - 0.3 * q, 2.35 - 1.95 * q**0.8)
        way = start + (v(x, y, z) - start) * (1 - (1 - t) ** 1.3)
        way[2] = start[2] + (z - start[2]) * t**1.8 + hop_ * 4 * t * (1 - t) * (0.5 + 0.5 * (1 - q))
        out[k] = (*way.tolist(), size * min(t * 5, 1.0), a + 380 * (1 - t))
    return flying(out)


def fall(i):
    """A stitch goes, and he looks down at it. Then all of them go: his whole harvest runs out over his feet, and what is left of him is a cloth
    to cover it."""
    far, near = START["far"], START["near"]
    hark = dict(lean=(3.0, 0.0), lids=(-0.45, -0.45), brow=(1.3, -14.0), gaze=(20.0, -24.0), gape=0.2, grin=0.1, rip=0.12,
                ears=((74.0, -30.0), (78.0, -30.0)), whip=(150.0, 146.0, 150.0, 170.0, 200.0, 236.0, 262.0, 270.0),
                arm=(40.0, 40.0, 30.0, 0.0, -50.0, -100.0, -140.0, -160.0))
    hold = {**hark, "hips": shifted(0.05, 0, -0.1), "squash": 0.97, "lean": (-4.0, 3.0), "bend": (-14.0, 4.0), "rip": 0.45, "gape": 0.9, "grin": -0.8,
            "arm": (4.0, -20.0, -60.0, -110.0, -160.0, -196.0, -200.0, -196.0), "armnear": 0.8,
            "whip": (206.0, 240.0, 290.0, 330.0, 352.0, 366.0, 370.0, 366.0), "whipnear": 1.7}
    gush = {**hold, "hips": shifted(0.02, 0, -0.3), "rip": 1.0, "drain": 0.38, "lean": (6.0, -4.0), "bend": (8.0, -6.0), "gape": 1.2,
            "gaze": (0.0, -10.0),
            "arm": (76.0, 90.0, 98.0, 90.0, 66.0, 34.0, 4.0, -14.0), "whip": (126.0, 108.0, 94.0, 94.0, 114.0, 152.0, 192.0, 216.0), "whipnear": 0.6,
            "ears": ((60.0, -60.0), (66.0, -60.0)), "far": (far[0] - 0.12, far[1], 0.0, far[3], 0.0)}
    sink = {**gush, "hips": shifted(-0.04, -0.5, -0.8), "drain": 0.74, "lean": (-3.0, 5.0), "bend": (-10.0, 12.0), "gape": 0.8, "lids": (0.3, 0.4),
            "brow": (0.9, -24.0), "armnear": 0.2, "arm": (30.0, 10.0, -14.0, -46.0, -78.0, -94.0, -92.0, -80.0),
            "whip": (156.0, 158.0, 172.0, 202.0, 238.0, 262.0, 268.0, 256.0),
            "ears": ((20.0, -90.0), (24.0, -90.0)), "far": (far[0] - 0.35, far[1] - 0.1, 0.05, 186.0, 40.0),
            "near": (near[0] + 0.7, near[1] - 0.3, 0.05, 330.0, 40.0), "tuft": -20.0}
    down = {**sink, "hips": shifted(-0.04, -1.0, 0.02 - START["hips"][2]), "drain": 1.0, "lean": (0.0, 0.0), "bend": (0.0, 6.0), "gape": 0.35,
            "grin": -1.0, "lids": (0.7, 1.0), "nose": (0.0, -30.0), "ears": ((-24.0, -50.0), (-20.0, -60.0)), "tuft": 46.0,
            "whip": (208.0, 234.0, 260.0, 272.0, 256.0, 220.0, 194.0, 184.0), "whipnear": 0.3,
            "arm": (-30.0, -54.0, -74.0, -84.0, -76.0, -50.0, -24.0, -14.0), "armnear": 0.1,
            "far": (-1.25, -0.25, 0.02, 200.0, 74.0), "near": (1.55, -0.6, 0.02, 330.0, 74.0)}
    last = {**down, "gape": 0.2, "lids": (1.0, 1.0), "tuft": 56.0}
    pose = act(i, [(0, {}), (1, hark), (3, hold), (5, gush), (8, sink), (12, down), (15, last)])
    pose["heap"] = float(smooth((i - 3.6) / 8.0))
    pose["cones"] = pour(i)
    pose["wisps"] = puffs(i, (((0.9, 2.4, 1.6), 0.45, 2.8, 4.6), ((0.5, 1.5, 1.8), 0.55, 4.0, 5.0), ((1.4, 1.1, 1.6), 0.5, 5.6, 5.0),
                              ((-1.2, 0.8, 1.6), 0.5, 8.6, 5.2), ((1.6, 0.9, 1.5), 0.5, 9.4, 5.4)))
    return pose


FOES = {
    "hop": dict(
        make=goblin, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(64, 42, 74), **VIEW,
        stuffs={
            "linen": stuff((252, 234, 196), (96, 62, 30), 1.0, 0.42),
            "linen2": stuff((234, 206, 154), (96, 62, 30), 1.0, 0.4),
            "lid": stuff((222, 184, 124), (96, 62, 30), 1.0, 0.35),
            "hem": stuff((255, 238, 198), (96, 62, 30), 0.8, 0.1, 0.8),
            "twine": stuff((196, 112, 62), (78, 32, 12), 1.0, 0.2, 0.8),
            "paint": stuff((46, 44, 56), (16, 14, 22), 1.0, 0.0, 0.5),
            "hops": stuff((206, 222, 96), (62, 84, 16), 1.0, 0.18, 0.85),
            "hops2": stuff((140, 170, 62), (44, 66, 14), 1.0, 0.35, 0.8),
            "tooth": stuff((238, 240, 158), (74, 92, 26), 0.9, 0.05, 0.8),
            "dark": stuff((64, 88, 40), (20, 34, 12), 1.0, 0.5, 0.8),
            "maw": stuff((44, 48, 36), (14, 18, 12), 1.0, 0.5, 0.8),
            "leaf": stuff((112, 172, 84), (18, 58, 28), 1.0, 0.3),
            "leaf2": stuff((78, 138, 74), (14, 46, 26), 1.0, 0.35),
            "brow": stuff((150, 200, 88), (24, 62, 24), 1.0, 0.08),
            "vein": stuff((196, 226, 140), (40, 80, 36), 1.0, 0.0, 0.4),
            "bine": stuff((160, 190, 88), (44, 66, 18), 1.0, 0.35),
            "bine2": stuff((192, 124, 76), (76, 34, 16), 1.0, 0.35),
            "shoe": stuff((186, 92, 60), (72, 22, 12), 1.0, 0.45),
            "cuff": stuff((160, 190, 88), (44, 66, 18), 1.0, 0.2),
            "white": stuff((255, 252, 236), (70, 50, 50), 0.6, 0.06),
            "iris": stuff((250, 176, 40), (120, 60, 6), 1.0, 0.0, 0.7, True),
            "glint": stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
            "vapour": stuff((250, 226, 110), (120, 92, 10), 0.95, 0.0, 0.0),
            "vapour2": stuff((214, 184, 66), (120, 92, 10), 1.0, 0.0, 0.0),
        },
    ),
}
