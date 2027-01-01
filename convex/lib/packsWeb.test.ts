import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { listTrialProblems } from "./protocol";

interface WebPack {
  readonly id: string;
  readonly problems: ReadonlyArray<{ readonly id: string; readonly samples?: number; readonly tests?: string[][] }>;
}

/** The packs as they are built into the page, out of the two Blood constants that hold them. */
function webPacks(): WebPack[] {
  return ["packs_web.blood", "contest_packs_web.blood"].flatMap((file) => {
    const text = fs.readFileSync(path.resolve(__dirname, "../../app/web", file), "utf8");
    return JSON.parse(text.slice(text.indexOf('r#"') + 3, text.lastIndexOf('"#'))) as WebPack[];
  });
}

describe("the packs in the page", () => {
  it("have no hidden input, and only zeros for hidden answers", () => {
    let hidden = 0;
    for (const pack of webPacks()) {
      for (const problem of pack.problems) {
        for (const [input, answer] of (problem.tests ?? []).slice(problem.samples ?? 0)) {
          expect(input, `${pack.id}/${problem.id}`).toBe("");
          expect(answer, `${pack.id}/${problem.id}`).toMatch(/^[0\s]*$/);
          hidden += 1;
        }
      }
    }
    expect(hidden).toBe(listTrialProblems().reduce((sum, { meta }) => sum + meta.hiddenCount, 0));
  });
});
