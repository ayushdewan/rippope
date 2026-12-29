import type { ConvexReactClient } from "convex/react";
import { ConvexError } from "convex/values";
import { api } from "../../../convex/_generated/api";
import type { Id } from "../../../convex/_generated/dataModel";
import { isCode, keepBoth, Shelf } from "./shelf";

const KEEPALIVE_CHUNK_BYTES = 48 * 1024;

export type WireJobKind = "judge_official" | "judge_custom" | "trace";
export type WireLangId = "cpp" | "python" | "blood" | "rust";

export interface WireJob {
  readonly kind: WireJobKind;
  readonly run: number;
  readonly lang: WireLangId;
  readonly problem_id: string;
  readonly source: string;
  readonly custom_cases?: Array<{ label: string; input: string; expected: string }>;
  readonly trace_input?: string;
  readonly limit_ms?: number;
  readonly memory_limit_mb?: number;
  /** The duel it counts in, or empty. */
  readonly match_id?: string;
}

/** The duel that is on. */
export interface ActiveDuel {
  readonly matchId: Id<"matches">;
  readonly problemId: string;
}

export interface KeptAck {
  readonly key: string;
  readonly rev: number;
  readonly trouble: string;
}

export interface BridgeCallbacks {
  onKept: (ack: KeptAck) => void;
  onJudged: (answer: unknown) => void;
  onTraced: (answer: unknown) => void;
  onNote: (msg: string) => void;
  onDuel: (duel: { match_id: string; problem_id: string }) => void;
}

export interface CloudBridgeOptions {
  readonly convex: ConvexReactClient;
  readonly siteUrl: string;
  /** Whose vault this is, or null for a guest. */
  readonly accountId: string | null;
  readonly getAccessToken: () => string | null;
  readonly onRequireAuth: () => void;
  readonly onOpenArena: () => void;
  readonly onSyncStateChange?: (state: SyncState) => void;
}

export type SyncState = "local" | "syncing" | "saved" | "offline";

interface Parcel {
  readonly key: string;
  readonly text: string;
  readonly clientRev: number;
  readonly baseServerSeq: number;
}

type VaultAnswer =
  | { readonly ok: true; readonly serverSeq: number; readonly mergedText?: string }
  | { readonly ok: false; readonly trouble: string };

function makeClientSessionId(): string {
  const raw =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID().replaceAll("-", "")
      : `${Date.now().toString(36)}${Math.random().toString(36).slice(2)}`;
  return `web_${raw.slice(0, 24)}`;
}

function utf8Bytes(text: string): number {
  return new TextEncoder().encode(text).byteLength;
}

interface ActiveWatch {
  jobId: Id<"executionJobs">;
  run: number;
  isTrace: boolean;
  unsubscribe: () => void;
  lastDeliveredSeq: number;
  drainChain: Promise<void>;
  closed: boolean;
}

export class CloudBridge {
  private readonly convex: ConvexReactClient;
  private readonly siteUrl: string;
  private readonly isAuthenticated: boolean;
  private readonly shelf: Shelf;
  private readonly getAccessToken: () => string | null;
  private readonly onRequireAuth: () => void;
  readonly openArena: () => void;
  private readonly onSyncStateChange?: (state: SyncState) => void;
  private readonly clientSessionId: string;

  private cache = new Map<string, string>();
  private serverSeqs = new Map<string, number>();
  private callbacks: BridgeCallbacks | null = null;
  private flushingLeave = false;
  private leaveQueue: Parcel[] = [];
  /** The last revision that was saved of each text. */
  private newestRevs = new Map<string, number>();
  private activeJudge: ActiveWatch | null = null;
  private activeTrace: ActiveWatch | null = null;
  private pendingSaves = 0;
  private duel: ActiveDuel | null = null;

  constructor(options: CloudBridgeOptions) {
    this.convex = options.convex;
    this.siteUrl = options.siteUrl.replace(/\/$/, "");
    this.isAuthenticated = options.accountId !== null;
    this.shelf = new Shelf(options.accountId);
    this.getAccessToken = options.getAccessToken;
    this.onRequireAuth = options.onRequireAuth;
    this.openArena = options.onOpenArena;
    this.onSyncStateChange = options.onSyncStateChange;
    this.clientSessionId = makeClientSessionId();
  }

  attach(callbacks: BridgeCallbacks): void {
    this.callbacks = callbacks;
    // A duel can be on before the app has loaded, as after a reload.
    if (this.duel) this.setDuel(this.duel);
  }

  /** Tells the app which duel is on, or that there is none. */
  setDuel(duel: ActiveDuel | null): void {
    this.duel = duel;
    this.callbacks?.onDuel({ match_id: duel?.matchId ?? "", problem_id: duel?.problemId ?? "" });
  }

  detach(): void {
    this.callbacks = null;
    this.teardownWatch("judge");
    this.teardownWatch("trace");
  }

  private setSync(state: SyncState): void {
    this.onSyncStateChange?.(state);
  }

  private async fetchCloudSnapshot(): Promise<void> {
    const cloudEntries = new Map<string, string>();
    const seqs = new Map<string, number>();
    let cursor: string | null = null;
    for (;;) {
      const page: {
        entries: Array<
          | { key: string; serverSeq: number; payload: { kind: "inline"; text: string } }
          | { key: string; serverSeq: number; payload: { kind: "url"; url: string; byteLength: number } }
        >;
        continueCursor: string;
        isDone: boolean;
      } = await this.convex.query(api.vault.snapshotPage, {
        paginationOpts: { cursor, numItems: 100 },
      });
      for (const entry of page.entries) {
        seqs.set(entry.key, entry.serverSeq);
        if (entry.payload.kind === "inline") {
          cloudEntries.set(entry.key, entry.payload.text);
        } else if (entry.payload.url) {
          const resp = await fetch(entry.payload.url);
          if (resp.ok) {
            cloudEntries.set(entry.key, await resp.text());
          }
        }
      }
      if (page.isDone) break;
      cursor = page.continueCursor;
    }
    this.cache = cloudEntries;
    this.serverSeqs = seqs;
  }

  async hydrate(): Promise<void> {
    if (!this.isAuthenticated) {
      this.cache = this.shelf.entries();
      this.setSync("local");
      return;
    }

    this.setSync("syncing");
    try {
      await this.fetchCloudSnapshot();
      await this.bringIn();
      for (const [key, text] of this.cache) {
        this.shelf.write(key, text);
      }
      this.setSync("saved");
    } catch (err) {
      console.error("Vault cloud hydration failed; falling back to local cache:", err);
      this.cache = this.shelf.entries();
      this.setSync("offline");
    }
  }

  /** Adds to the cloud's texts what only this browser has: work that was never sent, and what a guest did before. */
  private async bringIn(): Promise<void> {
    const guest = new Shelf(null);
    const unsynced = this.shelf.unsynced();
    /** What the account gets, and the version there that it is built on. */
    const news = new Map<string, { text: string; builtOn: number }>();

    for (const [key, text] of this.shelf.entries()) {
      const theirs = this.cache.get(key);
      const seq = this.serverSeqs.get(key) ?? 0;
      const builtOn = unsynced.get(key) ?? 0;
      if (theirs === undefined) {
        news.set(key, { text, builtOn: 0 });
      } else if (unsynced.has(key) && text !== theirs) {
        const clash = isCode(key) && builtOn !== seq;
        news.set(key, clash ? { text: keepBoth(key, text, theirs), builtOn: seq } : { text, builtOn });
      }
    }

    // The server merges a guest's progress and test cases itself.
    const imports: Array<{ key: string; text: string }> = [];
    for (const [key, text] of guest.entries()) {
      if (!isCode(key)) {
        imports.push({ key, text });
        continue;
      }
      const ours = news.get(key)?.text ?? this.cache.get(key);
      const both = ours === undefined ? text : keepBoth(key, text, ours);
      if (both !== ours) news.set(key, { text: both, builtOn: this.serverSeqs.get(key) ?? 0 });
    }

    // Safe here before it leaves the guest's shelf, and before anything is sent.
    const kept = new Set<string>();
    for (const [key, { text, builtOn }] of news) {
      if (this.shelf.write(key, text) === null) kept.add(key);
      this.shelf.markUnsynced(key, builtOn);
    }
    for (const key of guest.entries().keys()) {
      if (isCode(key) && (kept.has(key) || !news.has(key))) guest.drop(key);
    }

    for (const [key, { text }] of news) {
      if (!this.cache.has(key)) imports.push({ key, text });
    }
    if (imports.length > 0) {
      await this.convex.mutation(api.vault.importLegacy, {
        clientSessionId: this.clientSessionId,
        entries: imports,
      });
      await this.fetchCloudSnapshot();
      for (const { key } of imports) {
        if (!isCode(key) && this.cache.has(key)) guest.drop(key);
      }
    }

    for (const [key, { text, builtOn }] of news) {
      let answer: VaultAnswer = { ok: true, serverSeq: this.serverSeqs.get(key) ?? 0 };
      if (this.cache.get(key) !== text) {
        answer = await this.convex.mutation(api.vault.put, {
          key,
          text,
          clientSessionId: this.clientSessionId,
          clientRev: 0,
          baseServerSeq: builtOn,
        });
      }
      if (answer.ok) {
        this.serverSeqs.set(key, answer.serverSeq);
        this.cache.set(key, answer.mergedText ?? text);
        this.shelf.markSynced(key);
        guest.drop(key);
      } else {
        console.warn(`The vault did not take ${key}: ${answer.trouble}`);
        this.cache.set(key, text);
      }
    }
    for (const key of unsynced.keys()) {
      if (!news.has(key)) this.shelf.markSynced(key);
    }
  }

  load(key: string): string | null {
    if (key === "") {
      return Array.from(this.cache.keys()).join("\n");
    }
    return this.cache.get(key) ?? null;
  }

  save(key: string, text: string, rev: number): void {
    this.cache.set(key, text);
    const localErr = this.shelf.write(key, text);

    if (!this.isAuthenticated) {
      queueMicrotask(() => {
        this.callbacks?.onKept({ key, rev, trouble: localErr ?? "" });
      });
      return;
    }

    const parcel: Parcel = { key, text, clientRev: rev, baseServerSeq: this.serverSeqs.get(key) ?? 0 };
    // The page can be gone before the answer comes.
    this.shelf.markUnsynced(key, parcel.baseServerSeq);
    this.newestRevs.set(key, rev);
    this.pendingSaves += 1;
    this.setSync("syncing");
    if (this.flushingLeave) {
      this.leaveQueue.push(parcel);
    } else {
      this.put(parcel);
    }
  }

  private put(parcel: Parcel): void {
    void this.convex.mutation(api.vault.put, { ...parcel, clientSessionId: this.clientSessionId }).then(
      (answer) => this.settle(parcel, answer),
      (err) =>
        this.settle(parcel, { ok: false, trouble: err instanceof Error ? err.message : "Could not reach cloud vault" }),
    );
  }

  /** Every parcel has to end up here: the app sends no newer text for a key until it has the answer to the last. */
  private settle({ key, clientRev }: Parcel, answer: VaultAnswer): void {
    this.pendingSaves = Math.max(0, this.pendingSaves - 1);
    if (answer.ok) {
      this.serverSeqs.set(key, answer.serverSeq);
      if (this.newestRevs.get(key) === clientRev) {
        if (answer.mergedText !== undefined) {
          this.cache.set(key, answer.mergedText);
          this.shelf.write(key, answer.mergedText);
        }
        this.shelf.markSynced(key);
      } else {
        this.shelf.markUnsynced(key, answer.serverSeq);
      }
    }
    if (this.pendingSaves === 0) this.setSync(answer.ok ? "saved" : "offline");
    this.callbacks?.onKept({ key, rev: clientRev, trouble: answer.ok ? "" : answer.trouble });
  }

  beginLeaveFlush(): void {
    this.flushingLeave = true;
    this.leaveQueue = [];
  }

  /** Sends what was saved since `beginLeaveFlush` in a way that outlives the page. */
  endLeaveFlush(): void {
    this.flushingLeave = false;
    const queued = this.leaveQueue;
    this.leaveQueue = [];
    const token = this.getAccessToken();

    let chunk: Parcel[] = [];
    let chunkBytes = 128;
    for (const parcel of queued) {
      const size = utf8Bytes(JSON.stringify(parcel));
      if (!token || !this.siteUrl || size > KEEPALIVE_CHUNK_BYTES) {
        this.put(parcel);
        continue;
      }
      if (chunkBytes + size > KEEPALIVE_CHUNK_BYTES && chunk.length > 0) {
        void this.flush(chunk, token);
        chunk = [];
        chunkBytes = 128;
      }
      chunk.push(parcel);
      chunkBytes += size;
    }
    if (chunk.length > 0 && token) void this.flush(chunk, token);
  }

  private async flush(parcels: readonly Parcel[], token: string): Promise<void> {
    let answers: VaultAnswer[] = [];
    try {
      const resp = await fetch(`${this.siteUrl}/vault/flush`, {
        method: "POST",
        keepalive: true,
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ clientSessionId: this.clientSessionId, parcels }),
      });
      if (resp.ok) answers = ((await resp.json()) as { results?: VaultAnswer[] }).results ?? [];
    } catch {
      // Sent the usual way below. The vault knows a revision that it already has.
    }
    parcels.forEach((parcel, i) => {
      if (answers[i]) this.settle(parcel, answers[i]);
      else this.put(parcel);
    });
  }

  run(job: WireJob): void {
    const isTrace = job.kind === "trace";
    if (!this.isAuthenticated) {
      queueMicrotask(() => {
        if (isTrace) {
          this.callbacks?.onTraced({
            run: job.run,
            trouble: "Sign in from the top bar to trace code in the cloud.",
            log: "",
            raw: "",
            output: "",
          });
        } else {
          this.callbacks?.onJudged({
            run: job.run,
            trouble: "Sign in from the top bar to run and grade code in the cloud.",
          });
        }
        this.onRequireAuth();
      });
      return;
    }

    this.teardownWatch(isTrace ? "trace" : "judge");
    queueMicrotask(() => {
      this.callbacks?.onNote(isTrace ? "Starting cloud debugger…" : "Launching cloud sandbox…");
    });

    void this.convex
      .mutation(api.execution.startJob, {
        kind: job.kind,
        clientRun: job.run,
        problemId: job.problem_id,
        lang: job.lang,
        source: job.source,
        customCases: job.kind === "judge_custom" ? job.custom_cases ?? [] : undefined,
        traceInput: job.kind === "trace" ? job.trace_input ?? "" : undefined,
        limitMs: job.limit_ms,
        memoryLimitMb: job.memory_limit_mb,
        matchId: job.match_id ? (job.match_id as Id<"matches">) : undefined,
        clientOrigin: "web",
      })
      .then(({ jobId }) => {
        this.subscribeJob(jobId, job.run, isTrace);
      })
      .catch((err) => {
        // What the backend refuses comes with a text for the player. `message` wraps it in the name of the function.
        const msg = err instanceof ConvexError ? String(err.data) : err instanceof Error ? err.message : String(err);
        if (isTrace) {
          this.callbacks?.onTraced({ run: job.run, trouble: msg, log: "", raw: "", output: "" });
        } else {
          this.callbacks?.onJudged({ run: job.run, trouble: msg });
        }
      });
  }

  stop(which: number): void {
    const slot = which === 1 ? "trace" : "judge";
    const current = slot === "trace" ? this.activeTrace : this.activeJudge;
    if (!current) return;
    const jobId = current.jobId;
    this.teardownWatch(slot);
    if (this.isAuthenticated) {
      void this.convex.mutation(api.execution.cancelJob, { jobId }).catch(() => {});
    }
  }

  private teardownWatch(slot: "judge" | "trace"): void {
    const current = slot === "trace" ? this.activeTrace : this.activeJudge;
    if (!current) return;
    current.closed = true;
    current.unsubscribe();
    if (slot === "trace") {
      this.activeTrace = null;
    } else {
      this.activeJudge = null;
    }
  }

  private subscribeJob(jobId: Id<"executionJobs">, run: number, isTrace: boolean): void {
    const watch = this.convex.watchQuery(api.execution.watchJob, { jobId });
    const state: ActiveWatch = {
      jobId,
      run,
      isTrace,
      unsubscribe: () => {},
      lastDeliveredSeq: -1,
      drainChain: Promise.resolve(),
      closed: false,
    };

    const processUpdate = () => {
      if (state.closed) return;
      const snap = watch.localQueryResult();
      if (!snap) return;

      const fresh = snap.steps.filter((s) => s.seq > state.lastDeliveredSeq);
      if (fresh.length === 0) return;
      fresh.sort((a, b) => a.seq - b.seq);
      const maxSeq = fresh[fresh.length - 1].seq;
      state.lastDeliveredSeq = maxSeq;

      state.drainChain = state.drainChain.then(async () => {
        for (const step of fresh) {
          if (state.closed) return;
          const ev = step.event;
          if (ev.kind === "built") {
            this.callbacks?.onJudged({
              run,
              built: {
                ok: ev.ok,
                log: ev.log,
                ms: ev.compileMs,
                diagnostics: ev.diagnostics,
              },
            });
            if (!ev.ok) {
              this.teardownWatch("judge");
              return;
            }
          } else if (ev.kind === "tested") {
            const r = ev.result;
            this.callbacks?.onJudged({
              run,
              tested: {
                index: r.index,
                label: r.label,
                is_hidden: r.isHidden,
                verdict: r.verdict,
                runtime_ms: r.runtimeMs,
                exit_code: r.exitCode,
                actual: r.actual,
                stderr: r.stderr,
                diff_lines: r.diffLines,
                marks: r.marks,
              },
            });
          } else if (ev.kind === "done") {
            this.callbacks?.onJudged({
              run,
              done: {
                overall: ev.overall,
                compile_ms: ev.compileMs,
                max_runtime_ms: ev.maxRuntimeMs,
                passed: ev.passed,
                total: ev.total,
                compile_stderr: ev.compileStderr,
                diagnostics: ev.diagnostics,
              },
            });
            this.teardownWatch("judge");
            return;
          } else if (ev.kind === "traced") {
            let trouble = ev.trouble;
            let raw = ev.rawInline ?? "";
            if (ev.rawUrl) {
              const resp = await fetch(ev.rawUrl);
              if (resp.ok) {
                raw = await resp.text();
              } else if (!trouble) {
                trouble = `Could not download trace recording (HTTP ${resp.status})`;
              }
            }
            let output = ev.outputInline ?? "";
            if (ev.outputUrl) {
              const resp = await fetch(ev.outputUrl);
              if (resp.ok) {
                output = await resp.text();
              } else if (!trouble) {
                trouble = `Could not download traced output (HTTP ${resp.status})`;
              }
            }
            if (state.closed) return;
            this.callbacks?.onTraced({
              run,
              trouble,
              log: ev.log,
              raw,
              output,
            });
            this.teardownWatch("trace");
            return;
          } else if (ev.kind === "trouble") {
            if (isTrace) {
              this.callbacks?.onTraced({
                run,
                trouble: ev.message,
                log: "",
                raw: "",
                output: "",
              });
              this.teardownWatch("trace");
            } else {
              this.callbacks?.onJudged({ run, trouble: ev.message });
              this.teardownWatch("judge");
            }
            return;
          }
        }
      });
    };

    state.unsubscribe = watch.onUpdate(processUpdate);
    if (isTrace) {
      this.activeTrace = state;
    } else {
      this.activeJudge = state;
    }
    processUpdate();
  }
}
