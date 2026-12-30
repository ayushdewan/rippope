"""Plays a hero through whole fights the way the game does, old sprites on the left, new frames on the right.

    play.py PREFIX --out DIR [--hall FILE] [--to DIR]        for example: play.py perry_ --out build/ink/heroes/out

Writes PREFIXvictory.mp4 (idle, enter, two blows, celebrate, idle) and PREFIXdefeat.mp4 (idle, enter, a blow, struck, back to guard, a blow, struck
twice, recover, idle), with the cross-fades of run/arena.blood between the clips. Prints first how much the picture jumps where one clip follows
another: the mean difference over the figure, 0 to 255. Under 3 is the same pose at another enlargement.
"""
import argparse
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from draw import CLIPS, FOOT, H, ROOT, SPRITES, film, on_stage  # noqa: E402

TICK = 20
UP, DOWN = list(range(20)), [9, 8, 7, 6, 5, 6, 7, 8, 9]
# What is played: clip, frames, milliseconds for each of them, and how long the picture before it fades out meanwhile.
VICTORY = [("idle", UP, 200, 0), ("combat_enter", range(12), 30, 80), ("combat", range(16), 48, 70), ("combat", range(16), 48, 0), ("celebrate", UP, 90, 108),
           ("idle", UP, 200, 250)]
DEFEAT = [("idle", UP[:8], 200, 0), ("combat_enter", range(12), 30, 80), ("combat", range(16), 48, 70), ("failure", UP[:10], 48, 0), ("failure", UP[9::-1], 30, 0),
          ("combat", range(16), 48, 70), ("failure", UP[:10], 48, 0), ("failure", DOWN, 48, 0), ("failure", UP[9:], 90, 0), ("idle", UP, 200, 250)]


def shots(prefix, out, hall):
    """Every frame of every clip on the stage, old and new."""
    got = {}
    for clip, (n, scale, _) in CLIPS.items():
        for i in range(n):
            old = Image.frombytes("RGBA", (260, 320), (SPRITES / f"{prefix}{clip}_{i:02d}.rgba").read_bytes())
            new = Image.open(out / "2x" / f"{prefix}{clip}_{i:02d}.webp").convert("RGBA")
            got[clip, i] = [on_stage(im, scale, hall).convert("RGB") for im in (old, new)]
    return got


JOINS = [("idle", 0, "combat_enter", 0), ("combat_enter", 11, "combat", 0), ("combat", 15, "combat", 0), ("combat", 0, "failure", 0), ("combat", 15, "celebrate", 0),
         ("failure", 19, "idle", 0), ("celebrate", 19, "idle", 0)]


def exact(image, clip, ground=(74, 68, 72), z=3):
    """A frame on a plain ground, placed to a fraction of a dot."""
    u = image.height / (226 * 2 * CLIPS[clip][1] * z)
    a = np.asarray(image).astype("float32")
    a = np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3]])
    move = (u, 0, image.width / 2 - 98 * 2 * z * u, 0, u, image.height * (1 - FOOT / H) - 252 * 2 * z * u)
    f = np.dstack([np.asarray(Image.fromarray(a[..., i]).transform((688 * z, 536 * z), Image.AFFINE, move, Image.BICUBIC).resize((688, 536), Image.BOX)) for i in range(4)])
    return f[..., :3] + np.array(ground) * (1 - f[..., 3:] / 255), f[..., 3] > 12


def jumps(prefix, out):
    for a, i, b, j in JOINS:
        said = []
        for old in (True, False):
            pair = []
            for clip, n in ((a, i), (b, j)):
                name = f"{prefix}{clip}_{n:02d}"
                image = Image.frombytes("RGBA", (260, 320), (SPRITES / f"{name}.rgba").read_bytes()) if old else Image.open(out / "2x" / f"{name}.webp").convert("RGBA")
                pair.append(exact(image, clip))
            (x, on), (y, too) = pair
            said.append(np.abs(x - y)[on | too].mean())
        print(f"{a} {i:02d} to {b} {j:02d}: old {said[0]:5.2f}, new {said[1]:5.2f}")


def play(plan, got):
    last = None
    for clip, frames, each, fade in plan:
        before, frames = last, list(frames)
        for t in range(0, len(frames) * each, TICK):
            now = got[clip, frames[t // each]]
            if before and t < fade:
                now = [Image.blend(a, b, t / fade) for a, b in zip(before, now)]
            pair = Image.new("RGB", (now[0].width * 2, now[0].height))
            pair.paste(now[0], (0, 0))
            pair.paste(now[1], (now[0].width, 0))
            last = now
            yield pair


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("prefix")
    ask.add_argument("--out", type=pathlib.Path, default=ROOT / "build" / "ink" / "heroes" / "out")
    ask.add_argument("--to", type=pathlib.Path)
    ask.add_argument("--hall", type=pathlib.Path, default=ROOT / "resources" / "props" / "arena.webp")
    o = ask.parse_args()
    hall = Image.open(o.hall).convert("RGBA").resize((688, 536), Image.LANCZOS)
    jumps(o.prefix, o.out)
    got = shots(o.prefix, o.out, hall)
    for name, plan in (("victory", VICTORY), ("defeat", DEFEAT)):
        file = (o.to or o.out) / f"{o.prefix}{name}.mp4"
        film(file, play(plan, got), TICK, (1376, 536))
        print(file)


if __name__ == "__main__":
    main()
