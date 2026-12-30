#!/usr/bin/env python3
"""Copies the places of the London landmarks from Blender into the app, after `render_london.py` has run.

    python3 tools/blender/sync_anchors.py            rewrite what differs
    python3 tools/blender/sync_anchors.py --check    only say whether anything differs (exit 1 if so)

`resources/3d/london_anchors.json` gives where each landmark is on the picture, `london_coords.py` where it is in the city.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/blender"))
import london_coords as lc  # noqa: E402

SPOT_SCALE = 0.27  # the app's own small 3D city, shown while the map is turned


def replace_arms(text, function, field_values):
    """Put new numbers into the `ci => ...` arms of `function`: `{chapter: {"u": 0.1, ...}}`."""
    start = text.index(f"fn {function}(")
    end = text.index("\n}\n", start)
    body = text[start:end]
    last = max(field_values)
    for ci, values in field_values.items():
        arm = rf"(\n\s+(?:{ci}|{'_' if ci == last else ci}) => [^\n]*)"
        found = re.search(arm, body)
        assert found, f"{function} has no arm for chapter {ci}"
        line = found.group(1)
        for name, value in values.items():
            line, n = re.subn(rf"\b{name}: -?[0-9.]+", f"{name}: {value}", line)
            assert n == 1, f"{function} chapter {ci}: {name}"
        body = body[: found.start(1)] + line + body[found.end(1):]
    return text[:start] + body + text[end:]


def main():
    doc = json.loads((ROOT / "resources/3d/london_anchors.json").read_text())
    by_chapter = {d["chapter"]: d for d in doc["districts"]}
    assert sorted(by_chapter) == sorted(lc.MAP_DISTRICTS) == list(range(14))
    uv = lambda key: {ci: {"u": f"{d[key][0]:.5f}", "v": f"{d[key][1]:.5f}"} for ci, d in by_chapter.items()}
    out = {}

    path = ROOT / "app/rippope/map/london_anchors.blood"
    text = replace_arms(path.read_text(), "london_district_anchor", uv("uv"))
    text = replace_arms(text, "london_district_base_anchor", uv("base_uv"))
    cam = doc["camera"]
    target = ", ".join(f"{c:g}" for c in cam["target"])
    text, n = re.subn(r"/// Camera: [^\n]*", f"/// Camera: 1600x1000 (16:10), {cam['lens_mm']:g}mm, target `({target})`, distance `{cam['distance']:g}`, "
                      f"az `{cam['azimuth_deg']:g}°`, el `{cam['elevation_deg']:g}°`.", text, count=1)
    assert n == 1
    out[path] = text

    path = ROOT / "app/rippope/map/scene3d.blood"
    spots = {ci: {"x": f"{d.x * SPOT_SCALE:.2f}", "y": f"{d.y * SPOT_SCALE:.2f}"} for ci, d in lc.MAP_DISTRICTS.items()}
    out[path] = replace_arms(path.read_text(), "district_spot", spots)

    path = ROOT / "tools/packs/london_districts.json"
    text = path.read_text()
    for ci, d in lc.MAP_DISTRICTS.items():
        text, n = re.subn(rf'("chapter": {ci},.*?"x": )[-0-9.]+(,\s*"y": )[-0-9.]+', rf"\g<1>{d.x}\g<2>{d.y}", text, count=1, flags=re.S)
        assert n == 1, f"chapter {ci} in {path.name}"
    json.loads(text)
    out[path] = text

    stale = [p for p, t in out.items() if p.read_text() != t]
    for p in stale:
        print("differs:" if "--check" in sys.argv else "updated", p.relative_to(ROOT))
        if "--check" not in sys.argv:
            p.write_text(out[p])
    print("in step" if not stale else "", end="\n" if not stale else "")
    sys.exit(1 if stale and "--check" in sys.argv else 0)


if __name__ == "__main__":
    main()
