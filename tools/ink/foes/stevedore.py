"""The load that walks: two hooped bales of cotton are jaws without teeth, and something looks out of the dark between them. Hawsers are its arms
and bale hooks its hands, it stands in a docker's boots, and the crane that should lift it has grown out of its head: with a parcel on the hook
it fishes for whoever comes near, as angler fish do.

What it carries is a part to be exchanged, and so are the thing on the hook and the crane: `stevedore(LOAD, BAIT, JIB, **pose)`.
- A load is `load(f, p, low, high)`. It fills the boxes LOW and HIGH around the middles of the two jaws. `tumbled` takes each of its pieces, up to
  ten, from there to a place in the heap when it bursts, so sacks, crates or casks need no fall of their own.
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


def tumbled(p, n, m):
    """Piece `n` of a load that stands at `m`: where it is now that the load has burst, and how flat the blow of landing makes it."""
    place, turned_by, late, fly, hop = HEAP[n]
    t = p["burst"] - late
    if t <= 0:
        return m
    q = min(t / fly, 1.0)
    now = between(m, seen(place, turned_by), q)
    # It falls faster and faster, and gets up once more a little
    now[2, 3] = m[2, 3] + (place[2] - m[2, 3]) * q * q + hop * 4 * q * (1 - q)
    b = min(max((t - fly) / 3, 0.0), 1.0)
    now[2, 3] += 0.14 * 4 * b * (1 - b)
    flat = 0.16 * max(0.0, 1 - abs(t - fly) / 1.2)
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
        # The wheel at the tip, in its two cheeks
        tip = way[-1] + unit(way[-1] - way[-2]) * 0.12
        for y in (-0.13, 0.13):
            f.beam("hoop", way[-5] + v(0, y, 0), tip + unit(way[-1] - way[-2]) * 0.1 + v(0, y, 0), 0.05, 0.2, up=(0, 0, 1), bevel=0.02)
        with f.frame(move(*tip), turn("x", 90)):
            with f.turning("z", p["swing"]):
                f.lathe("brass", [(0.05, -0.08), (WHEEL + 0.05, -0.08), (WHEEL + 0.05, -0.05), (WHEEL - 0.02, 0), (WHEEL + 0.05, 0.05), (WHEEL + 0.05, 0.08), (0.05, 0.08)], 26)
            f.lathe("hoop", [(0.02, -0.2), (0.075, -0.2), (0.075, 0.2), (0.02, 0.2)], 12)
        # Winch: drum, wheel and crank on two cheeks
        rel = drum - foot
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


def stevedore(load, bait, jib, **change):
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
        crane = between(high @ move(*FOOT), seen((1.35, 2.0, 0.8), (33.6, -7.6, -10)), p["wreck"]) @ move(*(-q for q in FOOT))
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

FOES = {
    "stevedore": dict(make=functools.partial(stevedore, bales, parcel, timber), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(114, 24, 23), stuffs=STUFFS, **VIEW),
}
