import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";
import {
  vClientOrigin,
  vCustomCase,
  vInlineOrBlob,
  vJobKind,
  vJobStatus,
  vLangId,
  vMatchEvent,
  vMatchFinishReason,
  vMatchFormat,
  vMatchLiveProgress,
  vMatchProblem,
  vMatchStatus,
  vMatchVisibility,
  vQueueStatus,
  vStepEvent,
  vVerdict,
} from "./lib/protocol";

export default defineSchema({
  users: defineTable({
    isAnonymous: v.boolean(),
    username: v.optional(v.string()),
    displayName: v.optional(v.string()),
    avatarUrl: v.optional(v.string()),
    rating: v.optional(v.number()),
    ratingGames: v.optional(v.number()),
    wins: v.optional(v.number()),
    losses: v.optional(v.number()),
    draws: v.optional(v.number()),
    createdAt: v.number(),
    lastSeenAt: v.number(),
  }).index("by_anon_last_seen", ["isAnonymous", "lastSeenAt"]),

  vaultEntries: defineTable({
    ownerId: v.id("users"),
    key: v.string(),
    payload: vInlineOrBlob,
    serverSeq: v.number(),
    lastClientSessionId: v.string(),
    lastClientRev: v.number(),
    contentHash: v.string(),
    updatedAt: v.number(),
  })
    .index("by_owner", ["ownerId"])
    .index("by_owner_key", ["ownerId", "key"]),

  executionJobs: defineTable({
    ownerId: v.id("users"),
    isAnonymous: v.boolean(),
    clientOrigin: vClientOrigin,
    kind: vJobKind,
    clientRun: v.number(),
    matchId: v.optional(v.id("matches")),
    problemId: v.string(),
    lang: vLangId,
    source: v.string(),
    customCases: v.optional(v.array(vCustomCase)),
    traceInput: v.optional(v.string()),
    limitMs: v.number(),
    memoryLimitMb: v.number(),
    status: vJobStatus,
    sandboxId: v.optional(v.string()),
    daytonaExecId: v.optional(v.string()),
    eventsReadBytes: v.number(),
    lastSeq: v.number(),
    cancelRequested: v.boolean(),
    createdAt: v.number(),
    expiresAt: v.number(),
  })
    .index("by_owner_kind_status", ["ownerId", "kind", "status"])
    .index("by_match_status", ["matchId", "status"])
    .index("by_expires_at", ["expiresAt"]),

  executionSteps: defineTable({
    jobId: v.id("executionJobs"),
    seq: v.number(),
    event: vStepEvent,
    createdAt: v.number(),
  }).index("by_job_seq", ["jobId", "seq"]),

  traceArtifacts: defineTable({
    ownerId: v.id("users"),
    jobId: v.id("executionJobs"),
    lang: vLangId,
    storageId: v.id("_storage"),
    byteLength: v.number(),
    createdAt: v.number(),
    expiresAt: v.number(),
  })
    .index("by_owner_created", ["ownerId", "createdAt"])
    .index("by_expires_at", ["expiresAt"]),

  submissions: defineTable({
    userId: v.id("users"),
    isAnonymous: v.boolean(),
    clientOrigin: vClientOrigin,
    jobId: v.id("executionJobs"),
    matchId: v.optional(v.id("matches")),
    problemId: v.string(),
    lang: vLangId,
    verdict: vVerdict,
    passed: v.number(),
    total: v.number(),
    compileMs: v.number(),
    maxWallMs: v.number(),
    maxCpuMs: v.number(),
    sumCpuMs: v.number(),
    maxPeakKb: v.number(),
    sourceSha256: v.string(),
    source: v.optional(v.string()),
    submittedAt: v.optional(v.number()),
    createdAt: v.number(),
  })
    .index("by_job", ["jobId"])
    .index("by_match_created", ["matchId", "createdAt"])
    .index("by_user_created", ["userId", "createdAt"])
    .index("by_user_problem_created", ["userId", "problemId", "createdAt"]),

  verifiedSolves: defineTable({
    userId: v.id("users"),
    isAnonymous: v.boolean(),
    problemId: v.string(),
    lang: vLangId,
    firstSolvedAt: v.number(),
    bestCpuMs: v.number(),
    bestSumCpuMs: v.number(),
    bestWallMs: v.number(),
    bestPeakKb: v.number(),
    bestAchievedAt: v.number(),
    bestSubmissionId: v.id("submissions"),
  })
    .index("by_user", ["userId"])
    .index("by_user_problem_lang", ["userId", "problemId", "lang"])
    .index("by_problem_lang_cpu", ["problemId", "lang", "bestCpuMs"]),

  matches: defineTable({
    format: vMatchFormat,
    visibility: vMatchVisibility,
    status: vMatchStatus,
    joinCode: v.optional(v.string()),
    hostUserId: v.id("users"),
    allowedLangs: v.array(vLangId),
    allowCustomRuns: v.boolean(),
    allowDebugger: v.boolean(),
    durationMs: v.number(),
    countdownMs: v.number(),
    targetScore: v.number(),
    chapterFilter: v.optional(v.number()),
    problemCount: v.number(),
    problems: v.array(vMatchProblem),
    createdAt: v.number(),
    countdownStartedAt: v.optional(v.number()),
    startedAt: v.optional(v.number()),
    endsAt: v.optional(v.number()),
    finishedAt: v.optional(v.number()),
    winnerId: v.optional(v.id("users")),
    finishReason: v.optional(vMatchFinishReason),
    scheduledTimerId: v.optional(v.id("_scheduled_functions")),
  })
    .index("by_join_code", ["joinCode"])
    .index("by_status", ["status"]),

  matchParticipants: defineTable({
    matchId: v.id("matches"),
    userId: v.id("users"),
    seat: v.union(v.literal(0), v.literal(1)),
    ready: v.boolean(),
    score: v.number(),
    solvedCount: v.number(),
    attempts: v.number(),
    lastSubmittedAt: v.optional(v.number()),
    activeProblemId: v.optional(v.string()),
    liveProgress: v.optional(vMatchLiveProgress),
    forfeitedAt: v.optional(v.number()),
    ratingBefore: v.number(),
    ratingAfter: v.optional(v.number()),
    joinedAt: v.number(),
  })
    .index("by_match", ["matchId"])
    .index("by_match_user", ["matchId", "userId"])
    .index("by_user_joined", ["userId", "joinedAt"]),

  matchQueue: defineTable({
    userId: v.id("users"),
    format: vMatchFormat,
    status: vQueueStatus,
    rating: v.number(),
    allowedLangs: v.array(vLangId),
    matchId: v.optional(v.id("matches")),
    enqueuedAt: v.number(),
    expiresAt: v.number(),
  })
    .index("by_user_status", ["userId", "status"])
    .index("by_format_status_rating", ["format", "status", "rating"])
    .index("by_expires_at", ["expiresAt"]),

  matchEvents: defineTable({
    matchId: v.id("matches"),
    actorId: v.optional(v.id("users")),
    event: vMatchEvent,
    createdAt: v.number(),
  }).index("by_match_created", ["matchId", "createdAt"]),
});
