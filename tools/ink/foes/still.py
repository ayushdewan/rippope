"""The pot still, awake: a copper bird that looks down its beak.

Its body is the pot, its crop the boil ball, its neck the swan neck of every still, its tail the pipes of the condenser and its wings the staves
of the worm tub. It stands on the irons of its own grate, with the fire between them. The comb is the wheel of the valve that holds the acid back.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, spike
from kit import TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp

VIEW = dict(yaw=30, raised=8)
SHEET = facing(**VIEW)

# How it stands when nothing happens. Every clip is a set of changes to this.
REST = dict(
    body=(0.42, 0.0, 2.0),  # the foot of the pot
    lean=13.0,  # of the pot, backward
    feet=((0.42, -0.86, 0.0), (-0.12, 0.86, 0.0)),  # near, far
    bones=(1.2, 1.35),
    toes=(0.0, 0.0),  # how far each foot is tipped up
    # The neck after it leaves the pot, down to the back of the head
    neck=((1.25, 4.7), (1.25, 5.4), (0.75, 6.05), (0.0, 6.1), (-0.5, 5.65), (-0.75, 5.2)),
    head=-22.0,  # nose down
    big=1.02,
    pipe=0.85,  # girth of the neck
    gape=5.0,
    valve=0.0,  # turn of the comb
    lid=0.42,  # how far the eye is shut
    lit=1.0,
    needle=40.0,
    level=0.5,  # of the liquor in the glass, 0..1
    bubble=0.0,  # 0..1, around once in a loop
    wing=0.0,  # 0 folded, 1 spread
    tail=6.0,  # degrees forward
    fan=1.0,
    plume=1.12,
    droop=0.0,  # degrees that the wings hang
    fire=1.0,  # of the grate
    drip=0.0,  # 0..1: growing at the beak, falling, splashing
    jet=(0.0, 0.0),  # which part of the way from the beak to the hero is under acid
    steam=(),  # (which of PUFFS, 0..1 of its life, size)
)


# Where steam comes out: how far it goes to the right and up in its life, which way it is blown, and how far before the machine it hangs. Those that
# are not named in a pose are there all the same, too small to see: every pose has the same solids.
PUFFS = dict(tail4=(0.3, 0.75, 24, 0.0), tail1=(0.35, 0.6, 14, 0.0), crop=(0.45, 0.5, 30, 0.2), seam=(0.5, 1.2, 40, 0.9), belt=(-0.5, 0.75, 120, 0.7), back=(0.6, 0.5, 20, 0.9), beak=(-0.35, 0.8, 110, 0.3), tail3=(0.35, 0.9, 40, 0.1), tail6=(0.2, 0.8, 60, 0.1), tail0=(0.4, 0.4, 5, 0.1))
EDGE = (-2.7, 4.6, 7.05)  # how far the sheet goes to the left, to the right and up; steam gathers there instead of being cut
NONE = 1e-4


def two_bones(hip, foot, a, b, back=1.0):
    """Where the joint of a leg is, with bones `a` and `b` long, bent backward."""
    d = foot - hip
    n = np.linalg.norm(d)
    n1 = min(n, (a + b) * 0.999)
    k = (a * a - b * b + n1 * n1) / (2 * n1)
    h = math.sqrt(max(a * a - k * k, 0.0))
    w = d / n
    side = v(1, 0, 0) * back - w * w[0] * back
    return hip + w * k + unit(side) * h


def flange(f, m, r, t=0.09, mat="brass", bolts=0):
    """Two plates bolted together around a pipe, in the frame `m`."""
    with f.frame(m):
        f.lathe(mat, [(r * 0.8, -t), (r * 1.0, -t), (r * 1.04, -t * 0.5), (r * 1.04, t * 0.5), (r * 1.0, t), (r * 0.8, t)], 26)
        for i in range(bolts):
            a = (i + 0.5) / bolts * TAU
            f.rivets("iron", [(math.cos(a) * r * 0.92, math.sin(a) * r * 0.92, t)], r * 0.1)


def drip(f, t, tip):
    """Acid gathers at the beak, falls and is gone on the floor. `t` runs from 0 to 1."""
    gather, drop, land = min(t / 0.5, 1.0), (t - 0.5) / 0.28, (t - 0.78) / 0.2
    if drop < 0:
        at, r, long = tip - v(0, 0, 0.1 * gather), 0.05 + 0.08 * gather, 0.5 * gather
    else:
        at, r, long = tip + v(0, 0, (0.12 - tip[2]) * min(drop, 1.0) ** 2), 0.13, 1.0
    with f.named("acid"):
        with f.frame(move(*at), scale(r if 0.04 < t < 0.78 else NONE)):
            f.lathe("acid", [(0, -1), (0.7, -0.7), (1, 0), (0.62, 0.7 + 0.5 * long), (0.01, 1.0 + 2.0 * long)], 14, crease=170)
        there = 0 <= land < 1
        k = min(max(land, 0.0), 1.0)
        r = 0.16 + 0.2 * k
        floor = v(tip[0], tip[1], 0.02)
        with f.frame(move(*floor), scale(1 if there else NONE)):
            f.lathe("acid", [(r, 0), (r * 0.8, 0.05 * (1 - k) + 0.01), (0, 0.06 * (1 - k) + 0.01)], 16, crease=170)
        for a in (0.5, 2.0, 3.6, 5.2):
            h = 0.42 * math.sin(math.pi * min(1.0, 0.2 + k * 0.8))
            f.ball("acid", floor + v(math.cos(a) * r * 1.3, math.sin(a) * r * 1.3, 0.03 + h), 0.055 * (1.2 - k) if there else NONE, 8)


HERO = v(-2.5, 0, 3.0)  # where the jet lands


def spit(f, span, at):
    """The jet: a rope of acid from the beak toward the hero, thicker in lumps, that bursts where it lands (`span` ends beyond 1)."""
    a, b = span
    on = b - a > 0.02
    burst = on and b >= 1.0
    way = lambda t: at + (HERO - at) * t + v(0, 0, 1.1 * t * (1 - t))
    ts = np.linspace(a, min(b, 1.0), 26) if on else np.linspace(0, 1, 26)
    r = [(0.09 + 0.09 * t) * (1 + 0.25 * math.sin(t * 27 - 9 * b)) * min(1.0, 0.35 + 6 * (t - a) + (a <= 0)) for t in ts]
    end = way(ts[-1])
    with f.named("acid"), f.frame(move(*at), scale(1 if on else NONE), move(*-at)):
        f.tube("acid", [way(t) for t in ts], r, 14)
        f.ball("acid", end, r[-1] * 1.25, 14)
        for t, up, q in ((0.3, 0.26, 0.05), (0.55, -0.3, 0.07), (0.8, 0.32, 0.06)):
            f.ball("acid", way(t) + v(0, 0, up), q if a < t < b - 0.05 else NONE, 10)
        # What is thrown back where it lands: tongues that shrink and drops that fly on and fall
        k = max(b, 1.0) - 1.0
        with f.frame(move(*end), scale(1 if burst else NONE)):
            for j, (g, long) in enumerate(((-118, 0.5), (-64, 0.42), (-20, 0.55), (28, 0.72), (74, 0.6), (112, 0.4))):
                d = v(math.cos(math.radians(g)), 0, math.sin(math.radians(g)))
                spike(f, "acid", d * 0.05, d * long * math.sin(math.pi * min(1.0, 0.3 + 1.7 * k)) + v(0, 0, 0.01), 0.12, segs=8)
                fly = d * (long + 2.2 * k * long) + v(0, 0, 0.12 - 7.0 * k * k)
                f.ball("acid", fly, 0.085 * (1 - 1.3 * k), 8)


# ---------------------------------------------------------------------------------------------------------------------
def pot(f, p):
    """In the frame of the pot, whose foot is at the origin."""
    f.lathe("copper", [(0, 0), (0.92, 0.0), (1.12, 0.1), (1.24, 0.34), (1.27, 0.6), (1.19, 0.9), (0.98, 1.17), (0.7, 1.38), (0.47, 1.55), (0.38, 1.68), (0.42, 1.76), (0.56, 1.86), (0.62, 2.02), (0.55, 2.2), (0.4, 2.33), (0.34, 2.42)], 48, crease=60)
    for z, r, t in ((0.36, 1.27, 0.075), (1.66, 0.42, 0.06), (2.4, 0.4, 0.07)):
        flange(f, move(0, 0, z), r, t)
    for i in range(26):
        a = i / 26 * TAU
        with f.frame(aim((math.cos(a) * 1.31, math.sin(a) * 1.31, 0.36), (math.cos(a), math.sin(a), 0))):
            f.lathe("iron", [(0.045, 0), (0.036, 0.03), (0, 0.04)], 8, crease=80)
    # The grate it carries under itself
    burns = 0 if p["fire"] > 0.66 else 1 if p["fire"] > 0.33 else 2
    for k, mat in enumerate(("ember", "coal", "hole")):
        with f.frame(scale(1 if k == burns else NONE)):
            f.lathe(mat, [(0, -0.4), (0.46, -0.4), (0.74, -0.2), (0.84, 0.0)], 28)
    for i in range(16):
        a = i / 16 * TAU
        c, s = math.cos(a), math.sin(a)
        f.tube("black", curve([(0.98 * c, 0.98 * s, 0.03), (0.86 * c, 0.86 * s, -0.24), (0.54 * c, 0.54 * s, -0.46)], 8), 0.045, 8)
    with f.frame(move(0, 0, 0.02)):
        f.ring("black", 0.98, 0.07)
    with f.frame(move(0, 0, -0.46)):
        f.lathe("black", [(0, -0.07), (0.5, -0.07), (0.6, 0), (0.5, 0.07), (0, 0.07)], 28)


def glass(f, p):
    """The window in the pot: liquor on the boil."""
    r = 0.4
    way = unit(v(-0.76, -0.64, 0.16))
    with f.frame(aim(v(0, 0, 0.78) + way * 1.2, way)):
        f.lathe("brass", [(r * 1.3, -0.12), (r * 1.34, 0.1), (r * 1.22, 0.17), (r * 1.02, 0.17), (r * 1.0, 0.06)], 32)
        for i in range(8):
            a = (i + 0.5) / 8 * TAU
            f.rivets("iron", [(math.cos(a) * r * 1.17, math.sin(a) * r * 1.17, 0.17)], 0.05)
        f.lathe("hole", [(r * 1.05, 0.03), (0, 0.03)], 32)
        # x of this frame is up, y is across
        top = (2 * p["level"] - 1) * r
        ys = np.linspace(-0.995, 0.995, 29) * r
        low = -np.sqrt(r * r - ys * ys)
        wave = top + 0.035 * np.sin(TAU * (p["bubble"] + (ys / r + 1) / 2)) * np.cos(ys / r * math.pi / 2)
        high = np.clip(wave, low, -low)
        k = len(ys)
        h = 0.06 if p["level"] > 0.04 else -0.05
        with f.turning("z", 0):  # throws no shadow on the back of the glass, which is seen when the liquor is gone
            f.add("acid", np.vstack([np.column_stack([low, ys, np.full(k, h)]), np.column_stack([high, ys, np.full(k, h)])]), [q for i in range(k - 1) for q in ((i, k + i, i + 1), (i + 1, k + i, k + i + 1))])
        for i, (y, size, off) in enumerate(((-0.17, 0.075, 0.0), (0.12, 0.1, 0.34), (-0.02, 0.06, 0.62), (0.2, 0.055, 0.8))):
            t = (p["bubble"] + off) % 1.0
            x = -r * 0.85 + t * (top + 0.1 + r * 0.85)
            seen = x * x + y * y < (r - size) ** 2 and p["level"] > 0.25
            s = size * (0.5 + 0.5 * t) * (1.0 if t < 0.94 else 1.25)
            with f.turning("z", 0):
                f.plate("glow", [(x + s * math.cos(q), y + s * math.sin(q)) for q in np.linspace(0, TAU, 15)[:-1]], 0.02, 0.075 if seen else -0.05)


def gauge(f, p, at, way, r=0.27):
    with f.frame(aim(at, way)):
        f.rod("brass", (0, 0, -0.3), (0, 0, 0), r * 0.35)
        f.lathe("brass", [(0, -0.05), (r * 1.2, -0.05), (r * 1.25, 0.05), (r * 1.12, 0.12), (r, 0.12), (r, 0.05)], 28)
        f.lathe("paper", [(r * 1.02, 0.05), (0, 0.05)], 28)
        with f.named("print"):
            for i in range(7):
                a = math.radians(-120 + 40 * i)
                c, s = math.cos(a), -math.sin(a)
                w = 0.024
                f.plate("hole", [(c * r * 0.68 - s * w, s * r * 0.68 + c * w), (c * r * 0.92 - s * w, s * r * 0.92 + c * w), (c * r * 0.92 + s * w, s * r * 0.92 - c * w), (c * r * 0.68 + s * w, s * r * 0.68 - c * w)], 0.01, 0.06)
        a = math.radians(p["needle"])
        c, s = math.cos(a), -math.sin(a)
        with f.turning("z", 0):  # its shadow would stay behind on the dial
            f.plate("lake", [(-c * r * 0.25 - s * 0.05, -s * r * 0.25 + c * 0.05), (c * r * 0.86, s * r * 0.86), (-c * r * 0.25 + s * 0.05, -s * r * 0.25 - c * 0.05)], 0.02, 0.085)
        f.lathe("iron", [(0.05, 0.08), (0.05, 0.115), (0, 0.12)], 10)


def tail(f, p):
    """Seven pipes of the condenser, from a box at the back of the pot, tied by a strap."""
    root = v(0.92, 0, 1.02)
    f.ball("brass", root + v(0.1, 0, 0.05), (0.36, 0.5, 0.36), 20)
    ties, mouths = [], []
    n = 7
    for i in range(n):
        u = i / (n - 1)
        a = math.radians(24 + p["tail"] + 72 * u * p["fan"])
        y = (0.42 - 0.84 * ((i * 3) % n) / (n - 1)) * 0.75
        long = p["plume"] * (1.75 + 0.75 * math.sin(math.pi * min(1.0, 0.25 + u * 0.8)))
        d, q = v(math.cos(a), 0, math.sin(a)), v(math.sin(a), 0, -math.cos(a))
        r0 = root + d * 0.25 + v(0, y * 0.6, 0)
        path = curve([r0, r0 + d * long * 0.4 - q * 0.1 + v(0, y * 0.3, 0), r0 + d * long * 0.78 - q * 0.02 + v(0, y * 0.7, 0), r0 + d * long + q * 0.34 + v(0, y * 0.9, 0)], 28)
        f.tube("copper2" if i % 2 else "copper", path, [0.115, 0.115, 0.125], 14)
        fr = frames(path)
        with f.frame(fr[-1]):
            f.lathe("brass", [(0.12, -0.16), (0.15, -0.14), (0.15, -0.06), (0.13, -0.03), (0.2, 0.1), (0.21, 0.13), (0.15, 0.13), (0.11, 0.0)], 18)
            f.lathe("hole", [(0.16, 0.06), (0, 0.06)], 16)
        with f.frame(fr[11]):
            f.lathe("brass", [(0.11, -0.05), (0.15, -0.05), (0.15, 0.05), (0.11, 0.05)], 16)
        ties.append(fr[11][:3, 3])
        mouths.append(fr[-1][:3, 3])
    f.tube("black", curve(ties, 30), 0.05, 8)
    return [(f.at @ v(*m, 1))[:3] for m in mouths]


def wing(f, p, s):
    """Staves of the worm tub on an iron pin, with a piece of their hoop."""
    n = 6
    w = p["wing"]
    root = v(0.42, s * 1.12, 1.0)
    f.rod("iron", root - v(0, s * 0.4, 0), root + v(0, s * 0.2, 0), 0.15)
    for i in range(n):
        u = i / (n - 1)
        a = math.radians((1 - w) * (2 + 30 * u) + w * (18 + 112 * u) - p["droop"])
        long = 1.55 + 0.5 * math.sin(math.pi * (0.2 + 0.6 * u))
        start = root + v(0, s * (0.03 + 0.03 * i), 0)
        along = unit(v(math.cos(a) * long, s * (w * 0.75 - 0.01), math.sin(a) * long))
        side = v(math.sin(a), 0, -math.cos(a))
        side = unit(side - along * along.dot(side))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = along, side, np.cross(along, side), start
        bow = 0.14 if np.cross(along, side)[1] * s > 0 else -0.14
        # Folded they lie in each other's shade; spread they are to be in the light
        with f.passing(m):
            path = curve([(0, 0, 0), (long * 0.55, 0, bow), (long, 0, 0)], 12)
            f.ribbon("oak", path, [0.2, 0.33, 0.3], 0.07, side=(0, 1, 0))
            for u0, u1 in ((0.5, 0.56), (0.86, 0.92)):
                f.ribbon("black", path, [0.21, 0.345, 0.315], 0.09, side=(0, 1, 0), span=(u0, u1))
    with f.frame(move(*(root + v(0, s * 0.2, 0))), turn("x", 90 * s)):
        f.lathe("brass", [(0, -0.08), (0.2, -0.08), (0.22, 0), (0.16, 0.08), (0, 0.1)] if s > 0 else [(0, -0.08), (0.2, -0.08), (0.22, 0), (0.16, 0.08), (0, 0.1)], 18)


def leg(f, p, hip, foot, tip, s):
    foot = v(*foot) + v(0, 0, 0.1)
    knee = two_bones(hip, foot, *p["bones"])
    with f.frame(move(*hip), turn("x", 90)):
        f.lathe("brass", [(0, -0.16), (0.24, -0.16), (0.27, 0), (0.24, 0.16), (0, 0.16)], 20)
    f.tube("black", curve([hip, (hip + knee) / 2 + v(-0.05, 0, 0.02), knee], 10), [0.22, 0.19, 0.12], 14)
    f.tube("iron", curve([knee, (knee + foot) / 2, foot], 10), [0.11, 0.08, 0.1], 12)
    f.ball("brass", knee, 0.16, 16)
    with f.frame(move(*foot), turn("y", tip)):
        f.ball("black", (0, 0, 0), (0.15, 0.14, 0.11), 14)
        for y in (-0.42, 0.0, 0.42):
            e = v(-0.5 - 0.12 * (y == 0), y, -0.03)
            f.tube("iron", curve([(0, 0, 0), e * 0.5 + v(0, 0, 0.1), e], 10), [0.09, 0.085, 0.07], 10)
            spike(f, "steel", e, e + v(-0.26, y * 0.35, -0.065), 0.075, (0, 0, 0.05), segs=10)
        spike(f, "steel", (0.04, 0, 0.0), (0.42, 0, -0.08), 0.085, (0, 0, 0.09), segs=10)


def comb(f, p):
    """The wheel of the valve."""
    with f.frame(move(0.1, 0, 0.66), turn("z", 14), turn("x", 90)), f.spinning("z", p["valve"]):
        f.ring("lake", 0.4, 0.065, segs=30)
        for i in range(10):
            a = (i + 0.5) / 10 * TAU
            f.ball("lake", (0.44 * math.cos(a), 0.44 * math.sin(a), 0), 0.075, 10)
        f.lathe("brass", [(0, -0.1), (0.11, -0.1), (0.11, 0.1), (0, 0.12)], 14)
        for i in range(5):
            a = i / 5 * TAU
            f.beam("lake", (0.05 * math.cos(a), 0.05 * math.sin(a), 0), (0.39 * math.cos(a), 0.39 * math.sin(a), 0), 0.085, 0.07)


def head(f, p, crest):
    """Looks along -x; the neck comes in from behind at the origin."""
    g = p["gape"]
    # Skull and comb
    f.ball("copper", (-0.22, 0, 0.04), (0.46, 0.33, 0.36), 26)
    flange(f, aim((0.06, 0, 0.03), (1, 0, 0.05)), 0.3, 0.06)
    f.rod("brass", (-0.04, 0, 0.25), (0.08, 0, 0.58), 0.09)
    crest(f, p)
    # Beak: a spout cut in two, its edges filed into teeth
    with f.frame(move(-0.42, 0, 0.0)):
        with f.frame(turn("y", g * 0.35)):
            f.tube("brass", curve([(0.12, 0, 0.12), (-0.4, 0, 0.15), (-0.95, 0, 0.07), (-1.34, 0, -0.1), (-1.44, 0, -0.27)], 26), [0.27, 0.23, 0.17, 0.12, 0.015], 18, flat=0.8)
            for s in (-1, 1):
                for i in range(6):
                    x = -0.22 - i * 0.165
                    y = s * np.interp(x, [-1.2, -0.2], [0.08, 0.2])
                    with f.frame(move(x, y, 0.02 - 0.05 * (i / 5) ** 2), UPRIGHT):
                        f.plate("steel", [(0.07, 0.04), (-0.07, 0.04), (0.0, -0.13)], 0.04)
            f.rod("hole", (-0.55, -0.16, 0.22), (-0.55, 0.16, 0.22), 0.045, segs=10)
        with f.frame(turn("y", -g * 0.65)):
            f.tube("brass", curve([(0.12, 0, -0.12), (-0.4, 0, -0.14), (-0.85, 0, -0.1), (-1.14, 0, -0.03)], 20), [0.19, 0.16, 0.1, 0.015], 16, flat=1.0)
            f.block("maw", (0.8, 0.2, 0.03), (-0.35, 0, -0.01))
        f.ball("maw", (0.02, 0, 0.0), (0.24, 0.2, 0.17), 16)
    # Eyes: sight glasses under a heavy brow
    for s in (-1, 1):
        with f.frame(aim((-0.36, s * 0.27, 0.12), (-0.25, s, 0.12))):
            f.lathe("brass", [(0.2, -0.08), (0.2, 0.05), (0.155, 0.08), (0.14, 0.04)], 22)
            f.lathe("hole", [(0.16, 0.035), (0, 0.035)], 20)
            on = 0.0 if p["lit"] > 0.5 else -0.08
            f.plate("fire", [(0.125 * math.cos(a), 0.125 * math.sin(a)) for a in np.linspace(0, TAU, 21)[:-1]], 0.02, 0.05 + on)
            f.plate("hole", [(0.1 * math.cos(a), 0.035 * math.sin(a)) for a in np.linspace(0, TAU, 17)[:-1]], 0.02, 0.066 + on)
            # The lid comes down from above: x of this frame is up
            a = math.acos(1 - 2 * min(max(p["lid"], 0.02), 0.98))
            f.plate("copper2", [(0.17 * math.cos(t), 0.17 * math.sin(t)) for t in np.linspace(-a, a, 15)], 0.05, 0.085)
        f.beam("iron", (-0.62, s * 0.3, 0.16), (-0.1, s * 0.36, 0.42), 0.12, 0.09, bevel=0.02)


def copper_pot(f, p):
    pot(f, p)
    glass(f, p)
    gauge(f, p, (-0.43, -0.42, 1.98), (-0.7, -0.75, 0.12))


def still(vessel=copper_pot, train=tail, crest=comb, collar=None, **change):
    """The bird. Another still has another vessel for a body, another tail and crest, and may have something around its neck."""
    p = {**REST, **change}
    f = Foe()
    at = move(*p["body"]) @ turn("y", p["lean"])
    with f.frame(at):
        vessel(f, p)
        mouths = train(f, p)
        for s in (-1, 1):
            wing(f, p, s)
    # Neck
    base = [(at @ v(0, 0, z, 1))[:3] for z in (2.36, 2.62)]
    way = curve([*base, *((x, 0.0, z) for x, z in p["neck"])], 60)
    g = p["pipe"]
    f.tube("copper", way, [0.35, 0.33 * g, 0.31 * g, 0.28 * g, 0.26 * g, 0.24 * g], 26)
    fr = frames(way)
    for k, r in ((14, 0.34), (28, 0.31), (42, 0.28)):
        flange(f, fr[k], r * g + 0.035, 0.055)
    if collar:
        collar(f, p, fr, g)
    end = way[-1]
    skull = move(*end) @ turn("y", p["head"]) @ scale(p["big"])
    with f.frame(skull):
        head(f, p, crest)
    for (i, s) in ((0, -1), (1, 1)):
        leg(f, p, (at @ v(0.0, s * 0.92, 0.1, 1))[:3], p["feet"][i], p["toes"][i], s)
    tip = (skull @ turn("y", p["gape"] * 0.35) @ v(-1.86, 0, -0.27, 1))[:3]
    drip(f, p["drip"], tip)
    spit(f, p["jet"], (skull @ v(-0.8, 0, -0.16, 1))[:3])
    places = dict(seam=(at @ v(0.2, -0.36, 1.62, 1))[:3], crop=(at @ v(0.35, -0.2, 2.45, 1))[:3], beak=(skull @ v(-1.5, 0, 0.1, 1))[:3], belt=(at @ v(-1.36, 0.1, 0.35, 1))[:3], back=(at @ v(0.9, -0.9, 0.5, 1))[:3])
    places.update({f"tail{k}": m for k, m in enumerate(mouths)})
    puffs = {k: (t, size) for k, t, size in p["steam"] if 0 < t < 1}
    for seed, (where, (right, up, lean, near)) in enumerate(PUFFS.items()):
        age, size = puffs.get(where, (0.0, 0.0))
        far = 1 - (1 - age) ** 1.7
        to = drift(SHEET, places[where], right * far, up * far) + SHEET[:3, 2] * near
        x, y, w, h = to @ SHEET[:3, 0], to @ SHEET[:3, 1], size * (1.1 + 0.85 * age), size * (1.4 - 0.7 * age)
        wisp(f, SHEET, drift(SHEET, to, min(max(x, EDGE[0] + w), EDGE[1] - w) - x, min(y, EDGE[2] - h) - y), size, age, seed=seed, lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# The glass still
# ---------------------------------------------------------------------------------------------------------------------
BULB, MIDDLE = 1.25, 1.12


def flask(f, p):
    """Blown in one piece: a round flask in a brass cradle over a spirit lamp. What is in it stays level however it leans."""
    with f.frame(move(0, 0, MIDDLE), turn("y", -p["lean"])):
        up = math.radians(-78 + 156 * min(max(p["level"] * 1.16, 0.0), 1.0))
        part = lambda a, b, r, n: [(max(math.cos(t) * r, 0.03), math.sin(t) * r) for t in np.linspace(a, b, n)]
        f.lathe("liquor", part(-math.pi / 2 + 0.03, up, BULB, 18), 48, crease=170)
        # The light is that of where the glass is now: it follows the liquor down, and would take the shadow of the window along
        with f.turning("z", 0):
            f.lathe("copper", part(up, math.pi / 2 - 0.03, BULB, 18), 48, crease=170)
        x, z = math.cos(up) * BULB, math.sin(up) * BULB
        f.lathe("liquor2", [(x * 0.97, z - 0.04), (x * 1.012, z), (x * 0.97, z + 0.04)], 48, crease=170)
        # It boils: bubbles go up on the side one sees and burst at the top
        for a, size, off in ((-150, 0.09, 0.0), (-122, 0.12, 0.34), (-98, 0.08, 0.62), (-70, 0.1, 0.15), (-134, 0.07, 0.8), (-84, 0.12, 0.5)):
            t = (p["bubble"] + off) % 1.0
            h = -0.8 * BULB + (z + 0.74 * BULB) * t
            r = math.sqrt(max(BULB * BULB - h * h, 0.01))
            big = size * (0.45 + 0.55 * t) * (1.0 if t < 0.95 else 1.3) if p["level"] > 0.25 else NONE
            n = v(math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, h)
            with f.turning("z", 0), f.frame(aim(n, n)):
                f.lathe("froth", [(big, 0.0), (big * 0.75, big * 0.35), (big * 0.2, big * 0.5)], 14, crease=170)
        # The window of the room, mirrored in the glass
        for a, b, low, high in ((-158, -140, 0.42, 0.98), (-135, -128, 0.5, 0.95)):
            way = [v(math.cos(math.radians(q)) * math.cos(e), math.sin(math.radians(q)) * math.cos(e), math.sin(e)) * BULB * 1.008 for e in np.linspace(low, high, 9) for q in (a, b)]
            f.add("shine", way, [c for k in range(8) for c in ((2 * k, 2 * k + 1, 2 * k + 2), (2 * k + 1, 2 * k + 3, 2 * k + 2))])
        # It does not survive the fall
        on = lambda a, e: v(math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e))) * BULB * 1.005
        with f.frame(scale(1 if p["fire"] < 0.45 else NONE)):
            for line in (((-172, 62), (-150, 44), (-156, 30), (-128, 12), (-134, -4), (-112, -24)), ((-156, 30), (-176, 18), (-172, 4)), ((-128, 12), (-108, 22), (-100, 14), (-78, 28)), ((-150, 44), (-124, 50), (-112, 42))):
                for (a, e), (b, g) in zip(line, line[1:]):
                    f.tube("hole", [on(a + (b - a) * t, e + (g - e) * t) for t in np.linspace(0, 1, 5)], 0.022, 6)
    f.lathe("copper", [(0.5, 2.17), (0.4, 2.27), (0.35, 2.34), (0.34, 2.42)], 30, crease=170)
    flange(f, move(0, 0, 2.36), 0.42, 0.08)
    # The cradle
    with f.frame(move(0, 0, 0.36)):
        f.lathe("brass", [(1.0, -0.1), (1.1, -0.1), (1.14, 0.0), (1.1, 0.1), (1.0, 0.1)], 40)
    for i in range(20):
        a = i / 20 * TAU
        with f.frame(aim((math.cos(a) * 1.13, math.sin(a) * 1.13, 0.36), (math.cos(a), math.sin(a), 0))):
            f.lathe("iron", [(0.05, 0), (0.04, 0.035), (0, 0.045)], 8, crease=80)
    for i in range(8):
        a = (i + 0.5) / 8 * TAU
        c, s = math.cos(a), math.sin(a)
        f.tube("brass", curve([(1.08 * c, 1.08 * s, 0.32), (0.92 * c, 0.92 * s, 0.05), (0.6 * c, 0.6 * s, -0.16)], 8), 0.05, 8)
    burns = 0 if p["fire"] > 0.66 else 1 if p["fire"] > 0.33 else 2
    f.lathe("brass", [(0.05, -0.5), (0.34, -0.5), (0.5, -0.38), (0.5, -0.26), (0.62, -0.18), (0.62, -0.12), (0.05, -0.12)], 28)
    for k, mat in enumerate(("fire", "ember", "hole")):
        with f.frame(scale(1 if k == burns else NONE)):
            for i in range(9):
                a = i / 9 * TAU
                spike(f, mat, (0.52 * math.cos(a), 0.52 * math.sin(a), -0.14), (0.46 * math.cos(a), 0.46 * math.sin(a), 0.12 + 0.05 * (i % 2)), 0.1, segs=8)


def folds(w):
    """A filter is folded all round, and the folds open toward its edge."""
    k = np.clip((w[:, 2] - 0.6) / 0.24, 0, 1)
    r = 1 + 0.11 * k * np.cos(11 * np.arctan2(w[:, 1], w[:, 0]))
    return w * np.stack([r, r, np.ones(len(w))], 1)


def funnels(f, p):
    """The tail: glass funnels in a fan, each with a filter of folded paper."""
    root = v(0.96, 0, 1.12)
    f.ball("brass", root + v(0.12, 0, 0), (0.34, 0.46, 0.34), 20)
    mouths = []
    for i in range(5):
        u = i / 4
        a = math.radians(14 + p["tail"] + 86 * u * p["fan"])
        y = (0.0, -0.4, 0.34, -0.3, 0.12)[i]
        long = p["plume"] * (1.0 + 0.42 * math.sin(math.pi * min(1.0, 0.2 + u * 0.8)))
        d, q = v(math.cos(a), 0, math.sin(a)), v(math.sin(a), 0, -math.cos(a))
        r0 = root + d * 0.25 + v(0, y * 0.5, 0)
        path = curve([r0, r0 + d * long * 0.5 - q * 0.08 + v(0, y * 0.5, 0), r0 + d * long + q * 0.08 + v(0, y, 0)], 20)
        f.tube("copper2", path, [0.1, 0.09, 0.1], 12)
        with f.frame(frames(path)[-1]):
            f.lathe("brass", [(0.09, -0.16), (0.14, -0.14), (0.14, -0.02), (0.1, 0.0)], 16)
            f.lathe("copper", [(0.1, -0.02), (0.13, 0.08), (0.45, 0.62), (0.5, 0.66), (0.5, 0.71), (0.45, 0.71)], 28)
            with f.shaped(folds):
                f.lathe("filter", [(0.4, 0.6), (0.52, 0.86), (0.49, 0.86), (0.1, 0.3)], 66)
            f.lathe("liquor", [(0.37, 0.66), (0.03, 0.66)], 24)
            mouths.append((f.at @ v(0, 0, 0.8, 1))[:3])
    return [mouths[k] for k in (0, 1, 1, 2, 3, 3, 4)]


def stopper(f, p):
    """Cut glass, as on a bottle that costs more than what is in it."""
    with f.frame(move(0.04, 0, 0.6), turn("y", 8)):
        f.lathe("brass", [(0.12, -0.06), (0.2, -0.04), (0.2, 0.05), (0.12, 0.07)], 18)
        with f.spinning("z", p["valve"]):
            f.lathe("gem", [(0.1, 0.06), (0.4, 0.42), (0.27, 0.74), (0.02, 0.76)], 6, smooth=False, crease=10)


def coil(f, p, fr, g):
    """What it makes runs down around its neck, for all to see."""
    way = []
    for k, q in enumerate(np.linspace(15.5, 41, 150)):
        m, n = fr[int(q)], fr[min(int(q) + 1, len(fr) - 1)]
        a, r = k / 150 * 7 * TAU, float(np.interp(q, [14, 42], [0.36, 0.29])) * g
        way.append((m @ v(math.cos(a) * r, math.sin(a) * r, 0, 1))[:3] + (n[:3, 3] - m[:3, 3]) * (q - int(q)))
    f.tube("liquor", way, 0.055, 8)


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def through(keys, i):
    """The value at frame `i` on a smooth way through `keys`, a list of (frame, number or nested tuples)."""
    if isinstance(keys[0][1], tuple):
        return tuple(through([(k, q[n]) for k, q in keys], i) for n in range(len(keys[0][1])))
    if i <= keys[0][0]:
        return keys[0][1]
    for n in range(len(keys) - 1):
        (a, p), (b, q) = keys[n : n + 2]
        if i <= b:
            # No overshoot of its own: where a value turns around, it is level
            def slope(m):
                if m == 0 or m == len(keys) - 1:
                    return 0.0
                (x, u), (y, w), (z, e) = keys[m - 1 : m + 2]
                d0, d1 = (w - u) / (y - x), (e - w) / (z - y)
                return 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)

            t, h = (i - a) / (b - a), b - a
            return (2 * t**3 - 3 * t**2 + 1) * p + (t**3 - 2 * t**2 + t) * h * slope(n) + (3 * t**2 - 2 * t**3) * q + (t**3 - t**2) * h * slope(n + 1)
    return keys[-1][1]


def play(i, start, poses, **fixed):
    """The pose at frame `i`; `poses` are (frame, changes to the pose `start`)."""
    names = {k for _, c in poses for k in c}
    return {**{k: through([(n, c.get(k, start[k])) for n, c in poses], i) for k in names}, **fixed}


def shift(points, *by):
    return tuple(tuple(a + b for a, b in zip(p, q)) for p, q in zip(points, by))


def breath(phase):
    """The puffs of a quiet still. At `phase` 0 and 1 they are the same, so every clip can start and end with them."""
    return tuple((where, (phase + off) % 1.0, size) for where, off, size in (("tail4", 0.05, 0.36), ("tail1", 0.55, 0.3), ("crop", 0.3, 0.3)))


def idle(i):
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.7), math.sin(w - 1.4)
    x, y, z = REST["body"]
    lift = 0.035 * s
    neck = [(a + 0.03 * k / 5 * later, b + lift + 0.035 * k / 5 * late) for k, (a, b) in enumerate(REST["neck"])]
    return dict(
        body=(x, y, z + lift), lean=REST["lean"] + 0.5 * late, neck=tuple(neck), head=REST["head"] + 1.6 * later, gape=REST["gape"] + 0.8 * late,
        needle=REST["needle"] + 7 * s + 4 * math.sin(5 * w) + 3 * math.sin(7 * w + 1), bubble=i / 24, valve=1.6 * math.sin(3 * w), tail=REST["tail"] + 0.9 * later, fan=1 + 0.012 * late,
        wing=0.012 * (1 + late), lid=REST["lid"] + 0.05 * later, drip=i / 24, steam=breath(i / 24),
    )


START = {**REST, **idle(0)}


def hit(i):
    """It rings like a bell: the pot is knocked back, the neck whips after it, steam bursts from the seams and the needle hits its stop."""
    n, (x, y, z) = START["neck"], START["body"]
    back = dict(body=(x + 0.16, y, z - 0.26), lean=START["lean"] + 10, neck=shift(n, (0.35, -0.32), (0.62, -0.35), (0.8, -0.36), (0.72, -0.26), (0.45, -0.18), (0.1, -0.3)), head=12.0, gape=30.0, lid=0.05, needle=118.0, valve=-50.0, tail=12.0, fan=0.86, wing=0.4)
    over = dict(body=(x + 0.1, y, z - 0.12), lean=START["lean"] + 5, neck=shift(n, (0.24, -0.14), (0.45, -0.16), (0.68, -0.2), (0.8, -0.14), (0.78, -0.04), (0.72, 0.05)), head=20.0, gape=20.0, lid=0.1, needle=90.0, valve=-70.0, tail=-3.0, fan=0.98, wing=0.26)
    fore = dict(body=(x - 0.06, y, z + 0.02), lean=START["lean"] - 3, neck=shift(n, (-0.1, 0.0), (-0.14, 0.0), (-0.18, -0.02), (-0.18, -0.05), (-0.15, -0.08), (-0.12, -0.1)), head=-30.0, gape=3.0, lid=0.6, needle=22.0, valve=-20.0, tail=9.0, fan=0.97, wing=0.08)
    burst = (("seam", i / 6, 0.72), ("belt", (i - 0.4) / 6, 0.6), ("back", (i - 0.6) / 6, 0.52))
    return play(i, START, [(0, {}), (1, back), (3, over), (5, fore), (7, {})], bubble=i / 7 * 2, steam=breath(i / 7) + burst, drip=0.0)


def strike(i):
    """It steps back and rears, wheel spinning open and needle climbing, then throws its head forward and spits."""
    n, (x, y, z) = START["neck"], START["body"]
    near, far = START["feet"]
    sink = dict(body=(x + 0.08, y, z - 0.34), lean=START["lean"] + 3, neck=shift(n, (0.12, -0.38), (0.2, -0.55), (0.25, -0.68), (0.22, -0.68), (0.15, -0.6), (0.05, -0.55)), head=-34.0, gape=3.0, lid=0.62, needle=70.0, valve=-90.0, tail=12.0, fan=0.9, wing=0.12)
    rear = dict(body=(x + 0.14, y, z - 0.12), lean=START["lean"] + 11, neck=((1.6, 4.45), (2.05, 4.85), (2.2, 5.4), (1.85, 5.78), (1.3, 5.78), (0.82, 5.6)), head=18.0, gape=10.0, lid=0.2, needle=112.0, valve=-400.0, tail=8.0, fan=0.85, wing=0.9, feet=(near, (far[0] - 0.05, far[1], 0.5)), toes=(0.0, 24.0))
    spew = dict(body=(x + 0.22, y, z - 0.42), lean=START["lean"] - 3, neck=((1.2, 4.3), (1.5, 4.72), (1.5, 5.2), (1.12, 5.45), (0.66, 5.38), (0.3, 5.15)), head=-20.0, gape=48.0, lid=0.3, needle=125.0, valve=-640.0, tail=16.0, fan=1.05, wing=1.0, feet=(near, (far[0] - 0.42, far[1], 0.0)))
    hold = {**spew, "neck": shift(spew["neck"], (0.05, 0.02), (0.08, 0.03), (0.12, 0.03), (0.14, 0.03), (0.14, 0.02), (0.14, 0.02)), "gape": 42.0, "valve": -700.0, "needle": 80.0, "tail": 11.0}
    jet = {6: (0.0, 0.45), 7: (0.0, 1.0), 8: (0.0, 1.12), 9: (0.0, 1.2), 10: (0.4, 1.28), 11: (0.84, 1.36)}.get(i, (0.0, 0.0))
    puff = (("seam", (i - 5) / 7, 0.66), ("tail3", (i - 5) / 6, 0.55), ("tail6", (i - 5.5) / 6, 0.5), ("tail0", (i - 6) / 6, 0.45))
    return play(i, START, [(0, {}), (2, sink), (5, rear), (7, spew), (9, hold), (13, dict(valve=-720.0))], jet=jet, bubble=i / 13 * 3, steam=breath(i / 13) + puff, drip=0.0)


def fall(i):
    """The liquor runs out, the fire goes dark, and what stood up by its pressure hangs."""
    n, (x, y, z) = START["neck"], START["body"]
    near, far = START["feet"]
    jolt = dict(body=(x + 0.12, y, z - 0.12), lean=START["lean"] + 8, neck=shift(n, (0.25, -0.15), (0.42, -0.2), (0.6, -0.24), (0.68, -0.18), (0.6, -0.05), (0.45, 0.1)), head=24.0, gape=34.0, lid=0.0, needle=125.0, tail=8.0, fan=0.9, wing=0.6, valve=60.0)
    sway = dict(body=(x + 0.1, y, z - 0.45), lean=4.0, neck=((0.95, 4.2), (0.95, 4.8), (0.55, 5.35), (-0.1, 5.45), (-0.65, 5.1), (-1.0, 4.65)), head=-24.0, gape=16.0, lid=0.55, needle=20.0, level=0.3, tail=-8.0, fan=0.8, wing=0.45, droop=14.0, valve=140.0, fire=0.8)
    drop_ = dict(body=(x + 0.08, y, 0.72), lean=-7.0, neck=((0.5, 3.35), (0.3, 3.95), (-0.2, 4.1), (-0.72, 3.7), (-1.05, 3.0), (-1.2, 2.3)), head=-52.0, gape=10.0, lid=0.85, needle=-90.0, level=0.08, tail=-52.0, fan=0.72, wing=0.42, droop=30.0, valve=190.0, feet=((near[0] + 0.75, near[1] - 0.2, 0.0), (far[0] - 0.4, far[1] + 0.25, 0.0)), fire=0.5)
    rebound = {**drop_, "body": (x + 0.08, y, 0.86), "neck": ((0.48, 3.4), (0.25, 3.92), (-0.28, 3.95), (-0.78, 3.4), (-1.02, 2.55), (-1.12, 1.75)), "head": -66.0, "gape": 20.0, "lid": 0.95, "needle": -122.0, "level": 0.0, "tail": -46.0, "fire": 0.3, "valve": 200.0}
    down = {**rebound, "body": (x + 0.08, y, 0.68), "neck": ((0.45, 3.2), (0.2, 3.68), (-0.36, 3.62), (-0.88, 3.0), (-1.1, 2.12), (-1.14, 1.3)), "head": -26.0, "gape": 24.0, "tail": -58.0, "wing": 0.36, "droop": 36.0, "fire": 0.0}
    puff = (("beak", (i - 1) / 5, 0.5), ("seam", (i - 7) / 8, 0.8), ("belt", (i - 7) / 7, 0.62), ("back", (i - 7.4) / 7.6, 0.56))
    return play(i, START, [(0, {}), (2, jolt), (5, sway), (8, drop_), (10, rebound), (13, down), (15, down)], lit=1.0 if i < 8 else 0.0, bubble=min(i, 8) / 8, steam=tuple(q for q in breath(i / 15) if q[1] > i / 15) + puff, drip=0.0)


FOES = {
    "still": dict(make=still, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), **VIEW, room=(36, 36, 30)),
    "still_glass": dict(make=functools.partial(still, flask, funnels, stopper, coil), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), **VIEW, room=(36, 36, 30), stuffs={
        "copper": stuff((186, 232, 228), (20, 66, 76), 1.0, 0.3),
        "copper2": stuff((140, 208, 212), (16, 58, 68), 1.0, 0.35),
        "liquor": stuff((232, 86, 146), (88, 10, 50), 1.0, 0.3),
        "liquor2": stuff((255, 176, 206), (120, 30, 76), 1.0, 0.0, 0.7),
        "froth": stuff((255, 206, 224), (130, 36, 84), 1.0, 0.0, 0.7),
        "shine": stuff((255, 255, 250), (120, 170, 176), 0.4, 0.0, 0.0),
        "filter": stuff((255, 246, 222), (92, 72, 56), 0.8, 0.15),
        "gem": stuff((190, 170, 246), (44, 26, 96), 1.0, 0.25),
        "oak": stuff((255, 240, 214), (92, 72, 56), 0.9, 0.2),
        "acid": stuff((240, 98, 156), (100, 10, 56), 1.0, 0.1, 0.8, True)}),
}
