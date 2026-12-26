#!/usr/bin/env python3
"""Builds pkg/content/packs_data.blood, the problems the game has, from the folders in tools/packs.

usage: tools/build_pack.py                         build from what is here
       tools/build_pack.py --check examples.json   also compare the reference solutions with {task: [[input, output]]}
       tools/build_pack.py --fetch cses            first get the task index from the site again

A pack is a folder with:
  pack.json     its id, name, site and chapters. A chapter may open `after` another, and names two kinds of foes
  index.tsv     every problem in order: chapter, id, limits, title
  briefs.tsv    a line about each problem, written for this game
  written.json  problems with a statement of their own, and tests written by hand
  trials.py     made inputs and the reference solutions that answer them, and which checker judges a problem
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


FETCH = {"cses": fetch_cses}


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
    return {k: v for k, v in problem.items() if v not in ("", [], None)}


def build(folder, examples):
    pack = json.loads((folder / "pack.json").read_text())
    titles = [c["title"] for c in pack["chapters"]]
    chapters = [{
        "title": c["title"], "realm": c["realm"], "hue": int(c["hue"].lstrip("#"), 16), "foes": c["foes"],
        **({"after": titles.index(c["after"])} if "after" in c else {}),
    } for c in pack["chapters"]]
    briefs = dict(line.split("\t", 1) for line in (folder / "briefs.tsv").read_text().splitlines() if "\t" in line)
    written = json.loads((folder / "written.json").read_text())
    module = trials_of(folder)
    trials = {str(k): v for k, v in module.answers().items()} if module else {}
    checkers = {str(k): v for k, v in module.CHECKERS.items()} if module else {}
    bad = module.check(examples) if module and examples else 0
    problems = []
    for line in (folder / "index.tsv").read_text().splitlines():
        if line.startswith("#"):
            continue
        chapter, pid, ms, mb, title = line.split("\t")
        assert not re.search(r"[/:,\s]", pid), f"{pid!r} cannot be an id"
        problem = {"id": pid, "chapter": int(chapter), "title": title, "ms": int(ms), "mb": int(mb), "brief": briefs.get(pid, "").strip(), "checker": checkers.get(pid)}
        if pid in written:
            problem |= written[pid]
        elif pid in trials:
            given, wanted, tests = trials[pid]
            problem |= {"input": given.replace("10^9", "10⁹"), "output": wanted.replace("10^9", "10⁹"), "samples": 1, "tests": tests}
        problems.append(tidy(problem))
    assert len({p["id"] for p in problems}) == len(problems)
    tests = sum(len(p.get("tests", [])) for p in problems)
    print(f"{pack['id']}: {len(problems)} problems, {sum('tests' in p for p in problems)} with {tests} tests, {bad} mismatches")
    return {**{k: pack[k] for k in ("id", "name", "site", "address")}, "chapters": chapters, "problems": problems}, bad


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


def pack_meta(packs):
    problems = {}
    for pack in packs:
        pid = pack["id"]
        for prob in pack["problems"]:
            tests = prob.get("tests", [])
            samples = prob.get("samples", 0)
            problems[f"{pid}/{prob['id']}"] = {
                "chapter": prob["chapter"],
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
    examples = None
    i = 0
    while i < len(args):
        if args[i] == "--fetch":
            FETCH[args[i + 1]](PACKS / args[i + 1])
            i += 2
        elif args[i] == "--check":
            examples = json.loads(pathlib.Path(args[i + 1]).read_text())
            i += 2
        elif args[i] == "--redact-hidden":
            redact_out = pathlib.Path(args[i + 1])
            i += 2
        elif args[i] == "--meta":
            meta_out = pathlib.Path(args[i + 1])
            i += 2
        else:
            sys.exit(f"unknown argument: {args[i]}")
    built = [build(folder, examples) for folder in sorted(PACKS.iterdir()) if (folder / "pack.json").exists()]
    packs = [pack for pack, _ in built]
    if redact_out is not None:
        redacted = redact_packs(packs)
        text = json.dumps(redacted, ensure_ascii=False, separators=(",", ":")).replace("#", "\\u0023")
        redact_out.parent.mkdir(parents=True, exist_ok=True)
        redact_out.write_text(f'/// Generated by tools/build_pack.py --redact-hidden: web packs with hidden tests redacted.\nnamespace web\n\npub const PACKS_DATA_WEB: str = r#"{text}"#\n')
        print(f"redacted {redact_out}: {len(text) // 1024} KB")
    if meta_out is not None:
        meta_out.parent.mkdir(parents=True, exist_ok=True)
        meta_out.write_text(json.dumps(pack_meta(packs), indent=2) + "\n")
        print(f"meta {meta_out}: {len(packs)} pack(s)")
    if redact_out is None and meta_out is None:
        # A raw string ends at `"#`, which mazes are full of.
        text = json.dumps(packs, ensure_ascii=False, separators=(",", ":")).replace("#", "\\u0023")
        OUT.write_text(f'/// Generated by tools/build_pack.py: every pack in tools/packs, as JSON. See `content.PackData`.\nnamespace content\n\npub const PACKS_DATA: str = r#"{text}"#\n')
        print(f"{len(text) // 1024} KB")
    sys.exit(any(bad for _, bad in built))


if __name__ == "__main__":
    main()
