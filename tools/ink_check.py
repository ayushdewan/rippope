#!/usr/bin/env python3
"""Checks that a redrawn picture of the city can stand in for the one the game has.

    uv run --with pillow --with numpy tools/ink_check.py <subject> <new image> [--out DIR] [--any-size] [--quick]
    uv run --with pillow --with numpy tools/ink_check.py <subject> <day image> --night <night image> [--out DIR]

`subject` is london, amphitheatre, redhook (its shell), or the name of a picture in resources/props such as cutaway_b01.
Compares size and transparency with the current file, measures how far buildings have moved, and writes to
DIR/<picture> (build/ink_check by default):

    overlay.jpg   the new picture with the game's own anchors, outlines and hit areas over it
    side.jpg      old and new next to each other, whole and in a detail
    lines.jpg     old lines in red over new ones in cyan; where they agree it is dark

Exits with 1 if anything fails. The places come from the app's own source, so what is drawn is what the game uses.
Styles differ in color, shading and lines, so a building is where the colors of the old picture best foretell those of the new
one, whatever they are: the shift with the most mutual information. Shadows, hatching and outlines of another width do not
move that, a building that is drawn elsewhere does. Comparing edges does not work, since much of a style is edges.
--any-size measures a draft in another size, scaled to the right one.

With --night, compares two new pictures that the game fades between: size, transparency, places, and whether each line of one
is a line of the other, or the fade would show both. Writes fade.jpg, a detail by day, halfway and at night, and
pair_lines.jpg, day lines in red over night lines in cyan. Check the day picture alone as well: this says nothing about
whether the two are where the game expects them.
"""
import argparse
import pathlib
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROPS = ROOT / "resources" / "props"
MAP = ROOT / "app" / "rippope" / "map"
NAMES = {"london": "london_atlas", "amphitheatre": "cutaway_arena", "redhook": "cutaway_shell"}

# How far a building may be from its old place, in pixels of the file, and how clearly it has to be found there: by what share
# the best match beats the best of those at places where it cannot belong. Mirrored pictures get up to 0.16, the London
# pictures 0.69 and more, the plain floors of the shell in a pale style 0.26.
MOVED = 1.0
FOUND = 0.2
# The same for tiles of the whole picture, which show a part that moved alone. They hold less to go by, so a tile only counts
# if it is found clearly, also in standard deviations of the wrong matches.
TILE, TILE_MOVED = 160, 2.0
TILE_FOUND, TILE_SIGMAS = 0.35, 8.0

# Share of a cut-out's edge that has to be within EDGE_NEAR pixels of the old edge, and the other way around.
EDGE_NEAR, EDGE_SHARE = 2, 0.95
# For two pictures that fade into each other: how far apart places may be, how many percent of the pixels may differ in
# transparency, and how many percent of the lines of one have to be within a pixel of a line of the other.
PAIR_MOVED = 0.5
PAIR_ALPHA = 0.05
PAIR_LINES = 70

# How far to look, in steps of COARSE pixels and then of one, and in how many colors.
COARSE, FAR = 4, 16
SEARCH = 6
COLORS = 16

DISTRICTS = ["Red Hook", "Sorting Mills", "Shutterglass", "Big Ben", "Railworks", "Kew", "Ledger Vaults", "Greenwich",
             "Royal Mint", "Fleet Street", "Telegraph", "Westminster", "Citadel", "Hope Brewery", "Loving Cup Pottery", "Amphitheatre"]


# What the game knows about places

def source(name):
    return (MAP / name).read_text()


def anchors(text, fn):
    """The `u:, v:` pairs in the body of `fn`, in order."""
    body = text[text.index(f"fn {fn}("):]
    body = body[:body.index("\n}")]
    return [(float(u), float(v)) for u, v in re.findall(r"u: ([\d.]+), v: ([\d.]+)", body)]


def numbers(text, const):
    body = text[text.index(f"const {const}:"):]
    return [int(n) for n in re.findall(r"\d+", body[body.index("= [") + 3:body.index("]\n")])]


def london_places():
    text, lines, hall = source("london_anchors.blood"), source("london_outlines.blood"), source("amphitheatre.blood")
    beacons, feet = anchors(text, "london_district_anchor"), anchors(text, "london_district_base_anchor")
    au, av = map(float, re.search(r"ARENA_UV: AnchorUV = AnchorUV \{ u: ([\d.]+), v: ([\d.]+)", hall).groups())
    beacons.append((au, av))
    feet.append((au, float(re.search(r"ARENA_BASE_V: f32 = ([\d.]+)", hall).group(1))))
    uv, starts = numbers(lines, "LONDON_OUTLINE_UV"), numbers(lines, "LONDON_OUTLINE_UV_FROM")
    outlines = []
    for a, b in zip(starts, starts[1:]):
        flat = uv[a:b]
        outlines.append([(flat[i] / 1e4, flat[i + 1] / 1e4) for i in range(0, len(flat), 2)])
    assert len(beacons) == len(feet) == len(outlines) == len(DISTRICTS), "the app's anchors have changed shape"
    return beacons, feet, outlines


def cutaway_places():
    text = source("cutaway_anchors.blood")
    rooms = anchors(text, "room_anchor")
    assert len(rooms) == 24, "the app's room anchors have changed shape"
    pitch = float(re.search(r"CUTAWAY_SLOT_DV: f32 = ([\d.]+)", text).group(1))
    return [rooms[i:i + 8] for i in (0, 8, 16)], anchors(text, "floor_tab_anchor"), anchors(text, "lift_anchor"), pitch


def crop_of(name):
    """The part of the 16:10 frame that picture `name` shows, as `cutaway_crop` in the app has it."""
    body = source("cutaway_anchors.blood")
    body = body[body.index("fn cutaway_crop("):]
    for test, rect in re.findall(r"if (.*?) \{\s*ui\.Rect \{ (.*?) \}", body[:body.index("\n}")], re.S):
        exact, starts = re.findall(r'== "(\w+)"', test), re.findall(r'starts_with\("(\w+)"\)', test)
        if name in exact or any(name.startswith(s) for s in starts):
            return tuple(float(n) for n in re.findall(r": ([\d.]+)", rect))
    return (0.0, 0.0, 1.0, 1.0)


# Finding things again

def box_mean(a, r):
    """The mean of the square of 2r+1 pixels around each one."""
    for axis in (0, 1):
        pad = [(r + 1, r) if i == axis else (0, 0) for i in (0, 1)]
        c = np.cumsum(np.pad(a, pad, "edge"), axis=axis, dtype=np.float64)
        n = c.shape[axis]
        a = (np.take(c, range(2 * r + 1, n), axis) - np.take(c, range(n - 2 * r - 1), axis)) / (2 * r + 1)
    return a.astype(np.float32)


def edges(img):
    """Where lines and edges are, for looking at. Evened out so that pale and dark styles show alike."""
    rgba = np.asarray(img.convert("RGBA"), dtype=np.float32)
    a = rgba[..., 3:] / 255
    # Cut-outs are seen on the game's parchment.
    flat = Image.fromarray((rgba[..., :3] * a + np.array([232, 220, 197]) * (1 - a)).astype(np.uint8)).convert("L")
    g = np.asarray(flat.filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32)
    gy, gx = np.gradient(g)
    e = np.hypot(gx, gy)
    e = np.minimum(e / (box_mean(e, 24) + 1.0), 4.0)
    for _ in range(3):
        e = box_mean(e, 2)
    return e - box_mean(e, 12)


def between(a, b, c):
    """Where between -0.5 and 0.5 the top of the curve through three neighbors is."""
    d = a - 2 * b + c
    return 0.0 if abs(d) < 1e-9 else float(np.clip(0.5 * (a - c) / d, -0.5, 0.5))


def few_colors(im):
    """Each pixel as the number of one of COLORS colors, which are picked for this picture from a sample of it."""
    k = max(1, round((im.width * im.height / 8000) ** 0.5))
    few = im.resize((im.width // k, im.height // k), Image.NEAREST).quantize(COLORS, method=Image.Quantize.MEDIANCUT, kmeans=2)
    picked = np.array(few.getpalette()[:3 * COLORS], np.float32).reshape(-1, 3)
    # The nearest of them to every color there is, in steps of 8.
    steps = np.arange(4, 256, 8, dtype=np.float32)
    every = np.stack(np.meshgrid(steps, steps, steps, indexing="ij"), -1).reshape(-1, 1, 3)
    table = ((every - picked) ** 2).sum(-1).argmin(1)
    p = np.asarray(im).astype(np.int64) >> 3
    return table[p[..., 0] * 1024 + p[..., 1] * 32 + p[..., 2]]


class Finder:
    """Finds what one picture shows in another of the same thing in other colors."""

    def __init__(self, old, new):
        self.pairs = {blur: [im.filter(ImageFilter.GaussianBlur(blur)) for im in (on_paper(old), on_paper(new))] for blur in (1.5, 4.0)}
        self.rng = np.random.default_rng(1)

    def find(self, mask, points=40000, wide=True):
        """(right, down, lead, standard deviations) for what `mask` covers, or None if that is all one color. Looks only nearby if not `wide`."""
        ys, xs = np.nonzero(mask)
        h, w = mask.shape
        pad = (COARSE * FAR if wide else SEARCH) + 60
        x0, y0 = max(xs.min() - pad, 0), max(ys.min() - pad, 0)
        box = (x0, y0, min(xs.max() + pad, w), min(ys.max() + pad, h))
        ys, xs = ys - y0, xs - x0

        def shares(blur, count):
            a, b = (few_colors(im.crop(box)) for im in self.pairs[blur])
            pick = self.rng.choice(len(ys), min(count, len(ys)), replace=False)
            y, x = ys[pick], xs[pick]
            was = a[y, x] * COLORS
            bh, bw = b.shape

            def at(i, j):
                """How much the old colors say about the new ones that are `i` further right and `j` further down."""
                n = np.bincount(was + b[np.clip(y + j, 0, bh - 1), np.clip(x + i, 0, bw - 1)], minlength=COLORS * COLORS)
                p = n.reshape(COLORS, COLORS) / len(y)
                q = np.outer(p.sum(1), p.sum(0))
                return float((p[p > 0] * np.log(p[p > 0] / q[p > 0])).sum())
            return at

        def best(at, middle, reach, step):
            span = range(-reach, reach + 1)
            m = np.array([[at(middle[0] + i * step, middle[1] + j * step) for i in span] for j in span])
            j, i = np.unravel_index(m.argmax(), m.shape)
            return m, int(i), int(j)

        # First roughly, in case it is far off, and then around both that place and the old one.
        near, reach = {(0, 0)}, SEARCH if wide else SEARCH - 2
        if wide:
            _, i, j = best(shares(4.0, 8000), (0, 0), FAR, COARSE)
            near.add(((i - FAR) * COARSE, (j - FAR) * COARSE))
        at = shares(1.5, points)
        found = None
        for middle in sorted(near):
            m, i, j = best(at, middle, reach, 1)
            if found is None or m[j, i] > found[2]:
                fx = between(*m[j, i - 1:i + 2]) if 0 < i < 2 * reach else 0.0
                fy = between(*m[j - 1:j + 2, i]) if 0 < j < 2 * reach else 0.0
                found = (middle[0] + i - reach + fx, middle[1] + j - reach + fy, m[j, i])
        if found[2] < 0.02:
            return None
        ring = [(round(q * np.cos(t)), round(q * np.sin(t))) for q in (24, 34, 46, 60) for t in np.arange(0, 6.2, 0.45 if wide else 0.9) + q]
        chance = np.array([at(round(found[0]) + i, round(found[1]) + j) for i, j in ring])
        return found[0], found[1], float(1 - chance.max() / found[2]), float((found[2] - chance.mean()) / (chance.std() + 1e-6))


def inside(size, points, grow):
    """The pixels inside a closed line, and up to `grow` around it."""
    im = Image.new("L", size)
    d = ImageDraw.Draw(im)
    d.polygon(points, fill=255)
    d.line(points + points[:2], fill=255, width=2 * grow, joint="curve")
    return np.asarray(im) > 0


def edge_shares(a, b):
    """Shares of the outline of `a` within EDGE_NEAR pixels of that of `b`, and the other way around."""
    def outline(m):
        im = Image.fromarray((m * 255).astype(np.uint8))
        return m & (np.asarray(im.filter(ImageFilter.MinFilter(3))) == 0)

    def near(m):
        return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * EDGE_NEAR + 1))) > 0

    oa, ob = outline(a), outline(b)
    return (oa & near(ob)).sum() / max(oa.sum(), 1), (ob & near(oa)).sum() / max(ob.sum(), 1)


# What to look at

def font(size):
    try:
        return ImageFont.truetype(str(ROOT / "resources" / "fonts" / "FiraCode-Regular.ttf"), size)
    except OSError:
        return ImageFont.load_default()


def strong_lines(img):
    """The clearest eighth of the picture's lines and edges."""
    e = edges(img)
    return e > np.quantile(e, 0.875)


def on_paper(img):
    """The picture as the game shows it, on its parchment."""
    w, h = img.size
    top, mid, low = (np.array(c, np.float32) for c in ((239, 230, 212), (232, 220, 197), (220, 206, 178)))
    t = np.linspace(0, 1, h)[:, None]
    col = np.where(t < 0.48, top + (mid - top) * t / 0.48, mid + (low - mid) * (t - 0.48) / 0.52)
    paper = Image.fromarray(np.repeat(col[:, None], w, 1).astype(np.uint8)).convert("RGBA")
    paper.alpha_composite(img.convert("RGBA"))
    return paper.convert("RGB")


class Pen:
    """Draws over a picture that shows part `crop` of the frame."""

    def __init__(self, img, crop):
        self.img, self.crop = img, crop
        self.d = ImageDraw.Draw(img, "RGBA")
        self.k = img.width / 1300 / max(crop[2], 0.5)
        self.f = font(round(13 * self.k))

    def xy(self, u, v):
        x, y, w, h = self.crop
        return (u - x) / w * self.img.width, (v - y) / h * self.img.height

    def dot(self, u, v, color, label=""):
        x, y = self.xy(u, v)
        r = 5 * self.k
        self.d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=color, outline="black")
        if label:
            self.d.text((x + r + 2, y), label, fill="white", font=self.f, anchor="lm", stroke_width=round(2 * self.k), stroke_fill="black")

    def oval(self, u, v, rx, ry, color):
        x, y = self.xy(u, v)
        self.d.ellipse([x - rx, y - ry, x + rx, y + ry], outline=color, width=max(1, round(1.4 * self.k)))

    def line(self, uvs, color, wide=2.0):
        self.d.line([self.xy(*p) for p in uvs], fill=color, width=max(1, round(wide * self.k)), joint="curve")

    def box(self, u, v, w, h, color):
        self.line([(u, v), (u + w, v), (u + w, v + h), (u, v + h), (u, v)], color)


def draw_london(pen):
    beacons, feet, outlines = london_places()
    # Fifteen points around a marker belong to it, with the picture 1320 points wide.
    near = 15 / 1320 * pen.img.width
    for i, name in enumerate(DISTRICTS):
        pen.line(outlines[i] + outlines[i][:1], "#ffd400" if i < 15 else "#ff4fd8", 2.4)
        pen.line([beacons[i], feet[i]], "#ffffffb0", 1.2)
        pen.dot(*feet[i], "#39c0ff")
        pen.oval(*beacons[i], near, near, "#ff3b30")
        pen.dot(*beacons[i], "#ff3b30", name)


def draw_cutaway(pen, name):
    if name == "cutaway_arena":
        # Fractions of the file, not of the frame. The board and names are placed by web/src/duel/duel.css.
        import json
        pen.crop = (0.0, 0.0, 1.0, 1.0)
        for place, (u, v) in json.loads((ROOT / "resources/3d/arena_anchors.json").read_text())["places"].items():
            pen.dot(u, v, "#ff3b30", place)
        pen.box(0.364, 0.186, 0.174, 0.106, "#ff4fd8")
        return
    rooms, tabs, lifts, pitch = cutaway_places()
    frame_w, frame_h = pen.img.width / pen.crop[2], pen.img.height / pen.crop[3]
    bays = {"cutaway_z0": [0], "cutaway_lift": [0]}.get(name, [1] if re.fullmatch(r"cutaway_b\d\d", name) else [0, 1, 2])
    for b in bays:
        for i, (u, v) in enumerate(rooms[b]):
            pen.oval(u, v, 0.038 * frame_w, 0.028 * frame_h, "#ffd400")
            # The game counts the front row the other way.
            pen.dot(u, v, "#ff3b30", str(i if i < 4 else 11 - i))
        pen.dot(*lifts[b], "#39c0ff", f"lift {b}")
        pen.line([(0.19, tabs[b][1]), (0.81, tabs[b][1])], "#39c0ffa0", 1.2)
    if name == "cutaway_shell":
        for v in (0.56, 0.56 + pitch):
            pen.line([(0.2555, v), (0.7625, v)], "#ff4fd8", 2.0)
        for v in (0.268, 0.952):
            pen.line([(0.19, v), (0.81, v)], "#39ff88", 1.2)


def side_by_side(old, new, detail, path):
    """Both pictures whole, and below them the part `detail` at one pixel for one, if it fits."""
    wide, gap = 1400, 12
    a, b = on_paper(old), on_paper(new)
    whole = [im.resize((wide, round(im.height * wide / im.width)), Image.LANCZOS) for im in (a, b)]
    x, y, w, h = (round(n * s) for n, s in zip(detail, a.size * 2))
    parts = [im.crop((x, y, x + w, y + h)) for im in (a, b)]
    if w > wide:
        parts = [im.resize((wide, round(h * wide / w)), Image.LANCZOS) for im in parts]
    top = whole[0].height + 40
    out = Image.new("RGB", (2 * wide + gap, top + parts[0].height + 4), (30, 26, 32))
    d = ImageDraw.Draw(out)
    for i, label in enumerate(("now", "new")):
        left = i * (wide + gap)
        d.text((left + 8, 6), label, fill="white", font=font(20))
        out.paste(whole[i], (left, 34))
        out.paste(parts[i], (left + (wide - parts[i].width) // 2, top))
    out.save(path, quality=90)


def regions_of(name, solid):
    """What to find again, with a name for each: the buildings of the city, or the halves or quarters of a cut-out."""
    h, w = solid.shape
    if name == "london_atlas":
        return [(label, inside((w, h), [(u * w, v * h) for u, v in line], 14)) for label, line in zip(DISTRICTS, london_places()[2])]
    ys, xs = np.nonzero(solid)
    # Floors and beams look much the same a little to the side, so the parts are large, and those of the empty shell largest.
    rows, cols = (1, 2) if h < 0.6 * w else (2, 1) if h > w or name == "cutaway_shell" else (2, 2)
    yb = np.linspace(ys.min(), ys.max() + 1, rows + 1).astype(int)
    xb = np.linspace(xs.min(), xs.max() + 1, cols + 1).astype(int)
    out = []
    for r in range(rows):
        for c in range(cols):
            m = np.zeros_like(solid)
            m[yb[r]:yb[r + 1], xb[c]:xb[c + 1]] = solid[yb[r]:yb[r + 1], xb[c]:xb[c + 1]]
            if m.sum() > 0.02 * solid.sum():
                out.append((" ".join((["upper", "lower"][r:r + 1] if rows > 1 else []) + (["left", "right"][c:c + 1] if cols > 1 else [])), m))
    return out


class Report:
    def __init__(self):
        self.bad = []

    def say(self, ok, text):
        print(f"{'ok  ' if ok else 'FAIL'}  {text}")
        if not ok:
            self.bad.append(text)

    def end(self):
        print("FAILS: " + "; ".join(self.bad) if self.bad else "PASSES")
        return 1 if self.bad else 0


def check_places(rep, name, old, new, solid, most, tile_most, quick):
    finder = Finder(old, new)
    print(f"      where things are now, in pixels of the file (up to {most} is fine)")
    print(f"      {'':<16}{'right':>7}{'down':>7}{'lead':>7}")
    for label, mask in regions_of(name, solid):
        dx, dy, found, _ = finder.find(mask) or (0.0, 0.0, 0.0, 0.0)
        word = "not found" if found < FOUND else "moved" if max(abs(dx), abs(dy)) > most else ""
        print(f"      {label:<16}{dx:>7.1f}{dy:>7.1f}{found:>7.2f}  {word}")
        if word:
            rep.bad.append(f"{label} {word}")
    if quick:
        return
    astray, seen = [], 0
    h, w = solid.shape
    if not solid.all():
        # The outline around a cut-out may be drawn quite differently on its two sides, which looks like a move in a tile that
        # holds little else. Where the edge itself is, the transparency has told exactly.
        solid = np.asarray(Image.fromarray(solid).convert("L").filter(ImageFilter.MinFilter(25))) > 0
    for y in range(0, h - TILE // 2, TILE):
        for x in range(0, w - TILE // 2, TILE):
            m = np.zeros_like(solid)
            m[y:y + TILE, x:x + TILE] = solid[y:y + TILE, x:x + TILE]
            if m.sum() < TILE * TILE / 3:
                continue
            dx, dy, found, sigmas = finder.find(m, 6000, wide=False) or (0.0, 0.0, 0.0, 0.0)
            if found < TILE_FOUND or sigmas < TILE_SIGMAS:
                continue
            seen += 1
            if max(abs(dx), abs(dy)) > tile_most:
                astray.append((x, y, dx, dy))
    rep.say(not astray, f"{seen} tiles of {TILE} px found, {len(astray)} of them more than {tile_most} px off")
    for x, y, dx, dy in astray:
        print(f"      tile at {x},{y}: {dx:.1f} right, {dy:.1f} down")


def detail_of(name):
    return {"london_atlas": (0.40, 0.29, 0.30, 0.22), "cutaway_arena": (0.2, 0.12, 0.5, 0.34),
            "cutaway_shell": (0.05, 0.2, 0.68, 0.45)}.get(name, (0.0, 0.0, 0.7, 1.0))


def opened(path):
    im = Image.open(path)
    im.load()
    return im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")


def alpha(im):
    return np.asarray(im.convert("RGBA"))[..., 3]


def check_pair(name, day_path, night_path, out, quick):
    rep = Report()
    day, night = opened(day_path), opened(night_path)
    print(f"{name}: day {day_path}\n{'':<{len(name)}}  night {night_path}")
    rep.say(day.size == night.size, f"size {day.width}x{day.height} by day, {night.width}x{night.height} at night")
    if day.size != night.size:
        return rep.end()
    a, b = alpha(day).astype(int), alpha(night).astype(int)
    if min(a.min(), b.min()) < 255:
        rep.say(a.min() < 255 and b.min() < 255, "both are cut out")
        differ = 100 * (np.abs(a - b) > 8).mean()
        rep.say(differ <= PAIR_ALPHA, f"{differ:.3f} % of the pixels are clearer in one than in the other (up to {PAIR_ALPHA} is fine)")
    else:
        rep.say(True, "neither has any transparency")
    solid = (a > 127) & (b > 127)
    check_places(rep, name, day, night, solid, PAIR_MOVED, 2 * PAIR_MOVED, quick)
    lines = [strong_lines(im) & solid for im in (day, night)]
    wide = [np.asarray(Image.fromarray(m).convert("L").filter(ImageFilter.MaxFilter(3))) > 0 for m in lines]
    both = [100 * (lines[i] & wide[1 - i]).sum() / max(lines[i].sum(), 1) for i in (0, 1)]
    rep.say(min(both) >= PAIR_LINES,
            f"lines: {both[0]:.0f} % of those by day are there at night, {both[1]:.0f} % the other way (at least {PAIR_LINES})")
    out.mkdir(parents=True, exist_ok=True)
    ink = [np.where(m, 0, 255).astype(np.uint8) for m in (lines[1], lines[0])]
    Image.fromarray(np.dstack([ink[0], ink[1], ink[1]])).save(out / "pair_lines.jpg", quality=85)
    x, y, w, h = (round(n * s) for n, s in zip(detail_of(name), day.size * 2))
    parts = [on_paper(im).crop((x, y, x + w, y + h)) for im in (day, night)]
    parts.insert(1, Image.blend(*parts, 0.5))
    strip = Image.new("RGB", (3 * w + 24, h), (30, 26, 32))
    for i, im in enumerate(parts):
        strip.paste(im, (i * (w + 12), 0))
    strip.save(out / "fade.jpg", quality=90)
    print(f"      {out}/fade.jpg, pair_lines.jpg")
    return rep.end()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("subject")
    ap.add_argument("image", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "build" / "ink_check")
    ap.add_argument("--night", type=pathlib.Path, help="the picture that `image` fades into")
    ap.add_argument("--any-size", action="store_true")
    ap.add_argument("--quick", action="store_true", help="only whole buildings, not tiles")
    opt = ap.parse_args()
    name = NAMES.get(opt.subject, opt.subject)
    if not (PROPS / f"{name}.webp").exists():
        sys.exit(f"no picture resources/props/{name}.webp; subjects are {', '.join(NAMES)}, or a picture's name")
    if opt.night:
        return check_pair(name, opt.image, opt.night, opt.out / name, opt.quick)
    old, new = Image.open(PROPS / f"{name}.webp"), opened(opt.image)
    rep = Report()
    say = rep.say
    print(f"{name}: {opt.image}")
    # Size
    same = new.size == old.size
    if not same and opt.any_size:
        print(f"note  {new.width}x{new.height}, measured as if it were {old.width}x{old.height}")
    else:
        say(same, f"size {new.width}x{new.height}, now {old.width}x{old.height}")
    if abs(new.width / new.height / (old.width / old.height) - 1) > 0.002:
        say(False, "another shape: the game would stretch it")
    if not same:
        new = new.resize(old.size, Image.LANCZOS)

    # Transparency
    a_old, a_new = alpha(old), alpha(new)
    clear = tuple(100 * (a == 0).mean() for a in (a_new, a_old))
    part = tuple(100 * ((a > 0) & (a < 255)).mean() for a in (a_new, a_old))
    if a_old.min() == 255:
        say(a_new.min() == 255, f"no transparency allowed; lowest alpha {a_new.min()}")
    else:
        say(abs(clear[0] - clear[1]) <= 1.5, f"clear {clear[0]:.1f} % of the picture, now {clear[1]:.1f} %")
        say(part[0] <= part[1] + 2.0, f"half clear {part[0]:.1f} %, now {part[1]:.1f} %")
        rim = max(int(a_new[0].max()), int(a_new[-1].max()), int(a_new[:, 0].max()), int(a_new[:, -1].max()))
        say(rim == 0, f"the outermost pixels are clear; highest alpha there {rim}")
        kept, added = edge_shares(a_old > 127, a_new > 127)
        say(min(kept, added) >= EDGE_SHARE,
            f"cut-out: {100 * kept:.1f} % of the old edge has a new one within {EDGE_NEAR} px, {100 * added:.1f} % the other way")

    w, h = old.size
    check_places(rep, name, old, new, a_old > 127, MOVED, TILE_MOVED, opt.quick)
    if name == "cutaway_shell":
        # While floors ride past, this strip of the shell is repeated from bay to bay.
        x0, x1 = round((0.2555 - 0.15) / 0.8 * w), round((0.7625 - 0.15) / 0.8 * w)
        pitch = cutaway_places()[3]

        def seam(im):
            p = np.asarray(im.convert("RGB").filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)[:, x0:x1]
            return float(np.abs(p[round(0.56 * h)] - p[round((0.56 + pitch) * h)]).mean())

        s_new, s_old = seam(new), seam(old)
        say(s_new <= max(2.5 * s_old, 8.0), f"bays repeat: rows {0.56} and {0.56 + pitch:.3f} differ by {s_new:.1f}, now {s_old:.1f} (of 255)")

    # Pictures
    out = opt.out / name
    out.mkdir(parents=True, exist_ok=True)
    over = on_paper(new)
    pen = Pen(over, crop_of(name))
    if name == "london_atlas":
        draw_london(pen)
    elif name.startswith("cutaway_"):
        draw_cutaway(pen, name)
    over.save(out / "overlay.jpg", quality=88)
    side_by_side(old, new, detail_of(name), out / "side.jpg")
    ink = [np.clip(255 - 90 * edges(im), 0, 255).astype(np.uint8) for im in (new, old)]
    Image.fromarray(np.dstack([ink[0], ink[1], ink[1]])).save(out / "lines.jpg", quality=85)
    print(f"      {out}/overlay.jpg, side.jpg, lines.jpg")
    return rep.end()


if __name__ == "__main__":
    sys.exit(main())
