"""The Cabinet Minister: a chest on a chest whose drawers are pulled out by different lengths, so that from the side they make the profile of a stern
man: forehead, brow, nose, lips and chin. The keyhole is his eye, the carrying handle his ear, and rolls of documents in red tape are his wig.

`cabinet(CROWN, FILLING, **pose)`: `wig` is what lies on top and hangs down behind, `cards` what fills the drawers. A set of drawers is a table
like ROWS; whatever its rows look like, a pose says only how far each of them is out.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import UPRIGHT, spike
from clock import disc
from kit import TAU, Foe, about, aim, curve, move, scale, stuff, turn, unit, v
from still import play

VIEW = dict(yaw=20, raised=8)
NONE = 1e-4

FRONT, BACK, HALF = -0.8, 0.9, 0.78  # of the upper chest: its front and back, and half its width
NECK, TOP = 1.44, 4.2  # where the upper chest stands on the lower one, and where its cornice begins
LONG = 1.5  # a drawer from front to back


# The drawers from the top down. Height; how far out at the upper and at the lower edge; swell of the front; half its width; wood; labels and knobs
ROWS = (
    ("forehead", 0.41, 0.12, 0.34, 0.07, 0.74, "satin", 2),
    ("brow", 0.24, 0.62, 0.76, 0.06, 0.74, "walnut", 0),
    ("eye", 0.24, 0.32, 0.34, 0.0, 0.74, "satin", 2),
    ("bridge", 0.32, 0.48, 0.98, 0.03, 0.62, "satin", 1),
    ("nose", 0.38, 1.16, 1.22, 0.11, 0.62, "rose", 1),
    ("philtrum", 0.18, 0.46, 0.50, 0.0, 0.74, "satin", 2),
    ("upper", 0.20, 0.64, 0.76, 0.03, 0.7, "padauk", None),
    ("lower", 0.20, 0.70, 0.58, 0.04, 0.7, "padauk", None),
    ("under", 0.10, 0.40, 0.46, 0.0, 0.74, "satin", None),
    ("chin", 0.42, 0.74, 0.92, 0.12, 0.74, "satin", 2),
)
MOUTH = 0.05  # the rail between the lips
NAMES = [r[0] for r in ROWS]


def rows():
    """Every drawer with the height of its upper edge."""
    z = TOP - 0.03
    for r in ROWS:
        if r[0] == "lower":
            z -= MOUTH
        yield z, r
        z -= r[1]


def out(**more):
    """How much further each drawer is out than at rest."""
    return tuple(float(more.get(n, more.get("all", 0.0))) for n in NAMES)


SHUT = tuple(-(r[2] + r[3]) / 2 for r in ROWS)  # what closes a drawer

REST = dict(
    slide=(0.0, 0.0, 0.0),  # of the whole cabinet across the floor, and up
    twist=0.0,
    pitch=0.0,  # toward the hero about the front feet, or back about the hind ones
    head=(0.0, 0.0),  # the upper chest: slid toward the hero, and tipped
    drawers=out(),
    lid=0.34,  # 0 open, 1 shut
    look=(0.0, 0.0),  # of the keyhole
    frown=0.0,  # degrees that the moulding over the eye slants further
    ear=0.0,  # degrees that the handle has swung
    wig=(0.0, 0.0, 0.0),  # the rolls: how high they hop, how far they lag behind, and how far they have rolled
    strewn=0.0,  # 0..1 of the way from his head to where they end in the fall
    sash=0.0,
    through=0.0,  # 1: the nose has gone out through the back
    burst=(0.0, 0.0),  # frames since cards flew out of the nose, and since they flew out of everything
)


def rocked(deg, slide=(0, 0, 0), twist=0.0):
    pivot = (-1.0 if deg > 0 else 0.95, 0, 0.0)
    return move(*slide) @ turn("z", twist) @ about(pivot, "y", -deg)


# ---------------------------------------------------------------------------------------------------------------------
# Drawers
# ---------------------------------------------------------------------------------------------------------------------
def front(row, z):
    """The outline of a moulded front, x and z, with the front of the chest at 0."""
    _, h, e0, e1, swell, *_ = row
    t = np.linspace(0, 1, 11)
    x = -(e0 + (e1 - e0) * t + swell * np.sin(np.pi * t))
    face = [(a, z - 0.012 - (h - 0.024) * b) for a, b in zip(x, t)]
    inner = -min(e0, e1) + 0.09
    return face + [(inner, z - h + 0.012), (inner, z - 0.012)]


def label(f, m, wide, high):
    """A brass frame with a card in it."""
    with f.frame(m):
        for s in (-1, 1):
            f.block("gilt", (wide, 0.035, 0.05), (0, s * high / 2, 0.0), 0.01)
            f.block("gilt", (0.035, high, 0.05), (s * wide / 2, 0, 0.0), 0.01)
        f.block("paper", (wide, high, 0.02))
        for k, w in ((0.18, 0.7), (-0.2, 0.45)):
            f.block("ink", (wide * w, 0.026, 0.02), (-wide * (0.8 - w) / 2, k * high, 0.008))


def knob(f, m, r=0.06):
    with f.frame(m):
        f.lathe("gilt", [(r * 0.6, 0.0), (r * 0.5, 0.05), (r, 0.08), (r * 1.05, 0.11), (r * 0.6, 0.15), (0.0, 0.155)], 16)


def drawer(f, row, z, far, filling):
    """One drawer, `far` out from its place at rest. Beyond its own length it runs on a second pair of slides."""
    name, h, e0, e1, swell, half, wood, marks = row
    base = min(e0, e1)
    rest = base + far
    with f.frame(move(FRONT - far, 0, 0)):
        with f.frame(UPRIGHT):
            f.plate(wood, front(row, z), 2 * half)
        # Its box: sides with dovetails, a bottom, a back
        x0, x1 = -base + 0.08, -base + 0.08 + LONG
        low, high = z - h + 0.015, z - 0.03
        for s in (-1, 1):
            f.block("deal", (x1 - x0, 0.05, high - low), ((x0 + x1) / 2, s * (half - 0.03), (low + high) / 2))
        for k in range(2):
            y = -(half - 0.002)
            a = low + (high - low) * (0.28 + 0.44 * k)
            q = 0.16 * (high - low)
            with f.frame(UPRIGHT):
                f.plate(wood, [(x0, a - q), (x0 + 0.09, a - q * 0.55), (x0 + 0.09, a + q * 0.55), (x0, a + q)], 0.012, -y)
        f.block("deal", (x1 - x0, 2 * half - 0.14, 0.03), ((x0 + x1) / 2, 0, low + 0.015))
        f.block("deal", (0.05, 2 * half - 0.12, high - low), (x1 - 0.025, 0, (low + high) / 2))
        filling(f, name, x0, x1, half, low, high)
        # On the front, square to it where they sit
        lean = math.degrees(math.atan2(e1 - e0, h))
        mid = v(-(e0 + e1) / 2 - swell, 0, z - h / 2)
        face = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
        spots = {None: (), 0: (-0.3, 0.3) if half > 0.5 else (0.0,), 1: (0.0,), 2: (-0.36, 0.36)}[marks]
        for y in spots:
            m = move(*mid) @ move(0, y, 0) @ face @ turn("x", lean)
            if marks and h > 0.24:
                tall = h > 0.4
                label(f, m @ move(0, 0.07 if tall else 0.0, 0.01), 0.42 if marks == 2 else 0.36, 0.17 if tall else 0.13)
                knob(f, m @ move(0, -0.1 if tall else -0.1, 0.0), 0.05 if tall else 0.04)
            else:
                knob(f, m, 0.045)
    # The second slides, drawn out after the first
    more = min(max(rest - LONG + 0.25, 0.0), LONG - 0.1)
    with f.frame(move(FRONT - more, 0, 0)):
        for s in (-1, 1):
            f.block("steel", (LONG, 0.03, 0.1), (LONG / 2, s * (half + 0.004), z - h * 0.55))


def cards(f, name, x0, x1, half, low, high):
    """An index: cards on edge, some with a colored tab."""
    n = 9 if name in ("nose", "bridge") else 4
    for i in range(n):
        x = x0 + 0.1 + (0.12 if n == 9 else 0.13) * i
        up = 0.05 + 0.03 * ((i * 7) % 3)
        with f.frame(move(x, 0, 0), turn("y", 8)):
            f.block("card" if i % 3 else "paper", (0.03, 2 * half - 0.2, high - low + up), (0, 0, (high + low + up) / 2))
            f.block(("lake", "baize", "blue")[i % 3], (0.034, 0.16, 0.07), (0, (-0.5 + 0.25 * (i % 4)) * half, high + up + 0.03))


# ---------------------------------------------------------------------------------------------------------------------
# The upper chest
# ---------------------------------------------------------------------------------------------------------------------
def eye(f, p):
    """The keyhole in its brass, on the cheek of the chest; the lid is the cover that swings over a good keyhole."""
    a, b = 0.32, 0.2
    t = np.linspace(0, TAU, 28, endpoint=False)
    almond = lambda k: [(a * k * math.cos(q), b * k * math.sin(q) * (1 - 0.25 * abs(math.cos(q)) ** 3)) for q in t]
    with f.frame(move(FRONT + 0.46, -HALF - 0.03, TOP - 0.92), UPRIGHT):
        f.plate("gilt", almond(1.3), 0.06)
        f.plate("white", almond(1.0), 0.03, 0.04)
        x, y = p["look"]
        with f.frame(move(-0.08 + x, y - 0.005, 0.06)):
            f.lathe("iris", [(0.0, -0.005), (0.15, -0.005), (0.15, 0.008), (0.0, 0.01)], 24)
            f.plate("ink", [*[(0.066 * math.cos(q), 0.035 + 0.066 * math.sin(q)) for q in np.linspace(-0.9, math.pi + 0.9, 12)], (-0.066, -0.11),
                            (0.066, -0.11)], 0.012, 0.016)
        # The upper lid comes down as far as `lid`, slanting to the nose
        cut = b * (1 - 2 * p["lid"])
        s = np.linspace(-1, 1, 15)
        arch = [(1.08 * a * q, 1.12 * b * math.sqrt(max(1 - q * q, 0)) * (1 - 0.25 * abs(q) ** 3)) for q in s]
        edge = [(1.08 * a * q, min(cut + 0.10 * a * q, 1.12 * b * math.sqrt(max(1 - q * q, 0)) * (1 - 0.25 * abs(q) ** 3) - 0.004)) for q in s]
        low = lambda q: -1.12 * b * math.sqrt(max(1 - q * q, 0)) * (1 - 0.25 * abs(q) ** 3)
        edge = [(x, max(y, low(q))) for (x, y), q in zip(edge, s)]
        k = len(s)
        pts = np.array([(*q, z) for z in (0.07, 0.115) for q in (*arch, *edge)])
        tri = [t for i in range(k - 1) for t in ((i, i + k, i + 1), (i + 1, i + k, i + k + 1), (2 * k + i, 2 * k + i + 1, 3 * k + i),
                                                 (2 * k + i + 1, 3 * k + i + 1, 3 * k + i),
                                                 (k + i, 3 * k + i, k + i + 1), (k + i + 1, 3 * k + i, 3 * k + i + 1))]
        f.add("brass", pts, tri)
        # A moulding for an eyebrow
        with f.frame(move(-0.03, 0.34, 0.0), turn("z", 13 + p["frown"])):
            f.plate("walnut", [(-0.44, -0.08), (0.42, -0.04), (0.48, 0.04), (0.12, 0.1), (-0.44, 0.08)], 0.17, 0.05)


def ear(f, p):
    """The handle by which two men used to carry it."""
    with f.frame(move(0.4, -HALF - 0.02, 3.12), UPRIGHT):
        f.plate("gilt", [(x * 0.2, y * 0.3 - 0.06) for x, y in disc(1.0, 20)], 0.04)
        for s in (-1, 1):
            f.ball("gilt", (s * 0.15, 0.1, 0.06), 0.065, 14)
        with f.frame(move(0, 0.1, 0.07), turn("x", -p["ear"])):
            f.tube("brass", curve([(-0.15, 0, 0), (-0.24, -0.14, 0.03), (-0.2, -0.36, 0.04), (0, -0.44, 0.04), (0.2, -0.36, 0.04),
                                   (0.24, -0.14, 0.03), (0.15, 0, 0)], 30), 0.045, 12)


def held_off(row, z, far, on):
    """How far a drawer can be out before its front stands on the floor. `on` is the frame of the chest."""
    way = -on[2, 0]
    if way > -0.05:
        return far
    most = min((on @ v(FRONT, 0, h, 1))[2] - 0.03 for h in (z, z - row[1])) / -way
    return min(far, max(most, 0.12) - max(row[2], row[3]) - row[4])


def upper_chest(f, p, on, filling):
    high = TOP - NECK
    f.block("satin", (BACK - FRONT, 2 * HALF, high), ((FRONT + BACK) / 2, 0, (TOP + NECK) / 2), 0.02)
    # The cheek: a frame around a panel
    y = -HALF
    x0, x1, z0, z1 = FRONT, BACK, NECK, TOP
    f.block("panel", (x1 - x0 - 0.3, 0.03, high - 0.4), ((x0 + x1) / 2, y - 0.004, (z0 + z1) / 2 - 0.02))
    for s in (-1, 1):
        f.block("satin", (0.17, 0.09, high), ((x0 + x1) / 2 + s * (x1 - x0 - 0.17) / 2, y - 0.01, (z0 + z1) / 2), 0.02)
    f.block("satin", (x1 - x0, 0.09, 0.17), ((x0 + x1) / 2, y - 0.01, z1 - 0.085), 0.02)
    f.block("satin", (x1 - x0, 0.09, 0.24), ((x0 + x1) / 2, y - 0.01, z0 + 0.12), 0.02)
    # Stringing let into the cheek, that age has made into wrinkles
    with f.frame(move(0, y - 0.024, 0), UPRIGHT):
        for way in ([(-0.6, 2.86), (-0.36, 2.77), (-0.1, 2.85)], [(-0.62, 2.62), (-0.44, 2.42), (-0.4, 2.14), (-0.5, 1.9)],
                    [(-0.56, 2.74), (-0.36, 2.67), (-0.18, 2.71)], [(-0.22, 2.42), (-0.12, 2.12), (-0.2, 1.84)]):
            f.tube("inlay", [(a, b, 0) for a, b in curve(way, 16)], [0.012, 0.03, 0.03, 0.012], 8, flat=0.5, up=(0, 0, 1))
    for (z, row), far in zip(rows(), p["drawers"]):
        drawer(f, row, z, held_off(row, z, far, on), filling)
    f.block("void", (0.06, 1.2, 0.1), (FRONT, 0, 2.27))
    eye(f, p)
    ear(f, p)
    # Splinters around the hole in the back, there when the nose has gone through
    z = [z - r[1] / 2 for z, r in rows() if r[0] == "nose"][0]
    for i, (y, h, long, lean) in enumerate(((-0.6, 0.05, 0.42, -24), (-0.3, 0.24, 0.3, 10), (0.1, 0.25, 0.44, -8), (0.45, 0.24, 0.32, 16),
                                            (-0.45, -0.24, 0.36, 8), (0.2, -0.24, 0.3, -14))):
        with f.frame(move(BACK - 0.05, y, z + h), scale(1.0 if p["through"] > 0.5 else NONE), turn("x", lean)):
            f.plate("panel", [(0, -0.12), (long, 0.0), (0, 0.12)], 0.04)
    # Cornice
    for k, (grow, z, h, mat) in enumerate(((0.04, TOP + 0.03, 0.07, "gilt"), (0.1, TOP + 0.1, 0.1, "walnut"), (0.2, TOP + 0.19, 0.09, "walnut"))):
        f.block(mat, (BACK - FRONT + 2 * grow, 2 * HALF + 2 * grow, h), ((FRONT + BACK) / 2, 0, z), 0.02)
    for i in range(9):
        f.block("satin", (0.1, 0.05, 0.08), (FRONT + 0.05 + 0.2 * i, -HALF - 0.12, TOP + 0.1))


# The wig: where every roll lies on the head, how thick, and where it ends in the fall
CURLS = (((-0.62, 4.72), 0.27), ((-0.08, 4.72), 0.27), ((0.46, 4.72), 0.27), ((0.98, 4.62), 0.26), ((-0.35, 5.06), 0.2), ((0.19, 5.06), 0.2),
         ((1.2, 4.16), 0.24), ((1.18, 3.7), 0.22), ((1.15, 3.28), 0.2))


def curl(f, r, wide):
    """A document rolled up, with tape around it. It lies along y."""
    with f.frame(turn("x", 90)):
        f.lathe("roll", [(0.0, -wide / 2), (r * 0.93, -wide / 2), (r, -wide / 2 + 0.03), (r, wide / 2 - 0.03), (r * 0.93, wide / 2), (0.0, wide / 2)],
                28)
        for z in (-0.4, 0.4):
            f.lathe("tape", [(r - 0.01, z - 0.05), (r + 0.018, z - 0.05), (r + 0.018, z + 0.05), (r - 0.01, z + 0.05)], 28)
        a = np.linspace(0, 2.4 * TAU, 44)
        q = r * (0.12 + 0.72 * a / a[-1])
        f.tube("ink", np.stack([np.cos(a) * q, np.sin(a) * q, np.full(44, wide / 2 + 0.004)], 1), 0.016, 6, up=(0, 0, 1))


ENDS = (((-2.6, -0.2, 0.27), 400), ((-2.75, 0.6, 2.35), 200), ((-2.2, 0.6, 2.35), 160), ((-1.0, -0.35, 0.27), -300), ((-2.48, 0.6, 2.8), 240),
        ((-3.05, -0.05, 0.2), 520),
        ((0.6, 0.5, 2.3), 60), ((0.8, -0.5, 0.22), -200), ((1.3, -0.1, 0.2), -330))


def wig(f, p, on):
    """`on` is the frame of the upper chest."""
    hop, lag, spin = p["wig"]
    t = p["strewn"]
    for i, (((x, z), r), (end, rolled)) in enumerate(zip(CURLS, ENDS)):
        back = i > 5
        k = (1.0 + 0.35 * ((i * 5) % 3)) * (0.35 if back else 1.0)
        m = on @ move(x + lag * k, 0, z + hop * k)
        if t > 0:
            q = min(max(t * 1.25 - 0.04 * i, 0.0), 1.0)
            here = m[:3, 3] * (1 - q) + np.array(end) * q + v(0, 0, 1.1 * math.sin(math.pi * q))
            here[0] = max(here[0], (r - 3.48 + 0.34 * (here[1] + 0.76)) / 0.94)  # as far to the left as the sheet goes
            m = move(*here) @ turn("y", -rolled * q)
        with f.passing(m, turn("y", spin * k)):
            curl(f, r, 1.52 - 0.1 * (i in (4, 5)))


# ---------------------------------------------------------------------------------------------------------------------
# The lower chest and its feet
# ---------------------------------------------------------------------------------------------------------------------
def lion_foot(f, x, y):
    with f.frame(move(x, y, 0)):
        f.tube("gilt", curve([(0.1, 0, 0.56), (0.02, 0, 0.42), (0.08, 0, 0.26), (0.0, 0, 0.14)], 14), [0.2, 0.19, 0.13, 0.14], 18)
        f.ball("gilt", (-0.06, 0, 0.13), (0.25, 0.2, 0.13), 20)
        for s in (-1, 0, 1):
            f.ball("gilt", (-0.25, s * 0.12, 0.09), (0.12, 0.075, 0.09), 12)
            spike(f, "steel", (-0.32, s * 0.13, 0.09), (-0.44, s * 0.15, 0.01), 0.035, (-0.03, 0, 0.02), segs=8)


def lower_chest(f, p):
    x0, x1, half, z0, z1 = -0.84, 1.02, 0.9, 0.44, NECK - 0.06
    f.block("suit", (x1 - x0, 2 * half, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), 0.03)
    f.block("suit", (x1 - x0 + 0.12, 2 * half + 0.12, 0.09), ((x0 + x1) / 2, 0, z1 + 0.02), 0.02)
    f.block("gilt", (x1 - x0 + 0.05, 2 * half + 0.05, 0.05), ((x0 + x1) / 2, 0, z1 - 0.05), 0.01)
    f.block("suit", (x1 - x0 + 0.1, 2 * half + 0.1, 0.12), ((x0 + x1) / 2, 0, z0 + 0.04), 0.02)
    y = -half
    f.block("suit2", (x1 - x0 - 0.3, 0.05, z1 - z0 - 0.34), ((x0 + x1) / 2, y - 0.005, (z0 + z1) / 2))
    for k in range(2):  # two deep drawers that are always shut
        z = z0 + 0.3 + 0.37 * k
        f.block("suit2", (0.06, 2 * half - 0.16, 0.33), (x0 - 0.02, 0, z), 0.02)
        for s in (-1, 1):
            with f.frame(move(x0 - 0.05, s * 0.45, z), turn("y", -90)):
                f.lathe("gilt", [(0.07, 0), (0.06, 0.03), (0.0, 0.04)], 12)
                f.tube("brass", curve([(0, -0.13, 0.05), (-0.1, -0.1, 0.07), (-0.13, 0, 0.07), (-0.1, 0.1, 0.07), (0, 0.13, 0.05)], 14), 0.025, 8)
    # Sash and star of an order
    with f.frame(move(0, y - 0.05, 0), UPRIGHT):
        f.plate("blue", [(0.72, z1 + 0.02), (1.05, z1 + 0.02), (-0.42, z0 - 0.02), (-0.75, z0 - 0.02)], 0.05)
        for k in (0.1, 0.84):
            q = lambda t, a: (1.05 - 0.33 * t + (-0.42 - 1.05) * a, z1 + 0.02 + (z0 - z1 - 0.04) * a)
            f.plate("gilt", [q(k, 0), q(k + 0.07, 0), q(k + 0.07, 1), q(k, 1)], 0.02, 0.03)
        with f.frame(move(-0.36, 0.72, 0.06), turn("z", p["sash"])):
            f.plate("gilt", [((0.27 if i % 2 else 0.13) * math.cos(i / 16 * TAU),
                              (0.27 if i % 2 else 0.13) * math.sin(i / 16 * TAU)) for i in range(16)], 0.05)
            f.lathe("tape", [(0.0, 0.0), (0.1, 0.0), (0.1, 0.045), (0.0, 0.05)], 18)
    for x in (-0.66, 0.82):
        for s in (-1, 1):
            lion_foot(f, x, s * 0.72)


# ---------------------------------------------------------------------------------------------------------------------
# Cards in the air
# ---------------------------------------------------------------------------------------------------------------------
def flying(f, p):
    """Cards out of the nose, which are gone when the strike is over, and cards out of every drawer, which stay on the floor."""
    a, b = p["burst"]
    rng = np.random.default_rng(5)
    for i in range(24):
        u = rng.uniform(-1, 1, 6)
        first = i < 10
        if first:
            t = max(a, 0.0)
            start, fly, g = v(-1.3 - 0.21 * i, 0.3 * u[0], 2.95), v(0.05 + 0.09 * u[1], -0.05 + 0.07 * u[2], 0.27 + 0.13 * u[3]), 0.062
            land = (fly[2] + math.sqrt(fly[2] ** 2 + 2 * g * (start[2] - 0.05))) / g
            q = min(t / land, 1.0)
            at = start + fly * q * land - v(0, 0, g * (q * land) ** 2 / 2)
            size = 0.0 if t <= 0 else 1.0 if t < 5 else 1 - (t - 5) / 2.0
        else:
            # Half of them come to lie on the floor before him, half on his back
            t = max(b - 0.12 * (i - 10), 0.0)
            k = i - 10
            start = v(-1.2 - 0.6 * abs(u[0]), 0.6 * u[1], 1.9 + 1.8 * abs(u[4]))
            end = v(-2.9 + 0.62 * k, -0.42 - 0.28 * abs(u[2]), 0.04 + 0.01 * k) if k < 7 else v(-0.95 + 0.27 * (k - 7), 0.55 + 0.35 * u[2],
                                                                                                2.07 + 0.01 * k)
            q = min(t / (8.5 + 1.5 * u[3]), 1.0)
            at = start + (end - start) * q + v(0, 0, 4 * (1.5 + 0.5 * u[5]) * q * (1 - q))
            size = 1.0 if t > 0 else 0.0
        free = 1 - q ** 5
        m = move(*at) @ turn("z", 90 * u[0] + 130 * q * u[5]) @ turn("x", 75 * math.sin(6 * q + 3 * u[1]) * free) @ turn("y",
                80 * math.sin(5 * q + 2 * u[2]) * free)
        if size <= 0.02:  # out of sight inside him, where it does not count for the size of the picture
            m, size = move(0, 0, 2), NONE
        with f.passing(m, scale(size)):
            f.block("leaf" if i % 3 else "leaf2", (0.42, 0.29, 0.02))
            f.block(("lake", "baize", "blue")[i % 3], (0.14, 0.08, 0.022), (0.09, 0.18, 0))


def cabinet(crown, filling, **change):
    p = {**REST, **change}
    f = Foe()
    base = rocked(p["pitch"], p["slide"], p["twist"])
    slid, tip = p["head"]
    on = base @ move(-slid, 0, 0) @ about((FRONT if tip > 0 else BACK, 0, NECK), "y", -tip)
    with f.frame(base):
        lower_chest(f, p)
    with f.frame(on):
        upper_chest(f, p, on, filling)
    crown(f, p, on)
    flying(f, p)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def bump(i, a, b):
    """Up and down again between frames `a` and `b`."""
    return math.sin(math.pi * min(max((i - a) / (b - a), 0.0), 1.0)) ** 2


def idle(i):
    """He mutters: lips and chin slide a finger's breadth, stop, and he blinks. Nose and brow breathe."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.9)
    word = bump(i, 0.5, 5.5) + 0.7 * bump(i, 5.0, 9.0) + bump(i, 9.0, 14.0)
    return dict(
        drawers=out(lower=0.17 * word, upper=-0.08 * word, chin=0.1 * word, under=0.07 * word, nose=0.025 * s, bridge=0.02 * s, brow=0.03 * late,
                    forehead=0.012 * late),
        lid=0.34 + 0.64 * bump(i, 16.0, 20.0), ear=2.5 * late,
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def with_(base, **more):
    """A set of drawers with some of them set anew."""
    return tuple(float(more.get(n, b)) for n, b in zip(NAMES, base))


def hit(i):
    """Every drawer slams shut and there is no expression left. Then he puts his face on again, from the chin up."""
    shut = dict(pitch=-5.0, head=(-0.04, -1.2), drawers=SHUT, lid=0.0, look=(0.08, 0.0), frown=-13.0, ear=46.0, wig=(0.09, 0.09, 0.0))
    blank = dict(pitch=2.0, head=(0.0, 0.0), drawers=SHUT, lid=0.0, look=(0.08, 0.0), frown=-13.0, ear=-8.0, wig=(0.0, 0.02, 0.0))
    jaw = dict(pitch=0.5, drawers=with_(SHUT, chin=0.06, under=0.0, lower=0.05, upper=-0.3), lid=0.05, look=(0.05, 0.0), frown=-10.0, ear=18.0,
               wig=(0.02, -0.02, 0.0))
    nose = dict(pitch=0.0, drawers=out(nose=0.12, bridge=0.05, brow=-0.4, forehead=-0.12, eye=-0.2, chin=0.0), lid=0.5, frown=2.0, ear=-6.0)
    return act(i, [(0, {}), (1, shut), (3, blank), (4, jaw), (6, nose), (7, {})])


def strike(i):
    """He draws himself in and rears; then he comes down on his front feet and the nose shoots out to full length, with all that is filed in it."""
    draw_in = dict(pitch=-4.0, slide=(-0.12, 0.0, 0.0), head=(-0.03, -1.0), drawers=out(nose=-0.7, bridge=-0.3, brow=0.06, upper=-0.22, lower=-0.2,
                                                                                        chin=-0.18, under=-0.1, forehead=0.05),
                   lid=0.5, frown=6.0, ear=-10.0, wig=(0.0, -0.05, 0.0))
    rear = dict(pitch=-9.0, slide=(-0.36, 0.0, 0.0), head=(-0.05, -1.5), drawers=out(nose=-1.0, bridge=-0.42, brow=0.12, upper=-0.3, lower=-0.28,
                                                                                     chin=-0.26, under=-0.15, forehead=0.08),
                   lid=0.62, frown=10.0, ear=-16.0, wig=(0.0, 0.05, 0.0))
    shot = dict(pitch=3.0, head=(0.08, 1.5), drawers=out(nose=1.2, bridge=0.52, brow=0.12, upper=0.02, lower=0.2, chin=0.16, under=0.05), lid=0.08,
                look=(-0.03, 0.0), frown=16.0, ear=52.0, wig=(0.05, 0.1, 0.0))
    ring = dict(pitch=1.5, head=(0.05, 1.0), drawers=out(nose=1.1, bridge=0.5, brow=0.05, upper=0.0, lower=0.12, chin=0.1, under=0.03), lid=0.14,
                look=(-0.03, 0.0), frown=13.0, ear=10.0, wig=(0.0, -0.05, 0.0))
    still = {**ring, "pitch": 2.0, "drawers": out(nose=1.18, bridge=0.52, brow=0.08, lower=0.05, chin=0.05), "ear": 20.0, "wig": (0.0, 0.0, 0.0)}
    home = dict(pitch=-1.5, drawers=out(nose=0.2, bridge=0.06, chin=-0.03), lid=0.7, frown=3.0, ear=-8.0)
    return act(i, [(0, {}), (2, draw_in), (5, rear), (7, shot), (8, ring), (9, still), (12, home), (13, {})],
               burst=(max(i - 6.0, 0.0) if i < 13 else 0.0, 0.0))


def fall(i):
    """All the drawers run out at once, that is more than his feet can hold, and he falls on his face, as cabinets do. The nose goes out behind."""
    jolt = dict(pitch=-5.0, head=(-0.04, -1.0), drawers=out(all=-0.2, nose=-0.5, bridge=-0.2), lid=0.0, look=(0.06, 0.0), frown=-10.0, ear=30.0,
                wig=(0.06, 0.08, 0.0))
    spill = dict(pitch=-2.0, drawers=out(all=0.66, nose=0.95, bridge=0.8, forehead=0.85), lid=0.0, look=(-0.03, -0.05), frown=-14.0, ear=-10.0,
                 wig=(0.04, -0.05, 0.0))
    teeter = dict(pitch=9.0, slide=(0.1, 0.0, 0.0), drawers=out(all=0.72, nose=1.0, bridge=0.86, forehead=0.9), lid=0.0, look=(-0.04, -0.07),
                  frown=-16.0, ear=6.0, wig=(0.0, -0.1, 0.0))
    going = dict(pitch=44.0, slide=(1.6, 0.35, 0.05), twist=-6.0, drawers=out(all=0.6, nose=0.7, bridge=0.7), lid=0.0, look=(-0.05, -0.02),
                 frown=-16.0, ear=30.0)
    flat = dict(pitch=90.0, slide=(2.5, 0.75, 0.14), twist=-10.0, drawers=with_(SHUT, nose=-2.6), lid=0.0, look=(0.0, 0.0), frown=-12.0, ear=64.0,
                sash=-24.0)
    hop = {**flat, "pitch": 85.0, "slide": (2.5, 0.75, 0.2), "drawers": with_(SHUT, nose=-2.75), "lid": 0.6, "ear": 20.0, "sash": 16.0}
    down = {**flat, "lid": 0.8, "ear": 30.0, "sash": -8.0}
    end = {**flat, "lid": 1.0, "ear": 0.0, "frown": 0.0, "sash": 0.0}
    return act(i, [(0, {}), (1, jolt), (3, spill), (5, teeter), (7, going), (9, flat), (10, hop), (12, down), (14, end), (15, end)],
               strewn=min(max((i - 5.5) / 7, 0.0), 1.0), through=1.0 if i >= 9 else 0.0, burst=(0.0, max(i - 2.0, 0.0)))


STUFFS = dict(
    walnut=stuff((150, 80, 62), (50, 20, 18), 1.0, 0.5),
    panel=stuff((255, 214, 142), (100, 60, 24), 1.0, 0.35),
    suit=stuff((96, 78, 104), (26, 16, 32), 1.0, 0.5),
    suit2=stuff((128, 104, 134), (34, 22, 42), 1.0, 0.45),
    satin=stuff((242, 188, 104), (90, 50, 16), 1.0, 0.4),
    rose=stuff((244, 142, 104), (96, 34, 22), 1.0, 0.35),
    padauk=stuff((214, 92, 70), (80, 22, 16), 1.0, 0.35),
    deal=stuff((255, 226, 160), (100, 64, 28), 1.0, 0.22, 0.9),
    roll=stuff((255, 246, 226), (70, 54, 56), 0.6, 0.25),
    tape=stuff((216, 40, 52), (78, 8, 18), 1.0, 0.2, 0.8),
    blue=stuff((74, 116, 204), (14, 26, 66), 1.0, 0.35),
    baize=stuff((70, 158, 112), (10, 48, 34), 1.0, 0.3),
    inlay=stuff((168, 92, 58), (90, 40, 20), 1.0, 0.0, 0.4),
    leaf=stuff((255, 232, 176), (104, 68, 20), 0.95, 0.0, 0.8, True),
    leaf2=stuff((255, 248, 230), (78, 60, 52), 0.6, 0.0, 0.8, True),
    white=stuff((255, 252, 238), (60, 48, 56), 0.5, 0.0, 0.9, True),
    iris=stuff((236, 150, 50), (90, 40, 6), 1.0, 0.0, 0.8, True),
    void=stuff((44, 30, 40), (18, 12, 18), 1.0, 0.3, 0.6),
)

CLIPS = dict(idle=idle, hit=hit, strike=strike, fall=fall)
FOES = {"cabinet": dict(make=lambda **pose: cabinet(wig, cards, **pose), clips=CLIPS, **VIEW, room=(96, 28, 20), stuffs=STUFFS)}
