#!/usr/bin/env python3
"""Rates the 710 Code Jam problems on the Codeforces scale and writes tools/packs/codejam/ratings.tsv.

usage: tools/rate_codejam.py                 rate again from problems.json and the taggers' ratings kept in ratings.tsv
       tools/rate_codejam.py --tags DIR      take the taggers' ratings from DIR/tag1.tsv to DIR/tag12.tsv
       tools/rate_codejam.py --raw DIR       take the solve counts from DIR/<id>.txt, for when problems.json is not there yet
       tools/rate_codejam.py --show          also print the fit, the distribution and the largest disagreements

The archive has no ratings, so these are estimates from two sources.

1. The prior: how many solved the whole problem. The solve rate on a page is relative to the rows of that round's scoreboard. Up to 2017,
   and to 2018 in Kick Start, these are the entrants with at least one right answer. Later they are all who took part, and from 2019 also
   some rows without any verdict, whose share is taken off (BLANK). A Codeforces rating is the strength that solves a problem half the time, so for a field
   of known strength the count gives the rating: we look for the b where the expected number of solvers, summed over the field with the
   Elo curve 1 / (1 + 10^((b - r) / 400)), is the real number.
   The strength of the fields was measured on 25 scoreboards (MEASURED). The first page of a scoreboard holds up to 5000 rows, so for most
   rounds it is the whole field, and names carry the colour of the highest Codeforces rank as of 2023-06-01 (TopCoder's for 2008 and 2009).
   A colour counts as the middle of its rank less 100, since a highest rank flatters. The strength of names without a colour and the
   difficulty of the problems were then fitted together to who solved what. Other rounds are read off between these in field().
2. The taggers: twelve readers who rated each problem from its statement and analysis. Each has an offset against the prior, which is taken
   off, and a spread, which says how much the reader counts for.

The rating is the mean of both, weighted by how sure each is. Problems where the two were 500 or more apart, or where hardly anybody
solved the problem, were read again by hand. Those ratings are in BY_HAND with the reason, and win.
"""
import json
import math
import pathlib
import re
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACK = ROOT / "tools" / "packs" / "codejam"

# Mean and spread of the strength of a whole field, as fitted to its scoreboard.
MEASURED = {
    "2008r1a": (1512, 285), "2011r1b": (1542, 312), "2014r1c": (1605, 243), "2017r1a": (1696, 296),
    "2009r2": (1772, 293), "2013r2": (1922, 275), "2016r2": (1972, 334), "2021r2": (1968, 398),
    "2010r3": (2007, 279), "2015r3": (2260, 315), "2021r3": (2348, 340), "2019wf": (2940, 210),
    "2010qr": (1313, 331), "2018iow": (1333, 300), "2023b": (1606, 396), "2023d": (2017, 600),
    "ks2013a": (1483, 233), "ks2015a": (1448, 249), "ks2017f": (1530, 254), "ks2019c": (1457, 393), "ks2020h": (1265, 420),
}
# Five of the 25 show only the best 5000 of a larger field, and the rest was filled in from the solve counts. That worked for 2010qr.
# For 2021qr, 2022r1a, ks2021b and ks2022h it is a guess, so field() rounds their numbers towards the neighbouring years.

# Finalists, by year. Measured in 2019, before that led down with the strength of the third round they came from.
FINALS = {2008: 2300, 2009: 2550, 2010: 2570, 2011: 2620, 2012: 2690, 2013: 2730, 2014: 2780, 2015: 2810, 2016: 2850, 2017: 2900,
          2018: 2920, 2019: 2940, 2020: 2970, 2021: 3000, 2022: 3000}
SECOND = {2008: 1740, 2009: 1772, 2010: 1810, 2011: 1850, 2012: 1890, 2013: 1922, 2014: 1935, 2015: 1955, 2016: 1972, 2017: 1985,
          2018: 1970, 2019: 1970, 2020: 1965, 2021: 1968, 2022: 1980}
THIRD = {2008: 1850, 2009: 1990, 2010: 2007, 2011: 2060, 2012: 2110, 2013: 2160, 2014: 2210, 2015: 2260, 2016: 2290, 2017: 2310,
         2018: 2330, 2019: 2335, 2020: 2340, 2021: 2348, 2022: 2345}
KICK_START = {2013: 1483, 2014: 1460, 2015: 1448, 2016: 1480, 2017: 1530, 2018: 1530, 2019: 1400, 2020: 1260, 2021: 1230, 2022: 1180}
# Share of the rows without any verdict: 336 of 3084 in ks2019c, 315 of 4680 in ks2020h, 396 of 1341 in 2023b, 143 of 362 in 2023d.
BLANK = {"ks2019": 0.11, "ks2020": 0.07, "ks2021": 0.14, "ks2022": 0.20, "2023a": 0.20, "2023b": 0.30, "2023c": 0.35, "2023d": 0.40,
         "2020iow": 0.10, "2021iow": 0.15, "2022iow": 0.20}

# id: (rating, why). Read by hand: the 30 problems where the prior and the tagger were 500 or more apart, the 42 more that at most three
# people solved, and four the taggers were unsure of. Those of them that are not in this table were read too, and the blend stands.
BY_HAND = {
    "2008r4a-A": (1400, "grow the birds' box by one point and look for a known non-bird in it"),
    "2008r4a-B": (2200, "plain search once you see that wars end within days, and seeing that is all the difficulty"),
    "2008r4b-D": (2700, "nobody solved it: the game on an undirected graph is known, but it needs a matching in a general graph"),
    "2009r3-D": (2700, "digit counting of palindromes by parity with 100 digits, long rather than deep, and last in its round"),
    "2009wf-F": (2800, "areas lit by two lamps, which can also be integrated numerically"),
    "2010r2-D": (2900, "circles through one point, so an inversion makes it a convex hull"),
    "2010wf-E": (3200, "nobody solved it: few directions and lengths matter, then a careful search over pairs of pegs"),
    "2010wf-F": (3400, "nobody solved it: patterns have to be found and proved by experiment"),
    "2011r1a-C": (2800, "dp after sorting cards into four kinds, solved by 3 because it came last in a first round"),
    "2011r3-D": (2900, "fill in the half with fewer unknown digits and take a root modulo a power of two or a real one"),
    "2011wf-B": (2900, "Dijkstra for the water levels, and many equal days taken in one step"),
    "2011wf-C": (3200, "nobody solved it: a counter carried along by a tiny machine within a tight number of moves"),
    "2012r2-D": (3000, "nobody solved it, but only in a second round: moves that stay safe never hurt, then a simulation for each cave"),
    "2012r3-D": (3200, "a covering path as a flow over all substrings, both parts are heavy"),
    "2012wf-D": (2800, "a formula for the turns, then for each direction only the outermost stars matter"),
    "2012wf-E": (3100, "nobody solved it: meet in the middle over the states of half the clearings"),
    "2013r1a-A": (1300, "a binary search or a root, the large set was lost to overflow"),
    "2013r2-D": (3000, "first multiple that falls into a range, by a Euclid-like recursion on big numbers"),
    "2013r3-D": (2600, "expected value over intervals of a circle, dp in cubic time"),
    "2013wf-E": (2500, "nobody solved it, but it is one subtraction of counts and a Fenwick tree over non-increasing subsequences"),
    "2014r2-D": (2300, "counting per trie node by inclusion and exclusion, few got to it"),
    "2014r3-D": (3000, "nobody solved it: game on paths of a tree with a quadratic number of states"),
    "2014wf-A": (1800, "rows are of two kinds only, then count the swaps"),
    "2014wf-B": (2100, "at most four swaps to try at each of twelve sizes"),
    "2014wf-E": (2900, "turn the question round to how many foods fit into so many days, which is a sum of binomials"),
    "2014wf-F": (3100, "nobody solved it: search for the share won and test it with a dp over the money"),
    "2015wf-C": (2300, "the best pair of points is next to each other after sorting, short once seen"),
    "2015wf-D": (2900, "a minimum cut over layers of distance"),
    "2015wf-E": (2600, "the order of resetting each ingredient gives a dp over subsets"),
    "2015wf-F": (3400, "nobody solved it: simulation of nested loops with a lot of cases"),
    "2016wf-E": (3200, "a numerical shortest path in a field, unusual more than deep"),
    "2017wf-E": (3200, "nobody solved it: a hard argument with a graph search of few lines at the end"),
    "2017wf-F": (3300, "nobody solved it: doubling over reachable distances, with big numbers"),
    "2018wf-D": (3100, "each laser covers one of two mirrored intervals of time, exact angles and a dp over them"),
    "2018wf-E": (3200, "a proof about when the others can keep us from learning, then taking duelists away until nothing changes"),
    "2019iow-D": (2400, "nobody solved it in a small field: find a strong word by playing the robot's own words back"),
    "2019wf-C": (3300, "the sum of two or three palindromes digit by digit from both ends"),
    "2019wf-E": (3200, "one of a few odd segments has to be found by halving or by random turns"),
    "2020r2-D": (3100, "shortest walks between brackets by divide and conquer, last in a second round"),
    "2020wf-C": (3200, "patterns of digits under all permutations, and the time is tight"),
    "2020wf-D": (3300, "nobody solved it: furthest partners are monotone only within half a circle, and the ten best are asked"),
    "2021qr-B": (1300, "a dp over two letters, but the set with negative costs was called extra credit and its verdict hidden"),
    "2021r3-C": (3100, "a triangulation that has to contain two given segments, with a hundred thousand points"),
    "2021wf-C": (2900, "a game against a greedy judge, many strategies win often enough"),
    "2021wf-E": (3200, "nobody solved it: descents in an infinite tree with powers of a matrix"),
    "2022r2-B": (2100, "count both shapes column by column, hard only in trusting that one contains the other"),
    "2022r2-D": (2800, "a dp over both kinds of balls that has to be brought down from quadratic"),
    "2022wf-E": (3300, "nobody solved it: a constructive proof with several cases about points on one line"),
    "2023b-D": (1900, "articulation points of the graph of lines and stations"),
    "2023b-E": (2000, "peel a functional graph, then treat each cycle once"),
    "2023d-C": (2500, "a backward game search from each finish until nothing changes, few of this mixed field tried"),
    "ks2013b-B": (1400, "nested comments with a counter, the one large file was failed by all, so the count says nothing"),
    "ks2015a-C": (1600, "all shortest paths among 100 offices and one comparison for each road"),
    "ks2015d-D": (2500, "greedy feeding and a cycle over days, all in the details"),
    "ks2016b-C": (1700, "sweep over the ends and count what only one interval covers"),
    "ks2016e-D": (2600, "try the pieces that may move, for three of them, in quadratic time"),
    "ks2017e-C": (2600, "two ways to cover three points with a chain of circles, then a nested search"),
    "ks2018f-C": (2400, "the answer differs from the longest length by little, so the search stays short"),
    "ks2019a-C": (2500, "the booking that gets most seats goes last, kept up with a tree over the seats"),
    "ks2019d-A": (1500, "parity only, the answer lies between the first and the last odd number"),
    "ks2019d-C": (2100, "warehouse in the median and the cheapest half on each side with heaps"),
    "ks2019e-B": (1700, "sort by ratio, prefix sums and a binary search for each day"),
    "ks2019e-C": (1700, "an odd part with few divisors, counted with a sieve over the range"),
    "ks2019f-B": (1700, "count the subsets of at most five skills in a hash map"),
    "ks2019g-A": (1300, "a harmonic sum over multiples"),
}

# Which rounds each tagger read.
TAGGERS = {
    1: "2023d 2021qr 2019qr 2017r3 2016r1a 2014r3 2013r1b 2012qr 2010r1b 2008r4c ks2022f ks2021b ks2019f ks2018c ks2016c ks2014a",
    2: "2023c 2021iow 2019r1c 2018r1c 2017r1b 2016qr 2014r2 2012r3 2011qr 2009r1a 2008qr ks2021g ks2020c ks2018h ks2017c ks2014d",
    3: "2023b 2020wf 2019iow 2017r2 2016iow 2014r1c 2013r1a 2011wf 2009r1c 2008r3 ks2021f ks2020b ks2018g ks2017b ks2015b",
    4: "2023a 2020r3 2019r1b 2018r1b 2017r1a 2015wf 2013wf 2011r1c 2010r1a 2008r4b ks2022e ks2021a ks2019e ks2018b ks2016b ks2013b",
    5: "2022wf 2020r2 2019r1a 2018r1a 2017qr 2015r3 2013r3 2011r3 2010qr 2008r4a ks2022d ks2020h ks2019d ks2018a ks2016a ks2013a",
    6: "2022r3 2021r1c 2020r1b 2018wf 2017iow 2015r2 2014qr 2012r1b 2010wf 2008r2 ks2021e ks2020a ks2018f ks2017a ks2015a",
    7: "2022r2 2021r1b 2020r1a 2018r3 2017r1c 2016r1b 2015r1a 2014iow 2012r2 2010r3 2009qr ks2022h ks2021d ks2019h ks2018e ks2016e ks2014c",
    8: "2022r1c 2021wf 2019r3 2018qr 2016r3 2015qr 2013r2 2011r2 2009wf ks2022g ks2021c ks2019g ks2018d ks2016d ks2014b",
    9: "2022r1b 2021r3 2020qr 2018pr 2016r2 2015iow 2013r1c 2012r1a 2010r2 2008wf ks2022c ks2020g ks2019c ks2017g ks2015e ks2013_pr",
    10: "2022r1a 2021r2 2020iow 2018r2 2016wf 2014wf 2012r1c 2011r1b 2009r3 2008r1c ks2022b ks2020f ks2019b ks2017f ks2015_pr",
    11: "2022qr 2020r1c 2019r2 2018iow 2016r1c 2015r1c 2014r1b 2013qr 2011r1a 2009r2 2008r1b ks2022a ks2020e ks2019a ks2017e ks2015d",
    12: "2022iow 2021r1a 2019wf 2017wf 2015r1b 2014r1a 2012wf 2010r1c 2009r1b 2008r1a ks2021h ks2020d ks2019_pr ks2017d ks2015c",
}

HEAD = """# id	rating	prior	tagger's	solved	tried
# Written by tools/rate_codejam.py, which says how. The archive has no ratings: these are estimates on the Codeforces scale.
# solved counts right answers to the whole problem, tried is what the archive's solve rates are relative to.
"""


def field(rnd, entrants):
    """Mean and spread of the strength of the people in a round."""
    if rnd in MEASURED:
        return MEASURED[rnd]
    kind = "ks" if rnd.startswith("ks") else rnd[4:]
    year = int(rnd[2:6] if kind == "ks" else rnd[:4])
    # The more people take part, the more beginners are among them.
    crowd = lambda usual, step: step * math.log10(max(entrants, 1) / usual)
    if kind == "ks":
        if rnd.endswith("_pr"):
            return (1400, 280) if year < 2018 else (1300, 380)
        return (KICK_START[year], 250) if year < 2019 else (KICK_START[year] - crowd(5000, 300), 420)
    if kind == "pr":
        return 1300, 380
    if kind == "iow":
        return (1333, 300) if year < 2020 else (1100, 400)
    if kind == "qr":
        # 1313 in 2010 with 10195 people, and about 1200 for the largest.
        return 1313 - max(0, crowd(10195, 170)), 331 + max(0, crowd(10195, 170))
    if kind in ("r1a", "r1b", "r1c"):
        # The best 1000 to 1500 of 1A do not come back for 1B and 1C.
        later = 0 if kind == "r1a" else 30
        if year < 2018:
            return 1512 + 20 * (year - 2008) - later - max(0, crowd(4500, 500)), 250 if kind == "r1c" else 295
        return 1300 - crowd(11244, 500) - later, 420
    if kind == "r2":
        return SECOND[year], 285 if year < 2014 else 334 if year < 2018 else 380
    if kind == "r3":
        return THIRD[year], 280 if year < 2013 else 315 if year < 2018 else 340
    if kind in ("r4a", "r4b", "r4c"):
        return 2050, 280
    if kind == "wf":
        return FINALS[year], 250 if year == 2008 else 210
    # The farewell rounds, easiest first.
    return {"a": (1180, 430), "c": (1850, 500)}[kind]


def prior(rnd, solved, tried):
    """The rating at which somebody in this field has an even chance to solve the problem. With nobody it is only a lower bound."""
    mean, spread = field(rnd, tried)
    there = tried * (1 - BLANK.get(rnd, BLANK.get(rnd[:6], 0)))
    share = min(max(solved, 0.4) / there, 0.995)
    points = [i / 10 for i in range(-40, 41)]
    weights = [math.exp(-p * p / 2) for p in points]
    low, high = -1000, 6000
    while high - low > 1:
        b = (low + high) / 2
        got = sum(w / (1 + 10 ** ((b - mean - p * spread) / 400)) for p, w in zip(points, weights)) / sum(weights)
        low, high = (b, high) if got > share else (low, b)
    return min(max(low, 600), 3700)


def solve_counts(raw):
    """{id: (solved the whole problem, entrants)}. Entrants are worked out from the rates, which all are of the same number in a round."""
    sets = {}
    if raw:
        for path in sorted(pathlib.Path(raw).glob("*.txt")):
            if "-analysis-" not in path.name:
                part = re.search(r"\nSOLVED\n(.*?)\n\nSTATEMENT", path.read_text(), re.S)
                sets[path.stem] = [(int(n), float(r)) for n, r in re.findall(r": (\d+) correct solutions? \(([\d.]+)%", part[1])]
    else:
        for pid, p in json.loads((PACK / "problems.json").read_text()).items():
            sets[pid] = [(s["solved"], s["rate"] or 0) for s in p["sets"]]
    entrants = {}
    for pid, counts in sets.items():
        # The largest count gives the least rounding error.
        entrants[pid.rsplit("-", 1)[0]] = max(entrants.get(pid.rsplit("-", 1)[0], (0, 0)), *[(n, round(n / r * 100)) for n, r in counts if r > 0])
    return {pid: (counts[-1][0], entrants[pid.rsplit("-", 1)[0]][1]) for pid, counts in sets.items()}


def kind_of(rnd):
    """Rounds whose fields were guessed together, so that one correction fits them all."""
    if rnd.endswith("pr"):
        return "practice"
    if rnd.startswith("ks"):
        return rnd[:6]
    if rnd.startswith("2023"):
        return "farewell"
    return "semifinal" if rnd[4:6] == "r4" else rnd[4:6]


def fit(priors, told):
    """Splits the taggers' differences from the prior into a part by kind of round and a part by tagger. Returns both and each tagger's spread.

    The large set allowed one try with a hidden verdict in most years, so fewer solved a problem than would have on Codeforces. Fields were
    also not known equally well. The part by kind takes that off the prior. With few problems it counts less than in full."""
    # The ends of the scale and problems nobody solved say nothing about an offset.
    use = [(pid, kind_of(pid.rsplit("-", 1)[0]), who, rating - priors[pid][0]) for pid, (who, rating) in told.items()
           if priors[pid][1] > 0 and 850 < priors[pid][0] < 3500 and rating > 800]
    shift, offset = dict.fromkeys({u[1] for u in use}, 0), dict.fromkeys({u[2] for u in use}, 0)
    for _ in range(20):
        for k in shift:
            got = [d - offset[who] for _, kind, who, d in use if kind == k]
            shift[k] = statistics.median(got) * len(got) / (len(got) + 3)
        for w in offset:
            offset[w] = statistics.median([d - shift[kind] for _, kind, who, d in use if who == w])
        middle = statistics.mean(offset.values())
        offset = {w: o - middle for w, o in offset.items()}
    spread = {w: statistics.pstdev([d - shift[kind] - offset[w] for _, kind, who, d in use if who == w]) for w in offset}
    return shift, offset, spread


def blend(corrected, solved, rating, offset, spread):
    """Mean of the two, each counted by the inverse of its variance. The prior is off by about 100, and by more when few solved the problem."""
    doubt = 100 ** 2 + 250 ** 2 / max(solved, 0.5)
    trust = max(60 ** 2, spread ** 2 - 100 ** 2)
    return (corrected / doubt + (rating - offset) / trust) / (1 / doubt + 1 / trust)


def scale(x):
    return min(3500, max(800, int(x / 100 + 0.5) * 100))


def main():
    args = sys.argv[1:]
    option = lambda name: args[args.index(name) + 1] if name in args else None
    counts = solve_counts(option("--raw"))
    priors = {pid: (prior(pid.rsplit("-", 1)[0], *c), c[0]) for pid, c in counts.items()}
    told = {}
    if option("--tags"):
        for i in range(1, 13):
            path = pathlib.Path(option("--tags")) / f"tag{i}.tsv"
            for line in path.read_text().splitlines() if path.exists() else []:
                cells = line.split("\t")
                if cells[0] in counts:
                    told[cells[0]] = (i, int(cells[2]))
    elif (PACK / "ratings.tsv").exists():
        by_round = {r: i for i, rounds in TAGGERS.items() for r in rounds.split()}
        for line in (PACK / "ratings.tsv").read_text().splitlines():
            cells = line.split("\t")
            if cells[0] in counts and cells[3]:
                told[cells[0]] = (by_round[cells[0].rsplit("-", 1)[0]], int(cells[3]))
    shift, offset, spread = fit(priors, told) if told else ({}, {}, {})
    rows, far = [], []
    for pid, (solved, tried) in counts.items():
        corrected = priors[pid][0] + shift.get(kind_of(pid.rsplit("-", 1)[0]), 0)
        rating = corrected
        if pid in told:
            who, said = told[pid]
            rating = blend(corrected, solved, said, offset[who], spread[who])
            far.append((abs(said - offset[who] - min(max(corrected, 800), 3500)), pid, scale(corrected), said))
        rating = BY_HAND[pid][0] if pid in BY_HAND else scale(rating)
        rows.append((pid, rating, scale(priors[pid][0]), told[pid][1] if pid in told else "", solved, tried))
    (PACK / "ratings.tsv").write_text(HEAD + "".join("\t".join(map(str, r)) + "\n" for r in rows))
    print(f"{len(rows)} problems rated, {len(told)} of them with a tagger's rating, {len(BY_HAND)} by hand")
    if "--show" in args:
        print("correction by kind:", {k: round(v) for k, v in sorted(shift.items())})
        print("offset and spread by tagger:", {w: (round(offset[w]), round(spread[w])) for w in sorted(offset)})
        for low in range(800, 3600, 100):
            n = sum(r[1] == low for r in rows)
            print(f"{low:5} {n:4} {'#' * n}")
        print("largest disagreements (corrected prior, tagger, final):")
        final = {r[0]: r[1] for r in rows}
        for gap, pid, a, b in sorted(far, reverse=True)[:40]:
            print(f"  {pid:12} {a:5} {b:5} {final[pid]:5}{'  by hand' if pid in BY_HAND else ''}")


if __name__ == "__main__":
    main()
