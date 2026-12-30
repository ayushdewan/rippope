"""The stock ticker, awake: a tape chameleon on a stand with three castors. The glass dome of the ticker is its eye and turns in its socket on its
own, with the type wheel behind the glass for an iris. The body is a row of type wheels on one shaft, the type standing out of them like the
grain of its skin; the thighs are the two pairs of coils, wound with red silk. The paper tape is one strip: the spare reel of it is the curled tail,
it runs through the body, and its rolled up end with a blob of sealing wax on it is the tongue.

What the tongue takes, the tail gives: `paid` is how much has run out since rest, and the reel gets smaller by it. Prices are counted from the end of
the tape, so they stay where they are on it.

The crest and what the strip is made of are parts to be exchanged: `ticker(CREST, STRIP, **pose)`. `Way` is the long curve that the tape follows, and
the cords in kraken.py.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, turned
from kit import LETTERS, TAU, Foe, about, aim, apply, curve, keys, move, reach, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play

NONE = 1e-4
VIEW = dict(yaw=34, raised=8)
FACE = facing(**VIEW)

REST = dict(
    # The stand
    roll=(0.0, 0.0),  # how far it has rolled along the floor, and back from the viewer
    tip=0.0,  # degrees that it leans toward the hero
    sink=0.0,  # how far the post has gone down into its foot
    splay=0.0,  # degrees that the three legs have given way
    # The animal, as it sits on the bar
    spine=((-0.74, 2.94), (-0.3, 2.86), (0.22, 2.76), (0.72, 2.56), (1.1, 2.34), (1.36, 2.16)),
    head=(0.0, 0.0, 4.0, 0.0),  # moved from the neck ahead and up, degrees that the snout is up, and turned toward the viewer
    gape=0.0,
    near=(48.0, 2.0), far=(62.0, 6.0),  # where the eyes look: from the side toward the front, and up
    lids=((40.0, 44.0), (40.0, 44.0)),  # near and far: how far the upper and the lower one stand away from the middle, 90 is wide open
    fog=0.0,
    # near and far hand, near and far foot: on the bar, off it, aside
    feet=((-0.86, 0.0, 0.0), (-0.42, 0.0, 0.0), (0.62, 0.0, 0.0), (0.98, 0.0, 0.0)),
    ride=1.0,  # it sits on the bar; at 0 it is where the stand has no say
    off=(0.0, 0.0, 0.0),  # and from there it has moved: ahead, aside, up
    over=0.0,  # degrees that it hangs toward the viewer, about the bar
    twist=0.0,  # and that its head is turned away from him, about the upright axis
    # The tape
    tongue=((-0.1, -0.03), (-0.2, -0.2), (-0.24, -0.42)),  # ways ahead of the lips and up, seen from the head
    curl=(0.21, 1.35),  # the end is rolled up: how large, and how many turns
    face=62.0,  # degrees that the tongue is turned to show its print
    wag=0.0,  # degrees that the tail is up
    step=0.0,  # words that have moved on along the tail
    clip=0.0,  # how much of the tape is gone for good
    wax=1.0,
    tag=(0.0, 0.0),  # the price: how large, and how it swings
    heap=0.0,  # 0..1 of the tape lies on the floor
    stop=(-1.9, -0.5, 1.6, 0.0),  # the very end of it, with a full stop: where, and how large
    hub=(0.0, 0.0),  # where the core of the tail has dropped to: ahead and up
    spin=0.0,  # letters that the type wheels have gone on
    # What only the variants have
    casque=1.0,  # how large the crest on the head is
    fume=0.0,  # 0..1, the smoke of hot metal
    chord=0.0,  # how far all keys are down
    flop=0.0,  # degrees that they have fallen over
    spill=0.0,  # 0..1: the magazine sinks onto the back and what is in it slides out
)


# ---------------------------------------------------------------------------------------------------------------------
# Long curves
# ---------------------------------------------------------------------------------------------------------------------
class Way:
    """A long curve of `n` points at even distances, however long it is. `side` points across it, one vector or one for every point given: tape is
    as wide as that way, and the side of it that `up` points to is the printed one."""

    def __init__(self, pts, n, side=(0.0, 1.0, 0.0)):
        p = np.array(pts, float)[:, :3]
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        self.long, self.n = float(far[-1]), n
        s = np.linspace(0, far[-1], n)
        both = lambda q: np.stack([np.interp(s, far, q[:, k]) for k in range(3)], 1)
        one = lambda q: q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
        self.p = both(p)
        side = np.array(side, float)
        side = both(side) if side.ndim == 2 else np.tile(side, (n, 1))
        self.along = one(np.gradient(self.p, axis=0))
        self.side = one(side - self.along * (side * self.along).sum(1)[:, None])
        self.up = np.cross(self.along, self.side)

    def lay(self, s, u=0.0, lift=0.0):
        """Points `s` along it, `u` across and `lift` above."""
        s = np.clip(np.asarray(s, float), 0, self.long) / max(self.long, 1e-9) * (self.n - 1)
        get = lambda q: np.stack([np.interp(s, np.arange(self.n), q[:, k]) for k in range(3)], -1)
        return get(self.p) + get(self.side) * np.asarray(u, float)[..., None] + get(self.up) * np.asarray(lift, float)[..., None]

    def at(self, s):
        """The frame there: z along, x across, y up."""
        m = np.eye(4)
        o = self.lay(np.array([s]))[0]
        k = min(max(s / max(self.long, 1e-9), 0), 1) * (self.n - 1)
        get = lambda q: unit(np.array([np.interp(k, np.arange(self.n), q[:, c]) for c in range(3)]))
        z = get(self.along)
        x = get(self.side)
        x = unit(x - z * x.dot(z))
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, o
        return m


def leaning(pts, deg, hand=1.0):
    """Which way a tape lies across a curve in the upright plane: level, or turned by `deg` so that its face can be seen from the side."""
    d = np.gradient(np.array(pts, float), axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    a = np.radians(np.broadcast_to(deg, len(d)))[:, None]
    left = np.stack([-d[:, 2], d[:, 1] * 0, d[:, 0]], 1)
    return np.cos(a) * np.array([[0.0, hand, 0.0]]) + np.sin(a) * left


def scroll(at, heading, r, turns, gap=0.05, n=72):
    """The way goes on from `at` in a curl that gets narrower: upward, or downward if `turns` is less than 0."""
    d = abs(turns) * TAU / n
    out, a = [np.array(at, float)], heading
    for i in range(n):
        q = max(r - gap * (i + 0.5) * d / TAU, 0.05)
        a -= math.copysign(d, turns) / 2
        out.append(out[-1] + v(math.cos(a), math.sin(a)) * q * d)
        a -= math.copysign(d, turns) / 2
    return np.array(out[1:])


# ---------------------------------------------------------------------------------------------------------------------
# The strip: paper tape with prices
# ---------------------------------------------------------------------------------------------------------------------
WIDE = 0.35
ALOFT = move(0, 0, 60) @ turn("z", -35)  # where tape is lit: above everything, and with its face to the lamp
WORD = 0.62  # how far one price is from the next


def glyphs(text, high, weight=0.2):
    """The strokes of a text as four-sided pieces, from 0 on, and how long it is."""
    x, out = 0.0, []
    for ch in text:
        strokes, wide = LETTERS[ch]
        for line in strokes:
            for a, b in zip(line, line[1:]):
                a, b = v(x + a[0] * high, a[1] * high), v(x + b[0] * high, b[1] * high)
                d = unit(np.append(b - a, 0))[:2] * weight * high / 2
                s = v(-d[1], d[0])
                out.append((a - d - s, b + d - s, b + d + s, a - d + s))
        x += (wide + 0.3) * high
    return np.array(out), x - 0.3 * high


@functools.lru_cache(maxsize=None)
def price():
    """What is printed: the letters of the stock on the upper line and the figures on the lower one, as real tape has it."""
    top, a = glyphs("ROE", 0.12)
    low, b = glyphs("94", 0.12)
    return np.vstack([top + v(0.02, 0.02), low + v(a - 0.08, -0.145)])


def paper(f, way, words, flip=False):
    """The tape along a way; `words` are the places of the prices on it. Lit anew in every pose, or its old shade would travel with it, and as if
    it hung above the creature: white paper in the shade of the body looks like lead."""
    with f.turning("z", 0, lit=ALOFT):
        f.ribbon("tape", way.p, WIDE, 0.03, side=way.side)
    sheet = price()
    n = len(sheet)
    tri = [t for i in range(n) for t in ((4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3))]
    q = sheet.reshape(-1, 2) * (-1 if flip else 1)
    mid = (sheet.reshape(-1, 2).max(0) + sheet.reshape(-1, 2).min(0))[0] / 2 * (-1 if flip else 1)
    with f.named("print"), f.turning("z", 0):
        for s in words:
            shown = 0.26 < s < way.long - 0.26
            pts = way.lay(s + q[:, 0] - mid, q[:, 1], 0.026) if shown else way.p[0] + np.random.default_rng(1).random((4 * n, 3)) * NONE
            f.add("print", pts, tri)


# ---------------------------------------------------------------------------------------------------------------------
# Where the tape goes
# ---------------------------------------------------------------------------------------------------------------------
GAP, CORE = 0.33, 0.17  # between two turns of the tail, and the core it is wound on
TAIL = 8.6  # how much hangs behind the body at rest
ONTO = 62.0  # degrees around the reel where the tape comes onto it


def tail_way(p, root, long):
    """From the end of the body, around and around, to the core. Returns the way, the middle and how far around the core has turned."""
    long = max(long, 0.03)
    # The way to the reel takes a part of it; what is left is wound up
    wound = max(long - 0.95, 0.02)
    r0 = math.sqrt(CORE ** 2 + wound * GAP / math.pi)
    a0 = math.radians(ONTO)
    turns = (r0 - CORE) / GAP
    s = root + v(0.8, -0.3) * min(long / 0.95, 1)
    mid = s - r0 * v(math.cos(a0), math.sin(a0))
    t = np.linspace(0, 1, 150)
    a = a0 - t * turns * TAU
    r = r0 - t * (r0 - CORE)
    reel = mid + np.stack([np.cos(a), np.sin(a)], 1) * r[:, None]
    lead = curve([(root[0], 0, root[1]), (root[0] + 0.42, 0, root[1] - 0.06), (s[0], 0, s[1])], 24)
    pts = np.vstack([lead, np.column_stack([reel[1:, 0], reel[1:, 0] * 0, reel[1:, 1]])])
    m = about((root[0], 0, root[1]), "y", -p["wag"])
    lean = np.concatenate([np.linspace(10, 68, 24), np.full(149, 68.0)])
    way = Way(apply(m, pts), 190, apply(m, leaning(pts, lean)) - m[:3, 3])
    return way, m @ move(mid[0], 0, mid[1]), math.degrees(a[-1])


def tongue_way(p, head):
    """From between the lips ahead, and rolled up at the end."""
    pts = [(LIPS[0] + 0.12, 0.0, LIPS[1]), (LIPS[0], 0.0, LIPS[1]), *((LIPS[0] + x, 0.0, LIPS[1] + z) for x, z in p["tongue"])]
    way = curve(pts, 90)
    d = way[-1] - way[-3]
    end = scroll(way[-1][[0, 2]], math.atan2(d[2], d[0]), *p["curl"])
    way = np.vstack([way, np.column_stack([end[:, 0], end[:, 0] * 0, end[:, 1]])])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    lean = p["face"] * np.clip((far - 0.1) / 0.5, 0, 1)
    return Way(apply(head, way), 150, apply(head, leaning(way, lean, -1.0)) - head[:3, 3])


@functools.lru_cache(maxsize=None)
def at_rest():
    return tongue_way(REST, np.eye(4)).long


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
LIPS = (-1.27, -0.05)  # seen from the neck


def loft(f, mat, rings, part=None):
    """A smooth skin over closed rings of points, with flat ends."""
    r = np.array(rings, float)
    n, k = r.shape[:2]
    r = np.concatenate([r, r[:, :1]], 1)
    k += 1
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r.mean(1), axis=0), axis=1))])
    round_ = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(r, axis=1), axis=2), 1)], 1)
    weld = np.arange(n * k)
    weld[k - 1::k] -= k - 1
    tri = [t for i in range(n - 1) for j in range(k - 1) for q in (i * k + j,) for t in ((q, q + 1, q + k), (q + 1, q + k + 1, q + k))]
    part = f.add(mat, r.reshape(-1, 3), tri, True, part, (np.repeat(far, k), round_.ravel(), 1.0), weld)
    for i, w in ((0, -1), (n - 1, 1)):
        f.add(mat, r[i, :-1], [(0, q + 1, q) if w < 0 else (0, q, q + 1) for q in range(1, k - 2)], False, part)
    return part


def section(x, top, low, w, n=28, square=2.6):
    """A cut across the head at `x`: from `low` to `top` and `w` to either side, rounder or squarer."""
    a = np.arange(n) / n * TAU
    c, s = np.cos(a), np.sin(a)
    q = 2 / square
    return np.stack([np.full(n, x), np.sign(c) * np.abs(c) ** q * w, (top + low) / 2 + np.sign(s) * np.abs(s) ** q * (top - low) / 2], 1)


def rows(table, n=22):
    """Cuts between those of a table, on a smooth curve."""
    t = np.array(table, float)
    k = np.linspace(0, len(t) - 1, n)
    out = []
    for q in k:
        i = min(int(q), len(t) - 2)
        a, b, c, d = t[max(i - 1, 0)], t[i], t[i + 1], t[min(i + 2, len(t) - 1)]
        x = q - i
        out.append(0.5 * (2 * b + (c - a) * x + (2 * a - 5 * b + 4 * c - d) * x * x + (3 * b - a - 3 * c + d) * x ** 3))
    return [section(*r) for r in out]


#          along   top    low   half as wide
SKULL = [(0.34, 0.5, 0.02, 0.16), (0.12, 0.6, -0.05, 0.3), (-0.2, 0.54, -0.1, 0.36), (-0.55, 0.38, -0.1, 0.36), (-0.88, 0.22, -0.05, 0.3),
         (-1.14, 0.11, -0.03, 0.22), (-1.24, 0.05, -0.02, 0.15)]
JAW = [(0.28, 0.0, -0.22, 0.14), (0.06, -0.08, -0.36, 0.28), (-0.25, -0.12, -0.36, 0.36), (-0.6, -0.12, -0.31, 0.33), (-0.92, -0.08, -0.24, 0.25),
       (-1.14, -0.07, -0.18, 0.18), (-1.22, -0.08, -0.15, 0.12)]
HINGE = (0.12, -0.12)
SOCKET = (-0.34, 0.33, 0.34)
CASQUE = [(-0.5, 0.34), (-0.36, 0.56), (-0.14, 0.86), (0.14, 1.12), (0.42, 1.32), (0.62, 1.36), (0.6, 1.1), (0.48, 0.78), (0.34, 0.44), (0.1, 0.36),
          (-0.2, 0.32)]


def dome(f, p, s):
    """The turret with the glass dome of the ticker on it, on side `s`."""
    k = 0 if s < 0 else 1
    az, el = (math.radians(q) for q in p["near" if s < 0 else "far"])
    way = v(-math.sin(az) * math.cos(el), s * math.cos(az) * math.cos(el), math.sin(el))
    with f.frame(move(SOCKET[0], s * SOCKET[1], SOCKET[2])):
        f.ball("skin0", (0, 0, 0), 0.42, 26)
        with f.frame(aim((0, 0, 0), way)):
            f.lathe("skin1", [(0.1, 0.2), (0.44, 0.2), (0.455, 0.26), (0.42, 0.31), (0.42, 0.32), (0.4, 0.38), (0.1, 0.38)], 30)
            f.lathe("gilt", [(0.1, 0.37), (0.43, 0.37), (0.45, 0.4), (0.45, 0.46), (0.41, 0.49), (0.1, 0.49)], 30)
            for i in range(8):
                with f.frame(turn("z", i * 45 + 22), move(0.45, 0, 0.43), turn("y", 90)):
                    f.lathe("steel", [(0.035, 0), (0.028, 0.025), (0.01, 0.03)], 6)
            with f.frame(move(0, 0, 0.5)):
                r = 0.38
                cap = lambda mat, a, b, lift, n=5: f.lathe(mat, [((r + lift) * math.sin(q),
                                                                  (r + lift) * math.cos(q)) for q in np.radians(np.linspace(a, b, n))], 30,
                                                                      crease=170)
                f.lathe("glass", [(r, -0.03), *((r * math.cos(q), r * math.sin(q)) for q in np.radians(np.linspace(0, 88, 11)))], 34, crease=170)
                # Behind the glass the type wheel, with its teeth, and the dark end of its shaft
                cap("type", 45, 24, 0.008)
                for i in range(12):
                    with f.frame(turn("z", i * 30), turn("y", 49), move(0, 0, r + 0.004)):
                        f.block("type", (0.07, 0.08, 0.02))
                cap("iris", 33, 20, 0.014)
                cap("pupil", 21, 2, 0.02)
                with f.frame(turn("z", 118 if s < 0 else 60), turn("y", 24), move(0, 0, r + 0.026)):
                    f.lathe("shine", [(0.062, 0), (0.02, 0.008)], 14)
                # The light on the glass, a curved streak at the upper edge
                with f.frame(turn("z", 25 * s)):
                    f.lathe("shine", [((r + 0.006) * math.sin(q), (r + 0.006) * math.cos(q)) for q in np.radians((70, 65, 60))], 12, crease=170,
                            arc=(88, 148))
                # Breath on the inside of the glass
                a = 88 * p["fog"]
                f.lathe("fog", [((r + 0.03) * math.sin(q), (r + 0.03) * math.cos(q)) for q in np.radians(np.linspace(max(a, 0.02), 0.01, 8))], 30,
                        crease=170)
                # The lids come over it from above and below
                up, low = p["lids"][k]
                with f.frame(turn("z", 12 * s), turn("x", -90)):
                    t = np.radians(np.linspace(-86, 86, 13))
                    for mat, arc in (("skin0", (up - 90, 82)), ("skin1", (-90 - low, -262))):
                        shell = [((r + 0.045) * math.cos(q), (r + 0.045) * math.sin(q)) for q in t]
                        f.lathe(mat, shell if arc[1] > arc[0] else shell, 20, crease=170, arc=arc)
                        e = math.radians(arc[0])
                        f.tube(mat, [((r + 0.045) * math.cos(q) * math.cos(e), (r + 0.045) * math.cos(q) * math.sin(e),
                                      (r + 0.045) * math.sin(q)) for q in t], 0.028, 8)


def skull(f, p):
    loft(f, "skin0", rows(SKULL))
    with f.frame(about((HINGE[0], 0, HINGE[1]), "y", -p["gape"])):
        loft(f, "skin1", rows(JAW))
        f.tube("gilt", [(x, w * 0.99, t - 0.01) for x, t, _, w in np.array([JAW[i] for i in (1, 2, 3, 4, 5)])], 0.028, 8)
        f.tube("gilt", [(x, -w * 0.99, t - 0.01) for x, t, _, w in np.array([JAW[i] for i in (1, 2, 3, 4, 5)])], 0.028, 8)
        roller(f, (LIPS[0] + 0.03, 0, LIPS[1] - 0.075))
    f.ribbon("maw", curve([(-1.1, 0, -0.06), (-0.5, 0, -0.1), (0.1, 0, -0.1)], 8), 0.4, 0.06)
    roller(f, (LIPS[0], 0, LIPS[1] + 0.09))
    # The casque: a sheet with a gilt edge, and ribs that run up to its point
    with f.frame(*([] if p["casque"] == 1 else [move(-0.1, 0, 0.34), scale(p["casque"]), move(0.1, 0, -0.34)])):
        with f.frame(UPRIGHT):
            out = curve([(*q, 0.0) for q in CASQUE], 41, closed=True)[:-1, :2]
            f.plate("skin2", out, 0.09)
        edge = curve([(x, 0, z) for x, z in CASQUE[:8]], 40)
        f.tube("gilt", edge, 0.045, 10)
        for x, z in ((-0.06, 0.5), (0.13, 0.54), (0.3, 0.5)):
            for s in (-1, 1):
                f.tube("gilt", [(x, s * 0.05, z), (x + 0.17, s * 0.05, z + 0.4 + 0.5 * (x + 0.06))], [0.03, 0.016], 8)
    for s in (-1, 1):
        dome(f, p, s)


def roller(f, at):
    with f.frame(move(*at), turn("x", 90)):
        f.lathe("steel", [(0.02, -0.24), (0.075, -0.24), (0.075, 0.24), (0.02, 0.24)], 16)
        for s in (-1, 1):
            f.lathe("gilt", [(0.02, s * 0.2), (0.1, s * 0.2), (0.1, s * 0.27), (0.02, s * 0.27)][::s], 16)


# ---------------------------------------------------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------------------------------------------------
WHEELS = [(0.36, "skin0"), (0.49, "skin1"), (0.59, "skin0"), (0.64, "skin2"), (0.62, "skin1"), (0.55, "skin2"), (0.45, "skin3"), (0.34, "skin2"),
          (0.25, "skin3")]
FLAT = 0.8  # it is narrower than it is high
LETTERS_ON = 16


def spine(p):
    """A frame for every wheel: z ahead along the shaft, x up."""
    way = curve([(x, 0.0, z) for x, z in p["spine"]], len(WHEELS))
    d = np.gradient(way, axis=0)
    return [aim(q, -e) for q, e in zip(way, d)]


def type_wheel(f, r, mat, deg):
    """A wheel with a row of type around it."""
    w = 0.115
    f.lathe(mat, [(0.06, -w), (r - 0.07, -w), (r - 0.03, -w + 0.03), (r - 0.03, w - 0.03), (r - 0.07, w), (0.06, w)], 34)
    with f.turning("z", deg):
        for i in range(LETTERS_ON):
            with f.frame(turn("z", (i + 0.5) * 360 / LETTERS_ON), move(r - 0.02, 0, 0)):
                f.block(mat, (0.05, r * 0.2, 0.15), bevel=0.012)


def hammers(f, at, p):
    """The crest: the hammers that press the tape against the type, in a row down its back on one bar."""
    tops = [m @ move(r + 0.05, 0, 0) for m, (r, _) in zip(at, WHEELS)]
    f.tube("gilt", curve([m[:3, 3] for m in tops], 40), [0.05, 0.05, 0.035], 10)
    for m, (r, _) in zip(tops, WHEELS):
        h = 0.1 + 0.2 * r
        with f.frame(m, np.array([[0, 1, 0, 0], [0, 0, -1, 0], [-1, 0, 0, 0], [0, 0, 0, 1]], float)):
            f.plate("gilt", [(0.1, 0.0), (0.04, h), (-0.09, h + 0.03), (-0.13, h - 0.06), (-0.05, h - 0.09), (-0.08, 0.0)], 0.1)


def coil(f, a, b, r):
    """A thigh: an electromagnet, silk-covered wire between two flanges."""
    n = 9
    prof = [(r * 0.94, 0.14)] + [(r * (1.0 if i % 2 else 0.93), 0.14 + 0.7 * i / (2 * n)) for i in range(2 * n + 1)]
    turned(f, "silk", a, b, [(0.02, 0.13), *prof[1:], (0.02, 0.85)], 20, crease=170)
    for t in (0.02, 0.84):
        turned(f, "gilt", a, b, [(0.02, t), (r * 1.22, t), (r * 1.22, t + 0.12), (0.02, t + 0.12)], 20)


def grip(f, at):
    """A hand of two pincers around the bar: two fingers on this side of it and two beyond."""
    with f.frame(move(at[0], at[1], at[2] - 0.17)):
        f.ball("gilt", (0, 0, 0.17), (0.09, 0.09, 0.075), 14)
        for y in (-1, 1):
            for x in (-0.075, 0.075):
                f.tube("skin1", curve([(0, 0, 0.17), (x * 0.8, y * 0.13, 0.13), (x * 1.2, y * 0.165, 0.0), (x * 1.2, y * 0.09, -0.12)], 12),
                       [0.055, 0.05, 0.045, 0.03], 10)
                f.ball("gilt", (x * 1.2, y * 0.085, -0.125), 0.036, 8)


#        wheel, how far out, elbow at rest from there, r of the coil
LIMBS = [(1, -1, (0.1, -0.42, -0.42), 0.15), (1, 1, (0.1, 0.42, -0.42), 0.15), (6, -1, (0.42, -0.36, -0.16), 0.16), (6, 1, (0.42, 0.36, -0.16), 0.16)]


def limb(f, p, i, at, perch):
    k, s, knee, r = LIMBS[i]
    x0, _, _ = REST["feet"][i]
    x, up, y = p["feet"][i]
    hip0 = spine(REST)[k][:3, 3] + v(0, s * 0.36, -0.1)
    hip = apply(at[k], v(-0.1, s * 0.36, 0)[None])[0]
    q, foot = reach(hip0, hip0 + v(*knee), (x0, 0, BAR + 0.17), hip, (x, y, BAR + up + 0.17))
    f.ball("gilt", hip, r * 1.25, 18)
    coil(f, hip, q, r)
    f.ball("gilt", q, 0.105, 16)
    turned(f, "skin1", q, foot, [(0.085, 0), (0.105, 0.22), (0.062, 0.78), (0.08, 1)], 14)
    grip(f, foot)


def works(f, at, deg):
    """The wheel train on its flank: a wheel of 24 teeth and a pinion of 12 on the shoulder."""
    m = at[4] @ move(-0.02, 0, 0)
    y = -WHEELS[3][0] * FLAT - 0.03
    o, d = m[:3, 3], at[2][:3, 3] - m[:3, 3]
    a = math.degrees(math.atan2(d[2], d[0]))
    far, tooth = 0.6, 0.045
    big, small = far * 2 / 3, far / 3
    with f.frame(move(o[0], y, o[2]), UPRIGHT):
        f.rod("steel", (0, 0, -0.3), (0, 0, 0.12), 0.07, segs=12)
        with f.frame(turn("z", a + 7.5)), f.turning("z", deg / 2):
            f.gear("type", big + tooth, 0.09, teeth=24, spokes=6, hub=0.24, rim=0.2, tooth=2 * tooth / (big + tooth), spoke=0.16, hubmat="silk")
        with f.frame(turn("z", a), move(far, 0, 0)):
            f.rod("steel", (0, 0, -0.3), (0, 0, 0.12), 0.05, segs=12)
            with f.turning("z", -deg):
                f.gear("steel", small + tooth, 0.12, teeth=12, spokes=0, hub=0.4, tooth=2 * tooth / (small + tooth), hubmat="gilt")


# ---------------------------------------------------------------------------------------------------------------------
# Stand
# ---------------------------------------------------------------------------------------------------------------------
BAR = 1.86  # how high the bar is
POST = 0.28  # where the post stands


def stand(f, p):
    """The bar with its insulators, the post that slides in its foot, and three legs on castors."""
    top = BAR + p["sink"]
    with f.frame(move(0, 0, p["sink"])):
        turned(f, "mahogany", (-1.12, 0, BAR), (1.3, 0, BAR), [(0.02, 0), (0.085, 0.0), (0.105, 0.03), (0.085, 0.06), (0.085, 0.94), (0.105, 0.97),
                                                               (0.085, 1), (0.02, 1)], 18)
        for x, w in ((-1.12, -1), (1.3, 1)):
            f.ball("gilt", (x + 0.05 * w, 0, BAR), 0.12, 16)
        with f.frame(move(-1.06, 0, BAR + 0.08)):
            f.lathe("steel", [(0.02, 0), (0.045, 0), (0.045, 0.1), (0.02, 0.1)], 10)
            f.lathe("china", [(0.06, 0.07), (0.17, 0.07), (0.175, 0.13), (0.13, 0.19), (0.09, 0.22), (0.13, 0.26), (0.12, 0.33), (0.05, 0.37),
                              (0.02, 0.37)], 22, crease=60)
        turned(f, "gilt", (POST, 0, BAR - 0.3), (POST, 0, BAR + 0.1), [(0.02, 0), (0.13, 0), (0.15, 0.1), (0.1, 0.3), (0.12, 0.6), (0.16, 0.75),
                                                                       (0.15, 1), (0.02, 1)], 20)
        f.rod("gilt", (POST, 0, 0.42 - min(p["sink"], 0) * 0.95), (POST, 0, BAR - 0.28), 0.075, segs=16)
    turned(f, "mahogany", (POST, 0, 0.34), (POST, 0, 1.12), [(0.02, 0), (0.2, 0), (0.23, 0.08), (0.15, 0.2), (0.13, 0.5), (0.17, 0.72), (0.12, 0.86),
                                                             (0.14, 1), (0.02, 1)], 24)
    turned(f, "gilt", (POST, 0, 1.08), (POST, 0, 1.2), [(0.09, 0), (0.17, 0), (0.18, 0.5), (0.13, 1), (0.08, 1)], 20)
    f.ball("gilt", (POST, 0, 0.3), (0.14, 0.14, 0.12), 16)
    for a in (205, 325, 85):
        with f.frame(move(POST, 0, 0), turn("z", a), about((0.16, 0, 0.5), "y", -p["splay"])):
            f.tube("mahogany", curve([(0.1, 0, 0.52), (0.4, 0, 0.6), (0.66, 0, 0.42), (0.86, 0, 0.27)], 18), [0.1, 0.095, 0.07, 0.06], 14)
            f.ball("gilt", (0.87, 0, 0.27), 0.08, 12)
            with f.frame(move(0.93, 0, 0.12), turn("z", 90 - a + 12), turn("y", 0)):
                for y in (-1, 1):
                    f.beam("gilt", (-0.05, y * 0.06, 0.15), (0, y * 0.06, 0), 0.02, 0.05)
                with f.frame(turn("x", 90)):
                    f.lathe("steel", [(0.02, -0.035), (0.1, -0.035), (0.12, -0.02), (0.12, 0.02), (0.1, 0.035), (0.02, 0.035)], 20)
                    f.lathe("gilt", [(0.02, -0.075), (0.04, -0.075), (0.04, 0.075), (0.02, 0.075)], 10)


# ---------------------------------------------------------------------------------------------------------------------
# The creature
# ---------------------------------------------------------------------------------------------------------------------
def seal(f, p, way):
    """The blob of sealing wax at the end of the tongue: it sticks."""
    m = way.at(way.long - 0.03)
    with f.frame(m, turn("x", -90), scale(max(p["wax"], NONE))):
        for s in (-1, 1):
            with f.frame(turn("x", 0 if s > 0 else 180)):
                f.lathe("wax", [(0.13, 0.0), (0.185, 0.02), (0.18, 0.05), (0.13, 0.06), (0.115, 0.045), (0.02, 0.045)], 22, crease=60)


def tag(f, p, way):
    """What the thing costs that it has licked."""
    k, swing = p["tag"]
    o = way.lay(np.array([way.long - 0.1]))[0]
    with f.passing(move(*o), turn("z", -VIEW["yaw"]), UPRIGHT, turn("z", swing), scale(max(k, NONE))):
        f.plate("card", [(-0.12, -0.14), (0.12, -0.14), (0.31, -0.32), (0.31, -0.72), (-0.31, -0.72), (-0.31, -0.32)], 0.03)
        f.tube("silk", curve([(0, 0, 0.03), (0.03, -0.1, 0.05), (0, -0.2, 0.02)], 8), 0.018, 6)
        q, w = glyphs("2.50", 0.165, 0.24)
        n = len(q)
        q = q.reshape(-1, 2) + v(-w / 2, -0.58)
        with f.named("print"):
            f.add("print", np.column_stack([q, np.full(len(q), 0.022)]), [t for i in range(n) for t in ((4 * i, 4 * i + 1, 4 * i + 2),
                (4 * i, 4 * i + 2, 4 * i + 3))])


@functools.lru_cache(maxsize=None)
def tangle(k):
    """One loose loop of tape on the heap: where it runs and how it lies."""
    rng = np.random.default_rng(40 + k)
    a = rng.uniform(0, TAU) + np.linspace(0, TAU * rng.uniform(1.1, 1.7), 60)
    r = 0.42 + 0.14 * np.sin(a * 1.7 + k)
    z = 0.2 + 0.16 * np.sin(a * 2.3 + 2 * k)
    return np.stack([np.cos(a) * r * 1.25, np.sin(a) * r, z], 1), np.stack([np.cos(a) * 0.5, np.sin(a) * 0.5, np.ones(60)], 1)


HEAP = [(-1.6, 0.75, 0.0, 1.0), (-1.05, 0.5, 0.0, 0.95), (-1.95, 1.1, 0.0, 0.8), (-1.45, 0.7, 0.26, 0.9), (-1.0, 0.9, 0.1, 0.9),
        (-1.7, 1.1, 0.2, 0.8), (-1.35, 0.8, 0.5, 0.75)]


def heap(f, p):
    """Tape on the floor. It grows loop by loop."""
    for k, (x, y, z, size) in enumerate(HEAP):
        g = min(max(p["heap"] * len(HEAP) - k * 0.86, 0.0), 1.0)
        pts, side = tangle(k)
        with f.turning("z", 0, lit=ALOFT), f.frame(move(POST, 0, 0.4) if g <= 0 else move(x, y, z * p["heap"] + 0.1),
                                                   scale(max(g * size, NONE), None, max(g ** 0.6 * size, NONE))):
            f.ribbon("tape", pts, WIDE * 0.8, 0.03, side=side)


def full_stop(f, p):
    """The last of the tape, and the last thing on it."""
    x, y, z, size = p["stop"]
    pts = curve([(-0.5, 0, 0.42), (-0.52, 0, 0.12), (-0.36, 0, -0.1), (0.0, 0, -0.14), (0.36, 0, -0.02), (0.62, 0, 0.0), (0.78, 0, -0.16)], 40)
    way = Way(pts, 40, leaning(pts, 66))
    with f.turning("z", 0, lit=ALOFT), f.frame(move(x, y, z) if size > 0 else move(POST, 0, 0.4), turn("z", -VIEW["yaw"] * 0.7),
                                               scale(max(size, NONE))):
        f.ribbon("tape", way.p, 0.42, 0.03, side=way.side)
    with f.frame(move(x, y, z) if size > 0 else move(POST, 0, 0.4), turn("z", -VIEW["yaw"] * 0.7), scale(max(size, NONE))):
        a = np.arange(16) / 16 * TAU
        ring = way.lay(way.long * 0.6 + 0.115 * np.cos(a), 0.115 * np.sin(a), 0.03)
        with f.named("print"), f.turning("z", 0):
            f.add("print", np.vstack([ring.mean(0), ring]), [(0, 1 + i, 1 + (i + 1) % 16) for i in range(16)])


def grounded(p, k=1.0):
    """The frame of the stand. It tips over the castor that is on that side; when its legs give way the foot comes down between them."""
    a = math.radians(p["splay"] * k)
    down = 0.38 - 0.38 * math.cos(a) + 0.77 * math.sin(a)
    return move(p["roll"][0] * k, p["roll"][1] * k, 0) @ about((POST + (-0.84 if p["tip"] > 0 else 0.76), 0, 0), "y", -p["tip"] * k) @ move(0, 0,
        -down)


def ticker(crest, strip, END=None, TAG=None, **pose):
    """`END` is what sits on the end of the tongue in place of the seal, `TAG` what comes back on it."""
    p = {**REST, **pose}
    f = Foe()
    with f.frame(grounded(p)):
        stand(f, p)
    ride = p["ride"]
    p["ground"] = move(*p["off"]) @ turn("z", -p["twist"]) @ grounded(p, ride) @ move(0, 0, p["sink"] * ride) @ about((0, 0, BAR), "x", p["over"])
    with f.frame(move(*p["off"]), turn("z", -p["twist"]), grounded(p, ride), move(0, 0, p["sink"] * ride), about((0, 0, BAR), "x", p["over"])):
        at = spine(p)
        dx, dz, up, aside = p["head"]
        neck = at[0][:3, 3]
        head = move(neck[0] - 0.02 + dx, 0, neck[2] + dz) @ turn("z", -aside) @ turn("y", up)
        tongue = tongue_way(p, head)
        paid = tongue.long - at_rest() + p["clip"]
        root = at[-1][:3, 3]
        tail, reel, around = tail_way(p, v(root[0], root[2]), TAIL - paid)
        deg = p["spin"] * 360 / LETTERS_ON
        for m, (r, mat) in zip(at, WHEELS):
            with f.frame(m, scale(1, FLAT, 1)):
                type_wheel(f, r, mat, deg)
        f.tube("steel", curve([m[:3, 3] for m in at], 40), 0.09, 12)
        crest(f, at, p)
        works(f, at, p["spin"] * 30)
        for i in range(4):
            limb(f, p, i, at, p)
        with f.frame(head):
            skull(f, p)
        # The words that are on the tongue, and those that are on the tail, counted from the end of the tape
        strip(f, tongue, [tongue.long - (k + 0.75) * WORD + p["clip"] % WORD for k in range(9)], flip=True)
        strip(f, tail, [(k + 0.75 + p["step"]) * WORD - paid % WORD for k in range(-1, 15)])
        with f.frame(move(p["hub"][0], 0, p["hub"][1]), reel, UPRIGHT), f.spinning("z", around):
            f.lathe("gilt", [(0.02, -0.24), (CORE - 0.02, -0.24), (CORE - 0.02, 0.24), (0.02, 0.24)], 20)
            f.lathe("silk", [(0.02, 0.23), (0.07, 0.23), (0.07, 0.29), (0.02, 0.29)], 6, smooth=False)
        (END or seal)(f, p, tongue)
        (TAG or tag)(f, p, tongue)
    heap(f, p)
    full_stop(f, p)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """The near eye turns away from the hero, to whoever looks on, up, and back; the other one does not care. The tail winds up one price, two
    teeth of the wheel train go by, and there is one slow blink."""
    w = i / 24 * TAU
    q = keys(i, dict(near=[(0, (60.0, 0.0)), (3, (60.0, 0.0)), (7, (14.0, 4.0)), (11, (14.0, 4.0)), (15, (34.0, 30.0)), (18, (34.0, 30.0)),
                           (22, (60.0, 0.0))],
                     far=[(0, (62.0, 6.0)), (9, (62.0, 6.0)), (13, (76.0, -14.0)), (17, (76.0, -14.0)), (21, (62.0, 6.0))],
                     n=[(11, (40.0, 44.0)), (12.5, (-4.0, 4.0)), (14, (44.0, 44.0)), (18, (40.0, 44.0))]))
    return dict(step=i / 24, spin=i / 24, wag=0.8 * math.sin(w), near=q["near"], far=q["far"], lids=(q["n"], REST["lids"][1]),
                head=(0.0, 0.012 * (1 - math.cos(w)), 4.0 + 0.7 * math.sin(w), 0.0))


START = {**REST, **idle(0)}


def bent(*by):
    """The row of wheels at rest, with every point moved."""
    return tuple((x + a, z + b) for (x, z), (a, b) in zip(REST["spine"], by))


def hit(i):
    """The glass fogs over, and for a moment it sees nothing at all."""
    f0 = START["feet"]
    back = dict(tip=-9.0, roll=(-0.26, 0.0), sink=-0.16, spine=bent((0.3, 0.16), (0.24, 0.08), (0.14, 0.0), (0.06, -0.06), (0.0, -0.06), (0.0, 0.0)),
                head=(0.04, 0.04, 26.0, 0.0),
                gape=16.0, fog=1.0, lids=((66.0, 66.0), (60.0, 60.0)), near=(40.0, 10.0), far=(50.0, 10.0), wag=7.0, spin=-3.0,
                tongue=((-0.2, 0.1), (-0.42, 0.18), (-0.62, 0.1)), curl=(0.17, 0.9), feet=((-0.7, 0.42, -0.24), f0[1], f0[2], f0[3]))
    sway = dict(tip=5.0, sink=-0.06, spine=bent((0.06, -0.1), (0.04, -0.04), (0.0, 0.0), (0.0, 0.04), (0.0, 0.02), (0.0, 0.0)),
                head=(0.02, -0.03, -8.0, 0.0),
                gape=3.0, fog=0.95, lids=((30.0, 28.0), (30.0, 28.0)), near=(20.0, 0.0), far=(40.0, 0.0), wag=-9.0, spin=-3.0,
                tongue=((-0.12, -0.06), (-0.28, -0.24), (-0.4, -0.42)), curl=(0.2, 1.2), feet=((-0.8, 0.12, -0.08), f0[1], f0[2], f0[3]))
    wipe = dict(tip=-1.5, sink=0.0, fog=0.55, lids=((14.0, 20.0), (14.0, 20.0)), near=(44.0, 0.0), far=(54.0, 0.0), wag=-1.0, spin=-1.0,
                head=(0.0, 0.0, 7.0, 0.0))
    return play(i, START, [(0, {}), (1, back), (3, sway), (5, wipe), (7, {})])


def strike(i):
    """It draws itself in, both eyes for once on the same thing; the tongue shoots out and sticks, and comes back with a price on it."""
    f0 = START["feet"]
    inside = ((0.02, 0.0), (0.0, 0.0), (-0.06, 0.0))
    aim_ = dict(near=(84.0, 0.0), far=(84.0, 0.0), lids=((26.0, 30.0), (26.0, 30.0)))
    draw = dict(**aim_, tip=-4.0, sink=-0.08, spine=bent((0.2, -0.12), (0.18, 0.02), (0.1, 0.06), (0.05, 0.04), (0.0, 0.0), (0.0, 0.0)),
                head=(0.04, 0.0, 0.0, 0.0),
                gape=3.0, tongue=((-0.03, -0.01), (-0.07, -0.06), (-0.1, -0.14)), curl=(0.17, 1.5), wag=-2.0, spin=-1.0)
    coiled = dict(**aim_, tip=-10.0, roll=(-0.24, 0.0), sink=-0.2, spine=bent((0.44, -0.3), (0.42, 0.04), (0.26, 0.2), (0.12, 0.14), (0.04, 0.02),
                                                                              (0.0, 0.0)), head=(0.06, 0.0, 8.0, 0.0),
                  gape=16.0, tongue=inside, curl=(0.13, 1.2), wag=10.0, spin=-2.0)
    shot = dict(near=(86.0, 0.0), far=(86.0, 0.0), lids=((50.0, 44.0), (50.0, 44.0)), tip=2.0, sink=-0.02,
                spine=bent((0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)), head=(-0.02, 0.0, 2.0, 0.0),
                gape=20.0, tongue=((-0.22, 0.02), (-0.46, 0.04), (-0.7, 0.03)), curl=(0.15, 0.6), face=74.0, wag=2.0, spin=4.0, wax=1.1)
    far_ = -1.25
    hits = {**shot, "tip": 4.0, "spine": bent((0.08, -0.03), (0.06, -0.04), (0.02, -0.02), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)),
            "head": (-0.05, 0.0, 3.0, 0.0),
            "tongue": ((far_ / 3, 0.01), (far_ * 2 / 3, 0.01), (far_, 0.0)), "curl": (0.5, 0.02), "wag": 6.0, "spin": 8.0, "wax": 1.7}
    sticks = {**hits, "tip": 2.0, "wax": 1.35, "tongue": ((far_ / 3, 0.1), (far_ * 2 / 3, 0.07), (far_ + 0.02, -0.02)), "wag": 3.0, "spin": 8.0}
    back = dict(near=(84.0, -6.0), far=(84.0, -6.0), lids=((60.0, 50.0), (60.0, 50.0)), tip=-3.0, sink=-0.04,
                spine=bent((0.08, 0.02), (0.06, 0.02), (0.02, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)),
                head=(0.0, 0.0, 6.0, 0.0), gape=18.0, tongue=((-0.36, 0.16), (-0.74, 0.16), (-1.06, 0.0)), curl=(0.4, 0.05), face=70.0, wag=-4.0,
                spin=4.0,
                wax=1.1, tag=(1.3, 24.0))
    near_ = {**back, "tip": -5.0, "tongue": ((-0.1, 0.04), (-0.24, 0.03), (-0.36, -0.08)), "curl": (0.3, 0.1), "tag": (1.3, -26.0), "spin": 1.0,
             "gape": 20.0, "near": (80.0, -24.0),
             "head": (0.06, 0.02, 12.0, 0.0), "wag": -8.0}
    gulp = dict(near=(60.0, 0.0), far=(62.0, 6.0), lids=((8.0, 14.0), (8.0, 14.0)), tip=-2.0, head=(0.05, 0.03, 12.0, 0.0), gape=1.0,
                tongue=((-0.04, -0.01), (-0.1, -0.1), (-0.13, -0.22)), curl=(0.19, 1.3), tag=(0.0, 0.0), wag=-2.0)
    return play(i, START, [(0, {}), (2, draw), (5, coiled), (6, shot), (7, hits), (8, sticks),
                           (9, {**sticks, "tongue": ((-0.38, 0.12), (-0.72, 0.1), (-1.02, -0.02)), "tag": (1.2, 8.0), "tip": 0.0}), (10, back),
                           (11, near_), (12, gulp), (13, {})])


def fall(i):
    """All its tape runs out of its mouth, and it cannot stop it. The last thing on the tape is a full stop."""
    f0 = START["feet"]
    wide = ((78.0, 78.0), (74.0, 74.0))
    down = (-0.12, -0.02)
    start = dict(lids=wide, near=(70.0, -20.0), far=(70.0, -20.0), gape=10.0, head=(0.06, 0.04, 10.0, 0.0),
                 tongue=(down, (-0.24, -0.5), (-0.26, -1.0)), curl=(0.26, 0.6),
                 spin=1.0, tip=-2.0)
    pour = dict(lids=wide, near=(74.0, -34.0), far=(74.0, -34.0), gape=20.0, head=(-0.02, 0.0, 2.0, 0.0),
                tongue=((-0.16, -0.04), (-0.32, -0.9), (-0.22, -1.9)), curl=(0.34, 0.5),
                spin=12.0, tip=3.0, clip=3.2, heap=0.45, sink=-0.05, spine=bent((-0.06, 0.03), (-0.04, 0.02), (0, 0), (0, 0), (0, 0), (0, 0)))
    dry = {**pour, "tongue": ((-0.16, -0.03), (-0.3, -0.8), (-0.24, -1.62)), "clip": 7.0, "heap": 0.95, "spin": 28.0, "tip": 5.0, "sink": -0.12,
           "near": (30.0, 0.0), "far": (60.0, 20.0)}
    out = dict(lids=wide, near=(74.0, -40.0), far=(74.0, -40.0), gape=22.0, head=(0.0, 0.0, 4.0, 0.0), tongue=((0.04, 0.0), (0.03, 0.0), (0.0, 0.0)),
               curl=(0.1, 0.1), clip=13.0, heap=1.0, spin=32.0,
               tip=2.0, sink=-0.12, stop=(-2.0, 0.1, 1.75, 1.0), wax=0.0, hub=(0.1, -0.5))
    limp = {**out, "near": (20.0, -10.0), "far": (60.0, 0.0), "gape": 6.0, "stop": (-2.22, 0.05, 0.86, 1.0), "hub": (0.25, -1.6), "over": 16.0,
            "roll": (0.25, 0.4), "tip": 6.0, "sink": -0.3, "splay": 6.0,
            "feet": ((-0.86, 0.1, -0.1), (-0.42, 0.0, 0.0), (0.62, 0.1, -0.1), (0.98, 0.0, 0.0)), "lids": ((50.0, 40.0), (50.0, 40.0))}
    lies = (-1.02, 1.2), (-0.66, 0.98), (-0.2, 0.76), (0.36, 0.7), (0.82, 0.52), (1.1, 0.36)
    flat = {**limp, "ride": 0.0, "over": 0.0, "hub": (0.3, -0.15), "off": (0.05, 0.1, 0.0), "twist": 26.0, "roll": (0.55, 1.0), "spine": lies,
            "head": (-0.02, 0.0, -14.0, 0.0), "gape": 2.0, "tip": -10.0, "sink": -0.36, "splay": 13.0,
            "feet": ((-0.6, -BAR + 0.17, -0.8), (-0.7, -BAR + 0.04, 0.9), (0.95, -BAR + 0.16, -0.8), (1.2, -BAR + 0.04, 0.8)),
            "lids": ((10.0, 20.0), (4.0, 10.0)), "fog": 0.0}
    jolt = {**flat, "spine": tuple((x, z + 0.1) for x, z in lies), "head": (-0.02, 0.06, -4.0, 0.0), "lids": ((40.0, 40.0), (40.0, 40.0)),
            "tip": -14.0}
    end = {**flat, "lids": ((30.0, 40.0), (20.0, 30.0)), "near": (36.0, -8.0), "fog": 1.0, "head": (-0.02, -0.02, -16.0, 0.0)}
    return play(i, START, [(0, {}), (1, start), (4, pour), (7, dry), (8, out), (9, limp), (11, flat), (12, jolt), (13, {**flat, "fog": 0.4}),
                           (15, end)])


# ---------------------------------------------------------------------------------------------------------------------
# The linotype: the magazine with its brass matrices rides on its back, and the tongue is a line of type, still hot
# ---------------------------------------------------------------------------------------------------------------------
LONG, FRONT, BACK, LANES = 2.25, 0.4, 0.66, 9  # the magazine: how long, half as wide at its lower and its upper end, and its channels


def aloft(at, k0, k1):
    """A frame on its back between two wheels: x to the rear, y aside, z up from the body."""
    a, b = (apply(at[k] @ move(WHEELS[k][0] + 0.05, 0, 0), np.zeros((1, 3)))[0] for k in (k0, k1))
    m = np.eye(4)
    m[:3, 0] = unit(b - a)
    m[:3, 1], m[:3, 2], m[:3, 3] = (0, 1, 0), np.cross(m[:3, 0], (0, 1, 0)), a
    return m


def matrix(f, mat="type"):
    """One brass matrix, flat in its channel: the notch with its teeth is toward the rear."""
    f.block(mat, (0.15, 0.085, 0.05), bevel=0.01)
    f.block("dark", (0.05, 0.035, 0.012), (0.06, 0, 0.026))


def magazine(f, at, p):
    """The crest: a slanting tray with a channel for every letter. One matrix after the other slides out of it at the lower end."""
    f.tube("gilt", curve([(m @ move(r + 0.03, 0, 0))[:3, 3] for m, (r, _) in zip(at, WHEELS)], 40), [0.05, 0.05, 0.035], 10)
    back = aloft(at, 1, 7)
    back = move(-1.25 * max(back[0, 3] - aloft(spine(REST), 1, 7)[0, 3], 0.0), 0, 0) @ back
    # It is heavy, and hardly follows the back
    a, b = (math.degrees(math.atan2(-m[2, 0], m[0, 0])) for m in (back, aloft(spine(REST), 1, 7)))
    sunk = min(p["spill"] * 2.5, 1.0)
    for x, y, long in ((0.42, 0.0, 0.52), (1.16, -0.1, 1.24), (1.16, 0.14, 1.24)):
        long *= 1 - 0.3 * sunk
        f.tube("steel", [(back @ np.array([x, y * 0.5, -0.1, 1]))[:3], (back @ np.array([x - 0.05 * long, y, long, 1]))[:3]], 0.045, 10)
    with f.frame(back, move(-0.28, 0, 0.4 - 0.16 * sunk), turn("y", -48 + 10 * sunk + 0.8 * (b - a) + 0.9 * p["tip"] * p["ride"]), turn("x", 34)):
        side = lambda x: FRONT + (BACK - FRONT) * x / LONG
        f.plate("bed", [(0, -FRONT), (LONG, -BACK), (LONG, BACK), (0, FRONT)], 0.09)
        for s in (-1, 1):
            f.beam("gilt", (-0.04, s * FRONT, 0.03), (LONG + 0.04, s * BACK, 0.03), 0.08, 0.2, up=(0, 0, 1), bevel=0.02)
        for k in range(1, LANES):
            q = k / LANES * 2 - 1
            f.beam("rib", (0.06, q * FRONT, 0.065), (LONG, q * BACK, 0.065), 0.022, 0.05, up=(0, 0, 1))
        # Every channel holds some, stacked from below; the lowest of one of them is on its way
        t = p["step"] % 1.0
        run, shift = min(t / 0.6, 1.0), max(t - 0.72, 0.0) / 0.28 * 0.2
        for k in range(LANES):
            q = (k + 0.5) / LANES * 2 - 1
            first = (1.1, 1.3, 0.9, 1.3, 0.7, 1.1, 1.5, 0.9, 1.3)[k]
            for j in range(5):
                x = first + 0.2 * j
                gone = False
                if k == 4:
                    x = x - shift if j else x - run * run * (first + 0.12)
                    gone = j == 0 and t > 0.62
                shown = x < LONG - 0.1 and not gone
                slid = max(p["spill"] - 0.25 - 0.05 * j - 0.02 * ((k * 5) % 9), 0.0) * 6.0
                x -= slid * slid
                here = move(max(x, 0.0), q * side(max(x, 0.0)), 0.075) @ turn("z", math.degrees(math.atan2(q * (BACK - FRONT), LONG)))
                if x < 0:
                    # Over the edge, and down to the floor before its nose
                    rng = np.random.default_rng(k * 5 + j)
                    lip = (f.at @ here)[:3, 3]
                    t = min(-x / 2.2, 1.0)
                    to = v(rng.uniform(-1.7, 1.3), rng.uniform(-0.62, -0.36), 0.11 + 0.12 * (j % 2))
                    w = lip * (1 - t) + to * t
                    w[2] = lip[2] + (to[2] - lip[2]) * t * t
                    here = np.linalg.inv(f.at) @ move(*w) @ turn("z", rng.uniform(0, 360) * t) @ turn("x", 50 * t) @ scale(1 + 0.9 * t)
                with f.frame(here, scale(1 if shown else NONE)):
                    matrix(f)
        # What lets them out, below, and the bar above with the teeth that sort them, and its screw
        f.beam("steel", (-0.06, -FRONT - 0.08, 0.06), (-0.06, FRONT + 0.08, 0.06), 0.13, 0.24, up=(0, 0, 1), bevel=0.02)
        for k in range(5):
            f.ball("gilt", (-0.13, (k - 2) * 0.17, 0.08), 0.045, 8)
        f.beam("steel", (LONG + 0.02, -BACK - 0.1, 0.1), (LONG + 0.02, BACK + 0.1, 0.1), 0.12, 0.26, up=(0, 0, 1), bevel=0.02)
        with f.frame(move(LONG + 0.02, -BACK - 0.16, 0.1), turn("x", 90)), f.turning("z", p["step"] * 60):
            f.gear("gilt", 0.24, 0.08, teeth=12, spokes=0, hub=0.4, tooth=0.2, hubmat="steel")


def cast(f, way, words, flip=False):
    """A slug that has no end: hot where it is the tongue, cold lead where it is the tail, with type standing up from it."""
    with f.turning("z", 0, lit=ALOFT):
        f.ribbon("hot" if flip else "slug", way.p, WIDE, 0.08, side=way.side)
    box = np.array([(x, u, z) for z in (0, 1) for u in (-1, 1) for x in (-1, 1)], float)
    faces = [(4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    tri = [tuple(q + 8 * k for q in t) for k in range(3) for t in faces]
    with f.turning("z", 0, lit=ALOFT):
        for s in words:
            shown = 0.26 < s < way.long - 0.26
            q = np.vstack([box * (0.065, 0.125, 0.06) + (0.2 * (k - 1), 0, 0.035) for k in range(3)])
            f.add("hot2" if flip else "slug2", way.lay(s + q[:, 0], q[:, 1], q[:, 2]) if shown else way.p[0] + np.random.default_rng(1).random((24, 3)) * NONE,
                  tri)


def hot_slug(f, p, way):
    """The end of the tongue: the slug that has just left the mould, its letters first, and what rises from it."""
    end = way.long - 0.03
    m = way.at(end)
    k = max(p["wax"], NONE)
    with f.frame(m, scale(k)):
        f.block("hot", (0.4, 0.25, 0.3), (0, 0, 0.02), bevel=0.03)
        for x in (-0.12, 0.0, 0.12):
            f.block("hot2", (0.085, 0.17, 0.09), (x, 0, 0.2), bevel=0.012)
    at = m[:3, 3]
    with f.frame(np.linalg.inv(f.at)):
        for n in range(3):
            t = (p["fume"] + n / 3) % 1.0
            up = v(0.12 * math.sin(5 * t + n), 0, 0.14 + 0.72 * t)
            place = apply(p["ground"], at[None])[0] + up
            wisp(f, FACE, place, 0.17 * (0.8 + 0.4 * n / 2) if p["wax"] > 0.3 else 0, t, seed=n + 2, pen=0.03)


def matrix_tag(f, p, way):
    """A matrix is what the tongue comes back with: brass, with its letter in the edge and the teeth in the notch."""
    k, swing = p["tag"]
    o = way.lay(np.array([way.long - 0.02]))[0]
    with f.passing(move(*o), turn("z", -VIEW["yaw"]), UPRIGHT, turn("z", swing), scale(max(k, NONE))):
        f.plate("type", [(-0.3, 0.02), (-0.2, 0.02), (-0.13, -0.09), (-0.09, -0.09), (-0.05, -0.17), (0.05, -0.17), (0.09, -0.09), (0.13, -0.09),
                         (0.2, 0.02), (0.3, 0.02), (0.3, -0.16), (0.22, -0.2), (0.22, -0.68), (0.3, -0.72), (0.3, -0.84), (-0.3, -0.84), (-0.3, -0.72),
                         (-0.22, -0.68), (-0.22, -0.2), (-0.3, -0.16)], 0.1)
        q, w = glyphs("A", 0.34, 0.2)
        n = len(q)
        with f.named("print"):
            f.add("print", np.column_stack([q.reshape(-1, 2) + v(-w / 2, -0.62), np.full(4 * n, 0.056)]),
                  [t for i in range(n) for t in ((4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3))])


# ---------------------------------------------------------------------------------------------------------------------
# The machines with keys: a keyboard stands along the back like the plates of a dragon, and the tongue is the ink ribbon, black over red
# ---------------------------------------------------------------------------------------------------------------------
IVORY = 13
TUNE = (3, 8, 5, 10, 1, 6, 11, 4, 9, 2, 7, 12)  # the keys that go down while it waits, two frames each


def keyboard(f, at, p):
    """The crest: ivory keys in a row on one rail, with the short black ones before them. Whoever plays cannot be seen."""
    tops = np.array([(m @ move(r + 0.02, 0, 0))[:3, 3] for m, (r, _) in zip(at, WHEELS)])
    way = curve(tops, 60)
    f.tube("gilt", way, [0.07, 0.075, 0.05], 10)
    d = np.gradient(way, axis=0)
    beat = p["step"] * 24
    for k in range(IVORY):
        q = (k + 0.5) / IVORY
        i = 2 + q * 54
        o = np.array([np.interp(i, np.arange(60), way[:, c]) for c in range(3)])
        along = unit(np.array([np.interp(i, np.arange(60), d[:, c]) for c in range(3)]))
        long = 0.42 + 0.5 * math.sin(math.pi * min(q * 1.15 + 0.08, 1.0)) ** 0.8
        down = p["chord"]
        for n, key in enumerate(TUNE):
            t = (beat - 2 * n) / 3.0
            if key == k and 0 < t < 1:
                down = max(down, math.sin(math.pi * t))
        # A key stands away from the back and leans to the rear; when they fall over, one pushes the next
        fallen = min(max(p["flop"] - 5.0 * (IVORY - k), 0.0), 62.0) if p["flop"] else 0.0
        m = np.eye(4)
        m[:3, 0], m[:3, 1] = along, (0, 1, 0)
        m[:3, 2], m[:3, 3] = np.cross(along, (0, 1, 0)), o
        # Lit like the tape: in the shade of one another ivory would look like slate
        with f.turning("z", 0, lit=ALOFT), f.frame(m, turn("y", 12 + fallen)):
            with f.frame(move(0, 0.02, -0.24 * down)):
                f.block("ivory", (0.155, 0.2, long), (0, 0, long / 2 + 0.05), bevel=0.02)
            black = k % 7 not in (2, 6) and k < IVORY - 1
            with f.frame(move(0.09, -0.13, 0.05 - 0.1 * p["chord"]), scale(1 if black else NONE)):
                f.block("ebony", (0.1, 0.14, long * 0.62), (0, 0, long * 0.31 + 0.02), bevel=0.02, taper=(0.8, 0.7))


def inked(f, way, words, flip=False):
    """The ribbon: black above and red below, with an eyelet where it has been knocked through."""
    with f.turning("z", 0, lit=ALOFT):
        f.ribbon("ribbon", way.p, WIDE, 0.045, side=way.side)
        f.ribbon("ribbon2", way.p, WIDE, 0.02, side=way.side, u=(0.02, 0.5) if flip else (-0.5, -0.02), lift=0.026)
    a = np.arange(12) / 12 * TAU
    with f.named("print"), f.turning("z", 0, lit=ALOFT):
        for s in words:
            shown = 0.26 < s < way.long - 0.26
            pts = way.lay(s + np.append(0, 0.055 * np.cos(a)), np.append(0, 0.055 * np.sin(a)), 0.05) if shown else way.p[0] + np.random.default_rng(
                1).random((13, 3)) * NONE
            f.add("eyelet", pts, [(0, 1 + i, 1 + (i + 1) % 12) for i in range(12)])


def key_top(f, p, way):
    """The end of the tongue: a round key in its nickel ring, and what it says."""
    m = way.at(way.long - 0.03)
    with f.frame(m, turn("x", -90), scale(max(p["wax"], NONE))):
        for s in (-1, 1):
            with f.frame(turn("x", 0 if s > 0 else 180)):
                f.lathe("nickel", [(0.17, 0.0), (0.225, 0.02), (0.225, 0.07), (0.2, 0.09), (0.165, 0.085)], 26, crease=60)
                f.lathe("ebony", [(0.18, 0.05), (0.17, 0.07), (0.03, 0.07)], 24)
                q, w = glyphs("E", 0.19, 0.2)
                n = len(q)
                with f.named("print"):
                    f.add("eyelet", np.column_stack([q.reshape(-1, 2) - v(w / 2, 0.095), np.full(4 * n, 0.078)]),
                          [t for i in range(n) for t in ((4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3))])


def typed(f, p, way):
    """What it has written on the one it struck."""
    k, swing = p["tag"]
    o = way.lay(np.array([way.long - 0.1]))[0]
    with f.passing(move(*o), turn("z", -VIEW["yaw"]), UPRIGHT, turn("z", swing), scale(max(k, NONE))):
        f.plate("card", [(-0.36, -0.1), (0.36, -0.1), (0.36, -0.76), (0.3, -0.8), (-0.36, -0.8)], 0.03)
        q, w = glyphs("ERROR", 0.155, 0.24)
        n = len(q)
        with f.named("print"):
            f.add("print", np.column_stack([q.reshape(-1, 2) + v(-w / 2, -0.38), np.full(4 * n, 0.022)]),
                  [t for i in range(n) for t in ((4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3))])
        for y, x in ((-0.5, 0.26), (-0.59, 0.2), (-0.68, 0.08)):
            f.block("ribbon2" if y > -0.55 else "print", ((x + 0.28), 0.03, 0.01), ((x - 0.28) / 2, y, 0.02))


def keys_hit(i):
    """Somebody has hit all the keys at once."""
    return {**hit(i), "chord": {1: 1.0, 2: 0.8, 3: 0.4, 4: 0.15}.get(i, 0.0)}


def keys_strike(i):
    p = strike(i)
    if i == 7:
        # A key is broader than the wax, and would hang over the edge of the sheet
        p["tongue"] = tuple((x * 0.93, z) for x, z in p["tongue"])
    return {**p, "chord": {4: 0.3, 5: 0.5, 6: 0.2, 7: 1.0, 8: 1.0, 9: 0.5, 10: 0.2}.get(i, 0.0)}


def keys_fall(i):
    """The ribbon runs out of its mouth; when it lies on the floor, the keys go over one after the other, from the tail to the head."""
    return {**fall(i), "flop": max(i - 9.0, 0.0) * 24.0}


def slug_fall(i):
    """The metal runs out of its mouth. Then the magazine comes down on its back, and all the letters slide out over its head."""
    return {**fall(i), "fume": 2 * i / 15, "spill": min(max((i - 9.2) / 4.6, 0.0), 1.0)}


def with_(clip, n, **turns):
    """A clip of the body in which some more goes from 0 to `turns` in its `n` frames."""
    return lambda i: {**clip(i), **{k: q * i / n for k, q in turns.items()}}


STUFFS = {
    "skin0": stuff((84, 204, 178), (6, 46, 50), 1.0, 0.36),
    "skin1": stuff((170, 232, 184), (12, 58, 50), 1.0, 0.28),
    "skin2": stuff((124, 196, 242), (10, 34, 66), 1.0, 0.28),
    "skin3": stuff((200, 176, 252), (32, 20, 72), 1.0, 0.26),
    "type": stuff((255, 196, 74), (104, 56, 6), 1.0, 0.2, 0.8),
    "silk": stuff((226, 62, 66), (92, 10, 26), 1.0, 0.3, 0.8),
    "glass": stuff((204, 244, 238), (22, 66, 70), 0.9, 0.2),
    "fog": stuff((236, 238, 240), (86, 92, 112), 0.7, 0.2, 0.8),
    "iris": stuff((255, 138, 48), (120, 34, 6), 1.0, 0.0, 0.6, True),
    "pupil": stuff((34, 24, 40), (14, 10, 18), 1.0, 0.0, 0.8),
    "shine": stuff((255, 255, 250), (120, 110, 110), 0.3, 0.0, 0.0, True),
    "tape": stuff((255, 246, 220), (88, 62, 44), 0.6, 0.14, 0.9),
    "print": stuff((52, 34, 60), (30, 18, 36), 1.0, 0.0, 0.3),
    "wax": stuff((214, 40, 48), (84, 6, 18), 1.0, 0.2),
    "china": stuff((248, 250, 250), (60, 70, 96), 0.6, 0.3),
}
FOES = {
    "ticker": dict(make=functools.partial(ticker, hammers, paper), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(92, 20, 16),
                   stuffs=STUFFS, **VIEW),
    "ticker_slug": dict(
        make=functools.partial(ticker, magazine, cast, hot_slug, matrix_tag, casque=0.5),
        clips=dict(idle=with_(idle, 24, fume=1), hit=with_(hit, 7, fume=1), strike=with_(strike, 13, fume=1), fall=slug_fall),
        room=(92, 20, 16), **VIEW,
        stuffs={
            **STUFFS, "skin0": stuff((150, 160, 190), (24, 28, 58), 1.0, 0.34), "skin1": stuff((214, 218, 228), (40, 42, 68), 1.0, 0.26),
            "skin2": stuff((255, 168, 84), (112, 44, 10), 1.0, 0.26), "skin3": stuff((240, 108, 72), (96, 22, 14), 1.0, 0.26),
            "silk": stuff((250, 150, 52), (110, 48, 6), 1.0, 0.3, 0.8), "iris": stuff((255, 212, 66), (130, 74, 6), 1.0, 0.0, 0.6, True),
            "bed": stuff((104, 66, 62), (34, 14, 20), 1.0, 0.3, 0.8), "rib": stuff((232, 184, 104), (92, 54, 12), 1.0, 0.0, 0.5),
            "slug": stuff((176, 186, 204), (34, 38, 62), 1.0, 0.25, 0.9), "slug2": stuff((232, 236, 242), (50, 52, 76), 1.0, 0.0, 0.6),
            "hot": stuff((255, 132, 40), (150, 40, 4), 1.0, 0.0, 0.9, True), "hot2": stuff((255, 232, 130), (170, 84, 6), 1.0, 0.0, 0.7, True),
            "tape": stuff((255, 150, 58), (140, 44, 6), 1.0, 0.0, 0.9, True), "mahogany": stuff((116, 124, 154), (22, 26, 52), 1.0, 0.4),
            "dark": stuff((62, 40, 40), (28, 14, 18), 1.0, 0.0, 0.5)}),
    "ticker_keys": dict(
        make=functools.partial(ticker, keyboard, inked, key_top, typed, casque=0.55),
        clips=dict(idle=idle, hit=keys_hit, strike=keys_strike, fall=keys_fall), room=(92, 20, 16), **VIEW,
        stuffs={
            **STUFFS, "skin0": stuff((176, 122, 206), (44, 16, 74), 1.0, 0.34), "skin1": stuff((230, 190, 236), (70, 30, 86), 1.0, 0.26),
            "skin2": stuff((250, 142, 156), (100, 20, 44), 1.0, 0.26), "skin3": stuff((206, 96, 140), (84, 14, 48), 1.0, 0.26),
            "silk": stuff((70, 170, 160), (8, 54, 56), 1.0, 0.3, 0.8), "iris": stuff((120, 226, 150), (10, 84, 50), 1.0, 0.0, 0.6, True),
            "ivory": stuff((255, 250, 232), (84, 66, 60), 0.6, 0.08), "ebony": stuff((34, 28, 46), (14, 10, 22), 1.0, 0.0),
            "ribbon": stuff((74, 64, 92), (20, 14, 32), 1.0, 0.15, 0.9), "ribbon2": stuff((230, 52, 58), (92, 6, 20), 1.0, 0.0, 0.8),
            "eyelet": stuff((255, 246, 222), (92, 66, 50), 0.6, 0.0, 0.3, True), "nickel": stuff((228, 234, 242), (50, 56, 80), 0.9, 0.1),
            "tape": stuff((214, 58, 64), (84, 8, 20), 1.0, 0.1, 0.9), "mahogany": stuff((150, 84, 62), (58, 22, 14), 1.0, 0.4)}),
}
