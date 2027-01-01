#!/usr/bin/env python3
"""Estimates Codeforces-scale ratings for the Meta Hacker Cup problems and writes tools/packs/hacker_cup/ratings.tsv.

usage: tools/rate_hackercup.py           rate again from tools/packs/hacker_cup/problems.json
       tools/rate_hackercup.py --show    also print each round, and how many problems got which rating

The contest publishes neither ratings nor, in what we have, how many solved a problem, so these are rougher than those of
tools/rate_codejam.py. They rest on two things that are known:

1. The round. Each has a span from its easiest to its hardest problem (SPANS), since the field shrinks from everybody to the
   25 finalists. The rounds of the first years were easier (EASIER).
2. The place in the round: half the order of the problems, half the points. The points of a round add up to 100, and its setters
   give more for what they think is harder. Whoever solves A2 has also solved A1, so a part counts with the points of the parts before it.

Somebody who knows a problem better can put it in BY_HAND.
"""
import collections
import json
import pathlib
import re
import sys

PACK = pathlib.Path(__file__).resolve().parent.parent / "tools" / "packs" / "hacker_cup"
SPANS = {
    "qualification-round": (900, 2000),
    "practice-round": (900, 2000),
    "round-1": (1200, 2400),
    "round-2": (1500, 2800),
    "round-3": (1900, 3100),
    "final-round": (2200, 3500),
}
EASIER = ((2012, 300), (2014, 200), (2016, 100))  # up to this year, by so much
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


def main():
    problems = json.loads((PACK / "problems.json").read_text())
    rounds = collections.defaultdict(dict)
    for pid, p in problems.items():
        rounds[p["year"], p["round"]][pid] = p
    rated = {}
    for (year, name), members in rounds.items():
        low, high = span_of(year, name)
        for pid, place in places(members).items():
            rated[pid] = BY_HAND.get(pid) or int((low + (high - low) * place) / 100 + 0.5) * 100
        if "--show" in sys.argv[1:]:
            print(year, name, " ".join(f"{problems[pid]['index']}:{rated[pid]}" for pid in members))
    note = lambda p: f"{p['round'].replace('-', ' ')}, problem {p['index']}, {p['points']} points"
    (PACK / "ratings.tsv").write_text(HEAD + "".join(f"{pid}\t{rated[pid]}\t{note(p)}\n" for pid, p in problems.items()))
    print(f"{len(rated)} problems rated, from {min(rated.values())} to {max(rated.values())}")
    if "--show" in sys.argv[1:]:
        for rating, n in sorted(collections.Counter(rated.values()).items()):
            print(f"{rating:5} {'#' * n}")


if __name__ == "__main__":
    main()
