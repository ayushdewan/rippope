import { useSyncExternalStore } from "react";

let night = 0;
const listeners = new Set<() => void>();

/** Takes in how much of the night the amphitheatre shows, from 0 to 1. The app knows the hour and what the player prefers. */
export function setNight(to: number): void {
  if (to === night) return;
  night = to;
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useNight(): number {
  return useSyncExternalStore(subscribe, () => night);
}
