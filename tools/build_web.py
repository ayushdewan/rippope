#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["brotli", "fonttools", "pillow"]
# ///
"""Builds the browser version into build/web, a folder any static web server can serve.

Needs what the desktop build needs, wasm-ld (`brew install lld`) and uv.
"""
import concurrent.futures
import hashlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import urllib.request

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "resources"
INK = ROOT / "tools" / "ink"
OUT = ROOT / "build" / "web"
# The sizes of sprites that are bare RGBA. Those that are WebP say it themselves.
SPRITE, FOE = (260, 320), (288, 288)
# WebP quality in the page. The drawn figures are smaller there than in the repository, where the desktop app reads them. Their
# ink lines bear a lower quality better than fewer pixels, which would save less.
RGBA_QUALITY, FOE_QUALITY, HERO_QUALITY = 92, 75, 85

# macOS comes with these two. Everyone else gets them from here, under the SIL Open Font License.
GOOGLE_FONTS = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
STIX = {
    "STIXTwoMath": ("stixtwomath/STIXTwoMath-Regular.ttf", "562551b15b836e6e01d1b7350909baf3c8c8d83260c1190fbf4544333e6936de"),
    "STIXTwoTextItalic": ("stixtwotext/STIXTwoText-Italic%5Bwght%5D.ttf", "88c0e2e316eaff56eddc9e51e4850317e2a1e490bbf758b2dec4793aedba9c74"),
    "OFL": ("stixtwotext/OFL.txt", "62c0967a997b9691326d35b1f90baf085a557327b711618bc4161325ce1bb1b2"),
}
# Letters, Greek, punctuation, super- and subscripts, arrows and mathematical symbols.
MATH_RANGES = [(0x20, 0x250), (0x2B0, 0x400), (0x2000, 0x2400), (0x25A0, 0x2600), (0x27C0, 0x2B00), (0x1D400, 0x1D800)]


def fetched(name):
    path, sha = STIX[name]
    kept = ROOT / "build" / "fonts" / pathlib.Path(path).name
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(GOOGLE_FONTS + path) as r:
            kept.write_bytes(r.read())
    data = kept.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise SystemExit(f"{kept} is not the file this was written for: {hashlib.sha256(data).hexdigest()}")
    return data


def save_font(font, name, unicodes=None, without=()):
    options = subset.Options(flavor="woff2", layout_features=["*"], notdef_outline=True, name_IDs=["*"])
    font.flavor = "woff2"
    if unicodes or without:
        if without:
            found = {r.FeatureTag for t in ("GSUB", "GPOS") if t in font for r in font[t].table.FeatureList.FeatureRecord}
            options.layout_features = sorted(found - set(without))
        cutter = subset.Subsetter(options)
        cutter.populate(unicodes=unicodes or font.getBestCmap().keys())
        cutter.subset(font)
    font.save(OUT / "fonts" / f"{name}.woff2")


def lining(font):
    """Makes the figures that `lnum` picks the usual ones, since a canvas cannot ask for a feature."""
    gsub = font["GSUB"].table
    wanted = {i for r in gsub.FeatureList.FeatureRecord if r.FeatureTag == "lnum" for i in r.Feature.LookupListIndex}
    swaps = {}
    for i in sorted(wanted):
        for table in gsub.LookupList.Lookup[i].SubTable:
            swaps.update(getattr(getattr(table, "ExtSubTable", table), "mapping", {}))
    for table in font["cmap"].tables:
        if table.isUnicode():
            for code in range(ord("0"), ord("9") + 1):
                table.cmap[code] = swaps.get(table.cmap[code], table.cmap[code])
    return font


def build_fonts():
    fonts = RESOURCES / "fonts"
    save_font(TTFont(fonts / "FiraCode-Regular.ttf"), "FiraCode")
    # Program output is shown exactly as printed.
    save_font(TTFont(fonts / "FiraCode-Regular.ttf"), "FiraCodePlain", without=("calt", "liga"))
    for cut, name in (("SemiBold", "Grenze"), ("Medium", "GrenzeMedium"), ("MediumItalic", "GrenzeMediumItalic")):
        save_font(lining(TTFont(fonts / f"Grenze-{cut}.ttf")), name)
    codes = {c for a, b in MATH_RANGES for c in range(a, b)}
    save_font(TTFont(io.BytesIO(fetched("STIXTwoMath"))), "STIXTwoMath", codes)
    italic = instancer.instantiateVariableFont(TTFont(io.BytesIO(fetched("STIXTwoTextItalic"))), {"wght": 400})
    save_font(italic, "STIXTwoTextItalic", codes)
    shutil.copy(fonts / "Grenze-OFL.txt", OUT / "fonts")
    (OUT / "fonts" / "STIXTwo-OFL.txt").write_bytes(fetched("OFL"))


def _encode_sprite(job):
    path_str, quality = job
    path = pathlib.Path(path_str)
    data = path.read_bytes()
    # Packing thousands of frames takes minutes, so each is kept under what it was made from and how.
    kept = ROOT / "build" / "sprites" / f"{path.stem}-{hashlib.sha256(data).hexdigest()[:16]}-q{quality}.webp"
    if not kept.exists():
        if path.suffix == ".rgba":
            image = Image.frombytes("RGBA", FOE if path.stem.startswith("foe_") else SPRITE, data)
        else:
            image = Image.open(io.BytesIO(data)).convert("RGBA")
        new = kept.with_suffix(".new")
        # An alpha_quality of 100 takes 60 times as long and saves nothing.
        image.save(new, "WEBP", quality=quality, alpha_quality=99, method=6)
        new.rename(kept)
    shutil.copy(kept, OUT / "art" / f"{path.stem}.webp")
    return path.stem


def build_art():
    """Packs what the desktop app would show (`art_folders` in app/rippope/props.blood): ink and wash first, then the older art."""
    scenery = {path.stem: path for path in (RESOURCES / "props").glob("*.webp")}
    drawn = {path.stem: path for folder in ("final", "battle") for path in (INK / folder).glob("*.webp")}
    props = scenery | {name: path for name, path in drawn.items() if name.removesuffix("_night") in scenery}
    figures = {path.stem: path for path in (RESOURCES / "sprites").glob("*.webp")}
    figures |= {name: path for name, path in drawn.items() if name not in props}
    for path in props.values():
        shutil.copy(path, OUT / "art")
    # As on the desktop, WebP comes before RGBA of the same name.
    rgba_paths = [str(p) for p in sorted((RESOURCES / "sprites").glob("*.rgba")) if p.stem not in figures]
    jobs = [(str(path), FOE_QUALITY if name.startswith("foe_") else HERO_QUALITY) for name, path in figures.items()]
    (ROOT / "build" / "sprites").mkdir(parents=True, exist_ok=True)
    workers = max(1, min(os.cpu_count() or 4, 8))
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
        packed = list(pool.map(_encode_sprite, [(path, RGBA_QUALITY) for path in rgba_paths]))
        list(pool.map(_encode_sprite, jobs, chunksize=16))
    # The page loads the props at once, and the sprites when the app asks for them. Those are WebP here in any case, but the app
    # wants to know what they were made from.
    sprites = [path.name for path in figures.values()] + [f"{name}.rgba" for name in packed]
    (OUT / "art" / "index.json").write_text(json.dumps({"props": sorted(props), "sprites": sorted(sprites)}))


def hidden_sentinels():
    """Pieces of hidden tests as they would stand in the program: one from the packs, and the longest input of each tests.json."""
    out = [b"2999999997"]
    for path in sorted((ROOT / "tools" / "packs").glob("*/tests.json")):
        longest = max((t[0] for tests in json.loads(path.read_text()).values() for t in tests), key=len)
        out.append(json.dumps(longest, ensure_ascii=False)[1:81].encode())
    return out


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    for part in ("art", "fonts"):
        (OUT / part).mkdir(parents=True)
    path = os.pathsep.join([
        os.environ["PATH"],
        "/opt/homebrew/opt/lld/bin",
        "/opt/homebrew/bin",
        "/usr/bin",
        str(pathlib.Path.home() / ".blood" / "bin"),
    ])
    env = {**os.environ, "PATH": path}

    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "sync_sandbox_assets.py")],
        cwd=ROOT,
        env=env,
        check=True,
    )

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "tools" / "build_pack.py"),
            "--redact-hidden",
            str(ROOT / "app" / "web" / "packs_web.blood"),
            "--meta",
            str(ROOT / "convex" / "lib" / "packs_meta.json"),
            "--records",
            str(ROOT / "app" / "grader" / "problems_data.blood"),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )

    subprocess.run(
        [
            "blood",
            "build",
            "grader",
            "--target",
            "wasm32-unknown-unknown",
            "--emit",
            "cdylib",
            "-o",
            str(ROOT / "convex" / "grader.wasm"),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )

    web_wasm = OUT / "rippope.wasm"
    subprocess.run(
        ["blood", "build", "web", "--target", "wasm32-unknown-unknown", "--emit", "cdylib", "-o", str(web_wasm)],
        cwd=ROOT,
        env=env,
        check=True,
    )
    built = web_wasm.read_bytes()
    if any(secret in built for secret in hidden_sentinels()):
        raise SystemExit("Hidden test sentinel leaked into build/web/rippope.wasm")

    build_fonts()
    build_art()
    subprocess.run(["npm", "run", "build:web"], cwd=ROOT, env=env, check=True)
    total = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"build/web is ready, {total / 1e6:.1f} MB. Try it with: python3 -m http.server -d build/web 8000")


if __name__ == "__main__":
    main()
