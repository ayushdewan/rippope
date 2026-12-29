/** Whoever uses the browser without an account. The site kept its texts here before there were accounts, too. */
const GUEST_SHELF = "rippope/";

/**
 * The texts that this browser keeps for one account, or for guests. Every account has a shelf of its own, so nobody
 * finds, or takes into their account, what someone else wrote in the same browser.
 */
export class Shelf {
  private readonly prefix: string;
  /** For each text that the cloud may not have yet, the version there that it was built on, or 0. */
  private readonly unsyncedKey: string;

  constructor(accountId: string | null) {
    this.prefix = accountId === null ? GUEST_SHELF : `rippope@${accountId}/`;
    this.unsyncedKey = `rippope-unsynced@${accountId ?? ""}`;
  }

  entries(): Map<string, string> {
    const out = new Map<string, string>();
    try {
      for (const fullKey of Object.keys(localStorage)) {
        if (!fullKey.startsWith(this.prefix)) continue;
        const text = localStorage.getItem(fullKey);
        if (text !== null) out.set(fullKey.slice(this.prefix.length), text);
      }
    } catch {
      return out;
    }
    return out;
  }

  /** Keeps `text`, or says why it could not. */
  write(key: string, text: string): string | null {
    try {
      localStorage.setItem(this.prefix + key, text);
      return null;
    } catch (err) {
      const name = err instanceof Error ? err.name : "";
      if (name === "QuotaExceededError" || name === "NS_ERROR_DOM_QUOTA_REACHED") {
        return "Browser storage is full";
      }
      return "Browser storage is unavailable";
    }
  }

  drop(key: string): void {
    try {
      localStorage.removeItem(this.prefix + key);
    } catch {
      return;
    }
  }

  unsynced(): Map<string, number> {
    try {
      const parsed = JSON.parse(localStorage.getItem(this.unsyncedKey) ?? "{}") as unknown;
      if (parsed && typeof parsed === "object") {
        return new Map(Object.entries(parsed).filter((e): e is [string, number] => typeof e[1] === "number"));
      }
    } catch {
      return new Map();
    }
    return new Map();
  }

  markUnsynced(key: string, builtOn: number): void {
    const all = this.unsynced();
    if (all.get(key) !== builtOn) this.writeUnsynced(all.set(key, builtOn));
  }

  markSynced(key: string): void {
    const all = this.unsynced();
    if (all.delete(key)) this.writeUnsynced(all);
  }

  private writeUnsynced(all: Map<string, number>): void {
    try {
      if (all.size === 0) localStorage.removeItem(this.unsyncedKey);
      else localStorage.setItem(this.unsyncedKey, JSON.stringify(Object.fromEntries(all)));
    } catch {
      return;
    }
  }
}

/** Whether `key` holds a program, and not progress or test cases, which the server knows how to merge. */
export function isCode(key: string): boolean {
  return /^(drafts|solutions|matches)\//.test(key);
}

/**
 * One text for two versions of a program, so that neither is lost: `mine` as it is, and `theirs` below it in comments.
 * If one holds all of the other, that one is enough.
 */
export function keepBoth(key: string, mine: string, theirs: string): string {
  if (mine.includes(theirs.trim())) return mine;
  if (theirs.includes(mine.trim())) return theirs;
  const mark = key.endsWith(".py") ? "#" : "//";
  const aside = theirs
    .trimEnd()
    .split("\n")
    .map((line) => `${mark} ${line}`.trimEnd());
  return [
    mine.trimEnd(),
    "",
    `${mark} ---- Your account had another version, kept here: ----`,
    ...aside,
    "",
  ].join("\n");
}
