"""The Old Lady of the Vault: the tortoise that all the gold of the bank was carried to, until its shell did not close over it any more.

The shell is the dome of the bank now and stands on columns, and the gold presses out between them. The great round door is an old lady: the bolts
come out from under the lace of her bonnet, rolls of silver coin are her curls, and she wears spectacles on the dials. When she falls the door goes,
the columns buckle one after another, and the dome comes down on a hill of gold.

Door, doorway and hinge are those of the tortoise, `LARGE` times as large. `tortoise_boss(**pose)`; what only she has stands in `MORE`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

import tortoise as small
from kit import TAU, Foe, about, apply, aim, curve, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play
from tortoise import DAY, FRONT, NONE, PIN, REST, ROOT, STUFFS, between, coin, dial, door, doorway, hinge, key, leg, plated, scutes, sparks

VIEW = dict(yaw=31, raised=8)
SHEET = facing(**VIEW)
LARGE = 1.5  # her door against that of the others
GATE = move(0.3, 0, 0.02) @ scale(LARGE)  # the frame that it hangs in
MX, LA, LB = 0.62, 1.78, 1.42  # the floor of the bank: its middle and how far it goes along and across
STEP, HEAD = 0.92, 2.28  # what the columns stand on, and what they carry
TOP = 1.86  # how high the dome is
COLUMNS = 12
HIPS = ((-0.7, -1.0), (1.75, -0.95), (-0.7, 1.0), (1.75, 0.95))
STAND = ((-0.95, -1.35), (1.98, -1.25), (-0.95, 1.35), (1.98, 1.25))

MORE = dict(
    dome=(0.0, 0.0, 0.0, 0.0, 0.0),  # how far it is off the columns, along, across and up, and how far tilted: back, and toward the viewer
    buckle=0.0,  # 0 to 1: the columns go over, one after another
    slump=0.0,  # 0 to 1: the gold leaves its place between them
    jet=0.0,  # 0 to 2: coins that fly out in the strike and roll home
    brow=0.0, gape=0.0,
    glasses=(0.0, 0.0),  # how far the spectacles have slid down, and turned
    bow=0.0,  # the ribbon blows
    gleam=0.0,
    lantern=(0.0, 0.0, 0.0, 0.0),  # what stands on the dome: off its place, and tilted
)


# ---------------------------------------------------------------------------------------------------------------------
# The bank
# ---------------------------------------------------------------------------------------------------------------------
def cap(s, t, h=0.0):
    """A place on the dome, in the two numbers that `shell` takes for the tortoise."""
    s, t, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float), np.asarray(h, float))

    def at(s, t):
        k = np.clip(s * 0.985 + 0.02, -0.999, 0.999)
        w = (1 - np.abs(k) ** 2.3) ** (1 / 2.3)
        a = np.radians(90 * t)
        out = 0.1 * np.clip((np.abs(t) - 0.74) / 0.26, 0, 1.05) ** 1.6
        return np.stack([(LA + 0.02) * k * (1 + 0.4 * out), ((LB + 0.02) * w + out) * np.sin(a), TOP * w * np.maximum(np.cos(a), 0) ** 0.9], -1)

    p, e = at(s, t), 1e-3
    n = np.cross(at(s + e, t) - at(s - e, t), at(s, t + e) - at(s, t - e))
    n /= np.maximum(np.linalg.norm(n, axis=-1), 1e-12)[..., None]
    n *= np.sign((n * (p - v(0, 0, 0.1))).sum(-1))[..., None]
    return p + n * h[..., None], n


def oval(k=1.0, n=48, grow=0.0):
    a = np.linspace(0, TAU, n, endpoint=False)
    return [((LA * k + grow) * math.cos(q), (LB * k + grow) * math.sin(q)) for q in a]


def roof(f, p):
    """The beam that lies on the columns, the plates of the tortoise over it, and a lantern."""
    x, y, z, back, near = p["dome"]
    with f.frame(move(MX + x, y, HEAD + z), turn("y", back), turn("x", near)):
        f.plate("stone", oval(), 0.14, 0.07)
        f.plate("gilt", oval(grow=0.035), 0.045, 0.16)
        f.plate("stone", oval(grow=0.09), 0.1, 0.23)
        for i in range(40):  # the teeth under the edge
            a = i / 40 * TAU
            f.block("stone", (0.1, 0.1, 0.07), ((LA + 0.03) * math.cos(a), (LB + 0.03) * math.sin(a), 0.115))
        with f.frame(move(0, 0, 0.28)):
            s, t = np.linspace(-1, 1, 34), np.linspace(-1, 1, 41)
            g, _ = cap(*np.meshgrid(s, t, indexing="ij"), -0.006)
            n, m = len(s), len(t)
            f.add("seam", g.reshape(-1, 3), [q for i in range(n - 1) for j in range(m - 1) for a in (i * m + j,)
                                             for q in ((a, a + 1, a + m), (a + 1, a + m + 1, a + m))], True)
            for outline, kind in scutes():
                plated(f, outline, kind, cap)
            a, b, c, tilt = p["lantern"]
            with f.frame(move(a, b, TOP + 0.02 + c), turn("y", tilt)):
                f.lathe("stone", [(0.05, -0.1), (0.42, -0.1), (0.42, 0.04), (0.36, 0.08), (0.05, 0.09)], 28, crease=30)
                f.lathe("window", [(0.24, 0.06), (0.24, 0.42)], 20)
                for i in range(6):
                    q = i / 6 * TAU + 0.3
                    f.rod("stone", (0.27 * math.cos(q), 0.27 * math.sin(q), 0.06), (0.27 * math.cos(q), 0.27 * math.sin(q), 0.42), 0.045, segs=10)
                f.lathe("gilt", [(0.05, 0.41), (0.36, 0.41), (0.37, 0.47), (0.3, 0.56), (0.14, 0.68), (0.05, 0.74), (0.05, 0.84), (0.03, 0.85)], 26,
                        crease=40)
                f.ball("gilt", (0, 0, 0.92), 0.105, 16)


def column(f, k, p):
    """It stands on the floor of the bank and goes over about its foot, outward, those before the viewer first."""
    a = (k + 0.5) / COLUMNS * TAU + math.pi
    x, y = (LA - 0.2) * math.cos(a), (LB - 0.2) * math.sin(a)
    seen = max(0.0, -(math.sin(a) * 0.9 - math.cos(a) * 0.1))  # 1 for the one in the middle of the near side
    order = (0.05 + 0.42 * ((k * 0.618) % 1)) if seen > 0 else 0.35
    q = min(max((p["buckle"] - order) / 0.45, 0.0), 1.0)
    lean = 96 * q ** 1.7 if seen > 0 else -30 * q  # where nobody sees them they go inward
    tall = HEAD - STEP
    way = math.degrees(a) % 360 - 360
    way = min(max(way, -138.0), -96.0) if seen > 0 else way  # none of them falls out of the picture
    m = move(MX + x, y, STEP) @ turn("z", way) @ about((0.14 if seen > 0 else -0.14, 0, 0), "y", lean)
    with f.passing(m, lit=DAY @ m):  # under the roof it would be night
        f.block("stone", (0.34, 0.34, 0.09), (0, 0, 0.045), bevel=0.012)
        f.lathe("stone", [(0.05, 0.08), (0.16, 0.08), (0.175, 0.12), (0.155, 0.17), (0.135, 0.19), (0.13, 0.5), (0.115, tall - 0.24),
                          (0.05, tall - 0.24)], 20,
                crease=50)
        f.lathe("gilt", [(0.05, tall - 0.25), (0.125, tall - 0.25), (0.135, tall - 0.2), (0.19, tall - 0.09), (0.05, tall - 0.085)], 20, crease=50)
        f.block("stone", (0.36, 0.36, 0.09), (0, 0, tall - 0.045), bevel=0.012)


def floor(f):
    for grow, z in ((0.12, 0.64), (0.03, 0.77), (-0.06, 0.88)):
        with f.passing(move(MX, 0, z), lit=DAY @ move(MX, 0, z)):
            f.plate("stone" if z > 0.7 else "stone2", oval(grow=grow), 0.13 if z < 0.8 else 0.09)


# ---------------------------------------------------------------------------------------------------------------------
# The gold: a drum between the columns that becomes a hill, and what flies out before it
# ---------------------------------------------------------------------------------------------------------------------
DRUM = (v(MX, 0, STEP - 0.05), v(1.5, 1.16, 1.44))  # middle of its foot and sizes
HILL = (v(MX - 0.4, -0.5, 0.0), v(2.3, 1.66, 1.2))
HEAP = (v(-1.95, -0.51, 0.0), v(1.6, 1.0, 0.8))  # what came out at the door
SKIN = np.array([(1.0, 0.0), (1.0, 0.42), (0.985, 0.66), (0.93, 0.8), (0.78, 0.9), (0.5, 0.965),
                 (0.02, 1.0)])  # the outline of the drum, radius and height
SLOPE = np.array([(1.0, 0.0), (0.94, 0.14), (0.84, 0.34), (0.7, 0.56), (0.52, 0.77), (0.28, 0.94),
                  (0.02, 1.0)])  # and that of the hill, point for point
LYING, FLYING = 120, 150


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def skin(q):
    """The gold at a moment: where its foot is, how large it is, and its outline."""
    return DRUM[0] * (1 - q) + HILL[0] * q, DRUM[1] * (1 - q) + HILL[1] * q, SKIN * (1 - q) + SLOPE * q


def on_skin(foot, size, line, w, u):
    """A place on it, `w` around and `u` from the foot to the top, and the way up from it."""
    i = np.linspace(0, 1, len(line))
    at = lambda w, u: foot + size * v(np.interp(u, i, line[:, 0]) * math.cos(w), np.interp(u, i, line[:, 0]) * math.sin(w),
                                      np.interp(u, i, line[:, 1]))
    p = at(w, u)
    up = unit(np.cross(at(w + 0.02, u) - at(w - 0.02, u), at(w, min(u + 0.04, 0.97)) - at(w, max(u - 0.04, 0.0))))
    return p, up


def settled(p, up):
    """A coin near the floor lies flat on it, or it would stick in the ground."""
    up = unit(up + v(0, 0, 9 * max(0.3 - p[2], 0.0)))
    return v(p[0], p[1], max(p[2], 0.16 * math.sqrt(max(1 - up[2] ** 2, 0.0)))), up


def rough(c):
    w = np.arctan2(c[:, 1], c[:, 0])
    return c * np.stack([1 + 0.02 * np.sin(7 * w), 1 + 0.02 * np.sin(6 * w + 1), 1 + 0.03 * np.sin(5 * c[:, 0] + 4 * c[:, 1])], 1)


@functools.lru_cache(maxsize=None)
def ends():
    """Where the coins that fly come down: most on the heap before the door, some along the hill on the near side."""
    rng = np.random.default_rng(11)
    line = SLOPE
    out = []
    i = 0
    while len(out) < FLYING:
        i += 1
        foot, size = HEAP if i % 4 else HILL
        w, u = i * 2.39996 + rng.uniform(-0.2, 0.2), rng.uniform(0, 0.93) ** 0.8
        if math.sin(w) * 0.857 + math.cos(w) * 0.515 > 0.45:
            continue  # behind the hill
        p, up = on_skin(foot, size, line, w, u)
        p, up = settled(p, unit(up + rng.normal(0, 0.15, 3)))
        out.append((p + up * 0.05, up, rng.uniform(0, 1, 5)))
    return sorted(out, key=lambda q: q[0][2] + 0.25 * q[2][0])


def gold(f, p):
    """What lies there."""
    q = p["slump"]
    x, z, _ = p["body"]
    ride = v(x, 0, z) * (1 - q)  # as long as it is in the bank it moves with it
    foot, size, line = skin(q)
    m = move(*(foot + ride)) @ scale(*size)
    with f.passing(m, lit=DAY @ m), f.shaped(rough):
        f.lathe("gold2", [tuple(a) for a in line], 56, crease=170)
    for i in range(LYING):
        # Round the near side, from the door to the back
        w, u = math.radians(-190 + 200 * ((i * 0.618) % 1)), 0.03 + 0.86 * ((i * 0.7549) % 1)
        at, up = on_skin(foot + ride, size, line, w, u)
        at, up = settled(at, unit(up + 0.28 * v(math.sin(i * 2.4), math.sin(i * 1.7), math.cos(i * 3.1))))
        m = aim(at + up * 0.03, up, (0.2, 0.1, 1)) @ turn("z", 57 * i) @ scale(1.22)
        with f.passing(m, lit=DAY @ m):
            coin(f)
    # Before the columns lie some of the larger things
    for i, (w, u, a) in enumerate(((-100, 0.36, 20), (-66, 0.3, -14), (-128, 0.5, 8), (-36, 0.46, 30))):
        at, up = on_skin(foot + ride, size, line, math.radians(w), u)
        m = aim(at + up * 0.03, up, (0, 0, 1)) @ turn("z", 90 + a)
        with f.passing(m, lit=DAY @ m):
            f.block("gold", (0.56, 0.26, 0.2), bevel=0.015, taper=(0.86, 0.7))


def torrent(f, p):
    """What the door lets out."""
    t = p["spill"]
    x, z, _ = p["body"]
    sill = v(-1.35 + x, 0, 1.0 + z)
    q = smooth(0.04, 0.72, t)
    foot, size = HEAP
    m = move(*(v(sill[0], 0, 0) * (1 - q) + foot * q)) @ scale(*(max(d * (0.3 + 0.7 * q), NONE) if q > 0 else NONE for d in size))
    with f.passing(m, lit=DAY @ m), f.shaped(rough):
        f.lathe("gold2", [(a * 0.97, b * 0.94) for a, b in SLOPE], 48, crease=170)
    for i, (end, up, u) in enumerate(ends()):
        start = 0.02 + 0.66 * (i / FLYING) ** 0.9
        q = min(max((t - start) / 0.22, 0.0), 1.0)
        fly, hop = min(q / 0.7, 1.0), max((q - 0.7) / 0.3, 0.0)
        top = sill + v(0.1, (u[0] - 0.5) * 1.7, 0.1 + 1.6 * u[1])
        first = end + (top - end) * v(0.14, 0.14, 0)
        if hop > 0:
            at = first + (end - first) * hop + v(0, 0, (0.08 + 0.16 * u[2]) * 4 * hop * (1 - hop))
        else:
            at = top + (first - top) * v(fly, fly, fly * fly) + v(0, 0, (0.5 + 1.0 * u[3]) * fly * (1 - fly))
        left = (1 - q) ** 1.5
        m = move(*at) @ turn("z", 300 * left * (u[4] - 0.5)) @ aim((0, 0, 0), up, up=(1, 0.2, 0)) @ turn("y", (420 + 300 * u[2]) * left) @ turn("z",
                90 * u[3])
        m = m @ scale(1.22 if t > start else NONE)
        with f.passing(m, lit=DAY @ m):
            coin(f)


def jet(f, p):
    """Coins that go out over the door when it flies open. They come down before her and roll home under her skirts: nothing is given away here."""
    t = p["jet"]
    for i in range(16):
        a, b, c = (i * 0.618) % 1, (i * 0.7549) % 1, (i * 0.5698) % 1
        out, home = min(max((t - 0.36 * a) / 0.64, 0.0), 1.0), min(max((t - 1.0 - 0.1 * b) / 0.86, 0.0), 1.0)
        start, land = v(-1.3, 0.1 + 0.5 * a, 2.9), v(-2.5 - 1.4 * b, -0.34 - 0.68 * c, 0.21)
        if home <= 0:
            at = start + (land - start) * v(out, out, out) + v(0, 0, (13.0 + 3.0 * a) * out * (1 - out))
            m = move(*at) @ turn("z", 50 * i) @ turn("x", 90 * out + 70 * math.sin(i) * (1 - out)) @ turn("z", 700 * out * (1 - 0.2 * a))
        else:
            at = land + (v(-0.4 + 0.5 * a, -0.2, 0.21) - land) * home
            m = move(*at) @ turn("z", 12 * math.sin(i)) @ turn("x", 90) @ turn("z", -560 * home + 50 * i)
        m = m @ scale(1.25 if 0 < out and home < 1 else NONE)
        with f.passing(m, lit=DAY @ m):
            coin(f)


# ---------------------------------------------------------------------------------------------------------------------
# The lady
# ---------------------------------------------------------------------------------------------------------------------
def bonnet(f, p):
    """Pleated lace, widest over the forehead, with a ribbon at its edge that is tied under the chin."""
    n = 30
    for i in range(n):
        a = (i + 0.5) / n * TAU
        high = max(math.sin(a), 0.0) ** 0.7
        r0, r1, w = 0.8, 1.04 + 0.25 * high, math.pi / n * 1.22
        bow = [(r1 * math.cos(a + w * q) * (1 + 0.05 * math.cos(q * math.pi / 2)), r1 * math.sin(a + w * q) * (1 + 0.05 * math.cos(q * math.pi / 2)))
               for q in np.linspace(-1, 1, 7)]
        f.plate(("lace", "lace2")[i % 2], [(r0 * math.cos(a - w), r0 * math.sin(a - w)), *bow, (r0 * math.cos(a + w), r0 * math.sin(a + w))], 0.03,
                0.21 + 0.035 * (i % 2))
        f.rivets("ribbon", [(r1 * 0.965 * math.cos(a), r1 * 0.965 * math.sin(a), 0.235 + 0.035 * (i % 2))], 0.026)
    f.lathe("ribbon", [(0.78, 0.2), (0.78, 0.28), (0.83, 0.3), (0.88, 0.28), (0.88, 0.2)], 56, crease=40)
    # Rolls of silver for curls
    for i, a in enumerate((28, 49, 70, 90, 110, 131, 152)):
        r = 0.13 if i % 2 else 0.115
        with f.frame(move(0.69 * math.cos(math.radians(a)), 0.69 * math.sin(math.radians(a)), 0.15)):
            f.lathe("silver", [(r, 0.0), (r, 0.13), (r * 0.8, 0.15), (r * 0.74, 0.13), (r * 0.44, 0.13), (r * 0.4, 0.16), (0.01, 0.16)], 20,
                    crease=35)
    # The bow
    b = p["bow"]
    with f.frame(move(0.0, -0.94, 0.3)):
        for s in (-1, 1):
            loop = curve([(0, 0, 0), (s * 0.2, 0.13 + 0.02 * b, 0.06), (s * 0.38, 0.09 + 0.04 * b, 0.05), (s * 0.36, -0.07 + 0.03 * b, 0.05),
                          (s * 0.18, -0.07, 0.06),
                          (0, 0, 0)], 26)
            f.ribbon("ribbon", loop, 0.15, 0.025, side=(0, 0, 1))
            tail = curve([(s * 0.02, 0, 0.02), (s * 0.12 - 0.03 * b, -0.14, 0.06), (s * 0.2 - 0.09 * b, -0.3, 0.05)], 12)
            f.ribbon("ribbon", tail, 0.13, 0.025, side=(1, 0.3 * s, 0))
        f.ball("ribbon", (0, 0, 0.07), (0.08, 0.075, 0.07), 14)


def lady(f, p):
    """Two dials behind gold spectacles, the wheel of the lock for a nose, rouge, and lips that have said no for two hundred years."""
    bonnet(f, p)
    for k, s in ((0, 1), (1, -1)):
        with f.frame(move(s * 0.32, 0.17, 0.14), scale(1.02)):
            dial(f, p["dials"][k], p["look"], p["lids"][k], s)
            for a in (28, 50, 72):  # lashes
                q = math.radians(a if s > 0 else 180 - a)
                with f.frame(turn("z", math.degrees(q))):
                    f.plate("mark", [(0.27, -0.022), (0.39, -0.006), (0.39, 0.006), (0.27, 0.022)], 0.03, 0.16)
        with f.frame(move(s * 0.33, 0.5 + 0.05 * p["brow"], 0.2), turn("z", -s * (4 + 16 * p["brow"]))):
            f.tube("silver", curve([(-0.2, -0.05, 0), (0, 0.035, 0.03), (0.2, -0.05, 0)], 14), [0.018, 0.036, 0.018], 10)
        with f.frame(move(s * 0.5, -0.25, 0.13)):
            f.lathe("rouge", [(0.135, 0.0), (0.135, 0.012), (0.02, 0.016)], 26)
    down, tilt = p["glasses"]
    with f.frame(move(0, 0.17 - down, 0.32 + 0.3 * down), turn("z", tilt)):
        for s in (-1, 1):
            with f.frame(move(s * 0.32, 0, 0)):
                f.ring("gilt", 0.31, 0.027, segs=40, thin=10)
        f.tube("gilt", curve([(-0.05, 0.05, 0), (0, 0.09, 0.03), (0.05, 0.05, 0)], 10), 0.025, 8)
        # A chain, so that they are not lost
        way = curve([(0.62, 0.02, 0.0), (0.76, -0.2, 0.02), (0.72, -0.48, 0.0), (0.6, -0.7 + down, -0.06)], 15)
        for q in way:
            f.ball("gilt", q, 0.026, 8)
    with f.frame(move(0, -0.13, 0.15)), f.turning("z", p["wheel"]):
        small.spoked(f, 0.2)
    m, g = 0.07 * p["mouth"], 0.15 * max(p["gape"], 0.0)
    x = np.linspace(-1, 1, 15)
    bend = 0.055 * (0.6 - np.abs(x)) * (np.abs(x) < 1) - 0.03 * np.exp(-(x / 0.22) ** 2)  # the bow of the upper lip
    mid = -0.51 + m * (2 * x * x - 1)
    part = g * np.sqrt(np.maximum(1 - x ** 4, 0.0))
    wide = 0.26 - 0.03 * p["gape"]
    f.plate("pupil", [*zip(x * wide, mid - part - 0.012), *zip(x[::-1] * wide, (mid + part + 0.012)[::-1])], 0.03, 0.155)
    thick = 0.075 * np.sqrt(np.maximum(1 - x * x, 0.02))
    f.plate("lips", [*zip(x * wide, mid + part), *zip(x[::-1] * wide, (mid + part + thick + bend)[::-1])], 0.06, 0.17)
    f.plate("lips", [*zip(x * wide, mid - part - 1.25 * thick), *zip(x[::-1] * wide, (mid - part)[::-1])], 0.06, 0.17)


def cuff(f, hip, foot, tuck):
    """A leg of the tortoise with lace at the ankle."""
    m = move(*foot)
    with f.passing(m, lit=DAY @ m):
        leg(f, hip - foot, v(0, 0, 0), tuck)
    m = m @ scale(1 - 0.3 * tuck) @ move(0, 0, 0.3)
    with f.passing(m, lit=DAY @ m):
        n = 28
        f.plate("lace", [((0.42 if i % 2 else 0.37) * math.cos(i / n * TAU), (0.42 if i % 2 else 0.37) * math.sin(i / n * TAU)) for i in range(n)],
                0.05)
        f.lathe("ribbon", [(0.27, 0.0), (0.33, 0.02), (0.33, 0.08), (0.27, 0.1)], 24)


def tortoise_boss(**pose):
    p = {**REST, **MORE, **pose}
    f = Foe()
    x, z, up = p["body"]
    body = move(x, 0, z) @ about((0.4, 0, 0.7), "y", up)
    with f.frame(body):
        floor(f)
        for k in range(COLUMNS):
            column(f, k, p)
        roof(f, p)
        with f.frame(move(0.4, 0, 0.5)):
            key(f, p["tail"])
        with f.frame(GATE):
            with f.passing(np.eye(4), lit=DAY):
                doorway(f)
            with f.frame(move(*small.WAY) @ FRONT):  # the barrel behind the door, which with the small ones is under the shell
                f.lathe("plate2", [(0.98, -0.82), (0.98, -0.1)], 48)
                f.lathe("steel", [(0.98, -0.6), (1.02, -0.58), (1.02, -0.46), (0.98, -0.44)], 48, crease=30)
            pin = PIN + v(*p["neck"])
            hinge(f, ROOT, PIN + v(*p["neck"]) * (1 - p["loose"]) + v(-0.12, -0.2, -0.12) * p["loose"])
            with f.frame(move(*p["off"]), move(*pin), turn("z", p["open"]), move(0, -PIN[1], 0), about((0, 0, 0), "y", p["nod"]), FRONT,
                         turn("z", -p["tilt"])):
                door(f, lady, p)
                for y in (0.42, -0.42):
                    f.block("steel", (0.3, 0.2, 0.12), (small.DOOR, y, -0.06), bevel=0.02)
    for (a, b), (c, d), off in zip(HIPS, STAND, p["feet"]):
        cuff(f, apply(body, v(a, b, 0.72)[None])[0], v(c, d, 0) + v(*off), p["tuck"])
    gold(f, p)
    torrent(f, p)
    jet(f, p)
    sparks(f, p)
    for a, b, c, q in ((-0.2, -1.35, 1.75, p["gleam"]), (1.5, -1.3, 1.5, (p["gleam"] + 0.5) % 1)):
        size = max(math.sin(math.pi * min(q / 0.42, 1.0)), 0.0) if q < 0.42 else 0.0
        with f.named("sparks"), f.frame(body, move(a, b, c), SHEET), f.passing(turn("z", 40 * q), scale(max(0.46 * size, NONE))):
            f.plate("glow", [((1.0 if k % 2 == 0 else 0.13) * math.cos(k * TAU / 8),
                              (1.0 if k % 2 == 0 else 0.13) * math.sin(k * TAU / 8)) for k in range(8)],
                    0.02, 0.6)
    for k, (a, b, c, age, size) in enumerate(p["dust"]):
        wisp(f, SHEET, (a, b, c), size, age, seed=k + 4)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How she moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """As the tortoise, bolts and all; the dome rises and sinks on the gold as if she sighed, which nobody else can do with a roof."""
    w = i / 24 * TAU
    return {**small.idle(i), "neck": (-0.5 - 0.06 * math.sin(w), -0.1, -0.05), "mouth": -0.8,
            "dome": (0.0, 0.0, 0.035 * (1 - math.cos(w)) / 2, 0.0, 0.0),
            "bow": math.sin(w), "gleam": i / 24}


BEGIN = {**REST, **MORE, **idle(0)}


def clip(base, i, poses, **fixed):
    """A clip of the tortoise as she does it, and what only she has."""
    if i == 0 or i == poses[-1][0] and base is not small.fall:
        return BEGIN
    return {**BEGIN, **base(i), "gleam": i / poses[-1][0] % 1, **play(i, BEGIN, poses), **fixed}


def hit(i):
    """The door slams and the roof jumps, spectacles and all."""
    out = clip(small.hit, i, [(0, {}), (1, dict(dome=(0.0, 0.0, 0.3, -2.0, 1.5), brow=1.0, gape=0.5, glasses=(0.1, 6.0), bow=-1.5)),
                              (2, dict(dome=(0.0, 0.0, 0.12, 1.0, -1.0), brow=1.0, mouth=-1.5, glasses=(0.17, 9.0), bow=1.5)),
                              (3, dict(dome=(0.0, 0.0, 0.0, 0.0, 0.0), brow=0.6, mouth=-1.5, glasses=(0.17, 8.0), bow=0.5)),
                              (4, dict(dome=(0.0, 0.0, 0.07, 0.0, 0.0), brow=0.8, mouth=-1.4, glasses=(0.16, 8.0), bow=0.0)),
                              (5, dict(brow=0.4, glasses=(0.1, 4.0))), (6, dict(brow=-0.3, glasses=(0.02, 0.0))), (7, {})])
    if 1 <= i <= 3:
        out["burst"] = (-2.2, -1.2, 3.1, {1: 1.3, 2: 0.95, 3: 0.35}[i], 120.0)
    return out


def strike(i):
    """She shuts the door, sits back, and lets it fly; the roof lifts, and coins go up and out over it."""
    out = clip(small.strike, i, [
        (0, {}), (1, dict(brow=-0.4)), (3, dict(brow=-1.0, mouth=-1.5, bow=0.6)), (4, dict(brow=-1.1, mouth=-1.6, bow=0.8)),
        (5, dict(brow=-1.0, gape=0.2, dome=(0.0, 0.0, 0.06, 1.0, 0.0), bow=-0.5)),
        (6, dict(brow=-1.0, gape=0.7, dome=(0.0, 0.0, 0.26, 3.0, 0.0), bow=-1.6, glasses=(0.03, -3.0))),
        (7, dict(brow=-1.0, gape=1.0, mouth=0.0, dome=(0.0, 0.0, 0.4, 4.0, 0.0), bow=-2.0, glasses=(0.05, -5.0))),
        (8, dict(brow=-0.8, gape=0.6, mouth=0.4, dome=(0.0, 0.0, 0.2, 2.0, 0.0), bow=1.5, glasses=(0.08, 3.0))),
        (9, dict(brow=-0.5, gape=0.2, mouth=0.6, bow=1.0, glasses=(0.05, 2.0))), (10, dict(brow=-0.2, mouth=0.2, dome=(0.0, 0.0, 0.07, 0.0, 0.0))),
        (11, dict(mouth=-0.4)), (13, {})])
    if i in (0, 13):
        return out
    if i == 12:
        return {k: between(q, BEGIN[k], 0.6) for k, q in out.items()} | {"jet": 0.0, "gleam": 0.0}
    out["jet"] = {6: 0.3, 7: 0.56, 8: 0.82, 9: 1.08, 10: 1.45, 11: 1.8}.get(i, 0.0)
    a, b, c = out["neck"]
    out["neck"] = (a - {6: 0.04, 7: 0.09, 8: 0.09, 9: 0.05}.get(i, 0.0), b, c + {8: 0.07, 9: 0.13, 10: 0.08}.get(i, 0.0))
    if i in (7, 8):
        out["burst"] = (-5.6, -1.5, {7: 3.7, 8: 3.3}[i], {7: 1.1, 8: 0.7}[i], 78.0)
    return out


def fall(i):
    """The lock gives up as with all of them. Then the door goes, the columns go over one by one, and the roof comes down on the gold."""
    if i == 0:
        return BEGIN
    base = small.fall(i)
    more = [(0, {}), (1, dict(dome=(0.0, 0.0, 0.18, 2.0, -2.0), brow=1.0, gape=0.5, glasses=(0.08, 6.0), bow=-1.5)),
            (2, dict(dome=(0.0, 0.0, 0.0, -1.0, 1.0), brow=1.0, gape=0.2, glasses=(0.14, -5.0), bow=1.5, slump=0.02)),
            (3, dict(dome=(0.0, 0.0, 0.15, -2.0, 2.0), brow=1.1, gape=0.5, glasses=(0.18, 7.0), bow=-1.5, slump=0.03)),
            (4, dict(dome=(0.0, 0.0, 0.0, 1.0, 0.0), brow=1.1, gape=0.2, glasses=(0.22, 10.0), bow=1.0, slump=0.05)),
            (5, dict(dome=(0.0, 0.0, 0.05, 0.0, 0.0), brow=1.2, gape=0.0, mouth=-0.6, glasses=(0.24, 11.0), slump=0.07, buckle=0.03)),
            (6, dict(dome=(0.0, 0.0, 0.03, 0.0, 1.0), brow=1.3, gape=0.8, glasses=(0.26, 12.0), slump=0.12, buckle=0.12)),
            (7, dict(dome=(0.0, 0.0, 0.0, 0.0, 2.0), brow=1.4, gape=1.0, glasses=(0.28, 14.0), slump=0.22, buckle=0.32, bow=1.5)),
            (8, dict(dome=(0.0, -0.05, -0.1, -1.0, 5.0), slump=0.42, buckle=0.56, gape=0.9, glasses=(0.3, 15.0))),
            (9, dict(dome=(0.0, -0.14, -0.42, -2.0, 9.0), slump=0.68, buckle=0.8, gape=0.8, glasses=(0.3, 15.0))),
            (10, dict(dome=(0.0, -0.26, -1.0, -3.0, 13.0), slump=0.9, buckle=1.0, gape=0.7, glasses=(0.32, 16.0), lantern=(0.0, 0.0, 0.1, -4.0))),
            (11, dict(dome=(0.02, -0.3, -0.86, -2.0, 9.0), slump=1.0, buckle=1.0, gape=0.4, glasses=(0.36, 17.0), lantern=(-0.05, 0.0, 0.3, -14.0))),
            (12, dict(dome=(0.02, -0.3, -1.02, -3.0, 12.0), slump=1.0, buckle=1.0, gape=0.25, glasses=(0.36, 17.0),
                      lantern=(-0.12, 0.0, 0.02, -24.0))),
            (13, dict(dome=(0.02, -0.3, -0.98, -2.6, 11.0), slump=1.0, buckle=1.0, brow=1.0, gape=0.15, glasses=(0.37, 18.0),
                      lantern=(-0.12, 0.0, 0.04, -17.0))),
            (15, dict(dome=(0.02, -0.3, -1.01, -2.8, 11.5), slump=1.0, buckle=1.0, brow=0.5, gape=0.05, mouth=-1.1, glasses=(0.37, 18.0),
                      lantern=(-0.12, 0.0, 0.02, -20.0)))]
    dust = small.puffs(i, (9.7, 5.2, (1.05, -1.9, 0.6), 0.55), (10.0, 5.0, (-0.1, -2.0, 0.6), 0.55), (9.9, 4.8, (1.45, -1.6, 1.0), 0.45))
    out = clip(small.fall, i, more, spill=play(i, dict(t=0.0), [(0, {}), (5, {}), (6, dict(t=0.1)), (12, dict(t=0.85)), (15, dict(t=1.0))])["t"],
               dust=dust)
    x, z, up = base["body"]
    a, b, c = base["off"]  # her door is so large that a small step takes it off
    return {**out, "body": (x, max(z, -0.3), up), "off": (a * 0.1 + 0.09 * min(b / 1.3, 1.0), b * 0.6, c),
            "burst": (-2.2, -1.2, 3.1, {1: 1.1, 2: 0.7}[i], 110.0) if i in (1, 2) else REST["burst"]}


LADY = {
    **STUFFS,
    "plate": stuff((136, 152, 196), (24, 30, 58), 1.0, 0.36),
    "plate2": stuff((112, 128, 180), (22, 26, 54), 1.0, 0.4),
    "scute": stuff((222, 154, 60), (88, 46, 8), 1.0, 0.36),
    "scute2": stuff((255, 210, 98), (100, 58, 10), 1.0, 0.26),
    "stone": stuff((248, 236, 210), (78, 62, 58), 0.8, 0.3),
    "stone2": stuff((206, 190, 176), (64, 50, 54), 1.0, 0.4),
    "gilt": stuff((255, 206, 78), (104, 56, 6), 1.0, 0.24, 0.8),
    "window": stuff((255, 222, 120), (120, 66, 8), 1.0, 0.0, 0.7, True),
    "panel": stuff((255, 232, 208), (110, 66, 56), 0.75, 0.16),
    "lace": stuff((255, 252, 242), (84, 74, 92), 0.45, 0.12, 0.8),
    "lace2": stuff((226, 220, 236), (74, 64, 88), 0.8, 0.12, 0.8),
    "ribbon": stuff((214, 44, 66), (78, 6, 20), 1.0, 0.26),
    "silver": stuff((214, 220, 232), (48, 50, 72), 0.9, 0.24),
    "rouge": stuff((255, 168, 146), (190, 84, 76), 0.9, 0.0, 0.0),
    "lips": stuff((210, 34, 52), (84, 6, 16), 1.0, 0.1, 0.8),
    "lid": stuff((136, 176, 220), (28, 44, 84), 1.0, 0.24),
    "iris": stuff((86, 156, 216), (12, 48, 96), 1.0, 0.0, 0.8, True),
}
FOES = {"tortoise_boss": dict(make=tortoise_boss, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(84, 30, 20), boss=True,
                              stuffs=LADY, **VIEW)}
