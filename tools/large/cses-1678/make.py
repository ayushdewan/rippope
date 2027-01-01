ID = "cses/1678"
SIZE = "100,000 cities and 80,000 flights"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Two long one-way chains lead into one round trip of 1,000 cities: one chain climbs from city 1, the other comes down
    # from the last city, and the round trip has numbers in the middle. A search from each city in turn, from either
    # end, walks a whole chain tens of thousands of times before it starts in the round trip.
    n, chain, ring = 100000 // divisor, 40000 // divisor, 1000 // divisor
    first = n // 2
    edges = [(i, i + 1) for i in range(1, chain)]
    edges += [(i, i - 1) for i in range(n, n - chain + 1, -1)]
    edges += [(chain, first), (n - chain + 1, first + ring // 2)]
    edges += [(first + i, first + (i + 1) % ring) for i in range(ring)]
    return f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
