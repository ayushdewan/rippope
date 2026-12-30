"""The edge-runner mill, awake: a snail. The granite runner is its shell, the cast pan it grinds in its foot. Two yoke arms hold the axle of the
stone and meet at its neck, a split bearing is its head, with the joint for a mouth, and the two oil cups on top of the bearing are its eyes.
It grinds madder root, which is what the dyers had it for, and it is in no hurry.

The stone is dressed with sickle furrows, eight alike, so it can go on by one and look as before. It only lies in the pan: the arms hook over the
axle from above. When they let go, it rolls. The neck leans out of its way, and the stone keeps to the near side of it.

The shell is a part to be exchanged, and so is what lies in the pan: `snail(SHELL, MEAL, **pose)`. A shell is built around its axle, z toward the
viewer, no wider than `R` and no thicker than `T`, and has to look the same after a turn of `PITCH`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT
from kit import TAU, Foe, about, aim, curve, frames, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play

NONE = 1e-4
VIEW = dict(yaw=31, raised=8)
SHEET = facing(**VIEW)

R, T = 1.46, 0.66  # of the stone
SECTORS = 8
PITCH = 360 / SECTORS
FLOOR = 0.2  # of the pan
STONE = (0.3, 0.0, FLOOR + R)  # where its middle is at rest
PIN = v(-1.36, 0.64, 0.8)  # where the near arm is hinged to the collar of the neck, with y toward the viewer
ARM = math.hypot(STONE[0] - PIN[0], STONE[2] - PIN[2])
SLOPE = math.degrees(math.atan2(STONE[2] - PIN[2], STONE[0] - PIN[0]))

REST = dict(
    foot=(0.0, 0.0, 0.0),  # the pan: where, and how far its tail is up
    lip=1.0,  # how high its front stands
    tail=0.0,  # how far the end of the tail is bent up
    stone=STONE, roll=0.0,  # the middle of the stone, and how far it has rolled, in degrees
    tip=0.0, slew=0.0,  # how far it leans over toward the viewer, about its lower edge, and how far it is turned about the upright axis
    arms=(0.0, 0.0),  # how far the hooks are lifted off the axle, near and far
    neck=((-1.28, 0.0, 0.56), (-1.66, 0.0, 0.84), (-1.82, 0.0, 1.26), (-2.0, 0.0, 1.7)),
    head=(16.0, 2.0, 0.0),  # turned to the viewer, nose up, tilted
    gape=0.0,
    stalks=((0.74, 8.0, 24.0), (0.86, 2.0, -22.0)),  # near and far: how long, how far they lean ahead and toward the viewer
    look=(20.0, 0.0),  # where the eyes look, on top of the head: to the viewer, and up
    lids=(0.34, 0.34),  # 0 open, 1 shut
    feed=0.0,  # how many places the roots have moved up
    sparks=(0.0, 0.0, 0.0, 0.0, 90.0),  # where they fly, how large, and which way on the sheet, in degrees up from the right
    red=((0.0, 0.0, 0.0, 0.0),) * 10,  # what is thrown out of the pan
    dust=((0.0, 0.0, 0.0, 0.5, 0.0),) * 3,  # puffs: where, how old, how large
)


# ---------------------------------------------------------------------------------------------------------------------
# The stone
# ---------------------------------------------------------------------------------------------------------------------
EYE = 0.44  # radius of the part around the axle that is not dressed
SWEEP = 58.0  # how far a furrow bends round on its way out, in degrees


def furrow(r):
    """Where a furrow is at the radius `r`, in degrees from where it starts."""
    q = (np.asarray(r, float) - EYE) / (R - EYE)
    return SWEEP * q ** 1.15


def polar(r, deg):
    a = np.radians(deg)
    return np.stack([np.cos(a) * r, np.sin(a) * r], -1)


@functools.lru_cache(maxsize=None)
def land(cut=0.07, short=0.62):
    """What stands between one furrow and the next: a leaf, split from outside by a shorter furrow."""
    half = lambda r, w: np.degrees(w / 2 / r)  # a furrow is as wide outside as inside
    edge = R - 0.035
    out, back = np.linspace(EYE + 0.05, edge, 13), np.linspace(edge, short * R, 8)
    mid = lambda r: furrow(r) + PITCH / 2
    thin = cut * 0.72
    p = [polar(out, furrow(out) + half(out, cut))]
    p.append(polar(np.full(4, edge), np.linspace(furrow(edge) + half(edge, cut), mid(edge) - half(edge, thin), 5)[1:]))
    p.append(polar(back[1:], mid(back[1:]) - half(back[1:], thin)))
    p.append(polar(back[::-1], mid(back[::-1]) + half(back[::-1], thin)))
    p.append(polar(np.full(4, edge), np.linspace(mid(edge) + half(edge, thin), furrow(edge) + PITCH - half(edge, cut), 5)[1:]))
    p.append(polar(out[::-1][1:], furrow(out[::-1][1:]) + PITCH - half(out[::-1][1:], cut)))
    return np.vstack(p)


def flecks(seed=4, n=12):
    """Mica and feldspar in one leaf: outlines, and which is dark. The same in every leaf, or the stone could not go on by a furrow."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        r = EYE + (R - EYE) * (0.16 + 0.78 * ((i * 0.618) % 1))
        side = 0.27 if i % 2 else 0.73
        deg = float(furrow(r)) + PITCH * (side + rng.uniform(-0.07, 0.07))
        size, q = rng.uniform(0.022, 0.044), rng.uniform(0, 360)
        c = polar(r, deg)
        out.append((c + polar(size * rng.uniform(0.7, 1.3, 5), q + np.arange(5) * 72), i % 3 != 1))
    return out


def dressed(f):
    """One face of the stone."""
    f.lathe("furrow", [(0.3, T / 2 - 0.05), (R - 0.05, T / 2 - 0.05), (R - 0.05, T / 2 - 0.1)], 72)
    for i in range(SECTORS):
        with f.frame(turn("z", i * PITCH)):
            f.plate("granite", land(), 0.1, T / 2 - 0.05)
            for poly, dark in flecks():
                f.plate("mica" if dark else "feldspar", poly, 0.012, T / 2 + 0.002)
    f.lathe("granite", [(0.2, T / 2 - 0.04), (EYE, T / 2 - 0.04), (EYE, T / 2 + 0.0), (EYE - 0.03, T / 2 + 0.02), (0.2, T / 2 + 0.02)], 36)


def granite(f):
    f.lathe("granite", [(0.2, -T / 2 + 0.05), (R - 0.04, -T / 2 + 0.05), (R, -T / 2 + 0.1), (R, T / 2 - 0.1), (R - 0.04, T / 2 - 0.05),
                        (0.2, T / 2 - 0.05)], 108)
    # The furrows run out over the rolling edge, red from what they grind
    for i in range(SECTORS * 2):
        a = i * PITCH / 2 + float(furrow(R))
        w = 2.1 if i % 2 == 0 else 1.5
        t = np.linspace(-1, 1, 4)
        pts = [(*polar(R + 0.004, a + d), z * (T / 2 - 0.04)) for d in (-w, 0, w) for z in t]
        f.add("groove", pts, [q for k in range(2) for n in range(3) for q in ((k * 4 + n, k * 4 + n + 4, k * 4 + n + 1),
                                                            (k * 4 + n + 1, k * 4 + n + 4, k * 4 + n + 5))])
    rng = np.random.default_rng(8)
    for k in range(8):
        a0, z0, w, h = (k * 0.618 % 1) * PITCH, rng.uniform(-0.8, 0.8) * (T / 2 - 0.1), rng.uniform(0.9, 1.7), rng.uniform(0.02, 0.036)
        for i in range(SECTORS):
            a = a0 + i * PITCH
            pts = [(*polar(R + 0.003, a + w * math.cos(q)), z0 + h * math.sin(q)) for q in np.arange(5) / 5 * TAU]
            f.add("mica" if k % 4 else "feldspar", pts, [(0, 1, 2), (0, 2, 3), (0, 3, 4)])
    for side in (0, 180):
        with f.frame(turn("x", side)):
            dressed(f)
            # Let in with lead and held by eight bolts
            f.lathe("iron", [(0.05, T / 2), (0.31, T / 2), (0.31, T / 2 + 0.05), (0.28, T / 2 + 0.07), (0.05, T / 2 + 0.07)], 36)
            f.rivets("steel", [(*polar(0.23, i * PITCH), T / 2 + 0.07) for i in range(SECTORS)], 0.034)
            f.rod("steel", (0, 0, T / 2), (0, 0, T / 2 + 0.4), 0.105, segs=18)


# ---------------------------------------------------------------------------------------------------------------------
# The pan, and what is in it
# ---------------------------------------------------------------------------------------------------------------------
FRONT, BACK = -2.0, 2.16


def foot_shape(p):
    """Presses a round pan of radius 1 into the foot of a snail: blunt and high in front, drawn out to a point behind."""
    lip, tail = p["lip"], p["tail"]

    def fn(q):
        x, y, z = q[:, 0], q[:, 1], q[:, 2]
        r, a = np.hypot(x, y), np.arctan2(y, x)
        hem = np.clip(1 - z / 0.13, 0, 1) * np.clip((r - 0.9) / 0.1, 0, 1)
        k = 1 + 0.06 * np.cos(12 * a + 0.4) * hem  # the frill of the hem
        x, y = x * k, y * k
        behind, ahead = np.clip(x, 0, None), np.clip(-x, 0, None)
        gx = np.where(x > 0, BACK * x * (0.8 + 0.2 * np.minimum(x, 1.1) ** 2), -FRONT * x)
        gy = y * 0.9 * (1 - 0.62 * np.minimum(behind, 1) ** 2.2)
        front = np.clip((ahead - 0.38) / 0.62, 0, 1.1)
        gz = z * (1 + 0.6 * lip * front ** 1.6 - 0.35 * np.minimum(behind, 1) ** 2) * (1 - 0.55 * (1 - min(lip, 1)) * front)
        return np.stack([gx, gy, gz + tail * np.minimum(behind, 1.1) ** 2.5], 1)

    return fn


def pan(f, p):
    with f.shaped(foot_shape(p)):
        f.lathe("pan", [(0.2, 0.0), (1.08, 0.0), (1.12, 0.03), (1.1, 0.075), (1.0, 0.13), (0.965, 0.2), (0.97, 0.3), (0.99, 0.38)], 156, crease=60)
        f.lathe("panlip", [(0.99, 0.37), (1.055, 0.38), (1.07, 0.42), (1.055, 0.47), (0.99, 0.485), (0.95, 0.45)], 102, crease=60)
        f.lathe("pan2", [(0.955, 0.46), (0.93, 0.3), (0.88, FLOOR), (0.2, FLOOR)], 72, crease=60)
        for i in range(26):
            a = math.radians((i + 0.5) / 26 * 360)
            with f.frame(aim((math.cos(a) * 0.985, math.sin(a) * 0.985, 0.255), (math.cos(a), math.sin(a), 0))):
                f.lathe("panlip", [(0.03, -0.02), (0.03, 0.012), (0.02, 0.028), (0.004, 0.032)], 10, crease=80)


def spigot(f):
    """The tail ends in the cock that the ground stuff is drawn off by."""
    with f.frame(move(2.1, 0, 0.26), turn("y", -6)):
        f.rod("brass", (-0.2, 0, 0), (0.2, 0, 0), 0.075, segs=14)
        f.lathe("brass", [(0.02, -0.12), (0.09, -0.1), (0.11, 0.0), (0.09, 0.1), (0.045, 0.12), (0.045, 0.22), (0.02, 0.23)], 16)
        f.beam("brass", (0, -0.15, 0.25), (0, 0.15, 0.25), 0.055, 0.045, bevel=0.012)


def root(f, seed, long=0.5):
    """A piece of madder root, knotty and forked."""
    rng = np.random.default_rng(seed)
    j = lambda s: rng.uniform(-s, s, 3)
    way = [v(-long / 2, 0, 0), v(-long / 6, 0, 0.02) + j(0.035), v(long / 6, 0, 0) + j(0.035), v(long / 2, 0, 0)]
    f.tube("root", curve(way, 9), [0.055, 0.068, 0.05, 0.03], 9)
    f.tube("root", curve([way[1], way[1] + v(0.1, 0.05, 0.08), way[1] + v(0.24, 0.07, 0.17)], 5), [0.04, 0.026, 0.014], 7)


def madder(f, p):
    """Root in front of the stone, that is drawn in under it, and behind it what has come out: red and wet."""
    def heap(at, size, lumps, mat, seed):
        rng = np.random.default_rng(seed)
        a0, a1, a2 = rng.uniform(0, TAU, 3)

        def fn(q):
            a, r = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
            z = q[:, 2] * (1 + lumps * (np.sin(3 * a + a0) * r + np.sin(7 * q[:, 0] + a1) * 0.5 + np.sin(9 * q[:, 1] + a2) * 0.4))
            return np.stack([q[:, 0], q[:, 1], z], 1)

        with f.frame(move(*at), scale(*size)), f.shaped(fn):
            t = np.radians(np.linspace(0, 86, 9))
            f.lathe(mat, [(math.cos(q), math.sin(q) ** 1.3) for q in t], 26, crease=170)

    x = STONE[0]
    heap((x - 0.92, 0, FLOOR), (0.6, 0.68, 0.56), 0.16, "madder", 1)
    heap((x - 0.55, -0.42, FLOOR), (0.5, 0.26, 0.24), 0.2, "madder", 2)
    heap((x + 0.8, 0, FLOOR), (0.62, 0.42, 0.36), 0.1, "pulp", 3)
    heap((x + 0.4, -0.42, FLOOR), (0.5, 0.2, 0.24), 0.16, "pulp", 5)
    # Pieces lie on the heap in rows and go in one behind the other
    way = curve([(x - 1.24, 0, FLOOR + 0.34), (x - 1.0, 0, FLOOR + 0.4), (x - 0.74, 0, FLOOR + 0.24), (x - 0.48, 0, FLOOR + 0.02)], 60)
    for k, (y, deg, off) in enumerate(((-0.5, 20, 0.0), (-0.22, -35, 0.5), (0.2, 30, 0.25))):
        for i in range(3):
            s = min((i + off + p["feed"]) / 3.0, 1.0)
            at = way[min(int(s * 59), 59)]
            on = min(s * 6, 1.0) * (1 - max(s - 0.82, 0) / 0.18)
            with f.passing(move(at[0], y, at[2] + 0.02), turn("y", 40 * max(s - 0.4, 0)), turn("z", 60 + deg), scale(max(on, NONE))):
                root(f, k + 3)


def scraper(f):
    """A share on a bent arm that keeps the edge of the stone clean."""
    a = math.radians(-37)
    tip = v(STONE[0] + math.cos(a) * (R + 0.03), 0, STONE[2] + math.sin(a) * (R + 0.03))
    base = v(1.78, 0, 0.3)
    f.tube("iron", curve([base, base + v(0.05, 0, 0.2), tip + v(0.2, 0, -0.02), tip + v(0.08, 0, 0)], 14), 0.055, 12)
    with f.frame(move(*tip), turn("y", 37)):
        f.block("steel", (0.05, T * 0.94, 0.22), (0.05, 0, 0), bevel=0.012)
        for y in (-0.16, 0.16):
            f.rivets("brass", [(0.075, y, 0)], 0.035, way=(1, 0, 0))


# ---------------------------------------------------------------------------------------------------------------------
# Yoke, neck and head
# ---------------------------------------------------------------------------------------------------------------------
def yoke(f, lift, s):
    """An arm from the collar to the axle. Its end is a hook with a brass step in it, open below."""
    y = s * PIN[1]
    with f.frame(move(PIN[0], y, PIN[2]), turn("y", -SLOPE - lift), turn("x", 90)):  # x along the arm, y up, z toward the viewer
        n = ARM
        r = 0.215
        bow = lambda x: 0.05 * math.sin(math.pi * x / n)
        top = [(x, bow(x) + 0.12 - 0.035 * math.sin(math.pi * x / n)) for x in np.linspace(0.0, n - 0.24, 9)]
        low = [(x, bow(x) - 0.12 + 0.035 * math.sin(math.pi * x / n)) for x in np.linspace(n - 0.24, 0.0, 9)]
        head = [(n + r * math.cos(q), r * math.sin(q)) for q in np.radians(np.linspace(152, -62, 15))]
        slot = [(n + 0.115 * math.cos(q), 0.115 * math.sin(q)) for q in np.radians(np.linspace(-20, 200, 13))]
        chin = [(n - 0.2, -0.17)]
        back = [(-0.16 * math.sin(q), -0.16 * math.cos(q)) for q in np.radians(np.linspace(20, 160, 7))]
        poly = [*top, *head, (n + 0.115, -0.2), *slot, (n - 0.115, -0.2), *chin, *low, *back]
        f.plate("pan", poly, 0.1)
        # A raised rib along it, the step of the axle, and the oil hole above
        f.plate("panlip", [(x, bow(x) + 0.03) for x in np.linspace(0.24, n - 0.32, 8)] + [(x, bow(x) - 0.03) for x in np.linspace(n - 0.32, 0.24, 8)],
                0.03, -s * 0.06 if s > 0 else 0.06)
        f.lathe("brass", [(0.105, -0.075), (0.165, -0.075), (0.165, 0.075), (0.105, 0.075)], 24, arc=(-20, 200))
        f.lathe("brass", [(0.02, -0.09), (0.13, -0.09), (0.145, -0.06), (0.145, 0.06), (0.13, 0.09), (0.02, 0.09)], 20)
        f.lathe("steel", [(0.02, -0.13), (0.06, -0.13), (0.06, 0.13), (0.02, 0.13)], 6, smooth=False)
        with f.frame(move(n + 0.02, r - 0.02, 0), turn("x", -90)):
            f.lathe("brass", [(0.05, 0.0), (0.05, 0.05), (0.075, 0.07), (0.075, 0.13), (0.02, 0.15)], 12)


def neck(f, pts):
    """A cast gooseneck with ribs, thinner toward the head. Returns the frame at its end."""
    way = curve(pts, 34)
    fr = frames(way, up=(1, 0, 0))
    rad = lambda t: 0.5 - 0.23 * t ** 0.7 + 0.03 * math.cos(t * 5.5)
    f.tube("pan", way, [rad(i / 33) for i in range(34)], 28, up=(1, 0, 0))
    for k in range(5):
        i = 7 + k * 5
        r = rad(i / 33)
        with f.frame(fr[i]):
            f.lathe("panlip" if k == 0 else "pan", [(r - 0.02, -0.05), (r + 0.035, -0.035), (r + 0.05, 0.0), (r + 0.035, 0.035), (r - 0.02, 0.05)],
                    28)
    return way[-1]


def collar(f):
    """Holds the neck and the pins of both arms."""
    f.beam("iron", (PIN[0], -PIN[1] - 0.02, PIN[2]), (PIN[0], PIN[1] + 0.02, PIN[2]), 0.11, 0.11, bevel=0.02)


HEAD = [(0.05, -0.46), (0.24, -0.43), (0.36, -0.3), (0.41, -0.08), (0.405, 0.12), (0.36, 0.3), (0.3, 0.42), (0.25, 0.46)]  # radius and how far ahead


def half(f, up, gape):
    """The cap or the foot of the bearing: half a barrel with a flange, its bolts, half of the brass bush at the mouth, and what one sees inside."""
    s = 1 if up else -1
    ahead = aim((0, 0, 0), (-1, 0, 0))  # x is up, y away from the viewer, z ahead
    with f.frame(move(0.4, 0, 0), turn("y", gape), move(-0.4, 0, 0), scale(1, 1, s)):
        with f.frame(ahead):
            f.lathe("pan", [(r * 0.97, z) for r, z in HEAD], 30, crease=70, arc=(-90, 90))
            # Two bands cast on it
            for z in (-0.18, 0.2):
                r = float(np.interp(z, [q[1] for q in HEAD], [q[0] for q in HEAD])) * 0.97
                f.lathe("pan", [(r - 0.01, z - 0.045), (r + 0.03, z - 0.035), (r + 0.03, z + 0.035), (r - 0.01, z + 0.045)], 26, arc=(-90, 90))
            f.lathe("brass", [(0.19, 0.36), (0.25, 0.42), (0.3, 0.46), (0.3, 0.52), (0.24, 0.55), (0.17, 0.53), (0.15, 0.45)], 24, arc=(-90, 90),
                    crease=60)
            f.lathe("maw", [(0.18, 0.43), (0.02, 0.42)], 18, arc=(-90, 90))
        z = [q[1] for q in HEAD]
        out = [(-a, (np.interp(a, z, [q[0] for q in HEAD]) + 0.075)) for a in np.linspace(-0.4, 0.4, 9)]
        poly = [(x, -y) for x, y in out] + [(x, y) for x, y in out[::-1]]
        f.plate("panlip", poly, 0.07, 0.04)
        f.plate("maw", [(x * 0.96, y * 0.8) for x, y in poly], 0.012, 0.002)
        for x in (-0.24, 0.16):
            for y in (-1, 1):
                w = float(np.interp(-x, z, [q[0] for q in HEAD])) + 0.02
                with f.frame(move(x, y * w, 0.075)):
                    f.lathe("steel", [(0.02, 0.0), (0.058, 0.0), (0.058, 0.055), (0.02, 0.06)], 6, smooth=False)
                    f.lathe("brass", [(0.03, 0.06), (0.03, 0.11), (0.004, 0.12)], 10)


BALL = 0.27


def eye(f, base, spec, look, lid, s):
    """An oil cup on a bent pipe: a glass with oil in it, and a brass lid that shuts."""
    long, ahead, out = spec
    a, b = math.radians(ahead), math.radians(out)
    d = unit(v(-math.sin(a), -math.sin(b), math.cos(a) * math.cos(b)))
    top = base + d * long
    way = curve([base - v(0, 0, 0.08), base + v(0, 0, 0.1 + 0.12 * long) + d * 0.05, base + d * long * 0.62 + v(0.03, 0, 0), top], 16)
    f.tube("copper", way, 0.055, 14)
    with f.frame(move(*(base - v(0, 0, 0.03)))):
        f.lathe("brass", [(0.05, 0.0), (0.12, 0.0), (0.12, 0.07), (0.085, 0.11), (0.05, 0.11)], 8, smooth=False)
    c = top + d * (BALL + 0.02)
    with f.frame(aim(top, d)):
        f.lathe("brass", [(0.05, -0.1), (0.085, -0.09), (0.085, -0.04), (0.16, 0.0), (0.215, 0.09), (0.225, 0.15), (0.19, 0.16)], 24, crease=60)
    with f.frame(move(*c)):
        f.ball("cup", (0, 0, 0), BALL, 28)
        with f.frame(turn("z", look[0]), turn("y", look[1])):
            patch(f, "oil", BALL + 0.014, (0.0, -0.02), (0.2, 0.2))
            patch(f, "pupil", BALL + 0.02, (0.0, -0.015), (0.115, 0.135))
            patch(f, "glint", BALL + 0.027, (-0.045, 0.065), (0.045, 0.045))
        # The lid comes over from behind
        with f.frame(turn("z", look[0] * 0.6), turn("x", -s * 8), turn("y", 66 - 102 * lid), turn("x", 90)):
            t = np.radians(np.linspace(-84, 84, 11))
            q = BALL + 0.036
            f.lathe("brass", [(q * math.cos(a), q * math.sin(a)) for a in t], 22, crease=170, arc=(-2, 178))
            f.tube("brass", [(-q * math.cos(a), 0, q * math.sin(a)) for a in t], 0.022, 8)
            with f.frame(aim((0, q, 0), (0, 1, 0))):
                f.lathe("brass", [(0.04, -0.01), (0.03, 0.03), (0.055, 0.06), (0.05, 0.1), (0.01, 0.12)], 12)


def patch(f, mat, r, at, size, n=20):
    """An oval on a ball of `r` that looks along -x: `at` and `size` go across and up."""
    pts = [(at[0], at[1])] + [(at[0] + size[0] * k * math.cos(a), at[1] + size[1] * k * math.sin(a)) for k in (0.5,
                                                            1.0) for a in np.arange(n) / n * TAU]
    tri = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
    tri += [t for i in range(n) for a, b in ((1 + i, 1 + (i + 1) % n),) for t in ((a, b, a + n), (b, b + n, a + n))]
    f.add(mat, [(-math.sqrt(max(r * r - y * y - z * z, 0)), y, z) for y, z in pts], tri, True)


def head(f, p, at):
    yaw, up, tilt = p["head"]
    with f.frame(move(*at), turn("z", yaw), turn("y", up), turn("x", tilt), move(-0.24, 0, 0.2)):
        half(f, False, 0.0)
        half(f, True, p["gape"])
        for s in (-1, 1):  # the short feelers: drip pipes
            way = curve([(-0.26, s * 0.2, -0.22), (-0.42, s * 0.26, -0.33), (-0.56, s * 0.3, -0.36), (-0.62, s * 0.31, -0.46)], 10)
            f.tube("copper", way, [0.05, 0.045, 0.042, 0.04], 10)
            with f.frame(aim(way[-1], way[-1] - way[-2])):
                f.lathe("brass", [(0.02, -0.04), (0.06, -0.03), (0.06, 0.02), (0.035, 0.05), (0.01, 0.05)], 12)
        with f.frame(move(0.4, 0, 0), turn("y", p["gape"]), move(-0.4, 0, 0)):
            for k, s in ((0, -1), (1, 1)):
                eye(f, v(-0.02, s * 0.17, 0.4), p["stalks"][k], p["look"], p["lids"][k], s)


# ---------------------------------------------------------------------------------------------------------------------
# What flies
# ---------------------------------------------------------------------------------------------------------------------
def sparks(f, p):
    x, y, z, size, to = p["sparks"]
    with f.named("sparks"), f.frame(move(x, y, z), SHEET):
        for i in range(9):
            a = to + (i - 4) * 24 + 7 * (i % 2)
            with f.passing(turn("z", a), scale(max(size, NONE))):
                long = (0.55, 1.0, 0.7)[i % 3]
                f.plate(("fire", "glow", "ember")[i % 3], [(0.14, 0.045), (long, 0), (0.14, -0.045)], 0.02, 0.5)


def splash(f, p):
    for i, (x, y, z, r) in enumerate(p["red"]):
        with f.passing(move(x, y, max(z, 0.04)), turn("z", 50 * i), turn("y", 37 * i), scale(max(r, NONE))):
            if i % 3 == 0:
                f.tube("root", [(-1.6, 0, 0), (-0.5, 0, 0.3), (0.6, 0, 0.1), (1.7, 0, 0.4)], [0.4, 0.55, 0.45, 0.2], 8)
            else:
                f.lathe("madder", [(0.1, -0.8), (0.8, -0.4), (1.0, 0.2), (0.6, 0.8), (0.1, 1.0)], 8, crease=170)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def snail(shell, meal, **pose):
    p = {**REST, **pose}
    f = Foe()
    x, z, up = p["foot"]
    body = move(x, 0, z) @ about((FRONT, 0, 0), "y", -up)
    with f.frame(body):
        pan(f, p)
        spigot(f)
        meal(f, p)
        scraper(f)
        collar(f)
        for k, s in ((0, -1), (1, 1)):
            yoke(f, p["arms"][k], s)
        head(f, p, neck(f, p["neck"]))
    x, y, z = p["stone"]
    low = v(0, -T / 2 if p["tip"] >= 0 else T / 2, -R)
    with f.named("stone"), f.frame(move(x, y, z), turn("z", p["slew"]), about(low, "x", p["tip"]), UPRIGHT):
        # Out of the pan it leaves the shade of neck and arm behind, and the light falls on it as it lies. `lit` counts from where it is at rest
        out = math.dist(p["stone"], STONE) > 0.75 or abs(p["tip"]) > 12
        with f.turning("z", p["roll"], lit=np.linalg.inv(move(*STONE) @ UPRIGHT) @ move(0, 0, 60) @ f.at if out else None):
            shell(f)
    sparks(f, p)
    splash(f, p)
    for k, (x, y, z, age, size) in enumerate(p["dust"]):
        wisp(f, SHEET, (x, y, z), size, age, seed=k + 2)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def rolled(x):
    """How far the stone has turned when its middle is at `x`."""
    return math.degrees((STONE[0] - x) / R)


def idle(i):
    """The stone goes on by one furrow and draws in root. The eyes sway a little, each in its own time, and blink once."""
    w = i / 24 * TAU
    shut = play(i, dict(a=0.0, b=0.0), [(0, {}), (13, dict(a=0.0, b=0.0)), (15, dict(a=1.0, b=0.7)), (16, dict(a=1.0, b=1.0)),
                                        (19, dict(a=0.0, b=0.2)),
                                        (20, dict(a=0.0, b=0.0)), (24, {})])
    (l0, a0, o0), (l1, a1, o1) = REST["stalks"]
    lid = REST["lids"][0]
    return dict(
        roll=i / 24 * PITCH, feed=i / 24,
        stalks=((l0, a0 + 3.5 * math.sin(w), o0 + 2 * math.cos(w)), (l1, a1 + 3.5 * math.sin(w - 1.3), o1 - 2 * math.cos(w - 1.3))),
        look=(REST["look"][0] + 7 * math.sin(w), REST["look"][1]), lids=(lid + (1 - lid) * shut["a"], lid + (1 - lid) * shut["b"]),
    )


START = {**REST, **idle(0)}


def throw(i, start, at, ways, size=0.085, g=9.0, beat=0.05):
    """Red that is thrown from `at` at frame `start`."""
    t = (i - start) * beat
    out = []
    for k, (x, y, z) in enumerate(ways):
        q = v(*at) + v(x, y, z) * t - v(0, 0, 0.5 * g * t * t)
        out.append((*q.tolist(), size * (1 - 0.12 * (k % 3)) if t > 0 and q[2] > 0 else 0.0))
    return (*out, *REST["red"][len(out):])


def puffs(i, *spec):
    """Dust: for every puff the frame it starts at, how many it lasts, where, and how large."""
    out = []
    for start, last, at, size in spec:
        age = (i - start) / last
        on = 0 < age < 1
        out.append((*at, age, size) if on else REST["dust"][0])
    return (*out, *REST["dust"][len(out):])


def hit(i):
    """It goes in. The blow lands on the edge of the stone and strikes sparks; then one eye comes out to look, and the other."""
    inside = dict(foot=(0.1, 0.0, 0.0), stone=(STONE[0] + 0.16, 0.0, STONE[2]), roll=rolled(STONE[0] + 0.1),
                  neck=((-1.2, 0.0, 0.5), (-1.42, 0.0, 0.66), (-1.52, 0.0, 0.8), (-1.6, 0.0, 0.98)), head=(6.0, -10.0, 0.0),
                  stalks=((0.12, 0.0, 26.0), (0.14, 0.0, -24.0)), lids=(0.98, 0.98), look=(6.0, 0.0))
    deep = {**inside, "foot": (0.13, 0.0, 0.0), "stone": (STONE[0] + 0.2, 0.0, STONE[2])}
    peek = {**inside, "foot": (0.09, 0.0, 0.0), "stone": (STONE[0] + 0.12, 0.0, STONE[2]), "roll": rolled(STONE[0] + 0.04),
            "neck": ((-1.24, 0.0, 0.52), (-1.5, 0.0, 0.72), (-1.62, 0.0, 0.94), (-1.72, 0.0, 1.16)), "stalks": ((0.5, 6.0, 30.0), (0.2, 0.0, -24.0)),
            "lids": (0.3, 0.9)}
    up = dict(foot=(0.03, 0.0, 0.0), stone=(STONE[0] + 0.03, 0.0, STONE[2]),
              neck=((-1.28, 0.0, 0.56), (-1.64, 0.0, 0.86), (-1.8, 0.0, 1.3), (-1.98, 0.0, 1.78)),
              head=(18.0, 4.0, 0.0), stalks=((0.84, 10.0, 26.0), (0.9, 8.0, -24.0)), lids=(0.12, 0.2))
    blow = {1: 1.35, 2: 1.0, 3: 0.4}.get(i, 0.0)
    return play(i, START, [(0, {}), (1, inside), (2, deep), (4, peek), (6, up), (7, {})],
                sparks=(-0.92, -0.5, 2.4, blow, 118.0) if blow else START["sparks"])


OVER = -0.72  # how far to the near side the stone passes the neck


def strike(i):
    """It lets go of the axle and draws the stone up on its tail. Then the tail kicks, the neck leans away, and the stone goes out over the hero,
    comes down, and runs back into the pan, where the hooks fall on the axle again."""
    x, z = STONE[0], STONE[2]
    n = START["neck"]
    free = dict(arms=(34.0, 34.0), neck=((-1.28, 0.0, 0.54), (-1.62, 0.0, 0.8), (-1.72, 0.0, 1.14), (-1.86, 0.0, 1.5)), lids=(0.5, 0.5),
                look=(8.0, 0.0),
                stone=(x + 0.12, 0.0, z), roll=rolled(x + 0.12))
    back = dict(arms=(58.0, 58.0), stone=(x + 0.44, -0.1, z + 0.24), roll=rolled(x + 0.44), tail=0.34, foot=(0.06, 0.0, -1.5), lids=(0.58, 0.58),
                look=(4.0, 0.0),
                neck=((-1.28, 0.1, 0.54), (-1.5, 0.3, 0.86), (-1.42, 0.44, 1.26), (-1.5, 0.5, 1.6)), head=(10.0, -6.0, 0.0),
                stalks=((0.62, 14.0, 20.0), (0.72, 12.0, -20.0)))
    kick = dict(arms=(72.0, 72.0), stone=(x + 0.1, -0.4, z + 0.5), roll=rolled(x + 0.1), tail=0.5, foot=(0.0, 0.0, 9.0), lip=0.5, lids=(0.3, 0.3),
                look=(2.0, 0.0),
                neck=((-1.28, 0.3, 0.5), (-1.2, 0.6, 1.02), (-0.8, 0.8, 1.66), (-0.52, 0.84, 2.16)), head=(8.0, -4.0, 0.0),
                stalks=((0.7, -4.0, 22.0), (0.82, -8.0, -22.0)))
    over = {**kick, "stone": (-1.35, OVER, R + 0.62), "roll": rolled(-1.35), "foot": (0.1, 0.0, 12.0), "lip": 0.3, "tail": 0.4,
            "neck": ((-1.28, 0.36, 0.5), (-1.02, 0.7, 1.1), (-0.4, 0.86, 1.76), (0.06, 0.84, 2.28)), "lids": (0.1, 0.1)}
    out = {**over, "stone": (FAR, OVER, R + 0.72), "roll": rolled(FAR), "foot": (0.12, 0.0, 7.0), "arms": (64.0, 64.0), "gape": 24.0,
           "lids": (0.0, 0.0),
           "neck": ((-1.26, 0.36, 0.5), (-0.94, 0.7, 1.06), (-0.16, 0.86, 1.7), (0.44, 0.84, 2.16)), "head": (14.0, -4.0, 0.0), "tail": 0.1,
           "stalks": ((0.86, 12.0, 24.0), (0.98, 10.0, -24.0))}
    down = {**out, "stone": (FAR + 0.16, OVER, R + 0.04), "roll": rolled(FAR + 0.1), "foot": (0.08, 0.0, 0.0), "gape": 10.0, "tail": 0.0,
            "lids": (0.2, 0.2),
            "stalks": ((0.7, 24.0, 24.0), (0.8, 24.0, -24.0))}
    home = {**down, "stone": (-2.0, OVER, R + 0.2), "roll": rolled(-2.0), "foot": (0.08, 0.0, 0.0), "gape": 0.0, "arms": (72.0, 72.0),
            "stalks": ((0.74, 8.0, 24.0), (0.86, 6.0, -24.0))}
    climb = {**home, "stone": (-0.85, OVER * 0.8, z + 0.3), "roll": rolled(-0.85), "neck": kick["neck"], "lip": 0.5}
    land = dict(stone=(x + 0.3, -0.1, z + 0.08), roll=rolled(x + 0.3), arms=(46.0, 46.0), foot=(0.12, 0.0, -1.0), tail=0.1, lids=(0.7, 0.7),
                neck=tuple((a + 0.14, 0.14, c - 0.04) for a, _, c in n))
    return play(i, START, [(0, {}), (1, free), (3, back), (4, {**back, "stone": (x + 0.5, -0.12, z + 0.28), "roll": rolled(x + 0.5)}), (5, kick),
                           (6, over), (7, out),
                           (8, down), (9, {**down, "stone": (FAR + 0.42, OVER, R + 0.1), "roll": rolled(FAR + 0.42)}), (10, home), (11, climb),
                           (12, land), (13, {})],
                red=throw(i, 5.0, (-0.6, -0.6, 0.9), ((-7.0, -0.6, 5.0), (-5.6, -1.0, 6.2), (-8.4, 0.2, 3.6), (-4.2, 0.4, 6.8), (-6.4, 0.8, 4.0),
                                                      (-3.0, -0.8, 5.0),
                                                     (-7.6, -0.3, 6.0))) if 5 < i < 12 else START["red"],
                sparks=(FAR - 0.98, OVER - 0.5, R + (1.74 if i == 7 else 1.1), {7: 0.8, 8: 0.45}[i], 48.0) if i in (7, 8) else START["sparks"],
                dust=puffs(i, (7.4, 5, (FAR + 1.2, OVER - 0.3, 0.55), 0.44), (7.7, 5, (FAR + 0.3, OVER - 0.4, 0.6), 0.36)))


FAR = -2.9  # where the stone is at contact


def fall(i):
    """The foot slides out from under the stone, and the stone stands alone. It sways, the snail looks round at it, and it comes down on its owner."""
    x, z = STONE[0], STONE[2]
    slip = dict(arms=(44.0, 60.0), foot=(-0.1, 0.0, 0.0), stone=(x + 0.1, 0.1, z + 0.06), lids=(0.0, 0.0), gape=16.0,
                stalks=((0.96, -14.0, 24.0), (1.06, -16.0, -22.0)),
                look=(10.0, 0.0), head=(12.0, 10.0, 0.0))
    gone = dict(arms=(62.0, 70.0), foot=(-0.62, 0.0, 0.0), stone=(x + 0.3, 0.72, R + 0.08), roll=-8.0, lids=(0.0, 0.0), gape=20.0, look=(20.0, 0.0),
                neck=((-1.28, 0.0, 0.54), (-1.62, 0.0, 0.74), (-1.72, 0.0, 1.0), (-1.84, 0.0, 1.26)), head=(24.0, 8.0, 0.0),
                stalks=((0.8, -30.0, 30.0), (0.9, -34.0, -26.0)), lip=0.8)
    alone = {**gone, "foot": (-0.74, 0.0, 0.0), "stone": (x + 0.4, 1.02, R), "roll": -14.0, "tip": -5.0, "slew": 4.0, "arms": (-14.0, 10.0),
             "gape": 0.0,
             "lids": (0.3, 0.3), "neck": ((-1.28, 0.0, 0.54), (-1.58, -0.04, 0.76), (-1.66, -0.06, 1.1), (-1.72, -0.08, 1.4)),
             "head": (70.0, 4.0, 0.0),
             "stalks": ((0.74, 10.0, 20.0), (0.84, 8.0, -20.0)), "look": (24.0, 0.0)}
    round_ = {**alone, "tip": 4.5, "slew": -5.0, "head": (84.0, 12.0, 0.0), "look": (22.0, 16.0), "lids": (0.1, 0.1),
              "stalks": ((0.86, 4.0, 18.0), (0.96, 2.0, -18.0))}
    sway = {**round_, "tip": -4.0, "slew": 3.0, "lids": (0.2, 0.2)}
    lean = {**round_, "tip": 14.0, "slew": -3.0, "lids": (0.0, 0.0), "gape": 14.0, "head": (90.0, 20.0, 0.0)}
    coming = {**lean, "tip": 44.0, "gape": 26.0, "neck": ((-1.28, 0.0, 0.5), (-1.62, -0.04, 0.6), (-1.76, -0.06, 0.8), (-1.86, -0.08, 1.0)),
              "stalks": ((0.6, 4.0, 18.0), (0.7, 2.0, -18.0))}
    crash = {**coming, "tip": 97.0, "slew": 0.0, "stone": (0.36, 1.1, R + 0.62), "gape": 34.0, "lip": 0.4, "arms": (-37.0, -16.0),
             "head": (40.0, 4.0, 0.0), "look": (10.0, 0.0),
             "neck": ((-1.28, 0.0, 0.42), (-1.6, 0.0, 0.46), (-1.8, 0.0, 0.5), (-1.94, 0.0, 0.52)), "stalks": ((1.0, 6.0, 34.0), (1.1, 2.0, -30.0)),
             "lids": (0.0, 0.0)}
    hop = {**crash, "tip": 91.0, "stone": (0.35, 1.1, R + 0.66), "gape": 10.0, "stalks": ((0.8, 40.0, 40.0), (0.9, 30.0, -34.0)), "lids": (0.3, 0.2)}
    droop = {**crash, "stone": (0.34, 1.1, R + 0.62), "tip": 98.0, "gape": 6.0, "stalks": ((0.72, 74.0, 60.0), (0.84, 62.0, -20.0)),
             "lids": (0.84, 0.6), "look": (16.0, 0.0)}
    end = {**droop, "stalks": ((0.7, 84.0, 66.0), (0.82, 76.0, -16.0)), "lids": (1.0, 1.0), "gape": 9.0}
    return play(i, START, [(0, {}), (1, slip), (3, gone), (4, {**gone, "foot": (-0.72, 0.0, 0.0), "stone": (x + 0.4, 0.98, R)}), (5, alone),
                           (7, round_), (8, sway),
                           (9, lean), (10, coming), (11, crash), (12, hop), (13, droop), (15, end)],
                feed=0.0,
                red=throw(i, 10.6, (-0.2, -0.9, 0.5), ((-3.4, -0.6, 3.0), (-2.2, -0.9, 4.0), (-4.4, 0.0, 2.2), (0.8, -0.8, 3.6), (2.4, -0.6, 3.0),
                                                       (-1.0, -0.6, 4.8)),
                          g=38.0, beat=0.1) if i > 10 else START["red"],
                dust=puffs(i, (10.6, 4.2, (-1.3, -1.3, 0.36), 0.5), (10.8, 4.1, (1.3, -1.0, 0.4), 0.5), (3.2, 5, (1.9, 0.8, 0.3), 0.4)))


STUFFS = {
    "granite": stuff((206, 218, 236), (46, 46, 66), 0.95, 0.16),
    "furrow": stuff((112, 112, 136), (36, 34, 50), 1.0, 0.2, 0.8),
    "groove": stuff((178, 92, 92), (70, 26, 34), 1.0, 0.1, 0.5),
    "mica": stuff((122, 120, 142), (50, 44, 60), 1.0, 0.0, 0.0),
    "feldspar": stuff((250, 240, 232), (120, 70, 60), 1.0, 0.0, 0.0),
    "pan": stuff((104, 158, 194), (16, 32, 58), 1.0, 0.45),
    "pan2": stuff((74, 106, 142), (16, 24, 46), 1.0, 0.55),
    "panlip": stuff((172, 206, 220), (22, 40, 62), 0.95, 0.36),
    "madder": stuff((208, 52, 46), (84, 10, 16), 1.0, 0.4),
    "pulp": stuff((170, 30, 44), (72, 6, 16), 1.0, 0.36),
    "root": stuff((234, 104, 62), (98, 24, 12), 1.0, 0.25, 0.8),
    "cup": stuff((252, 246, 214), (70, 56, 40), 0.7, 0.16),
    "oil": stuff((255, 178, 48), (128, 62, 6), 1.0, 0.0, 0.8, True),
    "pupil": stuff((36, 26, 40), (14, 10, 18), 1.0, 0.0, 0.8),
    "glint": stuff((255, 252, 240), (90, 80, 70), 0.4, 0.0, 0.0),
}
FOES = {"snail": dict(make=functools.partial(snail, granite, madder), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(92, 40, 16),
                      stuffs=STUFFS, **VIEW)}
