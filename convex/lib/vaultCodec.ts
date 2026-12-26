export const SAVE_VERSION = 3;

export type MergeMode = "same_user_concurrent" | "link_anonymous_to_account";

export interface ParsedProgress {
  readonly version: number;
  readonly solved: string[];
  readonly bestMs: Map<string, number>;
  readonly totalKeystrokes: number;
  readonly bestWpm: number;
  readonly bestStreak: number;
  readonly fields: Map<string, string>;
  readonly fieldOrder: string[];
}

export type ProgressParseResult =
  | { readonly ok: true; readonly data: ParsedProgress }
  | { readonly ok: false; readonly reason: "malformed" | "version_too_new"; readonly version?: number };

export function decodeProgress(raw: string): ProgressParseResult {
  const fields = new Map<string, string>();
  const fieldOrder: string[] = [];
  let sawKnown = false;

  for (const line of raw.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    const eq = trimmed.indexOf("=");
    if (eq <= 0) {
      return { ok: false, reason: "malformed" };
    }
    const key = trimmed.slice(0, eq).trim();
    const val = trimmed.slice(eq + 1).trim();
    if (!fields.has(key)) fieldOrder.push(key);
    fields.set(key, val);
    if (
      key === "version" ||
      key === "solved" ||
      key === "best_ms" ||
      key === "theme" ||
      key === "active_problem"
    ) {
      sawKnown = true;
    }
  }

  if (!sawKnown) {
    return { ok: false, reason: "malformed" };
  }

  const versionRaw = fields.get("version");
  const version = versionRaw !== undefined ? Number.parseInt(versionRaw, 10) : 1;
  if (!Number.isFinite(version) || version < 1) {
    return { ok: false, reason: "malformed" };
  }
  if (version > SAVE_VERSION) {
    return { ok: false, reason: "version_too_new", version };
  }

  const solved: string[] = [];
  const solvedSeen = new Set<string>();
  const solvedRaw = fields.get("solved") ?? "";
  for (const item of solvedRaw.split(",")) {
    const id = item.trim();
    if (id && !solvedSeen.has(id)) {
      solvedSeen.add(id);
      solved.push(id);
    }
  }

  const bestMs = new Map<string, number>();
  const bestRaw = fields.get("best_ms") ?? "";
  for (const pair of bestRaw.split(",")) {
    const p = pair.trim();
    if (!p) continue;
    const colon = p.lastIndexOf(":");
    if (colon <= 0) continue;
    const id = p.slice(0, colon).trim();
    const ms = Number.parseInt(p.slice(colon + 1).trim(), 10);
    if (id && Number.isFinite(ms) && ms >= 0) {
      const prev = bestMs.get(id);
      if (prev === undefined || ms < prev) bestMs.set(id, ms);
    }
  }

  const parseUint = (k: string): number => {
    const n = Number.parseInt(fields.get(k) ?? "0", 10);
    return Number.isFinite(n) && n >= 0 ? n : 0;
  };

  return {
    ok: true,
    data: {
      version,
      solved,
      bestMs,
      totalKeystrokes: parseUint("total_keystrokes"),
      bestWpm: parseUint("best_wpm"),
      bestStreak: parseUint("best_streak"),
      fields,
      fieldOrder,
    },
  };
}

export function encodeProgress(data: ParsedProgress): string {
  const outFields = new Map(data.fields);
  outFields.set("version", String(Math.max(data.version, SAVE_VERSION)));
  outFields.set("total_keystrokes", String(data.totalKeystrokes));
  outFields.set("best_wpm", String(data.bestWpm));
  outFields.set("best_streak", String(data.bestStreak));
  outFields.set("solved", data.solved.join(","));
  const bestPairs = Array.from(data.bestMs.entries())
    .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
    .map(([id, ms]) => `${id}:${ms}`);
  outFields.set("best_ms", bestPairs.join(","));

  const seen = new Set<string>();
  const lines: string[] = [];
  const preferredOrder = [
    "version",
    "theme",
    "muted",
    "still_cards",
    "relative_lines",
    "language",
    "active_problem",
    "total_keystrokes",
    "best_wpm",
    "best_streak",
    "solved",
    "best_ms",
  ];
  for (const key of [...preferredOrder, ...data.fieldOrder, ...outFields.keys()]) {
    if (seen.has(key)) continue;
    const val = outFields.get(key);
    if (val === undefined) continue;
    seen.add(key);
    lines.push(`${key}=${val}`);
  }
  return `${lines.join("\n")}\n`;
}

export type ProgressMergeResult =
  | { readonly ok: true; readonly text: string }
  | { readonly ok: false; readonly reason: "version_too_new" | "malformed" };

export function mergeProgressSave(
  existingRaw: string,
  incomingRaw: string,
  mode: MergeMode,
): ProgressMergeResult {
  const base = decodeProgress(existingRaw);
  if (!base.ok) {
    return base.reason === "version_too_new"
      ? { ok: false, reason: "version_too_new" }
      : { ok: false, reason: "malformed" };
  }
  const inc = decodeProgress(incomingRaw);
  if (!inc.ok) {
    return inc.reason === "version_too_new"
      ? { ok: false, reason: "version_too_new" }
      : { ok: true, text: existingRaw };
  }

  const solved: string[] = [...base.data.solved];
  const solvedSet = new Set(solved);
  for (const id of inc.data.solved) {
    if (!solvedSet.has(id)) {
      solvedSet.add(id);
      solved.push(id);
    }
  }

  const bestMs = new Map(base.data.bestMs);
  for (const [id, ms] of inc.data.bestMs) {
    const prev = bestMs.get(id);
    if (prev === undefined || ms < prev) {
      bestMs.set(id, ms);
    }
  }

  const fields = new Map(base.data.fields);
  const fieldOrder = [...base.data.fieldOrder];
  const incomingWins = mode === "same_user_concurrent";
  for (const key of inc.data.fieldOrder) {
    if (!fields.has(key)) {
      fieldOrder.push(key);
      fields.set(key, inc.data.fields.get(key)!);
    } else if (incomingWins) {
      fields.set(key, inc.data.fields.get(key)!);
    }
  }

  const totalKeystrokes =
    mode === "link_anonymous_to_account"
      ? base.data.totalKeystrokes + inc.data.totalKeystrokes
      : Math.max(base.data.totalKeystrokes, inc.data.totalKeystrokes);

  return {
    ok: true,
    text: encodeProgress({
      version: Math.max(base.data.version, inc.data.version, SAVE_VERSION),
      solved,
      bestMs,
      totalKeystrokes,
      bestWpm: Math.max(base.data.bestWpm, inc.data.bestWpm),
      bestStreak: Math.max(base.data.bestStreak, inc.data.bestStreak),
      fields,
      fieldOrder,
    }),
  };
}

interface CasesDoc {
  version: number;
  cases: Array<{ input: string; expected: string }>;
}

function parseCasesDoc(raw: string): CasesDoc | null {
  try {
    const parsed = JSON.parse(raw) as unknown;
    if (!parsed || typeof parsed !== "object") return null;
    const obj = parsed as Record<string, unknown>;
    if (typeof obj.version !== "number" || !Array.isArray(obj.cases)) return null;
    const cases: Array<{ input: string; expected: string }> = [];
    for (const c of obj.cases) {
      if (!c || typeof c !== "object") return null;
      const item = c as Record<string, unknown>;
      if (typeof item.input !== "string" || typeof item.expected !== "string") return null;
      cases.push({ input: item.input, expected: item.expected });
    }
    return { version: obj.version, cases };
  } catch {
    return null;
  }
}

export function mergeCustomCasesJson(existingRaw: string, incomingRaw: string): string {
  const base = parseCasesDoc(existingRaw);
  const inc = parseCasesDoc(incomingRaw);
  if (!base && !inc) return incomingRaw;
  if (!base) return incomingRaw;
  if (!inc) return existingRaw;

  const out = [...base.cases];
  const seen = new Set(out.map((c) => `${c.input}\u0000${c.expected}`));
  for (const c of inc.cases) {
    const sig = `${c.input}\u0000${c.expected}`;
    if (!seen.has(sig)) {
      seen.add(sig);
      out.push(c);
    }
  }
  return JSON.stringify({ version: Math.max(base.version, inc.version), cases: out });
}
