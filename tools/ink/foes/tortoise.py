"""The vault door, awake: a tortoise. Its shell is riveted plate over the gold of the bank. The round door is its face: two combination dials for
eyes, the spoked wheel for a nose, the pull for a mouth and the bolts all round for a ruff. The crane hinge that carries the door is its neck, and
tortoises carry their neck folded, so it is a slide that runs out. The key that winds the time lock sticks in at the back and is the tail.

The hinge is on the near side. When the door swings open its edge goes toward the hero and its face toward the viewer.

Plates and door are parts to be exchanged: `tortoise(SCUTE, FACE, **pose)`. `SCUTE(f, outline, kind)` builds one plate, given its outline on the shell
in the two numbers that `shell` turns into a place; `FACE(f, p)` builds what is on the door, x to the right as seen, y up and z out of it.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, about, aim, apply, curve, frames, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play

NONE = 1e-4
VIEW = dict(yaw=31, raised=8)
SHEET = facing(**VIEW)
FRONT = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet that faces forward: x to the right as seen, y up, z out

RIM = 0.66  # how high the edge of the shell is
WAY = v(-1.0, 0, 1.36)  # the middle of the doorway
HOLE = 0.96  # its radius
DOOR = 0.95  # that of the door
BOLTS = 12
ROOT, PIN = v(-0.94, -1.26, 1.36), v(-1.22, -1.06, 1.36)  # where the hinge sits on the frame, and its pin when the door is shut

REST = dict(
    body=(0.0, 0.0, 0.0),  # how far ahead and up from where it stands, and how far its front is lifted
    neck=(-0.62, -0.12, -0.06),  # where the pin of the door is, from where it is when shut: ahead, toward the far side, up
    open=26.0,  # how far the door is swung, 0 shut, 90 with its face to the near side
    nod=0.0, tilt=0.0,  # its face up, and turned clockwise
    bolts=(0.17,) * BOLTS,  # how far each stands out, from the right as seen and on over the top
    dials=(0.0, 0.0), look=(0.0, 0.0), lids=(0.36, 0.36),  # near eye first
    wheel=0.0,
    mouth=-1.0,  # 1 smiles
    feet=((0.0, 0.0, 0.0),) * 4,  # near front, near hind, far front, far hind: where they are from where they stand
    tuck=0.0,  # 1: the legs are in
    tail=0.0,
    off=(0.0, 0.0, 0.0),  # how far the door has come off its pin
    loose=0.0,  # 1: the hinge has let go of it and folds back
    spill=0.0,  # how far the coins have run out, 0 to 1
    burst=(0.0, 0.0, 0.0, 0.0, 90.0),  # sparks: where, how large, and which way on the sheet
    dust=((0.0, 0.0, 0.0, 0.5, 0.0),) * 3,
)


# ---------------------------------------------------------------------------------------------------------------------
# The shell
# ---------------------------------------------------------------------------------------------------------------------
LONG, WIDE, HIGH, MID = 1.56, 1.26, 2.26, 0.34
BROW = -0.5  # ahead of this the dome draws in to the frame of the door


def shell(s, t, h=0.0):
    """A place on the shell: `s` from -1 at the doorway to 1 behind, `t` from -1 at the near edge over the top to 1, and `h` above it."""
    s, t, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float), np.asarray(h, float))

    def at(s, t):
        q = np.clip((BROW - s) / (1 + BROW), 0, 1)
        k = np.maximum(s, BROW)
        n = np.where(k > 0, 2.0, 2.5)
        w = np.maximum(1 - np.abs(k) ** n, 0) ** (1 / n)
        a = np.radians(90 * t)
        out = 0.13 * np.clip((np.abs(t) - 0.72) / 0.28, 0, 1.05) ** 1.6  # the edge flares, like a skirt
        dome = np.stack([MID + LONG * k * (1 + 0.5 * out), (WIDE * w + out) * np.sin(a), RIM + HIGH * w * np.maximum(np.cos(a), 0) ** 0.92], -1)
        b = np.radians(118 * t)
        ring = np.stack([np.full_like(a, WAY[0] + 0.02), 1.12 * np.sin(b), WAY[2] + 1.12 * np.cos(b)], -1)
        g = (q ** 1.7)[..., None]
        out = dome + (ring - dome) * g
        out[..., 0] = dome[..., 0] + (ring[..., 0] - dome[..., 0]) * q
        return out

    p, e = at(s, t), 1e-3
    n = np.cross(at(s + e, t) - at(s - e, t), at(s, t + e) - at(s, t - e))
    n /= np.maximum(np.linalg.norm(n, axis=-1), 1e-12)[..., None]
    n *= np.sign((n * (p - v(MID, 0, 0.9))).sum(-1))[..., None]
    return p + n * h[..., None], n


SIZE = v(1.45, 2.5)  # about how long a step of 1 in `s` and in `t` is


def turned_left(outline):
    p = np.array(outline, float) * SIZE
    return p[::-1] if (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() < 0 else p


def room_in(outline):
    """How far it is from the middle of a plate to its nearest side."""
    p = turned_left(outline)
    e = np.roll(p, -1, 0) - p
    c = p.mean(0) - p
    return float(np.min(np.abs(e[:, 0] * c[:, 1] - e[:, 1] * c[:, 0]) / np.maximum(np.linalg.norm(e, axis=1), 1e-9)))


def ring_in(outline, gap, step=0.08):
    """The outline moved inward by `gap`, with as many points on every side however far in it lies."""
    p = turned_left(outline)
    e = np.roll(p, -1, 0) - p
    far = np.linalg.norm(e, axis=1)
    e /= np.maximum(far, 1e-9)[:, None]
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    b = np.roll(n, 1, 0)
    q = p + (n + b) / np.maximum(1 + (n * b).sum(1), 0.5)[:, None] * gap
    out = []
    for k, (a, c) in enumerate(zip(q, np.roll(q, -1, 0))):
        m = max(2, round(far[k] / step))
        out += [a + (c - a) * i / m for i in range(m)]
    return np.array(out) / SIZE


def layered(f, mat, outline, layers):
    """A solid on the shell: `layers` are (how far drawn in, how high), from the outside to the middle. The last is closed."""
    flat = [ring_in(outline, gap) for gap, _ in layers]
    flat.append(flat[-1].mean(0)[None])
    pts = np.vstack([shell(q[:, 0], q[:, 1], h)[0] for q, h in zip(flat, [h for _, h in layers] + [layers[-1][1]])])
    k, n = len(flat[0]), len(layers)
    tri = []
    for i in range(n - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            tri += [(a, b, a + k), (b, b + k, a + k)]
    tri += [((n - 1) * k + j, (n - 1) * k + (j + 1) % k, n * k) for j in range(k)]
    # The pen goes over the back from one side to the other, as the plate was rolled
    q = np.vstack(flat) * SIZE
    return f.add(mat, pts, tri, True, flow=(q[:, 0], q[:, 1], 1.0))


def plated(f, outline, kind):
    """A rolled plate, riveted all round, with a raised middle in two steps, as a tortoise grows them."""
    r = room_in(outline)
    layered(f, "plate" if kind != "edge" else "plate2", outline, [(0.014, 0.0), (0.022, 0.05), (0.05, 0.058)])
    q = ring_in(outline, 0.072, 0.03)
    n = max(4, round(len(q) * 0.105))
    for a in q[np.round(np.linspace(0, len(q), n, endpoint=False)).astype(int)]:
        at, up = shell(*a, 0.054)
        with f.frame(aim(at, up)):
            f.lathe("rivet", [(0.042, 0), (0.034, 0.026), (0.004, 0.038)], 8, crease=80)
    if kind != "edge":
        layered(f, "scute", outline, [(0.13 + 0.12 * r, 0.05), (0.145 + 0.12 * r, 0.12), (0.17 + 0.2 * r, 0.135)])
        layered(f, "scute2", outline, [(0.17 + 0.3 * r, 0.125), (0.18 + 0.32 * r, 0.18), (0.2 + 0.4 * r, 0.19)])


ROWS = [-1.0, -0.52, -0.04, 0.44, 0.92]
MIDS = [(a + b) / 2 for a, b in zip(ROWS, ROWS[1:])]
NARROW, BROAD, FLANK = 0.15, 0.27, 0.77


def scutes():
    """The plates of a tortoise: some along the back, one more on either flank, and the small ones along the edge."""
    out = []
    for a, m, b in zip(ROWS, MIDS, ROWS[1:]):
        out.append(([(a, -NARROW), (m, -BROAD), (b, -NARROW), (b, NARROW), (m, BROAD), (a, NARROW)], "back"))
    for s in (-1, 1):
        n = len(MIDS)
        for i in range(n + 1):
            a, b = MIDS[i - 1] if i else ROWS[0], MIDS[i] if i < n else ROWS[-1]
            top = [(a, BROAD if i else NARROW), *([(ROWS[i], NARROW)] if 0 < i < n else []), (b, BROAD if i < n else NARROW)]
            out.append(([(x, s * y) for x, y in (*top, (b, FLANK), (a, FLANK))], "flank" if 0 < i < n else "edge"))
        cuts = np.linspace(ROWS[0], ROWS[-1], 8)
        for a, b in zip(cuts, cuts[1:]):
            out.append(([(a, s * FLANK), (b, s * FLANK), (b, s * 0.99), (a, s * 0.99)], "edge"))
    return out


def dome(f, scute):
    s, t = np.linspace(-1, 0.999, 40), np.linspace(-1, 1, 41)
    g, _ = shell(*np.meshgrid(s, t, indexing="ij"), -0.006)
    n, m = len(s), len(t)
    tri = [q for i in range(n - 1) for j in range(m - 1) for a in (i * m + j,) for q in ((a, a + 1, a + m), (a + 1, a + m + 1, a + m))]
    f.add("seam", g.reshape(-1, 3), tri, True)
    for outline, kind in scutes():
        scute(f, outline, kind)
    # The bead along the edge, and the plate below
    k = np.linspace(-1, 0.999, 26)
    way = np.vstack([shell(k, -1.0)[0], shell(k[::-1], 1.0)[0]])
    way[:, 2] = RIM
    f.tube("brass", way, 0.055, 10)
    f.plate("belly", [(x * 0.985, y * 0.95) for x, y, _ in way[::2]], 0.16, RIM - 0.1)


def doorway(f):
    """The frame of the door with a keeper for every bolt, and the gold behind it."""
    with f.frame(move(*WAY) @ FRONT):
        f.lathe("steel", [(1.13, -0.12), (1.17, -0.06), (1.17, 0.12), (1.13, 0.17), (1.0, 0.18), (HOLE, 0.15), (HOLE, 0.02), (HOLE - 0.07, 0.0),
                          (HOLE - 0.07, -0.16)], 60, crease=30)
        f.lathe("maw", [(HOLE - 0.05, -0.02), (HOLE - 0.05, -0.75), (0.05, -0.76)], 40, crease=40)
        for i in range(BOLTS):
            a = (i + 0.5) / BOLTS * TAU
            with f.frame(turn("z", math.degrees(a)), move(1.07, 0, 0.22)):
                f.block("brass", (0.13, 0.22, 0.13), bevel=0.02)
        for i in range(24):
            a = i / 24 * TAU
            f.rivets("rivet", [(1.075 * math.cos(a), 1.075 * math.sin(a), 0.172)], 0.028)
        # Ingots, laid as masons lay bricks, and a drift of coin over them
        for row, n in enumerate((4, 3, 2)):
            for i in range(n):
                x = (i - (n - 1) / 2) * 0.4
                f.block("gold", (0.36, 0.2, 0.56), (x, -0.6 + row * 0.21, -0.36), bevel=0.03, taper=(1.0, 1.0))
        for i in range(9):
            a = i * 2.4
            with f.frame(move(0.62 * math.cos(a) * (0.4 + i / 14), -0.7 + 0.05 * (i % 3), 0.0 - 0.05 * (i % 2)), turn("x", -60 + 11 * (i % 4)),
                         turn("y", 14 * math.sin(a))):
                coin(f)


def coin(f):
    """About z, no larger than a crown piece can be and still be seen."""
    f.lathe("gold", [(0.03, -0.024), (0.155, -0.024), (0.167, 0.0), (0.155, 0.024), (0.12, 0.024), (0.114, 0.012), (0.03, 0.012)], 18, crease=50)


# ---------------------------------------------------------------------------------------------------------------------
# The door
# ---------------------------------------------------------------------------------------------------------------------
def dial(f, deg, look, lid, s):
    """A combination dial. The knob is the pupil, and half a cover of steel is the lid."""
    f.lathe("brass", [(0.285, -0.04), (0.285, 0.05), (0.265, 0.075), (0.225, 0.075), (0.215, 0.045)], 34, crease=50)
    f.lathe("enamel", [(0.225, 0.04), (0.02, 0.045)], 34)
    with f.turning("z", deg):
        for i in range(12):
            with f.frame(turn("z", i * 30)):
                f.plate("mark", [(0.165, -0.011), (0.212, -0.011), (0.212, 0.011), (0.165, 0.011)], 0.012, 0.05)
    with f.frame(move(look[0], look[1], 0)):
        f.lathe("iris", [(0.14, 0.045), (0.14, 0.062), (0.02, 0.064)], 26)
        f.lathe("pupil", [(0.09, 0.06), (0.09, 0.085), (0.075, 0.1), (0.02, 0.1)], 22)
        with f.frame(move(-0.032, 0.036, 0)):
            f.lathe("glint", [(0.028, 0.1), (0.028, 0.106), (0.004, 0.107)], 10)
    a = math.acos(1 - 2 * min(max(lid, 0.02), 0.985))
    with f.frame(turn("z", 90 + s * 13 * (1 - lid))):
        f.plate("lid", [(0.272 * math.cos(q), 0.272 * math.sin(q)) for q in np.linspace(-a, a, 19)], 0.05, 0.12)


def spoked(f, r=0.3):
    """The wheel that draws the bolts."""
    f.lathe("brass", [(0.13, 0.0), (0.13, 0.05), (0.09, 0.08), (0.075, 0.2), (0.1, 0.22), (0.1, 0.27), (0.06, 0.3), (0.01, 0.3)], 22, crease=40)
    for i in range(5):
        a = math.radians(90 + 72 * i)
        d = v(math.cos(a), math.sin(a), 0.0)
        f.rod("steel", d * 0.06 + v(0, 0, 0.17), d * (r - 0.03) + v(0, 0, 0.19), 0.026, 0.022, segs=10)
        f.ball("brass", d * r + v(0, 0, 0.19), 0.05, 12)


def banker(f, p):
    """What the door of the bank has on it."""
    for k, s in ((0, 1), (1, -1)):
        with f.frame(move(s * 0.355, 0.27, 0.15)):
            dial(f, p["dials"][k], p["look"], p["lids"][k], s)
    with f.frame(move(0, -0.14, 0.15)), f.turning("z", p["wheel"]):
        spoked(f)
    # The pull below it: an old mouth
    m = 0.075 * p["mouth"]
    way = curve([(-0.33, -0.54 + m, 0.14), (-0.31, -0.54 + m, 0.22), (-0.17, -0.545 - 0.4 * m, 0.25), (0.0, -0.545 - m, 0.255),
                 (0.17, -0.545 - 0.4 * m, 0.25),
                 (0.31, -0.54 + m, 0.22), (0.33, -0.54 + m, 0.14)], 26)
    f.tube("brass", way, [0.036, 0.042, 0.05, 0.042, 0.036], 12)
    for x in (-1, 1):
        with f.frame(move(x * 0.33, -0.54 + m, 0.12)):
            f.lathe("brass", [(0.075, 0.0), (0.075, 0.03), (0.05, 0.05), (0.02, 0.05)], 16)


def door(f, face, p):
    """In its own frame, the middle at the origin and the plane of the bolts at z = 0."""
    f.lathe("steel", [(0.05, -0.46), (0.68, -0.46), (0.7, -0.44), (0.7, -0.34), (0.77, -0.33), (0.77, -0.22), (0.84, -0.21), (0.84, -0.1)], 56,
            crease=30)
    f.lathe("steel", [(0.84, -0.12), (DOOR - 0.02, -0.12), (DOOR, -0.1), (DOOR, 0.09), (DOOR - 0.03, 0.12), (0.8, 0.125), (0.78, 0.1)], 60, crease=30)
    f.lathe("panel", [(0.8, 0.095), (0.5, 0.13), (0.05, 0.14)], 48, crease=80)
    f.lathe("brass", [(0.8, 0.09), (0.8, 0.135), (0.775, 0.15), (0.75, 0.135), (0.75, 0.09)], 52, crease=80)
    for i in range(BOLTS):
        a = (i + 0.5) / BOLTS * TAU
        with f.frame(turn("z", math.degrees(a))):
            out = DOOR + p["bolts"][i]
            f.rod("bolt", (out - 0.42, 0, 0), (out, 0, 0), 0.075, segs=14)
            with f.frame(aim((DOOR - 0.01, 0, 0), (1, 0, 0))):
                f.lathe("brass", [(0.09, -0.02), (0.115, -0.01), (0.115, 0.03), (0.08, 0.04)], 14, crease=50)
        b = i / BOLTS * TAU
        f.rivets("rivet", [(0.868 * math.cos(b), 0.868 * math.sin(b), 0.123)], 0.032)
    face(f, p)


def hinge(f, root, pin):
    """The neck: a post on the frame and one on the door, and two slides between them that run out."""
    d = pin - root
    n = max(np.linalg.norm(d[:2]), 0.05)
    way = v(d[0] / n, d[1] / n, 0)
    for at, mat, r in ((root, "iron", 0.1), (pin, "steel", 0.085)):
        with f.frame(move(at[0], at[1], at[2])):
            f.lathe(mat, [(0.02, -0.74), (r * 0.6, -0.74), (r, -0.7), (r, 0.7), (r * 0.6, 0.74), (0.02, 0.74)], 16)
            for z in (-0.76, 0.76):
                f.ball("brass", (0, 0, z), (0.1, 0.1, 0.09), 14)
    for z in (-0.42, 0.42):
        a, b = root + v(0, 0, z), pin + v(0, 0, z)
        for q, r in ((a, 0.165), (b, 0.15)):
            with f.frame(move(*q)):
                f.lathe("brass", [(0.06, -0.14), (r, -0.14), (r + 0.015, -0.1), (r + 0.015, 0.1), (r, 0.14), (0.06, 0.14)], 20, crease=50)
        f.rod("steel", a, b, 0.085, segs=14)
        # Two sleeves: one is fast, the other comes out half as far as the pin
        f.rod("iron", a, a + way * 0.27, 0.135, segs=16)
        c = a + way * max((n - 0.2) * 0.5, 0.0) + v(0, 0, (b - a)[2] * 0.5)
        f.rod("steel", c, c + way * 0.24, 0.11, segs=16)


# ---------------------------------------------------------------------------------------------------------------------
# Legs and tail
# ---------------------------------------------------------------------------------------------------------------------
HIPS = ((-0.62, -0.92), (1.12, -0.86), (-0.62, 0.92), (1.12, 0.86))
STAND = ((-0.82, -1.2), (1.32, -1.12), (-0.82, 1.2), (1.32, 1.12))


def leg(f, hip, foot, tuck):
    """A cast stump with rolls of iron skin, and claws of brass, as the feet of a strongbox have them."""
    k = 1 - 0.3 * tuck
    d = foot - hip
    way = curve([hip, hip + d * 0.5 + v(d[0] * 0.12, d[1] * 0.12, 0.04), foot + v(0, 0, 0.16)], 14)
    f.tube("hide", way, [0.34 * k, 0.31 * k, 0.27 * k, 0.25 * k], 20)
    fr = frames(way, up=(1, 0, 0))
    for i in (6, 10):
        with f.frame(fr[i]):
            r = (0.32 - 0.006 * i) * k
            f.lathe("hide", [(r - 0.05, -0.08), (r + 0.01, -0.045), (r + 0.02, 0.0), (r + 0.01, 0.045), (r - 0.05, 0.08)], 20)
    with f.frame(move(*foot), scale(k)):
        f.lathe("hide", [(0.05, 0.0), (0.3, 0.0), (0.335, 0.04), (0.32, 0.12), (0.25, 0.2), (0.05, 0.22)], 24, crease=60)
        for a in (118, 150, 182, 214, 246):
            c = v(math.cos(math.radians(a + 14)), math.sin(math.radians(a + 14)), 0)
            f.tube("claw", curve([c * 0.26 + v(0, 0, 0.13), c * 0.35 + v(0, 0, 0.12), c * 0.43 + v(0, 0, 0.02)], 7), [0.07, 0.062, 0.02], 10)


def key(f, wag):
    """The tail."""
    with f.frame(move(MID + LONG - 0.1, 0, 1.0), turn("z", 0.4 * wag), turn("y", -18 + wag), scale(1.4)), f.passing(np.eye(4),
                                                            lit=move(0, 0, 60)):  # out of the shade of the shell
        with f.frame(turn("y", 90)):
            f.lathe("steel", [(0.17, -0.02), (0.17, 0.05), (0.12, 0.09), (0.05, 0.09)], 20)
            f.lathe("brass", [(0.05, 0.02), (0.05, 0.3), (0.085, 0.31), (0.085, 0.36), (0.05, 0.38), (0.05, 0.42), (0.01, 0.42)], 14, crease=50)
        f.ball("brass", (0.44, 0, 0), 0.062, 14)
        with f.frame(move(0.55, 0, 0), turn("x", 90)):
            for a in (0, 90, -90):
                with f.frame(turn("z", a), move(0.115, 0, 0)):
                    f.ring("brass", 0.095, 0.034, segs=20, thin=8)


# ---------------------------------------------------------------------------------------------------------------------
# What runs out
# ---------------------------------------------------------------------------------------------------------------------
MOUNDS = (((-1.98, -0.08), (1.5, 0.84, 0.58)), ((-1.2, -0.12), (0.86, 0.9, 1.08)))  # middles and sizes: one on the floor, one in the doorway
COINS = 170
DAY = move(0, 0, 60)  # gold that has come out is lit as if nothing stood before the sun
ROLLERS = (((-3.2, -0.2), 0.35, 0.2), ((-2.35, -0.98), -0.4, 0.3), ((-1.25, -1.5), 0.35, 0.42), ((0.15, -1.95), 0.5, 0.5))  # ends, bends and starts


def height(x, y):
    """Of the heap when all of it is out."""
    out = np.zeros_like(np.asarray(x, float))
    for (a, b), (la, lb, h) in MOUNDS:
        out = np.maximum(out, h * np.maximum(1 - ((x - a) / la) ** 2 - ((y - b) / lb) ** 2, 0) ** 0.8)
    return out


@functools.lru_cache(maxsize=None)
def hoard(seed=5):
    """Where every coin ends and which way it lies, those at the bottom first; the same every time."""
    rng = np.random.default_rng(seed)
    out = []
    i = 0
    while len(out) < COINS:
        i += 1
        (a, b), (la, lb, _) = MOUNDS[0 if i % 7 < 4 else 1]
        # Half of them spread over the ground, half over the height, or the steep side toward the viewer would be bare
        q, w = (i * 0.618 + 0.13) % 1, i * 2.39996 + rng.uniform(-0.2, 0.2)
        r = math.sqrt(q) * 1.06 if i % 2 else math.sqrt(1 - (0.94 * q) ** 1.25)
        x, y = a + la * r * math.cos(w), b + lb * r * math.sin(w)
        if (x - a) * 0.515 + (y - b) * 0.857 > 0.32:
            continue  # nobody would see it behind the heap
        e = 0.05
        up = unit(v(-(height(x + e, y) - height(x - e, y)) / 2 / e, -(height(x, y + e) - height(x, y - e)) / 2 / e, 1.0))
        flat = height(x, y) < 0.02
        up = unit(v(0, 0, 1) if flat else up + rng.normal(0, 0.16, 3))
        out.append((v(x, y, float(height(x, y))) + up * 0.045, up, rng.uniform(0, 1, 5)))
    return sorted(out, key=lambda q: q[0][2] + 0.25 * q[2][0])


def coins(f, p):
    """They come over the sill, jump once and lie. Four roll away on their edge and go round and round before they lie down, as coins do."""
    t = p["spill"]
    x, z, _ = p["body"]
    sill = v(WAY[0] + x - 0.1, 0, max(WAY[2] + z - HOLE, 0.1))
    for k, ((a, b), size) in enumerate(MOUNDS):
        q = min(max((t - 0.08 + 0.05 * k) / (0.62 - 0.2 * k), 0.0), 1.0)
        q = q * q * (3 - 2 * q)
        at = v(sill[0], 0, 0) * (1 - q) + v(a, b, 0) * q

        def rough(c):
            w = np.arctan2(c[:, 1], c[:, 0])
            return c * np.stack([1 + 0.025 * np.sin(5 * w + k), 1 + 0.025 * np.sin(4 * w + 1), np.ones(len(w))], 1)

        m = move(*at) @ scale(*(max(d * (0.3 + 0.7 * q), NONE) if q > 0 else NONE for d in size))
        with f.passing(m, lit=DAY @ m), f.shaped(rough):
            h = np.linspace(0, 1, 9)
            f.lathe("gold2", [(math.sqrt(max(1 - q_ ** 1.25, 0)) * 0.97 + 0.015, q_ * 0.92) for q_ in h], 40, crease=170)
    for i, (end, up, u) in enumerate(hoard()):
        start = 0.05 + 0.68 * (i / COINS) ** 0.9
        q = min(max((t - start) / 0.2, 0.0), 1.0)
        fly, hop = min(q / 0.68, 1.0), max((q - 0.68) / 0.32, 0.0)
        top = sill + v(0.1, (u[0] - 0.5) * 0.9, 0.1 + 0.5 * u[1])
        first = end + (top - end) * v(0.16, 0.16, 0)
        if hop > 0:
            at = first + (end - first) * hop + v(0, 0, (0.08 + 0.14 * u[2]) * 4 * hop * (1 - hop))
        else:
            at = top + (first - top) * v(fly, fly, fly * fly) + v(0, 0, (0.4 + 0.7 * u[3]) * fly * (1 - fly))
        left = (1 - q) ** 1.5
        m = move(*at) @ turn("z", 300 * left * (u[4] - 0.5)) @ aim((0, 0, 0), up, up=(1, 0.2, 0)) @ turn("y", (420 + 300 * u[2]) * left) @ turn("z",
                                                            90 * u[3])
        m = m @ scale(1.0 if t > start else NONE)
        with f.passing(m, lit=DAY @ m):
            coin(f)
    for (ex, ey), side, start in ROLLERS:
        # Out in a bend, then round in place, lower and lower
        q = min(max((t - start) / 0.46, 0.0), 1.0)
        run, drop = min(q / 0.6, 1.0), max((q - 0.6) / 0.4, 0.0)
        run = 1 - (1 - run) ** 1.7
        a, b = v(sill[0] - 0.1, -0.4, 0), v(ex, ey, 0)
        d = b - a
        across = v(-d[1], d[0], 0) * side
        at = a + d * run + across * run * (1 - run)
        head = math.degrees(math.atan2(*(d + across * (1 - 2 * run))[[1, 0]]))
        lean = 90 * (1 - drop) ** 0.6
        m = move(at[0], at[1], 0.167 * math.sin(math.radians(lean)) + 0.024 + float(height(at[0], at[1])) * (1 - run) ** 0.5) @ turn("z",
                                                            head + 600 * drop) @ turn("x", lean)
        m = m @ turn("z", -np.linalg.norm(d) * run / 0.167 * 57.3) @ scale(1.1 if t > start else NONE)
        with f.passing(m, lit=DAY @ m):
            coin(f)


def sparks(f, p):
    x, y, z, size, to = p["burst"]
    with f.named("sparks"), f.frame(move(x, y, z), SHEET):
        for i in range(9):
            a = to + (i - 4) * 26 + 7 * (i % 2)
            with f.passing(turn("z", a), scale(max(size, NONE))):
                long = (0.55, 1.0, 0.7)[i % 3]
                f.plate(("fire", "glow", "ember")[i % 3], [(0.16, 0.05), (long, 0), (0.16, -0.05)], 0.02, 0.6)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def tortoise(scute, face, **pose):
    p = {**REST, **pose}
    f = Foe()
    x, z, up = p["body"]
    body = move(x, 0, z) @ about((0.3, 0, RIM), "y", up)
    with f.frame(body):
        dome(f, scute)
        doorway(f)
        key(f, p["tail"])
        pin = PIN + v(*p["neck"])
        hinge(f, ROOT, PIN + v(*p["neck"]) * (1 - p["loose"]) + v(-0.12, -0.2, -0.12) * p["loose"])
        # The door hangs on the pin; shut, its middle is before that of the doorway
        with f.frame(move(*p["off"]), move(*pin), turn("z", p["open"]), move(0, -PIN[1], 0), about((0, 0, 0), "y", p["nod"]), FRONT,
                     turn("z", -p["tilt"])):
            door(f, face, p)
            f.block("steel", (0.3, 0.2, 0.12), (DOOR + 0.0, 0.42, -0.06), bevel=0.02)
            f.block("steel", (0.3, 0.2, 0.12), (DOOR + 0.0, -0.42, -0.06), bevel=0.02)
    for (a, b), (c, d), off in zip(HIPS, STAND, p["feet"]):
        hip = apply(body, v(a, b, RIM + 0.06)[None])[0]
        leg(f, hip, v(c, d, 0) + v(*off), p["tuck"])
    coins(f, p)
    sparks(f, p)
    for k, (x, y, z, age, size) in enumerate(p["dust"]):
        wisp(f, SHEET, (x, y, z), size, age, seed=k + 4)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
OUT, IN = 0.17, 0.02  # how far a bolt stands out when it is shot, and when it is drawn
ALL = lambda q: (q,) * BOLTS


def around(i, deep=OUT - IN):
    """The bolts go in and out one after the other, once round in 24 frames."""
    out = []
    for k in range(BOLTS):
        d = (i / 2 + 1.5 - k) % BOLTS
        out.append(OUT - deep * math.sin(math.pi * d / 3) ** 2 if d < 3 else OUT)
    return tuple(out)


def idle(i):
    """The wheel turns and draws the bolts, one after another all the way round, while the head comes out a little on its slide and goes back. It
    blinks, once, as somebody who has seen many come and go."""
    w = i / 24 * TAU
    shut = play(i, dict(a=0.0, b=0.0), [(0, {}), (11, {}), (13, dict(a=1.0, b=0.8)), (14, dict(a=1.0, b=1.0)), (18, dict(a=0.0, b=0.0)), (24, {})])
    lid = REST["lids"][0]
    return dict(bolts=around(i), wheel=i / 24 * 72, look=(0.014 * math.sin(w), 0.006 * math.sin(w)),
                lids=(lid + (1 - lid) * shut["a"], lid + (1 - lid) * shut["b"]),
                neck=(REST["neck"][0] - 0.085 * math.sin(w), *REST["neck"][1:]), open=REST["open"] + 3.0 * math.sin(w), nod=1.6 * math.sin(w),
                tail=4 * math.sin(w))


START = {**REST, **idle(0)}
SHUT = dict(neck=(0.0, 0.0, 0.0), open=0.0, nod=0.0)


def puffs(i, *spec):
    """Dust: for every puff the frame it starts at, how many it lasts, where, and how large."""
    out = []
    for start, last, at, size in spec:
        age = (i - start) / last
        out.append((*at, age, size) if 0 < age < 1 else REST["dust"][0])
    return (*out, *REST["dust"][len(out):])


def hit(i):
    """The door slams, all bolts shoot at once, and the shell sits down on the floor. One eye opens a little; then it unlocks and comes out again."""
    under = ((0.2, 0.24, 0.0), (-0.18, 0.2, 0.0), (0.2, -0.24, 0.0), (-0.18, -0.2, 0.0))
    slam = dict(**SHUT, body=(0.12, -0.17, 0.0), bolts=ALL(0.2), lids=(1.0, 1.0), mouth=-1.5, tuck=1.0, feet=under, tail=-14.0, wheel=-30.0)
    deep = {**slam, "body": (0.14, -0.21, 0.0), "tail": 10.0}
    peek = {**deep, "body": (0.1, -0.19, 0.0), "lids": (1.0, 0.3), "look": (-0.05, 0.0), "wheel": 20.0, "bolts": ALL(0.16)}
    out = dict(neck=(-0.34, -0.06, 0.0), open=12.0, body=(0.02, -0.08, 0.0), bolts=ALL(IN), lids=(0.5, 0.42), tuck=0.3, wheel=40.0,
               feet=tuple((a * 0.3, b * 0.3, 0.0) for a, b, _ in under))
    over = dict(neck=(-0.68, -0.13, -0.04), open=30.0, body=(-0.02, 0.02, 0.0), bolts=tuple(q * 0.7 + 0.05 for q in START["bolts"]),
                lids=(0.26, 0.26), wheel=10.0)
    blow = {1: 1.15, 2: 0.85, 3: 0.3}.get(i, 0.0)
    return play(i, START, [(0, {}), (1, slam), (2, deep), (4, peek), (5, out), (6, over), (7, {})],
                burst=(-1.5, -0.55, 2.15, blow, 120.0) if blow else START["burst"],
                dust=puffs(i, (1.2, 5, (-0.3, -1.5, 0.3), 0.34), (1.3, 5, (1.4, -1.3, 0.3), 0.36)))


def strike(i):
    """It draws the door to and the bolts in, sits back, and throws the door open: the edge with its bolts lands on the hero."""
    lift = lambda dx, dz: ((dx, 0.0, dz), (0.0, 0.0, 0.0), (dx * 0.8, 0.0, 0.0), (0.0, 0.0, 0.0))
    draw_ = dict(neck=(-0.3, -0.05, 0.0), open=10.0, bolts=ALL(IN), lids=(0.5, 0.5), body=(0.1, -0.05, -1.0), wheel=-40.0, look=(-0.04, 0.0))
    back = dict(**SHUT, bolts=ALL(-0.02), lids=(0.62, 0.62), body=(0.24, -0.12, -4.0), wheel=-100.0, look=(-0.06, 0.0), mouth=-1.4, tail=12.0)
    more = {**back, "body": (0.29, -0.16, -6.0), "wheel": -120.0}
    go = {**back, "body": (0.02, 0.06, 5.0), "wheel": -60.0, "lids": (0.3, 0.3), "feet": lift(-0.2, 0.2), "mouth": -1.0, "neck": (-0.12, 0.0, 0.0),
          "open": 4.0, "tail": -10.0}
    swing = dict(neck=(-0.62, -0.1, 0.02), open=32.0, bolts=ALL(0.06), lids=(0.1, 0.1), body=(-0.36, 0.14, 9.0), wheel=40.0, look=(-0.05, 0.0),
                 feet=lift(-0.5, 0.22), mouth=-0.3,
                 tail=-18.0)
    slap = dict(neck=(-0.92, -0.14, 0.04), open=78.0, bolts=ALL(0.27), lids=(0.0, 0.0), body=(-0.46, 0.1, 8.0), wheel=110.0, look=(-0.05, 0.0),
                feet=lift(-0.44, 0.06), mouth=0.9,
                tilt=-3.0, tail=-8.0)
    past = {**slap, "neck": (-0.9, -0.16, 0.06), "open": 103.0, "body": (-0.46, 0.02, 1.5), "feet": lift(-0.44, 0.0), "tilt": -6.0,
            "lids": (0.1, 0.1), "tail": 12.0}
    swung = {**slap, "neck": (-0.86, -0.16, 0.0), "open": 90.0, "feet": lift(-0.44, 0.0), "body": (-0.4, 0.0, 0.0), "tilt": 3.0, "lids": (0.3, 0.3),
             "mouth": 0.5, "wheel": 100.0, "bolts": ALL(0.2)}
    home = dict(neck=(-0.66, -0.12, -0.04), open=48.0, bolts=ALL(0.1), body=(-0.2, 0.0, 0.0), feet=lift(-0.3, 0.12), wheel=50.0, lids=(0.4, 0.4),
                mouth=-0.4)
    near = dict(neck=(-0.56, -0.11, -0.06), open=18.0, body=(0.04, -0.03, 0.0), bolts=tuple(q * 0.8 + 0.02 for q in START["bolts"]), lids=(0.5, 0.5),
                mouth=-1.2)
    return play(i, START, [(0, {}), (1, draw_), (3, back), (4, more), (5, go), (6, swing), (7, slap), (8, past), (9, swung), (11, home), (12, near),
                           (13, {})],
                burst=(-4.3, -1.35, 2.62, 0.8, 72.0) if i == 7 else (-4.2, -1.6, 2.2, 0.5, 70.0) if i == 8 else START["burst"])


def fall(i):
    """The lock gives up: bolts and dials run wild, then all bolts drop back. The door swings open, the gold behind it comes out, lifts it off its
    pin and carries it away, and the shell sinks down empty."""
    rng = np.random.default_rng(3)
    wild = [tuple((OUT + 0.08 if q else IN) for q in rng.permutation([1, 0] * 6)) for _ in range(3)]
    jolt = dict(neck=(-0.3, -0.05, 0.0), open=8.0, body=(0.12, -0.04, -2.0), bolts=wild[0], lids=(0.0, 0.0), wheel=-60.0, dials=(40.0, -30.0),
                tail=-14.0, mouth=-1.3)
    run = dict(neck=(-0.2, -0.04, 0.0), open=4.0, body=(0.02, 0.0, 1.0), bolts=wild[1], lids=(0.0, 0.0), wheel=180.0, dials=(210.0, -160.0),
               tail=12.0, tilt=-4.0)
    more = {**run, "bolts": wild[2], "wheel": 420.0, "dials": (380.0, -330.0), "tail": -10.0, "tilt": 4.0}
    spent = dict(neck=(-0.24, -0.04, 0.0), open=7.0, bolts=ALL(-0.04), wheel=470.0, dials=(420.0, -375.0), lids=(0.12, 0.3), look=(0.0, -0.05),
                 mouth=-0.6)
    gives = {**spent, "neck": (-0.44, -0.08, 0.0), "open": 38.0, "body": (0.02, -0.02, 0.0), "lids": (0.0, 0.0), "look": (0.05, -0.06), "mouth": -1.3}
    splay = ((-0.06, -0.24, 0.0), (0.2, -0.22, 0.0), (-0.1, 0.2, 0.0), (0.2, 0.16, 0.0))
    lifted = {**gives, "neck": (-0.6, -0.12, 0.0), "open": 62.0, "off": (-0.3, 0.5, 0.2), "loose": 0.5, "body": (0.05, -0.1, 1.0), "nod": 8.0,
              "tilt": -8.0, "look": (0.05, 0.02),
              "feet": tuple((a / 2, b / 2, c) for a, b, c in splay)}
    ride = {**lifted, "off": (-0.4, 1.05, 0.04), "loose": 1.0, "open": 58.0, "nod": 16.0, "tilt": -15.0, "body": (0.06, -0.28, 0.0), "feet": splay,
            "tuck": 0.3}
    down = {**ride, "off": (-0.35, 1.3, -0.07), "nod": 30.0, "tilt": -24.0, "body": (0.04, -0.34, 0.0), "tuck": 0.5, "lids": (0.2, 0.1),
            "tail": -22.0}
    hop = {**down, "off": (-0.35, 1.3, -0.01), "nod": 26.0, "tilt": -20.0, "body": (0.04, -0.31, 0.5), "tail": -14.0}
    tired = {**down, "lids": (0.6, 0.45), "mouth": -1.0, "look": (0.03, 0.0), "tail": -24.0}
    end = {**tired, "lids": (1.0, 0.84), "tail": -26.0}
    spill = play(i, dict(t=0.0), [(0, {}), (5, {}), (6, dict(t=0.1)), (12, dict(t=0.82)), (15, dict(t=1.0))])["t"]
    return play(i, START, [(0, {}), (1, jolt), (2, run), (4, more), (5, spent), (6, gives), (7, lifted), (9, ride), (11, down), (12, hop),
                           (13, {**down, "lids": (0.36, 0.3)}),
                           (14, tired), (15, end)], spill=spill,
                burst=(-1.5, -0.7, 2.2, {1: 0.8, 2: 0.5}[i], 110.0) if i in (1, 2) else START["burst"],
                dust=puffs(i, (9.6, 5.2, (1.5, -1.3, 0.34), 0.44), (9.9, 5.0, (-0.2, -1.5, 0.3), 0.36)))


STUFFS = {
    "plate": stuff((150, 150, 166), (30, 30, 48), 1.0, 0.42),
    "plate2": stuff((122, 126, 150), (26, 26, 44), 1.0, 0.45),
    "scute": stuff((206, 142, 70), (78, 40, 12), 1.0, 0.42),
    "scute2": stuff((246, 196, 100), (92, 54, 16), 1.0, 0.32),
    "seam": stuff((58, 44, 48), (22, 14, 20), 1.0, 0.4),
    "rivet": stuff((216, 206, 190), (52, 42, 40), 0.9, 0.2, 0.7),
    "belly": stuff((104, 86, 80), (32, 24, 26), 1.0, 0.5),
    "hide": stuff((142, 150, 130), (32, 38, 36), 1.0, 0.42),
    "claw": stuff((255, 226, 150), (92, 56, 16), 1.0, 0.2),
    "panel": stuff((206, 218, 228), (34, 42, 60), 0.95, 0.4),
    "bolt": stuff((244, 192, 90), (92, 50, 10), 1.0, 0.36),
    "lid": stuff((150, 168, 190), (28, 34, 54), 1.0, 0.4),
    "enamel": stuff((255, 250, 232), (72, 60, 52), 0.5, 0.1),
    "mark": stuff((40, 34, 46), (18, 14, 20), 1.0, 0.0, 0.0),
    "iris": stuff((118, 196, 120), (20, 66, 40), 1.0, 0.0, 0.8, True),
    "pupil": stuff((36, 26, 40), (14, 10, 18), 1.0, 0.0, 0.8),
    "glint": stuff((255, 252, 240), (90, 80, 70), 0.4, 0.0, 0.0),
    "gold": stuff((255, 206, 76), (108, 60, 6), 1.0, 0.3),
    "gold2": stuff((224, 158, 44), (104, 56, 6), 1.0, 0.4),
}
FOES = {"tortoise": dict(make=functools.partial(tortoise, plated, banker), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
                         room=(98, 40, 26), stuffs=STUFFS, **VIEW)}
