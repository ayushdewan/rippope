#!/usr/bin/env python3
"""Everything that has to hold before a change is kept. CI runs the same, and `--hook` makes git do it too.

usage: tools/check.py [types] [deps] [tests] [desktop] [web] [backend]    all of them if none is named
       tools/check.py --hook                                              check types and dependencies before every commit
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
ENV = {
    **os.environ,
    "PATH": os.pathsep.join([
        os.environ["PATH"],
        "/opt/homebrew/opt/lld/bin",
        "/opt/homebrew/bin",
        "/usr/bin",
        str(pathlib.Path.home() / ".blood" / "bin"),
    ]),
}

# What each part may use. `blood check` does not refuse a package that is used without being declared, so this is
# the only thing that keeps the layers apart. Think twice before adding to it.
ALLOWED = {
    "pkg/piece_table": [],
    "pkg/lang": [],
    "pkg/vault": [],
    "pkg/game": [],
    "pkg/sfx": ["audio"],
    "pkg/render": ["ui", "bgpu", "bgpu_core", "bgpu_types"],
    "pkg/editor": ["pkg/lang", "pkg/piece_table", "syntax"],
    "pkg/judge": ["pkg/lang", "diff"],
    "pkg/viz": ["pkg/judge"],
    "pkg/content": ["pkg/lang", "pkg/judge"],
    "pkg/campaign": ["pkg/content"],
    # The features may use the shell's shared looks and names, but never one another.
    "app/rippope/map": ["app/rippope", "pkg/campaign", "pkg/content", "pkg/render", "ui"],
    "app/rippope/prefs": ["app/rippope", "pkg/lang", "pkg/render", "ui"],
    "app/rippope/debug": ["app/rippope", "pkg/content", "pkg/judge", "pkg/viz", "pkg/lang", "pkg/editor", "pkg/piece_table", "pkg/render", "ui"],
    "app/rippope/run": ["app/rippope", "pkg/campaign", "pkg/content", "pkg/judge", "pkg/lang", "pkg/render", "ui"],
    "app/rippope/edit": ["app/rippope", "pkg/vault", "pkg/game", "pkg/lang", "pkg/editor", "pkg/piece_table", "pkg/viz", "syntax", "ui"],
    "app/rippope/dev": ["app/rippope", "pkg/render", "ui"],
    "app/rippope": ["app/rippope/map", "app/rippope/prefs", "app/rippope/debug", "app/rippope/run", "app/rippope/edit", "app/rippope/dev", "pkg/vault", "pkg/campaign",
                    "pkg/content", "pkg/judge", "pkg/lang", "pkg/editor", "pkg/piece_table", "pkg/game", "pkg/sfx", "pkg/render", "syntax", "image", "ui", "bgpu"],
    "app/web": ["app/rippope", "app/rippope/edit", "app/rippope/run", "app/rippope/prefs", "pkg/content", "pkg/vault", "pkg/sfx", "pkg/render", "pkg/lang", "pkg/judge", "ui"],
    "app/grader": ["pkg/content", "pkg/judge", "pkg/lang"],
}


_PKGS_FETCHED = False


def blood(*args, start=False, **more):
    """Runs Blood to its end, or with `start` only starts it."""
    return (subprocess.Popen if start else subprocess.run)(["blood", *args], cwd=ROOT, env=ENV, **more)


def ensure_blood_pkgs():
    # A fresh clone has none of Blood's own packages yet.
    global _PKGS_FETCHED
    if _PKGS_FETCHED:
        return True
    if blood("pkg", "fetch", stdout=subprocess.DEVNULL).returncode != 0:
        return False
    _PKGS_FETCHED = True
    return True


def ensure_web_packs():
    # These five are gitignored build inputs.
    web_packs = ROOT / "app" / "web" / "packs_web.blood"
    meta = ROOT / "convex" / "lib" / "packs_meta.json"
    records = ROOT / "app" / "grader" / "problems_data.blood"
    others = (web_packs.with_name("contest_packs_web.blood"), records.with_name("cses_problems_data.blood"))
    if all(path.exists() for path in (web_packs, meta, records, *others)):
        return True
    return subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_pack.py"), "--redact-hidden", str(web_packs), "--meta", str(meta), "--records", str(records)],
        cwd=ROOT,
        env=ENV,
    ).returncode == 0


def ensure_grader():
    grader = ROOT / "convex" / "grader.wasm"
    if grader.exists():
        return True
    return ensure_blood_pkgs() and blood(
        "build",
        "grader",
        "--target",
        "wasm32-unknown-unknown",
        "--emit",
        "cdylib",
        "-o",
        str(grader),
    ).returncode == 0


def types():
    if not ensure_blood_pkgs() or not ensure_web_packs():
        return False
    return blood("check").returncode == 0


# The tests that allow only so much real time are marked `@tag("real_time")`, and this is how many there are.
REAL_TIME = "real_time"
REAL_TIME_TESTS = 7
# What went wrong with the tests: for each that failed its name, the place and the first lines of what it printed.
FAILED_TESTS = []


def blood_test(*args):
    """Runs tests and returns whether all passed, and how many were picked. Adds those that failed to FAILED_TESTS."""
    # A test may print anything, and half a letter must not end this.
    run = blood("test", *args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", start=True)
    name, picked, more = "", None, 0
    for line in run.stdout:
        print(line, end="", flush=True)
        if test := re.match(r"(\S.*) \(depth \d+, ", line):
            name = test[1]
        elif re.match(r"  \w+ cases=\d+: ", line):
            # "fail", or "timeout".
            FAILED_TESTS.extend([name, line.rstrip()[:400]])
            more = 5
        elif line.startswith("refused "):
            # It could not be built.
            FAILED_TESTS.append(line.rstrip()[:400])
            more = 5
        elif line.startswith("  rerun: "):
            more = 0
        elif summary := re.search(r"\blisted=.*\bpicked=(\d+)", line):
            picked = int(summary[1])
        elif line.startswith("blood failure: "):
            # The place, which comes after all that the test printed, and then the two sides that differ.
            FAILED_TESTS.append(f"  {line.rstrip()[:400]}")
            more = 2
        elif more and line.strip():
            FAILED_TESTS.append(f"  {line.rstrip()[:400]}")
            more -= 1
    return run.wait() == 0, picked


def real_time_tests():
    """Beside hundreds of others that compile and run programs these would mostly wait for their turn, and fail on a computer
    with few cores although nothing is slow. So they run after them."""
    good, picked = blood_test("--tag", REAL_TIME)
    if not good:
        return False
    if picked != REAL_TIME_TESTS:
        wrong = f"{picked} tests are marked {REAL_TIME} instead of {REAL_TIME_TESTS}. If that is meant to be, change it in tools/check.py."
        print(wrong)
        FAILED_TESTS.append(wrong)
        return False
    return True


def tests():
    if not ensure_blood_pkgs() or not ensure_web_packs():
        return False
    rest, _ = blood_test("--skip-tag", REAL_TIME)
    return real_time_tests() and rest


def test_data():
    """The large tests are as listed, and all test data together stays under its limit."""
    return subprocess.run([sys.executable, str(ROOT / "tools" / "build_large.py"), "--check"], cwd=ROOT, env=ENV).returncode == 0


def desktop():
    if not test_data() or not ensure_blood_pkgs() or not ensure_web_packs():
        return False
    with tempfile.TemporaryDirectory() as out:
        return blood("build", "app/rippope", "-o", f"{out}/rippope").returncode == 0


def web():
    if not test_data() or not ensure_blood_pkgs():
        return False
    return subprocess.run([ROOT / "tools" / "build_web.py"], cwd=ROOT, env=ENV).returncode == 0


def stress():
    return subprocess.run([sys.executable, str(ROOT / "tools" / "stress_debug.py")], cwd=ROOT, env=ENV).returncode == 0


def backend():
    if not ensure_web_packs() or not ensure_grader():
        return False
    specs_text = (ROOT / "pkg" / "lang" / "specs.blood").read_text()
    proto_text = (ROOT / "convex" / "lib" / "protocol.ts").read_text()

    blood_caps = {}
    for block in re.findall(r"const (?:CPP|PYTHON|BLOOD|RUST): Spec = Spec \{.*?\n\}", specs_text, re.S):
        lang_id = re.search(r'id:\s*"([^"]+)"', block).group(1)
        ext = re.search(r'ext:\s*"([^"]+)"', block).group(1)
        judge = re.search(r"in_browser:\s*(true|false)", block).group(1) == "true"
        trace = re.search(r"traces_in_browser:\s*(true|false)", block).group(1) == "true"
        blood_caps[lang_id] = (ext, judge, trace)

    ts_caps = {}
    for m in re.finditer(
        r'(\w+):\s*\{\s*ext:\s*"([^"]+)",\s*compileLimitMs:\s*[\d_]+,\s*judgeEnabled:\s*(true|false),\s*traceEnabled:\s*(true|false)\s*\}',
        proto_text,
    ):
        ts_caps[m.group(1)] = (m.group(2), m.group(3) == "true", m.group(4) == "true")

    if blood_caps != ts_caps:
        print(f"Language capability mismatch:\n  specs.blood: {blood_caps}\n  protocol.ts: {ts_caps}")
        return False

    legacy_workers = [
        "web/clang-worker.js",
        "web/run-worker.js",
        "web/python-worker.js",
        "web/harness.py",
        "web/judge.js",
    ]
    leftover = [p for p in legacy_workers if (ROOT / p).exists()]
    if leftover:
        print(f"Legacy browser worker files must stay removed: {leftover}")
        return False

    for cmd in (
        [sys.executable, str(ROOT / "tools" / "sync_sandbox_assets.py"), "--check"],
        ["npm", "run", "typecheck:convex"],
        ["npm", "run", "test:backend"],
        ["npx", "tsc", "-p", "web/tsconfig.json", "--noEmit"],
        [sys.executable, "-B", str(ROOT / "sandbox" / "test_runner.py")],
    ):
        if subprocess.run(cmd, cwd=ROOT, env=ENV).returncode != 0:
            return False
    return True


def deps():
    """Compares what the code really uses, and what the manifests say, with ALLOWED."""
    if not ensure_blood_pkgs() or not ensure_web_packs():
        return False
    names = {}
    for name, digest in re.findall(r'name: "([^"]+)".*?hash: "blake3:(\w+)"', (ROOT / "package.lock").read_text(), re.S):
        # `ui.tokens` comes with `ui`, and `audio.sfx` with `audio`.
        names[f".blood/pkgs/{digest}"] = name.split(".")[0]
    for manifest in ROOT.glob("vendor/bgpu/pkg/*/package.blood"):
        names[str(manifest.parent.relative_to(ROOT))] = re.search(r'name: "([^"]+)"', manifest.read_text()).group(1)

    def part(path):
        """The entry of ALLOWED a folder belongs to, or the name of the package from elsewhere."""
        inside = [p for p in ALLOWED if path == p or path.startswith(p + "/")]
        if inside:
            return max(inside, key=len)
        outside = [p for p in names if path == p or path.startswith(p + "/")]
        return names[max(outside, key=len)] if outside else path

    found = blood("map", "--deps", "--json", "--limit", "1000000", capture_output=True, text=True)
    if found.returncode != 0:
        if found.stderr:
            print(found.stderr, end="", file=sys.stderr)
        if found.stdout:
            print(found.stdout, end="", file=sys.stderr)
        return False
    data = json.loads(found.stdout)
    if "deps" not in data:
        print("blood map did not return a 'deps' list", file=sys.stderr)
        return False
    used = {}
    for edge in data["deps"]:
        a, b = part(edge["from"]), part(edge["to"])
        if a in ALLOWED and a != b:
            used.setdefault(a, set()).add(b)
    good = len(used) > 3
    if not good:
        print("blood map listed almost no dependencies; has its output changed?")
    for a in sorted(ALLOWED):
        for b in sorted(used.get(a, set()) - set(ALLOWED[a])):
            good = False
            print(f"{a} uses {b}, which is not allowed. See ALLOWED in tools/check.py.")
    for manifest in [*ROOT.glob("pkg/*/package.blood"), *ROOT.glob("app/*/package.blood")]:
        a = str(manifest.parent.relative_to(ROOT))
        if a not in ALLOWED:
            good = False
            print(f"{a} is missing from ALLOWED in tools/check.py.")
            continue
        declared = {f"pkg/{n}" if (ROOT / "pkg" / n).is_dir() else f"app/{n}" if (ROOT / "app" / n).is_dir() else n.split(".")[0]
                    for n in re.findall(r'Dep \{\s*name: "([^"]+)"', manifest.read_text())}
        # A folder inside a package comes with it.
        needed = {"/".join(b.split("/")[:2]) for p in ALLOWED if p == a or p.startswith(a + "/") for b in used.get(p, set())} - {a}
        for b in sorted(needed - declared):
            good = False
            print(f"{a} uses {b} without declaring it in its package.blood.")
        for b in sorted(declared - needed):
            good = False
            print(f"{a} declares {b} and never uses it.")
    return good


DEFAULT_STEPS = ["types", "deps", "tests", "desktop", "web", "backend"]
STEPS = {"types": types, "deps": deps, "tests": tests, "desktop": desktop, "web": web, "backend": backend, "stress": stress}


def note(name, good, seconds):
    """On GitHub, tells how a part went in a note. Those can be read without a login, unlike the log."""
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    lines = [f"{'ok' if good else 'FAIL'} {name}, {seconds:.0f} s"]
    if name == "tests" and not good:
        lines += FAILED_TESTS
    text = "\n".join(lines).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::{'notice' if good else 'error'} title=check::{text}", flush=True)


def main():
    if sys.argv[1:] == ["--hook"]:
        hook = pathlib.Path(subprocess.check_output(["git", "rev-parse", "--git-path", "hooks/pre-commit"], cwd=ROOT, text=True).strip())
        hook = hook if hook.is_absolute() else ROOT / hook
        if hook.exists():
            sys.exit(f"{hook} is there already")
        hook.parent.mkdir(parents=True, exist_ok=True)
        hook.write_text("#!/bin/sh\nexec python3 tools/check.py types deps\n")
        hook.chmod(0o755)
        return
    wanted = sys.argv[1:] or DEFAULT_STEPS
    if unknown := set(wanted) - set(STEPS):
        sys.exit(f"no such check: {', '.join(sorted(unknown))}\n\n{__doc__}")
    failed = []
    for name in wanted:
        start = time.monotonic()
        good = STEPS[name]()
        seconds = time.monotonic() - start
        print(f"{'ok  ' if good else 'FAIL'} {name}, {seconds:.0f} s", flush=True)
        note(name, good, seconds)
        if not good:
            failed.append(name)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
