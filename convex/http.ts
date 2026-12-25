import { httpRouter } from "convex/server";
import { httpAction } from "./_generated/server";
import { components, internal } from "./_generated/api";

const http = httpRouter();

function corsHeaders(req: Request): Record<string, string> {
  const origin = req.headers.get("Origin") ?? "*";
  return {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Content-Type",
    "Access-Control-Max-Age": "86400",
  };
}

http.route({
  path: "/vault/flush",
  method: "OPTIONS",
  handler: httpAction(async (_ctx, req) => {
    return new Response(null, { status: 204, headers: corsHeaders(req) });
  }),
});

http.route({
  path: "/vault/flush",
  method: "POST",
  handler: httpAction(async (ctx, req) => {
    const headers = corsHeaders(req);
    const identity = await ctx.auth.getUserIdentity();
    if (!identity) {
      return new Response(JSON.stringify({ error: "UNAUTHENTICATED" }), {
        status: 401,
        headers: { ...headers, "Content-Type": "application/json" },
      });
    }
    const session = await ctx.runQuery(components.auth.public.getSession, {
      sessionId: identity.subject,
    });
    if (!session) {
      return new Response(JSON.stringify({ error: "UNAUTHENTICATED" }), {
        status: 401,
        headers: { ...headers, "Content-Type": "application/json" },
      });
    }
    const rawOwnerId = session.userId;

    const raw = await req.text();
    if (new TextEncoder().encode(raw).byteLength > 64 * 1024) {
      return new Response(JSON.stringify({ error: "PAYLOAD_TOO_LARGE" }), {
        status: 413,
        headers: { ...headers, "Content-Type": "application/json" },
      });
    }

    let body: unknown;
    try {
      body = JSON.parse(raw);
    } catch {
      return new Response(JSON.stringify({ error: "INVALID_JSON" }), {
        status: 400,
        headers: { ...headers, "Content-Type": "application/json" },
      });
    }

    if (!body || typeof body !== "object") {
      return new Response(JSON.stringify({ error: "INVALID_BODY" }), {
        status: 400,
        headers: { ...headers, "Content-Type": "application/json" },
      });
    }

    const obj = body as Record<string, unknown>;
    const clientSessionId = typeof obj.clientSessionId === "string" ? obj.clientSessionId : "";
    const parcels = Array.isArray(obj.parcels) ? obj.parcels : [];
    const validParcels: Array<{
      key: string;
      text: string;
      clientRev: number;
      baseServerSeq: number;
    }> = [];
    for (const item of parcels) {
      if (!item || typeof item !== "object") continue;
      const p = item as Record<string, unknown>;
      if (
        typeof p.key === "string" &&
        typeof p.text === "string" &&
        typeof p.clientRev === "number" &&
        typeof p.baseServerSeq === "number"
      ) {
        validParcels.push({
          key: p.key,
          text: p.text,
          clientRev: p.clientRev,
          baseServerSeq: p.baseServerSeq,
        });
      }
    }

    const result = await ctx.runMutation(internal.vault.flushBatch, {
      rawOwnerId,
      clientSessionId,
      parcels: validParcels,
    });

    return new Response(JSON.stringify(result), {
      status: 200,
      headers: { ...headers, "Content-Type": "application/json" },
    });
  }),
});

export default http;
