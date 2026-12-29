/* eslint-disable */
/**
 * Generated `api` utility.
 *
 * THIS CODE IS AUTOMATICALLY GENERATED.
 *
 * To regenerate, run `npx convex dev`.
 * @module
 */

import type * as auth from "../auth.js";
import type * as crons from "../crons.js";
import type * as execution from "../execution.js";
import type * as http from "../http.js";
import type * as lib_grader from "../lib/grader.js";
import type * as lib_graderRuntime from "../lib/graderRuntime.js";
import type * as lib_jobs from "../lib/jobs.js";
import type * as lib_matchEngine from "../lib/matchEngine.js";
import type * as lib_matchSettlement from "../lib/matchSettlement.js";
import type * as lib_names from "../lib/names.js";
import type * as lib_protocol from "../lib/protocol.js";
import type * as lib_runLimits from "../lib/runLimits.js";
import type * as lib_sandbox from "../lib/sandbox.js";
import type * as lib_vaultCodec from "../lib/vaultCodec.js";
import type * as matches from "../matches.js";
import type * as presence from "../presence.js";
import type * as users from "../users.js";
import type * as vault from "../vault.js";

import type {
  ApiFromModules,
  FilterApi,
  FunctionReference,
} from "convex/server";

declare const fullApi: ApiFromModules<{
  auth: typeof auth;
  crons: typeof crons;
  execution: typeof execution;
  http: typeof http;
  "lib/grader": typeof lib_grader;
  "lib/graderRuntime": typeof lib_graderRuntime;
  "lib/jobs": typeof lib_jobs;
  "lib/matchEngine": typeof lib_matchEngine;
  "lib/matchSettlement": typeof lib_matchSettlement;
  "lib/names": typeof lib_names;
  "lib/protocol": typeof lib_protocol;
  "lib/runLimits": typeof lib_runLimits;
  "lib/sandbox": typeof lib_sandbox;
  "lib/vaultCodec": typeof lib_vaultCodec;
  matches: typeof matches;
  presence: typeof presence;
  users: typeof users;
  vault: typeof vault;
}>;

/**
 * A utility for referencing Convex functions in your app's public API.
 *
 * Usage:
 * ```js
 * const myFunctionReference = api.myModule.myFunction;
 * ```
 */
export declare const api: FilterApi<
  typeof fullApi,
  FunctionReference<any, "public">
>;

/**
 * A utility for referencing Convex functions in your app's internal API.
 *
 * Usage:
 * ```js
 * const myFunctionReference = internal.myModule.myFunction;
 * ```
 */
export declare const internal: FilterApi<
  typeof fullApi,
  FunctionReference<any, "internal">
>;

export declare const components: {
  auth: import("@convex-dev/auth/_generated/component.js").ComponentApi<"auth">;
  authPassword: import("@convex-dev/auth/components/password/_generated/component.js").ComponentApi<"authPassword">;
  authUsername: import("@convex-dev/auth/components/username/_generated/component.js").ComponentApi<"authUsername">;
  daytona: import("@daytona/convex/_generated/component.js").ComponentApi<"daytona">;
  presence: import("@convex-dev/presence/_generated/component.js").ComponentApi<"presence">;
  rateLimiter: import("@convex-dev/rate-limiter/_generated/component.js").ComponentApi<"rateLimiter">;
};
