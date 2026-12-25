import { useEffect, useState, type FormEvent } from "react";
import { DEFAULT_MIN_PASSWORD_LENGTH } from "@convex-dev/auth/methods/username-password";
import {
  useSignInWithUsernamePassword,
  useSignUpWithUsernamePassword,
} from "@convex-dev/auth/methods/username-password/react";
import { api } from "../../../convex/_generated/api";

interface AuthModalProps {
  readonly initialMode: "signin" | "signup";
  readonly onClose: () => void;
}

export function AuthModal({ initialMode, onClose }: AuthModalProps) {
  const [mode, setMode] = useState<"signin" | "signup">(initialMode);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { signIn, pending: signingIn } = useSignInWithUsernamePassword(api.auth);
  const { signUp, pending: signingUp } = useSignUpWithUsernamePassword(api.auth);
  const pending = signingIn || signingUp;

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (mode === "signup") {
      const result = await signUp({ username, password });
      if (result.status === "complete") {
        onClose();
        return;
      }
      switch (result.userError.error) {
        case "USERNAME_TAKEN":
          setError("That username is already taken.");
          return;
        case "USERNAME_TOO_SHORT":
          setError(`Username must be at least ${result.userError.minimumLength} characters.`);
          return;
        case "USERNAME_TOO_LONG":
          setError(`Username must be at most ${result.userError.maximumLength} characters.`);
          return;
        case "USERNAME_HAS_SURROUNDING_WHITESPACE":
          setError("Username cannot start or end with whitespace.");
          return;
        case "USERNAME_HAS_INVALID_CHARACTERS":
          setError("Username contains characters that are not allowed.");
          return;
        case "PASSWORD_TOO_SHORT":
          setError(`Password must be at least ${result.userError.minimumLength} characters.`);
          return;
        case "PASSWORD_TOO_LONG":
          setError(`Password must be at most ${result.userError.maximumLength} characters.`);
          return;
        case "PASSWORD_HAS_SURROUNDING_WHITESPACE":
          setError("Password cannot start or end with whitespace.");
          return;
        case "PASSWORD_TOO_COMMON":
          setError("This password is too common. Choose a different one.");
          return;
        case "OTHER_ERROR":
          setError("Could not create account. Please try again.");
          return;
        default: {
          const _exhaustive: never = result.userError;
          void _exhaustive;
          setError("Could not create account. Please try again.");
        }
      }
    } else {
      const result = await signIn({ username, password });
      if (result.status === "complete") {
        onClose();
        return;
      }
      switch (result.userError.error) {
        case "USER_NOT_FOUND":
          setError("No account exists with that username.");
          return;
        case "INVALID_CREDENTIALS":
          setError("Incorrect username or password.");
          return;
        case "PASSWORD_TOO_SHORT":
          setError(`Password must be at least ${result.userError.minimumLength} characters.`);
          return;
        case "PASSWORD_TOO_LONG":
          setError(`Password must be at most ${result.userError.maximumLength} characters.`);
          return;
        case "PASSWORD_HAS_SURROUNDING_WHITESPACE":
          setError("Password cannot start or end with whitespace.");
          return;
        case "RATE_LIMITED":
          setError(
            `Too many attempts. Try again in ${Math.ceil(result.userError.retryAfterMs / 1000)}s.`,
          );
          return;
        case "OTHER_ERROR":
          setError("Could not sign in. Please try again.");
          return;
        default: {
          const _exhaustive: never = result.userError;
          void _exhaustive;
          setError("Could not sign in. Please try again.");
        }
      }
    }
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Account sign in"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="auth-modal">
        <div className="auth-modal-header">
          <h2>{mode === "signup" ? "Create cloud account" : "Sign in to rippope"}</h2>
          <button type="button" className="auth-close" aria-label="Close" onClick={onClose}>
            ×
          </button>
        </div>

        <div className="auth-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            className="auth-tab"
            aria-selected={mode === "signin"}
            onClick={() => {
              setMode("signin");
              setError(null);
            }}
          >
            Sign in
          </button>
          <button
            type="button"
            role="tab"
            className="auth-tab"
            aria-selected={mode === "signup"}
            onClick={() => {
              setMode("signup");
              setError(null);
            }}
          >
            Create account
          </button>
        </div>

        <form className="auth-form" onSubmit={handleSubmit}>
          <p className="auth-hint">
            Sync your drafts and progress across devices and run C++20, Python 3, Rust, and Blood
            in cloud sandboxes. Local drafts merge automatically when you sign in.
          </p>

          <label className="auth-field" htmlFor="rippope-username">
            Username
            <input
              id="rippope-username"
              name="username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              autoFocus
              required
              disabled={pending}
            />
          </label>

          <label className="auth-field" htmlFor="rippope-password">
            Password
            <input
              id="rippope-password"
              name="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={mode === "signup" ? "new-password" : "current-password"}
              minLength={mode === "signup" ? DEFAULT_MIN_PASSWORD_LENGTH : undefined}
              required
              disabled={pending}
            />
          </label>

          {error ? (
            <p className="auth-error" role="alert">
              {error}
            </p>
          ) : null}

          <button type="submit" className="auth-submit" disabled={pending}>
            {pending
              ? mode === "signup"
                ? "Creating account…"
                : "Signing in…"
              : mode === "signup"
                ? "Create account"
                : "Sign in"}
          </button>
        </form>
      </div>
    </div>
  );
}
