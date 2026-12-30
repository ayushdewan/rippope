"""The grist hopper, awake: a stork.

The hopper is its body and its head, with the crushed malt heaped in it. The iron frame has become two long legs with red lead on them, the chute from
the throat is the bill, and the slide gate at the end of that is the bill's tip. The boards that cover the hopper hang at its sides on hinges, limed white
with iron on their ends: a stork's wings. A sack is hooked under the spout to be filled, as in every mill, and so it carries the bundle that storks bring.

The hopper is built in a frame whose origin is the middle of its throat; `skull` puts that where the pose wants it.
"""

from __future__ import annotations

import math

import numpy as np

from kit import TAU, Foe, about, aim, apply, curve, frames, keys, move, scale, stuff, turn, unit, v
from mash import eyeball
from steam import drift, facing, wisp
from still import play, two_bones

NONE = 1e-4
VIEW = dict(yaw=36, raised=8)
SHEET = facing(**VIEW)
UPRIGHT = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet's x and y become x and z
DAY = move(0, 0, 60)

HIGH, KNEE, THROAT, HALF = 2.35, 1.35, 0.3, 1.2  # of the hopper: how high, where its walls turn upright, half the width below and above
HIP = v(0.12, 0.0, 0.92)  # the axle that it hangs on
SIDE = 1.12  # how far out the legs are hung
BIG = 0.82  # the size of the hopper against the legs
BONES = (2.05, 2.1)
ROOT = v(-0.62, 0.0, 0.62)  # of the bill
BILL = 3.35
FLECKS = 22

REST = dict(
    body=(0.0, 0.0, 3.98),  # where the axle is
    pitch=2.0,  # front up
    roll=0.0,
    twist=6.0,  # the face toward the viewer
    bill=15.0,  # how far it points down
    gape=0.0,
    gate=0.0,  # how far it is drawn
    wheel=0.0,
    fill=1.0,  # of the hopper
    heave=0.0,  # the heap leans forward
    look=(26.0, -10.0),
    lids=(0.42, 0.42),  # near, far
    squint=0.0,
    wings=(0.0, 0.0),  # 0 hanging, 1 level
    fan=0.0,  # how far their boards are spread
    near=(-0.62, -0.86, 2.5),  # feet
    far=(0.16, 0.3, 0.0),
    toes=(52.0, 0.0),  # how far they hang
    knees=(0.0, 0.0),  # 1: the joint gives way outward instead of backward
    sway=0.0,  # of the sack
    lies=0.0,  # 1: the sack is on the floor, at `bed`
    bed=(-2.3, -1.14, 0.43, 82.0),
    run=0.0,  # the grist that trickles, round once in a loop
    trickle=1.0,
    pour=(0.0, 0.0),  # a gush from the bill: how thick, and how far on its way
    spill=0.0,  # over the rim, 0..1
    pile=0.0,  # on the floor
    flecks=((0.0, 0.0, 1.0, 0.0),) * FLECKS,
    puffs=(),
)
VENTS = dict(tip=(-0.2, 0.6, 130), top=(0.5, 0.35, 35), left=(-0.7, 0.35, 160), right=(0.8, 0.4, 20))


# ---------------------------------------------------------------------------------------------------------------------
# The hopper
# ---------------------------------------------------------------------------------------------------------------------
def half(z):
    """Half its width at a height."""
    return THROAT + (HALF - THROAT) * min(max(z / KNEE, 0.0), 1.0)


def slab(f, mat, a, b, c, d, t):
    """A board with the corners a, b, c, d on its outside, as seen from there and against the clock, `t` thick."""
    q = np.array([a, b, c, d], float)
    n = unit(np.cross(q[1] - q[0], q[3] - q[0]))
    p = np.vstack([q, q - n * t])
    tri = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)]
    for i in range(4):
        j = (i + 1) % 4
        tri += [(i, i + 4, j), (j, i + 4, j + 4)]
    f.add(mat, p, tri, grain=unit(q[1] - q[0]))


def hopper(f):
    """A box of pale oak, and under it a funnel of copper."""
    for k in range(4):
        with f.frame(turn("z", 90 * k)):
            f.add("hole", [(-half(z) + 0.05, s * (half(z) - 0.05), z) for z in (0.0, KNEE, HIGH - 0.03) for s in (-1, 1)], [(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4)])
            for mat, z0, z1 in (("copper", 0.0, KNEE), ("oak2" if k % 2 else "oak", KNEE, 1.83), ("oak" if k % 2 else "oak2", 1.83, HIGH)):
                w0, w1 = half(z0 + 0.012), half(z1 - 0.012)
                slab(f, mat, (-w0, w0 - 0.02, z0 + 0.012), (-w0, -w0 + 0.02, z0 + 0.012), (-w1, -w1 + 0.02, z1 - 0.012), (-w1, w1 - 0.02, z1 - 0.012), 0.06)
            # The posts of the frame, and the seam where two sheets of the funnel meet
            f.beam("rim", (-half(0.02) - 0.01, -half(0.02) - 0.01, 0.02), (-HALF - 0.01, -HALF - 0.01, KNEE), 0.1, 0.1, up=(1, 1, 0), bevel=0.02)
            f.beam("oak", (-HALF - 0.02, -HALF - 0.02, KNEE - 0.1), (-HALF - 0.02, -HALF - 0.02, HIGH - 0.04), 0.17, 0.17, up=(1, 1, 0), bevel=0.03)
            f.beam("oak", (-HALF - 0.04, -HALF - 0.12, HIGH), (-HALF - 0.04, HALF + 0.12, HIGH), 0.19, 0.18, bevel=0.03)
            f.beam("strap", (-HALF - 0.03, -HALF - 0.08, KNEE), (-HALF - 0.03, HALF + 0.08, KNEE), 0.08, 0.13, bevel=0.02)
            f.rivets("brass", [(-HALF - 0.07, y, KNEE) for y in (-0.9, 0.0, 0.9)], 0.06, (-1, 0, 0))
    # The band that carries the axle
    w = half(HIP[2]) + 0.05
    for k in range(4):
        with f.frame(turn("z", 90 * k)):
            f.beam("strap", (-w, -w - 0.03, HIP[2]), (-w, w + 0.03, HIP[2]), 0.07, 0.17, bevel=0.02)
    f.lathe("rim", [(0.2, -0.16), (0.36, -0.14), (0.4, 0.02), (0.36, 0.06)], 24)


def heap(f, p):
    """Crushed malt. It sinks as it runs out below, and lies in a cone."""
    level = 0.3 + (HIGH - 0.42) * p["fill"]
    w = half(level) - 0.07
    n = 15
    g = np.linspace(-1, 1, n)
    x, y = np.meshgrid(g, g, indexing="ij")
    r = np.hypot(x, y)
    top = np.clip(1.02 - r, -0.2, 1) * 0.62 * w * (0.4 + 0.6 * p["fill"])
    z = level + top - p["heave"] * x * w + 0.035 * np.sin(7 * x + 3 * y) * np.cos(6 * y - 2 * x)
    tri = [t for i in range(n - 1) for j in range(n - 1) for a in (i * n + j,) for t in ((a, a + n, a + 1), (a + 1, a + n, a + n + 1))]
    with f.passing(np.eye(4), lit=DAY):
        f.add("grist", np.stack([x * w, y * w, z], -1).reshape(-1, 3), tri, True, flow=(r.ravel() * w, 0.0, 1e3))
    # A few whole grains on it
    rng = np.random.default_rng(3)
    for i in range(16):
        a, q = rng.uniform(0, TAU), rng.uniform(0.15, 0.8)
        gx, gy = math.cos(a) * q, math.sin(a) * q
        gz = level + max(1.02 - q, 0) * 0.62 * w * (0.4 + 0.6 * p["fill"]) - p["heave"] * gx * w + 0.04
        m = move(gx * w, gy * w, gz) @ turn("z", rng.uniform(0, 180)) @ scale(0.075)
        with f.passing(m, lit=DAY @ m):
            f.ball("grain", (0, 0, 0), (1, 0.62, 0.5), 10)


BARREL = [(0.38, 0.0), (0.42, 0.3), (0.41, 1.0), (0.36, 1.7), (0.27, 2.35), (0.17, 2.9), (0.1, 3.22), (0.03, 3.35)]  # of the bill: how thick, how far out


def girth(x):
    return float(np.interp(x, [q for _, q in BARREL], [r for r, _ in BARREL]))


def bill(f, p):
    """The copper barrel that feeds the tun, in two halves that open like a beak. In the frame of its root, along -x."""
    out = aim((0, 0, 0), (-1, 0, 0), up=(0, 0, 1))  # x of it is up
    for mat, part, side in (("bill", 0.35, 1), ("bill2", -0.65, -1)):
        arc = (-90, 90) if side > 0 else (90, 270)
        with f.frame(turn("y", p["gape"] * part), out):
            f.lathe(mat, BARREL, 26, crease=170, arc=arc)
            n = len(BARREL)
            f.add("maw", [(side * 0.004, s * r * 0.97, z) for r, z in BARREL for s in (-1, 1)], [t for i in range(n - 1) for t in ((2 * i, 2 * i + 1, 2 * i + 2), (2 * i + 1, 2 * i + 3, 2 * i + 2))])
            for x in (0.34, 1.2, 2.05):
                a, b = girth(x - 0.07) + 0.03, girth(x + 0.07) + 0.03
                f.lathe("brass", [(a - 0.04, x - 0.07), (a, x - 0.07), (b, x + 0.07), (b - 0.04, x + 0.07)], 26, arc=arc)
            if side > 0:
                for s in (-1, 1):  # nostrils
                    a = math.radians(48)
                    w = girth(0.85)
                    f.beam("hole", (w * math.cos(a), s * w * math.sin(a), 0.62), (w * math.cos(a), s * w * math.sin(a), 0.98), 0.05, 0.05, up=(1, 0, 0))
            else:
                w = girth(BILL * HOOK)
                f.tube("iron", curve([(-w + 0.03, 0, BILL * HOOK), (-w - 0.13, 0, BILL * HOOK), (-w - 0.2, 0, BILL * HOOK + 0.09), (-w - 0.11, 0, BILL * HOOK + 0.17)], 12), 0.035, 8)
    # The slide: a plate in a frame across the tip, drawn by its knob
    x = BILL * 0.88
    w = girth(x) + 0.07
    for s in (-1, 1):
        f.beam("strap", (-x, s * w, -0.2), (-x, s * w, 0.32), 0.1, 0.07)
    f.beam("strap", (-x, -w - 0.03, 0.33), (-x, w + 0.03, 0.33), 0.1, 0.08)
    lift = 0.22 * p["gate"]
    f.block("steel", (0.045, 2 * w - 0.06, 0.42), (-x, 0, 0.04 + lift))
    f.rod("brass", (-x, 0, 0.2 + lift), (-x, 0, 0.52 + lift), 0.035, segs=10)
    f.ball("brass", (-x, 0, 0.56 + lift), 0.1, 14)


def handwheel(f, deg):
    """The red wheel on the near side of the throat. It draws the gate."""
    at, n = v(-0.58, -0.62, 0.34), unit(v(-0.35, -1, 0.05))
    f.rod("iron", at - n * 0.4, at + n * 0.1, 0.05, segs=10)
    with f.frame(aim(at, n)), f.turning("z", deg):
        f.ring("wheel", 0.32, 0.055, segs=32, thin=10)
        for i in range(4):
            a = i / 4 * TAU
            f.rod("wheel", (0.05 * math.cos(a), 0.05 * math.sin(a), 0), (0.3 * math.cos(a), 0.3 * math.sin(a), 0), 0.036, segs=10)
        f.lathe("brass", [(0.1, -0.06), (0.1, 0.06), (0.05, 0.1), (0.02, 0.1)], 14)


HOOK = 0.74  # how far along the bill


def hook_of(p, skull):
    m = skull @ bill_frame(p) @ turn("y", -p["gape"] * 0.65)
    return apply(m, np.array([(-BILL * HOOK - 0.08, 0, -girth(BILL * HOOK) - 0.2)]))[0]


def bill_frame(p):
    return move(*ROOT) @ turn("y", -p["bill"])


BAG = [(0.03, -1.2), (0.22, -1.19), (0.42, -1.1), (0.53, -0.92), (0.53, -0.72), (0.43, -0.5), (0.26, -0.33), (0.13, -0.24), (0.1, -0.18), (0.15, -0.12), (0.2, -0.05)]


def sack(f):
    """The bundle. It hangs from the origin."""
    def folds(q):
        a = np.arctan2(q[:, 1], q[:, 0])
        near = np.clip(1 - np.abs(q[:, 2] + 0.2) / 0.45, 0, 1)
        k = 1 + near * 0.2 * np.cos(7 * a + 1) + 0.035 * np.cos(3 * a + 2)
        return np.stack([q[:, 0] * k, q[:, 1] * k, q[:, 2]], 1)
    with f.shaped(folds):
        f.lathe("linen", BAG, 42, crease=170)
    f.lathe("cord", [(0.13, -0.27), (0.19, -0.24), (0.19, -0.16), (0.13, -0.13)], 18)
    for a, long in ((200, 0.46), (330, 0.42), (80, 0.36)):  # corners of the cloth above the knot
        q = math.radians(a)
        n = v(math.cos(q), math.sin(q), 0)
        f.tube("linen", curve([v(0, 0, -0.18), n * 0.14 + v(0, 0, 0.0), n * long + v(0, 0, 0.08), n * (long + 0.12) - v(0, 0, 0.06)], 12), [0.09, 0.19, 0.17, 0.012], 12, flat=0.4, up=(0, 0, 1))
    # A patch, with the stitches of a miller
    with f.shaped(folds):
        rows = [(z, r + 0.014) for r, z in ((0.47, -1.03), (0.535, -0.92), (0.545, -0.8), (0.535, -0.68))]
        f.lathe("patch", [(r, z) for z, r in rows], 6, crease=170, arc=(212, 252))


def wing(f, p, s):
    """The cover of the hopper on one side: six limed boards with iron ends, on a hinge along the rim. They are lit as if they looked toward the sun, or
    the white would be lost in the shade of the near side."""
    lift = p["wings"][0 if s < 0 else 1]
    hinge = move(0, s * (HALF + 0.13), HIGH - 0.06) @ turn("x", s * (9 + 92 * lift))
    with f.frame(hinge):
        f.rod("strap", (-0.98, 0, 0), (0.98, 0, 0), 0.075, segs=14)
    for i in range(6):
        long = (1.0, 1.26, 1.5, 1.72, 1.9, 2.0)[i]
        back = 6 + 8.5 * i + p["fan"] * (i - 1.2) * 9
        m = hinge @ move(-0.8 + 0.31 * i, s * (0.02 + 0.045 * i), 0) @ turn("y", -back) @ UPRIGHT
        with f.passing(m, lit=DAY @ turn("z", -62 if s < 0 else 0) @ m):
            w = 0.19
            f.plate("lime", [(-w, 0.04), (-w, -long + 0.5), (w, -long + 0.5), (w, 0.04)], 0.045)
            f.plate("tip", [(-w - 0.012, -long + 0.56), (-w - 0.012, -long + 0.2), (0.0, -long), (w + 0.012, -long + 0.2), (w + 0.012, -long + 0.56)], 0.07)
            f.block("strap", (0.11, 0.3, 0.07), (0, -0.14, 0), bevel=0.01)


def tail(f, p):
    """Three short boards behind."""
    for i, (y, long) in enumerate(((-0.4, 0.62), (0.4, 0.62), (0.0, 0.8))):
        with f.frame(move(HALF + 0.02, y, KNEE + 0.1), turn("y", 38 + 10 * p["fan"]), turn("x", 90)):
            w = 0.19
            f.plate("lime", [(0.0, -w), (long * 0.6, -w), (long * 0.6, w), (0.0, w)], 0.05, 0.03 * i)
            f.plate("tip", [(long * 0.55, -w - 0.01), (long * 0.9, -w), (long, 0.0), (long * 0.9, w), (long * 0.55, w + 0.01)], 0.07, 0.03 * i)


def face(f, p):
    """Two glasses in the front board, where one sees whether there is grist in it. The one who looks out has a low opinion of all below."""
    for s in (-1, 1):
        with f.frame(move(-HALF - 0.02, s * 0.56, 1.84)):
            with f.frame(aim((0, 0, 0), (-1, 0, 0))):
                f.lathe("strap", [(0.54, -0.05), (0.54, 0.04), (0.42, 0.06)], 32)
                f.lathe("brass", [(0.5, 0.0), (0.5, 0.12), (0.42, 0.17), (0.38, 0.05)], 32)
            with f.frame(move(-0.02, 0, 0)):
                eyeball(f, 0.44, (p["look"][0] + s * 4, p["look"][1]), p["lids"][0 if s < 0 else 1], p["squint"], s * 12)


# ---------------------------------------------------------------------------------------------------------------------
# Legs
# ---------------------------------------------------------------------------------------------------------------------
def foot(f, at, hang, heading):
    """Three toes ahead and one behind; `hang` lets them down."""
    with f.frame(move(*at), turn("z", heading), turn("y", -hang)):
        f.ball("red", (0, 0, 0), (0.13, 0.13, 0.11), 14)
        for a, long in ((-34, 0.62), (0, 0.74), (34, 0.62), (180, 0.4)):
            q = math.radians(180 + a)
            e = v(math.cos(q) * long, math.sin(q) * long, -0.07)
            f.tube("red", curve([(0, 0, 0.0), e * 0.5 + v(0, 0, 0.07), e], 10), [0.085, 0.07, 0.06], 10)
            f.ball("iron", e + v(0, 0, 0.0), (0.085, 0.085, 0.065), 10)


def leg(f, hip, at, hang, out, s):
    """A post of the oak frame and below it a rod with red lead on it. The joint of a bird's leg is its heel, so it bends backward."""
    at = v(*at) + v(0, 0, 0.12)
    back = two_bones(hip, at, *BONES)
    if out:
        d = at - hip
        n = min(np.linalg.norm(d), sum(BONES) * 0.999)
        k = (BONES[0] ** 2 - BONES[1] ** 2 + n * n) / (2 * n)
        w = d / max(np.linalg.norm(d), 1e-6)
        way = v(0.45, s * 1.0, 0.75)
        way = unit(way - w * way.dot(w))
        aside = hip + w * k + way * math.sqrt(max(BONES[0] ** 2 - k * k, 0))
        back = back + (aside - back) * out
        # Both bones keep their length
        back = hip + unit(back - hip) * BONES[0]
        at = back + unit(at - back) * min(BONES[1], max(np.linalg.norm(at - back), BONES[1] * 0.98))
        at[2] = max(at[2], 0.1)
    for mat, a, b, r in (("oak", hip, back, 0.13), ("red", back, at, 0.1)):
        f.beam(mat, a, b, r * 1.9, r * 1.5, up=(1, 0, 0), bevel=0.03)
        d = b - a
        for k in (0.16, 0.84):
            f.beam("strap", a + d * (k - 0.025), a + d * (k + 0.025), r * 2.3, r * 1.95, up=(1, 0, 0), bevel=0.02)
    for q, r in ((hip, 0.25), (back, 0.21)):
        with f.frame(move(*q), turn("x", 90)):
            f.lathe("brass", [(0.03, -0.15), (r * 0.85, -0.15), (r, -0.1), (r, 0.1), (r * 0.85, 0.15), (0.03, 0.15)], 20)
            f.lathe("iron", [(0.03, -0.2), (r * 0.42, -0.2), (r * 0.42, 0.2), (0.03, 0.2)], 12)
    foot(f, at, hang, -8 * s)


# ---------------------------------------------------------------------------------------------------------------------
# Grist on its way
# ---------------------------------------------------------------------------------------------------------------------
def trickle(f, p, tip):
    """It runs from the gate to a little heap on the floor: a thread with lumps in it that go down."""
    on = p["trickle"] > 0.5
    t = np.linspace(0, 1, 40)
    down = tip[2] - max(tip[2] - 0.08, 0.05) * t
    lump = np.sin((t**0.7 * 5 - p["run"] * 3) * TAU)
    k = 1 + 0.35 * p["gate"]
    m = move(*tip) @ scale(1 if on else NONE) @ move(*-tip)
    with f.passing(m, lit=DAY @ turn("z", -50) @ m):
        f.tube("grist", np.stack([tip[0] + 0.02 * lump, tip[1] + 0 * t, down], 1), k * (0.078 + 0.018 * lump) * (1 - 0.15 * t), 12)  # thinner, and the ink of both sides meets


def mound(f, at, wide, high, seed=1, steep=0.0):
    """A heap on the floor; a `steep` one is a cone."""
    def rough(q):
        a, r = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
        k = 1 + 0.07 * np.sin(3 * a + seed) + 0.05 * np.sin(5 * a + 2 * seed)
        return np.stack([q[:, 0] * k, q[:, 1] * k, q[:, 2] * (1 + 0.06 * np.sin(4 * a + 6 * r))], 1)
    on = wide > 0.02
    with f.frame(move(*at) @ (scale(wide, wide, high) if on else scale(NONE))), f.shaped(rough):
        h = np.linspace(0, 1, 9)
        f.lathe("grist", [(max(1 - q ** (1.1 - 0.12 * steep), 0.0) * 0.97 + 0.03, q * (1 - 0.15 * q * (1 - steep))) for q in h], 44, crease=170)


def stream(tip, d, t):
    """Where a gush from the gate is at `t` of its way: 0 at the gate, 1 on the floor."""
    speed = v(d[0], d[1], 0) * 1.22 + v(0, 0, d[2] * 0.9)
    return tip + speed * t + v(0, 0, -max(tip[2] - 0.17 + speed[2], 0.0)) * t * t


def mouth(p):
    """The place of the gate, and which way the bill points."""
    q = apply(skull_of(p) @ bill_frame(p), np.array([(-BILL * 0.97, 0, -0.05), (-BILL * 0.3, 0, -0.05)]))
    return q[0], unit(q[0] - q[1])


def gush(f, p, tip, d):
    """What comes when the gate flies open: a rope of grist that widens, with lumps in it, and is ragged at its end."""
    thick, far = p["pour"]
    on = thick > 0.02
    ts = np.linspace(max(far - 1, 0), min(far, 1.0), 26) if on else np.linspace(0, 1, 26)
    way = np.array([stream(tip, d, t) for t in ts])
    u = np.linspace(0, 1, 26)
    m = np.eye(4) if on else scale(NONE)

    def lumps(q):
        k = 0.022 * np.sin(q[:, 2] * 6 + 3 * q[:, 1]) + 0.022 * np.sin(q[:, 2] * 17 + 9 * q[:, 0] - 7 * q[:, 1])
        return q + np.stack([k, -k, 0 * k], 1)
    with f.frame(m), f.shaped(lumps):
        f.tube("grist", way, thick * (0.5 + 0.75 * u) * np.interp(u, (0, 0.8, 1), (1, 1, 0.25 if far < 1 else 0.9)), 18)


def spilling(f, p, skull):
    """Over the rim on the near side it runs, and buries the hopper from outside: a stream, and the steep heap that it makes."""
    t = p["spill"]
    a, b = apply(skull, np.array([(0.25, -HALF + 0.35, HIGH - 0.02), (0.25, -HALF - 0.2, HIGH + 0.1)]))
    way = curve([a, b, b + v(0, -0.12, -0.35), v(b[0], b[1] - 0.2, 0.3)], 40)
    n = np.linspace(0, min(max(t * 2.5, 0.03), 1), 24)
    path = np.stack([np.interp(n, np.linspace(0, 1, 40), way[:, i]) for i in range(3)], 1)
    m = np.eye(4) if 0.03 < t < 0.99 else scale(NONE)
    with f.passing(m, lit=DAY @ turn("z", -50) @ m):
        f.tube("grist", path, [q for q in (0.1, 0.13, 0.13, 0.13, 0.14, 0.16, 0.16)], 24, flat=2.4, up=(1, 0, 0))
    high = 1.6 * t
    mound(f, (b[0], b[1] + 0.05, 0.0), 0.5 + 0.95 * t if t > 0.03 else 0.0, high, 4, steep=1.0)
    # Grains that lie on it
    rng = np.random.default_rng(6)
    for i in range(16):
        g, q = rng.uniform(math.pi * 0.95, math.pi * 2.0), rng.uniform(0.2, 0.9)
        k = (0.5 + 0.95 * t) * q
        m = move(b[0] + k * math.cos(g), b[1] + 0.05 + k * math.sin(g), high * (1 - q) + 0.05) @ turn("z", 50 * i) @ scale(0.07 if t > 0.5 else NONE)
        with f.passing(m, lit=DAY @ m):
            f.ball("grain", (0, 0, 0), (1, 0.7, 0.62), 8)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def skull_of(p):
    """The frame of the hopper. It turns about its axle."""
    return move(*p["body"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"]) @ turn("z", p["twist"]) @ scale(BIG) @ move(*-HIP)


def stork(**pose):
    p = {**REST, **pose}
    f = Foe()
    skull = skull_of(p)
    axle = move(*p["body"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"])
    with f.frame(skull):
        hopper(f)
        heap(f, p)
        face(f, p)
        for s in (-1, 1):
            wing(f, p, s)
        tail(f, p)
        with f.frame(bill_frame(p)):
            bill(f, p)
        handwheel(f, p["wheel"])
    f.rod("iron", (axle @ v(0, -SIDE * BIG - 0.1, 0, 1))[:3], (axle @ v(0, SIDE * BIG + 0.1, 0, 1))[:3], 0.09, segs=14)
    for i, (s, where) in enumerate(((-1, "near"), (1, "far"))):
        leg(f, (axle @ v(0, s * SIDE * BIG, 0, 1))[:3], p[where], p["toes"][i], p["knees"][i], s)
    hook = hook_of(p, skull)
    x, y, z, tilt = p["bed"]
    k = p["lies"]
    at, swing = hook * (1 - k) + v(x, y, z) * k, p["sway"] * (1 - k) + tilt * k
    at[2] = max(at[2], 0.54)
    swing = math.copysign(max(abs(swing), math.degrees(math.acos(min(max((at[2] - 0.6) / 0.8, 0.0), 1.0)))), swing or 1.0)  # it does not go through the floor
    m = move(*at) @ turn("y", swing)
    with f.passing(m, lit=DAY @ m):
        sack(f)
    tip = mouth(p)
    trickle(f, p, tip[0])
    mound(f, (TIP[0], TIP[1], 0.0), 0.5, 0.2)
    mound(f, (-0.75, -0.25, 0.0), 1.95 * p["pile"], 0.5 * p["pile"], 2)
    gush(f, p, *tip)
    spilling(f, p, skull)
    for i, (x, y, z, size) in enumerate(p["flecks"]):
        m = move(x, y, z) @ turn("y", 70 * i) @ scale(max(size, NONE))
        with f.passing(m, lit=DAY @ m):
            f.ball("grain", (0, 0, 0), (1, 0.7, 0.62), 8)
    places = dict(tip=tip[0], top=apply(skull, np.array([(0.2, 0, HIGH + 0.4)]))[0], left=v(tip[0][0], tip[0][1], 0.35), right=v(0.4, -0.8, 0.4))
    now = {k: (t, size) for k, t, size in p["puffs"] if 0 < t < 1}
    for seed, (where, (right, up, lean)) in enumerate(VENTS.items()):
        age, size = now.get(where, (0.0, 0.0))
        far = 1 - (1 - age) ** 1.7
        to = drift(SHEET, places[where], right * far, up * far) + SHEET[:3, 2] * 0.35
        x, y, w, h = to @ SHEET[:3, 0], to @ SHEET[:3, 1], size * (1.1 + 0.85 * age), size * (1.4 - 0.7 * age)
        wisp(f, SHEET, drift(SHEET, to, min(max(x, LEFT + w), RIGHT - w) - x, min(y, TOP - h) - y), size, age, seed=seed, lean=lean)
    return f


LEFT, RIGHT, TOP = -3.4, 2.75, 5.75  # how far the sheet goes
TIP = apply(skull_of(REST) @ bill_frame(REST), np.array([(-BILL * 0.97, 0, -0.05)]))[0]


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """It stands on one leg and thinks well of itself. The grist trickles, the gate clicks open and shut, the bundle swings a little."""
    w = i / 24 * TAU
    k = keys(i, dict(gate=[(4, 0), (6, 1), (11, 1), (13, 0)], wheel=[(3, 0), (6, 90), (10, 90), (13, 180)], blink=[(15, 0), (17, 1), (18, 1), (21, 0)]))
    x, y, z = REST["body"]
    lid = REST["lids"][0]
    a, b, c = REST["near"]
    return dict(body=(x, y + 0.03 * math.sin(w), z - 0.02 * (1 - math.cos(w))), pitch=REST["pitch"] + 1.2 * math.sin(w - 0.4), twist=REST["twist"] + 2.5 * math.sin(w - 0.9), roll=0.7 * math.sin(w),
                bill=REST["bill"] - 1.2 * math.sin(w - 0.8), sway=5.5 * math.sin(w - 1.9), gate=k["gate"], wheel=k["wheel"], lids=(lid + (1 - lid) * k["blink"],) * 2, run=i / 24,
                near=(a + 0.05 * math.sin(w - 0.6), b, c + 0.05 * math.sin(w - 0.2)), toes=(58 + 9 * math.sin(w - 1.2), 0.0), wings=(0.02 * (1 + math.sin(w - 1)),) * 2, look=(26 + 5 * math.sin(w - 0.5), -10.0))


START = {**REST, **idle(0)}

def thrown(i, start, at, ways, size=0.085, g=18.0, beat=0.1):
    """Grains that fly from `at` from frame `start` on, until they are down or off the sheet."""
    t = (i - start) * beat
    now = []
    for k, way in enumerate(ways):
        q = v(*at) + v(*way) * (t + 0.05) - v(0, 0, 0.5 * g * t * t)
        seen = t > 0 and q[2] > 0.1 and LEFT + 0.1 < q @ SHEET[:3, 0] < RIGHT - 0.05 and -0.3 < q @ SHEET[:3, 1] < TOP - 0.05
        now.append((*q.tolist(), size * (1.1 - 0.15 * (k % 3))) if seen else (*at, 0.0))
    return tuple(now)


def flecks(*bursts):
    q = [d for b in bursts for d in b]
    return (*q, *REST["flecks"][len(q):])


def puff(where, i, first, last, size):
    return (where, (i - first) / (last - first), size)


JUMP = ((-1.6, -0.6, 3.6), (-0.8, -1.4, 4.2), (-1.0, 0.6, 3.8), (0.4, -1.4, 3.6), (0.9, 0.2, 4.4), (-0.2, -0.8, 4.8), (1.6, -0.8, 3.4), (-2.0, 0.0, 2.8))


def hit(i):
    """The blow rings through the hopper: the grist jumps, the covers fly up, and the free foot looks for the floor."""
    if i in (0, 7):
        return START
    x, y, z = START["body"]
    knock = dict(body=(x + 0.12, y, z - 0.3), pitch=13.0, roll=-3.0, bill=6.0, gape=14.0, lids=(1.0, 1.0), squint=0.8, wings=(0.36, 0.36), fan=-0.4, sway=-34.0, gate=1.0, near=(-1.0, -0.95, 1.7), toes=(14.0, 0.0))
    reel = dict(body=(x + 0.1, y - 0.04, z - 0.12), pitch=8.0, roll=3.0, bill=20.0, gape=5.0, lids=(0.0, 0.1), squint=0.0, wings=(0.44, 0.44), fan=-0.5, sway=30.0, gate=0.0, near=(-0.3, -1.0, 1.5), toes=(30.0, 0.0), look=(20.0, 8.0))
    over = dict(body=(x - 0.1, y, z - 0.05), pitch=-3.0, bill=13.0, gape=0.0, lids=(0.6, 0.6), wings=(0.12, 0.12), fan=0.1, sway=-12.0, near=(-0.7, -0.86, 2.4), toes=(60.0, 0.0))
    return play(i, START, [(0, {}), (1, knock), (3, reel), (5, over), (7, {})], run=i / 7,
                flecks=flecks(thrown(i, 0.4, (0.3, 0.0, 5.45), JUMP)) if 0 < i < 7 else REST["flecks"], puffs=(puff("top", i, 0.4, 7, 0.5),))


def strike(i):
    """It draws itself up, covers spread, steps out on the free leg and pecks. The gate flies open and the hopper lets go."""
    if i in (0, 13):
        return START
    x, y, z = START["body"]
    coil = dict(body=(x + 0.05, y, z - 0.35), pitch=6.0, bill=24.0, lids=(0.72, 0.72), wings=(0.12, 0.12), sway=-14.0, near=(-0.5, -0.86, 2.0), toes=(60.0, 0.0), look=(12.0, 0.0))
    rear = dict(body=(x - 0.06, y, z - 0.12), pitch=17.0, bill=-4.0, gape=6.0, lids=(0.2, 0.2), wings=(0.58, 0.58), fan=-0.5, sway=22.0, gate=0.0, near=(-1.1, -0.86, 1.7), toes=(10.0, 0.0), look=(8.0, -10.0))
    swing = dict(body=(x - 0.35, y - 0.05, z - 0.35), pitch=-2.0, bill=2.0, gape=10.0, lids=(0.1, 0.1), wings=(1.1, 1.1), fan=0.8, sway=-30.0, gate=1.0, near=(-1.7, -0.8, 0.7), toes=(-8.0, 0.0), look=(8.0, -8.0))
    peck = dict(body=(x - 0.68, y - 0.1, z - 0.85), pitch=-15.0, bill=9.0, gape=22.0, lids=(0.14, 0.14), wings=(1.35, 1.35), fan=0.9, sway=56.0, gate=1.0, near=(-1.95, -0.8, 0.0), toes=(0.0, 0.0), look=(12.0, -6.0), fill=0.86, heave=0.2)
    low = dict(peck, body=(x - 0.66, y - 0.1, z - 1.0), pitch=-19.0, gape=16.0, wings=(1.32, 1.25), sway=24.0, fill=0.78, heave=0.25, lids=(0.4, 0.4))
    rise = dict(body=(x - 0.35, y - 0.03, z - 0.45), pitch=-4.0, bill=16.0, gape=2.0, lids=(0.5, 0.5), wings=(0.2, 0.2), fan=0.3, sway=-24.0, near=(-1.3, -0.84, 1.1), toes=(38.0, 0.0), fill=0.9, gate=0.0)
    pour = {6: (0.09, 0.3), 7: (0.22, 0.88), 8: (0.2, 1.0), 9: (0.2, 1.35), 10: (0.13, 1.7)}.get(i, (0.0, 0.0))
    now = play(i, START, [(0, {}), (2, coil), (4, rear), (5, dict(rear, pitch=19.0, wings=(0.6, 0.6), sway=28.0)), (6, swing), (7, peck), (8, low), (9, low), (11, rise), (13, {})])
    hits = stream(*mouth({**REST, **peck}), 0.85)
    ways = ((-1.4, -0.8, 2.2), (-0.6, -1.6, 2.8), (-1.8, 0.4, 1.4), (0.6, -1.8, 2.4), (1.4, -1.0, 2.8), (0.2, 0.6, 3.2), (-0.8, -0.4, 3.4), (1.8, -1.6, 1.8), (2.2, -0.4, 2.4), (-0.2, -2.0, 1.6))
    turns = i / 13
    return dict(now, run=turns, wheel=360 * turns * turns * (3 - 2 * turns), pour=pour, trickle=0.0 if 5 < i < 11 else 1.0,
                flecks=flecks(thrown(i, 6.5, tuple(hits), ways, 0.1), thrown(i, 6.6, (-1.0, 0.0, 3.6), JUMP[:5])) if 0 < i < 13 else REST["flecks"],
                puffs=(puff("left", i, 7, 13, 0.6), puff("tip", i, 7.4, 12, 0.5)))


def fall(i):
    """It has to use both legs, and that is one too many: the near one folds, then the far one, and the hopper empties over its own feet."""
    if i == 0:
        return START
    x, y, z = START["body"]
    jolt = dict(body=(x + 0.08, y, z - 0.1), pitch=12.0, bill=4.0, gape=18.0, lids=(0.0, 0.0), wings=(0.45, 0.45), fan=-0.5, sway=-26.0, gate=1.0, near=(-0.7, -1.0, 1.1), toes=(10.0, 0.0), look=(20.0, 6.0))
    stand = dict(body=(x + 0.0, y - 0.1, z - 0.1), pitch=-2.0, roll=2.0, bill=18.0, gape=4.0, lids=(0.0, 0.0), wings=(0.3, 0.3), fan=-0.4, sway=20.0, gate=1.0, near=(-0.5, -1.1, 0.0), toes=(0.0, 0.0), look=(30.0, -26.0), fill=0.92)
    first = dict(body=(x - 0.16, y - 0.3, z - 1.05), pitch=-5.0, roll=15.0, bill=20.0, gape=8.0, lids=(0.0, 0.0), knees=(1.0, 0.0), wings=(0.46, 1.2), fan=-0.5, sway=-18.0, near=(-0.1, -1.5, 0.0), toes=(0.0, 0.0), look=(34.0, -20.0), fill=0.78, heave=0.0, gate=1.0)
    second = dict(first, body=(x + 0.05, y + 0.05, z - 2.15), pitch=3.0, roll=-9.0, knees=(1.0, 1.0), wings=(1.3, 0.6), near=(0.5, -1.9, 0.0), far=(-0.5, 1.3, 0.0), bill=8.0, sway=24.0, fill=0.66, lids=(0.0, 0.0))
    crash = dict(first, body=(x, y, 0.76), pitch=-9.0, roll=3.0, knees=(1.0, 1.0), wings=(1.45, 1.45), fan=0.6, near=(0.8, -1.95, 0.0), far=(-1.0, 1.7, 0.0), bill=-11.0, gape=10.0, lies=1.0, sway=60.0, fill=0.5, heave=0.2, lids=(0.9, 0.9), squint=0.6, pile=0.45, spill=0.3, look=(26.0, -6.0))
    bump = dict(crash, body=(x, y, 0.98), pitch=-6.0, roll=-2.0, wings=(1.0, 1.0), lids=(0.2, 0.3), squint=0.0, gape=6.0, pile=0.66, spill=0.62, fill=0.42)
    sit = dict(crash, body=(x, y, 0.78), pitch=-13.0, roll=3.0, bill=-12.0, gape=3.0, wings=(0.1, 0.14), fan=0.2, lids=(0.5, 0.4), squint=0.0, pile=0.94, spill=1.0, fill=0.24, gate=0.3, look=(30.0, -16.0))
    done = dict(sit, lids=(0.84, 0.72), squint=0.3, wings=(-0.02, 0.02), pile=1.0, fill=0.2, gate=0.0, body=(x, y, 0.76))
    pour = {2: (0.12, 0.6), 3: (0.16, 1.0), 4: (0.17, 1.0), 5: (0.18, 1.0), 6: (0.18, 1.0), 7: (0.18, 1.0), 8: (0.15, 1.4)}.get(i, (0.0, 0.0))
    burst = ((-2.2, -1.0, 3.4), (-1.0, -1.8, 4.0), (-1.6, 0.8, 4.2), (0.6, -1.8, 3.6), (1.4, -0.4, 4.4), (-0.2, -1.0, 5.0), (2.0, -1.2, 3.4), (-2.8, 0.0, 2.8), (-0.6, 0.8, 4.6), (0.4, -0.6, 5.2))
    return play(i, START, [(0, {}), (1, jolt), (3, stand), (5, first), (7, second), (9, crash), (10, bump), (12, sit), (14, done), (15, done)], run=i / 24, pour=pour, trickle=1.0 if i < 2 else 0.0,
                flecks=flecks(thrown(i, 0.5, (0.3, 0.0, 5.4), JUMP[:6]), thrown(i, 8.6, (0.0, 0.0, 2.2), tuple(tuple(0.85 * q for q in w) for w in burst), 0.1)) if i else REST["flecks"],
                puffs=(puff("left", i, 8.8, 14.8, 0.6), puff("right", i, 8.6, 14.6, 0.6), puff("top", i, 9, 14.7, 0.45)))


STUFFS = {
    "oak": stuff((242, 206, 148), (86, 56, 28), 1.0, 0.5),
    "oak2": stuff((228, 188, 130), (82, 52, 26), 1.0, 0.5),
    "strap": stuff((92, 98, 128), (20, 20, 36), 1.0, 0.5),
    "rim": stuff((236, 142, 84), (94, 32, 12), 1.0, 0.45),
    "bill": stuff((246, 128, 66), (100, 30, 10), 1.0, 0.36),
    "bill2": stuff((222, 100, 58), (88, 24, 12), 1.0, 0.45),
    "wheel": stuff((226, 52, 46), (84, 10, 14), 1.0, 0.3),
    "red": stuff((224, 84, 58), (88, 18, 14), 1.0, 0.4),
    "lime": stuff((255, 246, 226), (70, 58, 60), 0.6, 0.3),
    "tip": stuff((50, 48, 68), (14, 12, 22), 1.0, 0.4),
    "linen": stuff((250, 232, 196), (88, 66, 46), 0.8, 0.34),
    "patch": stuff((120, 160, 190), (24, 44, 66), 1.0, 0.4),
    "cord": stuff((206, 60, 56), (80, 12, 16), 1.0, 0.3),
    "grist": stuff((244, 208, 136), (112, 72, 26), 1.0, 0.34),
    "grain": stuff((255, 222, 148), (112, 72, 26), 1.0, 0.1, 0.8),
    "lid": stuff((226, 128, 78), (90, 30, 14), 1.0, 0.4),
    "white": stuff((255, 250, 234), (64, 48, 48), 0.6, 0.0, 1.0, True),
    "iris": stuff((120, 170, 214), (20, 44, 84), 1.0, 0.0, 0.8, True),
    "pupil": stuff((34, 26, 38), (14, 10, 18), 1.0, 0.0, 0.8),
    "glint": stuff((255, 253, 244), (90, 80, 70), 0.4, 0.0, 0.0),
}
FOES = {"grist": dict(make=stork, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(18, 0, 0), zoom=90, stuffs=STUFFS, **VIEW)}
