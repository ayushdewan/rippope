#!/usr/bin/env python3
"""Draws every picture that the game has in ink and wash, by day and by night.

    uv run --with pillow tools/ink/draw.py [picture ...] [--day | --night] [--large] [--out DIR] [--scenes DIR] [--program FILE] [--png]

A picture is one of those in PICTURES below, such as london_atlas; without any, all are drawn. They are written to
build/ink/pictures as `<picture>.webp` and `<picture>_night.webp`, the names under which the game loads them. --large draws only the
pictures that also come at twice the size, into `2x` there. --png keeps lossless copies beside them.

Needs the exported scenes in build/ink/scenes (see README.md). The program is built if it is not there.
"""
import argparse
import pathlib
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
BUILD = HERE.parent.parent / "build" / "ink"

LANDMARKS = ("RH_Mini,CM_Mills,LDN_Shutterglass,CM_BigBen,LDN_Railworks,Cons_,Vaults_,ObsMint_,LDN_Press,LDN_Telegraph,"
             "LDN_FA_Foundry,LDN_FA_Citadel,Arena")
LONDON = ["--stars", LANDMARKS, "--crowd", "--marks", 1, "--soft", 8, "--haze", "38,75", "--floor", 0.15,
          "--glow", 0.31775016, "--shine", "BigBen_paper", "--windows", "RH_Mini_glass,LDN_Shutterglass_glass,Cons_Fine_glass"]
# Buildings cut open: --indoor names the lamps of their rooms, and people are 1.35 tall in both.
CUT = ["--fine", 3, "--no-leaves", "--people", 1.35, "--vary", 0.5, "--earth", "earth,clay,gravel,DeepCrypt", "--indoor", "2,3,4"]
ARENA = [*CUT, "--clear", "--pen", 1.2, "--open", 1.6, "--bold", 1.9, "--stray", 1.7, "--print", "_txt,Fine_coal",
         "--airy", "ArenaDome", "--room", 1.5, "--glow", 2.3222222]
REDHOOK = [*CUT, "--print", "_txt", "--house", "-6,-7.1,6,2.6,2.0", "--brick", "Brick,#7E4C3C,#8E4B3C,#A5483A",
           "--sun", "-0.45,-0.85,0.42", "--moon", "-0.6,-0.25,0.62", "--room", "0.7,1.1", "--glow", 3.4, "--shine", "Rooftop_paper"]


@dataclass
class Picture:
    scene: str
    options: list
    # Rows that this scene has apart from the common palettes, in palettes/<rows>_day.tsv and _night.tsv.
    rows: str = ""
    # More options for the same drawing at twice the size.
    large: list = field(default_factory=list)


# --pen keeps the hand the same in all plates of Red Hook, which show it at different sizes. A floor is cut by the shell in front of
# it; the lift is drawn alone and whole, because the game lays it over the shell.
PICTURES = {
    "london_atlas": Picture("london", LONDON, large=["--size", 2, "--fine", 1]),
    "cutaway_arena": Picture("amphitheatre", ARENA, "amphitheatre"),
    "cutaway_shell": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_Shell", "--pen", 1.25, "--empty", "-0.3,-2.0,-5.45,5.72", "--keep", "Shaft"], "redhook"),
    "cutaway_z0": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_Floor_Z0", "--hold", "RH_Shell", "--pen", 1.754], "redhook"),
    "cutaway_b01": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_Basement_Z1", "--hold", "RH_Shell", "--pen", 1.754], "redhook"),
    "cutaway_lift": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_LiftCage", "--pen", 10], "redhook"),
}


def palette(treatment, rows, time):
    return ",".join(str(HERE / "palettes" / f"{name}.tsv") for name in [treatment, *([f"{rows}_{time}"] if rows else [])])


def draw(name, time, args, folder, more=()):
    """Draws one picture and returns it as a PNG."""
    p = PICTURES[name]
    day = palette("inkwash", p.rows, "day")
    # A night picture takes the options of the day's, so that their lines fall on the same places.
    options = [*p.options, *(["--night", "--lamplit", day] if time == "night" and p.rows else ["--night"] if time == "night" else []), *more]
    png = folder / (name + ("_night" if time == "night" else "") + ".png")
    colors = day if time == "day" else palette("inknight", p.rows, "night")
    done = subprocess.run([str(v) for v in [args.program, args.scenes / p.scene, name, colors, png, *options]], capture_output=True, text=True)
    if done.returncode or not png.exists():
        sys.exit(f"{name} by {time}: {done.stderr.strip().splitlines()[-1] if done.stderr.strip() else 'the program stopped'}")
    return png


def pack(png, webp):
    """The settings of the shipped art. `exact` keeps the color under clear pixels, which the game mixes into the edge."""
    Image.open(png).save(webp, format="WEBP", quality=92, method=6, exact=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pictures", nargs="*", metavar="picture", help=", ".join(PICTURES))
    ap.add_argument("--day", action="store_true", help="only by day")
    ap.add_argument("--night", action="store_true", help="only by night")
    ap.add_argument("--large", action="store_true")
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--out", type=pathlib.Path, default=BUILD / "pictures")
    ap.add_argument("--scenes", type=pathlib.Path, default=BUILD / "scenes")
    ap.add_argument("--program", type=pathlib.Path, default=BUILD / "ink")
    args = ap.parse_args()
    if unknown := set(args.pictures) - set(PICTURES):
        ap.error(f"no picture called {', '.join(sorted(unknown))}")
    args.program = args.program.resolve()
    if not args.program.exists():
        subprocess.run([HERE / "build.sh", args.program], check=True)
    out = args.out / "2x" if args.large else args.out
    out.mkdir(parents=True, exist_ok=True)
    for name in args.pictures or PICTURES:
        more = PICTURES[name].large if args.large else []
        if args.large and not more:
            continue
        for time in ("day", "night"):
            if args.day != args.night and not getattr(args, time):
                continue
            with tempfile.TemporaryDirectory(dir=out) as folder:
                png = draw(name, time, args, pathlib.Path(folder), more)
                webp = out / f"{png.stem}.webp"
                pack(png, webp)
                if args.png:
                    png.replace(out / png.name)
            print(f"{webp}, {webp.stat().st_size / 1e6:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
