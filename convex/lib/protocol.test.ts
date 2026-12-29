import { describe, expect, it } from "vitest";
import {
  getProblemMeta,
  LANG_CAPABILITIES,
  LIMITS,
  listMatchProblems,
  listTrialProblems,
  parseClientSessionId,
  parseJoinCode,
  parseProblemId,
  parseVaultKey,
} from "./protocol";

describe("protocol boundary parsers", () => {
  it("accepts valid vault keys and rejects path traversal or unknown shapes", () => {
    expect(parseVaultKey("progress")).toEqual({ ok: true, value: { kind: "progress", raw: "progress" } });
    expect(parseVaultKey("backup/progress-v2")).toEqual({
      ok: true,
      value: { kind: "backup", raw: "backup/progress-v2" },
    });
    expect(parseVaultKey("drafts/cses/1068.cpp")).toEqual({
      ok: true,
      value: {
        kind: "draft",
        raw: "drafts/cses/1068.cpp",
        pack: "cses",
        problem: "1068",
        ext: "cpp",
      },
    });
    expect(parseVaultKey("solutions/cses/1068.blood").ok).toBe(true);
    expect(parseVaultKey("matches/k17abc/cses/1068.cpp")).toEqual({
      ok: true,
      value: {
        kind: "match_draft",
        raw: "matches/k17abc/cses/1068.cpp",
        matchId: "k17abc",
        pack: "cses",
        problem: "1068",
        ext: "cpp",
      },
    });
    expect(parseVaultKey("cases/cses/1068.json").ok).toBe(true);

    expect(parseVaultKey("").ok).toBe(false);
    expect(parseVaultKey("../etc/passwd").ok).toBe(false);
    expect(parseVaultKey("/progress").ok).toBe(false);
    expect(parseVaultKey("drafts/cses/1068.exe").ok).toBe(false);
    expect(parseVaultKey("secrets/token").ok).toBe(false);
  });

  it("has a vault key for the code and cases of every problem there is", () => {
    const all = listTrialProblems();
    expect(all.length).toBeGreaterThan(1000);
    for (const { problemId } of all) {
      for (const key of [
        `drafts/${problemId}.cpp`,
        `solutions/${problemId}.py`,
        `matches/k17abc/${problemId}.rs`,
        `cases/${problemId}.json`,
      ]) {
        expect(parseVaultKey(key).ok, key).toBe(true);
      }
    }
  });

  it("draws matches from rated problems that can be finished in time", () => {
    const pool = listMatchProblems();
    expect(pool.length).toBeGreaterThan(300);
    for (const { problemId } of pool) {
      const meta = getProblemMeta(problemId)!;
      expect(meta.hasTrials && meta.rating >= LIMITS.matchProblemMinRating).toBe(true);
      expect(meta.rating).toBeLessThanOrEqual(LIMITS.matchProblemMaxRating);
    }
  });

  it("normalizes and validates room join codes", () => {
    expect(parseJoinCode(" k7m9pq ")).toEqual({ ok: true, value: "K7M9PQ" });
    expect(parseJoinCode("short").ok).toBe(false);
    expect(parseJoinCode("000000").ok).toBe(false);
  });

  it("validates problem ids against generated pack metadata", () => {
    expect(parseProblemId("cses/1068").ok).toBe(true);
    expect(parseProblemId("nonexistent/9999").ok).toBe(false);
  });

  it("validates client session ids", () => {
    expect(parseClientSessionId("sess_abc12345").ok).toBe(true);
    expect(parseClientSessionId("short").ok).toBe(false);
    expect(parseClientSessionId("has spaces in id").ok).toBe(false);
  });

  it("enables cloud judging for all four languages", () => {
    expect(Object.keys(LANG_CAPABILITIES).sort()).toEqual(["blood", "cpp", "python", "rust"]);
    for (const cap of Object.values(LANG_CAPABILITIES)) {
      expect(cap.judgeEnabled).toBe(true);
    }
    expect(LANG_CAPABILITIES.cpp.traceEnabled).toBe(true);
    expect(LANG_CAPABILITIES.python.traceEnabled).toBe(true);
    expect(LANG_CAPABILITIES.rust.traceEnabled).toBe(true);
    expect(LANG_CAPABILITIES.blood.traceEnabled).toBe(true);
  });
});
