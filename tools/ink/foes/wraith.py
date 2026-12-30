"""The Dye Copper, awake: a washerwoman made of the wet cloth itself, bent over her pan and stirring it. The hood is a fold with nothing in it but
two small lights, and the arms are lengths of cloth wrung round the dyer's stick. When she strikes she goes into the pan and comes out of it as a
wave with five wet ends.

There is one body of cloth. `body` is its way from the hem to the mouth of the hood, with how wide and how thick it is at each of nine places, and
woman and wave are two sets of these numbers. Folds are fixed to the cloth, so they go where it goes. Colors are only in the stuffs at the end.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import SLIM, TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play

NONE = 1e-4
VIEW = dict(yaw=30, raised=10)
SHEET = facing(**VIEW)
PAN = v(-0.45, 0.0, 0.0)  # where the copper stands
RIM, LEVEL = 1.34, 1.2  # how high its edge is, and the dye in it
STEP = 9  # rings of cloth between one place of the body and the next

# x, y, z, half the width, half the thickness, and how far the edges of the cloth are bent forward
WOMAN = (
    (1.7, 0.0, 0.03, 1.42, 1.34, 0.0),
    (1.76, 0.0, 0.75, 1.0, 0.94, 0.0),
    (1.84, 0.0, 1.65, 0.86, 0.8, 0.0),
    (1.76, 0.0, 2.45, 0.72, 0.64, 0.0),
    (1.4, 0.0, 3.25, 0.88, 0.74, 0.0),
    (0.72, 0.0, 3.74, 0.82, 0.62, 0.0),
    (0.12, -0.04, 3.82, 0.44, 0.42, 0.0),
    (-0.22, -0.12, 3.8, 0.54, 0.56, 0.0),
    (-0.7, -0.36, 3.62, 0.45, 0.5, 0.0),
)
WAVE = (
    (-0.4, 0.0, 0.8, 0.85, 0.8, 0.0),
    (0.1, 0.0, 1.55, 0.75, 0.6, 0.0),
    (0.66, 0.0, 2.45, 0.86, 0.5, 0.1),
    (0.84, 0.0, 3.4, 1.02, 0.44, 0.2),
    (0.46, 0.0, 4.35, 1.16, 0.42, 0.26),
    (-0.36, 0.0, 4.9, 1.2, 0.42, 0.26),
    (-1.15, 0.0, 4.75, 1.0, 0.4, 0.15),
    (-1.7, -0.1, 4.35, 0.66, 0.46, 0.0),
    (-2.2, -0.3, 3.95, 0.48, 0.46, 0.0),
)

REST = dict(
    body=WOMAN,
    flare=1.0,  # how far the mouth of the hood stands open
    grip=(1.0, 1.0),  # near and far arm: 1 wound round the stick, 0 free
    # Where the arms go when they are free, and the three ends of the shawl: five places each, counted from where they are sewn on
    near=((0, 0, 0), (-0.1, -0.35, -0.6), (-0.2, -0.45, -1.2), (-0.3, -0.4, -1.8), (-0.3, -0.3, -2.3)),
    far=((0, 0, 0), (-0.1, 0.35, -0.6), (-0.2, 0.45, -1.2), (-0.3, 0.4, -1.8), (-0.3, 0.3, -2.3)),
    tails=(
        ((0, 0, 0), (0.12, -0.16, -0.3), (0.2, -0.24, -0.75), (0.2, -0.26, -1.2), (0.16, -0.24, -1.6)),
        ((0, 0, 0), (0.26, 0.0, -0.3), (0.36, 0.0, -0.85), (0.36, 0.0, -1.45), (0.3, 0.0, -1.95)),
        ((0, 0, 0), (0.12, 0.16, -0.3), (0.2, 0.24, -0.7), (0.2, 0.26, -1.15), (0.16, 0.24, -1.5)),
    ),
    stick=((-0.4, -0.12, 0.72), (-2.12, -0.5, 4.75)),  # its foot in the dye and its upper end
    holds=(0.52, 0.36),  # where on it the hands are
    dye=(0.0, 0.0, 0.0),  # how it slops, to -x and to -y, and how far it swells up in the middle
    whirl=0.0,
    lit=1.0,
    soul=0.0,  # 0..1: the lights leave the hood
    splash=((0, 0, 0, 0, 0), (0, 0, 0, 0, 0)),  # two bursts of drops: where, 0..1 of their way, how hard
    spill=0.0,  # 0..1: a tongue of dye that has gone over the edge
    live=0.0,  # above 0 the light is that of the pose, not that of the rest
    steam=(),
    fire=1.0,
)


def spline(pts, step):
    """A smooth way through places with any number of values, `step` points from each to the next, so that a point of the cloth stays the same
    point however the way is bent."""
    p = np.array(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = (np.arange(step) / step)[:, None]
    out = [
        0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
        for a, b, c, d in zip(q, q[1:], q[2:], q[3:])
    ]
    return np.vstack(out + [p[-1:]])


def grid(f, mat, pts, along, around, thick, seam=True, part=None):
    """A sheet of rows and columns of points; with `seam` the last column is one with the first."""
    n, k = pts.shape[:2]
    q = (np.arange(n - 1)[:, None] * k + np.arange(k - 1)).ravel()
    tri = np.stack([q, q + 1, q + k, q + 1, q + k + 1, q + k], 1).reshape(-1, 3)
    weld = np.arange(n * k)
    if seam:
        weld[k - 1 :: k] -= k - 1
    return f.add(
        mat, pts.reshape(-1, 3), tri, True, part, (np.broadcast_to(along, (n, k)).ravel(), np.broadcast_to(around, (n, k)).ravel(), thick), weld
    )


def pleat(t):
    """Round ridges with sharp valleys between them, one to every whole number."""
    return np.abs(np.cos(math.pi * t)) ** 0.62 * 2 - 1.3


class Cloth:
    """The body: a gathered tube whose way, width and folds are known at every place `u` along it (0..1) and angle `a` around it. The front is at
    90 degrees, the near side at 180 and the back at 270."""

    def __init__(self, body, flare):
        q = spline(body, STEP)
        self.n = len(q)
        self.c = q[:, :3]
        d = np.gradient(self.c, axis=0)
        z = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        x = np.array([0, 1.0, 0]) - z * z[:, 1:2]
        x /= np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]
        self.x, self.y, self.z = x, np.cross(z, x), z
        s = np.linspace(0, 1, self.n)
        wide = 1 + (flare - 1) * np.clip((s - 0.86) / 0.14, 0, 1) ** 1.5
        self.wide, self.thick, self.cup = np.maximum(q[:, 3], 0.02) * wide, np.maximum(q[:, 4], 0.02) * wide, q[:, 5]

    def at(self, u, a, out=0.0):
        """Points at `u` and `a` (arrays of one shape), `out` above the cloth."""
        i = np.asarray(u, float) * (self.n - 1)
        a = np.asarray(a, float)
        k = np.arange(self.n)
        pick = lambda q: np.interp(i, k, q)
        way = lambda q: np.stack([pick(q[:, j]) for j in range(3)], -1)
        # Deep where the skirt falls, shallow where it is stretched over the back
        deep = np.interp(u, (0, 0.18, 0.36, 0.5, 0.62, 0.74, 0.9, 1), (0.17, 0.11, 0.07, 0.07, 0.065, 0.07, 0.04, 0.055))
        b = a / TAU
        fold = pleat(9 * (b + 0.022 * np.sin(2 * a + 0.8) + 0.014 * np.sin(3 * a + 2)))
        w = 1 + deep * (fold + 0.35 * np.sin(5 * a + 1.0 + 3 * np.asarray(u)))
        # A fold wanders a little on its way, and takes the points beside it along: so its edge stays one clean line
        a = a + 0.12 * np.sin(5 * np.asarray(u) + 1)
        c, s = np.cos(a), np.sin(a)
        wide, thick = pick(self.wide), pick(self.thick)
        across, over = c * (wide * w + out), s * (thick * w + out) + pick(self.cup) * wide * c * c
        return way(self.c) + way(self.x) * across[..., None] + way(self.y) * over[..., None]


def strand(f, mat, path, r, flat=1.0, folds=4, deep=0.16, twist=0.0, k=36, fixed=False, wet=None):
    """A length of wrung cloth along `path` with a radius for every point. `flat` squeezes it, `twist` says for every point how often its folds
    have gone round. With `fixed` its broad side keeps to y; without, it is carried along the way, which may then coil. What is past the part
    `wet` of it is as wet as the hem."""
    p = np.array(path, float)
    n = len(p)
    if fixed:
        d = np.gradient(p, axis=0)
        z = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        x = np.array([0, 1.0, 0]) - z * z[:, 1:2]
        x /= np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]
        y = np.cross(z, x)
    else:
        m = np.array(frames(p))
        x, y = m[:, :3, 0], m[:, :3, 1]
    s = np.linspace(0, 1, n)[:, None]
    a = np.linspace(0, TAU, k + 1)[None, :]
    deep = np.asarray(deep, float).reshape(-1, 1)
    w = np.maximum(np.asarray(r, float), NONE)[:, None] * (
        1 + deep * pleat(folds * (a / TAU + 0.03 * np.sin(2 * a + 1))) + 0.4 * deep * np.sin(2 * a + 5 * s)
    )
    a0, a = a, a - np.asarray(twist, float).reshape(-1, 1) * TAU
    pts = p[:, None] + x[:, None] * (np.cos(a) * w)[..., None] + y[:, None] * (np.sin(a) * w * np.asarray(flat, float).reshape(-1, 1))[..., None]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    mean = float(np.mean(r))
    part = grid(f, mat, pts, *((far[:, None], a0 * mean) if mean < SLIM else (a0 * mean, far[:, None])), mean)
    if wet is not None:
        tint(f, "hem", np.arange(n - 1).repeat(2 * k) >= wet * n)
    return part


# ---------------------------------------------------------------------------------------------------------------------
# The copper
# ---------------------------------------------------------------------------------------------------------------------
def sector(r0, r1, a0, a1, n=4):
    q = np.linspace(a0, a1, n)
    return [(r1 * math.cos(a), r1 * math.sin(a)) for a in q] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in q[::-1]]


def copper(f, p):
    """A copper pan set in bricks over its own fire, as in every wash-house."""
    rng = np.random.default_rng(5)
    toward = math.atan2(-0.87, -0.5)  # the side that is seen
    with f.frame(move(*PAN)):
        f.lathe("mortar", [(1.27, 0.0), (1.27, 1.08), (1.0, 1.08)], 48)
        n, high = 17, 0.205
        for row in range(5):
            for i in range(n):
                a = toward + (i + 0.5 * (row % 2) - n / 2 + 0.25) / n * 1.2 * math.pi
                half = 1.2 * math.pi / n / 2 - 0.013
                r = 1.33 + rng.uniform(0, 0.03)
                mat = "brick2" if rng.random() < 0.24 else "brick"
                with f.frame(move(0, 0, 0.03 + high * (row + 0.5))):
                    f.plate(mat, sector(1.2, r, a - half, a + half), high - 0.03)
        # The pan with its rolled edge
        f.lathe("copper2", [(1.24, 1.02), (1.34, 1.05), (1.38, 1.14), (1.38, 1.26)], 64)
        f.lathe(
            "copper",
            [(1.38, 1.25), (1.46, 1.26), (1.49, 1.3), (1.46, RIM), (1.33, RIM), (1.29, 1.28), (1.2, 1.0), (1.0, 0.7), (0.02, 0.5)],
            64,
            crease=50,
        )
        for a in np.linspace(toward - 1.5, toward + 1.5, 13):
            f.rivets("copper", [(1.375 * math.cos(a), 1.375 * math.sin(a), 1.15)], 0.045, (math.cos(a), math.sin(a), 0))
        door(f, p, toward - 0.28)
        # The dye: it slops, and swells where something moves under it. Seen so flat, a dot of what is below can show through where corners of the
        # sheet meet; so there is a second one close below, whose corners are elsewhere
        to_x, to_y, swell = p["dye"]
        part = None
        for askew, down in ((0.047, 0.0), (0.112, 0.003)):
            r, a = np.meshgrid(np.concatenate([[0.0004], np.linspace(0.1, 1.27, 16)]), np.linspace(0, TAU, 49) + askew, indexing="ij")
            x, y = r * np.cos(a), r * np.sin(a)
            slope = -(to_x * x + to_y * y) / 1.27
            z = LEVEL + slope + swell * np.exp(-((r / 0.62) ** 2)) - 0.03 * swell + 0.02 * np.sin(r * 9 - p["whirl"] * TAU) * (1 - r) - down
            z = np.where(z > RIM - 0.02, RIM - 0.02 + (z - RIM + 0.02) * (0.35 + 0.65 * np.exp(-((r / 0.8) ** 4))), z)
            part = grid(f, "dye", np.stack([x, y, z], -1), r, a * 0.6, 1e3, part=part)
        # Froth that goes round with the stick
        with f.turning("z", p["whirl"] * 120):
            for i in range(3):
                for j, (r0, wide, long) in enumerate(((0.95, 0.07, 1.1), (0.62, 0.06, 1.3))):
                    q = i / 3 * TAU + j * 0.7
                    w = np.linspace(0, 1, 14)
                    ring = np.stack([(r0 - 0.16 * w) * np.cos(q - long * w), (r0 - 0.16 * w) * np.sin(q - long * w), np.full(14, LEVEL + 0.02)], 1)
                    f.ribbon(
                        "froth",
                        ring,
                        list(0.01 + wide * np.sin(math.pi * w) ** 0.7 * 1.6),
                        0.02,
                        side=np.array([[math.cos(q - long * t), math.sin(q - long * t), 0] for t in w]),
                    )


def door(f, p, a):
    """The fire door, an arch of iron with bars."""
    arch = lambda w, h: (
        [(-w, 0), (w, 0), (w, h - w)] + [(w * math.cos(t), h - w + w * math.sin(t)) for t in np.linspace(0, math.pi, 9)[1:-1]] + [(-w, h - w)]
    )
    out = v(math.cos(a), math.sin(a), 0)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = v(-math.sin(a), math.cos(a), 0), (0, 0, 1), out, out * 1.36
    with f.frame(m, move(0, 0.1, 0)):
        f.plate("iron", arch(0.4, 0.76), 0.1)
        with f.frame(move(0, 0.07, 0.03)):
            f.plate("coal", arch(0.3, 0.6), 0.06)
            with f.frame(scale(1, max(p["fire"], NONE), 1)):
                for x, h, w in ((-0.14, 0.3, 0.1), (0.02, 0.42, 0.12), (0.17, 0.27, 0.09)):
                    f.plate("fire", [(x - w, 0), (x + w, 0), (x + w * 0.7, h * 0.5), (x + 0.02, h), (x - w * 0.8, h * 0.45)], 0.02, 0.05)
            for x in (-0.15, 0.0, 0.15):
                f.rod("iron", (x, -0.02, 0.09), (x, 0.58, 0.09), 0.028, segs=8)


def stick(f, a, b):
    """The dyer's stick: stained as far as it goes into the pan, and at its other end the bat that the washing is beaten with."""
    a, b = np.array(a, float), np.array(b, float)
    way = unit(b - a)
    n = np.linalg.norm(b - a)
    with f.frame(aim(a, way, up=(0, 1, 0))):
        f.lathe("stained", [(0.02, 0), (0.1, 0.02), (0.105, 0.6), (0.1, 1.18)], 16)
        f.lathe("oak", [(0.1, 1.17), (0.095, n - 0.9), (0.02, n - 0.88)], 16)
        bat = [(-0.08, n - 0.98), (0.08, n - 0.98), (0.25, n - 0.72), (0.27, n - 0.1), (0.2, n), (-0.2, n), (-0.27, n - 0.1), (-0.25, n - 0.72)]
        with f.frame(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)):
            f.plate("oak", bat, 0.13)


# ---------------------------------------------------------------------------------------------------------------------
# The cloth
# ---------------------------------------------------------------------------------------------------------------------
def tint(f, mat, on):
    """Gives the triangles of the last piece where `on` says so another stuff."""
    f.rows[-1][on, 1] = f.mats.setdefault(mat, len(f.mats))


K = 108
TIDES = 10, 21
AROUND = np.linspace(0, TAU, K + 1)


def gown(f, cl):
    """The body from the hem to the mouth of the hood, and the dark in it."""
    u = np.linspace(0, 1, cl.n)
    uu, aa = np.meshgrid(u, AROUND, indexing="ij")
    # How far the dye has soaked up, in two tides: the rows of points are bent so that their edges run smoothly up and down
    waves = np.sin(4 * AROUND + 1), np.sin(9 * AROUND), np.sin(3 * AROUND + 2.4)
    low, high = 0.14 + 0.022 * waves[0] + 0.012 * waves[1], 0.29 + 0.024 * waves[2] + 0.012 * waves[1]
    uu = np.stack([np.interp(u, (0, u[TIDES[0]], u[TIDES[1]], 1), (0, a, b, 1)) for a, b in zip(low, high)], 1)
    pts = cl.at(uu, aa)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(cl.c, axis=0), axis=1))])
    grid(f, "cloth", pts, AROUND * 0.75, far[:, None], 0.75)
    row = np.arange(cl.n - 1).repeat(2 * K)
    tint(f, "wet", row < TIDES[1])
    tint(f, "hem", row < TIDES[0])
    # The edge of the hood is turned over, and behind it there is nothing
    mouth = pts[-1]
    f.tube("cloth", mouth - cl.z[-1] * 0.02, 0.055, 10, caps=False)
    rows = []
    for back, k in ((0.0, 0.97), (0.12, 0.92), (0.4, 0.84), (0.6, 0.5), (0.64, 0.02)):
        rows.append(cl.c[-1] - cl.z[-1] * back + (mouth - cl.c[-1]) * k)
    grid(f, "cowl", np.array(rows), np.array([0, 0.12, 0.4, 0.7, 1.0])[:, None], AROUND * 0.4, 0.4)


def lights(f, cl, p, home=WOMAN[-1][:3]):
    """Two small lights where a face would be; `home` is where they stay when the hood falls."""
    z = cl.z[-1]
    side = unit(np.cross(z, (0, 0, 1)))
    up = np.cross(side, z)
    t = p["soul"]
    # They stay behind when the hood falls away under them
    c = cl.c[-1] - z * 0.1 + up * 0.03
    c = c + (v(*home) + v(-0.1, -0.2, 0.1) - c) * min(t * 3, 1)
    for s in (-1, 1):
        # On their way out they rise and go round each other
        away = v(0.12 * math.sin(t * 7 + s), 0.0, 0) * min(t * 3, 1) + v(-0.35, -0.3, 1.6) * t**0.7 + side * s * 0.12 * math.sin(t * 9) * t
        with f.frame(aim(c + side * s * 0.17 + away, z, up=up + side * s * 0.45), scale(max(p["lit"] * (1 + 0.7 * min(t * 3, 1)), NONE))):
            with f.frame(scale(max(1 - 5 * t, NONE))):
                f.ball("halo", (0, 0, -0.03), (0.132, 0.11, 0.03), 20)
            f.ball("light", (0, 0, 0), (0.095, 0.075, 0.06), 16)
            f.ball("spark", (0, 0, 0.04), (0.06, 0.045, 0.03), 10)


def fringe(a):
    """How far down the shawl reaches at the angle `a`. The ends are at the back and to both sides of it; in front it is open to the neck."""
    back = (a - 1.5 * math.pi) / math.pi  # 0 behind, -0.5 the near side
    low = 0.5 + 0.13 * np.abs(back) ** 1.4 - 0.05 * np.maximum(np.cos(back * math.pi * 3.1), 0) ** 2
    return np.where(np.abs(back) > 0.9, 0.66, low)


def shawl(f, cl):
    """A second length of cloth over the shoulders, and where its three ends begin."""
    s = np.linspace(0, 1, 26)[:, None]
    a = np.linspace(0, TAU, K + 1)[None, :]
    low = fringe(a)
    u = 0.735 + (low - 0.735) * s
    pts = cl.at(u, np.broadcast_to(a, u.shape), 0.035 + 0.075 * s**1.5)
    grid(f, "cloth", pts, a * 0.8, (1 - s) * 1.6, 0.8)
    edge = pts[-1]
    f.tube("trim", edge, 0.035, 8, caps=False)
    spots = [int(round(K * q)) for q in (0.75 - 0.32, 0.75, 0.75 + 0.18)]
    return [pts[-3, j] for j in spots]


def cord(f, cl):
    """A piece of washing line round the waist, and its two ends."""
    a = np.linspace(0, TAU, 61)
    for u in (0.385, 0.405):
        f.tube("cord", cl.at(np.full(61, u), a, 0.03), 0.05, 8, caps=False)
    at = cl.at(np.array([0.395]), np.array([math.radians(168)]), 0.07)[0]
    f.ball("cord", at, 0.11, 12)
    for x, z in ((-0.1, -0.85), (0.12, -0.7)):
        f.tube("cord", curve([at, at + v(x * 0.4, -0.12, z * 0.4), at + v(x, -0.13, z)], 14), [0.042, 0.045, 0.05], 8)


def pegs(f, cl):
    """Clothes pegs: they hold the shawl to her back, and one the hood."""
    for u, a, lean in ((0.578, 222, 20), (0.548, 252, -14), (0.955, 246, 90)):
        a = math.radians(a)
        here, near, along = cl.at(np.array([u, u, u - 0.03]), np.array([a, a, a]), np.array([0.1, 0.3, 0.1]))
        out = unit(near - here)
        way = unit(along - here - out * out.dot(along - here))
        with f.frame(aim(here, out, up=way), turn("z", lean)):
            for s in (-1, 1):
                f.block("peg", (0.36, 0.055, 0.09), (0.03, s * 0.05, 0), 0.015, taper=(1, 1))
            f.ball("peg", (-0.17, 0, 0), (0.08, 0.09, 0.07), 10)


def coil(a, b, at, s, r=0.17):
    """Eight places on the way round a stick from `a` to `b`, at the height `at`, with a loose end."""
    a, b = np.array(a, float), np.array(b, float)
    way = unit(b - a)
    x = unit(np.cross(way, (0, 1, 0)))
    y = np.cross(way, x)
    c = a + (b - a) * at
    out = []
    for i in range(7):
        q = math.radians(200 + i * 85) * s
        out.append(c + way * (0.2 - 0.075 * i) + (x * math.cos(q) + y * math.sin(q)) * r)
    return out + [out[-1] + v(0.05, -0.1 * s, -0.42)]


ARM = (0.44, 0.42, 0.42, 0.24, 0.18, 0.15, 0.15, 0.15, 0.15, 0.15, 0.14, 0.05)
FINGER = (0.42, 0.4, 0.38, 0.35, 0.33, 0.3, 0.27, 0.24, 0.2, 0.16, 0.1, 0.02)


def arm(f, cl, p, s):
    """A sleeve that ends as a rope wound round the stick. Let go, it is one of the ends of the wave."""
    i = 0 if s < 0 else 1
    grip = p["grip"][i]
    at = cl.at(np.array([0.655]), np.array([math.radians(180 if s < 0 else 0)]), -0.3)[0]
    free = spline(p["near" if s < 0 else "far"], 11)[::4][:12] + at
    wound = coil(*p["stick"], p["holds"][i], 1)
    hand = wound[0]
    elbow = at * 0.5 + hand * 0.5 + v(0.12, s * 0.42, -0.52)
    held = np.array([at, at * 0.55 + elbow * 0.45 + v(0, s * 0.1, 0), elbow, elbow * 0.42 + hand * 0.58 + v(0, s * 0.06, -0.06)] + wound)
    way = free * (1 - grip) + held * grip
    r = np.array(FINGER) * (1 - grip) + np.array(ARM) * grip
    path = spline(np.column_stack([way, r]), 10)
    thick = np.maximum(path[:, 3], 0.012)
    n = len(path)
    # The sleeve is rolled up over the elbow, and what comes out of it is wrung
    q = np.arange(n)
    strand(
        f,
        "cloth",
        path[:, :3],
        thick,
        1 - 0.45 * (1 - grip),
        5,
        np.interp(q, (0, 16, 26, n), (0.13, 0.11, 0.15, 0.13)),
        np.interp(q, (0, 18, 42, n), (0, 0.08, 0.8, 1.7)),
        60,
        wet=0.88,
    )
    strand(f, "trim", path[16:24, :3], thick[16] * np.array([0.9, 1.1, 1.17, 1.17, 1.17, 1.16, 1.08, 0.8]), 1 - 0.45 * (1 - grip), 5, 0.1, 0.03, 60)
    return path[:, :3]


def tail(f, at, offsets):
    """One of the three ends of the shawl."""
    path = spline(offsets, 9) + at
    n = len(path)
    s = np.linspace(0, 1, n)
    strand(f, "cloth", path, np.interp(s, (0, 0.2, 0.7, 0.94, 1), (0.24, 0.32, 0.29, 0.2, 0.03)), 0.32, 3, 0.2, 0.1 * s, 36, True, 0.72)
    return path


class Wash(Foe):
    """Cloth that has become a wave is lit as the wave that it is, not as the woman it was; its folds and strokes stay on it all the same."""

    live = False

    def anchors(self, rest):
        lit, *more = super().anchors(rest)
        if self.live:
            n = 0
            for p, hold in zip(self.pts, self.holds):
                if hold is None:
                    lit[n : n + len(p)] = p
                n += len(p)
        return (lit, *more)


def wraith(vessel=copper, STICK=stick, PINS=pegs, SOWN=None, brim=1.0, **change):
    """`brim` is how much farther out than the pan's the edge of another vessel is where something runs over it. SOWN covers the cloth."""
    p = {**REST, **change, "brim": brim}
    f = Wash()
    f.live = p["live"] > 0
    vessel(f, p)
    STICK(f, *p["stick"])
    cl = Cloth(p["body"], p["flare"])
    gown(f, cl)
    lights(f, cl, p)
    cord(f, cl)
    ends = shawl(f, cl)
    if PINS:
        PINS(f, cl)
    ends = [tail(f, at, offsets) for at, offsets in zip(ends, p["tails"])]
    ends += [arm(f, cl, p, -1), arm(f, cl, p, 1)]
    if SOWN:
        SOWN(f, cl, p, ends)
    drops(f, p)
    vapour(f, p)
    return f


EDGE = -2.75  # what flies farther to the left on the sheet is not drawn, or the sheet would cut it


def drops(f, p):
    """Two bursts of nine drops, drawn out along the way they fly."""
    rng = np.random.default_rng(8)
    for x, y, z, t, much in p["splash"]:
        t = t if 0 < t < 1 else 0.0
        x, y, z, much = (x, y, z, much) if t else (*PAN, 1.0)
        for i in range(9):
            a, up, far, size = rng.uniform(0, TAU), rng.uniform(1.6, 3.4), rng.uniform(0.7, 1.9), rng.uniform(1.1, 2.1)
            fly = v(math.cos(a) * far, math.sin(a) * far * 0.8, up) * much
            q = max(t - 0.02 * (i % 3), 0.0) * 0.9
            at = v(x, y, z) + fly * q - v(0, 0, 4.6 * q * q)
            on = size * min(q * 9, 1) * (1 - t) ** 0.5 if t and at[2] > 0.06 and at @ SHEET[:3, 0] > EDGE else 0.0
            with f.passing(aim(at if on else PAN, fly - v(0, 0, 9.2 * q)), scale(max(on, NONE))):
                f.lathe("dye", [(0.02, -0.2), (0.05, -0.08), (0.085, 0.03), (0.06, 0.1), (0.02, 0.12)], 12, crease=170)
    # What goes over the edge in one piece, runs down the bricks and is gone
    t = p["spill"]
    a = math.atan2(-0.62, -0.78)
    out = v(math.cos(a), math.sin(a), 0)
    head = min(t * 2.2, 1.0)
    way = np.array(
        [
            PAN + out * r * p["brim"] + v(0, 0, z)
            for r, z in ((1.2, LEVEL + 0.04), (1.42, RIM + 0.06), (1.56, RIM - 0.1), (1.56, RIM - 0.1 - 0.4 * head), (1.52, RIM - 0.1 - 0.85 * head))
        ]
    )
    s = np.linspace(0, 1, 33)
    r = 0.3 * np.interp(s, (0, 0.25, 0.7, 0.9, 1), (0.8, 1, 0.62, 0.5, 0.05)) * math.sin(math.pi * min(max(t, 0), 1)) ** 0.6
    with f.frame(np.eye(4) if 0 < t < 1 else move(*PAN) @ scale(NONE)):
        strand(f, "dye", spline(way, 8), np.maximum(r, NONE), 1.0, 3, 0.1, 0.0, 24)


# Where steam comes from, and which way it goes: right, up, lean
STEAM = ((-1.5, -0.2, 1.5, -0.7, 1.5, 120), (-1.35, 0.7, 1.5, -0.55, 2.0, 100), (0.05, 0.5, 1.45, 0.2, 1.15, 60))


def vapour(f, p):
    for i, (x, y, z, right, up, lean) in enumerate(STEAM):
        age, size = p["steam"][i] if i < len(p["steam"]) else (0.0, 0.0)
        far = 1 - (1 - age) ** 1.6
        wisp(f, SHEET, drift(SHEET, (x, y, z), right * far, up * far), size, age, seed=i, lean=lean)


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def moved(points, *by):
    """Places moved by as many steps; what else stands with a place, such as how wide the cloth is there, stays."""
    return tuple((*(a + b for a, b in zip(p, q)), *p[len(q) :]) for p, q in zip(points, by))


def stirred(q, wide=1.0):
    """Stick at `q` of its way round the pan (0..1). It turns about a place above the hands, so its upper end stays nearly still."""
    a = q * TAU + 0.6
    x, y = math.cos(a) * wide, math.sin(a) * wide
    (ax, ay, az), (bx, by, bz) = REST["stick"]
    return ((ax + 0.42 * x, ay + 0.42 * y, az), (bx - 0.06 * x, by - 0.1 * y, bz))


def breath(phase):
    return tuple(((phase + off) % 1.0, size) for off, size in ((0.15, 0.42), (0.5, 0.36), (0.8, 0.4)))


def idle(i):
    """She stirs one full circle, and her back goes with it a little."""
    q = i / 24
    a = q * TAU + 0.6
    x, y = math.cos(a), math.sin(a)
    late = math.cos(a - 0.7), math.sin(a - 0.7)
    body = tuple(
        (bx + 0.07 * k * x, by + 0.05 * k * y, bz + 0.03 * k * late[1], *more)
        for (bx, by, bz, *more), k in zip(WOMAN, (0, 0.05, 0.2, 0.4, 0.7, 0.9, 1, 1, 1))
    )
    tails = tuple(tuple((ox - 0.05 * j / 4 * late[0], oy - 0.04 * j / 4 * late[1], oz) for j, (ox, oy, oz) in enumerate(t)) for t in REST["tails"])
    return dict(stick=stirred(q), body=body, tails=tails, whirl=q, steam=breath(q), dye=(0.03 * x, 0.03 * y, 0.0))


START = {**REST, **idle(0)}
BOW = (
    (1.6, 0.0, 0.12, 1.2, 1.1, 0.0),
    (1.62, 0.0, 0.85, 0.95, 0.88, 0.0),
    (1.62, 0.0, 1.65, 0.84, 0.78, 0.0),
    (1.4, 0.0, 2.4, 0.76, 0.7, 0.0),
    (0.9, 0.0, 2.98, 0.86, 0.72, 0.0),
    (0.24, 0.0, 3.02, 0.82, 0.62, 0.0),
    (-0.24, 0.0, 2.68, 0.46, 0.44, 0.0),
    (-0.44, -0.06, 2.3, 0.52, 0.52, 0.0),
    (-0.62, -0.12, 1.86, 0.44, 0.48, 0.0),
)
SINK = (
    (1.62, 0.0, 0.95, 0.95, 0.85, 0.0),
    (1.5, 0.0, 1.45, 0.86, 0.78, 0.0),
    (1.2, 0.0, 1.95, 0.82, 0.74, 0.0),
    (0.74, 0.0, 2.25, 0.8, 0.7, 0.0),
    (0.22, 0.0, 2.25, 0.8, 0.68, 0.0),
    (-0.2, 0.0, 1.95, 0.76, 0.64, 0.0),
    (-0.4, 0.0, 1.5, 0.6, 0.56, 0.0),
    (-0.48, 0.0, 1.05, 0.5, 0.5, 0.0),
    (-0.5, 0.0, 0.8, 0.4, 0.44, 0.0),
)
UNDER = (
    (-0.4, 0.0, 0.72, 0.8, 0.76, 0.0),
    (-0.4, 0.0, 0.86, 0.82, 0.78, 0.0),
    (-0.38, 0.0, 1.0, 0.84, 0.78, 0.0),
    (-0.34, 0.0, 1.16, 0.82, 0.76, 0.0),
    (-0.3, 0.0, 1.32, 0.76, 0.7, 0.0),
    (-0.28, 0.0, 1.48, 0.66, 0.62, 0.0),
    (-0.3, 0.0, 1.62, 0.5, 0.5, 0.0),
    (-0.36, -0.05, 1.7, 0.36, 0.38, 0.0),
    (-0.46, -0.12, 1.74, 0.24, 0.26, 0.0),
)
REAR = (
    (-0.4, 0.0, 0.8, 0.85, 0.8, 0.0),
    (-0.3, 0.0, 1.5, 0.74, 0.62, 0.0),
    (0.06, 0.0, 2.25, 0.76, 0.54, 0.05),
    (0.5, 0.0, 3.0, 0.84, 0.5, 0.1),
    (0.8, 0.0, 3.75, 0.92, 0.46, 0.16),
    (0.8, 0.0, 4.45, 0.94, 0.46, 0.2),
    (0.4, 0.0, 4.95, 0.8, 0.44, 0.1),
    (-0.1, -0.12, 5.06, 0.58, 0.5, 0.0),
    (-0.62, -0.32, 4.92, 0.48, 0.5, 0.0),
)
BROKEN = (
    (-0.4, 0.0, 0.8, 0.85, 0.8, 0.0),
    (0.1, 0.0, 1.45, 0.76, 0.6, 0.0),
    (0.56, 0.0, 2.1, 0.88, 0.5, 0.1),
    (0.66, 0.0, 2.8, 1.04, 0.44, 0.2),
    (0.28, 0.0, 3.45, 1.14, 0.4, 0.24),
    (-0.46, 0.0, 3.72, 1.14, 0.4, 0.22),
    (-1.15, 0.0, 3.45, 0.94, 0.4, 0.12),
    (-1.64, -0.1, 3.02, 0.66, 0.46, 0.0),
    (-2.1, -0.3, 2.6, 0.48, 0.46, 0.0),
)
BACK = (
    (-0.1, 0.0, 0.9, 0.85, 0.8, 0.0),
    (0.5, 0.0, 1.55, 0.78, 0.66, 0.0),
    (1.05, 0.0, 2.15, 0.8, 0.62, 0.0),
    (1.3, 0.0, 2.85, 0.8, 0.6, 0.06),
    (1.12, 0.0, 3.55, 0.92, 0.6, 0.1),
    (0.56, 0.0, 3.95, 0.9, 0.56, 0.06),
    (0.0, -0.03, 3.95, 0.54, 0.44, 0.0),
    (-0.36, -0.12, 3.82, 0.54, 0.54, 0.0),
    (-0.86, -0.34, 3.58, 0.45, 0.5, 0.0),
)
LIFT = (  # the hem swings over the edge
    (0.55, 0.0, 1.3, 0.8, 0.6, 0.0),
    (1.12, 0.0, 1.62, 0.84, 0.66, 0.0),
    (1.5, 0.0, 2.05, 0.82, 0.7, 0.0),
    (1.62, 0.0, 2.65, 0.76, 0.64, 0.0),
    (1.3, 0.0, 3.35, 0.9, 0.7, 0.0),
    (0.66, 0.0, 3.8, 0.84, 0.6, 0.0),
    (0.06, -0.04, 3.84, 0.46, 0.42, 0.0),
    (-0.28, -0.12, 3.78, 0.54, 0.56, 0.0),
    (-0.76, -0.36, 3.58, 0.45, 0.5, 0.0),
)
# The five ends, as they hang from the wave that breaks: near and far arm, and the shawl
BREAK = dict(
    near=((0, 0, 0), (-0.2, -0.5, -0.3), (-0.45, -0.75, -1.1), (-0.75, -0.75, -2.1), (-1.05, -0.6, -3.1)),
    far=((0, 0, 0), (-0.4, 0.25, -0.3), (-0.75, 0.3, -1.1), (-1.0, 0.25, -2.1), (-1.3, 0.2, -3.1)),
    tails=(
        ((0, 0, 0), (-1.0, -0.4, 0.42), (-1.9, -0.75, -0.1), (-2.35, -0.85, -1.3), (-2.55, -0.75, -2.7)),
        ((0, 0, 0), (-1.5, 0.2, 0.66), (-2.95, 0.4, 0.3), (-3.72, 0.45, -0.85), (-3.95, 0.45, -2.2)),
        ((0, 0, 0), (-1.1, 0.25, 0.55), (-2.05, 0.35, 0.2), (-2.5, 0.3, -0.95), (-2.62, 0.25, -2.45)),
    ),
)
# Thrown up and back before it comes down
CLAW = dict(
    near=((0, 0, 0), (-0.5, -0.5, 0.35), (-1.1, -0.75, 0.5), (-1.7, -0.8, 0.2), (-2.05, -0.75, -0.4)),
    far=((0, 0, 0), (-0.45, 0.5, 0.45), (-1.0, 0.75, 0.7), (-1.6, 0.8, 0.5), (-2.0, 0.75, -0.05)),
    tails=(
        ((0, 0, 0), (0.3, -0.35, 0.5), (0.1, -0.5, 1.1), (-0.6, -0.55, 1.4), (-1.3, -0.5, 1.15)),
        ((0, 0, 0), (0.45, 0.0, 0.5), (0.4, 0.0, 1.15), (-0.3, 0.0, 1.6), (-1.1, 0.0, 1.45)),
        ((0, 0, 0), (0.3, 0.35, 0.5), (0.15, 0.5, 1.1), (-0.5, 0.55, 1.45), (-1.2, 0.5, 1.25)),
    ),
)
# Drawn in under the dye
IN = dict(
    near=((0, 0, 0), (-0.1, -0.05, -0.1), (-0.2, -0.05, -0.2), (-0.25, 0, -0.3), (-0.25, 0, -0.4)),
    far=((0, 0, 0), (-0.1, 0.05, -0.1), (-0.2, 0.05, -0.2), (-0.25, 0, -0.3), (-0.25, 0, -0.4)),
    tails=tuple(((0, 0, 0), (0.05, 0, -0.1), (0.05, 0, -0.2), (0, 0, -0.3), (0, 0, -0.4)) for _ in range(3)),
)
ASIDE = ((-0.62, -0.3, 0.72), (0.95, 1.6, 4.35))  # the stick when nobody holds it


def strike(i):
    """She goes head first into the pan, all of her; the dye heaves, and out of it rears a wave that breaks over the hero with five wet ends."""
    bow = dict(body=BOW, stick=((-0.5, 0.1, 0.72), (-1.9, -0.5, 4.8)), dye=(0.05, 0.0, 0.0))
    sink = dict(body=SINK, stick=((-0.6, 0.0, 0.72), (-0.9, 0.7, 4.8)), grip=(0.4, 0.3), dye=(0.06, 0.02, 0.1), **IN)
    under = dict(body=UNDER, stick=((-0.62, -0.2, 0.72), (0.2, 1.4, 4.6)), grip=(0.0, 0.0), dye=(-0.03, 0.0, 0.35), **IN)
    rear = dict(body=REAR, stick=ASIDE, grip=(0.0, 0.0), dye=(-0.05, 0.0, 0.2), flare=1.15, **CLAW)
    land = dict(body=WAVE, stick=ASIDE, grip=(0.0, 0.0), dye=(0.08, 0.03, 0.15), flare=1.25, **BREAK)
    broken = dict(body=BROKEN, stick=ASIDE, grip=(0.0, 0.0), dye=(0.05, 0.0, 0.1), flare=1.1, **{k: BREAK[k] for k in ("near", "far", "tails")})
    back = dict(body=BACK, stick=((-0.55, -0.1, 0.72), (-0.7, 0.6, 4.8)), grip=(0.35, 0.35), dye=(-0.06, 0.0, 0.05))
    lift_ = dict(body=LIFT, stick=((-0.45, -0.1, 0.72), (-1.85, -0.3, 4.78)), grip=(0.95, 0.95), dye=(-0.04, 0.0, 0.0))
    first, second = min(max((i - 2.6) / 6, 0), 1), min(max((i - 6.6) / 6, 0), 1)
    splash = ((-0.6, 0.0, 1.3, first, 1.3), (-2.2, -0.5, 1.6, second, 1.2))
    return play(
        i,
        START,
        [(0, {}), (2, bow), (3, sink), (4, under), (5, rear), (7, land), (8.6, broken), (10.2, back), (11.2, lift_), (13, {})],
        live=min(i, 13 - i),
        whirl=i / 13 % 1,
        steam=breath(i / 13 % 1),
        splash=splash,
    )


def hit(i):
    """Slopped back: the hood blows open, her back whips over, and the dye goes over the edge."""
    knock = dict(
        body=moved(
            START["body"],
            *((x, 0.0, z) for x, z in zip((0, 0, 0.05, 0.16, 0.36, 0.54, 0.66, 0.7, 0.66), (0, 0, 0.02, 0.06, 0.1, 0.16, 0.2, 0.2, 0.18))),
        ),
        flare=1.32,
        stick=((-0.75, -0.1, 0.72), (-1.3, -0.4, 4.85)),
        dye=(-0.1, 0.03, 0.1),
        tails=tuple(moved(t, (0, 0, 0), (0.05, 0, 0.08), (0.2, 0, 0.3), (0.4, 0, 0.6), (0.5, 0, 0.95)) for t in REST["tails"]),
    )
    over = dict(
        body=moved(START["body"], *((-0.004 * k * k, 0.0, z) for k, z in zip(range(9), (0, 0, -0.03, -0.06, -0.1, -0.14, -0.18, -0.24, -0.32)))),
        flare=0.86,
        stick=((-0.25, -0.1, 0.72), (-2.2, -0.5, 4.7)),
        dye=(0.09, 0.04, 0.0),
        tails=tuple(moved(t, (0, 0, 0), (0, 0, 0), (-0.1, 0, 0.02), (-0.22, 0, 0.05), (-0.36, 0, 0.1)) for t in REST["tails"]),
    )
    t = i / 7 if i < 7 else 0.0
    return play(
        i,
        START,
        [(0, {}), (1, knock), (2, knock), (4, over), (7, {})],
        live=min(i, 7 - i),
        whirl=i / 7 % 1,
        steam=breath(i / 7 % 1),
        spill=t,
        splash=((-1.3, -0.6, 1.4, t, 1.25), (0.5, -0.4, 1.4, t, 0.9)) if t else REST["splash"],
    )


DRAPED = (
    (2.0, 0.0, 0.05, 1.3, 0.95, 0.0),
    (1.86, 0.0, 0.34, 1.15, 0.6, 0.0),
    (1.62, 0.0, 0.82, 1.0, 0.44, 0.0),
    (1.26, 0.0, 1.32, 0.94, 0.34, 0.0),
    (0.8, 0.0, 1.62, 0.96, 0.24, 0.0),
    (0.05, -0.05, 1.52, 1.0, 0.2, 0.0),
    (-0.75, -0.2, 1.5, 0.78, 0.18, 0.0),
    (-1.6, -0.5, 1.5, 0.5, 0.17, 0.0),
    (-2.02, -0.72, 0.95, 0.4, 0.07, 0.0),
)


def fall(i):
    """The lights go out of the hood, and with them all that held the cloth up: it sinks from the hood down, slides over the edge and stays there.
    The stick is left standing with a sleeve round it."""
    b = START["body"]
    jolt = dict(
        body=moved(b, *((0.012 * k * k, 0.0, 0.012 * k) for k in range(9))),
        flare=1.35,
        stick=((-0.6, -0.1, 0.72), (-1.6, -0.45, 4.82)),
        dye=(-0.06, 0.0, 0.05),
    )
    empty = dict(  # the hood falls in first
        body=(
            (*b[0][:5], 0.0),
            (*b[1][:5], 0.0),
            (*b[2][:5], 0.0),
            (1.66, 0.0, 2.4, 0.72, 0.6, 0.0),
            (1.2, 0.0, 3.05, 0.9, 0.62, 0.0),
            (0.45, 0.0, 3.3, 0.86, 0.46, 0.0),
            (-0.12, -0.04, 3.05, 0.44, 0.3, 0.0),
            (-0.42, -0.12, 2.72, 0.46, 0.26, 0.0),
            (-0.68, -0.26, 2.3, 0.4, 0.18, 0.0),
        ),
        flare=1.0,
        stick=((-0.5, -0.1, 0.72), (-1.9, -0.45, 4.8)),
        dye=(0.03, 0.0, 0.0),
        holds=(0.44, 0.3),
    )
    slump = dict(
        body=(
            (1.9, 0.0, 0.05, 1.36, 1.15, 0.0),
            (1.85, 0.0, 0.6, 1.05, 0.85, 0.0),
            (1.76, 0.0, 1.2, 0.92, 0.7, 0.0),
            (1.42, 0.0, 1.8, 0.86, 0.54, 0.0),
            (0.86, 0.0, 2.2, 0.92, 0.42, 0.0),
            (0.12, 0.0, 2.15, 0.92, 0.3, 0.0),
            (-0.52, -0.06, 1.85, 0.62, 0.22, 0.0),
            (-1.1, -0.3, 1.62, 0.46, 0.18, 0.0),
            (-1.55, -0.6, 1.5, 0.38, 0.12, 0.0),
        ),
        flare=1.0,
        stick=((-0.5, 0.0, 0.72), (-1.5, 0.1, 4.9)),
        dye=(0.07, 0.02, 0.15),
        holds=(0.3, 0.2),
        grip=(1.0, 0.5),
        far=((0, 0, 0), (-0.5, 0.4, 0.1), (-1.0, 0.5, 0.0), (-1.4, 0.5, -0.4), (-1.6, 0.5, -0.9)),
    )
    down = dict(
        body=DRAPED,
        stick=((-0.5, 0.15, 0.72), (-1.05, 0.5, 4.95)),
        dye=(0.0, 0.0, 0.05),
        holds=(0.27, 0.2),
        grip=(1.0, 0.0),
        flare=1.0,
        fire=0.35,
        far=((0, 0, 0), (-0.4, 0.5, 0.2), (-0.9, 0.7, 0.05), (-1.25, 0.7, -0.35), (-1.35, 0.7, -0.9)),
        tails=(
            ((0, 0, 0), (-0.1, -0.3, 0.05), (-0.16, -0.55, -0.15), (-0.18, -0.62, -0.6), (-0.16, -0.62, -1.0)),
            ((0, 0, 0), (0.3, 0, 0.05), (0.6, 0, -0.2), (0.75, 0, -0.65), (0.85, 0, -1.05)),
            ((0, 0, 0), (0.05, 0.3, 0.05), (0.1, 0.55, -0.2), (0.1, 0.6, -0.6), (0.1, 0.6, -1.0)),
        ),
    )
    bump = {
        **down,
        "body": moved(DRAPED, *((0, 0, z) for z in (0, 0.05, 0.1, 0.13, 0.14, 0.12, 0.1, 0.08, 0.16))),
        "dye": (-0.05, 0.0, 0.0),
        "stick": ((-0.5, 0.15, 0.72), (-0.8, 0.6, 4.95)),
    }
    soul = min(max((i - 2.5) / 9, 0.0), 1.0)
    t = min(max((i - 6) / 7, 0.0), 1.0)
    return play(
        i,
        START,
        [(0, {}), (2, jolt), (5, empty), (8, slump), (10, down), (11, bump), (13, down), (15, down)],
        live=i,
        whirl=min(i, 9) / 15,
        steam=tuple((age, size if age > i / 15 else 0.0) for age, size in breath(i / 15)),
        lit=1.0 - soul**3 if soul < 1 else 0.0,
        soul=soul,
        splash=((-0.6, -0.4, 1.4, t, 1.1), (0, 0, 0, 0, 0)),
        spill=t,
    )


RED = {
    "cloth": stuff((212, 48, 44), (74, 8, 14), 1.0, 0.45),
    "wet": stuff((184, 34, 44), (62, 6, 16), 1.0, 0.48, 0.89),
    "hem": stuff((150, 26, 44), (50, 4, 16), 1.0, 0.5),
    "trim": stuff((236, 84, 62), (74, 8, 14), 1.0, 0.3),
    "cowl": stuff((74, 26, 42), (20, 6, 12), 2.6, 0.0, 0.6),
    "cord": stuff((250, 222, 164), (92, 58, 26), 0.95, 0.35, 0.8),
    "peg": stuff((255, 226, 160), (92, 56, 16), 1.0, 0.3, 0.8),
    "dye": stuff((196, 26, 46), (70, 4, 18), 1.0, 0.25),
    "froth": stuff((255, 176, 160), (110, 20, 30), 0.8, 0.0, 0.0),
    "stained": stuff((168, 52, 48), (62, 12, 14), 1.0, 0.5),
    "brick": stuff((226, 178, 112), (84, 48, 22), 1.0, 0.5),
    "brick2": stuff((196, 134, 88), (74, 38, 20), 1.0, 0.55),
    "mortar": stuff((150, 126, 108), (54, 38, 32), 1.0, 0.4),
    "halo": stuff((150, 62, 26), (90, 30, 8), 1.5, 0.0, 0.0),
    "light": stuff((255, 214, 92), (150, 70, 4), 1.0, 0.0, 0.5, True),
    "spark": stuff((255, 250, 214), (150, 96, 8), 0.6, 0.0, 0.0, True),
}
# Bleached: chloride of lime in a leaden pan on grey stone, and a cold light in it
WHITE = {
    **RED,
    "cloth": stuff((250, 246, 234), (58, 58, 86), 0.75, 0.4),
    "wet": stuff((226, 232, 236), (52, 58, 88), 0.9, 0.42),
    "hem": stuff((184, 204, 216), (42, 54, 84), 1.0, 0.45),
    "trim": stuff((206, 220, 236), (52, 58, 92), 1.0, 0.3),
    "cowl": stuff((36, 44, 74), (12, 14, 26), 2.6, 0.0, 0.6),
    "cord": stuff((104, 138, 198), (22, 34, 70), 1.0, 0.35, 0.8),
    "dye": stuff((214, 236, 168), (62, 84, 40), 1.0, 0.2),
    "froth": stuff((255, 255, 246), (90, 110, 70), 0.5, 0.0, 0.0),
    "stained": stuff((250, 238, 206), (92, 76, 44), 0.8, 0.4),
    "brick": stuff((176, 186, 200), (36, 42, 60), 1.0, 0.5),
    "brick2": stuff((146, 158, 180), (32, 38, 58), 1.0, 0.55),
    "mortar": stuff((104, 110, 130), (28, 32, 48), 1.0, 0.4),
    "copper": stuff((190, 202, 218), (34, 42, 64), 1.0, 0.45),
    "copper2": stuff((144, 158, 184), (28, 36, 58), 1.0, 0.5),
    "coal": stuff((58, 156, 118), (10, 60, 44), 1.0, 0.0, 0.8, True),
    "fire": stuff((214, 255, 160), (50, 110, 40), 1.0, 0.0, 0.7, True),
    "halo": stuff((54, 120, 92), (14, 66, 50), 1.5, 0.0, 0.0),
    "light": stuff((196, 255, 150), (40, 110, 50), 1.0, 0.0, 0.5, True),
    "spark": stuff((250, 255, 230), (60, 120, 60), 0.6, 0.0, 0.0, True),
    "vapour": stuff((236, 248, 206), (60, 70, 50), 0.6, 0.0, 0.0),
    "vapour2": stuff((190, 214, 160), (60, 70, 50), 0.8, 0.0, 0.0),
}
# Out of the vat indigo is green, and turns blue as the air gets to it: green at the hem, blue at the shoulders
INDIGO = {
    **RED,
    "cloth": stuff((84, 122, 214), (14, 20, 62), 1.0, 0.45),
    "wet": stuff((52, 158, 176), (6, 44, 60), 1.0, 0.45, 0.89),
    "hem": stuff((128, 202, 96), (22, 66, 26), 1.0, 0.42),
    "trim": stuff((142, 176, 246), (18, 26, 72), 1.0, 0.3),
    "cowl": stuff((30, 26, 66), (10, 8, 24), 2.6, 0.0, 0.6),
    "dye": stuff((168, 200, 62), (54, 74, 8), 1.0, 0.2),
    "froth": stuff((104, 92, 196), (30, 24, 80), 1.0, 0.0, 0.0),
    "stained": stuff((58, 84, 150), (12, 18, 52), 1.0, 0.5),
    "brick": stuff((222, 122, 86), (84, 28, 16), 1.0, 0.5),
    "brick2": stuff((184, 88, 68), (70, 22, 16), 1.0, 0.55),
    "mortar": stuff((156, 122, 112), (56, 36, 34), 1.0, 0.4),
    "halo": stuff((156, 66, 34), (90, 30, 8), 1.5, 0.0, 0.0),
    "light": stuff((255, 180, 76), (150, 60, 4), 1.0, 0.0, 0.5, True),
}

DYED = dict(make=wraith, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), **VIEW, room=(88, 50, 14))
FOES = {
    "wraith": dict(**DYED, stuffs=RED),
    "wraith_white": dict(**DYED, stuffs=WHITE),
    "wraith_indigo": dict(**DYED, stuffs=INDIGO),
}


# ---------------------------------------------------------------------------------------------------------------------
# The Barley Steep. In the old song they cut John Barleycorn off at the knee, throw him into a vat of water, there to sink or swim, and he springs up
# again. Here he does: out of the leaden cistern rises wet barley in the shape of the cloth, and he has kept the scythe
# ---------------------------------------------------------------------------------------------------------------------
HALF = 1.3  # half the width of the cistern
PLACE = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # x and y of a sheet become x and z, and it faces the viewer


def cistern(f, p):
    """A square cistern of cast lead with ribs and roses on it, as the plumbers made them, full of water and grain, with a sluice at its foot."""
    h = HALF
    with f.frame(move(*PAN)):
        f.block("oak", (2 * h + 0.22, 2 * h + 0.22, 0.15), (0, 0, 0.075), bevel=0.03)
        for x, y, a, b in ((-h, 0, 0.12, 2 * h), (h, 0, 0.12, 2 * h), (0, -h, 2 * h + 0.12, 0.12), (0, h, 2 * h + 0.12, 0.12)):
            f.block("lead", (a, b, 1.14), (x, y, 0.71))
        for x, y in ((-h, -h), (h, -h), (-h, h), (h, h)):
            f.rod("lead2", (x, y, 0.14), (x, y, 1.3), 0.1, segs=12)
            f.ball("lead2", (x, y, 1.31), 0.13, 14)
        for a, b in (((-h, -h), (h, -h)), ((-h, h), (h, h)), ((-h, -h), (-h, h)), ((h, -h), (h, h))):
            f.rod("lead2", (*a, 1.29), (*b, 1.29), 0.085, segs=12)
        # Ribs on the two sides that are seen
        for m in (move(0, -h - 0.06, 0) @ PLACE, turn("z", -90) @ move(0, -h - 0.06, 0) @ PLACE):
            with f.frame(m):
                for z in (0.27, 1.12):
                    f.beam("lead2", (-1.13, z, 0.02), (1.13, z, 0.02), 0.05, 0.05, up=(0, 0, 1))
                for x in (-1.13, -0.44, 0.44, 1.13):
                    f.beam("lead2", (x, 0.27, 0.02), (x, 1.12, 0.02), 0.05, 0.05, up=(0, 0, 1))
                for x in (-0.785, 0.785):
                    with f.frame(move(x, 0.695, 0)):
                        f.lathe("lead2", [(0.23, 0), (0.2, 0.045), (0.15, 0.03), (0.09, 0.03), (0.06, 0.075), (0.01, 0.08)], 18, crease=60)
                        for k in range(8):
                            c = v(math.cos(k * TAU / 8), math.sin(k * TAU / 8), 0) * 0.15
                            f.ball("lead2", c + v(0, 0, 0.035), (0.05, 0.05, 0.03), 8)
        with f.frame(move(-0.36, -h - 0.075, 0.72) @ PLACE):
            f.write_line("cast", "1788", 0.28, 0.2, 0.05, 0.2)
        # The sluice, and what drips from it
        f.block("brass", (0.36, 0.06, 0.26), (0, -h - 0.08, 0.42), bevel=0.02)
        f.tube("brass", curve([(0, -h - 0.02, 0.42), (0, -h - 0.26, 0.42), (0, -h - 0.36, 0.34), (0, -h - 0.36, 0.22)], 12), 0.075, 12)
        f.rod("brass", (0, -h - 0.2, 0.42), (0, -h - 0.2, 0.62), 0.03, segs=8)
        f.rod("brass", (-0.16, -h - 0.2, 0.62), (0.16, -h - 0.2, 0.62), 0.04, segs=8)
        t = (p["whirl"] * 2) % 1
        with f.passing(move(0, -h - 0.36, 0.2 - 0.17 * t * t), scale(0.055 * min(1.0, 3 * t + 0.2))):
            f.lathe("dye", [(0.05, -1.0), (0.7, -0.7), (0.98, -0.1), (0.7, 0.5), (0.05, 1.7)], 10, crease=170)
        # Water: it slops, and swells where something moves under it. Two sheets, for the reason given in `copper`
        to_x, to_y, swell = p["dye"]
        part = None
        level = lambda x, y: LEVEL + 0.02 - (to_x * x + to_y * y) / 1.27 + swell * np.exp(-((np.hypot(x, y) / 0.62) ** 2)) - 0.03 * swell
        for n, down in ((21, 0.0), (18, 0.003)):
            g = np.linspace(-1.24, 1.24, n)
            x, y = np.meshgrid(g, g, indexing="ij")
            z = level(x, y)
            z = np.where(z > RIM - 0.02, RIM - 0.02 + (z - RIM + 0.02) * (0.35 + 0.65 * np.exp(-((np.hypot(x, y) / 0.8) ** 4))), z)
            part = grid(f, "dye", np.stack([x, y, z - down], -1)[:, ::-1], x, y, 1e3, seam=False, part=part)
        # Grain that swims, round and round with the scythe; three times the same, so that a third of the way round looks like none
        with f.turning("z", p["whirl"] * 120):
            for i in range(3):
                for j in range(26):
                    a, r = i / 3 * TAU + (j * 0.618 % 1) * TAU / 3, 0.2 + 0.96 * math.sqrt((j + 0.5) / 26)
                    q = v(r * math.cos(a), r * math.sin(a), 0)
                    turned_ = turn("z", p["whirl"] * 120)[:3, :3] @ q
                    with f.frame(move(q[0], q[1], float(level(turned_[0], turned_[1])) + 0.015), turn("z", math.degrees(a) + 60 + 50 * (j % 3))):
                        f.ball("grain" if j % 3 else "grain2", (0, 0, 0), (0.115, 0.055, 0.04), 8)


def scythe(f, a, b):
    """What he was cut with: a snath with its two handles, and the blade, that points back over him."""
    a, b = np.array(a, float), np.array(b, float)
    n = np.linalg.norm(b - a)
    with f.frame(aim(a, b - a, up=(1, 0, 0))):  # x to the side where he stands
        f.lathe("stained", [(0.02, 0), (0.085, 0.02), (0.09, 0.6), (0.085, 1.18)], 14)
        f.lathe("oak", [(0.085, 1.17), (0.075, n - 0.1), (0.09, n - 0.06), (0.09, n + 0.05), (0.02, n + 0.06)], 14)
        f.lathe("iron", [(0.1, n - 0.26), (0.115, n - 0.22), (0.115, n - 0.02), (0.1, n + 0.02)], 14, crease=60)
        f.rod("oak", (0, 0, n - 1.15), (0.0, -0.36, n - 1.1), 0.05, segs=10)
        # The blade: a long bow, sharp along its lower side
        t = np.linspace(0, 1, 17)
        back = np.stack([-0.1 + 2.15 * t, n - 0.02 + 0.42 * np.sin(np.pi * t * 0.72) - 0.5 * t ** 2.4], 1)
        edge = back - np.stack([0.02 * t, 0.36 * (1 - t) ** 0.55 * (0.75 + 0.5 * t)], 1)
        edge[-1] = back[-1]
        with f.frame(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)):
            f.plate("steel", [*map(tuple, back), *map(tuple, edge[-2::-1])], 0.05)
            mid = back + (edge - back) * 0.3
            f.plate("blade", [*map(tuple, mid[1:-1]), *map(tuple, edge[-2:0:-1])], 0.064)


def ear(f, at, way, side, long, wide=1.0):
    """An ear of barley from `at` along `way`: two rows of grain and the long beards that stand off them. On the floor it lies down."""
    at, way = v(at[0], at[1], max(at[2], 0.1)), unit(way)
    if at[2] + way[2] * long < 0.08:
        low = (0.08 - at[2]) / long
        flat = v(way[0], way[1], 0) if math.hypot(way[0], way[1]) > 0.05 else SHEET[:3, 0]
        way = unit(flat) * math.sqrt(1 - low * low) + v(0, 0, low)
    with f.frame(aim(at, way, up=side), scale(long)):
        for i in range(9):
            s = 1 if i % 2 else -1
            r = 0.062 * wide * (1.15 - 0.05 * i)
            with f.frame(move(s * 0.055 * wide * (i < 8), 0, 0.03 + 0.055 * i), turn("y", s * 24 * (i < 8))):
                f.lathe("grain2" if i % 3 == 1 else "grain", [(0.2 * r, 0), (r, 0.05), (0.92 * r, 0.09), (0.02, 0.17)], 7, crease=170)
        pts, tri = [], []
        for i in range(11):
            s = (i - 5) / 5
            root, end = v(0.07 * s * wide, 0.02 * (i % 2), 0.12 + 0.035 * (10 - abs(2 * i - 10))), v(0.42 * s * wide, 0.12 * (i % 3 - 1),
                                                                                                     1.02 - 0.2 * abs(s))
            k, w = len(pts), 0.017 * wide
            pts += [root + v(w, 0, 0), root + v(-w * 0.5, w, 0), root + v(-w * 0.5, -w, 0), end]
            tri += [(k, k + 1, k + 3), (k + 1, k + 2, k + 3), (k + 2, k, k + 3)]
        f.add("beard", pts, tri)


def barley(f, cl, p, ends):
    """Grain all over the cloth, like the scales of a fish, and ears wherever it ends: at sleeves and shawl, along the fringe and round the hood."""
    rows, n = 29, 21
    for i in range(rows):
        u = 0.045 + 0.9 * i / (rows - 1)
        a = (np.arange(n) + 0.5 * (i % 2)) / n * TAU
        at, low, out = (cl.at(np.full(n, q), a, w) for q, w in ((u, 0.025), (max(u - 0.03, 0.0), 0.025), (u, 0.2)))
        for j in range(n):
            wet = u < 0.3 + 0.05 * math.sin(3 * a[j])
            way = low[j] - at[j] + 1e-6
            size = 1.0 + 0.16 * ((i * 7 + j * 5) % 4) / 3
            with f.frame(aim(at[j], way, up=out[j] - at[j]), scale(size)):
                f.lathe("grain3" if wet else "grain" if (i + 2 * j) % 5 else "grain2", [(0.012, -0.11), (0.055, -0.05), (0.066, 0.01), (0.045, 0.08),
                                                                                        (0.008, 0.13)],
                        7, crease=170)
    # The ends
    for k, path in enumerate(ends):
        way = unit(path[-1] - path[-4])
        side = v(*SHEET[:3, 0])
        for q, long in ((0.0, 0.84), (0.42, 0.68), (-0.42, 0.68)):
            ear(f, path[-3], unit(way + side * q), np.cross(way, SHEET[:3, 2]), long if k < 3 else long * 0.72)
    # Along the fringe
    for k in range(13):
        a = np.array([math.radians(152 + 236 * k / 12)])
        u = fringe(a)
        at, low, out = cl.at(u, a, 0.12)[0], cl.at(u - 0.05, a, 0.12)[0], cl.at(u, a, 0.6)[0]
        way = unit(unit(low - at) + 0.42 * unit(out - at))
        ear(f, at - way * 0.12, way, np.cross(way, SHEET[:3, 2]), 0.78)
    # Round the hood: they stand off it backward, like a crest
    for k in range(9):
        a = np.array([math.radians(188 + 164 * k / 8)])
        at, back, out = cl.at(np.array([0.95]), a, 0.02)[0], cl.at(np.array([0.86]), a, 0.02)[0], cl.at(np.array([0.95]), a, 0.6)[0]
        way = unit(unit(back - at) * 0.75 + unit(out - at) * 0.8)
        ear(f, at, way, np.cross(way, SHEET[:3, 2]), 0.86)


def cold(clip):
    """The cistern is cold: no steam."""
    return lambda i: {**clip(i), "steam": ()}


GRAIN = {
    **RED,
    "cloth": stuff((206, 146, 56), (88, 48, 10), 1.0, 0.4),
    "wet": stuff((176, 116, 46), (76, 38, 10), 1.0, 0.42, 0.89),
    "hem": stuff((132, 112, 54), (52, 40, 14), 1.0, 0.45),
    "trim": stuff((250, 206, 110), (96, 58, 14), 1.0, 0.25),
    "cowl": stuff((58, 34, 30), (18, 10, 12), 2.6, 0.0, 0.6),
    "cord": stuff((92, 156, 74), (20, 54, 24), 1.0, 0.3, 0.8),
    "grain": stuff((255, 206, 92), (112, 64, 10), 1.0, 0.0, 0.7),
    "grain2": stuff((255, 232, 156), (112, 70, 20), 0.95, 0.0, 0.7),
    "grain3": stuff((214, 164, 72), (92, 54, 14), 1.0, 0.0, 0.7),
    "beard": stuff((255, 226, 134), (120, 74, 18), 1.0, 0.0, 0.5),
    "dye": stuff((104, 176, 224), (16, 58, 96), 1.0, 0.2),
    "stained": stuff((120, 96, 84), (44, 32, 34), 1.0, 0.45),
    "lead": stuff((146, 156, 178), (30, 34, 54), 1.0, 0.5),
    "lead2": stuff((190, 200, 216), (38, 44, 64), 1.0, 0.35),
    "cast": stuff((240, 244, 248), (38, 44, 64), 0.9, 0.0, 0.4),
    "blade": stuff((236, 244, 250), (40, 50, 72), 0.6, 0.1, 0.7),
    "halo": stuff((60, 120, 50), (20, 60, 20), 1.5, 0.0, 0.0),
    "light": stuff((190, 255, 120), (40, 110, 30), 1.0, 0.0, 0.5, True),
    "spark": stuff((250, 255, 224), (70, 130, 40), 0.6, 0.0, 0.0, True),
}
FOES["wraith_barley"] = dict(make=functools.partial(wraith, cistern, STICK=scythe, PINS=None, SOWN=barley, brim=1.17),
                             clips={k: cold(fn) for k, fn in DYED["clips"].items()}, **VIEW, room=(98, 64, 37), stuffs=GRAIN)


# ---------------------------------------------------------------------------------------------------------------------
# The Worm Tub. The distiller's worm is the copper coil that lies in a tub of cold water and turns vapour into spirit, and it is also the old word for
# a dragon. Here it has reared out of the tub. It is one pipe: what the head breathes in runs down the coils and drips from the tail into a can
# ---------------------------------------------------------------------------------------------------------------------
WAY = 280  # rows of points from the bottom of the coil to the head
JOINTS = (66, 104, 142, 180, 218, 254)  # where one length of pipe is screwed to the next
WORM = dict(
    # The middle line of the coil, counted from the middle of the tub, and how wide it is there
    axis=((0, 0, 0.45, 0.93), (0, 0, 0.85, 0.93), (0, 0, 1.3, 0.91), (0.03, 0, 1.78, 0.86), (0.07, 0, 2.24, 0.79), (0.12, 0, 2.68, 0.69),
    (0.18, 0, 3.08, 0.58)),
    turns=3.7,
    phase=-22.0,  # where on its circle the last turn ends
    neck=((0.92, 0.12, 3.62), (0.62, 0.38, 4.2), (0.02, 0.36, 4.58), (-0.52, 0.18, 4.6)),
    head=(-0.92, -0.02, 4.42),  # where the pipe goes into it
    aims=(33.0, -16.0, 0.0),  # toward the viewer, up, and rolled
    gape=9.0,
    lids=(0.12, 0.12),  # near and far: 1 is shut
    squint=0.0,
    brow=14.0,
    glance=(0.0, 0.0),
    tongue=(0.75, 0.0),  # how far out, and which way it curls
    nut=0.0,  # the wing nut on its head, as an angle, and how far it has come off
    off=(0.0, 0.0, 0.0),
    gulp=(0.0, 0.0),  # a swallow on its way down: where (0 head .. 1 tail), how large
    drip=0.0,
    wag=0.0,
    dye=(0.0, 0.0, 0.0),
    whirl=0.0,
    splash=((0, 0, 0, 0, 0), (0, 0, 0, 0, 0)),
    spill=0.0,
    live=0.0,
    steam=(),
)


def tub(f, p):
    """Oak staves and three iron hoops, wider at the foot, full of cold water."""
    flared = lambda q: q * np.stack([1 + 0.085 * (1 - q[:, 2] / RIM)] * 2 + [np.ones(len(q))], 1)
    with f.frame(move(*PAN)), f.shaped(flared):
        f.lathe("hole", [(1.33, 0.03), (1.33, RIM - 0.1), (1.2, RIM - 0.12)], 48)
        n = 25
        for i in range(n):
            with f.frame(turn("z", (i + 0.2) / n * 360), move(0, 0, 0.02)):
                tall = RIM - 0.02 + 0.035 * ((i * 7) % 5) / 4
                with f.frame(move(0, 0, tall / 2)):
                    f.plate(("oak", "stave", "oak", "stave2")[(i * 3) % 4], sector(1.33, 1.49, -math.pi / n + 0.011, math.pi / n - 0.011, 3), tall)
        for z, high in ((0.16, 0.075), (0.62, 0.06), (1.1, 0.065)):
            f.lathe("hoop", [(1.48, z - high), (1.535, z - high), (1.535, z + high), (1.48, z + high)], 64)
            for a in (-139, -133):  # where the hoop is riveted together
                f.rivets("hoop", [(1.53 * math.cos(math.radians(a)), 1.53 * math.sin(math.radians(a)), z)], 0.045,
                         (math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        # Water: two sheets, for the reason given in `copper`
        to_x, to_y, swell = p["dye"]
        part = None
        for askew, down in ((0.047, 0.0), (0.112, 0.003)):
            r, a = np.meshgrid(np.concatenate([[0.0004], np.linspace(0.1, 1.34, 16)]), np.linspace(0, TAU, 49) + askew, indexing="ij")
            x, y = r * np.cos(a), r * np.sin(a)
            z = LEVEL - (to_x * x + to_y * y) / 1.34 + swell * np.exp(-((r / 0.75) ** 2)) - 0.03 * swell
            z = z + 0.02 * np.sin(r * 9 - p["whirl"] * TAU) * (1 - 0.7 * r) - down
            z = np.where(z > RIM - 0.02, RIM - 0.02 + (z - RIM + 0.02) * (0.35 + 0.65 * np.exp(-((r / 0.8) ** 4))), z)
            part = grid(f, "dye", np.stack([x, y, z], -1), r, a * 0.6, 1e3, part=part)


def outlet(f, p):
    """The tail: the end of the pipe comes through a stave at the foot, and what it lets go falls into the spirit can."""
    a = math.radians(-152)
    out, side = v(math.cos(a), math.sin(a), 0), v(-math.sin(a), math.cos(a), 0)
    w = p["wag"]
    tip = out * (2.0 + 0.04 * w) + side * 0.09 * w + v(0, 0, 0.72 + 0.05 * abs(w))
    with f.frame(move(*PAN)):
        with f.frame(aim(out * 1.57 + v(0, 0, 0.84), out)):
            f.lathe("brass", [(0.02, -0.02), (0.27, 0.0), (0.27, 0.06), (0.17, 0.07), (0.17, 0.13), (0.1, 0.13)], 24)
            f.rivets("brass", [(0.22 * math.cos(q), 0.22 * math.sin(q), 0.06) for q in np.arange(6) / 6 * TAU], 0.03)
        f.tube("copper", curve([out * 1.5 + v(0, 0, 0.84), out * 1.76 + side * 0.02 * w + v(0, 0, 0.87), out * 1.94 + side * 0.06 * w + v(0, 0, 0.85),
            tip], 18),
               [0.12, 0.115, 0.1, 0.085], 16)
        with f.frame(aim(tip, unit(out * 0.25 - v(0, 0, 1)))):
            f.lathe("brass", [(0.07, -0.03), (0.115, -0.03), (0.115, 0.03), (0.075, 0.05), (0.07, 0.1), (0.03, 0.1)], 16)
        # The can, and the drop on its way
        can = out * 2.02
        with f.frame(move(*can)):
            f.lathe("steel", [(0.02, 0.0), (0.27, 0.0), (0.28, 0.03), (0.25, 0.06), (0.21, 0.3), (0.24, 0.4), (0.25, 0.42)], 28)
            f.lathe("spirit", [(0.225, 0.36), (0.02, 0.361)], 24)
            f.ring("steel", 0.245, 0.022, segs=28, thin=8)
            for z, r in ((0.12, 0.25), (0.41, 0.25)):
                with f.frame(move(0, 0, z)):
                    f.ring("steel", r, 0.022, segs=28, thin=8)
            h = out * 0.1 - side
            f.tube("steel", curve([h * 0.2 + v(0, 0, 0.36), h * 0.42 + v(0, 0, 0.36), h * 0.44 + v(0, 0, 0.18), h * 0.23 + v(0, 0, 0.1)], 14), 0.028,
                8)
        t = p["drip"] % 1
        big = 0.062 * min(1.0, t / 0.45)
        fell = max(t - 0.45, 0) / 0.55
        with f.passing(move(*(tip + out * 0.03 - v(0, 0, 0.11 + 0.3 * fell * fell))), scale(big if t > 0.02 else NONE)):
            f.lathe("spirit", [(0.05, -1.0), (0.7, -0.7), (0.98, -0.1), (0.7, 0.5), (0.05, 1.8)], 12, crease=170)


def toward(aims):
    """The way a head looks, and what is up for it."""
    a, b, roll = (math.radians(q) for q in aims)
    way = v(-math.cos(a) * math.cos(b), -math.sin(a) * math.cos(b), math.sin(b))
    side = unit(np.cross((0, 0, 1), way))
    up = np.cross(way, side)
    return way, up * math.cos(roll) + side * math.sin(roll)


def worm_way(p):
    """The middle line of the pipe: turns round the middle line of the coil, however that is bent, and then the neck."""
    c = spline(p["axis"], 10)
    s = np.linspace(0, 1, len(c))
    m = np.array(frames(c, up=(1, 0, 0)))
    t = np.linspace(0, 1, 60)
    pick = lambda q: np.stack([np.interp(t, s, q[:, j]) for j in range(3)], 1)
    a = math.radians(p["phase"]) + (t - 1) * p["turns"] * TAU
    r = np.interp(t, s, c[:, 3])[:, None]
    coils = pick(c) + (pick(m[:, :3, 0]) * np.cos(a)[:, None] + pick(m[:, :3, 1]) * np.sin(a)[:, None]) * r
    way, _ = toward(p["aims"])
    head = np.array(p["head"], float)
    return curve(np.vstack([coils, np.array(p["neck"], float), [head], [head + way * 0.3]]), WAY) + PAN


def pipe(f, p):
    """The worm itself, green where it has long lain in water and at its joints. A swallow goes through it as a bulge."""
    path = worm_way(p)
    n = np.arange(WAY)
    where, size = p["gulp"]
    r = np.interp(n, (0, 60, 200, 250, WAY - 1), (0.27, 0.27, 0.235, 0.215, 0.235))
    r = r * (1 + size * np.exp(-(((n - (1 - where) * (WAY + 24) + 12) / 9.0) ** 2)))
    m = np.array(frames(path, up=(1, 0, 0)))
    k = 26
    a = np.linspace(0, TAU, k + 1)
    # The rows beside the edge of a stain wander, so that the edge is no straight cut
    edges = [(58, 6.0, 1)] + [(j + s * 5, 2.2, j + s) for j in JOINTS for s in (-1, 1)]
    rows = np.repeat(n[:, None].astype(float), k + 1, 1)
    for at, deep, seed in edges:
        rows += deep * (0.6 * np.sin(2 * a + seed * 1.7) + 0.4 * np.sin(5 * a + seed * 2.9)) * np.exp(-(((n - at) / (deep * 1.6)) ** 2))[:, None]
    rows = np.clip(rows, 0, WAY - 1)
    pick = lambda q: np.stack([np.interp(rows, n, q[:, j]) for j in range(3)], -1)
    pts = pick(path) + (pick(m[:, :3, 0]) * np.cos(a)[None, :, None] + pick(m[:, :3, 1]) * np.sin(a)[None, :, None]) * (
        np.interp(rows, n, r)[..., None])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    grid(f, "copper", pts, np.interp(rows, n, far), a * 0.24, 0.24)
    row = n[:-1].repeat(2 * k)
    tint(f, "patina", (row < 58) | np.any([np.abs(row + 0.5 - j) < 5 for j in JOINTS], axis=0))
    for j in JOINTS:
        with f.frame(m[j], scale(r[j], r[j], 1)):
            f.lathe("brass", [(1.0, -0.12), (1.36, -0.12), (1.36, -0.035), (1.18, -0.025), (1.18, 0.025), (1.36, 0.035), (1.36, 0.12), (1.0, 0.12)],
                24)
            for q in np.arange(6) / 6 * TAU:
                with f.frame(move(1.36 * math.cos(q), 1.36 * math.sin(q), 0)):
                    f.block("brass", (0.22, 0.3, 0.2), (0, 0, 0))
    # Rings on the water where the pipe comes out of it, and where they will be in a moment
    wet = np.nonzero(path[:, 2] < LEVEL)[0]
    at = path[wet[-1]] if len(wet) else PAN
    for i in range(3):
        q = (p["whirl"] * 3 + i) / 3 % 1
        ring = np.linspace(0, TAU, 41)
        rr = 0.3 + 0.34 * q
        x, y = at[0] - PAN[0] + rr * np.cos(ring), at[1] - PAN[1] + rr * np.sin(ring)
        far = np.maximum(np.hypot(x, y) / 1.3, 1)
        f.tube("froth", np.stack([PAN[0] + x / far, PAN[1] + y / far, np.full(41, LEVEL + 0.025)], 1), max(0.03 * math.sin(math.pi * q) ** 0.7, NONE),
            6, caps=False)
    return path


def loft(f, mat, rows, k=30, step=4, under=None, over=None):
    """A closed shape along z out of rows of (z, half the width, how far up, how far down); x is up.
    `under` and `over` are for what faces down or up."""
    q = np.maximum(spline(rows, step), (-9, 0.004, 0.004, 0.004))
    a = np.linspace(0, TAU, k + 1)
    c, s = np.cos(a), np.sin(a)
    x = np.where(c > 0, q[:, 2:3], q[:, 3:4]) * np.sign(c) * np.abs(c) ** 0.85
    pts = np.stack([x, q[:, 1:2] * np.sign(s) * np.abs(s) ** 0.85, np.repeat(q[:, :1], k + 1, 1)], -1)
    part = grid(f, mat, pts, q[:, :1], a * 0.4, 0.4)
    mid = np.repeat((np.tile(np.arange(k), len(q) - 1) + 0.5) / k * TAU, 2)
    if under:
        tint(f, under, np.cos(mid) < -0.42)
    if over:
        tint(f, over, np.cos(mid) > 0.42)
    return part


SKULL = ((-0.44, 0.25, 0.25, 0.25), (-0.26, 0.38, 0.38, 0.27), (0.06, 0.53, 0.47, 0.2), (0.4, 0.55, 0.42, 0.13), (0.78, 0.46, 0.33, 0.1),
    (1.12, 0.38, 0.27, 0.09),
         (1.38, 0.3, 0.22, 0.08), (1.53, 0.17, 0.13, 0.05), (1.56, 0.01, 0.01, 0.01))
JAW = ((-0.16, 0.2, 0.03, 0.14), (0.1, 0.42, 0.05, 0.21), (0.5, 0.45, 0.05, 0.2), (0.9, 0.37, 0.05, 0.16), (1.22, 0.28, 0.05, 0.12),
    (1.38, 0.15, 0.04, 0.07),
       (1.42, 0.01, 0.01, 0.01))


def fang(f, x, y, z, long, r=0.055, lean=0.0):
    """Down from the gum if `long` is above 0, otherwise up."""
    f.tube("fang", curve([(x, y, z), (x - long * 0.55, y, z + 0.03 + lean), (x - long, y, z - 0.05 + lean)], 9), [r, r * 0.8, 0.006], 10,
        up=(0, 0, 1))


def worm_eye(f, p, s):
    """A sight glass in a brass ring, with the slit of a snake in it. The lid is hammered copper."""
    lid = p["lids"][0 if s < 0 else 1]
    gx, gy = p["glance"]
    r = 0.285
    look = unit(v(0.1, s * 0.62, 0.84))
    with f.frame(aim((0.4, s * 0.33, 0.3), look, up=(1, 0, 0))):
        f.lathe("brass", [(0.2, -0.16), (0.36, -0.1), (0.375, -0.02), (0.33, 0.03), (0.26, 0.03)], 28)
        f.ball("eye", (0, 0, 0.02), r, 28)
        with f.frame(move(0, 0, 0.02), turn("y", gy), turn("x", gx)):
            f.ball("pupil", (0, 0, r * 0.84), (r * 0.7, r * 0.27, r * 0.24), 20)
            f.ball("glint", (r * 0.36, -r * 0.2, r * 0.93), (r * 0.15, r * 0.13, r * 0.08), 10)
        q = np.radians(np.linspace(-86, 86, 15))
        for upper, start, mat in ((True, 62 - 104 * min(max(lid, 0), 1), "copper2"), (False, -88 + 62 * p["squint"], "copper2")):
            b = math.radians(start) + np.radians(np.linspace(0, 150 if upper else -100, 14))
            rr = r * (1.13 if upper else 1.09)
            rows = np.stack([rr * np.cos(q)[None] * np.sin(b)[:, None], np.repeat(rr * np.sin(q)[None], 14, 0),
                rr * np.cos(q)[None] * np.cos(b)[:, None]], -1)
            with f.frame(move(0, 0, 0.02), turn("z", s * p["brow"] * (1 if upper else -0.3))):
                grid(f, mat, rows if upper else rows[:, ::-1], b[:, None] * rr, q[None] * rr, 0.3, seam=False)
                f.tube(mat, rows[0], 0.035 if upper else 0.025, 8)


def worm_head(f, p):
    """Sheet copper, riveted: skull and jaw, two sight glasses, nostrils of brass pipe, and a wing nut on top that holds it all together."""
    way, up = toward(p["aims"])
    gape = p["gape"]
    with f.frame(move(*PAN), aim(p["head"], way, up=up), move(0.02, 0, 0.36), turn("y", gape * 0.42)):
        loft(f, "copper", SKULL, under="maw")
        # A ring of brass where the pipe is screwed on
        with f.frame(turn("y", -gape * 0.42), move(-0.02, 0, -0.42)):
            f.lathe("brass", [(0.2, -0.1), (0.36, -0.1), (0.36, 0.0), (0.27, 0.02), (0.27, 0.08), (0.2, 0.08)], 28)
            for q in np.arange(8) / 8 * TAU:
                f.block("brass", (0.09, 0.1, 0.06), (0.31 * math.cos(q), 0.31 * math.sin(q), 0.03))
        for s in (-1, 1):
            worm_eye(f, p, s)
            with f.frame(aim((0.2, s * 0.15, 1.36), unit(v(0.75, s * 0.35, 0.5)), up=(0, 0, 1))):
                f.lathe("brass", [(0.05, -0.05), (0.095, 0.0), (0.1, 0.09), (0.125, 0.1), (0.125, 0.14), (0.07, 0.14), (0.06, 0.03), (0.01, 0.02)],
                    16)
            # Rivets along the lip
            q = spline(SKULL, 4)
            for z in (0.55, 0.75, 0.95, 1.15):
                f.rivets("copper2", [(0.02, s * (np.interp(z, q[:, 0], q[:, 1]) - 0.005), z)], 0.036, (0, s, 0))
            fang(f, -0.04, s * 0.25, 1.32, 0.34, 0.068, -0.03)
            for z, long in ((1.08, 0.14), (0.88, 0.13), (0.68, 0.12)):
                fang(f, -0.05, s * (np.interp(z, q[:, 0], q[:, 1]) - 0.08), z, long, 0.045)
        with f.frame(move(0.44, 0, -0.06), move(*p["off"]), turn("y", -14), aim((0, 0, 0), (1, 0, 0), up=(0, 0, 1)), turn("z", p["nut"])):
            f.lathe("steel", [(0.07, -0.1), (0.07, 0.42), (0.02, 0.44)], 14)
            f.lathe("brass", [(0.05, 0.0), (0.2, 0.0), (0.2, 0.08), (0.14, 0.12), (0.13, 0.3), (0.08, 0.31)], 20)
            for s in (-1, 1):
                with f.frame(aim((0, s * 0.12, 0.17), (1, 0, 0), up=(0, 0, 1)), scale(1, -s, 1)):
                    # x is up along the bolt, y out to the side
                    f.plate("brass", [(-0.09, 0), (-0.05, 0.2), (0.08, 0.36), (0.27, 0.43), (0.42, 0.36), (0.45, 0.22), (0.34, 0.1), (0.12, 0.0)],
                        0.1)
        # The jaw and what lies in it
        with f.frame(move(-0.1, 0, 0.02), turn("y", -gape * 1.42)):
            loft(f, "copper", JAW, over="maw")
            for s in (-1, 1):
                with f.frame(aim((0.06, s * 0.36, 0.0), (0, s, 0))):
                    f.lathe("brass", [(0.02, 0.0), (0.17, 0.0), (0.17, 0.12), (0.12, 0.16), (0.02, 0.17)], 18)
                fang(f, 0.03, s * 0.2, 1.2, -0.17, 0.05)
                for z in (0.95, 0.72):
                    fang(f, 0.03, s * 0.29, z, -0.1, 0.04)
            out, curl = p["tongue"]
            long = 0.55 + 1.15 * out
            t = np.linspace(0, 1, 16)
            x = 0.1 + 0.1 * np.sin(math.pi * t) - 0.1 * t + curl * 0.42 * t**2.2
            f.tube("tongue", np.stack([x, 0 * t, 0.25 + long * t], 1), 0.075 - 0.02 * t, 10, flat=0.6, up=(1, 0, 0))
            for s in (-1, 1):
                q = np.linspace(0, 1, 8)
                f.tube("tongue", np.stack([x[-1] + curl * 0.28 * q + 0.05 * q, s * (0.02 + 0.13 * q), 0.22 + long + (0.02 + 0.24 * out) * q], 1),
                    0.05 - 0.042 * q, 8)


NOSE = (-3.05, -0.4, 3.98)  # where its breath leaves it at rest
FUMES = ((*NOSE, -0.5, 0.45, 150), (*NOSE, -0.4, 0.75, 130), (0.62, 0.55, 1.35, 0.25, 1.1, 70))


def fumes(f, p):
    for i, (x, y, z, right, up, lean) in enumerate(FUMES):
        age, size = p["steam"][i] if i < len(p["steam"]) else (0.0, 0.0)
        far = 1 - (1 - age) ** 1.6
        wisp(f, SHEET, drift(SHEET, (x, y, z), right * far, up * far), size, age, seed=i + 3, lean=lean)


def worm(**change):
    p = {**WORM, **change, "brim": 1.08}
    f = Wash()
    f.live = p["live"] > 0
    tub(f, p)
    outlet(f, p)
    pipe(f, p)
    worm_head(f, p)
    drops(f, p)
    fumes(f, p)
    return f


def puffs(phase):
    return tuple(((phase + off) % 1.0, size) for off, size in ((0.2, 0.3), (0.7, 0.26), (0.45, 0.3)))


def sprung(axis, k, lean=(0.0, 0.0)):
    """The coil pressed together or drawn out by the factor `k`, and leaning."""
    low = axis[1][2]
    return tuple((x + lean[0] * j / 6, y + lean[1] * j / 6, low + (z - low) * k if j > 1 else z, r * (1 + (1 - k) * 0.12 * j / 6)) for j,
        (x, y, z, r) in enumerate(axis))


def worm_idle(i):
    """It breathes like the spring it is, and swallows: a bulge goes round and round down the coils, and a drop falls into the can."""
    q = i / 24
    w = q * TAU
    s, late, later = math.sin(w), math.sin(w - 0.7), math.sin(w - 1.4)
    axis = sprung(WORM["axis"], 1 + 0.035 * s, (0.05 * late, 0.0))
    lift = 0.035 * s * 2.2
    neck = tuple((x + 0.05 * late + 0.02 * j * later, y, z + lift * (1 - j * 0.1) + 0.02 * j * late) for j, (x, y, z) in enumerate(WORM["neck"]))
    x, y, z = WORM["head"]
    flick = max(math.sin(w * 2 + 0.6), 0.0) ** 0.7
    return dict(
        axis=axis, neck=neck, head=(x + 0.05 * late + 0.08 * later, y, z + lift * 0.5 + 0.07 * late),
        aims=(33.0 + 2.0 * later, -16.0 + 2.5 * late, 0.0),
        gape=9.0 + 2.0 * late, tongue=(0.3 + 0.7 * flick, 0.5 * math.sin(w * 4 + 1.0) * flick), lids=(0.12 + 0.04 * later,) * 2,
        gulp=(q, 0.62 * math.sin(math.pi * q) ** 0.35), drip=q + 0.5, wag=0.6 * math.sin(w * 2 + 0.4), whirl=q, dye=(0.02 * s, 0.02 * late, 0.0),
        steam=puffs(q),
    )


def worm_strike(i):
    """It is pressed down into the tub like a spring, all coils on each other, and let go. The jaws are open when it arrives, and then they shut."""
    press = dict(
        axis=((0, 0, 0.45, 0.93), (0, 0, 0.7, 0.96), (0.02, 0, 0.95, 0.98), (0.05, 0, 1.25, 0.98), (0.1, 0, 1.55, 0.95), (0.16, 0, 1.85, 0.88),
        (0.24, 0, 2.12, 0.78)),
        neck=((1.12, 0.14, 2.45), (1.05, 0.42, 2.95), (0.6, 0.45, 3.3), (0.1, 0.28, 3.32)),
        head=(-0.28, 0.06, 3.16), aims=(30.0, -8.0, 0.0), gape=3.0, lids=(0.45, 0.45), brow=24.0, tongue=(0.0, 0.0), dye=(-0.05, 0.0, 0.16),
        nut=-40.0, wag=1.0,
    )
    leap = dict(
        axis=((0, 0, 0.45, 0.93), (-0.02, 0, 0.95, 0.88), (-0.08, 0, 1.6, 0.78), (-0.2, 0, 2.25, 0.66), (-0.38, 0, 2.9, 0.54), (-0.62, 0, 3.5, 0.44),
        (-0.95, 0, 4.0, 0.34)),
        neck=((-0.72, 0.16, 4.3), (-0.95, 0.3, 4.6), (-1.35, 0.28, 4.62), (-1.7, 0.18, 4.4)),
        head=(-1.98, 0.08, 4.08), aims=(24.0, -30.0, 0.0), gape=30.0, lids=(0.0, 0.0), brow=20.0, tongue=(0.4, 0.5), dye=(0.06, 0.0, 0.05), nut=60.0,
        wag=-0.8,
    )
    land = dict(
        axis=((0, 0, 0.45, 0.93), (-0.06, 0, 0.95, 0.86), (-0.25, 0, 1.55, 0.74), (-0.6, 0, 2.05, 0.62), (-1.05, 0, 2.42, 0.52),
        (-1.55, 0, 2.66, 0.42), (-2.06, 0, 2.78, 0.32)),
        neck=((-2.12, 0.12, 3.06), (-2.36, 0.2, 3.18), (-2.6, 0.14, 3.08), (-2.72, 0.08, 2.98)),
        head=(-2.81, 0.02, 2.88), aims=(26.0, -14.0, 0.0), gape=40.0, lids=(0.0, 0.0), brow=24.0, tongue=(0.7, -0.4), dye=(0.1, 0.0, 0.0), nut=160.0,
        wag=0.6,
    )
    snap = {**land, "gape": 1.0, "tongue": (0.0, 0.0), "aims": (28.0, -24.0, 0.0), "lids": (0.25, 0.25), "head": (-2.8, 0.02, 2.8),
        "dye": (0.05, 0.0, 0.05)}
    back = dict(
        axis=sprung(WORM["axis"], 1.09, (0.26, 0.0)),
        neck=((1.14, 0.12, 3.82), (0.86, 0.4, 4.34), (0.3, 0.38, 4.64), (-0.24, 0.2, 4.64)),
        head=(-0.64, 0.0, 4.46), aims=(35.0, -6.0, 0.0), gape=4.0, lids=(0.2, 0.2), tongue=(0.1, 0.0), dye=(-0.06, 0.0, 0.0), nut=300.0, wag=-0.4,
    )
    low = dict(
        axis=sprung(WORM["axis"], 0.94),
        neck=tuple((x, y, z - 0.12) for x, y, z in WORM["neck"]),
        head=(-0.96, -0.02, 4.28), aims=(33.0, -20.0, 0.0), dye=(0.03, 0.0, 0.0), nut=350.0,
    )
    first = min(max((i - 3.5) / 6, 0), 1)
    # The breath of the rest comes back with the head
    here = max(1 - i / 2, (i - 11) / 2, 0.0)
    return play(
        i,
        WORM_START,
        [(0, {}), (2, press), (3.4, press), (5, leap), (7, land), (7.6, land), (8.4, snap), (9, snap), (10.8, back), (12, low), (13, {"nut": 360.0})],
        live=min(i, 13 - i),
        whirl=i / 13 % 1,
        drip=0.5 + (i / 13 % 1),
        gulp=(i / 13 % 1, 0.0),
        steam=tuple((age, size * min(here, 1)) for age, size in puffs(i / 13 % 1)),
        splash=((-0.45, -0.3, 1.3, first, 1.25), (0, 0, 0, 0, 0)),
    )


def worm_hit(i):
    """The blow runs down the coils as down a struck spring; the wing nut flies round, and cold water goes over the edge."""
    knock = dict(
        axis=((0, 0, 0.45, 0.93), (0.02, 0, 0.85, 0.93), (0.1, 0, 1.3, 0.91), (0.28, 0, 1.76, 0.86), (0.5, 0, 2.18, 0.79), (0.72, 0, 2.56, 0.69),
        (0.92, 0, 2.9, 0.58)),
        neck=((1.56, 0.12, 3.28), (1.52, 0.38, 3.86), (1.08, 0.42, 4.28), (0.52, 0.28, 4.42)),
        head=(0.1, 0.05, 4.36), aims=(44.0, 3.0, -14.0), gape=20.0, lids=(0.72, 0.8), squint=0.9, brow=-16.0, tongue=(0.8, 0.9), nut=280.0,
        dye=(-0.1, 0.03, 0.1), wag=1.6,
    )
    over = dict(
        axis=((0, 0, 0.45, 0.93), (0, 0, 0.85, 0.93), (-0.05, 0, 1.28, 0.91), (-0.12, 0, 1.72, 0.86), (-0.2, 0, 2.12, 0.79), (-0.26, 0, 2.5, 0.69),
        (-0.3, 0, 2.84, 0.58)),
        neck=((0.42, 0.1, 3.34), (0.16, 0.36, 3.88), (-0.4, 0.34, 4.24), (-0.9, 0.16, 4.24)),
        head=(-1.28, -0.04, 4.04), aims=(28.0, -26.0, 6.0), gape=5.0, lids=(0.5, 0.55), squint=0.5, brow=6.0, tongue=(0.1, 0.0), nut=560.0,
        dye=(0.09, 0.04, 0.0), wag=-1.0,
    )
    t = i / 7 if i < 7 else 0.0
    return play(
        i,
        WORM_START,
        [(0, {}), (1, knock), (2, knock), (4, over), (7, {"nut": 720.0})],
        live=min(i, 7 - i),
        whirl=i / 7 % 1,
        drip=0.5 + (i / 7 % 1),
        gulp=(i / 7 % 1, 0.0),
        steam=tuple((age, size * (1 - min(i, 7 - i) / 3 if min(i, 7 - i) < 3 else 0)) for age, size in puffs(i / 7 % 1)),
        spill=t,
        splash=((-1.3, -0.6, 1.4, t, 1.2), (0.3, -0.4, 1.4, t, 0.8)) if t else WORM["splash"],
    )


def worm_fall(i):
    """The spring has lost its temper. It sways, tips over the edge of the tub, and one coil after the other follows, as a spring goes down stairs.
    On the heap lies the head; the wing nut comes off, and the last drop falls."""
    jolt = dict(
        axis=((0, 0, 0.45, 0.93), (0.02, 0, 0.85, 0.93), (0.08, 0, 1.3, 0.91), (0.22, 0, 1.78, 0.86), (0.4, 0, 2.24, 0.79), (0.58, 0, 2.66, 0.69),
        (0.75, 0, 3.02, 0.58)),
        neck=((1.42, 0.12, 3.42), (1.32, 0.38, 3.98), (0.84, 0.42, 4.38), (0.28, 0.28, 4.5)),
        head=(-0.14, 0.05, 4.42), aims=(42.0, 0.0, -10.0), gape=24.0, lids=(0.0, 0.0), brow=-24.0, tongue=(0.7, 0.6), dye=(-0.06, 0.0, 0.05),
        nut=200.0, wag=1.0,
    )
    sway = dict(
        axis=((0, 0, 0.45, 0.93), (0, 0, 0.9, 0.92), (-0.04, 0.02, 1.45, 0.88), (-0.14, 0.05, 2.05, 0.8), (-0.34, 0.1, 2.6, 0.72),
        (-0.64, 0.18, 3.05, 0.64), (-1.02, 0.28, 3.3, 0.56)),
        neck=((-0.6, 0.35, 3.78), (-0.92, 0.55, 4.1), (-1.45, 0.52, 4.15), (-1.86, 0.4, 3.85)),
        head=(-2.02, 0.3, 3.46), aims=(38.0, -52.0, 0.0), gape=14.0, lids=(0.42, 0.55), brow=-20.0, tongue=(0.6, -0.9), dye=(0.07, 0.02, 0.05),
        nut=360.0, wag=-0.4,
    )
    tip = dict(
        axis=((0, 0, 0.45, 0.93), (-0.04, 0.02, 1.0, 0.88), (-0.26, 0.08, 1.7, 0.74), (-0.72, 0.22, 2.2, 0.62), (-1.32, 0.4, 2.3, 0.56),
        (-1.86, 0.56, 1.95, 0.55), (-2.16, 0.64, 1.42, 0.55)),
        neck=((-2.2, 0.95, 1.36), (-2.66, 0.9, 1.44), (-2.8, 0.5, 1.42), (-2.62, 0.14, 1.34)),
        head=(-2.36, -0.06, 1.2), aims=(48.0, -18.0, 12.0), gape=16.0, lids=(0.6, 0.72), brow=-18.0, tongue=(0.4, -0.2), dye=(0.09, 0.02, 0.1),
        nut=700.0, wag=0.0,
    )
    heap = dict(
        axis=((0.02, 0, 0.45, 0.9), (0.0, 0.02, 1.0, 0.8), (-0.3, 0.1, 1.7, 0.58), (-0.86, 0.26, 2.12, 0.52), (-1.56, 0.46, 1.98, 0.54),
        (-2.02, 0.6, 1.22, 0.6), (-2.1, 0.64, 0.36, 0.62)),
        neck=((-2.1, 1.25, 0.62), (-2.7, 1.1, 0.88), (-2.86, 0.6, 1.08), (-2.66, 0.18, 1.12)),
        head=(-2.38, -0.06, 1.06), aims=(54.0, -10.0, 8.0), gape=9.0, lids=(1.0, 1.04), brow=-10.0, off=(0.24, 0.0, 0.0), tongue=(0.35, -0.55),
        dye=(0.0, 0.0, 0.0), nut=900.0, wag=0.0,
    )
    bump = {**heap, "head": (-2.38, -0.06, 1.24), "aims": (52.0, 0.0, 4.0), "gape": 16.0, "dye": (-0.05, 0.0, 0.0),
            "axis": tuple((x, y, z + dz, r) for (x, y, z, r), dz in zip(heap["axis"], (0, 0, 0.05, 0.12, 0.12, 0.08, 0.05)))}
    t = min(max((i - 6) / 7, 0.0), 1.0)
    return play(
        i,
        WORM_START,
        [(0, {}), (2, jolt), (3, jolt), (6, sway), (9, tip), (10.6, heap), (12, bump), (13.4, heap), (15, heap)],
        live=i,
        whirl=min(i, 9) / 15,
        drip=0.5 + 0.49 * min(i / 8, 1),
        gulp=(0.0, 0.0),
        steam=tuple((age, size if age > i / 15 else 0.0) for age, size in puffs(i / 15)),
        splash=((-1.4, 0.2, 1.4, t, 1.0), (0, 0, 0, 0, 0)),
    )


WORM_START = {**WORM, **worm_idle(0)}
SPIRIT = {
    "copper": stuff((250, 142, 78), (98, 32, 12), 1.0, 0.42),
    "copper2": stuff((226, 108, 58), (88, 26, 10), 1.0, 0.4),
    "patina": stuff((92, 190, 160), (14, 66, 58), 1.0, 0.4),
    "stave": stuff((204, 150, 92), (74, 42, 18), 1.0, 0.55),
    "stave2": stuff((178, 124, 78), (66, 36, 18), 1.0, 0.55),
    "hoop": stuff((132, 142, 174), (26, 28, 46), 1.0, 0.5),
    "dye": stuff((92, 168, 206), (14, 54, 88), 1.0, 0.2),
    "froth": stuff((220, 244, 250), (40, 90, 120), 0.6, 0.0, 0.0),
    "spirit": stuff((255, 232, 140), (120, 84, 20), 0.9, 0.0, 0.6),
    "eye": stuff((255, 240, 150), (130, 84, 10), 0.8, 0.0, 0.8, True),
    "pupil": stuff((24, 16, 24), (10, 6, 12), 1.0, 0.0, 0.6),
    "glint": stuff((255, 255, 250), (90, 90, 100), 0.2, 0.0, 0.0, True),
    "fang": stuff((255, 246, 220), (96, 70, 40), 0.6, 0.0, 0.8),
    "maw": stuff((120, 30, 44), (40, 6, 16), 1.0, 0.3, 0.8),
    "tongue": stuff((236, 62, 74), (96, 10, 24), 1.0, 0.0, 0.8),
}
FOES["wraith_worm"] = dict(make=worm, clips=dict(idle=worm_idle, hit=worm_hit, strike=worm_strike, fall=worm_fall), **VIEW, room=(130, 34, 40),
    stuffs=SPIRIT)
