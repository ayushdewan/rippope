"""The mangle, awake: a toad of cast iron. The two frames are its cheeks, the sycamore rollers its lips and the pressure screws that stand on
them its eyes, with the slot of the screw for a pupil. It has no teeth and needs none. The great wheel is where a toad has its ear, the wash
copper is the belly, the cloth that waits to be pressed is rolled up on its back, and the end of it, wet, is the tongue.

The cloth is one strip. It leaves the roll on the back, goes between the rollers and ends in a curl on the floor, and all that turns, turns
by as much of it as runs through: `paid` says how much that is. The top roller hangs in two arms that swing about the shaft of the great wheel,
so the pinion on it stays in mesh however wide the mouth opens.

Lips and cloth are parts to be exchanged: `mangle(LIP, CLOTH, **pose)`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, joint, turned
from kit import TAU, Foe, about, aim, apply, curve, frames, keys, move, reach, scale, stuff, turn, unit, v
from still import play, shift

NONE = 1e-4
FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x to the right as seen, y up, z out
VIEW = dict(yaw=38, raised=8)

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


def brow(f):
    """The rail between the arms, that carries the name of the maker."""
    w = CHEEK - 0.08
    top = curve([(w, 0.0, 0.3), (0.84, 0.0, 0.31), (0.5, 0.0, 0.45), (0.0, 0.0, 0.54), (-0.5, 0.0, 0.45), (-0.84, 0.0, 0.31), (-w, 0.0, 0.3)], 25)[:,
            [0, 2]]
    poly = np.vstack([[(-w, 0.0), (w, 0.0)], top])
    with f.frame(move(-0.62, 0, 2.2), turn("y", 14), FACE):
        f.plate("cheek", poly, 0.14)
        rim(f, "gilt", inset(poly, 0.035), inset(poly, 0.07), 0.02, 0.072)
        with f.frame(move(-0.605, 0.15, 0.08)):
            f.write_line("gilt", "ANDERTON", 0.17, 0.2, 0.03, 0.32)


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


def mangle(lip, cloth, **pose):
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
                bolt(f, -b, r)
            # From the roll to the lips, and the dark behind them
            with f.frame(move(0, 0, 0.9), scale(1, 1, 1 - 0.6 * q), move(0, 0, -0.9)):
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
                    brow(f)
                    for s in (-1, 1):
                        eye(f, p, s)
        cloth(f, way, long, p["step"])
        drops(f, p)
    for name in LIMBS:
        limb(f, p, name, head @ body)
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
FOES = {
    "mangle": dict(make=functools.partial(mangle, sycamore, linen), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(92, 128, 6),
                   stuffs=STUFFS, **VIEW),
        }
