import { cronJobs } from "convex/server";
import { internal } from "./_generated/api";

const crons = cronJobs();

crons.hourly(
  "prune expired execution artifacts and traces",
  { minuteUTC: 17 },
  internal.execution.pruneExpiredArtifacts,
);

crons.hourly(
  "prune stale matchmaking queue tickets and waiting rooms",
  { minuteUTC: 42 },
  internal.matches.pruneStaleMultiplayer,
);

crons.daily(
  "gc stale unlinked guest accounts",
  { hourUTC: 4, minuteUTC: 15 },
  internal.execution.gcStaleGuests,
);

export default crons;
