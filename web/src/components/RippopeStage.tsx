import { useEffect, useRef, type RefObject } from "react";
import { useConvex } from "convex/react";
import { CloudBridge, type ActiveDuel, type SyncState } from "../bridge/cloudBridge";
import { setNight } from "../duel/night";
import { mountRippopeHost } from "../engine/host";

interface RippopeStageProps {
  readonly siteUrl: string;
  readonly accountId: string | null;
  readonly tokenRef: RefObject<string | null>;
  readonly overlayOpenRef: RefObject<boolean>;
  readonly duel: ActiveDuel | null;
  readonly onRequireAuth: () => void;
  readonly onOpenArena: () => void;
  readonly onSyncStateChange: (state: SyncState) => void;
}

export function RippopeStage({
  siteUrl,
  accountId,
  tokenRef,
  overlayOpenRef,
  duel,
  onRequireAuth,
  onOpenArena,
  onSyncStateChange,
}: RippopeStageProps) {
  const convex = useConvex();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const keysRef = useRef<HTMLTextAreaElement | null>(null);
  const wordRef = useRef<HTMLDivElement | null>(null);
  const bridgeRef = useRef<CloudBridge | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const keys = keysRef.current;
    if (!canvas || !keys) return;

    const bridge = new CloudBridge({
      convex,
      siteUrl,
      accountId,
      getAccessToken: () => tokenRef.current,
      onRequireAuth,
      onOpenArena,
      onSyncStateChange,
    });
    bridgeRef.current = bridge;

    const mounted = mountRippopeHost({
      canvas,
      keys,
      word: wordRef.current,
      bridge,
      isOverlayOpen: () => overlayOpenRef.current,
      onNight: setNight,
    });

    return () => {
      bridgeRef.current = null;
      mounted.unmount();
    };
  }, [convex, siteUrl, accountId, tokenRef, overlayOpenRef, onRequireAuth, onOpenArena, onSyncStateChange]);

  // Runs after the bridge above is there, also when that was made anew.
  const matchId = duel?.matchId ?? null;
  const problemId = duel?.problemId ?? null;
  useEffect(() => {
    bridgeRef.current?.setDuel(matchId && problemId ? { matchId, problemId } : null);
  }, [convex, accountId, matchId, problemId]);

  return (
    <>
      <canvas id="stage" ref={canvasRef} />
      <textarea
        id="keys"
        ref={keysRef}
        aria-label="Code editor"
        autoCapitalize="off"
        autoComplete="off"
        autoCorrect="off"
        spellCheck={false}
      />
      <div id="word" ref={wordRef} role="status">
        Lighting the torches…
      </div>
    </>
  );
}
