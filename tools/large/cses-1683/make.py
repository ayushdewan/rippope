ID = "cses/1683"
SIZE = "70,000 planets and 84,000 teleporters"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Two long chains of small kingdoms, one leading to higher planet numbers and one to lower ones. Searching from one
    # planet for each kingdom walks the rest of a chain every time, whether it looks forwards or backwards first.
    half = 35000 // divisor
    n = 2 * half
    edges = [(i, i + 1) for i in range(1, half)]
    edges += [(i + 1, i) for i in range(half + 1, n)]
    edges += [(i + 1, i) for i in range(1, half, 5)]
    edges += [(i, i + 1) for i in range(half + 1, n, 5)]
    return f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
