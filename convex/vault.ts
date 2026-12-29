import { ConvexError, v } from "convex/values";
import { paginationOptsValidator } from "convex/server";
import { getAuthUserId } from "@convex-dev/auth/server";
import type { Id } from "./_generated/dataModel";
import { internalMutation, mutation, query, type MutationCtx } from "./_generated/server";
import {
  LIMITS,
  parseClientSessionId,
  parseVaultKey,
  sha256Hex,
  utf8ByteLength,
  type ClientSessionId,
  type ParsedVaultKey,
} from "./lib/protocol";
import { mergeCustomCasesJson, mergeProgressSave } from "./lib/vaultCodec";

type VaultAnswer = { ok: true; serverSeq: number; mergedText?: string } | { ok: false; trouble: string };

async function applyVaultWrite(
  ctx: MutationCtx,
  args: {
    ownerId: Id<"users">;
    parsedKey: ParsedVaultKey;
    text: string;
    clientSessionId: ClientSessionId;
    clientRev: number;
    baseServerSeq: number;
  },
): Promise<VaultAnswer> {
  const bytes = utf8ByteLength(args.text);
  if (bytes > LIMITS.maxVaultInlineBytes) {
    return { ok: false, trouble: `Vault entry exceeds ${LIMITS.maxVaultInlineBytes} bytes` };
  }

  const existing = await ctx.db
    .query("vaultEntries")
    .withIndex("by_owner_key", (q) => q.eq("ownerId", args.ownerId).eq("key", args.parsedKey.raw))
    .unique();

  if (
    existing &&
    existing.lastClientSessionId === args.clientSessionId &&
    existing.lastClientRev >= args.clientRev
  ) {
    return { ok: true, serverSeq: existing.serverSeq };
  }

  let finalText = args.text;
  let didMerge = false;
  if (existing && existing.payload.kind === "inline" && args.baseServerSeq < existing.serverSeq) {
    if (args.parsedKey.kind === "progress") {
      const merged = mergeProgressSave(existing.payload.text, args.text, "same_user_concurrent");
      if (!merged.ok) {
        return {
          ok: false,
          trouble:
            merged.reason === "version_too_new"
              ? "Cloud progress was written by a newer version of rippope"
              : "Could not merge progress file",
        };
      }
      finalText = merged.text;
      didMerge = finalText !== args.text;
    } else if (args.parsedKey.kind === "cases") {
      finalText = mergeCustomCasesJson(existing.payload.text, args.text);
      didMerge = finalText !== args.text;
    }
  }

  const contentHash = await sha256Hex(finalText);
  const now = Date.now();
  const nextSeq = (existing?.serverSeq ?? 0) + 1;

  if (existing) {
    await ctx.db.patch(existing._id, {
      payload: { kind: "inline", text: finalText },
      serverSeq: nextSeq,
      lastClientSessionId: args.clientSessionId,
      lastClientRev: args.clientRev,
      contentHash,
      updatedAt: now,
    });
  } else {
    await ctx.db.insert("vaultEntries", {
      ownerId: args.ownerId,
      key: args.parsedKey.raw,
      payload: { kind: "inline", text: finalText },
      serverSeq: nextSeq,
      lastClientSessionId: args.clientSessionId,
      lastClientRev: args.clientRev,
      contentHash,
      updatedAt: now,
    });
  }

  const owner = await ctx.db.get(args.ownerId);
  if (owner && now - owner.lastSeenAt > 60 * 60 * 1000) {
    await ctx.db.patch(args.ownerId, { lastSeenAt: now });
  }

  return didMerge
    ? { ok: true, serverSeq: nextSeq, mergedText: finalText }
    : { ok: true, serverSeq: nextSeq };
}

export const snapshotPage = query({
  args: { paginationOpts: paginationOptsValidator },
  handler: async (ctx, { paginationOpts }) => {
    const ownerId = await getAuthUserId(ctx);
    if (!ownerId) throw new ConvexError("UNAUTHENTICATED");

    const page = await ctx.db
      .query("vaultEntries")
      .withIndex("by_owner", (q) => q.eq("ownerId", ownerId))
      .paginate(paginationOpts);

    const entries = await Promise.all(
      page.page.map(async (row) => {
        if (row.payload.kind === "inline") {
          return {
            key: row.key,
            serverSeq: row.serverSeq,
            payload: { kind: "inline" as const, text: row.payload.text },
          };
        }
        const url = await ctx.storage.getUrl(row.payload.storageId);
        return {
          key: row.key,
          serverSeq: row.serverSeq,
          payload: {
            kind: "url" as const,
            url: url ?? "",
            byteLength: row.payload.byteLength,
          },
        };
      }),
    );

    return {
      entries,
      continueCursor: page.continueCursor,
      isDone: page.isDone,
    };
  },
});

export const put = mutation({
  args: {
    key: v.string(),
    text: v.string(),
    clientSessionId: v.string(),
    clientRev: v.number(),
    baseServerSeq: v.number(),
  },
  handler: async (ctx, args) => {
    const ownerId = await getAuthUserId(ctx);
    if (!ownerId) throw new ConvexError("UNAUTHENTICATED");

    const parsedKey = parseVaultKey(args.key);
    if (!parsedKey.ok) return { ok: false as const, trouble: parsedKey.reason };
    const parsedSession = parseClientSessionId(args.clientSessionId);
    if (!parsedSession.ok) return { ok: false as const, trouble: parsedSession.reason };

    return await applyVaultWrite(ctx, {
      ownerId,
      parsedKey: parsedKey.value,
      text: args.text,
      clientSessionId: parsedSession.value,
      clientRev: args.clientRev,
      baseServerSeq: args.baseServerSeq,
    });
  },
});

export const importLegacy = mutation({
  args: {
    clientSessionId: v.string(),
    entries: v.array(v.object({ key: v.string(), text: v.string() })),
  },
  handler: async (ctx, args) => {
    const ownerId = await getAuthUserId(ctx);
    if (!ownerId) throw new ConvexError("UNAUTHENTICATED");

    const parsedSession = parseClientSessionId(args.clientSessionId);
    if (!parsedSession.ok) throw new ConvexError(parsedSession.reason);

    let imported = 0;
    const now = Date.now();
    for (const item of args.entries) {
      const parsedKey = parseVaultKey(item.key);
      if (!parsedKey.ok) continue;
      if (utf8ByteLength(item.text) > LIMITS.maxVaultInlineBytes) continue;

      const existing = await ctx.db
        .query("vaultEntries")
        .withIndex("by_owner_key", (q) => q.eq("ownerId", ownerId).eq("key", parsedKey.value.raw))
        .unique();

      if (!existing) {
        const contentHash = await sha256Hex(item.text);
        await ctx.db.insert("vaultEntries", {
          ownerId,
          key: parsedKey.value.raw,
          payload: { kind: "inline", text: item.text },
          serverSeq: 1,
          lastClientSessionId: parsedSession.value,
          lastClientRev: 0,
          contentHash,
          updatedAt: now,
        });
        imported += 1;
      } else if (existing.payload.kind === "inline" && parsedKey.value.kind === "progress") {
        const merged = mergeProgressSave(existing.payload.text, item.text, "link_anonymous_to_account");
        if (merged.ok && merged.text !== existing.payload.text) {
          const contentHash = await sha256Hex(merged.text);
          await ctx.db.patch(existing._id, {
            payload: { kind: "inline", text: merged.text },
            serverSeq: existing.serverSeq + 1,
            contentHash,
            updatedAt: now,
          });
          imported += 1;
        }
      } else if (existing.payload.kind === "inline" && parsedKey.value.kind === "cases") {
        const merged = mergeCustomCasesJson(existing.payload.text, item.text);
        if (merged !== existing.payload.text) {
          const contentHash = await sha256Hex(merged);
          await ctx.db.patch(existing._id, {
            payload: { kind: "inline", text: merged },
            serverSeq: existing.serverSeq + 1,
            contentHash,
            updatedAt: now,
          });
          imported += 1;
        }
      }
    }
    return { imported };
  },
});

/** Writes what a page sends as it is hidden or closed. It may well live on, so it gets an answer for every parcel. */
export const flushBatch = internalMutation({
  args: {
    rawOwnerId: v.string(),
    clientSessionId: v.string(),
    parcels: v.array(
      v.object({
        key: v.string(),
        text: v.string(),
        clientRev: v.number(),
        baseServerSeq: v.number(),
      }),
    ),
  },
  handler: async (ctx, args): Promise<{ results: VaultAnswer[] }> => {
    const ownerId = ctx.db.normalizeId("users", args.rawOwnerId);
    if (!ownerId) return { results: [] };
    const parsedSession = parseClientSessionId(args.clientSessionId);
    if (!parsedSession.ok) return { results: [] };

    const results: VaultAnswer[] = [];
    for (const p of args.parcels) {
      const parsedKey = parseVaultKey(p.key);
      if (!parsedKey.ok) {
        results.push({ ok: false, trouble: parsedKey.reason });
        continue;
      }
      const res = await applyVaultWrite(ctx, {
        ownerId,
        parsedKey: parsedKey.value,
        text: p.text,
        clientSessionId: parsedSession.value,
        clientRev: p.clientRev,
        baseServerSeq: p.baseServerSeq,
      });
      results.push(res);
    }
    return { results };
  },
});
