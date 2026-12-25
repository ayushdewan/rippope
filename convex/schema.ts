import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";
import {
  vClientOrigin,
  vCustomCase,
  vInlineOrBlob,
  vJobKind,
  vJobStatus,
  vLangId,
  vStepEvent,
  vVerdict,
} from "./lib/protocol";

export default defineSchema({
  users: defineTable({
    isAnonymous: v.boolean(),
    username: v.optional(v.string()),
    displayName: v.optional(v.string()),
    avatarUrl: v.optional(v.string()),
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
    createdAt: v.number(),
  })
    .index("by_job", ["jobId"])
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
});
