ID = "cses/1691"
SIZE = "60,000 crossings and 120,000 streets"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Crossings 1 and 2 each have a street to all 60,000 others. A walk that looks for the next unused street from the
    # start of the list, at every visit, passes the used ones again and again.
    k = 60000 // divisor
    edges = [(a, v) for v in range(3, k + 3) for a in (1, 2)]
    return f"{k + 2} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
