import type { DuelPlayer } from "./useDuel";

/** What the figure in the top bar acts out. */
export type Mood = "seeking" | "writing" | "posting" | "racing" | "cross" | "proud" | "waiting" | "gone";

export interface Line {
  readonly mood: Mood;
  readonly words: string;
  /** Tests passed so far, while they run. */
  readonly race?: { readonly passed: number; readonly total: number };
}

const HAUNTS = ["up Big Ben", "in the tea rooms", "under the bridge", "behind the gasworks", "down at the docks", "in Kew Gardens"];
const WRITING = ["Scribbling away…", "Chewing my quill…", "Hmm, edge cases…", "Counting on my fingers…", "More tea, then more code…"];

/** How long a rival fumes over a failed try before going back to work. */
const CROSS_MS = 8_000;

function inTurn(lines: readonly string[], ms: number, everyMs: number): string {
  return lines[Math.max(0, Math.floor(ms / everyMs)) % lines.length];
}

export function seekingLine(waitedMs: number): Line {
  return { mood: "seeking", words: `Looking for a rival ${inTurn(HAUNTS, waitedMs, 6_000)}…` };
}

/** What the rival has to say at `now`, `sinceMs` into the duel. */
export function rivalLine(rival: Pick<DuelPlayer, "liveProgress">, now: number, sinceMs: number): Line {
  const p = rival.liveProgress;
  if (!p) return { mood: "writing", words: inTurn(WRITING, sinceMs, 20_000) };
  if (p.phase === "queued" || p.phase === "compiling") return { mood: "posting", words: "Off goes my answer!" };
  if (p.phase === "running") return { mood: "racing", words: `${p.passed}/${p.total}`, race: p };

  const score = `${p.passed}/${p.total}`;
  if (p.total > 0 && p.passed === p.total) return { mood: "proud", words: `Ha! Passed ${score}!` };
  if (now - p.updatedAt > CROSS_MS) {
    return { mood: "writing", words: p.verdict === "CompileError" ? "Fixing my grammar…" : `At it again… passed ${score}` };
  }
  if (p.verdict === "CompileError") return { mood: "cross", words: "Blast! It did not compile" };
  if (p.verdict === "JudgeError") return { mood: "cross", words: "The judge lost my paper!" };
  if (p.passed === 0) return { mood: "cross", words: `Drat! Passed ${score}` };
  return { mood: "cross", words: `${p.passed / p.total >= 0.8 ? "So close!" : "Bother!"} Passed ${score}` };
}
