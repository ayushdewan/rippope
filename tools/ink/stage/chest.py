"""The treasure of a won fight: an open chest, plain for a common enemy and grander for a boss. It has the sizes and the footing of the
painted one, see bake_prop in tools/build_props.py: its nearest corner stands in the middle, 15 dots above the lower edge."""
import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from model import Model, unit

# name: width and height of the picture, length, depth and height of the box, how much there is in it
KINDS = {
    "chest": (175, 202, 0.93, 0.78, 0.50, 40, False),
    "chest_grand": (215, 224, 1.20, 0.90, 0.54, 76, True),
}
AROUND, ABOVE = np.radians(38), np.radians(31)
MARGIN = 15


class Chest:
    def __init__(self, name):
        self.w, self.h, self.long, self.deep, self.high, self.coins, self.grand = KINDS[name]
        self.m = Model()
        self.d = np.random.default_rng(3 if self.grand else 2)
        self.box()
        self.lid()
        self.gold()

    def planks(self, x0, x1, levels, at, right, up, thing, stuff, deep=0.05):
        for j in range(len(levels) - 1):
            x = np.linspace(x0, x1, 7)
            low = levels[j] + (self.d.uniform(-0.006, 0.006, 7) if j else 0)
            high = levels[j + 1] - 0.004 + (self.d.uniform(-0.006, 0.006, 7) if j + 2 < len(levels) else 0)
            shape = Polygon([*zip(x, np.broadcast_to(low, 7)), *zip(x[::-1], np.broadcast_to(high, 7)[::-1])])
            n = np.cross(right, up)
            self.m.slab(shape, np.asarray(at, float) + n * self.d.uniform(-0.006, 0.006), right, up, deep, f"{thing}{j % 2}", stuff[j % len(stuff)])

    def box(self):
        m, l, p, h = self.m, self.long / 2, self.deep / 2, self.high
        x, y, z = np.eye(3)
        levels = np.linspace(0.02, h - 0.02, 4)
        wood = ["chest_wood_a", "chest_wood_b", "chest_wood_c"]
        self.planks(-l, l, levels, (0, -p, 0), x, z, "Front", wood)
        self.planks(-p, p, levels, (l, 0, 0), y, z, "Side", wood[1:] + wood[:1])
        # The far walls, of which one sees the inside, and the rim all round.
        m.box((-l, p - 0.05, 0), (l, p, h), "Back", "chest_inside")
        m.box((-l, -p, 0), (-l + 0.05, p, h), "Back", "chest_inside")
        for low, high in (((-l, -p - 0.01, h - 0.05), (l, -p + 0.06, h)), ((l - 0.06, -p, h - 0.05), (l + 0.01, p, h)), ((-l, p - 0.06, h - 0.05), (l, p, h)), ((-l, -p, h - 0.05), (-l + 0.06, p, h))):
            m.box(low, high, "Rim", "chest_wood_a")
        # Irons on the corners that can be seen: a post with a block at each end.
        t = 0.022
        for cx, cy in ((-l, -p), (l, -p), (l, p)):
            sx, sy = np.sign(cx), np.sign(cy)
            for z0, z1, wide, more in ((0.13, h - 0.13, 0.085, 0.0), (0.0, 0.15, 0.150, 0.018), (h - 0.15, h + 0.015, 0.150, 0.018)):
                a, b = cx - sx * wide, cx + sx * (t + more)
                c, e = cy - sy * wide, cy + sy * (t + more)
                m.box((min(a, b), min(c, e), z0), (max(a, b), max(c, e), z1), "Irons", "chest_gold")
                if more:
                    if sy < 0:
                        m.turned((cx - sx * 0.065, cy - t - more, (z0 + z1) / 2), (0, -1, 0), [(0, 0.028), (0.014, 0.020)], "Irons", "chest_brass", sides=8)
                    if sx > 0:
                        m.turned((cx + t + more, cy - sy * 0.065, (z0 + z1) / 2), (1, 0, 0), [(0, 0.028), (0.014, 0.020)], "Irons", "chest_brass", sides=8)
        # Lock.
        plate = unary_union([Point(0, 0).buffer(0.105, 10), box(-0.135, -0.05, 0.135, 0.075), Polygon([(-0.05, -0.07), (0.05, -0.07), (0, -0.165)])])
        if self.grand:
            plate = unary_union([affinity.scale(plate, 1.25, 1.1), *[affinity.translate(affinity.rotate(affinity.scale(Point(0, 0).buffer(0.05, 8), 1.5, 0.6), s * q), s * 0.17, v) for s in (-1, 1) for q, v in ((35, 0.07), (-35, -0.05))]])
        m.slab(plate, (0, -p - 0.035, h * 0.60), x, z, 0.05, "Lock", "chest_gold")
        hole = unary_union([Point(0, 0.02).buffer(0.032, 8), Polygon([(-0.014, 0.01), (0.014, 0.01), (0.026, -0.065), (-0.026, -0.065)])])
        m.slab(hole, (0, -p - 0.042, h * 0.60), x, z, 0.008, "Lock", "chest_dark")

    def lid(self):
        m, l, p = self.m, self.long / 2, self.deep
        turn = np.radians(66)
        hinge = np.array([0, p / 2, self.high + 0.015])
        along, over = np.array([0, -np.cos(turn), np.sin(turn)]), np.array([0, np.sin(turn), np.cos(turn)])
        rise = 0.30

        def arc(q, r):
            return hinge + along * (p / 2 - (p / 2 + r) * np.cos(q)) + over * (rise + r) * np.sin(q)

        cuts = np.linspace(0, np.pi, 7)
        for i in range(6):
            a, b = cuts[i], cuts[i + 1]
            wood = f"chest_wood_{'abc'[i % 3]}"
            m.sheet(lambda u, v: arc(a + (b - a) * v, 0.0) + np.array([l - 2 * l * u, 0, 0]), 4, 5, f"Lid{i % 2}", wood)
            m.sheet(lambda u, v: arc(a + (b - a) * v, -0.045) + np.array([-l + 2 * l * u, 0, 0]), 4, 5, f"Lining{i % 2}", f"chest_lining_{'ab'[i % 2]}")
        # The two ends, the edge that meets the box, and the bands.
        half = Polygon([(p / 2 - p / 2 * np.cos(q), rise * np.sin(q)) for q in np.linspace(0, np.pi, 20)])
        for s in (-1, 1):
            at = hinge + np.array([l if s > 0 else -l + 0.05, 0, 0])
            m.slab(half, at, along, over, 0.05, "LidEnd", "chest_wood_b") if np.cross(along, over)[0] > 0 else m.slab(affinity.scale(half, -1, 1, origin=(0, 0)), at, -along, over, 0.05, "LidEnd", "chest_wood_b")
        ring = unary_union([half.buffer(0.012).difference(half.buffer(-0.055))])
        flip = np.cross(along, over)[0] < 0
        m.slab(affinity.scale(ring, -1, 1, origin=(0, 0)) if flip else ring, hinge + np.array([l + 0.012, 0, 0]), -along if flip else along, over, 0.014, "LidBand", "chest_gold")
        rim = box(-l, 0, l, 0.05)
        m.slab(rim, hinge + along * (p - 0.05) - over * 0.002, (1, 0, 0), along, 0.03, "LidBand", "chest_gold")
        for x in (-l * 0.62, l * 0.62):
            wide = 0.075 if not self.grand else 0.09
            for i in range(3):
                a, b = np.pi * i / 3, np.pi * (i + 1) / 3
                m.sheet(lambda u, v: arc(a + (b - a) * v, 0.028) + np.array([x + wide - 2 * wide * u, 0, 0]), 1, 8, "LidBand", "chest_gold")
                for side in (-1, 1):
                    m.sheet(lambda u, v: arc(a + (b - a) * v, 0.028 * u if side > 0 else 0.028 * (1 - u)) + np.array([x + side * wide, 0, 0]), 1, 8, "LidBand", "chest_gold", round_=False)
            m.box((x - 0.06, p / 2 - 0.03, self.high - 0.05), (x + 0.06, p / 2 + 0.03, self.high + 0.05), "Hinge", "chest_brass")

    def gold(self):
        m, d, l, p = self.m, self.d, self.long / 2 - 0.09, self.deep / 2 - 0.09
        top = lambda x, y: self.high - 0.05 + 0.15 * (1 - (x / l) ** 2 * 0.8) * (1 - (y / p) ** 2 * 0.8)
        m.box((-l - 0.03, -p - 0.03, 0.05), (l + 0.03, p + 0.03, self.high - 0.09), "Heap", "chest_coin_b")
        # Coins do not lie closer than half their width, so each stays readable.
        spots, tries = [], 0
        while len(spots) < self.coins and tries < 6000:
            tries += 1
            x, y = d.uniform(-l, l), d.uniform(-p, p)
            if all((x - a) ** 2 + (y - b) ** 2 > 0.0086 for a, b in spots):
                spots.append((x, y))
        for x, y in sorted(spots, key=lambda q: q[0] - q[1], reverse=True):
            r = d.uniform(0.076, 0.092)
            m.turned((x, y, top(x, y) + d.uniform(-0.012, 0.012)), unit((d.uniform(-0.55, 0.55), d.uniform(-0.75, 0.25), 1)), [(0, r), (0.026, r)], "Coins", f"chest_coin_{'abc'[d.integers(3)]}", sides=14)
        self.gem((0.10, -0.08) if not self.grand else (-0.20, -0.14), 0.115 if not self.grand else 0.125, "gem_green", top)
        if self.grand:
            self.gem((0.30, -0.20), 0.125, "gem_red", top)
            at = np.array([0.04, 0.10, top(0.04, 0.10) + 0.05])
            tip = unit((0.16, -0.42, 1))
            side = unit(np.cross(tip, (0, 1, 0)))
            other = np.cross(tip, side)
            q = np.linspace(0, 2 * np.pi, 41)
            high = 0.085 + 0.115 * np.abs(np.cos(q * 5 / 2)) ** 2.2
            band = lambda k, h, r: at + side * r * np.cos(q[k]) + other * r * np.sin(q[k]) + tip * h
            pts = [band(k, 0, 0.165) for k in range(41)] + [band(k, high[k], 0.19) for k in range(41)]
            faces = [f for k in range(40) for f in ((k, k + 1, k + 42), (k, k + 42, k + 41))]
            m.solid(pts, faces, "Crown", "chest_gold", round_=True)
            m.solid([p - (p - at) * 0.06 for p in pts], [(a, c, b) for a, b, c in faces], "CrownIn", "chest_coin_b", round_=True)

    def gem(self, at, r, stuff, top):
        """Cut with a flat table and two rows of facets."""
        m = self.m
        foot = np.array([*at, top(*at) + 0.05])
        tip = unit((0.12, -0.38, 1))
        side = unit(np.cross(tip, (0, 1, 0)))
        other = np.cross(tip, side)
        ring = lambda n, r, h, off: [foot + side * r * np.cos(q) + other * r * np.sin(q) + tip * h for q in (np.arange(n) + off) / n * 2 * np.pi]
        a, b = ring(6, r, 0.0, 0), ring(6, r * 0.62, r * 0.62, 0.5)
        low = foot - tip * r * 0.9
        part = None
        for n in range(6):
            j = (n + 1) % 6
            for f in ([a[n], a[j], b[n]], [a[j], b[j], b[n]], [a[j], a[n], low]):
                part = m.solid(f, [(0, 1, 2)], "Gem", f"{stuff}_{'ab'[n % 2]}", part=part)
        m.solid(b, [(0, i, i + 1) for i in range(1, 5)], "Gem", f"{stuff}_c", part=part)

    def views(self, name):
        """Seen from the front and right, from above."""
        ca, sa, ce, se = np.cos(AROUND), np.sin(AROUND), np.cos(ABOVE), np.sin(ABOVE)
        back = np.array([sa * ce, -ca * ce, se])
        right = np.array([ca, sa, 0.0])
        up = np.cross(back, right)
        near = np.array([self.long / 2 + 0.03, -self.deep / 2 - 0.03, 0.0])
        p = np.array(self.m.points)
        u, v = (p - near) @ right, (p - near) @ up
        # As large as fits, with the nearest corner in the middle of the lower edge.
        k = min((self.h - 2 * MARGIN) / (v.max() - v.min()), (self.w / 2 - MARGIN * 0.6) / max(u.max(), -u.min()))
        eye = near + back * 20
        place = [*right, -right @ eye, *up, -up @ eye, *back, -back @ eye, 0, 0, 0, 1]
        clip = [2 * k / self.w, 0, 0, 0, 0, 2 * k / self.h, 0, 2 * (MARGIN - v.min() * 0 * k) / self.h - 1, 0, 0, -0.01, 0, 0, 0, 0, 1]
        return [(name, "ORTHO", self.w, self.h, place, clip)]


def write(folder, name):
    c = Chest(name)
    c.m.write(folder, c.views(name), lights=[("SUN", 0, -5, 5, 0.42, 0.66, -0.62, 1, 1, 1, 2.65, 0.1)])


def with_shadow(picture, name):
    """The soft shadow that the painted chest has, under the drawn one."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = picture.size
    wide, deep = w - 2 * MARGIN, (w - 2 * MARGIN) * 0.56
    shade = Image.new("L", (w, h), 0)
    spread, x, foot = MARGIN * 0.55, w / 2, h - MARGIN
    ImageDraw.Draw(shade).polygon([(x, foot - deep - spread), (x + wide / 2 + spread, foot - deep / 2), (x, foot + spread * 0.8), (x - wide / 2 - spread, foot - deep / 2)], fill=205)
    shade = shade.filter(ImageFilter.GaussianBlur(MARGIN * 0.32))
    out = Image.merge("RGBA", [Image.new("L", (w, h), v) for v in (12, 7, 18)] + [shade])
    out.alpha_composite(picture)
    return out


if __name__ == "__main__":
    import sys
    write(sys.argv[1], sys.argv[2])
