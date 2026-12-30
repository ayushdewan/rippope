"""The mash tun, awake: a hippo that is nearly all mouth.

The round oak tun is its belly and its lower jaw, and the copper dome that closes it is the head with the upper one, on a hinge at the back. The dome
is beaten to the shape of a hippo: a broad muzzle with two vents for nostrils, a dip, and a brow that carries the eyes. The rakes that stir the
mash go round in the jaw with their pegs up, so its teeth travel. The gear on its hip drives them, and the drain cock is the tail.

Everything of the head is built in the frame of the lid, whose origin is the middle of the rim; `skin` finds a place on the dome from above.
"""

from __future__ import annotations

import math

import numpy as np

from kit import TAU, Foe, about, aim, apply, curve, frames, keys, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play

NONE = 1e-4
VIEW = dict(yaw=38, raised=11)
SHEET = facing(**VIEW)

LOW, RIM = 0.4, 1.68  # of the staves: how high they begin and end
WALL = [(1.68, LOW), (1.86, 0.65), (1.99, 0.95), (2.03, 1.22), (2.01, 1.48), (1.96, RIM)]
R = 2.04  # of the dome
HINGE = v(1.98, 0.0, 0.06)  # in the frame of the lid
STAND = ((-1.22, -1.3), (1.22, -1.28), (-1.22, 1.3), (1.22, 1.28))  # near front, near hind, far front, far hind
DROPS = 18
LEFT, RIGHT, TOP = -3.05, 2.9, 5.5  # how far the sheet goes; steam stays inside, and drops that fly farther are not drawn
DAY = move(0, 0, 60)  # what is in the jaw is lit as if there were no dome over it, or nobody would see it

REST = dict(
    body=(0.0, 0.0),  # how far ahead and up from where it stands
    aside=0.0,  # toward the far side
    pitch=0.0,  # front up
    belly=1.0,  # how far it hangs through
    gape=15.0,
    askew=0.0,  # the lid turned on the rim, and rolled to the near side
    roll=0.0,
    rakes=0.0,  # degrees
    level=0.0,  # of the mash, over what is usual
    swell=0.05,  # how much it stands up in the middle
    simmer=0.0,  # 0..1, round once in a loop
    look=(30.0, 0.0),  # of the eyes, toward the viewer and up
    lids=(0.3, 0.3),  # near, far
    squint=0.0,  # the lower lids
    ears=(0.0, 0.0),
    sniff=0.0,  # how wide the nostrils are over usual
    feet=((0.0, 0.0, 0.0),) * 4,  # from where they stand
    splay=0.0,  # 1: the legs lie flat to the sides
    tail=0.0,
    boil=0.0,  # how far the mash has run over the rim, 0..1
    pool=0.0,
    gush=(0.0, 0.0),  # mash thrown out ahead by the lid: how far, and how much of it is left
    wet=((0.0, 0.0, 1.0, 0.0),) * DROPS,  # drops: where and how large
    bubble=0.0,  # the last one
    puffs=(),  # (which of VENTS, 0..1 of its life, size)
)
# Where steam comes from: how far it goes to the right and up, and its lean
VENTS = dict(near=(-0.3, 0.85, 110), far=(-0.55, 0.7, 130), lip=(-0.75, 0.55, 150), side=(0.45, 0.6, 40), back=(0.55, 0.85, 40), last=(-0.1, 0.9, 90))


# ---------------------------------------------------------------------------------------------------------------------
# The dome
# ---------------------------------------------------------------------------------------------------------------------
BACK = np.array([(-2.1, 0.86), (-1.65, 1.0), (-1.2, 0.95), (-0.75, 0.8), (-0.3, 0.82), (0.2, 1.02), (0.7, 1.14), (1.2, 1.04), (1.7, 0.84), (2.1, 0.7)])
_along = curve(BACK, 120)


def beaten(p):
    """The plain dome, one high, hammered into a head."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    h = np.interp(x, _along[:, 0], _along[:, 1])
    h = h - 0.13 * np.exp(-((y / 0.24) ** 2) - ((x + 1.85) / 0.6) ** 2)  # the cleft between the nostrils
    h = h + 0.1 * np.exp(-(((np.abs(y) - 0.62) / 0.4) ** 2) - ((x + 1.45) / 0.42) ** 2)
    h = h + 0.16 * np.exp(-(((np.abs(y) - 0.74) / 0.36) ** 2) - ((x - 0.42) / 0.42) ** 2)  # the brow
    narrow = 1 - 0.17 * np.exp(-(((x + 0.42) / 0.52) ** 2)) * np.clip(z, 0, 1) ** 0.7
    return np.stack([x, y * narrow, z * h], 1)


def plain(x, y):
    r = min(math.hypot(x, y) / R, 1.0)
    return (1 - r**4) ** 0.25


def skin(x, y):
    """A place on the dome above (x, y), and the way out of it."""
    q = beaten(np.array([(a, b, plain(a, b)) for a, b in ((x, y), (x + 0.02, y), (x, y + 0.02))]))
    n = unit(np.cross(q[1] - q[0], q[2] - q[0]))
    return q[0], n


def bowl(r, high, n=17):
    out = []
    for a in np.linspace(0, math.pi / 2 - 0.02, n):
        c, s = math.cos(a), math.sin(a)
        k = (c**4 + s**4) ** -0.25
        out.append((r * c * k, high * s * k))
    return out


def strap(f, x0, wide):
    """A seam from cheek to cheek, riveted."""
    far = math.sqrt(R * R - x0 * x0)
    pts = [(x0, far * math.sin(t)) for t in np.radians([89.9, 89.4, 88, *np.linspace(86, -86, 41), -88, -89.4, -89.9])]
    f.ribbon("seam", curve([skin(*q)[0] for q in pts], 41), wide, 0.05, side=(1, 0, 0), lift=0.04)
    for x, y in pts[4:-3:3]:
        at, n = skin(x, y)
        f.rivets("brass", [at + n * 0.06], 0.055, n)


def nostril(f, s, wide):
    at, n = skin(-1.52, s * 0.62)
    way = unit(n * 0.8 + v(-0.62, s * 0.12, 0.3))
    k = 0.86 + wide
    with f.frame(aim(at - way * 0.06, way), scale(k, k, 1)):
        f.lathe("seam", [(0.36, -0.12), (0.34, 0.06), (0.27, 0.13)], 26)
        f.lathe("brass", [(0.27, 0.0), (0.29, 0.15), (0.25, 0.21), (0.19, 0.2), (0.17, 0.08)], 26)
        f.lathe("hole", [(0.2, 0.13), (0.03, 0.12)], 22)


def patch(f, mat, r, at, size, n=24):
    """An oval on a ball of `r` that looks along -x: `at` and `size` go across and up."""
    pts = [(at[0], at[1])] + [(at[0] + size[0] * k * math.cos(a), at[1] + size[1] * k * math.sin(a)) for k in (0.5, 1.0) for a in np.arange(n) / n * TAU]
    tri = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
    tri += [t for i in range(n) for a, b in ((1 + i, 1 + (i + 1) % n),) for t in ((a, b, a + n), (b, b + n, a + n))]
    f.add(mat, [(-math.sqrt(max(r * r - y * y - z * z, 0)), y, z) for y, z in pts], tri, True)


def eyeball(f, r, look, lid, squint, lean=0.0, mat="lid"):
    """A ball that looks along -x, `look` degrees to the viewer's side and up. The lid comes over from behind, 1 is shut; `squint` lifts the lower one."""
    k = r / 0.4
    f.ball("white", (0, 0, 0), r, 30)
    with f.frame(turn("z", look[0]), turn("y", look[1])):
        patch(f, "iris", r * 1.02, (0.0, -0.02 * k), (0.265 * k, 0.28 * k))
        patch(f, "pupil", r * 1.045, (0.0, -0.02 * k), (0.175 * k, 0.215 * k))
        patch(f, "glint", r * 1.065, (0.085 * k, 0.1 * k), (0.06 * k, 0.065 * k))
    t = np.radians(np.linspace(-84, 84, 13))
    q = r * 1.11
    with f.frame(turn("z", look[0] * 0.6), turn("x", lean), turn("y", 66 - 88 * min(max(lid, 0.0), 1.0)), turn("x", 90)):
        f.lathe(mat, [(q * math.cos(a), q * math.sin(a)) for a in t], 24, crease=170, arc=(-4, 178))
        f.tube(mat, [(-q * math.cos(a), 0, q * math.sin(a)) for a in t], 0.04 * k, 10)
    q = r * 1.08
    with f.frame(turn("z", look[0] * 0.6), turn("y", -52 + 60 * squint), turn("x", 90)):
        f.lathe(mat, [(q * math.cos(a), q * math.sin(a)) for a in t], 20, crease=170, arc=(182, 300))


def eye(f, p, s):
    """In a copper socket on the brow. The lid is never quite up: he is a sleepy one."""
    at, n = skin(0.42, s * 0.76)
    with f.frame(move(*at)):
        with f.frame(move(0.1, 0, 0), scale(0.56, 0.5, 0.42)):  # does not go through the dome, or it would hang from the roof of his mouth
            f.lathe("dome", [(math.cos(t), math.sin(t)) for t in np.radians(np.linspace(-14, 88, 14))], 28, crease=170)
        with f.frame(move(0, 0, 0.27)):
            eyeball(f, 0.4, (p["look"][0] + s * 5, p["look"][1]), p["lids"][0 if s < 0 else 1], p["squint"], s * 9)


def ear(f, s, flick, gape):
    """A small brass scoop. When the head goes back it stays up."""
    at, n = skin(1.12, s * 1.12)
    way = unit(v(0.05, s * 0.75, 0.75))
    with f.frame(move(*(at - way * 0.05)), turn("y", -0.9 * max(gape - 18, 0)), turn("x", -s * flick), turn("z", s * flick * 0.8), aim((0, 0, 0), way, up=(-1, 0, 0))):
        f.lathe("seam", [(0.17, -0.02), (0.18, 0.06), (0.12, 0.12)], 18)
        f.lathe("brass", [(0.09, 0.05), (0.1, 0.16), (0.21, 0.32), (0.29, 0.52), (0.275, 0.71), (0.19, 0.86), (0.03, 0.92)], 22, crease=170, arc=(70, 290))
        f.lathe("ear", [(0.07, 0.07), (0.075, 0.17), (0.17, 0.34), (0.235, 0.52), (0.22, 0.69), (0.14, 0.81), (0.02, 0.86)], 22, crease=170, arc=(70, 290))


def head(f, p):
    """In the frame of the lid."""
    with f.shaped(beaten):
        f.lathe("dome", bowl(R, 1.0, 25), 96, crease=170)
        f.lathe("roof", bowl(R - 0.12, 0.88), 72, crease=170)
    # The upper lip, thick over the muzzle
    ring = [(R * math.cos(a), R * math.sin(a), 0.03) for a in np.linspace(0, TAU, 73)]
    f.tube("lip", ring, [0.1 + 0.07 * max(-math.cos(a), 0) ** 2 for a in np.linspace(0, TAU, 73)], 14, up=(0, 0, 1), caps=False)
    for a in range(0, 360, 12):
        q = math.radians(a + 6)
        at, n = skin(math.cos(q) * R * 0.992, math.sin(q) * R * 0.992)
        f.rivets("brass", [at], 0.05, n)
    for a in (-46, -16, 16, 46):
        q = math.radians(180 + a)
        at = v(math.cos(q) * (R - 0.2), math.sin(q) * (R - 0.2), 0)
        f.tube("tooth", [at + v(0, 0, 0.3), at + v(0, 0, 0.02), at - v(0, 0, 0.16), at - v(0, 0, 0.23), at - v(0, 0, 0.24)], [0.14, 0.14, 0.125, 0.07, 0.01], 14)
    strap(f, -0.62, 0.17)
    strap(f, 1.32, 0.15)
    for s in (-1, 1):
        nostril(f, s, p["sniff"])
        # Rivets where the whiskers would be
        for x, y in ((-1.82, 0.5), (-1.7, 0.84), (-1.45, 1.12), (-1.9, 0.2)):
            at, n = skin(x, s * y)
            f.rivets("seam", [at], 0.06, n)
        ear(f, s, p["ears"][0 if s < 0 else 1], p["gape"])
        eye(f, p, s)
    # The ring that it is lifted by
    at, n = skin(0.0, 0.0)
    with f.frame(move(*at)):
        f.lathe("brass", [(0.2, -0.05), (0.19, 0.05), (0.08, 0.08), (0.02, 0.08)], 20)
    # The two leaves of the hinge
    for y in (-0.5, 0.5):
        f.beam("iron", (R + 0.06, y, 0.02), (R - 0.12, y, 0.5), 0.26, 0.08, bevel=0.02)


# ---------------------------------------------------------------------------------------------------------------------
# The tun
# ---------------------------------------------------------------------------------------------------------------------
def out(z):
    """How far the staves stand out at a height."""
    return float(np.interp(z, [q for _, q in WALL], [r for r, _ in WALL]))


def hoop(f, z, wide):
    r0, r1 = out(z - wide / 2), out(z + wide / 2)
    f.lathe("hoop", [(r0 - 0.02, z - wide / 2), (r0 + 0.045, z - wide / 2), (r1 + 0.045, z + wide / 2), (r1 - 0.02, z + wide / 2)], 72)
    for a in (-138, -132):
        q = math.radians(a)
        n = v(math.cos(q), math.sin(q), 0)
        f.rivets("brass", [n * (out(z) + 0.045) + v(0, 0, z)], 0.05, n)


def tun(f, p):
    f.lathe("hole", [(r - 0.05, z) for r, z in WALL], 48, crease=170)
    n = 30
    for i in range(n):
        a = i / n * 360
        half = 180 / n - 0.35
        f.lathe("oak" if i * 7 % 5 % 2 else "oak2", [(r, z) for r, z in WALL], 3, crease=170, arc=(a - half, a + half))
    hoop(f, 0.68, 0.14)
    hoop(f, 1.4, 0.14)
    # A round bottom of copper: the belly hangs through between the legs
    f.lathe("lip", [(q, LOW + (z - LOW) * p["belly"]) for q, z in ((0.03, 0.17), (0.6, 0.18), (1.1, 0.23), (1.5, 0.32), (1.72, 0.42), (1.74, 0.48))], 56, crease=170)
    # The lower lip
    around = np.linspace(0, TAU, 73)
    f.tube("lip", [(1.93 * math.cos(a), 1.93 * math.sin(a), RIM) for a in around], [0.1 + 0.06 * max(-math.cos(a), 0) ** 2 for a in around], 14, up=(0, 0, 1),
           caps=False)
    f.lathe("maw", [(1.84, RIM + 0.02), (1.82, 1.2), (1.7, 0.9)], 48)
    drive(f, p["rakes"])
    cock(f, p["tail"])


def drive(f, deg):
    """The wheel on its hip and the pinion that turns with it. A quarter turn of the rakes is three teeth."""
    a = math.radians(-92)
    n = v(math.cos(a), math.sin(a), 0)
    at = n * (out(0.9) + 0.02) + v(0, 0, 1.0)
    with f.frame(aim(at, n)):
        f.lathe("iron", [(0.34, -0.12), (0.34, 0.06), (0.2, 0.1), (0.12, 0.1)], 24)
        with f.frame(move(0, 0, 0.18)), f.turning("z", deg * 60 / 90):
            f.gear("brass", 0.56, 0.12, teeth=18, spokes=6, hub=0.26, rim=0.2, tooth=0.15, spoke=0.17, hubmat="lip")
        with f.frame(turn("z", -52), move(0.7, 0, 0.0)):
            f.lathe("iron", [(0.16, -0.14), (0.16, 0.08), (0.1, 0.1)], 18)
            with f.frame(move(0, 0, 0.18), turn("z", 170)), f.turning("z", -deg * 120 / 90):
                f.gear("hoop", 0.265, 0.13, teeth=9, spokes=0, hub=0.4, tooth=0.3, hubmat="brass")


def cock(f, wag):
    """The tap that the wort is drawn from, for a tail."""
    a = math.radians(-26)
    n, side = v(math.cos(a), math.sin(a), 0), v(-math.sin(a), math.cos(a), 0)
    at = n * out(0.95) + v(0, 0, 0.95)
    with f.frame(move(*at), turn(n, wag)):
        f.rod("brass", -n * 0.05, n * 0.08, 0.2, segs=20)
        f.tube("brass", curve([v(0, 0, 0), n * 0.24 + v(0, 0, 0.04), n * 0.46 + v(0, 0, 0.0), n * 0.56 - v(0, 0, 0.16), n * 0.56 - v(0, 0, 0.3)], 18), [0.1, 0.12, 0.1, 0.095, 0.12], 14)
        f.rod("brass", n * 0.27, n * 0.27 + v(0, 0, 0.3), 0.055, segs=12)
        f.tube("lip", [n * 0.27 + v(0, 0, 0.32) + side * k for k in np.linspace(-0.2, 0.2, 7)], [0.05, 0.07, 0.055, 0.055, 0.055, 0.07, 0.05], 10)


def mash(f, p):
    """The porridge in the jaw, and the rakes that go round in it."""
    top = RIM - 0.1 + p["level"]
    r, a = np.meshgrid(np.concatenate([[0.0004], np.linspace(0.12, 1.86, 18)]), np.linspace(0, TAU, 61), indexing="ij")
    x, y = r * np.cos(a), r * np.sin(a)
    q = p["simmer"] * TAU
    z = top + p["swell"] * (1 - (r / 1.86) ** 2) + 0.03 * np.sin(3 * a + 4 * r - q) * np.sin(r / 1.86 * math.pi)
    k = r.shape[1]
    tri = [t for i in range(r.shape[0] - 1) for j in range(k - 1) for s in (i * k + j,) for t in ((s, s + k, s + 1), (s + 1, s + k, s + k + 1))]
    weld = np.arange(r.size)
    weld[k - 1::k] -= k - 1
    with f.passing(np.eye(4), lit=DAY):
        f.add("mash", np.stack([x, y, z], -1).reshape(-1, 3), tri, True, flow=(r.ravel(), a.ravel() * 0.7, 1e3), weld=weld)
    # Bubbles come up, stand and are gone
    for i, (bx, by, size, off) in enumerate(((-1.25, -0.75, 0.17, 0.0), (-0.75, -1.3, 0.13, 0.45), (-1.45, 0.15, 0.12, 0.7), (0.2, -1.55, 0.12, 0.25))):
        t = (p["simmer"] + off) % 1.0
        s = size * math.sin(min(t / 0.6, 1) * math.pi / 2) if t < 0.72 else 0.0
        m = move(bx, by, top + p["swell"] * 0.4 + 0.04) @ scale(max(s, NONE))
        with f.passing(m, lit=DAY @ m):
            f.ball("froth", (0, 0, 0), (1, 1, 0.85), 16)
    with f.passing(np.eye(4), lit=DAY):
        f.lathe("brass", [(0.3, RIM - 0.4), (0.3, RIM + 0.06), (0.2, RIM + 0.16), (0.1, RIM + 0.2), (0.03, RIM + 0.21)], 20)
    for i in range(4):
        m = turn("z", p["rakes"] + 90 * i + 38)
        with f.passing(m, lit=DAY @ m):
            for deg, pegs in ((0, ((1.6, 0.68, 0.22), (1.0, 0.2, 0.12))), (45, ((1.62, 0.32, 0.16), (1.0, 0.2, 0.12)))):
                with f.frame(turn("z", deg)):
                    f.beam("rake", (0.2, 0, RIM - 0.08), (1.7, 0, RIM - 0.08), 0.13, 0.1)
                    for r0, h, w in pegs:
                        f.tube("tooth", [(r0, 0, RIM - 0.12), (r0, 0, RIM + 0.1), (r0, 0, RIM + h * 0.8), (r0, 0, RIM + h * 0.96), (r0, 0, RIM + h)],
                               [w, w, w * 0.88, w * 0.55, 0.012], 14)


# ---------------------------------------------------------------------------------------------------------------------
# Legs
# ---------------------------------------------------------------------------------------------------------------------
def leg(f, body, spot, foot, splay):
    """A cast stump with brass toes. It gives way outward."""
    sx, sy = math.copysign(1, spot[0]), math.copysign(1, spot[1])
    hip = apply(body, np.array([[spot[0] * 0.86, spot[1] * 0.86, 0.62]]))[0]
    hip[2] = max(hip[2], 0.47)  # when he sits down the stump stays above the floor
    low = v(spot[0] + foot[0] + sx * 0.5 * splay, spot[1] + foot[1] + sy * 0.2 * splay, foot[2] + 0.47 * splay)
    ankle = low + v(0, 0, 0.2)
    f.tube("cast", curve([hip, (hip + ankle) / 2 + v(sx * 0.07, sy * 0.07, 0.02), ankle], 12), [0.46, 0.45, 0.4, 0.4], 24)
    with f.frame(move(*low), turn("x", -sy * 46 * splay), turn("y", sx * 20 * splay)):
        f.lathe("cast", [(0.03, 0.0), (0.42, 0.0), (0.49, 0.04), (0.5, 0.14), (0.43, 0.24), (0.36, 0.28)], 28)
        for a in (-62, -21, 21, 62):
            q = math.radians(180 + a)
            f.ball("claw", (0.42 * math.cos(q), 0.42 * math.sin(q), 0.105), (0.15, 0.15, 0.115), 14)


# ---------------------------------------------------------------------------------------------------------------------
# What boils over
# ---------------------------------------------------------------------------------------------------------------------
# Around the rim, how wide, when it starts and how far down it gets
TONGUES = ((151, 0.2, 0.1, 0.8), (170, 0.3, 0.0, 1.0), (189, 0.2, 0.22, 0.7), (206, 0.34, 0.06, 1.0), (226, 0.22, 0.3, 0.62), (243, 0.32, 0.12, 1.0), (262, 0.2, 0.36, 0.6),
           (281, 0.3, 0.2, 0.92), (301, 0.24, 0.32, 0.7), (322, 0.28, 0.24, 0.9))


def tongue(f, deg, wide, long):
    """Porridge that has gone over the lip and creeps down the staves."""
    a = math.radians(deg)
    n, side = v(math.cos(a), math.sin(a), 0), v(-math.sin(a), math.cos(a), 0)
    way = [n * r + v(0, 0, z) for r, z in ((1.6, RIM + 0.02), (1.86, RIM + 0.15), (2.08, RIM + 0.07), (2.12, RIM - 0.12), *((out(z) + 0.07, z) for z in (1.15, 0.9, 0.65, LOW)))]
    full = curve(way, 60)
    k = max(long, 0.02)
    path = np.stack([np.interp(np.linspace(0, k, 26), np.linspace(0, 1, 60), full[:, i]) for i in range(3)], 1)
    path[-3:] = path[-1] + (path[-3:] - path[-1]) * 0.6
    with f.frame(np.eye(4) if long > 0.03 else scale(NONE)):
        f.tube("mash", path, [wide * 0.4 * q * min(1, 0.4 + long) for q in (0.8, 1, 0.95, 0.85, 0.8, 0.8, 0.85, 1.0, 1.25, 1.1, 0.06)], 16, flat=2.3, up=side)


def pool(f, size):
    """What has got to the floor."""
    def lobes(q):
        a = np.arctan2(q[:, 1], q[:, 0])
        k = 1 + 0.07 * np.sin(3 * a + 0.6) + 0.05 * np.sin(5 * a + 2) + 0.03 * np.sin(8 * a)
        return np.stack([q[:, 0] * k, q[:, 1] * k, q[:, 2]], 1)
    s = size if size > 0.02 else NONE
    with f.frame(move(0.0, 0.06, 0.0), scale(s * 0.97, s * 0.97, min(1.0, s * 1.4) if size > 0.02 else NONE)), f.shaped(lobes):
        f.lathe("mash", [(2.42, 0.0), (2.5, 0.03), (2.46, 0.09), (2.3, 0.13), (1.6, 0.14)], 80, crease=170)


def spray(f, far, left):
    """The lid claps down and the mash squirts out at the corners of the mouth, as jets that bend over, come off and get thin. Drawn along the sheet."""
    on = far > 0.02 and left > 0.02
    for deg, jets in ((150, ((94, 0.95), (113, 0.8), (136, 0.38))), (325, ((88, 0.85), (62, 1.15), (38, 1.2), (12, 0.95)))):
        a = math.radians(deg)
        m = move(1.98 * math.cos(a), 1.98 * math.sin(a), RIM + 0.14) @ SHEET @ move(0, 0, 0.45) @ scale(1 if on else NONE)
        for way, long in jets:
            b = math.radians(way)
            n = v(math.cos(b), math.sin(b), 0)
            q = np.linspace((1 - left) * 0.75, 1, 14)[:, None] * long * far
            path = n * q - v(0, 0.55, 0) * q * q * abs(n[0]) - n * 0.12 * left
            with f.passing(m, lit=DAY @ m):
                f.tube("mash", path, [0.21 * left**0.5 * k * (0.6 + 0.4 * long) for k in (0.7, 0.95, 0.82, 0.62, 0.5, 0.52, 0.6, 0.42, 0.05)], 14, flat=0.7, up=(0, 0, 1))


def drops(f, wet):
    for i, (x, y, z, size) in enumerate(wet):
        m = move(x, y, z) @ scale(max(size, NONE))
        with f.passing(m, lit=DAY @ m):
            f.ball("mash", (0, 0, 0), (1.0, 0.95, 0.9 + 0.15 * (i % 3)), 12)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def body_of(p):
    x, z = p["body"]
    return move(x, p["aside"], z) @ about((0.6, 0, LOW), "y", p["pitch"])


def lid_of(p):
    return body_of(p) @ move(0, 0, RIM + 0.17) @ turn("z", p["askew"]) @ about(HINGE, "y", p["gape"]) @ about(HINGE, "x", p["roll"])


def hippo(**pose):
    p = {**REST, **pose}
    f = Foe()
    body, lid = body_of(p), lid_of(p)
    with f.frame(body):
        tun(f, p)
        mash(f, p)
        for deg, wide, start, far in TONGUES:
            tongue(f, deg, wide, min(max((p["boil"] - start) / (1 - start), 0.0), 1.0) * far)
        # What stands on the lip while it runs over
        k = min(p["boil"] * 2.2, 1.0)
        around = np.linspace(0, TAU, 73)
        with f.frame(np.eye(4) if k > 0.02 else scale(NONE)):
            f.tube("mash", [(1.9 * math.cos(a), 1.9 * math.sin(a), RIM + 0.05) for a in around], [0.03 + (0.15 + 0.05 * math.sin(5 * a + 1) + 0.03 * math.sin(9 * a)) * k for a in around], 14,
                   up=(0, 0, 1), caps=False)
        spray(f, *p["gush"])
        for y in (-0.5, 0.5):
            f.block("iron", (0.2, 0.26, 0.5), (1.98, y, RIM - 0.12), bevel=0.03)
        f.rod("brass", (2.08, -0.72, RIM + 0.2), (2.08, 0.72, RIM + 0.2), 0.09, segs=16)
    with f.frame(lid):
        head(f, p)
    for spot, foot in zip(STAND, p["feet"]):
        leg(f, body, spot, foot, p["splay"])
    pool(f, p["pool"])
    drops(f, p["wet"])
    at = lambda m, *q: apply(m, np.array([q], float))[0]
    b = p["bubble"]
    with f.passing(move(*(at(body, -1.62, -1.12, RIM + 0.12 + 0.55 * b))), scale(max(b, NONE))):
        f.ball("bubble", (0, 0, 0), 0.62, 26)
        patch(f, "glint", 0.63, (0.2, 0.3), (0.1, 0.14))
    noses = {k: at(lid, *(skin(-1.52, s * 0.62)[0] + v(-0.1, 0, 0.3))) for k, s in (("near", -1), ("far", 1))}
    places = dict(noses, lip=at(body, -1.9, -0.9, RIM + 0.2), side=at(body, 0.5, -2.05, RIM + 0.2), back=at(body, 1.7, -1.1, RIM + 0.3), last=at(body, -0.6, -1.9, RIM + 0.3))
    now = {k: (t, size) for k, t, size in p["puffs"] if 0 < t < 1}
    for seed, (where, (right, up, lean)) in enumerate(VENTS.items()):
        age, size = now.get(where, (0.0, 0.0))
        far = 1 - (1 - age) ** 1.7
        to = drift(SHEET, places[where], right * far, up * far) + SHEET[:3, 2] * 0.35
        # It gathers at the edge of the sheet instead of being cut
        x, y, w, h = to @ SHEET[:3, 0], to @ SHEET[:3, 1], size * (1.1 + 0.85 * age), size * (1.4 - 0.7 * age)
        wisp(f, SHEET, drift(SHEET, to, min(max(x, LEFT + w), RIGHT - w) - x, min(y, TOP - h) - y), size, age, seed=seed, lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def breath(phase):
    return tuple((where, (phase + off) % 1.0, size) for where, off, size in (("near", 0.12, 0.34), ("far", 0.62, 0.3)))


def idle(i):
    """He chews: the rakes make a quarter turn, the dome rises and falls once. An ear flicks, and there is one slow blink."""
    w = i / 24 * TAU
    k = keys(i, dict(blink=[(6, 0), (8, 1), (9, 1), (12, 0)], late=[(7, 0), (9, 1), (10, 1), (13, 0)],
                     ear=[(14, 0), (15, 34), (16, -10), (17, 28), (19, 0)]))
    lid = REST["lids"][0]
    return dict(rakes=90 * i / 24, gape=REST["gape"] + 3.2 * math.sin(w), body=(0.0, 0.014 * math.sin(w - 0.6)), simmer=i / 24, look=(30 + 7 * math.sin(w - 0.8), 1.5 * math.sin(w)),
                lids=(lid + (1 - lid) * k["blink"], lid + (1 - lid) * k["late"]), ears=(k["ear"], 3 * math.sin(w)), tail=9 * math.sin(2 * w), sniff=0.06 * math.sin(w - 1),
                puffs=breath(i / 24))


START = {**REST, **idle(0)}


def thrown(i, start, at, ways, size=0.1, g=17.0, beat=0.05):
    """Drops of mash that fly from `at` at frame `start`, until they are down or off the sheet."""
    t = (i - start) * beat
    now = []
    for k, way in enumerate(ways):
        q = v(*at) + v(*way) * (t + 0.08) - v(0, 0, 0.5 * g * t * t)
        seen = t > 0 and q[2] > 0.03 and LEFT + 0.2 < q @ SHEET[:3, 0] < RIGHT - 0.05 and q @ SHEET[:3, 1] < TOP - 0.05
        now.append((*q.tolist(), size * (1.15 - 0.17 * (k % 4)) * min(1, 0.5 + t * 8)) if seen else (*at, 0.0))
    return tuple(now)


def off_lip(i, start, ways, size=0.115, beat=0.085, shift=0.0):
    """Drops from the corners of his mouth: where around the lip, and how fast to the right and up on the sheet."""
    out = []
    for k, (deg, right, up) in enumerate(ways):
        a = math.radians(deg)
        at = v(2.0 * math.cos(a) + shift, 2.0 * math.sin(a), RIM + 0.15) + SHEET[:3, 2] * 0.5
        out += thrown(i, start, tuple(at), (tuple(SHEET[:3, 0] * right + v(0, 0, up)),), size * (1.15 - 0.2 * (k % 3)), beat=beat)
    return tuple(out)


def wet(*bursts):
    q = [d for b in bursts for d in b]
    return (*q, *REST["wet"][len(q):])


def puff(where, i, first, last, size):
    return (where, (i - first) / (last - first), size)


def hit(i):
    """The lid claps shut on the blow and jumps up again, and he looks after it with wide eyes."""
    back = dict(body=(0.24, -0.08), pitch=-2.0, gape=1.0, lids=(1.0, 1.0), squint=1.0, ears=(-46.0, -46.0), sniff=0.3, rakes=-16.0, tail=26.0, look=(16.0, 0.0))
    jump = dict(body=(0.1, 0.02), pitch=5.0, gape=30.0, lids=(0.0, 0.0), squint=0.0, ears=(-20.0, 24.0), sniff=0.12, rakes=-4.0, tail=-20.0, look=(22.0, 10.0), swell=0.12)
    over = dict(body=(-0.03, -0.03), pitch=-1.5, gape=9.0, lids=(0.44, 0.4), ears=(-10.0, -8.0), tail=10.0, look=(28.0, 0.0), rakes=2.0)
    ways = ((150, -0.9, 3.6), (160, -0.4, 4.4), (326, 1.3, 3.4), (318, 0.8, 4.4), (324, 1.8, 2.6))
    return play(i, START, [(0, {}), (1, back), (3, jump), (5, over), (7, {})], simmer=i / 7,
                wet=wet(off_lip(i, 1.5, ways, 0.12)) if 0 < i < 7 else REST["wet"],
                puffs=breath(i / 7) + (puff("side", i, 0.2, 7, 0.55), puff("lip", i, 0.4, 7, 0.5), puff("back", i, 0.6, 7, 0.4)))


def all_four(x, y, z=0.0, front=0.0):
    return ((x, y, z + front), (x, y, z), (x, y, z + front), (x, y, z))


def strike(i):
    """A huge yawn with everything in it going round. Then he hops at the hero and the dome comes down."""
    sink = dict(body=(0.14, -0.15), pitch=-3.0, belly=0.7, gape=3.0, lids=(0.72, 0.72), squint=0.3, sniff=-0.12, ears=(-14.0, -14.0), rakes=20.0, tail=14.0, look=(18.0, 0.0),
                feet=all_four(0.0, 0.0))
    yawn = dict(body=(-0.24, 0.0), pitch=7.0, belly=1.0, gape=44.0, lids=(1.0, 1.0), squint=0.6, sniff=0.3, ears=(-34.0, -34.0), rakes=100.0, tail=-20.0, swell=0.16, feet=all_four(0.0, 0.0))
    top = dict(yawn, body=(-0.34, 0.02), pitch=9.0, gape=47.0, rakes=150.0, feet=all_four(0.0, 0.0, 0.0, 0.14))
    leap = dict(body=(-0.42, 0.34), aside=0.12, pitch=6.0, gape=36.0, lids=(0.2, 0.2), sniff=0.2, ears=(-40.0, -40.0), rakes=205.0, tail=-30.0, look=(14.0, 0.0), feet=all_four(-0.42, 0.12, 0.3, 0.1))
    bite = dict(body=(-0.81, -0.1), aside=0.22, pitch=-4.0, belly=0.75, gape=7.0, lids=(0.06, 0.06), sniff=0.25, ears=(-20.0, -20.0), rakes=250.0, tail=30.0, look=(10.0, -4.0), feet=all_four(-0.8, 0.22))
    shut = dict(bite, body=(-0.82, -0.17), pitch=-3.0, belly=0.6, gape=0.0, lids=(0.5, 0.5), squint=0.5, rakes=262.0, ears=(16.0, 16.0), tail=-10.0)
    chew = dict(bite, body=(-0.76, -0.06), pitch=0.0, belly=1.0, gape=6.0, lids=(0.3, 0.3), rakes=290.0, ears=(0.0, 0.0), tail=8.0, look=(20.0, 0.0))
    back = dict(body=(-0.36, 0.14), aside=0.1, pitch=2.0, gape=13.0, lids=(0.34, 0.34), rakes=330.0, ears=(8.0, 8.0), tail=0.0, look=(26.0, 0.0), feet=all_four(-0.38, 0.1, 0.13))
    if i == 13:
        return START  # the rakes have gone round once: the same pose, and the same grain of the paper
    ways = ((150, -0.5, 4.6), (158, -0.1, 5.4), (146, -0.8, 3.4), (326, 2.0, 4.4), (320, 3.0, 3.4), (316, 1.2, 5.4), (328, 3.6, 2.2))
    gush = {7: (0.8, 1.0), 8: (0.8, 0.7), 9: (0.86, 0.32)}.get(i, (0.0, 0.0))
    return play(i, START, [(0, {}), (2, sink), (4, yawn), (5, top), (6, leap), (7, bite), (8, shut), (10, chew), (11, back), (12, dict(rakes=348.0, body=(-0.02, -0.06), belly=0.85)), (13, dict(rakes=360.0))],
                simmer=i / 13, gush=gush, wet=wet(off_lip(i, 6.3, ways, shift=-0.8)) if 0 < i < 13 else REST["wet"],
                puffs=breath(i / 13) + (puff("lip", i, 7, 13, 0.5), puff("side", i, 6.6, 12.6, 0.55), puff("back", i, 3, 9, 0.4)))


def fall(i):
    """He boils over. The mash lifts the lid and creeps down the staves, the legs give way, the lid settles on what is left, the rakes stop. One bubble."""
    jolt = dict(body=(0.06, 0.0), pitch=5.0, gape=29.0, lids=(0.0, 0.0), ears=(-10.0, 30.0), sniff=0.2, rakes=30.0, tail=-24.0, look=(24.0, 8.0))
    hold = dict(body=(0.05, 0.06), pitch=0.0, belly=1.25, gape=1.0, lids=(0.0, 0.0), squint=0.2, ears=(-30.0, -34.0), sniff=0.34, rakes=70.0, tail=24.0, look=(40.0, -6.0), level=0.02)
    rise = dict(body=(0.0, 0.05), pitch=1.0, belly=1.2, gape=21.0, roll=2.0, lids=(0.0, 0.0), ears=(10.0, 20.0), sniff=0.3, rakes=130.0, tail=-20.0, look=(46.0, -10.0), level=0.1, swell=0.62, boil=0.3)
    sway = dict(body=(-0.06, -0.06), pitch=-3.0, belly=0.9, gape=25.0, roll=-3.0, lids=(0.14, 0.1), ears=(-12.0, 0.0), sniff=0.1, rakes=170.0, tail=16.0, look=(34.0, -14.0), level=0.12, swell=0.72, boil=0.62,
                splay=0.35, pool=0.2)
    thud = dict(body=(-0.05, -0.385), pitch=0.0, belly=0.0, gape=16.0, roll=-1.0, lids=(0.7, 0.6), squint=0.3, ears=(-40.0, -40.0), sniff=0.0, rakes=196.0, tail=30.0, look=(28.0, -8.0), level=0.1, swell=0.42,
                boil=0.86, splay=1.0, pool=0.62)
    toss = dict(thud, gape=24.0, roll=3.0, lids=(0.3, 0.25), squint=0.0, ears=(20.0, 10.0), rakes=206.0, tail=-14.0, look=(34.0, 6.0), swell=0.5, boil=0.93, pool=0.8)
    down = dict(thud, gape=8.0, roll=-4.0, askew=-4.0, lids=(0.6, 0.5), squint=0.0, ears=(-24.0, -14.0), rakes=212.0, tail=6.0, look=(36.0, -10.0), swell=0.3, level=0.08, boil=1.0, pool=0.94)
    calm = dict(down, gape=9.5, lids=(0.74, 0.62), ears=(-34.0, -24.0), rakes=213.0, tail=0.0, look=(40.0, -14.0), pool=0.98)
    done = dict(calm, gape=8.0, lids=(1.0, 0.94), squint=0.3, ears=(-52.0, -40.0), pool=1.0)
    one = ((152, -0.8, 3.2), (164, -0.3, 4.0), (324, 0.9, 3.6), (316, 0.5, 4.2), (328, 1.4, 2.6))
    two = ((150, -0.9, 2.6), (166, -0.4, 3.2), (320, 0.8, 3.2), (327, 1.4, 2.2))
    pop = ((-3.6, 0.0, 2.2), (-2.0, -1.6, 4.0), (0.6, -1.4, 4.4), (2.8, -1.2, 2.6), (-0.6, 0.0, 5.0))
    bubble = {10: 0.12, 11: 0.4, 12: 0.72, 13: 0.94, 14: 1.0}.get(i, 0.0)
    # The last picture stays: by then the drops of the overflow are down
    return play(i, START, [(0, {}), (1, jolt), (3, hold), (5, rise), (7, sway), (9, thud), (10, toss), (12, down), (14, calm), (15, done)], simmer=min(i, 10) / 10, bubble=bubble,
                wet=wet(off_lip(i, 3.4, one, 0.13), off_lip(i if i < 15 else 99, 8.5, two, 0.13),
                        thrown(i, 14.1, (-1.67, -1.12, RIM + 0.3), pop, 0.1, beat=0.09)) if i else REST["wet"],
                puffs=tuple(q for q in breath(i / 15) if q[1] > i / 15 or i == 0) + (puff("side", i, 1.6, 8, 0.6), puff("lip", i, 1.8, 8, 0.5), puff("back", i, 2.2, 9, 0.5), puff("last", i, 8.6, 14.8, 0.5)))


FOES = {"mash": dict(make=hippo, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(34, 0, 0), zoom=93, boss=True, **VIEW, stuffs={
    "dome": stuff((242, 140, 84), (98, 34, 16), 1.0, 0.42),
    "seam": stuff((206, 100, 66), (84, 26, 12), 1.0, 0.45),
    "lip": stuff((214, 112, 84), (90, 28, 20), 1.0, 0.42),
    "lid": stuff((224, 120, 82), (90, 30, 14), 1.0, 0.4),
    "roof": stuff((168, 62, 62), (56, 14, 24), 1.0, 0.12),
    "ear": stuff((214, 96, 84), (90, 28, 24), 1.0, 0.4),
    "oak": stuff((240, 204, 150), (84, 54, 28), 1.0, 0.5),
    "oak2": stuff((224, 184, 128), (80, 50, 24), 1.0, 0.5),
    "hoop": stuff((100, 106, 136), (22, 22, 38), 1.0, 0.5),
    "rake": stuff((78, 78, 100), (16, 14, 24), 1.0, 0.5),
    "cast": stuff((150, 144, 172), (36, 30, 52), 1.0, 0.5),
    "claw": stuff((255, 222, 140), (96, 58, 14), 1.0, 0.24),
    "tooth": stuff((255, 244, 214), (92, 66, 40), 0.7, 0.2),
    "mash": stuff((246, 206, 128), (112, 70, 24), 1.0, 0.24),
    "froth": stuff((255, 238, 196), (118, 80, 36), 0.8, 0.12),
    "bubble": stuff((255, 240, 206), (96, 62, 30), 0.55, 0.16, 1.1),
    "white": stuff((255, 250, 234), (64, 48, 48), 0.6, 0.0, 1.0, True),
    "iris": stuff((92, 184, 158), (14, 66, 60), 1.0, 0.0, 0.8, True),
    "pupil": stuff((34, 26, 38), (14, 10, 18), 1.0, 0.0, 0.8),
    "glint": stuff((255, 253, 244), (90, 80, 70), 0.4, 0.0, 0.0),
})}
