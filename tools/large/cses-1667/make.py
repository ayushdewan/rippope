ID = "cses/1667"
SIZE = "100,000 computers and 85,000 connections"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # The only route is a chain of 70,000 computers, listed with neighbouring connections swapped, so that going over the
    # whole list again and again gains only two steps a round, from either end. 30,000 computers are not on the route,
    # which makes choosing the nearest computer by a walk over all of them slow as well.
    n, d = 100000 // divisor, 70000 // divisor
    path = [1] + [k + 1 + k // 7 for k in range(1, d - 1)] + [n]
    edges = [(path[k], path[k + 1]) for k in range(d - 1)]
    for k in range(0, len(edges) - 1, 2):
        edges[k], edges[k + 1] = edges[k + 1], edges[k]
    used = set(path)
    free = [v for v in range(2, n) if v not in used][:15000 // divisor]
    edges += [(path[(i * 4) // 3 % d], v) for i, v in enumerate(free)]
    return f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
