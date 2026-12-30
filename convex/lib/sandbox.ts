import { Daytona } from "@daytona/convex";
import { components } from "../_generated/api";
import type { ActionCtx } from "../_generated/server";
import type { LangId } from "./protocol";
import { DEBUG_HELPERS_BY_LANG, RUNNER_PY } from "./sandboxAssets.generated";

const daytona = new Daytona(components.daytona);

// Passed to @daytona/convex `image` (`FROM ${image}`), which Daytona caches by Dockerfile hash (~1s warm boot).
const DEFAULT_TOOLCHAIN_IMAGE = [
  "debian:trixie-slim",
  "ENV DEBIAN_FRONTEND=noninteractive RUSTUP_HOME=/usr/local/rustup CARGO_HOME=/usr/local/cargo BLOOD_HOME=/opt/blood BLOOD_CC=/usr/bin/clang PATH=/usr/local/cargo/bin:/opt/blood/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
  "RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl clang g++ libclang1 libclang-dev lld python3 util-linux && rm -rf /var/lib/apt/lists/*",
  "RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable --no-modify-path && chmod -R a+rX /usr/local/rustup /usr/local/cargo",
  "RUN curl -fsSL -o /tmp/blood-install.sh https://github.com/anomalyco/blood/raw/v0.0.19/tools/install/install.sh && sh /tmp/blood-install.sh --version 0.0.19 --root /opt/blood && rm -f /tmp/blood-install.sh && chmod -R a+rX /opt/blood",
].join("\n");

export interface SandboxManifest {
  readonly jobId: string;
  readonly kind: "judge" | "trace";
  readonly lang: LangId;
  readonly source: string;
  readonly inputs: readonly string[];
  readonly timeLimitMs: number;
  readonly testBudgetMs: number;
  readonly memoryLimitMb: number;
  readonly maxStdoutBytes: number;
  readonly maxTraceBytes: number;
}

export type SandboxRawEvent =
  | { readonly seq: number; readonly kind: "built"; readonly ok: boolean; readonly log: string; readonly ms: number }
  | {
      readonly seq: number;
      readonly kind: "ran";
      readonly caseIndex: number;
      readonly stdoutBytes: number;
      readonly stdoutPath: string | null;
      readonly outputTruncated: boolean;
      readonly stderr: string;
      readonly exitCode: number;
      readonly timedOut: boolean;
      /** It was cut short, or not run at all, as all tests together had used up their time. */
      readonly overBudget: boolean;
      readonly elapsedMs: number;
      readonly cpuMs: number;
      readonly peakKb: number;
    }
  | {
      readonly seq: number;
      readonly kind: "traced";
      readonly trouble: string;
      readonly log: string;
      readonly outputBytes: number;
      readonly outputPath: string | null;
      readonly traceBytes: number;
      readonly tracePath: string | null;
    }
  | { readonly seq: number; readonly kind: "trouble"; readonly message: string }
  | { readonly seq: number; readonly kind: "done" };

export async function createAndLaunchSandbox(
  ctx: ActionCtx,
  args: { ownerId: string; image?: string; manifest: SandboxManifest },
): Promise<{ sandboxId: string; execId: string }> {
  const created = await daytona.createSandbox(ctx, {
    ...(args.image
      ? { snapshot: args.image }
      : { image: DEFAULT_TOOLCHAIN_IMAGE, waitTimeoutMs: 120_000 }),
    autoStopInterval: 2,
    autoDeleteInterval: 2,
    userKey: args.ownerId,
  });

  const jobDir = `/tmp/rippope/${args.manifest.jobId}`;
  const traceHelpers =
    args.manifest.kind === "trace" ? DEBUG_HELPERS_BY_LANG[args.manifest.lang] : [];
  const mkdirCmd =
    traceHelpers.length > 0
      ? `mkdir -p ${jobDir}/debug && chmod 700 ${jobDir} && : > ${jobDir}/events.ndjson`
      : `mkdir -p ${jobDir} && chmod 700 ${jobDir} && : > ${jobDir}/events.ndjson`;

  await daytona.run(ctx, {
    sandboxId: created.sandboxId,
    command: mkdirCmd,
    timeoutSeconds: 15,
  });

  const uploads: Array<Promise<unknown>> = [
    daytona.writeFile(ctx, {
      sandboxId: created.sandboxId,
      path: `${jobDir}/job.json`,
      content: JSON.stringify(args.manifest),
    }),
    daytona.writeFile(ctx, {
      sandboxId: created.sandboxId,
      path: `${jobDir}/runner.py`,
      content: RUNNER_PY,
    }),
    ...traceHelpers.map((helper) =>
      daytona.writeFile(ctx, {
        sandboxId: created.sandboxId,
        path: `${jobDir}/debug/${helper.name}`,
        content: helper.content,
      }),
    ),
  ];
  await Promise.all(uploads);

  const { executionId } = await daytona.runBackground(ctx, {
    sandboxId: created.sandboxId,
    command: `python3 ${jobDir}/runner.py ${jobDir}`,
    minPollMs: 250,
    maxPollMs: 5_000,
  });

  return { sandboxId: created.sandboxId, execId: executionId };
}

export async function readSandboxEvents(
  ctx: ActionCtx,
  args: { sandboxId: string; jobId: string; execId: string; fromByteOffset: number },
): Promise<{ events: SandboxRawEvent[]; nextByteOffset: number; exited: boolean }> {
  const eventsPath = `/tmp/rippope/${args.jobId}/events.ndjson`;
  const text = await daytona.readFile(ctx, { sandboxId: args.sandboxId, path: eventsPath });

  const encoder = new TextEncoder();
  const decoder = new TextDecoder();
  const fullBytes = encoder.encode(text);
  const events: SandboxRawEvent[] = [];
  let nextByteOffset = args.fromByteOffset;

  if (fullBytes.byteLength > args.fromByteOffset) {
    const slice = fullBytes.subarray(args.fromByteOffset);
    const lastNewline = slice.lastIndexOf(10);
    if (lastNewline >= 0) {
      const completeChunk = decoder.decode(slice.subarray(0, lastNewline));
      nextByteOffset = args.fromByteOffset + lastNewline + 1;
      for (const line of completeChunk.split("\n")) {
        const trimmed = line.trim();
        if (!trimmed) continue;
        events.push(JSON.parse(trimmed) as SandboxRawEvent);
      }
    }
  }

  const execRow = await daytona.getExecution(ctx, { executionId: args.execId });
  const exited =
    execRow !== null &&
    (execRow.status === "completed" ||
      execRow.status === "failed" ||
      execRow.status === "cancelled");

  return { events, nextByteOffset, exited };
}

export async function readSandboxFileText(
  ctx: ActionCtx,
  sandboxId: string,
  path: string,
): Promise<string> {
  return await daytona.readFile(ctx, { sandboxId, path });
}

export async function readSandboxFileBytes(
  ctx: ActionCtx,
  sandboxId: string,
  path: string,
): Promise<ArrayBuffer> {
  return await daytona.readFileBytes(ctx, { sandboxId, path });
}

export async function destroySandbox(
  ctx: ActionCtx,
  sandboxId: string,
  execId?: string,
): Promise<void> {
  if (execId) {
    try {
      await daytona.cancelExecution(ctx, { executionId: execId });
    } catch {
      // already finished
    }
  }
  await daytona.deleteSandbox(ctx, { sandboxId });
}

export { daytona };
