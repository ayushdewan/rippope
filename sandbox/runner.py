#!/usr/bin/env python3
import json
import os
import pwd
import resource
import shutil
import signal
import subprocess
import sys
import threading
import time

BITS_STDCPP = (
    "#pragma once\n"
    "#include <algorithm>\n#include <array>\n#include <bitset>\n#include <cassert>\n"
    "#include <chrono>\n#include <climits>\n#include <cmath>\n#include <complex>\n"
    "#include <cstdint>\n#include <cstdio>\n#include <cstdlib>\n#include <cstring>\n"
    "#include <deque>\n#include <functional>\n#include <iomanip>\n#include <iostream>\n"
    "#include <limits>\n#include <list>\n#include <map>\n#include <numeric>\n"
    "#include <queue>\n#include <random>\n#include <set>\n#include <sstream>\n"
    "#include <stack>\n#include <string>\n#include <tuple>\n#include <unordered_map>\n"
    "#include <unordered_set>\n#include <utility>\n#include <vector>\n"
)

BLOOD_PACKAGE = 'Package {\n    name: "solution"\n    entry: "solution.main"\n}\n'


def drop_privs(mem_mb: int, fsize_bytes: int):
    def preexec():
        os.setsid()
        try:
            resource.setrlimit(resource.RLIMIT_FSIZE, (fsize_bytes, fsize_bytes))
        except Exception:
            pass
        if mem_mb > 0 and sys.platform == "linux":
            lim = mem_mb * 1024 * 1024
            try:
                resource.setrlimit(resource.RLIMIT_AS, (lim, lim))
            except Exception:
                pass
        if os.geteuid() == 0:
            try:
                nobody = pwd.getpwnam("nobody")
                os.setgid(nobody.pw_gid)
                os.setuid(nobody.pw_uid)
            except Exception:
                pass

    return preexec


def has_netns_unshare() -> str | None:
    unshare = shutil.which("unshare")
    if not unshare:
        return None
    chk = subprocess.run([unshare, "--net", "/bin/true"], capture_output=True)
    return unshare if chk.returncode == 0 else None


def run_limited(
    cmd: list[str],
    in_path: str,
    out_path: str,
    err_path: str,
    work_dir: str,
    limit_sec: float,
    mem_mb: int,
    fsize_bytes: int,
):
    timed_out = False
    t_start = time.monotonic()
    exit_code = 0
    cpu_ms = 0
    peak_kb = 0

    with open(in_path, "rb") as fin, open(out_path, "wb") as fout, open(err_path, "wb") as ferr:
        proc = subprocess.Popen(
            cmd,
            stdin=fin,
            stdout=fout,
            stderr=ferr,
            cwd=work_dir,
            preexec_fn=drop_privs(mem_mb, fsize_bytes),
        )
        killed = threading.Event()

        def killer():
            killed.set()
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

        timer = threading.Timer(limit_sec + 0.15, killer)
        timer.start()
        try:
            _, status, rusage = os.wait4(proc.pid, 0)
        finally:
            timer.cancel()

        elapsed_ms = int((time.monotonic() - t_start) * 1000)
        if os.WIFSIGNALED(status):
            exit_code = -os.WTERMSIG(status)
        else:
            exit_code = os.WEXITSTATUS(status)
        cpu_ms = int((rusage.ru_utime + rusage.ru_stime) * 1000)
        # Linux ru_maxrss is in KiB; macOS ru_maxrss is in bytes.
        peak_kb = int(rusage.ru_maxrss // 1024) if sys.platform == "darwin" else int(rusage.ru_maxrss)
        if killed.is_set() or elapsed_ms > int(limit_sec * 1000):
            timed_out = True

    return exit_code, timed_out, elapsed_ms, cpu_ms, peak_kb


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: runner.py <job_dir>", file=sys.stderr)
        return 2

    job_dir = sys.argv[1]
    with open(os.path.join(job_dir, "job.json"), encoding="utf-8") as f:
        manifest = json.load(f)

    events_path = os.path.join(job_dir, "events.ndjson")
    work_dir = os.path.join("/tmp", "rippope_work_" + manifest["jobId"])
    shutil.rmtree(work_dir, ignore_errors=True)
    os.makedirs(work_dir, exist_ok=True)
    os.chmod(work_dir, 0o777)

    seq = 0

    def emit(obj: dict):
        nonlocal seq
        obj["seq"] = seq
        seq += 1
        with open(events_path, "a", encoding="utf-8") as ef:
            ef.write(json.dumps(obj) + "\n")
            ef.flush()

    lang = manifest["lang"]
    src_ext = {"cpp": "cpp", "python": "py", "rust": "rs", "blood": "blood"}[lang]
    src_path = os.path.join(work_dir, "solution." + src_ext)
    with open(src_path, "w", encoding="utf-8") as sf:
        sf.write(manifest["source"])
    os.chmod(src_path, 0o644)

    if lang == "cpp":
        bits_dir = os.path.join(work_dir, "bits")
        os.makedirs(bits_dir, exist_ok=True)
        with open(os.path.join(bits_dir, "stdc++.h"), "w", encoding="utf-8") as bf:
            bf.write(BITS_STDCPP)

    bin_path = os.path.join(work_dir, "solution.bin")
    t0 = time.monotonic()
    build_ok = True
    build_log = ""

    try:
        if lang == "cpp":
            cc = shutil.which("clang++") or shutil.which("g++")
            if not cc:
                build_ok, build_log = False, "C++ compiler not installed in sandbox image"
            else:
                p = subprocess.run(
                    [
                        cc,
                        "-std=c++20",
                        "-O2",
                        "-Wall",
                        "-Wextra",
                        "-fdiagnostics-color=never",
                        "-I",
                        work_dir,
                        src_path,
                        "-o",
                        bin_path,
                    ],
                    capture_output=True,
                    text=True,
                    timeout=18,
                )
                build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)
        elif lang == "python":
            p = subprocess.run(
                [sys.executable, "-m", "py_compile", src_path],
                capture_output=True,
                text=True,
                timeout=10,
            )
            build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)
        elif lang == "rust":
            rc = shutil.which("rustc")
            if not rc:
                build_ok, build_log = False, "rustc not installed in sandbox image"
            else:
                p = subprocess.run(
                    [rc, "-O", "--color=never", src_path, "-o", bin_path],
                    capture_output=True,
                    text=True,
                    timeout=25,
                )
                build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)
        elif lang == "blood":
            bl = shutil.which("blood")
            if not bl:
                build_ok, build_log = False, "blood Linux compiler not installed in sandbox image"
            else:
                with open(os.path.join(work_dir, "package.blood"), "w", encoding="utf-8") as pf:
                    pf.write(BLOOD_PACKAGE)
                p = subprocess.run(
                    [bl, "build", "solution.main", "-o", bin_path],
                    cwd=work_dir,
                    capture_output=True,
                    text=True,
                    timeout=35,
                )
                build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)
    except subprocess.TimeoutExpired:
        build_ok, build_log = False, "Compilation timed out"

    build_ms = int((time.monotonic() - t0) * 1000)

    if manifest["kind"] == "trace":
        if not build_ok:
            emit(
                {
                    "kind": "traced",
                    "trouble": "",
                    "log": build_log[:32768],
                    "outputBytes": 0,
                    "outputPath": None,
                    "traceBytes": 0,
                    "tracePath": None,
                }
            )
            emit({"kind": "done"})
            return 0

        debug_dir = os.environ.get("RIPPOPE_DEBUG_DIR", "/opt/rippope/debug")
        trace_py = os.path.join(debug_dir, "trace_py.py")
        if lang != "python" or not os.path.exists(trace_py):
            emit(
                {
                    "kind": "traced",
                    "trouble": f"Cloud tracer for {lang} is not installed in this sandbox image.",
                    "log": "",
                    "outputBytes": 0,
                    "outputPath": None,
                    "traceBytes": 0,
                    "tracePath": None,
                }
            )
            emit({"kind": "done"})
            return 0

        inp = manifest["inputs"][0] if manifest["inputs"] else ""
        in_path = os.path.join(job_dir, "trace.in")
        stdout_out = os.path.join(job_dir, "trace_stdout.txt")
        stderr_out = os.path.join(job_dir, "trace_stderr.txt")
        trace_out = os.path.join(job_dir, "trace.txt")
        with open(in_path, "wb") as f:
            f.write(inp.encode("utf-8"))
        os.chmod(in_path, 0o644)

        unshare = has_netns_unshare()
        trace_cmd = [sys.executable, trace_py, src_path]
        if unshare:
            trace_cmd = [unshare, "--net"] + trace_cmd

        _, timed_out, _, _, _ = run_limited(
            trace_cmd,
            in_path,
            stdout_out,
            stderr_out,
            work_dir,
            max(1.0, manifest["timeLimitMs"] / 1000.0),
            manifest["memoryLimitMb"],
            manifest["maxTraceBytes"],
        )
        raw_trace = os.path.join(work_dir, "trace.txt")
        if timed_out:
            emit(
                {
                    "kind": "traced",
                    "trouble": "Tracing timed out",
                    "log": "",
                    "outputBytes": 0,
                    "outputPath": None,
                    "traceBytes": 0,
                    "tracePath": None,
                }
            )
        elif os.path.exists(raw_trace):
            shutil.copyfile(raw_trace, trace_out)
            t_bytes = os.path.getsize(trace_out)
            out_bytes = os.path.getsize(stdout_out) if os.path.exists(stdout_out) else 0
            emit(
                {
                    "kind": "traced",
                    "trouble": "",
                    "log": "",
                    "outputBytes": out_bytes,
                    "outputPath": stdout_out if out_bytes > 0 else None,
                    "traceBytes": t_bytes,
                    "tracePath": trace_out if t_bytes > 0 else None,
                }
            )
        else:
            err_text = ""
            if os.path.exists(stderr_out):
                with open(stderr_out, "rb") as ef:
                    err_text = ef.read(4096).decode("utf-8", "replace")
            emit(
                {
                    "kind": "traced",
                    "trouble": err_text or "No trace produced",
                    "log": "",
                    "outputBytes": 0,
                    "outputPath": None,
                    "traceBytes": 0,
                    "tracePath": None,
                }
            )
        emit({"kind": "done"})
        return 0

    emit({"kind": "built", "ok": build_ok, "log": build_log[:32768], "ms": build_ms})
    if not build_ok:
        emit({"kind": "done"})
        return 0

    base_cmd = [sys.executable, src_path] if lang == "python" else [bin_path]
    unshare = has_netns_unshare()
    run_cmd = ([unshare, "--net"] + base_cmd) if unshare else base_cmd
    limit_sec = max(0.2, manifest["timeLimitMs"] / 1000.0)
    max_out = manifest["maxStdoutBytes"]

    for idx, inp in enumerate(manifest["inputs"]):
        out_path = os.path.join(job_dir, f"case-{idx}.out")
        err_path = os.path.join(job_dir, f"case-{idx}.err")
        in_path = os.path.join(job_dir, f"case-{idx}.in")
        with open(in_path, "wb") as f:
            f.write(inp.encode("utf-8"))
        os.chmod(in_path, 0o644)

        exit_code, timed_out, elapsed_ms, cpu_ms, peak_kb = run_limited(
            run_cmd,
            in_path,
            out_path,
            err_path,
            work_dir,
            limit_sec,
            manifest["memoryLimitMb"],
            max_out + 1024 * 1024,
        )

        stdout_bytes = os.path.getsize(out_path) if os.path.exists(out_path) else 0
        truncated = stdout_bytes > max_out
        with open(err_path, "rb") as ef:
            stderr_preview = ef.read(8192).decode("utf-8", "replace")

        emit(
            {
                "kind": "ran",
                "caseIndex": idx,
                "stdoutBytes": stdout_bytes,
                "stdoutPath": None if (stdout_bytes == 0 or truncated) else out_path,
                "outputTruncated": truncated,
                "stderr": stderr_preview,
                "exitCode": exit_code,
                "timedOut": timed_out,
                "elapsedMs": elapsed_ms,
                "cpuMs": cpu_ms,
                "peakKb": peak_kb,
            }
        )

    emit({"kind": "done"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
