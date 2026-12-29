import {
  LIMITS,
  type JoinCode,
  type LangId,
  type Matchmaking,
  type MatchFinishReason,
  type MatchFormat,
} from "./protocol";

const JOIN_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

export const ALL_LANGS: readonly LangId[] = ["cpp", "python", "blood", "rust"];

export function generateJoinCode(randomBytes?: Uint8Array): JoinCode {
  const bytes = randomBytes ?? crypto.getRandomValues(new Uint8Array(6));
  let code = "";
  for (let i = 0; i < 6; i++) {
    code += JOIN_CODE_ALPHABET[bytes[i] % JOIN_CODE_ALPHABET.length];
  }
  return code as JoinCode;
}

export function normalizeAllowedLangs(langs?: readonly LangId[]): LangId[] {
  if (!langs || langs.length === 0) {
    return [...ALL_LANGS];
  }
  const seen = new Set<LangId>();
  const out: LangId[] = [];
  for (const l of langs) {
    if (!seen.has(l)) {
      seen.add(l);
      out.push(l);
    }
  }
  return out;
}

export function clampMatchDurationMs(format: MatchFormat, requested?: number): number {
  const fallback = format === "lockout" ? LIMITS.matchDefaultLockoutMs : LIMITS.matchDefaultDuelMs;
  const raw = requested ?? fallback;
  return Math.min(Math.max(Math.round(raw), LIMITS.matchMinDurationMs), LIMITS.matchMaxDurationMs);
}

export function normalizeProblemCount(format: MatchFormat, requested?: number): number {
  if (format === "duel") return 1;
  const raw = requested ?? 5;
  if (raw <= 3) return 3;
  if (raw >= 5) return 5;
  return 4;
}

export function pointsForFormat(format: MatchFormat, count: number): number[] {
  if (format === "duel") return [1];
  const out: number[] = [];
  for (let i = 0; i < count; i++) {
    out.push((i + 1) * 100);
  }
  return out;
}

export function targetScoreForPoints(format: MatchFormat, points: readonly number[]): number {
  if (format === "duel") return 1;
  let total = 0;
  for (const p of points) total += p;
  return Math.floor(total / 2) + 1;
}

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function shuffle<T>(items: readonly T[], rng: () => number): T[] {
  const arr = [...items];
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    const tmp = arr[i];
    arr[i] = arr[j];
    arr[j] = tmp;
  }
  return arr;
}

export interface TrialCandidate {
  readonly problemId: string;
  readonly chapter: number;
}

export function selectMatchProblems(args: {
  readonly candidates: readonly TrialCandidate[];
  readonly solvedByA: ReadonlySet<string>;
  readonly solvedByB: ReadonlySet<string>;
  readonly count: number;
  readonly chapterFilter?: number;
  readonly seed: number;
}): string[] {
  const filtered =
    args.chapterFilter !== undefined
      ? args.candidates.filter((c) => c.chapter === args.chapterFilter)
      : args.candidates;
  const pool = filtered.length >= args.count ? filtered : args.candidates;
  if (pool.length < args.count) {
    throw new Error(`Not enough trial problems (${pool.length}) for match size ${args.count}.`);
  }

  const tierBothUnsolved: string[] = [];
  const tierOneUnsolved: string[] = [];
  const tierBothSolved: string[] = [];
  for (const c of pool) {
    const a = args.solvedByA.has(c.problemId);
    const b = args.solvedByB.has(c.problemId);
    if (!a && !b) tierBothUnsolved.push(c.problemId);
    else if (!a || !b) tierOneUnsolved.push(c.problemId);
    else tierBothSolved.push(c.problemId);
  }

  const rng = mulberry32(args.seed);
  const ordered = [
    ...shuffle(tierBothUnsolved, rng),
    ...shuffle(tierOneUnsolved, rng),
    ...shuffle(tierBothSolved, rng),
  ];
  return ordered.slice(0, args.count);
}

export interface EngineProblem<UserId extends string = string, SubId extends string = string> {
  readonly problemId: string;
  readonly points: number;
  readonly claimedBy?: UserId;
  readonly claimedAt?: number;
  readonly claimedSubmissionId?: SubId;
  readonly claimedCpuMs?: number;
}

export interface EngineParticipant<UserId extends string = string> {
  readonly userId: UserId;
  readonly score: number;
  readonly solvedCount: number;
}

export function resolveTimeoutOutcome<UserId extends string, SubId extends string>(args: {
  readonly problems: readonly EngineProblem<UserId, SubId>[];
  readonly participants: readonly EngineParticipant<UserId>[];
}): { readonly winnerId?: UserId } {
  if (args.participants.length < 2) {
    return { winnerId: args.participants[0]?.userId };
  }
  const [p0, p1] = args.participants;
  if (p0.score !== p1.score) {
    return { winnerId: p0.score > p1.score ? p0.userId : p1.userId };
  }
  if (p0.score === 0) {
    return { winnerId: undefined };
  }
  const lastClaimTime = (uid: UserId): number => {
    let latest = 0;
    for (const prob of args.problems) {
      if (prob.claimedBy === uid && (prob.claimedAt ?? 0) > latest) {
        latest = prob.claimedAt ?? 0;
      }
    }
    return latest;
  };
  const t0 = lastClaimTime(p0.userId);
  const t1 = lastClaimTime(p1.userId);
  if (t0 === t1) return { winnerId: undefined };
  return { winnerId: t0 < t1 ? p0.userId : p1.userId };
}

export function applyAcceptedClaim<UserId extends string, SubId extends string>(args: {
  readonly format: MatchFormat;
  readonly problems: readonly EngineProblem<UserId, SubId>[];
  readonly targetScore: number;
  readonly participants: readonly EngineParticipant<UserId>[];
  readonly solverId: UserId;
  readonly problemId: string;
  readonly submissionId: SubId;
  readonly cpuMs: number;
  readonly now: number;
}): {
  readonly claimed: boolean;
  readonly pointsAwarded: number;
  readonly nextProblems: EngineProblem<UserId, SubId>[];
  readonly nextSolverScore: number;
  readonly nextSolverSolvedCount: number;
  readonly finished: boolean;
  readonly winnerId?: UserId;
  readonly finishReason?: MatchFinishReason;
} {
  const solver = args.participants.find((p) => p.userId === args.solverId);
  if (!solver) {
    return {
      claimed: false,
      pointsAwarded: 0,
      nextProblems: [...args.problems],
      nextSolverScore: 0,
      nextSolverSolvedCount: 0,
      finished: false,
    };
  }

  const idx = args.problems.findIndex((p) => p.problemId === args.problemId);
  if (idx < 0 || args.problems[idx].claimedBy !== undefined) {
    return {
      claimed: false,
      pointsAwarded: 0,
      nextProblems: [...args.problems],
      nextSolverScore: solver.score,
      nextSolverSolvedCount: solver.solvedCount,
      finished: false,
    };
  }

  const target = args.problems[idx];
  const nextProblems = args.problems.map((p, i) =>
    i === idx
      ? {
          ...p,
          claimedBy: args.solverId,
          claimedAt: args.now,
          claimedSubmissionId: args.submissionId,
          claimedCpuMs: args.cpuMs,
        }
      : p,
  );
  const nextSolverScore = solver.score + target.points;
  const nextSolverSolvedCount = solver.solvedCount + 1;
  const nextParticipants = args.participants.map((p) =>
    p.userId === args.solverId
      ? { ...p, score: nextSolverScore, solvedCount: nextSolverSolvedCount }
      : p,
  );

  if (args.format === "duel") {
    return {
      claimed: true,
      pointsAwarded: target.points,
      nextProblems,
      nextSolverScore,
      nextSolverSolvedCount,
      finished: true,
      winnerId: args.solverId,
      finishReason: "solved",
    };
  }

  if (nextSolverScore >= args.targetScore) {
    return {
      claimed: true,
      pointsAwarded: target.points,
      nextProblems,
      nextSolverScore,
      nextSolverSolvedCount,
      finished: true,
      winnerId: args.solverId,
      finishReason: "majority",
    };
  }

  const allClaimed = nextProblems.every((p) => p.claimedBy !== undefined);
  if (allClaimed) {
    const { winnerId } = resolveTimeoutOutcome({
      problems: nextProblems,
      participants: nextParticipants,
    });
    return {
      claimed: true,
      pointsAwarded: target.points,
      nextProblems,
      nextSolverScore,
      nextSolverSolvedCount,
      finished: true,
      winnerId,
      finishReason: "solved",
    };
  }

  return {
    claimed: true,
    pointsAwarded: target.points,
    nextProblems,
    nextSolverScore,
    nextSolverSolvedCount,
    finished: false,
  };
}

export function computeEloUpdate(args: {
  readonly ratingA: number;
  readonly gamesA: number;
  readonly ratingB: number;
  readonly gamesB: number;
  readonly outcomeA: 1 | 0.5 | 0;
}): {
  readonly nextA: number;
  readonly nextB: number;
  readonly deltaA: number;
  readonly deltaB: number;
} {
  const expectedA = 1 / (1 + Math.pow(10, (args.ratingB - args.ratingA) / 400));
  const expectedB = 1 - expectedA;
  const kA = args.gamesA < 10 ? 40 : 24;
  const kB = args.gamesB < 10 ? 40 : 24;
  const deltaA = Math.round(kA * (args.outcomeA - expectedA));
  const deltaB = Math.round(kB * (1 - args.outcomeA - expectedB));
  const nextA = Math.max(100, args.ratingA + deltaA);
  const nextB = Math.max(100, args.ratingB + deltaB);
  return { nextA, nextB, deltaA: nextA - args.ratingA, deltaB: nextB - args.ratingB };
}

export interface QueueTicketView<IdType extends string = string, UserId extends string = string> {
  readonly id: IdType;
  readonly userId: UserId;
  readonly rating: number;
  readonly allowedLangs: readonly LangId[];
  readonly enqueuedAt: number;
}

export function intersectLangs(a: readonly LangId[], b: readonly LangId[]): LangId[] {
  const bSet = new Set(b);
  return a.filter((l) => bSet.has(l));
}

export function maxEloWindow(waitedMs: number): number {
  const steps = Math.max(0, Math.floor(waitedMs / 10_000));
  return Math.min(600, 150 + steps * 50);
}

/** Since when a player has been gone from a match made at `createdAt`, by what presence knows of them. Null while there. */
export function awaySince(
  seen: { readonly online: boolean; readonly lastDisconnected: number } | undefined,
  createdAt: number,
): number | null {
  if (!seen) return createdAt;
  return seen.online ? null : seen.lastDisconnected;
}

export interface PairingArgs<IdType extends string, UserId extends string> {
  readonly me: QueueTicketView<IdType, UserId>;
  readonly candidates: readonly QueueTicketView<IdType, UserId>[];
  readonly now: number;
}

export interface Pairing<IdType extends string, UserId extends string> {
  readonly opponent: QueueTicketView<IdType, UserId>;
  readonly sharedLangs: LangId[];
}

/** Finds `me` an opponent the way `matchmaking` says, or nobody yet. A new way to pair players is a new case here. */
export function pickOpponent<IdType extends string, UserId extends string>(
  matchmaking: Matchmaking,
  args: PairingArgs<IdType, UserId>,
  rng: () => number = Math.random,
): Pairing<IdType, UserId> | null {
  switch (matchmaking) {
    case "random":
      return findRandomOpponent(args, rng);
    case "elo":
      return findBestOpponent(args);
  }
}

/** Anyone who shares a language, each as likely as the next. */
export function findRandomOpponent<IdType extends string, UserId extends string>(
  args: PairingArgs<IdType, UserId>,
  rng: () => number,
): Pairing<IdType, UserId> | null {
  const fitting: Pairing<IdType, UserId>[] = [];
  for (const opponent of args.candidates) {
    if (opponent.userId === args.me.userId) continue;
    const sharedLangs = intersectLangs(args.me.allowedLangs, opponent.allowedLangs);
    if (sharedLangs.length > 0) fitting.push({ opponent, sharedLangs });
  }
  return fitting.length > 0 ? fitting[Math.floor(rng() * fitting.length)] : null;
}

export function findBestOpponent<IdType extends string, UserId extends string>(
  args: PairingArgs<IdType, UserId>,
): Pairing<IdType, UserId> | null {
  let best: { opponent: QueueTicketView<IdType, UserId>; sharedLangs: LangId[]; diff: number } | null = null;
  const myWindow = maxEloWindow(args.now - args.me.enqueuedAt);

  for (const cand of args.candidates) {
    if (cand.userId === args.me.userId) continue;
    const sharedLangs = intersectLangs(args.me.allowedLangs, cand.allowedLangs);
    if (sharedLangs.length === 0) continue;

    const candWindow = maxEloWindow(args.now - cand.enqueuedAt);
    const allowedDiff = Math.max(myWindow, candWindow);
    const diff = Math.abs(args.me.rating - cand.rating);
    if (diff > allowedDiff) continue;

    if (
      !best ||
      diff < best.diff ||
      (diff === best.diff && cand.enqueuedAt < best.opponent.enqueuedAt)
    ) {
      best = { opponent: cand, sharedLangs, diff };
    }
  }

  return best ? { opponent: best.opponent, sharedLangs: best.sharedLangs } : null;
}
