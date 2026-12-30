"""The Columbian, the grandest of the hand presses, reared up: the eagle that crowned the real one has its white head and its wings again, spread as
wide as they go, and holds up the two leather balls that the type was inked with. When the frame gives way it pulls one last sheet.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import paw, turned
from kit import LETTERS, TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from press import FACE, bent, leaf, pillar, squirt
from steam import facing
from still import play, shift

NONE = 1e-4

REST = dict(
    hips=(0.35, 0.0, 1.85),  # the middle of the bed
    tilt=3.0,  # of the whole trunk; less than 0 is forward
    twist=0.0,  # about the upright axis
    rise=(1.95, 1.95),  # how high the crown stands above the bed on the near and the far side; less buckles the pillars
    platen=0.56,  # how far the platen stands open
    feet=((0.05, -1.15), (0.45, 1.25)),
    # Each arm: the way from shoulder to wrist (degrees, 90 is up, 180 ahead), how far, how far out to the side, where the elbow gives (0 back,
    # 90 out), and how far the ball is bent forward at the wrist
    near=(84.0, 1.85, 1.2, 112.0, 4.0),
    far=(100.0, 1.85, 1.2, 108.0, 8.0),
    head=(-0.5, 1.3),  # from the crown
    nod=-4.0,
    look=14.0,  # the head turned to the side
    loll=0.0,  # and hanging to the near side
    gape=10.0,
    lids=0.22,  # 1 is shut
    spread=1.0,  # of the wings: 0 folded
    beat=(0.0, 0.0),  # degrees that the near and the far wing are raised
    sweep=0.0,  # degrees that both reach forward
    feed=0.0,  # lines the sheet has moved on
    tongue=((-1.0, 0.04), (-1.15, -0.2), (-1.12, -0.55), (-1.22, -0.88), (-1.5, -0.98), (-1.72, -0.78)),  # from the lip on, seen from the hips
    last=0.0,  # how far the last sheet has come out
    spill=0.0,  # seconds since the forme burst
    drops=(),  # ink in the air: (x, y, z, size)
    loose=(),  # feathers that have come off: (x, y, z, how far turned, size)
    splat=0.0,  # the ink that the near ball leaves in the air where it strikes
)

VIEW = dict(yaw=48, raised=8, room=(10, 18, 26))
FACING = 16.0  # both wings are turned a little toward the viewer
SHEET = facing(VIEW["yaw"], VIEW["raised"])


# ---------------------------------------------------------------------------------------------------------------------
# The eagle
# ---------------------------------------------------------------------------------------------------------------------
def eagle(f, p):
    """Looks along -x. A bald eagle: the head and the neck are enamelled white, down to a ruff of gilt."""
    f.tube("plume", curve([(0.02, 0, -1.3), (0.06, 0, -0.95), (0.14, 0, -0.35), (0.0, 0, 0.16)], 18), [0.4, 0.74, 0.56, 0.42], 26)
    rows = (((-0.02, -1.12), 0.66, 0.62, "brass", 12), ((0.02, -0.86), 0.78, 0.62, "gilt", 13), ((0.1, -0.56), 0.7, 0.6, "plume", 13),
        ((0.14, -0.26), 0.57, 0.56, "plume", 12), ((0.08, 0.04), 0.45, 0.48, "plume", 10))
    for row, ((x, z), r, long, mat, n) in enumerate(rows):
        m = aim((x, 0, z), unit(v(0.05 + 0.09 * row, 0, -0.85)))
        for i in range(n):
            a = (i + 0.5 * (row % 2)) / n * TAU
            out = v(math.cos(a), math.sin(a), 0)
            with f.frame(m):
                leaf(f, mat, out * r * 0.86, unit(out * 0.5 + v(0, 0, 0.85)), unit(out * 0.85 - v(0, 0, 0.5)), long, 0.4, 0.07)
    f.ball("plume", (-0.14, 0, 0.26), (0.56, 0.43, 0.43), 30)
    # The crest, swept back
    for i, (y, z, long) in enumerate(((0, 0.64, 1.0), (-0.17, 0.58, 0.95), (0.17, 0.58, 0.95), (-0.3, 0.46, 0.85), (0.3, 0.46, 0.85),
        (-0.38, 0.28, 0.7), (0.38, 0.28, 0.7))):
        leaf(f, "plume", v(-0.3 + 0.08 * (i > 2), y, z), unit(v(1, y * 0.5, 0.3 - 0.12 * (i > 2) - 0.16 * (i > 4))), unit(v(-0.2, y * 1.4, 1.0)),
            long, 0.3, 0.07)
    # Beak
    with f.frame(move(-0.52, 0, 0.2)):
        f.tube("gilt", curve([(0.14, 0, 0.05), (-0.24, 0, 0.13), (-0.56, 0, 0.03), (-0.72, 0, -0.2), (-0.68, 0, -0.56)], 26),
            [0.35, 0.34, 0.27, 0.17, 0.012], 20, flat=0.8)
        for s in (-1, 1):
            f.ball("hole", (-0.18, s * 0.255, 0.22), (0.1, 0.05, 0.06), 12)
        with f.frame(move(0.06, 0, -0.16), turn("y", -p["gape"])):
            f.tube("gilt", curve([(0.05, 0, 0.0), (-0.22, 0, -0.04), (-0.48, 0, -0.06)], 14), [0.21, 0.17, 0.02], 16, flat=1.1)
            f.block("lake", (0.5, 0.17, 0.05), (-0.22, 0, 0.12), 0.02)
        f.ball("maw", (0.08, 0, -0.1), (0.2, 0.22, 0.14), 14)
    # Eyes: large and yellow, under a brow like a lintel
    r, g = 0.235, p["lids"]
    for s in (-1, 1):
        with f.frame(move(-0.42, s * 0.3, 0.33), turn("z", -s * 58)):
            # From here -x is the way it looks
            f.ball("eye", (0, 0, 0), r, 24)
            with f.frame(turn("z", s * 16), turn("y", -90 + 4)):
                q = np.radians(np.linspace(0, 27, 5))
                f.lathe("hole", [(math.sin(x) * (r + 0.012), math.cos(x) * (r + 0.012)) for x in q[::-1]], 22, crease=80)
                with f.frame(turn("x", 10), turn("y", 12)):
                    f.lathe("glint", [(0.045, r + 0.01), (0.04, r + 0.02), (0.004, r + 0.022)], 10, crease=80)
            cap = [(math.cos(q) * (r + 0.035), math.sin(q) * (r + 0.035)) for q in np.linspace(0, math.pi / 2, 8)]
            with f.frame(turn("y", 58 - 112 * g)):
                f.lathe("plume", [(r - 0.01, 0.0), *cap], 26, crease=60)
        f.beam("gilt", (-0.8, s * 0.2, 0.4), (0.06, s * 0.52, 0.64), 0.26, 0.15, bevel=0.03)


def wing(f, p, s):
    """A wing as on a coat of arms: the arm rises from the shoulder to the wrist, and the feathers fan out from it, the leading one upright."""
    w, raised = p["spread"], p["beat"][0 if s < 0 else 1]
    lay = lambda a, b: b + (a - b) * w  # spread, folded
    bone = [(0.0, 0.0), (lay(1.25, 0.3), lay(0.25, 0.75)), (lay(2.35, 0.42), lay(1.1, 0.55))]
    spot = lambda u: np.array([np.interp(u, (0, 0.45, 1), [q[k] for q in bone]) for k in (0, 1)])
    with f.frame(move(0.42, s * 0.62, 0.2), turn("z", s * p["sweep"] + FACING), turn("x", s * raised), turn("y", 6)):
        # Coverts lie before the long feathers, and small ones hide where both begin
        for row, (n, long, wide, x, mats) in enumerate(((12, 1.0, 0.56, 0.0, ("gilt", "brass")), (9, 0.55, 0.5, -0.09, ("lake", "lake")),
            (8, 0.29, 0.44, -0.17, ("gilt", "brass")))):
            for i in range(n):
                u = i / (n - 1)
                a = math.radians(lay(-60 + 130 * u ** 0.92, -96 + 30 * u))
                far = long * lay(1.5 + 1.15 * math.sin(math.pi * (0.06 + 0.62 * u)), 1.9 + 0.5 * u)
                y, z = spot(u)
                leaf(f, mats[(i + row) % 2], v(x - 0.016 * i, s * y, z), v(0, s * math.cos(a), math.sin(a)), v(-1, 0, 0), far,
                    wide * (0.86 + 0.2 * u), 0.06, 0.4)
        way = curve([(-0.2, s * y, z) for y, z in bone], 20)
        f.tube("gilt", way, [0.3, 0.26, 0.24, 0.2, 0.17], 18, flat=0.8, up=(1, 0, 0))
        f.ball("gilt", (-0.2, s * bone[2][0], bone[2][1]), 0.24, 18)


# ---------------------------------------------------------------------------------------------------------------------
# Arms
# ---------------------------------------------------------------------------------------------------------------------
def ball(f, s):
    """An ink ball, z up from the wrist: a stock of turned wood with a cup, and the leather stuffed with wool and nailed to it."""
    f.lathe("gilt", [(0.0, -0.16), (0.22, -0.16), (0.26, -0.08), (0.26, 0.1), (0.2, 0.16), (0.0, 0.16)], 22)
    f.lathe("mahogany", [(0.0, 0.12), (0.13, 0.14), (0.17, 0.34), (0.13, 0.5), (0.24, 0.62), (0.5, 0.74), (0.56, 0.84), (0.0, 0.84)], 26, crease=50)
    f.lathe("sheepskin", [(0.5, 0.8), (0.62, 0.84), (0.74, 0.98), (0.77, 1.16), (0.72, 1.32)], 34, crease=60)
    f.ball("sheepskin", (0, 0, 1.14), (0.76, 0.76, 0.5), 34)
    f.ball("wetink", (0, 0, 1.3), (0.7, 0.7, 0.4), 34)
    # Folds where the leather is gathered, a nail on each, and ink that has run down between them
    for i in range(12):
        a = i / 12 * TAU
        c = v(math.cos(a), math.sin(a), 0)
        f.tube("sheepskin", [c * 0.57 + v(0, 0, 0.8), c * 0.71 + v(0, 0, 0.92), c * 0.765 + v(0, 0, 1.1)], [0.045, 0.045, 0.012], 8)
        with f.frame(aim(c * 0.6 + v(0, 0, 0.82), unit(c + v(0, 0, -0.35)))):
            f.lathe("brass", [(0.055, 0), (0.045, 0.04), (0, 0.055)], 8, crease=80)
    for i, long in enumerate((0.2, 0.1, 0.26, 0.13, 0.07, 0.22, 0.12)):
        a = (i + 0.3) / 7 * TAU
        c = v(math.cos(a), math.sin(a), 0)
        low = 1.2 - long
        f.tube("wetink", [c * 0.68 + v(0, 0, 1.36), c * 0.755 + v(0, 0, 1.22), c * (0.775 - 0.08 * long) + v(0, 0, low)], [0.09, 0.07, 0.06], 10)
    with f.frame(turn("z", 200)):
        f.tube("glint", [v(0.46 * math.cos(q), 0.46 * math.sin(q), 1.6) for q in np.linspace(-0.6, 0.5, 9)], [0.012, 0.035, 0.035, 0.012], 8)


def blot(f, at, size):
    """Ink that a ball has thrown against the air, flat toward the viewer and behind the ball."""
    with f.frame(move(*at), SHEET, move(0.16, 0.05, -0.75), scale(max(size, NONE))):
        pts = []
        for i, long in enumerate((1.0, 0.82, 1.14, 0.8, 1.12, 0.84, 1.15, 0.8)):
            a = (i + 0.15) / 8 * TAU
            for da, r in ((-0.36, 0.6), (-0.17, 0.66), (-0.1, long * 0.82), (-0.13, long * 0.93), (0.0, long), (0.13, long * 0.93),
                (0.1, long * 0.82), (0.17, 0.66)):
                pts.append((r * math.cos(a + da), r * math.sin(a + da)))
        f.plate("wetink", pts, 0.05)
        for i in range(7):
            a = (i + 0.31) / 7 * TAU
            r = (1.12, 0.95, 1.05)[i % 3]
            f.plate("wetink", [(r * math.cos(a) + 0.07 * math.cos(q), r * math.sin(a) + 0.07 * math.sin(q)) for q in np.arange(10) / 10 * TAU], 0.05)


def arm(f, at, spec, s, about, splat):
    """From the shoulder to the ball: the lever of the press and its rod."""
    a, far, out, give, wrist = spec
    c = math.radians(a)
    flat = math.sqrt(max(far * far - out * out, 0.01))
    to = at + about @ v(math.cos(c) * flat, s * out, math.sin(c) * flat)
    g = math.radians(give)
    way = about @ (v(-math.sin(c), 0, math.cos(c)) * math.cos(g) + v(0, s, 0) * math.sin(g))
    e = bent(at, to, 1.2, 1.15, way)
    d = unit(e - at)
    side = about @ v(0, s, 0)
    f.beam("press", at + d * 0.1, e, 0.36, 0.46, up=np.cross(d, v(1, 0.2, 0.3)), bevel=0.06, taper=0.8)
    f.ball("press", at, 0.5, 26)
    with f.frame(aim(at + side * 0.3, side)):
        f.lathe("gilt", [(0.4, -0.05), (0.42, 0.08), (0.3, 0.16), (0.12, 0.18), (0.12, 0.3), (0, 0.3)], 24)
        for i in range(8):
            q = i / 8 * TAU
            leaf(f, "brass", v(math.cos(q) * 0.13, math.sin(q) * 0.13, 0.17), v(math.cos(q), math.sin(q), 0), v(0, 0, 1), 0.25, 0.15, 0.05)
    along = unit(to - e)
    axle = unit(np.cross(d, along)) if np.linalg.norm(np.cross(d, along)) > 0.05 else side
    f.rod("gilt", e - axle * 0.27, e + axle * 0.27, 0.27, segs=22)
    f.rod("iron", e - axle * 0.33, e + axle * 0.33, 0.1, segs=12)
    turned(f, "steel", e, to, [(0.13, 0), (0.17, 0.2), (0.13, 0.75), (0.2, 0.86), (0.2, 1)], 18)
    # The wrist bends in the plane in which the arm swings
    n = about @ v(0, -1, 0)
    n = unit(n - along * along.dot(n))
    with f.frame(move(*to), turn(n, wrist), aim((0, 0, 0), along, up=side)):
        ball(f, s)
        where = (f.at @ v(0, 0, 1.0, 1))[:3]
    if s < 0:
        blot(f, where, splat)


# ---------------------------------------------------------------------------------------------------------------------
# What it prints
# ---------------------------------------------------------------------------------------------------------------------
OWN = {
    "F": ([[(0.5, 1), (0, 1), (0, 0)], [(0, 0.52), (0.4, 0.52)]], 0.5),
    "I": ([[(0.0, 1), (0.0, 0)]], 0.0),
    "N": LETTERS["N"],
    "S": ([[(0.52, 0.84), (0.42, 0.97), (0.24, 1.0), (0.07, 0.92), (0.04, 0.72), (0.16, 0.57), (0.4, 0.46), (0.53, 0.3), (0.5, 0.1), (0.32, 0.0),
        (0.12, 0.03), (0.0, 0.18)]], 0.53),
}
WIDE = 1.5


def sheet(f, p):
    """The printed sheet, in the frame of the hips but upright: from the bed over the lip and down to the floor. The last one says that it is one."""
    way = curve([(0.7, 0, 0.36), (0.0, 0, 0.36), (-0.62, 0, 0.36), *((x, 0, z + 0.2) for x, z in p["tongue"])], 90)
    f.ribbon("paper", way, WIDE, 0.03, side=(0, 1, 0))
    n = len(way)

    def strip(mat, a, b, u0, u1, lift):
        q = np.linspace(a, b, 5) * (n - 1)
        piece = np.stack([np.interp(q, np.arange(n), way[:, k]) for k in range(3)], 1)
        with f.named("print" if mat == "ink" else f.home), f.turning("z", 0):  # solid ink that throws no shadow on the paper
            f.ribbon(mat, piece, WIDE, 0.012, u=(u0, u1), lift=lift)

    pitch, first, gone = 0.0445, 0.31, p["last"]
    for i in range(-2, 15):
        a = first + (i + 2 * (p["feed"] % 1.0)) * pitch
        # The last sheet pushes the lines before it
        a += gone * 0.52
        k = max(0.02, min(1.0, (a - first) / 0.02, (0.955 - a) / 0.02))
        a = min(a, 0.96)
        for s in (-1, 1):
            for u0, u1 in ((-0.4, -0.17), (-0.13, 0.1), (0.14, 0.4)) if i % 2 else ((-0.4, -0.02), (0.02, 0.2)):
                strip("ink", a, a + 0.02 * k, u0, u1, s * 0.02)
    for s in (-1, 1):
        for u in (-0.465, 0.445):
            strip("lake", 0.3, 0.985, u, u + 0.02, s * 0.018)

    # The letters lie on the sheet: x runs from its far edge to the near one, y back into the mouth
    high, weight = 0.44, 0.2
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    base = 1.1 + 1.35 * gone

    def lie(q):
        t = np.clip(base - q[:, 1], 0, long[-1])
        at = np.stack([np.interp(t, long, way[:, k]) for k in range(3)], 1)
        d = np.stack([np.interp(t + 0.04, long, way[:, k]) - np.interp(t - 0.04, long, way[:, k]) for k in range(3)], 1)
        d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        normal = np.cross(d, np.array([0.0, -1.0, 0.0]))
        return at + normal * q[:, 2:3] + np.outer(-q[:, 0], [0.0, 1.0, 0.0])

    word, gap = "FINIS", 0.3
    total = sum(OWN[c][1] + gap for c in word) - gap
    with f.shaped(lie), f.named("print"):
        x = -total * high / 2
        for ch in word:
            strokes, wide = OWN[ch]
            for line in strokes:
                for a, b in zip(line, line[1:]):
                    a, b = v(x + a[0] * high, a[1] * high), v(x + b[0] * high, b[1] * high)
                    # In short pieces, so that a stroke bends with the paper
                    parts = max(1, round(np.linalg.norm(b - a) / 0.1))
                    d = unit(np.append(b - a, 0))[:2] * weight * high / 2
                    q = v(-d[1], d[0])
                    for k in range(parts):
                        a1, b1 = a + (b - a) * k / parts - d * (k == 0), a + (b - a) * (k + 1) / parts + d * (k == parts - 1)
                        with f.frame(scale(1.0 if gone > 0.01 else NONE)):
                            f.plate("ink", [a1 - q, b1 - q, b1 + q, a1 + q], 0.02, 0.045)
            x += (wide + gap) * high


SORTS = 21


def sorts(f, p, there):
    """The type of the forme. `there` is where the bed stands; when the frame breaks they fly out and lie about."""
    rng = np.random.default_rng(3)
    t = p["spill"]
    for i in range(SORTS):
        x, y = -0.48 + 0.32 * (i % 3), -0.87 + 0.29 * (i // 3)
        a, b, c, spin, late = rng.uniform(-1, 1, 5)
        home = there @ move(x, y, 0.36)
        q = max(t - 0.05 - 0.04 * (late + 1), 0.0)
        m = home
        if q > 0:
            start = home[:3, 3]
            # To the sides, so that the last sheet can be read
            fly = v(-1.9 + 1.7 * a, math.copysign(1.5 + 1.7 * abs(b), y + 0.1 * b), 3.6 + 1.4 * c)
            g = 13.0
            land = (fly[2] + math.sqrt(fly[2] ** 2 + 2 * g * max(start[2] - 0.2, 0))) / g
            q1 = min(q, land)
            at = start + fly * q1 - v(0, 0, 0.5 * g * q1 * q1) + v(fly[0], fly[1], 0) * 0.12 * (1 - math.exp(-6 * max(q - land, 0)))
            m = move(*at) @ (turn(unit(v(a, b, 0.3)), 420 * q1 * (1 if spin > 0 else -1)) if q < land else turn("z", 200 * spin) @ turn("y", 90))
        with f.passing(m):
            f.block("steel", (0.24, 0.24, 0.32), bevel=0.03)
            f.block("hole", (0.1, 0.14, 0.02), (0, 0, 0.165))


DROPS, LOOSE = 18, 9


def columbian(**change):
    p = {**REST, **change}
    f = Foe()
    base = move(*p["hips"]) @ turn("z", p["twist"])
    trunk = base @ turn("y", p["tilt"])
    near, far = p["rise"]
    at = lambda m, *q: (m @ v(*q, 1))[:3]
    # The bed: the lower jaw
    with f.frame(trunk):
        f.block("press", (1.7, 2.45, 0.3), (-0.05, 0, 0.06), 0.06)
        f.block("gilt", (1.78, 2.53, 0.08), (-0.05, 0, 0.2), 0.02)
        f.block("press", (1.0, 1.8, 0.3), (0.1, 0, -0.22), 0.06, taper=(1.2, 1.15))
        for s in (-1, 1):
            f.rod("steel", (-1.0, s * 0.68, 0.02), (1.05, s * 0.68, 0.02), 0.09)
        for i in range(8):
            f.block("steel", (0.18, 0.19, 0.28 + 0.06 * (i % 2)), (-0.8, -0.91 + 0.26 * i, 0.37), 0.03)
    sorts(f, p, trunk)
    # Pillars, and the crown they carry
    y0 = 1.06
    lift, roll = (near + far) / 2, math.degrees(math.atan2(far - near, 2 * y0))
    crown = trunk @ move(0, 0, 0.2 + lift) @ turn("x", roll)
    for s in (-1, 1):
        pillar(f, at(trunk, 0, s * y0, 0.2), at(crown, 0, s * y0, -0.02), trunk[:3, :3] @ v(-0.5, s * 1.0, 0))
    with f.frame(crown):
        with f.frame(FACE):
            arch = [(-1.5, 0.0), (-0.66, 0.0), (-0.46, 0.14), (0.46, 0.14), (0.66, 0.0), (1.5, 0.0), (1.5, 0.36), (1.15, 0.5), (0.7, 0.56),
                (0.35, 0.74), (-0.35, 0.74), (-0.7, 0.56), (-1.15, 0.5), (-1.5, 0.36)]
            f.plate("press", arch, 0.92)
            for z in (-0.46, 0.46):
                f.plate("gilt", [(-1.5, 0.3), (-1.15, 0.43), (-0.7, 0.49), (-0.35, 0.67), (0.35, 0.67), (0.7, 0.49), (1.15, 0.43), (1.5, 0.3),
                    (1.52, 0.42), (1.18, 0.56), (0.73, 0.62), (0.38, 0.8), (-0.38, 0.8), (-0.73, 0.62), (-1.18, 0.56), (-1.52, 0.42)], 0.09, z)
        for s in (-1, 1):
            wing(f, p, s)
    # The platen: the upper jaw, on its screw
    with f.frame(trunk):
        z = 0.56 + p["platen"]
        top = max(0.2 + lift - z, 0.25)
        f.rod("gilt", (0, 0, z + 0.1), (0, 0, z + top + 0.1), 0.22, segs=22)
        for k in range(5):
            with f.frame(move(0, 0, z + 0.32 + (top - 0.35) * k / 5)):
                f.lathe("brass", [(0.22, -0.05), (0.29, 0), (0.22, 0.05)], 22)
        f.block("press", (1.35, 1.82, 0.26), (-0.08, 0, z + 0.1), 0.06)
        f.block("press", (0.7, 0.9, 0.2), (0, 0, z + 0.3), 0.06, taper=(0.7, 0.7))
        f.block("gilt", (1.42, 1.89, 0.07), (-0.08, 0, z + 0.02), 0.02)
        for i in range(7):
            f.block("steel", (0.18, 0.19, 0.28 + 0.07 * (i % 2)), (-0.66, -0.78 + 0.26 * i, z - 0.13), 0.03)
    # The sheet hangs straight, however the trunk leans
    with f.frame(move(*at(trunk, -0.1, 0, 0.0)), turn("z", p["twist"])):
        sheet(f, p)
    with f.frame(crown, move(p["head"][0], 0, p["head"][1]), turn("z", p["look"]), turn("x", p["loll"]), turn("y", p["nod"] - p["tilt"] * 0.5),
        scale(1.2)):
        eagle(f, p)
    for s, spec in ((-1, p["near"]), (1, p["far"])):
        arm(f, at(crown, 0, s * 1.6, 0.12), spec, s, base[:3, :3], p["splat"])
    for s, (x, y) in zip((-1, 1), p["feet"]):
        hip, foot = at(trunk, 0.15, s * 0.85, -0.2), v(x, y, 0.06)
        paw(f, hip, bent(hip, foot, 0.98, 0.98, v(-0.75, s * 0.8, 0.1)), foot, 0.25, "press")
    drops = p["drops"]
    for i in range(DROPS):
        x, y, z, size = drops[i] if i < len(drops) else (0.0, 0.0, 1.0, 0.0)
        with f.frame(move(x, y, z), scale(max(size, NONE))):
            f.ball("wetink", (0, 0, 0), 1.0, 12)
    for i in range(LOOSE):
        x, y, z, a, size = p["loose"][i] if i < len(p["loose"]) else (0.0, 0.0, 1.0, 0.0, 0.0)
        with f.passing(move(x, y, z), turn("z", 70 * i + a), turn("y", 60 * math.cos(math.radians(a * 2)) if z > 0.12 else 0.0),
            scale(max(size, NONE))):
            leaf(f, "gilt" if i % 2 else "brass", v(-0.6, 0, 0), v(1, 0, 0), v(0, 0, 1), 1.2, 0.36, 0.06, 0.4)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """It breathes with the platen, two lines of print come out with every breath, and the wings rise and sink."""
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.8), math.sin(w - 1.6)
    x, y, z = REST["hips"]
    near, far = REST["near"], REST["far"]
    return dict(
        hips=(x, y, z + 0.02 * s), tilt=REST["tilt"] + 0.5 * late, platen=0.44 + 0.13 * math.cos(w), feed=i / 24 + 0.8 * s / TAU,
            nod=REST["nod"] + 1.2 * later, gape=REST["gape"] + 3 * late,
        near=(near[0] + 2.0 * late, near[1] + 0.03 * s, *near[2:4], near[4] + 3 * later),
            far=(far[0] - 1.8 * late, far[1] + 0.03 * s, *far[2:4], far[4] - 3 * later),
        beat=(4.5 * later, 4.5 * later), lids={17: 0.6, 18: 1.0, 19: 0.6}.get(i, REST["lids"]),
        tongue=tuple((a + 0.014 * k * math.sin(w - 0.5 * k), b + 0.008 * k * math.sin(w - 0.6 * k)) for k, (a, b) in enumerate(REST["tongue"])),
    )


START = {**REST, **idle(0)}


def plumes(i, seed, n, start, where, way, wide, size=1.0, sink=0.12):
    """`n` feathers that come off around `where` at frame `start`; they are thrown along `way` and then sink, swinging to and fro."""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        t = i - start - rng.uniform(0, 1.2)
        at, go, phase = np.array(where) + rng.uniform(-1, 1, 3) * (0.5, 1.6, 0.4), np.array(way) + rng.uniform(-1, 1, 3) * wide, rng.uniform(0, TAU)
        if t <= 0:
            out.append((0.0, 0.0, 1.0, 0.0, 0.0))
            continue
        thrown = 1 - math.exp(-0.5 * t)
        q = at + go * 2 * thrown + v(0.16 * math.sin(phase + 0.9 * t), 0.16 * math.cos(phase + 0.9 * t), -sink * t - 0.012 * t * t)

        out.append((float(q[0]), float(q[1]), max(float(q[2]), 0.08), 24 * min(t, 9) + 57 * phase, size * min(1.0, t / 0.8)))
    return tuple(out)


def hit(i):
    """The frame is knocked out of square and springs back; the wings are thrown open and lose a few feathers."""
    (x, y, z), t = START["hips"], START["tongue"]
    a, b = START["near"], START["far"]
    back = dict(hips=(x + 0.03, y + 0.04, z - 0.14), tilt=12.0, rise=(1.66, 1.94), twist=-8.0, platen=0.1, nod=20.0, look=-4.0, gape=38.0,
        near=(a[0] - 26, 1.7, 1.3, 112.0, -22.0), far=(b[0] - 30, 1.7, 1.3, 108.0, -18.0),
                beat=(6.0, -2.0), sweep=-14.0, spread=0.82, tongue=shift(t, (0, 0.04), (-0.12, 0.1), (-0.3, 0.2), (-0.42, 0.34), (-0.4, 0.5),
                    (-0.3, 0.66)))
    over = dict(hips=(x + 0.03, y + 0.04, z - 0.05), tilt=0.0, rise=(1.95, 1.8), twist=2.0, platen=0.62, nod=-10.0, look=20.0, gape=22.0,
        near=(a[0] + 9, 1.8, 1.2, 112.0, 14.0), far=(b[0] + 8, 1.8, 1.2, 108.0, 16.0),
                beat=(8.0, 8.0), sweep=7.0, tongue=shift(t, (0, 0), (0.04, 0.02), (0.1, 0.04), (0.1, 0.06), (0.06, 0.06), (0.0, 0.04)))
    p = play(i, START, [(0, {}), (1.5, back), (4.5, over), (7, {})], feed=2 * i / 7)
    return {**p, "lids": (0.22, 1.0, 1.0, 0.7, 0.1, 0.1, 0.2, 0.22)[i], "loose": () if i == 7 else tuple((*q[:4], q[4] * (0, 1, 1, 1, 0.9, 0.65,
        0.3)[i]) for q in plumes(i, 4, 5, 0.0, (0.3, -1.2, 4.6), (0.1, -0.3, 0.25), 0.3, 0.9))}


def strike(i):
    """It rears until the wings stand straight up, and brings both balls down on the hero as a printer beats a forme."""
    (x, y, z), t = START["hips"], START["tongue"]
    a, b = START["near"], START["far"]
    near_foot, far_foot = START["feet"]
    wind = dict(hips=(x + 0.18, y, z - 0.12), tilt=9.0, platen=0.3, nod=6.0, gape=12.0, near=(a[0] - 26, 1.6, 0.8, 100.0, -18.0),
        far=(b[0] - 30, 1.6, 0.8, 100.0, -18.0), beat=(3.0, -6.0), spread=0.86)
    high = dict(hips=(x + 0.04, y, z - 0.02), tilt=12.0, platen=0.85, nod=12.0, gape=38.0, near=(a[0] - 18, 1.95, 0.35, 96.0, -30.0),
        far=(b[0] - 28, 1.95, 0.35, 96.0, -30.0), beat=(7.0, 6.0), sweep=-8.0, spread=0.88,
                tongue=shift(t, (0, 0), (0.05, 0.02), (0.12, 0.03), (0.16, 0.04), (0.16, 0.04), (0.16, 0.02)))
    land = dict(hips=(x + 0.2, y + 0.05, z - 0.3), tilt=-20.0, twist=-20.0, platen=0.06, nod=10.0, look=20.0, gape=42.0,
        near=(a[0] + 100, 1.95, 0.1, 60.0, 6.0), far=(b[0] + 66, 1.3, 0.1, 60.0, 14.0), beat=(10.0, 16.0), sweep=-22.0,
                feet=((near_foot[0] - 0.5, near_foot[1]), far_foot), tongue=shift(t, (0, 0), (-0.1, 0.05), (-0.3, 0.14), (-0.46, 0.3), (-0.5, 0.46),
                    (-0.5, 0.6)))
    stay = {**land, "hips": (x + 0.27, y + 0.05, z - 0.36), "tilt": -22.0, "platen": 0.16, "nod": 3.0, "gape": 26.0, "beat": (4.0, 4.0),
        "sweep": -18.0, "near": (a[0] + 106, 1.9, 0.1, 60.0, 14.0), "far": (b[0] + 74, 1.3, 0.1, 60.0, 16.0)}
    # On the way back the arms are drawn in, or they would leave the sheet
    lift = dict(hips=(x + 0.12, y, z - 0.1), tilt=-6.0, twist=-7.0, near=(a[0] + 32, 1.6, 0.6, 90.0, 8.0), far=(b[0] + 20, 1.6, 0.8, 90.0, 10.0),
        beat=(0.0, 0.0), sweep=-6.0, platen=0.4, nod=-2.0, look=16.0, gape=16.0)
    p = play(i, START, [(0, {}), (2, wind), (5, high), (7, land), (9, stay), (11, lift), (12.4, {}), (13, {})], feed=3 * i / 13)
    return {**p, "lids": 0.22 if i < 3 or i > 10 else 0.12, "splat": {7: 1.25, 8: 1.28}.get(i, 0.0),
            "drops": squirt(i, 5, 10, 7.4, (-2.7, -0.9, 2.6), (0.02, 0, 0.22), 0.2, 0.17, 4.5) + squirt(i, 7, 8, 7.4, (-2.6, 0.5, 2.6),
                (0.06, 0.05, 0.2), 0.2, 0.15, 4.5)}


def fall(i):
    """The pillars give, the balls drop, the crown comes down on the bed and prints one last sheet: FINIS."""
    x, y, z = START["hips"]
    t = START["tongue"]
    jolt = dict(hips=(x + 0.08, y, z - 0.05), tilt=10.0, twist=-4.0, rise=(1.8, 1.95), platen=0.15, nod=22.0, look=4.0, gape=38.0,
        near=(70.0, 1.8, 1.4, 112.0, -20.0), far=(80.0, 1.8, 1.4, 108.0, -20.0), beat=(9.0, 3.0), sweep=-10.0, spread=0.86)
    give = dict(hips=(x + 0.05, y, z - 0.35), tilt=5.0, twist=0.0, rise=(1.2, 1.75), platen=0.55, nod=6.0, look=22.0, gape=26.0,
        near=(95.0, 1.6, 1.57, 90.0, 0.0), far=(85.0, 1.3, 1.27, 90.0, 0.0), beat=(4.0, 4.0), spread=0.8)
    limp = {**give, "hips": (x, y, z - 0.6), "rise": (0.9, 1.4), "near": (265.0, 1.3, 1.27, 90.0, 20.0), "far": (-85.0, 1.3, 1.27, 90.0, 0.0),
        "beat": (-2.0, -2.0), "spread": 0.7}
    flat = ((-1.0, 0.04), (-1.26, -0.12), (-1.4, -0.52), (-1.52, -0.92), (-1.85, -1.06), (-2.3, -0.98))
    crash = dict(hips=(x, y, 1.04), tilt=4.0, twist=0.0, rise=(0.5, 0.95), platen=0.02, nod=-10.0, look=30.0, loll=16.0, gape=30.0,
        near=(256.0, 0.76, 0.54, 90.0, 68.0), far=(-82.0, 1.3, 1.1, 90.0, 20.0), beat=(-10.0, -12.0), sweep=6.0, spread=0.62,
                 feet=((0.2, -1.4), (0.35, 1.5)), tongue=flat)
    bounce = {**crash, "hips": (x, y, 1.12), "rise": (0.68, 1.05), "nod": 0.0, "gape": 38.0, "beat": (-2.0, -4.0)}
    down = {**crash, "hips": (x, y, 1.0), "rise": (0.44, 0.88), "nod": -12.0, "look": 34.0, "loll": 34.0, "gape": 14.0, "beat": (-14.0, -18.0),
        "spread": 0.5}
    p = play(i, START, [(0, {}), (2, jolt), (4.4, give), (5.4, limp), (7, crash), (9, bounce), (11, down), (15, down)], feed=0.0)
    return {**p, "lids": 0.22 if i == 0 else 0.0 if i < 8 else min(1.0, 0.3 + 0.12 * (i - 8)) if i < 13 else 1.0,
        "spill": max(0.0, (i - 6.2) * 0.08), "last": float(np.interp(i, (8.5, 10, 12, 13.5), (0, 0.4, 0.9, 1))),
            "loose": plumes(i, 12, LOOSE, 6.4, (0.6, -0.4, 2.0), (0.05, -0.15, 0.55), 0.45, 1.0, 0.16)}


FOES = {
    "press_boss": dict(
        make=columbian, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), boss=True, **VIEW,
        stuffs=dict(
            plume=stuff((255, 246, 226), (84, 62, 60), 0.7, 0.24),
            eye=stuff((255, 206, 40), (110, 60, 4), 1.0, 0.0, 0.8, True),
            glint=stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
            sheepskin=stuff((240, 200, 146), (92, 56, 30), 1.0, 0.36),
            wetink=stuff((52, 62, 148), (12, 12, 44), 1.0, 0.3),
        ),
    ),
}
