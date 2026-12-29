import { calculateRateLimit, type RateLimitArgs } from "@convex-dev/rate-limiter";
import { ConvexError } from "convex/values";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { MutationCtx } from "../_generated/server";
import { LIMITS } from "./protocol";
import { spendRunTx, waitText } from "./runLimits";

const HOUR = 60 * 60 * 1000;

/** Keeps count the way the component of the rate limiter does. */
function counter() {
  const rows = new Map<string, { value: number; ts: number }>();
  const ctx = {
    runMutation: async (_: unknown, { name, key, config }: RateLimitArgs) => {
      const { value, ts, retryAfter } = calculateRateLimit(rows.get(`${name} ${key}`) ?? null, config, Date.now(), 1);
      if (retryAfter) return { ok: false, retryAfter };
      rows.set(`${name} ${key}`, { value, ts });
      return { ok: true };
    },
  } as unknown as MutationCtx;

  /** Starts a run, and gives the text of the refusal if there is one. */
  return async (ownerId: string, more: { isAnonymous?: boolean; inMatch?: boolean } = {}) => {
    try {
      await spendRunTx(ctx, { ownerId, isAnonymous: false, inMatch: false, ...more });
      return null;
    } catch (err) {
      expect(err).toBeInstanceOf(ConvexError);
      return (err as ConvexError<string>).data;
    }
  };
}

/** As many runs as asked for, slow enough for the limits per minute. */
async function spread(run: ReturnType<typeof counter>, ownerId: string, times: number, isAnonymous = false) {
  for (let i = 0; i < times; i++) {
    vi.advanceTimersByTime(isAnonymous ? 6_000 : 1_500);
    expect(await run(ownerId, { isAnonymous })).toBeNull();
  }
}

beforeEach(() => {
  vi.useFakeTimers({ now: Date.UTC(2027, 0, 5, 1) });
});

afterEach(() => {
  vi.useRealTimers();
});

describe("the limits on runs", () => {
  it("stop an account that ran too often in a minute, with a text and not an object", async () => {
    const run = counter();
    for (let i = 0; i < LIMITS.linkedRunsPerMin; i++) expect(await run("ann")).toBeNull();
    expect(await run("ann")).toBe("That was a lot of runs in a short time. Try again in 2 seconds.");
    expect(await run("bob")).toBeNull();
  });

  it("stop an account that used up its day, and nobody else, until midnight UTC", async () => {
    const run = counter();
    await spread(run, "ann", LIMITS.linkedRunsPerDay);
    vi.setSystemTime(Date.UTC(2027, 0, 5, 18, 30));
    const refusal = `You have used your ${LIMITS.linkedRunsPerDay} runs for today. You can run code again in 6 hours.`;
    expect(await run("ann")).toBe(refusal);
    // A duel is no way around it.
    expect(await run("ann", { inMatch: true })).toBe(refusal);
    expect(await run("bob")).toBeNull();
    vi.setSystemTime(Date.UTC(2027, 0, 5, 23, 59, 59));
    expect(await run("ann")).toContain("in 1 second.");
    vi.setSystemTime(Date.UTC(2027, 0, 6));
    expect(await run("ann")).toBeNull();
  });

  it("give a guest fewer runs a day", async () => {
    const run = counter();
    await spread(run, "guest", LIMITS.anonRunsPerDay, true);
    vi.advanceTimersByTime(HOUR);
    expect(await run("guest", { isAnonymous: true })).toContain(`your ${LIMITS.anonRunsPerDay} runs for today`);
  });

  it("stop everyone once the whole app used up its day, new accounts too", async () => {
    const run = counter();
    for (let i = 0; i < LIMITS.appRunsPerDay; i++) expect(await run(`player ${i}`)).toBeNull();
    expect(await run("someone new")).toBe(
      "All players together have used up the runs for today. You can run code again in 23 hours.",
    );
    vi.setSystemTime(Date.UTC(2027, 0, 6));
    expect(await run("someone new")).toBeNull();
  });
});

describe("the time to wait", () => {
  it("is never too short", () => {
    expect([1, 1_001, 90_000, 90_001, 90 * 60_000, 90 * 60_000 + 1, 24 * HOUR].map(waitText)).toEqual([
      "1 second", "2 seconds", "90 seconds", "2 minutes", "90 minutes", "2 hours", "24 hours",
    ]);
  });
});
