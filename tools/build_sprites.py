#!/usr/bin/env python3
"""Bakes the art in resources/sprites/src into the raw RGBA files the game loads.

Tavi's sprites (tier*.png) share one canvas with her feet at the same spot, so poses and tiers swap
without jumping. Creatures (foe_*.webp) are painted on white: each is cut out, then scaled to fill a
square canvas and stood on its bottom edge. Needs Pillow. The canvas sizes it prints must match
app/rippope/sprites.blood and app/rippope/foes.blood.
"""
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "resources" / "sprites" / "src"
OUT = SRC.parent
HEIGHT = 320
FOOT = 4
FOE_SIZE = 288
# Enclosed white areas larger than this are gaps in the figure rather than highlights.
GAP_AREA = 30


def measure(image):
    """Bounding box of the visible pixels and the x center of the boots."""
    alpha = image.getchannel("A").point(lambda a: 255 if a > 24 else 0)
    left, top, right, bottom = alpha.getbbox()
    boots = alpha.crop((0, bottom - 60, image.width, bottom)).getbbox()
    return (left, top, right, bottom), (boots[0] + boots[2]) / 2


def cut_out(image):
    """Removes a white backdrop, including gaps such as the space inside a coil."""
    rgb = image.convert("RGB")
    r, g, b = rgb.split()
    low = ImageChops.darker(ImageChops.darker(r, g), b)
    mask = low.point(lambda v: 255 if v >= 238 else 0)
    # A white margin joins every stretch of backdrop that touches the edge.
    framed = Image.new("L", (mask.width + 2, mask.height + 2), 255)
    framed.paste(mask, (1, 1))
    ImageDraw.floodfill(framed, (0, 0), 128)
    pixels = framed.load()
    for y in range(framed.height):
        for x in range(framed.width):
            if pixels[x, y] == 255:
                before = framed.histogram()[64]
                ImageDraw.floodfill(framed, (x, y), 64)
                gap = framed.histogram()[64] - before >= GAP_AREA
                ImageDraw.floodfill(framed, (x, y), 128 if gap else 32)
    back = framed.crop((1, 1, mask.width + 1, mask.height + 1)).point(lambda v: 255 if v == 128 else 0)
    edge = ImageChops.subtract(back.filter(ImageFilter.MaxFilter(5)), back)
    out = rgb.convert("RGBA")
    src, bg, rim = out.load(), back.load(), edge.load()
    for y in range(out.height):
        for x in range(out.width):
            if bg[x, y]:
                src[x, y] = (0, 0, 0, 0)
            elif rim[x, y]:
                # Outlines are near black, so whatever white is left here came from the backdrop.
                color = src[x, y][:3]
                a = 1 - min(color) / 255
                if a <= 0.02:
                    src[x, y] = (0, 0, 0, 0)
                else:
                    src[x, y] = tuple(max(0, round((c - 255 * (1 - a)) / a)) for c in color) + (round(a * 255),)
    # Specks in the backdrop would otherwise count as part of the figure.
    solid = out.getchannel("A").filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(17))
    out.putalpha(ImageChops.darker(out.getchannel("A"), solid))
    return out


def bake_foes():
    sources = sorted(SRC.glob("foe_*.webp"))
    for path in sources:
        image = cut_out(Image.open(path))
        part = image.crop(image.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox())
        scale = (FOE_SIZE - 2 * FOOT) / max(part.size)
        part = part.resize((round(part.width * scale), round(part.height * scale)), Image.LANCZOS)
        canvas = Image.new("RGBA", (FOE_SIZE, FOE_SIZE), (0, 0, 0, 0))
        canvas.paste(part, ((FOE_SIZE - part.width) // 2, FOE_SIZE - FOOT - part.height))
        (OUT / f"{path.stem}.rgba").write_bytes(canvas.tobytes())
    print(f"{len(sources)} creatures, canvas {FOE_SIZE} x {FOE_SIZE}")


def bake_hero(folder, prefix="", fixed_width=None):
    sources = sorted(folder.glob("tier*.png"))
    if not sources:
        return fixed_width
    images = {p.stem: Image.open(p).convert("RGBA") for p in sources}
    found = {name: measure(image) for name, image in images.items()}
    half = max(max(cx - box[0], box[2] - cx) for box, cx in found.values())
    tall = max(box[3] - box[1] for box, _ in found.values())
    scale = (HEIGHT - 2 * FOOT) / tall
    width = fixed_width or (int(2 * half * scale) + 2 * FOOT)
    if fixed_width is None:
        width += width % 2
    elif 2 * half * scale + 2 * FOOT > width:
        scale = min(scale, (width - 2 * FOOT) / (2 * half))
    for name, image in images.items():
        box, cx = found[name]
        part = image.crop(box)
        size = (round(part.width * scale), round(part.height * scale))
        part = part.resize(size, Image.LANCZOS)
        canvas = Image.new("RGBA", (width, HEIGHT), (0, 0, 0, 0))
        x = round(width / 2 - (cx - box[0]) * scale)
        canvas.paste(part, (x, HEIGHT - FOOT - part.height))
        (OUT / f"{prefix}{name}.rgba").write_bytes(canvas.tobytes())
    print(f"{len(images)} {prefix or 'hero '}sprites, canvas {width} x {HEIGHT}")
    return width


def main():
    width = bake_hero(SRC)
    if (SRC / "perry").is_dir():
        bake_hero(SRC / "perry", prefix="perry_", fixed_width=width)
    bake_foes()


if __name__ == "__main__":
    main()
