#!/usr/bin/env python3
"""Builds pkg/content/packs_data.blood, trials_data.blood and cses_trials_data.blood, the problems the game has, from the folders in tools/packs.

usage: tools/build_pack.py                         build from what is here
       tools/build_pack.py --assemble-cf           merge tools/packs/codeforces/curated/curated_*.json, then build
       tools/build_pack.py --assemble-gcj          merge what tools/packs/codejam says about its problems, then build
       tools/build_pack.py --assemble-hc           merge tools/packs/hacker_cup into its pack, then build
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
  ratings.tsv   estimated ratings, where the site has none (codejam and hacker_cup, used by --assemble-gcj and --assemble-hc)
                and tags with them (cses, by way of tools/reorganize_redhook.py)
  official.tsv  the site's own ratings and tags (codeforces, used by --assemble-cf)
  statements.json  the full statements (codeforces, from tools/fetch_statements.py, used by --assemble-cf; cses, written for this game
                from the official ones, with the official examples as samples)
  checkers.tsv  which checker judges a problem (cses; codeforces and codejam, used when they are assembled)
  problems.json every problem of the site with its statement, limits and samples (codejam and hacker_cup, used by the
                assemblers)
  tags.tsv      tags and a brief for each problem (codejam, used by --assemble-gcj; hacker_cup, used by --assemble-hc)
  readers.tsv   what each reader thought of each problem (hacker_cup, from which tools/rate_hackercup.py makes its ratings and tags)

--assemble-cf, --assemble-gcj and --assemble-hc write pack.json, index.tsv, briefs.tsv and written.json of their pack.
Codeforces chapters come from tools/packs/london_districts.json. Not every Code Jam problem becomes a room: see `left_out`.
"""
import html
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from codejam_answers import SAMPLES, answer  # noqa: E402
from test_data import stop_if_too_much  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKS = ROOT / "tools" / "packs"
OUT = ROOT / "pkg" / "content" / "packs_data.blood"
TRIALS_OUT = ROOT / "pkg" / "content" / "trials_data.blood"
CSES_TRIALS_OUT = ROOT / "pkg" / "content" / "cses_trials_data.blood"
# Blood 0.0.19 refuses a source file from a little under 8 MiB on, with "inconsistent access input" and no word about its size.
MOST_SOURCE = 8_000_000

PACK_ORDER = ["redhook", "cses", "codeforces", "codejam", "hacker_cup"]
# The packs, by the id in their pack.json, that get a second file for the page. They are the last ones, so the order stays.
CONTEST_PACKS = ("gcj", "hc")
ROOMS_PER_FLOOR = 8
FLOORS_PER_BUILDING = 3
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


def floor_slices(total, most=None):
    """Shares `total` problems out among floors of about eight, or among `most` floors as campaign.build_floors does."""
    if total == 0:
        return []
    levels = min((total + ROOMS_PER_FLOOR - 1) // ROOMS_PER_FLOOR, most or total)
    slices = []
    first = 0
    for depth in range(levels):
        count = total // levels + (1 if depth < total % levels else 0)
        slices.append((first, count))
        first += count
    return slices


def assemble_codeforces(max_tests=2):
    """Merges tools/packs/codeforces/curated/curated_01..12.json and the statements into tools/packs/codeforces/."""
    districts_doc = json.loads((PACKS / "london_districts.json").read_text())
    cf_districts = [d for d in districts_doc["districts"] if 1 <= int(d["chapter"]) <= 12]
    cf_districts.sort(key=lambda d: int(d["chapter"]))
    assert [int(d["chapter"]) for d in cf_districts] == list(range(1, 13)), "london_districts.json must define chapters 1..12"

    cf_dir = PACKS / "codeforces"
    official = table(cf_dir / "official.tsv")
    checkers = table(cf_dir / "checkers.tsv")
    trials = json.loads((cf_dir / "tests.json").read_text())
    statements = json.loads((cf_dir / "statements.json").read_text())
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
            text = statements[pid]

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
                "story": text["story"],
                "input": "\n\n".join(text["input"]),
                "output": "\n\n".join(text["output"]),
                "samples": samples,
                "tests": tests,
            }
            score = (len(tests), len(brief), len(tags))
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


# Problems with tests that would not be fair here, whatever else is known about them.
GCJ_NO_ROOM = {
    "2013r1a-C": "a share of guesses at numbers that the input does not tell has to be right",
    "2013r1b-C": "it needs a dictionary of 3 MB that is not in the input",
    "2014r1a-C": "a share of guesses has to be right, which needs more cases than a short test holds",
    "2021qr-E": "a share of guesses has to be right, at a megabyte a case",
}

# Problems of practice rounds that are word for word an earlier one, and which one. They would be solved twice.
GCJ_REPEATS = {
    "2018pr-B": "2016r1c-A", "2018pr-C": "2017r1b-A", "2018pr-D": "2017qr-C", "ks2015_pr-A": "ks2013_pr-A", "ks2015_pr-B": "ks2013_pr-B",
    "ks2015_pr-C": "ks2013_pr-C", "ks2019_pr-B": "ks2018h-B", "ks2019_pr-C": "ks2018c-C",
}


def left_out(pid, problem, judge, checker, trials):
    """Why a Code Jam problem is no room, or nothing if it is one."""
    if problem["interactive"] or judge == "interactive":
        return "interactive"
    if judge == "picture":
        return "needs a picture"
    if pid in GCJ_NO_ROOM:
        return "no fair short test"
    if pid in GCJ_REPEATS:
        return "a repeat"
    if checker == "none":
        return "no checker"
    if not problem["samples"] and not trials:
        return "no test"
    return None


def assemble_codejam():
    """Merges what tools/packs/codejam says about the problems of the Code Jam archive, easiest first, into one chapter."""
    folder = PACKS / "codejam"
    districts = json.loads((PACKS / "london_districts.json").read_text())["districts"]
    d = next(d for d in districts if d["pack"] == "codejam")
    problems = json.loads((folder / "problems.json").read_text())
    trials = json.loads((folder / "tests.json").read_text())
    tags, ratings, checkers = (table(folder / f"{name}.tsv") for name in ("tags", "ratings", "checkers"))
    for name, rows in (("tags.tsv", tags), ("ratings.tsv", ratings)):
        missing = [pid for pid in problems if pid not in rows]
        if missing:
            sys.exit(f"{name} says nothing about {len(missing)} problems: {', '.join(missing[:12])}")

    rooms, reasons = [], {}
    for pid, p in problems.items():
        topics, _, brief, judge = tags[pid][:4]
        # Only the stored answer is right for a problem that checkers.tsv does not name.
        checker = checkers[pid][0] if pid in checkers else ""
        why = left_out(pid, p, judge, checker, trials.get(pid))
        if why:
            reasons.setdefault(why, []).append(pid)
            continue
        samples = [[given, answer(pid, given)] for given, _ in p["samples"]] if pid in SAMPLES else p["samples"]
        rooms.append({
            "id": pid,
            "year": p["year"],
            "title": clean_inline(p["title"], 120),
            "rating": int(ratings[pid][0]),
            "tags": topics.split(","),
            # The site's limits are for a whole file of cases, up to eight minutes of them in the early years. A test here is a
            # small part of one, so its limit is the site's own up to the longest that any pack has. One page says "TBD".
            "ms": max(1000, min(15000, p["time_ms"] or 15000)),
            "mb": max(64, min(1024, p["mem_mb"])),
            "brief": clean_inline(brief, 150),
            "checker": checker,
            "story": p["story"],
            "input": p["input"],
            "output": p["output"],
            "limits": p["limits"],
            "samples": len(samples),
            "tests": samples,
        })
    rooms.sort(key=lambda r: (r["rating"], r["year"], r["id"]))

    alone = sum(not trials.get(r["id"]) for r in rooms)
    print(f"codejam merge: {len(problems)} problems, {len(rooms)} of them rooms, {alone} of these with nothing but samples")
    for why, ids in sorted(reasons.items(), key=lambda r: -len(r[1])):
        print(f"  left out, {why}: {len(ids)}")
    for first, count in floor_slices(len(rooms), FLOORS_PER_BUILDING):
        floor = rooms[first : first + count]
        stratum = f"GCJ {floor[0]['rating']}–{floor[-1]['rating']}"
        for r in floor:
            r["stratum"] = stratum
        print(f"  {stratum}: {count} problems")

    index = [f"0\t{r['id']}\t{r['ms']}\t{r['mb']}\t{r['title']}" for r in rooms]
    kept = ("rating", "tags", "stratum", "checker", "story", "input", "output", "limits", "samples", "tests")
    written = {r["id"]: tidy({k: r[k] for k in kept}) for r in rooms}
    pack_json = {
        "id": "gcj",
        "name": "GCJ",
        "site": "Code Jam archive",
        "address": "https://zibada.guru/gcj/{round}/problems/#{index}",
        "chapters": [{
            "title": d["topic"],
            "realm": d["title"],
            "hue": d["hue"],
            "foes": d["foes"],
            "after_chapter": d["after"],
            "lore": d["lore"],
        }],
    }
    (folder / "pack.json").write_text(json.dumps(pack_json, ensure_ascii=False, indent=2) + "\n")
    (folder / "index.tsv").write_text("\n".join(["# chapter\tid\ttime limit ms\tmemory limit MB\ttitle", *index]) + "\n")
    (folder / "briefs.tsv").write_text("".join(f"{r['id']}\t{r['brief']}\n" for r in rooms))
    (folder / "written.json").write_text(json.dumps(written, ensure_ascii=False, separators=(",", ":")) + "\n")


HC_CHECKERS = {
    "FLOATING_POINT": "close",
    "FLOATING_POINT_1E6": "close",
    "FLOATING_POINT_1E5": "gcj_close_5",
}


def assemble_hacker_cup():
    """Merges tools/packs/hacker_cup/problems.json with its estimated ratings and tags, easiest first."""
    folder = PACKS / "hacker_cup"
    problems = json.loads((folder / "problems.json").read_text())
    tags = table(folder / "tags.tsv")
    ratings = table(folder / "ratings.tsv")
    for name, rows in (("tags.tsv", tags), ("ratings.tsv", ratings)):
        missing = [pid for pid in problems if pid not in rows]
        if missing:
            sys.exit(f"{name} says nothing about {len(missing)} problems: {', '.join(missing[:12])}")

    rooms = []
    for pid, p in problems.items():
        topics = [t for t in tags[pid][0].split(",") if t]
        if not topics:
            topics = ["implementation"]
        checker = HC_CHECKERS.get(p.get("judger") or "", "")
        samples = [test for test in p.get("samples") or [] if len(test) >= 2 and test[0] and test[1]]
        rooms.append({
            "id": pid,
            "year": p["year"],
            "title": clean_inline(p["title"], 120),
            "rating": int(ratings[pid][0]),
            "tags": topics,
            "ms": 15000,
            "mb": 1024,
            "brief": clean_inline(tags[pid][1] if len(tags[pid]) > 1 else "", 150),
            "checker": checker,
            "story": p.get("story") or [],
            "input": p.get("input") or "",
            "output": p.get("output") or "",
            "limits": p.get("limits") or [],
            "samples": len(samples),
            "tests": samples,
        })
    rooms.sort(key=lambda r: (r["rating"], r["year"], r["id"]))

    alone = sum(not r["tests"] for r in rooms)
    print(f"hacker cup merge: {len(rooms)} problems, {alone} without samples")
    for first, count in floor_slices(len(rooms), FLOORS_PER_BUILDING):
        floor = rooms[first : first + count]
        stratum = f"HC {floor[0]['rating']}–{floor[-1]['rating']}"
        for r in floor:
            r["stratum"] = stratum
        print(f"  {stratum}: {count} problems")

    index = [f"0\t{r['id']}\t{r['ms']}\t{r['mb']}\t{r['title']}" for r in rooms]
    kept = ("rating", "tags", "stratum", "checker", "story", "input", "output", "limits", "samples", "tests")
    written = {r["id"]: tidy({k: r[k] for k in kept}) for r in rooms}
    pack_json = {
        "id": "hc",
        "name": "HC",
        "site": "Meta Hacker Cup",
        "address": "https://www.facebook.com/codingcompetitions/hacker-cup",
        "chapters": [
            {
                "title": "Meta Hacker Cup",
                "realm": "Loving Cup Pottery",
                "hue": "#D2876B",
                "foes": ["golem", "beetle"],
                "after_chapter": 0,
                "lore": "A loving cup has two ears, so that a second hand can hold it: fifteen years of Meta Hacker Cup, thrown, fired and gilded.",
            }
        ],
    }
    (folder / "pack.json").write_text(json.dumps(pack_json, ensure_ascii=False, indent=2) + "\n")
    (folder / "index.tsv").write_text("\n".join(["# chapter\tid\ttime limit ms\tmemory limit MB\ttitle", *index]) + "\n")
    (folder / "briefs.tsv").write_text("".join(f"{r['id']}\t{r['brief']}\n" for r in rooms if r["brief"]))
    (folder / "written.json").write_text(json.dumps(written, ensure_ascii=False, separators=(",", ":")) + "\n")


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
    # The full statements, if the pack has them and nothing else has put them in written.json.
    whole = json.loads((folder / "statements.json").read_text()) if folder.name == "cses" else {}
    if whole:
        checkers |= {pid: row[0] for pid, row in table(folder / "checkers.tsv").items()}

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
        if pid in whole:
            # The official examples are the samples, and all tests made for this game are hidden.
            text = whole[pid]
            shown = {given.strip() for given, _ in text["samples"]}
            made = [t[:2] for t in problem.get("tests", []) if t[0].strip() not in shown]
            problem |= {k: text[k] for k in ("story", "input", "output", "limits", "notes")}
            problem |= {"samples": len(text["samples"]), "tests": text["samples"] + made}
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
    if pack.get("credit"):
        out["credit"] = pack["credit"]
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


def stop_if_too_big(path):
    if (size := path.stat().st_size) > MOST_SOURCE:
        sys.exit(f"{path} has {size} bytes, more than the {MOST_SOURCE} that Blood is sure to read: split it, as the tests of CSES are from the others.")


def of_cses(of, yes):
    """The entries of `of`, by problem, that are from CSES, or the others."""
    return {k: v for k, v in of.items() if k.startswith("cses/") == yes}


def write_const(path, name, says, data, namespace="content", tool="build_pack.py"):
    """Writes `data` as JSON into a string constant."""
    # A raw string ends at `"#`, which mazes are full of.
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("#", "\\u0023")
    path.write_text(f'/// Generated by tools/{tool}: {says}\nnamespace {namespace}\n\npub const {name}: str = r#"{text}"#\n')
    print(f"wrote {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}: {path.stat().st_size // 1024} KB")
    stop_if_too_big(path)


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


def build_all(examples):
    """Every pack, the hidden tests kept apart from them, and whether a reference solution got an example wrong."""
    folders = ordered_pack_folders()
    built = [build(folder, examples) for folder in folders]
    packs = [pack for pack, _ in built]
    return packs, hidden_trials(list(zip(folders, packs))), any(bad for _, bad in built)


def write_packs_data(examples):
    packs, trials, bad = build_all(examples)
    write_const(OUT, "PACKS_DATA", "every pack in tools/packs, as JSON. See `content.PackData`.", packs)
    write_const(TRIALS_OUT, "TRIALS_DATA", "hidden tests from each pack's tests.json but that of CSES, by problem, as JSON.", of_cses(trials, False))
    write_const(CSES_TRIALS_OUT, "CSES_TRIALS_DATA", "hidden tests from the tests.json of CSES, by problem, as JSON.", of_cses(trials, True))
    print(f"{sum(map(len, trials.values()))} more hidden tests for {len(trials)} problems")
    stop_if_too_much()
    return bad


def with_trials(packs, trials):
    """The packs with `trials` behind each problem's own tests: the order, and so the case numbers, of `content.load`."""
    return [
        {**pack, "problems": [
            {**p, "tests": p.get("tests", []) + trials[f"{pack['id']}/{p['id']}"]} if f"{pack['id']}/{p['id']}" in trials else p
            for p in pack["problems"]
        ]}
        for pack in packs
    ]


def mask_expected(text):
    """Replaces non-whitespace tokens with same-length '0' masks so smudged cards keep exact token widths."""
    return re.sub(r"\S+", lambda m: "0" * len(m.group(0)), text)


def redact_packs(packs):
    """Strips hidden test inputs and masks hidden expected outputs for the browser bundle."""
    out = []
    for pack in packs:
        problems = []
        for prob in pack["problems"]:
            p = dict(prob)
            if "tests" in p:
                samples = p.get("samples", 0)
                masked = []
                for idx, tc in enumerate(p["tests"]):
                    if idx < samples:
                        masked.append(tc)
                    else:
                        label = tc[2:] if len(tc) > 2 else []
                        masked.append(["", mask_expected(tc[1]), *label])
                p["tests"] = masked
            problems.append(p)
        out.append({**pack, "problems": problems})
    return out


def write_web_packs(path, packs):
    """Writes the packs for the page, and those of CONTEST_PACKS into a file beside it, as all together are more than MOST_SOURCE."""
    packs = redact_packs(packs)
    contests = [pack for pack in packs if pack["id"] in CONTEST_PACKS]
    others = packs[:len(packs) - len(contests)]
    if others + contests != packs:
        sys.exit(f"the packs {', '.join(CONTEST_PACKS)} have to be the last in PACK_ORDER")
    says = "with hidden tests redacted (--redact-hidden)."
    write_const(path, "PACKS_DATA_WEB", f"web packs but for {' and '.join(CONTEST_PACKS)}, {says}", others, "web")
    write_const(path.with_name(f"contest_{path.name}"), "CONTEST_PACKS_DATA_WEB", f"the web packs {' and '.join(CONTEST_PACKS)}, {says}", contests, "web")


def write_records(path, packs):
    """Writes what the grader needs of every problem, each in a record of its own, and those of CSES into a file beside it. See `content.load_one`."""
    records = {}
    for pack in packs:
        for p in pack["problems"]:
            kept = {k: p[k] for k in ("id", "ms", "mb", "checker", "samples", "tests") if p.get(k)}
            text = json.dumps({**kept, "chapter": 0, "title": ""}, ensure_ascii=False, separators=(",", ":")).replace("#", "\\u0023")
            records[f"{pack['id']}/{p['id']}"] = f"{pack['id']}/{p['id']} {len(text.encode())}\n{text}"
    for to, name, whose, some in ((path, "PROBLEMS_DATA", "every problem but those of CSES", of_cses(records, False)),
                                  (path.with_name(f"cses_{path.name}"), "CSES_PROBLEMS_DATA", "every problem of CSES", of_cses(records, True))):
        to.write_text(f"/// Generated by tools/build_pack.py: the tests of {whose}, for `content.load_one`.\nnamespace grader\n\n"
                      f'pub const {name}: str = r#"{"".join(some.values())}"#\n')
        print(f"records {to}: {len(some)} problems, {to.stat().st_size // 1024} KB")
        stop_if_too_big(to)


def pack_meta(packs):
    problems = {}
    for pack in packs:
        pid = pack["id"]
        for prob in pack["problems"]:
            tests = prob.get("tests", [])
            samples = prob.get("samples", 0)
            problems[f"{pid}/{prob['id']}"] = {
                "chapter": prob["chapter"],
                "rating": prob.get("rating", 0),
                "title": prob["title"],
                "hasTrials": len(tests) > 0,
                "sampleCount": samples,
                "hiddenCount": max(0, len(tests) - samples),
                "timeLimitMs": prob["ms"],
                "memoryLimitMb": prob["mb"],
            }
    return {"problems": problems}


def main():
    args = sys.argv[1:]
    redact_out = None
    meta_out = None
    records_out = None
    examples = None
    i = 0
    while i < len(args):
        if args[i] == "--fetch":
            FETCH[args[i + 1]](PACKS / args[i + 1])
            i += 2
        elif args[i] == "--assemble-cf":
            assemble_codeforces()
            i += 1
        elif args[i] == "--assemble-gcj":
            assemble_codejam()
            i += 1
        elif args[i] == "--assemble-hc":
            assemble_hacker_cup()
            i += 1
        elif args[i] == "--check":
            examples = json.loads(pathlib.Path(args[i + 1]).read_text())
            i += 2
        elif args[i] == "--redact-hidden":
            redact_out = pathlib.Path(args[i + 1])
            i += 2
        elif args[i] == "--meta":
            meta_out = pathlib.Path(args[i + 1])
            i += 2
        elif args[i] == "--records":
            records_out = pathlib.Path(args[i + 1])
            i += 2
        else:
            sys.exit(f"unknown argument: {args[i]}")
    if redact_out is None and meta_out is None and records_out is None:
        sys.exit(write_packs_data(examples))
    packs, trials, bad = build_all(examples)
    whole = with_trials(packs, trials)
    if redact_out is not None:
        redact_out.parent.mkdir(parents=True, exist_ok=True)
        write_web_packs(redact_out, whole)
    if meta_out is not None:
        meta_out.parent.mkdir(parents=True, exist_ok=True)
        meta_out.write_text(json.dumps(pack_meta(whole), indent=2) + "\n")
        print(f"meta {meta_out}: {len(packs)} pack(s)")
    if records_out is not None:
        write_records(records_out, whole)
    sys.exit(bad)


if __name__ == "__main__":
    main()
