"""The Heap Mole, who lives in whatever lies in a heap: a miner of the old school. The shovels are his hands, as on any mole, he sees through
thick spectacles and by the candle on his hat, and his spare candles hang from a button of his waistcoat.

The heap is a fixed number of lumps, each a solid of its own. `pile` pours them around him one after the other, so that they rest on each other,
and `tumble` lets them fall and roll wherever he moves through them. What lies in the heap is a part to be exchanged, and so are his hands:
`mole(LUMP, HAND, **pose)`. The color of the heap is that of heap0 to heap4 alone, which every entry of FOES brings along.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, aim, curve, keys, move, scale, stuff, turn, unit, v
from press import bent
from steam import drift, facing, wisp
from still import play

NONE = 1e-4
VIEW = dict(yaw=36, raised=8)
SHEET = facing(**VIEW)

REST = dict(
    hips=(0.22, 0.0, 1.25),  # deep in the heap
    lean=6.0,  # of the trunk, toward the hero
    twist=14.0,  # and turned to the viewer
    nod=5.0,  # the nose up
    look=4.0,
    tilt=0.0,
    # Each arm: where the wrist is as the shoulder sees it, then the way the blade points: degrees above level, toward the viewer, and rolled
    near=(-1.2, -0.84, -0.9, -20.0, 8.0, 14.0),
    far=(-1.36, 0.66, 0.5, 46.0, -4.0, 38.0),
    gape=2.0,
    lids=0.3,  # 0 open, 1 shut
    brow=8.0,
    gaze=(-0.02, -0.03),
    sniff=0.0,  # the tip of the nose up
    whisk=0.0,
    specs=0.0,  # how far the spectacles have slipped down the nose
    hat=(0.0, 0.0, 0.0),  # how high it hops, how far it slips over the eyes, and to the side
    lie=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0),  # 1 if the hat has come off, then where it is, tipped forward and to the side
    flame=1.0,
    flick=(0.0, 0.0),  # how the flame bends
    scarf=0.0,
    smoke=((0.0, 0.0), (0.0, 0.0)),  # of the candle: age and size of two wisps
    legs=(0.0, 0.0),  # degrees that they kick back
    tall=1.0,  # the length of his trunk, of which only the upper end is seen
    size=1.0,  # less when nobody sees him: the heap is smaller than he is
    bulk=1.0,  # how much room he takes among the lumps
    loose=((0.0, 0.0), (0.0, 0.0), (0.0, 0.0)),  # the lumps that roll in idle: 0..1 on the way to the shovel, and how high they hop
    shot=0.0,  # frames since the shovelful left the shovel
    clip=None,  # (name, frame) of the clip that the heap goes by
)


def at(m, *q):
    return (m @ v(*q, 1))[:3]


# ---------------------------------------------------------------------------------------------------------------------
# The heap
# ---------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def split(seed, cuts=13):
    """A lump as it breaks: a box with its corners struck off, about as large as a ball of radius 1. Points and triangles."""
    rng = np.random.default_rng(seed + 40)
    s = rng.uniform(0.66, 1.0, 3)
    box = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * s
    faces = [box[list(q)] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    for _ in range(cuts):
        n = unit(rng.normal(size=3) / s)
        d = rng.uniform(0.56, 0.74) * (np.abs(n) * s).sum()
        left, edge = [], []
        for q in faces:
            h = q @ n - d
            out = []
            for i in range(len(q)):
                j = (i + 1) % len(q)
                if h[i] <= 0:
                    out.append(q[i])
                if (h[i] <= 0) != (h[j] <= 0):
                    out.append(q[i] + (q[j] - q[i]) * h[i] / (h[i] - h[j]))
                    edge.append(out[-1])
            if len(out) > 2:
                left.append(np.array(out))
        if len(edge) > 2:
            e = np.array(edge)
            m = aim((0, 0, 0), n)[:3, :3]
            q = (e - e.mean(0)) @ m
            left.append(e[np.argsort(np.arctan2(q[:, 1], q[:, 0]))])
        faces = left
    pts = np.vstack(faces)
    tris, n = [], 0
    for q in faces:
        out = np.cross(q[1] - q[0], q[2] - q[0]).dot(q.mean(0)) > 0
        tris += [(n, n + i, n + i + 1) if out else (n, n + i + 1, n + i) for i in range(1, len(q) - 1)]
        n += len(q)
    return pts * 1.1 / np.linalg.norm(pts, axis=1).mean(), tris


def lump(f, mat, seed):
    f.add(mat, *split(seed))


HOLE = (0.12, 0.0, 1.0)  # where he stands in the heap, and how much room he takes


@functools.lru_cache(maxsize=None)
def pile(seed=5):
    """Where the lumps lie at rest: middle, radius and how each is turned. They are poured down along him, and every one rolls downhill
    until it is held."""
    rng = np.random.default_rng(seed)
    sizes = np.concatenate([rng.uniform(0.34, 0.43, 34), rng.uniform(0.22, 0.32, 70), rng.uniform(0.12, 0.18, 60)])
    c, r = np.zeros((0, 3)), np.zeros(0)

    c_, s_ = math.cos(math.radians(VIEW["yaw"])), math.sin(math.radians(VIEW["yaw"]))
    here = lambda q, z, far, side: far < 2.35 + 0.35 * (q < 0.22) and 0.5 * z - 2.75 < side - q and side + q < 2.35 - 0.5 * z

    def free(p, q, z, far):
        """Under a cone that is lower in front, where his waistcoat is seen."""
        return z + q < 2.3 - 0.75 * (far - HOLE[2] - q) - 0.45 * max(0.0, -(p @ (0.81, 0.59)) / far)

    def high(p, q):
        d2 = ((c[:, :2] - p) ** 2).sum(1)
        s2 = (r + q) ** 2
        on = d2 < s2
        return max(q * 0.8, (c[on, 2] + np.sqrt(s2[on] - d2[on])).max()) if on.any() else q * 0.8

    def roll(p, q):
        """Downhill from `p` until something holds it."""
        z = high(p, q)
        for _ in range(160):
            g = v(high(p + (0.01, 0), q) - high(p - (0.01, 0), q), high(p + (0, 0.01), q) - high(p - (0, 0.01), q)) / 0.02
            k = np.linalg.norm(g)
            if k < 0.32:
                break
            p1 = p - g / k * 0.035
            w = p1 - HOLE[:2]
            n = np.linalg.norm(w)
            if n < HOLE[2] + q:
                p1 = HOLE[:2] + w / n * (HOLE[2] + q)
            z1 = high(p1, q)
            if z1 >= z - 1e-4:
                break
            p, z = p1, z1
        return p, z

    for q in sizes:
        for _ in range(14):
            a, far = rng.uniform(0, TAU), HOLE[2] + q + abs(rng.normal(0, 0.3)) + (0.5 if q < 0.22 else 0.0)
            p, z = roll(v(HOLE[0] + math.cos(a) * far, HOLE[1] + math.sin(a) * far), q)
            far, side = np.linalg.norm(p - HOLE[:2]), p[0] * c_ - p[1] * s_
            if here(q, z, far, side) and free(p, q, z, far):
                c, r = np.vstack([c, [*p, z]]), np.append(r, q)
                break
    for x, y, q in LOOSE:
        p, z = roll(v(x, y), q)
        c, r = np.vstack([c, [*p, z]]), np.append(r, q)
    return c, r, [turn(rng.normal(size=3), rng.uniform(0, 360)) for _ in r]


LOOSE = [(-1.0, -0.62, 0.25), (-0.8, -0.9, 0.22), (-1.2, -0.36, 0.19)]  # the lumps that keep rolling down: where they lie and how large
TONES = 5
CORE = [(HOLE[0] + math.cos(i * 2.4) * 0.42 * math.sqrt(i), math.sin(i * 2.4) * 0.42 * math.sqrt(i), 1.35 - 0.21 * math.sqrt(i)) for i in range(16)]


STEPS, FALLS, FAST = 8, 17.0, 9.0  # steps to a frame, gravity and the greatest speed, by the second


@functools.lru_cache(maxsize=None)
def tumble(clip):
    """What the lumps do in a clip, frame by frame: (middles, turns). A lump sleeps where it lies until he touches it, another one runs into it or
    one that it rests on is gone. From `HOME[clip]` on they are led back to where they lay."""
    c0, r, turned = pile()
    n, k = len(r), len(CORE)
    x = np.vstack([c0, CORE])
    q = np.append(r, np.full(k, 0.46))
    ways = np.array([m[:3, :3] for m in turned])
    count, ms = CLIPS[clip][1:]
    track = [bulk({**START, **CLIPS[clip][0](i)}) for i in range(count)]
    dt = ms / 1000 / STEPS
    gap = lambda p: np.linalg.norm(p[:, None] - p[None], axis=2) + np.eye(n + k) * 9
    wide = q[:, None] + q[None]
    wide = np.minimum(wide, gap(x))  # what overlaps at rest may go on doing so
    held = (gap(x) < wide + 0.04) & (x[:, 2][None] < x[:, 2][:, None])  # who rests on whom
    held[n:] = False

    def off(p, body):
        """How deep every lump is in him, and the way out."""
        best, way = np.full(len(p), -9.0), np.zeros((len(p), 3))
        for a, b, rad in body:
            t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
            d = p - a - t[:, None] * (b - a)
            m = np.linalg.norm(d, axis=1)
            deep = rad + q - m
            on = deep > best
            best[on], way[on] = deep[on], (d / np.maximum(m, 1e-6)[:, None])[on]
        return best, way

    # What touches him at rest may go on touching him
    may = np.maximum(off(x, track[0])[0], 0.0)
    home, speed, awake = x.copy(), np.zeros_like(x), np.zeros(n + k, bool)
    out = [(c0, ways.copy())]
    c, s = math.cos(math.radians(VIEW["yaw"])), math.sin(math.radians(VIEW["yaw"]))
    pull = DRAWN.get(clip)
    if clip in JOLT:
        rng = np.random.default_rng(4)
        awake[:n] = c0[:, 2] > 0.55
        speed[:n] = (rng.uniform(-0.5, 0.5, (n, 3)) + (0.3, 0, 0.6)) * JOLT[clip] * awake[:n, None] * np.clip(c0[:, 2:] - 0.4, 0, 1)
    for i in range(1, count):
        for u in range(1, STEPS + 1):
            u /= STEPS
            body = [(a0 + (a1 - a0) * u, b0 + (b1 - b0) * u, r0 + (r1 - r0) * u) for (a0, b0, r0), (a1, b1, r1) in zip(track[i - 1], track[i])]
            speed[awake, 2] -= FALLS * dt
            if pull and pull[0] <= i <= pull[1]:
                awake[:n] = True
                way = HOLE[:2] - x[:n, :2]
                speed[:n, :2] += way * PULL * dt * np.clip(x[:n, 2:] - 0.5, 0, 1)
            p = x + speed * dt * awake[:, None]
            hit = np.zeros(n + k, bool)
            for _ in range(3):
                deep, way = off(p, body)
                deep -= may
                awake[:n] |= deep[:n] > 0.02
                on = awake & (deep > 0)
                p[on] += way[on] * deep[on, None]
                d = p[:, None] - p[None]
                m = np.linalg.norm(d, axis=2) + np.eye(n + k) * 9
                over = np.maximum(wide - m, 0) * (awake[:, None] | awake[None])
                awake[:n] |= (over[:n] > 0.05).any(1)
                share = awake[:, None] / np.maximum(awake[:, None].astype(float) + awake[None], 1)
                p += ((d / m[..., None]) * (over * share * 0.6)[..., None]).sum(1)
                hit |= (over > 1e-4).any(1)
                low = q * 0.96
                hit |= p[:, 2] < low
                p[:, 2] = np.where(awake, np.maximum(p[:, 2], low), p[:, 2])
            # Nobody rolls off the sheet
            side = p[:, 0] * c - p[:, 1] * s
            push = np.clip(side, EDGE[0] + q, EDGE[1] - q) - side
            p[:, 0] += push * c * awake
            p[:, 1] -= push * s * awake
            step = (p - x) * awake[:, None]
            speed = step / dt * np.where(hit, 0.9 if i < count - 4 else 0.7, 0.995)[:, None]
            fast = np.linalg.norm(speed, axis=1)
            speed *= np.minimum(1, FAST / np.maximum(fast, 1e-9))[:, None]
            # They roll as far as they go
            for j in np.nonzero(np.linalg.norm(step[:n, :2], axis=1) > 1e-5)[0]:
                ways[j] = turn((-step[j, 1], step[j, 0], 0), math.degrees(np.linalg.norm(step[j, :2]) / q[j]) * 0.7)[:3, :3] @ ways[j]
            x = x + step
            gone = np.linalg.norm(x - home, axis=1) > 0.14
            awake[:n] |= (held[:n] & gone[None]).any(1)
        out.append((x[:n].copy(), ways.copy()))
    back = HOME.get(clip)
    if back:
        for i in range(back, count):
            t = (i - back) / (count - 1 - back)
            t = t * t * (3 - 2 * t)
            x, w = out[i]
            m = [mix(a, b[:3, :3], t) for a, b in zip(w, turned)] if t < 1 else [b[:3, :3] for b in turned]
            out[i] = x + (c0 - x) * t, np.array(m)
    return out


def spun(m):
    """The axis and the degrees of a turn."""
    ang = math.acos(max(-1.0, min(1.0, (np.trace(m) - 1) / 2)))
    axis = v(m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1])
    return (axis, math.degrees(ang)) if np.linalg.norm(axis) > 1e-6 else (v(0, 0, 1), 0.0)


def mix(a, b, t):
    """Part of the way from one turn to another."""
    axis, deg = spun(b @ a.T)
    return turn(axis, deg * t)[:3, :3] @ a


def heap(f, shape, p):
    c, r, turned = pile()
    ways = np.array([m[:3, :3] for m in turned])
    clip, i = p["clip"] or ("idle", 0)
    if clip != "idle":
        c, ways = tumble(clip)[i]
    # What is seen between the lumps is more of the same, in the dark
    rng = np.random.default_rng(9)
    for k, q in enumerate(CORE):
        with f.frame(move(*q), turn(rng.normal(size=3), rng.uniform(0, 360)), scale(0.52)):
            shape(f, "heapdark", 200 + k)
    n = len(r) - len(LOOSE)
    for k in range(len(r)):
        m, tone = np.eye(4), f"heap{(k * 7 + k // 3) % TONES if k < n else (2, 0, 1)[k - n]}"
        if k < n:
            m[:3, :3] = ways[k]
            with f.frame(move(*c[k]), m, scale(r[k])):
                shape(f, tone, k)
            continue
        # These three roll far, so the light stays where it is
        spot, spin = c[k], ways[k] @ turned[k][:3, :3].T
        if clip == "idle":
            go, hop = p["loose"][k - n]
            to = at(blade(shoulder(bones(p)[1], -1) + v(*p["near"][:3]), *p["near"][3:]), 0.52 + 0.27 * (k - n), 0.2 * (k - n - 1), r[k] * 0.8 + 0.06)
            way = to - spot
            spin = turn((-way[1], way[0], 0), 300 * go)[:3, :3]
            spot = spot + way * go + v(0, 0, hop)
        axis, deg = spun(spin)
        with f.frame(move(*spot)), f.spinning(axis, deg), f.frame(turned[k], scale(r[k])):
            shape(f, tone, k)


SHOT = [(-0.1, 0.0, 0.34), (-0.5, 0.36, 0.27), (0.3, 0.42, 0.22), (-0.78, -0.1, 0.24), (0.42, -0.2, 0.28), (-1.0, 0.42, 0.14), (-1.2, 0.1, 0.12),
        (-0.55, 0.75, 0.11), (-0.3, -0.42, 0.13), (-1.3, 0.3, 0.08), (0.0, 0.8, 0.1), (-0.95, -0.4, 0.09)]


def shovelful(f, shape, p):
    """What flies at the hero: lumps and crumbs, each `ahead` and `up` of the middle of the throw. They are gone where they strike."""
    t = p["shot"]
    for k, (ahead, up, q) in enumerate(SHOT):
        x = LAND[0] + (ahead + 0.35) * (0.6 + 0.6 * t) - 1.15 * (t - 1)
        z = LAND[2] + up * (0.6 + 0.6 * t) + 0.12 * (t - 1) - 0.13 * (t - 1) ** 2 * (1 + 0.6 * (k > 4))
        m = move(max(x, LAND[1] + q * 1.4), -0.5, max(z, q))
        with f.passing(m, turn((1, k - 4, 0.5 * k), 60 * k + 130 * t), scale(q if 0 < t < 4 and x > LAND[1] + q * 1.4 else NONE)):
            shape(f, f"heap{k % TONES}", 300 + k)


LAND = (-4.75, -5.75, 3.05)  # where the throw is one frame after it left, how far it flies, and how high


# ---------------------------------------------------------------------------------------------------------------------
# His hands
# ---------------------------------------------------------------------------------------------------------------------
def spade(f):
    """A round-point shovel on the wrist: x runs to the point, z is the side it carries on."""
    n, m, long, thick = 18, 12, 1.5, 0.035
    u = np.linspace(0, 1, n) ** 0.9
    wide = np.where(u < 0.06, 0.55 + 0.11 * np.sin(np.clip(u / 0.06, 0, 1) * math.pi / 2), 0.66 + 0.03 * np.sin(np.clip(u / 0.6, 0, 1) * math.pi))
    wide = np.where(u > 0.6, 0.66 * np.clip(1 - (np.clip(u - 0.6, 0, 1) / 0.402) ** 1.9, 1e-3, 1) ** 0.62, wide)
    w = np.linspace(-1, 1, m)
    x, y = np.repeat(u * long, m), (wide[:, None] * w).ravel()
    z = 0.42 * y**2 + 0.16 * np.clip(1 - x / 0.7, 0, 1) ** 2 + 0.05 * x**2 - 0.05
    top, low = np.column_stack([x, y, z + thick]), np.column_stack([x, y, z - thick])
    k = n * m
    tris, smooth = [], []
    for i in range(n - 1):
        for j in range(m - 1):
            a = i * m + j
            tris += [(a, a + m, a + 1), (a + 1, a + m, a + m + 1), (a + k, a + k + 1, a + k + m), (a + k + 1, a + k + m + 1, a + k + m)]
            smooth += [1] * 4
    round_ = [j for j in range(m)] + [i * m + m - 1 for i in range(1, n)] + [(n - 1) * m + j for j in range(m - 2, -1,
                                                                                                            -1)] + [i * m for i in range(n - 2, 0,
                                                                                                                                         -1)]
    b = 2 * k
    q = len(round_)
    for i in range(q):
        j = (i + 1) % q
        tris += [(b + i, b + j, b + q + i), (b + j, b + q + j, b + q + i)]
        smooth += [0, 0]
    f.add("steel", np.vstack([top, low, top[round_], low[round_]]), tris, np.array(smooth))
    # The socket, forged into the blade, with its strap and rivets; the shoulders are turned back for the boot
    f.tube("steel", [(-0.34, 0, 0.12), (0.0, 0, 0.13), (0.3, 0, 0.07), (0.62, 0, 0.0)], [0.155, 0.15, 0.1, 0.02], 14)
    for s in (-1, 1):
        f.tube("steel", curve([(0.0, s * 0.15, 0.13), (0.0, s * 0.34, 0.2), (0.05, s * 0.6, 0.27)], 8), [0.05, 0.06, 0.05], 8)
    f.tube("steel", [(0.0, 0, 0.09), (0.3, 0, 0.0), (0.72, 0, -0.055), (0.98, 0, -0.045)], [0.13, 0.12, 0.075, 0.015], 12)
    f.rivets("iron", [(-0.24, 0, 0.27), (-0.06, 0, 0.275)], 0.05)
    with f.frame(aim((-0.34, 0, 0.12), (1, 0, 0))):
        f.lathe("leather", [(0.14, -0.14), (0.21, -0.12), (0.21, 0.08), (0.16, 0.1)], 16)
        f.lathe("brass", [(0.17, 0.08), (0.2, 0.09), (0.2, 0.15), (0.16, 0.16)], 16)


def blade(wrist, pitch, swing, roll):
    """The frame of a hand: x along the blade."""
    return move(*wrist) @ turn("z", swing + 180) @ turn("y", -pitch) @ turn("x", roll) @ move(0.34, 0, -0.12)


# ---------------------------------------------------------------------------------------------------------------------
# The miner
# ---------------------------------------------------------------------------------------------------------------------
BODY = [(0.2, -0.5), (0.6, -0.42), (0.86, -0.1), (0.98, 0.35), (1.0, 0.8), (0.95, 1.2), (0.85, 1.6), (0.68, 1.92), (0.5, 2.12)]
UPPER, FORE = 0.92, 0.95


def round_body(z):
    q = np.array(BODY)
    return np.interp(z, q[:, 1], q[:, 0])


def coat(f):
    """His waistcoat: a shell about the trunk, closed in front with three buttons and open above them."""
    n, m = 18, 30
    zs = np.linspace(-0.25, 1.98, n)
    slit = lambda z: 0.015 + 0.72 * np.clip((z - 1.02) / 0.95, 0, 1) ** 0.8
    rows = []
    for z in zs:
        r = round_body(z) + 0.035
        a = np.linspace(slit(z), TAU - slit(z), m)
        rows.append(np.stack([-np.cos(a) * r, -np.sin(a) * r, np.full(m, z)], 1))
    tris = [t for i in range(n - 1) for j in range(m - 1) for a in (i * m + j,) for t in ((a, a + m, a + 1), (a + 1, a + m, a + m + 1))]
    f.add("tweed", np.vstack(rows), tris, True)
    front = lambda s, z, out=0.05: v(-math.cos(slit(z)) * (round_body(z) + out), -s * math.sin(slit(z)) * (round_body(z) + out), z)
    for s in (1, -1):
        f.tube("tweed2", curve([front(s, z) for z in np.linspace(-0.2, 1.96, 12)], 30), 0.035, 8)
    for z in (0.62, 0.86, 1.08):
        with f.frame(aim(front(1, z, 0.06) + v(0, -0.07, 0), (-1, -0.1, 0))):
            f.lathe("gilt", [(0.075, -0.02), (0.075, 0.02), (0.05, 0.04), (0, 0.04)], 14)
    # The watch chain, from a button to the pocket
    on = lambda a, z, out: v(-math.cos(a) * (round_body(z) + out), -math.sin(a) * (round_body(z) + out), z)
    f.tube("gilt", curve([on(0.1, 0.86, 0.07), on(0.34, 0.7, 0.07), on(0.66, 0.74, 0.07), on(0.88, 0.9, 0.06)], 24), 0.028, 8)
    with f.frame(aim(on(0.95, 0.9, 0.045), (-math.cos(0.95), -math.sin(0.95), 0))):
        f.block("tweed2", (0.07, 0.42, 0.03), bevel=0.01)


def candle(f, long, r=0.075):
    """Tallow, hanging or standing: z runs to the wick."""
    f.lathe("tallow", [(r * 0.9, 0), (r, 0.03), (r, long * 0.9), (r * 0.6, long), (0, long)], 14)
    f.rod("ink", (0, 0, long - 0.01), (0, 0, long + 0.07), 0.014, segs=6)


def head(f, p):
    """Looks along -x; the middle of the skull is the origin."""
    up = p["sniff"]
    tip = v(-1.62, 0, -0.26 + up)
    f.tube("fur", curve([(0.72, 0, -0.12), (0.4, 0, 0.0), (-0.12, 0, 0.03), (-0.62, 0, -0.06), (-1.02, 0, -0.17 + 0.25 * up),
                         (-1.3, 0, -0.23 + 0.6 * up)], 32), [0.4, 0.68, 0.7, 0.52, 0.33, 0.24], 26)
    f.tube("snout", curve([(-1.24, 0, -0.22 + 0.55 * up), (-1.42, 0, -0.25 + 0.8 * up), tip], 10), [0.25, 0.225, 0.17], 20)
    f.ball("nose", tip + v(-0.06, 0, 0.03), (0.2, 0.21, 0.2), 20)
    # The jaw
    with f.frame(move(-0.42, 0, -0.42), turn("y", -p["gape"])):
        f.tube("snout", curve([(0.1, 0, -0.02), (-0.3, 0, -0.04), (-0.72, 0, 0.0)], 12), [0.26, 0.21, 0.07], 16, flat=1.0)
        f.ball("maw", (-0.2, 0, 0.08), (0.42, 0.16, 0.08), 14)
    for s in (-1, 1):
        f.block("tallow", (0.05, 0.09, 0.17), (-1.02, s * 0.05, -0.5 + 0.25 * up), 0.02)
    # Whiskers
    for s in (-1, 1):
        for k in range(3):
            a = v(-1.18, s * 0.2, -0.24 + 0.4 * up)
            d = v(-0.28 + 0.1 * k, s * 0.62, 0.26 - 0.26 * k + p["whisk"])
            f.tube("thread", curve([a, a + d * 0.6 + v(0, 0, 0.06), a + d], 8), [0.03, 0.026, 0.012], 6)
    # Spectacles: thick lenses that make his small eyes large
    with f.frame(move(-0.28 * p["specs"], 0, -0.12 * p["specs"]), turn("y", 10 * p["specs"])):
        r = 0.29
        for s in (-1, 1):
            eye = aim((-0.66, s * 0.33, 0.3), (-1, s * 0.62, 0.22))
            with f.frame(eye):
                f.ring("brass", r, 0.05, segs=30, thin=10)
                f.lathe("lens", [(r, -0.04), (r, 0.0), (r * 0.6, 0.045), (0, 0.06)], 26)
                b, a = p["gaze"]
                with f.frame(move(b, a * s, 0.055)):
                    f.lathe("ink", [(0.125, -0.03), (0.125, 0.005), (0.08, 0.02), (0, 0.025)], 18)
                    f.ball("paper", (0.045, 0.04, 0.02), (0.035, 0.035, 0.015), 8)
                # The lid comes down like a blind
                h = max(-0.96, min(0.96, 1 - 2 * p["lids"]))
                q = np.linspace(math.asin(h), math.pi - math.asin(h), 15)
                f.plate("fur2", np.stack([np.sin(q), np.cos(q)], 1) * (r - 0.01), 0.03, 0.085)
                # Brows
                with f.frame(move(r + 0.1, 0, 0.05), turn("z", s * p["brow"])):
                    f.tube("fur2", curve([(-0.03, -0.24, 0), (0.05, 0, 0.02), (-0.03, 0.24, 0)], 9), [0.03, 0.075, 0.03], 8)
            a = at(eye, 0.05, s * r if s > 0 else -r, 0)
            f.tube("brass", curve([at(eye, 0.03, s * r, 0), (-0.2, s * 0.68, 0.32), (0.18, s * 0.7, 0.24)], 10), 0.03, 8)
        f.tube("brass", curve([(-0.8, -0.1, 0.36), (-0.86, 0, 0.42), (-0.8, 0.1, 0.36)], 9), 0.035, 8)


def hat(f):
    """A hat of felt and resin, as hard as a kettle; the candle is stuck to it with a lump of clay. The origin is the middle of its brim."""
    f.lathe("felt", [(0.6, -0.02), (0.88, -0.09), (0.93, -0.06), (0.9, -0.01), (0.66, 0.06), (0.63, 0.24), (0.55, 0.43), (0.38, 0.55), (0.1, 0.59)],
            36, crease=50)
    f.lathe("band", [(0.67, 0.06), (0.665, 0.17), (0.64, 0.17)], 36, crease=80)
    f.ball("felt", (0, 0, 0.58), (0.14, 0.14, 0.05), 12)
    f.ball("clay", (-0.6, 0, 0.2), (0.17, 0.2, 0.16), 14)
    with f.frame(move(-0.66, 0, 0.22)):
        candle(f, 0.42, 0.09)
        f.tube("tallow", [(-0.085, -0.03, 0.4), (-0.095, -0.035, 0.28), (-0.095, -0.03, 0.2)], [0.025, 0.03, 0.035], 8)


WICK = (-0.66, 0, 0.7)


def flame(f, spot, p):
    """It stands upright, whatever becomes of the hat."""
    big = max(p["flame"], NONE)
    x, y = p["flick"]
    with f.frame(move(*spot), scale(big)):
        way = curve([(0, 0, -0.03), (0, 0, 0.1), (x * 0.4, y * 0.4, 0.24), (x, y, 0.42)], 12)
        f.tube("fire", way, [0.03, 0.1, 0.075, 0.008], 14)
        with f.frame(move(-0.03, -0.03, 0.02)):
            f.tube("glow", way * v(0.6, 0.6, 0.55), [0.02, 0.062, 0.05, 0.008], 10)


def kerchief(f, p):
    """Red with white dots, and knotted on the side that is seen."""
    way = [(-math.cos(a) * 0.62, -math.sin(a) * 0.62, 0.05 * math.cos(a) - 0.05) for a in np.linspace(0, TAU, 33)]
    f.tube("lake", way, [0.17 + 0.02 * math.sin(6 * i) for i in range(33)], 14, up=(0, 0, 1), caps=False)
    for i in range(12):
        a = i / 12 * TAU + 0.12
        up = (0.6, -0.15, 0.25)[i % 3]
        d = v(-math.cos(a) * math.cos(up), -math.sin(a) * math.cos(up), math.sin(up))
        with f.frame(aim(v(-math.cos(a) * 0.62, -math.sin(a) * 0.62, 0.05 * math.cos(a) - 0.05) + d * 0.172, d)):
            f.lathe("paper", [(0.04, -0.01), (0.04, 0.012), (0, 0.012)], 10)
    a = 0.55
    with f.frame(aim((-math.cos(a) * 0.76, -math.sin(a) * 0.76, -0.08), (-math.cos(a), -math.sin(a), 0.0))):
        f.ball("lake", (0, 0, 0.02), (0.13, 0.15, 0.11), 14)
        for s, long in ((-1, 0.62), (1, 0.5)):
            with f.frame(turn("z", 180 + s * 24 + p["scarf"]), turn("y", 12)):
                f.plate("lake", [(0.05, -0.05), (long * 0.5, -0.15), (long, -0.2), (long * 0.94, 0.02), (long * 1.06, 0.17), (long * 0.5, 0.12),
                                 (0.05, 0.05)], 0.05)


def arm(f, s, shoulder, spec, trunk, hand):
    """A sleeve rolled up over a short, thick forearm."""
    wrist = shoulder + v(*spec[:3])
    d = wrist - shoulder
    n = np.linalg.norm(d)
    if n > (UPPER + FORE) * 0.995:
        wrist = shoulder + d * (UPPER + FORE) * 0.995 / n
    e = bent(shoulder, wrist, UPPER, FORE, trunk[:3, :3] @ v(0.75, s * 1.0, -0.6))
    g = unit(wrist - e)
    f.tube("shirt", curve([shoulder, (shoulder + e) / 2, e, e + g * 0.2], 22), [0.36, 0.33, 0.31, 0.3], 18)
    f.tube("shirt", [e + g * 0.1, e + g * 0.17, e + g * 0.27, e + g * 0.31], [0.3, 0.36, 0.36, 0.3], 18)
    f.tube("fur", [e + g * 0.2, e + g * 0.45, wrist - g * 0.06], [0.25, 0.27, 0.19], 18)
    with f.frame(blade(wrist, *spec[3:])):
        hand(f)


def leg(f, s, kick):
    # They fold when the floor is near
    hip, down = at(f.at, 0.1, s * 0.42, -0.2), f.at @ turn("y", -kick) @ v(0, 0, -1, 0)
    room = min(1.0, max((hip[2] - 0.05) / (-0.86 * down[2]), 0.05)) if down[2] < -0.02 else 1.0
    with f.frame(move(0.1, s * 0.42, -0.2), turn("y", -kick), scale(1, 1, room)):
        f.tube("trousers", curve([(0, 0, 0.1), (-0.06, 0, -0.3), (0.02, 0, -0.62)], 10), [0.34, 0.31, 0.24], 16)
        f.tube("leather2", curve([(0.02, 0, -0.55), (0.02, 0, -0.8), (-0.06, 0, -0.9)], 8), [0.21, 0.2, 0.17], 14)
        f.ball("leather2", (-0.18, 0, -0.88), (0.32, 0.2, 0.15), 16)
        f.block("ink", (0.6, 0.34, 0.06), (-0.16, 0, -1.02), 0.02)


def bones(p):
    """The frames he hangs on: how much of him there is, his trunk and his skull."""
    x, y, z = p["hips"]
    trunk = move(x, y, z) @ turn("z", p["twist"]) @ turn("y", -p["lean"]) @ scale(1, 1, p["tall"])
    # In the dive he looks ahead and not at the floor
    nod = p["nod"] - 0.75 * max(p["lean"] - 40, 0)
    skull = move(*at(trunk, -0.2, 0, 2.62)) @ turn("z", p["twist"] + p["look"]) @ turn("y", nod) @ turn("x", p["tilt"])
    return move(x, y, z) @ scale(p["size"]) @ move(-x, -y, -z), trunk, skull


def brim(p, small, skull):
    """The frame of the hat: on his head, or wherever it has gone."""
    hop, slip, side = p["hat"]
    on = small @ skull @ move(0.14, 0, 0.56 + hop) @ turn("y", 9 - slip) @ turn("x", side)
    t, x, y, z, a, b = p["lie"]
    if t > 0:
        lies = move(x, y, z) @ turn("z", p["twist"]) @ turn("y", -a) @ turn("x", b)
        way = mix(on[:3, :3] / p["size"], lies[:3, :3], t) * (p["size"] + (1 - p["size"]) * t)
        on, on[:3, :3] = move(*(on[:3, 3] + (lies[:3, 3] - on[:3, 3]) * t)), way
    return on


def shoulder(trunk, s):
    return at(trunk, -0.08, s * 0.74, 1.62)


def bulk(p):
    """What pushes the lumps aside, as rounded bars: trunk, head and the two shovels."""
    small, trunk, skull = bones(p)
    k = p["size"] * p["bulk"]
    bars = [(at(trunk, 0, 0, 0), at(trunk, 0, 0, 1.7), 0.9), (at(skull, 0.1, 0, 0), at(skull, -1.3, 0, -0.2), 0.5)]
    for s, spec in ((1, p["far"]), (-1, p["near"])):
        w = shoulder(trunk, s) + v(*spec[:3])
        bars.append((w, at(blade(w, *spec[3:]), 0.9, 0, 0.1), 0.3))
    # Nothing comes to lie before his face
    eye = at(skull, -0.6, 0, 0)
    bars.append((eye, eye + SHEET[:3, 2] * 2.6, 0.62 if p["bulk"] > 0.95 else NONE))
    bars = [(at(small, *a), at(small, *b), r * k) for a, b, r in bars]
    crown = at(brim(p, small, skull), 0, 0, 0.45)
    return [*bars, (crown, crown + SHEET[:3, 2] * 1.5, 0.52)]  # nor before his hat


def mole(shape, hand, **pose):
    p = {**REST, **pose}
    f = Foe()
    heap(f, shape, p)
    small, trunk, skull = bones(p)
    with f.frame(small), f.frame(trunk):
        f.lathe("shirt", BODY, 34)
        f.lathe("trousers", [(r + 0.02, z) for r, z in BODY[:4]], 30)
        f.tube("fur", curve([(0.8, 0, -0.2), (1.1, 0, -0.1), (1.35, 0, 0.08)], 8), [0.13, 0.1, 0.03], 10)
        with f.frame(aim((0.62, -0.62, -0.02), (1, -1, -0.35))):
            f.block("patch", (0.36, 0.34, 0.05), bevel=0.02)
        for s in (-1, 1):
            leg(f, s, p["legs"][s > 0])
        coat(f)
        with f.frame(move(-0.05, 0, 2.02), turn("y", -6)):
            kerchief(f, p)
        # Spare candles hang by their wicks
        with f.frame(move(-0.7, -0.8, 1.42), turn("z", 50), turn("y", 180 + p["lean"])):
            for k in (-1, 1):
                with f.frame(turn("x", 9 * k), move(0, 0.05 * k, 0.1)):
                    f.rod("thread", (0, 0, -0.1), (0, 0, 0.02), 0.014, segs=6)
                    f.lathe("tallow", [(0.03, 0), (0.07, 0.05), (0.07, 0.44), (0, 0.44)], 12)
    with f.frame(small):
        for s, spec in ((1, p["far"]), (-1, p["near"])):
            arm(f, s, shoulder(trunk, s), spec, trunk, hand)
        with f.frame(skull):
            head(f, p)
    on = brim(p, small, skull)
    with f.frame(on):
        hat(f)
    flame(f, at(on, *WICK), p)
    shovelful(f, shape, p)
    for k, (age, big) in enumerate(p["smoke"]):
        wisp(f, SHEET, drift(SHEET, at(on, *WICK), 0.1 * age + 0.12 * k, 0.1 + 0.75 * age), big, age, seed=k + 2, lean=60)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def wave(i, late=0.0, turns=1):
    return math.sin((i / 24 * turns) * TAU - late)


def idle(i):
    """Three lumps roll down on his shovel, one after the other, and he puts them back. Meanwhile he sniffs, twice."""
    x, y, z = REST["hips"]
    a = REST["near"]
    t = keys(i, dict(
        go0=[(1, 0), (5, 1), (15, 1), (18, 0)], go1=[(3, 0), (7, 1), (15.6, 1), (18.6, 0)], go2=[(5, 0), (9, 1), (16.2, 1), (19.2, 0)],
        lift=[(0, 0), (5, 0), (6, -0.07), (7, -0.03), (8, -0.09), (9, -0.05), (10, -0.12), (15, 1), (17, 1.05), (22, 0), (24, 0)],
        tip=[(0, 0), (13, 0), (14.4, -0.25), (16, 1), (17.5, 0.8), (21, 0), (24, 0)],
        up=[(0, 0), (11, 0), (12.5, 1), (13.5, 0.3), (15, 1), (18, 0), (24, 0)], lids=[(0, 0.3), (19, 0.3), (20.5, 1), (22, 0.3), (24, 0.3)],
    ))
    go = [t["go0"], t["go1"], t["go2"]]
    return dict(
        clip=("idle", i), hips=(x, y, z + 0.02 * wave(i)), nod=REST["nod"] + 0.8 * wave(i, 0.8) + 2.5 * t["up"], sniff=0.07 * t["up"],
        whisk=(0.05 * wave(i, 0, 2) + 0.1) * t["up"],
        near=(a[0] + 0.24 * t["lift"], a[1] + 0.1 * t["lift"], a[2] + 0.5 * t["lift"], a[3] + 12 * t["lift"] + 26 * t["tip"], a[4],
              a[5] - 10 * t["lift"]),
        far=(*REST["far"][:3], REST["far"][3] + 1.6 * wave(i, 1.0), *REST["far"][4:]),
        loose=tuple((g, (0.2 if i < 12 else 0.5) * math.sin(math.pi * g) + 0.1 * abs(math.sin(2 * math.pi * g))) for g in go),
        lids=t["lids"], flick=(0.03 * wave(i, 0, 2), 0.015 * wave(i, 1, 3)), flame=1 + 0.05 * wave(i, 0.5, 3), scarf=1.5 * wave(i, 1.4),
    )


START = {**REST, **idle(0)}
EDGE = (-3.4, 2.05)  # how far a lump may roll to the left and to the right, as seen
CROWN = at(bones(START)[2] @ move(0.14, 0, 0.56), 0, 0, 0)  # where the hat is at rest


def act(clip, i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed), "clip": (clip, i)}


ROUND = (-0.95, -1.4, -0.25, 48.0, 56.0, 0.0)  # the near shovel on its way up: round in front of him and not across his face


def hit(i):
    """He ducks from under his hat, which stays where it was with the candle burning, and the heap slumps round him; then up into it again."""
    x, y, z = START["hips"]
    cx, cy, cz = CROWN
    duck = dict(hips=(x + 0.24, y, z - 0.62), tall=0.72, lean=-9.0, nod=-16.0, look=16.0, tilt=8.0, near=(-0.7, -1.3, 0.7, 102.0, 14.0, 0.0),
                far=(-1.0, 1.0, 1.1, 84.0, -14.0, 38.0), gape=26.0, lids=0.9, brow=-22.0, specs=0.5, whisk=0.3, lie=(1.0, cx, cy, cz + 0.06, 9.0,
                                                                                                                     0.0))
    low = dict(hips=(x + 0.18, y, z - 0.7), tall=0.7, lean=-2.0, nod=-6.0, look=12.0, tilt=-4.0, near=(-0.75, -1.3, 0.35, 92.0, 24.0, 0.0),
               far=(-1.2, 0.9, 0.9, 70.0, -8.0, 38.0), gape=16.0, lids=0.05, brow=-26.0, specs=0.6, whisk=0.1, lie=(1.0, cx, cy, cz + 0.02, 9.0, 0.0))
    peep = dict(hips=(x + 0.04, y, z - 0.2), tall=0.95, lean=7.0, nod=8.0, look=6.0, tilt=0.0, gape=6.0, lids=0.2, brow=4.0, specs=0.2,
                lie=(0.0, cx, cy, cz, 9.0, 0.0), hat=(0.0, 6.0, 0.0))
    return act("hit", i, [(0, dict(lie=(0.0, cx, cy, cz, 9.0, 0.0))), (1, duck), (3, low), (5, peep), (7, dict(lie=(0.0, cx, cy, cz, 9.0, 0.0)))],
               flick=(START["flick"][0] + (0, 0.14, -0.1, 0.07, -0.04, 0.02, 0, 0)[i], START["flick"][1]))


def strike(i):
    """Up, over and in; his hat runs across the heap like a fin, and he comes up in front with a shovelful for the hero."""
    x, y, z = START["hips"]
    up = dict(hips=(x + 0.12, y, z + 0.28), lean=-12.0, nod=14.0, near=(-0.55, -1.15, 0.8, 112.0, 6.0, 0.0), far=(-1.0, 0.7, 1.1, 60.0, 0.0, 38.0),
              gape=22.0, lids=0.1, brow=20.0)
    over = dict(hips=(x + 0.1, y, z + 1.4), lean=88.0, nod=-4.0, near=(-0.7, -1.2, -0.8, -62.0, 10.0, 0.0), far=(-1.5, 0.4, -0.5, -34.0, 0.0, 0.0),
                gape=6.0, legs=(-25.0, 15.0), brow=20.0)
    into = dict(hips=(x + 0.12, y, z + 1.1), lean=138.0, nod=30.0, near=(-1.2, -0.4, -0.6, -24.0, 0.0, 0.0), far=(-1.2, 0.4, -0.6, -24.0, 0.0, 0.0),
                legs=(-40.0, 30.0), size=0.64, bulk=0.62, lie=(1.0, -0.75, -0.3, 2.35, -8.0, 0.0))
    under = dict(hips=(-0.2, 0.5, 0.6), lean=70.0, near=(-1.4, -0.4, 0.2, 0.0, 0.0, 0.0), far=(-1.4, 0.4, 0.2, 0.0, 0.0, 0.0), size=0.16, bulk=4.4,
                 legs=(0.0, 0.0), lie=(1.0, -1.15, -0.4, 1.75, 6.0, 0.0))
    nearer = {**under, "hips": (-0.9, 0.3, 0.6), "bulk": 4.8, "lie": (1.0, -1.75, -0.45, 1.75, 14.0, 6.0)}
    burst = dict(hips=(-0.2, y, 0.66), lean=40.0, nod=12.0, near=(-1.6, -0.7, -0.35, -4.0, 6.0, 20.0), far=(-1.05, 0.5, 1.0, 74.0, 0.0, 38.0),
                 gape=28.0, lids=0.02, brow=24.0, lie=(0.0, -1.75, -0.45, 1.75, 14.0, 6.0))
    on = dict(hips=(-0.32, y, 0.62), lean=46.0, nod=8.0, near=(-1.5, -0.8, -0.6, -12.0, 8.0, 14.0), far=(-1.36, 0.5, 0.42, 20.0, 0.0, 38.0),
              gape=16.0, lids=0.15, brow=20.0, lie=(0.0, -1.75, -0.45, 1.75, 14.0, 6.0))
    none = dict(lie=(0.0, x, y, 3.0, 0.0, 0.0))
    p = act("strike", i, [(0, none), (2, {**none, **up}), (3, {**none, **over}), (4, into), (5, under), (6, nearer), (7, burst), (9, on),
                          (13, {**none, "lie": on["lie"]})],
               shot=float(i - 6) if 6 < i < 10 else 0.0, flick=START["flick"] if i in (0, 13) else (0.22 if 3 <= i <= 7 else 0.05, 0.0))
    return {**p, "near": ROUND} if i == 1 else p


def fall(i):
    """The heap gives way under him. He rows with both shovels, goes down with his eyes open, and the hat is left; then the candle goes out."""
    x, y, z = START["hips"]
    cx, cy, cz = CROWN
    top = 2.3  # of the heap once it has closed over him
    none = dict(lie=(0.0, cx, cy, cz, 9.0, 0.0))
    jolt = dict(hips=(x + 0.12, y, z + 0.06), lean=-9.0, nod=14.0, near=(-0.55, -1.2, 0.75, 110.0, 10.0, 0.0), far=(-1.1, 1.0, 1.0, 70.0, -8.0, 38.0),
                gape=26.0, lids=0.0, brow=-24.0, specs=0.3, hat=(0.14, -4.0, 0.0), **none)
    sag = dict(hips=(x + 0.06, y, z - 0.45), tall=0.86, lean=8.0, nod=-8.0, look=16.0, near=(-0.6, -1.4, 0.1, 100.0, 40.0, 0.0),
               far=(-1.0, 1.0, 1.3, 86.0, -8.0, 38.0), gape=10.0, lids=0.0, brow=-28.0, specs=0.5, bulk=0.9, **none)
    row = dict(hips=(x + 0.02, y, z - 0.68), tall=0.62, lean=2.0, nod=10.0, look=20.0, near=(-0.45, -1.1, 1.0, 112.0, 6.0, 0.0),
               far=(-1.3, 0.8, 0.6, 40.0, -8.0, 38.0), gape=22.0, lids=0.0, brow=-30.0, specs=0.6, bulk=0.62, **none)
    neck = dict(hips=(x, y, 0.48), tall=0.36, lean=0.0, nod=18.0, look=22.0, near=(-0.3, -0.9, 1.2, 100.0, 6.0, 0.0),
                far=(-0.9, 0.8, 1.2, 84.0, -8.0, 38.0), gape=8.0, lids=0.1, brow=-30.0, specs=0.7, bulk=0.4, size=0.9, **none)
    gone = dict(hips=(x, y, 0.4), tall=0.3, lean=0.0, nod=10.0, look=22.0, near=(-0.5, -0.5, -0.8, 60.0, 0.0, 0.0),
                far=(-0.5, 0.5, -0.8, 60.0, 0.0, 0.0), size=0.3, bulk=0.2, lids=0.6, lie=(1.0, cx, cy - 0.1, top + 0.1, -6.0, -10.0))
    last = {**gone, "hips": (x, y, 0.42), "size": 0.5, "near": (-0.6, -0.7, 0.35, 88.0, 0.0, 0.0), "far": (-0.7, 0.7, 0.35, 84.0, 0.0, 0.0)}
    still = {**gone, "lie": (1.0, cx, cy - 0.1, top, 16.0, 14.0)}
    end = {**gone, "lie": (1.0, cx, cy - 0.1, top, 12.0, 10.0)}
    burn = (1, 1, 1, 1, 1, 1, 1, 1, 0.95, 0.9, 1.0, 0.7, 0.45, NONE, NONE, NONE)[i]
    smoke = tuple((max(i - k, 0) * 0.16, big * (i > k)) for k, big in ((12, 0.5), (13, 0.36)))
    p = act("fall", i, [(0, none), (2, jolt), (4, sag), (6, row), (8, neck), (9, last), (10, gone), (12, still), (14, end), (15, end)],
            flame=burn if i else START["flame"], smoke=smoke, flick=(START["flick"][0] + 0.16 * math.sin(i * 1.7), START["flick"][1]))
    return {**p, "near": ROUND} if i == 1 else p


CLIPS = {"hit": (hit, 8, 50), "strike": (strike, 14, 50), "fall": (fall, 16, 60)}
HOME = {"hit": 4, "strike": 9}
DRAWN, PULL = {"fall": (5, 12)}, 55.0  # while he goes down, the lumps come after him
JOLT = {"hit": 7.5, "fall": 2.6}  # a blow that goes through the whole heap: how fast the lumps hop


# What lies in the heap: five shades of it, the pen, what is seen between the lumps, and how much is hatched. Nothing else sets one mole apart
# from the next
HEAPS = {
    "coal": ([(94, 109, 160), (82, 95, 145), (112, 129, 182), (74, 86, 134), (90, 104, 158)], (26, 30, 58), (62, 68, 104), 0.42),
    "sulphur": ([(255, 222, 84), (246, 204, 66), (255, 234, 118), (232, 184, 58), (250, 214, 76)], (92, 56, 10), (150, 104, 40), 0.55),
}


def stuffs(name):
    """What a mole is made of who lives in this heap."""
    shades, ink, dark, hatch = HEAPS[name]
    return {
        **{f"heap{i}": stuff(c, ink, 1.0, hatch) for i, c in enumerate(shades)},
        "heapdark": stuff(dark, ink, 1.0, 0.7, 0.8),
        "fur": stuff((126, 84, 82), (34, 14, 22), 1.0, 0.6),
        "fur2": stuff((172, 122, 104), (56, 26, 24), 1.0, 0.45),
        "snout": stuff((238, 158, 136), (96, 36, 32), 1.0, 0.3),
        "nose": stuff((236, 58, 48), (84, 8, 14), 1.0, 0.2),
        "lens": stuff((255, 250, 224), (70, 56, 52), 0.6, 0.0, 0.8),
        "shirt": stuff((250, 238, 208), (86, 62, 48), 0.8, 0.4),
        "leather2": stuff((206, 128, 84), (64, 30, 18), 1.0, 0.5),
        "patch": stuff((206, 150, 84), (84, 48, 20), 1.0, 0.4),
        "tweed": stuff((112, 150, 98), (28, 44, 22), 1.0, 0.6),
        "tweed2": stuff((86, 112, 74), (22, 36, 18), 1.0, 0.5),
        "trousers": stuff((140, 124, 158), (34, 26, 46), 1.0, 0.6),
        "felt": stuff((226, 178, 112), (84, 48, 20), 1.0, 0.5),
        "band": stuff((120, 66, 44), (44, 18, 12), 1.0, 0.4),
        "clay": stuff((176, 132, 104), (62, 36, 24), 1.0, 0.4),
        "tallow": stuff((255, 244, 210), (104, 76, 44), 0.7, 0.15, 0.8),
    }


def entry(name, shape=lump, hand=spade):
    return dict(make=functools.partial(mole, shape, hand), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(104, 10, 8),
                stuffs=stuffs(name), **VIEW)


FOES = {
    "mole": entry("coal"),
    "mole_sulphur": entry("sulphur"),
}
