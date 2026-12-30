"""The hall behind the fights, built stone by stone: a vault on two pillars, an arch with a dark passage behind it, two sconces, two torn
banners and a floor of flagstones. `works=True` adds the machinery of the city around it.

Lengths are such that 1 is 100 dots of the picture at the back wall. x runs to the right, y away from the eye, z up from the floor.
"""
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from model import Model, level_view, wobble

WIDTH, HEIGHT = 860, 670
EYE = (0.0, -9.0, 1.28)
FOCAL = 900.0
HORIZON = 392.0
# TORCH_X and TORCH_Y of app/rippope/run/arena.blood, in dots of the picture (2.5 to a point).
TORCH = (22.81 * 2.5, 141.0 * 2.5)

SPRING, RISE = 3.12, 1.86            # where the vault begins, and how much higher it ends
PILLAR = (3.86, -0.55)               # middle of the right pillar; the left one mirrors it
ARCH_IN, ARCH_OUT, ARCH_Z = 1.25, 1.70, 1.72
PLINTH = 0.36
CUP_Y = -1.30


def seen_at(px, py, y):
    """The place at depth y that lies on dot (px, py) of the picture."""
    k = (y - EYE[1]) / FOCAL
    return np.array([(px - WIDTH / 2) * k, y, EYE[2] + (HORIZON - py) * k])


def arch_shape(r, foot, x=0.0, z=ARCH_Z, steps=48):
    a = np.linspace(0, np.pi, steps)
    return Polygon([(x - r, foot), *[(x - r * np.cos(q), z + r * np.sin(q)) for q in a], (x + r, foot)])


def ragged(shape, seed, size=0.012, step=0.09):
    """Breaks the straight edges of an outline into short uneven ones, for a stone that no other has to fit."""
    d = np.random.default_rng(seed)
    out = []
    run = list(shape.exterior.coords)
    for a, b in zip(run, run[1:]):
        a, b = np.array(a), np.array(b)
        n = max(int(np.linalg.norm(b - a) / step), 1)
        side = np.array([-(b - a)[1], (b - a)[0]]) / max(np.linalg.norm(b - a), 1e-6)
        out.append(a + d.uniform(-size, size, 2))
        for i in range(1, n):
            out.append(a + (b - a) * i / n + side * d.uniform(-size, size))
    return Polygon(out).buffer(0)


def courses(levels, x0, x1, widths, seed, sway=0.018, tight=0.016):
    """Lays uneven stones in rows. Neighbors share their edges. Yields the row, the place in it and the outline."""
    d = np.random.default_rng(seed)
    level = lambda j, x: levels[j] + (wobble(seed * 31 + j, x, sway) if 0 < j < len(levels) - 1 else 0 * np.asarray(x, float))
    for j in range(len(levels) - 1):
        cuts = [x0]
        first = True
        while cuts[-1] < x1 - widths[0] * 0.6:
            cuts.append(min(cuts[-1] + d.uniform(*widths) * (d.uniform(0.35, 1.0) if first else 1.0), x1))
            first = False
        cuts[-1] = x1
        for i in range(len(cuts) - 1):
            def cut(q, z):
                return cuts[q] + (wobble(seed * 977 + j * 53 + q, z * 2.2, tight) if 0 < q < len(cuts) - 1 else 0 * z)
            xs = np.linspace(cuts[i], cuts[i + 1], 9)
            low, high = level(j, xs), level(j + 1, xs)
            left, right = np.linspace(low[0], high[0], 6)[1:-1], np.linspace(low[-1], high[-1], 6)[1:-1]
            ring = [*zip(xs, low), *zip(cut(i + 1, right), right), *zip(xs[::-1], high[::-1]), *zip(cut(i, left[::-1]), left[::-1])]
            yield j, i, Polygon(ring).buffer(0)


def chip(shape, d, much=0.05):
    """Knocks a corner off a stone now and then."""
    x0, y0, x1, y1 = shape.bounds
    if d.random() < 0.45:
        x, y = d.choice([x0, x1]), d.choice([y0, y1])
        r = d.uniform(0.6, 1.4) * much
        shape = shape.difference(affinity.rotate(box(x - r, y - r, x + r, y + r), 45 + d.uniform(-14, 14)))
    return shape


def crack(m, d, x, z, y, long, thing="Cracks"):
    """A dark sliver that wanders over a stone."""
    a = d.uniform(0, 2 * np.pi)
    p = [np.array([x, z])]
    for _ in range(4):
        a += d.uniform(-0.8, 0.8)
        p.append(p[-1] + long / 4 * np.array([np.cos(a), np.sin(a)]))
    w = np.array([0.004, 0.012, 0.010, 0.006, 0.002])
    side = np.array([-np.sin(a), np.cos(a)])
    ring = [q + side * v for q, v in zip(p, w)] + [q - side * v for q, v in zip(p[::-1], w[::-1])]
    m.slab(Polygon(ring).buffer(0), (0, y, 0), (1, 0, 0), (0, 0, 1), 0.004, thing, "crack")


# The hall

def back_wall(m):
    d = np.random.default_rng(5)
    opening = arch_shape((ARCH_IN + ARCH_OUT) / 2, -1)
    m.slab(box(-6, -0.5, 6, 6).difference(opening), (0, 0.16, 0), (1, 0, 0), (0, 0, 1), 0.05, "Mortar", "mortar")
    levels = [PLINTH, 0.98, 1.50, 2.12, 2.62, 3.18, 3.66, 4.24, 4.75, 5.4]
    for j, i, stone in courses(levels, -5.0, 5.0, (0.70, 1.16), 11):
        stone = chip(stone, d).difference(opening)
        if stone.is_empty:
            continue
        y = d.uniform(-0.035, 0.035)
        m.slab(stone, (0, y, 0), (1, 0, 0), (0, 0, 1), 0.2, f"Wall{(i + j * 2) % 3}", f"wall_{'abc'[d.integers(3)]}", lean=d.uniform(-0.03, 0.03, 2))
        c = stone.centroid
        if d.random() < 0.30 and stone.area > 0.3:
            crack(m, d, c.x + d.uniform(-0.3, 0.3), c.y + d.uniform(-0.15, 0.15), y - 0.02, d.uniform(0.2, 0.4))
    # A low course runs along the foot of the wall and through the arch.
    for j, i, stone in courses([0.0, PLINTH], -5.0, 5.0, (0.62, 0.86), 23):
        front = -0.26 + d.uniform(-0.02, 0.02)
        m.slab(ragged(chip(stone, d, 0.04), 100 + i, 0.006), (0, front, 0), (1, 0, 0), (0, 0, 1), 0.6, "Plinth", f"wall_{'abc'[i % 3]}")


def voussoirs(m, r0, r1, front, deep, count, seed, stuffs, thing, foot=PLINTH, z=ARCH_Z):
    """A ring of wedges over two jambs."""
    d = np.random.default_rng(seed)
    cuts = np.linspace(0, np.pi, count + 1)
    cuts[1:-1] += d.uniform(-0.05, 0.05, count - 1)
    for i in range(count):
        a = np.linspace(cuts[i], cuts[i + 1], 7)
        far = r1 * (1 + d.uniform(-0.012, 0.022)) + (0.05 if i == count // 2 and count % 2 else 0)
        ring = [(-r0 * np.cos(q), z + r0 * np.sin(q)) for q in a] + [(-far * np.cos(q), z + far * np.sin(q)) for q in a[::-1]]
        m.slab(ragged(Polygon(ring), seed * 9 + i, 0.007), (0, front + d.uniform(-0.03, 0.03), 0), (1, 0, 0), (0, 0, 1), deep, thing, stuffs[i % len(stuffs)])
    for s in (-1, 1):
        levels = [foot + 0.16]
        while levels[-1] < z - 0.55:
            levels.append(levels[-1] + d.uniform(0.34, 0.52))
        levels += [z - 0.20]
        for j in range(len(levels) - 1):
            shape = box(min(s * r0, s * r1 * 0.985), levels[j], max(s * r0, s * r1 * 0.985), levels[j + 1])
            m.slab(ragged(chip(shape, d, 0.04), seed * 7 + j * 2 + s, 0.007), (0, front + d.uniform(-0.02, 0.02), 0), (1, 0, 0), (0, 0, 1), deep, thing, stuffs[j % len(stuffs)])


def archway(m):
    voussoirs(m, ARCH_IN, ARCH_OUT, -0.15, 0.62, 11, 41, ["arch_a", "arch_b", "arch_c"], "Arch")
    voussoirs(m, ARCH_IN - 0.17, ARCH_IN + 0.06, 0.40, 0.4, 13, 43, ["inner_a", "inner_b"], "Inner")
    for s in (-1, 1):
        mid = s * (ARCH_IN + ARCH_OUT) / 2
        wide = (ARCH_OUT - ARCH_IN) / 2
        # The blocks that carry the arch, and those that its jambs stand on.
        for (z0, z1, more, front) in ((ARCH_Z - 0.22, ARCH_Z - 0.10, 0.03, -0.20), (ARCH_Z - 0.10, ARCH_Z + 0.03, 0.08, -0.25), (PLINTH, PLINTH + 0.17, 0.06, -0.23)):
            shape = ragged(box(mid - wide - more, z0, mid + wide + more, z1), int(z0 * 1000) + s, 0.006)
            m.slab(shape, (0, front, 0), (1, 0, 0), (0, 0, 1), 0.7, "Impost", "arch_b" if more > 0.07 else "arch_a")
    # The passage: rings of stone going back into the dark, and a wall at its end.
    d = np.random.default_rng(8)
    r = ARCH_IN + 0.02
    jamb = ARCH_Z - 0.2
    long = 2 * jamb + np.pi * r

    def inside(s, y):
        if s < jamb:
            return (-r, y, 0.2 + s)
        if s > jamb + np.pi * r:
            return (r, y, 0.2 + long - s)
        q = (s - jamb) / r
        return (-r * np.cos(q), y, ARCH_Z + r * np.sin(q))

    rows = [0.35, 0.95, 1.5, 2.1, 2.7, 3.3]
    for j in range(len(rows) - 1):
        n = 11
        cuts = np.linspace(0, long, n + 1)
        cuts[1:-1] += d.uniform(-0.11, 0.11, n - 1) + (0.12 if j % 2 else -0.12)
        for i in range(n):
            out = 1 + d.uniform(-0.012, 0.012)
            def place(u, v):
                x, y, z = inside(cuts[i] + (cuts[i + 1] - cuts[i]) * u, rows[j] + (rows[j + 1] - rows[j]) * (1 - v))
                return (x * out, y, ARCH_Z + (z - ARCH_Z) * out)
            m.sheet(place, 8, 1, "Passage", f"deep_{'ab'[d.integers(2)]}")
    for j, i, stone in courses([0.0, 0.5, 0.98, 1.42, 1.9, 2.4, 3.2], -1.5, 1.5, (0.7, 1.1), 61):
        m.slab(stone, (0, 3.3 + d.uniform(-0.03, 0.03), 0), (1, 0, 0), (0, 0, 1), 0.2, "Passage", f"deep_{'ab'[d.integers(2)]}")
    m.slab(box(-1.5, 0.2, 1.5, 3.4), (0, 0, PLINTH - 0.02), (1, 0, 0), (0, 1, 0), 0.05, "Passage", "deep_a")


def pillar(m, s):
    """One of the two heavy pillars, of drums that are three stones around, on a foot of two steps and under a capital."""
    d = np.random.default_rng(70 + s)
    x, y = PILLAR[0] * s, PILLAR[1]
    eight = np.pi / 8
    m.turned((x, y, 0), (0, 0, 1), [(0, 0.80), (0.24, 0.79)], "PillarFoot", "pillar_b", sides=8, round_=False, twist=eight)
    m.turned((x, y, 0.24), (0, 0, 1), [(0, 0.71), (0.05, 0.72), (0.17, 0.70), (0.22, 0.65)], "PillarFoot", "pillar_a", sides=8, round_=False, twist=eight)
    m.turned((x, y, 0.46), (0, 0, 1), [(0, 0.62), (0.05, 0.63), (0.12, 0.60), (0.17, 0.54)], "PillarFoot", "pillar_c", sides=28)

    levels = [0.63, 1.12, 1.62, 2.16, 2.62]
    r = 0.48
    for j in range(len(levels) - 1):
        # The middle of the drum that carries the sconce is one whole stone.
        cuts = np.array([0.0, 2.1, 4.2, 6.283]) + d.uniform(0, 6.28)
        for i in range(3):
            a0, a1 = cuts[i], cuts[i + 1]
            rr = r * (1 + d.uniform(-0.014, 0.014)) * (1 - 0.012 * j)
            def place(u, v):
                a = a0 + (a1 - a0) * u
                seam = lambda k: levels[k] + (0 if k in (0, len(levels) - 1) else wobble(s * 19 + k * 3 + 900, 2 * np.sin(a) + 1.3 * np.cos(a), 0.017))
                z = seam(j) * (1 - v) + seam(j + 1) * v
                w = rr - 0.016 * max(0.0, abs(2 * v - 1) - 0.86) / 0.14
                return (x + w * np.cos(a), y + w * np.sin(a), z)
            m.sheet(place, 14, 8, f"Pillar{j % 2}", f"pillar_{'abc'[d.integers(3)]}")
    m.turned((x, y, 2.62), (0, 0, 1), [(0, 0.52), (0.04, 0.55), (0.09, 0.55), (0.12, 0.51)], "PillarHead", "pillar_b", sides=28)
    m.turned((x, y, 2.74), (0, 0, 1), [(0, 0.50), (0.08, 0.53), (0.18, 0.66), (0.22, 0.74)], "PillarHead", "pillar_a", sides=8, round_=False, twist=eight)
    m.turned((x, y, 2.96), (0, 0, 1), [(0, 0.80), (0.05, 0.84), (0.20, 0.84)], "PillarHead", "pillar_c", sides=8, round_=False, twist=eight)


def vault_height(q):
    return SPRING + RISE * np.sin(q)


def vault(m):
    """Four webs of uneven stones between ribs. Only the back half of the bay is in the picture."""
    d = np.random.default_rng(90)
    w, y0, b = PILLAR[0], PILLAR[1], 3.3
    turns = np.linspace(0.0, np.pi / 2, 10)

    def web(point, seed, thing):
        """point(q, k): q climbs from the wall to the crown, k goes from the wall to the rib."""
        for j in range(len(turns) - 1):
            size = 1 - np.cos((turns[j] + turns[j + 1]) / 2)
            n = max(int(round(size * b / 0.62)), 1)
            cuts = np.linspace(0, 1, n + 1)
            if n > 1:
                cuts[1:-1] += d.uniform(-0.25, 0.25, n - 1) / n
            for i in range(n):
                out = d.uniform(-0.018, 0.018)
                def place(u, v):
                    k = cuts[i] + (cuts[i + 1] - cuts[i]) * u
                    q = turns[j] + (turns[j + 1] - turns[j]) * v + (wobble(seed + j + (v > 0.5), k * size * 3, 0.012) if 0 < v < 1 or 0 < j else 0)
                    p = np.array(point(q, k))
                    p[2] += out
                    return p
                m.sheet(place, 6, 3, thing, f"vault_{'abc'[d.integers(3)]}")

    for s in (-1, 1):
        web(lambda q, k: (s * w * np.cos(q), y0 - b * (1 - np.cos(q)) * k, vault_height(q)), 300 + s * 20, "VaultBack")
        web(lambda q, k: (s * (w - w * (1 - np.cos(q)) * k), y0 - b * (1 - np.cos(q)), vault_height(q)), 400 + s * 20, "VaultSide")
        # The rib between them, in stones of its own.
        cuts = np.linspace(0.0, np.pi / 2, 9)
        for i in range(8):
            q = np.linspace(cuts[i], cuts[i + 1], 6)
            path = np.stack([s * w * np.cos(q), y0 - b * (1 - np.cos(q)), vault_height(q) - 0.06], 1)
            m.tube(path, 0.135 * (1 + d.uniform(-0.03, 0.03)), "Rib", f"rib_{'ab'[i % 2]}", sides=8)
    # Over the top, so that no light falls in from above.
    m.box((-7, -9, SPRING + RISE + 0.3), (7, 0.5, SPRING + RISE + 0.4), "VaultBack", "vault_a")
    # The arch of the vault along the wall.
    n = 15
    cuts = np.linspace(0.02, np.pi - 0.02, n + 1)
    cuts[1:-1] += d.uniform(-0.03, 0.03, n - 1)
    for i in range(n):
        q = np.linspace(cuts[i], cuts[i + 1], 8)
        low = [(-(w - 0.30) * np.cos(a), SPRING + (RISE - 0.30) * np.sin(a)) for a in q]
        high = [(-(w + 0.03) * np.cos(a), SPRING + (RISE + 0.03) * np.sin(a)) for a in q]
        m.slab(ragged(Polygon(low + high[::-1]), 800 + i, 0.008), (0, y0 - 0.14 + d.uniform(-0.02, 0.02), 0), (1, 0, 0), (0, 0, 1), 0.75, "WallRib", f"rib_{'ab'[i % 2]}")


def sconce(m, s):
    """An iron basket on a bracket. Its rim stands where the game lets the flame begin."""
    cup = seen_at(WIDTH / 2 + s * (WIDTH / 2 - TORCH[0]), TORCH[1] - 3, CUP_Y)
    up = np.array([0, 0, 1.0])
    # The plate sits further out on the pillar than the basket, so that the arm between them is seen from the side.
    turn = np.radians(20)
    face = np.array([-s * np.sin(turn), -np.cos(turn), 0])
    at_wall = np.array([PILLAR[0] * s, PILLAR[1], cup[2]]) + face * 0.48
    way = (cup - at_wall) * (1, 1, 0)
    reach = np.linalg.norm(way)
    way = way / reach
    side = np.cross(up, way)
    plate = Polygon([(-0.085, -0.42), (0, -0.50), (0.085, -0.42), (0.085, 0.03), (0, 0.11), (-0.085, 0.03)])
    m.slab(plate, at_wall + face * 0.05, np.cross(up, face), up, 0.12, "SconcePlate", "iron")
    for h in (-0.39, 0.0):
        m.turned(at_wall + face * 0.045 + up * h, face, [(0, 0.030), (0.02, 0.026), (0.03, 0.012)], "SconcePlate", "brass", sides=8)
    # Arm: out from the plate, down, and up again under the basket, with a curl below it.
    t = np.linspace(0, 1, 18)
    m.tube([at_wall + face * 0.05 * (1 - q) + way * reach * np.sin(q * np.pi / 2) + up * (-0.20 - 0.17 * np.sin(np.pi * q) ** 0.8 - 0.12 * q) for q in t], 0.030, "SconceArm", "iron", sides=8)
    a = np.linspace(0, 5.0, 24)
    m.tube([at_wall + face * 0.02 + way * (0.16 + (0.105 - 0.016 * q) * np.cos(q + 1.4)) + up * (-0.46 + (0.105 - 0.016 * q) * np.sin(q + 1.4)) for q in a], 0.019, "SconceArm", "iron", sides=6)
    # Basket: a dish, two hoops and the bars between them.
    m.turned(cup - up * 0.33, (0, 0, 1), [(0, 0.03), (0.03, 0.05), (0.05, 0.05), (0.08, 0.10), (0.12, 0.155), (0.15, 0.165)], "SconceDish", "iron", sides=18)
    ring = np.linspace(0, 2 * np.pi, 33)
    m.tube([cup + side * 0.215 * np.cos(q) + np.cross(side, up) * 0.215 * np.sin(q) - up * 0.02 for q in ring], 0.030, "SconceHoop", "brass", sides=8)
    for k in range(9):
        q = k / 9 * 2 * np.pi + 0.2
        ray = side * np.cos(q) + np.cross(side, up) * np.sin(q)
        m.tube([cup + ray * 0.165 - up * 0.19, cup + ray * 0.205 - up * 0.10, cup + ray * 0.215 - up * 0.01], 0.017, "SconceBars", "iron", sides=6)
    # What gives the light hangs where the flame burns, in a collection that is not drawn. The coals count as part of it: one solid is one lamp.
    lamp = m.turned(cup + up * 0.28 + way * 0.05, (0, 0, 1), [(-0.5, 0.02), (0, 0.5), (0.5, 0.02)], "Flame", "fire", sides=6, home="Light")
    for k in range(7):
        q = k / 7 * 2 * np.pi
        c = cup + side * 0.10 * np.cos(q) + np.cross(side, up) * 0.10 * np.sin(q) - up * (0.10 + 0.02 * (k % 2))
        m.turned(c, (0.2 * np.cos(q), 0.1, 1), [(-0.05, 0.03), (0, 0.06), (0.05, 0.03)], "Coals", "ember", sides=6, round_=False, part=lamp)


def banner(m, s):
    """A torn banner on its rail."""
    top = seen_at(WIDTH / 2 + s * 235, 238, -0.24)
    x, z = top[0], top[2]
    for q in (-1, 1):
        m.rod((x + q * 0.50, 0.0, z), (x + q * 0.50, top[1] - 0.02, z), 0.026, "RailHook", "iron", sides=8)
        m.turned((x + q * 0.565, top[1], z), (q, 0, 0), [(-0.03, 0.03), (0.0, 0.06), (0.03, 0.035), (0.09, 0.055), (0.17, 0.004)], "RailEnd", "brass", sides=8, round_=False)
    m.rod((x - 0.55, top[1], z), (x + 0.55, top[1], z), 0.030, "Rail", "brass", sides=10)
    w = 0.40
    low = z - 1.72
    outline = Polygon([(-w, z), (w, z), (w * 0.99, low + 0.44), (w * 0.72, low + 0.52), (w * 0.62, low + 0.30), (w * 0.30, low + 0.36), (0.02, low - 0.02), (-w * 0.22, low + 0.30),
                       (-w * 0.40, low + 0.62), (-w * 0.52, low + 0.26), (-w * 0.80, low + 0.42), (-w * 1.0, low + 0.36)])
    outline = affinity.scale(outline, s, 1, origin=(0, 0))
    outline = ragged(outline, 140 + s, 0.010, 0.12)
    inner = box(-w + 0.055, low - 1, w - 0.055, z + 0.1).intersection(outline).intersection(affinity.translate(outline, 0, 0.075))
    fold = lambda px, pz: top[1] - 0.035 - 0.030 * np.sin(px * 13 + 0.8 * s) * min((z - pz) / 0.5, 1.0) - 0.02 * np.sin(px * 6 + pz * 2)

    def cloth(shape, stuff, thing, before=0.0):
        parts = []
        for i in range(-10, 10):
            for j in range(12):
                cell = box(i * 0.05, low - 0.1 + j * 0.16, (i + 1) * 0.05, low - 0.1 + (j + 1) * 0.16)
                g = shape.intersection(cell)
                parts += [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and p.area > 1e-7]
        points, faces, seen = [], [], {}
        for p in parts:
            for t in shapely.constrained_delaunay_triangles(p).geoms:
                t = shapely.orient_polygons(t)
                face = []
                for a, b in list(t.exterior.coords)[:3]:
                    key = (round(a, 5), round(b, 5))
                    if key not in seen:
                        seen[key] = len(points)
                        points.append((x + a, fold(a, b) - before, b))
                    face.append(seen[key])
                faces.append(tuple(face))
        m.solid(points, faces, thing, stuff, round_=True)

    cloth(inner, "banner", "Banner")
    cloth(outline.difference(inner), "hem", "Banner", 0.004)
    for q in (-0.27, 0.27):
        m.turned((x + q - 0.055, top[1], z), (1, 0, 0), [(0, 0.052), (0.11, 0.052)], "BannerLoop", "banner", sides=12)


def flagstones(m):
    """Slabs of any shape, fitted to each other. They lie on the floor from the wall to behind the eye."""
    d = np.random.default_rng(171)
    m.slab(box(-7, -8.8, 7, 0.4), (0, 0, -0.12), (1, 0, 0), (0, 1, 0), 0.05, "Earth", "mortar")
    seeds, y, j = [], 0.25, 0
    while y > -8.5:
        deep = d.uniform(0.72, 0.95)
        for i in range(-6, 7):
            seeds.append(((i + 0.5 * (j % 2)) * 1.35 + d.uniform(-0.34, 0.34), y + d.uniform(-0.24, 0.24)))
        y, j = y - deep, j + 1
    cells = shapely.voronoi_polygons(shapely.MultiPoint(seeds), extend_to=box(-9, -10, 9, 1))
    for n, stone in enumerate(cells.geoms):
        stone = stone.intersection(box(-7, -8.8, 7, 0.2))
        if stone.is_empty or stone.bounds[2] < -4.6 or stone.bounds[0] > 4.6 or stone.bounds[3] < -5.6:
            continue
        # All edges are bent by the same drift, so the stones still fit.
        q = np.array(stone.segmentize(0.14).exterior.coords)
        q = q + np.stack([wobble(31, q[:, 1] * 1.3 + q[:, 0] * 0.4, 0.05), wobble(32, q[:, 0] * 1.3 - q[:, 1] * 0.3, 0.05)], 1)
        stone = chip(Polygon(q).buffer(0), d, 0.10)
        x0, y0, x1, y1 = stone.bounds
        # A crack opens to the left and right of a stone, but not before and behind it, where it would be too thin to draw. There
        # the far edge of a stone stands a little higher than the near edge of the next.
        stone = affinity.scale(stone, 1 - 0.028 / (x1 - x0), 1)
        lean = 0.036 / (y1 - y0)
        m.slab(stone, (0, 0, d.uniform(-0.004, 0.004)), (1, 0, 0), (0, 1, 0), 0.12, f"Flag{n % 2}", f"flag_{'abcd'[d.integers(4)]}", lean=(d.uniform(-0.006, 0.006), lean))
        if d.random() < 0.35:
            c = stone.centroid
            a = d.uniform(-0.5, 0.5)
            p = [np.array([c.x, c.y]) + d.uniform(-0.3, 0.3, 2)]
            for _ in range(4):
                a += d.uniform(-0.6, 0.6)
                p.append(p[-1] + 0.16 * np.array([np.cos(a), np.sin(a)]))
            m.slab(LineString(p).buffer(0.010, cap_style="flat").intersection(stone), (0, 0, lean * (p[2][1] - c.y) + 0.012), (1, 0, 0), (0, 1, 0), 0.004, "Cracks", "crack", lean=(0, lean))


def moss(m):
    """Tufts in the joints, as in the painted hall."""
    d = np.random.default_rng(210)
    for x, y, z, wide in ((-2.75, -0.30, PLINTH, 0.17), (2.05, -0.30, PLINTH, 0.13), (-1.42, -0.21, 2.62, 0.10), (0.72, -0.21, 3.28, 0.10), (3.02, -0.06, 1.50, 0.10), (-3.02, -0.06, 0.98, 0.10)):
        blobs = [Point(d.uniform(-wide, wide), d.uniform(-0.03, 0.01)).buffer(d.uniform(0.018, 0.038)) for _ in range(9)]
        blobs += [Point(d.uniform(-wide, wide) * 0.6, -d.uniform(0.04, 0.09)).buffer(d.uniform(0.012, 0.026)) for _ in range(4)]
        shape = unary_union(blobs + [LineString([(-wide, 0), (wide, 0)]).buffer(0.012)])
        shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
        m.slab(ragged(shape, int(x * 100) + 500, 0.006, 0.03), (x, y, z), (1, 0, 0), (0, 0, 1), 0.012, "Moss", "moss")


def build(works=False):
    m = Model()
    back_wall(m)
    archway(m)
    vault(m)
    for s in (-1, 1):
        pillar(m, s)
        sconce(m, s)
        banner(m, s)
    flagstones(m)
    moss(m)
    # Walls to the left and right, only to keep the light in.
    for s in (-1, 1):
        m.box((min(s * 5.2, s * 5.4), -9, -0.2), (max(s * 5.2, s * 5.4), 0.4, 6), "Side", "wall_a")
    if works:
        from works import add
        add(m)
    return m


def write(folder, works=False):
    build(works).write(folder, [level_view("hall", WIDTH, HEIGHT, EYE, FOCAL, HORIZON)], shines=("ember", "fire"), lights=[("SUN", 0, -5, 5, 0, 0.9, -0.4, 1, 1, 1, 2.65, 0.1)])


if __name__ == "__main__":
    import sys
    write(sys.argv[1], "--works" in sys.argv)
