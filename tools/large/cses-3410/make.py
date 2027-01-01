from shared import Dice, line, repeat

ID = "cses/3410"
SIZE = "80,000 points"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Two steep roofs, one above and one below: no point covers another in any of the four directions, and the ends come
    # first along each, so the answer grows at every step. Slow: each point is compared with all before it.
    half = 20000 // divisor
    steps = range(half, 0, -1)
    points = [(-x, 2 * (half - x) + 1) for x in steps] + [(x - 1, 2 * (half - x + 1) + 1) for x in steps]
    points += [(-x, -2 * (half - x)) for x in steps] + [(x - 1, -2 * (half - x + 1)) for x in steps]
    return f"{len(points)}\n" + "".join(f"{x} {y}\n" for x, y in points)
