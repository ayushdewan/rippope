#!/usr/bin/env python3
"""Bakes hero state-machine animation videos under resources/sprites/src/anims/<hero>/*.mp4
into 260x320 raw RGBA frames aligned to each hero's canonical boot anchor and scale.

Clips per hero (in addition to existing idle_00..19 baked by tools/bake_idle_loops.py):
  - combat_enter_{00..11}.rgba  (12 frames, scale 1.15): P_IDLE   -> P_COMBAT (reversed for Combat -> Idle)
  - combat_{00..15}.rgba        (16 frames, scale 1.15): P_COMBAT -> P_COMBAT seamless loop
  - failure_{00..19}.rgba       (20 frames, scale 1.15): P_COMBAT -> P_FAILURE (frame 9) -> P_IDLE
  - celebrate_{00..19}.rgba     (20 frames, scale 1.30): P_COMBAT -> P_CELEBRATE (frame 9) -> P_IDLE
"""
import concurrent.futures
import os
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "resources" / "sprites" / "src"
ANIMS_DIR = SRC / "anims"
OUT = SRC.parent

WIDTH = 260
HEIGHT = 320
FOOT = 4
GAP_AREA = 30

HEROES = [
    ("catherine", ""),
    ("perry", "perry_"),
    ("ruslan", "ruslan_"),
    ("kit", "kit_"),
]

# (clip_name, frame_count, canvas_scale, start_ref_pose, mid_ref_pose, end_ref_pose)
CLIPS = [
    ("combat_enter", 12, 1.15, "tier1_idle", None,            "tier1_cast"),
    ("combat",       16, 1.15, "tier1_cast", None,            "tier1_cast"),
    ("failure",      20, 1.15, "tier1_cast", "tier1_hurt",    "tier1_idle"),
    ("celebrate",    20, 1.30, "tier1_cast", "tier1_victory", "tier1_idle"),
]

MID_INDEX = 9


def measure_alpha(image: Image.Image, thresh: int = 24):
    alpha = image.getchannel("A").point(lambda a: 255 if a > thresh else 0)
    box = alpha.getbbox()
    if box is None:
        raise ValueError("Empty alpha bounding box")
    left, top, right, bottom = box
    band = max(24, round((bottom - top) * 0.12))
    boots = alpha.crop((0, max(top, bottom - band), image.width, bottom)).getbbox()
    cx = (boots[0] + boots[2]) / 2 if boots else (left + right) / 2
    return (left, top, right, bottom), cx


def cut_out_white(image: Image.Image) -> Image.Image:
    """Removes solid white backdrop and converts exterior pastel glows into true alpha.
    Preserves enclosed white-hot spell cores surrounded by bright saturated glow instead of
    mistaking them for interior background gaps.
    """
    rgb = image.convert("RGB")
    r, g, b = rgb.split()
    low = ImageChops.darker(ImageChops.darker(r, g), b)

    white_mask = low.point(lambda v: 255 if v >= 238 else 0)
    framed = Image.new("L", (white_mask.width + 2, white_mask.height + 2), 255)
    framed.paste(white_mask, (1, 1))
    ImageDraw.floodfill(framed, (0, 0), 128)
    pixels = framed.load()
    rgb_px = rgb.load()
    fw, fh = framed.width, framed.height
    for y in range(fh):
        for x in range(fw):
            if pixels[x, y] == 255:
                # Flood-fill candidate enclosed white pocket with marker 64 via BFS so we can
                # measure both area and boundary color (dark ink gap vs bright glowing spell core).
                stack = [(x, y)]
                pixels[x, y] = 64
                pocket = []
                border_total = 0
                sum_r = 0
                sum_g = 0
                border_dark = 0
                while stack:
                    cx, cy = stack.pop()
                    pocket.append((cx, cy))
                    for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                        if 0 <= nx < fw and 0 <= ny < fh:
                            nv = pixels[nx, ny]
                            if nv == 255:
                                pixels[nx, ny] = 64
                                stack.append((nx, ny))
                            elif nv == 0 and 1 <= nx < fw - 1 and 1 <= ny < fh - 1:
                                pr, pg, pb = rgb_px[nx - 1, ny - 1]
                                border_total += 1
                                sum_r += pr
                                sum_g += pg
                                if min(pr, pg, pb) < 140:
                                    border_dark += 1
                is_spell_core = (
                    border_total > 0
                    and border_dark == 0
                    and len(pocket) <= 800
                    and (sum_r / border_total) >= 250.0
                    and (sum_g / border_total) >= 247.0
                )
                fill_val = 32 if (len(pocket) < GAP_AREA or is_spell_core) else 128
                for px, py in pocket:
                    pixels[px, py] = fill_val
    back = framed.crop((1, 1, white_mask.width + 1, white_mask.height + 1)).point(lambda v: 255 if v == 128 else 0)
    keep_core = framed.crop((1, 1, white_mask.width + 1, white_mask.height + 1)).point(lambda v: 255 if v == 32 else 0).filter(ImageFilter.MaxFilter(5))

    glow_mask = low.point(lambda v: 255 if v >= 130 else 0)
    gframed = Image.new("L", (glow_mask.width + 2, glow_mask.height + 2), 255)
    gframed.paste(glow_mask, (1, 1))
    ImageDraw.floodfill(gframed, (0, 0), 128)
    ext_glow = gframed.crop((1, 1, glow_mask.width + 1, glow_mask.height + 1)).point(lambda v: 255 if v == 128 else 0)

    rim_mask = ImageChops.subtract(
        ImageChops.lighter(ext_glow, ImageChops.subtract(back.filter(ImageFilter.MaxFilter(5)), back)),
        keep_core,
    )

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
                    a_out = min(1.0, a * 1.35)
                    nr = max(0, min(255, round((cr - 255.0 * (1.0 - a)) / a)))
                    ng = max(0, min(255, round((cg - 255.0 * (1.0 - a)) / a)))
                    nb = max(0, min(255, round((cb - 255.0 * (1.0 - a)) / a)))
                    src[x, y] = (nr, ng, nb, round(a_out * 255.0))
    return out


def _cut_frame_file(path_str: str) -> Image.Image:
    im = Image.open(path_str).convert("RGB")
    # Downsample oversized (>800px) inputs before cutout so baking stays fast while still >2.5x target resolution.
    if max(im.width, im.height) > 800:
        s = 800.0 / max(im.width, im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return cut_out_white(im)


def find_mid_frame(frame_paths: list[pathlib.Path], mid_ref_rgba: pathlib.Path, lo_frac: float = 0.25, hi_frac: float = 0.68) -> int:
    """Finds the video frame index in [lo_frac, hi_frac] closest to the canonical midpoint pose."""
    ref = Image.frombytes("RGBA", (WIDTH, HEIGHT), mid_ref_rgba.read_bytes())
    bg = Image.new("RGBA", (WIDTH, HEIGHT), (255, 255, 255, 255))
    bg.alpha_composite(ref)
    ref_small = bg.convert("RGB").resize((64, 86), Image.LANCZOS)
    ref_data = list(ref_small.get_flattened_data())

    total = len(frame_paths)
    lo = max(1, round(total * lo_frac))
    hi = min(total - 2, round(total * hi_frac))
    best_idx = (lo + hi) // 2
    best_err = float("inf")

    for i in range(lo, hi + 1, 2):
        im = Image.open(frame_paths[i]).convert("RGB").resize((64, 86), Image.LANCZOS)
        cur_data = list(im.get_flattened_data())
        err = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) for a, b in zip(ref_data, cur_data))
        if err < best_err:
            best_err = err
            best_idx = i
    return best_idx


def sample_indices(total: int, count: int, mid_frame: int | None) -> list[int]:
    if mid_frame is None:
        return [round(i * (total - 1) / (count - 1)) for i in range(count)]
    # Piece-wise sample: 0..MID_INDEX spans 0..mid_frame, MID_INDEX..count-1 spans mid_frame..total-1
    first = [round(i * mid_frame / MID_INDEX) for i in range(MID_INDEX + 1)]
    tail_steps = (count - 1) - MID_INDEX
    second = [round(mid_frame + i * (total - 1 - mid_frame) / tail_steps) for i in range(1, tail_steps + 1)]
    return first + second


def bake_one_clip(hero: str, prefix: str, clip_name: str, count: int, canvas_scale: float, start_ref: str, mid_ref: str | None, end_ref: str, pool: concurrent.futures.ProcessPoolExecutor):
    mp4 = ANIMS_DIR / hero / f"{clip_name}.mp4"
    if not mp4.exists():
        raise FileNotFoundError(f"Missing animation video: {mp4}")

    ref_start_img = Image.frombytes("RGBA", (WIDTH, HEIGHT), (OUT / f"{prefix}{start_ref}.rgba").read_bytes())
    ref_end_img = Image.frombytes("RGBA", (WIDTH, HEIGHT), (OUT / f"{prefix}{end_ref}.rgba").read_bytes())
    ref0_box, ref0_cx = measure_alpha(ref_start_img)
    ref0_h = ref0_box[3] - ref0_box[1]
    ref1_box, ref1_cx = measure_alpha(ref_end_img)
    ref1_h = ref1_box[3] - ref1_box[1]

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(mp4), f"{tmp}/f_%04d.png"],
            check=True,
        )
        all_paths = sorted(pathlib.Path(tmp).glob("f_*.png"))
        total = len(all_paths)
        if total < count:
            raise RuntimeError(f"Expected >= {count} frames in {mp4}, got {total}")

        mid_frame = None
        if mid_ref is not None:
            mid_frame = find_mid_frame(all_paths, OUT / f"{prefix}{mid_ref}.rgba")

        idxs = sample_indices(total, count, mid_frame)
        chosen = [str(all_paths[i]) for i in idxs]
        cuts = list(pool.map(_cut_frame_file, chosen))

    # Measure start and end frames relative to their canonical static poses.
    f0_box, f0_cx = measure_alpha(cuts[0])
    f0_h = f0_box[3] - f0_box[1]
    f0_bottom = f0_box[3]
    scale0 = (ref0_h / f0_h) / canvas_scale

    fl_box, fl_cx = measure_alpha(cuts[-1])
    fl_h = fl_box[3] - fl_box[1]
    fl_bottom = fl_box[3]
    scale1 = (ref1_h / fl_h) / canvas_scale

    # Choose scale curve so both start and end poses lock cleanly to neighboring clips:
    # - Celebrate locks to upright end frame (tier1_idle) when start crouch height diverges (e.g. Ruslan),
    #   and gently interpolates small camera drift otherwise.
    # - Transitions (failure, combat_enter) interpolate small camera drift (<= 15%) between start and end
    #   so both seams match adjacent clips with zero height pop; ignore outlier flames (> 15% divergence).
    ratio = scale1 / scale0
    if clip_name == "celebrate":
        if abs(ratio - 1.0) > 0.08:
            scale0 = scale1
    elif clip_name == "combat":
        scale1 = scale0
    elif clip_name == "combat_enter" and abs(ratio - 1.0) > 0.12:
        # Outlier flame/prop on end frame (e.g. tall book flame on combat_enter): keep start lock.
        scale1 = scale0

    target0_cx = WIDTH / 2.0 + (ref0_cx - WIDTH / 2.0) / canvas_scale
    target1_cx = WIDTH / 2.0 + (ref1_cx - WIDTH / 2.0) / canvas_scale
    target_bottom = HEIGHT - FOOT

    clipped = 0
    baked_imgs = []
    for idx, frame in enumerate(cuts):
        u = idx / (count - 1) if count > 1 else 0.0
        sc = scale0 + (scale1 - scale0) * u
        nw = round(frame.width * sc)
        nh = round(frame.height * sc)
        scaled = frame.resize((nw, nh), Image.LANCZOS)
        # Always pin the interpolated boot anchor directly to the floor line at every frame.
        cur_cx = f0_cx + (fl_cx - f0_cx) * u
        cur_bottom = f0_bottom + (fl_bottom - f0_bottom) * u
        cur_target_cx = target0_cx + (target1_cx - target0_cx) * u
        dx = round(cur_target_cx - cur_cx * sc)
        dy = round(target_bottom - cur_bottom * sc)
        sbox, _ = measure_alpha(scaled)
        if dx + sbox[0] < 0 or dx + sbox[2] > WIDTH or dy + sbox[1] < 0 or dy + sbox[3] > HEIGHT:
            clipped += 1
        canvas = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        canvas.alpha_composite(scaled, (dx, dy))
        (OUT / f"{prefix}{clip_name}_{idx:02d}.rgba").write_bytes(canvas.tobytes())
        baked_imgs.append(canvas)

    mid_note = f" mid_raw={mid_frame}/{total-1}" if mid_frame is not None else ""
    print(
        f"Baked {hero:10s} {clip_name:13s}: {count:2d} frames, canvas_scale={canvas_scale:.2f}, "
        f"scale={scale0:.3f}->{scale1:.3f}, clipped={clipped}{mid_note}",
        flush=True,
    )
    return baked_imgs, clipped


def render_on_stage(im: Image.Image, canvas_scale: float) -> Image.Image:
    stage = Image.new("RGBA", (340, 420), (32, 24, 38, 255))
    rw = round(WIDTH * canvas_scale)
    rh = round(HEIGHT * canvas_scale)
    scaled = im.resize((rw, rh), Image.LANCZOS)
    foot_px = round(rh * (1.0 - FOOT / HEIGHT))
    stage.alpha_composite(scaled, (170 - rw // 2, 410 - foot_px))
    return stage.convert("RGB")


def save_verification_sheets(all_baked: dict, preview_dir: pathlib.Path):
    preview_dir.mkdir(parents=True, exist_ok=True)
    # 1. Per-hero 4-clip storyboard sheet (6 frames per clip)
    for hero, prefix in HEROES:
        tw, th = 170, 210
        cols = 6
        sheet = Image.new("RGB", (tw * cols, th * len(CLIPS)), (24, 18, 30))
        draw = ImageDraw.Draw(sheet)
        for r, (clip_name, count, cscale, *_rest) in enumerate(CLIPS):
            frames = all_baked[(hero, clip_name)]
            picks = [round(i * (count - 1) / (cols - 1)) for i in range(cols)]
            for c, idx in enumerate(picks):
                thumb = render_on_stage(frames[idx], cscale).resize((tw, th), Image.LANCZOS)
                sheet.paste(thumb, (c * tw, r * th))
                draw.text((c * tw + 5, r * th + 4), f"{clip_name}[{idx}]", fill=(255, 240, 180))
        sheet.save(preview_dir / f"{hero}_storyboard.png")

    # 2. All-heroes seam comparison sheet (7 seam pairs x 4 heroes)
    sw, sh = 120, 150
    seam_names = ["idle->enter", "enter->combat", "combat loop", "combat->fail", "fail->idle", "combat->win", "win->idle"]
    seams_img = Image.new("RGB", (sw * 2 * len(seam_names), sh * len(HEROES)), (20, 16, 26))
    draw = ImageDraw.Draw(seams_img)
    for r, (hero, prefix) in enumerate(HEROES):
        idle_00 = Image.frombytes("RGBA", (WIDTH, HEIGHT), (OUT / f"{prefix}idle_00.rgba").read_bytes())
        idle_19 = Image.frombytes("RGBA", (WIDTH, HEIGHT), (OUT / f"{prefix}idle_19.rgba").read_bytes())
        ce = all_baked[(hero, "combat_enter")]
        cb = all_baked[(hero, "combat")]
        fl = all_baked[(hero, "failure")]
        cl = all_baked[(hero, "celebrate")]
        pairs = [
            (idle_19, 1.00, ce[0],  1.15),
            (ce[-1],  1.15, cb[0],  1.15),
            (cb[-1],  1.15, cb[0],  1.15),
            (cb[-1],  1.15, fl[0],  1.15),
            (fl[-1],  1.15, idle_00, 1.00),
            (cb[-1],  1.15, cl[0],  1.30),
            (cl[-1],  1.30, idle_00, 1.00),
        ]
        for c, (a, sa, b, sb) in enumerate(pairs):
            ia = render_on_stage(a, sa).resize((sw, sh), Image.LANCZOS)
            ib = render_on_stage(b, sb).resize((sw, sh), Image.LANCZOS)
            x0 = c * 2 * sw
            y0 = r * sh
            seams_img.paste(ia, (x0, y0))
            seams_img.paste(ib, (x0 + sw, y0))
            draw.line([(x0, y0), (x0, y0 + sh)], fill=(120, 220, 120), width=2)
            if r == 0:
                draw.text((x0 + 4, 3), seam_names[c], fill=(255, 240, 180))
        draw.text((4, r * sh + 18), hero, fill=(140, 220, 255))
    seams_img.save(preview_dir / "all_heroes_seams.png")
    print(f"Saved verification sheets to {preview_dir}")


def main():
    args = sys.argv[1:]
    only_hero = None
    preview_dir = None
    i = 0
    while i < len(args):
        if args[i] == "--hero" and i + 1 < len(args):
            only_hero = args[i + 1]
            i += 2
        else:
            preview_dir = pathlib.Path(args[i])
            i += 1
    heroes = [(h, p) for h, p in HEROES if only_hero is None or h == only_hero]
    workers = max(1, min(os.cpu_count() or 4, 8))
    all_baked = {}
    total_clipped = 0
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
        for hero, prefix in heroes:
            for clip_name, count, cscale, start_ref, mid_ref, end_ref in CLIPS:
                frames, clipped = bake_one_clip(hero, prefix, clip_name, count, cscale, start_ref, mid_ref, end_ref, pool)
                all_baked[(hero, clip_name)] = frames
                total_clipped += clipped
    print(f"Done baking {len(heroes)} hero(es) ({len(all_baked)} clips, total_clipped={total_clipped}).")
    if preview_dir is not None and only_hero is None:
        save_verification_sheets(all_baked, preview_dir)


if __name__ == "__main__":
    main()
