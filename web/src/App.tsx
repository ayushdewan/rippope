import { useCallback, useEffect, useRef, useState } from "react";
import { useConvexAuth, useQuery } from "convex/react";
import { useAuthActions, useAuthToken } from "@convex-dev/auth/react";
import { api } from "../../convex/_generated/api";
import type { SyncState } from "./bridge/cloudBridge";
import { AccountBar } from "./components/AccountBar";
import { AuthModal } from "./components/AuthModal";
import { RippopeStage } from "./components/RippopeStage";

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

  const tokenRef = useRef<string | null>(authToken);
  tokenRef.current = authToken;

  const overlayOpenRef = useRef<boolean>(false);
  overlayOpenRef.current = authModal !== null;

  useEffect(() => {
    if (authModal === null) {
      const keys = document.getElementById("keys");
      if (keys instanceof HTMLTextAreaElement) {
        keys.focus({ preventScroll: true });
      }
    }
  }, [authModal]);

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

      {canMountStage ? (
        <RippopeStage
          key={sessionKey}
          siteUrl={siteUrl}
          isAuthenticated={isAuthenticated}
          tokenRef={tokenRef}
          overlayOpenRef={overlayOpenRef}
          onRequireAuth={handleRequireAuth}
          onSyncStateChange={setSyncState}
        />
      ) : (
        <div id="word" role="status">
          Connecting to cloud vault…
        </div>
      )}

      {authModal !== null ? (
        <AuthModal initialMode={authModal} onClose={handleCloseAuth} />
      ) : null}
    </>
  );
}
