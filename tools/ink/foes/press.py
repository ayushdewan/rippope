"""The Columbian hand press, awake: a brawler of cast iron. The gilt eagle that served the real press as a counterweight is its head, and the
weights themselves are its fists. Its mouth is where the work was done, between the platen and the bed, with sorts of type for teeth and the
printed sheet for a tongue.
"""

from __future__ import annotations

import functools
import math
import types

import numpy as np

from bestiary import paw, turned
from kit import TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from still import play, shift

NONE = 1e-4
FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x runs to the right as seen, y up

REST = dict(
    hips=(0.35, 0.0, 1.42),  # the middle of the bed
    tilt=-15.0,  # of the whole trunk, forward
    twist=0.0,  # about the upright axis
    rise=(1.95, 1.95),  # how high the crown stands above the bed on the near and the far side; less buckles the pillars
    platen=0.56,  # how far the platen stands open
    feet=((0.35, -1.12), (0.1, 1.12)),
    # Each arm: the way from shoulder to fist (degrees, -90 hangs, 180 is ahead, 90 up), how far, and how far out to the side
    near=(-86.0, 2.45, 0.55),
    far=(-120.0, 2.45, 0.2),
    head=(-0.62, 2.02),
    nod=-4.0,
    look=0.0,  # the head turned to the side
    gape=8.0,
    lit=1.0,
    wing=0.0,  # 0 half folded, 1 spread
    droop=0.0,  # degrees that the wings hang
    feed=0.0,  # lines the sheet has moved on
    tongue=((-0.95, 0.05), (-1.12, -0.3), (-1.02, -0.8), (-1.12, -1.2), (-1.5, -1.38), (-1.9, -1.26)),  # from the lip on, seen from the hips
    spill=0.0,  # seconds since the forme burst
    chips=0.0,  # 0..1: a few sorts knocked out of the mouth
)


def bent(a, b, l0, l1, way):
    """The joint between two bars of lengths `l0` and `l1` from `a` to `b` that gives toward `way`."""
    d = b - a
    n = min(np.linalg.norm(d), (l0 + l1) * 0.9999)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    way = np.array(way, float)
    return a + w * k + unit(way - w * w.dot(way)) * math.sqrt(max(l0 * l0 - k * k, 0.0))


def leaf(f, mat, a, d, n, long, wide, t=0.06, point=0.45):
    """A cast feather from `a` along `d` that faces `n`."""
    with f.frame(aim(a, n, up=d)):
        w = wide / 2
        f.plate(mat, [(0, -w * 0.6), (long * 0.3, -w), (long * (1 - point * 0.6), -w * 0.9), (long, 0), (long * (1 - point * 0.6), w * 0.9), (long * 0.3, w), (0, w * 0.6)], t)


def pillar(f, a, b, way):
    """One of the two cheeks of the press, turned and ringed. The ring in the middle is where it gives."""
    m = bent(a, b, 0.98, 0.98, way)
    turned(f, "press", a, m, [(0.33, 0), (0.33, 0.1), (0.2, 0.2), (0.24, 0.55), (0.19, 0.9), (0.22, 1.0)], 24)
    turned(f, "press", m, b, [(0.22, 0), (0.19, 0.1), (0.25, 0.45), (0.2, 0.8), (0.33, 0.92), (0.33, 1)], 24)
    for p, q, k, r in ((a, m, 0.17, 0.26), (m, b, 0.0, 0.27), (m, b, 0.84, 0.26)):
        d = unit(q - p)
        c = p + (q - p) * k
        f.rod("gilt", c - d * 0.06, c + d * 0.06, r, segs=24)


def eagle(f, p):
    """Looks along -x, its neck comes from behind and below."""
    f.tube("gilt", curve([(0.75, 0, -0.5), (0.35, 0, -0.18), (0.0, 0, 0.1)], 14), [0.62, 0.56, 0.44], 24)
    # The ruff: rows of feathers around the neck, cast one by one
    for row, (at, r, long, mat) in enumerate((((0.52, -0.3), 0.6, 0.62, "gilt"), ((0.28, -0.1), 0.55, 0.56, "brass"), ((0.08, 0.06), 0.46, 0.5, "gilt"))):
        axis = unit(v(0.8, 0, -0.55))
        m = aim((at[0], 0, at[1]), axis)
        n = 11
        for i in range(n):
            a = (i + 0.5 * (row % 2)) / n * TAU
            out = v(math.cos(a), math.sin(a), 0)
            with f.frame(m):
                leaf(f, mat, out * r * 0.86, unit(out * 0.62 + v(0, 0, 0.8)), unit(out * 0.8 - v(0, 0, 0.62)), long, 0.36, 0.07)
    f.ball("gilt", (-0.16, 0, 0.24), (0.5, 0.39, 0.4), 28)
    for i, (y, z) in enumerate(((0, 0.62), (-0.17, 0.56), (0.17, 0.56), (-0.28, 0.42), (0.28, 0.42))):
        leaf(f, "gilt", v(-0.1, y, z), unit(v(1, y * 0.5, 0.42 - 0.12 * (i > 0))), unit(v(-0.35, y, 1)), 0.68 - 0.06 * i, 0.22, 0.07)
    # Beak
    with f.frame(move(-0.5, 0, 0.2)):
        f.tube("steel", curve([(0.12, 0, 0.05), (-0.22, 0, 0.12), (-0.52, 0, 0.02), (-0.68, 0, -0.2), (-0.64, 0, -0.52)], 26), [0.33, 0.32, 0.26, 0.17, 0.012], 20, flat=0.8)
        f.tube("brass", curve([(0.1, 0, 0.05), (-0.06, 0, 0.08)], 5), 0.325, 20, flat=0.82)
        for s in (-1, 1):
            f.ball("hole", (-0.16, s * 0.245, 0.22), (0.1, 0.05, 0.06), 12)
        with f.frame(move(0.06, 0, -0.16), turn("y", -p["gape"])):
            f.tube("steel", curve([(0.05, 0, 0.0), (-0.22, 0, -0.04), (-0.46, 0, -0.06)], 14), [0.19, 0.16, 0.02], 16, flat=1.1)
            f.block("lake", (0.5, 0.16, 0.05), (-0.22, 0, 0.11), 0.02)
        f.ball("maw", (0.08, 0, -0.1), (0.2, 0.2, 0.14), 14)
    # Eyes under a brow like a lintel
    for s in (-1, 1):
        on = 1.0 if p["lit"] > 0.5 else NONE
        with f.frame(aim((-0.4, s * 0.335, 0.3), (-0.42, s, 0.05))):
            f.lathe("hole", [(0.17, -0.06), (0.17, 0.02), (0, 0.02)], 18)
            with f.frame(scale(on)):
                f.ball("coal", (0, 0, 0.0), (0.12, 0.12, 0.07), 14)
                f.ball("glow", (0.0, 0, 0.05), (0.05, 0.05, 0.04), 10)
        f.beam("gilt", (-0.74, s * 0.27, 0.37), (0.02, s * 0.44, 0.6), 0.2, 0.13, bevel=0.03)


def wing(f, p, s):
    """One of the eagle's wings, cast along the crown from the middle to the shoulder."""
    w = p["wing"]
    n = 8
    for row, (count, long, high, x) in enumerate(((n, 1.0, 0.5, 0.36), (6, 0.56, 0.6, 0.2))):
        for i in range(count):
            u = (i + 0.35) / count
            a = math.radians((84 + 8 * w) - (64 - 14 * w) * u - p["droop"] * (0.4 + 0.6 * u))
            d = unit(v(0.34 - 0.2 * w, s * math.cos(a), math.sin(a)))
            far = long * (0.72 + 0.62 * math.sin(math.pi * (0.12 + 0.62 * u))) * (1 + 0.16 * w)
            leaf(f, "gilt" if (i + row) % 2 else "brass", v(x + 0.02 * i, s * (0.16 + 1.12 * u), high - 0.26 * u), d, v(-1, 0, 0.2), far, 0.34, 0.07, 0.5)


def weight(f, at, way):
    """A fist: a weight of 56 pounds with its collar."""
    with f.frame(aim(at, way, up=(-0.74, -0.67, 0))):
        r = 0.56
        f.ball("iron", (0, 0, 0), r, 30)
        f.lathe("gilt", [(0.24, -0.72), (0.3, -0.7), (0.34, -0.5), (0.27, -0.44)], 22)
        f.lathe("gilt", [(r * 1.0, -0.09), (r * 1.07, -0.06), (r * 1.07, 0.06), (r * 1.0, 0.09)], 34)
        for i in range(12):
            a = i / 12 * TAU
            with f.frame(aim((math.cos(a) * r * 1.06, math.sin(a) * r * 1.06, 0), (math.cos(a), math.sin(a), 0))):
                f.lathe("iron", [(0.055, 0), (0.04, 0.04), (0, 0.05)], 8, crease=80)
        # Four bolt heads for knuckles, and the enamel that says what it weighs
        for i in range(4):
            a = (i + 0.5) / 4 * TAU
            d = unit(v(math.cos(a) * 0.6, math.sin(a) * 0.6, 0.75))
            f.rod("steel", d * 0.5, d * 0.7, 0.13, 0.1, segs=6, smooth=False)
        with f.frame(np.array([[0, 0, 1, 0], [-1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float), turn("x", -12), move(0, 0, r + 0.02)):
            f.lathe("gilt", [(0.31, -0.08), (0.31, 0.06), (0.26, 0.08), (0.26, 0.05)], 24)
            f.lathe("paper", [(0.27, 0.05), (0, 0.05)], 24)
            with f.frame(move(-0.19, -0.14, 0.065)):
                f.write_line("hole", "56", 0.28, 0.2, 0.012, 0.16)


def arm(f, at, spec, s, turned_by, fist=weight):
    """From the shoulder to the fist: the lever of the press and its rod."""
    a, reach, out = spec
    c = math.radians(a)
    to = at + turned_by @ v(math.cos(c) * math.sqrt(max(reach * reach - out * out, 0.01)), s * out, math.sin(c) * math.sqrt(max(reach * reach - out * out, 0.01)))
    to[2] = max(to[2], 0.6)  # the floor
    # The elbow gives to the back and outward, seen along the arm
    way = turned_by @ (v(-math.sin(c), 0, math.cos(c)) * 1.0 + v(0, s * 0.75, 0))
    e = bent(at, to, 1.3, 1.3, way)
    d = unit(e - at)
    f.beam("press", at + d * 0.1, e, 0.34, 0.46, up=np.cross(d, v(1, 0.2, 0.3)), bevel=0.06, taper=0.8)
    f.ball("press", at, 0.5, 26)
    side = turned_by @ v(0, s, 0)
    with f.frame(aim(at + side * 0.3, side)):
        f.lathe("gilt", [(0.4, -0.05), (0.42, 0.08), (0.3, 0.16), (0.12, 0.18), (0.12, 0.3), (0, 0.3)], 24)
        for i in range(8):
            q = i / 8 * TAU
            leaf(f, "brass", v(math.cos(q) * 0.13, math.sin(q) * 0.13, 0.17), v(math.cos(q), math.sin(q), 0), v(0, 0, 1), 0.25, 0.15, 0.05)
    f.rod("gilt", e - side * 0.27, e + side * 0.27, 0.25, segs=22)
    f.rod("iron", e - side * 0.33, e + side * 0.33, 0.1, segs=12)
    g = unit(to - e)
    turned(f, "steel", e, to - g * 0.45, [(0.13, 0), (0.17, 0.2), (0.13, 0.75), (0.2, 0.8), (0.2, 1)], 18)
    fist(f, to, g)


def sheet(f, p):
    """The printed sheet, in the frame of the hips but upright: from the bed over the lip and down to the floor."""
    way = curve([(0.7, 0, 0.36), (0.0, 0, 0.36), (-0.62, 0, 0.36), *((x, 0, z + 0.2) for x, z in p["tongue"])], 90)
    wide = 1.2
    f.ribbon("paper", way, wide, 0.03, side=(0, 1, 0))
    n = len(way)

    def strip(mat, a, b, u0, u1, lift):
        q = np.linspace(a, b, 5) * (n - 1)
        piece = np.stack([np.interp(q, np.arange(n), way[:, k]) for k in range(3)], 1)
        with f.named("print" if mat == "ink" else f.home), f.turning("z", 0):  # solid ink that throws no shadow on the paper
            f.ribbon(mat, piece, wide, 0.012, u=(u0, u1), lift=lift)

    # Lines of print, set in two measures by turns; two more come out of the mouth with every pull
    pitch, first = 0.0445, 0.31
    for i in range(-2, 15):
        a = first + (i + 2 * (p["feed"] % 1.0)) * pitch
        k = max(0.02, min(1.0, (a - first) / 0.02, (0.955 - a) / 0.02))
        for s in (-1, 1):
            for u0, u1 in ((-0.4, -0.17), (-0.13, 0.1), (0.14, 0.4)) if i % 2 else ((-0.4, -0.02), (0.02, 0.2)):
                strip("ink", a, a + 0.02 * k, u0, u1, s * 0.02)
    for s in (-1, 1):
        for u in (-0.465, 0.445):
            strip("lake", 0.3, 0.985, u, u + 0.02, s * 0.018)


SORTS = 18


def sorts(f, p, there):
    """The type of the forme. `there` is where the bed stands; when the frame breaks they fly out and lie about."""
    rng = np.random.default_rng(3)
    t = p["spill"]
    for i in range(SORTS):
        x, y = -0.48 + 0.32 * (i % 3), -0.72 + 0.288 * (i // 3)
        a, b, c, spin, late = rng.uniform(-1, 1, 5)
        home = there @ move(x, y, 0.36)
        q = max(t - 0.05 - 0.04 * (late + 1), 0.0)
        m = home
        if q > 0:
            start = home[:3, 3]
            fly = v(-2.6 + 1.7 * a, 2.1 * b - 0.5, 3.4 + 1.3 * c)
            g = 13.0
            land = (fly[2] + math.sqrt(fly[2] ** 2 + 2 * g * max(start[2] - 0.2, 0))) / g
            q1 = min(q, land)
            at = start + fly * q1 - v(0, 0, 0.5 * g * q1 * q1) + v(fly[0], fly[1], 0) * 0.12 * (1 - math.exp(-6 * max(q - land, 0)))
            m = move(*at) @ (turn(unit(v(a, b, 0.3)), 420 * q1 * (1 if spin > 0 else -1)) if q < land else turn("z", 200 * spin) @ turn("y", 90))
        with f.passing(m):
            f.block("steel", (0.24, 0.24, 0.32), bevel=0.03)
            f.block("hole", (0.1, 0.14, 0.02), (0, 0, 0.165))


def press(own=None, **change):
    """`own` holds the parts of another press: `load` between the jaws, `tongue`, `head`, `fist` and `splash`."""
    p = {**REST, **change}
    f = Foe()
    hx, hy, hz = p["hips"]
    base = move(hx, hy, hz) @ turn("z", p["twist"])
    trunk = base @ turn("y", p["tilt"])
    near, far = p["rise"]
    # The bed: the lower jaw
    with f.frame(trunk):
        f.block("press", (1.7, 2.25, 0.3), (-0.05, 0, 0.06), 0.06)
        f.block("gilt", (1.78, 2.33, 0.08), (-0.05, 0, 0.2), 0.02)
        f.block("press", (1.0, 1.7, 0.3), (0.1, 0, -0.22), 0.06, taper=(1.2, 1.15))
        for s in (-1, 1):
            f.rod("steel", (-1.0, s * 0.62, 0.02), (1.05, s * 0.62, 0.02), 0.09)
        for i in range(0 if own else 7):
            y = -0.78 + 0.26 * i
            f.block("steel", (0.18, 0.19, 0.26 + 0.05 * (i % 2)), (-0.8, y, 0.36), 0.03)
    (own.load if own else sorts)(f, p, trunk)
    # Pillars, and the crown they carry
    y0 = 0.98
    lift, roll = (near + far) / 2, math.degrees(math.atan2(far - near, 2 * y0))
    crown = trunk @ move(0, 0, 0.2 + lift) @ turn("x", roll)
    at = lambda m, *q: (m @ v(*q, 1))[:3]
    turned_by = trunk[:3, :3]
    for s in (-1, 1):
        pillar(f, at(trunk, 0, s * y0, 0.2), at(crown, 0, s * y0, -0.02), turned_by @ v(-0.5, s * 1.0, 0))
    with f.frame(crown):
        with f.frame(FACE):
            arch = [(-1.5, 0.0), (-0.62, 0.0), (-0.42, 0.14), (0.42, 0.14), (0.62, 0.0), (1.5, 0.0), (1.5, 0.36), (1.15, 0.5), (0.7, 0.56), (0.35, 0.74), (-0.35, 0.74), (-0.7, 0.56), (-1.15, 0.5), (-1.5, 0.36)]
            f.plate("press", arch, 0.92)
            for z in (-0.46, 0.46):
                f.plate("gilt", [(-1.5, 0.3), (-1.15, 0.43), (-0.7, 0.49), (-0.35, 0.67), (0.35, 0.67), (0.7, 0.49), (1.15, 0.43), (1.5, 0.3), (1.52, 0.42), (1.18, 0.56), (0.73, 0.62), (0.38, 0.8), (-0.38, 0.8), (-0.73, 0.62), (-1.18, 0.56), (-1.52, 0.42)], 0.09, z)
        for s in () if own else (-1, 1):
            wing(f, p, s)
    # The platen: the upper jaw, on its screw
    with f.frame(trunk):
        z = 0.2 + 0.36 + p["platen"]
        top = max(0.2 + lift - z, 0.25)
        f.rod("gilt", (0, 0, z + 0.1), (0, 0, z + top + 0.1), 0.2, segs=22)
        for k in range(5):
            with f.frame(move(0, 0, z + 0.32 + (top - 0.35) * k / 5)):
                f.lathe("brass", [(0.2, -0.05), (0.27, 0), (0.2, 0.05)], 22)
        f.block("press", (1.35, 1.62, 0.26), (-0.08, 0, z + 0.1), 0.06)
        f.block("press", (0.7, 0.8, 0.2), (0, 0, z + 0.3), 0.06, taper=(0.7, 0.7))
        f.block("gilt", (1.42, 1.69, 0.07), (-0.08, 0, z + 0.02), 0.02)
        for i in range(0 if own else 6):
            y = -0.65 + 0.26 * i
            f.block("steel", (0.18, 0.19, 0.26 + 0.06 * (i % 2)), (-0.66, y, z - 0.12), 0.03)
    # The sheet hangs straight, however the trunk leans
    lip = at(trunk, -0.1, 0, 0.0)
    with f.frame(move(*lip), turn("z", p["twist"])):
        (own.tongue if own else sheet)(f, p)
    # Head
    with f.frame(crown, move(p["head"][0], 0, p["head"][1] - 1.75), turn("z", p["look"]), turn("y", p["nod"] - p["tilt"] * 0.5), scale(1.12)):
        (own.head if own else eagle)(f, p)
    # Arms and legs
    for s, spec in ((-1, p["near"]), (1, p["far"])):
        arm(f, at(crown, 0, s * 1.55, 0.12), spec, s, base[:3, :3], own.fist if own else weight)
    for s, (x, y) in zip((-1, 1), p["feet"]):
        hip = at(trunk, 0.15, s * 0.78, -0.2)
        foot = v(x, y, 0.06)
        knee = bent(hip, foot, 0.74, 0.74, v(-0.75, s * 0.8, 0.1))
        paw(f, hip, knee, foot, 0.23, "press")
    if own:
        own.splash(f, p, trunk)
    else:
        chips(f, p, at(trunk, -0.9, 0, 0.6))
    return f


def chips(f, p, at):
    """Sorts that a blow knocks out of the mouth."""
    t = p["chips"]
    for i, (x, y, z) in enumerate(((-2.2, -0.9, 2.2), (-1.4, -1.9, 3.0), (-2.6, 0.2, 1.4))):
        to = at + v(x, y, z) * t - v(0, 0, 6.5 * t * t)
        to[2] = max(to[2], 0.22)
        with f.passing(move(*to), turn(unit(v(1, i, 0.4)), 500 * t), scale(1 - 0.5 * t if 0 < t < 1 else NONE)):
            f.block("steel", (0.24, 0.24, 0.32), bevel=0.03)


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """It breathes with the platen; two lines of print come out with each breath, and the weights swing a little: it is looked at all day."""
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.8), math.sin(w - 1.6)
    x, y, z = REST["hips"]
    near, far = REST["near"], REST["far"]
    return dict(
        hips=(x, y, z + 0.018 * s), tilt=REST["tilt"] + 0.5 * late, platen=0.44 + 0.13 * math.cos(w), feed=i / 24 + 0.8 * s / TAU, nod=REST["nod"] + 1.1 * later, gape=REST["gape"] + 3 * late,
        near=(near[0] + 2.6 * late, *near[1:]), far=(far[0] - 2.3 * late, *far[1:]), wing=0.05 + 0.05 * later,
        tongue=tuple((a + 0.012 * k * math.sin(w - 0.5 * k), b) for k, (a, b) in enumerate(REST["tongue"])),
    )


START = {**REST, **idle(0)}


def hit(i):
    """The cast frame rings: it is knocked out of square and springs back, the jaw slams, and a few sorts fly."""
    (x, y, z), t = START["hips"], START["tongue"]
    back = dict(hips=(x - 0.1, y + 0.05, z - 0.12), tilt=-6.0, rise=(1.68, 1.94), twist=-9.0, platen=0.1, nod=16.0, look=-16.0, gape=34.0, near=(-76.0, 2.1, 0.5), far=(-140.0, 2.3, 0.3), wing=0.9, tongue=shift(t, (0, 0.05), (-0.12, 0.12), (-0.3, 0.2), (-0.42, 0.28), (-0.4, 0.34), (-0.32, 0.44)))
    over = dict(hips=(x - 0.04, y + 0.06, z - 0.05), tilt=-9.0, rise=(1.95, 1.78), twist=2.0, platen=0.62, nod=8.0, look=8.0, gape=20.0, near=(-82.0, 2.35, 0.5), far=(-132.0, 2.4, 0.25), wing=0.55, tongue=shift(t, (0, 0), (0.05, 0.02), (0.12, 0.05), (0.1, 0.1), (0.0, 0.14), (-0.1, 0.2)))
    fore = dict(hips=(x - 0.05, y, z), tilt=-18.0, rise=(1.9, 1.95), twist=-3.0, platen=0.42, nod=-10.0, look=-3.0, gape=4.0, near=(-95.0, 2.45, 0.5), far=(-114.0, 2.45, 0.2), wing=0.12)
    return play(i, START, [(0, {}), (1, back), (3, over), (5, fore), (7, {})], feed=2 * i / 7, chips=i / 7 if i < 7 else 0.0)


def strike(i):
    """The near weight goes round: back, up over the crown and down on the hero, with the whole trunk behind it."""
    (x, y, z), t = START["hips"], START["tongue"]
    a, reach, out = START["near"]
    b = START["far"]
    (nx, ny), far_foot = START["feet"]
    wind = dict(hips=(x - 0.26, y + 0.46, z - 0.16), tilt=-10.0, twist=3.0, platen=0.62, nod=4.0, gape=14.0, near=(a + 40, 1.35, 0.2), far=(b[0] + 4, 2.1, 0.2), wing=0.4)
    high = dict(hips=(x - 0.24, y + 0.4, z - 0.2), tilt=-5.0, twist=5.0, platen=0.8, nod=14.0, gape=36.0, near=(a + 180, 1.42, 0.2), far=(b[0] + 6, 1.95, 0.2), wing=1.0, tongue=shift(t, (0, 0), (0.06, 0.02), (0.14, 0.04), (0.2, 0.08), (0.2, 0.1), (0.2, 0.12)))
    land = dict(hips=(x - 0.08, y + 0.08, z - 0.24), tilt=-30.0, twist=-27.0, platen=0.08, nod=8.0, gape=40.0, near=(a + 283, 2.45, 0.05), far=(b[0] + 62, 2.4, 0.6), wing=0.8, feet=((nx - 0.95, ny + 0.1), far_foot), tongue=shift(t, (0, 0), (-0.1, 0.05), (-0.26, 0.14), (-0.4, 0.28), (-0.45, 0.42), (-0.42, 0.6)))
    press_on = dict(hips=(x - 0.12, y + 0.1, z - 0.3), tilt=-31.0, twist=-31.0, platen=0.14, nod=2.0, gape=28.0, near=(a + 297, 2.42, 0.05), far=(b[0] + 60, 2.4, 0.6), wing=0.6, feet=((nx - 0.95, ny + 0.1), far_foot), tongue=shift(t, (0, 0), (0.02, 0), (0.0, 0.04), (-0.1, 0.12), (-0.16, 0.2), (-0.2, 0.3)))
    return play(i, START, [(0, {}), (2, wind), (5, high), (7, land), (9, press_on), (13, dict(near=(a + 360, reach, out)))], feed=3 * i / 13)


def fall(i):
    """The near pillar gives, then the other; the crown comes down on the bed and the forme bursts."""
    x, y, z = START["hips"]
    jolt = dict(hips=(x - 0.1, y + 0.08, z - 0.04), tilt=-8.0, twist=-4.0, rise=(1.85, 1.95), platen=0.15, nod=14.0, look=-10.0, gape=36.0, near=(-80.0, 2.2, 0.5), far=(-126.0, 2.3, 0.2), wing=0.8)
    give = dict(hips=(x - 0.2, y + 0.22, z - 0.16), tilt=-11.0, twist=-2.0, rise=(1.2, 1.85), platen=0.5, nod=2.0, look=6.0, gape=24.0, near=(-82.0, 1.9, 0.5), far=(-116.0, 2.2, 0.3), wing=0.6, droop=20.0)
    crash = dict(hips=(x - 0.42, y + 0.44, 0.72), tilt=-9.0, twist=0.0, rise=(0.42, 1.0), platen=0.02, nod=-24.0, look=12.0, gape=20.0, near=(-96.0, 1.3, 0.5), far=(-112.0, 1.6, 0.4), wing=0.35, droop=60.0, feet=((0.5, -1.35), (-0.1, 1.35)),
                 tongue=((-0.95, 0.02), (-1.12, -0.2), (-1.2, -0.42), (-1.55, -0.62), (-1.95, -0.5), (-2.3, -0.66)))
    bounce = {**crash, "hips": (x - 0.42, y + 0.44, 0.8), "rise": (0.6, 1.1), "nod": -14.0, "gape": 38.0, "near": (-92.0, 1.4, 0.55), "droop": 46.0}
    down = {**crash, "hips": (x - 0.42, y + 0.44, 0.68), "rise": (0.36, 0.86), "nod": -20.0, "look": 16.0, "gape": 26.0, "wing": 0.1, "droop": 74.0}
    return play(i, START, [(0, {}), (2, jolt), (5, give), (8, crash), (10, bounce), (12, down), (15, down)], lit=1.0 if i < 9 else 0.0, spill=max(0.0, (i - 6) * 0.08), feed=0.0)


# ---------------------------------------------------------------------------------------------------------------------
# The yeast press: a stack of cloths between the jaws, and the red wheel of its screw for a hat
# ---------------------------------------------------------------------------------------------------------------------
LAYERS = 6


def cloths(f, p, trunk):
    """Yeast in linen, and a board between one cloth and the next. When the platen comes down it runs out at the sides."""
    low, high = 0.24, 0.53 + p["platen"]
    h, tight = (high - low) / LAYERS, max(0.0, 1 - p["platen"] / 0.57)
    with f.frame(trunk):
        for k in range(LAYERS):
            z = low + h * k
            with f.frame(move(-0.06, 0, z + h * 0.34), scale(1 + 0.09 * tight, 1 + 0.08 * tight, h)):
                f.block("yeast" if k % 2 else "linen", (1.62, 1.98, 0.76), bevel=0.24)
            if k:
                with f.frame(move(-0.06, 0, z - h * 0.16), scale(1, 1, h)):
                    f.block("oak", (1.6, 1.94, 0.2), bevel=0.02)
        rng = np.random.default_rng(6)
        for i in range(15):
            # Along the front, and along the near side
            u = rng.uniform(-0.05, 0.05)
            at, out = (v(-0.87, -0.86 + 0.19 * i + u, 0), v(-1, 0, 0)) if i < 10 else (v(-0.6 + 0.27 * (i - 10) + u, -1.0, 0), v(0, -1, 0))
            k, long = int(rng.integers(1, LAYERS)), rng.uniform(0.16, 0.4)
            top, r = low + h * (k + 0.3), rng.uniform(0.05, 0.09)
            drop = long * (1 + 1.1 * tight)
            q = at + out * (0.03 + 0.09 * tight)
            f.tube("yeast", curve([(q[0] + 0.1 * -out[0], q[1] + 0.1 * -out[1], top), (q[0] + 0.05 * out[0], q[1] + 0.05 * out[1], top - 0.03),
                                   (q[0] + 0.07 * out[0], q[1] + 0.07 * out[1], top - drop)], 10), [r, r * 1.1, r * 0.75, r * 0.8], 10)
            f.ball("yeast", (q[0] + 0.07 * out[0], q[1] + 0.07 * out[1], top - drop), r * 1.15, 12)


def ooze(f, p):
    """What has been pressed out hangs over the lip like a tongue, and lies on the floor."""
    way = curve([(0.2, 0, 0.36), (-0.62, 0, 0.36), *((x, 0, z + 0.2) for x, z in p["tongue"])], 40)
    f.tube("yeast", way, [0.3, 0.5, 0.52, 0.42, 0.46, 0.4, 0.5, 0.56], 22, flat=0.3, up=(0, 0, 1))
    end = way[-1]
    for x, y, r in ((-0.1, -0.34, 0.26), (-0.22, 0.05, 0.3), (-0.06, 0.4, 0.24), (0.2, -0.5, 0.2)):
        f.ball("yeast", (end[0] + x, y, end[2] - 0.02), (r, r, r * 0.55), 16)


def capstan(f, p):
    """The housing of the screw with two eyes in it, and the wheel that turns it."""
    with f.frame(move(0.42, 0, 0.24)):
        f.lathe("press", [(0.3, -0.12), (0.86, -0.12), (0.86, 0.04), (0.74, 0.12), (0.7, 0.5), (0.58, 0.68), (0.34, 0.78), (0.1, 0.78)], 36,
            crease=34)
        f.lathe("gilt", [(0.72, 0.14), (0.77, 0.16), (0.77, 0.24), (0.72, 0.26)], 36)
        g = 1.0 if p["lit"] < 0.5 else p.get("lids", 0.3)
        r = 0.34
        for s in (-1, 1):
            with f.frame(move(-0.56, s * 0.35, 0.36), turn("z", -s * 18)):
                f.ball("white", (0, 0, 0), r, 24)
                with f.frame(turn("z", 8.0 + s * 10), turn("y", -90 + p.get("gaze", 6.0))):
                    for mat, w, lift in (("iris", 36, 0.008), ("hole", 22, 0.016)):
                        q = np.radians(np.linspace(0, w, 5))
                        f.lathe(mat, [(math.sin(x) * (r + lift), math.cos(x) * (r + lift)) for x in q[::-1]], 24, crease=80)
                    with f.frame(turn("x", 14), turn("y", 13)):
                        f.lathe("glint", [(0.055, r + 0.012), (0.05, r + 0.022), (0.004, r + 0.024)], 10, crease=80)
                cap = [(math.cos(q) * (r + 0.05), math.sin(q) * (r + 0.05)) for q in np.linspace(0, math.pi / 2, 9)]
                with f.frame(turn("x", s * 12), turn("y", 62 - 104 * g)):
                    f.lathe("press", [(r - 0.01, 0.0), *cap], 28, crease=60)
                with f.frame(turn("y", 146)):
                    f.lathe("press", [(r - 0.01, 0.0), *((x * 0.985, z * 0.985) for x, z in cap)], 28, crease=60)
            f.beam("gilt", (-0.98, s * 0.1, 0.58), (-0.72, s * 0.76, 0.82), 0.18, 0.14, bevel=0.03)
        lift, tilt = p.get("hat", (0.0, 0.0))
        f.rod("gilt", (0, 0, 0.7), (0, 0, 1.4), 0.17, segs=20)
        for k in range(4):
            f.lathe("brass", [(0.17, 0.84 + 0.13 * k), (0.235, 0.885 + 0.13 * k), (0.17, 0.93 + 0.13 * k)], 20)
        with f.frame(move(-0.25 * tilt / 30, 0, 1.4 + lift), turn("y", -8 - tilt), turn("x", 13)):
            with f.spinning("z", p.get("wheel", 0.0)):
                f.ring("red", 1.22, 0.12, segs=56, thin=14)
                for k in range(6):
                    a = k / 6 * TAU
                    c, d = v(math.cos(a), math.sin(a), 0), v(-math.sin(a), math.cos(a), 0)
                    f.tube("red", curve([c * 0.2, c * 0.6 + d * 0.09, c * 1.17], 12), [0.13, 0.1, 0.085, 0.11], 12)
                f.lathe("red", [(0.1, -0.12), (0.34, -0.12), (0.34, 0.1), (0.26, 0.16), (0.1, 0.16)], 26)
                f.lathe("gilt", [(0.02, 0.1), (0.22, 0.1), (0.22, 0.3), (0.12, 0.36), (0.02, 0.36)], 6, False)


def bundle(f, at, way):
    """A fist: a pressed cake of yeast, tied up in its cloth."""
    with f.frame(aim(at, way, up=(-0.74, -0.67, 0))):
        r = 0.58
        f.ball("linen", (0, 0, 0.02), (r, r, r * 0.95), 30)
        for i in range(9):
            a = i / 9 * TAU + 0.2
            c, d = v(math.cos(a), math.sin(a), 0), v(-math.sin(a), math.cos(a), 0)
            q = [(0.2, -0.56), (0.42, -0.42), (0.57, -0.12), (0.56, 0.18 + 0.1 * (i % 3))]
            f.tube("linen", [c * x + d * 0.03 * j + v(0, 0, z) for j, (x, z) in enumerate(q)], [0.05, 0.06, 0.04, 0.012], 8)
        f.lathe("red", [(0.16, -0.66), (0.27, -0.64), (0.27, -0.54), (0.16, -0.52)], 20)
        f.lathe("linen", [(0.17, -0.62), (0.26, -0.72), (0.42, -0.9), (0.36, -0.9), (0.18, -0.74)], 18, crease=60)
        # It has soaked through at the knuckles
        for x, y, q in ((0.0, 0.0, 0.26), (0.26, 0.12, 0.16), (-0.18, 0.24, 0.17), (-0.05, -0.27, 0.15)):
            f.ball("yeast", (x, y, r * 0.95 * math.sqrt(max(0.0, 1 - (x * x + y * y) / r / r)) - 0.02), (q, q, 0.09), 14)


SPLASHES = 16


def splash(f, p, trunk):
    """Yeast in the air: (x, y, z, size), given in the hall."""
    drops = p.get("drops", ())
    for i in range(SPLASHES):
        x, y, z, size = drops[i] if i < len(drops) else (0.0, 0.0, 1.0, 0.0)
        with f.frame(move(x, y, z), scale(max(size, NONE))):
            f.ball("yeast", (0, 0, 0), 1.0, 12)


def squirt(i, seed, n, start, where, way, wide, big=0.16, long=5.0):
    """`n` lumps that leave `where` at frame `start` along `way`, spread by `wide`, and fall."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        t, size = i - start - rng.uniform(0, 0.5), big * rng.uniform(0.6, 1.35)
        go = np.array(way) + rng.uniform(-1, 1, 3) * wide
        q = np.array(where) + go * t - v(0, 0, 0.055 * t * t)
        out.append((*q.tolist(), size * min(1.0, t / 0.6) * (1 - t / long) ** 0.5) if 0 < t < long and q[2] > 0.2 else (0.0, 0.0, 1.0, 0.0))
    return tuple(out)


def yeast_idle(i):
    p = idle(i)
    blink = {15: 0.6, 16: 1.0, 17: 0.6}.get(i, 0.3)
    # The wheel goes to and fro as the platen goes up and down on its screw
    return {**p, "wheel": (p["platen"] - 0.57) * 230, "lids": blink, "gaze": 6 + 4 * math.sin(i / 24 * TAU)}


def yeast_hit(i):
    return {**hit(i), "wheel": (0, 100, 180, 245, 295, 330, 350, 360)[i], "lids": (0.3, 0, 0, 0, 0.1, 0.5, 0.4, 0.3)[i],
            "hat": ((0, 0.3, 0.42, 0.25, 0.08, 0, 0, 0)[i], 0.0),
            "drops": squirt(i, 2, 8, 0.2, (-0.8, -0.6, 2.2), (-0.12, -0.1, 0.4), 0.34)}


def yeast_strike(i):
    """The wheel is turned back, and then it goes home with the blow, so that the yeast flies at the hero."""
    p = strike(i)
    x, y, z = p["hips"]
    # A bundle is shorter than a weight, so all of it leans farther
    x -= (0, 0, 0, 0, 0, 0.1, 0.45, 0.75, 0.75, 0.7, 0.35, 0.1, 0, 0)[i]
    return {**p, "hips": (x, y, z), "wheel": (0, -25, -48, -62, -70, -30, 110, 250, 300, 325, 340, 352, 358, 360)[i],
            "lids": (0.3, 0.4, 0.5, 0.45, 0.2, 0.1, 0.2, 0.5, 0.45, 0.35, 0.3, 0.3, 0.3, 0.3)[i],
            "drops": squirt(i, 5, 9, 6.4, (-3.8, -1.2, 1.7), (0.05, 0, 0.22), 0.26)
            + squirt(i, 7, 7, 6.2, (-1.2, -0.8, 1.8), (-0.25, -0.1, 0.15), 0.24)}


def yeast_fall(i):
    """The cloths burst when the crown comes down; the wheel runs off its screw and sinks over its eyes."""
    lift, tilt = (float(np.interp(i, (4, 7, 8.5, 10, 12), q)) for q in ((0, 0.35, 0.5, -0.2, -0.36), (0, 0, 6, 24, 30)))
    return {**fall(i), "wheel": float(np.interp(i, (1, 4, 8, 12, 15), (0, 60, 330, 470, 490))), "hat": (lift, tilt),
            "lids": (0.3 if i == 0 else 0.05) if i < 7 else 0.6,
            "drops": squirt(i, 9, 9, 6.6, (-1.4, -0.9, 1.0), (-0.2, -0.12, 0.35), 0.3, 0.2)
            + squirt(i, 11, 7, 6.8, (0.0, -1.2, 1.0), (0.1, -0.05, 0.35), 0.28, 0.18)}


YEAST = types.SimpleNamespace(load=cloths, tongue=ooze, head=capstan, fist=bundle, splash=splash)


FOES = {
    "press": dict(make=press, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), yaw=48, raised=8, room=(46, 24, 36)),
    "press_yeast": dict(
        make=functools.partial(press, YEAST), clips=dict(idle=yeast_idle, hit=yeast_hit, strike=yeast_strike, fall=yeast_fall), yaw=48, raised=8,
        room=(46, 24, 36),
        stuffs=dict(
            press=stuff((96, 100, 132), (18, 18, 34), 1.0, 0.55),
            red=stuff((226, 54, 48), (80, 8, 14), 1.0, 0.36),
            linen=stuff((244, 226, 190), (104, 72, 44), 0.9, 0.3),
            yeast=stuff((255, 247, 216), (132, 98, 60), 0.7, 0.12, 0.85),
            white=stuff((255, 251, 236), (70, 50, 50), 0.5, 0.06),
            iris=stuff((222, 150, 44), (100, 52, 4), 1.0, 0.0, 0.7, True),
            glint=stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
        ),
    ),
}
