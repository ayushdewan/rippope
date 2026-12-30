#!/usr/bin/env python3
"""Draws the frames of a hero again. HOWTO.md explains how.

    uv run --with pillow --with numpy tools/ink/heroes/draw.py HERO [CLIP ...] [options]

HERO is a folder here with a hero.py in it. CLIP is idle, combat_enter, combat, failure, celebrate, or poses for the seven single pictures;
without any, all are drawn. Frames go to OUT as <hero_>idle_00.webp (260x320) and to OUT/2x (520x640).

    --out DIR      where the frames go, build/ink/heroes/out by default
    --work DIR     where inked layers are kept, so they are drawn only once; build/ink/heroes/work by default
    --program FILE the drawing program, build/ink/heroes/heroes by default; it is built if it is not there
    --hall FILE    the hall behind the films, resources/props/arena.webp by default
    --frames 0,5   only these frames of the clips
    --look NAME    no frames, but WORK/<hero>/look_NAME.png: the painting NAME with a ruler, its joints, bones and the outlines of its layers.
                   --look NAME:x,y,w,h enlarges a part of it
    --layers NAME  the same with the inked layers of a drawing pulled apart
    --sheet        also WORK/<hero>/<clip>.jpg, the frames side by side, the old ones above
    --film         also WORK/<hero>/<clip>.mp4, old beside new over the hall, at the speed of the game
"""
import argparse
import atexit
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
SPRITES = ROOT / "resources" / "sprites"
BUILD = ROOT / "build" / "ink"
sys.path.insert(0, str(HERE))
import puppet  # noqa: E402

W, H, FOOT = 260, 320, 4
# Frames, how much the game enlarges them, and milliseconds each, as in app/rippope/sprites.blood and run/arena.blood.
CLIPS = {"idle": (20, 1.0, 200), "combat_enter": (12, 1.15, 30), "combat": (16, 1.15, 48), "failure": (20, 1.15, 90), "celebrate": (20, 1.30, 90)}
POSES = ["tier1_idle", "tier1_cast", "tier1_victory", "tier1_hurt", "tier2_idle", "tier3_idle", "tier4_idle"]
# Dots of an inked layer for every dot of the painting, and dots of a frame in the making for every dot of a 260x320 frame.
K, FINE = 1.5, 4


def load(hero):
    spec = importlib.util.spec_from_file_location(f"hero_{hero}", HERE / hero / "hero.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def smaller(image, size):
    """Shrinks a cut-out without dark or pale rims."""
    a = np.asarray(image).astype("float32")
    a = np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3]])
    b = np.dstack([np.asarray(Image.fromarray(a[..., i]).resize(size, Image.LANCZOS)) for i in range(4)]).clip(0, 255)
    b[..., :3] = (b[..., :3] * 255 / b[..., 3:].clip(1e-3)).clip(0, 255)
    return Image.fromarray(b.round().astype("uint8"), "RGBA")


# Cutting ------------------------------------------------------------------------------------------------------------------------------------

def outline(size, areas):
    """A mask of outlines, its edge one dot soft."""
    big = Image.new("L", (size[0] * 3, size[1] * 3), 0)
    pen = ImageDraw.Draw(big)
    for area in areas:
        pen.polygon([(x * 3, y * 3) for x, y in area], fill=255)
    return big.resize(size, Image.BOX)


def heal(rgba, known):
    """Fills what is not known from what is around it, coarse to fine. Both the color and whether anything is there. What is hidden lies in the
    shade of what hides it, so bright rims and black lines around it count for little."""
    tone = rgba[..., :3].max(2)
    count = (0.03 + np.exp(-(((tone - 0.24) / 0.17) ** 2))) * rgba[..., 3]
    levels = [(np.dstack([rgba[..., :3] * count[..., None], rgba[..., 3], count]) * known[..., None], known)]
    while min(levels[-1][1].shape) > 2:
        c, k = levels[-1]
        h, w = (c.shape[0] + 1) // 2 * 2, (c.shape[1] + 1) // 2 * 2
        c = np.pad(c, ((0, h - c.shape[0]), (0, w - c.shape[1]), (0, 0)))
        k = np.pad(k, ((0, h - k.shape[0]), (0, w - k.shape[1])))
        c = c[::2, ::2] + c[1::2, ::2] + c[::2, 1::2] + c[1::2, 1::2]
        k = k[::2, ::2] + k[1::2, ::2] + k[::2, 1::2] + k[1::2, 1::2]
        # What is known well enough counts in full, so that gaps fill smoothly.
        s = np.maximum(k, 1.0)
        levels.append((c / s[..., None], k / s))
    c, k = levels[-1]
    full = c / np.maximum(k, 1e-6)[..., None]
    for c, k in reversed(levels[:-1]):
        up = np.dstack([np.asarray(Image.fromarray(full[..., i].astype("float32")).resize((c.shape[1], c.shape[0]), Image.BILINEAR)) for i in range(5)])
        full = c + up * (1 - np.minimum(k, 1.0))[..., None]
    color = full[..., :3] / np.maximum(full[..., 4:], 1e-5)
    a = np.clip((full[..., 3:4] - 0.40) / 0.20, 0, 1)
    return np.where((known > 0.99)[..., None], rgba, np.dstack([color, a]))


def specks(part, small=150):
    """1 where a part is worth keeping, 0 where a small dark speck floats in the air: dirt of the painting, or a scrap left by a cut. Sparks are
    bright and stay."""
    dots = part[..., 3] > 0.03
    grid = np.pad(dots, ((0, -dots.shape[0] % 4), (0, -dots.shape[1] % 4)))
    grid = grid.reshape(grid.shape[0] // 4, 4, grid.shape[1] // 4, 4)
    many, seen, keep = grid.sum((1, 3)), np.zeros((grid.shape[0], grid.shape[2]), bool), np.ones(dots.shape, "float32")
    for y, x in zip(*np.nonzero(many)):
        if seen[y, x]:
            continue
        island, todo = [], [(y, x)]
        seen[y, x] = True
        while todo:
            a, b = todo.pop()
            island.append((a, b))
            for c in range(max(a - 1, 0), min(a + 2, many.shape[0])):
                for d in range(max(b - 1, 0), min(b + 2, many.shape[1])):
                    if many[c, d] and not seen[c, d]:
                        seen[c, d] = True
                        todo.append((c, d))
        if sum(many[c] for c in island) < small:
            where = np.zeros(many.shape, bool)
            where[tuple(zip(*island))] = True
            where = np.repeat(np.repeat(where, 4, 0), 4, 1)[: dots.shape[0], : dots.shape[1]] & dots
            if part[where][:, :3].max(1).mean() < 0.45:
                keep[where] = 0
    return keep


def cut(hero, drawing):
    """The painting of every layer, whole where the layers in front hide it."""
    folder = HERE / hero.__name__.removeprefix("hero_")
    image = Image.open(SPRITES / "src" / drawing.source).convert("RGBA")
    source = np.asarray(image).astype("float32") / 255
    # The paintings are a trace see-through all over (253 of 255), and the hall would shimmer through.
    source[..., 3] = np.minimum(source[..., 3] / 0.98, 1)
    none = Image.new("L", image.size, 0)
    masks = [outline(image.size, layer.area) if layer.area else none for layer in drawing.layers]
    number = lambda im: np.asarray(im).astype("float32") / 255  # noqa: E731
    out = {}
    for i, layer in enumerate(drawing.layers):
        if layer.picture:
            out[layer.name] = Image.open(folder / layer.picture).convert("RGBA")
            if out[layer.name].size != image.size:
                raise SystemExit(f"{layer.picture} is not as large as {drawing.source}")
            continue
        front, behind = none, none
        for m in masks[:i]:
            front = ImageChops.lighter(front, m)
        for m in masks[i + 1:]:
            behind = ImageChops.lighter(behind, m)
        # The line around a part in front goes with that part.
        hidden = number(front.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.7)))
        own = number(masks[i]) if layer.area else 1 - number(ImageChops.subtract(behind, front))
        under = number(outline(image.size, layer.under)) if layer.under else 0 * hidden
        known = (own > 0.5) & (hidden < 0.02)
        # Beyond the figure nothing is there, and that is known too.
        known |= (source[..., 3] < 0.02) & (hidden < 0.02) & (under < 0.5)
        whole = heal(source, known.astype("float32"))
        # Along its own edge a part keeps the soft edge of the outline it was given.
        rim = (own > 0) & (hidden < 0.02) & (under < 0.02)
        whole = np.where(rim[..., None], source, whole)
        whole[..., 3] = np.maximum(whole[..., 3] * np.maximum(own, under), under)
        if not layer.area:
            whole[..., 3] *= specks(whole)
        out[layer.name] = Image.fromarray((whole * 255).round().clip(0, 255).astype("uint8"), "RGBA")
    return out


class Inker:
    """Inks layers and keeps them."""

    def __init__(self, work, program):
        self.work, self.program = work, program
        # Several runs may draw the same hero at once, so every run has a folder of its own for what it is just writing.
        self.own = work / f"run{os.getpid()}"
        self.own.mkdir(parents=True, exist_ok=True)
        atexit.register(shutil.rmtree, self.own, ignore_errors=True)
        self.stamp = hashlib.sha1(program.read_bytes()).hexdigest()[:10]

    def ink(self, image, name, options, detail=None):
        """The file with the inked picture, and its size."""
        words = [str(w) for key, value in sorted(options.items()) for w in (f"--{key}", value)]
        seen = image.tobytes() + (detail.tobytes() if detail else b"") + json.dumps(words).encode() + self.stamp.encode()
        out = self.work / f"{name}_{hashlib.sha1(seen).hexdigest()[:12]}.rgba"
        size = (int(image.width * K), int(image.height * K))
        if out.exists():
            os.utime(out)
        else:
            for old in self.work.glob(f"{name}_????????????.rgba"):
                # Another run may still be using it.
                if time.time() - old.stat().st_mtime > 900:
                    old.unlink(missing_ok=True)
            given, marks, fresh = (self.own / f"{name}.{end}" for end in ("in", "detail", "out"))
            given.write_bytes(image.tobytes())
            if detail:
                marks.write_bytes(detail.tobytes())
                words += ["--detail", str(marks)]
            subprocess.run([str(self.program), "ink", str(given), str(image.width), str(image.height), str(fresh), "--k", str(K), *words], check=True, stderr=subprocess.DEVNULL)
            fresh.replace(out)
            given.unlink()
            marks.unlink(missing_ok=True)
        return out, size

    def layers(self, hero, drawing):
        parts = cut(hero, drawing)
        out = {}
        for layer in drawing.layers:
            detail = outline(parts[layer.name].size, layer.detail) if layer.detail else None
            out[layer.name] = self.ink(parts[layer.name], f"{drawing.name}.{layer.name}", {**getattr(hero, "HAND", {}), **drawing.ink, **layer.ink}, detail)
        return out


# Moving -------------------------------------------------------------------------------------------------------------------------------------

def holds(pose, layer, put):
    """The handles that bend a layer: places along its bones, in the painting and in the frame."""
    d, out = pose.drawing, []
    for bone in layer.bones:
        ends = bone.split("-")
        a, b = ends[0], ends[-1]
        n = 1 if a == b else max(2, min(9, round(float(np.hypot(*np.subtract(d.joints[a], d.joints[b]))) / 22) + 1))
        for i in range(n):
            u = i / (n - 1) if n > 1 else 0
            p = [x + (y - x) * u for x, y in zip(d.joints[a], d.joints[b])]
            q = put([x + (y - x) * u for x, y in zip(pose.at[a], pose.at[b])])
            out.append((p[0], p[1], q[0], q[1]))
    return out


def light(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def draw_frames(hero, inker, frames, scale, names):
    """Draws frames, given as lists of things from back to front, and returns the pictures at both sizes."""
    tmp = inker.own
    lines = [f"size {W * FINE} {H * FINE}"]
    s = FINE / scale
    put = lambda p: (W / 2 * FINE + p[0] * s, (H - FOOT) * FINE + p[1] * s)  # noqa: E731
    seen, body = set(), []
    for name, frame in zip(names, frames):
        body.append(f"frame {tmp / name}")
        for thing in frame.things:
            if isinstance(thing, puppet.Smear):
                pts = " ".join(f"{x:.2f} {y:.2f} {w * s:.2f}" for x, y, w in ((*put(p[:2]), p[2]) for p in thing.pts))
                body.append("stroke {:.4f} {:.4f} {:.4f} {:.3f} ".format(*(light(c) for c in thing.color), thing.strong) + pts)
                continue
            pose = thing.copy().plant()
            d = pose.drawing
            if d.name not in seen:
                seen.add(d.name)
                for layer, (file, (w, h)) in inker.layers(hero, d).items():
                    lines.append(f"cel {d.name}.{layer} {file} {w} {h}")
            for layer in reversed(d.layers):
                solid = pose.solid.get(layer.name, 1.0)
                if layer.name in pose.hidden or (pose.only is not None and layer.name not in pose.only) or solid <= 0.0:
                    continue
                places = " ".join(f"{px * d.unit * s:.2f} {py * d.unit * s:.2f} {qx:.2f} {qy:.2f} 1" for px, py, qx, qy in holds(pose, layer, put))
                body.append(f"lay {d.name}.{layer.name} {d.unit * s / K:.6f} {solid:.3f} {places}")
    script = tmp / f"{names[0]}.txt"
    script.write_text("\n".join(lines + body) + "\n")
    subprocess.run([str(inker.program), "move", str(script)], check=True, stderr=subprocess.DEVNULL)
    script.unlink()
    out = []
    for name in names:
        pair = []
        for size in (1, 2):
            file = tmp / f"{name}_{size}.rgba"
            pair.append(Image.frombytes("RGBA", (W * size, H * size), file.read_bytes()))
            file.unlink()
        out.append(pair)
    return out


def single(hero, inker, name):
    """One of the seven single pictures, which stands exactly where the old one does."""
    source = Image.open(SPRITES / "src" / hero.SOURCE / f"{name}.png").convert("RGBA")
    old = Image.frombytes("RGBA", (W, H), (SPRITES / f"{hero.PREFIX}{name}.rgba").read_bytes())
    a, b = (im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox() for im in (source, old))
    unit = (b[3] - b[1]) / (a[3] - a[1])
    about = getattr(hero, "SINGLES", {}).get(name, {})
    detail = outline(source.size, about["detail"]) if "detail" in about else None
    if "picture" in about:
        # A cleaned copy in the hero's folder. Size and place are still those of the painting.
        size, source = source.size, Image.open(pathlib.Path(hero.__file__).parent / about["picture"]).convert("RGBA")
        assert source.size == size, f"{about['picture']} has to be {size[0]}x{size[1]}"
    if "clear" in about:
        # Grey clouds left over from the background of the painting. Whatever has a color or a dark line stays.
        a4 = np.asarray(source).copy()
        dull = (a4[..., :3].max(2).astype(int) - a4[..., :3].min(2) < 36) & (a4[..., :3].min(2) > 120)
        a4[dull & (np.asarray(outline(source.size, about["clear"])) > 0), 3] = 0
        source = Image.fromarray(a4, "RGBA")
    file, size = inker.ink(source, f"single.{name}", {**getattr(hero, "HAND", {}), **about.get("ink", {})}, detail)
    inked = Image.frombytes("RGBA", tuple(size), file.read_bytes())
    pair = []
    for z in (1, 2):
        canvas = Image.new("RGBA", (W * z, H * z), (0, 0, 0, 0))
        canvas.paste(smaller(inked, (round(source.width * unit * z), round(source.height * unit * z))), (round((b[0] - a[0] * unit) * z), round((b[1] - a[1] * unit) * z)))
        pair.append(canvas)
    return pair


# Looking ------------------------------------------------------------------------------------------------------------------------------------

def on(image, color=(122, 112, 102)):
    back = Image.new("RGBA", image.size, (*color, 255))
    back.alpha_composite(image)
    return back.convert("RGB")


def look(drawing, part, file):
    """The painting with a ruler, its joints and outlines."""
    image = on(Image.open(SPRITES / "src" / drawing.source).convert("RGBA"))
    x0, y0, w, h = part or (0, 0, *image.size)
    zoom = min(1500 / w, 1500 / h, 6)
    image = image.crop((x0, y0, x0 + w, y0 + h)).resize((round(w * zoom), round(h * zoom)), Image.LANCZOS)
    pen = ImageDraw.Draw(image)
    step = next(s for s in (10, 20, 50, 100) if s * zoom >= 45)
    for x in range((x0 // step + 1) * step, x0 + w, step):
        pen.line([((x - x0) * zoom, 0), ((x - x0) * zoom, image.height)], fill=(150, 140, 130))
        pen.text(((x - x0) * zoom + 2, 1), str(x), fill=(255, 255, 255))
    for y in range((y0 // step + 1) * step, y0 + h, step):
        pen.line([(0, (y - y0) * zoom), (image.width, (y - y0) * zoom)], fill=(150, 140, 130))
        pen.text((2, (y - y0) * zoom + 1), str(y), fill=(255, 255, 255))
    at = lambda p: ((p[0] - x0) * zoom, (p[1] - y0) * zoom)  # noqa: E731
    colors = [(255, 80, 80), (80, 220, 255), (255, 210, 60), (190, 120, 255), (90, 255, 130), (255, 140, 220)]
    for i, layer in enumerate(drawing.layers):
        for area in layer.area or []:
            pen.line([at(p) for p in [*area, area[0]]], fill=colors[i % 6], width=2)
            pen.text(at(area[0]), layer.name, fill=colors[i % 6])
    for bone in sorted({b for layer in drawing.layers for b in layer.bones if "-" in b}):
        a, b = bone.split("-")
        pen.line([at(drawing.joints[a]), at(drawing.joints[b])], fill=(255, 255, 255), width=1)
    for name, p in drawing.joints.items():
        x, y = at(p)
        pen.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255), outline=(0, 0, 0))
        pen.text((x + 6, y - 5), name, fill=(255, 255, 160), stroke_width=2, stroke_fill=(0, 0, 0))
    image.save(file)


def apart(hero, inker, drawing, file):
    """The inked layers of a drawing beside each other."""
    files = inker.layers(hero, drawing)
    images = [on(smaller(Image.frombytes("RGBA", tuple(size), pathlib.Path(f).read_bytes()), (size[0] // 3, size[1] // 3))) for f, size in files.values()]
    sheet = Image.new("RGB", (sum(i.width + 6 for i in images), images[0].height))
    x = 0
    for name, i in zip(files, images):
        ImageDraw.Draw(i).text((4, 4), name, fill=(255, 255, 160))
        sheet.paste(i, (x, 0))
        x += i.width + 6
    sheet.save(file)


def on_stage(image, scale, back):
    """A frame where the game shows it, in screen dots: two for every point of the 344x268 pane."""
    tall = 226 * 2 * scale
    part = smaller(image, (round(image.width * tall / image.height), round(tall)))
    x, y = round(98 * 2 - part.width / 2), round(252 * 2 - tall * (1 - FOOT / H))
    canvas = back.copy()
    canvas.alpha_composite(part, (max(x, 0), max(y, 0)), (max(-x, 0), max(-y, 0)))
    return canvas


def film(file, pictures, each, size):
    """Writes pictures as a film, each of them shown for `each` milliseconds."""
    with subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", f"{1000 / each}", "-i", "-",
                           "-vf", "fps=50", "-pix_fmt", "yuv420p", "-crf", "16", str(file)], stdin=subprocess.PIPE) as pipe:
        for p in pictures:
            pipe.stdin.write(p.convert("RGB").tobytes())


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("hero")
    ask.add_argument("clips", nargs="*")
    ask.add_argument("--out", type=pathlib.Path, default=BUILD / "heroes" / "out")
    ask.add_argument("--work", type=pathlib.Path, default=BUILD / "heroes" / "work")
    ask.add_argument("--program", type=pathlib.Path, default=BUILD / "heroes" / "heroes")
    ask.add_argument("--hall", type=pathlib.Path, default=ROOT / "resources" / "props" / "arena.webp")
    ask.add_argument("--frames")
    ask.add_argument("--look")
    ask.add_argument("--layers")
    ask.add_argument("--sheet", action="store_true")
    ask.add_argument("--film", action="store_true")
    o = ask.parse_args()
    if not o.program.exists():
        subprocess.run([str(HERE / "build.sh"), str(o.program.resolve())], check=True)
    hero = load(o.hero)
    work = o.work / o.hero
    inker = Inker(work, o.program)
    if o.look or o.layers:
        name, _, part = (o.look or o.layers).partition(":")
        file = work / f"{'look' if o.look else 'layers'}_{name}.png"
        if o.look:
            look(hero.DRAWINGS[name], [int(v) for v in part.split(",")] if part else None, file)
        else:
            apart(hero, inker, hero.DRAWINGS[name], file)
        print(file)
        return
    (o.out / "2x").mkdir(parents=True, exist_ok=True)
    for clip in o.clips or [*CLIPS, "poses"]:
        begun = time.time()
        if clip == "poses":
            names, scale, each = [f"{hero.PREFIX}{p}" for p in POSES], 1.0, 500
            pairs = [single(hero, inker, p) for p in POSES]
        else:
            count, scale, each = CLIPS[clip]
            frames = hero.CLIPS[clip]()
            if len(frames) != count:
                raise SystemExit(f"{o.hero} {clip} has {len(frames)} frames, not {count}")
            frames = [f if isinstance(f, puppet.Frame) else puppet.Frame(f) for f in frames]
            some = [int(v) for v in o.frames.split(",")] if o.frames else range(count)
            names = [f"{hero.PREFIX}{clip}_{i:02d}" for i in some]
            pairs = draw_frames(hero, inker, [frames[i] for i in some], scale, names)
        for name, (small, large) in zip(names, pairs):
            # Without loss: a lossy picture changes a little from frame to frame even where nothing moves, and that flickers.
            small.save(o.out / f"{name}.webp", lossless=True, quality=40, method=3)
            large.save(o.out / "2x" / f"{name}.webp", lossless=True, quality=40, method=3)
        print(f"{o.hero} {clip}: {len(names)} frames, {time.time() - begun:.1f} s", flush=True)
        olds = [Image.frombytes("RGBA", (W, H), (SPRITES / f"{n}.rgba").read_bytes()) for n in names]
        if o.sheet:
            cols, w, h = min(len(names), 10), W * 3 // 4, H * 3 // 4
            sheet = Image.new("RGB", (cols * w, -(-len(names) // cols) * 2 * h))
            for i, (old, (_, large)) in enumerate(zip(olds, pairs)):
                for j, im in enumerate((old, large)):
                    sheet.paste(on(smaller(im, (w, h)), (62, 52, 48)), (i % cols * w, (i // cols * 2 + j) * h))
            sheet.save(work / f"{clip}.jpg", quality=88)
            print(work / f"{clip}.jpg")
        if o.film:
            back = Image.open(o.hall).convert("RGBA").resize((688, 536), Image.LANCZOS)
            shown = []
            for old, (_, large) in zip(olds, pairs):
                two = Image.new("RGBA", (800, 536))
                for j, im in enumerate((old, large)):
                    two.paste(on_stage(im, scale, back).crop((0, 0, 400, 536)), (j * 400, 0))
                shown.append(two)
            film(work / f"{clip}.mp4", shown * max(1, round(4000 / each / len(names))), each, (800, 536))
            print(work / f"{clip}.mp4")


if __name__ == "__main__":
    main()
