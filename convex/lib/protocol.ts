import { v, type Infer } from "convex/values";
import packsMeta from "./packs_meta.json";

export const LIMITS = {
  anonRunsPerMin: 10,
  linkedRunsPerMin: 40,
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
  maxCustomTimeLimitMs: 10_000,
  traceTimeoutMs: 10_000,
  defaultMemoryLimitMb: 512,
  watchdogTimeoutMs: 90_000,
  daytonaDefaultImage: "rippope-sandbox",
  saveVersion: 3,
} as const;

export const LANG_CAPABILITIES = {
  cpp: { ext: "cpp", compileLimitMs: 15_000, judgeEnabled: true, traceEnabled: false },
  python: { ext: "py", compileLimitMs: 10_000, judgeEnabled: true, traceEnabled: true },
  blood: { ext: "blood", compileLimitMs: 30_000, judgeEnabled: true, traceEnabled: false },
  rust: { ext: "rs", compileLimitMs: 20_000, judgeEnabled: true, traceEnabled: false },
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

export type ProblemId = string & { readonly __brand: "ProblemId" };
export type VaultKey = string & { readonly __brand: "VaultKey" };
export type ClientSessionId = string & { readonly __brand: "ClientSessionId" };

export type ParsedVaultKey =
  | { readonly kind: "progress"; readonly raw: VaultKey }
  | { readonly kind: "backup"; readonly raw: VaultKey }
  | { readonly kind: "draft"; readonly raw: VaultKey; readonly pack: string; readonly problem: string; readonly ext: string }
  | { readonly kind: "solution"; readonly raw: VaultKey; readonly pack: string; readonly problem: string; readonly ext: string }
  | { readonly kind: "cases"; readonly raw: VaultKey; readonly pack: string; readonly problem: string };

export type ParseResult<T> =
  | { readonly ok: true; readonly value: T }
  | { readonly ok: false; readonly reason: string };

export interface ProblemMeta {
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

export function parseProblemId(raw: string): ParseResult<ProblemId> {
  if (!getProblemMeta(raw)) {
    return { ok: false, reason: `unknown problem id: ${raw}` };
  }
  return { ok: true, value: raw as ProblemId };
}

const BACKUP_RE = /^backup\/progress(?:-v\d+)?$/;
const CODE_RE = /^(drafts|solutions)\/([a-z0-9_-]+)\/([a-z0-9_-]+)\.(cpp|py|rs|blood|txt)$/;
const CASES_RE = /^cases\/([a-z0-9_-]+)\/([a-z0-9_-]+)\.json$/;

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
