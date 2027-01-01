#!/usr/bin/env python3
"""Rates and tags the Meta Hacker Cup problems: writes ratings.tsv, and the tags in tags.tsv, of tools/packs/hacker_cup.

usage: tools/rate_hackercup.py           rate again from problems.json and readers.tsv
       tools/rate_hackercup.py --show    also print how good the readers are, each round, and how many problems got which rating

The contest publishes neither ratings nor, in what we have, how many solved a problem. So these are estimates on the Codeforces scale,
from two sources.

1. The readers, in readers.tsv: language models that worked out how each problem is solved, and rated and tagged it from that. They were not
   told where a problem came from, nor its round or points. Among the problems of each of the first eight readers were twelve of Codeforces
   (`cf/...`), whose official ratings are known. Those show that the readers rate hard problems too low, by a straight line that is taken
   off here, and how far off they still are then. None of the twelve is above 2800, so higher ratings rest on the line going on as it does below.
   The problems where reader and round were far apart, or that the reader could not solve, were read once more by another.
2. The round. Each has a span from its easiest to its hardest problem (SPANS), since the field shrinks from everybody to the
   25 finalists. The rounds of the first years were easier (EASIER). Within it counts the place in the round: half the order of the problems,
   half the points. The points of a round add up to 100, and its setters give more for what they think is harder. Whoever solves A2 has also
   solved A1, so a part counts with the points of the parts before it.

The rating is the mean of both, weighted by how sure each is (READER_OFF, ROUND_OFF). Somebody who knows a problem better can put it in BY_HAND.
"""
import collections
import json
import pathlib
import re
import statistics
import sys

PACKS = pathlib.Path(__file__).resolve().parent / "packs"
PACK = PACKS / "hacker_cup"
SPANS = {
    "qualification-round": (900, 2000),
    "practice-round": (900, 2000),
    "round-1": (1200, 2400),
    "round-2": (1500, 2800),
    "round-3": (1900, 3100),
    "final-round": (2200, 3500),
}
EASIER = ((2012, 300), (2014, 200), (2016, 100))  # up to this year, by so much
# How far off a reader is who knows the solution (as measured on the problems of Codeforces), is fairly confident of it, or guesses.
READER_OFF = {1: 150, 2: 250, 3: 400}
# How far off the round is: what is left of its distance to the readers without their own share.
ROUND_OFF = 360
BY_HAND = {}
HEAD = "# id\trating\tnote\n# Written by tools/rate_hackercup.py, which says how. The contest has no ratings: these are estimates on the Codeforces scale.\n"


def span_of(year, name):
    low, high = SPANS[re.sub(r"^round-1[abc]$", "round-1", name)]
    off = next((by for until, by in EASIER if year <= until), 0)
    return max(800, low - off), high - off


def places(problems):
    """Where each problem of one round stands between its easiest (0) and its hardest (1)."""
    ids = sorted(problems, key=lambda pid: problems[pid]["index"])
    worth, by_letter = {}, collections.Counter()
    for pid in ids:
        letter = problems[pid]["index"][0]
        by_letter[letter] += problems[pid]["points"] or 0
        worth[pid] = by_letter[letter]
    low, high = min(worth.values()), max(worth.values())
    out = {}
    for i, pid in enumerate(ids):
        order = i / max(1, len(ids) - 1)
        out[pid] = (order + (worth[pid] - low) / (high - low)) / 2 if high > low else order
    return out


def table(path):
    return [line.split("\t") for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]


def corrected(readings):
    """What takes off the readers' common error, as a function, and the known problems as (read, official)."""
    official = {row[0]: int(row[2]) for row in table(PACKS / "codeforces" / "official.tsv")}
    known = [(rating, official[pid[3:]]) for pid, rows in readings.items() if pid.startswith("cf/") for rating, _, _ in rows]
    slope, offset = statistics.linear_regression(*zip(*known))
    return (lambda rating: slope * rating + offset), known


def blend(rows, by_round, right):
    """The rating by all readers of a problem and its round. Two readers think alike, so the second does not make them surer."""
    weights = [READER_OFF[sure] ** -2 for _, sure, _ in rows]
    read = sum(w * right(rating) for w, (rating, _, _) in zip(weights, rows)) / sum(weights)
    w = max(weights) / (max(weights) + ROUND_OFF ** -2)
    return w * read + (1 - w) * by_round


def topics(rows):
    """Up to four tags: first those that all readers gave, then the others of whoever is surest."""
    best = min(rows, key=lambda row: row[1])[2]
    return sorted(best, key=lambda t: not all(t in tags for _, _, tags in rows))[:4]


def main():
    problems = json.loads((PACK / "problems.json").read_text())
    readings = collections.defaultdict(list)
    for pid, _, rating, sure, tags, _ in table(PACK / "readers.tsv"):
        readings[pid].append((int(rating), int(sure), tags.split(",")))
    if missing := [pid for pid in problems if pid not in readings]:
        sys.exit(f"readers.tsv says nothing about {len(missing)} problems: {', '.join(missing[:12])}")
    right, known = corrected(readings)
    show = "--show" in sys.argv[1:]
    if show:
        off = [right(read) - official for read, official in known]
        print(f"{len(known)} known problems, off by {statistics.mean(map(abs, off)):.0f} on average, spread {statistics.pstdev(off):.0f}")

    rounds = collections.defaultdict(dict)
    for pid, p in problems.items():
        rounds[p["year"], p["round"]][pid] = p
    rated, apart = {}, []
    for (year, name), members in rounds.items():
        low, high = span_of(year, name)
        for pid, place in places(members).items():
            by_round = low + (high - low) * place
            apart.append(right(readings[pid][0][0]) - by_round)
            rated[pid] = BY_HAND.get(pid) or min(3500, max(800, int(blend(readings[pid], by_round, right) / 100 + 0.5) * 100))
        if show:
            print(year, name, " ".join(f"{problems[pid]['index']}:{rated[pid]}" for pid in members))

    def note(pid):
        p = problems[pid]
        read = " and ".join(str(rating) for rating, _, _ in readings[pid])
        return f"read as {read}; {p['round'].replace('-', ' ')}, problem {p['index']}, {p['points']} points"

    (PACK / "ratings.tsv").write_text(HEAD + "".join(f"{pid}\t{rated[pid]}\t{note(pid)}\n" for pid in problems))
    briefs = {row[0]: row[2] if len(row) > 2 else "" for row in table(PACK / "tags.tsv")}
    (PACK / "tags.tsv").write_text("# id\ttags\tbrief\n" + "".join(f"{pid}\t{','.join(topics(readings[pid]))}\t{briefs.get(pid, '')}\n" for pid in problems))
    print(f"{len(rated)} problems rated, from {min(rated.values())} to {max(rated.values())}")
    if show:
        print(f"first readers and rounds are {statistics.pstdev(apart):.0f} apart")
        for rating, n in sorted(collections.Counter(rated.values()).items()):
            print(f"{rating:5} {'#' * n}")


if __name__ == "__main__":
    main()
