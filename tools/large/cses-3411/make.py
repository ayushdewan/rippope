from shared import Dice, line, repeat

ID = "cses/3411"
SIZE = "80,000 points"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # One block of 800 points comes again and again, each time moved sideways, so all points are different.
    # Slow: all pairs.
    n, dice = 80000 // divisor, Dice(3411)
    xs, ys = dice.different(800, 100, 999), dice.different(800, -99999, 99999)
    out = []
    for i in range(n):
        block, j = i // 800, i % 800
        x = 1000 * (block + 1) + xs[j]
        out.append(f"{-x if block % 2 else x} {ys[j]}\n")
    return f"{n}\n" + "".join(out)
