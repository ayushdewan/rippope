"""The switchboard, awake: a kraken. The board is its head. The drops of the annunciator are its eyelids: little brass shutters that fall when a line
calls, and behind each of them somebody looks out. The two bells of the night alarm sit on it like ears, the horn that the operator speaks into is
its mouth, and every cord is an arm with a brass plug for a claw. Four of them carry it, four are in the air.

It has no side that it looks along: it is planned as on a stage, seen from the front, x to the right, y away from the viewer, z up. Every cord has a
lane of its own in depth, so that none cuts through another. The four in the air go round in two pairs, one place in a loop of idle; they are drawn
alike, so the loop closes.

Board, cord and plug are parts to be exchanged: `kraken(BOARD, CORD, PLUG, **pose)`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, apply, curve, frames, keys, move, scale, stuff, turn
from still import play
from ticker import Way

NONE = 1e-4
VIEW = dict(yaw=0, raised=8)

# ---------------------------------------------------------------------------------------------------------------------
# Lanes: where every cord runs. Nine points from the board to the plug.
# ---------------------------------------------------------------------------------------------------------------------
# On the floor: they carry the board and hardly move
FLOOR = (
    ((-0.5, -0.5, 1.85), (-0.85, -0.95, 1.45), (-1.0, -1.15, 0.9), (-1.2, -1.2, 0.4), (-1.55, -1.2, 0.18), (-1.92, -1.2, 0.19), (-2.14, -1.2, 0.46),
     (-2.1, -1.2, 0.8), (-1.98, -1.2, 1.05)),
    ((-0.05, -0.55, 1.8), (-0.2, -1.1, 1.35), (-0.45, -1.5, 0.85), (-0.5, -1.6, 0.4), (-0.22, -1.62, 0.17), (0.18, -1.7, 0.17), (0.46, -1.85, 0.36),
     (0.4, -1.98, 0.68), (0.1, -2.0, 0.78)),
    ((0.5, -0.5, 1.85), (0.8, -0.95, 1.4), (0.95, -1.1, 0.85), (1.12, -1.15, 0.4), (1.45, -1.15, 0.18), (1.86, -1.15, 0.19), (2.1, -1.2, 0.46),
     (2.02, -1.4, 0.82), (1.72, -1.5, 0.96)),
    ((0.1, 0.45, 1.85), (-0.1, 0.85, 1.4), (-0.3, 1.1, 0.95), (-0.18, 1.3, 0.5), (0.2, 1.4, 0.36), (0.6, 1.4, 0.36), (0.92, 1.4, 0.5),
     (1.08, 1.4, 0.8), (1.16, 1.4, 1.05)),
)
# In the air: the two places of a pair, and how one goes over to the other, behind and in front
LEFT = (
    ((-0.7, -0.25, 1.9), (-1.05, -0.45, 1.5), (-1.45, -0.55, 1.32), (-1.8, -0.55, 1.46), (-1.86, -0.55, 1.84), (-1.62, -0.55, 2.16),
     (-1.34, -0.55, 2.42), (-1.3, -0.55, 2.74), (-1.5, -0.55, 2.92)),
    ((-0.5, 0.1, 1.85), (-0.98, 0.15, 1.2), (-1.55, 0.15, 1.08), (-2.02, 0.15, 1.4), (-2.08, 0.15, 1.95), (-1.92, 0.15, 2.46), (-1.8, 0.15, 2.82),
     (-1.84, 0.15, 3.08), (-2.0, 0.15, 3.18)),
    ((-0.6, 0.4, 1.95), (-0.95, 0.75, 1.9), (-1.4, 0.85, 2.0), (-1.68, 0.85, 2.5), (-1.5, 0.85, 3.05), (-1.34, 0.85, 3.6), (-1.4, 0.85, 4.06),
     (-1.6, 0.85, 4.2), (-1.77, 0.85, 4.0)),
    ((-0.85, 0.15, 1.98), (-1.1, 0.15, 1.7), (-1.36, 0.15, 1.72), (-1.52, 0.15, 2.02), (-1.5, 0.15, 2.5), (-1.44, 0.15, 3.0), (-1.42, 0.15, 3.5),
     (-1.52, 0.15, 3.84), (-1.72, 0.15, 3.9)),
)
RIGHT = (
    ((0.7, -0.25, 1.9), (1.1, -0.45, 1.5), (1.5, -0.55, 1.35), (1.82, -0.55, 1.58), (1.88, -0.55, 2.0), (1.66, -0.55, 2.36), (1.42, -0.55, 2.68),
     (1.42, -0.55, 3.0), (1.6, -0.55, 3.18)),
    ((0.5, 0.1, 1.85), (0.98, 0.15, 1.2), (1.55, 0.15, 1.1), (1.98, 0.15, 1.45), (2.04, 0.15, 2.0), (1.9, 0.15, 2.5), (1.78, 0.15, 2.84),
     (1.77, 0.15, 3.1), (1.86, 0.15, 3.3)),
    ((0.6, 0.4, 1.95), (0.95, 0.75, 1.9), (1.4, 0.85, 2.05), (1.68, 0.85, 2.55), (1.56, 0.85, 3.1), (1.4, 0.85, 3.6), (1.42, 0.85, 4.02),
     (1.58, 0.85, 4.22), (1.78, 0.85, 4.16)),
    ((0.85, 0.15, 1.98), (1.1, 0.15, 1.7), (1.37, 0.15, 1.74), (1.53, 0.15, 2.06), (1.5, 0.15, 2.55), (1.42, 0.15, 3.04), (1.4, 0.15, 3.52),
     (1.46, 0.15, 3.82), (1.62, 0.15, 3.98)),
)


def lane(loop, t):
    """A cord on its way around a pair of places: at 0 it is in the first, at 0.5 in the second. It rests a little in both."""
    t = t % 1.0
    t += -math.sin(t * 2 * TAU) / (2 * TAU) * 0.45
    k = np.array(loop, float)
    i = int(t * 4) % 4
    x = t * 4 - int(t * 4)
    a, b, c, d = (k[(i + j) % 4] for j in (-1, 0, 1, 2))
    return 0.5 * (2 * b + (c - a) * x + (2 * a - 5 * b + 4 * c - d) * x * x + (3 * b - a - 3 * c + d) * x ** 3)


def rounds(t, sway=0.0):
    """All eight cords, those in the air `t` of the way around."""
    air = [lane(LEFT, t), lane(LEFT, t + 0.5), lane(RIGHT, -t), lane(RIGHT, 0.5 - t)]
    out = []
    for k, q in enumerate([*(np.array(c, float) for c in FLOOR), *air]):
        w = np.array([0, 0, 0, 0, 0, 0, 0.15, 0.5, 1.0] if k < 4 else [0] * 9)[:, None]
        out.append(q + w * sway * math.cos(k * 1.7) * np.array([[0.4, 0, 1.0]]))
    return tuple(tuple(map(tuple, q.tolist())) for q in out)


REST = dict(
    at=(0.05, 0.0, 1.8),  # the lower edge of the board
    twist=28.0,  # it looks past the viewer at the hero
    roll=-4.0, nod=5.0,  # degrees that it leans to the right as seen, and forward
    cords=rounds(0.0),
    look=(-0.4, -0.12),  # the two great eyes: across and up, 1 is the rim
    wide=1.0,  # pupils
    lids=((0.42, 16.0), (0.42, 16.0)),  # left and right: how far shut, and how far the inner end is down, in degrees
    under=0.0,  # lower lids
    drops=(0.0,) * 12,  # 0 a shutter is up and shut, 1 it has fallen
    peep=(0.0, 0.0),  # where the little ones look
    out=0.0,  # the eyes go dark
    bells=0.0,  # which way the clapper is, -1..1
    horn=0.0,  # how far it is drawn in
    spark=((0, 0, 0, 0),) * 3,  # where, and how large
)


# ---------------------------------------------------------------------------------------------------------------------
# Cords and plugs
# ---------------------------------------------------------------------------------------------------------------------
POINTS, AROUND = 84, 14
THICK = [0.2, 0.19, 0.17, 0.15, 0.13, 0.115]
LONG = 3.4  # what a cord is long for the pen, however it bends


def alike(f, first, straight):
    """What was added since `first` gets the marks of a straight cord. So all cords are drawn alike, and one can take the place of another."""
    for i in range(first, len(f.pts)):
        c, now, _ = f.holds[i]
        p = straight(f.locals[i], i - first)
        f.holds[i] = c, now, np.vstack([p, p.mean(0), p.mean(0)])


def braid(f, way, thick=THICK, turns=12, wide=1.15, mats=("cord", "thread2")):
    """A cord in its cotton braid, with a light thread that winds around it."""
    r = np.interp(np.linspace(0, 1, POINTS), np.linspace(0, 1, len(thick)), thick)
    k = AROUND + 1
    a = np.arange(k) / AROUND * TAU
    s = np.linspace(0, LONG, POINTS)
    line = np.stack([np.repeat(s, k), np.tile(np.cos(a), POINTS) * np.repeat(r, k), np.tile(np.sin(a), POINTS) * np.repeat(r, k)], 1)
    with f.passing(np.eye(4)):
        first = len(f.pts)
        pts = way.p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * way.side[:, None] + np.sin(a)[None, :, None] * way.up[:, None])
        tri = [t for i in range(POINTS - 1) for j in range(AROUND) for q in (i * k + j,) for t in ((q, q + 1, q + k), (q + 1, q + k + 1, q + k))]
        weld = np.arange(POINTS * k)
        weld[AROUND::k] -= AROUND
        f.add(mats[0], pts.reshape(-1, 3), tri, True, None, (np.repeat(s, k), np.tile(a, POINTS) * 0.12, 0.12), weld)
        # The light thread: a band that lies on the cord and goes around it every so often
        n = 190
        t = np.linspace(0.02, 0.985, n) * (POINTS - 1)
        get = lambda q: np.stack([np.interp(t, np.arange(POINTS), q[:, c]) for c in range(q.shape[1])], 1)
        c, x, y, rr = get(way.p), get(way.side), get(way.up), np.interp(t, np.arange(POINTS), r) + 0.012
        b = np.linspace(0, turns * TAU, n)
        rows, flat, across = [], [], np.linspace(-wide, wide, 7)
        for d in across:
            rows.append(c + rr[:, None] * (np.cos(b + d)[:, None] * x + np.sin(b + d)[:, None] * y))
            flat.append(np.stack([t / (POINTS - 1) * LONG, np.cos(b + d) * rr, np.sin(b + d) * rr], 1))
        f.add(mats[1], np.vstack(rows), [q for m in range(6) for i in range(m * n, m * n + n - 1) for q in ((i, i + 1, i + n),
            (i + 1, i + n + 1, i + n))], True, None,
              (np.tile(t / (POINTS - 1) * LONG, 7), np.repeat(across * 0.12, n), 1.0))
        flat = np.vstack(flat)
        alike(f, first, lambda loc, i: line if i == 0 else flat)


def plug(f, way):
    """A jack plug: a red grip, a brass sleeve and the ball at its tip."""
    m = way.at(way.long)
    with f.passing(m, scale(0.9)):
        f.lathe("grip", [(0.02, -0.1), (0.1, -0.1), (0.135, -0.05), (0.15, 0.04), (0.15, 0.3), (0.165, 0.33), (0.165, 0.39), (0.1, 0.42),
                         (0.02, 0.42)], 18)
        f.lathe("plug", [(0.02, 0.41), (0.088, 0.41), (0.088, 0.64), (0.02, 0.64)], 16)
        f.lathe("black", [(0.02, 0.635), (0.09, 0.635), (0.09, 0.68), (0.02, 0.68)], 16)
        f.lathe("plug", [(0.02, 0.675), (0.05, 0.675), (0.056, 0.7), (0.1, 0.76), (0.1, 0.8), (0.05, 0.88), (0.02, 0.9)], 16)


# ---------------------------------------------------------------------------------------------------------------------
# The board
# ---------------------------------------------------------------------------------------------------------------------
W, D, H = 2.1, 0.94, 2.16  # wide, deep, high
FRONT = -D / 2
EYES, EYE = ((-0.47, 1.0), (0.47, 1.0)), 0.38
DROPS = [(-0.8 + 0.32 * i, 1.88 - 0.3 * j) for j in (0, 1) for i in range(6)]
SMALL = 0.125


def out_of(x, z, lift=0.0):
    """A frame on the panel: x across, y up, z out of it."""
    return move(x, FRONT - 0.03 - lift, z) @ turn("x", 90)


def drop(f, p, i):
    """One line: a ring, somebody behind it, and the shutter that is hinged at its lower edge."""
    x, z = DROPS[i]
    a, b = p["peep"]
    r = SMALL
    with f.frame(out_of(x, z)):
        f.lathe("gilt", [(r - 0.01, 0.0), (r + 0.024, 0.0), (r + 0.024, 0.035), (r - 0.01, 0.045)], 20)
        f.lathe("white", [(r, 0.004), (0.02, 0.012)], 18)
        with f.frame(move(a * r * 0.42, b * r * 0.42, 0.014)):
            f.lathe("pupil", [(r * 0.5, 0.0), (0.012, 0.008)], 14)
        with f.frame(move(0, 0, 0.024), scale(max(p["out"], NONE))):
            f.lathe("dark", [(r, 0.0), (0.012, 0.004)], 16)
        q = min(max(p["drops"][i], 0.0), 1.2)
        with f.frame(move(0, -r - 0.008, 0.045), turn("x", 122 * q)):
            with f.frame(move(0, r + 0.008, 0)):
                f.lathe("shutter", [(0.012, -0.012), (r + 0.012, -0.012), (r + 0.012, 0.006), (r * 0.7, 0.014), (0.012, 0.018)], 20)
                # The line of a closed eye
                f.lathe("dark", [(r * 0.66, 0.018), (r * 0.44, 0.024)], 12, arc=(205, 335))
        f.rod("steel", (-r * 0.7, -r - 0.008, 0.045), (r * 0.7, -r - 0.008, 0.045), 0.014, segs=8)


LID = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # about the hinge: from above, over the front, to below


def eye(f, p, k):
    """A great drop: a bull's-eye in a brass ring, and two shutters that slide over it."""
    x, z = EYES[k]
    s = -1 if k == 0 else 1
    r, flat = EYE, 0.5
    shut, slant = p["lids"][k]
    with f.frame(out_of(x, z)):
        f.lathe("gilt", [(r - 0.02, 0.0), (r + 0.07, 0.0), (r + 0.075, 0.05), (r + 0.04, 0.1), (r - 0.01, 0.1)], 34)
        for i in range(8):
            q = (i + 0.5) / 8 * TAU
            with f.frame(move(math.cos(q) * (r + 0.045), math.sin(q) * (r + 0.045), 0.08)):
                f.lathe("steel", [(0.022, 0), (0.016, 0.018), (0.006, 0.02)], 6)
        with f.frame(move(0, 0, 0.03), scale(1, 1, flat)):
            ring = lambda a, b, lift, n=6: [((r + lift) * math.sin(q), (r + lift) * math.cos(q)) for q in np.radians(np.linspace(a, b, n))]
            f.lathe("white", ring(89, 1, -0.012, 10), 32, crease=170)
            a, b = p["look"]
            with f.frame(turn("y", 42 * a), turn("x", -42 * b)):
                g = max(p["wide"], NONE)
                f.lathe("glow2", ring(48, 1, -0.004, 6), 28, crease=170)
                f.lathe("dark", ring(max(48 * p["out"], 0.05), 0.02, 0.002, 6), 28, crease=170)
                # The pupil of an octopus is a slot that lies flat
                q = np.radians(np.linspace(0, 360, 25))[:-1]
                slot = np.stack([np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.6 * 0.6, np.sign(np.sin(q)) * np.abs(np.sin(q)) ** 0.7 * 0.24 * g],
                                1) * r
                bent = lambda u, lift: np.column_stack([u, np.sqrt(np.maximum((r + lift) ** 2 - (u ** 2).sum(1), 0))])
                f.add("pupil", np.vstack([bent(slot * 1e-3, 0.01), bent(slot * 0.5, 0.01), bent(slot, 0.01)]),
                      [t for k_ in (0, 24) for i in range(24) for j in ((i + 1) % 24,) for t in ((k_ + i, k_ + 24 + i, k_ + j),
                          (k_ + j, k_ + 24 + i, k_ + 24 + j))], True)
                with f.frame(turn("y", -20), turn("x", -20)):
                    f.lathe("shine", ring(8, 0.5, 0.016, 3), 14, crease=170)
            # The shutters: shells that come over it from above and from below
            for mat, turned_, cover, lift in (("shutter", slant * s, shut, 0.03), ("shutter2", 180.0, p["under"], 0.024)):
                with f.frame(turn("z", turned_), LID):
                    t = np.radians(np.linspace(-88, 88, 13))
                    e = 180.0 * cover
                    shell = [((r + lift) * math.cos(q), (r + lift) * math.sin(q)) for q in t]
                    f.lathe(mat, shell, 18, crease=170, arc=(0.0, max(e, 0.5)))
                    e = math.radians(max(e, 0.5))
                    f.tube(mat, [((r + lift) * math.cos(q) * math.cos(e), (r + lift) * math.cos(q) * math.sin(e),
                                  (r + lift) * math.sin(q)) for q in t], 0.022, 8)


def cabinet(f, p):
    """The board: a walnut case with the drops, the two great eyes, a row of jacks, the bells on top and the horn."""
    f.block("walnut", (W, D, H), (0, 0, H / 2), bevel=0.05)
    f.block("panel", (W - 0.22, 0.05, H - 0.2), (0, FRONT - 0.005, H / 2 + 0.03))
    for x in (-1, 1):
        f.block("walnut2", (0.13, 0.1, H), (x * (W / 2 - 0.06), FRONT - 0.03, H / 2), bevel=0.03)
        for z in (0.12, H - 0.12):
            with f.frame(out_of(x * (W / 2 - 0.06), z, 0.05)):
                f.lathe("gilt", [(0.05, 0), (0.04, 0.03), (0.01, 0.04)], 12)
    # Cornice and foot, and a gable with the name of the exchange
    for z, w, h in ((H + 0.04, 0.16, 0.1), (H + 0.13, 0.28, 0.08), (-0.03, 0.2, 0.12)):
        f.block("walnut2", (W + w, D + w, h), (0, 0, z), bevel=0.03)
    f.block("gilt", (W + 0.2, D + 0.2, 0.025), (0, 0, H + 0.085))
    for i in range(len(DROPS)):
        drop(f, p, i)
    for k in range(2):
        eye(f, p, k)
    # Jacks
    for i in range(8):
        with f.frame(out_of(-0.77 + 0.22 * i, 0.4)):
            f.lathe("gilt", [(0.035, 0.0), (0.075, 0.0), (0.07, 0.04), (0.035, 0.045)], 16)
            f.lathe("dark", [(0.045, 0.012), (0.008, 0.014)], 12)
    bells(f, p)
    # The horn
    with f.frame(out_of(0.0, 0.3, 0.02 - p["horn"]), turn("x", 12), scale(1.25)):
        f.lathe("black", [(0.13, -0.02), (0.13, 0.05), (0.06, 0.1), (0.055, 0.2)], 24, crease=60)
        f.lathe("horn", [(0.05, 0.16), (0.06, 0.26), (0.1, 0.36), (0.19, 0.44), (0.215, 0.45), (0.2, 0.47), (0.1, 0.4), (0.03, 0.3)], 28, crease=170)
        f.lathe("dark", [(0.12, 0.41), (0.01, 0.39)], 20)
    # From here the cords come: a skirt with a brass edge
    with f.frame(scale(1, 0.62, 1)):
        f.lathe("walnut2", [(0.2, -0.3), (0.76, -0.28), (0.96, -0.08), (0.96, 0.0), (0.2, 0.0)], 36)
        f.lathe("gilt", [(0.74, -0.31), (0.8, -0.3), (0.8, -0.24), (0.76, -0.23)], 36)


def bells(f, p):
    """The night alarm: two gongs and a clapper."""
    z = H + 0.17
    for s in (-1, 1):
        with f.frame(move(s * 0.44, 0, z), turn("y", s * 16)):
            f.rod("steel", (0, 0, 0), (0, 0, 0.3), 0.04, segs=10)
            f.lathe("gilt", [(0.34, 0.14), (0.355, 0.15), (0.34, 0.24), (0.26, 0.36), (0.12, 0.43), (0.02, 0.44)], 30, crease=60)
            f.lathe("gilt", [(0.02, 0.43), (0.05, 0.43), (0.06, 0.48), (0.03, 0.53), (0.01, 0.53)], 12)
    with f.frame(move(0, 0, z), turn("y", p["bells"] * 11)):
        f.rod("steel", (0, 0, 0), (0, 0, 0.42), 0.024, segs=8)
        f.ball("lake", (0, 0, 0.47), 0.08, 14)
    f.block("walnut2", (0.3, 0.3, 0.1), (0, 0, z + 0.02), bevel=0.03)


# ---------------------------------------------------------------------------------------------------------------------
# The creature
# ---------------------------------------------------------------------------------------------------------------------
BOLT = [(0.0, 0.62), (0.16, 0.2), (0.62, 0.3), (0.26, 0.0), (0.52, -0.44), (0.06, -0.2), (-0.2, -0.64), (-0.2, -0.16), (-0.66, -0.1), (-0.26, 0.12),
        (-0.42, 0.52), (-0.08, 0.22)]


def sparks(f, p):
    for x, y, z, size in p["spark"]:
        with f.passing(move(x, y, z) @ turn("x", 90) @ scale(max(size, NONE)), lit=move(0, 0, 60)):
            f.plate("spark", BOLT, 0.05)
            f.plate("shine", [(q[0] * 0.5, q[1] * 0.5) for q in BOLT], 0.05, 0.05)


def head(p):
    return move(*p["at"]) @ turn("z", -p["twist"]) @ turn("y", p["roll"]) @ turn("x", -p["nod"])


HOLD = np.array([1.0, 0.5, 0.12, 0, 0, 0, 0, 0, 0])[:, None]  # how much of a cord goes along when the board moves


def ways(p):
    """The eight cords. Where they come out of the board they go with it."""
    m = head(p) @ np.linalg.inv(head(REST))
    out = []
    for c in p["cords"]:
        c = np.array(c, float)
        out.append(Way(curve(c + (apply(m, c) - c) * HOLD, 120), POINTS, (0.0, 1.0, 0.0)))
    return out


def kraken(board, cord, tip, **pose):
    p = {**REST, **pose}
    f = Foe()
    with f.frame(head(p)):
        board(f, p)
    for way in ways(p):
        cord(f, way)
        tip(f, way)
    sparks(f, p)
    return f


def idle(i):
    """The cords in the air go on by one place, each pair around itself. Two lines call, one after the other: a shutter falls, somebody looks out, and
    it is put up again."""
    w = i / 24 * TAU
    q = keys(i, dict(a=[(5, 0), (6.5, 1), (11, 1), (13, 0)], b=[(12, 0), (13.5, 1), (18, 1), (20, 0)],
                     x=[(5, 0.2), (8, -1.0), (12, 0.4), (15, 0.9), (18, -0.7), (20, 0.2)],
                     look=[(0, (-0.4, -0.12)), (9, (-0.4, -0.12)), (12, (-0.1, -0.1)), (17, (-0.1, -0.1)), (20, (-0.4, -0.12))]))
    drops = [0.0] * 12
    drops[1], drops[10] = q["a"], q["b"]
    return dict(cords=rounds(i / 48, 0.05 * math.sin(w)), drops=tuple(drops), peep=(q["x"], -0.2), look=q["look"],
                roll=REST["roll"] + 0.7 * math.sin(w))


START = {**REST, **idle(0)}


def with_cords(**ways_):
    """The cords at rest, but these (c0 to c7) as given."""
    out = list(START["cords"])
    for name, way in ways_.items():
        out[int(name[1])] = tuple(way)
    return tuple(out)


def shifted(k, *by):
    """Cord `k` at rest with its points moved, from the third on; the last goes for all that follow."""
    c = START["cords"][k]
    by = [(0, 0, 0), (0, 0, 0), *by]
    by += [by[-1]] * (9 - len(by))
    return tuple(tuple(a + b for a, b in zip(q, d)) for q, d in zip(c, by))


ROOT = {k: START["cords"][k][0] for k in range(8)}
HALF = (1, 2, 4, 6, 9, 11)  # the shutters that a blow knocks down


def fallen(which, much):
    return tuple(much if k in which else 0.0 for k in range(12))


def hit(i):
    """Half the shutters fall from the blow, the alarm rings, and the cords fly up."""
    back = dict(at=(0.2, 0.0, 1.74), roll=12.0, nod=-8.0, twist=16.0, lids=((0.86, -8.0), (0.86, -8.0)), under=0.16, drops=fallen(HALF, 1.0),
                bells=1.0, horn=-0.06,
                cords=with_cords(c0=shifted(0, (0.05, 0, 0), (0.05, 0, 0.02), (0, 0, 0.05), (-0.05, 0, 0.12), (-0.1, 0, 0.2), (-0.1, 0, 0.3)),
                                 c2=shifted(2, (0.1, 0, 0), (0.1, 0, 0), (0.05, 0, 0), (0.05, 0, 0.08), (0.05, 0, 0.14)),
                                 c4=shifted(4, (0.1, 0, 0.12), (0.0, 0, 0.3), (-0.02, 0, 0.5), (-0.2, 0, 0.7), (-0.36, 0, 0.86), (-0.4, 0, 0.84),
                                            (-0.36, 0, 0.6)),
                                 c5=shifted(5, (0.1, 0, 0.0), (0.1, 0, 0.1), (0.1, 0, 0.16), (0.0, 0, 0.2), (-0.16, 0, 0.14), (-0.22, 0, 0.0),
                                            (-0.22, 0, -0.2)),
                                 c6=shifted(6, (0.2, -0.2, 0.0), (0.24, -0.3, 0.0), (0.3, -0.4, 0.0), (0.44, -0.5, -0.05), (0.56, -0.5, -0.1),
                                            (0.52, -0.5, -0.14), (0.36, -0.5, -0.1)),
                                 c7=shifted(7, (0.1, 0, 0.0), (0.12, 0, 0.0), (0.2, 0, 0.0), (0.2, 0, -0.1), (0.14, 0, -0.2), (0.06, 0, -0.26),
                                            (0.0, 0, -0.34))))
    sway = dict(at=(-0.02, 0.0, 1.78), roll=-9.0, nod=9.0, twist=32.0, lids=((0.6, 6.0), (0.5, 22.0)), under=0.06, drops=fallen(HALF, 0.86),
                bells=-1.0, peep=(-0.6, 0.0),
                cords=with_cords(c4=shifted(4, (0.0, 0, 0.0), (-0.04, 0, 0.05), (-0.05, 0, 0.06), (0.0, 0, 0.0), (0.06, 0, -0.08), (0.1, 0, -0.14),
                                            (0.14, 0, -0.2)),
                                 c5=shifted(5, (0.0, 0, 0.0), (-0.06, 0, 0.0), (-0.08, 0, 0.0), (0.0, 0, 0.0), (0.08, 0, 0.02), (0.14, 0, 0.06),
                                            (0.16, 0, 0.12)),
                                 c6=shifted(6, (0.0, 0, 0.0), (-0.04, 0, 0.0), (-0.06, 0, -0.05), (-0.1, 0, -0.06), (-0.1, 0, -0.04), (-0.08, 0, 0.0),
                                            (-0.06, 0, 0.1)),
                                 c7=shifted(7, (0.0, 0, 0.0), (-0.05, 0, 0.0), (-0.1, 0, 0.04), (-0.12, 0, 0.06), (-0.1, 0, 0.08), (-0.06, 0, 0.12),
                                            (-0.04, 0, 0.18))))
    up = dict(roll=-2.0, nod=4.0, lids=((0.34, 18.0), (0.34, 18.0)), drops=fallen(HALF[::2], 0.8), bells=0.5, peep=(-0.8, 0.0))
    return play(i, START, [(0, {}), (1, back), (3, sway), (5, up), (7, {})])


def strike(i):
    """It draws its plugs back, all eyes on one line; then three of them go in at once, and every line on the board calls."""
    pull = dict(at=(0.2, 0.0, 1.66), roll=5.0, nod=2.0, twist=34.0, lids=((0.56, 20.0), (0.56, 20.0)), look=(-0.62, -0.1),
                cords=with_cords(c0=(ROOT[0], (-0.82, -1.06, 1.36), (-1.05, -1.3, 0.86), (-1.4, -1.34, 0.5), (-1.7, -1.34, 0.34),
                                     (-1.86, -1.34, 0.56), (-1.72, -1.34, 0.86), (-1.5, -1.38, 0.98), (-1.42, -1.44, 1.2)),
                                 c4=(ROOT[4], (-0.95, -0.5, 1.5), (-1.3, -0.62, 1.3), (-1.66, -0.62, 1.42), (-1.76, -0.62, 1.8), (-1.5, -0.62, 2.1),
                                     (-1.22, -0.62, 2.36), (-1.24, -0.62, 2.68), (-1.5, -0.62, 2.76)),
                                 c5=(ROOT[5], (-0.95, 0.75, 1.9), (-1.35, 0.85, 2.05), (-1.6, 0.85, 2.5), (-1.42, 0.85, 3.05), (-1.12, 0.85, 3.6),
                                     (-1.0, 0.85, 4.14), (-1.24, 0.85, 4.44), (-1.52, 0.85, 4.36)),
                                 c6=shifted(6, (0.0, 0, 0.0), (0.0, 0, 0.0), (0.04, 0, 0.1), (0.04, 0, 0.2), (0.08, 0, 0.3), (0.08, 0, 0.4)),
                                 c7=shifted(7, (0, 0, 0), (0, 0, 0), (0.05, 0, -0.1), (0.04, 0, -0.2), (0.0, 0, -0.2))))
    low = (ROOT[0], (-0.86, -1.08, 1.34), (-1.14, -1.34, 0.98), (-1.36, -1.36, 0.8), (-1.54, -1.36, 0.73), (-1.7, -1.36, 0.73), (-1.8, -1.36, 0.76),
           (-1.88, -1.36, 0.8), (-1.96, -1.36, 0.85))
    mid = (ROOT[4], (-0.98, -0.36, 1.84), (-1.16, -0.56, 1.84), (-1.32, -0.62, 1.88), (-1.48, -0.62, 1.94), (-1.64, -0.62, 1.99),
           (-1.77, -0.62, 2.03), (-1.87, -0.62, 2.06), (-1.97, -0.62, 2.08))
    high = (ROOT[5], (-1.16, 0.78, 2.05), (-1.38, 0.85, 2.5), (-1.34, 0.85, 2.95), (-1.42, 0.85, 3.3), (-1.56, 0.85, 3.5), (-1.7, 0.85, 3.54),
            (-1.84, 0.85, 3.5), (-1.96, 0.85, 3.42))
    behind = dict(c6=shifted(6, (0, 0, 0.1), (0.04, 0, 0.1), (0.08, 0, 0.05), (0.1, 0, -0.06), (0.1, 0, -0.16), (0.08, 0, -0.26), (0.1, 0, -0.4)))
    behind["c7"] = shifted(7, (0, 0, 0.1), (0.05, 0, 0.1), (0.16, 0, 0.1), (0.2, 0, 0.0), (0.12, 0, -0.1), (0.0, 0, -0.1), (-0.1, 0, 0.0))
    every = (1.0,) * 12
    # on its way
    home = lambda way, k: (way[0], *((way[0][0] + (x - way[0][0]) * k, y, z + 0.1 * math.sin(n * TAU / 16)) for n,
                                     (x, y, z) in enumerate(way[1:], 1)))
    go = dict(at=(0.12, 0.0, 1.8), roll=-7.0, nod=6.0, twist=36.0, lids=((0.24, 14.0), (0.24, 14.0)), look=(-0.66, -0.06), bells=0.4,
              cords=with_cords(c0=home(low, 0.74), c4=home(mid, 0.7), c5=home(high, 0.74), **behind))
    hits = dict(at=(0.0, 0.0, 1.84), roll=-11.0, nod=8.0, twist=38.0, lids=((0.06, 0.0), (0.06, 0.0)), look=(-0.7, -0.04), drops=(0.5,) * 12,
                peep=(-1.0, 0.0), bells=1.0, horn=-0.08,
                cords=with_cords(c0=low, c4=mid, c5=high, **behind), spark=((-2.46, -1.56, 1.02, 0.42), (-2.48, -0.9, 2.14, 0.56),
                                                                            (-2.44, 0.5, 3.16, 0.44)))
    wave = lambda way, a: tuple((x, y, z + a * math.sin(n * 1.5)) for n, (x, y, z) in enumerate(way))
    hums = {**hits, "at": (0.03, 0.0, 1.82), "bells": -1.0, "drops": every, "cords": with_cords(c0=wave(low, 0.05), c4=wave(mid, -0.05),
        c5=wave(high, 0.05), **behind),
            "spark": ((-2.46, -1.56, 1.02, 0.56), (-2.48, -0.9, 2.14, 0.4), (-2.44, 0.5, 3.16, 0.58))}
    holds = {**hits, "at": (0.05, 0.0, 1.82), "drops": (0.92,) * 12, "cords": with_cords(c0=wave(low, -0.04), c4=wave(mid, 0.05),
                                                                                         c5=wave(high, -0.04), **behind),
                                                                                             "spark": ((-2.46, -1.56, 1.02, 0.24),
                                                                                                 (-2.48, -0.9, 2.14, 0.5), (-2.44, 0.5, 3.16, 0.2))}
    out = dict(spark=tuple((x, y, z, 0.0) for x, y, z, _ in hits["spark"]), at=(0.16, 0.0, 1.76), roll=3.0, nod=2.0, twist=26.0,
               lids=((0.5, 10.0), (0.5, 10.0)), look=(-0.5, -0.1),
               drops=tuple(0.9 if k % 6 > 2 else 0.2 for k in range(12)), bells=-0.4,
               peep=(-0.6, 0.0), cords=with_cords(c0=shifted(0, (0, 0, 0), (0, 0, 0.1), (0, 0, 0.16), (0.1, 0, 0.12), (0.12, 0, 0.0)),
                                                 c4=shifted(4, (0.04, 0, 0.05), (0.06, 0, 0.1), (0.05, 0, 0.12), (0.05, 0, 0.12), (0.08, 0, 0.0),
                                                            (0.12, 0, -0.1), (0.18, 0, -0.16)),
                                                 c5=shifted(5, (0, 0, 0), (0.04, 0, 0), (0.1, 0, 0), (0.12, 0, 0), (0.14, 0, 0.0), (0.16, 0, 0.05),
                                                            (0.18, 0, 0.1))))
    return play(i, START, [(0, {}), (2, {**pull, "at": (0.12, 0.0, 1.74), "roll": 1.0}), (5, pull), (6, go), (7, hits), (8, hums), (9, holds),
                           (11, out), (13, {})])


def fall(i):
    """Every line calls at once and nobody answers. The shutters fall one after the other, the cords go limp, and the board comes
    down between them."""
    alarm = dict(at=(0.05, 0.0, 1.9), roll=2.0, nod=-4.0, twist=20.0, lids=((0.0, 0.0), (0.0, 0.0)), look=(0.0, 0.3), wide=0.5,
                 cords=with_cords(c4=shifted(4, (0, 0, 0.1), (0, 0, 0.2), (0, 0, 0.3), (-0.1, 0, 0.3), (-0.16, 0, 0.34), (-0.14, 0, 0.4),
                                             (-0.06, 0, 0.5)),
                                  c6=shifted(6, (0, 0, 0.1), (0, 0, 0.2), (0.04, 0, 0.3), (0.1, 0, 0.3), (0.14, 0, 0.3), (0.06, 0, 0.4),
                                             (0.0, 0, 0.5))))
    limp = dict(at=(0.02, 0.0, 1.66), roll=-6.0, nod=8.0, twist=24.0, lids=((0.2, -10.0), (0.3, -14.0)), look=(0.3, -0.4), wide=0.8, out=0.0,
                horn=0.05,
                cords=with_cords(c4=(ROOT[4], (-1.0, -0.45, 1.62), (-1.35, -0.62, 1.5), (-1.65, -0.7, 1.5), (-1.84, -0.75, 1.4), (-1.94, -0.75, 1.26),
                                     (-1.99, -0.75, 1.14), (-2.02, -0.75, 1.06), (-2.05, -0.75, 1.0)),
                                 c5=(ROOT[5], (-1.16, 0.8, 1.86), (-1.4, 0.85, 1.92), (-1.62, 0.85, 2.1), (-1.84, 0.85, 2.05), (-1.98, 0.85, 1.84),
                                     (-2.02, 0.85, 1.6), (-2.03, 0.85, 1.4), (-2.03, 0.85, 1.2)),
                                 c6=(ROOT[6], (1.26, -0.5, 1.56), (1.48, -0.62, 1.5), (1.66, -0.7, 1.52), (1.84, -0.75, 1.42), (1.88, -0.75, 1.28),
                                     (1.9, -0.75, 1.16), (1.91, -0.75, 1.07), (1.91, -0.75, 1.0)),
                                 c7=(ROOT[7], (0.95, 0.75, 1.9), (1.34, 0.85, 1.9), (1.6, 0.85, 2.1), (1.78, 0.85, 2.04), (1.88, 0.85, 1.84),
                                     (1.92, 0.85, 1.6), (2.01, 0.85, 1.4), (2.01, 0.85, 1.2))))
    flat = with_cords(
        c0=(ROOT[0], (-0.82, -1.0, 1.72), (-1.02, -1.25, 0.6), (-1.26, -1.3, 0.3), (-1.5, -1.3, 0.2), (-1.68, -1.3, 0.19), (-1.8, -1.3, 0.19),
            (-1.88, -1.3, 0.19), (-1.94, -1.3, 0.19)),
        c1=(ROOT[1], (-0.1, -1.3, 1.62), (0.14, -1.74, 0.62), (0.1, -1.86, 0.32), (-0.1, -1.9, 0.21), (-0.36, -1.9, 0.2), (-0.6, -1.9, 0.2),
            (-0.8, -1.9, 0.19), (-0.98, -1.9, 0.19)),
        c2=(ROOT[2], (0.98, -1.34, 1.42), (1.2, -1.4, 0.7), (1.46, -1.28, 0.36), (1.8, -1.36, 0.21), (1.98, -1.56, 0.2), (1.86, -1.78, 0.2),
            (1.6, -1.86, 0.19), (1.36, -1.88, 0.19)),
        c3=(ROOT[3], (0.3, 1.1, 1.72), (0.6, 1.4, 0.7), (0.96, 1.5, 0.4), (1.24, 1.5, 0.22), (1.42, 1.5, 0.2), (1.54, 1.5, 0.2), (1.62, 1.5, 0.2),
            (1.7, 1.5, 0.2)),
        c4=(ROOT[4], (-1.06, -0.5, 1.86), (-1.36, -0.7, 0.98), (-1.6, -0.78, 0.9), (-1.8, -0.78, 0.66), (-1.76, -0.78, 0.44), (-1.74, -0.78, 0.36),
            (-1.8, -0.78, 0.33), (-1.88, -0.78, 0.31)),
        c5=(ROOT[5], (-1.3, 0.95, 1.8), (-1.46, 1.0, 1.3), (-1.66, 1.0, 1.34), (-1.86, 1.0, 1.1), (-1.9, 1.0, 0.76), (-1.84, 1.0, 0.5),
            (-1.8, 1.0, 0.33), (-1.94, 1.0, 0.29)),
        c6=(ROOT[6], (1.52, -0.62, 1.42), (1.66, -0.74, 0.98), (1.8, -0.76, 0.86), (1.84, -0.76, 0.58), (1.7, -0.76, 0.36), (1.62, -0.76, 0.3),
            (1.65, -0.76, 0.27), (1.74, -0.76, 0.25)),
        c7=(ROOT[7], (0.95, 0.75, 1.9), (1.3, 0.85, 1.4), (1.6, 0.85, 1.5), (1.86, 0.85, 1.22), (1.9, 0.85, 0.86), (1.72, 0.85, 0.52),
            (1.6, 0.85, 0.31), (1.74, 0.85, 0.27)))
    down = dict(at=(0.0, 0.0, 0.42), roll=9.0, nod=4.0, twist=26.0, lids=((0.5, 0.0), (0.44, -20.0)), look=(0.5, -0.6), wide=0.8, horn=0.2,
                cords=flat)
    # Before that the plugs turn over in the air, or they would come down through the floor
    lifted = tuple((*c[:3], *((x, y, z + 0.3 * (n + 1) / 6) for n, (x, y, z) in enumerate(c[3:]))) if k > 3 else c for k, c in enumerate(flat))
    sinks = {**down, "at": (0.0, 0.0, 0.95), "roll": 0.0, "cords": tuple(tuple(tuple((a + b) / 2 for a, b in zip(u, w)) for u,
                                                                               w in zip(m, n)) if k < 4 else n
                                                                       for k, (m, n) in enumerate(zip(START["cords"], lifted)))}
    jolt = {**down, "at": (0.0, 0.0, 0.54), "roll": 5.0, "nod": 0.0, "lids": ((0.2, 0.0), (0.2, -10.0)), "out": 0.3}
    dead = {**down, "roll": 10.0, "nod": 6.0, "lids": ((0.34, 0.0), (0.52, -30.0)), "out": 1.0, "wide": 0.4, "look": (0.3, -0.5)}
    order = (1, 9, 4, 6, 11, 2, 7, 0, 10, 5, 8, 3)
    drops = [0.0] * 12
    for n, k in enumerate(order):
        t = i - 0.6 - n * 0.8  # each falls within a frame, swings back a little and hangs
        drops[k] = 0.0 if t <= 0 else min(t, 1.0) * 1.0 if t < 1 else 1.0 - 0.16 * math.exp(-(t - 1) * 0.9) * abs(math.sin((t - 1) * 2.4))
    ring = 0.0 if i in (0, 15) else (-1) ** i * (1.0 if i < 8 else 0.55 if i < 11 else 0.2)
    return play(i, START, [(0, {}), (2, alarm), (3, alarm), (5.6, limp), (7.8, sinks), (9, down), (10, jolt), (11, {**down, "out": 0.5}),
                           (13, {**dead, "out": 0.9}), (15, dead)],
                drops=tuple(drops), bells=ring, peep=(0.7 * math.sin(i * 1.7) * (i > 0) + 0.2 * (i == 0), -0.2))


STUFFS = {
    "walnut": stuff((214, 142, 84), (70, 32, 14), 1.0, 0.5),
    "walnut2": stuff((236, 172, 104), (78, 40, 16), 1.0, 0.42),
    "panel": stuff((40, 62, 84), (12, 18, 34), 1.0, 0.4),
    "shutter": stuff((255, 200, 82), (104, 56, 6), 1.0, 0.24),
    "shutter2": stuff((232, 160, 62), (88, 46, 8), 1.0, 0.3),
    "white": stuff((255, 248, 226), (78, 60, 52), 0.5, 0.0, 0.8, True),
    "glow2": stuff((160, 240, 176), (10, 70, 64), 1.0, 0.0, 0.8, True),
    "dark": stuff((38, 32, 48), (16, 12, 20), 1.0, 0.0, 0.6),
    "pupil": stuff((34, 24, 40), (14, 10, 18), 1.0, 0.0, 0.7),
    "shine": stuff((255, 255, 250), (120, 110, 110), 0.3, 0.0, 0.0, True),
    "cord": stuff((72, 168, 214), (8, 36, 66), 1.0, 0.36),
    "thread2": stuff((168, 224, 236), (8, 36, 66), 1.0, 0.3, 0.0),
    "grip": stuff((222, 58, 60), (84, 8, 20), 1.0, 0.3),
    "plug": stuff((255, 206, 84), (104, 56, 6), 1.0, 0.24),
    "horn": stuff((255, 198, 80), (100, 52, 6), 1.0, 0.3),
    "spark": stuff((255, 214, 70), (150, 70, 4), 1.0, 0.0, 0.9, True),
}
FOES = {
    "kraken": dict(make=functools.partial(kraken, cabinet, braid, plug), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(64, 8, 14),
                   stuffs=STUFFS, **VIEW),
}


# ---------------------------------------------------------------------------------------------------------------------
# The cable tank: what lay in it under water, coil on coil, has got up. The coils are its head and the open ends its arms
# ---------------------------------------------------------------------------------------------------------------------
RIM, TANK = 1.0, 1.1  # how high the tank is, and its radius
WET = dict(sag=0.0, swell=0.0, slop=0.0, pool=0.0)  # how far the coils have sunk together, breath, how the water stands, and what has run out
TURNS, WINDS = 8.6, 330
OUTLINE = ((0.0, 0.14, 0.3, 0.45, 0.6, 0.74, 0.87, 1.0), (0.78, 0.8, 0.88, 0.9, 0.8, 0.6, 0.34,
                                                          0.08))  # how far out the coils lie, from the lowest up


def coils(p):
    """The way of the cable from the tank to its end on top, and how thick it is. The tank stands, the upper coils go with the head."""
    t = np.linspace(0, 1, WINDS)
    s = p["sag"]
    thick = 0.195 - 0.085 * t ** 1.6
    z = RIM - 0.06 + np.concatenate([[0], np.cumsum(1.8 * (thick[1:] + thick[:-1]) / 2 * np.diff(t) * TURNS)])
    a = t * TURNS * TAU + 0.6
    r = np.interp(t, *OUTLINE) * (1 + 0.035 * p["swell"] * np.sin(math.pi * np.clip(t * 1.2, 0, 1)))
    r = r + s * (0.1 + 0.26 * t + 0.07 * np.sin(2.3 * a / TAU * 2 + 1))
    z = RIM - 0.06 + (z - RIM + 0.06) * (1 - 0.55 * s) + 0.06 * s * np.sin(a * 0.5 + 2)
    q = np.stack([r * np.cos(a) + 0.24 * s * t, r * np.sin(a) - 0.1 * s * t, z], 1)
    # The end stands up like the point of a nightcap and nods a little
    lean = np.clip((t - 0.93) / 0.07, 0, 1)
    q += np.stack([0.34 * lean, 0 * t, 0.42 * lean * (1 - 0.6 * s)], 1)
    m = head(p) @ np.linalg.inv(head(REST))
    w = np.clip((z - RIM) / 0.9, 0, 1)
    w = (w * w * (3 - 2 * w))[:, None]
    return q + (apply(m, q) - q) * w, thick


def tank(f, p):
    """Riveted iron, red with lead, and the water that keeps the cable from drying out."""
    f.lathe("tank", [(0.1, 0.02), (TANK, 0.02), (TANK, RIM)], 56, crease=30)
    for z in (0.09, 0.52, RIM - 0.05):
        f.lathe("tank2", [(TANK - 0.01, z - 0.075), (TANK + 0.045, z - 0.07), (TANK + 0.045, z + 0.07), (TANK - 0.01, z + 0.075)], 56, crease=30)
    f.lathe("steel", [(TANK - 0.08, RIM - 0.04), (TANK - 0.08, RIM + 0.05), (TANK + 0.09, RIM + 0.05), (TANK + 0.09, RIM), (TANK, RIM)], 56,
            crease=30)
    for i in range(30):
        a = i / 30 * TAU
        for z in (0.09, 0.52):
            f.rivets("rivet", [((TANK + 0.045) * math.cos(a), (TANK + 0.045) * math.sin(a), z)], 0.032, (math.cos(a), math.sin(a), 0))
    for i in range(10):
        a = (i + 0.5) / 10 * TAU
        with f.frame(turn("z", math.degrees(a)), move(TANK + 0.02, 0, 0)):
            f.block("tank2", (0.05, 0.11, RIM - 0.1), (0, 0, RIM / 2), bevel=0.012)
    # A cock to let it off, and the glass that shows how much there is
    with f.frame(turn("z", -58), move(TANK, 0, 0.24), turn("y", 90)):
        f.lathe("brass", [(0.03, 0.0), (0.1, 0.0), (0.1, 0.05), (0.06, 0.07), (0.06, 0.26), (0.03, 0.27)], 16, crease=40)
        f.rod("brass", (-0.2, 0, 0.17), (0.18, 0, 0.17), 0.045, segs=12)
        with f.frame(move(-0.22, 0, 0.17), turn("y", -90)):
            f.ring("lake", 0.1, 0.026, segs=22, thin=8)
            f.rod("lake", (-0.1, 0, 0), (0.1, 0, 0), 0.018, segs=8)
    s = p["slop"]
    with f.frame(move(0, 0, RIM - 0.1), turn("y", 3.0 * s)):
        f.lathe("water", [(TANK - 0.09, 0.0), (0.05, 0.02)], 40)


def heap(f, p):
    """The head: the coils with two port lights for eyes, and the bell mouth between them that a cable is paid out through."""
    with f.frame(np.linalg.inv(head(p))):
        tank(f, p)
        way, thick = coils(p)
        f.tube("cable", way, thick, 14, up=(0, 0, 1))
        # Brass tape laid round it, as on the arms
        n, turns = 1500, 66
        s = np.linspace(0.004, 0.99, n) * (WINDS - 1)
        get = lambda q: np.stack([np.interp(s, np.arange(WINDS), q[:, k]) for k in range(q.shape[1])], 1)
        fr = np.array(frames(way, (0, 0, 1)))
        c, x, y, r = get(way), get(fr[:, :3, 0]), get(fr[:, :3, 1]), np.interp(s, np.arange(WINDS), thick) + 0.012
        b = np.linspace(0, turns * TAU, n)
        rows = [c + r[:, None] * (np.cos(b + d)[:, None] * x + np.sin(b + d)[:, None] * y) for d in np.linspace(-0.9, 0.9, 5)]
        f.add("tape", np.vstack(rows), [q for m in range(4) for i in range(m * n, m * n + n - 1) for q in ((i, i + 1, i + n),
                (i + 1, i + n + 1, i + n))], True,
              None, (np.tile(s * 0.05, 5), np.repeat(np.linspace(-0.1, 0.1, 5), n), 1.0))
        pool(f, p)
    # When the coils sink the eyes stay on top of them, or the arms would lie over the face
    s = max(p["sag"], 0.0)
    high, out = 0.46 + 0.14 * s, 0.98 + 0.06 * s
    for k, a in ((0, -31), (1, 31)):
        with f.frame(move(0, 0, high - 0.16 * s * k), turn("z", a * (1 + 0.16 * s)), move(0, -out, 0), turn("x", 10 - 24 * s),
                     turn("y", (2 * k - 1) * 9 * s)):
            with f.frame(turn("x", 90)):
                f.lathe("gilt", [(0.3, -0.34), (0.4, -0.3), (0.44, 0.0), (0.42, 0.04)], 30, crease=40)
            with f.frame(scale(1.08), move(-EYES[k][0], 0.5, -EYES[k][1])):
                eye(f, p, k)
    with f.frame(move(0, -out - 0.02 + p["horn"], 0.46 - 0.5 - 0.3 * s), turn("x", 90 + 22)):
        f.lathe("horn", [(0.1, -0.12), (0.1, 0.0), (0.12, 0.12), (0.2, 0.22), (0.235, 0.235), (0.22, 0.26), (0.13, 0.17), (0.04, 0.05)], 28,
                crease=170)
        f.lathe("dark", [(0.13, 0.15), (0.01, 0.12)], 20)


def pool(f, p):
    """The water over the rim and on the floor."""
    q = p["pool"]
    wavy = lambda c: c * np.stack([*[1 + 0.06 * np.sin(5 * np.arctan2(c[:, 1], c[:, 0]) + 1) + 0.03 * np.sin(9 * np.arctan2(c[:, 1], c[:, 0]))] * 2,
                                   np.ones(len(c))], 1)
    lit = move(0, 0, 60)
    for mat, more, h in (("foam", 0.07, 0.012), ("water", 0.0, 0.022), ("water2", -0.5, 0.03)):
        m = move(0.0, -0.75, 0) @ scale(max((1.95 * q + more) if q > 0 else 0, NONE), max((0.92 * q + more * 0.6) if q > 0 else 0, NONE), 1)
        with f.passing(m, lit=lit @ m), f.shaped(wavy):
            f.lathe(mat, [(1.0, 0.0), (0.985, h), (0.03, h)], 56, crease=30)
    # Three tongues that fall over the edge while it runs
    flow = max(min(q * 5, 1.0) - max((q - 0.55) / 0.45, 0.0), 0.0)
    for i, a in enumerate((-128, -84, -44)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        way = curve([(c * (TANK - 0.1), s * (TANK - 0.1), RIM + 0.04), (c * (TANK + 0.12), s * (TANK + 0.12), RIM + 0.05),
                     (c * (TANK + 0.26), s * (TANK + 0.26), RIM * 0.55),
                     (c * (TANK + 0.32), s * (TANK + 0.32), 0.03)], 14)
        with f.passing(np.eye(4), lit=lit):
            for mat, wide, lift in (("water", 0.42, 0.0), ("foam", 0.1, 0.035)):
                f.ribbon(mat, way, max(wide * flow, NONE) * np.array([0.7, 1.0, 0.9, 1.2]), max(0.06 * flow, NONE), side=(-s, c, 0), lift=lift * flow)
        for j in range(3):
            b = math.radians(a - 16 + 16 * j)
            with f.passing(move((TANK + 0.36) * math.cos(b), (TANK + 0.36) * math.sin(b), 0.05) @ scale(max((0.11 + 0.03 * (j % 2)) * flow, NONE)),
                           lit=lit):
                f.ball("foam", (0, 0, 0), 1.0, 12)


ARMOUR = [0.215, 0.205, 0.185, 0.165, 0.145, 0.13]


def armoured(f, way):
    braid(f, way, ARMOUR, 13, 0.9, ("cable", "tape"))


def core(f, way):
    """An end of the cable, cut open: tape, gutta-percha, and the seven copper wires, spread like a claw."""
    m = way.at(way.long)
    with f.passing(m, scale(0.98)):
        f.lathe("gilt", [(0.02, -0.08), (0.14, -0.08), (0.165, -0.05), (0.165, 0.06), (0.14, 0.09), (0.02, 0.09)], 18, crease=40)
        f.lathe("percha", [(0.02, 0.08), (0.115, 0.08), (0.115, 0.3), (0.095, 0.33), (0.02, 0.33)], 16, crease=50)
        f.rod("copper", (0, 0, 0.3), (0, 0, 0.8), 0.036, 0.022, segs=8)
        for i in range(6):
            a = i / 6 * TAU
            c, s = math.cos(a), math.sin(a)
            f.tube("copper", curve([(0.045 * c, 0.045 * s, 0.3), (0.06 * c, 0.06 * s, 0.42), (0.17 * c, 0.17 * s, 0.58), (0.2 * c, 0.2 * s, 0.74)],
                                   9),
                   [0.036, 0.034, 0.022], 8)


def tank_clip(base, i, poses=None, **fixed):
    """A clip of the board as the tank does it: it has no shutters and no bells, but water."""
    last = 23 if base is idle else {id(hit): 7, id(strike): 13, id(fall): 15}[id(base)]
    out = {**START, **WET, **base(i)}
    if poses:
        out.update(play(i, {**START, **WET}, poses))
    return {**out, **fixed} if i not in (0, last) or base in (idle, fall) else {**START, **WET}


def tank_idle(i):
    """The arms go round as with the board, and the coils breathe."""
    w = i / 24 * TAU
    return {**tank_clip(idle, i), "swell": math.sin(w), "slop": math.sin(w)}


def tank_hit(i):
    return tank_clip(hit, i, [(0, {}), (1, dict(sag=0.3, slop=2.0, swell=-1.0)), (2, dict(sag=0.2, slop=1.0)), (3, dict(sag=-0.08, slop=-2.0)),
                              (5, dict(sag=0.05, slop=1.0)),
                              (7, {})])


def tank_strike(i):
    return tank_clip(strike, i, [(0, {}), (2, dict(sag=0.1, swell=1.0)), (5, dict(sag=0.2, swell=2.0, slop=-1.5)), (6, dict(sag=0.0, swell=0.0)),
                                 (7, dict(sag=-0.12, swell=-1.5, slop=2.5)), (9, dict(sag=-0.08, slop=1.0)), (11, dict(sag=0.03, slop=-1.0)),
                                 (13, {})])


def tank_fall(i):
    """The current leaves it: the arms go limp, the coils sink together, one on the other, and press the water over the edge."""
    if i == 0:
        return {**START, **WET}
    out = tank_clip(fall, i, [(0, {}), (2, dict(sag=-0.16, swell=1.5, slop=-1.0)), (3, dict(sag=-0.14, swell=1.0, slop=1.5)), (5.6, dict(sag=0.2)),
                              (7.8, dict(sag=0.62, pool=0.1)), (9, dict(sag=1.05, pool=0.34, slop=2.0)), (10, dict(sag=0.9, pool=0.55, slop=-1.0)),
                              (11, dict(sag=1.0, pool=0.72)), (15, dict(sag=1.0, pool=1.0))])
    x, y, z = out["at"]
    lids = play(i, START, [(0, {}), (9, dict(lids=((0.4, -6.0), (0.34, -14.0)))), (10, dict(lids=((0.2, -4.0), (0.2, -10.0)))),
                           (12, dict(lids=((0.5, -8.0), (0.6, -18.0)))), (15, dict(lids=((0.68, -8.0), (0.8, -18.0))))])["lids"]
    return {**out, "at": (x, y, 1.8 + (z - 1.8) * 0.3), "lids": lids if i > 8 else out["lids"]}


STUFFS_CABLE = {
    **{k: STUFFS[k] for k in ("white", "dark", "pupil", "shine", "horn", "spark")},
    "gilt": stuff((255, 204, 84), (104, 56, 6), 1.0, 0.3),
    "shutter": stuff((226, 96, 60), (84, 20, 12), 1.0, 0.26),
    "shutter2": stuff((196, 72, 48), (76, 16, 10), 1.0, 0.3),
    "glow2": stuff((250, 226, 110), (110, 70, 6), 1.0, 0.0, 0.8, True),
    "cable": stuff((92, 98, 142), (18, 18, 38), 1.0, 0.36),
    "tape": stuff((250, 200, 96), (96, 54, 10), 1.0, 0.16, 0.0),
    "percha": stuff((58, 50, 66), (16, 12, 22), 1.0, 0.4),
    "copper": stuff((255, 146, 84), (104, 34, 10), 1.0, 0.2, 0.8),
    "tank": stuff((200, 78, 54), (72, 16, 12), 1.0, 0.42),
    "tank2": stuff((226, 108, 70), (80, 22, 14), 1.0, 0.36),
    "rivet": stuff((250, 190, 150), (90, 36, 20), 0.9, 0.1, 0.7),
    "water": stuff((92, 190, 206), (10, 62, 78), 1.0, 0.14, 0.8),
    "water2": stuff((160, 226, 232), (18, 78, 92), 0.9, 0.06, 0.7),
    "foam": stuff((250, 253, 250), (70, 100, 112), 0.4, 0.1, 0.8),
}
FOES["kraken_cable"] = dict(make=functools.partial(kraken, heap, armoured, core, **WET),
                            clips=dict(idle=tank_idle, hit=tank_hit, strike=tank_strike, fall=tank_fall),
                            room=(64, 8, 14), stuffs=STUFFS_CABLE, **VIEW)
