import { ConvexError, v } from "convex/values";
import { Presence } from "@convex-dev/presence";
import { getAuthUserId } from "@convex-dev/auth/server";
import { components } from "./_generated/api";
import { mutation, query } from "./_generated/server";
import { LIMITS } from "./lib/protocol";

export const presence = new Presence(components.presence);

export const heartbeat = mutation({
  args: {
    roomId: v.string(),
    sessionId: v.string(),
    interval: v.number(),
  },
  handler: async (ctx, { roomId, sessionId, interval }) => {
    const userId = await getAuthUserId(ctx);
    if (!userId) throw new ConvexError("UNAUTHENTICATED");

    if (roomId.startsWith("match:")) {
      const matchId = ctx.db.normalizeId("matches", roomId.slice("match:".length));
      if (!matchId) throw new ConvexError("INVALID_MATCH_ROOM");
      const participant = await ctx.db
        .query("matchParticipants")
        .withIndex("by_match_user", (q) => q.eq("matchId", matchId).eq("userId", userId))
        .unique();
      if (!participant) throw new ConvexError("NOT_IN_MATCH");
      // Nobody gets to stay longer than others without a word.
      interval = Math.min(interval, LIMITS.matchPresenceBeatMs);
    }

    return await presence.heartbeat(ctx, roomId, userId, sessionId, interval);
  },
});

export const list = query({
  args: { roomToken: v.string() },
  handler: async (ctx, { roomToken }) => {
    return await presence.list(ctx, roomToken);
  },
});

export const disconnect = mutation({
  args: { sessionToken: v.string() },
  handler: async (ctx, { sessionToken }) => {
    return await presence.disconnect(ctx, sessionToken);
  },
});
