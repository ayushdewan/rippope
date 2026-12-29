import { components } from "../_generated/api";
import type { Doc } from "../_generated/dataModel";
import type { QueryCtx } from "../_generated/server";

const NAMELESS = "Artificer";

/** The name an account signs in with. The user's own row only has it from the second sign-in on. */
export async function usernameOf(ctx: QueryCtx, user: Doc<"users">): Promise<string | null> {
  return (
    user.username ?? (await ctx.runQuery(components.authUsername.public.getUsername, { userId: user._id })) ?? null
  );
}

/** The name to show others for a user, who may be gone by now. */
export async function displayNameOf(ctx: QueryCtx, user: Doc<"users"> | null): Promise<string> {
  if (!user) return NAMELESS;
  return user.displayName ?? (await usernameOf(ctx, user)) ?? NAMELESS;
}
