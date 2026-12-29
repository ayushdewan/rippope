import type { ConvexReactClient } from "convex/react";
import { getFunctionName } from "convex/server";
import { ConvexError } from "convex/values";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { CloudBridge, type KeptAck } from "./cloudBridge";
import { keepBoth, Shelf } from "./shelf";

const DRAFT = "drafts/redhook/001.cpp";

function fakeStorage(): Storage {
  const methods = {
    getItem(this: Record<string, string>, k: string) {
      return Object.hasOwn(this, k) ? this[k] : null;
    },
    setItem(this: Record<string, string>, k: string, v: string) {
      this[k] = v;
    },
    removeItem(this: Record<string, string>, k: string) {
      delete this[k];
    },
  };
  return Object.create(methods) as Storage;
}

/** The vault of one account, as far as the page can tell. */
class Cloud {
  readonly rows = new Map<string, { text: string; serverSeq: number }>();
  online = true;

  put(key: string, text: string) {
    const serverSeq = (this.rows.get(key)?.serverSeq ?? 0) + 1;
    this.rows.set(key, { text, serverSeq });
    return { ok: true as const, serverSeq };
  }

  text(key: string): string | undefined {
    return this.rows.get(key)?.text;
  }

  readonly client = {
    query: async () => ({
      entries: [...this.rows].map(([key, r]) => ({ key, serverSeq: r.serverSeq, payload: { kind: "inline", text: r.text } })),
      continueCursor: "",
      isDone: true,
    }),
    mutation: (ref: Parameters<typeof getFunctionName>[0], args: { key: string; text: string; entries: { key: string; text: string }[] }) => {
      // Convex holds a mutation back while there is no connection.
      if (!this.online) return new Promise(() => {});
      if (getFunctionName(ref) === "vault:put") return Promise.resolve(this.put(args.key, args.text));
      const fresh = args.entries.filter((e) => !this.rows.has(e.key));
      for (const e of fresh) this.put(e.key, e.text);
      return Promise.resolve({ imported: fresh.length });
    },
  } as unknown as ConvexReactClient;
}

async function open(accountId: string | null, cloud = new Cloud()) {
  const kept: KeptAck[] = [];
  const bridge = new CloudBridge({
    convex: cloud.client,
    siteUrl: "https://vault.test",
    accountId,
    getAccessToken: () => "token",
    onRequireAuth: () => {},
    onOpenArena: () => {},
  });
  await bridge.hydrate();
  bridge.attach({ onKept: (ack) => kept.push(ack), onJudged: () => {}, onTraced: () => {}, onNote: () => {}, onDuel: () => {} });
  return { bridge, kept };
}

const settled = () => new Promise((r) => setTimeout(r, 0));

beforeEach(() => {
  vi.stubGlobal("localStorage", fakeStorage());
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe("signing in", () => {
  it("takes what a guest wrote into the account", async () => {
    (await open(null)).bridge.save(DRAFT, "guest code", 1);
    const cloud = new Cloud();
    const { bridge } = await open("ada", cloud);
    expect(bridge.load(DRAFT)).toBe("guest code");
    expect(cloud.text(DRAFT)).toBe("guest code");
    expect((await open(null)).bridge.load(DRAFT)).toBeNull();
  });

  it("keeps both when the account has another version", async () => {
    (await open(null)).bridge.save(DRAFT, "int now;\n", 1);
    const cloud = new Cloud();
    cloud.put(DRAFT, "int before;\nint more;\n");
    const text = (await open("ada", cloud)).bridge.load(DRAFT)!;
    expect(text.startsWith("int now;\n")).toBe(true);
    expect(text).toContain("// int before;\n// int more;\n");
    expect(cloud.text(DRAFT)).toBe(text);
    // Once is enough.
    expect((await open("ada", cloud)).bridge.load(DRAFT)).toBe(text);
  });

  it("does not show one account's code to a guest or to another account", async () => {
    const ada = new Cloud();
    (await open("ada", ada)).bridge.save(DRAFT, "ada's code", 1);
    await settled();
    expect(ada.text(DRAFT)).toBe("ada's code");
    expect((await open(null)).bridge.load(DRAFT)).toBeNull();
    const bob = new Cloud();
    expect((await open("bob", bob)).bridge.load(DRAFT)).toBeNull();
    expect(bob.rows.size).toBe(0);
  });
});

describe("work that never reached the cloud", () => {
  async function writeOffline(cloud: Cloud) {
    cloud.put(DRAFT, "first");
    const { bridge } = await open("ada", cloud);
    cloud.online = false;
    bridge.save(DRAFT, "second", 1);
    cloud.online = true;
  }

  it("is sent the next time", async () => {
    const cloud = new Cloud();
    await writeOffline(cloud);
    expect((await open("ada", cloud)).bridge.load(DRAFT)).toBe("second");
    expect(cloud.text(DRAFT)).toBe("second");
    expect(new Shelf("ada").unsynced().size).toBe(0);
  });

  it("is kept beside what another device wrote in the meantime", async () => {
    const cloud = new Cloud();
    await writeOffline(cloud);
    cloud.put(DRAFT, "elsewhere");
    expect((await open("ada", cloud)).bridge.load(DRAFT)).toMatch(/^second\n[^]*\/\/ elsewhere\n$/);
  });

  it("gives way to the cloud if nothing was changed here", async () => {
    const cloud = new Cloud();
    cloud.put(DRAFT, "first");
    await open("ada", cloud);
    cloud.put(DRAFT, "elsewhere");
    expect((await open("ada", cloud)).bridge.load(DRAFT)).toBe("elsewhere");
  });
});

describe("saving as the page is hidden", () => {
  async function hide(cloud: Cloud, reply: () => Promise<unknown>) {
    vi.stubGlobal("fetch", vi.fn(reply));
    const { bridge, kept } = await open("ada", cloud);
    bridge.beginLeaveFlush();
    bridge.save(DRAFT, "code", 3);
    bridge.endLeaveFlush();
    await settled();
    return kept;
  }

  it("answers the app, so that it goes on saving", async () => {
    const reply = async () => ({ ok: true, json: async () => ({ results: [{ ok: true, serverSeq: 7 }] }) });
    expect(await hide(new Cloud(), reply)).toEqual([{ key: DRAFT, rev: 3, trouble: "" }]);
    expect(new Shelf("ada").unsynced().size).toBe(0);
  });

  it("saves the usual way if that fails", async () => {
    const cloud = new Cloud();
    expect(await hide(cloud, () => Promise.reject(new Error("no network")))).toEqual([{ key: DRAFT, rev: 3, trouble: "" }]);
    expect(cloud.text(DRAFT)).toBe("code");
  });
});

describe("keepBoth", () => {
  it("leaves out what the other version holds already", () => {
    expect(keepBoth(DRAFT, "a\nb\n", "a\n")).toBe("a\nb\n");
    expect(keepBoth(DRAFT, "a\n", "a\nb\n")).toBe("a\nb\n");
    expect(keepBoth(DRAFT, "", "b\n")).toBe("b\n");
  });

  it("comments in the language of the file", () => {
    expect(keepBoth("drafts/cf/1A.py", "x = 1", "y = 2\n\nz = 3")).toContain("\n# y = 2\n#\n# z = 3\n");
  });
});

describe("a run that the backend refuses", () => {
  it("tells the player why, without the names of functions", async () => {
    const refusal = new ConvexError<string>("[CONVEX M(execution:startJob)] Server Error\n  Called by client");
    refusal.data = "You have used your 300 runs for today.";
    const bridge = new CloudBridge({
      convex: { ...new Cloud().client, mutation: () => Promise.reject(refusal) } as unknown as ConvexReactClient,
      siteUrl: "https://vault.test",
      accountId: "ann",
      getAccessToken: () => "token",
      onRequireAuth: () => {},
      onOpenArena: () => {},
    });
    const told: string[] = [];
    const tell = (who: string) => (answer: unknown) => void told.push(`${who}: ${(answer as { trouble: string }).trouble}`);
    bridge.attach({
      onKept: () => {},
      onJudged: tell("judge"),
      onTraced: tell("debugger"),
      onNote: () => {},
      onDuel: () => {},
    });
    const job = { run: 1, lang: "cpp", problem_id: "redhook/001", source: "" } as const;
    bridge.run({ ...job, kind: "judge_official" });
    bridge.run({ ...job, kind: "trace" });
    await settled();
    expect(told).toEqual([
      "judge: You have used your 300 runs for today.",
      "debugger: You have used your 300 runs for today.",
    ]);
  });
});
