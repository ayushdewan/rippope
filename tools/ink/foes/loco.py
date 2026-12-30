"""The tank engine from under the viaduct, reared up like a bull. The smokebox door is its face and the firebars are its teeth, the pipes that
bring steam to the cylinders are its horns, and its buffers, at the ends of long pistons, are its fists.
"""

from __future__ import annotations

import math

import numpy as np

from kit import TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp

UPRIGHT = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet's x and y become x and z

# How it stands. Angles in degrees, lengths as in the model; everything that moves is in here.
REST = dict(
    roll=0.0,  # how far it has rolled toward the hero
    sink=0.0,  # how far the springs are pressed down
    rear=20.0,  # the whole body turned up about the hind axle
    arch=0.0,  # the back humped (+) or stretched (-)
    nod=8.0,  # the head turned down
    look=22.0,  # and toward the viewer
    jaw=56.0,
    wheel=20.0,  # the driving wheels
    near=(46.0, -22.0, 0.0),  # upper arm (90 hangs down), forearm (+ bends up), and how far its piston is out
    far=(-14.0, -40.0, 0.05),
    tail=0.0,
    stack=0.0,  # the chimney leaning over
    fire=1.0,
    lamp=1.0,  # the eyes; below a half they are out
    flame=0.0,  # 0..1, once around
    puffs=(),  # steam: (where from, age 0..1, size), see PUFFS
    slam=0.0,  # the stars that the fists strike from the floor
)
PUFFS = 9  # there are always so many, most of them too small to see

VIEW = dict(yaw=36, raised=8, room=(26, 40, 8))
SHEET = facing(VIEW["yaw"], VIEW["raised"])
EDGE = (-3.95, 4.1, 7.95)
HIP, SHOULDER = v(1.75, 0, 1.75), v(-0.1, 0, 2.55)
DRIVER, LEADER = 1.2, 0.8


def dish(f, mat, r, depth, lo, hi, t=0.07, n=26):
    """The part of a round, domed door between two level cuts. It faces along z, and x is up."""
    pts, tri = [], []
    m = n + 1
    for back in (0, 1):
        for i in range(m):
            x = lo + (hi - lo) * i / n
            w = math.sqrt(max(r * r - x * x, 0.0))
            for j in range(m):
                y = w * (2 * j / n - 1)
                q = min((x * x + y * y) / (r * r), 1.0)
                pts.append((x, y, depth * (1 - q**1.3) - back * t))
    k = m * m
    for i in range(n):
        for j in range(n):
            a, b, c, d = i * m + j, (i + 1) * m + j, i * m + j + 1, (i + 1) * m + j + 1
            tri += [(a, b, c), (b, d, c), (a + k, c + k, b + k), (b + k, c + k, d + k)]
    part = f.add(mat, pts, tri, True)
    edge = [(0, j) for j in range(m)] + [(i, n) for i in range(1, m)] + [(n, j) for j in range(n - 1, -1, -1)] + [(i, 0) for i in range(n - 1, 0, -1)]
    q = [pts[i * m + j] for i, j in edge] + [pts[k + i * m + j] for i, j in edge]
    e = len(edge)
    f.add(mat, q, [t for i in range(e) for t in ((i, i + e, (i + 1) % e), ((i + 1) % e, i + e, (i + 1) % e + e))], False, part)
    return lambda x, y: depth * (1 - min((x * x + y * y) / (r * r), 1.0) ** 1.3)


def driver(f, r, spokes, pin, weight=True):
    """A driving wheel about z, its outer side up: tire, spokes, the boss of the crank at `pin` from the middle, and the counterweight."""
    f.lathe("steel", [(r * 0.89, -0.12), (r * 1.0, -0.12), (r, 0.1), (r * 0.89, 0.12), (r * 0.89, -0.12)], 44, crease=30)
    f.lathe("lake", [(r * 0.76, -0.09), (r * 0.895, -0.09), (r * 0.895, 0.09), (r * 0.76, 0.09), (r * 0.76, -0.09)], 44, crease=30)
    for i in range(spokes):
        with f.frame(turn("z", 360 / spokes * (i + 0.5))):
            f.beam("lake", (r * 0.16, 0, 0), (r * 0.8, 0, 0), 0.115, 0.1, taper=0.72)
    f.lathe("lake", [(0, -0.1), (r * 0.27, -0.1), (r * 0.27, 0.12), (0, 0.12)], 20)
    f.beam("lake", (0, 0, 0.06), (pin, 0, 0.06), 0.27, 0.16, bevel=0.03)
    if weight:
        a = np.radians(np.linspace(136, 224, 13))
        rim = [(r * 0.8 * math.cos(q), r * 0.8 * math.sin(q)) for q in a]
        f.plate("lake", rim + [(r * 0.52 * math.cos(q), r * 0.52 * math.sin(q)) for q in a[::-1]], 0.15)
    f.lathe("brass", [(0, 0.12), (r * 0.15, 0.12), (r * 0.15, 0.2), (r * 0.1, 0.24), (0, 0.24)], 16)


def rod_between(f, mat, a, b, w=0.17, eye=0.17, t=0.09):
    """A fluted rod with an eye at each end, in the x-z plane."""
    a, b = v(*a), v(*b)
    f.beam(mat, a, b, t, w, up=np.cross(unit(b - a), (0, 1, 0)), bevel=0.02)
    for q in (a, b):
        with f.frame(move(*q), turn("x", 90)):
            f.lathe(mat, [(0, -t * 0.7), (eye, -t * 0.7), (eye, t * 0.8), (0, t * 0.8)], 18)
            f.lathe("brass", [(0, t * 0.8), (eye * 0.55, t * 0.8), (eye * 0.45, t * 1.5), (0, t * 1.5)], 12)


def cylinder(f):
    """The upper arm: a steam cylinder, lagged and banded."""
    f.lathe("black", [(0, 0.1), (0.24, 0.1), (0.33, 0.18), (0.33, 0.92), (0.24, 1.0), (0, 1.0)], 22)
    for z in (0.2, 0.9):
        f.lathe("brass", [(0.33, z - 0.06), (0.375, z - 0.06), (0.375, z + 0.06), (0.33, z + 0.06)], 22)


def buffer(f):
    """The forearm and the fist: a stock on its flange, the spring around the shank, and the head that has met a thousand others."""
    f.lathe("lake", [(0, 0.0), (0.26, 0.05), (0.3, 0.3), (0.42, 0.4), (0.42, 0.5), (0.34, 0.54), (0.3, 0.8), (0, 0.8)], 24)
    f.rivets("brass", [(0.36 * math.cos(a), 0.36 * math.sin(a), 0.5) for a in np.arange(6) / 6 * TAU], 0.05)
    f.rod("steel", (0, 0, 0.78), (0, 0, 1.1), 0.17)
    t = np.linspace(0, 1, 60)
    f.tube("iron", np.stack([0.23 * np.cos(t * TAU * 2.5), 0.23 * np.sin(t * TAU * 2.5), 0.82 + t * 0.2], 1), 0.045, 8)
    f.lathe("steel", [(0, 1.02), (0.4, 1.02), (0.68, 1.14), (0.72, 1.22), (0.68, 1.31), (0.4, 1.4), (0, 1.44)], 32, crease=42)


def bones(p):
    """Where the joints are for a pose: frames of the body and of everything that hangs on it."""
    body = move(-p["roll"], 0, -p["sink"]) @ move(*HIP) @ turn("y", p["rear"]) @ move(*-HIP)
    a = p["arch"]
    # The head turns about its neck, which lies one length behind the face
    head = move(-0.05, 0, 3.8 + a * 0.35) @ turn("y", -p["nod"]) @ turn("z", p["look"]) @ aim((0, 0, 0), (-1, 0, -0.2)) @ move(0, 0, 0.95)
    neck = (head @ v(0, 0, -0.75, 1))[:3]
    spine = curve([(2.25, 0, 1.75), (1.75, 0, 2.6), (1.0, 0, 3.4 + a * 0.3), neck], 60)
    return body, spine, head


def body_down(q, p):
    """A point that hangs: said as if the body stood level, given in the frame of the body as it is."""
    return (move(*HIP) @ turn("y", -p["rear"]) @ move(*-HIP) @ [*q, 1])[:3]


def floor(x, y):
    """How high a thing at x, y must be held to stand on the line the wheels stand on: the floor is seen a little from above, and whatever
    comes closer would sink below the sheet."""
    a = math.radians(VIEW["yaw"])
    return max(-0.4 - x * math.sin(a) - y * math.cos(a), 0.0) * math.tan(math.radians(VIEW["raised"]))


def grounded(body, arm, y):
    """An arm whose fist would sink into the floor gives way at the shoulder."""
    up, fore, out = arm
    tilt = math.degrees(math.atan2(body[0, 2], body[0, 0]))
    x, _, high, _ = body @ [-0.98, 0, 2.55, 1]
    for _ in range(90):
        a, b = math.radians(up - tilt), math.radians(up - fore - tilt)
        if high - (1.25 + out) * math.sin(a) - 1.36 * math.sin(b) - 0.72 * abs(math.cos(b)) >= floor(x - (1.25 + out) * math.cos(a) - 1.2 * math.cos(b), y):
            break
        up -= 1.0
    return up, fore, out


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else 1e-4)


def steam(f, sheet, edge, places, usual, puffs, many):
    """`puffs` are (where, age 0..1, size). There are always as `many`; those that are not wanted wait unseen at the `usual` place. `edge` is how
    far the sheet goes to the left, to the right and up: steam gathers there instead of being cut."""
    now = [q if q[2] > 0 else (usual, 0.0, 0.0) for q in puffs][:many]
    for i, (where, age, size) in enumerate(now + [(usual, 0.0, 0.0)] * (many - len(now))):
        at, right, up, lean = places[where]
        far = 1 - (1 - age) ** 1.7
        at = drift(sheet, at, right * far, up * far) + sheet[:3, 2] * (0.0 if where == "stack" else 1.0)
        if size > 0:
            x, y, w, h = at @ sheet[:3, 0], at @ sheet[:3, 1], size * (1.1 + 0.85 * age), size * (1.4 - 0.7 * age)
            at = drift(sheet, at, min(max(x, edge[0] + w), edge[1] - w) - x, min(y, edge[2] - h) - y)
        # All breaths from the chimney are alike, so that a clip may end with the one in the place of the other
        wisp(f, sheet, at, size, age, seed=0 if where == usual else i % 5, lean=lean)


def bogies(f, p):
    """Feet: a bogie on each side, and the leaf spring the weight rests on."""
    for s in (-1, 1):
        y = s * 1.2
        x = 1.62 - p["roll"]
        f.beam("black", (x - 0.6, y, 0.4), (x + 0.6, y, 0.4), 0.1, 0.2, bevel=0.03)
        f.rod("steel", (x, y, 0.4), (x, y, 0.75 - p["sink"]), 0.16)
        for dx in (-0.52, 0.52):
            with f.frame(move(x + dx, y, 0.35), turn("x", 90 if s < 0 else -90)), f.spinning("z", -s * p["roll"] / 0.35 * 57.3):
                f.lathe("steel", [(0.3, -0.1), (0.35, -0.1), (0.35, 0.08), (0.3, 0.1)], 28)
                f.lathe("iron", [(0, -0.07), (0.3, -0.07), (0.3, 0.06), (0.14, 0.09), (0, 0.09)], 24)
                f.lathe("brass", [(0, 0.09), (0.1, 0.09), (0.08, 0.17), (0, 0.17)], 12)


def links(f, p):
    """A tail of coupling links, and the hook."""
    path = curve([(2.75, 0, 1.75), (3.25, -0.1, 1.55), (3.6, -0.2 + 0.2 * p["tail"], 0.95), (3.45, -0.3 + 0.35 * p["tail"], 0.35)], 7)
    path = [body_down(q, p) for q in path]
    for i, (a, b) in enumerate(zip(path, path[1:])):
        with f.frame(aim((a + b) / 2, b - a, (0, 1, 0) if i % 2 else (1, 0, 0)), turn("x", 90), scale(1, 1.75, 1)):
            f.ring("steel", 0.115, 0.05, segs=20, thin=8)


def limb(f, p, body, s):
    """An arm that hangs from the buffer beam."""
    up, fore, out = grounded(body, p["near"] if s < 0 else p["far"], s * 1.7)
    with f.frame(move(-0.98, s * 1.5, 2.55)):
        with f.frame(turn("x", 90)):
            f.lathe("brass", [(0, -0.2), (0.26, -0.2), (0.3, -0.12), (0.3, 0.12), (0.26, 0.2), (0, 0.2)], 20)
        # An angle of 0 points at the hero, 90 at the floor
        with f.frame(turn("y", -up), aim((0, 0, 0), (-1, 0, 0))):
            cylinder(f)
            f.rod("steel", (0, 0, 0.98), (0, 0, 1.25 + out), 0.15)
            with f.frame(move(0, 0, 1.25 + out)):
                with f.frame(turn("x", 90)):
                    f.lathe("brass", [(0, -0.24), (0.24, -0.24), (0.28, -0.15), (0.28, 0.15), (0.24, 0.24), (0, 0.24)], 18)
                with f.frame(turn("y", fore)):
                    buffer(f)


def loco(**pose):
    p = {**REST, **pose}
    f = Foe()
    body, spine, head = bones(p)
    hip = (body @ [*HIP, 1])[:3]
    bogies(f, p)
    with f.frame(body):
        # Frames: the black plates everything is bolted to
        for s in (-1, 1):
            with f.frame(move(0, s * 0.86, 0), UPRIGHT):
                f.plate("black", [(2.7, 1.35), (2.75, 2.0), (1.5, 2.85), (0.2, 3.3), (-0.75, 3.0), (-0.95, 2.3), (-0.3, 1.95), (0.6, 1.75), (1.3, 1.1)], 0.12)
        # Boiler
        f.tube("lake", spine, [0.9, 0.98, 1.02, 1.02, 0.96, 0.93], 34)
        fr = frames(spine)
        for t in (0.2, 0.44, 0.68, 0.9):
            m = fr[int(t * 59)]
            r = np.interp(t, np.linspace(0, 1, 6), [0.9, 0.98, 1.02, 1.02, 0.96, 0.93])
            with f.frame(m):
                f.lathe("brass", [(r, -0.06), (r + 0.045, -0.06), (r + 0.045, 0.06), (r, 0.06)], 34)
        # Dome and safety valve along the back
        for t, build in ((0.6, "dome"), (0.33, "valve")):
            i = int(t * 59)
            way = np.cross(unit(spine[i + 1] - spine[i - 1]), (0, -1, 0))
            way = way if way[2] > 0 else -way
            with f.frame(aim(spine[i] + way * 0.92, way, (-1, 0, 0))):
                if build == "dome":
                    f.lathe("brass", [(0.52, 0), (0.42, 0.12), (0.4, 0.42), (0.3, 0.64), (0.12, 0.75), (0, 0.77)], 26, crease=60)
                else:
                    f.lathe("copper", [(0.34, 0), (0.24, 0.12), (0.2, 0.36), (0.3, 0.52), (0.26, 0.6), (0, 0.6)], 20)
        # Side tanks over the flanks, with the number
        for s in (-1, 1):
            with f.frame(move(0.88, s * 1.06, 2.88), UPRIGHT, turn("z", -40)):
                f.plate("lake", [(-0.98, -0.4), (0.92, -0.4), (0.92, 0.4), (-0.98, 0.4)], 0.3)
                for q in (-0.33, 0.33):
                    f.plate("gilt", [(-0.9, q - 0.03), (0.84, q - 0.03), (0.84, q + 0.03), (-0.9, q + 0.03)], 0.03, 0.16 * -s)
                if s < 0:
                    with f.frame(move(-0.72, -0.21, 0.17)):
                        f.write_line("cream", "NO.9", 0.42, 0.2, 0.03, 0.16)
        # Cab, roof and bunker
        with f.frame(move(2.35, 0, 2.2), turn("y", 34)):
            f.block("lake", (1.15, 2.05, 0.95), (0, 0, 0.05), bevel=0.04)
            f.block("hole", (0.85, 1.7, 0.9), (0, 0, 0.95))
            for x in (-0.5, 0.5):
                for y in (-0.93, 0.93):
                    f.block("lake", (0.17, 0.17, 0.95), (x, y, 0.95))
            for y in (-1.04, 1.04):
                f.block("brass", (1.1, 0.06, 0.07), (0, y, 0.52))
            with f.frame(move(0, 0, 1.42)):
                f.ribbon("black", curve([(0, -1.28, 0), (0, -0.7, 0.2), (0, 0, 0.27), (0, 0.7, 0.2), (0, 1.28, 0)], 24), 1.55, 0.12, side=(1, 0, 0))
        # The firebox, whose glow falls through the spokes
        f.block("black", (1.3, 1.6, 1.3), (1.8, 0, 1.6), bevel=0.05)
        f.block("coal", (0.05, 1.2, 0.8), (1.14, 0, 1.6))
        with f.frame(move(1.13, 0, 1.6), shown(p["fire"] < 0.45)):
            f.block("hole", (0.05, 1.22, 0.82))
        for i in range(5):
            f.block("black", (0.08, 0.1, 0.84), (1.1, (i - 2) * 0.27, 1.6))
        for s in (-1, 1):
            for i in range(4):
                f.block("coal", (0.17, 0.06, 0.62), (1.35 + i * 0.3, s * 0.93, 1.45))
                with f.frame(move(1.35 + i * 0.3, s * 0.93, 1.45), shown(p["fire"] < 0.45)):
                    f.block("hole", (0.19, 0.08, 0.64))
        links(f, p)
        # The buffer beam is its collar bone
        f.block("lake", (0.22, 2.9, 0.42), (-0.95, 0, 2.55), bevel=0.04)
        f.block("gilt", (0.04, 2.7, 0.05), (-1.07, 0, 2.7))
        # Wheels, their rods, and the arms that hang from the beam
        for s in (-1, 1):
            turned = p["wheel"] + (0 if s < 0 else 90)
            for c, r, n in ((HIP, DRIVER, 11), (SHOULDER, LEADER, 9)):
                with f.frame(move(c[0], s * 1.2, c[2]), turn("x", 90 if s < 0 else -90)), f.spinning("z", -s * turned):
                    driver(f, r, n, 0.36)
            a = math.radians(turned)
            pin = v(math.cos(a), 0, math.sin(a)) * 0.36
            rod_between(f, "steel", HIP + pin + v(0, s * 1.42, 0), SHOULDER + pin + v(0, s * 1.42, 0))
            limb(f, p, body, s)
        with f.frame(head):
            face(f, p)
    # Steam, and what flies up where the fists come down
    whole = body @ head
    r = p["roll"]
    # Where it comes out, how far it goes to the right and up on the sheet, and the way it is blown
    from_ = dict(
        stack=((whole @ [1.9, 0, -0.45, 1])[:3], 1.75, 0.95, 20),
        mouth=((whole @ [-0.75, 0.35, 0.6, 1])[:3], -1.0, -0.2, 170),
        valve=((body @ [1.95, -0.1, 3.35, 1])[:3], 0.85, 1.05, 40),
        near=((body @ [-0.98, -1.75, 2.55, 1])[:3], -0.2, -0.6, 200),
        far=((body @ [-0.98, 1.75, 2.55, 1])[:3], -0.7, 0.35, 160),
        floor_near=(v(-2.3 - r, -1.6, 0.6), -0.5, 0.25, 170),
        floor_far=(v(-2.2 - r, 1.5, 0.45), -0.25, 0.3, 165),
        floor_back=(v(-1.4 - r, -1.9, 0.6), 0.9, 0.15, 8),
    )
    steam(f, SHEET, EDGE, from_, "stack", p["puffs"], PUFFS)
    for s in (-1, 1):
        for i in range(7):
            a = math.radians(12 + i * 26)
            with f.frame(move(-2.28 - p["roll"], s * 1.55, floor(-2.28, s * 1.55) + 0.06), turn("y", math.degrees(-a)), scale(max(p["slam"], 1e-4))):
                f.tube("fire", [(0.75, 0, 0), (1.1 + 0.3 * (i % 2), 0, 0)], [0.1, 0.01], 6)
    return f


def ways(i, **tracks):
    """The pose at frame `i`: for every part the frames at which it is somewhere, with an even, never overshooting way between them."""
    out = {}
    for name, keys in tracks.items():
        x = np.array(sorted(keys), float)
        y = np.array([np.atleast_1d(np.array(keys[k], float)) for k in sorted(keys)])
        h, d = np.diff(x)[:, None], np.diff(y, axis=0) / np.diff(x)[:, None]
        m = np.zeros_like(y)
        for k in range(1, len(x) - 1):
            same = d[k - 1] * d[k] > 0
            m[k] = np.where(same, 3 * (h[k - 1] + h[k]) / ((2 * h[k] + h[k - 1]) / np.where(same, d[k - 1], 1) + (h[k] + 2 * h[k - 1]) / np.where(same, d[k], 1)), 0)
        k = int(np.clip(np.searchsorted(x, i, "right") - 1, 0, len(x) - 2))
        t = min(max((i - x[k]) / h[k][0], 0), 1)
        q = (2 * t**3 - 3 * t**2 + 1) * y[k] + (t**3 - 2 * t**2 + t) * h[k] * m[k] + (-2 * t**3 + 3 * t**2) * y[k + 1] + (t**3 - t**2) * h[k] * m[k + 1]
        out[name] = float(q[0]) if len(q) == 1 else tuple(float(c) for c in q)
    return out


def chuffs(t, size=0.75):
    """Two breaths from the chimney for every turn of the wheels."""
    return [("stack", a, size) for a in ((t + 0.3) % 1, (t + 0.8) % 1)]


def burst(i, start, long, *puffs):
    """Steam that is blown off once: `puffs` are (where, size, how many frames later)."""
    out = []
    for where, size, late in puffs:
        a = (i - start - late) / long
        out.append((where, min(max(a, 0.0), 1.0), size if 0 < a < 1 else 0.0))
    return out


def idle(i):
    """Steam up and nowhere to go: one turn of the wheels, two breaths."""
    t = i / 24
    s, c, s2 = math.sin(TAU * t), math.cos(TAU * t), math.sin(2 * TAU * t)
    n, r = REST["near"], REST["far"]
    return dict(
        wheel=REST["wheel"] + 360 * t, flame=t, rear=20 + 1.3 * s, arch=0.05 * s2, sink=0.03 * (1 - math.cos(2 * TAU * t)) / 2, nod=8 + 1.8 * (math.sin(TAU * t - 0.7) + math.sin(0.7)),
        jaw=56 + 4 * s2, near=(n[0] + 2.5 * s, n[1] - 4 * s, 0.11 * (1 - c)), far=(r[0] - 2 * s, r[1] + 4 * s, 0.05 + 0.11 * s), tail=s, puffs=chuffs(t),
    )


def hit(i):
    """Rung like a bell: thrown back on its springs, the head up, steam out of every joint."""
    return dict(
        ways(i, rear={0: 20, 2: 33, 4: 24, 5: 16, 7: 20}, roll={0: 0, 7: 0}, nod={0: 8, 1: -14, 2: -20, 5: 14, 7: 8}, look={0: 22, 2: 34, 5: 18, 7: 22},
             jaw={0: 56, 1: 14, 2: 22, 4: 74, 7: 56}, near={0: REST["near"], 2: (4, -70, 0.2), 5: (56, -14, 0), 7: REST["near"]}, far={0: REST["far"], 2: (-52, -30, 0), 5: (0, -44, 0.1), 7: REST["far"]},
             sink={0: 0, 2: 0.12, 4: -0.04, 7: 0}, stack={0: 0, 2: -9, 4: 5, 7: 0}, arch={0: 0, 2: -0.3, 5: 0.12, 7: 0}, wheel={0: 20, 2: 2, 7: 20}, tail={0: 0, 2: 1, 5: -0.8, 7: 0}),
        fire=1 + 0.5 * (i in (2, 3, 4)), flame=i / 7, puffs=chuffs(i / 14) + burst(i, 0, 5.5, ("mouth", 0.55, 0), ("near", 0.45, 0.3), ("far", 0.42, 0.3), ("valve", 0.6, 0.6)),
    )


def strike(i):
    """It rears, throws its fists up, comes down with all its weight and runs at him."""
    up_n, up_f, dn_n, dn_f = (-52, -34, 0.1), (-66, -26, 0.1), (52, 34, 0.22), (50, 36, 0.0)
    return dict(
        ways(i, rear={0: 20, 3: 37, 5: 40, 7: 1, 9: 3, 13: 20}, roll={0: 0, 4: 0, 7: 0.2, 9: 0.2, 10: 0.09, 11: 0.03, 13: 0}, nod={0: 8, 4: 2, 7: -6, 9: 4, 13: 8}, look={0: 22, 5: 26, 7: 10, 9: 12, 13: 22},
             jaw={0: 56, 4: 30, 7: 84, 9: 80, 13: 56}, near={0: REST["near"], 4: up_n, 5: up_n, 7: dn_n, 9: dn_n, 13: REST["near"]}, far={0: REST["far"], 4: up_f, 5: up_f, 7: dn_f, 9: dn_f, 11: (20, -28, 0), 13: REST["far"]},
             sink={0: 0, 4: 0.05, 7: 0.24, 8: 0.1, 13: 0}, arch={0: 0, 5: 0.25, 7: -0.15, 13: 0}, wheel={0: 20, 5: -40, 10: 330, 13: 380}, tail={0: 0, 4: -0.8, 8: 1, 13: 0}, fire={0: 1, 5: 1.2, 7: 1.7, 9: 1.5, 13: 1}, stack={0: 0, 5: 4, 7: -10, 9: 3, 13: 0}),
        flame=i / 13, slam={7: 1.2, 8: 0.9}.get(i, 0.0),
        puffs=chuffs(i / 26) + burst(i, 6, 6, ("floor_near", 0.6, 0), ("floor_far", 0.55, 0), ("floor_back", 0.5, 0.4), ("mouth", 0.45, 0), ("valve", 0.6, 0)),
    )


def fall(i):
    """It blows off its steam, the fire dies, and it settles on its springs."""
    return dict(
        ways(i, roll={0: 0, 4: 0, 5: -0.09, 7: -0.34, 15: -0.34}, rear={0: 20, 2: 27, 5: 12, 8: -17, 10: -13, 12: -16, 15: -16}, sink={0: 0, 5: 0.05, 8: 0.5, 9: 0.36, 11: 0.5, 15: 0.5}, nod={0: 8, 2: -10, 6: 10, 9: 28, 11: 20, 15: 22}, look={0: 22, 3: 34, 9: 30, 15: 28},
             jaw={0: 56, 2: 20, 5: 60, 9: 94, 11: 84, 15: 88}, near={0: REST["near"], 2: (20, -60, 0.2), 6: (60, -20, 0.1), 9: (64, 50, 0), 15: (68, 66, 0)}, far={0: REST["far"], 2: (-46, -40, 0.1), 6: (20, -30, 0.1), 9: (56, 40, 0), 15: (60, 52, 0)},
             arch={0: 0, 2: 0.3, 9: -0.25, 15: -0.2}, wheel={0: 20, 5: 120, 11: 168, 15: 172}, tail={0: 0, 3: 1, 8: -0.6, 15: 0}, stack={0: 0, 6: 4, 9: -26, 11: -20, 15: -22}, fire={0: 1, 3: 1.35, 6: 0.8, 10: 0.2, 12: 0.0, 15: 0.0}),
        lamp=0.0 if i in (4, 6) or i >= 8 else 1.0, flame=i / 15,
        puffs=[(w, min(a + i / 21, 1), 0.75 if a + i / 21 < 1 else 0.0) for w, a in (("stack", 0.3), ("stack", 0.8))]
        + burst(i, 1, 9, ("valve", 1.25, 0), ("valve", 1.0, 2.5), ("near", 0.8, 0.5), ("far", 0.75, 1), ("mouth", 0.85, 4), ("floor_back", 0.5, 5), ("floor_far", 0.5, 5)),
    )




def face(f, p):
    """The smokebox, looking along z with x up."""
    r = 1.04
    f.lathe("black", [(0.9, -0.85), (r, -0.8), (r, -0.06), (r * 1.06, -0.06), (r * 1.06, 0.05), (r * 0.92, 0.1), (r * 0.88, 0.02), (r * 0.88, -0.3)], 44)
    f.rivets("steel", [(r * 0.98 * math.cos(a), r * 0.98 * math.sin(a), 0.07) for a in (np.arange(16) + 0.5) / 16 * TAU], 0.055)
    door, lip = r * 0.88, 0.08
    # The fire behind the door: its bed, and tongues that lean and stretch
    f.lathe("coal", [(0, -0.34), (door, -0.34)], 30)
    with f.frame(shown(p["fire"] < 0.3)):
        f.lathe("hole", [(0, -0.33), (door, -0.33)], 30)
    for i in range(5):
        y, a = (i - 2) * 0.3, TAU * p["flame"]
        tall = 0.62 + 0.14 * math.sin(a * (1 + i % 2) + i * 2.4) - 0.09 * abs(i - 2)
        sway = 0.07 * math.sin(a + i * 1.7)
        with f.frame(move(-0.72 + 0.1 * abs(i - 2), y, -0.28 + 0.02 * (i % 2)), scale(max(p["fire"], 1e-4))):
            f.plate("ember", [(0, -0.13), (tall * 0.4, -0.15), (tall * 0.75, sway - 0.07), (tall, sway * 1.6), (tall * 0.7, sway + 0.08), (tall * 0.35, 0.14), (0, 0.13)], 0.03)
            f.plate("fire", [(0, -0.07), (tall * 0.3, -0.08), (tall * 0.55, sway * 0.7), (tall * 0.3, 0.08), (0, 0.07)], 0.03, 0.03)
    up = dish(f, "black", door, 0.34, lip, door)
    # Firebars for teeth
    for i in range(6):
        y = (i - 2.5) * 0.25
        long = 0.3 if i in (0, 5) else 0.2 if i in (1, 4) else 0.15
        with f.frame(move(lip, y, up(lip, y) - 0.05)):
            f.plate("steel", [(0.02, -0.085), (0.02, 0.085), (-long, 0.05), (-long, -0.05)], 0.09)
    with f.frame(move(-door, 0, 0.02), turn("y", p["jaw"]), move(door, 0, 0)):
        cut = lip - 0.1
        dn = dish(f, "black", door, 0.34, -door, cut)
        for i in range(5):
            y = (i - 2) * 0.27
            long = 0.26 if i in (0, 4) else 0.16
            with f.frame(move(cut, y, dn(cut, y) - 0.05)):
                f.plate("steel", [(-0.02, 0.09), (-0.02, -0.09), (long, -0.05), (long, 0.05)], 0.09)
        f.beam("steel", (cut - 0.16, -0.74, dn(cut - 0.16, 0.74) + 0.01), (cut - 0.16, 0.74, dn(cut - 0.16, 0.74) + 0.01), 0.07, 0.07)
    # Lamps for eyes, and the straps of the hinge frown over them
    for s in (-1, 1):
        x, y = 0.33, s * 0.42
        with f.frame(move(x, y, up(x, y) - 0.06), turn("x", -s * 14)):
            f.lathe("hole", [(0, 0), (0.31, 0), (0.31, 0.1), (0.24, 0.15), (0.22, 0.1), (0, 0.1)], 24)
            with f.frame(shown(p["lamp"] >= 0.5)):
                f.plate("fire", [(0.21 * math.cos(q), 0.21 * math.sin(q)) for q in np.arange(24) / 24 * TAU], 0.04, 0.13)
        a, b = v(0.3, s * 0.02, up(0.3, 0) + 0.13), v(0.74, s * 0.78, up(0.74, 0.5) + 0.12)
        f.beam("steel", a, b, 0.2, 0.24, up=(0, 0, 1), bevel=0.03)
    # The handle of the door is its nose
    with f.frame(move(0.12, 0, 0)):
        f.lathe("steel", [(0, 0.24), (0.17, 0.28), (0.17, 0.42), (0.1, 0.48), (0, 0.49)], 18)
        f.beam("brass", (0.1, -0.24, 0.44), (-0.1, 0.24, 0.44), 0.08, 0.08, bevel=0.02)
    # Chimney
    with f.frame(move(0.9, 0, -0.45), turn("x", p["stack"]), aim((0, 0, 0), (1, 0, 0.0), (0, 0, 1))):
        f.lathe("black", [(0.46, -0.05), (0.32, 0.12), (0.27, 0.35), (0.31, 0.95), (0.42, 1.0), (0.42, 1.2), (0.3, 1.2), (0.26, 0.9)], 24)
        f.lathe("brass", [(0.42, 1.0), (0.47, 1.03), (0.47, 1.17), (0.42, 1.2)], 24)
    # Horns: the steam pipes
    for s in (-1, 1):
        horn = curve([(0.45, s * 0.85, -0.5), (0.62, s * 1.3, -0.45), (1.02, s * 1.62, -0.25), (1.6, s * 1.62, 0.05), (2.0, s * 1.42, 0.3)], 40)
        f.tube("brass", horn, [0.2, 0.2, 0.17, 0.12, 0.02], 18)
        fr = frames(horn)
        with f.frame(fr[1]):
            f.lathe("steel", [(0, -0.05), (0.3, -0.05), (0.3, 0.05), (0, 0.05)], 20)
        for t in (0.35, 0.6):
            with f.frame(fr[int(t * 39)]):
                q = np.interp(t, [0, 0.25, 0.5, 0.75, 1], [0.2, 0.2, 0.17, 0.12, 0.02])
                f.lathe("copper", [(q, -0.04), (q + 0.04, -0.04), (q + 0.04, 0.04), (q, 0.04)], 18)


# ---------------------------------------------------------------------------------------------------------------------
# The third class carriage: no boiler and no fire, but doors
# ---------------------------------------------------------------------------------------------------------------------
COACH = dict(
    doors=(4.0, 14.0, 4.0, 4.0, 4.0, 4.0),  # how far they stand open: three on the near side from the head on, three on the far side
    blinds=0.24,  # its lids; 1 is shut
    gaze=(0.0, 0.0),  # of the pupils: up, and to the left as seen
    bags=((0.0, 0.0, 0.0, 0.0),) * 3,  # luggage: x, y, z, how far turned; it is unseen at z = 0
)
LONG = 1.66  # half the length of the body


def door(f, at, s, deg, lit):
    """A door of a compartment, hung on its forward edge, and the lamplight behind it. The frame is that of the floor of the carriage."""
    x, y = at - 0.41, s * 0.97
    f.block("cabin", (0.78, 0.05, 1.42), (at, y, 0.97))
    with f.frame(move(at, y, 0.97), shown(not lit)):
        f.block("maw", (0.79, 0.06, 1.43))
    f.block("boxwood", (0.7, 0.07, 0.09), (at, y + s * 0.01, 0.62))
    f.block("boxwood", (0.7, 0.07, 0.09), (at, y + s * 0.01, 0.8))
    with f.frame(move(x, y + s * 0.05, 0.25), turn("z", s * deg)):
        f.block("choc", (0.8, 0.08, 0.7), (0.41, 0, 0.36), bevel=0.02)
        f.block("custard", (0.8, 0.08, 0.76), (0.41, 0, 1.09), bevel=0.02)
        f.block("gilt", (0.82, 0.11, 0.05), (0.41, 0, 0.71))
        f.block("gilt", (0.6, 0.1, 0.56), (0.41, s * 0.006, 1.08), bevel=0.02)
        f.block("cabin", (0.5, 0.115, 0.46), (0.41, s * 0.006, 1.08))
        with f.frame(move(0.41, s * 0.006, 1.08), shown(not lit)):
            f.block("hole", (0.51, 0.12, 0.47))
        f.rod("brass", (0.72, s * 0.04, 0.6), (0.72, s * 0.14, 0.6), 0.035, segs=10)
        f.rod("brass", (0.72, s * 0.13, 0.6), (0.6, s * 0.13, 0.56), 0.035, segs=10)
        if s < 0:
            with f.frame(move(0.27, -0.045, 0.14), UPRIGHT):
                f.write_line("gilt", "3", 0.46, 0.2, 0.03)


def carriage(f, p):
    """The body: chocolate below and cream above, under a white roof with its ventilators."""
    f.block("black", (2 * LONG + 0.1, 1.8, 0.2), (0, 0, 0.08), bevel=0.03)
    f.block("choc", (2 * LONG, 1.88, 0.8), (0, 0, 0.58), bevel=0.04)
    f.block("custard", (2 * LONG, 1.88, 0.82), (0, 0, 1.36), bevel=0.04)
    f.block("gilt", (2 * LONG + 0.03, 1.92, 0.05), (0, 0, 0.97))
    for s in (-1, 1):
        f.block("oak", (2 * LONG - 0.1, 0.3, 0.07), (0, s * 1.08, 0.06), bevel=0.02)
        for k in range(3):
            door(f, -1.06 + 1.06 * k, s, p["doors"][k if s < 0 else k + 3], p["lamp"] >= 0.5)
    f.ribbon("canvas", curve([(0, -1.14, 1.72), (0, -0.98, 1.88), (0, -0.5, 2.04), (0, 0, 2.09), (0, 0.5, 2.04), (0, 0.98, 1.88), (0, 1.14, 1.72)],
        30), 2 * LONG + 0.2, 0.09, side=(1, 0, 0))
    for k in range(3):
        with f.frame(move(-1.0 + 1.0 * k, -0.32, 2.06)):
            f.rod("iron", (0, 0, 0), (0, 0, 0.24), 0.09, segs=14)
            with f.frame(move(0, 0, 0.3), turn("y", 90)):
                f.lathe("steel", [(0.02, -0.4), (0.12, -0.3), (0.12, -0.16), (0.17, -0.13), (0.17, 0.13), (0.12, 0.16), (0.12, 0.3), (0.02, 0.4)], 18)


def coach_wheel(f, r):
    """A wheel about z as carriages had them: the disc is of teak wedges, so that it runs quietly."""
    f.lathe("steel", [(r * 0.84, -0.12), (r, -0.12), (r, 0.1), (r * 0.84, 0.12), (r * 0.84, -0.12)], 40, crease=30)
    for i in range(12):
        a, b = (i + 0.04) / 12 * TAU, (i + 0.96) / 12 * TAU
        f.plate("oak" if i % 2 else "mahogany", [(q * math.cos(c), q * math.sin(c)) for q,
            c in ((r * 0.28, a), (r * 0.84, a), (r * 0.86, (a + b) / 2), (r * 0.84, b), (r * 0.28, b))], 0.14)
    f.lathe("iron", [(0, -0.1), (r * 0.32, -0.1), (r * 0.32, 0.1), (r * 0.2, 0.16), (0, 0.16)], 20)
    f.lathe("brass", [(0, 0.16), (r * 0.13, 0.16), (r * 0.1, 0.24), (0, 0.24)], 14)


def coach_face(f, p):
    """The end of the carriage, looking along z with x up: two windows with blinds, and the lower wall falls open."""
    lit, shut = p["lamp"] >= 0.5, p["blinds"]
    top = lambda x, y, n=13: [(x + (1.12 - x) * math.sin(q), y * math.cos(q)) for q in np.linspace(0, math.pi, n)]
    lip = -0.18
    f.block("custard", (0.9 - lip, 1.9, 0.78), ((0.9 + lip) / 2, 0, -0.42), bevel=0.03)
    f.block("choc", (lip + 1.05, 1.9, 0.62), ((lip - 1.05) / 2, 0, -0.5), bevel=0.03)
    f.plate("maw", [(-0.98, -0.84), (-0.98, 0.84), (lip, 0.84), (lip, -0.84)], 0.05, -0.17)
    for i in range(2):
        f.block("boxwood", (0.09, 1.5, 0.05), (-0.62 + 0.2 * i, 0, -0.12))
    f.plate("custard", [(lip, 0.98), (lip, -0.98), *top(0.84, 0.98)[::-1]], 0.1, 0.02)
    f.plate("gilt", [(lip - 0.05, 1.0), (lip - 0.05, -1.0), (lip + 0.05, -1.0), (lip + 0.05, 1.0)], 0.08, 0.06)
    for i in range(6):
        y, long = (i - 2.5) * 0.29, 0.3 if i in (0, 5) else 0.19
        f.plate("tooth", [(lip, -0.1 + y), (lip, 0.1 + y), (lip - long, 0.06 + y), (lip - long, -0.06 + y)], 0.09, 0.03)
    # The wall that falls open, with a ticket for a tongue
    with f.frame(move(-1.02, 0, 0.0), turn("y", p["jaw"] * 0.86), move(1.02, 0, 0)):
        f.plate("choc", [(-1.05, -0.98), (-1.05, 0.98), (lip - 0.1, 0.98), (lip - 0.1, -0.98)], 0.12, 0.02)
        f.plate("gilt", [(-0.98, -0.9), (-0.98, 0.9), (-0.9, 0.9), (-0.9, -0.9)], 0.04, 0.09)
        for i in range(5):
            y, long = (i - 2) * 0.33, 0.27 if i in (0, 4) else 0.17
            f.plate("tooth", [(lip - 0.12, 0.1 + y), (lip - 0.12, -0.1 + y), (lip - 0.12 + long, -0.06 + y), (lip - 0.12 + long, 0.06 + y)], 0.09,
                0.0)
        f.plate("lake", [(-0.9, -0.3), (-0.9, 0.3), (-0.2, 0.32), (-0.02, 0.2), (-0.02, -0.2), (-0.2, -0.32)], 0.05, -0.08)
    # Windows for eyes; the blind is the lid
    for s in (-1, 1):
        with f.frame(move(0.36, s * 0.47, 0.06)):
            f.plate("gilt", [(-0.34, -0.38), (-0.34, 0.38), (0.34, 0.38), (0.34, -0.38)], 0.08, 0.02)
            f.plate("hole", [(-0.27, -0.31), (-0.27, 0.31), (0.27, 0.31), (0.27, -0.31)], 0.05, 0.045)
            with f.frame(shown(lit)):
                f.plate("pane", [(-0.26, -0.3), (-0.26, 0.3), (0.26, 0.3), (0.26, -0.3)], 0.03, 0.065)
                with f.frame(move(p["gaze"][0] * 0.12 - 0.04, p["gaze"][1] * 0.14, 0.085)):
                    f.plate("hole", [(0.14 * math.cos(q), 0.14 * math.sin(q)) for q in np.arange(18) / 18 * TAU], 0.02)
                    f.plate("glint", [(0.05 + 0.04 * math.cos(q), -0.045 + 0.04 * math.sin(q)) for q in np.arange(10) / 10 * TAU], 0.02, 0.015)
            with f.frame(move(0.28, 0, 0.12), scale(max(shut, 0.03) * 0.54, 1, 1)):
                f.plate("blind", [(-1, -0.31), (-1, 0.31), (0, 0.31), (0, -0.31)], 0.03)
            f.ball("gilt", (0.28 - 0.54 * max(shut, 0.03) - 0.03, 0, 0.13), 0.045, 10)
        f.beam("choc", (0.6, s * 0.03, 0.17), (0.94, s * 0.86, 0.15), 0.2, 0.2, up=(0, 0, 1), bevel=0.03)
    # The handle is its nose, and the class is on its brow
    with f.frame(move(0.1, 0, 0)):
        f.lathe("brass", [(0, 0.04), (0.15, 0.08), (0.15, 0.2), (0.08, 0.27), (0, 0.28)], 18)
        f.beam("brass", (0.09, -0.2, 0.24), (-0.09, 0.2, 0.24), 0.08, 0.08, bevel=0.02)
    # Roof, and the lamps at both corners of it
    f.ribbon("canvas", curve([(0.72, -1.16, -0.38), (0.88, -1.0, -0.38), (1.1, -0.5, -0.38), (1.17, 0, -0.38), (1.1, 0.5, -0.38), (0.88, 1.0, -0.38),
        (0.72, 1.16, -0.38)], 30), 1.06, 0.09, side=(0, 0, 1))
    for s in (-1, 1):
        f.tube("brass", curve([(0.5, s * 0.95, -0.3), (0.55, s * 1.3, -0.26), (0.85, s * 1.45, -0.2)], 14), 0.07, 12)
        with f.frame(move(0.82, s * 1.45, -0.2)):
            f.block("black", (0.5, 0.4, 0.4), (0.25, 0, 0), bevel=0.04)

            with f.frame(move(0.25, 0, 0)):
                f.lathe("brass", [(0.14, 0.19), (0.19, 0.2), (0.19, 0.27), (0.14, 0.28)], 20)
                f.lathe("ruby", [(0.15, 0.22), (0.1, 0.26), (0.02, 0.27)], 18, crease=80)
            with f.frame(turn("y", 90)):
                f.lathe("brass", [(0.24, 0.48), (0.24, 0.53), (0.1, 0.68), (0.1, 0.76), (0.02, 0.78)], 16)


def luggage(f, p):
    """A suitcase, a hat box and a bundle: the passengers got out before."""
    for k, (x, y, z, deg) in enumerate(p["bags"]):
        there = z > 0
        with f.frame(move(x, y, z) if there else move(1, 0, 2.5), turn("z", 30 + 40 * k), turn("y", deg), shown(there)):
            if k == 0:
                f.block("boxwood", (0.95, 0.34, 0.62), bevel=0.05)
                for q in (-0.27, 0.27):
                    f.block("mahogany", (0.1, 0.37, 0.65), (q, 0, 0), bevel=0.02)
                f.tube("mahogany", curve([(-0.14, 0, 0.3), (-0.1, 0, 0.42), (0.1, 0, 0.42), (0.14, 0, 0.3)], 10), 0.035, 8)
            elif k == 1:
                f.lathe("custard", [(0, -0.22), (0.34, -0.22), (0.34, 0.16), (0, 0.16)], 26)
                f.lathe("lake", [(0, 0.1), (0.37, 0.1), (0.37, 0.24), (0, 0.24)], 26)
            else:
                f.ball("night", (0, 0, 0), (0.42, 0.34, 0.3), 20)
                f.ball("night", (0.02, 0, 0.3), (0.13, 0.13, 0.1), 12)


def coach(**pose):
    p = {**REST, **COACH, **pose}
    f = Foe()
    body, _, head = bones(p)
    bogies(f, p)
    # The hind wheels are smaller than those of the engine: irons and a spring carry them on their bogies
    for s in (-1, 1):
        x, z = 1.68 - p["roll"], 1.75 - p["sink"]
        with f.frame(move(x, s * 1.14, 0), UPRIGHT):
            f.plate("black", [(-0.62, 0.42), (0.62, 0.42), (0.34, z), (-0.34, z)], 0.14)
        for k in range(4):
            w = 0.66 - 0.13 * k
            f.tube("steel", curve([(x - w, s * 1.26, 0.72 - 0.075 * k), (x, s * 1.26, 0.6 - 0.075 * k), (x + w, s * 1.26, 0.72 - 0.075 * k)], 12),
                0.05, 8)
    car = move(1.16, 0, 2.42) @ turn("y", 24)
    with f.frame(body):
        for s in (-1, 1):
            with f.frame(move(0, s * 0.86, 0), UPRIGHT):
                f.plate("black", [(2.7, 1.5), (2.7, 2.0), (1.5, 2.6), (0.2, 3.1), (-0.75, 3.0), (-0.95, 2.3), (-0.3, 1.95), (0.6, 1.75), (1.3, 1.3)],
                    0.12)
        with f.frame(car):
            carriage(f, p)
        # The bellows between the body and its first compartment
        a, b, c = (car @ v(-1.2, 0, 1.0, 1))[:3], (car @ v(-LONG - 0.05, 0, 1.0, 1))[:3], (head @ v(0, 0, -0.75, 1))[:3]
        f.tube("leather", curve([a, b, c, (head @ v(0, 0, -0.4, 1))[:3]], 26), [0.92 if i % 2 else 0.78 for i in range(26)], 26)
        links(f, p)
        f.block("lake", (0.22, 2.9, 0.42), (-0.95, 0, 2.55), bevel=0.04)
        f.block("gilt", (0.04, 2.7, 0.05), (-1.07, 0, 2.7))
        for s in (-1, 1):
            for c, r in ((HIP, 0.98), (SHOULDER, 0.74)):
                with f.frame(move(c[0], s * 1.2, c[2]), turn("x", 90 if s < 0 else -90)), f.turning("z", -s * p["wheel"]):
                    coach_wheel(f, r)
            limb(f, p, body, s)
        with f.frame(head):
            coach_face(f, p)
    luggage(f, p)
    r = p["roll"]
    dust = dict(floor_near=(v(-2.3 - r, -1.6, 0.6), -0.5, 0.25, 170), floor_far=(v(-2.2 - r, 1.5, 0.45), -0.25, 0.3, 165),
        floor_back=(v(-1.4 - r, -1.9, 0.6), 0.9, 0.15, 8))
    steam(f, SHEET, EDGE, dust, "floor_back", p["puffs"], 5)
    return f


def unfired(p):
    """A pose of the engine without what only an engine has: of the steam the dust on the floor is left."""
    return {**p, "puffs": tuple(q for q in p["puffs"] if q[0].startswith("floor") and q[2] > 0)}


def coach_idle(i):
    """One of its doors was not shut properly and swings; now and then a blind comes down."""
    w = i / 24 * TAU
    # Nothing drives it: it rolls to and fro on the spot
    return {**unfired(idle(i)), "wheel": REST["wheel"] + 9 * math.sin(w), "doors": (4.0, 17 - 13 * math.cos(w - 0.5), 4.0, 4.0, 4.0, 4.0),
            "blinds": {14: 0.6, 15: 1.0, 16: 0.6}.get(i, COACH["blinds"]), "gaze": (0.0, 0.25 * math.sin(w))}


CLOSED = coach_idle(0)["doors"]


def coach_hit(i):
    """Everything rattles: the blinds fly down and the doors open, and fall shut again."""
    p = unfired(hit(i))
    q = ways(i, doors={0: CLOSED, 1.6: (62, 84, 96, 60, 70, 80), 3: (74, 96, 104, 70, 80, 90), 5: (22, 40, 60, 20, 30, 40), 6.2: CLOSED, 7: CLOSED},
        blinds={0: 0.24, 1: 0.95, 2.5: 0.95, 4: 0.05, 7: 0.24})
    return {**p, **q, "gaze": (0.0, 0.0)}


def coach_strike(i):
    """As it rears its doors fly open one after another, and they all slam when it comes down on the hero."""
    p = unfired(strike(i))
    q = ways(i, doors={0: CLOSED, 2: (70, 14, 4, 60, 4, 4), 3.5: (112, 80, 14, 100, 70, 4), 5: (118, 116, 100, 110, 110, 90),
        6: (120, 120, 116, 110, 110, 110), 7: (92, 104, 116, 90, 100, 110), 8.4: (4, 6, 10, 4, 4, 4), 9.4: (22, 24, 26, 20, 20, 20), 11: CLOSED,
        13: CLOSED},
             blinds={0: 0.24, 4: 0.1, 5: 0.02, 8: 0.05, 11: 0.24, 13: 0.24})
    return {**p, **q, "gaze": (-0.25 if 6 <= i <= 9 else 0.0, 0.3 if 5 <= i <= 10 else 0.0)}


def dropped(i, start, a, b, z, long, spin):
    """Something that falls out of a door at `a` and lies at `b`, `z` over the floor there, after one more hop."""
    t = (i - start) / long
    if t <= 0:
        return (0.0, 0.0, 0.0, 0.0)
    low = floor(*b) + z
    go, hop = min(t, 1.0), min(max(t - 1.0, 0.0) / 0.5, 1.0)
    x, y = (p + (q - p) * (0.86 * go + 0.14 * hop) for p, q in zip(a, b))
    high = a[2] + (low - a[2]) * go * go + 0.5 * go * (1 - go) + 0.7 * hop * (1 - hop)
    return (x, y, high, spin * (1 - 0.94 * go - 0.06 * hop))


def coach_fall(i):
    """The doors open one after another, the luggage falls out, the blinds come down: all change."""
    p = unfired(fall(i))
    q = ways(i, doors={0: CLOSED, 2: (88, 22, 4, 60, 10, 4), 4: (112, 104, 24, 90, 60, 10), 6: (104, 112, 112, 80, 90, 60),
        9: (70, 122, 96, 40, 80, 70), 11: (92, 108, 106, 50, 80, 70), 13: (84, 112, 100, 46, 80, 70), 15: (86, 111, 102, 46, 80, 70)},
             blinds={0: 0.24, 2: 0.02, 5: 0.1, 8: 0.5, 11: 1.0, 15: 1.0})
    # Its head sinks less than that of the engine, so that the drawn blinds can be seen
    return {**p, **q, "nod": p["nod"] - float(np.interp(i, (5, 9), (0, 11))), "gaze": (0.3 if 0 < i < 6 else -0.3 if i else 0.0, 0.0),
        "wheel": 20 + (p["wheel"] - 20) * 0.3,
            "bags": (dropped(i, 3, (0.3, -1.3, 3.0), (-0.1, -2.4), 0.36, 4.0, -180), dropped(i, 5, (1.2, -1.3, 2.6), (1.05, -2.35), 0.27, 3.5, 160),
                dropped(i, 6, (2.0, -1.3, 2.1), (2.25, -2.0), 0.28, 3.0, 220))}


FOES = {
    "loco": dict(make=loco, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), **VIEW),
    "loco_coach": dict(
        make=coach, clips=dict(idle=coach_idle, hit=coach_hit, strike=coach_strike, fall=coach_fall), **{**VIEW, "room": (26, 40, 16)},
        stuffs=dict(
            choc=stuff((150, 78, 48), (54, 22, 14), 1.0, 0.5),
            custard=stuff((255, 226, 164), (98, 62, 30), 0.95, 0.3),
            canvas=stuff((226, 226, 218), (62, 58, 70), 0.8, 0.36),
            pane=stuff((255, 246, 200), (110, 70, 10), 0.8, 0.0, 0.8, True),
            cabin=stuff((248, 168, 68), (112, 52, 8), 1.0, 0.0, 0.8, True),
            blind=stuff((70, 146, 112), (12, 50, 40), 1.0, 0.36),
            tooth=stuff((255, 248, 226), (84, 62, 50), 0.6, 0.12),
            ruby=stuff((255, 70, 54), (110, 8, 10), 1.0, 0.0, 0.8, True),
            night=stuff((86, 108, 190), (16, 20, 56), 1.0, 0.45),
            glint=stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
        ),
    ),
}
