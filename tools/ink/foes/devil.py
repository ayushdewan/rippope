"""The printer's devil: what every print shop called its boy, and here he is one. He is black with ink wherever his clothes end. His wings are the
two cases that the type is kept in, compartments and all, his horns are hair that sticks out from under a cap of folded paper, and his tail ends
in the hand that points in the margin. He juggles three letters and has two more in his composing stick; together they make a word.

What he throws from and what he crouches on are functions, `devil(TOOL, PERCH, **pose)`: `TOOL(f, p)` draws the stick in a frame whose x runs along
it, `PERCH(f, p)` whatever is under his feet.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import spike
from kit import LETTERS, TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from steam import facing
from still import play, through

VIEW = dict(yaw=48, raised=8)
SHEET = facing(**VIEW)
EYE = SHEET[:3, 2]
NONE = 1e-4
_c, _s = math.cos(math.radians(VIEW["yaw"])), math.sin(math.radians(VIEW["yaw"]))
RIGHT, DEEP = v(_c, -_s, 0), v(_s, _c, 0)


def seen(right, deep, up=0.0):
    """A place in the hall by how far it is to the right on the picture, how far from the viewer, and how high."""
    return RIGHT * right + DEEP * deep + v(0, 0, up)


def arc(cx, cy, rx, ry, a, b, n=9):
    return [(cx + rx * math.cos(math.radians(t)), cy + ry * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]


# The letters that kit.py does not have, drawn the same way: strokes one high, and how wide
ABC = {
    **LETTERS,
    "B": ([[(0, 0), (0, 1), *arc(0.24, 0.76, 0.24, 0.24, 90, -90), (0, 0.52)], [(0.22, 0.52), *arc(0.26, 0.26, 0.28, 0.26, 90, -90), (0, 0)]], 0.54),
    "C": ([arc(0.36, 0.5, 0.36, 0.5, 48, 312, 15)], 0.62),
    "F": ([[(0.5, 1), (0, 1), (0, 0)], [(0, 0.52), (0.4, 0.52)]], 0.5),
    "G": ([[*arc(0.36, 0.5, 0.36, 0.5, 48, 345, 15), (0.7, 0.46), (0.42, 0.46)]], 0.68),
    "H": ([[(0, 0), (0, 1)], [(0.58, 0), (0.58, 1)], [(0, 0.52), (0.58, 0.52)]], 0.58),
    "K": ([[(0, 0), (0, 1)], [(0.54, 1), (0.02, 0.44)], [(0.2, 0.6), (0.58, 0)]], 0.58),
    "L": ([[(0, 1), (0, 0), (0.48, 0)]], 0.48),
    "M": ([[(0, 0), (0, 1), (0.36, 0.3), (0.72, 1), (0.72, 0)]], 0.72),
    "P": ([[(0, 0), (0, 1), *arc(0.26, 0.73, 0.27, 0.27, 90, -90), (0, 0.46)]], 0.53),
    "S": ([[*arc(0.27, 0.74, 0.25, 0.26, 40, 270, 9), *arc(0.27, 0.25, 0.27, 0.25, 90, -140, 9)]], 0.54),
    "U": ([[(0, 1), (0, 0.3), *arc(0.28, 0.28, 0.28, 0.28, 180, 360), (0.56, 1)]], 0.56),
    "X": ([[(0, 0), (0.58, 1)], [(0, 1), (0.58, 0)]], 0.58),
    "a": ([arc(0.25, 0.3, 0.25, 0.3, 0, 360, 15), [(0.5, 0.6), (0.5, 0)]], 0.5),
    "b": ([arc(0.25, 0.3, 0.25, 0.3, 0, 360, 15), [(0, 1), (0, 0)]], 0.5),
    "d": ([arc(0.25, 0.3, 0.25, 0.3, 0, 360, 15), [(0.5, 1), (0.5, 0)]], 0.5),
    "e": ([[(0.02, 0.32), (0.5, 0.32), *arc(0.25, 0.3, 0.25, 0.3, 5, 320, 13)]], 0.5),
    "g": ([arc(0.25, 0.3, 0.25, 0.3, 0, 360, 15), [(0.5, 0.6), (0.5, -0.15), *arc(0.25, -0.15, 0.25, 0.2, 0, -150, 7)]], 0.5),
    "h": ([[(0, 1), (0, 0)], [(0, 0.36), *arc(0.23, 0.36, 0.23, 0.24, 180, 0, 7), (0.46, 0)]], 0.46),
    "k": ([[(0, 1), (0, 0)], [(0.42, 0.6), (0.02, 0.26)], [(0.14, 0.36), (0.45, 0)]], 0.45),
    "r": ([[(0, 0.6), (0, 0)], [(0, 0.36), *arc(0.22, 0.36, 0.22, 0.24, 180, 50, 6)]], 0.36),
    "t": ([[(0.18, 0.9), (0.18, 0.16), *arc(0.34, 0.16, 0.16, 0.16, 180, 290, 5)], [(0, 0.6), (0.4, 0.6)]], 0.4),
    "&": ([[(0.66, 0), (0.12, 0.72), *arc(0.28, 0.78, 0.17, 0.21, 200, -20, 8), (0.04, 0.3), *arc(0.26, 0.24, 0.24, 0.24, 180, 330, 7),
            (0.66, 0.44)]], 0.66),
}

# The word, and which of its letters he juggles; the others stand in the stick
WORD, TOSSED = "ERROR", (0, 3, 4)
UPPER, LOWER = "ABCDFGHKLMPSTUXN", "abdeghkrt&aebdgt"

REST = dict(
    at=(0.0, 0.0, 0.0),
    yaw=0.0,
    hip=(0.12, 0.0, 0.66),
    tumble=0.0,  # the whole boy tipped back about his hips
    lean=26.0,  # his back bent forward
    twist=0.0,
    tilt=0.0,
    head=(0.0, 0.0, 0.0),  # turned to the viewer, chin up, and to the side
    lids=(0.16, 0.3),  # how far each eye is shut
    brows=(16.0, -10.0),  # slant of each, and the near one is raised
    gaze=(0.0, 0.0),
    grin=1.0,  # 1 from ear to ear, 0 a small round mouth
    hat=(0.0, 0.0, 0.0),  # how far it is off his head: right, up on the picture, and degrees
    near=(-1.5, -0.33, 0.98),  # the free hand
    far=(-0.86, 0.62, 1.16),  # the hand that holds the stick
    palm=(0.0, 0.0),  # how each hand is turned, degrees on the picture
    grip=(0.25, 1.0),
    stick=(16.0, 0.0),  # the stick: degrees up on the picture, and turned toward the viewer
    feet=((-0.42, -0.62, 0.0), (-0.42, 0.62, 0.0)),
    wings=((42.0, 26.0), (-10.0, 34.0)),  # near and far: swept back, and raised
    slump=(0.0, 0.0),  # degrees that the upper edge of each has sunk back
    tail=((0.75, 0.0, 0.26), (1.5, -0.8, 0.1), (2.3, -1.5, 0.3), (2.28, -1.62, 0.8)),
    point=158.0,  # which way the hand on it points, degrees on the picture
    letters=None,  # frame and size of the five letters of the word; None: as they are thrown and caught
    toss=0.0,  # where the juggling is, 0..1
    spilt=(),  # sorts that have left their compartments: number and frame
    flash=0.0,  # the stroke of the word: how far it has spread
    spark=(-2.92, -1.2, 1.9),  # and where: right, deep, up
)


# ---------------------------------------------------------------------------------------------------------------------
# Letters
# ---------------------------------------------------------------------------------------------------------------------
def line(f, mat, pts, wide, z=0.0):
    """A stroke of ink along a way in the x-y plane of the frame, with square ends."""
    p = np.array(pts, float)
    d = np.diff(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    p[0], p[-1] = p[0] - d[0] * wide / 2, p[-1] + d[-1] * wide / 2
    m = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]])
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    n = np.stack([-m[:, 1], m[:, 0]], 1)
    # Corners stay as wide as the stroke, but never run out into a spike
    big = 1 / np.maximum(np.abs((n[:, None] * np.stack([-d[[0, *range(len(d))], 1], d[[0, *range(len(d))], 0]], 1)[:, None]).sum(2)[:, 0]), 0.55)
    n = n * (big * wide / 2)[:, None]
    k = len(p)
    f.add(mat, np.column_stack([np.vstack([p - n, p + n]), np.full(2 * k, z)]),
          [t for i in range(k - 1) for t in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))])


def sort(f, ch, size, body="type", ink="ink"):
    """A piece of wood type: a block whose face is toward z, with the letter on it."""
    f.block(body, (size * 0.92, size, size * 0.6), bevel=size * 0.05)
    strokes, wide = ABC[ch]
    high = size * (0.66 if ch != "g" else 0.6)
    with f.named("print"):
        for s in strokes:
            line(f, ink, [((x - wide / 2) * high, (y - (0.5 if ch.isupper() or ch in "&bdhkt" else 0.3)) * high) for x, y in s], size * 0.13,
                 size * 0.302)


# ---------------------------------------------------------------------------------------------------------------------
# The cases
# ---------------------------------------------------------------------------------------------------------------------
COLS = (0.3, 0.78, 1.26, 1.74, 2.22, 2.66)
TOPS = (0.4, 0.98, 1.42, 1.32, 1.04, 0.72)
ENDS = (-0.44, -0.74, -0.84, -0.74, -0.5, -0.14)
ROW, FIRST = 0.42, -0.86


def places():
    """The compartments that are whole: their middles, outward and up."""
    out = []
    for c in range(5):
        lo, hi = (ENDS[c] + ENDS[c + 1]) / 2 - 0.02, (TOPS[c] + TOPS[c + 1]) / 2 + 0.02
        for r in range(6):
            w = FIRST + ROW * r
            if w >= lo and w + ROW <= hi:
                out.append(((COLS[c] + COLS[c + 1]) / 2, w + ROW / 2))
    return out


def wing_frame(p, body, near):
    """x to the right on the picture, y up, z toward the viewer. The far wing goes out toward -x."""
    sweep, raised = p["wings"][0 if near else 1]
    a = math.radians(sweep)
    out = v(math.sin(a), -math.cos(a), 0) if near else v(-math.sin(a), -math.cos(a), 0)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = out, (0, 0, 1), np.cross(out, (0, 0, 1))
    return body @ move(0.24, -0.2 if near else 0.2, 0.86) @ turn("y", p["lean"]) @ m @ turn("z", raised if near else -raised) @ turn("x",
                                                            -p["slump"][0 if near else 1])


def case(f, s):
    """A wing: the bottom of the tray, its walls, and the ribs that run out into claws. `s` is 1 for the near one."""
    x = [s * c for c in COLS]
    edge = []
    for i in range(5):
        for t in (0.0, 0.25, 0.5, 0.75):
            edge.append((x[i] + (x[i + 1] - x[i]) * t, ENDS[i] + (ENDS[i + 1] - ENDS[i]) * t + 0.14 * math.sin(math.pi * t)))
    edge.append((x[5], ENDS[5]))
    f.plate("tray", edge + [(a, b) for a, b in zip(x[::-1], TOPS[::-1])], 0.05, -0.05)
    for i in range(5):
        f.beam("case", (x[i], TOPS[i], 0.03), (x[i + 1], TOPS[i + 1], 0.03), 0.09, 0.2, up=(0, 0, 1), bevel=0.015)
        f.tube("case", curve([(a, b, 0.03) for a, b in edge[i * 4:i * 4 + 5]], 9), 0.045, 8)
        for r in range(6):
            w = FIRST + ROW * r
            there = (ENDS[i] + ENDS[i + 1]) / 2 + 0.1 < w < (TOPS[i] + TOPS[i + 1]) / 2 - 0.08
            with f.frame(move((x[i] + x[i + 1]) / 2, w, 0.02), scale(1 if there else NONE)):
                f.block("case2", (COLS[i + 1] - COLS[i], 0.04, 0.14))
    for i in range(6):
        f.beam("case", (x[i], ENDS[i] - 0.02, 0.03), (x[i], TOPS[i], 0.03), 0.07, 0.2, up=(0, 0, 1))
        long = (0.0, 0.2, 0.26, 0.26, 0.24, 0.24)[i]
        spike(f, "horn", (x[i], ENDS[i] + 0.02, 0.03), (x[i] + s * 0.05, ENDS[i] - long - 0.05, 0.03), 0.06, (s * -0.02, 0, 0), segs=8)
    # The thumb of the wing
    spike(f, "horn", (x[2], TOPS[2] - 0.02, 0.03), (x[2] - s * 0.16, TOPS[2] + 0.42, 0.03), 0.09, (s * 0.07, 0, 0), segs=10)
    # The arm it hangs on
    f.tube("case", curve([(0, 0, -0.06), (s * 0.16, 0.12, -0.04), (x[0], TOPS[0], 0.0)], 10), [0.12, 0.09, 0.07], 10)


# ---------------------------------------------------------------------------------------------------------------------
# The boy
# ---------------------------------------------------------------------------------------------------------------------
def bent(a, b, l0, l1, way):
    """The joint between two bones from `a` toward `b` that gives toward `way`, and where the second one ends."""
    d = b - a
    n = min(max(np.linalg.norm(d), abs(l0 - l1) + 1e-3), (l0 + l1) * 0.9995)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    way = np.array(way, float)
    return a + w * k + unit(way - w * w.dot(way)) * math.sqrt(max(l0 * l0 - k * k, 0.0)), a + w * n


def hand(f, mat, grip, s=1.0):
    """An open hand: x runs along the fingers, z is the way the palm looks. `grip` 1 is a fist."""
    f.ball(mat, (0.1 * s, 0, 0), (0.17 * s, 0.15 * s, 0.09 * s), 16)
    for i, y in enumerate((-0.11, -0.035, 0.04, 0.11)):
        a = math.radians(20 + 120 * grip)
        root, l0 = v(0.2, y, 0.0) * s, (0.15, 0.18, 0.18, 0.15)[i] * s
        mid = root + v(math.cos(a * 0.5), y * 0.8, math.sin(a * 0.5)) * l0
        tip = mid + v(math.cos(a * 1.25), y * 0.4, math.sin(a * 1.25)) * l0
        f.tube(mat, curve([root, mid, tip], 8), [0.05 * s, 0.05 * s, 0.03 * s], 8)
    a = math.radians(30 + 40 * grip)
    f.tube(mat, curve([(0.04 * s, -0.1 * s, 0.02 * s), (0.12 * s, -0.22 * s, (0.05 + 0.1 * math.sin(a)) * s),
                       (0.24 * s, -0.24 * s, (0.05 + 0.2 * math.sin(a)) * s)], 8),
           [0.055 * s, 0.05 * s, 0.03 * s], 8)


def manicule(f):
    """The hand that points in the margin, as printers have it: x is the way it points, y up, z toward the viewer."""
    with f.frame(turn("y", 90)):
        f.lathe("cuff", [(0.05, -0.34), (0.2, -0.34), (0.23, -0.1), (0.2, -0.08), (0.05, -0.08)], 18)
    f.ball("shirt", (-0.2, 0.02, 0.21), 0.04, 10)
    f.ball("glove", (0.1, 0.0, 0), (0.24, 0.19, 0.12), 18)
    f.tube("glove", curve([(0.2, 0.1, 0.02), (0.5, 0.12, 0.02), (0.82, 0.1, 0.0)], 10), [0.085, 0.075, 0.06, 0.035], 10)
    for i, y in enumerate((-0.0, -0.1, -0.18)):
        f.tube("glove", curve([(0.18, y, 0.07), (0.36 - 0.03 * i, y, 0.1), (0.34 - 0.03 * i, y - 0.01, 0.17), (0.18, y - 0.01, 0.17)], 9),
               [0.06, 0.06, 0.05], 8)
    f.tube("glove", curve([(0.02, 0.12, 0.05), (0.16, 0.24, 0.08), (0.36, 0.26, 0.06)], 8), [0.06, 0.06, 0.035], 8)


SKULL, BIGHEAD = v(0.56, 0.6, 0.54), 1.24


def onface(az, el, rise=1.0):
    """A point on the head: `az` degrees from the middle of the face toward the near side, `el` up."""
    a, e = math.radians(az), math.radians(el)
    return v(-math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e)) * SKULL * rise


def patch(f, mat, top, low, rise, n=15):
    """What lies on the face between two lines, each given as points of (az, el)."""
    a, b = (np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(q)), np.array(q, float)[:, i]) for i in (0, 1)], 1) for q in (top, low))
    rows = [onface(*(a[j] * (1 - t) + b[j] * t), rise) for t in (0.0, 0.33, 0.67, 1.0) for j in range(n)]
    tri = [q for r in range(3) for j in range(n - 1) for q in ((r * n + j, (r + 1) * n + j, r * n + j + 1),
                                                            (r * n + j + 1, (r + 1) * n + j, (r + 1) * n + j + 1))]
    f.add(mat, rows, tri, True)


def smile(p):
    """The two lines of the mouth, from the far corner to the near one."""
    az = np.linspace(-1, 1, 9)
    g = p["grin"]
    wide, up = 14 + 30 * g, 13 * g
    top = [(4 + wide * q, -27 + up * q * q + (1 - q * q) * (5 * (1 - g)) + 3 * g * q) for q in az]
    low = [(4 + wide * q * 0.97, -27 + up * q * q - (1 - q * q) * (9 + 7 * g) + 3 * g * q - 0.6) for q in az]
    return top, low


def head(f, p):
    f.ball("imp", (0, 0, 0), SKULL, 30)
    # Jaw and cheeks
    f.ball("imp", (-0.16, 0, -0.26), (0.36, 0.38, 0.28), 22)
    for s, lid, brow in zip((-1, 1), p["lids"], p["brows"]):
        # Ears that a cap cannot hide
        out = v(0.12, s * 0.56, -0.02)
        f.tube("imp", curve([out, out + v(0.06, s * 0.3, 0.1), out + v(0.14, s * 0.62, 0.34)], 12), [0.17, 0.2, 0.12, 0.015], 12, flat=0.42,
               up=(1, 0, 0))
        f.tube("blush", curve([out + v(-0.07, s * 0.06, 0.0), out + v(-0.03, s * 0.28, 0.09), out + v(0.08, s * 0.5, 0.27)], 10),
               [0.07, 0.11, 0.06, 0.01], 10, flat=0.3, up=(1, 0, 0))
        # Eyes
        at = onface(-s * 25, 9, 0.84)
        way = unit(onface(-s * 12, 5))
        with f.frame(aim(at, way)):
            f.ball("white", (0, 0, 0), (0.25, 0.2, 0.15), 22)
            g = p["gaze"]
            with f.frame(move(-0.02 + 0.07 * g[1], 0.01 + 0.075 * g[0], 0.137 - 0.028 * (g[0] ** 2 + g[1] ** 2))):
                f.lathe("iris", [(0.14, 0.0), (0.135, 0.02), (0.02, 0.025)], 18)
                f.lathe("dark", [(0.085, 0.025), (0.08, 0.034), (0.01, 0.036)], 14)
                f.ball("white", (0.045, 0.03, 0.035), 0.028, 8)
            # The lid is half a ball, tipped back when it is open. Shut it stops short of the bottom, where its lashes are the line of a shut eye
            with f.spinning("y", 142 - 108 * lid), f.frame(scale(1, 0.84, 0.75)):
                f.lathe("imp2", [(0.268 * math.cos(t), 0.268 * math.sin(t)) for t in np.linspace(0, 1.53, 9)], 22, crease=170)
                f.tube("dark", [(-0.272 * math.cos(t), 0.272 * math.sin(t), 0.0) for t in np.linspace(-1.25, 1.25, 13)],
                       [0.008, 0.02, 0.022, 0.02, 0.008], 8)
            with f.frame(move(0.33 + (0.07 if s < 0 else 0), 0, 0.06), turn("z", -s * brow)):
                f.tube("hair", curve([(-0.03, -0.22, 0.0), (0.03, 0, 0.05), (-0.03, 0.22, 0.0)], 10), [0.02, 0.06, 0.065, 0.02], 8)
    # A nose that is into everything
    f.tube("nose", curve([(-0.48, -0.02, -0.05), (-0.68, -0.03, -0.08), (-0.86, -0.03, 0.04)], 9), [0.11, 0.12, 0.09, 0.025], 12)
    top, low = smile(p)
    patch(f, "dark", [(a * 1.04, e + 1.5) for a, e in top], [(a * 1.04, e - 1.8) for a, e in low], 1.075)
    patch(f, "white", top, [(a, e * 0.42 + b * 0.58) for (a, e), (_, b) in zip(top, low)], 1.09)
    patch(f, "blush", [(a * 0.6, b * 0.8 + e * 0.2) for (a, e), (_, b) in zip(top, low)], [(a * 0.6, b) for (a, _), (_, b) in zip(top, low)], 1.09)
    # One tooth is out
    patch(f, "dark", [(-5, top[4][1] + 0.5), (1, top[4][1] + 0.5)],
          [(-5, top[4][1] - 9 * (0.3 + 0.7 * p["grin"])), (1, top[4][1] - 9 * (0.3 + 0.7 * p["grin"]))], 1.1, 4)
    # Hair, and the two tufts that are his horns
    for az, el, l, w in ((-62, 34, 0.24, 0.1), (62, 36, 0.24, 0.1), (100, 24, 0.26, 0.11), (128, 6, 0.24, 0.1), (152, -8, 0.2, 0.1),
                         (-100, 24, 0.26, 0.11)):
        a = onface(az, el, 0.94)
        spike(f, "hair", a, a * 1.12 + v(0.06, 0, -l), w, unit(a) * 0.06, segs=8)
    r, u, deg = p["hat"]
    for s in (-1, 1):
        a = onface(-s * 38, 48, 0.9)
        spike(f, "hair", a, a + v(-0.12, s * 0.34, 0.62), 0.14, (-0.08, s * 0.14, -0.02), segs=10)
        spike(f, "hair", a + v(0.03, s * 0.06, -0.02), a + v(-0.02, s * 0.44, 0.34), 0.09, (-0.03, s * 0.1, 0.0), segs=8)
    off = RIGHT * r + v(0, 0, u)
    return off, deg


def cap(f):
    """A pressman's cap, folded out of yesterday's paper: z is up, the brim at 0."""
    f.block("cap", (0.86, 0.9, 0.36), (0, 0, 0.2), bevel=0.02, taper=(0.94, 0.94))
    f.block("cap", (0.94, 0.98, 0.15), (0, 0, 0.06), bevel=0.02)
    # What is printed on it: a headline, and lines too small to read
    with f.named("print"):
        for frame in (move(-0.43, 0, 0.23) @ turn("y", -88) @ turn("z", 90), move(0, -0.447, 0.23) @ turn("x", 88)):
            with f.frame(frame):
                line(f, "ink", [(-0.27, 0.03), (0.2, 0.03)], 0.055, 0.004)
                line(f, "ink", [(-0.3, -0.04), (0.3, -0.04)], 0.014, 0.004)
    # The fold on top
    f.beam("cap", (-0.4, 0, 0.385), (0.4, 0, 0.385), 0.04, 0.02)


def stick(f, p):
    """A composing stick: a tray of steel, a head at its end, and the knee that sets the length of the line, with its lever."""
    f.block("steel", (1.72, 0.06, 0.4), (0.9, -0.02, 0.0), bevel=0.01)
    f.block("steel", (1.72, 0.3, 0.05), (0.9, 0.12, 0.19), bevel=0.01)
    f.block("steel", (0.07, 0.36, 0.42), (1.75, 0.13, 0.0), bevel=0.02)
    f.block("gilt", (0.1, 0.34, 0.4), (0.08, 0.13, 0.0), bevel=0.02)
    f.block("gilt", (0.34, 0.06, 0.14), (-0.08, 0.02, 0.0), bevel=0.02)
    f.ball("gilt", (-0.26, 0.05, 0.0), 0.08, 12)


SLOT = tuple(1.56 - 0.32 * i for i in range(5))  # the word begins at the far end, so that it reads from left to right


def floor(f, p):
    """Nothing: he crouches on the floor of the hall."""


# ---------------------------------------------------------------------------------------------------------------------
def rod_in(at, up, toward):
    """What is held at `at`: x runs along it out of the hand, `up` degrees up on the picture, y up, z away from the viewer."""
    return move(*at) @ SHEET @ turn("z", 180 - up) @ turn("y", toward) @ scale(1, -1, 1)


def frames_of(p):
    """The frames everything hangs on: the ground he stands on, his chest, his head, the wings, the hands and the stick."""
    ground = move(*p["at"]) @ turn("z", p["yaw"])
    seat = ground @ move(*p["hip"]) @ turn("y", p["tumble"])
    chest = seat @ turn("z", p["twist"]) @ turn("x", p["tilt"]) @ turn("y", -p["lean"])
    yaw, up, side = p["head"]
    skull = chest @ move(-0.1, 0, 1.0) @ turn("y", p["lean"]) @ turn("z", 12 + yaw) @ turn("y", up) @ turn("x", side) @ move(-0.08, 0,
                                                            0.5) @ scale(BIGHEAD)
    hands = [(ground @ np.array([*p[k], 1]))[:3] for k in ("near", "far")]
    rod = rod_in(hands[1], *p["stick"])
    return dict(ground=ground, seat=seat, chest=chest, skull=skull, hands=hands, stick=rod, wings=[wing_frame(p, chest, n) for n in (True, False)])


def juggled(p, at):
    """The five letters while he plays with them: frame and size. The free hand throws them high, the stick throws them back low."""
    out = []
    rod = at["stick"]
    for k in range(5):
        inside = rod @ move(SLOT[k], 0.175, 0.0) @ scale(-1, 1, 1)
        if k not in TOSSED:
            out.append((inside, 0.31))
            continue
        t = (p["toss"] + TOSSED.index(k) / 3) % 1.0
        here = at["hands"][0] + v(0, 0, 0.32) - DEEP * 0.05
        there = (rod @ np.array([1.5, 0.27, 0.0, 1]))[:3] - DEEP * 0.05
        if t < 0.5:
            q = t / 0.5
            a, b, high, roll = here, there, 1.55, 360 * q
        elif t < 0.9:
            q = (t - 0.5) / 0.4
            a, b, high, roll = there, here, 0.16, -24 * math.sin(math.pi * q)
        else:
            q, a, b, high, roll = 1.0, there, here, 0.0, 0.0
        w = a * (1 - q) + b * q + v(0, 0, high * 4 * q * (1 - q))
        out.append((move(*w) @ SHEET @ turn("z", roll), 0.42))
    return out


def sorts_at(at):
    """Every sort of both cases, in its compartment."""
    out = []
    for s, m, abc in ((1, at["wings"][0], UPPER), (-1, at["wings"][1], LOWER)):
        for i, (u, w) in enumerate(places()):
            out.append((m @ move(s * u, w, 0.06), abc[i % len(abc)], i))
    return out


def limb(f, mat, a, b, r0, r1, bow=0.0, way=(0, 0, 1), segs=12):
    a, b = np.array(a, float), np.array(b, float)
    f.tube(mat, curve([a, (a + b) / 2 + np.array(way, float) * bow, b], 9), [r0, (r0 + r1) / 2 * 1.04, r1], segs)


def devil(TOOL, PERCH, HELD=None, HAT=cap, **change):
    """`HELD(f, p)` is something in the free hand, drawn like `TOOL` in a frame whose x runs along it, `HAT(f)` what sits on his head."""
    p = {**REST, **change}
    f = Foe()
    at = frames_of(p)
    ground, chest, seat = at["ground"], at["chest"], at["seat"]
    on = lambda m, *q: (m @ np.array([*q, 1.0]))[:3]
    with f.frame(ground):
        PERCH(f, p)
    # Tail
    way = [on(seat, 0.3, 0, 0.05)] + [on(ground, *q) for q in p["tail"]]
    a = math.radians(p["point"])
    points = SHEET[:3, 0] * math.cos(a) + SHEET[:3, 1] * math.sin(a)
    way[-1:] = [way[-1], way[-1] + points * 0.02]
    f.tube("imp", curve(way[:-1], 34), [0.13, 0.1, 0.08, 0.07, 0.065], 12)
    tip = np.eye(4)
    flip = 1 if math.cos(a) >= 0 else -1
    tip[:3, 0], tip[:3, 1], tip[:3, 2], tip[:3, 3] = points, np.cross(SHEET[:3, 2], points) * flip, SHEET[:3, 2], way[-2] + points * 0.24
    with f.frame(tip):
        manicule(f)
    # Wings
    for s, m in zip((1, -1), at["wings"]):
        with f.frame(m):
            case(f, s)
    gone = dict(p["spilt"])
    for k, (m, ch, i) in enumerate(sorts_at(at)):
        with f.frame(gone.get(k, m)):
            sort(f, ch, 0.33, "type", "redink" if (k * 7) % 5 == 0 else "ink")
    # Legs
    for s, foot in zip((-1, 1), p["feet"]):
        hip, sole = on(seat, -0.02, s * 0.2, 0.02), on(ground, *foot)
        ankle = sole + ground[:3, :3] @ v(0.1, 0, 0.16)
        knee, ankle = bent(hip, ankle, 0.74, 0.72, ground[:3, :3] @ v(-0.7, s * 0.62, 0.75))
        limb(f, "breeches", hip, knee, 0.22, 0.17)
        f.ball("breeches", knee, 0.175, 16)
        cut = knee + (ankle - knee) * 0.3
        limb(f, "breeches", knee, cut, 0.17, 0.19)
        limb(f, "imp", cut, ankle, 0.1, 0.075)
        with f.frame(move(*sole), ground @ move(*-ground[:3, 3]), turn("z", s * -16)):
            f.ball("imp", (-0.1, 0, 0.1), (0.3, 0.15, 0.1), 18)
            f.ball("imp", (0.12, 0, 0.12), (0.12, 0.11, 0.12), 12)
            for i, y in enumerate((-0.12, 0.0, 0.12)):
                f.ball("imp", (-0.38 + 0.03 * abs(i - 1), y, 0.08), (0.11, 0.075, 0.075), 12)
    # Trunk and apron
    with f.frame(chest):
        f.ball("breeches", (0.0, 0, 0.04), (0.34, 0.34, 0.26), 20)
        f.tube("shirt", [(0.0, 0, 0.08), (0.02, 0, 0.35), (0.0, 0, 0.7), (-0.03, 0, 0.92), (-0.06, 0, 1.02)], [0.32, 0.35, 0.38, 0.34, 0.16], 22)
        f.tube("kerchief", curve([(-0.05 + 0.24 * math.cos(t), 0.26 * math.sin(t), 0.98 + 0.05 * math.cos(t)) for t in np.linspace(0, TAU, 14)[:-1]],
                                 26, closed=True), 0.085, 10)
        for s in (-1, 1):
            spike(f, "kerchief", (-0.3, 0.02 * s, 0.96), (-0.46, 0.13 * s, 0.72), 0.07, (-0.04, 0, 0), flat=0.5, segs=8)
    bib = [on(chest, -0.36, 0, 0.84), on(chest, -0.42, 0, 0.55), on(chest, -0.42, 0, 0.2), on(seat, -0.5, 0, 0.0), on(seat, -0.56, 0, -0.3),
           on(seat, -0.52, 0, -0.52)]
    side = seat[:3, 1]
    f.ribbon("canvas", curve(bib, 18), [0.42, 0.5, 0.62, 0.66, 0.7], 0.03, side=side)
    for s in (-1, 1):
        f.tube("canvas", curve([on(chest, -0.35, s * 0.2, 0.84), on(chest, -0.22, s * 0.27, 1.0), on(chest, 0.1, s * 0.24, 0.98)], 8), 0.028, 6)
    # Arms
    for k, s in enumerate((-1, 1)):
        root, to = on(chest, -0.03, s * 0.36, 0.86), at["hands"][k]
        elbow, to = bent(root, to, 0.62, 0.62, ground[:3, :3] @ v(0.35, s * 0.7, -0.75))
        f.ball("shirt", root, 0.19, 16)
        limb(f, "shirt", root, elbow, 0.17, 0.15)
        f.ball("shirt", elbow, 0.15, 14)
        roll = elbow + (to - elbow) * 0.2
        with f.frame(aim(roll, to - elbow)):
            f.lathe("cuff", [(0.08, -0.08), (0.165, -0.08), (0.175, 0.0), (0.16, 0.08), (0.08, 0.08)], 16)
        limb(f, "imp", elbow, to, 0.1, 0.07)
        turned_by = math.radians(p["palm"][k])
        if k == 0 and HELD:
            # A fist about the handle
            rod = rod_in(to, *p["held"])
            m = aim(to - np.cross(rod[:3, 0], -rod[:3, 2]) * 0.22 + rod[:3, 2] * 0.1, -rod[:3, 2], np.cross(rod[:3, 0], -rod[:3, 2]))
            with f.frame(rod @ scale(1, 1, -1)):
                HELD(f, p)
        elif k == 0:
            # The palm is up, to catch what comes down
            fwd = unit((to - elbow) * v(1, 1, 0) + 1e-6)
            m = aim(to, v(0, 0, 1) * math.cos(turned_by) + fwd * math.sin(turned_by), fwd)
        else:
            rod = at["stick"]
            m = aim(to - rod[:3, 1] * 0.06, rod[:3, 1], rod[:3, 0])
        with f.frame(m):
            hand(f, "imp", p["grip"][k], 1.15)
    with f.frame(at["stick"] @ scale(1, 1, -1)):
        TOOL(f, p)
    # Head
    with f.frame(at["skull"]):
        off, deg = head(f, p)
    lid = at["skull"] @ move(0.04, 0.02, 0.36) @ turn("x", -9) @ turn("y", 7)
    with f.frame(move(*off), lid, turn("x", deg)):
        HAT(f)
    # The word
    for k, (m, size) in enumerate(p["letters"] or juggled(p, at)):
        with f.passing(m, scale(max(size, NONE))):
            sort(f, WORD[k], 1.0, "type2", "ink")
    # Where it hits: short strokes round the first letter
    far = p["flash"]
    for a in (100, 135, 165, 195, 225, 260):
        w = v(math.cos(math.radians(a)) * 0.6, math.sin(math.radians(a)))
        with f.frame(move(*seen(*p["spark"])), SHEET, scale(1 if far else NONE)):
            line(f, "flash", [w * (0.44 + 0.16 * far), w * (0.5 + 0.3 * far)], 0.07)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """Three letters go round: up from the free hand, down into the stick, and back. The hands give a little at every catch, and the tail
    sways. The wings hardly move: with 28 letters in them they would draw the eye."""
    w = i / 24 * TAU
    beat = math.sin(3 * w)
    x, y, z = REST["near"]
    a, b, c = REST["far"]
    (s0, r0), (s1, r1) = REST["wings"]
    late = math.sin(w - 0.8)
    shut = {9: 0.6, 10: 1.0, 11: 0.5}.get(i)
    return dict(
        toss=i / 24, near=(x, y, z + 0.05 * beat), far=(a, b, c + 0.035 * math.sin(3 * w + 2)), stick=(16 + 2.5 * math.sin(3 * w + 2), 0.0),
        head=(1.5 * math.sin(w), math.sin(w + 1), 1.2 * math.sin(w)), gaze=(0.6 + 0.2 * math.cos(w), 0.15 + 0.4 * math.sin(3 * w + 1)),
        wings=((s0, r0 + 0.7 * late), (s1, r1 + 0.7 * late)), point=REST["point"] + 7 * math.sin(w - 1.6),
        lids=REST["lids"] if shut is None else (shut, shut))


START = {**REST, **idle(0)}


def act(i, poses, start=START, **fixed):
    return {**start, **play(i, start, poses, **fixed)}


def lay(right, deep, up, roll, size):
    """A letter that faces the viewer, by its place on the picture."""
    return move(*seen(right, deep, up)) @ SHEET @ turn("z", roll), size


def played(k):
    """Where letter `k` is in the first pose, as numbers that `lay` takes."""
    m, size = juggled(START, frames_of(START))[k]
    x = SHEET[:3, :3].T @ m[:3, 0]
    return float(m[:3, 3] @ RIGHT), float(m[:3, 3] @ DEEP), float(m[2, 3]), math.degrees(math.atan2(x[1], x[0])), size


def between(a, b, q):
    """A letter on its way from one frame to another."""
    (m, s0), (n, s1) = a, b
    q = min(max(q, 0.0), 1.0)
    q = q * q * (3 - 2 * q)
    x, y = unit(m[:3, 0] * (1 - q) + n[:3, 0] * q), m[:3, 1] * (1 - q) + n[:3, 1] * q
    z = unit(np.cross(x, y))
    out = np.eye(4)
    out[:3, 0], out[:3, 1], out[:3, 2], out[:3, 3] = x, np.cross(z, x), z, m[:3, 3] * (1 - q) + n[:3, 3] * q
    return out, s0 * (1 - q) + s1 * q


def hit(i):
    """His cap jumps and he loses a letter. He puts his foot on it and looks as if nothing had happened, then flips it up again."""
    ow = dict(at=(0.3, 0, 0.12), lean=-4.0, head=(6.0, -16.0, -10.0), lids=(0.0, 0.0), brows=(-16.0, -22.0), gaze=(0.3, -0.2), grin=0.0,
              hat=(0.1, 0.55, -14.0),
              near=(-1.05, -0.95, 1.95), far=(-0.7, 0.9, 1.7), stick=(46.0, 0.0), wings=((26.0, 48.0), (6.0, 52.0)), point=100.0, grip=(0.0, 1.0),
              tail=CLOSE)
    seek = dict(at=(0.14, 0, -0.04), lean=34.0, head=(-4.0, 20.0, 8.0), lids=(0.05, 0.05), brows=(-6.0, -14.0), gaze=(0.3, -0.9), grin=0.25,
                hat=(0.05, 0.12, 6.0),
                near=(-1.2, -0.75, 1.3), far=(-0.82, 0.7, 1.3), stick=(24.0, 0.0), wings=((46.0, 16.0), (-14.0, 22.0)), point=200.0, grip=(0.1, 1.0),
                tail=CLOSE)
    stamp = dict(at=(0.06, 0, 0.0), lean=14.0, head=(24.0, -14.0, 12.0), lids=(0.08, 0.12), brows=(-14.0, -20.0), gaze=(-0.95, 0.35), grin=0.05,
                 hat=(0.0, 0.0, 0.0),
                 near=(-0.9, -0.8, 0.95), far=(-0.84, 0.64, 1.18), stick=(14.0, 0.0), wings=((40.0, 24.0), (-8.0, 32.0)), point=190.0)
    on, still = tuple(seen(-0.62, -0.95, 0.36)), (-0.42, 0.62, 0.0)
    feet = through([(0, REST["feet"]), (1.4, ((-0.3, -0.62, 0.1), (-0.36, 0.62, 0.06))), (2.8, ((-0.9, -0.4, 0.75), still)), (4, (on, still)),
                    (5.2, (on, still)),
                    (6, (tuple(seen(-0.75, -1.0, 0.62)), still)), (7, REST["feet"])], i)
    e, r, o = played(0), played(4), played(3)
    down = (-0.84, -1.12, 0.21, 90.0, 0.42)
    ways = {
        0: [(0, e), (1.5, (-1.0, -1.2, 2.5, 60.0, 0.42)), (3, (-0.95, -1.3, 2.75, 150.0, 0.42)), (5, (-0.75, -1.3, 1.7, 330.0, 0.42)),
            (7, (*e[:3], 360.0, e[4]))],
        3: [(0, o), (1.4, (-1.6, -1.0, 3.3, -80.0, 0.42)), (3, down), (5.4, down), (6.2, (-1.4, -1.1, 1.9, 40.0, 0.42)), (7, o)],
        4: [(0, r), (1.5, (-2.1, -0.8, 2.9, -50.0, 0.42)), (3, (-2.2, -0.8, 3.0, -120.0, 0.42)), (5, (-1.95, -0.7, 2.3, -300.0, 0.42)),
            (7, (*r[:3], r[3] - 360.0, r[4]))]}
    p = act(i, [(0, {}), (1.3, ow), (2.8, seek), (4, stamp), (5.2, stamp), (7, {})], feet=feet)
    if 0 < i < 7:
        rest = juggled(p, frames_of(p))
        p["letters"] = tuple(lay(*through(ways[k], i)) if k in ways else rest[k] for k in range(5))
    return p


GAP, BIG = 0.6, 0.6  # the word as it arrives
CLOSE = ((0.75, 0.0, 0.2), (1.3, -0.65, 0.02), (1.85, -1.2, 0.2), (1.85, -1.3, 0.72))  # the tail drawn in


def strike(i):
    """The three letters drop into the stick beside the others. He jumps, swings the line over his head, and it arrives as a word."""
    catch = dict(at=(0.05, 0, -0.06), hip=(0.16, 0.0, 0.5), lean=34.0, head=(-6.0, 4.0, 4.0), lids=(0.4, 0.45), brows=(24.0, 8.0), gaze=(0.8, 0.2),
                 grin=1.1,
                 near=(-1.3, -0.5, 0.95), far=(-0.86, 0.62, 0.95), stick=(6.0, 0.0), wings=((50.0, 6.0), (-18.0, 12.0)), point=165.0)
    wind = dict(at=tuple(seen(0.32, 0, 0.7)), hip=(0.12, 0.0, 0.72), lean=2.0, twist=24.0, head=(-22.0, -6.0, -8.0), lids=(0.2, 0.2),
                brows=(22.0, 10.0), gaze=(1.0, 0.0),
                grin=1.1, near=(-1.25, -0.5, 1.75), far=tuple(seen(-1.02, -0.3, 1.95)), stick=(104.0, 0.0), wings=((30.0, 50.0), (0.0, 54.0)),
                point=185.0, grip=(0.7, 1.0), tail=CLOSE,
                feet=((-0.36, -0.5, 0.1), (-0.1, 0.5, 0.16)))
    throw = dict(at=tuple(seen(0.2, 0, 1.0)), hip=(0.05, 0.0, 0.74), lean=40.0, twist=-16.0, head=(-10.0, 0.0, 6.0), lids=(0.1, 0.1),
                 brows=(24.0, 14.0), gaze=(1.0, -0.2),
                 grin=1.2, near=(-0.5, -1.1, 1.0), far=tuple(seen(-1.0, 0.1, 1.42)), stick=(-14.0, 0.0), wings=((44.0, 4.0), (-14.0, 8.0)),
                 point=176.0, grip=(0.5, 1.0),
                 feet=((0.35, -0.5, 0.2), (0.45, 0.45, 0.35)), hat=(0.06, 0.1, -6.0), tail=CLOSE)
    gloat = {**throw, "at": tuple(seen(0.2, 0, 0.92)), "stick": (-30.0, 0.0), "wings": ((40.0, 22.0), (-10.0, 28.0)), "lean": 34.0,
             "hat": (0.0, 0.0, 0.0)}
    land = dict(at=(0.06, 0, 0.0), hip=(0.14, 0.0, 0.52), lean=36.0, head=(0.0, 4.0, 4.0), grin=1.1, wings=((44.0, 40.0), (-12.0, 46.0)),
                near=(-1.36, -0.45, 0.9), stick=(10.0, 0.0),
                far=(-0.86, 0.62, 1.05), brows=(12.0, -6.0), point=140.0)
    p = act(i, [(0, {}), (2.6, catch), (5, wind), (6.7, throw), (8.4, gloat), (11, land), (13, {})], flash={7: 0.35, 8: 0.9}.get(i, 0.0))
    if 0 < i < 13:
        at = frames_of(p)
        line_ = [(at["stick"] @ move(SLOT[k], 0.175, 0.0) @ scale(-1, 1, 1), 0.31) for k in range(5)]
        now = juggled(p, at)
        out = []
        for k in range(5):
            goal = lay(-2.96 + GAP * k, -1.3, 1.9 + (0.03 if k % 2 else -0.03), (4, -3, 3, -4, 3)[k], BIG)
            if i <= 5:
                w = between(now[k], line_[k], (i - 0.1 * k) / 2.4) if k in TOSSED else line_[k]
            elif i == 6:
                w = lay(-1.75 + 0.36 * k, -0.9, 3.55 - 0.1 * (k - 1.2) ** 2, 60 - 30 * k, 0.46)
            elif i <= 8:
                w = goal if i == 7 else lay(-2.9 + GAP * k, -1.3, 1.92 + 0.1 * math.sin(2.6 * k), (-9, 7, -6, 8, -7)[k], BIG)
            elif i <= 10:
                # It comes down in pieces
                t = (i - 8) / 2.6
                w = lay(-2.85 + GAP * k * (1 + 0.1 * t), -1.3, max(1.9 + 1.0 * t - 3.6 * t * t - 0.12 * (k % 2), 0.3),
                        (-9, 7, -6, 8, -7)[k] + (70, -110, 90, -60, 120)[k] * t,
                        BIG * (1 - 0.55 * t))
            else:
                # New ones are up already
                home = juggled(START, frames_of(START))[k] if k in TOSSED else line_[k]
                source = (move(*(at["hands"][0] + v(0, 0, 0.25))) @ SHEET, 0.12) if k in TOSSED else (line_[k][0], 0.04)
                w = between(source, home, (i - 10.2) / 2.4)
            out.append(w)
        p["letters"] = tuple(out)
    return p


COUNT = 2 * len(places())


def fallen(k, n=COUNT):
    """Where sort `k` ends in the heap: right, deep and up on the picture, and how it is turned."""
    rng = np.random.default_rng(40 + k)
    layers = ((int(n * 0.56), 2.45, 0.17), (int(n * 0.28), 1.6, 0.46), (n, 0.85, 0.72))
    j, first = (k * 13) % n, 0
    for count, wide, up in layers:
        if j < first + count:
            count = min(count, n - first)
            q = (j - first + 0.5) / count * 2 - 1
            return q * wide + rng.uniform(-0.08, 0.08), -1.25 + 0.3 * up + (0.5 if (j - first) % 2 else 0.0) + 0.1 * abs(q), up + rng.uniform(-0.02,
                                                            0.04), rng.uniform(-170, 170)
        first += count


def toppling(i, start=START):
    """The boy without his letters: he wavers, sits down hard, and the cases come down on both sides of him."""
    ow = dict(at=(0.26, 0, 0.1), lean=-8.0, head=(6.0, -16.0, -10.0), lids=(0.0, 0.0), brows=(-16.0, -22.0), gaze=(0.0, 0.3), grin=0.0,
              hat=(0.08, 0.4, -10.0),
              near=(-1.0, -1.0, 1.95), far=(-0.6, 1.0, 1.8), stick=(50.0, 0.0), wings=((24.0, 50.0), (8.0, 54.0)), point=100.0, grip=(0.0, 1.0),
              tail=CLOSE)
    waver = dict(at=tuple(seen(-0.1, 0.2, 0.04)), lean=30.0, twist=-14.0, head=(-6.0, 14.0, 12.0), lids=(0.0, 0.0), brows=(-18.0, -22.0),
                 gaze=(0.6, -0.7), grin=0.0, hat=(0.04, 0.1, 10.0),
                 near=(-0.7, -1.2, 1.5), far=(-0.5, 1.1, 1.45), stick=(-10.0, 0.0), wings=((40.0, 8.0), (-10.0, -4.0)), point=140.0, grip=(0.0, 1.0),
                 tail=CLOSE,
                 feet=((-0.5, -0.62, 0.0), (-0.2, 0.62, 0.22)))
    back = dict(at=tuple(seen(-0.3, 0.6, 0.05)), hip=(0.2, 0.0, 0.5), lean=-26.0, twist=6.0, head=(4.0, -12.0, -10.0), lids=(0.0, 0.0),
                brows=(-18.0, -22.0), gaze=(0.0, 0.9), grin=0.0,
                hat=(0.35, 0.75, -30.0), near=(-0.6, -1.0, 1.9), far=(-0.4, 1.0, 1.8), stick=(70.0, 0.0), wings=((34.0, 30.0), (-4.0, 22.0)),
                point=110.0, grip=(0.0, 0.6), tail=CLOSE,
                feet=((-0.8, -0.55, 0.3), (-0.7, 0.55, 0.4)))
    thud = dict(at=tuple(seen(-0.25, 0.9)), hip=(0.2, 0.0, 0.24), lean=-10.0, twist=0.0, head=(8.0, 10.0, 8.0), lids=(0.9, 0.9), brows=(-12.0, -14.0),
                gaze=(0.0, 0.0), grin=0.0,
                hat=(0.6, 1.0, -70.0), near=(-0.35, -1.05, 0.5), far=(-0.3, 1.0, 0.45), stick=(4.0, 0.0), wings=((60.0, -9.0), (-34.0, -2.0)),
                point=60.0, grip=(0.1, 0.4),
                feet=((-1.05, -0.5, 0.06), (-1.0, 0.55, 0.06)), tail=((0.7, 0.05, 0.14), (1.15, -0.5, 0.12), (1.3, -1.3, 0.8), (1.25, -1.4, 1.5)))
    sit = {**thud, "lean": -4.0, "head": (10.0, 4.0, 14.0), "lids": (0.1, 0.2), "gaze": (0.4, 0.8), "wings": ((56.0, 1.0), (-30.0, 6.0)),
           "slump": (16.0, 10.0), "point": 100.0, "grin": 0.1}
    end = {**thud, "lean": 22.0, "slump": (58.0, 46.0), "head": (8.0, 20.0, 20.0), "lids": (1.02, 1.02), "brows": (-6.0, -6.0),
           "wings": ((60.0, -7.0), (-34.0, 0.0)), "point": 200.0, "grin": 0.0,
           "tail": ((0.7, 0.05, 0.14), (1.15, -0.5, 0.12), (1.35, -1.3, 0.7), (1.35, -1.45, 1.2))}
    return act(i, [(0, {}), (1.4, ow), (3, waver), (5, back), (7, thud), (9, sit), (11.4, sit), (13, end), (15, end)], start)


def lifted(p, lift):
    """The pose on something as high as `lift`."""
    if not lift:
        return p
    x, y, z = p["at"]
    return {**p, "at": (x, y, z + lift)}


def fall(i, lift=0.0):
    """He is pied, as printers say: he goes down with both his cases, and all that was in order lies in a heap. The last letter hits his head."""
    p = lifted(toppling(i), lift)
    spilt = []
    for k in range(COUNT):
        t0 = 2.2 + 4.8 * ((k * 17) % COUNT) / COUNT
        if i <= t0:
            continue
        m = sorts_at(frames_of(lifted(toppling(t0), lift)))[k][0]
        right, deep, up, roll = fallen(k)
        # In front of what he sits on, if there is something
        deep, up = deep - 0.66 * lift, up + 0.36 * lift
        end = lay(right, deep, up, roll, 1.0)[0]
        q = min((i - t0) / 2.6, 1.0)
        w, _ = between((m, 1.0), (end, 1.0), q)
        w[:3, 3] = m[:3, 3] * (1 - q) + end[:3, 3] * q
        w[2, 3] = m[2, 3] + (up - m[2, 3]) * q * q + 0.5 * q * (1 - q)
        spilt.append((k, w))
    p["spilt"] = tuple(spilt)
    if i:
        # The cap sails off and comes to lie on the heap
        p["hat"] = through([(0, START["hat"]), (1.4, (0.08, 0.4, -10.0)), (3, (0.04, 0.1, 10.0)), (5, (0.35, 0.8, -30.0)), (7, (0.9, 1.5, -100.0)),
                            (9, (1.3, 0.3, -150.0)),
                            (11, (1.35, -1.12 - lift, -186.0)), (15, (1.35, -1.12 - lift, -186.0))], i)
        skull = frames_of(p)["skull"][:3, 3]
        top = float(skull[2]) + 0.9
        x, y = float(skull @ RIGHT), float(skull @ DEEP)
        o = played(3)
        ways = {0: [(0, played(0)), (1.5, (-1.1, -1.2, 2.6, 80.0, 0.42)), (5, (-1.5, -1.25, 0.22, 200.0, 0.42)),
                    (15, (-1.5, -1.25, 0.21, 200.0, 0.42))],
                1: [(0, played(1)), (1.5, (-1.9, -0.6, 2.2, 40.0, 0.36)), (5.5, (-2.35, -1.2, 0.22, 170.0, 0.42)),
                    (15, (-2.35, -1.2, 0.21, 170.0, 0.42))],
                2: [(0, played(2)), (1.5, (-1.6, -0.6, 2.3, -40.0, 0.36)), (6, (-1.95, -1.25, 0.22, -80.0, 0.42)),
                    (15, (-1.95, -1.25, 0.21, -80.0, 0.42))],
                4: [(0, played(4)), (1.5, (-2.2, -0.9, 2.8, -90.0, 0.42)), (5.8, (-0.95, -1.28, 0.22, -160.0, 0.42)),
                    (15, (-0.95, -1.28, 0.21, -160.0, 0.42))],
                # O goes up out of the picture's middle and comes back when all seems over
                3: [(0, o), (1.5, (-1.4, -1.0, 3.7, -120.0, 0.42)), (4, (-0.6, -0.8, 3.9, -300.0, 0.42)), (9.5, (x, y - 0.1, 3.6, -700.0, 0.42)),
                    (12.4, (x, y - 0.1, top, -720.0, 0.42)),
                    (13.4, (x - 0.3, y - 0.5, top + 0.12, -690.0, 0.42)), (15, (-0.45, -1.3, 0.24, -540.0, 0.42))]}
        up = lift * max(1 - i / 4, 0.0)
        p["letters"] = tuple(lay(r, d - 0.6 * (lift - up), u + up + 0.3 * (lift - up), a, size) for r, d, u, a, size in (through(ways[k], i) for k in range(5)))
    return p


def entry(TOOL, PERCH, HELD=None, HAT=cap, CLIPS=None, room=(50, 10, 14), **stuffs):
    return dict(make=functools.partial(devil, TOOL, PERCH, HELD, HAT), clips=CLIPS or dict(idle=idle, hit=hit, strike=strike, fall=fall), room=room,
                **VIEW, stuffs={**STUFF, **stuffs})


# ---------------------------------------------------------------------------------------------------------------------
# The imposing stone: he stands on the slab where pages are made up, holds a locked page before him and has the mallet for its wedges
# ---------------------------------------------------------------------------------------------------------------------
STONE = 0.6  # how high the slab is
# What is locked up in the page, from the top down: what it is, its middle and its size, in the frame of the page. The word goes into the gap.
WORDLINE, WORDSIZE = 0.44, 0.4
LOCKED = [("wood", 0.0, 0.73, 1.98, 0.13), ("lead", 0.0, 0.205, 1.98, 0.05)]
LOCKED += [(ch, -0.84 + 0.28 * i, 0.03, 0.28, 0.28) for i, ch in enumerate("PROOFED")] + [(ch, -0.84 + 0.28 * i, -0.26, 0.28, 0.28) for i, ch in
                                                                                      enumerate("ERRATA&")]
LOCKED += [("wood2", 0.0, -0.45, 1.98, 0.08)] + [("quoin", x, -0.58, 0.5, 0.17) for x in (-0.66, 0.0, 0.66)] + [("wood", 0.0, -0.74, 1.98, 0.12)]


def page_frame(p, at=None):
    """The frame of the page he holds: x to the right as it is read, y up, z toward the reader."""
    if p.get("page") is not None:
        return p["page"]
    return (at or frames_of(p))["stick"] @ scale(-1, 1, 1) @ move(0, 0, 0.18) @ scale(p.get("grow", 1.0))


def locked(p, hops=(0.0,) * 5, tilts=(0.0,) * 5):
    """The pose with the word in its line; `hops` is how far each letter has jumped out."""
    page = page_frame(p)
    big = np.linalg.norm(page[:3, 0])
    return {**p, "letters": tuple((page @ move(WORDSIZE * (k - 2), WORDLINE + 0.4 * h, 0.03 + h) @ turn("z", t) @ scale(1 / big), WORDSIZE * big)
                                  for k, (h, t) in enumerate(zip(hops, tilts)))}


def piece(f, kind, wide, high):
    if kind == "quoin":
        # A pair of wedges that are driven against each other
        for s in (-1, 1):
            w, h = wide / 2, high / 2
            f.plate("gilt", [(s * -w, s * h), (s * w, s * h), (s * w, s * -h * 0.75), (s * -w, s * h * 0.55)][:: s], -0.08, 0.1)
        f.block("dark", (0.1, 0.03, 0.02), (0, 0, 0.1))
    elif kind in ("wood", "wood2", "lead"):
        f.block({"wood": "furniture", "wood2": "furniture", "lead": "lead"}[kind], (wide, high, 0.2), bevel=0.01)
    else:
        sort(f, kind, wide, "lead", "ink")


def forme(f, p):
    """An iron chase with a page wedged into it, face to the reader."""
    gone = dict(p.get("pied", ()))
    with f.frame(np.linalg.inv(f.at), page_frame(p)):
        w, h, b = 1.0, 0.8, 0.17
        with f.frame(scale(1 if p.get("full", True) else NONE)):
            f.block("tray", (2 * w, 2 * h, 0.06), (0, 0, -0.02))
        for s in (-1, 1):
            f.block("chase", (b, 2 * h + 2 * b, 0.26), (s * (w + b / 2), 0, 0), bevel=0.035)
            f.block("chase", (2 * w, b, 0.24), (0, s * (h + b / 2), 0), bevel=0.03)
        for x in (-1, 1):
            for y in (-1, 1):
                with f.frame(move(x * (w + b / 2), y * (h + b / 2), 0.13)):
                    f.lathe("gilt", [(0.055, 0.0), (0.05, 0.03), (0.01, 0.035)], 10)
        for k, (kind, x, y, wide, high) in enumerate(LOCKED):
            here = move(x, y, 0.02)
            if k in gone:
                here = np.linalg.inv(f.at) @ gone[k]
            with f.frame(here):
                piece(f, kind, wide, high)


def stone(f, p):
    """The slab on its cabinet. It stays where it is when he jumps."""
    with f.frame(np.linalg.inv(f.at), move(-0.12, 0.0, 0.0)):
        f.block("case", (1.36, 1.9, 0.36), (0, 0, 0.26), bevel=0.02)
        f.block("case", (1.46, 2.0, 0.09), (0, 0, 0.05), bevel=0.02)
        f.block("marble", (1.6, 2.16, 0.16), (0, 0, STONE - 0.08), bevel=0.03)
        for y in (-0.47, 0.47):
            f.block("case2", (0.04, 0.84, 0.25), (-0.69, y, 0.27), bevel=0.015)
            f.ball("gilt", (-0.74, y, 0.27), 0.06, 10)
        f.block("case2", (1.16, 0.04, 0.25), (0, -0.96, 0.27), bevel=0.015)
        f.ball("gilt", (0, -1.01, 0.27), 0.06, 10)


def mallet(f, p):
    """The mallet that drives the wedges home: x runs along the handle."""
    f.tube("furniture", [(-0.22, 0, 0), (0.1, 0, 0), (0.62, 0, 0)], [0.055, 0.06, 0.05], 12)
    f.block("maple", (0.42, 0.62, 0.4), (0.74, 0, 0), bevel=0.05)
    for y in (-0.22, 0.22):
        f.block("gilt", (0.44, 0.05, 0.42), (0.74, y, 0), bevel=0.02)


FORME = {
    **REST, "at": (0.0, 0.0, STONE), "far": (-1.5, 0.6, 0.37), "stick": (5.0, 24.0), "near": (-1.02, -0.92, 0.5), "held": (118.0, 0.0),
    "lids": (0.1, 0.2), "gaze": (0.7, 0.1), "head": (0.0, 0.0, 0.0), "spark": (-2.55, -1.9, 2.5),
    "tail": ((0.75, 0.0, 0.1), (1.5, -0.8, -0.2), (2.2, -1.5, -0.3), (2.2, -1.62, 0.2)),
}


def tapped(i, hits, high):
    """How far each letter of the word jumps after the blows at `hits`, one after the other from the right."""
    out = []
    for k in range(5):
        h = 0.0
        for at in hits:
            t = (i - at - 0.35 * (4 - k)) / 2.6
            h += high * math.sin(math.pi * t) if 0 < t < 1 else 0.0
        out.append(h)
    return tuple(out)


def forme_idle(i):
    """He drives the wedges home, two blows and a look at the hero, and the word hops in its line."""
    w = i / 24 * TAU
    swing = through([(0, 118.0), (3, 140.0), (5, 84.0), (7.5, 122.0), (9, 82.0), (12, 112.0), (16, 121.0), (20, 116.0), (24, 118.0)], i)
    x, y, z = FORME["near"]
    push = (118.0 - swing) / 36
    a, b, c = FORME["far"]
    jolt = {5: 0.5, 6: 0.25, 9: 0.6, 10: 0.3}.get(i, 0.0)
    shut = {17: 0.6, 18: 1.0, 19: 0.5}.get(i)
    down = through([(0, 0.0), (3, 0.8), (9, 1.0), (13, 0.0), (24, 0.0)], i)
    (s0, r0), (s1, r1) = FORME["wings"]
    late = math.sin(w - 0.8)
    p = {**FORME, "near": (x - 0.24 * max(push, 0.0), y - 0.03 * push, z + 0.03 * math.sin(w)), "held": (swing, 0.0),
         "far": (a, b, c), "stick": (FORME["stick"][0] + 1.6 * jolt, FORME["stick"][1]),
         "head": (1.5 * math.sin(w) + 6 * down, 5 * down + math.sin(w), 3 * down), "gaze": (0.75 - 0.35 * down, 0.1 - 0.75 * down),
         "wings": ((s0, r0 + 0.8 * late), (s1, r1 + 0.8 * late)), "point": FORME["point"] + 7 * math.sin(w - 1.6)}
    p["lids"] = FORME["lids"] if shut is None else (shut, shut)
    return locked(p, tapped(i, (5, 9), 0.16))


FORMED = {**FORME, **{k: q for k, q in forme_idle(0).items() if k != "letters"}}


def near_to(p, *place):
    """A place on the picture as one on the ground he stands on."""
    return tuple(seen(*place) - v(*p["at"]))


def forme_hit(i):
    """The word jumps out of its line. He ducks behind the page, and one look over the edge later all is as it was."""
    back = {"at": tuple(seen(0.14, 0.2, STONE + 0.05))}
    ow = dict(back, lean=4.0, head=(6.0, -14.0, -10.0), lids=(0.0, 0.0), brows=(-16.0, -22.0), gaze=(0.3, -0.2), grin=0.0, hat=(0.1, 0.5, -14.0),
              far=near_to(back, -1.15, -0.72, 1.16), stick=(-14.0, 18.0), near=(-0.7, -1.1, 1.3), held=(128.0, 0.0), wings=((26.0, 46.0), (6.0, 50.0)),
              point=100.0, tail=CLOSE)
    low = {"at": tuple(seen(-0.25, 0.5, STONE))}
    duck = dict(low, hip=(0.12, 0.0, 0.36), lean=30.0, head=(-4.0, 6.0, 0.0), lids=(0.0, 0.0), brows=(-10.0, -16.0), gaze=(0.7, 0.3), grin=0.0,
                hat=(0.0, 0.08, 4.0), far=near_to(low, -1.2, -0.75, 1.02), stick=(8.0, 20.0), near=near_to(low, 0.15, -1.2, 1.25), held=(128.0, 0.0),
                wings=((56.0, 6.0), (-22.0, 14.0)), point=196.0)
    p = act(i, [(0, {}), (1.3, ow), (3.2, duck), (4.8, duck), (7, {})], FORMED)
    h = through([(0, 0.0), (1.3, 0.5), (3.6, 0.0), (7, 0.0)], i)
    return locked(p, [h * q for q in (1.0, 0.6, 1.1, 0.5, 0.8)], [h * q for q in (40, -50, 30, -36, 60)])


def forme_strike(i):
    """He crouches behind the page, leaps, and prints its word on whoever stands before it."""
    low = {"at": tuple(seen(0.2, 0.3, STONE - 0.02))}
    crouch = dict(low, hip=(0.12, 0.0, 0.46), lean=34.0, head=(-6.0, 2.0, 4.0), lids=(0.4, 0.45), brows=(24.0, 8.0), gaze=(1.0, 0.1), grin=1.1,
                  far=near_to(low, -0.98, -0.75, 1.0), stick=(12.0, 30.0), near=(-0.55, -1.0, 0.7), held=(150.0, 0.0),
                  wings=((50.0, 6.0), (-18.0, 12.0)), point=165.0, tail=CLOSE)
    lift = {"at": tuple(seen(0.2, 0.25, STONE + 0.1))}
    heave = dict(lift, far=near_to(lift, -1.3, -0.9, 2.3), stick=(26.0, 22.0), near=(-0.5, -1.0, 1.2), held=(130.0, 0.0), head=(-10.0, -8.0, -4.0),
                 tail=CLOSE)
    up = {"at": tuple(seen(0.22, 0.25, STONE - 0.02))}
    wind = dict(up, hip=(0.16, 0.0, 0.48), lean=12.0, twist=10.0, head=(-10.0, -10.0, -6.0), lids=(0.1, 0.1), brows=(24.0, 12.0), gaze=(1.0, -0.1),
                grin=1.15, far=near_to(up, -0.12, -0.5, 3.86), stick=(-16.0, 8.0), near=(-0.3, -1.0, 1.0), held=(130.0, 0.0),
                wings=((36.0, 40.0), (-4.0, 44.0)), point=185.0, tail=CLOSE, feet=FORMED["feet"])
    over = {"at": tuple(seen(0.0, 0.2, STONE + 0.6))}
    swing = dict(wind, **over, lean=24.0, far=near_to(over, -1.42, -1.1, 2.95), stick=(18.0, 8.0), grow=1.08, near=(-0.1, -1.1, 1.4),
                 wings=((44.0, 20.0), (-14.0, 26.0)), feet=((0.2, -0.5, 0.16), (0.3, 0.45, 0.25)))
    out = {"at": tuple(seen(-0.34, 0.1, STONE + 0.56))}
    bash = dict(out, hip=(0.05, 0.0, 0.74), lean=42.0, twist=-14.0, head=(-8.0, 2.0, 5.0), lids=(0.05, 0.05), brows=(26.0, 16.0), gaze=(1.0, -0.4),
                grin=1.2, far=near_to(out, -1.46, -1.35, 1.3), stick=(-5.0, 6.0), grow=1.25, near=(0.1, -1.15, 1.35), held=(136.0, 0.0),
                wings=((44.0, 4.0), (-14.0, 10.0)), point=176.0, tail=CLOSE, feet=((0.45, -0.5, 0.2), (0.6, 0.45, 0.35)), hat=(0.06, 0.2, -6.0))
    more = {"at": tuple(seen(-0.3, 0.1, STONE + 0.5))}
    press = dict(bash, **more, far=near_to(more, -1.42, -1.35, 1.36), stick=(-7.0, 4.0), hat=(0.0, 0.0, 0.0), wings=((40.0, 22.0), (-10.0, 28.0)))
    down = {"at": tuple(seen(0.03, 0.1, STONE - 0.02))}
    land = dict(down, hip=(0.14, 0.0, 0.52), lean=32.0, head=(0.0, 4.0, 4.0), grin=1.1, far=near_to(down, -1.4, -0.72, 0.98), stick=(9.0, 22.0),
                near=(-0.95, -0.95, 0.5), held=(124.0, 0.0), wings=((44.0, 38.0), (-12.0, 44.0)), brows=(12.0, -6.0), point=146.0)
    p = act(i, [(0, {}), (2.5, crouch), (3.8, heave), (5.2, wind), (6, swing), (7, bash), (8.4, press), (10.4, land), (12.4, {}), (13, {})], {**FORMED, "grow": 1.0},
            flash={7: 0.35, 8: 0.9}.get(i, 0.0))
    h = {6: 0.05, 7: 0.3, 8: 0.24, 9: 0.12, 10: 0.04}.get(i, 0.0)
    return locked(p, (h, h * 0.7, h, h * 0.7, h), [q * h * 26 for q in (1, -1, 0.7, -0.8, 1)])


FORME_PAGE = ((0, (*(float(q) for q in (v(*FORMED["far"]) @ RIGHT, v(*FORMED["far"]) @ DEEP, FORMED["far"][2] + STONE)), *FORMED["stick"], 0.0)),
              (1.4, (-1.0, -0.85, 1.9, -12.0, 14.0, 0.0)), (3, (-0.55, -1.0, 3.3, 10.0, 6.0, -8.0)), (5, (-0.3, -0.7, 3.5, -8.0, 0.0, -20.0)),
              (6, (-0.2, -0.4, 3.2, -4.0, 0.0, -40.0)), (7.4, (-0.2, 0.1, 1.45, 6.0, 0.0, -34.0)), (9, (-0.18, 0.1, 1.5, 8.0, 0.0, -40.0)),
              (11.4, (-0.18, 0.1, 1.5, 8.0, 0.0, -40.0)), (13, (-0.22, 0.05, 1.36, 13.0, 0.0, -34.0)), (15, (-0.22, 0.05, 1.36, 13.0, 0.0, -34.0)))


def freed(i):
    """The chase in the fall: up over his head, and down round his neck."""
    right, deep, up, roll, toward, tip = through(list(FORME_PAGE), i)
    return rod_in(seen(right, deep, up), roll, toward) @ scale(-1, 1, 1) @ move(0, 0, 0.18) @ turn("x", tip)


def dropped(m, end, i, t0, long=2.6):
    """Something that lets go of `m` at `t0` and falls to `end`."""
    q = min(max((i - t0) / long, 0.0), 1.0)
    w, _ = between((m, 1.0), (end, 1.0), q)
    w[:3, 3] = m[:3, 3] * (1 - q) + end[:3, 3] * q
    w[2, 3] = m[2, 3] + (end[2, 3] - m[2, 3]) * q * q + 0.5 * q * (1 - q)
    return w


def forme_fall(i):
    """The wedges jump out and the page runs out over his head like sand. He sits down, and the empty frame comes to hang round his neck."""
    def boy(t):
        p = toppling(t, {**FORMED, "at": (0.0, 0.0, 0.0)})
        x, y, z = p["at"]
        return {**p, "at": tuple(v(x, y, z + STONE) - RIGHT * through([(0, 0.0), (4, 0.08), (9, 0.08), (12, 0.0)], t))}
    p = boy(i)
    if not i:
        return locked(p)
    p["held"] = through([(0, FORMED["held"]), (1.4, (100.0, 0.0)), (3, (140.0, 0.0)), (5, (110.0, 0.0)), (7, (196.0, 0.0)), (15, (200.0, 0.0))], i)
    p["page"] = freed(i)
    spilt, pied, word = [], [], []
    for k in range(COUNT):
        t0 = 2.6 + 4.6 * ((k * 17) % COUNT) / COUNT
        if i > t0:
            right, deep, up, roll = fallen(k)
            spilt.append((k, dropped(sorts_at(frames_of(boy(t0)))[k][0], lay(right * 1.04, deep - 0.45, up + 0.1, roll, 1.0)[0], i, t0)))
    for k, (kind, x, y, wide, high) in enumerate(LOCKED):
        # The wedges go first, then what they held, from below
        t0 = {"quoin": 0.6}.get(kind, 1.5 + (y + 0.8) * 1.5 + 0.25 * ((k * 5) % 7) / 7)
        if i > t0:
            rng = np.random.default_rng(90 + k)
            small = len(kind) < 2
            right = (-2.6, 0.9, 1.9)[k % 3] if kind == "quoin" else -2.2 + 3.9 * ((k * 7) % 19) / 18 if small else -1.7 + 0.8 * (k % 5)
            end = lay(right, -1.8 + 0.1 * (k % 2), 0.24 + 0.22 * (k % 3), rng.uniform(-150, 150) if small else rng.uniform(-16, 16), 1.0)[0]
            pied.append((k, dropped(freed(t0) @ move(x, y, 0.02), end, i, t0)))
    for k in range(5):
        t0 = 2.0 + 0.3 * ((k * 3) % 5)
        start = freed(min(i, t0)) @ move(WORDSIZE * (k - 2), WORDLINE, 0.03)
        end = lay(-2.2 + 0.72 * k, -1.95, 0.29 + 0.1 * (k % 2), (24, -32, 160, 38, -70)[k], 1.0)[0]
        word.append((dropped(start, end, i, t0, 3.0) if i > t0 else start, WORDSIZE))
    p.update(spilt=tuple(spilt), pied=tuple(pied), full=i < 2, letters=tuple(word))
    p["hat"] = through([(0, FORMED["hat"]), (1.4, (0.08, 0.4, -10.0)), (3, (0.04, 0.1, 10.0)), (5, (0.35, 0.8, -30.0)), (7, (0.9, 1.5, -100.0)),
                        (9, (1.4, 0.4, -150.0)), (11, (1.75, -1.0, -186.0)), (15, (1.75, -1.0, -186.0))], i)
    return p


# ---------------------------------------------------------------------------------------------------------------------
# The wood engraver's: he sits on the block, which lies on its bag of sand, and the word is cut in wood
# ---------------------------------------------------------------------------------------------------------------------
BLOCK = 0.44  # how high he sits


def graver(f, p):
    """A graver as long as a sword: the handle like half a mushroom, a ferrule, and the blade with its slanting face. The letters stand on it."""
    with f.frame(turn("y", 90)):
        f.lathe("maple", [(0.02, -0.46), (0.13, -0.45), (0.2, -0.38), (0.21, -0.29), (0.14, -0.2), (0.085, -0.08), (0.08, 0.06), (0.02, 0.06)], 20)
        f.lathe("gilt", [(0.02, 0.04), (0.095, 0.04), (0.1, 0.1), (0.085, 0.18), (0.02, 0.18)], 18)
    n = 6
    x = np.linspace(0.16, 1.78, n)
    f.tube("steel", [(q, -0.02 + 0.012 * math.sin(math.pi * k / (n - 1)), 0) for k, q in enumerate(x)], [0.05, 0.075, 0.08, 0.08, 0.075, 0.07], 4, smooth=False)
    f.plate("bright", [(1.76, 0.07), (1.78, -0.08), (2.0, -0.1)], 0.1)


def woodblock(f, p):
    """The bag of sand, and on it a block of box wood with a picture cut in its side."""
    with f.frame(np.linalg.inv(f.at), move(-0.15, 0.0, 0.0)):
        f.ball("hide", (0, 0, 0.13), (0.98, 1.24, 0.15), 28)
        f.tube("hide2", curve([(1.0 * math.cos(t), 1.26 * math.sin(t), 0.13) for t in np.linspace(0, TAU, 25)[:-1]], 48, closed=True), 0.028, 8)
        f.block("box", (1.36, 1.96, 0.2), (0, 0, BLOCK - 0.1), bevel=0.02)
        for side in (move(-0.685, 0, BLOCK - 0.1) @ turn("y", -90) @ turn("z", -90), move(0, -0.985, BLOCK - 0.1) @ turn("x", 90)):
            with f.frame(side), f.named("print"):
                wide = 0.86 if side[0, 3] else 0.58
                for y, cut in ((0.055, 0.02), (0.02, 0.03), (-0.02, 0.026), (-0.058, 0.02)):
                    line(f, "cut", [(q * wide, y + 0.011 * math.sin(9 * q + 40 * y)) for q in np.linspace(-1, 1, 15)], cut, 0.004)


def shade(f):
    """An eye shade of green card on a band, with the glass he works through pushed up on it."""
    band = [(0.47 * math.cos(t), 0.5 * math.sin(t), 0.02) for t in np.linspace(0, TAU, 21)[:-1]]
    f.tube("hide2", curve(band, 40, closed=True), 0.06, 8)
    a = np.linspace(105, 255, 13)
    rim = [(0.47 * math.cos(math.radians(t)), 0.5 * math.sin(math.radians(t)), 0.0) for t in a]
    far = [(1.02 * math.cos(math.radians(t)) + 0.08, 0.78 * math.sin(math.radians(t)), -0.1) for t in a]
    pts = rim + far + [(x, y, z - 0.035) for x, y, z in rim + far]
    n = len(a)
    f.add("card2", pts, [t for i in range(n - 1) for t in ((i, i + n, i + 1), (i + 1, i + n, i + n + 1), (i + 2 * n, i + 1 + 2 * n, i + 3 * n),
                                                        (i + 1 + 2 * n, i + 1 + 3 * n, i + 3 * n), (i + n, i + 3 * n, i + n + 1),
                                                        (i + n + 1, i + 3 * n, i + 3 * n + 1))])
    with f.frame(move(-0.42, -0.24, 0.2), turn("z", 30), turn("y", -68)):
        f.lathe("dark", [(0.05, -0.02), (0.16, -0.02), (0.2, 0.2), (0.05, 0.2)], 20)
        f.lathe("gilt", [(0.1, 0.18), (0.21, 0.18), (0.22, 0.25), (0.17, 0.27), (0.1, 0.27)], 20)
        f.ball("lens", (0, 0, 0.22), (0.165, 0.165, 0.08), 18)


def on_block(clip, thrown=()):
    """A clip of the body, up on the block. In the frames `thrown` the word flies a little farther, as the bag needs room as well."""
    def moved(i):
        p, far = clip(i), 0.07 if i in thrown else 0.0
        if p.get("letters"):
            p = {**p, "letters": tuple((move(*seen(-far, 0, BLOCK)) @ m, size) for m, size in p["letters"])}
        return {**lifted({"at": REST["at"], **p}, BLOCK), "spark": (-2.92, -1.2, 1.9 + BLOCK)}
    return moved


def graver_fall(i):
    return {**fall(i, BLOCK), "spark": (-2.92, -1.2, 1.9 + BLOCK)}


STUFF = {
    "imp": stuff((104, 108, 170), (20, 18, 46), 1.0, 0.45),
    "imp2": stuff((126, 128, 188), (20, 18, 46), 1.0, 0.3),
    "nose": stuff((160, 156, 214), (20, 18, 46), 1.0, 0.0, 0.8),
    "blush": stuff((196, 116, 150), (70, 20, 50), 1.0, 0.1, 0.7),
    "cap": stuff((255, 246, 226), (78, 60, 52), 0.8, 0.1),
    "white": stuff((255, 250, 236), (60, 46, 60), 0.8, 0.0, 0.7, True),
    "iris": stuff((255, 170, 44), (120, 60, 8), 1.0, 0.0, 0.6, True),
    "dark": stuff((40, 30, 52), (18, 12, 24), 1.0, 0.0, 0.6),
    "hair": stuff((255, 128, 48), (120, 40, 8), 1.0, 0.25, 0.8),
    "shirt": stuff((222, 66, 58), (80, 10, 18), 1.0, 0.36),
    "kerchief": stuff((92, 176, 164), (12, 56, 56), 1.0, 0.25),
    "cuff": stuff((255, 244, 222), (92, 66, 50), 0.8, 0.15),
    "glove": stuff((255, 246, 228), (74, 56, 60), 0.7, 0.0, 0.9, True),
    "canvas": stuff((240, 214, 164), (92, 62, 30), 1.0, 0.25),
    "breeches": stuff((84, 142, 160), (14, 46, 60), 1.0, 0.4),
    "case": stuff((222, 158, 92), (84, 44, 18), 1.0, 0.35),
    "case2": stuff((196, 128, 76), (76, 38, 16), 1.0, 0.0, 0.7),
    "tray": stuff((120, 62, 66), (44, 14, 24), 1.0, 0.3, 0.7),
    "horn": stuff((255, 226, 168), (92, 60, 24), 1.0, 0.15, 0.8),
    "type": stuff((255, 240, 204), (90, 64, 36), 0.9, 0.0, 0.7),
    "type2": stuff((255, 214, 104), (104, 60, 8), 1.0, 0.0, 0.8, True),
    "flash": stuff((255, 236, 170), (150, 90, 20), 1.0, 0.0, 0.8, True),
    "redink": stuff((206, 40, 46), (76, 8, 18), 1.0, 0.0, 0.6),
}

FOES = {
    "devil": entry(stick, floor),
    "devil_forme": entry(
        forme, stone, mallet, CLIPS=dict(idle=forme_idle, hit=forme_hit, strike=forme_strike, fall=forme_fall), room=(36, 10, 14), chase=stuff((150, 168, 186), (24, 32, 52), 1.0, 0.3),
        lead=stuff((206, 212, 216), (40, 44, 62), 1.0, 0.0, 0.7), furniture=stuff((196, 116, 70), (76, 32, 14), 1.0, 0.25, 0.8),
        marble=stuff((250, 244, 230), (70, 66, 84), 0.7, 0.1), maple=stuff((255, 214, 140), (104, 64, 22), 1.0, 0.25),
        imp=stuff((226, 92, 78), (76, 12, 24), 1.0, 0.4), imp2=stuff((244, 130, 104), (76, 12, 24), 1.0, 0.3),
        nose=stuff((255, 156, 122), (90, 20, 24), 1.0, 0.0, 0.8), blush=stuff((255, 176, 140), (110, 30, 34), 1.0, 0.1, 0.7),
        hair=stuff((255, 226, 132), (120, 76, 14), 1.0, 0.2, 0.8), shirt=stuff((104, 148, 214), (16, 28, 70), 1.0, 0.3),
        kerchief=stuff((255, 206, 90), (120, 70, 10), 1.0, 0.2), breeches=stuff((96, 104, 128), (22, 24, 48), 1.0, 0.4),
        case=stuff((150, 188, 150), (24, 62, 50), 1.0, 0.3), case2=stuff((122, 162, 134), (20, 54, 46), 1.0, 0.0, 0.7),
        tray=stuff((46, 72, 80), (12, 26, 36), 1.0, 0.3, 0.7)),
    "devil_graver": entry(
        graver, woodblock, None, shade, dict(idle=on_block(idle), hit=on_block(hit), strike=on_block(strike, (7, 8, 9)), fall=graver_fall),
        box=stuff((255, 220, 140), (110, 66, 20), 1.0, 0.2), cut=stuff((96, 50, 30), (60, 24, 14), 1.0, 0.0, 0.5),
        hide=stuff((176, 104, 72), (66, 26, 16), 1.0, 0.4), hide2=stuff((226, 160, 104), (80, 38, 16), 1.0, 0.1, 0.8),
        card2=stuff((74, 190, 130), (8, 60, 44), 1.0, 0.15), lens=stuff((196, 244, 255), (30, 76, 100), 1.0, 0.0, 0.7, True),
        maple=stuff((240, 150, 84), (96, 42, 14), 1.0, 0.25), bright=stuff((248, 250, 252), (60, 66, 90), 0.8, 0.0),
        imp=stuff((182, 220, 122), (34, 60, 22), 1.0, 0.36), imp2=stuff((206, 236, 150), (34, 60, 22), 1.0, 0.26),
        nose=stuff((226, 244, 170), (46, 70, 26), 1.0, 0.0, 0.8), blush=stuff((240, 176, 130), (110, 52, 30), 1.0, 0.1, 0.7),
        hair=stuff((250, 246, 236), (84, 74, 92), 0.8, 0.15, 0.8), shirt=stuff((236, 170, 66), (96, 52, 10), 1.0, 0.3),
        kerchief=stuff((214, 70, 80), (84, 12, 24), 1.0, 0.25), breeches=stuff((150, 104, 150), (50, 22, 60), 1.0, 0.4),
        canvas=stuff((168, 112, 80), (66, 32, 18), 1.0, 0.25),
        case=stuff((250, 214, 136), (104, 64, 22), 1.0, 0.3), case2=stuff((226, 182, 106), (92, 56, 20), 1.0, 0.0, 0.7),
        tray=stuff((132, 84, 62), (48, 24, 18), 1.0, 0.3, 0.7), type=stuff((66, 58, 84), (22, 16, 34), 1.0, 0.0, 0.7),
        type2=stuff((206, 58, 52), (76, 8, 16), 1.0, 0.0, 0.8, True), ink=stuff((255, 244, 218), (120, 92, 70), 0.6, 0.0, 0.3, True),
        redink=stuff((255, 190, 96), (120, 70, 20), 1.0, 0.0, 0.3, True)),
}
