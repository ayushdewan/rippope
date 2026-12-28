#!/usr/bin/env python3
"""Quick look at one plate, safe to run from several shells at once (at most `SLOTS` Blenders run together).

    python3 tools/blender/preview.py b06 out.png                 a Red Hook basement in its slot, shell included
    python3 tools/blender/preview.py ch04 out.png                a whole district cutaway
    python3 tools/blender/preview.py arena out.png               the duelling amphitheatre
    python3 tools/blender/preview.py ch04 out.png --floor 1      close-up of one bay, as the app's zoom shows it
    python3 tools/blender/preview.py z0 out.png                  the loom floor
    python3 tools/blender/preview.py shell out.png               the empty Red Hook shell with its lift
    python3 tools/blender/preview.py kit out.png                 every prop of victorian_kit.py
    python3 tools/blender/preview.py london out.png              the whole atlas
    python3 tools/blender/preview.py london out.png --district 4 close-up of one landmark with its surroundings (13: the arena)
    python3 tools/blender/preview.py london out.png --only city_base,redhook_mini   build just these modules

`--final` renders at full quality. Never writes to `resources/`.
"""
import argparse
import fcntl
import os
import pathlib
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
UV = str(pathlib.Path.home() / ".local/bin/uv")
SLOTS = 2  # more only makes each one slower: they share one GPU


def wait_for_slot():
    lock_dir = pathlib.Path(tempfile.gettempdir()) / "rippope_blender_slots"
    lock_dir.mkdir(exist_ok=True)
    while True:
        for i in range(SLOTS):
            f = open(lock_dir / f"slot{i}", "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except OSError:
                f.close()
        time.sleep(0.5)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plate")
    ap.add_argument("out")
    ap.add_argument("--floor", type=int)
    ap.add_argument("--district", type=int)
    ap.add_argument("--only", default="")
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    if "resources" in out.parts:
        sys.exit("previews must not go into resources/")
    raw = out.with_suffix(".raw.png")
    raw.unlink(missing_ok=True)
    env = {**os.environ, "PV_PLATE": a.plate, "PV_OUT": str(raw), "PV_FLOOR": "" if a.floor is None else str(a.floor),
           "PV_DISTRICT": "" if a.district is None else str(a.district), "PV_ONLY": a.only, "PV_FINAL": "1" if a.final else ""}
    slot = wait_for_slot()
    t = time.time()
    run = subprocess.run([BLENDER, "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(HERE / "_preview_scene.py")], env=env, capture_output=True, text=True)
    slot.close()
    if not raw.exists() or run.returncode != 0:
        lines = (run.stdout + run.stderr).splitlines()
        at = next((i for i, l in enumerate(lines) if "Traceback" in l), max(0, len(lines) - 25))
        print("\n".join(lines[at:at + 40]))
        sys.exit("render failed")
    print(next((l for l in run.stdout.splitlines() if l.startswith("PV ")), "PV"), f"render {time.time() - t:.0f}s")
    mode = "london" if a.plate == "london" and a.district is None else ("cutaway_opaque" if a.plate == "london" else "cutaway_alpha")
    subprocess.run([UV, "run", "-q", "--with", "pillow", "--with", "numpy", "python3", str(HERE / "engraving_postpass.py"), str(raw), str(out), mode], check=True, stdout=subprocess.DEVNULL)
    if mode == "cutaway_alpha":
        flat = "import sys; from PIL import Image; a = Image.open(sys.argv[1]).convert('RGBA'); b = Image.new('RGBA', a.size, (232, 220, 197, 255)); b.alpha_composite(a); b.convert('RGB').save(sys.argv[1])"
        subprocess.run([UV, "run", "-q", "--with", "pillow", "python3", "-c", flat, str(out)], check=True)
    raw.unlink()
    print(out)


if __name__ == "__main__":
    main()
