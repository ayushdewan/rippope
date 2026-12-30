import { v, type Infer } from "convex/values";
import packsMeta from "./packs_meta.json";

export const LIMITS = {
  // For everyone alike, in duels and out of them, the debugger included.
  runsPerMin: 5,
  // What a day may cost. A run takes its sandbox about 10 seconds and never more than `watchdogTimeoutMs` and `testBudgetMs`
  // together, 3.5 minutes, which at the prices of 2026 ($0.067 an hour) makes 1,000 runs $0.20 as a rule and $4 at the very
  // worst. Convex's own part comes on top. An account costs nothing to make, so it is the limit for the whole app that keeps
  // the bill down; the others keep one player from using it all.
  anonRunsPerDay: 50,
  linkedRunsPerDay: 100,
  appRunsPerDay: 1_000,
  matchSubmitCooldownMs: 3_000,
  matchDefaultDuelMs: 15 * 60 * 1000,
  matchDefaultLockoutMs: 30 * 60 * 1000,
  matchMinDurationMs: 3 * 60 * 1000,
  matchMaxDurationMs: 60 * 60 * 1000,
  matchCountdownMs: 3_000,
  matchSettlingGraceMs: 20_000,
  // A ticket lives this long after its owner last asked. Browsers let a hidden tab ask once a minute.
  matchQueueTtlMs: 2 * 60 * 1000,
  matchQueueBeatMs: 20_000,
  // A page in a match says this often that it is there, and counts as gone after 2.5 times as long without a word.
  // Pages that are closed say so. That has to be more than the minute that browsers let a hidden tab sleep.
  matchPresenceBeatMs: 30_000,
  // Whoever leaves a match and is not back after this long loses it.
  matchAwayMs: 60_000,
  // Ratings that a match draws its problems from, unless its host chose a chapter.
  matchProblemMinRating: 800,
  matchProblemMaxRating: 1600,
  matchWaitingTtlMs: 60 * 60 * 1000,
  defaultEloRating: 1500,
  anonTraceTtlMs: 24 * 60 * 60 * 1000,
  linkedTraceTtlMs: 7 * 24 * 60 * 60 * 1000,
  jobRowTtlMs: 24 * 60 * 60 * 1000,
  guestVaultGcMs: 30 * 24 * 60 * 60 * 1000,
  maxVaultInlineBytes: 256 * 1024,
  keepaliveChunkBytes: 48 * 1024,
  maxSourceBytes: 256 * 1024,
  maxStoredSubmissionSourceBytes: 128 * 1024,
  maxCustomCases: 64,
  maxGradedStdoutBytes: 8 * 1024 * 1024,
  maxTraceBytes: 16 * 1024 * 1024,
  minTimeLimitMs: 200,
  // Custom runs. A problem that allows more for its own trials, as Code Jam's do, allows it here too.
  maxCustomTimeLimitMs: 10_000,
  traceTimeoutMs: 10_000,
  defaultMemoryLimitMb: 512,
  // What all tests of a run may take together. Those that are left when it is used up are not run and count as too slow.
  testBudgetMs: 2 * 60 * 1000,
  // A run is given up after this long, and as long as its tests may take on top. See `watchdogMs`.
  watchdogTimeoutMs: 90_000,
  daytonaDefaultImage: "rippope-sandbox",
  saveVersion: 3,
} as const;

/**
 * How a player in the queue gets an opponent, see `pickOpponent`:
 * - `random`: anyone who waits and shares a language.
 * - `elo`: the closest rating, within a window that widens the longer someone waits.
 */
export type Matchmaking = "random" | "elo";
export const MATCHMAKING: Matchmaking = "random";

export const LANG_CAPABILITIES = {
  cpp: { ext: "cpp", compileLimitMs: 15_000, judgeEnabled: true, traceEnabled: true },
  python: { ext: "py", compileLimitMs: 10_000, judgeEnabled: true, traceEnabled: true },
  blood: { ext: "blood", compileLimitMs: 30_000, judgeEnabled: true, traceEnabled: true },
  rust: { ext: "rs", compileLimitMs: 20_000, judgeEnabled: true, traceEnabled: true },
} as const;

export const vLangId = v.union(
  v.literal("cpp"),
  v.literal("python"),
  v.literal("blood"),
  v.literal("rust"),
);
export type LangId = Infer<typeof vLangId>;

export const vClientOrigin = v.union(v.literal("web"), v.literal("desktop"));
export type ClientOrigin = Infer<typeof vClientOrigin>;

export const vJobKind = v.union(
  v.literal("judge_official"),
  v.literal("judge_custom"),
  v.literal("trace"),
);
export type JobKind = Infer<typeof vJobKind>;

export const vJobStatus = v.union(
  v.literal("queued"),
  v.literal("running"),
  v.literal("completed"),
  v.literal("cancelled"),
  v.literal("failed"),
);
export type JobStatus = Infer<typeof vJobStatus>;

export const vVerdict = v.union(
  v.literal("Accepted"),
  v.literal("WrongAnswer"),
  v.literal("TimeLimitExceeded"),
  v.literal("MemoryLimitExceeded"),
  v.literal("RuntimeError"),
  v.literal("CompileError"),
  v.literal("JudgeError"),
);
export type Verdict = Infer<typeof vVerdict>;

export const vInlineOrBlob = v.union(
  v.object({ kind: v.literal("inline"), text: v.string() }),
  v.object({ kind: v.literal("blob"), storageId: v.id("_storage"), byteLength: v.number() }),
);
export type InlineOrBlob = Infer<typeof vInlineOrBlob>;

export const vDiffLine = v.object({
  kind: v.union(v.literal("Same"), v.literal("Expected"), v.literal("Actual")),
  text: v.string(),
});
export type DiffLine = Infer<typeof vDiffLine>;

export const vDiagnostic = v.object({
  line: v.number(),
  col: v.number(),
  severity: v.union(v.literal("error"), v.literal("warning"), v.literal("info")),
  message: v.string(),
});
export type Diagnostic = Infer<typeof vDiagnostic>;

export const vCustomCase = v.object({
  label: v.string(),
  input: v.string(),
  expected: v.string(),
});
export type CustomCase = Infer<typeof vCustomCase>;

export const vGradedCase = v.object({
  index: v.number(),
  label: v.string(),
  isHidden: v.boolean(),
  verdict: vVerdict,
  runtimeMs: v.number(),
  cpuMs: v.number(),
  peakKb: v.number(),
  exitCode: v.number(),
  actual: v.string(),
  stderr: v.string(),
  diffLines: v.array(vDiffLine),
  marks: v.array(v.number()),
});
export type GradedCase = Infer<typeof vGradedCase>;

export const vStepEvent = v.union(
  v.object({
    kind: v.literal("built"),
    ok: v.boolean(),
    compileMs: v.number(),
    log: v.string(),
    diagnostics: v.array(vDiagnostic),
  }),
  v.object({
    kind: v.literal("tested"),
    result: vGradedCase,
  }),
  v.object({
    kind: v.literal("done"),
    overall: vVerdict,
    passed: v.number(),
    total: v.number(),
    compileMs: v.number(),
    maxRuntimeMs: v.number(),
    maxCpuMs: v.number(),
    sumCpuMs: v.number(),
    maxPeakKb: v.number(),
    compileStderr: v.string(),
    diagnostics: v.array(vDiagnostic),
    submissionId: v.optional(v.id("submissions")),
  }),
  v.object({
    kind: v.literal("traced"),
    trouble: v.string(),
    log: v.string(),
    raw: vInlineOrBlob,
    output: vInlineOrBlob,
  }),
  v.object({
    kind: v.literal("trouble"),
    message: v.string(),
  }),
);
export type StepEvent = Infer<typeof vStepEvent>;

export const vMatchFormat = v.union(v.literal("duel"), v.literal("lockout"));
export type MatchFormat = Infer<typeof vMatchFormat>;

export const vMatchVisibility = v.union(v.literal("private"), v.literal("ranked"));
export type MatchVisibility = Infer<typeof vMatchVisibility>;

export const vMatchStatus = v.union(
  v.literal("waiting"),
  v.literal("countdown"),
  v.literal("active"),
  v.literal("settling"),
  v.literal("finished"),
  v.literal("aborted"),
);
export type MatchStatus = Infer<typeof vMatchStatus>;

export const vMatchFinishReason = v.union(
  v.literal("solved"),
  v.literal("majority"),
  v.literal("timeout"),
  v.literal("forfeit"),
  v.literal("abandoned"),
  v.literal("aborted"),
);
export type MatchFinishReason = Infer<typeof vMatchFinishReason>;

export const vMatchProblem = v.object({
  problemId: v.string(),
  points: v.number(),
  claimedBy: v.optional(v.id("users")),
  claimedAt: v.optional(v.number()),
  claimedSubmissionId: v.optional(v.id("submissions")),
  claimedCpuMs: v.optional(v.number()),
});
export type MatchProblem = Infer<typeof vMatchProblem>;

export const vMatchLiveProgress = v.object({
  problemId: v.string(),
  lang: vLangId,
  jobId: v.id("executionJobs"),
  phase: v.union(
    v.literal("queued"),
    v.literal("compiling"),
    v.literal("running"),
    v.literal("done"),
  ),
  passed: v.number(),
  total: v.number(),
  verdict: v.optional(vVerdict),
  updatedAt: v.number(),
});
export type MatchLiveProgress = Infer<typeof vMatchLiveProgress>;

export const vMatchEvent = v.union(
  v.object({ kind: v.literal("match_created"), format: vMatchFormat, visibility: vMatchVisibility }),
  v.object({ kind: v.literal("player_joined"), userId: v.id("users") }),
  v.object({ kind: v.literal("countdown_started"), startsAt: v.number() }),
  v.object({ kind: v.literal("match_started"), problemCount: v.number(), endsAt: v.number() }),
  v.object({
    kind: v.literal("submission_started"),
    userId: v.id("users"),
    problemId: v.string(),
    lang: vLangId,
  }),
  v.object({
    kind: v.literal("problem_claimed"),
    userId: v.id("users"),
    problemId: v.string(),
    points: v.number(),
    cpuMs: v.number(),
  }),
  v.object({
    kind: v.literal("match_finished"),
    winnerId: v.optional(v.id("users")),
    reason: vMatchFinishReason,
  }),
  v.object({ kind: v.literal("player_forfeited"), userId: v.id("users") }),
  v.object({ kind: v.literal("match_aborted"), reason: v.string() }),
);
export type MatchEvent = Infer<typeof vMatchEvent>;

export const vQueueStatus = v.union(
  v.literal("searching"),
  v.literal("matched"),
  v.literal("cancelled"),
  v.literal("expired"),
);
export type QueueStatus = Infer<typeof vQueueStatus>;

export type ProblemId = string & { readonly __brand: "ProblemId" };
export type VaultKey = string & { readonly __brand: "VaultKey" };
export type ClientSessionId = string & { readonly __brand: "ClientSessionId" };
export type JoinCode = string & { readonly __brand: "JoinCode" };

export type ParsedVaultKey =
  | { readonly kind: "progress"; readonly raw: VaultKey }
  | { readonly kind: "backup"; readonly raw: VaultKey }
  | { readonly kind: "draft"; readonly raw: VaultKey; readonly pack: string; readonly problem: string; readonly ext: string }
  | { readonly kind: "solution"; readonly raw: VaultKey; readonly pack: string; readonly problem: string; readonly ext: string }
  | { readonly kind: "match_draft"; readonly raw: VaultKey; readonly matchId: string; readonly pack: string; readonly problem: string; readonly ext: string }
  | { readonly kind: "cases"; readonly raw: VaultKey; readonly pack: string; readonly problem: string };

export type ParseResult<T> =
  | { readonly ok: true; readonly value: T }
  | { readonly ok: false; readonly reason: string };

export interface ProblemMeta {
  readonly chapter: number;
  /** On the Codeforces scale, or 0 if unrated. */
  readonly rating: number;
  readonly title: string;
  readonly hasTrials: boolean;
  readonly sampleCount: number;
  readonly hiddenCount: number;
  readonly timeLimitMs: number;
  readonly memoryLimitMb: number;
}

const PROBLEMS_META = packsMeta.problems as Record<string, ProblemMeta>;

export function getProblemMeta(problemId: string): ProblemMeta | null {
  return Object.prototype.hasOwnProperty.call(PROBLEMS_META, problemId)
    ? PROBLEMS_META[problemId]
    : null;
}

export function listTrialProblems(): ReadonlyArray<{ readonly problemId: string; readonly meta: ProblemMeta }> {
  const out: Array<{ readonly problemId: string; readonly meta: ProblemMeta }> = [];
  for (const [problemId, meta] of Object.entries(PROBLEMS_META)) {
    if (meta.hasTrials) {
      out.push({ problemId, meta });
    }
  }
  return out;
}

/** The trial problems whose tests fit in `testBudgetMs` even if each takes all its time, so that no duel is lost to that. */
export function listDuelProblems(): ReturnType<typeof listTrialProblems> {
  return listTrialProblems().filter(
    ({ meta }) => (meta.sampleCount + meta.hiddenCount) * meta.timeLimitMs <= LIMITS.testBudgetMs,
  );
}

/**
 * The duel problems that two players of any strength can be given: neither unrated nor too hard for the time there is, and with
 * tests that nobody sees, or whoever prints the answers of the samples would win.
 */
export function listMatchProblems(): ReturnType<typeof listTrialProblems> {
  return listDuelProblems().filter(
    ({ meta }) =>
      meta.rating >= LIMITS.matchProblemMinRating &&
      meta.rating <= LIMITS.matchProblemMaxRating &&
      meta.hiddenCount > 0,
  );
}

/** What each test of a run may use: the problem's own limits on its trials, or what was asked for within bounds. */
export function runLimits(
  kind: JobKind,
  meta: ProblemMeta,
  asked: { readonly limitMs?: number; readonly memoryLimitMb?: number },
): { readonly limitMs: number; readonly memoryLimitMb: number } {
  if (kind === "judge_official") {
    return { limitMs: meta.timeLimitMs, memoryLimitMb: meta.memoryLimitMb };
  }
  const mostMs = Math.max(LIMITS.maxCustomTimeLimitMs, meta.timeLimitMs);
  const mostMb = Math.max(LIMITS.defaultMemoryLimitMb, meta.memoryLimitMb);
  return {
    limitMs:
      kind === "trace"
        ? LIMITS.traceTimeoutMs
        : Math.min(Math.max(asked.limitMs ?? meta.timeLimitMs, LIMITS.minTimeLimitMs), mostMs),
    memoryLimitMb: Math.min(Math.max(asked.memoryLimitMb ?? LIMITS.defaultMemoryLimitMb, 64), mostMb),
  };
}

/** How long a run may take before it is given up, if every one of its tests uses up its time, or all of them their budget. */
export function watchdogMs(limitMs: number, tests: number): number {
  return LIMITS.watchdogTimeoutMs + Math.min(limitMs * tests, LIMITS.testBudgetMs);
}

export function parseProblemId(raw: string): ParseResult<ProblemId> {
  if (!getProblemMeta(raw)) {
    return { ok: false, reason: `unknown problem id: ${raw}` };
  }
  return { ok: true, value: raw as ProblemId };
}

const BACKUP_RE = /^backup\/progress(?:-v\d+)?$/;
// Problem ids can have capitals, as in `cf/912A`.
const CODE_RE = /^(drafts|solutions)\/([a-z0-9_-]+)\/([A-Za-z0-9_-]+)\.(cpp|py|rs|blood|txt)$/;
const MATCH_DRAFT_RE = /^matches\/([A-Za-z0-9_-]+)\/([a-z0-9_-]+)\/([A-Za-z0-9_-]+)\.(cpp|py|rs|blood|txt)$/;
const CASES_RE = /^cases\/([a-z0-9_-]+)\/([A-Za-z0-9_-]+)\.json$/;
const JOIN_CODE_RE = /^[A-Z2-9]{6}$/;

export function parseJoinCode(raw: string): ParseResult<JoinCode> {
  const normalized = raw.trim().toUpperCase();
  if (!JOIN_CODE_RE.test(normalized)) {
    return { ok: false, reason: "Room code must be 6 letters or digits." };
  }
  return { ok: true, value: normalized as JoinCode };
}

export function parseVaultKey(raw: string): ParseResult<ParsedVaultKey> {
  if (raw.length === 0 || raw.length > 160 || raw.includes("..") || raw.startsWith("/")) {
    return { ok: false, reason: `invalid vault key: ${raw}` };
  }
  if (raw === "progress") {
    return { ok: true, value: { kind: "progress", raw: raw as VaultKey } };
  }
  if (BACKUP_RE.test(raw)) {
    return { ok: true, value: { kind: "backup", raw: raw as VaultKey } };
  }
  const codeMatch = CODE_RE.exec(raw);
  if (codeMatch) {
    return {
      ok: true,
      value: {
        kind: codeMatch[1] === "drafts" ? "draft" : "solution",
        raw: raw as VaultKey,
        pack: codeMatch[2],
        problem: codeMatch[3],
        ext: codeMatch[4],
      },
    };
  }
  const matchDraft = MATCH_DRAFT_RE.exec(raw);
  if (matchDraft) {
    return {
      ok: true,
      value: {
        kind: "match_draft",
        raw: raw as VaultKey,
        matchId: matchDraft[1],
        pack: matchDraft[2],
        problem: matchDraft[3],
        ext: matchDraft[4],
      },
    };
  }
  const casesMatch = CASES_RE.exec(raw);
  if (casesMatch) {
    return {
      ok: true,
      value: {
        kind: "cases",
        raw: raw as VaultKey,
        pack: casesMatch[1],
        problem: casesMatch[2],
      },
    };
  }
  return { ok: false, reason: `unsupported vault key: ${raw}` };
}

export function parseClientSessionId(raw: string): ParseResult<ClientSessionId> {
  if (raw.length < 8 || raw.length > 64 || !/^[A-Za-z0-9_-]+$/.test(raw)) {
    return { ok: false, reason: "invalid client session id" };
  }
  return { ok: true, value: raw as ClientSessionId };
}

export function utf8ByteLength(text: string): number {
  return new TextEncoder().encode(text).byteLength;
}

export async function sha256Hex(text: string): Promise<string> {
  const bytes = new TextEncoder().encode(text);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}
