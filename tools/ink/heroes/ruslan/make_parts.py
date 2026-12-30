#!/usr/bin/env python3
"""Paints the pictures in parts/ that hero.py puts together. Run it again after a change in the parts_*.py files, dividers.py or the poses of the staff.

    uv run --with pillow --with numpy --with scipy --with scikit-image tools/ink/heroes/ruslan/make_parts.py [--all]

Dividers that are painted already are kept, unless --all is given. Those that no clip shows any more are deleted.
"""
import concurrent.futures
import pathlib
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
PARTS = HERE / "parts"
sys.path[:0] = [str(HERE), str(HERE.parent)]
import dividers  # noqa: E402
import paint  # noqa: E402


def drawn(image, strokes):
    """Draws on a picture, four times as fine as its dots."""
    big = image.resize((image.width * 4, image.height * 4), Image.BICUBIC)
    pen = ImageDraw.Draw(big)
    for color, wide, places in strokes:
        pts = [(x * 4, y * 4) for x, y in places]
        pen.polygon(pts, fill=color) if not wide else pen.line(pts, fill=color, width=round(wide * 4), joint="curve")
    out = np.asarray(big.resize(image.size, Image.BOX)).copy()
    out[..., 3] = np.asarray(image)[..., 3]
    return Image.fromarray(out, "RGBA")


def faces():
    """His face with the eye shut, and with as much of a smile as he allows himself."""
    head = Image.open(PARTS / "idle" / "head.png")
    skin, dark, fold = "#e9b48c", "#1c1110", "#b8714e"
    drawn(head, [(skin, 0, [(338.5, 137.2), (353.5, 137.6), (355, 143.6), (339.5, 144)]), (dark, 1.5, [(338, 140.6), (342, 142.6), (347, 143.4), (352.5, 142.4)]),
                 (fold, 0.8, [(340, 138.6), (346, 139.4), (352, 138.8)])]).save(PARTS / "idle" / "head_blink.png")
    drawn(head, [(dark, 1.3, [(343, 166.6), (340, 165.6), (337.4, 163.2), (336.4, 161)]), (fold, 0.9, [(334, 157), (333.2, 161), (334.4, 165)])]).save(PARTS / "idle" / "head_smile.png")


def whisker():
    """The edge of the collar behind his face when he is hurt was cut out with the head: a thin line beside the nose."""
    file = PARTS / "hurt" / "head.png"
    px = np.asarray(Image.open(file)).copy()
    px[187:200, 239:266, 3] = 0
    px[180:200, 249:266, 3] = 0
    Image.fromarray(px, "RGBA").save(file)


def shaft():
    """The staff below the dividers."""
    px = np.asarray(Image.open(PARTS / "idle" / "staff.png")).copy()
    y, x = np.mgrid[:px.shape[0], :px.shape[1]]
    up = (x - dividers.HUB[0]) * dividers.UP[0] + (y - dividers.HUB[1]) * dividers.UP[1]
    off = (x - dividers.HUB[0]) * dividers.SIDE[0] + (y - dividers.HUB[1]) * dividers.SIDE[1]
    # Not the points of the dividers in the painting, which end beside the shaft.
    px[..., 3] = (px[..., 3] * np.clip(-24 - up, 0, 1) * ((np.abs(off) < 26) | (up < -70))).astype("uint8")
    Image.fromarray(px, "RGBA").save(PARTS / "staff" / "shaft.png")


def unclouded():
    """The painting of him casting without the pale cloud around the dividers. The staff is solid and the cloud never is; orbits and sparks are orange."""
    px = np.asarray(Image.open(paint.SOURCE / "tier1_cast.png").convert("RGBA")).astype("float32")
    y, x = np.mgrid[:px.shape[0], :px.shape[1]]
    here = (x > 425) & (y < 335) & ~((x < 545) & (y > 256)) & ~((x < 480) & (y > 225))
    high, low, solid = px[..., :3].max(2), px[..., :3].min(2), px[..., 3]
    staff = ndimage.binary_opening((solid > 236) & ~((low > 150) & (high - low < 95)), np.ones((2, 2)))
    parts, count = ndimage.label(staff & here, np.ones((3, 3)))
    size = ndimage.sum_labels(np.ones_like(solid), parts, np.arange(count + 1))
    staff = ndimage.gaussian_filter(((size[parts] > 300) & (parts > 0)).astype("float32"), 0.6)
    fire = np.clip((high - low - 85) / 70, 0, 1) * (high > 200)
    # The middles of orbits, sparks and core are as white as the cloud.
    fire = np.maximum(ndimage.grey_closing(fire, (6, 6)), ((x - 588) ** 2 + (y - 164) ** 2 < 20 ** 2) * 1.0)
    out = px.copy()
    out[..., 3] = np.where(here, solid * np.maximum(staff, fire), solid)
    (PARTS / "single").mkdir(exist_ok=True)
    Image.fromarray(out.clip(0, 255).astype("uint8"), "RGBA").save(PARTS / "single" / "tier1_cast.png")


def one(name):
    t, o, f, p = (int(v) for v in re.fullmatch(r"head_t(\d+)_o(\d+)_f(\d+)_p(\d+)", name).groups())
    dividers.paint(turned=t, opened=o, fire=f / 10, phase=p / 20).save(PARTS / "staff" / f"{name}.png")


def main():
    for which in ("idle", "cast", "hurt", "victory"):
        paint.save(which, PARTS)
    (PARTS / "staff").mkdir(exist_ok=True)
    faces()
    whisker()
    shaft()
    unclouded()
    hero = paint.module("hero")
    needed = set()
    for clip in hero.CLIPS.values():
        for frame in clip():
            for pose in frame.things:
                for layer in getattr(getattr(pose, "drawing", None), "layers", []):
                    if layer.name.startswith("head_t"):
                        needed.add(layer.name)
    there = {f.stem for f in (PARTS / "staff").glob("head_*.png")}
    for name in there - needed:
        (PARTS / "staff" / f"{name}.png").unlink()
    todo = sorted(needed if "--all" in sys.argv else needed - there)
    with concurrent.futures.ProcessPoolExecutor(2) as pool:
        list(pool.map(one, todo))
    print(f"{len(needed)} dividers, {len(todo)} painted")


if __name__ == "__main__":
    main()
