import { internal } from "../_generated/api";
import type { Doc } from "../_generated/dataModel";
import type { MutationCtx } from "../_generated/server";

/**
 * Calls off a job that is queued or running. `why` is told to the page that still waits for it: without a last step it
 * would wait forever.
 */
export async function cancelJobTx(ctx: MutationCtx, job: Doc<"executionJobs">, why?: string): Promise<void> {
  let lastSeq = job.lastSeq;
  if (why !== undefined) {
    lastSeq += 1;
    await ctx.db.insert("executionSteps", {
      jobId: job._id,
      seq: lastSeq,
      event: { kind: "trouble", message: why },
      createdAt: Date.now(),
    });
  }
  await ctx.db.patch(job._id, { status: "cancelled", cancelRequested: true, lastSeq });
  if (job.sandboxId) {
    await ctx.scheduler.runAfter(0, internal.execution.teardownSandbox, {
      sandboxId: job.sandboxId,
      execId: job.daytonaExecId,
    });
  }
}
