#!/usr/bin/env python3
"""Turns the lists of the machines' creatures into the table that the app reads. Needs nothing but Python.

usage: foe_table.py <foes.tsv>... [--repo <repository>] [--art <folder>]
  writes app/rippope/foe_designs.blood in the repository, by default the one this file is in
  --art says which pictures are missing, empty or not complete in that folder, and changes nothing about the table

A list is tab separated with one header line: machine, file, title, boss_file, and if you like boss_title and hit_dx.
  machine    as in app/rippope/machine_names.blood
  file       the picture is foe_<file>.webp
  title      read after "The"
  boss_file  the picture for the last room of a floor, foe_<boss_file>.webp; may be empty
  boss_title  what the creature in boss_file is called; empty means the same as title
  hit_dx     how far right of the middle of the picture in file blows land, in points (the picture is 160 wide); empty means 0
Blank lines and lines that begin with # are skipped.
"""
import argparse
import collections
import pathlib
import re
import sys

# The frames of a creature's clips, as in app/rippope/foes.blood.
CLIPS = {"idle": 24, "hit": 8, "strike": 14, "fall": 16}
COLUMNS = ["machine", "file", "title", "boss_file", "boss_title", "hit_dx"]


def read(tsv, machines, taken):
    """The rows of one list. Says everything that is wrong with it and quits if there is anything."""
    lines = [(n, line) for n, line in enumerate(tsv.read_text().splitlines(), 1) if line.strip() and not line.startswith("#")]
    if not lines or lines[0][1].rstrip().split("\t") not in (COLUMNS, COLUMNS[:5], COLUMNS[:4]):
        sys.exit(f"{tsv}: the first line has to be {' <tab> '.join(COLUMNS)}, with or without the last two")
    rows, wrong = [], []
    for n, line in lines[1:]:
        # The empty ones at the end may have been left off.
        cells = [c.strip() for c in line.split("\t")]
        if len(cells) > len(COLUMNS):
            wrong.append(f"line {n}: {len(cells)} columns, which is more than there are")
            continue
        machine, file, title, boss, boss_title, hit = cells + [""] * (len(COLUMNS) - len(cells))
        if machine not in machines:
            wrong.append(f"line {n}: there is no machine called {machine!r}")
        if boss_title and not boss:
            wrong.append(f"line {n}: {boss_title!r} is the title of a boss without a file")
        for name in (title, boss_title or title):
            if not name or name.lower().startswith("the "):
                wrong.append(f"line {n}: {name!r} does not read well after \"The\"")
        for name in filter(None, [file, boss]):
            if not re.fullmatch(r"[a-z0-9_]+", name):
                wrong.append(f"line {n}: {name!r} should be small letters, digits and _, without foe_ or .webp")
            if name in taken:
                wrong.append(f"line {n}: {name!r} is one of the nine older creatures")
        if not re.fullmatch(r"(-?\d+(\.\d+)?)?", hit) or abs(float(hit or 0)) > 80:
            wrong.append(f"line {n}: hit_dx is {hit!r} and should be a number from -80 to 80")
            hit = ""
        if not file:
            wrong.append(f"line {n}: no file")
        rows.append((machine, file, title, boss, boss_title or title, float(hit or 0)))
    if wrong:
        sys.exit("\n".join(f"{tsv}: {w}" for w in dict.fromkeys(wrong)))
    return rows


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$") + '"'


def check_art(folder, names):
    for name in names:
        have = {p.name for p in folder.glob(f"foe_{name}*.webp") if p.stat().st_size > 0}
        empty = [p.name for p in folder.glob(f"foe_{name}*.webp") if p.stat().st_size == 0]
        said = [] if f"foe_{name}.webp" in have else ["no still picture, so the older creature stays"]
        for clip, n in CLIPS.items():
            there = sum(f"foe_{name}_{clip}_{i:02}.webp" in have for i in range(n))
            if there < n:
                said.append(f"{clip} has {there} of {n} frames and is left out" + (", and so is every other clip" if clip == "idle" else ""))
        if empty:
            said.append(f"{len(empty)} empty files, such as {min(empty)}")
        print(f"  {name}: {'; '.join(said) or 'complete'}")


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("lists", nargs="+", type=pathlib.Path)
    args.add_argument("--repo", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent.parent)
    args.add_argument("--art", type=pathlib.Path)
    args = args.parse_args()
    app = args.repo / "app/rippope"
    machines = re.findall(r'"([^"]+)"', (app / "machine_names.blood").read_text().split("] = [")[1].split("\n]")[0])
    # Eight to a floor, and the eighth holds the last room.
    last = set(machines[7::8])
    older = (app / "foes.blood").read_text().split("priv fn FoeKind.file")[1].split("\n}")[0]
    taken = set(re.findall(r'=> "([^"]+)"', older))
    rows = sorted(row for tsv in args.lists for row in read(tsv, set(machines), taken))
    twice = [m for m, count in collections.Counter(r[0] for r in rows).items() if count > 1]
    if twice:
        sys.exit("\n".join(f"{m!r} is listed more than once" for m in twice))
    table = "".join(
        f"    FoeDesign {{ machine: {quoted(m)}, file: {quoted(f)}, title: {quoted(t)}, boss_file: {quoted(b)}, boss_title: {quoted(bt)}, hit_dx: {hit} }},\n" for m, f, t, b, bt, hit in rows)
    (app / "foe_designs.blood").write_text(
        "/// Which creature lives in which machine. `foe_table.py` writes this from `foes.tsv`, so change it there.\n"
        "namespace rippope\n\n"
        f"const FOE_DESIGNS: [FoeDesign; {len(rows)}] = [\n{table}]\n")
    print(f"{len(rows)} machines have a creature of their own, {len(set(machines)) - len(rows)} do not")
    for m, _, _, boss, *_ in rows:
        if boss and m not in last:
            print(f"careful: {boss} is never seen, because {m} does not hold the last room of any floor. Give it to the machine that does.")
    if args.art:
        check_art(args.art, sorted({name for r in rows for name in (r[1], r[3]) if name}))


if __name__ == "__main__":
    main()
