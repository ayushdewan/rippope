import { DAY, HOUR, MINUTE, RateLimiter, SECOND } from "@convex-dev/rate-limiter";
import { ConvexError } from "convex/values";
import { components } from "../_generated/api";
import type { MutationCtx } from "../_generated/server";
import { LIMITS } from "./protocol";

const perMinute = (rate: number) => ({ kind: "token bucket", rate, period: MINUTE, capacity: rate }) as const;
/** Days begin at midnight UTC, for everyone at once. */
const perDay = (rate: number) => ({ kind: "fixed window", rate, period: DAY, start: 0 }) as const;

const limiter = new RateLimiter(components.rateLimiter, {
  anonRun: perMinute(LIMITS.anonRunsPerMin),
  linkedRun: perMinute(LIMITS.linkedRunsPerMin),
  matchRun: perMinute(LIMITS.matchRunsPerMin),
  anonDay: perDay(LIMITS.anonRunsPerDay),
  linkedDay: perDay(LIMITS.linkedRunsPerDay),
  appDay: perDay(LIMITS.appRunsPerDay),
});

/** How long `ms` is, rounded up so that nobody comes back too early. */
export function waitText(ms: number): string {
  const [size, unit] = ms > 90 * MINUTE ? [HOUR, "hour"] : ms > 90 * SECOND ? [MINUTE, "minute"] : [SECOND, "second"];
  const n = Math.max(1, Math.ceil(ms / size));
  return `${n} ${unit}${n === 1 ? "" : "s"}`;
}

/**
 * Counts a run against every limit it falls under, or refuses it with a text for the player. Every run starts a sandbox
 * that costs money, so this comes before anything else that a run sets off. A refusal takes back what was counted, as
 * the whole mutation is undone.
 */
export async function spendRunTx(
  ctx: MutationCtx,
  { ownerId, isAnonymous, inMatch }: { ownerId: string; isAnonymous: boolean; inMatch: boolean },
): Promise<void> {
  const minute = await limiter.limit(ctx, inMatch ? "matchRun" : isAnonymous ? "anonRun" : "linkedRun", { key: ownerId });
  if (!minute.ok) {
    throw new ConvexError(`That was a lot of runs in a short time. Try again in ${waitText(minute.retryAfter)}.`);
  }

  const account = await limiter.limit(ctx, isAnonymous ? "anonDay" : "linkedDay", { key: ownerId });
  if (!account.ok) {
    const most = isAnonymous ? LIMITS.anonRunsPerDay : LIMITS.linkedRunsPerDay;
    throw new ConvexError(
      `You have used your ${most} runs for today. You can run code again in ${waitText(account.retryAfter)}.`,
    );
  }

  const app = await limiter.limit(ctx, "appDay");
  if (!app.ok) {
    throw new ConvexError(
      `All players together have used up the runs for today. You can run code again in ${waitText(app.retryAfter)}.`,
    );
  }
}
