import { useEffect, useRef, type RefObject } from "react";
import { useConvex } from "convex/react";
import { CloudBridge, type SyncState } from "../bridge/cloudBridge";
import { mountRippopeHost } from "../engine/host";

interface RippopeStageProps {
  readonly siteUrl: string;
  readonly isAuthenticated: boolean;
  readonly tokenRef: RefObject<string | null>;
  readonly overlayOpenRef: RefObject<boolean>;
  readonly onRequireAuth: () => void;
  readonly onSyncStateChange: (state: SyncState) => void;
}

export function RippopeStage({
  siteUrl,
  isAuthenticated,
  tokenRef,
  overlayOpenRef,
  onRequireAuth,
  onSyncStateChange,
}: RippopeStageProps) {
  const convex = useConvex();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const keysRef = useRef<HTMLTextAreaElement | null>(null);
  const wordRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const keys = keysRef.current;
    if (!canvas || !keys) return;

    const bridge = new CloudBridge({
      convex,
      siteUrl,
      isAuthenticated,
      getAccessToken: () => tokenRef.current,
      onRequireAuth,
      onSyncStateChange,
    });

    const mounted = mountRippopeHost({
      canvas,
      keys,
      word: wordRef.current,
      bridge,
      isOverlayOpen: () => overlayOpenRef.current,
    });

    return () => {
      mounted.unmount();
    };
  }, [convex, siteUrl, isAuthenticated, tokenRef, overlayOpenRef, onRequireAuth, onSyncStateChange]);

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
