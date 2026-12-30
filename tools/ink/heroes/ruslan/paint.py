"""Paints what each part of a picture hides, so that the parts can move apart without leaving holes, and keeps every part as a picture."""
import importlib.util
import pathlib

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE.parents[3] / "resources" / "sprites" / "src" / "ruslan"
LINE = np.array([0.055, 0.035, 0.035], np.float32)


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def spread(rgb, known):
    """Colors what is not known from what is around it, near things first."""
    out = np.zeros_like(rgb)
    left = np.ones(known.shape, np.float32)
    k = known.astype(np.float32)
    for s in (2, 4, 8, 16, 32, 64):
        w = nd.gaussian_filter(k, s)
        c = np.dstack([nd.gaussian_filter(rgb[..., i] * k, s) for i in range(3)]) / np.maximum(w, 1e-6)[..., None]
        part = left * np.clip(w / 0.12, 0, 1)
        out += c * part[..., None]
        left -= part
        if s == 64:
            out += c * left[..., None]
    return out


def area(shapes, size):
    im = Image.new("L", (size[1], size[0]), 0)
    pen = ImageDraw.Draw(im)
    for s in shapes:
        pen.polygon(s, fill=255, outline=255)
    return np.asarray(im) > 0


def touch(px, strokes, free):
    """Lines and patches drawn by hand where nothing was to be seen: (color, width, places), width 0 for a filled patch."""
    if not strokes:
        return px
    h, w = free.shape
    im = Image.fromarray((np.clip(px[..., :3], 0, 1) * 255).astype("uint8")).resize((w * 3, h * 3), Image.BICUBIC)
    pen = ImageDraw.Draw(im)
    for color, wide, places in strokes:
        pts = [((x + 0.5) * 3, (y + 0.5) * 3) for x, y in places]
        pen.polygon(pts, fill=color) if not wide else pen.line(pts, fill=color, width=round(wide * 3), joint="curve")
    new = np.asarray(im.resize((w, h), Image.BOX)).astype(np.float32) / 255
    k = nd.gaussian_filter(free.astype(np.float32), 0.6)[..., None]
    return np.dstack([px[..., :3] * (1 - k) + new * k, px[..., 3]])


def parts(which):
    cut, p = module("cut"), module(f"parts_{which}")
    px = cut.load(SOURCE / f"tier1_{which}.png")
    seen, whole, _ = cut.cut(px, p.PARTS)
    names = list(p.PARTS)
    size = px.shape[:2]
    front = np.zeros(size, bool)
    out = {}
    for name in reversed(names):
        own = seen[name]
        more = area(p.MORE.get(name, []), size) & front & ~own
        if more.any():
            more |= nd.binary_closing(own | more, iterations=4) & front & ~own
        # No scraps.
        marks, n = nd.label(own | more, np.ones((3, 3)))
        big = np.bincount(marks.ravel(), minlength=n + 1)
        mine = np.bincount(marks.ravel(), weights=own.ravel(), minlength=n + 1)
        keep = ((big >= 60) & (mine >= 25))[marks] & (marks > 0)
        own, more = own & keep, more & keep
        # Beside a part in front, its line and shadow still stain this one: painted over where the part goes on.
        stained = own & nd.binary_dilation(front, iterations=2) & nd.binary_dilation(more, iterations=3)
        inner = nd.distance_transform_edt(own & ~nd.binary_dilation(front, iterations=2))
        known = inner > 4
        if name.split("_")[0] in ("coat", "sleeve", "leg"):
            # The light along the rim of dark cloth is not its color.
            known &= px[..., 0] < 0.42
        if known.sum() < 300:
            known = inner > 1.5
        new = more | stained
        rgb = px[..., :3].copy()
        if new.any():
            box = tuple(slice(max(s.start - 40, 0), s.stop + 40) for s in nd.find_objects((new | own).astype(int))[0])
            fill = np.zeros_like(rgb)
            fill[box] = spread(rgb[box], known[box])
            soft = nd.gaussian_filter(new.astype(np.float32), 0.8)[..., None]
            rgb = np.where(new[..., None], fill, rgb * (1 - soft) + fill * soft)
            # The line around what is new.
            edge = nd.distance_transform_edt(own | more)
            line = np.clip(3.4 - edge, 0, 1) * nd.binary_dilation(more, iterations=2)
            rgb = rgb * (1 - line[..., None]) + LINE * line[..., None]
        full = nd.gaussian_filter((own | more).astype(np.float32), 0.55)
        a = np.where(own | more, np.where(more, 1.0, px[..., 3]) * np.clip(full * 1.6, 0, 1), 0.0)
        out[name] = touch(np.dstack([rgb, a]), getattr(p, "TOUCH", {}).get(name, []), ~own)
        front |= whole[name]
    return {n: out[n] for n in names}


def save(which, folder):
    folder = pathlib.Path(folder) / which
    folder.mkdir(parents=True, exist_ok=True)
    got = parts(which)
    for name, px in got.items():
        Image.fromarray((np.clip(px, 0, 1) * 255).round().astype("uint8"), "RGBA").save(folder / f"{name}.png")
    return got


def lay(layers):
    """Layers over one another, from back to front."""
    out = None
    for px in layers:
        c = np.dstack([px[..., :3] * px[..., 3:], px[..., 3:]])
        out = c if out is None else c + out * (1 - c[..., 3:])
    return out


if __name__ == "__main__":
    import sys
    save(sys.argv[1], sys.argv[2])
