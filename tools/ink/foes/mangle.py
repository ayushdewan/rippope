"""The mangle, awake: a toad of cast iron. The two frames are its cheeks, the sycamore rollers its lips and the pressure screws that stand on
them its eyes, with the slot of the screw for a pupil. It has no teeth and needs none. The great wheel is where a toad has its ear, the wash
copper is the belly, the cloth that waits to be pressed is rolled up on its back, and the end of it, wet, is the tongue.

The cloth is one strip. It leaves the roll on the back, goes between the rollers and ends in a curl on the floor, and all that turns, turns
by as much of it as runs through: `paid` says how much that is. The top roller hangs in two arms that swing about the shaft of the great wheel,
so the pinion on it stays in mesh however wide the mouth opens.

Lips and cloth are parts to be exchanged: `mangle(LIP, CLOTH, **pose)`. So are, by name, `back`, what lies in the saddle in place of the roll,
`hat` on the brow, `heap` on the floor, and the `sign` on the brow. The malt mill exchanges them all.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, joint, turned
from kit import LETTERS, TAU, Foe, about, aim, apply, curve, frames, keys, length, move, reach, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play, shift

NONE = 1e-4
FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x to the right as seen, y up, z out
VIEW = dict(yaw=38, raised=8)
SHEET = facing(**VIEW)

# The machine from the side, x and z. Its creature looks along -x.
R = 0.42  # of a roller
LOW, TOP = (-0.66, 0.98), (-0.74, 1.86)  # the rollers
SHAFT = (0.08, 1.44)  # of the great wheel; the arms of the top roller swing about it
ROLL, FULL = (1.0, 2.0), 0.63  # the cloth on the back and how thick it is wound; six repeats go once around it
HALF = 0.96  # half the length of a roller
CHEEK = 1.12  # how far out the frames stand
REPEAT = R * TAU / 4  # of the pattern: a quarter turn of a roller, three teeth
WIDE = 1.56  # of the cloth
THICK = 0.1  # of a layer on the roll, far more than cloth has, or nobody would see it get thinner

REST = dict(
    x=0.0, z=0.0, pitch=5.0,  # the whole body; pitch lifts its front
    twist=0.0,  # about the upright axis
    gape=0.0,  # how far the arms with the top roller are up, in degrees
    screw=(0.0, 0.0),  # how far the eyes stand out of their nuts, near and far
    look=(30.0, 0.0),  # where they look: to the viewer, and up
    squint=0.0,  # both of them inward
    lids=(0.41, 0.41),  # 0 open, 1 shut
    near=(-0.62, -1.72, 0.0, 168.0), far=(-0.86, 1.72, 0.0, 192.0),  # hands: where, how high, and which way the fingers point
    nhind=(1.98, -1.84, 0.0, 190.0), fhind=(1.98, 1.84, 0.0, 170.0),
    wrap=72.0,  # how far the cloth lies around the lower roller
    tongue=((-1.2, 0.72), (-1.3, 0.36), (-1.54, 0.1), (-1.86, 0.05), (-2.14, 0.05)),  # and where it goes from there
    curl=(0.27, 1.45),  # the end is rolled up: how large and how many turns, upward
    swing=0.0,  # degrees that it is off to the side
    step=0.0,  # repeats that the cloth has moved on
    breath=0.0,
    splay=(0.0, 0.0),  # the frames fall apart, near and far, in degrees
    off=(0.0, 0.0),  # how far the top roller has come off its arms, ahead and up,
    crown=(0.0, 0.0, 0.0),  # and the brow with the eyes, and how far that leans back
    flat=0.0,  # belly and roll are pressed flat
    wet=((0, 0, 0, 0),) * 8,  # drops of water: where and how large
)


# ---------------------------------------------------------------------------------------------------------------------
# Castings
# ---------------------------------------------------------------------------------------------------------------------
def inset(poly, d):
    """The outline moved inward by `d`; it runs counterclockwise."""
    p = np.array(poly, float)
    e = np.roll(p, -1, 0) - p
    e /= np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    b = np.roll(n, 1, 0)
    return p + (n + b) / np.maximum(1 + (n * b).sum(1), 0.4)[:, None] * d


def smooth(pts, n):
    p = curve([(*q, 0.0) for q in pts], n + 1, closed=True)[:-1, :2]
    turned_ = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() < 0
    return p[::-1] if turned_ else p


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


@functools.lru_cache(maxsize=None)
def cut(outer, holes):
    """Triangles of a sheet with holes, as numbers into all points in a row: every hole is joined to the edge by a seam, then ears are cut."""
    p = [*outer, *(q for h in holes for q in h)]
    way, first = list(range(len(outer))), len(outer)
    left = []
    for h in holes:
        left.append(list(range(first, first + len(h)))[::-1])
        first += len(h)
    for h in sorted(left, key=lambda h: -max(p[i][0] for i in h)):
        i, j = min(((i, j) for i in range(len(way)) for j in range(len(h))), key=lambda t: math.dist(p[way[t[0]]], p[h[t[1]]]))
        way = way[:i + 1] + h[j:] + h[:j + 1] + way[i:]
    out = []
    while len(way) > 3:
        for k in range(len(way)):
            a, b, c = p[way[k - 1]], p[way[k]], p[way[(k + 1) % len(way)]]
            if cross(a, b, c) <= 1e-12:
                continue
            if any(cross(a, b, q) >= 0 and cross(b, c, q) >= 0 and cross(c, a, q) >= 0 for q in (p[m] for m in way) if q not in (a, b, c)):
                continue
            out.append((way[k - 1], way[k], way[(k + 1) % len(way)]))
            del way[k]
            break
        else:
            raise ValueError("this sheet cannot be cut")
    return [*out, tuple(way)]


def casting(f, mat, outer, holes, t, at=0.0):
    """A sheet with holes in it, in the x-y plane of the frame, `t` thick around z = `at`."""
    key = lambda q: tuple(map(tuple, np.round(q, 6).tolist()))
    tri = cut(key(outer), tuple(key(h) for h in holes))
    p = np.vstack([outer, *holes])
    n = len(p)
    lay = lambda z: np.column_stack([p, np.full(n, z)])
    lo, hi = lay(at - t / 2), lay(at + t / 2)
    out = [(a, c, b) for a, b, c in tri] + [(a + n, b + n, c + n) for a, b, c in tri]
    first = 0
    for k, edge in enumerate((outer, *holes)):
        m = len(edge)
        for i in range(m):
            a, b = 2 * n + first + i, 2 * n + first + (i + 1) % m
            q = [(a, b, a + n), (b, b + n, a + n)]
            out += [(x, z, y) for x, y, z in q] if k else q
        first += m
    return f.add(mat, np.vstack([lo, hi, lo, hi]), out)


def rim(f, mat, outer, inner, t, at=0.0):
    """What is left of a sheet between two outlines with as many points."""
    p, q, n, h = np.array(outer), np.array(inner), len(outer), t / 2
    lay = lambda c, z: np.column_stack([c, np.full(n, at + z)])
    pts = np.vstack([lay(p, h), lay(q, h), lay(p, -h), lay(q, -h), lay(p, h), lay(p, -h), lay(q, h), lay(q, -h)])
    tri = []
    for i in range(n):
        j = (i + 1) % n
        tri += [(i, j, n + i), (j, n + j, n + i), (2 * n + i, 3 * n + i, 2 * n + j), (2 * n + j, 3 * n + i, 3 * n + j)]
        tri += [(4 * n + i, 5 * n + i, 4 * n + j), (4 * n + j, 5 * n + i, 5 * n + j), (6 * n + i, 6 * n + j, 7 * n + i),
                (6 * n + j, 7 * n + j, 7 * n + i)]
    return f.add(mat, pts, tri)


# The lower casting: jaw, foot and the saddle that the roll of cloth lies in. The upper one: the arm of the top roller, which is the snout.
FRAME = smooth([(-0.98, 0.62), (-1.07, 0.95), (-0.98, 1.27), (-0.75, 1.37), (-0.4, 1.36), (0.0, 1.48), (0.42, 1.6), (0.68, 1.8), (0.8, 2.02),
        (1.2, 2.02), (1.32, 1.78),
                (1.5, 1.48), (1.74, 1.16), (1.94, 0.82), (1.94, 0.5), (1.7, 0.42), (1.36, 0.6), (0.9, 0.7), (0.4, 0.7), (-0.1, 0.62), (-0.5, 0.48),
                        (-0.82, 0.46)], 96)
ARM = smooth([(-1.0, 1.52), (-1.1, 1.76), (-1.1, 2.04), (-1.0, 2.28), (-0.8, 2.42), (-0.42, 2.44), (-0.14, 2.3), (0.1, 2.06), (0.34, 1.8),
        (0.44, 1.48), (0.3, 1.2),
              (0.06, 1.1), (-0.16, 1.2), (-0.34, 1.42), (-0.7, 1.46)], 80)
SPANDRELS = [smooth(q, 26) for q in ([(1.06, 1.76), (1.3, 1.42), (1.58, 1.06), (1.56, 0.88), (1.26, 0.88), (1.02, 1.02), (0.92, 1.4)],
                                     [(0.28, 0.9), (0.8, 0.9), (0.78, 1.14), (0.7, 1.3), (0.5, 1.12), (0.3, 1.04)],
                                     [(-0.3, 0.84), (0.08, 0.92), (0.06, 1.04), (-0.22, 1.12), (-0.32, 1.0)])]
WINDOW = [smooth([(-0.36, 2.28), (-0.12, 2.12), (0.1, 1.9), (0.0, 1.82), (-0.2, 1.9), (-0.32, 2.06)], 22)]


def plate(f, outline, holes):
    """One casting with its raised edge, its pierced web and a gilt line. The sheet of the frame, both faces alike."""
    rim(f, "cheek", outline, inset(outline, 0.1), 0.24)
    casting(f, "web", inset(outline, 0.09), holes, 0.12)
    for h in holes:
        rim(f, "cheek", inset(h, -0.05), h, 0.19)
    for s in (-1, 1):
        rim(f, "gilt", inset(outline, 0.03), inset(outline, 0.066), 0.02, s * 0.122)


def boss(f, at, r, mat="gilt"):
    """The cap of a bearing with its bolt."""
    with f.frame(move(*at)):
        f.lathe(mat, [(r, 0), (r, 0.08), (r * 0.8, 0.13), (r * 0.45, 0.14), (0.02, 0.14)], 22)
        f.lathe("steel", [(r * 0.42, 0.13), (r * 0.42, 0.22), (0.02, 0.22)], 6, smooth=False)


# ---------------------------------------------------------------------------------------------------------------------
# Lips
# ---------------------------------------------------------------------------------------------------------------------
def sycamore(f, deg, seams=12):
    """A roller about z, turned from staves of sycamore: one sees by the joints that it turns. After a quarter turn it looks the same."""
    with f.turning("z", deg):
        f.lathe("lip", [(0.1, -HALF), (R - 0.04, -HALF), (R, -HALF + 0.05), (R, HALF - 0.05), (R - 0.04, HALF), (0.1, HALF)], 36)
        for i in range(seams):
            a = (i + 0.5) / seams * TAU
            with f.frame(turn("z", math.degrees(a)), move(R, 0, 0)):
                f.block("seam", (0.014, 0.026, 2 * HALF - 0.1))
    for s in (-1, 1):
        f.lathe("gilt", [(R - 0.02, s * (HALF - 0.13)), (R + 0.022, s * (HALF - 0.12)), (R + 0.022, s * (HALF - 0.04)),
                (R - 0.02, s * (HALF - 0.03))][::s], 36)


# ---------------------------------------------------------------------------------------------------------------------
# Cloth
# ---------------------------------------------------------------------------------------------------------------------
def scroll(at, heading, r, turns, gap=0.055):
    """The way goes on from `at` in a curl that gets narrower: upward, or downward if `turns` is less than 0."""
    n = 72
    d = abs(turns) * TAU / n
    out, a = [np.array(at, float)], heading
    for i in range(n):
        q = max(r - gap * (i + 0.5) * d / TAU, 0.07)
        a -= math.copysign(d, turns) / 2
        out.append(out[-1] + v(math.cos(a), math.sin(a)) * q * d)
        a -= math.copysign(d, turns) / 2
    return np.array(out[1:])


POINTS = 190


def tongue_way(p, body):
    """The way of the cloth from between the rollers to its end, in the upright plane of the machine."""
    low, top = (apply(body, v(q[0], 0, q[1])[None])[0][[0, 2]] for q in (LOW, TOP))
    a0 = math.atan2(top[1] - low[1], top[0] - low[0])
    way = [low + (R + 0.02) * v(math.cos(a), math.sin(a)) for a in a0 + np.radians(p["wrap"]) * np.linspace(0, 1, 5)]
    way = curve([(x, 0.0, z) for x, z in (*way, *p["tongue"])], 240)
    d = way[-1] - way[-3]
    r, turns = p["curl"]
    end = scroll(way[-1][[0, 2]], math.atan2(d[2], d[0]), r, turns)
    way = np.vstack([way, np.column_stack([end[:, 0], end[:, 0] * 0, end[:, 1]])])
    if p["swing"]:
        way = apply(about(way[0], "z", p["swing"]), way)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    s = np.linspace(0, far[-1], POINTS)
    return np.stack([np.interp(s, far, way[:, k]) for k in range(3)], 1), far[-1]


BANDS = 11
SPOTS = 5
DOT = [(0.078 * math.cos(q), 0.078 * math.sin(q)) for q in np.arange(10) / 10 * TAU]


def linen(f, way, long, step):
    """The cloth: a pair of cream bands and a row of spots to every repeat, printed through. They are counted from the end of the cloth, so they
    stay where they are on it when it runs out and in; `step` lets them move on toward the end."""
    with f.turning("z", 0):
        f.ribbon("cloth", way, WIDE, 0.045)

    def across(mat, a, b, u0, u1, lift):
        """A stripe from `a` to `b` away from the end, cut off where the cloth ends or has not come out yet."""
        a, b = (min(max(long - q, 0.0), long) for q in (b, a))
        q = np.linspace(a, max(b, a + 1e-4), 5) / long * (POINTS - 1)
        piece = np.stack([np.interp(q, np.arange(POINTS), way[:, k]) for k in range(3)], 1)
        if b <= a:
            piece = piece[0] + (np.arange(5) * NONE)[:, None] * v(1, 0, 0)
        with f.turning("z", 0):
            f.ribbon(mat, piece, WIDE if b > a else NONE, 0.012 if b > a else NONE, u=(u0, u1), lift=lift)

    fr = frames(way, (0, 1, 0))
    for s in (-1, 1):
        across("print", 0.0, 0.06, -0.5, 0.5, s * 0.03)
        for u in (-0.47, 0.44):
            with f.turning("z", 0):
                f.ribbon("print", way, WIDE, 0.012, u=(u, u + 0.03), lift=s * 0.028)
        for k in range(BANDS):
            d = (k + 1 - step) * REPEAT
            for e in (-0.06, 0.06):
                across("print", d + e - 0.032, d + e + 0.032, -0.41, 0.41, s * 0.03)
            d -= REPEAT / 2
            k_ = min(max((min(d, long - d) + 0.04) / 0.12, NONE), 1.0)
            q = (long - min(max(d, 0.0), long)) / long * (POINTS - 1)
            m = fr[int(q)].copy()
            m[:3, 3] += (way[min(int(q) + 1, POINTS - 1)] - way[int(q)]) * (q - int(q))
            with f.passing(m, scale(k_)):
                for i in range(SPOTS):
                    with f.frame(move((i - (SPOTS - 1) / 2) * 0.25, 0, 0), turn("x", 90)):
                        f.plate("print", DOT, 0.014, -s * 0.032)


def bolt(f, deg, r):
    """The same cloth rolled up, about z: `r` thick."""
    w = WIDE / 2
    with f.turning("z", deg):
        f.lathe("cloth", [(0.12, -w), (r - 0.02, -w), (r, -w + 0.02), (r, w - 0.02), (r - 0.02, w), (0.12, w)], 48)
        for i in range(6):
            with f.frame(turn("z", i * 60)):
                for e in (-7, 7):
                    f.lathe("print", [(r + 0.012, -w * 0.82), (r + 0.012, w * 0.82)], 3, arc=(e - 4, e + 4))
                for k in range(SPOTS):
                    with f.frame(turn("z", 30), move(r + 0.012, 0, (k - (SPOTS - 1) / 2) * 0.25), turn("y", 90)):
                        f.plate("print", DOT, 0.014)
        # Its end shows the layers
        for s in (-1, 1):
            for k in range(4):
                a, b = 0.17 + (r - 0.2) * (k + 0.5) / 4, 0.17 + (r - 0.2) * (k + 0.86) / 4
                f.lathe("print", [(b, s * (w + 0.012)), (a, s * (w + 0.012))][::s], 40)
        f.lathe("lip", [(0.02, -w - 0.06), (0.16, -w - 0.06), (0.16, w + 0.06), (0.02, w + 0.06)], 6, smooth=False)
        f.lathe("iron", [(0.02, -CHEEK - 0.16), (0.075, -CHEEK - 0.16), (0.075, CHEEK + 0.16), (0.02, CHEEK + 0.16)], 12)


def drops(f, p):
    for x, y, z, r in p["wet"]:
        with f.passing(move(x, y, max(z, 0.03)), scale(max(r, NONE))):
            f.lathe("water", [(0.02, -1.0), (0.6, -0.85), (1.0, -0.2), (0.85, 0.4), (0.4, 1.2), (0.04, 2.0)], 14, crease=170)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
def eye(f, p, s):
    """A pressure screw in its nut on the arm, and the ball on top of it. The slot is the pupil; a toad's lies flat too."""
    k = 0 if s < 0 else 1
    out = p["screw"][k]
    with f.frame(move(-0.56, s * CHEEK, 2.4)):
        f.lathe("cheek", [(0.02, -0.06), (0.3, -0.06), (0.27, 0.06), (0.24, 0.1), (0.02, 0.1)], 24)
        f.lathe("gilt", [(0.23, 0.08), (0.25, 0.11), (0.25, 0.22), (0.2, 0.26), (0.02, 0.26)], 8, smooth=False)
        z = 0.72 + out
        with f.frame(move(0, 0, z)):
            f.rod("steel", (0, 0, -0.85), (0, 0, -0.2), 0.1, segs=16)
            for i in range(5):
                f.lathe("steel", [(0.1, -0.36 - 0.085 * i), (0.145, -0.325 - 0.085 * i), (0.1, -0.29 - 0.085 * i)], 16)
            r = 0.38
            f.ball("gilt", (0, 0, 0), r, 28)
            f.lathe("gilt", [(0.14, -0.4), (0.22, -0.36), (0.22, -0.3), (0.14, -0.26)], 18)
            with f.frame(turn("z", p["look"][0] + s * p["squint"]), turn("y", p["look"][1])):
                with f.frame(aim((0, 0, 0), (-1, 0, 0))):
                    f.lathe("gilt", [(r * math.sin(a), r * math.cos(a) + 0.03) for a in np.radians((58, 53, 47))], 26)
                    f.lathe("iris", [((r + 0.015) * math.sin(a), (r + 0.015) * math.cos(a)) for a in np.radians((49, 38, 26, 13, 2))], 26, crease=170)
                patch(f, "pupil", r + 0.021, (0.0, -0.01), (0.205, 0.105))
                patch(f, "paper", r + 0.028, (0.1, 0.07), (0.05, 0.05))
            # The lid: a shell that comes over from behind
            with f.frame(turn("z", p["look"][0] * 0.5), turn("x", s * 7), turn("y", 62 - 100 * p["lids"][k]), turn("x", 90)):
                t = np.radians(np.linspace(-84, 84, 13))
                f.lathe("cheek", [((r + 0.036) * math.cos(a), (r + 0.036) * math.sin(a)) for a in t], 24, crease=170, arc=(-2, 178))
                edge = [((r + 0.036) * math.cos(a) * math.cos(b), (r + 0.036) * math.cos(a) * math.sin(b),
                        (r + 0.036) * math.sin(a)) for a in t for b in (math.pi,)]
                f.tube("cheek", edge, 0.026, 8)
                warts(f, [((r + 0.03) * math.cos(q) * math.cos(b), (r + 0.03) * math.cos(q) * math.sin(b), (r + 0.03) * math.sin(q), w)
                          for b, q, w in ((2.2, 0.35, 0.05), (1.75, -0.1, 0.06), (2.0, -0.6, 0.042), (1.2, 0.5, 0.05), (1.1, -0.35, 0.045))])


def warts(f, spots):
    """Cast bumps: where they are and how large."""
    for x, y, z, r in spots:
        f.ball("web", (x, y, z), (r, r, r * 0.9), 10)


def patch(f, mat, r, at, size, n=22):
    """An oval on a ball of `r` that looks along -x: `at` and `size` go across and up. It lies close, so that the lid slides over it."""
    pts = [(at[0], at[1])] + [(at[0] + size[0] * k * math.cos(a), at[1] + size[1] * k * math.sin(a)) for k in (0.5,
            1.0) for a in np.arange(n) / n * TAU]
    tri = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
    tri += [t for i in range(n) for a, b in ((1 + i, 1 + (i + 1) % n),) for t in ((a, b, a + n), (b, b + n, a + n))]
    f.add(mat, [(-math.sqrt(r * r - y * y - z * z), y, z) for y, z in pts], tri, True)


STROKES = {
    "H": ([[(0, 0), (0, 1)], [(0.6, 0), (0.6, 1)], [(0, 0.52), (0.6, 0.52)]], 0.6),
    "L": ([[(0, 1), (0, 0), (0.5, 0)]], 0.5),
    "M": ([[(0, 0), (0, 1), (0.36, 0.34), (0.72, 1), (0.72, 0)]], 0.72),
    "I": ([[(0, 0), (0, 1)]], 0.0),
    "V": ([[(0, 1), (0.32, 0), (0.64, 1)]], 0.64),
    "P": ([[(0, 0), (0, 1), *((0.26 + 0.28 * math.cos(a), 0.74 + 0.26 * math.sin(a)) for a in np.radians(np.linspace(90, -90, 9))), (0, 0.48)]], 0.54),
}


def sign(f, mat, text, high, weight=0.2, t=0.03, gap=0.32):
    """Letters around the middle of the frame."""
    glyphs = [STROKES.get(c) or LETTERS[c] for c in text]
    x = -(sum(w for _, w in glyphs) + gap * (len(glyphs) - 1)) * high / 2
    with f.named("print"):
        for strokes, w in glyphs:
            for line in strokes:
                for a, b in zip(line, line[1:]):
                    a, b = v(x + a[0] * high, a[1] * high), v(x + b[0] * high, b[1] * high)
                    d = unit(np.append(b - a, 0))[:2] * weight * high / 2
                    n = v(-d[1], d[0])
                    f.plate(mat, [a - d - n, b + d - n, b + d + n, a - d + n], t)
            x += (w + gap) * high


def brow(f, name="ANDERTON"):
    """The rail between the arms, that carries the name of the maker."""
    w = CHEEK - 0.08
    top = curve([(w, 0.0, 0.3), (0.84, 0.0, 0.31), (0.5, 0.0, 0.45), (0.0, 0.0, 0.54), (-0.5, 0.0, 0.45), (-0.84, 0.0, 0.31), (-w, 0.0, 0.3)], 25)[:,
            [0, 2]]
    poly = np.vstack([[(-w, 0.0), (w, 0.0)], top])
    with f.frame(move(-0.62, 0, 2.2), turn("y", 14), FACE):
        f.plate("cheek", poly, 0.14)
        rim(f, "gilt", inset(poly, 0.035), inset(poly, 0.07), 0.02, 0.072)
        if name == "ANDERTON":
            with f.frame(move(-0.605, 0.15, 0.08)):
                f.write_line("gilt", name, 0.17, 0.2, 0.03, 0.32)
        else:
            with f.frame(move(0, 0.2 if name == "VAT" else 0.12, 0.08)):
                sign(f, "gilt", name, 0.25)


# ---------------------------------------------------------------------------------------------------------------------
# Body and limbs
# ---------------------------------------------------------------------------------------------------------------------
def belly(f, p):
    """The wash copper, hammered and riveted. Rivets are the warts of this toad."""
    b, q = p["breath"], p["flat"]
    prof = [(0.08, -0.62), (0.5, -0.56), (0.8, -0.3), (0.95, 0.1), (0.98, 0.6), (0.93, 1.05), (0.78, 1.45), (0.52, 1.76), (0.24, 1.9), (0.06, 1.94)]
    prof = curve([(r, 0.0, z) for r, z in prof], 30)[:, [0, 2]]
    prof[:, 0] = np.maximum(prof[:, 0], 0.05)
    with f.frame(move(0.22, 0, 0.84), turn("y", 6 * (1 - q)), scale(1 + 0.12 * q, 1 + 0.4 * b + 0.2 * q, 0.62 * (1 + b) * (1 - 0.6 * q)),
            turn("y", 90)):
        f.lathe("copper", prof, 48, crease=170)
        for z, r in ((0.72, 0.985), (1.3, 0.86)):
            f.lathe("brass", [(r - 0.02, z - 0.05), (r + 0.02, z - 0.045), (r + 0.02, z + 0.045), (r - 0.03, z + 0.05)], 48)
        for z, r, off in ((1.02, 0.94, 0), (1.52, 0.735, 0.5), (0.9, 0.96, 0.5)):
            for i in range(20):
                a = (i + off) / 20 * TAU
                f.ball("copper2", (math.cos(a) * r, math.sin(a) * r, z), 0.055, 8)


def toes(f, ankle, deg, n, long, spread, r, droop, web=0.62):
    """A foot on the floor, or hanging in the air: cast toes with round tips and iron skin between them."""
    with f.frame(move(*ankle), turn("z", deg), move(0, 0, r * 1.9), turn("y", droop), move(0, 0, -r * 1.9)):
        tips = []
        for i in range(n):
            q = i - (n - 1) / 2
            a, l = math.radians(q * spread), long * (1 - 0.13 * abs(q))
            tips.append(v(math.cos(a) * l, math.sin(a) * l, r * 0.9))
        skin = [(-r, 0.0)]
        for a, b in zip(tips, [*tips[1:], None]):
            skin += [tuple(a[:2] * 0.8)] + ([] if b is None else [tuple((a[:2] + b[:2]) / 2 * web)])
        f.plate("cheek", skin, r * 0.5, r * 0.55)
        for t in tips:
            f.tube("cheek", curve([(0, 0, r * 1.9), t * 0.5 + v(0, 0, r * 1.5), t], 12), [r * 1.25, r * 0.85, r * 0.75], 12)
            f.ball("gilt", t, (r * 1.25, r * 1.25, r * 0.9), 14)


LIMBS = {"near": ((-0.12, -1.24, 0.86), (0.42, -1.8, 0.82)), "far": ((-0.12, 1.24, 0.86), (0.42, 1.8, 0.82)),
         "nhind": ((1.76, -1.14, 0.7), (1.02, -1.7, 1.46)), "fhind": ((1.76, 1.14, 0.7), (1.02, 1.7, 1.46))}


# On the haunches: around, along, how far out, how large
WARTS = [(math.radians(a), z, q + 0.02, w) for a, z, q, w in (
    (25, 0.3, 0.5, 0.07), (62, 0.42, 0.51, 0.055), (100, 0.3, 0.5, 0.065), (15, 0.58, 0.47, 0.05), (85, 0.6, 0.46, 0.06), (-25, 0.4, 0.51, 0.06),
    (-60, 0.55, 0.48, 0.05), (-100, 0.38, 0.51, 0.065), (140, 0.5, 0.49, 0.06), (180, 0.36, 0.5, 0.055))]


def limb(f, p, name, body):
    hip, knee = LIMBS[name]
    x, y, z, deg = p[name]
    x0, y0, _, _ = REST[name]
    hind = "hind" in name
    up = 0.26 if hind else 0.2
    hip1 = apply(body, np.array([hip]))[0]
    knee1, foot1 = reach(hip, knee, (x0, y0, up), hip1, (x, y, z + up))
    d = unit(knee1 - hip1)
    if hind:
        turned(f, "cheek", hip1 - d * 0.2, knee1 + d * 0.08, [(0.12, 0), (0.4, 0.12), (0.52, 0.4), (0.46, 0.68), (0.28, 0.92), (0.2, 1)], 26,
                crease=170)
        n = np.linalg.norm(knee1 - hip1)
        with f.frame(aim(hip1, d)):
            warts(f, [(q * math.cos(a), q * math.sin(a), z * n, w) for a, z, q, w in WARTS])
        turned(f, "gilt", hip1, knee1, [(0.27, 0.83), (0.315, 0.835), (0.3, 0.9), (0.26, 0.905)], 26)
        turned(f, "cheek", knee1, foot1, [(0.2, 0), (0.24, 0.22), (0.15, 0.7), (0.11, 0.92), (0.14, 1)], 20, crease=60)
        turned(f, "gilt", knee1, foot1, [(0.14, 0.82), (0.17, 0.825), (0.165, 0.875), (0.13, 0.88)], 20)
        joint(f, knee1, 0.27)
        toes(f, foot1 - v(0, 0, up), deg, 5, 1.0, 17, 0.095, min(z, 1) * 40)
    else:
        f.ball("cheek", hip1, 0.3, 22)
        turned(f, "cheek", hip1, knee1, [(0.24, 0), (0.29, 0.35), (0.2, 1)], 20, crease=60)
        turned(f, "cheek", knee1, foot1, [(0.2, 0), (0.25, 0.25), (0.14, 0.78), (0.11, 0.9), (0.14, 1)], 20, crease=60)
        turned(f, "gilt", knee1, foot1, [(0.14, 0.77), (0.18, 0.775), (0.175, 0.84), (0.13, 0.845)], 20)
        joint(f, knee1, 0.23)
        toes(f, foot1 - v(0, 0, up), deg, 4, 0.66, 27, 0.085, min(z, 1) * 40)


# ---------------------------------------------------------------------------------------------------------------------
# The creature
# ---------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def at_rest():
    return tongue_way(REST, body_of(REST))[1]


def body_of(p):
    return move(p["x"], 0, p["z"]) @ about((1.3, 0, 0.6), "y", p["pitch"])


def fallen(p, s):
    """Where a frame is that tips over outward."""
    a = p["splay"][0 if s < 0 else 1]
    return move(0, 0, 0.36 * a / 90) @ about((0, s * CHEEK, 0.45), "x", -s * a)  # it comes to lie on its wheels


def train(f, s, a):
    """The wheels on the near side: the great wheel on its shaft, and the pinion on the top roller that it drives. `a` is how far that turns."""
    d = math.degrees(math.atan2(TOP[1] - SHAFT[1], TOP[0] - SHAFT[0]))
    far = math.dist(TOP, SHAFT)
    big, small, tooth = far * 2 / 3, far / 3, 0.062
    with f.frame(move(0, s * (CHEEK + 0.24), 0), UPRIGHT):
        with f.frame(move(*SHAFT, 0), turn("z", d + 7.5)), f.turning("z", a / 2):
            f.gear("wheel", big + tooth, 0.13, teeth=24, spokes=8, hub=0.2, rim=0.16, tooth=2 * tooth / (big + tooth), spoke=0.13, hubmat="gilt")
        with f.frame(move(*TOP, 0), turn("z", d + 180)), f.turning("z", -a):
            f.gear("steel", small + tooth, 0.17, teeth=12, spokes=0, hub=0.42, tooth=2 * tooth / (small + tooth), hubmat="gilt")


def mangle(lip, cloth, back=None, hat=None, heap=None, name="ANDERTON", **pose):
    p = {**REST, **pose}
    f = Foe()
    head = about((0.9, 0, 0), "z", p["twist"])
    body = body_of(p)
    way, long = tongue_way(p, body)
    paid = long - at_rest()
    a = math.degrees(paid / R) + 90 * p["step"]  # of the rollers
    r = math.sqrt(max(FULL ** 2 - THICK * paid / math.pi, 0.09))
    b = math.degrees(TAU * (FULL - r) / THICK) + 60 * p["step"]  # of the roll on the back
    arm = body @ about((SHAFT[0], 0, SHAFT[1]), "y", p["gape"])
    q = p["flat"]
    with f.frame(head):
        with f.frame(body):
            belly(f, p)
            with f.frame(move(ROLL[0] + 0.1 * q, 0, ROLL[1] - 0.72 * q), UPRIGHT, scale(1 + 0.3 * q, 1 - 0.6 * q, 1)):
                back(f, -b, p) if back else bolt(f, -b, r)
            # From the roll to the lips, and the dark behind them
            with f.frame(move(0, 0, 0.9), scale(1, 1, 1 - 0.6 * q), move(0, 0, -0.9)):
                if not back:
                    f.ribbon("cloth", curve([(ROLL[0], 0, ROLL[1] - r), (0.2, 0, 1.42), ((LOW[0] + TOP[0]) / 2, 0, (LOW[1] + TOP[1]) / 2)], 12), WIDE,
                            0.04)
                f.ribbon("maw", curve([(-0.42, 0, 0.6), (-0.2, 0, 1.0), (-0.16, 0, 1.6), (-0.3, 0, 2.2)], 14), 1.96, 0.04)
            with f.frame(move(*(LOW[0], 0, LOW[1])), UPRIGHT):
                lip(f, a)
                f.rod("iron", (0, 0, -CHEEK - 0.14), (0, 0, CHEEK + 0.14), 0.12)
                for s in (-1, 1):
                    with f.frame(turn("x", 0 if s > 0 else 180)):
                        boss(f, (0, 0, CHEEK + 0.1), 0.24)
            for s in (-1, 1):
                with f.frame(fallen(p, s), move(0, s * CHEEK, 0), UPRIGHT):
                    plate(f, FRAME, SPANDRELS)
        with f.frame(arm):
            for s in (-1, 1):
                with f.frame(fallen(p, s)):
                    with f.frame(move(0, s * CHEEK, 0), UPRIGHT):
                        plate(f, ARM, WINDOW)
                    if s < 0:
                        train(f, s, a)
            with f.frame(move(p["off"][0], 0, p["off"][1])):
                with f.frame(move(TOP[0], 0, TOP[1]), UPRIGHT):
                    lip(f, -a)
                    f.rod("iron", (0, 0, -CHEEK - 0.3), (0, 0, CHEEK + 0.3), 0.1)
                with f.frame(move(p["crown"][0], 0, p["crown"][1]), about((-0.62, 0, 2.2), "y", p["crown"][2])):
                    brow(f, name)
                    for s in (-1, 1):
                        eye(f, p, s)
                if hat:
                    hat(f, p)
        cloth(f, way, long, p["step"], **({"fan": p["fan"]} if "fan" in p else {}))
        drops(f, p)
        if heap:
            heap(f, p)
    for one in LIMBS:
        limb(f, p, one, head @ body)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
DRY = REST["wet"]


def idle(i):
    """A repeat of the cloth comes out and is rolled up on the floor. The eyes go over to the viewer and back, there is one slow blink, and
    one drop falls from the edge of the wet cloth."""
    w = i / 24 * TAU
    shut = keys(i, dict(n=[(12, 0), (14, 1), (15, 1), (18, 0)], f=[(13, 0), (15, 1), (16, 1), (19, 0)]))
    lid = REST["lids"][0]
    t = max(i - 8, 0) * 0.08
    z = 0.66 - 4.2 * t * t
    one = (-1.24, -WIDE / 2 + 0.02, z, 0.062 * min(i / 7, 1) * (z > 0))
    late = i - 13  # it lands and jumps apart
    two = [(-1.24 + s * 0.09 * late, -WIDE / 2 - 0.02 * late, 0.03 + 0.1 * late - 0.032 * late * late, 0.034 if 0 < late < 4 else 0) for s in (-1, 1)]
    return dict(step=i / 24, breath=0.022 * (1 - math.cos(w)) / 2, look=(30 + 11 * math.sin(w), 2 * math.sin(w)),
                lids=(lid + (1 - lid) * shut["n"], lid + (1 - lid) * shut["f"]), wet=(one, *two, *DRY[3:]))


START = {**REST, **idle(0)}


def splash(i, start, at, ways, size=0.075, g=9.0, beat=0.05):
    """Drops that are thrown from `at` at frame `start`."""
    t = (i - start) * beat
    out = []
    for k, (x, y, z) in enumerate(ways):
        q = v(*at) + v(x, y, z) * t - v(0, 0, 0.5 * g * t * t)
        out.append((*q.tolist(), size * (1 - 0.09 * (k % 3)) if t > 0 and q[2] > 0 else 0.0))
    return (*out, *DRY[len(out):])


def hit(i):
    """The screws drive home: the eyes go down into the frames, and the lips bite the cloth and pull it in a little."""
    t = START["tongue"]
    down = dict(x=0.3, z=-0.13, pitch=-1.0, screw=(-0.5, -0.5), lids=(0.98, 0.98), gape=-1.5, breath=0.07, twist=-5.0, curl=(0.24, 0.9),
                tongue=((-0.92, 0.72), (-1.06, 0.4), (-1.26, 0.2), (-1.5, 0.14), (-1.74, 0.2)))
    back = dict(x=0.22, z=-0.06, pitch=8.0, screw=(-0.4, -0.3), lids=(0.8, 0.7), gape=3.0, breath=-0.02, twist=-3.0, curl=(0.24, 1.0),
                tongue=shift(t, (0.16, 0), (0.2, 0.04), (0.3, 0.06), (0.36, 0.06), (0.34, 0.1)))
    up = dict(x=0.04, z=0.02, pitch=6.0, screw=(0.12, 0.07), lids=(0.2, 0.26), gape=0.5, look=(24.0, 0.0), curl=(0.26, 1.3),
              tongue=shift(t, (0.03, 0), (0.03, 0), (0.05, 0), (0.05, 0), (0.05, 0.01)))
    return play(i, START, [(0, {}), (1, down), (3, back), (5, up), (7, {})],
                wet=splash(i, 0.4, (-1.05, -0.4, 1.4), ((-3.4, -0.6, 2.6), (-2.6, -1.6, 3.4), (-3.9, 0.8, 1.7), (-2.2, 0.6, 3.9),
                                                        (-1.6, -2.2, 2.4))) if 0 < i < 7 else START["wet"])


def strike(i):
    """It crouches, rears and opens; the cloth shoots out and laps the hero in, and comes back between the closing lips."""
    crouch = dict(x=0.2, z=-0.2, pitch=-3.0, lids=(0.55, 0.55), look=(18.0, 0.0), breath=0.05, wrap=66.0, curl=(0.24, 1.6),
                  tongue=((-1.06, 0.62), (-1.16, 0.36), (-1.36, 0.2), (-1.58, 0.16), (-1.78, 0.18)))
    rear = dict(x=0.2, z=0.26, pitch=36.0, gape=20.0, lids=(0.42, 0.42), look=(14.0, -50.0), screw=(0.1, 0.1), breath=0.1, wrap=76.0, curl=(0.2, 1.7),
                tongue=((-0.3, 2.34), (-0.36, 2.08), (-0.4, 1.86), (-0.46, 1.68), (-0.6, 1.56)), near=(-0.5, -1.82, 1.55, 172.0),
                far=(-0.7, 1.82, 1.7, 188.0))
    out = dict(x=-0.24, z=0.36, pitch=39.0, gape=30.0, lids=(0.46, 0.46), look=(12.0, -60.0), screw=(0.16, 0.16), wrap=44.0, curl=(0.36, 1.0),
               tongue=((-0.62, 2.98), (-1.05, 2.96), (-1.5, 2.76), (-1.95, 2.5), (-2.3, 2.32)), near=(-0.55, -2.0, 1.95, 176.0),
               far=(-0.85, 2.0, 2.0, 184.0))
    land = dict(x=-0.22, z=0.28, pitch=33.0, gape=28.0, lids=(0.42, 0.42), look=(10.0, -58.0), screw=(0.12, 0.12), wrap=40.0, curl=(0.46, 0.62),
                tongue=((-0.95, 2.86), (-1.55, 2.76), (-2.1, 2.44), (-2.6, 2.1), (-3.0, 1.96)), near=(-0.8, -2.0, 1.75, 176.0),
                far=(-1.1, 2.0, 1.8, 184.0))
    lap = {**land, "x": -0.18, "pitch": 34.0, "curl": (0.44, 1.12), "gape": 25.0}
    hold = dict(x=0.12, z=0.06, pitch=23.0, gape=20.0, lids=(0.5, 0.5), look=(10.0, -40.0), wrap=40.0, curl=(0.42, 1.5),
                tongue=((-0.95, 2.2), (-1.4, 2.06), (-1.85, 1.8), (-2.25, 1.52), (-2.6, 1.36)), near=(-0.75, -1.85, 0.9, 170.0),
                far=(-0.95, 1.85, 1.0, 190.0))
    squeeze = dict(x=0.1, z=-0.14, pitch=3.0, gape=-1.0, lids=(0.9, 0.9), look=(20.0, 0.0), screw=(-0.3, -0.3), breath=0.1, wrap=66.0,
                   curl=(0.22, 1.1),
                   tongue=((-1.08, 0.66), (-1.18, 0.44), (-1.34, 0.28), (-1.5, 0.2), (-1.66, 0.18)))
    wet = splash(i, 6.4, (-3.4, -0.3, 2.3), ((-0.6, -0.6, 3.6), (1.2, -1.0, 3.0), (0.4, 0.6, 4.2))) if i < 10 else splash(i, 10.4,
            (-1.05, -0.4, 1.35), ((-3.0, -0.6, 2.2), (-2.2, -1.6, 2.8), (-3.4, 0.8, 1.5)))
    return play(i, START, [(0, {}), (2, crouch), (5, rear), (6, out), (7, land), (8, lap), (9, hold), (11, squeeze), (13, {})],
                wet=wet if 0 < i < 13 else START["wet"])


def fall(i):
    """The tongue runs in until it is gone, and that is one yard too many: the screws come off, the frames fall apart and it lies there, ironed."""
    inside = ((-0.5, 1.4), (-0.42, 1.4), (-0.34, 1.4), (-0.26, 1.4), (-0.18, 1.4))
    start = dict(x=0.06, z=0.06, pitch=8.0, screw=(0.24, 0.24), lids=(0.0, 0.0), look=(20.0, -12.0), curl=(0.26, 1.1),
                 tongue=shift(START["tongue"], (0.02, 0.02), (0.05, 0.05), (0.1, 0.05), (0.12, 0.03), (0.1, 0.02)))
    pull = dict(x=-0.12, z=-0.04, pitch=0.0, screw=(0.2, 0.2), lids=(0.0, 0.05), look=(16.0, -22.0), curl=(0.2, 0.7), breath=0.05,
                tongue=((-1.24, 0.8), (-1.3, 0.56), (-1.42, 0.34), (-1.6, 0.18), (-1.82, 0.14)), near=(-0.9, -1.8, 0.0, 168.0),
                far=(-1.1, 1.8, 0.0, 192.0))
    last = dict(x=0.0, z=0.04, pitch=6.0, screw=(0.3, 0.3), lids=(0.0, 0.0), look=(12.0, -28.0), curl=(0.2, 0.05), breath=0.09, wrap=60.0,
                tongue=((-1.16, 1.02), (-1.18, 0.94), (-1.2, 0.86), (-1.24, 0.78), (-1.3, 0.7)))
    gone = dict(x=0.08, z=0.12, pitch=9.0, screw=(0.4, 0.4), lids=(0.0, 0.0), look=(20.0, 0.0), squint=22.0, curl=(0.2, 0.0), breath=0.16, wrap=0.0,
                tongue=inside, gape=-1.5)
    low = {**gone, "x": -0.05}
    crash = {**low, "z": -0.5, "pitch": 0.0, "gape": 0.0, "breath": 0.0, "screw": (-0.4, -0.4), "lids": (0.7, 0.5), "look": (30.0, 12.0),
             "splay": (84.0, 80.0), "off": (-0.8, -0.86), "crown": (0.44, -0.26, 4.0), "flat": 1.0,
             "near": (-1.15, -2.08, 0.0, 186.0), "far": (-1.2, 2.3, 0.0, 170.0), "nhind": (1.45, -2.35, 0.0, 205.0), "fhind": (1.9, 2.4, 0.0, 140.0)}
    bounce = {**crash, "z": -0.42, "flat": 0.86, "splay": (74.0, 70.0), "off": (-0.8, -0.74), "crown": (0.44, -0.06, 0.0), "screw": (0.0, 0.1),
              "lids": (0.3, 0.2)}
    rest = {**crash, "lids": (1.0, 0.66), "look": (34.0, 14.0), "screw": (-0.34, -0.24), "squint": 12.0, "crown": (0.44, -0.15, 3.0)}
    return play(i, START, [(0, {}), (1, start), (3, pull), (5, last), (6, gone), (7, {**low, "breath": 0.2}), (10, crash), (11, bounce), (13, rest),
                           (15, rest)], step=0.0,
                wet=splash(i, 8.6, (-1.4, -0.6, 0.5), ((-3.0, -0.6, 1.9), (-1.8, -1.8, 2.0), (-3.6, 0.8, 1.5), (0.8, -2.6, 1.7)), g=20.0,
                           beat=0.06) if i > 8 else START["wet"])


# ---------------------------------------------------------------------------------------------------------------------
# The malt mill: fluted rollers for lips, crushed malt for a tongue, a hopper for a hat, and a belt pulley on its back
# ---------------------------------------------------------------------------------------------------------------------
def fluted(f, deg, flutes=16, twist=14.0):
    """An iron roller with flutes that run a little askew, as they do to draw the corn in. A quarter turn is four flutes."""
    ends = np.linspace(-HALF, HALF, 6)
    ring = [((i + q) / flutes * TAU, r) for i in range(flutes) for q, r in ((0.0, R + 0.01), (0.34, R + 0.01), (0.5, R - 0.045), (0.84, R - 0.045))]
    k, rows = len(ring), len(ends)
    lay = lambda z: [(r * math.cos(a + z * math.radians(twist)), r * math.sin(a + z * math.radians(twist)), z) for a, r in ring]
    pts = [q for z in ends for q in lay(z)]
    tri = []
    for i in range(rows - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            tri += [(a, b, a + k), (b, b + k, a + k)]
    with f.turning("z", deg):
        f.add("flute", pts, tri)
        for s in (-1, 1):
            f.lathe("flute", [(0.1, s * HALF), (R - 0.05, s * HALF)][::-s], 32)
    for s in (-1, 1):
        f.lathe("gilt", [(R - 0.02, s * (HALF - 0.13)), (R + 0.03, s * (HALF - 0.12)), (R + 0.03, s * (HALF - 0.02)),
                (R - 0.02, s * (HALF - 0.01))][::s], 36)


def corn(f, mat, k=1.0):
    """A grain of barley along z."""
    f.lathe(mat, [(0.012 * k, -0.1 * k), (0.042 * k, -0.06 * k), (0.054 * k, 0.0), (0.04 * k, 0.06 * k), (0.01 * k, 0.1 * k)], 8, crease=170)


LOBE, BROAD = 0.17, 2.35  # the tongue has two lobes with a furrow between them: how thick one is, and how much wider than that
_rng = np.random.default_rng(5)
CORNS = [(q, s, a, k, m) for q, s, a, k, m in zip((np.arange(12) + 0.5) / 12, _rng.permutation([-1, 1] * 6), np.radians(_rng.permutation(np.linspace(196, 344, 12))),
         _rng.uniform(0.85, 1.25, 12), _rng.permutation(["corn"] * 7 + ["husk"] * 5))]


def grist(f, way, long, step):
    """Crushed malt that runs out between the rollers and over the lower lip as a broad tongue. Its corns are counted from its end, as the
    print on the cloth is."""
    n = 64
    way = np.stack([np.interp(np.linspace(0, POINTS - 1, n), np.arange(POINTS), way[:, k]) for k in range(3)], 1)
    t = np.linspace(0, 1, n)
    thick = LOBE * min(long / 1.4, 1.0) * np.interp(t, (0, 0.12, 0.55, 0.85, 1), (0.8, 1, 1, 1.25, 1.2)) * np.sqrt(np.clip((1.012 - t) / 0.1, 0.0, 1.0))
    way[:, 2] = np.maximum(way[:, 2], 0.04 + thick * 0.85)
    side = thick * BROAD * 0.92
    with f.turning("z", 0):
        for s in (-1, 1):
            f.tube("grist", way + np.outer(side, (0, s, 0)), list(thick), 18, flat=BROAD, caps=False)
    fr = frames(way, (0, 1, 0))
    for b in range(BANDS):
        for q, s, a, k, mat in CORNS:
            d = (b + q - step) * REPEAT
            shown = min(max((min(d, long - d) - 0.02) / 0.14, NONE), 1.0)
            u = (long - min(max(d, 0.0), long)) / long * (n - 1)
            i = min(int(u), n - 2)
            r = np.interp(u, np.arange(n), thick)
            m = fr[i].copy()
            m[:3, 3] = way[i] + (way[i + 1] - way[i]) * (u - i) + m[:3, 0] * (s * np.interp(u, np.arange(n), side) + math.cos(a) * r * BROAD) + m[:3, 1] * math.sin(a) * r
            with f.passing(m, turn("y", 40 * math.cos(a * 5)), scale(max(shown * min(long / 1.4, 1), NONE))):
                corn(f, mat, k)


def mound(f, at, r, h, seed=1, corns=40, high=0.35):
    """Malt that has been poured: a rounded cone with corns lying on it, none of them nearer to the foot than there is room for."""
    rng = np.random.default_rng(seed)
    form = lambda q: h * ((1 - q) * 0.72 + 0.28 * (1 - q * q)) - 0.02 * q
    with f.frame(move(*at)):
        q = np.linspace(1, 0.03, 12)
        f.lathe("grist", [(r * k, form(k)) for k in q], 36, crease=170)
        for i in range(corns):
            k, a = math.sqrt(rng.uniform(0.004, 0.98)), rng.uniform(0, TAU)
            size, mat, d, e = rng.uniform(0.9, 1.3), ("corn", "corn", "husk")[int(rng.integers(3))], rng.uniform(0, 180), rng.uniform(-20, 20)
            with f.frame(move(r * k * math.cos(a), r * k * math.sin(a), form(k) + 0.02), scale(min(1.0, r * 2, max(h, NONE) * 6)), turn("z", d), turn("y", 90 + e)):
                corn(f, mat, size)


HAT = dict(at=(-0.12, 2.36), low=0.27, wide=0.98, foot=0.42, high=1.78)  # where it stands on the arms, and its half widths and heights


def hopper(f, p):
    """The hat: a hopper of oak boards in iron, brimful. It stands on a neck of cast iron with a brass slide."""
    x, z, lean = p["brim"]
    a0, a1, z0, z1 = HAT["low"], HAT["wide"], HAT["foot"], HAT["high"]
    wide = lambda q: a0 + (a1 - a0) * (q - z0) / (z1 - z0)
    with f.frame(move(HAT["at"][0] + x, 0, HAT["at"][1] + z), turn("y", lean)):
        f.block("cheek", (0.5, 0.5, 0.56), (0, 0, z0 - 0.22), bevel=0.05)
        f.block("cheek", (0.74, 0.74, 0.12), (0, 0, z0), bevel=0.04)
        f.block("gilt", (0.1, 0.84, 0.05), (-0.16, -0.12, z0 - 0.16))
        f.ball("gilt", (-0.16, -0.58, z0 - 0.16), 0.09, 14)
        t, boards = 0.07, np.linspace(z0, z1, 5)
        for k in range(4):
            with f.frame(turn("z", 90 * k)):
                for lo, hi in zip(boards, boards[1:]):
                    lo, hi = lo + 0.012, hi - 0.012
                    q = [(-wide(z), s * wide(z), z) for z, s in ((lo, 1), (lo, -1), (hi, -1), (hi, 1))]
                    q += [(-wide(z) + t, s * (wide(z) - t), z) for z, s in ((lo, 1), (lo, -1), (hi, -1), (hi, 1))]
                    f.add("board", q, [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (3, 2, 6), (3, 6, 7), (0, 5, 1), (0, 4, 5), (1, 5, 6), (1, 6, 2), (0, 3, 7), (0, 7, 4)],
                          grain=(0, 1, 0))
                w0, w1 = wide(z0) + 0.01, wide(z1) + 0.01
                f.beam("strap", (-w0, -w0, z0), (-w1, -w1, z1), 0.11, bevel=0.02)
                f.block("cheek", (0.13, 2 * w1 + 0.16, 0.17), (-w1 - 0.01, 0, z1), bevel=0.04)
                for s in (-0.9, 0.9):
                    f.ball("gilt", (-w1 - 0.09, s * w1, z1), 0.055, 10)
        for k in (0, 1):  # the sides that one sees carry the word
            zm = z0 + (z1 - z0) * 0.56
            tilt = math.degrees(math.atan2(a1 - a0, z1 - z0))
            with f.frame(turn("z", 90 * k), move(-wide(zm) - 0.02, 0, zm), turn("y", -tilt), FACE):
                sign(f, "print", "MALT", 0.4, 0.27, 0.03, 0.24)
        full = p["fill"]
        with f.frame(move(0, 0, z1 - 0.12 - 0.9 * (1 - full)), scale(1 - 0.55 * (1 - full), 1 - 0.55 * (1 - full), 1)):
            mound(f, (0, 0, 0), 0.94, 0.62, 3, 46)


def pulley(f, deg, p):
    """In the saddle: a wooden drum between iron flanges, and the leather belt that drives the mill from it. About z, in the upright plane."""
    r, w = FULL, 0.62
    with f.turning("z", deg):
        f.lathe("board", [(0.12, -w - 0.12), (r, -w - 0.12), (r, w + 0.12), (0.12, w + 0.12)], 24, smooth=False)
        for s in (-1, 1):
            f.lathe("strap", [(0.3, s * (w + 0.13)), (r + 0.09, s * (w + 0.13)), (r + 0.09, s * (w + 0.22)), (0.3, s * (w + 0.22))][::s], 40)
            f.lathe("steel", [(r + 0.02, s * (w + 0.225)), (r + 0.095, s * (w + 0.225)), (r + 0.095, s * (w + 0.15))][::s], 40)
            for i in range(6):
                with f.frame(turn("z", i * 60 + 12), move(0.46, 0, s * (w + 0.225))):
                    f.ball("board", (0, 0, 0), (0.12, 0.12, 0.03), 14)
            f.lathe("gilt", [(0.02, s * (w + 0.2)), (0.17, s * (w + 0.2)), (0.17, s * (CHEEK + 0.16)), (0.02, s * (CHEEK + 0.16))][::s], 16)
    # The belt goes over the drum and down to the shaft of the great wheel
    to, r1, r2 = v(SHAFT[0] - ROLL[0], SHAFT[1] - ROLL[1]), r + 0.03, 0.26
    far, way = np.linalg.norm(to), math.atan2(to[1], to[0])
    q = math.acos((r1 - r2) / far)
    loop = [v(math.cos(a), math.sin(a)) * r1 for a in np.linspace(way + q, way + TAU - q, 34)]
    loop += [to + v(math.cos(a), math.sin(a)) * r2 for a in np.linspace(way - q, way + q, 14)]
    loop = curve([(*c, 0.0) for c in loop], 120, closed=True)
    f.ribbon("belt", loop, 0.86, 0.05, side=(0, 0, 1))
    whole = length(loop)
    n = 9
    for i in range(n):  # its laces come round, one place in every loop of the idle
        u = ((i - deg / 60) % n) / n * 119
        k = min(int(u), 118)
        m = frames(loop[max(k - 1, 0):k + 3], (0, 0, 1))[1].copy()
        m[:3, 3] = loop[k] + (loop[k + 1] - loop[k]) * (u - k)
        with f.passing(m):
            for s in (-0.27, -0.09, 0.09, 0.27):
                f.block("thread", (0.06, 0.09, 0.12), (s, 0, 0))


def poured(f, p):
    """What lies on the floor: a little under the tongue, and in the end all that was in the hat."""
    for (x, y, r, h), seed, corns in ((p["under"], 7, 34), (p["spill"], 8, 120)):
        mound(f, (x, y, 0), max(r, NONE), max(h, NONE), seed, corns)


MALT = dict(brim=(0.0, 0.0, 0.0), fill=1.0, under=(-1.98, 0.0, 0.86, 0.2), spill=(-1.8, -0.45, 0.0, 0.0))
GRAINS = 16


def malted(p, **more):
    """A pose of the mangle for the mill: the tongue does not roll up at its end but goes on for as long, and what sprays is malt."""
    p = {**REST, **p}
    a, b = v(*p["tongue"][-2]), v(*p["tongue"][-1])
    d = unit(np.append(b - a, 0))[:2] * (0.8 * p["curl"][0] + more.pop("long", 0.0))
    wet = (*p["wet"], *more.pop("wet", ()))
    return {**p, **MALT, "tongue": (*p["tongue"], tuple((b + d).tolist())), "curl": (0.2, 0.0), **more, "wet": (*wet, *((0, 0, 0, 0),) * (GRAINS - len(wet)))}


def malt_idle(i):
    """The mill grinds: the tongue runs, the hat shakes on the beat of the flutes, and a corn hops on top of it."""
    w = i / 24 * TAU
    t = (i - 15) / 6
    hop = (-0.2 + 0.24 * t, -0.3, 4.62 + 1.5 * t * (1 - t), 0.06) if 0 < t < 1 else (0, 0, 0, 0)
    return malted(idle(i), brim=(0.0, 0.012 * math.sin(4 * w), 1.6 * math.sin(w)), wet=(hop,))


def malt_hit(i):
    k = keys(i, dict(brim=[(0, (0, 0, 0)), (1, (0.02, -0.03, 13)), (3, (0, 0.05, -9)), (5, (0, 0, 4)), (7, (0, 0, 0))]))
    return malted(hit(i), wet=splash(i, 0.4, (0.1, -0.2, 4.3), ((1.4, -1.0, 3.0), (-1.5, -1.4, 3.4), (0.4, 1.0, 4.0), (2.4, 0.2, 2.2), (-0.6, -2.0, 2.6)))
                  if 0 < i < 7 else (), **k)


def malt_strike(i):
    """The hat stays more upright than the head. At contact the tongue comes apart into corns."""
    k = keys(i, dict(brim=[(0, (0, 0, 0)), (2, (0, 0, 5)), (5, (-0.1, -0.22, -48)), (6, (-0.12, -0.26, -58)), (7, (-0.12, -0.26, -64)), (8, (-0.1, -0.24, -52)),
                           (9, (-0.04, -0.1, -32)), (11, (0, 0, 9)), (13, (0, 0, 0))],
                     fill=[(0, 1), (4, 1), (8, 0.86), (11, 0.95), (13, 1)], long=[(0, 0), (5, 0), (7, 0.3), (8, 0.3), (10, 0), (13, 0)],
                     look=[(0, START["look"]), (2, (22, 0)), (5, (42, -40)), (7, (46, -40)), (9, (42, -30)), (11, (24, 0)), (13, START["look"])]))
    out = splash(i, 6.2, (-3.2, -0.3, 2.3), ((-0.9, -0.9, 2.4), (0.6, -1.4, 4.0), (-0.3, 1.0, 4.4), (1.6, -0.5, 2.4), (-1.0, 0.4, 0.6), (0.2, -1.6, 1.0)), 0.085) if 6 < i < 11 else ()
    return malted(strike(i), wet=out, **k)


def malt_fall(i):
    """The malt runs out and there is no end to the hopper: the frames fall apart, and the hat tips over and buries it up to the eyes."""
    k = keys(i, dict(brim=[(0, (0, 0, 0)), (3, (0, 0, 6)), (5, (0, 0.03, -6)), (7, (0, 0.05, 8)), (10, (-0.2, -0.5, -44)), (12, (-0.26, -0.52, -74)),
                           (13, (-0.28, -0.72, -58)), (14, (-0.3, -0.68, -66)), (15, (-0.3, -0.68, -66))],
                     fill=[(0, 1), (9, 1), (12, 0.15), (15, 0.1)],
                     spill=[(0, (-1.8, -0.45, 0, 0)), (9, (-1.8, -0.45, 0.1, 0.05)), (11, (-1.8, -0.45, 0.9, 0.7)), (13, (-1.7, -0.45, 1.16, 0.84)), (15, (-1.7, -0.45, 1.2, 0.8))]))
    out = splash(i, 8.8, (-1.4, -0.2, 2.3), ((-2.4, -0.6, 0.6), (-1.2, -1.6, 1.0), (-3.0, -1.2, 0.2), (-1.8, 0.2, 1.6), (-0.6, -2.2, 0.4), (-2.0, -2.0, 1.4)), 0.085, 40.0, 0.06) if i > 8 else ()
    return malted(fall(i), wet=out, **k)


# ---------------------------------------------------------------------------------------------------------------------
# The winch vat: slatted winches for lips and a large one on its back, and the wet cloth comes over them as three green ropes
# ---------------------------------------------------------------------------------------------------------------------
def slatted(f, deg, slats=8):
    """A winch of slats between two end discs. A quarter turn is two slats."""
    f.lathe("hole", [(0.1, -HALF + 0.06), (R - 0.12, -HALF + 0.06), (R - 0.12, HALF - 0.06), (0.1, HALF - 0.06)], 24)
    with f.turning("z", deg):
        for i in range(slats):
            with f.frame(turn("z", (i + 0.5) / slats * 360), move(R - 0.03, 0, 0)):
                f.block("lip", (0.09, 0.225, 2 * HALF - 0.1), bevel=0.02)
    for s in (-1, 1):
        f.lathe("wheel", [(0.1, s * (HALF - 0.12)), (R + 0.03, s * (HALF - 0.12)), (R + 0.03, s * HALF), (0.1, s * HALF)][::s], 36)
        f.lathe("gilt", [(R - 0.07, s * (HALF + 0.01)), (R + 0.035, s * (HALF + 0.01)), (R + 0.035, s * (HALF - 0.03))][::-s], 36)


LAY, STRAND = REPEAT, 0.118  # a rope has three strands: how far each goes in one turn, and how thick it is
# Where it leaves the lips, how much of the way it goes, how it strays
ROPES = ((-0.53, 0.94, -0.26, 0.4), (0.0, 1.0, 0.1, 2.3), (0.53, 0.9, 0.34, 4.0))


def strands(f, way, first, n, k=1.0, step=0.0, carry=True):
    """Pieces of the strands of a rope that lies along `way`, a turn long each and all alike. They are counted from the end of the rope, a third
    of a turn apart, so that they move on by three places when the rope runs on by one turn of its strands."""
    fr = np.array(frames(way, first))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    long, i = s[-1], np.arange(len(way))
    u = np.linspace(-0.5, 0.5, 15)
    for q in range(n):
        d = long - ((q + 0.5) / 3 - step) * LAY + u * LAY * 1.02  # from the lips
        on = np.clip(d, 0.0, long)
        j = np.interp(on, s, i)
        x, y, c = (np.stack([np.interp(j, i, fr[:, r, col]) for r in range(3)], 1) for col in (0, 1, 3))
        a = u * TAU
        thick = STRAND * k * np.interp(on, (0, 0.5), (0.72, 1.0)) * np.sqrt(np.clip((long - on) / 0.1, 0.0, 1.0))
        r = np.where((d >= 0) & (d <= long), thick, NONE)
        line = c + (x * np.cos(a)[:, None] + y * np.sin(a)[:, None]) * (thick * 0.98)[:, None]
        mat = "cloth" if q % 3 else "print"
        if carry:
            m = np.eye(4)
            m[:3, 3] = c[7]
            with f.passing(m):
                f.tube(mat, line - c[7], list(r), 9, up=(0.3, 0.5, 0.8))
        else:
            f.tube(mat, line, list(r), 9, up=(0.3, 0.5, 0.8), caps=False)


def roped(f, way, long, step, fan=0.0):
    """Three ropes of wet cloth: they lie side by side on the lower lip and stray from each other further on, or `fan` out as lashes."""
    fr = np.array(frames(way, (0, 1, 0)))
    t = np.linspace(0, 1, POINTS)
    for y, much, stray, beat in ROPES:
        far = t * long
        side = y + stray * (1 + 2 * fan) * np.clip(far / 3.4, 0, 1.3) ** 2 + 0.07 * np.sin(far * 2.1 + beat) * np.clip(far - 0.8, 0, 1)
        w = way + fr[:, :3, 0] * side[:, None] - fr[:, :3, 1] * 0.16
        w = np.stack([np.interp(t * (much if long > 0.6 else 1.0), t, w[:, k]) for k in range(3)], 1)
        w[:, 2] = np.maximum(w[:, 2] + fan * FAN[beat] * t ** 1.5, 2 * STRAND)
        strands(f, w, (0, 1, 0), 3 * BANDS, step=step)


FAN = {0.4: 0.5, 2.3: 0.12, 4.0: -0.75}
REEL = dict(at=(0.08, 0.5), r=0.8, half=0.8)


def reel(f, deg, p):
    """The large winch over the vat, in the saddle. It takes in what the lips pull. In the fall the ropes slump and its end wheels tip over
    outward. About z, in the upright plane, the near side at +z."""
    q, tip = p["flat"], p["tip"]
    r, w = REEL["r"], REEL["half"]
    whole = [scale(1 / (1 + 0.3 * q), 1 / (1 - 0.6 * q), 1)]  # the frame is pressed flat, but wheels are not
    up = move(REEL["at"][0], REEL["at"][1], 0)
    deg *= FULL / 0.84
    with f.frame(up), f.turning("z", deg):
        for i in range(8):
            with f.frame(turn("z", (i + 0.5) * 45), move(r - 0.02, 0, 0)):
                f.block("lip", (0.1, 0.26, 2 * w + 0.24), bevel=0.025)
        for y, *_ in ROPES:
            wound(f, y)
    for s in (-1, 1):
        with f.frame(*whole, up, move(0, -r * (1 - 0.35 * tip), s * w), turn("x", s * 64 * tip), move(0, r, 0)):
            with f.turning("z", deg):
                for i in range(8):
                    with f.frame(turn("z", (i + 0.5) * 45), move(0, 0, s * 0.03)):
                        f.block("lip", (r - 0.12, 0.13, 0.09), (r / 2 + 0.02, 0, 0), bevel=0.02)
            f.lathe("wheel", [(r - 0.13, s * 0.08), (r + 0.03, s * 0.08), (r + 0.03, s * -0.02), (r - 0.13, s * -0.02)][::-s], 44)
            f.lathe("gilt", [(0.02, 0.0), (0.2, 0.0), (0.2, s * 0.14), (0.02, s * 0.14)][::s], 20)
        with f.frame(up):  # what carries it: a post on the saddle of either frame
            f.rod("iron", (0, 0, 0), (0, 0, s * (CHEEK + 0.14)), 0.075, segs=12)
            f.beam("cheek", (0.0, -0.62, s * CHEEK), (0, 0.0, s * CHEEK), 0.2, 0.16, up=(0, 0, 1), bevel=0.04)
            f.lathe("gilt", [(0.02, s * (CHEEK - 0.1)), (0.19, s * (CHEEK - 0.1)), (0.19, s * (CHEEK + 0.12)), (0.02, s * (CHEEK + 0.12))][::s], 20)


def wound(f, y):
    """The rope around the winch, eight turns of its strands closed to a ring, so that it fits the slats."""
    n, far = 24, REEL["r"] + 0.15
    for q in range(n):
        u = np.linspace(-0.5, 0.5, 13)
        b, a = (q / n + u / 8 * 1.02) * TAU, u * TAU
        out = np.stack([np.cos(b), np.sin(b), b * 0], 1)
        line = out * (far + np.cos(a) * STRAND)[:, None] + np.outer(y + np.sin(a) * STRAND, (0, 0, 1))
        f.tube("cloth" if q % 3 else "print", line, STRAND, 8, up=(0.3, 0.5, 0.8), caps=False)


def pool(f, p):
    """Dye on the floor: under the ropes, and in the end all that was in the vat."""
    for (x, y, r), seed, mat, z in ((p["under"], 1, "dye", 0.012), (p["under"], 2, "shine", 0.024), (p["spill"], 3, "dye", 0.008),
                                    (p["spill"], 4, "shine", 0.02)):
        k = 0.62 if mat == "shine" else 1.0
        a = np.arange(40) / 40 * TAU
        edge = k * (1 + 0.1 * np.sin(2 * a + seed) + 0.07 * np.sin(3 * a + 2 * seed) + 0.03 * np.sin(5 * a))
        with f.frame(move(x - (1 - k) * 0.3 * r, y, z)), f.frame(scale(max(r, NONE))):
            f.plate(mat, np.stack([edge * np.cos(a) * 1.15, edge * np.sin(a)], 1), 0.014 / max(r, 0.1))


DYE = dict(tip=0.0, under=(-1.75, -0.1, 1.05), spill=(0.2, 0.5, 0.0))


def dyed(p, **more):
    """A pose of the mangle for the winch: a rope does not roll up as tight as cloth."""
    p = {**REST, **p}
    r, turns = p["curl"]
    a, b = v(*p["tongue"][-2]), v(*p["tongue"][-1])
    longer = tuple((b + unit(np.append(b - a, 0))[:2] * more.pop("long", 0.0)).tolist())
    return {**p, **DYE, "tongue": (*p["tongue"][:-1], longer), "curl": (0.5, 0.36 * min(turns / 1.45, 1.0)), **more}


def drawn_in(p):
    """The near feet not as far out as the mangle has them when it lies flat, or they would touch the edge of the sheet."""
    return {**p, **{k: (p[k][0], max(p[k][1], y), *p[k][2:]) for k, y in (("near", -1.84), ("nhind", -2.05)) if k in p}}


def winch_idle(i):
    return dyed(idle(i))


def winch_hit(i):
    return dyed(hit(i))


def winch_strike(i):
    """The ropes fan out in the air and come down as three lashes."""
    k = keys(i, dict(long=[(0, 0), (5, 0), (7, 0.34), (8, 0.14), (10, 0), (13, 0)],
                     fan=[(0, 0), (4, 0), (6, 1.0), (7, 0.75), (8, 0.5), (10, 0), (13, 0)],
                     look=[(0, START["look"]), (2, (22, 0)), (5, (42, -40)), (7, (46, -40)), (9, (42, -30)), (11, (24, 0)), (13, START["look"])],
                     fore=[(0, 0), (2, 0), (5, 0.38), (6, 0.16), (7, 0), (13, 0)]))  # the winch must not go out of the sheet when it rears
    p = strike(i)
    return dyed({**p, "x": p["x"] - k.pop("fore")}, **k)


def winch_fall(i):
    """The ropes run in and wind up until the winch bursts: its wheels tip over, the ropes slump, and the dye runs out of the vat."""
    k = keys(i, dict(tip=[(0, 0), (8, 0), (10, 1), (11, 0.9), (12, 1), (15, 1)],
                     spill=[(0, DYE["spill"]), (9, DYE["spill"]), (13, (0.2, 0.5, 1.9)), (15, (0.2, 0.5, 2.05))]))
    return dyed(drawn_in(fall(i)), **k)



# ---------------------------------------------------------------------------------------------------------------------
# The rolling mill: iron rolls with grooves, a red-hot bar for a tongue, and a coil of it on its back
# ---------------------------------------------------------------------------------------------------------------------
def grooved(f, deg):
    """A chilled roll with three grooves, and the keys in its ends by which one sees it turn. A quarter turn is one key."""
    line, z = [(0.1, -HALF), (R - 0.03, -HALF), (R, -HALF + 0.03)], -0.63
    for k in range(3):
        line += [(R, z - 0.155), (R - 0.055, z - 0.12), (R - 0.055, z + 0.12), (R, z + 0.155)]
        z += 0.63
    f.lathe("roll", [*line, (R, HALF - 0.03), (R - 0.03, HALF), (0.1, HALF)], 40, crease=30)
    with f.turning("z", deg):
        for i in range(4):
            for z in (-0.86, -0.315, 0.315, 0.86):  # chalk marks of the roller on the barrel
                with f.frame(turn("z", i * 90 + 30), move(R + 0.004, 0, z)):
                    f.block("chalk", (0.014, 0.17, 0.05))
            for s in (-1, 1):
                with f.frame(turn("z", i * 90), move(R * 0.62, 0, s * HALF)):
                    f.block("cheek", (0.16, 0.12, 0.1), bevel=0.02)


BAR = 1.22  # how wide it is
_rng = np.random.default_rng(11)
FLAKES = [(q, u, a, k) for q, u, a, k in zip((np.arange(7) + 0.5) / 7, _rng.permutation(np.linspace(-0.4, 0.4, 7)), _rng.uniform(0, 180, 7),
                                             _rng.uniform(0.7, 1.25, 7))]
CHIP = [(-0.1, -0.02), (-0.05, -0.05), (0.03, -0.045), (0.1, -0.01), (0.06, 0.04), (-0.03, 0.05)]


def redhot(f, way, long, step):
    """A bar that has just left the rolls: yellow in its middle, red at the edges and toward its end. Black scale lies on it and goes along."""
    with f.turning("z", 0):
        f.ribbon("bar", way, BAR, 0.11)
        for s in (-1, 1):
            f.ribbon("hot", way, BAR * np.linspace(0.92, 0.42, 9), 0.012, span=(0.0, 0.93), lift=s * 0.058)
            f.ribbon("white", way, BAR * np.linspace(0.62, 0.02, 9), 0.012, span=(0.0, 0.7), lift=s * 0.066)
    fr = frames(way, (0, 1, 0))
    for s in (-1, 1):
        for b in range(BANDS):
            for q, u, a, k in FLAKES:
                d = (b + q - step) * REPEAT
                shown = min(max((min(d, long - d) - 0.03) / 0.16, NONE), 1.0)
                w = (long - min(max(d, 0.0), long)) / long * (POINTS - 1)
                m = fr[int(w)].copy()
                m[:3, 3] += (way[min(int(w) + 1, POINTS - 1)] - way[int(w)]) * (w - int(w))
                with f.passing(m, move(u * BAR, 0, 0), turn("x", 90), scale(shown * k)):
                    with f.frame(turn("z", a)):
                        f.plate("scale", CHIP, 0.014, -s * 0.078)


def coil(f, deg, p):
    """Strip that has been wound up hot, in the saddle: five turns that lie loose, and glow the more the nearer they are to the middle."""
    w, r1 = 0.62, 0.76
    q = p["flat"]
    with f.frame(move(0.04, 0.16 * (1 - q), 0)):
        with f.turning("z", deg * FULL / r1):
            for i, mat in enumerate(("white", "hot", "hot", "bar", "bar")):
                r = 0.3 + (r1 - 0.3) * i / 4
                n = 60
                a = np.arange(n + 1) / n * TAU
                e = r + 0.012 * np.sin(6 * a + i)  # six bulges, for it turns by a sixth in a loop
                f.ribbon(mat, np.stack([e * np.cos(a), e * np.sin(a), a * 0], 1), 2 * w + 0.05 * (i % 2), 0.055, side=(0, 0, 1))
            for k in range(6):
                for z, t, big in ((-0.32, 0, 1.3), (0.1, 14, 1.0), (0.38, 31, 1.2)):
                    with f.frame(turn("z", 60 * k + t), move(r1 + 0.05, 0, z), turn("y", 90), turn("z", 40 * z)):
                        f.plate("scale", np.array(CHIP) * big, 0.014)
            f.lathe("iron", [(0.02, -CHEEK - 0.16), (0.1, -CHEEK - 0.16), (0.1, CHEEK + 0.16), (0.02, CHEEK + 0.16)], 14)
            for k in range(3):
                with f.frame(turn("z", 120 * k)):
                    f.block("iron", (0.26, 0.1, 2 * w - 0.1), (0.15, 0, 0), bevel=0.02)


def screwdown(f, p):
    """Between the eyes, on a yoke over the arms: the screw that sets the rolls, with its hand wheel. It turns by a spoke in a loop."""
    x, z = p["wheel"][:2]
    with f.frame(move(-0.06 + x, 0, 2.42 + z), turn("y", p["wheel"][2] - 32)):
        f.beam("cheek", (0, -CHEEK, 0), (0, CHEEK, 0), 0.24, 0.2, bevel=0.05)
        f.lathe("gilt", [(0.02, -0.12), (0.24, -0.12), (0.24, 0.12), (0.17, 0.2), (0.02, 0.2)], 24, crease=50)
        f.rod("steel", (0, 0, -0.1), (0, 0, 1.3), 0.085, segs=14)
        for i in range(10):
            f.lathe("steel", [(0.085, 0.24 + 0.085 * i), (0.13, 0.275 + 0.085 * i), (0.085, 0.31 + 0.085 * i)], 14)
        with f.frame(move(0, 0, 1.22)):
            f.ring("wheel", 0.52, 0.065, segs=44, thin=12)
            with f.turning("z", 60 * p["step"] + p["wheel"][3]):
                for i in range(6):
                    with f.frame(turn("z", 60 * i)):
                        f.rod("wheel", (0.1, 0, 0), (0.52, 0, 0), 0.042, segs=8)
                        f.ball("gilt", (0.61, 0, 0), 0.075, 12)
            f.lathe("gilt", [(0.02, -0.1), (0.16, -0.1), (0.16, 0.1), (0.08, 0.17), (0.02, 0.17)], 18, crease=50)


def fumes(f, p):
    """Smoke of the hot iron where it lies crushed in the end."""
    for k, (x, y, z, big, age) in enumerate(p["smoke"]):
        wisp(f, SHEET, drift(SHEET, (x, y, z), 0.25 * age + 0.1 * k, 1.5 * age), big, age, seed=k + 1, lean=60)


SPARKS = 18
HEAT = dict(wheel=(0.0, 0.0, 0.0, 0.0), smoke=((0.6, -0.4, 1.1, 0.0, 0.0), (-0.2, 0.4, 0.9, 0.0, 0.0), (1.3, 0.2, 1.0, 0.0, 0.0)))


def heated(p, wet=(), **more):
    """A pose of the mangle for the mill: a bar bends wider than cloth, and what drops from it are sparks."""
    p = {**REST, **p}
    r, turns = p["curl"]
    wet = (*p["wet"], *wet)
    return {**p, **HEAT, "curl": (max(r, 0.2) * 1.25, turns * 0.72), **more, "wet": (*wet, *((0, 0, 0, 0),) * (SPARKS - len(wet)))}


SPRAY = ((-1.2, -0.9, 3.0), (0.8, -1.4, 4.2), (-0.4, 1.0, 4.6), (1.8, -0.6, 2.6), (-0.6, 0.4, 1.4), (0.3, -1.8, 1.6), (1.2, 0.8, 3.6),
         (2.4, -1.2, 3.8), (-0.2, -0.4, 5.2))


def steel_idle(i):
    return heated(idle(i))


def steel_hit(i):
    k = keys(i, dict(wheel=[(0, (0, 0, 0, 0)), (1, (0.02, -0.22, 4, 50)), (3, (0, 0.1, -5, -20)), (5, (0, 0, 1, 6)), (7, (0, 0, 0, 0))]))
    return heated(hit(i), splash(i, 0.4, (-0.6, -0.3, 1.5), SPRAY, 0.07) if 0 < i < 7 else (), **k)


def steel_strike(i):
    """The bar shoots out between the rolls and throws sparks where it lands."""
    look = keys(i, dict(look=[(0, START["look"]), (2, (22, 0)), (5, (42, -40)), (7, (46, -40)), (9, (42, -30)), (11, (24, 0)), (13, START["look"])],
                        back=[(0, 0), (6, 0), (7, 0.12), (8, 0.1), (10, 0), (13, 0)],
                        wheel=[(0, (0, 0, 0, 0)), (4, (0, 0, 0, -60)), (7, (0, 0.05, 0, -240)), (11, (0, -0.06, 0, 60)), (13, (0, 0, 0, 0))]))
    p = strike(i)
    back = look.pop("back")
    # It bends wide, but not out of the sheet
    p = {**p, "x": p["x"] + back, "tongue": tuple((x + back * k / 4, z) for k, (x, z) in enumerate(p["tongue"]))}
    return heated(p, splash(i, 6.2, (-3.3, -0.4, 2.1), SPRAY, 0.085) if 6 < i < 12 else (), **look)


def steel_fall(i):
    """The bar runs in, the coil is one turn too large, and it lies under its own iron and smokes."""
    k = keys(i, dict(wheel=[(0, (0, 0, 0, 0)), (3, (0, 0.04, 0, 90)), (6, (0, 0.12, 0, 420)), (8, (0, 0.1, 3, 540)), (10, (-0.5, -0.62, 24, 560)),
                            (11, (-0.46, -0.44, 12, 590)), (13, (-0.52, -0.6, 27, 600)), (15, (-0.52, -0.6, 27, 600))]))
    age = [max((i - s) / 6.5, 0.0) for s in (9.4, 10.6, 11.6)]
    age = [min(a, 0.56 + 0.25 * max(a - 0.56, 0.0)) for a in age]  # still clouds in the last picture, older ones are streaks
    smoke = tuple((*q[:3], b if a > 0 else 0.0, a) for q, a, b in zip(HEAT["smoke"], age, (0.62, 0.5, 0.56)))
    return heated(drawn_in(fall(i)), splash(i, 8.8, (-0.6, -0.6, 0.9), SPRAY, 0.08, 14.0, 0.06) if i > 8 else (), smoke=smoke, **k)



STUFFS = {
    "cheek": stuff((92, 170, 130), (8, 46, 42), 1.0, 0.5),
          "web": stuff((116, 196, 154), (8, 46, 42), 1.0, 0.34),
          "wheel": stuff((196, 84, 58), (72, 20, 14), 1.0, 0.45),
          "lip": stuff((255, 236, 194), (98, 62, 30), 0.8, 0.3),
          "seam": stuff((188, 142, 92), (98, 62, 30), 1.0, 0.0, 0.0),
          "cloth": stuff((226, 62, 78), (92, 10, 26), 1.0, 0.3),
          "print": stuff((255, 240, 212), (110, 30, 36), 0.6, 0.0, 0.45),
          "iris": stuff((255, 122, 40), (120, 34, 6), 1.0, 0.0, 0.8, True),
          "pupil": stuff((36, 26, 40), (14, 10, 18), 1.0, 0.0, 0.8),
          "water": stuff((186, 232, 236), (24, 70, 84), 0.9, 0.0, 0.8),
          }
MILL = {
    **STUFFS,
    "cheek": stuff((112, 178, 82), (22, 54, 20), 1.0, 0.5),
    "web": stuff((160, 210, 110), (22, 54, 20), 1.0, 0.34),
    "wheel": stuff((206, 58, 48), (72, 12, 14), 1.0, 0.45),
    "copper": stuff((190, 116, 66), (70, 34, 14), 1.0, 0.5),  # the grist case is a cask
    "copper2": stuff((255, 204, 72), (104, 56, 6), 1.0, 0.3),
    "flute": stuff((190, 204, 222), (34, 42, 64), 1.0, 0.4),
    "board": stuff((214, 140, 84), (78, 40, 20), 1.0, 0.36),
    "strap": stuff((104, 112, 146), (22, 22, 38), 1.0, 0.5),
    "belt": stuff((150, 82, 52), (56, 24, 12), 1.0, 0.45),
    "grist": stuff((255, 208, 106), (128, 74, 14), 1.0, 0.3, 0.9),
    "corn": stuff((255, 238, 172), (128, 74, 14), 0.9, 0.0, 0.8),
    "husk": stuff((222, 142, 56), (112, 54, 10), 1.0, 0.0, 0.8),
    "water": stuff((255, 226, 132), (128, 74, 14), 1.0, 0.0, 0.8),
    "iris": stuff((255, 206, 70), (128, 62, 6), 1.0, 0.0, 0.8, True),
}
VAT = {
    **STUFFS,
    "cheek": stuff((222, 92, 62), (84, 20, 16), 1.0, 0.42),
    "web": stuff((246, 142, 92), (84, 20, 16), 1.0, 0.3),
    "wheel": stuff((72, 118, 158), (12, 26, 52), 1.0, 0.45),
    "copper": stuff((186, 124, 80), (70, 36, 18), 1.0, 0.5),  # the vat is of wood
    "copper2": stuff((255, 204, 72), (104, 56, 6), 1.0, 0.3),
    "lip": stuff((255, 232, 182), (98, 62, 30), 0.9, 0.3),
    "cloth": stuff((66, 186, 92), (6, 54, 34), 1.0, 0.25),
    "print": stuff((166, 234, 116), (16, 74, 34), 1.0, 0.15),
    "dye": stuff((34, 128, 82), (4, 44, 34), 1.0, 0.15),
    "shine": stuff((92, 204, 118), (6, 54, 34), 1.0, 0.0, 0.0),
    "water": stuff((150, 236, 130), (8, 64, 38), 1.0, 0.0, 0.8),
    "iris": stuff((255, 236, 130), (120, 70, 6), 1.0, 0.0, 0.8, True),
}
MILLED = {
    **STUFFS,
    "cheek": stuff((112, 126, 168), (24, 26, 50), 1.0, 0.46),
    "web": stuff((150, 166, 206), (24, 26, 50), 1.0, 0.3),
    "wheel": stuff((236, 176, 56), (98, 54, 8), 1.0, 0.4),
    "gilt": stuff((224, 232, 244), (40, 48, 74), 0.9, 0.3),  # its trim is bright steel
    "copper": stuff((92, 82, 104), (28, 20, 36), 1.0, 0.5),  # and its belly a furnace of iron
    "copper2": stuff((255, 150, 60), (120, 40, 6), 1.0, 0.0, 0.8, True),
    "brass": stuff((224, 232, 244), (40, 48, 74), 0.9, 0.3),
    "roll": stuff((206, 216, 232), (36, 44, 70), 1.0, 0.4),
    "chalk": stuff((255, 252, 240), (90, 90, 110), 0.5, 0.0, 0.0),
    "bar": stuff((255, 74, 30), (128, 14, 6), 1.0, 0.0, 0.9, True),
    "hot": stuff((255, 148, 38), (150, 40, 4), 1.0, 0.0, 0.0, True),
    "white": stuff((255, 226, 112), (170, 80, 6), 1.0, 0.0, 0.0, True),
    "scale": stuff((122, 34, 30), (60, 10, 12), 1.0, 0.0, 0.0),
    "cloth": stuff((255, 74, 30), (128, 14, 6), 1.0, 0.0, 0.9, True),
    "water": stuff((255, 230, 120), (190, 80, 8), 1.0, 0.0, 0.7, True),
    "iris": stuff((255, 214, 70), (150, 60, 6), 1.0, 0.0, 0.8, True),
}
FOES = {
    "mangle": dict(make=functools.partial(mangle, sycamore, linen), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(92, 128, 6),
                   stuffs=STUFFS, **VIEW),
    "mangle_malt": dict(make=functools.partial(mangle, fluted, grist, back=pulley, hat=hopper, heap=poured, name="HOPE"),
                        clips=dict(idle=malt_idle, hit=malt_hit, strike=malt_strike, fall=malt_fall), room=(88, 40, 20), stuffs=MILL, **VIEW),
    "mangle_winch": dict(make=functools.partial(mangle, slatted, roped, back=reel, heap=pool, name="VAT"),
                         clips=dict(idle=winch_idle, hit=winch_hit, strike=winch_strike, fall=winch_fall), room=(92, 100, 12), stuffs=VAT, **VIEW),
    "mangle_steel": dict(make=functools.partial(mangle, grooved, redhot, back=coil, hat=screwdown, heap=fumes, name="IRON"),
                         clips=dict(idle=steel_idle, hit=steel_hit, strike=steel_strike, fall=steel_fall), room=(92, 90, 12), stuffs=MILLED, **VIEW),
}
