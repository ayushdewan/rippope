"""The Barmy King: barm is the foam on beer, and it makes one barmy. A tall fermenting vat of oak whose foam never stops rising. It stands on him as a
tower of hair with a crown afloat on it, hangs over his eyes until he blows it away, and runs down his front as a beard. His scepter is the brewer's
thermometer; he holds it upside down, so that it always reads fever.

The vat is made of single staves, which the hoops keep together: `warp` gives it breath, twist and slump, and what is painted on it goes along. The foam is
a heap of lumps, each with a place and a size of its own.
"""

from __future__ import annotations

import math

import numpy as np

from copper import SHEET, VIEW, arch, at, band, bent, glove, oval, posed, shown, wrapped
from kit import TAU, aim, curve, frames, move, scale, stuff, turn, unit, v
from steam import drift, wisp
from still import play, through
from wraith import Wash, spline

NONE = 1e-4
HIGH = 3.9  # of the staves
SIDE = [(1.34, 0.0), (1.33, 0.8), (1.28, 1.8), (1.21, 2.8), (1.12, HIGH)]  # radius and height
CHIN = 1.72  # how high the beard begins
HOOPS = (0.3, 0.92, 1.56, 3.66)

REST = dict(
    foot=(0.42, 0.0, 0.95),  # the middle of the bottom of the vat
    pan=56.0,  # which way he looks: from the hero toward the viewer
    lean=-2.0,
    roll=0.0,
    puff=0.0,  # breath
    thin=0.0,  # how far the staves have closed in
    twist=0.0,  # degrees from the bottom to the top
    loose=0.0,  # how far every stave goes its own way
    slump=(0.0, 0.0),  # how far the top hangs over, to the hero and to the viewer
    foam=1.0,  # how much of it there is: 0 is bald
    swell=0.0,  # turns of its breathing
    wobble=(0.0, 0.0),  # of the tower: to the right and toward the viewer
    fringe=0.25,  # how far it hangs over the eyes; below 0 it is blown up
    locks=1.0,  # what is left at his cheeks
    # The beard from the chin down: right as seen, away, up
    beard=((0.0, 0.0, 0.0), (-0.12, -0.2, -0.5), (-0.1, -0.24, -1.05), (0.02, -0.2, -1.6), (-0.2, -0.24, -2.0), (-0.55, -0.24, -1.85)),
    fat=1.0,
    crown=(0.0, 0.0, 0.0),  # right, away, up from where it floats
    tilt=(-9.0, 5.0),  # degrees that it lies over to the right, and toward the viewer
    lids=(0.0, 0.16),  # the far eye and the near one: 0 open, 1 shut
    glance=((-0.35, -0.1), (-0.5, 0.25)),  # the pupils, which do not agree
    brow=(0.0, 0.0),  # lifted
    mouth=(0.6, 0.42, 0.26),  # half as wide, how far open, how far the corners are drawn up
    teeth=1.0,
    pant=0.0,  # turns of the drops that run down
    drops=1.0,
    far=(-1.95, -0.2, 2.62),  # the hand with the scepter
    rod=(92.0, 4.0),  # which way that points: 90 is up, 180 to the hero; and toward the viewer
    hold=0.0,  # how far up on it he has it
    fever=0.55,
    lost=(-2.3, -0.7, 0.2, 0.0),  # where the scepter is when he has let go of it, and 0..1 whether he has
    near=(0.62, 1.52, 1.12),  # the other hand on his hip: forward, near, up from the bottom of the vat
    loose_hand=0.0,  # 1 when that is at `rest_at` in the room
    rest_at=(1.9, -1.2, 2.0),
    back=(0.5, 0.6, 0.6),
    grip=(1.0, 0.5),
    feet=((0.98, -0.52), (-0.3, 0.42)),
    toes=(0.0, 0.0),
    up=(0.0, 0.0),
    hoops=(0.0, 0.0, 0.0, 0.0),  # how far each has slid down, 1 is the floor
    rock=(0.0, 0.0, 0.0, 0.0),  # degrees that it lies askew
    puddle=0.0,
    flecks=(),  # lumps that fly: right, away, up, size
    live=0.0,
    steam=(),
)


def stand(p):
    return move(*p["foot"]) @ posed(p["pan"], p["lean"], p["roll"])


def warp(p):
    """What happens to all of the vat together."""
    m = posed(p["pan"], 0, 0)[:3, :3].T
    over = m @ v(-p["slump"][0], -p["slump"][1], 0)

    def go(q):
        a, r, u = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1]), np.clip(q[:, 2] / HIGH, 0, 1.2)
        belly = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8
        r = r * (1 + 0.1 * p["puff"] * belly - p["thin"] * (0.1 + 0.14 * belly))
        a = a + math.radians(p["twist"]) * u
        low = 1 - 0.1 * np.linalg.norm(p["slump"]) * u
        return np.stack([r * np.cos(a) + over[0] * u**1.6, r * np.sin(a) + over[1] * u**1.6, q[:, 2] * low], 1)

    return go


def radius(z):
    return np.interp(z, [q[1] for q in SIDE], [q[0] for q in SIDE])


# ---------------------------------------------------------------------------------------------------------------------
# Oak and iron
# ---------------------------------------------------------------------------------------------------------------------
STAVES = 22


def staves(f, p):
    """Every stave is a board of its own, so that they can fall out with each other."""
    rng = np.random.default_rng(5)
    z = np.linspace(0, HIGH, 10)
    for i in range(STAVES):
        a0, a1, mat = i / STAVES * TAU, (i + 1) / STAVES * TAU, ("oak", "oak2", "oak", "oak3")[rng.integers(4)]
        out, side, drop = rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 1)
        front = max(math.cos((a0 + a1) / 2), 0.0)  # those that carry the face stay together
        out = out * (1 - front) * 0.24 * p["loose"]
        u = z / HIGH
        r = radius(z) + out * u + 0.012 * ((i * 7) % 3 - 1)
        turned = side * 0.1 * p["loose"] * (1 - front) * u
        h = z - (0.5 - 0.3 * front) * drop * p["loose"] * u
        g = 0.012
        cols = [(r, a0 + g), (r * 1.004, (a0 + a1) / 2), (r, a1 - g), (r - 0.13, a1 - g), (r - 0.13, a0 + g)]
        pts = np.stack([np.stack([c * np.cos(a + turned), c * np.sin(a + turned), h], 1) for c, a in cols], 1)
        k, tri = len(cols), []
        for n in range(len(z) - 1):
            for j in range(k):
                q, w = n * k + j, n * k + (j + 1) % k
                tri += [(q, w, q + k), (w, w + k, q + k)]
        top = (len(z) - 1) * k
        tri += [(0, j + 1, j) for j in range(1, k - 1)] + [(top, top + j, top + j + 1) for j in range(1, k - 1)]
        f.add(mat, pts.reshape(-1, 3), tri, grain=(0, 0, 1))
    k = 0.3 * p["loose"]
    f.lathe("maw", [(1.2 - k, 0.06), (1.14 - k, 1.8), (1.0 - k, HIGH - 0.35)], 40)
    f.lathe("oak3", [(1.22, 0.03), (0.05, 0.02)], 36)


def pate(f, p):
    """What is under the foam: the head of the vat, polished, with three hairs."""
    f.lathe("pate", [(1.02, HIGH - 0.4), (1.02, HIGH - 0.12), (0.95, HIGH + 0.06), (0.75, HIGH + 0.24), (0.45, HIGH + 0.36), (0.06, HIGH + 0.4)], 40, crease=80)
    for k, (a, h) in enumerate(((-0.4, 0.34), (0.0, 0.42), (0.45, 0.32))):
        bald = 1 - min(p["foam"], 1.0)
        f.tube("wire", curve([(0.1 * k - 0.1, 0, HIGH + 0.36), (0.1 * k - 0.1 + 0.1 * a, 0.12 * a, HIGH + 0.4 + h * 0.6 * bald),
                              (0.1 * k + 0.02 + 0.2 * a, 0.3 * a, HIGH + 0.4 + h * bald)], 10), 0.022, 6)


def hoop(f, p, m, k, bend):
    """Flat iron with a gilt rivet where it is joined. Slid down it lies on the floor, on those that came before."""
    z, down, rock = HOOPS[k], min(max(p["hoops"][k], 0.0), 1.0), p["rock"][k]
    r = float(radius(z))
    on = bend(np.array([[r * math.cos(a), r * math.sin(a), z] for a in np.linspace(0, TAU, 12, endpoint=False)]))
    mid = on.mean(0)
    size = np.linalg.norm(on[:, :2] - mid[:2], axis=1).mean() / r
    here = m @ move(*mid)
    # On the way down it is iron again and as wide as it was forged
    floor = move(m[0, 3] + (0.1, -0.12, 0.08, -0.05)[k], m[1, 3] + (0.0, 0.1, -0.08, 0.05)[k], (0.1, 0.24, 0.38, 0.5)[k]) @ posed(p["pan"], 0, 0)
    way = here.copy()
    way[:3, 3] = here[:3, 3] * (1 - down) + floor[:3, 3] * down
    q = here[:3, :3] * (1 - down) + floor[:3, :3] * down
    way[:3, :3] = np.linalg.qr(q)[0] * np.sign(np.diag(np.linalg.qr(q)[1]))
    size = size * (1 - down) + (1.0 + 0.04 * k) * down
    with f.frame(way @ turn("x", rock) @ turn("y", rock * 0.6), scale(size, size, 1)):
        f.lathe("hoop", [(r - 0.01, -0.09), (r + 0.05, -0.085), (r + 0.045, 0.085), (r - 0.02, 0.09), (r - 0.02, -0.09)], 56, crease=40)
        for a in (38, 47, -60, -69, 150):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            f.rivets("gilt", [((r + 0.045) * c, (r + 0.045) * s, 0)], 0.055, (c, s, 0))


def leg(f, p, m, s, foot, toe, up):
    """Turned like the leg of a stool, and bandy, in a shoe with a buckle and a red heel."""
    x, y = foot
    shoe = move(x, y, up) @ posed(p["pan"] + s * 22, 0, 0)
    d = (0.55, 0, 0) if toe > 0 else (-0.25, 0, 0)
    shoe = shoe @ move(*d) @ turn("y", toe) @ move(*(-q for q in d))
    ankle, hip = at(shoe, 0, 0, 0.42), at(m, 0.0, s * 0.72, 0.05)
    knee = bent(hip, ankle, 0.4, 0.36, m[:3, 0] * 0.35 + m[:3, 1] * s)
    for a, b, prof in ((hip, knee, [(0.3, -0.05), (0.34, 0.15), (0.2, 0.45), (0.15, 0.7), (0.2, 0.85), (0.19, 1.0)]),
                       (knee, ankle, [(0.19, 0.0), (0.24, 0.2), (0.22, 0.45), (0.13, 0.8), (0.14, 1.0)])):
        n = np.linalg.norm(b - a)
        with f.frame(aim(a, b - a)):
            f.lathe("oak2", [(r, t * n) for r, t in prof], 20)
    f.ball("brass", knee, 0.215, 18)
    with f.frame(shoe):
        side = [(-0.3, -0.16), (-0.2, -0.27), (0.25, -0.29), (0.6, -0.22), (0.78, 0.0), (0.6, 0.22), (0.25, 0.29), (-0.2, 0.27), (-0.3, 0.16)]
        f.plate("sole", [(q, w) for q, w in side], 0.08, 0.13)
        f.block("lake", (0.26, 0.4, 0.16), (-0.13, 0, 0.08), 0.03)
        f.ball("shoe", (0.3, 0, 0.2), (0.48, 0.28, 0.2), 22)
        f.lathe("shoe", [(0.26, 0.14), (0.28, 0.3), (0.24, 0.42), (0.18, 0.44)], 22)
        f.lathe("brass", [(0.17, 0.4), (0.24, 0.41), (0.24, 0.49), (0.17, 0.5)], 20)
        with f.frame(move(0.3, 0, 0.38) @ turn("y", 24)):
            f.plate("gilt", [(0.17, -0.17), (0.17, 0.17), (-0.17, 0.17), (-0.17, -0.17)], 0.06, 0.03)
            f.plate("shoe", [(0.1, -0.1), (0.1, 0.1), (-0.1, 0.1), (-0.1, -0.1)], 0.02, 0.065)


# ---------------------------------------------------------------------------------------------------------------------
# The face
# ---------------------------------------------------------------------------------------------------------------------
def eyes(f, p):
    """On a sheet laid round the vat. One is larger than the other, and neither cares what the other looks at."""
    for s, x, z, wide, high, dot in ((-1, -0.44, 3.05, 0.39, 0.45, 0.12), (1, 0.46, 2.99, 0.35, 0.39, 0.155)):
        lid, (gx, gy), lift = p["lids"][0 if s < 0 else 1], p["glance"][0 if s < 0 else 1], p["brow"][0 if s < 0 else 1]
        with f.frame(move(x, z, 0)), f.turning("z", 0, lit=move(0, -0.5, 3.0)):  # out of the shade of the foam
            f.plate("deep", oval(wide + 0.045, high + 0.045), 0.04, 0.03)
            f.plate("white", oval(wide, high), 0.03, 0.06)
            q, w = gx * (wide - dot) * 0.85, gy * (high - dot) * 0.85
            f.plate("pupil", oval(dot, dot * 1.15, 18, q, w), 0.02, 0.085)
            f.plate("white", oval(dot * 0.3, dot * 0.35, 10, q + dot * 0.35, w + dot * 0.4), 0.012, 0.102)
            xs = np.linspace(-1, 1, 15) * (wide + 0.045)
            top = (high + 0.045) * np.sqrt(np.maximum(1 - np.linspace(-1, 1, 15) ** 2, 0)) + 0.008
            edge = np.clip((high + 0.045) * (1 - 2 * min(max(lid, 0.0), 1.0)) + 0 * xs, -top, top)
            band(f, "oak3", xs * 1.02, edge, top + 0.01, 0.12, 0.05)
            band(f, "deep", xs * 1.02, np.maximum(edge - 0.04, -top - 0.02), edge + 0.012, 0.128, 0.03)
            f.tube("oak3", curve([(-wide * 0.9, -high * 0.8, 0.04), (0, -high * 1.28, 0.07), (wide * 0.9, -high * 0.8, 0.04)], 12), 0.03, 8)


def mouth(f, p):
    """A grin that is too wide, and a staff of teeth of which one has gone."""
    w, wide_open, c = p["mouth"]
    t = np.linspace(-1, 1, 21)
    s = np.sqrt(np.maximum(1 - t * t, 0)) ** 0.8
    mid = c * (np.abs(t) ** 2.2 - 0.35)
    top, low = mid + 0.3 * wide_open * s, mid - 0.75 * wide_open * s
    with f.frame(move(0, 2.13, 0)), f.turning("z", 0, lit=move(0, -0.5, 2.0)):
        band(f, "lip", t * (w + 0.07), low - 0.06, top + 0.05, 0.035, 0.04)
        band(f, "mouth", t * w, low, top, 0.06, 0.03)
        band(f, "tongue", t * w * 0.62, low + 0.02, low + 0.02 + 0.3 * wide_open * s, 0.075, 0.03)
        n = 7
        for i in range(n):
            a, b = (np.interp((i + e) / n, (0, 1), (-0.86, 0.86)) for e in (0.06, 0.94))
            ya, yb = np.interp((a, b), t, top)
            la, lb = np.interp((a, b), t, low)
            deep = 0.17 * p["teeth"] * (0.05 if i == 4 else 1.0) * min(wide_open * 3, 1) + 1e-3
            f.plate("tooth", [(a * w, max(ya - deep, la)), (b * w, max(yb - deep, lb)), (b * w, yb), (a * w, ya)], 0.03, 0.1)
        # The corners
        for s_ in (-1, 1):
            f.tube("lip", curve([(s_ * (w + 0.02), mid[-1] - 0.1, 0.05), (s_ * (w + 0.1), mid[-1] + 0.02, 0.07), (s_ * (w + 0.05), mid[-1] + 0.13, 0.05)], 9), 0.032, 8)


def bung(f):
    """His nose is the bung, and it has been hit often."""
    with f.frame(move(1.18, 0, 2.62) @ turn("y", 84)):
        f.lathe("bung", [(0.17, 0.0), (0.2, 0.05), (0.235, 0.34), (0.21, 0.42), (0.05, 0.43)], 24, crease=30)
        f.ring("bung", 0.13, 0.014, segs=20, thin=6)


# ---------------------------------------------------------------------------------------------------------------------
# Foam
# ---------------------------------------------------------------------------------------------------------------------
def lump(f, where, r, seed=0, bubbles=2, mat="froth"):
    """A lump of foam, with a few bubbles on it that have not burst."""
    rng = np.random.default_rng(seed + 100)
    k = rng.uniform(0.92, 1.08, 3)
    with f.frame(move(*where), scale(max(r, NONE))):
        f.ball(mat, (0, 0, 0), k, 18)
        for _ in range(bubbles):
            a, b = rng.uniform(-2.5, -0.6), rng.uniform(-0.4, 0.9)
            q = v(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
            size = rng.uniform(0.09, 0.17)
            f.ball("bubble", q * (k * 0.97), size, 10)


# Angle, radius, height over the rim, size: heaped up as it rose
TOWER = [(a + (13 if k % 2 else 0), 1.2 + 0.1 * (k % 2), 0.08 - 0.1 * (k % 3), 0.44 + 0.08 * ((k * 5) % 3)) for k, a in enumerate(range(0, 360, 30))]
TOWER += [(a, 1.04 + 0.06 * (k % 2), 0.58 + 0.12 * (k % 2), 0.56 + 0.05 * ((k * 2) % 3)) for k, a in enumerate(range(10, 370, 45))]
TOWER += [(a, 0.6, 1.08 + 0.14 * (k % 2), 0.54 + 0.07 * (k % 2)) for k, a in enumerate(range(0, 360, 60))]
TOWER += [(30, 0.32, 1.5, 0.42), (150, 0.36, 1.42, 0.46), (270, 0.32, 1.56, 0.44)]
TOP = 1.86  # where the crown floats


def tower(f, p, m, bend):
    """The heap on his head. It breathes; when it goes it sinks in from above, and all of it ends on the rim. Returns where the crown floats."""
    k, w = p["foam"], p["swell"] * TAU
    up = np.eye(4)
    rim = at(m, *bend(v(0, 0, HIGH)[None])[0])
    up[:3, :3] = m[:3, :3]
    up[:3, 3] = rim
    right, near = p["wobble"]

    def place(a, r, h):
        a = math.radians(a)
        sag = max(1 - k, 0.0)
        h = h * k if k < 1 else h * (1 + 0.5 * (k - 1))
        q = at(up, r * (1 + 0.12 * sag) * math.cos(a), r * (1 + 0.12 * sag) * math.sin(a), h - 0.1 * sag)
        far = max(h, 0) / TOP
        return q + v(right, -near, 0) * far**1.4

    with f.named("froth"):
        for n, (a, r, h, size) in enumerate(TOWER):
            size = size * (1 + 0.06 * math.sin(w + n * 2.4)) * (min(k, 1.0) ** 0.7 * (0.35 + 0.65 * min(k, 1.0)) if k < 1 else 1 + 0.25 * (k - 1))
            lump(f, place(a, r, h + 0.05 * math.sin(w + n * 2.4)), size if size > 0.06 else 0.0, n)
        # What hangs over his brow
        for n, x in enumerate((-52, -29, -8, 13, 35, 56)):
            drop = p["fringe"] * (1.0, 1.15, 0.8, 1.2, 0.95, 0.7)[n]
            size = (0.3, 0.33, 0.3, 0.34, 0.32, 0.29)[n] * min(k, 1.0) ** 0.6
            q = at(up, 1.2 * math.cos(math.radians(x)), 1.2 * math.sin(math.radians(x)), -0.2 - 0.45 * drop * min(k, 1.0))
            out = unit(up[:3, 0] * math.cos(math.radians(x)) + up[:3, 1] * math.sin(math.radians(x)))
            lump(f, q + out * 0.12 * (1 + max(-drop, 0) * 2), size if size > 0.06 else 0.0, 40 + n, 1)
    q = place(0, 0.0, TOP) if k > 0.02 else place(0, 0.0, 0)
    return q + v(0, 0, 0.36) * max(1 - k, 0.0)


def cheeks(f, p, m, bend):
    """Down from the rim before the ears, and a moustache that meets it."""
    k = p["locks"]
    with f.named("froth"):
        for s in (-1, 1):
            for n, (a, z, size, out) in enumerate(((74, 3.5, 0.34, 0.1), (68, 3.12, 0.33, 0.13), (64, 2.74, 0.32, 0.14), (58, 2.36, 0.32, 0.14), (50, 2.0, 0.32, 0.13),
                                                   (36, 1.74, 0.34, 0.12), (15, 1.66, 0.34, 0.12))):
                r = float(radius(z)) + out
                q = bend(v(r * math.cos(math.radians(a)), s * r * math.sin(math.radians(a)), z - 0.7 * (1 - k))[None])[0]
                size = size * (1 + 0.05 * math.sin(p["swell"] * TAU + n * 1.7 + s)) * k
                lump(f, at(m, *q), size if size > 0.05 else 0.0, 60 + n + 10 * (s > 0), 1 + (s > 0))
            for n, (x, z, size) in enumerate(((0.16, 2.44, 0.17), (0.36, 2.43, 0.17), (0.55, 2.5, 0.15), (0.71, 2.6, 0.11))):
                a, r = x / 1.25, float(radius(z)) + 0.13
                q = bend(v(r * math.cos(a), s * r * math.sin(a), z)[None])[0]
                lump(f, at(m, *q), size * (0.35 + 0.65 * k) if k > 0.05 else 0.0, 80 + n, 0)


BEARD = 30


def beard(f, p, m, bend):
    """Lumps along a way that starts at his chin. It may be slung as far as it goes."""
    r = float(radius(CHIN)) + 0.1
    chin = at(m, *bend(v(r, 0, CHIN)[None])[0])
    path = np.array(curve([chin + v(*q) for q in p["beard"]], 61))
    fr = frames(path, up=(1, 0, 0))
    k = p["fat"]
    with f.named("froth"):
        for n in range(BEARD):
            s = (n + 0.5) / BEARD
            thick = float(np.interp(s, (0, 0.15, 0.4, 0.7, 0.9, 1), (0.42, 0.46, 0.42, 0.28, 0.16, 0.08)))
            a, j = n * 2.4, min(int(s * 60), 59)
            q = path[j] + (path[j + 1] - path[j]) * (s * 60 - j)
            size = thick * (0.72 + 0.1 * math.sin(n * 1.9)) * k * (1 + 0.04 * math.sin(p["swell"] * TAU + n))
            q = q + (fr[j][:3, 0] * math.cos(a) + fr[j][:3, 1] * math.sin(a)) * thick * 0.55 * k
            lump(f, q, size if size > 0.03 else 0.0, 120 + n, 1 if thick > 0.25 else 0)
    # Hop cones that rose with it
    for s, a in ((0.2, -2.0), (0.46, -1.0), (0.66, -2.2)):
        j = int(s * 60)
        thick = float(np.interp(s, (0, 0.15, 0.4, 0.7, 0.9, 1), (0.42, 0.46, 0.42, 0.28, 0.16, 0.08)))
        q = path[j] + v(0.35 * math.cos(a), -1.0, 0.1) * thick * 1.12 * k
        cone(f, move(*q) @ turn("z", 20 * s) @ turn("x", 24), 0.2 * min(k, 1.0) ** 0.5 if k > 0.1 else 0.0)


def cone(f, m, size):
    """A hop cone, on its stalk, point down."""
    with f.frame(m, scale(max(size, NONE))):
        for i, (z, r) in enumerate(((0.55, 0.42), (0.2, 0.66), (-0.2, 0.68), (-0.6, 0.52), (-0.95, 0.3))):
            f.lathe("hop", [(r * 0.4, z - 0.16), (r * 0.9, z - 0.18), (r, z), (r * 0.55, z + 0.3)], 10, smooth=False)
        f.tube("hop", [(0, 0, 0.8), (0.05, 0, 1.1), (0.2, 0, 1.35)], 0.08, 6)


TONGUES = ((-100, 1.5, 0.3), (-76, 0.95, 0.24), (80, 1.25, 0.28), (99, 2.05, 0.32), (121, 1.4, 0.3), (146, 1.8, 0.3), (180, 1.3, 0.34), (-140, 1.9, 0.3))


def tongues(f, p, m, bend):
    """Where it has run over for years: long tongues with round ends, which creep down a little and draw back."""
    k = min(p["foam"], 1.0)
    with f.frame(m), f.shaped(bend), f.named("froth"):
        for n, (a, long, wide) in enumerate(TONGUES):
            long = long * (1 + 0.08 * math.sin(p["swell"] * TAU + n * 2.1)) * k + 0.05
            t = np.linspace(0, 1, 17)
            z = HIGH + 0.05 - (long + 0.3) * t
            r = np.interp(z, [q[1] for q in SIDE], [q[0] for q in SIDE]) + 0.06
            w = math.radians(a) + 0.05 * np.sin(t * 5 + n)
            end = np.interp(z, [z[-1], z[-1] + wide * 0.25, z[-1] + wide * 0.7, z[-1] + wide * 1.3, HIGH + 0.05], [0.12, 0.72, 1.0, 0.92, 0.95])
            f.tube("froth", np.stack([r * np.cos(w), r * np.sin(w), z], 1), np.maximum(wide * end * (0.3 + 0.7 * k), NONE) if k > 0.04 else NONE, 14, flat=0.6,
                   up=(math.cos(math.radians(a)), math.sin(math.radians(a)), 0))


RUNS = ((-86, 0.0, 0.9), (72, 0.3, 1.0), (104, 0.62, 0.85), (30, 0.85, 0.0))


def drips(f, p, m, bend):
    """It runs over all day: a lump lets go of the rim, creeps down the staves, hangs at the lowest hoop and falls."""
    for a, late, much in RUNS:
        t = (p["pant"] + late) % 1.0
        z = through([(0, HIGH - 0.25), (0.2, HIGH - 0.6), (0.62, 0.5), (0.72, 0.28), (1, -0.9)], t)
        size = 0.2 * much * p["drops"] * float(np.interp(t, (0, 0.12, 0.7, 0.9, 1), (0.0, 1, 0.75, 0.6, 0.0)))
        r = float(radius(max(z, 0.0))) + 0.08
        q = bend(v(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)[None])[0]
        long = float(np.interp(t, (0, 0.2, 0.6, 0.72, 1), (1.0, 1.7, 2.2, 1.2, 1.5)))
        if at(m, *q)[2] < 0.16:  # on the floor
            q, size = v(0, 0, 1), 0.0
        with f.named("froth"), f.passing(m, move(*q), scale(max(size, NONE))):
            f.lathe("froth", [(0.03, 1.5 * long), (0.3, 1.0 * long), (0.62, 0.45), (0.95, 0.0), (0.85, -0.5), (0.45, -0.85), (0.04, -0.95)][::-1], 16, crease=170)


def puddle(f, p):
    """What is left of it, at his feet."""
    k = p["puddle"]
    x, y, _ = p["foot"]
    rng = np.random.default_rng(3)
    with f.named("froth"):
        for n in range(16):
            a, far, size = n / 16 * TAU + rng.uniform(-0.1, 0.1), rng.uniform(1.25, 1.8), rng.uniform(0.26, 0.42)
            size = size * min(max(k * 1.5 - (n % 5) * 0.12, 0.0), 1.0)
            with f.frame(move(x + far * 1.12 * math.cos(a), y + 0.3 + far * 0.5 * math.sin(a), 0.1), scale(1.25, 1.0, 0.62)):
                lump(f, (0, 0, 0), size if size > 0.03 else 0.0, 160 + n, 1)


# ---------------------------------------------------------------------------------------------------------------------
# What a king has
# ---------------------------------------------------------------------------------------------------------------------
def crown(f):
    """Cut out of a hoop, with hop cones where others have lilies. Its frame is the middle of its lower edge."""
    n, r = 7, 0.6
    a = np.linspace(0, TAU, n * 6 + 1)
    t = (a * n / TAU) % 1.0
    high = 0.3 + 0.36 * np.abs(1 - 2 * t) ** 1.1
    wide = 1 + 0.16 * (high - 0.3) / 0.36
    rows = [np.stack([q * np.cos(a), q * np.sin(a), z], 1) for q, z in ((r * 0.97, 0 * a), (r * wide, high), (r * wide - 0.05, high), (r * 0.97 - 0.05, 0 * a))]
    k, tri = len(a), []
    for i in range(4):
        for j in range(k - 1):
            q, w = i * k + j, ((i + 1) % 4) * k + j
            tri += [(q, q + 1, w), (q + 1, w + 1, w)]
    f.add("crown", np.vstack(rows), tri, False)
    f.lathe("gilt", [(r - 0.03, -0.02), (r + 0.05, 0.0), (r + 0.05, 0.12), (r - 0.02, 0.14)], 40)
    for i in range(n):
        b = i / n * TAU
        f.ball("gilt", (r * 1.16 * math.cos(b), r * 1.16 * math.sin(b), 0.7), 0.09, 12)
        c = (i + 0.5) / n * TAU
        f.ball("ruby" if i % 2 else "hop", ((r + 0.03) * math.cos(c), (r + 0.03) * math.sin(c), 0.2), (0.07, 0.07, 0.09), 10)


ROD = 4.5  # how long the scepter is
HAND = 2.35  # and how far from its foot he holds it


def scepter(f, hand, d, p):
    """A brewer's thermometer the wrong way up: scale of boxwood in a brass gutter, and the bulb on top."""
    n = unit(v(-0.25, -1, 0.1) - d * d.dot(v(-0.25, -1, 0.1)))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(d, n), d, n, hand - d * (HAND + p["hold"])
    with f.frame(m):
        with f.frame(turn("x", -90)):
            f.lathe("brass", [(0.05, 0.0), (0.1, 0.03), (0.13, 0.12), (0.08, 0.2), (0.075, 1.5), (0.13, 1.54), (0.13, 1.64), (0.075, 1.68)], 18)
            f.lathe("brass", [(0.085, 1.6), (0.085, 2.72), (0.17, 2.76), (0.19, 2.84), (0.12, 2.9)], 18)
        f.plate("brass", [(-0.2, 2.82), (0.2, 2.82), (0.22, 3.0), (0.22, 4.0), (0.12, 4.12), (-0.12, 4.12), (-0.22, 4.0), (-0.22, 3.0)], 0.12)
        f.plate("scale", [(-0.16, 2.9), (0.16, 2.9), (0.16, 4.0), (-0.16, 4.0)], 0.03, 0.07)
        for i in range(9):
            y = 2.98 + i * 0.115
            f.plate("ink", [(0.05, y - 0.012), (0.15 if i % 2 else 0.11, y - 0.012), (0.15 if i % 2 else 0.11, y + 0.012), (0.05, y + 0.012)], 0.01, 0.09)
        f.tube("glass", [(0, 2.92, 0.1), (0, 4.1, 0.1)], 0.05, 10)
        far = 4.12 - 1.15 * min(max(p["fever"], 0.0), 1.0)
        f.tube("mercury", [(0, far, 0.13), (0, 4.14, 0.13)], 0.042, 8)
        f.ball("mercury", (0, 4.3, 0.02), 0.26, 22)
        f.plate("white", oval(0.045, 0.08, 12, -0.09, 4.38), 0.02, 0.26)
        with f.frame(move(0, 4.3, 0.02) @ turn("x", -90)):
            f.ring("gilt", 0.265, 0.035, segs=30, thin=8)
        with f.frame(move(0, 4.3, 0.02)):
            f.ring("gilt", 0.265, 0.03, segs=30, thin=8)
        f.lathe("gilt", [(0.02, 0), (0.02, 0.001)], 8)
        f.ball("gilt", (0, 4.62, 0.02), 0.08, 12)


def arm(f, m, s, hand, back, closed, bar=None):
    """Copper pipe with a brass elbow, and a cuff of foam instead of ermine."""
    root = at(m, 0.0, s * 1.2, 1.82)
    out = m[:3, 1] * s
    wrist = np.array(hand, float)
    for _ in range(3):
        elbow = bent(root, wrist, 1.0, 0.95, out * 0.8 - v(0, 0, 0.8) - m[:3, 0] * 0.35)
        x = unit(elbow - hand)
        if bar is None:
            z = np.array(back, float)
            z = unit(z - x * x.dot(z))
        else:
            x = unit(x - bar * bar.dot(x))
            z = unit(np.cross(x, bar))
        g = np.eye(4)
        g[:3, 0], g[:3, 1], g[:3, 2], g[:3, 3] = x, np.cross(z, x), z, hand
        wrist = at(g, 0.5, 0, 0.18)
    with f.frame(aim(root, out)):
        f.lathe("brass", [(0.32, -0.12), (0.34, 0.02), (0.24, 0.08), (0.2, 0.16)], 24)
    f.tube("copper", spline([root, root + (elbow - root) * 0.5, elbow], 6), 0.16, 18)
    f.tube("copper", spline([elbow, elbow + (wrist - elbow) * 0.5, wrist], 6), 0.15, 18)
    f.ball("brass", elbow, 0.23, 20)
    d = unit(wrist - elbow)
    u = frames([elbow, wrist])[1]
    with f.named("froth"):
        for i in range(6):
            a = i / 6 * TAU
            lump(f, wrist - d * 0.12 + (u[:3, 0] * math.cos(a) + u[:3, 1] * math.sin(a)) * 0.2, 0.17, 200 + i, 0)
    glove(f, g, closed, s)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
PUFFS, FLECKS = 5, 12


def pointing(p):
    a, near = (math.radians(q) for q in p["rod"])
    return v(math.cos(a) * math.cos(near), -math.sin(near), math.sin(a) * math.cos(near))


def vat(**pose):
    p = {**REST, **pose}
    f = Wash()
    f.live = p["live"] > 0
    m, bend = stand(p), warp(p)
    with f.frame(m), f.shaped(bend):
        staves(f, p)
        pate(f, p)
        with f.shaped(wrapped(SIDE)):
            eyes(f, p)
            mouth(f, p)
        bung(f)
    for k in range(4):
        hoop(f, p, m, k, bend)
    for s, foot, toe, up in zip((1, -1), p["feet"], p["toes"], p["up"]):
        leg(f, p, m, s, foot, toe, up)
    float_ = tower(f, p, m, bend)
    tongues(f, p, m, bend)
    cheeks(f, p, m, bend)
    beard(f, p, m, bend)
    drips(f, p, m, bend)
    puddle(f, p)
    with f.frame(move(*(float_ + v(*p["crown"]))) @ turn("y", p["tilt"][0]) @ turn("x", p["tilt"][1])):
        crown(f)
    d, far, (*lost, w) = pointing(p), v(*p["far"]), p["lost"]
    arm(f, m, -1, far, None, p["grip"][0], unit(d * (1 - w) + v(-0.5, -0.6, 0.5) * w))
    scepter(f, far * (1 - w) + v(*lost) * w, d, p)
    w = p["loose_hand"]
    near = at(m, *p["near"]) * (1 - w) + v(*p["rest_at"]) * w
    back = (m[:3, 0] * p["back"][0] + m[:3, 1] * p["back"][1] + v(0, 0, p["back"][2]))
    arm(f, m, 1, near, back, p["grip"][1])
    now = dict(enumerate(p["flecks"]))
    with f.named("froth"):
        for n in range(FLECKS):
            x, y, z, size = now.get(n, (0, 0, 1, 0))
            lump(f, (x, y, max(z, size * 0.5)) if size > 0.02 else (0, 0, 1), size if size > 0.02 else 0.0, 220 + n, 0)
    now = {n: q for n, *q in p["steam"]}
    for n in range(PUFFS):
        x, y, z, right, up, lean, age, size = now.get(n, (0, 0, 1, 0, 0, 0, 0.5, 0.0))
        far_ = 1 - (1 - age) ** 1.7
        wisp(f, SHEET, drift(SHEET, (x, y, z), right * far_, up * far_), size * min((1 - age) / 0.34, 1.0), age, seed=n, lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """The foam sinks over his eyes; he squints up at it, takes a breath, and blows it away."""
    w = i / 24 * TAU
    way = lambda *k: through(list(k), i)
    return dict(
        fringe=way((0, 0.25), (9, 1.05), (12, 1.1), (14, -0.9), (16, -0.7), (20, 0.1), (24, 0.25)),
        puff=way((0, 0.0), (9, 0.0), (12, 1.0), (14, -0.3), (18, 0.0), (24, 0.0)),
        mouth=(way((0, 0.6), (8, 0.5), (11, 0.2), (12, 0.18), (15, 0.2), (18, 0.62), (24, 0.6)), way((0, 0.42), (8, 0.2), (12, 0.16), (13, 0.42), (15, 0.4), (18, 0.5),
               (24, 0.42)), way((0, 0.26), (8, 0.12), (11, 0.0), (15, 0.0), (18, 0.32), (24, 0.26))),
        teeth=way((0, 1.0), (9, 1.0), (11, 0.0), (16, 0.0), (18, 1.0), (24, 1.0)),
        glance=((way((0, -0.35), (7, -0.1), (15, -0.1), (20, -0.4), (24, -0.35)), way((0, -0.1), (7, 0.7), (12, 0.8), (16, 0.8), (20, 0.0), (24, -0.1))),
                (way((0, -0.5), (7, -0.3), (15, -0.3), (20, -0.6), (24, -0.5)), way((0, 0.25), (7, 0.8), (12, 0.9), (16, 0.9), (20, 0.3), (24, 0.25)))),
        lids=(way((0, 0.0), (9, 0.1), (12, 0.3), (14, 0.0), (24, 0.0)), way((0, 0.16), (9, 0.3), (12, 0.5), (14, 0.1), (24, 0.16))),
        lean=REST["lean"] + way((0, 0.0), (12, -2.5), (14, 2.5), (18, 0.0), (24, 0.0)), swell=i / 24, pant=i / 24,
        wobble=(0.05 * math.sin(w), 0.0), crown=(0.05 * math.sin(w), 0.0, 0.05 * math.sin(w - 0.7)), tilt=(REST["tilt"][0] + 3 * math.sin(w - 0.5) + 3 * math.sin(0.5), REST["tilt"][1]),
        beard=tuple((x + 0.05 * k * math.sin(w - 0.5 * k) / 3, y, z) for k, (x, y, z) in enumerate(REST["beard"])),
        fever=REST["fever"] + 0.12 * math.sin(w), flecks=blown(i),
    )


def blown(i):
    """What flies off when he blows."""
    out = []
    for n, (x, up, late) in enumerate(((-1.7, 2.2, 0.0), (-0.9, 3.0, 0.3), (-2.3, 1.2, 0.5))):
        t = (i - 13.0 - late) / 7.0
        q = v(-0.6, -1.25, 4.6) + v(x, -0.3, up) * t - v(0, 0, 2.4) * t * t
        out.append((*q, 0.13 * (1 - t) ** 0.5 if 0 < t < 1 else 0.0))
    return tuple(out)


START = {**REST, **idle(0)}


def act(i, last, poses, **fixed):
    """Frame `i` on the way through `poses`, lit as it then stands."""
    p = {**START, **play(i, START, poses, **fixed)}
    return {**p, "live": 1.0 if i else 0.0, "swell": 2 * i / last if i < last else 0.0, "pant": i / last if i < last else 0.0}


def thrown(i, first, last, lumps, fall=5.0):
    """Lumps that fly from (right, away, up) at so much a clip, and are gone where they land."""
    out = []
    for x, y, z, r, a, u, size in lumps:
        t = (i - first) / (last - first)
        q = v(x, y, z) + v(r, a, u) * t - v(0, 0, fall) * t * t
        out.append((*q, size * min(1.0, (1 - t) * 2.5) if 0 < t < 1 and q[2] > 0.05 else 0.0))
    return tuple(out)


def hit(i):
    """The foam slops over and comes back. He finds it very funny."""
    x, y, z = REST["foot"]
    blow = dict(foot=(x + 0.16, y, z - 0.06), lean=-11.0, puff=-0.5, wobble=(-0.55, 0.0), crown=(-0.7, 0.0, 0.1), tilt=(-34.0, 5.0), lids=(1.0, 1.0),
                mouth=(0.34, 0.85, 0.0), teeth=0.6, fringe=-0.5, far=(-1.75, -0.1, 2.9), rod=(84.0, 4.0), fever=0.95, toes=(-14.0, 0.0),
                beard=tuple((q[0] - 0.12 * k, q[1], q[2] + 0.12 * k) for k, q in enumerate(REST["beard"])))
    slop = dict(foot=(x + 0.05, y, z - 0.14), lean=5.0, puff=0.4, wobble=(0.62, 0.0), crown=(0.72, 0.0, 0.1), tilt=(24.0, 5.0), lids=(0.0, 0.0),
                glance=((0.9, -0.2), (-0.9, -0.2)), mouth=(0.66, 0.5, 0.3), fringe=0.3, fever=0.8,
                beard=tuple((q[0] + 0.12 * k, q[1], q[2]) for k, q in enumerate(REST["beard"])))
    laugh = dict(lean=-5.0, puff=0.7, wobble=(-0.2, 0.0), crown=(-0.22, 0.0, 0.0), lids=(0.55, 0.62), glance=((0.2, 0.1), (-0.4, 0.2)), mouth=(0.7, 0.85, 0.44),
                 fringe=0.0, fever=0.7)
    flies = thrown(i, 0.4, 6.4, ((0.2, -0.9, 6.0, 2.0, 0.0, 3.0, 0.2), (0.8, -0.8, 5.4, 2.2, 0.0, 1.8, 0.24), (-0.6, -0.9, 5.6, -1.6, 0.0, 3.4, 0.17),
                                 (0.9, -0.6, 4.6, 1.6, 0.0, 0.8, 0.18), (-0.9, -0.8, 4.8, -1.9, 0.0, 2.2, 0.14), (0.4, -0.9, 6.4, 0.9, 0.0, 2.6, 0.13)), 6.5)
    return act(i, 7, [(0, {}), (1, blow), (3, slop), (5, laugh), (7, {})], flecks=flies)


def strike(i):
    """He takes a breath that lifts his crown, winds himself up, and slings his beard."""
    x, y, z = REST["foot"]
    near, far = REST["feet"]
    gulp = dict(foot=(x, y, z - 0.1), lean=-6.0, puff=1.0, foam=1.08, fringe=-0.6, lids=(0.0, 0.0), mouth=(0.2, 0.3, 0.0), teeth=0.0, fever=0.85, crown=(0.0, 0.0, 0.04), pan=66.0,
                glance=((-0.7, 0.0), (-0.8, 0.0)), beard=((0.0, 0.0, 0.0), (0.0, -0.3, -0.45), (0.2, -0.4, -0.95), (0.6, -0.4, -1.2), (1.0, -0.35, -1.15), (1.2, -0.3, -0.85)))
    wound = dict(foot=(x + 0.2, y, z - 0.14), lean=-5.0, pan=92.0, puff=0.8, foam=1.08, fringe=-0.7, lids=(0.0, 0.1), mouth=(0.5, 0.25, 0.3), teeth=1.0, fever=1.0,
                 wobble=(0.35, 0.0), crown=(0.4, 0.0, 0.06), tilt=(12.0, 5.0), glance=((-0.9, 0.0), (-1.0, 0.0)), far=(-1.55, 0.1, 3.2), rod=(82.0, 4.0),
                 beard=((0.0, 0.0, 0.0), (0.5, -0.3, -0.35), (1.0, -0.35, -0.35), (1.45, -0.3, -0.05), (1.7, -0.25, 0.4), (1.6, -0.2, 0.85)), twist=14.0)
    turn_ = {**wound, "foot": (x - 0.1, y, z - 0.1), "lean": 5.0, "pan": 64.0, "puff": 0.3, "wobble": (0.5, 0.0), "crown": (0.55, 0.0, 0.1), "twist": -4.0,
             "mouth": (0.6, 0.7, 0.3), "far": (-1.65, 0.4, 3.6), "rod": (74.0, 3.0), "loose_hand": 0.6, "rest_at": (2.1, -1.0, 3.0), "grip": (1.0, 0.1),
             "feet": (near, (far[0] - 0.35, far[1])), "up": (0.0, 0.22), "toes": (10.0, -10.0),
             "beard": ((0.0, 0.0, 0.0), (-0.1, -0.4, -0.55), (0.0, -0.6, -1.1), (0.35, -0.65, -1.45), (0.85, -0.6, -1.5), (1.25, -0.5, -1.25))}
    sling = dict(foot=(x - 0.42, y, z - 0.12), lean=11.0, pan=42.0, puff=-0.3, foam=1.0, fringe=-0.8, lids=(0.0, 0.0), mouth=(0.62, 1.0, 0.36), teeth=1.0, fever=1.0,
                 wobble=(0.55, 0.0), crown=(0.62, 0.0, 0.18), tilt=(20.0, 5.0), glance=((-0.9, -0.1), (-0.9, 0.1)), far=(-1.35, 0.75, 3.75), rod=(64.0, 2.0), twist=-10.0,
                 loose_hand=1.0, rest_at=(2.0, -0.9, 3.35), grip=(1.0, 0.0), feet=((near[0] - 0.1, near[1]), (far[0] - 0.75, far[1])), toes=(24.0, 0.0),
                 beard=((0.0, 0.0, 0.0), (-0.3, -0.3, -0.42), (-0.78, -0.35, -0.55), (-1.28, -0.35, -0.3), (-1.7, -0.35, 0.02), (-2.02, -0.35, 0.12)), fat=1.12)
    lash = {**sling, "foot": (x - 0.46, y, z - 0.16), "wobble": (-0.2, 0.0), "crown": (-0.25, 0.0, 0.0), "tilt": (-20.0, 5.0), "mouth": (0.68, 0.8, 0.42),
            "beard": ((0.0, 0.0, 0.0), (-0.38, -0.3, -0.34), (-0.85, -0.35, -0.38), (-1.3, -0.35, -0.42), (-1.65, -0.35, -0.66), (-1.8, -0.35, -1.02))}
    back = dict(foot=(x - 0.2, y, z - 0.04), lean=2.0, pan=47.0, fringe=0.0, wobble=(-0.35, 0.0), crown=(-0.4, 0.0, 0.0), tilt=(-18.0, 5.0), mouth=(0.68, 0.6, 0.4),
                lids=(0.2, 0.4), fever=0.75, far=(-1.7, 0.1, 3.0), rod=(84.0, 3.0), loose_hand=0.4, rest_at=(1.9, -1.2, 2.3), grip=(1.0, 0.3),
                feet=(near, (far[0] - 0.35, far[1])), up=(0.0, 0.16), toes=(0.0, -8.0),
                beard=((0.0, 0.0, 0.0), (-0.35, -0.25, -0.5), (-0.6, -0.3, -1.0), (-0.75, -0.3, -1.45), (-1.05, -0.3, -1.75), (-1.45, -0.3, -1.65)))
    splash = thrown(i, 6.4, 12.5, ((-3.0, -0.9, 2.6, -0.2, 0.0, 3.4, 0.22), (-2.95, -0.9, 2.5, -0.1, 0.0, -0.4, 0.2), (-2.8, -0.9, 2.7, 0.9, 0.0, 3.8, 0.17),
                                   (-2.6, -0.9, 2.5, 0.6, 0.0, 1.4, 0.15), (-3.0, -0.9, 2.55, -0.15, 0.0, 1.6, 0.16)), 5.0)
    return act(i, 13, [(0, {}), (2, gulp), (5, wound), (6, turn_), (7, sling), (9, lash), (11, back), (13, {})], flecks=splash)


def fall(i):
    """The foam goes flat. Bald he feels his head; then he has grown so thin that the hoops drop, and there is nothing to keep the staves together."""
    x, y, z = REST["foot"]
    near, far = REST["feet"]
    hang = REST["beard"]
    limp = tuple((0.6 * q[0], q[1] * 0.7, q[2] * 0.72) for q in hang)
    shock = dict(foot=(x + 0.12, y, z - 0.08), lean=-9.0, foam=1.06, puff=0.6, wobble=(-0.4, 0.0), crown=(-0.45, 0.0, 0.06), tilt=(-24.0, 5.0), lids=(0.0, 0.0),
                 glance=((0.0, 0.1), (0.0, 0.1)), mouth=(0.26, 0.8, 0.0), teeth=0.3, fringe=-0.6, fever=1.0, toes=(-10.0, 0.0))
    sinks = dict(foot=(x, y, z - 0.08), lean=2.0, foam=0.62, wobble=(0.3, 0.0), crown=(0.3, 0.0, 0.0), tilt=(16.0, 5.0), glance=((0.2, 0.9), (0.1, 1.0)),
                 mouth=(0.24, 0.5, -0.05), teeth=0.0, fringe=0.9, locks=0.85, fat=0.8, fever=0.8, puddle=0.35, beard=limp)
    flat = dict(foot=(x, y, z - 0.04), lean=-2.0, foam=0.12, wobble=(0.0, 0.0), crown=(0.1, 0.0, 0.0), tilt=(12.0, 6.0), glance=((0.1, 0.9), (0.0, 1.0)),
                mouth=(0.3, 0.2, -0.12), teeth=0.0, fringe=0.6, locks=0.35, fat=0.36, fever=0.5, puddle=0.85, beard=limp, drops=0.0,
                loose_hand=0.8, rest_at=(1.75, -1.1, 4.2), back=(0.2, 0.3, 1.0), grip=(1.0, 0.2))
    bald = {**flat, "foam": 0.0, "locks": 0.0, "fat": 0.0, "puddle": 1.0, "loose_hand": 1.0, "rest_at": (1.02, -0.75, 5.1), "grip": (1.0, 0.25), "crown": (-0.12, 0.0, 0.0),
            "tilt": (-15.0, 6.0), "mouth": (0.3, 0.3, -0.16), "fever": 0.35}
    pat = {**bald, "rest_at": (1.0, -0.75, 4.92), "lids": (0.2, 0.3), "crown": (-0.16, 0.0, -0.02), "thin": 0.15}
    gaunt = {**bald, "foot": (x, y, z - 0.05), "thin": 1.0, "rest_at": (1.7, -1.0, 3.2), "grip": (1.0, 0.0), "lids": (0.0, 0.0), "glance": ((-0.2, -0.8), (-0.2, -0.9)),
             "mouth": (0.26, 0.6, -0.1), "tilt": (-20.0, 9.0), "crown": (-0.2, -0.05, -0.05), "fever": 0.2}
    gives = {**gaunt, "foot": (x + 0.1, y + 0.1, z - 0.4), "lean": -4.0, "loose": 0.5, "twist": 16.0, "slump": (-0.2, 0.0), "rest_at": (1.9, -0.8, 1.6), "lids": (0.35, 0.45),
             "far": (-1.85, -0.2, 1.9), "hold": -0.62, "rod": (97.0, 4.0), "feet": ((near[0] + 0.12, near[1]), (far[0] - 0.12, far[1])), "fever": 0.08}
    heap = {**gives, "foot": (x - 0.05, y + 0.25, 0.34), "lean": -13.0, "loose": 1.0, "twist": 26.0, "slump": (0.75, 0.5), "rest_at": (2.1, -0.7, 0.45), "lids": (0.8, 0.72),
            "glance": ((0.5, -0.8), (-0.6, -0.8)), "mouth": (0.32, 0.12, -0.2), "far": (-1.65, -0.35, 1.2), "hold": -1.28, "rod": (100.0, 4.0), "back": (0.0, 0.2, 1.0),
            "crown": (-0.46, -0.3, -0.24), "tilt": (-30.0, 16.0), "feet": ((near[0] + 0.3, near[1] - 0.02), (far[0] - 0.42, far[1])), "toes": (-30.0, -34.0), "fever": 0.0}
    rest = {**heap, "foot": (x - 0.05, y + 0.25, 0.38), "lean": -16.0, "slump": (0.85, 0.6), "lids": (1.0, 0.95), "tilt": (-34.0, 18.0), "crown": (-0.5, -0.34, -0.3), "mouth": (0.3, 0.08, -0.2)}
    p = act(i, 15, [(0, {}), (1, shock), (3, sinks), (5, flat), (6, bald), (7, pat), (8, bald), (10, gaunt), (12, gives), (13, heap), (15, rest)])
    # One after another, the lowest first; the upper ones ring on the floor
    down = lambda first: min(max((i - first) / 2.0, 0.0), 1.0) ** 1.6
    p["hoops"] = tuple(down(q) for q in (8.4, 9.0, 9.6, 10.2))
    p["rock"] = tuple(float(np.interp(i, (a, a + 1.4, a + 2.4, a + 3.4, a + 4.4), (0, 14, -7, 3, 0))) * s for a, s in ((8.4, 0.5), (9.0, -0.7), (9.6, 0.9), (10.2, -1.0)))
    # And one last bubble
    grows = float(np.interp(i, (12, 15), (0.0, 0.27)))
    top = v(-0.05, -0.55, 4.0)
    p["flecks"] = (*thrown(i, 0.4, 7.0, ((0.3, -0.9, 6.2, 2.0, 0.0, 2.4, 0.24), (-0.7, -0.9, 5.6, -1.8, 0.0, 2.2, 0.22), (1.1, -0.7, 5.0, 1.5, 0.0, 0.6, 0.26),
                   (-1.0, -0.9, 4.6, -1.3, 0.0, 0.4, 0.2), (0.6, -1.1, 4.8, 0.8, 0.0, 0.2, 0.2)), 6.0), (*top, grows if i > 12 else 0.0))
    return p


STUFFS = {
    "oak": stuff((236, 184, 118), (80, 42, 16), 1.0, 0.5),
    "oak2": stuff((222, 164, 100), (74, 36, 14), 1.0, 0.5),
    "oak3": stuff((198, 136, 82), (68, 32, 14), 1.0, 0.5),
    "crown": stuff((255, 208, 78), (110, 60, 8), 1.0, 0.06),
    "froth": stuff((252, 250, 255), (92, 74, 100), 1.0, 0.14, 0.75),
    "bubble": stuff((255, 254, 255), (112, 92, 120), 1.0, 0.0, 0.6),
    "hoop": stuff((96, 98, 130), (24, 24, 42), 1.0, 0.45),
    "pate": stuff((250, 206, 150), (104, 60, 30), 1.0, 0.25),
    "wire": stuff((90, 70, 70), (40, 26, 30), 1.0, 0.0, 0.6),
    "deep": stuff((62, 32, 30), (20, 8, 14), 1.0, 0.0, 0.6),
    "white": stuff((255, 253, 244), (90, 70, 66), 0.5, 0.0, 0.5),
    "pupil": stuff((26, 20, 34), (12, 8, 16), 1.0, 0.0, 0.4),
    "lip": stuff((150, 74, 46), (62, 22, 14), 1.0, 0.1, 0.7),
    "mouth": stuff((84, 26, 40), (26, 8, 16), 1.0, 0.0, 0.6),
    "tongue": stuff((226, 84, 78), (96, 16, 24), 1.0, 0.0, 0.6),
    "tooth": stuff((255, 248, 220), (96, 70, 50), 0.6, 0.0, 0.7),
    "bung": stuff((226, 84, 66), (92, 20, 16), 1.0, 0.35),
    "hop": stuff((142, 196, 74), (36, 66, 16), 1.0, 0.25, 0.8),
    "shoe": stuff((86, 78, 110), (22, 16, 32), 1.0, 0.4),
    "sole": stuff((60, 48, 60), (18, 12, 20), 1.0, 0.2),
    "scale": stuff((255, 236, 176), (104, 68, 20), 0.9, 0.0, 0.6),
    "mercury": stuff((232, 44, 48), (96, 6, 16), 1.0, 0.15, 0.7),
    "ruby": stuff((220, 44, 60), (80, 6, 20), 1.0, 0.2, 0.8),
    "glove": stuff((240, 150, 92), (96, 34, 14), 1.0, 0.35, 0.85),
    "seam": stuff((170, 84, 50), (84, 28, 12), 1.0, 0.0, 0.3),
}

FOES = {"vat": dict(make=vat, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(78, 24, 30), stuffs=STUFFS, hand=["--glow", 0], **VIEW)}
