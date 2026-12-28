#!/usr/bin/env python3
"""Generates tools/packs/redhook/cses_strata.json stratifying all 400 CSES problems across
EXACTLY 10 Red Hook Textile Factory Dungeon Basements (B1..B10, depth=1..10, Z=-1..-10) with
ZERO split CSES topics, and verifies:
  1. All 8 Floor-1 Red Hook Syntax Loom exercises (redhook/001..008) against trials.py
     (+ optional --compile full 4-language starter verification in C++20, Python 3, Rust, Blood).
  2. All 400 CSES problems preserved with exact IDs, 203 local trials, and 18 checkers.

usage:
  python3 tools/reorganize_redhook.py              # generate cses_strata.json & verify everything
  python3 tools/reorganize_redhook.py --compile    # also compile & test redhook starters in C++/Python/Rust/Blood
"""
import importlib.util
import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSES_DIR = ROOT / "tools" / "packs" / "cses"
REDHOOK_DIR = ROOT / "tools" / "packs" / "redhook"
STRATA_OUT = REDHOOK_DIR / "cses_strata.json"

ROOMS_PER_WING = 8

# Calibrated CF-equivalent rating bands (min_rating, max_rating) and clean tag slug per CSES chapter index 0..17.
CSES_TOPIC_META = {
    0: ("Introductory", "introductory", 800, 1500),
    1: ("Sorting & Searching", "sorting", 1000, 1800),
    2: ("Sliding Window", "sliding-window", 1200, 1900),
    3: ("Dynamic Programming", "dp", 1200, 2000),
    4: ("Graph Algorithms", "graphs", 1200, 2100),
    5: ("Range Queries", "range-queries", 1300, 2200),
    6: ("Tree Algorithms", "trees", 1400, 2200),
    7: ("Mathematics", "math", 1300, 2300),
    8: ("Bitwise Operations", "bitmasks", 1400, 2200),
    9: ("String Algorithms", "strings", 1500, 2400),
    10: ("Geometry", "geometry", 1500, 2300),
    11: ("Construction", "constructive", 1600, 2200),
    12: ("Interactive", "interactive", 1600, 2200),
    13: ("Advanced Techniques", "advanced", 1800, 2500),
    14: ("Advanced Graphs", "graphs", 1800, 2500),
    15: ("Counting", "combinatorics", 1900, 2600),
    16: ("Additional Problems I", "additional", 1800, 2600),
    17: ("Additional Problems II", "additional", 2100, 2800),
}

# EXACTLY 10 unique Red Hook Dungeon Basements (depth=1..10, Z=-1..-10) partitioning all 18 CSES chapters
# with ZERO split CSES topics (total = 400 exact):
#   B1: Introductory (24) + Sliding Window (11) = 35
#   B2: Sorting & Searching (35) = 35
#   B3: Dynamic Programming (23) + Construction (8) + Interactive (6) = 37
#   B4: Graph Algorithms (36) = 36
#   B5: Range Queries (25) + Tree Algorithms (16) = 41
#   B6: Mathematics (37) + Bitwise Operations (11) = 48
#   B7: String Algorithms (21) + Geometry (16) = 37
#   B8: Advanced Techniques (25) + Counting (18) = 43
#   B9: Advanced Graphs (28) = 28
#   B10: Additional Problems I (30) + Additional Problems II (30) = 60
BASEMENTS = [
    (1, "B1", "Cellar Cisterns", "B1: Cellar Cisterns", [0, 2]),
    (2, "B2", "Sifting Millworks", "B2: Sifting Millworks", [1]),
    (3, "B3", "Clockwork Loom-Crypt", "B3: Clockwork Loom-Crypt", [3, 11, 12]),
    (4, "B4", "Catacomb Conduits", "B4: Catacomb Conduits", [4]),
    (5, "B5", "Archival Index Vaults", "B5: Archival Index Vaults", [5, 6]),
    (6, "B6", "Alchemical Crucible", "B6: Alchemical Crucible", [7, 8]),
    (7, "B7", "Linotype & Drafting Crypt", "B7: Linotype & Drafting Crypt", [9, 10]),
    (8, "B8", "Locomotive Boiler Hall", "B8: Locomotive Boiler Hall", [13, 15]),
    (9, "B9", "Subterranean Viaduct", "B9: Subterranean Viaduct", [14]),
    (10, "B10", "The Under-Cathedral", "B10: The Under-Cathedral", [16, 17]),
]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def round100(val):
    return int(round(val / 100.0) * 100)


def build_cses_strata():
    cses_pack = json.loads((CSES_DIR / "pack.json").read_text())
    cses_written = json.loads((CSES_DIR / "written.json").read_text())
    cses_trials_mod = load_module("cses_trials", CSES_DIR / "trials.py")
    cses_trials = {str(k): v for k, v in cses_trials_mod.answers().items()}
    cses_checkers = {str(k): v for k, v in cses_trials_mod.CHECKERS.items()}

    rows_by_chapter = {i: [] for i in range(18)}
    total_rows = 0
    for line in (CSES_DIR / "index.tsv").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        ch_str, pid, ms_str, mb_str, title = line.split("\t")
        ch_idx = int(ch_str)
        rows_by_chapter[ch_idx].append((ch_idx, pid, int(ms_str), int(mb_str), title))
        total_rows += 1

    assert total_rows == 400, f"Expected 400 CSES problems, got {total_rows}"

    # Verify BASEMENTS forms an exact partition of CSES chapters 0..17.
    covered_chapters = [ch for _, _, _, _, chs in BASEMENTS for ch in chs]
    assert sorted(covered_chapters) == list(range(18)), f"BASEMENTS does not partition 0..17: {covered_chapters}"

    basements_out = []
    problems_map = {}
    ordered_ids = []
    strata_jumps = [
        {
            "family": "Syntax Looms",
            "floor_depth": 0,
            "floor_number": 1,
            "z_level": 0,
            "count": 8,
            "wing_count": 1,
        }
    ]

    trials_count = 0
    checkers_count = 0
    global_order = 0

    for depth, code, short_name, stratum_name, ch_indices in BASEMENTS:
        basement_rows = []
        topic_names = []
        for ch_idx in ch_indices:
            cses_ch_name, _, _, _ = CSES_TOPIC_META[ch_idx]
            assert cses_ch_name == cses_pack["chapters"][ch_idx]["title"], (
                f"Chapter name mismatch at {ch_idx}: {cses_ch_name} vs {cses_pack['chapters'][ch_idx]['title']}"
            )
            topic_names.append(cses_ch_name)
            ch_list = rows_by_chapter[ch_idx]
            for pos_in_ch, row in enumerate(ch_list):
                basement_rows.append((row, pos_in_ch, len(ch_list)))

        count = len(basement_rows)
        wing_count = math.ceil(count / ROOMS_PER_WING)
        basement_pids = []
        basement_ratings = []
        basement_trials = 0

        for slot, ((ch_idx, pid, ms, mb, title), pos_in_ch, ch_total) in enumerate(basement_rows):
            cses_ch_name, tag_slug, r_min, r_max = CSES_TOPIC_META[ch_idx]
            frac = pos_in_ch / max(1, ch_total - 1)
            est_rating = round100(r_min + frac * (r_max - r_min))

            has_trials = (pid in cses_written) or (pid in cses_trials)
            checker = cses_checkers.get(pid, "")
            if has_trials:
                trials_count += 1
                basement_trials += 1
            if checker:
                checkers_count += 1

            ordered_ids.append(pid)
            basement_pids.append(pid)
            basement_ratings.append(est_rating)

            problems_map[pid] = {
                "id": pid,
                "full_id": f"cses/{pid}",
                "title": title,
                "order": global_order,
                "floor_depth": depth,
                "floor_number": depth + 1,
                "z_level": -depth,
                "slot": slot,
                "wing": slot // ROOMS_PER_WING,
                "wing_slot": slot % ROOMS_PER_WING,
                "stratum": stratum_name,
                "stratum_family": stratum_name,
                "b_label": stratum_name,
                "cses_chapter": cses_ch_name,
                "cses_chapter_index": ch_idx,
                "tags": ["cses", tag_slug],
                "estimated_rating": est_rating,
                "has_local_trials": has_trials,
                "checker": checker,
            }
            global_order += 1

        basements_out.append({
            "depth": depth,
            "floor_depth": depth,
            "floor_number": depth + 1,
            "z_level": -depth,
            "code": code,
            "name": short_name,
            "stratum": stratum_name,
            "topics": topic_names,
            "count": count,
            "wing_count": wing_count,
            "rating_min": min(basement_ratings),
            "rating_max": max(basement_ratings),
            "trials_count": basement_trials,
            "problem_ids": basement_pids,
        })
        strata_jumps.append({
            "family": stratum_name,
            "floor_depth": depth,
            "floor_number": depth + 1,
            "z_level": -depth,
            "count": count,
            "wing_count": wing_count,
        })

    assert len(ordered_ids) == 400 and len(problems_map) == 400
    assert len(basements_out) == 10
    assert trials_count == 203, f"Expected 203 CSES problems with local trials, got {trials_count}"
    assert checkers_count == 18, f"Expected 18 CSES checkers, got {checkers_count}"

    payload = {
        "version": 2,
        "chapter": 0,
        "chapter_title": "Red Hook Textile Factory",
        "rooms_per_wing": ROOMS_PER_WING,
        "floor_1_pack": "redhook",
        "floor_1_count": 8,
        "cses_start_depth": 1,
        "cses_basement_count": 10,
        "cses_floor_count": 10,
        "cses_problem_count": 400,
        "cses_trials_count": trials_count,
        "cses_checkers_count": checkers_count,
        "strata_jumps": strata_jumps,
        "basements": basements_out,
        "ordered_ids": ordered_ids,
        "problems": problems_map,
    }
    STRATA_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {STRATA_OUT.relative_to(ROOT)}: 400 CSES problems across 10 Dungeon Basements (B1..B10), {trials_count} local trials, {checkers_count} checkers:")
    for b in basements_out:
        print(f"  depth={b['depth']:2d} (Z={b['z_level']:3d}): {b['stratum']:30s} count={b['count']:2d} ({b['wing_count']} wings, {b['trials_count']:2d} trials, CF~{b['rating_min']}-{b['rating_max']}) [{', '.join(b['topics'])}]")
    return payload


def verify_redhook_floor1():
    pack = json.loads((REDHOOK_DIR / "pack.json").read_text())
    written = json.loads((REDHOOK_DIR / "written.json").read_text())
    briefs = dict(
        line.split("\t", 1)
        for line in (REDHOOK_DIR / "briefs.tsv").read_text().splitlines()
        if "\t" in line
    )
    index_rows = [
        line.split("\t")
        for line in (REDHOOK_DIR / "index.tsv").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    assert pack["id"] == "redhook"
    assert len(index_rows) == 8, f"Expected 8 Floor-1 problems, got {len(index_rows)}"

    trials_mod = load_module("redhook_trials", REDHOOK_DIR / "trials.py")
    answers = trials_mod.answers()
    assert len(answers) == 8, f"Expected 8 reference solutions in trials.py, got {len(answers)}"

    for row in index_rows:
        ch, pid, ms, mb, title = row
        assert ch == "0", f"{pid}: expected chapter 0, got {ch}"
        assert pid in briefs, f"{pid}: missing in briefs.tsv"
        assert pid in written, f"{pid}: missing in written.json"
        assert pid in answers, f"{pid}: missing in trials.py"
        w = written[pid]
        assert w["title"] == title, f"{pid}: title mismatch"
        assert w["stratum"] == "Syntax Looms", f"{pid}: stratum mismatch"
        assert w["samples"] == 2, f"{pid}: expected samples == 2"
        assert 4 <= len(w["tests"]) <= 6, f"{pid}: expected 4..6 tests, got {len(w['tests'])}"
        if pid == "001":
            assert len(w["tests"]) == 4, "redhook/001 must have exactly 4 tests for desk_tests.blood"
        for lang in ("cpp", "python", "rust", "blood"):
            assert lang in w["starters"] and w["starters"][lang].strip(), f"{pid}: missing {lang} starter"

        # Verify written.json tests match trials.py reference answers 100%!
        _, _, ref_cases = answers[pid]
        assert w["tests"] == ref_cases, (
            f"{pid}: written.json tests differ from trials.py!\n"
            f"written: {w['tests']}\nref:     {ref_cases}"
        )

    bad = trials_mod.check({pid: written[pid]["tests"] for pid in written})
    assert bad == 0, f"trials.py check reported {bad} mismatches"
    print(f"Verified Floor-1 redhook/001..008: all 8 problems, {sum(len(written[p]['tests']) for p in written)} tests match trials.py 100%.")
    return written


def compile_and_test_starters(written):
    env = os.environ.copy()
    env["PATH"] = f"/usr/bin:{env.get('PATH', '')}:{pathlib.Path.home() / '.blood' / 'bin'}:{pathlib.Path.home() / '.cargo' / 'bin'}"
    env["BLOOD_CC"] = "/usr/bin/clang"
    sdk = subprocess.run(["xcrun", "--show-sdk-path"], capture_output=True, text=True)
    if sdk.returncode == 0 and sdk.stdout.strip():
        env["SDKROOT"] = sdk.stdout.strip()

    bits_h = (
        "#pragma once\n"
        "#include <algorithm>\n#include <array>\n#include <bitset>\n#include <cassert>\n"
        "#include <cmath>\n#include <cstdint>\n#include <cstdio>\n#include <cstdlib>\n"
        "#include <cstring>\n#include <deque>\n#include <functional>\n#include <iomanip>\n"
        "#include <iostream>\n#include <limits>\n#include <map>\n#include <numeric>\n"
        "#include <queue>\n#include <set>\n#include <sstream>\n#include <stack>\n"
        "#include <string>\n#include <tuple>\n#include <unordered_map>\n#include <unordered_set>\n"
        "#include <utility>\n#include <vector>\n"
    )

    with tempfile.TemporaryDirectory(prefix="redhook_verify_") as td:
        tmp = pathlib.Path(td)
        (tmp / "bits").mkdir()
        (tmp / "bits" / "stdc++.h").write_text(bits_h)

        for pid, data in sorted(written.items()):
            tests = data["tests"]
            must_pass = (pid == "001")

            # 1. C++20
            cpp_src = tmp / f"p{pid}.cpp"
            cpp_bin = tmp / f"p{pid}_cpp"
            cpp_src.write_text(data["starters"]["cpp"])
            r = subprocess.run(
                ["/usr/bin/clang++", "-std=c++20", "-O2", "-Wall", "-Wextra", "-I", str(tmp), str(cpp_src), "-o", str(cpp_bin)],
                capture_output=True, text=True, env=env,
            )
            assert r.returncode == 0, f"redhook/{pid} C++ compile failed:\n{r.stderr}"
            if must_pass:
                for inp, exp in tests:
                    run = subprocess.run([str(cpp_bin)], input=inp, capture_output=True, text=True)
                    assert run.returncode == 0 and run.stdout.strip() == exp.strip(), f"001 C++ mismatch: {run.stdout!r} vs {exp!r}"

            # 2. Python 3
            py_src = tmp / f"p{pid}.py"
            py_src.write_text(data["starters"]["python"])
            r = subprocess.run([sys.executable, "-m", "py_compile", str(py_src)], capture_output=True, text=True)
            assert r.returncode == 0, f"redhook/{pid} Python syntax failed:\n{r.stderr}"
            if must_pass:
                for inp, exp in tests:
                    run = subprocess.run([sys.executable, str(py_src)], input=inp, capture_output=True, text=True)
                    assert run.returncode == 0 and run.stdout.strip() == exp.strip(), f"001 Python mismatch: {run.stdout!r} vs {exp!r}"

            # 3. Rust
            rs_src = tmp / f"p{pid}.rs"
            rs_bin = tmp / f"p{pid}_rs"
            rs_src.write_text(data["starters"]["rust"])
            r = subprocess.run(["rustc", "-O", "--color=never", str(rs_src), "-o", str(rs_bin)], capture_output=True, text=True, env=env)
            assert r.returncode == 0, f"redhook/{pid} Rust compile failed:\n{r.stderr}"
            if must_pass:
                for inp, exp in tests:
                    run = subprocess.run([str(rs_bin)], input=inp, capture_output=True, text=True)
                    assert run.returncode == 0 and run.stdout.strip() == exp.strip(), f"001 Rust mismatch: {run.stdout!r} vs {exp!r}"

            # 4. Blood
            bdir = tmp / f"blood_{pid}"
            bdir.mkdir()
            (bdir / "package.blood").write_text('Package {\n    name: "solution"\n    entry: "solution.main"\n}\n')
            (bdir / "main.blood").write_text(data["starters"]["blood"])
            bbin = bdir / f"p{pid}_blood"
            r = subprocess.run(
                ["blood", "build", "solution.main", "-o", str(bbin)],
                cwd=str(bdir), capture_output=True, text=True, env=env,
            )
            assert r.returncode == 0, f"redhook/{pid} Blood compile failed:\n{r.stdout}\n{r.stderr}"
            if must_pass:
                for inp, exp in tests:
                    run = subprocess.run([str(bbin)], input=inp, capture_output=True, text=True)
                    assert run.returncode == 0 and run.stdout.strip() == exp.strip(), f"001 Blood mismatch: {run.stdout!r} vs {exp!r}"

            print(f"  redhook/{pid}: C++20, Python3, Rust, Blood compiled cleanly" + (" + PASSED all 4 tests!" if must_pass else ""))


def main():
    build_cses_strata()
    written = verify_redhook_floor1()
    if "--compile" in sys.argv[1:]:
        compile_and_test_starters(written)


if __name__ == "__main__":
    main()
