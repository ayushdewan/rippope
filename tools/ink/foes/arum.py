"""The titan arum of the hothouse: the largest flower there is, which opens for one night, smells of old meat, and carries itself like an old
tragedian. The pleated leaf is its ruff, green without and crimson within; the spike that stands in it is a nose held very high, and a club; two
bracts at its foot are the hands it declaims with; and the roots that broke out of the pot are its legs.

The ruff is one leaf in pleats. `fold_line` is the way from the throat to the rim, bent by how far the leaf is open; every pleat keeps its length,
so it opens and shuts as an umbrella does. What grows in the pot is exchanged by a function: `arum(CROWN, **pose)`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from moth import bent
from steam import facing, wisp
from still import play

VIEW = dict(yaw=36, raised=8)
SHEET = facing(**VIEW)
RIGHT, UP, NEAR = SHEET[:3, 0], SHEET[:3, 1], SHEET[:3, 2]
NONE = 1e-4

PLEATS, STEPS = 17, 15  # folds of the ruff, and points along each
SPIKE = 3.95  # from the throat to the tip
FACE = 1.34  # how far up the spike the eyes are
SOIL = 0.86  # how high it stands in the pot
WISPS, GRAINS = 7, 16

# Roots: where they come out of the pot (degrees around from the front, height), and where they stand
ROOTS = ((14.0, 0.3), (-48.0, 0.34), (102.0, 0.28), (-112.0, 0.3), (164.0, 0.32))
FEET = ((-1.5, -0.6), (-1.2, 1.1), (0.3, -1.45), (0.3, 1.45), (1.45, -0.35))

REST = dict(
    pot=(0.0, 0.0, 0.52),  # the middle of its bottom
    tip=(0.0, 0.0),  # the pot leans ahead, and to the side
    lean=(-4.0, 0.0),  # the stalk leans ahead of the pot, and to the side
    turned=20.0,  # the flower is turned to the viewer
    bow=(4.0, -30.0),  # the spike is bent ahead: near the face, and toward its tip
    sway=0.0,  # and to the side
    twist=0.0,  # the spike turns about its length, the face to the viewer
    roll=0.0,  # the skin of the spike alone turns about its length, so that its bright side is up when it lies
    open=1.0,  # the ruff: 0 shut, 1 as it stands, more thrown wide
    droop=0.0,  # its rim hangs down
    limp=0.0,  # and the back of it falls as the front does
    nod=(14.0, 0.0),  # how far the ruff is tipped to the front, and to the side
    lids=0.4,
    brow=(0.0, 12.0),  # how high, how slanted
    gaze=(-6.0, 12.0),
    gape=0.0,
    pout=1.0,  # the corners of the mouth hang; -1 is a smile
    hands=(((-0.15, -0.55, 1.3), (0.35, -1.35, 1.75), (0.75, -1.75, 1.25), (1.0, -1.7, 0.8)),
           ((-0.15, 0.4, 1.3), (-1.0, 0.85, 1.35), (-1.75, 0.9, 1.75), (-2.1, 0.75, 2.35))),  # the near bract, the far one: the way each takes
    feet=FEET,
    kneel=0.0,  # 1: the roots lie flat
    wisps=((0.0, 0.0, 0.0, 0.0, 0.0),) * WISPS,  # where, how large, and its age 0..1
    grains=((0.0, 0.0, 0.0, 0.0),) * GRAINS,  # pollen: where, and how large
)


# ---------------------------------------------------------------------------------------------------------------------
# The ruff
# ---------------------------------------------------------------------------------------------------------------------
def fold_line(a, p):
    """From the throat to the rim at `a` degrees around, 0 in front: distance from the middle, height, and the lean from upright, at every step."""
    back = (1 - math.cos(math.radians(a))) / 2
    long = 1.6 + 1.05 * back**1.3
    t = np.linspace(0, 1, STEPS)
    wide = (102 - 62 * back**0.8) * np.ones(STEPS)
    lean = 14 + (wide - 14) * t**1.35
    shut = 27 - 46 * t**0.8
    lean = shut + (lean - shut) * p["open"]
    lean = lean + p["droop"] * (75 * t**1.6 + 40 * back * t) + p["limp"] * (100 * back + 20) * t**0.7
    lean = np.radians(np.minimum(lean, 178))
    d = long / (STEPS - 1)
    r = 0.4 + np.concatenate([[0], np.cumsum((np.sin(lean[1:]) + np.sin(lean[:-1])) / 2)]) * d
    z = np.concatenate([[0], np.cumsum((np.cos(lean[1:]) + np.cos(lean[:-1])) / 2)]) * d
    return r, z, lean, t * long


def pleated(p, side):
    """The faces of the ruff between ridge and valley, `side` lengths outside the middle of the leaf, as rows of (points, flow) from throat to rim."""
    out = []
    deep = 0.17 + 0.05 * (1 - min(p["open"], 1.0))
    lines = []
    for k in range(2 * PLEATS):
        a = (k + 0.5) / (2 * PLEATS) * 360
        r, z, lean, far = fold_line(a, p)
        up = 1 if k % 2 else -1
        t = np.linspace(0, 1, STEPS)
        # The ridges run out a little farther than the valleys, and the hem flutters
        off = up * deep * t**0.75 * np.minimum(r / 1.0, 1.15) + side
        r1, z1 = r + np.cos(lean) * off, z - np.sin(lean) * off
        if up > 0:
            r1, z1 = r1 + np.sin(lean) * 0.07 * t**6, z1 + np.cos(lean) * 0.07 * t**6
        r1 = np.maximum(r1, 0.3)
        w = math.radians(a)
        lines.append((np.stack([-r1 * math.cos(w), -r1 * math.sin(w), z1], 1), far, r * w))
    for k in range(2 * PLEATS):
        out.append((lines[k], lines[(k + 1) % (2 * PLEATS)]))
    return out


def on_floor(f, q, low):
    """Points of the current frame, none of them deeper than the floor: there the leaf lies on it."""
    w = np.array(q, float) @ f.at[:3, :3].T + f.at[:3, 3]
    w[:, 2] = np.maximum(w[:, 2], low)
    return (w - f.at[:3, 3]) @ f.at[:3, :3]


def ruff(f, p):
    def sheet(mat, side, first, last, turned):
        pts, tri, flow = [], [], []
        for (a, fa, wa), (b, fb, wb) in pleated(p, side):
            n = len(pts)
            for i in range(first, last):
                # Three points across, so that the light can run over a fold
                pts += [a[i], (a[i] + b[i]) / 2, b[i]]
                flow += [(fa[i], 0.0), (fa[i], 0.15), (fb[i], 0.3)]
            for i in range(last - first - 1):
                for c in (0, 1):
                    q = n + 3 * i + c
                    tri += [(q, q + 1, q + 3), (q + 1, q + 4, q + 3)] if turned else [(q, q + 3, q + 1), (q + 1, q + 3, q + 4)]
        f.add(mat, on_floor(f, pts, 0.05 + side), tri, True, flow=(*np.array(flow).T, 1.0))

    with f.named("ruff"):
        sheet("spathe", 0.02, 0, STEPS, True)
        sheet("velvet", -0.02, 0, STEPS, False)
    with f.named("hem"):
        sheet("hem", 0.04, STEPS - 2, STEPS, True)
        sheet("hem", -0.04, STEPS - 2, STEPS, False)
        rim = [(a[-1], b[-1], c[-1], d[-1]) for ((a, *_), (b, *_)), ((c, *_), (d, *_)) in zip(pleated(p, 0.04), pleated(p, -0.04))]
        f.add("hem", on_floor(f, [q for four in rim for q in four], 0.05),
              [t for k in range(len(rim)) for t in ((4 * k, 4 * k + 1, 4 * k + 2), (4 * k + 1, 4 * k + 3, 4 * k + 2))])
    # A rib on every ridge
    for k, ((a, *_), _) in enumerate(pleated(p, 0.035)):
        if k % 2:
            f.tube("rib", on_floor(f, a[:-1], 0.05), [0.05, 0.034, 0.022], 6)


# ---------------------------------------------------------------------------------------------------------------------
# The spike and the face on it
# ---------------------------------------------------------------------------------------------------------------------
def spike_way(p, throat, n=44):
    """The way of the spike in the frame of the throat. Where it comes down on the floor it lies along it."""
    near, far = p["bow"]
    t = np.linspace(0, 1, n)
    a = np.radians(near * np.clip(t / 0.35, 0, 1) + far * np.clip((t - 0.3) / 0.7, 0, 1) ** 1.5)
    b = math.radians(p["sway"]) * t
    d = np.stack([-np.sin(a), np.sin(b), np.cos(a) * np.cos(b)], 1) @ throat[:3, :3].T
    girth = np.interp(t, *np.array(GIRTH).T)
    out = [throat[:3, 3]]
    for i in range(1, n):
        step = d[i] * SPIKE / (n - 1)
        low = out[-1][2] + step[2] - girth[i]
        if low < 0 and i > n // 3:
            flat = v(step[0], step[1], 0)
            step = unit(flat) * math.sqrt(max(SPIKE**2 / (n - 1) ** 2 - (step[2] - low) ** 2, 0.0)) + v(0, 0, step[2] - low)
        out.append(out[-1] + step)
    return (np.array(out) - throat[:3, 3]) @ throat[:3, :3]


GIRTH = ((0.0, 0.3), (0.14, 0.4), (0.24, 0.56), (0.34, 0.6), (0.43, 0.46), (0.52, 0.39), (0.62, 0.4), (0.74, 0.36), (0.86, 0.26), (0.95, 0.15),
         (1.0, 0.03))


def spike(f, way, roll):
    """Fluted, and drawn out to a point."""
    n, k, flutes = len(way), 45, 9
    t = np.linspace(0, 1, n)
    girth = np.interp(t, *np.array(GIRTH).T)
    a = np.arange(k) / (k - 1) * TAU
    deep = 0.24 * np.clip((t - 0.4) / 0.12, 0, 1) * np.clip((1 - t) / 0.12, 0.2, 1)
    pts = []
    for i, m in enumerate(frames(way, (-1, 0, 0))):
        r = girth[i] * (1 - deep[i] * (0.5 + 0.5 * np.cos(a * flutes + 0.6 * math.sin(t[i] * 9))))
        w = a + math.radians(roll)
        pts.append(np.stack([np.cos(w) * r, np.sin(w) * r, a * 0], 1) @ m[:3, :3].T + m[:3, 3])
    weld = np.arange(n * k)
    weld[k - 1::k] -= k - 1
    tri = [x for i in range(n - 1) for j in range(k - 1) for q in (i * k + j,) for x in ((q, q + 1, q + k), (q + 1, q + k + 1, q + k))]
    far = np.repeat(t * SPIKE, k)
    f.add("spadix", np.vstack(pts), tri, True, flow=(far, np.tile(a, n) * 0.35, 0.2), weld=weld)


def pores(f, way, roll):
    """Warts along the side that is seen, smaller toward the tip."""
    fr = frames(way, (-1, 0, 0))
    girth = np.interp(np.linspace(0, 1, len(way)), *np.array(GIRTH).T)
    for k in range(15):
        i = 21 + int(k * 1.35)
        a = math.radians(-36 + 64 * math.sin(k * 2.4))
        with f.frame(fr[i], turn("z", math.degrees(a) + roll), move(girth[i] * 0.9, 0, 0), turn("y", 90)):
            f.lathe("wart", [(0.055 - 0.002 * k, 0.0), (0.045 - 0.002 * k, 0.04), (0.008, 0.055)], 10, crease=80)


def eyes(f, p):
    """Bulging, under heavy painted lids."""
    r = 0.36
    gx, gy = p["gaze"]
    high, slant = p["brow"]
    for s in (-1, 1):
        with f.frame(move(-0.36, s * 0.37, 0.0), turn("z", -s * 16)):
            f.ball("white", (0, 0, 0), r, 24)
            with f.frame(turn("z", -gx), turn("y", -90 - gy)):
                for mat, w, lift in (("iris", 34, 0.008), ("hole", 19, 0.016)):
                    q = np.radians(np.linspace(0, w, 5))
                    f.lathe(mat, [(math.sin(x) * (r + lift), math.cos(x) * (r + lift)) for x in q[::-1]], 24, crease=80)
                with f.frame(turn("x", 14), turn("y", 13)):
                    f.lathe("glint", [(0.05, r + 0.012), (0.045, r + 0.022), (0.004, r + 0.024)], 10, crease=80)
            # A lid is half a ball that comes over from behind; the lower one hardly moves
            cap = [(math.cos(q) * (r + 0.045), math.sin(q) * (r + 0.045)) for q in np.linspace(0, math.pi / 2, 9)]
            with f.frame(turn("x", -s * 8), turn("y", 60 - 100 * p["lids"])):
                f.lathe("lid", [(r - 0.01, 0.0), *cap], 28, crease=60)
            with f.frame(turn("y", 142)):
                f.lathe("lid", [(r - 0.01, 0.0), *((x * 0.985, z * 0.985) for x, z in cap)], 28, crease=60)
        # A brow like a small leaf
        with f.frame(move(-0.42, s * 0.38, 0.5 + 0.2 * high), turn("x", s * slant)):
            f.tube("brow", curve([(0.02, -0.34 * s, -0.08), (-0.08, -0.1 * s, 0.08), (-0.06, 0.16 * s, 0.1), (0.14, 0.4 * s, -0.04)], 14),
                   [0.03, 0.085, 0.07, 0.01], 8, flat=0.6,
                   up=(-1, 0, 0))


def mouth(f, p):
    g, c = p["gape"], p["pout"]
    with f.frame(move(-0.5, 0, -0.52)):
        f.ball("maw", (0.02, 0, 0), (0.1, 0.17 + 0.04 * g, 0.02 + 0.17 * g), 18)
        for up in (1, -1):
            y = np.linspace(-1, 1, 13)
            z = up * (0.03 + 0.17 * g) * np.sqrt(np.maximum(1 - y * y, 0)) - 0.09 * c * y * y + (0.025 * np.cos(y * 7) if up > 0 else 0)
            f.tube("lips", np.stack([-0.1 + 0.13 * y * y, y * (0.25 - 0.03 * g), z], 1), [0.02, 0.055, 0.06 if up > 0 else 0.07, 0.055, 0.02], 8)


def florets(f, way):
    """The true flowers sit in rows at the foot of the spike, where others wear pearls."""
    fr = frames(way, (-1, 0, 0))
    for row, (i, r) in enumerate(((5, 0.4), (7, 0.47))):
        with f.frame(fr[i]):
            for k in range(16):
                a = (k + 0.5 * row) / 16 * TAU
                f.ball("floret", (math.cos(a) * r, math.sin(a) * r, 0), 0.085, 10)


def titan(f, p, throat):
    """The flower. The frame is that of the throat."""
    with f.frame(throat):
        way = spike_way(p, throat)
        spike(f, way, p["roll"])
        pores(f, way, p["roll"])
        florets(f, way)
        i = int(round(FACE / SPIKE * (len(way) - 1)))
        with f.frame(frames(way, (-1, 0, 0))[i] @ turn("z", 180 + p["twist"])):
            eyes(f, p)
            mouth(f, p)
        with f.frame(turn("y", -p["nod"][0]), turn("x", p["nod"][1])):
            ruff(f, p)


# ---------------------------------------------------------------------------------------------------------------------
# The pot and what grows out of it
# ---------------------------------------------------------------------------------------------------------------------
def pot(f):
    f.lathe("clay", [(0.1, 0.0), (0.6, 0.0), (0.64, 0.05), (0.87, 0.76), (0.97, 0.76), (1.0, 0.8), (1.02, 1.0), (0.97, 1.04), (0.88, 1.04),
                     (0.85, 0.9)], 44)
    f.lathe("clay2", [(0.73, 0.3), (0.765, 0.32), (0.79, 0.4), (0.77, 0.42)], 44)
    f.lathe("soil", [(0.87, SOIL - 0.02), (0.6, SOIL + 0.03), (0.3, SOIL + 0.05), (0.1, SOIL + 0.05)], 30)
    rng = np.random.default_rng(3)
    for i in range(12):
        a, r = rng.uniform(0, TAU), rng.uniform(0.55, 0.78)
        f.ball("moss" if i % 3 else "soil", (math.cos(a) * r, math.sin(a) * r, SOIL + 0.03), rng.uniform(0.07, 0.13), 10)
    # A label of enamel on a wire
    way = NEAR[:2] / np.linalg.norm(NEAR[:2])
    with f.frame(aim((way[0] * 0.93, way[1] * 0.93, 0.5), (way[0], way[1], -0.28)), turn("z", -90 - 8)):
        f.block("enamel", (0.74, 0.36, 0.04), bevel=0.02)
        for x in (-0.31, 0.31):
            f.rivets("brass", [(x, 0, 0.02)], 0.03)
        with f.frame(move(-0.24, -0.1, 0.03)):
            f.write_line("ink", "NO.1", 0.2, 0.2, 0.01)


def pot_wall(a, z, lift=0.0):
    """A point on the wall of the pot, `a` degrees around from the front."""
    r = 0.64 + (0.87 - 0.64) * (z - 0.05) / 0.71 + lift
    w = math.radians(a)
    return v(-r * math.cos(w), -r * math.sin(w), z)


def breach(f, a, z, seed):
    """Where a root came through: a hole with a ragged edge, and cracks that run from it."""
    rng = np.random.default_rng(seed)
    n = 11
    ring = [(rng.uniform(0.17, 0.27) * math.cos(q), rng.uniform(0.15, 0.24) * math.sin(q)) for q in np.arange(n) / n * TAU]
    around = lambda x, y, lift: pot_wall(a + math.degrees(x / 0.75), min(max(z + y, 0.02), 0.75), lift)
    pts = [around(0, 0, 0.012)] + [around(x, y, 0.012) for x, y in ring]
    f.add("hole", pts, [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)])
    for k in range(4):
        i = int(rng.integers(n))
        x, y = ring[i]
        d = unit(v(x, y, 0))[:2]
        way = [v(x, y) * 0.9]
        for _ in range(4):
            way.append(way[-1] + d * 0.1 + rng.uniform(-0.06, 0.06, 2))
        for (x0, y0), (x1, y1), w in zip(way, way[1:], (0.02, 0.016, 0.011, 0.006)):
            q = unit(v(-(y1 - y0), x1 - x0, 0))[:2] * w
            f.add("stroke", [around(x0 - q[0], y0 - q[1], 0.014), around(x0 + q[0], y0 + q[1], 0.014),
                             around(x1 + q[0] * 0.7, y1 + q[1] * 0.7, 0.014),
                around(x1 - q[0] * 0.7, y1 - q[1] * 0.7, 0.014)], [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)])


def root(f, i, p, base):
    """A leg: out of the pot, over a knee and down, and there it divides."""
    a, z = ROOTS[i]
    inside, hip = (base @ np.append(pot_wall(a, z, -0.2), 1))[:3], (base @ np.append(pot_wall(a, z, 0.12), 1))[:3]
    foot = v(*p["feet"][i], 0.07)
    out = unit(v(foot[0] - hip[0], foot[1] - hip[1], 0))
    hip[2] = max(hip[2], 0.14)
    knee, foot = bent(hip, foot, 0.62, 0.86, out * 0.7 * (1 + p["kneel"]) + v(0, 0, 1 - 0.85 * p["kneel"]))
    knee[2], foot[2] = max(knee[2], 0.13), max(foot[2], 0.07)
    side = v(-out[1], out[0], 0)
    wave = 0.05 * (1 if i % 2 else -1)
    way = curve([inside, hip, (hip + knee) / 2 + side * wave, knee, (knee + foot) / 2 - side * wave + out * 0.03, foot], 26)
    f.tube("root", way, [0.2, 0.2, 0.15, 0.19, 0.12, 0.13, 0.08, 0.09, 0.07], 12)
    for k, (deg, long) in enumerate(((-78, 0.36), (-34, 0.55), (4, 0.72), (46, 0.5), (92, 0.3))):
        d = turn("z", deg)[:3, :3] @ out
        q = v(-d[1], d[0], 0) * 0.07 * (1 if k % 2 else -1)
        f.tube("root", curve([foot - out * 0.05, foot + d * long * 0.4 + q, foot + d * long * 0.75 - q + v(0, 0, -0.02),
                              foot + d * long + v(0, 0, -0.045)], 12),
               [0.075, 0.055, 0.035, 0.01], 8)
    # A second strand winds around it, and hairs hang from it
    a = np.linspace(0, 2.6 * TAU, 26) + i
    d = np.gradient(way, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    e = np.cross(d, v(0.2, 0.3, 1))
    e /= np.linalg.norm(e, axis=1)[:, None]
    f.tube("root2", way + (e * np.cos(a)[:, None] + np.cross(d, e) * np.sin(a)[:, None]) * np.interp(np.arange(26), [0, 5, 18, 25],
            [0.18, 0.16, 0.11, 0.05])[:, None],
           [0.05, 0.06, 0.055, 0.05, 0.03], 8)
    for t, s, long in ((7, 1, 0.3), (10, -1, 0.36), (13, 1, 0.24), (16, -1, 0.3), (19, 1, 0.26), (22, -1, 0.2)):
        c = way[t]
        f.tube("root", curve([c, c + side * s * long * 0.5 + v(0, 0, -0.02), c + side * s * long * 0.8 + v(0, 0, -long * 0.7)], 7),
               [0.04, 0.025, 0.006], 6)


def bract(f, way):
    """A long leaf with a fold along its middle, that does for an arm and a hand. It shows the viewer its flat side."""
    path = curve(way, 30)
    d = np.gradient(path, axis=0)
    side = np.array([unit(np.cross(NEAR, unit(q))) for q in d])
    broad = np.interp(np.linspace(0, 1, 30), np.linspace(0, 1, 11), [0.14, 0.2, 0.3, 0.44, 0.56, 0.62, 0.6, 0.52, 0.38, 0.2, 0.02])
    f.ribbon("bract", path, broad, 0.03, side=side, u=(0.0, 0.5))
    f.ribbon("bract2", path, broad, 0.03, side=side, u=(-0.5, 0.0))
    f.tube("rib", path + NEAR * 0.02, [0.06, 0.045, 0.03, 0.01], 8)
    for k in range(6):
        i = 6 + 4 * k
        for e in (1, -1):
            a, b = path[i] + NEAR * 0.03, path[min(i + 4, 29)] + side[i] * broad[i] * 0.4 * e + NEAR * 0.03
            w = unit(np.cross(b - a, NEAR)) * 0.011
            f.add("stroke", [a - w, a + w, b + w * 0.4, b - w * 0.4], [(0, 1, 2), (0, 2, 3)])


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def throat_at(p, base):
    lean, side = p["lean"]
    return base @ move(0, 0, SOIL) @ turn("z", p["turned"]) @ turn("y", -lean) @ turn("x", side) @ move(0, 0, 0.32)


def arum(crown, **change):
    p = {**REST, **change}
    f = Foe()
    base = move(*p["pot"]) @ turn("y", -p["tip"][0]) @ turn("x", p["tip"][1])
    throat = throat_at(p, base)
    with f.frame(base):
        pot(f)
        for i, (a, z) in enumerate(ROOTS):
            breach(f, a, z, i)
    for i in range(len(ROOTS)):
        root(f, i, p, base)
    a = (base @ v(0, 0, SOIL - 0.1, 1))[:3]
    f.tube("stalk", curve([a, throat[:3, 3] - throat[:3, 2] * 0.1, throat[:3, 3] + throat[:3, 2] * 0.06], 10), [0.34, 0.3, 0.36], 20)
    crown(f, p, throat)
    for way in p["hands"]:
        bract(f, np.array(way))
    for i, (x, y, z, size) in enumerate(p["grains"]):
        with f.passing(move(x, y, z), turn("z", 37 * i), turn("x", 50 * i), scale(max(size, NONE))):
            f.ball("pollen", (0, 0, 0), (1, 0.7, 0.7), 8)
    for i, (x, y, z, size, age) in enumerate(p["wisps"]):
        wisp(f, SHEET, (x, y, z), size, age, seed=i + 3)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def on_sheet(right, up, near=0.0):
    return RIGHT * right + UP * up + NEAR * near


def moved(way, *by):
    """A bract whose points are moved, on the sheet, by (right, up) each."""
    return tuple(tuple((v(*q) + on_sheet(*b)).tolist()) for q, b in zip(way, by))


NEARER, FARTHER = REST["hands"]


def idle(i):
    """The ruff opens a little and sinks back; the smell goes up; and it looks down its nose, for as long as that takes."""
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.8), math.sin(w - 1.6)
    reek = []
    for k, (r, u, size, start) in enumerate(((0.75, 3.7, 0.4, 0), (-0.85, 3.0, 0.38, 4))):
        age = min(max((i - start) / 19.5, 0.0), 1.0)
        reek.append((*on_sheet(r + 0.2 * math.sin(age * 5 + k), u + 1.5 * age, -0.6 + 1.2 * k).tolist(), size, age) if 0 < age < 1 else (0.0,) * 5)
    return dict(
        open=1.0 + 0.06 * (1 - math.cos(w)), bow=(REST["bow"][0] + 0.8 * late, REST["bow"][1] - 2.2 * later), lean=(REST["lean"][0] - 0.6 * s, 0.0),
        lids=REST["lids"] + {14: 0.2, 15: 0.5, 16: 0.58, 17: 0.4, 18: 0.15}.get(i, 0.0),
        hands=(moved(NEARER, (0, 0), (0.01 * s, 0.03 * s), (0.02 * late, 0.04 * late), (0.02 * later, 0.07 * later)),
               moved(FARTHER, (0, 0), (0, 0.02 * s), (-0.02 * late, 0.05 * late), (-0.03 * later, 0.1 * later))),
        wisps=(*reek, *REST["wisps"][2:]),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """It shuts like an umbrella, looks out over the edge, and throws itself open again."""
    x, y, z = START["pot"]
    shut = dict(pot=(x + 0.14, y, z - 0.1), tip=(-7.0, 0.0), lean=(-13.0, 0.0), open=0.0, nod=(2.0, 0.0), bow=(-6.0, -34.0), lids=0.0,
                brow=(1.2, -8.0), gape=0.7, pout=0.4,
                hands=(((-0.15, -0.55, 1.25), (0.1, -1.0, 1.9), (-0.25, -1.15, 2.35), (-0.55, -0.95, 2.75)),
                       ((-0.15, 0.4, 1.25), (-0.75, 0.65, 1.7), (-0.85, 0.5, 2.3), (-0.6, 0.4, 2.8))))
    peek = {**shut, "pot": (x + 0.1, y, z - 0.05), "tip": (-3.0, 0.0), "lean": (-6.0, 0.0), "open": 0.08, "bow": (2.0, 8.0), "gape": 0.2,
            "brow": (0.8, -4.0)}
    flounce = dict(pot=(x - 0.03, y, z + 0.05), tip=(2.0, 0.0), lean=(0.0, 0.0), open=1.22, nod=(16.0, 0.0), bow=(9.0, -34.0), lids=0.5,
                   brow=(0.3, 22.0), gape=0.15)
    return act(i, [(0, {}), (1, shut), (3, peek), (5, flounce), (7, {})])


def strike(i):
    """It draws itself up, takes a breath, and bows, as deep as one can; the spike comes down like a club, and all its pollen with it."""
    x, y, z = START["pot"]
    draw = dict(turned=30.0, pot=(x, y, z - 0.08), tip=(-5.0, 0.0), lean=(-12.0, 0.0), open=1.15, nod=(8.0, 0.0), bow=(-8.0, -26.0), lids=0.55,
                brow=(0.7, 20.0), gape=0.1,
                hands=(((-0.15, -0.55, 1.25), (0.55, -1.3, 1.5), (1.05, -1.6, 1.75), (1.38, -1.6, 2.25)),
                       ((-0.15, 0.4, 1.25), (-0.6, 1.0, 1.7), (-0.9, 1.2, 2.4), (-0.8, 1.1, 3.1))))
    high = {**draw, "pot": (x - 0.14, y, z + 0.06), "tip": (-9.0, 0.0), "lean": (-20.0, 0.0), "open": 1.32, "bow": (-16.0, -40.0), "lids": 0.1,
            "brow": (1.0, 26.0), "gape": 0.8,
            "turned": 40.0}
    swing = dict(pot=(x + 0.08, y, z + 0.05), tip=(8.0, 0.0), lean=(24.0, 0.0), open=1.15, nod=(-8.0, 0.0), bow=(20.0, -50.0), turned=-14.0,
                 twist=44.0, roll=60.0, lids=0.12,
                 brow=(0.2, 30.0), gape=1.0, gaze=(-10.0, -6.0),
                 hands=(((-0.3, -0.55, 1.3), (0.4, -1.3, 1.8), (0.95, -1.6, 2.3), (1.4, -1.5, 2.9)),
                        ((-0.3, 0.4, 1.3), (0.1, 1.1, 1.9), (0.6, 1.3, 2.5), (1.1, 1.2, 3.1))))
    blow = {**swing, "pot": (x + 0.24, y, z - 0.04), "tip": (13.0, 0.0), "lean": (38.0, 0.0), "open": 1.15, "nod": (-24.0, 0.0), "bow": (30.0, 14.0),
            "turned": -24.0, "twist": 72.0,
            "roll": 112.0, "lids": 0.2, "gape": 0.8}
    deep = {**blow, "pot": (x + 0.27, y, z - 0.1), "tip": (15.0, 0.0), "lean": (42.0, 0.0), "open": 1.28, "bow": (33.0, 34.0), "lids": 0.62,
            "gape": 0.2}
    rise = dict(pot=(x - 0.1, y, z), tip=(6.0, 0.0), lean=(20.0, 0.0), open=0.9, nod=(12.0, 0.0), bow=(20.0, 26.0), turned=-2.0, twist=20.0,
                roll=30.0, lids=0.6, brow=(0.2, 10.0))
    over = dict(pot=(x + 0.05, y, z), tip=(-2.0, 0.0), lean=(-8.0, 0.0), open=1.1, bow=(2.0, -34.0), turned=20.0, lids=0.6, brow=(0.4, 16.0))
    pose = act(i, [(0, {}), (3, draw), (5, high), (6, swing), (7, blow), (8, deep), (10, rise), (12, over), (13, {})])
    pose["wisps"] = (*START["wisps"][:2], *((*on_sheet(*q).tolist(), size, (i - 6.5 - d) / 5.4) if 0 < i - 6.5 - d < 5.4 else (0.0,) * 5 for q, size,
                                            d in DUST))
    pose["grains"] = tuple(shed(i, k) for k in range(GRAINS))
    return pose


# The pollen: where, how large and how late
DUST = (((-2.5, 2.6, 1.6), 0.7, 0.0), ((-2.3, 1.2, 1.8), 0.75, 0.1), ((-1.7, 0.7, 2.0), 0.6, 0.5), ((-1.9, 3.3, 1.2), 0.55, 0.6),
        ((-2.6, 1.9, 2.0), 0.5, 0.9))


def shed(i, k):
    t = (i - 6.6 - 0.1 * (k % 4)) / 5.8
    if not 0 < t < 1:
        return (0.0,) * 4
    a = math.radians(20 + 150 * ((k * 7) % GRAINS) / GRAINS)
    go = 1 - (1 - t) ** 2.4
    far = 0.9 + 0.7 * ((k * 5) % 7) / 6
    at = on_sheet(-2.2 + math.cos(a) * far * go * 1.2, 2.0 + math.sin(a) * far * go * 1.3 - 1.7 * t * t, 2.0)
    return (*at.tolist(), (0.07, 0.05, 0.085, 0.06)[k % 4] * (1 - t) ** 0.5)


def fall(i):
    """It is mortally offended. A hand to the brow, a last look round; then the spike goes limp, and it sinks over the edge of the pot."""
    x, y, z = START["pot"]
    gasp = dict(pot=(x + 0.02, y, z + 0.04), tip=(-4.0, 0.0), lean=(-10.0, 0.0), open=1.3, bow=(0.0, -10.0), lids=0.0, brow=(1.2, -10.0), gape=1.0,
                pout=0.5,
                hands=(((-0.15, -0.55, 1.3), (0.25, -1.3, 1.6), (0.1, -1.6, 2.2), (-0.35, -1.35, 2.55)), FARTHER))
    swoon = dict(turned=30.0, pot=(x - 0.1, y, z - 0.06), tip=(-6.0, 0.0), lean=(-16.0, 0.0), open=1.15, bow=(-10.0, -30.0), droop=0.1, lids=0.6,
                 brow=(1.0, -22.0), gape=0.5,
                 hands=(((-0.15, -0.55, 1.25), (0.45, -1.45, 2.0), (0.2, -1.5, 3.0), (-0.45, -1.2, 3.5)),
                        ((-0.15, 0.4, 1.25), (-0.9, 0.9, 1.6), (-1.6, 1.0, 1.5), (-2.1, 0.9, 1.0))))
    sway = {**swoon, "pot": (x + 0.04, y, z - 0.2), "tip": (0.0, 0.0), "lean": (2.0, 0.0), "open": 1.0, "bow": (4.0, 40.0), "droop": 0.3, "limp": 0.1,
            "lids": 0.7, "gape": 0.3, "turned": 12.0}
    sink = dict(pot=(x, y, 0.1), tip=(4.0, 0.0), lean=(26.0, 0.0), open=1.0, bow=(26.0, 90.0), droop=0.7, limp=0.4, lids=0.85, brow=(0.2, -26.0),
                gape=0.25, kneel=0.8, turned=2.0, twist=24.0,
                nod=(8.0, 0.0), feet=SPREAD, hands=(((-0.15, -0.55, 0.9), (0.5, -1.4, 1.2), (0.9, -1.7, 0.7), (1.1, -1.6, 0.25)),
                                                    ((-0.15, 0.4, 0.9), (-0.7, 0.9, 1.0), (-1.3, 1.1, 0.5), (-1.7, 1.1, 0.12))))
    down = {**sink, "pot": (x, y, 0.02), "tip": (6.0, 0.0), "lean": (48.0, 0.0), "bow": (46.0, 60.0), "droop": 0.95, "limp": 0.8, "lids": 1.0,
            "gape": 0.35, "kneel": 1.0, "turned": -6.0, "twist": 40.0, "roll": 50.0,
            "hands": (((-0.15, -0.55, 0.8), (0.4, -1.2, 0.95), (0.95, -1.45, 0.4), (1.5, -1.3, 0.08)),
                      ((-0.15, 0.4, 0.8), (-0.6, 0.9, 0.7), (-1.2, 1.2, 0.2), (-1.8, 1.3, 0.06)))}
    last = {**down, "lean": (51.0, 0.0), "droop": 1.05, "limp": 0.92, "gape": 0.15}
    pose = act(i, [(0, {}), (2, gasp), (5, swoon), (7, sway), (10, sink), (13, down), (15, last)])
    pose["wisps"] = (*START["wisps"][:2], *((*on_sheet(*q).tolist(), size, (i - 11.4 - d) / 3.2) if 0 < i - 11.4 - d < 3.2 else (0.0,) * 5 for q,
                                            size, d in LAST))
    return pose


SPREAD = ((-1.45, -0.75), (-1.6, 0.8), (0.4, -1.4), (0.1, 1.6), (1.6, -0.3))
LAST = (((-3.0, 0.55, 1.6), 0.42, 0.0), ((-2.5, 0.35, 1.8), 0.34, 0.3), ((0.0, 0.0, 0.0), 0.0, 9.0), ((0.0, 0.0, 0.0), 0.0, 9.0),
        ((0.0, 0.0, 0.0), 0.0, 9.0))


FOES = {
    "arum": dict(
        make=functools.partial(arum, titan), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(146, 16, 14), **VIEW,
        stuffs={
            "spathe": stuff((132, 184, 96), (22, 48, 24), 1.0, 0.42),
            "velvet": stuff((206, 34, 66), (70, 4, 24), 1.0, 0.4),
            "hem": stuff((250, 176, 160), (96, 20, 36), 1.0, 0.0, 0.8),
            "rib": stuff((206, 226, 144), (44, 66, 24), 1.0, 0.1, 0.8),
            "spadix": stuff((252, 214, 118), (104, 60, 20), 1.0, 0.36),
            "wart": stuff((206, 140, 92), (104, 60, 20), 1.0, 0.0, 0.7),
            "floret": stuff((255, 236, 206), (104, 40, 56), 0.9, 0.1, 0.8),
            "lid": stuff((158, 74, 142), (52, 14, 48), 1.0, 0.35),
            "white": stuff((255, 250, 232), (70, 50, 50), 0.6, 0.1),
            "iris": stuff((168, 206, 60), (40, 60, 8), 1.0, 0.0, 0.7, True),
            "glint": stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
            "brow": stuff((74, 112, 62), (16, 34, 18), 1.0, 0.4),
            "lips": stuff((176, 30, 60), (60, 4, 20), 1.0, 0.2),
            "clay": stuff((226, 124, 82), (88, 28, 14), 1.0, 0.5),
            "clay2": stuff((206, 100, 66), (88, 28, 14), 1.0, 0.4),
            "soil": stuff((96, 66, 62), (30, 16, 20), 1.0, 0.6),
            "moss": stuff((122, 150, 74), (30, 48, 18), 1.0, 0.4),
            "enamel": stuff((250, 246, 234), (58, 58, 86), 0.75, 0.2),
            "root": stuff((190, 142, 104), (62, 32, 24), 1.0, 0.55),
            "root2": stuff((222, 180, 134), (62, 32, 24), 1.0, 0.4),
            "stalk": stuff((156, 186, 116), (34, 54, 28), 1.0, 0.45),
            "bract": stuff((206, 214, 128), (62, 70, 26), 1.0, 0.25),
            "bract2": stuff((172, 188, 104), (62, 70, 26), 1.0, 0.3),
            "pollen": stuff((255, 186, 48), (130, 76, 6), 1.0, 0.0, 0.7, True),
            "vapour": stuff((255, 190, 66), (120, 72, 10), 0.95, 0.0, 0.0),
            "vapour2": stuff((220, 136, 50), (120, 72, 10), 1.0, 0.0, 0.0),
        },
    ),
}
