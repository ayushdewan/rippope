import { Daytona } from "@daytona/convex";
import { components } from "../_generated/api";
import type { ActionCtx } from "../_generated/server";
import type { LangId } from "./protocol";

const daytona = new Daytona(components.daytona);

export interface SandboxManifest {
  readonly jobId: string;
  readonly kind: "judge" | "trace";
  readonly lang: LangId;
  readonly source: string;
  readonly inputs: readonly string[];
  readonly timeLimitMs: number;
  readonly memoryLimitMb: number;
  readonly maxStdoutBytes: number;
  readonly maxTraceBytes: number;
}

export type SandboxRawEvent =
  | { readonly seq: number; readonly kind: "built"; readonly ok: boolean; readonly log: string; readonly ms: number }
  | {
      readonly seq: number;
      readonly kind: "ran";
      readonly caseIndex: number;
      readonly stdoutBytes: number;
      readonly stdoutPath: string | null;
      readonly outputTruncated: boolean;
      readonly stderr: string;
      readonly exitCode: number;
      readonly timedOut: boolean;
      readonly elapsedMs: number;
      readonly cpuMs: number;
      readonly peakKb: number;
    }
  | {
      readonly seq: number;
      readonly kind: "traced";
      readonly trouble: string;
      readonly log: string;
      readonly outputBytes: number;
      readonly outputPath: string | null;
      readonly traceBytes: number;
      readonly tracePath: string | null;
    }
  | { readonly seq: number; readonly kind: "done" };

const FALLBACK_RUNNER_PY = `#!/usr/bin/env python3
import json, os, pwd, resource, shutil, signal, subprocess, sys, threading, time

BITS_STDCPP = "#pragma once\\n#include <algorithm>\\n#include <array>\\n#include <bitset>\\n#include <cassert>\\n#include <chrono>\\n#include <climits>\\n#include <cmath>\\n#include <complex>\\n#include <cstdint>\\n#include <cstdio>\\n#include <cstdlib>\\n#include <cstring>\\n#include <deque>\\n#include <functional>\\n#include <iomanip>\\n#include <iostream>\\n#include <limits>\\n#include <list>\\n#include <map>\\n#include <numeric>\\n#include <queue>\\n#include <random>\\n#include <set>\\n#include <sstream>\\n#include <stack>\\n#include <string>\\n#include <tuple>\\n#include <unordered_map>\\n#include <unordered_set>\\n#include <utility>\\n#include <vector>\\n"

job_dir = sys.argv[1]
manifest = json.load(open(os.path.join(job_dir, "job.json")))
events_path = os.path.join(job_dir, "events.ndjson")
work_dir = os.path.join("/tmp", "work_" + manifest["jobId"])
os.makedirs(work_dir, exist_ok=True)
os.chmod(work_dir, 0o777)

seq = 0
def emit(obj):
    global seq
    obj["seq"] = seq
    seq += 1
    with open(events_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj) + "\\n")
        f.flush()

def drop_privs(mem_mb, fsize_bytes):
    def preexec():
        os.setsid()
        try:
            resource.setrlimit(resource.RLIMIT_FSIZE, (fsize_bytes, fsize_bytes))
        except Exception:
            pass
        if mem_mb > 0:
            lim = mem_mb * 1024 * 1024
            try:
                resource.setrlimit(resource.RLIMIT_AS, (lim, lim))
            except Exception:
                pass
        try:
            nobody = pwd.getpwnam("nobody")
            os.setgid(nobody.pw_gid)
            os.setuid(nobody.pw_uid)
        except Exception:
            pass
    return preexec

lang = manifest["lang"]
src_ext = {"cpp": "cpp", "python": "py", "rust": "rs", "blood": "blood"}[lang]
src_path = os.path.join(work_dir, "solution." + src_ext)
with open(src_path, "w", encoding="utf-8") as f:
    f.write(manifest["source"])
os.chmod(src_path, 0o644)

if lang == "cpp":
    os.makedirs(os.path.join(work_dir, "bits"), exist_ok=True)
    with open(os.path.join(work_dir, "bits", "stdc++.h"), "w", encoding="utf-8") as f:
        f.write(BITS_STDCPP)

bin_path = os.path.join(work_dir, "solution.bin")
t0 = time.monotonic()
build_ok = True
build_log = ""

if lang == "cpp":
    cc = shutil.which("clang++") or shutil.which("g++")
    if not cc:
        build_ok, build_log = False, "C++ compiler not installed in sandbox image"
    else:
        p = subprocess.run([cc, "-std=c++20", "-O2", "-Wall", "-Wextra", "-fdiagnostics-color=never", "-I", work_dir, src_path, "-o", bin_path], capture_output=True, text=True, timeout=20)
        build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)
elif lang == "python":
    p = subprocess.run([sys.executable, "-m", "py_compile", src_path], capture_output=True, text=True, timeout=10)
    build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)
elif lang == "rust":
    rc = shutil.which("rustc")
    if not rc:
        build_ok, build_log = False, "rustc not installed in sandbox image"
    else:
        p = subprocess.run([rc, "-O", "--color=never", src_path, "-o", bin_path], capture_output=True, text=True, timeout=25)
        build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)
elif lang == "blood":
    bl = shutil.which("blood")
    if not bl:
        build_ok, build_log = False, "blood compiler not installed in sandbox image"
    else:
        with open(os.path.join(work_dir, "package.blood"), "w", encoding="utf-8") as f:
            f.write('Package {\\n    name: "solution"\\n    entry: "solution.main"\\n}\\n')
        p = subprocess.run([bl, "build", "solution.main", "-o", bin_path], cwd=work_dir, capture_output=True, text=True, timeout=35)
        build_ok, build_log = (p.returncode == 0), (p.stderr or p.stdout)

build_ms = int((time.monotonic() - t0) * 1000)

if manifest["kind"] == "trace":
    if not build_ok:
        emit({"kind": "traced", "trouble": "", "log": build_log, "outputBytes": 0, "outputPath": None, "traceBytes": 0, "tracePath": None})
        emit({"kind": "done"})
        sys.exit(0)
    trace_py = "/opt/rippope/debug/trace_py.py"
    if lang != "python" or not os.path.exists(trace_py):
        emit({"kind": "traced", "trouble": "Cloud tracer for " + lang + " is not installed in this sandbox image yet.", "log": "", "outputBytes": 0, "outputPath": None, "traceBytes": 0, "tracePath": None})
        emit({"kind": "done"})
        sys.exit(0)
    trace_out = os.path.join(job_dir, "trace.txt")
    stdout_out = os.path.join(job_dir, "trace_stdout.txt")
    inp = manifest["inputs"][0] if manifest["inputs"] else ""
    try:
        p = subprocess.run([sys.executable, trace_py, src_path], input=inp.encode("utf-8"), cwd=work_dir, capture_output=True, timeout=max(1, manifest["timeLimitMs"] / 1000.0), preexec_fn=drop_privs(manifest["memoryLimitMb"], manifest["maxTraceBytes"]))
        raw_trace = os.path.join(work_dir, "trace.txt")
        if os.path.exists(raw_trace):
            shutil.copyfile(raw_trace, trace_out)
            t_bytes = os.path.getsize(trace_out)
        else:
            t_bytes = 0
            trace_out = None
        with open(stdout_out, "wb") as f:
            f.write(p.stdout[:65536])
        emit({"kind": "traced", "trouble": "" if t_bytes > 0 else (p.stderr.decode("utf-8", "replace")[:4096] or "No trace produced"), "log": "", "outputBytes": os.path.getsize(stdout_out), "outputPath": stdout_out, "traceBytes": t_bytes, "tracePath": trace_out})
    except subprocess.TimeoutExpired:
        emit({"kind": "traced", "trouble": "Tracing timed out", "log": "", "outputBytes": 0, "outputPath": None, "traceBytes": 0, "tracePath": None})
    emit({"kind": "done"})
    sys.exit(0)

emit({"kind": "built", "ok": build_ok, "log": build_log[:32768], "ms": build_ms})
if not build_ok:
    emit({"kind": "done"})
    sys.exit(0)

cmd = [sys.executable, src_path] if lang == "python" else [bin_path]
unshare = shutil.which("unshare")
use_netns = False
if unshare:
    chk = subprocess.run([unshare, "--net", "/bin/true"], capture_output=True)
    use_netns = (chk.returncode == 0)
run_cmd = ([unshare, "--net"] + cmd) if use_netns else cmd

limit_sec = max(0.2, manifest["timeLimitMs"] / 1000.0)
max_out = manifest["maxStdoutBytes"]

for idx, inp in enumerate(manifest["inputs"]):
    out_path = os.path.join(job_dir, f"case-{idx}.out")
    err_path = os.path.join(job_dir, f"case-{idx}.err")
    in_path = os.path.join(job_dir, f"case-{idx}.in")
    with open(in_path, "wb") as f:
        f.write(inp.encode("utf-8"))
    os.chmod(in_path, 0o644)

    timed_out = False
    t_start = time.monotonic()
    exit_code = 0
    cpu_ms = 0
    peak_kb = 0
    with open(in_path, "rb") as fin, open(out_path, "wb") as fout, open(err_path, "wb") as ferr:
        proc = subprocess.Popen(run_cmd, stdin=fin, stdout=fout, stderr=ferr, cwd=work_dir, preexec_fn=drop_privs(manifest["memoryLimitMb"], max_out + 1024 * 1024))
        killed = threading.Event()
        def killer():
            killed.set()
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                proc.kill()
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
        peak_kb = int(rusage.ru_maxrss)
        if killed.is_set() or elapsed_ms > int(limit_sec * 1000):
            timed_out = True

    stdout_bytes = os.path.getsize(out_path)
    truncated = stdout_bytes > max_out
    with open(err_path, "rb") as f:
        stderr_preview = f.read(8192).decode("utf-8", "replace")
    emit({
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
    })

emit({"kind": "done"})
`;

export async function createAndLaunchSandbox(
  ctx: ActionCtx,
  args: { ownerId: string; image?: string; manifest: SandboxManifest },
): Promise<{ sandboxId: string; execId: string }> {
  const created = await daytona.createSandbox(ctx, {
    ...(args.image ? { image: args.image } : {}),
    persistent: false,
    lifetimeSeconds: 180,
    autoStopInterval: 2,
    cpu: 1,
    memory: 2,
    userKey: args.ownerId,
    idempotencyKey: `rippope-job-${args.manifest.jobId}`,
  });

  const jobDir = `/run/rippope/${args.manifest.jobId}`;
  await daytona.run(ctx, {
    sandboxId: created.sandboxId,
    command: `mkdir -p ${jobDir} && chmod 700 ${jobDir} && : > ${jobDir}/events.ndjson`,
    timeoutSeconds: 15,
  });

  await daytona.writeFile(ctx, {
    sandboxId: created.sandboxId,
    path: `${jobDir}/job.json`,
    content: JSON.stringify(args.manifest),
  });

  await daytona.writeFile(ctx, {
    sandboxId: created.sandboxId,
    path: `${jobDir}/fallback_runner.py`,
    content: FALLBACK_RUNNER_PY,
  });

  const cmd = `if [ -x /opt/rippope/runner.py ]; then python3 /opt/rippope/runner.py ${jobDir}; else python3 ${jobDir}/fallback_runner.py ${jobDir}; fi`;
  const { executionId } = await daytona.runBackground(ctx, {
    sandboxId: created.sandboxId,
    command: cmd,
    minPollMs: 250,
    maxPollMs: 5_000,
  });

  return { sandboxId: created.sandboxId, execId: executionId };
}

export async function readSandboxEvents(
  ctx: ActionCtx,
  args: { sandboxId: string; jobId: string; execId: string; fromByteOffset: number },
): Promise<{ events: SandboxRawEvent[]; nextByteOffset: number; exited: boolean }> {
  const eventsPath = `/run/rippope/${args.jobId}/events.ndjson`;
  const text = await daytona.readFile(ctx, { sandboxId: args.sandboxId, path: eventsPath });

  const encoder = new TextEncoder();
  const decoder = new TextDecoder();
  const fullBytes = encoder.encode(text);
  const events: SandboxRawEvent[] = [];
  let nextByteOffset = args.fromByteOffset;

  if (fullBytes.byteLength > args.fromByteOffset) {
    const slice = fullBytes.subarray(args.fromByteOffset);
    const lastNewline = slice.lastIndexOf(10);
    if (lastNewline >= 0) {
      const completeChunk = decoder.decode(slice.subarray(0, lastNewline));
      nextByteOffset = args.fromByteOffset + lastNewline + 1;
      for (const line of completeChunk.split("\n")) {
        const trimmed = line.trim();
        if (!trimmed) continue;
        events.push(JSON.parse(trimmed) as SandboxRawEvent);
      }
    }
  }

  const execRow = await daytona.getExecution(ctx, { executionId: args.execId });
  const exited =
    execRow !== null &&
    (execRow.status === "completed" ||
      execRow.status === "failed" ||
      execRow.status === "cancelled");

  return { events, nextByteOffset, exited };
}

export async function readSandboxFileText(
  ctx: ActionCtx,
  sandboxId: string,
  path: string,
): Promise<string> {
  return await daytona.readFile(ctx, { sandboxId, path });
}

export async function readSandboxFileBytes(
  ctx: ActionCtx,
  sandboxId: string,
  path: string,
): Promise<ArrayBuffer> {
  return await daytona.readFileBytes(ctx, { sandboxId, path });
}

export async function destroySandbox(
  ctx: ActionCtx,
  sandboxId: string,
  execId?: string,
): Promise<void> {
  if (execId) {
    try {
      await daytona.cancelExecution(ctx, { executionId: execId });
    } catch {
      // already finished
    }
  }
  await daytona.deleteSandbox(ctx, { sandboxId });
}

export { daytona };
