import graderWasm from "../grader.wasm";
import { createGraderFromWasm, type GraderRuntime } from "./graderRuntime";

export { createGraderFromWasm, type GraderRuntime, type ProblemInputsSpec, type RawCaseOutput } from "./graderRuntime";

let cachedGrader: Promise<GraderRuntime> | null = null;

export function getGrader(): Promise<GraderRuntime> {
  if (!cachedGrader) {
    cachedGrader = createGraderFromWasm(graderWasm);
  }
  return cachedGrader;
}
