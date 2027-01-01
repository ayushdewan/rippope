ID = "cses/2168"
SIZE = "75,000 ranges"
LIMIT_MS = 1000
SMALL = 5


def make(divisor=1):
    # Nearly all ranges are a staircase [i, 100000 + i]: all overlap and none contains another, so a search for either answer
    # finds nothing and goes through everything. Now and then a range one longer takes in two of the steps.
    n = 75000 // divisor
    wide = n // 75
    steps = n - wide
    base = 100000
    ranges = [(i + 1, base + i + 1) for r in range(7) for i in range(r, steps, 7)]
    ranges += [(1 + k * 71, base + 2 + k * 71) for k in range(wide)]
    return "\n".join([str(n), *(f"{x} {y}" for x, y in ranges)]) + "\n"
