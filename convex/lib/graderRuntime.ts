import type { Diagnostic, DiffLine, GradedCase, LangId, Verdict } from "./protocol";

interface GraderExports {
  memory: WebAssembly.Memory;
  __wasm_call_ctors?: () => void;
  blood_alloc: (size: number, align: number) => number;
  blood_free: (ptr: number, size: number) => void;
  rippope_grader_init: () => bigint;
  rippope_grader_read_out: (handle: bigint, ptr: number, len: number) => number;
  rippope_grader_problem_inputs: (handle: bigint, ptr: number, len: number) => number;
  rippope_grader_parse_build: (handle: bigint, ptr: number, len: number) => number;
  rippope_grader_grade_case: (handle: bigint, ptr: number, len: number) => number;
}

export interface ProblemInputsSpec {
  readonly problemId: string;
  readonly timeLimitMs: number;
  readonly memoryLimitMb: number;
  readonly sampleCount: number;
  readonly hiddenCount: number;
  readonly inputs: readonly string[];
}

export interface RawCaseOutput {
  readonly stdout: string;
  readonly stderr: string;
  readonly exitCode: number;
  readonly timedOut: boolean;
  readonly elapsedMs: number;
  readonly cpuMs: number;
  readonly peakKb: number;
  readonly outputTruncated: boolean;
}

export interface GraderRuntime {
  getProblemInputs(problemId: string): ProblemInputsSpec;
  parseBuild(req: {
    readonly lang: LangId;
    readonly ok: boolean;
    readonly log: string;
    readonly ms: number;
  }): {
    readonly ok: boolean;
    readonly compileMs: number;
    readonly log: string;
    readonly diagnostics: Diagnostic[];
  };
  gradeCase(
    req:
      | {
          readonly mode: "official";
          readonly problemId: string;
          readonly caseIndex: number;
          readonly lang: LangId;
          readonly run: RawCaseOutput;
        }
      | {
          readonly mode: "custom";
          readonly problemId: string;
          readonly caseIndex: number;
          readonly lang: LangId;
          readonly label: string;
          readonly input: string;
          readonly expected: string;
          readonly timeLimitMs: number;
          readonly memoryLimitMb: number;
          readonly run: RawCaseOutput;
        },
  ): { readonly result: GradedCase; readonly diagnostics: Diagnostic[] };
}

const encoder = new TextEncoder();
const decoder = new TextDecoder();

export async function createGraderFromWasm(
  source: WebAssembly.Module | BufferSource,
): Promise<GraderRuntime> {
  const instantiated =
    source instanceof WebAssembly.Module
      ? await WebAssembly.instantiate(source, {})
      : (await WebAssembly.instantiate(source, {})).instance;
  const ex = instantiated.exports as unknown as GraderExports;
  ex.__wasm_call_ctors?.();
  const handle = ex.rippope_grader_init();

  function invoke<T>(
    fn: (h: bigint, ptr: number, len: number) => number,
    payload: string,
  ): T {
    const src = encoder.encode(payload);
    const inLen = src.byteLength;
    const inPtr = ex.blood_alloc(inLen || 1, 16) >>> 0;
    if (inLen > 0) {
      new Uint8Array(ex.memory.buffer, inPtr, inLen).set(src);
    }
    const outLen = fn(handle, inPtr, inLen) >>> 0;
    ex.blood_free(inPtr, inLen || 1);

    const outPtr = ex.blood_alloc(outLen || 1, 16) >>> 0;
    ex.rippope_grader_read_out(handle, outPtr, outLen);
    const text = decoder.decode(new Uint8Array(ex.memory.buffer, outPtr, outLen));
    ex.blood_free(outPtr, outLen || 1);
    return JSON.parse(text) as T;
  }

  return {
    getProblemInputs(problemId: string): ProblemInputsSpec {
      const raw = invoke<{
        ok: boolean;
        error?: string;
        problem_id: string;
        time_limit_ms: number;
        memory_limit_mb: number;
        sample_count: number;
        hidden_count: number;
        inputs: string[];
      }>(ex.rippope_grader_problem_inputs, problemId);
      if (!raw.ok) {
        throw new Error(raw.error || `Unknown problem: ${problemId}`);
      }
      return {
        problemId: raw.problem_id,
        timeLimitMs: raw.time_limit_ms,
        memoryLimitMb: raw.memory_limit_mb,
        sampleCount: raw.sample_count,
        hiddenCount: raw.hidden_count,
        inputs: raw.inputs,
      };
    },

    parseBuild(req) {
      const raw = invoke<{
        ok: boolean;
        compile_ms: number;
        log: string;
        diagnostics: Array<{ line: number; col: number; severity: string; message: string }>;
      }>(
        ex.rippope_grader_parse_build,
        JSON.stringify({ lang: req.lang, ok: req.ok, log: req.log, ms: req.ms }),
      );
      return {
        ok: raw.ok,
        compileMs: raw.compile_ms,
        log: raw.log,
        diagnostics: raw.diagnostics.map((d) => ({
          line: d.line,
          col: d.col,
          severity:
            d.severity === "warning" ? "warning" : d.severity === "info" ? "info" : "error",
          message: d.message,
        })),
      };
    },

    gradeCase(req) {
      const payload =
        req.mode === "official"
          ? {
              mode: "official",
              problem_id: req.problemId,
              case_index: req.caseIndex,
              lang: req.lang,
              stdout: req.run.stdout,
              stderr: req.run.stderr,
              exit_code: req.run.exitCode,
              timed_out: req.run.timedOut,
              elapsed_ms: req.run.elapsedMs,
              peak_kb: req.run.peakKb,
              output_truncated: req.run.outputTruncated,
            }
          : {
              mode: "custom",
              problem_id: req.problemId,
              case_index: req.caseIndex,
              lang: req.lang,
              label: req.label,
              input: req.input,
              expected: req.expected,
              time_limit_ms: req.timeLimitMs,
              memory_limit_mb: req.memoryLimitMb,
              stdout: req.run.stdout,
              stderr: req.run.stderr,
              exit_code: req.run.exitCode,
              timed_out: req.run.timedOut,
              elapsed_ms: req.run.elapsedMs,
              peak_kb: req.run.peakKb,
              output_truncated: req.run.outputTruncated,
            };

      const raw = invoke<{
        ok: boolean;
        error?: string;
        index: number;
        label: string;
        is_hidden: boolean;
        verdict: Verdict;
        runtime_ms: number;
        exit_code: number;
        actual: string;
        stderr: string;
        diff_lines: Array<{ kind: string; text: string }>;
        marks: number[];
        diagnostics: Array<{ line: number; col: number; severity: string; message: string }>;
      }>(ex.rippope_grader_grade_case, JSON.stringify(payload));

      if (!raw.ok) {
        throw new Error(raw.error || "Grader failed");
      }

      const diffLines: DiffLine[] = raw.diff_lines.map((d) => ({
        kind: d.kind === "Expected" ? "Expected" : d.kind === "Actual" ? "Actual" : "Same",
        text: d.text,
      }));
      const diagnostics: Diagnostic[] = raw.diagnostics.map((d) => ({
        line: d.line,
        col: d.col,
        severity:
          d.severity === "warning" ? "warning" : d.severity === "info" ? "info" : "error",
        message: d.message,
      }));

      return {
        result: {
          index: raw.index,
          label: raw.label,
          isHidden: raw.is_hidden,
          verdict: raw.verdict,
          runtimeMs: raw.runtime_ms,
          cpuMs: req.run.cpuMs,
          peakKb: req.run.peakKb,
          exitCode: raw.exit_code,
          actual: raw.actual,
          stderr: raw.stderr,
          diffLines,
          marks: raw.marks,
        },
        diagnostics,
      };
    },
  };
}
