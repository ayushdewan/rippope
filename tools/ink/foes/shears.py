"""The Shearjaw: a pair of bookbinder's board shears that lies in wait like a crocodile. The cutting table is its lower jaw, the long curved knife the
upper one, the set screws along the knife beam are the ridge on its back, two oil cups with spring lids its eyes, and a strip of red book cloth its
tongue. Under the bed, between iron ribs, is what it has swallowed: boards. There is not one tooth in it, only a blade.

Knife, beam and counterweight are one lever on one pin, as on the machine: when the jaw opens the tail goes down, and when it snaps the tail flies
up. The knife and what lies on the table are parts to be exchanged: `shears(KNIFE, WORK, **pose)`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, aim, curve, move, reach, scale, stuff, turn, unit, v
from steam import facing
from still import play, through

VIEW = dict(yaw=45, raised=10)
SHEET = facing(**VIEW)
NONE = 1e-5

BED, PIN = 1.22, 1.42  # heights of the table and of the pin that the lever turns on
LONG, HALF = 2.8, 0.6  # how far the table stands out before the pin, and half its width
ROOT, KNIFE = 0.12, 3.76  # where the knife begins behind the pin, and how long it is: it stands out over the table, so that it arrives first
SIDE = -0.7  # the plane of the knife, just outside the near edge of the table
HIPS = ((-0.3, 0.6, 0.92), (1.3, 0.6, 0.92))

# How it lies when nothing happens. Every clip is a set of changes to this.
REST = dict(
    body=(0.0, 0.0, 0.0),
    pitch=0.0,  # degrees that the snout is up
    roll=0.0,  # toward the viewer
    open=25.0,  # the knife above the table; the tail is the other end of it
    flex=0.0,  # how far the counterweight bends the tail, in degrees
    near=((-0.95, -1.42, 0.0), (1.62, -1.4, 0.0)),  # feet, the front one first
    far=((-0.95, 1.42, 0.0), (1.62, 1.4, 0.0)),
    lids=(0.3, 0.3),  # 0 open, 1 shut: the near eye and the far one
    look=(4.0, 30.0),  # up, and toward the viewer
    slit=0.4,  # how wide the pupils are
    feed=0.8,  # how much of the cloth hangs over the front edge
    loll=(-6.0, 62.0),  # how it hangs: forward at the edge, and at its end
    wave=0.0,
    scrap=(0.0, 0.0, 0.0, 0.0, 0.0),  # a piece that is cut off: size, where it is, and how it is turned
    sweep=(0.0, 0.0, 0.0),  # the arc that the knife leaves in the air: strength, from, to
    off=0.0,  # 1 when the weights have come off the tail
    weight=(0.0, 0.0, 0.0, 0.0, 0.0),  # where they are then, how they lie and how far they have rolled
    spill=0.0,  # how far the boards have slid out
)


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else NONE)


def at(m, *q):
    return (m @ v(*q, 1))[:3]


def leaf(f, mat, a, b, z=0.0):
    """A flat strip on a sheet between two edges with as many points each."""
    k = len(a)
    pts = np.column_stack([np.vstack([a, b]), np.full(2 * k, z)])
    f.add(mat, pts, [t for i in range(k - 1) for t in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))])


UP = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet whose x and y are x and z, and that faces the viewer


# ---------------------------------------------------------------------------------------------------------------------
# The lever: upper jaw, skull and tail
# ---------------------------------------------------------------------------------------------------------------------
def edge(u):
    """The cutting edge of the curved knife, 0 at the root and 1 at the point: below the table all along when it is shut."""
    return -0.24 - 0.2 * np.sin(np.pi * u) ** 0.9 + 0.3 * u**2.6


# Steel is bright because it mirrors the light. Here a side that faces the viewer lies in the shade, so knife and boards are lit as if they were
# turned to the sun and stood free; `passing` keeps their marks on them.
SUNNY = move(-30, -30, 30) @ turn("z", -42)


def curved(f, p):
    """The knife, on the sheet of the lever: a long sabre of bright steel with a ground edge, bolted to its beam."""
    u = np.linspace(0, 1, 25)
    x = ROOT - KNIFE * u
    low = edge(u)
    back = low + 0.42 + 0.2 * np.sin(np.pi * u) ** 0.8 - 0.26 * u**3
    with f.passing(move(0, SIDE, 0) @ UP, lit=SUNNY @ turn("y", REST["open"]) @ move(0, SIDE, 0) @ UP):
        f.plate("blade", [*zip(x, low), *zip(x[::-1], back[::-1])], 0.07)
        ground = low + 0.15 * np.clip(np.sin(np.pi * (0.06 + 0.94 * u)), 0.0, 1) ** 0.5
        f.plate("ground", [*zip(x, low - 0.004), *zip(x[::-1], ground[::-1])], 0.02, 0.045)
        f.plate("spine", [*zip(x, back - 0.13), *zip(x[::-1], back[::-1])], 0.02, 0.043)
        # Bolts through beam and knife
        for t in (0.1, 0.27, 0.44, 0.61, 0.77):
            q, h = ROOT - KNIFE * t, float(np.interp(t, u, back)) - 0.13
            with f.frame(move(q, h, 0.03)):
                f.lathe("brass", [(0.02, 0.0), (0.085, 0.0), (0.085, 0.035), (0.05, 0.06), (0.02, 0.06)], 12)
    top = lambda t: float(np.interp(t, u, back))
    # The beam it hangs on, inside of it
    path = [(0.15, -0.46, 0.12)] + [(ROOT - KNIFE * t, -0.5, top(t) + 0.02) for t in (0.12, 0.3, 0.5, 0.7, 0.86)]
    f.tube("enamel", curve(path, 34), [0.3, 0.27, 0.22, 0.18, 0.14, 0.1], 16, flat=0.72, up=(0, 1, 0))
    f.tube("gilt", curve(path[1:], 30) + v(0, -0.13, 0.1), 0.028, 8)
    # Set screws with square heads: the ridge of its back
    for t, r in ((0.41, 0.115), (0.52, 0.105), (0.63, 0.095), (0.74, 0.085)):
        with f.frame(move(ROOT - KNIFE * t, -0.5, top(t) + 0.12), turn("y", 14 - 18 * t)):
            f.lathe("steel", [(0.02, 0), (r * 0.62, 0), (r * 0.62, 0.17), (0.02, 0.17)], 10)
            f.block("brass", (r * 1.9, r * 1.9, 0.15), (0, 0, 0.22), 0.02, taper=(0.8, 0.8))
    # A brass shoe at the point, with two screws that are its nostrils, and the grip that a hand once pulled
    tip = top(0.93)
    with f.frame(move(ROOT - KNIFE * 0.925, -0.6, tip - 0.06), turn("y", 8)):
        f.block("brass", (0.46, 0.3, 0.3), (0, 0, 0), 0.06, taper=(0.8, 0.85))
        for s in (-1, 1):
            with f.frame(move(-0.235, s * 0.07, 0.03), turn("y", -90)):
                f.lathe("hole", [(0.01, 0.0), (0.045, 0.0), (0.045, 0.012), (0.01, 0.012)], 10)
        with f.frame(move(0.04, 0, 0.12), turn("y", -14)):
            f.lathe("brass", [(0.03, 0), (0.1, 0), (0.1, 0.06), (0.05, 0.1), (0.03, 0.1)], 16)
            f.lathe("boxwood", [(0.03, 0.1), (0.085, 0.1), (0.13, 0.22), (0.145, 0.38), (0.12, 0.54), (0.07, 0.61), (0.03, 0.62)], 18)


def eye(f, p, k, y):
    """An oil cup on the skull: a sight glass with a slit in it, and a spring lid."""
    with f.frame(move(-0.04, y, 0.62), scale(1.22)):
        f.lathe("enamel", [(0.05, -0.42), (0.27, -0.42), (0.24, -0.16), (0.2, 0.0), (0.05, 0.0)], 22)
        up, near = p["look"]
        # It looks where it looks whatever the jaw does, or a wide open jaw would look at the ceiling
        up = math.radians(up - 0.55 * (p["open"] - REST["open"]))
        a = math.radians(near)
        d = v(-math.cos(up) * math.cos(a), -math.cos(up) * math.sin(a), math.sin(up))
        with f.frame(aim((0, 0, 0.13), d, up=(0, 0, 1))):  # x is up, y away from the viewer
            f.lathe("enamel", [(0.05, -0.3), (0.2, -0.26), (0.31, -0.12), (0.335, 0.03), (0.3, 0.1), (0.05, 0.1)], 28, crease=50)
            f.lathe("brass", [(0.26, 0.08), (0.325, 0.08), (0.33, 0.13), (0.29, 0.17), (0.26, 0.15)], 28)
            f.lathe("iris", [(0.265, 0.12), (0.2, 0.155), (0.02, 0.17)], 26)
            t = np.linspace(-1, 1, 13)
            w = 0.028 + 0.1 * p["slit"] * (1 - t * t)
            w = w * np.sqrt(np.clip(1 - t**4, 0, 1)) + 0.002
            leaf(f, "hole", np.stack([0.225 * t, -w], 1), np.stack([0.225 * t, w], 1), 0.18)
            f.ball("cream", (0.09, -0.075, 0.18), 0.03, 8)
            # The lid comes down from above, heavier toward the snout
            c = math.acos(1 - 2 * min(max(p["lids"][k], 0.02), 0.985))
            with f.frame(turn("z", 14 * (1 if k == 0 else -1) * (1 - p["lids"][k]))):
                q = np.linspace(-c, c, 21)
                f.plate("lid", np.stack([0.325 * np.cos(q), 0.325 * np.sin(q)], 1), 0.06, 0.215)
            # Shut, it has a lash, or it would be a coin
            with f.frame(shown(p["lids"][k] > 0.9)):
                q = np.linspace(-1, 1, 15)
                low = np.stack([-0.1 + 0.075 * q * q, 0.24 * q], 1)
                leaf(f, "hole", low, low + np.stack([0.055 * np.sqrt(1 - q * q) + 0.004, 0 * q], 1), 0.25)
        # The hinge of the lid
        f.rod("brass", (0.1, -0.13, 0.44), (0.1, 0.13, 0.44), 0.05, segs=12)


def skull(f, p):
    """The pin and the barrel round it, and on it the eyes."""
    with f.frame(turn("x", 90)):
        f.lathe("enamel", [(0.05, -0.62), (0.29, -0.62), (0.33, -0.5), (0.33, 0.52), (0.29, 0.6), (0.05, 0.6)], 30)
        f.lathe("gilt", [(0.3, -0.06), (0.345, -0.06), (0.345, 0.06), (0.3, 0.06)], 30)
        f.lathe("brass", [(0.05, 0.6), (0.24, 0.6), (0.24, 0.72), (0.2, 0.76), (0.05, 0.76)], 6, smooth=False)
        f.lathe("steel", [(0.02, 0.74), (0.11, 0.74), (0.11, 0.88), (0.08, 0.92), (0.02, 0.92)], 16)
        f.lathe("brass", [(0.05, -0.76), (0.2, -0.76), (0.24, -0.72), (0.24, -0.6), (0.05, -0.6)], 6, smooth=False)
    for k, y in ((0, -0.36), (1, 0.4)):
        eye(f, p, k, y)


TAIL = [(0.05, 0, 0.12), (0.55, 0, 0.45), (1.15, 0, 0.78), (1.75, 0, 0.92), (2.3, 0, 0.98), (2.75, 0, 1.12)]
DISCS = ((0.0, 0.4, 0.17, "steel"), (0.2, 0.33, 0.15, "brass"), (0.38, 0.3, 0.14, "steel"), (0.55, 0.23, 0.12, "brass"), (0.7, 0.19, 0.12, "steel"))


def bowed(path, deg):
    """The tail bends more the nearer to its end."""
    out = [v(*path[0])]
    for i, (a, b) in enumerate(zip(path, path[1:])):
        out.append(out[-1] + turn("y", deg * (i + 1) / (len(path) - 1))[:3, :3] @ (v(*b) - v(*a)))
    return np.array(out)


def weights(f):
    """The counterweight: discs of iron and brass on the end of the tail, each smaller than the one before, along z."""
    for z, r, t, mat in DISCS:
        f.lathe(mat, [(0.05, z), (r - 0.03, z), (r, z + 0.03), (r, z + t - 0.03), (r - 0.03, z + t), (0.05, z + t)], 26)
    f.lathe("brass", [(0.05, 0.82), (0.11, 0.82), (0.13, 0.9), (0.08, 1.0), (0.03, 1.02)], 16)


def tail(f, p):
    """The other arm of the lever, with rivets for scales, and the weights on it. Returns where these are."""
    path = curve(bowed(TAIL, p["flex"]), 40)
    f.tube("enamel", path, [0.3, 0.25, 0.2, 0.165, 0.13, 0.11], 18, flat=1.15, up=(0, 1, 0))
    n = len(path)
    for i in (5, 10, 15, 20, 25):
        d = unit(path[i + 1] - path[i - 1])
        r = np.interp(i / n, [0, 0.2, 0.4, 0.6, 0.8, 1], [0.3, 0.25, 0.2, 0.165, 0.13, 0.11])
        out = unit(np.cross(d, v(0, 1, 0)) * v(-1, 1, -1))
        out = out if out[2] > 0 else -out
        with f.frame(aim(path[i] + out * (r - 0.03), out, up=(0, 1, 0))):
            f.block("brass", (0.15 + 0.1 * r, 0.24, 0.17), (0, 0, 0.08), 0.02, taper=(0.75, 0.55))
    e = path[-10]
    return aim(e, path[-8] - path[-12], up=(0, 1, 0))


HUNG = aim((2.3, 0, 0.98), (0.45, 0, 0.1), up=(0, 1, 0))  # about how the weights hang on it at rest, for the light


def lever_at(p):
    """The frame of the lever, on the body."""
    return move(0, 0, PIN) @ turn("y", p["open"])


# ---------------------------------------------------------------------------------------------------------------------
# The table and the body
# ---------------------------------------------------------------------------------------------------------------------
def snout(q):
    """The table narrows toward the front, but only from its far side: the edge that cuts stays straight."""
    q = np.array(q, float)
    q[:, 1] = -HALF + (q[:, 1] + HALF) * (1 - 0.42 * np.clip(-q[:, 0] / LONG, 0, 1.05))
    return q


def table(f, p):
    """The lower jaw: oak on an iron frame, the bed knife along its near edge, and beside it the rule that boards are measured by."""
    x0, x1 = -LONG, 0.25
    mid, long = (x0 + x1) / 2, x1 - x0
    outline = [(x1, BED - 0.06), (x0, BED - 0.06), (x0 - 0.06, BED - 0.16), (x0 + 0.02, BED - 0.3), (x0 + 0.7, BED - 0.36), (x0 + 1.6, BED - 0.5),
               (x0 + 2.4, BED - 0.72), (x1, BED - 0.82)]
    for y in (-HALF + 0.06, HALF - 0.06):
        with f.passing(move(0, y, 0) @ UP, lit=(SUNNY if y < 0 else np.eye(4)) @ move(0, y, 0) @ UP):
            f.plate("enamel", outline, 0.12)
            inset = [(x1 - 0.5, BED - 0.24), (x0 + 0.62, BED - 0.2), (x0 + 0.62, BED - 0.24), (x0 + 1.6, BED - 0.38), (x0 + 2.4, BED - 0.58),
                     (x1 - 0.5, BED - 0.66)]
            f.plate("enamel2", inset, 0.02, 0.066 if y < 0 else -0.066)
    f.block("enamel", (0.14, 2 * HALF, 0.22), (x0, 0, BED - 0.16), 0.04)
    f.rivets("brass", [(x0 - 0.07, s * 0.42, BED - 0.16) for s in (-1, 1)], 0.05, (-1, 0, 0))
    f.block("enamel", (long - 0.4, 2 * HALF - 0.1, 0.05), (mid + 0.1, 0, BED - 0.4))
    for i in range(4):
        f.block("oak", (long, 0.265, 0.08), (mid, -0.34 + 0.275 * i, BED - 0.03), 0.015)
    f.block("rule", (long - 0.1, 0.1, 0.09), (mid - 0.03, -HALF + 0.08, BED - 0.025), 0.01)
    with f.passing(move(mid, -HALF, BED - 0.045), lit=SUNNY):
        f.block("ground", (long, 0.05, 0.13), bevel=0.012)
    for i in range(15):
        f.block("hole", (0.022, 0.1 if i % 4 == 0 else 0.055, 0.01),
                (x0 + 0.18 + i * 0.185, -HALF + 0.08 + (0 if i % 4 == 0 else -0.02), BED + 0.022))


BOARDS = (("board", 1.62, 0.94), ("linen", 1.5, 0.9), ("slate", 1.66, 0.96), ("board", 1.54, 0.92), ("madder", 1.6, 0.95), ("linen", 1.48, 0.9))


def trunk(f, p):
    """The bed behind the pin, a shelf under it, and iron ribs round a pile of boards."""
    f.block("enamel", (2.0, 1.26, 0.24), (0.62, 0, BED - 0.13), 0.07)
    f.block("gilt", (1.84, 1.285, 0.045), (0.62, 0, BED - 0.13), 0.01)
    f.block("enamel", (1.9, 1.16, 0.11), (0.6, 0, 0.42), 0.04)
    for k, (mat, l, w) in enumerate(BOARDS):
        out = p["spill"] * (0.95 - 0.16 * k)
        with f.passing(move(0.6 + 0.03 * (-1) ** k - 0.12 * out * (k % 3 - 1), 0.02 * (k % 3 - 1) - out,
                            0.515 + 0.078 * k - 0.07 * k * p["spill"] * (k > 2) * 0.4), turn("z", (6 - 5 * k) * p["spill"]), turn("x", 9 * out),
                       lit=SUNNY @ move(0, 0, 0.6 * k)):
            f.block(mat, (l, w, 0.07), bevel=0.008)
    for s in (-1, 1):
        for i in range(5):
            x = -0.18 + 0.4 * i
            f.tube("enamel", curve([(x, s * 0.6, BED - 0.16), (x, s * 0.76, 0.88), (x, s * 0.76, 0.62), (x, s * 0.56, 0.4)], 16),
                   [0.085, 0.07, 0.07, 0.08], 12, flat=1.2, up=(1, 0, 0))
    # The bearings of the pin
    for s in (-1, 1):
        with f.frame(move(0, s * 0.46, 0) @ UP):
            f.plate("enamel", [(-0.4, BED - 0.1), (0.42, BED - 0.1), (0.3, PIN + 0.02), (0.16, PIN + 0.2), (-0.16, PIN + 0.2), (-0.3, PIN + 0.02)],
                    0.12)


def limb(f, hip, knee, foot, s, front):
    """A cast iron leg bent outward like a lizard's, on a paw of brass."""
    f.ball("enamel", hip, 0.24, 18)
    f.tube("enamel", curve([hip, (hip + knee) / 2 + v(0, 0, 0.09), knee], 16), [0.21, 0.22, 0.17], 16, flat=0.85)
    ankle = foot + v(0.04, 0, 0.2)
    f.tube("enamel", curve([knee, (knee + ankle) / 2 + v(0, s * 0.07, 0.02), ankle], 16), [0.17, 0.15, 0.1], 16)
    f.ball("brass", knee, 0.185, 18)
    f.ball("brass", ankle - v(0, 0, 0.02), (0.15, 0.15, 0.12), 16)
    toe = unit(v(-1.0, s * 0.75, 0) if front else v(-0.8, s * 1.0, 0))
    for a in (-38, 0, 38):
        d = turn("z", a)[:3, :3] @ toe
        f.tube("brass", curve([ankle - v(0, 0, 0.05), foot + d * 0.2 + v(0, 0, 0.16), foot + d * 0.36 + v(0, 0, 0.04)], 10), [0.09, 0.085, 0.05], 10)


# ---------------------------------------------------------------------------------------------------------------------
# What lies on the table
# ---------------------------------------------------------------------------------------------------------------------
def cloth(f, p):
    """Red book cloth, pulled over the table and out over its front edge: a tongue."""
    y, wide = -0.21, 0.56
    x0, z0 = -LONG - 0.1, BED + 0.035
    path = [v(-0.9 + (x0 + 0.9) * t, y, z0 + 0.02 * math.sin(9 * t)) for t in np.linspace(0, 1, 14)]
    a0, a1 = p["loll"]
    q = path[-1]
    for t in np.linspace(0, 1, 18)[1:]:
        # Over the edge with a bend, then down, and out again at the end
        a = math.radians(a0 + (a1 - a0) * t * t + 74 * (1 - min(t / 0.22, 1.0)) ** 2 + 7 * math.sin(4 * t - p["wave"] * TAU))
        q = q + v(-math.sin(a), 0, -math.cos(a)) * max(p["feed"], 0.01) / 17
        path.append(q)
    w = np.interp(np.linspace(0, 1, len(path)), [0, 0.45, 0.9, 1], [wide, wide, wide * 1.06, wide * 1.02])
    f.ribbon("cloth", path, w, 0.045, side=(0, 1, 0))
    for u in (-0.4, 0.4):
        f.ribbon("cloth2", path, w, 0.02, side=(0, 1, 0), u=(u - 0.04, u + 0.04), lift=-0.03)


def scrap(f, p, wide=0.56):
    """What the knife has cut off its tongue."""
    big, x, z, spin, tilt = p["scrap"]
    with f.passing(move(x, 0.5, z), turn("y", spin), turn("x", tilt), scale(max(big, NONE))):
        s = np.linspace(-0.5, 0.5, 9)
        f.ribbon("cloth", [(0.46 * q, 0, 0.07 * math.sin(5 * q)) for q in s], wide, 0.045, side=(0, 1, 0))


def arc(f, p):
    """Where the knife has just been: a crescent in the air, drawn once and gone."""
    size, a, b = p["sweep"]
    t = np.linspace(0, 1, 21)
    q = np.radians(a + (b - a) * t)
    # Thin where it began and widest near the knife
    wide = 0.4 * size * np.sin(np.pi * t**0.55) ** 0.9 + 0.004
    far = 3.62 + 0 * t
    ring = lambda r: np.stack([-np.cos(q) * r, np.sin(q) * r], 1)
    here = move(0, SIDE - 0.1, PIN) @ UP @ scale(1.0 if size > 0.02 else NONE)
    with f.named("sweep"), f.passing(here, lit=SUNNY @ here):
        leaf(f, "swish", ring(far), ring(far - wide), 0.0)
        leaf(f, "ground", ring(far + 0.02), ring(far - 0.45 * wide), 0.012)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def shears(knife, work, **pose):
    p = {**REST, **pose}
    f = Foe()
    body = move(*p["body"]) @ move(0, 0, 0.9) @ turn("x", p["roll"]) @ turn("y", p["pitch"]) @ move(0, 0, -0.9)
    lever = body @ lever_at(p)
    with f.frame(body):
        trunk(f, p)
        with f.shaped(snout):
            table(f, p)
        work(f, p)
        arc(f, p)
    with f.frame(lever):
        skull(f, p)
        with f.named("knife"):
            knife(f, p)
        end = tail(f, p)
    scrap(f, p)
    # The weights, on the tail or on the floor
    x, y, z, lie, roll = p["weight"]
    with f.passing(move(x, y, z) @ turn("z", lie) @ turn("y", 90) @ turn("z", roll) if p["off"] >= 1 else lever @ end,
                   lit=SUNNY @ lever_at(REST) @ HUNG):
        weights(f)
    for s, feet, home in ((-1, p["near"], REST["near"]), (1, p["far"], REST["far"])):
        for k, (h, foot, foot0) in enumerate(zip(HIPS, feet, home)):
            hip0 = v(h[0], s * h[1], h[2])
            hip = at(body, *hip0)
            foot0, foot = v(*foot0), v(*foot)
            knee0 = (hip0 + foot0) / 2 + v(0.1 if k == 0 else -0.05, s * 0.42, 0.62)
            knee, foot = reach(hip0, knee0, foot0, hip, foot)
            limb(f, hip, knee, foot, s, k == 0)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def sway(i, amount, late=0.0, quick=1):
    return amount * math.sin(quick * i / 24 * TAU - late)


def idle(i):
    """It lies in wait: the knife lifts and settles, the weights at the other end nod after it, the tongue stirs, and once it blinks, one eye after
    the other."""
    blink = lambda k: {k: 0.75, k + 1: 0.97, k + 2: 0.7}.get(i, REST["lids"][0])
    return dict(
        open=REST["open"] + sway(i, 3.2), flex=sway(i, 5.0, 1.0), pitch=sway(i, 0.5, 0.5), wave=i / 24,
                loll=(REST["loll"][0] + sway(i, 2.0, 0.8), REST["loll"][1] + sway(i, 8.0, 1.5)),
        lids=(blink(14), blink(16)), look=(REST["look"][0], REST["look"][1] + sway(i, 5.0, 2.2)), slit=REST["slit"] + sway(i, 0.06, 0.5),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from how it lies."""
    return {**START, **play(i, START, poses, **fixed)}


def by(i, *row):
    """What a clip gives frame by frame, because it jumps."""
    return row[min(i, len(row) - 1)]


def feet(which, *moves):
    """The feet of one side, each moved by (x, y, z)."""
    return tuple(tuple(a + b for a, b in zip(q, m)) for q, m in zip(REST[which], moves))


def waved(i, n, turns=1):
    return (START["wave"] + turns * i / n) % 1.0 if 0 < i < n else START["wave"]


def hit(i):
    """The jaw claps shut on nothing, but for the end of its own tongue. It looks at the piece that floats down, and pulls some more from the roll."""
    back = dict(body=(0.32, 0.0, 0.1), pitch=9.0, roll=-3.0, open=2.0, flex=-26.0, lids=(0.0, 0.0), slit=0.05, look=(12.0, 34.0),
                near=feet("near", (0.0, 0, 0.2), (0, 0, 0)), far=feet("far", (0.1, 0, 0.28), (0, 0, 0)),
                feed=0.2, loll=(-10.0, 0.0))
    shut = dict(body=(0.26, 0.0, -0.08), pitch=-3.0, roll=1.0, open=-1.5, flex=22.0, lids=(0.94, 0.94), slit=0.1, feed=0.12, loll=(0.0, 0.0))
    dazed = dict(body=(0.16, 0.0, 0.0), pitch=1.0, open=0.5, flex=-12.0, lids=(0.1, 0.8), slit=0.9, look=(-14.0, 44.0), feed=0.12, loll=(0.0, 0.0))
    peer = dict(body=(0.06, 0.0, 0.0), pitch=0.5, open=9.0, flex=6.0, lids=(0.12, 0.3), slit=0.8, look=(-18.0, 44.0), feed=0.3, loll=(0.0, 20.0))
    more = dict(open=20.0, flex=-4.0, feed=0.86, loll=(0.0, 70.0), lids=(0.3, 0.3))
    piece = by(i, (0, 0, 0, 0, 0), (1.0, -2.9, 1.05, -30, 10), (1.0, -3.1, 0.85, 20, -14), (1.0, -2.95, 0.52, -24, 12), (1.0, -2.85, 0.24, 14, -6),
               (0.95, -2.9, 0.06, 0, 0), (0.6, -2.9, 0.06, 0, 0), (0, 0, 0, 0, 0))
    return act(i, [(0, {}), (1, back), (2, shut), (4, dazed), (5, peer), (6, more), (7, {})], scrap=piece, wave=waved(i, 7))


def strike(i):
    """It gathers itself, opens wide until the weights touch the floor, throws itself forward, and there is one snap."""
    low = dict(body=(0.1, 0.0, -0.14), pitch=-2.0, open=14.0, flex=10.0, lids=(0.42, 0.42), slit=0.15, feed=0.5, look=(4.0, 26.0))
    gape = dict(body=(0.36, 0.0, -0.12), pitch=9.0, open=47.0, flex=-14.0, lids=(0.2, 0.2), slit=0.05, feed=0.12, loll=(0.0, 0.0), look=(8.0, 26.0),
                near=feet("near", (0.25, 0, 0), (0, 0, 0)), far=feet("far", (0.3, 0, 0), (0, 0, 0)))
    leap = dict(body=(-0.4, 0.1, 0.2), pitch=7.0, open=50.0, flex=-20.0, lids=(0.1, 0.1), slit=0.03, feed=0.1, loll=(0.0, 0.0),
                near=feet("near", (-0.7, 0, 0.4), (0, 0, 0)), far=feet("far", (-0.8, 0, 0.45), (0, 0, 0)))
    snap = dict(body=(-0.98, 0.22, -0.08), pitch=-1.0, open=-1.5, flex=-34.0, lids=(0.36, 0.36), slit=0.03, feed=0.1, loll=(0.0, 0.0),
                look=(6.0, 24.0), near=feet("near", (-1.12, 0.28, 0), (-0.35, 0.05, 0.12)), far=feet("far", (-1.2, 0.15, 0), (-0.4, 0.05, 0.16)))
    bite = {**snap, "body": (-0.96, 0.22, -0.18), "pitch": -2.5, "open": -2.0, "flex": 26.0, "lids": (0.55, 0.55),
            "near": feet("near", (-1.12, 0.28, 0), (-0.35, 0.05, 0)), "far": feet("far", (-1.2, 0.15, 0), (-0.4, 0.05, 0))}
    hold = {**bite, "body": (-0.9, 0.2, -0.1), "pitch": 0.0, "open": 0.0, "flex": -9.0, "lids": (0.5, 0.5)}
    back = dict(body=(-0.4, 0.08, 0.0), pitch=2.0, open=13.0, flex=6.0, feed=0.35, loll=(0.0, 10.0), near=feet("near", (-0.4, 0, 0.22), (-0.1, 0, 0)),
                far=feet("far", (-0.45, 0, 0.1), (-0.1, 0, 0)), slit=0.2)
    lick = dict(open=27.0, flex=-3.0, feed=0.95, loll=(-20.0, 80.0))
    return act(i, [(0, {}), (2, low), (5, gape), (6, leap), (7, snap), (8, bite), (9, hold), (11, back), (12, lick), (13, {})],
               sweep=by(i, *[(0, 0, 0)] * 7, (1.0, 0.0, 47.0), (0.45, 2.0, 36.0), (0, 0, 0)), wave=waved(i, 13))


def fall(i):
    """The weights slide off the tail and roll away, so nothing holds the knife up any more. The legs slide apart, the boards slip out, and the knife
    comes down for the last time."""
    aside = 0.3
    start = dict(body=(0.0, 0.0, 0.1), pitch=7.0, open=44.0, flex=-16.0, lids=(0.0, 0.0), slit=0.95, look=(14.0, 34.0), feed=0.6)
    lost = dict(body=(-0.12, 0.0, 0.02), pitch=3.0, open=40.0, flex=12.0, lids=(0.0, 0.0), slit=1.0, look=(6.0, 20.0))
    slip = dict(body=(-0.1, aside * 0.6, -0.26), pitch=-3.0, roll=2.0, open=45.0, flex=-6.0, near=feet("near", (-0.35, -0.2, 0), (-0.06, -0.03, 0)),
                far=feet("far", (-0.45, 0.5, 0), (0.2, 0.5, 0)), lids=(0.1, 0.1), look=(20.0, 26.0), loll=(0.0, 50.0))
    flop = dict(body=(-0.3, aside, -0.37), pitch=-9.0, roll=0.0, open=52.0, flex=10.0, near=feet("near", (-0.65, -0.18, 0), (-0.14, -0.07, 0)),
                far=feet("far", (-0.6, 0.55, 0), (0.3, 0.7, 0)), lids=(0.16, 0.1), look=(24.0, 26.0), feed=0.6, loll=(62.0, 88.0))
    hover = {**flop, "pitch": -7.5, "open": 48.0, "flex": -4.0, "lids": (0.3, 0.2)}
    chop = {**flop, "pitch": -8.5, "open": -1.0, "flex": -26.0, "lids": (0.7, 0.6), "slit": 0.6, "feed": 0.1, "loll": (0.0, 0.0), "look": (4.0, 30.0)}
    jolt = {**chop, "open": 7.0, "flex": 14.0, "lids": (0.6, 0.5), "pitch": -7.0}
    lie = {**chop, "open": 0.0, "flex": -4.0, "lids": (0.72, 0.6), "pitch": -8.0}
    one = {**lie, "flex": 0.0, "lids": (0.98, 0.6)}
    end = {**lie, "flex": 0.0, "lids": (0.98, 0.98), "slit": 0.4}
    p = act(i, [(0, {}), (1, start), (3, lost), (5, slip), (7, flop), (8, hover), (10, chop), (11, jolt), (12, lie), (13, one), (15, end)],
            wave=waved(min(i, 9), 14))
    # The weights: off the end of the tail, down with a hop, and they roll until they are out of breath
    if i > 2:
        way = [(3, (2.3, 0.0, 0.8, 0.0, 0.0)), (4, (2.4, 0.0, 0.42, 8.0, 30.0)), (5, (2.4, 0.0, 0.66, 16.0, 70.0)),
               (6, (2.4, 0.02, 0.4, 24.0, 110.0)), (7, (2.34, 0.03, 0.48, 30.0, 150.0)), (8, (2.28, -0.08, 0.4, 34.0, 185.0)),
               (11, (2.24, -0.16, 0.4, 38.0, 215.0)), (13, (2.24, -0.16, 0.4, 38.0, 208.0)), (15, (2.24, -0.16, 0.4, 38.0, 210.0))]
        p["weight"] = through(way, i)
        p["off"] = 1.0
    p["spill"] = float(np.interp(i, [5, 7, 9, 11], [0, 0.35, 0.85, 1.0]))
    p["scrap"] = by(i, *[(0, 0, 0, 0, 0)] * 10, (1.0, -3.0, 0.62, -20, 12), (1.0, -3.15, 0.34, 16, -10), (1.0, -3.1, 0.1, 4, 0),
                    (1.0, -3.1, 0.07, 0, 0))
    p["sweep"] = by(i, *[(0, 0, 0)] * 9, (0.5, 26.0, 52.0), (0.9, 0.0, 34.0), (0, 0, 0))
    return p


STUFFS = {
    "enamel": stuff((176, 190, 108), (44, 52, 20), 1.0, 0.36),
    "enamel2": stuff((132, 142, 78), (44, 52, 20), 1.0, 0.3),
    "blade": stuff((176, 206, 240), (28, 40, 66), 1.0, 0.3),
    "ground": stuff((250, 253, 255), (50, 64, 90), 0.35, 0.0, 0.9),
    "spine": stuff((132, 158, 204), (28, 40, 66), 1.0, 0.45),
    "swish": stuff((214, 232, 246), (90, 110, 140), 0.7, 0.0, 0.5),
    "iris": stuff((255, 198, 40), (120, 60, 0), 1.0, 0.05, 0.8, True),
    "lid": stuff((222, 176, 72), (80, 46, 8), 1.0, 0.3),
    "rule": stuff((255, 214, 96), (104, 60, 6), 1.0, 0.1, 0.8),
    "cloth": stuff((224, 48, 56), (84, 8, 18), 1.0, 0.3),
    "cloth2": stuff((255, 206, 120), (110, 50, 10), 1.0, 0.0, 0.6),
    "board": stuff((226, 180, 118), (84, 50, 24), 1.0, 0.25, 0.8),
    "linen": stuff((250, 234, 200), (92, 66, 40), 0.8, 0.2, 0.8),
    "slate": stuff((104, 140, 186), (22, 34, 60), 1.0, 0.3, 0.8),
    "madder": stuff((206, 86, 74), (76, 18, 18), 1.0, 0.3, 0.8),
}

FOES = {"shears": dict(make=functools.partial(shears, curved, cloth), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(80, 20, 6),
                       stuffs=STUFFS, **VIEW)}
