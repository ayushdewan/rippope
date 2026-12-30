"""The quill-pig, as a porcupine was once called: a writing desk that wants to be left alone. The slope is its face, with two china inkwells for
eyes, whose brass lids are the eyelids, and a penholder for a snout; the drawer under it is the mouth. The tambour that shuts the desk is its
back, sixty pens stand in it with their nibs out, and it runs on castors.

What stands in its back is exchanged by a function: `pig(PEN, **pose)`, where `PEN(f, k, long)` draws number `k` in a frame whose z points outward.
So are its NOSE, its MOUTH, the TUFT on its brow and what is UNDER it, and `high` puts the desk on longer legs.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT
from kit import TAU, Foe, aim, apply, curve, move, scale, stuff, turn, unit, v
from steam import facing
from still import play, through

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
def outline(high=0.0):
    """Points that can touch the floor."""
    feet = [(x, y, z) for x in (-1.45, 1.35) for y in (-0.98, 0.98) for z in (-high,)]
    case = [(x, y, z) for x in (-1.78, 1.78) for y in (-1.14, 1.14) for z in (LOW, HIGH)]
    return np.array(feet + case + [hump(u, a) for u in np.linspace(0, 1, 9) for a in np.linspace(0, 180, 25)] + [(-0.95, y, 2.55) for y in (-0.9,
                                                            0.9)])


def standing(p):
    """The desk over its castors, and the frame of the castors. Whatever way it is turned over, its lowest point is on the floor."""
    x, y, z = p["at"]
    base = move(x, y, z) @ turn("z", p["yaw"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"])
    if p["roll"] or p["pitch"]:
        high = p.get("high", 0.0)
        base = move(0, 0, z + p["prop"] - apply(base @ move(0, 0, high), outline(high))[:, 2].min()) @ base
    return base @ move(0, 0, p["lift"] + p.get("high", 0.0)) @ move(0, 0, LOW) @ turn("y", p["rock"]) @ move(0, 0, -LOW), base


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


def penholder(f):
    """The snout: a turned holder, its ferrule, and a broad nib. Returns how far out its tip is."""
    f.lathe("boxwood", [(0.3, 0), (0.34, 0.14), (0.28, 0.3), (0.21, 0.46), (0.19, 0.58), (0.21, 0.66)], 22)
    f.lathe("lacquer", [(0.35, 0.1), (0.36, 0.15), (0.335, 0.21)], 22)
    f.lathe("gilt", [(0.21, 0.62), (0.23, 0.65), (0.22, 0.82), (0.19, 0.84), (0.08, 0.84)], 22)
    with f.frame(turn("z", 38), turn("x", 90)):
        f.plate("nib", [(0.13, 0.78), (0.2, 1.0), (0.15, 1.16), (0.02, 1.46), (-0.02, 1.46), (-0.15, 1.16), (-0.2, 1.0), (-0.13, 0.78)], 0.07)
        f.plate("hole", [(0.05, 1.06), (0.012, 1.13), (0.0, 1.42), (-0.012, 1.13), (-0.05, 1.06), (0, 1.0)], 0.09)
    return 1.44


def drawer(f):
    """The mouth, in the plane of its front."""
    drawer_front(f, 1.6, 0.4, 0.09)
    f.block("oak", (1.5, 0.34, 0.6), (0, 0, -0.32))


def face(f, p, NOSE=penholder, SLOPE=None):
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
        if SLOPE:
            SLOPE(f)
    # The ledge that keeps pens from rolling off is its lip
    f.beam("gilt", CHIN + v(-0.03, -1.0, 0.05), CHIN + v(-0.03, 1.0, 0.05), 0.09, 0.11, bevel=0.02)
    r = 0.48
    look = turn("z", -p["look"][0]) @ turn("y", p["look"][1])
    for s, lid in zip((-1, 1), p["lids"]):
        at = CHIN + (BROW - CHIN) * 0.66 + v(-0.1, s * 0.52, 0.2)
        way = look[:3, :3] @ unit(v(-0.94, 0.08 * s, 0.32))
        with f.frame(aim(at, way)):
            inkwell(f, r, lid, -s * p["brow"], p["pupil"], p["ink"])
    # The snout, with a drop on it
    at = CHIN + (BROW - CHIN) * 0.2 + v(0.1, 0, 0.0)
    a = math.radians(p["snout"])
    with f.frame(aim(at, v(-math.cos(a), -0.14, math.sin(a)), (0, 0, 1))):
        tip = (f.at @ np.array([0, 0, NOSE(f), 1]))[:3]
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


def pig(PEN, NOSE=penholder, MOUTH=drawer, TUFT=plume, UNDER=None, high=0.0, SLOPE=None, **change):
    p = {**REST, **change, "high": high}
    f = Foe()
    desk, base = standing(p)
    with f.frame(base):
        for (x, y), s in zip(((-1.36, -0.8), (-1.36, 0.8), (1.26, -0.8), (1.26, 0.8)), p["swivel"]):
            castor(f, (x, y, 0), s, p["wheels"])
        if UNDER:
            UNDER(f, high)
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
            MOUTH(f)
        for i in range(SLATS):
            slat(f, i)
        # The tambour's front edge, and the pulls that are its ears
        f.tube("mahogany2", [hump(0.0, a) + v(-0.02, 0, 0) for a in np.linspace(0, 180, 25)], 0.09, 10)
        for s in (-1, 1):
            ear = hump(0.0, 90 + s * 52) + v(0.02, s * 0.06, 0.06)
            with f.frame(aim(ear, (-0.1, s * 0.8, 0.75), (-1, 0, 0)), turn("y", -8)):
                f.tube("gilt", curve([(0, -0.17, 0), (0.05, -0.2, 0.2), (0.05, 0, 0.36), (0.05, 0.2, 0.2), (0, 0.17, 0)], 16), 0.055, 8)
                f.plate("lid", [(-0.02, -0.17), (0.03, -0.17), (0.03, 0.17), (-0.02, 0.17)], 0.3, 0.14)
        tip = face(f, p, NOSE, SLOPE)
        # The crest: feathers that stand the other way about
        eye, crest = EYE @ desk[:3, :3], []
        for c in (-2, -1, 0, 1, 2):
            at = hump(0.03, 90 + c * 21)
            way = unit(outward(0.03, 90 + c * 21) + v(0.12, 0, 0.7))
            sway = p["wave"] * 0.8 * math.sin(TAU * (-0.08 - p["ripple"])) + p["crest"]
            crest.append((desk @ move(*at) @ turn("y", sway) @ aim((0, 0, 0), way, np.cross(way, eye)), 1.85 - 0.17 * abs(c)))
    for i, (m, long) in enumerate(crest):
        with f.passing(pressed(m, long) if p["roll"] else m):
            TUFT(f, long, 0.62, 0.21, i)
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


def fall(i, high=0.0):
    """It rolls over on its back with its castors in the air; its pens drop out one by one, the ink runs out of its eyes, and a sheet of
    blotting paper comes down on it."""
    def over(i):
        """A desk falls farther than the pen holder does, and would lie over the edge of the sheet."""
        p = toppled(i)
        return {**p, "at": tuple(np.array(p["at"]) - RIGHT * 0.27 * float(np.interp(i, [3, 7], [0, 1])))} if high else p

    loose = []
    for k in range(len(sockets())):
        end, t0 = lying(k)
        if k in STAY or i <= t0:
            continue
        held = quill_frames({**over(t0), "high": high})[k]
        t = min((i - t0) / 2.2, 1.0)
        way = unit(held[:3, 2] * (1 - t) ** 1.5 + end[:3, 2] * (1 - (1 - t) ** 1.5))
        # It slips out along itself first, then drops
        at = held[:3, 3] * (1 - t) + end[:3, 3] * t + v(0, 0, 0.9 * t * (1 - t))
        far = at + way * sockets()[k][3]
        at = at + v(0, 0, max(0.09 - min(at[2], far[2]), 0.0)) + DEEP * max(-1.6 - min(at.dot(DEEP), far.dot(DEEP)), 0.0)
        loose.append((k, aim(at, way, np.cross(way, EYE))))
    wells = ((-1.4, -0.9, 1.0), (-1.4, -0.4, 1.4))
    return {**over(i), "loose": tuple(loose), "splash": thrown(i, 0.2, WELLS, 8, (55, 140), (2.4, 4.4), 4.6) if i < 6 else thrown(i, 5.4, wells, 9,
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


# ---------------------------------------------------------------------------------------------------------------------
# The exciseman's desk: high, so that he can stand at it, and full of what he measures beer with
# ---------------------------------------------------------------------------------------------------------------------
HIGHER = 0.56
WORTS = ("amber", "hopped", "pale", "porter", "hopped")


def saccharometer(f, k, long):
    """A brass float: a stem with a scale on it, the ball, and the point that is weighted."""
    f.lathe("scale", [(0.052, 0), (0.052, long * 0.62)], 10)
    for q in np.linspace(0.18, 0.56, 6):
        f.lathe("mark", [(0.056, long * q), (0.056, long * q + 0.022)], 10)
    z = long * 0.71
    f.lathe("gilt", [(0.05, z - 0.19), (0.075, z - 0.17), (0.075, z - 0.13), (0.14, z - 0.075), (0.16, z), (0.14, z + 0.075), (0.075, z + 0.14),
                     (0.062, z + 0.2),
                     (0.05, long * 0.93), (0.012, long + 0.05)], 14, crease=60)


def trial(f, k, long):
    """A tube of glass with a sample in it, froth on the sample, and a lip."""
    r, full = 0.125, long * (0.6 + 0.04 * (k * 7 % 5))
    f.lathe(WORTS[k // 2 % 5], [(r, 0), (r, full)], 12)
    f.lathe("froth", [(r + 0.004, full), (r + 0.004, full + 0.1)], 12)
    f.lathe("glass", [(r, full + 0.1), (r, long * 0.88), (r + 0.045, long * 0.9), (r + 0.045, long * 0.93), (r - 0.02, long * 0.93)], 12, crease=60)
    f.lathe("glass2", [(r - 0.02, long * 0.925), (0.02, long * 0.925)], 12)
    with f.frame(FLAT):
        f.plate("glint", [(-0.07, long * 0.14), (-0.035, long * 0.14), (-0.035, long * 0.8), (-0.07, long * 0.8)], 2 * r + 0.012)


def heat(f, k, long):
    """A thermometer with its bulb outward."""
    f.lathe("scale", [(0.06, 0), (0.06, long * 0.86)], 10)
    with f.frame(FLAT):
        f.plate("ruby", [(-0.02, long * 0.3), (0.02, long * 0.3), (0.02, long * 0.88), (-0.02, long * 0.88)], 0.13)
    f.lathe("ruby", [(0.05, long * 0.83), (0.1, long * 0.88), (0.1, long * 0.94), (0.012, long)], 12, crease=70)


def measure(f, k, long):
    (saccharometer, trial, saccharometer, trial, heat)[k % 5](f, k, long * (1.0 if k % 5 != 1 else 0.88))


def tipsy(f):
    """A round flask for a nose, as red as that of a man who has to taste everything. A spout at its end lets a drop go."""
    f.lathe("gilt", [(0.24, 0), (0.24, 0.12), (0.17, 0.16), (0.17, 0.2)], 22)
    f.ball("nose", (0, 0, 0.47), 0.34, 28)
    f.lathe("gilt", [(0.1, 0.78), (0.11, 0.86), (0.07, 0.94), (0.05, 1.0), (0.02, 1.0)], 14)
    with f.frame(move(0.17, -0.15, 0.62), aim((0, 0, 0), (0.5, -0.45, 0.6))):
        f.lathe("glint", [(0.075, 0.03), (0.05, 0.045), (0.01, 0.05)], 12)
    return 1.0


def till(f):
    """The mouth is the till: black, bound in brass, shut with a golden padlock, and what has been paid stands in it like teeth."""
    f.block("tin", (1.62, 0.42, 0.07), (0, 0, 0.02), bevel=0.02)
    for x in (-0.75, 0.75):
        f.block("gilt", (0.09, 0.44, 0.03), (x, 0, 0.065), bevel=0.01)
    for y in (-0.18, 0.18):
        f.block("gilt", (1.5, 0.04, 0.03), (0, y, 0.06))
    # The hasp, and the padlock that hangs in it
    f.block("gilt", (0.16, 0.12, 0.05), (0, 0.17, 0.08), bevel=0.015)
    f.tube("nib", curve([(-0.12, -0.02, 0.15), (-0.12, 0.12, 0.15), (0.0, 0.21, 0.15), (0.12, 0.12, 0.15), (0.12, -0.02, 0.15)], 16), 0.035, 8)
    f.block("lock", (0.4, 0.3, 0.13), (0, -0.12, 0.15), bevel=0.035)
    f.lathe("mark", [(0.05, 0.214), (0.048, 0.226), (0.01, 0.226)], 14)
    f.plate("mark", [(-0.024, 0.0), (-0.045, -0.15), (0.045, -0.15), (0.024, 0.0)], 0.012, 0.22)
    f.block("oak", (1.5, 0.3, 0.6), (0, -0.03, -0.32))
    for i in range(9):
        with f.frame(move(-0.62 + 0.155 * i, 0.12, -0.1 - 0.05 * (i % 2)), turn("x", 14)):
            f.lathe("coin", [(0.02, -0.02), (0.115, -0.02), (0.115, 0.02), (0.02, 0.02)], 16, crease=50)


def permit(f, long, bow, wide, seed):
    """A slip of paper with a red seal, curling back: what may leave the brewery."""
    long *= 0.86
    p = curve([(0, 0, 0), (bow * 0.12, 0, long * 0.5), (bow * 0.9, 0, long * 0.96)], 9)
    d = np.gradient(p[:, [0, 2]], axis=0)
    side = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    a, b = p[:, [0, 2]] + side * wide * 0.72, p[:, [0, 2]] - side * wide * 0.72
    end = p[-1, [0, 2]] - unit(np.append(d[-1], 0))[:2] * 0.13
    with f.frame(FLAT):
        f.plate("slip", [*a.tolist(), end.tolist(), *b[::-1].tolist()], 0.03)
        for i in (3, 4, 5):
            q, w = p[i, [0, 2]], unit(np.append(side[i], 0))[:2] * wide * (0.42 if i != 5 else 0.2)
            t = unit(np.append(d[i], 0))[:2] * 0.014
            f.plate("mark", [(q - w - t).tolist(), (q + w - t).tolist(), (q + w + t).tolist(), (q - w + t).tolist()], 0.045)
        x, z = p[7, [0, 2]]
        with f.frame(move(x, z, 0)):
            r = [0.105 if j % 2 else 0.125 for j in range(18)]
            f.plate("seal", [(q * math.cos(j / 18 * TAU), q * math.sin(j / 18 * TAU)) for j, q in enumerate(r)], 0.07)


def ledgers(f, high):
    """Long legs, and between them a shelf with the books of the brewery."""
    for x, y in ((-1.36, -0.8), (-1.36, 0.8), (1.26, -0.8), (1.26, 0.8)):
        with f.frame(move(x, y, 0.7)):
            f.lathe("mahogany", [(0.17, 0), (0.2, 0.06), (0.12, 0.13), (0.15, high * 0.55), (0.2, high * 0.8), (0.13, high * 0.88), (0.19, high),
                                 (0.19, high + 0.1)], 16)
    f.block("mahogany2", (2.96, 1.86, 0.1), (-0.05, 0, 0.72), bevel=0.03)
    for x, y, z, long, deep, thick, mat, turned_by in ((-0.5, -0.16, 0.89, 1.3, 1.3, 0.24, "calf", 3),
                                                       (-0.42, -0.12, 1.11, 1.1, 1.2, 0.19, "cloth", -4),
                                                       (0.68, -0.16, 0.91, 0.86, 1.3, 0.28, "cloth", 2),
                                                       (0.7, -0.1, 1.13, 0.8, 1.1, 0.16, "calf", -6)):
        with f.frame(move(x, y, z), turn("z", turned_by)):
            f.block("page", (long - 0.08, deep - 0.06, thick - 0.05), (0, 0.02, 0))
            for s in (-1, 1):
                f.block(mat, (long, deep, 0.04), (0, 0, s * (thick / 2 - 0.02)))
            f.block(mat, (long, 0.05, thick), (0, -deep / 2, 0), bevel=0.015)
            for q in (-0.32, 0.32):
                f.block("gilt", (0.05, 0.02, thick - 0.02), (q * long, -deep / 2 - 0.025, 0))


def higher(clip):
    """The drops of a clip start as much higher as the desk is. On its long legs it needs more room when it goes over."""
    def moved(i):
        out = clip(i) if clip is not fall else fall(i, HIGHER)
        if clip is fall:
            aside = seen({2: -0.12, 3: -0.3, 4: -0.44, 5: -0.3, 6: -0.22, 7: -0.18, 8: -0.08}.get(i, 0.0), 0.0)
            out["at"] = tuple(out["at"] + aside)
        if clip is not fall or i < 6:
            if "splash" in out:
                out["splash"] = tuple((x, y, z + HIGHER, r) if r else (x, y, z, r) for x, y, z, r in out["splash"])
        if out.get("blot", REST["blot"])[3]:
            x, y, z, r = out["blot"]
            out["blot"] = (x, y, z + HIGHER, r * 0.9)
        return out
    return moved


EXCISE = {
    "mahogany": stuff((166, 82, 58), (58, 20, 14), 1.0, 0.55),
    "mahogany2": stuff((126, 58, 48), (44, 14, 14), 1.0, 0.5),
    "panel": stuff((196, 106, 70), (66, 26, 14), 1.0, 0.5),
    "tambour": stuff((138, 64, 50), (46, 16, 14), 1.0, 0.45),
    "tambour2": stuff((160, 78, 56), (50, 18, 14), 1.0, 0.45),
    "tin": stuff((62, 62, 82), (18, 16, 26), 1.0, 0.3),
    "lock": stuff((255, 208, 78), (104, 58, 6), 1.0, 0.2),
    "baize": stuff((76, 108, 176), (14, 26, 66), 1.0, 0.35),
    "scale": stuff((255, 240, 204), (84, 62, 40), 0.9, 0.0, 0.8),
    "mark": stuff((48, 36, 44), (22, 14, 20), 1.0, 0.0, 0.0),
    "glass": stuff((190, 236, 232), (22, 66, 74), 0.95, 0.1, 0.8),
    "amber": stuff((250, 156, 44), (110, 46, 4), 1.0, 0.1, 0.8),
    "pale": stuff((255, 214, 92), (112, 66, 8), 1.0, 0.1, 0.8),
    "hopped": stuff((158, 190, 84), (44, 62, 14), 1.0, 0.1, 0.8),
    "porter": stuff((128, 66, 48), (42, 16, 12), 1.0, 0.15, 0.8),
    "ruby": stuff((214, 54, 48), (76, 8, 14), 1.0, 0.1, 0.8),
    "froth": stuff((255, 248, 230), (96, 76, 56), 0.5, 0.0, 0.7),
    "nose": stuff((240, 88, 56), (92, 14, 12), 1.0, 0.3),
    "coin": stuff((255, 208, 84), (104, 58, 6), 1.0, 0.15),
    "slip": stuff((255, 246, 224), (84, 64, 48), 0.7, 0.0, 0.8, True),
    "seal": stuff((212, 44, 44), (76, 8, 14), 1.0, 0.0, 0.7),
    "calf": stuff((198, 134, 78), (70, 36, 14), 1.0, 0.4),
    "cloth": stuff((204, 58, 52), (72, 10, 14), 1.0, 0.4),
    "page": stuff((255, 242, 212), (90, 68, 46), 0.7, 0.35),
    # What it weeps and drips is wort, and what comes down on it is a notice
    "cobalt": stuff((236, 140, 40), (104, 42, 6), 1.0, 0.1, 0.7),
    "sky": stuff((255, 226, 150), (104, 42, 6), 1.0, 0.0, 0.0, True),
    "blotting": stuff((255, 244, 216), (90, 68, 46), 0.9, 0.0, 0.9, True),
    "soaked": stuff((250, 204, 120), (120, 72, 20), 1.0, 0.0, 0.5, True),
}
_plain = entry(measure, **EXCISE)
FOES["quill_excise"] = {**_plain, "make": functools.partial(pig, measure, NOSE=tipsy, MOUTH=till, TUFT=permit, UNDER=ledgers, high=HIGHER),
                        "clips": {name: higher(clip) for name, clip in _plain["clips"].items()}}


# ---------------------------------------------------------------------------------------------------------------------
# The double desk: two that sit back to back and check each other's sums, a light one and a dark one, grown together under one round tambour
# ---------------------------------------------------------------------------------------------------------------------
class Dyed(Foe):
    """Builds with other stuffs under the same names: `dye` says which."""
    dye = {}

    def add(self, mat, *args, **more):
        return super().add(self.dye.get(mat, mat), *args, **more)


TURNED = 112.0  # how the second desk is turned against the first: the two faces look past the viewer on either side
HUB, ROUND, DOME = 0.62, 1.2, 1.24  # the middle of the tambour behind the first desk's slope, its radius and its height
OTHER = {name: name + "_b" for name in ("mahogany", "mahogany2", "panel", "baize", "lid", "crest", "plume", "plume2", "tambour", "tambour2", "cobalt")}
PAIR = dict(
    REST, at=tuple(seen(0.0, 0.6)), wave=2.2, back=0.0, toward=(0.0, 0.0),  # where the quills point when `back` is 1: degrees on the picture, and up
    lids2=(58.0, 58.0), brow2=-8.0, look2=(14.0, 0.0), pupil2=(0.05, 0.3), jaw2=0.1, snout2=8.0, crest2=0.0, ink2=1.0,
    part=(0.0, 0.0),  # how far each desk has torn itself off
    nod=(0.0, 0.0),  # and degrees that its nose is up
    hub=0.0,  # how far the middle has sunk
    lean=0.0,
)


@functools.lru_cache(maxsize=None)
def twin_sockets():
    """Where the quills stand on the round tambour: spread evenly, none before the two faces. As `sockets`."""
    rng = np.random.default_rng(11)
    out, n = [], 96
    for k in range(n):
        up = 0.16 + 0.84 * (k + 0.5) / n
        a = k * 2.39996
        flat = math.sqrt(1 - up * up)
        way = v(math.cos(a) * flat, math.sin(a) * flat, up)
        # The slopes look along 180 degrees and along 180 + TURNED
        off = min(abs((math.degrees(a) - 180 - q + 180) % 360 - 180) for q in (0, TURNED))
        if off < 52 and up < 0.8:
            continue
        p = v(way[0] * ROUND, way[1] * ROUND, HIGH + way[2] * DOME)
        rest = unit(way * v(0.8, 0.8, 1) + v(0, 0, 0.5) + rng.uniform(-0.07, 0.07, 3))
        out.append((p - way * 0.06, rest, unit(way + v(0, 0, 0.1)), (1.35 + 0.85 * up) * (1.0 if k % 2 else 0.82) * rng.uniform(0.95, 1.05), k / n))
    return out


def twin_frames(p):
    """The frame of the middle, and of the two desks: x runs from the nose of each to the middle, whose place is (0, 0)."""
    x, y, z = p["at"]
    base = move(x, y, z) @ turn("z", p["yaw"])
    whole = base @ move(0, 0, p["lift"]) @ turn("y", p["rock"]) @ turn("x", p["lean"])
    hub = whole @ move(0, 0, -p["hub"])
    desks, floors = [], []
    for k, turned_by in enumerate((0.0, TURNED)):
        away = turn("z", turned_by) @ move(-HUB - p["part"][k], 0, 0)
        # When the middle gives way, a desk goes down behind and its nose up, about its castors
        desks.append(whole @ away @ move(-1.36, 0, LOW) @ turn("y", p["nod"][k]) @ move(1.36, 0, -LOW))
        floors.append(base @ away)
    return hub, desks, floors


def twin_quills(p):
    hub = twin_frames(p)[0]
    eye = EYE @ hub[:3, :3]
    a, b = (math.radians(q) for q in p["toward"])
    goal = (SHEET[:3, 0] * math.cos(a) + SHEET[:3, 1] * math.sin(a)) * math.cos(b) + SHEET[:3, 2] * math.sin(b)
    goal = goal @ hub[:3, :3]
    out = []
    for k, (at, rest, up, long, u) in enumerate(twin_sockets()):
        way = blend(rest, up, p["flare"])
        if p["back"]:
            way = blend(way, unit(goal + 0.42 * unit(at - v(0, 0, HIGH + 0.5))), p["back"])
        if p["shake"]:
            way = unit(way + 0.05 * p["shake"] * v(math.sin(k * 2.4), math.sin(k * 5.1), math.sin(k * 3.3)))
        sway = p["wave"] * math.sin(TAU * (u * 1.15 - p["ripple"]))
        out.append(hub @ move(*at) @ turn("y", sway) @ move(*(-at)) @ aim(at, way, np.cross(way, eye)))
    return out


def dome(f):
    """The round tambour: staves that run up to a knob."""
    n, m, staves = 9, 6, 26
    for k in range(staves):
        pts = []
        for i in range(n):
            t = i / (n - 1) * 0.94
            for j in range(m):
                q = j / (m - 1)
                a = (k + 0.03 + 0.94 * q) / staves * TAU
                r = ROUND + 0.055 * math.sin(math.pi * q) ** 0.6
                c = math.cos(t * math.pi / 2)
                pts.append((r * c * math.cos(a), r * c * math.sin(a), HIGH - 0.02 + (DOME + r - ROUND) * math.sin(t * math.pi / 2)))
        tri = [w for i in range(n - 1) for j in range(m - 1) for q in (i * m + j,) for w in ((q, q + 1, q + m), (q + 1, q + m + 1, q + m))]
        f.add("tambour" if k % 2 else "tambour2", pts, tri, True)
    with f.frame(move(0, 0, HIGH + DOME)):
        f.lathe("gilt", [(0.2, -0.07), (0.22, 0.0), (0.1, 0.05), (0.13, 0.13), (0.05, 0.2), (0.02, 0.2)], 18)


def half_desk(f, p):
    """The front of a desk: its slope with the face, one drawer on either side, and the mouth."""
    mid = (LOW + HIGH) / 2
    f.block("mahogany", (2.1, 2.1, HIGH - LOW), (-0.65, 0, mid), bevel=0.05)
    f.block("mahogany2", (2.2, 2.26, 0.12), (-0.69, 0, LOW + 0.04), bevel=0.04)
    f.block("mahogany2", (2.12, 2.2, 0.09), (-0.69, 0, HIGH), bevel=0.035)
    with f.frame(UPRIGHT):
        f.plate("mahogany", [(CHIN[0] + 0.03, HIGH), (0.0, HIGH), (0.0, BROW[2] - 0.1), (BROW[0], BROW[2])], 2.06)
    for y, back in ((-1.05, 0), (1.05, 180)):
        with f.frame(move(-0.79, y, mid + 0.03), turn("z", back), turn("x", 90)):
            drawer_front(f, 1.36, 0.42)
    for x in (-1.66, 0.36):
        for y in (-1.04, 1.04):
            f.block("gilt", (0.17, 0.17, 0.42), (x, y, mid + 0.03), bevel=0.03)
    f.block("hole", (0.08, 1.6, 0.44), (-1.67, 0, mid + 0.03))
    with f.frame(move(-1.68 - p["jaw"], 0, mid + 0.02), turn("y", -90), turn("z", 90)):
        drawer(f)
    f.tube("mahogany2", [v(BROW[0] - 0.02, y, BROW[2] + 0.02) for y in np.linspace(-1.05, 1.05, 9)], 0.09, 10)
    return face(f, p)


def twins(PEN, **change):
    p = {**PAIR, **change}
    f = Dyed()
    hub, desks, floors = twin_frames(p)
    second = {**p, **{k: p[k + "2"] for k in ("lids", "brow", "look", "pupil", "jaw", "snout", "crest", "ink")}}
    with f.frame(hub):
        f.lathe("mahogany2", [(0.05, LOW - 0.02), (ROUND + 0.06, LOW - 0.02), (ROUND + 0.1, LOW + 0.1), (ROUND + 0.02, LOW + 0.14), (ROUND + 0.02, HIGH - 0.06),
                              (ROUND + 0.09, HIGH - 0.02), (ROUND + 0.04, HIGH + 0.04), (0.05, HIGH + 0.04)], 40)
        dome(f)
    tips = []
    for k, (q, desk, ground) in enumerate(zip((p, second), desks, floors)):
        f.dye = OTHER if k else {}
        with f.frame(ground):
            for y in (-0.8, 0.8):
                castor(f, (-1.36, y, 0), p["swivel"][2 * k + (y > 0)], p["wheels"])
        with f.frame(desk):
            tips.append(half_desk(f, q))
            eye = EYE @ desk[:3, :3]
            brows = []
            for c in (-1, 0, 1):
                at = v(BROW[0] + 0.04, c * 0.62, BROW[2] + 0.04)
                way = unit(v(-0.1, 0.4 * c, 1.0))
                sway = p["wave"] * 0.8 * math.sin(TAU * (0.3 * k - 0.08 - p["ripple"])) + q["crest"]
                brows.append((desk @ move(*at) @ turn("y", sway) @ aim((0, 0, 0), way, np.cross(way, eye)), 1.3 - 0.16 * abs(c)))
        for i, (m, long) in enumerate(brows):
            with f.passing(m):
                plume(f, long, 0.5, 0.19, i + 3 * k)
        f.dye = {}
    # One castor behind, for the middle
    with f.frame(move(*p["at"]) @ turn("z", p["yaw"])):
        castor(f, tuple(turn("z", TURNED / 2)[:3, :3] @ v(0.8, 0, -p["hub"] * 0.6)), 40.0, p["wheels"])
    loose = dict(p["loose"])
    for k, (m, q) in enumerate(zip(twin_quills(p), twin_sockets())):
        # Each has the pens on its own side: goose for the light one, blue for the dark one
        f.dye = OTHER if (q[0] @ RIGHT) > 0.02 else {}
        with f.passing(loose.get(k, m)):
            PEN(f, k, q[3])
    f.dye = {}
    drip = p["drop"]
    tip = tips[0]
    bead(f, tip + v(0, 0, -0.09 * min(drip, 1) - (tip[2] - 0.12) * max(drip - 1, 0.0) ** 2), 0.1 * min(drip, 1) ** 0.5 if 0.02 < drip < 1.98 else 0.0)
    for k, (x, y, z, r) in enumerate(p["splash"]):
        f.dye = OTHER if k % 2 else {}
        bead(f, (x, y, z), r, unit(v(math.sin(k * 2.2), 0, 1)))
    f.dye = {}
    splat(f, p["blot"][:3], p["blot"][3])
    pool(f, seen(*p.get("pool", (-1.8, -1.0)), 0.01), 0.7 * p["puddle"])
    f.dye = OTHER
    pool(f, seen(*p.get("pool2", (1.6, -1.0)), 0.012), 0.62 * p["puddle"])
    f.dye = {}
    return f


def pair_idle(i):
    """They check each other's work: first one looks across at the other, then the other looks back, and neither trusts what it sees."""
    w = i / 24 * TAU
    a = math.sin(w)
    look = through([(0, (-25.0, 0.0)), (4, (-25.0, 0.0)), (7, (-58.0, 4.0)), (13, (-58.0, 4.0)), (16, (-25.0, 0.0)), (24, (-25.0, 0.0))], i)
    look2 = through([(0, (14.0, 0.0)), (9, (14.0, 0.0)), (12, (62.0, 4.0)), (18, (62.0, 4.0)), (22, (14.0, 0.0)), (24, (14.0, 0.0))], i)
    shut, shut2 = {5: 24.0}.get(i, 60.0 + 2 * a), {10: 24.0, 20: 20.0}.get(i, 58.0 - 2 * a)
    return dict(ripple=i / 24, lift=0.02 * a, lids=(shut, shut), lids2=(shut2, shut2), look=look, look2=look2, brow=16.0, drop=i / 16 if i <= 16 else
                min(1 + (i - 16) / 4, 2.0), snout=8 + 1.2 * math.sin(w - 0.6), snout2=8 + 1.2 * math.sin(w + 1.4))


PAIRED = {**PAIR, **pair_idle(0)}


def pair_act(i, poses, **fixed):
    return {**PAIRED, **play(i, PAIRED, poses, **fixed)}


def pair_wells(p=None):
    """Where the four wells are in the hall."""
    return [tuple(float(q) for q in (desk @ np.array([-1.1, y, 2.6, 1]))[:3]) for y in (-0.5, 0.5) for desk in twin_frames(p or PAIRED)[1]]


def pair_hit(i):
    """All four wells spill, every pen stands on end. Then each looks at the other: that was your mistake."""
    x, y, _ = PAIR["at"]
    wide = dict(lids=(112.0, 118.0), lids2=(116.0, 110.0), pupil=(0.0, 0.0), pupil2=(0.0, 0.0), ink=0.62, ink2=0.62, brow=-14.0, brow2=-14.0)
    back = dict(wide, at=(x + 0.16, y, 0.3), rock=8.0, lift=0.06, look=(-20.0, 8.0), look2=(10.0, 8.0), jaw=0.5, jaw2=0.5, snout=32.0, snout2=32.0,
                flare=1.0, shake=1.0, crest=-10.0, crest2=-10.0, wheels=-60.0, wave=0.0)
    over = dict(wide, at=(x + 0.18, y, 0.0), rock=-3.0, lift=-0.1, look=(-40.0, 0.0), look2=(40.0, 0.0), jaw=0.3, jaw2=0.24, snout=-2.0, snout2=-2.0,
                flare=0.8, shake=-1.0, crest=14.0, crest2=14.0, wheels=-50.0, wave=0.0)
    blame = dict(at=(x + 0.08, y, 0.0), lids=(48.0, 48.0), lids2=(48.0, 48.0), look=(-62.0, 0.0), look2=(66.0, 0.0), brow=24.0, brow2=24.0, jaw=0.3,
                 jaw2=0.02, ink=0.95, ink2=0.95, flare=0.3, wheels=-20.0, wave=2.0)
    return pair_act(i, [(0, {}), (1.4, back), (3, over), (4.4, blame), (5.4, dict(blame, jaw=0.05, jaw2=0.3)), (7, {})], drop=0.0,
                    splash=thrown(i, 0.2, pair_wells(), 5, (66, 114), (2.4, 4.4), 5.5))


def pair_strike(i):
    """For once they agree. They squat, swing round together, and all their pens go into the hero at once."""
    x, y, _ = PAIR["at"]
    grim = dict(brow=24.0, brow2=24.0, drop=0.0)
    squat = dict(grim, lift=-0.12, lids=(36.0, 36.0), lids2=(36.0, 36.0), look=(-56.0, 0.0), look2=(60.0, 0.0), flare=-0.15, crest=16.0, crest2=16.0,
                 jaw=0.0, jaw2=0.0)
    spin = dict(grim, at=tuple(seen(-0.32, 0.7)), yaw=30.0, rock=4.0, lids=(54.0, 54.0), lids2=(54.0, 54.0), look=(10.0, 0.0), look2=(40.0, 0.0), flare=0.8,
                back=0.1, toward=(150.0, 0.0), swivel=(70.0, 70.0, -80.0, -80.0), wheels=90.0, crest=-6.0, crest2=-6.0)
    ready = dict(grim, at=tuple(seen(0.04, 0.7)), yaw=58.0, rock=-4.0, lids=(48.0, 48.0), lids2=(48.0, 48.0), look=(30.0, 0.0), look2=(62.0, 0.0), flare=0.9,
                 back=0.34, toward=(130.0, 0.0), swivel=(60.0, 60.0, 40.0, 40.0), wheels=120.0, crest=8.0, crest2=8.0)
    ram = dict(grim, at=tuple(seen(-0.46, 0.7)), yaw=66.0, rock=3.0, lids=(66.0, 66.0), lids2=(66.0, 66.0), look=(38.0, 4.0), look2=(66.0, 4.0), flare=0.0,
               back=1.0, toward=(177.0, 0.0), swivel=(60.0, 60.0, 40.0, 40.0), wheels=-40.0, crest=-20.0, crest2=-20.0, jaw=0.34, jaw2=0.34, snout=18.0)
    push = {**ram, "at": tuple(seen(-0.48, 0.7)), "rock": -2.0, "shake": 1.0, "crest": 14.0, "crest2": 14.0, "jaw": 0.12, "jaw2": 0.12,
            "lids": (44.0, 44.0), "lids2": (44.0, 44.0)}
    off = dict(at=tuple(seen(-0.34, 0.65)), yaw=28.0, rock=-2.0, look=(0.0, 0.0), look2=(30.0, 0.0), flare=0.4, back=0.3, toward=(130.0, 0.0),
               swivel=(50.0, 40.0, 40.0, 40.0), wheels=20.0, crest=4.0, crest2=4.0)
    home = dict(yaw=-2.5, rock=0.6, flare=0.06, crest=-3.0, crest2=-3.0, toward=(130.0, 0.0))
    return pair_act(i, [(0, {}), (2, squat), (4, spin), (5.3, ready), (7, ram), (8.2, push), (10.2, off), (12, home), (13, {})], drop=0.0,
                    blot={7: (*seen(-3.0, -1.6, 1.95), 0.45), 8: (*seen(-2.82, -1.6, 1.95), 0.52), 9: (*seen(-3.1, -1.6, 1.85), 0.3)}.get(
                        i, (0.0, 0.0, 0.0, 0.0)), splash=thrown(i, 6.6, (tuple(seen(-3.05, -1.0, 1.95)),), 12, (-10, 74), (1.6, 4.0), 4.2))


def pair_lying(k):
    """As `lying`, before the two noses and between them."""
    rng = np.random.default_rng(500 + k)
    socks = twin_sockets()
    long, n = socks[k][3], len(socks)
    a = math.radians(rng.uniform(-22, 22) + (0 if k % 3 else 180))
    x = -2.3 + 4.6 * ((k * 31) % n) / n
    deep = rng.uniform(-1.5, -0.7) if k % 3 else rng.uniform(1.6, 2.6)
    way = unit(RIGHT * math.cos(a) + DEEP * math.sin(a) * 0.6 + v(0, 0, rng.uniform(0.0, 0.1)))
    foot = seen(x, deep, 0.09 + 0.3 * rng.uniform(0, 1) ** 2) - way * long / 2
    return aim(foot, way, np.cross(way, EYE)), 6.2 + 5.0 * ((k * 23) % n) / n


def pair_broken(i):
    """The two desks without the pens they lose: they pull, each its own way, until the back breaks."""
    wide = dict(lids=(112.0, 112.0), lids2=(112.0, 112.0), pupil=(0.0, 0.0), pupil2=(0.0, 0.0), brow=-14.0, brow2=-14.0)
    x, y, _ = PAIR["at"]
    jolt = dict(wide, at=(x + 0.08, y, 0.0), rock=6.0, flare=1.0, jaw=0.4, jaw2=0.4, snout=28.0, snout2=28.0, crest=-12.0, crest2=-12.0, wave=0.0)
    pull = dict(at=tuple(seen(-0.16, 0.6)), yaw=6.0, look=(-60.0, 0.0), look2=(66.0, 0.0), lids=(46.0, 46.0), lids2=(60.0, 60.0), brow=26.0, brow2=26.0,
                part=(0.12, 0.0), flare=0.4, jaw=0.05, jaw2=0.05, wheels=-90.0, swivel=(0.0, 0.0, 0.0, 0.0), nod=(-4.0, 3.0), wave=0.0)
    tug = {**pull, "at": tuple(seen(0.04, 0.6)), "yaw": -6.0, "part": (0.0, 0.12), "nod": (3.0, -4.0), "wheels": 60.0, "lids": (60.0, 60.0),
           "lids2": (46.0, 46.0)}
    crack = dict(wide, at=tuple(seen(-0.04, 0.6)), part=(0.1, 0.1), hub=0.66, nod=(27.0, 27.0), flare=1.0, shake=1.0, jaw=0.8, jaw2=0.8, snout=30.0, snout2=30.0,
                 look=(-20.0, 10.0), look2=(14.0, 10.0), crest=30.0, crest2=30.0, wave=0.0, swivel=(-40.0, 60.0, 50.0, -60.0))
    bounce = {**crack, "hub": 0.56, "nod": (21.0, 20.0), "shake": 0.0, "jaw": 0.6, "jaw2": 0.6, "crest": 6.0, "crest2": 6.0, "lids": (80.0, 80.0),
              "lids2": (80.0, 80.0)}
    dazed = {**crack, "hub": 0.68, "nod": (25.0, 25.0), "shake": 0.0, "jaw": 0.7, "jaw2": 0.66, "crest": 14.0, "crest2": 14.0, "flare": 0.8,
             "lids": (50.0, 50.0), "lids2": (50.0, 50.0), "look": (-50.0, 0.0), "look2": (56.0, 0.0), "ink": 0.6, "ink2": 0.6}
    end = {**dazed, "lids": (3.0, 3.0), "lids2": (3.0, 3.0), "brow": 0.0, "brow2": 0.0, "snout": -14.0, "snout2": -14.0, "ink": 0.4, "ink2": 0.4,
           "crest": 34.0, "crest2": 34.0}
    return pair_act(i, [(0, {}), (1.4, jolt), (3, pull), (4.6, tug), (6, crack), (7.4, bounce), (8.6, dazed), (11, dazed), (13, end), (15, end)],
                    drop=0.0)


def pair_fall(i):
    """What neither would admit: they were one desk. Its back breaks between them, and pens and ink of both run together."""
    loose, n = [], len(twin_sockets())
    for k in range(n):
        end, t0 = pair_lying(k)
        if k % 15 == 4 or i <= t0:
            continue
        held = twin_quills(pair_broken(t0))[k]
        t = min((i - t0) / 2.4, 1.0)
        way = unit(held[:3, 2] * (1 - t) ** 1.5 + end[:3, 2] * (1 - (1 - t) ** 1.5) + 1e-6)
        at = held[:3, 3] * (1 - t) + end[:3, 3] * t + v(0, 0, 1.3 * t * (1 - t))
        far = at + way * twin_sockets()[k][3]
        at = at + v(0, 0, max(0.09 - min(at[2], far[2]), 0.0)) + DEEP * max(-1.7 - min(at.dot(DEEP), far.dot(DEEP)), 0.0)
        loose.append((k, aim(at, way, np.cross(way, EYE))))
    p = pair_broken(i)
    return {**p, "loose": tuple(loose), "puddle": float(np.interp(i, [7, 13], [0, 1])),
            "splash": thrown(i, 0.2, pair_wells(), 8, (70, 112), (2.4, 4.2), 4.6) if i < 5.6 else thrown(i, 5.6, pair_wells(), 9, (72, 108), (2.4, 4.0), 5.0)}


FOES["quill_double"] = dict(
    make=functools.partial(twins, pen), clips=dict(idle=pair_idle, hit=pair_hit, strike=pair_strike, fall=pair_fall), room=(70, 10, 18), **VIEW,
    stuffs={**STUFF, "mahogany": stuff((232, 164, 92), (92, 48, 16), 1.0, 0.4), "mahogany2": stuff((206, 134, 72), (84, 42, 14), 1.0, 0.4),
            "panel": stuff((248, 190, 116), (96, 54, 20), 1.0, 0.35), "baize": stuff((206, 66, 62), (78, 10, 20), 1.0, 0.3),
            "tambour": stuff((222, 152, 84), (88, 46, 16), 1.0, 0.35), "tambour2": stuff((150, 84, 66), (54, 22, 18), 1.0, 0.4),
            "mahogany_b": stuff((112, 74, 96), (34, 16, 34), 1.0, 0.45), "mahogany2_b": stuff((90, 56, 78), (28, 12, 28), 1.0, 0.4),
            "panel_b": stuff((146, 98, 118), (44, 20, 40), 1.0, 0.4), "baize_b": stuff((78, 150, 150), (10, 48, 52), 1.0, 0.3),
            "lid_b": stuff((206, 222, 236), (40, 50, 76), 0.9, 0.25), "crest_b": stuff((120, 160, 226), (22, 36, 88), 1.0, 0.0, 0.8, True),
            "plume_b": stuff((150, 186, 240), (26, 42, 96), 1.0, 0.0, 0.7), "plume2_b": stuff((96, 130, 204), (20, 32, 84), 1.0, 0.0, 0.7),
            "tambour_b": stuff((112, 74, 96), (34, 16, 34), 1.0, 0.45), "tambour2_b": stuff((90, 56, 78), (28, 12, 28), 1.0, 0.4),
            "cobalt_b": stuff((220, 60, 66), (84, 8, 22), 1.0, 0.1, 0.7)})


# ---------------------------------------------------------------------------------------------------------------------
# The draughtsman's table: on trestles, with a plan on its slope and all that draws and measures in its back
# ---------------------------------------------------------------------------------------------------------------------
TEES = (22, 35, 48)  # the sockets in the middle of the back that hold a T-square
SQUARES = (9, 16, 28, 41, 54)  # and those with a large set square


def pencil(f, k, long):
    """Six-sided, sharpened, with the lead out."""
    r = 0.075
    f.lathe(("yellow", "lacquer", "cobalt")[k % 3], [(r, 0), (r, long * 0.8)], 6, smooth=False)
    f.lathe("boxwood", [(r, long * 0.8), (r * 0.36, long * 0.94)], 8)
    f.lathe("lead", [(r * 0.38, long * 0.94), (0.008, long + 0.02)], 8)


def dividers(f, k, long):
    """Two legs of brass that end in steel points, half open, and the joint they turn on near the body."""
    f.lathe("gilt", [(0.045, 0), (0.05, long * 0.2), (0.075, long * 0.22), (0.075, long * 0.25), (0.05, long * 0.27)], 10)
    with f.frame(FLAT, move(0, long * 0.34, 0)):
        f.lathe("gilt", [(0.05, -0.06), (0.135, -0.06), (0.135, 0.06), (0.05, 0.06)], 18)
        f.lathe("nib", [(0.02, 0.06), (0.05, 0.06), (0.045, 0.085), (0.01, 0.085)], 10)
        for s in (-1, 1):
            a, b, e = v(s * 0.06, 0.06), v(s * 0.15, long * 0.38), v(s * 0.17, long * 0.68)
            f.plate("gilt", [(a[0] - 0.06, a[1]), (a[0] + 0.06, a[1]), (b[0] + 0.052, b[1]), (b[0] - 0.052, b[1])], 0.07)
            f.plate("nib", [(b[0] - 0.046, b[1]), (b[0] + 0.046, b[1]), (e[0] + 0.006, e[1]), (e[0] - 0.006, e[1])], 0.045)


def rule(f, k, long):
    """A scale of box wood with its divisions."""
    with f.frame(FLAT):
        f.plate("scale", [(-0.085, 0), (0.085, 0), (0.085, long * 0.96), (-0.085, long * 0.96)], 0.035)
        for j in range(9):
            z = long * (0.2 + 0.082 * j)
            f.plate("mark", [(0.085, z), (0.085, z + 0.024), (0.0 if j % 4 == 0 else 0.035, z + 0.024), (0.0 if j % 4 == 0 else 0.035, z)], 0.045)


def corner(f, a, b, c, wide, mat="celluloid"):
    """A set square: three bars about an open middle."""
    pts = [v(*q) for q in (a, b, c)]
    mid = sum(pts) / 3
    inner = [q + (mid - q) * wide for q in pts]
    for i in range(3):
        j = (i + 1) % 3
        f.plate(mat, [pts[i][:2].tolist(), pts[j][:2].tolist(), inner[j][:2].tolist(), inner[i][:2].tolist()], 0.04)


def setsquare(f, k, long):
    f.lathe("gilt", [(0.04, 0), (0.04, long * 0.42)], 8)
    s = 1 if k % 2 else -1
    with f.frame(FLAT):
        corner(f, (-0.3 * s, long * 0.34), (0.3 * s, long * 0.34), (-0.3 * s, long * 1.0), 0.42)


def tee(f, k, long):
    """The T-square, the tallest of all: its head is at the outer end."""
    long *= 1.12
    with f.frame(FLAT):
        f.plate("pear", [(-0.075, 0), (0.075, 0), (0.075, long * 0.93), (-0.075, long * 0.93)], 0.04)
        f.plate("ebony", [(0.055, 0.1), (0.075, 0.1), (0.075, long * 0.92), (0.055, long * 0.92)], 0.05)
        f.block("pear", (0.78, 0.17, 0.09), (0, long * 0.95, 0), bevel=0.02)
        f.block("ebony", (0.2, 0.05, 0.11), (0, long * 0.95, 0))


def drafting(f, k, long):
    kind = tee if k in TEES else setsquare if k in SQUARES else (pencil, dividers, pencil, rule, dividers, pencil, rule)[k % 7]
    kind(f, k, long)


def lead_nose(f):
    """A carpenter's pencil for a nose, as thick as an arm, that has been sharpened with a knife."""
    f.lathe("gilt", [(0.27, 0), (0.29, 0.06), (0.27, 0.12), (0.24, 0.16)], 20)
    f.lathe("yellow", [(0.24, 0.1), (0.24, 0.74)], 8, smooth=False)
    f.lathe("lacquer", [(0.246, 0.2), (0.246, 0.27)], 8, smooth=False)
    f.lathe("boxwood", [(0.24, 0.74), (0.1, 1.14)], 8, smooth=False)
    f.lathe("lead", [(0.1, 1.14), (0.02, 1.4), (0.008, 1.4)], 10)
    return 1.4


def plan(f):
    """What lies on the slope: white lines on blue."""
    for a, b, w in (((-0.7, -0.62), (0.5, -0.62), 0.022), ((-0.7, 0.62), (0.5, 0.62), 0.022), ((-0.7, -0.62), (-0.7, 0.62), 0.022), ((-0.5, -0.76), (-0.5, 0.76), 0.014),
                    ((-0.7, 0.0), (0.6, 0.0), 0.014), ((-0.3, -0.76), (-0.3, 0.76), 0.014)):
        f.beam("chalk", (*a, 0.034), (*b, 0.034), w, 0.008, up=(0, 0, 1))
    with f.frame(move(-0.4, -0.34, 0.03)):
        f.lathe("chalk", [(0.2, 0.0), (0.2, 0.01), (0.176, 0.01), (0.176, 0.0)], 24)


def folded(f):
    """The mouth: the flat drawer for the plans, and one of them hangs out of it like a tongue."""
    drawer_front(f, 1.6, 0.4, 0.07)
    f.block("oak", (1.5, 0.34, 0.6), (0, 0, -0.32))
    way = curve([(0.18, 0.21, -0.42), (0.18, 0.235, 0.0), (0.18, 0.16, 0.12), (0.18, -0.16, 0.13), (0.18, -0.52, 0.2), (0.18, -0.66, 0.34)], 18)
    f.ribbon("baize", way, 0.72, 0.02, side=(1, 0, 0))
    for u in (-0.36, -0.12, 0.2, 0.36):
        f.ribbon("chalk", way, 0.72, 0.01, side=(1, 0, 0), u=(u, u + 0.03), lift=0.016)
        f.ribbon("chalk", way, 0.72, 0.01, side=(1, 0, 0), u=(u, u + 0.03), lift=-0.016)


def horned(f, long, bow, wide, seed):
    """The crest is a protractor between set squares of yellow celluloid."""
    long *= 0.62
    with f.frame(FLAT):
        if seed == 2:
            f.plate("scale", [(-0.03, 0), (0.03, 0), (0.03, long * 0.5), (-0.03, long * 0.5)], 0.05)
            a = np.linspace(0, math.pi, 17)
            for ro, ri, mat, thick in ((0.56, 0.36, "celluloid", 0.04), (0.56, 0.5, "mark", 0.05)):
                for j in range(16) if mat == "celluloid" else range(0, 16, 2):
                    b, c = a[j], a[j + 1] if mat == "celluloid" else a[j] + 0.05
                    f.plate(mat, [(ri * math.cos(b), long * 0.45 + ri * math.sin(b)), (ro * math.cos(b), long * 0.45 + ro * math.sin(b)),
                                  (ro * math.cos(c), long * 0.45 + ro * math.sin(c)), (ri * math.cos(c), long * 0.45 + ri * math.sin(c))], thick)
            f.block("celluloid", (1.12, 0.12, 0.04), (0, long * 0.45, 0))
        else:
            s = 1 if seed > 2 else -1
            corner(f, (-0.26 * s, 0.05), (0.3 * s, 0.05), (0.3 * s, long * 1.05), 0.42)


def trestles(f, high):
    """Two trestles, a stretcher between them, and rolled up drawings on it."""
    for x in (-1.36, 1.26):
        for s in (-1, 1):
            f.beam("mahogany", (x, s * 0.8, 0.72), (x, -s * 0.72, 0.74 + high), 0.12, 0.16, up=(1, 0, 0), bevel=0.02)
            with f.frame(move(x, s * 0.8, 0.7)):
                f.lathe("mahogany2", [(0.12, 0), (0.16, 0.04), (0.13, 0.14), (0.02, 0.16)], 12)
        with f.frame(move(x, 0, 0.74 + high / 2), turn("y", 90)):
            f.lathe("gilt", [(0.05, -0.12), (0.08, -0.12), (0.08, 0.12), (0.05, 0.12)], 14)
    f.beam("mahogany2", (-1.36, 0, 0.72), (1.26, 0, 0.72), 0.5, 0.08, bevel=0.02)
    for y, z, r, mat, x0, x1 in ((-0.3, 0.9, 0.13, "roll", -1.2, 1.24), (-0.02, 0.92, 0.15, "baize", -1.44, 1.0), (0.26, 0.9, 0.13, "roll", -1.1, 1.3),
                                 (-0.16, 1.14, 0.13, "roll", -1.0, 1.42)):
        with f.frame(aim((x0, y, z), (1, 0, 0))):
            f.lathe(mat, [(0.04, 0.02), (r - 0.03, 0.0), (r, 0.0), (r, x1 - x0), (r - 0.03, x1 - x0), (0.04, x1 - x0 - 0.02)], 16, crease=60)
            f.lathe("lacquer", [(r + 0.008, 0.9), (r + 0.008, 1.02)], 16)


def dry(name, clip):
    """A pencil does not drip. What stands in this back is broader than quills, so the desk keeps a little farther from the edges."""
    aside = {"hit": {1: (-0.06, 0), 2: (-0.12, 0), 3: (-0.06, 0)}, "strike": {7: (0.05, 0), 8: (0.03, 0)},
             "fall": {3: (0, 0.16), 4: (0, 0.38), 5: (0, 0.16)}}.get(name, {})

    def moved(i):
        p = {**clip(i), "drop": 0.0}
        right, up = aside.get(i, (0, 0))
        if p.get("loose"):
            p["loose"] = tuple((k, above(k, m)) for k, m in p["loose"])
        return {**p, "at": tuple(np.array(p["at"]) + seen(right, 0.0, up))} if i in aside else p
    return moved


def above(k, m):
    """What has dropped out lies on the floor with its broadest part, not in it."""
    half = 0.42 if k in TEES else 0.32 if k in SQUARES else 0.2 if k % 7 in (1, 4) else 0.1
    low = min(m[2, 3], m[2, 3] + m[2, 2] * sockets()[k][3]) - half * abs(m[2, 0])
    m = m.copy()
    m[2, 3] += max(0.05 - low, 0.0)
    return m


DRAUGHT = {
    "mahogany": stuff((244, 200, 130), (100, 58, 22), 1.0, 0.4), "mahogany2": stuff((214, 158, 96), (92, 50, 18), 1.0, 0.4),
    "panel": stuff((252, 216, 150), (102, 62, 24), 1.0, 0.3), "string": stuff((150, 92, 54), (80, 40, 16), 1.0, 0.0, 0.5),
    "tambour": stuff((92, 134, 188), (20, 36, 78), 1.0, 0.4), "tambour2": stuff((116, 160, 208), (22, 42, 86), 1.0, 0.4),
    "baize": stuff((52, 98, 184), (12, 24, 76), 1.0, 0.2), "chalk": stuff((240, 248, 255), (120, 150, 200), 0.6, 0.0, 0.0, True),
    "yellow": stuff((255, 202, 58), (112, 62, 4), 1.0, 0.15, 0.8), "lead": stuff((70, 72, 92), (18, 18, 30), 1.0, 0.0, 0.7),
    "celluloid": stuff((120, 214, 150), (10, 74, 50), 1.0, 0.0, 0.8, True), "pear": stuff((236, 150, 96), (92, 40, 18), 1.0, 0.2, 0.8),
    "scale": stuff((255, 240, 204), (84, 62, 40), 0.9, 0.0, 0.8), "mark": stuff((48, 36, 44), (22, 14, 20), 1.0, 0.0, 0.0),
    "roll": stuff((255, 246, 226), (84, 66, 54), 0.7, 0.2), "cobalt": stuff((84, 132, 226), (18, 28, 90), 1.0, 0.1, 0.7),
    "blotting": stuff((255, 248, 230), (90, 72, 56), 0.7, 0.0, 0.9, True),
}
_plain = entry(drafting, **DRAUGHT)
FOES["quill_compass"] = {**_plain, "make": functools.partial(pig, drafting, NOSE=lead_nose, MOUTH=folded, TUFT=horned, UNDER=trestles, high=HIGHER, SLOPE=plan),
                         "clips": {name: dry(name, higher(clip)) for name, clip in _plain["clips"].items()}}
