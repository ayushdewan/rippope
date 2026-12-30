import type { Doc, Id } from "../_generated/dataModel";
import type { MutationCtx } from "../_generated/server";
import { cancelJobTx } from "./jobs";
import {
  applyAcceptedClaim,
  computeEloUpdate,
  resolveTimeoutOutcome,
} from "./matchEngine";
import {
  LIMITS,
  type MatchFinishReason,
  type StepEvent,
  type Verdict,
} from "./protocol";

/** Stops a timer that has not gone off yet. One that is going off is the caller itself, which cannot cancel itself. */
export async function cancelMatchTimer(
  ctx: MutationCtx,
  timerId?: Id<"_scheduled_functions">,
): Promise<void> {
  if (!timerId) return;
  const existing = await ctx.db.system.get(timerId);
  if (existing?.state.kind === "pending") {
    await ctx.scheduler.cancel(timerId);
  }
}

export async function cancelInFlightMatchJobs(
  ctx: MutationCtx,
  matchId: Id<"matches">,
  excludeJobId?: Id<"executionJobs">,
): Promise<void> {
  for (const status of ["queued", "running"] as const) {
    const jobs = await ctx.db
      .query("executionJobs")
      .withIndex("by_match_status", (q) => q.eq("matchId", matchId).eq("status", status))
      .collect();
    for (const job of jobs) {
      if (excludeJobId && job._id === excludeJobId) continue;
      await cancelJobTx(ctx, job, "The duel ended before this was judged.");
    }
  }
}

export async function hasPendingPreBuzzerOfficialJobs(
  ctx: MutationCtx,
  matchId: Id<"matches">,
  endsAt: number,
  excludeJobId?: Id<"executionJobs">,
): Promise<boolean> {
  for (const status of ["queued", "running"] as const) {
    const jobs = await ctx.db
      .query("executionJobs")
      .withIndex("by_match_status", (q) => q.eq("matchId", matchId).eq("status", status))
      .collect();
    for (const job of jobs) {
      if (excludeJobId && job._id === excludeJobId) continue;
      if (job.kind === "judge_official" && job.createdAt <= endsAt) {
        return true;
      }
    }
  }
  return false;
}

export async function finalizeMatchTx(
  ctx: MutationCtx,
  args: {
    readonly match: Doc<"matches">;
    readonly participants: readonly Doc<"matchParticipants">[];
    readonly winnerId?: Id<"users">;
    readonly finishReason: MatchFinishReason;
    readonly now: number;
    readonly excludeJobId?: Id<"executionJobs">;
  },
): Promise<void> {
  if (args.match.status === "finished" || args.match.status === "aborted") {
    return;
  }

  await cancelMatchTimer(ctx, args.match.scheduledTimerId);
  await ctx.db.patch(args.match._id, {
    status: "finished",
    finishedAt: args.now,
    winnerId: args.winnerId,
    finishReason: args.finishReason,
    scheduledTimerId: undefined,
  });

  if (args.match.visibility === "ranked" && args.participants.length === 2) {
    const [pA, pB] = args.participants;
    const [uA, uB] = await Promise.all([ctx.db.get(pA.userId), ctx.db.get(pB.userId)]);
    if (uA && uB) {
      const outcomeA: 1 | 0.5 | 0 =
        args.winnerId === undefined ? 0.5 : args.winnerId === pA.userId ? 1 : 0;
      const elo = computeEloUpdate({
        ratingA: uA.rating ?? LIMITS.defaultEloRating,
        gamesA: uA.ratingGames ?? 0,
        ratingB: uB.rating ?? LIMITS.defaultEloRating,
        gamesB: uB.ratingGames ?? 0,
        outcomeA,
      });

      await ctx.db.patch(uA._id, {
        rating: elo.nextA,
        ratingGames: (uA.ratingGames ?? 0) + 1,
        wins: (uA.wins ?? 0) + (outcomeA === 1 ? 1 : 0),
        losses: (uA.losses ?? 0) + (outcomeA === 0 ? 1 : 0),
        draws: (uA.draws ?? 0) + (outcomeA === 0.5 ? 1 : 0),
      });
      await ctx.db.patch(uB._id, {
        rating: elo.nextB,
        ratingGames: (uB.ratingGames ?? 0) + 1,
        wins: (uB.wins ?? 0) + (outcomeA === 0 ? 1 : 0),
        losses: (uB.losses ?? 0) + (outcomeA === 1 ? 1 : 0),
        draws: (uB.draws ?? 0) + (outcomeA === 0.5 ? 1 : 0),
      });
      await ctx.db.patch(pA._id, { ratingAfter: elo.nextA });
      await ctx.db.patch(pB._id, { ratingAfter: elo.nextB });
    }
  }

  await ctx.db.insert("matchEvents", {
    matchId: args.match._id,
    actorId: args.winnerId,
    event: {
      kind: "match_finished",
      winnerId: args.winnerId,
      reason: args.finishReason,
    },
    createdAt: args.now,
  });

  await cancelInFlightMatchJobs(ctx, args.match._id, args.excludeJobId);
}

export async function updateMatchLiveProgressTx(
  ctx: MutationCtx,
  args: {
    readonly job: Doc<"executionJobs">;
    readonly event: StepEvent;
    readonly now: number;
  },
): Promise<void> {
  if (!args.job.matchId || args.job.kind !== "judge_official") return;

  const participant = await ctx.db
    .query("matchParticipants")
    .withIndex("by_match_user", (q) =>
      q.eq("matchId", args.job.matchId!).eq("userId", args.job.ownerId),
    )
    .unique();
  if (!participant) return;

  const prev = participant.liveProgress;
  if (prev && prev.jobId !== args.job._id) return;

  if (args.event.kind === "built") {
    await ctx.db.patch(participant._id, {
      liveProgress: {
        problemId: args.job.problemId,
        lang: args.job.lang,
        jobId: args.job._id,
        phase: args.event.ok ? "running" : "done",
        passed: prev?.passed ?? 0,
        total: prev?.total ?? 0,
        verdict: args.event.ok ? undefined : "CompileError",
        updatedAt: args.now,
      },
    });
  } else if (args.event.kind === "tested") {
    const passed = (prev?.passed ?? 0) + (args.event.result.verdict === "Accepted" ? 1 : 0);
    await ctx.db.patch(participant._id, {
      liveProgress: {
        problemId: args.job.problemId,
        lang: args.job.lang,
        jobId: args.job._id,
        phase: "running",
        passed,
        total: Math.max(prev?.total ?? 0, args.event.result.index + 1),
        updatedAt: args.now,
      },
    });
  } else if (args.event.kind === "trouble") {
    await ctx.db.patch(participant._id, {
      liveProgress: {
        problemId: args.job.problemId,
        lang: args.job.lang,
        jobId: args.job._id,
        phase: "done",
        passed: prev?.passed ?? 0,
        total: prev?.total ?? 0,
        verdict: "JudgeError",
        updatedAt: args.now,
      },
    });
    const match = await ctx.db.get(args.job.matchId);
    if (match && match.status === "settling" && match.endsAt !== undefined) {
      const morePending = await hasPendingPreBuzzerOfficialJobs(
        ctx,
        match._id,
        match.endsAt,
        args.job._id,
      );
      if (!morePending) {
        const participants = await ctx.db
          .query("matchParticipants")
          .withIndex("by_match", (q) => q.eq("matchId", match._id))
          .collect();
        const { winnerId } = resolveTimeoutOutcome({
          problems: match.problems,
          participants,
        });
        await finalizeMatchTx(ctx, {
          match,
          participants,
          winnerId,
          finishReason: "timeout",
          now: args.now,
          excludeJobId: args.job._id,
        });
      }
    }
  }
}

/** Takes a run that its player called off out of what the rival sees, who otherwise would see it run until the next one. */
export async function withdrawMatchRunTx(ctx: MutationCtx, job: Doc<"executionJobs">): Promise<void> {
  if (!job.matchId || job.kind !== "judge_official") return;

  const participant = await ctx.db
    .query("matchParticipants")
    .withIndex("by_match_user", (q) => q.eq("matchId", job.matchId!).eq("userId", job.ownerId))
    .unique();
  if (participant?.liveProgress?.jobId === job._id) {
    await ctx.db.patch(participant._id, { liveProgress: undefined });
  }
}

export async function settleMatchSubmissionTx(
  ctx: MutationCtx,
  args: {
    readonly job: Doc<"executionJobs">;
    readonly verdict: Verdict;
    readonly passed: number;
    readonly total: number;
    readonly maxCpuMs: number;
    readonly submissionId: Id<"submissions">;
    readonly now: number;
  },
): Promise<void> {
  if (!args.job.matchId || args.job.kind !== "judge_official") return;

  const match = await ctx.db.get(args.job.matchId);
  if (!match) return;

  const participants = await ctx.db
    .query("matchParticipants")
    .withIndex("by_match", (q) => q.eq("matchId", match._id))
    .collect();
  const solver = participants.find((p) => p.userId === args.job.ownerId);
  if (!solver) return;

  await ctx.db.patch(solver._id, {
    attempts: solver.attempts + 1,
    liveProgress: {
      problemId: args.job.problemId,
      lang: args.job.lang,
      jobId: args.job._id,
      phase: "done",
      passed: args.passed,
      total: args.total,
      verdict: args.verdict,
      updatedAt: args.now,
    },
  });

  if (match.status !== "active" && match.status !== "settling") {
    return;
  }
  if (match.endsAt !== undefined && args.job.createdAt > match.endsAt) {
    return;
  }

  let currentProblems = match.problems;
  let updatedParticipants = participants;

  if (args.verdict === "Accepted") {
    const claim = applyAcceptedClaim({
      format: match.format,
      problems: match.problems,
      targetScore: match.targetScore,
      participants,
      solverId: solver.userId,
      problemId: args.job.problemId,
      submissionId: args.submissionId,
      cpuMs: args.maxCpuMs,
      now: args.now,
    });

    if (claim.claimed) {
      currentProblems = claim.nextProblems;
      await ctx.db.patch(match._id, { problems: currentProblems });
      await ctx.db.patch(solver._id, {
        score: claim.nextSolverScore,
        solvedCount: claim.nextSolverSolvedCount,
      });
      updatedParticipants = participants.map((p) =>
        p._id === solver._id
          ? { ...p, score: claim.nextSolverScore, solvedCount: claim.nextSolverSolvedCount }
          : p,
      );
      await ctx.db.insert("matchEvents", {
        matchId: match._id,
        actorId: solver.userId,
        event: {
          kind: "problem_claimed",
          userId: solver.userId,
          problemId: args.job.problemId,
          points: claim.pointsAwarded,
          cpuMs: args.maxCpuMs,
        },
        createdAt: args.now,
      });

      if (claim.finished && claim.finishReason) {
        const refreshed = { ...match, problems: currentProblems };
        await finalizeMatchTx(ctx, {
          match: refreshed,
          participants: updatedParticipants,
          winnerId: claim.winnerId,
          finishReason: claim.finishReason,
          now: args.now,
          excludeJobId: args.job._id,
        });
        return;
      }
    }
  }

  if (match.status === "settling" && match.endsAt !== undefined) {
    const morePending = await hasPendingPreBuzzerOfficialJobs(
      ctx,
      match._id,
      match.endsAt,
      args.job._id,
    );
    if (!morePending) {
      const { winnerId } = resolveTimeoutOutcome({
        problems: currentProblems,
        participants: updatedParticipants,
      });
      await finalizeMatchTx(ctx, {
        match: { ...match, problems: currentProblems },
        participants: updatedParticipants,
        winnerId,
        finishReason: "timeout",
        now: args.now,
        excludeJobId: args.job._id,
      });
    }
  }
}
