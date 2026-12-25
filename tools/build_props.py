#!/usr/bin/env python3
"""Bakes the scenery in resources/props/src into the files the game loads.

The rooms and the bridge were painted over blockouts drawn on the map's own isometric grid, at
SRC_SCALE pixels per point, so they line up with it. Run with --blockouts DIR to write those
blockouts again for new art. Needs Pillow and numpy. Sizes and anchors here must match
app/rippope/props.blood.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "resources" / "props" / "src"
OUT = SRC.parent

SRC_SCALE = 8
# Texels per point in the baked files, enough for a Retina window somewhat larger than the default.
SCALE = 2.5
HALF_W, HALF_H = 36, 18

ROOM_HALF, LANDING_HALF = 1.42, 1.05
DOOR = 0.52
WALL_H = 40
# Where the grid origin sits in the painted rooms and the bridge, in pixels.
ROOM_ORIGIN = (1024, 1044)
BRIDGE_ORIGIN = (448, 392)
# Baked canvases in points, and the grid origin's place in them.
ROOM_SIDE, ROOM_ANCHOR = 240, (120, 125)
SLAB_SIDE, SLAB_ANCHOR = 68, (26, 24)
# The bridge is painted as eight slabs, each half a grid unit long.
SLABS, SLAB_LEN, BRIDGE_HALF = 8, 0.5, 0.42

FLAME_FRAMES = 16
FLAME_W, FLAME_H = 36, 48


def load(name):
    return Image.open(SRC / f"{name}.webp").convert("RGBA")


def save(image, name):
    image.save(OUT / f"{name}.webp", quality=92, method=6, exact=True)


def to_float(image):
    return np.asarray(image.convert("RGBA"), dtype=np.float32) / 255


def to_image(pixels):
    return Image.fromarray((np.clip(pixels, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def shrink(image, size):
    """Resizes with premultiplied alpha, so hidden pixels never bleed into the edges."""
    p = to_float(image)
    p[..., :3] *= p[..., 3:]
    channels = [Image.fromarray(p[..., i]).resize(size, Image.LANCZOS) for i in range(4)]
    p = np.clip(np.stack([np.asarray(c) for c in channels], axis=-1), 0, 1)
    a = p[..., 3:]
    p[..., :3] = np.where(a > 0.004, p[..., :3] / np.maximum(a, 0.004), 0)
    p[..., 3] = np.where(a[..., 0] < 0.02, 0, a[..., 0])
    return to_image(p)


def unlit(image, light=0.62):
    """The same stone with its fires out: firelight drained to a cold blue-grey."""
    p = to_float(image)
    grey = p[..., :3] @ np.array([0.30, 0.52, 0.18], dtype=np.float32)
    cold = grey[..., None] * np.array([0.86, 0.90, 1.18], dtype=np.float32)
    # Bright patches were lit by the fire, so flatten them too.
    cold = cold / (1 + 0.55 * cold)
    p[..., :3] = (cold * 0.86 + p[..., :3] * 0.14) * light * 1.25
    return to_image(p)


def dim(image):
    """Settles the stone back so figures and fires stay the brightest things in the room."""
    p = to_float(image)
    p[..., :3] = p[..., :3] ** 1.12 * np.array([0.88, 0.86, 0.89], dtype=np.float32)
    return to_image(p)


def sink(image, half):
    """Lets the foundation dissolve into the mist below the floor's front edges."""
    p = to_float(image)
    y, x = np.mgrid[0:p.shape[0], 0:p.shape[1]] / SCALE
    depth = (y - ROOM_ANCHOR[1]) - (half * 2 * HALF_H - np.abs(x - ROOM_ANCHOR[0]) * HALF_H / HALF_W)
    fade = np.clip((depth - 12) / 44, 0, 1)
    p[..., :3] *= (1 - 0.55 * fade)[..., None]
    p[..., 3] *= (1 - fade) ** 1.3
    return to_image(p)


def bake_room(image, half):
    left = ROOM_ORIGIN[0] - ROOM_ANCHOR[0] * SRC_SCALE
    top = ROOM_ORIGIN[1] - ROOM_ANCHOR[1] * SRC_SCALE
    side = ROOM_SIDE * SRC_SCALE
    part = image.crop((left, top, left + side, top + side))
    return sink(shrink(part, (round(ROOM_SIDE * SCALE),) * 2), half)


def wall_mask(size, left):
    """Mask of one back wall, reaching just far enough over the floor to cover a doorway's post feet."""
    y, x = np.mgrid[0 : size[1], 0 : size[0]].astype(np.float32)
    x, y = (x - ROOM_ORIGIN[0]) / SRC_SCALE, (y - ROOM_ORIGIN[1]) / SRC_SCALE
    below = y - (np.abs(x) * HALF_H / HALF_W - ROOM_HALF * 2 * HALF_H)
    keep = np.clip((8 - below) / 2.5, 0, 1) * ((x < 0) if left else (x >= 0))
    # The plinths belong to the shared floor.
    keep *= (np.abs(x) < (ROOM_HALF * 2 - 0.42) * HALF_W) | (y < -34)
    return Image.fromarray((keep * 255).astype(np.uint8))


def bake_rooms():
    plain, doors = load("room"), load("room_doors")
    # Every room shares one floor; solid walls replace the doorways one side at a time.
    solid_left, solid_right = wall_mask(plain.size, left=True), wall_mask(plain.size, left=False)
    rooms = {"room": (solid_left, solid_right), "room_both": (), "room_left": (solid_right,), "room_right": (solid_left,)}
    for name, masks in rooms.items():
        image = doors.copy()
        for mask in masks:
            image = Image.composite(plain, image, mask)
        baked = dim(bake_room(image, ROOM_HALF))
        save(baked, name)
        save(unlit(baked), f"{name}_dark")
    save(dim(bake_room(load("landing"), LANDING_HALF)), "landing")
    save(dim(bake_room(load("landing_stairs"), LANDING_HALF)), "stairs")
    save(dim(bake_room(load("landing_stairs_up"), LANDING_HALF)), "stairs_up")
    save(unlit(bake_room(load("landing_sealed"), LANDING_HALF), 0.68), "stairs_dark")


def bridge_mask(size, a, b, curb):
    """Mask of the bridge between grid lines `a` and `b`, cut straight across it."""

    def at(x, y, z):
        return (BRIDGE_ORIGIN[0] + (x - y) * HALF_W * SRC_SCALE, BRIDGE_ORIGIN[1] + ((x + y) * HALF_H - z) * SRC_SCALE)

    w = BRIDGE_HALF
    back = [(-w - 0.14, 14), (-w - 0.14, 6), (-w + 0.04, 6), (-w + 0.04, 0)] if curb else [(-w + 0.06, 0)]
    line = back + [(w, 0), (w, -34)]
    mask = Image.new("L", size, 0)
    outline = [at(a, y, z) for y, z in line] + [at(b, y, z) for y, z in reversed(line)]
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    return mask


def bake_bridge():
    source = load("bridge")
    length = SLABS * SLAB_LEN
    # Four plain slabs to vary the walk, the end piece with its open face, and a corner.
    pieces = {f"slab{i}": (1 + i, True) for i in range(4)}
    pieces["slab_end"] = (SLABS - 1, True)
    pieces["corner"] = (None, False)
    for name, (index, curb) in pieces.items():
        if index is None:
            a, b = length - BRIDGE_HALF * 2, length + 1.2
            origin = length - BRIDGE_HALF
        else:
            origin = index * SLAB_LEN
            # Tucked a little under the slab before it, so no seam opens between them.
            a, b = origin - 0.06, length + 1.2 if index == SLABS - 1 else origin + SLAB_LEN
        cut = Image.new("RGBA", source.size, (0, 0, 0, 0))
        cut.paste(source, (0, 0), bridge_mask(source.size, a, b, curb))
        left = round(BRIDGE_ORIGIN[0] + (origin * HALF_W - SLAB_ANCHOR[0]) * SRC_SCALE)
        top = round(BRIDGE_ORIGIN[1] + (origin * HALF_H - SLAB_ANCHOR[1]) * SRC_SCALE)
        side = SLAB_SIDE * SRC_SCALE
        baked = shrink(cut.crop((left, top, left + side, top + side)), (round(SLAB_SIDE * SCALE),) * 2)
        flipped = baked.transpose(Image.FLIP_LEFT_RIGHT)
        for suffix, image in {"_x": dim(baked), "_y": dim(flipped)}.items():
            save(image, name + suffix)
            save(unlit(image, 0.62), name + suffix + "_dark")


def visible(image):
    return image.crop(image.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox())


def bake_prop(name, out, width, ground=None):
    """Scales a prop to `width` points and stands it on its own soft shadow.

    `ground` is the depth of its footprint as a share of its width, or None to leave it floating.
    """
    part = visible(load(name))
    w = round(width * SCALE)
    h = round(part.height * w / part.width)
    part = shrink(part, (w, h))
    pad = round(6 * SCALE)
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if ground is not None:
        deep = w * ground
        shade = Image.new("L", canvas.size, 0)
        cx, base = canvas.width / 2, pad + h
        spread = pad * 0.55
        ImageDraw.Draw(shade).polygon(
            [(cx, base - deep - spread), (cx + w / 2 + spread, base - deep / 2), (cx, base + spread * 0.8), (cx - w / 2 - spread, base - deep / 2)], fill=205
        )
        shade = shade.filter(ImageFilter.GaussianBlur(pad * 0.32))
        canvas = Image.merge("RGBA", [Image.new("L", canvas.size, v) for v in (12, 7, 18)] + [shade])
    canvas.alpha_composite(part, (pad, pad))
    save(canvas, out)
    print(f"{out}: {canvas.width / SCALE:.1f} x {canvas.height / SCALE:.1f} pt, {pad / SCALE:.1f} pt margin")
    return canvas


def bake_flame():
    """Bends the painted flame through a seamless loop: licks travel upward and the tip whips."""
    part = visible(load("flame"))
    body_h = 40
    body_w = body_h * part.width / part.height
    p = to_float(part)
    p[..., :3] *= p[..., 3:]
    fw, fh = round(FLAME_W * SCALE), round(FLAME_H * SCALE)
    # Two samples per texel each way keep the bent edges smooth.
    y, x = np.mgrid[0 : fh * 2, 0 : fw * 2] / (SCALE * 2)
    for frame in range(FLAME_FRAMES):
        t = 2 * np.pi * frame / FLAME_FRAMES
        rise = (FLAME_H - 2 - y) / (body_h * (1 + 0.055 * np.sin(t) + 0.035 * np.sin(2 * t + 1)))
        up = np.clip(rise, 0, 1.2)
        bend = 2.7 * up**1.4 * np.sin(5.2 * up - t) + 1.1 * up**1.2 * np.sin(9.5 * up - 2 * t + 0.8)
        pinch = 1 + 0.07 * up * np.sin(7 * up - 2 * t)
        u = ((x - FLAME_W / 2 - bend) / (body_w * pinch) + 0.5) * part.width
        v = (1 - rise) * part.height
        inside = (u >= 0) & (u < part.width - 1) & (v >= 0) & (v < part.height - 1)
        ui, vi = np.where(inside, u, 0).astype(int), np.where(inside, v, 0).astype(int)
        out = p[vi, ui] * inside[..., None]
        out = out.reshape(fh, 2, fw, 2, 4).mean(axis=(1, 3))
        a = out[..., 3:]
        out[..., :3] = np.where(a > 0.004, out[..., :3] / np.maximum(a, 0.004), 0)
        # The heart of the fire breathes a little brighter and dimmer.
        out[..., :3] *= 1.04 + 0.05 * np.sin(t * 2)
        save(to_image(out), f"flame{frame:02d}")


def bake_backdrops():
    arena = Image.open(SRC / "arena.webp").convert("RGB")
    # The stage is 344 x 268 points: lightly trim the sides (keeping both pillars and torches),
    # scale 1:1 to 860 x 541, and extend the dark stone vault ceiling upward by 129 px.
    crop_x = 135
    cropped = arena.crop((crop_x, 0, arena.width - crop_x, arena.height))
    w_px = round(344 * SCALE)
    h_px = round(268 * SCALE)
    nat_h_px = round(w_px * cropped.height / cropped.width)
    top_pad = h_px - nat_h_px
    body = np.asarray(cropped.resize((w_px, nat_h_px), Image.LANCZOS), dtype=np.float32) / 255
    canvas = np.zeros((h_px, w_px, 3), dtype=np.float32)
    canvas[top_pad:, :, :] = body
    if top_pad > 0:
        vault = body[top_pad - 1 :: -1, :, :]
        ramp = np.linspace(0.20, 1.0, top_pad, dtype=np.float32)[:, None, None]
        canvas[:top_pad, :, :] = vault * ramp
    p = canvas
    y, x = np.mgrid[0 : p.shape[0], 0 : p.shape[1]]
    x, y = x / p.shape[1], y / p.shape[0]
    # Hold the wall back behind the duelists, most of all toward the vault.
    keep = 0.66 + 0.16 * np.clip((y - 0.72) / 0.16, 0, 1) - 0.20 * np.clip(1 - y / 0.35, 0, 1)
    p *= keep[..., None]
    Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8)).save(OUT / "arena.webp", quality=92, method=6)

    abyss = Image.open(SRC / "abyss.webp").convert("RGB").resize((1600, 905), Image.LANCZOS)
    p = np.asarray(abyss, dtype=np.float32) / 255 * 0.50
    Image.fromarray((p * 255).astype(np.uint8)).save(OUT / "abyss.webp", quality=90, method=6)


# Blockouts


class Blockout:
    """Flat-shaded boxes on the isometric grid, drawn back to front."""

    def __init__(self, size, origin):
        self.size, self.origin = size, origin
        self.image = Image.new("RGB", (size[0] * 2, size[1] * 2), (255, 255, 255))
        self.draw = ImageDraw.Draw(self.image)

    def face(self, points, ink):
        flat = [
            ((self.origin[0] + (x - y) * HALF_W * SRC_SCALE) * 2, (self.origin[1] + ((x + y) * HALF_H - z) * SRC_SCALE) * 2)
            for x, y, z in points
        ]
        self.draw.polygon(flat, fill=ink)
        self.draw.line(flat + [flat[0]], fill=(28, 22, 36), width=14, joint="curve")

    def box(self, x0, y0, x1, y1, z0, z1, ink):
        shades = [tuple(int(c * k) for c in ink) for k in (0.8, 0.6, 1.12)]
        self.face([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], shades[0])
        self.face([(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)], shades[1])
        self.face([(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)], shades[2])

    def save(self, path):
        self.image.resize(self.size, Image.LANCZOS).save(path)


STONE, CAP, FLOOR = (112, 124, 140), (150, 158, 168), (92, 106, 122)
FRONT, SIDE, LIP_FRONT, LIP_SIDE = (70, 78, 92), (52, 58, 72), (118, 126, 138), (88, 94, 108)


def post(b, x, y, height):
    b.box(x - 0.25, y - 0.25, x + 0.25, y + 0.25, 0, 9, STONE)
    b.box(x - 0.18, y - 0.18, x + 0.18, y + 0.18, 9, height, STONE)
    b.box(x - 0.25, y - 0.25, x + 0.25, y + 0.25, height, height + 8, CAP)


def wall(b, along_y, edge, start, end):
    count = max(1, round((end - start) / 0.62))
    for i in range(count):
        t0 = start + (end - start) * i / count
        t1 = start + (end - start) * (i + 1) / count
        for z0, z1, grow, ink in [(WALL_H * r / 3, WALL_H * (r + 1) / 3, 0, STONE) for r in range(3)] + [(WALL_H, WALL_H + 8, 0.06, CAP)]:
            across = (edge - 0.34 - grow, edge + grow)
            if along_y:
                b.box(across[0], t0, across[1], t1, z0, z1, ink)
            else:
                b.box(t0, across[0], t1, across[1], z0, z1, ink)


def room_blockout(r, door_left, door_right):
    b = Blockout((2048, 2048), ROOM_ORIGIN)
    for i in range(5):
        t0, t1 = -r + 2 * r * i / 5, -r + 2 * r * (i + 1) / 5
        for z0, z1, front, side in [(-9 - 16.3 * k, -9 - 16.3 * (k + 1), FRONT, SIDE) for k in range(3)] + [(0, -9, LIP_FRONT, LIP_SIDE)]:
            b.face([(t0, r, z0), (t1, r, z0), (t1, r, z1), (t0, r, z1)], front)
            b.face([(r, t1, z0), (r, t0, z0), (r, t0, z1), (r, t1, z1)], side)
    n = 4 if r > 1.3 else 3
    for i in range(n):
        for j in range(n):
            x0, x1 = -r + 2 * r * i / n, -r + 2 * r * (i + 1) / n
            y0, y1 = -r + 2 * r * j / n, -r + 2 * r * (j + 1) / n
            b.face([(x0, y1, 0), (x0, y0, 0), (x1, y0, 0), (x1, y1, 0)], FLOOR)
    e = -r
    post(b, e - 0.12, e - 0.12, WALL_H + 12)
    for along_y, door in ((False, door_right), (True, door_left)):
        if not door:
            wall(b, along_y, e, e + 0.14, r)
            continue
        wall(b, along_y, e, e + 0.14, -DOOR - 0.17)
        for side in (-DOOR, DOOR):
            post(b, *((e - 0.12, side) if along_y else (side, e - 0.12)), WALL_H + 8)
        wall(b, along_y, e, DOOR + 0.18, r)
    # Plinths for the braziers.
    b.box(r - 0.36, e + 0.02, r - 0.02, e + 0.36, 0, 22, STONE)
    b.box(e + 0.02, r - 0.36, e + 0.36, r - 0.02, 0, 22, STONE)
    return b


def bridge_blockout():
    b = Blockout((2048, 1360), BRIDGE_ORIGIN)
    w, length = BRIDGE_HALF, SLABS * SLAB_LEN
    steps = [(i * SLAB_LEN, (i + 1) * SLAB_LEN) for i in range(SLABS)]
    for x0, x1 in steps:
        b.face([(x0, w, -6), (x1, w, -6), (x1, w, -24), (x0, w, -24)], FRONT)
        b.face([(x0, w, 0), (x1, w, 0), (x1, w, -6), (x0, w, -6)], LIP_FRONT)
    b.face([(length, w, 0), (length, -w, 0), (length, -w, -24), (length, w, -24)], SIDE)
    for x0, x1 in steps:
        b.box(x0, -w - 0.1, x1, -w + 0.04, 0, 6, CAP)
        b.face([(x0, w, 0), (x0, -w + 0.04, 0), (x1, -w + 0.04, 0), (x1, w, 0)], FLOOR)
    return b


def write_blockouts(folder):
    folder.mkdir(parents=True, exist_ok=True)
    room_blockout(ROOM_HALF, False, False).save(folder / "room.png")
    room_blockout(ROOM_HALF, True, True).save(folder / "room_doors.png")
    room_blockout(LANDING_HALF, False, True).save(folder / "landing.png")
    bridge_blockout().save(folder / "bridge.png")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--blockouts":
        write_blockouts(pathlib.Path(sys.argv[2]))
        return
    bake_rooms()
    bake_bridge()
    bake_prop("chest", "chest", 58, 0.56)
    bake_prop("chest_grand", "chest_grand", 74, 0.56)
    save(unlit(bake_prop("brazier", "brazier", 25), 0.62), "brazier_dark")
    bake_prop("lock", "lock", 40, 0.30)
    bake_flame()
    bake_backdrops()


if __name__ == "__main__":
    main()
