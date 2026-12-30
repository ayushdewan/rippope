"""The Difference Engine, awake.

It stands broadside, as it does in its room: a brass frame on a mahogany plinth, columns of figure wheels inside, the gear train along the
crown plate, a flywheel with its crank at the end. The columns are its ribs, the train the ridge of its back. The first column has torn itself
out through the crown and is its neck, the levers of the carry stand along it for a mane, and two racks geared to each other are the jaws.

Everything that moves is a joint: `Pose` says how each one stands, `body` builds the creature in that pose. The same solids are made in the same
order whatever the pose, so a stroke can stay with the part it belongs to.
"""

from __future__ import annotations

import contextlib
import functools
import math
from dataclasses import dataclass, field, replace

import numpy as np

from kit import LETTERS, TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v

UPRIGHT = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet's x and y become x and z
# A wheel carries twelve figures, the small ones in the frame eight, but only two different ones by turns: after two steps it shows what it
# showed before.
FIGURES, FEW = 12, 8
PAIRS = ("38", "16", "72", "05", "94", "61", "27", "83", "40", "59", "13", "68", "25", "90", "47", "36")


# ---------------------------------------------------------------------------------------------------------------------
# How it stands
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class Neck:
    """A column that has torn loose. `bend` is the way it points, in degrees at even distances along it: 90 is up, 180 ahead, 270 down."""

    root: tuple = (-0.72, -0.1)
    bend: tuple = (62, 58, 88, 142, 190, 212)
    lean: tuple = (0, 0, 0, 0, 0, 0)  # the same toward the viewer (minus) or away
    wheels: int = 13
    thick: tuple = (0.5, 0.52, 0.48, 0.43, 0.39)
    step: float = 0.37
    reach: float = 1.0  # how far the wheels stand apart on their axle
    size: float = 1.0  # of the head
    nod: float = 0.0  # the head against the last wheel
    roll: float = 0.0
    gape: float = 30.0
    mane: float = 1.0
    start: int = 0
    turned: tuple = ()  # degrees, wheel by wheel
    foot: tuple = ()  # the same for the four that still stand in the frame
    slip: tuple = ()  # how far each wheel is knocked off its axle, (across, along)
    lift: tuple = ()  # degrees, lever by lever
    stray: dict = field(default_factory=dict)  # wheels that have left the column: number -> where they are, as a 4x4 frame
    eye: float = 1.0
    crest: float = 0.0  # teeth the cogs of the head have turned


@dataclass
class Pose:
    necks: list = field(default_factory=lambda: [Neck()])
    ribs: tuple = (0.05, 0.6, 1.15)
    ribs_turned: tuple = ()  # degrees, column by column and wheel by wheel
    train: float = 0.0  # teeth the gear train has turned
    crank: float = 0.0  # degrees
    at: tuple = (0.0, 0.0)  # the body, ahead and up
    pitch: float = 0.0
    feet: tuple = ((-1.55, 0), (-1.25, 0), (1.35, 0), (1.6, 0))  # near fore, far fore, near hind, far hind: along and up
    long: float = 2.9
    rack: float = 0.0  # degrees by which the frame has folded over backward


# ---------------------------------------------------------------------------------------------------------------------
# Stock parts
# ---------------------------------------------------------------------------------------------------------------------
def turned_post(f, mat, a, b, profile, segs=16, crease=38.0):
    a, b = np.array(a, float), np.array(b, float)
    n = np.linalg.norm(b - a)
    with f.frame(aim(a, b - a, (0, 1, 0))):
        f.lathe(mat, [(r, t * n) for r, t in profile], segs, crease=crease)


def figure_wheel(f, r, h, pair, disc, figures=FIGURES):
    """One wheel of a column, about z: a white ring with its figures over a notched disc."""
    lo, mid, hi = -h / 2, h * 0.15, h / 2
    f.lathe("iron", [(0, lo), (r * 0.72, lo), (r * 0.72, lo + h * 0.08)], 20)
    f.lathe("figure", [(r * 0.84, lo + h * 0.05), (r * 0.84, mid)], 28)
    # A notch for every pair of figures
    rim, n = [], figures // 2
    for i in range(n):
        for k in (-0.47, -0.31, -0.155, 0.0, 0.155, 0.31, 0.47, 0.5):
            a = (i + 0.5 + k) / n * TAU
            q = r * (0.92 if k == 0.5 else 1.02)
            rim.append((q * math.cos(a), q * math.sin(a)))
    f.plate(disc, rim, hi - mid, (hi + mid) / 2)
    f.lathe("iron", [(r * 0.5, hi - h * 0.01), (r * 0.5, hi + h * 0.05), (0, hi + h * 0.05)], 16)
    high = (mid - lo) * 0.78
    pts, tris = [], []
    for j in range(figures):
        a = j / figures * TAU
        out, side = v(math.cos(a), math.sin(a), 0), v(-math.sin(a), math.cos(a), 0)
        for q in strokes(pair[j % 2]):
            n = len(pts)
            pts += [out * (r * 0.84 + 0.014) + side * (x - 0.3) * high + v(0, 0, lo + (mid - lo) * 0.16 + y * high) for x, y in q]
            tris += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    with f.named("print"):
        f.add("hole", pts, tris)


@functools.cache
def strokes(ch, weight=0.24):
    """The four corners of every stroke of a figure that is one high."""
    out = []
    for line in LETTERS[ch][0]:
        for a, b in zip(line, line[1:]):
            a, b = v(*a), v(*b)
            d = (b - a) / max(np.linalg.norm(b - a), 1e-9) * weight / 2
            s = v(-d[1], d[0])
            out.append([a - d - s, b + d - s, b + d + s, a - d + s])
    return out


def spike(f, mat, a, b, r, bend=(0, 0, 0), flat=1.0, up=(0, 1, 0), segs=10, r1=0.012):
    a, b = np.array(a, float), np.array(b, float)
    f.tube(mat, curve([a, (a + b) / 2 + np.array(bend), b], 10), [r, r * 0.86, r * 0.55, r1], segs, flat=flat, up=up)


def ellipse(x, y, a, b, n=20):
    return [(x + a * math.cos(t), y + b * math.sin(t)) for t in np.linspace(0, TAU, n + 1)[:-1]]


# ---------------------------------------------------------------------------------------------------------------------
# The neck and the head
# ---------------------------------------------------------------------------------------------------------------------
def spine(n: Neck, top, ground):
    """The frame of every wheel of a neck, and one more for the head: z along the neck, x away from the viewer, y to its outer side. `ground`
    is the frame all this stands in; where the neck would go through the floor it lies down on it instead."""
    at = v(n.root[0], n.root[1], top)
    s = np.linspace(0, 1, len(n.bend))
    out = []
    for i in range(n.wheels + 1):
        q = i / n.wheels
        a, b = math.radians(_smooth(s, n.bend, q)), math.radians(_smooth(s, n.lean, q))
        d = v(math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b))
        h = n.step * n.reach * (0.5 if i == 0 else 1.0)
        # The jaw hangs lower than a wheel
        need = float(np.interp(q, [0, 0.7, 1], [n.thick[0], n.thick[-1], 0.68 * n.size]))
        way = ground[:3, :3] @ d
        rise = need - (ground @ np.append(at, 1))[2]
        if way[2] * h < rise:
            up = min(max(rise / h, -1.0), 0.6)
            flat = way * (1, 1, 0) + (-0.05, 0, 0)
            way = flat / np.linalg.norm(flat) * math.sqrt(1 - up * up) + v(0, 0, up)
            d = ground[:3, :3].T @ way
        at = at + d * h
        back = unit(v(d[2], 0, -d[0]))  # outside of the bend
        x = unit(np.cross(back, d))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(d, x), d, at
        out.append(m)
    return out


def _smooth(s, y, q):
    """Catmull-Rom through even knots."""
    y = np.array(y, float)
    k = min(int(q * (len(y) - 1)), len(y) - 2)
    t = q * (len(y) - 1) - k
    p = [y[max(k - 1, 0)], y[k], y[k + 1], y[min(k + 2, len(y) - 1)]]
    return 0.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t**2 + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t**3)


@contextlib.contextmanager
def at_large(f, m):
    """Outside of every frame but the ground's."""
    back, f.at = f.at, m
    yield f
    f.at = back


def pick(row, i, other=0.0):
    return row[i] if i < len(row) else other


def numbered(f, n: Neck, i, r):
    """What the neck of the Difference Engine is made of: wheel `i` of its column, about z."""
    with f.frame(turn("z", (i * 7) % 30 - 90)), f.turning("z", pick(n.turned, i)):
        figure_wheel(f, r, n.step * 0.97, PAIRS[(i + n.start) % len(PAIRS)], "steel" if (i + n.start) % 3 == 1 else "brass")


def neck(f, n: Neck, top, bone=numbered, sinew=None):
    fr = spine(n, top, f.at)
    for i in range(n.wheels):
        r = float(np.interp(i / (n.wheels - 1), np.linspace(0, 1, len(n.thick)), n.thick))
        across, along = pick(n.slip, i, (0.0, 0.0))
        with f.frame(fr[i]):
            f.rod("iron", (0, 0, -n.step * 0.75), (0, 0, n.step * 0.75), r * 0.42, segs=14)
        with at_large(f, n.stray[i]) if i in n.stray else f.frame(fr[i]):
            with f.frame(move(across, across * 0.6, along)):
                bone(f, n, i, r)
                # The lever of the carry: hinged on the outside of the bend, it stands up when the wheel below has gone round
                if n.mane:
                    k = n.mane * (0.42 + 0.5 * math.sin(math.pi * min(1.0, 0.12 + i / n.wheels))) * r / 0.45
                    with f.frame(move(0, r * 0.86, n.step * 0.2), turn("x", pick(n.lift, i))):
                        with f.frame(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)):
                            f.plate("steel", [(-0.05, 0.09), (0.16, 0.13), (k * 0.62, 0.02), (k, -k * 0.62), (k * 0.52, -0.17), (0.12, -0.13), (-0.05, -0.1)], 0.13)
    if sinew:
        sinew(f, n, fr)
    # The head looks along the neck: its -x is the neck's z, its z the neck's outer side
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = -fr[-1][:3, 2], -fr[-1][:3, 0], fr[-1][:3, 1], fr[-1][:3, 3]
    with f.frame(m, turn("x", n.roll), turn("y", n.nod), move(-0.18 * n.size, 0, 0), scale(n.size)):
        head(f, n.gape, n.eye, n.crest)


def head(f, gape, eye=1.0, teeth=0.0):
    """Two racks for jaws, geared to each other at the hinge. The upper takes a third of the gape, the lower the rest."""

    def wedge(p):
        k = np.interp(p[:, 0], [-2.2, -1.5, -0.5, 0.5], [0.4, 0.6, 1.0, 0.92])
        k = k * (1 - 0.42 * np.clip((p[:, 2] - 0.12) / 0.8, 0, 1)) * (1 - 0.3 * np.clip((-p[:, 2] - 0.1) / 0.5, 0, 1))
        return p * np.stack([np.ones(len(p)), k, np.ones(len(p))], 1)

    with f.frame(turn("y", gape * 0.33)):
        with f.shaped(wedge):
            with f.frame(UPRIGHT):
                # Skull: a crest, a deep brow, a long nose with a hook
                f.plate("brass", [(0.4, 0.0), (0.56, 0.3), (0.92, 0.74), (0.4, 0.8), (0.0, 0.86), (-0.32, 0.76), (-0.64, 0.54), (-1.0, 0.38), (-1.52, 0.35), (-1.82, 0.42), (-2.1, 0.27), (-2.24, -0.04), (-2.2, -0.42), (-2.0, -0.1), (-1.8, 0.0)], 0.84)
                # The ridge of the nose is a rack too
                f.plate("steel", saw([(0.5, 0.74), (0.0, 0.82), (-0.34, 0.72), (-0.66, 0.5), (-1.0, 0.34), (-1.55, 0.31)], 0.13, 0.17), 0.2)
                for s in (-1, 1):
                    f.plate("iron", [(0.3, 0.1), (0.44, 0.34), (0.64, 0.6), (0.24, 0.66), (0.0, 0.4), (0.0, 0.1)], 0.07, s * 0.42)
                    f.plate("steel", [(0.1, 0.0), (0.1, 0.15), (-1.95, 0.13), (-2.08, 0.0)], 0.07, s * 0.44)
                    f.plate("hole", [(-1.0, 0.2), (-1.08, 0.29), (-1.56, 0.27), (-1.6, 0.2)], 0.05, s * 0.44)
                    f.plate("hole", ellipse(-1.92, 0.25, 0.09, 0.05, 12), 0.05, s * 0.44)
                    # The window in which the result shows is its eye: a lit 0
                    f.plate("hole", [(0.04, 0.34), (-0.1, 0.66), (-0.4, 0.62), (-0.88, 0.36), (-0.62, 0.21), (-0.2, 0.2)], 0.07, s * 0.44)
                    f.plate("fire", ellipse(-0.36, 0.4, 0.18 * max(eye, 0.02), 0.17 * max(eye, 0.02)), 0.07, s * 0.48)
                    f.plate("hole", ellipse(-0.38, 0.4, 0.05 * max(eye, 0.02), 0.12 * max(eye, 0.02)), 0.07, s * 0.51)
                    f.plate("steel", [(0.16, 0.7), (0.1, 0.84), (-0.46, 0.74), (-1.06, 0.39), (-0.98, 0.31), (-0.5, 0.55)], 0.2, s * 0.5)
            f.block("maw", (1.9, 0.62, 0.05), (-0.85, 0, -0.02))
            fangs(f, -1, [0.16, 0.2, 0.24, 0.3, 0.42, 0.6, 0.42, 0.34], -0.36, 0.232)
    with f.frame(turn("y", -gape * 0.67)):
        with f.shaped(wedge):
            with f.frame(UPRIGHT):
                f.plate("brass", [(0.3, 0.0), (-1.88, 0.0), (-2.0, 0.12), (-2.04, -0.08), (-1.84, -0.24), (-1.1, -0.24), (-0.6, -0.34), (-0.42, -0.62), (-0.1, -0.44), (0.34, -0.3)], 0.72)
                for s in (-1, 1):
                    f.plate("steel", [(0.1, 0.02), (0.1, -0.13), (-1.86, -0.11), (-1.94, 0.02)], 0.07, s * 0.38)
            f.block("maw", (1.8, 0.56, 0.05), (-0.85, 0, 0.02))
            fangs(f, 1, [0.14, 0.18, 0.22, 0.26, 0.36, 0.48, 0.36], -0.48, 0.232)
        # The wheel of the lower jaw drives the one of the upper
        for s in (-1, 1):
            with f.frame(move(0.0, s * 0.5, 0.0), turn("x", 90)):
                f.gear("steel", 0.45, 0.13, 12, 4, tooth=0.18)
                f.lathe("brass", [(0, -0.16), (0.17, -0.16), (0.17, 0.16), (0, 0.16)], 14)
    with f.frame(turn("y", gape * 0.33)):
        for s in (-1, 1):
            with f.frame(move(0.44, s * 0.5, 0.47), turn("x", 90), turn("z", 16)), f.turning("z", teeth * 45):
                f.gear("brass", 0.27, 0.13, 8, 4, tooth=0.2)


def saw(line, high, pitch):
    """The outline of a rack that follows a line, its teeth on the left as one goes toward -x."""
    p = curve([(x, y, 0) for x, y in line], 200)[:, :2]
    n = round(float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()) / pitch)
    out = []
    for i in range(n * 4 + 1):
        q = p[int(i / (n * 4) * 199)]
        d = p[min(int(i / (n * 4) * 199) + 4, 199)] - p[max(int(i / (n * 4) * 199) - 4, 0)]
        d = d / np.linalg.norm(d)
        out.append(tuple(q + v(d[1], -d[0]) * (high if i % 4 in (1, 2) else 0.03)))
    return out + [tuple(q - v(0, 0.12)) for q in p[::-40]]


def fangs(f, up, sizes, x0, pitch):
    """The teeth of a rack, grown long toward the front."""
    for s in (-1, 1):
        for i, big in enumerate(sizes):
            with f.frame(move(x0 - i * pitch, s * 0.36, 0), UPRIGHT):
                f.plate("paper", [(0.1, -up * 0.04), (-0.1, -up * 0.04), (-0.085, up * big * 0.42), (-0.05, up * big), (-0.01, up * big), (0.085, up * big * 0.42)], 0.12)


# ---------------------------------------------------------------------------------------------------------------------
# The body
# ---------------------------------------------------------------------------------------------------------------------
FLOOR, CROWN, DEEP = 0.0, 1.62, 1.25


def cage(f, p: Pose, works):
    """Plinth, pillars and crown plate; z = 0 is the top of the plinth."""
    long, deep = p.long, DEEP
    f.block("mahogany", (long + 0.14, deep + 0.14, 0.34), (0, 0, -0.27), bevel=0.05)
    f.block("brass", (long, deep, 0.12), (0, 0, -0.05), bevel=0.03)
    lean, sink = math.sin(math.radians(p.rack)), math.cos(math.radians(p.rack))

    def over(q):
        return np.column_stack([q[:, 0] + q[:, 2] * lean, q[:, 1], q[:, 2] * sink])

    with f.shaped(over):
        f.block("brass", (long + 0.06, deep + 0.06, 0.17), (0, 0, CROWN), bevel=0.04)
        for x in (-long / 2 + 0.13, long / 2 - 0.13):
            for y in (deep / 2 - 0.12, -deep / 2 + 0.12):
                turned_post(f, "brass", (x, y, 0), (x, y, CROWN - 0.08), [(0.15, 0), (0.15, 0.05), (0.085, 0.1), (0.08, 0.44), (0.125, 0.5), (0.08, 0.56), (0.085, 0.9), (0.15, 0.95), (0.15, 1)])
                # Finials
                turned_post(f, "brass", (x, y, CROWN + 0.08), (x, y, CROWN + 0.62), [(0.12, 0), (0.06, 0.14), (0.11, 0.34), (0.05, 0.56), (0.0, 1.0)], 12)
        works(f, p)


def columns(f, p: Pose):
    """The works of the Difference Engine: what is left of the first column, the others, and the gear train."""
    wheels = 4
    h = (CROWN - 0.1) / wheels
    for k, n in enumerate(p.necks):
        f.rod("iron", (n.root[0], n.root[1], 0), (n.root[0], n.root[1], CROWN), 0.12, segs=10)
        for i in range(wheels):
            with f.frame(move(n.root[0], n.root[1], h * (i + 0.5)), turn("z", 13 * i - 90)), f.turning("z", pick(n.foot, i)):
                figure_wheel(f, n.thick[0] * 0.86, h * 0.95, PAIRS[(n.start + 11 + i * 3) % len(PAIRS)], "steel" if (n.start + i) % 3 == 2 else "brass")
    for c, x in enumerate(p.ribs):
        f.rod("iron", (x, -0.28, 0), (x, -0.28, CROWN), 0.08, segs=10)
        for i in range(wheels):
            with f.frame(move(x, -0.28, h * (i + 0.5)), turn("z", 11 * i - 90)), f.turning("z", pick(p.ribs_turned, c * wheels + i)):
                figure_wheel(f, 0.27, h * 0.95, PAIRS[(c * 5 + i * 3) % len(PAIRS)], "steel" if (c + i) % 3 == 0 else "brass", FEW)
    # The gear train along the crown, all of one pitch
    f.beam("iron", (-0.15, -DEEP / 2 + 0.16, CROWN + 0.2), (1.82, -DEEP / 2 + 0.16, CROWN + 0.2), 0.1, 0.13, bevel=0.02)
    x = 0.02
    sign = 1
    for t, mat in ((12, "steel"), (16, "brass"), (12, "steel")):
        r = t * 0.031
        x += r * 0.93 if x > 0.03 else 0
        with f.frame(move(x, -DEEP / 2 + 0.02, CROWN + 0.2), turn("x", 90), turn("z", 0 if sign > 0 else 180 / t)), f.turning("z", sign * p.train * 360 / t):
            f.gear(mat, r, 0.13, t, t // 4, tooth=0.062 / r)
        x += r * 0.93
        sign = -sign


def flywheel(f, at, deg):
    """The handle that turns the whole engine."""
    with f.frame(move(*at), turn("x", 90)), f.spinning("z", deg):
        f.ring("mahogany", 0.5, 0.075, segs=36, thin=10)
        for i in range(5):
            a = i / 5 * TAU
            f.beam("brass", (0.08 * math.cos(a), 0.08 * math.sin(a), 0), (0.47 * math.cos(a), 0.47 * math.sin(a), 0), 0.075, 0.075, up=(0, 0, 1))
        f.lathe("brass", [(0, -0.5), (0.1, -0.5), (0.1, -0.12), (0.15, -0.12), (0.15, 0.14), (0, 0.16)], 14)
        f.beam("steel", (-0.2, 0, 0.16), (0.72, 0, 0.16), 0.17, 0.1, up=(0, 0, 1), bevel=0.02, taper=0.8)
        turned_post(f, "mahogany", (0.68, 0, 0.18), (0.68, 0, 0.7), [(0.05, 0), (0.09, 0.14), (0.12, 0.5), (0.09, 0.84), (0.11, 0.94), (0.03, 1.0)], 12, 60)


def leg(f, hip, foot, fore, side):
    """A cast lion's leg; the knee goes where two bones of fixed length put it."""
    hip, foot = v(*hip), v(*foot)
    ankle = foot + v(0.06, 0, 0.2)
    a, b = 0.62, 0.62
    d = ankle - hip
    n = min(np.linalg.norm(d), a + b - 1e-3)
    d = unit(d)
    out = unit(v(-0.75 if fore else 0.75, side * 0.75, 0.4))
    out = unit(out - d * out.dot(d))
    k = (a * a - b * b + n * n) / (2 * n)
    knee = hip + d * k + out * math.sqrt(max(a * a - k * k, 0))
    ankle = hip + d * n
    r = 0.19
    turned_post(f, "iron", hip, knee, [(r * 1.15, 0), (r * 1.35, 0.3), (r * 0.9, 1)], 14)
    f.ball("brass", knee, r * 1.02, 14)
    turned_post(f, "iron", knee, ankle, [(r * 0.92, 0), (r * 1.0, 0.25), (r * 0.6, 0.75), (r * 0.72, 1)], 14)
    f.ball("iron", foot + v(-r * 0.3, 0, r * 0.62), (r * 1.7, r * 1.35, r * 0.95), 16)
    for s in (-1, 0, 1):
        spike(f, "paper", foot + v(-r * 1.4, s * r * 0.85, r * 0.75), foot + v(-r * 3.0, s * r * 1.35, r * 0.05), r * 0.46, (0, 0, r * 0.45), segs=8)


HIP = 0.98


def folded(p: Pose):
    """Where the crown plate has gone."""
    a = math.radians(p.rack)
    return move(math.sin(a) * CROWN, 0, (math.cos(a) - 1) * CROWN)


def stand(p: Pose):
    return move(p.at[0], 0, HIP + p.at[1]) @ turn("y", -p.pitch)


def body(p: Pose, works=columns, bone=numbered, sinew=None) -> Foe:
    f = Foe()
    m = stand(p)
    half = p.long / 2 - 0.22
    for i, (x, y, fore) in enumerate(((-half, -DEEP / 2, 1), (-half, DEEP / 2, 1), (half, -DEEP / 2, 0), (half, DEEP / 2, 0))):
        hip = (m @ v(x, y * 0.95, -0.3, 1))[:3]
        side = -1 if y < 0 else 1
        leg(f, hip, (p.feet[i][0], side * 0.98, p.feet[i][1]), fore, side)
    with f.frame(m):
        cage(f, p, works)
        with f.frame(folded(p)):
            for k, n in enumerate(p.necks):
                # The crown plate where the column went through it
                for i in range(8):
                    with f.frame(move(n.root[0], n.root[1], CROWN + 0.07), turn("z", 45 * i + 10 * k), move(n.thick[0] * 0.95, 0, 0), turn("y", -52 + 16 * (i % 3))):
                        f.plate("brass", [(-0.06, -0.19), (0.3 + 0.12 * (i % 2), 0.0), (-0.06, 0.19)], 0.05)
                neck(f, n, CROWN - 0.05, bone, sinew)
        flywheel(f, (p.long / 2 + 0.02, -DEEP / 2 - 0.12, 0.62), p.crank)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# The Tide Predictor
# ---------------------------------------------------------------------------------------------------------------------
def sheave(f, r, wide, face="enamel"):
    """A grooved pulley about z. With six holes it looks the same after a sixth of a turn."""
    h = wide / 2
    f.lathe("gilt", [(r * 0.74, -h * 0.8), (r * 0.96, -h), (r, -h), (r * 0.9, 0), (r, h), (r * 0.96, h), (r * 0.74, h * 0.8)], 30)
    f.lathe(face, [(0.02, -h * 0.6), (r * 0.8, -h * 0.6), (r * 0.8, h * 0.6), (0.02, h * 0.6)], 26)
    for i in range(6):
        a = i / 6 * TAU
        x, y = math.cos(a) * r * 0.52, math.sin(a) * r * 0.52
        for s in (-1, 1):
            f.plate("hole", ellipse(x, y, r * 0.15, r * 0.15, 12), 0.02, s * (h * 0.6 + 0.008))
    f.lathe("gilt", [(0.02, -h * 1.25), (r * 0.2, -h * 1.25), (r * 0.27, -h * 0.6), (r * 0.27, h * 0.6), (r * 0.2, h * 1.25), (0.02, h * 1.25)], 14)


def link(f, n: Neck, i, r):
    """The neck of the Tide Predictor: pulleys side by side in two rows, every one for a tide of its own."""
    with f.frame(move(0.15 if i % 2 else -0.15, 0, 0), turn("y", 90)), f.turning("z", pick(n.turned, i)):
        sheave(f, r * 1.06, 0.25, "enamel" if i % 3 else "enamel2")


def cord(f, n: Neck, frames_):
    """The cord runs over all of them, up the back of the neck and down its throat."""
    for side in (1, -1):
        way = [m @ v(0, side * (0.5 if k == n.wheels else 0.95) * float(np.interp(k / (n.wheels - 1), np.linspace(0, 1, len(n.thick)), n.thick)), 0, 1) for k, m in enumerate(frames_)]
        f.tube("cord", curve([q[:3] for q in way], 70), 0.05, 8)


# Of the two large pulleys on the crown: where it stands, how often it rises in a turn of the crank, how far, and when.
TIDES = ((0.66, 1, 0.2, 0.0), (1.36, 2, 0.13, 0.9))
HIGH, WIDE = 2.6, 0.37


def curve_of_tides(a):
    """The height of the water, `a` being how far round the drum. It comes back after a sixth of a turn."""
    return 0.27 * math.sin(6 * a) + 0.13 * math.sin(12 * a + 0.9)


def tides(f, p: Pose):
    """Its works: pulleys that go up and down on the crown, each at the pace of its own tide, one cord over all of them, a weight at its end, and in
    the frame the drum on which a pen draws the sum."""
    for n in p.necks:
        f.rod("iron", (n.root[0], n.root[1], 0), (n.root[0], n.root[1], CROWN), 0.12, segs=10)
        for i in range(3):
            with f.frame(move(n.root[0], n.root[1] - 0.12 + 0.24 * (i % 2), 0.3 + 0.5 * i), turn("x", 90)), f.turning("z", pick(n.foot, i)):
                sheave(f, 0.4, 0.22, "enamel" if i % 2 else "enamel2")
    a = math.radians(p.crank)
    up = [HIGH + far * (math.sin(k * a + late) - math.sin(late)) for _, k, far, late in TIDES]
    y = -0.3
    for (x, k, _, _), z in zip(TIDES, up):
        f.block("brass", (0.2, 0.62, 0.12), (x, y, CROWN + 0.13), bevel=0.02)
        for s in (-1, 1):
            f.beam("steel", (x, y + s * 0.2, CROWN - 0.5), (x, y + s * 0.2, z + 0.1), 0.09, 0.05, up=(0, 1, 0))
        with f.frame(move(x, y, z), turn("x", 90)), f.turning("z", k * p.crank / 6 * (1 if k == 1 else -1)):
            sheave(f, WIDE, 0.27, "enamel2" if k == 1 else "enamel")
    # Between them the cord goes under a small one that stays where it is, and behind them it carries the weight
    x0, x1 = TIDES[0][0], TIDES[1][0]
    with f.frame(move((x0 + x1) / 2, y, CROWN + 0.3), turn("x", 90)):
        f.lathe("brass", [(0.02, -0.1), (0.15, -0.1), (0.12, 0), (0.15, 0.1), (0.02, 0.1)], 16)
    r, mid = WIDE * 0.95, (x0 + x1) / 2
    end = 1.5 + 0.5 * (up[0] + up[1] - 2 * HIGH)
    over = lambda x, z: [v(x + r * math.cos(t), y, z + r * math.sin(t)) for t in np.linspace(math.pi, 0, 9)]
    way = [v(x0 - r, y, CROWN + 0.02), *over(x0, up[0]), v(mid - 0.1, y, CROWN + 0.32), v(mid, y, CROWN + 0.17), v(mid + 0.1, y, CROWN + 0.32), *over(x1, up[1]), v(x1 + r, y, end)]
    line = np.vstack([a + (b - a) * np.linspace(0, 1, 5)[:-1, None] for a, b in zip(way, way[1:])] + [way[-1][None]])
    f.tube("cord", line, 0.05, 8)
    with f.frame(move(x1 + r, y, end)):
        f.lathe("brass", [(0.03, 0.06), (0.05, 0.0), (0.15, -0.06), (0.17, -0.34), (0.1, -0.42), (0.02, -0.42)][::-1], 18)
    # The drum. The crown would keep the light from it, and the curve is what one is to see
    bright = move(-6, -8, 3)
    with f.frame(move(0.56, -0.06, 0)):
        for z in (0.1, 1.42):
            f.lathe("brass", [(0.02, z - 0.06), (0.5, z - 0.06), (0.52, z), (0.5, z + 0.06), (0.02, z + 0.06)], 32)
        with f.turning("z", 0, lit=bright):
            f.lathe("paper", [(0.46, 0.12), (0.46, 1.4)], 40)
        t = np.linspace(0, TAU, 121)
        for mat, late, thick in (("wave2", 0.3, 0.02), ("wave", 0.0, 0.04)):
            with f.turning("z", p.crank / 6, lit=bright):
                pts = []
                for q in t:
                    z = curve_of_tides(q + late)
                    steep = (curve_of_tides(q + late + 0.01) - z) / 0.01 / 0.464
                    side = thick / math.hypot(1, steep)
                    for w in (-side, side):
                        b = q - w * steep / 0.464
                        pts.append((0.464 * math.cos(b), 0.464 * math.sin(b), 0.76 + z + w))
                f.add(mat, pts, [c for k in range(120) for c in ((2 * k, 2 * k + 2, 2 * k + 1), (2 * k + 1, 2 * k + 2, 2 * k + 3))])
    # The pen follows the curve where that passes under it
    b = math.radians(-62)
    z = 0.76 + curve_of_tides(b - math.radians(p.crank / 6))
    tip = v(0.56 + 0.49 * math.cos(b), -0.06 + 0.49 * math.sin(b), z)
    f.rod("steel", (1.02, -0.5, 0), (1.02, -0.5, CROWN), 0.045, segs=10)
    f.block("brass", (0.13, 0.13, 0.2), (1.02, -0.5, z), bevel=0.02)
    f.rod("cord", v(1.02, -0.5, z), tip, 0.045, 0.02, segs=10)


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def track(i, keys):
    """Goes smoothly through poses, `keys` being {frame: number or numbers}, and comes to rest where the way turns back."""
    at = sorted(keys)
    val = [np.array(keys[k], float) for k in at]
    if i <= at[0]:
        return val[0]
    if i >= at[-1]:
        return val[-1]
    k = max(j for j in range(len(at) - 1) if at[j] <= i)
    h = at[k + 1] - at[k]
    t = (i - at[k]) / h

    def slope(j):
        if j in (0, len(at) - 1):
            return val[j] * 0
        a, b = (val[j] - val[j - 1]) / (at[j] - at[j - 1]), (val[j + 1] - val[j]) / (at[j + 1] - at[j])
        return np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)

    a, b = val[k], val[k + 1]
    return (2 * t**3 - 3 * t**2 + 1) * a + (t**3 - 2 * t**2 + t) * h * slope(k) + (3 * t**2 - 2 * t**3) * b + (t**3 - t**2) * h * slope(k + 1)


def ease(t):
    return 3 * t**2 - 2 * t**3


def click(x, wide=0.3):
    """Whole steps taken after `x` turns of the counter: each is short, goes a little too far and drops back into its notch."""
    n = math.floor(x)
    t = min((x - n) / wide, 1.0)
    return n + (1.14 * ease(t / 0.65) if t < 0.65 else 1 + 0.14 * (1 - ease((t - 0.65) / 0.35)))


def snap(x, wide=0.3):
    """How far a carry lever stands up after `x` turns: lifted at a stroke, let go more slowly."""
    t = (x - math.floor(x)) / wide
    return 0.0 if t >= 1 else t / 0.25 if t < 0.25 else ((1 - t) / 0.75) ** 1.6


DELAY = 0.056  # of a turn of the counter, from one wheel to the next


def wheels(p: Pose, turns, lift=26.0):
    """Lets the counter run: two ripples of the carry go up every column in one turn of the crank."""
    necks = []
    for k, n in enumerate(p.necks):
        x = [2 * turns - DELAY * j - 0.31 * k for j in range(4 + n.wheels)]
        zero = [-DELAY * j - 0.31 * k for j in range(4 + n.wheels)]
        a = [360 / FIGURES * (click(q) - click(z)) for q, z in zip(x, zero)]
        base = pick_all(n.turned, n.wheels)
        up = pick_all(n.lift, n.wheels)
        necks.append(replace(n, foot=tuple(a[:4]), turned=tuple(q + b for q, b in zip(a[4:], base)), lift=tuple(q + lift * snap(z) for q, z in zip(up, x[4:])), crest=n.crest + 2 * turns))
    ribs = [360 / FEW * (click(2 * turns - DELAY * i - 0.23 * (c + 1)) - click(-DELAY * i - 0.23 * (c + 1))) for c in range(len(p.ribs)) for i in range(4)]
    return replace(p, necks=necks, ribs_turned=tuple(ribs), train=p.train + 4 * turns, crank=p.crank + 360 * turns)


def pick_all(row, n):
    return [pick(row, i) for i in range(n)]


def wave(u, late=0.0):
    return math.sin(TAU * (u - late))


@dataclass
class Way:
    """What one neck does, as changes of `bend`: at rest, wound up to strike, at the end of the lunge, thrown back by a blow, and beaten."""

    neck: Neck
    rest: tuple = (68, 52, 84, 146, 200, 216)
    wind: tuple = (-20, -10, -14, -26, -26, -16)
    lunge: tuple = (6, 22, 30, 20, 0, -12)
    knock: tuple = (-9, -13, -24, -40, -46, -42)
    sag: tuple = (8, 24, 42, 50, 16, -10)  # half way down
    slump: tuple = (52, 122, 150, 106, 0, -36)
    aside: tuple = (0, -2, -7, -9, -4, 0)  # lean when it lies there
    late: float = 0.0  # frames behind the first
    beat: float = 0.0  # part of a loop by which it sways later
    gape: float = 26.0
    loose: dict = field(default_factory=dict)  # wheels that come off in the fall: number -> (frame, where it lands along and toward the viewer)


def bent(w: Way, i, keys):
    """The way of a neck, `keys` being {frame: (name of a change or None, how much of it)}."""
    r = np.array(w.rest, float)
    return track(i, {k: r + (np.array(getattr(w, q)) * s if q else 0) for k, (q, s) in keys.items()})


def swaying(w: Way, u):
    b = w.beat
    return replace(
        w.neck,
        bend=tuple(a + q * wave(u, 0.08 * j + b) for j, (a, q) in enumerate(zip(w.rest, (0.2, 0.5, 0.9, 1.2, 1.4, 1.4)))),
        lean=tuple(a + 0.8 * j / 5 * wave(u, 0.3 + b) for j, a in enumerate(w.neck.lean)),
        nod=w.neck.nod + 1.2 * wave(u, 0.55 + b),
        gape=w.gape + 3.0 * wave(u, 0.35 + b),
    )


def idle(b, i):
    """The frame stands still and the engine runs in it; only the necks breathe. This goes on beside an editor all day."""
    u = i / 24
    return wheels(replace(b.pose, necks=[swaying(w, u) for w in b.ways]), u)


def from_rest(w, i, last, make):
    """A neck that starts and ends as it stands in the first frame of the idle clip. `make` gives its changes for a frame of its own time."""
    s = swaying(w, 0)
    if i in (0, last):
        return s
    q = make(max(i - w.late, 0))
    row = lambda k: np.array(getattr(s, k) or (0,) * w.neck.wheels, float)
    return replace(s, **{k: tuple(row(k) + x) if np.ndim(x) else getattr(s, k) + x for k, x in q.items()})


def strike(b, i):
    last = 13
    if i == last:
        return idle(b, 0)

    def make(w):
        home, r = last - w.late, np.array(w.rest, float)
        return lambda j: dict(
            bend=bent(w, j, {0: (None, 0), 4: ("wind", 0.94), 5: ("wind", 1), 7: ("lunge", 0.94), 8: ("lunge", 1), 10: ("lunge", 0.42), home: (None, 0)}) - r,
            reach=float(track(j, {0: 0, 5: -0.06, 7: 0.11, 8: 0.12, 10: 0, home: 0})),
            nod=float(track(j, {0: 0, 4: -13, 5: -14, 7: -6, 8: 0, 10: 5, home: 0})),
            gape=float(track(j, {0: 0, 4: 16, 6: 44, 7: 24, 8: 4 - w.gape, 9: 6 - w.gape, home: 0})),
            lift=np.full(w.neck.wheels, float(track(j, {0: 0, 4: 30, 5: 32, 7: -16, 9: -8, home: 0}))),
        )

    s = idle(b, 0)
    at = track(i, {0: s.at, 4: (0.3, -0.12), 5: (0.32, -0.14), 7: (-0.36, 0.06), 8: (-0.38, 0.04), 10: (-0.18, 0.0), last: s.at})
    pitch = float(track(i, {0: s.pitch, 5: 6, 7: -4, 8: -4, 10: -1, last: s.pitch}))
    return wheels(replace(b.pose, necks=[from_rest(w, i, last, make(w)) for w in b.ways], at=tuple(at), pitch=pitch), float(track(i, {0: 0, 4: -0.12, 5: -0.1, 8: 0.62, last: 1})))


KNOCK = (0.7, -1.0, 0.5, 0.9, -0.6, 1.0, -0.8, 0.4, -1.0, 0.8, -0.5, 1.0, -0.7, 0.6, -0.9, 0.8)


def hit(b, i):
    last, c = 7, b.recoil

    def one(w):
        r, n = np.array(w.rest, float), w.neck.wheels
        out = [float(track(max(i - w.late, 0) - 0.12 * k, {0: 0, 1: 1, 2: -0.7, 3: 0.45, 4: -0.25, 5: 0.1, 5.4: 0})) * (i != last) for k in range(n)]
        s = from_rest(w, i, last, lambda j: dict(
            bend=bent(w, j, {0: (None, 0), 1: ("knock", 0.7 * c), 2: ("knock", c), 4: ("knock", -0.17 * c), 6: ("knock", 0.03 * c), 7: (None, 0)}) - r,
            reach=float(track(j, {0: 0, 1: 0.09, 2: 0.06, 4: -0.03, 6: 0})),
            nod=float(track(j, {0: 0, 1: -20 * c, 2: -16 * c, 4: 8 * c, 6: -1, 7: 0})),
            roll=float(track(j, {0: 0, 1: 7, 2: 9, 4: -4, 7: 0})),
            gape=float(track(j, {0: 0, 1: 26, 2: 30, 4: -14, 6: 2, 7: 0})),
            turned=np.array([39 * k * o for k, o in zip(KNOCK, out)]),
            lift=np.array([46 * abs(o) for o in out]),
            eye=float(track(j, {0: 0, 1: -0.6, 2: -0.7, 4: 0})),
        ))
        return replace(s, slip=tuple((0.15 * k * abs(o) * (1 if o > 0 else 0.7), 0.0) for k, o in zip(KNOCK, out)))

    s = idle(b, 0)
    at = track(i, {0: s.at, 1: (0.2 * c, -0.05), 2: (0.24 * c, -0.08), 4: (-0.05 * c, 0.02), last: s.at})
    # Everything jumps back a few teeth and is let forward again
    back = float(track(i, {0: 0, 2: -0.1, 5: 0.01, last: 0}))
    p = replace(b.pose, necks=[one(w) for w in b.ways], at=tuple(at), pitch=float(track(i, {0: s.pitch, 1: 6 * c, 2: 7 * c, 4: -1.5 * c, last: s.pitch})),
                rack=float(track(i, {0: 0, 1: 4 * c, 2: 3 * c, 3: -3 * c, 5: c, last: 0})), train=4 * back, crank=360 * back)
    return wheels(p, 0.0)


def fall(b, i):
    """The column loses its order: every wheel runs free at its own pace, the neck goes over forward, the frame folds up behind it."""
    s = idle(b, 0)

    def one(w):
        sw, j, n = swaying(w, 0), max(i - w.late, 0), w.neck.wheels
        slack = float(track(j, {0: 0, 3: 0.25, 8: 0.9, 11: 1}))
        spin = 16 * min(max(j - 1, 0), 11) ** 1.35
        return replace(
            sw,
            bend=tuple(np.array(sw.bend) - w.rest + bent(w, j, {0: (None, 0), 2: ("knock", 0.85 * b.recoil), 4.5: ("sag", 0.4), 8: ("sag", 1), 11: ("slump", 0.98), 12: ("slump", 0.95), 14: ("slump", 1)})),
            reach=sw.reach + float(track(j, {0: 0, 2: 0.06, 6: 0.0, 8: -0.14, 10: -0.27, 12: -0.22})),
            lean=tuple(np.array(sw.lean) + track(j, {0: (0,) * 6, 5: np.array(w.aside) * 0.2, 11: w.aside})),
            nod=sw.nod + float(track(j, {0: 0, 2: -24, 5: -12, 8: -4, 11: 5, 12: -3, 14: 0})),
            roll=float(track(j, {0: 0, 5: 6, 11: -16, 13: -20})),
            gape=sw.gape + float(track(j, {0: 0, 2: 34, 6: 12, 9: 26, 11: -8, 12: 6, 14: 4})),
            turned=tuple(k * spin for k in KNOCK[:n]),
            slip=tuple((0.17 * k * slack, 0.0) for k in KNOCK[:n]),
            lift=tuple(slack * (-22 + 34 * k) for k in KNOCK[:n]),
            eye=float(track(j, {0: 1, 5: 1, 7: 0.4, 8: 0.9, 11: 0.12, 12: 0.0})),
        )

    down = b.down
    p = replace(
        b.pose,
        necks=[one(w) for w in b.ways],
        at=tuple(track(i, {0: s.at, 2: (0.12, 0.04), 5: (0.0, -0.04), 9: (down[0], down[1] * 0.8), 10: down, 11: (down[0], down[1] + 0.05), 12: down})),
        pitch=float(track(i, {0: s.pitch, 2: 4, 6: 1, 10: -4, 12: -2.5})),
        rack=float(track(i, {0: 0, 3: 3, 6: -4, 10: b.folds * 0.8, 12: b.folds, 13: b.folds - 2, 15: b.folds})),
        feet=tuple(tuple(q) for q in track(i, {0: b.pose.feet, 5: b.pose.feet, 10: b.sprawl})),
        crank=float(track(i, {0: 0, 3: 60, 8: -160, 12: -235, 14: -222, 15: -224})),
        train=float(track(i, {0: 0, 4: 3, 10: -6, 15: -7})),
    )
    p = wheels(p, 0.0)
    # Wheels that have come off
    necks = []
    for k, (w, n) in enumerate(zip(b.ways, p.necks)):
        gone, lift = {}, list(n.lift)
        for j, (when, x, y) in w.loose.items():
            if i > when:
                q = fall(replace(b, ways=[replace(z, loose={}) for z in b.ways]), when)
                g = stand(q) @ folded(q)
                m, to = g @ spine(q.necks[k], CROWN - 0.05, g)[j], v(x, y, w.neck.step * 0.5)
                t = (i - when) / (12.5 - when)
                gone[j] = dropped(m, to, t) if b.axle is None else dropped(m @ b.axle, to, t) @ np.linalg.inv(b.axle)
                lift[j] = 38.0  # or its lever would stick in the floor
        necks.append(replace(n, stray=gone, lift=tuple(lift)))
    return replace(p, necks=necks)


def dropped(m, to, t):
    """A wheel on its way from the frame `m` to lie flat at `to`; `t` is 1 when it has come to rest."""
    out = np.eye(4)
    t = min(t, 1.0)
    first = 0.62  # it strikes the floor and jumps once
    a = min(t / first, 1.0)
    high = m[2, 3] + (to[2] - m[2, 3]) * a**2 if t < first else to[2] + 0.34 * (1 - ((t - first) / (1 - first) * 2 - 1) ** 2)
    out[:3, 3] = (*(m[:2, 3] + (to[:2] - m[:2, 3]) * t), high)
    # Turned about one axis until its own points up
    z = m[:3, 2]
    axis = np.cross(z, (0, 0, 1.0))
    deg = math.degrees(math.atan2(np.linalg.norm(axis), z[2]))
    e = 1 - (1 - t) ** 1.5
    out[:3, :3] = turn(axis if np.linalg.norm(axis) > 1e-6 else (0, 1, 0), deg * e)[:3, :3] @ m[:3, :3]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The two of them
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class Beast:
    ways: list
    pose: Pose = field(default_factory=Pose)
    folds: float = 27.0
    down: tuple = (-0.6, -0.52)
    recoil: float = 1.0  # how far a blow throws it
    sprawl: tuple = ((-2.3, 0), (-2.1, 0), (1.3, 0), (1.5, 0))
    axle: np.ndarray | None = None  # how a wheel of the neck lies in its frame, if it does not turn about z: that side is up when it has come off


ENGINE = Beast([Way(Neck(), loose={5: (6, 0.15, -1.95), 9: (7, -0.55, -1.65)})])


# Every column has torn itself out: one reaches over the rest, one goes low in front, one looks on from behind.
HYDRA = Beast(
    [
        Way(Neck(root=(0.0, 0.05), wheels=12, thick=(0.46, 0.47, 0.43, 0.38), size=0.86, start=3), rest=(100, 96, 112, 150, 190, 200), loose={6: (6, 0.75, -2.0), 9: (7, -0.4, -1.75)}),
        Way(Neck(root=(-1.15, -0.1), wheels=9, thick=(0.4, 0.4, 0.37, 0.34), step=0.33, size=0.74, start=8), rest=(98, 122, 162, 196, 200, 190), beat=0.3, late=1, aside=(0, 10, 20, 18, 10, 6), loose={5: (8, 0.98, -1.75)}),
        Way(Neck(root=(1.15, 0.1), wheels=16, thick=(0.42, 0.44, 0.4, 0.35), step=0.35, size=0.78, start=5), rest=(82, 84, 90, 106, 160, 196), beat=0.62, late=2, aside=(0, -20, -48, -56, -40, -20), slump=(30, 60, 90, 110, 50, 10)),
    ],
    Pose(ribs=(), long=3.3, feet=((-1.75, 0), (-1.45, 0), (1.55, 0), (1.8, 0))),
    recoil=0.55,
    sprawl=((-2.5, 0), (-2.3, 0), (1.5, 0), (1.7, 0)),
)


TIDE = replace(ENGINE, axle=turn("y", 90))


def clips(b):
    return {k: (lambda i, fn=fn: dict(p=fn(b, i))) for k, fn in dict(idle=idle, hit=hit, strike=strike, fall=fall).items()}


VIEW = dict(yaw=30, raised=9)
FOES = {
    "engine": dict(make=body, clips=clips(ENGINE), room=(106, 0, 10), **VIEW),
    "hydra": dict(make=body, clips=clips(HYDRA), room=(76, 20, 10), boss=True, **VIEW),
    "engine_tide": dict(make=functools.partial(body, works=tides, bone=link, sinew=cord), clips=clips(TIDE), room=(106, 0, 10), **VIEW, stuffs={
        "brass": stuff((112, 188, 164), (12, 52, 48), 1.0, 0.45),
        "gilt": stuff((246, 184, 74), (96, 50, 8), 1.0, 0.4),
        "enamel": stuff((250, 236, 204), (84, 60, 44), 0.9, 0.25),
        "enamel2": stuff((60, 92, 158), (12, 20, 60), 1.0, 0.4),
        "cord": stuff((226, 62, 58), (86, 10, 18), 1.0, 0.1, 0.8),
        "wave": stuff((34, 84, 160), (10, 24, 70), 1.0, 0.0, 0.0),
        "wave2": stuff((150, 178, 206), (60, 80, 120), 1.0, 0.0, 0.0)}),
}
