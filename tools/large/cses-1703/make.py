from shared import line

ID = "cses/1703"
SIZE = "50,000 cities and about 61,000 flights"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: take away one city of a route after another and search again each time. One route through all 50,000 cities,
    # with a flight over four of every seven and some flights back.
    n = 50000 // divisor
    edges = [(i, i + 1) for i in range(1, n)]
    edges += [(i, i + 5) for i in range(2, n - 5, 7)]
    edges += [(i + 3, i) for i in range(5, n - 3, 11)]
    return "\n".join([f"{n} {len(edges)}", *(f"{a} {b}" for a, b in edges)]) + "\n"
