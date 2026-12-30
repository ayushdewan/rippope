#!/usr/bin/env python3
"""Makes the large tests, which slow solutions fail: resources/large/<pack>/<id>.zst from the scripts in tools/large, and the list
of them, pkg/content/large_data.blood.

usage: tools/build_large.py [ID...]           make all, or only these (cf/1198B), and leave the others on the list as they are
       tools/build_large.py --check           is everything on the list there and right, and nothing else? Needs no compiler
       tools/build_large.py --time [ID...]    is there room for right solutions and none for slow ones? Only on a quiet computer
       tools/build_large.py --totals FILE [ID...]   the time of a whole run, small tests and large one, as a table

Making needs clang++, rustc, python3 and zstd. A file is what `zstd -19` makes of "<bytes of the input> <bytes of the answer>\\n",
the input and the answer.
"""
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import re
import resource
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_pack import OUT, TRIALS_OUT, with_trials, write_const  # noqa: E402
from test_data import LARGE, ROOT, stop_if_too_much  # noqa: E402

SCRIPTS = ROOT / "tools" / "large"
LIST = ROOT / "pkg" / "content" / "large_data.blood"
MAX_PACKED, MAX_UNPACKED = 150_000, 8_000_000
# `cin` needs about 0.2 s for a megabyte on a Mac, which a short limit does not have.
MAX_INPUT_IN_A_HURRY, HURRY_MS = 2_000_000, 2000
# How much of the limit the slowest right solution may take, and the plain slow one has to.
MOST_FOR_RIGHT, LEAST_FOR_SLOW = 0.4, 1.5
PYTHON = next((p for p in ("/opt/homebrew/bin/python3", "/usr/bin/python3") if os.path.exists(p)), "python3")


class Refused(Exception):
    pass


def tool(name, *places):
    found = next((p for p in map(os.path.expanduser, places) if os.path.exists(p)), None) or shutil.which(name)
    if not found:
        raise Refused(f"{name} is not on this computer")
    return found


def zstd():
    return shutil.which("zstd") or next((p for p in ("/opt/homebrew/bin/zstd", "/usr/local/bin/zstd") if os.path.exists(p)), None)


def read_const(path):
    """The data `write_const` wrote."""
    return json.loads(re.search(r'r#"(.*)"#', path.read_text(), re.S).group(1))


def script_of(id):
    folder = SCRIPTS / id.replace("/", "-", 1)
    if not (folder / "make.py").exists():
        sys.exit(f"there is no {folder.relative_to(ROOT)}/make.py")
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("make_" + re.sub(r"\W", "_", id), folder / "make.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.ID != id:
        sys.exit(f"{folder.relative_to(ROOT)}/make.py says it is {module.ID}")
    return folder, module


def compiled(source, into):
    """The command that runs a program, built as pkg/lang/specs.blood has the game build it."""
    out = into / source.name.replace(".", "_")
    env = dict(os.environ)
    where = into
    if source.suffix == ".py":
        command, runs = [PYTHON, "-c", "import ast, sys; ast.parse(open(sys.argv[1]).read())", str(source)], [PYTHON, str(source)]
    elif source.suffix == ".cpp":
        header = into / "bits" / "stdc++.h"
        header.parent.mkdir(exist_ok=True)
        says = re.search(r'const BITS_STDCPP: str = (".*")', (ROOT / "pkg" / "lang" / "specs.blood").read_text()).group(1)
        header.write_text(json.loads(says))
        command, runs = [tool("clang++", "/usr/bin/clang++"), "-std=c++20", "-O2", "-I", str(into), str(source), "-o", str(out)], [str(out)]
    elif source.suffix == ".rs":
        command, runs = [tool("rustc", "~/.cargo/bin/rustc"), "--edition=2021", "-O", str(source), "-o", str(out)], [str(out)]
    else:
        where = into / "blood"
        where.mkdir(exist_ok=True)
        (where / "package.blood").write_text('Package {\n    name: "solution"\n    entry: "solution.main"\n}\n')
        shutil.copy(source, where / "solution.blood")
        command, runs = [tool("blood", "~/.blood/bin/blood"), "build", "solution.main", "-o", str(out)], [str(out)]
        env |= {"BLOOD_CC": "/usr/bin/clang", "PATH": "/usr/bin:" + env["PATH"]}
    done = subprocess.run(command, cwd=where, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        raise Refused(f"{source.name} does not compile:\n{(done.stdout + done.stderr)[-2000:]}")
    return runs


def run(command, given, seconds):
    """What a program prints, or nothing if it failed or used up its `seconds` of processor time, and how many it took."""
    with tempfile.TemporaryFile() as stdin, tempfile.TemporaryFile() as stdout:
        stdin.write(given.encode())
        stdin.seek(0)
        most = math.ceil(seconds)
        p = subprocess.Popen(command, stdin=stdin, stdout=stdout, stderr=subprocess.DEVNULL,
                             preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CPU, (most, most + 1)))
        _, status, used = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        stdout.seek(0)
        return stdout.read().decode() if p.returncode == 0 else None, used.ru_utime + used.ru_stime


def printed(name, command, given):
    out, took = run(command, given, 120)
    if not (out or "").split():
        raise Refused(f"{name} failed or found no end after {took:.0f} s of processor time")
    return out


def made(id, into, problem):
    """The entry on the list for a large test and its packed bytes, after everything about it is proven."""
    folder, script = script_of(id)
    if problem is None or problem.get("checker"):
        raise Refused("the game has no such problem" if problem is None else f"more than one answer is right, {problem['checker']} judges it")
    if script.LIMIT_MS > problem["ms"] or id.startswith("cf/") and script.LIMIT_MS != problem["ms"]:
        raise Refused(f"its limit is {script.LIMIT_MS} ms, that of the problem {problem['ms']} ms")
    programs = {name: compiled(folder / name, into) for name in ("right.cpp", "right.py", "right.rs", "slow.cpp")}

    # The slow way shares no ideas with the right ones, so where it agrees with them, all are right.
    small = script.make(script.SMALL)
    answers = {name: printed(f"{name} on the small version", command, small).split() for name, command in programs.items()}
    if different := [name for name in answers if answers[name] != answers["right.cpp"]]:
        raise Refused(f"on the small version {', '.join(different)} and right.cpp do not agree")

    given = script.make()
    answer = printed("right.cpp", programs["right.cpp"], given)
    if printed("right.py", programs["right.py"], given).split() != answer.split():
        raise Refused("right.py and right.cpp do not agree")
    answer = "\n".join(line.rstrip() for line in answer.rstrip().split("\n")) + "\n"

    given_bytes, answer_bytes = given.encode(), answer.encode()
    raw = f"{len(given_bytes)} {len(answer_bytes)}\n".encode() + given_bytes + answer_bytes
    # From a file, not a pipe: only then does the packed file say how long its contents are.
    (into / "raw").write_bytes(raw)
    packed = subprocess.run([tool("zstd", zstd() or ""), "-19", "--single-thread", "-q", "-c", str(into / "raw")], capture_output=True, check=True).stdout
    print(f"{id}: input {len(given_bytes) / 1e6:.2f} MB, answer {len(answer_bytes) / 1e6:.2f} MB, packed {len(packed) / 1e3:.1f} KB", flush=True)
    if len(packed) > MAX_PACKED:
        raise Refused(f"packed it is {len(packed)} bytes, more than {MAX_PACKED}")
    if len(raw) > MAX_UNPACKED:
        raise Refused(f"unpacked it is {len(raw)} bytes, more than {MAX_UNPACKED}")
    if len(given_bytes) > MAX_INPUT_IN_A_HURRY and script.LIMIT_MS < HURRY_MS:
        raise Refused(f"its input is {len(given_bytes)} bytes, too much to read within {script.LIMIT_MS} ms")
    return {"id": id, "file": f"{id}.zst", "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "packed": len(packed),
            "ms": script.LIMIT_MS, "size": script.SIZE}, packed


def problems():
    """Every problem of the game with all its small tests, by id."""
    packs = with_trials(read_const(OUT), read_const(TRIALS_OUT))
    return {f"{pack['id']}/{p['id']}": p for pack in packs for p in pack["problems"]}


def build(ids):
    known, entries, files, bad = problems(), {}, {}, []
    for id in ids or sorted(script_id(f) for f in SCRIPTS.glob("*/make.py")):
        with tempfile.TemporaryDirectory() as into:
            try:
                entries[id], files[id] = made(id, pathlib.Path(into), known.get(id))
            except Refused as why:
                bad.append(id)
                print(f"REFUSED {id}: {why}", flush=True)
    if bad:
        sys.exit(f"nothing is written: {', '.join(bad)}")
    if ids and LIST.exists():
        entries = {e["id"]: e for e in read_const(LIST)} | entries
    for id, packed in files.items():
        path = LARGE / f"{id}.zst"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(packed)
    listed = [entries[id] for id in sorted(entries)]
    write_const(LIST, "LARGE_DATA", "the large tests, as JSON. See `content.LargeData`.", listed, tool="build_large.py")
    for path in there() - {LARGE / e["file"] for e in listed}:
        path.unlink()
        print(f"removed {path.relative_to(ROOT)}, which is not on the list")
    print(f"{len(listed)} large tests, {sum(e['packed'] for e in listed) / 1e3:.0f} KB packed, {sum(e['bytes'] for e in listed) / 1e6:.1f} MB unpacked")
    stop_if_too_much()


def script_id(make):
    return make.parent.name.replace("-", "/", 1)


def there():
    return {p for p in LARGE.rglob("*") if p.is_file() and p.name != ".DS_Store"}


def unpacked(entry):
    return subprocess.run([zstd(), "-d", "-q", "-c", str(LARGE / entry["file"])], capture_output=True).stdout


def split(raw):
    """The input and the answer in an unpacked file, or nothing if its first line does not fit."""
    first, _, rest = raw.partition(b"\n")
    sizes = first.split(b" ")
    if len(sizes) != 2 or not all(s.isdigit() for s in sizes) or int(sizes[0]) + int(sizes[1]) != len(rest):
        return None
    return rest[:int(sizes[0])].decode(), rest[int(sizes[0]):].decode()


def check():
    entries, wrong = read_const(LIST), []
    paths = {LARGE / e["file"]: e for e in entries}
    wrong += [f"{p.relative_to(ROOT)} is not on the list" for p in sorted(there() - set(paths))]
    for path, e in paths.items():
        name = path.relative_to(ROOT)
        if not path.exists():
            wrong.append(f"{name} is missing")
        elif path.stat().st_size != e["packed"]:
            wrong.append(f"{name} has {path.stat().st_size} bytes, the list says {e['packed']}")
        elif zstd():
            raw = unpacked(e)
            if len(raw) != e["bytes"] or hashlib.sha256(raw).hexdigest() != e["sha256"] or split(raw) is None:
                wrong.append(f"{name} does not hold what the list says")
    if wrong:
        sys.exit("\n".join(wrong) + "\ntools/build_large.py makes the large tests anew")
    print(f"{len(entries)} large tests are there{'' if zstd() else ', but without zstd nobody looked inside'}")
    stop_if_too_much()


def right_programs(folder, into):
    """The command for each right solution here. Blood is left out where it is not installed."""
    out = {}
    for source in sorted(folder.glob("right.*")):
        try:
            out[source.name] = compiled(source, into)
        except Refused as why:
            print(f"  without {source.name}: {why}")
    return out


def chosen(ids):
    entries = {e["id"]: e for e in read_const(LIST)}
    if missing := [id for id in ids if id not in entries]:
        sys.exit(f"not on the list: {', '.join(missing)}")
    return [entries[id] for id in ids or entries]


def least(command, given, answer, seconds):
    """The least processor time of three runs. One that is cut off is slow enough to stop there."""
    times = []
    for _ in range(3):
        out, took = run(command, given, seconds)
        if out is None or out.split() != answer.split():
            return took, "cut off" if out is None and took >= seconds * 0.95 else "WRONG"
        times.append(took)
    return min(times), "right"


def time(ids):
    print(f"load {os.getloadavg()[0]:.1f}. Above about 4 the times are too high.")
    bad = []
    for e in chosen(ids):
        folder, limit = script_of(e["id"])[0], e["ms"] / 1000
        given, answer = split(unpacked(e))
        with tempfile.TemporaryDirectory() as into:
            into = pathlib.Path(into)
            right = {name: least(command, given, answer, 3 * limit) for name, command in right_programs(folder, into).items()}
            slow = least(compiled(folder / "slow.cpp", into), given, answer, 3 * limit)
        slowest = max(t for t, _ in right.values())
        good = all(how == "right" for _, how in right.values()) and slowest < MOST_FOR_RIGHT * limit and slow[0] > LEAST_FOR_SLOW * limit and slow[1] != "WRONG"
        bad += [] if good else [e["id"]]
        times = ", ".join(f"{name} {t * 1000:.0f} ms{'' if how == 'right' else ' ' + how}" for name, (t, how) in {**right, "slow.cpp": slow}.items())
        print(f"{'ok  ' if good else 'BAD '} {e['id']}, limit {e['ms']} ms: {times}. Slowest right one {slowest / limit:.0%}, slow one {slow[0] / limit:.0%}", flush=True)
    if bad:
        sys.exit(f"right solutions must stay under {MOST_FOR_RIGHT:.0%} of the limit and the slow one go over {LEAST_FOR_SLOW:.0%}: {', '.join(bad)}")


def totals(path, ids):
    known, rows = problems(), ["problem\tlanguage\tseconds\ttests\tof these the large one"]
    for e in chosen(ids):
        given, answer = split(unpacked(e))
        tests = [(t[0], t[1]) for t in known[e["id"]].get("tests", [])]
        with tempfile.TemporaryDirectory() as into:
            for name, command in right_programs(script_of(e["id"])[0], pathlib.Path(into)).items():
                big, how = least(command, given, answer, 60)
                took, wrong = 0, 0
                for text, wanted in tests:
                    out, t = run(command, text + "\n", 60)
                    took += t
                    wrong += out is None or out.split() != wanted.split()
                if wrong or how != "right":
                    sys.exit(f"{e['id']}, {name}: {wrong} of {len(tests)} small tests wrong, the large one {how}")
                rows.append(f"{e['id']}\t{name.removeprefix('right.')}\t{took + big:.2f}\t{len(tests) + 1}\t{big:.2f}")
                print(rows[-1], flush=True)
    pathlib.Path(path).write_text("\n".join(rows) + "\n")


def main():
    args = sys.argv[1:]
    if args[:1] == ["--check"] and len(args) == 1:
        check()
    elif args[:1] == ["--time"]:
        time(args[1:])
    elif args[:1] == ["--totals"] and len(args) > 1:
        totals(args[1], args[2:])
    elif any(a.startswith("-") for a in args):
        sys.exit(__doc__)
    else:
        build(args)


if __name__ == "__main__":
    main()
