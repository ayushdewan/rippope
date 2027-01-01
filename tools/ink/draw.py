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
    # Rows that this scene has apart from the common palettes, in palettes/<rows>_day.tsv and _night.tsv. Of several, the later count.
    rows: tuple = ()
    # More options for the same drawing at twice the size.
    large: list = field(default_factory=list)
    # The same scene with solid panes, for a glasshouse: they are laid thinly where one looks through it at nothing.
    glass: str = ""


# --pen keeps the hand the same in all plates of Red Hook, which show it at different sizes. A floor is cut by the shell in front of
# it; the lift is drawn alone and whole, because the game lays it over the shell.
PICTURES = {
    "london_atlas": Picture("london", LONDON, large=["--size", 2, "--fine", 1]),
    "cutaway_arena": Picture("amphitheatre", ARENA, ("amphitheatre",)),
    "cutaway_shell": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_Shell", "--pen", 1.25, "--empty", "-0.3,-2.0,-5.45,5.72", "--keep", "Shaft"], ("redhook",)),
    "cutaway_z0": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_Floor_Z0", "--hold", "RH_Shell", "--pen", 1.754], ("redhook",)),
    "cutaway_b01": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_Basement_Z1", "--hold", "RH_Shell", "--pen", 1.754], ("redhook",)),
    "cutaway_lift": Picture("redhook", [*REDHOOK, "--clear", "--only", "RH_LiftCage", "--pen", 10], ("redhook",)),
}


def basement(tag, rows=(), **changed):
    """One of the floors below b01, drawn like it but for the options in `changed`."""
    options = [*REDHOOK, "--clear", "--only", "RH_Basement_Z1", "--hold", "RH_Shell", "--pen", 1.754]
    # What is brick in the rest of the house is paint on some of their machines.
    for name, value in {"brick": "Brick", **changed}.items():
        options[options.index("--" + name) + 1] = value
    return Picture(tag, options, ("redhook", *rows))


# These have a row of gaslights of their own under the ceiling, lamp 5 of their scenes. With it the others may burn lower.
GASLIT = {"indoor": "2,3,4,5", "room": "0.7,0.8"}


PICTURES |= {
    "cutaway_b02": basement("b02", rows=("b02",)),
    "cutaway_b03": basement("b03", rows=("b03",)),
    "cutaway_b04": basement("b04", rows=("b04",)),
    "cutaway_b05": basement("b05", rows=("b05",), **GASLIT),
    "cutaway_b06": basement("b06", rows=("b06",), brick="RedBrick", **GASLIT),
    "cutaway_b07": basement("b07", **GASLIT),
    "cutaway_b08": basement("b08", rows=("b08",), **GASLIT),
    "cutaway_b09": basement("b09", rows=("b09",), **GASLIT),
    "cutaway_b10": basement("b10", rows=("b10",), **GASLIT),
}


def district(plate, *more, rows=(), glass="", **changed):
    """One of the fourteen buildings of the other districts, which are as wide and as high as Red Hook."""
    options = [*REDHOOK, "--clear", "--pen", 1.25, *more]
    options[options.index("--shine") + 1] = "_dial"
    for name, value in changed.items():
        options[options.index("--" + name) + 1] = value
    return Picture(plate, options, ("redhook", "districts", *rows), glass=glass)


PICTURES |= {
    "cutaway_ch01": district("ch01"),
    "cutaway_ch02": district("ch02"),
    "cutaway_ch03": district("ch03", rows=("ch03",), shine="_opal"),
    "cutaway_ch04": district("ch04", rows=("ch04",)),
    "cutaway_ch05": district("ch05", rows=("ch05",), glass="ch05_glass"),
    "cutaway_ch06": district("ch06"),
    "cutaway_ch07": district("ch07"),
    "cutaway_ch08": district("ch08"),
    "cutaway_ch09": district("ch09", rows=("ch09",)),
    "cutaway_ch10": district("ch10"),
    "cutaway_ch11": district("ch11", rows=("ch11",)),
    "cutaway_ch12": district("ch12"),
    "cutaway_ch13": district("ch13", rows=("ch13",)),
    "cutaway_ch14": district("ch14", rows=("ch14",)),
}


def palette(treatment, rows, time):
    return ",".join(str(HERE / "palettes" / f"{name}.tsv") for name in [treatment, *(f"{r}_{time}" for r in rows)])


GLASS = 0.34  # how much of a pane is seen


def draw(name, time, args, folder, more=()):
    """Draws one picture and returns it as a PNG."""
    p = PICTURES[name]
    png = folder / (name + ("_night" if time == "night" else "") + ".png")
    run(p, p.scene, name, time, args, png, more)
    if p.glass:
        panes = folder / "panes.png"
        run(p, p.glass, name, time, args, panes, more)
        near, far = Image.open(png), Image.open(panes)
        far.putalpha(far.getchannel("A").point(lambda a: round(a * GLASS)))
        far.alpha_composite(near)
        far.save(png)
    return png


def run(p, scene, name, time, args, png, more):
    day = palette("inkwash", p.rows, "day")
    # A night picture takes the options of the day's, so that their lines fall on the same places.
    options = [*p.options, *(["--night", "--lamplit", day] if time == "night" and p.rows else ["--night"] if time == "night" else []), *more]
    colors = day if time == "day" else palette("inknight", p.rows, "night")
    done = subprocess.run([str(v) for v in [args.program, args.scenes / scene, name, colors, png, *options]], capture_output=True, text=True)
    if done.returncode or not png.exists():
        sys.exit(f"{name} by {time}: {done.stderr.strip().splitlines()[-1] if done.stderr.strip() else 'the program stopped'}")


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
