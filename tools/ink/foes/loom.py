"""The Jacquard Loom, awake."""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, joint, paw, spike, turned
from kit import TAU, Foe, about, aim, apply, curve, frames, keys, length, move, reach, scale, stuff, turn, unit, v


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


def card_chain(f, path, wide=0.78, n=36, reel=0.0, thin=(1.0, 1.0), first=0, rest=None, lying=False, piece=None, cord="redthread"):
    """An endless chain of `n` punched cards along a way, laced at both edges and `reel` cards on. After `STEP` cards it looks the same
    again. It narrows from `thin[0]` to `thin[1]` over its last third. `rest` is the way it hangs at rest.
    `piece` builds something else than cards, given its width and which of the `STEP` kinds it is."""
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
            if piece:
                piece(f, wide, (i + first) % STEP)
                continue
            f.block("card", (wide, 0.035, 0.29))
            for s in (-1, 1):
                for j, bit in enumerate(CHAIN[(i + first) % STEP]):
                    if bit == "1":
                        f.block("hole", (wide * 0.105, 0.012, 0.12), (wide * (j - 2) * 0.165, s * 0.022, 0))
    for s in (-1, 1):
        lace = np.array([(fr[j] @ v(s * wide * width(j / 899) * 0.44, 0, 0, 1))[:3] for j in range(0, 900, 20)])
        f.tube(cord, lace, 0.028, 8)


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
FACE = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet's x goes to the right of who looks at it, y up, z at them
HAT = move(-0.45, 0, 4.42), turn("y", -8)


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


def sting(f, p, body, upper):
    """The tail of the Jacquard: its chain of cards, with a shuttle at the end."""
    way, at, to, up = tail_way(p, body)
    card_chain(f, way, 0.95, 34, p["reel"], (1.0, 0.72), rest=TAILS["rest"], lying=p["dead"] > 0.5)
    shuttle(f, at, to, 1.15, up=up)


def loom(tail=None, head=None, tongue=None, drive=None, scrap=None, **pose):
    """The Jacquard: the open shed is its gape, the reed its teeth, the cloth its tongue, and the chain of cards its sting. The other looms
    have another tail, head, tongue or drive, given as functions, and lose something else than cards when they fall."""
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
            jaw(f, p, head or card_face, drive or cogs)
        (tail or sting)(f, p, body, upper)
    (tongue or cloth)(f, p, body)
    for name, (hip, knee, foot) in LEGS.items():
        hip1 = apply(body, np.array([hip]))[0]
        knee1, foot1 = reach(hip, knee, foot, hip1, v(*foot) + v(*p[name]))
        f.beam(WOOD, hip1, knee1, 0.24, 0.26, bevel=0.03)
        turned(f, WOOD, knee1, foot1, [(0.16, 0), (0.2, 0.1), (0.13, 0.2), (0.17, 0.42), (0.1, 0.68), (0.13, 0.74), (0.13, 0.78)])
        turned(f, "iron", knee1, foot1, [(0.17, 0.76), (0.15, 0.82), (0.03, 1.0)])
        joint(f, knee1, 0.24)
    (scrap or torn)(f, p["loose"], (-0.9, -1.3, 4.6))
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


def cogs(f, p):
    """The wheel that drives it, and its pinion."""
    with f.frame(move(1.13, -1.38, 2.2), turn("x", 90)), f.turning("z", p["wheel"]):
        f.gear("brass", 0.6, 0.13, teeth=12, spokes=4, tooth=0.19)
    with f.frame(move(0.45, -1.38, 2.7), turn("x", 90)), f.turning("z", 30 - 2 * p["wheel"]):
        f.gear("iron", 0.3, 0.13, teeth=6, spokes=0, tooth=0.3)
        f.rod("brass", (0, 0, -0.12), (0, 0, 0.12), 0.09)


def crown(p):
    """Where the head is on the jaw."""
    return move(-0.45 * p["slump"], 0, -0.5 * p["slump"]), about((-0.9, 0, 3.3), "y", p["nod"])


def jaw(f, p, head, drive):
    """The upper jaw is the lay of the loom with all that hangs from it, and the head rides on top."""
    for y in (-1.16, 1.16):
        for a, b in zip(q := [(1.55, 1.05), (1.15, 2.2), (0.1, 2.95), (-1.45, 3.12)], q[1:]):
            f.beam(WOOD, (a[0], y, a[1]), (b[0], y, b[1]), 0.24, 0.36, bevel=0.03)
    joint(f, (1.13, 1.05 * 1.16, 2.2), 0.2)
    drive(f, p)
    # Teeth: the reed
    with f.frame(about((-1.55, 0, 3.1), "y", p["beat"])):
        f.block(WOOD, (0.42, 2.66, 0.44), (-1.55, 0, 3.1), bevel=0.05)
        f.block("brass", (0.12, 2.5, 0.1), (-1.72, 0, 2.86), bevel=0.02)
        for i in range(11):
            y = (i - 5) * 0.225
            long = 0.72 + 0.34 * (abs(i - 5) / 5) ** 2 + (0.16 if i % 2 == 0 else 0)
            spike(f, "steel", (-1.66, y, 2.9), (-1.72, y * 1.02, 2.88 - long), 0.105, (-0.05, 0, 0), flat=0.6, up=(1, 0, 0))
    with f.frame(*crown(p)):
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


def harness(f, p):
    # Brow: the harness fans down from the head to the lay, as it does over the real loom. Its eyelets go up and down with the shed
    with f.frame(move(-1.02, 0, 3.28), turn("y", 12)):
        for i in range(12):
            u = (i - 5.5) / 5.5
            f.rod("thread", (-0.1, u * 1.12, 0), (0.25, u * 0.62, 0.86), 0.034, segs=8)
            k = 0.45 + p["shed"] * (0.16 if i % 2 else -0.16)
            f.ball("brass", (-0.1 + 0.35 * k, u * (1.12 - 0.5 * k), 0.86 * k), 0.075, 10)
        f.ribbon("maw", np.array([(0.02, 0, -0.02), (0.38, 0, 0.88)]), [2.3, 1.3], 0.03)


def hat(f):
    f.block(WOOD, (1.1, 1.66, 0.56), bevel=0.05)
    f.block("brass", (1.28, 1.84, 0.13), (0, 0, 0.33), bevel=0.03)


def card_face(f, p):
    harness(f, p)
    with f.frame(*HAT):
        hat(f)
        # Hooks, that the cards let up or hold down
        for i in range(7):
            k = p["shed"] * (0.1 if i % 2 else -0.1)
            f.rod("steel", (0.36 - i * 0.12, -0.6 + i * 0.2, 0.3), (0.36 - i * 0.12, -0.6 + i * 0.2, 0.62 + k), 0.035, segs=8)
            f.ball("brass", (0.36 - i * 0.12, -0.6 + i * 0.2, 0.64 + k), 0.075, 10)
    visor(f, p)


def visor(f, p):
    """The card that is being read hangs before the brow. Light falls through its holes."""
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


def diamonds(f):
    for u in (-0.315, 0.0, 0.315):
        for mat, r, h in (("weld", 0.2, 0.036), ("crimson", 0.084, 0.046)):
            with f.frame(move(u, 0, 0), turn("x", 90)):
                f.plate(mat, [(r, 0), (0, r), (-r, 0), (0, -r)], 0.02, h)
                f.plate(mat, [(r, 0), (0, r), (-r, 0), (0, -r)], 0.02, -h)


def cloth(f, p, body, mark=diamonds, lines=()):
    """The tongue of the Jacquard: tight in the mouth, over the breast beam and down to the floor, where it stays when the body moves."""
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
    for mat, a, b in lines:
        for lift in (-0.034, 0.034):
            f.ribbon(mat, way, wide, 0.02, u=(a, b), lift=lift)
    way0 = curve(still, 90)
    fr, fr0 = frames(way, (0, 1, 0)), frames(way0, (0, 1, 0))
    for i in range(-1, 9):
        t = (i + 0.55 + p["cloth"]) / 9
        k = min(max(min(t, 1 - t) * 9 + 0.45, 1e-4), 1.0)
        t = min(max(t, 0.0), 1.0)
        w = np.interp(t, np.linspace(0, 1, 7), wide)
        m, m0 = on_way(fr, way, t * 89), on_way(fr0, way0, t * 89)
        with f.passing(m, scale(w / 1.5, 1, 1), scale(k), lit=m0 @ scale(w / 1.5, 1, 1) @ scale(k)):
            mark(f)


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


# ---------------------------------------------------------------------------------------------------------------------
# The Carpet Loom
# ---------------------------------------------------------------------------------------------------------------------
# The way of the carpet from the throat to the roll, in the frame of the body; at rest its end lies on the floor. The roll takes what is left.
RUG = {
    "rest": [(0.95, 0, 1.0), (0.0, 0, 1.12), (-1.2, 0, 1.2), (-1.95, 0, 1.33), (-2.4, 0, 1.2), (-2.86, 0, 1.13)],
    "tuck": [(0.95, 0, 1.0), (0.0, 0, 1.12), (-1.2, 0, 1.24), (-1.7, 0, 1.45), (-1.95, 0, 1.85), (-2.3, 0, 2.3)],
    "shot": [(0.95, 0, 1.0), (0.0, 0, 1.15), (-1.2, 0, 1.4), (-1.95, 0, 1.75), (-2.8, 0, 2.3), (-3.62, 0, 2.62)],
    "drop": [(0.95, 0, 1.0), (0.0, 0, 1.12), (-1.2, 0, 1.2), (-1.95, 0, 1.33), (-2.6, 0, 1.3), (-3.3, 0, 1.13)],
}
RUG_LONG, RUG_WIDE, RUG_LAYER, CORE = 9.4, 2.06, 0.175, 0.12


def rug_way(p, body):
    """The carpet as a line of even steps from the throat to its end on the core of the roll. However much is wound up, a point of the line stays
    the same piece of carpet. Also the middle of the roll and its radius."""
    rest = np.array(RUG["rest"], float)
    pts = rest + (apply(body, rest) - rest) * np.array([1, 1, 1, 1, 0.6, 0.0])[:, None]
    for name in ("tuck", "shot", "drop"):
        to = np.array(RUG[name], float)
        pts = pts + p[name] * ((to if name == "drop" else apply(body, to)) - rest)
    free = curve(pts, 160)
    wound = RUG_LONG - length(free)
    k = RUG_LAYER / math.pi
    big = math.sqrt(CORE ** 2 + wound * k)
    s = np.linspace(0, wound, 400)[1:]
    r = np.sqrt(big ** 2 - k * s)
    d = unit(free[-1] - free[-2])
    a = math.atan2(d[2], d[0]) + 2 / k * (big - r)
    mid = free[-1] + v(-d[2], 0, d[0]) * big
    roll = mid + np.column_stack([np.sin(a) * r, 0 * a, -np.cos(a) * r])
    return curve(np.vstack([free[:-1], roll]), 150), mid, big


def patch(f, mat, way, u, s, lift):
    """A piece of the pattern: from `u[0]` to `u[1]` across the carpet and from `s[0]` to `s[1]` along it, `lift` over its upper side. Its marks
    are its own, so it can move on with the carpet."""
    far = np.linspace(0, RUG_LONG, len(way))
    at = lambda q: np.stack([np.interp(q, far, way[:, i]) for i in range(3)], -1)
    path = at(np.clip(np.linspace(*s, 6), 0, RUG_LONG - 1e-3 * np.arange(6)[::-1]))
    m = aim(at(sum(s) / 2), at(sum(s) / 2 + 0.03) - at(sum(s) / 2 - 0.03), (0, 1, 0))
    back = np.linalg.inv(m)
    with f.passing(m, lit=m @ np.eye(4)):
        f.ribbon(mat, apply(back, path), 1.0, 0.03, side=back[:3, :3] @ v(0, 1, 0), u=u, lift=lift)


def carpet(f, p, body):
    """The tongue of the Carpet Loom, thick, with the finished part rolled up around a pole. `cloth` counts the medallions that were woven."""
    way, mid, big = rug_way(p, body)
    # The light is that of where it is now: what lies outermost when it is thrown lies in the dark of the roll at rest
    with f.turning("z", 0):
        f.ribbon("rug", way, RUG_WIDE, 0.12)
        for s in (-1, 1):
            for mat, a, b, h in (("rugedge", 0.36, 0.497, 0.075), ("ruggold", 0.325, 0.36, 0.078)):
                for side in (-1, 1):
                    f.ribbon(mat, way, RUG_WIDE, 0.02, u=(min(s * a, s * b), max(s * a, s * b)), lift=side * h)
    pitch = 1.02
    for i in range(-1, 6):
        s = 1.55 + (i + p["cloth"]) * pitch
        for mat, wide, long, h in (("ruggold", 0.5, 0.2, 0.08), ("ruggold", 0.34, 0.36, 0.08), ("rugedge", 0.32, 0.12, 0.092), ("rugedge", 0.17, 0.24, 0.092), ("thread", 0.1, 0.09, 0.104)):
            patch(f, mat, way, (-wide, wide), (s - long, s + long), -h)
    f.rod("oak", mid + v(0, -1.36, 0), mid + v(0, 1.36, 0), 0.11)
    for s in (-1, 1):
        f.ball("brass", mid + v(0, s * 1.4, 0), 0.17, 16)


RIBS, SPOOLS = 7, 4
WOOLS = ("wool1", "wool2", "wool3", "wool4")


def spool(f, wool, r, long):
    """A bobbin of wool about z, from 0 to `long`."""
    f.lathe("boxwood", [(0, 0), (r, 0), (r, long * 0.12), (r * 0.5, long * 0.2)], 18)
    f.lathe(wool, [(r * 0.6, long * 0.12), (r * 0.9, long * 0.24), (r * 0.94, long * 0.5), (r * 0.9, long * 0.76), (r * 0.6, long * 0.88)], 18, crease=170)
    f.lathe("boxwood", [(r * 0.5, long * 0.8), (r, long * 0.88), (r, long), (0, long)], 18)


def creel(f, p, body, upper):
    """What the Carpet Loom has instead of a sting: the frame its wool comes from, spread like the tail of a peacock."""
    ribs = []
    for i in range(RIBS):
        k = i - (RIBS - 1) / 2
        ribs.append(move(1.75, 0, 1.2) @ turn("y", p["lean"] + 5) @ turn("x", k * 17 * (1 + p["spread"])) @ turn("y", -p["cup"] * abs(k) + 2.0 * p["ruffle"] * (1 if i % 2 else -1)))
    for r, thick in ((1.62, 0.1), (4.42, 0.08)):
        rail = curve([m[:3, 3] + m[:3, 2] * r for m in ribs], 50)
        f.tube(WOOD, rail, thick, 10)
    hatted = upper @ crown(p)[0] @ crown(p)[1] @ HAT[0] @ HAT[1]
    for i, m in enumerate(ribs):
        with f.frame(m):
            f.rod(WOOD, (0, 0, 0.2), (0, 0, 4.62), 0.085)
            f.ball("brass", (0, 0, 4.66), 0.15, 14)
            for j in range(SPOOLS):
                r = 1.78 + j * 0.655
                with f.frame(move(0, 0, r)):
                    spool(f, WOOLS[j], 0.075 + 0.108 * r, 0.6)
    # The wool runs together at the back of the head
    for i, m in enumerate(ribs):
        for j in (1, 3) if i % 2 == 0 else (2, 3):
            a = apply(m, np.array([(-0.075 - 0.09 * (1.78 + j * 0.655), 0, 2.1 + j * 0.655)]))[0]
            b = apply(hatted, np.array([(0.5, (i - 3) * 0.2, 0.1 + 0.12 * (j - 1))]))[0]
            f.tube(WOOLS[j], curve([a, (a + b) / 2 - v(0, 0, 0.18 + p["sag"] * 0.6), b], 12), 0.052, 8)


def rug_face(f, p):
    """The card it sees through is the one of the Jacquard, but it wears its own work on the head, with the fringe over its brow."""
    harness(f, p)
    with f.frame(*HAT):
        f.block(WOOD, (1.1, 1.66, 0.56), bevel=0.05)
        way = curve([(0.66, 0, -0.1), (0.64, 0, 0.26), (0.3, 0, 0.39), (-0.4, 0, 0.39), (-0.78, 0, 0.32), (-0.95, 0, 0.1)], 40)
        f.ribbon("rug", way, 1.96, 0.13)
        for s in (-1, 1):
            f.ribbon("rugedge", way, 1.96, 0.02, u=(min(s * 0.37, s * 0.497), max(s * 0.37, s * 0.497)), lift=-0.075)
            f.ribbon("ruggold", way, 1.96, 0.02, u=(min(s * 0.33, s * 0.37), max(s * 0.33, s * 0.37)), lift=-0.078)
        with f.frame(move(-0.1, 0, 0.475)):
            for mat, a, h in (("ruggold", 0.44, 0.0), ("rugedge", 0.26, 0.015)):
                f.plate(mat, [(a, 0), (0, a * 1.25), (-a, 0), (0, -a * 1.25)], 0.02, h)
        for i in range(15):
            u = (i - 7) / 7
            long = 0.2 + 0.05 * (i % 2) + 0.16 * abs(u) ** 2
            swing = -0.012 * p["flap"]
            f.tube("thread", curve([(-0.93, u * 0.93, 0.14), (-1.02 + swing * 0.4, u * 0.95, 0.14 - long * 0.5), (-1.02 + swing, u * 0.97, 0.14 - long)], 8), [0.05, 0.075, 0.03], 8)
    visor(f, p)


def spill(f, t0, at, floor=-6.1):
    """Bobbins that come off the creel when it falls, and roll away."""
    for i in range(7):
        t = min(max(t0 * 1.6 - i * 0.075, 0.0), 1.0)
        a = i * 2.4
        q = v(1.6 - 0.45 * i, -1.2 - 0.25 * math.sin(a), 4.4) + v((-1.5 if i % 2 else 0.7) * t, -1.0 * t, 1.5 * t + floor * t * t)
        r = 0.27 + 0.03 * (i % 3)
        q[2] = max(q[2], r * 0.97)
        with f.named("loose"), f.frame(move(*q), turn("z", 25 * math.sin(a)), turn("x", 90 + 200 * max(0.6 - t, 0)), scale(min(max(t * 12, 1e-4), 1.0))):
            with f.frame(move(0, 0, -0.28)):
                spool(f, WOOLS[i % 4], r, 0.56)


REST |= dict(lean=0.0, spread=0.0, cup=4.0, ruffle=0.0, tuck=0.0, shot=0.0, drop=0.0)


def carpet_idle(i):
    """The loom's own round. The creel breathes with it, as a tail that is worn with pride."""
    a = i / 24 * TAU
    return {**raised_arm(idle(i)), "spread": 0.025 * math.sin(a), "lean": 0.8 * math.sin(a), "ruffle": 0.6 * math.sin(2 * a)}


def raised_arm(p, k=1.0):
    """The poses of the Jacquard, with the picking stick held higher."""
    return {**p, "arm": 16 * k + p.get("arm", 0.0), "hand": 34 * k + p.get("hand", 0.0)}


def carpet_hit(i):
    """The creel is shaken and its ribs rattle."""
    p = raised_arm(hit(i))
    if i in (0, 7):
        return p
    return {**p, **keys(i, dict(lean=[(0, 0), (1, -13), (2, -19), (3, -12), (4, -4), (5, 3), (7, 0)], spread=[(0, 0), (1, -0.02), (2, -0.05), (4, -0.12), (7, 0)], ruffle=[(0, 0), (1, 5), (2, -5), (3, 4), (4, -3), (5, 2), (7, 0)],
                                drop=[(0, 0), (2, 0.12), (4, 0.0), (7, 0)], x=[(0, 0), (1, 0.03), (2, -0.02), (4, 0.05), (7, 0)]))}


def carpet_strike(i):
    """The carpet is its fist: rolled in under the teeth while the creel spreads, and then thrown out."""
    if i in (0, 13):
        return raised_arm({})
    return raised_arm(keys(i, dict(
        x=[(0, 0), (3, 0.05), (5, 0.05), (7, 0.02), (8, 0.0), (13, 0)], z=[(0, 0), (4, -0.12), (6, 0.1), (7, 0), (13, 0)], pitch=[(0, 0), (4, 9), (5, 10), (7, -1), (9, -2), (13, 0)],
        gape=[(0, 0), (4, 7), (5, 8), (7, 13), (8, 11), (10, -4), (13, 0)], nod=[(0, 0), (4, 6), (7, -13), (9, -8), (13, 0)], beat=[(0, 0), (4, 14), (6, 16), (7, -8), (8, 6), (13, 0)],
        tuck=[(0, 0), (3, 0.9), (4, 1), (5, 1), (6, 0.25), (7, 0)], shot=[(5, 0), (6, 0.75), (7, 1), (8, 0.97), (10, 0)], drop=[(8, 0), (10, 1), (11, 0.7), (13, 0)],
        lean=[(0, 0), (3, -14), (4, -16), (5, -14), (7, -13), (8, -14), (11, 3), (13, 0)], spread=[(0, 0), (4, 0.03), (5, 0.03), (7, -0.14), (9, -0.05), (13, 0)], cup=[(0, 4), (4, 2), (7, 9), (13, 4)], ruffle=[(6, 0), (7, 3), (8, -3), (9, 2), (11, 0)],
        arm=[(0, 0), (4, 14), (7, -6), (13, 0)], hand=[(0, 0), (4, 12), (7, -8), (13, 0)], shed=[(0, 1), (4, -1), (9, -1), (12, 1)], fly=[(0, 0.1), (3, 1), (5, 1), (7, -1), (10, -1), (13, 0.1)],
        cloth=[(0, 0)], wheel=[(0, 0), (12, 90)], fn=[(4, (0, 0, 0)), (5, (-0.05, 0, 0.35)), (7, (-0.3, 0, 0)), (10, (-0.3, 0, 0)), (11, (-0.15, 0, 0.2)), (12, (0, 0, 0))],
        ff=[(4, (0, 0, 0)), (6, (-0.1, 0, 0.35)), (7, (-0.25, 0, 0)), (9, (-0.25, 0, 0)), (10, (-0.12, 0, 0.2)), (11, (0, 0, 0))])))


def carpet_fall(i):
    """It sinks down, the creel sways, and then the whole of it topples forward over its own head. The bobbins roll away."""
    return raised_arm({**fall(i), **keys(i, dict(
        lean=[(0, 0), (2, -11), (4, -8), (6, 1), (7, 4), (10, -47), (11, -41), (12, -48), (13, -46)], spread=[(0, 0), (4, -0.06), (6, -0.04), (10, -0.12), (12, -0.05)], cup=[(0, 4), (7, 4), (10, 1)],
        ruffle=[(0, 0), (2, 4), (4, -4), (6, 3), (9, -2), (10, 6), (12, 4)], drop=[(0, 0), (4, 0), (9, 1.0), (10, 0.92), (11, 1.0)]))}, 1 - min(max(i - 5, 0) / 5, 1))


# ---------------------------------------------------------------------------------------------------------------------
# The Power Loom
# ---------------------------------------------------------------------------------------------------------------------
# Its tail is an arm in three pieces that are driven by belts, each from the shaft of the one before. The way every piece points, in the frame of the body.
SHAFT = (1.75, 0, 1.7)
PIECES = (2.7, 3.2, 1.0)
ARM = {
    "rest": [(0.3, 0, 0.95), (-0.87, 0, 0.5), (-0.99, 0, -0.14)],
    "coil": [(0.12, 0, 0.99), (-0.93, 0, 0.36), (-0.98, 0, -0.16)],
    "stab": [(-0.25, 0, 0.97), (-0.955, 0, 0.29), (-0.74, 0, -0.67)],
    "lash": [(0.45, 0, 0.89), (-0.78, 0, 0.62), (-0.99, 0, 0.12)],
    "dead": [(-0.22, -0.94, -0.24), (-0.99, -0.04, 0.05), (-0.3, 0.95, -0.05)],
}


def belt(f, ra, rb, far, run, wide=0.25, at=0.0):
    """A leather belt around two pulleys whose shafts are `far` apart along x and turn about z. `run` is how many fasteners it has moved on."""
    a = math.acos((ra - rb) / far)
    spot = lambda t: v(math.cos(t), math.sin(t), 0)
    arc = lambda r, x, t0, t1, n: [v(x, 0, at) + r * spot(t) for t in np.linspace(t0, t1, n)]
    way = np.array(arc(ra, 0, a, a, 1) + arc(rb, far, a, -a, 16) + arc(ra, 0, -a, a - TAU, 20))
    way = np.vstack([way[0] + (way[1] - way[0]) * np.linspace(0, 0.98, 12)[:, None], way[1:17], way[16] + (way[17] - way[16]) * np.linspace(0.02, 0.98, 12)[:, None], way[17:]])
    f.ribbon("belt", way, wide, 0.06, side=(0, 0, 1))
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    count = round(long[-1] / 1.1)
    for i in range(count):
        s = (i + 0.3 + run) % count / count * long[-1]
        q, r = (np.array([np.interp(s + d, long, way[:, k]) for k in range(3)]) for d in (0, 0.02))
        with f.passing(aim(q, r - q if s + 0.02 < long[-1] else way[-1] - way[-2], (0, 0, 1))):
            f.block("thread", (wide * 0.86, 0.1, 0.1))


def pulley(f, r, wide, at=0.0, face="pulley"):
    """A solid pulley about z with a painted face."""
    h = wide / 2
    with f.frame(move(0, 0, at)):
        f.lathe("steel", [(r * 0.86, -h), (r, -h), (r * 1.03, 0), (r, h), (r * 0.86, h)], 28)
        f.lathe(face, [(r * 0.2, -h * 0.7), (r * 0.88, -h * 0.7), (r * 0.88, h * 0.7), (r * 0.2, h * 0.7)], 28)
        f.lathe("brass", [(0.02, -h * 1.5), (r * 0.3, -h * 1.5), (r * 0.36, -h), (r * 0.36, h), (0.02, h)], 16)


def flywheel(f, r, wide, spokes=6):
    """A wheel for a flat belt about z, its arms bent like an S so that they do not crack when the iron cools."""
    h = wide / 2
    f.lathe("pulley", [(r * 0.84, -h), (r * 0.98, -h), (r, 0), (r * 0.98, h), (r * 0.84, h), (r * 0.82, 0), (r * 0.84, -h)], 48)
    for i in range(spokes):
        a = i / spokes * TAU
        pts = [v(math.cos(a + b) * r * q, math.sin(a + b) * r * q, 0) for q, b in ((0.16, 0), (0.36, 0.26), (0.6, 0.18), (0.86, -0.08))]
        f.tube("pulley", curve(pts, 12), [r * 0.105, r * 0.075, r * 0.085], 10, up=(0, 0, 1), flat=0.8)
    f.lathe("brass", [(0.02, -h * 1.3), (r * 0.14, -h * 1.3), (r * 0.22, -h), (r * 0.22, h), (0.02, h)], 20)


def casting(f, long, w0, w1, at, thick=0.15):
    """A flat arm of cast iron along x, wide at the shaft, with holes to make it light."""
    half = lambda r, a, b: [(math.cos(t) * r, math.sin(t) * r) for t in np.linspace(a, b, 9)]
    f.plate(WOOD, [(long + x, y) for x, y in half(w1, -math.pi / 2, math.pi / 2)] + half(w0, math.pi / 2, math.pi * 1.5), thick, at)
    for i in range(4):
        x = long * (0.24 + 0.17 * i)
        r = (w0 + (w1 - w0) * x / long) * 0.46
        with f.frame(move(x, 0, at - thick / 2 - 0.004), scale(1.75, 1, 1)):
            f.plate("hole", [(math.cos(t) * r, math.sin(t) * r) for t in np.arange(12) / 12 * TAU], 0.02)


def driven_arm(f, p, body, upper):
    """The sting of the Power Loom: a shuttle at the end of an arm, driven from the flywheel by one belt after the other."""
    ways = np.array(ARM["rest"], float)
    for name in ("coil", "stab", "lash", "dead"):
        ways = ways + p[name] * (np.array(ARM[name], float) - np.array(ARM["rest"]))
    flat = min(max(p["dead"], 0.0), 1.0)
    axis = unit(v(0.02, 1 - flat, -0.96 * flat))  # on the floor the belts are uppermost
    with f.frame(move(*SHAFT), turn("x", 90)):
        f.rod("steel", (0, 0, -0.35), (0, 0, 1.75), 0.13)
        with f.frame(move(0, 0, 1.55)), f.turning("z", p["wheel"] * 2 / 3):
            flywheel(f, 1.12, 0.34)
    for y in (-0.62, 0.62):
        f.beam(WOOD, (1.55, y * 1.5, 0.95), (SHAFT[0], y, SHAFT[2]), 0.16, 0.3, bevel=0.03)
    at = v(*SHAFT)
    sizes = ((0.6, 0.44), (0.52, 0.34))
    for i, (way, long) in enumerate(zip(ways, PIECES)):
        d = unit(unit(way) + v(0, 0, 0.012 * p["wag"] * (i + 1)))
        if i == 2:
            d = unit(d + v(0, 0, 0.012 * p["prick"]))
        z = unit(axis - d * axis.dot(d))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = d, np.cross(z, d), z, at
        with f.frame(m):
            if i < 2:
                casting(f, long, 0.27, 0.2, 0.12 + 0.16 * i)
                ra, rb = sizes[i]
                pulley(f, ra, 0.27, -0.16 - 0.3 * i)
                with f.frame(move(long, 0, 0)):
                    pulley(f, rb, 0.27, -0.16 - 0.3 * i)
                belt(f, ra + 0.04, rb + 0.04, long, p["reel"] / STEP, 0.23, -0.16 - 0.3 * i)
            else:
                casting(f, long, 0.2, 0.16, 0.06, 0.2)
                f.lathe("iron", [(0.12, -0.7), (0.17, -0.7), (0.17, 0.4), (0.12, 0.4)], 16)
                shuttle(f, (long + 0.62, 0, 0), (1, 0, 0), 1.4, up=(0, 0.3, -1))
        at = at + d * long


def iron_face(f, p):
    """The cast arch with the number of the loom, and below it the two dials that count its picks. They look at you."""
    harness(f, p)
    with f.frame(*HAT):
        f.block(WOOD, (1.0, 1.9, 0.5), (0.05, 0, 0.0), bevel=0.05)
        with f.frame(move(-0.5, 0, 0), FACE):
            arch = [(-1.24, -0.32), (-1.24, 0.2), *[(-1.12 * math.cos(t), 0.26 + 0.78 * math.sin(t)) for t in np.linspace(0, math.pi, 15)], (1.24, 0.2), (1.24, -0.32)]
            f.plate(WOOD, arch, 0.3)
            f.tube("brass", [(-0.97 * math.cos(t), 0.27 + 0.62 * math.sin(t), 0.15) for t in np.linspace(0, math.pi, 20)], 0.045, 8, up=(0, 0, 1))
            with f.frame(move(-0.66, 0.2, 0.16)):
                f.write_line("brass", "NO.9", 0.46, 0.2, 0.05)
        for y in (-0.7, 0.7):
            f.rod("brass", (0.1, y, 0.2), (0.1, y, 0.75), 0.08)
            f.ball("brass", (0.1, y, 0.8), 0.13, 12)
    f.rod("steel", (-1.2, -1.2, 4.24), (-1.2, 1.2, 4.24), 0.12)
    with f.frame(about((-1.2, 0, 4.24), "y", p["flap"]), about((-1.2, 0.9, 4.24), "x", p["askew"]), move(-1.5, 0, 3.8), turn("y", 20)):
        with f.frame(FACE):
            f.plate("plate", [(-1.08, 0.44), (-1.1, -0.1), (-0.8, -0.5), (-0.3, -0.52), (0, -0.3), (0.3, -0.52), (0.8, -0.5), (1.1, -0.1), (1.08, 0.44)], 0.14)
            for s in (-1, 1):
                with f.frame(move(s * 0.52, -0.04, 0.07)):
                    f.lathe("brass", [(0.38, -0.02), (0.47, 0.0), (0.47, 0.09), (0.4, 0.13), (0.38, 0.06)], 32)
                    f.lathe("figure", [(0.02, 0.05), (0.4, 0.05)], 28)
                    f.lathe("ink", [(0.02, 0.1), (0.17, 0.09), (0.19, 0.05)], 20)
                    with f.frame(move(-0.06, 0.07, 0.11)):
                        f.lathe("figure", [(0.01, 0.0), (0.05, 0.0)], 10)
                    open_ = min(max(p["eyes"], 0.0), 1.0)
                    low = -0.36 + 0.5 * open_
                    with f.frame(turn("z", s * 17), move(0, (0.47 + low) / 2, 0.15)):
                        f.block("lid", (0.98, 0.47 - low, 0.09), bevel=0.03)


def calico(f, p, body):
    """Plain white cloth by the mile, with a red edge and the stamp of the mill."""
    cloth(f, p, body, stamp, [("weld", s * 0.43 - 0.03, s * 0.43 + 0.03) for s in (-1, 1)])


def stamp(f):
    for h in (0.036, -0.036):
        with f.frame(move(0, h, 0), turn("x", 90)):
            f.annulus("press", [(0.27 * math.cos(t), 0.27 * math.sin(t)) for t in np.arange(20) / 20 * TAU], 0.2, 0.02)
            f.block("press", (0.3, 0.09, 0.02))


def pinion(f, p):
    with f.frame(move(0.45, -1.38, 2.7), turn("x", 90)), f.turning("z", 30 - 2 * p["wheel"]):
        f.gear("steel", 0.36, 0.15, teeth=9, spokes=0, tooth=0.26)


def bolts(f, t0, at, floor=-6.1):
    """Nuts and washers that fly off when it breaks."""
    for i in range(7):
        t = min(max(t0 * 1.5 - i * 0.07, 0.0), 1.0)
        a = i * 2.4
        q = v(*at) + v(0.35 * i, -0.5 * math.sin(a), -0.4) + v(math.cos(a) * 1.4 * t, -0.9 * t, 1.9 * t + floor * t * t)
        q[2] = max(q[2], 0.06)
        spin = 1 - t if q[2] > 0.1 else 0.0
        with f.named("loose"), f.frame(move(*q), turn("z", 40 * i), turn("x", 700 * spin), scale(min(max(t * 12, 1e-4), 1.0))):
            n = 6 if i % 2 else 16
            f.annulus("brass" if i % 2 else "steel", [(0.2 * math.cos(k / n * TAU), 0.2 * math.sin(k / n * TAU)) for k in range(n)], 0.09, 0.11)


def shorter(p, k):
    """A longer sting needs less of a step to reach as far."""
    return {**p, "x": p["x"] * (k if p["x"] < 0 else 1)} if p else p


def iron_strike(i):
    return shorter(strike(i), 0.55)


# ---------------------------------------------------------------------------------------------------------------------
# The Dobby Loom
# ---------------------------------------------------------------------------------------------------------------------
def lag(f, wide, i):
    """A bar of the chain that a dobby reads instead of a card: where a peg stands in it a shaft is lifted."""
    f.block("boxwood", (wide * 1.1, 0.13, 0.15), bevel=0.02)
    for j, bit in enumerate(CHAIN[i]):
        if bit == "1":
            f.rod("peg", (wide * (j - 2) * 0.22, -0.05, 0), (wide * (j - 2) * 0.22, -0.46, 0), 0.088, 0.06, segs=10)


def drum(f, p, body, upper):
    """The tail of the Dobby Loom: its chain of pegs, and at the end the drum that the chain runs over, with pegs all round like a morning star."""
    way = tail_way(p, body)[0]
    # The drum is thicker than a shuttle: it is held higher over the head, comes down below the eyes, and the chain keeps clear of them
    k = np.arange(8) / 7
    way[:, 0] += (0.4 * p["coil"] - 0.1 * p["stab"]) * k ** 3
    way[:, 2] += (0.5 * p["coil"] - 0.8 * p["stab"]) * k ** 3
    way[4:7, 0] -= np.array([0.15, 0.4, 0.5]) * p["stab"]
    way[1:5, 0] -= 0.17 * p["coil"] + 0.24 * p["lash"]
    card_chain(f, way, 0.86, 25, p["reel"], (1.0, 0.86), rest=TAILS["rest"], lying=p["dead"] > 0.5, piece=lag, cord="cord")
    d = unit(way[7] - way[6])
    # On the floor it lies on its pegs, not on the end of the chain
    with f.frame(aim(way[7] + d * 0.36 + v(0, 0, 0.5 * p["dead"]), d, (0, 1, 0)), turn("z", p["prick"] * 0.4), turn("y", 90)):
        # Its shaft is z now and lies across the tail
        f.lathe("oak", [(0.02, -0.62), (0.46, -0.62), (0.46, 0.62), (0.02, 0.62)], 8, smooth=False)
        for z in (-0.68, 0.68):
            f.lathe("brass", [(0.02, z - 0.06), (0.4, z - 0.06), (0.4, z + 0.06), (0.02, z + 0.06)], 20)
        f.rod("iron", (0, 0, -0.88), (0, 0, 0.88), 0.09, segs=12)
        for i in range(8):
            for j in range(3):
                a = (i + 0.5) / 8 * TAU
                z = (j - 1) * 0.4 + (0.1 if i % 2 else -0.1)
                n = v(math.cos(a), math.sin(a), 0)
                f.rod("peg", n * 0.38 + v(0, 0, z), n * 0.74 + v(0, 0, z), 0.085, 0.055, segs=10)


JACKS = 5
EAR_OUT = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet's x goes out to the far side, y up
EAR = [(0.0, -0.12), (0.55, -0.24), (1.15, -0.26), (1.7, -0.12), (2.35, 0.2), (1.7, 0.19), (1.15, 0.22), (0.55, 0.2), (0.0, 0.12)]


def sprite_face(f, p):
    """A dobby is also a house sprite, and this one has its ears: the jacks, levers that lift the shafts with a cord at each end."""
    harness(f, p)
    with f.frame(*HAT):
        hat(f)
        for s in (-1, 1):
            f.rod("iron", (-0.62, s * 0.86, 0.02), (0.62, s * 0.86, 0.02), 0.13)
            for i in range(JACKS):
                long = 0.92 - 0.08 * abs(i - 1)
                lift = 1 + p["perk"] * (1 - 0.08 * i) + 5 * p["shed"] * (1 if i % 2 else -1) * s
                m = move((i - 2) * 0.21, s * 0.86, 0.02) @ turn("z", -s * (p["back"] * (0.7 + 0.15 * i) + (i - 1) * 6)) @ turn("x", s * lift)
                with f.frame(m, EAR_OUT if s > 0 else turn("z", 180) @ EAR_OUT):
                    f.plate("oak" if i % 2 else WOOD, [(a * long, b) for a, b in EAR], 0.14)
                if i in (1, 3):
                    # The cord that hangs from it holds a shaft, which is part of the jaw below
                    c = crown(p)
                    tip, low = apply(m, np.array([(0, s * 2.2 * long, 0.1)]))[0], apply(np.linalg.inv(c[0] @ c[1] @ HAT[0] @ HAT[1]), np.array([(-1.5 + 0.25 * i, s * 1.2, 3.3)]))[0]
                    f.tube("cord", curve([tip, (tip + low) / 2 + v(0, s * 0.1, -0.05), low], 10), 0.032, 7)
    f.rod("iron", (-1.2, -1.02, 4.24), (-1.2, 1.02, 4.24), 0.11)
    with f.frame(about((-1.2, 0, 4.24), "y", p["flap"]), about((-1.2, 0.9, 4.24), "x", p["askew"]), move(-1.5, 0, 3.82), turn("y", 20)):
        with f.frame(FACE):
            f.plate("boxwood", [(-0.95, 0.46), (-1.12, 0.1), (-1.0, -0.34), (-0.55, -0.52), (0.55, -0.52), (1.0, -0.34), (1.12, 0.1), (0.95, 0.46)], 0.14)
            for s in (-1, 1):
                with f.frame(move(s * 0.53, 0.0, 0.07)):
                    f.lathe("hole", [(0.02, 0.012), (0.46, 0.012), (0.46, 0.0)], 28)
                    with f.frame(scale(1, min(max(p["eyes"], 0.06), 1.0), 1)):
                        f.lathe("figure", [(0.02, 0.06), (0.3, 0.05), (0.4, 0.0)], 28)
                        with f.frame(move(-0.07, -0.05, 0)):
                            f.lathe("ink", [(0.02, 0.1), (0.17, 0.09), (0.19, 0.04)], 20)
                            with f.frame(move(-0.05, 0.08, 0.1)):
                                f.lathe("figure", [(0.01, 0.01), (0.055, 0.01)], 10)
                    with f.frame(turn("z", s * 14), move(0, 0.44 - 0.1 * (1 - min(max(p["eyes"], 0.0), 1.0)), 0.07)):
                        f.block("oak", (0.84, 0.15, 0.14), bevel=0.03)
        f.rod("oak", (0.0, 0, -0.26), (-0.5, 0, -0.2), 0.12, 0.1, segs=14)
        f.ball("peg", (-0.52, 0, -0.2), 0.14, 14)


def check_cloth(f, p, body):
    """The tongue of the Dobby Loom is what it is good at: a plain blue check."""
    cloth(f, p, body, check, [("weld", u - 0.062, u + 0.062) for u in (-0.375, -0.125, 0.125, 0.375)])


def check(f):
    """The bands across; where they meet the ones along the cloth the blue is twice as dark."""
    for h in (0.044, -0.044):
        for z in (-0.13, 0.13):
            f.block("weld", (1.49, 0.02, 0.13), (0, h, z))
            for u in (-0.375, -0.125, 0.125, 0.375):
                f.block("blue", (0.186, 0.02, 0.13), (u * 1.5, h * 1.25, z))


def pegs(f, t0, at, floor=-6.1):
    """Pegs and a few bars that jump out of the chain."""
    for i in range(7):
        t = min(max(t0 * 1.5 - i * 0.07, 0.0), 1.0)
        a = i * 2.4
        q = v(*at) + v(0.35 * i, -0.5 * math.sin(a), 0) + v(math.cos(a) * 1.4 * t, -0.9 * t, 1.6 * t + floor * t * t)
        q[2] = max(q[2], 0.08)
        spin = 1 - t if q[2] > 0.13 else 0.0
        with f.named("loose"), f.frame(move(*q), turn("z", 50 * i + 200 * t), turn("y", 540 * spin), scale(min(max(t * 12, 1e-4), 1.0))):
            if i % 3 == 0:
                lag(f, 0.8, i % STEP)
            else:
                f.rod("peg", (-0.2, 0, 0), (0.2, 0, 0), 0.085, 0.06, segs=10)


REST |= dict(perk=0.0, back=0.0)


def dobby_idle(i):
    """The round of the Jacquard. The jacks see to it that the ears twitch, and once it pricks them."""
    return {**idle(i), "perk": keys(i, dict(q=[(0, 0), (13, 0), (15, 7), (18, 6), (21, 0), (24, 0)]))["q"]}


def dobby_hit(i):
    if i in (0, 7):
        return hit(i)
    return {**hit(i), **keys(i, dict(perk=[(0, 0), (1, -26), (2, -34), (4, 12), (5, -4), (7, 0)], back=[(0, 0), (1, 12), (3, 20), (7, 0)]))}


def dobby_strike(i):
    """The ears go up while it takes aim and lie back when it hits."""
    if i in (0, 13):
        return strike(i)
    return {**shorter(strike(i), 0.7), **keys(i, dict(perk=[(0, 0), (4, 16), (5, 16), (7, -8), (8, -14), (10, 4), (13, 0)], back=[(0, 0), (4, -6), (5, -4), (7, 34), (9, 28), (13, 0)]))}


def dobby_fall(i):
    return {**fall(i), **keys(i, dict(perk=[(0, 0), (2, 18), (4, 4), (7, -16), (9, -44), (10, -38), (12, -48), (13, -46)], back=[(0, 0), (6, 0), (10, 16)]))}


CLIPS = dict(idle=idle, hit=hit, strike=strike, fall=fall)
CARPET_CLIPS = dict(idle=carpet_idle, hit=carpet_hit, strike=carpet_strike, fall=carpet_fall)
FOES = {
    "loom": dict(make=loom, clips=CLIPS, yaw=38, raised=8, room=(10, 20, 8)),
    "loom_carpet": dict(make=functools.partial(loom, creel, rug_face, carpet, cogs, spill), clips=CARPET_CLIPS, yaw=38, raised=8, room=(47, 14, 21), stuffs={
        "mahogany": stuff((168, 96, 74), (54, 20, 16), 1.0, 0.6),
        "rug": stuff((58, 78, 150), (14, 16, 50), 1.0, 0.4),
        "rugedge": stuff((214, 50, 58), (76, 8, 18), 1.0, 0.3),
        "ruggold": stuff((255, 200, 74), (110, 62, 8), 1.0, 0.15, 0.7),
        "wool1": stuff((255, 238, 200), (92, 60, 34), 1.0, 0.3),
        "wool2": stuff((70, 176, 168), (8, 48, 52), 1.0, 0.35),
        "wool3": stuff((255, 190, 62), (110, 56, 6), 1.0, 0.3),
        "wool4": stuff((220, 58, 62), (76, 8, 18), 1.0, 0.35)}),
    "loom_iron": dict(make=functools.partial(loom, driven_arm, iron_face, calico, pinion, bolts), clips=dict(idle=idle, hit=hit, strike=iron_strike, fall=fall), yaw=38, raised=8, room=(10, 30, 30), stuffs={
        "mahogany": stuff((92, 160, 112), (12, 44, 30), 1.0, 0.5),
        "crimson": stuff((246, 236, 212), (84, 66, 54), 0.9, 0.25),
        "weld": stuff((206, 58, 58), (70, 8, 14), 1.0, 0.2, 0.7),
        "oak": stuff((70, 128, 92), (10, 38, 26), 1.0, 0.5),
        "pulley": stuff((214, 62, 54), (70, 10, 14), 1.0, 0.4),
        "belt": stuff((196, 136, 84), (64, 34, 16), 1.0, 0.35),
        "plate": stuff((74, 138, 100), (10, 38, 26), 1.0, 0.45),
        "lid": stuff((112, 178, 126), (12, 44, 30), 1.0, 0.4)}),
    "loom_dobby": dict(make=functools.partial(loom, drum, sprite_face, check_cloth, cogs, pegs), clips=dict(idle=dobby_idle, hit=dobby_hit, strike=dobby_strike, fall=dobby_fall), yaw=38, raised=8, room=(10, 26, 24), stuffs={
        "mahogany": stuff((244, 218, 170), (92, 62, 30), 1.0, 0.45),
        "oak": stuff((214, 164, 104), (78, 46, 20), 1.0, 0.5),
        "brass": stuff((108, 140, 188), (18, 28, 62), 1.0, 0.45),
        "crimson": stuff((250, 244, 230), (70, 76, 110), 0.8, 0.15),
        "weld": stuff((138, 178, 226), (30, 54, 110), 1.0, 0.12, 0.5),
        "blue": stuff((56, 98, 178), (12, 28, 80), 1.0, 0.12, 0.5),
        "peg": stuff((66, 108, 184), (12, 28, 80), 1.0, 0.35),
        "cord": stuff((176, 140, 100), (60, 40, 24), 1.0, 0.1, 0.7)}),
}
