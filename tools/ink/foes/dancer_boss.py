"""Prima: what the yarn winder becomes when she has danced long enough before the great mule. Her skirt is three tiers, each a gilt rail with thirty
spindles on it, ninety in all, and every tier turns against the one above it. She is the doll of dancer.py from the waist up and from the knees down;
what is hers alone are the `tiers`, the tiara, the collar, and the bobbin of gold that she holds up in one hand.

The tiers are rigid, each in a frame of its own, so that they can swing like bells, open like a flower and drop to the floor one after the other.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from clock import at, bent, turned
from dancer import FORE, REST, STUFFS, UPPER, VIEW, arm, bobbin, dancer, hit, idle, reaching, sixfold, strike
from kit import TAU, aim, keys, move, scale, stuff, turn, unit, v
from still import play

NONE = 1e-4
MANY = 30  # spindles on a rail
WAIST = 3.36  # how high the hub of the skirt is when she stands
# Of every tier from the top: how wide its rail is, how far under the hub, how wide its silk is at the upper end and how high that is over the rail,
# how large its spindles are, and which way it turns
TIERS = ((1.12, -0.5, 0.3, 0.5, 0.66, 1), (1.74, -1.12, 0.98, 0.56, 0.84, -1), (2.36, -1.78, 1.58, 0.62, 1.0, 1))
REST_SKIRT = dict(
    turns=(0.0, 0.0, 0.0),  # degrees of every tier
    leans=(16.0, 18.0, 20.0),  # how far its spindles lean outward
    wide=(1.0, 1.0, 1.0),  # how far it has opened
    up=(0.0, 0.0, 0.0),  # how much higher it is
    sway=((0.0, 0.0), (0.0, 0.0), (0.0, 0.0)),  # out of level: degrees, and toward which side of the sheet (0 right, 90 away)
    fallen=(0.0, 0.0, 0.0),  # on its way to the floor
    rattle=0.0,  # degrees that the spindles are shaken
    whirl=0.0,  # how strong the traces of the spindles are
    gold=(0.0, 0.0, 0.0, 0.0),  # the golden bobbin out of her hand: 0..1, and where it is
)


def rail_at(p, hub, k):
    """The frame of tier `k`: under her waist, or flat on the floor."""
    r, z, *_ = TIERS[k]
    much, side = p["sway"][k]
    a = math.radians(side)
    m = hub @ move(0, 0, z + p["up"][k]) @ turn((math.sin(a), -math.cos(a), 0.0), -much)
    t = p["fallen"][k]
    if t:
        q = min(t, 1.0)
        there = v(0.0, 0.0, 0.13 + 0.05 * (2 - k))
        c = m[:3, 3] * (1 - q) + there * q
        c[2] = m[2, 3] + (there[2] - m[2, 3]) * q ** 1.8
        tip = 14.0 * math.sin(math.pi * q) * (1 if k % 2 else -1) + (9.0 * math.exp(-3.0 * (t - 1)) * math.cos(7.0 * (t - 1)) if 1 < t < 2 else 0.0)
        m = move(*(c + v(0, 0, abs(math.sin(math.radians(tip))) * r * (t > 1)))) @ turn("y", tip)
    return m


def spindle_(f, k):
    """A steel spindle with a full cop on it: whorl, yarn and the bare tip."""
    f.lathe("steel", [(0.03, -0.2), (0.045, -0.12), (0.045, 0.02), (0.03, 0.03)], 8)
    f.lathe("whorl", [(0.04, -0.03), (0.105, 0.0), (0.105, 0.045), (0.04, 0.075)], 12, crease=50)
    f.lathe(f"cop{k}", [(0.05, 0.07), (0.118, 0.17), (0.122, 0.27), (0.1, 0.42), (0.062, 0.57), (0.03, 0.62)], 12, crease=70)
    f.lathe("steel", [(0.028, 0.6), (0.022, 0.72), (0.006, 0.8)], 8)


def tiers(f, p, hub):
    """The three tiers, the topmost first. Each is a ring of silk panels with a rail at its hem and a spindle on every one of them."""
    step = 360.0 / MANY
    for k, (r, z, inner, high, size, way) in enumerate(TIERS):
        m = rail_at(p, hub, k)
        r, inner, flat = r * p["wide"][k], inner * (0.6 + 0.4 * p["wide"][k]), min(p["fallen"][k], 1.0)
        high = high * (1 - 0.8 * flat)
        lean = p["leans"][k]

        def panel(i):
            a = np.radians(np.linspace(-step / 2, step / 2, 5))
            u = np.linspace(0, 1, 7)
            q = inner + (r - inner) * u ** 0.8
            h = high * (1 - u) ** 1.35
            out = 0.035 * np.outer(u, np.cos(np.linspace(-math.pi, math.pi, 5)))  # a pleat to every spindle
            pts = np.stack([(q[:, None] + out) * np.cos(a), (q[:, None] + out) * np.sin(a), h[:, None] + out * 0.6], -1).reshape(-1, 3)
            tris = [t for n in range(6) for j in range(4) for e in (n * 5 + j,) for t in ((e, e + 5, e + 1), (e + 1, e + 5, e + 6))]
            f.add(f"silk{k}", pts, tris, True, flow=(np.repeat(u, 5) * (r - inner), np.tile(a, 7) * r, r))
            with f.frame(move(r, 0, 0.02), turn("y", lean + p["rattle"] * math.sin(2.4 * i + k)), scale(size)):
                spindle_(f, k)

        sixfold(f, m, p["turns"][k], panel, MANY)
        with f.frame(m):
            f.ring("whorl", r, 0.062, segs=60, thin=10)
            f.ring("whorl", inner, 0.04, segs=48, thin=8)
        # The traces of the spindles when she whirls: three arcs to a tier, each around a third
        far, up = r + 0.78 * size * math.sin(math.radians(lean)), 0.72 * size * math.cos(math.radians(lean))
        for j in range(3):
            t = np.radians(np.linspace(0, 74, 16)) * -way
            shown = p["whirl"] > 0.05 and p["fallen"][k] == 0
            with f.named("streak"), f.passing(m @ turn("z", 120.0 * j + 40 * k + p["turns"][k])):
                f.tube(f"trace{k}", np.stack([far * np.cos(t), far * np.sin(t), 0 * t + up], 1) if shown else np.outer(np.linspace(0, 1e-3, 16),
                                                                                                                       v(1, 0, 0)),
                       0.085 * np.linspace(1, 0, 16) ** 0.8 * p["whirl"] + 0.004 if shown else NONE, 8)
    # Under it all: drawers with lace at the knees
    with f.frame(hub):
        for s in (-1, 1):
            with f.frame(move(0.16 * s, 0, -0.62), turn("y", -5 * s)):
                f.lathe("linen", [(0.12, -0.5), (0.27, -0.46), (0.3, -0.3), (0.27, 0.1), (0.2, 0.4)], 20, crease=70)
                f.lathe("satin", [(0.26, -0.47), (0.285, -0.44), (0.285, -0.38), (0.26, -0.35)], 20, crease=60)
        f.lathe("linen", [(0.28, -0.42), (0.36, -0.2), (0.3, 0.02)], 26, crease=70)
        f.lathe("whorl", [(0.2, -0.06), (0.3, -0.05), (0.32, 0.02), (0.26, 0.09), (0.2, 0.1)], 28, crease=50)


def stage(f, p):
    """The round of boards that she dances on, with a gilt edge and lamps in front. It also keeps the room at the lower edge that the rails need when
    they lie on the floor."""
    f.lathe("whorl", [(STAGE - 0.05, -0.15), (STAGE + 0.03, -0.14), (STAGE + 0.05, -0.08), (STAGE + 0.03, -0.02), (STAGE - 0.05, 0.0)], 64, crease=60)
    f.lathe("boards", [(STAGE - 0.05, 0.0), (0.12, 0.0)], 64)
    for x in np.linspace(-1.36, 1.36, 9):
        w = math.sqrt((STAGE - 0.09) ** 2 - x * x)
        f.block("seam", (0.022, 2 * w, 0.008), (x, 0, 0.002))
    f.lathe("whorl", [(0.3, 0.0), (0.28, 0.03), (0.1, 0.045), (0.02, 0.045)], 24, crease=50)
    for i in range(7):
        a = math.radians(-90 + 21 * (i - 3))
        with f.frame(move((STAGE + 0.0) * math.cos(a), (STAGE + 0.0) * math.sin(a), 0.0)):
            f.ball("lamp", (0, 0, 0.05), (0.085, 0.085, 0.1), 12)


STAGE = 1.8


def nothing(f, p, hub, charge):
    """No bobbins hang on threads here: they all stand on the rails."""


def tiara(f):
    """Nine spindles in a gilt band, the one in front the tallest, over hair that is put up."""
    f.ball("hair", (0, 0.06, -0.02), (0.335, 0.31, 0.22), 26)
    f.ball("hair", (0, 0.16, 0.2), (0.2, 0.18, 0.17), 20)
    with f.frame(move(0, 0.0, 0.03), turn("x", 6)):
        f.lathe("whorl", [(0.325, -0.05), (0.36, -0.04), (0.365, 0.05), (0.33, 0.06)], 34, crease=50)
        for i in range(-4, 5):
            a = math.radians(22.0 * i)
            tall = 1.0 - 0.13 * abs(i)
            with f.frame(move(0.34 * math.sin(a), -0.34 * math.cos(a), 0.03), turn("z", math.degrees(a)), turn("x", 10), scale(0.62 * tall)):
                f.lathe("whorl", [(0.04, 0.0), (0.12, 0.02), (0.12, 0.07), (0.04, 0.1)], 12, crease=50)
                f.lathe("cop0", [(0.05, 0.09), (0.125, 0.2), (0.115, 0.36), (0.06, 0.58), (0.03, 0.63)], 12, crease=70)
                f.ball("whorl", (0, 0, 0.7), 0.085, 12)
        c = (0, -0.375, 0.0)
        f.ball("ruby", c, (0.07, 0.04, 0.07), 14)


def sleeved(f, shoulder, wrist, way, palm):
    """An arm with a puffed sleeve, and a bracelet."""
    end = arm(f, shoulder, wrist, way, palm)
    elbow, _ = bent(shoulder, wrist, UPPER, FORE, way)
    d = unit(elbow - shoulder)
    with f.frame(aim(shoulder + d * 0.1, d, up=(0, 1, 0))):
        f.lathe("silk1", [(0.1, -0.2), (0.24, -0.12), (0.27, 0.04), (0.2, 0.18), (0.12, 0.22)], 22, crease=80)
        f.lathe("whorl", [(0.11, 0.18), (0.15, 0.19), (0.15, 0.25), (0.11, 0.26)], 18, crease=50)
    return end


def regalia(f, p, waist, ends):
    """The lace collar that stands behind her head, and the golden bobbin on her left hand."""
    n = 13
    with f.frame(waist, move(0, 0.12, 1.06), turn("x", -16)):
        a = np.radians(np.linspace(-78, 78, n))
        tip = [v(0.86 * math.sin(q), 0.16, 0.9 * math.cos(q) + 0.1) for q in a]
        root = [v(0.27 * math.sin(q), 0.02 - 0.05 * math.cos(q), 0.2 * math.cos(q)) for q in a]
        pts, tris = [], []
        for i in range(n - 1):
            mid = (tip[i] + tip[i + 1]) / 2 * v(1.08, 1, 1.08)
            k = len(pts)
            pts += [root[i], root[i + 1], tip[i], mid, tip[i + 1]]
            tris += [(k, k + 1, k + 2), (k + 1, k + 4, k + 2), (k + 2, k + 4, k + 3)]
        back = [q + v(0, 0.025, 0) for q in pts]
        f.add("lace", [*pts, *back], tris + [(x + len(pts), z + len(pts), y + len(pts)) for x, y, z in tris])
        for q0, q1 in zip(root, tip):
            f.rod("whorl", q0, q1, 0.02, segs=6)
            f.ball("whorl", q1, 0.05, 8)
    hand = ends[0] + waist[:3, 2] * 0.0
    way = unit(ends[0] - at(waist, 0.33, 0, 0.98))
    middle = hand + way * 0.24 + v(0, 0, 0.3)
    gone, *there = p["gold"]
    middle = middle + (v(*there) - middle) * gone
    axis = v(0.12, -0.1, 1.0) * (1 - gone) + v(0.6, 0.8, 0.02) * gone
    with f.passing(aim(middle, axis, up=(1, 0, 0)), turn("z", p["reel"])):  # so that it is as bright on the floor as in her hand
        with f.frame(scale(1.25)):
            bobbin(f, "gold", 0.2, 0.5)
            f.rod("steel", (0, 0, -0.36), (0, 0, 0.36), 0.035, segs=10)
        for i in range(3):  # so that one sees it turn
            with f.frame(turn("z", 120 * i), move(0.225, 0, 0), turn("y", 90)):
                f.lathe("glint", [(0.05, -0.02), (0.04, 0.025), (0.01, 0.03)], 10, crease=80)
    return middle


# ---------------------------------------------------------------------------------------------------------------------
# How she moves
# ---------------------------------------------------------------------------------------------------------------------
def boss_idle(i):
    """The tiers turn against each other by two spindles, and she breathes: one hand is held out to the hero, the other holds up the gold."""
    w = i / 24 * TAU
    out = idle(i)
    s = math.sin(w - 0.6)
    return {**out, **REST_SKIRT, "turned": 34.0, "turns": tuple(24.0 * i / 24 * way for *_, way in TIERS), "reel": 120.0 * i / 24, "held": 1.0,
            "left": (0.72, -0.2, 2.42 + 0.03 * s), "right": (-1.72, -0.55, 1.42 + 0.05 * s), "elbows": (0.25, 0.1),
            "sway": ((0.8 * math.sin(w), 0.0), (1.2 * math.sin(w - 0.5), 0.0), (1.6 * math.sin(w - 1.0), 0.0)),
            "head": (REST["head"][0], 2.0 + 1.5 * math.sin(w - 1.4), 4.0 + 2.5 * math.sin(w - 0.9)), "lids": 1.0}


START = {**REST, **boss_idle(0)}


def going(*turns):
    return tuple(q * way for q, (*_, way) in zip(turns, TIERS))


def boss_hit(i):
    """The skirt swings like three bells, each a little later than the one above; the spindles rattle."""
    if i in (0, 7):
        return {**START, "turns": going(*(i / 7 * 24,) * 3)}
    out = hit(i, START)
    k = keys(i, dict(left=[(0, START["left"]), (1, (1.35, -0.4, 1.95)), (3, (1.45, -0.4, 1.7)), (5, (0.95, -0.3, 2.2)), (7, START["left"])],
                     s0=[(0, 0), (1, 15), (3, -9), (5, 4), (7, 0)], s1=[(0, 0), (1, 11), (2, 17), (4, -10), (6, 3), (7, 0)],
                     s2=[(0, 0), (1, 7), (2, 15), (3, 17), (5, -9), (7, 0)], rattle=[(0, 0), (1, 20), (3, 13), (5, 6), (7, 0)],
                     w=[(0, 0), (1, 16), (4, 22), (7, 24)]))
    return {**out, "left": k["left"], "sway": ((k["s0"], 180.0), (k["s1"], 180.0), (k["s2"], 180.0)), "rattle": k["rattle"] * (1 if i % 2 else -1),
            "turns": going(k["w"], k["w"], k["w"]), "slip": (0, 0.0), "free": START["free"]}


def boss_strike(i):
    """She gathers the skirt, rises, and opens it: three saws of thirty spindles, one over the other, that go through the hero. Then the curtsy."""
    if i in (0, 13):
        return {**START, "turns": going(*(i / 13 * 240,) * 3)}
    out = strike(i, START)
    k = keys(i, dict(
        lean=[(0, 18), (3, 2), (5, 44), (7, 90), (8, 92), (9, 70), (11, 34), (13, 18)],
        wide=[(0, 1), (3, 0.86), (5, 1.02), (7, 1.2), (8, 1.2), (9, 1.1), (11, 1.0), (13, 1)],
        up0=[(0, 0), (3, -0.1), (5, 0.1), (7, 0.3), (8, 0.3), (11, 0), (13, 0)],
        up1=[(0, 0), (3, 0.12), (5, 0.3), (7, 0.66), (8, 0.66), (10, 0.2), (11, 0.1), (13, 0)],
        up2=[(0, 0), (3, 0.42), (5, 0.6), (7, 1.05), (8, 1.05), (10, 0.5), (11, 0.42), (13, 0)],
        whirl=[(0, 0), (4, 0), (6, 0.8), (7, 1), (8, 1), (10, 0), (13, 0)],
        tilt=[(0, 0), (4, 0), (7, 5), (8, 6), (10, 0), (13, 0)], w=[(0, 0), (3, -24), (5, 36), (7, 110), (9, 180), (11, 222), (13, 240)],
        left=[(0, START["left"]), (3, (1.5, -0.5, 1.5)), (5, (1.0, -0.2, 2.1)), (7, (1.35, 0.2, 2.0)), (9, (1.6, -0.2, 1.8)),
              (11, (1.65, -0.4, 1.35)), (13, START["left"])]))
    lean, w, t = k["lean"], k["w"], k["tilt"]
    return {**out, "left": k["left"], "turns": going(w, w, w), "leans": (lean - 2, lean, lean + 2), "wide": (k["wide"],) * 3,
            "up": (k["up0"], k["up1"], k["up2"]), "whirl": k["whirl"], "sway": ((t, 180.0), (t * 1.2, 180.0), (t * 1.4, 180.0))}


def boss_fall(i):
    """The tiers come off, the lowest first, and ring on the floor like hoops. She stands in her drawers, covers herself, and dies the death of the
    swan in the middle of a flower of ninety spindles."""
    if i == 0:
        return START
    jolt = dict(lean=(-8.0, 0.0), turned=20.0, bow=-10.0, head=(4.0, -16.0, -8.0), left=(1.3, -0.4, 2.0), right=(-1.5, -0.4, 2.0), lids=0.0)
    looks = dict(lean=(2.0, 0.0), turned=24.0, bow=12.0, head=(-4.0, 26.0, 4.0), left=(1.45, -0.4, 1.35), right=(-1.5, -0.5, 1.3), lids=0.1,
                 free=(-0.3, -0.1, -2.3), elbows=(0.1, 0.0))
    shy = dict(lean=(0.0, 0.0), turned=10.0, hip=2.86, bow=16.0, head=(-6.0, 4.0, 10.0), left=(-0.12, -0.62, -0.42), right=(0.1, -0.66, -0.3),
               lids=0.0,
               knee=(-0.5, -1.0, 0.0), free=(0.08, -0.2, -2.72), out=(0.5, -1.0, 0.0), elbows=(-0.1, -0.3))
    faint = dict(at=(0.1, 0.0), lean=(-6.0, 0.0), turned=30.0, hip=2.5, bow=-18.0, side=-6.0, head=(10.0, -18.0, 12.0), left=(0.35, -0.5, 1.62),
                 right=(-1.5, -0.3, 1.8),
                 lids=0.6, free=(-0.9, -0.4, -2.2), out=(-0.6, -0.8, 0.0), elbows=(0.0, 0.0), knee=(0.6, -0.8, 0.0))
    sinks = dict(at=(0.55, 0.1), lean=(0.0, 0.0), turned=54.0, hip=0.95, bow=22.0, head=(-26.0, 6.0, 8.0), left=(0.4, -1.3, 1.5),
                 right=(-0.4, -1.35, 1.55), lids=0.8,
                 knee=(1.0, 0.2, -0.2), free=(-1.95, -0.5, -0.7), out=(-0.3, 0.0, 1.0), elbows=(0.0, 0.0))
    swan = {**sinks, "at": (0.55, 0.04), "hip": 0.92, "bow": 72.0, "head": (-34.0, -8.0, 12.0), "free": (-2.35, -0.75, -0.6), "lids": 1.0}
    swan = reaching_(swan, left=(-1.75, -1.3, 0.62), right=(-2.05, -0.95, 0.5))
    lifts = {**swan, "bow": 46.0, "head": (-34.0, -20.0, 14.0), "lids": 0.75}
    lifts = reaching_(lifts, left=(-1.5, -1.2, 2.1), right=(-2.0, -0.9, 0.6))
    end = {**swan, "bow": 79.0, "head": (-52.0, -22.0, 10.0)}
    end = reaching_(end, left=(-1.8, -1.35, 0.42), right=(-2.1, -0.9, 0.36))
    out = {**START, **play(i, START, [(0, {}), (1, jolt), (3, looks), (5.4, {**looks, "turned": 14.0}), (7, shy), (8.4, shy), (10, faint),
                                      (11.4, sinks), (12.6, swan),
                                      (13.6, lifts), (15, end)])}
    k = keys(i, dict(f2=[(1, 0), (3.6, 1), (5.4, 2)], f1=[(2.6, 0), (5.2, 1), (7, 2)], f0=[(4.2, 0), (6.8, 1), (8.6, 2)], opens=[(3, 0), (12, 1)],
                     s=[(0, 0), (1, 12), (2, 0)], reel=[(0, 0), (15, 700)],
                     gold=[(0, (0, 0, 0, 0)), (1.5, (0, 0, 0, 0)), (4, (1, 1.5, -1.9, 2.6)), (6, (1, 1.8, -1.7, 0.42)), (15, (1, 2.2, -1.8, 0.42))]))
    lie = lambda t, k_: REST_SKIRT["leans"][k_] + (84.0 - REST_SKIRT["leans"][k_]) * min(max(t - 0.75, 0.0) * 2.2, 1.0)
    f = (k["f0"], k["f1"], k["f2"])
    return {**out, "fallen": f, "leans": tuple(lie(t, n) for n, t in enumerate(f)), "sway": ((k["s"], 180.0),) * 3, "gold": k["gold"],
            "reel": k["reel"],
            "turns": going(*(9.0 * min(t, 1.4) for t in f)), "rattle": 8.0 * math.sin(2 * i) * max(0.0, 1 - abs(i - 5) / 4)}


def reaching_(p, **hands):
    return {k: q for k, q in reaching({**START, **p}, **hands).items() if k in p or k in hands}


PRIMA = {
    **STUFFS,
    "silk0": stuff((236, 74, 108), (88, 8, 36), 1.0, 0.25),
    "silk1": stuff((214, 46, 84), (80, 6, 30), 1.0, 0.3),
    "silk2": stuff((186, 30, 70), (70, 4, 28), 1.0, 0.35),
    "cop0": stuff((255, 246, 224), (110, 80, 62), 0.7, 0.0, 0.7),
    "cop1": stuff((255, 246, 224), (110, 80, 62), 0.7, 0.0, 0.7),
    "cop2": stuff((255, 246, 224), (110, 80, 62), 0.7, 0.0, 0.7),
    "trace0": stuff((255, 214, 196), (170, 90, 90), 0.8, 0.0, 0.0, True),
    "trace1": stuff((255, 232, 206), (170, 100, 90), 0.8, 0.0, 0.0, True),
    "trace2": stuff((255, 246, 226), (170, 120, 90), 0.8, 0.0, 0.0, True),
    "linen": stuff((255, 250, 240), (100, 80, 90), 0.6, 0.25),
    "lace": stuff((255, 246, 230), (110, 84, 80), 0.6, 0.15, 0.8),
    "ruby": stuff((240, 40, 60), (90, 6, 20), 1.0, 0.0, 0.8),
    "boards": stuff((206, 132, 84), (72, 34, 18), 1.0, 0.4),
    "seam": stuff((110, 60, 40), (60, 28, 16), 1.0, 0.0, 0.0),
    "lamp": stuff((255, 236, 150), (150, 90, 12), 0.9, 0.0, 0.7, True),
    "gold": stuff((255, 206, 70), (130, 70, 6), 1.0, 0.2, 0.8),
}
FOES = {
    "dancer_boss": dict(make=functools.partial(dancer, tiers, None, HANG=nothing, HAT=tiara, PROP=regalia, THREAD=None, GROUND=stage, ARM=sleeved),
                        clips=dict(idle=boss_idle, hit=boss_hit, strike=boss_strike, fall=boss_fall), room=(70, 10, 20), stuffs=PRIMA, boss=True,
                        **VIEW),
}
