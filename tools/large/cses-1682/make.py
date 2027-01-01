ID = "cses/1682"
SIZE = "20,000 cities and 50,000 flights"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # One big circle through all cities with short forward jumps, so every city reaches every other (the answer is YES),
    # and a search from any city has to go all the way round. A search from every city does that 20,000 times.
    n = 20000 // divisor
    edges = [(i, i % n + 1) for i in range(1, n + 1)]
    edges += [(i, (i + 1) % n + 1) for i in range(1, n + 1)]
    edges += [(i, (i + 2) % n + 1) for i in range(1, n + 1, 2)]
    return f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
