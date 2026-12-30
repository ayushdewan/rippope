import fs from "node:fs";
import path from "node:path";
import { beforeAll, describe, expect, it } from "vitest";
import { createGraderFromWasm, type GraderRuntime } from "./graderRuntime";
import { listTrialProblems } from "./protocol";

describe("grader.wasm contract", () => {
  let grader: GraderRuntime;

  beforeAll(async () => {
    const wasmBytes = fs.readFileSync(path.resolve(__dirname, "../grader.wasm"));
    grader = await createGraderFromWasm(wasmBytes);
  });

  it("returns official sample and hidden inputs for cses/1068", () => {
    const spec = grader.getProblemInputs("cses/1068");
    expect(spec.problemId).toBe("cses/1068");
    expect(spec.sampleCount).toBeGreaterThan(0);
    expect(spec.hiddenCount).toBeGreaterThan(0);
    expect(spec.inputs.length).toBe(spec.sampleCount + spec.hiddenCount);
  });

  it("counts the tests of every problem as the browser's pack does", () => {
    for (const { problemId, meta } of listTrialProblems()) {
      const spec = grader.getProblemInputs(problemId);
      expect([problemId, spec.sampleCount, spec.hiddenCount]).toEqual([problemId, meta.sampleCount, meta.hiddenCount]);
    }
  });

  it("grades sample #1 as Accepted and sample #1 wrong output with diff lines and marks", () => {
    const ac = grader.gradeCase({
      mode: "official",
      problemId: "cses/1068",
      caseIndex: 0,
      lang: "cpp",
      run: {
        stdout: "3 10 5 16 8 4 2 1\n",
        stderr: "",
        exitCode: 0,
        timedOut: false,
        elapsedMs: 11,
        cpuMs: 6,
        peakKb: 2048,
        outputTruncated: false,
      },
    });
    expect(ac.result.verdict).toBe("Accepted");
    expect(ac.result.isHidden).toBe(false);

    const wa = grader.gradeCase({
      mode: "official",
      problemId: "cses/1068",
      caseIndex: 0,
      lang: "cpp",
      run: {
        stdout: "3 10 99 16 8 4 2 1\n",
        stderr: "",
        exitCode: 0,
        timedOut: false,
        elapsedMs: 11,
        cpuMs: 6,
        peakKb: 2048,
        outputTruncated: false,
      },
    });
    expect(wa.result.verdict).toBe("WrongAnswer");
    expect(wa.result.isHidden).toBe(false);
    expect(wa.result.diffLines.length).toBeGreaterThan(0);
    expect(wa.result.marks).toEqual([]);
  });

  it("redacts actual output, diff lines, and stderr on hidden test cases while providing smudge marks", () => {
    const spec = grader.getProblemInputs("cses/1068");
    const hidden = grader.gradeCase({
      mode: "official",
      problemId: "cses/1068",
      caseIndex: spec.sampleCount,
      lang: "cpp",
      run: {
        stdout: "completely wrong hidden stdout\n",
        stderr: "secret stderr leak attempt",
        exitCode: 0,
        timedOut: false,
        elapsedMs: 25,
        cpuMs: 12,
        peakKb: 4096,
        outputTruncated: false,
      },
    });
    expect(hidden.result.isHidden).toBe(true);
    expect(hidden.result.verdict).toBe("WrongAnswer");
    expect(hidden.result.actual).toBe("");
    expect(hidden.result.stderr).toBe("");
    expect(hidden.result.diffLines).toEqual([]);
    expect(hidden.result.marks.length).toBeGreaterThan(0);
    expect(hidden.result.marks.every((m) => m === 1 || m === 2)).toBe(true);
  });

  // The desktop has large tests and judges by processor time. Duels have neither: these hold the grader's verdicts still.
  it("leaves it to the sandbox to say when time was up, whatever the times it reports", () => {
    const spec = grader.getProblemInputs("cses/1068");
    const run = { stdout: "3 10 5 16 8 4 2 1\n", stderr: "", exitCode: 0, timedOut: false, elapsedMs: 60_000, cpuMs: 50_000, peakKb: 2048, outputTruncated: false };
    const grade = (caseIndex: number, more: Partial<typeof run>) =>
      grader.gradeCase({ mode: "official", problemId: "cses/1068", caseIndex, lang: "cpp", run: { ...run, ...more } }).result;
    expect(grade(0, {})).toMatchObject({ verdict: "Accepted", runtimeMs: 60_000 });
    expect(grade(0, { stdout: "", timedOut: true, elapsedMs: 5, cpuMs: 1 })).toMatchObject({
      verdict: "TimeLimitExceeded",
      runtimeMs: 5,
      stderr: `Exceeded time limit of ${spec.timeLimitMs} ms`,
    });
    expect(grade(spec.sampleCount, { stdout: "", timedOut: true })).toMatchObject({
      verdict: "TimeLimitExceeded",
      stderr: `Exceeded time limit of ${spec.timeLimitMs} ms`,
    });
  });

  it("knows nothing of the large tests, which only the desktop has", () => {
    for (const problemId of ["cf/1198B", "cf/600B", "gcj/ks2020c-D"]) {
      const spec = grader.getProblemInputs(problemId);
      expect(spec.inputs.length).toBe(spec.sampleCount + spec.hiddenCount);
      for (const input of spec.inputs) {
        expect(input.length).toBeGreaterThan(0);
        expect(input.length).toBeLessThan(20_000);
      }
    }
  });

  it("grades custom test cases and parses C++ compile diagnostics", () => {
    const custom = grader.gradeCase({
      mode: "custom",
      problemId: "cses/1068",
      caseIndex: 0,
      lang: "python",
      label: "Custom #1",
      input: "4\n",
      expected: "4 2 1\n",
      timeLimitMs: 1000,
      memoryLimitMb: 256,
      run: {
        stdout: "4 2 1\n",
        stderr: "",
        exitCode: 0,
        timedOut: false,
        elapsedMs: 4,
        cpuMs: 3,
        peakKb: 8192,
        outputTruncated: false,
      },
    });
    expect(custom.result.verdict).toBe("Accepted");
    expect(custom.result.label).toBe("Custom #1");

    const build = grader.parseBuild({
      lang: "cpp",
      ok: false,
      log: "solution.cpp:7:12: error: expected ';' after return statement\n",
      ms: 410,
    });
    expect(build.ok).toBe(false);
    expect(build.diagnostics.length).toBeGreaterThan(0);
    expect(build.diagnostics[0].line).toBe(6);
  });
});
