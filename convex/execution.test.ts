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
vi.mock("./lib/grader", () => ({
  getGrader: async () => ({
    getProblemInputs: () => ({ inputs: [] }),
    parseBuild: (b: { ok: boolean; log: string; ms: number }) => ({ ok: b.ok, log: b.log, compileMs: b.ms, diagnostics: [] }),
    gradeCase: ({ caseIndex }: { caseIndex: number }) => ({
      result: { index: caseIndex, verdict: "Accepted", runtimeMs: 5, cpuMs: 4, peakKb: 100 },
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
    scheduler: { runAfter: async (_: number, ref: FunctionReference<"action", "internal">) => void scheduled.push(getFunctionName(ref)) },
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
  void insert("matches", { status: "active", visibility: "private", format: "race", targetScore: 1, problems: [{ problemId: PROBLEM, points: 1 }] });
  for (const seat of [0, 1]) {
    void insert("matchParticipants", { matchId: "matches:0", userId: `users:${seat}`, seat, score: 0, solvedCount: 0, attempts: 0 });
  }
  return {
    call,
    all,
    scheduled,
    deleted: ctx.storage.delete,
    job: () => all("executionJobs")[0],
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
