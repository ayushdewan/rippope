"""The load that walks: two hooped bales of cotton are jaws without teeth, and something looks out of the dark between them. Hawsers are its arms
and bale hooks its hands, it stands in a docker's boots, and the crane that should lift it has grown out of its head: with a parcel on the hook
it fishes for whoever comes near, as angler fish do.

What it carries is a part to be exchanged, and so are the thing on the hook and the crane: `stevedore(LOAD, BAIT, JIB, **pose)`.
- A load is `load(f, p, low, high)`. It fills the boxes LOW and HIGH around the middles of the two jaws. `tumbled` takes each of its pieces, up to
  ten, from there to a place in the heap when it bursts, so sacks, crates or casks need no fall of their own. `sacks`, `truck` and `crates` are
  the other three, each with a heap of its own.
- A bait is `bait(f, p)`. It hangs down from the origin, which lies in the bowl of the hook.
- A jib is `jib(f, p)`, in the frame of the upper jaw. It returns the middle of the wheel at its tip and the place where the rope leaves the drum.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import turned
from kit import LETTERS, TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play

VIEW = dict(yaw=40, raised=8)
FACING = facing(**VIEW)
NONE = 1e-4

LOW, HIGH = (2.6, 2.2, 1.14), (2.76, 2.3, 0.9)  # how long, wide and high the two jaws are
HINGE = (1.12, 0.1)  # where the upper jaw turns: behind, and above the lower one
ROPE, WHEEL = 0.5, 0.24  # how far the hook hangs below the wheel at the tip of the jib, and how large that wheel is
FOOT = (0.98, 0.0, HIGH[2] / 2 + 0.02)  # where a jib stands on the upper jaw
ARM = 0.98  # half an arm
THIGH, SHIN = 0.5, 0.46

REST = dict(
    hips=(0.0, 0.0, 0.98),  # the middle of the underside of the lower jaw
    twist=0.0,
    roll=0.0,  # toward the viewer
    pitch=2.0,  # leaning back
    gape=11.0,  # how far the upper jaw is open
    slide=(0.0, 0.0, 0.0, 0.0),  # the upper jaw out of its place: back, to the far side, up, and turned
    luff=0.0,  # the jib leaning forward
    flex=0.0,  # its tip bent down
    slew=9.0,  # the jib turned to the far side
    swing=4.0,  # the rope, forward
    sway=0.0,  # the rope, sideways
    bob=0.0,  # the bait on the hook
    # Feet: where the ankle is over the floor, which way the toes point (0 ahead, 90 to the viewer), how far the toes are up
    near=(0.34, -0.66, 0.0, 26.0, 0.0),
    far=(-0.36, 0.62, 0.0, -4.0, 0.0),
    over=(0.0, 0.0),  # how far each boot has fallen over
    # Hands: where the wrist is seen from the hips, which way the hook points (180 ahead, 270 down), how far to the viewer, and how it is rolled
    lefthand=(0.85, -1.75, 0.08, 254.0, 0.0, 0.0),
    righthand=(-1.9, 1.15, 0.24, 170.0, -6.0, 0.0),
    lids=0.0,
    look=(-0.1, 0.15),
    drum=0.0,
    fluff=0.0,  # 0..1: cotton that a blow drives out between the jaws
    dust=0.0,
    burst=0.0,  # frames since the hoops gave
    dark=1.0,  # what is between the jaws
    stand=None,  # where the hips were when the load burst: the trousers do not know yet
    slump=0.0,  # 1: they lie about the boots
    wreck=0.0,  # how far the jib has come down
    loose=0.0,  # how far the hook has gone from where the rope would hold it to where it ends on the floor
)


# ---------------------------------------------------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------------------------------------------------
def at(m, *q):
    return (m @ v(*q, 1))[:3]


def bent(a, b, l0, l1, way):
    """The joint between two bars from `a` toward `b` that gives toward `way`, and where the second bar ends."""
    d = b - a
    n = min(max(np.linalg.norm(d), abs(l0 - l1) + 1e-3), (l0 + l1) * 0.9995)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    way = np.array(way, float)
    return a + w * k + unit(way - w * w.dot(way)) * math.sqrt(max(l0 * l0 - k * k, 0.0)), a + w * n


def between(a, b, w, hop=0.0):
    """A frame on the way from `a` to `b`, turning about one axis; `hop` is how high it flies over the straight line."""
    r = b[:3, :3] @ a[:3, :3].T
    t = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(r) - 1) / 2))))
    axis = v(r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1])
    m = np.eye(4)
    m[:3, :3] = (turn(unit(axis), t * w) @ a)[:3, :3] if t > 0.01 else a[:3, :3]
    m[:3, 3] = a[:3, 3] + (b[:3, 3] - a[:3, 3]) * w
    m[2, 3] += hop
    return m


def seen(place, turned_by=(0.0, 0.0, 0.0)):
    """A frame told as the viewer sees it: right, away and up, then turned about z, y and x."""
    rz, ry, rx = turned_by
    return turn("z", -VIEW["yaw"]) @ move(*place) @ turn("z", rz) @ turn("y", ry) @ turn("x", rx)


def loft(f, mat, rings, thick=1.0, ends=(False, False)):
    """A skin over closed outlines of equal numbers of points, which run counterclockwise about the way from one to the next. `ends` says
    whether the first and the last of them are closed."""
    r = np.array(rings, float)
    n, k = r.shape[0], r.shape[1] + 1
    r = np.concatenate([r, r[:, :1]], 1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=2).mean(1))])
    wide = r[int(np.argmax(np.ptp(r, 1).sum(1)))]
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(wide, axis=0), axis=1))])
    weld = np.arange(n * k)
    weld[k - 1 :: k] -= k - 1
    tri = [t for i in range(n - 1) for j in range(k - 1) for q in (i * k + j,) for t in ((q, q + 1, q + k), (q + 1, q + k + 1, q + k))]
    last = (n - 1) * k
    tri += [(0, q + 1, q) for q in range(1, k - 2)] * ends[0] + [(last, last + q, last + q + 1) for q in range(1, k - 2)] * ends[1]
    return f.add(mat, r.reshape(-1, 3), tri, True, None, (np.repeat(far, k), np.tile(around, n), thick), weld)


def fan(f, mat, outline, z=0.0):
    """A round flat patch in the x-y plane, seen from +z."""
    p = np.array(outline, float)
    n = len(p)
    pts = np.column_stack([np.vstack([p, p.mean(0)]), np.full(n + 1, z)])
    return f.add(mat, pts, [(i, (i + 1) % n, n) for i in range(n)])


def painted(f, mat, lines, wide, put):
    """Strokes of a brush on a surface: `put` takes flat points to it."""
    with f.named("print"), f.turning("z", 0):
        for line in lines:
            p = curve(line, 8) if len(line) == 2 else np.array(line, float)
            d = np.gradient(p, axis=0)
            d /= np.linalg.norm(d, axis=1)[:, None]
            s = np.stack([-d[:, 1], d[:, 0]], 1) * wide / 2
            k = len(p)
            f.add(mat, put(np.vstack([p - s, p + s])), [t for i in range(k - 1) for t in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))])


# Stencilled letters are held together by bridges, which stay bare.
STENCIL = {"R": [[(0, 0), (0, 0.46)], [(0, 0.54), (0, 1)], [(0.1, 0.95), *LETTERS["R"][0][0][2:-2], (0.1, 0.5)], [(0.24, 0.42), (0.52, 0)]],
           "H": [[(0, 0), (0, 1)], [(0.58, 0), (0.58, 1)], [(0.11, 0.5), (0.47, 0.5)]]}


def brushed(letter, high, x, z):
    return [[(x + a * high, z + b * high) for a, b in line] for line in STENCIL[letter]]


# ---------------------------------------------------------------------------------------------------------------------
# The load
# ---------------------------------------------------------------------------------------------------------------------
# Where ten pieces of a load end, as `seen`, and then: frames until each sets off, frames it flies, how high it hops. The first five are the
# lower jaw from the front to the back, then the upper one. They leave the boots free, which stand at (-0.67, 0.24) and (0.68, -0.29), with white
# cotton behind them.
HEAP = [
    ((-2.15, 1.3, 0.62), (97, 32, 0), 0.4, 5.0, 0.3),
    ((-1.5, 2.7, 0.36), (80, 90, 0), 1.0, 5.0, 0.2),
    ((-0.3, 2.9, 0.36), (95, 88, 0), 1.2, 5.0, 0.1),
    ((0.9, 2.7, 0.36), (100, 92, 0), 0.8, 5.0, 0.2),
    ((1.42, 1.2, 0.36), (12, 86, 0), 0.4, 5.0, 0.3),
    ((-1.2, 2.7, 1.05), (100, 66, 0), 0.6, 6.0, 0.5),
    ((0.2, 1.35, 0.5), (93, -9, 0), 1.0, 6.0, 0.5),
    ((1.08, 2.1, 1.0), (-8, 74, 0), 1.4, 6.0, 0.5),
    ((-0.1, 3.0, 1.1), (95, 80, 0), 1.0, 6.0, 0.5),
    ((0.75, 2.9, 1.08), (85, 78, 8), 0.2, 7.0, 0.6),
]


def tumbled(p, n, m, heap=HEAP, soft=0.16):
    """Piece `n` of a load that stands at `m`: where it is now that the load has burst, and how flat the blow of landing makes it, if it is `soft`."""
    place, turned_by, late, fly, hop = heap[n]
    t = p["burst"] - late
    if t <= 0:
        return m
    q = min(t / fly, 1.0)
    now = between(m, seen(place, turned_by), q)
    # It falls faster and faster, and gets up once more a little
    now[2, 3] = m[2, 3] + (place[2] - m[2, 3]) * q * q + hop * 4 * q * (1 - q)
    b = min(max((t - fly) / 3, 0.0), 1.0)
    now[2, 3] += 0.14 * 4 * b * (1 - b)
    flat = soft * max(0.0, 1 - abs(t - fly) / 1.2)
    ground = place[2] - 0.3
    return move(0, 0, ground) @ scale(1 + flat * 0.4, 1 + flat * 0.4, 1 - flat) @ move(0, 0, -ground) @ now


def pillow(hy, hz, r, soft):
    """Half sizes, the radius of the corners, and how far the sides stand out: the outline of a bale across its length."""
    out = []
    for cy, cz, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        c = v(cy * (hy - r), cz * (hz - r))
        for t in np.linspace(0, 90, 6):
            q = math.radians(a + t)
            out.append(c + r * v(math.cos(q), math.sin(q)))
        b = math.radians(a + 90)
        n = v(math.cos(b), math.sin(b))
        along = v(-n[1], n[0])
        # Along the side to the next corner
        e = 2 * (hy - r) if abs(n[1]) > 0.5 else 2 * (hz - r)
        for t in np.linspace(0, 1, 8)[1:-1]:
            out.append(c + r * n + along * e * t + n * soft * 4 * t * (1 - t))
    return np.array(out)


def swell(t):
    """How far the cotton stands out between two hoops."""
    return 0.955 + 0.075 * max(math.sin(math.pi * min(max(t, 0.0), 1.0)), 0.0) ** 0.6


def lap(f, p, long, hy, hz, first, last, seed):
    """What lies between two hoops, in its sacking; the origin is its middle. Cut ends show the cotton."""
    puff = min(p["burst"] / 4, 1.0)
    rng = np.random.default_rng(seed)
    folds = rng.uniform(0, TAU, 3)
    n = len(pillow(1, 1, 0.2, 0))
    a = np.arange(n) / n * TAU
    mat = "sacking" if seed < 5 else "sacking2"

    def ring(t, inset=0.0):
        k = swell(t)
        q = pillow(hy * k - inset, hz * k - inset, 0.2 + 0.14 * puff, 0.035)
        # Folds run out from under the hoops
        near = math.exp(-min(t - (-1 if first else 0), (2 if last else 1) - t) / 0.2)
        w = 0.016 * near * (np.sin(a * 13 + folds[0]) + np.sin(a * 21 + folds[1]) + 0.6 * np.sin(a * 34 + folds[2]))
        return q * (1 + w / np.linalg.norm(q, axis=1))[:, None]

    def row(x, q):
        return np.column_stack([np.full(len(q), x), q])

    # The outer ends of a bale are rounded
    r = 0.17
    x0, x1 = -long / 2, long / 2
    bend = [(r * (1 - math.sin(b)), r * (1 - math.cos(b))) for b in np.linspace(0, math.pi / 2, 5)]
    start = [(-x, i) for x, i in bend[::-1]] if first else [(0.0, 0.0)]
    end = bend if last else [(0.0, 0.0)]
    between_them = [t for t in np.linspace(0, 1, 11)[1:-1] if (not first or t * long > r + 0.03) and (not last or (1 - t) * long > r + 0.03)]
    rings = [row(x0 - x, ring(-x / long, i)) for x, i in start] + [row(x0 + long * t, ring(t)) for t in between_them] + [row(x1 - x, ring(1 - x / long, i)) for x, i in end]
    caps = []
    for s, edge in ((-1, rings[0]), (1, rings[-1])):
        mid = edge.mean(0)
        high = 0.03 if (first if s < 0 else last) else 0.05 + 0.13 * puff
        cap = [mid + (edge - mid) * k + v(s * high * math.sqrt(1 - k * k), 0, 0) for k in (1.0, 0.94, 0.8, 0.55, 0.25, 0.06)]
        caps.append(cap if s > 0 else cap[::-1])
    # The outer end is one skin with the rest
    loft(f, mat, (caps[0][:-1] if first else []) + rings + (caps[1][1:] if last else []), ends=(first, last))
    # Nobody sees the cut ends before the load bursts, so the light looks for them where they are then, high above all shade
    for mine, cap, shut in ((not first, caps[0], (True, False)), (not last, caps[1], (False, True))):
        if mine:
            with f.passing(np.eye(4), lit=move(0, 0, 60) @ f.at):
                loft(f, "cotton", cap, ends=shut)


def tear(f, wide, high, seed):
    """A hole in the sacking, on the sheet of the frame, and the cotton that wells out of it."""
    rng = np.random.default_rng(seed)
    a = np.arange(30) / 30 * TAU
    q = 1 + 0.16 * np.sin(3 * a + rng.uniform(0, 6)) + 0.12 * np.sin(5 * a + rng.uniform(0, 6)) + 0.07 * np.sin(9 * a + rng.uniform(0, 6))
    edge = np.stack([np.cos(a) * wide * q, np.sin(a) * high * q], 1)
    loft(f, "cotton", [np.column_stack([edge * k, np.full(30, z)]) for k, z in ((1.0, -0.05), (1.02, 0.03), (0.9, 0.08), (0.65, 0.11), (0.3, 0.125), (0.08, 0.125))], ends=(False, True))


def hoop(f, x, hy, hz, spring, seed):
    """A band of iron around the load at `x`, with its buckle on the near side. `spring` opens it."""
    q = pillow(hy, hz, 0.2, 0.012)
    k = int(np.argmin(q[:, 0] * 2 + abs(q[:, 1] - hz * 0.45)))
    q = np.vstack([np.roll(q, -k, 0), q[k : k + 1]])
    if spring > 0:
        # The strap keeps its length and its kinks, but each bend gives
        d = np.diff(q, axis=0)
        far = np.linalg.norm(d, axis=1)
        a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        mid = a[len(a) // 2]
        a = mid + (a - mid) * (1 - 0.2 * spring) + 0.22 * spring * np.sin(np.arange(len(a)) * 0.35 + seed)
        steps = np.stack([np.cos(a), np.sin(a)], 1) * far[:, None]
        w = np.vstack([[0, 0], np.cumsum(steps, 0)])
        q = w - w.mean(0) + q.mean(0) * (1 - spring)
    path = np.column_stack([np.full(len(q), x), q])
    f.ribbon("hoop", path, 0.17, 0.04, side=(1, 0, 0))
    i = 2
    out = unit(np.cross(unit(path[i + 1] - path[i - 1]), (1, 0, 0)))
    with f.frame(aim(path[i], out, up=(1, 0, 0))):
        f.block("brass", (0.21, 0.17, 0.07), (0, 0, 0.02), 0.02)
        f.block("hole", (0.05, 0.1, 0.02), (0, 0, 0.055))


# Where the eight hoops end that spring off, as `seen`, and frames until each gives
STRAPS = [((-1.9, 0.3, 0.08), (70, 86, 0), 0.0), ((-0.9, 2.9, 0.6), (20, 60, 0), 0.8), ((1.0, 0.1, 0.08), (-25, 88, 0), 1.2), ((0.4, 3.0, 0.7), (40, 78, 0), 0.6),
          ((-1.3, 3.0, 0.5), (50, 72, 0), 0.3), ((-0.5, 2.3, 1.3), (60, 66, 0), 0.8), ((0.3, 3.0, 0.6), (40, 80, 0), 0.2), ((0.5, 3.0, 0.5), (-50, 76, 0), 0.5)]


def bales(f, p, low, high):
    """Two bales of cotton as they come off the lighter, five laps each between four hoops, marked for Red Hook."""
    for j, (jaw, (long, wide, tall)) in enumerate(((low, LOW), (high, HIGH))):
        cuts = np.array([-0.5, -0.3, -0.1, 0.1, 0.3, 0.5]) * long
        for i in range(5):
            here = jaw @ move((cuts[i] + cuts[i + 1]) / 2, 0, 0)
            n = j * 5 + i
            puff = min(p["burst"] / 4, 1.0)
            with f.frame(tumbled(p, n, here), scale(1 + 0.3 * puff, 1 + 0.03 * puff, 1 + 0.03 * puff)):
                step = cuts[i + 1] - cuts[i]
                lap(f, p, step, wide / 2, tall / 2, i == 0, i == 4, n)
                side = lambda q: np.column_stack([q[:, 0], [-wide / 2 * swell(x / step + 0.5) - 0.045 for x in q[:, 0]], q[:, 1]])
                hole = {1: (-0.02, -0.26, 0.17, 0.13), 5: (0.02, -0.2, 0.13, 0.17), 8: (0.0, 0.14, 0.17, 0.12)}.get(n)
                if hole:
                    with f.frame(move(*side(np.array([hole[:2]]))[0]), turn("x", 90)):
                        tear(f, *hole[2:], n)
                letter = {6: "R", 7: "H"}.get(n)
                if letter:
                    painted(f, "paint", brushed(letter, 0.6, -0.16, -0.3), 0.115, side)
                if i == 0:
                    lips(f, wide, tall, step, 1 if j == 0 else -1)
                if n == 0:
                    front = lambda q: np.column_stack([np.full(len(q), -step / 2 - 0.05), -q[:, 0], q[:, 1]])
                    painted(f, "paint", brushed("R", 0.5, -0.42, -0.42) + brushed("H", 0.5, 0.1, -0.42), 0.1, front)
        for i in range(4):
            place, turned_by, late = STRAPS[j * 4 + i]
            t = p["burst"] - late
            q = min(max(t / 5, 0.0), 1.0)
            m = between(jaw @ move(cuts[i + 1], 0, 0), seen(place, turned_by), q, 0.9 * 4 * q * (1 - q)) if q > 0 else jaw @ move(cuts[i + 1], 0, 0)
            with f.frame(m):
                hoop(f, 0.0, wide / 2 * 0.985, tall / 2 * 0.985, min(max(t * 1.2, 0.0), 1.0), i + j * 4)


def lips(f, wide, tall, long, s):
    """The seam at the front end of a bale, sewn with twine; `s` is up for the lower one."""
    x = -long / 2 - 0.045
    n = 9
    for i in range(n):
        y = (i / (n - 1) - 0.5) * (wide - 0.55)
        z = s * (tall / 2 - 0.15)
        f.rod("twine", (x + 0.02, y - 0.05, z - 0.09), (x + 0.02, y + 0.05, z + 0.09), 0.026, segs=8)
    f.tube("twine", [(x + 0.03, y, s * (tall / 2 - 0.15)) for y in np.linspace(-wide / 2 + 0.24, wide / 2 - 0.24, 12)], 0.018, 8)


# ---------------------------------------------------------------------------------------------------------------------
# The bait and the crane
# ---------------------------------------------------------------------------------------------------------------------
def parcel(f, p):
    """A parcel in brown paper with a red ribbon. Nobody has sent it."""
    x, y, z = 0.78, 0.7, 0.62
    f.tube("lake", curve([(0, 0.0, 0.03), (0.0, 0.16, -0.06), (0, 0.17, -0.24)], 10), 0.035, 10)
    f.tube("lake", curve([(0, 0.0, 0.03), (0.0, -0.16, -0.06), (0, -0.17, -0.24)], 10), 0.035, 10)
    with f.frame(move(0, 0, -0.24 - z / 2)):
        f.block("kraft", (x, y, z), bevel=0.04)
        for size in ((x + 0.04, 0.13, z + 0.04), (0.13, y + 0.04, z + 0.04)):
            f.block("lake", size, bevel=0.03)
        # The bow, and a label that is turned to whoever is meant
        for s in (-1, 1):
            for w in (-1, 1):
                f.tube("lake", curve([(0, 0, z / 2 + 0.02), (s * 0.2, w * 0.16, z / 2 + 0.16), (s * 0.32, w * 0.24, z / 2 + 0.05), (0, 0, z / 2 + 0.03)], 16), 0.05, 8, flat=0.4)
        with f.frame(move(-x / 2 - 0.05, -0.2, -0.08), turn("x", 14)):
            f.block("paper", (0.02, 0.26, 0.17), bevel=0.0)


def spar(p):
    """The bent timber of the jib: it keeps its length, whatever it leans and however its tip gives."""
    n = 44
    s = np.linspace(0, 1, n)
    a = np.interp(s, [0, 0.12, 0.3, 0.46, 0.62, 0.8, 1.0], [90, 98, 134, 166, 184, 199, 210]) + p["luff"] * np.minimum(s / 0.1, 1) + p["flex"] * s * s
    a = np.radians(np.convolve(np.pad(a, 3, "edge"), np.ones(7) / 7, "valid"))
    step = 5.15 / (n - 1)
    x = np.concatenate([[0], np.cumsum(np.cos(a[1:]) * step)])
    z = np.concatenate([[0], np.cumsum(np.sin(a[1:]) * step)])
    return np.stack([x, x * 0, z], 1)


def pulley(f, p, way):
    """The wheel at the tip of a jib that takes `way`, in its two cheeks. Returns its middle."""
    tip = way[-1] + unit(way[-1] - way[-2]) * 0.12
    for y in (-0.13, 0.13):
        f.beam("hoop", way[-5] + v(0, y, 0), tip + unit(way[-1] - way[-2]) * 0.1 + v(0, y, 0), 0.05, 0.2, up=(0, 0, 1), bevel=0.02)
    with f.frame(move(*tip), turn("x", 90)):
        with f.turning("z", p["swing"]):
            f.lathe("brass", [(0.05, -0.08), (WHEEL + 0.05, -0.08), (WHEEL + 0.05, -0.05), (WHEEL - 0.02, 0), (WHEEL + 0.05, 0.05), (WHEEL + 0.05, 0.08), (0.05, 0.08)], 26)
        f.lathe("hoop", [(0.02, -0.2), (0.075, -0.2), (0.075, 0.2), (0.02, 0.2)], 12)
    return tip


def winch(f, p, rel):
    """Drum, wheel and crank on two cheeks; `rel` is the middle of the drum."""
    for y in (-0.27, 0.27):
        f.beam("hoop", rel + v(-0.24, y, -0.36), rel + v(0, y, 0.08), 0.06, 0.12, bevel=0.02)
        f.beam("hoop", rel + v(0.24, y, -0.36), rel + v(0, y, 0.08), 0.06, 0.12, bevel=0.02)
    with f.frame(move(*rel), turn("x", 90)), f.turning("z", p["drum"]):
        f.lathe("oak", [(0.05, -0.25), (0.26, -0.25), (0.26, -0.2), (0.17, -0.2), (0.17, 0.2), (0.26, 0.2), (0.26, 0.25), (0.05, 0.25)], 22)
        for k in range(5):
            with f.frame(move(0, 0, -0.14 + 0.07 * k)):
                f.ring("hemp", 0.18, 0.036, segs=22, thin=8)
        with f.frame(move(0, 0, 0.38)):
            f.gear("brass", 0.36, 0.08, 18, 4, rim=0.2)
        f.beam("iron", (0, 0, 0.47), (0.3, 0.1, 0.47), 0.07, 0.05)
        f.rod("boxwood", (0.3, 0.1, 0.47), (0.3, 0.1, 0.72), 0.055, segs=12)


def timber(f, p):
    """A jib of bent timber in iron bands, with its winch behind it."""
    foot = v(*FOOT)
    with f.frame(move(*foot)):
        f.block("oak", (1.5, 1.0, 0.12), (-0.32, 0, 0.05), 0.03)
        for y in (-0.33, 0.33):
            f.block("mahogany", (1.62, 0.16, 0.1), (-0.32, y, 0.14), 0.02)
    drum = foot + v(-0.55, 0, 0.5)
    with f.frame(move(*foot), turn("z", -p["slew"])):
        f.block("hoop", (0.5, 0.52, 0.34), (0, 0, 0.24), 0.05, taper=(0.8, 0.8))
        way = spar(p)
        f.tube("mahogany", way, lambda t: 0.2 - 0.075 * t, 18, flat=0.86)
        fr = frames(way)
        for t in (0.09, 0.24, 0.4, 0.57, 0.74, 0.9):
            i = int(t * (len(way) - 1))
            r = 0.2 - 0.075 * t
            with f.frame(fr[i]):
                f.lathe("hoop", [(r * 0.8, -0.055), (r + 0.028, -0.055), (r + 0.028, 0.055), (r * 0.8, 0.055)], 18)
                f.rod("brass", (0, 0, 0), (0, -r - 0.075, 0), 0.045, segs=10)
        tip = pulley(f, p, way)
        rel = drum - foot
        winch(f, p, rel)
    turned_by = move(*foot) @ turn("z", -p["slew"])
    return at(turned_by, *tip), at(turned_by, *(rel + v(-0.05, 0, 0.2)))


def tackle(f, p, bait, tip, start, heading):
    """The rope from the drum at `start` over the wheel at `tip` and down to the hook, and what hangs on it. It hangs as a rope does: straight
    down in the world, whatever the jib does, and always as long."""
    back = unit(v(-heading[0], -heading[1], 0))
    hang = np.eye(4)
    hang[:3, 0], hang[:3, 1], hang[:3, 2], hang[:3, 3] = back, np.cross((0, 0, 1), back), (0, 0, 1), tip
    r = WHEEL + 0.01
    below = hang @ turn("x", p["sway"]) @ turn("y", p["swing"]) @ move(-r, 0, -ROPE)
    # Over the wheel, from where it comes up to where it leaves
    up = tip - start
    flat = v(up.dot(back), up[2])
    a0 = math.atan2(flat[1], flat[0]) - math.pi / 2
    a1 = math.pi - math.radians(p["swing"])
    a0 = a0 % TAU
    if a0 > math.pi:
        a0 -= TAU
    arc = [tip + (back * math.cos(a) + v(0, 0, math.sin(a))) * r for a in np.linspace(min(a0, a1), a1, 10)]
    straight = [start + (arc[0] - start) * t - v(0, 0, 0.1 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 16)[:-1]]
    a = arc[-1]
    if p["loose"] > 0:
        # On its way to the floor, but never farther from the wheel than the rope lets it
        below = between(below, seen((-2.8, 0.15, 1.42), (6, 48, 0)), p["loose"])
        far = below[:3, 3] - a
        below[:3, 3] = a + far * min(1.0, ROPE / np.linalg.norm(far))
    b = at(below, 0, 0, 0)
    d = np.linalg.norm(b - a)
    sag = math.sqrt(max(3 * d * (ROPE - d) / 8, 0.0))
    down = [a + (b - a) * t - v(0, 0, sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 12)[1:]]
    path = np.array(straight + arc + down)
    path[:, 2] = np.maximum(path[:, 2], 0.05)
    f.tube("hemp", path, 0.042, 9)
    with f.frame(below):
        f.lathe("brass", [(0.03, -0.3), (0.11, -0.28), (0.17, -0.18), (0.17, -0.1), (0.1, 0.0), (0.05, 0.05), (0.02, 0.05)], 18)
        f.tube("steel", curve([(0, 0, -0.26), (0, 0, -0.42), (0.13, 0, -0.55), (0.17, 0, -0.7), (0.03, 0, -0.84), (-0.13, 0, -0.76), (-0.2, 0, -0.58)], 26), [0.06, 0.075, 0.085, 0.085, 0.08, 0.055, 0.012], 12)
        with f.frame(move(0.02, 0, -0.79), turn("y", p["bob"])):
            bait(f, p)


# ---------------------------------------------------------------------------------------------------------------------
# Sacks: two stuffed ones to a jaw, lying across, in slings of rope, and a mailbag on top
# ---------------------------------------------------------------------------------------------------------------------
# As in HEAP. In this order: the sack that is the lower lip, the one behind it, the two of the upper jaw, the mailbag
SACK_HEAP = [
    ((-1.66, 1.25, 0.5), (28, 8, 0), 0.2, 5.0, 0.2),
    ((0.72, 2.1, 0.52), (76, 4, 0), 0.6, 5.0, 0.3),
    ((0.35, 2.4, 1.44), (97, -5, 0), 1.5, 6.0, 0.5),
    ((-0.5, 2.9, 0.5), (75, 6, 0), 0.9, 6.0, 0.7),
    ((-1.3, 1.9, 1.02), (26, -58, 0), 0.8, 7.0, 0.9),
]
SACK = (0.79, 1.16)  # half as deep and half as long as a sack that lies across


def cloth(size, seed, near="seam", droop=0.0, empty=0.0, full=4.4):
    """The skin of a full sack that lies along y, as a function: along it from -1, the near end, to 1, about it in turns from the top toward +x,
    and how far above the cloth. `size` is half of it: deep, long, high. One end is always sewn, with an ear at each corner; `near` says whether
    the other is too or tied into a neck. `droop` lets the ends hang, `empty` takes the grain out of it, `full` says how
    far to the ends it is thick."""
    w, l, h = size
    rng = np.random.default_rng(seed)
    fold = rng.uniform(0, TAU, 6)

    def at_(t, a, out=0.0):
        t, a = np.broadcast_arrays(np.asarray(t, float), np.asarray(a, float) * TAU)
        k = np.abs(t)
        c, s = np.cos(a), np.sin(a)
        # Round above, flatter where it lies
        n = np.where(c > 0, 2.3, 2.9)
        x, z = np.sign(s) * np.abs(s) ** (2 / n), np.sign(c) * np.abs(c) ** (2 / n)
        tied = (near == "neck") & (t < 0)
        fat = np.sqrt(np.maximum(1 - k**full, 0))
        wide, high = (
            np.where(tied, 0.14 / w + (1 - 0.14 / w) * fat**1.1, 1 - 0.13 * k**5),
            np.where(tied, 0.14 / h + (1 - 0.14 / h) * fat**1.1, 0.05 / h + (1 - 0.05 / h) * fat),
        )
        # The cloth is gathered at the neck, and pulls from ear to ear along a seam
        close = np.exp(-(1 - k) / 0.16)
        rough = (
            np.where(
                tied,
                0.05 * np.sin(11 * a + fold[0]) + 0.03 * np.sin(19 * a + fold[1]),
                0.022 * np.sin(9 * a + fold[2]) + 0.018 * np.sin(17 * a + fold[3]),
            )
            * close
        )
        rough = rough + 0.014 * np.sin(3 * a + 4.2 * t + fold[4]) + 0.012 * np.sin(5 * a - 6 * t + fold[5])
        r = 1 + rough + out / np.minimum(w, h)
        x, z = x * w * wide * r, z * h * high * r
        y = t * l + np.where(tied, 0.0, np.sign(t) * k**7 * l * (0.13 * (np.abs(x) / w) ** 3 - 0.07))
        z = z * (1 - 0.42 * empty * (1 - 0.3 * np.sin(2.6 * t + 1))) - 0.42 * empty * h
        return np.stack([x * (1 + 0.1 * empty), y, z - droop * t * t], -1)

    return at_


def sack(f, mat, skin, size, near="seam", stripes=(), stripe="stripe"):
    """A sack in its `skin`. `stripes` are woven in along it: from and to where about it."""
    n = 56
    a = np.arange(n) / n
    ts = [-1.0, -0.985, -0.95, -0.9, -0.83, -0.74, -0.62, -0.45, -0.25, 0.0, 0.25, 0.45, 0.62, 0.74, 0.83, 0.9, 0.95, 0.985, 1.0]
    rings = [skin(t, a) for t in ts]
    closed = [rings[-1].mean(0) + (rings[-1] - rings[-1].mean(0)) * k for k in (0.6, 0.1)]
    if near == "neck":
        # Above the cord the mouth of the sack falls open like a flower
        neck = rings[0].mean(0)
        turns = a * TAU
        frill = [
            neck + np.column_stack([np.sin(turns) * r * k, np.full(n, -y), np.cos(turns) * r * k - 0.35 * max(y - 0.08, 0)])
            for r, y, d in ((0.13, 0.07, 0.0), (0.2, 0.17, 0.1), (0.29, 0.27, 0.2), (0.31, 0.3, 0.22), (0.2, 0.24, 0.2), (0.05, 0.12, 0.0))
            for k in (1 + d * np.sin(9 * turns)[:, None][:, 0],)
        ]
        rings = frill[::-1] + rings
    else:
        rings = [rings[0].mean(0) + (rings[0] - rings[0].mean(0)) * k for k in (0.1, 0.6)] + rings
    loft(f, mat, rings + closed, ends=(True, True))
    if near == "neck":
        with f.frame(move(*neck), turn("x", 90)):
            f.ring("redcord", 0.15, 0.05, segs=20, thin=8)
            f.ball("redcord", (0.1, 0.11, 0.02), 0.075, 12)
            f.tube("redcord", curve([(0.12, 0.12, 0.02), (0.24, 0.02, 0.1), (0.27, -0.18, 0.06)], 8), 0.032, 8)
    for s in (1,) if near == "neck" else (-1, 1):
        # The seam, sewn over and over, and the ears that a man takes hold of
        for q in (0.25, 0.75):
            tip = skin(s, q)
            way = unit(v(tip[0] * 0.9, s * 0.62, -0.18))
            f.tube(
                mat, [tip - way * 0.1, tip + way * 0.03, tip + way * 0.07, tip + way * 0.16, tip + way * 0.23], [0.1, 0.075, 0.06, 0.105, 0.085], 12
            )
            with f.frame(aim(tip + way * 0.055, way)):
                f.ring("twine", 0.065, 0.026, segs=14, thin=6)
        for x in np.linspace(-0.74, 0.74, 8):
            q = math.asin(math.copysign(abs(x) ** 1.15, x)) / TAU
            top, low = skin(s * 0.972, q, 0.012), skin(s * 0.972, 0.5 - q, 0.012)
            f.tube("twine", curve([top, (top + low) / 2 + v(0.04, s * 0.05, 0), low], 6), 0.02, 6)
    for a0, a1 in stripes:
        woven(f, stripe, skin, -0.93, 0.93, a0, a1)


def woven(f, mat, skin, t0, t1, a0, a1, n=22):
    """A strip of other thread in the cloth of a sack."""
    t = np.linspace(t0, t1, n)
    rows = [skin(t, a, 0.016) for a in np.linspace(a0, a1, 4)]
    tri = [q for r in range(3) for i in range(n - 1) for j in (r * n + i,) for q in ((j, j + 1, j + n), (j + 1, j + n + 1, j + n))]
    with f.named("woven"):
        f.add(mat, np.vstack(rows), tri, True)


def rounded(size, off, shift):
    """The outline of a sack seen along it, `off` outside of its cloth."""
    a = np.arange(48) / 48 * TAU
    c, s = np.cos(a), np.sin(a)
    n = np.where(c > 0, 2.3, 2.9)
    return np.column_stack([np.sign(s) * np.abs(s) ** (2 / n) * (size[0] + off) + shift, np.sign(c) * np.abs(c) ** (2 / n) * (size[2] + off)])


def around(points, n):
    """The way that a tight rope takes around `points`, from the middle of the underside on and back to it."""
    p = sorted(map(tuple, points))
    half = []
    for q in (p, p[::-1]):
        h = []
        for c in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (c[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (c[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(c)
        half += h[:-1]
    k = int(np.argmin([abs(x) + 10 * z for x, z in half]))
    loop = np.array(half[k:] + half[: k + 1])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))])
    s = np.linspace(0, far[-1], n)
    return np.stack([np.interp(s, far, loop[:, i]) for i in (0, 1)], 1)


# Where the four slings lie when they have snapped, as `seen`: their middles, and which way they run
SLINGS = [((-1.9, 0.2), 14), ((0.3, 2.4), 80), ((1.35, 0.35), -20), ((0.9, 2.6), 60)]


def sling(f, p, n, jaw, way, y):
    """A rope around both sacks of a jaw. It snaps, and what is left of it falls as it likes."""
    here = np.array([at(jaw, x, y, z) for x, z in way])
    t = min(max((p["burst"] - 0.1 * n) / 5, 0.0), 1.0)
    if t > 0:
        (right, away), way_ = SLINGS[n]
        k = np.linspace(-1, 1, len(way))
        c, s = math.cos(math.radians(way_)), math.sin(math.radians(way_))
        q = np.stack([k * 0.85, 0.2 * np.sin(k * 5 + n)], 1) @ np.array([[c, s], [-s, c]])
        there = np.array([at(turn("z", -VIEW["yaw"]), right + a, away + b, 0.06 + 0.05 * abs(math.sin(9 * u))) for (a, b), u in zip(q, k)])
        flat = here + (there - here) * t
        flat[:, 2] = here[:, 2] + (there[:, 2] - here[:, 2]) * t * t
        here = flat
    f.tube("hemp", here, 0.058, 10)


ENVELOPES = [(-0.14, -0.16, 0.34, -14, -6), (0.1, -0.14, 0.5, 8, 5), (0.2, 0.08, 0.42, 22, 4), (-0.1, 0.12, 0.62, -8, -4)]
# Where they end on the floor, as `seen`, and how they are turned about there
POSTED = [
    ((-2.2, 0.0, 0.05), (20, 0, -90)),
    ((-1.25, -0.25, 0.05), (-35, 0, -90)),
    ((1.5, 0.2, 0.05), (60, 0, -90)),
    ((0.05, -0.35, 0.05), (-10, 0, -90)),
]


def mailbag(f, p, m):
    """A mailbag that stands open, for more will come. The letters fly when it falls."""
    n = 48
    a = np.arange(n) / n * TAU
    fold = 0.02 * np.sin(7 * a + 1) + 0.014 * np.sin(12 * a + 2)

    def ring(r, z, k):
        # Squarer at the bottom, pleated toward the mouth
        q = 1 + fold * k * 2.2
        return np.column_stack([np.cos(a) * r * 0.86 * q + 0.03 * z, np.sin(a) * r * q, np.full(n, z) + 0.03 * k * np.sin(3 * a + 1)])

    with f.frame(m):
        body = [
            (0.1, 0.0, 0),
            (0.36, 0.0, 0),
            (0.46, 0.04, 0.2),
            (0.51, 0.14, 0.3),
            (0.52, 0.28, 0.5),
            (0.48, 0.44, 0.8),
            (0.41, 0.58, 1),
            (0.38, 0.66, 1),
            (0.42, 0.74, 1),
            (0.46, 0.8, 1),
            (0.44, 0.83, 1),
            (0.36, 0.76, 1),
            (0.31, 0.62, 1),
            (0.05, 0.6, 1),
        ]
        loft(f, "mailbag", [ring(*r) for r in body], ends=(True, True))
        with f.frame(move(0.02, 0, 0.655)):
            f.ring("brass", 0.375, 0.035, segs=30, thin=8)

        def side(q):
            # On the belly, turned to whoever looks
            t = math.radians(232) + q[:, 0] / 0.52
            r = np.interp(q[:, 1], [z for _, z, _ in body[1:8]], [r for r, _, _ in body[1:8]]) + 0.03
            return np.column_stack([np.cos(t) * r * 0.86 + 0.03 * q[:, 1], np.sin(t) * r, q[:, 1]])

        painted(f, "paper", [[(-0.3, 0.52), (-0.17, 0.16)], [(-0.17, 0.16), (-0.04, 0.52)]] + brushed("R", 0.36, 0.08, 0.16), 0.075, side)
    for i, (x, y, z, lean, over) in enumerate(ENVELOPES):
        here = m @ move(x, y, 0.72 + z * 0.5) @ turn("z", lean - VIEW["yaw"]) @ turn("x", over) @ turn("y", lean * 0.4)
        t = p["burst"] - 2.0 - 0.7 * i
        q = min(max(t / 8, 0.0), 1.0)
        now = between(here, seen(*POSTED[i]), q, 0.8 * 4 * q * (1 - q)) if q > 0 else here
        flutter = 26 * math.sin(math.pi * 3 * q + i) * math.sin(math.pi * q)
        with f.frame(now, turn("y", flutter)):
            f.block("paper", (0.46, 0.025, 0.36))
            for s in (-1, 1):
                f.beam("twine", (s * 0.21, -0.016, 0.16), (0, -0.016, 0.01), 0.018, 0.012, up=(0, 1, 0))
            f.rod("paint", (0, -0.01, 0.0), (0, -0.035, 0.0), 0.06, segs=10)


KERNELS = 26


def spill(f, p):
    """Barley that runs out of the sack in front and heaps itself up behind the boots."""
    t = p["burst"]
    grown = min(max((t - 3.0) / 6.0, 0.0), 1.0)
    grown = grown * (2 - grown)
    ground = turn("z", -VIEW["yaw"])
    n = 60
    a = np.arange(n) / n * TAU
    rough = 1 + 0.05 * np.sin(3 * a + 0.5) + 0.03 * np.sin(7 * a) + 0.02 * np.sin(13 * a + 2)
    # At rest it is a dot in the shade under the load, so the light is asked for high above it
    with f.passing(ground @ move(0.1, 1.05, 0) @ scale(max(grown, NONE), max(grown, NONE), max(grown**0.7, NONE)), lit=move(0, 0, 60) @ ground):
        profile = [(1.62, -0.02), (1.5, 0.05), (1.25, 0.18), (0.95, 0.42), (0.62, 0.7), (0.34, 0.9), (0.14, 1.0), (0.03, 1.02)]
        loft(
            f, "grain", [np.column_stack([np.cos(a) * r * rough, np.sin(a) * r * 0.8 * rough, np.full(n, z)]) for r, z in profile], ends=(False, True)
        )
    rng = np.random.default_rng(5)
    for i in range(KERNELS):
        # Each flies its own way, and lies still in front of the heap
        x, y = rng.uniform(-2.2, 1.75), rng.uniform(-0.45, 0.25)
        u = min(max((t - 1.5 - i * 0.16) / 5, 0.0), 1.0)
        start = v(rng.uniform(-1.3, -0.4), 0.2, rng.uniform(1.0, 1.7))
        q = start + (v(x, y, 0.05) - start) * u
        q[2] = start[2] + (0.05 - start[2]) * u * u + 0.5 * 4 * u * (1 - u)
        k = 1.0 if u > 0 else NONE
        with f.passing(ground @ move(*q) @ turn("z", rng.uniform(0, 180) + 300 * u) @ scale(k), lit=move(0, 0, 60) @ ground):
            f.ball("grain", (0, 0, 0), (0.085, 0.05, 0.05), 8)


EAR = [[(0, -0.5), (0, 0.22)], *[[(s * 0.07, z), (s * 0.2, z + 0.2)] for z in (-0.16, 0.12) for s in (-1, 1)], [(0, 0.32), (0, 0.52)]]


def sacks(f, p, low, high):
    """Four sacks and a mailbag. Barley is in the one with the ear of barley on it."""
    d, l = SACK
    empty = min(max((p["burst"] - 3) / 7, 0.0), 1.0)
    # The lower jaw: the lip in front is the fattest of all
    lip, rear = (d + 0.04, l + 0.04, 0.62), (d, l - 0.03, 0.58)
    skin = cloth(lip, 3, empty=empty)
    with f.frame(tumbled(p, 0, low @ move(-0.65, 0, 0.02), SACK_HEAP)):
        # About it in turns: 0.75 is the front, 0.5 the underside
        sack(f, "jute", skin, lip, stripes=((0.575, 0.605), (0.63, 0.645), (0.855, 0.87), (0.895, 0.925)))
        painted(
            f,
            "stripe",
            [[(x * 1.05, z * 0.66) for x, z in line] for line in EAR],
            0.08,
            lambda q: np.array([skin(-0.1 + s / l, 0.75 + z / (TAU * 0.68), 0.03) for s, z in q]),
        )
    with f.frame(tumbled(p, 1, low @ move(0.66, 0, 0), SACK_HEAP)):
        sack(f, "jute2", cloth(rear, 4, droop=-0.1, full=7), rear)
    # The upper one: a white sack tied with a red cord, whose neck hangs down over the corner of the mouth, and a brown one that the crane stands on
    cap, seat = (d + 0.06, l, 0.52), (d, l - 0.03, 0.48)
    with f.frame(tumbled(p, 2, high @ move(-0.72, 0, 0.03), SACK_HEAP)):
        sack(
            f,
            "flour",
            cloth(cap, 5, near="neck", droop=0.12),
            cap,
            near="neck",
            stripes=((0.8, 0.83), (0.85, 0.865), (0.885, 0.915)),
            stripe="stripe2",
        )
    with f.frame(tumbled(p, 3, high @ move(0.57, 0, -0.02), SACK_HEAP)):
        sack(f, "jute", cloth(seat, 6, droop=0.16, full=7), seat)
    mailbag(f, p, tumbled(p, 4, high @ move(-0.78, -0.12, 0.5) @ turn("y", -9), SACK_HEAP))
    for n, (jaw, one, two, y) in enumerate(
        (
            (low, (lip, -0.65), (rear, 0.66), -0.66),
            (low, (lip, -0.65), (rear, 0.66), 0.7),
            (high, (cap, -0.72), (seat, 0.57), -0.66),
            (high, (cap, -0.72), (seat, 0.57), 0.7),
        )
    ):
        sling(f, p, n, jaw, around(np.vstack([rounded(s, 0.035, x) for s, x in (one, two)]), 70), y)
    spill(f, p)


def sample(f, p):
    """A little bag of the best, tied with a red cord. Whoever wants to see what is in it has to come close."""
    n = 40
    a = np.arange(n) / n * TAU
    pleat = np.sin(9 * a)
    rows = [
        (0.02, -0.17, 0.0),
        (0.12, -0.12, 0.0),
        (0.2, -0.06, 0.12),
        (0.19, -0.05, 0.12),
        (0.12, -0.15, 0.08),
        (0.085, -0.22, 0.04),
        (0.17, -0.29, 0.05),
        (0.3, -0.4, 0.025),
        (0.37, -0.54, 0.0),
        (0.37, -0.68, 0.0),
        (0.31, -0.8, 0.0),
        (0.2, -0.86, 0.0),
        (0.02, -0.865, 0.0),
    ]
    loft(
        f,
        "flour",
        [np.column_stack([np.cos(a) * r * (1 + k * pleat), np.sin(a) * r * (1 + k * pleat), np.full(n, z)]) for r, z, k in rows[::-1]],
        ends=(True, True),
    )
    f.tube("redcord", curve([(0, 0.09, -0.2), (0, 0.11, -0.03), (0, 0.0, 0.05), (0, -0.11, -0.03), (0, -0.09, -0.2)], 18), 0.032, 8)
    with f.frame(move(0, 0, -0.22)):
        f.ring("redcord", 0.1, 0.045, segs=18, thin=8)
    side = lambda q: np.column_stack(
        [np.cos(math.radians(232) + q[:, 0] / 0.37) * 0.385, np.sin(math.radians(232) + q[:, 0] / 0.37) * 0.385, q[:, 1] - 0.6]
    )
    painted(f, "stripe", [[(x * 0.4, z * 0.36) for x, z in line] for line in EAR], 0.055, side)


def hoist(f, p):
    """The crane of the bales with the red rope wheel that sacks are hoisted by."""
    out = timber(f, p)
    with f.frame(move(*FOOT), turn("z", -p["slew"]), move(-0.55, 0, 0.5), turn("x", 90)), f.turning("z", p["drum"]):
        f.lathe("wheelred", [(0.47, 0.5), (0.6, 0.5), (0.6, 0.53), (0.545, 0.56), (0.6, 0.59), (0.6, 0.62), (0.47, 0.62), (0.47, 0.5)], 40)
        f.lathe("wheelred", [(0.03, 0.47), (0.13, 0.47), (0.13, 0.65), (0.03, 0.65)], 16)
        for k in range(6):
            with f.frame(turn("z", k * 60 + 15)):
                f.beam("wheelred", (0.1, 0, 0.56), (0.5, 0, 0.56), 0.075, 0.06)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The crane itself: two boxes of riveted plate with teeth, a jib of lattice, and a stone in the tongs
# ---------------------------------------------------------------------------------------------------------------------
# As in HEAP, for plates: how each lies. Of the lower box the deck, front, near, far and rear side, and then the same of the upper one
PLATE_HEAP = [
    ((-0.62, 1.75, 0.72), (6, 0, 38), 0.8, 5.0, 0.3),
    ((-1.72, 0.95, 0.52), (14, 0, 66), 0.2, 4.0, 0.3),
    ((0.98, 1.3, 0.5), (-6, 0, 68), 0.4, 5.0, 0.2),
    ((-0.2, 2.9, 0.1), (0, 0, 0), 0.5, 5.0, 0.2),
    ((0.6, 2.2, 0.1), (20, 0, 0), 0.6, 5.0, 0.3),
    ((0.62, 2.5, 0.95), (-9, 0, 44), 1.6, 6.0, 0.5),
    ((0.0, 1.0, 0.4), (-24, 0, 52), 1.0, 6.0, 0.6),
    ((-1.0, 2.9, 0.75), (10, 0, 60), 1.2, 6.0, 0.7),
    ((0.5, 3.4, 0.2), (0, 0, 0), 1.1, 6.0, 0.3),
    ((-0.6, 2.3, 0.2), (-30, 0, 0), 1.4, 6.0, 0.4),
]


def written(text, high, x, z, gap=0.22):
    """Lines of letters for `painted`."""
    out = []
    for ch in text:
        lines, wide = LETTERS[ch]
        out += [[(x + a * high, z + b * high) for a, b in line] for line in lines]
        x += (wide + gap) * high
    return out


def sheet(f, mat, wide, high, n, m):
    """A plate in its angle irons, on the sheet of the frame: x along it, y up, z out; `n` and `m` rivets to a side."""
    f.block(mat, (wide, high, 0.1), (0, 0, -0.05), 0.0)
    b = 0.13
    for s in (-1, 1):
        f.block("iron2", (wide, b, 0.06), (0, s * (high - b) / 2, 0.02), 0.015)
        f.block("iron2", (b, high - 2 * b, 0.06), (s * (wide - b) / 2, 0, 0.02), 0.015)
        f.rivets("bright", [(x, s * (high - b) / 2, 0.045) for x in np.linspace(-wide / 2 + b / 2, wide / 2 - b / 2, n)], 0.036)
        f.rivets("bright", [(s * (wide - b) / 2, y, 0.045) for y in np.linspace(-high / 2 + b / 2, high / 2 - b / 2, m + 2)[1:-1]], 0.036)


def flanged(f, r):
    """A wheel of a railway truck, in the frame of a plate."""
    f.lathe(
        "iron2",
        [
            (0.03, 0.0),
            (r * 1.14, 0.0),
            (r * 1.14, 0.05),
            (r, 0.07),
            (r, 0.2),
            (r * 0.8, 0.2),
            (r * 0.76, 0.13),
            (r * 0.3, 0.13),
            (r * 0.28, 0.24),
            (0.03, 0.24),
        ],
        30,
        crease=30,
    )
    f.lathe("bright", [(r * 0.8, 0.2), (r * 1.0, 0.2), (r * 1.0, 0.205), (r * 0.8, 0.205)], 30)
    for k in range(6):
        with f.frame(turn("z", 60 * k + 12)):
            f.beam("bright", (r * 0.28, 0, 0.15), (r * 0.8, 0, 0.15), 0.075, 0.05)


def buffer(f):
    """A dumb buffer: a block of oak in an iron band."""
    f.block("oak", (0.4, 0.34, 0.36), (0, 0, 0.16), 0.03)
    f.block("iron2", (0.43, 0.37, 0.09), (0, 0, 0.2), 0.02)


def rack(f, spots, up):
    """Teeth of a rack, each at its place on the deck. `up` is 1 for those that stand and -1 for those that hang."""
    for x, y, along in spots:
        with f.frame(move(x, y, up * 0.09), turn("z", along)) if up > 0 else f.frame(move(x, y, up * 0.09), turn("z", along), turn("x", 180)):
            f.block("bright", (0.17, 0.17, 0.2), bevel=0.02, taper=(0.5, 0.8))


def truck(f, p, low, high):
    """What a crane stands on and what it carries is all the same to it: the truck is the lower jaw and the house of the winch the upper one."""
    sides = lambda l, w, h: [
        # Frames of the plates: x along each, y up, z out
        move(0, 0, h / 2),
        move(-l / 2, 0, 0) @ turn("z", -90) @ turn("x", 90),
        move(0, -w / 2, 0) @ turn("x", 90),
        move(0, w / 2, 0) @ turn("z", 180) @ turn("x", 90),
        move(l / 2, 0, 0) @ turn("z", 90) @ turn("x", 90),
    ]
    near = [(x, -0.98, 0) for x in np.linspace(-1.02, 1.06, 8)]
    # The truck
    l, w, h = LOW[0], LOW[1], LOW[2]
    at_ = sides(l, w, h)
    piece = lambda n: f.frame(tumbled(p, n, (low if n < 5 else high) @ at_[n % 5], PLATE_HEAP, 0.0))
    with piece(0):
        f.block("irongreen", (l, w, 0.1), (0, 0, -0.06), 0.02)
        rack(f, near + [(-1.2, 0.98, 90)], 1)
    with piece(1):
        sheet(f, "irongreen", w, h, 9, 4)
        f.block("bufferred", (w + 0.06, 0.44, 0.12), (0, -0.2, 0.06), 0.03)
        for x in (-0.64, 0.64):
            with f.frame(move(x, -0.2, 0.12)):
                buffer(f)
        f.tube(
            "bright",
            curve([(0, -0.2, 0.1), (0, -0.2, 0.26), (0, -0.34, 0.34), (0, -0.44, 0.24), (0, -0.4, 0.14)], 14),
            [0.06, 0.06, 0.055, 0.045, 0.02],
            10,
        )
        painted(f, "cream", written("10 T", 0.2, -0.27, 0.13), 0.05, lambda q: np.column_stack([q[:, 0], q[:, 1], np.full(len(q), 0.015)]))
    with piece(2):
        sheet(f, "irongreen", l, h, 11, 4)
        for x in (-0.74, 0.62):
            with f.frame(move(x, -0.38, 0.05)):
                flanged(f, 0.4)
    for n in (3, 4):
        with piece(n):
            sheet(f, "irongreen", l if n == 3 else w, h, 9, 4)
    # The house on it
    l, w, h = HIGH[0], HIGH[1], HIGH[2]
    at_ = sides(l, w, h)
    with piece(5):
        sheet(f, "irongreen", l, w, 11, 9)
        with f.frame(move(FOOT[0] - 0.05, 0, 0.06)):
            f.gear("bright", 0.66, 0.1, 26, 0)
    with piece(6):
        sheet(f, "irongreen", w, h, 9, 3)
        with f.frame(move(0, -h / 2, 0), turn("x", 90)):
            rack(f, [(-0.98, -0.1, 0), (0.98, -0.1, 0)], 1)
        # The plate of its maker. No lamps: they would be taken for its eyes
        f.block("brass", (0.86, 0.36, 0.05), (0, 0.02, 0.02), 0.015)
        for y, x in ((0.11, 0.3), (0.02, 0.24), (-0.07, 0.3)):
            f.block("hole", (2 * x, 0.035, 0.02), (0, y, 0.05))
    with piece(7):
        sheet(f, "irongreen", l, h, 11, 3)
        f.block("bufferred", (1.3, 0.5, 0.05), (0.1, 0, 0.02), 0.01)
        painted(f, "cream", written("NO. 9", 0.3, -0.42, -0.15), 0.065, lambda q: np.column_stack([q[:, 0], q[:, 1], np.full(len(q), 0.06)]))
        with f.frame(move(0, -h / 2, 0), turn("x", 90)):
            rack(f, [(x + 0.15, -0.12, 0) for x, _, _ in near[:-1]], 1)
    for n in (8, 9):
        with piece(n):
            sheet(f, "irongreen", l if n == 8 else w, h, 9, 3)


BOOM, TILT, BAYS = 3.42, 166.0, 9  # how long the jib of lattice is, which way it points (180 is ahead), and its panels


def boom(p):
    """The middle line of the straight jib. It gives a little at the tip."""
    n = 30
    s = np.linspace(0, 1, n)
    a = np.radians(TILT + p["luff"] + p["flex"] * 1.3 * s * s)
    step = BOOM / (n - 1)
    x, z = np.concatenate([[0], np.cumsum(np.cos(a[1:]) * step)]), np.concatenate([[0], np.cumsum(np.sin(a[1:]) * step)])
    return np.stack([x - 0.42, x * 0, z + 0.32], 1)


def derrick(f, p):
    """A jib of lattice, held from the head of two sheer legs."""
    foot = v(*FOOT)
    turned_by = move(*foot) @ turn("z", -p["slew"])
    with f.frame(turned_by):
        f.block("iron2", (1.0, 0.94, 0.1), (-0.05, 0, 0.12), 0.03)
        way = boom(p)
        d = np.gradient(way, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        up = np.column_stack([d[:, 2], d[:, 1] * 0, -d[:, 0]])
        s = np.linspace(0, 1, len(way))
        tall = 0.07 + 0.2 * np.minimum(np.minimum(s / 0.28, (1 - s) / 0.5), 1.0)
        wide = 0.2 - 0.08 * s
        chords = {(a, b): way + up * (a * tall)[:, None] + np.column_stack([s * 0, b * wide, s * 0]) for a in (1, -1) for b in (-1, 1)}
        for c in chords.values():
            f.tube("redlead", c, 0.05, 8)
        k = np.linspace(0, len(way) - 3, BAYS + 1).round().astype(int)
        for b in (-1, 1):
            for i in range(BAYS):
                f.beam("redlead", chords[1 if i % 2 else -1, b][k[i]], chords[-1 if i % 2 else 1, b][k[i + 1]], 0.05, 0.065, up=(0, 1, 0))
        for i in range(1, BAYS + 1):
            f.beam("redlead", chords[1, -1][k[i]], chords[1, 1][k[i]], 0.05, 0.05)
        f.rod("bright", way[0] + v(0, -0.32, 0), way[0] + v(0, 0.32, 0), 0.08, segs=12)
        for y in (-0.27, 0.27):
            f.beam("iron2", way[0] + v(0, y, 0.04), way[0] + v(0.04, y, -0.24), 0.07, 0.2, bevel=0.02)
        tip = pulley(f, p, way)
        # The sheer legs, and the stays from their head to the jib and to the back
        head = v(0.02, 0, 2.0)
        for y in (-0.42, 0.42):
            f.beam("redlead", v(0.2, y, 0.14), head + v(0, y * 0.14, 0), 0.1, 0.12, bevel=0.02, taper=0.75)
            f.rod("bright", v(0.42, y * 0.8, 0.12), head + v(0.04, y * 0.2, -0.04), 0.026, segs=8)
            f.tube("hemp", [head + v(0, y * 0.2, 0), chords[1, -1 if y < 0 else 1][-6] + v(0, 0, 0.04)], 0.03, 8)
            f.tube("hemp", [head + v(0, y * 0.2, 0), chords[1, -1 if y < 0 else 1][15] + v(0, 0, 0.04)], 0.024, 8)
        for z in (0.75, 1.3):
            w = 0.42 * (1 - 0.86 * (z - 0.14) / 1.86)
            x = 0.2 - 0.18 * (z - 0.14) / 1.86
            f.rod("redlead", (x, -w, z), (x, w, z), 0.04, segs=8)
        with f.frame(move(*head), turn("x", 90)):
            f.lathe("bright", [(0.03, -0.12), (0.17, -0.12), (0.12, 0.0), (0.17, 0.12), (0.03, 0.12)], 20)
        f.ball("bright", head + v(0, 0, 0.2), 0.09, 12)
        rel = v(0.02, 0, 0.5)
        winch(f, p, rel)
    return at(turned_by, *tip), at(turned_by, *(rel + v(-0.05, 0, 0.2)))


def ashlar(f, p):
    """A dressed stone in a pair of tongs, which hold the tighter the heavier it is."""
    x, y, z = 0.7, 0.58, 0.52
    f.tube(
        "bright",
        curve([(0, 0.07, -0.02), (0, 0.0, 0.05), (0, -0.07, -0.02), (0, -0.05, -0.12), (0, 0.05, -0.12), (0, 0.07, -0.02)], 20),
        0.032,
        8,
        caps=False,
    )
    for s in (-1, 1):
        f.tube(
            "bright",
            curve(
                [
                    (s * 0.05, s * 0.035, -0.08),
                    (s * 0.16, s * 0.035, -0.16),
                    (0, s * 0.035, -0.29),
                    (-s * 0.27, s * 0.035, -0.33),
                    (-s * 0.45, s * 0.02, -0.42),
                    (-s * 0.45, 0, -0.54),
                    (-s * (x / 2 - 0.02), 0, -0.6),
                ],
                24,
            ),
            [0.035, 0.045, 0.055, 0.055, 0.05, 0.045, 0.02],
            10,
        )
    f.rod("iron2", (0, -0.1, -0.275), (0, 0.1, -0.275), 0.055, segs=12)
    with f.frame(move(0, 0, -0.36 - z / 2)):
        f.block("ashlar", (x, y, z), bevel=0.045)
        # The mark of the mason, on the two sides that are seen
        lines = [[(0, -0.13), (0, 0.13)], [(-0.1, 0.03), (0, 0.14)], [(0, 0.14), (0.1, 0.03)]]
        painted(f, "chisel", lines, 0.04, lambda q: np.column_stack([q[:, 0], np.full(len(q), -y / 2 - 0.012), q[:, 1]]))
        painted(f, "chisel", lines, 0.04, lambda q: np.column_stack([np.full(len(q), -x / 2 - 0.012), -q[:, 0], q[:, 1]]))


# ---------------------------------------------------------------------------------------------------------------------
# Crates: one of slats to a jaw, not quite in line, and on top an open one with bottles in the straw
# ---------------------------------------------------------------------------------------------------------------------
# As in PLATE_HEAP: the lid, front, near, far and rear side of the lower crate, then those of the upper one, and the open crate
CRATE_HEAP = [
    ((-1.3, 2.9, 0.62), (8, 0, 60), 0.9, 5.0, 0.3),
    ((-1.78, 0.95, 0.52), (16, 0, 64), 0.2, 4.0, 0.3),
    ((0.94, 1.35, 0.5), (-9, 0, 66), 0.4, 5.0, 0.2),
    ((-0.2, 3.1, 0.1), (0, 0, 0), 0.5, 5.0, 0.2),
    ((0.5, 2.4, 0.1), (20, 0, 0), 0.6, 5.0, 0.3),
    ((0.64, 2.75, 0.85), (-12, 0, 48), 1.6, 6.0, 0.5),
    ((-0.72, 2.2, 1.05), (24, 0, 56), 1.0, 6.0, 0.6),
    ((0.35, 3.2, 0.95), (-6, 0, 74), 1.2, 6.0, 0.7),
    ((0.5, 3.6, 0.2), (0, 0, 0), 1.1, 6.0, 0.3),
    ((-0.6, 2.6, 0.2), (-30, 0, 0), 1.4, 6.0, 0.4),
    ((1.3, 1.75, 1.12), (-24, 34, 0), 0.8, 7.0, 0.9),
]
ARROW = [[(0, -0.5), (0, 0.5)], [(-0.26, 0.16), (0, 0.52)], [(0, 0.52), (0.26, 0.16)], [(-0.34, -0.56), (0.34, -0.56)]]
GOBLET = [
    [(-0.26, 0.5), (0.26, 0.5)],
    [(-0.26, 0.5), (-0.22, 0.2), (-0.1, 0.0), (0.0, -0.05), (0.1, 0.0), (0.22, 0.2), (0.26, 0.5)],
    [(0, -0.05), (0, -0.46)],
    [(-0.24, -0.5), (0.24, -0.5)],
]
RHOMB = [[(0, -0.62), (0.62, 0)], [(0.62, 0), (0, 0.62)], [(0, 0.62), (-0.62, 0)], [(-0.62, 0), (0, -0.62)]]


def drawn(sign, high, x, z):
    """A sign for `painted`, `high` for a length of 1 and its middle at x, z."""
    return [[(x + a * high, z + b * high) for a, b in line] for line in sign]


def slats(f, wide, high, n, seed, bare=False):
    """A side of a crate on the sheet of the frame: `n` boards with gaps between them, a batten at each end, nails, and irons at the corners."""
    rng = np.random.default_rng(seed)
    f.block("gloom", (wide - 0.06, high - 0.06, 0.04), (0, 0, -0.1))
    step = high / n
    for i in range(n):
        y = (i + 0.5) * step - high / 2
        a, b = rng.uniform(-0.025, 0.025, 2)
        with f.frame(move(a, y, -0.045), turn("z", b * 14)):
            f.block("deal" if (i + seed) % 3 else "deal2", (wide - 0.02, step - 0.05, 0.075), bevel=0.012)
    b = 0.17
    for s in (-1, 1):
        x = s * (wide - b) / 2
        f.block("deal2", (b, high + 0.01, 0.07), (x, 0, 0.028), 0.015)
        if not bare:
            f.rivets("nail", [(x, (i + 0.5) * step - high / 2, 0.06) for i in range(n)], 0.03)
            for t in (-1, 1):
                f.block("hoop", (0.24, 0.16, 0.03), (s * (wide / 2 - 0.11), t * (high / 2 - 0.08), 0.07), 0.01)


def straw(f, spots, seed, long=0.42):
    """Tufts of straw, each a few stalks from the same place: at `spots`, which are places and ways."""
    rng = np.random.default_rng(seed)
    for at_, way in spots:
        way = unit(np.array(way, float))
        for i in range(4):
            to = unit(way + rng.normal(0, 0.34, 3)) * long * rng.uniform(0.7, 1.15)
            a = np.array(at_, float) + rng.normal(0, 0.03, 3)
            f.tube("straw" if i % 2 else "straw2", curve([a, a + to * 0.55 + v(0, 0, 0.03), a + to + v(0, 0, -0.07)], 6), [0.036, 0.03, 0.008], 6)


def bottle(f, m, seed):
    """A bottle of green glass with a cork and a seal; it stands on the origin of the frame `m`."""
    with f.frame(m):
        f.lathe(
            "bottle",
            [
                (0.03, 0.0),
                (0.135, 0.0),
                (0.14, 0.05),
                (0.14, 0.36),
                (0.12, 0.44),
                (0.06, 0.52),
                (0.048, 0.56),
                (0.048, 0.7),
                (0.065, 0.71),
                (0.065, 0.75),
                (0.03, 0.75),
            ],
            18,
        )
        f.lathe("wax", [(0.02, 0.7), (0.07, 0.705), (0.072, 0.79), (0.055, 0.83), (0.015, 0.83)], 14)
        with f.shaped(lambda q: np.stack([np.sin(q[:, 0] / 0.146) * (0.146 + q[:, 2]), -np.cos(q[:, 0] / 0.146) * (0.146 + q[:, 2]), q[:, 1]], 1)):
            f.block("paper", (0.2, 0.17, 0.008), (0, 0.22, 0))


CELLAR = [(-0.2, -0.16, 0.02, 9, -7), (0.2, -0.2, -0.06, 8, 9), (0.02, 0.16, 0.08, -8, 3)]
ROLLED = [((-2.25, -0.1, 0.15), (40, 90, 0)), ((1.5, -0.05, 0.15), (-60, 90, 0)), ((0.1, -0.42, 0.15), (12, 90, 0))]


def crates(f, p, low, high):
    """Two crates of slats whose signs say what is in them and which way is up, and an open one."""
    t = p["burst"]
    sides = lambda l, w, h: [
        move(0, 0, h / 2),
        move(-l / 2, 0, 0) @ turn("z", -90) @ turn("x", 90),
        move(0, -w / 2, 0) @ turn("x", 90),
        move(0, w / 2, 0) @ turn("z", 180) @ turn("x", 90),
        move(l / 2, 0, 0) @ turn("z", 90) @ turn("x", 90),
    ]
    flat = lambda q: np.column_stack([q[:, 0], q[:, 1], np.full(len(q), 0.012)])
    lower, upper = sides(*LOW), sides(HIGH[0] - 0.06, HIGH[1] - 0.04, HIGH[2])
    skew = high @ turn("z", 3.5)  # nobody has stacked them with care
    piece = lambda n: f.frame(tumbled(p, n, low @ lower[n] if n < 5 else skew @ upper[n - 5], CRATE_HEAP, 0.0))
    for n in range(5):
        l, w, h = LOW
        with piece(n):
            slats(f, (l, w, l, l, w)[n], (w, h, h, h, h)[n], (5, 3, 3, 3, 3)[n], n, n in (3, 4))
            if n == 1:
                painted(f, "tar", written("TEA", 0.52, -0.64, -0.26, 0.26), 0.12, flat)
            if n == 2:
                painted(f, "cream", drawn(ARROW, 0.6, -0.85, 0.02) + drawn(GOBLET, 0.6, -0.28, 0.0), 0.085, flat)
    for n in range(5, 10):
        l, w, h = HIGH[0] - 0.06, HIGH[1] - 0.04, HIGH[2]
        with piece(n):
            slats(f, (l, w, l, l, w)[n - 5], (w, h, h, h, h)[n - 5], (5, 2, 2, 2, 2)[n - 5], n, n > 7)
            if n == 6:
                # The straw that hangs out of it is its moustache
                straw(f, [((x, -h / 2 + 0.03, 0.02), (x * 0.35, -0.5, 0.55)) for x in (-0.86, -0.72, 0.72, 0.86)], 3, 0.34)
                painted(f, "red", drawn([[(-0.5, 0), (0.5, 0)]], 1.3, 0, 0.225) + drawn([[(-0.5, 0), (0.5, 0)]], 1.3, 0, -0.225), 0.07, flat)
            if n == 7:
                painted(f, "cream", drawn(RHOMB, 0.62, 0.0, 0.0) + written("7", 0.4, -0.11, -0.2), 0.08, flat)
                straw(f, [((x, -h / 2 + 0.02, 0.0), (0.1, -0.6, 0.5)) for x in (-1.0, -0.35, 0.8)], 4, 0.26)
    # The open crate
    box = tumbled(p, 10, skew @ move(-0.76, -0.1, 0.5) @ turn("z", -12), CRATE_HEAP, 0.0)
    a, b, c = 0.92, 0.98, 0.56
    with f.frame(box):
        f.block("gloom", (a - 0.1, b - 0.1, 0.4), (0, 0, 0.22))
        with f.frame(move(0, 0, c / 2)):
            for m, wide in zip(sides(a, b, c)[1:], (b, a, a, b)):
                with f.frame(m):
                    f.block("teak", (wide, c, 0.06), (0, 0, -0.03), 0.01)
                    for s in (-1, 1):
                        f.block("tin", (0.1, c + 0.03, 0.035), (s * (wide / 2 - 0.04), 0, 0.01), 0.01)
                        f.block("tin", (wide + 0.02, 0.09, 0.035), (0, s * (c / 2 - 0.035), 0.014), 0.01)
            with f.frame(sides(a, b, c)[2]):
                painted(
                    f, "cream", written("RD", 0.27, -0.21, -0.13, 0.3), 0.06, lambda q: np.column_stack([q[:, 0], q[:, 1], np.full(len(q), 0.012)])
                )
            with f.frame(sides(a, b, c)[1]):
                painted(
                    f,
                    "cream",
                    drawn([RHOMB[0], RHOMB[1], RHOMB[2], RHOMB[3]], 0.27, 0, 0),
                    0.055,
                    lambda q: np.column_stack([q[:, 0], q[:, 1], np.full(len(q), 0.012)]),
                )
        rim = [(math.cos(q) * 0.36, math.sin(q) * 0.4) for q in np.radians(np.arange(0, 360, 30))]
        straw(
            f,
            [((x, y, c - 0.06), (x * 1.5, y * 1.5, 0.75)) for x, y in rim]
            + [((x, y, c - 0.04), (0, 0, 1)) for x, y in ((0.2, 0.1), (-0.15, 0.0), (0.05, -0.2))],
            7,
        )
    for i, (x, y, z, over, lean) in enumerate(CELLAR):
        here = box @ move(x, y, 0.36 + z) @ turn("x", over) @ turn("y", lean)
        q = min(max((t - 2.4 - 0.7 * i) / 6, 0.0), 1.0)
        bottle(f, between(here, seen(*ROLLED[i]), q, 0.9 * 4 * q * (1 - q)) if q > 0 else here, i)
    # What was in the two others: straw, and more straw
    grown = min(max((t - 2.5) / 5.0, 0.0), 1.0)
    grown = max(grown * (2 - grown), NONE)
    ground = turn("z", -VIEW["yaw"])
    with f.passing(ground @ move(0.05, 1.25, 0) @ scale(grown, grown, grown**0.7), lit=move(0, 0, 60) @ ground):
        n = 60
        a = np.arange(n) / n * TAU
        rough = 1 + 0.06 * np.sin(3 * a + 0.5) + 0.04 * np.sin(8 * a) + 0.03 * np.sin(19 * a + 2)
        profile = [(1.6, -0.02), (1.55, 0.1), (1.32, 0.3), (0.98, 0.52), (0.62, 0.7), (0.3, 0.8), (0.05, 0.83)]
        loft(
            f,
            "straw2",
            [np.column_stack([np.cos(a) * r * rough, np.sin(a) * r * 0.72 * rough, np.full(n, z)]) for r, z in profile],
            ends=(False, True),
        )
        rng = np.random.default_rng(9)
        tufts = []
        for _ in range(26):
            q, r = rng.uniform(math.pi * 0.95, math.pi * 2.05), rng.uniform(0.35, 1.0) ** 0.6
            tufts.append(((math.cos(q) * 1.45 * r, math.sin(q) * 1.02 * r, 0.8 * (1 - r) ** 0.8 + 0.04), (math.cos(q), math.sin(q), 0.9 - 0.5 * r)))
        straw(f, tufts, 11, 0.5)


def teapot(f, p):
    """A teapot of blue and white. It has come all the way from China without a crack."""
    with f.frame(move(0, 0, -0.86), turn("z", 8)):
        belly = [
            (0.03, 0.0),
            (0.2, 0.0),
            (0.21, 0.03),
            (0.18, 0.05),
            (0.31, 0.13),
            (0.385, 0.25),
            (0.375, 0.36),
            (0.29, 0.46),
            (0.17, 0.5),
            (0.03, 0.5),
        ]
        f.lathe("china", belly, 30, crease=50)
        for r, z in ((0.355, 0.165), (0.335, 0.425)):
            f.lathe("delft", [(r - 0.02, z - 0.02), (r + 0.02, z - 0.02), (r + 0.012, z + 0.025), (r - 0.03, z + 0.025)], 30)
        f.lathe("delft", [(0.03, 0.48), (0.2, 0.485), (0.19, 0.52), (0.1, 0.57), (0.03, 0.58)], 24)
        f.ball("delft", (0, 0, 0.62), 0.055, 12)
        f.tube("china", curve([(-0.3, 0, 0.18), (-0.45, 0, 0.22), (-0.52, 0, 0.36), (-0.6, 0, 0.46)], 14), [0.095, 0.08, 0.055, 0.05], 14)
        # A handle of cane over the lid, by which the hook has it
        f.tube(
            "cane",
            curve([(0.27, 0, 0.45), (0.33, 0, 0.62), (0.2, 0, 0.82), (0, 0, 0.9), (-0.2, 0, 0.82), (-0.33, 0, 0.62), (-0.27, 0, 0.45)], 26),
            0.036,
            10,
        )
        side = lambda q: np.column_stack([np.sin(q[:, 0] / 0.38) * 0.395, -np.cos(q[:, 0] / 0.38) * 0.395, q[:, 1] + 0.285])
        flower = [[(0.03 * math.cos(q), 0.03 * math.sin(q)), (0.1 * math.cos(q), 0.09 * math.sin(q))] for q in np.radians(np.arange(0, 360, 60))]
        for x in (-0.26, 0.05, 0.36):
            painted(f, "delft", [[(x + a, b) for a, b in line] for line in flower], 0.045, side)


# ---------------------------------------------------------------------------------------------------------------------
# The rest of it
# ---------------------------------------------------------------------------------------------------------------------
def eye(f, r, lid, slope, look):
    """An eye on the sheet of the frame. The lid comes down over it like the edge of a sack; `slope` lowers it toward +x."""
    a = np.arange(28) / 28 * TAU
    high = r * (0.62 - 1.55 * lid)

    def under(q):
        q = np.array(q)
        q[:, 1] = np.maximum(np.minimum(q[:, 1], high - slope * q[:, 0]), -r * 0.93 + 0.08 * r * np.cos(q[:, 0] / r * 1.5))
        return q

    ring = np.stack([np.cos(a), np.sin(a)], 1)
    fan(f, "eye", under(ring * r), 0.0)
    fan(f, "iris", under(ring * r * 0.52 + v(*look) * r), 0.012)
    fan(f, "hole", under(ring * r * v(0.24, 0.36) + v(*look) * r), 0.024)
    fan(f, "eye", under(ring * r * 0.12 + (v(*look) + v(-0.2, 0.2)) * r), 0.036)


def gap(f, p, low, high):
    """The dark between the jaws, and who lives there."""
    x0, x1, y = -LOW[0] / 2 + 0.24, HINGE[0], 0.93
    foot = [at(low, x, s, LOW[2] / 2 - 0.12) for x, s in ((x0, -y), (x1, -y), (x1, y), (x0, y))]
    head = [at(high, x, s, -HIGH[2] / 2 + 0.12) for x, s in ((x0, -y), (x1, -y), (x1, y), (x0, y))]
    mid = np.mean(foot + head, 0)
    shut = lambda q: mid + (np.array(q) - mid) * max(p["dark"], NONE)
    foot, head = shut(foot), shut(head)
    # Its front is lit as if it looked away from the sun, or a patch of light would lie on the dark when the jaws open
    with f.passing(np.eye(4), lit=move(0, 0, 60) @ turn("z", 180)):
        f.add("dark", np.vstack([foot, head]), [t for i in range(4) for j in ((i + 1) % 4,) for t in ((i, j, i + 4), (j, j + 4, i + 4))])
    a, b, c, d = foot[0], foot[3], head[0], head[3]
    middle = (a + b + c + d) / 4
    out = unit(np.cross(c - a, b - a))
    if out[0] > 0:
        out = -out
    for s in (-1, 1):
        here = middle + (b - a) * 0.235 * s
        sheet = np.eye(4)
        z = out
        up = unit((c + d - a - b) / 2 - z * z.dot((c + d - a - b) / 2))
        sheet[:3, 0], sheet[:3, 1], sheet[:3, 2], sheet[:3, 3] = np.cross(up, z), up, z, here + z * 0.03
        with f.frame(sheet, scale(max(p["dark"], NONE))):
            # Seen from the front, the far side is on the left
            eye(f, 0.27, p["lids"], 0.32 * s, p["look"])


def hawser(f, path, r, turns=6.5):
    """Three strands laid about each other."""
    fr = frames(path, up=(0, 0, 1))
    n = len(fr)
    for j in range(3):
        way = []
        for i, m in enumerate(fr):
            a = TAU * (i / (n - 1) * turns + j / 3)
            way.append(at(m, math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, 0))
        f.tube("hemp", way, r * 0.62, 9)


def arm(f, p, base, low, name, s):
    """A hawser from the eye bolt on the bale to a bale hook, the hand of every man on the wharf."""
    x, y, z, way, aside, rolled = p[name]
    bolt = at(low, 0.42 if s < 0 else -0.45, s * (LOW[1] / 2 + 0.05), LOW[2] / 2 - 0.3)
    side = base[:3, :3] @ v(0, s, 0)
    hand = at(base, x, y, z)
    hand[2] = max(hand[2], 0.12)
    elbow, hand = bent(bolt, hand, ARM, ARM, base[:3, :3] @ v(0.75 if s < 0 else 0.25, s * 0.55, -0.7 if s < 0 else -1.0))
    b, c = math.radians(way), math.radians(aside)
    d = base[:3, :3] @ v(math.cos(b) * math.cos(c), -math.sin(c), math.sin(b) * math.cos(c))
    curl = base[:3, :3] @ v(math.sin(b), 0, -math.cos(b))
    with f.frame(aim(bolt - side * 0.06, side)):
        f.lathe("hoop", [(0.02, -0.1), (0.29, -0.1), (0.29, 0.02), (0.25, 0.05), (0.12, 0.07), (0.12, 0.16), (0.02, 0.16)], 24)
    f.ball("hemp", bolt + side * 0.12, 0.23, 16)
    way = curve([bolt + side * 0.1, bolt + (elbow - bolt) * 0.55 + side * 0.08, elbow, elbow + (hand - elbow) * 0.5, hand], 46)
    way[:, 2] = np.maximum(way[:, 2], 0.2)
    hawser(f, way, 0.2)
    m = aim(hand, d, up=curl) @ turn("z", rolled)
    # The hook turns over, so the light is asked for anew
    with f.passing(m, lit=move(0, 0, 60) @ f.at @ m):
        f.lathe("lake", [(0.05, -0.26), (0.2, -0.26), (0.215, -0.2), (0.215, -0.04), (0.2, 0.02), (0.05, 0.02)], 18)
        f.lathe("hoop", [(0.05, 0.0), (0.16, 0.0), (0.13, 0.1), (0.05, 0.1)], 18)
        turned(f, "boxwood", (0, -0.34, 0.14), (0, 0.34, 0.14), [(0.015, 0), (0.08, 0), (0.11, 0.06), (0.085, 0.3), (0.105, 0.5), (0.085, 0.7), (0.11, 0.94), (0.08, 1), (0.015, 1)], 14)
        f.tube("steel", curve([(0, 0, 0.12), (0, 0, 0.42), (0.03, 0, 0.72), (0.22, 0, 0.95), (0.5, 0, 0.92), (0.64, 0, 0.7), (0.6, 0, 0.46)], 30), [0.085, 0.09, 0.09, 0.085, 0.07, 0.045, 0.01], 12)


# Stations of a boot from the heel to the toe: x, half as wide, how high above the welt
LAST = ((0.36, 0.03, 0.2), (0.34, 0.15, 0.36), (0.26, 0.2, 0.5), (0.1, 0.225, 0.56), (-0.08, 0.22, 0.52), (-0.24, 0.22, 0.42), (-0.4, 0.25, 0.34), (-0.56, 0.275, 0.31), (-0.7, 0.26, 0.29), (-0.8, 0.2, 0.24), (-0.85, 0.12, 0.17), (-0.87, 0.05, 0.1))


def footing(spec, over):
    """The frame of a boot. It turns up about its heel, and `over` lays it on its side, toward the viewer."""
    x, y, z, toes, up = spec
    return move(x, y, z) @ turn("z", toes) @ move(0.3, -0.26, 0) @ turn("x", over) @ turn("y", up) @ move(-0.3, 0.26, 0)


def boot(f, m):
    """A docker's boot."""
    with f.frame(m):
        outline = [(a, b * 1.12 + 0.01) for a, b, _ in LAST] + [(a, -b * 1.12 - 0.01) for a, b, _ in LAST[::-1]]
        f.plate("sole", outline, 0.1, 0.13)
        f.plate("leather2", [(0.4, -0.2), (0.4, 0.2), (0.08, 0.2), (0.08, -0.2)], 0.1, 0.05)
        f.plate("leather2", [(-0.2, -0.24), (-0.2, 0.24), (-0.62, 0.28), (-0.82, 0.16), (-0.82, -0.16), (-0.62, -0.28)], 0.06, 0.05)
        a = np.concatenate([np.linspace(0, math.pi, 17), [math.pi * 1.25, math.pi * 1.5, math.pi * 1.75]])

        def skin(rows, k=1.0):
            return [np.column_stack([np.full(len(a), x), w * k * np.cos(a), 0.17 + np.where(np.sin(a) > 0, h * k * np.abs(np.sin(a)) ** 0.75, 0)]) for x, w, h in rows]

        # Rings run counterclockwise about -x, the way to the toe
        loft(f, "boot", [r[::-1] for r in skin(LAST)], ends=(True, True))
        loft(f, "steel", [r[::-1] for r in skin([(x, w + 0.012, h + 0.015) for x, w, h in LAST[7:]])], ends=(True, True))
        shaft = curve([(0.12, 0, 0.5), (0.14, 0, 0.7), (0.17, 0, 0.94)], 8)
        f.tube("boot", shaft, [0.225, 0.22, 0.27], 22, flat=1.0)
        with f.frame(aim(shaft[-1], shaft[-1] - shaft[-2])):
            f.lathe("sole", [(0.25, -0.05), (0.295, -0.05), (0.295, 0.03), (0.24, 0.03)], 22)
            f.lathe("hole", [(0.25, 0.012), (0.01, 0.012)], 22)
        for i in range(4):
            q = v(-0.27 + 0.115 * i, 0, 0.17 + (0.45, 0.52, 0.6, 0.68)[i])
            f.rod("twine", q + v(0, -0.12, -0.04), q + v(0, 0.12, -0.04), 0.028, segs=8)


def leg(f, p, foot, hip, s):
    """Blue drill, tied below the knee. When there is nobody left to hold it up it slides down about the boot."""
    ankle = at(foot, 0.16, 0, 0.82)
    k = p["slump"]
    knee, _ = bent(hip, ankle, THIGH, SHIN, v(-1.0, s * 0.55, 0.0))
    path = curve([hip, knee, ankle], 26)
    if k > 0:
        n = np.linspace(1, 0, 26)
        heap = np.array([at(foot, 0.13 + 0.03 * q, 0, 0.56 + 0.3 * q) for q in n])
        path = path * (1 - k) + heap * k
    t = np.linspace(0, 1, 26)
    r = (0.34 - 0.03 * t) * (1 - k) + 0.31 * k + (0.012 + 0.028 * k) * np.sin(t * 19)
    f.tube("drill", path, r, 22)
    m = frames(path)
    with f.frame(m[0], turn("x", 180)):
        f.lathe("hole", [(0.28 - 0.06 * k, 0.012), (0.01, 0.012)], 22)
    with f.frame(m[17]):
        f.ring("twine", float(r[17]) + 0.005, 0.03, segs=22, thin=8)


def stevedore(load, bait, jib, wrecked=((1.35, 2.0, 0.8), (33.6, -7.6, -10)), **change):
    """`wrecked` is where the crane ends, as `seen`."""
    p = {**REST, **change}
    f = Foe()
    x, y, z = p["hips"]
    base = move(x, y, z) @ turn("z", p["twist"])
    trunk = base @ turn("x", p["roll"]) @ turn("y", p["pitch"])
    low = trunk @ move(0, 0, LOW[2] / 2)
    back, over, lift, aside = p["slide"]
    high = trunk @ move(HINGE[0] + back, over, LOW[2] + HINGE[1] + lift) @ turn("z", aside) @ turn("y", p["gape"]) @ move(-HINGE[0], 0, HIGH[2] / 2)
    gap(f, p, low, high)
    load(f, p, low, high)
    crane = high
    if p["wreck"] > 0:
        crane = between(high @ move(*FOOT), seen(*wrecked), p["wreck"]) @ move(*(-q for q in FOOT))
    with f.frame(crane):
        tip, start = jib(f, p)
    heading = (crane @ turn("z", -p["slew"]))[:3, 0] * -1
    tackle(f, p, bait, at(crane, *tip), at(crane, *start), heading)
    for name, s in (("lefthand", -1), ("righthand", 1)):
        arm(f, p, base, low, name, s)
    waist = move(*p["stand"]) if p["stand"] else trunk
    for name, over, s in (("near", p["over"][0], -1), ("far", p["over"][1], 1)):
        m = footing(p[name], over)
        boot(f, m)
        leg(f, p, m, at(waist, 0.02, s * 0.5, 0.12), s)
    # Cotton that is driven out between the jaws, and dust where the heap comes down
    low_down = turn("z", -VIEW["yaw"])
    clouds = [(at(low, 0.3, -1.2, LOW[2] / 2 + 0.1), 0.35, 0.25, 0.26, p["fluff"]), (at(low, -1.3, 1.15, LOW[2] / 2 + 0.2), -0.55, 0.2, 0.26, p["fluff"]),
              (at(low_down, -1.6, -0.1, 0.25), -0.5, 0.25, 0.42, p["dust"]), (at(low_down, 1.35, -0.1, 0.25), 0.1, 0.35, 0.36, p["dust"]), (at(low_down, 0.1, 0.9, 1.0), 0.1, 0.7, 0.4, p["dust"])]
    for i, (q, right, up, size, t) in enumerate(clouds):
        t = t if t < 1 else 0.0
        wisp(f, FACING, q + FACING[:3, 0] * right * t + FACING[:3, 1] * up * t, size if t > 0 else 0.0, 0.1 + 0.9 * t, seed=i + 2, lean=160.0 if right < 0 else 18.0)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """It shifts its weight from one boot to the other; the parcel swings after it, and it looks where the parcel goes."""
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.9), math.sin(w - 1.7)
    x, y, z = REST["hips"]
    return dict(
        hips=(x + 0.02 * s, y + 0.06 * s, z + 0.018 * math.cos(2 * w)), roll=1.4 * s, pitch=REST["pitch"] + 0.4 * late, gape=REST["gape"] + 0.7 * later,
        swing=REST["swing"] + 7.0 * late, bob=-3.0 * later, flex=-0.8 * late, look=(REST["look"][0] - 0.1 * late, REST["look"][1]),
        lids={15: 0.45, 16: 1.0, 17: 0.9, 18: 0.35}.get(i, 0.0),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """The pose at frame `i` on the way through `poses`, which are (frame, changes to the pose that idle begins with)."""
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """The blow shoves the upper bale off the lower one, and a hook goes up in time to hold it."""
    x, y, z = START["hips"]
    knock = dict(hips=(x + 0.12, y + 0.02, z - 0.1), pitch=7.0, roll=-2.0, slide=(0.6, 0.16, 0.06, -9.0), gape=7.0, luff=7.0, flex=6.0, swing=16.0, bob=-10.0, lids=-0.25, look=(-0.3, 0.1), lefthand=(0.85, -1.8, 0.7, 150.0, 0.0, 40.0), righthand=(-1.75, 1.35, 0.62, 140.0, -6.0, 0.0))
    caught = dict(hips=(x + 0.13, y + 0.01, z - 0.13), pitch=8.0, roll=-3.0, slide=(0.78, 0.2, 0.02, -15.0), gape=5.0, luff=-6.0, flex=-6.0, swing=27.0, bob=6.0, lids=-0.25, look=(0.25, 0.15), lefthand=(0.72, -1.66, 1.12, 84.0, 0.0, 90.0), righthand=(-1.6, 1.4, 0.75, 128.0, -6.0, 0.0))
    haul = dict(hips=(x + 0.03, y, z - 0.05), pitch=3.0, roll=-1.0, slide=(0.2, 0.08, 0.02, -5.0), gape=14.0, luff=2.0, flex=2.0, swing=-9.0, bob=8.0, lids=0.3, look=(0.1, 0.0), lefthand=(0.45, -1.66, 1.0, 88.0, 0.0, 90.0), righthand=(-2.0, 1.25, 0.4, 164.0, -6.0, 0.0))
    return act(i, [(0, {}), (1, knock), (2, caught), (3, {**caught, "swing": 14.0, "luff": -2.0, "flex": -2.0}), (5, haul), (7, {})], fluff=i / 7)


def hit_box(i):
    """The same for boxes, whose corners stand out farther than those of bales: the upper one does not slide as far."""
    p = hit(i)
    return {**p, "slide": (p["slide"][0] * 0.8, *p["slide"][1:])}


def strike(i):
    """It crouches and draws the jib back like a rod, the parcel swings in under it; then all of it goes forward and the parcel flies out."""
    (x, y, z), (nx, ny, _, na, _), (fx, fy, _, fa, _) = START["hips"], START["near"], START["far"]
    left, right = START["lefthand"], START["righthand"]
    draw = dict(hips=(x + 0.06, y, z - 0.08), pitch=6.0, gape=6.0, luff=-6.0, slew=2.0, swing=17.0, bob=-8.0, lids=0.22, look=(-0.2, 0.05), righthand=(-1.9, 1.35, 0.6, 150.0, -6.0, 0.0), lefthand=(0.85, -1.74, -0.04, 246.0, 0.0, 0.0))
    coil = dict(hips=(x + 0.01, y, z - 0.2), pitch=13.0, gape=3.0, luff=-13.0, flex=-10.0, slew=-10.0, swing=-20.0, bob=10.0, lids=0.34, look=(-0.3, 0.0), far=(fx + 0.04, fy, 0.05, fa, 16.0), righthand=(-1.5, 1.6, 0.95, 118.0, -6.0, 0.0), lefthand=(0.78, -1.72, -0.06, 236.0, 0.0, 0.0))
    launch = dict(hips=(x - 0.12, y, z + 0.02), pitch=0.0, gape=18.0, luff=8.0, flex=-14.0, slew=6.0, swing=4.0, bob=-22.0, lids=0.1, look=(-0.3, 0.0), far=(fx - 0.3, fy, 0.16, fa, 12.0), righthand=(-1.3, 1.75, 0.6, 160.0, -6.0, 0.0), lefthand=(1.2, -1.7, 0.4, 250.0, 0.0, 0.0))
    land = dict(hips=(x - 0.42, y, z - 0.1), pitch=-7.0, gape=29.0, luff=0.0, flex=4.0, slew=8.0, swing=66.0, bob=6.0, lids=-0.25, look=(-0.35, 0.0), near=(nx, ny, 0.0, na, 0.0), far=(fx - 0.45, fy, 0.0, fa, 0.0), righthand=(-0.7, 1.9, 0.0, 205.0, -6.0, 0.0), lefthand=(1.2, -1.6, 0.9, 320.0, 0.0, 0.0))
    push = {**land, "hips": (x - 0.35, y, z - 0.19), "pitch": -9.0, "gape": 21.0, "luff": -4.0, "flex": 5.0, "swing": 36.0, "bob": 30.0, "lefthand": (1.2, -1.6, 0.8, 312.0, 0.0, 0.0)}
    spent = {**push, "hips": (x - 0.36, y, z - 0.14), "pitch": -6.0, "gape": 12.0, "luff": 0.0, "flex": 3.0, "swing": 8.0, "bob": 10.0, "lids": 0.1}
    back = dict(hips=(x - 0.1, y, z - 0.03), pitch=1.0, gape=9.0, luff=2.0, flex=-3.0, slew=11.0, swing=-10.0, bob=-8.0, lids=0.0, far=(fx - 0.2, fy, 0.12, fa, 8.0), righthand=(right[0] + 0.2, right[1] + 0.1, right[2] + 0.1, 178.0, -6.0, 0.0), lefthand=(1.05, left[1], 0.2, 262.0, 0.0, 0.0))
    return act(i, [(0, {}), (2, draw), (4, coil), (5, {**coil, "swing": -27.0, "pitch": 14.0}), (6, launch), (7, land), (8, push), (10, spent), (12, back), (13, {})])


def fall(i):
    """One hoop goes, then all of them. The load comes down on every side, and the boots stand there a while with nobody in them."""
    x, y, z = START["hips"]
    t = max(i - 3.0, 0.0)
    jolt = dict(hips=(x + 0.08, y, z - 0.06), pitch=6.0, gape=5.0, lids=-0.25, look=(-0.2, 0.2), swing=14.0, luff=-3.0, righthand=(-1.8, 1.4, 0.7, 140.0, -6.0, 0.0), lefthand=(0.95, -1.75, 0.5, 200.0, 0.0, 0.0))
    swell_up = dict(hips=(x + 0.02, y, z + 0.02), pitch=2.0, gape=18.0, lids=-0.25, look=(0.0, 0.35), swing=-8.0, luff=2.0, righthand=(-1.7, 1.6, 1.0, 120.0, -6.0, 0.0), lefthand=(1.05, -1.7, 0.8, 170.0, 0.0, 0.0))
    gone = dict(hips=(x + 0.35, y + 0.25, -0.58), pitch=0.0, gape=4.0, lids=1.0, look=(0.0, 0.0), swing=10.0, bob=-50.0, righthand=(-1.9, 0.9, 0.76, 178.0, -30.0, 90.0), lefthand=(1.2, -0.52, 1.52, 4.0, 0.0, 80.0))
    keyed = lambda *row: float(np.interp(i, *zip(*row)))
    return act(i, [(0, {}), (1, jolt), (3, swell_up), (9, gone), (15, gone)], burst=t, stand=(x + 0.02, y, z + 0.02) if t > 0 else None,
               lids=keyed((0, 0), (1, -0.25), (4, -0.25), (5, 1), (15, 1)), dark=keyed((3, 1), (4, 0.9), (6, 0), (15, 0)), slump=keyed((7, 0), (8, 0.12), (9, 0.45), (10, 0.9), (11, 1), (15, 1)),
               wreck=keyed((3, 0), (4, 0.04), (5, 0.13), (6, 0.29), (7, 0.52), (8, 0.8), (9, 1), (10, 0.95), (11, 1), (15, 1)), loose=keyed((4, 0), (5, 0.1), (7, 0.52), (8, 1), (15, 1)),
               over=(keyed((11, 0), (12, 12), (13, 44), (14, 90), (15, 86)), 0.0), drum=-60 * min(t, 7), fluff=min(max(i - 2, 0) / 6, 1.0), dust=min(max(i - 7, 0) / 7, 1.0))


STUFFS = {
    "sacking": stuff((252, 226, 172), (92, 58, 30), 0.95, 0.42),
    "sacking2": stuff((238, 194, 124), (88, 50, 22), 1.0, 0.46),
    "cotton": stuff((255, 250, 238), (92, 74, 84), 0.5, 0.2, 0.8),
    "hoop": stuff((126, 144, 190), (24, 26, 46), 1.0, 0.5),
    "paint": stuff((214, 44, 40), (196, 34, 34), 1.0, 0.0, 0.6),
    "twine": stuff((150, 70, 44), (66, 24, 12), 1.0, 0.1, 0.6),
    "hemp": stuff((212, 148, 78), (82, 44, 14), 1.0, 0.4, 0.9),
    "kraft": stuff((214, 150, 92), (84, 46, 20), 1.0, 0.45),
    "drill": stuff((104, 146, 208), (18, 26, 52), 1.0, 0.5),
    "boot": stuff((162, 88, 58), (52, 20, 14), 1.0, 0.5),
    "leather2": stuff((112, 62, 48), (40, 16, 12), 1.0, 0.5),
    "sole": stuff((240, 200, 138), (84, 48, 22), 1.0, 0.3),
    "dark": stuff((24, 16, 30), (14, 9, 16), 1.0, 0.0, 0.7, True),
    "eye": stuff((255, 226, 96), (120, 70, 6), 1.0, 0.0, 0.7, True),
    "iris": stuff((250, 150, 40), (120, 50, 4), 1.0, 0.0, 0.5, True),
}

SACKS = {
    **STUFFS,
    "jute": stuff((232, 172, 98), (88, 46, 18), 1.0, 0.42),
    "jute2": stuff((206, 140, 78), (78, 38, 16), 1.0, 0.46),
    "flour": stuff((255, 246, 224), (84, 64, 66), 0.6, 0.32),
    "stripe": stuff((44, 92, 168), (20, 44, 104), 1.0, 0.0, 0.6),
    "stripe2": stuff((56, 112, 188), (24, 52, 116), 1.0, 0.3, 0.4),
    "mailbag": stuff((70, 122, 190), (14, 24, 54), 1.0, 0.45),
    "redcord": stuff((224, 52, 44), (84, 10, 14), 1.0, 0.2, 0.8),
    "wheelred": stuff((222, 56, 44), (78, 10, 12), 1.0, 0.35),
    "grain": stuff((255, 204, 92), (122, 68, 14), 1.0, 0.4),
}

IRON = {
    **STUFFS,
    "irongreen": stuff((104, 170, 128), (12, 40, 34), 1.0, 0.42),
    "iron2": stuff((74, 126, 100), (10, 32, 30), 1.0, 0.45),
    "bright": stuff((198, 208, 226), (38, 40, 62), 0.9, 0.35),
    "bufferred": stuff((222, 56, 44), (78, 10, 12), 1.0, 0.35),
    "redlead": stuff((250, 128, 66), (104, 30, 10), 1.0, 0.3, 0.8),
    "ashlar": stuff((244, 236, 218), (76, 66, 84), 0.7, 0.34),
    "chisel": stuff((92, 78, 100), (60, 48, 70), 1.0, 0.0, 0.5),
}

WOOD = {
    **STUFFS,
    "deal": stuff((246, 186, 108), (94, 48, 16), 1.0, 0.4),
    "deal2": stuff((222, 148, 78), (84, 40, 14), 1.0, 0.44),
    "gloom": stuff((66, 36, 40), (24, 12, 20), 1.0, 0.3, 0.6),
    "nail": stuff((96, 88, 108), (30, 26, 40), 1.0, 0.0, 0.6),
    "tar": stuff((52, 40, 56), (40, 30, 44), 1.0, 0.0, 0.6),
    "red": stuff((214, 44, 40), (196, 34, 34), 1.0, 0.0, 0.6),
    "teak": stuff((62, 146, 142), (10, 44, 50), 1.0, 0.42),
    "tin": stuff((206, 214, 228), (40, 42, 64), 0.9, 0.3),
    "straw": stuff((255, 226, 128), (128, 84, 22), 1.0, 0.32, 0.8),
    "straw2": stuff((246, 200, 92), (118, 74, 18), 1.0, 0.2, 0.8),
    "bottle": stuff((72, 148, 88), (10, 46, 30), 1.0, 0.4),
    "wax": stuff((222, 56, 44), (78, 10, 12), 1.0, 0.2, 0.8),
    "china": stuff((252, 252, 255), (66, 74, 110), 0.5, 0.25),
    "delft": stuff((58, 104, 196), (18, 34, 100), 1.0, 0.0, 0.6),
    "cane": stuff((226, 168, 88), (90, 50, 14), 1.0, 0.2, 0.9),
    "mahogany": stuff((92, 122, 190), (16, 24, 60), 1.0, 0.45),  # the jib is painted, as everything of the Navy is
}

FOES = {
    "stevedore": dict(make=functools.partial(stevedore, bales, parcel, timber), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(114, 24, 23), stuffs=STUFFS, **VIEW),
    "stevedore_sacks": dict(make=functools.partial(stevedore, sacks, sample, hoist), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
                            room=(114, 24, 23), stuffs=SACKS, **VIEW),
    "stevedore_crane": dict(make=functools.partial(stevedore, truck, ashlar, derrick, wrecked=((1.25, 1.8, 1.35), (22.0, 3.0, -76))),
                            clips=dict(idle=idle, hit=hit_box, strike=strike, fall=fall), room=(114, 24, 23), stuffs=IRON, **VIEW),
    "stevedore_crates": dict(make=functools.partial(stevedore, crates, teapot, timber), clips=dict(idle=idle, hit=hit_box, strike=strike, fall=fall),
                             room=(114, 24, 23), stuffs=WOOD, **VIEW),
}
