from shared import Dice, line

ID = "cses/1701"
SIZE = "trees of 24,000 nodes"
LIMIT_MS = 1000
SMALL = 16


def tree(n, dice):
    """A long path 1, 2, ... with a leaf on about every fourth of its nodes, at irregular places."""
    long = n * 4 // 5
    hosts = sorted(dice.different(n - long, 2, long - 1))
    return [(i, i + 1) for i in range(1, long)] + [(h, long + 1 + j) for j, h in enumerate(hosts)]


def moved(edges, n):
    """The same tree under other numbers: node 1 becomes a node near the end."""
    shift = n * 7 // 8
    return [((b - 1 + shift) % n + 1, (a - 1 + shift) % n + 1) for a, b in edges]


def make(divisor=1):
    # Slow: every node of the second tree as its root, until one gives the same shape. The matching one is late, and in the
    # second large pair there is none: there one leaf hangs on another node.
    dice = Dice(1701)
    out = []
    for size, same in ((24000, True), (12000, False), (9, True), (10, False), (2, True)):
        n = max(size // divisor, 2 if size < 10 else 8)
        a = tree(n, dice) if n >= 8 else [(i, i + 1) for i in range(1, n)]
        b = list(a)
        if not same:
            long = n * 4 // 5
            used = {h for h, leaf in a[long - 1:]}
            h, leaf = b[long - 1]
            to = next((v for v in [*range(long // 2 + 3, long), *range(2, long)] if v not in used), long)
            b[long - 1] = (to, leaf)
        out.append(str(n))
        out += [f"{x} {y}" for x, y in a]
        out += [f"{x} {y}" for x, y in moved(b, n)]
    return "\n".join(["5", *out]) + "\n"
