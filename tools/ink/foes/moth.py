"""The book moth: an old book that got up and flew. The covers are its wings, a smaller volume bound in behind gives the hind pair, the leaves stand
between them, and its body is what a binder has on the sewing frame: sections with their cords. It walks on bookbinder's needles, feels its way
with two quills, looks through spectacles, and the ribbon that marks the place is a tongue it keeps rolled up.

What the wings are made of is exchanged by functions: `moth(BOARD, **pose)`. `bound(TOOLING, LINING, ...)` is a board in leather, and what is on its
outer and its inner face are again functions; a wing that is no board at all takes the place of `bound`.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, Foe, about, aim, curve, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play, through

VIEW = dict(yaw=36, raised=10)
SHEET = facing(**VIEW)
NONE = 1e-4

# The big boards: how long along the spine, how far from the hinge to the fore-edge, how thick; and the small ones behind
WIDE, HIGH, THICK = 2.3, 3.0, 0.13
HIND = (1.5, 1.9)
LEAF = 2.8  # from the gutter to the fore-edge of a leaf
FEMUR, TIBIA = 1.05, 2.1
LEAVES, TURNERS, FLYERS, PUFFS = 7, 7, 10, 6

# Legs in pairs from the head on: where they hang, where the feet stand, and where they dangle in the air, as the body sees it
HIPS = tuple((x, s * 0.3, -0.3) for x in (-0.72, 0.02, 0.76) for s in (-1, 1))
FEET = ((-1.55, -1.25), (-1.35, 1.2), (0.05, -1.55), (0.3, 1.45), (1.65, -1.4), (1.8, 1.25))
DANGLE = ((-0.9, -0.75, -1.7), (-0.7, 0.75, -1.6), (0.2, -0.85, -1.9), (0.4, 0.85, -1.8), (1.5, -0.75, -1.7), (1.6, 0.75, -1.6))

REST = dict(
    at=(0.2, 0.0, 2.0),  # the middle of the spine
    yaw=0.0,
    pitch=23.0,  # the head up
    roll=0.0,  # the back toward the viewer
    near=17.0,  # how far each cover is open, in degrees from upright
    far=37.0,
    splay=14.0,  # how much farther apart they are at the tail than at the head
    sweep=(2.0, -36.0),  # each cover leaned back in its own plane
    hind=(44.0, 66.0),
    trail=(22.0, 10.0),  # the hind pair leaned back
    fan=(0.04, 0.12, 0.21, 0.31, 0.42, 0.54, 0.67),  # where the leaves stand between the covers
    curl=0.0,  # all leaves bent, degrees at the fore-edge
    turned=0.0,  # how many leaves have turned from the far side to the near one
    turning=0.0,  # 1 while those leaves are there at all
    neck=(-1.62, 0.0, 0.16),
    head=(14.0, -10.0, 0.0),  # turned to the viewer, chin up, and to the side
    quills=(0.0, 0.0),  # degrees that they are laid back
    lids=0.3,
    brow=14.0,
    gaze=(0.0, 0.0),
    tongue=1.0,  # 1 rolled up, 0 straight
    lick=0.0,  # degrees that it is raised at its root
    mark=0.0,  # 1: it lies in the open book
    tail=6.0,  # degrees that each section hangs below the one before
    wag=0.0,
    feet=FEET,
    air=0.0,  # 1: the legs dangle
    kick=0.0,
    lame=0.0,  # 1: the knees lie on the floor
    specs=0.0,  # how far the spectacles have slipped
    pages=((0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),) * FLYERS,  # loose leaves: where, how turned about y, x and z, and how large
    rays=0.0,  # the stroke itself: 0 none, else how far it has spread
    dust=((0.0, 0.0, 0.0, 0.0, 0.0),) * PUFFS,  # where, how large, and its age 0..1
)


def bent(a, b, l0, l1, way):
    """The joint between two bars from `a` toward `b` that gives toward `way`, and where the second bar ends."""
    d = b - a
    n = min(max(np.linalg.norm(d), abs(l0 - l1) + 1e-3), (l0 + l1) * 0.9995)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    way = np.array(way, float)
    return a + w * k + unit(way - w * w.dot(way)) * math.sqrt(max(l0 * l0 - k * k, 0.0)), a + w * n


def disc(r, n=28, a=0.0, b=360.0):
    t = np.radians(np.linspace(a, b, n, endpoint=b - a < 359.9))
    return np.stack([np.cos(t) * r, np.sin(t) * r], 1)


# ---------------------------------------------------------------------------------------------------------------------
# Boards
# ---------------------------------------------------------------------------------------------------------------------
def rule(f, mat, x0, y0, x1, y1, w, z, t=0.02):
    """A fillet: four gilt lines around a field."""
    for a, b, c, d in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0 + w, x0 + w, y1 - w), (x1 - w, y0 + w, x1, y1 - w)):
        f.plate(mat, [(a, b), (c, b), (c, d), (a, d)], t, z)


def bound(tooling, lining, f, s, w, h, big, main="cover", back="calf"):
    """A board in full leather with metal corners. It lies in the x-y plane of the frame: y runs from the hinge to the fore-edge, x toward the
    tail for the near one (`s` is -1) and toward the head for the far one, z is outward. `tooling` draws what is on its outer face and `lining`
    what is on the inner one; both are given the field that is free, as x0, y0, x1, y1, and where the surface is."""
    lo, hi = sorted((0.0, -s * w))
    mid, t = (lo + hi) / 2, THICK if big else 0.11
    f.block(main, (w, h, t), (mid, h / 2, 0), bevel=0.03)
    # The strip of other leather along the hinge
    strip = 0.36 if big else 0.26
    f.block(back, (w + 0.02, strip, t + 0.03), (mid, strip / 2, 0), bevel=0.02)
    f.plate("gilt", [(lo, strip), (hi, strip), (hi, strip + 0.045), (lo, strip + 0.045)], 0.02, t / 2 + 0.01)
    # Metal corners go around the fore-edge
    c = 0.52 if big else 0.4
    for a, k in ((lo, 1), (hi, -1)):
        f.plate("gilt", [(a - k * 0.03, h + 0.03), (a + k * c, h + 0.03), (a + k * c * 0.62, h - c * 0.36), (a + k * c * 0.36, h - c * 0.62),
            (a - k * 0.03, h - c)], t + 0.07)
        f.rivets("brass", [(a + k * c * 0.24, h - c * 0.24, t / 2 + 0.035)], 0.05)
    tooling(f, (lo, strip, hi, h), t / 2, big)
    m = 0.15 if big else 0.12
    lining(f, (lo + m, 0.06, hi - m, h - m), -t / 2, big)


def gilded(f, field, z, big):
    """Gilt with rules and corner pieces, and an eye in the middle."""
    x0, y0, x1, y1 = field
    e = 0.2 if big else 0.16
    rule(f, "gilt", x0 + e, y0 + 0.16, x1 - e, y1 - e, 0.042, z + 0.01)
    eye(f, ((x0 + x1) / 2, (y0 + y1) / 2), 0.62 if big else 0.4, z)
    if big:
        rule(f, "gilt", x0 + e + 0.1, y0 + 0.26, x1 - e - 0.1, y1 - e - 0.1, 0.02, z + 0.01)
        for a, k in ((x0, 1), (x1, -1)):
            for b, q in ((y0 + 0.26, 1), (y1 - e - 0.1, -1)):
                f.plate("gilt", [(a + k * (e + 0.16 + i * 0.36), b + q * (0.06 + j * 0.36)) for i,
                    j in ((0, 0), (0.75, 0.12), (0.5, 0.5), (0.12, 0.75))], 0.02, z + 0.01)


def marbled(f, field, z, big):
    """Marbled paper, combed."""
    x0, y0, x1, y1 = field
    f.block("marble", (x1 - x0, y1 - y0, 0.02), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.008))
    rows, arches = (9, 5) if big else (6, 4)
    a = np.linspace(x0 + 0.02, x1 - 0.02, 49)
    arch = 0.17 * np.abs(np.sin((a - x0) / (x1 - x0) * arches * math.pi))
    for i in range(rows):
        up = y0 + 0.2 + (y1 - y0 - 0.38) * (i + 0.5) / rows
        f.ribbon(("comb1", "comb2", "comb3")[i % 3], np.stack([a, up + arch, a * 0 + z - 0.026], 1), 0.1, 0.01, side=(0, 1, 0))


def eye(f, at, r, z):
    """What a binder tools in the middle of a cover, and what a moth has there: an eye."""
    with f.frame(move(at[0], at[1], z + 0.012)):
        star = [(math.cos(i / 32 * TAU) * r * (1.0 if i % 2 else 0.8), math.sin(i / 32 * TAU) * r * (1.0 if i % 2 else 0.8)) for i in range(32)]
        f.plate("gilt", star, 0.02)
        f.plate("lake", disc(r * 0.68), 0.02, 0.014)
        f.annulus("gilt", disc(r * 0.5), r * 0.4, 0.02, None)
        f.plate("hole", disc(r * 0.34, 20), 0.02, 0.02)
        f.plate("paper", disc(r * 0.1, 10) + (-r * 0.1, r * 0.12), 0.02, 0.034)


def hinged(root, s, open_, splay, sweep):
    """The frame of a board: hinged at `root` in the frame of the body and open by `open_` degrees from upright."""
    a = math.radians(open_)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = (-s, 0, 0), (0, s * math.sin(a), math.cos(a)), (0, s * math.cos(a), -math.sin(a))
    return move(*root) @ turn("z", s * splay) @ m @ turn("z", s * sweep)


# ---------------------------------------------------------------------------------------------------------------------
# Leaves
# ---------------------------------------------------------------------------------------------------------------------
def leaf_way(lean, bend, long=LEAF, n=16):
    """From the gutter to the fore-edge, across the spine. `lean` is the way it stands (- near, + far, degrees from upright), `bend` how much more
    the free edge leans."""
    p = [v(0, 0, 0)]
    for i in range(n - 1):
        t = (i + 0.5) / (n - 1)
        a = math.radians(lean * (0.3 + 0.7 * min(t * 4, 1)) + bend * t * t)
        p.append(p[-1] + v(0, math.sin(a), math.cos(a)) * long / (n - 1))
    return np.array(p)


def down(p, i):
    """How leaf `i` of those that turn lies on the near cover."""
    return -p["near"] + 5 + 0.9 * i


def place(p):
    """Where the ribbon lies in the end, as the body sees it: past the head, into the gutter and out over the last leaf that turned."""
    leaf = leaf_way(down(p, TURNERS - 1), 0.0) + v(0, 0, 0.42 + 0.02 + 0.012 * TURNERS)
    n = len(leaf) - 1
    out = [v(-2.3, -0.8, 0.1), v(-1.65, -0.95, 0.55), v(-1.05, -0.45, 1.05)]
    out += [np.array([np.interp(t * n, np.arange(n + 1), leaf[:, k]) for k in range(3)]) + v(x, 0, 0.06) for x,
        t in ((-0.55, 0.12), (-0.2, 0.4), (0.12, 0.7), (0.3, 1.0))]
    return out


def printed(f, way, wide, seed=0, face=(1, -1), plate=False):
    """A page of print on one or both faces. The lines run along the spine, for they are to look like lines to whoever stands before the open
    book. Page `plate` has a picture."""
    rng = np.random.default_rng(seed)
    for s in face:
        top = 0.86 if s < 0 else 0.2  # the far page is read from the fore-edge down, the near one from the gutter
        step, count = (-0.062, 11) if s < 0 else (0.09, 8)
        with f.named("print"):
            for i in range(count):
                t = top + step * i
                u0 = -0.16 if i < 3 or plate and i in (4, 5, 6, 7) else -0.38
                u1 = rng.uniform(-0.1, 0.2) if i in (3, count - 1) else 0.38
                cut = u0 + (u1 - u0) * rng.uniform(0.3, 0.7)
                for b, c in ((u0, cut - 0.015), (cut + 0.015, u1)):
                    f.ribbon("ink", way, wide, 0.008, side=(1, 0, 0), u=(b, c), span=(t - 0.011, t + 0.011), lift=s * 0.02)
        a, b = sorted((top - step * 0.3, top + step * 2.3))
        f.ribbon("lake", way, wide, 0.01, side=(1, 0, 0), u=(-0.38, -0.2), span=(a, b), lift=s * 0.02)
        a, b = sorted((top + step * 3.8, top + step * 7.2))
        with f.frame(scale(1.0 if plate else NONE)):
            f.ribbon("lens", way, wide, 0.01, side=(1, 0, 0), u=(-0.38, -0.2), span=(a, b), lift=s * 0.02)


def leaves(f, p):
    """The book itself, open between the covers."""
    wide = 1.96
    for i, q in enumerate(p["fan"]):
        room = p["near"] + p["far"]
        inset = min(3.0, room / 4)
        lean = -p["near"] + inset + (room - 2 * inset) * q
        way = leaf_way(lean, p["curl"] + min(room / 50, 1) * 14 * (q - 0.4)) + v(0.08, 0.4 * (i / (LEAVES - 1) - 0.5), 0)
        # They go with the covers when these are swept back or ahead
        sweep = (p["sweep"][0] - REST["sweep"][0]) * (1 - q) + min(p["sweep"][1] - REST["sweep"][1], 0.0) * q
        a = math.radians(lean)
        with f.frame(about((-0.95, 0, 0), (0, math.cos(a), -math.sin(a)), sweep)):
            f.ribbon("leaf2" if i % 2 else "leaf", way, wide, 0.025, side=(1, 0, 0))
            # Only two of them are ever seen from the front
            if i in (1, 2):
                printed(f, way, wide, seed=i, face=(1,) if i == 1 else (-1,), plate=i == 2)
    # Those that turn by themselves in the end are not there before. Each starts before the last one is down, and its free edge comes after
    for i in range(TURNERS):
        q = min(max((p["turned"] - 0.72 * i) / 2.7, 0.0), 1.0)
        q = q * q * (3 - 2 * q)
        a, b = p["far"] - 7 - 0.8 * i, down(p, i)
        way = leaf_way(a + (b - a) * q, 70 * math.sin(math.pi * q) * (1 - 0.7 * q)) + v(0.08, 0, 0.02 + 0.012 * i)
        with f.frame(scale(1.0 if p["turning"] > 0.5 else NONE)):
            f.ribbon("leaf2" if i % 2 else "leaf", way, wide, 0.025, side=(1, 0, 0))
            printed(f, way, wide, seed=20 + i, plate=i in (2, 6))


def loose(f, p):
    """Leaves that have come out."""
    for i, (x, y, z, a, b, c, size) in enumerate(p["pages"]):
        with f.passing(move(x, y, z), turn("z", c), turn("x", b), turn("y", a), scale(max(size, NONE))):
            w = 9.0 * (1 if i % 2 else -1)
            t = np.linspace(-1, 1, 14)
            way = np.stack([t * 0.62, t * 0, 0.02 * w * t * t - 0.05 * np.sin(t * 2.2)], 1)
            f.ribbon("leaf2" if i % 3 == 1 else "leaf", way, 0.95, 0.02, side=(0, 1, 0))
            rng = np.random.default_rng(i)
            for s in (1, -1):
                for k in range(5):
                    u = 0.36 - 0.18 * k
                    f.ribbon("ink", way, 0.95, 0.008, side=(0, 1, 0), u=(u - 0.022, u + 0.022), span=(0.12, rng.uniform(0.6, 0.88)), lift=s * 0.018)


# ---------------------------------------------------------------------------------------------------------------------
# Body
# ---------------------------------------------------------------------------------------------------------------------
def thorax(f):
    """The back of the book, with raised bands; it carries the covers."""
    with f.frame(aim((-1.02, 0, 0), (1, 0, 0)), scale(0.94, 1.0, 1.0)):
        f.lathe("calf", [(0.1, -0.02), (0.4, -0.02), (0.47, 0.05), (0.52, 0.5), (0.53, 1.1), (0.5, 1.8), (0.44, 2.16), (0.1, 2.2)], 28)
        for z in (0.16, 0.62, 1.08, 1.54, 2.0):
            r = float(np.interp(z, [0, 0.5, 1.1, 1.8, 2.16], [0.46, 0.52, 0.53, 0.5, 0.45]))
            f.lathe("gilt", [(r - 0.02, -0.07 + z), (r + 0.05, -0.045 + z), (r + 0.05, 0.045 + z), (r - 0.02, 0.07 + z)], 28)
    # The leather of the hinges
    for s in (-1, 1):
        f.tube("calf", [(-0.98, s * 0.24, 0.42), (0.1, s * 0.26, 0.44), (1.14, s * 0.24, 0.4)], 0.12, 10)


def abdomen(f, p):
    """Sections as they come from the sewing frame, tied on two cords whose ends hang loose."""
    at, a, side = v(1.2, 0, 0.0), 0.0, 0.0
    sizes = (0.46, 0.5, 0.5, 0.46, 0.41, 0.35, 0.28, 0.2)
    spine, frames_ = [], []
    for i, r in enumerate(sizes):
        way = v(math.cos(math.radians(a)) * math.cos(math.radians(side)), math.sin(math.radians(side)), -math.sin(math.radians(a)))
        step = 0.31 - 0.012 * i
        m = aim(at + way * step / 2, way, up=(0, 0, 1))
        with f.frame(m):
            # Folded below, open above
            u = [(r * 0.86, -r * 0.8), (r * 0.86, r * 0.8), (0.0, r * 0.98), (-r * 0.55, r * 0.82), (-r * 0.9, r * 0.4), (-r, 0.0),
                (-r * 0.9, -r * 0.4), (-r * 0.55, -r * 0.82), (0.0, -r * 0.98)]
            if i % 2:
                f.plate("lake", u, step * 0.72)
            else:
                for k in (-1, 0, 1):
                    f.plate("section", np.array(u) * (1.0 if k else 1.06), step * 0.2, k * step * 0.27)
            f.plate("hole", np.array(u) * 0.8, step * 1.02)
        frames_.append((m, r))
        at = at + way * step
        a += p["tail"]
        side += p["wag"]
    for s in (-1, 1):
        cord = [(m @ v(-r * 0.42, s * r * 1.0, 0, 1))[:3] for m, r in frames_]
        m, r = frames_[-1]
        cord += [(m @ v(-r * 0.6 - 0.02, s * r * 1.5, 0.3, 1))[:3], (m @ v(-r * 0.6 - 0.1, s * r * 2.4, 0.46, 1))[:3]]
        f.tube("thread", curve(cord, 40), 0.045, 8)


def ruff(f):
    """Around the neck of a moth there is down; here it is paper, torn into tongues."""
    for row, (x, r, long, lean, n) in enumerate(((-1.06, 0.42, 0.56, 0.3, 17), (-1.22, 0.36, 0.5, 0.75, 15))):
        for i in range(n):
            a = (i + 0.5 * row) / n * TAU
            out = v(0, math.cos(a), math.sin(a))
            d = unit(out + v(-lean + 0.12 * math.sin(i * 2.4), 0, 0))
            with f.frame(aim(v(x, 0, 0.04) + out * r, unit(np.cross(d, np.cross(v(-1, 0, 0), d))), up=d)):
                k = long * (0.9 + 0.16 * math.sin(i * 3.7 + row))
                f.plate("section" if (i + row) % 2 else "leaf",
                    [(0, -0.09), (k * 0.6, -0.14), (k, -0.04), (k * 0.86, 0.02), (k * 0.97, 0.08), (k * 0.6, 0.14), (0, 0.09)], 0.035)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
def quill(f, base, way, long, bow, mat):
    """A quill pen standing in its little inkpot."""
    base, way = v(*base), unit(v(*way))
    seen = unit(v(-0.75, -0.65, 0.1))
    side = unit(np.cross(way, seen))
    path = curve([base, base + way * long * 0.4 + side * bow * 0.35, base + way * long * 0.75 + side * bow * 0.1,
        base + way * long * 0.97 - side * bow * 0.9], 44)
    d = np.gradient(path, axis=0)
    across = np.array([unit(np.cross(q, seen)) for q in d])
    # A feather has two unequal halves and is never quite whole
    broad = np.interp(np.linspace(0, 1, 44), np.linspace(0, 1, 20),
        [0, 0, 0, 0, 0.03, 0.22, 0.31, 0.35, 0.37, 0.38, 0.24, 0.37, 0.38, 0.36, 0.34, 0.2, 0.3, 0.25, 0.17, 0.02])
    f.ribbon(mat, path, broad, 0.03, side=across, u=(0.0, 0.8))
    f.ribbon(mat, path, broad * 0.9, 0.03, side=across, u=(-0.45, 0.0))
    f.tube("boxwood", path + seen * 0.02, [0.06, 0.055, 0.045, 0.03, 0.015], 8)
    for k in range(9):
        i = 13 + 3 * k
        for u in (0.66, -0.36):
            a, b = path[i] + seen * 0.03, path[min(i + 3, 43)] + across[i] * broad[i] * u * (1 if u > 0 else 0.9) + seen * 0.03
            w = unit(np.cross(b - a, seen)) * 0.012
            f.add("stroke", [a - w, a + w, b + w * 0.4, b - w * 0.4], [(0, 1, 2), (0, 2, 3)])
    with f.frame(aim(base, way)):
        f.lathe("brass", [(0.05, -0.16), (0.16, -0.14), (0.18, 0.0), (0.12, 0.09), (0.15, 0.13), (0.06, 0.13)], 16)


def spectacles(f, p):
    r = 0.29
    slip = p["specs"]
    with f.frame(move(-0.1 * slip, 0, -0.2 * slip), turn("x", 16 * slip)):
        for s in (-1, 1):
            m = aim((-0.5, s * 0.305, 0.1), (-1, s * 0.34, 0.05))
            with f.frame(m):
                f.ring("gilt", r, 0.05, segs=28, thin=10)
            tip = (m @ v(0, s * -r, 0, 1))[:3]
            f.tube("gilt", curve([m[:3, 3] + v(0.04, s * r * 0.95, 0.03), (-0.14, s * 0.66, 0.16), (0.2, s * 0.6, 0.14), (0.34, s * 0.56, -0.02)],
                14), 0.032, 8)
        f.tube("gilt", curve([(-0.57, -0.06, 0.12), (-0.62, 0, 0.18), (-0.57, 0.06, 0.12)], 8), 0.04, 8)


def looks(f, p):
    """The eyes, large behind the glass."""
    r = 0.27
    gx, gy = p["gaze"]
    for s in (-1, 1):
        with f.frame(aim((-0.47, s * 0.3, 0.1), (-1, s * 0.34, 0.05))):
            f.lathe("lens", [(r, -0.12), (r, 0.0), (r * 0.7, 0.03), (0.02, 0.04)], 24)
            f.plate("iris", disc(0.15, 18) + (gy, gx), 0.02, 0.052)
            f.plate("hole", disc(0.095, 16) + (gy * 1.15, gx * 1.15), 0.02, 0.066)
            f.plate("paper", disc(0.035, 8) + (gy + 0.06, gx + 0.05), 0.02, 0.08)
            # The upper lid comes down like a blind, lower toward the nose when it is cross
            cut = r * (1.0 - 2 * min(max(p["lids"], 0.0), 1.0))
            t = math.acos(max(min(cut / r, 0.999), -0.999))
            with f.frame(turn("z", -s * p["brow"])):
                f.plate("lid", np.vstack([disc(r, 18, -math.degrees(t), math.degrees(t) + 1e-3)]), 0.03, 0.095)


def tongue_way(p, n=72):
    """In the plane of the head, from the mouth on: straight when it is let out, else rolled up tighter toward its end."""
    long, roll = 3.3, p["tongue"]
    a, at, out = math.radians(196 - p["lick"]), v(-0.56, 0, -0.26), []
    for i in range(n):
        t = i / (n - 1)
        out.append(at)
        bend = 0.9 * roll + (1.55 + 5.4 * t * t) * max(t - 0.16, 0) / max(t - 0.16 + 0.05, 1e-6) * roll * 1.0
        a += bend * TAU * 0.62 / n
        at = at + v(math.cos(a), 0, math.sin(a)) * long / n
    return np.array(out)


def head_at(p, body):
    yaw, pitch, roll = p["head"]
    return body @ move(*p["neck"]) @ turn("z", yaw) @ turn("y", pitch) @ turn("x", roll) @ scale(1.22)


def head(f, p):
    """The knob of a binder's awl, turned in boxwood."""
    with f.frame(aim((0.5, 0, 0), (-1, 0, 0))):
        f.lathe("boxwood", [(0.2, -0.04), (0.34, 0.02), (0.36, 0.1), (0.44, 0.2), (0.54, 0.36), (0.57, 0.55), (0.52, 0.78), (0.38, 0.96),
            (0.18, 1.05), (0.04, 1.06)], 30)
        f.lathe("lake", [(0.35, 0.08), (0.42, 0.11), (0.42, 0.17), (0.37, 0.2)], 28)
    f.ball("lid", (-0.5, 0, -0.27), (0.14, 0.17, 0.09), 14)
    looks(f, p)
    spectacles(f, p)
    a, b = p["quills"]
    for s, mat, deg, way, long in ((1, "plume2", b, (-0.8, 0.5, 1.0), 2.35), (-1, "plume", a, (-1.3, -0.1, 0.85), 2.6)):
        at = (-0.06, s * 0.24, 0.5)
        with f.frame(about(at, (0, 1, 0), deg)):
            quill(f, at, way, long, 0.3 * (1 if s < 0 else 0.8), mat)


# ---------------------------------------------------------------------------------------------------------------------
# Legs
# ---------------------------------------------------------------------------------------------------------------------
def leg(f, body, i, p):
    """Two needles: the upper one goes through the eye of the lower."""
    s = -1 if i % 2 == 0 else 1
    hip = (body @ v(*HIPS[i], 1))[:3]
    x, y = p["feet"][i]
    k = math.radians(p["kick"]) * math.sin(i * 2.1 + 1)
    down = v(DANGLE[i][0] + 1.2 * math.sin(k), DANGLE[i][1], DANGLE[i][2])
    foot = v(x, y, 0.0) * (1 - p["air"]) + (body @ v(*down, 1))[:3] * p["air"]
    way = body[:3, :3] @ v((-0.45, 0.05, 0.6)[i // 2], s * 0.75, 0.9) * (1 - p["lame"]) + v((-1, 0.6, 1)[i // 2], 0, 0) * p["lame"]
    knee, foot = bent(hip, foot, FEMUR, TIBIA, way)
    foot = v(foot[0], foot[1], max(foot[2], 0.0))
    f.ball("brass", hip, 0.17, 14)
    d, e = unit(knee - hip), unit(foot - knee)
    f.rod("needle", hip, knee + d * 0.1, 0.1, 0.085, 12)
    out = unit(np.cross(e, np.cross(way, e)))
    f.tube("needle", curve([knee, knee + (foot - knee) * 0.45 + out * 0.09, foot], 20), [0.1, 0.095, 0.085, 0.065, 0.02], 12)
    # The eye, with the end of a thread in it
    with f.frame(aim(knee, d, up=-e)):
        a = np.linspace(0, TAU, 19)
        f.tube("needle", np.stack([np.cos(a) * 0.2 - 0.12, np.sin(a) * 0.12, a * 0], 1), 0.05, 8, up=(0, 0, 1), caps=False)
    f.tube("redthread", curve([knee - e * 0.12, knee - e * 0.05 + out * 0.2 + v(0, 0, -0.1), knee + out * 0.16 + v(0, 0, -0.42)], 12), 0.03, 6)


def rays(f, at, age):
    """What one sees when two boards are clapped together: strokes that fly apart from the fore-edge."""
    with f.frame(move(*at), SHEET, scale(1.0 if 0 < age < 1 else NONE)):
        for i, deg in enumerate((96, 122, 150, 178, 206, 234, 262)):
            a = math.radians(deg)
            r0 = 0.2 + 0.7 * age + (0.55 if i in (0, 6) else 0.25 if i in (1, 5) else 0)
            r1 = r0 + (0.45 if i % 2 else 0.75) * (1 - age) + 0.02
            d, n = v(math.cos(a), math.sin(a)), v(-math.sin(a), math.cos(a)) * 0.075 * (1 - 0.6 * age)
            f.plate("flash", [d * r0, d * (r0 * 0.7 + r1 * 0.3) + n, d * r1, d * (r0 * 0.7 + r1 * 0.3) - n], 0.02)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
def moth(board, **change):
    p = {**REST, **change}
    f = Foe()
    body = move(*p["at"]) @ turn("z", p["yaw"]) @ turn("y", p["pitch"]) @ turn("x", p["roll"])
    skull = head_at(p, body)
    for i in range(6):
        leg(f, body, i, p)
    with f.frame(body):
        thorax(f)
        abdomen(f, p)
        ruff(f)
        for s, open_, sweep in ((-1, p["near"], p["sweep"][0]), (1, p["far"], p["sweep"][1])):
            with f.frame(hinged((-1.0, s * 0.26, 0.42), s, open_, p["splay"], sweep)):
                board(f, s, WIDE, HIGH, True)
        for s, open_, sweep in ((-1, p["hind"][0], p["trail"][0]), (1, p["hind"][1], p["trail"][1])):
            with f.frame(hinged((0.95, s * 0.24, 0.3), s, open_, p["splay"], sweep)):
                board(f, s, *HIND, False, "calf", "cover")
        with f.frame(move(0, 0, 0.42)):
            leaves(f, p)
    with f.frame(skull):
        head(f, p)
    # The tongue is built where the creature stands, since it can be laid in the book
    way = tongue_way(p) @ skull[:3, :3].T + skull[:3, 3]
    way[:, 2] = np.maximum(way[:, 2], 0.06)
    lies = curve([way[0], *((body @ v(*q, 1))[:3] for q in place(p))], len(way))
    up = body[:3, :3] @ v(0, -math.sin(math.radians(p["near"])), 0.6)
    k = p["mark"]
    along = np.gradient(lies, axis=0)
    side = np.array([unit(skull[:3, 1] * (1 - k) + unit(np.cross(q, up)) * k) for q in along])
    bow = v(0, 0, 1.6) * math.sin(math.pi * min(k, 1.0))
    f.ribbon("silk", way * (1 - k) + lies * k + np.sin(np.linspace(0, math.pi, len(way)))[:, None] * bow, 0.25, 0.035, side=side)
    loose(f, p)
    rays(f, (body @ v(0.15, 0, 3.3, 1))[:3], p["rays"])
    for i, (x, y, z, size, age) in enumerate(p["dust"]):
        wisp(f, SHEET, (x, y, z), size, age, seed=i)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """The covers breathe; the tongue uncurls a little and rolls up again, and once it blinks."""
    w = i / 24 * TAU
    s, late, later = math.sin(w), math.sin(w - 0.7), math.sin(w - 1.4)
    x, y, z = REST["at"]
    yaw, pitch, roll = REST["head"]
    return dict(
        near=REST["near"] + 6.0 * s, far=REST["far"] + 7.0 * s, hind=(REST["hind"][0] + 4 * late, REST["hind"][1] + 4 * late),
        at=(x, y, z + 0.025 * late), curl=-3.0 * late,
        tongue=1.0 - 0.2 * (1 - math.cos(w - 0.5)), lick=3 * later, head=(yaw, pitch + 1.6 * later, roll),
        quills=(2.4 * later, 2.0 * math.sin(w - 2.0)), tail=REST["tail"] + 0.5 * late,
        lids={16: 0.65, 17: 1.0, 18: 0.6}.get(i, REST["lids"]),
    )


START = {**REST, **idle(0)}
NOWHERE = (0.0,) * 7
MIDDLE = v(0.1, 0.0, 3.2)  # where loose leaves come from


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """It claps its covers half shut before its face, too late: leaves fly out of it."""
    x, y, z = START["at"]
    back = dict(at=(x + 0.2, y, z - 0.2), pitch=30.0, near=4.0, far=8.0, sweep=(-30.0, -52.0), splay=4.0, hind=(70.0, 84.0), head=(2.0, 12.0, -8.0),
                quills=(46.0, 40.0), lids=0.0, brow=-14.0, tongue=0.2, lick=26.0, specs=0.9, tail=-3.0, curl=10.0)
    over = dict(at=(x + 0.12, y, z - 0.1), pitch=16.0, near=38.0, far=58.0, sweep=(6.0, -28.0), splay=16.0, hind=(30.0, 54.0),
                head=(20.0, -16.0, 6.0), quills=(-16.0, -14.0), lids=0.06, brow=-8.0, tongue=0.45, lick=-14.0, specs=0.5, tail=10.0, curl=-14.0)
    fore = dict(at=(x - 0.03, y, z + 0.02), pitch=25.0, near=12.0, far=30.0, quills=(5.0, 6.0), lids=0.5, brow=18.0, tongue=1.05, specs=0.12,
                tail=5.0, curl=4.0)
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, {})], pages=thrown(i, 7))


def thrown(i, end):
    """The leaves of a blow: out in all directions, and gone, edge on, before the clip is over."""
    out = []
    for k in range(FLYERS):
        rng = np.random.default_rng(60 + k)
        a = math.radians((172, 148, 128, 112, 98, 84, 70, 52, 32, 10)[k] + rng.uniform(-6, 6))
        far, spin, aside = rng.uniform(2.1, 3.1) if k % 2 else rng.uniform(1.3, 2.1), rng.uniform(-1, 1), rng.uniform(-0.4, 1.2)
        t = max(i - 0.35 - 0.1 * (k % 3), 0.0) / (end - 0.35)
        go = 1 - (1 - min(t * 1.7, 1.0)) ** 2.4
        size = 0.0 if i == 0 or i >= end else min(1.0, 0.5 + go) * (1 - max(t - 0.62, 0) / 0.38) ** 0.6
        at = MIDDLE + v(math.cos(a) * 0.95, 0, math.sin(a)) * (0.3 + far * go) + v(0, aside * go, -1.1 * t * t)
        out.append((*at.tolist(), 50 * math.sin(2.6 * t + 2 * k), 62 + 34 * math.sin(3.4 * t + 1.3 * k), 40 * spin + 90 * go * (1 if k % 2 else -1),
            size) if size > 0 else NOWHERE)
    return tuple(out)


def strike(i):
    """It crouches, throws itself up with its covers wide open, and shuts them on the hero as one shuts a book on a fly."""
    x, y, z = START["at"]
    crouch = dict(at=(x + 0.14, y, z - 0.38), pitch=17.0, near=34.0, far=54.0, hind=(56.0, 78.0), sweep=(8.0, -22.0), head=(20.0, -2.0, 0.0),
                  lids=0.5, brow=26.0, tongue=1.25, tail=10.0, air=0.0, curl=-8.0)
    rear = dict(at=(x + 0.08, y, z + 0.5), pitch=34.0, near=58.0, far=64.0, hind=(70.0, 82.0), sweep=(0.0, -6.0), splay=6.0,
                head=(26.0, -20.0, 0.0), lids=0.1, brow=22.0, tongue=1.1, tail=13.0, air=0.6, curl=-24.0)
    dive = dict(at=(x - 0.42, y, z + 1.02), pitch=-46.0, near=52.0, far=56.0, hind=(40.0, 46.0), trail=(62.0, 58.0), sweep=(0.0, 0.0), splay=0.0,
                head=(20.0, 32.0, 0.0), lids=0.0, brow=20.0, tongue=0.8, lick=10.0, tail=-3.0, air=1.0, curl=-16.0, kick=20.0)
    clap = dict(at=(x - 1.2, y, z + 0.78), pitch=-77.0, near=0.5, far=0.5, hind=(8.0, 10.0), trail=(84.0, 80.0), sweep=(0.0, 0.0), splay=0.0,
                head=(16.0, 58.0, 0.0), lids=0.6, brow=26.0, tongue=1.5, lick=46.0, tail=-8.0, air=1.0, curl=0.0, kick=-30.0)
    hold = {**clap, "at": (x - 1.14, y, z + 0.68), "pitch": -82.0, "tail": -14.0, "tongue": 1.6, "kick": -46.0, "lids": 0.85}
    open_ = dict(at=(x - 0.55, y, z + 0.9), pitch=-30.0, near=44.0, far=48.0, hind=(56.0, 66.0), trail=(40.0, 30.0), sweep=(0.0, -8.0), splay=4.0,
                 head=(16.0, 18.0, 0.0), lids=0.2, brow=18.0, tongue=0.85, tail=8.0, air=1.0, curl=12.0, kick=10.0)
    land = dict(at=(x + 0.02, y, z - 0.2), pitch=26.0, near=30.0, far=50.0, hind=(56.0, 74.0), tail=4.0, air=0.0, curl=-6.0)
    puff = tuple((*q, size, (i - 6.7 - d) / 4.6) if 0 < i - 6.7 - d < 4.6 else NOWHERE[:5] for q, size, d in DUST)
    # The feelers keep clear of the leaves, and the far one of the edge of the sheet
    feel = [(0, START["quills"]), (2, (22.0, 20.0)), (4, (34.0, 32.0)), (6, (12.0, -2.0)), (7, (-10.0, -60.0)), (8, (-20.0, -50.0)),
            (9, (-14.0, -52.0)), (10, (10.0, 8.0)), (12, (-8.0, -8.0)), (13, START["quills"])]
    return act(i, [(0, {}), (2, crouch), (4, rear), (6, dive), (7, clap), (8, hold), (10, open_), (12, land), (13, {})], quills=through(feel, i),
               dust=puff, rays={7: 0.12, 8: 0.42}.get(i, 0.0))


# Dust out of an old book: where, how large and how late
DUST = (((-3.0, 0.9, 4.7), 0.8, 0.0), ((-3.0, 1.6, 2.4), 0.8, 0.1), ((-2.3, 1.2, 5.2), 0.72, 0.2), ((-2.2, 1.8, 1.6), 0.66, 0.3),
    ((-1.5, 1.4, 5.0), 0.56, 0.5), ((-1.1, 2.0, 1.2), 0.52, 0.6))


def fall(i):
    """The needles give way, and it falls open on its back, as a book does. The leaves turn by themselves until the ribbon marks the place."""
    x, y, z = START["at"]
    jolt = dict(at=(x + 0.12, y, z + 0.12), pitch=34.0, near=6.0, far=16.0, head=(8.0, -26.0, -6.0), quills=(30.0, 26.0), lids=0.0, brow=-14.0,
                tongue=0.5, lick=20.0, specs=0.5, tail=0.0, curl=8.0)
    give = dict(at=(x + 0.1, y + 0.5, z - 0.75), pitch=8.0, roll=8.0, yaw=-4.0, near=48.0, far=52.0, sweep=(0.0, -14.0), splay=6.0,
                hind=(66.0, 76.0), head=(16.0, 4.0, 6.0), quills=(-20.0, -16.0), lids=0.1, brow=-12.0, tongue=0.7, specs=0.6, tail=4.0,
                curl=-26.0, fan=SHUT, feet=SLID)
    crash = dict(at=(x + 0.1, y + 1.5, 0.52), pitch=0.0, roll=20.0, yaw=-12.0, near=86.0, far=62.0, sweep=(0.0, 0.0), splay=0.0, hind=(84.0, 80.0),
                 trail=(14.0, 10.0), head=(10.0, -6.0, 0.0), neck=(-1.62, 0.0, 0.2), quills=(18.0, 14.0),
            lids=0.2, brow=-14.0, tongue=0.45, lick=10.0, specs=1.0,
                 tail=0.0, curl=0.0, fan=SHUT, feet=FLAT, lame=1.0)
    bounce = {**crash, "at": (x + 0.1, y + 1.5, 0.62), "near": 76.0, "far": 44.0, "hind": (72.0, 66.0), "quills": (-14.0, -12.0),
        "head": (14.0, 6.0, 4.0), "tongue": 0.4, "lids": 0.4}
    lie = {**crash, "near": 86.0, "far": 56.0, "quills": (4.0, 8.0), "head": (12.0, 2.0, 8.0), "tongue": 0.6, "lids": 0.7, "brow": -8.0}
    end = {**lie, "quills": (-14.0, -8.0), "head": (12.0, 8.0, 12.0), "lids": 1.0, "brow": 0.0}
    turned = max(i - 6.6, 0.0)
    return act(i, [(0, {}), (2, jolt), (5, give), (7, crash), (8, bounce), (10, lie), (14, end), (15, end)], turned=turned,
        turning=1.0 if i >= 7 else 0.0, mark=float(np.interp(i, [10, 14], [0, 1])), pages=scattered(i - 6.5))


def scattered(t):
    """Four leaves that jump out when it hits the floor, sail to and fro and come to lie around it."""
    out = [NOWHERE] * FLYERS
    for k, (x, y, c, far) in enumerate(((-2.7, 1.2, 24.0, 6.5), (2.75, 0.75, -30.0, 7.5), (-2.05, -0.3, 70.0, 8.2), (2.1, 0.1, 12.0, 5.5))):
        if t > 0:
            q = min(t / far, 1.0)
            left = 1 - q
            sway = math.sin(q * 9 + k) * left
            z = 0.05 + 0.03 * k + (0.6 + 9.0 * q) * left ** 1.5
            out[k] = (0.2 + (x - 0.2) * (1 - left**1.8) + 0.35 * sway, 1.2 + (y - 1.2) * (1 - left**1.8), z, 46 * sway,
                40 * math.sin(q * 7 + 2 * k) * left, c + 160 * left * (1 if k % 2 else -1), min(1.0, 0.5 + t))
    return tuple(out)


SHUT = (0.0, 0.02, 0.92, 0.94, 0.96, 0.98, 1.0)
SLID = ((-1.75, -1.5), (-1.5, 1.6), (0.05, -1.75), (0.4, 1.9), (1.85, -1.5), (2.0, 1.7))
FLAT = ((-2.2, -0.6), (-1.9, 3.2), (0.1, -1.7), (0.5, 4.2), (2.4, -0.9), (2.6, 3.4))


FOES = {
    "moth": dict(
        make=functools.partial(moth, functools.partial(bound, gilded, marbled)), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
        room=(110, 20, 12), **VIEW,
        stuffs={
            "cover": stuff((112, 178, 140), (16, 48, 40), 1.0, 0.42),
            "calf": stuff((222, 74, 60), (70, 10, 14), 1.0, 0.36),
            "marble": stuff((236, 150, 140), (92, 30, 40), 1.0, 0.25, 0.7),
            "comb1": stuff((255, 238, 200), (92, 60, 34), 1.0, 0.0, 0.35),
            "comb2": stuff((168, 60, 92), (84, 16, 34), 1.0, 0.0, 0.35),
            "comb3": stuff((84, 146, 168), (18, 46, 66), 1.0, 0.0, 0.35),
            "needle": stuff((232, 238, 248), (34, 42, 64), 0.8, 0.3),
            "plume": stuff((250, 238, 212), (92, 66, 40), 1.0, 0.0, 0.8, True),
            "plume2": stuff((176, 192, 214), (44, 50, 78), 1.0, 0.0, 0.8, True),
            "silk": stuff((216, 46, 56), (76, 8, 18), 1.0, 0.0, 0.8, True),
            "flash": stuff((255, 236, 170), (150, 90, 20), 1.0, 0.0, 0.8, True),
            "leaf": stuff((244, 228, 198), (78, 60, 52), 1.0, 0.25, 0.8, True),
            "leaf2": stuff((226, 204, 172), (78, 60, 52), 1.0, 0.25, 0.8, True),
            "section": stuff((222, 200, 178), (70, 48, 50), 1.0, 0.0, 0.8, True),
            "lens": stuff((255, 240, 176), (110, 72, 14), 0.9, 0.0, 0.7, True),
            "iris": stuff((232, 132, 44), (120, 44, 8), 1.0, 0.0, 0.6, True),
            "lid": stuff((206, 150, 86), (84, 44, 16), 1.0, 0.3, 0.8),
        },
    ),
}
