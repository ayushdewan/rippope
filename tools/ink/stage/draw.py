#!/usr/bin/env python3
"""Draws what stands behind the fights in ink and wash: the hall, a second one with the works around it, the fire of its sconces and the
treasure of a won fight.

    uv run --with pillow --with numpy --with "shapely>=2.1" tools/ink/stage/draw.py [--out DIR] [--sheet FILE] [--program FILE] [--only hall,works,flames,chests] [--queue COMMAND]

It models the scenes, draws them with the program of tools/ink (built if it is not there) and writes arena.webp, arena_works.webp,
flame00.webp to flame15.webp, chest.webp and chest_grand.webp, under the names and in the sizes of resources/props, into build/ink/stage
or --out. arena_works.webp is the alternative to arena.webp and has to be renamed to be used. --sheet also puts them together with
figures as the game does, beside the hall in resources/props. --queue is put before every call of the program.
"""
import argparse
import pathlib
import shlex
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from PIL import Image, ImageDraw

import chest
import flames
import hall
import mock
import palettes

ROOT = HERE.parents[2]
# The lines of all of them are equally wide on the screen, so --pen follows the width of the picture.
# The hall is a night picture whose lamps are its two sconces. The passage behind the arch counts as the back of a room.
HALL = ["--night", "--only", "Hall", "--no-leaves", "--room", 0.01, "--house", "-1.3,0.3,1.3,3.2,0.8", "--airy", "Vault,Rib,Side,Sconce,Coals,Moss,Works",
        "--pen", 3.0, "--open", 1.5, "--bold", 1.8, "--moon", "0,-0.85,0.40", "--sun", "-0.3,-0.8,0.5", "--glow", 4.4, "--earth", "wall,arch,pillar", "--fine", 3, "--soft", 4]
# `--stars none` gives every sheet of the fire the ink of its own color.
FIRE = ["--night", "--room", 0.01, "--no-leaves", "--clear", "--stars", "none", "--pen", 28, "--bold", 1.35, "--fine", 4, "--soft", 4]
CHEST = ["--no-leaves", "--clear", "--bold", 1.5, "--open", 1.2, "--stray", 0.6, "--fine", 4, "--soft", 4]


def draw(args, scene, view, options, night=True):
    png = scene / f"{view}.png"
    colors = ["dark.tsv" if night else "lit.tsv"]
    more = ["--lamplit", scene / "lit.tsv"] if night else []
    done = subprocess.run([str(v) for v in [*shlex.split(args.queue), args.program, scene, view, scene / colors[0], png, *options, *more]], capture_output=True, text=True)
    if done.returncode or not png.exists():
        sys.exit(f"{view}: {done.stderr.strip().splitlines()[-1] if done.stderr.strip() else 'the program stopped'}")
    return Image.open(png).convert("RGBA")


def pack(image, path):
    """The settings of the shipped art. `exact` keeps the color under clear pixels, which the game mixes into the edge."""
    image.save(path, format="WEBP", quality=92, method=6, exact=True)
    print(f"{path}, {image.width} x {image.height}, {path.stat().st_size / 1000:.0f} kB", flush=True)


def sheet(out, path):
    """The halls as they are seen in the game: as shipped, and the two drawn ones, at rest, in a fight and after a win."""
    props = ROOT / "resources" / "props"
    old = [Image.open(props / f"flame{i:02d}.webp") for i in (0, 6)]
    new = [Image.open(out / f"flame{i:02d}.webp") for i in (0, 6)]
    rows = []
    for title, at, fire, art in (("as shipped", props / "arena.webp", old, props), ("arena.webp", out / "arena.webp", new, out), ("arena_works.webp", out / "arena_works.webp", new, out)):
        picture = Image.open(at)
        rows.append([(title, picture.convert("RGB").resize((688, 536), Image.LANCZOS)),
                     ("at rest", mock.staged(picture, fire)),
                     ("in a fight", mock.staged(picture, fire, fight=True)),
                     ("won", mock.staged(picture, fire, foe=None, chest=(Image.open(art / ("chest.webp" if title != "arena_works.webp" else "chest_grand.webp")), title == "arena_works.webp")))])
    gap, head = 14, 26
    page = Image.new("RGB", (4 * 688 + 5 * gap, 3 * (536 + head) + gap * 4 + 130 + head), (24, 24, 28))
    pen = ImageDraw.Draw(page)
    for j, row in enumerate(rows):
        for i, (title, picture) in enumerate(row):
            x, y = gap + i * (688 + gap), gap + j * (536 + head + gap)
            pen.text((x, y + 6), title, fill=(200, 196, 188))
            page.paste(picture, (x, y + head))
    y = gap + 3 * (536 + head + gap)
    pen.text((gap, y + 6), "the sixteen frames of the fire", fill=(200, 196, 188))
    for i in range(flames.FRAMES):
        f = Image.open(out / f"flame{i:02d}.webp").convert("RGBA")
        page.paste(f, (gap + i * 110, y + head), f)
    page.save(path, quality=90)
    print(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "build" / "ink" / "stage")
    ap.add_argument("--sheet", type=pathlib.Path)
    ap.add_argument("--program", type=pathlib.Path, default=ROOT / "build" / "ink" / "ink")
    ap.add_argument("--only", default="hall,works,flames,chests")
    ap.add_argument("--queue", default="")
    args = ap.parse_args()
    args.program = args.program.resolve()
    if not args.program.exists():
        subprocess.run([HERE.parent / "build.sh", args.program], check=True)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    only = args.only.split(",")
    with tempfile.TemporaryDirectory(dir=out) as folder:
        folder = pathlib.Path(folder)
        if "hall" in only or "works" in only:
            for name, works in (("hall", False), ("works", True)):
                if name in only:
                    hall.write(folder / name, works)
                    palettes.write(folder / name)
                    pack(draw(args, folder / name, "hall", HALL).convert("RGB"), out / ("arena_works.webp" if works else "arena.webp"))
        if "flames" in only:
            flames.write(folder / "fire")
            palettes.write(folder / "fire")
            for i in range(flames.FRAMES):
                pack(draw(args, folder / "fire", f"flame{i:02d}", FIRE), out / f"flame{i:02d}.webp")
        if "chests" in only:
            for name, (width, *_) in chest.KINDS.items():
                chest.write(folder / name, name)
                palettes.write(folder / name)
                pack(chest.with_shadow(draw(args, folder / name, name, [*CHEST, "--pen", round(2015 / width, 2)], night=False), name), out / f"{name}.webp")
    if args.sheet:
        sheet(out, args.sheet)


if __name__ == "__main__":
    main()
