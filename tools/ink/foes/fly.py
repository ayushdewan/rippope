"""The mill fly: "fly" is what spinners call the lint in the air, and here it has gathered around a few parts of the carding engine. The body is
cotton, tied into rings by the hoops of a bale. The eyes are two card cylinders that run against each other, clothed in wire; a pale lens
with a dark spot lies over the wires and stays where it is while they turn, and that is what looks at you. The tin covers are their lids, the
mouth is the trumpet that a sliver comes out of, the wings are bolting silk on wire, the legs are spindles, and each of the forelegs holds a hand
card.

Fluff is drawn, not modelled: `tuft` is a flat piece of cotton that faces the viewer, in the manner of steam.py, and a body is a few dozen of
them around a core that nobody sees until they are blown apart. What the eyes are is exchanged by a function: `fly(DRUM, **pose)`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from moth import bent
from steam import facing, stroke, wisp
from still import play, through

VIEW = dict(yaw=36, raised=8)
SHEET = facing(**VIEW)
RIGHT, UP, NEAR = SHEET[:3, 0], SHEET[:3, 1], SHEET[:3, 2]
NONE = 1e-4

TALL, ROUND, BELLY = 1.75, 0.78, 0.36  # an eye: how tall, how thick in the middle, and how much of that it loses toward its ends
TOWARD = 12.0  # what looks out of it is turned to the viewer by so much, in degrees around
ROWS, COGS = 24, 24  # wires around it, and teeth of the cog on it: after one tooth, or one row, it looks the same
FEMUR, TIBIA = 1.05, 2.05
UPPER, FORE = 1.2, 1.75
HIPS = ((0.05, -0.62, -0.3), (0.05, 0.6, -0.3), (0.62, -0.55, -0.35), (0.62, 0.55, -0.35))
FEET = ((-0.15, -1.75), (-0.75, 1.7), (1.75, -1.3), (2.0, 1.3))
DANGLE = ((1.0, -1.0, -1.55), (0.7, 0.95, -1.6), (2.3, -0.8, -1.25), (2.2, 0.8, -1.35))
MOTES, CLOUDS = 6, 5
NOWHERE = (0.0,) * 5

REST = dict(
    at=(0.0, 0.0, 2.25),  # the middle of the thorax
    yaw=0.0,
    pitch=26.0,  # the head up
    roll=0.0,
    tail=(-1.0, 0.0),  # how far each ring of the abdomen hangs below the one before, and to the side
    neck=(-1.3, -0.1, 0.0),
    head=(26.0, -24.0, 0.0),  # turned to the viewer, chin up, and to the side
    spin=0.0,  # how far the eyes have turned against each other, in degrees
    look=(-2.0, -0.1),  # where the dark spot is, around and up
    wide=1.0,  # how large it is
    lids=0.26,
    brow=0.75,  # how much lower the lids are toward the nose
    sliver=(0.0, 0.0),  # the end of the sliver swings: ahead, aside
    cards=((-1.95, -0.5, 0.75), (-1.95, 0.0, 0.75)),  # the hands: the near one, the far one
    tilt=((-22.0, 48.0, 0.0), (-22.0, 48.0, 180.0)),  # a card: turned about the upright, raised, turned about its handle
    wings=((20.0, 37.0, 48.0), (4.0, 57.0, 40.0)),  # each: out to the side, up, and turned about its length
    feet=FEET,
    air=0.0,  # 1: the legs dangle
    kick=0.0,
    lame=0.0,  # 1: the knees lie on the floor
    lint=1.0,  # how large the cotton between the cards is
    burst=0.0,  # how far every tuft is blown off the body
    apart=(),  # for every tuft: a place in the hall, how much it is there already, how it turns, how large it is; nothing: all are on the body
    grip=1.0,  # 0: the hands have let go of the cards and are at `paws`
    paws=((-1.3, -0.6, 0.1), (-1.9, 0.6, 0.1)),
    eyes=((0.0, 0.0, 0.0, 0.0, 0.0),) * 2,  # an eye that has come off: how much, where it lies, which way its axis runs, how far it has rolled
    blown=((0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),) * 2,  # a wing that has come off: how much, where, and how it is turned about z, y and x
    hoops=((0.0, 0.0, 0.0, 0.0, 0.0, 0.0),) * 3,  # a hoop that has sprung off: how much, where, which way it leans and how far
    hop=0.0,  # how high an eye that has come off is above the floor
    motes=((0.0, 0.0, 0.0, 0.0),) * MOTES,  # bits of fly in the air: where, and how large
    cloud=(NOWHERE,) * CLOUDS,  # where, how large, and its age 0..1
)


def fib(n, first=0.0):
    """Ways out of a ball, spread evenly."""
    i = np.arange(n) + 0.5
    z, a = 1 - 2 * i / n, i * math.pi * (1 + 5**0.5) + first
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def mix(a, b, w):
    """A frame on the way from `a` to `b`."""
    if w <= 0:
        return a
    m = a * (1 - w) + b * w
    x, _, y = np.linalg.svd(m[:3, :3])
    m[:3, :3] = x @ np.diag([1, 1, np.sign(np.linalg.det(x @ y))]) @ y
    return m


# ---------------------------------------------------------------------------------------------------------------------
# Cotton
# ---------------------------------------------------------------------------------------------------------------------
class Sketch(Foe):
    """Collects flat pieces so that they can be laid down as one."""

    def add(self, mat, pts, tris, *_, **__):
        self.pts.append((np.array(pts, float), np.array(tris, int)))

    def one(self):
        n = np.cumsum([0] + [len(p) for p, _ in self.pts])
        return np.vstack([p for p, _ in self.pts]), np.vstack([t + k for (_, t), k in zip(self.pts, n)])


def fan(f, outer, inner, z):
    k = len(outer)
    f.add("", np.column_stack([np.vstack([outer, inner]), np.full(2 * k, z)]),
          [t for i in range(k - 1) for t in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))])


@functools.lru_cache(maxsize=None)
def cotton(seed, n, tails, pen, turned):
    """The fill, the shade and the lines of a tuft of about radius 1 with `n` bulges. `turned` is how far it stands turned on the sheet at rest,
    for the light comes from the upper left all the same."""
    rng = np.random.default_rng(seed + 3)
    share = rng.uniform(0.7, 1.5, n)
    a = np.concatenate([[0], np.cumsum(share)]) / share.sum() * TAU
    far, bulge, gap = rng.uniform(0.66, 0.8, n), rng.uniform(0.4, 0.62, n), rng.uniform(0.0, 0.3, n)
    sun = math.radians(120 - turned)
    fill, shade, lines = Sketch(), Sketch(), Sketch()
    for i in range(n):
        b0, b1 = a[i], a[i + 1]
        c0, c1 = v(math.cos(b0), math.sin(b0)) * far[i], v(math.cos(b1), math.sin(b1)) * far[(i + 1) % n]
        chord = np.linalg.norm(c1 - c0)
        along = (c1 - c0) / chord
        out = v(along[1], -along[0])
        high = chord * bulge[i]
        r = (chord * chord / 4 + high * high) / (2 * high)
        mid = (c0 + c1) / 2 + out * (high - r)
        q0 = math.atan2(*(c0 - mid)[::-1])
        q1 = q0 + (math.atan2(*(c1 - mid)[::-1]) - q0) % TAU
        on = lambda t, k=1.0: mid + np.stack([np.cos(q0 + (q1 - q0) * t), np.sin(q0 + (q1 - q0) * t)], 1) * r * k
        t = np.linspace(0, 1, 13)
        fan(fill, on(t), on(t) * 0, 0.0)
        low = max(0.0, 0.25 - math.cos((b0 + b1) / 2 - sun)) / 1.25
        fan(shade, on(t), on(t) * (1 - 0.45 * low * np.sin(np.pi * t) ** 0.6)[:, None], 0.012)
        q = np.linspace(0, 1, 8)
        for k, inset in enumerate((0.2, 0.36, 0.52)):
            stroke(lines, on(0.3 + 0.1 * k + (0.46 - 0.12 * k) * q, 1 - inset), pen * 0.6 * np.sin(np.pi * q) ** 0.6 * (low > 0.45), 0.03)
        # Open where the light falls, and at the other end it rolls into the tuft
        line = on(np.linspace(gap[i] * (1 - low), 1, 13), 1 - 0.4 * pen / r)
        step = (4.4 if share[i] > 1.0 else 2.2) / 14
        tip, head, curl = line[-1], q1 + math.pi / 2, []
        for x in np.linspace(0, 1, 15)[1:]:
            head += step
            tip = tip + v(math.cos(head), math.sin(head)) * step * r * (0.62 * (1 - x) + 0.14)
            curl.append(tip)
        path = np.vstack([line, curl])
        u = np.linspace(0, 1, len(path))
        stroke(lines, path, pen * (0.7 + 0.8 * low) * np.minimum(u * 7, 1) ** 0.7 * np.minimum((1 - u) * 2.6, 1) ** 0.8, 0.045)
    for _ in range(tails):
        # Fibres drawn out to a point
        i = int(rng.integers(n))
        d = v(math.cos(a[i]), math.sin(a[i]))
        s = v(-d[1], d[0]) * rng.choice([-1, 1])
        long = rng.uniform(0.45, 0.75)
        c = d * far[i]
        w = curve([np.append(q, 0) for q in (c * 0.7, c + d * long * 0.35, c + (d * 0.75 + s * 0.25) * long, c + (d * 0.8 + s * 0.62) * long)], 12)[:,
                :2]
        k = np.gradient(w, axis=0)
        k /= np.linalg.norm(k, axis=1)[:, None]
        side = np.stack([-k[:, 1], k[:, 0]], 1) * (0.1 * np.linspace(1, 0, 12) ** 0.8)[:, None]
        fan(fill, w + side, w - side, -0.02)
        for e in (1, -1):
            stroke(lines, w + e * side, np.full(12, pen * 0.8), -0.01)
    return fill.one(), shade.one(), lines.one()


def tuft(f, at, size, spin=0.0, seed=0, n=6, tails=0, grade=0, turned=0.0):
    """A piece of cotton around `at`, a place in the frame of the creature. `grade` 0 lies in the light, 2 in the shade."""
    fill, shade, lines = cotton(seed, n, tails, 0.05, turned)
    m = move(*at) @ SHEET @ turn("z", spin) @ scale(max(size, NONE)) @ scale(1, 0.92, 1)
    # Lit as if it hung far above the creature, or it would turn dark wherever something stands before the sun
    with f.named("cotton"), f.passing(m, lit=move(0, 0, 60) @ f.at @ m):
        f.add(f"cotton{grade}", *fill)
        f.add(f"cotton{grade + 1}", *shade)
        f.add("stroke", *lines)


# The rings of the abdomen: how far from the thorax, how thick
RINGS = ((0.72, 0.76), (1.2, 0.8), (1.68, 0.68), (2.08, 0.46))


def coat():
    """Every tuft of the body: which part it belongs to (0 the thorax, 1.. the rings), its way out from the middle there, and its size."""
    out = []
    for i, d in enumerate(fib(30, 0.4)):
        if d @ NEAR > -0.5 and d[0] < 0.8:
            out.append((0, d * v(0.84, 0.86, 0.98) + v(0.05, 0, 0.12), 0.52 + 0.08 * math.sin(i * 2.3)))
    for k, (_, r) in enumerate(RINGS):
        count = (9, 9, 8, 5)[k]
        for i in range(count):
            a = (i + 0.5 * (k % 2)) / count * TAU
            d = v(0, math.cos(a), math.sin(a))
            if d @ NEAR > -0.55:
                out.append((k + 1, d * r * 0.66 + v(0.06 * math.sin(i * 3.1), 0, 0), r * (0.56 + 0.06 * math.sin(i * 1.9 + k))))
    out.append((4, v(0.3, 0, -0.02), 0.34))
    return out


COAT = coat()


def rings(p, body):
    """The frames of the rings of the abdomen, x running toward the tail."""
    m, out, last = body @ move(0.1, 0, -0.08), [], 0.0
    down, aside = p["tail"]
    for far, _ in RINGS:
        m = m @ move(far - last, 0, 0) @ turn("y", down) @ turn("z", aside)
        out.append(m)
        last = far
    return out


def fluff(f, p, body):
    """All the cotton. `apart` moves each tuft from its place on the body to one in the hall."""
    where = [body, *rings(p, body)]
    lean = math.degrees(math.atan2(*(body[:3, 0] @ np.stack([UP, RIGHT], 1))))
    for i, (part, d, size) in enumerate(COAT):
        at = (where[part] @ np.append(d, 1))[:3]
        x, y, z, go, spin, big = p["apart"][i] if p["apart"] else (0, 0, 0, 0, 0, 1)
        # Blown off, it flies the way it stands out, and on the sheet rather than toward the viewer
        away = body[:3, :3] @ unit(d)
        away = away - NEAR * (away @ NEAR) * 0.7 + UP * 0.25
        away = away - RIGHT * max(away @ RIGHT, 0) * 0.62
        at = at + away * p["burst"] * (1.0 + 0.55 * math.sin(i * 2.9))
        at = at * (1 - go) + v(x, y, z) * go
        at[2] = max(at[2], size * big * 0.7)
        up = unit(d) @ unit(v(-0.45, -0.25, 0.85)) if part or d[2] < 0.3 else 1.0
        turned = 50 * math.sin(i * 1.7)
        # A little farther away than they are, so that the hoops and the legs stand before them
        tuft(f, at - NEAR * (0.34 if part else 0.12), size * big, turned + lean * (1 - go) + spin + 70 * p["burst"] * math.sin(i * 4.1), seed=i,
             n=6 + i % 2, tails=1 if i % 3 == 0 else 0,
             grade=0 if up > 0.25 else 1 if up > -0.45 else 2, turned=turned)


def trunk(f, p, body):
    """What the cotton hangs on: a spindle from end to end, with the hoops of the bale around it."""
    where = rings(p, body)
    path = [(body @ v(x, 0, z, 1))[:3] for x, z in ((-0.75, 0.05), (-0.2, 0.0))] + [m[:3, 3] for m in where]
    f.tube("oak", curve(path, 24), [0.2, 0.24, 0.2, 0.14, 0.06], 12)
    for x in (-0.45, 0.1):
        with f.frame(body, aim((x, 0, 0), (1, 0, 0))):
            f.lathe("brass", [(0.2, -0.07), (0.42, -0.06), (0.42, 0.06), (0.2, 0.07)], 20)
    for k, x, r in ((0, 0.26, 0.8), (1, 0.27, 0.78), (2, 0.24, 0.62)):
        go, x1, y1, z1, way, lean = p["hoops"][k]
        with f.frame(mix(where[k] @ aim((x, 0, 0), (1, 0, 0)), move(x1, y1, z1) @ turn("z", way) @ turn("y", lean), go)):
            f.lathe("hoop", [(r - 0.02, -0.065), (r + 0.02, -0.065), (r + 0.02, 0.065), (r - 0.02, 0.065)], 36)
            with f.frame(turn("z", 118), move(r + 0.03, 0, 0)):
                f.block("brass", (0.06, 0.2, 0.2), bevel=0.02)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
def bulge(z):
    """How thick a drum is at `z`, -1 to 1 along it."""
    return ROUND * (1 - BELLY * z * z)


def patch(f, mat, a, z, ra, rz, lift, rim=None):
    """An oval laid around a drum: at `a` degrees around and `z` up, `lift` above the cloth. With `rim` it is a lens, whose edge comes down to
    there."""
    n = 28
    t = np.arange(n) / n * TAU
    steps = (0.0, 0.45, 0.9, 1.0)
    pts = []
    for k in steps:
        for q in t:
            h = z + math.sin(q) * rz * k
            w = math.radians(a) + math.cos(q) * ra * k / ROUND
            r = bulge(h / TALL * 2) + (lift if rim is None or k < 1 else rim)
            pts.append((r * math.cos(w), r * math.sin(w), h))
    f.add(mat, pts, [x for k in range(len(steps) - 1) for i in range(n) for j in ((i + 1) % n,)
                     for x in ((k * n + i, (k + 1) * n + i, k * n + j), (k * n + j, (k + 1) * n + i, (k + 1) * n + j))], True)


def gaze(f, p, a):
    """What looks out of an eye, `a` degrees around: a pale lens that lies over the wires, so that they run through behind it, and the dark spot
    on it."""
    x, y = p["look"]
    wide = 0.55 + 0.45 * p["wide"]
    patch(f, "lens", a + x, y, 0.55 * wide, 0.62 * wide, 0.12, 0.0)
    patch(f, "pupil", a + x, y, 0.33 * p["wide"], 0.41 * p["wide"], 0.135)
    patch(f, "glint", a + x - 9, y + 0.17, 0.115, 0.14, 0.15)


def clothed(f, s, p, front):
    """A cylinder of the card, standing on end: cloth with rows of bent wire, and a cog above, by which it drives the other one. `front` is where
    the hero is, in degrees around."""
    h = TALL / 2
    rolled = p["eyes"][(s + 1) // 2][4]
    with f.turning("z", s * p["spin"] + rolled):
        f.lathe("rubber", [(bulge(z), z * h) for z in np.linspace(-1, 1, 9)], 48)
        pts, tri = [], []
        for i in range(ROWS):
            for j in range(9):
                a, z = (i + 0.5 * (j % 2)) / ROWS * TAU, ((j + 0.5) / 9 * 2 - 1) * 0.93
                o, t, u = v(math.cos(a), math.sin(a), 0), v(-math.sin(a), math.cos(a), 0) * s, v(0, 0, 1)
                c, w = o * bulge(z) + u * z * h, 0.032
                k = len(pts)
                pts += [c - t * w - u * w, c + t * w - u * w, c + t * w + u * w, c - t * w + u * w, c + o * 0.09 + t * 0.07]
                tri += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
        f.add("wire", pts, tri if s > 0 else [(a, c, b) for a, b, c in tri])
        r = bulge(1)
        for z in (-1, 1):
            f.lathe("brass", [(r - 0.08, z * h - 0.05), (r + 0.05, z * h - 0.05), (r + 0.05, z * h + 0.05), (r - 0.08, z * h + 0.05)], 48)
            q = z * (h + 0.02)
            f.lathe("iron", [(0.05, q - 0.02), (r - 0.05, q - 0.02), (r - 0.05, q + 0.02), (0.05, q + 0.02)], 48)
    with f.frame(move(0, 0, h + 0.2)), f.turning("z", s * p["spin"] + rolled + (0 if s < 0 else 180 / COGS)):
        f.gear("brass", 0.44, 0.14, teeth=COGS, spokes=0, tooth=0.17)
    gaze(f, p, front + rolled)
    shade(f, s, p, front + rolled)


def shade(f, s, p, front):
    """The lid: the tin cover of the cylinder, one sheet bent around it, that comes down over the eye like a blind. Its lower edge is beaded."""
    n, rows = 25, 9
    side = np.linspace(-1, 1, n)
    low = 0.14 + (TALL - 0.16) * np.clip(p["lids"] * (1 + p["brow"] * s * side), 0.0, 1.0)
    grid = []
    for q in np.linspace(0, 1, rows):
        z = TALL / 2 - 0.02 - low * q
        w, r = np.radians(front + side * 84), bulge(z / TALL * 2) + 0.18
        grid.append(np.stack([r * np.cos(w), r * np.sin(w), z], 1))
    f.add("lid", np.vstack(grid), [t for i in range(rows - 1) for j in range(n - 1) for k in (i * n + j,) for t in ((k, k + n, k + 1),
            (k + 1, k + n, k + n + 1))], True)
    f.tube("brass", grid[-1], 0.05, 10, up=(0, 0, 1))
    f.tube("brass", grid[0], 0.05, 10, up=(0, 0, 1))


def head_at(p, body):
    yaw, pitch, roll = p["head"]
    return body @ move(*p["neck"]) @ turn("z", yaw) @ turn("y", pitch) @ turn("x", roll)


def drum_at(s, skull):
    """The two lean together above, as the eyes of a fly do."""
    return skull @ aim((-0.22, s * 0.8, 0.14), (0.16, -s * 0.24, 1.0), up=(-1, 0, 0))


def lying(x, y, way):
    """An eye on the floor. Its axis runs `way`; the side that has the light on its face has it here too."""
    a = math.radians(way)
    m = np.eye(4)
    m[:3, 2] = (math.cos(a), math.sin(a), 0)
    m[:3, 0] = turn(m[:3, 2], -45)[:3, :3] @ v(0, 0, 1)
    m[:3, 1] = np.cross(m[:3, 2], m[:3, 0])
    m[:3, 3] = (x, y, ROUND + 0.09)
    return m


def head(f, p, skull, drum, lie):
    with f.frame(skull):
        # The frame that carries the journals
        f.ball("casting", (0.3, 0, 0.05), (0.34, 0.5, 0.42), 20)
        f.tube("casting", curve([(0.1, -0.9, -0.82), (0.02, 0, -0.62), (0.1, 0.9, -0.82)], 14), 0.13, 10)
        # The trumpet
        with f.frame(aim((-0.34, 0, -0.42), (-0.45, 0, -0.9))):
            f.lathe("brass", [(0.17, -0.2), (0.2, 0.0), (0.13, 0.08), (0.13, 0.2), (0.17, 0.32), (0.3, 0.44), (0.38, 0.47), (0.38, 0.52), (0.29, 0.5),
                (0.1, 0.36)], 24)
        # Feelers: two wires with the knee that card wire has
        for s in (-1, 1):
            f.tube("steel", curve([(-0.42, s * 0.08, 0.02), (-0.66, s * 0.13, 0.12), (-0.8, s * 0.2, 0.06), (-0.98, s * 0.27, -0.2)], 12),
                   [0.05, 0.045, 0.02], 8)
    for s, (go, x, y, way, _) in zip((-1, 1), p["eyes"]):
        with f.frame(mix(drum_at(s, skull), move(0, 0, p["hop"]) @ lie(x, y, way), go)):
            drum(f, s, p, TOWARD + s * 6.0)


def sliver(f, p, skull):
    """What comes out of the trumpet: cotton, combed and drawn to a thin rope."""
    a = (skull @ v(-0.62, 0, -0.86, 1))[:3]
    x, y = p["sliver"]
    way = skull[:3, :3] @ unit(v(-0.45, 0, -0.9))
    path = curve([a, a + way * 0.2, a + way * 0.34 + v(0.1 + x * 0.5, y * 0.5, -0.1), a + way * 0.36 + v(0.24 + x, y, 0.0)], 14)
    path[:, 2] = np.maximum(path[:, 2], 0.22)
    f.tube("cotton0", path, [0.09, 0.08, 0.05, 0.012], 8)


# ---------------------------------------------------------------------------------------------------------------------
# Limbs
# ---------------------------------------------------------------------------------------------------------------------
def spindle(f, hip, knee, foot):
    """A bobbin with yarn on it, and the spindle it belongs to; at the end the hook of a card wire."""
    d, e = unit(knee - hip), unit(foot - knee)
    n = np.linalg.norm(knee - hip)
    f.ball("brass", hip, 0.15, 14)
    with f.frame(aim(hip, d)):
        f.lathe("boxwood", [(0.06, 0.08), (0.17, 0.08), (0.17, 0.15), (0.08, 0.16), (0.08, n - 0.2), (0.16, n - 0.18), (0.16, n - 0.1),
                            (0.06, n - 0.1)], 16)
        f.lathe("yarn", [(0.09, 0.16), (0.14, 0.2), (0.155, n * 0.45), (0.12, n - 0.22), (0.08, n - 0.2)], 16)
    f.ball("brass", knee, 0.13, 14)
    n = np.linalg.norm(foot - knee)
    with f.frame(aim(knee, e)):
        f.lathe("wire", [(0.05, 0.05), (0.075, 0.1), (0.1, 0.3), (0.075, 0.42), (0.06, n * 0.8), (0.04, n - 0.02), (0.02, n)], 14)
        f.lathe("iron", [(0.06, 0.24), (0.16, 0.26), (0.16, 0.34), (0.06, 0.36)], 16)


def toes(f, foot, way):
    way = unit(v(way[0], way[1], 0))
    side = v(-way[1], way[0], 0)
    for s in (-1, 1):
        f.tube("wire", curve([foot + v(0, 0, 0.05), foot + way * 0.14 + side * s * 0.08 + v(0, 0, 0.1), foot + way * 0.3 + side * s * 0.16], 8),
               [0.045, 0.04, 0.012], 8)


def leg(f, body, i, p):
    s = -1 if i % 2 == 0 else 1
    hip = (body @ v(*HIPS[i], 1))[:3]
    x, y = p["feet"][i]
    k = math.radians(p["kick"]) * math.sin(i * 2.1 + 1)
    down = v(DANGLE[i][0] + 1.0 * math.sin(k), DANGLE[i][1], DANGLE[i][2])
    foot = v(x, y, 0.03) * (1 - p["air"]) + (body @ v(*down, 1))[:3] * p["air"]
    hip[2] = max(hip[2], 0.15)
    knee, foot = bent(hip, foot, FEMUR, TIBIA,
                      body[:3, :3] @ v(-0.3 if i < 2 else 0.35, s * 0.6, 1.0) * (1 - p["lame"]) + v((-1, 1)[i // 2], s * 0.4, 0) * p["lame"])
    knee[2] = max(knee[2], 0.13)
    foot[2] = max(foot[2], 0.03)
    spindle(f, hip, knee, foot)
    toes(f, foot, v(-1, s * 0.3, 0) if i < 2 else v(1, s * 0.3, 0))


def card_at(hand, tilt):
    """The frame of a hand card: x along the handle toward the board, z the way the wires point."""
    yaw, up, roll = tilt
    return move(*hand) @ turn("z", yaw + 180) @ turn("y", -up) @ turn("x", 90 + roll)


def on_sheet(right, up, near=0.0):
    return RIGHT * right + UP * up + NEAR * near


def held(hand, handle, wires, like):
    """Where a hand is and how its card is turned, all told as seen on the sheet: the way the handle points and the one the wires do. `like` are
    the angles of the pose before, so that the card does not go around the long way."""
    x = unit(on_sheet(*handle))
    z = on_sheet(*wires)
    z = unit(z - x * (z @ x))
    up = math.asin(x[2])
    yaw = math.atan2(-x[1], -x[0])
    side = card_at((0, 0, 0), (math.degrees(yaw), math.degrees(up), 0.0))
    roll = math.atan2(-(z @ side[:3, 1]), z @ side[:3, 2])
    angles = [math.degrees(q) for q in (yaw, up, roll)]
    return tuple(on_sheet(*hand).tolist()), tuple(a + 360 * round((b - a) / 360) for a, b in zip(angles, like))


def both(near, far, like=None):
    """The poses of the two cards, each as (hand, handle, wires)."""
    a, b = (held(*q, t) for q, t in zip((near, far), like or REST["tilt"]))
    return dict(cards=(a[0], b[0]), tilt=(a[1], b[1]))


def hand_card(f, m):
    with f.frame(m):
        with f.frame(aim((-0.12, 0, 0), (1, 0, 0))):
            f.lathe("oak", [(0.03, -0.1), (0.075, -0.08), (0.085, 0.05), (0.06, 0.2), (0.07, 0.36), (0.09, 0.42)], 14)
        w, h = 1.3, 0.76
        x0 = 0.3
        f.block("boxwood", (h, w, 0.09), (x0 + h / 2, 0, 0), bevel=0.03)
        for k in (-1, 1):
            f.block("oak", (h * 0.94, 0.09, 0.05), (x0 + h / 2, k * w * 0.36, -0.06), bevel=0.02)
        f.block("cloth", (h * 0.86, w * 0.9, 0.04), (x0 + h / 2, 0, 0.055))
        pts, tri = [], []
        for i in range(6):
            for j in range(11):
                c = v(x0 + h * (0.12 + 0.76 * i / 5), w * 0.84 * ((j + 0.5 * (i % 2) + 0.25) / 11 - 0.5), 0.07)
                k, q = len(pts), 0.02
                pts += [c + v(-q, -q, 0), c + v(q, -q, 0), c + v(q, q, 0), c + v(-q, q, 0), c + v(-0.06, 0, 0.16)]
                tri += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
        f.add("points", pts, tri)


def foreleg(f, body, i, p):
    s = -1 if i == 0 else 1
    m = card_at(p["cards"][i], p["tilt"][i])
    hip = (body @ v(-0.62, s * 0.42, -0.4, 1))[:3]
    hand = (m @ v(-0.2, 0, 0, 1))[:3] * p["grip"] + v(*p["paws"][i]) * (1 - p["grip"])
    hip[2] = max(hip[2], 0.15)
    knee, hand = bent(hip, hand, UPPER, FORE, body[:3, :3] @ v(-0.2, s * 0.9, -0.75))
    knee[2] = max(knee[2], 0.15)
    if p["grip"] == 1:
        m = m.copy()
        m[:3, 3] = hand - m[:3, :3] @ v(-0.2, 0, 0)
    spindle(f, hip, knee, hand)
    f.ball("brass", hand, 0.1, 12)
    hand_card(f, m)
    return m


# The outline of a wing, from the hinge to the tip: how far along, how far to the front edge and to the back one
WING = ((0.0, 0.05, -0.05), (0.12, 0.1, -0.12), (0.3, 0.16, -0.36), (0.55, 0.22, -0.52), (0.85, 0.27, -0.58), (1.15, 0.28, -0.52),
        (1.42, 0.22, -0.38),
        (1.62, 0.1, -0.18), (1.68, -0.04, -0.05))


def wing(f, s, m):
    """Bolting silk on a frame of wire. x runs to the tip, y to the front edge, z is up."""
    k = np.array(WING) * 1.06
    x = np.linspace(0, k[-1, 0], 30)
    front, back = np.interp(x, k[:, 0], k[:, 1]), np.interp(x, k[:, 0], k[:, 2])
    side = -s
    edge = np.vstack([np.column_stack([x, front * side]), np.column_stack([x, back * side])[::-1]])
    with f.frame(m):
        f.plate("silk", edge, 0.02)
        for z in (0.018, -0.018):
            pts, tri = [], []

            def line(a, b, w=0.007):
                a, b = v(*a), v(*b)
                d = unit(np.append(b - a, 0))[:2] * w
                q = len(pts)
                pts.extend([(*(a + v(-d[1], d[0])), z), (*(a - v(-d[1], d[0])), z), (*(b - v(-d[1], d[0])), z), (*(b + v(-d[1], d[0])), z)])
                tri.extend([(q, q + 1, q + 2), (q, q + 2, q + 3)])

            for i in range(1, 22):
                q = i / 22 * k[-1, 0]
                line((q, np.interp(q, x, front) * side), (q, np.interp(q, x, back) * side))
            for i in range(10):
                y = -0.6 + i * 0.09
                on = x[(front > y) & (back < y)]
                if len(on) > 1:
                    line((on[0], y * side), (on[-1], y * side))
            f.add("mesh", pts, tri)
        rim = np.column_stack([edge, edge[:, 0] * 0])
        f.tube("brass", curve(rim, 60, closed=True), 0.035, 8, up=(0, 0, 1), caps=False)
        for q in (((0, 0), (0.6, 0.06), (1.3, 0.06), (1.86, 0.0)), ((0.05, 0), (0.5, -0.1), (1.0, -0.2), (1.6, -0.28)),
                  ((0.05, 0), (0.4, -0.2), (0.75, -0.42), (0.95, -0.62))):
            f.tube("brass", curve([(a, b * side, 0.0) for a, b in q], 14), [0.045, 0.034, 0.026], 8)
        f.ball("brass", (0, 0, 0), 0.11, 12)


def wing_at(body, s, turned):
    out, up, roll = turned
    return body @ move(0.3, s * 0.42, 0.85) @ turn("z", s * out) @ turn("y", -up) @ turn("x", roll)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def fly(drum, lie=lying, **change):
    """`drum` builds an eye, `lie` says how one lies on the floor."""
    p = {**REST, **change}
    f = Foe()
    body = move(*p["at"]) @ turn("z", p["yaw"]) @ turn("y", p["pitch"]) @ turn("x", p["roll"])
    skull = head_at(p, body)
    trunk(f, p, body)
    for i in range(4):
        leg(f, body, i, p)
    fluff(f, p, body)
    for s, q, (go, x, y, z, a, b, c) in zip((-1, 1), p["wings"], p["blown"]):
        wing(f, s, mix(wing_at(body, s, q), move(x, y, z) @ turn("z", a) @ turn("y", b) @ turn("x", c), go))
    head(f, p, skull, drum, lie)
    sliver(f, p, skull)
    a, b = (foreleg(f, body, i, p) for i in (0, 1))
    at = ((a @ v(0.62, 0, 0.2, 1))[:3] + (b @ v(0.62, 0, 0.2, 1))[:3]) / 2
    at[2] = max(at[2], 0.42 * p["lint"])
    tuft(f, at, 0.36 * p["lint"], seed=71, n=6, tails=2)
    for i, (x, y, z, size) in enumerate(p["motes"]):
        tuft(f, (x, y, z), size, seed=80 + i, n=5, tails=1)
    for i, (x, y, z, size, age) in enumerate(p["cloud"]):
        wisp(f, SHEET, (x, y, z), size, age, seed=i)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def rubbed(a, b=None, base=None):
    """The cards moved along their handles, the near one by `a` and the far one by `b`."""
    out = []
    for hand, tilt, q in zip(base or REST["cards"], REST["tilt"], (a, -a if b is None else b)):
        out.append(tuple((v(*hand) + card_at((0, 0, 0), tilt)[:3, 0] * q).tolist()))
    return tuple(out)


def humming(i, wings=None, much=0.7):
    """Wings that are never quite still."""
    k = much * math.sin(i * TAU / 3)
    return tuple((a, b + k, c) for a, b, c in wings or REST["wings"])


def idle(i):
    """It cards: three strokes of the forelegs while the eyes turn by a tooth. Then all of it stops, and it looks."""
    work = min(i / 2, 1.0, max((17 - i) / 2, 0.0)) if i < 17 else 0.0
    yaw, pitch, roll = REST["head"]
    t = min(i / 16, 1.0)
    glance = through([(15, 0.0), (18, 1.0), (21, 1.0), (24, 0.0)], i)
    bits = []
    for k, start in enumerate((3, 9, 14)):
        q = ((i - start) % 24) / 15
        size = 0.13 * min(q * 5, 1) * max(1 - q, 0) ** 0.7 if 0 < q < 1 else 0.0
        at = v(-2.55, -0.3, 1.7) + RIGHT * (-0.25 - 0.3 * q + 0.12 * math.sin(q * 5 + k)) + UP * (0.1 + 1.5 * q)
        bits.append((*at.tolist(), size) if size > 0 else (0.0,) * 4)
    return dict(
        cards=rubbed(0.25 * work * math.sin(i / 16 * 3 * TAU)), wings=humming(i), spin=15.0 * t * t * (3 - 2 * t),
        head=(yaw + 3 * glance, pitch, roll - 5 * glance), lids=REST["lids"] + {19: 0.35, 20: 0.7, 21: 0.3}.get(i, 0.0),
        motes=(*bits, *REST["motes"][3:]),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """The blow goes into cotton: all of it flies off the spindle, hangs in the air, and gathers again."""
    x, y, z = START["at"]
    back = dict(at=(x + 0.25, y, z - 0.12), pitch=40.0, neck=(-1.12, -0.1, 0.12), head=(12.0, -52.0, 10.0), look=(6.0, 0.05), wide=0.55, lids=0.0,
                burst=0.85,
                cards=((-1.75, -1.0, 1.1), (-2.0, 0.6, 1.5)), tilt=((-40.0, 10.0, -20.0), (0.0, 78.0, 190.0)), tail=(-9.0, 0.0), lint=1.6,
                wings=((44.0, 62.0, 40.0), (20.0, 84.0, 34.0)))
    over = {**back, "at": (x + 0.2, y, z - 0.2), "pitch": 34.0, "head": (20.0, -36.0, -6.0), "wide": 0.6, "burst": 1.05, "tail": (6.0, 0.0),
            "wings": ((30.0, 30.0, 50.0), (10.0, 52.0, 44.0))}
    fore = dict(at=(x - 0.04, y, z + 0.03), pitch=24.0, head=(26.0, -20.0, 3.0), wide=0.95, lids=0.42, burst=-0.07, tail=(1.0, 0.0))
    gather = [(0, 0.0), (1, 1.05), (2, 1.4), (3, 1.15), (5, 0.15), (6, -0.06), (7, 0.0)]
    pose = act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, {})])
    pose["burst"] = through(gather, i)
    pose["wings"] = humming(i, pose["wings"], 5.0) if 0 < i < 7 else START["wings"]
    return pose


def strike(i):
    """It crouches with its cards apart, darts in on its wings and combs the hero from the top down; what comes off him goes with it."""
    x, y, z = START["at"]
    crouch = dict(at=(x + 0.35, y, z - 0.34), pitch=18.0, head=(26.0, -12.0, 0.0), lids=0.42, tail=(-6.0, 0.0), look=(0.0, -0.1),
                  cards=((-1.75, -0.95, 1.0), (-2.4, 0.7, 1.3)), tilt=((-34.0, 40.0, 20.0), (-10.0, 60.0, 130.0)))
    # The near card goes up around the face, not across it
    lift = both(((-2.72, 2.1, 1.6), (-0.9, 0.55, 0.1), (-0.5, 0.1, 0.8)), ((-2.92, 2.9, 0.6), (-0.9, 0.7, 0.1), (-0.5, 0.1, 0.8)))
    up = both(((-2.35, 3.75, 1.5), (-0.45, 1, 0.1), (-0.5, 0.1, 0.8)), ((-3.0, 3.85, 0.5), (-0.65, 1, 0.1), (-0.5, 0.1, 0.8)), lift["tilt"])
    rear = dict(at=(x + 0.3, y, z + 0.3), pitch=40.0, head=(22.0, -38.0, 0.0), lids=0.2, tail=(-14.0, 0.0), look=(0.0, 0.1), air=0.3, **up)
    out = both(((-2.62, 3.55, 1.5), (-1, 0.75, 0.2), (-0.35, -0.4, 0.8)), ((-2.98, 4.15, 0.6), (-1, 0.75, 0.2), (-0.35, -0.4, 0.8)), up["tilt"])
    dart = dict(at=(x - 0.4, y, z + 0.8), pitch=16.0, head=(20.0, -14.0, 0.0), lids=0.12, tail=(6.0, 0.0), look=(4.0, 0.0), air=1.0, kick=20.0, **out)
    rip = both(((-2.95, 2.15, 1.5), (-1, 0.0, 0.2), (-0.3, -0.55, 0.8)), ((-3.04, 3.5, 0.6), (-1, 0.15, 0.2), (-0.3, -0.5, 0.8)), out["tilt"])
    comb = dict(at=(x - 0.6, y, z + 0.65), pitch=-4.0, head=(20.0, 5.0, 0.0), lids=0.2, tail=(12.0, 0.0), look=(4.0, -0.05), air=1.0, kick=-15.0,
                **rip)
    past = both(((-2.58, 1.2, 1.5), (-1, -0.7, 0.2), (0.0, -0.5, 0.8)), ((-3.0, 2.3, 0.7), (-1, -0.45, 0.2), (-0.1, -0.5, 0.8)), rip["tilt"])
    rake = {**comb, "at": (x - 0.6, y, z + 0.5), "pitch": -6.0, "lids": 0.36, "look": (2.0, -0.2), "kick": -30.0, **past}
    away = dict(at=(x - 0.25, y, z + 0.5), pitch=26.0, head=(24.0, -24.0, 0.0), lids=0.3, tail=(-4.0, 0.0), air=0.9, kick=10.0,
                cards=((-2.3, -0.8, 1.0), (-2.6, 0.4, 1.3)), tilt=((-22.0, 24.0, 10.0), (-20.0, 34.0, 168.0)))
    land = dict(at=(x + 0.06, y, z - 0.16), pitch=29.0, lids=0.34, tail=(4.0, 0.0), air=0.0, cards=((-1.95, -0.6, 0.7), (-1.95, 0.1, 0.7)))
    pose = act(i, [(0, {}), (3, crouch), (5, rear), (6, dart), (7, comb), (8, rake), (10, away), (12, land), (13, {})])
    hands = [(0, {k: START[k] for k in ("cards", "tilt")}), (3, crouch), (4, lift), (5, rear), (6, dart), (7, comb), (8, rake), (10, away),
             (12, {**START, **land}), (13, START)]
    pose.update({k: through([(n, q[k]) for n, q in hands], i) for k in ("cards", "tilt")})
    beat = {4: 40, 5: -34, 6: 40, 7: -36, 8: 38, 9: -34, 10: 32, 11: -22, 12: 8}.get(i, 0)
    if 0 < i < 13:
        pose["wings"] = tuple((a + max(beat, 0) * 0.3 + (14 if i > 3 else 0), b + beat, c) for a, b, c in START["wings"])
    pose["lint"] = through([(0, 1.0), (3, 0.0), (7, 0.0), (9, 1.9), (11, 1.9), (13, 1.0)], i)
    pose["burst"] = {5: 0.05, 6: 0.1, 7: 0.03, 12: 0.1}.get(i, 0.0)
    pose["spin"] = through([(0, 0.0), (4, 30.0), (9, 300.0), (13, 360.0)], i) % 360
    pose["cloud"] = tuple((*q, size, (i - 6.6 - d) / 4.8) if 0 < i - 6.6 - d < 4.8 else NOWHERE for q, size, d in LINT)
    pose["motes"] = tuple(START["motes"][k] if i == 0 or i == 13 else flying(i, k) for k in range(MOTES))
    return pose


# What is combed out of the hero: where, how large and how late
LINT = tuple((tuple(on_sheet(*q).tolist()), size, late) for q, size,
             late in (((-3.2, 4.3, 1.6), 0.55, 0.0), ((-3.2, 1.45, 2.2), 0.6, 0.2), ((-3.45, 2.75, 1.6), 0.42, 0.8),
    ((-3.1, 5.1, 1.2), 0.42, 0.6), ((-3.0, 0.6, 2.2), 0.5, 1.2)))


def flying(i, k):
    """Bits of lint that the cards tear off, sailing up and away."""
    t = (i - 6.8 - 0.25 * (k % 3)) / 5.4
    if not 0 < t < 1:
        return (0.0,) * 4
    a = math.radians((98, 65, 108, 40, 80, 20)[k])
    go = 1 - (1 - t) ** 2.2
    at = on_sheet(-3.35, 2.8, 1.8) + RIGHT * math.cos(a) * 1.9 * go + UP * (math.sin(a) * 2.0 * go - 0.5 * t * t)
    return (*at.tolist(), (0.2, 0.15, 0.13, 0.18, 0.12, 0.16)[k] * (1 - t) ** 0.6)


def heap():
    """Where every tuft lies in the end: a drift on the floor, what was dark on the body at the bottom."""
    rng = np.random.default_rng(4)
    light = [unit(d) @ unit(v(-0.45, -0.25, 0.85)) if part or d[2] < 0.3 else 1.0 + d[2] for part, d, _ in COAT]
    order, out = np.argsort(light), [None] * len(COAT)
    for k, i in enumerate(order):
        q = k / (len(COAT) - 1)
        wide = 2.2 * (1 - q) ** 0.6 + 0.15
        across = wide * math.sin(k * 2.4 + 0.4)
        across = min(across, 1.85)
        out[i] = v(0.2, 0, 0) + RIGHT * across + v(0, 0, 0.25 + 1.3 * q * (1 - 0.32 * abs(across))) - NEAR * v(1, 1,
                0) * (0.9 * (1 - q) * rng.uniform(-0.4, 1.0))
    return out


HEAP = heap()


def adrift(i):
    """The cotton comes off from the outside in, billows, and sinks."""
    out = []
    for k, (part, d, size) in enumerate(COAT):
        t = i - 2.4 - 0.45 * (k * 7 % 5) - 0.3 * (4 - part)
        q = min(max(t / 8.0, 0.0), 1.0)
        go = 1 - (1 - q) ** 2.4
        up = math.sin(math.pi * q**0.8)
        at = HEAP[k] + UP * up * (0.9 + 0.7 * math.sin(k * 2.2)) + RIGHT * up * (0.9 * math.sin(k * 1.3 + 1) - 0.35)
        out.append((*at.tolist(), go, 60 * math.sin(k * 3.3) * go, 1 + 0.12 * up))
    return tuple(out)


def spot(way, s):
    """How far an eye has to be rolled for its dark spot to look at the viewer when it lies."""
    m = lying(0, 0, way)[:3, :3].T @ unit(NEAR + UP * 0.05)
    a = math.degrees(math.atan2(m[1], m[0])) - TOWARD - s * 6
    return (a + 180) % 360 - 180


SPOTS = spot(280.0, -1), spot(194.0, 1)


def fall(i):
    """The hoops spring off, and nothing holds it together any more. The cotton settles as dust, and the two eyes roll away."""
    x, y, z = START["at"]
    jolt = dict(at=(x + 0.18, y, z + 0.08), pitch=38.0, head=(14.0, -46.0, 8.0), look=(4.0, 0.0), wide=0.55, lids=0.0, burst=0.3, tail=(-6.0, 0.0),
                cards=((-1.8, -0.95, 1.2), (-2.0, 0.55, 1.5)), tilt=((-40.0, 20.0, -20.0), (0.0, 70.0, 190.0)),
                wings=((44.0, 60.0, 40.0), (20.0, 82.0, 34.0)))
    sag = dict(jolt, at=(x + 0.12, y, z - 0.35), pitch=20.0, head=(20.0, -10.0, -8.0), burst=0.15, tail=(2.0, 0.0),
               wings=((30.0, 26.0, 50.0), (10.0, 44.0, 44.0)))
    down = dict(at=(x + 0.2, y + 0.3, 0.5), pitch=4.0, neck=(-0.6, 0.35, 0.2), head=(26.0, -16.0, 0.0), look=(0.0, 0.0), wide=0.95, lids=0.0,
                burst=0.0, tail=(0.0, 0.0), lame=1.0,
                feet=((-0.4, -1.05), (-1.7, 1.5), (1.9, -1.0), (2.2, 1.0)), sliver=(0.0, 0.3), lint=0.7)
    pose = act(i, [(0, {}), (1, jolt), (3, sag), (6, down), (15, down)])
    pose["apart"] = adrift(i)
    if i > 1:
        pose["cards"] = through([(1, jolt["cards"]), (3, ((-2.0, -1.2, 1.1), (-2.4, 0.7, 1.3))), (5, ((-1.1, -0.5, 0.22), (-2.5, 0.9, 0.2))),
                                 (15, ((-1.1, -0.5, 0.22), (-2.5, 0.9, 0.2)))], i)
        pose["tilt"] = through([(1, jolt["tilt"]), (5, ((-50.0, 0.0, 90.0), (20.0, 0.0, 90.0))), (15, ((-50.0, 0.0, 90.0), (20.0, 0.0, 90.0)))], i)
        pose["grip"] = through([(1, 1.0), (3, 0.0), (15, 0.0)], i)
    # Each eye drops, bounces once and rolls on, slower and slower, and rocks where it stops, with the dark spot to the viewer
    off = through([(2, 0.0), (5, 1.0), (15, 1.0)], i)
    eyes = []
    for x0, x1, way, rest in ((0.5, 1.6, 280.0, SPOTS[0]), (-1.75, -2.85, 194.0, SPOTS[1])):
        t = through([(4, 0.0), (6, 0.32), (8, 0.62), (11, 0.95), (13, 1.04), (15, 1.0)], i)
        a = math.radians(way)
        roll = v(-math.sin(a), math.cos(a), 0)
        far = (x1 - x0) / (roll @ RIGHT)
        end = RIGHT * x1 + NEAR * v(1, 1, 0) * 0.25
        at = end + roll * far * (t - 1)
        eyes.append((off, at[0], at[1], way, off * rest - math.degrees(far * (t - 1) / (ROUND + 0.09)) * off))
    pose["eyes"] = tuple(eyes)
    pose["hop"] = {5: 0.14, 6: 0.32, 7: 0.4, 8: 0.18}.get(i, 0.0)
    # The hoops spring open and ring on the floor
    go = through([(1, 0.0), (4, 0.75), (6, 1.0), (15, 1.0)], i)
    ring = through([(5, 0.0), (6, 24.0), (7, 10.0), (8, 16.0), (9, 4.0), (10, 7.0), (12, 0.0), (15, 0.0)], i)
    jump = 1.5 * math.sin(math.pi * min(max((i - 1) / 5, 0), 1))
    # One that leans stands on its lower edge
    jump += 0.8 * math.sin(math.radians(ring))
    pose["hoops"] = ((go, 0.95, -1.3, 0.07 + jump, 10.0, ring), (go, 2.1, 0.9, 0.07 + jump * 1.3, 40.0, 0.6 * ring),
                     (go, -0.7, -1.0, 0.07 + jump * 0.8, 80.0, 0.5 * ring))
    # The wings come down like leaves
    q = through([(3, 0.0), (13, 1.0), (15, 1.0)], i)
    sway = math.sin(q * 11) * (1 - q)
    pose["blown"] = tuple((min(q * 4, 1.0), a + 0.8 * sway * e, b, 1.25 + 0.1 * e + 2.2 * (1 - q) ** 1.3, w + 60 * (1 - q) * e, 12 + 34 * sway,
                           c + 24 * sway * e)
                          for e, a, b, w, c in ((1, 0.5, -0.9, -8.0, 62.0), (-1, 0.2, -0.4, 170.0, -58.0))) if q > 0 else START["blown"]
    pose["motes"] = START["motes"] if i == 0 else tuple((0.0,) * 4 for _ in range(MOTES))
    return pose



# ---------------------------------------------------------------------------------------------------------------------
# The scutcher and the winnowing fan: the eyes are two fans in round housings
# ---------------------------------------------------------------------------------------------------------------------
CASE, BLADES = 0.87, 8  # how large a housing is; every BLADES-th of a turn the wheel looks the same
SPLAY = {-1: -24, 1: 38}  # how far the stacks lean out


# A blade of the wheel, swept back
SICKLE = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in
          ((0.4, 0), (0.55, 7), (0.68, 18), (0.78, 33), (0.785, 45), (0.79, 57), (0.66, 40), (0.54, 30), (0.4, 24))]


def disc(f, mat, at, r, z, dome=0.0):
    """A round piece facing along z, `dome` higher in the middle than at its edge."""
    t, steps = np.arange(32) / 32 * TAU, (0.0, 0.4, 0.75, 1.0)
    pts = [(at[0] + r * k * math.cos(q), at[1] + r * k * math.sin(q), z + dome * (1 - k * k)) for k in steps for q in t]
    f.add(mat, pts, [x for k in range(len(steps) - 1) for i in range(32) for j in ((i + 1) % 32,)
                     for x in ((k * 32 + i, (k + 1) * 32 + i, k * 32 + j), (k * 32 + j, (k + 1) * 32 + i, (k + 1) * 32 + j))], True)


def shutter(f, s, p):
    """The lid of a fan: a tin plate that comes down in front of it, its lower edge beaded."""
    n, rows, r = 33, 8, CASE + 0.03
    u = np.linspace(-0.995, 0.995, n)
    top = r * np.sqrt(1 - u * u)
    low = r - 0.14 - (2 * r - 0.12) * np.clip(p["lids"] * (1 - p["brow"] * s * u), 0.0, 1.0)
    low = np.clip(low, -top, top - 0.004)
    grid = []
    for q in np.linspace(0, 1, rows):
        x, y = top + (low - top) * q, r * u
        grid.append(np.stack([x, y, 0.36 + 0.17 * (1 - (x * x + y * y) / r**2)], 1))
    f.add("shutter", np.vstack(grid), [t for i in range(rows - 1) for j in range(n - 1) for k in (i * n + j,)
                                       for t in ((k, k + 1, k + n), (k + 1, k + n + 1, k + n))], True)
    f.tube("brass", grid[-1] + v(0, 0, 0.02), 0.05, 10, up=(0, 0, 1))


def housed(f, s, p, front):
    """A fan in its housing. The wheel turns around what looks out of it: a pale disc on the hub, and the dark spot on that. The dust goes up
    through a stack at the outer side. Here x is up, y to the left as seen, z toward the viewer."""
    rolled = p["eyes"][(s + 1) // 2][4]
    r = CASE
    with f.frame(turn("z", front), move(0, -s * 0.05, 0), aim((0, 0, 0), (1, 0, 0))):
        stack = f.at @ turn("z", SPLAY[s]) @ move(0, s * (r - 0.27), -0.14)
        with f.frame(turn("z", rolled)):
            f.lathe("housing", [(0.2, -0.5), (r - 0.16, -0.5), (r, -0.36), (r, 0.24)], 48)
            f.lathe("maw", [(r - 0.07, 0.3), (r - 0.07, 0.02), (0.1, 0.0)], 48)
            f.lathe("brass", [(r - 0.08, 0.2), (r + 0.05, 0.2), (r + 0.05, 0.34), (r - 0.08, 0.34), (r - 0.08, 0.2)], 48)
            f.rivets("iron", [((r - 0.015) * math.cos(a), (r - 0.015) * math.sin(a), 0.34) for a in np.arange(12) / 12 * TAU + 0.13], 0.045)
            with f.turning("z", -s * p["spin"]):
                for k in range(BLADES):
                    with f.frame(turn("z", k * 360 / BLADES)):
                        f.plate("blade", SICKLE, 0.03, 0.16)
            f.lathe("brass", [(0.3, 0.04), (0.6, 0.2), (0.6, 0.27), (0.5, 0.29)], 40)
            disc(f, "lens", (0, 0), 0.56, 0.28, 0.05)
            x, y = p["look"]
            at = v(y * 0.7, -x * 0.014)
            disc(f, "pupil", at, 0.34 * p["wide"], 0.34, 0.03)
            back = turn("z", -rolled)[:2, :2]
            disc(f, "glint", at + back @ v(0.15, 0.12) * p["wide"], 0.115, 0.38, 0.01)
            shutter(f, s, p)
    go, x, y, z, way, lean = p["stacks"][(s + 1) // 2]
    with f.frame(np.linalg.inv(f.at), mix(stack, move(x, y, z) @ turn("z", way) @ turn("y", -lean), go)):
        f.block("housing", (1.3, 0.5, 0.56), (0.62, 0, 0), bevel=0.03)
        f.block("brass", (0.13, 0.64, 0.7), (1.28, 0, 0), bevel=0.03)
        f.block("maw", (0.02, 0.44, 0.5), (1.355, 0, 0))


def leaning(x, y, way):
    """A fan on the floor stands on its rim, leaning back against the cotton, and faces `way`."""
    return move(x, y, CASE + 0.05) @ turn("z", way) @ turn("y", -14)


def fanned(**change):
    return fly(housed, leaning, **{"stacks": ((0.0,) * 6,) * 2, **change})


# Where the stacks end while it stands still
MOUTHS = tuple((drum_at(s, head_at(START, move(*START["at"]) @ turn("z", START["yaw"]) @ turn("y", START["pitch"]))) @ turn("z", TOWARD + s * 6)
                @ aim((0, 0, 0), (1, 0, 0)) @ turn("z", SPLAY[s]) @ v(1.45, s * (CASE - 0.3), -0.14, 1))[:3] for s in (-1, 1))


def dust(i):
    """Husks and dust that the fans throw out, in turn from the one stack and the other."""
    out = []
    for k in range(MOTES):
        q = ((i - k * 4 + 2) % 24) / 15
        at = MOUTHS[k % 2] + UP * (0.95 * q**0.7) + RIGHT * (0.45 * q * q + 0.06 * math.sin(k * 2.2))
        out.append((*at.tolist(), 0.17 * min(q * 4 + 0.3, 1) * (1 - q) ** 0.7) if q < 1 else (0.0,) * 4)
    return tuple(out)


def airing(i):
    return {**idle(i), "spin": i / 24 * 180, "motes": dust(i)}


def fan_hit(i):
    return {**hit(i), "spin": through([(0, 0.0), (7, 180.0)], i) % 180, "motes": dust(0)}


def fan_strike(i):
    pose = strike(i)
    return {**pose, "spin": through([(0, 0.0), (4, 60.0), (9, 520.0), (13, 720.0)], i) % 360, "motes": dust(0) if i in (0, 13) else pose["motes"]}


def fan_fall(i):
    """The two fans drop off, roll apart on their rims and run down; then the lids sink."""
    pose = fall(i)
    off = through([(2, 0.0), (5, 1.0), (15, 1.0)], i)
    t = through([(4, 0.0), (6, 0.32), (8, 0.62), (11, 0.95), (13, 1.04), (15, 1.0)], i)
    eyes = []
    for x0, x1, near, way, rest in ((0.55, 1.62, 0.9, 222.0, -9.0), (-1.3, -2.72, 0.5, 222.0, 12.0)):
        at = RIGHT * (x0 + (x1 - x0) * t) + NEAR * v(1, 1, 0) * near
        eyes.append((off, at[0], at[1], way, off * (rest - math.degrees((x1 - x0) * (t - 1) / (CASE + 0.05)))))
    tired = through([(9, 0.0), (13, 0.5), (15, 0.46)], i)
    down = through([(2, 0.0), (5, 1.0), (15, 1.0)], i)
    jump = {3: 0.5, 4: 0.6, 5: 0.35, 6: 0.18}.get(i, 0.0)
    stacks = []
    # One of the stacks comes to stand on its end and gives a last puff, the other lies
    for x, near, z, way, lean in ((-0.05, 0.75, 0.03, 40.0, 90.0), (-0.62, 1.35, 0.3, 158.0, 0.0)):
        at = RIGHT * x + NEAR * v(1, 1, 0) * near
        stacks.append((down, at[0], at[1], z + jump, way, lean + 50 * jump))
    x, y, *_ = stacks[0][1:]
    q = (i - 8.5) / 6
    last = (x, y, 1.5 + 0.8 * q, 0.24 * min(q * 4, 1) * (1 - q) ** 0.6) if 0 < q < 1 else (0.0,) * 4
    return {**pose, "eyes": tuple(eyes), "stacks": tuple(stacks), "lids": pose["lids"] if i < 9 else tired, "brow": 0.75 if i < 6 else -0.45,
            "spin": through([(0, 0.0), (3, 90.0), (8, 230.0), (13, 300.0), (15, 304.0)], i),
            "motes": dust(0) if i == 0 else (last, *pose["motes"][1:])}


FOES = {
    "fly": dict(
        make=functools.partial(fly, clothed), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(122, 34, 26), **VIEW,
        stuffs={
            "cotton0": stuff((255, 253, 246), (70, 54, 72), 0.85, 0.0, 0.0),
            "cotton1": stuff((226, 216, 232), (70, 54, 72), 1.0, 0.0, 0.0),
            "cotton2": stuff((186, 174, 210), (70, 54, 72), 1.0, 0.0, 0.0),
            "cotton3": stuff((146, 134, 180), (70, 54, 72), 1.0, 0.0, 0.0),
            "rubber": stuff((204, 58, 46), (74, 10, 14), 1.0, 0.4),
            "wire": stuff((222, 230, 244), (34, 42, 64), 0.9, 0.3, 0.8),
            "cloth": stuff((186, 58, 50), (74, 10, 14), 1.0, 0.0, 0.8, True),
            "points": stuff((226, 220, 216), (34, 30, 44), 1.0, 0.0, 0.7, True),
            "glint": stuff((255, 250, 236), (74, 10, 14), 0.4, 0.0, 0.0),
            "lid": stuff((124, 158, 186), (20, 34, 56), 1.0, 0.4),
            "lens": stuff((255, 232, 140), (84, 40, 20), 1.0, 0.0, 1.0, True),
            "pupil": stuff((10, 6, 12), (10, 6, 12), 1.9, 0.0, 0.8, True),  # one wash alone is never darker than a dark grey
            "hoop": stuff((128, 146, 190), (22, 26, 50), 1.0, 0.5),
            "casting": stuff((96, 116, 158), (18, 24, 46), 1.0, 0.55),
            "yarn": stuff((96, 150, 190), (18, 40, 66), 1.0, 0.4),
            "silk": stuff((190, 226, 204), (30, 70, 66), 0.85, 0.1),
            "mesh": stuff((104, 158, 150), (30, 70, 66), 1.0, 0.0, 0.0),
        },
    ),
}
FOES["fly_fan"] = dict(
    FOES["fly"], make=fanned, room=(122, 34, 29), clips=dict(idle=airing, hit=fan_hit, strike=fan_strike, fall=fan_fall),
    stuffs={
        **FOES["fly"]["stuffs"],
        # Cotton as it comes out of the bale, before anything has cleaned it; for the winnowing fan it is chaff
        "cotton0": stuff((250, 226, 170), (84, 56, 30), 0.95, 0.0, 0.0),
        "cotton1": stuff((226, 188, 128), (84, 56, 30), 1.0, 0.0, 0.0),
        "cotton2": stuff((190, 146, 98), (84, 56, 30), 1.0, 0.0, 0.0),
        "cotton3": stuff((150, 108, 82), (84, 56, 30), 1.0, 0.0, 0.0),
        "housing": stuff((66, 148, 112), (12, 44, 40), 1.0, 0.5),
        "blade": stuff((206, 218, 232), (30, 36, 58), 1.0, 0.0, 0.8, True),
        "shutter": stuff((216, 92, 52), (80, 22, 10), 1.0, 0.4),
        "silk": stuff((232, 214, 160), (90, 66, 30), 0.85, 0.1),
        "mesh": stuff((170, 142, 88), (90, 66, 30), 1.0, 0.0, 0.0),
        "hoop": stuff((92, 108, 120), (22, 26, 40), 1.0, 0.5),
        "yarn": stuff((176, 84, 60), (66, 22, 14), 1.0, 0.4),
    },
)
