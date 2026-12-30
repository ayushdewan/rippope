"""The skimming trough awake: a pond skater, and a skater on a pond. The carriage that runs along the rail is his body, of slate and as flat as he can
be; he holds a skimming board in each hand, stands on the foam on four long legs with skates on, and has had some of it, as his upper lip shows.

He looks along -x like the others. The trough stands still in the hall; feet and boards are given in the hall too, `body` carries all the rest.
"""

from __future__ import annotations

import math

import numpy as np

from clock import at, bent
from kit import TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from still import play

VIEW = dict(yaw=24, raised=8)
NONE = 1e-4
LEFT, RIGHT, SIDE = -3.05, 2.95, 1.3  # the ends of the trough and its long sides
RIM, FOAM, RAIL = 0.72, 0.74, 1.2  # how high the rim, the foam and the rail are
ANKLE = 0.56  # above the foam
THIGH, SHIN = 1.75, 2.75
POLE = 1.2  # from the hand to the middle of the board

REST = dict(
    body=(0.0, 0.0, 1.95),
    pitch=0.0,  # degrees that the head goes down
    roll=0.0,  # and that he leans to the near side
    head=(12.0, 0.0),  # turned to the viewer, and down
    lids=0.25,
    gaze=(4.0, -6.0),
    gape=0.0,
    # Near front, far front, near back, far back: where the ankles are, and how far the toes are up
    feet=((-0.55, -0.92, FOAM + ANKLE, 0.0), (-1.3, 0.92, FOAM + ANKLE, 0.0), (2.55, -0.92, FOAM + ANKLE, 0.0), (2.3, 0.92, FOAM + ANKLE, 0.0)),
    # The boards: where the middle is; which way the pole goes (down, toward the viewer), and how far the face is turned from the front to the viewer
    near=(-2.7, -0.85, 1.05, 22.0, 6.0, 44.0),
    far=(-2.85, 1.0, 3.2, -40.0, -8.0, 52.0),
    rolls=(0.0, 0.0),  # how much foam each board pushes along
    wave=0.0,  # of the scarf, 0..1
    blown=0.0,  # 0 it hangs, 1 it streams behind him
    spring=0.0,  # the buffer at the end of the rail: 1 pressed together
    drip=0.0,
    splay=0.0,  # 1: the knees go out instead of up
    heap=0.0,  # foam that closes over him
    blobs=(),  # foam in the air: (x, y, z, size)
)
FEET = 4
BLOBS = 18


# ---------------------------------------------------------------------------------------------------------------------
# The trough
# ---------------------------------------------------------------------------------------------------------------------
def lumps(n, seed, x0, x1, y, wide, r0, r1):
    """Foam seldom lies smooth: heads of many sizes in a row, and larger at the end that it is pushed to."""
    rng = np.random.default_rng(seed)
    x = np.linspace(x0, x1, n) + rng.uniform(-0.1, 0.1, n)
    return [(a, y + rng.uniform(-wide, wide), rng.uniform(r0, r1) * (1 + 0.9 * max(0.0, (a - x0) / (x1 - x0) - 0.6))) for a in x]


BEFORE = lumps(15, 2, LEFT + 0.25, RIGHT - 0.25, -SIDE + 0.2, 0.05, 0.19, 0.3)
BEHIND = lumps(11, 5, LEFT + 0.3, RIGHT - 0.3, SIDE - 0.3, 0.08, 0.2, 0.34)


def trough(f, p):
    long, mid = RIGHT - LEFT, (RIGHT + LEFT) / 2
    for x in (LEFT + 0.7, mid, RIGHT - 0.7):
        f.block("stone", (0.36, 2 * SIDE + 0.12, 0.16), (x, 0, 0.08), 0.03)
    z = 0.16 + (RIM - 0.16) / 2
    f.block("slab", (long, 2 * SIDE, 0.12), (mid, 0, 0.22), 0.02)
    for s in (1, -1):
        f.block("slab", (long, 0.16, RIM - 0.16), (mid, s * SIDE, z), 0.03)
    for x in (LEFT, RIGHT):
        f.block("slab", (0.16, 2 * SIDE + 0.3, RIM - 0.14), (x, 0, z + 0.02), 0.03)
    # Iron straps hold the slabs together
    for x in (LEFT + 0.32, mid + 0.1, RIGHT - 0.32):
        f.block("iron", (0.13, 0.06, RIM - 0.16), (x, -SIDE - 0.09, z), 0.015)
        f.rivets("brass", [(x, -SIDE - 0.12, 0.27), (x, -SIDE - 0.12, 0.58)], 0.075, (0, -1, 0))
    # What the brewer counts by: chalk on slate
    with f.frame(move(-1.7, -SIDE - 0.085, 0.27), turn("x", 90)):
        for g in range(2):
            for i in range(4):
                f.plate("chalk", [(q + g * 0.62 + i * 0.11, y) for q, y in ((0, 0), (0.035, 0), (0.05 + 0.01 * i, 0.32), (0.015 + 0.01 * i, 0.32))],
                    0.012)
            if g == 0:
                f.plate("chalk", [(-0.07, 0.07), (-0.05, 0.03), (0.45, 0.25), (0.43, 0.29)], 0.014)
    f.block("foam", (long - 0.2, 2 * SIDE - 0.2, 0.1), (mid, 0, FOAM - 0.06))
    for k, (x, y, r) in enumerate(BEFORE + BEHIND):
        f.ball("foam", (x, y, FOAM - 0.03), (r, r * 0.9, r * 0.72), 16)
    # It has run over in three places
    for x, low, r in ((-2.15, 0.36, 0.1), (0.75, 0.42, 0.085), (1.0, 0.26, 0.115)):
        f.tube("foam", curve([(x, -SIDE + 0.1, FOAM - 0.02), (x, -SIDE - 0.08, FOAM - 0.02), (x, -SIDE - 0.13, FOAM - 0.16), (x, -SIDE - 0.13,
            low)], 16),
               [r * 1.3, r * 1.3, r * 0.85, r * 0.8, r * 1.2], 12)
        f.ball("foam", (x, -SIDE - 0.13, low), r * 1.2, 12)
    t = p["drip"]
    grown, z = min(1.0, t / 0.45), 0.26 - 0.23 * min(1.0, max(0.0, (t - 0.45) / 0.25)) ** 2
    size = grown * (1.0 if t < 0.72 else max(0.0, 1 - (t - 0.72) / 0.15))
    with f.frame(move(1.0, -SIDE - 0.14, z - 0.1 * grown), scale(max(size, NONE))):
        f.ball("foam", (0, 0, 0), (0.09, 0.09, 0.1), 12)


def rail(f, p):
    """A brass bar from end to end, with a spring to run up against."""
    for x in (LEFT + 0.2, RIGHT - 0.2):
        f.rod("iron", (x, 0, 0.3), (x, 0, RAIL), 0.09)
        f.block("iron", (0.24, 0.24, 0.24), (x, 0, RAIL), 0.04)
    f.rod("iron", (LEFT + 0.1, 0, RAIL), (RIGHT - 0.1, 0, RAIL), 0.07)
    end = 0.8 - 0.42 * p["spring"]
    a = np.linspace(0, 6 * TAU, 90)
    with f.frame(move(LEFT + 0.32, 0, RAIL)):
        f.tube("steel", np.stack([a / a[-1] * end, 0.14 * np.cos(a), 0.14 * np.sin(a)], 1), 0.034, 8)
        f.rod("red", (end, 0, 0), (end + 0.12, 0, 0), 0.2, segs=20)


# ---------------------------------------------------------------------------------------------------------------------
# The skater
# ---------------------------------------------------------------------------------------------------------------------
def segments(f):
    """Slates that lie over each other from the neck to the tail."""
    x = [-1.3, -0.85, -0.35, 0.15, 0.65, 1.1, 1.5, 1.8]
    r = [0.34, 0.5, 0.56, 0.55, 0.48, 0.38, 0.24, 0.05]
    with f.frame(scale(1, 1, 0.82), turn("y", 90)):
        f.lathe("belly", [(0.05, x[0]), *((b * 0.93, a) for a, b in zip(x, r)), (0.02, x[-1])], 28, crease=60)
        for i in range(6):
            a, b, w0, w1 = x[i], x[i + 1] + 0.1, r[i], r[i + 1]
            # Only the upper half: a lathe about x that begins at the side
            f.lathe(("slate", "slate2")[i % 2], [(w0 * 0.96, a), (w0 + 0.05, a + 0.02), (w1 + 0.1, b), (w1 + 0.02, b + 0.01), (w1 * 0.9, b - 0.05)],
                    22, crease=50, arc=(82.0, 278.0))
    for s in (-1, 1):
        f.tube("brass", curve([(1.7, s * 0.03, 0.02), (2.0, s * 0.12, 0.1), (2.3, s * 0.24, 0.28)], 10), [0.045, 0.035, 0.012], 8)


def wheels(f, x, z):
    """Two flanged wheels that carry him along the rail. When he sinks they fold up, or they would come out below the trough."""
    up = max(0.0, 1.0 - z)
    for a in (-0.62, 0.72):
        for s in (-1, 1):
            f.block("iron", (0.16, 0.05, 0.4), (a, s * 0.15, -0.36 + up), 0.015)
        with f.frame(move(a, 0, RAIL + 0.07 + 0.2 - REST["body"][2] + up), turn("x", 90)):
            with f.spinning("z", math.degrees(x / 0.2)):
                f.lathe("brass", [(0.02, -0.1), (0.26, -0.1), (0.26, -0.06), (0.2, -0.04), (0.2, 0.04), (0.26, 0.06), (0.26, 0.1), (0.02, 0.1)], 22)
                for k in range(3):
                    f.block("hole", (0.09, 0.09, 0.21), (0.13 * math.cos(k * TAU / 3), 0.13 * math.sin(k * TAU / 3), 0))
            f.rod("steel", (0, 0, -0.2), (0, 0, 0.2), 0.06, segs=12)


def head(f, p):
    """Large eyes under slate lids, a nose, and the foam on his lip. The frame is that of the neck, -x is ahead."""
    f.ball("belly", (-0.42, 0, 0.02), (0.54, 0.44, 0.4), 28)
    gx, gy = p["gaze"]
    r = 0.35
    for s in (-1, 1):
        with f.frame(move(-0.62, s * 0.33, 0.24), turn("z", -s * 14)):
            f.ball("white", (0, 0, 0), r, 24)
            with f.frame(turn("z", -gx + s * 6), turn("y", -90 - gy)):
                for mat, w, lift in (("iris", 36, 0.008), ("hole", 22, 0.016)):
                    q = np.radians(np.linspace(0, w, 5))
                    f.lathe(mat, [(math.sin(x) * (r + lift), math.cos(x) * (r + lift)) for x in q[::-1]], 24, crease=80)
                with f.frame(turn("x", 14), turn("y", 13)):
                    f.lathe("glint", [(0.055, r + 0.012), (0.05, r + 0.022), (0.004, r + 0.024)], 10, crease=80)
            cap = [(math.cos(q) * (r + 0.045), math.sin(q) * (r + 0.045)) for q in np.linspace(0, math.pi / 2, 9)]
            with f.frame(turn("x", -s * 8), turn("y", 62 - 104 * p["lids"])):
                f.lathe("slate", [(r - 0.01, 0.0), *cap], 28, crease=60)
            with f.frame(turn("y", 146)):
                f.lathe("slate2", [(r - 0.01, 0.0), *((x * 0.985, z * 0.985) for x, z in cap)], 28, crease=60)
        # Feelers
        f.tube("brass", curve([(-0.5, s * 0.16, 0.42), (-0.62, s * 0.3, 0.85), (-0.95, s * 0.42, 1.0), (-1.25, s * 0.45, 0.86)], 14), [0.04, 0.03,
            0.022], 8)
        f.ball("red", (-1.25, s * 0.45, 0.86), 0.065, 12)
    f.ball("copper", (-1.03, 0, 0.04), (0.19, 0.14, 0.14), 18)
    g = p["gape"]
    f.ball("maw", (-0.84, 0, -0.31 - 0.05 * g), (0.1, 0.16, 0.03 + 0.13 * g), 16)
    # The moustache
    f.ball("foam", (-0.99, 0, -0.13), (0.11, 0.12, 0.09), 14)
    for s in (-1, 1):
        for x, y, z, q in ((-0.97, 0.12, -0.17, 0.12), (-0.92, 0.27, -0.21, 0.125), (-0.82, 0.42, -0.19, 0.105), (-0.72, 0.54, -0.11, 0.08), (-0.66,
            0.6, -0.01, 0.055)):
            f.ball("foam", (x, s * y, z), q, 14)


def scarf(f, p):
    """Around the neck, and two ends of it down his back; when he is quick they stream out behind him."""
    with f.frame(move(-1.27, 0, 0.1), scale(1.22), turn("y", 80)):
        f.lathe("red", [(0.24, -0.16), (0.4, -0.14), (0.46, -0.02), (0.42, 0.1), (0.26, 0.14)], 26, crease=80)
        f.lathe("wool", [(0.455, -0.05), (0.475, -0.02), (0.462, 0.03)], 26, crease=80)
    w, b = p["wave"] * TAU, p["blown"]
    for k, (y, long) in enumerate(((-0.3, 1.5), (-0.12, 1.15))):
        t = np.linspace(0, 1, 22)
        sway = 0.1 * t * np.sin(w - 4.2 * t + k * 1.1)
        hang = np.stack([-1.15 + long * 0.72 * np.sin(t * 1.9), y - 0.3 * np.sin(t * 2.4) + 0.4 * sway,
            0.52 + 0.6 * np.sin(t * 2.2) - 0.34 * t + sway], 1)
        stream = np.stack([-1.15 + long * 1.35 * t, np.full(22, y), 0.56 + 0.5 * t + 1.6 * sway], 1)
        way = hang + (stream - hang) * b
        for i in range(7):
            f.ribbon(("red", "wool")[i % 2], way, 0.34, 0.05, side=(0, 1, 0.45), span=(i / 7, (i + 1) / 7))
        for i in range(4):
            a, d = way[-1], unit(way[-1] - way[-3])
            u = unit(np.cross(d, v(0.2, 0.4, -1))) * (i - 1.5) * 0.08
            f.tube("wool", [a + u, a + u * 1.3 + d * 0.16], 0.025, 6)


def leg(f, p, i, base):
    x, y, z, toes = p["feet"][i]
    s, back = (-1, 1)[i % 2], i > 1
    hip, foot = at(base, 0.6 if back else -0.3, s * 0.42, 0.0), v(x, y, z)
    d = v(foot[0] - hip[0], foot[1] - hip[1], 0)
    knee, foot = bent(hip, foot, THIGH, SHIN, v(0, 0, 1 - 0.55 * p["splay"]) + unit(d) * 0.35 * (1 - p["splay"]) + v(0, s * 0.6, 0) * p["splay"])
    f.ball("brass", hip, 0.17, 16)
    f.tube("steel", [hip, (hip + knee) / 2, knee], [0.125, 0.11, 0.095], 14)
    f.ball("brass", knee, 0.14, 16)
    f.tube("steel", curve([knee, (knee + foot) / 2 + unit(d) * 0.05, foot], 10), [0.095, 0.085, 0.07], 14)
    # A skate, curled up in front as in old pictures
    way = curve([(0.34, 0, -0.36), (0, 0, -0.385), (-0.36, 0, -0.37), (-0.6, 0, -0.24), (-0.62, 0, -0.02), (-0.46, 0, 0.03)], 26)
    with f.frame(move(*foot), turn("y", toes)):
        f.ball("brass", (0, 0, 0), 0.1, 14)
        f.lathe("red", [(0.02, -0.2), (0.15, -0.19), (0.13, -0.08), (0.09, 0.02), (0.02, 0.03)], 16, crease=50)
        f.block("oak", (0.62, 0.2, 0.09), (-0.04, 0, -0.22), 0.02)
        f.tube("brass", way, [0.05, 0.055, 0.05, 0.045, 0.04], 10, flat=1.0)
        for q in (0.18, -0.24):
            f.rod("brass", (q, 0, -0.37), (q, 0, -0.24), 0.04, segs=10)


def way_of(board):
    """The middle of a board, the way its pole takes and the way its face looks."""
    x, y, z, down, near, face = board
    a, b, c = (math.radians(q) for q in (down, near, face))
    return v(x, y, z), v(-math.cos(a) * math.cos(b), -math.cos(a) * math.sin(b), -math.sin(a)), v(-math.cos(c), -math.sin(c), 0.0)


def arm(f, p, name, s, base):
    c, d, face = way_of(p[name])
    shoulder, hand = at(base, -0.85, s * 0.42, -0.1), c - d * POLE
    elbow, hand = bent(shoulder, hand, 0.9, 0.9, v(0.3, s * 0.7, -0.45))
    f.ball("brass", shoulder, 0.16, 16)
    f.tube("steel", [shoulder, elbow], [0.1, 0.085], 14)
    f.ball("brass", elbow, 0.125, 14)
    f.tube("steel", [elbow, hand], [0.085, 0.075], 14)
    with f.frame(aim(hand, d, up=face)):
        f.ball("brass", (0, 0, 0), 0.15, 16)
        f.rod("oak", (0, 0, -0.3), (0, 0, POLE - 0.2), 0.06)
        with f.frame(move(0, 0, POLE)):
            f.block("oak", (0.12, 1.3, 0.6), bevel=0.02)
            f.block("copper", (0.15, 1.34, 0.12), (0, 0, 0.28), 0.02)
            f.block("copper", (0.18, 0.22, 0.36), (0, 0, -0.16), 0.02)
            for y in (-0.4, 0.4):
                f.rod("hole", (-0.065, y, -0.03), (0.065, y, -0.03), 0.11, segs=16)
    # What it pushes along
    q = p["rolls"][0 if s < 0 else 1]
    ahead = unit(v(face[0], face[1], 0)) * -0.22
    side = v(-ahead[1], ahead[0], 0) / 0.22
    for k, (u, r) in enumerate(((-0.36, 0.17), (-0.12, 0.22), (0.14, 0.24), (0.38, 0.18))):
        with f.frame(move(*(v(c[0], c[1], FOAM + 0.06) + ahead + side * u)), scale(max(q, NONE))):
            f.ball("foam", (0, 0, 0), (r, r, r * 0.9), 14)


# Foam that closes over him: where, how large, and how high above the rest; the last three end up on his head
HEAP = [(-2.7, -0.9, 0.46, 0), (-2.1, -1.0, 0.56, 0), (-1.5, -0.95, 0.62, 0), (-0.95, -0.95, 0.52, 0), (-0.4, -0.85, 0.6, 0), (0.2, -0.9, 0.56, 0),
        (0.8, -0.9, 0.5, 0), (1.4, -0.85, 0.46, 0), (-1.0, -0.2, 0.74, 0), (-0.3, -0.1, 0.82, 0), (0.45, -0.15, 0.76, 0), (1.1, -0.1, 0.62, 0),
            (-1.7, 0.35, 0.6, 0),
        (-2.4, 0.4, 0.5, 0), (1.75, -0.2, 0.44, 0), (0.1, 0.5, 0.7, 0), (-1.72, -0.78, 0.36, 0.9), (-2.1, -0.8, 0.38, 0.88), (-1.9, -0.62, 0.36,
            1.12)]


def skimmer(**change):
    p = {**REST, **change}
    f = Foe()
    trough(f, p)
    rail(f, p)
    base = move(*p["body"]) @ turn("y", -p["pitch"]) @ turn("x", p["roll"])
    with f.frame(base):
        segments(f)
        wheels(f, -p["body"][0], p["body"][2])
        scarf(f, p)
        with f.frame(move(-1.32, 0, 0.2), scale(1.42), turn("z", p["head"][0]), turn("y", -p["head"][1])):
            head(f, p)
    for i in range(FEET):
        leg(f, p, i, base)
    arm(f, p, "far", 1, base)
    arm(f, p, "near", -1, base)
    for i, (x, y, r, high) in enumerate(HEAP):
        # They come up one after the other
        q = min(1.0, max(0.0, p["heap"] * 1.5 - 0.5 * ((i * 7) % 16 if i < 16 else 15) / 15))
        with f.frame(move(x, y, FOAM - 0.1 + high + r * 0.45 * q), scale(max(q, NONE))):
            f.ball("foam", (0, 0, 0), (r, r * 0.9, r * 0.9), 18)
    for i in range(BLOBS):
        x, y, z, size = p["blobs"][i] if i < len(p["blobs"]) else (0.0, 0.0, 1.0, 0.0)
        with f.frame(move(x, y, z), scale(max(size, NONE))):
            f.ball("foam", (0, 0, 0), 1.0, 12)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """He skims with one board, then with the other, and each stroke draws him a little way along the rail. His skates stay where they are."""
    t, w = i / 24, i / 24 * TAU
    n = play(i, dict(near=REST["near"], far=REST["far"]), [
        (0, {}), (9, dict(near=(-1.6, -0.85, 1.05, 26.0, 14.0, 30.0))), (12, dict(near=(-1.75, -1.0, 1.65, 14.0, 10.0, 40.0), far=(-3.0, 1.0, 1.5,
            0.0, 0.0, 40.0))),
        (14, dict(near=(-2.4, -0.95, 1.7, 12.0, 6.0, 46.0), far=(-2.9, 0.9, 1.05, 22.0, 0.0, 40.0))),
        (18, dict(near=(-2.72, -0.86, 1.35, 16.0, 6.0, 46.0), far=(-2.2, 0.85, 1.05, 26.0, -6.0, 30.0))),
        (20, dict(far=(-2.1, 1.0, 1.75, 0.0, -8.0, 40.0))), (24, {})])
    push = lambda a, b: float(np.interp(i, (a, b, b + 1.5, b + 3), (0, 1, 0.9, 0)))
    x, y, z = REST["body"]
    return dict(n, body=(x - 0.13 * (1 - math.cos(2 * w)), y, z + 0.03 * math.sin(2 * w)), pitch=1.2 * math.sin(2 * w), wave=t, drip=t,
                rolls=(push(0, 9) if i < 14 else 0.0, push(14, 18)), head=(REST["head"][0], 2.0 * math.sin(2 * w - 0.8)),
                lids=REST["lids"] + {16: 0.35, 17: 0.7, 18: 0.35}.get(i, 0.0))


START = {**REST, **idle(0)}
F = FOAM + ANKLE


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def thrown(i, seed, n, start, where, spread, up, big=0.17, long=5.0, pull=0.55):
    """Foam in the air: `n` lumps that leave `where` at frame `start`, `spread` to all sides and `up`."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        a, b, c, size, late = rng.uniform(-1, 1, 5)
        t = i - start - 0.25 * (late + 1)
        q = v(*where) + v(a * spread[0], b * spread[1], 0) * t ** 0.8 + v(0, 0, up * (1 + 0.35 * c) * t - pull * 0.14 * t * t) if t > 0 else v(0, 0,
            1)
        r = big * (1 + 0.35 * size) * min(1.0, t / 0.6) * (1 - t / long) ** 0.6 if 0 < t < long else 0.0
        out.append((*q.tolist(), r) if r > 0 and q[2] > r + 0.1 else (0.0, 0.0, 1.0, 0.0))
    return tuple(out)


def hit(i):
    """He is sent back along the rail with his skates in the air, and finds his feet again."""
    nf, ff, nb, fb = START["feet"]
    back = dict(body=(0.52, 0.0, 2.0), pitch=-13.0, roll=-5.0, head=(4.0, -10.0), lids=0.0, gape=1.0, gaze=(4.0, 8.0),
                feet=((-0.85, -0.95, F + 0.75, 42.0), (-1.5, 0.95, F + 0.9, 46.0), nb, fb), near=(-0.7, -1.5, 3.4, -64.0, 24.0, 60.0),
                far=(-1.6, 1.3, 3.9, -72.0, -20.0, 60.0), blown=0.0)
    over = dict(body=(0.62, 0.0, 1.86), pitch=-6.0, roll=4.0, head=(18.0, 6.0), lids=0.05, gape=0.6, gaze=(10.0, -4.0),
                feet=((-0.55, -0.92, F + 0.3, 24.0), (-1.2, 0.92, F + 0.4, 28.0), nb, fb), near=(-1.0, -1.5, 3.0, -50.0, 24.0, 60.0),
                far=(-2.0, 1.3, 3.5, -60.0, -16.0, 60.0))
    fore = dict(body=(-0.2, 0.0, 1.82), pitch=6.0, head=(12.0, 6.0), lids=0.4, near=(-2.8, -0.9, 1.2, 14.0, 6.0, 44.0),
                far=(-3.0, 1.0, 2.9, -30.0, -8.0, 52.0))
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, {})], wave=i / 7, blown=(0, 0.2, 0.5, 0.4, 0.2, 0, 0, 0)[i],
               blobs=thrown(i, 4, 9, 0.3, (-0.9, -0.5, 1.1), (0.42, 0.2), 0.5) + thrown(i, 8, 7, 0.5, (2.3, -0.5, 1.0), (0.22, 0.2), 0.45))


def strike(i):
    """He pushes off, shoots along the rail until the spring stops him, and what his boards do then is a clap."""
    nf, ff, nb, fb = START["feet"]
    wind = dict(body=(0.7, 0.0, 1.72), pitch=-5.0, head=(12.0, 4.0), lids=0.52, near=(0.35, -1.5, 3.2, -66.0, 20.0, 64.0),
                far=(0.1, 1.3, 3.9, -84.0, -20.0, 64.0), feet=((-0.2, -0.92, F, 0.0), (-0.8, 0.92, F, 0.0), nb, fb))
    rush = dict(body=(-0.35, 0.0, 1.95), pitch=3.0, head=(10.0, -4.0), lids=0.3, gape=0.8, near=(-1.0, -1.6, 3.7, -70.0, 26.0, 70.0),
                far=(-1.3, 1.5, 4.1, -76.0, -26.0, 70.0), feet=((-1.0, -0.92, F + 0.15, 22.0), (-1.7, 0.92, F + 0.2, 24.0), nb, fb))
    clap = dict(body=(-1.4, 0.0, 2.02), pitch=11.0, head=(14.0, -8.0), lids=0.45, gape=1.0, near=(-4.9, -0.1, 1.95, 2.0, 0.0, 86.0),
                far=(-4.9, 0.1, 1.95, 2.0, 0.0, 86.0), spring=1.0,
                feet=((-1.75, -0.92, F, 0.0), (-2.45, 0.92, F, 0.0), (1.75, -0.92, F + 0.2, -16.0), (1.35, 0.92, F + 0.25, -16.0)))
    ring = {**clap, "body": (-1.34, 0.0, 1.98), "pitch": 6.0, "near": (-4.2, -0.75, 2.05, -4.0, 12.0, 74.0), "far": (-4.15, 0.75, 2.15, -8.0, -12.0,
        74.0),
            "lids": 0.15, "gape": 0.4, "spring": 0.8}
    home = dict(body=(-0.45, 0.0, 1.9), pitch=-2.0, spring=0.0, near=(-2.9, -1.1, 1.7, 4.0, 8.0, 50.0), far=(-3.1, 1.1, 2.7, -24.0, -8.0, 56.0),
                feet=((-0.9, -0.92, F + 0.15, 12.0), (-1.6, 0.92, F + 0.15, 12.0), (2.2, -0.92, F, 0.0), (1.95, 0.92, F, 0.0)))
    wake = thrown(i, 3, 7, 3.6, (1.6, -0.6, 0.95), (0.3, 0.2), 0.4, 0.24)
    clash = thrown(i, 6, 11, 6.3, (-4.35, -0.3, 2.3), (0.2, 0.3), 0.5, 0.22, 3.6, 0.8)
    return act(i, [(0, {}), (3, wind), (5, rush), (7, clap), (9, ring), (11, home), (13, {})], wave=i / 13 * 2, blobs=wake + clash,
               blown=(0, 0, 0, 0.1, 0.6, 1.0, 1.0, 0.8, 0.45, 0.2, 0, 0, 0, 0)[i])


def fall(i):
    """The foam does not bear him any more. His skates run off four ways, he comes off the rail,
    and what he has skimmed all his life closes over him."""
    nf, ff, nb, fb = START["feet"]
    slip = dict(body=(0.12, 0.0, 1.95), pitch=-6.0, head=(12.0, 8.0), lids=0.0, gape=0.6, gaze=(4.0, -16.0), near=(-2.2, -1.5, 2.3, -20.0, 20.0,
        60.0),
                far=(-2.3, 1.4, 3.7, -60.0, -20.0, 60.0), feet=((-1.0, -0.95, F, 10.0), (-1.9, 0.95, F, 10.0), nb, fb))
    split = dict(body=(0.05, -0.15, 1.66), pitch=2.0, roll=6.0, head=(12.0, -6.0), lids=0.0, gape=1.0, gaze=(4.0, 6.0), splay=0.3,
                 near=(-1.6, -1.6, 3.1, -60.0, 24.0, 60.0), far=(-1.8, 1.5, 3.9, -76.0, -24.0, 60.0),
                 feet=((-2.0, -1.05, F, 14.0), (-2.75, 1.05, F, 14.0), (2.75, -1.05, F, -8.0), (2.7, 1.05, F, -8.0)))
    plunge = dict(body=(0.0, -0.45, 0.72), pitch=-8.0, roll=14.0, head=(14.0, -10.0), lids=0.0, gape=1.0, gaze=(4.0, 14.0), splay=0.75,
                  near=(-2.1, -1.5, 2.6, -70.0, 10.0, 60.0), far=(-2.2, 1.4, 3.0, -76.0, -10.0, 60.0),
                  feet=((-2.75, -1.45, 1.35, 26.0), (-3.3, 1.3, 1.5, 26.0), (2.6, -1.35, 1.5, -20.0), (2.7, 1.3, 1.5, -20.0)))
    bob = {**plunge, "body": (0.0, -0.45, 1.02), "pitch": -12.0, "gape": 0.5, "lids": 0.2, "near": (-2.35, -1.3, 1.9, -50.0, 6.0, 60.0),
           "far": (-2.5, 1.3, 2.4, -60.0, -6.0, 60.0)}
    sink = {**plunge, "body": (0.0, -0.45, 0.7), "pitch": -4.0, "gape": 0.25, "lids": 0.6, "gaze": (4.0, 4.0), "near": (-2.75, -1.15, 1.18, 4.0,
        4.0, 60.0),
            "far": (-2.75, 1.2, 1.6, -30.0, -6.0, 60.0),
            "feet": ((-2.8, -1.5, 1.1, 30.0), (-3.3, 1.3, 1.3, 30.0), (2.55, -1.45, 1.2, -24.0), (2.65, 1.3, 1.3, -24.0))}
    end = {**sink, "body": (0.0, -0.45, 0.6), "pitch": 1.0, "lids": 1.0, "gape": 0.1, "near": (-2.8, -1.15, 1.06, 6.0, 4.0, 60.0), "far": (-2.75,
        1.2, 1.3, -14.0, -6.0, 60.0)}
    splash = thrown(i, 12, 11, 6.6, (-0.5, -0.5, 1.1), (0.75, 0.12), 0.8, 0.3, 5.5, 1.0) + thrown(i, 14, 7, 7.0, (0.6, 0.3, 1.0), (0.6, 0.1), 0.6,
        0.26, 5.0, 0.8)
    return act(i, [(0, {}), (2, slip), (5, split), (8, plunge), (10, bob), (13, sink), (15, end)], blobs=splash, wave=min(i, 9) / 9,
               blown=float(np.interp(i, (3, 7, 10), (0, 0.8, 0.0))), heap=float(np.interp(i, (6.5, 9, 14.5), (0, 0.3, 1.0))))


STUFFS = dict(
    slab=stuff((98, 142, 196), (18, 32, 62), 1.0, 0.5),
    stone=stuff((236, 228, 212), (90, 78, 74), 0.8, 0.3),
    iron=stuff((120, 128, 162), (22, 22, 38), 1.0, 0.5),
    slate=stuff((148, 170, 204), (24, 34, 60), 1.0, 0.45),
    slate2=stuff((122, 144, 182), (22, 30, 56), 1.0, 0.5),
    belly=stuff((214, 128, 84), (84, 30, 14), 1.0, 0.45),
    foam=stuff((255, 246, 220), (120, 92, 66), 0.7, 0.14, 0.85),
    chalk=stuff((244, 240, 226), (120, 120, 130), 0.4, 0.0, 0.0, True),
    red=stuff((220, 66, 56), (78, 10, 14), 1.0, 0.36),
    wool=stuff((255, 238, 204), (96, 64, 40), 0.8, 0.2, 0.8),
    white=stuff((255, 251, 236), (70, 50, 50), 0.5, 0.06),
    iris=stuff((242, 158, 40), (110, 54, 4), 1.0, 0.0, 0.7, True),
    glint=stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
)

FOES = {"skimmer": dict(make=skimmer, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(84, 20, 10), stuffs=STUFFS, **VIEW)}
