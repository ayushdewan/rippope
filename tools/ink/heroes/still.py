"""Do lines, hatching and paper keep still? Compares each frame of a clip with the next one, for the old sprites and the new frames.

    still.py PREFIX CLIP [CLIP ...] --out DIR        for example: still.py perry_ idle combat --out build/ink/heroes/out

`change` is the mean difference of lightness from a frame to the next (0 to 255) over the figure. It counts movement too. `crawl` is what is left
of it after every patch of 12x12 dots was allowed to move along with the body, up to 4 dots each way in steps of half a dot: lines that are drawn
anew, noise, flicker. `pen` is how much fine line work there is at all, so that a drawing with more lines is not blamed for having them: compare
crawl / pen.
"""
import argparse
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from draw import ROOT, SPRITES  # noqa: E402

GROUND = np.array([74, 68, 72], "float32")


def grey(image):
    a = np.asarray(image.convert("RGBA")).astype("float32")
    k = a[..., 3:] / 255
    return ((a[..., :3] * k + GROUND * (1 - k)) @ np.array([0.299, 0.587, 0.114], "float32")), k[..., 0]


def finer(g):
    return np.asarray(Image.fromarray(g).resize((g.shape[1] * 2, g.shape[0] * 2), Image.BICUBIC))


def compare(a, b, size=12, far=8):
    """Mean change, and mean change left when patches may move, over the figure."""
    (ga, ka), (gb, kb) = a, b
    body = np.maximum(ka, kb) > 0.5
    change = np.abs(ga - gb)[body].mean()
    # Both are read off the enlarged picture, so that a patch which does not move compares as exactly the same.
    fa, fb = finer(ga)[::2, ::2], np.pad(finer(gb), far, mode="edge")
    h, w = ga.shape
    best = np.full((h // size, w // size), 1e9, "float32")
    for dy in range(-far, far + 1):
        for dx in range(-far, far + 1):
            moved = fb[far + dy: far + dy + 2 * h: 2, far + dx: far + dx + 2 * w: 2]
            d = np.abs(fa - moved)[: h // size * size, : w // size * size].reshape(h // size, size, w // size, size).mean((1, 3))
            best = np.minimum(best, d)
    share = body[: h // size * size, : w // size * size].reshape(h // size, size, w // size, size).mean((1, 3))
    return change, (best * (share > 0.5)).sum() / max((share > 0.5).sum(), 1)


def pen(a):
    g, k = a
    soft = np.asarray(Image.fromarray(g).resize((g.shape[1] // 3, g.shape[0] // 3), Image.BOX).resize((g.shape[1], g.shape[0]), Image.BICUBIC))
    return np.abs(g - soft)[k > 0.9].mean()


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("prefix")
    ask.add_argument("clips", nargs="+")
    ask.add_argument("--out", type=pathlib.Path, default=ROOT / "build" / "ink" / "heroes" / "out")
    o = ask.parse_args()
    for clip in o.clips:
        new = [grey(Image.open(p)) for p in sorted(o.out.glob(f"{o.prefix}{clip}_??.webp"))]
        old = [grey(Image.frombytes("RGBA", (260, 320), p.read_bytes())) for p in sorted(SPRITES.glob(f"{o.prefix}{clip}_??.rgba"))]
        for name, frames in (("old", old), ("new", new)):
            loop = clip in ("idle", "combat")
            pairs = [compare(a, b) for a, b in zip(frames, frames[1:] + frames[:1] if loop else frames[1:])]
            change, crawl = np.array(pairs).T
            lines = np.mean([pen(f) for f in frames])
            print(f"{clip:13} {name}: {len(frames)} frames, change {change.mean():5.2f} (most {change.max():5.2f}), "
                  f"crawl {crawl.mean():5.2f} (most {crawl.max():5.2f}), pen {lines:5.2f}, crawl/pen {crawl.mean() / lines:.3f}")


if __name__ == "__main__":
    main()
