"""The Wandering Drain: a length of sewer that has come loose and goes about. It is a worm of brick rings; the stone mouth of the outfall is its face,
the lantern that was left hanging in there its eye, and the sluice gate, on its rack and pinion, the lid of it. What it has swallowed it gives back.

A ring is laid between two frames, one for each of its ends. As long as the drain lives they lie on one line, the `Spine`, so the bricks close up in
every bend; when it falls each ring has a place of its own.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, aim, curve, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play, through
from wraith import Wash, grid, spline, strand

# The sheet is the plane of x and z here: x goes to the right as seen, -y comes toward the viewer.
VIEW = dict(yaw=0, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-5

RINGS, BRICKS = 27, 14
WALL = 0.2  # how thick the brickwork is
OPEN, RIM = 0.98, 1.38  # the stone mouth, inside and outside

REST = dict(
    way=((0.75, -2.0, 0.62), (1.75, -1.75, 0.68), (2.55, -0.75, 0.95), (2.52, 0.35, 2.2), (2.05, 0.6, 3.8), (1.0, 0.45, 4.98),
         (-0.2, -0.05, 4.98)),  # from the tail on; the mouth is the end of it
    mouth=(-1.6, -1.35, 3.3),
    look=(60.0, -8.0, 5.0),  # which way it faces: from the left toward the viewer, up, and how far the head lies on its side
    gate=0.46,  # where the lower edge of the gate is, from -1 shut to 1 wide open
    jam=0.0,  # degrees that the gate sits askew
    lamp=(0.0, 0.0),  # the lantern swings: to its right, and out of the mouth
    pupil=(0.0, 0.0),
    lit=1.0,
    swell=(0.0, 0.0),  # a bulge under way through the body: where, 0 tail to 1 mouth, and how large
    ripple=(0.0, 0.0),  # bricks that jump: where, and how far
    shift=0.0,  # -1..1, neighbouring rings turn against each other
    run=0.0,  # 0..1, how far the trickle has run on by one of its lines
    trickle=1.0,
    puddle=(-1.69, -1.98, 1.0),  # where it is and how large
    gush=(0.0, 0.0, 0.0, 0.0),  # how far its head has come, where its end is (both in parts of its way), how thick it is, how far it has sunk
    splash=((0, 0, 0, 0, 0), (0, 0, 0, 0, 0)),  # two bursts of drops: where, 0..1 of their way, how hard
    pool=(0.0, 0.0),  # water on the floor before the hero: where, how large
    crumbs=(0.0, 0.0),  # bits of brick that fly off: 0..1 of their way, and from which place of the body
    down=0.0,  # frames since the rings began to come down
    live=0.0,  # above 0 the light is that of the pose, not that of the rest
    steam=(),
)


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else NONE)


def at(m, *q):
    return (m @ v(*q, 1))[:3]


# ---------------------------------------------------------------------------------------------------------------------
# The line that the rings lie on
# ---------------------------------------------------------------------------------------------------------------------
def front(p):
    """The frame of the mouth: x to the right as one looks into it, y up, z out of it."""
    pan, nod, roll = (math.radians(q) for q in p["look"])
    z = v(-math.cos(pan) * math.cos(nod), -math.sin(pan) * math.cos(nod), math.sin(nod))
    x = unit(np.cross((0, 0, 1), z))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, p["mouth"]
    return m @ turn("z", math.degrees(roll))


class Spine:
    """A frame for every place from the tail (0) to the mouth (1), carried back from the mouth without a twist."""

    def __init__(self, way, face):
        d, end = face[:3, 2], face[:3, 3]
        self.c = curve([*way, end - d * 1.0, end - d * 0.12], 161)
        self.length = float(np.linalg.norm(np.diff(self.c, axis=0), axis=1).sum())
        z = np.gradient(self.c, axis=0)
        z /= np.linalg.norm(z, axis=1)[:, None]
        up, ups = face[:3, 1], []
        for q in z[::-1]:
            up = unit(up - q * up.dot(q))
            ups.append(up)
        self.up, self.z = np.array(ups[::-1]), z

    def at(self, s):
        k = np.arange(len(self.c)) / (len(self.c) - 1)
        pick = lambda q: np.array([np.interp(s, k, q[:, j]) for j in range(3)])
        z, up = unit(pick(self.z)), pick(self.up)
        m = np.eye(4)
        up = unit(up - z * up.dot(z))
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(up, z), up, z, pick(self.c)
        return m


def girth(s):
    return float(np.interp(s, (0, 0.12, 0.5, 0.85, 1), (0.6, 0.72, 0.98, 1.08, 1.08)))


# ---------------------------------------------------------------------------------------------------------------------
# Brickwork
# ---------------------------------------------------------------------------------------------------------------------
def rim(e, r, a):
    """Points at the angles `a` on the round of radius `r` in the frame `e`."""
    a = np.asarray(a, float)
    return np.stack([r * np.cos(a), r * np.sin(a), a * 0], 1) @ e[:3, :3].T + e[:3, 3]


def loft(f, mat, e0, e1, r0, r1, inward=False, part=None, segs=28):
    """A round wall from one frame to another."""
    a = np.linspace(0, TAU, segs + 1)[:: -1 if inward else 1]
    pts = np.stack([rim(e0, r0, a), rim(e1, r1, a)])
    far = np.linalg.norm(e1[:3, 3] - e0[:3, 3])
    return grid(f, mat, pts, np.array([[0.0], [far]]), (a * (r0 + r1) / 2)[None, :], 1.0, part=part)


def brick(f, mat, e0, e1, r0, r1, a0, a1, deep=WALL - 0.03):
    """A brick between two angles that reaches from one end of the ring to the other and through the wall."""
    a = (a0, (a0 + a1) / 2, a1)
    pts = np.vstack([rim(e, r - k, a) for k in (0.0, deep) for e, r in ((e0, r0), (e1, r1))])
    # Points 0-2 and 3-5 are the two ends outside, 6-8 and 9-11 the same inside
    quads = [(0, 1, 4, 3), (1, 2, 5, 4), (6, 9, 10, 7), (7, 10, 11, 8), (3, 4, 10, 9), (4, 5, 11, 10), (0, 6, 7, 1), (1, 7, 8, 2), (0, 3, 9, 6),
             (2, 8, 11, 5)]
    f.add(mat, pts, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def tint(rng, k):
    q = rng.random()
    if k % 5 == 1:
        return "blue" if q < 0.72 else "blue2"
    return "stock2" if q < 0.27 else "stock3" if q < 0.47 else "blue2" if q < 0.52 else "stock"


def ring(f, k, e0, e1, big, hop):
    """Ring number `k` between two frames: a round of bricks on their mortar. `big` is how far it is swollen, `hop` how far its bricks jump out."""
    rng = np.random.default_rng(40 + k)
    band = 0.05 if k % 5 == 1 else 0.0
    r0, r1 = (girth((k + q) / RINGS) * big + band + rng.uniform(-0.012, 0.012) for q in (0, 1))
    joint = 0.026
    # The mortar reaches a little into the next ring, or light falls through the joints
    m0, m1 = e0 @ move(0, 0, -0.03), e1 @ move(0, 0, 0.03)
    part = loft(f, "mortar", m0, m1, r0 - 0.045, r1 - 0.045)
    loft(f, "mortar", m0, m0, r0 - 0.045, r0 - WALL, part=part)
    loft(f, "mortar", m1, m1, r1 - WALL, r1 - 0.045, part=part)
    loft(f, "hole", m0, m1, r0 - WALL, r1 - WALL, True)
    e0, e1 = e0 @ move(0, 0, joint), e1 @ move(0, 0, -joint)
    # What the lantern shines on is warm, and dark beyond
    deep = RINGS - 1 - k
    if deep < 5:
        for i in range(BRICKS):
            a0, a1 = ((i + q + 0.5 * (k % 2)) / BRICKS * TAU for q in (0.05, 0.95))
            brick(f, ("lit", "lit", "lit2", "lit2", "lit3")[deep], e0, e1, r0 - WALL + 0.06, r1 - WALL + 0.06, a0, a1, 0.09)
    for i in range(BRICKS):
        a0, a1 = ((i + q + 0.5 * (k % 2)) / BRICKS * TAU for q in (0, 1))
        g = joint / 2 / r0
        out = rng.uniform(-0.01, 0.024) + hop * (0.12 + 0.3 * rng.random()) * (1 if i % 2 else 0.35)
        mat = tint(rng, k)
        # The tail is broken off
        torn = e0 @ move(0, 0, rng.choice((-0.16, 0.0, 0.1, 0.24))) if k == 0 else e0
        brick(f, mat, torn, e1, r0 + out, r1 + out, a0 + g, a1 - g)


# Moss: ring, angle (90 is on top at the mouth) and size
MOSS = ((18, 62, 0.23), (17, 74, 0.2), (17, 48, 0.17), (14, 108, 0.25), (13, 96, 0.2), (13, 122, 0.16), (10, 130, 0.22), (9, 118, 0.2), (6, 150, 0.2),
        (5, 60, 0.22), (4, 74, 0.2), (2, 70, 0.22), (2, 112, 0.18), (8, 196, 0.18), (11, 200, 0.2), (15, 186, 0.16))


def moss(f, ends, bigs):
    for n, (k, a, size) in enumerate(MOSS):
        e0, e1 = ends[k]
        m = e0.copy()
        m[:3, 3] = (e0[:3, 3] + e1[:3, 3]) / 2
        r = girth((k + 0.5) / RINGS) * bigs[k]
        with f.frame(m, turn("z", a), move(r + 0.01, 0, 0.05 * (n % 3 - 1))):
            f.ball("moss", (0, 0, 0), (0.08, size, size * 0.8), 12)
            f.ball("moss2", (0.03, size * 0.5, size * 0.45), (0.07, size * 0.5, size * 0.45), 10)


# ---------------------------------------------------------------------------------------------------------------------
# The face
# ---------------------------------------------------------------------------------------------------------------------
def sector(r0, r1, a0, a1, n=5):
    q = np.linspace(a0, a1, n)
    return [(r1 * math.cos(a), r1 * math.sin(a)) for a in q] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in q[::-1]]


STONES = 13
PITCH = 0.36  # radius of the pinion that lifts the gate
LEAF = 1.72  # how high the gate is


def collar(f):
    """The dressed stones around the mouth, and behind them the iron ring that they are clamped to."""
    f.lathe("iron", [(OPEN + 0.02, -0.3), (RIM - 0.12, -0.3), (RIM - 0.08, -0.24), (RIM - 0.08, -0.05), (OPEN + 0.02, -0.05), (OPEN + 0.02, -0.3)],
            44)
    f.lathe("mortar", [(OPEN + 0.03, -0.06), (RIM - 0.05, -0.06), (RIM - 0.05, 0.3), (OPEN + 0.03, 0.3), (OPEN + 0.03, -0.06)], 44)
    rng = np.random.default_rng(6)
    for i in range(STONES):
        a0, a1 = ((i + q) / STONES * TAU + math.pi / 2 for q in (-0.5, 0.5))
        g = 0.017
        up = rng.uniform(-0.03, 0.03)
        f.plate("stone" if rng.random() < 0.7 else "stone2", sector(OPEN, RIM + up, a0 + g, a1 - g), 0.4 + rng.uniform(0, 0.05), 0.16)
    # Slime where the water stands
    for i, (a, wide, r) in enumerate(((-116, 15, 0.2), (-64, 13, 0.17), (-140, 9, 0.12), (-42, 8, 0.1))):
        a0, a1 = math.radians(a - wide), math.radians(a + wide)
        f.plate("moss", sector(OPEN - 0.02, OPEN + r, a0, a1, 7), 0.05, 0.39)


def gate(f, p):
    """The sluice: two posts and a head with the pinion, the leaf that slides behind the stones, and the rack on it."""
    y = p["gate"]
    with f.frame(move(0, 0, -0.03)):
        # Above the lid the mouth is always closed
        f.plate("iron", sector(0.02, OPEN + 0.03, math.radians(44), math.radians(136), 13), 0.05, -0.08)
        with f.frame(move(0, y, 0), turn("z", p["jam"])):
            low = [(1.02 * q, 0.035 * q * q) for q in np.linspace(-1, 1, 9)]
            f.plate("leaf", [*low, (1.02, LEAF), (-1.02, LEAF)], 0.09, 0.02)
            f.plate("steel", [*low, *((x, z + 0.13) for x, z in low[::-1])], 0.05, 0.09)
            for x in (-0.62, 0.62):
                f.block("leaf2", (0.12, LEAF - 0.24, 0.07), (x, LEAF / 2 + 0.07, 0.09), 0.02)
            f.block("leaf2", (1.9, 0.13, 0.07), (0, LEAF - 0.1, 0.09), 0.02)
            f.rivets("steel", [(x, z, 0.065) for x in (-0.88, -0.34, 0.34, 0.88) for z in (0.3, 0.75, 1.2, LEAF - 0.24)], 0.045)
            # The rack
            f.block("steel", (0.13, LEAF + 0.55, 0.08), (0.0, LEAF / 2 + 0.45, 0.13), 0.01)
            step = TAU * PITCH / 12
            for i in range(11):
                f.block("steel", (0.1, step * 0.5, 0.1), (0.1, 0.42 + i * step, 0.13), 0.012)
    top = 2.12
    for s in (-1, 1):
        f.block("iron", (0.2, top - 0.72, 0.24), (s * 1.0, 0.72 + (top - 0.72) / 2, 0.06), 0.03)
        f.block("iron", (0.34, 0.34, 0.3), (s * 1.0, 1.02, 0.1), 0.04)
        f.rivets("brass", [(s * 1.0, 1.02, 0.25)], 0.08)
    f.block("iron", (2.36, 0.26, 0.2), (0, top, 0.26), 0.04)
    f.block("brass", (2.44, 0.06, 0.24), (0, top + 0.15, 0.26), 0.015)
    # Pinion and hand wheel on one axle, beside the rack
    x, z = 0.13 + PITCH, 0.16
    deg = -(y - REST["gate"]) / PITCH * 180 / math.pi
    with f.frame(move(x, top, 0)):
        with f.turning("z", deg):
            with f.frame(move(0, 0, z)):
                f.gear("brass", PITCH + 0.05, 0.1, teeth=12, spokes=0)
        f.rod("steel", (0, 0, 0.1), (0, 0, 0.78), 0.07)
        f.lathe("iron", [(0.2, 0.3), (0.2, 0.42), (0.12, 0.5), (0.05, 0.5)], 18)
        with f.spinning("z", deg):
            with f.frame(move(0, 0, 0.68)):
                f.ring("lake", 0.5, 0.075, segs=36)
                for i in range(5):
                    a = i / 5 * TAU + 0.3
                    f.tube("lake", [(0.1 * math.cos(a), 0.1 * math.sin(a), 0), (0.48 * math.cos(a), 0.48 * math.sin(a), 0)], 0.045, 10)
                f.lathe("brass", [(0.05, -0.08), (0.14, -0.08), (0.14, 0.07), (0.07, 0.12), (0.02, 0.12)], 16)


HOOK, DROP = 1.02, 1.17  # how high over the middle the lantern hangs, and how far down from there its flame is
EYE = 82.0  # which way its flame looks, however the mouth is turned: 0 is to the left, 90 to the viewer


def lantern(f, p):
    """A round ship's lantern on a hook in the crown. Its flame is the pupil. The frame is that of the mouth."""
    side, out = p["lamp"][0] - p["hang"][1], p["lamp"][1] - p["hang"][0]  # plumb, however the mouth is held
    out = min(out, float(np.interp(p["gate"], (0.0, 0.5, 0.8), (3.0, 16.0, 90.0))))  # a gate that is down keeps it in
    lit = p["lit"] > 0.5
    hung = move(-0.25, HOOK, -0.6) @ turn("z", side) @ turn("x", -out)
    with f.frame(hung):
        f.tube("steel", [(0, 0.1, 0), (0, -0.2, 0), (0, -0.46, 0)], 0.032, 10)
        with f.frame(move(0, -DROP, 0), turn("x", -90)):  # z up along the lantern
            f.lathe("brass", [(0.05, 0.7), (0.1, 0.68), (0.13, 0.58), (0.28, 0.5), (0.34, 0.4), (0.34, 0.34), (0.05, 0.34)], 24)
            f.lathe("brass", [(0.05, -0.58), (0.26, -0.58), (0.32, -0.52), (0.32, -0.42), (0.26, -0.36), (0.05, -0.36)], 24)
            for mat, on in (("glow", lit), ("glass3", not lit)):
                with f.frame(shown(on)):
                    f.ball(mat, (0, 0, 0), (0.5, 0.5, 0.44), 26)
        with f.frame(move(0, -DROP, 0), turn("y", EYE - p["hang"][2])):
            for s in (-1, 1):
                a = np.linspace(-1.15, 1.15, 15)
                f.tube("brass", [(s * 0.52 * math.cos(t), 0.48 * math.sin(t), 0.0) for t in a], 0.026, 8)
    # It looks at the hero, however the lantern swings
    x, y = p["pupil"]
    with f.frame(move(*at(hung, 0, -DROP, 0)), turn("y", EYE - p["hang"][2]), move(x, y, 0.47), shown(lit)):
        flame = [(0, -0.26), (0.085, -0.17), (0.115, -0.03), (0.07, 0.11), (0.012, 0.31), (-0.035, 0.12), (-0.105, -0.01), (-0.085, -0.17)]
        f.plate("coal", [(q * 1.6, w * 1.2) for q, w in flame], 0.01, 0.0)
        f.plate("slit", flame, 0.01, 0.02)


# ---------------------------------------------------------------------------------------------------------------------
# Water
# ---------------------------------------------------------------------------------------------------------------------
def trickle(f, p, face):
    """What always runs out over the sill, and the puddle it makes. The light lines on it move on by one place in a loop."""
    d = face[:3, 2]
    lip = at(face, 0.0, -OPEN + 0.0, 0.42)
    way = [at(face, 0.05, -0.86, -1.1), at(face, 0.02, -0.9, -0.3), at(face, 0, -0.93, 0.25), lip + d * 0.08 - v(0, 0, 0.1)]
    drop = lip[2] - 0.1
    way += [lip + d * (0.08 + 0.2 * math.sqrt(q)) - v(0, 0, 0.1 + (drop - 0.04) * q) for q in (0.3, 0.65, 1.0)]
    path = spline(way, 9)
    s = np.linspace(0, 1, len(path))
    r = np.interp(s, (0, 0.4, 0.55, 0.8, 1), (0.42, 0.34, 0.2, 0.13, 0.11)) * max(p["trickle"], NONE)
    strand(f, "water", path, r, np.interp(s, (0, 0.45, 0.6, 1), (0.3, 0.35, 0.7, 0.9)), 3, 0.12, 0.0, 24, fixed=False)
    # Lines of light, that run with it
    for n in range(4):
        q = 0.42 + 0.145 * (n + p["run"])
        a, b = (np.array([np.interp(min(w, 1.0), s, path[:, j]) for j in range(3)]) for w in (q, q + 0.075))
        on = min((q - 0.42) / 0.08, (1.0 - q) / 0.06, 1.0) * p["trickle"]
        side = v(0.07 * (1 if n % 2 else -1), -0.13, 0.0)
        with f.passing(aim((a + b) / 2 + side, b - a, up=(0, -1, 0)), scale(max(on, NONE))):
            f.lathe("foam", [(0.005, -0.15), (0.032, -0.05), (0.032, 0.05), (0.005, 0.15)], 8, crease=170)
    x, y, size = p["puddle"]
    with f.frame(move(x, y, 0.0), scale(max(size, NONE), max(size, NONE), 1.0)):
        a = np.linspace(0, TAU, 40)[:-1]
        w = 1 + 0.12 * np.sin(3 * a + 1) + 0.07 * np.sin(5 * a)
        f.plate("water", np.stack([0.95 * w * np.cos(a), 0.8 * w * np.sin(a)], 1), 0.03, 0.015)
        for n, size in enumerate((0.0, 0.5)):
            q = (p["run"] + size) % 1.0
            with f.passing(scale(0.2 + 0.55 * q), lit=move(0, 0, 3)):
                f.ring("foam", 1.0, 0.03 * (1 - q) + 0.004, segs=30, thin=6)


LONG = 1.62  # how far the gush goes


def floor(q):
    """Water that comes to the floor spreads there."""
    low = np.minimum(q[:, 2:] - 0.12, 0.0)
    return np.column_stack([q[:, :2], np.maximum(q[:, 2:], 0.12 + 0.1 * low)])


def gush(f, p, face):
    """What it has swallowed comes back: a column of water with long folds, a head of foam that breaks up into fingers, and light lines along it."""
    head, back, thick, sunk = p["gush"]
    on = thick > 0 and head > back
    head, back, thick = (head, back, thick) if on else (1.0, 0.0, 1.0)
    d, m = face[:3, 2], face[:3, 3] - face[:3, 1] * 0.24
    go = lambda q: m + d * (0.1 + LONG * q) - v(0, 0, 0.5 * q * q + sunk * q)
    with f.shaped(floor), f.frame(np.eye(4) if on else move(*m) @ scale(NONE)):
        q = np.linspace(back, head, 41)
        path = np.array([go(w) for w in q])
        # Round at its head, drawn out at its end once the gate has cut it off
        nose = np.sqrt(np.clip(1 - np.clip((q - (head - 0.16)) / 0.165, 0, 1) ** 2, 0, 1))
        end = np.ones(41) if back <= 0 else np.clip((q - back) / 0.45, 0, 1) ** 0.7
        r = np.maximum((0.62 + 0.55 * q**1.5) * nose * end * thick, 0.004)
        strand(f, "water", path, r, 1.0, 7, 0.13, 0.3 * q, 42, fixed=True)
        side = unit(np.cross(d, (0, 0, 1)))
        up = np.cross(side, d)
        around = lambda a: side * math.cos(a) + up * math.sin(a)
        near = lambda w: float(np.interp(w, q, r))
        # Light lines, on the side toward the viewer
        for i, (a, q0, q1, wide) in enumerate(((160, 0.02, 0.7, 0.06), (135, 0.25, 0.95, 0.075), (190, 0.15, 0.9, 0.07), (215, 0.02, 0.6, 0.06),
            (110, 0.08, 0.8, 0.055), (240, 0.3, 0.92, 0.06))):
            t = np.linspace(back + (head - back) * q0, back + (head - back) * q1, 16)
            a = math.radians(a) + 0.5 * (t - t[0])
            pts = [go(w) + around(b) * near(w) * 1.02 for w, b in zip(t, a)]
            f.tube("foam" if i % 2 else "water2", pts, wide * np.sin(np.linspace(0.12, math.pi - 0.05, 16)) * thick, 8)
        # The head: lumps of foam in three rounds, and from some of them a thin finger that curls over
        rng = np.random.default_rng(12)
        for count, wide, ahead, big in ((15, 1.05, -0.12, 0.23), (10, 0.78, 0.2, 0.25), (6, 0.34, 0.4, 0.27)):
            for i in range(count):
                a = (i + rng.uniform(-0.3, 0.3)) / count * TAU
                o = around(a) * thick
                k = big * rng.uniform(0.7, 1.3) * thick
                a0 = go(head - 0.1) + o * wide * rng.uniform(0.9, 1.08) + d * (ahead + rng.uniform(-0.12, 0.12))
                f.ball("foam", a0, (k, k, k * 0.9), 12)
                k *= rng.uniform(0.9, 1.5) if i % 2 else 0.6
                way = curve([a0, a0 + (d * 0.8 + o * 0.7) * k, a0 + (d * 1.5 + o * 0.8 + v(0, 0, 0.05)) * k,
                             a0 + (d * 1.75 + o * 0.5 - v(0, 0, 0.55)) * k], 12)
                f.tube("foam", way, [0.36 * k, 0.24 * k, 0.15 * k, 0.012], 8)


EDGE = -4.3  # what flies farther to the left is not drawn, or the sheet would cut it


def drops(f, p):
    """Bursts of drops, drawn out along the way they fly."""
    rng = np.random.default_rng(8)
    for x, y, z, t, much in p["splash"]:
        t = t if 0 < t < 1 else 0.0
        x, y, z, much = (x, y, z, much) if t else (0.0, 0.0, 1.0, 1.0)
        for i in range(12):
            a, up, far, size = rng.uniform(0, TAU), rng.uniform(1.4, 3.6), rng.uniform(0.8, 2.4), rng.uniform(1.2, 2.3)
            fly = v(math.cos(a) * far, math.sin(a) * far * 0.8, up) * much
            q = max(t - 0.02 * (i % 3), 0.0) * 0.9
            now = v(x, y, z) + fly * q - v(0, 0, 4.6 * q * q)
            on = size * min(q * 9, 1) * (1 - t) ** 0.5 if t and now[2] > 0.06 and now[0] > EDGE else 0.0
            with f.passing(aim(now if on else (0, 0, 1), fly - v(0, 0, 9.2 * q)), scale(max(on, NONE))):
                f.lathe("foam" if i % 3 == 0 else "water", [(0.02, -0.2), (0.05, -0.08), (0.085, 0.03), (0.06, 0.1), (0.02, 0.12)], 12, crease=170)


def crumbs(f, p, line):
    """Bits of brick that a blow knocks off."""
    t, s = p["crumbs"]
    rng = np.random.default_rng(31)
    e = line.at(s)
    for i in range(8):
        a, up, far, size, spin = rng.uniform(0, TAU), rng.uniform(1.0, 3.2), rng.uniform(0.5, 1.7), rng.uniform(0.09, 0.17), rng.uniform(-1, 1)
        home = e[:3, 3] + v(math.cos(a) * 0.7, -0.9, 0.5 * math.sin(a))
        fly, q = v(math.cos(a) * far, -0.5 * abs(math.sin(a)) * far, up), t * 1.0
        now = home + fly * q - v(0, 0, 5.2 * q * q)
        on = 0 < t < 1 and now[2] > 0.08
        with f.passing(move(*(now if on else (0, 0, 1))), turn(unit(v(a, 1, spin)), 500 * q * spin), scale(1 - 0.4 * t if on else NONE)):
            f.block(("stock", "stock3", "blue2")[i % 3], (size * 1.5, size, size), bevel=0.02)


def pool(f, p):
    x, size = p["pool"]
    a = np.linspace(0, TAU, 40)[:-1]
    w = 1 + 0.14 * np.sin(3 * a) + 0.08 * np.sin(7 * a + 2)
    with f.frame(move(x, -1.6, 0) if size > 0 else move(0, -1.6, 0), scale(max(size, NONE), max(size, NONE), 1)):
        f.plate("water", np.stack([w * np.cos(a), 0.8 * w * np.sin(a)], 1), 0.03, 0.02)
        f.ring("foam", 0.6, 0.02, segs=30, thin=6)


# ---------------------------------------------------------------------------------------------------------------------
# How the rings come to lie
# ---------------------------------------------------------------------------------------------------------------------
def mix(a, b, t):
    """A frame between two: `t` of the way, turned the short way round."""
    if t <= 0:
        return a
    q = a[:3, :3].T @ b[:3, :3]
    c = min(max((np.trace(q) - 1) / 2, -1.0), 1.0)
    axis = v(q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1])
    m = a.copy()
    if np.linalg.norm(axis) > 1e-9:
        m = a @ turn(axis, math.degrees(math.acos(c)) * t)
    m[:3, 3] = a[:3, 3] + (b[:3, 3] - a[:3, 3]) * t
    return m


FLAT = 0.35  # how thick a ring is when it lies by itself
# Ring, where its middle is, what it lies on, how far it leans (90 is flat), and which way: 0 to the hero, 90 toward the viewer
HEAP = {
    17: (1.75, 0.75, 0.0, 58, 10), 16: (2.2, 0.85, 0.0, 62, 0), 15: (1.05, 1.9, 0.0, 86, 0), 14: (1.0, 1.85, 0.36, 80, 40), 13: (-0.2, -2.35, 0.0, 90,
        40), 12: (2.3, 0.25, 1.72, 74, -20), 11: (2.35, 1.5, 0.0, 88, 0),
    10: (2.3, 1.5, 0.36, 86, 60), 9: (2.35, 1.45, 0.72, 84, 30), 8: (2.2, 1.0, 0.0, 14, -78), 7: (2.45, 0.62, 0.0, 10, -80), 6: (2.55, 0.2, 0.0, 5,
        -82),
}


def lying(k):
    """The frame of the middle of ring `k` when all is over. Behind the face they lean on each other like dominoes; the end of the tail stays."""
    n = RINGS - 1 - k
    if n < 9:
        x, y, z, lean, face = -1.62 + 0.415 * n, -0.95 + 0.17 * n, 0.0, 24 + 3.6 * n, 34 - 4 * n
    else:
        x, y, z, lean, face = HEAP[k]
    a, b = math.radians(lean), math.radians(face)
    ahead = v(-math.cos(b), -math.sin(b), 0)
    out, up = ahead * math.cos(a) - v(0, 0, math.sin(a)), ahead * math.sin(a) + v(0, 0, math.cos(a))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = np.cross(up, out), up, out
    m[:3, 3] = (x, y, z + girth((k + 0.5) / RINGS) * math.cos(a) + FLAT / 2 * math.sin(a))
    return m


FIRST, NEXT = 3.0, 0.33  # the frame in which the first ring lets go, and how much later each of the others does
STAYS = 6  # so many rings of the tail do not move


def land(e, end, high, t):
    """A frame on its way down to `end`, `t` frames after it let go: it falls from `high`, and hops once."""
    long = 1.2 + 1.5 * math.sqrt(max(high, 0.0) / 3.5)
    q = min(max(t, 0.0) / long, 1.0)
    a = mix(e, end, q)
    a[2, 3] = e[2, 3] + (end[2, 3] - e[2, 3]) * q * q
    if q >= 1:
        a[2, 3] += 0.13 * max(high, 0.0) ** 0.5 * max(0.0, math.sin(math.pi * min((t - long) / 1.6, 1.0)))
    return a


def settle(k, e0, e1, t):
    """The two ends of ring `k`, `t` frames into the fall."""
    t -= FIRST + NEXT * (RINGS - 1 - k)
    if t <= 0 or k < STAYS:
        return e0, e1
    end = lying(k)
    high = (e0[2, 3] + e1[2, 3]) / 2 - end[2, 3]
    return tuple(land(e, end @ move(0, 0, s * FLAT / 2), high, t) for e, s in ((e0, -1), (e1, 1)))


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
# Where steam and dust come from: place, and how far it goes to the right and up; which way it is blown
PUFFS = ((-3.2, -2.0, 0.25, -0.35, 0.3, 165), (-0.9, -2.4, 0.2, 0.7, 0.35, 15), (1.6, -2.4, 0.3, 0.6, 0.6, 30), (-2.3, -2.3, 1.7, 0.1, 1.5, 80))
BED = front(dict(mouth=(-2.35, -1.45, 1.2), look=(52.0, 24.0, 9.0)))  # where the face comes to lie


def drain(sluice=gate, lay=ring, **pose):
    """`sluice` builds the gate in the frame of the mouth, `lay` a ring of the body between two frames."""
    p = {**REST, **pose}
    f = Wash()
    f.live = p["live"] > 0
    face = front(p)
    line = Spine(p["way"], face)
    ends, bigs = [], []
    for k in range(RINGS):
        s = (k + 0.5) / RINGS
        big = 1 + p["swell"][1] * math.exp(-(((s - p["swell"][0]) / 0.12) ** 2))
        hop = p["ripple"][1] * min(0.35 + 1.6 * s, 1.0) * math.exp(-(((s - p["ripple"][0]) / 0.09) ** 2))
        rng = np.random.default_rng(90 + k)
        m = turn("z", 2.2 * p["shift"] * (1 if k % 2 else -1)) @ move(*(rng.uniform(-0.02, 0.02, 2)), 0)
        e0, e1 = settle(k, line.at(k / RINGS) @ m, line.at((k + 1) / RINGS) @ m, p["down"])
        lay(f, k, e0, e1, big, hop)
        ends.append((e0, e1))
        bigs.append(big)
    moss(f, ends, bigs)
    face = land(face, BED, face[2, 3] - BED[2, 3], p["down"] - FIRST)
    # How far the mouth is tilted and where it is turned, for what hangs in it
    p["hang"] = math.degrees(math.asin(face[2, 2])), math.degrees(math.atan2(-face[2, 0], face[2, 1])), math.degrees(math.atan2(-face[1, 2],
        -face[0, 2]))
    with f.frame(face):
        collar(f)
        sluice(f, p)
        lantern(f, p)
    trickle(f, p, face)
    gush(f, p, face)
    drops(f, p)
    crumbs(f, p, line)
    pool(f, p)
    now = {n: (age, size) for n, age, size in p["steam"]}
    for n, (x, y, z, right, up, lean) in enumerate(PUFFS):
        age, size = now.get(n, (0.5, 0.0))
        far = 1 - (1 - age) ** 1.6
        wisp(f, SHEET, drift(SHEET, (x, y, z), right * far, up * far), size, age, seed=n, lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def moved(places, *by):
    """The way of the body with its last places moved; the tail keeps still."""
    keep = len(places) - len(by)
    return (*places[:keep], *(tuple(a + b for a, b in zip(q, w)) for q, w in zip(places[keep:], by)))


def idle(i):
    """The lantern swings and the water runs. It breathes, and with that the rings shift against each other; once it blinks."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.8)
    x, y, z = REST["mouth"]
    lid = {15: 0.2, 16: -0.62, 17: -0.7, 18: -0.1, 19: 0.36}.get(i, REST["gate"] + 0.015 * late)
    return dict(
        way=moved(REST["way"], (0, 0, 0.01 * s), (0, 0, 0.025 * s), (0, 0, 0.035 * s), (0, 0, 0.035 * s)), mouth=(x, y, z + 0.03 * late),
        lamp=(8.0 * math.sin(w - 0.4), 2.0 * s), gate=lid, shift=0.5 * s, run=(i / 24 * 3) % 1.0,
    )


START = {**REST, **idle(0)}


def act(i, last, poses, **fixed):
    """Frame `i` on the way through `poses`, lit as it then stands."""
    return {**START, **play(i, START, poses, **fixed), "live": 1.0 if i else 0.0, "run": (START["run"] + 3 * i / last) % 1.0}


def hit(i):
    """The gate slams shut, and a wave of loosened bricks runs from the mouth to the tail; then it stares, and then it is angry."""
    (x, y, z), way = START["mouth"], START["way"]
    back = dict(mouth=(x + 0.62, y - 0.05, z + 0.22), look=(80.0, 9.0, 16.0), gate=-1.0, lamp=(-24.0, -12.0), trickle=0.35,
                way=moved(way, (0.08, 0, 0), (0.12, 0, 0.05), (0.2, 0, 0.14), (0.42, 0, 0.12)))
    stare = dict(mouth=(x + 0.34, y, z + 0.16), look=(66.0, 2.0, 9.0), gate=0.84, lamp=(-2.0, 3.0), trickle=0.6,
                 way=moved(way, (0.1, 0, 0.04), (0.16, 0, 0.12), (0.2, 0, 0.1), (0.24, 0, 0.0)))
    glare = dict(mouth=(x - 0.12, y, z - 0.1), look=(56.0, -11.0, 2.0), gate=0.1, lamp=(-10.0, -3.0), trickle=1.2,
                 way=moved(way, (0.03, 0, 0), (-0.02, 0, -0.03), (-0.05, 0, -0.06), (-0.08, 0, -0.08)))
    return act(i, 7, [(0, {}), (1, back), (3, stare), (5, glare), (7, {})], ripple=(1.02 - (i - 1) * 0.2, 0.95 if 0 < i < 7 else 0.0),
               crumbs=((i - 0.6) / 6 if 0 < i < 7 else 0.0, 0.93))


def strike(i):
    """It shuts its mouth and swallows hard: a bulge runs up from the tail while it rears. Then it lunges, the gate flies up and all of it comes out;
    and the gate slams on the last of it."""
    (x, y, z), way = START["mouth"], START["way"]
    sink = dict(mouth=(x + 0.25, y, z - 0.5), look=(64.0, -18.0, 5.0), way=moved(way, (-0.1, 0, -0.08), (-0.06, 0, -0.2), (0.06, 0, -0.42),
        (0.18, 0, -0.5)), swell=(0.16, 0.3), lamp=(0.0, 0.0))
    rear = dict(mouth=(x + 1.15, y + 0.1, z + 1.2), look=(60.0, 16.0, 12.0), way=moved(way, (-0.12, 0, 0.05), (0.06, 0, 0.16), (0.48, 0, 0.3),
        (1.0, 0, 0.6)), swell=(0.84, 0.36), lamp=(0.0, -10.0))
    lunge = dict(mouth=(x - 0.66, y - 0.2, z - 0.85), look=(35.0, -3.0, 2.0), way=moved(way, (-0.2, 0, -0.1), (-0.66, 0, -0.5), (-1.1, 0, -1.05),
        (-1.12, 0, -1.25)), swell=(1.05, 0.12), lamp=(0.0, 66.0))
    hold = {**lunge, "mouth": (x - 0.72, y - 0.2, z - 0.94), "swell": (1.1, 0.0), "lamp": (0.0, 58.0)}
    slam = {**lunge, "mouth": (x - 0.68, y - 0.18, z - 1.05), "look": (42.0, -13.0, 2.0), "swell": (1.1, 0.0), "lamp": (0.0, 5.0)}
    back = dict(mouth=(x - 0.28, y - 0.05, z - 0.2), look=(55.0, -10.0, 4.0), way=moved(way, (-0.05, 0, 0), (-0.18, 0, -0.1), (-0.3, 0, -0.24),
        (-0.34, 0, -0.3)), swell=(1.1, 0.0), lamp=(0.0, -6.0))
    lid = {0: START["gate"], 1: 0.0, 2: -0.9, 3: -1.0, 4: -1.0, 5: -0.94, 6: 0.7, 7: 1.0, 8: 0.9, 9: -1.0, 10: -0.96, 11: -1.0, 12: 0.1}.get(i,
        START["gate"])
    water = {6: (0.42, 0.0, 0.9, 0.0), 7: (1.0, 0.0, 1.12, -0.12), 8: (0.975, 0.0, 1.12, 0.25), 9: (0.98, 0.3, 1.0, 0.8),
             10: (0.98, 0.58, 0.72, 1.5)}.get(i, (0.0,) * 4)
    return act(i, 13, [(0, {}), (2, sink), (5, rear), (7, lunge), (8, hold), (9, slam), (11, back), (13, {})], gate=lid, gush=water,
               trickle={0: 1.0, 1: 0.6, 12: 0.7, 13: 1.0}.get(i, 0.0), jam={4: 1.0, 5: -1.2}.get(i, 0.0),
               pool=(-3.35, {9: 0.45, 10: 0.95, 11: 0.8, 12: 0.4}.get(i, 0.0)),
               splash=((-3.3, -2.2, 1.6, (i - 6.4) / 5, 0.9), (-2.9, -2.0, 1.4, (i - 8.6) / 4, 0.8)))


def fall(i):
    """The far end of the arch lets go first. The face comes down and leans back, and behind it one ring after another falls on the last, until only
    the tail is where it was. Then the light goes out and the gate slides shut."""
    (x, y, z), way = START["mouth"], START["way"]
    jolt = dict(mouth=(x + 0.4, y, z + 0.5), look=(68.0, 16.0, 12.0), gate=1.0, lamp=(-20.0, 14.0),
                way=moved(way, (0.05, 0, 0), (0.1, 0, 0.08), (0.2, 0, 0.2), (0.35, 0, 0.34)))
    give = dict(mouth=(x + 0.1, y, z - 0.05), look=(60.0, -14.0, -4.0), gate=0.3, lamp=(16.0, -6.0),
                way=moved(way, (0.02, 0, 0), (0.04, 0, -0.04), (0.05, 0, -0.1), (0.05, 0, -0.12)))
    bare = {**give, "way": moved(way, (0.1, 0, 0.05), (0.2, 0, 0.1), (0.2, 0, 0.1), (0.1, 0, 0.0))}
    lid = [(0, START["gate"]), (1, 1.0), (3, 0.3), (5, 0.95), (6, -0.1), (7, 0.32), (8, 0.2), (12, 0.12), (14, -0.98), (15, -0.92)]
    lamp = [(0, START["lamp"]), (1, (-20.0, 14.0)), (3, (16.0, -6.0)), (5, (-6.0, 26.0)), (7, (14.0, -12.0)), (9, (-9.0, 4.0)), (11, (5.0, 0.0)),
            (13, (0.0, 0.0)), (15, (0.0, 0.0))]
    puffs = ((0, 5.0, 6.0, 0.55), (1, 5.4, 6.5, 0.5), (2, 9.5, 6.0, 0.5), (3, 11.6, 5.2, 0.42))
    p = act(i, 15, [(0, {}), (1, jolt), (3, give), (7, bare), (15, bare)], down=float(i), trickle={0: 1.0, 1: 0.8, 2: 0.6, 3: 0.4}.get(i, 0.0),
            puddle=(*START["puddle"][:2], through([(0, 1.0), (4, 0.95), (12, 1.75), (15, 1.8)], i)), jam=through([(0, 0.0), (4, 0.0), (6, 6.0),
                (8, 4.0), (15, 4.0)], i),
            lit=0.0 if i == 10 or i > 11 else 1.0, ripple=(0.96, {1: 0.4, 2: 0.25}.get(i, 0.0)), crumbs=((i - 4.6) / 6 if 5 <= i < 11 else 0.0, 0.9),
            splash=((-2.6, -2.2, 0.3, (i - 4.6) / 5, 0.8), (0, 0, 0, 0, 0)), steam=[(n, (i - at_) / long, size) for n, at_, long,
                size in puffs if 0 < (i - at_) / long < 1])
    p["gate"], p["lamp"] = through(lid, i), through(lamp, i)
    return p


STUFFS = {
    "stock": stuff((228, 184, 112), (84, 50, 22), 1.0, 0.4, 0.75),
    "stock2": stuff((200, 146, 88), (76, 40, 20), 1.0, 0.45, 0.75),
    "stock3": stuff((244, 212, 150), (92, 58, 28), 1.0, 0.34, 0.75),
    "blue": stuff((116, 126, 164), (24, 26, 48), 1.0, 0.45, 0.75),
    "blue2": stuff((146, 152, 180), (30, 32, 54), 1.0, 0.42, 0.75),
    "mortar": stuff((150, 122, 100), (60, 40, 32), 1.0, 0.2, 0.6),
    "stone": stuff((240, 230, 208), (70, 58, 62), 0.9, 0.34, 0.95),
    "stone2": stuff((216, 206, 194), (64, 54, 60), 1.0, 0.38, 0.95),
    "lit": stuff((176, 82, 60), (70, 20, 20), 1.0, 0.4, 0.8),
    "lit2": stuff((116, 50, 56), (44, 12, 22), 1.0, 0.5, 0.8),
    "lit3": stuff((74, 36, 50), (28, 10, 20), 1.0, 0.5, 0.8),
    "moss": stuff((136, 170, 74), (38, 58, 18), 1.0, 0.4, 0.8),
    "moss2": stuff((176, 202, 96), (50, 72, 22), 1.0, 0.3, 0.7),
    "leaf": stuff((92, 158, 158), (12, 44, 52), 1.0, 0.42),
    "leaf2": stuff((150, 200, 190), (20, 56, 60), 1.0, 0.4),
    "glass3": stuff((120, 132, 140), (24, 30, 42), 1.0, 0.5),
    "slit": stuff((60, 20, 26), (30, 8, 14), 1.0, 0.0, 0.7),
    "water": stuff((112, 178, 164), (18, 62, 62), 1.0, 0.3, 0.8),
    "water2": stuff((178, 222, 204), (30, 82, 80), 0.9, 0.2, 0.7),
    "foam": stuff((240, 250, 238), (60, 96, 96), 0.6, 0.0, 0.6),
}


# ---------------------------------------------------------------------------------------------------------------------
# The penstock: an iron gate on a screw, half down before the mouth like a heavy lid
# ---------------------------------------------------------------------------------------------------------------------
HALF = 0.2  # where the lower edge of its gate is at rest
TALL = 2.12  # how high its gate is
STEM = 3.05  # how far the end of the screw is above the lower edge
HEAD, WHEEL = 2.0, 2.42  # how high the head of the frame and the hand wheel are


def penstock(f, p):
    """Two posts before the stones, the gate between them, and the screw that lifts it: it rises through the hand wheel, whose hub is the nut."""
    y = p["gate"]
    with f.frame(move(0, y, 0.52), turn("z", p["jam"])):
        low = [(1.16 * q, 0.05 * q * q) for q in np.linspace(-1, 1, 11)]
        f.plate("leaf", [*low, (1.16, TALL), (-1.16, TALL)], 0.08)
        f.plate("lip", [*low, *((x, z + 0.17) for x, z in low[::-1])], 0.12, 0.05)
        for z in (0.62, 1.12, 1.62):
            f.block("leaf2", (2.16, 0.1, 0.12), (0, z, 0.09), 0.02)
        for x in (-0.56, 0.56):
            f.block("leaf2", (0.1, TALL - 0.4, 0.1), (x, TALL / 2 + 0.1, 0.08), 0.02)
        f.rivets("lip", [(x, z, 0.04) for x in (-0.98, -0.3, 0.3, 0.98) for z in (0.4, 0.87, 1.37, 1.87)], 0.055)
        # The foot that the screw is held in, and the screw
        f.block("brass", (0.46, 0.42, 0.24), (0, 1.42, 0.16), 0.05)
        with f.frame(move(0, 1.5, 0.24), turn("x", -90)):
            n = 15
            f.lathe("steel", [q for i in range(n) for q in ((0.075, i * (STEM - 1.5) / n), (0.125, (i + 0.5) * (STEM - 1.5) / n))]
                    + [(0.075, STEM - 1.5),
                (0.02, STEM - 1.48)], 16, crease=20)
            f.ball("brass", (0, 0, STEM - 1.42), 0.13, 14)
    for s in (-1, 1):
        f.block("frame", (0.24, HEAD + 1.12, 0.3), (s * 1.24, (HEAD - 1.12) / 2, 0.52), 0.03)
        f.block("frame", (0.4, 0.24, 0.42), (s * 1.24, -1.12, 0.5), 0.04)
        f.block("frame", (0.36, 0.2, 0.38), (s * 1.24, 0.1, 0.5), 0.04)
        f.rivets("brass", [(s * 1.24, q, 0.67) for q in (-0.7, 0.75, 1.4)], 0.07)
    f.block("frame", (2.9, 0.3, 0.5), (0, HEAD, 0.62), 0.05)
    f.block("brass", (3.0, 0.07, 0.56), (0, HEAD + 0.17, 0.62), 0.015)
    with f.frame(move(0, HEAD + 0.16, 0.76), turn("x", -90)):
        f.lathe("frame", [(0.42, 0.0), (0.36, 0.08), (0.24, 0.14), (0.2, 0.26)], 24)
        with f.spinning("z", (y - HALF) * 200):
            with f.frame(move(0, 0, WHEEL - HEAD - 0.16)):
                f.ring("lake", 0.86, 0.095, segs=40)
                f.lathe("brass", [(0.14, -0.14), (0.27, -0.12), (0.27, 0.12), (0.2, 0.2), (0.14, 0.2)], 20)
                for i in range(6):
                    c, q = math.cos(i / 6 * TAU + 0.35), math.sin(i / 6 * TAU + 0.35)
                    f.tube("lake", [(0.2 * c, 0.2 * q, 0), (0.86 * c, 0.86 * q, 0)], 0.06, 10)
                    f.tube("boxwood", [(0.86 * c, 0.86 * q, 0.04), (0.86 * c, 0.86 * q, 0.3)], [0.055, 0.075], 10)


def nodding(i):
    """It fights with sleep: the lid sinks lower and lower, and then flies up."""
    return {**idle(i), "gate": through([(0, HALF), (5, 0.14), (13, -0.3), (16, -0.66), (17, -0.7), (19, 0.42), (21, 0.3), (24, HALF)], i)}


def gate_hit(i):
    return {**hit(i), "gate": through([(0, HALF), (1, -1.0), (3, 0.84), (5, -0.12), (7, HALF)], i)}


def gate_strike(i):
    pose = strike(i)
    return {**pose, "gate": {0: HALF, 12: -0.2, 13: HALF}.get(i, pose["gate"])}


def gate_fall(i):
    pose = fall(i)
    return {**pose, "gate": HALF if i == 0 else pose["gate"]}


# ---------------------------------------------------------------------------------------------------------------------
# The iron tunnel: rings of cast segments, bolted together flange to flange
# ---------------------------------------------------------------------------------------------------------------------
SEGMENTS, CURVE = 6, 7  # how many make a ring, and by how many points each is round


def segment(f, mat, e0, e1, r0, r1, a0, a1, deep):
    """A curved plate between two angles, from one end of the ring to the other."""
    a = np.linspace(a0, a1, CURVE)
    pts = np.vstack([rim(e, r - k, a) for k in (0.0, deep) for e, r in ((e0, r0), (e1, r1))])
    o0, o1, i0, i1 = (CURVE * k for k in range(4))
    quads = [
        q
        for j in range(CURVE - 1)
        for q in ((o0 + j, o0 + j + 1, o1 + j + 1, o1 + j), (o1 + j, o1 + j + 1, i1 + j + 1, i1 + j), (i0 + j, i0 + j + 1, o0 + j + 1, o0 + j))
    ]
    quads += [(i0, o0, o1, i1), (o0 + CURVE - 1, i0 + CURVE - 1, i1 + CURVE - 1, o1 + CURVE - 1)]
    f.add(mat, pts, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def cast(f, k, e0, e1, big, hop):
    """Ring number `k` in iron. The joints of the segments are staggered, as they are laid."""
    rng = np.random.default_rng(60 + k)
    r0, r1 = (girth((k + q) / RINGS) * big for q in (0, 1))
    m0, m1 = e0 @ move(0, 0, -0.03), e1 @ move(0, 0, 0.03)
    part = loft(f, "mortar", m0, m1, r0 - 0.06, r1 - 0.06)
    loft(f, "mortar", m0, m0, r0 - 0.06, r0 - WALL, part=part)
    loft(f, "mortar", m1, m1, r1 - WALL, r1 - 0.06, part=part)
    loft(f, "hole", m0, m1, r0 - WALL, r1 - WALL, True)
    deep = RINGS - 1 - k
    if deep < 5:
        # Inside, the flanges stand out like ribs in the light of the lantern
        for e, r in ((e0, r0), (e1, r1)):
            loft(f, ("lit", "lit", "lit2", "lit2", "lit3")[deep], e @ move(0, 0, -0.03), e @ move(0, 0, 0.03), r - WALL - 0.07, r - WALL - 0.07, True)
        loft(f, ("lit", "lit", "lit2", "lit2", "lit3")[deep], e0, e1, r0 - WALL - 0.01, r1 - WALL - 0.01, True)
    long = float(np.linalg.norm(e1[:3, 3] - e0[:3, 3]))
    for i in range(SEGMENTS):
        a0, a1 = ((i + q + 0.5 * (k % 2)) / SEGMENTS * TAU for q in (0, 1))
        out = hop * (0.16 + 0.2 * rng.random()) * (1 if i % 2 else 0.3)
        q = rng.random()
        mat = "lead" if q < 0.17 else "plate2" if q < 0.42 else "plate"
        segment(f, mat, e0 @ move(0, 0, 0.04), e1 @ move(0, 0, -0.04), r0 + out, r1 + out, a0 + 0.02, a1 - 0.02, 0.13)
        # The flange along the joint, with a bolt at each end
        with f.frame(e0, turn("z", math.degrees(a0)), move(r0 + 0.02 + out * 0.5, 0, long / 2)):
            f.block("flange", (0.13, 0.09, max(long - 0.12, 0.05)), bevel=0.01)
        spots = [(a0 + (a1 - a0) * w) for w in (0.2, 0.5, 0.8)]
        for a in spots:
            d = v(math.cos(a), math.sin(a), 0)
            with f.frame(e0):
                f.rivets("bolt", [d * (r0 + out - 0.005) + v(0, 0, long * 0.5)], 0.062, d)
    for e, r, z in ((e0, r0, 0.0), (e1, r1, -0.05)):
        with f.frame(e, move(0, 0, z)):
            f.lathe("flange", [(r - 0.05, 0.0), (r + 0.085, 0.0), (r + 0.085, 0.05), (r - 0.05, 0.05)], 36)


def bolted(f, p):
    """The gate, and the bolts of the mouth."""
    gate(f, p)
    for i in range(STONES):
        a = (i + 0.5) / STONES * TAU + math.pi / 2
        for r in (OPEN + 0.12, RIM - 0.1):
            f.rivets("bolt", [(r * math.cos(a + 0.12 * s), r * math.sin(a + 0.12 * s), 0.38) for s in (-1, 1)], 0.05)


FOES = {"drain": dict(make=drain, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(104, 12, 19), stuffs=STUFFS, hand=["--glow", 1.3],
                      **VIEW)}
FOES["drain_gate"] = dict(
    FOES["drain"], make=functools.partial(drain, penstock), clips=dict(idle=nodding, hit=gate_hit, strike=gate_strike, fall=gate_fall),
    stuffs={
        **STUFFS,
        # Red brick with bands of white
        "stock": stuff((206, 92, 66), (76, 20, 18), 1.0, 0.4, 0.75),
        "stock2": stuff((172, 68, 58), (66, 16, 18), 1.0, 0.45, 0.75),
        "stock3": stuff((228, 124, 86), (84, 30, 20), 1.0, 0.34, 0.75),
        "blue": stuff((246, 226, 184), (86, 58, 44), 0.95, 0.34, 0.75),
        "blue2": stuff((222, 196, 158), (78, 52, 42), 1.0, 0.38, 0.75),
        "mortar": stuff((128, 92, 86), (52, 32, 32), 1.0, 0.2, 0.6),
        "leaf": stuff((74, 122, 186), (14, 30, 64), 1.0, 0.42),
        "leaf2": stuff((120, 166, 214), (18, 40, 72), 1.0, 0.4),
        "lip": stuff((226, 232, 238), (34, 42, 64), 0.9, 0.3),
        "frame": stuff((150, 158, 186), (26, 28, 50), 1.0, 0.5),
        "water": stuff((108, 170, 206), (16, 50, 78), 1.0, 0.3, 0.8),
        "water2": stuff((176, 216, 236), (28, 70, 96), 0.9, 0.2, 0.7),
        "foam": stuff((236, 246, 252), (58, 84, 108), 0.6, 0.0, 0.6),
    },
)
FOES["drain_rings"] = dict(
    FOES["drain"], make=functools.partial(drain, bolted, cast),
    stuffs={
        **STUFFS,
        "plate": stuff((150, 168, 200), (24, 30, 56), 1.0, 0.42, 0.85),
        "plate2": stuff((122, 140, 178), (20, 26, 50), 1.0, 0.46, 0.85),
        "lead": stuff((222, 104, 66), (84, 26, 14), 1.0, 0.4, 0.85),  # red lead, where a segment is new
        "flange": stuff((206, 218, 236), (36, 42, 68), 1.0, 0.3, 0.8),
        "bolt": stuff((250, 196, 96), (96, 54, 10), 1.0, 0.2, 0.7),
        "mortar": stuff((70, 76, 104), (20, 22, 40), 1.0, 0.3, 0.6),
        "stone": stuff((186, 198, 222), (32, 38, 64), 1.0, 0.36, 0.95),
        "stone2": stuff((160, 174, 204), (28, 34, 60), 1.0, 0.4, 0.95),
        "moss": stuff((190, 94, 44), (70, 26, 10), 1.0, 0.4, 0.8),  # rust
        "moss2": stuff((226, 142, 72), (88, 40, 14), 1.0, 0.3, 0.7),
        "leaf": stuff((236, 176, 72), (92, 50, 10), 1.0, 0.4),
        "leaf2": stuff((74, 70, 92), (18, 14, 26), 1.0, 0.4),
        "stock": stuff((150, 168, 200), (24, 30, 56), 1.0, 0.42),
        "stock3": stuff((190, 94, 44), (70, 26, 10), 1.0, 0.4),
        "blue2": stuff((206, 218, 236), (36, 42, 68), 1.0, 0.3),
    },
)
