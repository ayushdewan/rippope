"""The Racking Cockerel: a brass tap is a cock, and here is a whole one. His body is the cask that is being racked, the great tap in its head his
neck, its plug his skull, its spout his beak and the red lever on it his comb; the little taps of the row are his tail. He struts on the stillage as
on a perch. When he has run dry he goes over and lies on it as a cask ought to, only with his feet up.

Everything of the bird is built as if he stood upright; `roll` then turns him over about the axis of the cask.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import UPRIGHT, spike
from kit import TAU, aim, curve, frames, move, scale, stuff, turn, unit, v
from steam import facing
from still import play, through, two_bones
from wraith import Wash, grid

VIEW = dict(yaw=28, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-5

LONG, FAT, THIN = 2.3, 1.02, 0.76  # the cask: how long, and its radius in the middle and at the ends
RAIL = 0.8  # how high the stillage is

REST = dict(
    body=(0.5, 0.0, 2.92),  # the middle of the cask
    pitch=33.0,  # how far the chest is up
    roll=0.0,
    head=(-1.0, 0.0, 4.64),  # where the plug sits on the neck
    neck=(0.62, 0.55),  # how far the pipe runs on straight, out of the cask and into the head
    crane=12.0,  # which way it comes into the head: degrees backward of the upright
    look=24.0,  # toward the viewer
    nod=-4.0,  # the beak up
    tilt=0.0,  # and the head on one side
    gape=4.0,
    lid=0.2,
    glance=(-0.3, 0.0),
    brow=0.0,
    valve=-34.0,  # turn of the comb. Shut, it shows its broad side to the light
    flop=0.0,  # how far the comb hangs over
    wattle=0.0,  # their swing
    ruff=0.0,  # how far his collar stands off
    wings=(0.0, 0.0),  # degrees that they are lifted: near, far
    tail=(0.0, 1.0),  # degrees that it is lifted, and how far spread
    feet=((-0.22, -0.46, RAIL), (1.0, 0.46, RAIL)),
    toes=(0.0, 0.0),
    curl=0.0,  # how far the claws are shut
    drip=0.0,
    hic=0.0,  # 0..1: one last drop that hops out of the beak when it points up
    jet=(0.0, 0.0),
    aim=(-3.3, 0.0, 2.85),  # where that lands
    song=0.0,  # 0..1 how far the crowing has got
    live=0.0,
)


def shown(yes):
    return scale(1.0 if yes else NONE)


def go(m, *q):
    return (m @ v(*q, 1))[:3]


# ---------------------------------------------------------------------------------------------------------------------
# The cask, and what is on it
# ---------------------------------------------------------------------------------------------------------------------
def girth(t):
    return THIN + (FAT - THIN) * (1 - (2 * t - 1) ** 2)


def cask(f):
    """Along z, the middle in the origin, the chest at the upper end."""
    boards = 18
    t = np.linspace(0, 1, 13)
    for i in range(boards):
        a = i / boards * TAU + 0.1
        c, s = math.cos(a), math.sin(a)
        r = girth(t) - 0.05
        path = np.stack([c * r, s * r, (t - 0.5) * LONG], 1)
        f.ribbon(("oak1", "oak2", "oak3")[(i * 5 + i // 4) % 3], path, 2 * math.tan(math.pi / boards) * girth(t) * 0.994, 0.1, side=(-s, c, 0))
    for t, wide in ((0.05, 0.17), (0.2, 0.15), (0.36, 0.15), (0.64, 0.15), (0.8, 0.15), (0.95, 0.17)):
        lo, hi = girth(t - wide / 2 / LONG), girth(t + wide / 2 / LONG)
        z = (t - 0.5) * LONG
        f.lathe("hoop", [(lo - 0.02, z - wide / 2), (lo + 0.045, z - wide / 2), (hi + 0.045, z + wide / 2), (hi - 0.02, z + wide / 2)], 44, crease=30)
    # The heads, of planks
    for end in (-1, 1):
        r = THIN - 0.06
        for k in range(5):
            y0, y1 = (k / 5 * 2 - 1) * r * 0.998, ((k + 1) / 5 * 2 - 1) * r * 0.998
            ys = np.linspace(y0, y1, 7)
            x = np.sqrt(np.maximum(r * r - ys * ys, 0.0001))
            f.plate("oak3" if k % 2 else "oak1", [*zip(ys, x), *zip(ys[::-1], -x[::-1])], 0.06, end * (LONG / 2 - 0.09))
    # The bung is on top of a cask that lies as it should
    with f.frame(turn("z", 180), move(FAT - 0.03, 0, 0), turn("y", 90)):
        f.lathe("cork", [(0.02, 0.0), (0.17, 0.0), (0.15, 0.13), (0.02, 0.14)], 20)


def wing(f, lift, s):
    """A cask head hung from a hinge and sawn into feathers behind: planks held by two irons. Its frame is that of the cask; `s` is the side."""
    with f.frame(move(0.52, s * 0.95, 0.26), turn("z", -s * lift), turn("x", -90 * s)):
        # Now x is up and z out of the cask; y runs forward along it on the near side and backward on the far one
        for k in range(4):
            x0, x1 = -0.27 * k, -0.27 * (k + 1) + 0.014
            mid, half = (x0 + x1) / 2, (x0 - x1) / 2
            front = lambda x: 0.66 * math.sqrt(max(1 - ((x + 0.5) / 0.74) ** 2, 0.02))
            back = -(1.42 - 0.24 * k)
            tip = [(mid - half * math.sin(q), back + 0.2 - 0.3 * math.cos(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 9)]
            line = [(x1, front(x1)), (mid, front(mid)), (x0, front(x0)), *tip]
            f.plate("feather" if k % 2 else "feather2", [(x, y * -s) for x, y in line], 0.1, 0.03 + 0.02 * (3 - k))
        for y in (0.3, -0.36):
            f.beam("hoop", (0.02, y * -s, 0.13), (-1.0, y * -s, 0.12), 0.13, 0.05)
            f.rivets("gilt", [(x, y * -s, 0.16) for x in (-0.14, -0.5, -0.88)], 0.055)
        f.rod("brass", (0.02, -0.6, 0.0), (0.02, 0.6, 0.0), 0.08, segs=12)


PIPES = 7


def tail(f, p, root):
    """Taps on swan necks, green with age as a cockerel's tail feathers are."""
    lift, spread = p["tail"]
    f.ball("brass", root, (0.34, 0.42, 0.36), 20)
    for i in range(PIPES):
        u = i / (PIPES - 1)
        a0 = math.radians(104 + lift - 84 * u * spread)
        bend = math.radians(168 - 46 * u)
        long = 3.15 - 1.35 * u
        side = (0.0, -0.9, 0.9, -0.5, 0.55, -1.0, 0.2)[i] * 0.34
        k = 30
        t = np.linspace(0, 1, k)
        a = a0 - bend * t**1.35
        step = long / (k - 1)
        x, z = np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * step)]), np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * step)])
        path = np.stack([x, side * (0.35 + 0.9 * t), z], 1) + root + v(0.12, 0, 0.05)
        mat = ("green", "green2", "copper", "green", "green2", "copper", "green")[i]
        f.tube(mat, path, [0.115, 0.13, 0.13, 0.105, 0.09], 14, up=(0, 1, 0))
        fr = frames(path)
        for j in (9, 20):
            with f.frame(fr[j]):
                f.lathe("gilt", [(0.11, -0.05), (0.165, -0.04), (0.165, 0.04), (0.11, 0.05)], 16)
        # The tap at its end: plug, cross key, nozzle
        with f.frame(fr[-1]):
            f.lathe("brass",
                    [(0.08, -0.12), (0.15, -0.08), (0.17, 0.0), (0.15, 0.08), (0.09, 0.14), (0.09, 0.24), (0.14, 0.32), (0.13, 0.35), (0.06, 0.35)],
                    18)
            f.lathe("hole", [(0.1, 0.352), (0.01, 0.352)], 14)
            out = fr[-1][:3, :3].T @ v(1, 0, 0.35)
            out = unit(out - v(0, 0, 1) * out[2])
            f.rod("brass", (0, 0, 0), out * 0.26, 0.05, segs=10)
            c = out * 0.27
            across = unit(np.cross(out, v(0, 0, 1)))
            f.tube("comb", [c - across * 0.17, c, c + across * 0.17], [0.075, 0.045, 0.075], 10)


def leg(f, hip, foot, tip, curl, s, bones=(1.0, 1.06)):
    foot = v(*foot) + v(0, 0, 0.13)
    knee = two_bones(hip, foot, *bones)
    # A thigh like a turned bung, a shank of brass pipe with a spur on it
    d = unit(knee - hip)
    n = np.linalg.norm(knee - hip)
    with f.frame(aim(hip, d)):
        f.lathe("oak3", [(0.05, -0.1), (0.36, -0.06), (0.4, 0.12), (0.33, 0.4), (0.2, 0.62), (0.05, 0.64)], 26)
        for z, r in ((0.08, 0.405), (0.42, 0.33)):
            f.lathe("hoop", [(r - 0.03, z - 0.05), (r + 0.02, z - 0.045), (r + 0.01, z + 0.045), (r - 0.04, z + 0.05)], 26)
        f.lathe("leg", [(0.13, 0.55), (0.12, n)], 14)
    f.ball("brass", knee, 0.17, 16)
    f.tube("leg", curve([knee, (knee + foot) / 2, foot], 12), [0.12, 0.1, 0.11], 14)
    d = unit(foot - knee)
    for t in (0.25, 0.5, 0.75):
        with f.frame(aim(knee + (foot - knee) * t, d)):
            f.lathe("gilt", [(0.09, -0.03), (0.135, -0.025), (0.135, 0.025), (0.09, 0.03)], 14)
    q = knee + (foot - knee) * 0.62
    spike(f, "steel", q + v(0.05, 0, 0), q + v(0.42, -s * 0.05, 0.16), 0.07, (0, 0, -0.06), segs=10)
    with f.frame(move(*foot), turn("y", tip)):
        f.ball("leg", (0, 0, 0), (0.16, 0.16, 0.13), 14)
        for a, long in ((-34, 0.5), (0, 0.6), (34, 0.5), (180, 0.36)):
            with f.frame(turn("z", a)):
                k = math.radians(8 + 80 * curl)
                mid = v(-long * 0.55, 0, 0.06)
                end = mid + v(-math.cos(k), 0, -math.sin(k)) * long * 0.5
                f.tube("leg", curve([(0, 0, 0), mid, end], 12), [0.1, 0.095, 0.075], 10)
                w = unit(end - mid)
                spike(f, "steel", end - w * 0.03, end + w * 0.16 + v(0, 0, -0.06), 0.07, segs=8)


# ---------------------------------------------------------------------------------------------------------------------
# Neck and head: the great tap
# ---------------------------------------------------------------------------------------------------------------------
def collar(f, mat, way, j0, j1, r0, r1, ruff, points):
    """One ring of hackles: a skirt of sheet brass round the neck, cut into points."""
    cols, rows = points * 4 + 1, 6
    a = np.linspace(0, TAU, cols)
    saw = np.abs(((a / TAU * points) % 1.0) * 2 - 1)
    out = []
    for t in np.linspace(0, 1, rows):
        j = np.clip(j0 + (j1 - j0) * t * (0.72 + 0.42 * saw * t), 0, len(way) - 1.001)
        r = (r0 + (r1 - r0) * t**0.8) * (1 + ruff * t)
        k = j.astype(int)
        w = (j - k)[:, None]
        lerp = lambda c: np.array([way[q][:3, c] for q in k]) * (1 - w) + np.array([way[q + 1][:3, c] for q in k]) * w
        out.append(lerp(3) + lerp(0) * (r * np.cos(a))[:, None] + lerp(1) * (r * np.sin(a))[:, None])
    return grid(f, mat, np.array(out), np.linspace(0, 0.5, rows)[:, None], a[None, :] * (r0 + r1) / 2, 1.0)


def comb(f, p):
    """The lever of the tap. x is along the head, backward, y across it and z up."""
    lobes = ((-0.38, 0.2, 0.13), (-0.2, 0.4, 0.14), (0.04, 0.54, 0.15), (0.3, 0.5, 0.15), (0.54, 0.34, 0.14))
    line = [(-0.5, 0.02)]
    for x, z, r in lobes:
        line += [(x + 0.02 - r * 0.95, z - 0.1), *((x + r * math.cos(a), z + r * math.sin(a)) for a in np.radians(np.linspace(168, 12, 7))),
                 (x + r * 0.95, z - 0.12)]
    line += [(0.62, 0.02), (0.4, -0.08), (-0.3, -0.08)]
    with f.frame(turn("x", 70 * p["flop"]), scale(1.1), UPRIGHT):
        f.plate("comb", line, 0.17)
        f.plate("comb2", [(-0.34, 0.03), (-0.2, 0.2), (0.04, 0.3), (0.3, 0.28), (0.48, 0.14), (0.44, 0.02)], 0.2)
        f.lathe("gilt", [(0.02, -0.13), (0.07, -0.13), (0.07, 0.13), (0.02, 0.13)], 14)


def eye(f, p, s):
    """On the side of the plug: red enamel, a ring of brass, and a stare."""
    way = unit(v(-0.6, s * 0.86, 0.12))
    m = np.eye(4)
    m[:3, 2] = way
    m[:3, 0] = unit(np.cross((0, 0, 1), way))
    m[:3, 1] = np.cross(m[:3, 2], m[:3, 0])
    m[:3, 3] = v(-0.12, 0, 0.36) + way * 0.36
    ahead = -1 if s < 0 else 1  # which way along x of this frame the beak is
    with f.frame(m):
        f.lathe("comb", [(0.36, -0.06), (0.35, 0.03), (0.3, 0.07), (0.1, 0.08)], 28)
        f.lathe("gilt", [(0.24, 0.05), (0.285, 0.07), (0.285, 0.13), (0.245, 0.15)], 28)
        f.lathe("white", [(0.25, 0.1), (0.2, 0.15), (0.1, 0.175), (0.01, 0.18)], 26, crease=80)
        gx, gy = p["glance"]
        circle = lambda x, y, r, z, mat: f.plate(mat, [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, TAU, 21)[:-1]], 0.015, z)
        x, y = -gx * ahead * 0.11, gy * 0.09
        circle(x, y, 0.115, 0.195, "pupil")
        circle(x - 0.035, y + 0.045, 0.035, 0.21, "white")
        # The lid comes down, the lower one up to meet it
        shut = min(max(p["lid"], 0.0), 1.0)
        a = math.pi * shut * 0.62
        q = np.linspace(-1, 1, 15) * max(a, 0.02) + math.pi / 2
        f.plate("lid", [(0.262 * math.cos(t), 0.262 * math.sin(t)) for t in q], 0.05, 0.215)
        low, wide = 0.262 * math.cos(max(a, 0.02)), 0.262 * math.sin(max(a, 0.02))
        f.plate("pupil", [(-wide, low - 0.02), (wide, low - 0.02), (wide, low + 0.02), (-wide, low + 0.02)], 0.05, 0.225)
        # Brow
        with f.frame(move(-ahead * 0.07, 0.24, 0.2), turn("z", -ahead * (16 + p["brow"]))):
            f.block("gilt", (0.6, 0.16, 0.2), bevel=0.05)


def head(f, p):
    """The plug of the tap in the origin; it looks along -x."""
    f.lathe("brass",
            [(0.05, -0.2), (0.3, -0.2), (0.34, -0.14), (0.34, -0.06), (0.4, 0.02), (0.45, 0.2), (0.45, 0.42), (0.38, 0.62), (0.24, 0.72),
             (0.17, 0.74), (0.17, 0.82), (0.05, 0.82)], 34)
    f.lathe("gilt", [(0.3, -0.19), (0.37, -0.17), (0.37, -0.07), (0.3, -0.05)], 30)
    with f.frame(move(0, 0, 0.8), turn("z", p["valve"])):
        comb(f, p)
    for s in (-1, 1):
        eye(f, p, s)
    g = p["gape"]
    # The spout, hooked, with a lip to hang a pail on
    with f.frame(move(-0.36, 0, 0.24), turn("y", g * 0.4)):
        path = curve([(0.1, 0, 0.03), (-0.34, 0, 0.09), (-0.72, 0, 0.02), (-0.96, 0, -0.14), (-1.07, 0, -0.32)], 26)
        f.tube("beak", path, [0.27, 0.255, 0.21, 0.165, 0.15], 22)
        fr = frames(path)
        for j, r in ((4, 0.275), (22, 0.175)):
            with f.frame(fr[j]):
                f.lathe("gilt", [(r - 0.04, -0.045), (r + 0.03, -0.04), (r + 0.03, 0.04), (r - 0.04, 0.045)], 22)
        with f.frame(fr[-1]):
            f.lathe("gilt", [(0.12, -0.05), (0.2, -0.04), (0.2, 0.03), (0.14, 0.05), (0.11, 0.02)], 22)
            f.lathe("hole", [(0.14, 0.03), (0.01, 0.03)], 18)
        for s in (-1, 1):
            f.ball("hole", (-0.42, s * 0.2, 0.16), (0.055, 0.03, 0.03), 10)
    f.ball("maw", (-0.42, 0, 0.1), (0.24, 0.2, 0.15), 16)
    with f.frame(move(-0.34, 0, 0.02), turn("y", -g * 0.6)):
        f.tube("beak", curve([(0.08, 0, 0.0), (-0.3, 0, -0.03), (-0.56, 0, 0.0)], 14), [0.19, 0.16, 0.05], 16, flat=0.72, up=(0, 0, 1))
        f.block("maw", (0.4, 0.2, 0.03), (-0.2, 0, 0.1))
        # Wattles: washers of red leather
        for s in (-1, 1):
            with f.frame(move(-0.1, s * 0.12, -0.08), turn("y", -g * -0.6 + p["wattle"]), turn("x", s * 10)):
                f.tube("comb", [(0, 0, 0.05), (0, 0, -0.16), (0, 0, -0.34), (0, 0, -0.46)], [0.06, 0.13, 0.17, 0.05], 16, flat=0.55, up=(0, 1, 0))
                f.lathe("gilt", [(0.05, -0.05), (0.1, -0.04), (0.1, 0.03), (0.05, 0.04)], 12)
    return go(move(-0.36, 0, 0.24) @ turn("y", g * 0.4), -1.1, 0, -0.38)


# ---------------------------------------------------------------------------------------------------------------------
# What he stands on, and what runs
# ---------------------------------------------------------------------------------------------------------------------
PAIL = v(-2.05, -0.8, 0.0)


def stillage(f):
    for y in (-0.46, 0.46):
        f.beam("pale", (-0.95, y, RAIL - 0.12), (2.05, y, RAIL - 0.12), 0.24, 0.24, bevel=0.03)
        for x in (-0.62, 1.7):
            f.beam("pale2", (x, y, RAIL - 0.24), (x + (0.16 if x > 0 else -0.16), y * 1.5, 0.0), 0.2, 0.2, up=(1, 0, 0), bevel=0.025)
        for x in (-0.6, 1.68):  # chocks that keep a cask from rolling
            f.block("pale2", (0.22, 0.2, 0.16), (x, y, RAIL + 0.07), 0.02, taper=(0.5, 1))
    for x in (-0.62, 1.7):
        f.beam("pale2", (x, -0.62, RAIL - 0.33), (x, 0.62, RAIL - 0.33), 0.16, 0.16, bevel=0.02)
    f.rod("hoop", (-0.7, -0.54, 0.3), (1.78, -0.54, 0.3), 0.045, segs=10)


def pail(f):
    with f.frame(move(*PAIL)):
        f.lathe("copper", [(0.05, 0.0), (0.27, 0.0), (0.3, 0.05), (0.37, 0.46), (0.4, 0.5), (0.36, 0.5)], 30)
        f.lathe("foam", [(0.35, 0.44), (0.3, 0.52), (0.16, 0.55), (0.02, 0.56)], 26, crease=80)
        for z, r in ((0.12, 0.305), (0.38, 0.355)):
            f.lathe("hoop", [(r - 0.02, z - 0.04), (r + 0.025, z - 0.035), (r + 0.035, z + 0.035), (r - 0.01, z + 0.04)], 28)
        f.tube("hoop",
               curve([(0.37, 0, 0.46), (0.42, -0.16, 0.24), (0.3, -0.36, 0.16), (-0.06, -0.44, 0.13), (-0.3, -0.28, 0.24), (-0.37, 0, 0.46)], 22),
               0.028, 8)


def drop(f, t, tip):
    """One drop: it gathers at the beak, falls and is gone in the pail. `t` runs from 0 to 1."""
    gather, fly = min(t / 0.55, 1.0), max((t - 0.55) / 0.25, 0.0)
    floor = 0.5 if np.linalg.norm((tip - PAIL)[:2]) < 0.75 else 0.05
    where = tip - v(0, 0, 0.05 + 0.08 * gather)
    if fly:
        where = where + v(0, 0, (floor - where[2]) * min(fly, 1.0) ** 2)
    with f.frame(move(*where), scale(0.055 + 0.085 * gather if 0.05 < t < 0.8 else NONE)):
        f.lathe("ale", [(0.01, -1), (0.7, -0.7), (1, 0), (0.62, 0.8), (0.1, 1.9 if fly else 1.5)], 14, crease=170)
    k = (t - 0.8) / 0.18
    for a in (0.3, 2.0, 3.3, 5.0):
        h = 0.36 * math.sin(math.pi * min(max(k, 0.0), 1.0))
        f.ball("foam", (tip[0] + math.cos(a) * (0.1 + 0.26 * k), tip[1] + math.sin(a) * (0.1 + 0.2 * k), floor + 0.05 + h),
               0.055 if 0 < k < 1 else NONE, 8)


def spit(f, p, tip):
    """A jet of ale, thicker in lumps, that bursts into foam where it lands (`jet` ends beyond 1)."""
    a, b = p["jet"]
    on = b - a > 0.02
    end = v(*p["aim"])
    way = lambda t: tip + (end - tip) * t + v(0, 0, 0.9 * t * (1 - t))
    ts = np.linspace(a, min(b, 1.0), 24) if on else np.linspace(0, 1, 24)
    r = [(0.17 + 0.13 * t) * (1 + 0.2 * math.sin(t * 24 - 9 * b)) * min(1.0, 0.45 + 6 * (t - a) + (a <= 0)) for t in ts]
    with f.named("ale"), f.frame(move(*tip), shown(on), move(*-tip)):
        f.tube("ale", [way(t) for t in ts], r, 14)
        f.tube("shine", [way(t) + v(0, -0.12, 0.06) for t in ts[2:-2]], [0.01, 0.04, 0.03, 0.04, 0.01], 8)
        for t, up, q in ((0.3, 0.26, 0.05), (0.62, -0.28, 0.07), (0.85, 0.3, 0.06)):
            f.ball("ale", way(t) + v(0, 0, up), q if a < t < b - 0.05 else NONE, 10)
    k = max(b, 1.0) - 1.0
    burst = on and b >= 1.0
    with f.frame(move(*end), shown(burst)):
        for g, long in ((-125, 0.5), (-70, 0.42), (-25, 0.5), (25, 0.72), (70, 0.62), (112, 0.5), (155, 0.3)):
            d = v(math.cos(math.radians(g)), 0, math.sin(math.radians(g)))
            fly = d * long * (0.62 + 2.6 * k) + v(0, -0.1, -3.0 * k * k)
            f.ball("foam", fly, 0.23 * (1 - 1.2 * k), 12)
            f.ball("ale", fly * 1.5, 0.09 * (1 - 1.1 * k), 8)


def song(f, p, at_, nod):
    """Cock-a-doodle-doo: three strokes that run out of the beak."""
    k = p["song"]
    with f.frame(move(*at_), SHEET, turn("z", 180 - nod)), f.turning("z", 0):
        for i in range(3):
            r = 0.22 + 0.23 * i + 0.25 * k
            wide = 0.075 * math.sin(math.pi * min(max(k * 1.5 - 0.2 * i, 0.0), 1.0))
            a = np.linspace(-0.55, 0.55, 15)
            w = max(wide, 0.01) / 2 * np.cos(a * 2.6)
            with f.frame(shown(wide > 0.01)):
                f.plate("sound", [*zip((r + w) * np.cos(a), (r + w) * np.sin(a)), *zip(((r - w) * np.cos(a))[::-1], ((r - w) * np.sin(a))[::-1])],
                        0.01, 0.0)


def cocks(**pose):
    p = {**REST, **pose}
    f = Wash()
    f.live = p["live"] > 0
    stillage(f)
    pail(f)
    mid = v(*p["body"])
    a = math.radians(p["pitch"])
    d = v(-math.cos(a), 0, math.sin(a))
    over = move(*mid) @ turn("x", p["roll"]) @ move(*-mid)
    trunk = aim(mid, d)
    top = v(*p["head"])
    crane = math.radians(p["crane"])
    up = v(math.sin(crane), 0, math.cos(crane))
    with f.frame(over):
        with f.frame(trunk):
            cask(f)
            for s, lift in zip((-1, 1), p["wings"]):
                wing(f, lift, s)
            # The flange that the tap is screwed to
            with f.frame(move(0, 0, LONG / 2 - 0.08)):
                f.lathe("gilt", [(0.05, 0.0), (0.56, 0.0), (0.56, 0.08), (0.42, 0.14), (0.34, 0.24)], 34)
                f.rivets("hoop", [(0.48 * math.cos(q), 0.48 * math.sin(q), 0.09) for q in np.linspace(0, TAU, 9)[:-1]], 0.05)
        chest = mid + d * (LONG / 2 - 0.05)
        way = curve([chest, chest + d * p["neck"][0], top - up * p["neck"][1], top - up * 0.12], 49)
        f.tube("brass", way, [0.4, 0.33, 0.3, 0.3], 26)
        fr = frames(way)
        for k, (j0, j1, r0, r1,
                mat) in enumerate(((17, 3, 0.45, 0.78, "amber"), (27, 12, 0.41, 0.68, "gilt"), (36, 21, 0.37, 0.59, "amber"),
                                   (45, 31, 0.33, 0.5, "gilt"))):
            collar(f, mat, fr, j0, j1, r0, r1, p["ruff"], 11)
        tail(f, p, go(trunk, 0.34, 0, -LONG / 2 + 0.1))
        for s, foot, tip in zip((-1, 1), p["feet"], p["toes"]):
            leg(f, go(trunk, -0.42, s * 0.52, -0.12), foot, tip, p["curl"], s)
        skull = move(*top) @ turn("z", p["look"]) @ turn("y", p["nod"]) @ turn("x", p["tilt"]) @ scale(1.12)
        with f.frame(skull):
            tip = head(f, p)
    tip = go(over @ skull, *tip)
    drop(f, p["drip"], tip)
    k = p["hic"]
    f.ball("ale", tip + v(-0.12 * k, 0, 0.1 + 1.1 * math.sin(math.pi * k)), (0.1, 0.1, 0.14) if 0 < k < 1 else NONE, 12)
    spit(f, p, tip)
    song(f, p, tip, p["nod"])
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def off(name, *by, base=REST):
    return tuple(a + b for a, b in zip(base[name], by))


def idle(i):
    """He struts on the spot, a foot at a time, the head going before every step, and a drop goes down to the pail."""
    w = i / 24 * TAU
    lift = lambda a, b: math.sin(math.pi * min(max((i - a) / (b - a), 0.0), 1.0)) ** 1.3
    near, far = lift(1, 10), lift(13, 22)
    (a, b, c), (d, e, g) = REST["feet"]
    poke = through([(0, 0.0), (4, 1.0), (9, -0.35), (12, 0.0), (16, 1.0), (21, -0.35), (24, 0.0)], i)
    late = through([(0, 0.0), (2, -0.2), (6, 1.0), (11, -0.3), (14, -0.2), (18, 1.0), (23, -0.3), (24, 0.0)], i)
    return dict(
        body=off("body", -0.04 * poke, 0.0, 0.045 * math.sin(2 * w)), pitch=REST["pitch"] + 1.6 * poke,
        head=off("head", -0.17 * poke, 0.0, 0.03 * poke), nod=REST["nod"] - 5 * poke, look=REST["look"] - 5 * poke,
        feet=((a - 0.14 * near, b, c + 0.48 * near), (d - 0.14 * far, e, g + 0.48 * far)), toes=(-24 * near, -24 * far), curl=0.0, wattle=9 * late,
        tail=(3 * late, 1.0 + 0.03 * late), wings=(3 * near, 3 * far), lid=REST["lid"] + {10: 0.5, 11: 0.8, 12: 0.4}.get(i, 0.0),
        gape=REST["gape"] + 3 * late, drip=i / 24,
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, lit as he then stands."""
    return {**START, **play(i, START, poses, **fixed), "live": 1.0 if i else 0.0}


def feet(near, far):
    return tuple(tuple(a + b for a, b in zip(p, q)) for p, q in zip(START["feet"], (near, far)))


def hit(i):
    """Up he goes with all his brass on end, and comes down on the rail again as if nothing had been."""
    burst = dict(body=off("body", 0.22, 0.0, 0.1), pitch=46.0, head=off("head", 0.42, 0.0, 0.0), crane=26.0, look=10.0, nod=26.0, gape=46.0, lid=0.0,
                 brow=-26.0, ruff=0.5, wings=(70.0, 60.0), tail=(16.0, 1.15), flop=-0.5, wattle=-40.0, feet=feet((0.0, 0.0, 0.0), (0.0, 0.0, 0.1)))
    air = dict(body=off("body", 0.2, 0.0, 0.3), pitch=38.0, head=off("head", 0.24, 0.0, 0.2), crane=16.0, look=20.0, nod=8.0, gape=30.0, lid=0.0,
               brow=-18.0, ruff=0.36, wings=(104.0, 92.0), tail=(6.0, 1.1), flop=0.4, wattle=30.0, feet=feet((0.06, 0.0, 0.42), (0.0, 0.0, 0.38)),
               curl=0.6)
    down = dict(body=off("body", 0.03, 0.0, -0.22), pitch=28.0, head=off("head", -0.1, 0.0, -0.28), nod=-14.0, gape=8.0, lid=0.35, brow=10.0,
                ruff=0.12, wings=(24.0, 20.0), tail=(-8.0, 0.95), flop=-0.12, wattle=-12.0)
    return act(i, [(0, {}), (1, burst), (3, air), (5, down), (7, {})], drip=0.0)


def strike(i):
    """He throws himself back and crows, the lever comes round, and then he pecks, with the whole pressure of the cask behind it."""
    crouch = dict(body=off("body", 0.06, 0.0, -0.18), pitch=36.0, head=off("head", 0.25, 0.0, -0.3), crane=20.0, nod=-16.0, lid=0.35, brow=12.0,
                  ruff=0.1, wings=(14.0, 12.0), tail=(-8.0, 0.95))
    crow = dict(body=off("body", 0.1, 0.0, -0.1), pitch=50.0, head=off("head", 0.42, 0.0, -0.14), crane=8.0, look=24.0, nod=34.0, gape=52.0, lid=0.62,
                brow=-6.0, ruff=0.34, wings=(84.0, 74.0), tail=(12.0, 1.12), wattle=16.0, valve=-60.0)
    full = {**crow, "head": off("head", 0.52, 0.0, -0.08), "nod": 42.0, "gape": 56.0, "wings": (98.0, 88.0), "wattle": 6.0}
    peck = dict(body=off("body", -0.02, 0.0, -0.3), pitch=12.0, head=off("head", -0.1, 0.0, -1.12), neck=(0.55, 0.35), crane=-40.0, look=8.0,
                nod=16.0, gape=44.0, lid=0.1, brow=16.0, ruff=0.08, wings=(56.0, 50.0), tail=(24.0, 1.08), wattle=-40.0, valve=56.0)
    hold = {**peck, "body": off("body", 0.03, 0.0, -0.3), "head": off("head", 0.03, 0.0, -1.06), "gape": 38.0, "ruff": 0.04, "wings": (40.0, 36.0),
            "wattle": 14.0, "tail": (18.0, 1.05)}
    back = dict(body=off("body", 0.02, 0.0, -0.06), pitch=30.0, head=off("head", 0.02, 0.0, -0.2), nod=-10.0, gape=8.0, brow=8.0, wings=(12.0, 10.0),
                tail=(-4.0, 1.0), wattle=-10.0, valve=-10.0)
    jet = {6: (0.0, 0.3), 7: (0.0, 1.02), 8: (0.0, 1.12), 9: (0.0, 1.2), 10: (0.45, 1.3)}.get(i, (0.0, 0.0))
    return act(i, [(0, {}), (2, crouch), (4, crow), (5, full), (7, peck), (9, hold), (11, back), (13, {})], jet=jet,
               song=(i - 2.6) / 3.6 if 2.6 < i < 6.2 else 0.0, drip=0.0)


LIES = RAIL + 0.97  # how high the middle of a cask is that lies on the stillage


def fall(i):
    """The jet gives out. He coughs, gets one drop, and it is his last: stiff as a post he goes over, and lies on the stillage as a cask ought to,
    with his feet in the air."""
    gush = dict(body=off("body", 0.12, 0.0, 0.02), pitch=40.0, head=off("head", 0.18, 0.0, 0.05), crane=18.0, nod=10.0, gape=48.0, lid=0.0,
                brow=-22.0, ruff=0.3, wings=(40.0, 34.0), wattle=-26.0, valve=56.0)
    dry = dict(body=off("body", -0.02, 0.0, -0.1), pitch=26.0, head=off("head", -0.3, 0.0, -0.55), crane=-20.0, nod=-16.0, gape=30.0, lid=0.1,
               glance=(-0.6, -0.8), brow=-24.0, wings=(10.0, 8.0), tail=(-14.0, 0.9), wattle=8.0, valve=56.0, flop=0.2)
    cough = {**dry, "body": off("body", -0.08, 0.0, -0.14), "head": off("head", -0.5, 0.0, -0.75), "gape": 50.0, "lid": 0.75, "ruff": 0.25,
             "wattle": -20.0, "wings": (26.0, 22.0)}
    stiff = dict(body=off("body", 0.02, 0.0, 0.12), pitch=40.0, head=off("head", 0.3, 0.0, 0.05), crane=14.0, look=16.0, nod=20.0, gape=22.0, lid=0.0,
                 glance=(0.2, 0.3), brow=-26.0, wings=(20.0, 18.0), tail=(6.0, 0.9), flop=0.5, ruff=0.1, curl=0.5, valve=56.0)
    x = START["body"][0]
    over = dict(body=(x - 0.25, 0.0, 3.05), pitch=20.0, roll=80.0, head=(-1.1, 0.0, 4.1), crane=-20.0, look=0.0, nod=14.0, gape=20.0, lid=0.0,
                brow=-26.0, wings=(70.0, 80.0), tail=(-30.0, 0.8), flop=0.9, feet=((0.1, -0.5, 1.35), (0.95, 0.5, 1.3)), curl=0.7, valve=56.0)
    lies = dict(body=(x, 0.0, LIES), pitch=0.0, roll=180.0, head=(-1.5, 0.0, LIES + 0.28), neck=(0.5, 0.25), crane=-46.0, look=-20.0, nod=8.0,
                gape=16.0, lid=1.0, brow=-20.0, wings=(118.0, 122.0), tail=(-6.0, 0.9), flop=1.25, wattle=0.0,
                feet=((-0.05, -0.55, LIES - 1.95), (0.85, 0.5, LIES - 1.8)), curl=0.85, valve=56.0)
    thud = {**lies, "body": (x, 0.0, LIES - 0.05), "head": (-1.5, 0.0, LIES + 0.5), "wings": (138.0, 140.0),
            "feet": ((-0.2, -0.75, LIES - 1.7), (1.05, 0.75, LIES - 1.6)), "lid": 0.3, "gape": 40.0, "curl": 0.2}
    bounce = {**lies, "body": (x, 0.0, LIES + 0.2), "roll": 186.0, "head": (-1.5, 0.0, LIES + 0.2), "wings": (96.0, 100.0), "lid": 0.7,
              "feet": ((0.0, -0.45, LIES - 1.7), (0.8, 0.45, LIES - 1.55)), "curl": 1.0}
    jet = {1: (0.0, 0.7), 2: (0.25, 0.9)}.get(i, (0.0, 0.0))
    p = act(i, [(0, {}), (1, gush), (3, dry), (4, cough), (6, stiff), (8, over), (10, thud), (11, bounce), (12, lies), (15, lies)], jet=jet, drip=0.0,
            hic=min(max((i - 11.6) / 3.2, 0.0), 1.0))
    p["aim"] = through([(0, REST["aim"]), (1, (-2.9, 0.0, 1.6)), (3, (-2.4, 0.0, 0.3)), (15, (-2.4, 0.0, 0.3))], i)
    if 4 <= i <= 7:
        p["drip"] = 0.52 + (i - 4) * 0.12
    return p


STUFFS = {
    "oak1": stuff((214, 150, 92), (72, 38, 18), 1.0, 0.45),
    "oak2": stuff((192, 126, 76), (66, 34, 18), 1.0, 0.48),
    "oak3": stuff((230, 170, 108), (76, 42, 20), 1.0, 0.42),
    "feather": stuff((255, 240, 200), (92, 58, 26), 1.0, 0.3),
    "feather2": stuff((255, 222, 164), (88, 52, 24), 1.0, 0.34),
    "pale": stuff((250, 218, 164), (92, 58, 30), 1.0, 0.36),
    "pale2": stuff((236, 196, 140), (88, 54, 28), 1.0, 0.4),
    "hoop": stuff((150, 158, 188), (28, 28, 48), 1.0, 0.45),
    "brass": stuff((240, 176, 70), (92, 48, 8), 1.0, 0.42),
    "amber": stuff((228, 138, 48), (92, 38, 8), 1.0, 0.36),
    "beak": stuff((255, 208, 92), (108, 58, 6), 1.0, 0.3),
    "leg": stuff((255, 206, 88), (108, 58, 6), 1.0, 0.3),
    "comb": stuff((226, 44, 46), (84, 8, 14), 1.0, 0.3),
    "comb2": stuff((250, 92, 76), (110, 14, 18), 1.0, 0.1),
    "green": stuff((44, 142, 116), (8, 44, 42), 1.0, 0.42),
    "green2": stuff((72, 116, 160), (12, 32, 58), 1.0, 0.42),
    "white": stuff((255, 250, 230), (90, 60, 40), 0.7, 0.0, 0.8, True),
    "pupil": stuff((30, 20, 28), (16, 10, 16), 1.6, 0.0, 0.6),
    "lid": stuff((236, 120, 96), (96, 26, 22), 1.0, 0.2),
    "cork": stuff((236, 180, 112), (92, 54, 24), 1.0, 0.45),
    "ale": stuff((228, 142, 52), (110, 48, 10), 1.0, 0.1, 0.8),
    "shine": stuff((255, 244, 206), (160, 110, 60), 0.8, 0.0, 0.3),
    "foam": stuff((255, 246, 222), (104, 72, 44), 0.7, 0.1, 0.8),
    "sound": stuff((255, 230, 150), (140, 90, 30), 1.0, 0.0, 0.4, True),
}

FOES = {"cocks": dict(make=cocks, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(40, 10, 16), stuffs=STUFFS, hand=["--glow", 0],
                      **VIEW)}
