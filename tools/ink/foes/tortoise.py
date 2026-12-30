"""The vault door, awake: a tortoise. Its shell is riveted plate over the gold of the bank. The round door is its face: two combination dials for
eyes, the spoked wheel for a nose, the pull for a mouth and the bolts all round for a ruff. The crane hinge that carries the door is its neck, and
tortoises carry their neck folded, so it is a slide that runs out. The key that winds the time lock sticks in at the back and is the tail.

The hinge is on the near side. When the door swings open its edge goes toward the hero and its face toward the viewer.

Plates and door are parts to be exchanged: `tortoise(SCUTE, FACE, **pose)`. `SCUTE(f, outline, kind)` builds one plate, given its outline on the shell
in the two numbers that `shell` turns into a place; `FACE(f, p)` builds what is on the door, x to the right as seen, y up and z out of it.
A variant that is no vault also gives its own `hull` for the shell, `gate` for the door, `limb` for a leg and `loot` for what runs out in the fall.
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


def layered(f, mat, outline, layers, on=shell):
    """A solid on the shell, or on what `on` makes of the two numbers: `layers` are (how far drawn in, how high), from the outside to the middle.
    The last is closed."""
    flat = [ring_in(outline, gap) for gap, _ in layers]
    flat.append(flat[-1].mean(0)[None])
    pts = np.vstack([on(q[:, 0], q[:, 1], h)[0] for q, h in zip(flat, [h for _, h in layers] + [layers[-1][1]])])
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


def plated(f, outline, kind, on=shell):
    """A rolled plate, riveted all round, with a raised middle in two steps, as a tortoise grows them."""
    r = room_in(outline)
    layered(f, "plate" if kind != "edge" else "plate2", outline, [(0.014, 0.0), (0.022, 0.05), (0.05, 0.058)], on)
    q = ring_in(outline, 0.072, 0.03)
    n = max(4, round(len(q) * 0.105))
    for a in q[np.round(np.linspace(0, len(q), n, endpoint=False)).astype(int)]:
        at, up = on(*a, 0.054)
        with f.frame(aim(at, up)):
            f.lathe("rivet", [(0.042, 0), (0.034, 0.026), (0.004, 0.038)], 8, crease=80)
    if kind != "edge":
        layered(f, "scute", outline, [(0.13 + 0.12 * r, 0.05), (0.145 + 0.12 * r, 0.12), (0.17 + 0.2 * r, 0.135)], on)
        layered(f, "scute2", outline, [(0.17 + 0.3 * r, 0.125), (0.18 + 0.32 * r, 0.18), (0.2 + 0.4 * r, 0.19)], on)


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


def coins(f, p, piece=coin):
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
            piece(f)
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
def vault(f, scute, p):
    """The shell of the bank with the frame of its door, and the key in its back."""
    dome(f, scute)
    doorway(f)
    key(f, p["tail"])


def tortoise(scute, face, hull=vault, gate=door, limb=leg, loot=coins, stance=(HIPS, STAND), high=0.0, **pose):
    """`high` is how much higher than the bank's it carries its shell, and `stance` where its hips and feet are."""
    p = {**REST, **pose}
    f = Foe()
    x, z, up = p["body"]
    body = move(x, 0, z + high) @ about((0.3, 0, RIM), "y", up)
    with f.frame(body):
        hull(f, scute, p)
        pin = PIN + v(*p["neck"])
        hinge(f, ROOT, PIN + v(*p["neck"]) * (1 - p["loose"]) + v(-0.12, -0.2, -0.12) * p["loose"])
        # The door hangs on the pin; shut, its middle is before that of the doorway
        with f.frame(move(*p["off"]), move(*pin), turn("z", p["open"]), move(0, -PIN[1], 0), about((0, 0, 0), "y", p["nod"]), FRONT,
                     turn("z", -p["tilt"])):
            gate(f, face, p)
            f.block("steel", (0.3, 0.2, 0.12), (DOOR + 0.0, 0.42, -0.06), bevel=0.02)
            f.block("steel", (0.3, 0.2, 0.12), (DOOR + 0.0, -0.42, -0.06), bevel=0.02)
    for (a, b), (c, d), off in zip(*stance, p["feet"]):
        hip = apply(body, v(a, b, RIM + 0.06)[None])[0]
        limb(f, hip, v(c, d, 0) + v(*off), p["tuck"])
    loot(f, p)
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


# ---------------------------------------------------------------------------------------------------------------------
# The cask washer: a cask that rolls on its cradle, scoured from inside by a chain and hot water
# ---------------------------------------------------------------------------------------------------------------------
LIFT = 0.28  # how much higher than the vault it stands
KEEL, HALF, BELLY, CHIME = 0.54, 1.56, 1.42, 1.14  # the middle of the cask, half its length, its radius there and at the ends
AXLE = aim((KEEL, 0, WAY[2]), (1, 0, 0))  # a frame whose z runs along the cask from the head to the back, with x up
STEP = 36.0  # a turn after which it looks as before: two staves and two links
CHAINS = (-0.7, 0.7)
SPRAY = dict(steam=((0.0, 0.0, 0.0, 0.0, 0.0),) * 4, roll=0.0, brow=0.0, drip=0.0)  # what the pose of a cask has besides that of the vault


def bulge(x):
    return BELLY - (BELLY - CHIME) * (x / HALF) ** 2


def link(f, mat, long, wide, bar, segs=8):
    """A link of a chain along z, flat in the plane of x and z."""
    a = np.linspace(0, TAU, 21)
    r = wide / 2 - bar
    x, z = np.cos(a) * r, np.sin(a) * r + np.sign(np.round(np.sin(a), 6)) * (long / 2 - bar - r)
    f.tube(mat, np.stack([x, 0 * a, z], 1), bar, segs, up=(0, 1, 0), caps=False)


def cask(f, scute, p):
    """The cask turns in its cradle. Stave and link move up into the place of the next, so a turn by `STEP` changes nothing."""
    roll = p.get("roll", 0.0)
    with f.frame(AXLE):
        f.lathe("seam", [(bulge(x) - 0.03, x) for x in np.linspace(-HALF + 0.06, HALF - 0.04, 14)], 48)
        f.lathe("maw", [(HOLE, -HALF + 0.04), (HOLE + 0.06, -0.6), (HOLE, -0.2), (0.05, -0.18)], 40, crease=40)
        for x, w in ((-1.42, 0.2), (-1.05, 0.12), (-0.34, 0.15), (0.34, 0.15), (1.05, 0.12), (1.42, 0.2)):
            a, b = x - w / 2, x + w / 2
            f.lathe("hoop", [(bulge(a) - 0.01, a), (bulge(a) + 0.045, a + 0.01), (bulge(b) + 0.045, b - 0.01), (bulge(b) - 0.01, b)], 60, crease=30)
        for k in range(10):
            with f.passing(turn("z", k * STEP + roll)):
                for mat, a in (("stave", 0.0), ("stave2", 18.0)):
                    side = [(bulge(x), x) for x in np.linspace(-HALF, HALF, 11)]
                    f.lathe(mat, [(HOLE + 0.01, -HALF), *side, (HOLE + 0.01, HALF)], 4, arc=(a + 0.5, a + 17.5))
                for x in CHAINS:
                    for n in (0, 1):
                        # Under the belly, where nobody sees it come and go, there is no chain: in the shade it would be a tangle
                        low = abs((k * STEP + roll + 18 * n + 5) % 360 - 180) < 50
                        with f.frame(turn("z", 18 * n + 5), scale(NONE if low else 1.0), aim((bulge(x) + 0.05, 0, x), (0, 1, 0), (0, 0, 1)),
                                     turn("z", 90 * n)):
                            link(f, "chain", 0.62, 0.32, 0.055)
    # The cradle: two rails, a saddle at either end, and the shaft with a sprocket for each chain
    for y in (-1.5, 1.5):
        f.beam("cradle", (-1.02, y, 0.42), (KEEL + HALF, y, 0.42), 0.2, 0.22, bevel=0.03)
    for x in (-0.86, KEEL + HALF - 0.14):
        with f.frame(move(x, 0, WAY[2]) @ FRONT):
            a = np.radians(np.linspace(212, 328, 21))
            low = [(-1.5, -0.84), (-1.5, -1.05), (-0.9, -1.3), (0.9, -1.3), (1.5, -1.05), (1.5, -0.84)]
            f.plate("cradle", [*[(1.2 * math.cos(q), 1.2 * math.sin(q)) for q in a[::-1]], *low], 0.18)
    f.rod("steel", (-1.0, -1.6, 0.74), (KEEL + HALF, -1.6, 0.74), 0.05, segs=12)
    for x in CHAINS:
        with f.frame(move(KEEL + x, -1.6, 0.74), turn("y", 90)), f.turning("z", 5 * roll):
            f.gear("hoop", 0.29, 0.15, teeth=10, spokes=0)
    # The hand wheel that starts it, behind
    with f.frame(move(KEEL + HALF + 0.1, -1.6, 0.74), turn("y", 90)), f.turning("z", 5 * roll):
        f.ring("wheel", 0.5, 0.065, segs=40, thin=10)
        for i in range(5):
            a = i * TAU / 5
            f.rod("wheel", (0, 0, 0), (0.48 * math.cos(a), 0.48 * math.sin(a), 0), 0.045, segs=10)
        f.lathe("hoop", [(0.13, -0.09), (0.13, 0.09), (0.06, 0.12), (0.02, 0.12)], 14)
    for x in (-0.84, KEEL, KEEL + HALF - 0.14):
        f.block("cradle", (0.2, 0.26, 0.42), (x, -1.58, 0.68), bevel=0.05)
    f.block("cradle", (0.3, 0.44, 0.22), (-0.94, -1.34, 0.5), bevel=0.03)
    # What is left of the water in it
    left = 1 - min(p["spill"] * 1.4, 1.0)
    f.block("water", (1.1, 1.5, 0.04), (-0.42, 0, WAY[2] - 0.62 - 0.3 * (1 - left)))
    brush(f, p["tail"])


def brush(f, wag):
    """The tail: what a cask is scrubbed with."""
    with f.frame(move(KEEL + HALF - 0.05, 0, 1.0), turn("z", 0.4 * wag), turn("y", -24 + wag)), f.passing(np.eye(4), lit=DAY):
        f.rod("stave2", (0, 0, 0), (1.06, 0, 0), 0.055, segs=12)
        for i in range(6):
            with f.frame(move(0.44 + 0.115 * i, 0, 0), turn("y", 90), turn("z", 11 * (i % 2))):
                r = (0.2, 0.27, 0.3, 0.3, 0.27, 0.19)[i]
                a = [q / 32 * TAU for q in range(32)]
                f.plate("bristle", [((r, 0.62 * r)[q % 2] * math.cos(w), (r, 0.62 * r)[q % 2] * math.sin(w)) for q, w in enumerate(a)], 0.075)


def headed(f, face, p):
    """The head of the cask in its chime, which is the head of the tortoise."""
    f.lathe("stave", [(0.8, -0.34), (0.94, -0.34), (0.955, 0.1), (0.925, 0.16), (0.84, 0.16), (0.8, 0.11), (0.8, 0.0)], 56, crease=30)
    f.lathe("hoop", [(0.94, -0.24), (0.99, -0.23), (0.995, 0.0), (0.945, 0.01)], 56, crease=30)
    f.lathe("seam", [(0.8, -0.3), (0.05, -0.31)], 40)
    for i in range(20):
        with f.frame(turn("z", 18 * i + 9)):
            f.plate("mark", [(0.835, -0.008), (0.928, -0.008), (0.928, 0.008), (0.835, 0.008)], 0.012, 0.16)
    cuts = [-0.815, -0.52, -0.18, 0.18, 0.52, 0.815]
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        x = np.linspace(a + 0.008, b - 0.008, 9)
        y = np.sqrt(np.maximum(0.815 ** 2 - x ** 2, 0.0004))
        f.plate(("board", "board2")[k % 2], [*zip(x, -y), *zip(x[::-1], y[::-1])], 0.1, 0.02)
    face(f, p)


def cellarman(f, p):
    """An old face, wet through: brushes for eyebrows, the bung for a nose, and a moustache of chain with a drop at its end."""
    for k, s in ((0, 1), (1, -1)):
        with f.frame(move(s * 0.35, 0.17, 0.08), scale(1.12)):
            dial(f, 0.0, p["look"], p["lids"][k], s)
        with f.frame(move(s * 0.37, 0.55 - 0.1 * p["lids"][k], 0.2), turn("z", s * (-14 + 34 * p.get("brow", 0.0)))):
            f.block("stave2", (0.5, 0.085, 0.16), (0, 0.06, 0), bevel=0.02)
            teeth = [((i / 14 - 0.5) * 0.52, -0.15 if i % 2 else -0.02) for i in range(15)]
            f.plate("bristle", [(-0.25, 0.04), *teeth, (0.25, 0.04)], 0.13, 0.01)
    with f.frame(move(0, -0.13, 0.06)):
        f.lathe("bung", [(0.19, 0.0), (0.165, 0.26), (0.14, 0.29), (0.02, 0.29)], 22, crease=40)
    m = p["mouth"]
    for s in (1, -1):
        way = curve([(s * 0.03, -0.33, 0.2), (s * 0.2, -0.46, 0.2), (s * 0.42, -0.43 + 0.05 * m, 0.19), (s * 0.6, -0.42 + 0.17 * m, 0.15)], 40)
        for i in range(5):
            a, b = way[i * 8], way[i * 8 + 7]
            with f.frame(aim((a + b) / 2, b - a, (0, 0, 1)), turn("z", 90 * (1 - i % 2))):
                link(f, "chain", 0.2, 0.15, 0.03)
    for i, x in enumerate((-0.27, 0.0, 0.27)):
        with f.named("print"), f.frame(move(x, -0.66, 0.0)):
            for a in (58, -58):
                with f.frame(turn("z", a)):
                    f.plate("mark", [(-0.095, -0.02), (0.095, -0.02), (0.095, 0.02), (-0.095, 0.02)], 0.02, 0.08)
    # The drop swells at the end of the moustache and falls
    t = p.get("drip", 0.0)
    q = max((t - 0.5) / 0.42, 0.0)
    size = NONE if t < 0.08 or q >= 1 else 0.075 * min((t - 0.08) / 0.34, 1.0)
    with f.passing(move(0.6, -0.5 + 0.17 * m - 0.86 * q * q, 0.2) @ scale(size, size * 1.35, size)):
        f.ball("water", (0, 0, 0), 1.0, 14)


def stump(f, hip, foot, tuck):
    leg(f, hip - v(0, 0, 0.3), foot, tuck)


def slops(f, p):
    """The water comes over the sill and spreads, and the chain that scoured the cask runs out after it, along its own way, into a heap."""
    t = p["spill"]
    x, z, _ = p["body"]
    sill = v(WAY[0] + x, 0, WAY[2] + LIFT + z - HOLE)
    ease = lambda a, b: (lambda q: q * q * (3 - 2 * q))(min(max((t - a) / (b - a), 0.0), 1.0))
    # The pool, a rim of suds under it and suds that swim on it
    grown = ease(0.04, 0.85)
    lap = lambda k: lambda c: c * np.stack([*[1 + 0.05 * np.sin(5 * np.arctan2(c[:, 1], c[:, 0]) + k) + 0.03 * np.sin(9 * np.arctan2(c[:, 1],
                                                                                                                                     c[:, 0]))] * 2,
                                             np.ones(len(c))], 1)
    at = v(sill[0] - 0.5 - 0.55 * grown, 0.08 * grown, 0)
    for mat, more, h in (("suds", 0.09, 0.02), ("water", 0.0, 0.035), ("water2", -0.42, 0.045)):
        m = move(*at) @ scale(max((1.95 * grown + more) if grown > 0 else 0, NONE), max((0.98 * grown + more) if grown > 0 else 0, NONE), 1)
        with f.passing(m, lit=DAY @ m), f.shaped(lap(more * 9)):
            f.lathe(mat, [(1.0, 0.0), (0.985, h), (0.03, h)], 60, crease=30)
    # What pours: thick at first, a trickle at the end
    flow = min(ease(0.0, 0.1), 1 - 0.93 * ease(0.45, 0.8), 1 - ease(0.9, 1.0))
    a, b = sill + v(0.35, 0, 0.03), sill + v(-0.1 - 0.75 * flow, -0.05, 0)
    way = curve([a, sill + v(0, 0, 0.05 + 0.16 * flow), sill + v(-0.1 - 0.4 * flow, -0.03, -0.1 + 0.1 * flow), v(b[0], b[1], 0.02)], 16)
    gush = lambda c: c + np.stack([0.05 * flow * np.sin(9 * c[:, 1] + 40 * t), 0.07 * flow * np.sin(7 * c[:, 2] + 34 * t + 2 * c[:, 1]),
                                   0 * t * c[:, 2]], 1)
    with f.passing(np.eye(4), lit=DAY), f.shaped(gush):
        for mat, side, wide, thick, up in (("water", 0.0, 1.2, 0.3, 0.0), ("water2", -0.5, 0.16, 0.3, 0.05), ("suds", -0.27, 0.07, 0.3, 0.06),
                                           ("water2", -0.06, 0.2, 0.3, 0.05), ("suds", 0.17, 0.08, 0.3, 0.06), ("water2", 0.42, 0.2, 0.3, 0.05)):
            f.ribbon(mat, way + v(0, side * flow, 0), max(wide * flow, NONE) * np.array([0.8, 0.86, 1.1, 0.95, 1.2, 1.25]), max(thick * flow, NONE),
                     lift=up * flow)
    for i in range(9):  # where it lands it foams
        q = v(b[0] - 0.1 + 0.16 * math.sin(i * 2.1 + 30 * t), b[1] + (i - 4) * 0.19 * flow, 0.08 + 0.1 * flow * (1 + math.sin(i * 4 + 50 * t)))
        with f.passing(move(*q) @ scale(max((0.13 + 0.07 * (i * 0.618 % 1)) * min(2.5 * flow, 1.0) if flow > 0.02 else 0, NONE)), lit=DAY):
            f.ball("suds", (0, 0, 0), 1.0, 14)
    for i in range(11):
        w, r = i * 2.4, 0.5 + 0.42 * ((i * 0.618) % 1)
        q = at + v(1.95 * grown * r * math.cos(w), 0.98 * grown * r * math.sin(w), 0.04)
        size = (0.07 + 0.07 * ((i * 0.37) % 1)) * ease(0.15 + 0.03 * i, 0.4 + 0.03 * i)
        with f.passing(move(*q) @ scale(max(size, NONE)), lit=DAY):
            f.ball("suds", (0, 0, 0), (1.3, 1.1, 0.7), 14)
            f.ball("suds", (0.9, -0.5, 0), (0.8, 0.7, 0.5), 12)
    # The chain
    c, turns = v(-2.02 + x, -0.42, 0), 2.2
    coil = [c + v(0.72 * (1 - 0.68 * q) * math.cos(2.0 + turns * TAU * q) * 1.1, 0.72 * (1 - 0.68 * q) * math.sin(2.0 + turns * TAU * q),
                  0.09 + 0.42 * q)
            for q in np.linspace(0, 1, 15)]
    way = curve([sill + v(1.0, 0.1, 0.06), sill + v(0.1, 0.05, 0.08), sill + v(-0.16, 0.0, -0.06), *coil], 260)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    pitch, count = 0.36, 26
    head = far[-1] * ease(0.1, 0.94) ** 0.9
    place = lambda s: v(*(np.interp(s, far, way[:, k]) for k in range(3)))
    for i in range(count):
        s = head - i * pitch
        there = s > 0.3
        s = max(s, 0.3)
        m = aim(place(s), place(s + 0.12) - place(s - 0.12), (0, 0, 1)) @ turn("z", 45 + 90 * (i % 2)) @ scale(1.0 if there else NONE)
        with f.passing(m, lit=DAY @ m):
            link(f, "chain", 0.5, 0.29, 0.052)
    for k, (a, b, c_, age, size) in enumerate(p.get("steam", SPRAY["steam"])):
        wisp(f, SHEET, (a, b, c_), size, age, seed=k + 21)


def risen(at, age, right=0.35, up=1.3):
    """A puff of steam on its way up."""
    q = v(*at) + SHEET[:3, 0] * right * age + SHEET[:3, 1] * up * age
    return tuple(q)


def cask_idle(i):
    """The cask rolls on, slowly, and the chain with it; steam comes out at the neck, and a drop falls from the moustache."""
    out = idle(i)
    t = i / 24
    puff = [(*risen((-1.05, -0.5, 2.55), (t + o) % 1, 0.5, 1.15), (t + o) % 1, s) for o, s in ((0.15, 0.36), (0.65, 0.3))]
    return {**out, "wheel": 0.0, "roll": STEP * t, "drip": (t + 0.0) % 1, "mouth": -0.75 + 0.12 * math.sin(t * TAU), "brow": 0.0,
            "steam": (*puff, *SPRAY["steam"][2:])}


START_CASK = {**REST, **SPRAY, **cask_idle(0)}


def onward(i, last):
    """The two quiet puffs go on through a clip and are at the end where they were at its beginning."""
    return cask_idle(i / last * 24)["steam"][:2]


def cask_clip(base, i, last, **more):
    """A clip of the vault as the cask does it: it sits down no deeper than its cradle lets it."""
    out = {**START_CASK, **base(i)}
    x, z, up = out["body"]
    return {**out, "body": (x, max(z, -0.25), up), "steam": (*onward(i, last), *SPRAY["steam"][2:]), "drip": 0.0, **more}


def blast(i, *spec):
    """Steam that is let off: for each puff the frame it starts at, how long it lasts, where, how far it goes on the sheet, and how large."""
    out = []
    for start, last, at, (right, up), size in spec:
        age = (i - start) / last
        out.append((*risen(at, age, right, up), age, size) if 0 < age < 1 else SPRAY["steam"][0])
    return (*out, *SPRAY["steam"][:2 - len(out)])


def cask_hit(i):
    if i in (0, 7):
        return START_CASK
    more = play(i, START_CASK, [(0, {}), (1, dict(roll=-26.0, brow=-0.5, mouth=-1.6)), (2, dict(roll=-32.0, brow=-0.6, mouth=-1.6)),
                                (4, dict(roll=-20.0, brow=0.1, mouth=-1.3)), (6, dict(roll=4.0, brow=0.3)), (7, {})])
    more["steam"] = (*onward(i, 7), *blast(i, (0.4, 6, (-1.2, -0.9, 2.2), (-0.9, 0.9), 0.62), (0.7, 6, (-0.9, -0.6, 2.7), (0.5, 1.0), 0.5)))
    return {**cask_clip(hit, i, 7), **more}


def cask_strike(i):
    """It rolls back, gathers steam, and lets the head go with a full turn of the cask."""
    if i in (0, 13):
        return START_CASK
    more = play(i, START_CASK, [(0, {}), (1, dict(roll=-10.0, brow=0.5)), (3, dict(roll=-46.0, brow=1.0, mouth=-1.5)),
                                (4, dict(roll=-54.0, brow=1.0, mouth=-1.5)),
                                (5, dict(roll=-20.0, brow=1.0)), (7, dict(roll=70.0, brow=1.0, mouth=0.7)),
                                (9, dict(roll=118.0, brow=0.7, mouth=0.4)),
                                (11, dict(roll=138.0, brow=0.2)), (13, dict(roll=4 * STEP))])
    more["steam"] = (*onward(i, 13), *blast(i, (5.2, 6.5, (-1.5, -0.6, 2.3), (-0.2, 1.5), 0.95), (5.7, 7, (-1.6, -0.9, 1.5), (0.9, 1.7), 0.8)))
    out = cask_clip(strike, i, 13)
    x, y, z = out["neck"]
    far = {6: 0.12, 7: 0.3, 8: 0.26, 9: 0.18, 10: 0.08}.get(i, 0.0)
    return {**out, "neck": (x - far, y, z), "burst": (-4.4, -1.4, 3.16, 0.62, 72.0) if i == 7 else (-4.3, -1.6, 2.9, 0.45,
                                                                                                    70.0) if i == 8 else out["burst"], **more}


def cask_fall(i):
    """Pressure: the cask runs away under its chains, the head pops and swims off on the hot water, the chain runs out after it, the cradle gives."""
    if i == 0:
        return START_CASK
    more = play(i, START_CASK, [(0, {}), (1, dict(roll=40.0, brow=-0.6)), (4, dict(roll=330.0, brow=-0.7, mouth=-1.5)),
                                (6, dict(roll=460.0, brow=-0.8, mouth=-1.4)), (9, dict(roll=540.0, brow=-0.7)),
                                (13, dict(roll=562.0, brow=-0.5, mouth=-1.2)),
                                (15, dict(roll=558.0, brow=-0.4, mouth=-1.0))])
    # The head goes up on the first gush, comes down with a splash and swims
    up = dict(off=(-0.34, 0.6, 0.42), nod=-8.0, tilt=10.0)
    down = dict(off=(-0.3, 1.15, -0.44), nod=36.0, tilt=-20.0)
    more |= play(i, START_CASK, [(0, {}), (6, {}), (7, up), (8, dict(off=(-0.36, 0.9, 0.34), nod=6.0, tilt=2.0)), (10, down),
                                 (11, {**down, "off": (-0.3, 1.18, -0.3), "nod": 28.0, "tilt": -12.0}),
                                 (13, {**down, "off": (-0.3, 1.18, -0.42), "tilt": -22.0}),
                                 (15, {**down, "off": (-0.3, 1.18, -0.4), "tilt": -19.0})])
    if i in (10, 11):
        more["burst"] = (-3.0, -1.3, 0.35, {10: 1.25, 11: 0.8}[i], 90.0)
    more["steam"] = (*blast(i, (0.5, 8, (-1.1, -0.6, 2.5), (-0.3, 1.4), 0.6), (5.4, 9, (-1.5, -0.5, 1.9), (-0.4, 2.0), 1.05)),
                     *blast(i, (6.0, 10, (-1.4, -0.7, 1.4), (0.8, 2.3), 0.95), (8.5, 9, (-1.9, -0.7, 0.7), (0.5, 1.7), 0.8)))
    return {**cask_clip(fall, i, 15), **more}


CASK = {
    **{k: STUFFS[k] for k in ("lid", "enamel", "pupil", "glint")},
    "stave": stuff((198, 134, 80), (74, 36, 16), 1.0, 0.5),
    "stave2": stuff((158, 96, 60), (60, 26, 14), 1.0, 0.5),
    "board": stuff((250, 214, 150), (92, 54, 22), 1.0, 0.4),
    "board2": stuff((240, 196, 128), (92, 54, 22), 1.0, 0.42),
    "bung": stuff((168, 84, 52), (62, 22, 12), 1.0, 0.45),
    "seam": stuff((66, 40, 34), (24, 14, 14), 1.0, 0.4),
    "maw": stuff((44, 40, 58), (14, 12, 22), 1.0, 0.7),
    "hoop": stuff((128, 142, 178), (26, 30, 52), 1.0, 0.42),
    "chain": stuff((206, 214, 226), (34, 38, 56), 1.0, 0.2, 0.9),
    "cradle": stuff((92, 164, 218), (14, 48, 84), 1.0, 0.36),
    "wheel": stuff((220, 58, 50), (78, 10, 14), 1.0, 0.3),
    "hide": stuff((104, 174, 224), (14, 48, 84), 1.0, 0.36),
    "claw": stuff((214, 222, 232), (40, 42, 60), 1.0, 0.2),
    "bristle": stuff((255, 246, 220), (96, 72, 44), 0.7, 0.25, 0.8),
    "mark": stuff((52, 36, 40), (22, 14, 18), 1.0, 0.0, 0.0),
    "iris": stuff((92, 176, 214), (14, 56, 84), 1.0, 0.0, 0.8, True),
    "water": stuff((122, 188, 238), (18, 60, 100), 1.0, 0.16, 0.8),
    "water2": stuff((184, 224, 250), (26, 78, 116), 0.9, 0.06, 0.7),
    "suds": stuff((255, 252, 244), (84, 96, 112), 0.4, 0.1, 0.8),
    # The blow is a splash
    "fire": stuff((160, 212, 246), (18, 60, 100), 1.0, 0.0, 0.8, True),
    "glow": stuff((250, 254, 252), (60, 104, 120), 0.5, 0.0, 0.8, True),
    "ember": stuff((104, 172, 228), (16, 56, 92), 1.0, 0.0, 0.8, True),
}
WASHER = functools.partial(tortoise, None, cellarman, hull=cask, gate=headed, limb=stump, loot=slops, high=LIFT,
                           stance=(((-0.5, -1.36), (1.6, -1.32), (-0.5, 1.36), (1.6, 1.32)),
                                    ((-0.72, -1.56), (1.82, -1.5), (-0.72, 1.56), (1.82, 1.5))))
FOES["tortoise_cask"] = dict(make=WASHER, clips=dict(idle=cask_idle, hit=cask_hit, strike=cask_strike, fall=cask_fall), room=(98, 40, 26),
                             stuffs=CASK, **VIEW)


# ---------------------------------------------------------------------------------------------------------------------
# The treasure chest: oak and iron bands. The padlock that kept it shut is the head, and the lid stands open a crack
# ---------------------------------------------------------------------------------------------------------------------
# Its ends, half its width, its floor, the edge below the lid, and how high that rises
FORE, AFT, SIDE, SEAT, BRIM, ARCH = -0.94, 2.0, 1.16, 0.6, 1.62, 0.98
STRAPS = ((-0.8, 0.2), (0.12, 0.17), (0.98, 0.17), (1.88, 0.2))  # the bands: where, and how wide
LOCKED = dict(lift=6.0, catch=0.0, swing=0.0, brow=0.0, hop=0.0)  # the lid, how far the shackle is out and turned, the brows, coins in the air


def loft(f, mat, rings, smooth=False):
    """A solid from ring to ring, from the lowest up, each with as many points and turned to the left. Closed at both ends."""
    n, k = len(rings[0]), len(rings)
    pts = np.vstack([*rings, rings[0].mean(0)[None], rings[-1].mean(0)[None]])
    tri = []
    for j in range(n):
        i = (j + 1) % n
        for r in range(k - 1):
            a, b = r * n + j, r * n + i
            tri += [(a, b, a + n), (b, b + n, a + n)]
        tri += [(i, j, k * n), ((k - 1) * n + j, (k - 1) * n + i, k * n + 1)]
    return f.add(mat, pts, tri, smooth, flow=(pts[:, 0], pts[:, 1], 1.0))


def slope(z):
    """Half the width of the chest at a height: it stands wider above than below."""
    return SIDE * (0.86 + 0.14 * (z - SEAT) / (BRIM - SEAT))


def coffer(f, scute, p):
    mid, long = (FORE + AFT) / 2, AFT - FORE
    nail = lambda at, way: f.rivets("rivet", [at], 0.045, way)
    # Sides: four boards each, and the bands over them
    cuts = np.linspace(SEAT, BRIM, 5)
    for s in (-1, 1):
        out = unit(v(0, s, -0.14))
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            f.beam(("oak", "oak2")[(k + (s > 0)) % 2], (FORE, s * (slope((a + b) / 2) - 0.05), (a + b) / 2),
                   (AFT, s * (slope((a + b) / 2) - 0.05), (a + b) / 2),
                   0.1, b - a - 0.012, bevel=0.012)
        for x, w in STRAPS:
            lo, hi = v(x, s * (slope(SEAT) + 0.02), SEAT), v(x, s * (slope(BRIM) + 0.02), BRIM)
            f.beam("band", lo, hi, w, 0.06, up=(0, s, 0), bevel=0.012)
            for q in (0.14, 0.5, 0.86):
                nail(lo + (hi - lo) * q + out * 0.03, out)
        f.beam("band", (FORE - 0.02, s * (slope(BRIM) + 0.01), BRIM - 0.05), (AFT + 0.02, s * (slope(BRIM) + 0.01), BRIM - 0.05), 0.09, 0.1,
               bevel=0.012)
        f.beam("band", (FORE - 0.04, s * slope(SEAT), SEAT + 0.02), (AFT + 0.04, s * slope(SEAT), SEAT + 0.02), 0.16, 0.18, bevel=0.03)
    # Ends: behind it is closed, before there is the way out for the neck and the gold
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        f.block(("oak2", "oak")[k % 2], (0.1, 2 * slope((a + b) / 2) - 0.12, b - a - 0.012), (AFT - 0.06, 0, (a + b) / 2), bevel=0.012)
    f.block("oak", (0.1, 2 * slope(SEAT), 0.2), (FORE + 0.06, 0, SEAT + 0.1), bevel=0.012)
    f.block("band", (0.14, 2 * slope(SEAT) + 0.1, 0.18), (FORE, 0, SEAT + 0.02), bevel=0.03)
    for s in (-1, 1):
        f.block("oak", (0.1, 0.34, BRIM - SEAT - 0.2), (FORE + 0.06, s * (SIDE - 0.26), (SEAT + BRIM) / 2 + 0.1), bevel=0.012)
        f.beam("band", (FORE, s * (slope(SEAT) - 0.02), SEAT), (FORE, s * (slope(BRIM) - 0.02), BRIM), 0.17, 0.06, up=(1, 0, 0), bevel=0.012)
        for q in (0.3, 0.6, 0.9):
            nail((FORE - 0.03, s * (slope(SEAT + q) - 0.03), SEAT + q), (-1, 0, 0))
    f.block("maw", (long - 0.2, 2 * SIDE - 0.4, 0.08), (mid, 0, SEAT + 0.02))
    # The gold in it, up to the brim and over; it sinks as the coins run out
    left = 1 - min(p["spill"] * 1.25, 1.0)
    with f.frame(move(mid, 0, -0.85 * (1 - left))), f.passing(np.eye(4), lit=DAY):
        f.block("gold2", (long - 0.24, 2 * SIDE - 0.26, 0.6), (0, 0, BRIM - 0.32), bevel=0.1)
        with f.shaped(lambda c: c * np.stack([1 + 0.02 * np.sin(9 * c[:, 1]), 1 + 0.02 * np.sin(8 * c[:, 0]),
                                              1 + 0.06 * np.sin(7 * c[:, 0] + 5 * c[:, 1])], 1)):
            f.ball("gold2", (0, 0, BRIM - 0.06), (1.3, 0.96, 0.62), 32)
        for i in range(26):
            # Along the near edge they lie closest, that is where one looks in
            x = -1.28 + 2.56 * ((i * 0.618) % 1)
            y = -0.9 + 0.62 * (i % 4) / 3 if i % 5 else 0.5
            z = BRIM - 0.06 + 0.62 * math.sqrt(max(1 - (x / 1.3) ** 2 - (y / 0.96) ** 2, 0.004))
            with f.frame(move(x, y, z), turn("x", 48 - 30 * (i % 4) / 3 + 9 * math.sin(i)), turn("y", 26 * math.sin(i * 2.4))):
                coin(f)
    with f.frame(move(mid, 0, 0)):  # some of it jumps when the lid flies open
        u = p["hop"]
        for i in range(7):
            high = (0.9 + 0.5 * ((i * 0.618) % 1)) * 4 * u * (1 - u)
            m = move(-1.0 + 0.33 * i + 0.3 * (u - 0.5), -0.55 + 0.3 * (i % 3), BRIM + 0.1 + high) @ turn("y", 50 * i + 500 * u) @ turn("x", 40 * i)
            with f.passing(m @ scale(1.15 if 0 < u < 1 else NONE), lit=DAY @ m):
                coin(f)
    lid(f, p["lift"])
    becket(f, p["tail"])


def lid(f, lift):
    """Staves over half a barrel, hinged on the far side."""
    long = AFT - FORE
    with f.frame(move(0, SIDE, BRIM), turn("x", -lift), move((FORE + AFT) / 2, -SIDE, 0.0)):
        for s in (-1, 1):
            f.block("band", (long + 0.06, 0.1, 0.13), (0, s * (SIDE - 0.02), 0.055), bevel=0.012)
        with f.frame(aim((0, 0, 0.07), (1, 0, 0)), scale(ARCH, SIDE + 0.03, 1)):  # x up, z along the chest
            cuts = np.linspace(-90, 90, 10)
            for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
                f.lathe(("oak", "oak2")[k % 2], [(0.9, -long / 2), (0.985, -long / 2), (0.985, long / 2), (0.9, long / 2)], 4, arc=(a + 0.6, b - 0.6))
            f.lathe("maw", [(0.9, -long / 2 + 0.1), (0.9, long / 2 - 0.1)], 24, arc=(-90, 90))
            for x, w in STRAPS:
                x -= (FORE + AFT) / 2
                f.lathe("band", [(0.97, x - w / 2), (1.04, x - w / 2 + 0.01), (1.04, x + w / 2 - 0.01), (0.97, x + w / 2)], 26, crease=30,
                        arc=(-91, 91))
                for a in (-78, -52, -26, 0, 26, 52, 78):
                    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                    f.rivets("rivet", [(1.04 * c, 1.04 * s, x)], 0.045, (c, s, 0))
            for x in (-long / 2 + 0.06, long / 2 - 0.06):
                cuts = np.linspace(-0.93, 0.93, 6)
                for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
                    y = np.linspace(a + 0.006, b - 0.006, 7)
                    up = np.sqrt(np.maximum(0.935 ** 2 - y ** 2, 0.0))
                    f.plate(("oak2", "oak")[k % 2], [(0.0, y[0]), *zip(up, y), (0.0, y[-1])], 0.08, x)
        # The hasp has nothing to hold any more
        with f.frame(move(0.05, -SIDE - 0.05, 0.02), turn("x", -lift * 0.6 - 4)):
            f.block("band", (0.24, 0.05, 0.46), (0, 0, -0.17), bevel=0.02)
            with f.frame(move(0, -0.03, -0.24), turn("x", 90)):
                f.lathe("maw", [(0.02, 0.0), (0.062, 0.0), (0.062, 0.02), (0.02, 0.022)], 14)


def becket(f, wag):
    """The tail: the rope that the chest was carried by, off its hook."""
    with f.frame(move(AFT, -0.3, 1.3), turn("z", 0.5 * wag), turn("y", wag)), f.passing(np.eye(4), lit=DAY):
        with f.frame(turn("y", 90)):
            f.lathe("band", [(0.2, -0.02), (0.2, 0.04), (0.1, 0.09), (0.02, 0.09)], 18)
        way = curve([(0.04, 0, 0.0), (0.26, 0, 0.2), (0.52, 0, 0.16), (0.66, 0, -0.12), (0.7, 0, -0.38)], 40)
        for s in (0, 180):  # two strands laid round each other
            t = np.linspace(0, 1, 40) * 5 * TAU + math.radians(s)
            f.tube("rope", way + np.stack([0 * t, np.cos(t) * 0.045, np.sin(t) * 0.045], 1), 0.055, 8)
        f.ball("rope", way[-1], (0.12, 0.12, 0.1), 14)
        for i in range(7):
            a = i / 7 * TAU
            f.rod("rope", way[-1] - v(0, 0, 0.04), way[-1] + v(0.12 * math.cos(a), 0.12 * math.sin(a), -0.34), 0.035, 0.02, segs=8)


LOCK = curve([(0, -0.88), (0.5, -0.83), (0.8, -0.6), (0.89, -0.2), (0.88, 0.2), (0.82, 0.5), (0.6, 0.64), (0, 0.68),
              (-0.6, 0.64), (-0.82, 0.5), (-0.88, 0.2), (-0.89, -0.2), (-0.8, -0.6), (-0.5, -0.83)], 57, closed=True)[:-1]


def padlock(f, face, p):
    """The head, in the frame of the door: brass between two plates of iron. The shackle turns about its long leg, the one away from the hero."""
    sized = lambda k, z: np.column_stack([LOCK * k, np.full(len(LOCK), z)])
    loft(f, "band", [sized(0.98, -0.44), sized(1.0, -0.42), sized(1.0, -0.33)])
    loft(f, "brass", [sized(0.93, -0.33), sized(0.96, -0.3), sized(0.96, 0.0), sized(0.93, 0.03)])
    loft(f, "band", [sized(1.0, 0.02), sized(1.0, 0.1), sized(0.97, 0.13)])
    loft(f, "panel", [sized(0.84, 0.12), sized(0.84, 0.15), sized(0.8, 0.165)])
    for a in LOCK[::4]:
        f.rivets("rivet", [(a[0] * 0.915, a[1] * 0.915, 0.13)], 0.034)
    a = np.radians(np.linspace(180, 0, 19))
    for x in (-0.48, 0.48):
        with f.frame(aim((x, 0.6, -0.15), (0, 1, 0))):
            f.lathe("band", [(0.14, 0.0), (0.2, 0.0), (0.2, 0.09), (0.17, 0.13), (0.14, 0.13)], 18, crease=40)
    with f.frame(move(0.48, p["catch"], -0.15), turn("y", p["swing"]), move(-0.48, 0, 0)):
        f.tube("shackle", np.vstack([(-0.48, 0.44, 0), np.stack([0.48 * np.cos(a), 0.74 + 0.5 * np.sin(a), 0 * a], 1), (0.48, 0.2, 0)]), 0.125, 16)
    face(f, p)


def between(a, b, q):
    """A pose on the way from one to another."""
    if isinstance(a, (tuple, list)):
        return tuple(between(x, y, q) for x, y in zip(a, b))
    return a + (b - a) * q


def turnkey(f, p):
    """Eyes that trust nobody under brows of strap iron, the keyhole for a nose and a drop handle for a mouth."""
    for k, s in ((0, 1), (1, -1)):
        with f.frame(move(s * 0.36, 0.13, 0.15), scale(1.12)):
            dial(f, 0.0, p["look"], p["lids"][k], s)
        with f.frame(move(s * 0.37, 0.47 - 0.08 * p["lids"][k], 0.24), turn("z", s * (12 + 22 * p["brow"]))):
            f.block("band", (0.56, 0.13, 0.16), (0, 0, 0), bevel=0.03)
            f.rivets("rivet", [(-0.17, 0, 0.08), (0.17, 0, 0.08)], 0.034)
    with f.frame(move(0, -0.2, 0.16)):
        f.lathe("band", [(0.19, -0.02), (0.19, 0.03), (0.16, 0.05), (0.02, 0.05)], 24)
        hole = [(0.085 * math.sin(a), 0.05 + 0.085 * math.cos(a)) for a in np.linspace(math.radians(-150), math.radians(150), 15)]
        f.plate("pupil", [*hole, (0.075, -0.13), (-0.075, -0.13)], 0.03, 0.06)
    m = 0.075 * p["mouth"]
    way = curve([(-0.36, -0.55 + m, 0.14), (-0.34, -0.55 + m, 0.22), (-0.18, -0.555 - 0.4 * m, 0.25), (0.0, -0.555 - m, 0.255),
                 (0.18, -0.555 - 0.4 * m, 0.25), (0.34, -0.55 + m, 0.22), (0.36, -0.55 + m, 0.14)], 26)
    f.tube("band", way, [0.036, 0.045, 0.055, 0.045, 0.036], 12)


def chest_idle(i):
    """The lid breathes, and every time the gold shines in the crack."""
    w = i / 24 * TAU
    return {**idle(i), "wheel": 0.0, "bolts": REST["bolts"], "lift": LOCKED["lift"] + 3.0 * math.sin(w - 0.6), "mouth": -0.8, "brow": 0.0}


START_CHEST = {**REST, **LOCKED, **chest_idle(0)}


def chest_clip(base, i, poses, **fixed):
    """A clip of the vault as the chest does it, and what only the chest has."""
    if i == poses[-1][0] and base is not fall or i == 0:
        return START_CHEST
    return {**START_CHEST, **base(i), "wheel": 0.0, "bolts": REST["bolts"], **play(i, START_CHEST, poses), **fixed}


def chest_hit(i):
    """The lid claps to, and one eye looks whether it is over."""
    return chest_clip(hit, i, [(0, {}), (1, dict(lift=16.0, brow=-0.6)), (2, dict(lift=-1.0, brow=0.4, mouth=-1.5)),
                               (4, dict(lift=0.0, brow=0.5, mouth=-1.4)),
                               (5, dict(lift=3.0, brow=0.6)), (6, dict(lift=10.0, brow=0.5, mouth=-0.9)), (7, {})])


def chest_strike(i):
    """The shackle springs open, the head shoots out with it before, and it snaps shut on the hero while the lid flies up."""
    more = [(0, {}), (1, dict(brow=0.5, lift=2.0)), (3, dict(catch=0.3, swing=-30.0, brow=1.0, lift=-1.0, tilt=10.0)),
            (4, dict(catch=0.34, swing=-44.0, brow=1.0, lift=-1.0, tilt=14.0)), (5, dict(catch=0.34, swing=-50.0, brow=1.0, lift=8.0, tilt=-8.0)),
            (6, dict(catch=0.34, swing=-46.0, brow=1.0, lift=30.0, tilt=-34.0)), (7, dict(catch=0.0, brow=1.0, lift=44.0, tilt=-46.0, mouth=0.6)),
            (8, dict(catch=0.0, brow=1.0, lift=40.0, tilt=-40.0, mouth=0.8)), (9, dict(brow=0.8, lift=22.0, tilt=-22.0, mouth=0.3)),
            (10, dict(brow=0.6, lift=2.0, tilt=-9.0)), (11, dict(brow=0.3, lift=8.0, tilt=-3.0, mouth=-0.6)), (12, dict(lift=5.5, brow=0.05)),
            (13, {})]
    out = chest_clip(strike, i, more, hop=min(max((i - 5.5) / 4.6, 0.0), 1.0))
    if i in (0, 13):
        return out
    if i == 12:  # nearly at rest
        return {k: between(q, START_CHEST[k], 0.55) for k, q in out.items()} | {"hop": 0.0}
    x, y, z = out["neck"]
    out["neck"] = (x - {5: 0.05, 6: 0.16, 7: 0.2, 8: 0.24, 9: 0.12}.get(i, 0.0), y, z)
    out["burst"] = (-4.4, -1.4, 2.9, 0.75, 72.0) if i == 7 else (-4.3, -1.6, 2.6, 0.5, 70.0) if i == 8 else REST["burst"]
    return out


def chest_fall(i):
    """The lock gives: the shackle springs, the lid flies up, the gold runs out, and the lid claps to on nothing."""
    more = [(0, {}), (1, dict(lift=22.0, brow=-0.8, mouth=-1.3)), (2, dict(lift=0.0, brow=-0.9, catch=0.08)), (3, dict(lift=16.0, brow=-0.9)),
            (4, dict(lift=0.0, brow=-1.0, catch=0.12)), (5, dict(lift=6.0, brow=-1.1, catch=0.36, mouth=-0.4)),
            (6, dict(lift=52.0, brow=-1.2, catch=0.36, swing=-70.0)),
            (7, dict(lift=74.0, brow=-1.2, catch=0.36, swing=-118.0)), (9, dict(lift=66.0, brow=-1.1, catch=0.36, swing=-112.0)),
            (11, dict(lift=52.0, brow=-1.0, catch=0.36, swing=-116.0)), (12, dict(lift=20.0, brow=-0.9, catch=0.36, swing=-114.0)),
            (13, dict(lift=-1.0, brow=-0.8, catch=0.36, swing=-115.0)), (14, dict(lift=3.0, brow=-0.7, catch=0.36, swing=-115.0)),
            (15, dict(lift=-1.0, brow=-0.6, catch=0.36, swing=-115.0))]
    out = chest_clip(fall, i, more, hop=min(max((i - 5.6) / 4.8, 0.0), 1.0))
    a, b, c = out["off"]
    return {**out, "off": (a * 0.68 + 0.1 * min(max((b - 0.8) / 0.5, 0.0), 1.0), b, c), "tail": max(out["tail"], -14.0)}


CHEST = {
    **{k: STUFFS[k] for k in ("enamel", "mark", "pupil", "glint", "gold", "gold2")},
    "oak": stuff((206, 118, 66), (78, 32, 12), 1.0, 0.45),
    "oak2": stuff((174, 90, 52), (66, 26, 12), 1.0, 0.45),
    "band": stuff((96, 110, 156), (18, 20, 40), 1.0, 0.4),
    "rivet": stuff((222, 226, 236), (40, 42, 60), 0.9, 0.15, 0.7),
    "maw": stuff((54, 32, 44), (20, 10, 18), 1.0, 0.7),
    "brass": stuff((224, 158, 60), (88, 46, 8), 1.0, 0.4),
    "panel": stuff((255, 214, 116), (100, 58, 10), 1.0, 0.32),
    "shackle": stuff((206, 218, 236), (32, 40, 62), 1.0, 0.32),
    "lid": stuff((214, 142, 52), (88, 46, 8), 1.0, 0.35),
    "iris": stuff((228, 92, 48), (96, 20, 10), 1.0, 0.0, 0.8, True),
    "hide": stuff((132, 156, 96), (32, 44, 22), 1.0, 0.42),
    "claw": stuff((255, 226, 150), (92, 56, 16), 1.0, 0.2),
    "rope": stuff((250, 222, 160), (92, 62, 28), 0.9, 0.2, 0.8),
}
FOES["tortoise_chest"] = dict(make=functools.partial(tortoise, None, turnkey, hull=coffer, gate=padlock, **LOCKED),
                              clips=dict(idle=chest_idle, hit=chest_hit, strike=chest_strike, fall=chest_fall), room=(98, 40, 26), stuffs=CHEST,
                              **VIEW)


# ---------------------------------------------------------------------------------------------------------------------
# The strong room: the same tortoise, its shell laid in courses of ingots as a mason lays bricks
# ---------------------------------------------------------------------------------------------------------------------
COURSES = 11  # from the near edge over the top to the far one


def ingot(f, mat, long, wide, high):
    """Cast in an open mould, so it is narrower above, with the stamp of the mint on it."""
    f.block(mat, (long, wide, high), (0, 0, high / 2 - 0.05), bevel=0.018, taper=(0.86, 0.68))
    f.plate("stamp", [(-0.17 * long, -0.1 * wide), (0.17 * long, -0.1 * wide), (0.17 * long, 0.1 * wide), (-0.17 * long, 0.1 * wide)], 0.012,
            high - 0.047)


def bullion(f, scute, p):
    """The shell of the vault under ingots; every other course begins with half a one."""
    s, t = np.linspace(-1, 0.999, 40), np.linspace(-1, 1, 41)
    g, _ = shell(*np.meshgrid(s, t, indexing="ij"), -0.006)
    n, m = len(s), len(t)
    f.add("seam", g.reshape(-1, 3), [q for i in range(n - 1) for j in range(m - 1) for a in (i * m + j,)
                                     for q in ((a, a + 1, a + m), (a + 1, a + m + 1, a + m))], True)
    rows = np.linspace(-1.0, 1.0, COURSES + 1)
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        cuts = (-0.93, -0.36, 0.24, 0.84) if j % 2 else (-0.93, -0.66, -0.06, 0.54, 0.9)
        for i, (c, d) in enumerate(zip(cuts, cuts[1:])):
            mid, up = shell((c + d) / 2, (a + b) / 2, 0.0)
            along = shell(d, (a + b) / 2)[0] - shell(c, (a + b) / 2)[0]
            across = shell((c + d) / 2, b)[0] - shell((c + d) / 2, a)[0]
            with f.frame(aim(mid, up, along)):
                ingot(f, ("gold", "gold3")[(i + j) % 2], np.linalg.norm(along) - 0.03, np.linalg.norm(across) - 0.03, 0.27)
    k = np.linspace(-1, 0.999, 26)
    way = np.vstack([shell(k, -1.0)[0], shell(k[::-1], 1.0)[0]])
    way[:, 2] = RIM
    f.tube("trim", way, 0.075, 10)
    f.plate("belly", [(x * 0.985, y * 0.95) for x, y, _ in way[::2]], 0.16, RIM - 0.1)
    doorway(f)
    key(f, p["tail"])
    # Those that found no room lie on top, crosswise
    top = shell(0.1, 0.0, 0.2)[0]
    for x, y, z, a in ((-0.3, 0.0, 0.0, 90), (0.08, 0.02, 0.0, 87), (0.46, -0.01, -0.02, 92), (-0.1, 0.0, 0.26, 91), (0.28, 0.0, 0.25, 88)):
        with f.frame(move(*(top + v(x, y, z))), turn("z", a)):
            ingot(f, "gold" if z else "gold3", 0.86, 0.36, 0.27)
    # The topmost slides off in the end, down over the near side, and lies on the floor
    q = p["slip"]
    way = curve([(0.08, 0.0, 0.51), (0.14, -0.42, 0.44), (0.3, -1.1, -0.5), (0.5, -1.72, -1.5), (0.7, -2.0, 0.42 - top[2])], 60)
    at = v(*(np.interp(q, np.linspace(0, 1, 60), way[:, k]) for k in range(3)))
    with f.frame(move(*(top + at)), turn("z", 24 + 10 * q), turn("x", 360 * min(max((q - 0.12) / 0.88, 0.0), 1.0))):
        ingot(f, "gold", 0.86, 0.36, 0.27)
    # A gleam goes over it
    for x, y, q in ((-0.35, -0.5, p["gleam"]), (0.55, -0.28, (p["gleam"] + 0.5) % 1)):
        at, up = shell(x, y, 0.42)
        size = max(math.sin(math.pi * min(q / 0.42, 1.0)), 0.0) if q < 0.42 else 0.0
        with f.named("sparks"), f.frame(move(*at), SHEET), f.passing(turn("z", 40 * q), scale(max(0.42 * size, NONE))):
            f.plate("glow", [((1.0 if k % 2 == 0 else 0.13) * math.cos(k * TAU / 8),
                              (1.0 if k % 2 == 0 else 0.13) * math.sin(k * TAU / 8)) for k in range(8)],
                    0.02, 0.5)


def bar(f):
    """A small ingot, as they are cast for those who cannot carry a large one."""
    f.block("gold", (0.32, 0.15, 0.11), (0, 0, 0), bevel=0.012, taper=(0.86, 0.7))


def gleaming(base, last=None):
    """A clip of the vault with the gleam on the gold, which is out where a clip begins and ends."""
    return lambda i: {**base(i), "gleam": i / 24 if last is None else i / last % 1}


def thrown(i, out, start):
    """The strike of the vault with the neck run out a little further, and nearly at rest again before the end."""
    if i == 12:
        return {k: between(q, start.get(k, q), 0.55) for k, q in out.items()}
    x, y, z = out["neck"]
    return {**out, "neck": (x - {6: 0.06, 7: 0.13, 8: 0.12, 9: 0.06}.get(i, 0.0), y, z)}


def gold_strike(i):
    return thrown(i, gleaming(strike, 13)(i), START)


def gold_fall(i):
    """The topmost ingot slides off when all the others are out."""
    return {**gleaming(fall, 15)(i), "slip": play(i, dict(slip=0.0), [(0, {}), (8, {}), (10, dict(slip=0.18)), (13, dict(slip=1.0)),
                                                                      (15, dict(slip=1.0))])["slip"]}


GOLD = {
    **STUFFS,
    "gold": stuff((255, 210, 70), (112, 60, 4), 1.0, 0.24),
    "gold2": stuff((228, 160, 40), (104, 56, 6), 1.0, 0.4),
    "gold3": stuff((250, 180, 46), (112, 56, 4), 1.0, 0.3),
    "stamp": stuff((206, 122, 26), (100, 48, 4), 1.0, 0.0, 0.7),
    "seam": stuff((92, 40, 26), (40, 14, 10), 1.0, 0.4),
    "trim": stuff((206, 44, 56), (76, 8, 18), 1.0, 0.3),
    "steel": stuff((116, 156, 220), (18, 34, 78), 1.0, 0.4),
    "panel": stuff((255, 244, 214), (92, 66, 34), 0.8, 0.25),
    "iron": stuff((70, 96, 168), (14, 22, 58), 1.0, 0.45),
    "hide": stuff((72, 104, 184), (14, 24, 62), 1.0, 0.4),
    "lid": stuff((104, 142, 210), (18, 32, 76), 1.0, 0.36),
    "iris": stuff((70, 140, 226), (12, 40, 96), 1.0, 0.0, 0.8, True),
}
FOES["tortoise_gold"] = dict(make=functools.partial(tortoise, None, banker, hull=bullion, loot=functools.partial(coins, piece=bar), gleam=0.0,
                                                    slip=0.0),
                             clips=dict(idle=gleaming(idle), hit=gleaming(hit, 7), strike=gold_strike, fall=gold_fall),
                             room=(98, 40, 26), stuffs=GOLD, **VIEW)


# ---------------------------------------------------------------------------------------------------------------------
# The safe: all square, in green enamel. The plates of the shell are painted on its sides, and the can that oiled the locks was left on top
# ---------------------------------------------------------------------------------------------------------------------
STOUT, LOW, TALL, BACK = 1.17, 0.3, 2.44, 1.86  # half its width, its floor and top, and how far back it goes
SAFE = dict(brow=0.0, gape=0.0,
            can=(0.0, 0.0, 0.0, 0.0))  # the bar over the eyes, the slot of the mouth, and how far the can is off its place and tilted


def drawn_in(poly, gap):
    """A convex outline, turned to the left, with every side moved inward."""
    p = np.array(poly, float)
    e = np.roll(p, -1, 0) - p
    e /= np.linalg.norm(e, axis=1)[:, None]
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    b = np.roll(n, 1, 0)
    return p + (n + b) / (1 + (n * b).sum(1))[:, None] * gap


def slab(f, mat, poly, layers):
    """Plate with cut edges: `layers` are (how far drawn in, how high)."""
    loft(f, mat, [np.column_stack([drawn_in(poly, gap), np.full(len(poly), z)]) for gap, z in layers])


def squared(r, cut=0.1):
    """A square about the origin with its corners rounded."""
    a = np.radians(np.linspace(0, 90, 6))
    return [(sx * (r - cut) + cut * math.cos(q + t), sy * (r - cut) + cut * math.sin(q + t))
            for sx, sy, t in ((1, 1, 0), (-1, 1, TAU / 4), (-1, -1, TAU / 2), (1, -1, TAU * 3 / 4)) for q in a]


def carapace(f, long, high):
    """The pattern of a tortoise on a flat side, x along and y up: one plate of six sides in the middle and what is left of its neighbors around it.
    They are green on a gilt ground, which is all that shows between them."""
    a, b, c, d = long / 2, high / 2, 0.36 * long / 2.4, 0.6
    f.block("gilt", (long, high, 0.05), (0, 0, 0.0))
    layers = [(0.022, 0.02), (0.022, 0.06), (0.06, 0.1)]
    slab(f, "green2", [(-2 * c, 0), (-c, -d), (c, -d), (2 * c, 0), (c, d), (-c, d)], layers)
    slab(f, "green3", drawn_in([(-2 * c, 0), (-c, -d), (c, -d), (2 * c, 0), (c, d), (-c, d)], 0.13), [(0, 0.09), (0, 0.13), (0.04, 0.16)])
    for s in (1, -1):
        slab(f, "green", [(-c, s * b), (c, s * b), (c, s * d), (-c, s * d)][::-s], layers)
        for t in (1, -1):
            poly = [(t * 2 * c, 0), (t * a, 0), (t * a, s * b), (t * c, s * b), (t * c, s * d)]
            slab(f, "green", poly[::s * t], layers)


def strongroom(f, scute, p):
    """The case, open before, with two shelves of what people bring."""
    mid, long, tall = (FORE + BACK) / 2, BACK - FORE, TALL - LOW
    for s in (-1, 1):
        f.block("green", (long, 0.2, tall), (mid, s * (STOUT - 0.1), (LOW + TALL) / 2), bevel=0.03)
        with f.frame(move(mid, s * STOUT, (LOW + TALL) / 2), turn("z", 0 if s < 0 else 180), turn("x", 90)):
            carapace(f, long - 0.36, tall - 0.34)
        with f.frame(move(mid, s * (STOUT + 0.17), (LOW + TALL) / 2 + 0.04), turn("x", 90)):  # a ring to lift it by
            f.lathe("brass", [(0.1, -0.1), (0.1, 0.03), (0.06, 0.06), (0.02, 0.06)], 16)
            with f.frame(move(0, -0.2, 0.02)):
                f.ring("brass", 0.2, 0.038, segs=28, thin=10)
        for x in (FORE + 0.09, BACK - 0.09):
            f.rivets("rivet", [(x, s * (STOUT + 0.005), z) for z in np.linspace(LOW + 0.14, TALL - 0.14, 6)], 0.042, (0, s, 0))
    f.block("green", (0.2, 2 * STOUT, tall), (BACK - 0.08, 0, (LOW + TALL) / 2), bevel=0.03)
    # Foot and cornice, in steps
    for z, out, h, mat in ((LOW - 0.02, 0.07, 0.14, "green2"), (LOW + 0.075, 0.035, 0.05, "gilt"), (TALL - 0.02, 0.04, 0.06, "gilt"),
                           (TALL + 0.06, 0.1, 0.12, "green2"),
                           (TALL + 0.15, 0.02, 0.08, "green3")):
        f.block(mat, (long + 2 * out, 2 * (STOUT + out), h), (mid, 0, z), bevel=0.025)
    for x in (FORE + 0.06, BACK - 0.06):
        for s in (-1, 1):
            f.ball("brass", (x, s * (STOUT - 0.08), TALL + 0.3), 0.13, 16)
    # The frame of the door, and the room behind it
    with f.frame(move(*WAY) @ FRONT):
        for a in (0, 90, 180, 270):
            with f.frame(turn("z", a)):
                f.beam("steel", (1.06, -1.06, 0.02), (1.06, 1.06, 0.02), 0.2, 0.16, up=(1, 0, 0), bevel=0.02)
                for q in (-0.62, 0.0, 0.62):
                    f.block("brass", (0.1, 0.22, 0.1), (1.05, q, 0.13), bevel=0.02)
        f.block("maw", (1.9, 1.9, 0.06), (0, 0, -0.9))
        for y in (-0.97, -0.08):
            f.block("green3", (1.9, 0.07, 0.8), (0, y, -0.5), bevel=0.01)
        left = 1 - min(p["spill"] * 1.6, 1.0)
        for i in range(12):
            x, row = -0.68 + 0.27 * (i % 6), i // 6
            there = left > (i * 0.618) % 1 or left == 1
            with f.frame(move(x, (0.17, -0.72)[row], -0.34 - 0.06 * (i % 2)), scale(1.0 if there else NONE)):
                f.block("notes", (0.22, 0.42, 0.3), bevel=0.01)
                f.block("band", (0.235, 0.09, 0.315), (0, 0, 0))
    oiler(f, p["can"])
    key(f, p["tail"])


def oiler(f, off):
    x, y, z, tilt = off
    with f.frame(move(1.0 + x, -0.34 + y, TALL + 0.19 + z), turn("z", 190), turn("y", tilt)):
        f.lathe("can", [(0.03, 0.0), (0.27, 0.0), (0.29, 0.03), (0.29, 0.2), (0.27, 0.24), (0.09, 0.46), (0.08, 0.56), (0.03, 0.57)], 28, crease=40)
        f.lathe("brass", [(0.285, 0.1), (0.3, 0.11), (0.3, 0.14), (0.285, 0.15)], 28)
        f.tube("brass", curve([(0.0, 0, 0.5), (0.05, 0, 0.7), (0.2, 0, 0.86), (0.42, 0, 0.98)], 16), [0.055, 0.045, 0.034, 0.024], 10)
        f.tube("can", curve([(-0.24, 0, 0.12), (-0.44, 0, 0.2), (-0.42, 0, 0.42), (-0.12, 0, 0.42)], 16), 0.032, 8)


def square_door(f, face, p):
    """In the frame of the round one. Three bolts on every side."""
    slab(f, "steel", squared(0.8), [(0.02, -0.46), (0, -0.44), (0, -0.32)])
    slab(f, "steel", squared(0.87), [(0.0, -0.33), (0, -0.18)])
    slab(f, "green2", squared(DOOR), [(0.02, -0.2), (0, -0.18), (0, 0.07), (0.03, 0.1)])
    slab(f, "gilt", squared(0.8, 0.14), [(0, 0.09), (0, 0.125)])
    slab(f, "panel", squared(0.765, 0.13), [(0, 0.11), (0, 0.145), (0.02, 0.155)])
    for i in range(BOLTS):
        with f.frame(turn("z", 90 * (i // 3))):
            y, out = (i % 3 - 1) * 0.62, DOOR + p["bolts"][i]
            f.rod("bolt", (out - 0.42, y, -0.05), (out, y, -0.05), 0.085, segs=14)
            with f.frame(aim((DOOR - 0.01, y, -0.05), (1, 0, 0))):
                f.lathe("brass", [(0.1, -0.02), (0.125, -0.01), (0.125, 0.03), (0.09, 0.04)], 14, crease=50)
            f.rivets("rivet", [(0.875, (i % 3 - 1) * 0.8 + 0.04, 0.1)], 0.034)
    face(f, p)


def teller(f, p):
    """Two dials under one straight bar, the handle with three arms for a nose, and the slot where one pays in for a mouth."""
    for k, s in ((0, 1), (1, -1)):
        with f.frame(move(s * 0.36, 0.2, 0.15), scale(1.14)):
            dial(f, p["dials"][k], p["look"], p["lids"][k], s)
    with f.frame(move(0, 0.56 - 0.1 * p["brow"], 0.24), turn("z", 5 * p["brow"])):
        f.block("green2", (1.32, 0.13, 0.18), (0, 0, 0), bevel=0.03)
        f.block("gilt", (1.36, 0.035, 0.2), (0, -0.07, 0))
    with f.frame(move(0, -0.13, 0.15)), f.turning("z", p["wheel"] * 5 / 3):  # an arm moves up where the wheel of the bank moves up a spoke
        f.lathe("brass", [(0.15, 0.0), (0.15, 0.05), (0.09, 0.08), (0.08, 0.22), (0.12, 0.24), (0.12, 0.3), (0.05, 0.34), (0.01, 0.34)], 22,
                crease=40)
        for i in range(3):
            a = math.radians(90 + 120 * i)
            d = v(math.cos(a), math.sin(a), 0.0)
            f.rod("steel", d * 0.06 + v(0, 0, 0.26), d * 0.25 + v(0, 0, 0.26), 0.036, 0.03, segs=10)
            f.ball("brass", d * 0.27 + v(0, 0, 0.26), 0.068, 12)
    m, g = 0.07 * p["mouth"], 0.035 + 0.13 * max(p["gape"], 0.0)
    x = np.linspace(-0.4, 0.4, 13)
    mid = -0.55 + m * (2 * (x / 0.4) ** 2 - 1)
    half = g * np.sqrt(np.maximum(1 - (x / 0.42) ** 4, 0.02))
    f.plate("pupil", [*zip(x, mid - half), *zip(x[::-1], (mid + half)[::-1])], 0.03, 0.165)
    lips = np.vstack([np.column_stack([x, mid - half]), np.column_stack([x[::-1], (mid + half)[::-1]])])
    f.tube("brass", np.column_stack([np.vstack([lips, lips[:1]]), np.full(27, 0.17)]), 0.038, 10, up=(0, 0, 1), caps=False)


def bundle(f):
    """Bank notes, as they come from the counter."""
    f.block("notes", (0.32, 0.17, 0.1), (0, 0, 0), bevel=0.008)
    f.block("band", (0.075, 0.18, 0.11), (0, 0, 0))


def savings(f, p):
    """Bundles run out like coin; loose notes go up with the first of them and come down as leaves do."""
    coins(f, p, bundle)
    t = p["spill"]
    for i in range(10):
        u = (i * 0.618) % 1
        start = 0.04 + 0.05 * i
        q = min(max((t - start) / (0.95 - start), 0.0), 1.0)
        rise = 1 - (1 - min(q / 0.35, 1.0)) ** 2
        end = v(-2.7 + 3.1 * u, -0.8 - 0.62 * ((i * 0.38) % 1), 0.03 + 0.012 * i)
        end[2] += float(height(end[0], end[1]))
        top = v(-1.9 + 1.6 * u, -0.7, 2.5 + 1.1 * ((i * 0.77) % 1))
        a = v(-1.0, -0.2, 1.2)
        drop = max((q - 0.35) / 0.65, 0.0)
        at = a + (top - a) * rise if q < 0.35 else top + (end - top) * drop
        air = math.sin(math.pi * q)
        at = at + v(0.4, 0.0, 0.1) * math.sin(9 * q + 2 * i) * air
        m = move(*at) @ turn("z", 40 * i + 120 * air) @ turn("x", 50 * math.sin(11 * q + i) * air) @ turn("y", 40 * math.cos(10 * q + 2 * i) * air)
        m = m @ scale(1.0 if q > 0 else NONE)
        with f.passing(m, lit=DAY @ m):
            f.plate("notes", [(-0.24, -0.12), (0.24, -0.12), (0.24, 0.12), (-0.24, 0.12)], 0.014)
            f.plate("green3", [(0.08 * math.cos(k * TAU / 14), 0.08 * math.sin(k * TAU / 14)) for k in range(14)], 0.022)


START_SAFE = {**START, **SAFE, "mouth": -0.75}


def safe_clip(base, i, poses, **fixed):
    if i == 0 or i == poses[-1][0] and base is not fall:
        return START_SAFE
    out = {**START_SAFE, **base(i), **play(i, START_SAFE, poses), **fixed}
    x, z, up = out["body"]
    return {**out, "body": (x, max(z, -0.25), up)}


def safe_idle(i):
    return {**idle(i), **SAFE, "mouth": -0.75, "gape": 0.1 * (1 - math.cos(i / 24 * TAU))}


def safe_hit(i):
    """The door slams, and the can jumps."""
    return safe_clip(hit, i, [(0, {}), (1, dict(brow=1.0, can=(0.0, 0.0, 0.34, -14.0), mouth=-1.4)),
                              (2, dict(brow=1.3, can=(0.03, 0.0, 0.42, -22.0), mouth=-1.5)),
                              (3, dict(brow=1.2, can=(0.05, 0.0, 0.0, 12.0), mouth=-1.4)),
                              (4, dict(brow=1.0, can=(0.05, 0.0, 0.05, -7.0), mouth=-1.3)),
                              (5, dict(brow=0.6, can=(0.03, 0.0, 0.0, 4.0))), (6, dict(brow=-0.3)), (7, {})])


def safe_strike(i):
    more = [(0, {}), (1, dict(brow=0.6)), (3, dict(brow=1.3, mouth=-1.4)), (4, dict(brow=1.4, mouth=-1.4, can=(0.0, 0.0, 0.0, -6.0))),
            (5, dict(brow=1.2, gape=0.3, can=(0.0, 0.0, 0.0, 8.0))), (6, dict(brow=0.8, gape=0.8, mouth=-0.6, can=(0.0, 0.0, 0.1, 10.0))),
            (7, dict(brow=0.9, gape=1.0, mouth=0.2, can=(0.02, 0.0, 0.26, -14.0))),
            (8, dict(brow=0.8, gape=0.7, mouth=0.4, can=(0.02, 0.0, 0.14, -18.0))),
            (9, dict(brow=0.6, gape=0.4, mouth=0.2, can=(0.02, 0.0, 0.0, 8.0))), (10, dict(brow=0.4, gape=0.2, can=(0.01, 0.0, 0.0, -4.0))),
            (11, dict(brow=0.1)), (13, {})]
    out = thrown(i, safe_clip(strike, i, more), START_SAFE)
    if i == 7:  # its corners reach further than a round door
        out["neck"] = (out["neck"][0] + 0.05, *out["neck"][1:])
    return {**out, "burst": (-4.5, -1.2, 2.95, 0.7, 78.0)} if i == 7 else out


def safe_fall(i):
    """The dials run wild, the door goes, the money leaves, and the can falls over."""
    more = [(0, {}), (1, dict(brow=-0.8, gape=0.4, can=(0.0, 0.0, 0.22, 16.0))), (2, dict(brow=-1.0, gape=0.2, can=(0.03, 0.0, 0.0, -10.0))),
            (3, dict(brow=-1.0, gape=0.5, can=(0.03, 0.0, 0.14, 12.0))), (4, dict(brow=-1.0, gape=0.3, can=(0.05, 0.0, 0.0, -8.0))),
            (5, dict(brow=-0.7, gape=0.0, can=(0.05, 0.0, 0.0, 0.0))), (6, dict(brow=-1.1, gape=0.7)), (7, dict(brow=-1.2, gape=1.0)),
            (9, dict(brow=-1.1, gape=0.8, can=(0.05, 0.0, 0.0, 0.0))), (11, dict(brow=-0.6, gape=0.5, can=(0.05, 0.0, 0.0, -20.0))),
            (12, dict(brow=-0.2, gape=0.3, can=(-0.04, 0.0, 0.12, -62.0))), (13, dict(brow=0.0, gape=0.2, can=(-0.12, 0.0, 0.28, -98.0))),
            (14, dict(brow=0.4, gape=0.12, can=(-0.12, 0.0, 0.32, -90.0))),
            (15, dict(brow=0.7, gape=0.08, mouth=-1.0, can=(-0.12, 0.0, 0.29, -94.0)))]
    out = safe_clip(fall, i, more)
    a, b, c = out["off"]  # it lies on a corner, so it needs more room below and before it than a round one
    return {**out, "off": (a * 0.3 + 0.1 * min(b / 1.3, 1.0), b, c + 0.13 * min(b / 1.3, 1.0))}


GREEN = {
    **{k: STUFFS[k] for k in ("enamel", "mark", "pupil", "glint", "gold", "bolt", "claw")},
    "green": stuff((74, 168, 104), (10, 52, 34), 1.0, 0.36),
    "green2": stuff((48, 128, 86), (8, 40, 30), 1.0, 0.42),
    "green3": stuff((126, 206, 134), (16, 66, 40), 1.0, 0.3),
    "panel": stuff((176, 230, 168), (22, 72, 44), 0.95, 0.24),
    "gilt": stuff((255, 214, 96), (104, 60, 8), 1.0, 0.1, 0.7),
    "steel": stuff((206, 214, 222), (40, 44, 58), 1.0, 0.36),
    "iron": stuff((130, 142, 150), (28, 34, 42), 1.0, 0.42),
    "rivet": stuff((255, 226, 140), (92, 56, 16), 0.9, 0.1, 0.7),
    "maw": stuff((30, 44, 44), (10, 18, 20), 1.0, 0.6),
    "lid": stuff((62, 148, 96), (8, 48, 32), 1.0, 0.34),
    "iris": stuff((236, 150, 40), (104, 48, 6), 1.0, 0.0, 0.8, True),
    "hide": stuff((52, 132, 92), (8, 40, 30), 1.0, 0.42),
    "can": stuff((224, 62, 48), (80, 12, 12), 1.0, 0.3),
    "notes": stuff((250, 246, 222), (72, 82, 66), 0.7, 0.2, 0.8),
    "band": stuff((226, 74, 60), (84, 16, 14), 1.0, 0.1, 0.7),
    "gold2": stuff((214, 218, 184), (66, 78, 58), 0.9, 0.4),
}
FOES["tortoise_safe"] = dict(make=functools.partial(tortoise, None, teller, hull=strongroom, gate=square_door, limb=stump, loot=savings, high=0.26,
                                                    stance=(((-0.55, -0.84), (1.4, -0.84), (-0.55, 0.84), (1.4, 0.84)),
                                                            ((-0.72, -1.2), (1.56, -1.12), (-0.72, 1.1), (1.56, 1.08))),
                                                    **SAFE),
                             clips=dict(idle=safe_idle, hit=safe_hit, strike=safe_strike, fall=safe_fall), room=(98, 40, 26), stuffs=GREEN, **VIEW)
