import { useCallback, useEffect, useRef, useState } from "react";
import { useConvex, useMutation, useQuery } from "convex/react";
import type { FunctionReturnType } from "convex/server";
import { ConvexError } from "convex/values";
import { api } from "../../../convex/_generated/api";
import type { Id } from "../../../convex/_generated/dataModel";
import type { ActiveDuel } from "../bridge/cloudBridge";

export type MatchView = NonNullable<FunctionReturnType<typeof api.matches.watchMatch>>;
export type DuelPlayer = MatchView["participants"][number];

export type DuelState =
  | { readonly kind: "idle" }
  | { readonly kind: "searching"; readonly since: number }
  | {
      readonly kind: "match";
      readonly match: MatchView;
      readonly me: DuelPlayer;
      readonly rival: DuelPlayer;
      /** Set while the rival has left: when that loses them the duel. */
      readonly rivalLosesAt: number | null;
    };

export interface DuelControls {
  readonly state: DuelState;
  /** The match to be fought in the app right now. */
  readonly active: ActiveDuel | null;
  readonly trouble: string | null;
  readonly seek: () => void;
  readonly cancel: () => void;
  readonly forfeit: () => void;
  /** Puts a match that is over away. */
  readonly dismiss: () => void;
}

const MIN_BEAT_MS = 5_000;
/** A rival who only reloads the page is back within this time, or nearly. */
const AWAY_NOTICE_MS = 2_500;

function messageOf(err: unknown): string {
  if (err instanceof ConvexError) return String(err.data);
  return "The amphitheatre could not be reached. Try again in a moment.";
}

/**
 * Lets the rival know that this page is there, and when it is closed or the player signs out. A hidden tab still counts:
 * looking something up is not leaving.
 */
function usePresenceInMatch(roomId: string | null, beatMs: number) {
  const convex = useConvex();
  useEffect(() => {
    if (!roomId) return;
    const sessionId = crypto.randomUUID();
    let token: string | null = null;
    let over = false;
    const beat = async () => {
      try {
        const answer = await convex.mutation(api.presence.heartbeat, { roomId, sessionId, interval: beatMs });
        token = answer.sessionToken;
        if (over) void convex.mutation(api.presence.disconnect, { sessionToken: token });
      } catch {
        // The next one may get through.
      }
    };
    // A page that is going away can only send a beacon.
    const leave = () => {
      if (!token) return;
      const body = JSON.stringify({ path: "presence:disconnect", args: { sessionToken: token }, format: "json" });
      navigator.sendBeacon(`${convex.url}/api/mutation`, new Blob([body], { type: "application/json" }));
    };
    const comeBack = (e: PageTransitionEvent) => {
      if (e.persisted) void beat();
    };
    void beat();
    const timer = setInterval(() => void beat(), beatMs);
    addEventListener("pagehide", leave);
    addEventListener("pageshow", comeBack);
    return () => {
      over = true;
      clearInterval(timer);
      removeEventListener("pagehide", leave);
      removeEventListener("pageshow", comeBack);
      if (token) void convex.mutation(api.presence.disconnect, { sessionToken: token });
    };
  }, [convex, roomId, beatMs]);
}

/** When the rival loses for having left, or null while they are there. Claims the duel when that time has come. */
function useRivalLosesAt(matchId: Id<"matches"> | null): number | null {
  const gone = useQuery(api.matches.watchRival, matchId ? { matchId } : "skip");
  const claim = useMutation(api.matches.claimAbandoned);
  const [noticed, setNoticed] = useState(false);
  const since = gone?.awaySince ?? null;
  const losesAt = gone?.losesAt ?? null;

  useEffect(() => {
    setNoticed(false);
    if (since === null) return;
    const notice = setTimeout(() => setNoticed(true), Math.max(0, since + AWAY_NOTICE_MS - Date.now()));
    return () => clearTimeout(notice);
  }, [since]);

  useEffect(() => {
    if (!matchId || losesAt === null) return;
    let over = false;
    let next: ReturnType<typeof setTimeout>;
    const ask = async () => {
      let wait: number | null = MIN_BEAT_MS;
      try {
        wait = (await claim({ matchId })).askAgainInMs;
      } catch {
        // Asked again below.
      }
      if (!over && wait !== null) next = setTimeout(() => void ask(), Math.max(wait, 500));
    };
    next = setTimeout(() => void ask(), Math.max(0, losesAt - Date.now()));
    return () => {
      over = true;
      clearTimeout(next);
    };
  }, [matchId, losesAt, claim]);

  return noticed ? losesAt : null;
}

/** Finds a rival for a duel and follows the match, wherever it was started: a reload or another tab picks it up. */
export function useDuel(userId: Id<"users"> | null): DuelControls {
  const live = useQuery(api.matches.watchActiveMatch, userId ? {} : "skip");
  const enqueue = useMutation(api.matches.enqueueRanked);
  const cancelQueue = useMutation(api.matches.cancelRankedQueue);
  const forfeitMatch = useMutation(api.matches.forfeitMatch);
  const leaveRoom = useMutation(api.matches.leaveWaitingRoom);

  // A match that is over is no longer live, but its result stays until it is put away.
  const [matchId, setMatchId] = useState<Id<"matches"> | null>(null);
  const [trouble, setTrouble] = useState<string | null>(null);
  // Only the tab that asked for a rival keeps asking, and gives up when it is closed.
  const [seeking, setSeeking] = useState(false);
  const seekingRef = useRef(false);
  seekingRef.current = seeking;

  useEffect(() => {
    setMatchId(null);
    setSeeking(false);
    setTrouble(null);
  }, [userId]);

  const liveMatchId = live?.kind === "match" ? live.matchId : null;
  useEffect(() => {
    if (liveMatchId) {
      setMatchId(liveMatchId);
      setSeeking(false);
      setTrouble(null);
    }
  }, [liveMatchId]);

  useEffect(() => {
    if (!seeking) return;
    let over = false;
    let next: ReturnType<typeof setTimeout> | undefined;
    const ask = async () => {
      try {
        const answer = await enqueue({ format: "duel" });
        if (!over && answer.status === "searching") {
          // A backend from before `askAgainInMs` must not be asked without pause.
          next = setTimeout(() => void ask(), Math.max(answer.askAgainInMs || 0, MIN_BEAT_MS));
        }
      } catch (err) {
        if (over) return;
        setSeeking(false);
        setTrouble(messageOf(err));
      }
    };
    void ask();
    return () => {
      over = true;
      clearTimeout(next);
    };
  }, [seeking, enqueue]);

  useEffect(() => {
    const leave = () => {
      if (seekingRef.current) {
        void cancelQueue({});
        setSeeking(false);
      }
    };
    addEventListener("pagehide", leave);
    return () => removeEventListener("pagehide", leave);
  }, [cancelQueue]);

  const match = useQuery(api.matches.watchMatch, userId && matchId ? { matchId } : "skip");
  const me = match?.participants.find((p) => p.userId === userId);
  const rival = match?.participants.find((p) => p.userId !== userId);

  const isOn = match?.status === "countdown" || match?.status === "active" || match?.status === "settling";
  usePresenceInMatch(match && isOn ? match.presenceRoomId : null, match?.presenceBeatMs ?? 30_000);
  const rivalLosesAt = useRivalLosesAt(match?.status === "active" ? match.matchId : null);

  let state: DuelState = { kind: "idle" };
  if (match && me && rival) {
    state = { kind: "match", match, me, rival, rivalLosesAt };
  } else if (seeking || (live?.kind === "queue" && live.expiresAt > Date.now())) {
    state = { kind: "searching", since: live?.kind === "queue" ? live.enqueuedAt : Date.now() };
  }

  const fought = match && (match.status === "active" || match.status === "settling") ? match.problems[0] : undefined;
  const active = match && fought ? { matchId: match.matchId, problemId: fought.problemId } : null;

  const seek = useCallback(() => {
    setMatchId(null);
    setTrouble(null);
    setSeeking(true);
  }, []);

  const cancel = useCallback(() => {
    setSeeking(false);
    cancelQueue({}).catch((err) => setTrouble(messageOf(err)));
  }, [cancelQueue]);

  const status = match?.status;
  const forfeit = useCallback(() => {
    if (!matchId) return;
    const leave = status === "countdown" ? leaveRoom : forfeitMatch;
    leave({ matchId }).catch((err) => setTrouble(messageOf(err)));
  }, [matchId, status, leaveRoom, forfeitMatch]);

  const dismiss = useCallback(() => setMatchId(null), []);

  return { state, active, trouble, seek, cancel, forfeit, dismiss };
}
