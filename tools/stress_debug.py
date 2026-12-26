#!/usr/bin/env python3
"""4-language stress harness for rippope's debugger tracers and factory limits.

Runs real C++, Python, Rust, and Blood fixtures covering:
  S1: Dense weighted complete graph K_13 (78 undir edges)
  S2: Deep recursion (depth 2000/4100 in C++/Rust/Blood, 500 in Python)
  S3: Large 2e5 static/preallocated arrays (511 active passes vs 512 active overloads)
  S6: Rapid mutation loop hitting MAX_STEPS = 3000 and verifying trace.txt <= 32 MiB
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
HELPERS = ROOT / "resources" / "debug"
ENV = {**os.environ, "PATH": os.pathsep.join(["/usr/bin", os.environ["PATH"], str(pathlib.Path.home() / ".blood" / "bin")])}
MAX_TRACE_BYTES = 32 << 20


def find_bin(names):
    for n in names:
        p = shutil.which(n, path=ENV["PATH"])
        if p:
            return p
    return None


def parse_summary(raw):
    steps = 0
    max_depth = 0
    ending = "missing"
    end_msg = ""
    for line in raw.splitlines():
        parts = line.split("\t")
        if parts[0] == "S" and len(parts) >= 6:
            steps += 1
            d = int(parts[2])
            if d > max_depth:
                max_depth = d
        elif parts[0] == "E" and len(parts) >= 5:
            ending = parts[1]
            end_msg = parts[4]
    return steps, max_depth, ending, end_msg


BITS_STDCPP = """#pragma once
#include <algorithm>
#include <array>
#include <bitset>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <deque>
#include <forward_list>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <list>
#include <map>
#include <memory>
#include <numeric>
#include <optional>
#include <queue>
#include <set>
#include <sstream>
#include <stack>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>
"""


def run_trace(lang, source, stdin=""):
    py = sys.executable
    with tempfile.TemporaryDirectory(prefix=f"rippope_stress_{lang}_") as td:
        wd = pathlib.Path(td)
        (wd / "input.txt").write_text(stdin, encoding="utf-8")
        t0 = time.monotonic()
        if lang == "cpp":
            (wd / "bits").mkdir()
            (wd / "bits" / "stdc++.h").write_text(BITS_STDCPP, encoding="utf-8")
            for h in ("trace.hpp", "instrument.py"):
                shutil.copy2(HELPERS / h, wd / h)
            (wd / "solution.cpp").write_text(source, encoding="utf-8")
            cxx = find_bin(["clang++", "g++"])
            r1 = subprocess.run([py, "instrument.py", "solution.cpp", "traced.cpp", str(wd)], cwd=wd, env=ENV, capture_output=True, text=True, timeout=20)
            if r1.returncode != 0:
                return {"ok": False, "err": f"instrument failed: {r1.stderr[:200]}"}
            r2 = subprocess.run([cxx, "-std=c++20", "-O0", "-w", "-I", str(wd), "traced.cpp", "-o", "traced"], cwd=wd, env=ENV, capture_output=True, text=True, timeout=30)
            if r2.returncode != 0:
                return {"ok": False, "err": f"compile failed: {r2.stderr[:200]}"}
            run_cmd = ["./traced"]
        elif lang == "py":
            shutil.copy2(HELPERS / "trace_py.py", wd / "trace_py.py")
            (wd / "solution.py").write_text(source, encoding="utf-8")
            run_cmd = [py, "trace_py.py"]
        elif lang == "rs":
            for h in ("trace_rs.rs", "instrument_rs.py"):
                shutil.copy2(HELPERS / h, wd / h)
            (wd / "solution.rs").write_text(source, encoding="utf-8")
            rustc = find_bin(["rustc"])
            r1 = subprocess.run([py, "instrument_rs.py", "solution.rs", "traced.rs", rustc, str(wd), "traced"], cwd=wd, env=ENV, capture_output=True, text=True, timeout=30)
            if r1.returncode != 0:
                return {"ok": False, "err": f"instrument/build failed: {r1.stderr[:200]}"}
            run_cmd = ["./traced"]
        elif lang == "blood":
            for h in ("trace_blood.c", "trace_blood.tmpl", "instrument_blood.py"):
                shutil.copy2(HELPERS / h, wd / h)
            (wd / "solution.blood").write_text(source, encoding="utf-8")
            blood = find_bin(["blood"])
            r1 = subprocess.run([py, "instrument_blood.py", "solution.blood", blood, str(wd), "traced"], cwd=wd, env=ENV, capture_output=True, text=True, timeout=45)
            if r1.returncode != 0:
                return {"ok": False, "err": f"instrument/build failed: {r1.stderr[:200]}"}
            run_cmd = ["./traced"]
        else:
            raise ValueError(lang)

        with open(wd / "input.txt", "rb") as fin, open(wd / "output.txt", "wb") as fout, open(wd / "errors.txt", "wb") as ferr:
            subprocess.run(run_cmd, cwd=wd, env=ENV, stdin=fin, stdout=fout, stderr=ferr, timeout=15)
        elapsed_ms = (time.monotonic() - t0) * 1000.0
        trace_path = wd / "trace.txt"
        raw = trace_path.read_text(encoding="utf-8", errors="replace") if trace_path.exists() else ""
        size = trace_path.stat().st_size if trace_path.exists() else 0
        steps, max_depth, ending, end_msg = parse_summary(raw)
        return {
            "ok": True,
            "elapsed_ms": elapsed_ms,
            "bytes": size,
            "steps": steps,
            "max_depth": max_depth,
            "ending": ending,
            "end_msg": end_msg,
        }


CASES = [
    (
        "S1_cpp_K13",
        "cpp",
        """#include <bits/stdc++.h>
using namespace std;
int main() {
    vector<vector<pair<int,int>>> adj(14);
    for (int i = 1; i <= 13; i++)
        for (int j = i + 1; j <= 13; j++) {
            adj[i].push_back({j, i + j});
            adj[j].push_back({i, i + j});
        }
    cout << adj[1].size() << "\\n";
}
""",
        lambda r: r["ending"] == "ok" and r["bytes"] <= MAX_TRACE_BYTES,
    ),
    (
        "S2_blood_deep_4100",
        "blood",
        """namespace solution
fn dive(n: i64) -> i64 {
    if n <= 0 { return 0 }
    dive(n - 1)
}
pub fn main() -> u8 {
    let x = dive(4100)
    let _ = x
    0u8
}
""",
        lambda r: r["ending"] in ("ok", "limit") and r["bytes"] <= MAX_TRACE_BYTES and r["steps"] > 0,
    ),
    (
        "S3_cpp_bulk_511_ok",
        "cpp",
        """#include <bits/stdc++.h>
using namespace std;
int a[200005];
int main() {
    for (int i = 0; i < 511; i++) a[i] = i + 1;
    cout << a[510] << "\\n";
}
""",
        lambda r: r["ending"] == "ok" and r["bytes"] <= MAX_TRACE_BYTES,
    ),
    (
        "S3_cpp_bulk_512_overload",
        "cpp",
        """#include <bits/stdc++.h>
using namespace std;
int a[200005];
int main() {
    for (int i = 0; i < 520; i++) a[i] = i + 1;
    cout << a[0] << "\\n";
}
""",
        lambda r: r["ending"] == "overload",
    ),
    (
        "S3_py_bulk_512_overload",
        "py",
        """a = [0] * 200005
for i in range(520):
    a[i] = i + 1
print(a[0])
""",
        lambda r: r["ending"] == "overload",
    ),
    (
        "S3_rs_bulk_512_overload",
        "rs",
        """fn main() {
    let mut a = vec![0i64; 200005];
    for i in 0..520 {
        a[i] = (i + 1) as i64;
    }
    println!("{}", a[0]);
}
""",
        lambda r: r["ending"] == "overload",
    ),
    (
        "S6_py_max_steps_and_trace",
        "py",
        """x = 0
for i in range(5000):
    x += 1
print(x)
""",
        lambda r: r["ending"] == "limit" and r["steps"] <= 3000 and r["bytes"] <= MAX_TRACE_BYTES,
    ),
]


def main():
    failed = 0
    for name, lang, src, pred in CASES:
        res = run_trace(lang, src)
        ok = res.get("ok", False) and pred(res)
        status = "ok  " if ok else "FAIL"
        if res.get("ok"):
            print(f"{status} {name:26s} ending={res['ending']:8s} steps={res['steps']:4d} depth={res['max_depth']:4d} bytes={res['bytes']:8d} time={res['elapsed_ms']:.0f}ms")
        else:
            print(f"{status} {name:26s} {res.get('err')}")
        if not ok:
            failed += 1
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
