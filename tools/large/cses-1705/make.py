from shared import Dice

ID = "cses/1705"
SIZE = "40,000 cities and 30,000 queries"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: a search for each query. The map is one long chain, a and b lie at its two ends and every forbidden city is another one.
    # A few short cuts keep it from being a tree. Nearly every city still splits the map, so knowing the cut cities does not help:
    # c lies between a and b (the search walks half of the way to c, NO) or outside them (it walks all the way to b, YES).
    n, q = 40000 // divisor, 30000 // divisor
    roads = [(i, i + 1) for i in range(1, n)] + [(i, i + 2) for i in range(5, n - 2, 100)]
    end = n // 10
    queries = []
    for i in range(q):
        a = 1 + end // 2 + i * 7 % (end // 2)
        b = n - end + i * 11 % (end // 2)
        kind = i % 5
        if kind < 3:
            c = end + i * 13 % (n - 2 * end)
        elif kind == 3:
            c = 1 + i * 3 % (end // 2)
        else:
            c = n - end // 2 + i * 3 % (end // 2)
        if i % 2:
            a, b = b, a
        queries.append(f"{a} {b} {c}\n")
    return f"{n} {len(roads)} {q}\n" + "".join(f"{a} {b}\n" for a, b in roads) + "".join(queries)
