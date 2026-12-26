import type { SyncState } from "../bridge/cloudBridge";

interface AccountBarProps {
  readonly isAuthenticated: boolean;
  readonly isLoading: boolean;
  readonly displayName: string | null;
  readonly syncState: SyncState;
  readonly onOpenAuth: (mode: "signin" | "signup") => void;
  readonly onSignOut: () => void;
}

const SYNC_LABELS: Record<SyncState, string> = {
  local: "Local only",
  syncing: "Syncing vault…",
  saved: "Cloud vault synced",
  offline: "Offline (local mirror)",
};

export function AccountBar({
  isAuthenticated,
  isLoading,
  displayName,
  syncState,
  onOpenAuth,
  onSignOut,
}: AccountBarProps) {
  return (
    <header id="account-bar">
      <div className="account-bar-left">
        <span className="brand-mark">rippope</span>
        <span className="sync-pill" data-state={syncState}>
          {SYNC_LABELS[syncState]}
        </span>
      </div>
      <div className="account-bar-right">
        {isLoading ? (
          <span>Connecting…</span>
        ) : isAuthenticated ? (
          <>
            <span className="account-name">{displayName ?? "Artificer"}</span>
            <button type="button" className="bar-btn" onClick={onSignOut}>
              Sign out
            </button>
          </>
        ) : (
          <>
            <button type="button" className="bar-btn" onClick={() => onOpenAuth("signin")}>
              Sign in
            </button>
            <button
              type="button"
              className="bar-btn bar-btn-primary"
              onClick={() => onOpenAuth("signup")}
            >
              Create account
            </button>
          </>
        )}
      </div>
    </header>
  );
}
