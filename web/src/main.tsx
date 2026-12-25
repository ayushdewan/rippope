import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { ConvexReactClient } from "convex/react";
import { ConvexAuthProvider } from "@convex-dev/auth/react";
import { api } from "../../convex/_generated/api";
import { App } from "./App";
import "./styles.css";

function resolveConvexUrls(): { convexUrl: string; siteUrl: string } {
  const convexUrl = import.meta.env.VITE_CONVEX_URL || "http://127.0.0.1:3210";
  const explicitSite = import.meta.env.VITE_CONVEX_SITE_URL;
  if (explicitSite) {
    return { convexUrl, siteUrl: explicitSite };
  }
  if (convexUrl.includes(".convex.cloud")) {
    return { convexUrl, siteUrl: convexUrl.replace(".convex.cloud", ".convex.site") };
  }
  if (convexUrl.includes(":3210")) {
    return { convexUrl, siteUrl: convexUrl.replace(":3210", ":3211") };
  }
  return { convexUrl, siteUrl: convexUrl };
}

const { convexUrl, siteUrl } = resolveConvexUrls();
const convex = new ConvexReactClient(convexUrl);

const rootEl = document.getElementById("root");
if (!rootEl) {
  throw new Error("Missing #root mount element");
}

createRoot(rootEl).render(
  <StrictMode>
    <ConvexAuthProvider
      client={convex}
      api={{
        refreshSession: api.auth.refreshSession,
        signOut: api.auth.signOut,
        isAuthenticated: api.auth.isAuthenticated,
      }}
    >
      <App siteUrl={siteUrl} />
    </ConvexAuthProvider>
  </StrictMode>,
);
