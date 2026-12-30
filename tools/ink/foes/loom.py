"""The Jacquard Loom, awake."""

from __future__ import annotations

import math

import numpy as np

from bestiary import UPRIGHT, joint, paw, spike, turned
from kit import TAU, Foe, about, aim, apply, curve, frames, keys, length, move, reach, scale, turn, unit, v


def shuttle(f, at, way, size=1.0, thread=None, up=(0, 0, 1)):
    """A fly shuttle: a boat of boxwood with steel points and a bobbin of red thread in its well. `at` is its middle."""
    with f.frame(aim(at, way, up), scale(size)):
        hull = [(0.02, -0.62), (0.1, -0.5), (0.2, -0.3), (0.235, 0), (0.2, 0.3), (0.1, 0.5), (0.02, 0.62)]
        with f.frame(scale(0.82, 1.0, 1.0)):
            f.lathe("boxwood", hull, 24, crease=170)
            for s in (-1, 1):
                f.lathe("steel", [(0.112, 0.485), (0.02, 0.86)] if s > 0 else [(0.02, -0.86), (0.112, -0.485)], 16)
        with f.frame(move(0.1, 0, 0)):
            f.block("hole", (0.16, 0.2, 0.66), bevel=0.05)
            f.lathe("redthread", [(0.05, -0.26), (0.1, -0.2), (0.12, 0), (0.09, 0.2), (0.04, 0.27)], 14, crease=170)


CHAIN = ("10010", "01001", "10100", "00101")


def on_way(fr, p, q):
    """The frame at place `q` of a way, between its points as well."""
    m = fr[int(q)].copy()
    m[:3, 3] += (p[min(int(q) + 1, len(p) - 1)] - p[int(q)]) * (q - int(q))
    return m


def card_chain(f, path, wide=0.78, n=36, reel=0.0, thin=(1.0, 1.0), first=0, rest=None, lying=False):
    """An endless chain of `n` punched cards along a way, laced at both edges and `reel` cards on. After `STEP` cards it looks the same
    again. It narrows from `thin[0]` to `thin[1]` over its last third. `rest` is the way it hangs at rest."""
    p = curve(path, 900)
    fr = frames(p, (0, 1, 0))
    step = length(p) / n
    p0 = p if rest is None else curve(rest, 900)
    fr0 = fr if rest is None else frames(p0, (0, 1, 0))
    width = lambda u: float(np.interp(u, (0, 0.62, 1), (thin[0], thin[0], thin[1])))
    for i in range(-STEP, n):
        u = (i + 0.5 + reel) / n
        q = min(max(u, 0.0), 1.0) * 899
        m, m0 = on_way(fr, p, q), on_way(fr0, p0, q)
        if lying:
            # On the floor it is lit where it is, clear of the shade of what stood there
            m0 = move(-6, -6, 6) @ m
        # What has not come out of the frame yet, or has gone into the shuttle, is too small to see
        k = min(max(min(u, 1 - u) * n + 0.5, 1e-4), 1.0)
        with f.passing(m, scale(width(u) * k, k, step / 0.33 * k), lit=m0 @ scale(width(u) * k, k, length(p0) / n / 0.33 * k)):
            f.block("card", (wide, 0.035, 0.29))
            for s in (-1, 1):
                for j, bit in enumerate(CHAIN[(i + first) % STEP]):
                    if bit == "1":
                        f.block("hole", (wide * 0.105, 0.012, 0.12), (wide * (j - 2) * 0.165, s * 0.022, 0))
    for s in (-1, 1):
        lace = np.array([(fr[j] @ v(s * wide * width(j / 899) * 0.44, 0, 0, 1))[:3] for j in range(0, 900, 20)])
        f.tube("redthread", lace, 0.028, 8)


STEP = 4

# Everything that can move. All zero is the loom as it stands; `shed` is which half of the warp is up, `fly` where in the mouth the shuttle is.
REST = dict(
    x=0.0, z=0.0, pitch=0.0,  # the whole body; pitch lifts its front
    gape=0.0, beat=0.0, nod=0.0, flap=0.0, askew=0.0, eyes=1.0,  # upper jaw, reed, head, the card it looks through, light behind it
    shed=1.0, fly=0.1, reel=0.0, cloth=0.0, wheel=0.0, sag=0.0,  # the weaving
    arm=0.0, hand=0.0,  # the picking stick
    coil=0.0, stab=0.0, lash=0.0, dead=0.0, wag=0.0, prick=0.0, tip=0.0,  # the tail, and the tip of the cloth
    fn=(0, 0, 0), ff=(0, 0, 0), bn=(0, 0, 0), bf=(0, 0, 0),  # feet: front and back, near and far
    loose=0.0, slump=0.0)

TAILS = {
    "rest": [(1.5, 0, 0.9), (2.4, 0, 1.6), (2.75, 0, 2.9), (2.5, 0, 4.3), (1.6, 0, 5.3), (0.3, 0, 5.75), (-1.0, 0, 5.72), (-1.9, 0, 5.4)],
    "coil": [(1.5, 0, 0.9), (2.3, 0, 1.5), (2.75, 0, 2.6), (2.85, 0, 3.9), (2.5, 0, 5.0), (1.6, 0, 5.6), (0.6, 0, 5.45), (0.1, 0, 4.98)],
    "stab": [(1.5, 0, 0.9), (2.2, 0, 1.8), (2.3, 0, 3.2), (1.6, 0, 4.6), (0.3, 0, 5.35), (-1.2, 0, 5.2), (-2.4, 0, 4.3), (-3.0, 0, 3.2)],
    "lash": [(1.5, 0, 0.9), (2.5, 0, 1.4), (3.0, 0, 2.6), (2.8, 0, 4.0), (2.2, 0, 5.1), (1.4, 0, 5.75), (0.4, 0, 5.6), (-0.1, 0, 4.9)],
    "dead": [(1.5, 0, 0.3), (2.1, 0, 1.35), (2.75, -0.15, 1.75), (3.1, -0.6, 0.95), (2.65, -1.2, 0.22), (1.5, -1.5, 0.2), (0.1, -1.58, 0.2), (-1.2, -1.48, 0.2)],
}
LEGS = {"fn": ((-1.1, -1.18, 0.95), (-1.3, -1.95, 1.42), (-1.45, -2.05, 0.0)), "ff": ((-1.1, 1.18, 0.95), (-1.3, 1.95, 1.42), (-1.45, 2.05, 0.0)),
        "bn": ((1.35, -1.18, 0.95), (1.85, -1.9, 1.6), (2.2, -2.0, 0.0)), "bf": ((1.35, 1.18, 0.95), (1.85, 1.9, 1.6), (2.2, 2.0, 0.0))}
HINGE = (1.55, 0, 1.02)
WOOD = "mahogany"


def tail_way(p, body):
    """The way of the tail in the frame of the body, and where the shuttle at its end sits."""
    rest = np.array(TAILS["rest"], float)
    way = rest.copy()
    back = np.linalg.inv(body)
    for name in ("coil", "stab", "lash", "dead"):
        to = np.array(TAILS[name], float)
        # What lies on the floor does not follow the body
        way += p[name] * ((apply(back, to) if name == "dead" else to) - rest)
    k = np.arange(8) / 7
    way[:, 0] += p["wag"] * k ** 1.5 * 0.5
    way[:, 2] += p["wag"] * k ** 2 * 0.22
    d, d0 = unit(way[7] - way[6]), unit(rest[7] - rest[6])
    ang = math.degrees(math.atan2(d[2], -d[0]) - math.atan2(d0[2], -d0[0])) + p["prick"]
    m = turn("y", ang)[:3, :3]
    q = p["dead"]
    return way, way[7] + m @ v(-0.6, 0, -0.42) * (1 - q) + (d * 0.72 + v(0, 0, 0.12)) * q, m @ v(-0.85, 0, -0.72) * (1 - q) + d * q, m @ v(-1, 0, 1)


def loom(**pose):
    """The Jacquard: the open shed is its gape, the reed its teeth, the cloth its tongue, and the chain of cards its sting."""
    p = {**REST, **pose}
    f = Foe()
    body = move(p["x"], 0, p["z"]) @ about((1.4, 0, 1.0), "y", p["pitch"])
    upper = about(HINGE, "y", p["gape"])

    def between(q):
        """The throat is stretched between the jaws: what is near the upper one goes with it."""
        r = q - np.array(HINGE)
        a = np.degrees(np.arctan2(r[:, 2], -r[:, 0]))
        w = np.radians(p["gape"]) * np.clip(a / 32, 0, 1)
        out = q.copy()
        out[:, 0] = HINGE[0] + r[:, 0] * np.cos(w) + r[:, 2] * np.sin(w)
        out[:, 2] = HINGE[2] - r[:, 0] * np.sin(w) + r[:, 2] * np.cos(w)
        return out

    with f.frame(body):
        # Lower jaw: side beams, the breast beam and the cloth that is being woven, which is the floor of the mouth
        for y in (-1.16, 1.16):
            f.beam(WOOD, (1.7, y, 0.95), (-1.95, y, 0.92), 0.26, 0.42, bevel=0.04)
            joint(f, (1.55, y * 1.06, 1.02), 0.33)
        f.rod(WOOD, (-1.95, -1.32, 0.95), (-1.95, 1.32, 0.95), 0.27, segs=24)
        for y in (-1.36, 1.36):
            with f.frame(move(-1.95, y, 0.95), turn("x", 90)), f.turning("z", p["cloth"] * 2 * 360 / 14):
                f.gear("brass", 0.36, 0.1, 14, 0)
        for i in range(9):
            y = (i - 4) * 0.27
            spike(f, "boxwood", (-1.86, y, 1.1), (-1.98, y, 1.62 + (0.14 if i % 2 else 0)), 0.09, (0.05, 0, 0))
        throat(f, p, between)
        with f.frame(upper):
            jaw(f, p)
        way, at, to, up = tail_way(p, body)
        card_chain(f, way, 0.95, 34, p["reel"], (1.0, 0.72), rest=TAILS["rest"], lying=p["dead"] > 0.5)
        shuttle(f, at, to, 1.15, up=up)
    tongue(f, p, body)
    for name, (hip, knee, foot) in LEGS.items():
        hip1 = apply(body, np.array([hip]))[0]
        knee1, foot1 = reach(hip, knee, foot, hip1, v(*foot) + v(*p[name]))
        f.beam(WOOD, hip1, knee1, 0.24, 0.26, bevel=0.03)
        turned(f, WOOD, knee1, foot1, [(0.16, 0), (0.2, 0.1), (0.13, 0.2), (0.17, 0.42), (0.1, 0.68), (0.13, 0.74), (0.13, 0.78)])
        turned(f, "iron", knee1, foot1, [(0.17, 0.76), (0.15, 0.82), (0.03, 1.0)])
        joint(f, knee1, 0.24)
    torn(f, p["loose"], (-0.9, -1.3, 4.6))
    return f


def torn(f, t0, at, floor=-6.1):
    """Cards that tear off when one of these falls: `t0` runs from 0 to 1, and before that nothing is seen of them."""
    for i in range(7):
        t = min(max(t0 * 1.5 - i * 0.07, 0.0), 1.0)
        a = i * 2.4
        q = v(*at) + v(0.35 * i, -0.5 * math.sin(a), 0) + v(math.cos(a) * 1.3 * t, -0.9 * t, 1.6 * t + floor * t * t)
        q[2] = max(q[2], 0.05 + 0.01 * i)
        spin = 1 - t if q[2] > 0.13 else 0.0
        with f.named("loose"), f.frame(move(*q), turn("z", 50 * i + 200 * t), turn("x", 540 * spin * (1 if i % 2 else -1)), scale(min(max(t * 12, 1e-4), 1.0))):
            f.block("card", (0.62, 0.27, 0.03))
            for j in (-2, 0, 1):
                f.block("hole", (0.07, 0.1, 0.012), (j * 0.11, 0, 0.018))


def throat(f, p, between):
    with f.shaped(between):
        gape = curve([(-1.35, 0, 2.95), (0.0, 0, 2.7), (0.95, 0, 1.95), (1.1, 0, 1.2), (0.6, 0, 0.98)], 30)
        f.ribbon("maw", gape, 2.1, 0.04)
        with f.frame(move(0, 1.0, 0), UPRIGHT):
            f.plate("maw", [(-1.5, 1.0), (1.1, 1.0), (1.1, 1.9), (0.1, 2.75), (-1.4, 2.95)], 0.03)
        # Warp threads, tight as sinew, from the reed down the throat. The heddles lift every other one, and then the rest
        for i in range(13):
            u = (i - 6) / 6
            s = p["shed"] * (0.13 if i % 2 else -0.13)
            g = p["sag"] * (0.35 + 0.25 * math.sin(i * 2.1))
            f.tube("warp", curve([(-1.35, u * 1.0, 2.86), (0.0, u * 0.92, 2.42 + s - g), (0.75 + s * 0.4, u * 0.74, 1.75 + s - g * 0.8), (0.95, u * 0.62, 1.05)], 24), 0.03, 7)
    # The shuttle that flies through the shed, across the mouth and back, with the weft behind it
    y = p["fly"] * 0.95
    with f.frame(about(HINGE, "y", p["gape"] * 0.45), move(-0.62, 0, 1.86)):
        # It catches the light that falls in between the teeth
        with f.passing(move(0, y, 0), lit=move(-7, 0, 6)):
            shuttle(f, (0, 0, 0), (-0.15, -1, 0.1), 1.12, up=(-0.6, 0, 1))
        f.tube("redthread", curve([(0.2, 1.08, -0.55), (0.12, max(y + 0.8, 0.95), -0.3), (0.08, y + 0.7, -0.05)], 14), 0.04, 7)


def jaw(f, p):
    """The upper jaw is the lay of the loom with all that hangs from it, and the head rides on top."""
    for y in (-1.16, 1.16):
        for a, b in zip(q := [(1.55, 1.05), (1.15, 2.2), (0.1, 2.95), (-1.45, 3.12)], q[1:]):
            f.beam(WOOD, (a[0], y, a[1]), (b[0], y, b[1]), 0.24, 0.36, bevel=0.03)
    joint(f, (1.13, 1.05 * 1.16, 2.2), 0.2)
    # The wheel that drives it, and its pinion
    with f.frame(move(1.13, -1.38, 2.2), turn("x", 90)), f.turning("z", p["wheel"]):
        f.gear("brass", 0.6, 0.13, teeth=12, spokes=4, tooth=0.19)
    with f.frame(move(0.45, -1.38, 2.7), turn("x", 90)), f.turning("z", 30 - 2 * p["wheel"]):
        f.gear("iron", 0.3, 0.13, teeth=6, spokes=0, tooth=0.3)
        f.rod("brass", (0, 0, -0.12), (0, 0, 0.12), 0.09)
    # Teeth: the reed
    with f.frame(about((-1.55, 0, 3.1), "y", p["beat"])):
        f.block(WOOD, (0.42, 2.66, 0.44), (-1.55, 0, 3.1), bevel=0.05)
        f.block("brass", (0.12, 2.5, 0.1), (-1.72, 0, 2.86), bevel=0.02)
        for i in range(11):
            y = (i - 5) * 0.225
            long = 0.72 + 0.34 * (abs(i - 5) / 5) ** 2 + (0.16 if i % 2 == 0 else 0)
            spike(f, "steel", (-1.66, y, 2.9), (-1.72, y * 1.02, 2.88 - long), 0.105, (-0.05, 0, 0), flat=0.6, up=(1, 0, 0))
    with f.frame(move(-0.45 * p["slump"], 0, -0.5 * p["slump"]), about((-0.9, 0, 3.3), "y", p["nod"])):
        head(f, p)
    # The picking stick, that throws the shuttle
    shoulder, elbow, hand = v(0.5, 1.2, 2.45), v(-0.7, 2.0, 2.75), v(-2.0, 1.95, 2.3)
    with f.frame(about(shoulder, "y", p["arm"])):
        f.beam("oak", shoulder, elbow, 0.2, bevel=0.03)
        joint(f, elbow, 0.2)
        with f.frame(about(elbow, "y", p["hand"])):
            f.beam("oak", elbow, hand, 0.17, bevel=0.03)
            w = unit(hand - elbow)
            shuttle(f, hand + w * 0.42, w + v(0, 0, -0.35), 1.0, up=(-1, 0, 0.3))


def head(f, p):
    # Brow: the harness fans down from the head to the lay, as it does over the real loom. Its eyelets go up and down with the shed
    with f.frame(move(-1.02, 0, 3.28), turn("y", 12)):
        for i in range(12):
            u = (i - 5.5) / 5.5
            f.rod("thread", (-0.1, u * 1.12, 0), (0.25, u * 0.62, 0.86), 0.034, segs=8)
            k = 0.45 + p["shed"] * (0.16 if i % 2 else -0.16)
            f.ball("brass", (-0.1 + 0.35 * k, u * (1.12 - 0.5 * k), 0.86 * k), 0.075, 10)
        f.ribbon("maw", np.array([(0.02, 0, -0.02), (0.38, 0, 0.88)]), [2.3, 1.3], 0.03)
    with f.frame(move(-0.45, 0, 4.42), turn("y", -8)):
        f.block(WOOD, (1.1, 1.66, 0.56), bevel=0.05)
        f.block("brass", (1.28, 1.84, 0.13), (0, 0, 0.33), bevel=0.03)
        # Hooks, that the cards let up or hold down
        for i in range(7):
            k = p["shed"] * (0.1 if i % 2 else -0.1)
            f.rod("steel", (0.36 - i * 0.12, -0.6 + i * 0.2, 0.3), (0.36 - i * 0.12, -0.6 + i * 0.2, 0.62 + k), 0.035, segs=8)
            f.ball("brass", (0.36 - i * 0.12, -0.6 + i * 0.2, 0.64 + k), 0.075, 10)
    # The card that is being read hangs before the brow like a visor. Light falls through its holes
    f.rod("brass", (-1.2, -1.12, 4.24), (-1.2, 1.12, 4.24), 0.13)
    with f.frame(about((-1.2, 0, 4.24), "y", p["flap"]), about((-1.2, 0.9, 4.24), "x", p["askew"]), move(-1.5, 0, 3.84), turn("y", 22)):
        with f.frame(turn("y", -90), turn("z", 90)):
            f.plate("card", [(-1.06, 0.4), (-1.06, -0.22), (-0.86, -0.4), (-0.16, -0.4), (0, -0.27), (0.16, -0.4), (0.86, -0.4), (1.06, -0.22), (1.06, 0.4)], 0.06)
        for s in (-1, 1):
            for j, k in ((0.80, 0.2), (0.55, 0.0), (0.30, -0.2)):
                f.block("hole", (0.03, 0.33, 0.3), (-0.025, s * j, k))
                with f.frame(move(-0.03, s * j, k), scale(1, max(p["eyes"], 1e-4), max(p["eyes"], 1e-4))):
                    f.block("coal", (0.05, 0.23, 0.2))
            for j, k in ((0.86, -0.18), (0.28, 0.26), (0.1, 0.12)):
                f.block("hole", (0.03, 0.1, 0.1), (-0.025, s * j, k))


def tongue(f, p, body):
    """The cloth: tight in the mouth, over the breast beam and down to the floor, where it stays when the body moves."""
    pts = still = np.array([(0.95, 0, 1.0), (0.0, 0, 1.12), (-1.2, 0, 1.2), (-1.95, 0, 1.24), (-2.28, 0, 1.0), (-2.34, 0, 0.55), (-2.5, 0, 0.16), (-2.95, 0, 0.06), (-3.35, 0, 0.2), (-3.42, 0, 0.42)], float)
    hold = np.array([1, 1, 1, 1, 1, 0.72, 0.3, 0.08, 0, 0])[:, None]
    pts = pts + (apply(body, pts) - pts) * hold
    pts[7:, 2] += p["tip"] * np.array([0.02, 0.10, 0.26])
    pts[8:, 0] += p["tip"] * np.array([0.0, 0.10])
    pts[5:, 2] = np.maximum(pts[5:, 2], (0.3, 0.1, 0.06, 0.08, 0.1))
    way = curve(pts, 90)
    wide = [2.0, 2.0, 2.0, 1.75, 1.55, 1.5, 1.45]
    f.ribbon("crimson", way, wide, 0.05)
    for s in (-1, 1):
        f.ribbon("weld", way, wide, 0.02, u=(s * 0.46, s * 0.40) if s < 0 else (0.40, 0.46), lift=0.035)
    way0 = curve(still, 90)
    fr, fr0 = frames(way, (0, 1, 0)), frames(way0, (0, 1, 0))
    for i in range(-1, 9):
        t = (i + 0.55 + p["cloth"]) / 9
        k = min(max(min(t, 1 - t) * 9 + 0.45, 1e-4), 1.0)
        t = min(max(t, 0.0), 1.0)
        w = np.interp(t, np.linspace(0, 1, 7), wide)
        m, m0 = on_way(fr, way, t * 89), on_way(fr0, way0, t * 89)
        with f.passing(m, scale(w / 1.5, 1, 1), scale(k), lit=m0 @ scale(w / 1.5, 1, 1) @ scale(k)):
            for u in (-0.315, 0.0, 0.315):
                for mat, r, h in (("weld", 0.2, 0.036), ("crimson", 0.084, 0.046)):
                    with f.frame(move(u, 0, 0), turn("x", 90)):
                        f.plate(mat, [(r, 0), (0, r), (-r, 0), (0, -r)], 0.02, h)
                        f.plate(mat, [(r, 0), (0, r), (-r, 0), (0, -r)], 0.02, -h)


def idle(i):
    """Two picks to a round: the shed changes, the shuttle flies, the reed beats up, and cards and cloth go on. It starts in mid flight.
    The jaw itself hardly moves: it carries the whole head, and that would be too much beside somebody who is thinking."""
    side, k = divmod((i + 5) % 24, 12)
    s = 1.0 if side else -1.0
    a = i / 24 * TAU
    pick = keys(k, dict(shed=[(0, s), (3, -s)], fly=[(3, -s), (7, s)], gape=[(6, 0), (9, -1.0), (12, 0)], beat=[(5, 0), (7, -12), (9, 13), (12, 0)],
                        go=[(8, 0), (12, 1)], flap=[(8, 0), (9, -4), (10, 2), (12, 0)]))
    if i % 24 == 0:
        pick["fly"] = REST["fly"]
    on = ((i + 5) // 12 + pick.pop("go")) / 2
    tap = keys(i % 24, dict(fn=[(7, (0, 0, 0)), (9, (-0.05, 0, 0.3)), (10, (0, 0, 0)), (12, (-0.05, 0, 0.22)), (13, (0, 0, 0))]))
    return dict(pick, **tap, reel=on * STEP, cloth=on, wheel=i / 24 * 180, z=0.02 * math.sin(a), pitch=0.22 * math.sin(a), nod=0.8 * (math.sin(a + 0.6) - math.sin(0.6)),
                wag=0.45 * math.sin(a), prick=5 * math.sin(a), arm=-1.0 * (1 - math.cos(a)), hand=-3.0 * (1 - math.cos(a)), tip=0.5 * math.sin(a))


def hit(i):
    if i in (0, 7):
        return {}
    return keys(i, dict(
        x=[(0, 0), (1, 0.22), (2, 0.23), (4, 0.1), (7, 0)], pitch=[(0, 0), (1, 8), (2, 10), (4, 2), (5, -2), (7, 0)], gape=[(0, 0), (1, 9), (2, 6), (3, -8), (4, 2), (5, -4), (7, 0)],
        nod=[(0, 0), (1, 5), (2, 13), (3, 8), (5, -4), (7, 0)], flap=[(0, 0), (1, 14), (2, -22), (3, 10), (5, -6), (7, 0)], askew=[(0, 0), (2, 11), (4, -6), (6, 2), (7, 0)],
        eyes=[(0, 1), (1, 0.15), (2, 0.5), (3, 1)], lash=[(0, 0), (1, 0.45), (2, 0.65), (3, 0.6), (5, -0.15), (7, 0)], beat=[(0, 0), (1, 16), (2, -12), (4, 7), (7, 0)],
        arm=[(0, 0), (2, 22), (7, 0)], hand=[(0, 0), (1, -14), (2, 24), (4, -8), (7, 0)], fn=[(0, (0, 0, 0)), (2, (0.2, 0, 0.35)), (4, (0, 0, 0))], ff=[(0, (0, 0, 0)), (2, (0.15, 0, 0.25)), (4, (0, 0, 0))],
        shed=[(0, 1), (1, -1), (3, 1), (4, -0.6), (6, 1)], tip=[(0, 0), (2, 1.2), (7, 0)]))


def strike(i):
    if i in (0, 13):
        return {}
    return keys(i, dict(
        x=[(0, 0), (3, 0.25), (4, 0.22), (7, -0.5), (8, -0.48), (13, 0)], z=[(0, 0), (4, -0.14), (6, 0.12), (7, -0.05), (13, 0)], pitch=[(0, 0), (4, 9), (5, 9), (7, -5), (9, -3), (13, 0)],
        gape=[(0, 0), (4, 11), (6, 12), (7, -9), (8, -10), (9, -7), (10, -9), (13, 0)], nod=[(0, 0), (4, 9), (7, -7), (13, 0)], coil=[(0, 0), (4, 1), (5, 0.85), (6, 0.2), (7, 0)],
        stab=[(4, 0), (5, 0.15), (6, 0.75), (7, 1.0), (8, 1.04), (13, 0)], prick=[(0, 0), (4, -14), (7, 10), (13, 0)], arm=[(0, 0), (4, 20), (7, -12), (13, 0)], hand=[(0, 0), (4, 26), (7, -10), (13, 0)],
        beat=[(0, 0), (4, 14), (6, 16), (7, -8), (8, 6), (13, 0)], shed=[(0, 1), (4, -1), (9, -1), (12, 1)], fly=[(0, 0.1), (3, 1), (5, 1), (7, -1), (10, -1), (13, 0.1)], reel=[(4, 0), (8, 4), (13, 4)], cloth=[(5, 0), (9, 1), (13, 1)],
        wheel=[(0, 0), (12, 90)], fn=[(4, (0, 0, 0)), (5, (-0.1, 0, 0.35)), (7, (-0.4, 0, 0)), (10, (-0.4, 0, 0)), (11, (-0.2, 0, 0.2)), (12, (0, 0, 0))],
        ff=[(4, (0, 0, 0)), (6, (-0.15, 0, 0.35)), (7, (-0.3, 0, 0)), (9, (-0.3, 0, 0)), (10, (-0.15, 0, 0.2)), (11, (0, 0, 0))], tip=[(0, 0), (5, 0.4), (7, 1.6), (13, 0)]))


def fall(i):
    return keys(i, dict(
        x=[(0, 0), (2, 0.09), (6, 0.04), (15, 0.04)], z=[(0, 0), (2, 0.16), (3, 0.1), (6, -0.58), (7, -0.46), (8, -0.58)], pitch=[(0, 0), (2, 8), (4, 2), (6, -2), (7, 1), (8, -1.5)],
        gape=[(0, 0), (2, 12), (5, 9), (7, -16), (8, -9), (10, -19), (11, -17), (12, -19)], beat=[(0, 0), (2, 12), (7, -14), (9, 6), (11, -4)], nod=[(0, 0), (2, 12), (6, 4), (9, -24), (10, -19), (12, -27)], slump=[(6, 0), (9, 0.8), (10, 0.7), (12, 1)],
        flap=[(0, 0), (2, 12), (8, -24), (10, 6), (12, -6)], askew=[(2, 0), (8, 6), (10, 34), (11, 26), (13, 30)], eyes=[(0, 1), (1, 0.2), (2, 1), (4, 0.3), (5, 0.8), (7, 0)],
        lash=[(0, 0), (2, 0.7), (6, 0)], dead=[(3, 0), (7, 0.32), (10, 0.9), (11, 1.0), (12, 0.96), (13, 1.0)], sag=[(6, 0), (11, 1)], shed=[(0, 1), (2, -1), (4, 0.6), (6, 0)], fly=[(0, 0.1), (3, -0.5), (8, 0.3)],
        arm=[(0, 0), (2, 18), (8, 20), (10, 16)], hand=[(0, 0), (2, 20), (8, -24), (9, -16), (11, -22)], wheel=[(0, 0), (4, -40), (12, -70)], prick=[(4, 0), (11, -4)],
        fn=[(0, (0, 0, 0)), (3, (0, 0, 0)), (6, (-0.42, -0.06, 0))], ff=[(3, (0, 0, 0)), (6, (-0.4, 0.4, 0))], bn=[(3, (0, 0, 0)), (6, (0.05, -0.08, 0))], bf=[(3, (0, 0, 0)), (6, (0.3, 0.4, 0))],
        tip=[(0, 0), (6, 1.2), (9, 0)], loose=[(3, 0), (15, 1)]))


CLIPS = dict(idle=idle, hit=hit, strike=strike, fall=fall)
FOES = {
    "loom": dict(make=loom, clips=CLIPS, yaw=38, raised=8, room=(10, 20, 8)),
}
