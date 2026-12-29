import { useCallback, useEffect, useRef, useState } from "react";
import { useConvexAuth, useQuery } from "convex/react";
import { useAuthActions, useAuthToken } from "@convex-dev/auth/react";
import { api } from "../../convex/_generated/api";
import type { SyncState } from "./bridge/cloudBridge";
import { AccountBar } from "./components/AccountBar";
import { AuthModal } from "./components/AuthModal";
import { RippopeStage } from "./components/RippopeStage";
import { ArenaPanel } from "./duel/ArenaPanel";
import { DuelBar } from "./duel/DuelBar";
import { useDuel } from "./duel/useDuel";

interface AppProps {
  readonly siteUrl: string;
}

export function App({ siteUrl }: AppProps) {
  const { isAuthenticated, isLoading } = useConvexAuth();
  const { signOut } = useAuthActions();
  const authToken = useAuthToken();
  const currentUser = useQuery(api.users.current, isAuthenticated ? {} : "skip");

  const [authModal, setAuthModal] = useState<"signin" | "signup" | null>(null);
  const [syncState, setSyncState] = useState<SyncState>("local");
  const [arenaOpen, setArenaOpen] = useState(false);
  const duel = useDuel(currentUser?.userId ?? null);

  const tokenRef = useRef<string | null>(authToken);
  tokenRef.current = authToken;

  const overlayOpenRef = useRef<boolean>(false);
  const overlayOpen = authModal !== null || arenaOpen;
  overlayOpenRef.current = overlayOpen;

  useEffect(() => {
    if (!overlayOpen) {
      const keys = document.getElementById("keys");
      if (keys instanceof HTMLTextAreaElement) {
        keys.focus({ preventScroll: true });
      }
    }
  }, [overlayOpen]);

  const match = duel.state.kind === "match" ? duel.state.match : null;
  const matchStatus = match?.status ?? null;
  const solvedIt = match?.finishReason === "solved" && match.winnerId === currentUser?.userId;
  useEffect(() => {
    if (matchStatus === "countdown" || matchStatus === "aborted") {
      setArenaOpen(true);
    } else if (matchStatus === "active") {
      setArenaOpen(false);
    } else if (matchStatus === "finished") {
      // The winner sees the last tests pass first.
      const shown = setTimeout(() => setArenaOpen(true), solvedIt ? 2500 : 0);
      return () => clearTimeout(shown);
    }
  }, [matchStatus, solvedIt]);

  const handleOpenArena = useCallback(() => {
    setArenaOpen(true);
  }, []);

  const isOver = matchStatus === "finished" || matchStatus === "aborted";
  const { dismiss } = duel;
  const handleCloseArena = useCallback(() => {
    setArenaOpen(false);
    if (isOver) dismiss();
  }, [isOver, dismiss]);

  const handleOpenAuth = useCallback((mode: "signin" | "signup") => {
    setAuthModal(mode);
  }, []);

  const handleRequireAuth = useCallback(() => {
    setAuthModal("signin");
  }, []);

  const handleCloseAuth = useCallback(() => {
    setAuthModal(null);
  }, []);

  const handleSignOut = useCallback(() => {
    void signOut();
  }, [signOut]);

  const sessionKey = isLoading
    ? "loading"
    : isAuthenticated
      ? `user:${currentUser?.userId ?? "pending"}`
      : "guest";

  const canMountStage = !isLoading && (!isAuthenticated || currentUser !== undefined);

  return (
    <>
      <AccountBar
        isAuthenticated={isAuthenticated}
        isLoading={isLoading}
        displayName={currentUser?.displayName ?? currentUser?.username ?? null}
        syncState={syncState}
        onOpenAuth={handleOpenAuth}
        onSignOut={handleSignOut}
      />
      <DuelBar duel={duel} onOpenArena={handleOpenArena} />

      {canMountStage ? (
        <RippopeStage
          key={sessionKey}
          siteUrl={siteUrl}
          accountId={isAuthenticated ? (currentUser?.userId ?? null) : null}
          tokenRef={tokenRef}
          overlayOpenRef={overlayOpenRef}
          duel={duel.active}
          onRequireAuth={handleRequireAuth}
          onOpenArena={handleOpenArena}
          onSyncStateChange={setSyncState}
        />
      ) : (
        <div id="word" role="status">
          Connecting to cloud vault…
        </div>
      )}

      {arenaOpen ? (
        <ArenaPanel
          duel={duel}
          player={currentUser ?? null}
          covered={authModal !== null}
          onSignIn={handleRequireAuth}
          onClose={handleCloseArena}
        />
      ) : null}

      {authModal !== null ? (
        <AuthModal initialMode={authModal} onClose={handleCloseAuth} />
      ) : null}
    </>
  );
}
