"""Draws the machines that have woken up, standing and moving.

    uv run --with numpy --with pillow tools/ink/foes/draw.py [name ...]                       # the standing pictures
    uv run --with numpy --with pillow tools/ink/foes/draw.py loom --clip idle [strike ...]    # every frame of these clips
    uv run --with numpy --with pillow tools/ink/foes/draw.py loom --clip strike --frame 7     # one frame, as a PNG
    uv run --with numpy --with pillow tools/ink/foes/draw.py loom --look                      # one picture to judge it by: in the hall
    uv run --with numpy --with pillow tools/ink/foes/draw.py loom --check --clip idle hit     # does it hold together? draws nothing large

`foe_<name>.webp` is 576 x 576 with the feet 8 dots above the lower edge, `foe_<name>_<clip>_NN.webp` 432 x 432 with 6. Add --draft for
quick and rough pictures and --out DIR to say where they go.

A creature is a function of its pose, in a file of its own; see bestiary.py for the list. It is built anew for every frame, and `ink --figure`
paints it, with every stroke fixed to where it is on the creature at rest. STUFFS below is the palette, one for all of them, so that a brass
wheel is the same brass everywhere. What only one creature is made of stands under `stuffs` in its entry of FOES, made with `stuff` from kit.py;
a variant that differs only in color is the same creature with other `stuffs`.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import bestiary  # noqa: E402
from kit import stuff  # noqa: E402

ROOT = HERE.parents[2]
BUILD = ROOT / "build" / "ink"
SIDE, FOOT = 576, 8
MOVING, MOVING_FOOT = 432, 6
# Frames of every clip and how long one is shown, in milliseconds.
CLIPS = {"idle": (24, 80), "hit": (8, 50), "strike": (14, 50), "fall": (16, 60)}


# The hall that a creature is judged in.
HALL = ROOT / "tools" / "ink" / "battle" / "arena.webp"

# What things are made of: the color of the wash, that of the pen, how strong the wash is, how much is hatched, and the weight of lines.
STUFFS = {
    "mahogany": stuff((186, 104, 74), (64, 24, 16), 1.0, 0.6),
    "oak": stuff((226, 176, 112), (78, 46, 20), 1.0, 0.55),
    "boxwood": stuff((250, 212, 130), (92, 56, 16), 1.0, 0.42),
    "brass": stuff((238, 172, 66), (88, 46, 8), 1.0, 0.46),
    "gilt": stuff((255, 204, 72), (104, 56, 6), 1.0, 0.36),
    "steel": stuff((182, 198, 218), (34, 42, 64), 1.0, 0.5),
    "iron": stuff((104, 112, 146), (22, 22, 38), 1.0, 0.6),
    "black": stuff((74, 70, 92), (16, 13, 22), 1.0, 0.6),
    "press": stuff((82, 112, 156), (16, 24, 44), 1.0, 0.6),
    "copper": stuff((244, 142, 84), (96, 32, 12), 1.0, 0.45),
    "copper2": stuff((216, 104, 62), (84, 26, 10), 1.0, 0.5),
    "lake": stuff((206, 50, 48), (70, 8, 14), 1.0, 0.45),
    "crimson": stuff((214, 50, 58), (76, 8, 18), 1.0, 0.36),
    "weld": stuff((255, 200, 74), (110, 62, 8), 1.0, 0.2, 0.7),
    "card": stuff((255, 232, 172), (104, 68, 20), 0.95, 0.32),
    "paper": stuff((255, 246, 226), (78, 60, 52), 0.6, 0.3),
    "thread": stuff((255, 244, 214), (96, 66, 34), 0.6, 0.12, 0.7),
    "warp": stuff((226, 196, 160), (96, 66, 34), 1.0, 0.0, 0.7, True),
    "redthread": stuff((222, 58, 60), (86, 10, 18), 1.0, 0.1, 0.7),
    "hole": stuff((48, 34, 46), (18, 12, 18), 1.0, 0.2, 0.5),
    "maw": stuff((92, 36, 52), (26, 8, 18), 1.0, 0.75, 0.85),
    "glass": stuff((176, 232, 222), (22, 66, 70), 0.95, 0.42),
    "glass2": stuff((116, 196, 198), (14, 52, 60), 1.0, 0.45),
    "leather": stuff((52, 46, 62), (12, 10, 16), 1.0, 0.55),
    "acid": stuff((196, 232, 74), (56, 76, 8), 1.0, 0.1, 0.8, True),
    "ember": stuff((255, 138, 40), (128, 34, 4), 1.0, 0.0, 0.8, True),
    "coal": stuff((255, 88, 34), (120, 16, 4), 1.0, 0.0, 0.8, True),
    "figure": stuff((255, 248, 228), (70, 56, 52), 0.5, 0.2, 0.8),
    "fire": stuff((255, 206, 84), (150, 62, 4), 1.0, 0.0, 0.7, True),
    "glow": stuff((255, 240, 150), (140, 84, 8), 0.9, 0.0, 0.7, True),
    "ink": stuff((40, 36, 48), (18, 14, 20), 1.0, 0.0, 0.6),
    "cream": stuff((255, 238, 200), (92, 60, 34), 0.8, 0.2, 0.7),
    "steam": stuff((250, 246, 236), (96, 84, 92), 0.5, 0.2, 0.8),
    # Drawn steam, see steam.py: washes without an outline, and the strokes on them
    "vapour": stuff((252, 247, 236), (60, 46, 58), 0.4, 0.0, 0.0),
    "vapour2": stuff((214, 200, 220), (60, 46, 58), 0.8, 0.0, 0.0),
    "stroke": stuff((44, 34, 46), (30, 22, 32), 1.0, 0.0, 0.0),
}
# The sheet: lamplit paper, warm half shade and violet deep shade.
SHEET = """@paper 236 219 184 26 18 22
@shade 214 190 196 36 26 28
@deep 158 132 178 36 26 28
@cross 44 34 66 36 26 28
@highlight 255 246 222 36 26 28
@lamp 255 190 92 36 26 28
@smog 233 227 218 36 26 28"""
HAND = ["--figure", "--clear", "--no-leaves", "--print", "Foe_print", "--fine", 4, "--pen", 8.6, "--open", 1.05, "--bold", 1.12, "--vary", 0.5, "--sun", "-0.62,-0.62,0.62"]


def palette(path, stuffs):
    rows = ["material\twash_r\twash_g\twash_b\tink_r\tink_g\tink_b\tstrength\thatch\tline"]
    rows += ["\t".join(r.split() + ["1", "0", "1"]) for r in SHEET.splitlines()]
    for n, s in stuffs.items():
        rows.append("\t".join(map(str, (n, *s["wash"], *s["ink"], s["strong"], s["hatch"], s["line"]))))
    path.write_text("\n".join(rows) + "\n")


def entry(name):
    """What a creature's file says of it, with what is usual filled in."""
    return {"clips": {}, "yaw": 30.0, "raised": 8.0, "room": (5, 5, 5), "hand": [], "boss": False, "stuffs": {}, **bestiary.creature(name)}


def pose(it, clip, i):
    """The changes that frame `i` of a clip makes. Without clips a creature only stands."""
    fn = it["clips"].get(clip)
    if fn is None and clip != "idle":
        sys.exit(f"no clip {clip}")
    return fn(i) if fn else {}


def args_of(hand):
    """Of an option given twice the last counts."""
    last, i = {}, 0
    while i < len(hand):
        value = i + 1 < len(hand) and not str(hand[i + 1]).startswith("--")
        last[hand[i]] = [hand[i + 1]] if value else []
        i += 1 + value
    return [str(q) for k, w in last.items() for q in (k, *w)]


def draw(name, program, folder, draft=False, clip="idle", frame=0, side=SIDE, queue=None):
    """Draws a creature in one pose and returns the picture."""
    it = entry(name)
    rest = it["make"](**pose(it, "idle", 0))
    now = rest if (clip, frame) == ("idle", 0) else it["make"](**pose(it, clip, frame))
    at = folder / f"{name}_{clip}_{frame:02d}_{side}"
    stuffs = {**STUFFS, **it["stuffs"]}
    now.write(at, stuffs, yaw=it["yaw"], raised=it["raised"], room=it["room"], zoom=it.get("zoom"), px=side, foot=FOOT, rest=rest)
    palette(at / "palette.tsv", stuffs)
    # The hand keeps its size on the creature, however large the sheet.
    hand = args_of([*HAND, *it["hand"], *(["--fine", 2] if draft else [])])
    done = subprocess.run([*(queue or []), str(program), str(at), "foe", str(at / "palette.tsv"), str(at / "out.png"), *hand], capture_output=True, text=True)
    if done.returncode or not (at / "out.png").exists():
        sys.exit(f"{name}, {clip} {frame}: {done.stderr.strip()[-600:]}")
    im = Image.open(at / "out.png").convert("RGBA")
    im.load()
    return im


def hall():
    """The backdrop of the fight: the newest there is."""
    for path in (HALL, ROOT / "resources" / "props" / "arena.webp"):
        if path.exists():
            return Image.open(path).convert("RGBA")
    sys.exit("no backdrop found")


def look(im, name, k=2):
    """The creature in the hall beside a hero, `k` dots to a point, as the app shows them; its black shape; and all of it large."""
    boss = entry(name)["boss"]
    a = hall().resize((344 * k, 268 * k), Image.LANCZOS)
    hero = Image.frombytes("RGBA", (260, 320), (ROOT / "resources" / "sprites" / "idle_00.rgba").read_bytes())
    tall = 226 * k
    hero = hero.resize((tall * 260 // 320, tall), Image.LANCZOS)
    a.alpha_composite(hero, (98 * k - hero.width // 2, 252 * k - tall))
    s = (182 if boss else 160) * k
    foe = im.resize((s, s), Image.LANCZOS)
    a.alpha_composite(foe, (250 * k - s // 2, 252 * k - s))
    big = im.resize((576, 576), Image.LANCZOS)
    out = Image.new("RGB", (576 + 344 * k + 20, max(576, 268 * k) + 180), (226, 218, 200))
    ground = Image.new("RGBA", big.size, (62, 54, 66, 255))
    ground.alpha_composite(big)
    out.paste(ground.convert("RGB"), (0, 0))
    out.paste(a.convert("RGB"), (590, 0))
    shape = Image.new("RGBA", im.size, (10, 8, 8, 255))
    shape.putalpha(im.getchannel("A"))
    shape = shape.resize((160, 160), Image.LANCZOS)
    out.paste(shape, (20, 586), shape)
    small = a.resize((344, 268), Image.LANCZOS).convert("RGB")
    out.paste(small.crop((160, 88, 344, 268)), (220, 580))
    return out


def strip(ims, wide=6, side=300):
    """Frames of a clip beside each other, on the part of the hall that is behind an enemy."""
    ground = hall().resize((688, 536), Image.LANCZOS).crop((340, 184, 660, 504)).resize((side, side), Image.LANCZOS)
    out = Image.new("RGB", (wide * side, -(-len(ims) // wide) * side))
    for i, im in enumerate(ims):
        cell = ground.copy()
        cell.alpha_composite(im.resize((side, side), Image.LANCZOS))
        out.paste(cell.convert("RGB"), (i % wide * side, i // wide * side))
    return out


def check(name, clips):
    """Whether every pose is made of the same solids, whether clips begin and end where they should, and whether feet stay on the sheet."""
    it = entry(name)
    rest = it["make"](**pose(it, "idle", 0))
    p0 = rest.mesh()[0]
    view, clip_ = rest.camera(it["yaw"], it["raised"], SIDE, FOOT, it["room"], it.get("zoom"))
    from kit import apply, turn
    good = True
    for clip in clips:
        n = CLIPS[clip][0]
        past = {}
        for i in range(n):
            f = it["make"](**pose(it, clip, i))
            f.anchors(rest)
            p = f.mesh()[0]
            q = apply(clip_ @ view, apply(turn("z", it["yaw"]), p))
            for side, far in (("left", -q[:, 0].min()), ("right", q[:, 0].max()), ("below", -q[:, 1].min()), ("above", q[:, 1].max())):
                out = (float(far) - 1.0) * SIDE / 2
                if out > past.get(side, (0.5, 0))[0]:
                    past[side] = out, i
            if i == 0 and clip != "idle" and np.abs(p - p0).max() > 1e-6:
                print(f"{name} {clip}: frame 0 is {np.abs(p - p0).max():.4f} away from idle 0")
                good = False
            if i == n - 1 and clip in ("hit", "strike") and np.abs(p - p0).max() > 1e-6:
                print(f"{name} {clip}: the last frame is {np.abs(p - p0).max():.4f} away from idle 0")
        print(f"{name} {clip}: {n} frames, " + ("; ".join(f"{out:.0f} dots of 576 past the sheet {side} in frame {i}" for side, (out, i) in past.items()) or "all inside the sheet"))
    return good


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", metavar="name", help=", ".join(bestiary.MODULES))
    ap.add_argument("--clip", nargs="+", choices=CLIPS, default=[])
    ap.add_argument("--frame", type=int, nargs="+", help="only these frames, as PNG")
    ap.add_argument("--look", action="store_true", help="look_<name>.jpg: in the hall beside a hero, at the size the app shows")
    ap.add_argument("--strip", action="store_true", help="strip_<name>_<clip>.jpg: the frames beside each other")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--draft", action="store_true", help="quick and rough")
    ap.add_argument("--missing", action="store_true", help="only pictures that are not there yet, or are empty")
    ap.add_argument("--out", type=pathlib.Path, default=BUILD / "foes")
    ap.add_argument("--program", type=pathlib.Path, default=BUILD / "ink")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--queue", help="a command that every drawing is started through, such as 'python3 slot.py'")
    args = ap.parse_args()
    if unknown := set(args.names) - set(bestiary.MODULES):
        ap.error(f"no enemy called {', '.join(sorted(unknown))}")
    names = args.names or list(bestiary.MODULES)
    if args.check:
        sys.exit(not all([check(n, args.clip or list(entry(n)["clips"])) for n in names]))
    args.program = args.program.resolve()
    if not args.program.exists():
        subprocess.run([HERE.parent / "build.sh", args.program], check=True)
    args.out.mkdir(parents=True, exist_ok=True)
    queue = args.queue.split() if args.queue else None

    def one(job):
        name, clip, i = job
        with tempfile.TemporaryDirectory() as folder:
            im = draw(name, args.program, pathlib.Path(folder), args.draft, clip or "idle", i, MOVING if clip else SIDE, queue)
        if args.strip:
            return im
        if args.look:
            path = args.out / (f"look_{name}_{clip}_{i:02d}.jpg" if clip else f"look_{name}.jpg")
            look(im, name).save(path, quality=90)
        elif clip and args.frame is not None:
            path = args.out / f"foe_{name}_{clip}_{i:02d}.png"
            im.save(path)
        else:
            path = args.out / (f"foe_{name}_{clip}_{i:02d}.webp" if clip else f"foe_{name}.webp")
            # Whoever looks meanwhile, or stops this, never finds half a picture
            part = path.with_suffix(f".{os.getpid()}.part")
            im.save(part, format="WEBP", quality=90, method=6, exact=True)
            part.replace(path)
        return path

    jobs = [(n, c, i) for n in names for c in args.clip for i in (args.frame if args.frame is not None else range(CLIPS[c][0]))] or [(n, None, 0) for n in names]
    if args.missing:
        there = lambda q: q.exists() and q.stat().st_size > 0
        jobs = [(n, c, i) for n, c, i in jobs if not there(args.out / (f"foe_{n}_{c}_{i:02d}.webp" if c else f"foe_{n}.webp"))]
    with ThreadPoolExecutor(args.jobs) as pool:
        if args.strip:
            done = list(zip(jobs, pool.map(one, jobs)))
            for name, clip in dict.fromkeys(j[:2] for j in jobs):
                path = args.out / f"strip_{name}_{clip}.jpg"
                strip([im for j, im in done if j[:2] == (name, clip)]).save(path, quality=88)
                print(path)
            return
        for path in pool.map(one, jobs):
            print(path, f"{path.stat().st_size // 1024} KB", flush=True)


if __name__ == "__main__":
    main()
