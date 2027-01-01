#!/usr/bin/env python3
"""Has the game itself judge the programs in tools/large: every slow one must run out of time, or of memory, and have no score, every right one
must pass, with nearly full points since scores are held against these very programs.

usage: tools/prove_large.py [--app PATH] [--totals FILE] [ID...]     all problems if none is named; builds the game without --app

Times are processor time, so a busy computer does no harm, but they are only worth keeping from a quiet one. --totals writes for every
right program how long all tests of a run took together, as tab-separated values.
"""
import argparse
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
LARGE = ROOT / "tools" / "large"
LEAST_SCORE = 90
ENV = {**os.environ, "PATH": os.pathsep.join([os.environ["PATH"], "/opt/homebrew/bin", str(pathlib.Path.home() / ".blood" / "bin")])}


def judged(app, problem, files, tries=3):
    """What the game says about each file: verdict, tests passed, tests in all, slowest and total milliseconds, score, and its words."""
    done = subprocess.run([app, "--judge", problem, *map(str, files)], cwd=ROOT, env=ENV, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"{problem}: the game gave up\n{done.stderr[-2000:]}")
    out = {}
    for line in done.stdout.splitlines():
        name, verdict, passed, total, most, everything, score, words = line.split("\t")
        # On an overloaded computer a compiler can need longer than the judge waits for it, which says nothing about the program.
        if verdict == "ERR" and tries > 1:
            print(f"again {problem} {pathlib.Path(name).name}: {done.stderr.strip().splitlines()[-1]}", flush=True)
            out |= judged(app, problem, [name], tries - 1)
            continue
        out[pathlib.Path(name).name] = (verdict, int(passed), int(total), int(most), int(everything), None if score == "-" else int(score), words)
    return out


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--app")
    ask.add_argument("--totals", type=pathlib.Path)
    ask.add_argument("ids", nargs="*")
    want = ask.parse_args()
    folders = [LARGE / i.replace("/", "-", 1) for i in want.ids] or sorted(d for d in LARGE.iterdir() if (d / "slow.cpp").exists())
    if not folders:
        sys.exit("there are no programs in tools/large")
    bad, rows, scores, by_large = [], [], [], 0
    with tempfile.TemporaryDirectory() as out:
        app = want.app
        if not app:
            app = f"{out}/rippope"
            if subprocess.run(["blood", "build", "app/rippope", "-o", app], cwd=ROOT, env=ENV).returncode != 0:
                sys.exit("the game does not build")
        for d in folders:
            problem = d.name.replace("-", "/", 1)
            programs = [*sorted(d.glob("right.*")), d / "slow.cpp"]
            said = judged(app, problem, programs)
            for f in programs:
                verdict, passed, total, most, everything, score, words = said[f.name]
                if f.name != "slow.cpp":
                    good = verdict == "AC" and passed == total and (score or 0) >= LEAST_SCORE
                    scores.append(score or 0)
                else:
                    good = verdict in ("TLE", "MLE") and score is None
                    # A few are too slow for the other tests already, and then the game does not get to the large one.
                    by_large += passed == total - 1
                print(f"{'ok  ' if good else 'FAIL'} {problem:16} {f.name:12} {verdict:4} {passed:3} of {total:3}  slowest {most:6} ms  all {everything:7} ms  score {score or '-':>3}  {words}", flush=True)
                if not good:
                    bad.append(f"{problem} {f.name}")
                if f.name != "slow.cpp":
                    rows.append(f"{problem}\t{f.suffix[1:]}\t{everything / 1000:.3f}\t{most / 1000:.3f}\t{total}")
    if want.totals:
        want.totals.write_text("problem\tlanguage\tall tests, s\tslowest test, s\ttests\n" + "\n".join(rows) + "\n")
    if bad:
        sys.exit(f"{len(bad)} of the programs were not judged as they should be: {', '.join(bad)}")
    print(f"{len(folders)} problems: every right program passed with {min(scores)} to {max(scores)} points, every slow one was stopped, {by_large} of them by the large test alone")


if __name__ == "__main__":
    main()
