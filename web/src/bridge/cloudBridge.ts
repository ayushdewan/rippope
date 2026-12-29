import type { ConvexReactClient } from "convex/react";
import { api } from "../../../convex/_generated/api";
import type { Id } from "../../../convex/_generated/dataModel";

const SHELF = "rippope/";
const DIRTY_KEY = "rippope-sync/dirty";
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
  readonly isAuthenticated: boolean;
  readonly getAccessToken: () => string | null;
  readonly onRequireAuth: () => void;
  readonly onOpenArena: () => void;
  readonly onSyncStateChange?: (state: SyncState) => void;
}

export type SyncState = "local" | "syncing" | "saved" | "offline";

interface LeaveParcel {
  key: string;
  text: string;
  clientRev: number;
  baseServerSeq: number;
}

function makeClientSessionId(): string {
  const raw =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID().replaceAll("-", "")
      : `${Date.now().toString(36)}${Math.random().toString(36).slice(2)}`;
  return `web_${raw.slice(0, 24)}`;
}

function readLocalEntries(): Map<string, string> {
  const out = new Map<string, string>();
  try {
    for (const fullKey of Object.keys(localStorage)) {
      if (!fullKey.startsWith(SHELF)) continue;
      const val = localStorage.getItem(fullKey);
      if (val !== null) out.set(fullKey.slice(SHELF.length), val);
    }
  } catch {
    return out;
  }
  return out;
}

function writeLocalEntry(key: string, text: string): string | null {
  try {
    localStorage.setItem(SHELF + key, text);
    return null;
  } catch (err) {
    const name = err instanceof Error ? err.name : "";
    if (name === "QuotaExceededError" || name === "NS_ERROR_DOM_QUOTA_REACHED") {
      return "Browser storage is full";
    }
    return "Browser storage is unavailable";
  }
}

function readDirtySet(): Set<string> {
  try {
    const raw = localStorage.getItem(DIRTY_KEY);
    if (!raw) return new Set();
    const parsed = JSON.parse(raw) as unknown;
    if (Array.isArray(parsed)) {
      return new Set(parsed.filter((x): x is string => typeof x === "string"));
    }
  } catch {
    return new Set();
  }
  return new Set();
}

function writeDirtySet(dirty: Set<string>): void {
  try {
    if (dirty.size === 0) {
      localStorage.removeItem(DIRTY_KEY);
    } else {
      localStorage.setItem(DIRTY_KEY, JSON.stringify(Array.from(dirty)));
    }
  } catch {
    return;
  }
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
  private readonly getAccessToken: () => string | null;
  private readonly onRequireAuth: () => void;
  readonly openArena: () => void;
  private readonly onSyncStateChange?: (state: SyncState) => void;
  private readonly clientSessionId: string;

  private cache = new Map<string, string>();
  private serverSeqs = new Map<string, number>();
  private callbacks: BridgeCallbacks | null = null;
  private flushingLeave = false;
  private leaveQueue: LeaveParcel[] = [];
  private activeJudge: ActiveWatch | null = null;
  private activeTrace: ActiveWatch | null = null;
  private pendingSaves = 0;
  private duel: ActiveDuel | null = null;

  constructor(options: CloudBridgeOptions) {
    this.convex = options.convex;
    this.siteUrl = options.siteUrl.replace(/\/$/, "");
    this.isAuthenticated = options.isAuthenticated;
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
    const localEntries = readLocalEntries();
    if (!this.isAuthenticated) {
      this.cache = localEntries;
      this.setSync("local");
      return;
    }

    this.setSync("syncing");
    try {
      await this.fetchCloudSnapshot();
      const dirty = readDirtySet();
      const toImport: Array<{ key: string; text: string }> = [];
      for (const [key, text] of localEntries) {
        if (!this.cache.has(key) || dirty.has(key) || key === "progress" || key.startsWith("cases/")) {
          toImport.push({ key, text });
        }
      }
      if (toImport.length > 0) {
        const res = await this.convex.mutation(api.vault.importLegacy, {
          clientSessionId: this.clientSessionId,
          entries: toImport,
        });
        writeDirtySet(new Set());
        if (res.imported > 0) {
          await this.fetchCloudSnapshot();
        }
      }
      for (const [key, text] of this.cache) {
        writeLocalEntry(key, text);
      }
      this.setSync("saved");
    } catch (err) {
      console.error("Vault cloud hydration failed; falling back to local cache:", err);
      this.cache = localEntries;
      this.setSync("offline");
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
    const localErr = writeLocalEntry(key, text);

    if (!this.isAuthenticated) {
      queueMicrotask(() => {
        this.callbacks?.onKept({ key, rev, trouble: localErr ?? "" });
      });
      return;
    }

    const baseServerSeq = this.serverSeqs.get(key) ?? 0;
    if (this.flushingLeave) {
      this.leaveQueue.push({ key, text, clientRev: rev, baseServerSeq });
      return;
    }

    this.pendingSaves += 1;
    this.setSync("syncing");
    void this.convex
      .mutation(api.vault.put, {
        key,
        text,
        clientSessionId: this.clientSessionId,
        clientRev: rev,
        baseServerSeq,
      })
      .then((res) => {
        this.pendingSaves = Math.max(0, this.pendingSaves - 1);
        if (res.ok) {
          this.serverSeqs.set(key, res.serverSeq);
          if (res.mergedText !== undefined) {
            this.cache.set(key, res.mergedText);
            writeLocalEntry(key, res.mergedText);
          }
          const dirty = readDirtySet();
          if (dirty.delete(key)) writeDirtySet(dirty);
          if (this.pendingSaves === 0) this.setSync("saved");
          this.callbacks?.onKept({ key, rev, trouble: "" });
        } else {
          const dirty = readDirtySet();
          dirty.add(key);
          writeDirtySet(dirty);
          if (this.pendingSaves === 0) this.setSync("offline");
          this.callbacks?.onKept({ key, rev, trouble: res.trouble });
        }
      })
      .catch((err) => {
        this.pendingSaves = Math.max(0, this.pendingSaves - 1);
        const dirty = readDirtySet();
        dirty.add(key);
        writeDirtySet(dirty);
        this.setSync("offline");
        const msg = err instanceof Error ? err.message : "Could not reach cloud vault";
        this.callbacks?.onKept({ key, rev, trouble: msg });
      });
  }

  beginLeaveFlush(): void {
    this.flushingLeave = true;
    this.leaveQueue = [];
  }

  endLeaveFlush(): void {
    this.flushingLeave = false;
    const queued = this.leaveQueue;
    this.leaveQueue = [];
    if (!this.isAuthenticated || queued.length === 0) return;
    const token = this.getAccessToken();
    if (!token || !this.siteUrl) return;

    const latestByKey = new Map<string, LeaveParcel>();
    for (const p of queued) latestByKey.set(p.key, p);

    let chunk: LeaveParcel[] = [];
    let chunkBytes = 128;
    const flushChunk = (parcels: LeaveParcel[]) => {
      if (parcels.length === 0) return;
      const body = JSON.stringify({ clientSessionId: this.clientSessionId, parcels });
      fetch(`${this.siteUrl}/vault/flush`, {
        method: "POST",
        keepalive: true,
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body,
      }).catch(() => {});
    };

    for (const parcel of latestByKey.values()) {
      const size = utf8Bytes(JSON.stringify(parcel));
      if (chunk.length > 0 && chunkBytes + size > KEEPALIVE_CHUNK_BYTES) {
        flushChunk(chunk);
        chunk = [];
        chunkBytes = 128;
      }
      if (size <= KEEPALIVE_CHUNK_BYTES) {
        chunk.push(parcel);
        chunkBytes += size;
      } else {
        const dirty = readDirtySet();
        dirty.add(parcel.key);
        writeDirtySet(dirty);
      }
    }
    flushChunk(chunk);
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
        const msg = err instanceof Error ? err.message : String(err);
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
