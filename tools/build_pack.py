#!/usr/bin/env python3
"""Builds pkg/content/packs_data.blood and trials_data.blood, the problems the game has, from the folders in tools/packs.

usage: tools/build_pack.py                         build from what is here
       tools/build_pack.py --assemble-cf           merge tools/packs/codeforces/curated/curated_*.json, then build
       tools/build_pack.py --check examples.json   also compare the reference solutions with {task: [[input, output]]}
       tools/build_pack.py --fetch cses            first get the task index from the site again
       tools/build_pack.py --fetch codeforces      first get the official ratings, solver counts and tags again

A pack is a folder with:
  pack.json     its id, name, site and chapters. A chapter may open `after` another, and names two kinds of foes
  index.tsv     every problem in order: chapter, id, limits, title
  briefs.tsv    a line about each problem, written for this game
  written.json  problems with a statement of their own, and tests written by hand
  trials.py     made inputs and the reference solutions that answer them, and which checker judges a problem
  tests.json    more hidden tests by problem, each an input and its answer
  ratings.tsv   estimated ratings and tags, where the site has none (cses, by way of tools/reorganize_redhook.py)
  official.tsv  the site's own ratings and tags (codeforces, used by --assemble-cf)
  checkers.tsv  which checker judges a problem (codeforces, used by --assemble-cf)
"""
import html
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKS = ROOT / "tools" / "packs"
OUT = ROOT / "pkg" / "content" / "packs_data.blood"
TRIALS_OUT = ROOT / "pkg" / "content" / "trials_data.blood"

PACK_ORDER = ["redhook", "cses", "codeforces"]
ROOMS_PER_FLOOR = 8
MAX_PACKS_DATA_BYTES = 1_750_000
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV"]


def get(url):
    return subprocess.run(["curl", "-sS", "--fail", "--max-time", "30", url], capture_output=True, text=True, check=True).stdout


def fetch_cses(folder):
    """Collects facts only: id, title, chapter and limits."""
    titles = {"Introductory Problems": "Introductory", "Sorting and Searching": "Sorting & Searching", "Sliding Window Problems": "Sliding Window",
              "Construction Problems": "Construction", "Interactive Problems": "Interactive", "Advanced Graph Problems": "Advanced Graphs", "Counting Problems": "Counting"}
    chapters = [c["title"] for c in json.loads((folder / "pack.json").read_text())["chapters"]]
    page, rows, chapter = get("https://cses.fi/problemset/list/"), [], None
    for m in re.finditer(r'<h2>(.*?)</h2>|href="/problemset/task/(\d+)/?"[^>]*>(.*?)</a>', page, re.S):
        if m.group(1):
            chapter = html.unescape(m.group(1)).strip()
            chapter = titles.get(chapter, chapter)
        else:
            if chapter not in chapters:
                sys.exit(f"pack.json has no chapter {chapter!r}")
            task = get(f"https://cses.fi/problemset/task/{m.group(2)}")
            ms = int(float(re.search(r"Time limit:</b>\s*([\d.]+)", task).group(1)) * 1000)
            mb = int(re.search(r"Memory limit:</b>\s*(\d+)", task).group(1))
            rows.append((chapters.index(chapter), m.group(2), ms, mb, html.unescape(m.group(3)).strip()))
            time.sleep(0.3)
    rows.sort(key=lambda r: r[0])
    text = "\n".join("\t".join(map(str, r)) for r in rows)
    (folder / "index.tsv").write_text(f"# chapter\tid\ttime limit ms\tmemory limit MB\ttitle\n{text}\n")


def fetch_codeforces(folder):
    """Gets the official rating, solver count and every tag of the problems in the pack."""
    result = json.loads(get("https://codeforces.com/api/problemset.problems"))["result"]
    solvers = {(p["contestId"], p["index"]): p["solvedCount"] for p in result["problemStatistics"]}
    by_id, by_name = {}, {}
    for p in result["problems"]:
        by_id[f"{p['contestId']}{p['index']}"] = p
        by_name.setdefault(p["name"].strip().lower(), []).append(p)
    lines = ["# id\tlisted as\trating\tsolvers\ttags"]
    for line in (folder / "index.tsv").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        _, pid, _, _, title = line.split("\t")
        p = by_id.get(pid)
        if p is None:
            # A problem two contests share is listed under one of them only.
            contest = split_cf_id(pid)[0]
            p = min(by_name.get(title.lower(), []), key=lambda q: abs(q["contestId"] - contest), default=None)
        if p is None or "rating" not in p:
            sys.exit(f"Codeforces lists no rating for {pid} {title!r}")
        # `*special` marks contests with rules of their own and says nothing about the problem.
        tags = [t for t in p["tags"] if not t.startswith("*")]
        lines.append("\t".join([pid, f"{p['contestId']}{p['index']}", str(p["rating"]), str(solvers[p["contestId"], p["index"]]), ",".join(tags)]))
    (folder / "official.tsv").write_text("\n".join(lines) + "\n")


FETCH = {"cses": fetch_cses, "codeforces": fetch_codeforces}


def table(path):
    """The rows of a tab-separated file by their first column."""
    rows = [line.split("\t") for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]
    return {r[0]: r[1:] for r in rows}


def trials_of(folder):
    path = folder / "trials.py"
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(f"trials_{folder.name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tidy(problem):
    """Leaves out what is empty; the app has the same defaults."""
    out = {}
    for k, v in problem.items():
        if v in ("", [], None):
            continue
        if k in ("rating", "samples") and v == 0:
            continue
        out[k] = v
    return out


def clean_inline(text, max_len=None):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if max_len and len(text) > max_len:
        cut = text[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:")
        text = (cut if len(cut) > max_len // 2 else text[: max_len - 1].rstrip()) + "…"
    return text


def clean_paragraphs(raw, max_total=720, max_paras=3):
    if isinstance(raw, list):
        paras = [re.sub(r"\s+", " ", str(p)).strip() for p in raw if str(p).strip()]
    elif isinstance(raw, str):
        paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n+", raw) if p.strip()]
    else:
        paras = []
    out, used = [], 0
    for para in paras[:max_paras]:
        remain = max_total - used
        if remain < 48:
            break
        if len(para) > remain:
            para = clean_inline(para, remain)
        out.append(para)
        used += len(para)
    return out


def split_cf_id(pid):
    m = re.match(r"^(\d+)([A-Z][A-Z0-9]*)$", pid)
    if not m:
        return (10**9, pid)
    return (int(m.group(1)), m.group(2))


def cf_band_for(chapter_id, median_rating):
    if chapter_id == 12:
        if median_rating < 2200:
            return "CF 2000–2100"
        if median_rating < 2400:
            return "CF 2200–2300"
        return "CF 2400+"
    if median_rating < 1200:
        return "CF 800–1100"
    if median_rating < 1600:
        return "CF 1200–1500"
    if median_rating < 2000:
        return "CF 1600–1900"
    return "CF 2000+"


def floor_slices(total):
    """Exact mirror of campaign.build_floors for one chapter."""
    if total == 0:
        return []
    levels = (total + ROOMS_PER_FLOOR - 1) // ROOMS_PER_FLOOR
    slices = []
    first = 0
    for depth in range(levels):
        count = total // levels + (1 if depth < total % levels else 0)
        slices.append((first, count))
        first += count
    return slices


def assemble_codeforces(max_story_chars=720, max_io_chars=300, max_tests=2):
    """Merges tools/packs/codeforces/curated/curated_01..12.json into tools/packs/codeforces/."""
    districts_doc = json.loads((PACKS / "london_districts.json").read_text())
    cf_districts = [d for d in districts_doc["districts"] if 1 <= int(d["chapter"]) <= 12]
    cf_districts.sort(key=lambda d: int(d["chapter"]))
    assert [int(d["chapter"]) for d in cf_districts] == list(range(1, 13)), "london_districts.json must define chapters 1..12"

    cf_dir = PACKS / "codeforces"
    official = table(cf_dir / "official.tsv")
    checkers = table(cf_dir / "checkers.tsv")
    trials = json.loads((cf_dir / "tests.json").read_text())
    curated_dir = cf_dir / "curated"
    curated_files = [curated_dir / f"curated_{i:02d}.json" for i in range(1, 13)]
    missing = [f.name for f in curated_files if not f.exists()]
    if missing:
        sys.exit(f"Missing curated Codeforces shards: {', '.join(missing)}")

    # Deduplicate by normalized CF ID, keeping the richer entry.
    by_id = {}
    raw_total = 0
    for shard_idx, path in enumerate(curated_files, start=1):
        data = json.loads(path.read_text())
        default_district = shard_idx
        if isinstance(data, dict):
            default_district = int(data.get("district_id") or shard_idx)
            items = data.get("problems", [])
        elif isinstance(data, list):
            items = data
        else:
            sys.exit(f"Unexpected JSON root in {path}")
        for raw in items:
            raw_total += 1
            pid = re.sub(r"[^A-Za-z0-9]", "", str(raw.get("id", ""))).upper()
            if not re.match(r"^\d+[A-Z][A-Z0-9]*$", pid):
                continue
            district_id = int(raw.get("district_id") or default_district)
            if not (1 <= district_id <= 12):
                district_id = default_district
            title = clean_inline(raw.get("title", ""), 120)
            title = re.sub(r"^[A-Z]\d?\.\s+", "", title).strip()
            if not title:
                continue
            _, rating, _, tags = official[pid]
            rating = int(rating)
            tags = tags.split(",")
            try:
                ms = int(round(float(raw.get("ms") or 2000)))
            except (TypeError, ValueError):
                ms = 2000
            ms = max(500, min(15000, ms))
            try:
                mb = int(round(float(raw.get("mb") or 256)))
            except (TypeError, ValueError):
                mb = 256
            mb = max(64, min(1024, mb))

            brief = clean_inline(raw.get("brief", ""), 150)
            story_src = raw.get("story") if raw.get("story") is not None else raw.get("statement_snippet", "")
            story = clean_paragraphs(story_src, max_total=max_story_chars, max_paras=3)
            inp_desc = clean_inline(raw.get("input") or raw.get("input_format") or "", max_io_chars)
            out_desc = clean_inline(raw.get("output") or raw.get("output_format") or "", max_io_chars)

            tests = []
            for tc in (raw.get("tests") or []):
                if isinstance(tc, (list, tuple)) and len(tc) >= 2:
                    t_in = str(tc[0]).strip()
                    t_out = str(tc[1]).strip()
                    if t_in and t_out and len(t_in) <= 450 and len(t_out) <= 450:
                        tests.append([t_in, t_out])
                if len(tests) == max_tests:
                    break
            shown = {given for given, _ in tests}
            if any(given.strip() not in shown for given, _ in trials.get(pid, [])):
                samples = len(tests)
            elif len(tests) >= 2:
                raw_samples = int(raw.get("samples") or 1)
                samples = min(max(1, raw_samples), len(tests) - 1)
            elif len(tests) == 1:
                samples = 1
            else:
                samples = 0

            rec = {
                "id": pid,
                "district_id": district_id,
                "title": title,
                "rating": rating,
                "tags": tags,
                "ms": ms,
                "mb": mb,
                "brief": brief,
                "story": story,
                "input": inp_desc,
                "output": out_desc,
                "samples": samples,
                "tests": tests,
            }
            score = (len(tests), len(story), len(brief), len(tags))
            prev = by_id.get(pid)
            if prev is None or score > prev[0]:
                by_id[pid] = (score, rec)

    # Group by district 1..12, sort ascending by (rating, contest, index), and assign per-floor strata.
    per_district = {ch: [] for ch in range(1, 13)}
    for _, rec in by_id.values():
        per_district[rec["district_id"]].append(rec)

    index_lines = ["# chapter\tid\ttime limit ms\tmemory limit MB\ttitle"]
    brief_lines = []
    written = {}

    print(f"codeforces merge: {raw_total} raw -> {len(by_id)} unique problems across 12 districts")
    for ch in range(1, 13):
        probs = per_district[ch]
        probs.sort(key=lambda r: (r["rating"], split_cf_id(r["id"])))
        slices = floor_slices(len(probs))
        bands = []
        for first, count in slices:
            chunk = probs[first : first + count]
            mid = chunk[len(chunk) // 2]["rating"]
            bands.append(cf_band_for(ch, mid))
        band_totals = {}
        for b in bands:
            band_totals[b] = band_totals.get(b, 0) + 1
        band_seen = {}
        for (first, count), band in zip(slices, bands):
            band_seen[band] = band_seen.get(band, 0) + 1
            if band_totals[band] > 1:
                idx = band_seen[band] - 1
                suffix = ROMAN[idx] if idx < len(ROMAN) else str(band_seen[band])
                stratum = f"{band} {suffix}"
            else:
                stratum = band
            for rec in probs[first : first + count]:
                rec["stratum"] = stratum

        local_ch = ch - 1
        for rec in probs:
            pid = rec["id"]
            index_lines.append(f"{local_ch}\t{pid}\t{rec['ms']}\t{rec['mb']}\t{rec['title']}")
            if rec["brief"]:
                brief_lines.append(f"{pid}\t{rec['brief']}")
            w = {
                "rating": rec["rating"],
                "tags": rec["tags"],
                "stratum": rec["stratum"],
            }
            if pid in checkers:
                w["checker"] = checkers[pid][0]
            if rec["story"]:
                w["story"] = rec["story"]
            if rec["input"]:
                w["input"] = rec["input"]
            if rec["output"]:
                w["output"] = rec["output"]
            if rec["tests"]:
                w["samples"] = rec["samples"]
                w["tests"] = rec["tests"]
            written[pid] = w
        rmin = probs[0]["rating"] if probs else 0
        rmax = probs[-1]["rating"] if probs else 0
        dtitle = cf_districts[local_ch]["title"]
        print(f"  ch {ch:2d} ({dtitle}): {len(probs)} problems, {len(slices)} floors, ratings {rmin}–{rmax}")

    pack_json = {
        "id": "cf",
        "name": "CF",
        "site": "codeforces.com",
        "address": "https://codeforces.com/problemset/problem/{contest}/{index}",
        "chapters": [
            {
                "title": d["topic"],
                "realm": d["title"],
                "hue": d["hue"],
                "foes": d["foes"],
                "after_chapter": d["after"],
                "lore": d["lore"],
            }
            for d in cf_districts
        ],
    }

    (cf_dir / "pack.json").write_text(json.dumps(pack_json, ensure_ascii=False, indent=2) + "\n")
    (cf_dir / "index.tsv").write_text("\n".join(index_lines) + "\n")
    (cf_dir / "briefs.tsv").write_text("\n".join(brief_lines) + "\n")
    (cf_dir / "written.json").write_text(json.dumps(written, ensure_ascii=False, separators=(",", ":")) + "\n")


def build(folder, examples):
    pack = json.loads((folder / "pack.json").read_text())
    cses_strata_path = PACKS / "redhook" / "cses_strata.json"
    merge_cses_into_redhook = folder.name == "cses" and cses_strata_path.exists()

    if merge_cses_into_redhook:
        chapters = []
    else:
        titles = [c["title"] for c in pack.get("chapters", [])]
        chapters = []
        for c in pack.get("chapters", []):
            ch = {
                "title": c["title"],
                "realm": c["realm"],
                "hue": int(c["hue"].lstrip("#"), 16) if isinstance(c["hue"], str) else int(c["hue"]),
                "foes": c["foes"],
            }
            if c.get("after_chapter") is not None:
                ch["after_chapter"] = int(c["after_chapter"])
            elif c.get("after") is not None:
                ch["after"] = c["after"] if isinstance(c["after"], int) else titles.index(c["after"])
            if c.get("lore"):
                ch["lore"] = c["lore"]
            chapters.append(ch)

    briefs = dict(line.split("\t", 1) for line in (folder / "briefs.tsv").read_text().splitlines() if "\t" in line)
    written = json.loads((folder / "written.json").read_text())
    module = trials_of(folder)
    trials = {str(k): v for k, v in module.answers().items()} if module else {}
    checkers = {str(k): v for k, v in module.CHECKERS.items()} if module else {}
    bad = module.check(examples) if module and examples else 0

    rows = []
    for line in (folder / "index.tsv").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        chapter, pid, ms, mb, title = line.split("\t")
        assert not re.search(r"[/:,\s]", pid), f"{pid!r} cannot be an id"
        rows.append((int(chapter), pid, int(ms), int(mb), title))

    strata_meta = {}
    if merge_cses_into_redhook:
        strata_doc = json.loads(cses_strata_path.read_text())
        ordered_ids = [str(x) for x in strata_doc["ordered_ids"]]
        strata_meta = {str(k): v for k, v in strata_doc["problems"].items()}
        by_pid = {pid: (chapter, pid, ms, mb, title) for chapter, pid, ms, mb, title in rows}
        assert set(ordered_ids) == set(by_pid.keys()), f"cses_strata.json IDs ({len(ordered_ids)}) != cses/index.tsv ({len(by_pid)})"
        rows = [(0, pid, by_pid[pid][2], by_pid[pid][3], by_pid[pid][4]) for pid in ordered_ids]

    problems = []
    for chapter, pid, ms, mb, title in rows:
        problem = {
            "id": pid,
            "chapter": chapter,
            "title": title,
            "ms": ms,
            "mb": mb,
            "brief": briefs.get(pid, "").strip(),
            "checker": checkers.get(pid),
        }
        if pid in written:
            extra = dict(written[pid])
            extra.pop("id", None)
            extra.pop("chapter", None)
            problem |= extra
        elif pid in trials:
            given, wanted, tests = trials[pid]
            problem |= {"input": given.replace("10^9", "10⁹"), "output": wanted.replace("10^9", "10⁹"), "samples": 1, "tests": tests}
        if pid in strata_meta:
            meta = strata_meta[pid]
            if meta.get("stratum"):
                problem["stratum"] = meta["stratum"]
            if meta.get("tags"):
                problem["tags"] = meta["tags"]
            problem["rating"] = meta["estimated_rating"]
        problems.append(tidy(problem))

    assert len({p["id"] for p in problems}) == len(problems)
    tests = sum(len(p.get("tests", [])) for p in problems)
    print(f"{pack['id']}: {len(problems)} problems, {sum('tests' in p for p in problems)} with {tests} tests, {bad} mismatches")
    out = {**{k: pack[k] for k in ("id", "name", "site", "address")}, "chapters": chapters, "problems": problems}
    if merge_cses_into_redhook:
        out["target_chapter"] = 0
    elif pack.get("target_chapter") is not None:
        out["target_chapter"] = int(pack["target_chapter"])
    return out, bad


def ordered_pack_folders():
    folders = [f for f in PACKS.iterdir() if f.is_dir() and (f / "pack.json").exists()]
    rank = {name: i for i, name in enumerate(PACK_ORDER)}
    folders.sort(key=lambda f: (rank.get(f.name, len(PACK_ORDER)), f.name))
    return folders


def write_const(path, name, says, data):
    """Writes `data` as JSON into a string constant and returns the size of the file."""
    # A raw string ends at `"#`, which mazes are full of.
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("#", "\\u0023")
    path.write_text(f'/// Generated by tools/build_pack.py: {says}\nnamespace content\n\npub const {name}: str = r#"{text}"#\n')
    size_bytes = path.stat().st_size
    print(f"wrote {path.relative_to(ROOT)}: {size_bytes // 1024} KB ({size_bytes:,} bytes)")
    return size_bytes


def hidden_trials(packs):
    """Every tests.json: more hidden tests by problem, without those the pack shows already."""
    out = {}
    for folder, pack in packs:
        path = folder / "tests.json"
        more = json.loads(path.read_text()) if path.exists() else {}
        for p in pack["problems"]:
            shown = {given.strip() for given, *_ in p.get("tests", [])}
            tests = [t for t in more.get(p["id"], []) if t[0].strip() not in shown]
            if tests:
                out[f"{pack['id']}/{p['id']}"] = tests
    return out


def write_packs_data(examples):
    folders = ordered_pack_folders()
    built = [build(folder, examples) for folder in folders]
    size_bytes = write_const(OUT, "PACKS_DATA", "every pack in tools/packs, as JSON. See `content.PackData`.", [pack for pack, _ in built])
    trials = hidden_trials([(folder, pack) for folder, (pack, _) in zip(folders, built)])
    write_const(TRIALS_OUT, "TRIALS_DATA", "hidden tests from each pack's tests.json, by problem, as JSON.", trials)
    print(f"{sum(map(len, trials.values()))} more hidden tests for {len(trials)} problems")
    return size_bytes, any(bad for _, bad in built)


def main():
    args = sys.argv[1:]
    if args[:1] == ["--fetch"]:
        FETCH[args[1]](PACKS / args[1])
    if "--assemble-cf" in args:
        assemble_codeforces()
    examples = json.loads(pathlib.Path(args[1]).read_text()) if args[:1] == ["--check"] else None
    size_bytes, has_bad = write_packs_data(examples)
    if "--assemble-cf" in args and size_bytes > MAX_PACKS_DATA_BYTES:
        print(f"packs_data.blood ({size_bytes:,} bytes) exceeds {MAX_PACKS_DATA_BYTES:,}; compacting CF stories/IO...")
        assemble_codeforces(max_story_chars=480, max_io_chars=220, max_tests=2)
        size_bytes, has_bad = write_packs_data(examples)
    sys.exit(has_bad)


if __name__ == "__main__":
    main()
