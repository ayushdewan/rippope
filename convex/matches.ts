import { ConvexError, v } from "convex/values";
import { paginationOptsValidator } from "convex/server";
import { getAuthUserId } from "@convex-dev/auth/server";
import { internal } from "./_generated/api";
import type { Doc, Id } from "./_generated/dataModel";
import {
  internalMutation,
  mutation,
  query,
  type MutationCtx,
  type QueryCtx,
} from "./_generated/server";
import { presence } from "./presence";
import {
  awaySince,
  clampMatchDurationMs,
  generateJoinCode,
  normalizeAllowedLangs,
  normalizeProblemCount,
  pickOpponent,
  pointsForFormat,
  resolveTimeoutOutcome,
  selectMatchProblems,
  targetScoreForPoints,
  type QueueTicketView,
} from "./lib/matchEngine";
import {
  cancelMatchTimer,
  finalizeMatchTx,
  hasPendingPreBuzzerOfficialJobs,
} from "./lib/matchSettlement";
import { displayNameOf } from "./lib/names";
import {
  getProblemMeta,
  LIMITS,
  listDuelProblems,
  listMatchProblems,
  MATCHMAKING,
  parseJoinCode,
  vLangId,
  vMatchFormat,
} from "./lib/protocol";

const LIVE_MATCH_STATUSES = new Set(["waiting", "countdown", "active", "settling"]);

async function findLiveMatchForUser(
  ctx: MutationCtx,
  userId: Id<"users">,
): Promise<Doc<"matches"> | null> {
  const recent = await ctx.db
    .query("matchParticipants")
    .withIndex("by_user_joined", (q) => q.eq("userId", userId))
    .order("desc")
    .take(10);
  for (const part of recent) {
    const match = await ctx.db.get(part.matchId);
    if (match && LIVE_MATCH_STATUSES.has(match.status)) {
      return match;
    }
  }
  return null;
}

function presenceRoomOf(matchId: Id<"matches">): string {
  return `match:${matchId}`;
}

async function playerAwaySince(ctx: QueryCtx, match: Doc<"matches">, userId: Id<"users">): Promise<number | null> {
  const seen = await presence.listRoom(ctx, presenceRoomOf(match._id));
  return awaySince(
    seen.find((p) => p.userId === userId),
    match.createdAt,
  );
}

async function allocateUniqueJoinCode(ctx: MutationCtx): Promise<string> {
  for (let attempt = 0; attempt < 12; attempt++) {
    const code = generateJoinCode();
    const existing = await ctx.db
      .query("matches")
      .withIndex("by_join_code", (q) => q.eq("joinCode", code))
      .first();
    if (!existing || existing.status === "finished" || existing.status === "aborted") {
      return code;
    }
  }
  throw new ConvexError("Could not allocate a unique room code. Try again.");
}

async function cancelActiveQueueTickets(ctx: MutationCtx, userId: Id<"users">): Promise<void> {
  const open = await ctx.db
    .query("matchQueue")
    .withIndex("by_user_status", (q) => q.eq("userId", userId).eq("status", "searching"))
    .collect();
  for (const t of open) {
    await ctx.db.patch(t._id, { status: "cancelled" });
  }
}

export const createPrivateRoom = mutation({
  args: {
    format: vMatchFormat,
    allowedLangs: v.optional(v.array(vLangId)),
    durationMs: v.optional(v.number()),
    problemCount: v.optional(v.number()),
    chapterFilter: v.optional(v.number()),
    allowCustomRuns: v.optional(v.boolean()),
    allowDebugger: v.optional(v.boolean()),
  },
  handler: async (ctx, args) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const user = await ctx.db.get(userId);
    if (!user || user.isAnonymous) {
      throw new ConvexError("Sign in with an account to host a head-to-head match.");
    }

    const existing = await findLiveMatchForUser(ctx, userId);
    if (existing) {
      throw new ConvexError("Finish or leave your current match before creating a new room.");
    }

    await cancelActiveQueueTickets(ctx, userId);

    const allowedLangs = normalizeAllowedLangs(args.allowedLangs);
    const problemCount = normalizeProblemCount(args.format, args.problemCount);
    const points = pointsForFormat(args.format, problemCount);
    const targetScore = targetScoreForPoints(args.format, points);
    const durationMs = clampMatchDurationMs(args.format, args.durationMs);
    const joinCode = await allocateUniqueJoinCode(ctx);
    const now = Date.now();

    const matchId = await ctx.db.insert("matches", {
      format: args.format,
      visibility: "private",
      status: "waiting",
      joinCode,
      hostUserId: userId,
      allowedLangs,
      allowCustomRuns: args.allowCustomRuns ?? true,
      allowDebugger: args.allowDebugger ?? false,
      durationMs,
      countdownMs: LIMITS.matchCountdownMs,
      targetScore,
      chapterFilter: args.chapterFilter,
      problemCount,
      problems: [],
      createdAt: now,
    });

    await ctx.db.insert("matchParticipants", {
      matchId,
      userId,
      seat: 0,
      ready: false,
      score: 0,
      solvedCount: 0,
      attempts: 0,
      ratingBefore: user.rating ?? LIMITS.defaultEloRating,
      joinedAt: now,
    });

    await ctx.db.insert("matchEvents", {
      matchId,
      actorId: userId,
      event: { kind: "match_created", format: args.format, visibility: "private" },
      createdAt: now,
    });

    return { matchId, joinCode };
  },
});

export const joinByCode = mutation({
  args: { joinCode: v.string() },
  handler: async (ctx, args) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const user = await ctx.db.get(userId);
    if (!user || user.isAnonymous) {
      throw new ConvexError("Sign in with an account to join a head-to-head match.");
    }

    const parsed = parseJoinCode(args.joinCode);
    if (!parsed.ok) throw new ConvexError(parsed.reason);

    const candidates = await ctx.db
      .query("matches")
      .withIndex("by_join_code", (q) => q.eq("joinCode", parsed.value))
      .collect();
    const match = candidates.find((m) => m.status === "waiting" || m.status === "countdown");
    if (!match) {
      throw new ConvexError("No open room was found with that code.");
    }

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", match._id))
      .collect();
    if (participants.some((p) => p.userId === userId)) {
      return { matchId: match._id };
    }

    if (match.status !== "waiting" || participants.length >= 2) {
      throw new ConvexError("That room is already full.");
    }

    const liveOther = await findLiveMatchForUser(ctx, userId);
    if (liveOther && liveOther._id !== match._id) {
      throw new ConvexError("Finish or leave your current match before joining another room.");
    }

    await cancelActiveQueueTickets(ctx, userId);

    const now = Date.now();
    await ctx.db.insert("matchParticipants", {
      matchId: match._id,
      userId,
      seat: 1,
      ready: false,
      score: 0,
      solvedCount: 0,
      attempts: 0,
      ratingBefore: user.rating ?? LIMITS.defaultEloRating,
      joinedAt: now,
    });

    await ctx.db.insert("matchEvents", {
      matchId: match._id,
      actorId: userId,
      event: { kind: "player_joined", userId },
      createdAt: now,
    });

    return { matchId: match._id };
  },
});

export const setReady = mutation({
  args: { matchId: v.id("matches"), ready: v.boolean() },
  handler: async (ctx, { matchId, ready }) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const match = await ctx.db.get(matchId);
    if (!match) throw new ConvexError("MATCH_NOT_FOUND");
    if (match.status !== "waiting" && match.status !== "countdown") {
      throw new ConvexError("Match has already started.");
    }

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
      .collect();
    const me = participants.find((p) => p.userId === userId);
    if (!me) throw new ConvexError("NOT_IN_MATCH");

    if (me.ready !== ready) {
      await ctx.db.patch(me._id, { ready });
    }

    const allReady =
      participants.length === 2 &&
      participants.every((p) => (p._id === me._id ? ready : p.ready));

    if (allReady && match.status === "waiting") {
      const now = Date.now();
      const timerId = await ctx.scheduler.runAfter(
        match.countdownMs,
        internal.matches.beginActiveMatch,
        { matchId },
      );
      await ctx.db.patch(matchId, {
        status: "countdown",
        countdownStartedAt: now,
        scheduledTimerId: timerId,
      });
      await ctx.db.insert("matchEvents", {
        matchId,
        actorId: userId,
        event: { kind: "countdown_started", startsAt: now + match.countdownMs },
        createdAt: now,
      });
    } else if (!ready && match.status === "countdown" && match.visibility === "private") {
      await cancelMatchTimer(ctx, match.scheduledTimerId);
      await ctx.db.patch(matchId, {
        status: "waiting",
        countdownStartedAt: undefined,
        scheduledTimerId: undefined,
      });
    }
  },
});

export const setActiveProblem = mutation({
  args: { matchId: v.id("matches"), problemId: v.string() },
  handler: async (ctx, { matchId, problemId }) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const match = await ctx.db.get(matchId);
    if (!match || match.status !== "active") return;
    if (!match.problems.some((p) => p.problemId === problemId)) return;

    const participant = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match_user", (q) => q.eq("matchId", matchId).eq("userId", userId))
      .unique();
    if (!participant) return;

    if (participant.activeProblemId !== problemId) {
      await ctx.db.patch(participant._id, { activeProblemId: problemId });
    }
  },
});

export const leaveWaitingRoom = mutation({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const match = await ctx.db.get(matchId);
    if (!match) return;
    if (match.status !== "waiting" && match.status !== "countdown") {
      throw new ConvexError("Use forfeitMatch once a match is active.");
    }

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
      .collect();
    const me = participants.find((p) => p.userId === userId);
    if (!me) return;

    const now = Date.now();
    if (match.hostUserId === userId || match.visibility === "ranked" || participants.length <= 1) {
      await cancelMatchTimer(ctx, match.scheduledTimerId);
      await ctx.db.patch(matchId, {
        status: "aborted",
        finishedAt: now,
        finishReason: "aborted",
        scheduledTimerId: undefined,
      });
      await ctx.db.insert("matchEvents", {
        matchId,
        actorId: userId,
        event: { kind: "match_aborted", reason: "A player left before the match started." },
        createdAt: now,
      });
    } else {
      await cancelMatchTimer(ctx, match.scheduledTimerId);
      await ctx.db.delete(me._id);
      if (match.status === "countdown") {
        await ctx.db.patch(matchId, {
          status: "waiting",
          countdownStartedAt: undefined,
          scheduledTimerId: undefined,
        });
      }
    }
  },
});

export const forfeitMatch = mutation({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const match = await ctx.db.get(matchId);
    if (!match) throw new ConvexError("MATCH_NOT_FOUND");
    if (match.status === "finished" || match.status === "aborted") return;
    if (match.status === "waiting") {
      throw new ConvexError("Use leaveWaitingRoom before a match starts.");
    }

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
      .collect();
    const me = participants.find((p) => p.userId === userId);
    if (!me) throw new ConvexError("NOT_IN_MATCH");

    const opponent = participants.find((p) => p.userId !== userId);
    const now = Date.now();
    await ctx.db.patch(me._id, { forfeitedAt: now });
    await ctx.db.insert("matchEvents", {
      matchId,
      actorId: userId,
      event: { kind: "player_forfeited", userId },
      createdAt: now,
    });

    await finalizeMatchTx(ctx, {
      match,
      participants,
      winnerId: opponent?.userId,
      finishReason: "forfeit",
      now,
    });
  },
});

/** Whether the other player of an active match has left, and when that loses them the match. */
export const watchRival = query({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }) => {
    const userId = await getAuthUserId(ctx);
    const match = userId && (await ctx.db.get(matchId));
    if (!match || match.status !== "active") return null;
    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
      .collect();
    const rival = participants.find((p) => p.userId !== userId);
    if (!rival || !participants.some((p) => p.userId === userId)) return null;
    const since = await playerAwaySince(ctx, match, rival.userId);
    return since === null ? null : { awaySince: since, losesAt: since + LIMITS.matchAwayMs };
  },
});

/**
 * Ends a match that the other player has left for `LIMITS.matchAwayMs`. The page of whoever stayed asks for it when the time
 * is up, so nothing happens while both are gone. `askAgainInMs` is null once there is nothing to wait for.
 */
export const claimAbandoned = mutation({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }): Promise<{ askAgainInMs: number | null }> => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const match = await ctx.db.get(matchId);
    if (!match) throw new ConvexError("MATCH_NOT_FOUND");
    if (match.status !== "active") return { askAgainInMs: null };

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
      .collect();
    const rival = participants.find((p) => p.userId !== userId);
    if (!rival || !participants.some((p) => p.userId === userId)) throw new ConvexError("NOT_IN_MATCH");

    const now = Date.now();
    const since = await playerAwaySince(ctx, match, rival.userId);
    if (since === null) return { askAgainInMs: null };
    const left = since + LIMITS.matchAwayMs - now;
    if (left > 0) return { askAgainInMs: left };
    // What was handed in before leaving can still win.
    if (await hasPendingPreBuzzerOfficialJobs(ctx, matchId, now)) return { askAgainInMs: 2_000 };

    await ctx.db.patch(rival._id, { forfeitedAt: now });
    await ctx.db.insert("matchEvents", {
      matchId,
      actorId: rival.userId,
      event: { kind: "player_forfeited", userId: rival.userId },
      createdAt: now,
    });
    await finalizeMatchTx(ctx, { match, participants, winnerId: userId, finishReason: "abandoned", now });
    return { askAgainInMs: null };
  },
});

/**
 * Looks for an opponent, and waits in the queue if there is none. Whoever waits has to ask again after
 * `askAgainInMs`: that keeps the ticket alive, so nobody is paired with a player who left, and it looks through
 * the queue once more, which matchmaking that gets less picky over time relies on.
 */
export const enqueueRanked = mutation({
  args: {
    format: vMatchFormat,
    allowedLangs: v.optional(v.array(vLangId)),
  },
  handler: async (ctx, args) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const user = await ctx.db.get(userId);
    if (!user || user.isAnonymous) {
      throw new ConvexError("Sign in with an account to queue for ranked matches.");
    }

    const liveMatch = await findLiveMatchForUser(ctx, userId);
    if (liveMatch) {
      return { status: "matched" as const, matchId: liveMatch._id };
    }

    const now = Date.now();
    const allowedLangs = normalizeAllowedLangs(args.allowedLangs);
    const rating = user.rating ?? LIMITS.defaultEloRating;
    const ticket = {
      format: args.format,
      rating,
      allowedLangs,
      expiresAt: now + LIMITS.matchQueueTtlMs,
    };

    const open = await ctx.db
      .query("matchQueue")
      .withIndex("by_user_status", (q) => q.eq("userId", userId).eq("status", "searching"))
      .collect();
    let mine: Doc<"matchQueue"> | null = null;
    for (const t of open) {
      if (!mine && t.format === args.format && t.expiresAt > now) {
        mine = t;
      } else {
        await ctx.db.patch(t._id, { status: t.expiresAt > now ? "cancelled" : "expired" });
      }
    }
    const enqueuedAt = mine?.enqueuedAt ?? now;

    const searching = await ctx.db
      .query("matchQueue")
      .withIndex("by_format_status_rating", (q) =>
        q.eq("format", args.format).eq("status", "searching"),
      )
      .take(50);

    const candidates: QueueTicketView<Id<"matchQueue">, Id<"users">>[] = [];
    for (const row of searching) {
      if (row.userId === userId) continue;
      if (row.expiresAt <= now) {
        await ctx.db.patch(row._id, { status: "expired" });
        continue;
      }
      candidates.push({
        id: row._id,
        userId: row.userId,
        rating: row.rating,
        allowedLangs: row.allowedLangs,
        enqueuedAt: row.enqueuedAt,
      });
    }

    const paired = pickOpponent(MATCHMAKING, {
      me: { id: "self" as Id<"matchQueue">, userId, rating, allowedLangs, enqueuedAt },
      candidates,
      now,
    });

    if (!paired) {
      if (mine) {
        await ctx.db.patch(mine._id, ticket);
        return { status: "searching" as const, ticketId: mine._id, askAgainInMs: LIMITS.matchQueueBeatMs };
      }
      const ticketId = await ctx.db.insert("matchQueue", {
        ...ticket,
        userId,
        status: "searching",
        enqueuedAt,
      });
      return { status: "searching" as const, ticketId, askAgainInMs: LIMITS.matchQueueBeatMs };
    }

    const problemCount = normalizeProblemCount(args.format);
    const countdownMs = LIMITS.matchCountdownMs;
    const matchId = await ctx.db.insert("matches", {
      format: args.format,
      visibility: "ranked",
      status: "countdown",
      hostUserId: paired.opponent.userId,
      allowedLangs: paired.sharedLangs,
      allowCustomRuns: true,
      allowDebugger: false,
      durationMs: clampMatchDurationMs(args.format),
      countdownMs,
      targetScore: targetScoreForPoints(args.format, pointsForFormat(args.format, problemCount)),
      problemCount,
      problems: [],
      createdAt: now,
      countdownStartedAt: now,
    });
    const timerId = await ctx.scheduler.runAfter(
      countdownMs,
      internal.matches.beginActiveMatch,
      { matchId },
    );
    await ctx.db.patch(matchId, { scheduledTimerId: timerId });

    // Whoever waited longer sits on the blue side.
    const oppUser = await ctx.db.get(paired.opponent.userId);
    const seats = [
      { userId: paired.opponent.userId, seat: 0 as const, ratingBefore: oppUser?.rating ?? paired.opponent.rating },
      { userId, seat: 1 as const, ratingBefore: rating },
    ];
    for (const s of seats) {
      await ctx.db.insert("matchParticipants", {
        ...s,
        matchId,
        ready: true,
        score: 0,
        solvedCount: 0,
        attempts: 0,
        joinedAt: now,
      });
    }

    await ctx.db.patch(paired.opponent.id, { status: "matched", matchId });
    if (mine) {
      await ctx.db.patch(mine._id, { ...ticket, status: "matched", matchId });
    } else {
      await ctx.db.insert("matchQueue", { ...ticket, userId, status: "matched", matchId, enqueuedAt });
    }

    await ctx.db.insert("matchEvents", {
      matchId,
      event: { kind: "match_created", format: args.format, visibility: "ranked" },
      createdAt: now,
    });
    await ctx.db.insert("matchEvents", {
      matchId,
      event: { kind: "countdown_started", startsAt: now + countdownMs },
      createdAt: now,
    });

    return { status: "matched" as const, matchId };
  },
});

export const cancelRankedQueue = mutation({
  args: {},
  handler: async (ctx) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");
    await cancelActiveQueueTickets(ctx, userId);
  },
});

export const watchMatch = query({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) return null;

    const match = await ctx.db.get(matchId);
    if (!match) return null;

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
      .collect();
    if (!participants.some((p) => p.userId === userId)) {
      return null;
    }

    const participantViews = await Promise.all(
      participants
        .sort((a, b) => a.seat - b.seat)
        .map(async (p) => {
          const u = await ctx.db.get(p.userId);
          return {
            userId: p.userId,
            seat: p.seat,
            displayName: await displayNameOf(ctx, u),
            avatarUrl: u?.avatarUrl ?? null,
            ready: p.ready,
            score: p.score,
            solvedCount: p.solvedCount,
            attempts: p.attempts,
            activeProblemId: p.activeProblemId ?? null,
            liveProgress: p.liveProgress ?? null,
            forfeitedAt: p.forfeitedAt ?? null,
            ratingBefore: p.ratingBefore,
            ratingAfter: p.ratingAfter ?? null,
          };
        }),
    );

    const revealProblems =
      match.status === "active" || match.status === "settling" || match.status === "finished";

    const problems = revealProblems
      ? match.problems.map((p) => ({
          problemId: p.problemId,
          title: getProblemMeta(p.problemId)?.title ?? p.problemId,
          rating: getProblemMeta(p.problemId)?.rating ?? 0,
          points: p.points,
          claimedBy: p.claimedBy ?? null,
          claimedAt: p.claimedAt ?? null,
          claimedCpuMs: p.claimedCpuMs ?? null,
        }))
      : [];

    const events = await ctx.db
      .query("matchEvents")
      .withIndex("by_match_created", (q) => q.eq("matchId", matchId))
      .order("asc")
      .take(100);

    const postMatchSubmissions =
      match.status === "finished"
        ? (
            await ctx.db
              .query("submissions")
              .withIndex("by_match_created", (q) => q.eq("matchId", matchId))
              .order("asc")
              .take(50)
          ).map((s) => ({
            submissionId: s._id,
            userId: s.userId,
            problemId: s.problemId,
            lang: s.lang,
            verdict: s.verdict,
            passed: s.passed,
            total: s.total,
            maxCpuMs: s.maxCpuMs,
            source: s.source ?? null,
            createdAt: s.createdAt,
          }))
        : [];

    return {
      matchId: match._id,
      format: match.format,
      visibility: match.visibility,
      status: match.status,
      joinCode: match.visibility === "private" ? (match.joinCode ?? null) : null,
      hostUserId: match.hostUserId,
      allowedLangs: match.allowedLangs,
      allowCustomRuns: match.allowCustomRuns,
      allowDebugger: match.allowDebugger,
      durationMs: match.durationMs,
      countdownMs: match.countdownMs,
      targetScore: match.targetScore,
      problemCount: match.problemCount,
      problems,
      participants: participantViews,
      countdownStartedAt: match.countdownStartedAt ?? null,
      startedAt: match.startedAt ?? null,
      endsAt: match.endsAt ?? null,
      finishedAt: match.finishedAt ?? null,
      winnerId: match.winnerId ?? null,
      finishReason: match.finishReason ?? null,
      presenceRoomId: presenceRoomOf(match._id),
      presenceBeatMs: LIMITS.matchPresenceBeatMs,
      events: events.map((e) => ({
        id: e._id,
        actorId: e.actorId ?? null,
        event: e.event,
        createdAt: e.createdAt,
      })),
      postMatchSubmissions,
    };
  },
});

export const watchActiveMatch = query({
  args: {},
  handler: async (ctx) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) return null;

    const recent = await ctx.db
      .query("matchParticipants")
      .withIndex("by_user_joined", (q) => q.eq("userId", userId))
      .order("desc")
      .take(10);
    for (const part of recent) {
      const match = await ctx.db.get(part.matchId);
      if (match && LIVE_MATCH_STATUSES.has(match.status)) {
        return {
          kind: "match" as const,
          matchId: match._id,
          status: match.status,
          format: match.format,
        };
      }
    }

    const ticket = await ctx.db
      .query("matchQueue")
      .withIndex("by_user_status", (q) => q.eq("userId", userId).eq("status", "searching"))
      .first();
    if (ticket) {
      return {
        kind: "queue" as const,
        ticketId: ticket._id,
        format: ticket.format,
        enqueuedAt: ticket.enqueuedAt,
        expiresAt: ticket.expiresAt,
      };
    }

    return null;
  },
});

export const listMatchHistory = query({
  args: { paginationOpts: paginationOptsValidator },
  handler: async (ctx, { paginationOpts }) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    const page = await ctx.db
      .query("matchParticipants")
      .withIndex("by_user_joined", (q) => q.eq("userId", userId))
      .order("desc")
      .paginate(paginationOpts);

    const rows = await Promise.all(
      page.page.map(async (part) => {
        const match = await ctx.db.get(part.matchId);
        if (!match) return null;
        return {
          matchId: match._id,
          format: match.format,
          visibility: match.visibility,
          status: match.status,
          score: part.score,
          solvedCount: part.solvedCount,
          attempts: part.attempts,
          won: match.winnerId === userId,
          draw: match.status === "finished" && match.winnerId === undefined,
          finishReason: match.finishReason ?? null,
          ratingBefore: part.ratingBefore,
          ratingAfter: part.ratingAfter ?? null,
          startedAt: match.startedAt ?? null,
          finishedAt: match.finishedAt ?? null,
        };
      }),
    );

    return {
      entries: rows.filter((r): r is NonNullable<typeof r> => r !== null),
      continueCursor: page.continueCursor,
      isDone: page.isDone,
    };
  },
});

export const beginActiveMatch = internalMutation({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }) => {
    const match = await ctx.db.get(matchId);
    if (!match || match.status !== "countdown") return;

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
      .collect();
    if (participants.length < 2) {
      await ctx.db.patch(matchId, {
        status: "aborted",
        finishedAt: Date.now(),
        finishReason: "aborted",
        scheduledTimerId: undefined,
      });
      return;
    }

    const [pA, pB] = participants;
    const [solvesA, solvesB] = await Promise.all([
      ctx.db
        .query("verifiedSolves")
        .withIndex("by_user", (q) => q.eq("userId", pA.userId))
        .collect(),
      ctx.db
        .query("verifiedSolves")
        .withIndex("by_user", (q) => q.eq("userId", pB.userId))
        .collect(),
    ]);

    const solvedByA = new Set(solvesA.map((s) => s.problemId));
    const solvedByB = new Set(solvesB.map((s) => s.problemId));
    // A host who chose a chapter gets all of it that fits in a duel, however hard.
    const pool = match.chapterFilter === undefined ? listMatchProblems() : listDuelProblems();
    const trialCandidates = pool.map(({ problemId, meta }) => ({
      problemId,
      chapter: meta.chapter,
    }));

    const seedBuf = new Uint32Array(1);
    crypto.getRandomValues(seedBuf);
    const chosenIds = selectMatchProblems({
      candidates: trialCandidates,
      solvedByA,
      solvedByB,
      count: match.problemCount,
      chapterFilter: match.chapterFilter,
      seed: seedBuf[0],
    });
    const points = pointsForFormat(match.format, chosenIds.length);
    const targetScore = targetScoreForPoints(match.format, points);
    const problems = chosenIds.map((problemId, i) => ({
      problemId,
      points: points[i],
    }));

    const now = Date.now();
    const endsAt = now + match.durationMs;
    const timerId = await ctx.scheduler.runAfter(
      match.durationMs,
      internal.matches.expireMatch,
      { matchId },
    );

    await ctx.db.patch(matchId, {
      status: "active",
      problems,
      targetScore,
      startedAt: now,
      endsAt,
      scheduledTimerId: timerId,
    });

    for (const p of participants) {
      await ctx.db.patch(p._id, { activeProblemId: chosenIds[0] });
    }

    await ctx.db.insert("matchEvents", {
      matchId,
      event: { kind: "match_started", problemCount: problems.length, endsAt },
      createdAt: now,
    });
  },
});

export const expireMatch = internalMutation({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }) => {
    const match = await ctx.db.get(matchId);
    if (!match || match.status !== "active") return;

    const now = Date.now();
    const endsAt = match.endsAt ?? now;
    const hasPending = await hasPendingPreBuzzerOfficialJobs(ctx, matchId, endsAt);
    if (hasPending) {
      const graceTimer = await ctx.scheduler.runAfter(
        LIMITS.matchSettlingGraceMs,
        internal.matches.forceSettleMatch,
        { matchId },
      );
      await ctx.db.patch(matchId, {
        status: "settling",
        scheduledTimerId: graceTimer,
      });
      return;
    }

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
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
      now,
    });
  },
});

export const forceSettleMatch = internalMutation({
  args: { matchId: v.id("matches") },
  handler: async (ctx, { matchId }) => {
    const match = await ctx.db.get(matchId);
    if (!match || match.status !== "settling") return;

    const participants = await ctx.db
      .query("matchParticipants")
      .withIndex("by_match", (q) => q.eq("matchId", matchId))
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
      now: Date.now(),
    });
  },
});

export const pruneStaleMultiplayer = internalMutation({
  args: {},
  handler: async (ctx) => {
    const now = Date.now();

    const expiredQueue = await ctx.db
      .query("matchQueue")
      .withIndex("by_expires_at", (q) => q.lt("expiresAt", now))
      .take(100);
    for (const row of expiredQueue) {
      if (row.status === "searching") {
        await ctx.db.patch(row._id, { status: "expired" });
      } else if (now - row.expiresAt > LIMITS.jobRowTtlMs) {
        await ctx.db.delete(row._id);
      }
    }

    const waitingRooms = await ctx.db
      .query("matches")
      .withIndex("by_status", (q) => q.eq("status", "waiting"))
      .take(50);
    for (const m of waitingRooms) {
      if (now - m.createdAt > LIMITS.matchWaitingTtlMs) {
        await cancelMatchTimer(ctx, m.scheduledTimerId);
        await ctx.db.patch(m._id, {
          status: "aborted",
          finishedAt: now,
          finishReason: "aborted",
          scheduledTimerId: undefined,
        });
      }
    }
  },
});
