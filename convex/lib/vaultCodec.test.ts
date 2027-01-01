import { describe, expect, it } from "vitest";
import {
  decodeProgress,
  encodeProgress,
  mergeCustomCasesJson,
  mergeProgressSave,
  SAVE_VERSION,
} from "./vaultCodec";

describe("vaultCodec progress SAVE_VERSION=3", () => {
  const sampleBase = [
    "version=3",
    "theme=torchlight",
    "muted=0",
    "language=cpp",
    "active_problem=cses/1068",
    "total_keystrokes=120",
    "best_wpm=62",
    "best_streak=4",
    "solved=cses/1068,cses/1083",
    "best_ms=cses/1068:45,cses/1083:90",
    "",
  ].join("\n");

  const sampleIncoming = [
    "version=3",
    "theme=parchment",
    "muted=1",
    "language=rust",
    "active_problem=cses/1069",
    "total_keystrokes=200",
    "best_wpm=75",
    "best_streak=3",
    "solved=cses/1083,cses/1069",
    "best_ms=cses/1068:60,cses/1083:40,cses/1069:12",
    "",
  ].join("\n");

  it("round-trips valid progress files", () => {
    const parsed = decodeProgress(sampleBase);
    expect(parsed.ok).toBe(true);
    if (!parsed.ok) return;
    expect(parsed.data.version).toBe(SAVE_VERSION);
    expect(parsed.data.solved).toEqual(["cses/1068", "cses/1083"]);
    expect(parsed.data.bestMs.get("cses/1068")).toBe(45);
    const reencoded = encodeProgress(parsed.data);
    const reparsed = decodeProgress(reencoded);
    expect(reparsed.ok).toBe(true);
    if (!reparsed.ok) return;
    expect(reparsed.data.solved).toEqual(parsed.data.solved);
    expect(reparsed.data.bestMs).toEqual(parsed.data.bestMs);
  });

  it("merges concurrent same-user saves with union solved, min best_ms, max keystrokes, and incoming UI prefs", () => {
    const merged = mergeProgressSave(sampleBase, sampleIncoming, "same_user_concurrent");
    expect(merged.ok).toBe(true);
    if (!merged.ok) return;
    const out = decodeProgress(merged.text);
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.data.solved).toEqual(["cses/1068", "cses/1083", "cses/1069"]);
    expect(out.data.bestMs.get("cses/1068")).toBe(45);
    expect(out.data.bestMs.get("cses/1083")).toBe(40);
    expect(out.data.bestMs.get("cses/1069")).toBe(12);
    expect(out.data.totalKeystrokes).toBe(200);
    expect(out.data.bestWpm).toBe(75);
    expect(out.data.bestStreak).toBe(4);
    expect(out.data.fields.get("theme")).toBe("parchment");
    expect(out.data.fields.get("language")).toBe("rust");
  });

  it("keeps Code Jam's problems, whose names have dashes and underscores", () => {
    const mine = "version=3\nactive_problem=gcj/2022r1a-A\nsolved=gcj/2022r1a-A\nbest_ms=gcj/2022r1a-A:15\n";
    const theirs = "version=3\nsolved=gcj/ks2013_pr-A,cses/1068\nbest_ms=gcj/ks2013_pr-A:7,gcj/2022r1a-A:9\n";
    const merged = mergeProgressSave(mine, theirs, "same_user_concurrent");
    expect(merged.ok).toBe(true);
    if (!merged.ok) return;
    const out = decodeProgress(merged.text);
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.data.solved).toEqual(["gcj/2022r1a-A", "gcj/ks2013_pr-A", "cses/1068"]);
    expect(out.data.bestMs).toEqual(new Map([["gcj/2022r1a-A", 9], ["gcj/ks2013_pr-A", 7]]));
    expect(out.data.fields.get("active_problem")).toBe("gcj/2022r1a-A");
  });

  it("keeps the best score of both sides, and saves without scores stay without them", () => {
    const mine = "version=3\nsolved=cses/1650,cses/1651\nbest_score=cses/1650:87,cses/1651:60\n";
    const theirs = "version=3\nsolved=cses/1650\nbest_score=cses/1650:71,cses/1652:100\n";
    for (const mode of ["same_user_concurrent", "link_anonymous_to_account"] as const) {
      const merged = mergeProgressSave(mine, theirs, mode);
      expect(merged.ok && merged.text).toContain("best_score=cses/1650:87,cses/1651:60,cses/1652:100\n");
    }
    const old = mergeProgressSave(sampleBase, sampleIncoming, "same_user_concurrent");
    expect(old.ok && old.text).not.toContain("best_score");
  });

  it("merges anonymous-to-account linking by summing keystrokes and keeping account UI prefs", () => {
    const merged = mergeProgressSave(sampleBase, sampleIncoming, "link_anonymous_to_account");
    expect(merged.ok).toBe(true);
    if (!merged.ok) return;
    const out = decodeProgress(merged.text);
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.data.totalKeystrokes).toBe(320);
    expect(out.data.fields.get("theme")).toBe("torchlight");
    expect(out.data.fields.get("language")).toBe("cpp");
    expect(out.data.solved).toEqual(["cses/1068", "cses/1083", "cses/1069"]);
  });

  it("refuses saves from newer schema versions without clobbering", () => {
    const future = "version=99\nsolved=cses/1068\n";
    expect(mergeProgressSave(future, sampleBase, "same_user_concurrent")).toEqual({
      ok: false,
      reason: "version_too_new",
    });
    expect(mergeProgressSave(sampleBase, future, "same_user_concurrent")).toEqual({
      ok: false,
      reason: "version_too_new",
    });
  });

  it("deduplicates custom cases on merge while preserving order", () => {
    const a = JSON.stringify({
      version: 1,
      cases: [
        { input: "1\n", expected: "1\n" },
        { input: "2\n", expected: "2 1\n" },
      ],
    });
    const b = JSON.stringify({
      version: 1,
      cases: [
        { input: "2\n", expected: "2 1\n" },
        { input: "4\n", expected: "4 2 1\n" },
      ],
    });
    const merged = JSON.parse(mergeCustomCasesJson(a, b));
    expect(merged.cases).toEqual([
      { input: "1\n", expected: "1\n" },
      { input: "2\n", expected: "2 1\n" },
      { input: "4\n", expected: "4 2 1\n" },
    ]);
  });
});
