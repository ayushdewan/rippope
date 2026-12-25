#!/usr/bin/env python3
"""Bakes the art in resources/sprites/src into the raw RGBA files the game loads.

Ca++erine's sprites (tier*.png) and Perry's sprites (perry/tier*.png) share one canvas with their
feet at the same spot, so poses and tiers swap without jumping. Creatures (foe_*.webp) are painted
on white: each is cut out, then scaled to fill a square canvas and stood on its bottom edge. Needs
Pillow. The canvas sizes it prints must match app/rippope/sprites.blood and app/rippope/foes.blood.
"""
import pathlib
import re

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "resources" / "sprites" / "src"
OUT = SRC.parent
HEIGHT = 320
FOOT = 4
FOE_SIZE = 288
# Enclosed white areas larger than this are gaps in the figure rather than highlights.
GAP_AREA = 30
HERO_BANKS = [
    (SRC, ""),
    (SRC / "perry", "perry_"),
    (SRC / "ruslan", "ruslan_"),
    (SRC / "kit", "kit_"),
]


def measure(image):
    """Bounding box of the visible pixels and the x center of the boots."""
    alpha = image.getchannel("A").point(lambda a: 255 if a > 24 else 0)
    left, top, right, bottom = alpha.getbbox()
    band = max(60, round((bottom - top) * 0.12))
    boots = alpha.crop((0, max(top, bottom - band), image.width, bottom)).getbbox()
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


def bake_heroes(banks):
    loaded = []
    for folder, prefix in banks:
        sources = sorted(folder.glob("tier*.png"))
        if not sources:
            continue
        images = {p.stem: Image.open(p).convert("RGBA") for p in sources}
        found = {name: measure(image) for name, image in images.items()}
        loaded.append((prefix, images, found))
    if not loaded:
        return
    half = max(max(cx - box[0], box[2] - cx) for _, _, found in loaded for box, cx in found.values())
    tall = max(box[3] - box[1] for _, _, found in loaded for box, _ in found.values())
    scale = (HEIGHT - 2 * FOOT) / tall
    width = int(2 * half * scale) + 2 * FOOT
    width += width % 2
    for prefix, images, found in loaded:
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


def check_sprite_width(width):
    if width is None:
        return
    sprites_blood = (ROOT / "app" / "rippope" / "sprites.blood").read_text()
    build_web = (ROOT / "tools" / "build_web.py").read_text()
    m_blood = re.search(r"pub const SPRITE_W: u64 = (\d+)", sprites_blood)
    m_web = re.search(r"SPRITE, FOE = \((\d+), (\d+)\)", build_web)
    blood_w = int(m_blood.group(1)) if m_blood else None
    web_w = int(m_web.group(1)) if m_web else None
    web_h = int(m_web.group(2)) if m_web else None
    if blood_w != width or web_w != width or web_h != HEIGHT:
        raise SystemExit(
            f"Baked hero canvas is {width} x {HEIGHT}, but app/rippope/sprites.blood has SPRITE_W={blood_w} "
            f"and tools/build_web.py has SPRITE=({web_w}, {web_h}). Update both so load_hero_art does not skip sprites."
        )


def main():
    banks = [(folder, prefix) for folder, prefix in HERO_BANKS if folder.is_dir()]
    width = bake_heroes(banks)
    check_sprite_width(width)
    bake_foes()


if __name__ == "__main__":
    main()
