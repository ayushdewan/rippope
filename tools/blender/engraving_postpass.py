"""Standalone Hand-Colored Copperplate Engraving Post-Pass.

Usage:
    /Users/ayushdewan/.local/bin/uv run --with pillow --with numpy \
        tools/blender/engraving_postpass.py <in.png> <out.png> <mode> [scale]

`scale` widens the hatching, ripples and paper lines, which are measured in pixels, for renders larger than
1600x1000 (default 1).

Modes:
    london          Full-bleed Victorian London panorama:
                    - Antique laid-paper parchment grain
                    - Luminance-driven sepia diagonal cross-hatching
                    - Horizontal copperplate sky-hatching + billowing engraved
                      cumulus clouds across the upper parchment sky
                    - Fine horizontal engraved water-ripple burin strokes on the
                      lower River Thames band
                    - Subtle sepia micro-contrast & antique double-ruled plate border
    cutaway_opaque  Opaque architectural section plate (paper grain + luminance
                    cross-hatching + sepia edge micro-contrast, no sky/border).
    cutaway_alpha   Transparent architectural cutaway layer (strictly respects
                    the source alpha mask so transparent pixels stay alpha=0
                    with zero halo or bleed).
"""

from __future__ import annotations

import pathlib
import sys
from typing import Tuple

import numpy as np
from PIL import Image, ImageFilter


INK_RGB = np.array([34.0, 26.0, 20.0], dtype=np.float32)       # Warm sepia-charcoal ink
PARCHMENT_HI = np.array([243.0, 235.0, 218.0], dtype=np.float32)
PARCHMENT_SKY = np.array([235.0, 226.0, 207.0], dtype=np.float32)


SCALE = 1.0


def _px(n: int, axis: int) -> np.ndarray:
    """Pixel rows (axis 0) or columns (axis 1), in units of a 1600x1000 plate's pixels."""
    a = np.arange(n, dtype=np.float32) / SCALE
    return a[:, None] if axis == 0 else a[None, :]


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _box_blur_2d(arr: np.ndarray, radius: int = 3) -> np.ndarray:
    """Fast separable box blur via PIL for smooth feathered masks."""
    img = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="L")
    img = img.filter(ImageFilter.GaussianBlur(radius=radius))
    return np.asarray(img, dtype=np.float32) / 255.0


def _laid_paper_grain(h: int, w: int, seed: int = 1842) -> np.ndarray:
    """Deterministic antique laid-paper fiber + fine horizontal wire & chain lines."""
    rng = np.random.default_rng(seed)
    # Multi-scale subtle fibrous noise
    fine = rng.normal(0.0, 1.0, size=(h, w)).astype(np.float32)
    coarse_h, coarse_w = max(8, int(h / (6 * SCALE))), max(8, int(w / (6 * SCALE)))
    coarse_small = rng.normal(0.0, 1.0, size=(coarse_h, coarse_w)).astype(np.float32)
    coarse_img = Image.fromarray(
        np.clip((coarse_small * 0.25 + 0.5) * 255.0, 0, 255).astype(np.uint8), mode="L"
    ).resize((w, h), resample=Image.Resampling.BILINEAR)
    coarse = (np.asarray(coarse_img, dtype=np.float32) / 255.0 - 0.5) * 2.0

    yy = _px(h, 0)
    xx = _px(w, 1)
    wire_lines = np.sin(yy * (2.0 * np.pi / 4.5)) * 0.35
    chain_lines = np.exp(-(((xx % 76.0) - 38.0) ** 2) / 2.2) * -0.45

    return fine * 2.8 + coarse * 3.4 + wire_lines * 1.4 + chain_lines * 1.6


def _apply_luminance_crosshatch(
    rgb: np.ndarray,
    mask: np.ndarray,
    strength: float = 0.26,
) -> np.ndarray:
    """Apply subtle sepia diagonal + counter-diagonal cross-hatching in darker tones."""
    h, w, _ = rgb.shape
    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0

    yy = _px(h, 0)
    xx = _px(w, 1)

    # Primary 45 deg diagonal copperplate strokes (~5.4px spacing)
    phase1 = ((xx + yy) / 5.4) % 1.0
    line1 = _smoothstep(0.24, 0.06, phase1)

    # Counter-diagonal -38 deg cross-hatching (~6.0px spacing) for deeper shadows
    phase2 = ((xx * 0.85 - yy * 0.65) / 6.0) % 1.0
    line2 = _smoothstep(0.22, 0.05, phase2)

    # Activate smoothly in mid-dark and dark tones
    w1 = _smoothstep(0.66, 0.24, lum) * line1 * (strength * 0.85)
    w2 = _smoothstep(0.42, 0.14, lum) * line2 * (strength * 0.72)

    ink_amt = np.clip(np.maximum(w1, w2) * mask, 0.0, 0.55)[:, :, None]
    return rgb * (1.0 - ink_amt) + INK_RGB[None, None, :] * ink_amt


def _blend_london_sky_and_clouds(rgb: np.ndarray) -> np.ndarray:
    """Detect bright upper sky backdrop and engrave horizontal sky-hatching + cumulus clouds."""
    h, w, _ = rgb.shape
    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    sat = (np.max(rgb, axis=2) - np.min(rgb, axis=2)) / (np.max(rgb, axis=2) + 1.0)

    yy_norm = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx_norm = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    # Bright parchment sky backdrop in upper half of frame (strictly avoids dark ink & roofs)
    raw_sky = (
        (yy_norm < 0.56)
        & (lum > 0.77)
        & (sat < 0.20)
        & (rgb[:, :, 0] > 195.0)
        & (rgb[:, :, 1] > 185.0)
    ).astype(np.float32)

    # Keep only regions smoothly connected near the upper sky band (fade gently downward)
    sky_mask = _box_blur_2d(raw_sky, radius=2)
    sky_mask *= _smoothstep(0.56, 0.34, yy_norm)
    # Preserve crisp foreground Freestyle silhouette edges where luminance drops sharply
    sky_mask *= _smoothstep(0.68, 0.79, lum)

    if float(np.max(sky_mask)) < 0.02:
        return rgb

    # --- Billowing Georgian/Victorian Cumulus Cloud Banks ---
    # 3 overlapping multi-lobe cloud banks drifting gracefully across the upper sky
    cloud_field = np.zeros((h, w), dtype=np.float32)
    lobes: Tuple[Tuple[float, float, float, float], ...] = (
        # Left sweeping bank
        (0.16, 0.17, 0.14, 0.075),
        (0.24, 0.12, 0.12, 0.070),
        (0.32, 0.16, 0.13, 0.068),
        (0.08, 0.22, 0.12, 0.065),
        # Center-right grand cumulus behind skyline (echoing St. Paul's print)
        (0.56, 0.14, 0.15, 0.082),
        (0.65, 0.10, 0.13, 0.078),
        (0.74, 0.15, 0.14, 0.075),
        (0.83, 0.19, 0.13, 0.070),
        (0.48, 0.20, 0.11, 0.060),
    )
    for cx, cy, rx, ry in lobes:
        d2 = ((xx_norm - cx) / rx) ** 2 + ((yy_norm - cy) / ry) ** 2
        cloud_field = np.maximum(cloud_field, np.exp(-d2 * 1.45))

    # Add gentle harmonic puff ripples along cloud contours
    puff = (
        0.08 * np.sin(xx_norm * 26.0 + yy_norm * 9.0)
        + 0.05 * np.cos(xx_norm * 47.0 - yy_norm * 18.0)
    )
    cloud_density = _smoothstep(0.38, 0.68, cloud_field + puff)

    # Cloud underside soft shadow band (shifted slightly lower-right from upper-left sun)
    cloud_belly = np.zeros((h, w), dtype=np.float32)
    for cx, cy, rx, ry in lobes:
        d2 = ((xx_norm - (cx + 0.016)) / (rx * 1.04)) ** 2 + ((yy_norm - (cy + 0.028)) / (ry * 0.92)) ** 2
        cloud_belly = np.maximum(cloud_belly, np.exp(-d2 * 1.65))
    belly_shade = np.clip(_smoothstep(0.42, 0.72, cloud_belly) * (1.0 - cloud_density * 0.72), 0.0, 1.0)

    # --- Horizontal Copperplate Sky-Hatching Lines ---
    yy_px = _px(h, 0)
    xx_px = _px(w, 1)
    # Subtle organic hand-engraved wobble (<0.4px)
    wobble = 0.25 * np.sin(xx_px * 0.018)
    sky_line = _smoothstep(0.36, 0.10, ((yy_px + wobble) / 3.6) % 1.0)

    # Sky hatching strongest toward top & outer corners, fading softly toward horizon
    top_weight = _smoothstep(0.46, 0.02, yy_norm)
    corner_weight = 0.78 + 0.45 * np.abs(xx_norm - 0.5) * 2.0
    open_sky_hatch = (1.0 - cloud_density * 0.94) * top_weight * corner_weight * sky_line * 0.42
    belly_hatch = belly_shade * sky_line * 0.28

    total_sky_ink = np.clip(open_sky_hatch + belly_hatch, 0.0, 0.50)

    # Compose sky base: warm ivory sky + sunlit cream cloud tops + sepia horizontal burin lines
    sky_base = PARCHMENT_SKY[None, None, :] * (1.0 - cloud_density[:, :, None]) + PARCHMENT_HI[None, None, :] * cloud_density[:, :, None]
    sky_engraved = sky_base * (1.0 - total_sky_ink[:, :, None]) + INK_RGB[None, None, :] * total_sky_ink[:, :, None]

    m = sky_mask[:, :, None]
    return rgb * (1.0 - m) + sky_engraved * m


def _engrave_thames_water_ripples(rgb: np.ndarray) -> np.ndarray:
    """Add fine horizontal copperplate water-ripple burin lines over the Thames band."""
    h, w, _ = rgb.shape
    yy_norm = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    yy_px = _px(h, 0)
    xx_px = _px(w, 1)

    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0

    # Detect silvery-slate Thames water tones in middle/lower panorama
    is_cool_slate = (b >= r - 18.0) & (g >= r - 12.0) & (lum > 0.24) & (lum < 0.80)
    water_raw = ((yy_norm > 0.38) & is_cool_slate).astype(np.float32)
    water_mask = _box_blur_2d(water_raw, radius=2) * _smoothstep(0.36, 0.48, yy_norm)

    if float(np.max(water_mask)) < 0.02:
        return rgb

    # Crisp horizontal ripple strokes (denser and deeper toward foreground bottom)
    ripple_wobble = 0.6 * np.sin(xx_px * 0.045 + yy_px * 0.12) + 0.35 * np.cos(xx_px * 0.09)
    ripple_phase = ((yy_px + ripple_wobble) / 3.2) % 1.0
    ripple_line = _smoothstep(0.34, 0.08, ripple_phase)

    # Intermittent broken horizontal shimmer dashes
    dash = 0.55 + 0.45 * np.sin(xx_px * 0.035 + yy_px * 0.7)
    fg_depth = 0.58 + 0.58 * _smoothstep(0.46, 0.96, yy_norm)

    ripple_ink = np.clip(ripple_line * dash * fg_depth * water_mask * 0.36, 0.0, 0.42)[:, :, None]
    return rgb * (1.0 - ripple_ink) + INK_RGB[None, None, :] * ripple_ink


def _apply_copperplate_border(rgb: np.ndarray) -> np.ndarray:
    """Add delicate antique double-ruled sepia copperplate print border + soft edge warmth."""
    h, w, _ = rgb.shape
    out = rgb.copy()

    # Very subtle parchment plate vignette on extreme margins
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    edge = np.maximum(np.abs(xx), np.abs(yy))
    vig = _smoothstep(0.90, 1.02, edge) * 0.14
    out = out * (1.0 - vig[:, :, None]) + INK_RGB[None, None, :] * vig[:, :, None]

    # Outer and inner fine sepia copperplate rules
    for inset, thick, alpha in ((7, 2, 0.72), (12, 1, 0.55)):
        inset, thick = round(inset * SCALE), max(1, round(thick * SCALE))
        if h > inset * 2 + 4 and w > inset * 2 + 4:
            # Top & bottom rules
            out[inset : inset + thick, inset : w - inset] = (
                out[inset : inset + thick, inset : w - inset] * (1.0 - alpha) + INK_RGB * alpha
            )
            out[h - inset - thick : h - inset, inset : w - inset] = (
                out[h - inset - thick : h - inset, inset : w - inset] * (1.0 - alpha) + INK_RGB * alpha
            )
            # Left & right rules
            out[inset : h - inset, inset : inset + thick] = (
                out[inset : h - inset, inset : inset + thick] * (1.0 - alpha) + INK_RGB * alpha
            )
            out[inset : h - inset, w - inset - thick : w - inset] = (
                out[inset : h - inset, w - inset - thick : w - inset] * (1.0 - alpha) + INK_RGB * alpha
            )

    return out


def _sepia_unsharp_microcontrast(rgb: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Gentle sepia-toned edge micro-contrast via UnsharpMask."""
    pil = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    sharp = pil.filter(ImageFilter.UnsharpMask(radius=1.1 * SCALE, percent=110, threshold=3))
    sharp_arr = np.asarray(sharp, dtype=np.float32)
    m = (mask * 0.65)[:, :, None]
    return rgb * (1.0 - m) + sharp_arr * m


def process_image(in_path: pathlib.Path, out_path: pathlib.Path, mode: str) -> None:
    if mode not in ("london", "cutaway_opaque", "cutaway_alpha"):
        raise ValueError(f"Unsupported mode {mode!r}; expected london | cutaway_opaque | cutaway_alpha")

    img = Image.open(in_path)
    has_alpha = mode == "cutaway_alpha"

    if has_alpha:
        rgba = img.convert("RGBA")
        arr = np.asarray(rgba, dtype=np.float32)
        rgb = arr[:, :, :3].copy()
        alpha_u8 = arr[:, :, 3].copy()
        mask = alpha_u8 / 255.0
    else:
        rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
        alpha_u8 = None
        mask = np.ones((rgb.shape[0], rgb.shape[1]), dtype=np.float32)

    h, w, _ = rgb.shape

    # 1. Mode-specific atmospheric sky & Thames ripple engraving (before paper grain)
    if mode == "london":
        rgb = _blend_london_sky_and_clouds(rgb)
        rgb = _engrave_thames_water_ripples(rgb)

    # 2. Luminance-driven sepia diagonal cross-hatching in darker tones
    hatch_str = 0.25 if mode == "london" else 0.22
    rgb = _apply_luminance_crosshatch(rgb, mask, strength=hatch_str)

    # 3. Deterministic antique laid-paper parchment grain (respecting alpha mask)
    grain = _laid_paper_grain(h, w, seed=1842)
    # Warm parchment tint bias (slightly warmer R/G than B)
    grain_rgb = np.stack([grain * 1.05, grain * 0.98, grain * 0.86], axis=2)
    rgb = rgb + grain_rgb * mask[:, :, None]

    # 4. Crisp sepia edge micro-contrast
    rgb = _sepia_unsharp_microcontrast(rgb, mask)

    # 5. Delicate antique sepia copperplate print border for London panorama
    if mode == "london":
        rgb = _apply_copperplate_border(rgb)

    rgb_u8 = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if has_alpha and alpha_u8 is not None:
        # Strictly zero out RGB on fully transparent pixels to prevent fringe bleed
        zero_mask = alpha_u8 <= 0.5
        rgb_u8[zero_mask] = 0
        out_arr = np.dstack([rgb_u8, np.clip(np.round(alpha_u8), 0, 255).astype(np.uint8)])
        out_img = Image.fromarray(out_arr, mode="RGBA")
    else:
        out_img = Image.fromarray(rgb_u8, mode="RGB")

    suffix = out_path.suffix.lower()
    if suffix == ".webp":
        out_img.save(out_path, format="WEBP", quality=92, method=6)
    else:
        out_img.save(out_path, format="PNG")


def main(argv: list[str]) -> int:
    global SCALE
    if len(argv) not in (4, 5):
        print(
            "Usage: engraving_postpass.py <in.png> <out.png|.webp> <london|cutaway_opaque|cutaway_alpha> [scale]",
            file=sys.stderr,
        )
        return 2
    in_path = pathlib.Path(argv[1])
    out_path = pathlib.Path(argv[2])
    mode = argv[3]
    SCALE = float(argv[4]) if len(argv) == 5 else 1.0
    process_image(in_path, out_path, mode)
    print(f"engraving_postpass OK: {in_path.name} -> {out_path} ({mode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
