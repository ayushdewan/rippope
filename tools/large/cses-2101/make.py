from shared import Dice, line

ID = "cses/2101"
SIZE = "50,000 cities and 40,000 queries"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # The useful roads form one path 1-2-...-(n-200). Each query joins a city near one end with a city near the other,
    # so walking the path or the forest takes at least 4/5 of it. The days are shuffled within short stretches, the
    # stretches rise along the path, so the answer changes from query to query.
    n, q, dice = 50000 // divisor, 40000 // divisor, Dice(2101)
    last = n - 200 // divisor
    roads = []
    for start in range(1, last, 100):
        piece = list(range(start, min(start + 100, last)))
        piece.reverse()
        roads += [f"{v} {v + 1}" for v in piece]
    tenth = last // 10
    queries = []
    for i in range(q):
        a, b = 1 + i * 7 % tenth, last - (i * 13 + i // 1000) % tenth
        if i % 100 == 99:
            b = last + 1 + i // 100 % (n - last)  # never reached
        queries.append(f"{a} {b}" if i % 2 else f"{b} {a}")
    return "\n".join([f"{n} {len(roads)} {q}", *roads, *queries]) + "\n"
