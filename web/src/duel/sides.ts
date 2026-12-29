import type { DuelPlayer } from "./useDuel";

export type Side = "blue" | "red";

/** Blue is seat 0, on the left of the ring. */
export function sideOf(player: Pick<DuelPlayer, "seat">): Side {
  return player.seat === 0 ? "blue" : "red";
}
