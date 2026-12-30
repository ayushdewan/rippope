"""The quill-pig, as a porcupine was once called: a writing desk that wants to be left alone. The slope is its face, with two china inkwells for
eyes, whose brass lids are the eyelids, and a penholder for a snout; the drawer under it is the mouth. The tambour that shuts the desk is its
back, sixty pens stand in it with their nibs out, and it runs on castors.

What stands in its back is exchanged by a function: `pig(PEN, **pose)`, where `PEN(f, k, long)` draws number `k` in a frame whose z points outward.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT
from kit import TAU, Foe, aim, apply, curve, move, scale, stuff, turn, unit, v
from steam import facing
from still import play

VIEW = dict(yaw=36, raised=10)
SHEET = facing(**VIEW)
EYE = SHEET[:3, 2]  # toward the viewer, at rest
NONE = 1e-4
_c, _s = math.cos(math.radians(VIEW["yaw"])), math.sin(math.radians(VIEW["yaw"]))
RIGHT, DEEP = v(_c, -_s, 0), v(_s, _c, 0)


def seen(right, deep, up=0.0):
    """A place in the hall by how far it is to the right on the picture, how far from the viewer, and how high."""
    return RIGHT * right + DEEP * deep + v(0, 0, up)


# The case, the slope before it and the tambour behind
BACK, SIDE, LOW, HIGH = 1.62, 1.08, 0.72, 1.34
CHIN, BROW = v(-1.72, 0, HIGH), v(-0.5, 0, 2.3)
SLATS = 9
DROPS = 12

REST = dict(
    at=(0.0, 0.0, 0.0),
    yaw=0.0,
    roll=0.0,  # about its length, the back toward the viewer; 180 lies on its back
    pitch=0.0,  # the nose up
    prop=0.0,  # how far its quills hold it off the floor when it lies on them
    lift=0.0,  # the desk over its castors
    rock=0.0,  # the desk on its castors, the nose up
    swivel=(20.0, -14.0, 32.0, 8.0),  # every castor about its stem
    wheels=0.0,
    lids=(66.0, 66.0),  # how far each inkwell is open; 0 is shut
    brow=16.0,  # the lids slanted: angry above 0
    look=(-25.0, 0.0),  # the wells turned in their sockets: toward the near side below 0, and up
    pupil=(0.05, 0.3),  # the ink in them: up, and toward the hero
    ink=1.0,  # how full they are
    jaw=0.1,  # how far the drawer is out
    snout=8.0,  # degrees that it points up
    drop=0.0,  # the drop at its nose: grows to 1, then falls to 2
    ripple=0.0,  # where the wave in the quills is, 0..1
    wave=2.4,
    flare=0.0,  # 1: every quill stands straight out
    back=0.0,  # 1: all point to the rear
    shake=0.0,
    crest=0.0,  # degrees that the feathers on its brow are laid back
    loose=(),  # quills that have fallen out: number and frame
    splash=((0.0, 0.0, 0.0, 0.0),) * DROPS,  # drops of ink: where and how large
    blot=(0.0, 0.0, 0.0, 0.0),  # a splash against something: where and how large
    puddle=0.0,
    sheet=-1.0,  # the blotting paper: below 0 not there, 0..1 on its way, 1 lying
    soak=0.0,  # how far the ink has come through it
)


def hump(u, a):
    """The tambour: `u` runs from the brow to the rump, `a` from 0 on the near side over the top to 180."""
    x = -0.54 + (BACK + 0.54) * u
    high = 1.24 * max(1 - abs((x - 0.12) / 1.51) ** 2.6, 0.0) ** 0.5
    wide = SIDE * (1 - 0.16 * max(u - 0.5, 0) ** 2 * 4)
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return v(x, -wide * math.copysign(abs(c) ** 0.8, c), HIGH + high * abs(s) ** 0.8)


def outward(u, a):
    d, e = hump(min(u + 0.01, 0.999), a) - hump(u - 0.01, a), hump(u, a + 1) - hump(u, a - 1)
    return unit(np.cross(e, d)) * (1 if np.cross(e, d)[2] >= 0 else -1)


@functools.lru_cache(maxsize=None)
def sockets():
    """Where the quills stand: rows across the back, each set between two of the row before. For each its place, the way it points, the way
    it points when it stands up, its length, and its place in the row of the wave."""
    rng = np.random.default_rng(7)
    out = []
    rows = 9
    for r in range(rows):
        u = 0.1 + 0.86 * r / (rows - 1)
        n = 7 if r % 2 else 6
        for c in range(n):
            a = 90 + ((c - (n - 1) / 2) * 26)
            p, way = hump(u, a), outward(u, a)
            top = math.sin(math.radians(a))
            # Laid back more the farther to the rear, and every long one between short ones
            rest = unit(way + v(0.3 + 0.7 * u, 0, 0.42) + rng.uniform(-0.08, 0.08, 3))
            up = unit(way + v(0.1, 0, 0.1))
            long = (1.45 + 1.15 * math.sin(math.pi * min(0.14 + u * 0.72,
                                                         1)) * (0.45 + 0.55 * top)) * (1.0 if (r + c) % 2 else 0.8) * rng.uniform(0.95, 1.05)
            out.append((p - way * 0.05, rest, up, long, u + 0.12 * (a - 90) / 90))
    return out


def blend(a, b, t):
    return unit(np.array(a) * (1 - t) + np.array(b) * t)


@functools.lru_cache(maxsize=None)
def outline():
    """Points that can touch the floor."""
    feet = [(x, y, z) for x in (-1.45, 1.35) for y in (-0.98, 0.98) for z in (0.0,)]
    case = [(x, y, z) for x in (-1.78, 1.78) for y in (-1.14, 1.14) for z in (LOW, HIGH)]
    return np.array(feet + case + [hump(u, a) for u in np.linspace(0, 1, 9) for a in np.linspace(0, 180, 25)] + [(-0.95, y, 2.55) for y in (-0.9,
                                                            0.9)])


def standing(p):
    """The desk over its castors, and the frame of the castors. Whatever way it is turned over, its lowest point is on the floor."""
    x, y, z = p["at"]
    base = move(x, y, z) @ turn("z", p["yaw"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"])
    if p["roll"] or p["pitch"]:
        base = move(0, 0, z + p["prop"] - apply(base, outline())[:, 2].min()) @ base
    return base @ move(0, 0, p["lift"]) @ move(0, 0, LOW) @ turn("y", p["rock"]) @ move(0, 0, -LOW), base


def quill_frames(p):
    """Where every quill is while it is held."""
    desk = standing(p)[0]
    eye = EYE @ desk[:3, :3]  # feathers and nibs always turn their broad side to the viewer
    out = []
    for k, (at, rest, up, long, u) in enumerate(sockets()):
        way = blend(rest, up, p["flare"])
        if p["back"]:
            way = blend(way, unit(v(1.0, 0.5 * at[1], 0.62 * (at[2] - 1.95) + 0.1)), p["back"])
        if p["shake"]:
            way = unit(way + 0.05 * p["shake"] * v(math.sin(k * 2.4), math.sin(k * 5.1), math.sin(k * 3.3)))
        sway = p["wave"] * math.sin(TAU * (u * 1.15 - p["ripple"]))
        m = desk @ move(*at) @ turn("y", sway) @ move(*(-at)) @ aim(at, way, np.cross(way, eye))
        out.append(pressed(m, long) if p["roll"] else m)
    return out


def pressed(m, long):
    """The frame of a quill; one that would go through the floor is pushed flat on it, and to the side rather than at the viewer."""
    foot, way = m[:3, 3] + v(0, 0, max(0.2 - m[2, 3], 0.0)), m[:3, 2]
    if foot[2] + long * way[2] >= 0.05:
        return aim(foot, way, m[:3, 0])
    low = max(min((0.05 - foot[2]) / long, 0.0), -0.9)
    flat = unit(v(way[0], way[1], 0) + 1e-3)
    deep = max(float(flat.dot(DEEP)), -0.2)
    flat = DEEP * deep + RIGHT * math.copysign(math.sqrt(1 - deep * deep), flat.dot(RIGHT))
    way = np.append(flat[:2] * math.sqrt(1 - low * low), low)
    side = np.cross(way, EYE)
    return aim(foot, way, side if side[2] > 0 else -side)  # feathers bow upward, away from the floor


# ---------------------------------------------------------------------------------------------------------------------
# Pens
# ---------------------------------------------------------------------------------------------------------------------
FLAT = turn("x", 90)  # a plate's y becomes the way the pen points


def vane(f, mat, z0, z1, wide, seed, part=None):
    """The barbs of a feather, broad below and cut by a gap or two."""
    rng = np.random.default_rng(seed)
    n = 9
    t = np.linspace(0, 1, n)
    w = wide * np.array([0.45, 0.85, 1.0, 1.0, 0.95, 0.86, 0.72, 0.5, 0.12])
    left = [(-q * (0.72 if i == 3 + seed % 2 else 1), z0 + (z1 - z0) * s) for i, (q, s) in enumerate(zip(w, t))]
    right = [(q * 0.8 * (0.7 if i == 5 - seed % 3 else 1), z0 + (z1 - z0) * (s + 0.03)) for i, (q, s) in enumerate(zip(w, t))]
    with f.frame(FLAT):
        return f.plate(mat, right + left[::-1], 0.03, rng.uniform(-0.004, 0.004), part=part)


def goose(f, k, long):
    """A goose quill: the vane below, a bare shaft, and the cut end dipped in ink."""
    f.tube("shaft", [(0, 0, 0), (0, 0, long * 0.5), (0, 0, long * 0.84)], [0.06, 0.055, 0.046], 8, caps=False)
    vane(f, "plume" if k % 4 else "plume2", long * 0.12, long * 0.66, 0.17, k)
    f.tube("dip", [(0, 0, long * 0.8), (0, 0, long * 0.88), (0, 0, long)], [0.054, 0.06, 0.008], 8)


HOLDERS = ("lacquer", "ebony", "lacquer2")


def steel(f, k, long):
    """A penholder with its ferrule and a steel nib."""
    f.lathe(HOLDERS[k // 3 % 3], [(0.05, 0), (0.062, long * 0.35), (0.085, long * 0.72), (0.06, long * 0.72)], 10)
    f.lathe("gilt", [(0.092, long * 0.68), (0.092, long * 0.8), (0.05, long * 0.8)], 10)
    with f.frame(FLAT):
        z, e = long * 0.78, long
        f.plate("nib", [(0.06, z), (0.1, z + (e - z) * 0.45), (0.0, e + 0.03), (-0.1, z + (e - z) * 0.45), (-0.06, z)], 0.035)
        f.plate("hole", [(0.012, z + (e - z) * 0.4), (0.0, e - 0.03), (-0.012, z + (e - z) * 0.4)], 0.045)


def pen(f, k, long):
    """Every third is a penholder; both are always built alike, so any pose has the same solids."""
    (steel if k % 3 == 1 else goose)(f, k, long)


def plume(f, long, bow, wide, seed):
    """A whole feather that stands the other way about, bowed back: one of the crest."""
    p = curve([(0, 0, 0), (bow * 0.25, 0, long * 0.5), (bow, 0, long)], 12)
    f.tube("shaft", p, [0.05, 0.035, 0.012], 8, caps=False)
    n = 13
    t = np.linspace(0.22, 1, n)
    way = np.stack([np.interp(t, np.linspace(0, 1, 12), p[:, i]) for i in (0, 2)], 1)
    d = np.gradient(way, axis=0)
    side = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    w = wide * np.sin(np.pi * (0.1 + 0.87 * t ** 1.3)) ** 0.7
    w[-1] = 0.01
    cut = np.ones(n)
    cut[5 + seed % 3] = 0.62
    a, b = way + side * (w * cut)[:, None], way - side * (w * np.roll(cut, 3) * 0.72)[:, None]
    with f.frame(FLAT):
        f.plate("crest", np.vstack([a, b[::-1]]).tolist(), 0.03)


# ---------------------------------------------------------------------------------------------------------------------
# The desk
# ---------------------------------------------------------------------------------------------------------------------
def slat(f, i):
    """One stave of the tambour, bent over the back; rounded, so that the light finds each."""
    n, u0, u1 = 25, i / SLATS, (i + 1) / SLATS
    rows = []
    for t, rise in ((0.02, -0.03), (0.14, 0.035), (0.5, 0.06), (0.86, 0.035), (0.98, -0.03)):
        u = u0 + (u1 - u0) * t
        for j in range(n):
            a = 180 * j / (n - 1)
            q = hump(u, a)
            mid = v(q[0], 0, HIGH + 0.2)
            rows.append(q + unit(q - mid) * rise)
    tri = []
    for r in range(4):
        for j in range(n - 1):
            q = r * n + j
            tri += [(q, q + n, q + 1), (q + 1, q + n, q + n + 1)]
    f.add("tambour" if i % 2 else "tambour2", rows, tri, True)


def drawer_front(f, wide, high, knob=0.07):
    """A small drawer in the plane of the frame: x along, y up, z outward."""
    f.block("panel", (wide, high, 0.06), (0, 0, 0.02), bevel=0.02)
    for x0, y0, x1, y1 in ((-1, -1, 1, -1), (-1, 1, 1, 1), (-1, -1, -1, 1), (1, -1, 1, 1)):
        a, b = v(x0 * (wide / 2 - 0.07), y0 * (high / 2 - 0.06)), v(x1 * (wide / 2 - 0.07), y1 * (high / 2 - 0.06))
        f.beam("string", (*a, 0.055), (*b, 0.055), 0.022, 0.012, up=(0, 0, 1))
    f.lathe("gilt", [(knob * 1.2, 0.04), (knob * 1.2, 0.06), (knob * 0.5, 0.08), (knob, 0.14), (knob * 0.8, 0.2), (0.02, 0.21)], 14)


def castor(f, at, turned_by, wheel):
    """A turned foot, its horn, and the wheel."""
    with f.frame(move(*at)):
        f.lathe("mahogany", [(0.2, 0.78), (0.27, 0.68), (0.25, 0.58), (0.15, 0.52), (0.13, 0.49)], 18)
        f.lathe("gilt", [(0.16, 0.54), (0.17, 0.46), (0.1, 0.43), (0.05, 0.43)], 16)
        with f.frame(turn("z", turned_by)):
            for s in (-1, 1):
                f.beam("gilt", (0.0, s * 0.09, 0.46), (0.1, s * 0.11, 0.2), 0.035, 0.1, up=(1, 0, 0))
            with f.frame(move(0.1, 0, 0.21), turn("x", 90)), f.spinning("z", wheel):
                f.lathe("china", [(0.05, -0.07), (0.19, -0.07), (0.21, -0.04), (0.21, 0.04), (0.19, 0.07), (0.05, 0.07)], 22)
                f.lathe("brass", [(0.02, 0.115), (0.07, 0.115), (0.07, -0.115), (0.02, -0.115)], 10)


def inkwell(f, r, lid, brow, gaze, ink):
    """A round china well; z is the way it looks and x is up. The lid hinges on its upper edge."""
    f.lathe("china", [(0.3 * r, -0.95 * r), (0.8 * r, -0.72 * r), (1.02 * r, -0.3 * r), (1.0 * r, -0.05 * r), (0.94 * r, 0.05 * r)], 30, crease=60)
    f.lathe("dish", [(0.95 * r, 0.04 * r), (0.82 * r, 0.04 * r), (0.72 * r, -0.05 * r), (0.05 * r, -0.07 * r)], 30, crease=60)
    f.lathe("cobalt", [(1.035 * r, -0.4 * r), (1.045 * r, -0.28 * r), (1.02 * r, -0.16 * r)], 30)
    with f.frame(move(gaze[0] * r * 0.3, gaze[1] * r * 0.3, -0.06 * r), scale(max(ink, NONE), max(ink, NONE), 1)):
        f.lathe("pupil", [(0.46 * r, 0), (0.44 * r, 0.03 * r), (0.04 * r, 0.03 * r)], 26)
        with f.frame(move(0.16 * r, 0.14 * r, 0.045 * r)):
            f.lathe("glint", [(0.12 * r, 0), (0.11 * r, 0.015 * r), (0.02 * r, 0.015 * r)], 12)
    with f.frame(turn("z", brow), move(1.0 * r, 0, 0.08 * r), turn("y", lid)):
        with f.frame(move(-1.0 * r, 0, 0)):
            f.lathe("lid", [(0.98 * r, 0.0), (1.03 * r, 0.03 * r), (0.98 * r, 0.1 * r), (0.72 * r, 0.24 * r), (0.3 * r, 0.33 * r),
                            (0.12 * r, 0.34 * r)], 28, crease=70)
            f.lathe("lid", [(0.98 * r, 0.0), (0.05 * r, 0.01 * r)], 28)
            f.lathe("lid", [(0.12 * r, 0.33 * r), (0.13 * r, 0.42 * r), (0.03 * r, 0.46 * r)], 12)
        f.rod("gilt", (0, -0.2 * r, 0), (0, 0.2 * r, 0), 0.08 * r, segs=10)


def face(f, p):
    """What is on the slope."""
    mid = (CHIN + BROW) / 2
    up = unit(BROW - CHIN)
    n = v(-up[2], 0, up[0])
    long = float(np.linalg.norm(BROW - CHIN))
    with f.frame(aim(mid, n, up)):
        # Leather let into the wood, with a gilt line round it
        f.plate("baize", [(-long / 2 + 0.12, -0.92), (long / 2 - 0.08, -0.92), (long / 2 - 0.08, 0.92), (-long / 2 + 0.12, 0.92)], 0.03, 0.012)
        x0, x1 = -long / 2 + 0.2, long / 2 - 0.16
        for a, b in (((x0, -0.83), (x1, -0.83)), ((x0, 0.83), (x1, 0.83)), ((x0, -0.83), (x0, 0.83)), ((x1, -0.83), (x1, 0.83))):
            f.beam("gilt", (*a, 0.03), (*b, 0.03), 0.03, 0.012, up=(0, 0, 1))
    # The ledge that keeps pens from rolling off is its lip
    f.beam("gilt", CHIN + v(-0.03, -1.0, 0.05), CHIN + v(-0.03, 1.0, 0.05), 0.09, 0.11, bevel=0.02)
    r = 0.48
    look = turn("z", -p["look"][0]) @ turn("y", p["look"][1])
    for s, lid in zip((-1, 1), p["lids"]):
        at = CHIN + (BROW - CHIN) * 0.66 + v(-0.1, s * 0.52, 0.2)
        way = look[:3, :3] @ unit(v(-0.94, 0.08 * s, 0.32))
        with f.frame(aim(at, way)):
            inkwell(f, r, lid, -s * p["brow"], p["pupil"], p["ink"])
    # The snout: a turned holder, its ferrule, and a broad nib with a drop on it
    at = CHIN + (BROW - CHIN) * 0.2 + v(0.1, 0, 0.0)
    a = math.radians(p["snout"])
    with f.frame(aim(at, v(-math.cos(a), -0.14, math.sin(a)), (0, 0, 1))):
        f.lathe("boxwood", [(0.3, 0), (0.34, 0.14), (0.28, 0.3), (0.21, 0.46), (0.19, 0.58), (0.21, 0.66)], 22)
        f.lathe("lacquer", [(0.35, 0.1), (0.36, 0.15), (0.335, 0.21)], 22)
        f.lathe("gilt", [(0.21, 0.62), (0.23, 0.65), (0.22, 0.82), (0.19, 0.84), (0.08, 0.84)], 22)
        with f.frame(turn("z", 38), turn("x", 90)):
            f.plate("nib", [(0.13, 0.78), (0.2, 1.0), (0.15, 1.16), (0.02, 1.46), (-0.02, 1.46), (-0.15, 1.16), (-0.2, 1.0), (-0.13, 0.78)], 0.07)
            f.plate("hole", [(0.05, 1.06), (0.012, 1.13), (0.0, 1.42), (-0.012, 1.13), (-0.05, 1.06), (0, 1.0)], 0.09)
        tip = (f.at @ np.array([0, 0, 1.44, 1]))[:3]
    return tip


def bead(f, at, r, way=(0, 0, 1)):
    """A drop of ink that flies along `way`, with its light."""
    with f.frame(aim(at, way), scale(max(r, NONE))):
        f.lathe("cobalt", [(0.05, -1.0), (0.6, -0.8), (0.98, -0.2), (0.9, 0.35), (0.5, 1.0), (0.02, 1.9)], 14, crease=170)


def splat(f, at, size, seed=3, mat="cobalt"):
    """A splash of ink against something, as seen from the hall."""
    rng = np.random.default_rng(seed)
    n = 9
    out = []
    for i in range(n):
        a, far = (i + rng.uniform(-0.2, 0.2)) / n * TAU, rng.uniform(0.8, 1.0) if i % 2 else rng.uniform(1.1, 1.4)
        for da, q in ((-0.34, 0.62), (-0.15, 0.68), (-0.1, far * 0.82), (-0.13, far * 0.92), (0, far), (0.13, far * 0.92), (0.1, far * 0.82),
                      (0.15, 0.68)):
            out.append((math.cos(a + da) * q, math.sin(a + da) * q))
    with f.frame(move(*at), SHEET, scale(max(size, NONE))):
        f.plate(mat, out, 0.02)
        f.plate("sky", [(-0.3 + 0.13 * math.cos(t), 0.2 + 0.05 * math.sin(t)) for t in np.linspace(0, TAU, 9)[:-1]], 0.03, 0.01)


def pool(f, at, size):
    """Ink on the floor."""
    a = np.linspace(0, TAU, 40, endpoint=False)
    r = 1 + 0.16 * np.sin(3 * a + 1) + 0.1 * np.sin(5 * a) + 0.05 * np.sin(8 * a + 2)
    with f.frame(move(*at), scale(max(size, NONE), max(size, NONE), 1 if size else NONE)):
        f.plate("cobalt", np.stack([np.cos(a) * r, np.sin(a) * r * 0.8], 1).tolist(), 0.02, 0.01)
        f.plate("sky", [(-0.4 + 0.22 * math.cos(t), -0.2 + 0.07 * math.sin(t)) for t in a[::3]], 0.02, 0.018)


# Where the blotting paper comes to lie, from its upper edge down: how far from the viewer, and how high
DRAPE = curve([(-0.5, 1.98), (-0.98, 1.84), (-1.24, 1.4), (-1.3, 0.85), (-1.4, 0.36), (-1.5, 0.1), (-1.58, 0.07)], 21)


def blotter(f, age, soak):
    """A sheet of blotting paper that sails down, comes to lie over its face, and takes up the ink of both wells."""
    q = min(max(age, 0.0), 1.0)
    lie = min(max((q - 0.72) / 0.28, 0.0), 1.0)
    lie = lie * lie * (3 - 2 * lie)
    size = 0.0 if age < 0 else min(0.35 + 2.2 * q, 1.0)
    swing = math.sin(q * 9.5) * (1 - q)
    middle = (0.3 + 1.5 * swing, -1.0, 6.6 - 5.3 * q ** 0.85 if age >= 0 else 2.0)

    def on(s, t, over=0.0):
        """The point `s` of the way across and `t` down the sheet."""
        a, b = (s - 0.5) * 2.05, (t - 0.5) * 2.5
        c, w = math.cos(0.7 * swing + 0.15), math.sin(0.7 * swing + 0.15)
        bow = 0.16 * math.cos(s * 5 + q * 7) + 0.12 * b * b
        fly = seen(middle[0] + a * c - bow * w, middle[1] + b * 0.86, middle[2] + a * w + bow - b * 0.5)
        k = t * (len(DRAPE) - 1)
        deep, up = (np.interp(k, np.arange(len(DRAPE)), DRAPE[:, j]) for j in (0, 1))
        rest = seen(-0.62 + a * (1 + 0.03 * math.sin(t * 8)) + 0.1 * t,
                    deep - 0.05 * math.sin(s * 7 + t * 3) * min(up, 0.6) + 0.18 * (abs(s - 0.5) * 2) ** 3, up)
        p = fly * (1 - lie) + rest * lie + EYE * over
        return seen(*middle) + (p - seen(*middle)) * max(size, NONE)

    n, m = 13, 21
    a = np.linspace(0, TAU, 28, endpoint=False)
    # Lit as if it hung high over the desk, whose shade would fall on it otherwise
    with f.passing(np.eye(4), lit=move(0, 0, 60)):
        for side in (0.0, -0.02):
            pts = [on(i / (n - 1), j / (m - 1), side) for j in range(m) for i in range(n)]
            tri = [t for j in range(m - 1) for i in range(n - 1) for t in ((j * n + i, (j + 1) * n + i, j * n + i + 1),
                                                            (j * n + i + 1, (j + 1) * n + i, (j + 1) * n + i + 1))]
            f.add("blotting", pts, tri if side == 0 else [t[::-1] for t in tri], True)
        for (s, t), r, turned_by in (((0.62, 0.36), 0.19, 0.4), ((0.4, 0.68), 0.18, 2.0)):
            for mat, big, over in (("soaked", 1.0, 0.03), ("cobalt", 0.72, 0.045)):
                edge = r * big * max(soak, NONE) * (1 + 0.12 * np.sin(3 * a + turned_by) + 0.08 * np.sin(7 * a + turned_by * 2))
                pts = [on(s, t, over)] + [on(s + x, t + y * 0.82, over) for x, y in zip(np.cos(a) * edge, np.sin(a) * edge)]
                f.add(mat, pts, [(0, 1 + (i + 1) % 28, 1 + i) for i in range(28)], True)


def pig(PEN, **change):
    p = {**REST, **change}
    f = Foe()
    desk, base = standing(p)
    with f.frame(base):
        for (x, y), s in zip(((-1.36, -0.8), (-1.36, 0.8), (1.26, -0.8), (1.26, 0.8)), p["swivel"]):
            castor(f, (x, y, 0), s, p["wheels"])
    with f.frame(desk):
        mid = (LOW + HIGH) / 2
        f.block("mahogany", (3.36, 2.16, HIGH - LOW), (-0.02, 0, mid), bevel=0.05)
        f.block("mahogany2", (3.54, 2.32, 0.12), (-0.02, 0, LOW + 0.04), bevel=0.04)
        f.block("mahogany2", (3.46, 2.26, 0.09), (-0.02, 0, HIGH), bevel=0.035)
        # The cheeks of the slope
        with f.frame(UPRIGHT):
            f.plate("mahogany", [(CHIN[0] + 0.03, HIGH), (BROW[0] + 0.1, HIGH), (BROW[0] + 0.1, BROW[2]), (BROW[0], BROW[2])], 2.1)
        # Drawers in the near side, and the far one
        for x in (-0.79, 0.72):
            with f.frame(move(x, -1.08, mid + 0.03), turn("x", 90)):
                drawer_front(f, 1.36, 0.42)
            with f.frame(move(x, 1.08, mid + 0.03), turn("z", 180), turn("x", 90)):
                drawer_front(f, 1.36, 0.42)
        # Straps on the corners
        for x in (-1.66, 1.62):
            for y in (-1.07, 1.07):
                f.block("gilt", (0.17, 0.17, 0.42), (x, y, mid + 0.03), bevel=0.03)
        # The mouth is a drawer
        f.block("hole", (0.08, 1.66, 0.44), (-1.67, 0, mid + 0.03))
        with f.frame(move(-1.68 - p["jaw"], 0, mid + 0.02), turn("y", -90), turn("z", 90)):
            drawer_front(f, 1.6, 0.4, 0.09)
            f.block("oak", (1.5, 0.34, 0.6), (0, 0, -0.32))
        for i in range(SLATS):
            slat(f, i)
        # The tambour's front edge, and the pulls that are its ears
        f.tube("mahogany2", [hump(0.0, a) + v(-0.02, 0, 0) for a in np.linspace(0, 180, 25)], 0.09, 10)
        for s in (-1, 1):
            ear = hump(0.0, 90 + s * 52) + v(0.02, s * 0.06, 0.06)
            with f.frame(aim(ear, (-0.1, s * 0.8, 0.75), (-1, 0, 0)), turn("y", -8)):
                f.tube("gilt", curve([(0, -0.17, 0), (0.05, -0.2, 0.2), (0.05, 0, 0.36), (0.05, 0.2, 0.2), (0, 0.17, 0)], 16), 0.055, 8)
                f.plate("lid", [(-0.02, -0.17), (0.03, -0.17), (0.03, 0.17), (-0.02, 0.17)], 0.3, 0.14)
        tip = face(f, p)
        # The crest: feathers that stand the other way about
        eye, crest = EYE @ desk[:3, :3], []
        for c in (-2, -1, 0, 1, 2):
            at = hump(0.03, 90 + c * 21)
            way = unit(outward(0.03, 90 + c * 21) + v(0.12, 0, 0.7))
            sway = p["wave"] * 0.8 * math.sin(TAU * (-0.08 - p["ripple"])) + p["crest"]
            crest.append((desk @ move(*at) @ turn("y", sway) @ aim((0, 0, 0), way, np.cross(way, eye)), 1.85 - 0.17 * abs(c)))
    for i, (m, long) in enumerate(crest):
        with f.passing(pressed(m, long) if p["roll"] else m):
            plume(f, long, 0.62, 0.21, i)
    held = quill_frames(p)
    loose = dict(p["loose"])
    for k, (m, q) in enumerate(zip(held, sockets())):
        with f.passing(loose.get(k, m)):  # lit where they are now, or they would be dark when it turns round
            PEN(f, k, q[3])
    drip = p["drop"]
    fallen = max(drip - 1, 0.0)
    bead(f, tip + v(0, 0, -0.09 * min(drip, 1) - (tip[2] - 0.12) * fallen**2), 0.1 * min(drip, 1) ** 0.5 if 0.02 < drip < 1.98 else 0.0)
    for k, (x, y, z, r) in enumerate(p["splash"]):
        bead(f, (x, y, z), r, unit(v(math.sin(k * 2.2), 0, 1)))
    splat(f, p["blot"][:3], p["blot"][3])
    pool(f, seen(-0.75, -0.62, 0.01), 0.95 * p["puddle"])
    blotter(f, p["sheet"], p["soak"])
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """A wave goes through its quills, as slowly as a line is written. It blinks, and a drop grows at its nose until it falls."""
    w = i / 24 * TAU
    shut = {15: 34.0, 16: 6.0, 17: 40.0}.get(i, REST["lids"][0] + 2 * math.sin(w))
    return dict(ripple=i / 24, lift=0.02 * math.sin(w), lids=(shut, shut), drop=i / 16 if i <= 16 else min(1 + (i - 16) / 4, 2.0),
                snout=REST["snout"] + 1.2 * math.sin(w - 0.6))


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def thrown(i, t0, at, seed, spread=(100, 170), speed=(3.0, 5.0), last=5.0):
    """Drops of ink that fly from the points `at` when frame `t0` is past."""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(DROPS):
        a, q, aside, r = math.radians(rng.uniform(*spread)), rng.uniform(*speed), rng.uniform(-0.5, 0.3), rng.uniform(0.07, 0.15)
        t = (i - t0 - 0.15 * (k % 3)) / last
        x, y, z = at[k % len(at)]
        z1 = z + q * math.sin(a) * t - 5.2 * t * t
        x, y, _ = v(x, y, 0) + RIGHT * q * math.cos(a) * t + DEEP * aside * t
        out.append((float(x), float(y), z1, r * min(1.0, 2.2 - 2 * t)) if 0 < t < 1 and z1 > 0.05 else (0.0, 0.0, 0.0, 0.0))
    return tuple(out)


WELLS = ((-1.1, -0.5, 2.6), (-1.1, 0.5, 2.6))


def hit(i):
    """The ink leaps out of its wells, every quill stands on end, and it runs back on its castors."""
    back = dict(at=(0.2, 0, 0.34), rock=10.0, lift=0.06, lids=(112.0, 118.0), brow=-14.0, look=(-22.0, 10.0), pupil=(0.0, 0.0), ink=0.62, jaw=0.5,
                snout=34.0,
                flare=1.0, shake=1.0, crest=-10.0, wheels=-90.0, swivel=(0.0, 0.0, 0.0, 0.0), wave=0.0)
    over = dict(at=(0.26, 0, 0), lift=-0.1, rock=-5.0, lids=(96.0, 100.0), brow=-6.0, ink=0.7, jaw=0.3, snout=-2.0, flare=0.86, shake=-1.0,
                crest=16.0, wheels=-80.0,
                swivel=(0.0, 0.0, 0.0, 0.0), wave=0.0)
    calm = dict(at=(0.1, 0, 0), rock=1.5, lids=(40.0, 44.0), brow=20.0, ink=0.95, jaw=0.05, snout=12.0, flare=0.25, crest=-3.0, wheels=-20.0,
                wave=2.0)
    return act(i, [(0, {}), (1.4, back), (3, over), (5, calm), (7, {})], splash=thrown(i, 0.2, WELLS, 5, (55, 150), (2.4, 4.6), 5.5), drop=0.0)


def strike(i):
    """It has had enough: it squats, turns its back on the hero and runs him down with its quills, as porcupines do."""
    squat = dict(at=(-0.12, 0, 0), lift=-0.12, rock=-5.0, lids=(34.0, 34.0), brow=24.0, flare=-0.2, crest=18.0, jaw=0.0, snout=0.0)
    spin = dict(at=(0.35, 0, 0), yaw=62.0, rock=5.0, lids=(50.0, 50.0), brow=24.0, look=(14.0, 0.0), pupil=(0.05, 0.3), flare=0.9, back=0.1,
                crest=-8.0, jaw=0.0,
                swivel=(80.0, 80.0, -80.0, -80.0), wheels=120.0)
    ready = dict(at=(0.72, 0, 0), yaw=110.0, rock=-9.0, lids=(44.0, 44.0), brow=26.0, look=(54.0, 0.0), pupil=(0.05, -0.45), flare=0.7, back=0.55,
                 crest=10.0,
                 jaw=0.05, swivel=(70.0, 70.0, 70.0, 70.0), wheels=150.0)
    ram = dict(at=(0.0, 0, 0), yaw=112.0, rock=6.0, lids=(62.0, 62.0), brow=24.0, look=(58.0, 6.0), pupil=(0.0, -0.5), flare=0.0, back=1.0,
               crest=-26.0,
               jaw=0.3, swivel=(70.0, 70.0, 70.0, 70.0), wheels=-60.0, snout=20.0)
    push = {**ram, "at": (-0.06, 0, 0), "rock": -3.0, "crest": 20.0, "shake": 1.0, "jaw": 0.1, "lids": (40.0, 40.0)}
    off = dict(at=(-0.1, 0, 0), yaw=84.0, rock=-2.0, lids=(60.0, 60.0), brow=18.0, look=(30.0, 0.0), flare=0.3, back=0.4, crest=6.0,
               swivel=(70.0, 60.0, 50.0, 60.0), wheels=30.0)
    home = dict(at=(0.08, 0, 0), yaw=-5.0, rock=1.0, lids=(58.0, 58.0), flare=0.1, crest=-5.0, swivel=(30.0, 0.0, 30.0, 14.0), wheels=10.0)
    return act(i, [(0, {}), (2, squat), (4, spin), (5.3, ready), (7, ram), (8, push), (10, off), (12, home), (13, {})], drop=0.0,
               blot={7: (*seen(-3.15, -1.6, 2.0), 0.45), 8: (*seen(-3.1, -1.6, 2.0), 0.56), 9: (*seen(-3.25, -1.6, 1.9), 0.3)}.get(i,
                                                            (0.0, 0.0, 0.0, 0.0)),
               splash=thrown(i, 6.6, (tuple(seen(-3.3, -1.0, 2.0)),), 12, (-10, 80), (1.6, 4.2), 4.2))


def lying(k):
    """Where quill `k` comes to lie, in a loose heap round the desk that lies on its back: its frame, and when it lets go."""
    rng = np.random.default_rng(300 + k)
    long = sockets()[k][3]
    a = math.radians(rng.uniform(-24, 24) + (0 if k % 3 else 180))
    x = -2.45 + 4.7 * ((k * 37) % len(sockets())) / len(sockets())
    deep = rng.uniform(-1.3, -0.4) if k % 4 else rng.uniform(1.4, 2.6)
    way = unit(RIGHT * math.cos(a) + DEEP * math.sin(a) * 0.6 + v(0, 0, rng.uniform(0.0, 0.1)))
    foot = seen(x, deep, 0.09 + 0.34 * rng.uniform(0, 1) ** 2) - way * long / 2
    return aim(foot, way, np.cross(way, EYE)), 5.6 + 6.0 * ((k * 23) % len(sockets())) / len(sockets())


STAY = (3, 16, 29, 41, 52)  # these never let go


def toppled(i):
    """The desk without its loose quills: over on its back it goes, rocks, and sinks as they give way."""
    jolt = dict(at=(0.12, 0, 0), rock=8.0, lids=(112.0, 112.0), brow=-16.0, look=(-22.0, 8.0), pupil=(0.0, 0.0), jaw=0.5, snout=30.0, flare=1.0,
                crest=-14.0,
                wave=0.0, swivel=(0.0, 0.0, 0.0, 0.0), wheels=-40.0)
    tip = dict(at=tuple(seen(-1.0, 1.3)), roll=62.0, rock=0.0, lids=(104.0, 96.0), brow=-14.0, look=(-10.0, 0.0), jaw=0.62, snout=20.0, flare=0.9,
               crest=20.0, wave=0.0,
               swivel=(40.0, -60.0, 50.0, -30.0), wheels=100.0, prop=0.1)
    over = dict(at=tuple(seen(-0.8, 2.75)), roll=152.0, lids=(80.0, 72.0), brow=-10.0, look=(-6.0, -4.0), jaw=0.8, snout=-10.0, flare=0.55,
                crest=30.0,
                wave=0.0,
                swivel=(120.0, 40.0, 150.0, 60.0), wheels=300.0, prop=0.75, ink=0.8)
    back = {**over, "roll": 128.0, "prop": 0.62, "lids": (60.0, 54.0), "jaw": 0.6, "swivel": (80.0, 90.0, 100.0, 110.0), "wheels": 480.0, "ink": 0.6}
    rock = {**over, "roll": 141.0, "prop": 0.3, "lids": (40.0, 34.0), "jaw": 0.7, "swivel": (110.0, 60.0, 130.0, 80.0), "wheels": 610.0, "ink": 0.4}
    end = {**over, "roll": 134.0, "prop": 0.0, "lids": (3.0, 3.0), "brow": 0.0, "jaw": 0.66, "swivel": (96.0, 76.0, 116.0, 96.0), "wheels": 700.0,
           "ink": 0.3}
    return act(i, [(0, {}), (1.5, jolt), (3.5, tip), (5.4, over), (7.4, back), (9.4, rock), (11.6, end), (15, end)], drop=0.0)


def fall(i):
    """It rolls over on its back with its castors in the air; its pens drop out one by one, the ink runs out of its eyes, and a sheet of
    blotting paper comes down on it."""
    loose = []
    for k in range(len(sockets())):
        end, t0 = lying(k)
        if k in STAY or i <= t0:
            continue
        held = quill_frames(toppled(t0))[k]
        t = min((i - t0) / 2.2, 1.0)
        way = unit(held[:3, 2] * (1 - t) ** 1.5 + end[:3, 2] * (1 - (1 - t) ** 1.5))
        # It slips out along itself first, then drops
        at = held[:3, 3] * (1 - t) + end[:3, 3] * t + v(0, 0, 0.9 * t * (1 - t))
        far = at + way * sockets()[k][3]
        at = at + v(0, 0, max(0.09 - min(at[2], far[2]), 0.0)) + DEEP * max(-1.6 - min(at.dot(DEEP), far.dot(DEEP)), 0.0)
        loose.append((k, aim(at, way, np.cross(way, EYE))))
    wells = ((-1.4, -0.9, 1.0), (-1.4, -0.4, 1.4))
    return {**toppled(i), "loose": tuple(loose), "splash": thrown(i, 0.2, WELLS, 8, (55, 140), (2.4, 4.4), 4.6) if i < 6 else thrown(i, 5.4, wells, 9,
                                                            (60, 150), (1.6, 3.4), 4.0),
            "puddle": float(np.interp(i, [6, 12], [0, 1])), "sheet": (i - 7.4) / 5.6 if i > 7.4 else -1.0,
            "soak": float(np.interp(i, [12, 13, 15], [0, 0.45, 1]))}


def entry(PEN, **stuffs):
    return dict(make=functools.partial(pig, PEN), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(124, 10, 18), **VIEW,
                stuffs={**STUFF, **stuffs})


STUFF = {
    "mahogany2": stuff((160, 78, 60), (56, 18, 14), 1.0, 0.5),
    "panel": stuff((206, 118, 78), (70, 28, 16), 1.0, 0.5),
    "string": stuff((255, 214, 140), (96, 60, 20), 1.0, 0.0, 0.5),
    "tambour": stuff((176, 92, 66), (60, 22, 14), 1.0, 0.45),
    "tambour2": stuff((192, 106, 74), (60, 22, 14), 1.0, 0.45),
    "baize": stuff((88, 164, 132), (12, 48, 40), 1.0, 0.35),
    "china": stuff((255, 248, 234), (74, 62, 74), 0.7, 0.2),
    "dish": stuff((255, 250, 238), (74, 62, 74), 0.8, 0.0, 0.7, True),
    "blotting": stuff((248, 164, 168), (110, 40, 56), 1.0, 0.0, 0.9, True),
    "soaked": stuff((176, 150, 216), (60, 40, 110), 1.0, 0.0, 0.5, True),
    "cobalt": stuff((74, 116, 216), (18, 26, 84), 1.0, 0.1, 0.7),
    "sky": stuff((190, 214, 255), (18, 26, 84), 1.0, 0.0, 0.0, True),
    "pupil": stuff((38, 40, 84), (12, 12, 34), 1.0, 0.0, 0.7),
    "glint": stuff((255, 255, 250), (60, 60, 90), 0.4, 0.0, 0.3, True),
    "lid": stuff((255, 206, 96), (104, 56, 6), 1.0, 0.35),
    "nib": stuff((214, 226, 240), (34, 42, 64), 0.9, 0.25),
    "shaft": stuff((240, 200, 136), (100, 66, 30), 1.0, 0.0, 0.7),
    "plume": stuff((255, 246, 226), (96, 76, 60), 0.7, 0.0, 0.7),
    "plume2": stuff((214, 206, 206), (70, 60, 76), 0.9, 0.0, 0.7),
    "crest": stuff((250, 238, 212), (92, 66, 40), 1.0, 0.0, 0.8, True),
    "dip": stuff((74, 116, 216), (18, 26, 84), 1.0, 0.0, 0.7),
    "lacquer": stuff((214, 58, 52), (76, 8, 18), 1.0, 0.2, 0.8),
    "lacquer2": stuff((64, 150, 140), (10, 48, 48), 1.0, 0.2, 0.8),
    "ebony": stuff((96, 84, 104), (20, 14, 24), 1.0, 0.2, 0.8),
}

FOES = {"quill": entry(pen)}
