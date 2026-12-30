import { getFunctionName, type FunctionReference } from "convex/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as execution from "./execution";
import { getProblemMeta, LIMITS } from "./lib/protocol";
import type { SandboxRawEvent } from "./lib/sandbox";

const sandbox = vi.hoisted(() => ({
  createAndLaunchSandbox: vi.fn(),
  readSandboxEvents: vi.fn(),
  readSandboxFileText: vi.fn(async () => ""),
  readSandboxFileBytes: vi.fn(async () => new ArrayBuffer(100_000)),
  destroySandbox: vi.fn(async () => {}),
  daytona: {},
}));
vi.mock("./lib/sandbox", () => sandbox);
vi.mock("./lib/runLimits", () => ({ spendRunTx: async () => {} }));
vi.mock("@convex-dev/auth/server", () => ({ getAuthUserId: async () => "users:0" }));
vi.mock("./lib/grader", () => ({
  getGrader: async () => ({
    getProblemInputs: () => ({ inputs: [] }),
    parseBuild: (b: { ok: boolean; log: string; ms: number }) => ({ ok: b.ok, log: b.log, compileMs: b.ms, diagnostics: [] }),
    gradeCase: ({ caseIndex, run }: { caseIndex: number; run: { timedOut: boolean; elapsedMs: number; cpuMs: number } }) => ({
      result: {
        index: caseIndex,
        verdict: run.timedOut ? "TimeLimitExceeded" : "Accepted",
        // As the real one does: without a time it takes the limit.
        runtimeMs: run.elapsedMs || 1000,
        cpuMs: run.cpuMs,
        peakKb: 100,
      },
      diagnostics: [],
    }),
  }),
}));

const PROBLEM = "cses/1068";
const { sampleCount, hiddenCount } = getProblemMeta(PROBLEM)!;
const TESTS = sampleCount + hiddenCount;
const LAUNCHED = { sandboxId: "box", execId: "exec" };

const BUILT: SandboxRawEvent = { seq: 0, kind: "built", ok: true, log: "", ms: 9 };
/** What the sandbox says about a program that passes every test. */
const PASSED: SandboxRawEvent[] = [
  ...Array.from({ length: TESTS }, (_, i): SandboxRawEvent => ({
    seq: i + 1, kind: "ran", caseIndex: i, stdoutBytes: 0, stdoutPath: null, outputTruncated: false, stderr: "", exitCode: 0,
    timedOut: false, overBudget: false, elapsedMs: 5, cpuMs: 4, peakKb: 100,
  })),
  { seq: TESTS + 1, kind: "done" },
];

type Row = Record<string, unknown> & { _id: string };

/** The tables, and calls to the functions of execution.ts by their names, as far as a run needs them. */
function backend(kind: "judge_official" | "trace" = "judge_official") {
  const tables: Record<string, Row[]> = {};
  const all = (table: string) => (tables[table] ??= []);
  const insert = async (table: string, doc: object) => {
    const row = { _id: `${table}:${all(table).length}`, ...doc };
    all(table).push(row);
    return row._id;
  };
  const get = async (id: string) => all(id.split(":")[0]).find((r) => r._id === id) ?? null;
  const db = {
    insert,
    get: async (id: string) => structuredClone(await get(id)),
    patch: async (id: string, fields: object) => void Object.assign((await get(id))!, fields),
    system: { get: async () => ({ state: { kind: "pending" } }) },
    query: (table: string) => ({
      withIndex: (_: string, range: (q: unknown) => unknown) => {
        const wanted: [string, unknown][] = [];
        const q = { eq: (field: string, value: unknown) => (wanted.push([field, value]), q) };
        range(q);
        const found = () => structuredClone(all(table).filter((r) => wanted.every(([field, value]) => r[field] === value)));
        return { collect: async () => found(), unique: async () => found()[0] ?? null };
      },
    }),
  };
  const scheduled: string[] = [];
  const ctx = {
    db,
    storage: { store: vi.fn(async () => "file"), delete: vi.fn(async () => {}) },
    scheduler: {
      runAfter: async (_: number, ref: FunctionReference<"action", "internal">) => void scheduled.push(getFunctionName(ref)),
      cancel: vi.fn(async () => {}),
    },
    runQuery: (ref: FunctionReference<"query", "internal">, args: object) => call(getFunctionName(ref).split(":")[1], args),
    runMutation: (ref: FunctionReference<"mutation", "internal">, args: object) => call(getFunctionName(ref).split(":")[1], args),
  };
  async function call(name: string, args: object = {}): Promise<unknown> {
    const run = (execution as unknown as Record<string, { _handler: (ctx: unknown, args: object) => Promise<unknown> }>)[name];
    return await run._handler(ctx, { jobId: "executionJobs:0", ...args });
  }

  void insert("executionJobs", {
    ownerId: "users:0", isAnonymous: false, clientOrigin: "web", kind, clientRun: 1, matchId: "matches:0", problemId: PROBLEM, lang: "cpp",
    source: "int main() {}", limitMs: 1000, memoryLimitMb: 512, status: "queued", eventsReadBytes: 0, lastSeq: -1, cancelRequested: false,
    createdAt: 1, expiresAt: 2,
  });
  void insert("users", { isAnonymous: false });
  void insert("matches", {
    status: "active", visibility: "private", format: "race", targetScore: 1, problems: [{ problemId: PROBLEM, points: 1 }],
    allowedLangs: ["cpp"], allowCustomRuns: true, allowDebugger: true,
  });
  for (const seat of [0, 1]) {
    void insert("matchParticipants", { matchId: "matches:0", userId: `users:${seat}`, seat, score: 0, solvedCount: 0, attempts: 0 });
  }
  return {
    call,
    all,
    scheduled,
    deleted: ctx.storage.delete,
    timerStopped: ctx.scheduler.cancel,
    job: () => all("executionJobs")[0],
    /** What the rival sees of the player whose run this is, as `startJob` and the tests so far left it. */
    shows: (phase: string, passed: number, jobId = "executionJobs:0") =>
      void Object.assign(all("matchParticipants")[0], {
        liveProgress: { problemId: PROBLEM, lang: "cpp", jobId, phase, passed, total: TESTS, updatedAt: 1 },
      }),
    shown: () => all("matchParticipants")[0].liveProgress,
    said: () => all("executionSteps").map((s) => (s.event as { kind: string }).kind),
  };
}

/** The next look at the sandbox finds these events. `meanwhile` happens before the answer is here. */
function finds(events: SandboxRawEvent[], meanwhile?: () => Promise<unknown>) {
  sandbox.readSandboxEvents.mockImplementationOnce(async () => {
    await meanwhile?.();
    return { events, nextByteOffset: 0, exited: false };
  });
}

beforeEach(() => {
  vi.stubEnv("DAYTONA_API_KEY", "none");
  sandbox.createAndLaunchSandbox.mockResolvedValue(LAUNCHED);
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetAllMocks();
});

describe("a run in time", () => {
  it("is judged, and wins the duel", async () => {
    const b = backend();
    await b.call("provisionAndLaunch");
    finds([BUILT]);
    await b.call("pollAndGrade", { attempt: 0 });
    finds(PASSED);
    await b.call("pollAndGrade", { attempt: 1 });

    expect(b.job().status).toBe("completed");
    expect(b.said()).toEqual(["built", ...Array(TESTS).fill("tested"), "done"]);
    expect(b.all("submissions")).toMatchObject([{ verdict: "Accepted", passed: TESTS, total: TESTS }]);
    expect(b.all("verifiedSolves")).toHaveLength(1);
    expect(b.all("matches")[0]).toMatchObject({ status: "finished", winnerId: "users:0" });
    expect(sandbox.destroySandbox).toHaveBeenCalledTimes(1);
  });

  // The step that says so completes the run, and only then the result is recorded.
  it("gets its result if it does not compile", async () => {
    const b = backend();
    await b.call("provisionAndLaunch");
    finds([{ ...BUILT, ok: false, log: "error: no" }]);
    await b.call("pollAndGrade", { attempt: 0 });

    expect(b.job().status).toBe("completed");
    expect(b.said()).toEqual(["built", "done"]);
    expect(b.all("submissions")).toMatchObject([{ verdict: "CompileError", passed: 0, total: TESTS }]);
    expect(b.all("matchParticipants")[0].attempts).toBe(1);
  });

  it("says which tests were too slow because all of them together were", async () => {
    const b = backend();
    await b.call("provisionAndLaunch");
    finds([BUILT, ...PASSED.map((ev) => (ev.kind === "ran" && ev.caseIndex === TESTS - 1 ? { ...ev, timedOut: true, overBudget: true } : ev))]);
    await b.call("pollAndGrade", { attempt: 0 });

    const manifest = sandbox.createAndLaunchSandbox.mock.calls[0][1].manifest;
    expect(manifest.testBudgetMs).toBe(LIMITS.testBudgetMs);
    const said = b.all("executionSteps").flatMap((s) => {
      const event = s.event as { kind: string; result?: { stderr?: string } };
      return event.kind === "tested" ? [event.result?.stderr] : [];
    });
    expect(said.slice(0, -1).every((text) => text === undefined)).toBe(true);
    expect(said.at(-1)).toBe("All tests of a run together may take 120 seconds, and this run used them up.");
  });

  it("shows no time for the tests that were not run, and the slowest of the others as its own", async () => {
    const b = backend();
    await b.call("provisionAndLaunch");
    const cut = { timedOut: true, overBudget: true };
    finds([BUILT, ...PASSED.map((ev) => {
      if (ev.kind !== "ran" || ev.caseIndex < TESTS - 2) return ev;
      return ev.caseIndex === TESTS - 2 ? { ...ev, ...cut, elapsedMs: 3, cpuMs: 2 } : { ...ev, ...cut, elapsedMs: 0, cpuMs: 0 };
    })]);
    await b.call("pollAndGrade", { attempt: 0 });

    const times = b.all("executionSteps").flatMap((s) => {
      const event = s.event as { kind: string; result?: { runtimeMs: number } };
      return event.kind === "tested" ? [event.result!.runtimeMs] : [];
    });
    expect(times).toEqual([...Array(TESTS - 2).fill(5), 3, 0]);
    expect(b.all("submissions")).toMatchObject([{ verdict: "TimeLimitExceeded", passed: TESTS - 2, total: TESTS, maxWallMs: 5 }]);
  });

  it("stays completed if its sandbox cannot be deleted", async () => {
    const b = backend();
    await b.call("provisionAndLaunch");
    finds([BUILT, ...PASSED]);
    sandbox.destroySandbox.mockRejectedValueOnce(new Error("no answer"));
    await b.call("pollAndGrade", { attempt: 0 });

    expect(b.job().status).toBe("completed");
    expect(b.said().at(-1)).toBe("done");
  });
});

describe("a run that was given up", () => {
  it("starts no sandbox", async () => {
    const b = backend();
    await b.call("expireStaleJob");
    await b.call("provisionAndLaunch");

    expect(sandbox.createAndLaunchSandbox).not.toHaveBeenCalled();
    expect(b.job().status).toBe("failed");
  });

  it("does not come back when its sandbox is ready after all, and the sandbox is deleted", async () => {
    const b = backend();
    sandbox.createAndLaunchSandbox.mockImplementationOnce(async () => {
      await b.call("expireStaleJob");
      return LAUNCHED;
    });
    await b.call("provisionAndLaunch");

    expect(b.job().status).toBe("failed");
    expect(b.said()).toEqual(["trouble"]);
    expect(b.scheduled).not.toContain("execution:pollAndGrade");
    expect(sandbox.destroySandbox).toHaveBeenCalledWith(expect.anything(), LAUNCHED.sandboxId, LAUNCHED.execId);
  });

  it("gets no result from a look that was under way: no submission, no solve, and the duel goes on", async () => {
    const b = backend();
    await b.call("provisionAndLaunch");
    finds([BUILT]);
    await b.call("pollAndGrade", { attempt: 0 });
    finds(PASSED, () => b.call("expireStaleJob"));
    await b.call("pollAndGrade", { attempt: 1 });

    expect(b.job().status).toBe("failed");
    expect(b.said()).toEqual(["built", "trouble"]);
    expect(b.all("submissions")).toEqual([]);
    expect(b.all("verifiedSolves")).toEqual([]);
    expect(b.all("matches")[0]).toMatchObject({ status: "active", problems: [{ problemId: PROBLEM, points: 1 }] });
    expect(b.all("matchParticipants").map((p) => [p.score, p.attempts])).toEqual([[0, 0], [0, 0]]);
  });

  it("is over for the rival too, and leaves the duel going", async () => {
    const b = backend();
    b.shows("running", 2);
    await b.call("expireStaleJob");

    expect(b.shown()).toMatchObject({ phase: "done", verdict: "JudgeError", passed: 2, total: TESTS });
    expect(b.all("matches")[0].status).toBe("active");
  });

  it("ends a duel whose time is up and that waited only for it", async () => {
    const b = backend();
    Object.assign(b.all("matches")[0], { status: "settling", endsAt: 5, scheduledTimerId: "timer" });
    Object.assign(b.all("matchParticipants")[1], { score: 1, solvedCount: 1 });
    b.shows("running", 2);
    await b.call("expireStaleJob");

    expect(b.shown()).toMatchObject({ phase: "done" });
    expect(b.all("matches")[0]).toMatchObject({ status: "finished", finishReason: "timeout", winnerId: "users:1" });
    expect(b.timerStopped).toHaveBeenCalledWith("timer");
  });

  it("leaves a duel waiting for the run of the other player", async () => {
    const b = backend();
    Object.assign(b.all("matches")[0], { status: "settling", endsAt: 5 });
    b.all("executionJobs").push({ ...b.job(), _id: "executionJobs:1", ownerId: "users:1" });
    await b.call("expireStaleJob");

    expect(b.all("matches")[0].status).toBe("settling");
  });

  it("does not touch what the rival sees if it had ended before, or if a newer run is on", async () => {
    const ended = backend();
    ended.job().status = "completed";
    ended.shows("done", TESTS);
    await ended.call("expireStaleJob");
    expect(ended.shown()).toMatchObject({ phase: "done", passed: TESTS });
    expect(ended.said()).toEqual([]);

    const newer = backend();
    newer.shows("running", 1, "executionJobs:1");
    await newer.call("expireStaleJob");
    expect(newer.shown()).toMatchObject({ phase: "running", jobId: "executionJobs:1" });
  });

  it("needs no duel", async () => {
    const b = backend();
    delete b.job().matchId;
    await b.call("expireStaleJob");

    expect(b.job().status).toBe("failed");
    expect(b.all("matchParticipants").every((p) => p.liveProgress === undefined)).toBe(true);
  });

  it("keeps no files of a debugger run that nobody would delete", async () => {
    const b = backend("trace");
    await b.call("provisionAndLaunch");
    const traced: SandboxRawEvent = {
      seq: 0, kind: "traced", trouble: "", log: "", outputBytes: 0, outputPath: null, traceBytes: 100_000, tracePath: "/trace",
    };
    finds([traced], () => b.call("expireStaleJob"));
    await b.call("pollAndGrade", { attempt: 0 });

    expect(b.job().status).toBe("failed");
    expect(b.said()).toEqual(["trouble"]);
    expect(b.all("traceArtifacts")).toEqual([]);
    expect(b.deleted).toHaveBeenCalledWith("file");
  });
});

describe("a run that its player calls off", () => {
  it("is gone for the rival, who sees the player writing again", async () => {
    const b = backend();
    b.shows("running", 2);
    await b.call("cancelJob");

    expect(b.job().status).toBe("cancelled");
    expect(b.shown()).toBeUndefined();
    expect(b.all("matches")[0].status).toBe("active");
  });

  const START = { clientRun: 2, matchId: "matches:0", problemId: PROBLEM, lang: "cpp", source: "int main() {}" };

  it("is gone for the rival too if a run of the player's own tests takes its place", async () => {
    const b = backend();
    b.shows("running", 2);
    await b.call("startJob", { ...START, kind: "judge_custom", customCases: [{ label: "Mine", input: "1", expected: "1" }] });

    expect(b.all("executionJobs").map((j) => j.status)).toEqual(["cancelled", "queued"]);
    expect(b.shown()).toBeUndefined();
  });

  it("makes way for the next one, which the rival sees from its start", async () => {
    const b = backend();
    b.shows("running", 2);
    await b.call("startJob", { ...START, kind: "judge_official" });

    expect(b.all("executionJobs").map((j) => j.status)).toEqual(["cancelled", "queued"]);
    expect(b.shown()).toMatchObject({ phase: "queued", passed: 0, total: TESTS, jobId: "executionJobs:1" });
  });

  it("was none for the rival if it was a run of the player's own tests", async () => {
    const b = backend();
    b.job().kind = "judge_custom";
    b.shows("done", 2, "executionJobs:7");
    await b.call("cancelJob");

    expect(b.shown()).toMatchObject({ phase: "done", passed: 2 });
  });

  it("does not take a newer run with it", async () => {
    const b = backend();
    b.shows("queued", 0, "executionJobs:1");
    await b.call("cancelJob");

    expect(b.shown()).toMatchObject({ phase: "queued", jobId: "executionJobs:1" });
  });
});
