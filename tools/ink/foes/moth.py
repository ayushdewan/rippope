"""The book moth: an old book that got up and flew. The covers are its wings, a smaller volume bound in behind gives the hind pair, the leaves stand
between them, and its body is what a binder has on the sewing frame: sections with their cords. It walks on bookbinder's needles, feels its way
with two quills, looks through spectacles, and the ribbon that marks the place is a tongue it keeps rolled up.

What the wings are made of is exchanged by functions: `moth(BOARD, **pose)`. `bound(TOOLING, LINING, ...)` is a board in leather, and what is on its
outer and its inner face are again functions; a wing that is no board at all takes the place of `bound`. The other parts can be exchanged in the same
way, as the moths at the end of the file do.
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


def leaves(f, p, page=printed, first="leaf"):
    """The book itself, open between the covers. The leaf next to the near one is made of `first`."""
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
            f.ribbon("leaf2" if i % 2 else "leaf" if i else first, way, wide, 0.025, side=(1, 0, 0))
            # Only two of them are ever seen from the front
            if i in (1, 2):
                page(f, way, wide, seed=i, face=(1,) if i == 1 else (-1,), plate=i == 2)
    # Those that turn by themselves in the end are not there before. Each starts before the last one is down, and its free edge comes after
    for i in range(TURNERS):
        q = min(max((p["turned"] - 0.72 * i) / 2.7, 0.0), 1.0)
        q = q * q * (3 - 2 * q)
        a, b = p["far"] - 7 - 0.8 * i, down(p, i)
        way = leaf_way(a + (b - a) * q, 70 * math.sin(math.pi * q) * (1 - 0.7 * q)) + v(0.08, 0, 0.02 + 0.012 * i)
        with f.frame(scale(1.0 if p["turning"] > 0.5 else NONE)):
            f.ribbon("leaf2" if i % 2 else "leaf", way, wide, 0.025, side=(1, 0, 0))
            page(f, way, wide, seed=20 + i, plate=i in (2, 6))


def lines(f, way, i):
    """What stands on both faces of a loose leaf."""
    rng = np.random.default_rng(i)
    for s in (1, -1):
        for k in range(5):
            u = 0.36 - 0.18 * k
            f.ribbon("ink", way, 0.95, 0.008, side=(0, 1, 0), u=(u - 0.022, u + 0.022), span=(0.12, rng.uniform(0.6, 0.88)), lift=s * 0.018)


def loose(f, p, scrap=lines):
    """Leaves that have come out."""
    for i, (x, y, z, a, b, c, size) in enumerate(p["pages"]):
        with f.passing(move(x, y, z), turn("z", c), turn("x", b), turn("y", a), scale(max(size, NONE))):
            w = 9.0 * (1 if i % 2 else -1)
            t = np.linspace(-1, 1, 14)
            way = np.stack([t * 0.62, t * 0, 0.02 * w * t * t - 0.05 * np.sin(t * 2.2)], 1)
            f.ribbon("leaf2" if i % 3 == 1 else "leaf", way, 0.95, 0.02, side=(0, 1, 0))
            scrap(f, way, i)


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


def head(f, p, feeler=quill, hat=None):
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
            feeler(f, at, way, long, 0.3 * (1 if s < 0 else 0.8), mat)
    if hat:
        hat(f, p)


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
def moth(board, BACK=thorax, TAIL=abdomen, NECK=ruff, FEELER=quill, HAT=None, page=printed, scrap=lines, TAPE=None, EXTRA=None, first="leaf",
    **change):
    """`board` makes the four wings. BACK, TAIL, NECK, FEELER and HAT are parts of the body, `page` and `scrap` what stands on leaves and on loose
    ones, TAPE what is on the tongue, and EXTRA whatever else it carries on its back."""
    p = {**REST, **change}
    f = Foe()
    body = move(*p["at"]) @ turn("z", p["yaw"]) @ turn("y", p["pitch"]) @ turn("x", p["roll"])
    skull = head_at(p, body)
    for i in range(6):
        leg(f, body, i, p)
    with f.frame(body):
        BACK(f)
        TAIL(f, p)
        NECK(f)
        for s, open_, sweep in ((-1, p["near"], p["sweep"][0]), (1, p["far"], p["sweep"][1])):
            with f.frame(hinged((-1.0, s * 0.26, 0.42), s, open_, p["splay"], sweep)):
                board(f, s, WIDE, HIGH, True)
        for s, open_, sweep in ((-1, p["hind"][0], p["trail"][0]), (1, p["hind"][1], p["trail"][1])):
            with f.frame(hinged((0.95, s * 0.24, 0.3), s, open_, p["splay"], sweep)):
                board(f, s, *HIND, False, "calf", "cover")
        with f.frame(move(0, 0, 0.42)):
            leaves(f, p, page, first)
        if EXTRA:
            EXTRA(f, p)
    with f.frame(skull):
        head(f, p, FEELER, HAT)
    # The tongue is built where the creature stands, since it can be laid in the book
    way = tongue_way(p) @ skull[:3, :3].T + skull[:3, 3]
    way[:, 2] = np.maximum(way[:, 2], 0.06)
    lies = curve([way[0], *((body @ v(*q, 1))[:3] for q in place(p))], len(way))
    up = body[:3, :3] @ v(0, -math.sin(math.radians(p["near"])), 0.6)
    k = p["mark"]
    along = np.gradient(lies, axis=0)
    side = np.array([unit(skull[:3, 1] * (1 - k) + unit(np.cross(q, up)) * k) for q in along])
    bow = v(0, 0, 1.6) * math.sin(math.pi * min(k, 1.0))
    way = way * (1 - k) + lies * k + np.sin(np.linspace(0, math.pi, len(way)))[:, None] * bow
    f.ribbon("silk", way, 0.25, 0.035, side=side)
    if TAPE:
        TAPE(f, way, side)
    loose(f, p, scrap)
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


MOVES = dict(idle=idle, hit=hit, strike=strike, fall=fall)


def frill(f, base, way, long, bow, mat, teeth=16, wide=0.36):
    """The feeler of a real moth, which is a comb with teeth to both sides."""
    base, way = v(*base), unit(v(*way))
    seen = unit(v(-0.75, -0.65, 0.1))
    side = unit(np.cross(way, seen))
    path = curve([base, base + way * long * 0.4 + side * bow * 0.9, base + way * long * 0.75 + side * bow * 0.5,
        base + way * long * 0.97 - side * bow * 0.9], 44)
    d = np.gradient(path, axis=0)
    f.tube(mat, path, [0.075, 0.06, 0.05, 0.035, 0.015], 10)
    for k in range(teeth):
        i = 8 + int(33 * k / teeth)
        reach = wide * math.sin(math.pi * (0.16 + 0.76 * k / teeth)) ** 0.8
        for q in (-1, 1):
            out = unit(unit(np.cross(d[i], seen)) * q + unit(d[i]) * 0.55)
            f.tube(mat, [path[i], path[i] + out * reach * 0.6, path[i] + out * reach + unit(d[i]) * 0.05], [0.05, 0.048, 0.022], 6)
    with f.frame(aim(base, way)):
        f.lathe("brass", [(0.05, -0.16), (0.16, -0.14), (0.18, 0.0), (0.12, 0.09), (0.05, 0.09)], 16)


# ---------------------------------------------------------------------------------------------------------------------
# The clothes moth of the mill: nothing on it is book. The wings are two pieces of check with holes that one can look through, the body is wool
# as it comes from the spindle, and the tongue is a tape measure
# ---------------------------------------------------------------------------------------------------------------------
YARNS = {"cover": ("cloth", "stripe", "cross", "thin"), "calf": ("cloth2", "stripe2", "cross2", "thin2")}
# Holes: where in the wing (along the spine, from the hinge to the edge) and how large. The first is the eye that a moth has there
EATEN = {True: ((0.53, 0.54, 0.44), (0.2, 0.27, 0.2), (0.85, 0.3, 0.17), (0.24, 0.83, 0.2), (0.78, 0.86, 0.17), (1.02, 0.66, 0.24), (0.5, 1.03, 0.2)),
         False: ((0.5, 0.56, 0.27), (0.22, 0.3, 0.13), (0.82, 0.8, 0.15), (0.0, 0.72, 0.17), (0.6, 1.02, 0.15))}


def woven(f, s, w, h, big, main="cover", back="calf"):
    """A piece of cloth held along the hinge, thread by thread: whatever lies in a hole is left out, so its edge has the steps that broken threads
    leave."""
    plain, stripe, cross, thin = YARNS[main]
    nx, ny = (46, 56) if big else (30, 36)
    u, t = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1), indexing="ij")

    def place_(u, t, lift=0.0):
        broad = (1 + 0.2 * np.sin(np.pi * np.clip(t, 0, 1) * 0.8)) * (1 - 0.5 * np.clip((t - 0.6) / 0.4, 0, 1.2) ** 2.6)
        x = (0.5 + (u - 0.5) * broad) * w
        y = h * t * (1 - 0.09 * (2 * u - 1) ** 2 * t)
        z = (0.075 * np.sin(6.5 * u + 1.1 + 1.5 * t) + 0.05 * np.sin(11 * u)) * t * (1 if big else 0.7)
        return np.stack([x * -s, y, z + lift], -1)

    cu, ct = np.meshgrid((np.arange(nx) + 0.5) / nx, (np.arange(ny) + 0.5) / ny, indexing="ij")
    mid = place_(cu, ct)
    keep, spot = np.ones((nx, ny), bool), None
    for k, (a, b, r) in enumerate(EATEN[big]):
        d = mid[..., :2] - place_(np.array(a), np.array(b))[:2]
        round_ = np.arctan2(d[..., 1], d[..., 0])
        far = np.hypot(d[..., 0], d[..., 1]) / (1 + 0.14 * np.sin(3 * round_ + k * 2.1) + 0.09 * np.sin(5 * round_ + k))
        keep &= far > r
        spot = far - r if k == 0 else spot
    i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    every = 12 if big else 10
    lengthwise, across = (i + 5) % every < 3, (j + 3) % every < 3
    line = ((i + 5) % every == every // 2 + 1) | ((j + 3) % every == every // 2 + 1)
    pattern = np.where(lengthwise & across, 2, np.where(lengthwise | across, 1, np.where(line, 3, 0)))
    if big:
        pattern = np.where(spot < 0.1, 4, np.where(spot < 0.21, 5, pattern))
    names = (plain, stripe, cross, thin, "scorch", "halo")
    q = (i * (ny + 1) + j)[keep]
    corners = np.stack([q, q + ny + 1, q + 1, q + 1, q + ny + 1, q + ny + 2], 1).reshape(-1, 3)
    for lift in (0.022, -0.022):
        f.add(plain, place_(u, t, lift).reshape(-1, 3), corners, True, None, (u.ravel() * w, t.ravel() * h, 1e3))
        got = pattern[keep].repeat(2)
        for n, name in enumerate(names):
            if n:
                f.rows[-1][got == n, 1] = f.mats.setdefault(name, len(f.mats))
    # What is left of the threads: around the holes, and as a fringe along the edge
    rng = np.random.default_rng(3 if big else 4)
    for k, (a, b, r) in enumerate(EATEN[big]):
        c = place_(np.array(a), np.array(b))
        for n in range(7 if k == 0 else 4):
            q = n / (7 if k == 0 else 4) * TAU + rng.uniform(-0.3, 0.3)
            rim, turn_ = c + v(math.cos(q), math.sin(q), 0) * r * 1.03, rng.uniform(-0.9, 0.9)
            if min(np.hypot(mid[..., 0] - rim[0], mid[..., 1] - rim[1])[keep]) > 0.09:
                continue  # beyond the edge there is no thread to hang loose
            inward = -v(math.cos(q + turn_), math.sin(q + turn_), 0) * r * rng.uniform(0.35, 0.6)
            f.tube("yarn", curve([rim, rim + inward * 0.6 + v(0, 0, 0.05), rim + inward + v(0.03, -0.05, 0.1 * -1)], 8), 0.02, 6)
    n = 15 if big else 10
    for k in range(n):
        a = (k + 0.5) / n
        end = place_(np.array(a), np.array(0.985))
        if any(abs(a - b) * w < r and c > 0.95 for b, c, r in EATEN[big]):
            end = place_(np.array(a), np.array(0.92))
        way = v((a - 0.5) * 0.5 * -s + rng.uniform(-0.12, 0.12), 0.3 + rng.uniform(-0.06, 0.08), rng.uniform(-0.06, 0.06)) * (1 if big else 0.75)
        f.tube("yarn", curve([end, end + way * 0.55 + v(0.03, 0, 0.02), end + way], 7), [0.024, 0.03, 0.02], 6)
    # A strip of selvage at the hinge, and a safety pin where somebody has tried to mend it
    f.block("selvage", (w * 0.98, 0.2, 0.1), (-s * w / 2, 0.08, 0), bevel=0.02)
    with f.frame(move(*place_(np.array(0.78), np.array(0.66)), ), turn("z", 24 * -s), scale(1.0 if big else 0.62)):
        for x0, x1, y in ((-0.34, 0.3, 0.075), (-0.34, 0.3, -0.075)):
            f.rod("pin", (x0, y, 0.07), (x1, y, 0.07), 0.026, segs=8)
        f.tube("pin", [(-0.34 - 0.09 * math.sin(a), 0.075 * math.cos(a), 0.07) for a in np.linspace(0, math.pi, 9)], 0.028, 8)
        f.block("pin", (0.14, 0.23, 0.08), (0.33, 0, 0.07), bevel=0.03)


def wool_back(f):
    """Fleece where the cloth is held."""
    for x, y, z, r in ((-0.78, 0, 0.02, 0.5), (-0.3, 0, 0.04, 0.54), (0.2, 0, 0.03, 0.54), (0.7, 0, 0.0, 0.5), (1.08, 0, -0.02, 0.42),
                       (-0.55, -0.27, 0.2, 0.33), (0.0, -0.3, 0.2, 0.34), (0.52, -0.27, 0.2, 0.32), (-0.52, 0.28, 0.22, 0.33),
                       (0.45, 0.28, 0.22, 0.33)):
        f.ball("wool", (x, y, z), r, 22)
    for s in (-1, 1):
        f.tube("selvage", [(-0.98, s * 0.24, 0.42), (0.1, s * 0.26, 0.44), (1.14, s * 0.24, 0.4)], 0.1, 10)


def cop(f, p):
    """Yarn wound on a spindle, and the end of it hangs loose."""
    at, a, side = v(1.2, 0, 0.0), 0.0, 0.0
    f.rod("boxwood", (1.1, 0, 0), (1.3, 0, 0), 0.2, segs=14)
    for i, r in enumerate((0.5, 0.56, 0.56, 0.52, 0.46, 0.39, 0.31, 0.22)):
        way = v(math.cos(math.radians(a)) * math.cos(math.radians(side)), math.sin(math.radians(side)), -math.sin(math.radians(a)))
        step = 0.31 - 0.012 * i
        with f.frame(aim(at, way, up=(0, 0, 1))):
            f.lathe("wool" if i % 2 else "wool2", [(r * 0.5, -0.03), (r * 0.86, 0.01), (r, step * 0.3), (r, step * 0.7), (r * 0.86, step - 0.01),
                (r * 0.5, step + 0.03)],
                    24, crease=170)
            for q in (0.32, 0.68):
                with f.frame(move(0, 0, step * q), turn("x", 9 if i % 2 else -9)):
                    f.ring("strandline", r * 1.0, 0.02, segs=24, thin=6)
        at = at + way * step
        a += p["tail"]
        side += p["wag"]
    with f.frame(aim(at, way)):
        f.lathe("boxwood", [(0.16, -0.05), (0.14, 0.05), (0.05, 0.3), (0.075, 0.36), (0.05, 0.42), (0.02, 0.43)], 14)
    f.tube("yarn", curve([at + v(-0.12, -0.2, 0.05), at + v(0.1, -0.3, -0.12), at + v(0.3, -0.3, -0.26), at + v(0.44, -0.32, -0.12),
        at + v(0.6, -0.3, -0.3)], 26), 0.03, 8)


def fleece(f):
    """Wool in place of down."""
    for row, (x, r, size, n) in enumerate(((-1.02, 0.5, 0.21, 13), (-1.26, 0.4, 0.17, 12))):
        for i in range(n):
            a = (i + 0.5 * row) / n * TAU
            f.ball("wool", (x + 0.04 * math.sin(i * 2.4), math.cos(a) * r, math.sin(a) * r + 0.04), size * (1 + 0.12 * math.sin(i * 3.7 + row)), 14)


def thimble(f, p):
    """Worn a little to one side."""
    with f.frame(move(0.05, 0.0, 0.48), turn("y", 12), turn("x", 10)):
        f.lathe("steel", [(0.2, -0.02), (0.33, -0.02), (0.35, 0.02), (0.33, 0.06), (0.3, 0.09), (0.275, 0.36), (0.23, 0.46), (0.12, 0.51),
            (0.02, 0.52)], 26, crease=50)
        for row, z in enumerate((0.17, 0.25, 0.33)):
            for i in range(14):
                a = (i + 0.5 * (row % 2)) / 14 * TAU
                r = 0.292 - 0.08 * (z - 0.1)
                with f.frame(aim((r * math.cos(a), r * math.sin(a), z), (math.cos(a), math.sin(a), 0.1))):
                    f.lathe("stroke", [(0.022, 0.0), (0.02, 0.008), (0.004, 0.009)], 7)


def measure(f, way, side):
    """Inches on the tongue."""
    n = len(way)
    for face in (-1, 1):
        for k in range(1, 24):
            t = k / 24
            f.ribbon("ink", way, 0.25, 0.008, side=side, u=(0.5, 0.18 if k % 3 else -0.1), span=(t, t + 0.35 / n), lift=face * 0.024)


def checked(f, way, wide, seed=0, face=(1, -1), plate=False):
    """A layer of folded cloth: a border, two stripes, and where they have been at it."""
    rng = np.random.default_rng(seed)
    for s in face:
        for a, b in ((0.86, 0.9), (0.8, 0.82), (0.16, 0.2)):
            f.ribbon("stripe", way, wide, 0.008, side=(1, 0, 0), u=(-0.5, 0.5), span=(a, b), lift=s * 0.02)
        for a, b in ((-0.4, -0.35), (0.35, 0.4)):
            f.ribbon("stripe", way, wide, 0.008, side=(1, 0, 0), u=(a, b), span=(0.0, 1.0), lift=s * 0.022)
        for k in range(3):
            u, t, big = rng.uniform(-0.25, 0.25), 0.3 + 0.2 * k + rng.uniform(-0.05, 0.05), rng.uniform(0.7, 1.2) * (1.5 if plate and k == 1 else 1)
            for a, b in ((0.05, 0.022), (0.035, 0.034), (0.018, 0.043)):
                f.ribbon("hole", way, wide, 0.008, side=(1, 0, 0), u=(u - a * big, u + a * big), span=(t - b * big, t + b * big), lift=s * 0.026)


def snippet(f, way, i):
    for s in (1, -1):
        for a, b in ((-0.36, -0.28), (0.28, 0.36)):
            f.ribbon("stripe", way, 0.95, 0.008, side=(0, 1, 0), u=(a, b), lift=s * 0.018)
        for a, b in ((0.1, 0.04), (0.06, 0.08)):
            f.ribbon("hole", way, 0.95, 0.008, side=(0, 1, 0), u=(0.04 - a, 0.04 + a), span=(0.5 - b, 0.5 + b), lift=s * 0.022)


BOOK = FOES["moth"]["stuffs"]
FOES["moth_cloth"] = dict(
    make=functools.partial(moth, woven, BACK=wool_back, TAIL=cop, NECK=fleece, FEELER=frill, HAT=thimble, first="gloom", page=checked, scrap=snippet,
    TAPE=measure),
    clips=MOVES, room=(110, 20, 12), **VIEW,
    stuffs={
        **BOOK,
        "cloth": stuff((132, 176, 226), (22, 40, 84), 1.0, 0.3, 0.35),
        "stripe": stuff((250, 232, 190), (90, 62, 36), 1.0, 0.2, 0.2),
        "cross": stuff((255, 250, 232), (90, 62, 36), 0.8, 0.1, 0.2),
        "thin": stuff((206, 62, 58), (80, 10, 18), 1.0, 0.1, 0.2),
        "cloth2": stuff((226, 166, 70), (92, 50, 10), 1.0, 0.35, 0.35),
        "stripe2": stuff((128, 66, 48), (54, 20, 16), 1.0, 0.3, 0.2),
        "cross2": stuff((92, 40, 40), (40, 12, 16), 1.0, 0.3, 0.2),
        "thin2": stuff((250, 226, 160), (92, 56, 16), 1.0, 0.1, 0.2),
        "scorch": stuff((106, 40, 48), (44, 10, 18), 1.0, 0.2, 0.3),
        "halo": stuff((255, 206, 92), (120, 66, 8), 1.0, 0.0, 0.3),
        "selvage": stuff((196, 56, 54), (74, 8, 16), 1.0, 0.3),
        "yarn": stuff((255, 238, 200), (92, 60, 34), 0.7, 0.0, 0.8),
        "wool": stuff((250, 234, 206), (92, 74, 66), 1.0, 0.25, 0.8, True),
        "wool2": stuff((224, 188, 142), (88, 56, 36), 1.0, 0.25),
        "strandline": stuff((176, 132, 96), (88, 56, 36), 1.0, 0.0, 0.3),
        "pin": stuff((244, 246, 250), (34, 42, 64), 0.5, 0.1, 0.8),
        "leaf": stuff((236, 204, 132), (96, 62, 24), 1.0, 0.25, 0.8, True),
        "leaf2": stuff((206, 104, 84), (84, 24, 20), 1.0, 0.25, 0.8, True),
        "gloom": stuff((66, 42, 62), (24, 12, 24), 1.0, 0.3, 0.8),
        "silk": stuff((255, 220, 96), (110, 70, 8), 1.0, 0.0, 0.8, True),
        "plume": stuff((250, 232, 196), (92, 66, 40), 1.0, 0.0, 0.8, True),
        "plume2": stuff((206, 170, 130), (84, 54, 32), 1.0, 0.0, 0.8, True),
        "boxwood": stuff((238, 178, 116), (92, 52, 22), 1.0, 0.4),
    },
)


# ---------------------------------------------------------------------------------------------------------------------
# The moth of the folding table: there are no covers yet, only sheets as they come from the press, pages head to head, folded and up in the air. It
# wears the hat that pressmen fold for themselves, and its feelers are the two bone blades that creases are rubbed down with
# ---------------------------------------------------------------------------------------------------------------------
def folded(f, s, w, h, big, main="cover", back="calf"):
    """A printed sheet that has been folded twice and opened again, so it stands in shallow roofs, with one corner turned down."""
    front, shade = ("sheet", "sheetb") if main == "cover" else ("bill", "billb")
    deep = 0.17 if big else 0.12

    def on(u, t, lift=0.0):
        """Where a place on the sheet is: `u` along the spine, `t` from the hinge out."""
        u, t = np.asarray(u, float), np.asarray(t, float)
        broad = 0.86 + 0.32 * t
        x = (0.5 + (u - 0.5) * broad) * w + 0.1 * t
        z = deep * (1 - np.abs(2 * u - 1)) + deep * 0.9 * (np.abs(2 * t - 1) - 1)
        return np.stack([x * -s, h * t * (1.0 + 0.07 * (u - 0.4)), z + lift], -1)

    ear_ = 0.3  # the corner that is turned down
    for a in (0, 1):
        for b in (0, 1):
            u0, u1, t0, t1 = a / 2, a / 2 + 0.5, b / 2, b / 2 + 0.5
            n = 10
            u, t = np.meshgrid(np.linspace(u0, u1, n + 1), np.linspace(t0, t1, n + 1), indexing="ij")
            tri = []
            for i in range(n):
                for j in range(n):
                    c, over = i * (n + 1) + j, (i + j + 1) / 20 - (1 - ear_) if a and b else -1
                    tri += [(c, c + n + 1, c + 1)] * (over < 0.01) + [(c + 1, c + n + 1, c + n + 2)] * (over < -0.01)
            for lift in (0.012, -0.012):
                f.add(shade if (a + b) % 2 else front, on(u, t, lift).reshape(-1, 3), tri, False)
            for face in (1, -1):
                sheet_page(f, on, (u0, u1, t0, t1), b == 1, (a + 2 * b + (0 if big else 1)) % 4, face * 0.03, ear_ if a and b else 0.0)
    corner = np.array([(1.0, 1 - ear_), (1 - ear_, 1.0), (1 - ear_ * 0.96, 1 - ear_ * 0.98)])
    for lift in (0.05, -0.05):
        f.add("turned", on(corner[:, 0], corner[:, 1], lift), [(0, 1, 2)], False)
    # The printer's crosses and patches of color in the margin
    with f.named("print"):
        for face in (0.03, -0.03):
            for k, mat in enumerate(("lake", "sky", "weld", "ink")):
                patch(f, mat, on, 0.03 + 0.05 * k, 0.07 + 0.05 * k, 0.955, 0.985, face)
            for u, t in ((0.5, 0.03), (0.96, 0.5)):
                patch(f, "ink", on, u - 0.03, u + 0.03, t - 0.003, t + 0.003, face)
                patch(f, "ink", on, u - 0.004, u + 0.004, t - 0.022, t + 0.022, face)


def patch(f, mat, on, u0, u1, t0, t1, lift):
    """A printed spot; a fold through it bends it."""
    part = lambda a, b: np.unique([*np.linspace(a, b, int((b - a) / 0.07) + 2), *([0.5] if a < 0.5 < b else [])])
    us, ts = part(u0, u1), part(t0, t1)
    u, t = np.meshgrid(us, ts, indexing="ij")
    k = len(ts)
    f.add(mat, on(u, t, lift).reshape(-1, 3), [q for i in range(len(us) - 1) for j in range(k - 1) for c in [i * k + j]
        for q in ((c, c + k, c + 1), (c + 1, c + k, c + k + 1))])


def sheet_page(f, on, box, flipped, kind, lift, ear_):
    """One page of the sheet. Those of the outer row stand on their heads, for so they come to lie the right way up when it is folded."""
    u0, u1, t0, t1 = box
    rng = np.random.default_rng(kind)

    def mark(mat, a, b, c, d):
        """In parts of the page, from its left upper corner."""
        if flipped:
            a, b, c, d = 1 - b, 1 - a, 1 - d, 1 - c
        q = (u0 + (u1 - u0) * a, u0 + (u1 - u0) * b, t1 - (t1 - t0) * d, t1 - (t1 - t0) * c)
        if ear_ and q[1] + q[3] > 2 - ear_ - 0.03:  # under the corner that is turned down
            q = (q[0], q[0] + max(2 - ear_ - 0.03 - q[3] - q[0], 0.012), q[2], q[3])
        patch(f, mat, on, *q, lift)

    with f.named("print"):
        if kind == 0:  # a title
            mark("ink", 0.2, 0.8, 0.14, 0.2)
            mark("lake", 0.3, 0.7, 0.25, 0.33)
            mark("ink", 0.24, 0.76, 0.38, 0.41)
            mark("ink", 0.44, 0.56, 0.52, 0.6)
            mark("ink", 0.3, 0.7, 0.76, 0.79)
            mark("ink", 0.36, 0.64, 0.83, 0.86)
            return
        rows = 9
        for i in range(rows):
            c = 0.13 + 0.08 * i
            if kind == 1 and i < 3:
                a = 0.36
            elif kind == 2 and i < 5:
                continue
            else:
                a = 0.14
            b = rng.uniform(0.45, 0.7) if i == rows - 1 else 0.86
            if kind == 3:
                mark("ink", 0.12, 0.46, c, c + 0.032)
                mark("ink", 0.54, 0.54 + (b - 0.54 if i < rows - 1 else 0.14), c, c + 0.032)
            else:
                cut = rng.uniform(a + 0.15, max(b - 0.12, a + 0.2))
                mark("ink", a, cut - 0.015, c, c + 0.032)
                mark("ink", cut + 0.015, max(b, cut + 0.05), c, c + 0.032)
        if kind == 1:
            mark("lake", 0.14, 0.31, 0.13, 0.33)
        if kind == 2:  # a woodcut: a sun over a hill
            mark("sky", 0.14, 0.86, 0.12, 0.48)
            mark("weld", 0.58, 0.74, 0.18, 0.29)
            mark("ink", 0.14, 0.86, 0.41, 0.48)
            mark("ink", 0.24, 0.5, 0.33, 0.42)


def creased(f):
    """A body of folded paper has edges where another one is round."""
    with f.frame(aim((-1.02, 0, 0), (1, 0, 0)), turn("z", 30)):
        f.lathe("section", [(0.1, -0.02), (0.42, 0.0), (0.56, 0.55), (0.42, 0.98)], 6, False)
        f.lathe("section2", [(0.42, 0.98), (0.56, 1.5), (0.44, 2.16), (0.1, 2.2)], 6, False)
    for s in (-1, 1):
        f.tube("section2", [(-0.98, s * 0.24, 0.42), (0.1, s * 0.26, 0.44), (1.14, s * 0.24, 0.4)], 0.1, 6, False)


def leaflet(f, p):
    """Folded to and fro like a leaflet: it can stretch like bellows."""
    at, a, side = v(1.2, 0, 0.0), 0.0, 0.0
    for i, r in enumerate((0.5, 0.56, 0.55, 0.5, 0.44, 0.37, 0.29, 0.2)):
        way = v(math.cos(math.radians(a)) * math.cos(math.radians(side)), math.sin(math.radians(side)), -math.sin(math.radians(a)))
        step = 0.31 - 0.012 * i
        with f.frame(aim(at, way, up=(0, 0, 1)), turn("z", 30)):
            f.lathe("section", [(r * 0.55, -0.01), (r, step * 0.5)], 6, False)
            f.lathe("section2" if i % 2 else "bill", [(r, step * 0.5), (r * 0.55, step + 0.01)], 6, False)
        at = at + way * step
        a += p["tail"]
        side += p["wag"]
    with f.frame(aim(at, way, up=(0, 0, 1))):
        f.plate("lake", [(-0.02, -0.16), (0.1, -0.2), (0.02, 0.0), (0.1, 0.2), (-0.02, 0.16), (-0.1, 0.0)], 0.3, 0.1)


def bone(f, base, way, long, bow, mat):
    """A blade of bone, polished by use."""
    base, way = v(*base), unit(v(*way))
    seen = unit(v(-0.75, -0.65, 0.1))
    side = unit(np.cross(way, seen))
    long = long * 0.92
    path = curve([base - way * 0.1, base + way * long * 0.4 + side * bow * 0.5, base + way * long * 0.75 + side * bow * 0.35,
        base + way * long * 0.97 - side * bow * 0.5], 24)
    d = np.gradient(path, axis=0)
    across = np.array([unit(np.cross(q, seen)) for q in d])
    broad = np.interp(np.linspace(0, 1, 24), (0, 0.06, 0.3, 0.7, 0.88, 0.96, 1), (0.1, 0.19, 0.25, 0.31, 0.29, 0.2, 0.05))
    f.ribbon(mat, path, broad, 0.06, side=across)
    f.ribbon("boneline", path + seen * 0.036, broad, 0.01, side=across, u=(-0.2, -0.1), span=(0.2, 0.86))


def paper_hat(f, p):
    """A box folded from a spoilt sheet."""
    with f.frame(move(0.02, 0.0, 0.42), turn("y", 10), turn("x", 12), scale(1.1)):
        f.block("sheet", (0.66, 0.74, 0.2), (0, 0, 0.1), taper=(0.98, 0.98))
        f.block("sheetb", (0.58, 0.66, 0.24), (0, 0, 0.28), taper=(0.92, 0.92))
        with f.named("print"):
            for i in range(3):
                z = 0.045 + 0.05 * i
                f.block("ink", (0.012, 0.6 - 0.12 * (i == 2), 0.022), (-0.331, 0, z))
                f.block("ink", (0.52, 0.012, 0.022), (0, -0.371, z))
            f.block("lake", (0.2, 0.012, 0.13), (-0.02, -0.33, 0.28))


def streamer(f, way, side):
    """A paper streamer for a tongue, as they are cut from the margins."""
    for face in (-1, 1):
        for k in range(12):
            f.ribbon("sky", way, 0.25, 0.008, side=side, span=(k / 12 + 0.02, k / 12 + 0.05), lift=face * 0.024)


FOES["moth_sheet"] = dict(
    make=functools.partial(moth, folded, BACK=creased, TAIL=leaflet, FEELER=bone, HAT=paper_hat, TAPE=streamer), clips=MOVES, room=(122, 20, 16),
    **VIEW,
    stuffs={
        **BOOK,
        "sheet": stuff((255, 246, 224), (70, 60, 62), 1.0, 0.2, 0.9, True),
        "sheetb": stuff((214, 208, 208), (70, 60, 66), 1.0, 0.3, 0.9, True),
        "bill": stuff((134, 190, 216), (18, 50, 76), 1.0, 0.35),
        "billb": stuff((210, 232, 238), (30, 60, 82), 0.9, 0.3),
        "turned": stuff((255, 206, 120), (110, 66, 16), 1.0, 0.2, 0.9, True),
        "sky": stuff((84, 146, 196), (16, 44, 76), 1.0, 0.1, 0.4),
        "section": stuff((250, 240, 220), (74, 62, 62), 1.0, 0.25, 0.9, True),
        "section2": stuff((206, 206, 214), (56, 54, 70), 1.0, 0.35),
        "leaf": stuff((250, 240, 218), (78, 66, 60), 1.0, 0.2, 0.8, True),
        "leaf2": stuff((178, 206, 220), (40, 60, 80), 1.0, 0.2, 0.8, True),
        "plume": stuff((255, 240, 206), (100, 78, 50), 0.8, 0.15, 0.9, True),
        "plume2": stuff((226, 204, 164), (90, 66, 40), 1.0, 0.15, 0.9, True),
        "boneline": stuff((196, 160, 112), (100, 78, 50), 1.0, 0.0, 0.2, True),
        "boxwood": stuff((112, 136, 186), (20, 30, 62), 1.0, 0.45),
        "lid": stuff((84, 106, 158), (16, 24, 54), 1.0, 0.3, 0.8),
        "silk": stuff((255, 246, 228), (90, 70, 62), 1.0, 0.0, 0.8, True),
    },
)


# ---------------------------------------------------------------------------------------------------------------------
# The moth of the sewing frame: a book before it has covers. The wings are bare sections, spread like feathers, the spine shows its folds, five cords
# and red thread, and on its back it still carries the frame that the cords are stretched on
# ---------------------------------------------------------------------------------------------------------------------
CORDS = (-0.86, -0.38, 0.1, 0.58, 1.02)  # where they cross the spine


def quires(f, s, w, h, big, main="cover", back="calf"):
    """Sections side by side, folded at the hinge and open outside, each a little out of line. The first page of each is dirty from lying about."""
    n = 4 if big else 3
    for k in range(n):
        q = (k + 0.5) / n
        long = h * (0.9, 1.02, 1.0, 0.86)[k] if big else h * (0.95, 1.04, 0.9)[k]
        half = w / n * 0.66
        # From the head to the tail they lean apart
        with f.frame(move(-s * w * q, 0.02, (k % 2) * 0.1 - 0.02), turn("z", s * (q - 0.45) * (54 if big else 60))):
            for j, (mat, less, z) in enumerate((("quire2", 0.0, -0.05), ("quire", 0.045, 0.0), ("quire2" if k % 2 else "quire", 0.0, 0.05))):
                a, b = half - less * 0.6, long - less
                f.plate(mat, [(-a, 0.03), (a, 0.03), (a * 1.05, b * 0.5), (a, b), (a * 0.2, b * 1.004), (-a, b * 0.995), (-a * 1.03, b * 0.4)], 0.04,
                    z)
            f.tube("quire", [(-half, 0.03, 0), (0, 0.0, 0), (half, 0.03, 0)], 0.085, 10)
            with f.named("print"):
                for face in (1, -1):
                    z = face * 0.078
                    bar = lambda mat, x0, x1, y0, y1: f.plate(mat, [(x0 * half, y0 * long), (x1 * half, y0 * long), (x1 * half, y1 * long),
                        (x0 * half, y1 * long)], 0.012, z)
                    # The letter that tells the binder where a section belongs, in a round stamp
                    f.plate("lake", disc(0.17 if big else 0.12, 18) * 1.0 + (0, 0.83 * long), 0.012, z)
                    f.plate("quire", disc(0.075 if big else 0.05, 12) + (0, 0.83 * long), 0.012, z + face * 0.008)
                    for i in range(9 if big else 6):
                        y = (0.7 - 0.062 * i) if big else (0.66 - 0.085 * i)
                        bar("ink", -0.68, (0.7, 0.62, 0.7, 0.3, 0.7, 0.66, 0.7, 0.58, 0.1)[(i + k) % 9], y, y + (0.017 if big else 0.026))
            # Stitches along the fold
            for x in (-0.55, 0.0, 0.55):
                f.tube("redthread", curve([(x * half - 0.06, 0.02, 0.09), (x * half, 0.12, 0.1), (x * half + 0.07, 0.02, 0.09)], 7), 0.024, 6)


def folds(f):
    """The spine of a book without leather: folds, the cords over them, and the chain of the thread."""
    for k in range(11):
        a = math.radians(-172 + 164 * k / 10)
        y, z = math.cos(a) * 0.45, math.sin(a) * 0.42 + 0.12
        x0, x1 = -1.02 - 0.03 * (k % 3), 1.18 + 0.04 * (k % 2)
        f.tube("quire" if k % 2 else "quire2", [(x0, y, z), ((x0 + x1) / 2, y * 1.12, z * 1.05 - 0.03), (x1, y * 0.9, z)], 0.105, 10)
    f.block("quire2", (2.1, 0.8, 0.5), (0.08, 0, 0.16))
    t = np.radians(np.linspace(-190, 10, 17))
    for i, x in enumerate(CORDS):
        ring = np.stack([0 * t + x, np.cos(t) * 0.6, np.sin(t) * 0.55 + 0.12], 1)
        f.tube("cord", ring, 0.058, 8)
        # Their ends stand out on both sides, frayed
        for s in (-1, 1):
            a = v(x, s * 0.59, 0.21)
            way = v(0.06 * math.sin(i * 2.3), s * 0.42, -0.1 - 0.12 * (i % 2))
            f.tube("cord", curve([a, a + way * 0.5 + v(0, 0, 0.09), a + way, a + way * 1.25 + v(0.03, 0, -0.26 - 0.08 * (i % 3))], 12), 0.05, 8)
            end = a + way * 1.25 + v(0.03, 0, -0.26 - 0.08 * (i % 3))
            for q in (-1, 0, 1):
                f.tube("cord", [end, end + v(0.07 * q, 0.02 * q, -0.16)], [0.03, 0.012], 5)
    for i in range(len(CORDS) - 1):
        for k in range(3):
            a = math.radians(-160 + 38 * k)
            p, q = ((x, math.cos(b) * 0.6, math.sin(b) * 0.57 + 0.1) for x, b in ((CORDS[i] + 0.06, a), (CORDS[i + 1] - 0.06, a + 0.3)))
            f.tube("redthread", [p, q], 0.026, 6)


def frame(f, p):
    """The sewing frame: two wooden screws, the bar that runs on them, and the cords from the bar to the spine. In the end the bar comes down."""
    up = p["bar"]
    x0, x1, high = -1.2, 1.36, 3.86
    for x in (x0, x1):
        with f.frame(move(x, 0, 0)):
            f.lathe("oak", [(0.12, 0.0), (0.2, 0.04), (0.2, 0.2), (0.12, 0.28), (0.115, 0.7), (0.15, 0.76), (0.15, 0.84), (0.09, 0.9)], 18)
            f.lathe("boxwood", [(0.085, 0.88), (0.085, high), (0.13, high + 0.05), (0.16, high + 0.16), (0.1, high + 0.27), (0.02, high + 0.3)], 16)
            for k in range(14):
                with f.frame(move(0, 0, 1.55 + 0.165 * k), turn("x", 8)):
                    f.ring("boxwood", 0.095, 0.03, segs=16, thin=6)
    z = 0.95 + (high - 0.32 - 0.95) * up
    tilt = 9 * (1 - up)
    with f.frame(move((x0 + x1) / 2, 0, z), turn("y", tilt)):
        f.block("mahogany", (x1 - x0 + 0.62, 0.24, 0.26), (0, 0, 0), bevel=0.04)
        for x in (x0, x1):
            with f.frame(move(x - (x0 + x1) / 2, 0, -0.13)):
                f.lathe("oak", [(0.1, -0.16), (0.2, -0.16), (0.23, -0.1), (0.2, 0.0), (0.1, 0.0)], 8, False)
        hung = []
        for x in CORDS:
            with f.frame(move(x - (x0 + x1) / 2, 0, 0)):
                f.tube("cord", [(0, 0.15 * math.cos(a), 0.16 * math.sin(a)) for a in np.linspace(0, TAU, 17)], 0.045, 8, caps=False)
            hung.append((f.at @ v(x - (x0 + x1) / 2, 0, -0.16, 1))[:3])
    inv = np.linalg.inv(f.at)
    for i, (x, top) in enumerate(zip(CORDS, hung)):
        a, b = v(x, 0, 0.4), (inv @ np.append(top, 1))[:3]
        slack = 1 - up
        side = v(0.1 * (i % 2 - 0.5), 0.75 * (1 if i % 2 else -1) * slack, 0.5 * slack)
        f.tube("cord", curve([a, a * 0.67 + b * 0.33 + side * 0.9, a * 0.33 + b * 0.67 + side, b], 20), 0.042, 8)


def threaded(f, base, way, long, bow, mat):
    """A needle for a feeler, with its thread."""
    base, way = v(*base), unit(v(*way))
    seen = unit(v(-0.75, -0.65, 0.1))
    side = unit(np.cross(way, seen))
    path = curve([base, base + way * long * 0.4 + side * bow * 0.7, base + way * long * 0.75 + side * bow * 0.6,
        base + way * long * 0.95 - side * bow * 0.4], 24)
    f.tube("needle", path, [0.09, 0.085, 0.075, 0.06, 0.05], 10)
    end, d = path[-1], unit(path[-1] - path[-3])
    with f.frame(aim(end + d * 0.17, seen, up=d)):
        a = np.linspace(0, TAU, 19)
        f.tube("needle", np.stack([np.cos(a) * 0.21, np.sin(a) * 0.1, a * 0], 1), 0.045, 8, up=(0, 0, 1), caps=False)
    q = end + d * 0.2
    f.tube("redthread", curve([q + side * 0.12, q, q - side * 0.18 - v(0, 0, 0.1), q - side * 0.26 - v(0, 0, 0.36), q - side * 0.12 - v(0, 0, 0.6),
        q - side * 0.26 - v(0, 0, 0.8)], 30),
           0.035, 6)
    with f.frame(aim(base, way)):
        f.lathe("brass", [(0.05, -0.16), (0.16, -0.14), (0.18, 0.0), (0.12, 0.09), (0.05, 0.09)], 16)


def sewn(clip):
    """The clips of the book, with room for the frame where it swings toward the hero, and the bar coming down in the fall."""

    def pose(i):
        q = MOVES[clip](i)
        if clip == "strike":
            x, y, z = q["at"]
            # Its sections are shorter than the leaves of the others, so it has to come nearer to reach the hero
            near = float(np.interp(i, (4, 6, 7, 8, 9, 10, 12), (0, 0.3, 0.68, 0.72, 0.66, 0.4, 0)))
            q["at"] = (x - near, y, z + float(np.interp(i, (4, 7, 8, 9, 12), (0, 0.28, 0.38, 0.3, 0))))
        if clip == "fall":
            x, y, z = q["at"]
            q["at"] = (x, y, z + float(np.interp(i, (5, 7), (0, 0.05))))
            q["bar"] = float(np.interp(i, (0, 5, 7, 8, 9, 11), (1.0, 1.0, 0.45, 0.12, 0.2, 0.06)))
        return q

    return pose


REST["bar"] = 1.0  # how high the bar of the sewing frame is
FOES["moth_sewn"] = dict(
    make=functools.partial(moth, quires, BACK=folds, FEELER=threaded, EXTRA=frame), clips={c: sewn(c) for c in MOVES}, room=(110, 20, 20), **VIEW,
    stuffs={
        **BOOK,
        "quire": stuff((250, 232, 196), (92, 66, 44), 1.0, 0.25, 0.9, True),
        "quire2": stuff((222, 190, 146), (92, 62, 38), 1.0, 0.3, 0.9, True),
        "cord": stuff((206, 166, 106), (84, 54, 24), 1.0, 0.25, 0.8, True),
        "redthread": stuff((230, 58, 60), (86, 10, 18), 1.0, 0.0, 0.7, True),
        "section": stuff((240, 218, 182), (84, 58, 44), 1.0, 0.0, 0.8, True),
        "leaf": stuff((250, 236, 206), (84, 64, 48), 1.0, 0.2, 0.8, True),
        "leaf2": stuff((228, 202, 162), (84, 62, 44), 1.0, 0.2, 0.8, True),
        "boxwood": stuff((206, 128, 74), (80, 38, 16), 1.0, 0.45),
        "lid": stuff((166, 96, 58), (66, 30, 14), 1.0, 0.3, 0.8),
        "mahogany": stuff((176, 84, 62), (62, 18, 14), 1.0, 0.45),
    },
)
