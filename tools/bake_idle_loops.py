#!/usr/bin/env python3
"""Extracts 20-frame seamless looping idle sprites from resources/sprites/src/idles/*.mp4
into 260x320 raw RGBA files aligned to each hero's static tier1_idle.rgba boot anchor.
"""
import pathlib
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "resources" / "sprites" / "src"
IDLES_DIR = SRC / "idles"
OUT = SRC.parent

WIDTH = 260
HEIGHT = 320
FOOT = 4
FRAME_COUNT = 20
GAP_AREA = 30

HEROES = [
    ("catherine", ""),
    ("perry", "perry_"),
    ("ruslan", "ruslan_"),
    ("kit", "kit_"),
]


def measure_alpha(image: Image.Image):
    alpha = image.getchannel("A").point(lambda a: 255 if a > 24 else 0)
    box = alpha.getbbox()
    if box is None:
        raise ValueError("Empty alpha bounding box")
    left, top, right, bottom = box
    band = max(24, round((bottom - top) * 0.12))
    boots = alpha.crop((0, max(top, bottom - band), image.width, bottom)).getbbox()
    cx = (boots[0] + boots[2]) / 2 if boots else (left + right) / 2
    return (left, top, right, bottom), cx


def cut_out_white(image: Image.Image) -> Image.Image:
    """Removes solid white backdrop and converts exterior pastel glows into true alpha."""
    rgb = image.convert("RGB")
    r, g, b = rgb.split()
    low = ImageChops.darker(ImageChops.darker(r, g), b)

    # 1. Pure white backdrop flood-fill (including enclosed white gaps >= GAP_AREA).
    white_mask = low.point(lambda v: 255 if v >= 238 else 0)
    framed = Image.new("L", (white_mask.width + 2, white_mask.height + 2), 255)
    framed.paste(white_mask, (1, 1))
    ImageDraw.floodfill(framed, (0, 0), 128)
    pixels = framed.load()
    for y in range(framed.height):
        for x in range(framed.width):
            if pixels[x, y] == 255:
                before = framed.histogram()[64]
                ImageDraw.floodfill(framed, (x, y), 64)
                gap = framed.histogram()[64] - before >= GAP_AREA
                ImageDraw.floodfill(framed, (x, y), 128 if gap else 32)
    back = framed.crop((1, 1, white_mask.width + 1, white_mask.height + 1)).point(lambda v: 255 if v == 128 else 0)

    # 2. Exterior pastel-glow flood-fill: flows from the border through white AND soft glows
    #    (min(R,G,B) >= 130) without crossing dark ink outlines of the character.
    glow_mask = low.point(lambda v: 255 if v >= 130 else 0)
    gframed = Image.new("L", (glow_mask.width + 2, glow_mask.height + 2), 255)
    gframed.paste(glow_mask, (1, 1))
    ImageDraw.floodfill(gframed, (0, 0), 128)
    ext_glow = gframed.crop((1, 1, glow_mask.width + 1, glow_mask.height + 1)).point(lambda v: 255 if v == 128 else 0)

    # Also catch 2px anti-aliased fringe around pure white holes/edges.
    rim_mask = ImageChops.lighter(ext_glow, ImageChops.subtract(back.filter(ImageFilter.MaxFilter(5)), back))

    out = rgb.convert("RGBA")
    src, bg, rim = out.load(), back.load(), rim_mask.load()
    for y in range(out.height):
        for x in range(out.width):
            if bg[x, y]:
                src[x, y] = (0, 0, 0, 0)
            elif rim[x, y]:
                cr, cg, cb = src[x, y][:3]
                lo = min(cr, cg, cb)
                a = 1.0 - lo / 255.0
                if a <= 0.03:
                    src[x, y] = (0, 0, 0, 0)
                else:
                    # Boost glow alpha slightly so vibrant embers/mist read cleanly on dark stone.
                    a_out = min(1.0, a * 1.35)
                    nr = max(0, min(255, round((cr - 255.0 * (1.0 - a)) / a)))
                    ng = max(0, min(255, round((cg - 255.0 * (1.0 - a)) / a)))
                    nb = max(0, min(255, round((cb - 255.0 * (1.0 - a)) / a)))
                    src[x, y] = (nr, ng, nb, round(a_out * 255.0))
    return out


def extract_frames(mp4_path: pathlib.Path, count: int) -> list[Image.Image]:
    with tempfile.TemporaryDirectory() as tmp:
        pattern = str(pathlib.Path(tmp) / "f_%03d.png")
        # Extract evenly spaced frames across the 4s loop (fps = count / 4.0)
        fps = count / 4.0
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(mp4_path), "-vf", f"fps={fps}", "-frames:v", str(count), pattern],
            check=True,
        )
        paths = sorted(pathlib.Path(tmp).glob("f_*.png"))
        if len(paths) < count:
            raise RuntimeError(f"Expected {count} frames from {mp4_path}, got {len(paths)}")
        return [Image.open(p).convert("RGB") for p in paths[:count]]


def bake_hero_idle(name: str, prefix: str, preview_dir: pathlib.Path | None = None):
    mp4 = IDLES_DIR / f"{name}.mp4"
    static_rgba = OUT / f"{prefix}tier1_idle.rgba"
    static_img = Image.frombytes("RGBA", (WIDTH, HEIGHT), static_rgba.read_bytes())
    ref_box, ref_cx = measure_alpha(static_img)
    ref_h = ref_box[3] - ref_box[1]

    raw_frames = extract_frames(mp4, FRAME_COUNT)
    cut_frames = [cut_out_white(f) for f in raw_frames]

    # Lock scale and boot anchor to frame 0 so the hero never jitters when effects move.
    f0_box, f0_cx = measure_alpha(cut_frames[0])
    f0_h = f0_box[3] - f0_box[1]
    scale = ref_h / f0_h
    f0_bottom = f0_box[3]

    previews = []
    for idx, frame in enumerate(cut_frames):
        nw = round(frame.width * scale)
        nh = round(frame.height * scale)
        scaled = frame.resize((nw, nh), Image.LANCZOS)
        dx = round(ref_cx - f0_cx * scale)
        dy = round((HEIGHT - FOOT) - f0_bottom * scale)
        canvas = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        canvas.alpha_composite(scaled, (dx, dy))
        (OUT / f"{prefix}idle_{idx:02d}.rgba").write_bytes(canvas.tobytes())
        if idx in (0, 5, 10, 15):
            previews.append(canvas)

    if preview_dir is not None:
        strip = Image.new("RGBA", (WIDTH * len(previews), HEIGHT), (32, 24, 38, 255))
        for i, im in enumerate(previews):
            strip.alpha_composite(im, (i * WIDTH, 0))
        strip.convert("RGB").save(preview_dir / f"{name}_idle_strip.png")

    print(f"Baked {FRAME_COUNT} idle frames for {name} ({prefix}idle_00..{FRAME_COUNT-1:02d}.rgba), scale={scale:.3f}")


def main():
    preview_dir = pathlib.Path("/Users/ayushdewan/.gemini/antigravity/brain/c4bc1f07-968e-4ce0-b95e-ae34b4290de7/scratch/preview")
    preview_dir.mkdir(parents=True, exist_ok=True)
    for name, prefix in HEROES:
        bake_hero_idle(name, prefix, preview_dir)


if __name__ == "__main__":
    main()
