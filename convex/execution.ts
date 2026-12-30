import { ConvexError, v } from "convex/values";
import { getAuthUserId } from "@convex-dev/auth/server";
import { internal } from "./_generated/api";
import type { Doc, Id } from "./_generated/dataModel";
import { env, internalAction, internalMutation, internalQuery, mutation, query } from "./_generated/server";
import {
  getProblemMeta,
  LANG_CAPABILITIES,
  LIMITS,
  parseProblemId,
  runLimits,
  sha256Hex,
  utf8ByteLength,
  vClientOrigin,
  vCustomCase,
  vDiagnostic,
  vJobKind,
  vLangId,
  vStepEvent,
  vVerdict,
  watchdogMs,
  type Diagnostic,
  type GradedCase,
  type Verdict,
} from "./lib/protocol";
import { getGrader } from "./lib/grader";
import { cancelJobTx } from "./lib/jobs";
import { settleMatchSubmissionTx, updateMatchLiveProgressTx, withdrawMatchRunTx } from "./lib/matchSettlement";
import {
  createAndLaunchSandbox,
  daytona,
  destroySandbox,
  readSandboxEvents,
  readSandboxFileBytes,
  readSandboxFileText,
} from "./lib/sandbox";
import { spendRunTx } from "./lib/runLimits";

/** Whether a run was called off or given up. Whoever waited for it was told so, and nothing its sandbox still does may change that. */
function isOver(job: Doc<"executionJobs">): boolean {
  return job.cancelRequested || job.status === "cancelled" || job.status === "failed";
}

const OVER_BUDGET = `All tests of a run together may take ${LIMITS.testBudgetMs / 1000} seconds, and this run used them up.`;

export const startJob = mutation({
  args: {
    kind: vJobKind,
    clientRun: v.number(),
    matchId: v.optional(v.id("matches")),
    problemId: v.string(),
    lang: vLangId,
    source: v.string(),
    customCases: v.optional(v.array(vCustomCase)),
    traceInput: v.optional(v.string()),
    limitMs: v.optional(v.number()),
    memoryLimitMb: v.optional(v.number()),
    clientOrigin: v.optional(vClientOrigin),
  },
  handler: async (ctx, args) => {
    const ownerId = await getAuthUserId(ctx);
    if (!ownerId) throw new ConvexError("UNAUTHENTICATED");

    const user = await ctx.db.get(ownerId);
    const isAnonymous = user?.isAnonymous ?? false;

    const cap = LANG_CAPABILITIES[args.lang];
    if (args.kind === "trace" && !cap.traceEnabled) {
      throw new ConvexError(`Cloud tracing is not enabled for ${args.lang} yet.`);
    }
    if (args.kind !== "trace" && !cap.judgeEnabled) {
      throw new ConvexError(`Cloud judging is not enabled for ${args.lang}.`);
    }

    const parsedPid = parseProblemId(args.problemId);
    if (!parsedPid.ok) throw new ConvexError(parsedPid.reason);
    const meta = getProblemMeta(parsedPid.value)!;
    if (args.kind === "judge_official" && !meta.hasTrials) {
      throw new ConvexError("This problem has no server trial suite yet.");
    }

    if (utf8ByteLength(args.source) > LIMITS.maxSourceBytes) {
      throw new ConvexError("Source code exceeds 256 KiB limit.");
    }

    if (args.kind === "judge_custom") {
      const cases = args.customCases ?? [];
      if (cases.length === 0 || cases.length > LIMITS.maxCustomCases) {
        throw new ConvexError(`Custom runs require between 1 and ${LIMITS.maxCustomCases} cases.`);
      }
    }

    const now = Date.now();
    let matchParticipantId: Id<"matchParticipants"> | null = null;
    if (args.matchId) {
      const match = await ctx.db.get(args.matchId);
      if (!match) throw new ConvexError("MATCH_NOT_FOUND");
      if (match.status !== "active") {
        throw new ConvexError("Match is not active.");
      }
      if (match.endsAt !== undefined && now > match.endsAt) {
        throw new ConvexError("Match time has expired.");
      }
      const participant = await ctx.db
        .query("matchParticipants")
        .withIndex("by_match_user", (q) => q.eq("matchId", args.matchId!).eq("userId", ownerId))
        .unique();
      if (!participant) throw new ConvexError("NOT_IN_MATCH");
      matchParticipantId = participant._id;

      if (!match.allowedLangs.includes(args.lang)) {
        throw new ConvexError(`Language ${args.lang} is not allowed in this match.`);
      }
      if (args.kind === "judge_custom" && !match.allowCustomRuns) {
        throw new ConvexError("Custom runs are disabled in this match.");
      }
      if (args.kind === "trace" && !match.allowDebugger) {
        throw new ConvexError("Cloud debugger is disabled in this match.");
      }
      const matchProb = match.problems.find((p) => p.problemId === parsedPid.value);
      if (!matchProb) {
        throw new ConvexError("That problem is not part of this match.");
      }
      if (args.kind === "judge_official") {
        if (matchProb.claimedBy !== undefined) {
          throw new ConvexError("That problem has already been locked out.");
        }
        if (
          participant.lastSubmittedAt !== undefined &&
          now - participant.lastSubmittedAt < LIMITS.matchSubmitCooldownMs
        ) {
          throw new ConvexError("Wait a few seconds between official match submissions.");
        }
      }
    }

    await spendRunTx(ctx, { ownerId, isAnonymous });

    const sameKinds: Array<"judge_official" | "judge_custom" | "trace"> =
      args.kind === "trace" ? ["trace"] : ["judge_official", "judge_custom"];
    for (const k of sameKinds) {
      for (const st of ["queued", "running"] as const) {
        const prev = await ctx.db
          .query("executionJobs")
          .withIndex("by_owner_kind_status", (q) =>
            q.eq("ownerId", ownerId).eq("kind", k).eq("status", st),
          )
          .collect();
        for (const old of prev) {
          await cancelJobTx(ctx, old, "You started another run, which took the place of this one.");
          await withdrawMatchRunTx(ctx, old);
        }
      }
    }

    const { limitMs, memoryLimitMb } = runLimits(args.kind, meta, args);
    const tests =
      args.kind === "judge_official"
        ? meta.sampleCount + meta.hiddenCount
        : args.kind === "judge_custom"
          ? (args.customCases ?? []).length
          : 1;

    const jobId = await ctx.db.insert("executionJobs", {
      ownerId,
      isAnonymous,
      clientOrigin: args.clientOrigin ?? "web",
      kind: args.kind,
      clientRun: args.clientRun,
      matchId: args.matchId,
      problemId: parsedPid.value,
      lang: args.lang,
      source: args.source,
      customCases: args.kind === "judge_custom" ? args.customCases : undefined,
      traceInput: args.kind === "trace" ? (args.traceInput ?? "") : undefined,
      limitMs,
      memoryLimitMb,
      status: "queued",
      eventsReadBytes: 0,
      lastSeq: -1,
      cancelRequested: false,
      createdAt: now,
      expiresAt: now + LIMITS.jobRowTtlMs,
    });

    if (args.matchId && matchParticipantId && args.kind === "judge_official") {
      await ctx.db.patch(matchParticipantId, {
        lastSubmittedAt: now,
        activeProblemId: parsedPid.value,
        liveProgress: {
          problemId: parsedPid.value,
          lang: args.lang,
          jobId,
          phase: "queued",
          passed: 0,
          total: tests,
          updatedAt: now,
        },
      });
      await ctx.db.insert("matchEvents", {
        matchId: args.matchId,
        actorId: ownerId,
        event: {
          kind: "submission_started",
          userId: ownerId,
          problemId: parsedPid.value,
          lang: args.lang,
        },
        createdAt: now,
      });
    }

    await ctx.scheduler.runAfter(0, internal.execution.provisionAndLaunch, { jobId });
    await ctx.scheduler.runAfter(watchdogMs(limitMs, tests), internal.execution.expireStaleJob, { jobId });

    return { jobId, clientRun: args.clientRun };
  },
});

export const cancelJob = mutation({
  args: { jobId: v.id("executionJobs") },
  handler: async (ctx, { jobId }) => {
    const ownerId = await getAuthUserId(ctx);
    if (!ownerId) throw new ConvexError("UNAUTHENTICATED");

    const job = await ctx.db.get(jobId);
    if (!job || job.ownerId !== ownerId) return;
    if (job.status === "completed" || job.status === "failed" || job.status === "cancelled") return;

    await cancelJobTx(ctx, job);
    await withdrawMatchRunTx(ctx, job);
  },
});

export const watchJob = query({
  args: { jobId: v.id("executionJobs") },
  handler: async (ctx, { jobId }) => {
    const ownerId = await getAuthUserId(ctx);
    if (!ownerId) return null;

    const job = await ctx.db.get(jobId);
    if (!job || job.ownerId !== ownerId) return null;

    const rawSteps = await ctx.db
      .query("executionSteps")
      .withIndex("by_job_seq", (q) => q.eq("jobId", jobId))
      .collect();

    const steps = await Promise.all(
      rawSteps.map(async (s) => {
        if (s.event.kind === "traced") {
          const rawUrl =
            s.event.raw.kind === "blob" ? await ctx.storage.getUrl(s.event.raw.storageId) : null;
          const outputUrl =
            s.event.output.kind === "blob"
              ? await ctx.storage.getUrl(s.event.output.storageId)
              : null;
          return {
            seq: s.seq,
            event: {
              kind: "traced" as const,
              trouble: s.event.trouble,
              log: s.event.log,
              rawInline: s.event.raw.kind === "inline" ? s.event.raw.text : null,
              rawUrl,
              outputInline: s.event.output.kind === "inline" ? s.event.output.text : null,
              outputUrl,
            },
          };
        }
        return { seq: s.seq, event: s.event };
      }),
    );

    return {
      jobId,
      kind: job.kind,
      clientRun: job.clientRun,
      status: job.status,
      steps,
    };
  },
});

export const getJobInternal = internalQuery({
  args: { jobId: v.id("executionJobs") },
  handler: async (ctx, { jobId }) => {
    const job = await ctx.db.get(jobId);
    if (!job) return null;
    const steps = await ctx.db
      .query("executionSteps")
      .withIndex("by_job_seq", (q) => q.eq("jobId", jobId))
      .collect();
    return { job, steps };
  },
});

export const markSandboxLaunched = internalMutation({
  args: { jobId: v.id("executionJobs"), sandboxId: v.string(), execId: v.string() },
  handler: async (ctx, { jobId, sandboxId, execId }) => {
    const job = await ctx.db.get(jobId);
    if (!job || isOver(job)) {
      return { cancelled: true };
    }
    await ctx.db.patch(jobId, {
      status: "running",
      sandboxId,
      daytonaExecId: execId,
    });
    return { cancelled: false };
  },
});

export const advanceOffset = internalMutation({
  args: { jobId: v.id("executionJobs"), eventsReadBytes: v.number() },
  handler: async (ctx, { jobId, eventsReadBytes }) => {
    const job = await ctx.db.get(jobId);
    if (job && eventsReadBytes > job.eventsReadBytes) {
      await ctx.db.patch(jobId, { eventsReadBytes });
    }
  },
});

export const appendStep = internalMutation({
  args: {
    jobId: v.id("executionJobs"),
    seq: v.number(),
    event: vStepEvent,
    traceStorageId: v.optional(v.id("_storage")),
    traceByteLength: v.optional(v.number()),
    outputStorageId: v.optional(v.id("_storage")),
    outputByteLength: v.optional(v.number()),
  },
  handler: async (ctx, args) => {
    const job = await ctx.db.get(args.jobId);
    if (!job || isOver(job)) {
      // Without a step that names them, nothing would ever delete these files.
      for (const id of [args.traceStorageId, args.outputStorageId]) {
        if (id) await ctx.storage.delete(id);
      }
      return { cancelled: true };
    }
    const dup = await ctx.db
      .query("executionSteps")
      .withIndex("by_job_seq", (q) => q.eq("jobId", args.jobId).eq("seq", args.seq))
      .unique();
    if (dup) return { cancelled: false };

    const now = Date.now();
    await ctx.db.insert("executionSteps", {
      jobId: args.jobId,
      seq: args.seq,
      event: args.event,
      createdAt: now,
    });

    const ttl = job.isAnonymous ? LIMITS.anonTraceTtlMs : LIMITS.linkedTraceTtlMs;
    if (args.traceStorageId) {
      await ctx.db.insert("traceArtifacts", {
        ownerId: job.ownerId,
        jobId: args.jobId,
        lang: job.lang,
        storageId: args.traceStorageId,
        byteLength: args.traceByteLength ?? 0,
        createdAt: now,
        expiresAt: now + ttl,
      });
    }
    if (args.outputStorageId) {
      await ctx.db.insert("traceArtifacts", {
        ownerId: job.ownerId,
        jobId: args.jobId,
        lang: job.lang,
        storageId: args.outputStorageId,
        byteLength: args.outputByteLength ?? 0,
        createdAt: now,
        expiresAt: now + ttl,
      });
    }

    const patch: { lastSeq: number; status?: "running" | "completed" | "failed" } = {
      lastSeq: Math.max(job.lastSeq, args.seq),
    };
    if (args.event.kind === "trouble") {
      patch.status = "failed";
    } else if (
      args.event.kind === "done" ||
      args.event.kind === "traced" ||
      (args.event.kind === "built" && !args.event.ok)
    ) {
      patch.status = "completed";
    } else if (job.status === "queued") {
      patch.status = "running";
    }
    await ctx.db.patch(args.jobId, patch);
    if (job.matchId) {
      await updateMatchLiveProgressTx(ctx, { job, event: args.event, now });
    }
    return { cancelled: false };
  },
});

export const recordOfficialResult = internalMutation({
  args: {
    jobId: v.id("executionJobs"),
    verdict: vVerdict,
    passed: v.number(),
    total: v.number(),
    compileMs: v.number(),
    maxWallMs: v.number(),
    maxCpuMs: v.number(),
    sumCpuMs: v.number(),
    maxPeakKb: v.number(),
    compileStderr: v.string(),
    diagnostics: v.array(vDiagnostic),
    doneSeq: v.number(),
  },
  handler: async (ctx, args) => {
    const job = await ctx.db.get(args.jobId);
    // One that is completed goes on: a program that does not compile is, before its result gets here.
    if (!job || isOver(job)) return null;

    let submissionId: Id<"submissions"> | undefined;
    if (job.kind === "judge_official") {
      const existingSub = await ctx.db
        .query("submissions")
        .withIndex("by_job", (q) => q.eq("jobId", args.jobId))
        .unique();
      if (existingSub) {
        submissionId = existingSub._id;
      } else {
        const now = Date.now();
        const sourceSha256 = await sha256Hex(job.source);
        const keepSource =
          utf8ByteLength(job.source) <= LIMITS.maxStoredSubmissionSourceBytes
            ? job.source
            : undefined;
        submissionId = await ctx.db.insert("submissions", {
          userId: job.ownerId,
          isAnonymous: job.isAnonymous,
          clientOrigin: job.clientOrigin,
          jobId: args.jobId,
          matchId: job.matchId,
          problemId: job.problemId,
          lang: job.lang,
          verdict: args.verdict,
          passed: args.passed,
          total: args.total,
          compileMs: args.compileMs,
          maxWallMs: args.maxWallMs,
          maxCpuMs: args.maxCpuMs,
          sumCpuMs: args.sumCpuMs,
          maxPeakKb: args.maxPeakKb,
          sourceSha256,
          source: keepSource,
          submittedAt: job.createdAt,
          createdAt: now,
        });

        if (args.verdict === "Accepted") {
          const prevSolve = await ctx.db
            .query("verifiedSolves")
            .withIndex("by_user_problem_lang", (q) =>
              q.eq("userId", job.ownerId).eq("problemId", job.problemId).eq("lang", job.lang),
            )
            .unique();
          if (!prevSolve) {
            await ctx.db.insert("verifiedSolves", {
              userId: job.ownerId,
              isAnonymous: job.isAnonymous,
              problemId: job.problemId,
              lang: job.lang,
              firstSolvedAt: now,
              bestCpuMs: args.maxCpuMs,
              bestSumCpuMs: args.sumCpuMs,
              bestWallMs: args.maxWallMs,
              bestPeakKb: args.maxPeakKb,
              bestAchievedAt: now,
              bestSubmissionId: submissionId,
            });
          } else if (
            args.maxCpuMs < prevSolve.bestCpuMs ||
            (args.maxCpuMs === prevSolve.bestCpuMs && args.sumCpuMs < prevSolve.bestSumCpuMs)
          ) {
            await ctx.db.patch(prevSolve._id, {
              bestCpuMs: args.maxCpuMs,
              bestSumCpuMs: args.sumCpuMs,
              bestWallMs: args.maxWallMs,
              bestPeakKb: args.maxPeakKb,
              bestAchievedAt: now,
              bestSubmissionId: submissionId,
            });
          }
        }
      }
    }

    const dup = await ctx.db
      .query("executionSteps")
      .withIndex("by_job_seq", (q) => q.eq("jobId", args.jobId).eq("seq", args.doneSeq))
      .unique();
    if (!dup) {
      await ctx.db.insert("executionSteps", {
        jobId: args.jobId,
        seq: args.doneSeq,
        event: {
          kind: "done",
          overall: args.verdict,
          passed: args.passed,
          total: args.total,
          compileMs: args.compileMs,
          maxRuntimeMs: args.maxWallMs,
          maxCpuMs: args.maxCpuMs,
          sumCpuMs: args.sumCpuMs,
          maxPeakKb: args.maxPeakKb,
          compileStderr: args.compileStderr,
          diagnostics: args.diagnostics,
          submissionId,
        },
        createdAt: Date.now(),
      });
    }

    await ctx.db.patch(args.jobId, {
      status: "completed",
      lastSeq: Math.max(job.lastSeq, args.doneSeq),
    });

    if (job.matchId && submissionId) {
      await settleMatchSubmissionTx(ctx, {
        job,
        verdict: args.verdict,
        passed: args.passed,
        total: args.total,
        maxCpuMs: args.maxCpuMs,
        submissionId,
        now: Date.now(),
      });
    }
    return submissionId ?? null;
  },
});

export const provisionAndLaunch = internalAction({
  args: { jobId: v.id("executionJobs") },
  handler: async (ctx, { jobId }) => {
    const snap = await ctx.runQuery(internal.execution.getJobInternal, { jobId });
    if (!snap || isOver(snap.job)) return;
    const { job } = snap;

    if (!env.DAYTONA_API_KEY) {
      await ctx.runMutation(internal.execution.appendStep, {
        jobId,
        seq: 0,
        event: {
          kind: "trouble",
          message: "DAYTONA_API_KEY is not configured on this Convex deployment yet.",
        },
      });
      return;
    }

    try {
      let inputs: readonly string[];
      if (job.kind === "judge_official") {
        const g = await getGrader();
        const spec = g.getProblemInputs(job.problemId);
        inputs = spec.inputs;
      } else if (job.kind === "judge_custom") {
        inputs = (job.customCases ?? []).map((c) => c.input);
      } else {
        inputs = [job.traceInput ?? ""];
      }

      const launched = await createAndLaunchSandbox(ctx, {
        ownerId: job.ownerId,
        image: env.DAYTONA_RUNNER_IMAGE,
        manifest: {
          jobId,
          kind: job.kind === "trace" ? "trace" : "judge",
          lang: job.lang,
          source: job.source,
          inputs,
          timeLimitMs: job.limitMs,
          testBudgetMs: LIMITS.testBudgetMs,
          memoryLimitMb: job.memoryLimitMb,
          maxStdoutBytes: LIMITS.maxGradedStdoutBytes,
          maxTraceBytes: LIMITS.maxTraceBytes,
        },
      });

      const { cancelled } = await ctx.runMutation(internal.execution.markSandboxLaunched, {
        jobId,
        sandboxId: launched.sandboxId,
        execId: launched.execId,
      });

      if (cancelled) {
        await destroySandbox(ctx, launched.sandboxId, launched.execId);
        return;
      }

      await ctx.scheduler.runAfter(200, internal.execution.pollAndGrade, { jobId, attempt: 0 });
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      await ctx.runMutation(internal.execution.appendStep, {
        jobId,
        seq: 0,
        event: { kind: "trouble", message: `Failed to launch cloud sandbox: ${message}` },
      });
    }
  },
});

export const pollAndGrade = internalAction({
  args: { jobId: v.id("executionJobs"), attempt: v.number() },
  handler: async (ctx, { jobId, attempt }) => {
    const snap = await ctx.runQuery(internal.execution.getJobInternal, { jobId });
    if (!snap) return;
    const { job, steps } = snap;
    if (!job.sandboxId || !job.daytonaExecId) return;

    if (job.cancelRequested || job.status === "cancelled") {
      await destroySandbox(ctx, job.sandboxId, job.daytonaExecId);
      return;
    }
    if (job.status === "completed" || job.status === "failed") {
      await destroySandbox(ctx, job.sandboxId, job.daytonaExecId);
      return;
    }

    try {
      const polled = await readSandboxEvents(ctx, {
        sandboxId: job.sandboxId,
        jobId,
        execId: job.daytonaExecId,
        fromByteOffset: job.eventsReadBytes,
      });

      if (polled.nextByteOffset > job.eventsReadBytes) {
        await ctx.runMutation(internal.execution.advanceOffset, {
          jobId,
          eventsReadBytes: polled.nextByteOffset,
        });
      }

      const grader = await getGrader();
      const recordedSeqs = new Set(steps.map((s) => s.seq));
      const allGraded: GradedCase[] = [];
      let compileMs = 0;
      let compileLog = "";
      let compileDiags: Diagnostic[] = [];
      for (const s of steps) {
        if (s.event.kind === "built") {
          compileMs = s.event.compileMs;
          compileLog = s.event.log;
          compileDiags = s.event.diagnostics;
        } else if (s.event.kind === "tested") {
          allGraded.push(s.event.result);
        }
      }

      let finished = false;
      for (const ev of polled.events) {
        if (recordedSeqs.has(ev.seq)) continue;

        if (ev.kind === "built") {
          const parsed = grader.parseBuild({ lang: job.lang, ok: ev.ok, log: ev.log, ms: ev.ms });
          compileMs = parsed.compileMs;
          compileLog = parsed.log;
          compileDiags = parsed.diagnostics;
          await ctx.runMutation(internal.execution.appendStep, {
            jobId,
            seq: ev.seq,
            event: {
              kind: "built",
              ok: parsed.ok,
              compileMs: parsed.compileMs,
              log: parsed.log,
              diagnostics: parsed.diagnostics,
            },
          });
          if (!parsed.ok) {
            if (job.kind === "judge_official") {
              const problemMeta = getProblemMeta(job.problemId);
              await ctx.runMutation(internal.execution.recordOfficialResult, {
                jobId,
                verdict: "CompileError",
                passed: 0,
                total: (problemMeta?.sampleCount ?? 0) + (problemMeta?.hiddenCount ?? 0),
                compileMs: parsed.compileMs,
                maxWallMs: 0,
                maxCpuMs: 0,
                sumCpuMs: 0,
                maxPeakKb: 0,
                compileStderr: parsed.log,
                diagnostics: parsed.diagnostics,
                doneSeq: ev.seq + 1,
              });
            }
            finished = true;
            break;
          }
        } else if (ev.kind === "ran") {
          const customCase = job.customCases?.[ev.caseIndex];
          const outputTruncated = ev.outputTruncated || ev.stdoutBytes > LIMITS.maxGradedStdoutBytes;
          const stdout =
            outputTruncated || !ev.stdoutPath
              ? ""
              : await readSandboxFileText(ctx, job.sandboxId, ev.stdoutPath);
          const g = grader.gradeCase(
            job.kind === "judge_official"
              ? {
                  mode: "official",
                  problemId: job.problemId,
                  caseIndex: ev.caseIndex,
                  lang: job.lang,
                  run: {
                    stdout,
                    stderr: ev.stderr,
                    exitCode: ev.exitCode,
                    timedOut: ev.timedOut,
                    elapsedMs: ev.elapsedMs,
                    cpuMs: ev.cpuMs,
                    peakKb: ev.peakKb,
                    outputTruncated,
                  },
                }
              : {
                  mode: "custom",
                  problemId: job.problemId,
                  caseIndex: ev.caseIndex,
                  lang: job.lang,
                  label: customCase?.label ?? `Custom #${ev.caseIndex + 1}`,
                  input: customCase?.input ?? "",
                  expected: customCase?.expected ?? "",
                  timeLimitMs: job.limitMs,
                  memoryLimitMb: job.memoryLimitMb,
                  run: {
                    stdout,
                    stderr: ev.stderr,
                    exitCode: ev.exitCode,
                    timedOut: ev.timedOut,
                    elapsedMs: ev.elapsedMs,
                    cpuMs: ev.cpuMs,
                    peakKb: ev.peakKb,
                    outputTruncated,
                  },
                },
          );
          // The grader takes a time of 0 for one that nobody measured and puts the limit there. A test that was not run took none.
          const graded: GradedCase = ev.overBudget
            ? { ...g.result, stderr: OVER_BUDGET, runtimeMs: ev.elapsedMs }
            : g.result;
          const caseDiags: Diagnostic[] = outputTruncated ? [] : g.diagnostics;

          if (compileDiags.length === 0 && caseDiags.length > 0) {
            compileDiags = caseDiags;
          }
          allGraded.push(graded);
          await ctx.runMutation(internal.execution.appendStep, {
            jobId,
            seq: ev.seq,
            event: { kind: "tested", result: graded },
          });
        } else if (ev.kind === "traced") {
          let outputStorageId: Id<"_storage"> | undefined;
          let outputPayload:
            | { kind: "inline"; text: string }
            | { kind: "blob"; storageId: Id<"_storage">; byteLength: number };

          if (!ev.outputPath || ev.outputBytes === 0) {
            outputPayload = { kind: "inline", text: "" };
          } else if (ev.outputBytes <= 64 * 1024) {
            const outputText = await readSandboxFileText(ctx, job.sandboxId, ev.outputPath);
            outputPayload = { kind: "inline", text: outputText };
          } else {
            const buf = await readSandboxFileBytes(ctx, job.sandboxId, ev.outputPath);
            outputStorageId = await ctx.storage.store(new Blob([buf], { type: "text/plain" }));
            outputPayload = { kind: "blob", storageId: outputStorageId, byteLength: buf.byteLength };
          }

          let traceStorageId: Id<"_storage"> | undefined;
          let rawPayload:
            | { kind: "inline"; text: string }
            | { kind: "blob"; storageId: Id<"_storage">; byteLength: number };

          if (!ev.tracePath || ev.traceBytes === 0) {
            rawPayload = { kind: "inline", text: "" };
          } else if (ev.traceBytes <= 64 * 1024) {
            const rawText = await readSandboxFileText(ctx, job.sandboxId, ev.tracePath);
            rawPayload = { kind: "inline", text: rawText };
          } else {
            const buf = await readSandboxFileBytes(ctx, job.sandboxId, ev.tracePath);
            traceStorageId = await ctx.storage.store(new Blob([buf], { type: "text/plain" }));
            rawPayload = { kind: "blob", storageId: traceStorageId, byteLength: buf.byteLength };
          }

          await ctx.runMutation(internal.execution.appendStep, {
            jobId,
            seq: ev.seq,
            event: {
              kind: "traced",
              trouble: ev.trouble,
              log: ev.log,
              raw: rawPayload,
              output: outputPayload,
            },
            traceStorageId,
            traceByteLength: ev.traceBytes,
            outputStorageId,
            outputByteLength: ev.outputBytes,
          });
          finished = true;
          break;
        } else if (ev.kind === "trouble") {
          await ctx.runMutation(internal.execution.appendStep, {
            jobId,
            seq: ev.seq,
            event: { kind: "trouble", message: ev.message },
          });
          finished = true;
          break;
        } else if (ev.kind === "done") {
          if (job.kind !== "trace") {
            let overall: Verdict = "Accepted";
            let passed = 0;
            let maxWallMs = 0;
            let maxCpuMs = 0;
            let sumCpuMs = 0;
            let maxPeakKb = 0;
            for (const c of allGraded) {
              if (c.runtimeMs > maxWallMs) maxWallMs = c.runtimeMs;
              if (c.cpuMs > maxCpuMs) maxCpuMs = c.cpuMs;
              sumCpuMs += c.cpuMs;
              if (c.peakKb > maxPeakKb) maxPeakKb = c.peakKb;
              if (c.verdict === "Accepted") {
                passed += 1;
              } else if (overall === "Accepted") {
                overall = c.verdict;
              }
            }
            const meta = getProblemMeta(job.problemId);
            const expectedTotal =
              job.kind === "judge_official"
                ? (meta?.sampleCount ?? 0) + (meta?.hiddenCount ?? 0)
                : (job.customCases?.length ?? allGraded.length);
            if (allGraded.length < expectedTotal && overall === "Accepted") {
              overall = "JudgeError";
            }
            await ctx.runMutation(internal.execution.recordOfficialResult, {
              jobId,
              verdict: overall,
              passed,
              total: expectedTotal,
              compileMs,
              maxWallMs,
              maxCpuMs,
              sumCpuMs,
              maxPeakKb,
              compileStderr: compileLog,
              diagnostics: compileDiags,
              doneSeq: ev.seq,
            });
          }
          finished = true;
          break;
        }
      }

      if (finished || polled.exited) {
        if (!finished) {
          await ctx.runMutation(internal.execution.appendStep, {
            jobId,
            seq: Math.max(job.lastSeq + 1, polled.events.length),
            event: {
              kind: "trouble",
              message: "The cloud sandbox exited before finishing all tests.",
            },
          });
        }
        await destroySandbox(ctx, job.sandboxId, job.daytonaExecId);
        return;
      }

      const nextDelay = attempt < 4 ? 250 : attempt < 15 ? 400 : 750;
      await ctx.scheduler.runAfter(nextDelay, internal.execution.pollAndGrade, {
        jobId,
        attempt: attempt + 1,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      await ctx.runMutation(internal.execution.appendStep, {
        jobId,
        seq: job.lastSeq + 1,
        event: { kind: "trouble", message: `Cloud runner error: ${message}` },
      });
      await destroySandbox(ctx, job.sandboxId, job.daytonaExecId);
    }
  },
});

export const verifyGrader = internalAction({
  args: { problemId: v.optional(v.string()) },
  handler: async (_ctx, { problemId }) => {
    const pid = problemId ?? "cses/1068";
    const g = await getGrader();
    const spec = g.getProblemInputs(pid);
    const ac = g.gradeCase({
      mode: "official",
      problemId: pid,
      caseIndex: 0,
      lang: "cpp",
      run: {
        stdout: "3 10 5 16 8 4 2 1\n",
        stderr: "",
        exitCode: 0,
        timedOut: false,
        elapsedMs: 12,
        cpuMs: 8,
        peakKb: 1024,
        outputTruncated: false,
      },
    });
    const hiddenWa = g.gradeCase({
      mode: "official",
      problemId: pid,
      caseIndex: spec.sampleCount,
      lang: "cpp",
      run: {
        stdout: "wrong\n",
        stderr: "",
        exitCode: 0,
        timedOut: false,
        elapsedMs: 15,
        cpuMs: 9,
        peakKb: 1024,
        outputTruncated: false,
      },
    });
    return {
      problemId: spec.problemId,
      sampleCount: spec.sampleCount,
      hiddenCount: spec.hiddenCount,
      sample0Verdict: ac.result.verdict,
      hiddenVerdict: hiddenWa.result.verdict,
      hiddenRedacted:
        hiddenWa.result.isHidden &&
        hiddenWa.result.actual === "" &&
        hiddenWa.result.diffLines.length === 0 &&
        hiddenWa.result.marks.every((m) => m === 1 || m === 2),
    };
  },
});

export const teardownSandbox = internalAction({
  args: { sandboxId: v.string(), execId: v.optional(v.string()) },
  handler: async (ctx, { sandboxId, execId }) => {
    await destroySandbox(ctx, sandboxId, execId);
  },
});

export const expireStaleJob = internalMutation({
  args: { jobId: v.id("executionJobs") },
  handler: async (ctx, { jobId }) => {
    const job = await ctx.db.get(jobId);
    if (!job || (job.status !== "queued" && job.status !== "running")) return;

    const now = Date.now();
    const seq = job.lastSeq + 1;
    const event = { kind: "trouble" as const, message: "Cloud execution timed out before finishing." };
    await ctx.db.insert("executionSteps", { jobId, seq, event, createdAt: now });
    await ctx.db.patch(jobId, { status: "failed", lastSeq: seq });
    // As for every run that fails: the rival sees that it is over, and a duel that waited only for it ends.
    await updateMatchLiveProgressTx(ctx, { job, event, now });
    if (job.sandboxId) {
      await ctx.scheduler.runAfter(0, internal.execution.teardownSandbox, {
        sandboxId: job.sandboxId,
        execId: job.daytonaExecId,
      });
    }
  },
});

export const pruneExpiredArtifacts = internalMutation({
  args: {},
  handler: async (ctx) => {
    const now = Date.now();
    const expiredTraces = await ctx.db
      .query("traceArtifacts")
      .withIndex("by_expires_at", (q) => q.lt("expiresAt", now))
      .take(100);
    for (const row of expiredTraces) {
      if (await ctx.db.system.get(row.storageId)) {
        await ctx.storage.delete(row.storageId);
      }
      await ctx.db.delete(row._id);
    }

    const expiredJobs = await ctx.db
      .query("executionJobs")
      .withIndex("by_expires_at", (q) => q.lt("expiresAt", now))
      .take(100);
    for (const job of expiredJobs) {
      const steps = await ctx.db
        .query("executionSteps")
        .withIndex("by_job_seq", (q) => q.eq("jobId", job._id))
        .collect();
      for (const s of steps) {
        await ctx.db.delete(s._id);
      }
      await ctx.db.delete(job._id);
    }

    await daytona.purgeExecutions(ctx, { olderThanMs: LIMITS.jobRowTtlMs });
    await daytona.purgeSandboxes(ctx, { olderThanMs: LIMITS.jobRowTtlMs });
  },
});

export const gcStaleGuests = internalMutation({
  args: {},
  handler: async (ctx) => {
    const cutoff = Date.now() - LIMITS.guestVaultGcMs;
    const stale = await ctx.db
      .query("users")
      .withIndex("by_anon_last_seen", (q) => q.eq("isAnonymous", true).lt("lastSeenAt", cutoff))
      .take(50);

    for (const u of stale) {
      const entries = await ctx.db
        .query("vaultEntries")
        .withIndex("by_owner", (q) => q.eq("ownerId", u._id))
        .collect();
      for (const e of entries) {
        if (e.payload.kind === "blob" && (await ctx.db.system.get(e.payload.storageId))) {
          await ctx.storage.delete(e.payload.storageId);
        }
        await ctx.db.delete(e._id);
      }
      const traces = await ctx.db
        .query("traceArtifacts")
        .withIndex("by_owner_created", (q) => q.eq("ownerId", u._id))
        .collect();
      for (const t of traces) {
        if (await ctx.db.system.get(t.storageId)) {
          await ctx.storage.delete(t.storageId);
        }
        await ctx.db.delete(t._id);
      }
      const solves = await ctx.db
        .query("verifiedSolves")
        .withIndex("by_user", (q) => q.eq("userId", u._id))
        .collect();
      for (const s of solves) await ctx.db.delete(s._id);

      const subs = await ctx.db
        .query("submissions")
        .withIndex("by_user_created", (q) => q.eq("userId", u._id))
        .collect();
      for (const s of subs) await ctx.db.delete(s._id);

      await ctx.db.delete(u._id);
    }
  },
});
