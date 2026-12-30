#!/usr/bin/env python3
import ctypes
import json
import os
import pwd
import re
import resource
import shutil
import signal
import stat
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
    "#include <stack>\n#include <string>\n#include <tuple>\n"
    "#include <unordered_map>\n#include <unordered_set>\n#include <utility>\n"
    "#include <vector>\n"
)

BLOOD_PACKAGE = 'Package {\n    name: "solution"\n    entry: "solution.main"\n}\n'

TRACE_HELPERS = {
    "python": ["trace_py.py"],
    "cpp": ["trace.hpp", "instrument.py"],
    "rust": ["trace_rs.rs", "instrument_rs.py"],
    "blood": ["trace_blood.c", "trace_blood.tmpl", "instrument_blood.py"],
}


CLONE_NEWIPC = 0x08000000
CLONE_NEWNET = 0x40000000
PR_SET_CHILD_SUBREAPER = 36
PR_SET_NO_NEW_PRIVS = 38

# Processes and threads that a program may have at a time. Sandboxes show all the cores of their machine, 48 for one, and
# a threaded solution may well start a thread for each.
MAX_PROCESSES = 128
# Compilers have limits of their own. They reserve much more memory than they use, and start a thread per core as well.
TOOL_LIMITS = {"mem_mb": 8192, "fsize_bytes": 512 * 1024 * 1024, "processes": 1024}
# The folders of the image that anyone may write to.
SHARED_DIRS = ("/tmp", "/var/tmp", "/dev/shm", "/dev/mqueue", "/run/lock")


class NotIsolated(Exception):
    """A program could not be kept apart from the network, from root or from the test before it."""


def nobody():
    """The user that compilers and programs run as. None when the runner is not root, as in its tests."""
    return pwd.getpwnam("nobody") if os.geteuid() == 0 else None


def libc_call(name: str, *args: int) -> None:
    # A call through ctypes does not raise when it fails, it returns -1.
    if getattr(ctypes.CDLL(None), name)(*map(ctypes.c_ulong, args)) != 0:
        raise OSError(f"{name}{args} failed")


def seal_off() -> None:
    """No network, no shared memory or queues in common with others, and no way back to root through a setuid program."""
    libc_call("unshare", CLONE_NEWNET | CLONE_NEWIPC)
    libc_call("prctl", PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)


def become(user) -> None:
    # setgid leaves the other groups of root in place.
    os.setgroups([])
    os.setgid(user.pw_gid)
    os.setuid(user.pw_uid)


def drop_privs(mem_mb: int, fsize_bytes: int, processes: int):
    """What a new process does before it turns into a compiler or a program. A limit of 0 is none."""
    user = nobody()

    # Whatever raises in here keeps the program from starting. Only the limits may fail quietly.
    def preexec():
        os.setsid()
        # Takes root, so it comes before the switch to nobody.
        if sys.platform == "linux":
            seal_off()
        limits = [(resource.RLIMIT_FSIZE, fsize_bytes)]
        if sys.platform == "linux":
            limits.append((resource.RLIMIT_AS, mem_mb * 1024 * 1024))
        if user:  # the limit counts everything the user runs, so it is of no use for anyone but nobody
            limits.append((resource.RLIMIT_NPROC, processes))
        for what, most in limits:
            if most > 0:
                try:
                    resource.setrlimit(what, (most, most))
                except Exception:
                    pass
        if user:
            become(user)

    return preexec


def kill_all_of(user) -> None:
    """Kills every process of `user`, new ones included. -1 is everyone that the caller may signal, so it has to be them."""
    become(user)
    if user.pw_uid == 0 or os.getresuid() != (user.pw_uid,) * 3:
        raise NotIsolated
    try:
        os.kill(-1, signal.SIGKILL)
    except ProcessLookupError:
        pass


def end_leftovers() -> None:
    """Ends whatever a compiler or a program left running."""
    user = nobody()
    if not user:
        return
    killer = os.fork()
    if killer == 0:
        code = 1
        try:
            kill_all_of(user)
            code = 0
        finally:
            os._exit(code)
    # Processes that lost their parent come to the runner (see `main`), so this lasts until they are all gone.
    killed = False
    while True:
        try:
            pid, status = os.waitpid(-1, 0)
        except ChildProcessError:
            break
        killed = killed or (pid == killer and status == 0)
    if not killed:
        raise NotIsolated


def run_tool(cmd: list[str], work_dir: str, timeout: float) -> subprocess.CompletedProcess:
    """Runs a compiler or an instrumenter. A program can have them read files into it, so they may do no more than it."""
    env = dict(os.environ, HOME=work_dir)
    env.setdefault("BLOOD_CC", shutil.which("clang") or "/usr/bin/clang")
    try:
        return subprocess.run(
            cmd,
            cwd=work_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            preexec_fn=drop_privs(**TOOL_LIMITS),
        )
    except subprocess.TimeoutExpired:
        raise
    except subprocess.SubprocessError as e:  # drop_privs raised
        raise NotIsolated from e
    finally:
        end_leftovers()


def take_back(work_dir: str) -> None:
    """Leaves the built program to root, so that it cannot change itself between two tests."""
    if not nobody():
        return
    for folder, dirs, files in os.walk(work_dir):
        for name in dirs + files:
            os.lchown(os.path.join(folder, name), 0, 0)
    os.chmod(work_dir, 0o755)


def fresh_dir(work_dir: str) -> str:
    """An empty folder to run the next test in, with nothing left of the one before, there or in the shared folders."""
    path = os.path.join(work_dir, "run")
    shutil.rmtree(path, ignore_errors=True)
    os.mkdir(path)  # fails if anything is left
    user = nobody()
    if user:
        os.chown(path, user.pw_uid, user.pw_gid)
        for folder in filter(os.path.isdir, SHARED_DIRS):
            for entry in list(os.scandir(folder)):
                if entry.stat(follow_symlinks=False).st_uid != user.pw_uid:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    shutil.rmtree(entry.path)
                else:
                    os.unlink(entry.path)
    return path


def open_written(path: str):
    """Opens a file that a program wrote, or gives None. It may have put a link there, to have root read another file."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    info = os.fstat(fd)
    user = nobody()
    if stat.S_ISREG(info.st_mode) and (not user or info.st_uid == user.pw_uid):
        return os.fdopen(fd, "rb")
    os.close(fd)
    return None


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
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=fin,
                stdout=fout,
                stderr=ferr,
                cwd=work_dir,
                preexec_fn=drop_privs(mem_mb, fsize_bytes, MAX_PROCESSES),
            )
        except subprocess.SubprocessError as e:  # drop_privs raised; a program that is missing is an OSError
            raise NotIsolated from e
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
            elapsed_ms = int((time.monotonic() - t_start) * 1000)
            timer.cancel()
            timer.join()
            end_leftovers()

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


def clean_log(text: str, work_dir: str) -> str:
    return text.replace(work_dir + "/", "").replace(work_dir + os.sep, "")


def compile_solution(lang: str, work_dir: str, src_path: str, bin_path: str) -> tuple[bool, str]:
    try:
        if lang == "cpp":
            cc = shutil.which("clang++") or shutil.which("g++")
            if not cc:
                return False, "C++ compiler not installed in sandbox image"
            p = run_tool(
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
                work_dir,
                18,
            )
            return p.returncode == 0, clean_log(p.stderr or p.stdout, work_dir)
        if lang == "python":
            p = run_tool(
                [sys.executable, "-m", "py_compile", src_path],
                work_dir,
                10,
            )
            return p.returncode == 0, clean_log(p.stderr or p.stdout, work_dir)
        if lang == "rust":
            rc = shutil.which("rustc")
            if not rc:
                return False, "rustc not installed in sandbox image"
            p = run_tool(
                [rc, "--edition=2021", "-O", "--color=never", src_path, "-o", bin_path],
                work_dir,
                25,
            )
            return p.returncode == 0, clean_log(p.stderr or p.stdout, work_dir)
        if lang == "blood":
            bl = shutil.which("blood")
            if not bl:
                return False, "blood Linux compiler not installed in sandbox image"
            with open(os.path.join(work_dir, "package.blood"), "w", encoding="utf-8") as pf:
                pf.write(BLOOD_PACKAGE)
            p = run_tool(
                [bl, "build", "solution.main", "-o", bin_path],
                work_dir,
                35,
            )
            return p.returncode == 0, clean_log(p.stderr or p.stdout, work_dir)
    except subprocess.TimeoutExpired:
        return False, "Compilation timed out"
    return False, f"Unsupported language: {lang}"


def find_debug_helper(job_dir: str, name: str) -> str | None:
    candidates = [
        os.path.join(job_dir, "debug", name),
        os.path.join(os.environ.get("RIPPOPE_DEBUG_DIR", "/opt/rippope/debug"), name),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def copy_capped(fin, dst: str, max_bytes: int) -> int:
    total = 0
    with open(dst, "wb") as fout:
        while total < max_bytes:
            chunk = fin.read(min(65536, max_bytes - total))
            if not chunk:
                break
            fout.write(chunk)
            total += len(chunk)
    return total


def maybe_append_trap_ending(trace_path: str, exit_code: int, err_text: str, src_name: str, out_bytes: int) -> None:
    if exit_code == 0 or not err_text.strip():
        return
    if "panicked at" not in err_text and "blood trap:" not in err_text:
        return
    with open(trace_path, "rb") as f:
        data = f.read()
    if b"\nE\t" in data or data.startswith(b"E\t"):
        return
    last_step_line = 1
    for raw_line in data.splitlines():
        if raw_line.startswith(b"S\t"):
            parts = raw_line.split(b"\t")
            if len(parts) >= 2 and parts[1].isdigit():
                last_step_line = int(parts[1])
    m = re.search(re.escape(src_name) + r":(\d+)", err_text)
    end_line = int(m.group(1)) if m and int(m.group(1)) > 0 else last_step_line
    first_msg = ""
    for line in err_text.splitlines():
        if line.strip():
            first_msg = line.strip()[:200].replace("\t", " ")
            break
    with open(trace_path, "ab") as f:
        if data and not data.endswith(b"\n"):
            f.write(b"\n")
        f.write(f"E\tcrash\t{end_line}\t{out_bytes}\t{first_msg}\n".encode("utf-8"))


def run_trace_job(manifest: dict, job_dir: str, work_dir: str, src_path: str, bin_path: str, emit) -> None:
    lang = manifest["lang"]
    src_name = os.path.basename(src_path)
    helpers = TRACE_HELPERS.get(lang)
    if not helpers:
        emit(
            {
                "kind": "traced",
                "trouble": f"Cloud tracer for {lang} is not configured.",
                "log": "",
                "outputBytes": 0,
                "outputPath": None,
                "traceBytes": 0,
                "tracePath": None,
            }
        )
        return

    for name in helpers:
        src_helper = find_debug_helper(job_dir, name)
        if not src_helper:
            emit(
                {
                    "kind": "traced",
                    "trouble": f"Cloud debugger helper {name} is missing from this sandbox.",
                    "log": "",
                    "outputBytes": 0,
                    "outputPath": None,
                    "traceBytes": 0,
                    "tracePath": None,
                }
            )
            return
        dst = os.path.join(work_dir, name)
        shutil.copyfile(src_helper, dst)
        os.chmod(dst, 0o644)

    def fail_after_original_check(fallback_msg: str) -> None:
        ok, log = compile_solution(lang, work_dir, src_path, bin_path)
        emit(
            {
                "kind": "traced",
                "trouble": fallback_msg if ok else "",
                "log": "" if ok else log[:32768],
                "outputBytes": 0,
                "outputPath": None,
                "traceBytes": 0,
                "tracePath": None,
            }
        )

    traced_bin = os.path.join(work_dir, "traced")
    run_cmd: list[str]
    try:
        if lang == "python":
            ok, log = compile_solution(lang, work_dir, src_path, bin_path)
            if not ok:
                emit(
                    {
                        "kind": "traced",
                        "trouble": "",
                        "log": log[:32768],
                        "outputBytes": 0,
                        "outputPath": None,
                        "traceBytes": 0,
                        "tracePath": None,
                    }
                )
                return
            run_cmd = [sys.executable, "trace_py.py"]
        elif lang == "cpp":
            cc = shutil.which("clang++") or shutil.which("g++")
            if not cc:
                emit(
                    {
                        "kind": "traced",
                        "trouble": "C++ compiler not installed in sandbox image.",
                        "log": "",
                        "outputBytes": 0,
                        "outputPath": None,
                        "traceBytes": 0,
                        "tracePath": None,
                    }
                )
                return
            p_inst = run_tool(
                [sys.executable, "instrument.py", "solution.cpp", "traced.cpp", work_dir],
                work_dir,
                18,
            )
            if p_inst.returncode != 0:
                fail_after_original_check("This program compiles, but the debugger could not follow it.")
                return
            cc_args = [
                cc,
                "-std=c++20",
                "-O0",
                "-w",
                "-I",
                work_dir,
                "-ftrivial-auto-var-init=pattern",
            ]
            if os.environ.get("RIPPOPE_CXX_STDLIB") == "libc++":
                cc_args += ["-stdlib=libc++", "-D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE"]
            else:
                cc_args += ["-D_GLIBCXX_ASSERTIONS"]
            cc_args += [
                "-fsanitize=bounds,signed-integer-overflow,integer-divide-by-zero",
                "-fsanitize-trap=bounds,signed-integer-overflow,integer-divide-by-zero",
                "traced.cpp",
                "-o",
                traced_bin,
            ]
            p_cc = run_tool(cc_args, work_dir, 20)
            if p_cc.returncode != 0:
                fail_after_original_check("This program compiles, but the debugger could not follow it.")
                return
            os.chmod(traced_bin, 0o755)
            run_cmd = [traced_bin]
        elif lang == "rust":
            rc = shutil.which("rustc")
            if not rc:
                emit(
                    {
                        "kind": "traced",
                        "trouble": "rustc not installed in sandbox image.",
                        "log": "",
                        "outputBytes": 0,
                        "outputPath": None,
                        "traceBytes": 0,
                        "tracePath": None,
                    }
                )
                return
            p_rs = run_tool(
                [sys.executable, "instrument_rs.py", "solution.rs", "traced.rs", rc, work_dir, "traced"],
                work_dir,
                25,
            )
            if p_rs.returncode != 0 or not os.path.exists(traced_bin):
                fail_after_original_check("This program compiles, but the debugger could not follow it.")
                return
            os.chmod(traced_bin, 0o755)
            run_cmd = [traced_bin]
        elif lang == "blood":
            bl = shutil.which("blood")
            if not bl:
                emit(
                    {
                        "kind": "traced",
                        "trouble": "blood Linux compiler not installed in sandbox image.",
                        "log": "",
                        "outputBytes": 0,
                        "outputPath": None,
                        "traceBytes": 0,
                        "tracePath": None,
                    }
                )
                return
            with open(os.path.join(work_dir, "package.blood"), "w", encoding="utf-8") as pf:
                pf.write(BLOOD_PACKAGE)
            p_bl = run_tool(
                [sys.executable, "instrument_blood.py", "solution.blood", bl, work_dir, "traced"],
                work_dir,
                35,
            )
            if p_bl.returncode != 0 or not os.path.exists(traced_bin):
                fail_after_original_check("This program compiles, but the debugger could not follow it.")
                return
            os.chmod(traced_bin, 0o755)
            run_cmd = [traced_bin]
        else:
            emit(
                {
                    "kind": "traced",
                    "trouble": f"Unsupported trace language: {lang}",
                    "log": "",
                    "outputBytes": 0,
                    "outputPath": None,
                    "traceBytes": 0,
                    "tracePath": None,
                }
            )
            return
    except subprocess.TimeoutExpired:
        emit(
            {
                "kind": "traced",
                "trouble": "Preparing the debugger timed out.",
                "log": "",
                "outputBytes": 0,
                "outputPath": None,
                "traceBytes": 0,
                "tracePath": None,
            }
        )
        return

    inp = manifest["inputs"][0] if manifest["inputs"] else ""
    in_path = os.path.join(job_dir, "trace.in")
    # Tracers call lseek(1, 0, SEEK_CUR) to record printed byte offsets, so stdout must be a regular file.
    out_raw = os.path.join(job_dir, "trace.out")
    err_raw = os.path.join(job_dir, "trace.err")
    with open(in_path, "wb") as f:
        f.write(inp.encode("utf-8"))
    os.chmod(in_path, 0o644)

    exit_code, timed_out, _, _, _ = run_limited(
        run_cmd,
        in_path,
        out_raw,
        err_raw,
        work_dir,
        max(1.0, manifest["timeLimitMs"] / 1000.0),
        manifest["memoryLimitMb"],
        max(manifest["maxTraceBytes"], manifest["maxStdoutBytes"]) + 1024 * 1024,
    )

    trace_out = os.path.join(job_dir, "trace.txt")
    stdout_out = os.path.join(job_dir, "trace_stdout.txt")

    with open(err_raw, "rb") as ef:
        err_text = ef.read(4096).decode("utf-8", "replace")
    with open(out_raw, "rb") as fin:
        out_bytes = copy_capped(fin, stdout_out, manifest["maxStdoutBytes"])

    t_bytes = 0
    written = open_written(os.path.join(work_dir, "trace.txt"))
    if written:
        with written:
            t_bytes = copy_capped(written, trace_out, manifest["maxTraceBytes"])
    if t_bytes > 0:
        maybe_append_trap_ending(trace_out, exit_code, err_text, src_name, out_bytes)
        t_bytes = os.path.getsize(trace_out)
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
        return

    trouble = "Tracing timed out" if timed_out else (err_text.strip() or "The program did not start.")
    emit(
        {
            "kind": "traced",
            "trouble": trouble,
            "log": "",
            "outputBytes": out_bytes,
            "outputPath": stdout_out if out_bytes > 0 else None,
            "traceBytes": 0,
            "tracePath": None,
        }
    )


def run_judge_job(manifest: dict, job_dir: str, work_dir: str, src_path: str, bin_path: str, emit) -> None:
    lang = manifest["lang"]
    t0 = time.monotonic()
    build_ok, build_log = compile_solution(lang, work_dir, src_path, bin_path)
    build_ms = int((time.monotonic() - t0) * 1000)

    emit({"kind": "built", "ok": build_ok, "log": build_log[:32768], "ms": build_ms})
    if not build_ok:
        return
    if os.path.exists(bin_path):
        os.chmod(bin_path, 0o755)
    take_back(work_dir)

    run_cmd = [sys.executable, src_path] if lang == "python" else [bin_path]
    limit_sec = max(0.2, manifest["timeLimitMs"] / 1000.0)
    max_out = manifest["maxStdoutBytes"]
    # What all tests together may still take. A sandbox costs money for as long as it lives, whatever the program does.
    left_ms = manifest["testBudgetMs"]

    for idx, inp in enumerate(manifest["inputs"]):
        if left_ms <= 0:
            emit(
                {
                    "kind": "ran",
                    "caseIndex": idx,
                    "stdoutBytes": 0,
                    "stdoutPath": None,
                    "outputTruncated": False,
                    "stderr": "",
                    "exitCode": 0,
                    "timedOut": True,
                    "overBudget": True,
                    "elapsedMs": 0,
                    "cpuMs": 0,
                    "peakKb": 0,
                }
            )
            continue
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
            fresh_dir(work_dir),
            min(limit_sec, left_ms / 1000.0),
            manifest["memoryLimitMb"],
            max_out + 1024 * 1024,
        )
        over_budget = timed_out and left_ms < limit_sec * 1000
        left_ms -= elapsed_ms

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
                "overBudget": over_budget,
                "elapsedMs": elapsed_ms,
                "cpuMs": cpu_ms,
                "peakKb": peak_kb,
            }
        )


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

    try:
        if sys.platform == "linux":
            libc_call("prctl", PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0)
        run_job = run_trace_job if manifest["kind"] == "trace" else run_judge_job
        run_job(manifest, job_dir, work_dir, src_path, bin_path, emit)
    except NotIsolated:
        emit({"kind": "trouble", "message": "The sandbox could not be sealed off, so this run was called off."})
        return 1
    emit({"kind": "done"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
