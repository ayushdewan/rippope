import { v } from "convex/values";
import { components } from "./_generated/api";
import { internalMutation, query } from "./_generated/server";
import { getAuthUserId } from "@convex-dev/auth/server";

import { LIMITS } from "./lib/protocol";

const vUsernamePasswordMethod = v.object({
  name: v.literal("usernamePassword"),
  profile: v.object({}),
});

export const createUserPassword = internalMutation({
  args: { method: vUsernamePasswordMethod },
  returns: v.id("users"),
  handler: async (ctx) => {
    const now = Date.now();
    return await ctx.db.insert("users", {
      isAnonymous: false,
      createdAt: now,
      lastSeenAt: now,
    });
  },
});

export const onSignInPassword = internalMutation({
  args: {
    method: vUsernamePasswordMethod,
    userId: v.id("users"),
  },
  returns: v.null(),
  handler: async (ctx, { userId }) => {
    const now = Date.now();
    const user = await ctx.db.get(userId);
    if (user) {
      const username = await ctx.runQuery(components.authUsername.public.getUsername, { userId });
      await ctx.db.patch(userId, {
        lastSeenAt: now,
        username: username ?? user.username,
        displayName: username ?? user.displayName,
      });
    }
    return null;
  },
});

export const current = query({
  args: {},
  handler: async (ctx) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) return null;
    const user = await ctx.db.get(userId);
    if (!user) return null;
    const username =
      user.username ??
      (await ctx.runQuery(components.authUsername.public.getUsername, { userId })) ??
      undefined;
    return {
      userId,
      username: username ?? null,
      displayName: user.displayName ?? username ?? "Artificer",
      isAnonymous: user.isAnonymous,
      rating: user.rating ?? LIMITS.defaultEloRating,
      wins: user.wins ?? 0,
      losses: user.losses ?? 0,
      draws: user.draws ?? 0,
    };
  },
});
