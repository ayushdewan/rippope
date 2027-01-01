from shared import Dice

ID = "cses/1706"
SIZE = "100,000 children and 55,000 wishes"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: a knapsack that takes the groups one at a time. There are 45,000 pairs, so it needs about 2 * 10^9 steps.
    # Two further groups of odd size make the answer more than every other number.
    pairs, first, second = 45000 // divisor, 3001 // divisor, 6999 // divisor
    n = 2 * pairs + first + second
    edges = [(2 * i + 1, 2 * i + 2) for i in range(pairs)]
    for size in (first, second):
        start = edges[-1][1] + 1
        edges += [(start + i, start + i + 1) for i in range(size - 1)]
    assert edges[-1][1] == n
    return f"{n} {len(edges)}\n" + "".join(f"{a} {b}\n" for a, b in edges)
