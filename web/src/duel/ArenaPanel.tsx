import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import anchors from "../../../resources/3d/arena_anchors.json";
import { clockText, useNow } from "./clock";
import { progressText } from "./DuelBar";
import { useNight } from "./night";
import { sideOf } from "./sides";
import type { DuelControls, DuelPlayer, MatchView } from "./useDuel";
import "./duel.css";

interface ArenaPanelProps {
  readonly duel: DuelControls;
  readonly player: {
    readonly displayName: string;
    readonly rating: number;
    readonly wins: number;
    readonly losses: number;
    readonly draws: number;
  } | null;
  /** Something else is open on top. */
  readonly covered: boolean;
  readonly onSignIn: () => void;
  readonly onClose: () => void;
}

/** Puts something at a named place of the picture, see `docs/duel_arena.md`. */
function at(place: keyof typeof anchors.places): CSSProperties {
  const [u, v] = anchors.places[place];
  return { left: `${u * 100}%`, top: `${v * 100}%` };
}

function reasonText(match: MatchView, won: boolean, rival: DuelPlayer): string {
  switch (match.finishReason) {
    case "forfeit":
      return won ? `${rival.displayName} gave up.` : "You gave up.";
    case "abandoned":
      return won ? `${rival.displayName} left the duel.` : "You were gone for too long.";
    case "timeout":
      return "Time ran out with nobody through every test.";
    default:
      return won ? "You passed every test first." : `${rival.displayName} passed every test first.`;
  }
}

function ratingText(me: DuelPlayer): string {
  if (me.ratingAfter === null) return "";
  const change = me.ratingAfter - me.ratingBefore;
  return `Rating ${me.ratingAfter} (${change < 0 ? "−" : "+"}${Math.abs(change)})`;
}

/** The duelling amphitheatre: finds a rival, counts down, and shows how the duel stands and how it ended. */
export function ArenaPanel({ duel, player, covered, onSignIn, onClose }: ArenaPanelProps) {
  const { state } = duel;
  const match = state.kind === "match" ? state.match : null;
  const status = match?.status ?? null;
  const now = useNow(state.kind === "searching" || status === "countdown" || status === "active");
  const night = useNight();
  const [sure, setSure] = useState(false);

  useEffect(() => setSure(false), [status]);

  useEffect(() => {
    if (covered) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [covered, onClose]);

  // The keyboard follows what there is to do.
  const mainRef = useRef<HTMLButtonElement | null>(null);
  const step = status ?? state.kind;
  const signedIn = player !== null;
  useEffect(() => {
    if (!covered) mainRef.current?.focus({ preventScroll: true });
  }, [step, signedIn, covered]);

  let title = "Royal Duelling Amphitheatre";
  let text: ReactNode = "Two players, one problem, fifteen minutes. The first to pass every test wins.";
  let main: { label: string; act: () => void } | null = null;
  let other: { label: string; act: () => void } | null = null;

  if (!player) {
    main = { label: "Sign in to duel", act: onSignIn };
  } else if (state.kind === "idle") {
    main = { label: "Find a rival", act: duel.seek };
    text = (
      <>
        {text} Your rival is someone else who is waiting for one.
        <br />
        Rating {player.rating} · {player.wins} won · {player.losses} lost · {player.draws} drawn
      </>
    );
  } else if (state.kind === "searching") {
    title = `Looking for a rival… ${clockText(now - state.since)}`;
    text = "You can close this and go on practising. The duel opens as soon as someone takes it up.";
    main = { label: "Keep practising", act: onClose };
    other = { label: "Leave the queue", act: duel.cancel };
  } else {
    const { me, rival } = state;
    const problem = state.match.problems[0];
    const forfeit = sure
      ? { label: "Give up and lose", act: duel.forfeit }
      : { label: "Give up", act: () => setSure(true) };
    switch (state.match.status) {
      case "waiting":
      case "countdown":
        title = `Your rival is ${rival.displayName}`;
        text = "Both of you get the same problem and start from an empty page.";
        other = { label: "Withdraw", act: duel.forfeit };
        break;
      case "active":
        title = problem ? problem.title : "The duel is on";
        text =
          state.rivalLosesAt !== null
            ? `${rival.displayName} left. You win in ${clockText(state.rivalLosesAt - now)} unless they come back.`
            : `${rival.displayName}: ${progressText(rival)}`;
        main = { label: "Back to the code", act: onClose };
        other = forfeit;
        break;
      case "settling":
        title = "Time!";
        text = "What was handed in before the bell is still being judged.";
        break;
      case "finished": {
        const won = state.match.winnerId === me.userId;
        title = state.match.winnerId === null ? "A draw" : won ? "Victory!" : "Defeat";
        text = (
          <>
            {reasonText(state.match, won, rival)}
            <br />
            {[problem?.title, ratingText(me)].filter(Boolean).join(" · ")}
          </>
        );
        main = { label: "Find another rival", act: duel.seek };
        other = { label: "Close", act: onClose };
        break;
      }
      case "aborted":
        title = "The duel was called off";
        text = "Someone withdrew before it began. Nobody's rating changes.";
        main = { label: "Find another rival", act: duel.seek };
        other = { label: "Close", act: onClose };
        break;
    }
  }

  const starts = (match?.countdownStartedAt ?? now) + (match?.countdownMs ?? 0);
  const count = Math.min(Math.ceil((match?.countdownMs ?? 0) / 1000), Math.max(1, Math.ceil((starts - now) / 1000)));
  // The board shows the time left, and in the end how long it took.
  const shown =
    status === "active"
      ? (match?.endsAt ?? now) - now
      : status === "finished"
        ? (match?.finishedAt ?? 0) - (match?.startedAt ?? match?.finishedAt ?? 0)
        : 0;

  return (
    <div className="arena-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <section className="arena" role="dialog" aria-modal="true" aria-labelledby="arena-title">
        <div className="arena-picture" style={{ "--night": night } as CSSProperties}>
          <div className="arena-hours">
            {night < 1 ? <img src="art/cutaway_arena.webp" alt="" draggable={false} /> : null}
            {night > 0 ? <img className="by-night" src="art/cutaway_arena_night.webp" alt="" draggable={false} /> : null}
          </div>
          {match && status !== "aborted" ? (
            <div className="arena-board">
              <strong>{status === "countdown" ? "–:––" : clockText(shown)}</strong>
              {match.participants.map((p) => (
                <span key={p.userId} className="arena-lane" data-side={sideOf(p)}>
                  <i style={{ width: `${p.liveProgress?.total ? (100 * p.liveProgress.passed) / p.liveProgress.total : 0}%` }} />
                </span>
              ))}
            </div>
          ) : null}
          {match?.participants.map((p) => (
            <span key={p.userId} className="arena-name" data-side={sideOf(p)}>
              {p.displayName}
              <small>{p.ratingBefore}</small>
            </span>
          ))}
          {status === "countdown" ? (
            <span key={count} className="arena-count" style={at("umpire")}>
              {count}
            </span>
          ) : null}
          {state.kind === "searching" && player ? (
            <span className="arena-name" data-side="waiting" style={at("waiting_bench")}>
              {player.displayName}
              <small>waiting</small>
            </span>
          ) : null}
        </div>
        <div className="arena-foot">
          <div className="arena-words">
            <h2 id="arena-title">{title}</h2>
            <p>{text}</p>
            {duel.trouble ? <p className="auth-error" role="alert">{duel.trouble}</p> : null}
          </div>
          <div className="arena-buttons">
            {main ? (
              <button type="button" className="auth-submit" ref={mainRef} onClick={main.act}>
                {main.label}
              </button>
            ) : null}
            {other ? (
              <button type="button" className="arena-other" onClick={other.act}>
                {other.label}
              </button>
            ) : null}
          </div>
        </div>
        <button type="button" className="auth-close arena-close" aria-label="Close" onClick={onClose}>
          ×
        </button>
      </section>
    </div>
  );
}
