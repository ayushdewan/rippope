import { useEffect, type ReactNode } from "react";
import { clockText, useNow } from "./clock";
import { Duellist, HorseRace } from "./Duellist";
import { rivalLine, seekingLine, type Line } from "./lines";
import { PocketWatch } from "./PocketWatch";
import { sideOf, type Side } from "./sides";
import type { DuelControls, DuelPlayer } from "./useDuel";
import "./duelBar.css";

/** What the rival is doing, in plain words. */
export function progressText(player: DuelPlayer): string {
  const p = player.liveProgress;
  if (!p) return "writing code";
  if (p.phase === "queued" || p.phase === "compiling") return "submitting";
  if (p.phase === "running") return `${p.passed}/${p.total} tests`;
  return p.verdict === "CompileError" ? "did not compile" : `passed ${p.passed}/${p.total}`;
}

/** The figure and its bubble. The bubble pops up anew with every new `mood`, and whenever the words change. */
function Speaker({ line, side, children }: { readonly line: Line; readonly side: Side | "nobody"; readonly children: ReactNode }) {
  return (
    <>
      <Duellist key={line.mood} mood={line.mood} side={side} />
      <span key={line.race ? "race" : `${line.mood} ${line.words}`} className="bubble" data-mood={line.mood} data-side={side}>
        {children}
      </span>
    </>
  );
}

/** The search or the duel under way, in the middle of the top bar, so that the amphitheatre need not stay open. */
export function DuelBar({ duel, onOpenArena }: { readonly duel: DuelControls; readonly onOpenArena: () => void }) {
  const { state } = duel;
  const status = state.kind === "match" ? state.match.status : null;
  const fighting = status === "active" || status === "settling";
  const now = useNow(state.kind === "searching" || fighting);

  // The page may be behind others when a rival is found, or leaves.
  const called = status === "countdown" || fighting;
  const gone = state.kind === "match" && status === "active" && state.rivalLosesAt !== null ? state.rival.displayName : null;
  useEffect(() => {
    document.title = gone ? `${gone} left · rippope` : called ? "Duel! · rippope" : "rippope";
  }, [called, gone]);

  if (state.kind === "searching") {
    const waited = Math.max(0, now - state.since);
    const line = seekingLine(waited);
    return (
      <div id="duel-bar">
        <Speaker line={line} side="nobody">
          {line.words} <b className="bubble-count">{clockText(waited)}</b>
        </Speaker>
        <button type="button" className="bar-btn" onClick={duel.cancel}>
          Cancel
        </button>
      </div>
    );
  }
  if (state.kind !== "match" || !fighting) return null;

  const { match, rival, rivalLosesAt } = state;
  const side = sideOf(rival);
  const left = status === "settling" ? 0 : Math.max(0, (match.endsAt ?? now) - now);
  let line: Line;
  let words: ReactNode;
  if (gone && rivalLosesAt !== null) {
    line = { mood: "gone", words: "gone" };
    words = (
      <span role="status">
        <b>{gone}</b> left in a hurry! You win in{" "}
        <b className="bubble-count" aria-hidden="true">
          {clockText(rivalLosesAt - now)}
        </b>
      </span>
    );
  } else if (status === "settling") {
    line = { mood: "waiting", words: "The judges are conferring…" };
    words = line.words;
  } else {
    line = rivalLine(rival, now, now - (match.startedAt ?? now));
    words = (
      <>
        <b>{rival.displayName}</b>
        {line.race ? <HorseRace {...line.race} side={side} /> : null}
        <span className={line.race ? "bubble-count" : undefined}>{line.words}</span>
      </>
    );
  }
  return (
    <div id="duel-bar">
      <span className="duel-time" data-late={left < 60_000}>
        <PocketWatch leftMs={left} totalMs={match.durationMs} />
        <span className="duel-clock">{clockText(left)}</span>
      </span>
      <Speaker line={line} side={side}>
        {words}
      </Speaker>
      <button type="button" className="bar-btn" onClick={onOpenArena}>
        Duel
      </button>
    </div>
  );
}
