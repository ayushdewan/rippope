"""The Lamplighter: a street lantern on a pair of folding steps. The flame is his face, the ventilator his top hat, the steps are his legs, two
jointed gas brackets his arms, and a lamp wick is wound round his neck for a scarf. He carries the oil in one hand and in the other the lighting
pole, and he touches with it whatever is not alight yet.

The steps are rigid: where the hinge is follows from where the feet are, so he crouches by opening them and stands tall by closing them, and the check
ropes between the frames go tight when he strides. Legs, head and tool are parts to be exchanged: `lamp(LEGS, HEAD, TIP, **pose)`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from steam import band, facing, stroke
from still import play

VIEW = dict(yaw=30, raised=8)
SHEET = facing(**VIEW)
FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x to the right as seen, y up, z out
NONE = 1e-5

FRONT, REAR = 4.3, 4.16  # how long the two frames of the steps are, from the hinge to the floor
ROPE, TIE = 2.75, 0.62  # length of a check rope, and how far down the frames it is tied
SHOULDER = (0.0, 0.62, 0.52)  # end of the ladder bar, seen from the hinge
UPPER, FORE = 1.08, 1.08
POLE = 6.35  # from the butt to the torch

# How he stands when nothing happens. Every clip is a set of changes to this.
REST = dict(
    front=(-1.16, 0.0),  # where the feet of the front frame are, and how high
    rear=(1.04, 0.0),
    aside=0.0,  # all of him away from the viewer, where long legs would leave the sheet below
    roll=0.0,  # toward the viewer
    lean=3.0,  # of the post on the hinge, toward the hero
    nod=5.0,  # of the lantern
    look=43.0,  # the lantern turned to the viewer
    tilt=-3.0,  # its head on one side
    hat=(0.0, 0.0),  # how high the ventilator hops, and how far it tips
    lost=(0.0, 0.0, 0.0, 0.0, 0.0),  # 0..1 that the hat has left the head, where it is then, and how it lies
    flame=(1.0, 1.0, 0.16, 0.0),  # how high, how wide, how far the tip leans to the right as seen, one flicker 0..1
    heat=1.0,  # above a half a flame, below it a blue bead, at 0 nothing
    eyes=(1.0, 24.0, -0.6),  # how far open, how angry in degrees, which way they look
    mouth=(0.16, 0.3),  # how far open, and how crooked
    tap=9.0,  # degrees of the lever under the lantern
    ring=0.0,  # how far its two chains swing
    pole=(-2.05, 0.62, 3.75),  # the hand that has the pole
    aim=(84.0, 0.0),  # the pole: 90 upright, 0 at the hero, 180 backward; and toward the viewer
    slide=3.75,  # how far from the butt it is held
    loose=0,  # 1 when nobody holds the pole; then it is here, and points there
    free=(0.0, 0.0, 0.0, 0.0, 0.0),
    torch=(1.0, 0.0),  # the flame at its end: size, and how far it is blown back in degrees
    burst=0.0,  # what flies up where it touches
    can=(1.05, -0.92, 3.5),  # the hand that has the can
    swing=0.0,  # the can, forward
    wave=0.0,  # 0..1, one wave that runs along them
    wick=(74.0, 40.0),  # the ends of the scarf blown back, above and at the tip
    ropes=0.0,  # how far they swing
    snap=0.0,  # 0 the ropes hold, 1 they are torn and hang down
    smoke=0.0,  # how far the two fingers of smoke have come out
)


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else NONE)


def at(m, *q):
    return (m @ v(*q, 1))[:3]


def way(up, near=0.0):
    """The direction to the hero, turned up by `up` and toward the viewer by `near`; an `up` of 180 points back."""
    e, a = math.radians(up), math.radians(near)
    return v(-math.cos(e) * math.cos(a), -math.sin(a), math.sin(e) * math.cos(a))


def bent(a, b, l0, l1, to):
    """The joint between two bars from `a` toward `b` that gives toward `to`, and where the second bar ends."""
    d = b - a
    n = min(max(np.linalg.norm(d), abs(l0 - l1) + 0.1), (l0 + l1) * 0.9995)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    to = np.array(to, float)
    return a + w * k + unit(to - w * w.dot(to)) * math.sqrt(max(l0 * l0 - k * k, 0.0)), a + w * n


def turned(f, mat, a, b, profile, segs=18, side=(0, 1, 0), crease=38.0):
    """A round bar on the lathe from `a` to `b`, held by a `side` that it never points to, or light and shade would jump around it."""
    n = np.linalg.norm(b - a)
    with f.frame(aim(a, b - a, up=side)):
        f.lathe(mat, [(r, t * n) for r, t in profile], segs, crease=crease)


def apex(front, rear):
    """The hinge of the steps, from where the feet of both frames are."""
    a, b = v(front[0], front[1]), v(rear[0], rear[1])
    d = b - a
    n = min(max(np.linalg.norm(d), abs(FRONT - REAR) + 1e-3), (FRONT + REAR) * 0.9999)
    w = d / np.linalg.norm(d)
    k = (FRONT**2 - REAR**2 + n * n) / (2 * n)
    h = math.sqrt(max(FRONT**2 - k * k, 0.0))
    return v(a[0] + w[0] * k - w[1] * h, 0, a[1] + w[1] * k + w[0] * h)


TOP = apex(REST["front"], REST["rear"])
SLOPE = math.degrees(math.atan2(TOP[0] - REST["front"][0], TOP[2]))  # of the front frame at rest; its treads are level then


# ---------------------------------------------------------------------------------------------------------------------
# Legs
# ---------------------------------------------------------------------------------------------------------------------
def rail(f, mat, a, b, wide, deep, bevel=0.03):
    """A squared timber between two points of a frame, its broad side toward the viewer."""
    f.beam(mat, a, b, wide, deep, up=(1, 0, 0), bevel=bevel)


def steps(f, p, hinge, front, rear):
    """A pair of steps: `front` and `rear` are the frames of the two halves, z down along them from the hinge."""
    with f.frame(front):
        side = lambda t: 0.44 + 0.3 * t / FRONT
        for s in (-1, 1):
            rail(f, "pine", (0, s * side(-0.1), -0.1), (0, s * side(FRONT - 0.04), FRONT - 0.04), 0.13, 0.36)
            # Shod with brass, on a rubber foot
            f.block("brass", (0.4, 0.17, 0.26), (0, s * side(FRONT - 0.14), FRONT - 0.17), 0.025)
            f.block("leather", (0.36, 0.2, 0.08), (0, s * side(FRONT), FRONT - 0.03), 0.02)
        for i in range(5):
            t = 0.55 + i * 0.75
            with f.frame(move(-0.07, 0, t), turn("y", -SLOPE)):
                f.block("tread", (0.5, 2 * side(t) + 0.05, 0.1), bevel=0.02)
                f.block("worn", (0.06, 2 * side(t) - 0.16, 0.115), (0.23, 0, 0), 0.015)
            f.rivets("brass", [(-0.03, -side(t) - 0.065, t - 0.05), (0.05, -side(t) - 0.065, t + 0.03)], 0.03, (0, -1, 0))
    with f.frame(rear):
        side = lambda t: 0.38 + 0.24 * t / REAR
        for s in (-1, 1):
            rail(f, "pine", (0, s * side(-0.1), -0.1), (0, s * side(REAR - 0.04), REAR - 0.04), 0.12, 0.25)
            f.block("brass", (0.29, 0.16, 0.22), (0, s * side(REAR - 0.12), REAR - 0.15), 0.02)
            f.block("leather", (0.27, 0.18, 0.08), (0, s * side(REAR), REAR - 0.03), 0.02)
        for t in (1.1, 3.3):
            f.block("tread", (0.1, 2 * side(t), 0.24), (0.04, 0, t), 0.02)
        for s in (-1, 1):
            f.beam("tread", (0.05 + 0.02 * s, -s * side(1.26), 1.26), (0.05 + 0.02 * s, s * side(3.14), 3.14), 0.11, 0.04, up=(1, 0, 0))
    # The hinge: a strap on every rail, and a pin through all of them
    for m, w in ((front, 0.5), (rear, 0.42)):
        with f.frame(m):
            for s in (-1, 1):
                f.beam("brass", (0, s * w, 0.02), (0, s * (w + 0.03), 0.5), 0.05, 0.17, up=(1, 0, 0), bevel=0.015)
    with f.frame(move(*hinge), turn("x", 90)):
        f.lathe("brass", [(0.03, -0.66), (0.14, -0.64), (0.2, -0.57), (0.2, -0.5), (0.09, -0.48), (0.09, 0.48), (0.2, 0.5), (0.2, 0.57), (0.14, 0.64),
                          (0.03, 0.66)], 20)
    f.block("pine", (0.74, 1.24, 0.14), tuple(hinge + v(0, 0, 0.2)), 0.035)
    f.block("brass", (0.78, 1.28, 0.05), tuple(hinge + v(0, 0, 0.12)), 0.015)
    # Check ropes, each in two halves, so that they can tear
    for s in (-1, 1):
        a, b = at(front, 0.05, s * 0.72, FRONT * TIE), at(rear, 0.0, s * 0.62, REAR * TIE)
        d = b - a
        n = np.linalg.norm(d)
        sag = math.sqrt(max(0.375 * n * (ROPE - n), 0.0)) + 0.02
        t = np.linspace(0, 1, 25)
        whole = a + d * t[:, None] + v(0.55 * p["ropes"], 0, -1)[None] * (4 * sag * t * (1 - t))[:, None]
        whole[:, 2] = np.maximum(whole[:, 2], 0.06)
        for half, tie, side in ((whole[:13], a, 1), (whole[12:][::-1], b, -1)):
            # Torn, it hangs from where it is tied, and what is too long for that lies on the floor
            k = np.linspace(0, ROPE / 2, 13)
            hang = np.minimum(k, max(tie[2] - 0.06, 0.0))
            loose = tie + np.stack([(k - hang) * side * 0.8 + 0.06 * np.sin(k * 5), 0.12 * np.sin(k * 4) * s, -hang], 1)
            f.tube("rope", half + (loose - half) * p["snap"], 0.05, 10)
        f.ball("rope", a, 0.09, 12)
        f.ball("rope", b, 0.09, 12)


# ---------------------------------------------------------------------------------------------------------------------
# Fire
# ---------------------------------------------------------------------------------------------------------------------
def leaf(f, mat, right, left, z=0.0):
    """A flat shape on a sheet between two edges with as many points each, from the foot up. Unlike a plate it is the same however it bends."""
    k = len(right)
    pts = np.column_stack([np.vstack([right, left]), np.full(2 * k, z)])
    f.add(mat, pts, [t for i in range(k - 1) for t in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))])


def tongue(high, wide, lean, phase, n=11, fat=0.34):
    """The right and the left edge of a flame, and where its middle is. The tip leans, and a wave runs up through it."""
    t = np.linspace(0, 1, n)
    mid = lean * t**1.8 * high + 0.045 * wide * np.sin(phase * TAU - 4.2 * t) * t * 2
    half = np.where(t < fat, 0.4 + 0.6 * np.sin(np.clip(t / fat, 0, 1) * math.pi / 2) ** 0.8,
                    np.clip(np.cos((t - fat) / (1 - fat) * math.pi / 2), 0, 1) ** 1.25) * wide / 2
    half[-1] = 0.004
    return np.stack([mid + half, t * high], 1), np.stack([mid - half, t * high], 1), lambda u: float(np.interp(u, t, mid))


def fire(f, mats, high, wide, lean, phase, z=0.0, licks=True):
    """A flame on a sheet: tongues of one color inside the other, and two short ones that lick up beside it."""
    middle = None
    for k, (mat, big) in enumerate(zip(mats, (1.0, 0.77, 0.52))):
        if licks:
            for s, h, x in ((-1, 0.6, 0.31), (1, 0.5, 0.33)):
                h *= 1 + 0.16 * math.sin(phase * TAU + s * 1.4)
                a, b, _ = tongue(high * h * big, wide * 0.5 * big, lean * 0.6 + s * 0.22, phase + 0.3 * s, 9, 0.3)
                leaf(f, mat, a + (s * x * wide * big, 0.03 * k), b + (s * x * wide * big, 0.03 * k), z + 0.03 * k)
        a, b, mid = tongue(high * big, wide * big, lean, phase)
        leaf(f, mat, a + (0, 0.04 * k * high), b + (0, 0.04 * k * high), z + 0.03 * k + 0.008)
        middle = middle or mid
    return middle


def eye(f, side, wide, high, angry, dark="hole"):
    """An eye on the sheet: a slit that is long toward the temple, cut off above by a brow that slants."""
    a = math.tan(math.radians(angry)) * side
    x = np.cos(np.linspace(math.pi, 0, 13))
    y = np.sqrt(np.maximum(1 - x * x, 0.0)) * high / 2
    x = x * wide / 2
    leaf(f, dark, np.stack([x, -y], 1), np.stack([x, np.maximum(np.minimum(y, high * 0.2 + a * x) if angry > 0 else y, -y + 0.004)], 1))


def face(f, p, middle, high, wide, z):
    """What the flame thinks: two eyes and a mouth, on the sheet of the flame."""
    open_, angry, look = p["eyes"]
    crooked = p["mouth"][1]
    y = 0.36 * high
    x = middle(0.36) + 0.05 * look
    for s in (-1, 1):
        with f.frame(move(x + s * 0.215 * wide, y + 0.02 * s * crooked, z), turn("z", -s * 4)):
            eye(f, s, 0.27, 0.46 * max(open_, 0.1), angry)
            with f.frame(move(0.05 * look - 0.03, -0.05 * open_, 0.012), shown(open_ > 0.45)):
                f.plate("glow", [(0.05 * math.cos(t), 0.06 * math.sin(t)) for t in np.linspace(0, TAU, 11)[:-1]], 0.01)
    # The mouth is a crescent that opens downward
    gape = p["mouth"][0]
    t = np.linspace(-1, 1, 11)
    top = np.stack([0.21 * t, 0.05 * t * t + crooked * 0.22 * t], 1)
    low = top - np.stack([0 * t, (0.035 + gape * 0.5) * np.sqrt(np.maximum(1 - t * t, 0.0)) + 0.012], 1)
    with f.frame(move(middle(0.14) + 0.03 * look, 0.145 * high, z)):
        leaf(f, "hole", low, top)


def bead(f, p, high):
    """All that is left of a flame that got a fright: a blue bead on the burner, and two eyes."""
    k = 1.3 * high
    leaf(f, "blue", *tongue(0.74 * k, 0.72 * k, 0.0, p["flame"][3], 11, 0.42)[:2], 0.0)
    leaf(f, "blue2", *tongue(0.46 * k, 0.5 * k, 0.0, p["flame"][3], 11, 0.42)[:2], 0.03)
    wide = p["eyes"][0]
    for s in (-1, 1):
        with f.frame(move(s * 0.155 * k, 0.3 * k, 0.06), scale(k, k * max(min(wide, 1.2), 0.1), 1)):
            f.plate("paper", [(0.135 * math.cos(t), 0.155 * math.sin(t)) for t in np.linspace(0, TAU, 17)[:-1]], 0.012)
            f.plate("hole", [(0.055 * math.cos(t) + 0.03 * p["eyes"][2], 0.07 * math.sin(t)) for t in np.linspace(0, TAU, 13)[:-1]], 0.012, 0.014)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
LOW, WIDE, TALL = 0.68, 0.93, 1.78  # half the width of the lantern at the foot and at the eaves, and how high its panes are
EAVES = 0.5  # from the neck to the foot of the panes


def square(half, z):
    return [(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)]


def pane(f, mat, side, inset, off=0.0):
    """One of the four panes: `side` 0 is the front, then round by quarters; a sheet of its own in the slope of the lantern."""
    a, b = LOW - inset, WIDE - inset
    with f.frame(turn("z", 90 * side)):
        lo, hi = -LOW + off, -WIDE + off
        pts = [(lo, -a, inset), (lo, a, inset), (hi, b, TALL - inset), (hi, -b, TALL - inset)]
        t = 0.03
        f.add(mat, [*pts, *[(x + t, y, z) for x, y, z in pts]],
              [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])


def lantern(f, p):
    """A street lantern, its foot at the origin: iron frame, four panes that lean out, and a flame on a brass burner that looks out through
    the front one."""
    # The frog that carries it: four curved arms from the post to the corners
    f.lathe("brass", [(0.05, -0.12), (0.24, -0.12), (0.28, -0.04), (0.2, 0.06), (0.13, 0.16), (0.05, 0.16)], 24)
    for i in range(4):
        with f.frame(turn("z", 45 + 90 * i)):
            r = (LOW + 0.02) * math.sqrt(2)
            f.tube("frame", curve([(0.14, 0, 0.0), (0.5, 0, 0.03), (r * 0.94, 0, 0.2), (r, 0, EAVES)], 16), [0.1, 0.085, 0.075, 0.08], 12)
    # The tap, with a lever across it and a chain at either end: one is pulled for more light and the other for less
    with f.frame(move(-0.2, 0, 0.2) @ FACE, turn("z", p["tap"])):
        f.block("gilt", (1.5, 0.12, 0.09), bevel=0.02)
        f.lathe("brass", [(0.03, -0.2), (0.13, -0.2), (0.15, 0.08), (0.09, 0.13), (0.03, 0.13)], 18)
        for s in (-1, 1):
            with f.frame(move(s * 0.7, 0, 0.02), turn("z", -p["tap"] - p["ring"] * (1 + 0.3 * s))):
                f.rod("gilt", (0, 0, 0), (0, -0.42, 0), 0.032, segs=8)
                with f.frame(move(0, -0.54, 0)):
                    f.ring("gilt", 0.115, 0.04, segs=18, thin=8)
    with f.frame(move(0, 0, EAVES)):
        lit = 2 if p["heat"] > 0.62 else 1 if p["heat"] > 0.4 else 0
        # Seen through the front pane: the two behind the flame from inside, and the near one from outside
        for side, inset, off in ((3, 0.05, 0.03), (2, 0.05, 0.03), (1, 0.05, 0.0)):
            for k, mat in enumerate(("night", "dusk", "lit2" if side == 1 else "lit")):
                with f.frame(shown(k == lit)):
                    pane(f, mat, side, inset, off)
        # The floor of the lantern, with the burner
        f.block("frame", (2 * LOW + 0.2, 2 * LOW + 0.2, 0.13), (0, 0, 0), 0.03)
        f.block("gilt", (2 * LOW + 0.26, 2 * LOW + 0.26, 0.05), (0, 0, -0.01), 0.015)
        with f.frame(move(0, 0, 0.06)):
            f.lathe("brass", [(0.05, 0), (0.24, 0), (0.24, 0.05), (0.12, 0.09), (0.1, 0.2), (0.17, 0.25), (0.17, 0.3), (0.05, 0.31)], 20)
        # The flame stands on the sheet of the front pane
        high, wide, lean, phase = p["flame"]
        burns = p["heat"] > 0.5
        with f.named("flame"), f.frame(move(-0.5, 0, 0.26) @ FACE):
            with f.frame(shown(burns)):
                h, w = 1.34 * high, 1.2 * wide
                middle = fire(f, ("ember", "fire", "glow"), h, w, lean, phase)
                face(f, p, middle, h, w, 0.14)
            with f.frame(shown(0.02 < p["heat"] <= 0.5)):
                bead(f, p, high)
        # Corner posts and glazing bars, gilt on the edge toward the light
        for i in range(4):
            with f.frame(turn("z", 90 * i)):
                f.beam("frame", (-LOW, -LOW, 0), (-WIDE, -WIDE, TALL), 0.15, 0.15, up=(-1, -1, 0), bevel=0.03)
                f.beam("frame", (-WIDE, -WIDE, TALL), (-WIDE, WIDE, TALL), 0.15, 0.17, up=(0, 0, 1), bevel=0.02)
                f.rivets("gilt", [(-LOW - 0.08, -LOW * 0.96, 0.02), (-LOW - 0.08, LOW * 0.96, 0.02)], 0.045, (-1, 0, 0))
        # Two glints on the pane, in the corner, where they do not cross the face
        with f.frame(move(-WIDE + 0.03, 0, 0) @ FACE):
            for x, l in ((0.0, 0.3), (0.12, 0.18)):
                f.plate("glint", [(-0.66 + x, 1.36), (-0.63 + x, 1.36), (-0.63 + x + l * 0.8, 1.36 + l), (-0.66 + x + l * 0.8, 1.36 + l)], 0.01)
        # The hat
        gone, x, y, z, over = p["lost"]
        with f.frame(move(0, 0, TALL)):
            for r0, r1, z0, z1, mat in ((WIDE + 0.2, WIDE + 0.24, 0.06, 0.15, "gilt"), (WIDE + 0.22, WIDE * 0.86, 0.15, 0.27, "frame"),
                                        (WIDE * 0.86, 0.56, 0.27, 0.6, "frame")):
                with f.frame(turn("z", 45)):
                    q = math.sqrt(2)
                    f.lathe(mat, [(0.05, z0), (r0 * q, z0), (r1 * q, z1), (0.05, z1)], 4, smooth=False)
        here = f.at @ move(0, 0, TALL + 0.58)
    return here


def topper(f, p, here):
    """The ventilator: a tall hat with a green band, and holes under the brim for the smoke."""
    hop, tip = p["hat"]
    gone, x, y, z, over = p["lost"]
    m = here @ move(0, 0, hop) @ move(-0.45, 0, 0) @ turn("y", -tip) @ move(0.45, 0, 0)
    if gone > 0:
        # On its way it goes over smoothly from the head to where it falls
        away = move(x, y, z) @ turn("z", 20) @ turn("y", over)
        m = away if gone >= 1 else m
    with f.frame(here):
        f.lathe("hole", [(0.05, 0.0), (0.4, 0.0), (0.4, 0.05), (0.05, 0.05)], 24)
        f.lathe("brass", [(0.38, -0.02), (0.47, -0.02), (0.47, 0.09), (0.38, 0.09)], 28)
    with f.frame(m):
        f.lathe("hat", [(0.3, 0.04), (0.78, 0.09), (0.84, 0.15), (0.78, 0.17), (0.5, 0.13), (0.46, 0.2), (0.455, 0.55), (0.53, 0.98), (0.55, 1.04),
                        (0.5, 1.07), (0.06, 1.08)], 36)
        f.lathe("band", [(0.465, 0.17), (0.485, 0.17), (0.485, 0.41), (0.465, 0.41)], 36)
        f.lathe("gilt", [(0.5, 1.03), (0.58, 1.04), (0.58, 1.1), (0.5, 1.11)], 36)
        for i in range(10):
            with f.frame(turn("z", 36 * i + 8)):
                f.block("hole", (0.02, 0.075, 0.13), (-0.482, 0, 0.29), 0.0)
        f.lathe("gilt", [(0.03, 1.08), (0.1, 1.08), (0.06, 1.14), (0.1, 1.2), (0.09, 1.27), (0.02, 1.31)], 16)


# ---------------------------------------------------------------------------------------------------------------------
# Hands and what they hold
# ---------------------------------------------------------------------------------------------------------------------
def bracket(f, a, elbow, b):
    """An arm: two lengths of gas pipe, with a cock and its key at the elbow."""
    f.ball("brass", a, 0.2, 18)
    turned(f, "brass", a, elbow, [(0.1, 0), (0.13, 0.1), (0.1, 0.18), (0.1, 0.8), (0.14, 0.86), (0.14, 1)], 16)
    turned(f, "brass", elbow, b, [(0.14, 0), (0.14, 0.14), (0.09, 0.2), (0.09, 0.82), (0.13, 0.88), (0.13, 1)], 16)
    with f.frame(move(*elbow), turn("x", 90)):
        f.lathe("brass", [(0.03, -0.2), (0.13, -0.2), (0.19, -0.13), (0.19, 0.13), (0.13, 0.2), (0.03, 0.2)], 20)
        f.lathe("frame", [(0.03, 0.2), (0.07, 0.2), (0.07, 0.3), (0.03, 0.3)], 12)
        f.block("frame", (0.34, 0.09, 0.05), (0, 0, 0.32), 0.02)


def fist(f, hand, along, back):
    """A gloved hand closed round a bar that runs `along`; `back` is the way to the wrist."""
    z = unit(along)
    x = unit(back - z * z.dot(back))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, hand
    with f.frame(m):
        f.ball("glove", (0.1, 0, 0), (0.2, 0.17, 0.22), 18)
        for i in range(4):
            h = 0.16 - 0.105 * i
            f.tube("glove", curve([(0.12, 0.15, h), (-0.06, 0.19, h), (-0.18, 0.06, h), (-0.12, -0.12, h), (0.04, -0.15, h)], 14), 0.062, 10)
        f.tube("glove", curve([(0.16, -0.14, 0.1), (0.02, -0.2, 0.18), (-0.12, -0.16, 0.24)], 10), [0.07, 0.065, 0.05], 10)
        f.rod("lake", (0.24, 0, 0), (0.38, 0, 0), 0.15, 0.18, 16)


def torch(f, p):
    """The end of the lighting pole, at the origin and up along z: a brass guard with air holes, the hook for the tap, and the flame."""
    f.lathe("brass", [(0.05, -0.34), (0.13, -0.34), (0.14, -0.2), (0.11, -0.16), (0.11, -0.1), (0.2, 0.0), (0.21, 0.36), (0.17, 0.4), (0.05, 0.4)],
            22)
    f.lathe("gilt", [(0.2, 0.14), (0.235, 0.14), (0.235, 0.22), (0.2, 0.22)], 22)
    for i in range(8):
        with f.frame(turn("z", 45 * i)):
            f.block("hole", (0.02, 0.07, 0.09), (0.206, 0, 0.07))
            f.block("hole", (0.02, 0.07, 0.09), (0.206, 0, 0.3))
    # The hook opens the tap of a lamp; it points away from him
    f.tube("steel", curve([(0.12, 0, -0.26), (0.34, 0, -0.2), (0.44, 0, 0.0), (0.36, 0, 0.16)], 16), [0.055, 0.055, 0.05, 0.035], 10)


def pole(f, p, hand, d, tip):
    """The lighting pole through the fist at `hand`, pointing along `d`."""
    with f.frame(aim(hand - d * p["slide"], d, up=(0, 1, 0)), turn("z", 90)):
        f.lathe("wand", [(0.05, 0.12), (0.095, 0.12), (0.105, POLE * 0.5), (0.095, POLE - 0.3), (0.05, POLE - 0.3)], 14)
        for z in (0.0, 1.9, 4.1):
            f.lathe("brass", [(0.05, z), (0.12, z), (0.125, z + 0.09), (0.12, z + 0.18), (0.05, z + 0.18)], 14)
        with f.frame(move(0, 0, POLE)):
            tip(f, p)
    # Its flame stays upright, or is blown back when the pole swings
    size, blown = p["torch"]
    end = hand + d * (POLE + 0.3 - p["slide"])
    with f.named("torch"), f.frame(move(*end), SHEET, turn("z", blown), scale(max(size, NONE))):
        fire(f, ("ember", "fire", "glow"), 0.86, 0.5, 0.1, p["flame"][3] + 0.35, z=0.1, licks=False)
    burst(f, p["burst"], end)


def burst(f, size, end):
    """Where the pole touches, it is alight: tongues go up from there and back over the pole, and few go on, for the sheet ends there."""
    with f.named("sparks"), f.frame(move(*end), SHEET):
        for i, (a, long) in enumerate(((168, 0.42), (140, 0.62), (112, 1.05), (88, 1.5), (64, 1.2), (40, 1.55), (14, 1.0), (-22, 1.2), (-60, 0.85),
                                       (-104, 0.62))):
            with f.passing(turn("z", a), scale(max(size, NONE))):
                f.plate(("ember", "fire", "glow")[i % 3], [(0.12, 0.15), (0.45 * long, 0.12), (long, 0.0), (0.45 * long, -0.1), (0.12, -0.15)], 0.02,
                        0.5 + 0.012 * (i % 3))
        for k, (mat, big) in enumerate((("ember", 0.42), ("fire", 0.32), ("glow", 0.2))):
            with f.passing(scale(max(size, NONE))):
                f.plate(mat, [(big * (1 + 0.16 * (-1) ** j) * math.cos(j / 14 * TAU),
                               big * (1 + 0.16 * (-1) ** j) * math.sin(j / 14 * TAU)) for j in range(14)], 0.02, 0.56 + 0.03 * k)


def oil(f, p, hand):
    """The oil can, hanging from the fist by its bail."""
    with f.frame(move(*hand), turn("y", p["swing"]), move(0, 0, -0.1)):
        f.tube("steel", curve([(-0.32, 0, -0.62), (-0.3, 0, -0.25), (0, 0, 0.02), (0.3, 0, -0.25), (0.32, 0, -0.62)], 24), 0.045, 10)
        with f.frame(move(0, 0, -1.36)):
            f.lathe("copper", [(0.06, 0.0), (0.42, 0.0), (0.45, 0.04), (0.44, 0.36), (0.42, 0.44), (0.24, 0.72), (0.15, 0.78), (0.15, 0.88),
                               (0.05, 0.9)], 28)
            f.lathe("brass", [(0.43, 0.05), (0.475, 0.05), (0.475, 0.12), (0.43, 0.12)], 28)
            f.lathe("brass", [(0.43, 0.36), (0.465, 0.36), (0.465, 0.43), (0.43, 0.43)], 28)
            f.lathe("brass", [(0.05, 0.86), (0.18, 0.86), (0.18, 0.95), (0.05, 1.0)], 18)
            f.tube("copper", curve([(0.36, 0, 0.14), (0.62, 0, 0.32), (0.7, 0, 0.7), (0.86, 0, 0.98)], 18), [0.09, 0.075, 0.055, 0.045], 12)


def scarf(f, p, post):
    """A lamp wick, woven with a red edge, once round the neck, its two ends behind him."""
    ring = []
    for a in np.linspace(0, TAU, 33):
        ring.append((0.3 * math.cos(a), 0.34 * math.sin(a), 0.04 * math.sin(2 * a)))
    with f.frame(post, move(0, 0, 0.86)):
        f.tube("wick", ring, 0.15, 14, flat=1.25, up=(0, 0, 1), caps=False)
        f.tube("wick", [(x * 1.12, y * 1.12, z + 0.17) for x, y, z in ring], 0.12, 14, flat=1.1, up=(0, 0, 1), caps=False)
        f.ball("lake", (0.2, -0.38, 0.03), (0.17, 0.15, 0.17), 16)
    base = at(post, 0.3, -0.3, 0.92)
    a0, a1 = p["wick"]
    toward = SHEET[:3, 2]
    # In the light, though the lantern is above it: it is the one light thing between two dark ones
    with f.turning("z", 0.0, lit=move(-12, -12, 12)):
        for k, (long, y, more) in enumerate(((1.55, 0.16, -26.0), (1.7, -0.06, 0.0))):
            q = base + v(0, y, 0)
            path = [q]
            for t in np.linspace(0, 1, 20)[1:]:
                a = math.radians(a0 + more + (a1 - a0) * t + 16 * math.sin(4.6 * t + 1.4 * k + p["wave"] * TAU))
                q = q + v(math.sin(a), -0.12 * math.sin(a), -math.cos(a)) * long / 19
                path.append(q)
            path = np.array(path)
            # It turns its broad side to the viewer, and twists a little on the way
            across = np.cross(np.gradient(path, axis=0), toward + v(0.35, 0, 0.5) * np.sin(np.linspace(0.4, 3.6, 20) + k)[:, None])
            wide = np.interp(np.linspace(0, 1, 20), [0, 0.25, 1], [0.24, 0.4, 0.44])
            f.ribbon("wick", path, wide, 0.05, side=across)
            for u in (-0.36, 0.36):
                f.ribbon("lake", path, wide, 0.07, side=across, u=(u - 0.08, u + 0.08))
            f.ribbon("lake", path, wide, 0.075, side=across, span=(0.88, 0.95))


def finger(f, top, out, k):
    """One of two fingers of smoke out of the ventilator, in the manner of steam.py: open paper, a broken outline that curls in at the tip, and a
    wash on the side away from the light."""
    q = min(max(out * 1.25 - 0.25 * k, 0.0), 1.0)
    grown = 1 - (1 - q) ** 1.6
    high, side = (2.5, 1.85)[k] * grown, (-1, 1)[k]
    t = np.linspace(0, 1, 26)
    y = high * t
    x = side * (0.1 + 0.22 * t) + 0.17 * np.sin(2.6 * y + 1.9 * k - 2.2 * q) * t**0.7
    mid = np.stack([x, y], 1)
    d = np.gradient(mid, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    half = 0.27 * np.interp(t, [0, 0.12, 0.5, 0.82, 1], [0.3, 0.38, 0.66, 1.0, 1.0]) * np.sqrt(np.clip((1 - t) / 0.16, 0,
                                                            1)) * (0.5 + 0.5 * grown) + 0.004
    right, left = mid + n * half[:, None], mid - n * half[:, None]
    m = move(*top) @ SHEET @ scale(1.0 if q > 0.04 else NONE)
    with f.named("steam"), f.passing(m, lit=move(0, 0, 60) @ f.at @ m):
        band(f, "vapour", right, left, 0.0)
        band(f, "vapour2", right, right - n * (half * 0.7 * np.sin(np.pi * t) ** 0.5)[:, None], 0.012)
        # Up the right side, over the tip and round into the smoke; the left side only where it bends
        head, tip, curl = math.atan2(*(left[-4] - right[-1])[::-1]), right[-1], []
        for u in np.linspace(0, 1, 16)[1:]:
            head += 5.2 / 15
            tip = tip + v(math.cos(head), math.sin(head)) * 0.075 * (1.25 - 0.9 * u) * (0.4 + 0.6 * grown)
            curl.append(tip)
        path = np.vstack([right[3:], curl])
        u = np.linspace(0, 1, len(path))
        stroke(f, path, 0.055 * np.minimum(u * 6, 1) * np.minimum((1 - u) * 4, 1) ** 0.8, 0.03)
        for a, b in ((2, 11), (13, 25)):
            u = np.linspace(0, 1, b - a)
            stroke(f, left[a:b], 0.05 * np.sin(np.pi * np.clip(u, 0.03, 0.97)) ** 0.6, 0.03)


# ---------------------------------------------------------------------------------------------------------------------
# All of him
# ---------------------------------------------------------------------------------------------------------------------
def leg(hinge, foot, away):
    """The frame of one half of the steps: z from the hinge to the foot, x away from the other half."""
    d = unit(v(foot[0], 0, foot[1]) - hinge)
    m = np.eye(4)
    m[:3, 2], m[:3, 1] = d, (0, 1, 0)
    m[:3, 0] = np.cross(m[:3, 1], d)
    m[:3, 3] = hinge
    return m


def lamp(legs, head, tip, **pose):
    p = {**REST, **pose}
    f = Foe()
    hinge = apex(p["front"], p["rear"])
    place = move(0, p["aside"], 0) @ turn("x", p["roll"])
    with f.frame(place):
        legs(f, p, hinge, leg(hinge, p["front"], -1), leg(hinge, p["rear"], 1))
        # The post on the hinge, with the ladder bar for shoulders
        post = move(*hinge) @ turn("y", -p["lean"]) @ move(0, 0, 0.24)
        with f.frame(post):
            f.lathe("frame", [(0.05, 0.0), (0.36, 0.0), (0.38, 0.08), (0.25, 0.16), (0.2, 0.3), (0.24, 0.38), (0.24, 0.6), (0.17, 0.68), (0.15, 1.16),
                              (0.05, 1.16)], 26)
            f.lathe("gilt", [(0.2, 0.3), (0.28, 0.32), (0.28, 0.38), (0.2, 0.4)], 26)
            x, y, z = SHOULDER
            f.rod("frame", (x, -y, z), (x, y, z), 0.12, segs=16)
            for s in (-1, 1):
                f.ball("gilt", (x, s * (y + 0.12), z), 0.14, 14)
        neck = post @ move(0, 0, 1.2) @ turn("y", -p["nod"]) @ turn("z", p["look"]) @ turn("x", p["tilt"])
        with f.frame(neck):
            hat = head(f, p)
    scarf(f, p, place @ post)
    # Arms: the far one has the pole, the near one the can, so that nothing comes before his face
    body = place @ post
    x, y, z = SHOULDER
    d = way(*p["aim"])
    for s, hand, give in ((1, v(*p["pole"]), (0.35, 0.8, -0.7)), (-1, v(*p["can"]), (0.6, -0.9, 0.25))):
        a = at(body, x, s * y, z)
        along = d if s > 0 else v(1, 0, 0)
        elbow, end = bent(a, hand, UPPER, FORE + 0.3, give)
        back = unit(elbow - end)
        bracket(f, a, elbow, end + back * 0.3)
        fist(f, end, along, back)
        if s > 0:
            pole(f, p, v(*p["free"][:3]) if p["loose"] else end, way(*p["free"][3:]) if p["loose"] else d, tip)
        else:
            oil(f, p, end)
    topper(f, p, hat)
    top = at(hat, 0, 0, 0.05)
    for k in range(2):
        finger(f, top, p["smoke"], k)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def sway(i, amount, late=0.0, quick=1):
    return amount * math.sin(quick * i / 24 * TAU - late)


def idle(i):
    """The flame leans and looks about, the ends of the scarf stir; once he taps with his foot, for he has a round to do."""
    lift = {8: 0.018, 9: 0.032, 10: 0.0, 11: 0.026, 12: 0.0}.get(i, 0.0)
    x, z = REST["front"]
    return dict(
        front=(x, z + lift), lean=REST["lean"] + 14 * lift,
        flame=(1.0 + sway(i, 0.045, 0.6, 2), 1.0 + sway(i, 0.02, 0, 2), REST["flame"][2] + sway(i, 0.17), i / 24),
        eyes=({16: 0.45, 17: 0.06, 18: 0.5}.get(i, 1.0), REST["eyes"][1], REST["eyes"][2] + sway(i, 0.35, 0.9)),
        tap=REST["tap"] + sway(i, 1.5, 0.5, 2), ring=sway(i, 4.0, 1.4), nod=REST["nod"] + sway(i, 0.5, 0.8), wave=i / 24,
                wick=(REST["wick"][0] + sway(i, 1.5), REST["wick"][1] + sway(i, 3.0, 1.0)),
        swing=sway(i, 2.2, 1.2) + 60 * lift * (1 if i < 10 else -1), torch=(1.0 + sway(i, 0.05, 0.3, 2), sway(i, 4.0, 0.6)),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from how he stands."""
    return {**START, **play(i, START, poses, **fixed)}


def by(i, *row):
    """What a clip gives frame by frame, because it jumps."""
    return row[min(i, len(row) - 1)]


def shift(spec, *add):
    return tuple(a + b for a, b in zip(spec, add + (0.0,) * len(spec)))


def hit(i):
    """The tap is knocked shut: the flame ducks to a blue bead, he rocks on his back legs and the hat hops; then it comes back with a whoomp."""
    fx, rx = START["front"][0], START["rear"][0]
    pole, can = START["pole"], START["can"]
    back = dict(front=(fx - 0.06, 0.4), rear=(rx - 0.36, 0.0), lean=-7.0, nod=-8.0, tilt=5.0, hat=(0.1, -9.0), tap=-30.0, ring=30.0,
                pole=shift(pole, 0.3, 0.05, 0.36), aim=(96.0, 0.0),
                can=shift(can, 0.12, -0.1, 0.35), swing=38.0, wick=(30.0, 6.0), ropes=0.8, torch=(0.7, 40.0))
    over = dict(front=(fx - 0.04, 0.24), rear=(rx - 0.06, 0.0), lean=-4.0, nod=8.0, tilt=-6.0, hat=(0.0, 5.0), tap=-26.0, ring=-26.0,
                pole=shift(pole, 0.22, 0.03, 0.22), aim=(93.0, 0.0),
                can=shift(can, 0.2, 0, 0.1), swing=-8.0, wick=(96.0, 84.0), ropes=-0.5, torch=(0.8, -20.0))
    land = dict(front=(fx, 0.0), lean=9.0, nod=14.0, tilt=-1.0, hat=(0.0, 4.0), tap=-24.0, ring=14.0, swing=-22.0, wick=(84.0, 58.0), ropes=0.4,
                torch=(0.9, -8.0))
    peep = dict(lean=4.0, nod=8.0, hat=(0.0, -2.0), tap=-8.0, ring=-8.0, swing=9.0, wick=(70.0, 30.0), torch=(1.0, 4.0))
    whoomp = dict(lean=1.0, nod=2.0, hat=(0.1, -3.0), tap=16.0, ring=4.0, swing=-3.0, torch=(1.1, 0.0))
    low, wide, tip = by(i, (START["flame"][0], 1.0, START["flame"][2]), (1.0, 1, 0), (0.82, 1, 0), (0.8, 1, 0), (0.9, 1, 0), (0.62, 0.8, -0.1),
                        (1.12, 1.04, 0.3), (START["flame"][0], 1.0, START["flame"][2]))
    return act(i, [(0, {}), (1, back), (2, over), (3, land), (5, peep), (6, whoomp), (7, {})], heat=by(i, 1, 0.3, 0.3, 0.3, 0.3, 0.6, 1, 1),
               flame=(low, wide, tip, START["flame"][3] + i / 7 if i < 7 else START["flame"][3]),
               eyes=by(i, START["eyes"], (1.2, 0, 0.6), (1.15, 0, -0.4), (0.8, 0, -1.0), (1.0, 0, 1.0), (0.9, 6.0, -0.6), (1.1, 26.0, -0.6),
                       START["eyes"]),
               mouth=by(i, START["mouth"], (0.2, 0), (0.2, 0), (0.1, 0), (0.1, 0), (0.06, 0.0), (0.26, 0.2), START["mouth"]),
               wave=(START["wave"] + i / 7) % 1.0)


def strike(i):
    """He swings the pole back over his shoulder, takes one long stride and brings it down: there is one lamp more alight."""
    fx, rx = START["front"][0], START["rear"][0]
    pole, can = START["pole"], START["can"]
    lift = dict(front=(fx, 0.0), lean=-1.0, nod=2.0, pole=(-1.5, 0.75, 4.35), aim=(96.0, 0.0), slide=3.2, swing=6.0, torch=(1.05, 25.0),
                mouth=(0.05, 0.2), eyes=(0.8, 26.0, -0.8))
    cock = dict(front=(fx - 0.75, 0.3), rear=(rx + 0.25, 0.0), lean=-4.0, nod=6.0, tilt=3.0, pole=(-0.45, 1.0, 5.0), aim=(148.0, -4.0), slide=2.0,
                can=shift(can, 0.45, -0.1, 0.0), swing=16.0, wick=(52.0, 12.0),
                torch=(1.0, 35.0), flame=(0.9, 1.06, 0.34, 0.4), eyes=(0.55, 28.0, -0.9), mouth=(0.03, 0.34), look=36.0, hat=(0.0, -3.0), tap=2.0)
    land = dict(front=(fx - 2.0, 0.0), rear=(rx + 0.1, 0.0), aside=0.3, lean=20.0, nod=-4.0, tilt=-5.0, pole=(-3.2, 0.55, 4.0), aim=(-9.0, 0.0),
                slide=2.6, can=(1.05, -1.0, 4.15), swing=-46.0, wick=(100.0, 92.0),
                torch=(1.3, -70.0), flame=(1.1, 0.96, 0.62, 1.1), eyes=(1.1, 26.0, -1.0), mouth=(0.5, 0.1), look=48.0, hat=(0.05, 6.0), tap=22.0,
                ring=26.0)
    press_on = {**land, "front": (fx - 2.1, 0.0), "lean": 24.0, "nod": 2.0, "aim": (-13.0, 0.0), "pole": (-3.15, 0.55, 3.9), "slide": 2.7,
                "swing": -24.0, "wick": (92.0, 70.0), "torch": (1.4, -30.0), "hat": (0.0, -4.0), "ring": -16.0,
                "flame": (1.12, 1.0, 0.3, 1.3)}
    hold = {**press_on, "lean": 20.0, "nod": 4.0, "aim": (-8.0, 0.0), "slide": 2.85, "swing": 24.0, "wick": (74.0, 44.0), "torch": (1.2, -8.0),
            "hat": (0.0, 0.0), "ring": 8.0, "mouth": (0.3, 0.3), "flame": (1.05, 1.0, 0.2, 1.5)}
    back = dict(front=(fx - 0.8, 0.34), rear=(rx + 0.05, 0.0), aside=0.1, lean=4.0, nod=8.0, pole=(-2.1, 0.62, 4.35), aim=(48.0, 0.0), slide=3.3,
                can=shift(can, 0.05, 0, 0.25), swing=20.0, wick=(60.0, 24.0), torch=(1.0, -40.0),
                flame=(1.0, 1.0, 0.0, 1.8), eyes=(0.9, 20.0, -0.6))
    down = dict(front=(fx, 0.0), lean=4.0, nod=7.0, pole=shift(pole, 0, 0, 0.12), aim=(86.0, 0.0), slide=3.7, swing=-9.0, torch=(1.0, 20.0),
                flame=(1.0, 1.0, 0.22, 1.95), wick=(76.0, 46.0))
    end = dict(flame=(*START["flame"][:3], START["flame"][3] + 2))
    return act(i, [(0, {}), (2, lift), (5, cock), (7, land), (8, press_on), (9, hold), (11, back), (12, down), (13, end)],
               burst=by(i, 0, 0, 0, 0, 0, 0, 0, 0.85, 1.05, 0.55, 0.0), wave=(START["wave"] + i / 13) % 1.0)


def fall(i):
    """The check ropes part and the steps slide into the splits. The hat jumps off, the pole goes over, and the flame, down to a bead,
    shuts its eyes."""
    fx, rx = START["front"][0], START["rear"][0]
    pole, can = START["pole"], START["can"]
    stiff = dict(front=(fx - 0.1, 0.0), lean=-7.0, nod=-9.0, tilt=5.0, pole=shift(pole, 0.12, 0, 0.1), aim=(88.0, 0.0), swing=14.0, hat=(0.12, -6.0),
                 ropes=0.3)
    part = dict(front=(fx - 0.9, 0.0), rear=(rx + 0.55, 0.0), lean=2.0, nod=-4.0, tilt=-5.0, pole=(-2.2, 0.62, 3.75), aim=(86.0, 0.0),
                can=shift(can, 0.4, -0.2, 0.55), swing=-14.0, hat=(0.05, 3.0), aside=0.3)
    slide = dict(front=(fx - 2.8, 0.06), rear=(rx + 1.3, 0.04), lean=4.0, nod=-8.0, tilt=4.0, pole=(-2.9, 1.0, 4.2), can=(0.9, -1.35, 3.5),
                 swing=16.0, wick=(140.0, 160.0), hat=(0.45, -8.0), aside=0.9, ring=20.0)
    floor = dict(front=(-5.3, 0.2), rear=(3.0, 0.16), lean=-7.0, nod=4.0, tilt=0.0, pole=(-2.75, 1.35, 1.5), can=(0.75, -0.9, 1.52), swing=0.0,
                 wick=(96.0, 70.0), hat=(0.0, 0.0), aside=1.35, ring=-20.0)
    hop = {**floor, "front": (-5.2, 0.2), "rear": (2.92, 0.16), "lean": 5.0, "nod": 14.0, "pole": (-2.75, 1.35, 1.1), "wick": (60.0, 24.0),
           "ring": 12.0}
    droop = {**floor, "lean": 9.0, "nod": 21.0, "tilt": -5.0, "pole": (-2.75, 1.35, 0.55), "wick": (44.0, 14.0), "ring": -5.0}
    end = {**droop, "lean": 11.0, "nod": 25.0, "tilt": -7.0, "pole": (-2.8, 1.35, 0.4), "wick": (42.0, 12.0), "ring": 0.0}
    poses = [(0, {}), (1, stiff), (2, {**stiff, "lean": -5.0}), (4, part), (6, slide), (8, floor), (9, hop), (10, floor), (12, droop), (14, end),
             (15, end)]
    p = act(i, poses, wave=(START["wave"] + 0.09 * i) % 1.0)
    # The pole stands a moment by itself, then its foot slips and it goes over behind him
    let_go = play(5, START, poses)
    if i > 4:
        x, y, z = let_go["pole"]
        t = float(np.interp(i, [5, 6, 7, 8, 9, 10, 11, 12], [0, 0.07, 0.25, 0.6, 1, 0.965, 1, 1]))
        up = 86.0 * (1 - t)
        foot = v(x + 0.26 + 2.4 * t, y + 1.0 * t, 0.1 + 0.26 * t)
        p.update(loose=1, free=(*(foot + way(up, 0) * START["slide"]), up, 0.0))
    else:
        p.update(free=(*let_go["pole"], 86.0, 0.0))
    p["snap"] = by(i, 0, 0, 0, 0.35, 0.8, 1.0)
    p["flame"] = by(i, START["flame"], (1.08, 0.9, -0.3, 0.2), (1.1, 0.86, -0.4, 0.4), (1.1, 0.84, 0.3, 0.6), (1.12, 0.8, 0.5, 0.8),
                    (1.14, 0.7, 0.0, 1.0), (1.16, 0.6, -0.1, 1.2), (1.12, 0.52, 0.0, 1.4),
                    (1.0, 1, 0, 0), (1.0, 1, 0, 0), (0.92, 1, 0, 0), (0.86, 1, 0, 0), (0.78, 1, 0, 0), (0.62, 1, 0, 0), (0.62, 1, 0, 0),
                    (0.62, 1, 0, 0))
    p["heat"] = by(i, 1, 1, 1, 1, 1, 1, 1, 0.6, 0.3, 0.3, 0.3, 0.3, 0.3, 0.0)
    p["eyes"] = by(i, START["eyes"], (1.25, 0, 0.3), (1.3, 0, 0.5), (1.3, 0, 0.8), (1.25, 0, -0.8), (1.25, 0, 0), (1.2, 0, 0), (1.2, 0, 0),
                   (1.2, 0, 0), (1.1, 0, -0.8), (1.0, 0, 0.8), (0.7, 0, 0.4), (0.3, 0, 0), (0.1, 0, 0))
    p["mouth"] = by(i, START["mouth"], (0.3, 0), (0.36, 0), (0.45, 0), (0.5, 0))
    p["torch"] = by(i, START["torch"], (1, 10), (1, 5), (1, 0), (1, 0), (1, 0), (1, -10), (1, -30), (0.9, -60), (0.5, -80), (0.25, 0), (0.0, 0))
    # The hat jumps when he lands, sails down rocking on the air, and stands on the floor as if it hung on its peg
    q = min(max((i - 8) / 5, 0.0), 1.0)
    if i > 7:
        x0, y0, z0 = HAT_OFF
        p["lost"] = (1.0, x0 + (2.2 - x0) * q, y0 + (-0.5 - y0) * q, z0 + (0.0 - z0) * q * q + 1.5 * math.sin(math.pi * q) * (1 - 0.4 * q),
                     by(i, *[0] * 9, -24, -14, 22, 16, -9, 3, 0))
    p["smoke"] = float(np.interp(i, [10, 15], [0, 1]))
    return p


HAT_OFF = (-1.15, 1.35, 4.9)  # where the hat is when it leaves him

STUFFS = {
    "pine": stuff((255, 224, 160), (92, 54, 20), 0.9, 0.3),
    "tread": stuff((236, 176, 108), (82, 42, 18), 1.0, 0.4),
    "worn": stuff((255, 232, 178), (92, 54, 20), 1.0, 0.1),
    "frame": stuff((92, 100, 136), (20, 20, 36), 1.0, 0.5),
    "hat": stuff((84, 84, 118), (18, 16, 30), 1.0, 0.55),
    "band": stuff((96, 190, 160), (14, 56, 50), 1.0, 0.3),
    "lit": stuff((168, 84, 58), (84, 30, 20), 1.0, 0.0, 0.7, True),
    "lit2": stuff((255, 206, 108), (150, 84, 20), 1.0, 0.0, 0.7, True),
    "dusk": stuff((190, 116, 74), (80, 36, 24), 1.0, 0.3),
    "night": stuff((66, 62, 96), (18, 16, 34), 1.0, 0.45),
    "blue": stuff((92, 160, 255), (20, 40, 120), 1.0, 0.0, 0.8, True),
    "blue2": stuff((190, 226, 255), (30, 60, 140), 1.0, 0.0, 0.7, True),
    "glint": stuff((255, 252, 238), (120, 90, 60), 0.4, 0.0, 0.3),
    "wand": stuff((255, 226, 160), (92, 54, 20), 1.0, 0.25),
    "glove": stuff((255, 240, 212), (84, 56, 44), 0.8, 0.25, 0.8),
    "wick": stuff((255, 240, 206), (96, 66, 44), 0.8, 0.3, 0.8),
    "rope": stuff((236, 196, 134), (92, 54, 24), 1.0, 0.3, 0.8),
}

FOES = {"lamp": dict(make=functools.partial(lamp, steps, lantern, torch), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(200, 8, 6),
                     stuffs=STUFFS, hand=["--glow", 1.2], **VIEW)}
