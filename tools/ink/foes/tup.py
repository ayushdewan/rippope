"""The steam hammer, awake. Its falling block is called the tup, and so is a ram: the block is the head, the piston the neck, two steam pipes curl
into horns, and the bowed iron frame is a pair of bandy legs. The felt that keeps the cylinder warm is the fleece.

His pride is the trick that Nasmyth showed his visitors: he comes down on an egg in a wine glass and stops a hair above it. To hit somebody he leaps,
frame and all, tips forward in the air and lets the piston go, so that the blow still runs straight down the frame.

`tup(HORN, TRUNK, SIDE, **pose)`: `pipe` is a horn, `cylinder` what stands on the shoulders, `nothing` is at the near shoulder.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from clock import at, bent, turned
from kit import TAU, Foe, aim, curve, frames, keys, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play

VIEW = dict(yaw=56, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-4
FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x to the right as seen, y up, z out

HOME = v(0.25, 0, 4.08)  # the middle of the shoulders at rest; the piston runs down from here
HIP, FOOT = v(0.12, 1.28, -0.14), v(0.36, 1.55, 0.0)  # as the shoulders see it, and on the floor; both on the far side
THIGH, SHIN = 2.14, 2.18
ANVIL = 0.56  # its height
GLASS, EGG = 0.48, 0.23  # height of the glass, and half the length of the egg
BIG = 1.24  # the head is this much larger than it is drawn below
HEAD = 1.24 * BIG  # from the piston to the face of the die
OVER = HOME[2] - ANVIL - GLASS - 1.45 * EGG - HEAD  # how far the piston is out when the die touches the egg

PUFFS = 6

REST = dict(
    body=(0.0, 0.0, 0.0),  # the shoulders, out of their place
    tilt=0.0,  # degrees that the lower end of the piston swings toward the hero
    roll=0.0,  # toward the viewer
    twist=0.0,
    out=0.6,  # how far the piston is out
    feet=((0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0)),  # near and far: out of its place along x, y and z, and degrees that the toe hangs
    knees=(0.0, 0.0),  # 0 the knees go out to the side, 1 forward, -1 backward
    level=0.0,  # 0..1: the head hangs level, however the frame leans
    nod=0.0,
    look=8.0,
    gape=0.0,  # how far the die hangs
    lids=(0.17, 0.17),
    gaze=(0.0, -0.5),
    ears=0.0,
    egg=(0.0, 0.0),  # how high it hops, and degrees it leans
    crack=0.0,  # 0..1: the egg is broken, and runs down the anvil
    ring=0.0,  # degrees that the glass leans
    puffs=(),
    spark=0.0,  # 0..1: what flies from under the die, where he forges
)


# ---------------------------------------------------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------------------------------------------------
def nuts(f, mat, r, z, n, size=0.05, start=0.0):
    for i in range(n):
        a = start + i / n * TAU
        with f.frame(move(math.cos(a) * r, math.sin(a) * r, z)):
            f.lathe(mat, [(size, 0), (size, size * 0.8), (size * 0.4, size * 1.3), (0.01, size * 1.3)], 8, crease=30)


def curl(f, at_, out, r, hand=1, start=0.0, mat="wool", fat=0.05):
    """A lock of the fleece: a cord of felt wound up on itself."""
    n = 26
    u = np.linspace(0, 1, n)
    a, q = start + hand * u * 1.7 * TAU, r * (1 - 0.8 * u)
    with f.frame(aim(at_, out)):
        f.lathe(mat, [(r * 0.98, -0.03), (r * 0.9, 0.02), (0.03, 0.03)], 18, crease=170)
        f.tube(mat, np.stack([np.cos(a) * q, np.sin(a) * q, 0.02 + 0.05 * u], 1), [fat, fat * 0.95, fat * 0.8], 8, up=(0, 0, 1))


def leg(f, hip, foot, tip, knee, s, twist):
    """One half of the frame: an iron web with flanges, bowed outward, on a hoof that is bolted to the floor when he works."""
    ankle0 = foot + v(0, 0, 0.3)
    side = twist @ v(-0.25 - 1.3 * knee, s * (1 - 0.55 * abs(knee)), 0.0)
    joint, ankle = bent(hip, ankle0, THIGH, SHIN - 0.3, side)
    way = ankle - hip
    d = np.linalg.norm(way)
    x = way / d
    y = joint - hip
    y = unit(y - x * y.dot(x))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), hip
    kx, ky = (joint - hip).dot(x), (joint - hip).dot(y)
    c = curve([(0, 0, 0), (kx * 0.44, ky * 0.74, 0), (kx, ky * 1.02, 0), (kx + (d - kx) * 0.55, ky * 0.7, 0), (d, 0, 0)], 26)
    g = np.gradient(c, axis=0)
    g /= np.linalg.norm(g, axis=1)[:, None]
    n = np.stack([-g[:, 1], g[:, 0], g[:, 2]], 1)
    u = np.linspace(0, 1, 26)
    w = (0.24 - 0.09 * u + 0.05 * np.exp(-((u - 0.5) / 0.09) ** 2))[:, None]
    with f.frame(m):
        f.plate("frame", [*(c + n * w)[:, :2], *(c - n * w)[::-1, :2]], 0.14)
        for k in (-1, 1):
            f.ribbon("flange", c + n * w * k, [0.5, 0.36, 0.3, 0.3, 0.36], 0.07, side=(0, 0, 1))
        for q in (4, 8, 17, 21):
            for z in (-1, 1):
                f.rivets("brass", [c[q] + v(0, 0, 0.07 * z)], 0.055, (0, 0, z))
        # The knee is a boss with its bolt
        with f.frame(move(*c[12])):
            f.lathe("brass", [(0.03, -0.2), (0.15, -0.2), (0.17, -0.16), (0.17, 0.16), (0.15, 0.2), (0.03, 0.2)], 22)
            f.lathe("steel", [(0.02, -0.25), (0.07, -0.25), (0.07, 0.25), (0.02, 0.25)], 6, smooth=False)
    b = np.eye(4)
    b[:3, :3] = twist
    with f.frame(move(*ankle), b, turn("y", tip), move(0, 0, -0.3)):
        f.lathe("frame", [(0.2, 0.36), (0.3, 0.3), (0.34, 0.2), (0.34, 0.12), (0.2, 0.12)][::-1], 28)
        # A cloven hoof
        for k in (-1, 1):
            f.plate("hoof", [(0.34, k * 0.03), (-0.44, k * 0.05), (-0.6, k * 0.12), (-0.56, k * 0.26), (-0.3, k * 0.38), (0.1, k * 0.4),
                             (0.34, k * 0.3)], 0.2, 0.1)
            f.rivets("steel", [(-0.08, k * 0.27, 0.2), (0.22, k * 0.2, 0.2)], 0.06)


def shoulders(f):
    """The entablature that the cylinder stands on, with the name plate."""
    with f.frame(FACE):
        arch = [(-1.5, 0.1), (-1.58, -0.12), (-1.44, -0.38), (-1.14, -0.36), (-0.92, -0.18), (0.92, -0.18), (1.14, -0.36), (1.44, -0.38),
                (1.58, -0.12), (1.5, 0.1)]
        f.plate("frame", arch, 0.96)
        for z in (-0.49, 0.49):
            f.plate("flange", [(-1.55, 0.04), (-1.63, -0.12), (-1.55, -0.14), (-1.46, 0.0), (1.46, 0.0), (1.55, -0.14), (1.63, -0.12), (1.55, 0.04),
                               (1.52, 0.16), (-1.52, 0.16)], 0.07, z)
        with f.frame(move(0, -0.05, 0.53)):
            f.plate("brass", [(-0.56, -0.17), (0.56, -0.17), (0.6, 0.0), (0.56, 0.17), (-0.56, 0.17), (-0.6, 0.0)], 0.05)
            f.plate("cream", [(-0.51, -0.13), (0.51, -0.13), (0.54, 0.0), (0.51, 0.13), (-0.51, 0.13), (-0.54, 0.0)], 0.06, 0.01)
            with f.frame(move(-0.36, -0.08, 0.045)):
                f.write_line("hole", "5 TON", 0.16, 0.2, 0.012, 0.26)
    for s in (-1, 1):
        with f.frame(move(0.05, s * HIP[1], HIP[2]), turn("y", 90)):
            f.lathe("brass", [(0.05, -0.56), (0.2, -0.56), (0.22, -0.5), (0.22, 0.5), (0.2, 0.56), (0.05, 0.56)], 24)
            f.lathe("steel", [(0.02, -0.62), (0.1, -0.62), (0.1, 0.62), (0.02, 0.62)], 6, smooth=False)


def cylinder(f, p):
    """Lagged with felt all round, and an exhaust on top."""
    f.lathe("frame", [(0.5, 0.1), (0.72, 0.1), (0.72, 0.2), (0.5, 0.2)], 36)
    f.lathe("wool2", [(0.5, 0.18), (0.57, 0.2), (0.62, 0.46), (0.57, 0.8), (0.5, 0.82)], 32)
    for row, z in enumerate((0.35, 0.65)):
        for i in range(11):
            a = (i + 0.5 * (row % 2)) / 11 * TAU
            out = v(math.cos(a), math.sin(a), 0.0)
            curl(f, out * 0.62 + v(0, 0, z), out, 0.19, 1 if i % 2 else -1, a * 3 + row)
    f.lathe("frame", [(0.5, 0.8), (0.72, 0.8), (0.72, 0.92), (0.64, 0.95), (0.3, 1.05), (0.05, 1.06)], 36)
    f.lathe("brass", [(0.7, 0.83), (0.75, 0.835), (0.75, 0.885), (0.7, 0.89)], 36)
    nuts(f, "steel", 0.64, 0.93, 10, 0.05)
    way = curve([(0.1, 0, 1.0), (0.1, 0, 1.12), (0.18, 0.0, 1.25), (0.36, 0, 1.28)], 14)
    f.tube("copper", way, 0.11, 18)
    turned(f, "brass", way[-2], way[-1] + v(0.1, 0, 0), [(0.12, 0), (0.17, 0.3), (0.17, 1), (0.1, 1), (0.03, 0.8)], 20)
    # What lets the steam in: a chest with its little wheel
    with f.frame(move(-0.32, -0.62, 0.46), turn("z", 26)):
        f.block("brass", (0.34, 0.24, 0.56), (0, 0, 0), 0.05)
        with f.frame(move(0, -0.2, 0.06), turn("x", 90)):
            f.ring("lake", 0.17, 0.03, segs=24, thin=8)
            for i in range(2):
                f.rod("lake", v(math.cos(i * 1.57), math.sin(i * 1.57), 0) * 0.17, v(-math.cos(i * 1.57), -math.sin(i * 1.57), 0) * 0.17, 0.022,
                      segs=8)
            f.lathe("steel", [(0.02, -0.12), (0.045, -0.12), (0.045, 0.05), (0.02, 0.05)], 10)


def eye(f, p, s, lid):
    """Yellow, with the level slit that sheep have, and a hard lid that comes down toward the nose."""
    r = 0.23
    with f.frame(aim((-0.44, s * 0.36, -0.39), (-0.84, s * 0.52, 0.0))):
        f.lathe("die", [(0.28, -0.24), (0.28, 0.0), (0.21, 0.05), (0.08, 0.0)], 24)
        f.ball("iris", (0, 0, 0), r, 24)
        side, up = p["gaze"]
        with f.frame(turn("x", s * 14 - side * 36), turn("y", up * 36)):
            f.ball("pupil", (0, 0, r * 0.83), (0.05, 0.135, 0.055), 16)
            f.ball("white", (0.06, 0.05, r * 0.93), (0.026, 0.026, 0.016), 10)
        q = r * 1.13
        with f.frame(turn("z", -s * 20), turn("x", -90)), f.spinning("z", 45 - 115 * lid):
            f.lathe("face", [(q * max(math.cos(t), 0.03), q * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 17)], 20, arc=(-90, 90),
                    crease=170)
            f.tube("pupil", [(0, -q * math.cos(t), q * math.sin(t)) for t in np.linspace(-1.35, 1.35, 15)], [0.008, 0.022, 0.024, 0.022, 0.008], 8)
        with f.frame(turn("z", s * 8), turn("x", -90), turn("z", 180 - 44)):
            f.lathe("face", [(q * max(math.cos(t), 0.03), q * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 17)], 20, arc=(-90, 90),
                    crease=170)
    f.beam("face", (-0.68, s * 0.12, -0.18), (-0.42, s * 0.64, 0.0), 0.14, 0.12, bevel=0.03)


def pipe_way(s):
    """The way of a horn as the head sees it: from the crown up and out, down round the ear and forward again by the cheek. The curl lies half
    across, so that it is round when he looks at somebody."""
    u = np.linspace(0, 1, 44)
    a = np.radians(128 - 375 * u)
    r = 0.62 - 0.27 * u
    x, z = np.cos(a) * r, np.sin(a) * r
    way = np.stack([0.02 + x * 0.66 - 0.16 * u, s * (0.7 + 0.38 * u + x * 0.7), -0.3 + z], 1)
    return curve([(0.04, s * 0.1, -0.12), (-0.04, s * 0.3, 0.06), *way[4::3]], 46)  # rooted in the crown


def pipe(f, s):
    """A horn: a copper steam pipe, bent and flanged, that ends in the bell of a whistle."""
    way = pipe_way(s)
    f.tube("copper", way, lambda u: 0.21 - 0.1 * u, 20)
    m = frames(way)
    for i in range(7, 43, 4):
        r = 0.21 - 0.1 * i / 45
        with f.frame(m[i]):
            f.lathe("copper2", [(r * 0.95, -0.045), (r * 1.17, -0.04), (r * 1.17, 0.04), (r * 0.95, 0.045)], 20)
    with f.frame(m[-1]):
        f.lathe("brass", [(0.08, -0.06), (0.13, -0.05), (0.12, 0.05), (0.17, 0.16), (0.12, 0.16), (0.07, 0.08)], 20)
        f.lathe("hole", [(0.1, 0.1), (0.02, 0.1)], 16)


def head(f, p, horn):
    """The block, hung on the piston at its crown. The seam between block and die is the mouth."""
    f.lathe("brass", [(0.1, 0.12), (0.2, 0.12), (0.22, 0.06), (0.3, 0.04), (0.34, -0.06), (0.1, -0.06)][::-1], 26)
    f.block("steel", (0.8, 0.86, 0.94), (0, 0, -0.48), 0.09, taper=(1.12, 1.2))
    # The long bowed nose of a ram, a casting that widens to the nostrils
    side = [(-0.3, 0.02), (-0.5, -0.06), (-0.64, -0.24), (-0.71, -0.48), (-0.71, -0.72), (-0.64, -0.93), (-0.3, -0.93)]
    with f.frame(np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)):
        f.plate("face", side, 0.25)
        f.plate("face", [(x - 0.02 * (x < -0.35), z) for x, z in side], 0.16)
    f.block("face", (0.36, 0.52, 0.24), (-0.5, 0, -0.84), 0.07)
    for s in (-1, 1):
        f.ball("hole", (-0.665, s * 0.17, -0.82), (0.04, 0.075, 0.05), 12, m=turn("x", s * 28))
    with f.frame(move(0, 0, -p["gape"])):
        f.block("die", (0.98, 0.94, 0.24), (-0.04, 0, -1.1), 0.05)
        f.block("steel", (0.9, 0.86, 0.05), (-0.04, 0, -1.215), 0.02)
        for s in (-1, 1):
            f.block("brass", (0.14, 0.1, 0.12), (-0.52, s * 0.3, -1.09), 0.02)
    f.block("maw", (0.74, 0.8, 0.1), (0, 0, -0.96))
    for s in (-1, 1):
        for x, z in ((-0.2, -0.72), (0.2, -0.72), (0.2, -0.3)):
            f.rivets("steel", [(x, s * 0.45, z)], 0.055, (0, s, 0))
    for s, lid in zip((-1, 1), p["lids"]):
        eye(f, p, s, lid)
        horn(f, s)
        # An ear below the horn
        with f.frame(move(0.0, s * 0.46, -0.52), turn("x", -s * (24 - p["ears"])), turn("z", 90 * s + 24 * s)):
            f.plate("face", [(0, -0.07), (0.2, -0.15), (0.42, -0.13), (0.62, 0.0), (0.42, 0.11), (0.2, 0.12), (0, 0.07)], 0.06)
    for i, (x, y, z, r) in enumerate(((-0.3, 0.0, 0.0, 0.17), (-0.36, 0.2, -0.06, 0.13), (-0.36, -0.2, -0.06, 0.13), (-0.1, 0.16, 0.06, 0.15),
                                      (-0.1, -0.16, 0.06, 0.15))):
        curl(f, (x, y, z), (-0.9 - x, y, 0.7), r, 1 if i % 2 else -1, i * 2.0, fat=0.045)


def anvil(f):
    """Sunk in the floor of the forge, and as broad as it is high."""
    f.block("hoof", (1.3, 1.24, 0.16), (HOME[0], 0, 0.08), 0.03)
    f.block("die", (1.0, 0.94, ANVIL - 0.24), (HOME[0], 0, 0.14 + (ANVIL - 0.24) / 2), 0.05, taper=(0.86, 0.86))
    f.block("steel", (0.98, 0.92, 0.12), (HOME[0], 0, ANVIL - 0.06), 0.03)


def trick(f, p):
    """The egg in the wine glass; and what is left of both."""
    whole = p["crack"] <= 0
    base = move(HOME[0] - 0.1, 0, ANVIL)
    show = lambda yes: scale(1.0 if yes else NONE)
    with f.frame(base, turn("y", p["ring"]), show(whole)):
        f.lathe("goblet", [(0.04, 0.0), (0.21, 0.0), (0.21, 0.025), (0.06, 0.05), (0.045, 0.09), (0.045, 0.19), (0.08, 0.23), (0.17, 0.28),
                           (0.215, 0.36), (0.21, GLASS), (0.185, GLASS),
                          (0.175, 0.38), (0.05, 0.28)], 26)
        with f.frame(move(0, 0, GLASS + 0.45 * EGG + p["egg"][0]), turn("y", p["egg"][1])):
            f.lathe("shell", [(max(math.cos(t), 0.04) * 0.178 * (1 - 0.13 * math.sin(t)), math.sin(t) * EGG) for t in np.linspace(-math.pi / 2,
                                                            math.pi / 2, 17)], 26, crease=170)
    k = p["crack"]
    with f.frame(move(HOME[0], 0, ANVIL + 0.012), show(not whole)):
        a = np.linspace(0, TAU, 30, endpoint=False)
        q = (0.42 + 0.09 * np.sin(a * 3 + 1) + 0.06 * np.sin(a * 5)) * (0.5 + 0.7 * min(k * 2, 1))
        f.plate("white", np.stack([np.cos(a) * q - 0.12, np.sin(a) * q], 1), 0.02)
    # The yolk creeps over the edge and down the front
    run = curve([(-0.2, -0.1, ANVIL + 0.03), (-0.44, -0.12, ANVIL + 0.03), (-0.53, -0.13, ANVIL - 0.03), (-0.545, -0.13, ANVIL - 0.2),
                 (-0.56, -0.13, ANVIL - 0.5)], 40)
    n = max(k, 0.12) * 39
    way = np.stack([np.interp(np.linspace(0, n, 14), np.arange(40), run[:, i]) for i in range(3)], 1) + v(HOME[0], 0, 0)
    with f.frame(show(not whole)):
        f.tube("yolk", way, [0.12, 0.13, 0.09, 0.07, 0.09, 0.06], 14)
    for i, (x, y, z, t) in enumerate(((-0.75, -0.5, 0.5, 40), (-0.9, 0.3, 0.7, 160), (0.1, -0.95, 0.6, 250), (-0.5, -0.8, 0.9, 90))):
        fly = min(k * 3.2, 1.0)
        w = v(HOME[0] - 0.1, 0, ANVIL + 0.2) + v(x, y, 0) * fly * 1.25 + v(0, 0, z * 4 * fly * (1 - fly)) - v(0, 0, (ANVIL + 0.16) * fly**2)
        with f.passing(move(*w), turn(unit(v(y, 1, x)), t * (1 + 2 * fly) if fly < 1 else 90 * (i % 2)), show(not whole)):
            if i < 2:
                f.lathe("shell", [(0.03, -0.12), (0.09, -0.1), (0.14, -0.04), (0.15, 0.03), (0.135, 0.03), (0.08, -0.07)], 9, smooth=False)
            else:
                f.plate("goblet", [(-0.1, -0.08), (0.12, -0.05), (0.02, 0.13)], 0.025)


def nothing(f, p):
    """At the near shoulder; the flywheel of the lever press would go here."""


def tup(horn, trunk, side, /, prize=trick, **change):
    """`prize` is what stands on the anvil."""
    p = {**REST, **change}
    f = Foe()
    twist = turn("z", p["twist"])
    top = move(*(HOME + v(*p["body"]))) @ twist @ turn("x", p["roll"]) @ turn("y", p["tilt"])
    crown = top @ move(0, 0, -p["out"])
    skull = crown @ turn("y", -p["tilt"] * p["level"]) @ turn("x", -p["roll"] * p["level"]) @ turn("z", p["look"]) @ turn("y", p["nod"]) @ scale(BIG)
    anvil(f)
    prize(f, p)
    for s, (x, y, z, tip), knee in zip((-1, 1), p["feet"], p["knees"]):
        leg(f, at(top, HIP[0], s * HIP[1], HIP[2]), v(FOOT[0] + x, s * FOOT[1] + y, FOOT[2] + z), tip, knee, s, twist[:3, :3])
    with f.frame(top):
        shoulders(f)
        trunk(f, p)
        side(f, p)
        f.lathe("brass", [(0.18, -0.34), (0.26, -0.34), (0.28, -0.28), (0.34, -0.26), (0.34, -0.14), (0.18, -0.14)], 28)
        with f.turning("z", 0, lit=move(-4, -4, 0)):  # polished, and bright although it comes out of the shade
            f.rod("steel", (0, 0, -p["out"]), (0, 0, -0.1), 0.15, segs=24)
    # Two hoses bring the steam to the horns; what they are too long they hang through
    for s in (-1, 1):
        a, b = at(top, 0.3, s * 0.42, -0.2), at(skull, 0.3, s * 0.24, -0.04)
        d = np.linalg.norm(b - a)
        slack = math.sqrt(max(1.75**2 - d * d, 0.0)) * 0.36
        back = top[:3, :3] @ v(0.9, s * 0.45, 0)
        f.tube("hose", curve([a, a * 0.75 + b * 0.25 + back * slack * 0.8, (a + b) / 2 + back * slack, a * 0.25 + b * 0.75 + back * slack * 0.8, b],
                             22), 0.075, 12)
    with f.frame(skull):
        head(f, p, horn)
    places = {"near": at(skull, *(pipe_way(-1)[-1] + v(-0.16, -0.05, 0.1))), "far": at(skull, *(pipe_way(1)[-1] + v(-0.16, 0.05, 0.1))),
              "top": at(top, 0.6, 0, 1.3), "die": at(skull, -0.4, 0, -HEAD), "gland": at(top, -0.3, -0.2, -0.3),
              "nose": at(skull, -0.8, -0.2, -0.84), "nose2": at(skull, -0.8, 0.2, -0.84)}
    for i in range(PUFFS):
        q, age, size, right, up, lean = p["puffs"][i] if i < len(p["puffs"]) and p["puffs"][i][2] > 0 else ("top", 0.0, 0.0, 0, 0, 0)
        far = 1 - (1 - age) ** 1.7
        wisp(f, SHEET, drift(SHEET, places[q], right * far, up * far) + SHEET[:3, 2] * 0.3, size, age, seed=i, lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def puff(i, first, last, *rest):
    """A cloud that lives from frame `first` to frame `last`."""
    where, size, right, up, lean = rest
    age = (i - first) / (last - first)
    return (where, min(max(age, 0.0), 1.0), size if 0 < age < 1 else 0.0, right, up, lean)


def idle(i):
    """The trick: down on the egg, fast enough to frighten people, and stopped a hair above it. The egg trembles, he does not; then up again."""
    p = keys(i, dict(out=[(0, REST["out"]), (2, REST["out"]), (10, OVER - 0.14), (14, OVER - 0.14), (22, REST["out"]), (24, REST["out"])],
                     body=[(0, (0, 0, 0)), (4, (0, 0, 0.02)), (10, (0, 0, -0.03)), (14, (0, 0, -0.03)), (22, (0, 0, 0))],
                     gaze=[(0, REST["gaze"]), (10, (0.0, -0.95)), (14, (0.0, -0.95)), (18, (0.2, 0.1)), (22, REST["gaze"])],
                     lids=[(0, REST["lids"]), (9, (0.12, 0.12)), (14, (0.12, 0.12)), (16, (0.62, 0.62)), (18, (0.62, 0.62)), (21, REST["lids"])],
                     nod=[(0, 0.0), (6, 3.0), (10, 0.0), (17, -4.0), (23, 0.0)], ears=[(0, 0.0), (6, 8.0), (11, -6.0), (16, 3.0), (22, 0.0)]))
    shake = max(0.0, 1 - abs(i - 11) / 4)
    p.update(egg=(0.0, 5 * shake * math.sin(i * 2.6)), ring=1.6 * shake * math.sin(i * 2.6 + 1),
             puffs=(puff(i, 13, 23, "near", 0.24, 0.3, 0.45, 40),))
    return p


START = {**REST, **idle(0)}


def hop(i, first, last, high):
    """How high the egg is that a blow throws up, and how it leans."""
    t = (i - first) / (last - first)
    return (4 * high * t * (1 - t), 26 * math.sin(t * TAU)) if 0 < t < 1 else (0.0, 0.0)


def hit(i):
    """The block is driven up against the shoulders and the whole frame rings; steam goes off at both horns, and the egg jumps in its glass."""
    up = dict(body=(0.1, -0.12, -0.2), tilt=-11.0, roll=3.0, twist=6.0, out=0.5, nod=-14.0, look=20.0, gape=0.14, lids=(0.86, 0.86), ears=44.0)
    back = dict(body=(0.07, -0.08, -0.26), tilt=-5.0, roll=1.0, twist=3.0, out=0.86, nod=-6.0, look=14.0, gape=0.03, lids=(0.8, 0.72), ears=-14.0)
    over = dict(body=(-0.02, 0.02, 0.03), tilt=2.5, roll=-1.0, twist=-1.0, out=0.56, nod=4.0, look=6.0, gape=0.0, lids=(0.36, 0.34), ears=10.0,
                gaze=(0.3, 0.0))
    return play(i, START, [(0, {}), (1, up), (3, back), (5, over), (7, {})], egg=hop(i, 0.5, 5.5, 0.34),
                ring=4 * math.sin(i * 2.2) * (1 - i / 7) if i else 0.0,
                puffs=(START["puffs"][0], puff(i, 0, 6.5, "near", 0.52, 0.35, 0.5, 40), puff(i, 0, 6.5, "far", 0.46, -0.3, 0.5, 140)))


def strike(i):
    """He crouches, leaps over the anvil, tips forward in the air and lets the piston go: one blow, straight, from full height. Then he hops back."""
    crouch = dict(body=(0.1, -0.12, -0.62), tilt=-7.0, twist=-4.0, out=0.5, nod=6.0, look=0.0, lids=(0.36, 0.36), gaze=(0.5, 0.0), ears=30.0,
                  knees=(0.1, 0.1))
    spring = dict(body=(-0.24, 0.36, 0.12), tilt=6.0, twist=-14.0, out=0.5, nod=0.0, look=-2.0, lids=(0.2, 0.2), gaze=(0.5, -0.1), ears=-20.0,
                  knees=(0.0, 0.0),
                  feet=((-0.04, 0.1, 0.0, 14.0), (-0.04, 0.1, 0.06, 20.0)))
    air = dict(body=(-0.72, 1.08, 0.34), tilt=20.0, twist=-24.0, out=0.5, nod=2.0, look=-2.0, lids=(0.16, 0.16), gaze=(0.4, -0.3), ears=-34.0,
               knees=(0.35, 0.35), gape=0.05,
               feet=((-0.1, 0.8, 1.0, 40.0), (0.1, 0.7, 0.9, 44.0)))
    blow = dict(body=(-0.88, 1.31, -0.02), tilt=37.0, twist=-28.0, out=1.38, nod=-3.0, look=-2.0, lids=(0.3, 0.3), gaze=(0.3, -0.3), ears=-40.0,
                knees=(0.4, 0.4), gape=0.0,
                feet=((-0.75, 1.75, 1.05, 52.0), (0.3, 0.9, 0.5, 56.0)))
    sink = dict(body=(-0.87, 1.29, -0.66), tilt=31.0, twist=-26.0, out=1.02, nod=-6.0, look=0.0, lids=(0.7, 0.66), gaze=(0.3, -0.3), ears=24.0,
                knees=(0.3, 0.3), gape=0.0,
                feet=((-1.15, 1.35, 0.0, 0.0), (-0.1, 1.1, 0.0, 0.0)))
    back = dict(body=(-0.5, 0.76, 0.0), tilt=2.0, twist=-12.0, out=0.52, nod=4.0, look=4.0, lids=(0.3, 0.3), ears=-24.0, knees=(0.2, 0.2),
                feet=((-0.5, 0.3, 0.7, 26.0), (-0.1, 0.6, 0.5, 26.0)))
    land = dict(body=(0.02, -0.02, -0.34), tilt=-3.0, twist=1.0, out=0.72, nod=5.0, look=8.0, lids=(0.44, 0.44), ears=16.0)
    high, lean = hop(i, 7, 11.6, 0.5)
    return play(i, START, [(0, {}), (2, crouch), (4, spring), (6, air), (7, blow), (9, sink), (10.6, back), (12, land), (13, {})], egg=(high, lean),
                ring=5 * math.sin(i * 2.4) * (1 - (i - 3) / 10) if 3 < i < 13 else 0.0,
                puffs=(START["puffs"][0], puff(i, 3, 9, "top", 0.46, 0.6, 0.0, 20), puff(i, 6.7, 12, "near", 0.46, 0.7, 0.5, 40),
                       puff(i, 6.7, 12, "far", 0.4, 0.3, 0.8, 60)))


def fall(i):
    """The steam gives out. The block sinks by fits and starts, stops once more above the egg, and he almost holds it; then the egg cracks."""
    touch = lambda low, gap: OVER + low - gap
    down = OVER + GLASS + 1.45 * EGG
    jolt = dict(body=(0.06, -0.08, -0.1), tilt=-6.0, out=0.5, nod=-8.0, lids=(-0.1, -0.1), gaze=(0.0, 0.2), ears=30.0, gape=0.08)
    slip = dict(body=(0.02, 0.0, -0.2), tilt=1.0, roll=3.0, out=0.78, nod=2.0, lids=(0.2, 0.2), gaze=(0.0, -0.6), ears=-10.0)
    hold = dict(body=(0.0, 0.0, -0.3), tilt=0.0, roll=1.0, out=touch(-0.3, 0.14), nod=0.0, lids=(-0.12, -0.12), gaze=(0.0, -1.0), ears=-24.0)
    strain = dict(body=(0.0, 0.0, -0.36), tilt=0.0, roll=-2.0, level=1.0, out=touch(-0.36, 0.12), nod=0.0, lids=(0.5, 0.5), gaze=(0.0, -1.0),
                  ears=-30.0)
    crack = dict(body=(0.0, 0.0, -0.46), tilt=2.0, roll=-3.0, level=1.0, out=down - 0.46, nod=0.0, lids=(0.0, 0.0), gaze=(0.0, -0.8), ears=30.0,
                 look=8.0)
    sag = dict(body=(0.05, -0.05, -1.0), tilt=5.0, roll=-8.0, twist=4.0, level=1.0, out=down - 1.0, nod=0.0, lids=(0.6, 0.6), gaze=(0.0, -0.6),
               ears=46.0, look=10.0, knees=(0.3, 0.3),
               feet=((0.0, -0.1, 0.0, 0.0), (0.0, 0.1, 0.0, 0.0)))
    rest = {**sag, "body": (0.05, -0.05, -1.06), "out": down - 1.06, "roll": -9.0, "lids": (0.86, 0.86), "ears": 52.0}
    return play(i, START, [(0, {}), (1, jolt), (3, slip), (5, hold), (7, strain), (8, crack), (11, sag), (13, rest), (15, rest)],
                crack=0.0 if i < 8 else min((i - 7.4) / 6, 1.0),
                egg=(0.0, 6 * math.sin(i * 2.6) if 4 < i < 8 else 0.0),
                puffs=(START["puffs"][0], puff(i, 0, 7, "near", 0.5, 0.35, 0.6, 40), puff(i, 0, 7, "far", 0.44, -0.3, 0.6, 140),
                       puff(i, 2, 9, "top", 0.44, 0.0, 0.3, 60),
                       puff(i, 8, 14, "gland", 0.44, 0.5, 0.7, 50), puff(i, 9.5, 15, "near", 0.32, 0.25, 0.5, 60)))


STUFFS = {
    "frame": stuff((84, 142, 108), (14, 40, 34), 1.0, 0.5),
    "flange": stuff((142, 192, 146), (14, 40, 34), 1.0, 0.32),
    "face": stuff((206, 214, 224), (34, 40, 60), 1.0, 0.36),
    "die": stuff((128, 134, 160), (24, 24, 44), 1.0, 0.5),
    "hoof": stuff((112, 112, 138), (22, 20, 36), 1.0, 0.5),
    "wool": stuff((255, 240, 208), (92, 66, 50), 0.8, 0.12, 0.9),
    "wool2": stuff((226, 200, 160), (92, 66, 50), 1.0, 0.3, 0.8),
    "hose": stuff((170, 74, 58), (70, 20, 16), 1.0, 0.45),
    "iris": stuff((255, 200, 62), (110, 56, 6), 1.0, 0.0, 0.9, True),
    "pupil": stuff((34, 26, 38), (14, 10, 18), 1.0, 0.0, 0.8),
    "white": stuff((255, 248, 230), (90, 76, 70), 0.6, 0.0, 0.8, True),
    "goblet": stuff((206, 244, 236), (22, 66, 70), 0.9, 0.12, 1.0, True),
    "shell": stuff((255, 236, 206), (96, 64, 44), 0.7, 0.14, 1.0, True),
    "yolk": stuff((255, 176, 44), (124, 56, 4), 1.0, 0.0, 0.9, True),
}


# ---------------------------------------------------------------------------------------------------------------------
# The smith: the anvil on its block for a body, and the horn of an anvil on his own brow
# ---------------------------------------------------------------------------------------------------------------------
BLOOM = 0.92  # how high the hot iron stands on the anvil; the die comes down on it as it does on the egg


def beak(f, long, r, up, mat="horn"):
    """The horn of an anvil, from the origin toward -x: a cone that turns up at the tip, flat on top."""
    u = np.linspace(0, 1, 15)
    f.tube(mat, np.stack([-long * u, 0 * u, up * u**2 + r * 0.3 * u], 1), r * (1 - u) ** 0.62 + 0.03, 18, flat=1.0, up=(0, 1, 0))


def brow(f, s):
    """In place of the pipes: on the far side the slab of the anvil that lies on his head, on the near one the horn in front of it."""
    if s < 0:
        # Bright, although the block above it takes its light and it shows its lower side: it is lit as if it were tipped back
        with f.frame(move(-0.4, 0, -0.02), turn("y", 10)), f.turning("z", 0, lit=move(-5, -5, 1) @ turn((0.56, -0.83, 0), -58)):
            beak(f, 1.5, 0.29, 0.42)
            with f.frame(turn("y", -90)):
                f.lathe("brass", [(0.27, 0.06), (0.345, 0.06), (0.335, 0.17), (0.26, 0.17)], 26)
        return
    with f.turning("z", 0, lit=move(-5, -5, 1)):
        f.block("horn", (1.5, 1.12, 0.17), (0.24, 0, 0.035), 0.04)
        f.block("steel", (1.54, 1.16, 0.06), (0.24, 0, 0.13), 0.02)
    f.block("die", (0.5, 0.9, 0.2), (0.62, 0, -0.14), 0.04, taper=(1.5, 1.1))
    for y in (-0.42, 0.42):
        f.rivets("brass", [(-0.2, y, 0.16), (0.72, y, 0.16)], 0.06)


def stump(f, p):
    """The smith's block, a piece of an oak with iron hoops, and on it his anvil."""
    f.lathe("log", [(0.5, 0.1), (0.86, 0.1), (0.8, 0.24), (0.75, 0.5), (0.76, 0.74), (0.8, 0.86), (0.6, 0.87)], 13, smooth=False)
    f.lathe("wood", [(0.72, 0.86), (0.7, 0.9), (0.02, 0.905)], 26)
    for r in (0.6, 0.45):
        with f.frame(move(0, 0, 0.905)):
            f.ring("log", r, 0.012, segs=30, thin=6)
    for z, r in ((0.27, 0.795), (0.7, 0.765)):
        f.lathe("hoop", [(r - 0.03, z - 0.07), (r + 0.045, z - 0.07), (r + 0.045, z + 0.07), (r - 0.03, z + 0.07)], 32)
        for a in (200, 236, 272):
            with f.frame(turn("z", a), move(r + 0.04, 0, z), turn("y", 90)):
                f.lathe("brass", [(0.045, 0), (0.035, 0.03), (0.01, 0.04)], 10)
    # A horseshoe on it for luck, and a hammer behind the hoops
    with f.frame(turn("z", 222), move(0.84, 0, 0.5), turn("y", 90), turn("z", 90)):
        a = np.linspace(-1.05, math.pi + 1.05, 21)
        r = 0.2 + 0.03 * np.sin(a)
        f.tube("steel", np.stack([np.cos(a) * r, np.sin(a) * r * 1.12, 0 * a], 1), 0.055, 8, flat=1.0, up=(0, 0, 1))
        for q in a[2:-2:4]:
            f.ball("hole", (0.215 * math.cos(q), 0.225 * math.sin(q), 0.05), 0.02, 8)
    with f.frame(turn("z", 286), move(0.86, 0, 0.62), turn("x", 14)):
        f.beam("wood", (0, 0, -0.62), (0, 0, 0.42), 0.09, 0.08, bevel=0.02)
        f.block("steel", (0.2, 0.5, 0.2), (0.0, 0, 0.46), 0.04)
    # The anvil, across the picture, so that one sees at once what it is
    with f.frame(move(0.02, 0, 0.9), turn("z", -40)):
        f.block("horn", (0.98, 0.72, 0.13), (0, 0, 0.065), 0.03)
        f.block("horn", (0.72, 0.5, 0.18), (0, 0, 0.2), 0.03, taper=(0.62, 0.72))
        f.block("horn", (0.46, 0.36, 0.16), (0, 0, 0.36), 0.02, taper=(1.5, 1.2))
        f.block("horn", (0.98, 0.46, 0.25), (0.14, 0, 0.55), 0.03)
        f.block("steel", (1.02, 0.5, 0.07), (0.14, 0, 0.7), 0.02)
        f.block("horn", (0.34, 0.4, 0.15), (0.74, 0, 0.6), 0.03)
        f.block("steel", (0.36, 0.44, 0.06), (0.76, 0, 0.705), 0.02)
        f.block("hole", (0.09, 0.09, 0.02), (0.5, 0, 0.735))
        with f.frame(move(-0.34, 0, 0.53)):
            beak(f, 0.92, 0.2, 0.14)


def sparks(f, p):
    """From under the die, wherever that is."""
    t = p["spark"]
    here = at(f.at, 0, 0, -p["out"] - HEAD)
    rng = np.random.default_rng(5)
    with f.named("sparks"), f.frame(np.linalg.inv(f.at), move(*here), SHEET):
        for i in range(18):
            a, fast, wait = math.radians(8 + 164 * ((i * 7) % 18) / 17), rng.uniform(0.9, 1.9), rng.uniform(0.0, 0.18)
            q = min(max((t - wait) / (1 - wait), 0.0), 1.0)
            go = lambda u: v(math.cos(a) * 1.15, math.sin(a) * 0.8) * fast * (1 - (1 - u) ** 2) - v(0, 1.25 * u * u)
            (x, y), (dx, dy) = go(q), go(q + 0.04) - go(q)
            with f.passing(move(x, y, 0.7) @ turn("z", math.degrees(math.atan2(dy, dx))), scale(1.0 if 0 < q < 1 else NONE)):
                long, wide = 0.34 * (1 - q) + 0.09, 0.075 * (1 - 0.55 * q)
                f.plate(("glow", "fire", "ember")[i % 3], [(long * 0.7, 0), (0, wide), (-long, 0), (0, -wide)], 0.02)


def bloom(f, p):
    """What he forges: a piece of iron, white hot. In the end he comes down on it for good."""
    k = p["crack"]
    high = BLOOM if k <= 0 else 0.3 - 0.2 * min(k * 2.5, 1.0)
    wide = min(0.31 * math.sqrt(BLOOM / high), 0.78)
    with f.frame(move(HOME[0], 0, ANVIL + 0.45 * p["egg"][0]), turn("y", 0.35 * p["egg"][1])):
        for j, (z0, z1, hot) in enumerate(((0.0, 0.1, "coal"), (0.1, 0.24, "ember"), (0.24, 1.0, "fire"))):
            for n, mat in enumerate((hot, "coal", "slag")):
                with f.frame(scale(1.0 if n == (0 if k < 0.35 else 1 if k < 0.75 else 2) else NONE)):
                    z = np.linspace(z0, z1, 5)
                    r = wide * (1 + 0.16 * np.sin(z * math.pi) + 0.05 * np.sin(z * 9 + 1))
                    f.lathe(mat, [(q, h * high) for q, h in zip(r, z)], 26, crease=175)
                    if j == 2:
                        f.lathe("glow" if n == 0 else mat, [(r[-1], high), (0.02, high)], 26)
        # Scale that comes off
        with f.frame(scale(1.0 if k <= 0 else NONE)):
            for a, z, size in ((160, 0.34, 0.075), (205, 0.2, 0.09), (250, 0.5, 0.06), (262, 0.2, 0.08), (182, 0.78, 0.05)):
                with f.frame(turn("z", a), move(wide * 1.1, 0, z * high)):
                    f.ball("coal", (0, 0, 0), (0.03, size, size * 0.6), 10)
        # What runs over the edge when it is crushed
        for i, (x, y) in enumerate(((-0.62, -0.3), (-0.55, 0.36), (0.1, -0.66))):
            q = min(k * 2, 1.0)
            for n, mat in enumerate(("fire", "coal", "slag")):
                with f.frame(scale(1.0 if k > 0 and n == (0 if k < 0.35 else 1 if k < 0.75 else 2) else NONE)):
                    f.ball(mat, (x, y, 0.02 - 0.2 * q), (0.17, 0.2, 0.09 + 0.2 * q), 14)


SNORT = dict(near=("nose", -0.5, 0.05, 172), far=("nose2", -0.62, 0.3, 150))  # his steam comes out of his nose


def forging(clip, i):
    """The clips of the steam hammer. Where that one stops above the egg this one touches, and sparks fly."""
    p = dict(idle=idle, hit=hit, strike=strike, fall=fall)[clip](i)
    p["puffs"] = tuple((SNORT[q[0]][0], q[1], q[2], *SNORT[q[0]][1:]) if q[0] in SNORT else q for q in p["puffs"])
    first, last = dict(idle=(9.3, 17), hit=(0.4, 6), strike=(6.6, 12.5), fall=(7.6, 14))[clip]
    t = (i - first) / (last - first)
    p["spark"] = t if 0 < t < 1 else 0.0
    return p


SMITH = {
    "frame": stuff((186, 78, 60), (62, 14, 16), 1.0, 0.5),
    "flange": stuff((240, 156, 112), (84, 28, 18), 1.0, 0.3),
    "horn": stuff((178, 192, 220), (30, 36, 58), 1.0, 0.42),
    "log": stuff((178, 116, 74), (62, 30, 16), 1.0, 0.55),
    "wood": stuff((240, 196, 130), (96, 56, 24), 1.0, 0.35),
    "hoop": stuff((92, 98, 128), (20, 20, 36), 1.0, 0.5),
    "hose": stuff((92, 74, 84), (26, 16, 26), 1.0, 0.45),
    "slag": stuff((96, 64, 74), (24, 12, 20), 1.0, 0.4, 0.9),
}


FOES = {
    "tup": dict(make=functools.partial(tup, pipe, cylinder, nothing), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(120, 40, 10),
                stuffs=STUFFS, **VIEW),
    "tup_anvil": dict(make=functools.partial(tup, brow, stump, sparks, prize=bloom), room=(130, 54, 10), stuffs={**STUFFS, **SMITH},
                      clips={c: functools.partial(forging, c) for c in ("idle", "hit", "strike", "fall")}, hand=["--glow", 1.2], **VIEW),
}
