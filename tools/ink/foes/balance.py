"""The assay balance, awake: a gentleman of the Mint who weighs whoever comes in. The pillar is his body in a coat of blue enamel, the beam is his
shoulders, the pans on their chains are his hands. The pointer hangs down his ivory face for a nose, the scale it swings over is a thin smile, and
the lens for reading it is his eyeglass. His hat is a brass weight. The mahogany box with the weights in its drawer is what he stands on.

He has nothing against the hero. He tips his hat, as one does, the hat drops into the rear pan, and the front pan comes up.

What lies in the pans can be exchanged, and so can the pans: `balance(FRONT, REAR, PAN, **pose)`. `plume` and `pile` are two such loads.
Everything that hangs follows from `swing`, a pendulum on a moving hook, so it is late by itself and comes to rest by itself.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT
from clock import FACE, at, disc
from kit import TAU, Foe, about, aim, curve, move, scale, stuff, turn, v
from still import play

VIEW = dict(yaw=20, raised=9)

TOP = 0.74  # of the box he stands on
TALL = 2.5  # of the pillar, from there to the knife edge that the beam rests on
ARM = 1.92  # from the knife edge to the hook of a pan
HANG, GATHER = 1.62, 0.32  # from the hook down to the rim of the pan, and to where the three chains part
BOWL = 0.84  # radius of a pan
HEAD = 1.2  # from the knife edge up to the middle of the face
EYES = [math.radians(a) for a in (90, 208, 332)]  # where the chains hold the rim

REST = dict(
    box=(0.0, 0.0, 0.0),  # how far it has slid, is lifted, and degrees that it tips toward the hero
    drawer=0.0,
    spine=(15.0, -10.0, -17.0, 12.0),  # of the pillar from the foot to the neck: degrees toward the hero
    beam=5.0,  # degrees that the front end is up
    beam_at=None,  # a frame, when it has come off its edge
    front=(0.0, 0.0),  # pans: degrees outward to the hero, and toward the viewer
    rear=(0.0, 0.0),
    pans=(None, None),  # frames, when they have come off their hooks
    hooks=(None, None),  # and where their hooks are then
    pointer=5.0,
    look=40.0,  # the head turned to the viewer
    nod=-7.0,
    tilt=3.0,
    head=(0.0, 0.0),
    lids=0.5,  # 0 open, 1 shut
    brow=(-7.0, 0.1),  # degrees that they slant, and how much higher the one over the eyeglass is
    glass=(0.0, 0.0, 0.0),  # the eyeglass, off the eye: right, up, out
    hat=None,  # a frame, when it is not on his head
    tip=(0.0, 0.0),  # how high it hops there, and degrees that it slips over the eyes
    plume=None,  # a frame, when it is not in the pan
    spill=None,  # frames of what lay in the rear pan, when it is upset
)


# ---------------------------------------------------------------------------------------------------------------------
# Where everything is
# ---------------------------------------------------------------------------------------------------------------------
def spine(p):
    """The bent pillar: a function that bends what was built upright, and the frame of its upper end."""
    s = np.linspace(0, 1, 61)
    a = np.radians(curve([(q, d) for q, d in zip((0, 1 / 3, 2 / 3, 1), np.array(p["spine"]) / 40)], 61)[:, 1] * 40)
    step = np.stack([-np.sin(a), np.cos(a)], 1) * TALL / 60
    way = np.vstack([[0, 0], np.cumsum((step[1:] + step[:-1]) / 2, 0)])

    def bend(q):
        t = np.clip(q[:, 2] / TALL, 0, 1)
        over = q[:, 2] - t * TALL
        b = np.interp(t, s, a)
        x, z = np.interp(t, s, way[:, 0]), np.interp(t, s, way[:, 1])
        return np.stack([x + q[:, 0] * np.cos(b) - over * np.sin(b), q[:, 1], z + q[:, 0] * np.sin(b) + over * np.cos(b)], 1)

    return bend, move(way[-1, 0], 0, way[-1, 1]) @ turn("y", -math.degrees(a[-1]))


def bones(p):
    """The frames of all that moves, in the room."""
    x, z, tip = p["box"]
    box = move(x, 0, z) @ about((-1.08 if tip > 0 else 1.08, 0, 0), "y", -tip)
    bend, top = spine(p)
    neck = box @ move(0, 0, TOP) @ top
    # The beam stays level whatever the pillar does: that is what a balance is for
    beam = p["beam_at"] if p["beam_at"] is not None else move(*neck[:3, 3]) @ turn("y", p["beam"])
    hooks, pans = [], []
    for s, name, k in ((-1, "front", 0), (1, "rear", 1)):
        h = move(*at(beam, s * ARM, 0, -0.02)) if p["hooks"][k] is None else p["hooks"][k]
        a, b = p[name]
        hang = h @ turn("x", -b) @ turn("y", a)
        hooks.append(hang if p["hooks"][k] is None else h)
        pans.append(hang @ move(0, 0, -HANG) if p["pans"][k] is None else p["pans"][k])
    hx, hz = p["head"]
    head = neck @ move(hx, 0, HEAD + hz) @ about((0, 0, -0.6), "y", -p["nod"]) @ turn("z", p["look"]) @ about((0, 0, -0.6), "x", -p["tilt"])
    hop, slip = p["tip"]
    hat = head @ about((-0.1, 0, 0.86), "y", -slip) @ move(0.2, 0, 0.8 + hop) if p["hat"] is None else p["hat"]
    return dict(box=box, bend=bend, neck=neck, beam=beam, hooks=hooks, pans=pans, head=head, hat=hat)


# ---------------------------------------------------------------------------------------------------------------------
# Weights, and what lies in the pans
# ---------------------------------------------------------------------------------------------------------------------
def weight(f, r, h, mat="brass", flange=0.0):
    """A weight as the Mint has them: a drum with a knob to take it by. With a `flange` it is a hat."""
    foot = [(0.03, 0), (r + flange, 0), (r + flange, 0.07), (r, 0.085)] if flange else [(0.03, 0), (r, 0)]
    f.lathe(mat, [*foot, (r * 0.97, h * 0.86), (r * 0.9, h), (r * 0.3, h), (r * 0.24, h + r * 0.16), (r * 0.24, h + r * 0.3)], 32, crease=30)
    f.ball(mat, (0, 0, h + r * 0.5), (r * 0.42, r * 0.42, r * 0.32), 18)


def hat(f):
    """His hat: the largest weight of the set, with a band and what it weighs."""
    weight(f, 0.42, 0.46, "brass", 0.2)
    f.lathe("cobalt", [(0.38, 0.09), (0.437, 0.09), (0.432, 0.2), (0.38, 0.2)], 32)

    def round_(q):
        a = q[:, 0] / 0.42
        r = 0.42 + q[:, 2]
        return np.stack([-r * np.cos(a), -r * np.sin(a), q[:, 1]], 1)

    with f.shaped(round_):
        with f.frame(move(-0.17, 0.245, 0.0)):
            f.write_line("hole", "200", 0.15, 0.2, 0.03, 0.2)


REPOSE = move(0.36, -0.1, -0.3) @ turn("z", 10) @ turn("y", -34) @ scale(1.12)  # of the feather in its pan


def plume(f, p, pan):
    """A feather, for in the oldest assay of all that was what a heart had to weigh."""
    place = pan @ REPOSE if p["plume"] is None else p["plume"]
    with f.frame(place):
        def bow(q):
            return np.stack([q[:, 0] - 0.2 * q[:, 2] ** 2, q[:, 1], q[:, 2]], 1)

        # Barbs in tufts, which all point the way the feather grows
        left, right = [(-0.02, 0.2)], [(0.02, 0.24)]
        for side, tufts in ((left, ((0.24, 0.46), (0.5, 0.76), (0.79, 1.0), (1.02, 1.32))), (right, ((0.3, 0.6), (0.63, 0.92), (0.95, 1.3)))):
            sign = -1 if side is left else 0.72
            for y0, y1 in tufts:
                wide = [0.19 * math.sin(math.pi * min(max((y - 0.1) / 1.34, 0.0), 1.0)) ** 0.7 for y in (y0, (y0 + y1) / 2, y1)]
                side += [(sign * wide[0] * 0.55, y0), (sign * wide[1], (y0 + y1) / 2), (sign * wide[2] * 1.05, y1 + 0.05), (sign * wide[2] * 0.6, y1)]
        with f.shaped(bow), f.frame(UPRIGHT):
            f.plate("down", right + [(0.0, 1.42)] + left[::-1], 0.035)
            f.plate("quill", [(-0.024, 0), (0.024, 0), (0.008, 1.3), (-0.008, 1.3)], 0.075)


STACK = [move(x, y, -0.38 + 0.2 * abs(x)) for x, y in ((0.24, 0.12), (-0.26, -0.06), (0.1, -0.4))]


def pile(f, p, pan):
    """Three small weights. When the pan is upset each goes its own way, as `spill` says."""
    for k, (r, h) in enumerate(((0.25, 0.46), (0.19, 0.34), (0.14, 0.26))):
        with f.frame(pan @ STACK[k] if p["spill"] is None else p["spill"][k]):
            weight(f, r, h, "brass")


# ---------------------------------------------------------------------------------------------------------------------
# Gold in place of the feather and the small weights
# ---------------------------------------------------------------------------------------------------------------------
PURSES = ((-0.36, -0.06, 0.35, 14), (0.32, -0.14, 0.38, -30), (0.06, 0.42, 0.3, 60))  # x, y, half as wide, and how each is turned


def purse(f, r, mat):
    """A little bag of coin, tied at the neck; it stands on the origin."""
    n = 36
    a = np.arange(n) / n * TAU
    c, s = np.cos(a), np.sin(a)
    pleat = np.sin(8 * a)
    rows = [
        (0.05, 0.0, 0.0),
        (0.7, 0.0, 0.0),
        (0.97, 0.16, 0.0),
        (1.0, 0.42, 0.01),
        (0.86, 0.78, 0.03),
        (0.5, 1.12, 0.06),
        (0.25, 1.32, 0.08),
        (0.36, 1.5, 0.12),
        (0.52, 1.66, 0.14),
        (0.4, 1.6, 0.1),
        (0.08, 1.45, 0.0),
    ]
    pts = np.vstack([np.column_stack([c * k * r * (1 + w * pleat), s * k * r * (1 + w * pleat), np.full(n, z * r)]) for k, z, w in rows])
    tri = [
        t for i in range(len(rows) - 1) for j in range(n) for q, w in ((i * n + j, i * n + (j + 1) % n),) for t in ((q, w, q + n), (w, w + n, q + n))
    ]
    f.add(mat, pts, tri + [(len(pts) - n, len(pts) - n + j, len(pts) - n + j + 1) for j in range(1, n - 1)], True)
    with f.frame(move(0, 0, 1.31 * r)):
        f.ring("ruby", 0.27 * r, 0.085 * r, segs=18, thin=8)


def coin(f, r=0.4):
    """A sovereign, on the sheet of the frame, with a crown on both sides."""
    f.lathe(
        "sovereign",
        [(0.03, -0.04), (r * 0.8, -0.04), (r * 0.84, -0.062), (r, -0.062), (r, 0.062), (r * 0.84, 0.062), (r * 0.8, 0.04), (0.03, 0.04)],
        36,
        crease=30,
    )
    crown = [(-0.5, -0.32), (0.5, -0.32), (0.58, 0.28), (0.26, 0.02), (0.0, 0.42), (-0.26, 0.02), (-0.58, 0.28)]
    for z in (-0.045, 0.045):
        f.plate("mark", [(x * r, y * r) for x, y in crown], 0.02, z)
        f.plate("mark", [(x * r, y * r - 0.12 * r) for x, y in ((-0.5, -0.3), (0.5, -0.3), (0.5, -0.4), (-0.5, -0.4))], 0.02, z)


def purses(f, p, pan):
    """Three bags of coin, and one sovereign of them that does what the feather does: it flies when the pan stops, and it comes down last."""
    with f.frame(pan):
        for k, (x, y, r, deg) in enumerate(PURSES):
            with f.frame(move(x, y, -0.32 + 0.2 * math.hypot(x, y)), turn("z", deg)):
                purse(f, r, "purse" if k != 1 else "purse2")
        # What has run out of them
        for k, (x, y, deg) in enumerate(((-0.1, -0.42, 0), (0.0, -0.56, 40), (-0.5, -0.24, 80), (0.62, 0.1, 20), (-0.28, -0.52, 60))):
            with f.frame(move(x, y, -0.33 + 0.24 * math.hypot(x, y)), turn("z", deg), turn("x", 16)):
                f.lathe("sovereign", [(0.02, -0.025), (0.13, -0.025), (0.13, 0.025), (0.02, 0.025)], 16)
    place = pan @ REPOSE if p["plume"] is None else p["plume"]
    # Turned toward the light, which nothing takes from it
    m = place @ move(0.06, 0, 0.72) @ turn("z", -40) @ UPRIGHT
    with f.passing(m, lit=move(0, 0, 60) @ m):
        coin(f)


def ingots(f, p, pan):
    """Three bars of gold, each with its stamp. Upset, they slide out and stay as flat as they lay."""
    for k, (x, y, z, deg) in enumerate(((0.04, 0.24, -0.29, 6), (-0.02, -0.24, -0.29, -5), (0.02, -0.02, -0.02, 17))):
        if p["spill"] is None:
            here = pan @ move(x, y, z) @ turn("z", deg)
        else:
            m = p["spill"][k]
            # The frames are those of weights, which end on their sides
            tipped = math.degrees(math.acos(max(-1.0, min(1.0, m[2, 2]))))
            here = m @ turn("y", -tipped) @ move(0, 0, -0.14 * tipped / 90) @ turn("z", deg)
        with f.frame(here):
            f.block("sovereign", (1.0, 0.42, 0.27), (0, 0, 0.135), bevel=0.03, taper=(0.84, 0.68))
            f.block("mark", (0.44, 0.17, 0.012), (0, 0, 0.272))
            f.block("sovereign", (0.36, 0.1, 0.012), (0, 0, 0.282))


def bowl(f, p):
    """A pan, its rim at z = 0: beaten copper, gilt inside, with a turned drop below."""
    r = BOWL
    f.lathe("copper", [(0.1, -0.43), (0.34, -0.41), (0.56, -0.33), (0.72, -0.2), (r - 0.02, -0.03)], 40)
    f.lathe("gilt", [(r - 0.045, -0.02), (0.69, -0.18), (0.54, -0.3), (0.32, -0.38), (0.03, -0.39)], 40)
    f.lathe("gilt", [(r - 0.05, -0.035), (r + 0.025, -0.045), (r + 0.045, 0.0), (r + 0.02, 0.035), (r - 0.05, 0.03)], 40)
    f.lathe("gilt", [(0.55, -0.35), (0.59, -0.345), (0.615, -0.3), (0.58, -0.28)], 40)
    f.lathe("gilt", [(0.03, -0.62), (0.06, -0.6), (0.085, -0.55), (0.05, -0.5), (0.12, -0.47), (0.18, -0.42), (0.03, -0.4)], 18)
    for a in EYES:
        with f.frame(move((r + 0.03) * math.cos(a), (r + 0.03) * math.sin(a), 0.05), turn("z", math.degrees(a)), turn("x", 90)):
            f.ring("gilt", 0.055, 0.022, segs=14, thin=6)


# ---------------------------------------------------------------------------------------------------------------------
# Chains
# ---------------------------------------------------------------------------------------------------------------------
LINKS = 13
CHAIN = math.hypot(HANG - GATHER - 0.08, BOWL - 0.02)


def slack(a, b, long, floor=0.09, n=40):
    """The way of a chain of a length between two points: straight if it is taut, else hanging, and lying on the floor where that is in the way."""
    a, b = np.array(a, float), np.array(b, float)
    u = np.linspace(0, 1, n)[:, None]
    line = a + (b - a) * u
    if np.linalg.norm(b - a) >= long * 0.995:
        return line
    lo, hi = 0.0, long * 1.5
    for _ in range(24):
        sag = (lo + hi) / 2
        way = line - v(0, 0, 1) * 4 * sag * u * (1 - u)
        under = np.maximum(floor - way[:, 2:], 0)
        way[:, 2:] = np.maximum(way[:, 2:], floor)
        way[:, 1:2] -= under * 0.35 * np.sin(u * 7)  # what is over lies in a bow
        lo, hi = (sag, hi) if np.linalg.norm(np.diff(way, axis=0), axis=1).sum() < long else (lo, sag)
    return way


def chain(f, a, b):
    way = curve(slack(a, b, CHAIN), 2 * LINKS + 1)
    for i in range(LINKS):
        p, q = way[2 * i], way[2 * i + 2]
        m = aim((p + q) / 2, q - p, up=(0, 1, 0)) @ turn("z", 90 * (i % 2) + 20)
        w, h = 0.05, np.linalg.norm(q - p) / 2 + 0.012
        ring = [(w * math.cos(t), 0, h * math.copysign(abs(math.sin(t)) ** 0.75, math.sin(t))) for t in np.linspace(0, TAU, 13)]
        with f.frame(m):
            f.tube("chain", ring, 0.026, 6, caps=False)


# ---------------------------------------------------------------------------------------------------------------------
# Box, pillar, beam
# ---------------------------------------------------------------------------------------------------------------------
def box(f, p):
    """The case of the balance: levelling screws for feet, and a drawer for the weights."""
    for x in (-0.86, 0.86):
        for y in (-0.5, 0.5):
            with f.frame(move(x, y, 0)):
                f.lathe("gilt", [(0.03, 0), (0.15, 0), (0.17, 0.045), (0.14, 0.08), (0.06, 0.09), (0.06, 0.2), (0.03, 0.2)], 18)
    f.block("mahogany", (2.16, 1.4, 0.1), (0, 0, 0.21), 0.03)
    f.block("mahogany", (1.98, 1.22, 0.36), (0, 0, 0.42), 0.02)
    f.block("gilt", (2.02, 1.26, 0.035), (0, 0, 0.275), 0.0)
    f.block("mahogany", (2.12, 1.36, 0.1), (0, 0, TOP - 0.1), 0.035)
    f.block("mahogany", (1.7, 1.0, 0.07), (0, 0, TOP - 0.03), 0.03)
    out = 0.42 * p["drawer"]
    with f.frame(move(0.1, -0.6 - out, 0.42)):
        f.block("oak", (1.5, 0.08, 0.27), (0, 0, 0), 0.015)
        f.block("hole", (1.3, 0.5, 0.2), (0, 0.29, -0.01))
        for x in (-0.55, 0.55):
            f.ball("gilt", (x, -0.085, 0), 0.055, 14)
        f.block("ivory", (0.42, 0.03, 0.17), (0, -0.045, 0), 0.01)
        for z in (0.035, -0.03):
            f.block("hole", (0.28, 0.02, 0.02), (0, -0.06, z))


def coat(f):
    """The pillar, upright: a long coat of blue enamel with gilt seams, open over an ivory waistcoat."""
    skirt = [(0.6, 0.12), (0.585, 0.2), (0.52, 0.4), (0.44, 0.62), (0.36, 0.86), (0.3, 1.06), (0.27, 1.2)]
    chest = [(0.27, 1.2), (0.3, 1.34), (0.36, 1.52), (0.42, 1.72), (0.43, 1.86), (0.4, 2.0), (0.32, 2.13), (0.22, 2.21)]
    f.lathe("gilt", [(0.3, 0), (0.7, 0), (0.71, 0.06), (0.65, 0.1), (0.63, 0.15), (0.3, 0.15)], 36, crease=30)
    f.lathe("cobalt", skirt, 36)
    f.lathe("cobalt", chest, 36)
    front = 180 + 32  # where he has his buttons, between the hero and the viewer
    f.lathe("ivory", [(r + 0.018, z) for r, z in chest[1:-1]], 14, arc=(front - 38, front + 38))
    for s in (-1, 1):
        a = math.radians(front + s * 40)
        f.tube("gilt", [((r + 0.02) * math.cos(a), (r + 0.02) * math.sin(a), z) for r, z in chest], 0.03, 8)
        a = math.radians(front + s * 9)
        f.tube("gilt", [((r + 0.01) * math.cos(a), (r + 0.01) * math.sin(a), z) for r, z in skirt], 0.028, 8)
    for k in range(9):
        a = math.radians(front + 9 + 34.2 * (k + 1))
        f.tube("gilt", [((r + 0.004) * math.cos(a), (r + 0.004) * math.sin(a), z) for r, z in skirt], 0.02, 6)
    a = math.radians(front)
    for z in (1.42, 1.6, 1.78, 1.95):
        r = float(np.interp(z, [q[1] for q in chest], [q[0] for q in chest])) + 0.03
        f.rivets("gilt", [(r * math.cos(a), r * math.sin(a), z)], 0.05, (math.cos(a), math.sin(a), 0))
    f.lathe("gilt", [(0.24, 1.14), (0.315, 1.15), (0.33, 1.2), (0.315, 1.25), (0.24, 1.26)], 30)
    f.lathe("gilt", [(0.2, 2.18), (0.27, 2.2), (0.27, 2.26), (0.18, 2.3)], 26)


def shoulders(f):
    """The beam: two gilt cheeks with panels of enamel, the neck between them, and at each end a nut to poise it with."""
    top = [(0, 0.4), (0.3, 0.385), (0.75, 0.3), (1.25, 0.17), (1.65, 0.09), (ARM + 0.06, 0.075)]
    low = [(ARM + 0.06, -0.075), (1.5, -0.075), (0.9, -0.12), (0.4, -0.18), (0, -0.2)]
    half = curve(top, 16)[:, :2].tolist() + curve(low, 14)[:, :2].tolist()
    outline = half[1:-1] + [(0, -0.2)] + [(-x, y) for x, y in half[::-1][1:-1]] + [(0, 0.4)]
    for y in (0.24, -0.24):
        with f.frame(move(0, y, 0), UPRIGHT):
            f.plate("gilt", outline, 0.1)
            for s in (-1, 1):
                for a, b, c in (((0.42, 0.27), (0.42, -0.08), (0.8, -0.03)), ((0.52, 0.27), (0.86, 0.19), (0.86, 0.0)),
                                ((0.95, 0.17), (0.95, -0.03), (1.3, -0.01)), ((1.05, 0.155), (1.34, 0.08), (1.34, 0.03))):
                    f.plate("cobalt", [(s * q[0], q[1]) for q in (a, b, c)], 0.03, 0.05 if y < 0 else -0.05)
    for s in (-1, 1):
        f.rod("steel", (s * ARM, -0.33, 0), (s * ARM, 0.33, 0), 0.055, segs=12)
        f.block("gilt", (0.1, 0.44, 0.13), (s * (ARM + 0.05), 0, 0), 0.02)
        f.rod("steel", (s * (ARM + 0.05), 0, 0), (s * (ARM + 0.36), 0, 0), 0.035, segs=8)
        with f.frame(move(s * (ARM + 0.2), 0, 0), turn("y", 90)):
            f.lathe("gilt", [(0.03, -0.06), (0.13, -0.06), (0.155, -0.03), (0.155, 0.03), (0.13, 0.06), (0.03, 0.06)], 16)
    # The knife edge goes through both cheeks; its agate is the jewel at his throat
    f.rod("steel", (0, -0.4, 0), (0, 0.4, 0), 0.07, segs=12)
    with f.frame(move(0, -0.29, 0.03), UPRIGHT):
        f.lathe("gilt", [(0.03, 0), (0.21, 0), (0.22, 0.04), (0.17, 0.08), (0.03, 0.08)], 26)
        f.ball("ruby", (0, 0, 0.07), (0.125, 0.125, 0.09), 18)


def stirrup(f):
    """What a pan hangs from: a steel loop over the edge at the end of the beam, and a cap in which the chains meet."""
    with f.frame(move(0, 0, -0.03), turn("z", 90), UPRIGHT):
        f.tube("steel", curve([(0, -0.24, 0), (0.17, -0.12, 0), (0.15, 0.03, 0), (0, 0.1, 0), (-0.15, 0.03, 0), (-0.17, -0.12, 0), (0, -0.24, 0)],
                              24), 0.032,
               8, caps=False)
    f.lathe("gilt", [(0.03, -GATHER - 0.02), (0.13, -GATHER - 0.02), (0.14, -GATHER + 0.03), (0.07, -GATHER + 0.08), (0.04, -0.2)], 18)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
PIVOT, SWEEP = 0.42, 0.9  # how high on the face the pointer turns, and where its scale is
MASK = [(1.1 * math.sin(a), PIVOT - 1.1 * math.cos(a)) for a in np.radians(np.linspace(-35, 35, 13))]
MASK += [(0.66, -0.3), (0.645, 0.0)] + [(0.635 * math.cos(a), 0.3 + 0.635 * math.sin(a)) for a in np.radians(np.linspace(0, 180, 19))]
MASK += [(-0.645, 0.0), (-0.66, -0.3)]


def face(f, p):
    """The dial, on the sheet of the face: ivory in a gilt frame."""
    f.plate("cobalt", [(x * 0.95, y * 0.95 + 0.01) for x, y in MASK], 0.46, -0.24)
    f.tube("gilt", [(x, y, -0.46) for x, y in MASK + MASK[:1]], 0.045, 10, caps=False)
    f.tube("gilt", [(x, y, 0.0) for x, y in MASK + MASK[:1]], 0.07, 12, caps=False)
    f.plate("ivory", [(x * 0.96, y * 0.96 + 0.01) for x, y in MASK], 0.06, 0.0)
    # The scale. It turns up at both ends by itself
    arc = lambda r, lim, n: [(r * math.sin(a), PIVOT - r * math.cos(a), 0.04) for a in np.radians(np.linspace(-lim, lim, n))]
    f.ribbon("hole", arc(SWEEP, 29, 25), 0.03, 0.035, side=(0, 0, 1))
    for k in range(-6, 7):
        a = math.radians(4.5 * k)
        long = 0.09 if k % 3 == 0 else 0.045
        with f.frame(move(SWEEP * math.sin(a), PIVOT - SWEEP * math.cos(a), 0.045), turn("z", math.degrees(a))):
            f.block("hole", (0.022, long, 0.02), (0, -long / 2, 0))
    for s in (-1, 1):  # the stops of the pointer: dimples
        a = math.radians(32.5) * s
        f.ball("gilt", (0.86 * math.sin(a), PIVOT - 0.86 * math.cos(a), 0.05), 0.045, 14)
    for s in (-1, 1):
        with f.frame(move(s * 0.31, 0.27, 0.035)):
            f.lathe("gilt", [(0.18, 0), (0.225, 0.0), (0.22, 0.04), (0.18, 0.045)], 28)
            f.lathe("plume", [(0.185, 0.02), (0.02, 0.02)], 28)
            f.lathe("iris", [(0.115, 0.03), (0.02, 0.03)], 20)
            f.lathe("hole", [(0.06, 0.04), (0.01, 0.04)], 16)
            f.ball("plume", (0.03, 0.035, 0.045), 0.024, 8)
            h = 1 - 2 * min(max(p["lids"], 0.02), 0.98)
            a = math.degrees(math.asin(h))
            with f.frame(move(0, 0, 0.075), turn("z", -s * 6)):
                f.plate("lid", disc(0.2, 19, a, 180 - a), 0.035)
            slant, lift = p["brow"]
            with f.frame(move(s * 0.02, 0.29 + (lift if s > 0 else 0.0), 0.06), turn("z", -s * slant)):
                f.plate("hole", [(-0.2, -0.03), (0.0, 0.02), (0.2, -0.045), (0.2, 0.0), (0.0, 0.075), (-0.2, 0.025)], 0.05)
    # The pointer
    with f.frame(move(0, PIVOT, 0.11), turn("z", p["pointer"])):
        f.plate("blued", [(-0.055, 0.12), (0.055, 0.12), (0.06, -0.1), (0.1, -0.4), (0.075, -0.5), (0.02, -0.58), (0.0, -0.9), (-0.02, -0.58),
                          (-0.075, -0.5), (-0.1, -0.4), (-0.06, -0.1)], 0.07)
        f.lathe("gilt", [(0.02, 0.02), (0.09, 0.02), (0.085, 0.07), (0.05, 0.09), (0.02, 0.09)], 18)


def eyeglass(f, p, head):
    """The lens on its cord."""
    x, y, z = p["glass"]
    m = head @ FACE @ move(0.31 + x, 0.27 + y, 0.12 + z)
    with f.frame(m):
        f.ring("gilt", 0.25, 0.042, segs=32, thin=8)
        f.ball("gilt", (0.27, -0.12, 0), 0.05, 10)
    return at(m, 0.29, -0.14, 0)


def cord(f, a, b, long=1.6):
    f.tube("ruby", curve(slack(a, b, long), 22), 0.024, 6)


def balance(front, rear, pan, /, **pose):
    p = {**REST, **pose}
    f = Foe()
    b = bones(p)
    with f.frame(b["box"]):
        box(f, p)
        with f.frame(move(0, 0, TOP)), f.shaped(b["bend"]):
            coat(f)
    with f.frame(b["beam"]):
        shoulders(f)
    with f.frame(b["neck"]):
        f.rod("steel", (0, 0, -0.32), (0, 0, 0.56), 0.13, segs=16)
        # A stiff collar, open where he looks
        with f.frame(turn("z", p["look"] * 0.5)):
            f.lathe("ivory", [(0.18, 0.34), (0.27, 0.42), (0.4, 0.6)], 22, arc=(-140, 140))
            f.lathe("gilt", [(0.1, 0.36), (0.24, 0.38), (0.24, 0.43), (0.1, 0.45)], 22)
    with f.frame(b["head"]), f.turning("z", 0), f.frame(FACE):  # throws no shade on the chest
        face(f, p)
    with f.frame(b["head"]):
        f.rod("gilt", (0.2, 0, 0.88), (0.2, 0, 1.04), 0.07, segs=12)  # what holds the hat, seen only without it
    lens = eyeglass(f, p, b["head"])
    cord(f, lens, at(b["neck"], 0.12, -0.38, -0.5))
    for k, load in enumerate((front, rear)):
        with f.frame(b["hooks"][k]):
            stirrup(f)
        with f.frame(b["pans"][k]):
            pan(f, p)
        for a in EYES:
            chain(f, at(b["hooks"][k], 0.08 * math.cos(a), 0.08 * math.sin(a), -GATHER),
                  at(b["pans"][k], (BOWL + 0.03) * math.cos(a), (BOWL + 0.03) * math.sin(a), 0.1))
        load(f, p, b["pans"][k])
    with f.frame(b["hat"]):
        hat(f)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    """The frame `t` of the way from `a` to `b`."""
    r = a[:3, :3].T @ b[:3, :3]
    w = v(r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1])
    deg = math.degrees(math.atan2(np.linalg.norm(w), np.trace(r) - 1))
    m = np.eye(4)
    m[:3, :3] = a[:3, :3] @ turn(w if np.linalg.norm(w) > 1e-9 else "z", deg * t)[:3, :3]
    m[:3, 3] = a[:3, 3] + (b[:3, 3] - a[:3, 3]) * t
    return m


def swing(way, beat=9.0, damp=0.16, home=0, loops=1, heed=1.0):
    """How a pan hangs, in degrees outward, whose hook goes along `way`, an x and z for every frame. `beat` is how many frames it takes to swing
    there and back, `damp` how fast it dies out, `heed` how much it minds being pulled about. In the last `home` frames it is led back to rest.
    A way that is gone round in `loops` is a clip that repeats: by the last round the pan has forgotten how it began."""
    way, n, fine = np.array(way, float), len(way), 40
    if loops > 1:
        way = np.vstack([way] * loops)
    total = len(way)
    q = np.vstack([way[-1:] if loops > 1 else 2 * way[:1] - way[1:2], way, way[:2] if loops > 1 else np.vstack([2 * way[-1:] - way[-2:-1]] * 2)])
    pull = heed * (q[:-2] - 2 * q[1:-1] + q[2:])[:total + 1]  # what the hook is speeded up by at every frame
    a = w = 0.0
    k, out = (TAU / beat) ** 2, []
    for i in range(total):
        out.append(a)
        for j in range(fine):
            x, z = pull[i] + (pull[min(i + 1, len(pull) - 1)] - pull[i]) * j / fine
            w += (-k * math.sin(a) - 2 * damp * TAU / beat * w + (x * math.cos(a) - z * math.sin(a)) / HANG) / fine
            a += w / fine
    out = np.degrees(out[-n:])
    return out if not home else out * np.array([1 - ease((i - (n - 1 - home)) / home) for i in range(n)])


def hung(poses, **more):
    """Lets both pans of a clip hang as they must, where the pose does not say how."""
    made = [bones({**REST, **p}) for p in poses]
    for k, name in enumerate(("front", "rear")):
        deg = swing([m["hooks"][k][[0, 2], 3] for m in made], **more)
        for p, a in zip(poses, deg):
            p.setdefault(name, (float(a), 0.0))
    return poses


@functools.cache
def idles():
    """A breath, and the beam sways once and comes to rest."""
    out = []
    for i in range(24):
        w = i / 24 * TAU
        s, late = math.sin(w), math.sin(w - 0.9)
        sway = 8.0 * math.sin(TAU * i / 12) * math.exp(-i / 11) * ease(i / 2) * (1 - ease((i - 18) / 6))
        a, b, c, d = REST["spine"]
        out.append(dict(
            beam=REST["beam"] + sway, pointer=REST["pointer"] + 2.4 * sway, spine=(a + 1.6 * s, b + 1.6 * s, c + 0.6 * s, d - 2.5 * s),
            nod=REST["nod"] + 1.4 * (late - math.sin(-0.9)), lids={13: 0.72, 14: 0.98, 15: 0.72}.get(i, REST["lids"]),
        ))
    hung(out, beat=14.0, damp=0.12, loops=6, heed=2.4)  # small as it is, it has to be seen
    for name in ("front", "rear"):  # all clips begin with pans that hang straight down
        first = out[0][name][0]
        for p in out:
            p[name] = (p[name][0] - first, 0.0)
    return out


def idle(i):
    return dict(idles()[i])


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**START, **play(i, START, poses, **fixed)}


def clip(n, make):
    """All frames of a clip, with both pans left for `hung` to say."""
    poses = [make(i) for i in range(n)]
    for p in poses:
        del p["front"], p["rear"]
    return poses


@functools.cache
def hits():
    """The pointer goes from stop to stop, the eyeglass falls out, the hat hops. It is not the pain, it is the disorder."""
    back = dict(box=(-0.12, 0.0, -4.0), spine=(11.0, -17.0, -27.0, -17.0), beam=-13.0, nod=-16.0, tilt=10.0, look=28.0, lids=0.02, brow=(14.0, 0.12),
                glass=(0.1, 0.1, 0.42), tip=(0.42, -14.0), drawer=0.7)
    over = dict(box=(-0.1, 0.0, -1.5), spine=(14.0, -12.0, -20.0, 8.0), beam=16.0, nod=2.0, tilt=-6.0, look=44.0, lids=0.05, brow=(10.0, 0.12),
                glass=(0.16, -0.62, 0.26), tip=(0.26, 6.0), drawer=1.0)
    fore = dict(box=(0.04, 0.0, 1.5), spine=(17.0, -4.0, -8.0, 16.0), beam=0.0, nod=6.0, tilt=4.0, lids=0.6, brow=(-14.0, 0.02),
                glass=(0.06, -0.3, 0.12), tip=(0.0, 5.0), drawer=0.3)
    needle = (5, 31, -31, 27, -20, 15, 0, 5)
    out = clip(8, lambda i: act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, {})], pointer=needle[i]))
    hung(out, beat=8.0, damp=0.12, home=3, heed=0.5)
    for i, b in enumerate((0, 6, 14, 13, 6, 0, -2, 0)):
        for name, s in (("front", 1), ("rear", -1)):
            out[i][name] = (out[i][name][0] * (1.0 if s > 0 else 0.4), float(b if s > 0 else -b * 0.4))
    return out


def hit(i):
    return dict(hits()[i])


def flown(a, b, t, high, turns=0.0, axis="y"):
    """Through the air from the frame `a` to `b`: up by `high` more than straight, and `turns` degrees round on the way."""
    return move(0, 0, high * 4 * t * (1 - t)) @ mix(a, b, t) @ turn(axis, turns * t)


@functools.cache
def strikes():
    """He tips his hat, tosses it into the rear pan, and the front one comes up. Then the pan throws the hat back and he catches it."""
    bow = dict(box=(0.03, 0.0, 0.0), spine=(15.0, 6.0, 14.0, 26.0), beam=2.0, nod=20.0, look=34.0, lids=0.75, brow=(-2.0, 0.06), tip=(0.0, 7.0))
    toss = dict(box=(0.0, 0.0, -2.5), spine=(11.0, -14.0, -26.0, -16.0), beam=-7.0, nod=-24.0, look=34.0, lids=0.35, brow=(-6.0, 0.14),
                tip=(0.06, -10.0))
    wait = dict(box=(-0.02, 0.0, -3.0), spine=(11.0, -13.0, -22.0, -2.0), beam=-13.0, nod=-12.0, look=36.0, lids=0.4, brow=(-10.0, 0.14))
    turnover = dict(box=(0.04, 0.1, 2.0), spine=(8.0, -4.0, -4.0, 6.0), beam=4.0, nod=-2.0, look=36.0, lids=0.4, brow=(-16.0, 0.08))
    blow = dict(box=(0.18, 0.05, 5.0), spine=(13.0, 4.0, 4.0, 9.0), beam=35.0, nod=-3.0, look=38.0, lids=0.45, brow=(-18.0, 0.1))
    past = dict(box=(0.18, 0.0, 4.0), spine=(13.0, 5.0, 5.0, 10.0), beam=41.0, nod=-2.0, look=38.0, lids=0.5, brow=(-16.0, 0.12))
    stay = dict(box=(0.12, 0.0, 3.0), spine=(13.0, 4.0, 2.0, 9.0), beam=37.0, nod=-4.0, look=38.0, lids=0.5, brow=(-12.0, 0.14))
    fling = dict(box=(0.06, 0.0, 0.0), spine=(12.0, -4.0, -8.0, 8.0), beam=10.0, nod=-12.0, look=36.0, lids=0.4, brow=(-4.0, 0.12))
    ready = dict(box=(-0.05, 0.05, -2.0), spine=(12.0, -14.0, -24.0, 2.0), beam=-9.0, nod=-16.0, look=38.0, lids=0.35, brow=(-2.0, 0.14))
    catch = dict(box=(0.0, 0.0, 1.0), spine=(17.0, -4.0, -8.0, 16.0), beam=9.0, nod=4.0, lids=0.8, brow=(-7.0, 0.06), tip=(0.0, 5.0))
    needle = (5, 0, -8, -20, -30, -31, -8, 28, 31, 30, 6, -16, 12, 5)
    out = clip(14, lambda i: act(i, [(0, {}), (2, bow), (3, toss), (5, wait), (6, turnover), (7, blow), (8, past), (9, stay), (10, fling),
                                     (11, ready),
                                     (12, catch), (13, {})], pointer=needle[i]))
    # The front pan is drawn back past his coat and let go; behind, only the pull of the hook moves the pan
    arm = ((0, 0), (-3, 0), (-8, 3), (-18, 12), (-27, 22), (-32, 28), (0, 20), (50, 5), (57, 0), (47, 0), (12, 0), (-20, 8), (-7, 3), (0, 0))
    for p, a in zip(out, arm):
        p["front"] = tuple(map(float, a))
    hung(out, beat=9.0, damp=0.14, home=3, heed=0.4)
    # A pan that would go through the floor stands on it, and its chains are slack
    for p in out:
        b = bones(p)
        m = b["pans"][1].copy()
        if m[2, 3] < 0.62:
            m[:3, :3] = np.eye(3)
            m[:3, 3] = b["hooks"][1][0, 3], 0.0, 0.62
            p["pans"] = (None, m)
    # The hat
    made = [bones(p) for p in out]
    out[4]["hat"] = move(1.5, -0.45, 5.45) @ turn("y", 90)
    out[5]["hat"] = move(2.0, -0.35, 3.1) @ turn("y", 285)
    for i, tip, up in ((6, 9, 0.0), (7, 4, 0.0), (8, -6, 0.16), (9, 3, 0.02), (10, 0, 0.1)):
        out[i]["hat"] = made[i]["pans"][1] @ move(-0.02, 0, 0.06 + up) @ turn("y", tip)
    out[11]["hat"] = move(1.15, -0.35, 5.6) @ turn("y", -75)
    # The feather is too light to stop when the pan does
    away, there = made[8]["pans"][0] @ REPOSE, made[13]["pans"][0] @ REPOSE
    for i, t, x, z, deg in ((9, 0.12, -0.05, 0.75, 16), (10, 0.32, 0.12, 0.95, -20), (11, 0.6, -0.1, 0.72, 16), (12, 0.86, 0.04, 0.26, -8)):
        out[i]["plume"] = move(x, 0, z) @ mix(away, there, t) @ turn("y", deg)
    return out


def strike(i):
    return dict(strikes()[i])


FLOOR = 0.62  # height of the rim of a pan that stands


@functools.cache
def falls():
    """The beam slips off its edge. The front pan drops where it hung, the rear one comes rolling after it and settles in it. He looks on without his
    shoulders, then he bows, deeper than he meant to, and the hat goes into the pans. The feather is the last to come down."""
    jolt = dict(box=(-0.08, 0.0, -3.0), spine=(10.0, -14.0, -22.0, -4.0), beam=14.0, nod=-12.0, lids=0.03, brow=(12.0, 0.1), tip=(0.24, -8.0),
                drawer=0.3,
                glass=(0.05, 0.05, 0.2))
    slip = dict(box=(-0.08, 0.0, -2.0), spine=(8.0, -8.0, -12.0, 10.0), nod=6.0, look=34.0, tilt=8.0, lids=0.03, brow=(14.0, 0.1), tip=(0.05, 4.0),
                drawer=0.6, glass=(0.14, -0.7, 0.2))
    light = dict(box=(0.0, 0.0, 1.0), spine=(12.0, -14.0, -20.0, 0.0), nod=8.0, look=30.0, tilt=-4.0, lids=0.03, brow=(16.0, 0.1), tip=(0.0, 0.0),
                 drawer=0.6, glass=(0.12, -0.62, 0.05))
    watch = {**light, "spine": (12.0, -12.0, -14.0, 14.0), "nod": 14.0, "look": 48.0, "lids": 0.2, "glass": (0.12, -0.64, 0.05)}
    follow = {**watch, "spine": (14.0, -4.0, 0.0, 26.0), "look": 24.0, "nod": 12.0, "lids": 0.4, "brow": (6.0, 0.06), "tip": (0.0, 2.0)}
    deep = {**follow, "box": (0.0, 0.0, 2.0), "spine": (16.0, 25.0, 44.0, 60.0), "look": 46.0, "nod": -6.0, "lids": 0.55, "brow": (4.0, 0.0),
            "glass": (0.12, -0.5, 0.3)}
    held = {**deep, "box": (0.0, 0.0, 0.0), "spine": (16.0, 22.0, 40.0, 54.0), "nod": -8.0, "lids": 0.7}
    low = {**held, "spine": (17.0, 31.0, 56.0, 75.0), "nod": 4.0, "lids": 0.98}
    end = {**low, "spine": (17.0, 29.0, 53.0, 72.0), "nod": 2.0}
    needle = (5, 31, -31, 28, -24, 18, -10, 4, 0, 0, 0, 8, 16, 11, 14, 13)
    out = clip(16, lambda i: act(i, [(0, {}), (1, jolt), (3, slip), (5, light), (7, watch), (9, follow), (11, deep), (12, held), (14, low),
                                     (15, end)],
                                 pointer=needle[i]))
    hung(out, beat=9.0, damp=0.14, heed=0.5)
    made = [bones(p) for p in out]
    # The beam: x, y, z of its middle, degrees that the front end is up, and that it leans back against the box
    n = made[3]["neck"][:3, 3]
    beams = {3: (n[0] - 0.3, 0, n[2] + 0.02, -15, 0), 4: (-0.45, -0.4, 2.66, -30, 6), 5: (-0.72, -0.75, 1.72, -36, 12),
             6: (-0.7, -0.88, 1.05, -23, 16),
             7: (-0.52, -0.92, 0.62, -7, 18), 8: (-0.5, -0.92, 0.72, -12, 18), 9: (-0.48, -0.92, 0.58, -8, 18)}
    last = (-0.48, -0.92, 0.57, -9, 18)
    for i in range(3, 16):
        x, y, z, a, lean = beams.get(i, last)
        out[i]["beam_at"] = move(x, y, z) @ turn("x", -lean) @ turn("y", a)
    # The front pan drops, stands, and is pushed on a little by its chains; its hook lies down beside it
    ends = [at(p["beam_at"], -ARM, 0, -0.02) if p["beam_at"] is not None else None for p in out]
    fronts = {4: (-2.25, 0.05, 1.25, 12), 5: (-2.5, 0.12, FLOOR - 0.02, -14), 6: (-2.66, 0.32, FLOOR + 0.1, 8), 7: (-2.78, 0.24, FLOOR - 0.04, 9)}
    # The rear one lands, tips over on its rim and rolls, its belly to the viewer, or it would cut into the beam: x, y, height of its middle,
    # degrees it is tipped up, degrees rolled
    r = BOWL + 0.08
    rears = {4: (1.35, -0.25, 1.35, 10, 0), 5: (1.4, -0.6, 0.72, -28, 0), 6: (1.15, -1.2, 0.84, -62, 10), 7: (0.4, -1.4, r, -84, 60),
             8: (-0.7, -1.33, r + 0.02, -88, 128),
             9: (-1.75, -0.95, r + 0.1, -84, 194), 10: (-2.6, -0.05, 1.35, -60, 244), 11: (-2.8, 0.22, 1.08, -26, 262),
             12: (-2.78, 0.24, 0.86, 13, 268),
             13: (-2.78, 0.24, 0.84, -10, 270), 14: (-2.78, 0.24, 0.82, 5, 270)}
    for i in range(4, 16):
        x, y, z, a = fronts.get(i, fronts[7])
        front = move(x, y, z) @ turn("y", a)
        x, y, z, a, roll = rears.get(i, (-2.78, 0.24, 0.82, 4, 270))
        # As it lies down in the other one it shares its slant
        nest = ease((i - 10) / 3)
        rear = move(x, y, z) @ turn("y", 9 * nest) @ turn("x", a) @ turn("z", roll)
        out[i]["pans"] = (front, rear)
        t = ease((i - 3) / 4)
        first = move(*(ends[i] * (1 - t) + v(-1.84, -0.66, 0.24) * t)) @ turn("x", 80 * t)
        # The other hook is dragged along behind its pan
        t = ease((i - 3) / 3)
        tail = v(x, y, 0) + v(1.15, -0.1, 0.2) if i < 11 else v(-1.7, -0.3, 0.24)
        start = at(out[3]["beam_at"], ARM, 0, -0.02) - v(0, 0, 0.5 * (i - 3))
        second = move(*(start * (1 - t) + tail * t)) @ turn("y", 80 * t)
        out[i]["hooks"] = (first, second)
    # What was in it is spilled where it landed
    made = [bones(p) for p in out]
    spots = [(2.1, -0.2, 0.25, 90, 30), (1.75, -0.75, 0.19, 90, -40), (1.45, -1.1, 0.14, 90, 100)]
    for i in range(5, 16):
        put = []
        for k, (x, y, z, down, yaw) in enumerate(spots):
            t = min((i - 4) / (3 + k), 1.0)
            on = made[4]["pans"][1] @ STACK[k]
            m = mix(on, move(x, y, z) @ turn("z", yaw) @ turn("y", down), t)
            put.append(move(0, 0, 2 * t * (1 - t) * (1 - 0.2 * k)) @ m)
        out[i]["spill"] = tuple(put)
    # The hat slides off as he bows
    rest = made[15]["pans"][1] @ move(0.0, 0, 0.12)
    away = made[11]["hat"]
    out[12]["hat"] = flown(away, rest, 0.55, 0.12) @ turn("y", -16)
    out[13]["hat"] = made[13]["pans"][1] @ move(0, 0, 0.12) @ turn("y", 12)
    out[14]["hat"] = made[14]["pans"][1] @ move(0, 0, 0.16) @ turn("y", -7)
    out[15]["hat"] = rest @ turn("y", 4)
    # The feather, from side to side as feathers fall, on to the back of his head; and that is what makes him sink
    def wafted(x, y, z, deg):
        return move(x, y, z) @ turn("z", 10) @ turn("y", deg) @ scale(1.12) @ move(0, 0, -0.7)

    drift = {4: (-2.1, 2.7, -56), 5: (-2.35, 3.6, -24), 6: (-2.2, 4.5, 14), 7: (-2.1, 5.05, 36), 8: (-2.55, 5.3, 2), 9: (-2.85, 5.35, -34),
             10: (-2.4, 5.3, -72),
             11: (-1.6, 5.0, -104), 12: (-1.65, 4.45, -78)}
    for i in range(4, 16):
        if i in drift:
            x, z, deg = drift[i]
            out[i]["plume"] = wafted(x, -0.4, z, deg)
        else:
            x, y, z = at(made[i]["head"], 0.56, -0.66, 0.08)
            out[i]["plume"] = wafted(x, y - 0.1, z, {13: -96, 14: -64}.get(i, -74))
    return out


def fall(i):
    return dict(falls()[i])


STUFFS = dict(
    cobalt=stuff((70, 122, 220), (10, 18, 62), 1.0, 0.5),
    ivory=stuff((255, 244, 214), (92, 66, 44), 0.75, 0.22, 0.85),
    blued=stuff((58, 74, 150), (12, 14, 44), 1.0, 0.3),
    lid=stuff((236, 200, 170), (92, 60, 50), 1.0, 0.1, 0.9),
    iris=stuff((46, 120, 200), (10, 20, 60), 1.0, 0.0, 0.7),
    ruby=stuff((220, 44, 60), (80, 6, 20), 1.0, 0.2, 0.8),
    plume=stuff((255, 252, 244), (74, 66, 78), 0.4, 0.12, 0.8),
    down=stuff((255, 253, 246), (74, 66, 78), 0.3, 0.0, 0.9, True),
    quill=stuff((214, 190, 150), (84, 60, 40), 1.0, 0.1, 0.7),
    chain=stuff((255, 214, 104), (92, 52, 10), 1.0, 0.0, 0.7),
)

# The Bullion Office: a coat of bottle green, a face as a sovereign has it, pans of silver and a hat of the same
GOLD = dict(
    STUFFS,
    cobalt=stuff((58, 150, 112), (6, 40, 36), 1.0, 0.5),
    ivory=stuff((255, 212, 108), (104, 58, 10), 1.0, 0.24, 0.9),
    lid=stuff((226, 160, 66), (96, 52, 10), 1.0, 0.1, 0.9),
    iris=stuff((52, 132, 92), (8, 48, 34), 1.0, 0.0, 0.7),
    copper=stuff((196, 206, 224), (34, 38, 62), 0.95, 0.42),
    brass=stuff((222, 228, 240), (42, 44, 68), 0.9, 0.36),
    purse=stuff((255, 240, 212), (92, 64, 48), 0.75, 0.32),
    purse2=stuff((236, 190, 128), (92, 54, 24), 1.0, 0.38),
    sovereign=stuff((255, 206, 70), (112, 62, 4), 1.0, 0.24),
    mark=stuff((226, 150, 38), (110, 58, 6), 1.0, 0.0, 0.6),
)

FOES = {
    "balance": dict(make=functools.partial(balance, plume, pile, bowl), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(94, 58, 38),
                    stuffs=STUFFS, **VIEW),
    "balance_gold": dict(make=functools.partial(balance, purses, ingots, bowl), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(94, 58, 38),
                         stuffs=GOLD, **VIEW),
}
