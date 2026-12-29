import { describe, expect, it } from "vitest";
import type { LangId } from "./protocol";
import {
  applyAcceptedClaim,
  computeEloUpdate,
  findBestOpponent,
  generateJoinCode,
  maxEloWindow,
  pickOpponent,
  awaySince,
  pointsForFormat,
  resolveTimeoutOutcome,
  selectMatchProblems,
  targetScoreForPoints,
} from "./matchEngine";

describe("matchEngine problem selection", () => {
  const candidates = [
    { problemId: "cses/1068", chapter: 0 },
    { problemId: "cses/1083", chapter: 0 },
    { problemId: "cses/1069", chapter: 0 },
    { problemId: "cses/1094", chapter: 1 },
    { problemId: "cses/1070", chapter: 1 },
  ];

  it("prefers problems unsolved by both players before falling back", () => {
    const picked = selectMatchProblems({
      candidates,
      solvedByA: new Set(["cses/1068", "cses/1083"]),
      solvedByB: new Set(["cses/1068", "cses/1069"]),
      count: 2,
      seed: 42,
    });
    expect(picked.sort()).toEqual(["cses/1070", "cses/1094"]);
  });

  it("respects chapter filter when enough trial problems exist", () => {
    const picked = selectMatchProblems({
      candidates,
      solvedByA: new Set(),
      solvedByB: new Set(),
      count: 2,
      chapterFilter: 1,
      seed: 7,
    });
    expect(picked.sort()).toEqual(["cses/1070", "cses/1094"]);
  });
});

describe("matchEngine scoring and lockout transitions", () => {
  it("ends a 1v1 speed duel on the first Accepted claim and rejects duplicate claims", () => {
    const problems = [{ problemId: "cses/1068", points: 1 }];
    const participants = [
      { userId: "uA", score: 0, solvedCount: 0 },
      { userId: "uB", score: 0, solvedCount: 0 },
    ];

    const first = applyAcceptedClaim({
      format: "duel",
      problems,
      targetScore: 1,
      participants,
      solverId: "uA",
      problemId: "cses/1068",
      submissionId: "s1",
      cpuMs: 14,
      now: 1000,
    });
    expect(first.claimed).toBe(true);
    expect(first.finished).toBe(true);
    expect(first.winnerId).toBe("uA");
    expect(first.finishReason).toBe("solved");

    const dup = applyAcceptedClaim({
      format: "duel",
      problems: first.nextProblems,
      targetScore: 1,
      participants: [
        { userId: "uA", score: 1, solvedCount: 1 },
        { userId: "uB", score: 0, solvedCount: 0 },
      ],
      solverId: "uB",
      problemId: "cses/1068",
      submissionId: "s2",
      cpuMs: 10,
      now: 1050,
    });
    expect(dup.claimed).toBe(false);
    expect(dup.finished).toBe(false);
  });

  it("finishes a 5-problem lockout early once a player locks an unbeatable majority", () => {
    const pts = pointsForFormat("lockout", 5);
    expect(pts).toEqual([100, 200, 300, 400, 500]);
    const target = targetScoreForPoints("lockout", pts);
    expect(target).toBe(751);

    let problems = [
      { problemId: "p1", points: 100 },
      { problemId: "p2", points: 200 },
      { problemId: "p3", points: 300 },
      { problemId: "p4", points: 400 },
      { problemId: "p5", points: 500 },
    ];
    let participants = [
      { userId: "uA", score: 0, solvedCount: 0 },
      { userId: "uB", score: 0, solvedCount: 0 },
    ];

    const c1 = applyAcceptedClaim({
      format: "lockout",
      problems,
      targetScore: target,
      participants,
      solverId: "uA",
      problemId: "p5",
      submissionId: "s1",
      cpuMs: 20,
      now: 1000,
    });
    expect(c1.claimed).toBe(true);
    expect(c1.finished).toBe(false);
    expect(c1.nextSolverScore).toBe(500);

    problems = c1.nextProblems;
    participants = [
      { userId: "uA", score: c1.nextSolverScore, solvedCount: c1.nextSolverSolvedCount },
      { userId: "uB", score: 0, solvedCount: 0 },
    ];

    const c2 = applyAcceptedClaim({
      format: "lockout",
      problems,
      targetScore: target,
      participants,
      solverId: "uA",
      problemId: "p3",
      submissionId: "s2",
      cpuMs: 25,
      now: 2000,
    });
    expect(c2.claimed).toBe(true);
    expect(c2.nextSolverScore).toBe(800);
    expect(c2.finished).toBe(true);
    expect(c2.winnerId).toBe("uA");
    expect(c2.finishReason).toBe("majority");
  });

  it("breaks timeout score ties by earliest final claim and returns draw on 0-0", () => {
    expect(
      resolveTimeoutOutcome({
        problems: [{ problemId: "p1", points: 100 }],
        participants: [
          { userId: "uA", score: 0, solvedCount: 0 },
          { userId: "uB", score: 0, solvedCount: 0 },
        ],
      }).winnerId,
    ).toBeUndefined();

    expect(
      resolveTimeoutOutcome({
        problems: [
          { problemId: "p1", points: 100, claimedBy: "uA", claimedAt: 2000 },
          { problemId: "p2", points: 200, claimedBy: "uA", claimedAt: 5000 },
          { problemId: "p3", points: 300, claimedBy: "uB", claimedAt: 4000 },
        ],
        participants: [
          { userId: "uA", score: 300, solvedCount: 2 },
          { userId: "uB", score: 300, solvedCount: 1 },
        ],
      }).winnerId,
    ).toBe("uB");
  });
});

describe("matchEngine Elo and matchmaking queue", () => {
  it("computes symmetric provisional Elo updates", () => {
    const res = computeEloUpdate({
      ratingA: 1500,
      gamesA: 0,
      ratingB: 1500,
      gamesB: 0,
      outcomeA: 1,
    });
    expect(res).toEqual({ nextA: 1520, nextB: 1480, deltaA: 20, deltaB: -20 });

    const draw = computeEloUpdate({
      ratingA: 1500,
      gamesA: 20,
      ratingB: 1500,
      gamesB: 20,
      outcomeA: 0.5,
    });
    expect(draw).toEqual({ nextA: 1500, nextB: 1500, deltaA: 0, deltaB: 0 });
  });

  it("matches closest Elo opponent with overlapping languages and expanding wait window", () => {
    const now = 60_000;
    const me = {
      id: "q0",
      userId: "uMe",
      rating: 1500,
      allowedLangs: ["cpp", "rust"] as const,
      enqueuedAt: now,
    };

    const match = findBestOpponent({
      me,
      now,
      candidates: [
        { id: "q1", userId: "uNoLang", rating: 1505, allowedLangs: ["python"], enqueuedAt: now - 5000 },
        { id: "q2", userId: "uTooFar", rating: 1900, allowedLangs: ["cpp"], enqueuedAt: now - 5000 },
        { id: "q3", userId: "uWaitedLong", rating: 1850, allowedLangs: ["rust"], enqueuedAt: now - 60_000 },
        { id: "q4", userId: "uClose", rating: 1560, allowedLangs: ["cpp", "python"], enqueuedAt: now - 1000 },
      ],
    });
    expect(match?.opponent.userId).toBe("uClose");
    expect(match?.sharedLangs).toEqual(["cpp"]);

    expect(maxEloWindow(0)).toBe(150);
    expect(maxEloWindow(120_000)).toBe(600);
  });

  it("pairs at random with anyone who shares a language, whatever the ratings", () => {
    const ticket = (id: string, rating: number, allowedLangs: LangId[]) => ({
      id, userId: `u${id}`, rating, allowedLangs, enqueuedAt: 0,
    });
    const me = ticket("me", 1500, ["cpp", "python"]);
    const candidates = [
      ticket("me", 1500, ["cpp"]),
      ticket("novice", 400, ["cpp"]),
      ticket("rustacean", 1500, ["rust"]),
      ticket("master", 2600, ["python", "rust"]),
    ];
    const args = { me, candidates, now: 0 };
    const picks = [0, 0.49, 0.5, 0.999].map((x) => pickOpponent("random", args, () => x)?.opponent.id);
    expect(picks).toEqual(["novice", "novice", "master", "master"]);
    expect(pickOpponent("random", args, () => 0.999)?.sharedLangs).toEqual(["python"]);

    // Neither oneself nor someone without a common language will do.
    expect(pickOpponent("random", { ...args, candidates: [candidates[0], candidates[2]] })).toBeNull();
    expect(pickOpponent("random", { ...args, candidates: [] })).toBeNull();
  });

  it("pairs by rating once matchmaking is set to elo, wider the longer someone waits", () => {
    const base = { allowedLangs: ["cpp" as const], enqueuedAt: 0 };
    const me = { id: "me", userId: "uMe", rating: 1500, ...base };
    const far = { id: "far", userId: "uFar", rating: 1900, ...base };
    const close = { id: "close", userId: "uClose", rating: 1560, ...base };
    expect(pickOpponent("elo", { me, candidates: [far, close], now: 0 })?.opponent.id).toBe("close");
    expect(pickOpponent("elo", { me, candidates: [far], now: 0 })).toBeNull();
    // Asking again after a minute with the same ticket finds what was too far at first.
    expect(pickOpponent("elo", { me, candidates: [far], now: 60_000 })?.opponent.id).toBe("far");
  });

  it("counts a player as gone from when they left, or from the start if they never came", () => {
    expect(awaySince({ online: true, lastDisconnected: 0 }, 1000)).toBeNull();
    expect(awaySince({ online: false, lastDisconnected: 5000 }, 1000)).toBe(5000);
    expect(awaySince(undefined, 1000)).toBe(1000);
  });

  it("generates unambiguous 6-char join codes", () => {
    const code = generateJoinCode(new Uint8Array([0, 1, 2, 3, 4, 5]));
    expect(code).toMatch(/^[A-Z2-9]{6}$/);
  });
});
