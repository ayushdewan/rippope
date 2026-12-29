import { describe, expect, it, vi } from "vitest";
import type { Doc, Id } from "../_generated/dataModel";
import type { MutationCtx } from "../_generated/server";
import { cancelInFlightMatchJobs, cancelMatchTimer } from "./matchSettlement";

const TIMER = "timer" as Id<"_scheduled_functions">;

describe("the timer of a match", () => {
  async function cancelled(state: string): Promise<boolean> {
    const cancel = vi.fn();
    const ctx = { db: { system: { get: async () => ({ state: { kind: state } }) } }, scheduler: { cancel } };
    await cancelMatchTimer(ctx as unknown as MutationCtx, TIMER);
    return cancel.mock.calls.length > 0;
  }

  it("is stopped while it waits", async () => {
    expect(await cancelled("pending")).toBe(true);
  });

  // Convex throws "A mutation cannot cancel itself", and then a duel whose time runs out would never end.
  it("does not stop itself when it goes off", async () => {
    expect(await cancelled("inProgress")).toBe(false);
  });
});

describe("runs that are still going when a match ends", () => {
  it("are called off, and whoever waits for them is told", async () => {
    const job = { _id: "job", lastSeq: 4 } as Doc<"executionJobs">;
    const winner = { _id: "winner", lastSeq: 9 } as Doc<"executionJobs">;
    const insert = vi.fn();
    const patch = vi.fn();
    let asked = 0;
    const ctx = {
      db: {
        insert,
        patch,
        query: () => ({ withIndex: () => ({ collect: async () => (asked++ === 0 ? [] : [job, winner]) }) }),
      },
      scheduler: { runAfter: vi.fn() },
    };
    await cancelInFlightMatchJobs(ctx as unknown as MutationCtx, "match" as Id<"matches">, winner._id);
    expect(insert).toHaveBeenCalledExactlyOnceWith(
      "executionSteps",
      expect.objectContaining({ jobId: "job", seq: 5, event: { kind: "trouble", message: expect.any(String) } }),
    );
    expect(patch).toHaveBeenCalledExactlyOnceWith("job", expect.objectContaining({ status: "cancelled", lastSeq: 5 }));
  });
});
