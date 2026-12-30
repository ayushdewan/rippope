"""The Dye Copper, awake: a washerwoman made of the wet cloth itself, bent over her pan and stirring it. The hood is a fold with nothing in it but
two small lights, and the arms are lengths of cloth wrung round the dyer's stick. When she strikes she goes into the pan and comes out of it as a
wave with five wet ends.

There is one body of cloth. `body` is its way from the hem to the mouth of the hood, with how wide and how thick it is at each of nine places, and
woman and wave are two sets of these numbers. Folds are fixed to the cloth, so they go where it goes. Colors are only in the stuffs at the end.
"""

from __future__ import annotations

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


def lights(f, cl, p):
    """Two small lights where a face would be."""
    z = cl.z[-1]
    side = unit(np.cross(z, (0, 0, 1)))
    up = np.cross(side, z)
    t = p["soul"]
    # They stay behind when the hood falls away under them
    c = cl.c[-1] - z * 0.1 + up * 0.03
    c = c + (v(*WOMAN[-1][:3]) + v(-0.1, -0.2, 0.1) - c) * min(t * 3, 1)
    for s in (-1, 1):
        # On their way out they rise and go round each other
        away = v(0.12 * math.sin(t * 7 + s), 0.0, 0) * min(t * 3, 1) + v(-0.35, -0.3, 1.6) * t**0.7 + side * s * 0.12 * math.sin(t * 9) * t
        with f.frame(aim(c + side * s * 0.17 + away, z, up=up + side * s * 0.45), scale(max(p["lit"] * (1 + 0.7 * min(t * 3, 1)), NONE))):
            with f.frame(scale(max(1 - 5 * t, NONE))):
                f.ball("halo", (0, 0, -0.03), (0.132, 0.11, 0.03), 20)
            f.ball("light", (0, 0, 0), (0.095, 0.075, 0.06), 16)
            f.ball("spark", (0, 0, 0.04), (0.06, 0.045, 0.03), 10)


def shawl(f, cl):
    """A second length of cloth over the shoulders, and where its three ends begin."""
    s = np.linspace(0, 1, 26)[:, None]
    a = np.linspace(0, TAU, K + 1)[None, :]
    # The ends are at the back and to both sides of it; in front it is open to the neck
    back = (a - 1.5 * math.pi) / math.pi  # 0 behind, -0.5 the near side
    low = 0.5 + 0.13 * np.abs(back) ** 1.4 - 0.05 * np.maximum(np.cos(back * math.pi * 3.1), 0) ** 2
    low = np.where(np.abs(back) > 0.9, 0.66, low)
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


def tail(f, at, offsets):
    """One of the three ends of the shawl."""
    path = spline(offsets, 9) + at
    n = len(path)
    s = np.linspace(0, 1, n)
    strand(f, "cloth", path, np.interp(s, (0, 0.2, 0.7, 0.94, 1), (0.24, 0.32, 0.29, 0.2, 0.03)), 0.32, 3, 0.2, 0.1 * s, 36, True, 0.72)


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


def wraith(vessel=copper, **change):
    p = {**REST, **change}
    f = Wash()
    f.live = p["live"] > 0
    vessel(f, p)
    stick(f, *p["stick"])
    cl = Cloth(p["body"], p["flare"])
    gown(f, cl)
    lights(f, cl, p)
    cord(f, cl)
    ends = shawl(f, cl)
    pegs(f, cl)
    for at, offsets in zip(ends, p["tails"]):
        tail(f, at, offsets)
    arm(f, cl, p, -1)
    arm(f, cl, p, 1)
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
            PAN + out * r + v(0, 0, z)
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
