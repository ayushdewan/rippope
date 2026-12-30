"""The Pattern Queen: what the Jacquard Loom becomes. The cloth is her gown, the harness her corset, the warp beam her bustle, the reed her
teeth and her crown. She still weaves while she fights."""

from __future__ import annotations

import math

import numpy as np

from bestiary import joint, spike, turned
from kit import TAU, Foe, about, apply, curve, keys, move, reach, scale, turn, unit, v
from loom import STEP, card_chain, shuttle, torn

WOOD = "mahogany"
REST = dict(
    x=0.0, down=0.0, bow=0.0, twist=0.0,  # the whole of her, how far her waist sinks, how far she bends over
    nod=0.0, gape=0.0, flap=0.0, askew=0.0, eyes=1.0, crown=0.0, rolled=0.0,  # `crown` tips it, `rolled` takes it to the floor
    shed=1.0, fly=0.1, weave=0.0, wheel=0.0, reel=0.0, sway=0.0, flare=0.0, bulge=0.0,
    un=0.0, un2=0.0, un3=0.0, uf=0.0, uf2=0.0, uf3=0.0, ln=0.0, ln2=0.0, lf=0.0, lf2=0.0,  # arms: upper and lower, near and far; shoulder, elbow and hand
    coil=0.0, stab=0.0, lash=0.0, dead=0.0, wag=0.0,
    fn=(0, 0, 0), ff=(0, 0, 0), bn=(0, 0, 0), bf=(0, 0, 0), loose=0.0)

WAIST = (0.0, 0.0, 3.05)
LEGS = {"fn": ((-0.9, -0.7, 2.4), (-2.75, -1.25, 2.95), (-3.55, -1.35, 0.0)), "ff": ((-0.4, 0.9, 2.4), (-1.6, 2.2, 3.0), (-1.8, 2.7, 0.0)),
        "bn": ((0.4, -0.9, 2.4), (1.3, -2.4, 2.9), (1.6, -2.85, 0.0)), "bf": ((0.9, 0.7, 2.4), (2.9, 0.9, 3.0), (3.6, 0.9, 0.0))}
TAILS = {
    "high": dict(rest=[(1.5, 0, 2.5), (2.8, 0, 2.7), (3.75, 0, 3.9), (3.8, 0, 5.6), (3.1, 0, 7.0), (1.9, 0, 7.55), (0.95, 0, 7.2)],
                 coil=[(1.5, 0, 2.5), (2.7, 0, 2.5), (3.8, 0, 3.4), (4.2, 0, 5.0), (3.9, 0, 6.5), (3.0, 0, 7.4), (2.0, 0, 7.4)],
                 stab=[(1.5, 0, 2.5), (2.7, -0.4, 3.0), (3.2, -1.2, 4.5), (2.5, -2.0, 6.0), (0.9, -2.5, 6.6), (-0.9, -2.6, 6.0), (-2.3, -2.5, 4.7)],
                 dead=[(1.5, 0, 0.8), (2.6, 0, 1.6), (3.3, -0.4, 1.2), (3.4, -1.2, 0.3), (2.8, -2.0, 0.08), (1.6, -2.4, 0.07), (0.3, -2.6, 0.07)]),
    "low": dict(rest=[(1.5, -0.5, 2.3), (2.5, -0.8, 2.2), (3.45, -1.2, 2.95), (3.75, -1.4, 4.2), (3.25, -1.5, 5.3), (2.45, -1.5, 5.6), (1.75, -1.5, 5.25)],
                coil=[(1.5, -0.5, 2.3), (2.5, -0.8, 2.1), (3.6, -1.2, 2.7), (4.0, -1.4, 3.9), (3.75, -1.5, 5.1), (3.05, -1.5, 5.7), (2.3, -1.5, 5.5)],
                stab=[(1.5, -0.5, 2.2), (2.6, -1.3, 1.9), (3.1, -2.1, 2.7), (2.4, -2.7, 3.8), (1.0, -3.0, 4.0), (-0.5, -3.0, 3.3), (-1.6, -2.9, 2.3)],
                dead=[(1.5, -0.5, 0.6), (2.4, -0.9, 1.0), (3.1, -1.2, 0.7), (3.2, -1.7, 0.12), (2.6, -2.5, 0.07), (1.7, -2.9, 0.07), (0.7, -3.0, 0.07)]),
}
TALL = 2.75
GOWN = [(2.02, 0.0), (1.99, 0.06), (1.9, 0.18), (1.72, 0.36), (1.5, 0.54), (1.25, 0.7), (1.0, 0.83), (0.78, 0.93), (0.6, 1.0)]


def queen(**pose):
    p = {**REST, **pose}
    f = Foe()
    body = move(p["x"], 0, -p["down"]) @ about(WAIST, "z", p["twist"]) @ about(WAIST, "y", p["bow"])
    hips = move(p["x"], 0, -p["down"]) @ about(WAIST, "y", p["bow"] * 0.25)
    gown(f, p)
    with f.frame(body):
        corset(f, p)
        bustle(f, p)
        neck = about((-0.75, 0, 5.1), "y", p["nod"]) @ move(-0.75, 0, 5.2)
        with f.frame(neck):
            head(f, p, crown_at(p, body @ neck))
        arms(f, p)
        back = np.linalg.inv(body)
        for name, t in TAILS.items():
            way = np.array(t["rest"], float)
            for k in ("coil", "stab", "dead"):
                to = np.array(t[k], float)
                way += p[k] * ((apply(back, to) if k == "dead" else to) - np.array(t["rest"]))
            k = np.arange(7) / 6
            way[:, 0] += (p["wag"] * (0.45 if name == "high" else -0.35) - 1.6 * p["lash"] * (0.6 if name == "high" else 0.4)) * k ** 1.5
            way[:, 2] += p["wag"] * k ** 2 * 0.18
            card_chain(f, way, 0.92 if name == "high" else 0.8, 28 if name == "high" else 24, p["reel"], (1.0, 0.72), rest=t["rest"], lying=p["dead"] > 0.5)
            d = unit(way[6] - way[5])
            tip = unit(d + v(-0.25, 0, -0.3) * (1 - p["dead"]))
            shuttle(f, way[6] + tip * 0.72, tip, 1.2 if name == "high" else 1.05, up=(0, -0.5, 1))
    for name, (hip, knee, foot) in LEGS.items():
        hip1 = apply(hips, np.array([hip]))[0]
        knee1, foot1 = reach(hip, knee, foot, hip1, v(*foot) + v(*p[name]))
        f.beam(WOOD, hip1, knee1, 0.28, 0.32, bevel=0.03)
        turned(f, WOOD, knee1, foot1, [(0.19, 0), (0.25, 0.07), (0.16, 0.14), (0.23, 0.36), (0.13, 0.62), (0.19, 0.7), (0.14, 0.76)])
        turned(f, "iron", knee1, foot1, [(0.2, 0.75), (0.17, 0.82), (0.03, 1.0)])
        joint(f, knee1, 0.28)
    torn(f, p["loose"], (0.2, -1.4, 5.6), -7.0)
    return f


def gown(f, p):
    """Cloth as it comes off the loom, over a frame of hoops: pleats below, tight at the waist, and the pattern runs down it."""
    tall, waist = TALL, WAIST[2] - p["down"]

    def hang(q):
        t = np.clip(q[:, 2] / tall, 0, 1)
        a = np.arctan2(q[:, 1], q[:, 0])
        r = np.hypot(q[:, 0], q[:, 1])
        r = r * (1 + 0.075 * (1 - t) ** 0.7 * np.cos(12 * a)) * (1 + p["flare"] * (1 - t) ** 2 + p["bulge"] * np.sin(np.pi * np.clip(t * 0.8 + 0.1, 0, 1)))
        s = p["sway"] * (1 - t) ** 1.5
        lean = p["x"] * t ** 0.7
        z = 0.22 + (waist - 0.22) * t + 0.05 * (1 - t) ** 4 * np.cos(6 * a + 1.0) + 0.05 * s * np.cos(a)
        return np.column_stack([r * np.cos(a) + lean + s * 0.5, r * np.sin(a), z])

    with f.shaped(hang):
        f.lathe("crimson", [(r, z * tall) for r, z in GOWN], 96, crease=170)
        wide = lambda t: float(np.interp(t, [q[1] for q in GOWN], [q[0] for q in GOWN]))
        for a, b in ((0.025, 0.085), (0.115, 0.135)):
            f.lathe("weld", [(wide(a) + 0.03, a * tall), (wide(b) + 0.03, b * tall)], 96, crease=170)
        rows, cols = 4, 12
        for i in range(-1, rows):
            t = 0.93 - (i + 0.5 + p["weave"]) * 0.75 / rows
            k = min(max(min(0.93 - t, t - 0.18) / 0.09 + 0.2, 1e-4), 1.0)
            t = min(max(t, 0.16), 0.95)
            r = wide(t)
            slope = (wide(t - 0.05) - wide(t + 0.05)) / (0.1 * tall)
            for j in range(cols):
                a = (j + 0.0) / cols * 360
                m = turn("z", a) @ move(r + 0.03, 0, t * tall) @ turn("y", 90 - math.degrees(math.atan(slope)))
                with f.passing(m, scale(r / 1.5 * k)):
                    for mat, q, h in (("weld", 0.27, 0.0), ("crimson", 0.115, 0.018)):
                        f.plate(mat, [(q * 1.25, 0), (0, q), (-q * 1.25, 0), (0, -q)], 0.02, h)


def corset(f, p):
    """The harness: cords from the waist to the shoulders, whose eyelets rise and fall."""
    f.tube("maw", [(0.0, 0, 3.0), (-0.2, 0, 3.8), (-0.45, 0, 4.7)], [0.42, 0.5, 0.62], 24, up=(1, 0, 0), flat=0.8)
    for i in range(18):
        a = (i + 0.5) / 18 * TAU
        lo, hi = v(0.5 * math.cos(a), 0.58 * math.sin(a), 3.1), v(-0.45 + 0.6 * math.cos(a), 0.98 * math.sin(a), 4.7)
        f.rod("thread", lo, hi, 0.04, segs=8)
        f.ball("brass", lo + (hi - lo) * (0.46 + p["shed"] * (0.13 if i % 2 else -0.13)), 0.085, 10)
    with f.frame(move(0, 0, 3.0)):
        f.lathe("brass", [(0.6, 0), (0.7, 0.04), (0.7, 0.2), (0.6, 0.24)], 32)
    f.block(WOOD, (0.85, 2.3, 0.4), (-0.45, 0, 4.85), bevel=0.06)
    f.block("brass", (0.95, 1.7, 0.1), (-0.45, 0, 5.07), bevel=0.03)


def bustle(f, p):
    """The warp beam, wound with thread, between two wheels. The warp runs from it over the shoulders."""
    for y in (-0.72, 0.72):
        f.beam(WOOD, (0.3, y * 0.8, 3.15), (1.45, y, 2.95), 0.2, 0.3, bevel=0.03)
    with f.frame(move(1.45, 0, 2.95), turn("x", 90)), f.turning("z", -p["wheel"], lit=move(0, 0, 9)):
        f.rod("thread", (0, 0, -0.95), (0, 0, 0.95), 0.52, segs=28)
        for z in (-1.02, 1.02):
            with f.frame(move(0, 0, z)):
                f.gear("brass", 0.86, 0.14, teeth=12, spokes=4, tooth=0.17)
    with f.frame(move(0.62, -1.02, 3.75), turn("x", 90)), f.turning("z", 15 + 2 * p["wheel"], lit=move(0, 0, 9)):
        f.gear("steel", 0.42, 0.14, teeth=6, spokes=0, tooth=0.28)
        f.rod("brass", (0, 0, -0.12), (0, 0, 0.12), 0.12)
    for i in range(9):
        u = (i - 4) / 4
        f.tube("warp", curve([(1.4, u * 0.85, 3.47), (0.6, u * 0.8, 4.15 + 0.1 * p["shed"] * (1 if i % 2 else -1)), (-0.1, u * 0.85, 4.85)], 14), 0.032, 7)


def crown_at(p, head):
    """Where the crown is, in the frame of the head: on it, tipped over its brow, or on its way to the floor."""
    on = move(-0.55 * p["crown"], -0.3 * p["crown"], 0) @ about((-0.6, 0, 1.75), "y", -25 * p["crown"]) @ about((0, 0.9, 1.75), "x", 24 * p["crown"])
    t = p["rolled"]
    if t <= 0:
        return on
    down = np.linalg.inv(head) @ move(-3.75, -1.0, 0.14) @ turn("z", -12) @ turn("y", 16) @ turn("x", -9) @ move(0.42, 0, -1.74)
    m = np.eye(4)
    a, _, b = np.linalg.svd(on[:3, :3] * (1 - t) + down[:3, :3] * t)
    m[:3, :3] = a @ b
    mid = np.array([-0.42, 0, 2.1])
    way = apply(on, mid[None])[0] * (1 - t) + apply(down, mid[None])[0] * t + np.linalg.inv(head)[:3, :3] @ v(-0.5, 0, 1.0) * math.sin(math.pi * t)
    m[:3, 3] = way - m[:3, :3] @ mid
    return m


def head(f, p, crown):
    """The punched card she sees through, the reed for teeth, the Jacquard head for a hat, and a reed turned up for a crown."""
    f.block("maw", (0.75, 1.5, 1.3), (0.05, 0, 0.55), bevel=0.05)
    f.block(WOOD, (1.1, 1.75, 0.5), (0.08, 0, 1.38), bevel=0.06)
    f.block("brass", (1.3, 1.95, 0.14), (0.05, 0, 1.68), bevel=0.03)
    with f.frame(crown):
        f.block("gilt", (0.2, 1.9, 0.2), (-0.42, 0, 1.83), bevel=0.04)
        for i in range(9):
            u = (i - 4) / 4
            top = 0.62 + 0.5 * (1 - abs(u)) + (0.12 if i % 2 == 0 else 0)
            spike(f, "gilt", (-0.42, u * 0.82, 1.9), (-0.5, u * 1.18, 1.9 + top), 0.12, (-0.03, 0, 0), flat=0.6, up=(1, 0, 0))
    for i in range(6):
        k = p["shed"] * (0.12 if i % 2 else -0.12)
        y = (i - 2.5) * 0.3
        f.rod("steel", (0.3, y, 1.7), (0.3, y, 2.1 + k), 0.045, segs=8)
        f.ball("lake", (0.3, y, 2.14 + k), 0.1, 12)
    f.rod("brass", (-0.6, -1.14, 1.22), (-0.6, 1.14, 1.22), 0.14)
    # Jaws
    f.block(WOOD, (0.36, 1.75, 0.26), (-0.42, 0, 0.3), bevel=0.04)
    for i in range(8):
        y = (i - 3.5) * 0.22
        spike(f, "steel", (-0.52, y, 0.22), (-0.6, y, -0.3 - 0.16 * (abs(i - 3.5) / 3.5) ** 2 - (0.1 if i % 2 else 0)), 0.1, (-0.04, 0, 0), flat=0.6, up=(1, 0, 0))
    with f.frame(about((0.35, 0, -0.1), "y", -p["gape"])):
        for y in (-0.82, 0.82):
            f.beam(WOOD, (0.35, y, -0.05), (-0.5, y, -0.6), 0.14, 0.22, bevel=0.02)
        f.block(WOOD, (0.3, 1.8, 0.24), (-0.5, 0, -0.62), bevel=0.04)
        for i in range(7):
            spike(f, "boxwood", (-0.52, (i - 3) * 0.24, -0.54), (-0.66, (i - 3) * 0.24, -0.16), 0.085, (0.03, 0, 0))
    # The visor
    with f.frame(about((-0.6, 0, 1.22), "y", p["flap"]), about((-0.6, 0.9, 1.22), "x", p["askew"]), move(-0.82, 0, 0.8), turn("y", 16)):
        with f.frame(turn("y", -90), turn("z", 90)):
            f.plate("card", [(-1.12, 0.44), (-1.12, -0.18), (-0.9, -0.44), (-0.16, -0.44), (0, -0.26), (0.16, -0.44), (0.9, -0.44), (1.12, -0.18), (1.12, 0.44)], 0.07)
        for s in (-1, 1):
            for j, k in ((0.86, 0.24), (0.6, 0.02), (0.34, -0.2)):
                f.block("hole", (0.03, 0.35, 0.32), (-0.03, s * j, k))
                with f.frame(move(-0.035, s * j, k), scale(1, max(p["eyes"], 1e-4), max(p["eyes"], 1e-4))):
                    f.block("coal", (0.05, 0.25, 0.22))
            for j, k in ((0.92, -0.16), (0.3, 0.26), (0.1, 0.1)):
                f.block("hole", (0.03, 0.1, 0.1), (-0.03, s * j, k))


ARMS = {"n": ((-0.45, -1.3, 4.9), (0.55, -2.15, 5.5), (-0.2, -2.6, 6.75)), "f": ((-0.45, 1.3, 4.9), (-1.05, 2.0, 5.45), (-1.75, 2.0, 6.6))}
HANDS = {"n": ((-0.3, -0.85, 4.25), (-0.9, -1.75, 3.6), (-2.15, -1.45, 4.05)), "f": ((-0.4, 0.85, 4.25), (-1.3, 1.6, 3.6), (-2.45, 1.05, 4.15))}


def arms(f, p):
    """Two picking sticks raised with shuttles for blades, and below two hands between which she throws a third."""
    for s, (a, b, c) in ARMS.items():
        a, b, c = v(*a), v(*b), v(*c)
        joint(f, a, 0.3)
        with f.frame(about(a, "y", p["u" + s])):
            f.beam("oak", a, b, 0.24, bevel=0.03)
            joint(f, b, 0.24)
            with f.frame(about(b, "y", p["u" + s + "2"])):
                f.beam("oak", b, c, 0.2, bevel=0.03)
                joint(f, c, 0.2)
                with f.frame(about(c, "y", p["u" + s + "3"])):
                    shuttle(f, c + v(-0.62, 0, -0.3), (-0.85, 0, -0.5), 1.35, up=(-0.5, -0.4, 1))
    ends = []
    for s, (a, b, c) in HANDS.items():
        a, b, c = v(*a), v(*b), v(*c)
        m1 = about(a, "y", p["l" + s])
        m2 = m1 @ about(b, "y", p["l" + s + "2"])
        with f.frame(m1):
            f.beam("oak", a, b, 0.17, bevel=0.02)
            joint(f, b, 0.18)
        with f.frame(m2):
            f.beam("oak", b, c, 0.14, bevel=0.02)
            f.ball("brass", c, 0.17, 16)
            for k in (-0.6, 0, 0.6):
                spike(f, "steel", c + v(-0.08, k * 0.16, 0.05), c + v(-0.42, k * 0.3, 0.16), 0.065, (0, 0, 0.1), segs=8)
        ends.append(apply(m2, np.array([c + v(-0.2, 0, 0.1)]))[0])
    # The weft between her hands, and the shuttle on it
    near, far = ends
    t = 0.5 + p["fly"] * 0.34
    at = far + (near - far) * t + v(0, 0, -0.42 * 4 * t * (1 - t))
    f.tube("redthread", curve([far, at + (far - near) * 0.12], 12), 0.045, 7)
    f.tube("redthread", curve([at + (near - far) * 0.12, near], 12), 0.045, 7)
    shuttle(f, at, near - far, 0.95, up=(-0.5, 0, 1))


def idle(i):
    """She breathes, throws the shuttle from hand to hand twice to a round, and the pattern runs down her gown."""
    side, k = divmod((i + 5) % 24, 12)
    s = 1.0 if side else -1.0
    a = i / 24 * TAU
    pick = keys(k, dict(shed=[(0, s), (3, -s)], fly=[(3, -s), (7, s)], gape=[(0, 0), (4, 0), (6, 0), (8, 12), (10, -2), (12, 0)], go=[(8, 0), (12, 1)]))
    if i % 24 == 0:
        pick["fly"] = REST["fly"]
    on = ((i + 5) // 12 + pick.pop("go")) / 2
    tap = keys(i % 24, dict(fn=[(7, (0, 0, 0)), (9, (-0.1, 0, 0.42)), (10, (0, 0, 0)), (12, (-0.1, 0, 0.3)), (13, (0, 0, 0))]))
    w = math.sin(a)
    return dict(pick, **tap, reel=on * STEP, weave=on, wheel=i / 24 * 180, down=-0.035 * w, bow=0.7 * w, nod=1.8 * (math.sin(a + 0.7) - math.sin(0.7)), twist=0.8 * w, sway=0.4 * w,
                un=9 * w, un2=5 * math.sin(2 * a), un3=-8 * w, uf=-8 * w, uf2=5 * math.sin(2 * a), uf3=7 * w, ln=8 * w, lf=-8 * w, wag=0.9 * w)


def hit(i):
    if i in (0, 7):
        return {}
    return keys(i, dict(
        x=[(0, 0), (1, 0.18), (2, 0.24), (7, 0)], bow=[(0, 0), (1, 8), (2, 11), (4, 3), (5, -3), (7, 0)], nod=[(0, 0), (1, 8), (2, 14), (3, 6), (5, -5), (7, 0)], twist=[(0, 0), (2, -12), (5, 4), (7, 0)],
        gape=[(0, 0), (1, 22), (2, 16), (3, -2), (4, 8), (6, 0)], flap=[(0, 0), (1, 12), (2, -20), (3, 10), (5, -5), (7, 0)], askew=[(0, 0), (2, 10), (4, -6), (6, 0)], eyes=[(0, 1), (1, 0.15), (2, 0.5), (3, 1)],
        crown=[(0, 0), (1, 0.25), (2, 0.55), (3, 0.5), (5, -0.1), (7, 0)], flare=[(0, 0), (2, 0.12), (4, -0.05), (7, 0)], sway=[(0, 0), (1, -0.5), (3, 0.7), (5, -0.2), (7, 0)],
        un=[(0, 0), (2, 32), (5, -6), (7, 0)], un2=[(0, 0), (1, -20), (3, 20), (7, 0)], uf=[(0, 0), (2, 38), (5, -6), (7, 0)], uf2=[(0, 0), (1, -20), (3, 14), (7, 0)], ln=[(0, 0), (2, 26), (7, 0)], lf=[(0, 0), (2, 30), (7, 0)],
        lash=[(0, 0), (2, 0.8), (4, 0.4), (5, -0.1), (7, 0)], shed=[(0, 1), (1, -1), (3, 1), (4, -0.6), (6, 1)], fn=[(0, (0, 0, 0)), (2, (0.25, 0, 0.5)), (4, (0, 0, 0))], ff=[(0, (0, 0, 0)), (2, (0.2, 0, 0.35)), (4, (0, 0, 0))]))


def strike(i):
    if i in (0, 13):
        return {}
    return keys(i, dict(
        x=[(0, 0), (4, 0.17), (5, 0.17), (7, -0.28), (8, -0.28), (13, 0)], down=[(0, 0), (4, 0.02), (7, 0.25), (9, 0.2), (13, 0)], bow=[(0, 0), (4, 7), (5, 6), (7, -21), (8, -22), (9, -19), (13, 0)],
        nod=[(0, 0), (4, 8), (7, 9), (13, 0)], gape=[(0, 0), (4, 14), (6, 24), (7, 26), (8, -2), (9, 6), (13, 0)], twist=[(0, 0), (4, -10), (7, 8), (13, 0)],
        un=[(0, 0), (4, 22), (5, 15), (7, -74), (8, -80), (9, -76), (13, 0)], un2=[(0, 0), (4, 24), (6, 10), (7, -24), (8, -34), (13, 0)], un3=[(0, 0), (4, -20), (7, 104), (8, 98), (13, 0)],
        uf=[(0, 0), (4, 30), (5, 24), (7, -38), (8, -42), (13, 0)], uf2=[(0, 0), (4, 16), (6, 2), (7, -52), (8, -56), (10, -56), (13, 0)], uf3=[(0, 0), (4, -20), (7, 92), (8, 88), (13, 0)],
        ln=[(0, 0), (4, -16), (7, 24), (13, 0)], lf=[(0, 0), (4, -12), (7, 26), (13, 0)], coil=[(0, 0), (4, 0.4), (5, 0.3), (6, 0.1), (7, 0)], stab=[(4, 0), (5, 0.15), (6, 0.7), (7, 1), (8, 1.03), (13, 0)],
        sway=[(0, 0), (4, -0.3), (7, 0.6), (9, -0.7), (13, 0)], flare=[(0, 0), (4, -0.05), (7, 0.16), (13, 0)], fly=[(0, 0.1), (3, 1), (5, 1), (7, -1), (10, -1), (13, 0.1)], shed=[(0, 1), (4, -1), (9, -1), (12, 1)],
        weave=[(5, 0), (9, 1), (13, 1)], reel=[(4, 0), (8, 4), (13, 4)], wheel=[(0, 0), (12, 90)],
        fn=[(4, (0, 0, 0)), (6, (0.05, 0, 0.7)), (7, (0, 0, 0))], ff=[(4, (0, 0, 0)), (6, (-0.05, 0, 0.5)), (7, (0, 0, 0))]))


def fall(i):
    return keys(i, dict(
        x=[(0, 0), (2, 0.2), (8, 0.48), (15, 0.48)], down=[(0, 0), (2, 0.04), (3, 0.08), (8, 2.1), (9, 1.95), (10, 2.1)], bow=[(0, 0), (2, 10), (5, 4), (9, -44), (10, -39), (12, -47)], twist=[(0, 0), (2, -14), (9, 8)],
        nod=[(0, 0), (2, 14), (6, 10), (10, -6), (12, -2)], gape=[(0, 0), (2, 26), (9, 14), (11, 20)], flap=[(0, 0), (2, 14), (9, -20), (11, -4)], askew=[(2, 0), (9, 8), (11, 28), (12, 23), (13, 26)],
        eyes=[(0, 1), (1, 0.2), (2, 1), (4, 0.3), (5, 0.8), (7, 0)], crown=[(0, 0), (2, 0.4), (4, 0.2), (7, 0.5)], rolled=[(6, 0), (10, 0.9), (11, 1.0)], bulge=[(3, 0), (8, 0.3), (9, 0.24), (10, 0.28)], flare=[(0, 0), (3, 0.1), (8, 0.1)], sway=[(0, 0), (2, -0.4), (6, 0.3), (10, 0)],
        un=[(0, 0), (2, 30), (5, 20), (10, -88), (11, -82), (12, -86)], un2=[(0, 0), (2, 20), (10, 28), (12, 28)], un3=[(5, 0), (11, 104)], uf=[(0, 0), (2, 36), (10, 8)], uf2=[(0, 0), (2, 20), (10, -44), (12, -48)], uf3=[(5, 0), (11, 58)],
        ln=[(0, 0), (2, 24), (10, 4)], ln2=[(4, 0), (10, 26)], lf=[(0, 0), (2, 24), (10, 4)], lf2=[(4, 0), (10, 26)],
        lash=[(0, 0), (2, 0.8), (6, 0)], dead=[(3, 0), (7, 0.3), (10, 0.9), (11, 1), (12, 0.96), (13, 1)], shed=[(0, 1), (2, -1), (4, 0.6), (6, 0)], wheel=[(0, 0), (4, -40), (13, -75)],
        fn=[(3, (0, 0, 0)), (8, (-0.1, -0.2, 0))], bn=[(3, (0, 0, 0)), (8, (0.3, -0.1, 0))], bf=[(3, (0, 0, 0)), (8, (0.3, 0.1, 0))], loose=[(3, 0), (15, 1)]))


FOES = {"weaver": dict(make=queen, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), yaw=38, raised=8, room=(16, 14, 10), boss=True)}
