import { useEffect } from "react";
import { clockText, useNow } from "./clock";
import type { DuelControls, DuelPlayer } from "./useDuel";
import "./duel.css";

/** What the rival is doing, in a few words. */
export function progressText(player: DuelPlayer): string {
  const p = player.liveProgress;
  if (!p) return "writing code";
  if (p.phase === "queued" || p.phase === "compiling") return "submitting";
  if (p.phase === "running") return `${p.passed}/${p.total} tests`;
  return p.verdict === "CompileError" ? "did not compile" : `passed ${p.passed}/${p.total}`;
}

/** The search or the duel under way, in the middle of the top bar, so that the amphitheatre need not stay open. */
export function DuelBar({ duel, onOpenArena }: { readonly duel: DuelControls; readonly onOpenArena: () => void }) {
  const { state } = duel;
  const status = state.kind === "match" ? state.match.status : null;
  const fighting = status === "active" || status === "settling";
  const now = useNow(state.kind === "searching" || fighting);

  // The page may be behind others when a rival is found.
  const called = status === "countdown" || fighting;
  useEffect(() => {
    document.title = called ? "Duel! · rippope" : "rippope";
  }, [called]);

  if (state.kind === "searching") {
    return (
      <div id="duel-bar" role="status">
        <span>Looking for a rival… {clockText(now - state.since)}</span>
        <button type="button" className="bar-btn" onClick={duel.cancel}>
          Cancel
        </button>
      </div>
    );
  }
  if (state.kind === "match" && fighting) {
    const left = status === "settling" ? 0 : (state.match.endsAt ?? now) - now;
    return (
      <div id="duel-bar">
        <span className="duel-clock" data-late={left < 60_000}>
          {clockText(left)}
        </span>
        <span>
          {state.rival.displayName}: {progressText(state.rival)}
        </span>
        <button type="button" className="bar-btn" onClick={onOpenArena}>
          Duel
        </button>
      </div>
    );
  }
  return null;
}
